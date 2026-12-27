# Explain your work: CancelScope

The "Answer in writing" button on this activity returns "Not found." and the five questions never load, so the written explanation of the work is here and in the repository at this path.

## What the project does

It is an analysis of hotel bookings, not a model. The question is which kinds of bookings cancel most, how sure we can be, and where to spend reconfirmation calls next season.

## The data

119,390 rows, of which 31,994 are duplicates; removing them leaves 87,396 bookings. The years were split before anything was computed: 2015-2016 for exploration (55,704 bookings, 24.97% cancelled) and 2017 (31,692 bookings) held back and read exactly once at the end.

## The numbers that matter

- **37.04% to 27.49%**: the cancellation rate before and after removing duplicates, which is a finding in itself.
- **27.65% against 21.00%**: city against resort bookings (n = 33,309 and 22,395), a 6.65 point gap with a 95% interval of -7.37 to -5.94 and a permutation check at p = 0.0002.
- **8.6% to 34.8%**: cancellation rises with the time between booking and arrival, from a week to more than six months.
- **93.0% against 24.1%**: non-refundable bookings cancel more, but they are only 4.7% of all cancellations, while bookings with no deposit are 95.3% of them.
- **41.28% against 18.24%**: the pre-written check on 2017 (January to August) against the same calendar months of 2015-2016.

## Two decisions to defend

- `reservation_status` and `reservation_status_date` are excluded, because they record the outcome itself, so any comparison using them would be circular. `is_canceled` is never an input to a comparison about cancellation.
- The probability of cancelling inside a group is kept separate from the probability that a booking belongs to that group, and both are reported, so a policy does not chase a small group and miss the large one.

## Limitations, stated plainly

- These are associations, not causes: the data is not an experiment, and nothing was changed in order to measure an effect.
- The check was made on one partial season, so every finding stays labelled exploratory.
- The duplicate rule is a judgement call that moves the headline rate, and deposit type is chosen by the customer rather than assigned.

## The questions an assessor is likely to ask

**Why remove duplicates?** Because they move the rate from 37% to 27%; leaving them in would make every number wrong.

**Why read 2017 only once?** So nothing is tuned on the test period and the check stays honest.

**Which group to target first?** Bookings made more than six months ahead, at 34.8% cancellation and a large count - not the non-refundable bookings, which are only 4.7% of cancellations.

**How big is the city and resort difference?** 6.65 points, with an interval that does not include zero, so it is not chance.

**Why is everything labelled exploratory?** Because these are hypotheses tested on existing data, not measured causes.

**What is the biggest risk in the report?** A manager reading it as causes; they are associations that need a controlled test before they become policy.
