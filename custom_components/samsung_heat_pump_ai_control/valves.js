const esc = v => String(v ?? "—").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const sk = {
  title:"Hlavice", jump:"Vybrať miestnosť", refresh:"Obnoviť", loading:"Načítavam…", save:"Uložiť", apply:"Nastaviť", run:"Spustiť",
  empty:"Nenašli sa žiadne hlavice. Priraď ich v časti Čidlá alebo Zariadenia.",
  fail:"Hlavice sa nepodarilo načítať. Skontroluj pripojenie a verziu Kúrenia (4.6.0+).",
  saved:"Uložené", pending:"Príkaz odoslaný. Zmenu zatiaľ nevidno v Home Assistante.", sent:"Príkaz odoslaný.",
  scope: "Rozsah automatického útlmu", combined: "Kombinovaný", valves: "Iba hlavice", house: "Celý dom", scopeInfo: "Iba hlavice zníži ciele vybraných hlavíc bez zmeny cieľa domu alebo posunu vody. Celý dom upraví len reguláciu kúrenia. Kombinovaný režim urobí oboje.",
  active:"Nočný režim prebieha", ready:"Nočný plán zapnutý", stopped:"Automatický plán je vypnutý. V nastaveniach nočného útlmu zapni Riadiť a automatický plán.",
  weekdays:"Pracovné dni", weekend:"Víkend", night:"Nočný režim", include:"Zaradiť do plánu", nightGoal:"Nočný cieľ (°C)",
  hint:"Plán iba znižuje cieľ v režime kúrenia. Vypnuté hlavice nezapína. Ráno obnoví pôvodný cieľ, ak si ho medzitým nezmenil.",
  limits:"Nočné minimá izieb", minHelp:"Ak je izba 15 minút pod minimom, útlm domu sa skončí skôr. Prázdne pole použije denné minimum. Referenčnú izbu riadi cieľ domu.",
  day:"Cez deň", current:"Hlavica", measured:"Izba", target:"Cieľ", mode:"Režim", preset:"Predvoľba",
  manual:"Ručná zmena", owned:"Riadi plán", original:"Pred útlmom", settings:"Nastavenia zariadenia", live:"Okamžité ovládanie",
  heat:"Kúrenie", off:"Vypnuté", on:"Zapnuté", auto:"Automaticky", away:"Preč", none:"Bez predvoľby",
  child_lock:"Detská poistka", valve_detection:"Detekcia ventilu", window_detection:"Detekcia okna", opening:"Otvorenie ventilu",
  schedule:"Vlastný plán hlavice", schedule_settings:"Program hlavice", sensor:"Zdroj teploty", internal:"Interný", external:"Externý",
  external_temperature_input:"Vstup externej teploty", away_preset_temperature:"Teplota pri neprítomnosti", calibrate:"Kalibrácia", identify:"Identifikácia",
  confirm:"Potvrdiť okamžitý príkaz pre", dry:"Simulácia – priame ovládanie je vypnuté.", unavailable:"Nedostupné", unknown:"Neznáme",
  battery:"Batéria", valve_alarm:"Alarm ventilu", window_open:"Otvorené okno", calibrated:"Kalibrovaná", local_temperature:"Teplota hlavice",
  device_temperature:"Teplota zariadenia", voltage:"Napätie", setup:"Nastavovanie", notice:"Vyber jednu zmenu a ulož ju pred ďalšou."
};
const en = {
  title:"Radiator valves",jump:"Choose a room",refresh:"Refresh",loading:"Loading…",save:"Save",apply:"Apply",run:"Run",
  empty:"No valves found. Assign them under Sensors or Devices.",fail:"Cannot load valves. Check the connection and heating server version (4.6.0+).",
  saved:"Saved",pending:"Command sent. Home Assistant has not confirmed the change yet.",sent:"Command sent.",
  scope: "Automatic setback scope", combined: "Combined", valves: "Valves only", house: "Whole house", scopeInfo: "Valves only lowers selected radiator targets without changing the house target or water offset. Whole house adjusts central heating only. Combined applies both.",
  active:"Night schedule active", ready:"Night schedule enabled", stopped:"Automatic schedule off. Enable Control and the automatic schedule in Night settings.",
  weekdays:"Weekdays",weekend:"Weekend",night:"Night schedule",include:"Include in schedule",nightGoal:"Night target (°C)",
  hint:"The schedule only lowers targets in heating mode. It leaves switched-off valves off and restores previous targets in the morning unless changed manually.",
  limits:"Room night minima",minHelp:"The house setback ends early after 15 minutes below a room minimum. Leave blank for the daytime minimum. The home target controls the reference room.",
  day:"Daytime",current:"Valve",measured:"Room",target:"Target",mode:"Mode",preset:"Preset",manual:"Manual override",owned:"Scheduled",
  original:"Before setback",settings:"Device settings",live:"Live controls",heat:"Heat",off:"Off",on:"On",auto:"Automatic",away:"Away",none:"None",
  child_lock:"Child lock",valve_detection:"Valve detection",window_detection:"Window detection",opening:"Valve opening",schedule:"Device schedule",
  schedule_settings:"Schedule settings",sensor:"Temperature source",internal:"Internal",external:"External",external_temperature_input:"External temperature input",
  away_preset_temperature:"Away temperature",calibrate:"Calibrate",identify:"Identify",confirm:"Confirm immediate command for",dry:"Simulation – direct controls disabled.",
  unavailable:"Unavailable",unknown:"Unknown",battery:"Battery",valve_alarm:"Valve alarm",window_open:"Window open",calibrated:"Calibrated",
  local_temperature:"Valve temperature",device_temperature:"Device temperature",voltage:"Voltage",setup:"Setup",notice:"Save each change before editing another."
};
const css = `
:host{display:block;color:inherit;font:inherit;--edge:var(--divider-color,var(--line,#8394a74a));--accent:var(--primary-color,#147769)}
*{box-sizing:border-box;min-width:0} header,.row,form{display:flex;align-items:center;gap:10px;justify-content:space-between;flex-wrap:wrap}
h2,h3,p{margin:0}h2{font-size:1.35rem}h3{font-size:1.1rem}p,small,summary{line-height:1.4;overflow-wrap:anywhere}
small,p{opacity:.82;font-size:.88rem}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,330px),1fr));gap:14px;align-items:start}
#jump{margin-bottom:14px}article,section{scroll-margin-top:90px;border:1px solid var(--edge);background:var(--card-background-color,var(--panel,transparent));border-radius:18px;padding:16px;display:grid;gap:10px}
section{margin:12px 0}article.active{border-color:#35af97}.tag{border-radius:20px;padding:4px 10px;background:#42bda526;font-size:.8rem}
.stats{display:flex;gap:6px;flex-wrap:wrap}.stats span{flex:1;background:#8394a714;border-radius:12px;padding:9px;font-size:.8rem}.stats b{font-size:1.05rem;display:block;margin-top:3px}
summary{font-weight:600;cursor:pointer;padding:7px 0}details{border-top:1px solid var(--edge)}label{display:grid;gap:5px;flex:1;font-size:.85rem;overflow-wrap:anywhere}
label.check{display:flex;align-items:center;gap:6px}input,button,select{border-radius:10px;border:1px solid var(--edge);font:inherit;color:inherit;background:transparent;padding:9px;min-height:40px}
input:not([type=checkbox]),select{width:100%}input[type=checkbox]{width:20px;accent-color:var(--accent)}option{color:CanvasText;background:Canvas}
button{cursor:pointer;font-size:.87rem;font-weight:600}button.primary{background:var(--accent);color:var(--text-primary-color,#fff)}button:disabled{opacity:.5;cursor:default}
form{align-items:end;margin:8px 0}form.night{background:#6389df12;border-radius:12px;padding:10px}form.night label.check{flex-basis:100%}
.warn{color:var(--error-color,#df7359)}[role=status]{position:sticky;top:3px;z-index:2;background:var(--card-background-color,var(--panel,Canvas));padding:10px;border-radius:10px}
[role=status]:empty{display:none}.read{font-size:.87rem;margin-top:8px;overflow-wrap:anywhere}.read b{text-align:right}
`;
class HeatingValves extends HTMLElement {
  constructor(){super();this.attachShadow({mode:"open"});}
  configure(language, request){
    this.l=language?.startsWith("sk")?sk:en;
    this.request=request;
    this.observer?.disconnect();
    this.observer=new IntersectionObserver(rows=>{
      if(rows.some(r=>r.isIntersecting)) this.load();
    });
    this.observer.observe(this);
  }
  disconnectedCallback(){this.observer?.disconnect();}
  text(key){return esc(Object.hasOwn(this.l,key)?this.l[key]:key);}
  control(f,i,j,disabled){
    const l=this.l, suffix=["local_temperature","device_temperature","battery","voltage","calibrated","window_open","valve_alarm","setup"].find(k=>f.id.endsWith("_"+k));
    const label=this.text(f.kind==="read" && suffix?suffix:f.label);
    if(f.kind==="read")return `<div class="row read"><span>${label}</span><b>${this.text(f.value)} ${esc(f.unit)}</b></div>`;
    let input="";
    const opts=f.kind==="switch"?["on","off"]:f.options;
    if(opts.length)input=`<select name="value">${opts.map(v=>`<option value="${esc(v)}" ${v===f.value?"selected":""}>${this.text(v)}</option>`).join("")}</select>`;
    else if(f.kind==="number")input=`<input required type="number" name="value" min="${esc(f.low)}" max="${esc(f.high)}" step="${esc(f.step)}" value="${esc(Number.isFinite(Number(f.value))?f.value??"":"")}">`;
    else if(f.kind==="text")input=`<input required name="value" maxlength="${esc(f.high||255)}" value="${esc(f.value)}">`;
    return `<form data-i="${i}" data-j="${j}"><label>${label} ${esc(f.unit)}${input}</label><button ${disabled?"disabled":""}>${input?l.apply:l.run}</button></form>`;
  }
  card(r,i){
    const l=this.l, disabled=this.data.dry||["unknown","unavailable"].includes(r.mode);
    const controls=r.fields.map((f,j)=>this.control(f,i,j,disabled));
    const basic=f=>["temperature","mode","preset"].includes(f.id);
    const battery=r.fields.find(f=>f.id.endsWith("_battery"));
    const temp=v=>v==null?"—":esc(v)+" "+esc(r.unit);
    return `<article id="valve-${i}" class="${r.owned?"active":""}">
      <header><h3>${esc(r.room)}</h3><span class="tag">${this.text(r.mode)}${battery?" · "+l.battery+" "+(Number.isFinite(Number(battery.value))?esc(battery.value)+"%":"—"):""}</span></header>
      <small>${esc(r.name)} · ${esc(r.model||r.entity)}</small>
      <div class="stats"><span>${l.measured}<b>${r.measured==null?"—":esc(r.measured)+" °C"}</b></span><span>${l.current}<b>${temp(r.current)}</b></span><span>${l.target}<b>${temp(r.target)}</b></span></div>
      ${r.manual||r.owned?`<p>${r.manual?l.manual:l.owned} · ${l.original} ${temp(r.original)}</p>`:""}
      ${r.error?`<p class="warn">${esc(r.error)}</p>`:""}
      <form class="night" data-night="${i}"><label class="check"><input name="enabled" type="checkbox" ${r.enabled?"checked":""}>☾ ${l.include}</label>
      <label>${l.nightGoal}<input required type="number" name="goal" min="15" max="30" step=".5" value="${esc(r.goal)}"></label><button class="primary">${l.save}</button></form>
      <details data-open="live${i}"><summary>${l.live}</summary>${controls.filter((_,j)=>basic(r.fields[j])).join("")}</details>
      <details data-open="extra${i}"><summary>${l.settings}</summary><small>${esc(r.entity)}</small>${controls.filter((_,j)=>!basic(r.fields[j])).join("")}</details>
    </article>`;
  }
  render(message="",error=false){
    const l=this.l,d=this.data,s=d?.schedule,root=this.shadowRoot;
    const opened=new Set([...root.querySelectorAll("details[open]")].map(e=>e.dataset.open));
    root.innerHTML=`<style>${css}</style><header><h2>${l.title} ${d?"· "+d.devices.length:""}</h2><button id="refresh">${l.refresh}</button></header>
      <p role="status" class="${error?"warn":""}">${esc(message)}</p>`+(d?`
      <section><strong>☾ ${d.active?l.active:d.automatic?l.ready:l.stopped}</strong>
      ${d.night_scope?`<form data-scope><label>${l.scope}<select name="scope">${["combined","valves","house"].map(v =>
        `<option value="${v}" ${d.night_scope===v?"selected":""}>${l[v]}</option>`).join("")}</select></label>
        <button class="primary">${l.save}</button></form><p>${l.scopeInfo}</p>`:""}
      <div class="row"><small>${l.weekdays} ${esc(s.start)} – ${esc(s.wake)}</small><small>${l.weekend} ${esc(s.start_we)} – ${esc(s.wake_we)}</small></div>
      <p>${l.hint} ${l.notice}</p>${d.dry?`<p class="warn">${l.dry}</p>`:""}</section>
      <select id="jump" aria-label="${l.jump}"><option value="">${l.jump}</option>
      ${d.devices.map((r,i)=>`<option value="valve-${i}">${r.enabled?"☾ ":""}${esc(r.room)} · ${esc(r.target)} ${esc(r.unit)}</option>`).join("")}
      <option value="limits">${l.limits}</option></select>
      <div class="grid">${d.devices.map((r,i)=>this.card(r,i)).join("")||l.empty}</div>
      <section id="limits"><h3>${l.limits}</h3><p>${l.minHelp}</p><div class="grid">${d.rooms.map((r,i)=>`<form data-min="${i}"><label>${esc(r.name)} · ${l.day} ${esc(r.day)} °C<input type="number" name="minimum" min="15" max="30" step=".5" placeholder="${esc(r.day)}" value="${esc(r.minimum??"")}"></label><button>${l.save}</button></form>`).join("")}</div></section>`:"");
    if(d)root.querySelector("#jump").onchange=e=>{
      root.getElementById(e.target.value)?.scrollIntoView({block:"start"});
      e.target.value="";
    };
    root.querySelector("#refresh").onclick=()=>this.load();
    root.querySelectorAll("details").forEach(e=>e.open=opened.has(e.dataset.open));
    root.querySelectorAll("form").forEach(form=>form.onsubmit=e=>{
      e.preventDefault();
      const f=form.elements, k=form.dataset;
      if(k.scope!=null)return this.load({action:"scope",value:f.scope.value});
      if(k.min!=null)return this.load({action:"minimum",room:d.rooms[k.min].key,value:f.minimum.value===""?null:Number(f.minimum.value)});
      if(k.night!=null)return this.load({action:"night",entity:d.devices[k.night].entity,enabled:f.enabled.checked,goal:Number(f.goal.value)});
      const row=d.devices[k.i],field=row.fields[k.j];
      const value=field.kind==="button"?true:field.kind==="number"?Number(f.value.value):f.value.value;
      if(!confirm(l.confirm+" "+row.room+" · "+(l[field.label]||field.label)+(value===true?"":" → "+value)+"?"))return;
      this.load({action:"control",entity:row.entity,field:field.id,value});
    });
  }
  async load(body){
    if(this.busy)return;
    this.busy=true;
    const l=this.l;
    if(!this.data)this.render(l.loading);
    this.shadowRoot.querySelectorAll("button").forEach(b=>b.disabled=true);
    try{
      let message="";
      if(body){
        const result=await this.request(body);
        if(!result?.ok)throw Error(result?.error||l.fail);
        message=l.saved;
        if(body.action==="control")await new Promise(resolve=>setTimeout(resolve,900));
      }
      const d=await this.request();
      if(!Array.isArray(d?.devices))throw Error(d?.error||l.fail);
      this.data=d;
      if(body?.action==="control"){
        const f=d.devices.find(x=>x.entity===body.entity)?.fields.find(x=>x.id===body.field);
        message=body.value===true?l.sent:(f?.kind==="number"?Number(f.value)===body.value:f?.value===body.value)?l.saved:l.pending;
      }
      this.render(message);
    }catch(e){this.render(e.message||l.fail,true);}
    finally{this.busy=false;}
  }
}
if(!customElements.get("heating-valves"))customElements.define("heating-valves",HeatingValves);
