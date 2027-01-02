import "/samsung_heat_pump_ai_control_vacation.js?v=2.12.0";
import "/samsung_heat_pump_ai_control_sensor_setup.js?v=2.17.0";

const domain = "samsung_heat_pump_ai_control";

const labels = {
  en: {
    system: "Heating circuit",
    heatPump: "Heat pump",
    heatingLoop: "Heating",
    radiators: "Radiators",
    underfloor: "Underfloor heating",
    mixed: "Mixed heating",
    unavailable: "Unavailable",
    defrost: "Defrosting",
    waterRunning: "Heating hot water",
    running: "Compressor running",
    idle: "Standby",
    dhwShort: "DHW",
    waterChart: "Water temperature history",
    measurements: "Measurements",
    measurement: "Measurement",
    period: "History period",
    chartTime: "Time in chart",
    diagnostics: "Connection and alerts",
    esp: "Heat pump bridge",
    collector: "Data collector",
    ha: "Home Assistant",
    connected: "Connected",
    disconnected: "Disconnected",
    errorCode: "Heat pump error code",
    zones: "Zone sensors",
    fresh: "Current",
    stale: "Stale",
    missing: "Missing",
    offset: "Curve offset",
    reference: "Reference room",
    minimum: "Minimum target",
    noHistory: "No history for this measurement.",
    title: "Samsung Heating", valves: "Radiator valves", sensors: "Devices", vacation: "Vacation", overview: "Overview", night: "Night schedule", controls: "Controls",
    full: "Open full heating app", refresh: "Refresh", offline: "Heating server unavailable",
    loading: "Loading heating data…", empty: "No heating installation is currently loaded.",
    supply: "Supply", return: "Return", target: "Water target", outdoor: "Outside",
    rooms: "Rooms", compressor: "Compressor", hotWater: "Hot water", save: "Save",
    saved: "Saved to the heating app.", failed: "The change could not be saved.",
    normal: "Daytime", ramp: "Morning recovery", nightActive: "Night setback active",
    away: "Away", phase: "Current phase", next: "Next scheduled change", mode: "Mode",
    off: "Off", advise: "Advise only", control: "Control",
    night_scope: "Automatic setback scope", combined: "Combined", valvesOnly: "Valves only", house: "Whole house", scopeInfo: "Valves only lowers selected radiator targets without changing the house target or water offset. Whole house adjusts central heating only. Combined applies both.",
    sleep_auto: "Automatic night schedule", delta: "Reference room setback (°C)",
    bedroom_min: "Bedroom night minimum (°C)", kids_min: "Children’s room night minimum (°C)", minimumHelp: "Leave blank to use the daytime minimum. The house setback ends early if the same room stays below its minimum for 15 minutes. Radiator targets stay unchanged.",
    bedroom: "Bedroom radiator target (°C)", kids: "Children’s radiator target (°C)",
    start: "Weekday start", start_we: "Weekend start", wake: "Weekday restore", wake_we: "Weekend restore",
    upgrade: "Update the heating server to edit the schedule here.",
    prec_mode: "Away mode", away_value: "Away target (°C)", agent: "Agent mode",
    roomTarget: "Reference room target", boost: "Boost hot water", run: "Run agent now",
    applied: "Target set by the schedule", original: "Previous target", manual: "Manual change",
    measuredRoom: "Measured room temperature", observedTarget: "Observed radiator target", valve: "Valve",
    pendingRestore: "Daytime restore pending", waterPhase: "Water phase",
    note: "Times use the heating server’s time zone. Select rooms in Radiator valves. The automatic schedule requires a radiator profile.",
  },
  sk: {
    system: "Okruh kúrenia",
    heatPump: "Tepelné čerpadlo",
    heatingLoop: "Kúrenie",
    radiators: "Radiátory",
    underfloor: "Podlahové kúrenie",
    mixed: "Kombinované kúrenie",
    unavailable: "Nedostupné",
    defrost: "Odmrazovanie",
    waterRunning: "Ohrev teplej vody",
    running: "Kompresor beží",
    idle: "Pohotovosť",
    dhwShort: "TÚV",
    waterChart: "História teplôt vody",
    measurements: "Merania",
    measurement: "Meranie",
    period: "Obdobie grafu",
    chartTime: "Čas v grafe",
    diagnostics: "Pripojenie a upozornenia",
    esp: "Mostík čerpadla",
    collector: "Zberač údajov",
    ha: "Home Assistant",
    connected: "Pripojené",
    disconnected: "Odpojené",
    errorCode: "Kód chyby čerpadla",
    zones: "Snímače zón",
    fresh: "Aktuálne",
    stale: "Zastarané",
    missing: "Chýba",
    offset: "Posun krivky",
    reference: "Riadiaca izba",
    minimum: "Minimálny cieľ",
    noHistory: "Pre toto meranie nie je dostupná história.",
    title: "Samsung kúrenie", valves: "Hlavice", sensors: "Zariadenia", vacation: "Preč z domu", overview: "Prehľad", night: "Nočný útlm", controls: "Ovládanie",
    full: "Otvoriť celú aplikáciu kúrenia", refresh: "Obnoviť", offline: "Server kúrenia je nedostupný",
    loading: "Načítavam údaje o kúrení…", empty: "Nie je načítaná žiadna inštalácia kúrenia.",
    supply: "Výstupná voda", return: "Spiatočka", target: "Cieľ vody", outdoor: "Vonku",
    rooms: "Izby", compressor: "Kompresor", hotWater: "Teplá voda", save: "Uložiť",
    saved: "Uložené do aplikácie kúrenia.", failed: "Zmenu sa nepodarilo uložiť.",
    normal: "Denný režim", ramp: "Ranný nábeh", nightActive: "Nočný útlm prebieha",
    away: "Preč z domu", phase: "Aktuálny stav", next: "Najbližšia zmena", mode: "Režim",
    off: "Vypnuté", advise: "Len radí", control: "Riadi",
    night_scope: "Rozsah automatického útlmu", combined: "Kombinovaný", valvesOnly: "Iba hlavice", house: "Celý dom", scopeInfo: "Iba hlavice zníži ciele vybraných hlavíc bez zmeny cieľa domu alebo posunu vody. Celý dom upraví len reguláciu kúrenia. Kombinovaný režim urobí oboje.",
    sleep_auto: "Automatický nočný režim", delta: "Útlm referenčnej izby (°C)",
    bedroom_min: "Nočné minimum v spálni (°C)", kids_min: "Nočné minimum v detskej (°C)", minimumHelp: "Prázdne pole použije denné minimum. Útlm domu sa skončí skôr, ak teplota v tej istej izbe zostane 15 minút pod minimom. Ciele hlavíc sa tým nemenia.",
    bedroom: "Cieľ hlavice v spálni (°C)", kids: "Cieľ hlavice v detskej (°C)",
    start: "Začiatok v pracovný deň", start_we: "Začiatok cez víkend", wake: "Návrat v pracovný deň", wake_we: "Návrat cez víkend",
    upgrade: "Na úpravu rozvrhu tu aktualizuj server kúrenia.",
    prec_mode: "Režim neprítomnosti", away_value: "Cieľ pri odchode (°C)", agent: "Režim agenta",
    roomTarget: "Cieľ referenčnej izby", boost: "Rýchly ohrev TÚV", run: "Spustiť agenta",
    applied: "Cieľ z nočného plánu", original: "Pôvodný cieľ", manual: "Ručná zmena",
    measuredRoom: "Nameraná teplota izby", observedTarget: "Zistený cieľ radiátora", valve: "Ventil",
    pendingRestore: "Čaká sa na denný návrat", waterPhase: "Fáza vody",
    note: "Časy platia v časovom pásme servera kúrenia. Izby vyber v časti Hlavice. Automatický plán platí pri radiátorovom profile.",
  },
};

const html = value => String(value ?? "").replace(/[&<>"']/g, c =>
  ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"})[c]);
const tabs = ["overview", "night", "valves", "controls", "sensors", "vacation"];
const modeValues = ["off", "advise", "control"];

class SamsungHeatingPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode: "open"});
    this.view = "overview";
    this.entries = null;
    this.message = "";
    this.history = [];
    this.hours = 24;
  }

  set hass(value) {
    this._hass = value;
    if (!this.entries && !this.loading) this.refresh();
  }

  set narrow(value) {
    this._narrow = value;
    const menu = this.shadowRoot.querySelector("ha-menu-button");
    if (menu) menu.narrow = value;
  }

  get l() {
    return labels[this._hass?.language?.startsWith("sk") ? "sk" : "en"];
  }

  get entry() {
    return this.entries?.find(entry => entry.id === this.selected);
  }

  async refresh(background = false) {
    if (this.loading) return;
    this.loading = true;
    if (!background) this.render();
    try {
      const entries = await this._hass.callWS({type: domain + "/panel"});
      this.entries = entries;
      this.loadError = "";
      if (!entries.some(entry => entry.id === this.selected)) this.selected = entries[0]?.id;
      if (this.view === "overview") await this.loadHistory();
    } catch (error) {
      this.entries ||= [];
      this.loadError = this.l.offline;
    } finally {
      this.loading = false;
      const active = this.shadowRoot.activeElement;
      const tab = active?.dataset.view;
      const buttonId = active?.tagName === "BUTTON" && active.id;
      if (!background || !active?.matches("input, select, summary")) {
        this.render();
        if (background && tab) this.shadowRoot.querySelector(`nav [data-view="${tab}"]`)?.focus({preventScroll: true});
        if (background && buttonId) this.shadowRoot.getElementById(buttonId)?.focus({preventScroll: true});
      }
    }
  }

  async loadHistory() {
    const entryId = this.selected;
    if (!entryId) { this.history = []; return; }
    try {
      const rows = await this._hass.callWS({type: domain + "/history", entry_id: entryId, hours: this.hours});
      if (this.selected === entryId) this.history = Array.isArray(rows) ? rows : [];
    } catch {
      this.history = [];
    }
  }

  async save(action, values) {
    if (this.loading || !this.entry?.online) return;
    this.loading = true;
    this.formDraft = {action, values};
    this.render();
    try {
      await this._hass.callWS({type: domain + "/action", entry_id: this.selected, action, values});
      this.message = this.l.saved;
      this.formDraft = null;
      this.loading = false;
      await this.refresh();
    } catch (error) {
      this.message = error.message || this.l.failed;
      this.loading = false;
      this.render();
    }
  }

  number(value, unit = "°C") {
    if (typeof value !== "number" || !Number.isFinite(value)) return "—";
    return new Intl.NumberFormat(this._hass?.language, {maximumFractionDigits: 1}).format(value) + " " + unit;
  }

  mode(name, value) {
    return `<label class="field"><span>${html(this.l[name])}</span><select name="${name}">${modeValues.map(v =>
      `<option value="${v}"${value === v ? " selected" : ""}>${html(this.l[v])}</option>`).join("")}</select></label>`;
  }

  field(name, value, type, min, max, step = ".5") {
    const limits = min == null ? "" : ` min="${min}" max="${max}" step="${step}"`;
    return `<label class="field"><span>${html(this.l[name])}</span><input required name="${name}" type="${type}" value="${html(value)}"${limits}></label>`;
  }

  form(action, fields, title) {
    return `<section class="card">${title ? `<h2>${html(title)}</h2>` : ""}<form data-action="${action}">
      <fieldset ${this.loading || !this.entry.online ? "disabled" : ""}>
      <div class="fields">${fields}</div><button class="primary" type="submit">${html(this.l.save)}</button></fieldset></form></section>`;
  }

  night(state) {
    const l = this.l;
    const runtime = state.night_state || {};
    const phase = runtime.phase === "night" ? l.nightActive : l[runtime.phase] || "—";
    const next = runtime.next_change ? new Date(runtime.next_change * 1000).toLocaleString(this._hass.language) : "—";
    const info = `<section class="card"><h2>${html(l.phase)}</h2><strong>${html(phase)}</strong>
      <p>${html(l.next)} · ${html(next)}</p>
      ${runtime.water_phase ? `<p>${html(l.waterPhase)} · ${html(this.phaseLabel(runtime.water_phase))}</p>` : ""}
      <div class="rooms">${Object.entries(runtime.radiators || {}).map(([room, row]) =>
        `<div><b>${html((state.izby || []).find(r => r.kluc === room)?.nazov || (room === "spalna" ? l.bedroom : room === "detska" ? l.kids : room))}</b>
          <strong>${html(this.number(row.room_temperature))}</strong>${this.radiatorDetails(row)}
          ${row.manual ? `<p>${html(l.manual)}</p>` : ""}</div>`).join("")}</div></section>`;
    if (!state.night_schedule) return info + `<p class="card">${html(l.upgrade)}</p>`;
    const n = {...state.night_schedule, ...(this.formDraft?.action === "night" ? this.formDraft.values : {})};
    const delta = Math.abs(n.delta);
    const minima = ["bedroom_min","kids_min"].filter(k => k in state.night_schedule);
    return info + this.form("night", this.mode("mode", n.mode) +
      `<label class="checkbox"><input type="checkbox" name="sleep_auto" ${n.sleep_auto ? "checked" : ""}> ${html(l.sleep_auto)}</label>` +
      ("night_scope" in state.night_schedule ? `<label class="field"><span>${html(l.night_scope)}</span>
        <select name="night_scope">${["combined","valves","house"].map(v =>
          `<option value="${v}" ${n.night_scope === v ? "selected" : ""}>${html(v==="valves"?l.valvesOnly:l[v])}</option>`).join("")}</select></label>
        <p class="help">${html(l.scopeInfo)}</p>` : "") +
      this.field("bedroom", n.bedroom, "number", 15, 30) + this.field("kids", n.kids, "number", 15, 30) +
      minima.map(k => `<label class="field"><span>${html(l[k])}</span><input type="number" name="${k}" min="15" max="30" step="0.5" value="${html(n[k] ?? "")}"></label>`).join("") +
      (minima.length ? `<p class="help">${html(l.minimumHelp)}</p>` : "") +
      this.field("start", n.start, "time") + this.field("start_we", n.start_we, "time") +
      this.field("wake", n.wake, "time") + this.field("wake_we", n.wake_we, "time") +
      this.field("delta", delta, "number", 0, 2) + `<p class="help">${html(l.note)}</p><button type="button" data-view="valves">${html(l.valves)}</button>`, l.night);
  }

  controls(state) {
    const l = this.l;
    const draft = action => this.formDraft?.action === action ? this.formDraft.values : {};
    const n = {...state.night_schedule, ...draft("away")};
    const [min, max] = state.ciel_rozsah || [15, 26];
    const agent = this.form("mode", this.mode("mode", draft("mode").mode ?? state.agent?.rezim), l.agent);
    const target = this.form("target", this.field("roomTarget", draft("target").value ?? state.ciel_izba, "number", min, max), l.roomTarget);
    const away = state.night_schedule ? this.form("away", this.mode("prec_mode", n.prec_mode) +
      this.field("away_value", n.away_value, "number", 15, 30), l.away) : "";
    const disabled = this.loading || !this.entry.online ? "disabled" : "";
    return agent + target + away + `<section class="card commands">
      <button data-command="run" ${disabled}>${html(l.run)}</button>
      ${state.tuv ? `<button data-command="boost" ${disabled}>${html(l.boost)}</button>` : ""}
    </section>`;
  }

  vacation(state) {
    return state.vacation_supported ? "<heating-vacation-panel></heating-vacation-panel>"
      : `<section class="card">${html(this.l.upgrade)}</section>`;
  }

  sensors() {
    return "<heating-sensor-setup></heating-sensor-setup>";
  }

  valves() {
    return "<heating-valves></heating-valves>";
  }

  measurements(state) {
    const l = this.l, water = state.voda || {}, tank = state.tuv, radiatorRows = state.night_state?.radiators || {};
    const metrics = [
      {key: "supply", value: water.vystup, color: "#f58969", icon: "mdi:arrow-up-bold"},
      {key: "return", value: water.spiatocka, color: "#5daeff", icon: "mdi:arrow-down-bold"},
      {key: "target", value: water.ciel_krivky, color: "#39bc90", icon: "mdi:target"},
      {key: "delta", value: water.delta_t, color: "#bb87f2", icon: "mdi:delta"},
      {key: "outdoor", value: state.vonku, color: "#63bcd3", icon: "mdi:weather-partly-cloudy"},
      {key: "compressor", value: state.kompresor?.frekvencia, color: "#ad91ff", icon: "mdi:fan", unit: "Hz"},
      {key: "roomTarget", value: state.ciel_izba, color: "#f2ae64", icon: "mdi:home-thermometer-outline"},
      {key: "offset", value: state.posun, color: "#a09af3", icon: "mdi:chart-line"},
    ];
    if (tank) metrics.push({key: "hotWater", value: tank.teplota, color: "#eaa14e", icon: "mdi:water-thermometer",
      detail: Number.isFinite(tank.ciel) ? l.target + " · " + this.number(tank.ciel) : ""});
    const rooms = (state.izby || []).map(room => {
      const row = radiatorRows[room.kluc] || {};
      return {key: "room:" + room.kluc, label: room.nazov || room.kluc,
        value: row.room_temperature ?? room.teplota, color: "#39bc90", icon: "mdi:thermometer", row,
        detail: room.referencna ? l.reference : Number.isFinite(room.min) ? l.minimum + " · " + this.number(room.min) : ""};
    });
    return {metrics, rooms};
  }

  metricButton(metric) {
    const l = this.l;
    return `<button class="metric" data-metric="${html(metric.key)}" aria-pressed="${this.metric === metric.key}">
      <ha-icon style="--metric-accent:${metric.color}" icon="${metric.icon}"></ha-icon>
      <span class="metric-name">${html(metric.label || l[metric.key])}</span>
      <strong>${html(this.number(metric.value, metric.unit))}</strong>
      ${metric.detail ? `<small>${html(metric.detail)}</small>` : ""}
      ${metric.row ? this.radiatorDetails(metric.row) : ""}</button>`;
  }

  schematic(state) {
    const l = this.l, compressor = state.kompresor || {};
    const fresh = !this.loadError && this.entry.online && state.online?.esp !== false;
    const defrost = fresh && compressor.odmrazovanie === true;
    const running = fresh && compressor.bezi === true;
    const tank = Boolean(state.tuv);
    const hotWater = tank && state.tuv.ohrev_bezi === true;
    const activeTank = running && hotWater && !defrost;
    const activeHeat = running && (!tank || state.tuv.ohrev_bezi === false) && !defrost;
    const status = !fresh ? l.unavailable : defrost ? l.defrost : running ? (activeTank ? l.waterRunning : l.running)
      : compressor.bezi === false ? l.idle : l.unavailable;
    const type = state.home?.heating_type;
    const floor = type === "underfloor";
    return `<section class="system">
      <div class="system-head"><div><h2>${html(l.system)}</h2>
      <p>${html(state.zariadenie?.model || state.zariadenie?.nazov || l.title)}</p></div>
      <span class="system-status ${running || defrost ? "running" : ""}">${html(status)}</span></div>
      <div class="drawing">
      <svg viewBox="0 0 640 276" role="img" aria-label="${html(l.system + " · " + status)}">
        <defs>
          <pattern id="grid" width="18" height="18" patternUnits="userSpaceOnUse"><path d="M18 0H0V18" fill="none" stroke="#7198ad" stroke-opacity=".14"/></pattern>
          <linearGradient id="hardware" x2="0" y2="100%" gradientUnits="objectBoundingBox"><stop stop-color="#29485b"/><stop offset="1" stop-color="#183040"/></linearGradient>
        </defs>
        <rect width="640" height="276" fill="url(#grid)"/>
        <g fill="none" stroke-linecap="round" stroke-linejoin="round">
          <path class="pipe hot" d="M173 113H279Q304 113 304 91V75Q304 62 321 62H485"/>
          <path class="pipe cool" d="M485 121H352Q332 121 332 139V151Q332 164 315 164H173"/>
          ${tank ? `<path class="pipe hot" d="M279 113H306Q319 113 319 132V185Q319 204 341 204H498"/>
          <path class="pipe cool" d="M498 236H334Q303 236 303 209V179Q303 164 285 164H173"/>` : ""}
          ${activeHeat ? `<path class="flow hot" d="M173 113H279Q304 113 304 91V75Q304 62 321 62H485"/>
          <path class="flow cool" d="M485 121H352Q332 121 332 139V151Q332 164 315 164H173"/>` : ""}
          ${activeTank ? `<path class="flow hot" d="M173 113H306Q319 113 319 132V185Q319 204 341 204H498"/>
          <path class="flow cool" d="M498 236H334Q303 236 303 209V179Q303 164 285 164H173"/>` : ""}
        </g>
        <g fill="url(#hardware)" stroke="#7198ad" stroke-width="2">
          <rect x="37" y="32" width="140" height="174" rx="11"/>
          <path d="M37 45h140M130 45v153M47 206v8h19v-8m81 0v8h19v-8" fill="none"/>
          <rect x="140" y="56" width="25" height="12" rx="3" fill="#122636"/>
          <path d="M143 178h19m-19 6h19m-19 6h19" fill="none" stroke-opacity=".6"/>
        </g>
        <defs>
          <path id="fan-blade" d="M0 0C-12-11-8-24 0-24 8-24 10-13 0 0Z"/>
        </defs>
        ${[83, 159].map(cy => `<g transform="translate(85 ${cy})">
          <circle r="33" fill="#122636" stroke="#7198ad" stroke-width="2"/>
          <g class="fan ${running ? "spinning" : ""}" fill="#789aad">
            <use href="#fan-blade"/><use href="#fan-blade" transform="rotate(90)"/>
            <use href="#fan-blade" transform="rotate(180)"/><use href="#fan-blade" transform="rotate(270)"/>
          </g>
          <circle r="27" fill="none" stroke="#7198ad" stroke-opacity=".45"/>
          <circle r="4" fill="#a5c9d4"/>
        </g>`).join("")}
        <g fill="url(#hardware)" stroke="#7198ad" stroke-width="2">
          <rect x="484" y="48" width="114" height="84" rx="12"/>
          ${floor ? `<path d="M499 81h73q10 0 10 8t-10 8h-63q-10 0-10 8t10 8h73" fill="none" stroke="#f4a489" stroke-width="4"/>`
            : `<path d="M500 63v53m16-53v53m16-53v53m16-53v53m16-53v53m16-53v53" stroke="#b0ccd8" stroke-opacity=".74" stroke-width="6" stroke-linecap="round"/>`}
          ${tank ? `<rect x="497" y="169" width="82" height="88" rx="16"/><path d="M509 224h58m-58 7h58" stroke="#61bcf1" stroke-opacity=".62"/><path d="M538 185q-12 15-12 20a12 12 0 0 0 24 0q0-5-12-20Z" fill="#61bcf1" stroke="none"/>` : ""}
        </g>
        <g font-size="16" text-anchor="middle" fill="#cee7ef">
          <text x="105" y="238">${html(l.heatPump)}</text><text x="541" y="32">${html(l[type] || l.heatingLoop)}</text>
          <text x="236" y="103" fill="#ffb6a1">${html(this.number(state.voda?.vystup))}</text>
          <text x="236" y="189" fill="#9cd0ff">${html(this.number(state.voda?.spiatocka))}</text>
          ${tank ? `<text x="442" y="228">${html(l.dhwShort)}</text>` : ""}
        </g>
      </svg></div>
      <div class="system-links">${[["compressor", l.compressor], ["supply", l.supply], ["return", l.return], ...(tank ? [["hotWater", l.hotWater]] : [])]
        .map(([key, title]) => `<button data-metric="${key}">${html(title)} <span aria-hidden="true">↗</span></button>`).join("")}</div></section>`;
  }

  overview(state) {
    const l = this.l, {metrics, rooms} = this.measurements(state);
    const rows = [...metrics, ...rooms];
    const selected = rows.find(row => row.key === this.metric);
    const chart = selected ? [selected] : metrics.slice(0, 3);
    const alerts = (state.poplachy || []).filter(row => row.text);
    const error = state.chyba_tc;
    const agent = state.agent || {};
    const online = Object.entries({esp: state.online?.esp, collector: state.online?.zberac, ha: state.online?.ha});
    const zones = state.zone_telemetry || [];
    const night = state.night_state;
    const phase = night?.phase === "night" ? l.nightActive : l[night?.phase];
    return `${this.schematic(state)}
      ${phase ? `<section class="card phase-strip"><strong>${html(phase)}</strong>
        ${night.water_phase ? `<span>${html(l.waterPhase)} · ${html(this.phaseLabel(night.water_phase))}</span>` : ""}
        <button data-view="night">${html(l.night)}</button></section>` : ""}
      <section class="metrics" aria-label="${html(l.measurements)}">${metrics.map(row => this.metricButton(row)).join("")}</section>
      <section id="chart" class="card chart" tabindex="-1">${this.chartMarkup(chart, selected, rows)}</section>
      ${rooms.length ? `<section class="card"><h2>${html(l.rooms)}</h2><div class="metrics inside">${rooms.map(row => this.metricButton(row)).join("")}</div></section>` : ""}
      ${zones.length ? `<details class="card"><summary>${html(l.zones)}</summary><div class="reading-list">${zones.map(row =>
        `<div><span>${html(row.message || row.key)}</span><b>${html(this.number(row.value, row.unit || ""))}</b>
        <small>${html(l[row.status] || l.unavailable)}</small></div>`).join("")}</div></details>` : ""}
      <div class="summary-grid"><section class="card"><h2>${html(l.agent)}</h2>
      <p><strong>${html(l[agent.rezim] || "—")}</strong>${agent.posledny_beh ? " · " + html(this.date(agent.posledny_beh)) : ""}</p>
      ${agent.zhrnutie ? `<p class="agent-text">${html(agent.zhrnutie)}</p>` : ""}
      </section><section class="card"><h2>${html(l.diagnostics)}</h2>
      <div class="reading-list">${online.map(([key, value]) => `<div><span>${html(l[key])}</span>
      <strong class="${value === false ? "warn" : ""}">${html(value === true ? l.connected : value === false ? l.disconnected : "—")}</strong></div>`).join("")}</div>
      ${error ? `<p class="warn">${html(l.errorCode)} · ${html(error)}</p>` : ""}
      ${alerts.length ? `<ul class="alerts">${alerts.map(row => `<li>${html(row.text)}</li>`).join("")}</ul>` : ""}
      </section></div>`;
  }

  date(ts, options = {dateStyle: "short", timeStyle: "short"}) {
    return new Date(ts * 1000).toLocaleString(this._hass?.language, options);
  }

  chartMarkup(series, selected, choices) {
    const l = this.l;
    const title = selected ? selected.label || l[selected.key] : l.waterChart;
    const data = this.history.filter(row => Number.isFinite(row.ts));
    const read = (row, key) => key.startsWith("room:") ? row.rooms?.[key.slice(5)] : row[key];
    const values = data.flatMap(row => series.map(metric => read(row, metric.key))).filter(Number.isFinite);
    const controls = `<div class="chart-head"><h2>${html(title)}</h2><div class="chart-controls">
      <select id="chart-series" aria-label="${html(l.measurement)}"><option value="">${html(l.waterChart)}</option>
      ${choices.map(row => `<option value="${html(row.key)}"${row === selected ? " selected" : ""}>${html(row.label || l[row.key])}</option>`).join("")}</select>
      <select id="history-range" aria-label="${html(l.period)}"><option value="24">24 h</option><option value="168"${this.hours === 168 ? " selected" : ""}>7 d</option></select>
      </div></div>`;
    if (!values.length) {
      this.graph = null;
      return controls + `<p class="muted">${html(this.loading ? l.loading : l.noHistory)}</p>`;
    }
    const plot = {left: 52, right: 596, top: 14, bottom: 177};
    const min = Math.min(...values), max = Math.max(...values);
    const step = Math.max(.5, Math.ceil((max - min) / 4));
    const low = Math.floor(min / step) * step, high = Math.max(low + step * 4, max);
    const start = data[0].ts, length = Math.max(3600, data.at(-1).ts - start);
    const x = ts => plot.left + (ts - start) / length * (plot.right - plot.left);
    const y = value => plot.bottom - (value - low) / (high - low) * (plot.bottom - plot.top);
    const fmt = new Intl.NumberFormat(this._hass?.language, {maximumFractionDigits: 1});
    const ticks = Array.from({length: 5}, (_, i) => low + (high - low) * i / 4);
    const paths = series.map(metric => {
      let previous = null;
      return data.map(row => {
        const value = read(row, metric.key);
        if (!Number.isFinite(value)) { previous = null; return ""; }
        const from = previous !== null && row.ts - previous <= 3600 ? "L" : "M";
        previous = row.ts;
        return `${from}${x(row.ts).toFixed(1)} ${y(value).toFixed(1)}`;
      }).join(" ");
    });
    const available = data.filter(row => series.some(metric => Number.isFinite(read(row, metric.key))));
    this.graph = {data: available, series, read, x, y, plot};
    const initial = Math.min(this.chartIndex ?? available.length - 1, available.length - 1);
    const axisOptions = this.hours === 168 && data.length > 24 ? {weekday: "short", day: "numeric"} : {hour: "2-digit", minute: "2-digit"};
    return controls + `<div class="chart-plot">
      <svg id="trend" viewBox="0 0 618 209" role="img" aria-label="${html(title)}">
      ${ticks.map(v => `<line class="gridline" x1="52" x2="596" y1="${y(v)}" y2="${y(v)}"/>
        <text x="43" y="${y(v) + 4}" text-anchor="end">${html(fmt.format(v))}</text>`).join("")}
      ${paths.map((path, i) => `<path class="series" d="${path}" stroke="${series[i].color}"/>`).join("")}
      ${[0, Math.floor((data.length - 1) / 2), data.length - 1].map((i, k) =>
        `<text x="${x(data[i].ts)}" y="201" text-anchor="${["start", "middle", "end"][k]}">${html(this.date(data[i].ts, axisOptions))}</text>`).join("")}
      <line id="cursor" x1="0" y1="14" x2="0" y2="177"/><g id="points"></g></svg>
      <label class="sr-only" for="chart-time">${html(l.chartTime)}</label>
      <input id="chart-time" type="range" min="0" max="${available.length - 1}" value="${initial}">
      </div><div class="chart-reading"><time id="chart-stamp"></time><div id="chart-values"></div></div>`;
  }

  positionChart(index) {
    const {data, series, read, x, y} = this.graph;
    const row = data[index], root = this.shadowRoot;
    const position = x(row.ts), cursor = root.querySelector("#cursor");
    cursor.setAttribute("x1", position);
    cursor.setAttribute("x2", position);
    root.querySelector("#chart-time").value = index;
    root.querySelector("#chart-stamp").textContent = this.date(row.ts);
    root.querySelector("#points").innerHTML = series.map(metric => {
      const value = read(row, metric.key);
      return Number.isFinite(value) ? `<circle cx="${position}" cy="${y(value)}" r="4" fill="${metric.color}"/>` : "";
    }).join("");
    root.querySelector("#chart-values").innerHTML = series.map(metric => `<span><i style="background:${metric.color}"></i>
      ${html(metric.label || this.l[metric.key])} <strong>${html(this.number(read(row, metric.key), metric.unit))}</strong></span>`).join("");
  }

  radiatorDetails(row) {
    const l = this.l;
    const goal = typeof row.observed_target === "number"
      ? `<span class="radiator-detail">${html(l.observedTarget)} · ${html(this.number(row.observed_target))}</span>` : "";
    const valve = typeof row.valve === "number" && Number.isFinite(row.valve)
      ? `<span class="radiator-detail">${html(l.valve)} · ${html(this.number(row.valve, "%"))}</span>` : "";
    const restore = row.pending_restore
      ? `<span class="radiator-detail">${html(l.pendingRestore)} · ${html(this.number(row.original))}</span>` : "";
    return goal + valve + restore;
  }

  phaseLabel(value) {
    const sk = this._hass?.language?.startsWith("sk");
    const phases = {pending: sk ? "Čaká" : "Pending", active: sk ? "Aktívna" : "Active",
      paused: sk ? "Pozastavená" : "Paused", waiting: sk ? "Čaká na podmienky" : "Waiting for conditions",
      override: sk ? "Ručný zásah" : "Manual override", error: sk ? "Chyba" : "Error"};
    return phases[value] || String(value);
  }

  render() {
    const l = this.l, entry = this.entry, state = entry?.state || {};
    const url = /^https?:\/\//i.test(entry?.url || "") ? entry.url : null;
    const body = entry ? this[this.view](state) : `<p class="card">${html(this.loading ? l.loading : this.loadError || l.empty)}</p>`;
    this.shadowRoot.innerHTML = `<style>
      :host{display:block;color:var(--primary-text-color,#182831);font-family:var(--paper-font-body1_-_font-family,system-ui,sans-serif);background:var(--primary-background-color,#f3f6f7);min-height:100%}
      *{box-sizing:border-box}
      .bar{display:flex;align-items:center;gap:12px;min-height:56px;padding:0 12px;border-bottom:1px solid var(--divider-color,#d7e1e6);background:var(--card-background-color,#fff)}
      h1,h2,p{margin:0} h1{font-size:20px;letter-spacing:-.025em} h2{font-size:18px;letter-spacing:-.02em}
      p+p{margin-top:8px} main{max-width:1120px;margin:auto;padding:20px;display:grid;gap:16px}
      .head,.toolbar,nav,.commands,.chart-controls,.system-links{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
      .head,.chart-head,.system-head{justify-content:space-between}
      button,select,input{font:inherit;color:inherit} button,.link,select{border:1px solid var(--divider-color,#d7e1e6);border-radius:10px;background:var(--card-background-color,#fff);padding:9px 13px;color:inherit;cursor:pointer;text-decoration:none}
      button[aria-current="true"],button.primary{background:var(--primary-color,#046986);color:var(--text-primary-color,#fff);border-color:transparent}
      button:disabled{opacity:.55;cursor:default} a:focus-visible,button:focus-visible,input:focus-visible,select:focus-visible,summary:focus-visible{outline:2px solid var(--primary-color,#046986);outline-offset:2px}
      .card{border:1px solid var(--divider-color,#d7e1e6);border-radius:17px;background:var(--card-background-color,#fff);padding:17px;min-width:0}
      .card>h2{margin-bottom:13px}.card>summary{cursor:pointer;font-weight:650;font-size:17px}
      .metrics,.fields,.rooms,.summary-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(150px,100%),1fr));gap:10px}
      .summary-grid{grid-template-columns:repeat(auto-fit,minmax(min(290px,100%),1fr));gap:16px}
      .metric,.rooms>div,.field{display:grid;gap:6px;min-width:0}.metric{text-align:left;padding:13px 15px;align-content:start;border-radius:14px}
      .metric:hover,.metric[aria-pressed="true"]{border-color:var(--primary-color,#046986)}
      .metric ha-icon{--mdc-icon-size:20px;color:var(--metric-accent)}
      .metric-name,.muted,.metric small,.metric .radiator-detail,.help,.reading-list small,.chart-reading time{color:var(--secondary-text-color,#4d6876)}
      .metric strong,.rooms strong{font-size:clamp(1.25rem,3vw,1.8rem);line-height:1.12;letter-spacing:-.045em;font-variant-numeric:tabular-nums}
      .metric .radiator-detail,.rooms .radiator-detail{font-size:.82rem;display:block}
      .rooms>div{border:1px solid var(--divider-color,#d7e1e6);border-radius:12px;padding:10px}.rooms{margin-top:12px}
      .field input,.field select{width:100%;padding:8px;border:1px solid var(--divider-color,#d7e1e6);border-radius:7px;background:var(--primary-background-color,#f3f6f7)}
      select{max-width:100%} fieldset{margin:0;padding:0;border:0} form button{margin-top:12px}
      .checkbox{display:flex;align-items:center;gap:6px}.help{grid-column:1/-1}
      .system{background:#102939;color:#edfaff;border-radius:20px;overflow:hidden;border:1px solid #314c5e;box-shadow:0 12px 30px #102a3b22}
      .system-head{padding:18px 22px 10px;display:flex;align-items:flex-start;gap:12px}
      .system-head h2{font-size:clamp(1.2rem,4vw,1.75rem);letter-spacing:-.04em}
      .system-head p{color:#abccd7;margin-top:3px}
      .system-status{white-space:normal;background:#203d4e;border:1px solid #426575;color:#e0f6ff;padding:6px 10px;border-radius:90px;font-size:.81rem;text-align:center}
      .system-status.running{background:#123d3d;border-color:#427f73;color:#9be9c8}
      .drawing{max-width:720px;margin:auto}.drawing svg{width:100%;height:auto;display:block}
      .system-links{padding:0 18px 16px;justify-content:center}.system-links button{background:#203d4e;border-color:#426575;color:#e0f6ff;padding:6px 9px;font-size:.82rem}
      .system-links button:hover{border-color:#9be9c8}.system-links span{margin-left:3px;color:#8bcbdf}
      .pipe{stroke-width:7;opacity:.38}.hot{stroke:#f58969}.cool{stroke:#5daeff}
      .flow{stroke-width:3;stroke-dasharray:3 16;animation:flow 1.35s linear infinite}
      .flow.cool{animation-direction:reverse}.fan{transform-origin:0 0}.fan.spinning{animation:fan 2.4s linear infinite}
      @keyframes flow{to{stroke-dashoffset:-38}} @keyframes fan{to{transform:rotate(360deg)}}
      @media(prefers-reduced-motion:reduce){.flow,.fan.spinning{animation:none}}
      .phase-strip{display:flex;align-items:center;gap:8px 14px;flex-wrap:wrap}.phase-strip button{margin-inline-start:auto}
      .chart{scroll-margin:12px}
      .chart-head{display:flex;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:12px}
      .chart-plot svg{display:block;width:100%;height:auto;max-height:300px;touch-action:pan-y}
      .chart-plot svg text{font-size:13px;fill:var(--secondary-text-color,#4d6876)}
      .gridline{stroke:var(--divider-color,#d7e1e6)} .series{fill:none;stroke-width:2;vector-effect:non-scaling-stroke;stroke-linecap:round;stroke-linejoin:round}
      #cursor{stroke:var(--secondary-text-color,#4d6876);stroke-opacity:.55;stroke-dasharray:4 4;pointer-events:none}
      #chart-time{display:block;width:calc(100% - 32px);margin:2px 16px 8px;accent-color:var(--primary-color,#046986)}
      .chart-reading{display:grid;gap:8px;font-size:.9rem}.chart-reading div{display:flex;flex-wrap:wrap;gap:9px 16px}
      .chart-reading i{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:5px}
      .chart-reading strong{font-variant-numeric:tabular-nums}.reading-list>div{display:flex;justify-content:space-between;align-items:baseline;gap:8px;flex-wrap:wrap;padding:6px 0;border-bottom:1px solid var(--divider-color,#d7e1e6)}
      .agent-text{white-space:pre-wrap;overflow-wrap:anywhere}.warn,.alerts{color:var(--error-color,#b63d2e)}.alerts{padding-inline-start:18px}
      .sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
      @media(max-width:600px){main{padding:12px;gap:12px}.metrics{grid-template-columns:repeat(2,minmax(0,1fr))}.system-head{padding:14px 14px 4px}.card,.metric{padding:12px}.chart-plot svg text{font-size:17px}}
      </style><header class="bar"><ha-menu-button></ha-menu-button><h1>${html(l.title)}</h1></header>
      <main><div class="head">
        ${entry ? `<nav aria-label="${html(l.title)}">${tabs.map(v => `<button data-view="${v}" aria-current="${v === this.view}">${html(l[v])}</button>`).join("")}</nav>` : ""}
        <div class="toolbar">
        ${this.entries?.length > 1 ? `<select id="entry" aria-label="${html(l.title)}">${this.entries.map(e => `<option value="${html(e.id)}"${e.id === this.selected ? " selected" : ""}>${html(e.title)}</option>`).join("")}</select>` : ""}
        <button id="refresh" ${this.loading ? "disabled" : ""}>${html(l.refresh)}</button>
        ${url ? `<a class="link" href="${html(url)}" target="_blank" rel="noopener noreferrer">${html(l.full)}</a>` : ""}
      </div></div>
      ${entry && (!entry.online || this.loadError) ? `<p role="status">${html(l.offline)}</p>` : ""}
      ${this.message ? `<div role="status">${html(this.message)}</div>` : ""}${body}</main>`;
    const root = this.shadowRoot;
    const menu = root.querySelector("ha-menu-button");
    menu.hass = this._hass; menu.narrow = this._narrow;
    root.querySelector("#refresh").onclick = () => this.refresh();
    root.querySelector("#entry")?.addEventListener("change", e => {
      if (this.loading) { e.target.value = this.selected; return; }
      this.selected = e.target.value;
      this.formDraft = null; this.message = ""; this.history = []; this.metric = ""; this.chartIndex = null;
      this.refresh();
    });
    root.querySelectorAll("[data-view]").forEach(button => button.onclick = async () => {
      if (this.loading) return;
      this.view = button.dataset.view;
      this.formDraft = null;
      this.message = "";
      if (this.view === "overview" || this.view === "night") await this.refresh();
      else this.render();
      root.querySelector(`[data-view="${this.view}"]`)?.focus();
    });
    root.querySelectorAll("form").forEach(form => form.onsubmit = e => {
      e.preventDefault();
      const values = Object.fromEntries(new FormData(form));
      const action = form.dataset.action;
      if (action === "night") {
        values.sleep_auto = form.elements.sleep_auto.checked;
        for (const k of ["bedroom_min","kids_min"]) {
          if (k in values) values[k] = values[k] === "" ? null : Number(values[k]);
        }
        values.delta = -Number(values.delta);
      }
      if (action === "target") return this.save(action, {value: Number(values.roomTarget)});
      this.save(action, values);
    });
    root.querySelectorAll("[data-command]").forEach(button => button.onclick = () => this.save(button.dataset.command, {}));
    const valveEntry = this.selected;
    const valvePanel = root.querySelector("heating-valves");
    if (valvePanel) {
      import("/samsung_heat_pump_ai_control_valves.js?v=2.15.0").then(() => {
        if (!valvePanel.isConnected) return;
        valvePanel.configure(this._hass.language, values =>
          this._hass.callWS({type: domain + "/valves", entry_id: valveEntry, values: values || {}}));
      }).catch(() => {
        valvePanel.textContent = l === labels.sk ? "Po aktualizácii reštartuj Home Assistant."
          : "Restart Home Assistant after updating the integration.";
      });
    }
    root.querySelector("heating-sensor-setup")?.configure({
      language: this._hass.language, showVentilation: true,
      request: body => this._hass.callWS({
        type: domain + "/sensor_setup", entry_id: this.selected, values: body || {},
      }),
    });
    root.querySelector("heating-vacation-panel")?.configure(this._hass.language, values =>
      this._hass.callWS({type: domain + "/vacation", entry_id: this.selected, values}));
    if (this.view === "overview" && entry) this.bindChart();
  }

  bindChart() {
    const root = this.shadowRoot;
    root.querySelectorAll("[data-metric]").forEach(button => button.onclick = () => {
      this.metric = button.dataset.metric;
      this.chartIndex = null;
      this.render();
      root.querySelector("#chart").focus();
    });
    root.querySelector("#chart-series").onchange = e => {
      this.metric = e.target.value;
      this.chartIndex = null;
      this.render();
      root.querySelector("#chart-series").focus();
    };
    root.querySelector("#history-range").onchange = async e => {
      if (this.loading) { e.target.value = this.hours; return; }
      this.hours = Number(e.target.value);
      this.history = [];
      this.chartIndex = null;
      await this.refresh();
      root.querySelector("#history-range").focus();
    };
    if (!this.graph) return;
    const slider = root.querySelector("#chart-time");
    slider.oninput = () => {
      this.chartIndex = Number(slider.value);
      this.positionChart(this.chartIndex);
    };
    const trend = root.querySelector("#trend");
    trend.onpointermove = trend.onpointerdown = e => {
      if (e.type === "pointermove" && e.pointerType === "touch") return;
      const transform = trend.getScreenCTM();
      if (!transform) return;
      const point = new DOMPoint(e.clientX, e.clientY).matrixTransform(transform.inverse());
      const {data, x} = this.graph;
      this.chartIndex = data.reduce((best, row, i) =>
        Math.abs(x(row.ts) - point.x) < Math.abs(x(data[best].ts) - point.x) ? i : best, 0);
      this.positionChart(this.chartIndex);
    };
    this.positionChart(Number(slider.value));
  }

  connectedCallback() {
    this.timer = setInterval(() => {
      if (this._hass && this.view === "overview" && !document.hidden &&
          !this.shadowRoot.activeElement?.matches("input, select, summary")) this.refresh(true);
    }, 30000);
  }

  disconnectedCallback() {
    clearInterval(this.timer);
  }
}

if (!customElements.get("samsung-heating-panel")) customElements.define("samsung-heating-panel", SamsungHeatingPanel);
