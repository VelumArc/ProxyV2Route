/* SPDX-License-Identifier: LicenseRef-MITNC-1.0
 * A native session belongs to one page/job. It never changes proxy settings. */
(function(root){
'use strict';
const NODE_COMMANDS=['nodeMeasureStart','nodeMeasurePoll','nodeMeasureCancel'];
const failure=message=>Object.assign(new Error(message),{code:'COMPANION_OPERATION_FAILED',details:message});
// Classify only browser-generated connection failures. Do not pass through
// arbitrary native output, paths or logs to the extension or diagnostics.
function connectionFailure(reason){
 const message=String(reason?.message||reason||'');
 const denied=/access to the (?:specified )?native messaging host is forbidden|does not have permission to use native application/i.test(message);
 const missing=/native messaging host not found|no such native application/i.test(message);
 const err=failure(denied?'Browser denied native host access / 浏览器拒绝访问本地组件':
  missing?'Native messaging host not found / 浏览器未找到本地组件':'Native session disconnected / 本地会话已断开');
 err.code='COMPANION_UNAVAILABLE';
 if(denied||missing)err.params={nativeReason:denied?'FORBIDDEN':'NOT_FOUND'};
 return err;
}
const PART_BYTES=512*1024, MAX_REPLY=16*1024*1024;
const waitForPart=Symbol('incomplete');
function readReply(item,message){
 const frame=message?.v2routeFrame;
 if(frame){
  const {total,offset,body}=frame;
  if(!Number.isInteger(total)||total<=2*PART_BYTES||total>MAX_REPLY||offset!==(item.offset||0)||
     item.buffer&&item.buffer.length!==total||typeof body!=='string'||body.length>4*Math.ceil(PART_BYTES/3))
   throw failure('Invalid native message sequence');
  const bytes=Uint8Array.fromBase64?Uint8Array.fromBase64(body):Uint8Array.from(atob(body),c=>c.charCodeAt(0));
  if(bytes.length!==Math.min(PART_BYTES,total-offset))throw failure('Incomplete native message');
  item.buffer??=new Uint8Array(total);
  item.buffer.set(bytes,offset);item.offset=offset+bytes.length;
  if(item.offset<total)return waitForPart;
  return JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(item.buffer));
 }
 if(item.buffer)throw failure('Interrupted native message');
 if(message?.v2routeSingleLabels){
  const rows=(message.result||message).catalog?.routes,indices=message.v2routeSingleLabels;
  if(!Array.isArray(rows)||!Array.isArray(indices)||indices.length>rows.length)throw failure('Invalid catalog');
  for(const i of indices){
   const row=rows[i];
   if(!Number.isInteger(i)||typeof row?.label!=='string'||row.chain!==undefined||row.chain_values?.length!==1||row.chain_values[0]!==row.value)
    throw failure('Invalid catalog row');
   row.chain=[row.label];
  }
  delete message.v2routeSingleLabels;
 }
 return message;
}
function createSession({api=root.chrome,commands=NODE_COMMANDS,timeoutMs=30000,raw=false}={}){
 const allowed=new Set(commands);
 let port=null,closed=false,active=null,queue=[];
 function fail(reason){
  if(closed)return;
  closed=true;
  const error=reason instanceof Error?reason:failure(String(reason||'Native session closed / 本地会话已关闭'));
  if(active){clearTimeout(active.timer);active.reject(error);active=null;}
  for(const item of queue)item.reject(error);
  queue=[];
  const previous=port;port=null;
  try{previous?.disconnect();}catch(_){}
 }
 function drain(){
  if(closed||active||!queue.length)return;
  active=queue.shift();
  active.timer=setTimeout(()=>fail(failure('Native request timed out / 本地请求超时')),timeoutMs);
  try{
   if(!port){
    port=api.runtime.connectNative('local.v2route');
    port.onDisconnect.addListener(disconnected=>{
     const reason=api.runtime.lastError||disconnected?.error||port?.error;
     fail(connectionFailure(reason));
    });
    port.onMessage.addListener(message=>{
     if(closed||!active)return;
     try{message=readReply(active,message);}
     catch(_){fail(failure('Invalid native response / 本地组件返回无效'));return;}
     if(message===waitForPart)return;
     const item=active;clearTimeout(item.timer);active=null;
     if(raw)item.resolve(message);
     else if(!message||message.ok!==true||!Object.hasOwn(message,'result')){
      const error=failure(typeof message?.error==='string'?message.error:'Invalid native response / 本地组件返回无效');
      if(typeof message?.error_code==='string')error.code=message.error_code;
      if(message?.error_params&&typeof message.error_params==='object')error.params=message.error_params;
      if(message?.error_details!==undefined)error.details=message.error_details;
      item.reject(error);
     }else item.resolve(message.result);
     drain();
    });
   }
   port.postMessage(active.settings===undefined?{command:active.command}:{command:active.command,settings:active.settings});
  }catch(e){fail(connectionFailure(e));}
 }
 function request(command,settings=raw?undefined:{}){
  if(closed)return Promise.reject(failure('Native session closed / 本地会话已关闭'));
  if(!allowed.has(command)||!(raw&&settings===undefined)&&(!settings||typeof settings!=='object'||Array.isArray(settings)))return Promise.reject(failure('Invalid native request / 本地请求无效'));
  if(queue.length>=32)return Promise.reject(failure('Too many pending requests / 等待请求过多'));
  return new Promise((resolve,reject)=>{queue.push({command,settings,resolve,reject});drain();});
 }
 return {request,close:()=>fail(failure('Native session closed / 本地会话已关闭')),get closed(){return closed;}};
}
const api={create:createSession,connectionFailure};
root.V2RNativeClient=api;
root.V2RNodeMeasure={create:options=>createSession({...options,commands:NODE_COMMANDS})};
if(typeof module==='object'&&module.exports)module.exports={...api,NODE_COMMANDS};
})(typeof globalThis==='object'?globalThis:this);

