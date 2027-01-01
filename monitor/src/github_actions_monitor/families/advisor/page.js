/* Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
   GPL-3.0-or-later - see LICENSE */
/* The advisor, in a box of each tab of the Sentinel: the findings grouped and ordered, what to do by rules and, on request, what the AI says. Every text of a finding or of a model is written with textContent. */
(function(){
  if(typeof LITE!=="undefined"&&LITE)return;
  /* the panels each tab shows; the first tab has them all */
  const TABS_OF={sent:null,sci:["a1","a3","a4","a5","a6","a7","a9","a10","a11","a12","a13","monitor"],scol:["collab"],ssec:["security"],sdel:["delivery"],ssup:["supply"]};
  let busy=false,last=0,data=null;
  const el=(tag,text,cls)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e};
  const known=(key,fallback)=>{const v=T(key);return v===key?fallback:v};
  function button(label,fn){const b=el("button",label);b.type="button";b.addEventListener("click",()=>{b.disabled=true;fn()});return b}
  async function send(path,body){
    try{
      const t=await (await fetch("/api/session-token",{cache:"no-store"})).json();
      const r=await fetch(path,{method:"POST",headers:{"Content-Type":"application/json","X-Monitor-Token":t.token||""},body:JSON.stringify(body)});
      const j=await r.json();
      const note=j&&j.ok===false?String(j.error||j.status||""):"";
      last=0;await load();
      if(note)document.querySelectorAll(".adv-err").forEach(p=>{p.textContent=note});
    }catch(e){console.error(e)}
  }
  const panelName=p=>p==="monitor"?T("ui.advisor.monitor"):known("ui."+({collab:"collab",security:"sec",delivery:"sdel",supply:"ssup"}[p]||p)+"_title",p.toUpperCase());
  const advice=g=>known("ui.advisor.do_"+g.kind,known("ui.sph."+g.kind,known("ui.advisor.do_"+String(g.kind).split(":")[0],T("ui.advisor.do_other"))));
  function item(g){
    const d=el("div",undefined,"adv-item"),head=el("p");
    head.append(el("span",T("ui.advisor.sev_"+g.severity),"chip "+(g.severity==="now"?"bad":g.severity==="soon"?"warn":"")),el("b"," "+panelName(g.panel)+" - "+known("ui.advisor.kind_"+g.kind,known("ui.sp."+g.kind,g.kind))));
    d.appendChild(head);
    d.appendChild(el("p",T("ui.advisor.count",{n:g.count,r:g.repos.length})+(g.repos.length?": "+g.repos.slice(0,8).join(", ")+(g.repos.length>8?" ...":""):""),"mut"));
    d.appendChild(el("p",(g.findings[0]||{}).text||""));
    d.appendChild(el("p",advice(g)));
    if(g.ai){
      const box=el("div",undefined,"adv-ai");
      box.appendChild(el("b",T("ui.advisor.ai_says")));
      const fields=["verdict","when","why","do"].filter(k=>g.ai[k]);
      if(fields.length)fields.forEach(k=>{const p=el("p");p.append(el("b",T("ui.advisor.f_"+k)+": "),el("span",g.ai[k]));box.appendChild(p)});
      else box.appendChild(el("p",g.ai.text));
      box.appendChild(el("p",g.ai.model||"","mut"));
      const bar=el("div",undefined,"adv-acts");
      [[true,"ui.advisor.useful"],[false,"ui.advisor.not_useful"]].forEach(([v,k])=>{const b=button(T(k),()=>send("/api/advisor/vote",{id:g.id,useful:v}));b.setAttribute("aria-pressed",g.ai.useful===v);bar.appendChild(b)});
      box.appendChild(bar);d.appendChild(box);
    }else d.appendChild(button(T("ui.advisor.ask"),()=>send("/api/advisor/ask",{id:g.id})));
    return d;
  }
  function draw(tab){
    const j=data,only=TABS_OF[tab];
    /* nothing on a wall or kiosk screen (nobody can press there) and no box while it is off */
    if(!j||!j.enabled||document.body.classList.contains("kiosk")||document.body.classList.contains("allmode"))return;
    const groups=(j.groups||[]).filter(g=>!only||only.includes(g.panel));
    const box=window.FAM.panel(tab,"advisor-box-"+tab,"ui.advisor.title");if(!box)return;
    box.textContent="";
    box.appendChild(el("p",T("ui.advisor.state_"+j.state),"mut"));
    const err=el("p","","adv-err mut");err.setAttribute("role","status");box.appendChild(err);
    if(!only){
      const t=j.today||{},d=j.digest||{};
      box.appendChild(el("p",t.known===false?T("ui.advisor.today_unknown",{now:(t.needs_you||[]).length,later:t.can_wait||0}):T("ui.advisor.today",{open:t.open_red||0,fresh:(t.new_red||[]).length,fixed:(t.fixed||[]).length,now:(t.needs_you||[]).length,later:t.can_wait||0})));
      if(d.text){box.appendChild(el("b",T("ui.advisor.digest_of",{day:d.day})));const p=el("p",d.text,"adv-digest");box.appendChild(p)}
      box.appendChild(button(T("ui.advisor.digest"),()=>send("/api/advisor/digest",{})));
      box.appendChild(el("p",T("ui.advisor.stats",{calls:j.calls,max:j.daily_limit,cost:(+j.cost).toFixed(4),maxcost:j.daily_cost_limit}),"mut"));
      const u=j.usefulness||{};
      if(u.votes){const p=el("p",T("ui.advisor.usefulness",{percent:u.percent,votes:u.votes,min:j.min_useful_percent}),"mut");p.appendChild(button(T("ui.advisor.reset"),()=>send("/api/advisor/vote",{reset:true})));box.appendChild(p)}
    }
    groups.slice(0,25).forEach(g=>box.appendChild(item(g)));
    if(!groups.length)box.appendChild(el("p",T("ui.advisor.none"),"mut"));
  }
  async function load(){
    if(busy||!(CURTAB in TABS_OF))return;
    if(data&&Date.now()-last<20000){draw(CURTAB);return}
    busy=true;
    try{const r=await fetch("/api/advisor",{cache:"no-store"});if(r.ok){data=await r.json();last=Date.now();draw(CURTAB)}}catch(e){console.error(e)}
    busy=false;
  }
  window.advisorBox={show:(j,tab)=>{data=j;last=Date.now();draw(tab)}};
  window.FAM.on("tab",t=>{if(t in TABS_OF){last=0;load()}});
  window.FAM.on("data",()=>{if(Date.now()-last>=60000)load()});
})();
