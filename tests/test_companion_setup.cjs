/* node --test tests/test_companion_setup.cjs. Uses inert synthetic bytes. */
const {test}=require('node:test');
const assert=require('node:assert/strict'),{createHash}=require('node:crypto');
require('../chrome-extension/v2route-ui/companion-setup.js');
const version='1.2.76',name='Proxy-V2Route-Setup-'+version+'-Windows-x64.exe';
const content=new TextEncoder().encode('MZ inert installer test data');
const digest='sha256:'+createHash('sha256').update(content).digest('hex');
const base='https://api.github.com/repos/VelumArc/ProxyV2Route/releases';
function fixture({asset={},release={},host='release-assets.githubusercontent.com',file=content}={}){
  const calls=[];
  global.fetch=async(url,options)=>{
    calls.push(url);
    assert.equal(options.credentials,'omit');
    assert.equal(options.referrerPolicy,'no-referrer');
    if(calls.length===1){
      assert.equal(url,base+'/tags/v'+version);assert.equal(options.redirect,'error');
      return Response.json({tag_name:'v'+version,draft:false,prerelease:false,assets:[{
        state:'uploaded',name,browser_download_url:'https://github.com/VelumArc/ProxyV2Route/releases/download/v'+version+'/'+name,
        id:7,digest,size:content.length,...asset}],...release});
    }
    assert.equal(url,base+'/assets/7');assert.equal(options.headers.Accept,'application/octet-stream');
    const response=new Response(new ReadableStream({start(c){
      c.enqueue(file.subarray(0,4));c.enqueue(file.subarray(4));c.close();
    }}));
    Object.defineProperty(response,'url',{value:'https://'+host+'/fixture'});
    return response;
  };
  return calls;
}
test('fixed official asset only, streamed progress, exact bytes and SHA-256',async()=>{
  const calls=fixture(),progress=[];
  const r=await V2RSetup.download(version,new AbortController(),(n,total)=>progress.push([n,total]));
  assert.equal(calls.length,2);
  assert.deepEqual(progress,[0,4,content.length].map(n=>[n,content.length]));
  assert.deepEqual(r.bytes,content);assert.equal(r.digest,digest.slice(7));
});
test('never offer invalid, swapped, truncated or oversized downloads',async()=>{
  for(const bad of [
    {release:{tag_name:'v0.0.0'}},{release:{draft:true}},{release:{prerelease:true}},
    {asset:{id:0}},{asset:{browser_download_url:'https://example.invalid/file'}},
    {asset:{state:'open'}},{asset:{digest:null}},{asset:{size:1024**3}},
    {asset:{digest:'sha256:'+'0'.repeat(64)}},{host:'release-assets.githubusercontent.com.invalid'},
    {file:content.slice(0,-1)},{file:new Uint8Array(content.length+1)},{file:new Uint8Array(content.length)}
  ]){
    fixture(bad);await assert.rejects(V2RSetup.download(version,new AbortController(),()=>{}));
  }
});
test('cancel is terminal even when the transport ignores the abort',async()=>{
  fixture();const a=new AbortController();
  await assert.rejects(V2RSetup.download(version,a,n=>{if(n)a.abort();}));
});
