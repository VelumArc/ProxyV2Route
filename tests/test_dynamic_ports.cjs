'use strict';
// Exercise the real controllers and generated PAC with a deterministic host.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');

async function fixture(browser) {
  const firefox = browser === 'firefox';
  const {createController} = require('../' + browser + '-extension/v2route-background.js');
  const f = {storage:{}, refs:[], removed:[], port:30000, settings:{version:1,buttons:{},ports:{},revision:0,group_order:[]}, writes:0};
  const api = {
    runtime:{id:'demo',onMessage:{addListener(){}},onStartup:{addListener(fn){(f.startup??=[]).push(fn);}},sendNativeMessage(host,msg,cb) {
      if (msg.command === 'profileNodeRefs') {
        f.refs.push(structuredClone(msg.settings));
        if(f.dropRefs){cb({ok:false});return;}
        cb({ok:true,result:{count:msg.settings.ids.length}});
        return;
      }
      if (msg.command === 'removeNode') f.removed.push(msg.settings.id);
      if (msg.command === 'configure') {
        f.settings = structuredClone(msg.settings);
        f.settings.revision++;
        for (const id of Object.keys(f.settings.buttons)) f.settings.ports[id] ??= ++f.port;
      }
      if (msg.command === 'ensure' && f.onEnsure) f.onEnsure(f.settings);
      const ports = structuredClone(f.settings.ports);
      cb({ok:true, capabilities:{bulkReleaseSlots:true,explicitChains:true,savedNodeRefs:true}, catalog:{settings:structuredClone(f.settings),
        ...(f.partial?{error:'Unreadable database',errorCode:'NATIVE_CATALOG_UNREADABLE'}:{}),
        routes:['node:a','node:b','follow','node:local-a','node:local-b','node:local-exit'].filter(value=>value!==f.absent).map(value=>({value,supported:true,source:value==='follow'?'v2rayn':'local'}))},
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
  test(browser+' validates joined labels consistently and can rename a legacy invalid label', async () => {
    const {nameValid}=require('../'+browser+'-extension/v2route-background.js');
    for (const name of ['Work👩‍💻','کار\u200cبر','香港 🏳️‍🌈']) assert.ok(nameValid(name));
    for (const name of ['\u200d','A\u200b','test\u202e','bad\x00label','A\u2028B','\ufe0f','\u034f','\u3164','\u2800']) assert.equal(nameValid(name),false);
    const f=await fixture(browser);
    const old='Legacy\u200b';
    f.storage.v2routeModel={version:1,currentProfileName:'system',profiles:{[old]:{name:old,profileType:'FixedProfile',fallbackProxy:{scheme:'http',host:'example.test',port:8080},rules:[]}}};
    f.controller=f.create();
    await f.call('renameProfile',old,'Renamed');
    assert.equal(f.storage.v2routeModel.profiles.Renamed.name,'Renamed');
  });

  test(browser+' protects saved exits, predecessors, chains and rules before a port is allocated', async () => {
    const f = await fixture(browser);
    const rule={condition:{conditionType:'HostWildcardCondition',pattern:'*.example.test'},route:'node:local-rule'};
    const profile={name:'Work👩‍💻',profileType:'FixedProfile',rules:[rule]};
    const save = (revision,extra)=>f.call('v2routeSaveProfile',profile,revision,
      {route:'node:local-exit',...extra},profile.name,'save');
    const first = await save(null,{predecessor:'node:local-pre'});
    assert.equal(first.fallbackProxy.port,null);
    assert.equal(f.writes,0);
    for(const id of ['local-pre','node:local-exit','local-rule'])
      await assert.rejects(f.call('v2routeRemoveNode',id), {code:'NODE_IN_USE'});
    assert.deepEqual(f.removed,[]);
    assert.deepEqual(f.refs.at(-1).ids,['local-exit','local-pre','local-rule']);
    const owner=f.refs.at(-1).owner;
    assert.match(owner,/^[0-9a-f]{32}$/);
    assert.deepEqual(Object.keys(f.refs.at(-1)).sort(),['ids','owner']);
    await save(first.revision,{chain:['node:local-left','node:local-right'],predecessor:'none'});
    assert.deepEqual(f.refs.at(-1).ids,['local-exit','local-left','local-right','local-rule']);
    f.controller=f.create();
    await f.call('zeroRouteGetState');
    assert.equal(f.refs.at(-1).owner,owner);
    f.controller.attach();
    await f.call('getState');
    for(const start of f.startup)start();
    await f.call('getState');
    const rotated=f.refs.at(-1);
    assert.equal(rotated.previous,owner);
    assert.notEqual(rotated.owner,owner);
    assert.equal(f.storage.v2routeNodeRefOwner,rotated.owner);
    await assert.rejects(f.call('v2routeRemoveNode','local-left'),{code:'NODE_IN_USE'});
    await f.call('v2routeRemoveNode','local-pre');
    assert.deepEqual(f.removed,['local-pre']);
    await f.call('v2routeDeleteProfile',profile.name,f.storage.v2routeModel.profiles[profile.name].revision);
    assert.deepEqual(f.refs.at(-1).ids,[]);
    assert.equal(f.storage.v2routeNodeRefOwner,null);
    assert.equal(f.writes,0);
    assert.deepEqual(f.settings.buttons,{});
  });

  test(browser+' retries an interrupted reference handoff after offline edits and worker restarts', async () => {
    const f = await fixture(browser);
    const p={name:'Offline',profileType:'FixedProfile',rules:[]};
    const save=(revision,via)=>f.call('v2routeSaveProfile',p,revision,
      {route:'node:local-exit',predecessor:'node:'+via},p.name,'save');
    const first=await save(null,'local-a'),previous=f.storage.v2routeNodeRefOwner;
    f.controller.attach();
    await f.call('getState');
    f.dropRefs=true;
    for(const start of f.startup)start();
    await f.call('getState');
    const pending=f.storage.v2routeNodeRefOwner;
    assert.equal(pending.previous,previous);
    assert.notEqual(pending.owner,previous);
    await save(first.revision,'local-b');
    f.dropRefs=false;
    f.controller=f.create();
    await f.call('zeroRouteGetState');
    assert.deepEqual(f.refs.at(-1),{...pending,ids:['local-b','local-exit']});
    assert.equal(f.storage.v2routeNodeRefOwner,pending.owner);
  });

  test(browser+' protects the applied path while an edited path is only saved', async () => {
    const f = await fixture(browser);
    const profile={name:'Demo',profileType:'FixedProfile',rules:[]};
    const save = (revision,via,intent)=>f.call('v2routeSaveProfile',profile,revision,
      {route:'node:local-exit',predecessor:'node:'+via},'Demo',intent);
    const a=await save(null,'local-a','apply');
    await save(a.revision,'local-b','save');
    assert.deepEqual(f.refs.at(-1).ids,['local-a','local-b','local-exit']);
    for(const via of ['local-a','local-b'])await assert.rejects(f.call('v2routeRemoveNode',via),{code:'NODE_IN_USE'});
    await f.call('applyProfile','Demo');
    assert.deepEqual(f.refs.at(-1).ids,['local-b','local-exit']);
  });

  test(browser+' restores independent bindings after a reset with a partial external catalog', async () => {
    const f = await fixture(browser);
    await f.call('v2routeSaveProfile',{name:'Demo',profileType:'FixedProfile',rules:[]},null,
      {route:'node:a',predecessor:'node:b'},'Demo','apply');
    const p = f.storage.v2routeModel.profiles.Demo;
    f.partial = true;
    f.settings.buttons = {};
    f.settings.ports = {};
    f.settings.revision++;
    await f.call('applyProfile','Demo');
    const slot = p._zeroRouteSlot;
    assert.equal(f.settings.buttons[slot].route,'node:a');
    assert.equal(f.settings.buttons[slot].predecessor,'node:b');
    assert.notEqual(f.settings.ports[slot],p.fallbackProxy.port);
    assert.ok((await f.pac()).includes('127.0.0.1:'+f.settings.ports[slot]));
  });

  test(browser+' never substitutes another node for a missing predecessor', async () => {
    const f = await fixture(browser);
    await f.call('v2routeSaveProfile',{name:'Demo',profileType:'FixedProfile',rules:[]},null,
      {route:'node:a',predecessor:'node:b'},'Demo','apply');
    const writes = f.writes;
    f.partial = true;
    f.absent = 'node:b';
    f.settings.buttons = {};
    f.settings.ports = {};
    f.settings.revision++;
    await assert.rejects(f.call('applyProfile','Demo'));
    assert.equal(f.writes,writes);
    assert.deepEqual(f.settings.buttons,{});
    assert.equal(f.storage.v2routeModel.profiles.Demo._zeroRoutePredecessor,'node:b');
  });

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
