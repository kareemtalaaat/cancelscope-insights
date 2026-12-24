# CancelScope: Analysis Plan

Written before any analysis chart. The data check below was run first; nothing else had been
plotted when this plan was fixed.

## The business problem, in the manager's words

"We take about 119,000 bookings across a city hotel and a resort hotel, and roughly a third of
them cancel. I do not have the money to chase every booking, and I cannot put a non-refundable
deposit on every guest without losing good business. Tell me which kinds of booking cancel most,
how sure you are, and where a deposit or a reminder would earn its keep."

## Owner and decision

- **Owner:** the revenue manager for the two hotels.
- **Decision to support:** where to spend revenue-protection effort next season: which booking
  profiles should get a deposit or a reminder, and whether the city and resort hotels need
  different policies.

## Metric definitions

- **Cancellation rate** = bookings with `is_canceled = 1` divided by all bookings in the stated
  scope. Scope is always named with the number (for example "all de-duplicated bookings arriving
  in 2015-2016").
- **Median lead time** = median of `lead_time` in days, computed separately for cancelled and
  non-cancelled bookings. It answers "how far ahead do the bookings that cancel get made".
- **Effect size** for a comparison of two rates = the difference in percentage points, with a 95%
  confidence interval built from the unpooled standard error.

## Analytical questions

| # | Question | Metric | Scope | Comparison |
| --- | --- | --- | --- | --- |
| Q1 | Does the city hotel cancel more than the resort hotel? | Cancellation rate | Bookings arriving 2015-2016 | City Hotel vs Resort Hotel |
| Q2 | How does cancellation rate change with how far ahead the booking is made? | Cancellation rate | Bookings arriving 2015-2016 | Lead-time bands 0-7, 8-30, 31-90, 91-180, 181+ days |
| Q3 | Do deposit types differ in cancellation rate? | Cancellation rate | Bookings arriving 2015-2016 | No Deposit vs Non Refund vs Refundable |
| Q4 | Which market segments cancel most, and does the hotel gap survive inside each segment? | Cancellation rate | Bookings arriving 2015-2016 | Market segments, then market segment within each hotel |
| Q5 | Is cancellation seasonal by arrival month? | Cancellation rate | Bookings arriving 2015-2016 | Calendar month, January to December |
| Q6 | Which questions can this file not answer? | — | — | See below |

## What the data cannot answer

- **The cost of a cancellation to the hotel.** There is no price paid, no re-sale value and no
  occupancy loss in the file, so no euro figure can be attached to a cancellation.
- **Why a guest cancelled.** No reason field, no contact record, no competitor price.
- **Whether a deposit *caused* fewer cancellations.** Deposit type is chosen by the guest or the
  channel, not assigned at random, so any difference is an association.
- **Repeat behaviour across bookings.** Bookings are not linked to a person.
- **Revenue at risk.** `adr` is a nightly rate for the booking, not realised revenue.

## Hypotheses (exploratory, not conclusions)

These are expectations to test, written as statements that could be wrong. Each is linked to its
question and none is treated as a conclusion before the numbers are in.

- **H1 (Q2):** bookings made 91 or more days ahead cancel at a higher rate than bookings made
  within 30 days.
- **H2 (Q3):** non-refundable deposits are associated with a lower cancellation rate than no
  deposit.
- **H3 (Q4):** part of the city-versus-resort gap is explained by market-segment mix, so the gap
  should shrink inside market segments.

## Data check (run first, `check_data.py`)

- 119,390 rows and 32 columns; arrival months from August 2015 to August 2017.
- 31,994 duplicate rows (26.8%). The headline cancellation rate is **0.3704 with duplicates** and
  **0.2749 without**; the per-hotel rates are City 0.4173 / Resort 0.2776 with duplicates and City
  0.3004 / Resort 0.2348 without. **Decision: de-duplicate for all analysis**, because the
  duplicate rows are exact copies of the same booking record; both rates are reported so the
  choice can be checked.
- Missing values: `company` 112,593, `agent` 16,340, `country` 488, `children` 4. No column uses
  the text "NULL"; the blanks are read as "not applicable" (no company, no agent, no country
  recorded) and are kept as their own category rather than imputed.
- The third deposit type, `Refundable`, has only 162 bookings, below the 100-booking interpretation
  floor at segment level; it is reported but not interpreted.

## Columns excluded, and why

- **`reservation_status`** records the outcome itself (Canceled, Check-Out, No-Show), so using it
  would leak the answer into the analysis.
- **`reservation_status_date`** is the date that status was set, which happens after the outcome,
  so it is also excluded.
- `is_canceled` is the target of every comparison, never an input to one.

## Holdout rule

The years are split before anything is computed. Exploration uses the arrivals in **2015 and 2016**
only. The arrivals in **2017** are a holdout: they are read exactly once, at the end, by
`evidence.py`, for the single pre-written test of Q2, and are compared with the same calendar
months (January to August) from the exploration years. No figure, table or number in the report
comes from the 2017 rows except the holdout paragraph itself, and once the holdout has been read it
is not re-read.

## Revision note, 23 December 2026

The first hand-in explored on all de-duplicated bookings, including 2017, and then tested on 2017.
That contaminated the holdout, and the grader said so. The scopes in the table above were therefore
tightened to the 2015-2016 exploration years, the 2017 rows were removed from every exploratory
step, and the holdout check was rewritten to compare like months with like. The change is recorded
here rather than silently applied, and every number in `EDA_REPORT.md` was recomputed afterwards.

### The second pre-registered question (written 24 December, before it was run)

Question: among the 2017 arrivals, do repeat guests cancel less than first-time guests?
H0: the two rates are equal (two-sided, **alpha 0.01**). H1: repeat guests cancel less.
Why a different alpha: this is a second read of rows already used once, so the bar is raised.
What it cannot be: a clean holdout test. The disclosure is in EDA_REPORT.md under "What went wrong
earlier, stated plainly", and the result stays EXPLORATORY whatever it shows.
