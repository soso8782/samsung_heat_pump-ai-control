# Radiátory a nočná prevádzka

Správca nájde panel v záložke **Analýzy**. Zber beží každé dve minúty v samostatnom vlákne agenta. Používa existujúce pripojenie Home Assistant, históriu a čítanie aktuálnych stavov cez šablónu. Neposiela povely hlaviciam ani čerpadlu. Súhrn je súčasťou vstupu existujúceho AI agenta pri jeho bežnom volaní. Režimy a oprávnenia agenta sa nemenia.

## Konfigurácia

V súbore `config.env` nastavte podľa potreby `RADIATOR_WEATHER` (predvolene `weather.domov`) a `RADIATOR_<KĽÚČ_IZBY>`, napríklad `RADIATOR_SPALNA=climate.spalna_radiator`. Predvolený názov je `climate.<kľúč>_radiator`. Okrem izieb profilu sa sleduje aj chodba. Pri `RADIATOR_TRACK=0` sa zber zastaví. Po zmene reštartujte službu kurenie-agent.

Prvý import žiada posledných sedem dní. Lokálna tabuľka rad_history v agent.db uchováva 16 dní, panel posledných 30 zmien zo siedmich dní a najviac 14 nocí. Súhrny sa obnovujú približne každých 15 minút. Údaje z minulosti môžu chýbať podľa dostupnosti histórie HA. Skutočné otvorenie sa zobrazuje iba z percentuálnych atribútov valve_position, valve_opening_degree alebo position_percent. Prietok pochádza výhradne z merania počas vykurovania.

## Výpočty

- Noc trvá od 22.00 do 7.00 miestneho času. Požaduje sa aspoň 90 % minút s frekvenciou kompresora a stavom odmrazovania. Súčet minút používa minútové vzorky, takže sa môže mierne líšiť od hodinových štatistík. COP sa počíta ako pomer súčtov tepla a spotreby za úplné hodiny.
- Štart vyžaduje prechod z 0 Hz na kladnú hodnotu v susedných minútach. Do šiestich minút od odmrazovania sa počíta samostatne. Pauza 1 až 5 minút sa vyhodnotí len mimo TÚV a odmrazovania. Ide o časovú súvislosť. Príčinu odstávky bez ďalších údajov nepoznáme.
- Pri zmene o 00.27 sa porovnáva 23.00 až 00.00 s 01.00 až 02.00. Hviezdička označuje súbeh ďalších zmien. Údaje môžu ovplyvniť aj počasie a TÚV.
- Komfort je podiel platných minút, keď izba dosiahla nastavené minimum. Potrebujeme 90 % pokrytie teploty a aktívnej hlavice. Do porovnania vstupuje len nastavenie stabilné aspoň 80 % z týchto minút. Sledujú sa noci do ±2 °C od priemeru poslednej vyhodnotenej noci. Po pozorovaní dvoch rôznych nastavení sa zobrazí najnižší cieľ aspoň na úrovni minima overený v troch alebo viacerých nociach s komfortom aspoň 90 % v každej. Úspora energie tým nie je preukázaná.
- Pri zápornom výmenníku je riziko vysoké pod rosným bodom, stredné do 2 °C nad ním. Výhľad na 15 minút predlžuje trend teplôt pri 15 minútach súvislého vykurovania, najviac o 2 °C pri nezmenenej vlhkosti. Ide o orientačný odhad. Odmrazovanie riadi čerpadlo.

## Nočné minimá (Kúrenie 4.5.0+)

Samostatné nočné minimá pre spálňu a detskú izbu nájdeš v nastaveniach nočného útlmu. Prázdne pole použije denné minimum. Útlm domu sa skončí skôr, ak teplota v tej istej izbe zostane 15 minút pod minimom. Ciele hlavíc sa tým nemenia.

## Hlavice (Kúrenie 4.6.0+, HA 2.14.0+)

V záložke **Hlavice** v Kúrení alebo v bočnom paneli Samsung kúrenia v Home Assistante vyber **Zaradiť do plánu**, zadaj nočný cieľ a ulož ho pri každej hlavici. Nové hlavice sú predvolene mimo plánu. Spoločný čas a automatické riadenie nastav v nočnom útlme. Plán znižuje iba ciele v režime kúrenia. Vypnuté hlavice nezapína. Ráno alebo po vyradení hlavice obnoví pôvodnú hodnotu, ak si ju medzitým nezmenil. Nočné minimá izieb pod kartami chránia teplotu domu aj v miestnostiach bez hlavice.

V časti **Okamžité ovládanie** zmeníš cieľ a režim. **Nastavenia zariadenia** zobrazia podporované voľby a merania z Home Assistanta. Každý priamy príkaz potvrď samostatne. Pri chýbajúcej hlavici ju priraď v Čidlách alebo Zariadeniach. Vlastný program hlavice môže prepísať spoločný plán.

## Rozsah nočného útlmu (Kúrenie 4.7.0+, HA 2.15.0+)

Vyber rozsah automatického nočného útlmu v záložke **Hlavice** alebo v nastaveniach nočného režimu. **Iba hlavice** upraví vybrané radiátory. **Celý dom** upraví iba cieľ domu alebo posun vody podľa regulácie tepelného čerpadla. **Kombinovaný** zachová pôvodné správanie a ovláda oboje.

Použi režim Riadiť a zapni automatický nočný režim. Po zmene rozsahu počas noci regulácia obnoví predchádzajúce hodnoty vyradeného okruhu, ak ich používateľ medzitým nezmenil. Pri vypnutom automatickom režime platí klasický útlm domu. Rozsah neovplyvňuje dovolenku.

## Hlavica pri vetraní

So serverom Kúrenia 4.9.0+ a integráciou 2.17.0+ otvor **Zariadenia → izba → Hlavica pri vetraní**. Priraď hlavicu a zapnutý kontakt. Sledovanie zapni pre každú izbu samostatne. Pri automatickom riadení v zime sa cieľ hlavice zníži na 5 °C štandardne po 5 sekundách od zachytenia otvorenia. Na rýchle hlásenie použi priame MQTT. Čítanie cez HA, sieť a odozva hlavice môžu pridať oneskorenie.

Zatvorenie posledného okna obnoví aktuálny denný alebo nočný cieľ štandardne bez čakania. Oba časy sú nastaviteľné od 0 do 600 sekúnd. Ignorovanie posledného otvoreného kontaktu preskočí čakanie. Ručná zmena cieľa má prednosť. Cieľ 5 °C nepotvrdzuje mechanické zatvorenie ventilu. Ak chceš používať iba kontakty, vypni vlastnú detekciu okna na hlavici.
