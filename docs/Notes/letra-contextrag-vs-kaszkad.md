---
topic: A létra-mérés (P2L) — az egész gráf a promptban vs. a kaszkád, a lapszám függvényében
status: draft
related: [ADR-0054, ADR-0072, EXP-0008, EXP-0009, docs/private/40-design/exp0009-p2l-ladder.md, src/plantgraph/qa/exp0001/report_claims.py]
---

# A létra-mérés: mikor éri meg az egész gráfot a promptba tenni?

## Miért létezik

A ChatP&ID cikk egyetlen P&ID-lapon mért, és azt találta, hogy a legjobb módszer az, ha a lap
**teljes gráfját** szövegként (szerializálva) bemásoljuk a nyelvi modell promptjába. Ezzel 0,91
pontosságot ért el. A szakdolgozat állítása az, hogy ez a „legjobb” **csak egy lapon igaz**, és
nagyobb üzemnél megfordul: ott a célzott lekérdezés (a kaszkád: előbb Cypher-lekérdezés, és ha az
bizonytalan, egy gráfeszközöket használó ügynök) a jobb.

Ezt csak úgy lehet megmutatni, ha **ugyanazt** a két módszert **egyre nagyobb** üzemeken mérjük, és
közben semmi más nem változik. Ez a **létra**: négy üzem, négy méret, minden fokon ugyanaz a két
versenyző és ugyanazok a kérdéscsaládok.

## A két versenyző

| Név | Mit csinál | Erőssége | Gyengéje |
|---|---|---|---|
| **ContextRAG high** | az egész üzemgráfot szöveggé alakítja, és egyetlen promptba teszi; a modell „magas” gondolkodási erőfeszítéssel válaszol | kis üzemen mindent lát egyszerre | a prompt a lapszámmal együtt nő: drágább, lassabb, egy ponton nem fér bele a modell ablakába |
| **Kaszkád** (`cascade_v4_iso`) | csak a kérdéshez szükséges részt kéri le a gráfadatbázisból | a költsége alig nő a mérettel | kis üzemen is több lépést kell tennie |

## A négy fok, és miért 2 lap a legkisebb

| Fok | Lap | Miből áll |
|---|---|---|
| `H1g22` | 2 | 1 folyamatlap + 1 közműhálózati lap |
| `H3g22` | 4 | 2 folyamatlap + 2 hálózati lap |
| `H10g22` | 10 | 8 + 2 |
| `H30g22` | 30 | 21 + 9 |

A v2.2-es generátor minden üzemhez rajzol egy **közműhálózati lapot** (gőz, hűtővíz, levegő
elosztása). Ezért 1 lapos üzem nem létezik. A legkisebb, ami még „egy folyamatrajz”, az 1
folyamatlap + 1 hálózati lap = 2 lap. A dolgozatban ezt így kell írni: „2 lap, ebből egy a
közműhálózati lap”. Az azonosítók (`H1g22`, `H3g22`) a regisztrált névleges fokot őrzik; a
táblák és az ábra mindig a valódi lapszámot mutatják.

A ContextRAG csak az első három fokon fut: 30 lapnál a prompt kb. 454 ezer token lenne, ami átlépi
a modell 272 ezer tokenes árlépcsőjét, és egymagában ≥ 4,57 dollárba kerülne. Így volt regisztrálva
az EXP-0008-ban is.

## Miért logaritmikus a tengely

A 2 → 4 → 10 → 30 lap nagyjából „mindig háromszoros” lépés. Logaritmikus tengelyen ezek a pontok
egyenletesen esnek, és egy „ha tízszer nagyobb az üzem, ennyivel változik” típusú hatás egyenes
lesz. Ezért az X1 állítás a különbséget **log10(lapszám)** függvényében illeszti.

## Az állítások, egyszerűen

Jelölés: **Δ** = a ContextRAG pontossága mínusz a kaszkád pontossága, ugyanazokon a kérdéseken,
egy adott fokon. Ha Δ pozitív, a ContextRAG a jobb.

- **X1 (a fő állítás) — a meredekség.** Egy egyenest illesztünk Δ-ra a log10(lapszám) függvényében.
  Ha az egyenes **lejt** (a 95 %-os konfidenciaintervallum felső széle is 0 alatt van), akkor a
  ContextRAG előnye a mérettel **fogy**. Ez a „megfordulás” mérése. (A konfidenciaintervallumról:
  `konfidenciaintervallum.md`.)
- **X2 — a ChatP&ID-vég.** A legkisebb fokon a ContextRAG **nem rosszabb** a kaszkádnál, ha a Δ
  intervallumának alsó széle ≥ −0,05. Ez a „nem-rosszabbsági” (non-inferiority) próba: nem azt
  kérdezi, hogy jobb-e, hanem hogy **legfeljebb 5 százalékponttal** marad-e el. Ha ez sem teljesül,
  akkor a publikált optimum már egy lapon sem áll.
- **X3 — a pontossági fordulópont.** Az a legkisebb fok, ahol a ContextRAG már biztosan rosszabb.
- **X4 — a költségi és késleltetési fordulópont.** Az a legkisebb fok, ahol a ContextRAG drágább,
  illetve lassabb (medián válaszidő).
- **X5 — a fal.** Hány lapnál nem fér bele többé a prompt a modell ablakába (922 000 token). A mért
  karakter/token arányból és a laponkénti karakterszámból számoljuk ki. Azt is megmondja, hogy egy
  100 és egy 1000 lapos lezárt üzem belefér-e.

**Az eredmény olvasása** előre rögzített:
- X2 és X1 is teljesül: az egy lapos optimum valódi, és a mérettel elkopik.
- X2 teljesül, X1 nem: a ContextRAG tartja a pontosságát, a megfordulást a költség (X4) és a fal
  (X5) hozza.
- X2 nem teljesül: a publikált optimum ezen a modellen és ezeken a kérdéseken egy lapon sem áll.
  A v2.1-en (EXP-0008) pontosan ez történt: −0,206 [−0,309; −0,118].

## Hogyan olvasd az ábrát

- **Vízszintes tengely:** a lapszám, logaritmikus skálán (2, 4, 10, 30, … 1000). Két függőleges
  szaggatott vonal jelöli a falat (X5) és az 1000 lapos üzemet („nem fér bele”).
- **Felső panel:** a pontosság (acc@120: helyes, és 120 másodpercen belül), hibasávval. Vastag vonal
  a ContextRAG és a kaszkád; vékony a kaszkád két szintje külön (Cypher, ügynök).
- **Alsó panel:** az átlagos költség kérdésenként, dollárban, logaritmikus skálán.
- **Szürke, üres jelölők:** a v2.1-es (EXP-0008) létra ugyanezekből a mérésekből, összevetésként.

Ha a két vastag vonal a felső panelen távolodik, és az alsón a ContextRAG vonala meredeken
emelkedik, az a dolgozat állítása képben.

## Pénz, egy mondatban

A becslés 2,74 dollár (a kaszkád 0,42, a ContextRAG 2,32). A felső határ 4,03 dollár, mert a
regisztrált futtatási keretből (26,87 dollár) ennyi maradt. A legnagyobb tétel egyetlen futás, a
ContextRAG 10 lapon (≈ 1,49 dollár), ezért előtte egy ellenőrzés kivetíti, belefér-e.
