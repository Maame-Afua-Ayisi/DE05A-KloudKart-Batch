# Postmortem (REHEARSAL): a month reprocess killed in the middle of writing

- **Date:** 2026-12-13, 21:26–21:38 UTC
- **Type:** **REHEARSAL** of drill A ("job killed mid-write"), run with `tools/drills/drill_a_kill_mid_write.sh`.
  The instructor runs the real drill after submission; its postmortem will be added then. The same failure also
  happened for real at 3× volume (out-of-memory kill; postmortem `2026-12-13-oom-kill-3x-tuning.md`).
- **Severity (as if real):** low. No reader saw partial data. Recovery took about 5 minutes.
- **Target:** the published namespace `lake.kk`, month 2025-12 (the largest month: 6,785,351 events).
- **Evidence:** `work/evidence/drills/a_kill_mid_write/`: `state.md` (before and after the kill), `recovery.md`
  (every runbook step with its output), `rollback_rehearsal.md` (runbook §4 rehearsed), `killed_run.log`.

## What was done

`./kloudkart rebuild --month 2025-12` was started. The script watched the Spark UI until the events overwrite job had
finished at least one write task, then killed the Spark driver with `kill -9`: no shutdown hooks, no `finally`
blocks, as in a container restart or an out-of-memory kill.

## Timeline (UTC)

| Time | Event |
|---|---|
| 21:26:32 | State captured: `kk.events` at snapshot 8366391012417626834; 6,785,351 events in Dec 2025, all ids unique; 829 data files on disk |
| 21:27:17 | Month reprocess starts (`rebuild-20261213T212717-108a71`, RUNNING row) |
| 21:27:59 | **Driver killed** during the events overwrite job: 1 of 21 write tasks complete |
| 21:28:03 | After: `kk.events` and `kk.order_lines` on the same snapshots as before; Dec 2025 still 6,785,351 events, all unique; **832** data files on disk (3 written and never committed) |
| 21:28:50 | Runbook §1: no Java process; run log shows RUNNING with no end row → killed. Kernel log: no OOM entry at this time → killed from outside |
| 21:29 | §1 step 4: the last commits of events, order lines, promotion table and daily metrics are all from 20:00, before the run started → nothing published by the killed run |
| 21:29:44 | §2 step 2: run marked `ABANDONED` |
| 21:29:56 | §2 step 3: Spark's leaked scratch directory removed (508 MB of shuffle files + 46 MB) |
| 21:30:12 | §2 step 4 / §3: month re-run with `tools/reprocess_and_verify.sh` |
| 21:33:03 | Re-run SUCCEEDED (85.3 s job, 93.8 s wall). Dec 2025 events and order lines **identical row for row** to the state before the drill; **0 files of other months changed** (701 event files, 23 order-line files) |
| 21:34–21:38 | Runbook §4 rehearsed on `kk.order_lines`: roll back to the previous snapshot, `./kloudkart summaries`, undo, `./kloudkart summaries` again. Figures unchanged throughout (the two snapshots hold the same data) |

## Impact on Nana's numbers

- **None, and no reader could have seen a half-written result.** Iceberg publishes a write only when it commits a
  new snapshot, and the commit is the last step. The driver died before it, so every table kept pointing at its
  previous snapshot, shown from the tables' own history (`.snapshots`, `.refs`) before and after the kill. The
  month's row count and uniqueness were unchanged.
- **Left behind, invisible to readers:** 3 data files no snapshot references (from the one finished write task);
  one `RUNNING` row with no end row in `pipeline_runs`; 554 MB of Spark scratch files in the container's `/tmp`.
- **After recovery:** the month equals the state before the drill row for row.

## How it was detected

- The run printed no `SUCCEEDED` line, and its `pipeline_runs` row stayed `RUNNING`.
- Runbook §1 step 1: no Java process alive in the container, so the job was dead, not slow.
- No `FAILED` row and no out-of-memory entry in the kernel log: the process was killed from outside, not stopped
  by its own checks.

In an unattended run, the signal is the same `RUNNING` row with no process behind it. Nothing raises an alert;
someone has to look (see Contributing factors).

## What the runbook got right and wrong

**Right:**

- §1's decision table named the case at once: `RUNNING`, no process, no `FAILED` row → killed.
- §2's order (confirm no process, mark `ABANDONED`, remove scratch files, re-run) worked as written, from kill to
  verified data in **about 5 minutes**, 1.5 of them the re-run.
- §3's month re-run is idempotent: it replaces exactly the month, and the verifier proves no other month changed.

**Wrong, fixed during the rehearsal:**

- **How to find the live version.** After `rollback_to_snapshot`, the newest row in `.snapshots` is *not* the live
  version, because a rollback creates no snapshot. The check first written looked at the newest snapshot and would
  have reported the wrong version. §1 step 4 and §4 now read the `main` branch from `.refs`.
- **Tag retention was misstated.** It said every tag is kept for 10 years; `last-good` is kept for 90 days.

## Contributing factors

- **A killed process cannot clean up after itself.** Spark's shuffle and spill files stay in `/tmp` (554 MB here,
  21 GB in the real 3× kill, enough to make the next run fail for lack of disk), and the run log keeps a `RUNNING`
  row. Both need a manual step.
- **Unreferenced files can only be removed after a delay.** A running write's files look exactly like a dead
  write's, so Iceberg refuses to delete unreferenced files younger than 24 hours, and maintenance uses 72 hours.
- **No scheduler or alerting.** Jobs run by hand, so a dead job is found only when someone checks.

## Actions

| Action | Status |
|---|---|
| Runbook §1/§4: identify the live version from `.refs` (`main`), not from the newest snapshot | done |
| Runbook §4: tag retention corrected (`fc-*`/`cr-*` 10 years, `last-good` 90 days); §4 rehearsal linked | done |
| Runbook §2 step 3 (remove leaked scratch files) confirmed in practice | done; used again on the submission laptop on 2026-12-17 (6.7 GB removed after two runs stopped by hand) |
| The 3 unreferenced files are removed by `./kloudkart maintenance` once older than 72 hours | not verified: they were in the development machine's lake, which was not used after 2026-12-15. On the submission laptop (2026-12-20) the two runs stopped by hand left no true orphans: their files sat on dropped audit branches and were removed by snapshot expiry (runtime report §8) |
