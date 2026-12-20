Application `local-1797776540037` (kk-rebuild-full), wall 7,266.1 s, 77 stages; local mode, 4 CPUs / 6 GB container.

| stage | what | wall s | tasks | input MiB | shuffle read MiB | shuffle write MiB | spill mem MiB | spill disk MiB | task p50 s | task max s | max/p50 | % of executor time |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4 | $anonfun$withThreadLocalCaptured$2 | 4,114.3 | 64 | 0 | 11,444 | 12,497 | 63,680 | 8,182 | 52.91 | 118.20 | 2.2 | 29% |
| 7 | overwrite | 1,045.7 | 69 | 0 | 12,497 | 0 | 0 | 0 | 47.47 | 136.03 | 2.9 | 28% |
| 2 | $anonfun$withThreadLocalCaptured$2 | 450.7 | 621 | 45 | 0 | 11,444 | 0 | 0 | 0.41 | 32.07 | 78.4 | 13% |
| 39 | $anonfun$withThreadLocalCaptured$2 | 343.8 | 69 | 7 | 0 | 1,144 | 0 | 0 | 19.12 | 28.06 | 1.5 | 10% |
| 10 | collect | 120.4 | 69 | 7 | 0 | 1 | 0 | 0 | 6.74 | 12.43 | 1.8 | 3% |
| 18 | $anonfun$withThreadLocalCaptured$2 | 110.5 | 16 | 0 | 409 | 512 | 4,352 | 89 | 23.85 | 40.91 | 1.7 | 3% |
| 42 | $anonfun$withThreadLocalCaptured$2 | 99.0 | 64 | 0 | 1,144 | 4 | 0 | 0 | 5.52 | 10.20 | 1.8 | 3% |
| 22 | overwrite | 84.8 | 5 | 0 | 512 | 0 | 0 | 0 | 71.19 | 73.70 | 1.0 | 2% |
| 86 | $anonfun$withThreadLocalCaptured$2 | 77.9 | 69 | 7 | 0 | 24 | 0 | 0 | 3.70 | 10.01 | 2.7 | 2% |
| 15 | $anonfun$withThreadLocalCaptured$2 | 123.9 | 19 | 0 | 0 | 315 | 0 | 0 | 11.07 | 28.64 | 2.6 | 2% |
| 83 | $anonfun$withThreadLocalCaptured$2 | 59.0 | 69 | 7 | 0 | 0 | 0 | 0 | 3.04 | 7.63 | 2.5 | 2% |
| 13 | $anonfun$withThreadLocalCaptured$2 | 31.0 | 69 | 62 | 0 | 94 | 0 | 0 | 1.55 | 4.80 | 3.1 | 1% |

Totals over all stages: input 136 MiB, shuffle read 26,246 MiB, shuffle write 26,246 MiB, spill memory 68,032 MiB, spill disk 8,271 MiB.
