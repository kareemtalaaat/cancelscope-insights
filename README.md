# CancelScope: hotel booking cancellation insight report

An analysis of 87,396 hotel bookings answering one question for a revenue manager: which booking
profiles cancel most, how sure are we, and where should revenue protection be spent next season?

The deliverable is an insight report, not a model. Every claim carries its evidence, its sample size
and its caveat. Exploration uses the 55,704 arrivals in 2015 and 2016 only. The 31,692 arrivals in
2017 are a holdout, read exactly once at the end for one pre-written check, and every finding keeps
the label EXPLORATORY, including the one the holdout supported.

## Headline

- **24.97%** of the 55,704 exploration bookings were cancelled (13,912 of 55,704). Across the whole
  de-duplicated file the rate is 27.49%: the raw file has 119,390 rows and 31,994 duplicates were
  removed first, which alone moves the rate from 37.04% to 27.49%.
- **City 27.65% against Resort 21.00%** (n = 33,309 and 22,395): a 6.65 pp gap, 95% CI -7.37 to
  -5.94 pp, p = 8.5e-71, confirmed by a 5,000-shuffle permutation test at p = 0.0002.
- **Lead time is the clearest pattern**: 8.6% cancelled at 0-7 days, 23.9% at 8-30, 30.2% at 31-90,
  32.6% at 91-180, 34.8% at 181+. The pre-written check on the 2017 holdout held: 41.28% against
  18.24% (p below 1e-300), against 32.15% against 16.25% for the same calendar months in 2015-2016.

## The findings, with their limits

| Finding | Number | Status | Caveat |
| --- | --- | --- | --- |
| City vs Resort | 27.65% vs 21.00%, 6.65 pp, CI -7.37 to -5.94 | EXPLORATORY | association only |
| Lead time | 8.6% at 0-7 days rising to 34.8% at 181+ | EXPLORATORY, checked once on the 2017 holdout | one check on one partial season |
| Non-refundable deposits | 93.0% (n = 701) vs 24.1% with no deposit | EXPLORATORY | 1.3% of the rows; deposit type is chosen, not assigned |
| Market segment | Online TA 32.5%, Groups 26.4%, Offline TA/TO 14.0%, Direct 14.5%, Corporate 11.4% | EXPLORATORY | lowest rate is not a "safe" segment |
| Hotel gap inside segments | mean within-segment gap 4.1 pp, positive in 5 of 6 segments | EXPLORATORY | one confounder checked, not all |
| Season | August 29.3% and July 29.0% vs November 21.1% | EXPLORATORY | two seasons only |

## The holdout, stated plainly

The years are split before anything is computed: exploration on 2015-2016, holdout on 2017. The
2017 rows appear in no figure, no table and no number in the report except the holdout paragraph,
and they are read once by `evidence.py`. The test was written before the rows were touched, and it
compares like with like: the 2017 arrivals cover January to August, so the reference is the same
eight calendar months from the exploration years. The check held, the direction matched the
reference, and the finding still says EXPLORATORY, because one check on one partial season is a
check, not a validation.

## Two traps this report avoids

1. **`reservation_status` and `reservation_status_date` are excluded.** They record the outcome
   itself, so any comparison using them is circular. `is_canceled` is never an input to a
   comparison about cancellation.
2. **P(cancel | group) is not P(group | cancel).** Non-refundable bookings cancel at 93.0%, but they
   are only 4.7% of all cancellations. No-deposit bookings cancel at 24.1% and are 95.3% of all
   cancellations. Both numbers are reported, because a policy aimed at the first group would miss
   almost all of the problem.

## Files

- `EDA_REPORT.md` - the report itself, finding by finding
- `analysis_plan.md` - questions, definitions, the holdout rule and exclusions
- `findings_log.csv` - one row per finding: claim, evidence, sample size, status, caveat
- `eda.py` - the descriptive analysis, the figures and the interactive chart
- `evidence.py` - confidence intervals, the two hypothesis tests, the permutation check and the single 2017 holdout check
- `check_data.py` - row counts, duplicates, missingness
- `figures/` - nine figures, one per finding, plus an exploratory HTML view
- `outputs/data_check.json` - row counts, duplicates, missingness
- `ai_log.md` - where AI assistance was used and what was checked by hand
- `EXPLAIN_YOUR_WORK.md` - the written explanation of the work, its decisions and its limits

## Reproduce

```bash
pip install pandas numpy matplotlib scipy plotly
python check_data.py     # row counts, duplicate removal, missingness
python eda.py            # descriptive numbers, figures, the HTML chart, findings_log.csv
python evidence.py       # intervals, tests, permutation check, the single 2017 holdout check
```
