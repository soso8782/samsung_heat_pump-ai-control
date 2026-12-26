const Insights = (()=>{
  "use strict";
  const label = (key, vars) => t("diag." + key, vars);
  const number = (v, unit="", n=1) => v == null ? "–" : f(v, n) + (unit ? " " + unit : "");
  const tile = (key, v, unit="", digits=1, note="") => stat(label(key), v == null ? "–" : f(v, digits), v == null ? "" : unit, note);
  const note = (key, vars) => `<p class="sub">${esc(label(key,vars))}</p>`;
  const table = (keys, rows) => `<div class="scroll"><table class="i-table"><thead><tr>${keys.map(k=>`<th>${esc(label(k))}</th>`).join("")}</tr></thead><tbody>${rows.map(row=>`<tr>${row.map(cell=>`<td>${cell}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
  const grid = (...cells) => `<div class="stats diag-grid">${cells.join("")}</div>`;
  const badge = (text, state) => `<span class="i-badge i-${state}">${esc(text)}</span>`;
  let energySeq=0, trendSeq=0, lastEnergy=0, lastModel=0, preview=null, timer=null;
  const modes=["room","tank","defrost","idle","unknown"];
  function drawEnergy(d) {
    const source = k => label(k === "estimate" && d.calibrated ? "calibrated" : k);
    const cov = d.coverage[d.source];
    const savings=d.savings;
    const powerNote=source(d.source)+" · "+number(cov,"%",0);
    const heatNote=d.heat_sources.map(k => label(k)).join(" / ");
    const savingsNote=savings ? "± " + number(savings.uncertainty,"%") + " · " + new Date(savings.finished*1000).toLocaleDateString(LOCALE) : label("no_test");
    const bars = modes.map(k=>`<i class="i-${k}" style="flex:${d.split[k] || 0}"></i>`).join("");
    $("#energyResult").innerHTML=grid(
      tile("electric",d.kwh,"kWh",2,esc(powerNote)),
      tile("thermal",d.heat,"kWh",2,esc(heatNote)),
      tile("paired",d.cop,"",2,label("coverage")+" "+number(d.cop_coverage,"%",0)),
      tile("cost",d.eur,"€",2,label("rate")),
      tile("starts",d.starts,"",0),
      tile("savings",savings && !savings.noise ? savings.pct : null,"%",1,savings?.noise ? label("noise") : savingsNote)
    )+`<div class="i-bar">${bars}</div><div class="i-legend">${modes.map(k=>`<span><i class="i-${k}"></i>${esc(label(k))} <b>${number(d.split[k],"kWh",2)}</b></span>`).join("")}</div>`+
      (cov < 90 ? note("partial") : "")+note("paired_info");
    const events=d.defrost;
    const frost=events?.length ? table(["from","duration","electric","minimum","phases"],events.map(e=>[
      hm(e.ts)+(e.open?" *":""),number(e.s/60,"min"),number(e.wh,"Wh",0),number(e.min_hx,"°C"),e.phases.map(n=>n<=7?label("faza_"+n):String(n)).join(" → ")||"–"
    ]))+note("incomplete") : note(events ? "no_frost" : "no_flag");
    $("#energyDetails").innerHTML=table(["source","electric","coverage"],Object.keys(d.totals).map(k=>[
      esc(source(k)),number(d.totals[k],"kWh",2),number(d.coverage[k],"%",0)]))+
      note("scope")+table(["heater","duration","estimate","cost","coverage"],Object.entries(d.heaters).map(([k,h])=>[
        label(k),number(h.min,"min"),number(h.kwh,"kWh",2),number(h.eur,"€",2),number(h.coverage,"%",0)]))+
      note("heater_info")+`<h3>${label("odmraz")}</h3>`+frost;
  }
  async function energy() {
    const seq=++energySeq;
    lastEnergy=Date.now();
    const day=$("#energyDay").value || "0";
    try {
      const d=await api("api/energia?days_ago="+day);
      if (seq!==energySeq || !authed || isUser()) return;
      if (!d || d.error) throw Error();
      drawEnergy(d);
    } catch (e) {
      if (seq===energySeq) {
        $("#energyResult").innerHTML=note("chyba");
        $("#energyDetails").replaceChildren();
      }
    }
  }
  function sensors(d) {
    const q=d.quality||{}, v=d.hodnoty||{};
    const stateKeys=["offline","stale","ok","unknown"];
    const list=Object.entries(q).sort((a,b)=>stateKeys.indexOf(a[1].state)-stateKeys.indexOf(b[1].state));
    const known=list.filter(([,a])=>a.state==="ok").length;
    $("#qualityTitle").textContent=label("quality")+" · "+known+"/"+list.length;
    $("#qualityInfo").innerHTML=note("quality_info")+table(["sensor","state","age"],list.map(([key,r])=>[
      esc(DIAG_STATES.includes(key)||[...DIAG_DETAIL,...DIAG_PRIMARY,...DIAG_ENERGY].some(x=>x[0]===key)?label(key):r.name),
      badge(label("state_"+r.state),r.state),number(r.age,"s",0)]));
    const loop=d.loop||{};
    const target=loop.tank===1?"tank":loop.tank===0?"room":"unknown";
    const text=(x,y,str,cls="")=>`<text x="${x}" y="${y}" class="${cls}">${esc(str)}</text>`;
    $("#loopSketch").innerHTML=`<svg viewBox="0 0 540 174" role="img" aria-label="${esc(label("loop"))}">
      <g fill="none" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
      <path d="M142 62H395l-9-6m9 6-9 6" stroke="var(--copper)"/>
      <path d="M395 117H142l9-6m-9 6 9 6" stroke="var(--cool)"/>
      <g fill="var(--panel-2)" stroke="var(--line-2)"><rect x="4" y="12" width="138" height="152" rx="14"/><rect x="395" y="12" width="141" height="152" rx="14"/></g>
      <g stroke="var(--copper-ink)"><circle cx="73" cy="73" r="26"/>
      <path d="M73 73c-30-10-9-31-5-13l5 13c10-30 31-9 13-5l-13 5c30 10 9 31 5 13l-5-13c-10 30-31 9-13 5z"/>
      ${target==="tank"?'<rect x="449" y="44" width="33" height="56" rx="14"/><path d="M453 79h24m-24 6h24"/>':'<path d="M438 69l27-23 27 23m-46-5v32h38V64m-25 32V78h12v18"/>'}</g></g>
      ${text(73,34,label("outdoor"))+text(73,126,number(v.frekvencia,"Hz",0),"strong")+text(73,149,number(loop.vonku,"°C"))}
      ${text(465,34,label(target))+text(465,126,number(target==="tank"?loop.bojler:target==="room"?loop.room:null,"°C"),"strong")}
      ${text(269,45,number(loop.tw2,"°C"),"hot")+text(269,95,number(v.prietok??loop.flow,"l/min"))+text(269,146,number(loop.tw1,"°C"),"cold")}
    </svg>`;
  }
  function validationChart(points) {
    if (!points?.length) return "";
    const data=points.slice(-48), temps=data.flatMap(p=>[p.actual,p.predicted]);
    const lo=Math.min(...temps)-0.1, hi=Math.max(...temps)+0.1;
    const line=(key,color)=>`<polyline fill="none" stroke="${color}" stroke-width="2" points="${data.map((p,i)=>[40+550*i/Math.max(1,data.length-1),105-95*(p[key]-lo)/(hi-lo)].join(",")).join(" ")}"/>`;
    return `<p class="sub"><span style="color:#159d93">●</span> ${label("plan_actual")} · <span style="color:#df8526">●</span> ${label("plan_predicted")}</p>
      <svg viewBox="0 0 600 120" width="100%" role="img" aria-label="${esc(label("plan_validation"))}">
      <g fill="currentColor" font-size="12"><text x="0" y="15">${f(hi,1)}°</text><text x="0" y="108">${f(lo,1)}°</text></g>
      ${line("actual","#159d93")}${line("predicted","#df8526")}</svg>`;
  }
  function simulation(p) {
    if (!p) return "";
    const title=`<h3>${label("plan_title")}</h3>`;
    if(p.status!=="ok") return title+note("plan_"+p.status);
    return title+note("plan_info")+grid(tile("plan_target",p.target,"°C"),tile("cost",p.cost,"€",2),
      tile("plan_baseline",p.baseline_cost,"€",2),tile("plan_mae",p.mae,"°C",2))+
      validationChart(p.validation)+`<details><summary>${label("plan_hours")}</summary>`+
      table(["plan_time","outdoor","plan_price","plan_kw","plan_room","cost"],p.hours.map(h=>[
        new Date(h.ts*1000).toLocaleTimeString(LOCALE,{hour:"2-digit",minute:"2-digit"}),number(h.outdoor,"°C"),
        number(h.price,"€/kWh",3),number(h.kw,"kW",2),number(h.room,"°C"),number(h.cost,"€",3)]))+"</details>";
  }
  function drawModel(d) {
    const h=d.house, z=d.trend;
    const units=Object.fromEntries([...DIAG_PRIMARY,...DIAG_DETAIL,["odchylka","Hz"]].map(([key,u])=>[key,u]));
    $("#trendInfo").innerHTML=note("baseline",{days:z.days})+(z.metrics.length?
      table(["sensor","reference","recent","samples","state"],z.metrics.map(m=>[esc(label(m.key)),number(m.base,units[m.key]),number(m.actual,units[m.key]),m.n,badge(label(m.alert?"deviation":"normal"),m.alert?"stale":"ok")])):note("waiting"))+note("trends_info");
    $("#houseInfo").innerHTML=grid(tile("loss",h.loss,"W/K"),tile("lift",h.lift,"kWh/°C"),tile("wind_effect",h.wind,"kWh/h",2),tile("sun_effect",h.sun,"kWh/h",2))+
      note("model_info")+simulation(d.plan)+`<h3>${label("curve")}</h3>`+(h.blocked?note("blocked"):"")+
      (h.bands.length?table(["outdoor","cool","warm","water","samples","step"],h.bands.map(b=>[number(b.temp,"°C",0),number(b.cool,"°C/h",2),number(b.warm,"°C/h",2),number(b.water,"°C"),b.n,number(b.step,"°C")])):note("waiting"))+
      note("curve_info")+`<h3>${label("response")}</h3>`+
      table(["zone","cool","warm","diff"],h.rooms.map(r=>[esc(r.name),number(r.cool,"°C/h",2),number(r.warm,"°C/h",2),number(r.diff,"°C",2)]))+
      (h.split?note("insulation",{date:new Date(h.split*1000).toLocaleDateString(LOCALE),diff:number(h.cool_diff,"°C/h",2)}):note("set_date"));
  }
  async function model() {
    const seq=++trendSeq;
    lastModel=Date.now();
    try {
      const data=await api("api/model-domu");
      if(seq!==trendSeq||!authed||isUser()) return;
      if(data.error) throw Error();
      drawModel(data);
    } catch(e) {
      if(seq===trendSeq) $("#trendInfo").innerHTML=$("#houseInfo").innerHTML=note("chyba");
    }
  }
  async function settings() {
    const box=$(".instrumentFields");
    if(box.childElementCount) return;
    try {
      const d=await api("api/meranie");
      if(d.error || !authed || isUser()) throw Error();
      const sets={PUMP_SOURCE:["estimate","meter","nasa","nasa_all"],PUMP_HEAT:["profile","flow","nasa_heat"]};
      box.innerHTML=Object.entries(d).map(([key,v])=>{
        const opts=sets[key], type=key.endsWith("DATE")?"date":key.endsWith("KW")?"number":"text";
        const input=opts?`<select name="${key}">${opts.map(k=>`<option value="${k}" ${v===k?"selected":""}>${esc(label(k))}</option>`).join("")}</select>`:
          `<input type="${type}" name="${key}" value="${esc(v)}" ${type==="number"?'step="any" min="0.001" max="30"':type==="text"?'placeholder="sensor.…" maxlength="167"':""}>`;
        return `<label>${esc(label(key.toLowerCase()))}${input}</label>`;
      }).join("");
    } catch(e){$("#instResult").textContent=label("chyba");}
  }
  function updateView(d) {
    clearTimeout(timer);
    const stage=d.stage||"failed";
    preview=stage==="ready"?d:null;
    const busy=["queued","checking","backup","installing"].includes(stage);
    $("#updateCheck").disabled=busy;
    $("#updateGo").hidden=!preview;
    $("#updateGo").disabled=!preview;
    $("#updateNotes").hidden=!d.notes;
    $("#updateNotes").textContent=d.notes||"";
    $("#updateState").textContent=stage==="idle"?"":[label("up_"+stage),d.version,d.sha?.slice(0,8),d.backup].filter(Boolean).join(" · ");
    if (busy) timer=setTimeout(poll,3500);
    if (stage === "done" && d.version && statusData?.verzia?.app && d.version !== statusData.verzia.app &&
        Date.now()/1000-d.ts < 600 && sessionStorage.getItem("reloadedUpdate") !== d.sha) {
      sessionStorage.setItem("reloadedUpdate", d.sha);
      location.reload();
    }
  }
  async function poll() {
    if(!authed||isUser()) return;
    try {
      const d=await api("api/update");
      if (!d.stage) throw Error();
      updateView(d);
    }catch(e){
      if(!e.auth){
        $("#updateState").textContent=label("up_retry");
        timer=setTimeout(poll,6000);
      }
    }
  }
  function dates() {
    const today=new Date(), select=$("#energyDay");
    if(select.dataset.today===today.toDateString()) return;
    select.dataset.today=today.toDateString();
    select.replaceChildren();
    for(let i=0;i<7;i++){
      const d=new Date(today);
      d.setDate(today.getDate()-i);
      select.add(new Option(i?d.toLocaleDateString(LOCALE):label("today"),String(i)));
    }
  }
  function init() {
    dates();
    $("#energyDay").onchange=energy;
    $("#instrumentForm").onsubmit=async ev=>{
      ev.preventDefault();
      const body=Object.fromEntries(new FormData(ev.target));
      if(!Object.keys(body).length) return;
      try{
        const r=await api("api/meranie",body);
        $("#instResult").textContent=r.ok?label("saved"):r.error;
        if(r.ok) lastEnergy=lastModel=0;
      }catch(e){$("#instResult").textContent=label("chyba");}
    };
    $("#updateCheck").onclick=async()=>{
      updateView({stage:"checking"});
      clearTimeout(timer);
      try{updateView(await api("api/update/check",{}));}catch(e){updateView({stage:"failed"});}
    };
    $("#updateGo").onclick=async()=>{
      if(!preview || !window.confirm(label("confirm",{v:preview.version}))) return;
      const sha=preview.sha;
      updateView({stage:"queued"});
      clearTimeout(timer);
      try{updateView(await api("api/update",{sha}));}catch(e){if(!e.auth) poll();}
    };
  }
  function refresh(id){
    if(id==="prehlad"&&Date.now()-lastEnergy>=60000){dates();energy();}
    if(["analyzy","diagnostika"].includes(id)&&Date.now()-lastModel>=300000) model();
  }
  function open(id){
    if(id==="nastavenia"){settings();if(!preview) poll();}
    refresh(id);
  }
  return {init,open,refresh,sensors};
})();
