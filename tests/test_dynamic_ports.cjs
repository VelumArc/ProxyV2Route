'use strict';
// Exercise the real controllers and generated PAC with a deterministic host.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');

async function fixture(browser) {
  const firefox = browser === 'firefox';
  const {createController} = require('../' + browser + '-extension/v2route-background.js');
  const f = {storage:{}, port:30000, settings:{version:1,buttons:{},ports:{},revision:0,group_order:[]}, writes:0};
  const api = {
    runtime:{id:'demo',sendNativeMessage(host,msg,cb) {
      if (msg.command === 'configure') {
        f.settings = structuredClone(msg.settings);
        f.settings.revision++;
        for (const id of Object.keys(f.settings.buttons)) f.settings.ports[id] ??= ++f.port;
      }
      if (msg.command === 'ensure' && f.onEnsure) f.onEnsure(f.settings);
      const ports = structuredClone(f.settings.ports);
      cb({ok:true, capabilities:{bulkReleaseSlots:true,explicitChains:true}, catalog:{settings:structuredClone(f.settings),
        routes:['node:a','node:b','follow'].map(value=>({value,supported:true}))},
        status:{running:true,ok:true,ports,slots:Object.fromEntries(Object.entries(ports).map(([k,port])=>[k,{ok:true,port}]))}});
    }},
    extension:{isAllowedIncognitoAccess(cb){ cb(true); }},
    storage:{local:{get(k,cb){cb(structuredClone(f.storage));},set(obj,cb){Object.assign(f.storage,structuredClone(obj));cb();}}},
    proxy:{settings:{
      get(options,cb){ cb({levelOfControl:'controllable_by_this_extension',value:f.applied || {mode:'system'}}); },
      set({value},cb){ f.writes++;f.applied=value;cb(true); }
    }},
    action:{setTitle(value,cb){cb();},setBadgeText(value,cb){cb();}}
  };
  f.create = () => createController(api,firefox);
  f.controller = f.create();
  f.call = (method,...args) => f.controller.run({method,args});
  f.pac = async () => firefox ? (await fetch(f.applied.autoConfigUrl)).text() : f.applied.pacScript.data;
  await f.call('getState');
  return f;
}

for (const browser of ['chrome','firefox']) {
  for (const variant of ['base','rule','stale']) {
    test(browser+' reconciles a late port change for '+variant, async () => {
      const f = await fixture(browser);
      const rules = variant === 'rule' ? [{condition:{conditionType:'HostWildcardCondition',pattern:'*.test'},route:'node:b'}] : [];
      await f.call('v2routeSaveProfile',{name:'Demo',profileType:'FixedProfile',rules},null,{route:'node:a',predecessor:'none'},'Demo','apply');
      const p = f.storage.v2routeModel.profiles.Demo;
      const oldPort = p.fallbackProxy.port;
      f.onEnsure = settings => {
        settings.ports[p._zeroRouteSlot] = 49001;
        if (variant === 'rule') settings.ports[p._zeroRouteRuleBindings['node:b'].slot] = 49002;
        if (variant === 'stale') settings.buttons[p._zeroRouteSlot].route='node:b';
        settings.revision++;
        f.onEnsure=null;
      };
      if (variant === 'stale') {
        const writes = f.writes;
        await assert.rejects(f.call('applyProfile','Demo'));
        assert.equal(f.writes,writes);
        assert.equal(f.storage.v2routeModel.profiles.Demo._zeroRouteChoice,'node:a');
        return;
      }
      await f.call('applyProfile','Demo');
      const pac = await f.pac();
      const run = host => vm.runInNewContext(pac+'\nFindProxyForURL("https://'+host+'/","'+host+'")',
        {dnsDomainIs:(name,suffix)=>name.endsWith(suffix),shExpMatch:(name,pattern)=>name.endsWith(pattern.replace(/^\*/,''))});
      assert.equal(run('example.invalid'),'SOCKS5 127.0.0.1:49001');
      assert.ok(!pac.includes('127.0.0.1:'+oldPort));
      if (variant === 'rule') assert.equal(run('a.test'),'SOCKS5 127.0.0.1:49002');
      assert.equal(f.storage.v2routeModel.profiles.Demo.fallbackProxy.port,49001);
      f.controller=f.create();
      await f.call('getState');
      assert.equal(f.controller.getModel().profiles.Demo.fallbackProxy.port,49001);
    });
  }
}
