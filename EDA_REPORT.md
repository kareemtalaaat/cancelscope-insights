# CancelScope Hotel Booking Insight Report

## Summary

About 27.5% of the 87,396 de-duplicated bookings in this file were cancelled, and the two hotels
differ: City 30.0% against Resort 23.5% (6.6 percentage points, p = 8.5e-71, confirmed by a
5,000-shuffle permutation test at p = 0.0002). The clearest pattern is lead time, from 8.4%
cancelled at 0-7 days to 39.7% at 181+ days, and that finding held on 2017 bookings that were
never used to explore it.

## 1. Business Question

Which booking profiles cancel most, how sure are we, and where should revenue protection be
spent next season? Owner: the revenue manager for the city and resort hotels. The decision: which
profiles get a deposit or a reminder, and whether the two hotels need different policies.
Definitions, questions, hypotheses and the excluded columns are fixed in `analysis_plan.md`.

## 2. Data

- 119,390 rows, 32 columns; arrivals August 2015 to January 2017.
- 31,994 duplicate rows removed; **87,396 bookings analysed**. Cancellation rate 37.04% with
  duplicates and **27.49%** without (`check_data.py`).
- Missing: `company` 112,593, `agent` 16,340, `country` 488, `children` 4. No column uses the
  text "NULL"; blanks are read as "not applicable" and kept as their own category.
- Excluded: `reservation_status` (records the outcome itself) and `reservation_status_date` (set
  after the outcome). `is_canceled` is never an input to a comparison.

## 3. Findings

### City bookings cancel more than resort bookings (EXPLORATORY)
City 30.0% (n=53,428) against Resort 23.5% (n=33,968), a 6.6 pp gap; on the 2015-2016 scope used
for the test, City 27.7% (n=33,309) against Resort 21.0% (n=22,395), difference -6.65 pp with a
95% CI of -7.37 to -5.94 pp. Figure `figures/cancel_rate_by_hotel.png`, script `eda.py` section 4
and 8. Caveat: association only, and the 2017 slice is a partial year.

### Cancellations rise with how far ahead the booking is made (VALIDATED)
8.4% at 0-7 days (n=18,304), 25.4% at 8-30, 32.0% at 31-90, 35.0% at 91-180, 39.7% at 181+ days
(n=11,765). Figure `figures/cancel_rate_by_lead_band.png`, script `eda.py` section 4. The
pre-written holdout hypothesis (91+ days against 0-30 days, alpha 0.05) held on the untouched 2017
arrivals: 41.3% (n=13,124) against 18.2% (n=11,099), p below 1e-300, so the finding is labelled
**VALIDATED**. Caveat: 2017 covers January onward only.

### Non-refundable bookings cancel almost always (EXPLORATORY)
94.7% (n=1,038) against 26.7% with no deposit (n=86,251) and 24.3% refundable (n=107, below the
100-booking floor and not interpreted). Figure `figures/cancel_rate_by_deposit.png`, script
`eda.py` section 4. Caveat: 1.2% of the file, and the direction is the opposite of the intuition
that a deposit deters cancellation; deposit type is chosen, not assigned.

### P(cancel | group) and P(group | cancel) tell different stories
P(cancel | Non Refund) = 94.7% but P(Non Refund | cancel) = 4.1%; for no deposit the two are 26.7%
and 95.8%. They differ because the groups are very different sizes: a small group can cancel at a
high rate and still be a small share of all cancellations. Script `eda.py` section 5.

### Online travel agents cancel most among the large segments (EXPLORATORY)
Online TA 35.4% (n=51,618), Groups 27.0% (n=4,942), Offline TA/TO 14.9% (n=13,889), Direct 14.7%
(n=11,804), Corporate 12.1% (n=4,212). The two-booking "Undefined" segment is flagged as too small
to interpret. Figure `figures/cancel_rate_by_market_segment.png`, script `eda.py` section 4.
Caveat: this is the lowest rate among the large segments, not a "safe" segment.

### The hotel gap shrinks inside market segments but does not disappear (EXPLORATORY)
Overall gap 6.6 pp; inside the six segments that contain both hotels the gap stays positive in four
of them, with a mean within-segment gap of 3.2 pp (Groups 33.8% against 19.3%, Online TA 36.1%
against 33.9%, Direct 16.4% against 13.2%, Corporate 11.9% against 12.4%). Figure
`figures/confounder_market_segment_by_hotel.png`, script `eda.py` section 6. Caveat: market segment
is one candidate confounder; channel and country were not stratified.

### Cancellations peak for summer arrivals (EXPLORATORY)
August 32.2% (n=11,257) and July 31.8% (n=10,057) against November 21.1% (n=4,995) and January
22.1% (n=4,693). Figure `figures/cancel_rate_by_month.png`, script `eda.py` section 4. Caveat:
January 2017 is a partial month, so its point is less reliable.

### Median lead time is twice as long for cancelled bookings (EXPLORATORY)
80 days for cancelled bookings (95% bootstrap CI 78-81, n=24,025) against 38 days for the rest
(37-38, n=63,371), 2,000 resamples with seed 42. Script `eda.py` section 7. Caveat: medians, not a
distribution comparison; the two distributions overlap heavily.

### Uncertainty on the headline rate is tight (EXPLORATORY)
Overall 27.49% with a Wilson 95% CI of 27.19% to 27.79%, and a bootstrap CI of 27.19% to 27.78%
over 2,000 resamples: two independent methods agree to the fourth decimal. City 30.04% (29.65% to
30.43%), Resort 23.48% (23.03% to 23.93%). Script `eda.py` section 7.

### Deposit type and cancellation are not independent (EXPLORATORY)
Chi-square 2,381.0 on 2 dof, p below 1e-300, on counts of 86,251 / 1,038 / 107 bookings; the
smallest expected count is 29.4, above the 5-per-cell rule. Script `eda.py` section 8. Caveat: the
association is dominated by the small non-refundable group.

## 4. Limitations

1. The file has no price paid, no occupancy loss and no re-sale value, so no euro cost of a
   cancellation can be estimated.
2. There is no cancellation reason and no guest contact record, so no finding explains why a
   booking was cancelled.
3. Deposit type is chosen by the guest or channel, not assigned at random, so its association with
   cancellation is not a causal effect.
4. Bookings are not linked to a person, so repeat behaviour across stays cannot be followed.
5. 26.8% of the raw rows were exact duplicates; the analysis uses the de-duplicated file and reports
   both rates, but the decision changes the headline number by 9.5 percentage points.
6. The `Refundable` deposit group (107 bookings) and the `Undefined` market segment (2 bookings) are
   below the interpretation floor.
7. 2017 is a partial year, which weakens any statement about the 2017 season.
8. `adr` has extreme values (skew 10.9, minimum -6.38), kept as real booking patterns; a revenue
   analysis would need to handle them explicitly.

## 5. Next Steps

- Collect the cost of a cancellation per booking (lost room revenue, re-sale outcome) so the
  patterns here can be turned into money.
- Re-test the lead-time finding on a full later season, with the same pre-written alpha, before it
  is used in a policy.
- Run a controlled test of one intervention (a reminder at 30 days) and compare cancellation rates
  between the treated and untreated bookings, rather than assuming the reminder works.
- Ask the channel managers whether the non-refundable group is priced or screened differently, since
  1,038 bookings cannot explain a 94.7% rate on its own.
- Stratify by distribution channel and country, the two confounders this report did not check.

## 6. How to Reproduce

```bash
python check_data.py   # shape, missing values, duplicates, rates, per-hotel rates
python eda.py          # every number above, all figures, the HTML chart and findings_log.csv
```

Python 3.10.12, pandas 2.3.3, numpy 2.2.6, scipy 1.15.3, matplotlib 3.10.9, plotly 7.2.0. Data:
TidyTuesday 2020-02-11 `hotels.csv`, downloaded from the TidyTuesday repository into `data/`. Every
random step uses seed 42. Figures are saved at dpi 150 with `bbox_inches="tight"`. The interactive
chart is `figures/cancel_rate_lead_band_exploratory.html`.
