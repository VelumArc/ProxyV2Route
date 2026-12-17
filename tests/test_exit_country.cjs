/* node --test tests/test_exit_country.cjs. All checks use packaged data. */
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const ui='../chrome-extension/v2route-ui/';
const health=require(ui+'connection-health.js');
global.V2RIP=require(ui+'ip-tools.js');
const session=new Map(),requests=[];
global.chrome={extension:{inIncognitoContext:false},storage:{session:{
  async get(key){return {[key]:session.get(key)};},
  async set(values){for(const [k,v] of Object.entries(values))session.set(k,structuredClone(v));}
}},runtime:{getManifest:()=>({version:'test'}),sendNativeMessage(host,msg,done){
  assert.equal(host,'local.v2route');
  const family=msg.settings.family;
  assert.deepEqual(msg,{command:'countryTable',settings:{family}});
  requests.push(family);
  const blob=fs.readFileSync(path.join(__dirname,'..','assets','ip-country-'+family+'.zlib'));
  done({ok:true,result:blob.toString('base64')});
}}};
global.V2R={routeIcon:({country})=>'flags/'+country+'.svg'};
require(ui+'exit-country.js');
const tick=()=>new Promise(resolve=>setImmediate(resolve));
test('only attribute probes to fixed default exits, even with rules',()=>{
  const {checksDefaultExit}=require('../chrome-extension/v2route-library.js');
  const p={profileType:'FixedProfile',bypassList:['<local>','.example.invalid']};
  assert.equal(checksDefaultExit(p),true);
  assert.equal(checksDefaultExit({...p,bypassList:['.ipify.org']}),false);
  assert.equal(checksDefaultExit({...p,_zeroRouteChoice:'follow'}),false);
  for(const profileType of ['PacProfile','SwitchProfile','SystemProfile','DirectProfile'])
    assert.equal(checksDefaultExit({profileType}),false);
  const rule=(pattern,conditionType='HostWildcardCondition')=>[{condition:{pattern,conditionType},profileName:'direct'}];
  assert.equal(checksDefaultExit({...p,rules:rule('*.example.com')}),true);
  assert.equal(checksDefaultExit({...p,rules:rule('api64.ipify.org:443')}),false);
  assert.equal(checksDefaultExit({...p,rules:rule('*','UrlWildcardCondition')}),false);
});
test('offline lookup handles both families and never sends the address to the host',async()=>{
  for(const ip of ['127.0.0.1','10.1.1.1','192.168.3.1','203.0.113.10','::1','fc00::1','2001:db8::1','fe80::1','bad','::ffff:192.0.2.1'])
    assert.equal(await V2RExitCountry.lookup(ip),'');
  assert.deepEqual(requests,[]);
  assert.equal(await V2RExitCountry.lookup('8.8.8.8'),'us');
  assert.equal(await V2RExitCountry.lookup('168.95.1.1'),'tw');
  assert.equal(await V2RExitCountry.lookup('2001:288::1'),'tw');
  assert.equal(await V2RExitCountry.lookup('2001:288:0:0:0:0:0:1'),'tw');
  assert.deepEqual(requests,[4,6]);
});
test('revision, window context and late results stay separate',async()=>{
  const f=V2RExitCountry.create(()=>{}),p={revision:'r-1',_zeroRouteChoice:'node:example'};
  const input={ip:'8.8.8.8'},state={exitRevision:p.revision};
  await f.observe(input,state,()=>false);
  assert.equal(f.metadata(p,null),null);
  await f.observe(input,state,()=>true);
  assert.equal(f.metadata(p,null).country,'us');
  assert.equal(f.metadata({...p,revision:'r-2'},null),null);
  const saved=JSON.stringify(session.get('v2routeExitFlags.normal'));
  assert.doesNotMatch(saved,/8\.8\.8\.8|node:example/);
  assert.equal(session.has('v2routeExitFlags.private'),false);
  const restored=V2RExitCountry.create(()=>{});await tick();
  assert.equal(restored.metadata(p,null).country,'us');
});
test('a pending or failed lookup cannot delay or fail a health check',async()=>{
  let state={profile:'one',exitRevision:'p-1',status:'ready',token:'one'},finish,late=false;
  const h=health.create({inspect:async()=>({...state}),probe:async()=>({ip:'8.8.8.8'}),onChange:()=>{},
    onVerified:async(result,s,live)=>{
      if(s.profile==='two')throw new Error('Missing table');
      await new Promise(resolve=>{finish=resolve;});late=live();
    }});
  await h.check();await tick();assert.equal(h.value.status,'ok');assert.equal(typeof finish,'function');
  assert.doesNotMatch(JSON.stringify(h.value),/8\.8\.8\.8/);
  state={profile:'two',exitRevision:'p-2',status:'ready',token:'two'};
  await h.check({force:true});finish();await tick();
  assert.equal(h.value.status,'ok');assert.equal(h.value.profile,'two');assert.equal(late,false);h.stop();
});
test('never associate ambiguous or pending routes with the saved profile',async()=>{
  let n=0,revision,verified=0;
  const h=health.create({inspect:async()=>({profile:'one',status:'ready',token:String(n),exitRevision:revision}),
    probe:async()=>{if(revision)n++;return {ip:'8.8.8.8'};},onChange:()=>{},onVerified:()=>verified++});
  await h.check();assert.equal(h.value.status,'ok');assert.equal(verified,0);
  revision='p-1';await h.check({force:true});await tick();
  assert.equal(h.value.code,'CHANGED');assert.equal(verified,0);h.stop();
});

test('a verified but unlocatable exit clears only the old match, including on reopen',async()=>{
  const f=V2RExitCountry.create(()=>{}),p={revision:'reset-1'},other={revision:'reset-2'};
  const record=(profile,ip,live=true)=>f.observe({ip},{exitRevision:profile.revision},()=>live);
  await record(p,'8.8.8.8');
  await record(other,'168.95.1.1');
  await record(p,'203.0.113.2',false);
  assert.equal(f.metadata(p,null).country,'us');
  await record(p,'203.0.113.2');
  const fallback={country:'jp'};
  assert.equal(f.metadata(p,fallback),fallback);
  const reopened=V2RExitCountry.create(()=>{});await tick();
  assert.equal(reopened.metadata(p,fallback),fallback);
  assert.equal(reopened.metadata(other,null).country,'tw');
});
test('a damaged table cache is replaced from the local companion and expired flags are ignored',async()=>{
  const tableName='v2routeCountryTable.test.4',flags='v2routeExitFlags.private';
  session.set(tableName,'invalid-base64!');
  session.set(flags,[{revision:'older-1',country:'us',at:Date.now()-1800001},
                     {revision:'future-1',country:'us',at:Date.now()+3600000}]);
  const script=require.resolve(ui+'exit-country.js');
  delete require.cache[script];
  chrome.extension.inIncognitoContext=true;
  require(script);
  const observed=V2RExitCountry.create(()=>{});await tick();
  for(const revision of ['older-1','future-1'])assert.equal(observed.metadata({revision},null),null);
  const n=requests.length;
  assert.equal(await V2RExitCountry.lookup('168.95.1.1'),'tw');
  assert.equal(requests.length,n+1);
  assert.notEqual(session.get(tableName),'invalid-base64!');
});
