# Simulácia kúrenia na 24 hodín

V časti Model domu je hodinový plán, porovnanie s modelovým termostatom a graf posledných 48 validačných vzoriek. Plán výkonu sa neposiela do ESP. Voliteľná automatika môže dočasne upraviť cieľ izby. Existujúci agent a plánovač TÚV sa naďalej riadia vlastnou konfiguráciou. Ich opravy zápisov sú aktívne po nasadení kódu.

## Prediktívne riadenie

V prehľade v paneli Agent stlačte **Čo by urobil teraz?** Náhľad neovláda čerpadlo ani pri zapnutej automatike. Zobrazuje meranie, odhad na konci prebiehajúcej hodiny, plánovaný príkon a návrh zmeny cieľa. História uchováva posledných 168 udalostí vrátane obnovenia cieľa. Okamžitý náhľad túto históriu nemení.

Pri režimoch Len radí a Riadi sa model každú hodinu prepočíta z nameraných teplôt, vonkajšieho počasia a dodaného tepla. Ak regresia dáva fyzikálne opačný výsledok, použijú sa mediány zo stabilného kúrenia a zo zohrievania. Ak sa odozva nedá určiť, automatika nezasiahne. Cieľ komfortu určuje používateľ.

Tlačidlo **Zapnúť automatiku** je dostupné iba v režime Riadi mimo DRY_RUN. Umožňuje do konca hodiny posunúť cieľ o ±0,5 °C pri predpokladanej odchýlke nad 0,25 °C v súlade s plánom príkonu a aktuálnou teplotou. Kontroluje aj chybu predikcie, stav čerpadla, sezónu, otvorené okná a konflikt s inými plánmi. Neznámy chybový kód blokuje zmenu. Pri vypnutí alebo skončení hodiny sa pri ďalšej kontrole obnoví pôvodný cieľ, pokiaľ ho nikto nezmenil. Pri výpadku komunikácie môže návrat počkať na obnovenie spojenia. Odchod z režimu Riadi automatiku vypína.

## Vstupy

- Aplikácia číta najviac 60 dní štatistík. Potrebuje poslednú uzavretú hodinu, cieľ izby, aspoň 48 použiteľných hodinových prechodov a 12 hodín s príkonom aspoň 0,1 kW. Pri učení vynecháva hodiny s ohrevom vody, odmrazovaním alebo nedostatočným pokrytím.
- Počasie používa existujúcu predpoveď Open-Meteo podľa LAT a LON. Ak chýba niektorá hodina, plán sa nezobrazí. Načítanie modelu môže pri prvom otvorení čakať na predpoveď.
- Cena vychádza z cenníka aplikácie a časov TARIFA_VT_INTERVALY. Pri neznámych intervaloch sa použije vážený priemer. Fixné poplatky sú vynechané.
- Voliteľný súbor `plan_forecast.json` vedľa `model_domu.py` môže doplniť alebo nahradiť hodinové vstupy. Kľúč je začiatok hodiny v unixových sekundách. Príklad jednej položky je `{"1800000000":{"outdoor":4.5,"price":0.16}}`. Použite aktuálne časy pre 24 hodín od začiatku prebiehajúcej hodiny. Teplota je v °C a nezáporná cena v €/kWh. Celá spotreba čerpadla sa počíta ako odber zo siete.

## Interpretácia

Lineárny model odhaduje teplotu referenčnej izby podľa predchádzajúcej teploty, počasia a dodaného tepla. COP pre plán je priemer z podobných vonkajších teplôt, pri chýbajúcich dátach sa odhaduje. Plán porovnáva štyri úrovne príkonu odvodené z 95. percentilu meraní. Zohľadňuje cenu odberu zo siete, odchýlku od cieľa aj prechody medzi nulovým a nenulovým príkonom. Hodinové prechody sú len približným ukazovateľom cyklovania.

Porovnávací termostat používa pásmo ±0,25 °C. Rozdiel nákladov je simulovaný a nezaručuje rovnaký komfort. Chyba MAE je spätný test jedného kroku na posledných 20 % prechodov s historickými vstupmi. Nevyjadruje presnosť na celých 24 hodín. Model nezohľadňuje všetky vnútorné a solárne zisky, vietor ani hydrauliku. Výsledky nepoužívajte ako priame povely zariadeniu.
