"""Round-trip the actual Python wire bytes through each browser's port reader."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import unittest
from contextlib import nullcontext
from unittest.mock import patch

import library_store as store
import node_import
import profile_bundle
import routes
import subscriptions

import native_host as host


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode()


def frame(value):
    stream = BytesIO()
    host.write_message(stream, value)
    return stream.getvalue()


READER = r"""
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const wire = require('node:fs').readFileSync(0), frames = [];
for (let pos=0;pos<wire.length;) {
  const size=wire.readUInt32LE(pos);pos+=4;
  assert(size>0 && size<=1048576 && pos+size<=wire.length);
  frames.push(JSON.parse(wire.subarray(pos,pos+size)));pos+=size;
}
const [digest, kind] = process.argv.slice(1);
async function check(browser, replies, invalid=false) {
  const {create}=require('./'+browser+'-extension/v2route-ui/node-measure-client.js');
  let incoming, disconnected, posted=0;
  const api={runtime:{connectNative(){
    return {onMessage:{addListener(f){incoming=f;}},onDisconnect:{addListener(f){disconnected=f;}},
      disconnect(){},postMessage(request){
        assert.equal(++posted,1);
        assert.deepEqual(request,kind==='raw'?{command:'getState'}:{command:'libraryImport',settings:{test:true}});
      }};
  }}};
  const raw=kind==='raw', command=raw?'getState':'libraryImport';
  const port=create({api,commands:[command],timeoutMs:1000,raw});
  const pending=raw?port.request(command):port.request(command,{test:true});
  for (const reply of replies) {
    if(reply===null)disconnected();
    else incoming(structuredClone(reply));
  }
  if(invalid) {
    await assert.rejects(pending,e=>!e.message.includes('timed out'));
    assert(port.closed);
  } else {
    const result=await pending;
    const data=JSON.stringify(result,(_,v)=>v&&typeof v==='object'&&!Array.isArray(v)
      ?Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
    assert.equal(crypto.createHash('sha256').update(data).digest('hex'),digest);
  }
  port.close();
  assert.equal(posted,1,'a read or write cannot be replayed');
}
(async()=>{
  for(const browser of ['chrome','firefox']) {
    await check(browser,frames);
    const first=frames[0];
    if(first.v2routeSingleLabels){
      await check(browser,[{...first,v2routeSingleLabels:[0,0]}],true);
      await check(browser,[{...first,v2routeSingleLabels:[-1]}],true);
    }
    if(!first.v2routeFrame)continue;
    const alter=change=>({...first,v2routeFrame:{...first.v2routeFrame,...change}});
    await check(browser,[first,null],true);
    await check(browser,[first,first],true);
    await check(browser,[frames[1]],true);
    await check(browser,[first,{ok:true,result:{}}],true);
    await check(browser,[first,...frames.slice(2)],true);
    await check(browser,[alter({total:16*1024*1024+1})],true);
    await check(browser,[alter({body:'YQ=='})],true);
    await check(browser,[alter({body:'!!!'})],true);
    const payload=Buffer.from(first.v2routeFrame.body,'base64');
    payload[0]=0xff;
    await check(browser,[alter({body:payload.toString('base64')}),...frames.slice(1)],true);
  }
})().catch(err=>{console.error(err.message.slice(0,200));process.exitCode=1;});
"""


class LibraryState(unittest.TestCase):
    def test_external_outage_does_not_block_independent_tools(self):
        import chain_probe
        import network_diagnostics
        import node_measure
        import sqlite3

        data = store.empty()
        data['nodes'] = node_import.parse_links(
            'socks5://a.example.test:1080#A\nsocks5://b.example.test:1081#B')
        a, b = ['node:' + key for key in data['nodes']]
        for error in (ValueError('missing columns'), sqlite3.DatabaseError('invalid schema'), OSError('not found')):
            with self.subTest(error=type(error)), patch.object(store, 'read', return_value=data), \
                    patch.object(routes, 'location', return_value={'selected': 'Z:/Demo'}), \
                    patch.object(routes, 'read_external', side_effect=error):
                snapshot = node_measure.Manager(tls_context=object())._snapshot()
                self.assertEqual(routes.build_choice(b, snapshot)[1]['chain_values'], [b])
                self.assertEqual(network_diagnostics.current_endpoint(b), ('b.example.test', 1081))
                for extra in ({}, {'predecessor': a}):
                    args = {'route': b, 'chain': [a], 'index': 1, **extra}
                    config, index = chain_probe.build_config(args)
                    self.assertEqual((index, len(config['outbounds'])), (1, 2))
                for missing in ('node:outside', 'follow'):
                    with self.assertRaises(ValueError):
                        routes.build_choice(missing, snapshot)
                    with self.assertRaises(ValueError):
                        network_diagnostics.current_endpoint(missing)
                with self.assertRaises(ValueError):
                    chain_probe.build_config({'route': b, 'chain': ['node:outside'], 'index': 1})

    def test_a_local_read_error_or_id_collision_is_not_an_external_outage(self):
        data = store.empty()
        data['nodes'] = node_import.parse_links('socks5://local.example.test:1080#Local')
        key, = data['nodes']
        with patch.object(routes, 'location', return_value={'selected': 'Z:/Demo'}), \
                patch.object(routes, 'load_settings', routes.default_settings), \
                patch.object(routes, 'read_external', return_value=({}, {key: {}}, {})):
            with self.assertRaises(ValueError) as conflict:
                routes.catalog(library=data)
            self.assertEqual(conflict.exception.code, 'NATIVE_NODE_ID_COLLISION')
            with patch.object(store, 'read', side_effect=ValueError('corrupt local store')) as read:
                with self.assertRaisesRegex(ValueError, 'corrupt local store'):
                    routes.catalog()
                read.assert_called_once_with()

    def test_upgrade_preserves_reference_index_without_merging_it_into_the_library(self):
        from unittest.mock import Mock
        import upgrade_install
        key = 'private/saved-node-refs.json'
        owner = 'a' * 32
        payload = {owner:['local-a','local-b']}
        def state_file(root, path):
            fake = Mock()
            fake.exists.return_value = path == key
            fake.stat.return_value.st_size = len(encode(payload))
            fake.read_bytes.return_value = encode(payload)
            return fake
        with patch.object(upgrade_install, 'state_file', state_file):
            data, _, warnings = upgrade_install.Upgrade._validated_data(None, Path.cwd())
            self.assertEqual(data, {key:encode(payload)})
            self.assertFalse(warnings)
            for invalid in ([], {owner:['other']}, {owner:['local-a','local-a']}, {'invalid':['local-a']}):
                payload = invalid
                with self.assertRaises(ValueError):
                    upgrade_install.Upgrade._validated_data(None, Path.cwd())

    def test_offline_upgrade_keeps_independent_routes_when_external_data_is_unreadable(self):
        from unittest.mock import Mock
        from types import SimpleNamespace
        import discovery, upgrade_install
        data = store.empty()
        data['nodes'].update(node_import.parse_links('socks5://local.example.test:1080#Independent'))
        node, = data['nodes']
        settings = routes.default_settings()
        settings['buttons'] = {'default':{'label':'Local','route':'node:'+node},
                               'ph':{'label':'External','route':'node:missing'}}
        settings['ports'] = {'default':30001,'ph':30002}
        files = {'settings.json':settings, 'private/imported-nodes.json':data,
                 'data/v2-location.json':{'path':'Z:/Synthetic','manual':True}}
        def state_file(root, path):
            fake = Mock()
            fake.exists.return_value = path in files
            fake.read_bytes.return_value = encode(files.get(path))
            fake.read_text.return_value = json.dumps(files.get(path))
            return fake
        control = SimpleNamespace(probe=lambda _: {})
        with patch.object(upgrade_install, 'state_file', state_file), \
                patch.object(discovery, 'validate_root', return_value={'valid':True}), \
                patch.object(routes, 'read_external', side_effect=ValueError('missing columns')):
            baseline = upgrade_install.Upgrade.capture_baseline(control, Path.cwd())
        self.assertEqual(baseline['invalid_slots'], ['ph'])
        self.assertEqual(baseline['ports'], settings['ports'])

    def test_external_column_variants_do_not_lose_a_local_import(self):
        import sqlite3
        for fields, usable in (
                ('IndexId TEXT, Remarks TEXT, Subid TEXT, ConfigType INT',True),
                ('indexID TEXT, REMARKS TEXT, SubId TEXT, configtype INT',True),
                ('IndexId TEXT, Remarks TEXT, LegacyGroupId TEXT, ConfigType INT',False),
                ('Id TEXT, Remarks TEXT, Subid TEXT, ConfigType INT',False)):
            db = sqlite3.connect(':memory:')
            self.addCleanup(db.close)
            db.execute('CREATE TABLE ProfileItem ('+fields+')')
            db.execute("INSERT INTO ProfileItem VALUES ('n1','Test','g1',8)")
            db.execute('CREATE TABLE SubItem (ID TEXT, remarks TEXT)')
            db.execute("INSERT INTO SubItem VALUES ('g1', 'Test group')")
            data = store.empty()
            with patch.object(store,'read',return_value=data), patch.object(store,'write') as write, \
                    patch.object(store,'locked',nullcontext), patch.object(subscriptions,'_secure'), \
                    patch.object(subscriptions,'_validate_nodes'), \
                    patch.object(routes,'location',return_value={'selected': str(Path.cwd()), 'core_path':None}), \
                    patch.object(routes,'load_settings',routes.default_settings), \
                    patch.object(Path,'read_text',return_value='{"Inbound":[{"LocalPort":12801}]}'), \
                    patch.object(routes.sqlite3,'connect',return_value=db):
                reply = subscriptions.handle('libraryImport',{'text':'socks5://unique.example.test:1080#A','group_name':'A'})
            self.assertEqual(write.call_count, 1)
            catalog = reply['catalog']
            self.assertEqual(sum(row['label']=='A' for row in catalog['routes']), 1)
            self.assertEqual(catalog['errorCode'], '' if usable else 'NATIVE_CATALOG_UNREADABLE')
            if usable:
                external = next(r for r in catalog['routes'] if r['value']=='node:n1')
                self.assertEqual((external['label'],external['group']),('Test','Test group'))

    def test_state_uses_one_revision_even_during_discovery(self):
        for selected in (None, 'missing-directory-for-unit-test'):
            data = store.empty()
            data['nodes'].update(node_import.parse_links('socks5://a.example.test:1080#A'))
            with patch.object(store, 'read', side_effect=[data]) as read, \
                    patch.object(routes, 'location', return_value={'selected': selected, 'core_path': None}), \
                    patch.object(routes, 'load_settings', routes.default_settings):
                state = subscriptions.state()
                read.assert_called_once_with()
            self.assertEqual([r['label'] for r in state['catalog']['routes'] if r['value'] != 'follow'], ['A'])
            self.assertEqual(sum(r['count'] for r in state['groups']), 1)

    def test_changing_subscription_does_not_reattribute_existing_nodes(self):
        data = store.empty()
        data['nodes'].update(node_import.parse_links('socks5://a.example.test:1080#A'))
        with patch.object(store, 'read', return_value=data), patch.object(store, 'write'), \
                patch.object(store, 'locked', nullcontext), patch.object(subscriptions, '_secure'), \
                patch.object(routes, 'location', return_value={'selected': None, 'core_path': None}), \
                patch.object(routes, 'load_settings', routes.default_settings):
            ident = subscriptions.save({'name': 'demo', 'url': 'https://a.example.test/'})['created_id']
            node = next(iter(data['nodes'].values()))
            node['_subscription'] = ident
            before = subscriptions.save({'id': ident, 'name': 'renamed'})
            after = subscriptions.save({'id': ident, 'url': 'https://b.example.test/'})
        self.assertEqual(before['subscriptions'][0]['count'], 1)
        self.assertEqual(after['subscriptions'][0]['count'], 0)
        self.assertEqual([r['label'] for r in after['catalog']['routes'] if r.get('stale')], ['A'])

    def test_visible_labels_allow_joined_glyphs_but_not_hidden_controls(self):
        settings = routes.default_settings()
        for name in ('Work👩‍💻','کار\u200cبر','香港 🏳️‍🌈'):
            settings['buttons']['default']={'label':name,'route':'follow'}
            self.assertEqual(routes.normalize_settings(settings)['buttons']['default']['label'],name)
        for name in ('\u200d','A\u200b','test\u202e','bad\x00label','A\u2028B','\ufe0f','\u034f','\u3164','\u2800'):
            settings['buttons']['default']['label']=name
            with self.assertRaises(ValueError):
                routes.normalize_settings(settings)

    def test_restore_keeps_distinct_portable_nodes_even_for_one_endpoint(self):
        data = store.empty()
        outbound = {'protocol':'socks','settings':{'servers':[{'address':'same.example.test','port':1080}]}}
        backup = {'distinct':True, 'nodes':[{'id':ident,'name':name,'outbound':outbound}
                           for ident,name in [('one','Exit A'),('two','Exit B'),('three','Exit B')]]}
        with patch.object(store,'read',return_value=data), patch.object(store,'write'), \
                patch.object(store,'locked',lambda **kw: nullcontext()), patch.object(profile_bundle,'_validate_core'):
            first = profile_bundle.import_bundle(backup)
            second = profile_bundle.import_bundle(backup)
            legacy = profile_bundle.import_bundle({'nodes':backup['nodes']})
            self.assertEqual(len(set(legacy['mapping'].values())), 1)
            self.assertEqual(legacy['mapping']['two'], first['mapping']['one'])
            self.assertFalse(legacy['created'])
        self.assertEqual(len(set(first['mapping'].values())),3)
        self.assertEqual(second['mapping'],first['mapping'])
        self.assertFalse(second['created'])
        self.assertEqual([n['Remarks'] for n in data['nodes'].values()],['Exit A','Exit B','Exit B'])

    def test_restoring_same_endpoint_reordered_does_not_swap_flags(self):
        data = store.empty()
        outbound = {'protocol':'socks','settings':{'servers':[{'address':'same.example.test','port':1080}]}}
        nodes = [{'id':'alias-'+cc,'name':'Shared','country':cc,'outbound':outbound} for cc in ('jp','de')]
        with patch.object(store,'read',return_value=data), patch.object(store,'write'), \
                patch.object(store,'locked',lambda **kw: nullcontext()), patch.object(profile_bundle,'_validate_core'):
            a = profile_bundle.import_bundle({'nodes':nodes,'distinct':True})
            b = profile_bundle.import_bundle({'nodes':list(reversed(nodes)),'distinct':True})
        self.assertEqual(a['mapping'], b['mapping'])
        self.assertNotEqual(a['mapping']['alias-de'], a['mapping']['alias-jp'])
        self.assertFalse(b['created'])

    def test_reimport_after_group_removal_or_restore_reuses_identical_route(self):
        text = 'socks5://demo.example.test:1080#Entry'
        for transfer in ('moved','restored'):
            data = store.empty()
            with patch.object(store,'read',return_value=data), patch.object(store,'write'), \
                    patch.object(store,'locked',lambda **kw: nullcontext()), patch.object(subscriptions,'_secure'), \
                    patch.object(subscriptions,'_validate_nodes'), patch.object(profile_bundle,'_validate_core'), \
                    patch.object(routes,'location',return_value={'selected':None, 'core_path':None}), \
                    patch.object(routes,'load_settings',routes.default_settings):
                if transfer=='moved':
                    result = subscriptions.import_links({'text':text,'group_name':'temporary'})
                    subscriptions.groups({'action':'remove','id':result['created_group_id']})
                else:
                    node = next(iter(node_import.parse_links(text).values()))
                    outbound = routes.translate(node,'portable',{'CoreBasicItem':{}, 'Inbound':[]})
                    outbound.pop('tag',None)
                    profile_bundle.import_bundle({'nodes':[{'id':'original','name':'Entry','outbound':outbound}]})
                original = list(data['nodes'])
                result = subscriptions.import_links({'text':text})['import_result']
                self.assertEqual(result,{'added':0,'updated':1,'ids':original},transfer)
                independent = subscriptions.import_links({'text':text,'group_name':'separate'})['import_result']
                self.assertEqual(independent['added'],1)
                self.assertNotEqual(independent['ids'],original)

    def test_shared_saved_paths_survive_delete_refresh_and_rollback_until_released(self):
        import copy
        from contextlib import ExitStack
        saved = store.empty()

        references = {}

        def put(rows):
            references.clear()
            references.update(copy.deepcopy(rows))

        def write(value):
            value['revision'] += 1
            saved.clear()
            saved.update(copy.deepcopy(value))

        def protect(owner, ids):
            result = host.handle({'command':'profileNodeRefs','settings':{'owner': owner * 32,'ids':ids}})
            self.assertTrue(result['ok'])

        with ExitStack() as scope:
            scope.enter_context(patch.object(store, 'read', lambda: copy.deepcopy(saved)))
            scope.enter_context(patch.object(store, 'write', write))
            scope.enter_context(patch.object(store, 'read_references', lambda: copy.deepcopy(references)))
            scope.enter_context(patch.object(store, 'write_references', put))
            scope.enter_context(patch.object(store, 'locked', lambda **kw: nullcontext()))
            scope.enter_context(patch.object(routes, 'location', return_value={'selected':None,'core_path':None}))
            scope.enter_context(patch.object(routes, 'load_settings', routes.default_settings))
            scope.enter_context(patch.object(subscriptions, '_secure'))
            scope.enter_context(patch.object(profile_bundle, '_validate_core'))
            sub = subscriptions.save({'name':'demo','url':'https://feed.example.test/','policy':'direct-only','enabled':True})['created_id']

            def refresh(name):
                return subscriptions.refresh({'id':sub,'trigger':'automatic'},
                    fetcher=lambda *args,**kw: 'socks5://'+name+'.example.test:1080#'+name,
                    validator=lambda nodes:None)['refresh']

            saved['subscriptions'][sub]['next_due'] = 0
            self.assertTrue(refresh('a')['ok'])
            key, = saved['nodes']
            revision = saved['revision']
            protect('a',[key])
            for copy_id in ('b', 'c'):
                subscriptions.save_references({'owner':copy_id*32,'ids':[key],'previous':'a'*32})
            self.assertEqual(set(references), {'b'*32, 'c'*32})
            protect('c',[])
            self.assertEqual(saved['revision'], revision)
            with self.assertRaisesRegex(ValueError,'NODE_IN_USE'):
                subscriptions.remove_node({'id':key})
            saved['subscriptions'][sub]['next_due'] = 0
            self.assertEqual(refresh('b')['retained'], 1)
            self.assertTrue(saved['nodes'][key]['_subscription_stale'])
            self.assertNotIn('b' * 32, json.dumps(subscriptions.state()))
            protect('b',[])
            saved['subscriptions'][sub]['next_due'] = 0
            self.assertEqual(refresh('b')['removed'], 1)
            self.assertNotIn(key, saved['nodes'])
            imported = profile_bundle.import_bundle({'nodes':[{'id':'t','name':'Test',
                'outbound':{'protocol':'socks','settings':{'servers':[{'address':'demo.example.test','port':1080}]}}}]})
            protect('c', imported['created'])
            rollback = {'ids':imported['created'],'rollbackToken':imported['rollbackToken']}
            self.assertFalse(profile_bundle.rollback_bundle(rollback)['removed'])
            protect('c',[])
            self.assertEqual(profile_bundle.rollback_bundle(rollback)['removed'], imported['created'])
            self.assertFalse(references)
            with self.assertRaises(ValueError):
                protect('x',[])
            with self.assertRaises(ValueError):
                subscriptions.save_references({'owner':'a'*32,'ids':[], 'previous':'invalid'})
            with self.assertRaises(ValueError):
                protect('a',['v2rayN-not-a-local-reference'])

    def test_nonportable_paths_are_reported_without_names_or_node_details(self):
        with patch.object(store, 'locked', nullcontext), patch.object(routes, 'snapshot', return_value=({}, {}, {})):
            with self.assertRaises(ValueError) as raised:
                profile_bundle.export_bundle({'bindings': [{'key': 'demo-label', 'route': 'node:demo-id'}]})
        reply = host.error_reply(raised.exception)
        self.assertEqual(reply['error_code'], 'BACKUP_PATH_UNAVAILABLE')
        self.assertEqual(reply['error_params'], {'binding': 0})
        self.assertNotIn('demo-', str(reply))


class HostPaths(unittest.TestCase):
    def test_unavailable_manual_choices_stay_editable(self):
        bad = {'selected':None, 'core_path':None, 'configured_core':'Z:/missing/xray.exe',
               'error_code':'invalid_manual_selection', 'rejected':[
                   {'source':'scan','path':'Z:/unrelated'}, {'source':'selected','path':'Z:/missing'}]}
        self.assertEqual(routes.host_settings(bad), {'corePath':'Z:/missing/xray.exe','v2raynRoot':'Z:/missing'})
        self.assertEqual(routes.host_settings({'selected':'Z:/found','core_path':'Z:/auto/xray.exe'}),
                         {'corePath':'Z:/auto/xray.exe','v2raynRoot':'Z:/found'})

    @unittest.skipUnless(sys.platform == 'win32', 'Windows companion')
    def test_stale_path_edits_cannot_overwrite_a_peer(self):
        from types import SimpleNamespace
        from unittest.mock import Mock
        import backend, core_manager
        state = {'selected':'Z:/current','core_path':'Z:/auto/xray.exe'}
        control = SimpleNamespace(lock=nullcontext(), ensure=Mock(return_value={'ok':True}))
        save = lambda data: backend.Controller.host_settings(control, data)
        with patch.object(core_manager, 'settings_lock', return_value=nullcontext()), \
             patch.object(routes, 'location', return_value=state), \
             patch.object(routes, 'HOST_SETTINGS') as path, \
             patch.object(backend, 'atomic_json') as write, \
             patch.object(backend.discovery, 'clear_selection') as clear:
            path.exists.return_value=False
            with self.assertRaises(ValueError) as caught:
                save({'corePath':'','v2raynRoot':'','expected':{'corePath':state['core_path'],'v2raynRoot':'Z:/old'}})
            self.assertEqual(caught.exception.code, 'ROUTE_REVISION_CONFLICT')
            for bad in [None,[],{'v2raynRoot':'Z:/old'}, {'corePath':False}]:
                with self.assertRaises(ValueError):
                    save({'corePath':'','expected':bad})
            write.assert_not_called()
            clear.assert_not_called()
            control.ensure.assert_not_called()
            save({'corePath':'','expected':{'corePath':state['core_path']}})
            clear.assert_not_called()
            write.assert_called_once_with(path,{})
            self.assertTrue(save({'v2raynRoot':''})['ok'])
            clear.assert_called_once()

class NativeCatalog(unittest.TestCase):
    def check_browser(self, reply, raw):
        if not shutil.which('node'):
            self.skipTest('Node.js is required for the browser reader')
        original = encode(reply)
        wire = frame(reply)
        self.assertEqual(encode(reply), original)
        logical = json.dumps(reply if raw else reply['result'], ensure_ascii=False,
                             sort_keys=True, separators=(',', ':')).encode()
        digest = sha256(logical).hexdigest()
        result = subprocess.run(
            ['node', '-e', READER, digest, 'raw' if raw else 'library'],
            cwd=Path(__file__).resolve().parents[1], input=wire,
            capture_output=True, timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace')[:300])
        return json.loads(wire[4:4 + struct.unpack('<I', wire[:4])[0]])

    def test_single_frame_boundary_and_non_catalog_limit(self):
        value = {'ok': True, 'result': ''}
        value['result'] = 'x' * (host.MAX_FRAME - len(encode(value)))
        self.assertEqual(frame(value), struct.pack('<I', host.MAX_FRAME) + encode(value))
        value['result'] += 'x'
        self.assertFalse(host.read_message(BytesIO(frame(value)))['ok'])
        self.assertEqual(self.check_browser({'ok': True, 'catalog': {'routes': []}}, True),
                         {'ok': True, 'catalog': {'routes': []}})

    def test_only_duplicate_single_labels_are_compacted(self):
        label = '出口🌏' * 40
        rows = [{'label': label, 'value': f'node:{i}', 'chain': [label],
                 'chain_values': [f'node:{i}']} for i in range(1500)]
        rows.append({'label': label, 'value': 'node:last', 'chain': ['entry', label],
                     'chain_values': ['node:0', 'node:last']})
        payload = {'ok': True, 'catalog': {'routes': rows}}
        for raw in (True, False):
            first = self.check_browser(payload if raw else {'ok': True, 'result': payload}, raw)
            self.assertEqual(first['v2routeSingleLabels'], list(range(len(rows)-1)))

    def test_multibyte_snapshot_exceeding_old_pipe_buffer(self):
        payload = {'ok': True, 'catalog': {'routes': [
            {'value': f'node:{i}', 'label': '𠮷🌏中' * 103 + str(i)} for i in range(2000)
        ]}}
        self.assertGreater(len(encode(payload)), 2 * host.MAX_FRAME)
        for raw in (True, False):
            first = self.check_browser(payload if raw else {'ok': True, 'result': payload}, raw)
            self.assertFalse(first['ok'])
            self.assertEqual(first['v2routeFrame']['offset'], 0)


if __name__ == '__main__':
    unittest.main()
