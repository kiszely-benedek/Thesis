# Infrastructure cost report

Machine: AMD Ryzen 9 5900HX with Radeon Graphics (8 cores / 16 threads), 15.4 GiB RAM, Windows-11-10.0.26200-SP0, Python 3.12.10, plugged in
Code: commit c499c80e57909a761c86aac561b5639d358be6af (uncommitted changes)

## Self-checks

| Check | Result | Detail |
|---|---|---|
| M1 replay answers byte-identical to the source run | FLAG | 2 replays identical, but these fell back to the old run: cypher on H100g22p1 (S9-CYP-H100g22p1), cypher on H1000g22p1 (S9-CYP-H1000g22p1) |
| M2 clock resolution | PASS | every record has a clock step of at most 1e-06 s and every replay row was timed with perf_counter |
| M3 parts add up (db + graph API <= local; server <= client) | FAIL | INF22-CYPDB-H100g22p1: 50 rows |
| M4 repeat spread (max/min within x1.5) | FLAG | repeats disagree by more than x1.5: H100g22p1 ingest.resolve (x1.71), H100g22p1 ingest.load_nodes (x1.76), H100g22p1 ingest.load_relationships (x1.77), H100g22p1 ingest.load_verify (x1.79), H100g22p1 startup.neo4j_open_check (x1.59), H1000g22p1 startup.neo4j_open_check (x3.81) |
| M5 right corpus, right size | PASS | database counts equal the load plan and the load report in every repeat |
| M6 two size sources | FLAG | H100g22p1: the server's store.size.database metric is present in 1 of 3 repeats only | H100g22p1: the server's store.size.database metric differs from the bytes on disk by more than 10% in 1 of 1 repeats: it lags, so the bytes on disk are the figure and the metric is secondary | H1000g22p1: the server's store.size.database metric is present in 2 of 3 repeats only | H1000g22p1: the server's store.size.database metric differs from the bytes on disk by more than 10% in 2 of 2 repeats: it lags, so the bytes on disk are the figure and the metric is secondary |
| M7 zero spend | PASS | no replay allowed paid calls, total spend $0 |
| Old-run rows | FLAG | the replay missed the cache or differed from its source, so the original run's timings are shown instead: cypher on H100g22p1 (clock perf_counter; concurrency 4; no database split shown); cypher on H1000g22p1 (clock perf_counter; concurrency 4; no database split shown) |
| Database-only rows | FLAG | local compute of these rows is database time only (the recorded queries sent again plus the row formatting; no query-writing model call, no answer-prompt build, no answer parsing): cypher_db_only on H100g22p1, cypher_db_only on H1000g22p1. The model latency and token cost in the same row come from the source run. |

## I1 - corpus footprint (median, then min to max over the repeats)

| Quantity | H100g22p1 | H1000g22p1 |
|---|---|---|
| size: sheets | 110 | 921 |
| size: nodes | 8,320 | 78,339 |
| size: relationships | 28,187 | 267,426 |
| size: properties | 90,273 | 858,130 |
| ingest: generate | 6.61 s (6.55 s to 6.90 s) | 360.06 s (336.62 s to 365.44 s) |
| ingest: split | 0.1096 s (0.1034 s to 0.1150 s) | 1.29 s (1.21 s to 1.31 s) |
| ingest: localize | 0.0531 s (0.0528 s to 0.0692 s) | 1.83 s (1.77 s to 1.94 s) |
| ingest: resolve | 0.0633 s (0.0629 s to 0.1074 s) ! | 1.16 s (1.14 s to 1.29 s) |
| ingest: plan | 0.4609 s (0.4264 s to 0.4913 s) | 4.33 s (4.17 s to 4.34 s) |
| ingest: load_schema | 0.1370 s (0.1222 s to 0.1729 s) | 0.1453 s (0.1380 s to 0.1866 s) |
| ingest: load_nodes | 2.29 s (1.87 s to 3.30 s) ! | 6.50 s (6.22 s to 7.31 s) |
| ingest: load_relationships | 1.46 s (1.27 s to 2.25 s) ! | 14.69 s (12.95 s to 14.71 s) |
| ingest: load_verify | 0.4815 s (0.4603 s to 0.8243 s) ! | 2.11 s (2.08 s to 2.20 s) |
| ingest total (stages above) | 12.05 s (11.01 s to 13.75 s) | 392.20 s (366.61 s to 398.31 s) |
| store on disk (data + indexes) | 5.9 MiB (5.9 MiB to 5.9 MiB) | 47.7 MiB (47.7 MiB to 47.7 MiB) |
| transaction logs on disk (follow retention, not the corpus) | 3.0 MiB (3.0 MiB to 3.0 MiB) | 30.3 MiB (30.3 MiB to 30.3 MiB) |
| page cache needed (derived: disk x 1.2, Neo4j manual) | 7.1 MiB (7.1 MiB to 7.1 MiB) | 57.3 MiB (57.3 MiB to 57.3 MiB) |
| store size per server metric (secondary, may lag) | 0.0 MiB | 0.0 MiB (0.0 MiB to 0.0 MiB) |
| startup: rebuild | 7.75 s (6.80 s to 8.11 s) | 336.68 s (333.26 s to 339.31 s) |
| startup: graph_view | 0.0418 s (0.0413 s to 0.0422 s) | 0.4715 s (0.4665 s to 0.4778 s) |
| startup: tier_runs | 0.0009 s (0.0009 s to 0.0011 s) | 0.0010 s (0.0010 s to 0.0011 s) |
| startup: schema_text | 0.0001 s (0.0001 s to 0.0001 s) | 0.0001 s (0.0001 s to 0.0001 s) |
| startup: neo4j_open_check | 0.0550 s (0.0380 s to 0.0605 s) ! | 0.2615 s (0.1491 s to 0.5686 s) ! |
| startup: item_graph | 0.3781 s (0.3672 s to 0.4674 s) | 4.51 s (4.49 s to 4.74 s) |
| startup total | 8.20 s (7.29 s to 8.68 s) | 342.47 s (338.48 s to 344.44 s) |
| startup without rebuild (total - rebuild) | 0.4819 s (0.4480 s to 0.5647 s) | 5.22 s (5.13 s to 5.79 s) |
| ContextRAG prompt build | 0.7985 s (0.7823 s to 0.8201 s) | 7.97 s (7.90 s to 8.08 s) |
| app process peak after imports | 175.9 MiB (175.6 MiB to 176.4 MiB) | 175.9 MiB (175.8 MiB to 176.3 MiB) |
| app process peak at end of probe | 335.5 MiB (335.1 MiB to 335.6 MiB) | 1,611.3 MiB (1,607.1 MiB to 1,612.3 MiB) |
| Neo4j process resident memory | 1,178.5 MiB (1,178.0 MiB to 1,183.3 MiB) | 1,275.2 MiB (1,271.7 MiB to 1,279.4 MiB) |
| page cache in use (usage ratio x size) | 38.5 MiB (38.5 MiB to 38.5 MiB) | 80.7 MiB (80.7 MiB to 80.7 MiB) |
| graph view in memory (tracemalloc net) | 8.6 MiB | 81.6 MiB |
| plant graph in memory (tracemalloc net) | 23.9 MiB | 225.8 MiB |
| traced peak during both builds | 39.7 MiB | 372.0 MiB |

- H100g22p1: the server's store.size.database metric is present in 1 of 3 repeats only
- H100g22p1: the server's store.size.database metric differs from the bytes on disk by more than 10% in 1 of 1 repeats: it lags, so the bytes on disk are the figure and the metric is secondary
- H1000g22p1: the server's store.size.database metric is present in 2 of 3 repeats only
- H1000g22p1: the server's store.size.database metric differs from the bytes on disk by more than 10% in 2 of 2 repeats: it lags, so the bytes on disk are the figure and the metric is secondary

## I2 - local compute per strategy and corpus

| Strategy | Corpus | Basis | DB server | Graph in memory | Questions | Median | p90 | Max | Sum | DB client | DB server time | Graph API | Other | Local share of latency | Token $/question |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cypher_db_only (cypher_rag_lines) | H100g22p1 | db_replay | yes | no | 275 | 0.0455 s | 0.7136 s | 61.77 s | 747.95 s | 747.66 s | 67.96 s | 0.0000 s | 0.2857 s | 31.8% | $0.00067 |
| cypher_db_only (cypher_rag_lines) | H1000g22p1 | db_replay | yes | no | 275 | 0.1563 s | 60.58 s | 62.01 s | 2,481.45 s | 2,481.08 s | 102.31 s | 0.0000 s | 0.3651 s | 59.5% | $0.00070 |
| cypher (cypher_rag_lines) | H100g22p1 | old_run | yes | no | 275 | 0.0487 s | 0.9483 s | 62.47 s | 759.34 s | - | - | - | - | 32.1% | $0.00067 |
| agent (graph_agent_lines) | H100g22p1 | replay | no | yes | 275 | 0.0011 s | 0.0488 s | 0.1413 s | 4.36 s | 0.0000 s | 0.0000 s | 3.56 s | 0.7918 s | 0.1% | $0.00169 |
| cypher (cypher_rag_lines) | H1000g22p1 | old_run | yes | no | 275 | 0.0931 s | 60.43 s | 62.10 s | 2,440.17 s | - | - | - | - | 59.1% | $0.00070 |
| agent (graph_agent_lines) | H1000g22p1 | replay | no | yes | 275 | 0.0013 s | 0.3834 s | 1.97 s | 38.38 s | 0.0000 s | 0.0000 s | 37.16 s | 1.22 s | 1.0% | $0.00206 |

## I3 - growth

| Quantity | Corpora | From | To | Ratio |
|---|---|---|---|---|
| size: sheets | H100g22p1 to H1000g22p1 | 110 | 921 | x8.37 |
| size: nodes | H100g22p1 to H1000g22p1 | 8,320 | 78,339 | x9.42 |
| size: relationships | H100g22p1 to H1000g22p1 | 28,187 | 267,426 | x9.49 |
| size: properties | H100g22p1 to H1000g22p1 | 90,273 | 858,130 | x9.51 |
| ingest: generate | H100g22p1 to H1000g22p1 | 6.61 s | 360.06 s | x54.48 |
| ingest: split | H100g22p1 to H1000g22p1 | 0.1096 s | 1.29 s | x11.80 |
| ingest: localize | H100g22p1 to H1000g22p1 | 0.0531 s | 1.83 s | x34.47 |
| ingest: resolve | H100g22p1 to H1000g22p1 | 0.0633 s | 1.16 s | x18.41 |
| ingest: plan | H100g22p1 to H1000g22p1 | 0.4609 s | 4.33 s | x9.40 |
| ingest: load_schema | H100g22p1 to H1000g22p1 | 0.1370 s | 0.1453 s | x1.06 |
| ingest: load_nodes | H100g22p1 to H1000g22p1 | 2.29 s | 6.50 s | x2.84 |
| ingest: load_relationships | H100g22p1 to H1000g22p1 | 1.46 s | 14.69 s | x10.02 |
| ingest: load_verify | H100g22p1 to H1000g22p1 | 0.4815 s | 2.11 s | x4.38 |
| ingest total (stages above) | H100g22p1 to H1000g22p1 | 12.05 s | 392.20 s | x32.54 |
| store on disk (data + indexes) | H100g22p1 to H1000g22p1 | 5.9 MiB | 47.7 MiB | x8.03 |
| transaction logs on disk (follow retention, not the corpus) | H100g22p1 to H1000g22p1 | 3.0 MiB | 30.3 MiB | x10.03 |
| page cache needed (derived: disk x 1.2, Neo4j manual) | H100g22p1 to H1000g22p1 | 7.1 MiB | 57.3 MiB | x8.03 |
| store size per server metric (secondary, may lag) | H100g22p1 to H1000g22p1 | 0.0 MiB | 0.0 MiB | x1.00 |
| startup: rebuild | H100g22p1 to H1000g22p1 | 7.75 s | 336.68 s | x43.42 |
| startup: graph_view | H100g22p1 to H1000g22p1 | 0.0418 s | 0.4715 s | x11.27 |
| startup: tier_runs | H100g22p1 to H1000g22p1 | 0.0009 s | 0.0010 s | x1.07 |
| startup: schema_text | H100g22p1 to H1000g22p1 | 0.0001 s | 0.0001 s | x1.11 |
| startup: neo4j_open_check | H100g22p1 to H1000g22p1 | 0.0550 s | 0.2615 s | x4.76 |
| startup: item_graph | H100g22p1 to H1000g22p1 | 0.3781 s | 4.51 s | x11.92 |
| startup total | H100g22p1 to H1000g22p1 | 8.20 s | 342.47 s | x41.76 |
| startup without rebuild (total - rebuild) | H100g22p1 to H1000g22p1 | 0.4819 s | 5.22 s | x10.84 |
| ContextRAG prompt build | H100g22p1 to H1000g22p1 | 0.7985 s | 7.97 s | x9.98 |
| app process peak after imports | H100g22p1 to H1000g22p1 | 175.9 MiB | 175.9 MiB | x1.00 |
| app process peak at end of probe | H100g22p1 to H1000g22p1 | 335.5 MiB | 1,611.3 MiB | x4.80 |
| Neo4j process resident memory | H100g22p1 to H1000g22p1 | 1,178.5 MiB | 1,275.2 MiB | x1.08 |
| page cache in use (usage ratio x size) | H100g22p1 to H1000g22p1 | 38.5 MiB | 80.7 MiB | x2.09 |
| graph view in memory (tracemalloc net) | H100g22p1 to H1000g22p1 | 8.6 MiB | 81.6 MiB | x9.45 |
| plant graph in memory (tracemalloc net) | H100g22p1 to H1000g22p1 | 23.9 MiB | 225.8 MiB | x9.45 |
| traced peak during both builds | H100g22p1 to H1000g22p1 | 39.7 MiB | 372.0 MiB | x9.38 |
| agent.local_median_s | H100g22p1 to H1000g22p1 | 0.0011 s | 0.0013 s | x1.17 |
| agent.local_p90_s | H100g22p1 to H1000g22p1 | 0.0488 s | 0.3834 s | x7.86 |
| agent.local_sum_s | H100g22p1 to H1000g22p1 | 4.36 s | 38.38 s | x8.81 |
| agent.token_usd_per_question | H100g22p1 to H1000g22p1 | $0.00169 | $0.00206 | x1.21 |
| cypher.local_median_s | H100g22p1 to H1000g22p1 | 0.0487 s | 0.0931 s | x1.91 |
| cypher.local_p90_s | H100g22p1 to H1000g22p1 | 0.9483 s | 60.43 s | x63.73 |
| cypher.local_sum_s | H100g22p1 to H1000g22p1 | 759.34 s | 2,440.17 s | x3.21 |
| cypher.token_usd_per_question | H100g22p1 to H1000g22p1 | $0.00067 | $0.00070 | x1.06 |
| cypher_db_only.local_median_s | H100g22p1 to H1000g22p1 | 0.0455 s | 0.1563 s | x3.44 |
| cypher_db_only.local_p90_s | H100g22p1 to H1000g22p1 | 0.7136 s | 60.58 s | x84.88 |
| cypher_db_only.local_sum_s | H100g22p1 to H1000g22p1 | 747.95 s | 2,481.45 s | x3.32 |
| cypher_db_only.token_usd_per_question | H100g22p1 to H1000g22p1 | $0.00067 | $0.00070 | x1.06 |
