const copies = {
  sk: {
    title: "Preč z domu", days: "Počet dní", time: "Čas návratu", target: "Cieľ v riadiacej izbe (°C)",
    pause: "Pozastaviť plánované prihriatie TÚV", water: "Cieľ prihriatia pred návratom (°C, voliteľné)",
    waterNote: "Plán sa vzťahuje na prihriatie z Kúrenia. Bežný ohrev a ochranné cykly bojlera riadi zariadenie.",
    estimate: "Vypočítať odhad", save: "Uložiť plán", start: "Spustiť uložený plán", stop: "Ukončiť pobyt",
    loading: "Načítavam plán…", saved: "Plán uložený.", active: "Pobyt prebieha", recovery: "Dokurovanie pred návratom",
    noData: "Na odhad zatiaľ chýbajú merania.", normal: "Bežný cieľ", plan: "Odhad návratu",
    until: "Návrat", home: "Dokurovanie domu", waterTime: "Prihriatie TÚV", minutes: "min",
    homeStart: "Začiatok dokurovania", waterStart: "Začiatok prihriatia", estimated: "Orientačný odhad z meraní",
    fallback: "Odhad domu používa predvolenú rýchlosť pre nedostatok meraní.",
    limited: "Dokurovanie domu má strop 8 hodín. Dosiahnutie cieľa do návratu nemusí vyjsť.",
    waterRunning: "Prihriatie TÚV spustené.", waterUnavailable: "Prihriatie TÚV sa nepodarilo spustiť.",
    failed: "Plán sa nepodarilo načítať alebo uložiť.", car: "V CarPlay použi tlačidlá Spustiť pobyt a Ukončiť pobyt.",
    refresh: "Obnoviť", waterOff: "Bez dodatočného prihriatia",
  },
  en: {
    title: "Vacation", days: "Days away", time: "Return time", target: "Reference room target (°C)",
    pause: "Pause scheduled hot water boost", water: "Water boost target before return (°C, optional)",
    waterNote: "This controls the Heating app’s boost. The unit manages normal hot water heating and protective cycles.",
    estimate: "Calculate estimate", save: "Save plan", start: "Start saved plan", stop: "End vacation",
    loading: "Loading plan…", saved: "Plan saved.", active: "Vacation active", recovery: "Recovery before return",
    noData: "More measurements are needed for an estimate.", normal: "Normal target", plan: "Return estimate",
    until: "Return", home: "House recovery", waterTime: "Hot water boost", minutes: "min",
    homeStart: "Start house recovery", waterStart: "Start hot water boost", estimated: "Approximate estimate from measurements",
    fallback: "The house estimate uses a default heating rate because there is limited history.",
    limited: "House recovery is capped at eight hours. The target may take longer to reach.",
    waterRunning: "Hot water boost started.", waterUnavailable: "The hot water boost could not be started.",
    failed: "Could not load or save the plan.", car: "Use Start Vacation and End Vacation in CarPlay.",
    refresh: "Refresh", waterOff: "No additional boost",
  },
};

const esc = value => String(value ?? "").replace(/[&<>"']/g, ch =>
  ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"})[ch]);

class HeatingVacationPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode: "open"});
  }

  configure(language, request) {
    this.language = language;
    this.l = copies[language?.startsWith("sk") ? "sk" : "en"];
    this.request = request;
    this.load();
  }

  async load(action, values) {
    if (this.busy) return;
    this.busy = true;
    this.message = this.l.loading;
    this.render();
    try {
      const result = await this.request(action ? {action, ...values} : {});
      if (result.error) throw new Error(result.error);
      if (action === "preview") {
        this.data = {...this.data, estimate: result.estimate};
      } else {
        this.data = result;
        this.values = result.preferences;
      }
      this.message = action === "save" ? this.l.saved : "";
    } catch (error) {
      this.message = error.message || this.l.failed;
    } finally {
      this.busy = false;
      this.render();
    }
  }

  time(ts) {
    return ts ? new Date(ts * 1000).toLocaleString(this.language, {dateStyle: "short", timeStyle: "short"}) : "—";
  }

  estimate(data, waterTarget) {
    const l = this.l;
    if (!data) return `<p>${esc(l.noData)}</p>`;
    const minutes = value => `${value} ${l.minutes}`;
    return `<dl>${[
      [l.until, this.time(data.return_at)], [l.home, minutes(data.home_minutes)],
      [l.homeStart, this.time(data.home_start)],
      [l.waterTime, waterTarget == null ? l.waterOff : data.water ? minutes(data.water.minutes) : l.noData],
      ...(data.water_start ? [[l.waterStart, this.time(data.water_start)]] : []),
    ].map(([label, value]) => `<div><dt>${esc(label)}</dt><dd>${esc(value)}</dd></div>`).join("")}</dl>
    <p class="muted">${esc(l.estimated)}</p>
    ${data.home_fallback ? `<p>${esc(l.fallback)}</p>` : ""}
    ${data.home_limited ? `<p>${esc(l.limited)}</p>` : ""}`;
  }

  render() {
    const l = this.l;
    const state = this.data;
    const values = this.values;
    const active = state?.active;
    const blocked = this.busy ? "disabled" : "";
    const input = (name, label, type, extra = "") => `<label>${esc(label)}<input name="${name}" type="${type}"
      value="${esc(values[name])}" ${extra}></label>`;
    const root = this.shadowRoot;
    root.innerHTML = `<style>
      :host{display:block;color:inherit}.card{padding:18px;border:1px solid var(--divider-color,#b9c9d0);border-radius:16px;background:var(--card-background-color,#fff);margin-bottom:12px}
      h2,p{margin:0 0 10px} h2{font-size:1.15rem}.muted{color:var(--secondary-text-color,#526672)}
      .fields,dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(150px,100%),1fr));gap:10px}
      label{display:grid;gap:6px;min-width:0}.check{display:flex;align-items:center;margin:10px 0}
      input,button{box-sizing:border-box;font:inherit;color:inherit;padding:8px;border-radius:8px;border:1px solid var(--divider-color,#b9c9d0);background:var(--card-background-color,#fff)}
      input{width:100%}.check input{width:auto} .actions{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}
      .primary{background:var(--primary-color,#056483);color:var(--text-primary-color,#fff);border-color:transparent}
      :focus-visible{outline:2px solid var(--primary-color,#056483);outline-offset:2px} button:disabled{opacity:.55}
      fieldset{border:0;padding:0;margin:0;min-width:0} dd{margin:4px 0 0;font-weight:650} dt{font-size:.87rem}
      </style><section class="card"><h2>${esc(l.title)}</h2><button id="refresh" ${blocked}>${esc(l.refresh)}</button>
      <p role="status">${esc(this.message)}</p>
      ${state ? `<p class="muted">${esc(state.reference_room)} · ${esc(l.normal)} ${esc(state.normal_target ?? "—")} °C</p>
        ${active ? `<p><strong>${esc(active.recovery ? l.recovery : l.active)}</strong> · ${esc(active.target)} °C</p>
          ${active.water_status ? `<p>${esc(active.water_status === "started" ? l.waterRunning : l.waterUnavailable)}</p>` : ""}
          <button id="stop" ${blocked}>${esc(l.stop)}</button>` : `<form><fieldset ${blocked}>
          <div class="fields">
          ${input("days",l.days,"number",'min="1" max="60" required')}
          ${input("return_time",l.time,"time","required")}
          ${input("target",l.target,"number",`min="${state.limits[0]}" max="${state.limits[1]}" step=".5" required`)}
          ${state.has_dhw ? input("dhw_target",l.water,"number",'min="45" max="52" step="1"') : ""}
          </div>${state.has_dhw ? `<label class="check"><input name="pause_dhw" type="checkbox" ${values.pause_dhw ? "checked" : ""}>${esc(l.pause)}</label>
            <p class="muted">${esc(l.waterNote)}</p>` : ""}
          <div class="actions"><button type="submit" name="action" value="preview">${esc(l.estimate)}</button>
          <button type="submit" name="action" value="save">${esc(l.save)}</button>
          <button id="start" type="button" class="primary" ${state.saved ? "" : "disabled"}>${esc(l.start)}</button></div>
          </fieldset></form>`}
        <p class="muted">${esc(l.car)}</p>` : ""}
      </section>
      ${state ? `<section class="card"><h2>${esc(l.plan)}</h2>${this.estimate(active || state.estimate, (active || values).dhw_target)}</section>` : ""}`;
    root.querySelector("#refresh").onclick = () => this.load();
    const form = root.querySelector("form");
    if (form) {
      form.onsubmit = event => {
        event.preventDefault();
        const fields = new FormData(form);
        this.values = {days: Number(fields.get("days")), return_time: fields.get("return_time"),
          target: Number(fields.get("target")), pause_dhw: fields.has("pause_dhw"),
          dhw_target: fields.get("dhw_target") ? Number(fields.get("dhw_target")) : null};
        this.load(event.submitter?.value || "preview", this.values);
      };
      root.querySelector("#start").onclick = () => this.load("start");
    }
    const stop = root.querySelector("#stop");
    if (stop) stop.onclick = () => this.load("cancel");
  }
}

if (!customElements.get("heating-vacation-panel")) customElements.define("heating-vacation-panel", HeatingVacationPanel);
