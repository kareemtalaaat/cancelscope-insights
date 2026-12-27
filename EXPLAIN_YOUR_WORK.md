# Explain your work: CancelScope

A short written explanation of the work, the decisions behind it and its limits.

## What the project does

It is an analysis of hotel bookings, not a model. The question is which kinds of bookings cancel most, how sure we can be, and where to spend reconfirmation calls next season.

## The data

119,390 rows covering arrivals from July 2015 to August 2017, of which 31,994 are duplicates; removing them leaves 87,396 bookings. The years were split before anything was computed: 2015-2016 for exploration (55,704 bookings, 24.97% cancelled) and 2017 (31,692 bookings) held back and read twice at the end, by two tests written down before either ran.

## The numbers that matter

- **37.04% to 27.49%**: the cancellation rate before and after removing duplicates, which is a finding in itself.
- **27.65% against 21.00%**: city against resort bookings (n = 33,309 and 22,395), a 6.65 point gap with a 95% interval of -7.37 to -5.94 and a permutation check at p = 0.0002.
- **8.6% to 34.8%**: cancellation rises with the time between booking and arrival, from a week to more than six months.
- **93.0% against 24.1%**: non-refundable bookings cancel more, but they are only 4.7% of all cancellations, while bookings with no deposit are 95.3% of them.
- **41.28% against 18.24%**: the first pre-written check on 2017 (January to August) against the same calendar months of 2015-2016.
- **4.39% against 33.15%**: repeat guests against first-time guests on the 2017 rows, the second read, at alpha 0.01.

## Two decisions to defend

- `reservation_status` and `reservation_status_date` are excluded, because they record the outcome itself, so any comparison using them would be circular. `is_canceled` is never an input to a comparison about cancellation.
- The probability of cancelling inside a group is kept separate from the probability that a booking belongs to that group, and both are reported, so a policy does not chase a small group and miss the large one.

## How the AI suggestion was used

An AI assistant was given the column schema and a summary of the numeric columns only, and asked for five hypotheses. Its reply quoted group rates that the prompt did not contain, and four of those rates are wrong when checked against the file (93.0% and 24.1% for deposits, not 94.7% and 26.7%; 8.6% and 34.8% for lead time, not 8.4% and 39.7%; 11.4% and 32.5% for corporate against online travel agents, not 12.1% and 35.4%). One number was right (August 29.3%) and the cause it gave for it was invented. Every figure is marked right or wrong in `ai_log.md`, and all five verdicts are rows in `findings_log.csv`.

## Limitations, stated plainly

- These are associations, not causes: the data is not an experiment, and nothing was changed in order to measure an effect.
- The 2017 rows were read twice, so neither check is a clean holdout test, and every finding stays labelled exploratory.
- The duplicate rule is a judgement call that moves the headline rate, and deposit type is chosen by the customer rather than assigned.
- The missing values are real gaps: the file writes the text NULL into `country`, `agent` and `company`, which pandas reads as missing.

## The questions an assessor is likely to ask

**Why remove duplicates?** Because they move the rate from 37% to 27%; leaving them in would make every number wrong.

**Why read 2017 twice?** The second question was written down with a higher bar (alpha 0.01) before it ran, and both reads are disclosed rather than hidden, which is why nothing is called validated.

**Which group to target first?** Bookings made more than six months ahead, at 34.8% cancellation and a large count - not the non-refundable bookings, which are only 4.7% of cancellations.

**How big is the city and resort difference?** 6.65 points, with an interval that does not include zero, so it is not chance.

**Why is everything labelled exploratory?** Because these are hypotheses tested on existing data, not measured causes.

**What is the biggest risk in the report?** A manager reading it as causes; they are associations that need a controlled test before they become policy.
