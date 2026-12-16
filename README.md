# CancelScope: hotel booking cancellation insight report

An analysis of 87,396 hotel bookings (August 2015 - January 2017) answering one question for a
revenue manager: which booking profiles cancel most, how sure are we, and where should revenue
protection be spent next season?

The deliverable is an insight report, not a model. Every claim below carries its evidence, its
sample size and its caveat, and the one finding that was tested on data never used to explore it
is labelled VALIDATED while the rest stay EXPLORATORY.

## Headline

- **27.49%** of the 87,396 de-duplicated bookings were cancelled. The raw file has 119,390 rows;
  31,994 duplicates were removed first, and that removal alone moves the rate from 37.04% to
  27.49%, which is why it comes before anything else.
- **City 30.0% against Resort 23.5%** (n = 53,428 and 33,968): a 6.6 pp gap, p = 8.5e-71,
  confirmed by a 5,000-shuffle permutation test at p = 0.0002.
- **Lead time is the clearest pattern**: 8.4% cancelled at 0-7 days, 25.4% at 8-30, 32.0% at
  31-90, 35.0% at 91-180, 39.7% at 181+. This is the one finding **VALIDATED** on 2017 arrivals
  that were never used to explore it: 41.3% against 18.2%, p below 1e-300.

## The findings, with their limits

| Finding | Number | Status | Caveat |
| --- | --- | --- | --- |
| City vs Resort | 30.0% vs 23.5%, 6.6 pp, CI -7.37 to -5.94 | EXPLORATORY | association only; 2017 is a partial year |
| Lead time | 8.4% at 0-7 days rising to 39.7% at 181+ | **VALIDATED** | 2017 covers January onward only |
| Non-refundable deposits | 94.7% (n = 1,038) vs 26.7% with no deposit | EXPLORATORY | 1.2% of the file; deposit type is chosen, not assigned |
| Market segment | Online TA 35.4%, Groups 27.0%, Offline TA 14.9%, Direct 14.7%, Corporate 12.1% | EXPLORATORY | lowest rate is not a "safe" segment |
| Hotel gap inside segments | mean within-segment gap 3.2 pp, positive in 4 of 6 segments | EXPLORATORY | one confounder checked, not all |
| Season | August 32.2% and July 31.8% vs November 21.1% | EXPLORATORY | January 2017 is a partial month |

## Two traps this report avoids

1. **`reservation_status` and `reservation_status_date` are excluded.** They record the outcome
   itself, so any comparison using them is circular. `is_canceled` is never an input to a
   comparison about cancellation.
2. **P(cancel | group) is not P(group | cancel).** Non-refundable bookings cancel at 94.7%, but
   they are only 4.1% of all cancellations. No-deposit bookings cancel at 26.7% and are 95.8% of
   all cancellations. Both numbers are reported, because a policy aimed at the first group would
   miss almost all of the problem.

## Files

- `EDA_REPORT.md` - the report itself, finding by finding
- `analysis_plan.md` - questions, definitions, hypotheses and exclusions, fixed before analysis
- `findings_log.csv` - one row per finding: claim, evidence, sample size, status, caveat
- `eda.py`, `check_data.py` - the analysis and the data checks
- `figures/` - nine figures, one per finding, plus an exploratory HTML view
- `outputs/data_check.json` - row counts, duplicates, missingness
- `ai_log.md` - where AI assistance was used and what was checked by hand

## Reproduce

```bash
pip install pandas numpy matplotlib scipy
python check_data.py     # row counts, duplicate removal, missingness
python eda.py            # figures and the numbers quoted above
```
