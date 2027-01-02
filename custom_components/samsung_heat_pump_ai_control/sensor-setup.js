const strings = {
  sk: {
    valveVent: "Hlavica pri vetraní", automatic: "Pri otvorení znížiť cieľ na 5 °C",
    delay: "Po otvorení (s)", resumeDelay: "Po zatvorení (s)", apply: "Uložiť vetranie",
    savedVent: "Nastavenia vetrania uložené.", seconds: "0 až 600 sekúnd. Ignorovanie obnoví cieľ ihneď.",
    enabledVent: "Zapnuté", disabledVent: "Vypnuté", waiting: "Čakám na uplynutie času",
    lowering: "Overujem zníženie", low: "Cieľ 5 °C", restoring: "Obnovujem cieľ",
    manual: "Bez zásahu", retry: "Hlavica nepotvrdila zmenu, opakujem.",
    criteria: "V zime pri automatickom riadení a hlavici v režime kúrenia. Obnoví sa aktuálny denný alebo nočný cieľ.",

    ventilation: "Vetranie", ignore: "Ignorovať do zatvorenia", resume: "Obnoviť sledovanie",
    ignored: "Ignorované", noOpen: "Žiadne hlásené otvorenie.",
    ventHelp: "Ak je okno už zatvorené, môžeš hlásenie ignorovať. Kúrenie a upozornenia ho opäť zohľadnia, keď čidlo nahlási zatvorenie.",
    ventSaved: "Sledovanie bolo aktualizované aj v Kúrení.",
    title: "Zariadenia podľa izieb", load: "Načítať zariadenia", refresh: "Obnoviť zoznam",
    temperature: "Teplomer", radiator: "Hlavica alebo termostat", window: "Okno alebo dvere",
    search: "Hľadať podľa názvu alebo oblasti", device: "Zariadenie",
    choose: "Vyber zariadenie", save: "Priradiť", saved: "Priradenie uložené.", empty: "Žiadne zodpovedajúce zariadenia.",
    loading: "Načítavam…", failed: "Zariadenia sa nepodarilo načítať alebo uložiť.",
    add: "Pridať", change: "Zmeniť", cancel: "Zrušiť", primary: "Prioritný", prioritize: "Nastaviť ako prioritný", backup: "Záložný zdroj",
    open: "Otvorené", closed: "Zatvorené", unavailable: "Nedostupné", referenceRoom: "Riadiaca izba",
    upgradeEdit: "Na výmenu zariadenia aktualizuj server Kúrenia na verziu 4.3.9.",
    none: "Bez priradenia", restart: "Použiť zmenu teplomerov",
    pending: "Nové mapovanie teplomerov vyžaduje reštart služieb Kúrenia.",
    restarting: "Služby Kúrenia sa reštartujú. Zoznam môže byť chvíľu nedostupný.",
    reference: "Teplomer je uložený. Zdroj teploty pre riadenie čerpadla sa nastavuje samostatne v profile domu.",
    radiatorHint: "Priradenie hlavice samo nezapne nočný útlm.",
    unsupported: "Pre priraďovanie zariadení aktualizuj server Kúrenia na verziu 4.3.7 alebo novšiu.",
  },
  en: {
    valveVent: "Radiator during ventilation", automatic: "Lower the target to 5 °C when open",
    delay: "After opening (s)", resumeDelay: "After closing (s)", apply: "Save ventilation",
    savedVent: "Ventilation settings saved.", seconds: "0 to 600 seconds. Ignoring restores the target immediately.",
    enabledVent: "Enabled", disabledVent: "Disabled", waiting: "Waiting for delay",
    lowering: "Checking setback", low: "Target 5 °C", restoring: "Restoring target",
    manual: "No adjustment", retry: "Valve has not confirmed the change. Retrying.",
    criteria: "In winter with automatic control and the valve in heat mode. Restores the applicable day or night target.",

    ventilation: "Ventilation", ignore: "Ignore until closed", resume: "Resume monitoring",
    ignored: "Ignored", noOpen: "No openings reported.",
    ventHelp: "If the window is already closed, ignore its reading until the sensor reports closed. Heating and alerts will then resume using it.",
    ventSaved: "Monitoring has been updated in Heating.",
    title: "Devices by room", load: "Load devices", refresh: "Refresh list",
    temperature: "Thermometer", radiator: "Radiator valve or thermostat", window: "Window or door",
    search: "Search by name or area", device: "Device",
    choose: "Choose a device", save: "Assign", saved: "Assignment saved.", empty: "No matching devices.",
    loading: "Loading…", failed: "Could not load or save devices.",
    add: "Add", change: "Change", cancel: "Cancel", primary: "Preferred", prioritize: "Set as preferred", backup: "Backup source",
    open: "Open", closed: "Closed", unavailable: "Unavailable", referenceRoom: "Reference room",
    upgradeEdit: "Update the Heating server to version 4.3.9 to replace a device.",
    none: "Unassigned", restart: "Apply thermometer changes",
    pending: "The updated thermometer mapping requires restarting the Heating services.",
    restarting: "Heating services are restarting. The device list may be unavailable briefly.",
    reference: "Thermometer saved. The heat pump’s control temperature source is set separately in the home profile.",
    radiatorHint: "Assigning a valve does not enable the night schedule.",
    unsupported: "Update the Heating server to version 4.3.7 or later to assign devices.",
  },
};
const kinds = ["temperature", "radiator", "window"];
const esc = value => String(value ?? "").replace(/[&<>"']/g, c =>
  ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"})[c]);

class HeatingSensorSetup extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode: "open"});
  }

  configure({language, request, onSave, showVentilation = false}) {
    this.showVentilation = showVentilation;
    this.labels = strings[language?.startsWith("sk") ? "sk" : "en"];
    this.request = request;
    this.onSave = onSave;
    this.render();
    this.observer = new IntersectionObserver(records => {
      if (records.some(row => row.isIntersecting)) {
        this.observer.disconnect();
        this.operate();
      }
    });
    this.observer.observe(this);
  }

  connectedCallback() {
    this.syncOnFocus = () => this.syncAssignments();
    window.addEventListener("focus", this.syncOnFocus);
    this.syncTimer = setInterval(this.syncOnFocus, 12000);
  }

  disconnectedCallback() {
    window.removeEventListener("focus", this.syncOnFocus);
    clearInterval(this.syncTimer);
    this.observer?.disconnect();
  }

  async syncAssignments() {
    if (!this.data || this.edit || this.shadowRoot.querySelector("details[open]") || this.busy || this.syncing || document.hidden || !this.getClientRects().length ||
        this.shadowRoot.activeElement?.matches("input, select, button")) return;
    this.syncing = true;
    const previous = this.data;
    try {
      const current = await this.request({view: "assignments"});
      if (!Array.isArray(current.rooms) || this.data !== previous || this.edit || this.shadowRoot.querySelector("details[open]") || this.busy ||
          this.shadowRoot.activeElement?.matches("input, select, button")) return;
      if (JSON.stringify(previous.rooms) === JSON.stringify(current.rooms) &&
          previous.restart_required === current.restart_required && previous.can_prioritize === current.can_prioritize &&
          JSON.stringify(previous.ventilation) === JSON.stringify(current.ventilation) &&
          JSON.stringify(previous.window_states) === JSON.stringify(current.window_states)) return;
      this.data = {...previous, ...current};
      this.render();
    } catch {
      // The next check can recover without discarding the user's device list.
    } finally {
      this.syncing = false;
    }
  }

  async operate(body) {
    if (this.busy) return;
    this.busy = true;
    const l = this.labels;
    const vent = body?.action === "ignore_window";
    const settings = body?.action === "vent_settings";
    const quick = vent || settings || body?.prioritize;
    this.message = l.loading;
    this.render();
    try {
      if (body) {
        const result = await this.request(body);
        if (!result.ok) throw new Error(result.error || result.dovod || l.failed);
        if (body.restart && !result.already_applied) {
          this.message = l.restarting;
          this.data = null;
          return;
        }
        this.message = settings ? l.savedVent : vent ? l.ventSaved : result.reference ? l.reference : l.saved;
      } else {
        this.message = "";
      }
      const result = await this.request(quick ? {view: "assignments"} : undefined);
      if (!Array.isArray(result.rooms) || (!quick && !Array.isArray(result.devices))) {
        throw new Error(result.error === "not found" ? l.unsupported : result.error || l.failed);
      }
      this.data = quick ? {...this.data, ...result} : result;
      if (body && !body.restart) {
        this.edit = null;
        this.onSave?.();
      }
    } catch (error) {
      this.message = error.message === "not found" || error.message === "HTTP 404" ? l.unsupported : error.message || l.failed;
    } finally {
      this.busy = false;
      this.render();
    }
  }

  label(item) {
    return [item.name, item.area].filter(Boolean).join(" · ") + " (" + item.id + ")";
  }

  populate() {
    const root = this.shadowRoot;
    const search = root.querySelector("#search").value.trim().toLocaleLowerCase();
    const select = root.querySelector("#entity"), previous = select.value;
    const items = this.data.devices.filter(item => item.kind === this.edit.kind &&
      this.label(item).toLocaleLowerCase().includes(search));
    select.innerHTML = `<option value="">${esc(items.length ? this.labels.choose : this.labels.empty)}</option>` +
      items.map(item => `<option value="${esc(item.id)}">${esc(this.label(item))}</option>`).join("");
    select.value = items.some(item => item.id === previous) ? previous : "";
  }

  ventilation() {
    const rows = this.data?.ventilation, l = this.labels;
    if (!this.showVentilation || !Array.isArray(rows)) return "";
    return `<article class="room ventilation"><h4>${esc(l.ventilation)}</h4>
      <p class="muted">${esc(rows.length ? l.ventHelp : l.noOpen)}</p>
      <ul>${rows.map(r => {
        const action = r.ignored ? l.resume : l.ignore;
        const reading = r.state === "on" ? l.open + " · " + Number(r.open_min) + " min" : l.unavailable;
        return `<li><div><b>${esc(r.label)}</b><small>${esc(reading)}${r.ignored ? " · " + esc(l.ignored) : ""}</small></div>
          <button data-vent="${esc(r.entity_id)}" data-since="${Number(r.since)}" data-ignore="${!r.ignored}"
            aria-label="${esc(action + " – " + r.label)}" ${this.busy || this.edit ? "disabled" : ""}>${esc(action)}</button></li>`;
      }).join("")}</ul></article>`;
  }

  valveVent(room) {
    const v = room.airing, l = this.labels;
    if (!v) return "";
    const status = v.error ? l.retry : l[v.phase] || (v.enabled ? l.enabledVent : l.disabledVent);
    return `<details class="airing" data-air-room="${esc(room.key)}" data-entity="${esc(room.radiator)}">
      <summary>${esc(l.valveVent)} · ${esc(status)}${v.enabled ? " · " + Number(v.delay) + " s / " + Number(v.resume) + " s" : ""}</summary>
      <fieldset ${this.busy || this.edit ? "disabled" : ""}>
        <label class="enable"><input type="checkbox" name="enabled" ${v.enabled ? "checked" : ""}>${esc(l.automatic)}</label>
        <small>${esc(l.criteria)}</small>
        <div class="times">${["delay","resume"].map(k => `<label>${esc(k === "delay" ? l.delay : l.resumeDelay)}
          <input type="number" name="${k}" min="0" max="600" step="1" required value="${Number(v[k])}"></label>`).join("")}</div>
        <small>${esc(l.seconds)}</small>
        <button type="button" class="primary" data-save-vent>${esc(l.apply)}</button>
      </fieldset></details>`;
  }

  roomCard(room, catalog) {
    const l = this.labels;
    const radiator = room.radiator && (room.radiator_configured || catalog.has(room.radiator) || !this.data.can_replace)
      ? [room.radiator] : [];
    const devices = {temperature: room.temperature, radiator, window: room.windows};
    return `<article class="room"><header><h4>${esc(room.name)}</h4>
        ${room.reference ? `<span>${esc(l.referenceRoom)}</span>` : ""}</header>
      ${kinds.map(kind => {
        const ids = devices[kind];
        const edit = this.edit?.room === room.key && this.edit.kind === kind ? this.edit : null;
        return `<div class="group"><div class="group-head"><strong>${esc(l[kind])}</strong>
          ${kind !== "radiator" || !ids.length ? `<button data-room="${esc(room.key)}" data-kind="${kind}" ${this.busy ? "disabled" : ""}>${esc(l.add)}</button>` : ""}
          </div>
          ${ids.length ? `<ul>${ids.map((id, i) => {
            const item = catalog.get(id);
            const state = this.data.window_states?.[id];
            const ignored = kind === "window" && this.data.ventilation?.some(r => r.entity_id === id && r.ignored);
            const detail = kind === "temperature" ? (i === 0 ? l.primary : l.backup)
              : kind === "window" && state ? (state === "on" ? l.open : state === "off" ? l.closed : l.unavailable) : "";
            return `<li><div><b>${esc(item?.name || id)}</b><small>${esc([item?.area, detail, ignored && l.ignored].filter(Boolean).join(" · ") || (item ? id : ""))}</small></div>
              <div class="row-actions">
              ${kind === "temperature" && i > 0 && this.data.can_prioritize ? `<button data-priority-room="${esc(room.key)}" data-priority-entity="${esc(id)}"
                aria-label="${esc(l.prioritize + " " + (item?.name || id))}" ${this.busy ? "disabled" : ""}>${esc(l.prioritize)}</button>` : ""}
              <button data-room="${esc(room.key)}" data-kind="${kind}" data-previous="${esc(id)}"
                aria-label="${esc(l.change + " " + (item?.name || id))}" ${this.busy || !this.data.can_replace ? "disabled" : ""}>${esc(l.change)}</button></div></li>`;
          }).join("")}</ul>` : `<p class="muted">${esc(l.none)}</p>`}
          ${edit ? this.editor(edit, catalog) : ""}</div>`;
      }).join("")}
      ${(radiator.length && room.windows.length) || room.airing?.enabled ? this.valveVent(room) : ""}</article>`;
  }

  editor(edit, catalog) {
    const l = this.labels;
    return `<form><fieldset ${this.busy ? "disabled" : ""}>
      ${edit.previous ? `<p>${esc(l.change)} <strong>${esc(catalog.get(edit.previous)?.name || edit.previous)}</strong></p>` : ""}
      <div class="fields">
        <label>${esc(l.search)}<input type="search" id="search" autocomplete="off"></label>
        <label>${esc(l.device)}<select required id="entity"></select></label>
      </div>
      <div class="actions"><button type="submit" class="primary">${esc(l.save)}</button>
        <button id="cancel" type="button">${esc(l.cancel)}</button></div>
      ${edit.kind === "radiator" ? `<small>${esc(l.radiatorHint)}</small>` : ""}
      </fieldset></form>`;
  }

  render() {
    const l = this.labels, root = this.shadowRoot;
    const catalog = new Map((this.data?.devices || []).map(item => [item.id, item]));
    root.innerHTML = `<style>
      :host{display:block;color:inherit;margin:0 0 12px}
      .bar,.group-head,.room header,.actions{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}
      .bar{margin-bottom:10px}.bar h3,.room h4,p{margin:0}.bar h3,.room h4{font-size:1.04rem}
      .rooms{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,22rem),1fr));align-items:start;gap:12px}
      .room{border:1px solid var(--divider-color,var(--line,#71869a44));border-radius:16px;min-width:0;overflow:hidden;background:var(--card-background-color,var(--panel,transparent))}
      .room header{padding:12px 14px;background:var(--secondary-background-color,var(--raise,#71869a20))}
      .room header span,.muted,small{color:var(--secondary-text-color,var(--ink-2,inherit));font-size:.83rem}
      .group{padding:10px 14px;border-top:1px solid var(--divider-color,var(--line,#71869a44))}
      .group-head strong{font-size:.88rem}.muted{margin:5px 0}
      ul{list-style:none;padding:0;margin:5px 0 0} li{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:6px 0}
      li+li{border-top:1px solid var(--divider-color,var(--line,#71869a44))}
      .row-actions{display:flex;flex-wrap:wrap;justify-content:flex-end;gap:4px}
      li div{min-width:0;overflow-wrap:anywhere} li b{font-weight:550}
      small{display:block;margin-top:3px} small:empty{display:none}
      .fields{display:grid;grid-template-columns:1fr;gap:8px}
      label{display:grid;min-width:0;gap:4px} input,select,button{box-sizing:border-box;font:inherit;color:inherit;padding:8px;
        background:var(--card-background-color,var(--panel,#fff));border:1px solid var(--divider-color,var(--line-2,#71869a66));border-radius:8px}
      select,input{width:100%} button{cursor:pointer} button:disabled{opacity:.55}
      :focus-visible{outline:2px solid var(--primary-color,var(--copper,#08749c));outline-offset:2px}
      .primary{background:var(--primary-color,var(--copper,#08749c));color:var(--text-primary-color,var(--on-copper,#fff));border:none}
      .actions{justify-content:flex-start;margin:8px 0} form{padding:10px 0 0} fieldset{margin:0;padding:0;border:0;min-width:0}
      .notice{margin:8px 0}
      .airing{margin-top:10px;padding:10px;border:1px solid var(--divider-color,var(--line,#71869a44));border-radius:12px}
      .airing summary{cursor:pointer;font-weight:600;line-height:1.55}.airing fieldset{margin-top:12px}
      .airing .enable{display:flex;align-items:center;gap:8px}.enable input{width:auto}
      .times{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin:12px 0}
      .airing button{margin-top:12px;width:100%;min-height:44px}
      .ventilation{margin:10px 0}.ventilation li{flex-wrap:wrap}.ventilation button{min-height:44px;white-space:normal}
      .ventilation li div{overflow-wrap:anywhere}
      </style><div class="bar"><h3>${esc(l.title)}</h3>
      <button id="load" ${this.busy ? "disabled" : ""}>${esc(this.data ? l.refresh : l.load)}</button></div>
      <p class="notice" role="status">${esc(this.message)}</p>
      ${this.data && !this.data.can_replace ? `<p class="notice">${esc(l.upgradeEdit)}</p>` : ""}
      ${this.data?.restart_required ? `<p>${esc(l.pending)}</p><div class="actions"><button id="restart" ${this.busy ? "disabled" : ""}>${esc(l.restart)}</button></div>` : ""}
      ${this.ventilation()}
      <div class="rooms">${(this.data?.rooms || []).map(room => this.roomCard(room, catalog)).join("")}</div>`;
    root.querySelector("#load").onclick = () => this.operate();
    root.querySelectorAll("[data-save-vent]").forEach(button => button.onclick = () => {
      const row = button.closest("details"), input = k => row.querySelector('[name="' + k + '"]');
      if (!input("delay").reportValidity() || !input("resume").reportValidity()) return;
      this.operate({action:"vent_settings", room:row.dataset.airRoom, entity:row.dataset.entity,
        enabled:input("enabled").checked, delay:input("delay").valueAsNumber, resume:input("resume").valueAsNumber});
    });
    root.querySelectorAll("[data-vent]").forEach(button => button.onclick = () => {
      this.operate({action: "ignore_window", entity_id: button.dataset.vent,
        since: Number(button.dataset.since), ignore: button.dataset.ignore === "true"});
    });
    root.querySelectorAll("[data-priority-entity]").forEach(button => button.onclick = () => {
      this.operate({room: button.dataset.priorityRoom, kind: "temperature",
        entity: button.dataset.priorityEntity, prioritize: true});
    });
    root.querySelectorAll("[data-kind]").forEach(button => button.onclick = () => {
      this.edit = {...button.dataset};
      this.message = "";
      this.render();
      root.querySelector("#search").focus();
    });
    const restart = root.querySelector("#restart");
    if (restart) restart.onclick = () => this.operate({restart: true});
    if (!root.querySelector("form")) return;
    root.querySelector("#cancel").onclick = () => {
      this.edit = null;
      this.render();
    };
    root.querySelector("#search").oninput = () => this.populate();
    root.querySelector("form").onsubmit = e => {
      e.preventDefault();
      const entity = root.querySelector("#entity").value;
      if (entity) this.operate({...this.edit, entity});
    };
    this.populate();
  }
}

if (!customElements.get("heating-sensor-setup")) customElements.define("heating-sensor-setup", HeatingSensorSetup);
