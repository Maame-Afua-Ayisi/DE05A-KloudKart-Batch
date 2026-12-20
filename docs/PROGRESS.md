# Progress tracker: Lab 05A (cohort_1)

Status: ✅ done · 🔄 in progress · ⏳ not started · ⚠️ done with a caveat

| # | Work item | Status | Evidence / notes |
|---|---|---|---|
| 1 | Review learning path, brief, rubric, resources | ✅ | `templates.md` arrived later; on 12-16 the findings, memo, ADRs, improvement and runtime report were restructured to its headings |
| 2 | Environment: pinned limits, history server, `.env` uncommitted | ⚠️ | Pinned image unreachable (quay.io blocked); equivalent image built, same limits verified |
| 3 | Generate history (scale 1.0) + extra scales for baseline and 3× | ✅ | `work/evidence/generation/`. The generator's maximum scale is 2.0, so 3× = history + scale 2.0 stacked |
| 4 | Diagnose every raw row | ✅ | `work/evidence/diagnosis/history.json` |
| 5 | `data_findings.md`: ranked findings, impact, reconciliation, decoys | ✅ | Impact waterfall validated against the analyst's own CSV |
| 6 | Pandas baseline: failure, peak memory, largest surviving scale | ✅ | `work/evidence/baseline/` |
| 7 | Single-machine alternative, actually run | ✅ | `work/alternative/`; identical results for all 74 promotions |
| 8 | Spark + Iceberg pipeline: full, month, promo table, corrections | ✅ | `./kloudkart …`; 21 unit tests (13 at first; the later rows added the rest) |
| 9 | Month reprocess verified identical, nothing else touched | ✅ | `work/evidence/month_reprocess/` (4 months) |
| 10 | Change requests CR-1 (reason) and CR-2 (partition evolution), no history rewrite | ✅ | ADR-002 (CR-2) and ADR-003 (CR-1); one maintenance mistake documented in ADR-002 |
| 11 | Layout experiments (partitioning, codec, small files, compaction) | ✅ | ADR-002, `work/evidence/layout/` |
| 12 | Tuning loop, one change at a time, with stage reports | ✅ | `work/evidence/tuning/` (T0–T7, including failed attempts) |
| 13 | Final measurements: full and month, 1 cold + 3 warm | ✅ | **Submission laptop, 17 Dec (headline):** full 919.5 s median warm (cold 1,024.8 s, worst 1,156.3 s), month 128.9 s median warm (cold 150.9 s), `work/evidence/local/final/`. Development machine: `work/evidence/final/`: full 593 s median warm, month 95.9 s; re-timed on current code 12-14: full 521.2 s median warm (cold 633.0 s), month 105.4 s median warm (cold 118.7 s; 215.9 s on the first run after a host restart); with the partial promotion refresh (394f5dc) month 80.3 s median warm, cold 85.6 s; with write-audit-publish: full 492.2 s and month 72.9 s median in back-to-back A/Bs against the old code (617.0 / 82.4 s); timing sets full cold 498.3 s, month 81.0 s median warm |
| 14 | 3× volume: Spark and the single-machine alternative | ⚠️ | **Submission laptop, 20 Dec:** full rebuild 7,293.9 s (2 h 2 min, cold, all rows reconciled, de-duplication memory-bound); month stopped unfinished after > 209 s. Development machine: measured; **rebuild misses at 3×** (1,762 s, single run); month missed at 220.8 s, then 160.3 / 188.9 s (warm / after restart) with the partial promotion refresh, and **136.4 / 138.7 s with write-audit-publish: holds**. 3× rebuild re-measured 12-15 with write-audit-publish: **1,668.1 s cold, still misses** (estimate had been 1,510 s). Alternative OOM at 2 GiB, 158 s at 6 GiB, 0 differences. T8 tuning attempt OOM-killed (real incident) |
| 15 | Skew evidence and ADR-004 | ✅ | `work/evidence/skew/` (3 runs); AQE cannot see the hot-key skew in compressed bytes; broadcast 2.5–3.7× faster |
| 16 | Maintenance job run, with before/after effect | ✅ | `work/evidence/maintenance/`; on the submission laptop 2026-12-20: 19.2 GiB freed, `events` 22 → 5 snapshots, live tables and tags unchanged (runtime report §8) |
| 17 | Drill rehearsals (killed write; changed column) + postmortems | ✅ | Both rehearsed on `kk`; drill B found and fixed a defect (writes before checks). Plus 3 real incidents (disk full; OOM kill; the drill-B script wrote a test file into the raw history through a symlink, found 12-14 by the contract, removed, script fixed). The instructor runs the drills after submission |
| 18 | ADRs (7 written, merged into 5 on 12-16 to follow the shared template) | ✅ | `decisions/ADR-001` … `ADR-005` |
| 19 | `runtime_report.md` | ✅ | |
| 20 | Memo to Nana | ✅ | `client_memo.md` (one page, no tool names; answers the cluster question at 1× and 3×) |
| 21 | Improvement beyond the brief | ✅ | `improvement.md`: 90-day query 1.517 s → 0.086 s, 244 MiB → 33 KiB, identical |
| 22 | Runbook | ✅ | `runbooks/recovery.md`, corrected after the drills and the OOM incident (§0, §1, §2, §4) |
| 23 | Month reprocess refreshes only affected promotions | ✅ | `promo.refresh` (MERGE of 8/74 rows for 2025-12, full-refresh fallbacks on reference or multi-commit changes); 0 differences from a full build at 1× and 3× (`work/evidence/promo_refresh/`); 16 unit tests pass; ADR-005 addendum |
| 24 | Write-audit-publish replaces the preflight scan | ✅ | ADR-003; events/order lines staged on an `audit_*` branch, audited and reconciled, then `fast_forward`; identical output at 1× (full and month) and 3× (month); A/B: full 617.0 → 492.2 s, month 82.4 → 72.9 s at 1×, 169.7 → 136.4 s at 3×; kill-before-publish checked; 21 unit tests pass; real incident: disk full during the A/B (postmortem) |

## Open items (outside this lab's time frame or not verifiable here)

- The instructor's drills: run after submission; their postmortems will be added within a day of each.
- 3 unreferenced files from drill A: in the development machine's lake, not used after 2026-12-15; removal not
  verified there.
