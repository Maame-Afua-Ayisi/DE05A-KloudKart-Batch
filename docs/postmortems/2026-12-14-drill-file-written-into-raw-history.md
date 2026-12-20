# Postmortem: the drill-B rehearsal wrote a file into the raw exports

- **Date:** found 2026-12-14 07:45 UTC; the file existed from 2026-12-13 21:40:15 to 2026-12-14 07:46
- **Severity:** medium as a breach of the lab's first rule ("The raw exports are evidence. Never modify, move or
  delete anything the generator wrote"). **No data impact:** no generator file was changed, and no published table
  was written while the extra file existed.
- **Type:** real incident, caused by my own drill tooling.
- **Evidence:**
  - `pipeline_runs` rows `rebuild-20261214T074406-a3c444` and `rebuild-20261214T074525-45483a` (FAILED, contract);
  - `work/evidence/final/timings.jsonl` (the failed `full_after_reorder_cold` entry at 75.7 s);
  - `work/evidence/drills/b_column_changed/run3_after_symlink_fix/` (the corrected drill);
  - `tools/drills/drill_b_column_changed.sh` (the fix).

## Summary

The drill-B rehearsal (postmortem `2026-12-13-drill-b-column-changed.md`) needed a "new export" with a renamed
column. To keep the raw exports untouched, the script built its own data root, `/home/jovyan/data/drill_b`, made of
symlinks to the history's folders plus one new arrival folder, `ingest_date=2026-10-03`.

But **`ingest_date=2026-10-03` already exists in the history** (late arrivals for September land in
2026-10-01..03). The script first symlinked every history folder, including that one. It then created the "new"
folder with `exist_ok=True`, which silently accepted the symlink, and wrote its test file **through the symlink into
the generator's folder**.

The next morning's full rebuild read the real history, found the file, and stopped:

```
SCHEMA CONTRACT BROKEN for click_platform: …/history/clickstream/ingest_date=2026-10-03/part-00000-v2.parquet:
column 'event_type' (string) is missing; new column(s) ['event_name'] present - renamed? … Nothing was written.
```

## Timeline (UTC)

| Time | Event |
|---|---|
| 12-13 14:37:24 | Generator finishes the history: 9,255 Parquet files + 2 CSV files; the generator's last write |
| 12-13 ~21:38 | Drill-B rehearsal 1 writes `part-00000-v2.parquet` through the symlink into `history/…/ingest_date=2026-10-03/` |
| 12-13 21:40 | My clean-up before rehearsal 2 deletes that file, again through the symlink (my own file; the generator's file there is `part-00000.parquet`) |
| 12-13 21:40:15 | Rehearsal 2 writes the file again, the same way |
| 12-13 21:41:39 | Dec 2025 regression reprocess: SUCCEEDED, verified identical. It does not list the 2026-10-03 folder |
| 12-13 21:44 | Drill folder removed. Its symlinks went, the file written through one stayed. My check ("9,258 files before and after") was taken *after* the write, so it could not show the extra file |
| 12-14 07:44 | Machine restarted overnight; Docker restarted; the cold run of the re-timing starts |
| 12-14 07:45 | Cold run stops on the contract after 75.7 s; nothing written. Warm1 (already launched) stops the same way |
| 12-14 07:45 | Runner stopped; orphaned warm1 allowed to fail on its own (no RUNNING row left behind) |
| 12-14 07:46 | Check: clickstream 9,230 files (9,229 generated); every generator file last written 14:37:24; the extra file is mine (21:40:15, my name). Deleted it (after checking its timestamp in the same command). Back to 9,229 |
| 12-14 07:46–07:47 | Drill script fixed; drill re-run; raw history counted from outside the drill: 9,257 files before and after, none newer than generation; drill folder removed |
| 12-14 07:47 | Re-timing restarted |

## Impact

- **Raw exports:** one foreign file existed in a generator folder for about 10 hours. No generator file was
  modified, moved or deleted: all 9,257 still have their generation timestamp. The folder's own timestamp changed
  (adding and removing a file updates it). It cannot be put back without touching the folder again, so it is
  recorded here instead.
- **Published tables:** none affected. The only runs that saw the file were stopped by the schema contract before
  any write. This depended on yesterday's fix that moved every check before the first write: without it, the
  reference tables would have been rewritten.
- **Time:** about 5 minutes of re-timing lost.

## Root cause

- The drill reused a **real folder name** for its "new" arrival, and the overlay of symlinks made "my folder" and
  "the generator's folder" the same path.
- `os.makedirs(..., exist_ok=True)` hid the collision: it treats "already exists" as success.
- My verification counted files **after** the risky step, so before and after were equally wrong.

## What went well

- **The schema contract caught it at once**, on a real run, with a message that named the file, the column and the
  likely cause.
- "Nothing was written" was true. That is the drill-B fix of the evening before, now proven by a real event.
- The generator's file timestamps made it possible to prove exactly what was mine.

## Actions

| Action | Status |
|---|---|
| Drill script: the new arrival uses a folder name the history does not have (2026-10-06, inside September's late window); it refuses if that name exists in the raw history, if the drill folder already exists, or if the real path of the file is outside the drill folder | done |
| Verify the raw history *from outside* any drill, before and after, by count and by "nothing newer than generation" | done, and rehearsed (`work/evidence/drills/b_column_changed/run3_after_symlink_fix/`) |
| Never use `exist_ok=True` when creating a folder that must be new | done in the drill script |
| Drill-B postmortem: its "generator files untouched" statement was wrong at the time; corrected with a pointer here | done |
