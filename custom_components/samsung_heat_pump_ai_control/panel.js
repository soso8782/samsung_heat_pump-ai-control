const domain = "samsung_heat_pump_ai_control";

const labels = {
  en: {
    title: "Samsung Heating", overview: "Overview", night: "Night schedule", controls: "Controls",
    full: "Open full heating app", refresh: "Refresh", offline: "Heating server unavailable",
    loading: "Loading heating data…", empty: "No heating installation is currently loaded.",
    temperature: "Water temperatures · last 24 hours", noHistory: "No water history available.",
    supply: "Supply", return: "Return", target: "Water target", outdoor: "Outside",
    rooms: "Rooms", compressor: "Compressor", hotWater: "Hot water", save: "Save",
    saved: "Saved to the heating app.", failed: "The change could not be saved.",
    normal: "Daytime", ramp: "Morning recovery", nightActive: "Night setback active",
    away: "Away", phase: "Current phase", next: "Next scheduled change", mode: "Mode",
    off: "Off", advise: "Advise only", control: "Control",
    sleep_auto: "Automatic radiator schedule", delta: "Reference room setback (°C)",
    bedroom: "Bedroom radiator target (°C)", kids: "Children’s radiator target (°C)",
    start: "Weekday start", start_we: "Weekend start", wake: "Weekday restore", wake_we: "Weekend restore",
    upgrade: "Update the heating server to edit the schedule here.",
    prec_mode: "Away mode", away_value: "Away target (°C)", agent: "Agent mode",
    roomTarget: "Reference room target", boost: "Boost hot water", run: "Run agent now",
    applied: "Target set by the schedule", original: "Previous target", manual: "Manual change",
    measuredRoom: "Measured room temperature", observedTarget: "Observed radiator target", valve: "Valve",
    pendingRestore: "Daytime restore pending", waterPhase: "Water phase",
    note: "Times use the heating server’s time zone. The automatic two-room schedule applies to radiator profiles.",
  },
  sk: {
    title: "Samsung kúrenie", overview: "Prehľad", night: "Nočný útlm", controls: "Ovládanie",
    full: "Otvoriť celú aplikáciu kúrenia", refresh: "Obnoviť", offline: "Server kúrenia je nedostupný",
    loading: "Načítavam údaje o kúrení…", empty: "Nie je načítaná žiadna inštalácia kúrenia.",
    temperature: "Teploty vody · posledných 24 hodín", noHistory: "História teploty vody nie je dostupná.",
    supply: "Výstupná voda", return: "Spiatočka", target: "Cieľ vody", outdoor: "Vonku",
    rooms: "Izby", compressor: "Kompresor", hotWater: "Teplá voda", save: "Uložiť",
    saved: "Uložené do aplikácie kúrenia.", failed: "Zmenu sa nepodarilo uložiť.",
    normal: "Denný režim", ramp: "Ranný nábeh", nightActive: "Nočný útlm prebieha",
    away: "Preč z domu", phase: "Aktuálny stav", next: "Najbližšia zmena", mode: "Režim",
    off: "Vypnuté", advise: "Len radí", control: "Riadi",
    sleep_auto: "Automatický režim radiátorov", delta: "Útlm referenčnej izby (°C)",
    bedroom: "Cieľ hlavice v spálni (°C)", kids: "Cieľ hlavice v detskej (°C)",
    start: "Začiatok v pracovný deň", start_we: "Začiatok cez víkend", wake: "Návrat v pracovný deň", wake_we: "Návrat cez víkend",
    upgrade: "Na úpravu rozvrhu tu aktualizuj server kúrenia.",
    prec_mode: "Režim neprítomnosti", away_value: "Cieľ pri odchode (°C)", agent: "Režim agenta",
    roomTarget: "Cieľ referenčnej izby", boost: "Rýchly ohrev TÚV", run: "Spustiť agenta",
    applied: "Cieľ z nočného plánu", original: "Pôvodný cieľ", manual: "Ručná zmena",
    measuredRoom: "Nameraná teplota izby", observedTarget: "Zistený cieľ radiátora", valve: "Ventil",
    pendingRestore: "Čaká sa na denný návrat", waterPhase: "Fáza vody",
    note: "Časy platia v časovom pásme servera kúrenia. Automatický plán pre dve hlavice platí pri radiátorovom profile.",
  },
};

const html = value => String(value ?? "").replace(/[&<>"']/g, c =>
  ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"})[c]);
const tabs = ["overview", "night", "controls"];
const modeValues = ["off", "advise", "control"];

class SamsungHeatingPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode: "open"});
    this.view = "overview";
    this.entries = null;
    this.message = "";
    this.history = [];
    this.request = 0;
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

  async refresh() {
    if (this.loading) return;
    this.loading = true;
    const id = ++this.request;
    this.render();
    try {
      const entries = await this._hass.callWS({type: domain + "/panel"});
      if (id !== this.request) return;
      this.entries = entries;
      this.loadError = "";
      if (!entries.some(entry => entry.id === this.selected)) this.selected = entries[0]?.id;
      if (this.view === "overview") await this.loadHistory();
    } catch (error) {
      this.entries ||= [];
      this.loadError = this.l.offline;
    } finally {
      this.loading = false;
      this.render();
    }
  }

  async loadHistory() {
    const entryId = this.selected;
    this.history = [];
    if (!entryId) return;
    try {
      const rows = await this._hass.callWS({type: domain + "/history", entry_id: entryId});
      if (this.selected === entryId) this.history = rows;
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
        `<div><b>${html((state.izby || []).find(r => r.kluc === room)?.nazov || l[room === "spalna" ? "bedroom" : "kids"])}</b>
          <strong>${html(this.number(row.room_temperature))}</strong>${this.radiatorDetails(row)}
          ${row.manual ? `<p>${html(l.manual)}</p>` : ""}</div>`).join("")}</div></section>`;
    if (!state.night_schedule) return info + `<p class="card">${html(l.upgrade)}</p>`;
    const n = {...state.night_schedule, ...(this.formDraft?.action === "night" ? this.formDraft.values : {})};
    const delta = Math.abs(n.delta);
    return info + this.form("night", this.mode("mode", n.mode) +
      `<label class="checkbox"><input type="checkbox" name="sleep_auto" ${n.sleep_auto ? "checked" : ""}> ${html(l.sleep_auto)}</label>` +
      this.field("bedroom", n.bedroom, "number", 15, 30) + this.field("kids", n.kids, "number", 15, 30) +
      this.field("start", n.start, "time") + this.field("start_we", n.start_we, "time") +
      this.field("wake", n.wake, "time") + this.field("wake_we", n.wake_we, "time") +
      this.field("delta", delta, "number", 0, 2) + `<p class="help">${html(l.note)}</p>`, l.night);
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

  overview(state) {
    const l = this.l;
    const values = [["outdoor", state.vonku], ["supply", state.voda?.vystup], ["return", state.voda?.spiatocka],
      ["compressor", state.kompresor?.frekvencia, "Hz"], ["hotWater", state.tuv?.teplota]];
    if (state.night_state?.water_phase) values.push(["waterPhase", this.phaseLabel(state.night_state.water_phase), ""]);
    const radiatorRows = state.night_state?.radiators || {};
    return `<div class="tiles">${values.map(([key, value, unit]) =>
      `<div class="card tile"><span>${html(l[key])}</span><strong>${html(key === "waterPhase" ? value : this.number(value, unit))}</strong></div>`).join("")}</div>
      <section class="card"><h2>${html(l.temperature)}</h2>
      ${this.history.some(row => typeof row.supply === "number" || typeof row.return === "number" || typeof row.target === "number")
        ? `<canvas role="img" aria-label="${html(l.temperature)}"></canvas><div class="legend">${this.chartSeries().map(([key, color]) =>
          `<span><i style="background:${color}"></i>${html(l[key])}</span>`).join("")}</div>`
        : `<p>${html(l.noHistory)}</p>`}</section>
      <section class="card"><h2>${html(l.rooms)}</h2><div class="rooms">${(state.izby || []).map(room => {
        const detail = radiatorRows[room.kluc] || {};
        const measured = detail.room_temperature ?? room.teplota;
        return `<div><span>${html(room.nazov)}</span><strong>${html(this.number(measured))}</strong>
          ${this.radiatorDetails(detail)}</div>`;
      }).join("")}</div></section>`;
  }

  radiatorDetails(row) {
    const l = this.l;
    const goal = typeof row.observed_target === "number"
      ? `<p>${html(l.observedTarget)} · ${html(this.number(row.observed_target))}</p>` : "";
    const valve = typeof row.valve === "number" && Number.isFinite(row.valve)
      ? `<p>${html(l.valve)} · ${html(this.number(row.valve, "%"))}</p>` : "";
    const restore = row.pending_restore
      ? `<p>${html(l.pendingRestore)} · ${html(this.number(row.original))}</p>` : "";
    return goal + valve + restore;
  }

  phaseLabel(value) {
    const sk = this._hass?.language?.startsWith("sk");
    const phases = {pending: sk ? "Čaká" : "Pending", active: sk ? "Aktívna" : "Active",
      paused: sk ? "Pozastavená" : "Paused", waiting: sk ? "Čaká na podmienky" : "Waiting for conditions",
      override: sk ? "Ručný zásah" : "Manual override", error: sk ? "Chyba" : "Error"};
    return phases[value] || String(value);
  }

  chartSeries() {
    return [["supply", "#ef8354"], ["return", "#438ad6"], ["target", "#55a77c"]];
  }

  drawChart(canvas) {
    const dpr = devicePixelRatio || 1;
    const width = canvas.clientWidth, height = canvas.clientHeight;
    if (!width || !height) return;
    canvas.width = width * dpr; canvas.height = height * dpr;
    const ctx = canvas.getContext("2d");
    ctx.scale(dpr, dpr);
    const series = this.chartSeries(), data = this.history;
    const values = data.flatMap(row => series.map(([key]) => row[key])).filter(Number.isFinite);
    const low = Math.floor(Math.min(...values) / 5) * 5, high = Math.max(low + 5, Math.ceil(Math.max(...values) / 5) * 5);
    const left = 40, top = 12, right = width - 18, bottom = height - 23;
    const x = i => left + i * (right - left) / Math.max(data.length - 1, 1);
    const y = value => bottom - (bottom - top) * (value - low) / (high - low);
    const color = getComputedStyle(this).getPropertyValue("--secondary-text-color").trim() || "#777";
    ctx.font = "11px sans-serif";
    ctx.fillStyle = color;
    for (let i = 0; i <= 4; i++) {
      const v = low + (high - low) * i / 4;
      ctx.fillText(v.toFixed(0) + "°", 4, y(v) + 4);
      ctx.strokeStyle = color;
      ctx.globalAlpha = .25; ctx.beginPath(); ctx.moveTo(left, y(v)); ctx.lineTo(right, y(v)); ctx.stroke();
    }
    ctx.globalAlpha = 1;
    for (const [key, lineColor] of series) {
      ctx.strokeStyle = lineColor;
      ctx.lineWidth = 2;
      ctx.beginPath();
      let previous = false;
      data.forEach((row, i) => {
        if (!Number.isFinite(row[key])) { previous = false; return; }
        ctx[previous ? "lineTo" : "moveTo"](x(i), y(row[key]));
        previous = true;
      });
      ctx.stroke();
    }
    [0, Math.floor(data.length / 2), data.length - 1].forEach((i, n) => {
      const time = new Date(data[i].ts * 1000).toLocaleTimeString(this._hass.language, {hour: "2-digit", minute: "2-digit"});
      ctx.textAlign = ["left", "center", "right"][n];
      ctx.fillText(time, x(i), height - 5);
    });
  }

  render() {
    const l = this.l, entry = this.entry, state = entry?.state || {};
    const url = /^https?:\/\//i.test(entry?.url || "") ? entry.url : null;
    const body = entry ? this[this.view](state) : `<p class="card">${html(this.loading ? l.loading : this.loadError || l.empty)}</p>`;
    this.resizeObserver?.disconnect();
    this.shadowRoot.innerHTML = `<style>
      :host{display:block;color:var(--primary-text-color);font-family:var(--paper-font-body1_-_font-family,system-ui,sans-serif);background:var(--primary-background-color);min-height:100%}
      *{box-sizing:border-box} .bar{display:flex;align-items:center;gap:8px;min-height:56px;padding:0 12px;border-bottom:1px solid var(--divider-color)}
      h1{font-size:20px;margin:0} h2{font-size:17px;margin:0 0 12px} p{margin:8px 0}
      main{max-width:1060px;margin:auto;padding:16px;display:grid;gap:12px}
      .toolbar,nav,.commands,.legend{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
      button,select,input{font:inherit;color:inherit} button,.link{border:1px solid var(--divider-color);border-radius:8px;background:var(--card-background-color);padding:9px 13px;color:inherit;cursor:pointer;text-decoration:none}
      button[aria-current="true"],button.primary{background:var(--primary-color);color:var(--text-primary-color,#fff);border-color:transparent}
      button:disabled{opacity:.55;cursor:default} a:focus-visible,button:focus-visible,input:focus-visible,select:focus-visible{outline:2px solid var(--primary-color);outline-offset:2px}
      .card{border:1px solid var(--divider-color);border-radius:12px;background:var(--card-background-color);padding:14px;min-width:0}
      .tiles,.fields,.rooms{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(150px,100%),1fr));gap:10px}
      .tile,.rooms>div,.field{display:grid;gap:6px}.tile strong{font-size:1.55rem}
      .tile span,.help,.legend{color:var(--secondary-text-color)}
      .rooms>div{border-bottom:1px solid var(--divider-color);padding:6px}
      .field input,.field select, .toolbar select{width:100%;padding:8px;border:1px solid var(--divider-color);border-radius:6px;background:var(--primary-background-color)}
      .toolbar select{width:auto;max-width:100%} fieldset{margin:0;padding:0;border:0} form button{margin-top:12px}
      .checkbox{display:flex;align-items:center;gap:6px}.help{grid-column:1/-1}
      canvas{display:block;width:100%;height:220px}.legend i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:5px}
      @media(max-width:480px){main{padding:10px}.tiles{grid-template-columns:repeat(2,minmax(0,1fr))}}
      </style><header class="bar"><ha-menu-button></ha-menu-button><h1>${html(l.title)}</h1></header>
      <main><div class="toolbar">
        ${this.entries?.length > 1 ? `<select id="entry" aria-label="${html(l.title)}">${this.entries.map(e => `<option value="${html(e.id)}"${e.id === this.selected ? " selected" : ""}>${html(e.title)}</option>`).join("")}</select>` : ""}
        <button id="refresh" ${this.loading ? "disabled" : ""}>${html(l.refresh)}</button>
        ${url ? `<a class="link" href="${html(url)}" target="_blank" rel="noopener noreferrer">${html(l.full)}</a>` : ""}
      </div>
      ${entry ? `<nav aria-label="${html(l.title)}">${tabs.map(v => `<button data-view="${v}" aria-current="${v === this.view}">${html(l[v])}</button>`).join("")}</nav>` : ""}
      ${entry && !entry.online ? `<p role="status">${html(l.offline)}</p>` : ""}
      <div role="status">${html(this.message)}</div>${body}</main>`;
    const root = this.shadowRoot;
    const menu = root.querySelector("ha-menu-button");
    menu.hass = this._hass; menu.narrow = this._narrow;
    root.querySelector("#refresh").onclick = () => this.refresh();
    root.querySelector("#entry")?.addEventListener("change", e => {
      this.selected = e.target.value; this.formDraft = null; this.message = ""; this.refresh();
    });
    root.querySelectorAll("[data-view]").forEach(button => button.onclick = async () => {
      if (this.loading) return;
      this.view = button.dataset.view;
      this.formDraft = null;
      this.message = "";
      if (this.view === "overview") await this.refresh();
      else this.render();
      root.querySelector(`[data-view="${this.view}"]`)?.focus();
    });
    root.querySelectorAll("form").forEach(form => form.onsubmit = e => {
      e.preventDefault();
      const values = Object.fromEntries(new FormData(form));
      const action = form.dataset.action;
      if (action === "night") {
        values.sleep_auto = form.elements.sleep_auto.checked;
        values.delta = -Number(values.delta);
      }
      if (action === "target") return this.save(action, {value: Number(values.roomTarget)});
      this.save(action, values);
    });
    root.querySelectorAll("[data-command]").forEach(button => button.onclick = () => this.save(button.dataset.command, {}));
    const canvas = root.querySelector("canvas");
    if (canvas) {
      this.resizeObserver = new ResizeObserver(() => this.drawChart(canvas));
      this.resizeObserver.observe(canvas);
    }
  }

  disconnectedCallback() {
    this.resizeObserver?.disconnect();
  }
}

if (!customElements.get("samsung-heating-panel")) customElements.define("samsung-heating-panel", SamsungHeatingPanel);
