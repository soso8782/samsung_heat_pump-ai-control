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
  async function timeline(){
    const input=$("#timelineDay"), host=$("#timelineChart");
    if(!input||!host)return;
    if(!input.value){const n=new Date();input.value=`${n.getFullYear()}-${String(n.getMonth()+1).padStart(2,"0")}-${String(n.getDate()).padStart(2,"0")}`;}
    host.innerHTML=note("timeline_loading");
    const day=input.value;
    try{
      const [d,risk]=await Promise.all([api("api/analyzy/casova-os?day="+encodeURIComponent(day)),cycleRisk(day)]);
      if(input.value!==day)return;
      const c=d.cycles||{}, names=["defrost","dhw","normal","short","repeated","unknown"];
      $("#timelineCounts").innerHTML=names.map(k=>tile("timeline_"+k,c[k]||0,"",0)).join("");
      const colors={freq:"#58a6ff",water_target:"#f2cc60",water_actual:"#3fb950",return:"#bc8cff"};
      const W=960,H=270,L=44,R=12,T=16,B=28, span=d.to-d.from;
      const series=d.series||{};
      const values=Object.keys(colors).flatMap(k=>(series[k]||[]).map(p=>Number(p[1]))).filter(Number.isFinite);
      const lo=Math.min(0,...values), hi=Math.max(10,Math.ceil(Math.max(...values)/10)*10);
      const y=v=>T+(hi-v)/(hi-lo)*(H-T-B);
      const ticks=Array.from({length:6},(_,i)=>{
        const v=lo+(hi-lo)*i/5;
        return `<text fill="currentColor" x="${L-6}" y="${y(v)+4}" text-anchor="end" font-size="12">${Math.round(v)}</text><path d="M${L} ${y(v)}H${W-R}" stroke="currentColor" opacity=".12"/>`;
      }).join("");
      const line=key=>{
        const a=series[key]||[];
        const path=a.map(([ts,v],i)=>(i && ts-a[i-1][0]<=90?"L":"M")+(L+(ts-d.from)/span*(W-L-R))+" "+y(Number(v))).join(" ");
        return `<path fill="none" stroke="${colors[key]}" stroke-width="2" d="${path}"/>`;
      };
      const labels=["freq","water_target","water_actual","return"].map(k=>`<span><i style="background:${colors[k]}"></i>${esc(label("timeline_"+k))}${k==="freq"?"":" (°C)"}</span>`).join("");
      let allEvents=[...(d.events||[]),...((c.events||[]).map(e=>({...e,kind:"start_"+(e.kind||"unknown")})))];
      let marks=allEvents.map(e=>{let x=L+(e.ts-d.from)/span*(W-L-R);let col=e.kind==="defrost"||e.kind==="start_defrost"?"#ef5350":e.kind==="thermostat"?"#e8a838":"#d29922";return `<line x1="${x}" x2="${x}" y1="${T}" y2="${H-B}" stroke="${col}" stroke-dasharray="3 3"><title>${hm(e.ts)} ${esc(label("timeline_"+e.kind.replace("start_","")))} ${esc(String(e.value??""))}</title></line>`;}).join("");
      marks+=(risk?.signals||[]).map(e=>{
        const x=L+(e.ts-d.from)/span*(W-L-R);
        return `<circle cx="${x}" cy="${T+5}" r="4" fill="#c084fc"><title>${hm(e.ts)} · ${esc(label("risk_title"))}</title></circle>`;
      }).join("");
      marks+=(d.radiators||[]).map(e=>{let x=L+(e.ts-d.from)/span*(W-L-R);return `<path d="M${x-4} ${H-B}l4 -8 4 8z" fill="#d29922"><title>${hm(e.ts)} ${esc(e.room||"")} ${esc(e.mode||"")} ${esc(String(e.goal??""))}</title></path>`;}).join("");
      host.innerHTML=`<div class="timeline-legend">${labels}<span>🔴 ${esc(label("timeline_defrost"))}</span><span>🟠 ${esc(label("timeline_thermostat"))}</span><span>│ ${esc(label("timeline_starts"))}</span><span>◆ ${esc(label("timeline_radiators"))}</span></div><svg fill="currentColor" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(label("timeline_title"))}"><path d="M${L} ${T}V${H-B}H${W-R}" fill="none" stroke="currentColor" opacity=".25"/>${ticks}${line("freq")}${line("water_target")}${line("water_actual")}${line("return")}${marks}<text x="${L}" y="${H-5}" font-size="11">00:00</text><text x="${W/2}" y="${H-5}" font-size="11" text-anchor="middle">12:00</text><text x="${W-R}" y="${H-5}" font-size="11" text-anchor="end">24:00</text></svg><p class="sub">${esc(label("timeline_coverage"))}: ${number(c.coverage,"min",0)} · ${esc(label("timeline_starts"))}: ${c.total||0}</p>`;
    }catch(e){host.innerHTML=note("chyba");}
  }
  function init() {
    dates();
    $("#energyDay").onchange=energy;
    $("#timelineDay")?.addEventListener("change",timeline);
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
  let radTime=0;
  const radLabel = k=>esc(label("rad_"+k));
  const radTimeText = ts=>new Date(ts*1000).toLocaleString(LOCALE,{month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit"});
  function renderRadiators(d){
    const l=d.live||{}, ns=d.nights||[], latest=ns[0], records=d.changes||[];
    const goal=(v,mode)=>mode==="off"?radLabel("off"):mode?number(v,"°C"):"–";
    const stamps=xs=>xs.map(t=>new Date(t*1000).toLocaleTimeString(LOCALE,{hour:"2-digit",minute:"2-digit"})).join(", ")||"–";
    const pair=(e,key,u="",n=1)=>number(e.before?.[key],u,n)+" → "+number(e.after?.[key],u,n);
    const heading=k=>`<h3>${radLabel(k)}</h3>`;
    let html=l.ts?grid(stat(radLabel("risk"),badge(label("rad_"+l.risk),l.risk==="high"||l.risk==="missing"?"stale":"ok"),""),
      tile("rad_rh",l.rh,"%",0),tile("rad_coil",l.coil,"°C"),tile("outdoor",l.outdoor,"°C"))+
      note("rad_risk_note",{time:radTimeText(l.ts),risk:label("rad_"+(l.forecast||"missing"))}):note("rad_stale");
    if(latest){
      html+=heading("last")+"<p class='sub'>"+radTimeText(latest.start)+" – "+radTimeText(latest.end)+"</p>"+
        grid(tile("rad_ice",latest.defrosts,"",0),tile("rad_after",latest.after,"",0),
          tile("rad_short",latest.short,"",0),tile("rad_other",latest.other,"",0))+
        note("rad_times",{ice:stamps(latest.ice),short:stamps(latest.stops)})+note("rad_class");
    }
    const rooms=d.rooms||[];
    if(rooms.length){
      html+=heading("heads")+table(["zone","rad_measured","rad_goal","rad_valve","rad_min","rad_comfort","rad_learn"],
        rooms.map(r=>[esc(r.name),number(r.temp,"°C"),goal(r.goal,r.mode),number(r.valve,"%",0),number(r.minimum,"°C"),number(r.comfort,"%",0),
          r.learned?number(r.learned[0],"°C")+" · "+r.learned[1]+"× · "+r.learned[2]+" %":r.minimum==null?"–":radLabel("collect")]))+
        note("rad_rules");
    }
    html+=heading("changes")+note("rad_windows");
    if(records.length){
      const rows=records.map(e=>[radTimeText(e.ts),esc(e.name)+(e.overlap?" *":""),goal(e.old,e.beforeMode)+" → "+goal(e.new,e.mode),
        pair(e,"flow","l/min"),pair(e,"dt","K"),pair(e,"cop","",2),pair(e,"short","",0),pair(e,"defrosts","",0)]);
      const keys=["rad_time","zone","rad_goal","rad_flow","rad_dt","rad_cop","rad_short","rad_ice"];
      html+=table(keys,rows.slice(0,5));
      if(rows.length>5) html+="<details><summary>"+radLabel("more")+"</summary>"+table(keys,rows.slice(5))+"</details>";
    }else html+=note("waiting");
    if(ns.length) html+=heading("nights")+table(["rad_end","outdoor","rad_ice","rad_minutes","rad_after","rad_short","rad_other","rad_flow","rad_dt","rad_energy","rad_cop"],
      ns.map(n=>[esc(n.date),number(n.outdoor,"°C"),n.defrosts,n.minutes,n.after,n.short,n.other,number(n.flow,"l/min"),
        number(n.dt,"K"),number(n.energy,"kWh",2),number(n.cop,"",2)]));
    if(d.ts) html+=note("rad_updated",{time:radTimeText(d.ts)});
    return html;
  }
  async function radiators(){
    radTime=Date.now();
    const el=$("#radInfo");
    try{
      const data=await api("api/radiatory");
      if(!authed||isUser()) return;
      if(data.error) throw Error();
      el.innerHTML=renderRadiators(data);
    }catch(e){if(!e.auth) el.innerHTML=note("chyba");}
  }
  let homeTime=0;
  async function homeReport(){
    const panel=$("#floorPanel"), host=$("#floorReport");
    if(!panel||!host)return;
    try{
      const data=await api("api/home/report");
      if(!data.zones)throw Error();
      const names=["room","temperature","floor_temp","humidity","trend"];
      const rows=data.zones.map(r=>[esc(r.name||r.key||"–"),number(r.temperature_c,"°C"),number(r.floor_c,"°C"),number(r.humidity_pct,"%"),number(r.heating_rate_c_per_hour??r.cooling_rate_c_per_hour,"",2)]);
      const head=names.map(k=>`<th>${esc(t("zariadenie.home_"+k))}</th>`).join("");
      const body=rows.map(row=>`<tr>${row.map(v=>`<td>${v}</td>`).join("")}</tr>`).join("");
      const readings=data.measurements.map(x=>`<tr><td>${esc(x.id)}</td><td>${esc(String(x.value??"–"))} ${esc(x.unit||"")}</td></tr>`).join("");
      host.innerHTML=(data.advice[LANG]||[]).map(v=>`<p class="sub">${esc(v)}</p>`).join("")+
        `<div class="scroll"><table class="i-table"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>`+
        (readings?`<details><summary>${esc(t("zariadenie.home_sensors"))}</summary><div class="scroll"><table class="i-table">${readings}</table></div></details>`:"");
      homeTime=Date.now();
    }catch{host.textContent=t("zariadenie.home_empty");}
    panel.hidden=false;
  }
  async function curveAdvice(){
    const host=$("#curveAdvice");
    try {
      const d=await api("api/analyzy/krivka");
      const rows=Object.entries(d.bands||{}).flatMap(([key, band])=>{
        const points=band.observed_setpoints||[];
        return points.map(p=>[esc(label(key)),number(p.outdoor_c,"°C"),number(p.water_target_c,"°C"),
          number(band.evaluation?.baseline?.mae_c,"°C",2),number(band.sample_count,"",0)]);
      });
      host.innerHTML=rows.length?table(["curve_band","curve_outdoor","curve_observed","curve_error","curve_samples"],rows):note("no_evidence");
    } catch {host.innerHTML=note("chyba");}
  }
  async function nasaCapabilities(){
    const host=$("#nasaCapabilities"), zones=$("#zoneData");
    const nasaRequest=api("api/analyzy/nasa").then(data=>{
      host.innerHTML=table(["nasa_title","nasa_status","nasa_age"],(Array.isArray(data)?data:[]).map(row=>[
        esc(row.label),esc(label(row.status)),number(row.age_s==null?null:row.age_s/60,"min",0)
      ]));
    }).catch(()=>{host.innerHTML=note("chyba");});
    const zonesRequest=api("api/analyzy/zones").then(data=>{
      const rows=Array.isArray(data)?data:(data?.zones||data?.zone_telemetry||[]);
      if(!zones||!rows.length){if(zones) zones.hidden=true;return;}
      zones.hidden=false;
      zones.innerHTML=`<h3>${esc(t("analyzy.zones_title"))}</h3>`+table(["zone","zone_value","zone_status","zone_age"],rows.map(row=>{
        const status=String(row.status||((row.value==null)?"missing":"ok")).toLowerCase();
        const statusKey=status.includes("stale")?"zone_stale":status.includes("missing")||status.includes("unavailable")?"zone_missing":"zone_ok";
        const mapped=row.label||row.name||row.entity||row.key||"–";
        const message=row.message&&row.message!==mapped?` · ${row.message}`:"";
        return [esc(String(mapped)+message),
          row.value==null?"–":esc(String(row.value)+(row.unit?" "+row.unit:"")),
          esc(label(statusKey)),number(row.age_s,"s",0)];
      }));
    }).catch(()=>{if(zones)zones.hidden=true;});
    await Promise.all([nasaRequest,zonesRequest]);
  }
  async function cycleRisk(day){
    const host=$("#cycleRisk");
    try {
      const d=await api("api/analyzy/cyklovanie?day="+encodeURIComponent(day));
      if($("#timelineDay").value!==day)return;
      const stats=d.evaluation||{};
      const leads=d.lead_time_seconds||[];
      const rows=(d.signals||[]).map(row=>[esc(hm(row.ts)),number(row.freq,"Hz",0),number(row.water_offset_c,"°C")]);
      host.innerHTML=grid(
        tile("hits",stats.hits,"",0),tile("false_positives",stats.false_positives,"",0),
        tile("coverage_test",d.coverage?.eligible_minutes,"min",0),
        tile("risk_detected",stats.detected_restarts,"",0),
        tile("risk_missed",stats.missed_restarts,"",0),
        tile("risk_recall",stats.recall==null?null:stats.recall*100,"%",0),
        tile("lead",leads.length?leads.reduce((a,b)=>a+b,0)/leads.length/60:null,"min",1)
      )+note("risk_recall_help")+(rows.length?table(["from","timeline_freq","curve_water_gap"],rows):note("risk_no_signals"));
      return d;
    } catch {host.innerHTML=note("chyba");}
  }
  function refresh(id){
    if(id==="analyzy"){
      const floorOnly=PI?.kurenie==="podlahove";
      $("#radInfo").closest("section").hidden=floorOnly;
      if(!floorOnly&&Date.now()-radTime>=120000) radiators();
      if(Date.now()-homeTime>=120000)homeReport();
      timeline();
    }
    if(id==="prehlad"&&Date.now()-lastEnergy>=60000){dates();energy();}
    if(["analyzy","diagnostika"].includes(id)&&Date.now()-lastModel>=300000) model();
  }
  function open(id){
    if(id==="analyzy"){curveAdvice();nasaCapabilities();}
    if(id==="nastavenia"){settings();if(!preview) poll();}
    refresh(id);
  }
  return {init,open,refresh,sensors};
})();
