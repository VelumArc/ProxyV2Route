/* node --test tests/test_interaction_state.cjs. No real browser profile or network. */
const {test}=require('node:test');
const assert=require('node:assert/strict');

for(const browser of ['chrome','firefox']){
  const lib=require('../'+browser+'-extension/v2route-library.js');
  const ui=require('../'+browser+'-extension/v2route-ui/api.js');
  test(browser+' only a live browser inspection clears a control warning, even with a failed IP check',async()=>{
    const {create}=require('../'+browser+'-extension/v2route-ui/connection-health.js');
    let finish,verified=0,checks=0;
    const ready={profile:'Demo',status:'ready',token:'fixture'};
    const health=create({
      inspect:()=>++checks===1?new Promise(resolve=>{finish=resolve;}):
        checks===2?{code:'OVERRIDDEN',status:'error'}:ready,
      probe:async()=>{throw Object.assign(new Error('simulated timeout'),{code:'TIMEOUT'});},
      onChange:()=>{},onReady:()=>{verified++;}
    });
    const first=health.check();
    health.invalidate('CHANGED');finish(ready);await first;
    assert.equal(verified,0);
    await health.check({force:true});
    assert.equal(health.value.code,'OVERRIDDEN');assert.equal(verified,0);
    await health.check({force:true});
    assert.equal(health.value.code,'TIMEOUT');assert.equal(verified,1);
    health.stop();
  });
  test(browser+' URL rules cannot consume the origin boundary or inflate the rule quota',async()=>{
    const vm=require('node:vm');
    const bg=require('../'+browser+'-extension/v2route-background.js');
    const rule=pattern=>({condition:{conditionType:'UrlWildcardCondition',pattern},profileName:'direct'});
    const base={name:'Default',profileType:'FixedProfile',fallbackProxy:{scheme:'socks5',host:'127.0.0.1',port:28377}};
    const bulk={...base,rules:Array.from({length:1000},(_,i)=>rule('*://site'+i+'.test:80/*'))};
    assert.equal(bg.sanitize(bulk,bulk).rules.length,1000);
    for(const [pattern,href,direct] of [
      ['http://*.example.test:80/*','http://front.test/a.example.test/',false],
      ['http://*.example.test:80/*','http://front.test/?ref=a.example.test/',false],
      ['http://*.example.test:80/*','http://sub.example.test/',true],
      ['http://*.example.test:80/*','http://sub.example.test:8080/',false],
      ['http://example.test:80?/*','http://example.test:803/',true],
      ['http://example.test:80?/*','http://example.test/',false],
      ['*://*.example.test:*/**','https://s.example.test:443/a',true],
      ['*://*.example.test:*/**','https://s.example.test:8443/a',true],
      ['*://*.example.test:*/**','https://front.test/x.example.test:8443/',false],
      ['*://*.example.test:80/*','https://s.example.test/',false],
      ['*://*.example.test:80/*','https://s.example.test:80/',true],
      ['http://*:80/*','http://[::1]/',true],
      ['http://[0:0:0:0:0:0:0:1]:8?/*','http://[::1]:80/',true],
      ['http://例子.测试:80/新闻*','http://例子.测试/新闻?ref=2',true],
      ['http://*.例子.测试/*','http://a.例子.测试/news',true],
      ['http://example.test/a,b?x=*','http://example.test/a,b?x=7',true],
      ['http://*.test/foo*','http://front.test/Foo',false],
      ['http?://HOST.TEST/*','https://host.test/',true],
      ['*','https://example.test:8443/a',true]
    ]){
      const profiles={Default:{...base,rules:[rule(pattern)]}};
      const url=new URL(href),pac=bg.pacFor('Default',profiles);
      assert.ok(!/[^\x00-\x7f]/.test(pac));
      const value=vm.runInNewContext(pac+'\nFindProxyForURL(url,host)',{url:url.href,host:url.hostname,shExpMatch:(v,p)=>lib.wildcard(p,v)});
      const spec=pattern+' / '+href;
      assert.equal(value,direct?'DIRECT':'SOCKS5 127.0.0.1:28377',spec);
      const transport=await lib.transportFor({currentProfileName:'Default',profiles},href);
      assert.equal(direct?transport.reason:transport.kind,direct?'current_route_direct':'socks5',spec);
    }
  });

  test(browser+' legacy import acknowledgments survive a lost read without mixing revisions',async()=>{
    const h=harness(),commands=[];
    const receipt={import_result:{added:1},created_group_id:'group-a',catalog:{routes:[1]}};
    for(const failing of [true,false]){
      const library=lib.create({api:h.api,nativeRequest:async cmd=>{
        commands.push(cmd);
        if(cmd==='libraryImport')return receipt;
        if(failing)throw Object.assign(new Error('test'),{code:'COMPANION_UNAVAILABLE'});
        return {revision:7,subscriptions:[],groups:[{count:2}],catalog:{routes:[1,2]}};
      }});
      const result=await library.run('v2routeLibraryImport',{});
      assert.equal(result.created_group_id,receipt.created_group_id);
      assert.equal(result.import_result.added,1);
      if(failing){
        assert.equal(result.refresh_error,'COMPANION_UNAVAILABLE');
        assert.equal(result.catalog,undefined);
      }else{
        assert.equal(result.revision,7);
        assert.equal(result.catalog.routes.length,result.groups[0].count);
      }
      assert.deepEqual(commands.splice(0),['libraryImport','subscriptionState']);
    }
  });

  test(browser+' host connection reasons are specific without relaying untrusted text',async()=>{
    const api=require('../'+browser+'-extension/v2route-ui/node-measure-client.js');
    for(const [reason,expected] of [
      ['Specified native messaging host not found.', 'NOT_FOUND'],
      ['No such native application local.v2route','NOT_FOUND'],
      ['Access to the specified native messaging host is forbidden.','FORBIDDEN'],
      ['This extension does not have permission to use native application local.v2route','FORBIDDEN'],
      ['Native host has exited.',undefined]
    ]){
      let disconnect;
      const runtime={connectNative(){return {
        onDisconnect:{addListener(fn){disconnect=fn;}},onMessage:{addListener(){}},
        postMessage(){
          const error={message:reason+' test-marker'};
          if(browser==='chrome')runtime.lastError=error;
          disconnect({error:browser==='firefox'?error:null});delete runtime.lastError;
        },disconnect(){}
      };}};
      const session=api.create({api:{runtime},commands:['getState'],raw:true});
      await assert.rejects(session.request('getState'),e=>{
        assert.equal(e.code,'COMPANION_UNAVAILABLE');
        assert.equal(e.params?.nativeReason,expected);
        assert.ok(![e.message,e.details].join(' ').includes('test-marker'));
        return true;
      });
    }
  });

  function harness(){
    const history=[],writes=[];
    let current,storageBlocked=false;
    const api={runtime:{},storage:{local:{
      set(value,reply){
        if(storageBlocked)api.runtime.lastError={message:'fixture unavailable'};
        else writes.push(value);
        reply();delete api.runtime.lastError;
      }
    }},alarms:{
      get(name,reply){reply(current);},
      create(name,details){current={name,scheduledTime:details.when};history.push(current);},
      clear(name,reply){current=undefined;reply(true);}
    }};
    return {api,history,writes,alarm:()=>current,block:flag=>{storageBlocked=flag;}};
  }
  const enabled=revision=>({revision,subscriptions:[{enabled:true,next_due:1}]});
  test(browser+' library reads cannot defer a due subscription or reinstate an older alarm',async()=>{
    const h=harness(),library=lib.create({api:h.api});
    const before=Date.now();
    await Promise.all([library.saveSchedule(enabled(3)),library.saveSchedule(enabled(4))]);
    assert.ok(h.alarm().scheduledTime>=before+60000);
    await new Promise(done=>setTimeout(done,20));
    await library.saveSchedule(enabled(4));
    assert.equal(h.history.length,1);
    assert.equal(h.writes.length,1);
    await library.saveSchedule({revision:6,subscriptions:[]});
    await library.saveSchedule(enabled(5));
    assert.equal(h.alarm(),undefined);
    assert.deepEqual(h.writes.map(x=>x[lib.SCHEDULE_KEY].enabled),[true,false]);
  });

  test(browser+' a scheduling fault cannot turn a committed creation into a failed write',async()=>{
    const h=harness(),commands=[];
    h.block(true);
    const library=lib.create({api:h.api,nativeRequest:async command=>{
      commands.push(command);
      return {...enabled(1),created_id:'subscription-synthetic'};
    }});
    const result=await library.run('v2routeSubscriptionSave',{name:'fixture'});
    assert.equal(result.created_id,'subscription-synthetic');
    assert.equal(result.schedule_error,'BROWSER_SCHEDULING_UNAVAILABLE');
    h.block(false);
    const fresh=await library.run('v2routeLibraryState');
    assert.equal(fresh.schedule_error,undefined);
    assert.equal(h.alarm().name,lib.ALARM);
    assert.deepEqual(commands,['subscriptionSave','subscriptionState']);
  });

  test(browser+' model notification is coalesced and can be unsubscribed',async()=>{
    const listeners=new Set();
    const onMessage={addListener(fn){listeners.add(fn);},removeListener(fn){listeners.delete(fn);}};
    const storageHandlers=new Set();
    global.chrome={runtime:{id:'fixture',onMessage},storage:{onChanged:{
      addListener(fn){storageHandlers.add(fn);},removeListener(fn){storageHandlers.delete(fn);}
    }}};
    if(browser==='firefox')global.browser={runtime:{getBrowserInfo(){}}};
    let count=0;
    const stop=ui.watchProfiles(()=>{count++;});
    const notify=id=>{for(const fn of listeners)fn({v2routeModelChanged:true},{id});};
    const changed=key=>{for(const fn of storageHandlers)fn({[key]:{}},'local');};
    const flush=()=>new Promise(done=>setTimeout(done,45));
    try{
      changed('unrelated');notify('other');await flush();assert.equal(count,0);
      changed('v2routeModel');
      if(browser==='firefox')notify('fixture');
      await flush();assert.equal(count,1);
      notify('fixture');await flush();assert.equal(count,2);
      stop();changed('v2routeModel');notify('fixture');await flush();
      assert.equal(count,2);
      assert.equal(listeners.size+storageHandlers.size,0);
    }finally{stop();delete global.chrome;delete global.browser;}
  });
}
