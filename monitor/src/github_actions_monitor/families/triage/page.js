/* Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
   GPL-3.0-or-later - see LICENSE */
/* The automatic analyses of the red runs, in a box of the Alerts tab. Every text of an analysis comes from a model that read a log: it is written with textContent, never as markup. */
(function(){
  if(typeof LITE!=="undefined"&&LITE)return;
  let busy=false,last=0;
  const el=(tag,text,cls)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e};
  function button(label,fn){const b=el("button",label);b.type="button";b.addEventListener("click",fn);return b}
  async function send(path,body){
    try{
      const t=await (await fetch("/api/session-token",{cache:"no-store"})).json();
      await fetch(path,{method:"POST",headers:{"Content-Type":"application/json","X-Monitor-Token":t.token||""},body:JSON.stringify(body)});
    }catch(e){console.error(e)}
    last=0;load();
  }
  function line(box,label,text){if(!text)return;const p=el("p");p.append(el("b",label+": "),el("span",text));box.appendChild(p)}
  function item(a){
    const d=el("div",undefined,"tri-item");
    d.appendChild(el("p",a.repo+" / "+a.workflow+(a.same_as?" ("+T("ui.triage.same")+")":"")));
    if(!a.cause){d.appendChild(el("p",T("ui.triage.skip_"+(a.skip||"failed")),"mut"));return d}
    line(d,T("ui.triage.cause"),a.cause);line(d,T("ui.triage.where"),a.where);line(d,T("ui.triage.do"),a.do);
    line(d,T("ui.triage.confidence"),T("ui.triage.conf_"+(a.confidence||"unknown")));
    const q=el("p");q.append(el("b",T("ui.triage.quote")+": "),el("code",a.quote||"-"),el("span"," ("+T(a.proof?"ui.triage.proof":"ui.triage.no_proof")+")","mut"));d.appendChild(q);
    if(a.rules)line(d,T("ui.triage.rules"),(a.rules.label||"")+(a.rules.do?". "+a.rules.do:""));
    d.appendChild(el("p",(a.model||"")+(a.cached?" - "+T("ui.triage.cached"):""),"mut"));
    const bar=el("div",undefined,"tri-acts");
    [[true,"ui.triage.useful"],[false,"ui.triage.not_useful"]].forEach(([v,k])=>{const b=button(T(k),()=>send("/api/triage/vote",{id:a.id,useful:v}));b.setAttribute("aria-pressed",a.useful===v);bar.appendChild(b)});
    d.appendChild(bar);return d;
  }
  function draw(j){
    /* nothing on a wall or kiosk screen (nobody can press there), and no box at all while the switch is off and there is nothing to show */
    if(document.body.classList.contains("kiosk")||document.body.classList.contains("allmode"))return;
    if(!j.enabled&&!(j.items||[]).length&&!(j.proposals||[]).length)return;
    const box=window.FAM.panel("al","triage-box","ui.triage.title");if(!box)return;
    box.textContent="";
    box.appendChild(el("p",T("ui.triage.state_"+j.state),j.state==="on"?"":"mut"));
    if(j.enabled)box.appendChild(el("p",T("ui.triage.stats",{calls:j.calls,max:j.daily_limit,cost:(+j.cost).toFixed(4),maxcost:j.daily_cost_limit}),"mut"));
    const u=j.usefulness||{};
    if(u.votes){const p=el("p",T("ui.triage.usefulness",{percent:u.percent,votes:u.votes,min:j.min_useful_percent}),"mut");p.appendChild(button(T("ui.triage.reset"),()=>send("/api/triage/vote",{reset:true})));box.appendChild(p)}
    (j.proposals||[]).forEach(p=>{
      const d=el("div",undefined,"tri-item");
      d.appendChild(el("p",T("ui.triage.proposal",{category:p.category,repo:p.repo})));
      line(d,T("ui.triage.cause"),p.what);line(d,T("ui.triage.do"),p.do);
      const bar=el("div",undefined,"tri-acts");
      if(j.can_write_lessons)bar.appendChild(button(T("ui.triage.approve"),()=>askConfirm(T("ui.triage.approve_q",{category:p.category})).then(yes=>{if(yes)send("/api/triage/lesson",{id:p.id,action:"approve"})})));
      else d.appendChild(el("p",T("ui.triage.need_write"),"mut"));
      bar.appendChild(button(T("ui.triage.reject"),()=>send("/api/triage/lesson",{id:p.id,action:"reject"})));
      d.appendChild(bar);box.appendChild(d);
    });
    (j.items||[]).forEach(a=>box.appendChild(item(a)));
    if(j.enabled&&!(j.items||[]).length)box.appendChild(el("p",T("ui.triage.none"),"mut"));
  }
  async function load(){
    if(busy||CURTAB!=="al"||Date.now()-last<15000)return;
    busy=true;
    try{const r=await fetch("/api/triage",{cache:"no-store"});if(r.ok){draw(await r.json());last=Date.now()}}catch(e){console.error(e)}
    busy=false;
  }
  window.triageBox={draw:draw};
  window.FAM.on("tab",t=>{if(t==="al"){last=0;load()}});
  window.FAM.on("data",load);
})();
