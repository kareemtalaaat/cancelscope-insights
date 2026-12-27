# CancelScope: Analysis Plan

Written before any analysis chart. The data check below was run first; nothing else had been
plotted when this plan was fixed.

## The business problem, in the brief's words

The brief sets the scene: Hotel Insight Group is a fictional company that runs a city hotel and a
resort hotel, and "its Revenue Manager tells you: 'Cancellations are hurting us. Fix it!'"

The brief then says what she actually has to decide: "which kinds of bookings to prioritise next
season for a reconfirmation call, a deposit request or a tighter cancellation policy". That decision
is what this analysis is for. The quote is the brief's line, not a reconstruction of it.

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
- **Interpretation floor** = a group with fewer than 100 bookings is reported but not interpreted.

## Analytical questions

| # | Question | Metric | Scope | Comparison |
| --- | --- | --- | --- | --- |
| Q1 | Does the city hotel cancel more than the resort hotel? | Cancellation rate | Bookings arriving 2015-2016 | City Hotel vs Resort Hotel |
| Q2 | How does cancellation rate change with how far ahead the booking is made? | Cancellation rate | Bookings arriving 2015-2016 | Lead-time bands 0-7, 8-30, 31-90, 91-180, 181+ days |
| Q3 | Do deposit types differ in cancellation rate? | Cancellation rate | Bookings arriving 2015-2016 | No Deposit vs Non Refund vs Refundable |
| Q4 | Which market segments and customer types cancel most, and does the hotel gap survive inside each segment? | Cancellation rate | Bookings arriving 2015-2016 | Market segments and customer types, then market segment within each hotel |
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
- **H2 (Q3):** non-refundable deposits are associated with a different cancellation rate from no
  deposit. The direction is left open on purpose: the deposit is normally read as a deterrent, and
  the data check below already hints that the file may not behave that way.
- **H3 (Q4):** part of the city-versus-resort gap is explained by market-segment mix, so the gap
  should shrink inside market segments.

## Data check (run first, `check_data.py`)

- 119,390 rows and 32 columns. Arrivals run from **July 2015 to August 2017** in calendar order, so
  both end years are partial. The month names are sorted by the calendar, not alphabetically.
- 31,994 duplicate rows (26.8%). The headline cancellation rate is **0.3704 with duplicates** and
  **0.2749 without**; the per-hotel rates are City 0.4173 / Resort 0.2776 with duplicates and City
  0.3004 / Resort 0.2348 without. **Decision: de-duplicate for all analysis**, because the
  duplicate rows are exact copies of the same booking record; both rates are reported so the choice
  can be checked.
- Missing values: `country` 488, `agent` 16,340, `company` 112,593, `children` 4. The file writes
  the **text `NULL`** into those three columns and pandas reads that text as missing by default, so
  they are missing values, not a category called "NULL". They are kept as their own category ("not
  recorded") and never imputed.
- Deposit groups on the exploration rows: **No Deposit 54,919 (98.6%), Non Refund 701 (1.3%),
  Refundable 84 (0.2%)**. The figure of 162 bookings for `Refundable` is the count of raw rows
  before de-duplication; after it there are 84, below the 100-booking interpretation floor, so
  Refundable is reported and not interpreted.

## Columns excluded, and why

- **`reservation_status`** records the outcome itself (Canceled, Check-Out, No-Show), so using it
  would leak the answer into the analysis.
- **`reservation_status_date`** is the date that status was set, which happens after the outcome,
  so it is also excluded.
- `is_canceled` is the target of every comparison, never an input to one.

## Holdout rule

The years are split before anything is computed. Exploration uses the arrivals in **2015 and 2016**
only. The arrivals in **2017** are a holdout, compared with the same calendar months (January to
August) from the exploration years.

The holdout is **read twice**, and both reads were written down before they were run:

1. the lead-time check (H1), two-sided at alpha 0.05;
2. the repeat-guest question, two-sided at alpha 0.01, with the higher bar because it is a second
   read of rows already used once.

Because of the second read, neither result is a clean holdout test, and neither is labelled
validated. No figure, table or number in the report comes from the 2017 rows except those two
paragraphs. The disclosure is repeated in `EDA_REPORT.md`, `README.md` and `EXPLAIN_YOUR_WORK.md`
so the three cannot drift apart again.

## Order of work, and where to check it

The plan and the data check were committed first, and the history shows the order rather than
claiming it: `e85a7c6` (plan and data check) comes before `ae57c24` (EDA), `2725652` (report, AI log,
finding log and figures) and the fix commits after them. `git log --oneline` lists the same order.

## Revision note, 23 December 2026

The first hand-in explored on all de-duplicated bookings, including 2017, and then tested on 2017.
That contaminated the holdout, and the grader said so. The scopes in the table above were therefore
tightened to the 2015-2016 exploration years, the 2017 rows were removed from every exploratory
step, and the holdout check was rewritten to compare like months with like.

## Revision note, 27 December 2026

Four statements in this plan were wrong and are corrected above rather than left standing: the
business problem quoted a manager's line that the brief does not contain, the coverage started in
August 2015 instead of July, the missing values were described as not being the text `NULL` when
they are, and the `Refundable` group was called 162 bookings when that is the raw-row count before
de-duplication. Nothing about the questions, the metric definitions or the holdout rule changed.
