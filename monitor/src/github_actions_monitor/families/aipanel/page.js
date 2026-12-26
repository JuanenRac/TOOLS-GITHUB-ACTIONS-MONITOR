/* Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
   GPL-3.0-or-later - see LICENSE */
/* The AI tab: what the AI of the monitor has said, what it spent today and a box to send it a message (the same route as the free chat). Every text of a model or a repository is shown as plain text. */
(function(){
  if(typeof LITE!=="undefined"&&LITE)return;
  let at=0,history=[];
  function el(tag,text,cls){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n}
  async function post(path,body){
    const t=await (await fetch("/api/session-token",{cache:"no-store"})).json();
    const r=await fetch(path,{method:"POST",headers:{"Content-Type":"application/json","X-Monitor-Token":t.token||""},body:JSON.stringify(body)});
    return r.json();
  }
  function build(body){
    const spend=el("p",undefined,"aip-spend"),parts=el("p",undefined,"aip-spend mut"),note=el("p",undefined,"aip-note"),list=el("div",undefined,"aip-list");
    const form=el("div",undefined,"aip-form"),label=el("label",T("ui.aipanel.message")),input=el("input"),send=el("button",T("ui.aipanel.send")),out=el("p");
    input.type="text";input.maxLength=2000;input.id="aip-msg";send.type="button";out.setAttribute("role","status");list.setAttribute("role","log");
    label.append(input);form.append(label,send);
    const go=async()=>{
      const message=input.value.trim();
      if(!message||send.disabled)return;
      send.disabled=true;out.textContent=T("ui.aipanel.waiting");
      try{
        const j=await post("/api/assistant/chat",{message:message,history:history});
        if(!j.ok)out.textContent=T("ui.aipanel.refused",{reason:j.error||j.reason||"?"});
        else{history=history.concat({role:"user",text:message},{role:"assistant",text:j.text.slice(0,2000)}).slice(-6);input.value="";out.textContent=(j.proposals||[]).length?T("ui.aipanel.w_proposals",{n:j.proposals.length}):"";at=0;draw()}
      }catch(e){out.textContent=T("ui.aipanel.refused",{reason:"network"})}
      send.disabled=false;
    };
    send.addEventListener("click",go);
    input.addEventListener("keydown",e=>{if(e.key==="Enter")go()});
    const clear=el("button",T("ui.aipanel.clear"),"aip-clear");clear.type="button";
    clear.addEventListener("click",async()=>{
      if(!await askConfirm(T("ui.aipanel.clear_confirm"),{danger:true}))return;
      try{await post("/api/aipanel/clear",{})}catch(e){}
      at=0;draw();
    });
    body.append(spend,parts,note,form,el("p",T("ui.aipanel.hint"),"mut"),out,list,clear);
  }
  function entry(e){
    const box=el("article",undefined,"aip-item");
    const when=new Date((e.at||0)*1000).toLocaleString();
    box.append(el("p",T("ui.aipanel.kind_"+e.kind)+(e.repo?" · "+e.repo:"")+(e.origin==="wall"?" · "+T("ui.aipanel.from_wall"):"")+" · "+when,"mut"));
    if(e.q)box.append(el("p","> "+e.q));
    box.append(el("p",e.text,"aip-text"));
    return box;
  }
  function paint(body,j){
    if(!body.childElementCount)build(body);
    const [spend,parts,note,form]=body.children,list=body.querySelector(".aip-list"),s=j.spend||{};
    note.textContent=!j.enabled?T("ui.aipanel.off"):j.provider==="none"?T("ui.aipanel.no_provider"):!j.chat?T("ui.aipanel.chat_off"):"";
    note.hidden=!note.textContent;
    form.hidden=!(j.enabled&&j.chat&&j.provider!=="none");
    spend.textContent=j.enabled?T("ui.aipanel.spend",{calls:s.calls,limit:s.daily_limit,cost:String(s.cost)+(s.cost_limit?" / "+s.cost_limit:"")}):"";
    parts.textContent=j.enabled?T("ui.aipanel.spend_parts",{auto:s.auto.calls,auto_limit:s.auto.daily_limit,adv:s.advisor.calls,adv_limit:s.advisor.daily_limit,wall:s.wall.calls,wall_limit:s.wall.daily_limit}):"";
    list.textContent="";
    (j.entries||[]).forEach(e=>list.append(entry(e)));
    if(j.enabled&&!(j.entries||[]).length)list.append(el("p",T("ui.aipanel.empty"),"mut"));
    body.querySelector(".aip-clear").hidden=!(j.enabled&&(j.entries||[]).length);
  }
  async function draw(){
    if(Date.now()-at<10000)return;
    at=Date.now();
    const body=window.FAM.panel("aip","aipanel-box","ui.aipanel.title");
    if(!body)return;
    try{
      const j=await (await fetch("/api/aipanel",{cache:"no-store"})).json();
      if(j.ok)paint(body,j);
    }catch(e){at=0}
  }
  window.FAM.on("tab",tab=>{if(tab==="aip"){at=0;draw()}});
  window.FAM.on("data",()=>{if(CURTAB==="aip")draw()});
})();
