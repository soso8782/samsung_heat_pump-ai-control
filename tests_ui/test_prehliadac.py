#!/usr/bin/env python3
"""Smoke test webu v skutočnom prehliadači (Playwright, Chromium). Beží v CI (job „prehliadac“); lokálne sa preskočí,
ak Playwright alebo prehliadač nie je nainštalovaný.

Podnet: po zlúčení sa v stats_ui.js zduplikovali `const` deklarácie; syntaktická kontrola to nezachytila, no prehliadač
skript odmietol a záložka Štatistiky sa nenačítala. Test spustí skutočný app.py (+ monitor/web.py) nad dočasnou
inštaláciou (tests_ui/instalacia.py: DRY_RUN, mŕtve ESP/HA, syntetické DB), prihlási sa a prejde všetky záložky.

Pre každú záložku sa overí: žiadne `pageerror`, žiadne chyby v konzole mimo zoznamu ALLOWED_* nižšie, žiadne zlyhané
požiadavky ani HTTP >= 400 mimo zoznamu, panel je viditeľný, v texte nie je „undefined“ / „NaN“ / „[object Object]“
a nezobrazuje sa surový prekladový kľúč (text zhodný s kľúčom z locales/sk.json) ani varovanie „i18n: missing key“.

Spustenie: pip install playwright && python -m playwright install chromium && python tests_ui/test_prehliadac.py"""
import json, os, re, sys, unittest
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
try:
    from playwright.sync_api import sync_playwright, Error as PWError
    PW_OK = True
except ImportError:   # lokálne bez Playwrightu: čisté preskočenie (trieda nižšie má skipUnless)
    PW_OK, sync_playwright, PWError = False, None, Exception
from instalacia import Instalacia, COOKIE, REPO

IN_CI = bool(os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS"))
LOCAL_HOSTS = {"127.0.0.1", "localhost"}

# --- ZOZNAM POVOLENÝCH VÝNIMIEK (zámerne úzky; všetko ostatné test zlyhá) ---------------------------------------
# Externé hosty (Google Fonts) sa v teste neťahajú: odpoveď sa podvrhne (route.fulfill), takže nevznikne žiadna chyba.
# Povolené HTTP chyby: (metóda, regex cesty, množina stavov). Pri mŕtvom ESP/HA app.py odpovedá 200 s prázdnymi/„neznámymi“
# údajmi (overené lokálne), preto je tu iba Web Push, ktorý vráti 503, keď nie je nainštalovaný pywebpush.
ALLOWED_HTTP = [
    ("GET", re.compile(r"^/api/push/(key|status)$"), {503}),
]
# Povolené chybové hlásenia konzoly (regex na celý text). Hlásenie „Failed to load resource“ sa tu NErieši: kontroluje sa
# cez ALLOWED_HTTP podľa URL a stavu, nie podľa textu.
ALLOWED_CONSOLE = []
# Ďalšie povolené chyby stránky (pageerror): žiadne.
ALLOWED_PAGEERROR = []

BAD_TEXT = re.compile(r"\bundefined\b|\bNaN\b|\[object Object\]")
with open(os.path.join(REPO, "locales", "sk.json"), encoding="utf-8") as _f:
    I18N_KEYS = {k for k in json.load(_f) if not k.startswith("_")}
KEY_LIKE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z0-9_]+)+$")

ADMIN_TABS = ["prehlad", "spotreba", "izby", "tuv", "den", "statistiky", "diagnostika", "cidla", "analyzy", "nastavenia"]
USER_TABS = ["prehlad", "spotreba", "izby", "tuv"]
STATS_VIEWS = ["den", "porovnanie", "obdobie", "sezona", "poruchy", "zdravie"]

# JS: viditeľné textové uzly a atribúty (placeholder/title/aria-label) zhodné s prekladovým kľúčom; text s „undefined“/„NaN“
JS_SCAN = """(rootSel) => {
  const root = document.querySelector(rootSel); if (!root) return {text: "", nodes: []};
  const vis = el => !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length) && getComputedStyle(el).visibility !== "hidden";
  const nodes = [];
  const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  for (let n = w.nextNode(); n; n = w.nextNode()) {
    const el = n.parentElement; if (!el || ["SCRIPT", "STYLE", "TEMPLATE"].includes(el.tagName) || !vis(el)) continue;
    const s = n.nodeValue.trim(); if (s) nodes.push(s);
  }
  for (const el of root.querySelectorAll("[placeholder],[title],[aria-label]")) {
    if (!vis(el)) continue;
    for (const a of ["placeholder", "title", "aria-label"]) { const s = (el.getAttribute(a) || "").trim(); if (s) nodes.push(s); }
  }
  return {text: root.innerText, nodes};
}"""


class Zber:
    """Zbiera chyby stránky počas jednej relácie a vyhodnocuje ich proti zoznamom výnimiek."""

    def __init__(self, page):
        self.problems = []
        self.where = "štart"
        page.on("pageerror", lambda e: self._pageerror(e))
        page.on("console", self._console)
        page.on("requestfailed", self._reqfailed)
        page.on("response", self._response)

    def add(self, kind, text):
        self.problems.append("[%s] %s: %s" % (self.where, kind, text))

    def _pageerror(self, e):
        txt = "%s: %s" % (getattr(e, "name", "Error"), getattr(e, "message", e))
        if not any(re.search(p, txt) for p in ALLOWED_PAGEERROR):
            self.add("pageerror", txt)

    def _console(self, m):
        txt = m.text
        if m.type == "error":
            if txt.startswith("Failed to load resource"):
                return   # rieši _response podľa URL a stavu
            if not any(re.search(p, txt) for p in ALLOWED_CONSOLE):
                self.add("console.error", "%s (%s)" % (txt, (m.location or {}).get("url")))
        elif m.type == "warning" and txt.startswith("i18n: missing key"):
            self.add("chýbajúci preklad", txt)

    def _reqfailed(self, r):
        u = urlparse(r.url)
        if u.hostname in LOCAL_HOSTS:
            self.add("requestfailed", "%s %s (%s)" % (r.method, u.path, r.failure))

    def _response(self, r):
        if r.status < 400:
            return
        u = urlparse(r.url)
        # The offline fixture has no HA token. Verify its error message in run_admin.
        if (self.where == "záložka cidla" and r.request.method == "GET"
                and u.path == "/api/sensor_setup" and not u.query and r.status == 503):
            return
        if any(r.request.method == m and rx.match(u.path) and r.status in st for m, rx, st in ALLOWED_HTTP):
            return
        self.add("HTTP %d" % r.status, "%s %s" % (r.request.method, u.path + ("?" + u.query if u.query else "")))


def settle(page, ms=700):
    try:
        page.wait_for_load_state("networkidle", timeout=8000)
    except PWError:
        pass
    page.wait_for_timeout(ms)


def check_text(zber, page, selector, label):
    """Panel je viditeľný a bez „undefined“/„NaN“ a surových prekladových kľúčov."""
    el = page.locator(selector)
    if not el.is_visible():
        zber.add("neviditeľné", "%s (%s)" % (label, selector))
        return ""
    r = page.evaluate(JS_SCAN, selector)
    for m in BAD_TEXT.finditer(r["text"]):
        a = max(0, m.start() - 40)
        zber.add("zlý text", "%s: ...%s..." % (label, r["text"][a:m.end() + 40].replace("\n", " | ")))
    for s in r["nodes"]:
        if KEY_LIKE.match(s) and (s in I18N_KEYS or s.split(".")[0] in {k.split(".")[0] for k in I18N_KEYS}):
            zber.add("surový prekladový kľúč", "%s: %r" % (label, s))
    return r["text"]


def open_app(browser, inst, cookie, locale):
    ctx = browser.new_context(locale=locale, viewport={"width": 1280, "height": 900})
    ctx.add_cookies([{"name": COOKIE, "value": cookie, "url": inst.url}])
    # externé zdroje (Google Fonts) sa nesťahujú: podvrhnutá prázdna odpoveď
    ctx.route(re.compile(r"^https?://(?!(127\.0\.0\.1|localhost)[:/])"), lambda route: route.fulfill(status=200, body="", content_type="text/css"))
    page = ctx.new_page()
    zber = Zber(page)
    page.goto(inst.url + "/#prehlad", wait_until="domcontentloaded")
    page.wait_for_selector("#tab-prehlad:not([hidden])", timeout=20000)
    settle(page, 1200)
    return ctx, page, zber


def visit_tab(zber, page, tab):
    zber.where = "záložka " + tab
    if not page.is_visible("#tabl-" + tab):
        cls = page.get_attribute("#tabl-" + tab, "class") or ""
        raise AssertionError("záložka %s nie je viditeľná (class=%r) – vypnutá funkcia v testovacej inštalácii?" % (tab, cls))
    page.click("#tabl-" + tab, timeout=10000)
    page.wait_for_selector("#tab-%s:not([hidden])" % tab, timeout=10000)
    settle(page)
    check_text(zber, page, "#tab-" + tab, tab)
    if page.get_attribute("#tabl-" + tab, "aria-selected") != "true":
        zber.add("záložka", "%s nie je aria-selected" % tab)


def visit_stats(zber, page):
    zber.where = "záložka statistiky"
    page.click("#tabl-statistiky")
    page.wait_for_selector("#st-views", timeout=15000)   # stats_ui.js sa načítalo a vykreslilo ovládanie
    settle(page, 1000)
    if page.locator("#st-boot").count():
        zber.add("štatistiky", "ostalo „Načítavam štatistiky“ (stats_ui.js sa nenačítalo)")
    if not page.evaluate("!!window.StatsUI"):
        zber.add("štatistiky", "window.StatsUI neexistuje")
    for v in STATS_VIEWS:
        zber.where = "štatistiky/" + v
        page.click('#st-views button[data-v="%s"]' % v)
        page.wait_for_selector("#st-v-%s:not([hidden])" % v, timeout=10000)
        settle(page, 900)
        txt = check_text(zber, page, "#st-v-" + v, "statistiky/" + v)
        if not txt.strip():
            zber.add("prázdny pohľad", "statistiky/" + v)


def visit_extras(zber, page):
    """Podzáložky a rozbaľovacie časti, ktoré sa neotvárajú cez hlavné záložky."""
    zber.where = "izby/ako kúri podľa vonku"
    page.click("#tabl-izby")
    page.wait_for_selector("#tab-izby:not([hidden])")
    page.click("#vkbtn")
    page.wait_for_selector("#vkbox:not([hidden])", timeout=10000)
    settle(page)
    check_text(zber, page, "#vkbox", "izby/vkbox")
    if page.locator("#tab-cidla").count() and page.locator("#tabl-cidla").is_visible():
        for sub in ("okna", "teploty"):
            zber.where = "čidlá/" + sub
            page.click("#tabl-cidla")
            page.click('#subseg button[data-sub="%s"]' % sub)
            settle(page, 500)
            check_text(zber, page, "#tab-cidla", "cidla/" + sub)


@unittest.skipUnless(PW_OK, "playwright nie je nainštalovaný (test beží v CI, job „prehliadac“)")
class Prehliadac(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        try:
            cls.browser = cls.pw.chromium.launch()
        except PWError as e:
            cls.pw.stop()
            if IN_CI:
                raise
            raise unittest.SkipTest("Chromium nie je nainštalovaný: %s" % str(e).splitlines()[0])
        cls.inst = Instalacia().__enter__()

    @classmethod
    def tearDownClass(cls):
        if getattr(cls, "inst", None):
            cls.inst.__exit__(None, None, None)
        if getattr(cls, "browser", None):
            cls.browser.close()
        if getattr(cls, "pw", None):
            cls.pw.stop()

    def finish(self, zber, ctx):
        ctx.close()
        self.assertEqual(zber.problems, [], "\n" + "\n".join(zber.problems) + "\n--- log app.py ---\n" + self.inst.log(self.inst.port))

    def run_admin(self, locale):
        ctx, page, zber = open_app(self.browser, self.inst, self.inst.cookie_admin, locale)
        zber.where = "štart"
        if page.evaluate("document.body.classList.contains('role-user')"):
            zber.add("rola", "admin je zobrazený ako user")
        fault = page.locator("#stats .stat").last.locator(".v").text_content()
        self.assertEqual(fault, "–", "Chýbajúci chybový kód nemá vyzerať ako nula")
        page.wait_for_selector("#energyResult .stat", timeout=10000)
        self.assertEqual(page.locator("#energyDay option").count(), 7)
        page.locator("#energyPanel summary").click()
        page.wait_for_selector("#energyDetails table")
        page.locator("#energyDay").select_option("1")
        for tab in ADMIN_TABS:
            if tab == "statistiky":
                visit_stats(zber, page)
            else:
                visit_tab(zber, page, tab)
                if tab == "cidla":
                    with open(os.path.join(REPO, "locales", locale[:2] + ".json"), encoding="utf-8") as f:
                        expected = json.load(f)["srv.sensor_setup.unreachable"]
                    notice = page.locator('heating-sensor-setup [role="status"]')
                    notice.filter(has_text=expected).wait_for(timeout=5000)
        visit_tab(zber, page, "diagnostika")
        page.wait_for_selector('#diag-hz path[data-seria="povel"]', state="attached", timeout=10000)
        self.assertTrue(page.locator('#diag-hz svg').is_visible())
        self.assertEqual(page.locator('#diag-hz path[data-seria]').count(), 3)
        self.assertEqual(page.locator('#diag-prud path[data-seria="prud"]').count(), 1)
        self.assertTrue(page.locator("#loopSketch svg").is_visible())
        page.locator("#qualityTitle").click()
        page.wait_for_selector("#qualityInfo .i-ok")
        visit_tab(zber, page, "analyzy")
        self.assertTrue(page.locator('#tab-analyzy details.analysis-group').nth(0).evaluate('(el) => el.open'))
        self.assertFalse(page.locator('#tab-analyzy details.analysis-group').nth(1).evaluate('(el) => el.open'))
        page.locator('#tab-analyzy details.analysis-group').nth(1).locator(':scope > summary').click()
        page.wait_for_selector("#houseInfo .stat", state="visible")
        page.set_viewport_size({"width": 320, "height": 844})
        self.assertTrue(page.locator("#houseInfo").is_visible())
        self.assertLessEqual(page.evaluate("document.body.scrollWidth"), 320)
        page.set_viewport_size({"width": 1280, "height": 900})
        visit_tab(zber, page, "nastavenia")
        page.wait_for_selector("#instrumentForm select")
        labels = {"sk-SK": ["Kúrenie", "Integrácie", "Údržba"], "en-GB": ["Heating", "Integrations", "Maintenance"]}[locale]
        category_tabs = page.locator("#settingsNav [role=tab]")
        self.assertEqual([x.strip() for x in category_tabs.all_text_contents()], labels)
        self.assertEqual(page.locator("#settings-tab-heating").get_attribute("aria-selected"), "true")
        self.assertTrue(page.locator("#nightSettings").is_visible())
        self.assertFalse(page.locator("#hasettings").is_visible())
        page.locator("#settings-tab-integrations").click()
        self.assertTrue(page.locator("#hasettings").is_visible())
        self.assertTrue(page.locator("#cfsettings").is_visible())
        self.assertFalse(page.locator("#nightSettings").is_visible())
        page.locator("#settings-tab-maintenance").focus()
        page.keyboard.press("ArrowRight")
        self.assertEqual(page.locator("#settings-tab-heating").get_attribute("aria-selected"), "true")
        page.locator("#settings-tab-maintenance").click()
        self.assertTrue(page.locator("#updateCheck").is_visible())
        page.click("#updateCheck")
        page.wait_for_function("document.getElementById('updateState').textContent.length > 0 && !document.getElementById('updateCheck').disabled")
        self.assertTrue(page.locator("#updateGo").is_hidden())
        page.evaluate("location.hash = '#hasettings'")
        page.wait_for_function("document.getElementById('settings-tab-integrations').getAttribute('aria-selected') === 'true'")
        self.assertTrue(page.locator("#haform").is_visible())
        page.evaluate("location.hash = '#profsettings'")
        page.wait_for_function("document.getElementById('settings-tab-heating').getAttribute('aria-selected') === 'true'")
        self.assertTrue(page.locator("#profsettings").is_visible())
        page.locator("#settings-tab-integrations").click()
        for width in (390, 360, 320):
            page.set_viewport_size({"width": width, "height": 844})
            page.locator("#settings-tab-integrations").click()
            dims = page.evaluate("""() => {
                const help = document.querySelector('[data-i18n="nastavenia.haint_popis"]');
                const nav = document.getElementById('settingsNav');
                return [document.body.scrollWidth, document.documentElement.clientWidth, help.scrollWidth, help.clientWidth,
                    nav.scrollWidth, nav.clientWidth];
            }""")
            self.assertLessEqual(dims[0], dims[1], (locale, width, dims))
            self.assertLessEqual(dims[2], dims[3], (locale, width, dims))
            self.assertGreaterEqual(dims[4], dims[5], (locale, width, dims))
            self.assertTrue(page.locator("#cfsettings").is_visible(), (locale, width))
            page.locator("#settings-tab-heating").click()
            self.assertTrue(page.locator("#nightSettings").is_visible(), (locale, width))
        page.set_viewport_size({"width":1280, "height":900})
        visit_extras(zber, page)
        self.finish(zber, ctx)

    def test_ventilation_override(self):
        import sqlite3, time
        eid = "binary_sensor.test_ventilation"
        db = sqlite3.connect(self.inst.cfg["AGENT_DB"])
        now = int(time.time())
        db.execute("INSERT INTO contacts(entity_id,ha_name,enabled,state,since,last_seen,group_id) "
                   "VALUES(?,?,1,'on',?,?,(SELECT min(id) FROM contact_groups))", (eid, "Test window", now-60, now))
        db.commit()
        ctx, page, zber = open_app(self.browser, self.inst, self.inst.cookie_admin, "sk-SK")
        try:
            page.set_viewport_size({"width": 375, "height": 812})
            button = page.locator('#vent-live [data-vent="' + eid + '"]')
            button.click(timeout=6000)
            page.wait_for_selector('#vent-live [data-ignore="false"]', timeout=5000)
            visit_tab(zber, page, "cidla")
            page.locator('#vent-settings [data-ignore="false"]').click(timeout=5000)
            page.wait_for_selector('#vent-settings [data-ignore="true"]', timeout=5000)
            self.assertIsNone(db.execute("SELECT v FROM state WHERE k=?", ("ignore_open:"+eid,)).fetchone())
            self.assertEqual(zber.problems, [])
        finally:
            ctx.close()
            db.execute("DELETE FROM contacts WHERE entity_id=?", (eid,))
            db.execute("DELETE FROM contact_events WHERE entity_id=?", (eid,))
            db.execute("DELETE FROM state WHERE k=?", ("ignore_open:"+eid,))
            db.commit()
            db.close()

    def test_valve_controls(self):
        ctx, page, zber = open_app(self.browser, self.inst, self.inst.cookie_admin, "sk-SK")
        try:
            row = dict(room="Office", entity="climate.office", mode="heat", goal=20, target=24,
                       fields=[dict(kind="number", id="temperature", value=24, label="target",
                                    unit="°C", low=5, high=30, step=.5, options=[])])
            actions = []

            def valves(route):
                if route.request.method == "POST":
                    actions.append(route.request.post_data_json)
                    row["fields"][0]["value"] = actions[-1]["value"]
                    route.fulfill(json={"ok": True})
                else:
                    route.fulfill(json={"rooms": [], "night_scope": "combined", "schedule": {}, "devices": [row]})

            page.route("**/api/radiator_valves", valves)
            visit_tab(zber, page, "hlavice")
            page.on("dialog", lambda dialog: dialog.accept())
            live = page.locator('heating-valves details[data-open="live0"]')
            live.locator("summary").click()
            live.locator("input").fill("21.5")
            live.locator("button").click()
            page.locator("heating-valves [role=status]").filter(has_text="Uložené").wait_for(timeout=5000)
            page.locator('heating-valves select[name=scope]').select_option("house")
            page.locator('heating-valves form[data-scope] button').click()
            page.wait_for_function("document.querySelector('heating-valves').busy === false")
            self.assertEqual(actions.pop(), dict(action="scope", value="house"))
            self.assertEqual(actions, [dict(action="control", entity="climate.office",
                                            field="temperature", value=21.5)])
            self.assertEqual(zber.problems, [])
        finally:
            ctx.close()

    def test_sidebar_dashboard(self):
        page = self.browser.new_page(viewport={"width": 360, "height": 780})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        try:
            root = os.path.join(REPO, "custom_components", "samsung_heat_pump_ai_control")
            page.route("http://panel.test/", lambda route: route.fulfill(
                content_type="text/html", body='<meta name="viewport" content="width=device-width">'
                '<samsung-heating-panel></samsung-heating-panel>'))
            for name, file in [("panel", "panel.js"), ("valves", "valves.js"), ("vacation", "vacation-panel.js"),
                               ("sensor_setup", "sensor-setup.js")]:
                page.route("http://panel.test/samsung_heat_pump_ai_control_" + name + ".js*",
                           lambda route, request, path=os.path.join(root, file): route.fulfill(
                               path=path, content_type="application/javascript"))
            page.goto("http://panel.test/")
            page.add_script_tag(url="/samsung_heat_pump_ai_control_panel.js", type="module")
            page.evaluate("customElements.whenDefined('samsung-heating-panel').then(() => true)")
            page.evaluate("""() => {
                const state = {
                  voda: {vystup: 36, spiatocka: 31},
                  izby: [{kluc: 'spalna', nazov: 'Spálňa', teplota: 22}],
                  night_schedule: {mode: 'control', sleep_auto: true, night_scope: 'combined', delta: -.5, bedroom: 22,
                    kids: 22, kids_min: 22, bedroom_min: 21, start: '22:00', start_we: '22:00', wake: '05:30', wake_we: '06:00'},
                  night_state: {phase: 'night'}
                };
                document.querySelector('samsung-heating-panel').hass = {
                  language: 'sk',
                  callWS: async msg => {
                    if (msg.type.endsWith('/sensor_setup')) {
                      if (msg.values.action === 'vent_settings') {
                        window.ventSettings = msg.values;
                        return {ok:true};
                      }
                      if (msg.values.action) {
                        window.ventChange = msg.values;
                        window.ignored = msg.values.ignore;
                        return {ok:true};
                      }
                      return {rooms:[{key:'spalna',name:'Spálňa',temperature:[],windows:['binary_sensor.window'],
                          radiator:'climate.bedroom',radiator_configured:true,
                          airing:{enabled:false,delay:5,resume:0,phase:'idle',...window.ventSettings}}],
                        devices:[],can_replace:true,window_states:{'binary_sensor.window':'on'},
                        ventilation:[{entity_id:'binary_sensor.window',label:'Balkón',state:'on',
                          since:1800000000,open_min:12,ignored:!!window.ignored}]};
                    }
                    if (msg.type.endsWith('/valves')) {
                      if (msg.values.action) {
                        window.valveChange = msg.values;
                        return {ok:true};
                      }
                      return {rooms:[], schedule:{start:'22:00',wake:'06:00',start_we:'22:00',wake_we:'06:00'},
                        devices:[{room:'Chodba',entity:'climate.hall',mode:'heat',goal:21,fields:[]}]};
                    }
                    if (msg.type.endsWith('/history')) return [{ts: 1798387200, supply: 37, return: 31}, {ts: 1798390800, supply: 36, return: 30}];
                    if (msg.type.endsWith('/action')) {
                      window.lastAction = msg;
                      Object.assign(state.night_schedule, msg.values);
                      return null;
                    }
                    return [{id:'test', title:'Samsung', online: true, url:'http://example.test', state}];
                  }
                };
            }""")
            page.wait_for_selector("#trend")
            self.assertTrue(page.locator('button[data-metric="room:spalna"]').is_visible())
            page.locator('nav [data-view="night"]').click()
            self.assertTrue(page.get_by_text("Nočný útlm prebieha").is_visible())
            field = page.locator("input[name=kids]")
            self.assertEqual(field.input_value(), "22")
            page.locator("select[name=night_scope]").select_option("valves")
            field.fill("22.5")
            page.locator("input[name=kids_min]").fill("21.5")
            page.locator("input[name=bedroom_min]").fill("")
            page.get_by_role("button", name="Uložiť").click()
            page.wait_for_function("window.lastAction?.values.kids === '22.5'")
            page.get_by_text("Uložené do aplikácie kúrenia.").wait_for()
            self.assertEqual(field.input_value(), "22.5")
            self.assertEqual(page.evaluate("window.lastAction.values.night_scope"), "valves")
            self.assertEqual(page.evaluate("window.lastAction.values.kids_min"), 21.5)
            self.assertIsNone(page.evaluate("window.lastAction.values.bedroom_min"))
            self.assertEqual(page.locator("input[name=kids_min]").input_value(), "21.5")
            self.assertEqual(page.locator("input[name=bedroom_min]").input_value(), "")
            page.locator('nav [data-view="valves"]').click()
            card = page.locator("heating-valves article")
            card.locator("input[name=enabled]").check()
            card.locator("input[name=goal]").fill("19.5")
            card.locator("button.primary").click()
            page.wait_for_function("window.valveChange?.enabled")
            self.assertEqual(page.evaluate("window.valveChange"), {
                "action": "night", "entity": "climate.hall", "enabled": True, "goal": 19.5})
            page.locator('nav [data-view="sensors"]').click()
            page.get_by_role("button", name="Ignorovať do zatvorenia – Balkón").click(timeout=5000)
            resume = page.get_by_role("button", name="Obnoviť sledovanie – Balkón")
            resume.wait_for(timeout=5000)
            self.assertEqual(page.evaluate("window.ventChange"), {
                "action": "ignore_window", "entity_id": "binary_sensor.window", "since": 1800000000, "ignore": True})
            resume.click()
            page.wait_for_function("window.ventChange.ignore === false")
            page.wait_for_selector('[data-ignore="true"]')
            page.evaluate("window.ignored=true; window.dispatchEvent(new Event('focus'))")
            resume.wait_for(timeout=5000)
            settings = page.locator("heating-sensor-setup .airing")
            settings.locator("summary").click(timeout=5000)
            settings.locator("input[name=enabled]").check()
            self.assertEqual(settings.locator("input[name=delay]").input_value(), "5")
            self.assertEqual(settings.locator("input[name=resume]").input_value(), "0")
            settings.locator("[data-save-vent]").click()
            page.wait_for_function("window.ventSettings?.enabled")
            self.assertEqual(page.evaluate("window.ventSettings"), {
                "action": "vent_settings", "room": "spalna", "entity": "climate.bedroom",
                "enabled": True, "delay": 5, "resume": 0})
            settings.locator("summary").filter(has_text="Zapnuté").wait_for(timeout=5000)
            self.assertLessEqual(page.evaluate("document.body.scrollWidth"), 360)
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_admin_sk(self):
        self.run_admin("sk-SK")

    def test_admin_en(self):
        self.run_admin("en-GB")

    def test_user_sk(self):
        ctx, page, zber = open_app(self.browser, self.inst, self.inst.cookie_user, "sk-SK")
        if not page.evaluate("document.body.classList.contains('role-user')"):
            zber.add("rola", "user nie je zobrazený s role-user")
        for tab in USER_TABS:
            visit_tab(zber, page, tab)
        self.assertEqual(page.request.get(self.inst.url + "/api/diagnostika").status, 403)
        for tab in set(ADMIN_TABS) - set(USER_TABS):   # admin záložky nesmú byť pre rolu user viditeľné
            if page.locator("#tabl-" + tab).is_visible():
                zber.add("oprávnenia", "záložka %s je viditeľná pre rolu user" % tab)
        self.finish(zber, ctx)

    def test_monitor(self):
        ctx = self.browser.new_context(locale="sk-SK", viewport={"width": 1280, "height": 900})
        # monitor/index.html potrebuje Chart.js z CDN (cdnjs, jsdelivr): v CI sa sťahuje naozaj, nič sa nepodvrhuje
        page = ctx.new_page()
        zber = Zber(page)
        zber.where = "monitor"
        page.goto(self.inst.monitor_url + "/", wait_until="domcontentloaded")
        settle(page, 1500)
        txt = check_text(zber, page, "body", "monitor")
        if len(txt.strip()) < 20:
            zber.add("monitor", "stránka je prázdna")
        self.finish(zber, ctx)


if __name__ == "__main__":
    unittest.main(verbosity=2)
