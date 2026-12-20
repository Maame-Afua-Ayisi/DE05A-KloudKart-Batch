# Lab 05A: Two years of Kloud Kart history (Spark + Iceberg batch)

- **Cohort:** `cohort_1`
- **Contents:** the curated history pipeline, its evidence, and the documents the brief asks for.
- **Progress tracker:** [`docs/PROGRESS.md`](docs/PROGRESS.md)

## Deliverables

| Brief asks for | Where |
|---|---|
| Data findings, ranked; full reconciliation; decoys | [`docs/data_findings.md`](docs/data_findings.md) |
| Pipeline: full rebuild, single month, promotion-performance table, maintenance job | `./kloudkart rebuild --full`, `./kloudkart rebuild --month YYYY-MM`, `kk.promo_performance`, `./kloudkart maintenance` (see below) |
| 4–6 ADRs (5 written) | [`docs/decisions/`](docs/decisions/) |
| Runtime report | [`docs/runtime_report.md`](docs/runtime_report.md) |
| One-page memo to Nana (business language) | [`docs/client_memo.md`](docs/client_memo.md) |
| One improvement beyond the brief | [`docs/improvement.md`](docs/improvement.md) |
| Recovery runbook | [`docs/runbooks/recovery.md`](docs/runbooks/recovery.md) |
| Postmortems | [`docs/postmortems/`](docs/postmortems/) |

## Headline results (details and evidence in the linked documents)

| | Result |
|---|---|
| Promotions | All 74 beat their comparison days after discounts and gifts; the old report was off by −52% to +40% per promotion (`docs/data_findings.md`) |
| Reconciliation | 107,923,388 raw events = 107,493,893 curated + 429,495 duplicates; 5,310,290 raw order lines = 5,089,479 + 220,811 superseded |
| Pandas report | OOM-killed at today's volume in 2 GiB (largest surviving scale 0.04); also in 6 GiB |
| Single-machine alternative | Works at 1× in 2 GiB (54.8 s, at the limit); OOM at 3×; 0 differences from Spark at 1× and 3× |
| Spark full rebuild | **919.5 s (15.3 min)** median warm at 1× on the submission laptop (1 cold + 3 warm; worst 1,156.3 s; target 1,200 s); 492 s on the development machine (A/B with write-audit-publish). At 3×: **1,668 s on the development machine (misses)**; **7,294 s (2 h 2 min) on the laptop**, measured, cold |
| Spark one month | **128.9 s (2.1 min)** median warm at 1× on the laptop (cold 150.9 s; target 180 s); 72.9 s on the development machine. At 3×: **136.4 s** median warm, 138.7 s after a container restart on the development machine (holds); on the laptop unfinished after > 209 s (lower bound; misses) |
| Change requests | CR-1 (`correction_reason`) and CR-2 (day partitions) applied in place: events data files untouched, 1 of 24 order-line files rewritten |
| Incidents | 4 real (disk full twice; OOM kill at 3×; drill file written into the raw history), 2 drill rehearsals; every one led to a code or runbook change |

## Environment

- Everything runs in the lab's Docker Compose environment: Spark 4 CPUs / 6 GB, and the Pandas "laptop" at
  2 CPUs / 2 GB, no swap.
- **It runs on the pinned image**, `quay.io/jupyter/pyspark-notebook:2026-07-13`, pulled as normal
  (`work/evidence/local/final/image.txt`). The final 1× timings and the 3× laptop run were taken on it.
- `docker-compose.yml` is the provided one, with one optional change: the image can be overridden with `SPARK_IMAGE`
  in `.env`. Leave it unset to use the pinned image.
  - Why the option exists: the earlier development machine could not reach quay.io (blocked by its network proxy),
    so the measurements made there used an equivalent image built from `docker/Dockerfile` (Spark 4.1.2, Java 21,
    Python venv), selected with `SPARK_IMAGE=kk-pyspark:4.1.2`. The resource limits are the same either way and
    were verified with `docker inspect` (`docs/runtime_report.md`, "Method").
- `.env` holds the cohort and the Jupyter token (and `SPARK_IMAGE`, only if you override the image). It is **not committed**; `.env.example` shows
  the variables.

```bash
cp .env.example .env                       # set COHORT=cohort_1 and a JUPYTER_TOKEN
docker compose up -d spark                 # + `--profile history up -d spark-history` for the history server (18080)
docker compose run --rm spark python /home/jovyan/tools/generate_history.py --cohort cohort_1 --out /home/jovyan/data/history
```

## Commands

Every job runs inside the Spark container through `./kloudkart`. On a new setup (or a new namespace), run them in
this order:

1. `./kloudkart rebuild --full`: builds every curated table.
2. `./kloudkart corrections`: loads Finance's list and applies it. A rebuild re-applies the corrections already
   loaded, so a namespace where this step never ran has none: its reconciliation shows "Finance correction
   applied 0" (this happened on the laptop's `kk_3x`, `docs/runtime_report.md` §5).
3. `./kloudkart test`, then `./kloudkart maintenance` weekly.


| Command | What it does |
|---|---|
| `./kloudkart rebuild --full` | Whole curated history from the raw exports (about 15 min on the laptop, 8–9 on the development machine); written to an `audit_*` branch, audited, then published (ADR-003) |
| `./kloudkart rebuild --month 2025-11` | One month only, atomically; nothing else touched; refreshes only the promotions near the month (about 2 min) |
| `./kloudkart corrections [--file F]` | Load a Finance correction list, apply it with an audit trail and before/after tags |
| `./kloudkart summaries` | Recompute `promo_performance` (all promotions) and `daily_category_metrics` (after a rollback) |
| `./kloudkart maintenance [--dry-run]` | Compaction (recent partitions), manifest rewrite, snapshot expiry, orphan clean-up |
| `./kloudkart change-requests` | One-off: applied CR-1 and CR-2 to the existing tables, with evidence |
| `./kloudkart diagnose [--root R]` | Profile every raw row (data_findings evidence) |
| `./kloudkart verify-month --month M --events-snap ID --orders-snap ID` | Prove a month reprocess matches the full rebuild and left other months untouched |
| `./kloudkart sql "SELECT …" [--json f]` | Ad-hoc SQL on the `lake` catalog |
| `./kloudkart test` | Unit tests (21) |

Environment variables passed through:

- `KK_DATA_ROOT`: raw exports, as **full paths inside the container**; comma-separated for stacked volume tests,
  e.g. `/home/jovyan/data/history,/home/jovyan/data/scale_2.0` (bare folder names fail: the path is not found).
- `KK_NAMESPACE`: catalog namespace (default `kk`).
- `KK_LATE_DAYS`: late-arrival window (default 7).
- `KK_SPARK_CONF`: `k=v;k=v` overrides, used for tuning experiments only.

## Tables (`lake.kk.*`, Iceberg v2, zstd)

| Table | Grain | Partitioning |
|---|---|---|
| `events` | one row per unique event, both storefronts in one vocabulary | `days(event_ts)` since CR-2 (was months) |
| `order_lines` | latest export of each line, gateway lag removed, corrections applied | `months(order_ts)` |
| `finance_corrections` | every row of every Finance list, with its outcome | none |
| `promo_performance` | one row per promotion: window vs comparison days | none |
| `daily_category_metrics` | day × category funnel and revenue (the improvement) | `months(day)` |
| `products`, `promotions` | reference data | none |
| `pipeline_runs`, `reconciliation` | run log and row accounting for every run | none |

## Where things are

Three layers: **documents** (`docs/`, what gets read and graded), **code** (`kloudkart` + `work/`), and **evidence**
(`work/evidence/`, every number the documents quote).

```
lab05a/
├── README.md                    this file
├── kloudkart                    the one command: ./kloudkart <job>  (runs work/pipeline/... inside the Spark container)
├── requirements.txt             pinned Python libraries (as in the pinned image; nothing to install by hand)
│
├── docs/                        DELIVERABLES
│   ├── data_findings.md           ranked data problems, reconciliation, decoys
│   ├── runtime_report.md          Pandas failure, Spark timings, tuning, layout, 3x
│   ├── client_memo.md             one-page memo to Nana
│   ├── improvement.md             the improvement beyond the brief
│   ├── PROGRESS.md                checklist of the lab's work items
│   ├── decisions/                 ADR-001 … ADR-005
│   ├── runbooks/recovery.md       what to do when a run fails
│   └── postmortems/               drills and real incidents
│
├── work/
│   ├── pipeline/                THE PIPELINE (Spark + Iceberg)
│   │   ├── commands/              jobs that WRITE to the curated tables, one per ./kloudkart command
│   │   │   ├── rebuild.py           ./kloudkart rebuild --full | --month YYYY-MM
│   │   │   ├── apply_corrections.py ./kloudkart corrections
│   │   │   ├── change_requests.py   ./kloudkart change-requests  (one-off CR-1 / CR-2)
│   │   │   ├── maintenance.py       ./kloudkart maintenance
│   │   │   └── summaries.py         ./kloudkart summaries
│   │   ├── checks/                READ-ONLY jobs, never change a table
│   │   │   ├── diagnose.py          ./kloudkart diagnose
│   │   │   ├── verify_month.py      ./kloudkart verify-month
│   │   │   └── sql.py               ./kloudkart sql
│   │   └── kloudkart/             shared code, in the order data flows through it
│   │       ├── config.py            paths, table names, tuned Spark settings
│   │       ├── runlog.py            pipeline_runs: did a run finish?
│   │       ├── ingest/              1. READ   schemas.py (explicit schemas), contracts.py (footer checks),
│   │       │                                  sources.py (both storefronts -> one vocabulary)
│   │       ├── clean/               2. CLEAN  curate.py (dedupe, latest export, clock fix, row accounting)
│   │       └── publish/             3. WRITE  tables.py (Iceberg DDL + evolution), promo.py (promotion
│   │                                          and daily summary tables)
│   ├── tests/                   unit tests (./kloudkart test)
│   ├── alternative/             the single-machine (no Spark) version, for ADR-001
│   ├── experiments/             one script per measurement: impact, layout, skew, improvement, verifiers
│   └── evidence/                logs and results, one folder per topic
│
├── tools/                       run from the host: timings, container memory, stage reports, drills/
│
└── provided resources           docker-compose.yml, docker/, spark-defaults.conf, .env.example,
                                 generate_history.py, analyst_promo_report.py, README.resources.md
```

How a full rebuild flows: `./kloudkart rebuild --full` → `commands/rebuild.py` → `ingest/` (check and read the exports)
→ `clean/` (curate, count every dropped row) → `publish/` (write to an audit branch, check, publish, then refresh
the promotion and daily tables) → `runlog.py` (record SUCCEEDED).

| Document | Built from |
|---|---|
| `docs/data_findings.md` | `./kloudkart diagnose` + `work/experiments/impact.py` |
| `docs/runtime_report.md` | `tools/measure_container.py`, `tools/final_runs.sh`, `tools/tune_run.sh`, `work/experiments/layout.py`, `skew.py` |
| `docs/decisions/ADR-001` | `work/alternative/` + `work/evidence/volume_3x/` |
| `docs/improvement.md` | `work/experiments/improvement.py` |
| `docs/postmortems/` | `tools/drills/` + `work/evidence/drills/`, `work/evidence/incidents/` |

Evidence logs written before 2026-12-16 show the old code paths (`work/jobs/...`, package `kk`, and the `./kk` command, now `./kloudkart`): the code was
reorganised into `work/pipeline/` on that date without changing its behaviour (all unit tests pass unchanged).

## Rules this project keeps

- The raw exports are read-only evidence. Nothing under `data/` written by the generator is modified, moved or
  deleted. Everything produced lives in the `lake` catalog or in `work/`. One breach of the spirit of this rule:
  a drill script added a test file *into* a generator folder through a symlink (12-13 21:40 to 12-14 07:46). No
  generator file was changed; see postmortem 2026-12-14.
- Every source is read with an explicit schema. Footer contract checks and data preflights all run before the
  first write of any table (since drill B).
- No Python UDFs on the hot path.
- Every raw row is reconciled. The run stops if counts do not balance.
- Measurements are taken inside the provided containers, with their limits.
- No secret is written anywhere except `.env`, which is git-ignored.

## Not verified / known gaps

- The development-machine measurements used a substitute image, because the pinned one could not be pulled there
  (see Environment). The final 1× timings were re-taken on the pinned image itself
  (`work/evidence/local/final/image.txt`), but the Pandas baseline was not re-run on it. The two images' Python
  libraries differ: the pinned image has pandas 2.2.3, pyarrow 24.0.0 and numpy 2.4.6 (`requirements.txt`); the
  substitute had pandas 3.0.6, pyarrow 23.0.1 and numpy 2.5.5. Both run Spark 4.1.2. The learning path mentions Spark
  4.1.3; the compose file pins 4.1.2.
- The instructor runs the two drills after submission; their postmortems will be added then. `postmortems/` holds
  three real incidents and rehearsals of both drills, each marked as such.
- The 3× results are single runs (each takes about 30 minutes and up to 29 GB of disk), not median-of-3.
- The two 1× full-rebuild sets (593 s and 521 s median warm) differ by machine state, not code (`docs/runtime_report.md` §3).
- The 3 unreferenced data files drill A left were in the development machine's lake, which was not used after
  2026-12-15, so their removal by maintenance was not verified there.
