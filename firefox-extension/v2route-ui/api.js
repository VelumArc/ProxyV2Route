/* SPDX-License-Identifier: LicenseRef-MITNC-1.0
 * V2Route UI. Background owns proxy state and native access. */
(function (root) {
  'use strict';
  const clone = value => JSON.parse(JSON.stringify(value));
  const runtime = () => root.chrome && root.chrome.runtime;
  const uiText = (key, fallback) => root.I18n?.t(key) || fallback;
  const uiError = (key,params) => Object.assign(new Error(uiText(key,key)),{uiKey:key,params});
  const errorText = error => error?.uiKey ? uiText(error.uiKey,error.uiKey) : root.I18n?.error?.(error) || uiText('nlOperationFailed','Operation failed.');
  function watchProfiles(callback,ignore=()=>false) {
    const api=runtime(), storage=root.chrome?.storage?.onChanged;
    let timer;
    const notify=()=>{
      if(ignore())return;
      if(!root.browser?.runtime?.getBrowserInfo){callback();return;}
      // A storage event and its companion notification normally arrive together.
      clearTimeout(timer);timer=setTimeout(callback,16);
    };
    const changed=(updates,area)=>{if(area==='local'&&updates.v2routeModel)notify();};
    const received=(message,sender)=>{
      if(sender?.id===api.id&&message?.v2routeModelChanged===true)notify();
    };
    storage?.addListener(changed);api?.onMessage?.addListener(received);
    return ()=>{clearTimeout(timer);storage?.removeListener(changed);api?.onMessage?.removeListener(received);};
  }
  function rpc(method, args = []) {
    return new Promise((resolve, reject) => {
      if (!runtime()) return reject(uiError('backgroundUnavailable'));
      runtime().sendMessage({method, args}, response => {
        const transport = runtime().lastError;
        if (transport) return reject(Object.assign(uiError('backgroundUnavailable'),{details:transport.message||String(transport)}));
        const error = response && response.error;
        if (error) return reject(Object.assign(new Error(error.message || error.reason || String(error)),{code:error.code,params:error.params,details:error.details??error.message??error.reason??String(error)}));
        if (!response) return reject(uiError('backgroundNoResponse'));
        resolve(response.result);
      });
    });
  }
  function diagnosticText(error, command) {
    const scrub = value => String(value || '').slice(0,4096)
      .replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g,'')
      .replace(/\b(authorization|proxy-authorization|cookie|set-cookie)\b["']?\s*[:=][^\r\n]*/gi,(_match,key)=>key+'=[redacted]')
      .replace(/\b[A-Za-z][A-Za-z0-9+.-]*:\/\/[^\s"'<>]+/g,'[redacted URL]')
      .replace(/\b(password|passwd|token|secret|authorization|cookie|username|user|api[-_]?key|private[-_]?key|uuid)\b["']?\s*[:=]\s*(?:"[^"]*"|'[^']*'|[^\s,;]+)/gi,(_match,key)=>key+'=[redacted]')
      .replace(/\b[A-Z]:[\\/][^\r\n"'<>]*/gi,'[redacted path]')
      .replace(/\\\\[^\r\n"'<>]*/g,'[redacted path]')
      .replace(/\bnode:[^\s,;"']+/g,'node:[redacted]')
      .replace(/\[?[A-Fa-f0-9]*:[A-Fa-f0-9:]+(?:%[A-Za-z0-9]+)?\]?/g,value=>(value.match(/:/g)||[]).length>=2?'[redacted IP]':value)
      .replace(/\b(?:\d{1,3}\.){3}\d{1,3}\b/g,'[redacted IP]');
    const candidate=error?.params?.command||command;
    return JSON.stringify({code:/^[A-Z][A-Z0-9_]{0,95}$/.test(error?.code||'')?error.code:error?.uiKey||'',
      details:scrub(error?.details||error?.message),host:'local.v2route',
      command:['getState','coreStatus','installCore'].includes(candidate)?candidate:'',
      extension:runtime()?.id||'',version:runtime()?.getManifest?.().version||''},null,2);
  }
  function diagnostic(error, command) {
    const box=document.createElement('details'),summary=document.createElement('summary'),text=document.createElement('textarea'),copy=document.createElement('button');
    box.className='native-diagnostic';text.readOnly=true;text.rows=5;text.spellcheck=false;text.value=diagnosticText(error,command);
    copy.type='button';copy.className='button subtle';box.append(summary,text,copy);
    box.refreshLabels=()=>{summary.textContent=uiText('details','Details');text.setAttribute('aria-label',summary.textContent);copy.textContent=uiText('ipReport','Copy redacted report');};
    copy.onclick=async()=>{if(copy.disabled)return;copy.disabled=true;const message=root.V2RFeedback?.begin(copy,{key:copy});
      try{await navigator.clipboard.writeText(text.value);if(box.isConnected)message?.success('ipCopied');}
      catch(_){if(box.isConnected){text.focus();text.select();message?.show({key:'nlOperationFailed'},'error');}}
      finally{copy.disabled=false;}
    };
    box.refreshLabels();return box;
  }
  function readProfileState() {
    return rpc('getState', [['availableProfiles', 'appliedIcon', 'currentProfileName', 'currentProfileApplied', 'isSystemProfile', 'proxyNotControllable', 'zeroRouteError','zeroRouteErrorInfo']]);
  }
  async function read() {
    // The state already contains the profiles from the same snapshot. Reading
    // them again can pair another window's edits with an older active profile.
    const state = await readProfileState();
    const options=state.availableProfiles
      ?Object.fromEntries(Object.entries(state.availableProfiles).map(([name,p])=>['+'+name,{...p}]))
      :await rpc('getAll');
    return {options, state};
  }
  // Paint saved choices without waiting for background proxy restoration.
  // Selection and switching still require the authoritative background state.
  function popupProfiles() {
    return new Promise(resolve => {
      try {
        chrome.storage.local.get('v2routeModel', value => {
          if (chrome.runtime.lastError) return resolve({});
          const saved = value?.v2routeModel?.profiles;
          if (!saved || typeof saved !== 'object' || Array.isArray(saved)) return resolve({});
          resolve(Object.fromEntries(Object.entries(saved)
            .filter(([name, profile]) => profile && typeof profile === 'object' &&
              !Array.isArray(profile) && profile.name === name && !name.startsWith('_'))
            .map(([name, profile]) => ['+' + name, profile])));
        });
      } catch (_) { resolve({}); }
    });
  }
  function prefsGet(strict=false) {
    return new Promise((resolve,reject) => {
      try {
        chrome.storage.local.get('v2routeUi', value => {
          if (chrome.runtime.lastError) return strict?reject(new Error(chrome.runtime.lastError.message)):resolve({});
          const saved = value?.v2routeUi;
          resolve(saved && typeof saved === 'object' && !Array.isArray(saved) ? saved : {});
        });
      } catch (error) { if(strict)reject(error);else resolve({}); }
    });
  }
  function updatePrefs(patch) {
    // An open options page, popup and notices can all write preferences.
    // A failed read must not turn a partial edit into an empty replacement.
    const merge=async()=>{
      const latest=await prefsGet(true);
      const next={...latest,...patch(latest)};
      await prefsSet(next);
      return next;
    };
    return globalThis.navigator?.locks?.request
      ? navigator.locks.request('v2route-ui-preferences',merge) : merge();
  }
  function prefsSet(value) { return new Promise((resolve, reject) => chrome.storage.local.set({v2routeUi:value}, () => chrome.runtime.lastError ? reject(Object.assign(new Error(chrome.runtime.lastError.message),{details:chrome.runtime.lastError.message})) : resolve())); }
  function profiles(options) { return Object.keys(options || {}).filter(k => k[0] === '+' && options[k] && !options[k].builtin && !options[k].name.startsWith('_')).map(k => options[k]); }
  function groups(routes, order = []) {
    const items = new Map(), positions = new Map(order.map((v, i) => [v, i]));
    for (const route of routes || []) {
      if (route.value === 'follow' || route.value === 'manual') continue;
      const id = route.group_id || route.source || 'local';
      // Only this reserved native group is application-owned. Subscription and
      // user labels remain exact, even when they happen to contain both languages.
      const name = route.group_key ? uiText(route.group_key,route.group||'') : route.source === 'local' && id === 'local-imports' ? uiText('imported', 'Imported') : route.group || uiText(route.source === 'local' ? 'imported' : 'ungrouped', route.source === 'local' ? 'Imported' : 'Ungrouped');
      if (!items.has(id)) items.set(id, {id, name, routes:[]});
      items.get(id).routes.push(route);
    }
    return [...items.values()].sort((a,b) => (positions.get(a.id) ?? 10000) - (positions.get(b.id) ?? 10000));
  }
  function move(order, id, target, after) {
    if (id === target || !order.includes(id) || !order.includes(target)) return order.slice();
    const result = order.filter(x => x !== id), at = result.indexOf(target) + (after ? 1 : 0);
    result.splice(at, 0, id); return result;
  }
  // Matches the bundled flag-icons assets; unknown values never become paths.
  const flagCountries=new Set('ad ae af ag ai al am ao aq ar as at au aw ax az ba bb bd be bf bg bh bi bj bl bm bn bo bq br bs bt bv bw by bz ca cc cd cf cg ch ci ck cl cm cn co cp cr cu cv cw cx cy cz de dg dj dk dm do dz ec ee eg eh er es et eu fi fj fk fm fo fr ga gb gd ge gf gg gh gi gl gm gn gp gq gr gs gt gu gw gy hk hm hn hr ht hu ic id ie il im in io iq ir is it je jm jo jp ke kg kh ki km kn kp kr kw ky kz la lb lc li lk lr ls lt lu lv ly ma mc md me mf mg mh mk ml mm mn mo mp mq mr ms mt mu mv mw mx my mz na nc ne nf ng ni nl no np nr nu nz om pa pc pe pf pg ph pk pl pm pn pr ps pt pw py qa re ro rs ru rw sa sb sc sd se sg sh si sj sk sl sm sn so sr ss st sv sx sy sz tc td tf tg th tj tk tl tm tn to tr tt tv tw tz ua ug um un us uy uz va vc ve vg vi vn vu wf ws xk ye yt za zm zw'.split(' '));
  const countryCode=value=>{const code=String(value||'').toLowerCase();return flagCountries.has(code)?code:'';};
  const countryAliases={tw:['台湾','台灣','Taiwan'],hk:['香港','Hong Kong'],mo:['澳门','澳門','Macao','Macau'],cn:['中国','中國','China'],jp:['日本','Japan'],sg:['新加坡','Singapore'],us:['美国','美國','United States','USA'],gb:['英国','英國','United Kingdom','UK'],kr:['韩国','韓國','South Korea'],de:['德国','德國','Germany'],fr:['法国','法國','France'],ca:['加拿大','Canada'],au:['澳大利亚','澳洲','Australia'],nl:['荷兰','荷蘭','Netherlands'],ru:['俄罗斯','俄羅斯','Russia'],ph:['菲律宾','菲律賓','Philippines'],in:['印度','India'],th:['泰国','泰國','Thailand'],vn:['越南','Vietnam']};
  function labelCountry(label){
    const text=String(label||'').trim(),flags=[...text.matchAll(/[\u{1F1E6}-\u{1F1FF}]{2}/gu)];
    const flag=flags.length===1&&flags[0].index===0?countryCode([...flags[0][0]].map(c=>String.fromCharCode(c.codePointAt(0)-0x1f1e6+97)).join('')):'';
    if(flags.length&&!flag)return '';
    const found=new Set(),prefixes=new Set();
    for(const [code,aliases]of Object.entries(countryAliases))for(const alias of aliases){
      const latin=/^[a-z]/i.test(alias),pattern=latin?'(^|[^A-Za-z])'+alias+'(?=$|[^A-Za-z])':alias;
      if(new RegExp(pattern,'i').test(text))found.add(code);
      if(new RegExp('^'+alias+(latin?'(?=$|[^A-Za-z])':'(?=$|[\\s\\d·_\\-/（(]|测试|測試|节点|節點|线路|線路)'),'i').test(text))prefixes.add(code);
    }
    if(flag)return [...found].every(code=>code===flag)?flag:'';
    return found.size===1&&prefixes.size===1?[...prefixes][0]:'';
  }
  function routeIcon(route) {
    const country = countryCode(route && route.country);
    if (route && route.value === 'follow') return 'icons/follow.svg';
    return country ? '../v2route-assets/flags/' + country + '.svg' : 'icons/route.svg';
  }
  function profileIcon(profile,metadata) {
    if(!profile)return '';
    if(profile.profileType==='DirectProfile')return 'icons/direct.svg';
    if(profile.profileType==='SystemProfile')return '';
    if (profile && (profile._zeroRouteChoice === 'follow' || profile._zeroRouteIcon === 'zero-assets/v2rayn.png')) return 'icons/follow.svg';
    if(metadata&&metadata.choice===profile._zeroRouteChoice)return routeIcon({country:metadata.country});
    const savedFlag=String(profile._zeroRouteIcon||'').match(/^(?:v2route-assets|zero-assets)\/flags(?:-png)?\/([a-z]{2})\.(?:svg|png)$/i);
    const country=countryCode(profile._zeroRouteCountry)||countryCode(savedFlag?.[1]);
    if(country)return routeIcon({country});
    // Legacy profiles predate country metadata. Only explicit, unambiguous
    // country prefixes on a managed node are used; no IP geography is guessed.
    if(profile._zeroRouteChoice?.startsWith('node:'))return routeIcon({country:labelCountry(profile.name)});
    return profile._zeroRouteIcon==='v2route-ui/icons/route.svg'?'icons/route.svg':'';
  }
  function routeLabel(route) {
    // Localize by reserved identity, never by matching or splitting user text.
    if (route?.value === 'follow') return uiText('follow', 'Follow v2rayN');
    if (route?.value === 'manual') return uiText('manual', 'Manual proxy');
    if (route?.label_key) return uiText(route.label_key,route.label||'');
    return String(route && (route.label || route.name) || '').replace(/^(?:[\u{1F1E6}-\u{1F1FF}]{2}\s*)+/u, '').trim();
  }
  function routeProtocol(route){
    if(route?.protocol_key)return uiText(route.protocol_key,route.protocol||'');
    const protocol=route?.protocol||'';
    return ({hysteria:'Hysteria2',hysteria2:'Hysteria2',hy2:'Hysteria2',wireguard:'WireGuard',masque:'MASQUE'})[protocol.toLowerCase()]||protocol;
  }
  function routeSearch(route){
    const protocol=routeProtocol(route);
    return [routeLabel(route),route.suggested_label,protocol,protocol==='Hysteria2'?'HY2 Hysteria 2':''].filter(Boolean).join(' ').toLocaleLowerCase();
  }
  function routeReason(route){
    const code=route?.reasonCode,field=route?.reasonParams?.field;
    const message=code?errorText({code,params:route.reasonParams}):uiText('unavailable','Unavailable');
    if(code==='NATIVE_ROUTE_UNAVAILABLE'&&field){
      const detail=field==='public VLESS without transport security'?'VLESS · TLS / REALITY':field;
      return uiText('unavailable','Unavailable')+' · '+detail;
    }
    if(code==='NATIVE_UNSUPPORTED_TYPE'||code==='NATIVE_UNSUPPORTED_CUSTOM'){
      return [routeProtocol(route),message,uiText('follow','Follow v2rayN')].filter(Boolean).join(' · ');
    }
    return message;
  }
  const routeGroup=route=>route?.group_key?uiText(route.group_key,route.group||''):route?.group_id==='local-imports'?uiText('imported','Imported'):route?.group||'';
  root.V2R = {rpc, watchProfiles, read, readProfileState, clone, popupProfiles, prefsGet, prefsSet, updatePrefs, profiles, groups, move, routeIcon, profileIcon, routeLabel,routeReason,routeProtocol,routeSearch,routeGroup,uiError,errorText,diagnosticText,diagnostic};
  if (typeof module === 'object') module.exports = root.V2R;
})(typeof globalThis === 'object' ? globalThis : this);
