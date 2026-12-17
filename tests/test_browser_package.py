"""Compare the real loader with each complete translator catalog before release."""
import json
import shutil
import subprocess
import unittest
import xml.etree.ElementTree as ET

import pack_portable as pack


RUNTIME = r"""
const vm = require('node:vm'), assert = require('node:assert/strict');
const input = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const context = {
  navigator:{language:'en'}, document:{baseURI:'https://example.invalid/v2route-ui/',documentElement:{}},
  URL, fetch:async url=>{
    const name=url.pathname.slice(1);
    assert.ok(Object.hasOwn(input.json,name),name);
    return {ok:true,json:async()=>input.json[name]};
  }
};
vm.runInNewContext(input.loader,context);
const i18n=context.I18n;
(async()=>{
  assert.equal(i18n.available.length,Object.keys(input.source).length);
  for(const {folder,id} of i18n.available){
    assert.equal(await i18n.load(id),id);
    i18n.set(id);
    for(const [key,record] of Object.entries(input.source[folder])){
      const text=record.message.replaceAll('$$','$');
      const direct=i18n.t(key);
      if(direct===text)continue;
      assert.equal(i18n.t(key.replaceAll('_','-')),text,folder+' / '+key);
    }
  }
})().catch(error=>{console.error(error);process.exitCode=1;});
"""


class BrowserPackage(unittest.TestCase):
    def test_lossless_assets_and_languages(self):
        for browser in ('chrome', 'firefox'):
            with self.subTest(browser=browser):
                original, manifest = pack.extension_files(browser)
                selected = pack.browser_package(original)
                self.assertEqual(manifest['description'], '__MSG_appDescription__')
                self.assertEqual(selected['manifest.json'], original['manifest.json'])
                self.assertLess(len(pack.archive_bytes(selected)), len(pack.archive_bytes(original)))
                catalogs = {}
                for folder in pack.LOCALES:
                    path = f'_locales/{folder}/messages.json'
                    catalogs[folder] = json.loads(original[path])
                    self.assertEqual(json.loads(selected[path]), {'appDescription': catalogs[folder]['appDescription']})
                for name, data in original.items():
                    if name.endswith('.svg'):
                        self.assertEqual(ET.canonicalize(data, strip_text=True),
                                         ET.canonicalize(selected[name], strip_text=True), name)
                    elif not name.startswith('_locales/') and name != 'v2route-ui/i18n.js':
                        self.assertEqual(data, selected[name], name)
                if not shutil.which('node'):
                    self.skipTest('Install Node.js to exercise all UI translations')
                for files in (original, selected):
                    payload = {'source': catalogs, 'loader': files['v2route-ui/i18n.js'].decode(),
                               'json': {k: json.loads(v) for k, v in files.items() if k.endswith('.json')}}
                    check = subprocess.run(['node', '-e', RUNTIME], input=json.dumps(payload).encode(),
                                           capture_output=True, timeout=30)
                    self.assertEqual(check.returncode, 0, check.stderr.decode(errors='replace')[:700])


if __name__ == '__main__':
    unittest.main()
