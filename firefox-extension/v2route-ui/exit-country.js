/* DB-IP Lite, CC BY 4.0. See NOTICES.md and build_country.py. */
(function(root){
  'use strict';
  // The native app supplies the same public table to every browser. No
  // address, node identifier or profile name leaves the popup for lookup.
  const tables=new Map(),session=(root.browser||root.chrome)?.storage?.session;
  const key='v2routeExitFlags.'+(root.chrome?.extension?.inIncognitoContext?'private':'normal');
  const lifetime=30*60*1000;
  async function read(name){try{return (await session?.get(name))?.[name];}catch(_){return undefined;}}
  async function save(name,value){try{await session?.set({[name]:value});}catch(_){/* Memory only. */}}
  function request(family){
    return new Promise((resolve,reject)=>{
      const timer=setTimeout(reject,2500);
      chrome.runtime.sendNativeMessage('local.v2route',{command:'countryTable',settings:{family}},reply=>{
        clearTimeout(timer);
        if(chrome.runtime.lastError||!reply?.ok)reject();else resolve(reply.result);
      });
    });
  }
  async function decode(text,width){
    if(typeof text!=='string'||text.length>1000000)throw new Error('Invalid country table');
    const packed=Uint8Array.fromBase64?Uint8Array.fromBase64(text):Uint8Array.from(atob(text),c=>c.charCodeAt(0));
    const stream=new Blob([packed]).stream().pipeThrough(new DecompressionStream('deflate'));
    const data=new Uint8Array(await new Response(stream).arrayBuffer());
    const count=(data.length-517)/(width+1);
    if(String.fromCharCode(...data.subarray(0,4))!=='V2C1'||data[4]!==width||
      !Number.isInteger(count)||count<1||count>1000000)throw new Error('Invalid country table');
    return {data,count};
  }
  async function load(width){
    const family=width===4?4:6;
    const name='v2routeCountryTable.'+chrome.runtime.getManifest().version+'.'+family;
    const cached=await read(name);
    if(cached){
      try{return await decode(cached,width);}catch(_){/* Retry with the local copy. */}
    }
    const text=await request(family),table=await decode(text,width);
    void save(name,text);
    return table;
  }
  async function lookup(ip){
    const bytes=V2RIP.addressBytes(ip);
    if(!bytes)return '';
    const [a,b,c,d]=bytes,width=bytes.length;
    // Do not display approximate flags for non-public or documentation ranges.
    if(width===4?(a===0||a===10||a===127||a>=224||a===100&&(b&192)===64||
      a===169&&b===254||a===172&&(b&240)===16||a===192&&(b===168||b===0&&(c===0||c===2))||
      a===198&&(b===18||b===19||b===51&&c===100)||a===203&&b===0&&c===113):
      ((a&224)!==32||a===32&&b===1&&c===13&&d===184||a===63&&b===255&&(c&240)===0))return '';
    if(!tables.has(width))tables.set(width,load(width).catch(e=>{tables.delete(width);throw e;}));
    const {data,count}=await tables.get(width);
    // Columnar start addresses compress well. Compare only the bytes needed
    // to find the last start at or below the checked address.
    let lo=0,hi=count;
    while(lo+1<hi){
      const mid=(lo+hi)>>>1;
      let diff=0;
      for(let i=0;i<width&&!diff;i++)diff=data[517+i*count+mid]-bytes[i];
      if(diff<=0)lo=mid;else hi=mid;
    }
    const offset=5+2*data[517+width*count+lo];
    const code=String.fromCharCode(data[offset],data[offset+1]).toLowerCase();
    return code!=='zz'&&/^[a-z]{2}$/.test(code)?code:'';
  }
  const valid=(entry,now)=>entry&&/^[a-z]{2}$/.test(entry.country)&&entry.at<=now&&now-entry.at<lifetime;
  function create(redraw){
    const flags=new Map();
    const restore=read(key).then(records=>{
      for(const row of Array.isArray(records)?records:[]){
        if(valid(row,Date.now())&&!flags.has(row.revision))flags.set(row.revision,row);
      }
      if(flags.size)redraw();
    });
    function metadata(profile,fallback){
      const entry=flags.get(profile?.revision);
      return valid(entry,Date.now())?{choice:profile._zeroRouteChoice,country:entry.country}:fallback;
    }
    async function observe(result,state,live){
      const revision=state.exitRevision;
      if(!/^[a-z0-9]+-[a-z0-9]+$/i.test(revision)||revision.length>64)return;
      const country=await lookup(result.ip).catch(()=>'');
      await restore;
      if(!live())return;
      const at=Date.now();
      // A rotating exit can become unlocatable without changing the profile.
      if(country&&V2R.routeIcon({country})!=='icons/route.svg')flags.set(revision,{revision,country,at});
      else if(!flags.delete(revision))return;
      redraw();
      if(live())void save(key,[...flags.values()].filter(x=>valid(x,at)).sort((a,b)=>b.at-a.at).slice(0,128));
    }
    return {metadata,observe};
  }
  root.V2RExitCountry={create,lookup};
})(globalThis);
