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

## The three-way check of every suggestion

Each suggestion was checked for (a) does the column exist, (b) do the numbers and group sizes
support it, (c) does the wording overclaim.

| # | Column exists? | Numbers and group sizes | Wording | Verdict |
| --- | --- | --- | --- | --- |
| 1 | Yes, `deposit_type` and `is_canceled` | The 93.0% is right (652 of 701) but the group is 701 bookings, 1.3% of the exploration rows, and the suggestion reads the direction backwards: non-refundable bookings cancel *more*, not less | "should stop taking non-refundable bookings to cut cancellations" is a causal instruction the data cannot support | **REJECTED**: the rate is real, the direction and the recommendation are not |
| 2 | Yes, `lead_time` banded | 8.6% at 0-7 days (n=12,848) against 34.8% at 181+ days (n=6,231), both far above the 100-booking floor | "a reminder at 30 days should cut cancellations" is a causal claim about an untested intervention | **ACCEPTED for the association, REWORDED**: the report states the association and lists the reminder as a next step to test |
| 3 | Yes, `market_segment` | Corporate 11.4% (n=2,976), Online TA 32.5% (n=31,046) | "safe segment" overstates a rate on a 2,976-booking slice | **ACCEPTED, REWORDED** to "lowest cancellation rate among the large segments" |
| 4 | Yes, `is_repeated_guest` | 9.8% for repeat guests (n=2,047) against 25.6% for others (n=53,657) | The claim is descriptive, not causal | **ACCEPTED** |
| 5 | Yes, `arrival_date_month` | August 29.3% (n=6,876) against November 21.1% (n=4,995): the seasonal pattern is real | "caused by guests finding cheaper holidays elsewhere" invents a reason the file cannot show | **REJECTED**: keep the pattern, drop the cause |

Three of the five suggestions changed before use: one rejected outright, one rejected for its
cause, one reworded from "safe" to a rate statement, and one causal phrase removed from an
otherwise usable finding.

## Revision note, 23 December 2026

Every number in this log was recomputed on the exploration scope used by the final report, the
55,704 de-duplicated bookings arriving in 2015 and 2016, after the 2017 holdout was removed from
the exploration. The verdicts did not change; the figures did, and they now match `EDA_REPORT.md`
and `findings_log.csv` exactly. The AI assistance in this revision was the same kind as before:
proposed wording and suggested fixes, checked against the data by hand before use.
