/* Explicit entry-to-exit path editor. Draft-only until the existing Save action. */
(function(root){
  'use strict';
  function mount({host,modeHost,previewHost=host,getLocalPort=()=>null,landing,legacy,initial,draft,getCatalog,getRoute,modes:modeMemory,setRoute=()=>{},getLegacyChain,getLegacyPredecessor,setLegacyPredecessor,capable,onChange,refreshCatalog,onOrder,rpc,hiddenValues=[]}){
    const t=k=>I18n.t(k),el=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!=null)n.textContent=text;return n;};
    const modeNames={simple:'base',predecessor:'predecessor',custom:'chain'},views={base:'simple',predecessor:'predecessor',chain:'custom'};
    const memory=modeMemory||{version:1,active:modeNames[draft?.view]||(Array.isArray(initial)?'chain':getLegacyPredecessor()==='none'?'base':'predecessor'),base:{route:getRoute()},predecessor:{route:getRoute(),predecessor:draft?.predecessor??getLegacyPredecessor()},chain:{route:getRoute(),chain:draft?.items||initial||[]}};
    let view=views[memory.active],custom=view==='custom',items=memory.chain.chain.map(value=>({id:crypto.randomUUID(),value})),pickers=[],generation=0,testing=false,stopping=false,destroyed=false;
    // Older profiles can have "follow" as the unused initial value. A real
    // selection of the same entry must survive mode changes and a save.
    function selectExit(){
      const mode=modeNames[view];
      if(mode==='base'||memory.explicitExits?.includes(mode))return;
      memory.explicitExits=[...(memory.explicitExits||[]),mode].sort();
    }
    if(view!=='simple'&&getRoute()==='follow'&&memory.base.route.startsWith('node:'))selectExit();
    function remember(){
      const active=modeNames[view],route=getRoute();
      if(active==='base'&&(route==='follow'||route.startsWith('node:'))&&route!==memory.base.route){
        // Only untouched exits track a new base. Keep independent choices and
        // configured paths, including IDs temporarily absent from the catalog.
        const previous=memory.base.route,pre=memory.predecessor,chain=memory.chain;
        if(!memory.explicitExits?.includes('predecessor')&&pre.route===previous&&pre.predecessor==='none')pre.route=route;
        if(!memory.explicitExits?.includes('chain')&&chain.route===previous&&!chain.chain.length)chain.route=route;
      }
      memory.active=active;
      memory[active]={route,...(custom?{chain:items.map(item=>item.value)}:view==='predecessor'?{predecessor:getLegacyPredecessor()}:{})};
    }
    function useMode(next){
      if(view===next)return;remember();view=next;custom=view==='custom';memory.active=modeNames[view];const saved=memory[memory.active];
      // Older profiles may still contain the initial follow/empty placeholder.
      const placeholder=!saved.route||saved.route==='follow'&&(custom||saved.predecessor==='none');
      const reuse=view!=='simple'&&placeholder&&!memory.explicitExits?.includes(memory.active)&&memory.base.route.startsWith('node:');
      setRoute(reuse?memory.base.route:saved.route);
      setLegacyPredecessor(view==='predecessor'?saved.predecessor:'none');
      if(custom)items=saved.chain.map(value=>({id:crypto.randomUUID(),value}));
    }
    const shell=el('section','chain-editor'),bar=el('div','chain-toolbar'),title=el('h3','',t('chainTitle')),base=el('button','button subtle chain-mode-base',t('chainBase')),pre=el('button','button subtle chain-mode-pre',t('predecessor')),multi=el('button','button subtle chain-mode-multi',t('chainTitle')),add=el('button','button subtle',t('chainAdd')),test=el('button','button subtle',t('chainTest')),stop=el('button','button subtle',t('netStop')),status=el('p','chain-test-status'),list=el('div','chain-hops');
    base.type=pre.type=multi.type=add.type=test.type=stop.type='button';stop.hidden=true;status.setAttribute('role','status');
    add.classList.add('chain-add');test.classList.add('chain-test');stop.classList.add('chain-stop');
    const modeLabel=el('span','field-label',t('proxyType')),modes=el('div','chain-mode-actions'),tools=el('div','chain-tools');
    modeLabel.id='profile-proxy-type-label';modes.setAttribute('role','group');modes.setAttribute('aria-labelledby',modeLabel.id);
    modes.append(base,pre,multi);tools.append(add);modeHost.append(modeLabel,modes);bar.append(title,tools);shell.append(bar,list,legacy.element);host.insertBefore(shell,landing);
    const preview=el('section','editor-panel proxy-path-preview'),previewHeader=el('header','editor-panel-header'),previewList=el('ol','proxy-path-list'),previewFooter=el('footer','proxy-path-footer'),previewActions=el('div','proxy-path-actions'),previewResults=new Map(),previewByIndex=new Map();
    previewActions.append(test,stop);previewHeader.append(el('h3','',t('chain')),previewActions);previewFooter.append(status);preview.append(previewHeader,previewList,previewFooter);previewHost.append(preview);
    function connector(){const link=el('span','proxy-edit-connector');link.setAttribute('aria-hidden','true');return link;}
    const landingLink=connector(),legacyLink=connector();landing.append(landingLink);legacy.element.append(legacyLink);
    const exitTitle=landing.querySelector('.editor-panel-header'),exitHeading=landing.querySelector('.editor-panel-title h3'),badge=el('span','chain-exit-role',t('chainExitBadge')),exitStatus=el('span','chain-hop-state');const pin=document.createElementNS('http://www.w3.org/2000/svg','svg');pin.setAttribute('viewBox','0 0 24 24');pin.setAttribute('aria-hidden','true');pin.setAttribute('fill','none');pin.setAttribute('stroke','currentColor');pin.setAttribute('stroke-width','1.8');pin.setAttribute('stroke-linecap','round');pin.setAttribute('stroke-linejoin','round');
    const pinPath=document.createElementNS(pin.namespaceURI,'path');pinPath.setAttribute('d','M19 10c0 5-7 11-7 11S5 15 5 10a7 7 0 1 1 14 0ZM12 7a3 3 0 1 0 0 6 3 3 0 0 0 0-6Z');pin.append(pinPath);badge.prepend(pin);exitTitle?.append(badge);landing.append(exitStatus);landing.classList.add('chain-exit-card','proxy-row');
    function layerIcon(entry){
      const icon=el('span','panel-icon chain-layer-icon'),svg=document.createElementNS('http://www.w3.org/2000/svg','svg');icon.setAttribute('aria-hidden','true');svg.classList.add('ui-icon');
      for(const [key,value]of Object.entries({viewBox:'0 0 24 24',focusable:'false',fill:'none',stroke:'currentColor','stroke-width':'1.8','stroke-linecap':'round','stroke-linejoin':'round'}))svg.setAttribute(key,value);
      const paths=entry?['M10 3h10v18H10','M3 12h12','m11 8 4 4-4 4']:['M6 12a2 2 0 1 1-4 0 2 2 0 0 1 4 0M22 12a2 2 0 1 1-4 0 2 2 0 0 1 4 0','M6 12h12','m14 8 4 4-4 4'];
      for(const d of paths){const path=document.createElementNS(svg.namespaceURI,'path');path.setAttribute('d',d);svg.append(path);}icon.append(svg);return icon;
    }
    function localIcon(){
      const icon=el('span','panel-icon proxy-local-icon'),svg=document.createElementNS('http://www.w3.org/2000/svg','svg');icon.setAttribute('aria-hidden','true');svg.classList.add('ui-icon');
      for(const [key,value]of Object.entries({viewBox:'0 0 24 24',focusable:'false',fill:'none',stroke:'currentColor','stroke-width':'1.8','stroke-linecap':'round','stroke-linejoin':'round'}))svg.setAttribute(key,value);
      const path=document.createElementNS(svg.namespaceURI,'path');path.setAttribute('d','M5 4h14a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2ZM12 17v4M8 21h8');svg.append(path);icon.append(svg);return icon;
    }
    const names=()=>new Map(getCatalog().routes.map(r=>[r.value,r]));
    const choices=()=>custom?items.map(x=>x.value):getLegacyChain();
    const valid=()=>capable()&&/^node:[A-Za-z0-9_-]{1,128}$/.test(getRoute())&&Array.isArray(choices())&&choices().every(value=>/^node:[A-Za-z0-9_-]{1,128}$/.test(value));
    function clearStates(){
      previewResults.clear();landing.removeAttribute('data-chain-state');exitStatus.textContent='';legacy.element.removeAttribute('data-chain-state');
      for(const card of list.children){card.removeAttribute('data-chain-state');const state=card.querySelector('.chain-hop-state');if(state)state.textContent=t('chainUntested');}
      for(const row of previewByIndex.values()){row.dataset.chainState='unknown';row.querySelector('.proxy-path-state').textContent=custom?t('chainUntested'):'';}
    }
    function drawPreview(){
      previewList.replaceChildren();previewByIndex.clear();preview.dataset.mode=view;previewActions.hidden=false;
      const available=names(),path=choices(),route=getRoute(),exitRole=t(view==='custom'?'chainEgress':view==='predecessor'?'chainExit':'chainBase');
      function append(kind,value,role,label,index){
        const row=el('li','proxy-path-item'),copy=el('div','proxy-path-copy'),state=el('span','proxy-path-state');row.dataset.pathKind=kind;row.dataset.routeValue=value;
        const icon=kind==='local'?localIcon():kind==='hop'?layerIcon(index===0):landing.querySelector('.panel-icon')?.cloneNode(true)||el('span','panel-icon');icon.classList.add('proxy-path-icon');icon.setAttribute('aria-hidden','true');
        const nodeName=el('span','proxy-path-name'),node=available.get(value);
        if((kind==='hop'||kind==='exit')&&value.startsWith('node:')&&node){const flag=el('img','proxy-path-flag');flag.src=V2R.routeIcon(node);flag.alt='';nodeName.append(flag);}
        nodeName.append(el('span','proxy-path-node-label',label));copy.append(el('span','proxy-path-role',role),nodeName);row.append(icon,copy,state);previewList.append(row);
        if(Number.isInteger(index)){
          row.dataset.probeIndex=String(index);row.dataset.chainState='unknown';state.textContent=t('chainUntested');previewByIndex.set(index,row);
          if(value&&!available.has(value)){row.dataset.chainState='error';state.textContent=t('chainMissing');}
          const result=previewResults.get(index);if(result){row.dataset.chainState=result.state;state.textContent=result.text;}
        }
        return row;
      }
      const port=Number(getLocalPort()),hasPort=Number.isInteger(port)&&port>0&&port<=65535;
      const localRow=append('local','',t('localPort'),hasPort?`127.0.0.1:${port}`:'—');
      if(hasPort)localRow.querySelector('.proxy-path-node-label').classList.add('proxy-local-address');
      if(Array.isArray(path))path.forEach((value,index)=>append('hop',value,t(index===0?'chainEntry':'chainTransit')+(index<2?'':' '+index),available.has(value)?V2R.routeLabel(available.get(value)):t(value?'routeMissing':'chainChooseNode'),index));
      if(route==='follow'){
        previewList.append(el('li','proxy-path-unresolved',t('followChainHelp')));append('follow',route,exitRole,t('follow'));
      }else if(!Array.isArray(path)){
        previewList.append(el('li','proxy-path-unresolved',t('chainUnresolved')));
        if(available.has(route))append('exit',route,exitRole,V2R.routeLabel(available.get(route)));
      }else append('exit',route,exitRole,available.has(route)?V2R.routeLabel(available.get(route)):t('routeMissing'),path.length);
    }
    function invalidate(){generation++;stopping=true;clearStates();status.textContent='';if(!testing)stopping=false;}
    function publish(){remember();invalidate();onChange(custom?items.map(x=>x.value):undefined);}
    function catalog(){return {...getCatalog(),routes:getCatalog().routes.filter(r=>r.value.startsWith('node:')).map(r=>({...r,supported:r.chain_supported??r.override_supported??r.supported,reason:r.chain_supported?'':r.reason}))};}
    function paint(index,state,text){
      previewResults.set(index,{state,text});const row=previewByIndex.get(index);if(row){row.dataset.chainState=state;row.querySelector('.proxy-path-state').textContent=text;}
      const target=index===choices()?.length?landing:custom?list.children[index]:legacy.element;
      if(target){target.dataset.chainState=state;const label=target===landing?exitStatus:target.querySelector('.chain-hop-state');if(label)label.textContent=text;}
    }
    function draw(keepHops=false){
      host.classList.toggle('has-proxy-sequence',view==='predecessor'||(custom&&items.length>0));
      if(!keepHops){pickers.forEach(p=>p.destroy());pickers=[];list.replaceChildren();}
      legacy.element.hidden=view!=='predecessor';list.hidden=!custom;tools.hidden=!custom;title.hidden=!custom;bar.hidden=!custom;shell.dataset.mode=view;landing.dataset.routeView=view;badge.hidden=view==='simple';exitStatus.hidden=!custom;exitHeading.textContent=t(view==='custom'?'chainEgress':view==='predecessor'?'chainExit':'chainBase');
      base.setAttribute('aria-pressed',String(view==='simple'));pre.setAttribute('aria-pressed',String(view==='predecessor'));multi.setAttribute('aria-pressed',String(custom));
      add.disabled=!capable()||testing;test.disabled=!valid()||testing;base.disabled=testing;pre.disabled=testing;multi.disabled=!capable()||testing;
      if(!capable())status.textContent=t('chainUpgrade');
      const available=names();
      if(custom&&keepHops){
        const next=catalog();
        for(const [index,picker] of pickers.entries()){
          const value=items[index].value;
          picker.update(next,value||'unselected');
          if(value&&!available.has(value)){
            const card=list.children[index];card.dataset.chainState='error';card.querySelector('.chain-hop-state').textContent=t('chainMissing');
          }
        }
      }else if(custom){
        items.forEach((item,index)=>{
          const card=el('section','editor-panel chain-hop proxy-row'),head=el('div','editor-panel-header chain-hop-header'),icon=layerIcon(index===0),role=el('h3','',t(index===0?'chainEntry':'chainTransit')+(index<2?'':' '+index)),state=el('span','chain-hop-state'),remove=el('button','chain-remove','×'),body=el('div','editor-panel-body'),pickerHost=el('div');
          remove.type='button';remove.title=t('remove');remove.setAttribute('aria-label',t('remove')+' '+(index+1));head.append(icon,role);body.append(pickerHost);card.append(head,body,state,remove,connector());list.append(card);
          if(item.value&&!available.has(item.value)){card.dataset.chainState='error';state.textContent=t('chainMissing');}
          else state.textContent=t('chainUntested');
          remove.onclick=()=>{
            items.splice(index,1);publish();draw();
            (list.children[Math.min(index,items.length-1)]?.querySelector('.route-trigger')||add).focus();
          };
          const picker=new RoutePicker(pickerHost,{catalog:catalog(),hiddenValues,value:item.value||'unselected',placeholder:t('chainChooseNode'),onChange:r=>{item.value=r.value;publish();draw();list.children[index]?.querySelector('.route-trigger')?.focus({preventScroll:true});},onRefresh:async()=>{await refreshCatalog();return{catalog:catalog()};},onOrder:async(order,revision)=>{await onOrder(order,revision);return{catalog:catalog()};},onError:()=>{}});pickers.push(picker);
        });
      }
      if(custom&&!exitStatus.textContent)exitStatus.textContent=t('chainUntested');
      if(custom&&getRoute()==='follow'){status.textContent=t('chainSelectExit');exitStatus.textContent=t('chainSelectExitShort');}
      if(!available.has(getRoute())&&getRoute()!=='follow'){landing.dataset.chainState='error';exitStatus.textContent=t('chainMissing');}
      if(!custom&&getRoute()!=='follow'&&!Array.isArray(choices())){legacy.element.dataset.chainState='error';}
      else if(!custom&&choices()?.some(value=>!available.has(value))){legacy.element.dataset.chainState='error';}
      shell.hidden=view==='simple';drawPreview();
    }
    function useCustom(){if(capable())useMode('custom');}
    base.onclick=()=>{if(testing||view==='simple')return;useMode('simple');publish();draw();};
    pre.onclick=()=>{if(testing||view==='predecessor')return;useMode('predecessor');publish();draw();};
    multi.onclick=()=>{if(testing||custom||!capable())return;useCustom();publish();draw();};
    add.onclick=()=>{useCustom();if(!custom)return;items.push({id:crypto.randomUUID(),value:''});publish();draw();list.lastElementChild?.querySelector('button.route-trigger')?.focus();};
    async function diagnose(){
      if(testing||!valid())return;
      testing=true;stopping=false;const token=++generation,path=choices().slice(),exit=getRoute();let pendingIndex=-1;clearStates();draw();stop.hidden=false;stop.disabled=false;
      try{
        for(let index=0;index<=path.length;index++){
          if(stopping||destroyed||token!==generation)return;
          pendingIndex=index;paint(index,'checking',t('ipChecking'));status.textContent=(index+1)+' / '+(path.length+1)+' · '+t('chainTest');
          let result;
          try{result=await rpc('v2routeChainProbe',[{route:exit,chain:path,index,...(custom?{}:{predecessor:getLegacyPredecessor()})}]);}catch{result={ok:false,code:'PATH_FAILED'};}
          if(stopping||destroyed||token!==generation)return;
          if(result.code==='BUSY'){paint(index,'unknown',t('chainBusy'));status.textContent=t('chainBusy');return;}
          paint(index,result.ok?'ok':'error',result.ok?t('chainOK')+' · '+result.durationMs+' ms':t('chainFailed'));
          if(!result.ok){for(let following=index+1;following<=path.length;following++)paint(following,'blocked',t('chainBlocked'));status.textContent=t('chainFailureHelp');return;}
        }
        status.textContent=t('chainAllOK');
      }finally{testing=false;if(!destroyed){stop.hidden=true;base.disabled=false;pre.disabled=false;multi.disabled=!capable();add.disabled=!capable();test.disabled=!valid();if(stopping&&token===generation){if(pendingIndex>=0)paint(pendingIndex,'unknown',t('netStopped'));status.textContent=t('netStopped');}}stopping=false;}
    }
    test.onclick=diagnose;stop.onclick=()=>{stopping=true;stop.disabled=true;status.textContent=t('chainStopping');};
    const hidden=()=>{if(document.hidden)stopping=true;};document.addEventListener('visibilitychange',hidden);
    draw();
    return{selectExit,capture(){remember();return{view,seeded:true,predecessor:memory.predecessor.predecessor,items:memory.chain.chain.slice()};},refresh(orderOnly=false){
      if(destroyed)return;
      if(orderOnly){const next=catalog();for(const p of pickers)p.update(next,p.value);return;}
      // A catalog or exit refresh does not alter the hop list. Keep its
      // pickers mounted so the open search, selection and focus survive.
      invalidate();draw(true);
    },diagnose,destroy(){destroyed=true;stopping=true;generation++;pickers.forEach(p=>p.destroy());document.removeEventListener('visibilitychange',hidden);modeLabel.remove();modes.remove();preview.remove();previewByIndex.clear();previewResults.clear();badge.remove();exitStatus.remove();landingLink.remove();legacyLink.remove();host.classList.remove('has-proxy-sequence');}};
  }
  root.V2RChainEditor=Object.freeze({mount});
})(globalThis);
