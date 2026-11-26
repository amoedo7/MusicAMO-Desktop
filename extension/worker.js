async function call(path,body={}) {
  try {
    const config=await fetch(chrome.runtime.getURL("pairing.json"),{cache:"no-store"});
    if(!config.ok) return {ok:false,msg:"Abre MusicAMO y pulsa Agregar extension."};
    const {token}=await config.json();
    if(!token) return {ok:false,msg:"Repara la extension desde MusicAMO."};
    const r=await fetch("http://127.0.0.1:18763/"+path,{method:"POST",headers:{"Content-Type":"application/json","X-MusicAMO-Token":token},body:JSON.stringify(body),signal:AbortSignal.timeout(6000)});
    const state=await r.text();
    if(!r.ok)return {ok:false,msg:"Error "+r.status+": "+state};
    if(path==="status")return {ok:true,msg:"MusicAMO conectado"};
    if(!["queued","downloaded","missing"].includes(state))return {ok:false,msg:"Actualiza MusicAMO Desktop."};
    return {ok:true,state,msg:state==="downloaded"?"Ya descargado":state==="queued"?"Ya en MusicAMO":"Agregar a MusicAMO"};
  } catch(e){return {ok:false,msg:"Abre MusicAMO. Si sigue fallando, recarga la extension."};}
}
function supported(url){try{let u=new URL(url);return ["www.youtube.com","youtube.com","music.youtube.com","m.youtube.com","youtu.be"].includes(u.hostname)&&(u.pathname==="/watch"||u.pathname==="/playlist"||u.pathname.startsWith("/shorts/")||u.hostname==="youtu.be");}catch(e){return false;}}
async function check(url,action){return supported(url)?call(action,{url}):{ok:false,msg:"Abre un video o lista de YouTube."};}
async function badge(tabId,r){try{await chrome.action.setBadgeBackgroundColor({color:r.ok?"#18733c":"#ad304d",tabId});await chrome.action.setBadgeText({text:r.ok?(r.state==="missing"?"":"OK"):"!",tabId});await chrome.action.setTitle({title:r.msg,tabId});}catch(e){}}
chrome.action.onClicked.addListener(async tab=>{let r=await check(tab.url,"add");await badge(tab.id,r);try{await chrome.tabs.sendMessage(tab.id,{type:"musicamo-refresh"});}catch(e){}if(!r.ok)await chrome.runtime.openOptionsPage();});
chrome.runtime.onMessage.addListener((m,s,reply)=>{
 if((m.type==="musicamo-add"||m.type==="musicamo-contains")&&s.tab){
    const url=m.url||s.url||s.tab.url;
    check(url,m.type==="musicamo-add"?"add":"contains").then(r=>{badge(s.tab.id,r);reply(r);});return true;
 }
 if(m.type==="musicamo-status"&&s.url?.startsWith(chrome.runtime.getURL(""))){call("status").then(reply);return true;}
});
chrome.runtime.onInstalled.addListener(d=>{if(d.reason==="install")chrome.runtime.openOptionsPage();});
