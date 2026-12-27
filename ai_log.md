# AI Log

**What was shared:** the column schema and a `describe()` summary only. No rows, no booking
identifiers, no guest data.
**Assistant:** the Instinct AI assistant, asked as a stand-alone question.

## The prompt

```text
Dataset: hotel bookings. Columns: hotel (City Hotel, Resort Hotel), is_canceled (0/1),
lead_time (days), arrival_date_year (2015-2017), arrival_date_month, stays_in_weekend_nights,
stays_in_week_nights, adults, children, babies, meal, country, market_segment,
distribution_channel, is_repeated_guest, previous_cancellations, previous_bookings_not_canceled,
reserved_room_type, assigned_room_type, booking_changes, deposit_type (No Deposit, Non Refund,
Refundable), agent, company, days_in_waiting_list, customer_type, adr, required_car_parking_spaces,
total_of_special_requests, reservation_status, reservation_status_date.

describe() summary of the numeric columns (de-duplicated, 87,396 bookings):
lead_time mean 79.89, sd 86.05, min 0, 25% 16, 50% 49, 75% 111, max 737
adr mean 106.34, sd 55.01, min -6.38, 50% 98.10, max 5400
is_canceled mean 0.2749
children mean 0.10, max 10
booking_changes mean 0.27, max 21
previous_cancellations mean 0.03, max 26
days_in_waiting_list mean 2.29, max 391

Give me five hypotheses worth testing, each naming the columns to use and the chart to draw.
```

## The reply, verbatim

```text
1. Deposit type drives cancellations. Non-refundable bookings show a 94.7% cancellation rate
against 26.7% with no deposit, so the hotel should stop taking non-refundable bookings to cut
cancellations. Columns: deposit_type, is_canceled. Chart: bar chart of cancellation rate by
deposit_type.

2. Lead time is the strongest lever. Cancellations rise from 8.4% for bookings made within a week
to 39.7% for bookings made 181+ days ahead, so a reminder at 30 days should cut cancellations.
Columns: lead_time (banded), is_canceled. Chart: bar chart by lead-time band, plus a line chart
by arrival month.

3. Corporate bookings are the safe segment: they cancel at 12.1% against 35.4% for online travel
agents. Columns: market_segment, is_canceled. Chart: sorted bar chart.

4. Repeat guests cancel less. Columns: is_repeated_guest, is_canceled. Chart: bar chart of rate by
repeat flag.

5. Summer cancellations are caused by guests finding cheaper holidays elsewhere, which is why
August peaks at 29.3%. Columns: arrival_date_month, is_canceled. Chart: line chart by month.
```

## What the reply could not know

The prompt carried the column names and a summary of the numeric columns. It carried **no
cancellation rate for any group** - not by deposit type, not by lead-time band, not by market
segment, not by month. Every rate the reply quotes therefore came from the assistant itself, not
from the prompt, and the check below tests each one against the file.

An earlier version of this log said the first suggestion had "the direction backwards". It did not:
the reply said non-refundable bookings cancel *more*, which is what the file shows. What was wrong
there was the numbers and the instruction built on them, and that is what the table now records.
The earlier version also repeated the reply's figures without marking them wrong, which made it read
as if the assistant had been handed data it never received. Both errors are corrected here rather
than left in place.

## The five suggestions, checked figure by figure

The figures in the "data" column are computed on the exploration rows (55,704 de-duplicated bookings
arriving in 2015-2016) by `evidence.py` section 7, which prints each comparison and writes the
verdict into `findings_log.csv`.

| # | Suggestion | Figure in the reply | What the data says | Right or wrong | Wording | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Deposit type drives cancellations | Non Refund 94.7%, No Deposit 26.7% | Non Refund 93.0% (n=701), No Deposit 24.1% (n=54,919) | both wrong | "should stop taking non-refundable bookings to cut cancellations" is a causal instruction, and the group is 4.7% of cancellations | **REJECTED**: the direction is right, the numbers and the recommendation are not |
| 2 | Lead time is the strongest lever | 8.4% at 0-7 days, 39.7% at 181+ | 8.6% (n=12,848), 34.8% (n=6,231) | both wrong | "a reminder at 30 days should cut cancellations" is a claim about an untested intervention | **ACCEPTED for the association, REWORDED**: the report states the association and lists the reminder as a next step to test |
| 3 | Corporate is the safe segment | Corporate 12.1%, Online TA 35.4% | Corporate 11.4% (n=2,976), Online TA 32.5% (n=31,046) | both wrong | "safe segment" overstates a rate on a 2,976-booking slice | **ACCEPTED, REWORDED** to "lowest cancellation rate among the large segments" |
| 4 | Repeat guests cancel less | no figure given | repeat guests 4.39% (n=1,368) against first-time guests 33.15% (n=30,324), z=22.33, p=2.0e-110, alpha 0.01, on the 2017 rows | no figure to check | the claim is descriptive, not causal | **ACCEPTED** as a question, answered by the second pre-written 2017 check |
| 5 | Summer cancellations are caused by cheaper holidays elsewhere | August 29.3% | August 29.3% (n=6,876) | the number is right | "caused by guests finding cheaper holidays elsewhere" invents a reason the file cannot show | **REJECTED** for the cause; the seasonal pattern is kept |

Four of the five suggestions changed before use: one rejected outright, one rejected for its cause,
one reworded from "safe" to a rate statement, and one kept only for its association. Four of the
five sets of figures were wrong, and one number out of the seven checked was right. The wrong ones are
close to the file's values without being them, which is what an estimated or recalled number looks
like rather than a computed one - which is exactly why every number here is recomputed before it is
used.

## Where the verdicts live

`findings_log.csv` carries one row per suggestion, with the label `AI-SUGGESTION`, the figures the
reply gave, the figures the data gives, and the verdict. Those rows are regenerated on every run of
`evidence.py`, so they cannot drift away from the numbers in the report.

## Revision note, 23 December 2026

Every number in this log was recomputed on the exploration scope used by the final report, the
55,704 de-duplicated bookings arriving in 2015 and 2016, after the 2017 holdout was removed from
the exploration. The verdicts did not change; the figures did, and they now match `EDA_REPORT.md`
and `findings_log.csv` exactly. The AI assistance in this revision was the same kind as before:
proposed wording and suggested fixes, checked against the data by hand before use.
