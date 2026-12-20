# Memo to Nana

**From:** Maame Ayisi, Data engineering
**Date:** 17 December 2026
**Subject:** What two years of promotions actually did, and whether we need a cluster

## What I found

**All 74 promotions since October 2024 brought in more money than the same hours on comparable ordinary days,
after paying for their discounts and free gifts.** Each one beat even its best comparison day. This is revenue,
not profit: we have no product costs.

The report used so far got many promotions badly wrong, in both directions, so decisions based on it should be
revisited:

| Problem in the records | Effect on the old report |
|---|---|
| The new storefront (July 2025) names shopper actions differently | 43 of 74 promotions showed zero visitors |
| November 2025's orders were sent to us twice | Black Friday 2025 looked twice its size: GHS 37.0M reported, GHS 17.9M real |
| For 14 months, app orders were time-stamped an hour late | 21,855 orders (GHS 52.5M) fell outside the sales they belonged to |
| Returned goods were counted as sales | GHS 14.7M of promotion revenue for goods that came back |

Per promotion, corrected revenue differs from the old report by −52% to +40%.

**Finance's corrections** changed one promotion: the 17 March 2026 fashion sale's app discounts had not been
recorded. With them, its revenue falls from GHS 2.57M to GHS 2.27M (−GHS 307,126). It still pays for itself.
Seven of Finance's 1,891 corrections were not applied: two were repeats, and five point to order numbers that do
not exist.

## What I built

| What you asked for | Status | Evidence |
|---|---|---|
| One cleaned, trusted history Adwoa can query | Done | Every one of 107.9M shopper records and 5.3M order lines is kept or set aside with a stated reason |
| Each promotion against comparable ordinary days | Done | Same hours on the nearest same-weekday days before and after, skipping other promotions and the July 2025 outage |
| Finance's corrections, with before and after | Done | Original and corrected values both kept; each corrected line says why; any earlier version can be shown |
| Full rebuild in under 20 minutes | Met, narrowly | About 15 minutes; the slowest run took just over 19 |
| One month redone in under 3 minutes, others untouched | Met | About 2 minutes; 2½ straight after a restart |
| Adwoa's new 90-day, by-day, by-category questions | Done | A ready-made daily summary answers them in under a tenth of a second |

## What I recommend

1. **Do not pay for a cluster, but plan a larger machine now.** One ordinary machine does all of the above today,
   with little to spare: about 30% more data will push a full rebuild past 20 minutes. At triple today's data the
   figures stay correct, but on this machine a full rebuild took two hours (tested), and redoing one month was
   still unfinished after 3½ minutes. The fix is one larger machine, with much more memory first and more processing power,
   not a cluster, which would add cost and running effort we do not need.
   Bigger laptops would not have rescued the old report: it still ran out of memory on a machine three times larger.
   A slimmed-down version of it fits a laptop today, but only just, and fails at triple.
2. **Revisit decisions on Black Friday 2025 and the November 2025 flash sales**: they were judged on inflated numbers.
3. **Ask the app team** to confirm the one-hour delay (March 2025 to April 2026) is fixed for good. If it returns,
   the update stops instead of publishing shifted numbers.
4. **Ask Finance** to resolve the five corrections for orders that do not exist.

## What I could not stand behind

- **Profit.** Without product costs and campaign spend, "pays for itself" means revenue after discounts and gifts.
- **The newest promotions.** Recent orders are still "pending"; about 1 in 11 later turns out cancelled or returned,
  so the latest results will shrink a little.
- **Unusual comparison days.** No holiday calendar was provided, so a holiday next to a promotion could flatter or
  hide its lift.
- **One reseller account is 35% of all sales**, in and out of promotions alike. It does not inflate the lifts, but it
  distorts any "average basket" figure, so it is shown separately.
