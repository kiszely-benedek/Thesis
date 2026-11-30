# 8. fejezet adatai és ábrái — állapotfájl

Kiegészítő feladat (user, 2026-11-29). Az elsődleges az EXP-0009 P2 (identity arm), azt nem szakítja meg, nem
változtat rajta és a befagyasztott fájlokon. Külön állapotfájl, nem keverendő a P2-éval
(`docs/private/50-progress/p2-identity-allapot.md`).

**Indítás:** a user 2026-11-29 ~17:30Z-kor küldte, amíg a P2 szünetelt (vonatozik). Kérése: "ezt is tartsd észben
amikor szólok, hogy mehet újra" → az A rész a user "mehet"-jével indul, a P2 folytatásával együtt.

## Feladat (összefoglaló a user szövegéből)

Cél: ábrák + számfájl + rövid magyar chat-összefoglaló a 8. fejezethez. Szöveget nem írok, a Claude Docs
dokumentumot nem szerkesztem.

Közös szabályok:
- Csak meglévő futások fájljai: `data/runs/exp0009/` (p1c/runs, reports, questions, corpora, neo4jplant). A repo
  saját kódja (qa/cascade report és scoring, exp0008/exp0009 report), pontozást nem írok újra. Az acc@120, a
  bootstrap és a kaszkádillesztés pontosan úgy, mint az analysis.md-ben.
- Az A rész: modellhívás, Neo4j és üzemgenerálás nincs. Egyszerre egy könnyű folyamat fut. Ha a P2 Cypher-replayben
  van, megvárom (30 s Cypher-határidő).
- Minden számhoz forrásfájl, kitalált szám nincs, kétségnél kérdés.
- Ábrastílus a `docs/private/90-thesis/abrak/figbase.py` szerint: DejaVu Sans; INK #1a1a1a, BLUE #1f5fa8,
  GREY #666666, RED #b03a2e, LIGHT #e8f0f8; magyar feliratok, tizedesvessző, nincs cím az ábrán; PNG 200 dpi és
  SVG, matplotlib.
- Kimenet: `docs/private/90-thesis/abrak/ch8/` és egy újrafuttatható szkript, `abrak8.py`. A számok
  `docs/private/90-thesis/ch8-szamok.md`-be kerülnek, mindegyik forrással.

A rész (ingyenes):
1. (8.1) k (laphatár-átlépés) eloszlása a két méreten: megválaszolható fő kérdések, üzemenként 180,
   dev-old/dev-new/held-out, LOOP_ACTUATED_VALVE nélkül. Csoportok: k = 0, 1, 2, 3–5, 6–10, 11–20, 21+; a két
   méret egymás mellett.
2. (8.4) Üzemenkénti táblázat a `neo4jplant/*/ingest.json` és `corpora/*/ingest.json` fájlokból: lapok,
   csomópontok, élek, feloldási és betöltési idő, a feloldás P/R-je.
3. (8.5) Méretenként a kaszkád, a csak ügynök, a csak lekérdezés és a véletlen továbbadás:
   - acc@120, 95%-os kétlépcsős klaszter-bootstrap intervallummal;
   - költség kérdésenként; válaszidő medián és p90;
   - hány kérdés jutott tovább az ügynökhöz;
   - modellhívás kérdésenként (átlag, medián, max) a calls naplókból.
   Ábrák: (a) pontosság módszerenként és méretenként, hibasávval; (b) pontosság–költség sík (módszer = jelölő,
   méret = szín vagy kitöltés); (c) válaszidő dobozdiagram.
4. (8.6) Hőtérkép (kérdéscsalád × módszer, acc@120, a két méret összevonva); vonaldiagram (pontosság a
   k-csoportok szerint, módszerenként); listaválaszok P/R/F1 módszerenként a `rescore_*.json` fájlokból.
5. (8.8) A három leggyengébb családban 2-2 tipikus hibás válasz (kérdés, helyes válasz, rendszerválasz, melyik
   lépcső adta, egy mondat a hiba okáról); az öt X család táblázata A2 és B változattal (analysis.md); a
   pontozóellenőrzés összefoglalója (`audit/classification.md`).

B rész (csak a P2 lezárása és a demó DB visszaállítása után):
6. (8.4) Az EXP-0007-INFRA-2 (`data/runs/exp0007/run_infra_v2.sh`) megismétlése a v2.2-es H100g22p1 és H1000g22p1
   üzemen: tárhely, Neo4j-memória, az alkalmazás csúcsmemóriája, az üzemi réteg memóriabeli másolatának mérete,
   betöltési idő. Ingyenes, de törli az adatbázist; a végén vissza kell állítani a demó üzemet.
7. (8.7) Létra (P2L) X1/X2, 2, 4, 10 és 30 lapon: a tömörített teljes gráf a promptban a kaszkád ellen. FIZETŐS
   (becslés $2.74, plafon $4.11). Indítás előtt a becslés, a plafon és az egyenleg a chatbe, majd a user kifejezett
   igene. A PREREG_P2 nem fedi: előbb architect, ADR, user-jóváhagyás. Eredmény: X1–X5 sorok, és egy ábra a
   pontosságról és a költségről a lapszám függvényében, log tengellyel.

Commit csak kifejezett parancsra. A végén: chat-összefoglaló, majd `/log-progress`. Token-reset után megerősítés
nélkül folytatandó.

## Lépések

| # | Lépés | Állapot | Részlet |
|---|---|---|---|
| A1 | k-eloszlás (8.1) | — | |
| A2 | ingest-táblázat (8.4) | — | |
| A3 | módszerek összevetése + 3 ábra (8.5) | — | |
| A4 | hőtérkép, k-vonal, lista P/R/F1 (8.6) | — | |
| A5 | hibapéldák, X-táblázat, audit (8.8) | — | |
| B6 | INFRA-2 újramérés (8.4) | P2 után | |
| B7 | létra P2L (8.7) | P2 után + architect/ADR/igen + fizetés-igen | |

## Napló
- 2026-11-29 ~17:30Z: feladat rögzítve; indulás a user "mehet"-jére.
- 2026-11-29 18:57Z: a user "mehet tovább" → P2 újraindult, a ch8 A része elkezdve.
- 2026-11-29 ~19:05Z: `abrak8.py` megírva (két lépés: `szamol` a projekt .venv-vel → `ch8_adatok.json`, és ellenőrzi az analysis.json Q4/K1/K2/K3/Q5 számait; `rajzol` a rendszer Python 3.12-vel (matplotlib 3.10.6) → ábrák + a `ch8-szamok.md` generált táblái). A projekt .venv-jében nincs matplotlib; a uv.lock-hoz nem nyúltam. A horgonykereső nincs felépítve (nincs üzemgenerálás); a `szamol` ellenőrzi, hogy minden R-kérdés címkéje a futásokból jön.
- A `szamol` háttérben indul, amint a P2 CYP-p3V-d2 Cypher-replayje véget ér.
- 2026-11-29 ~19:40Z: a teljes `szamol` megállt: a P1c futások nyomában nincs terelési címke, a `cascade_v4_iso` kiértékeléséhez a horgonykereső kell, amely az üzem gráfját a memóriában újraépíti (generátor) — ezt az analysis.md is így csinálta. Ütközik a user "nem generál üzemet" szabályával → KÉRDÉS a usernek. Addig: `szamol-alap` kész (k-eloszlás T8.1 + ábra k-eloszlas.png/svg, üzemtábla T8.4, X-tábla T8.8), a generált táblák a ch8-szamok.md-ben. 200 R-kérdésnek nincs k-ja (UNANSWERABLE_TAG, NO_PATH, 100/méret), az ábra a k-val bírókat mutatja.
- 2026-11-29 ~19:50Z: user döntés: a horgonykereső-újraépítés (memóriabeli generálás, ~35–40 perc) a P2 UTÁN fut, a B résszel együtt. Addig kész: T8.1 (k-eloszlás + ábra), T8.4 (üzemtábla), T8.8 X-tábla és a pontozóellenőrzés összefoglalója a ch8-szamok.md-ben. Megjegyzés: a classification.md okai 22 (+1 határeset) sort adnak ki a 25-ből — a forrás nem sorolja be a maradék 2-t, ezt a ch8-szamok.md jelzi.
- KÖVETKEZŐ (P2END és demó-DB visszaállítás után): `.venv/Scripts/python docs/private/90-thesis/abrak/ch8/abrak8.py szamol` (alacsony prioritás nem kell már), majd `python .../abrak8.py rajzol`; ellenőrzés: Q4/K1/K2/K3/Q5 egyezik; utána hibapéldák (3 leggyengébb család × 2) kézzel a ch8-szamok.md-be; majd B6 (INFRA-2) és B7 (létra: architect+ADR+igen+költség-igen).
- 2026-11-29 ~20:00Z: user ELŐZETES ENGEDÉLY a B7-re (létra): "Megadom az engedélyt, mehet majd nyugodtan" — az architect terve és az ADR jóváhagyottnak vehető, és a fizetős futás indulhat a terv becslése ($2.74) és plafonja ($4.11) szerint. Indítás előtt a becslést, a plafont és az aktuális egyenleget akkor is ki kell írni a chatbe (nem kell várni). A $4.11 plafon fölé csak új engedéllyel. Sorrend: P2END + demó DB → A rész vége → B6 → B7.
- 2026-11-30 06:36Z: P2 KÉSZ, demó DB ellenőrizve → ch8 folytatódik. P2 cron törölve, ch8 cron (0468d51e, 2 óránként :43).
- 2026-11-30 06:54Z: teljes `szamol` elhasalt 36 perc után (calls.jsonl-ben `response: null` sor) → javítva; a `szamol` most a drága betöltés után előbb `ch8_nyers.json`-t ír, a folytatás `szamol-tovabb`-bal betöltés nélkül megy. Minden lépés kipróbálva egy H100 üzemen; az ábrák próbaadaton jók. Újraindítva ~07:45Z (háttér).
- B6 előkészítése: a régi `data/runs/exp0007/run_infra_v2.sh` EXP-0007-re drótozott (S7 futások, cache_s7, restore_d1000) → coder (Sonnet) írja az új `data/runs/exp0009/run_infra_v22.sh`-t (S9 futások, exp0009 loader, demó H1000g21p1 restore, kimenet `data/runs/exp0009/infra22/`); csak `--check`-et futtathat. Átnézés után indul, a `szamol` befejezése után.
- ~08:10Z: coder kész: `data/runs/exp0009/run_infra_v22.sh` (--check ok). Átnézve; egy javítás: a harness-replay a CYP-ágon az EXP-0009 saját corpora-gyökerét használja (arm_spec AR_CORPORA = cypcorp/plant_lines), hogy a promptok és a cache-kulcsok azonosak legyenek. A loader-részlet = load.load_a + neo4j_home (tárhelyméréshez). Futtatás: a `szamol` vége után, `NEO4J_DATABASE=neo4j sh data/runs/exp0009/run_infra_v22.sh` (háttérben), utána ellenőrizni: rep-ek csomópont/él száma = neo4jplant/<c>/ingest.json, replay_check identical, demó DB = H1000g21p1.
- 2026-11-30 07:44Z cron: a teljes `szamol` (2. próbálkozás) fut a háttérben; B6 szkript kész és átnézve, a `szamol` után indul.
- 2026-11-30 ~10:00Z: a 2. `szamol` futást a Claude Code memóriahiány miatt leállította. Átírva: üzemenként tölt (egyszerre egy üzem a memóriában), kész üzem → `abrak/ch8/nyers/<üzem>.json`, újraindításkor a késznél kihagyja. User engedélyével leválasztva (WMI, PID 23268) indítva, log: `abrak/ch8/szamol.log`. Ha megszakad: ugyanígy újraindítható (a kész üzemeket kihagyja).
- 2026-11-30 10:01Z cron: a leválasztott `szamol` 10:00:28Z-kor indult, fut (első üzem).
- 10:45Z: A rész számolás KÉSZ (Q4/K1/K2/K3/Q5 egyezik), ábrák kész (ch8/: k-eloszlas, pontossag-modszerek, pontossag-koltseg, valaszido, hoterkep-csaladok, pontossag-k). B6 indítva leválasztva (WMI PID 5976), log: data/runs/exp0009/logs/infra22_run.log, kimenet data/runs/exp0009/infra22/. Következő: hibapéldák (3 leggyengébb család × 2) kézzel a ch8-szamok.md-be.
- 10:47Z: hibapéldák (4 család × 2, holtverseny a 3. helyen) és megjegyzések a ch8-szamok.md-ben. A rész KÉSZ. B6 fut.
- 10:47Z: B7 előkészítés: architect (Opus) fut a háttérben: P2L terv/§12 átdolgozás, új ADR (0072?), PREREG_P2L sablon, coder-feladatlista. Pénz: a root ledger szerint a runs keretből $4.0313 maradt (< $4.11 plafon) — az architect jelzi, ha root-plafon emelés kell (az user-döntés).
- ~12:20Z: architect kész: `docs/private/40-design/exp0009-p2l-ladder.md`, ADR-0072 (accepted, user előzetes engedélye), `prereg/PREREG_P2L.template.md`, tanítójegyzet `docs/Notes/letra-contextrag-vs-kaszkad.md`; P2 design §12 kiegészítve. Plafon $4.03 (= a root runs ledger maradéka; becslés $2.74). Stádiumok P2LF/P2LB/P2LC/P2LX/P2LEND. ContextRAG csak 2/4/10 lapon (regisztrált), 30-on csak kaszkád. Coder-feladatok T19a–T19d (egyenként). Nyitott: P2 freeze-fájlok (E11.*, D11, P2.sha256) commitja kell a P2L kitöltése előtt — user-engedély kérdés.
- T19a coder fut (új fájlok, offline tesztek, Neo4j-hez nem nyúl, amíg a B6 fut).
- 11:10Z: user: 'commitolj, mehet minden' → commit b589084 (P2 freeze-fájlok + P2L terv/ADR-0072/sablon/jegyzet). A user engedélye kiterjed a P2L kódfeladatokra, PREREG_P2L-re és bemeneteire is (push nélkül).
- 11:18Z: T19a kész, commit 85f73f4 (21 p2l teszt zöld, E10/E11/P2 ok). Lelet: a befagyasztott sealed_set.require_test_corpus regexe nem fogadja a g22 létra-azonosítókat → architect-döntés kérve (javasolt: új p2l_sealed_set wrapper ugyanazokkal a függvényekkel/paraméterekkel, frozen fájl érintetlen). B6: H100g22p1 kész, H1000g22p1 betöltések futnak.
- 11:19Z: ADR-0072 módosítás (p2l_sealed_set wrapper, opció a) commit 0f3d739. T19b coder fut (wrapper + pénz + freeze). B6: H100g22p1 kész (AG replay identical; CYP replay cache_miss a 243. kérdésnél, rögzítve, nem hiba).
- 11:31Z: T19b kész, commit 1ffbbc7 (78 p2l teszt zöld; E10/E11/P2 ok). Megj.: a 11 futás saját plafonja összesen $4.1091 (kerekítés), a P2L ledger plafon $4.03 köt. T19c indul.
- 11:44Z cron: B6 fut (H1000g22p1 replay szakasz), T19c coder fut.
- 11:49Z: T19c kész, commit 3ea0103 (92 p2l teszt zöld; E10/E11/P2 ok; az ábra a rendszer-Pythonnal megy). T19d coder fut (shell launcher, smoke, README); a smoke-ot csak a B6 vége után futtathatja (infra22_run.log 'exit=' + nincs run_infra_v22 folyamat), utána a DB-ben csak H1000g21p1.
- 13:38Z: B6 KÉSZ (exit=0, infra22/report.md; demó DB = H1000g21p1 ellenőrizve). Összefoglaló a ch8-szamok.md-ben (M3 FAIL 50 soron, M1/M4/M6 FLAG jelezve). T19d coder fut, a smoke most indulhat.
- 13:44Z cron: T19d coder dolgozik (smoke a következő), B6 kész.
- 15:10Z körül: T19d kész, commit 33cc582 (129 p2l teszt zöld; smoke a coder szerint 0 fizetett hívással zöld, 9 kényszerített stop mind folytatható). p2l-plan megírva; PREREG_P2L.md kitöltve (code commit 33cc582, plan sha 6b535bd…, egyenleg $10.76) → commit 521451c. A végső smoke a 521451c-n fut leválasztva (WMI PID 23012), log: data/runs/exp0009/logs/p2l_smoke_run.log; utána SMOKE_P2L_PASSED → data/runs/exp0009/, majd chat: becslés $2.74, plafon $4.03, egyenleg $10.76, és indítás: WMI `bash.exe -l .../launch_p2l.sh`.
- Megj. a B6-hoz: a T19d coder pytestet futtatott a H1000g22p1 CYPDB-időmérés alatt (csak CPU) → az a sor kissé zavart lehet; a ch8-szamok.md-be beírandó.
- 15:13Z: smoke ZÖLD (SMOKE_P2L_PASSED = 521451c, bemásolva), readiness: ready. Chatbe kiírva: becslés $2.74, plafon $4.03, egyenleg $10.76. P2L launcher indítva leválasztva (WMI). Log: data/runs/exp0009/run_p2l.log. Resume: WMI bash.exe -l .../launch_p2l.sh --from <stage>. Fizetett futást ne ismételj.
- 15:41Z: user: a létra ábrája MAGYAR feliratos maradjon (a design §10 angolja felülírva); a p2l_summary.py 4 mypy-hibája lényegtelen, nem javítjuk.
- 15:44Z cron: P2L fut (P2LF, P2LB kész; P2LC: H1, H3 kész, H10 AG fut), nincs STOPPED; root runs ledger $23.0901/$26.87 (P2L eddig ≈$0.25).
- 16:26Z: B7 KÉSZ. P2L 16:18Z DONE, X1 PASS, X2 FAIL; költés $2.0228/$4.03; demó DB = H1000g21p1 ellenőrizve. EXP-0009 jegyzet + ch8-szamok 8.7 + abrak/ch8/letra.* kész. Hátra: chat-összefoglaló, commit-kérdés, /log-progress, cron törlés.
- 16:27Z: /log-progress kész (2026-W49.md, ALLAPOT.md, 00-index.md). ch8 cron (0468d51e) törölve. MINDEN KÉSZ; commit a user engedélyére vár.
