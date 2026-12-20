# ADR-001: Run the pipeline with Spark on one machine, and do not buy a cluster

- **Status:** Accepted
- **Date:** 2026-12-13 (figures updated 2026-12-17 to the final measurements on the submission laptop)
- **Decision owner:** Maame Ayisi, data engineer (Lab 05A, cohort_1)

## Context

Adwoa's Pandas report is killed for running out of memory on the 2 GiB laptop at today's volume. Someone proposed
renting a cluster; someone else, a bigger laptop. Neither claim had been tested. The script is also wasteful: it
loads every column of every file before computing anything, so its failure alone does not prove that distributed
processing is needed.

Four options were actually run under the pinned container limits (on the development machine; option C's 1× timings
were repeated on the submission laptop, which is 1.6–1.7× slower), at today's volume (1×, 107.5M events) and at
triple (3×, 322.6M events: the full history plus a scale-2.0 copy, because the generator stops at 2.0).

| Option | What was run | 1× | 3× |
|---|---|---|---|
| A. Pandas script, unchanged, 2 CPU / 2 GiB | `tools/measure_container.py` | ❌ OOM after 27 s; largest surviving scale 0.04 | not run: fails at 1× |
| A′. Same script on a "bigger laptop", 4 CPU / 6 GiB | same | ❌ OOM; largest surviving scale 0.1 | not run |
| B. Single-machine rewrite (pyarrow + numpy, column pruning, window filtering), 2 CPU / 2 GiB | `work/alternative/promo_report_lowmem.py` | ✅ 54.8 s, peak 2.00 GiB (at the limit) | ❌ OOM after 131 s; ✅ 158.3 s on 4 CPU / 6 GiB, again at the limit |
| C. Spark local mode + Iceberg, 4 CPU / 6 GiB | `./kloudkart rebuild --full` / `--month` | ✅ laptop: rebuild **919.5 s** median warm (worst 1,156.3 s), month **128.9 s**; development machine: 492 s and 72.9 s | ✅ correct and reconciled; development machine: rebuild **1,668 s (misses 20 min)**, month **136.4 s (holds 3 min)**; laptop: rebuild **7,294 s (2 h 2 min), measured**, month unfinished after > 209 s (lower bound; both miss) |

A's memory grows by 0.31–0.32 GiB per million events: about 35 GiB at 1× and 100 GiB at 3× (extrapolated). B's
report matches Spark's promotion table on all 74 promotions and 16 metrics at 1× and at 3× (`tools/compare_alt.py`,
0 differences). Evidence: `docs/runtime_report.md`, `work/evidence/baseline/`, `work/evidence/alternative/`,
`work/evidence/final/`, `work/evidence/local/final/` (laptop), `work/evidence/volume_3x/`.

## Decision

We run the curated history on Spark in local mode inside the one pinned 4 CPU / 6 GiB container, writing Iceberg
tables, and we do not move to a multi-machine cluster. The margin is thin on a laptop-class host: a typical rebuild
reaches the 20-minute limit at about 1.3× today's volume (about 2.2× on the development machine). The answer then, or
sooner, is a larger single machine, not a cluster.

## Alternatives considered

### Alternative A: Keep Adwoa's Pandas script, on the laptop or a bigger one

- **How it would work:** Run the existing script unchanged, on the 2 GiB laptop or a 6 GiB machine.
- **Why it is attractive:** No new code; Adwoa already knows it.
- **Why rejected:** It loads everything into memory. Measured: it survives scale 0.04 on 2 GiB and 0.1 on 6 GiB,
  so a machine three times larger reaches 10% of today's history. Its numbers are also wrong where it does run
  (`docs/data_findings.md`).

### Alternative B: A careful single-machine rewrite (no Spark)

- **How it would work:** Read only the needed columns with pyarrow, filter to promotion and comparison windows,
  aggregate with numpy.
- **Why it is attractive:** At 1× it gives the right numbers in 55 s with no JVM, on the laptop.
- **Why rejected:** It sits at 100% of its memory limit (the first attempt was OOM-killed), it fails at 3× on
  2 GiB, and it cannot spill. It answers one question only: no curated history for Adwoa's SQL, no month
  reprocess, no time travel for Finance's before/after, no schema or partition evolution. Those come from the
  table format, which needs an engine that writes it. Kept as an independent cross-check.

### Alternative C: A multi-machine cluster

- **How it would work:** The same Spark program on several workers with shared storage.
- **Why it is attractive:** Room for 3× and beyond; the code does not change, only the launch settings.
- **Why rejected:** At 1× both targets hold on one machine (on the laptop with 23% of the rebuild budget to spare at
  the median, 4% on the slowest run). At 3× the rebuild needs about 1.4× the compute of the development machine
  (1,668 s / 1,200 s). On the laptop it took 7,294 s, because its de-duplication ran out of memory and spilled
  62 GiB, so memory matters first. A single machine with more cores and memory covers
  that without shared storage, cluster operations or network shuffles.

## Consequences

- **What this buys:** Processing that does not need the data to fit in memory (1× rebuild: 8.7 GB of shuffle and
  1.3 GB of spill inside 6 GiB), correct and reconciled at 3× where single-process code dies; Iceberg's history,
  time travel and evolution; the same program can move to a cluster by changing settings, not code.
- **What this costs:** About 15 minutes of a 4-CPU container per full rebuild on the laptop (8 on the development machine) against about 1 minute for B's
  report-only run; a JVM, a container image, table maintenance and a runbook to operate; fixed start-up of about
  10 s per job.
- **What it costs the client if I am wrong:** If growth is faster than expected, or the upgrade is late, rebuilds
  exceed 20 minutes before the machine is upgraded. On the laptop that is close already: one first run took 1,229 s. Monthly updates still hold at 3×, and the numbers stay correct; only the full rebuild
  is late.
- **What would make me revisit this:** Volume past about 1.3× today on a laptop-class host (1,200 / 919.5 s), or
  about 2.2× on the development machine (1,200 s / (1,668 s / 3)); any laptop run over 20 minutes. Disk running out first (the 3× rebuild peaks
  at +29 GB of shuffle). More memory per core is part of the 3× answer: raising parallelism on 6 GiB was
  OOM-killed (`docs/postmortems/2026-12-13-oom-kill-3x-tuning.md`).

## What this survives

- **3× volume:** every raw row reconciled (323,925,352 raw = 322,632,715 curated + 1,292,637 duplicates), the
  promotion table identical to the independent single-machine version, the month target held even straight after a
  container restart (138.7 s), on the development machine.
- **A first run after a machine reboot:** one month in 163.8 s at 1×, still under 3 minutes.
- **Losing the speed argument entirely:** if only the promotion report mattered and volume stayed flat, B would be
  the cheaper choice, and it is kept in the repository so that switch costs nothing.
