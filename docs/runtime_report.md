# Rebuild and reprocess time report: Kloud Kart curated history

## Target

From the brief, measured inside the provided containers with their pinned limits (4 CPUs and 6 GB for Spark; 2 CPUs
and 2 GB for the Pandas baseline):

- **Full rebuild** of the curated history from the raw exports: **under 20 minutes** (1,200 s).
- **One month reprocessed** on its own, without touching the others: **under 3 minutes** (180 s).
- Both answered at today's volume (1×) and at triple it (3×), with the Pandas baseline's failure, a single-machine
  alternative, tuning and file-layout experiments measured alongside.

## Method

- **Hardware / container spec.** See the table and note below; every figure in this report states its limits.
- **Two machines, same container limits.** The **headline 1× figures come from the submission laptop**, re-timed on
  16–17 Dec with the final code (§3.0). Everything else (the Pandas baseline, the single-machine alternative, the
  tuning steps, the A/B pairs, the layout experiments and all 3× runs) was measured earlier on the **development
  machine** and is labelled so. The laptop runs the same work 1.6–1.7× slower (§3.0), so 3× figures for the laptop
  are estimates scaled from the development machine, not measurements.
- **What was timed, from which event to which event.** Wall clock of `./kloudkart …`, from `spark-submit` start to
  process exit, unless marked "job": `pipeline_runs.seconds`, from the job's start inside Spark to its SUCCEEDED
  row, which excludes JVM start-up. Pandas and the single-machine alternative: container start to exit, measured
  from outside by `tools/measure_container.py`.
- **Runs, warm or cold, and which figure is reported.** The learning path's method: 1 cold run (Spark container
  restarted and the OS page cache dropped first) plus 3 warm runs back to back, nothing else running; the **median
  of the warm runs** is the headline figure and **Worst** is the slowest of all runs, cold included. Code changes
  were measured as **A/B pairs**, old and new code alternately back to back, because sets taken hours apart differ
  by up to 20% for the same work. 3× runs are single runs (about 30 minutes each on the development machine, 2 hours on the laptop, and up to
  29 GB of disk). With
  3–4 runs per scenario no p95 can be estimated, so the p95 column is "—". Tuning changed one setting per run and
  kept failed attempts.
- **How to reproduce.** `tools/final_runs.sh full` and `tools/final_runs.sh month 2025-12` (1 cold + 3 warm, with
  stage reports from the history server via `tools/stage_report.py`); `tools/ab_wap.sh` for A/B pairs;
  `tools/tune_run.sh <label> "k=v;…"` for one tuning step; `tools/measure_container.py --service pandas` for the
  baseline; `KK_DATA_ROOT=history,scale_2.0` for 3×. Results land in `work/evidence/<topic>/`, timings in each
  folder's `timings.jsonl`.

| | Spark | Pandas "laptop" |
|---|---|---|
| Container limits (verified with `docker inspect`) | 4 CPUs (NanoCpus 4e9), 6 GiB memory = memory+swap (no swap), shm 1 GiB | 2 CPUs, 2 GiB, no swap |
| Software | Spark 4.1.2 local[*], Java 21, Iceberg 1.11.0 runtime, Hadoop catalog `lake` | substitute image (Pandas measurements): pandas 3.0.6, pyarrow 23.0.1, numpy 2.5.5; pinned image: pandas 2.2.3, pyarrow 24.0.0, numpy 2.4.6 |
| Image, development machine | `kk-pyspark:4.1.2`, built from `docker/Dockerfile`: the pinned quay.io image could not be pulled there. Same limits, same compose file | same image |
| Image, submission laptop | the pinned `quay.io/jupyter/pyspark-notebook:2026-07-13` (`work/evidence/local/final/image.txt`; the Spark log shows its Ubuntu build of Java 21.0.11) | not re-run |
| Host, development machine | Linux, 15 GiB RAM, local SSD; one experiment at a time | |
| Host, submission laptop | Windows, Docker Desktop on WSL2 (kernel 6.18.58.1), Docker VM 8 CPUs / 15.5 GiB; raw exports and lake in Docker volumes (`kk-data`, `kk-lake`) inside the WSL2 VM, as on any host; only `work/` (logs, evidence) is bind-mounted from the Windows drive; one run at a time | |
| Event logs | `/home/jovyan/lake/spark-events`, history server on :18080; stage tables made with `tools/stage_report.py` | |

**Why the substitute image does not change what the numbers mean.** The pinned image
(`quay.io/jupyter/pyspark-notebook:2026-07-13`) could not be pulled: quay.io was blocked by the network proxy where
this work was done. The replacement is built from `docker/Dockerfile` with the same Spark (4.1.2) and Java (21) and
the same paths, and it runs under the provided `docker-compose.yml`, which still supplies the Iceberg 1.11.0 runtime. Only the image name changed, through
`SPARK_IMAGE` in `.env`. The constraint the brief sets is the **limits** (4 CPUs and 6 GB for Spark, 2 CPUs and
2 GB for the Pandas baseline). Those come from the compose file, not the image, and were read back from the
running containers with `docker inspect` before the measurements. What could differ is the Python library versions
inside the image (listed above). They could shift the Pandas baseline's exact peak memory, not whether it fits: it
was killed above scale 0.04 on 2 GiB and above 0.1 on 6 GiB, far short of the full history. To re-run on the pinned image, remove `SPARK_IMAGE`
from `.env` and run `docker compose up -d`. The final 1× timings (§3.0) were taken that way, on the pinned image.

**Data volume (scale 1.0, cohort_1):**

- 9,229 clickstream files (2.06 GB) holding 107,923,388 raw events;
- 25 order export files holding 5,310,290 raw lines;
- curated: 107,493,893 events (1.6–1.9 GB as Iceberg/zstd) and 5,089,479 order lines (108 MB).

## Results

| Scenario | Runs | Median | p95 | Worst | Target met? |
|---|---|---|---|---|---|
| **Full rebuild, 1×, submission laptop**, final code, timing set (1 cold + 3 warm), 17 Dec | 4 | **919.5 s (15.3 min)** | — | 1,156.3 s (warm1; cold 1,024.8 s) | ✅ < 1,200 s (44 s margin on the worst run) |
| Full rebuild, 1×, submission laptop, 16 Dec set stopped after warm1 | 2 | — | — | 950.3 s (cold); warm1 888.0 s | ✅ |
| **One month (2025-12, largest), 1×, submission laptop**, timing set, 17 Dec | 4 | **128.9 s (2.1 min)** | — | 150.9 s (cold) | ✅ < 180 s |
| **Full rebuild, 3×, submission laptop**, cold, 20 Dec | 1 | **7,293.9 s (2 h 2 min)** | — | 7,293.9 s | ❌ missed by 1 h 42 min (§5) |
| One month, 3×, submission laptop, cold, stopped unfinished | 1 | — | — | > 209 s (lower bound) | ❌ misses (§5) |
| Dev machine: full rebuild, 1×, final code (write-audit-publish), A/B warm | 3 | 492.2 s (8.2 min) | — | 541.2 s | ✅ < 1,200 s |
| Dev machine: full rebuild, 1×, final code, timing set (1 cold + 3 warm) | 4 | 535.8 s | — | 541.7 s (cold 498.3 s) | ✅ |
| Dev machine: full rebuild, 1×, before write-audit-publish, timing set | 4 | 521.2 s | — | 633.0 s (cold) | ✅ |
| Dev machine: one month (2025-12, largest), 1×, final code, A/B warm | 3 | 72.9 s (1.2 min) | — | 76.9 s | ✅ < 180 s |
| Dev machine: one month, 1×, final code, timing set (1 cold + 3 warm) | 4 | 81.0 s | — | 88.3 s (cold) | ✅ |
| Dev machine: one month, 1×, first run after a host reboot | 1 | 163.8 s | — | 163.8 s | ✅ (16 s margin) |
| Dev machine: full rebuild, 3×, final code, cold | 1 | **1,668.1 s (27.8 min)** | — | 1,668.1 s | ❌ missed by 7.8 min |
| Dev machine: one month, 3×, final code (3 A/B warm + 1 after a container restart) | 4 | **136.4 s** | — | 138.7 s | ✅ |
| Pandas report, unchanged, full history, 2 CPU / 2 GiB | 1 | — | — | OOM-killed after 27.3 s | ❌ largest surviving scale 0.04 |
| Single-machine alternative (report only), 1×, 2 CPU / 2 GiB | 1 | 54.8 s | — | 54.8 s, at the memory limit | ✅ |
| Single-machine alternative, 3×, 2 GiB / 6 GiB | 1 / 1 | — / 158.3 s | — | OOM after 131.0 s / at the limit | ❌ on 2 GiB, ✅ on 6 GiB |

The subsections give every run behind these rows, the Spark UI evidence for where the time goes, and how 3× grows.

### 1. The Pandas report fails: where, and how far it gets

The analyst's script, unchanged, was run by `tools/measure_container.py`. The tool polls the container's cgroup
every 0.25 s, records peak memory (cgroup usage and anonymous RSS) and reads the OOM-killed flag.

Evidence: `work/evidence/measurements.jsonl` and `work/evidence/baseline/*_memory.csv` (timelines).

| Data (generator events) | Limits | Result | Wall | Peak RSS | Peak cgroup |
|---|---|---|---|---|---|
| dev, 0.02 (2.16M) | 2 CPU / 2 GiB | ✅ report written | 50.5 s | 1.17 GiB | 1.20 GiB |
| 0.03 (3.22M) | 2 / 2 GiB | ✅ | 54.7 s | 1.51 GiB | 1.55 GiB |
| **0.04 (4.30M)** | 2 / 2 GiB | ✅ **largest surviving scale** | 68.8 s | **1.86 GiB** | 1.89 GiB |
| 0.05 (5.38M) | 2 / 2 GiB | ❌ exit 137, OOM-killed while reading the clickstream | 40.1 s | 1.96 GiB | 1.96 GiB |
| 0.1 (10.8M) | 2 / 2 GiB | ❌ 137, OOM | 32.9 s | 1.99 GiB | |
| **1.0, full history (107.5M)** | 2 / 2 GiB | ❌ **137, OOM after 27 s, still reading file 1 of the clickstream folder walk** | 27.3 s | 1.98 GiB | 2.00 GiB |
| 0.1 | "bigger laptop" 4 CPU / 6 GiB | ✅ | 113.0 s | 3.86 GiB | 3.99 GiB |
| 0.2 (21.5M) | 4 / 6 GiB | ❌ 137, OOM | 56.3 s | 5.97 GiB | |
| 1.0 | 4 / 6 GiB | ❌ 137, OOM | 38.7 s | 5.97 GiB | |

**Why it fails.** The script loads every clickstream file into one DataFrame with every column, and the orders the
same way, before computing anything. Memory grows linearly with events, at **0.31–0.32 GiB per million events** (a
fit through the five surviving runs).

- Extrapolated, the full history needs about **35 GiB** and 3× about **100 GiB**. *These are extrapolations, not
  measurements.*
- The "bigger laptop" (6 GiB) only reaches scale 0.1, about 10% of today's history.

The report's numbers are also wrong even where it survives (`data_findings.md`).

### 2. A single-machine alternative, actually run (for ADR-001)

`work/alternative/promo_report_lowmem.py` is a rewrite of the same report, with the same corrections as the
pipeline. It uses pyarrow + numpy and stays inside the 2 GiB laptop:

- it reads only the columns it needs;
- it keeps only the events inside promotion or comparison windows, as small numeric arrays;
- it processes the orders as numeric arrays.

| Data | Limits | Result | Wall | Peak |
|---|---|---|---|---|
| 1.0 full history | 2 CPU / 2 GiB | ✅ first attempt OOM-killed at 55.8 s; after narrowing types, **exit 0** | **54.8 s** | cgroup 2.00 GiB (at the limit; RSS 1.76–1.99 GiB) |
| 3× (history + scale 2.0, ids namespaced per copy) | 2 / 2 GiB | ❌ exit 137, OOM-killed in pass 2 (pass 1, the day count over 323.9M events, finished in 24 s) | 131.0 s | cgroup 2.00 GiB (RSS 1.59 GiB) |
| 3× | "bigger laptop" 4 CPU / 6 GiB | ✅ exit 0; pass 2 kept 43.5M window events | **158.3 s** | cgroup 6.00 GiB (at the limit; RSS 5.29 GiB, own measure 5.53 GiB) |

(One more 3× attempt is in `measurements.jsonl` with exit code 2 after 0.6 s: I passed the interpreter name as the
script. It read no data.)

**Its output was checked against Spark's promotion table**, with `tools/compare_alt.py`: 74 promotions × 16
metrics, baseline averages compared at Spark's 1-decimal half-up rounding, money to the pesewa.

- 1×: 0 differences against `kk.promo_performance` (`work/evidence/alternative/compare_full.json`).
- 3×: 0 differences against `kk_3x.promo_performance` (`compare_3x.json`). Both apply only the first copy's
  Finance correction file (1,884 lines applied). The scale-2.0 copy's own file (3,685 rows) was applied by
  neither, so the work is the same on both sides; corrections are a small join, not a material part of the 3×
  timing.

**What it does not do:**

- no curated history for other questions;
- no month reprocess;
- no audit trail or time travel for corrections;
- no reconciliation table;
- no schema-contract stop.

And it sits right at the memory limit, so its peak is a fragile margin, not a comfortable one.

### 3. The same job in Spark at today's volume

#### 3.0 Final timing on the submission laptop (headline figures)

Re-measured after the code was final, with the same method and script as the rest of this section
(`OUT=work/evidence/local/final tools/final_runs.sh full` and `… month 2025-12`; logs and `timings.jsonl` in
`work/evidence/local/final/`). Spark container at the pinned limits, 4 CPUs / 6 GiB, on the pinned image; host as in
the Method table.

| Job | Cold (container restarted, Linux page cache dropped) | Warm runs | **Median warm** | Target | Held? |
|---|---|---|---|---|---|
| `./kloudkart rebuild --full`, 17 Dec (`TAG=laptop2`) | 1,024.8 s | 1,156.3 s, 919.5 s, 839.8 s | **919.5 s (15.3 min)** | < 20 min (1,200 s) | ✅ worst run 1,156.3 s, 44 s margin |
| `./kloudkart rebuild --full`, 16 Dec (`TAG=laptop`, stopped after warm1 when the laptop had to be closed) | 950.3 s | 888.0 s | — | < 20 min | ✅ |
| `./kloudkart rebuild --month 2025-12`, 17 Dec (`TAG=laptop`) | 150.9 s | 135.2 s, 128.9 s, 115.7 s | **128.9 s (2.1 min)** | < 3 min (180 s) | ✅ worst run 150.9 s, 29 s margin |

Every run ended `ok` (job SUCCEEDED); the rebuild refuses to publish on any reconciliation mismatch, and the 16 Dec
run's log showed the same reconciliation lines as §3 (107,923,388 raw = 107,493,893 + 429,495; 5,310,290 =
5,089,479 + 220,811). The `git` field in these `timings.jsonl` lines is empty: the runs were made from an unzipped
copy without the `.git` folder. The code is the final commit's. Each run has its log and stage report
(`<label>.log`, `<label>.md`). `full_laptop_warm2.log` is the 16 Dec run stopped by hand before the laptop was
closed (a sleeping laptop would have added its sleep to the wall time); it has no timing line and is not counted.

What these runs show:

- **The laptop is 1.6–1.7× slower than the development machine for the same work** (full: 919.5 s against the
  535.8 s timing set; month: 128.9 s against 81.0 s). The stage reports show it is **the same work, done more
  slowly everywhere**: identical totals (shuffle 8,705 MiB, spill 1,344 / 51 MiB, 81 stages), and each large stage
  1.5–2× slower (laptop warm2 `full_laptop2_warm2.md` against development `full_wap2_warm3.md`):

  | Stage | Development | Laptop | Ratio |
  |---|---|---|---|
  | Raw scan + map to curated columns (303 tasks) | 91.9 s | 182.1 s | 1.98× |
  | Event de-duplication (64 tasks) | 140.6 s | 206.0 s | 1.47× |
  | Event write (`overwrite`, 20 tasks) | 120.5 s | 205.3 s | 1.70× |
  | Order-line window, in memory with spill (5 tasks) | 15.9 s | 31.6 s | 1.99× |
  | Whole application | 531.9 s | 910.1 s | 1.71× |

  The order-line stage reads no files (only shuffle and in-memory spill) and is still 2× slower, so the laptop's
  CPU is slower per core. File access is not the explanation: the raw exports and the lake are Docker volumes
  inside the Linux VM, not files on the Windows drive (only `work/`, with the logs, is shared from Windows).
- **Runs vary by about ±15%** (full: 839.8–1,156.3 s over six runs). Cold is not reliably slower than warm here:
  the slowest run was a warm one. The stages are CPU-bound on this host, so how fast the CPU runs at the time
  (power mode, heat after back-to-back 15-minute runs, background programs) moves the time more than whether the
  files are in the page cache.
- **The margin is thin.** The median full rebuild uses 77% of the 20-minute budget and the slowest 96%. At about
  **1.3× today's volume** (1,200 / 919.5 s) a typical rebuild on this laptop reaches the limit.
- **The first full rebuild on this laptop** (15 Dec, straight after generating the data, outside any timing set;
  `work/evidence/local/rebuild/full_first.log`) took **1,229 s wall (job 1,209.1 s), 29 s over the target.** It is
  not counted in the median, but it is a real run of the final code and it shows how close to the limit this host is.

The rest of this section, and §4, are the **development machine's** measurements: the history of how the code got
to its final form, with stage reports for every step.


The full rebuild covers:

- reference data;
- contract checks on every raw file's footer; until 12-14 also a separate preflight pass over all raw rows, since
  then an audit of the rows written to a branch before they are published (write-audit-publish, ADR-003);
- events curated and written (`days(event_ts)`, about 730 files);
- order lines curated (latest export, gateway correction, Finance corrections) and written;
- reconciliation;
- the daily metrics and the promotion table.

| Job | Limits | Cold (container restarted, page cache dropped) | Warm runs | **Median warm** | Target | Held? |
|---|---|---|---|---|---|---|
| `./kloudkart rebuild --full` (12-13, before the drill-B fix) | 4 CPU / 6 GiB | 655.1 s | 593.0 s, 571.7 s\*, 599.4 s | **593.0 s (9.9 min)** | < 20 min (1,200 s) | ✅ |
| `./kloudkart rebuild --full` (12-14, **current code**, after the fix) | 4 / 6 GiB | 633.0 s | 521.2 s, 518.3 s, 529.1 s | **521.2 s (8.7 min)** | < 20 min | ✅ |
| `./kloudkart rebuild --full` (12-14, **write-audit-publish**, e68783c), A/B against the old code, warm only | 4 / 6 GiB | — | 541.2 s, 492.2 s, 487.2 s (old code in between: 617.0, 610.8, 643.2 s) | **492.2 s (8.2 min)** | < 20 min | ✅ |
| `./kloudkart rebuild --month 2025-12` (largest month, 6.79M events; 12-13, before the fix) | 4 / 6 GiB | 103.3 s | 97.9 s, 95.9 s, 94.6 s | **95.9 s (1.6 min)** | < 3 min (180 s) | ✅ |
| `./kloudkart rebuild --month 2025-12` (12-14, **current code**) | 4 / 6 GiB | 118.7 s‡ | 123.1 s, 105.4 s, 101.0 s | **105.4 s (1.8 min)** | < 3 min | ✅ |
| … first run after a **host restart** (first read of the table files since the restart) | 4 / 6 GiB | 215.9 s | | | < 3 min | ❌ |
| `./kloudkart rebuild --month 2025-12` (12-14, **partial promotion refresh**, commit 394f5dc) | 4 / 6 GiB | 85.6 s | 82.0 s, 80.3 s, 76.9 s | **80.3 s (1.3 min)** | < 3 min | ✅ |
| `./kloudkart rebuild --month 2025-12` (12-14, **write-audit-publish**, 03d55e9) | 4 / 6 GiB | 88.3 s | 82.2 s, 77.6 s, 81.0 s | **81.0 s (1.4 min)** | < 3 min | ✅ |
| … A/B against the old code, warm, back to back | 4 / 6 GiB | — | 72.9 s, 76.9 s, 68.8 s (old code in between: 82.4, 83.3, 78.7 s) | **72.9 s** (old 82.4 s) | < 3 min | ✅ |

‡ Cold under the method's conditions (container restarted, page cache dropped), taken after the table files had been
read once since the host restart. See the first-touch note below.

**Re-measured after the last code change.** After drill B, `rebuild.py` was reordered so that all contracts and
both preflights run before the first write (postmortem 2026-12-13-drill-b). The full rebuild was then re-timed with
the same method (`TAG=after_reorder tools/final_runs.sh full`, commit b11f357; `work/evidence/final/full_after_reorder_*`):

- **Same work:** shuffle 8,705 MiB, spill 1,344 / 51 MiB, and all 13 reconciliation lines identical to the 12-13 set.
- **Faster, but not because of the code:** 521.2 s median against 593.0 s. Stages the change did not touch are 13–26%
  faster too (de-duplication 126.0 → 106.2 s, event write 114.7 → 99.1 s, order-line window 16.9 → 12.5 s). The
  host had been restarted that morning; the 12-13 set ran after many hours of experiments. So the difference is the
  machine's state, which is not controlled here. The fair conclusion is that the reorder costs nothing measurable,
  and the run takes **8.7–9.9 min depending on the machine's state**, about half the target either way.
- The first cold attempt of the new set failed after 75.7 s on the schema contract: the drill-B script had put a
  test file into the raw history (postmortem 2026-12-14-drill-file-written-into-raw-history). It is not counted.
- **The month reprocess was re-timed too** (`TAG=after_reorder`, `work/evidence/final/month_2025-12_after_reorder*`):
  - median warm **105.4 s**, cold **118.7 s**, both inside the 3-minute target;
  - about 10% slower than the 12-13 set (95.9 / 103.3 s). The cause is not established: the same work was done
    (shuffle 564 MiB, no spill), and the host had just been restarted again;
  - **first run after a host restart: 215.9 s, over the target.** One stage explains it: the promotion-table scan
    over the whole curated history took 108.4 s instead of 12.7 s. Measured outside Spark, the table files read at
    **20 MiB/s on the first read after the restart, and 209 MiB/s on a later cold read** (raw files: 242 MiB/s).
    Dropping the page cache does not reproduce this; it is a property of the machine's storage after a restart
    (`work/evidence/final/disk_first_touch_2026-12-14.md`);
  - why it matters: the month job reads the *whole* curated history to refresh the promotion table, so its time
    depends on how fast the whole table can be read. This is the same weakness that makes it miss the target at 3×
    (§4.3), and it has the same fix: refresh only the promotions near the changed month.
- **Partial promotion refresh (commit 394f5dc).** The month job no longer recomputes the promotion table from the
  whole curated history. It recomputes only the promotions whose window or comparison days touch the reprocessed
  month (8 of 74 for 2025-12), reads only those days, and MERGEs the rows. It falls back to a full refresh when it
  cannot prove that is safe: the table is empty, the promotions or products changed (a stored fingerprint), or the
  fact tables moved by more than this one commit since the last refresh (stored snapshot ids). Results
  (`TAG=partial_promo`, `work/evidence/final/month_2025-12_partial_promo_*`):
  - median warm **80.3 s** against 105.4 s, cold **85.6 s** against 118.7 s;
  - the two 123-task full-history promotion stages (10.6 s + 8.1 s in the 105.4 s set) are gone from the stage report;
  - correctness: after the refresh the table equals a fresh full build in all 74 rows and every column except
    `computed_at`, and equals the table before the reprocess (`work/evidence/promo_refresh/verify_kk_2025-12.json`);
    unit tests cover the partial path, both fallbacks, and equality with a full build;
  - **first run after a host reboot, measured 2026-12-15** (machine up 4 minutes, nothing read before it;
    `work/evidence/final/month_2025-12_first_after_host_reboot_2026-12-15.*`, with write-audit-publish too):
    **163.8 s wall, inside the 3-minute target** (215.9 s before these changes). The job itself took 78.5 s, as warm
    runs do. The other 85 s was start-up reading files for the first time since the reboot: about 40 s until Spark
    was running and about 35 s reading table metadata before the run began (normally 10-15 s in total). The same
    first-read slowness as on 12-14 now costs start-up time instead of a whole-history scan. The margin is 16 s.
- **Write-audit-publish (commits 6017073, 1489cab, e68783c; ADR-003).** The separate preflight pass over the raw
  rows is gone. Events and order lines are written to an Iceberg branch, audited there, reconciled, and only then
  published by moving `main`. The result is identical: after a full rebuild with the new code, `events` (107,493,893
  rows) and `order_lines` (5,089,479) have 0 differences in either direction from the tables the old code built
  (`work/evidence/wap/full_identical_to_pre_wap.json`). The month reprocess is likewise identical, with no file of
  another month changed (`work/evidence/month_reprocess/rebuild_wap_check.log`).
  - **How it was measured.** Timing sets taken hours apart differ by up to 20% for the same work (above). So the
    effect was measured as an **A/B: old code (1a3ba1c) and new code alternately, back to back**, warm, 3 pairs
    (`tools/ab_wap.sh`, `TAG=v3`, `work/evidence/wap/ab/full_*_v3_*`):

    | Pair | Old (preflight) | New (WAP) | Saved |
    |---|---|---|---|
    | 1 | 617.0 s | 541.2 s | 75.9 s |
    | 2 | 610.8 s | 492.2 s | 118.5 s |
    | 3 | 643.2 s | 487.2 s | 156.0 s |
    | **Median** | **617.0 s** | **492.2 s** | **125 s (20%)** |

  - **Where the time went** (stage reports `full_pre_wap_v3_pair2.md`, `full_wap_v3_pair2.md`): the preflight `collect` stage (99.6 s) is gone. The new audit
    query on the branch, per file and event month, costs 17.8 s. De-duplication and the write are unchanged within
    noise (117.7 vs 123.7 s; 111.5 vs 124.1 s).
  - **Two costs found on the way, and fixed.** Both were found by the stage reports, not guessed:
    - the first version checked the arrival window inside the write, with four regular expressions on the file name
      for every kept row. De-duplication went from 125.8 to 167.3 s (cold). The rule now runs on the audit query's
      groups (a few thousand rows), and a unit test pins it to the Spark version;
    - the second version still had an extra Observation (unknown products) in the de-duplication stage. In the first
      A/B (`full_*_pair1..3`) that stage was 7–24 s slower than with the old code, and the saving was 61 s
      (median 598.4 → 537.2 s). The check moved into the audit query; the second A/B above is the result.
  - **Same-day timing set by the method** (`TAG=wap2`, `work/evidence/final/full_wap2_*`, the second version): cold
    498.3 s, warm 541.7 / 519.2 / 535.8 s. Its warm median, 535.8 s, is *higher* than the 521.2 s set from the
    morning, which ran on the old code. The A/B shows that this is machine state, not the change: in back-to-back
    pairs the old code took 611–643 s at the same time of day.
  - **A run killed before publishing leaves `main` untouched.** Checked on a real full run killed during its staged
    write: `main` of both tables kept its snapshot and row counts; only the branch was left, and runbook §2 cleaned
    it up (`work/evidence/wap/killed_before_publish.md`).
  - **Incident on the way:** the A/B filled the disk with 16 snapshot copies of `events` (postmortem
    2026-12-14-disk-full-benchmark-snapshots). One run failed and nothing was published; the benchmark snapshots
    were expired and the A/B repeated.
  - **Month at 1×:** the A/B saves 9.5 s (median 82.4 → 72.9 s, 12%; `work/evidence/wap/ab/month_2025-12_*_m_*`).
    The same-day timing set by the method (`month_2025-12_wap_*`: cold 88.3 s, median warm 81.0 s) does not show
    it against the morning's 80.3 s: a 10 s effect is inside the spread between sets taken hours apart.
- **The 3× comparisons in §4 keep the 593.0 s baseline**, because it ran on the same day and machine state as the
  3× runs.

\* The wrapper's timing for warm2 was lost: the measuring shell hit a 30-minute background limit while the run was in
progress. The job completed, and the duration shown is the application duration from the history server (job:
564.9 s). See the note in `work/evidence/final/timings.jsonl`.

Earlier month reprocesses with v1 code (before tuning), all verified identical to the full build with no file outside
the month changed:

| Month | Time |
|---|---|
| 2025-11 | 103.6 s |
| 2026-03 | 110.9 s |
| 2026-04 | 105.4 s |
| 2026-09 (after CR-2) | 78.8 s job |

#### Spark UI evidence: final full rebuild (warm1, `work/evidence/final/full_warm1.md`)

Application `local-1797189748506`, 589.4 s, 68 stages. The top stages by wall time:

| Stage | What it is | Wall s | Tasks | Shuffle read MiB | Shuffle write MiB | Spill mem / disk MiB | Task p50 / max s | max/p50 | % of executor time |
|---|---|---|---|---|---|---|---|---|---|
| 10 | events: de-duplicate by `event_id` (window) | 126.0 | 64 | 3,823 | 4,158 | 0 / 0 | 7.53 / 11.35 | 1.5 | 23% |
| 13 | events: write (`overwrite`), hash-distributed by day | 114.7 | 20 | 4,158 | 0 | 0 / 0 | 22.85 / 25.46 | 1.1 | 20% |
| 4 | events: preflight over all raw rows (`collect`) | 106.4 | 303 | 0 | 0 | 0 / 0 | 0.23 / 23.18 | 99.1 | 19% |
| 8 | events: raw scan + map to curated columns | 86.2 | 303 | 0 | 3,823 | 0 / 0 | 0.19 / 16.53 | 87.9 | 16% |
| 40 | summaries: scan of curated events (daily metrics / promotion table) | 33.0 | 123 | 0 | 343 | 0 / 0 | 1.02 / 2.32 | 2.3 | 6% |
| 25 | order lines: latest-export window | 16.9 | 5 | 133 | 169 | 1,344 / 51 | 13.18 / 13.56 | 1.0 | 3% |

Totals over all stages: shuffle 8,705 MiB read and written; spill 1,344 MiB in memory, 51 MiB to disk. The
input metric reports only 119 MiB. That under-counts what is read (the raw files alone are 2.06 GB), so it is not
used here; we did not establish why it under-counts. The stage descriptions are inferred from the stage order and
the shuffle sizes passed between stages: Spark names these stages only by an internal call site.

The month reprocess (`month_2025-12_warm2.md`, 92.8 s application) has no dominant stage. The largest are:

- the promotion-table refresh over curated events: 2 stages of about 10 s each, 123 tasks;
- the month's de-duplication: 9.7 s, 8 tasks;
- the month's preflight: 9.6 s.

The promotion table is always recomputed in full, because one changed month can change another promotion's
comparison days.

How to read it:

- **Two scans of the raw data.** The preflight (the `collect` stage, about 100 s) and the curation scan (about
  75 s) each read the 9,229 raw files. The preflight must finish before anything is written; that is the contract
  that makes "nothing was written" true. It reads only a few columns.
- **Two shuffles for events.** De-duplication by `event_id` (64 tasks, even: max/p50 about 1.6), then the hash
  distribution by day that Iceberg requires for the write (about 20–31 tasks, max/p50 about 1.2–1.4).
  Together they are about 45% of executor time.
- **Skew** appears only in the raw scans: max/p50 of 75–130. The cause is input files of very different sizes, not
  hot keys (ADR-004).
- **Spill** is small after tuning: 1.3 GiB in memory, about 50 MiB to disk, all in the order-line de-duplication.

### 4. Three times today's volume

The generator stops at scale 2.0, so "3×" is the full history plus a scale-2.0 copy, read together. The second copy's
ids get a prefix (`r1-`) so the copies do not collide (`KK_DATA_ROOT=history,scale_2.0`). In total that is
322,632,715 generator events.

#### 4.1 Results

| Job | Limits | Result | Wall | Target | Held? |
|---|---|---|---|---|---|
| Spark full rebuild, final settings (T7) | 4 CPU / 6 GiB | ✅ reconciled: 323,925,352 raw = 322,632,715 curated + 1,292,637 duplicates; 15,931,445 order lines = 15,270,191 + 661,254 superseded; all checks 0 | **1,762.0 s (29.4 min)**, single run (job 1,752.7 s) | < 20 min | ❌ **missed by 9.4 min** |
| Spark full rebuild, T8: 192 shuffle partitions instead of 64 | 4 / 6 GiB | ❌ **process killed by the kernel for memory** at 881 s, in the de-duplication | — | | (postmortem 2026-12-13-oom-kill-3x-tuning) |
| Spark one month (2025-12, 20.3M events) | 4 / 6 GiB | ✅ reconciled | **220.8 s (3.7 min)**, single run after a container restart (page cache not dropped) | < 3 min | ❌ **missed by 41 s** |
| Spark one month, **partial promotion refresh** (12-14, commit 394f5dc) | 4 / 6 GiB | ✅ reconciled; promotion table 0 differences from a full build | **188.9 s** after a container restart (page cache not dropped, as above); warm 159.7, 160.3, 170.0 s, **median 160.3 s** | < 3 min | ⚠️ **warm holds (20 s margin); the restart run misses by 9 s** |
| Spark one month, **partial promotion refresh + write-audit-publish** (12-14, 03d55e9) | 4 / 6 GiB | ✅ reconciled; identical to the old code's month (0 differences, no other month's file changed) | **138.7 s** after a container restart (as above); A/B warm 138.2, 134.3, 136.4 s, **median 136.4 s**, old code in between 185.5, 169.7, 164.6 s (median 169.7 s) | < 3 min | ✅ **holds: 41 s of margin after a restart** |
| Spark full rebuild, **write-audit-publish** (12-15, 7bec861) | 4 / 6 GiB | ✅ reconciled, the same 13 lines as the 12-13 run (323,925,352 raw = 322,632,715 + 1,292,637); promotion table 0 differences from the version before and from a fresh build | **1,668.1 s (27.8 min)**, single run, **cold** (container restarted, page cache dropped); job 1,657.6 s; disk peak +29.1 GB | < 20 min | ❌ **missed by 7.8 min** |
| Single-machine alternative (report only) | 2 CPU / 2 GiB | ❌ OOM-killed in pass 2 | 131.0 s | | |
| Single-machine alternative (report only) | 4 CPU / 6 GiB | ✅ 0 differences from `kk_3x.promo_performance` | 158.3 s, peak at the 6 GiB limit | | |

Evidence: `work/evidence/volume_3x/` (logs, `timings.jsonl`, stage reports `spark_full_3x.md`,
`spark_month_2025-12_3x.md`, `disk_used_mib.txt`), `work/evidence/tuning/T8_*`,
`work/evidence/incidents/2026-12-13_oom_t8_3x.txt`, `work/evidence/measurements.jsonl`,
`work/evidence/alternative/compare_3x.json`. Partial-refresh month runs: `work/evidence/volume_3x/spark_month_2025-12_3x_partial_promo_*`
(logs, stage reports, `timings.jsonl`), the full refresh that preceded them (`summaries_full_refresh_3x.log`, 454 s),
and `work/evidence/promo_refresh/verify_kk_3x_2025-12.json` (74 rows, 0 differences from a full build and from the
table before the four month runs). Write-audit-publish full run: `work/evidence/final/full_3x_wap_cold.*`,
`work/evidence/volume_3x/disk_used_wap_mib.txt` (15-s samples), `disk_freed_2026-12-15.md` (what was expired to make
room), `verify_promo_after_3x_wap_rebuild.json`. Write-audit-publish month runs: `work/evidence/wap/ab/month_2025-12_*_m3x_*` (A/B),
`work/evidence/volume_3x/spark_month_2025-12_3x_wap_restart.*`, and `work/evidence/wap/verify_3x_month_wap_vs_pre_wap.json`.

The 3× runs are single runs, not median-of-3. Each full run takes 30 minutes and up to 29 GB of disk, and the
second attempt was the T8 experiment. The 1× noise band (±20–30 s) cannot turn a 9-minute miss into a pass; for the
month run, a 41-second miss is larger than the 1× month spread (94.6–103.3 s) but a repeat was not run.

The second copy's 3,685 Finance corrections were not applied in either Spark or the alternative (see §2).

#### 4.2 What grew, and how (1× warm1 vs 3×, stage reports)

| Stage | 1× wall s | 3× wall s | Ratio | Note |
|---|---|---|---|---|
| Event de-duplication (window by `event_id`) | 126.0 | 502.0 | **4.0×** | the only super-linear stage: **65 GiB spilled in memory, 8.4 GiB to disk** (1×: 1.3 GiB / 0.05 GiB for the whole run). 64 tasks of 195 MiB compressed each no longer fit in execution memory |
| Preflight scan of all raw rows | 106.4 | 307.1 | 2.9× | linear |
| Raw scan + map to curated columns | 86.2 | 262.6 | 3.0× | linear |
| Event write | 114.7 | 313.3 | 2.7× | linear |
| Whole run | 593.0 (median) | 1,762.0 | 2.97× | shuffle 8.7 → 25.6 GiB (2.95×) |

Peak disk use during the 3× rebuild: **+29.1 GB** above the starting point (25.8 → 55.0 GB used, sampled every
15 s), of which 5.4 GB is the new tables.

**Month at 3×** (`spark_month_2025-12_3x.md`, 217.6 s application). The month's own work scaled about 2.5×
(de-duplication 9.7 → 25.9 s, write 8.3 → 22.9 s, preflight 9.6 → 23.2 s). The largest two stages, however, are now
the **promotion-table refresh over the whole curated history** (35.5 s + 28.3 s, 69 tasks each). That refresh
grows with the whole history, not with the month.

#### 4.3 Could tuning alone meet the targets at 3×? (estimates, not measurements)

- **Full rebuild.** If the de-duplication scaled linearly (3 × 126 s = 378 s instead of 502 s), the run would take
  about 1,762 − 124 = **about 1,640 s (27 min)**. That is still over 20 minutes: the linear stages alone (two raw scans,
  the write) take about 880 s. Removing the separate preflight scan (write-audit-publish, §6) would save about
  300 s more: **about 1,340 s**, still over. The attempt to remove the spill (T8) was killed for memory.
  *Update 12-14/15:* write-audit-publish was estimated here at about 1,510 s (preflight 307 s removed, audit about
  54 s added). **Measured on 12-15: 1,668.1 s (27.8 min), cold.** The estimate was too optimistic, and the stage
  reports show why:

  | Stage | 12-13 (preflight) | 12-15 (write-audit-publish) |
  |---|---|---|
  | Preflight scan | 307.1 s | — |
  | Audit query on the branch | — | 34.6 s |
  | De-duplication | 502.0 s | 428.8 s |
  | Raw scan + map | 262.6 s | **344.0 s** |
  | Event write | 313.3 s | 344.5 s |
  | Application | 1,758.8 s | 1,663.9 s |

  The raw scan is now the *first and only* read of the 9 GB of raw files, and this run was cold (page cache
  dropped); on 12-13 the preflight had read the files first, so the scan found them cached, and that run had not
  dropped the cache. The first read's cost did not disappear; it moved into the scan. The two runs are also on
  different days, so part of the difference is machine state; with one run each, the 94 s gain is indicative only.
  **Conclusion: on one 4-CPU / 6 GiB container, the full rebuild does not fit in 20 minutes at 3×.** It needs about
  1.4× more compute (1,668 / 1,200 s) (more cores, or a second machine), which is where a real cluster begins to pay off (ADR-001).
- **Month.** The estimate was: without the two full-history summary stages (64 s), about 155 s. **This change is now
  made and measured** (partial promotion refresh, §3 and §4.1): median warm **160.3 s**, close to the estimate, but
  the run straight after a container restart took **188.9 s** (application 185.6 s; the raw scan and preflight
  stages were 6.4 s and 5.0 s slower than warm). So at 3× the month is now *at* the target rather than inside it:
  20 s of margin warm, 9 s over after a restart. The remaining time is the month's own work (de-duplication 24.8 s,
  write 22.7 s, raw scans and preflight about 48 s in stages 2, 6 and 12), which grows with the month, not the history.
  **Write-audit-publish, done next, closed the gap** (§4.1): in a back-to-back A/B the month took 136.4 s against
  169.7 s for the old code, and **138.7 s straight after a container restart**, against 188.9 s. The preflight
  stages (`collect`, 23.7 s and 7.8 s in the old code's pair 2) are gone.

### 5. Did the targets hold?

| Target (brief) | 1× (today) | 3× |
|---|---|---|
| Full rebuild < 20 min | ✅ **submission laptop: 919.5 s median warm, worst 1,156.3 s** (one earlier first run 1,229 s). Development machine: 492 s median warm with write-audit-publish (A/B; old code 617 s back to back); earlier sets 521 / 593 s, cold 498–655 s | ❌ development machine: **1,668 s (27.8 min)** with write-audit-publish, single cold run (12-15); 1,762 s before it. Laptop: **7,294 s (2 h 2 min)**, measured, cold |
| One-month reprocess < 3 min | ✅ **submission laptop: 128.9 s median warm, worst 150.9 s (cold).** Development machine: 72.9 s median warm with write-audit-publish (A/B; old code 82.4 s); 80.3 / 81.0 s median in the timing sets, cold 85.6 / 88.3 s; first run after a host reboot 163.8 s (12-15; 215.9 s before the partial promotion refresh) | ✅ development machine: **136.4 s median warm, 138.7 s after a container restart** with write-audit-publish; before it 160.3 / 188.9 s, and 220.8 s before the partial promotion refresh. ❌ Laptop: **unfinished after > 209 s** (lower bound; estimate 215–240 s) |
| Every raw row reconciled | ✅ | ✅ |
| Results identical to an independent implementation | ✅ 0 differences (74 × 16) | ✅ 0 differences |
| Single-machine alternative inside 2 GiB | ✅ at the limit (54.8 s) | ❌ OOM; ✅ in 6 GiB (158 s) |

**Today, both targets hold on the submission laptop, the rebuild with little margin**: median at 77% of the budget,
slowest run at 96%, and one earlier first run 29 s over; the month at 72% (median) and 84% (slowest). On the development
machine both sat at about 40% of the budget.

**3× full rebuild on the submission laptop, measured 2026-12-20** (one cold run, `kk_3x`,
`KK_DATA_ROOT=/home/jovyan/data/history,/home/jovyan/data/scale_2.0`; `work/evidence/local/volume_3x/`:
`full_laptop_cold.log`, stage report `full_laptop_cold.md`, `timings.jsonl`): **SUCCEEDED in 7,293.9 s wall
(2 h 2 min; job 6,965.1 s), against a 20-minute target.** Every raw row reconciled, the same 13 lines as on the
development machine: 323,925,352 raw = 322,632,715 curated + 1,292,637 duplicates; 15,931,445 order lines =
15,270,191 + 661,254 superseded.

| Stage | Development machine, 3× | Laptop, 3× | Ratio |
|---|---|---|---|
| Raw scan + map (621 tasks) | 344.0 s | 450.7 s | 1.3× |
| Event de-duplication (64 tasks) | 428.8 s | **4,114.3 s** | **9.6×** |
| Event write (`overwrite`, 69 tasks) | 344.5 s | 1,045.7 s | 3.0× |
| Spill over the run (memory / disk) | | 66.4 GiB / 8.1 GiB | |

The earlier estimate (48–52 min, scaling the development machine's 3× run by the laptop's 1× slowdown) was far too
low. **The slowdown is not constant: it is memory.** At 1× the laptop was 1.5–2× slower on every stage (§3.0). At 3×
the de-duplication no longer fits in execution memory: it spilled 62 GiB in memory and 8 GiB to disk, the container
sat at 5.7 of its 6 GiB, and the stage took 68.6 minutes, 56% of the run. On this laptop a 3× rebuild therefore needs
**more memory first**, not only more cores: about 6× the time budget is missing (7,294 / 1,200 s).

**Finance corrections: 0 applied in this run, against 1,884 elsewhere. Explained, not a defect.** The rebuild applies
corrections from the `finance_corrections` table, which `./kloudkart corrections` loads. On the laptop that job was
run for `kk` (1,891 rows) but never for `kk_3x` (0 rows, checked after the run). Row counts are unaffected, and the
timing barely (corrections are a small join), but the 3× promotion figures on the laptop lack the correction and
should not be used.

A first attempt (`status: failed`, 69.7 s in `timings.jsonl`) stopped at once on a path error in my command: the
data folders were given as bare names, not full paths. Nothing was written.

**The 3× month on the laptop misses the target: measured as a lower bound.** One cold run of
`./kloudkart rebuild --month 2025-12` on `kk_3x` was started at 16:24:23 and stopped by hand before submission. Its
Spark event log was still being written at 16:27:52 with 4 stages completed, so it had run **at least 209 s
(3 min 29 s) without finishing**, past the 180-s target (`work/evidence/local/volume_3x/month_2025-12_laptop_cold.log`;
run `rebuild-20261220T162451-ea9a6f`, marked `ABANDONED`, its audit branch dropped). This agrees with the estimate
from the 1× slowdown, 136.4 s × 1.59–1.77 ≈ 215–240 s; the full time was not measured.

On the development machine, the month's first run after
a machine reboot was the tightest case: 163.8 s on 12-15 (215.9 s before the partial promotion refresh), almost all
of the extra in start-up while the storage reads files for the first time. **At 3× there, the month holds and the rebuild misses.** The partial promotion
refresh and write-audit-publish together brought the 3× month from 220.8 s to 136–139 s, including straight after a
container restart. The rebuild target needs more compute: with write-audit-publish the 3× rebuild took 1,668 s (one cold run; 1,762 s
before it), 7.8 minutes over. About 1.4× more compute would be needed there; on the laptop, measured at 7,294 s, more memory first (ADR-001).

## Before / after

Each row changed one thing; times are full rebuilds unless stated. Detail and stage reports in §6 and §7 and
`work/evidence/tuning/`, `work/evidence/layout/`, `work/evidence/wap/`, `work/evidence/promo_refresh/`.

| Query / stage | Before | After | Change |
|---|---|---|---|
| Adaptive execution and shuffle partitions (T1 → T0): Spark defaults (200 partitions, 64m advisory) vs 64 partitions + AQE, 128m | 600 s; spill 1.5 / 0.1 GB | 577 s; spill 5.3 / 0.4 GB | Within noise; **more spill**: AQE squeezed a count-distinct into 6 tasks |
| AQE advisory partition size 128m → 64m (T4) | 576 s; spill 7.0 / 0.6 GB | 580 s; spill **1.3 / 0.1 GB** | Spill −81%, time within noise. Kept |
| `percentile_approx` → mean of a double ratio in the raw check (T3) | check stage 114 s | 97 s | −17 s on the stage. Kept |
| File listing: 9,199-task job → driver listing (T5) | 580 s | **549 s** | −31 s. Kept |
| Shuffle codec lz4 → zstd (T6) | shuffle 17.3 GB | **8.7 GB**, 595 s | Shuffle −50% for +46 s CPU; spill returned (coarser tasks) |
| zstd + advisory 32m (T7, chosen) | spill 7.1 / 0.3 GB (T6) | spill 1.3 / 0.05 GB, 595 s | Spill fixed with half the shuffle; +45 s vs T5, chosen so 3× fits on disk |
| Relative `source_file` path (T2, rejected) | scan stage 66 s | 103 s; shuffle −0.6% | Reverted: the regex cost more than it saved |
| 192 shuffle partitions at 3× (T8, rejected) | 64 partitions: 65 GiB spill | killed at 881 s | OOM-killed outside the heap. Not repeated |
| Separate raw check pass → write-audit-publish (A/B, 1×) | 617.0 s | **492.2 s** | −125 s (−20%) |
| Same, one month at 1× / at 3× (A/B) | 82.4 s / 169.7 s | **72.9 s / 136.4 s** | −12% / −20%; 3× month now holds |
| Month: full promotion-table refresh → only affected promotions | 105.4 s (1×); 220.8 s (3×) | 80.3 s; 160.3 s | −24% / −27% |
| Events partitioned by month → by day (CR-2): 2-hour promotion window | 0.37 s, 79 MiB read | 0.20 s, **3.2 MiB** | 25× fewer bytes |
| Same: Adwoa's 90 days by day × category | 1.69 s, 287 MiB | 1.34 s, 246 MiB | −20% time, −14% bytes |
| Compression snappy → zstd (monthly layout) | 2,654 MiB | 1,860 MiB | −30% storage, reads no slower |
| Small files (2 MB target, 10,446 files) → 256 MiB target + compaction | 2.92 s on the 90-day query | 1.34 s, 26 files | The target size is the fix; compaction the safety net |
| Adwoa's 90-day query: curated events → daily summary (improvement) | 1.517 s, 244 MiB | **0.086 s, 33 KiB** | 18× faster, identical result |

### 6. Tuning steps: partitions, shuffle and adaptive execution, one change at a time

Scratch namespace `kk_tune`, full rebuild, the same data each time. Stage reports are in
`work/evidence/tuning/<label>.md`; timings in `timings.jsonl`, notes in `notes.jsonl`.

Single-run noise: two identical-code runs (T2, T2b) and the spread of the final warm runs suggest **±20–30 s**.
Differences smaller than that are treated as "no change".

| Step | Hypothesis (from the previous stage report) | Change | Wall | Shuffle | Spill mem / disk | Verdict |
|---|---|---|---|---|---|---|
| v1 | first full build (before CR-2; monthly event files) | — | 702 s | 17.5 GB | 7.6 / 0.6 GB | baseline of the first version |
| T0 | as built after CR-2 (daily event files) | settings: 64 shuffle partitions, AQE, 128m advisory | **577 s** | 17.3 GB | 5.3 / 0.4 GB | new baseline |
| T1 | are my settings better than Spark's? | 200 partitions, 64m advisory (Spark defaults) | 600 s | 17.4 GB | 1.5 / 0.1 GB | +23 s: within noise. But **less spill**: AQE had squeezed the summary count-distinct into 6 tasks |
| T2 | the absolute `source_file` path on every row inflates the dedupe shuffle | store the path relative to the data root (`regexp_extract` per row) | 662 s†, 634 s (T2b) | 17.2 GB | 7.0 / 0.6 GB | ❌ **rejected, reverted.** Shuffle −0.6%: lz4 already compresses repeated paths. The regex costs CPU on 108M rows (scan stage 66 → 103 s) |
| T3 | `percentile_approx` over a decimal ratio is the costly part of preflight | mean of a double ratio (same 100× unit test) | 576 s | 17.3 GB | 7.0 / 0.6 GB | ✅ kept: preflight stage 114 → 97 s; total within noise |
| T4 | the 4–6 GB spill comes from too few tasks after AQE coalescing | advisory 64m | 580 s | 17.3 GB | **1.3 / 0.1 GB** | ✅ kept: spill −81%; the summary stage leaves the top list |
| T5 | a 9,199-task job just to list input files (29 s) | list on the driver (`parallelPartitionDiscovery.threshold`) | **549 s** | 17.3 GB | 1.3 / 0.1 GB | ✅ kept: the listing job is gone; −31 s |
| — | (T5's first attempt) | | failed at 410 s | | | ❌ **disk full**: see postmortem 2026-12-13. Repeated after clean-up |
| T6 | shuffle files (16 GB on disk at peak in the dedupe) will not fit at 3× | `spark.io.compression.codec=zstd` | 595 s | **8.7 GB** | 7.1 / 0.3 GB | ⚖️ shuffle −50% for +46 s CPU. Spill came back: AQE sizes by *compressed* bytes, so fewer, larger tasks |
| T7 | counter T6's coarser tasks | zstd + advisory 32m | 595 s | 8.7 GB | 1.3 / 0.05 GB | ✅ **chosen**: spill fixed, shuffle halved; +45 s against T5 |
| T8 (3×) | at 3× the de-duplication spills 65 GiB over 64 tasks (§4) | 192 shuffle partitions | killed at 881 s | — | none recorded | ❌ **process OOM-killed** (memory outside the 4 GiB heap). Not repeated; T7 kept. Postmortem 2026-12-13-oom-kill-3x-tuning |

† T2's first run overlapped with an ad-hoc query in its last seconds (operator error); T2b is the clean repeat.

**Why the final configuration is T7 and not the fastest (T5).**

- T5 is 45 s faster today. But at 3× its two de-duplication shuffles would hold about 48 GB of shuffle files on disk
  at once, more than the free disk. That is exactly the failure that already happened once.
- T7 halves that, and keeps a run at 10 minutes, half the target.

**Considered and not done** (the first was done later, on 12-14):

- **Removing the separate preflight scan.** This could be done with an Iceberg write-audit-publish branch: write to a
  branch, check, then publish. It would save about 100 s, at the cost of a more complex commit path. It is not needed
  for the targets. **Done on 12-14 (ADR-003, §3 "Write-audit-publish"): it saves about 125 s per full rebuild in a
  back-to-back A/B.**
- **One shuffle instead of two**, by de-duplicating within the write's day partitioning. Rejected: a re-sent event
  with a different timestamp across midnight would survive as a duplicate. Correctness wins over 2 minutes.

### 7. File-layout experiments (summary; full tables in ADR-002)

| Question | Measured answer |
|---|---|
| Month vs day partitions, events | Day reads a promo window from 3.2 MiB instead of 79 MiB, and the 90-day query 20% faster. Whole-history scan 51 s vs 60 s → **day** (CR-2) |
| Day + category | 3,658 files of 0.36 MiB; one-category query 0.35 s vs 0.86 s; write +32% → **no** |
| Order lines by day | 728 files of 150 KB; no gain on 90 days, full scan 1.07 vs 0.61 s → **stay monthly** |
| zstd / snappy / gzip | snappy +43% bytes, gzip −3.5% bytes but +42% write time; reads similar → **zstd** |
| Small files (2 MB target, 10,446 files of 0.18 MiB) | 90-day query 2.92 s vs 1.69 s |
| … compaction with the bad target still set | 5,069 files; query still 2.95 s → ❌ failed attempt |
| … compaction after fixing the target to 256 MiB | 26 files; query 1.34 s → the target size is the fix, compaction the safety net |

### 8. Table maintenance: what it removed

`./kloudkart maintenance` compacts recent files, expires old snapshots and removes unreferenced files. Every run
records each table before and after in `work/evidence/maintenance/<run id>.json`. Compaction's effect is in §7 and
ADR-002 (10,446 small files → 26, 90-day query 2.92 s → 1.34 s). Snapshot expiry, from the run after a day of
repeated rebuilds (`maintenance-20261213T200136-b32808.json`):

| Table | Snapshots before → after | Data files no longer referenced, deleted | On disk before → after |
|---|---|---|---|
| `events` | 14 → 4 | 3,020 | 11.02 GB → 3.87 GB |
| `order_lines` | 15 → 7 | 75 | 0.62 GB → 0.27 GB |
| `daily_category_metrics` | 13 → 3 | 109 | < 0.01 GB |
| `promo_performance` | 15 → 5 | 9 | < 0.01 GB |

The live tables were unchanged by it: `events` kept its 732 files and 107,493,893 rows. Without expiry, every full
rebuild keeps the previous version's 1.7 GB of event files, and this growth is what filled the disk twice
(postmortems 2026-12-13 and 2026-12-14).

**On the submission laptop, 2026-12-20** (`maintenance-20261220T140826-044cf4.json`, log in
`work/evidence/local/maintenance/maintenance_laptop.log`; 260.7 s). After a week of full rebuilds and timing runs,
run with `--expire-older-than-days 1 --retain-last 5`: the default keeps 7 days, and every snapshot was younger.
A dry run first (`maintenance-20261220T135912-b11956.json`) reported the same tables and removed nothing.

| Table | Snapshots before → after | Data files on disk before → after | On disk before → after |
|---|---|---|---|
| `events` | 22 → 5 | 9,032 → 825 | 20,436 MiB → 1,937 MiB |
| `order_lines` | 23 → 7 | 297 → 52 | 1,352 MiB → 241 MiB |
| `daily_category_metrics` | 22 → 5 | 346 → 29 | 3 MiB → < 1 MiB |
| `pipeline_runs` (also compacted) | 53 → 5 | 52 → 32 (live files 31 → 1) | < 1 MiB |

**19.2 GiB freed (21.3 → 2.1 GiB across all tables), and nothing a reader uses changed.** Checked after the run:
`events` 107,493,893 rows, `order_lines` 5,089,479, `promo_performance` 74, the same as before; the tagged versions
still read (`order_lines` at `fc-2026-09-18-before` and at `last-good`, `events` at `last-good`), because a tagged
snapshot is never expired. `order_lines` keeps 7 snapshots, not 5, for that reason.

**Unreferenced-file clean-up removed 0 files, on both machines and in every run.** The files that killed or stopped
runs leave behind are of two kinds. Files a killed task wrote and never committed are true orphans; drill A left 3
on the development machine, which was not used again after they passed the 72-hour cut-off. Files written to an
audit branch that was later dropped are not orphans: the branch's snapshots stay in the table's history until
expiry, so expiry, not orphan clean-up, removed them here (part of the 9,032 → 825). The orphan step is shown to run
safely; it has not yet had a file old enough to remove.

## Caveats

- **Headline 1× figures and the rest come from different hosts** (§3.0, Method). The container limits are the same;
  the host is not, and the laptop is 1.6–1.7× slower. Laptop 3× figures are scaled estimates, not runs.
- **Laptop runs vary by about ±15%**, and cold runs were not reliably slower than warm ones. Power mode, heat and
  background programs on the laptop were not controlled.
- **Machine state is not controlled.** Timing sets taken hours apart differ by up to 20% for the same work and the
  same code (§3); single-run noise is about ±20–30 s on a full rebuild. Effects of code changes are therefore
  quoted from back-to-back A/B pairs, and differences under 30 s are treated as no change.
- **3× figures are single runs**, and the 3× full rebuild with write-audit-publish was cold while the earlier one
  was not. A 7.8-minute miss is far outside the noise; the gain between the two 3× rebuilds (94 s) is indicative
  only.
- **3× is stacked, not generated.** The generator stops at scale 2.0, so 3× is the full history plus a scale-2.0
  copy with prefixed ids. The second copy's own 3,685 Finance corrections were applied by neither Spark nor the
  alternative.
- **The first run after a host reboot** reads table files at about 20 MiB/s instead of 209 MiB/s; dropping the page
  cache does not reproduce it. The month still holds (163.8 s), with 16 s of margin.
- **Pandas memory at full scale is extrapolated**, not measured: about 35 GiB at 1× and 100 GiB at 3× from a linear
  fit through the five surviving runs.
- **Spark's input-bytes metric under-counts** what is read (119 MiB reported against 2.06 GB of raw files), so this
  report uses file sizes and Iceberg scan metrics instead. Stage descriptions in the Spark UI tables are inferred
  from stage order and shuffle sizes, because Spark names these stages only by call site.
- **Substitute image on the development machine** for the pinned one, same limits and Spark version (see Method); the laptop's final timings used the pinned image. The Pandas library versions
  may differ, which could move its peak memory slightly but not whether it fits.
