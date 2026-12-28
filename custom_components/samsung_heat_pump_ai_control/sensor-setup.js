const strings = {
  sk: {
    title: "Priradiť zariadenie z Home Assistanta", load: "Načítať zariadenia", refresh: "Obnoviť zoznam",
    temperature: "Teplomer", radiator: "Hlavica alebo termostat", window: "Okno alebo dvere",
    room: "Izba", type: "Typ zariadenia", search: "Hľadať podľa názvu alebo oblasti", device: "Zariadenie",
    choose: "Vyber zariadenie", save: "Priradiť", saved: "Priradenie uložené.", empty: "Žiadne zodpovedajúce zariadenia.",
    loading: "Načítavam…", failed: "Zariadenia sa nepodarilo načítať alebo uložiť.",
    current: "Priradené zariadenia", none: "Bez priradenia", restart: "Použiť zmenu teplomerov",
    pending: "Nové mapovanie teplomerov vyžaduje reštart služieb Kúrenia.",
    restarting: "Služby Kúrenia sa reštartujú. Zoznam môže byť chvíľu nedostupný.",
    reference: "Teplomer je uložený. Zdroj teploty pre riadenie čerpadla sa nastavuje samostatne v profile domu.",
    radiatorHint: "Priradenie hlavice samo nezapne nočný útlm.",
    unsupported: "Pre priraďovanie zariadení aktualizuj server Kúrenia na verziu 4.3.7 alebo novšiu.",
  },
  en: {
    title: "Assign a Home Assistant device", load: "Load devices", refresh: "Refresh list",
    temperature: "Thermometer", radiator: "Radiator valve or thermostat", window: "Window or door",
    room: "Room", type: "Device type", search: "Search by name or area", device: "Device",
    choose: "Choose a device", save: "Assign", saved: "Assignment saved.", empty: "No matching devices.",
    loading: "Loading…", failed: "Could not load or save devices.",
    current: "Assigned devices", none: "Unassigned", restart: "Apply thermometer changes",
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
    this.kind = "temperature";
  }

  configure({language, request, onSave}) {
    this.labels = strings[language?.startsWith("sk") ? "sk" : "en"];
    this.request = request;
    this.onSave = onSave;
    this.render();
  }

  connectedCallback() {
    this.syncOnFocus = () => this.syncAssignments();
    window.addEventListener("focus", this.syncOnFocus);
    this.syncTimer = setInterval(this.syncOnFocus, 12000);
  }

  disconnectedCallback() {
    window.removeEventListener("focus", this.syncOnFocus);
    clearInterval(this.syncTimer);
  }

  async syncAssignments() {
    if (!this.data || this.busy || this.syncing || document.hidden || !this.getClientRects().length ||
        this.shadowRoot.activeElement?.matches("input, select, button")) return;
    this.syncing = true;
    const previous = this.data;
    try {
      const current = await this.request({view: "assignments"});
      if (!Array.isArray(current.rooms) || this.data !== previous || this.busy ||
          this.shadowRoot.activeElement?.matches("input, select, button")) return;
      if (JSON.stringify(previous.rooms) === JSON.stringify(current.rooms) &&
          previous.restart_required === current.restart_required) return;
      this.data = {...previous, ...current};
      if (!current.rooms.some(room => room.key === this.room)) this.room = current.rooms[0]?.key;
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
        this.message = result.reference ? l.reference : l.saved;
      } else {
        this.message = "";
      }
      const result = await this.request();
      if (!Array.isArray(result.rooms) || !Array.isArray(result.devices)) {
        throw new Error(result.error === "not found" ? l.unsupported : result.error || l.failed);
      }
      this.data = result;
      if (!result.rooms.some(room => room.key === this.room)) this.room = result.rooms[0]?.key;
      if (body && !body.restart) this.onSave?.();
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
    const items = this.data.devices.filter(item => item.kind === this.kind &&
      this.label(item).toLocaleLowerCase().includes(search));
    select.innerHTML = `<option value="">${esc(items.length ? this.labels.choose : this.labels.empty)}</option>` +
      items.map(item => `<option value="${esc(item.id)}">${esc(this.label(item))}</option>`).join("");
    select.value = items.some(item => item.id === previous) ? previous : "";
  }

  render() {
    const l = this.labels, root = this.shadowRoot;
    const room = this.data?.rooms.find(item => item.key === this.room);
    const lookup = new Map((this.data?.devices || []).map(item => [item.id, item.name]));
    const assigned = room ? [room.temperature, room.radiator ? [room.radiator] : [], room.windows] : [];
    const detailsOpen = root.querySelector("details")?.open;
    root.innerHTML = `<style>
      :host{display:block;color:inherit;margin:0 0 12px}
      section{padding:14px;border:1px solid var(--divider-color,var(--line,#71869a44));border-radius:14px}
      h3,p{margin:0 0 9px} h3{font-size:1.04rem}
      .fields{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(13rem,100%),1fr));gap:10px}
      label{display:grid;min-width:0;gap:4px} input,select,button{box-sizing:border-box;font:inherit;color:inherit;padding:8px;
        background:var(--card-background-color,var(--panel,#fff));border:1px solid var(--divider-color,var(--line-2,#71869a66));border-radius:8px}
      select,input{width:100%} button{cursor:pointer} button:disabled{opacity:.55}
      :focus-visible{outline:2px solid var(--primary-color,var(--copper,#08749c));outline-offset:2px}
      .actions{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}
      .primary{background:var(--primary-color,var(--copper,#08749c));color:var(--text-primary-color,var(--on-copper,#fff));border:none}
      fieldset{margin:0;padding:0;border:0;min-width:0}
      dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(13rem,100%),1fr));gap:6px;margin:8px 0}
      dt{font-weight:600} dd{margin:2px 0 0;overflow-wrap:anywhere}
      small{display:block;color:var(--secondary-text-color,var(--ink-2,inherit));margin-top:8px}
      p:last-child{margin-bottom:0}
      </style><section><h3>${esc(l.title)}</h3>
      <button id="load" ${this.busy ? "disabled" : ""}>${esc(this.data ? l.refresh : l.load)}</button>
      ${room ? `<form><fieldset ${this.busy ? "disabled" : ""}><div class="fields">
        <label>${esc(l.room)}<select id="room">${this.data.rooms.map(item =>
          `<option value="${esc(item.key)}"${item.key === this.room ? " selected" : ""}>${esc(item.name)}</option>`).join("")}</select></label>
        <label>${esc(l.type)}<select id="kind">${kinds.map(kind =>
          `<option value="${kind}"${kind === this.kind ? " selected" : ""}>${esc(l[kind])}</option>`).join("")}</select></label>
        <label>${esc(l.search)}<input type="search" id="search" autocomplete="off"></label>
        <label>${esc(l.device)}<select required id="entity"></select></label>
      </div><div class="actions"><button type="submit" class="primary">${esc(l.save)}</button></div></fieldset></form>
      <details ${detailsOpen ? "open" : ""}><summary>${esc(l.current)}</summary><dl>${kinds.map((kind, i) =>
        `<div><dt>${esc(l[kind])}</dt><dd>${esc(assigned[i].map(id => lookup.get(id) || id).join(", ") || l.none)}</dd></div>`).join("")}</dl></details>
      ${this.kind === "radiator" ? `<small>${esc(l.radiatorHint)}</small>` : ""}
      ${this.data.restart_required ? `<small>${esc(l.pending)}</small><div class="actions"><button id="restart" ${this.busy ? "disabled" : ""}>${esc(l.restart)}</button></div>` : ""}
      ` : ""}
      <p role="status">${esc(this.message)}</p></section>`;
    root.querySelector("#load").onclick = () => this.operate();
    if (!room) return;
    root.querySelector("#room").onchange = e => {
      this.room = e.target.value;
      this.message = "";
      this.render();
      root.querySelector("#room").focus();
    };
    root.querySelector("#kind").onchange = e => {
      this.kind = e.target.value;
      this.message = "";
      this.render();
      root.querySelector("#kind").focus();
    };
    root.querySelector("#search").oninput = () => this.populate();
    root.querySelector("form").onsubmit = e => {
      e.preventDefault();
      const entity = root.querySelector("#entity").value;
      if (entity) this.operate({room: this.room, kind: this.kind, entity});
    };
    const restart = root.querySelector("#restart");
    if (restart) restart.onclick = () => this.operate({restart: true});
    this.populate();
  }
}

if (!customElements.get("heating-sensor-setup")) customElements.define("heating-sensor-setup", HeatingSensorSetup);
