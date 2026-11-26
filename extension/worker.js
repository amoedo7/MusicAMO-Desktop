async function call(path,body={}) {
  try {
    const config=await fetch(chrome.runtime.getURL("pairing.json"),{cache:"no-store"});
    if(!config.ok) return {ok:false,msg:"Abre MusicAMO y pulsa Agregar extension."};
    const {token}=await config.json();
    if(!token) return {ok:false,msg:"Repara la extension desde MusicAMO."};
    const r=await fetch("http://127.0.0.1:18763/"+path,{method:"POST",headers:{"Content-Type":"application/json","X-MusicAMO-Token":token},body:JSON.stringify(body),signal:AbortSignal.timeout(5000)});
    return {ok:r.ok,msg:r.ok?(path==="status"?"MusicAMO conectado":"Agregado a MusicAMO"):"Error "+r.status+": "+await r.text()};
  } catch(e){return {ok:false,msg:"Abre MusicAMO. Si sigue fallando, recarga la extension."};}
}
function supported(url){try{let u=new URL(url);return ["www.youtube.com","youtube.com","music.youtube.com","m.youtube.com","youtu.be"].includes(u.hostname)&&(u.pathname==="/watch"||u.pathname==="/playlist"||u.pathname.startsWith("/shorts/")||u.hostname==="youtu.be");}catch(e){return false;}}
async function add(url){return supported(url)?call("add",{url}):{ok:false,msg:"Abre un video o lista de YouTube."};}
chrome.action.onClicked.addListener(async tab=>{let r=await add(tab.url);await chrome.action.setBadgeBackgroundColor({color:r.ok?"#18733c":"#ad304d",tabId:tab.id});await chrome.action.setBadgeText({text:r.ok?"OK":"!",tabId:tab.id});await chrome.action.setTitle({title:r.msg,tabId:tab.id});if(!r.ok)await chrome.runtime.openOptionsPage();});
chrome.runtime.onMessage.addListener((m,s,reply)=>{if(m.type==="musicamo-add"&&s.tab){add(s.tab.url).then(r=>reply(r.msg));return true;}if(m.type==="musicamo-status"&&s.url?.startsWith(chrome.runtime.getURL(""))){call("status").then(reply);return true;}});
chrome.runtime.onInstalled.addListener(()=>{chrome.runtime.openOptionsPage();});
