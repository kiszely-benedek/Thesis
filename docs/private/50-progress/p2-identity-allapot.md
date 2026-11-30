# EXP-0009 P2 identity arm — állapotfájl

Feladat (user, 2026-11-28): EXP-0009 P2, csak az identity arm (E1–E4); a létra (X1/X2) később, külön futtatható.
Plafon: 8 $ (P2 ledger hard cap). Gate-nél megállás és kérdés. Commit: terv, ADR, kódfeladatok, PREREG_P2 és bemenetei — push nélkül.
User 2026-11-28 este: "minden engedélyt megkapsz, fuss" — alszik, gép töltőn.

## Folytatás (session limit után)
1. Olvasd el ezt a fájlt, `data/runs/exp0009/state/` P2 markereit és `data/runs/exp0009/run_p2.log`-ot.
2. Fut-e a launcher? (`ps -ef | grep run_p2` / tasklist). Ha fut: ne indíts másodikat.
3. Fizetett futást ne ismételj; `sh data/runs/exp0009/launch_p2.sh --from <stage>`.

## Lépések

| # | Lépés | Állapot | Részlet |
|---|---|---|---|
| 0 | catchup, állapotfájl, cron | kész | 2026-11-28 |
| 1 | architect: terv igazítása identity-only, ADR-0071 | kész | commit 1a5c347 |
| 2 | coder T18a (free path, identity) | kész | commit cf79dc0; 25 P2 teszt zöld, frozen kód v2.2-n nem dobott hibát |
| 3 | coder T18b (money, freeze, report) | kész | commit 0c3ed33; 54 teszt zöld; lassú reprodukciós teszt (EXP-0008 claim rows) háttérben fut 22:01 óta, kimenet /tmp/slow2.txt, újrafuttatás: `P2_SLOW=1 uv run pytest tests/qa/exp0009/test_p2_report.py -k reproduces` |
| 4 | coder T18c (shell launcher, smoke) | kész | commit 2f8c707; smoke 0 fizetett hívás, 8 kényszerített stop OK |
| 5 | p2-plan, PREREG_P2, smoke, commit, freeze | kész (freeze a P2F-ben) | plan_p2.json + PREREG_P2 commitolva (lásd napló); smoke 2f8c707-en fut, log: scratchpad/smoke_2f8c707.log; utána SMOKE_P2_PASSED → data/runs/exp0009/, majd launch |
| 6 | launcher: P2F P2B P2D P2E P2END | kész (2026-11-30 06:36Z) | indítva 2026-11-29 02:04 UTC (03:04 helyi), WMI PID 6184; log: data/runs/exp0009/run_p2.log; resume: WMI-vel `bash.exe -l .../launch_p2.sh --from <stage>` (README_P2.md) |
| 7 | demó DB H1000g21p1 ellenőrzés | kész | store_probe: ('H1000g21p1',); logs/demo_load.json |
| 8 | eredmény chatbe + EXP-0009 jegyzet + /log-progress | jegyzet kész, chat most; /log-progress a ch8 után | EXP-0009-v22-sealed.md "Stage P2: identity arm" |

## Költés
- P2 ledger: $3.2581 (2026-11-30 05:28Z, P2E kész)

## Napló
- 2026-11-28: catchup kész. Következő szabad ADR: 0071.
- 2026-11-28: user: "vedd úgy hogy elfogadtam az adrt" → ADR-0071 accepted (user, 2026-11-28), egészében.
- Cap aritmetika (ADR-0071): becslés $3.42 (P2D 0.28 + P2E 3.14); plafonok P2D $0.50, P2E $4.71; tartalék $2.79; worst case $7.78 < $8. Mennyezet emelése: `raise-ceiling` → state/p2_ceilings.json, max össz $8.
- Figyelem: futás alatt ne változzon src/ ebben a checkoutban (P2 megáll a következő szakasz elején).
- 2026-11-28 22:28 cron-ellenőrzés: T18c coder fut, lassú reprodukciós teszt fut; launcher még nem indult.
- 2026-11-29 00:28 cron-ellenőrzés: T18c coder fut (launcher szkriptek elkészültek, smoke folyamatban); lassú reprodukciós teszt még fut (22:01 óta); launcher még nem indult.
- 2026-11-29 02:0x: p2-plan kész (5 V korpusz, headline 180); PREREG_P2.md kitöltve (code commit 2f8c707); balance $14.02. Smoke indítva 2f8c707-en (háttér).
- 2026-11-29: lassú reprodukciós teszt PASSED (1 passed, 4 h 08 min): az identity_report pontosan visszaadja az EXP-0008 E1–E4 sorait.
- 2026-11-29 02:28 cron: smoke fut (P1 smoke P1c szakaszban); launcher még nem indult.
- 2026-11-29: commitok: PREREG_P2+plan 1bf2b71; smoke 2f8c707-en exit 0 (P2 ledger fake $0.0096, 0 valódi hívás); SMOKE_P2_PASSED (1bf2b71) bemásolva data/runs/exp0009/-be (untracked, nem frozen path). Launcher indítva 02:04Z.
- 2026-11-29 ~02:15Z: P2F [infrastructure] stop: test_p2_smoke fixture copied real prereg (plan_p2.json) → FileExistsError. Javítva: cd5e19f (csak teszt), PREREG_P2 amendment 7e7c9f4 (code commit → cd5e19f). P2F_readiness.ok törölve, readiness kézzel: ready. Újraindítva --from P2F (WMI PID 19156).
- 2026-11-29 02:10Z: P2F DONE (readiness, tesztek 111 zöld, tau+E10, estimate, balance, E11 freeze: E11.commit=7e7c9f4a). P2B fut.
- 2026-11-29 02:47Z: P2B DONE (5 V korpusz, I0 gate pass mind; 5 forrás 235/180). P2D fut (fizetős, kicsi).
- 2026-11-29 03:28Z cron: P2D fut, H1000g22p1V D4 kész (parse 0.0), p2V D4 fut. Nincs stop.
- 04:03Z: a háttér-figyelőt a Claude Code memóriahiány miatt leállította (nem a launchert). Nem indítom újra; a kétórás cron ellenőriz.
- 2026-11-29 05:28Z cron: P2D 4/5 D4 kész (parse 0.0 mind), p5V D4 fut. Nincs stop.
- 2026-11-29 05:58Z: P2E [infrastructure] stop: Neo4j nem futott (ServiceUnavailable, 11-27 óta leállva). 07:29Z Neo4j elindítva: WMI `neo4j.bat console` JAVA_HOME=zulu21 runtime-mal, log scratchpad/neo4j_console.log (licencet NEM fogadtam el; Enterprise licenc-figyelmeztetés, de Started). Launcher újraindítva --from P2E (PID 8772). P2D DONE 05:52Z; P2 ledger ekkor $0.2102.
- 2026-11-29 ~07:58Z: SZÁNDÉKOS SZÜNET (user: le kell jönnie a töltőről). Launcher folyamatfa leállítva az E2E-CYP-H1000g22p1V-d0 (DONE, fizetett) utáni replay közben. Folytatás: WMI `bash.exe -l .../launch_p2.sh --from P2E` — a .complete futás kimarad, a replay újrafut (ingyenes). Neo4j fut tovább. Ledger: lásd spent.
- 2026-11-29: user: "mehet tovább" → szünet vége, launcher újraindítva --from P2E (WMI PID 21584), hálózati tápon, Neo4j fut.
- 2026-11-29 09:28Z cron: launcher fut (PID 21584), nincs STOPPED. p1V kész: CYP-d0, AG-d0, CYP-d2 (replay mind identical); AG-d2 fut. P2 ledger $0.6844 / $8.00.
- 2026-11-29 10:28Z: p1V mind a 6 E2E futás DONE (AG-d4 10:26Z), a replayek identical; következik az AG-d4 replay, majd az e2e guard. Ledger $0.9912.
- 2026-11-29 11:28Z cron: launcher fut, nincs STOPPED. e2e guard p1V után átment (vetített $3.12 a többi üzemre, P2E plafonból maradt $3.93). p2V: CYP-d0 DONE 11:14Z. Ledger $0.9965.
- 2026-11-29 13:28Z cron: launcher fut, nincs STOPPED. p2V: d0 és d2 mindkét karja DONE (replay identical), CYP-d4 fut 13:24Z óta. Ledger $1.2827.
- 2026-11-29 15:28Z cron: launcher fut, nincs STOPPED. p2V kész (6/6); p3V: CYP-d0, AG-d0 DONE. Ledger $1.6876.
- 2026-11-29 ~16:05Z: SZÁNDÉKOS SZÜNET (user: vonatozik, ~2.5 óra). A futó fizetett E2E-CYP-H1000g22p3V-d2 DONE-ja után a launcher folyamatfa leállítva. A cron NE indítsa újra, amíg a user nem szól ('mehet'). Folytatás: WMI `bash.exe -l .../launch_p2.sh --from P2E`.
- 2026-11-29 16:05Z: E2E-CYP-H1000g22p3V-d2 DONE (.complete megvan), utána launcher fa leállítva (taskkill /T 21584); nem fut launcher. SZÜNET a user 'mehet'-jéig. Ledger $1.6943. Neo4j fut tovább.
- 2026-11-29 17:28Z cron: szándékos szünet (user vonatozik), nem indítottam újra; várok a user 'mehet'-jére.
- 2026-11-29 ~17:30Z: a user kiegészítő feladatot adott (8. fejezet adatai és ábrái), külön állapotfájl: docs/private/50-progress/ch8-adatok-allapot.md. A user 'mehet'-jére a P2 (--from P2E) mellett annak A része is indul (ingyenes, könnyű; a Cypher-replayekre figyelni).
- 2026-11-29 18:57Z: user: 'mehet tovább' → szünet vége, launcher újraindítva --from P2E (WMI PID 19488), hálózati tápon, Neo4j fut. A ch8 A része is indul.
- 2026-11-29 19:41Z cron: launcher fut (PID 19488), nincs STOPPED. p3V: d0, d2 kész (replay identical), d4 betöltés fut. Ledger $1.8443.
- 2026-11-29 ~20:00Z: user jó éjt, "csak csináld". P2END után NE töröld még a cron jobot: utána jön a ch8 kiegészítő feladat (docs/private/50-progress/ch8-adatok-allapot.md: A vége, B6, B7 — B7-re előzetes engedély van). A cron jobot csak akkor töröld, ha a ch8 feladat is kész (vagy cseréld egy ch8-ra szóló cronra). Háttérfigyelő (P2END.done / STOPPED) indítva.
- 2026-11-29 21:04Z: a P2END-háttérfigyelőt a Claude Code memóriahiány miatt leállította (szabad RAM ~1,6 GB a p4V betöltése közben); nem indítom újra. A launcher fut, p3V kész (6/6, replay identical), p4V d0 betöltés. A kétórás cron figyel tovább.
- 2026-11-29 21:28Z cron: launcher fut, nincs STOPPED. p4V: CYP-d0 DONE 21:23Z, replay fut. Ledger $2.1438.
- 2026-11-29 23:28Z cron: launcher fut, nincs STOPPED. p4V: d0, d2 kész (replay identical), d4 betöltés. Ledger $2.5412.
- 2026-11-30 01:28Z cron: launcher fut, nincs STOPPED. p4V kész (6/6); p5V: CYP-d0 DONE (replay identical), AG-d0 fut. Ledger $2.7276.
- 2026-11-30 03:28Z cron: launcher fut, nincs STOPPED. p5V: d0, d2 kész, CYP-d4 DONE 03:18Z (replay fut), utána AG-d4, majd P2END. Ledger $3.0898.
- 2026-11-30 05:28Z cron: P2E DONE 03:52Z (mind a 30 E2E futás kész, minden replay identical). P2END fut: records ok 03:54Z; identity-report fut 03:54Z óta (lassú: a T18b reprodukciós teszt is 4 h volt). Ledger $3.2581. Nincs STOPPED.
- 2026-11-30 06:36Z: P2 KÉSZ. E1 PASS, E2 PASS, E3 PASS, E4 (D2, D4) FAIL. Ledger $3.2581/$8.00. Demó DB H1000g21p1 ellenőrizve. P2 cron (2ef6062c) törölve, helyette ch8 cron (0468d51e).
