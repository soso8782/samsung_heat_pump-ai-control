# Môj dom a vykurovacie zóny

[English](HOME.md) · [Návod](../README.sk.md)

V **Nastaveniach → Zariadenie a dom** vyber typ kúrenia. Zachovaj kľúče pôvodných izieb kvôli histórii. Sekcia domu je voliteľná.

1. Nastav izby, referenčnú izbu a zdroje meraní. Potom rozbaľ **Môj dom a vykurovacie zóny**.
2. Zadaj známe údaje o dome a zapojení. Použi limity z projektu pre meraný okruh. Pri zmiešavaní priraď snímač prívodu za ventilom na rozdeľovači.
3. Každej nastavovanej miestnosti vyber radiátor, podlahovku alebo oboje. Jedinečné okruhy oddeľ čiarkami. Doplň ciele, krytinu, poter a orientáciu, ak ich poznáš.
4. Vyber entity Home Assistanta alebo zadaj ID ručne. Izbová a podlahová sonda majú samostatné polia. Prietok zadávaj v l/min.
5. Ulož profil, reštartuj služby a otvor **Analýzy → Vykurovacie zóny**. Trend vychádza z histórie izbového merania za posledných 48 hodín.

Panel iba číta údaje. Priradenie pohonu ho nezapína. Minimálny prietok posudzuj počas obehu. Pôvodný nočný program dvoch hlavíc je dostupný len pri radiátorovom profile.

Vzor nájdeš v [example-house.json](../example-house.json). Príkaz `python3 simulate_floor.py` použije syntetické dáta bez pripojenia k čerpadlu.
