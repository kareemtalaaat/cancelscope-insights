# CancelScope: hotel booking cancellation insight report

An analysis of 87,396 hotel bookings answering one question for a revenue manager: which booking
profiles cancel most, how sure are we, and where should revenue protection be spent next season?

The deliverable is an insight report, not a model. Every claim carries its evidence, its sample size
and its caveat. Exploration uses the 55,704 arrivals in 2015 and 2016 only. The 31,692 arrivals in
2017 are a holdout, read twice by two pre-written checks at the end, and every finding keeps the
label EXPLORATORY, including the one the holdout supported.

## Data

- **File:** `hotels.csv` (119,390 rows, 32 columns), the "Hotel Booking Demand" data published
  through TidyTuesday on 2020-02-11.
- **Download location:** `https://github.com/rfordatascience/tidytuesday/tree/master/data/2020/2020-02-11`,
  saved to `data/hotels.csv` in this repository.
- **Citation:** Antonio, N., de Almeida, A., & Nunes, L. (2019). Hotel booking demand datasets.
  *Data in Brief*, 22, 41-49. https://doi.org/10.1016/j.dib.2018.11.126
- **Coverage:** arrivals from July 2015 to August 2017, so both end years are partial.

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
| Non-refundable deposits | 93.0% (n = 701) vs 24.1% with no deposit; 68.9 pp apart, CI 67.0 to 70.8 | EXPLORATORY | 1.3% of the rows and 4.7% of cancellations; deposit type is chosen, not assigned |
| Market segment | Online TA 32.5%, Groups 26.4%, Offline TA/TO 13.9%, Direct 14.5%, Corporate 11.4% | EXPLORATORY | lowest rate is not a "safe" segment |
| Customer type | Transient 27.2%, Contract 17.5%, Transient-Party 15.9%, Group 12.1% | EXPLORATORY | overlaps with market segment; Group is close to the 100-booking floor |
| Hotel gap inside segments | mean within-segment gap 4.1 pp, positive in 5 of 6 segments | EXPLORATORY | one confounder checked, not all |
| Season | August 29.3% and July 29.0% vs November 21.1% | EXPLORATORY | two seasons only |

## The holdout, stated plainly

The years are split before anything is computed: exploration on 2015-2016, holdout on 2017. The 2017
rows appear in no figure, no table and no number in the report except the two holdout paragraphs,
and they are read **twice**, both times by pre-written tests in `evidence.py`: the lead-time check
(two-sided, alpha 0.05) and the repeat-guest question (two-sided, alpha 0.01, a higher bar because
it is a second read). Both compare like with like: the 2017 arrivals cover January to August, so the
reference is the same eight calendar months from the exploration years. The lead-time check held and
the direction matched the reference. Because the rows were read twice, neither result is a clean
holdout test, and every finding still says EXPLORATORY.

## Two traps this report avoids

1. **`reservation_status` and `reservation_status_date` are excluded.** They record the outcome
   itself, so any comparison using them is circular. `is_canceled` is never an input to a
   comparison about cancellation.
2. **P(cancel | group) is not P(group | cancel).** Non-refundable bookings cancel at 93.0%, but they
   are only 4.7% of all cancellations. No-deposit bookings cancel at 24.1% and are 95.3% of all
   cancellations. Both numbers are reported, because a policy aimed at the first group would miss
   almost all of the problem.

## Files

- `EDA_REPORT.md` - the report itself, finding by finding, with its figures
- `analysis_plan.md` - questions, definitions, the holdout rule and exclusions
- `findings_log.csv` - one row per finding: claim, evidence, sample size, status, caveat, plus the
  five AI-suggestion checks
- `run_all.py` - runs the whole pipeline in order and writes `run.log`
- `eda.py` - the descriptive analysis, the figures and the interactive chart
- `evidence.py` - confidence intervals, the two hypothesis tests, the permutation check, the two 2017
  checks and the AI check
- `check_data.py` - row counts, duplicates, missingness, calendar coverage
- `figures/` - ten figures, plus the interactive HTML chart
- `outputs/data_check.json` and `outputs/describe.csv` - the data check and the numeric summary
- `ai_log.md` - the AI prompt, its reply, and every figure in that reply checked against the data
- `EXPLAIN_YOUR_WORK.md` - the written explanation of the work, its decisions and its limits

## Reproduce

One command, from a clean checkout with the data file in `data/`:

```bash
pip install pandas numpy scipy matplotlib plotly
python run_all.py     # check_data.py, then eda.py, then evidence.py, into run.log
```

Running it twice leaves `findings_log.csv` byte-for-byte identical, because `evidence.py` replaces
its own rows instead of appending a second copy.
