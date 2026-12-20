# Data findings — Kloud Kart

## Summary

Every raw export the generator wrote for `cohort_1` at scale 1.0 was profiled, not sampled: 9,229 clickstream
files, 25 order exports and 3 reference/correction files, October 2024 to September 2026 (`./kloudkart diagnose`,
634 s; `work/evidence/diagnosis/history.json`). Fourteen findings are listed below, most dangerous to Nana's
promotion decision first, then eight things that look wrong but are not.

Every raw row is accounted for: 107,923,388 raw events = 107,493,893 curated + 429,495 re-sent copies, and
5,310,290 raw order lines = 5,089,479 curated + 220,811 superseded copies. Nothing is unexplained.

How much each problem moves the promotion numbers was measured, not estimated. `work/experiments/impact.py`
replicates Adwoa's report exactly (74/74 promotions, 0 differences against her own CSV at scale 0.1), then fixes one
problem at a time. The last step equals the published `kk.promo_performance` exactly (0 promotions differ).
Evidence: `work/evidence/impact/history.json`, `history_summary.md`, `scale_0.1_replica.json`.

| Step (cumulative), all 74 promotions | Views | Cart adds | Purchases | Orders | Revenue (GHS) | Promotions changed |
|---|---|---|---|---|---|---|
| A. Adwoa's script as written | 1,924,257 | 264,640 | 372,519 | 180,607 | 450,929,603 | – |
| B. + both storefronts' event names (F-01) | +3,623,844 | +497,202 | 0 | 0 | 0 | 43 |
| C. + re-sent duplicate events removed (F-07) | 0 | 0 | 0 | 0 | 0 | 0 |
| D. + latest export of each order line only (F-02) | 0 | 0 | 0 | −472 | −40,721,448 | 4 |
| E. + app one-hour payment lag removed (F-03) | 0 | 0 | 0 | +21,855 | +52,544,286 | 43 |
| F. + returned orders not counted as sales (F-05) | 0 | 0 | 0 | −6,358 | −14,728,096 | 74 |
| G. + Finance discount corrections (F-04) | 0 | 0 | 0 | 0 | −307,126 | 1 |
| **Published (= G)** | **5,548,101** | **761,842** | **372,519** | **195,632** | **447,717,219** | |

The total moves by under 1%, which hides how much single promotions move: Black Friday 2025 falls from GHS 37.0M
to 17.9M (−51.7%), FS2511C falls 45%, FS2601C rises 29.5%, FS2602C rises 35.8%, and 43 of 74 promotions show zero
views in Adwoa's report. Per promotion: `work/evidence/impact/history_summary.md`.

## Reconciliation

The full rebuild writes these figures to `kk.reconciliation` and stops if they do not balance. Source: the final
full rebuild, `work/evidence/final/full_warm3_recon.txt`; the same figures as the first build and every other final
run.

| Stage | Rows | Delta | Reason |
|---|---|---|---|
| Clickstream, raw (file footers) | 107,923,388 | — | 9,229 files, including the re-send file |
| Clickstream, curated `events` | 107,493,893 | −429,495 | Re-sent copies of events already received; one row per `event_id` kept (F-07) |
| Order lines, raw (file footers) | 5,310,290 | — | 25 exports, including the January 2026 re-export of November 2025 |
| Order lines, curated `order_lines` | 5,089,479 | −220,811 | Older export of a re-exported line; the latest export is kept (F-02) |
| … of which time moved back one hour | 1,274,179 | 0 | App payment lag corrected, row kept (F-03) |
| … of which discount corrected by Finance | 1,884 | 0 | Finance correction applied, row kept, reason recorded (F-04) |
| Finance corrections, raw | 1,891 | — | `corrections/finance_corrections.csv` |
| Finance corrections, applied | 1,884 | −7 | 2 exact repeats (`duplicate_row`); 5 for order lines that do not exist (`no_such_order_line`) (F-14) |
| Products | 1,200 | 0 | — |
| Promotions | 74 | 0 | — |

Checks that must be zero, and are: order lines with no purchase event, unexplained order-to-purchase gaps, unknown
products, unknown event names, corrected lines without a reason. As a cross-check, 107,493,893 curated events is
exactly the event total the generator printed for this cohort and scale (`work/evidence/generation/history_1.0.log`).

## Findings, ranked by risk

### F-01: The storefront switch renamed the events — Severity: Critical

- **What it is:** On 13 Jul 2025 the new platform replaced the legacy storefront. `page_view` / `cart_add` became
  `view` / `add_to_cart` (legacy: 26,462,803 page_view rows; platform: 54,353,439 view and 7,415,279 add_to_cart).
  Timestamps went from local wall-clock to UTC, prices from cedis to pesewas (F-08), anonymous visitors from null to
  customer 0 (F-09), and an `app_version` column appeared.
- **How I detected it:** Value counts of `event_type` per source system; comparing the Parquet footers of the two
  file families (`work/pipeline/kloudkart/ingest/contracts.py`).
- **Scale:** 43 of 74 promotions, every one after the switch.
- **Effect on the client's number:** Adwoa's report counts only the legacy names, so those 43 promotions show
  **0 views and 0 cart adds**; the funnel is blank for the whole platform era. Fixing it adds 3.62M views and
  0.50M cart adds inside promotion windows.
- **What I did about it:** Both vocabularies map onto one (`view`, `cart_add`, `search`, `wishlist`, `purchase`);
  the raw value is kept for lineage. An unknown event name stops the run before anything is published (unit test
  `test_unknown_event_type_stops_the_run`).
- **Residual risk:** A third vocabulary would stop the run, not slip through; someone has to map it
  (`docs/runbooks/recovery.md`, schema change).

### F-02: November 2025 was exported twice — Severity: Critical for Black Friday

- **What it is:** 220,811 November 2025 order lines are in both the 2025-12-02 export and the 2026-01-05 re-export.
  31,012 changed status between the two, always `pending` → final (the re-export: 199,934 delivered, 13,212
  cancelled, 7,665 returned). No other value changed.
- **How I detected it:** Duplicate `(order_id, line_no)` keys across export folders, then comparing the copies
  column by column.
- **Scale:** 220,811 lines; 4 promotions.
- **Effect on the client's number:** Counting both copies overstates revenue by GHS 40.7M. **Black Friday 2025 shows
  GHS 37.0M instead of 17.9M**: the year's biggest promotion looks twice as good as it was. Keeping the first copy
  instead would leave 31,012 lines stuck at `pending`.
- **What I did about it:** The latest export of each line wins; `superseded_copies` records how many older copies
  were replaced (ADR-003).
- **Residual risk:** A later export that is worse than an earlier one would win too; time travel allows a
  roll-back.

### F-03: App payments were recorded one hour late for 14 months — Severity: High

- **What it is:** From 1 Mar 2025 to 30 Apr 2026, app orders were stamped about an hour after the customer's purchase
  event. Order minus purchase time was p01/p50/p99 = 3,605/3,624/3,658 s, against 5/24/58 s before and after, and on
  web and WhatsApp throughout.
- **How I detected it:** Joining every order to its own purchase event (all have one) and profiling the gap by
  channel and month.
- **Scale:** 724,621 orders, 1,274,179 curated order lines.
- **Effect on the client's number:** Flash sales last two hours, so an hour's shift pushes about half of the app
  orders out of their own window. Fixing it puts **21,855 orders and GHS 52.5M back into the promotions they belong
  to**, across 43 promotions.
- **What I did about it:** Per order, not by date: an app order moves back one hour only if its own purchase event
  is 3,600 ± 600 s earlier. A date rule alone would wrongly move 27 genuine orders from the first hour of
  1 May 2026. The recorded time stays in `order_ts_recorded` and the line is marked `gateway_shift_fixed`. Any other
  unexplained gap over 5 minutes stops the run (unit tests cover shifted, normal and boundary cases).
- **Residual risk:** If the app team's fix regresses, the run stops rather than shifting silently; the cause still
  needs confirming with them.

### F-04: FS2603A's app orders lost their discount — Severity: High for one promotion and for trust

- **What it is:** In the 17 Mar 2026 Fashion flash sale (18:00–20:00), all 1,884 app lines were exported with a
  discount of 0.00. Finance's correction list gives the right discounts: GHS 347,582.51 in total.
- **How I detected it:** Promotion-coded lines with zero discount, grouped by channel (only this promotion and
  channel); 1,884 of 1,884 matched to the correction list.
- **Scale:** 1,884 lines in one promotion.
- **Effect on the client's number:** FS2603A's net revenue was overstated by GHS 307,126; the rest of the
  GHS 347,582.51 falls on lines later cancelled or returned, which are not sales anyway. Time travel shows
  GHS 2,574,131 before the correction and 2,267,005 after (tags `fc-2026-09-18-before/-after`). The promotion
  still pays for itself.
- **What I did about it:** Applied from Finance's list; the exported discount is kept beside the effective one,
  and every corrected line carries its reason (change request CR-1). Every rebuild re-applies it (ADR-003).
- **Residual risk:** Other zero discounts that Finance has not listed would stay uncorrected; none were found.

### F-05: Returned orders were counted as sales — Severity: Medium

- **What it is:** 158,437 curated lines (GHS 185.6M) are `returned`. Adwoa's report drops `cancelled` but keeps
  `returned`.
- **How I detected it:** Reading the report's status filter against the status values present: the script drops
  only `cancelled` (`analyst_promo_report.py`, line 65), while `returned` lines exist (`status_overall` in
  `work/evidence/diagnosis/history.json`).
- **Scale:** All 74 promotions.
- **Effect on the client's number:** GHS 14.7M of promotion revenue was for goods that came back.
- **What I did about it:** `counts_as_sale` = status not in (cancelled, returned). Returned lines stay in the table,
  flagged.
- **Residual risk:** Returns that arrive after the last export are not yet visible (see F-06).

### F-06: Recent orders are still "pending" — Severity: Medium (a standing risk, not an error)

- **What it is:** About 70% of lines are `pending` when the order is 2–6 days older than its export, 0% at 7 days
  or more. 554,092 curated lines (GHS 698.4M) still carry the status from their only export.
- **How I detected it:** Status share by the gap between order date and export date (`pending_by_days_before_export`
  in `work/evidence/diagnosis/history.json`).
- **Scale:** 554,092 lines, concentrated in the most recent weeks of each export.
- **Effect on the client's number:** November 2025, the only re-exported month, shows how pending lines end:
  28,123 delivered (90.7%), 1,751 cancelled (5.6%), 1,138 returned (3.7%). So about 1 pending line in 11 is not a
  sale, and the newest promotions are overstated until the next export.
- **What I did about it:** Pending counts as a sale (not yet cancelled); the share is reported so recent
  promotions are read with care. A later export replaces the status automatically (F-02 rule).
- **Residual risk:** Only a future export resolves it.

### F-07: One day of platform data was sent twice — Severity: Low for promotions, high for daily trends

- **What it is:** `ingest_date=2026-02-16/part-00001-resend.parquet` repeats 429,495 events (124 from 9 Feb, 141,611
  from 10 Feb, 142,290 from 11 Feb, 145,180 from 12 Feb, 290 from 13 Feb 2026). Every copy is identical to its
  original (0 differ).
- **How I detected it:** Duplicate `event_id`s across files, then an all-column comparison of each pair.
- **Scale:** 429,495 events over 5 days.
- **Effect on the client's number:** No promotion window falls on those days, so promotion results do not change
  (step C = 0). Daily figures would double: 10 Feb shows 283,530 raw events against 141,919 real ones, and the same
  for 11 and 12 Feb. Any daily trend, and any comparison day chosen from these dates, would be wrong.
- **What I did about it:** One row per `event_id`, chosen deterministically (ADR-003).
- **Residual risk:** A re-send that differs from its original would keep one version; the diagnosis reports that
  case (`dup_non_identical`, 0 today).

### F-08: Prices changed unit at the switch — Severity: Low for the report, critical for anything using prices

- **What it is:** Platform prices are integer pesewas (`price_pesewas` 2399 for a 23.99 GHS product); legacy prices
  are cedis.
- **How I detected it:** Footer types per file family (schema contracts, `work/pipeline/kloudkart/ingest/contracts.py`);
  shown price against the catalogue's list price (`event_price_to_list_ratio`,
  `raw_platform_price_pesewas_sample_vs_list` in `work/evidence/diagnosis/history.json`).
- **Scale:** Every platform-era event with a price.
- **Effect on the client's number:** Adwoa's report does not use event prices, so it is unaffected today. Any
  "average price shown" across the switch would be 100× too high for the platform era.
- **What I did about it:** Converted exactly to cedis as a decimal. The audit checks the mean shown/list price ratio
  per arrival folder and stops the run outside 0.5–1.05 (unit test `test_price_unit_change_stops_the_run`).
- **Residual risk:** A unit change smaller than the check's band would pass; none is plausible.

### F-09: Customer identity changed format — Severity: Low today, high for customer analysis

- **What it is:** Anonymous visitors are null in 11,048,623 legacy events and customer 0 in 22,725,749 platform
  events. Order customers are digits in legacy exports (1,594,772 lines) and `C0000123` text in platform exports
  (3,715,518 lines).
- **How I detected it:** Footer types per family; customer value counts (`customer_id_formats`,
  `legacy_customer_null_rows`, `platform_customer_zero_rows` in `work/evidence/diagnosis/history.json`).
- **Scale:** Every row after the switch.
- **Effect on the client's number:** Counted naively, customer 0 is the "biggest customer" with 22.7M events, and
  order and event customers do not join across the switch.
- **What I did about it:** Anonymous is null everywhere; platform ids are parsed to the same number
  (`^C(\d{7,})$`); anything that does not parse stops the run. The raw text is kept for lineage.
- **Residual risk:** None known.

### F-10: Events arrive late — Severity: Low, but it breaks month-by-month processing

- **What it is:** Platform events arrive 0–7 days after they happen (62.9M the same day, 7.9M one day late, 124
  seven days late). Legacy monthly folders hold 158,061 events from the previous month. In total 503,672 events
  sit in a later month's folder.
- **How I detected it:** Event date against arrival folder date (`arrival_delay_platform_days`,
  `legacy_folder_vs_event_month`, `events_landing_in_later_month_folder` in `work/evidence/diagnosis/history.json`).
- **Scale:** 503,672 events.
- **Effect on the client's number:** A month rebuilt from its own folders only would miss up to 0.5M events, and the
  next month's rebuild would never pick them up.
- **What I did about it:** A month reprocess reads arrivals up to `KK_LATE_DAYS` (7) days after the month ends and
  keeps events by event time. The audit stops the run if anything arrives later. Reprocessing 2025-11, 2026-03,
  2026-04 and 2026-09 left every row identical (`work/evidence/month_reprocess/`).
- **Residual risk:** An export more than 7 days late stops the run until the window is widened.

### F-11: One account is a reseller — Severity: Context, not an error

- **What it is:** Customer 100001 has 37,135 lines with an average quantity of 109.9 (maximum 200). Every other
  customer has at most 7 units on a line.
- **How I detected it:** Quantity distribution by customer (`quantity_distribution`, `top_customers_by_quantity` in
  `work/evidence/diagnosis/history.json`).
- **Scale:** 35.4% of all counted sales; 34.9% of promotion-coded sales; 56.6% of FS2602A's revenue.
- **Effect on the client's number:** Its share is no higher in promotions, so it does not distort lifts. It does
  inflate any "average basket".
- **What I did about it:** Kept and flagged `is_bulk_buyer`; its revenue is shown separately per promotion
  (`bulk_buyer_net_ghs`).
- **Residual risk:** If the reseller stopped buying, total revenue would fall by a third whatever the promotions do.

### F-12: Free gifts are zero-priced lines — Severity: Context

- **What it is:** 11,637 `FREEGIFT` lines priced at 0.00, the only lines whose price differs from list price.
- **How I detected it:** Line price against list price (`unit_price_vs_list`, `free_gift_lines` in
  `work/evidence/diagnosis/history.json`).
- **Scale:** GHS 739,557 at list price inside promotion windows.
- **Effect on the client's number:** No revenue, so not an error, but a real cost: a report that ignores them
  overstates what a promotion earned.
- **What I did about it:** Kept and flagged `is_free_gift`; their list value is subtracted in the "pays for itself"
  test (ADR-005).
- **Residual risk:** List value is not cost; true gift cost needs product costs.

### F-13: The storefront was dark for two days at the switch — Severity: Context for baselines

- **What it is:** 12–13 Jul 2025 have 258 and 87 events, against about 150,000 on a normal day.
- **How I detected it:** Events per day (`events_per_day_around_cutover` in `work/evidence/diagnosis/history.json`).
- **Scale:** 2 days.
- **Effect on the client's number:** Used as comparison days, either would make any promotion look enormous.
- **What I did about it:** A comparison day must have at least 20% of the median day's events; "has events" is not
  enough, since both days have some (ADR-005).
- **Residual risk:** None known.

### F-14: Finance's list contains rows that cannot be applied — Severity: Low

- **What it is:** 2 exact repeats, and 5 "customer complaint refund" rows for orders that do not exist
  (`KK-94277295`, `KK-97696443`, `KK-97820888`, `KK-92266425`, `KK-91950602`; GHS 1,136 together).
- **How I detected it:** Matching every correction key to the curated order lines.
- **Scale:** 7 of 1,891 rows.
- **Effect on the client's number:** None while unapplied; if these are real refunds under different ids, revenue
  is overstated by up to GHS 1,136.
- **What I did about it:** Loaded with outcomes `duplicate_row` and `no_such_order_line` and not applied.
- **Residual risk:** Finance has to say whether they are typing errors or orders missing from the exports.

## Looked wrong, is not wrong

| Apparent problem | Why it looks wrong | Why it is actually fine |
|---|---|---|
| 5.4M events from **Lagos** | A city outside Ghana | Real cross-border shoppers: their behaviour per city matches other cities. Kept; no rule removes them |
| A **time-zone** error between the two storefronts | One records local time, the other UTC | The hour-of-day profiles are identical: Ghana is UTC+0 with no daylight saving. Converted explicitly anyway |
| 113 events **before** Oct 2024 and 470 **after** Sep 2026 | Outside the stated history | Late-night edges of the export window, in real folders. Kept; the curated total equals the generator's own count |
| Prices **below list** (p01 at 0.60–0.70 of list) | Looks like a unit or data error | Discounted prices shown to shoppers; never above list |
| 6,751,325 **searches with no product** | Looks like a failed join | A search is not about one product |
| **Tiny files**: 8,832 microbatch files under 1 MB | Looks like broken exports | A performance problem, not a data problem; fixed in the curated layout (ADR-002, ADR-004) |
| **Huge days** (Black Friday; December 2025 at 6.79M events) | Looks like a duplicated load | Real demand. A load-balancing concern (ADR-004), not an error |
| 11,643 orders with **twice as many purchase events as lines** | Looks like double-counted checkouts | Only in raw data: F-07's re-sent purchase events. In curated data every order's purchase events equal its lines |

## Could not verify

- **The generator's "truth".** It has an instructor-only truth option, which was not used, so these findings come
  from the data alone, not from an answer key.
- **Why 5 refund corrections do not match** (F-14): typing errors or orders missing from the exports. Finance has to
  say.
- **How the pending lines finally end** (F-06): only a future export can show it. November 2025 is the only evidence
  of the usual outcome.
- **Profit.** There are no product costs or campaign spend, so "pays for itself" is a revenue test after discounts
  and gifts, not a profit test.
