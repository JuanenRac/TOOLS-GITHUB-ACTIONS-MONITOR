/* Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
   GPL-3.0-or-later - see LICENSE */
/* The runs in progress, followed closely: run, jobs, steps. The page asks the monitor (never GitHub) while this tab is the one shown and the browser tab is visible; the clocks move by themselves, with no
   request. Texts of GitHub are only ever written as text. */
(function(){
  const POLL_MS=3000,open=new Map(),logs=new Map(),said=new Map();
  let timer=null,busy=false,drawn="",skew=0,last=null,note="";
  function el(tag,text,cls){const n=document.createElement(tag);if(text!==undefined&&text!==null)n.textContent=text;if(cls)n.className=cls;return n}
  const GLYPH={success:"✔",failure:"✖",cancelled:"⊘",skipped:"↷",timed_out:"✖",startup_failure:"✖",action_required:"!",neutral:"•",stale:"•",in_progress:"▶",queued:"…",waiting:"…",requested:"…",pending:"○"};
  const word=x=>x.status==="completed"?(x.conclusion||"completed"):x.status;
  const known=w=>Object.prototype.hasOwnProperty.call(GLYPH,w)||w==="completed";
  const said_of=x=>{const w=word(x);return known(w)?T("ui.follow.st_"+w):w};
  function mark(x){const g=el("span",GLYPH[word(x)]||"•","follow-mark follow-"+word(x));g.setAttribute("aria-hidden","true");return g}
  function clock(s){s=Math.max(0,Math.round(s));const h=Math.floor(s/3600),m=Math.floor(s%3600/60),r=s%60;return(h?h+":"+String(m).padStart(2,"0"):m)+":"+String(r).padStart(2,"0")}
  function time(from,to,running){      // a span that ticks while it runs
    const start=Date.parse(from||""),end=Date.parse(to||"");
    if(!start||(!running&&!end))return null;
    const n=el("span",null,"follow-clock");
    if(running){n.dataset.since=String(start);n.textContent=clock((Date.now()+skew-start)/1000)}
    else n.textContent=clock((end-start)/1000);
    return n;
  }
  function tick(){document.querySelectorAll("#follow-box .follow-clock[data-since]").forEach(n=>{n.textContent=clock((Date.now()+skew-Number(n.dataset.since))/1000)})}
  function fold(key,openFirst,summary,children){
    const d=el("details"),s=el("summary");
    d.open=open.has(key)?open.get(key):openFirst;
    s.dataset.k=key;s.append(...summary.filter(Boolean));d.append(s,...children.filter(Boolean));
    d.addEventListener("toggle",()=>open.set(key,d.open));
    return d;
  }
  function link(url,text){const a=el("a",text);a.href=url;a.target="_blank";a.rel="noopener noreferrer";return a}
  async function showLog(key,body){
    logs.set(key,{state:"reading"});render();
    let out;
    try{
      const t=await (await fetch("/api/session-token")).json();
      const r=await fetch("/api/follow/log",{method:"POST",headers:{"Content-Type":"application/json","X-Monitor-Token":t.token||""},body:JSON.stringify(body)});
      out=await r.json();
      if(r.status===403)out={ok:false,error:"denied"};
    }catch(e){out={ok:false,error:"unavailable"}}
    logs.set(key,out.ok?{state:"ok",lines:out.lines}:{state:"error",error:out.error||"unavailable"});render();
  }
  function stepRow(run,job,step,canLog){
    const li=el("li"),line=el("div",null,"follow-line");
    line.append(mark(step),el("span",step.name,"follow-name"),el("span",said_of(step),"follow-state"));
    const t=time(step.started_at,step.completed_at,step.status==="in_progress");if(t)line.append(t);
    li.append(line);
    if(canLog&&job.id&&job.status==="completed"&&step.conclusion!=="skipped"){
      const key=[run.repo,job.id,step.number].join("|"),kept=logs.get(key),b=el("button",T(kept&&kept.state==="ok"?"ui.follow.log_hide":"ui.follow.log"));
      b.type="button";b.dataset.k="log|"+key;b.setAttribute("aria-label",b.textContent+": "+job.name+", "+step.name);
      b.onclick=()=>{if(kept&&kept.state==="ok"){logs.delete(key);render()}else showLog(key,{repo:run.repo,run:run.id,job:job.id,step:step.number})};
      line.append(b);
      if(kept){
        if(kept.state==="ok"){const pre=el("pre",kept.lines.length?kept.lines.join("\n"):T("ui.follow.log_empty"),"follow-log");pre.tabIndex=0;li.append(pre)}
        else li.append(el("p",T(kept.state==="reading"?"ui.follow.reading":kept.error==="denied"?"ui.follow.log_denied":"ui.follow.log_unavailable"),"follow-note"));
      }
    }
    return li;
  }
  function jobNode(run,job,canLog){
    const key=["job",run.repo,run.id,job.id||job.name].join("|"),li=el("li");
    li.style.marginInlineStart=Math.min(job.depth||0,4)+"rem";
    const head=[mark(job),el("span",job.name,"follow-name"),el("span",said_of(job),"follow-state"),
      time(job.started_at,job.completed_at,job.status==="in_progress")];
    const body=[];
    if(job.needs.length)body.push(el("p",T("ui.follow.needs",{jobs:job.needs.join(", ")}),"follow-note"));
    if(job.waiting_for.length)body.push(el("p",T("ui.follow.waiting_for",{jobs:job.waiting_for.join(", ")}),"follow-note"));
    if(job.status==="queued"||job.status==="waiting"){
      const p=el("p",T("ui.follow.queued_for",{labels:job.labels.join(", ")||"–"})+" ","follow-note");
      const t=time(job.created_at,"",true);if(t)p.append(t);body.push(p);
    }
    if(job.runner)body.push(el("p",T("ui.follow.runner",{name:job.runner,group:job.group||"–",labels:job.labels.join(", ")||"–"}),"follow-note"));
    const wait=Date.parse(job.started_at||"")-Date.parse(job.created_at||"");
    if(job.runner&&wait>0)body.push(el("p",T("ui.follow.waited",{time:clock(wait/1000)}),"follow-note"));
    if(job.steps.length){const ol=el("ol",null,"follow-steps");job.steps.forEach(s=>ol.append(stepRow(run,job,s,canLog)));body.push(ol)}
    if(job.annotations&&job.annotations.length){
      const ul=el("ul",null,"follow-annotations");
      job.annotations.forEach(a=>ul.append(el("li",[T("ui.follow.level_"+(["failure","warning","notice"].includes(a.level)?a.level:"notice")),a.path?a.path+(a.line?":"+a.line:""):"",a.title,a.message].filter(Boolean).join(" · "))));
      body.push(el("p",T("ui.follow.annotations",{n:job.annotations.length}),"follow-note"),ul);
    }
    if(job.url){const p=el("p");p.append(link(job.url,T("ui.follow.on_github")));body.push(p)}
    li.append(fold(key,job.status==="in_progress"||job.conclusion==="failure",head,body));
    return li;
  }
  function runNode(run,canLog){
    const key=["run",run.repo,run.id].join("|");
    const head=[mark(run),el("strong",run.repo,"follow-name"),el("span",run.name+(run.number?" #"+run.number:"")+((run.attempt||1)>1?" ("+T("ui.follow.attempt",{n:run.attempt})+")":""),"follow-name"),
      el("span",said_of(run),"follow-state"),time(run.started_at,run.updated_at,run.status==="in_progress")];
    const about=[run.title,run.branch,run.event].filter(Boolean).join(" · ");
    const body=[about?el("p",about,"follow-note"):null];
    if(run.error)body.push(el("p",T("ui.follow.read_failed"),"follow-note"));
    if(run.jobs.length){const ul=el("ul",null,"follow-jobs");run.jobs.forEach(j=>ul.append(jobNode(run,j,canLog)));body.push(ul)}
    else body.push(el("p",T("ui.follow.no_jobs"),"follow-note"));
    if(run.jobs_cut)body.push(el("p",T("ui.follow.jobs_cut",{n:run.jobs_cut}),"follow-note"));
    if(run.url){const p=el("p");p.append(link(run.url,T("ui.follow.on_github")));body.push(p)}
    return fold(key,true,head,body);
  }
  function announce(j){      // only the changes of state of a run are spoken, never the clocks
    const spoken=[];
    j.runs.forEach(r=>{const key=r.repo+"|"+r.id,w=word(r);if(said.has(key)&&said.get(key)!==w)spoken.push(r.repo+" "+r.name+": "+said_of(r));said.set(key,w)});
    return spoken.join(". ");
  }
  async function checkNow(){
    try{
      const t=await (await fetch("/api/session-token")).json();
      const out=await (await fetch("/api/follow/now",{method:"POST",headers:{"Content-Type":"application/json","X-Monitor-Token":t.token||""},body:"{}"})).json();
      note=out.ok?T("ui.follow.asked"):T(out.error==="too_soon"?"ui.follow.too_soon":"ui.follow.cannot_now");
    }catch(e){note=T("ui.follow.cannot_now")}
    status();setTimeout(ask,1500);
  }
  function box(){
    const body=FAM.panel("now","follow-box","ui.follow.title");
    if(!body)return null;
    if(!body.firstChild){
      const bar=el("div",null,"follow-bar"),b=el("button");
      b.type="button";b.onclick=checkNow;b.className="follow-now";
      const live=el("p",null,"follow-spoken");live.setAttribute("role","status");live.setAttribute("aria-live","polite");
      bar.append(b,el("p",null,"follow-status"));
      body.append(bar,el("p",null,"follow-note follow-limit"),el("div",null,"follow-tree"),live);
    }
    return body;
  }
  function status(){
    const body=box(),j=last;if(!body||!j)return;
    body.querySelector(".follow-now").textContent=T("ui.follow.check_now");
    body.querySelector(".follow-now").disabled=!j.enabled||j.state==="demo";
    body.querySelector(".follow-limit").textContent=T(j.enabled?"ui.follow.limit":"ui.follow.off");
    const state=body.querySelector(".follow-status");
    if(!j.enabled){state.textContent="";return}
    const parts=[T("ui.follow.state_"+j.state)];
    if(j.read_at)parts.push(T("ui.follow.read_at",{time:new Date(j.read_at).toLocaleTimeString()}));
    if(j.resume_at)parts.push(T("ui.follow.resume_at",{time:new Date(j.resume_at).toLocaleTimeString()}));
    if(j.state!=="demo")parts.push(T("ui.follow.calls",{n:j.charged,max:j.max_calls_per_hour}));
    if(note)parts.push(note);
    state.textContent=parts.join(" · ");
  }
  function render(){
    const body=box(),j=last;if(!body||!j)return;
    status();
    const tree=body.querySelector(".follow-tree"),focus=document.activeElement&&tree.contains(document.activeElement)?document.activeElement.dataset.k:null;
    tree.textContent="";
    if(!j.enabled)return;
    j.runs.forEach(r=>tree.append(runNode(r,j.step_logs)));
    if(!j.runs.length)tree.append(el("p",T("ui.follow.nothing")));
    if(j.more)tree.append(el("p",T("ui.follow.more",{n:j.more}),"follow-note"));
    if(focus){const back=[...tree.querySelectorAll("[data-k]")].find(n=>n.dataset.k===focus);if(back)back.focus({preventScroll:true})}
    tick();
  }
  async function ask(){
    if(busy)return;
    busy=true;
    try{
      const j=await (await fetch("/api/follow",{cache:"no-store"})).json();
      if(j.ok&&(j.enabled||document.getElementById("follow-box"))){
        skew=Date.parse(j.now)-Date.now();
        const spoken=announce(j),same=JSON.stringify([LANG,j.enabled,j.state,j.runs.map(r=>Object.assign({},r,{read_at:""})),j.more,j.step_logs]);
        last=j;
        if(same!==drawn){drawn=same;note="";render()}else status();
        if(spoken){const live=box();if(live)live.querySelector(".follow-spoken").textContent=spoken}
      }
    }catch(e){}
    busy=false;
  }
  const shown=()=>CURTAB==="now"&&!document.hidden;
  function loop(){
    clearTimeout(timer);
    if(!shown())return;
    ask().finally(()=>{if(shown()&&last&&last.enabled)timer=setTimeout(loop,POLL_MS)});
  }
  FAM.on("tab",tab=>{if(tab==="now")loop();else clearTimeout(timer)});
  FAM.on("data",()=>{if(shown()){if(last&&last.enabled&&drawn.indexOf(JSON.stringify(LANG))!==1)render();else if(!last||!last.enabled)loop()}});
  document.addEventListener("visibilitychange",loop);
  setInterval(()=>{if(shown()&&last&&last.enabled)tick()},1000);
})();
