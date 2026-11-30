# Állapot — egy pillantásra

**Frissítve: 2026-11-30 (hétfő).**
Ezt az oldalt a `/log-progress` frissíti minden munkamenet végén. A részletek a heti naplóban vannak
(`50-progress/2026-W49.md`), a mérések a `30-experiments/`-ben, a döntések a `20-decisions/`-ben.

## Egy mondatban

Az EXP-0009 mindhárom szakasza lefutott. A P2 címkekeverés-ága szerint a címkeváltozatok 8 ponttal rontanak, a feloldók
ebből 3–4 pontot hoznak vissza, de a 3 pontos sávba nem (E4 nem teljesül). A létra (P2L) szerint a teljes gráf a
promptban már 2 lapon sem bizonyítottan jobb (X2 nem teljesül), és a méret növekedésével egyértelműen romlik (X1 teljesül).
A 8. fejezet ábrái és számai elkészültek.

## Fázisok

| # | Fázis | Állapot |
|---|---|---|
| 1–4b | v1: benchmark, tudásgráf, Q&A, fő kísérlet, egylapos vég | ✔ kész (EXP-0001, EXP-0002) |
| v2 | Valósághű generátor (ADR-0057/0058/0059) | ✔ kész: T0 `0ba680a` … T16 `917b4c3` |
| Kódátnézés | Minden lelet javítása (ADR-0065) | ✔ `60cc516`, `9011ade` (11-08, 11-10) |
| EXP-0008 | Tiszta v2 újramérés, öt-öt üzem skálánként | ✔ `6955036`, `e54546e`, `e54a495` (11-19) |
| 6b | Demó | ✔ v1 kész; v2 (ADR-0064) kész: `a39bdb1`, `5546d29`, `321fe3b` (11-21) |
| v2.2 | Kézikönyvi szabályokra épülő generátor és a V2T-B rendszer | ✔ `d8914f8` … `871aee5`, hangolás `91c1139` (11-23 – 11-25) |
| EXP-0009 | Lezárt mérés v2.2-es üzemeken, A2 és B, GLM-ág, audit | ✔ lefutott 11-27; befagyasztás `36d619f`, eltérés `b3b63a5`; eredmények `cfa839f`, `9728ae8` |
| EXP-0009 P2 | Címkekeverés (identity arm, E1–E4) | ✔ 11-30; ADR-0071; eredmény `c499c80` |
| EXP-0009 P2L | Létra (X1–X5) | ✔ lefutott 11-30; ADR-0072; regisztráció `521451c`; eredmény a jegyzetben, commitra vár |

## Feladatok (a legutóbbiak)

| Feladat | Mit csinál | Állapot | Commit | Dátum |
|---|---|---|---|---|
| v2.2 T6–T17 | Kézikönyvi szabályok, hálózatok, X-családok, elemzés | ✔ | `d8914f8` … `871aee5` | 11-23 – 11-24 |
| Gold-ellenőrzés | Független ellenőrzés: 14 296 kérdés, 0 eltérés | ✔ | `3a935dd` | 11-24 |
| B hangolás | Két kör, a második javítva | ✔ | `d499256`, `91c1139` | 11-25 |
| E10 + PREREG B | Befagyasztás a lezárt üzemek előtt | ✔ | `36d619f` | 11-25 |
| Eltérés | B feltáró ágként fut (G1-B bukott) | ✔ | `b3b63a5` | 11-25 |
| EXP-0009 | Teljes futás, P0–END ($19,58 + $3,51) | ✔ | `cfa839f` | 11-27 |
| Audit | 25 eltérés besorolva: 0 pontozóhiba | ✔ | `cfa839f` | 11-27 |
| Eredményjegyzet | `30-experiments/EXP-0009-v22-sealed.md` | ✔ | `9728ae8` | 11-27 |
| Szúrópróba | 48 kérdés + 500 leválasztási kérdés ellenőrizve | ✔ | `e3cd89b` | 11-27 |
| Leválasztási definíció | Négy olvasat: legfeljebb +15 pont a B-nek; a fő ok a hiányos lista | ✔ | ez a commit | 11-27 |
| P2 identity arm | E1–E3 teljesül, E4 nem; $3,26 | ✔ | `c499c80` | 11-30 |
| P2L kód (T19a–d) | Létra-launcher, pénz, jelentés, ábra | ✔ | `85f73f4` … `33cc582` | 11-30 |
| P2L futás | X1 teljesül, X2 nem; $2,02 | 🟡 lefutott, a jegyzet commitra vár | — | 11-30 |
| 8. fejezet adatai | 7 ábra + számfájl + INFRA újramérés | 🟡 kész, commitra vár | — | 11-30 |

## Ellenőrzőpontok

| Pont | Mi kell hozzá | Hol tartunk |
|---|---|---|
| EXP-0009 | Lefut, besorolva, commitolva | 🟢 kész |
| Szúrópróba | Nagyobb minta minden kérdéscsaládból a felhasználónak | 🟢 kész: 48 kérdés, 0 hibás helyes válasz; 500 leválasztási kérdés, 0 eltérés |
| Dolgozatterv | A felhasználó mintatervet küld, Claude segít | 🟡 a mintára vár |

## Mi vár rád

1. **Commit-engedély**: a 8. fejezet ábrái és számai, az INFRA-újramérés, a P2L eredményszakasza (a parancs a chatben).
2. **A következő fejlesztési és tesztelési döntések**, amelyeket említettél a dolgozat teljességéhez.
3. **Dolgozatterv-minta**, amikor kész vagy vele.

## Mit olvass el legközelebb

1. A P2 és a P2L eredménye a chatben (11-30).
2. A 8. fejezet számai: `docs/private/90-thesis/ch8-szamok.md` (a chatben összefoglalva).
3. A létra tanítójegyzete: `docs/Notes/letra-contextrag-vs-kaszkad.md`.
4. A tanulási térkép bevezetője: https://claude.ai/artifact/4B5CtZjxe677rbkqDNTV9b
