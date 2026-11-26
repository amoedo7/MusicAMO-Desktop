(()=> {
let button=null, current="", seq=0, busy=false, last=0;
function videoUrl(){try{const u=new URL(location.href);if(u.pathname==="/watch"&&/^[\w-]{11}$/.test(u.searchParams.get("v")||""))return "https://www.youtube.com/watch?v="+u.searchParams.get("v");}catch(e){}return "";}
function paint(state,msg){
 if(!button)return;
 const exists=state==="queued"||state==="downloaded";
 button.textContent=exists?"\u2713 Ya en MusicAMO":state==="checking"?"Comprobando...":state==="adding"?"Agregando...":state==="offline"?"MusicAMO sin conexion":"+ MusicAMO";
 button.title=state==="downloaded"?"MP3 ya descargado":state==="queued"?"El enlace ya esta en la lista":msg||"Agregar enlace autorizado a MusicAMO";
 button.disabled=exists||state==="checking"||state==="adding";
 Object.assign(button.style,{borderColor:exists?"#38d9a2":state==="offline"?"#ef8296":"#65cdee",background:exists?"#123b2e":"#162334",color:exists?"#70f0b7":state==="offline"?"#ffb3c0":"#8dd9f5",cursor:button.disabled?"default":"pointer",opacity:"1"});
}
async function request(action){
 if(busy||!current||!button)return;
 busy=true; const url=current,id=++seq;last=Date.now();
 if(action==="add")paint("adding");
 try{
   const r=await chrome.runtime.sendMessage({type:"musicamo-"+action,url});
   if(id!==seq||url!==current||url!==videoUrl())return;
   paint(r?.ok?r.state:"offline",r?.msg);
 }catch(e){if(id===seq&&url===current)paint("offline","Recarga esta pagina o la extension.");}
 finally{if(id===seq)busy=false;}
}
function refresh(force=false){
 const url=videoUrl();
 if(url!==current){current=url;seq++;busy=false;last=0;button?.remove();button=null;}
 if(!url)return;
 if(!button?.isConnected){
   const host=document.querySelector("#top-level-buttons-computed")||document.querySelector("ytmusic-player-bar #right-controls");
   if(!host)return;
   button=document.createElement("button");button.type="button";
   Object.assign(button.style,{border:"1px solid",borderRadius:"18px",padding:"8px 12px",margin:"0 5px",fontWeight:"600",whiteSpace:"nowrap"});
   button.addEventListener("click",()=>request("add"));
   host.appendChild(button);paint("checking");last=0;
 }
 if(!busy&&(force||!last||(!document.hidden&&Date.now()-last>8000)))request("contains");
}
document.addEventListener("yt-navigate-finish",()=>refresh(true));
document.addEventListener("visibilitychange",()=>{if(!document.hidden)refresh(true);});
chrome.runtime.onMessage.addListener(m=>{if(m.type==="musicamo-refresh")refresh(true);});
setInterval(refresh,1200);refresh();
})();