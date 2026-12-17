/* User-initiated download only. Never open, execute or install code. */
(function(root){
  'use strict';
  const repo='https://github.com/VelumArc/ProxyV2Route';
  const releases='https://api.github.com/repos/VelumArc/ProxyV2Route/releases';
  const origins=['https://api.github.com/*','https://release-assets.githubusercontent.com/*'];
  const filename=v=>'Proxy-V2Route-Setup-'+v+'-Windows-x64.exe';
  const direct=v=>repo+'/releases/download/v'+v+'/'+filename(v);
  function grant(){
    return new Promise(resolve=>chrome.permissions.request({origins},ok=>resolve(!chrome.runtime.lastError&&ok)));
  }
  async function download(version,controller,progress){
    if(!/^\d+(?:\.\d+){1,3}$/.test(version))throw new Error('Version');
    const {signal}=controller;
    let timeout;
    const keepAlive=()=>{clearTimeout(timeout);timeout=setTimeout(()=>controller.abort(),30000);};
    const options={signal,credentials:'omit',referrerPolicy:'no-referrer',cache:'no-store'};
    try{
      keepAlive();
      const listing=await fetch(releases+'/tags/v'+version,{...options,redirect:'error'});
      if(!listing.ok)throw new Error('Release');
      const release=await listing.json();
      const asset=release.assets?.find(a=>a.name===filename(version));
      if(release.draft||release.prerelease||release.tag_name!=='v'+version||
        asset?.state!=='uploaded'||asset.browser_download_url!==direct(version)||
        !Number.isSafeInteger(asset.id)||asset.id<=0||!Number.isSafeInteger(asset.size)||
        asset.size<2||asset.size>128*1024*1024||!/^sha256:[a-f0-9]{64}$/.test(asset.digest))throw new Error('Asset');
      const {size}=asset,expected=asset.digest.slice(7);
      progress(0,size);
      keepAlive();
      // Build the asset URL ourselves. Do not use an arbitrary URL returned
      // by the API or pass browser credentials along with the request.
      const response=await fetch(releases+'/assets/'+asset.id,{...options,headers:{Accept:'application/octet-stream'}});
      if(!response.ok||!origins.includes(new URL(response.url).origin+'/*'))throw new Error('Origin');
      const bytes=new Uint8Array(size),reader=response.body.getReader();
      let offset=0;
      for(;;){
        const {done,value}=await reader.read();
        if(done)break;
        if(signal.aborted||offset+value.length>size)throw new Error('Length');
        bytes.set(value,offset);offset+=value.length;keepAlive();progress(offset,size);
      }
      if(offset!==size||bytes[0]!==77||bytes[1]!==90)throw new Error('Installer');
      const hash=await crypto.subtle.digest('SHA-256',bytes);
      const digest=Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join('');
      if(signal.aborted||digest!==expected)throw new Error('SHA-256');
      return {bytes,digest};
    }catch(e){controller.abort();throw e;}finally{clearTimeout(timeout);}
  }
  function save(bytes,name){
    const url=URL.createObjectURL(new Blob([bytes],{type:'application/octet-stream'}));
    const anchor=document.createElement('a');
    anchor.href=url;anchor.download=name;document.body.append(anchor);
    try{anchor.click();}finally{anchor.remove();setTimeout(()=>URL.revokeObjectURL(url),60000);}
  }
  const el=(tag,cls,text='')=>{const node=document.createElement(tag);node.className=cls;node.textContent=text;return node;};
  function link(text,href){
    const a=el('a','text-link',text);a.href=href;a.target='_blank';a.rel='noopener noreferrer';return a;
  }
  let panel,request=null,stage='',digest='',received=0,size=0,expectInstall=false;
  function paint(){
    if(!panel?.isConnected)return;
    const t=I18n.t;
    panel.action.textContent=t(request?'cancel':'setupStepOne');
    panel.progress.hidden=!request;
    panel.progress.setAttribute('aria-label',t('setupStepOne'));
    if(size){panel.progress.max=size;panel.progress.value=received;}
    else panel.progress.removeAttribute('value');
    const mb=n=>(n/1048576).toFixed(1);
    panel.amount.textContent=size?Math.floor(received*100/size)+'% · '+mb(received)+' / '+mb(size)+' MiB':'';
    panel.status.textContent=stage?t(stage):'';
    panel.status.classList.toggle('error',stage==='setupDownloadNote');
    panel.hash.hidden=!digest;panel.hash.textContent=digest?'SHA-256  '+digest:'';
  }
  async function start(version){
    if(request){request.abort();request=null;stage='';size=0;paint();return;}
    const own=request=new AbortController();
    stage='core_installing';size=0;digest='';paint();
    try{
      if(!await grant())throw new Error('Permission');
      if(own!==request)return;
      const file=await download(version,own,(n,total)=>{
        if(own!==request)return;
        if(size&&n!==total&&Math.floor(received*100/size)===Math.floor(n*100/total))return;
        received=n;size=total;paint();
      });
      if(own!==request)return;
      save(file.bytes,filename(version));
      digest=file.digest;stage='setupStepTwo';expectInstall=true;
    }catch(_){if(own===request){stage='setupDownloadNote';size=0;}}
    finally{if(own===request){request=null;paint();}}
  }
  function mount(host,check){
    const t=I18n.t,v=chrome.runtime.getManifest().version;
    const box=panel=el('section','card setup-card');
    const heading=el('div','setup-heading'),actions=el('div','setup-actions'),info=el('div','setup-info');
    const title=el('h2','',t('setupTitle'));
    info.append(title,el('span','muted','Windows 10 / 11 · x64 · v'+v));
    box.action=el('button','button primary');box.action.type='button';box.action.onclick=()=>start(v);
    actions.append(box.action,check);heading.append(info,actions);
    const source=link(repo,repo);
    const origin=el('div','setup-origin',t('source')+' · GitHub Releases');
    origin.append(el('span','','api.github.com → release-assets.githubusercontent.com'));
    const more=el('div','setup-links'),offline=link(filename(v)+' ↗',direct(v));
    offline.onclick=()=>{expectInstall=true;};
    more.append(link(t('downloadCompanion'),repo+'/blob/main/INSTALL.md#windows-companion'),offline);
    box.progress=el('progress','');box.amount=el('span','setup-size');box.status=el('span','setup-message');
    box.status.setAttribute('role','status');
    box.hash=el('code','setup-sha');
    const status=el('div','setup-state');status.append(box.status,box.amount);
    const code=el('div','setup-code',t('githubSource')+' · ');code.append(source);
    box.append(heading,el('p','setup-disclosure',t('setupIntro')),code,origin,box.progress,status,box.hash,
      el('p','muted setup-offline',t('setupStepThree')),more);
    host.append(box);paint();
  }
  function connected(){
    request?.abort();request=null;stage='';digest='';size=0;expectInstall=false;panel=null;
  }
  function awaitingReturn(){return panel?.isConnected&&expectInstall&&!request;}
  root.V2RSetup={mount,connected,awaitingReturn,download};
})(globalThis);
