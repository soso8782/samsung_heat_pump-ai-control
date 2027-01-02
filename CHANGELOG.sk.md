# Zmeny

Formát podľa [Keep a Changelog](https://keepachangelog.com/sk/1.1.0/), čísla verzií podľa [Semantic Versioning](https://semver.org/).

## [4.9.0] – 2027-01-02

- Pri vetraní sa dá v oboch paneloch nastaviť zníženie teploty hlavice aj čas po otvorení a zatvorení okna pre každú izbu.

## [4.8.2] – 2027-01-02

- Zdieľané ignorovanie chybného hlásenia otvoreného okna medzi Kúrením a panelom Home Assistanta (integrácia 2.16.0).

## [4.8.1] – 2027-01-02

- Správca môže ignorovať chybné hlásenie otvoreného okna v Prehľade alebo v časti Čidlá → Okná a dvere. Kúrenie, štatistiky vetrania a upozornenia začnú čidlo opäť zohľadňovať po hlásení zatvorenia alebo ručnom obnovení sledovania.

## [4.8.0] – 2027-01-02

- Kúrenie dokáže prijímať teploty a ovládať podporované hlavice priamo cez Zigbee2MQTT. Firmvér M5Stack 3.2.0 prijíma teplotu riadiacej izby aj pri výpadku Home Assistanta.

## [4.7.0] – 2027-01-01

- Vyber rozsah automatického nočného útlmu v záložke **Hlavice** alebo v nastaveniach nočného režimu. **Iba hlavice** upraví vybrané radiátory. **Celý dom** upraví iba cieľ domu alebo posun vody podľa regulácie tepelného čerpadla. **Kombinovaný** zachová pôvodné správanie a ovláda oboje.

## [4.6.0] – 2027-01-01

- Samostatná záložka Hlavice, výber izieb do nočného plánu a nočné minimá pre všetky sledované izby s denným minimom.

## [4.5.0] – 2027-01-01

- Samostatné nočné minimá pre spálňu a detskú izbu nájdeš v nastaveniach nočného útlmu. Prázdne pole použije denné minimum. Útlm domu sa skončí skôr, ak teplota v tej istej izbe zostane 15 minút pod minimom. Ciele hlavíc sa tým nemenia.

## [4.4.0] – 2026-12-28

- Pridáva dovolenku s plánovaným návratom, odhadom dokurovania domu a voliteľným pozastavením či prihriatím TÚV v paneli Home Assistanta.

## [4.3.12] – 2026-12-28

- Umožňuje vybrať prioritný teplomer v izbe a ostatné ponechá v záložnom poradí.

## [4.3.11] – 2026-12-28

- Po 20 minútach v zimnom režime vyzve na overenie okna. Potvrdením sa stíšia upozornenia pre dané otvorenie.

## [4.3.10] – 2026-12-28

- Po dlhom otvorení okna alebo dverí v zimnom režime požiada o overenie okna a snímača.

## [4.3.9] – 2026-12-28

- Zobrazuje priradené senzory podľa izieb a umožňuje priamo pridať alebo vymeniť teplomer, hlavicu či okenný kontakt.

## [4.3.8] – 2026-12-28

- Automaticky obnovuje uložené priradenia zariadení vo webovej aplikácii aj v paneli Home Assistanta.

## [4.3.7] – 2026-12-28

- Priradenie teplomerov, hlavíc a okenných kontaktov k izbám vo webovej aplikácii aj v paneli Home Assistanta.

## [4.3.6] – 2026-12-28

- Rozširuje históriu bočného panela Home Assistanta o ďalšie teploty, izbové snímače a kompresor za 24 hodín alebo sedem dní.

## [4.3.5] – 2026-12-28

- Ťuknutie na upozornenie otvorí celú správu o kúrení vrátane týždenných súhrnov a odporúčaní.

## [4.3.4] – 2026-12-28

- Zaznamenáva potvrdené ranné návraty hlavíc aj po reštarte. Pridáva prísnejšie porovnanie spotreby, spätný test ďalšieho varovania pred cyklovaním a návrhy vykurovacej krivky podľa histórie.

## [4.3.3] – 2026-12-28

- Pridáva audit ranného návratu, rozdiely spotreby medzi spárovanými dňami, spätný test cyklovania a posúdenie krivky podľa histórie.

## [4.3.0] – 2026-12-27

- Rozhranie pre bočný panel Home Assistanta poskytuje hodinovú históriu teploty vody a stav nočného režimu.

## [4.2.2] – 2026-12-27

- Integrácia Home Assistanta môže čítať a upravovať povolené nastavenia nočného útlmu a režimu Preč z domu.

## [4.2.1] – 2026-12-27

- Nastavenia sú rozdelené podľa úlohy. Analýza krátkych cyklov pridáva počet zmeškaných reštartov a podiel zachytených.

## [4.2.0] – 2026-12-27

- Analýzy sú rozdelené podľa úlohy.
- Simulátor pokrýva radiátory, podlahovku a zmiešané kúrenie.
- Voliteľné merania zón NASA sa zobrazujú v aplikácii a Home Assistante.

## [4.1.0] – 2026-12-27

- Karta Analýzy zobrazuje pozorovanú vykurovaciu krivku a chybu na odložených hodinách.
- Denná časová os zobrazuje historické signály krátkych cyklov.
- Prehľad NASA zobrazuje dostupnosť meraní vrátane kandidátov pre dvojzónové zapojenie.

## [4.0.0] – 2026-12-27

Pribudol voliteľný profil domu, priradenie vykurovacích okruhov, snímače rozdeľovača a analýza zón bez zásahov. [Návod](docs/HOME.sk.md).

## [3.3.0] – 2026-12-27

- V nastaveniach nočného útlmu môže správca vybrať automatický nočný režim a zvoliť „Riadiť“. Predvoľba nastaví začiatok na 22.00, návrat v pondelok až piatok na 05.30 a cez víkend na 06.00. Rozhoduje deň daného večera a rána. Bez predohrevu.
- Hlavice spálne a detskej izby v režime vykurovania dostanú cez Home Assistant nižší cieľ, predvolene 22 a 23 °C. Po skončení sa obnovia pôvodné hodnoty, ak ich používateľ nezmenil.
- Pri vypnutej izbovej regulácii klesne posun vykurovacej vody najviac o 1 °C po hranicu −2 °C. Ak je izba pod profilovým minimom, útlm vody sa odloží alebo ukončí. V režime „Posun krivky“ riadi vodu firmvér podľa zníženého cieľa referenčnej izby.
- Zmeny nemenia frekvenciu kompresora priamo. Časy sa vyhodnocujú každú minútu podľa miestneho času servera. Pri nedostupnom zariadení môže návrat počkať na obnovenie spojenia.

## [3.2.1] – 2026-12-27

- Časová os a rozdelenie štartov kompresora v analýzach a učení.

## [3.2.0] – 2026-12-27

- Analýzy zobrazujú hlavice, zmeny nastavení, porovnanie nocí a štarty podľa súvislosti s odmrazovaním.
- Odhad rizika námrazy teraz a o 15 minút. Nočné odporúčania podľa nameraných teplôt a miním izieb.
- [Zdroje údajov a metodika](docs/RADIATORS.sk.md). Hlavice sa ovládajú výhradne mimo tejto analýzy.

## [3.1.0] – 2026-12-26

- [Predikcia vykurovania na 24 hodín](docs/PREDICTION.sk.md), hodinové učenie, história návrhov a okamžitý náhľad bez zásahu.
- Voliteľná automatická korekcia cieľa izby v režime Riadi, predvolene vypnutá.
- Overovanie zápisov, oddelenie simulovaných zásahov a opakovanie nepotvrdeného návratu cieľa TÚV.

## [3.0.2] – 2026-12-25

- [Návod na 30-dňové prihlásenie v Cloudflare Access pre iPhone](docs/releases/v3.0.2.md). Bez zmien riadenia a firmvéru.

## [3.0.1] – 2026-12-23

- Výber až piatich živých teplotných čidiel HA na izbu, zmena priority a zobrazenie posledného použitého čidla.
- Voliteľný prenos teploty referenčnej izby cez HA s kontrolou veku, rozsahu a zhody miestnosti. Pri výpadku preberá reguláciu pôvodný zdroj ESP.
- Opravené falošné hlásenie o staršom firmvéri pri nedostupnom výbere izby alebo neznámej verzii.
- [Postup aktualizácie a poznámky k vydaniu / Upgrade and release notes](docs/releases/v3.0.1.md)

## [3.0.0] – 2026-12-18

### Pridané
- **Prehľad** obsahuje energetickú bilanciu za vybraný deň, prevádzkové režimy, odhad ceny dohrevu, podrobnosti o odmrazovaní, pokrytie meraní a posledný vyhodnotiteľný výsledok A/B.
- **Diagnostika** zobrazuje schému okruhu, dostupnosť senzorov a odchýlky pri podobnej vonkajšej teplote a frekvencii. Po nazbieraní 30 dní porovnávacích údajov môže správca dostávať upozornenia.
- **Analýzy** ukazujú reakcie izieb, odhad tepelnej straty, zmeny po zateplení a odporúčania pre ekvitermickú krivku bez automatického zápisu.
- **Nastavenia** umožňujú vybrať zdroj príkonu a tepla, pridať samostatný elektromer TČ a snímače počasia cez Home Assistant. Výber platí pre novú bilanciu.
- Správca môže overiť a nainštalovať novšiu otestovanú verziu z hlavnej vetvy. Aktualizácia cez web zálohuje databázy a konfiguráciu. Ak zlyhá kontrola spustenia, vráti pôvodný kód.

### Opravené
- Zberač sleduje čas prijatia samostatne pre každé čidlo. Číselné senzory NASA vo firmvéri 3.0.0 po 180 sekundách bez správy zneplatnia údaj.
- Chýbajúci katalóg modelov neblokuje Nastavenia. Testy rozhrania používajú izolované dáta a povoľujú len lokálne spojenia aplikácie.

## [2.17.0] – 2026-12-15

### Pridané
- Správcovská karta **Diagnostika**. Porovnáva povelovú, cieľovú a skutočnú frekvenciu kompresora a jeho prúd za 24 hodín. Zobrazuje aj čerpadlo, dohrev, odmrazovanie a ďalšie dostupné údaje NASA.
- Firmvér M5Stack sprístupňuje ďalšie NASA správy iba na čítanie. Patria sem fáza odmrazovania, druhý ventilátor, expanzný ventil, nízky tlak a voliteľné údaje o príkone, spotrebe, teple a prietoku. Energetické údaje NASA sa zobrazujú oddelene od existujúcej spotreby a COP.

### Opravené
- Ak chybový kód chýba alebo je zastaraný, Prehľad zobrazí „bez údaja“.

## [2.16.0] – 2026-11-23

### Pridané
- **Bezpečný režim ESP (firmvér 2.16.0).** Keď regulácia nemá použiteľnú izbovú teplotu (ani zo záložného čidla) alebo je
  odpojený Home Assistant dlhšie ako `bezpecny_po_h` (6 h; 0 = vypnuté), regulácia prestane zapisovať, posun krivky sa
  po 0,5 °C každých 30 min vráti na 0 a uvoľní sa vypnutie kúrenia reguláciou. Po návrate teploty pokračuje bez skoku.
  Binary_sensor „Bezpečný režim aktívny“, upozornenie vo webe, notifikácia správcovi pri začiatku a konci.
  (Už doterajšia regulácia po 5 min bez teploty nastavuje posun 0; bezpečný režim pridáva viditeľnosť, upozornenia
  a uvoľnenie kúrenia v režime vypínania.)
- **Asistent vyregulovania** (`asistent.py`, panel Vyregulovanie ventilov): z odchýlok izieb za 7 dní a výsledkov
  predošlých krokov odporučí jeden ďalší krok (¼/½ ot.), čakanie na vyhodnotenie, alebo „vyregulované“. Tlačidlo
  predvyplní zápis. `GET /api/ventily/odporucanie`; odporúčanie aj v týždennom súhrne.
- **Home Assistant cez MQTT** (`ha_ent.py`): prepínač Preč z domu, režimy útlmu a Preč, stav útlmu a ďalšej zmeny,
  fáza a posun tarify, zdravie čerpadla (+ problém), odhad nákladov do konca mesiaca, verzia a dostupná aktualizácia.
  Ovládanie z HA len pri `MQTT_OVLADANIE=1` (predvolene len stav), cez tie isté kontroly ako web.
- **CI: test webu v prehliadači** (Playwright, všetky karty a pohľady štatistík ako správca aj používateľ, monitor)
  a lokálny `test_js_deklaracie.py` (duplicitné deklarácie v JS).

### Opravené
- `test_zdravie.py` nezávisí od dnešného dátumu.

## [2.15.0] – 2026-11-23

### Pridané
- **Kúrenie podľa tarify** (`tarifa.py`, predvolene vypnuté `TARIFA_KURENIE=0`): pred blokom VT (`TARIFA_VT_INTERVALY`,
  napr. `08:00-09:00,18:00-19:00`) mierne zvýši cieľ izby (`TARIFA_PREDKURENIE_C`, 0,5 °C, `TARIFA_PREDSTIH_H` 2 h vopred),
  počas VT ho zníži (`TARIFA_UTLM_C`) a po VT vráti. Režim Radí len odporúča, Riadi zapisuje. Neznižuje, ak by izba klesla
  pod minimum + 0,3 °C; nič nerobí v teplom počasí, počas A/B testu, nočného útlmu ani režimu Preč; ručnú zmenu cieľa
  neprepíše. Vyhodnotenie podielu VT a odhad úspory v karte Spotreba (`GET /api/tarifa`).
- **TÚV v lacnej tarife** (`TUV_TARIFA=0`): okno ohrevu bojlera mimo VT, prednostne v najteplejších hodinách (vyšší COP).
- **Nočný útlm a ranný nábeh** (`utlm.py`, predvolene vypnuté): nočný cieľ −1 °C (max −2), nábeh naučený z histórie
  (rýchlosť ohrevu podľa vonkajšej teploty), pri pomalom dome menší útlm; víkendový čas vstávania.
- **Režim Preč z domu**: tlačidlo na Prehľade (správca aj používateľ) s časom návratu, voliteľne podľa prítomnosti
  v Home Assistante (`HA_PRITOMNOST`); dom je pri návrate vykúrený. `GET/POST /api/utlm`.
- **Zdravie čerpadla** (`zdravie.py`, štatistiky → Zdravie): COP, odmrazovanie, prietok a ΔT pri rovnakej frekvencii,
  krátke cykly – posledných 7 dní voči 60-dňovému základu pri rovnakej vonkajšej teplote; upozornenie pri zhoršení,
  týždenný trend. `GET /api/zdravie`.
- **Odhad nákladov** do konca mesiaca, fakturačného obdobia a sezóny (kWh a € s rozpätím; model podľa dennostupňov,
  predpoveď počasia na 16 dní, ďalej klimatológia) a **prehľad vykurovacej sezóny** s porovnaním s predošlou
  (prepočet na dennostupne). `GET /api/naklady/odhad`, `GET /api/sezona`.
- **Nastavenia → O aplikácii**: nainštalovaná verzia, commit a dátum, verzia firmvéru ESP, kontrola novšej verzie na
  GitHube (`UPDATE_CHECK`); verzia aj v pätičke.

### Zmenené
- `/api/status` neberie cieľ izby naživo z ESP pre blok útlmu (posledná vzorka zberača, plán sa počíta najviac raz za minútu).

## [2.14.0] – 2026-11-22

### Pridané
- **Automatické záložné čidlo riadiacej izby (firmvér 2.14.0).** Keď Home Assistant hlási hlavné čidlo riadiacej izby
  ako nedostupné dlhšie ako `zalozne_po_min` (substitúcia, 30 min; 0 = vypnuté) alebo 12 h nepríde žiadna hodnota,
  regulácia prejde na platné čidlo tej istej izby (Detská ESPresense ↔ Zigbee, Jedáleň ↔ hlavica). Select „Riadiaca
  izba“ ostáva nezmenený; pri prvej platnej hodnote hlavného čidla sa regulácia vráti. Stabilná teplota nie je výpadok
  (Zigbee/HA posielajú len zmeny). Nový binary_sensor „Záložné čidlo aktívne“, text v stave regulácie, upozornenie
  vo webe (`riadiaca.zalozne` v `/api/status`).
- **Denník vyregulovania ventilov** (karta Izby, panel „Vyregulovanie ventilov“): zápis izby, ventilu a zmeny
  (−½ … +½ ot.), vyhodnotenie po 24 a 48 h – rozptyl izieb pred/po, posun izby voči ostatným, príznak iného počasia,
  verdikt lepšie/horšie/bez zmeny; upozornenie, ak predošlá zmena ešte nie je vyhodnotená. `GET /api/valves`,
  `POST /api/valve`. Výsledky v týždennom súhrne aj vo vstupe agenta.
- **Týždenný súhrn: porovnanie riadiacich čidiel** za 30 dní (≥ 2 možnosti s ≥ 48 h) s odporúčaním čidla
  s najmenším rozptylom a upozornením na rozdielne počasie.
- Tagy verzií `v2.11.0` – `v2.13.0` na GitHube (`./update.sh --ref v2.14.0`).

## [2.13.0] – 2026-11-22

### Pridané
- **Porovnanie riadiacich čidiel** (`porovnanie.py`, `GET /api/riadiaca/porovnanie?days=N`, tabuľka v karte Izby):
  pre každú možnosť „Riadiaca izba“ hodiny, rozptyl teplôt izieb, odchýlka riadiacej izby od cieľa, štarty kompresora
  a krátke cykly, kWh/deň, COP a vonkajšia teplota; upozornenie pri málo dátach (< 48 h) a rozdielnych podmienkach.
  Agent dostane jednoriadkový súhrn, keď sú aspoň dve možnosti s ≥ 48 h.
- **Týždenný súhrn kúrenia** (pondelok 8:00, `SUHRN`, `SUHRN_DEN`, `SUHRN_HODINA`): teploty a rozptyl izieb, vonku,
  spotreba a cena, COP, štarty, TÚV, zásahy agenta, prepnutia riadiacej izby, otvorené upozornenia + krátke odporúčanie
  modelu (ak je nastavený). Posiela sa správcom, ukladá do `reports` (sekcia Týždenný súhrn), `GET /api/suhrn?tyzden=`.
- **CI na GitHube** (`.github/workflows/testy.yml`): testy Pythonu 3.11/3.13 a kontrola syntaxe JavaScriptu.
- **ESPHome: základ + lokálny obal.** `esphome/m5stack-tc.yaml` má všetky entity Home Assistant a IP v `substitutions`;
  vlastné hodnoty patria do lokálneho obalu (`m5stack-tc.local.example.yaml`), základ sa pri aktualizácii len nahradí.

### Zmenené
- Monitor: riadok „riadiace čidlo“ dopĺňa hodinové dáta z HA entity ESP (sleduje zvolené čidlo, nie vždy ESPresense).
- `riadiaca_prepnutia` je definovaná len v `agent.py` (app/porovnanie na ňu odkazujú).

### Opravené
- `test_en_kompletne.py` nezávisí od dnešného dátumu.

## [2.12.0] – 2026-11-22

### Pridané
- **Verzia firmvéru vo webe.** ESP má nový text senzor „Verzia firmvéru“ (`fw_verzia` v `esphome/m5stack-tc.yaml`); web ho
  číta a pri staršom firmvéri (pod `FW_MIN` v `app.py`) alebo chýbajúcom selecte „Riadiaca izba“ ukáže správcovi výzvu
  nahrať nový `m5stack-tc.yaml` namiesto tichého skrytia výberu. `/api/status` vracia blok `firmver`.
- **Nesúlad riadiacej izby.** Ak sa „Riadiaca izba“ prepne priamo v ESP/HA, web ukáže upozornenie s tlačidlom
  „Zosúladiť profil s ESP“ (`riadiaca.nesulad`) a agent nesúlad uvedie vo vstupe.
- **Výpadok riadiaceho čidla.** Watchdog agenta pošle jedno upozornenie, keď riadiace čidlo neposiela dáta alebo ESP hlási
  „Čakám na teplotu“ dlhšie ako `CIDLO_STALE_MIN` (predvolene 60 min, 0 = vypnuté), a jedno pri obnovení.
- **História prepnutí riadiacej izby v grafe izby:** zvislé značky „Riadiaca: …“, pás so zvoleným čidlom a legenda.
  Zápisy z webu sa ukladajú do tabuľky `riadiaca_log` a zlučujú so zmenami selectu zo zberača (zachytí aj zmeny mimo webu).
- **`update.sh`:** bezpečná aktualizácia inštalácie z gitu (fast-forward, kontrola syntaxe, reštart, overenie, pri chybe návrat).

### Zmenené
- `monitor/web.py` berie izbové senzory na porovnanie z profilu (`izby[].esp` / `ha`) namiesto napísaných `entity_id`.
- Odpojenie klienta (BrokenPipe/ConnectionReset) sa v logu webu a monitora už nevypisuje ako chyba.

## [2.11.0] – 2026-11-22

### Pridané
- **Výber riadiacej izby kliknutím (správca).** V karte Izby na Prehľade sa kliknutím na izbu otvorí výber: izbu možno
  nastaviť ako riadiacu a izba s viacerými čidlami (napr. Detská: ESPresense / Zigbee, Jedáleň: izbové čidlo / hlavica)
  ponúkne výber čidla. Nový select **„Riadiaca izba“** v `esphome/m5stack-tc.yaml` určuje, podľa ktorého čidla beží
  izbová regulácia v ESP (posun krivky aj vypínanie kúrenia); „Sledovaná teplota (Detská izba)“ teraz ukazuje teplotu
  zvoleného čidla (názov entity ostáva kvôli histórii). `POST /api/riadiaca {moznost}` zapíše select, overí ho a pri
  zmene izby prepne referenčnú izbu v profile (doterajšia dostane minimum 21 °C) a reštartuje služby; zmena čidla v tej
  istej izbe reštart nepotrebuje. Počas testu A/B je zmena zakázaná. `/api/status` (správca) vracia blok `riadiaca`.
  Možnosť selectu sa páruje s izbou podľa názvu: „<názov izby>“ alebo „<názov izby> (<čidlo>)“. Testy v `test_v2_web.py`.
  **Vyžaduje nahratie novej konfigurácie do ESP.**

## [2.10.1] – 2026-11-21

### Opravené
- **Stav agenta v Home Assistante už nie je „unknown“ po informačnom zázname.** Zmena cieľovej teploty, režimu či sezóny
  zapíše do `runs` záznam bez stavu; `GET /api/ha/v1/state` teraz berie `agent.stav`, `zhrnutie` a `posledny_beh`
  z posledného skutočného hodnotenia agenta (`stav` ok / pozor / problem), nie z posledného záznamu. `app.status`
  pridáva `last_assessment`. Test v `test_ha_api.py`.
- **Nová cieľová izbová teplota sa ukáže hneď.** Po potvrdenom zápise do ESP sa hodnota zapíše ako `live:` do meta
  zberača (`agent._live_value`), takže web aj Home Assistant ju zobrazia okamžite, nie až po ďalšej vzorke zberača.
  Test v `test_mqtt_izby.py`.

## [2.10.0] – 2026-11-21

### Pridané
- **MCP server pre Claude** (`mcp_api.py`, `POST /mcp`, Streamable HTTP s JSON odpoveďami): nástroje `stav`, `den`
  (hodina po hodine, voliteľne udalosti), `dni`, `spotreba`, `zasahy`, `spravy`, `beh_agenta` a `poslat_spravu` (správa
  agentovi, označená „[MCP]“). Nastavenia čerpadla cez MCP meniť nejde. Vlastný kľúč (`Authorization: Bearer`, v DB len SHA-256)
  v Nastaveniach → „MCP server pre Claude“ alebo `python3 mcp_api.py --novy-kluc`. `test_mcp_api.py`.

## [2.9.0] – 2026-11-19

### Pridané
- **Izbové teploty priamo zo Zigbee2MQTT:** zberač (`collector.py`) sa pripojí na MQTT broker z `config.env` (rovnaké nastavenie
  ako okamžité kontakty okien) a teplotu izby zapíše hneď po správe teplomera. Párovanie: HA entita izby z profilu
  `sensor.<slug>_temperature` ↔ z2m meno so slugom `<slug>`. Web ukáže čerstvú hodnotu okamžite (`meta` `live:<izba>`,
  `app.live_overlay`), bez čakania na cestu HA → ESP → REST (1–3 min). Hodnota z MQTT má 5 min prednosť pred kópiou v ESP;
  bez MQTT alebo pri výpadku sa číta z ESP ako doteraz. Retained správy sa ignorujú. Regulácia v ESP sa nemení.
- `test_mqtt_izby.py`.

## [2.8.0] – 2026-11-16

### Pridané
- **Ohrev TÚV vo vstupe AI agenta:** `common.dhw_intervals()` z udalostí 3-cestného ventilu (Tank = TÚV, úseky < 2 min sa
  nepočítajú); hodinová tabuľka má stĺpec „TÚV min“, nová sekcia „OHREVY TÚV ZA 7 DNÍ“ (časy od–do), denné súhrny „TÚV n/min“
  (pre staršie uložené dni sa dopočíta). Prompt agenta (sk/en): beh, štarty a kWh počas ohrevu TÚV nepatria kúreniu.
- Testy ohrevov TÚV v `test_prevadzka.py`; slovenský snapshot vstupu agenta zámerne aktualizovaný.

## [2.7.0] – 2026-11-16

### Pridané
- **Štítok režimu vedľa loga:** Kúrenie / Ohrev TÚV / Odmrazovanie / Stojí, s časom od kedy (v popise). Určuje sa z frekvencie
  kompresora a z udalostí 3-cestného ventilu a odmrazovania; pri starých dátach (> 10 min) sa skryje. `/api/status` →
  `prevadzka` ({`rezim`, `od`}) pre všetky roly. `test_prevadzka.py`.

## [2.6.0] – 2026-11-16

### Pridané
- **23 nových modelov** v `modely/` (spolu 54) z dátových kníh výrobcu, tabuľky Maximum Heating Capacity (Peak):
  Mono HT Quiet R32 `AE080/120/140BXYDEG/GG` (voda 25–70 °C, vonku −30…43 °C), Mono R410A gen. J
  `AE050JXYDEH`, `AE090/120/140/160JXYDEH/GH`, Split R32 DXED `AE125/160DXEDEG/GG`, Split R410A rad A `AE120/160AXEDEH/GH`.
  Hodnoty vyčítané skriptom a namátkovo overené proti PDF; žiadny z nich nie je overený na reálnom zariadení.

## [2.5.0] – 2026-11-16

### Zmenené
- **Nový názov aplikácie: Samsung Heat Pump AI Control** (predtým Kúrenie / Kúrenie AI): titulok webu, PWA (krátky názov
  na ploche „Heat Pump AI“), upozornenia (predpona „Heat Pump AI:“), zariadenie MQTT v Home Assistante, dokumentácia.
  ID entít MQTT v HA sa nemenia.
- Integrácia do Home Assistanta sa volá rovnako, doména `samsung_heat_pump_ai_control`, má vlastné logo (HA 2026.3+).

### Pridané
- Odkazy na podporu projektu (PayPal, Ko-fi) v päte webu a v README; logo v README.

## [2.4.0] – 2026-11-16

Úplná angličtina pre anglicky hovoriacich používateľov: s `UI_LANG=en` už web, upozornenia, texty pre Home Assistant
ani chybové hlášky neobsahujú slovenský text vytvorený aplikáciou a AI agent dostane celý vstup po anglicky.
Pri `UI_LANG=sk` je všetko (najmä prompty a vstup agenta) byte po byte rovnaké ako vo verzii 2.3.0.

### Pridané
- **AI agent po anglicky:** systémové prompty (hodinový beh, učenie, týždenný súhrn, chat správcu aj používateľa) majú
  anglické verzie (`SYSTEM_EN`, `LEARN_SYSTEM_EN`, `CHAT_SYSTEM_EN`, `CHAT_SYSTEM_USER_EN`, `WEEKLY_SYSTEM_EN`, výber cez
  `agent.prompt_for()`). Anglicky je aj zostavený vstup: nadpisy sekcií, tabuľky, údaje o oknách, čidlách, zásahoch,
  teste A/B, predpoveď, dôvody behu s modelom, udalosti a poznámky o vykonaných akciách. Kľúče a hodnoty JSON odpovede
  (`stav`, `hodnotenie`, `akcie`, `zasah`, `ciel`, `ok`/`pozor`/`problem`) sú v oboch jazykoch rovnaké.
- Texty udalostí zberača sa ukladajú v jazyku domácnosti; staré slovenské riadky v databáze sa pri zobrazení a pre model
  prekladajú (`i18n.event_text`, `i18n.event_entity`). Skupiny „Ostatné“ / „Chodba“ a druhy čidiel sa zobrazujú podľa jazyka.
- Prekladané sú aj chyby spojenia s Home Assistantom (`ha_ws`), akcie HA API, výsledky plánovača TÚV, dôvody zastavenia
  A/B testu, chyby Web Push, názvy štatistík v Energy paneli HA, názov PWA a výrobca zariadenia v HA.
- `test_en_kompletne.py` – snapshot slovenského vstupu agenta (`test_en_snapshot_sk.json`), anglický vstup bez slovenskej
  diakritiky (s anglickým profilom), zhoda kľúčov `sk`/`en`; pomocné súbory `en_worker.py`, `en_profile.py`.
- **Dokumentácia po anglicky:** `README.md`, `docs/PROFIL.md`, `docs/MODELY.md`, `esphome/README.md` sú anglicky,
  slovenské verzie v `*.sk.md`; na vrchu každého dokumentu prepínač English / Slovenčina. Komentáre v `config.env.example` po anglicky.
- Integrácia do Home Assistanta má vlastný repozitár
  [samsung_heat_pump-ai-control-home-assistant-integration](https://github.com/soso8782/samsung_heat_pump-ai-control-home-assistant-integration)
  (HACS používa ten); kópia v `custom_components/` ostáva len pre ručnú inštaláciu.

### Zmenené
- `UI_LANG=en`: prompty agenta sú anglické (v 2.3.0 ostávali slovenské s pokynom jazyka). Pri iných jazykoch ako `sk`/`en`
  platí doterajšie správanie (slovenské prompty + pokyn „Odpovedaj v jazyku: …“).
- Texty a dôvody uložené v databáze ostávajú v jazyku, v akom vznikli (staré hodnotenia, správy, poučenia); interné značky
  (napr. `vrátené používateľom`) sa nemenia, prekladajú sa len pri zobrazení.

## [2.3.0] – 2026-11-16

### Pridané
- **Preklad textov zo servera:** chybové a informačné hlášky API, názvy metrík štatistík, upozornenia, výsledky agenta
  bez modelu a názvy HA senzorov (MQTT discovery) sa prekladajú cez nový modul `i18n.py` (kľúče `srv.*` v tých istých
  `locales/sk.json` a `locales/en.json`). Jazyk požiadavky z webu je v hlavičke `X-Lang`; texty bez požiadavky
  (upozornenia, agent, týždenný súhrn, HA senzory) idú v jazyku domácnosti `UI_LANG` (`sk` / `en`, Nastavenia → Model).
- Systémové prompty agenta ostávajú po slovensky, pridáva sa im pokyn „Odpovedaj v jazyku: …“.
- `test_server_i18n.py`.
## [2.2.0] – 2026-11-15

### Pridané
- **Jazyky webu:** všetky texty rozhrania (ui.html aj štatistiky) sú v `locales/sk.json` a `locales/en.json` (1432 kľúčov).
  Prepínač **SK / EN** v hornej lište; predvolený jazyk podľa prehliadača (sk/cs → slovenčina, inak angličtina),
  voľba sa pamätá. Čísla a dátumy podľa jazyka (v angličtine desatinná bodka, „15 Nov“).
  Nový jazyk = nový súbor `locales/xx.json` s rovnakými kľúčmi. Server posiela `/locales/<xx>.json`.
- `test_i18n.py` – zhoda kľúčov medzi jazykmi, množné čísla, použité kľúče, žiadny natvrdo zadaný slovenský text.

### Ostáva po slovensky
- Texty zo servera: hodnotenia a správy AI agenta, chybové hlášky API, upozornenia, názvy metrík štatistík,
  a údaje z profilu (názvy izieb, entity ESP).

## [2.1.1] – 2026-11-15
### Pridané
- Prehľad: riadok s typom tepelného čerpadla z profilu (názov, Split/Mono, výkon, fázy, chladivo, typ kúrenia, TÚV, model
  a či sa COP počíta z overenej tabuľky výrobcu); správca sa z neho preklikne do Nastavení. `/api/status` → `profil_info.zariadenie_info`.

## [2.1.0] – 2026-11-15

### Pridané
- **25 nových modelov** v `modely/` z dátových kníh výrobcu (tabuľky Maximum Heating Capacity, Peak): Mono R32
  `AE050/080/120/160RXYD*G`, Mono R290 `AE050/080/120/160CXYD*K` a `…CXYB*K` (so zabudovaným čerpadlom), Split R32
  `AE040/060/090RXED*G`. Spolu 31 modelov; overený na reálnom zariadení zostáva len AE120JXEDGH.
- `docs/MODELY.md` – zoznam modelov so zdrojmi a návod, ako pridať ďalší.

### Opravené
- Hodinové štatistiky: chyba formátovania SQL pri načítaní ďalších teplôt (chodba, kotolňa) z `agent.db`.
- Test predvoleného profilu sa preskočí, ak má inštalácia vlastný `profil.json`.

## [2.0.0] – 2026-11-15

Aplikáciu možno nastaviť pre iné tepelné čerpadlo Samsung EHS a iný dom bez úprav kódu. Bez `profil.json` sa správa
presne ako 1.0.0.

### Pridané
- **Profil inštalácie** (`profil.json`, modul `profil.py`): model a typ zariadenia, typ kúrenia (radiátory / podlahové /
  kombinované), názvy entít v ESP, izby (kľúč, názov, ESP entita, HA senzory, minimum, referenčná izba), ďalšie teploty,
  zdroje histórie z HA, mantinely agenta s pevnými absolútnymi hranicami, elektromer. Podrobnosti: `docs/PROFIL.md`,
  vzor `profil.example.json`.
- **Sprievodca „Zariadenie a dom“** v Nastaveniach (admin): 4 kroky (zariadenie, entity ESP s automatickým návrhom,
  izby, mantinely), uloženie s chybami pri poliach, návrat na predvolené, reštart služieb z webu.
  Nové API `/api/profil`, `/api/profil/predvoleny`, `/api/profil/esp_entity`, `/api/profil/ha_entity`, `/api/restart`.
- **Knižnica modelov** `modely/*.json`: tabuľky Maximum Heating Capacity (Peak) pre Samsung EHS Split
  AE040/060/090/120/140/160JXED*H z dokumentácie výrobcu (overený na reálnom zariadení je len AE120JXEDGH).
- **ESPHome šablóna** `esphome/samsung-ehs.yaml` s názvami entít podľa predvoleného profilu a návod `esphome/README.md`.
- `profil_info` v `/api/status`: zariadenie, izby a dostupné funkcie.

### Zmenené
- Izby, referenčná izba, názvy entít, mantinely agenta, stĺpce hodinovej štatistiky a import histórie z HA sa berú z profilu
  (konštanty ostávajú pod pôvodnými menami); `hourly` v `stats.db` sa pri novej izbe automaticky rozšíri o stĺpec.
- Prompty agenta používajú izby a referenčnú izbu z profilu a vedia, či ide o radiátory alebo podlahovku.
- Tabuľka výrobcu pre COP a kalibráciu prietoku sa číta z `modely/`; bez tabuľky sa použije prietok zo senzora alebo
  z konfigurácie, inak sa výkon a COP nezobrazia (bez chyby).
- Webové rozhranie skrýva funkcie, ktoré nie sú k dispozícii (TÚV, spotreba domu, agent bez kľúča), namiesto chýb.
- Adresa ESP: `TC_ESP`, inak `ESP_URL` z `config.env`; elektromer: prednosť má pole `elektrina` v profile.

## [1.0.0] – 2026-11-15

Prvé verejné vydanie.

### Funkcie
- Zberač dát z ESPHome mosta na Samsung NASA zbernici (SSE + REST, minútové vzorky).
- Webová aplikácia / PWA: prehľad, izby, TÚV, deň po hodinách, štatistiky, čidlá, analýzy, nastavenia; tmavý/svetlý režim.
- **Ako kúri podľa vonku** – nastavenie ekvitermickej krivky (FSV), história zmien, skutočná teplota vody a izieb podľa vonkajšej teploty.
- **Spotreba** – denná spotreba domu a tepelného čerpadla s odhadom ceny podľa cenníka (DD5, energopomoc), mesačné súhrny.
- Presný výpočet COP (prietok kalibrovaný z tabuliek výrobcu, príkon kalibrovaný na nočnú spotrebu domu).
- Home Assistant: senzory cez MQTT discovery, externé štatistiky pre Energy panel, okenné kontakty a teplotné čidlá.
- AI agent cez OpenRouter (režimy Radí / Riadi) s pevnými mantinelmi, denné učenie, správy agentovi, týždenné súhrny, A/B test.
- Plánovač a manuálny ohrev TÚV, zásahy s vyhodnotením.
- Upozornenia cez Web Push a HA webhook; prihlásenie heslom, Cloudflare Tunnel + Access (JWT), role admin/user.

[2.8.0]: https://github.com/soso8782/samsung_heat_pump-ai-control/releases/tag/v2.8.0
[2.7.0]: https://github.com/soso8782/samsung_heat_pump-ai-control/releases/tag/v2.7.0
[2.6.0]: https://github.com/soso8782/samsung_heat_pump-ai-control/releases/tag/v2.6.0
[2.5.0]: https://github.com/soso8782/samsung_heat_pump-ai-control/releases/tag/v2.5.0
[2.4.0]: https://github.com/soso8782/samsung_heat_pump-ai-control/releases/tag/v2.4.0
[2.3.0]: https://github.com/soso8782/samsung_heat_pump-ai-control/releases/tag/v2.3.0
[2.2.0]: https://github.com/soso8782/samsung_heat_pump-ai-control/releases/tag/v2.2.0
[2.1.1]: https://github.com/soso8782/samsung_heat_pump-ai-control/releases/tag/v2.1.1
[2.1.0]: https://github.com/soso8782/samsung_heat_pump-ai-control/releases/tag/v2.1.0
[2.0.0]: https://github.com/soso8782/samsung_heat_pump-ai-control/releases/tag/v2.0.0
[1.0.0]: https://github.com/soso8782/samsung_heat_pump-ai-control/releases/tag/v1.0.0
