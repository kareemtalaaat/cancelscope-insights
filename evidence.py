"""CancelScope: confidence intervals, hypothesis tests, a permutation check and the single 2017 holdout check. Run after eda.py: python evidence.py Exploration uses arrivals in 2015 and 2016 only. The 2017 arrivals are read exactly once, in the holdout section at the end, and are compared with the same calendar month in the exploration years."""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

DATA_FILE = Path("data/hotels.csv")
FINDINGS_FILE = Path("findings_log.csv")
SEED = 42
ALPHA = 0.05
BOOTSTRAP_ROUNDS = 2000
PERMUTATION_ROUNDS = 5000
EXPLORE_YEARS = [2015, 2016]
HOLDOUT_YEAR = 2017
LONG_LEAD = 91
SHORT_LEAD = 30


def header(title):
    """Print a section header so the console output maps onto the report."""
    print("\n" + "=" * 78)
    print(title)
    print("=" * 78)


def wilson_interval(successes, total, z=1.96):
    """Wilson score interval for a proportion, the check on the bootstrap."""
    p = successes / total
    denominator = 1 + z ** 2 / total
    centre = (p + z ** 2 / (2 * total)) / denominator
    half = z * np.sqrt(p * (1 - p) / total + z ** 2 / (4 * total ** 2)) / denominator
    return centre - half, centre + half


def proportion_difference_ci(success_a, total_a, success_b, total_b):
    """Absolute difference in proportions with an unpooled standard error."""
    p_a, p_b = success_a / total_a, success_b / total_b
    difference = p_b - p_a
    standard_error = np.sqrt(p_a * (1 - p_a) / total_a + p_b * (1 - p_b) / total_b)
    return difference, difference - 1.96 * standard_error, difference + 1.96 * standard_error


def two_proportion_test(success_a, total_a, success_b, total_b):
    """Pooled two-proportion z-test, two-sided."""
    pooled = (success_a + success_b) / (total_a + total_b)
    standard_error = np.sqrt(pooled * (1 - pooled) * (1 / total_a + 1 / total_b))
    z_value = (success_b / total_b - success_a / total_a) / standard_error
    return z_value, 2 * stats.norm.sf(abs(z_value))


def lead_time_gap(frame):
    """Rates and counts for the long and short lead-time groups."""
    long_lead = frame[frame["lead_time"] >= LONG_LEAD]
    short_lead = frame[frame["lead_time"] <= SHORT_LEAD]
    return long_lead, short_lead


def main():
    header("1. Load, de-duplicate, and split exploration from the holdout")
    raw = pd.read_csv(DATA_FILE)
    data = raw.drop_duplicates().copy()
    explore = data[data["arrival_date_year"].isin(EXPLORE_YEARS)].copy()
    holdout = data[data["arrival_date_year"] == HOLDOUT_YEAR].copy()
    print(f"raw rows {len(raw)}, duplicate rows {len(raw) - len(data)}")
    print(f"exploration rows {len(explore)} (arrivals 2015-2016)")
    print(f"holdout rows {len(holdout)} (arrivals {HOLDOUT_YEAR}), opened once below")
    holdout_months = sorted(holdout["arrival_date_month"].unique())
    print(f"holdout months present: {holdout_months}; the reference below uses the same months "
          f"from the exploration years")

    findings = []

    header("2. Confidence intervals on the exploration rows")
    total = len(explore)
    successes = int(explore["is_canceled"].sum())
    low, high = wilson_interval(successes, total)
    rng = np.random.default_rng(SEED)
    bootstrap_rates = [rng.choice(explore["is_canceled"].to_numpy(), size=total, replace=True).mean()
                       for _ in range(BOOTSTRAP_ROUNDS)]
    boot_low, boot_high = np.percentile(bootstrap_rates, [2.5, 97.5])
    print(f"overall rate {successes / total:.4f}, Wilson 95% CI [{low:.4f}, {high:.4f}], "
          f"bootstrap 95% CI [{boot_low:.4f}, {boot_high:.4f}] ({BOOTSTRAP_ROUNDS} resamples)")
    for hotel_name, row in explore.groupby("hotel")["is_canceled"].agg(["mean", "count"]).iterrows():
        successes_hotel = int(round(row["mean"] * row["count"]))
        hotel_low, hotel_high = wilson_interval(successes_hotel, int(row["count"]))
        print(f"  {hotel_name}: {row['mean']:.4f}, 95% CI [{hotel_low:.4f}, {hotel_high:.4f}], "
              f"n={int(row['count'])}")

    cancelled = explore.loc[explore["is_canceled"] == 1, "lead_time"].to_numpy()
    kept = explore.loc[explore["is_canceled"] == 0, "lead_time"].to_numpy()
    for name, series in (("cancelled", cancelled), ("not cancelled", kept)):
        draws = [np.median(rng.choice(series, size=len(series), replace=True))
                 for _ in range(BOOTSTRAP_ROUNDS)]
        draw_low, draw_high = np.percentile(draws, [2.5, 97.5])
        print(f"median lead time, {name}: {np.median(series):.0f} days, "
              f"95% bootstrap CI [{draw_low:.0f}, {draw_high:.0f}], n={len(series)}")

    header("3. Hypothesis test A: the two hotels cancel at the same rate")
    print("H0: the cancellation rate is the same in both hotels (two-sided, alpha 0.05);")
    print("H1: the rates differ. Scope: arrivals 2015-2016 only.")
    city = explore[explore["hotel"] == "City Hotel"]
    resort = explore[explore["hotel"] == "Resort Hotel"]
    z_value, p_value = two_proportion_test(int(city["is_canceled"].sum()), len(city),
                                           int(resort["is_canceled"].sum()), len(resort))
    difference, diff_low, diff_high = proportion_difference_ci(
        int(city["is_canceled"].sum()), len(city), int(resort["is_canceled"].sum()), len(resort))
    print(f"  city {city['is_canceled'].mean():.4f} (n={len(city)}), "
          f"resort {resort['is_canceled'].mean():.4f} (n={len(resort)})")
    print(f"  z = {z_value:.4f}, p = {p_value:.3e}")
    print(f"  difference resort minus city {difference * 100:.2f} pp, "
          f"95% CI [{diff_low * 100:.2f}, {diff_high * 100:.2f}] pp")
    table_2x2 = np.array([[int(city["is_canceled"].sum()), len(city) - int(city["is_canceled"].sum())],
                          [int(resort["is_canceled"].sum()), len(resort) - int(resort["is_canceled"].sum())]])
    chi2_value, chi2_p, dof, _ = stats.chi2_contingency(table_2x2, correction=False)
    print(f"  chi-square cross-check: {chi2_value:.4f} on {dof} dof, p = {chi2_p:.3e}, "
          f"z squared = {z_value ** 2:.4f}")
    findings.append({
        "finding": "city and resort hotels cancel at different rates",
        "label": "EXPLORATORY",
        "number": f"city {city['is_canceled'].mean():.1%} (n={len(city)}) against resort "
                  f"{resort['is_canceled'].mean():.1%} (n={len(resort)}), difference "
                  f"{difference * 100:.2f} pp, 95% CI [{diff_low * 100:.2f}, {diff_high * 100:.2f}] pp, "
                  f"p={p_value:.2e}",
        "n": len(explore), "figure": "figures/cancel_rate_by_hotel.png",
        "script": "evidence.py section 3",
        "caveat": "Association only, and it is measured on the exploration years.",
        "source": "own analysis",
    })

    header("4. Hypothesis test B: deposit type and cancellation are independent")
    print("H0: deposit type and cancellation are independent (two-sided, alpha 0.05);")
    print("H1: they are associated. Scope: arrivals 2015-2016 only.")
    deposit_counts = pd.crosstab(explore["deposit_type"], explore["is_canceled"])
    chi2_b, p_b, dof_b, expected = stats.chi2_contingency(deposit_counts, correction=False)
    print(deposit_counts.to_string())
    print(f"  chi-square {chi2_b:.1f} on {dof_b} dof, p = {p_b:.3e}")
    print(f"  smallest expected count {expected.min():.1f}; "
          f"{'below' if expected.min() < 5 else 'above'} the 5-per-cell rule")

    header("5. Permutation test for the hotel difference")
    rng = np.random.default_rng(SEED)
    combined = explore["is_canceled"].to_numpy()
    observed = abs(city["is_canceled"].mean() - resort["is_canceled"].mean())
    extreme = 0
    for _ in range(PERMUTATION_ROUNDS):
        shuffled = rng.permutation(combined)
        diff = abs(shuffled[:len(city)].mean() - shuffled[len(city):].mean())
        extreme += diff >= observed
    permutation_p = (extreme + 1) / (PERMUTATION_ROUNDS + 1)
    print(f"observed gap {observed:.4f}; permutation p = {permutation_p:.4f} over "
          f"{PERMUTATION_ROUNDS} shuffles; SciPy z-test p = {p_value:.3e}")

    header("6. The single 2017 holdout check")
    print("pre-written before touching 2017: H0: for arrivals in the holdout months the "
          "cancellation rate for bookings made 91+ days ahead equals the rate for bookings made "
          "within 30 days (two-sided, alpha 0.05); H1: it is higher for the longer lead time.")
    print(f"the holdout is used once, here, and never returned to. Reference: the same months "
          f"({', '.join(holdout_months)}) in the exploration years.")
    holdout_long, holdout_short = lead_time_gap(holdout)
    z_hold, p_hold = two_proportion_test(int(holdout_short["is_canceled"].sum()), len(holdout_short),
                                         int(holdout_long["is_canceled"].sum()), len(holdout_long))
    print(f"  {HOLDOUT_YEAR}: 91+ days {holdout_long['is_canceled'].mean():.4f} "
          f"(n={len(holdout_long)}), 0-30 days {holdout_short['is_canceled'].mean():.4f} "
          f"(n={len(holdout_short)})")
    print(f"  z = {z_hold:.4f}, p = {p_hold:.3e}")
    reference = explore[explore["arrival_date_month"].isin(holdout_months)]
    reference_long, reference_short = lead_time_gap(reference)
    z_ref, p_ref = two_proportion_test(int(reference_short["is_canceled"].sum()), len(reference_short),
                                       int(reference_long["is_canceled"].sum()), len(reference_long))
    print(f"  reference, the same month in the exploration years: 91+ days "
          f"{reference_long['is_canceled'].mean():.4f} (n={len(reference_long)}), 0-30 days "
          f"{reference_short['is_canceled'].mean():.4f} (n={len(reference_short)}), "
          f"z = {z_ref:.4f}, p = {p_ref:.3e}")
    direction_held = bool(holdout_long["is_canceled"].mean() > holdout_short["is_canceled"].mean())
    significant = bool(p_hold < ALPHA)
    verdict = ("held: the longer lead time cancelled more, and the difference is significant at 0.05"
               if significant and direction_held
               else "did not hold: the difference in the holdout is not significant at 0.05")
    print(f"  verdict: {verdict}")
    print("  this is one check on one partial season, so the finding below stays EXPLORATORY and "
          "is reported as checked once, not as validated")
    findings.append({
        "finding": "bookings made 91 or more days ahead cancel more than bookings made within 30 days",
        "label": "EXPLORATORY",
        "number": f"exploration 2015-2016 all months; holdout {HOLDOUT_YEAR} "
                  f"({', '.join(holdout_months)}): {holdout_long['is_canceled'].mean():.1%} "
                  f"(n={len(holdout_long)}) against {holdout_short['is_canceled'].mean():.1%} "
                  f"(n={len(holdout_short)}), p={p_hold:.2e}; same-month reference "
                  f"{reference_long['is_canceled'].mean():.1%} against "
                  f"{reference_short['is_canceled'].mean():.1%}, p={p_ref:.2e}",
        "n": len(holdout), "figure": "figures/cancel_rate_by_lead_band.png",
        "script": "evidence.py section 6",
        "caveat": "One pre-written check on a single partial season (January 2017), not a "
                  "validated result.",
        "source": "own analysis",
    })

    header("6b. The second pre-registered question, and the contamination disclosure")
    print("written down before this run, for a different question, with its own alpha:")
    print("  H0: among the 2017 arrivals the cancellation rate is the same for repeat guests and "
          "for first-time guests (two-sided, alpha 0.01); H1: repeat guests cancel less.")
    print("  disclosure: the 2017 rows were already read once for the lead-time check in section 6, "
          "so this is a SECOND read of the same rows. It is reported as exploratory and is not a "
          "clean holdout test.")
    repeat = holdout[holdout["is_repeated_guest"] == 1]
    first = holdout[holdout["is_repeated_guest"] == 0]
    z_rep, p_rep = two_proportion_test(int(repeat["is_canceled"].sum()), len(repeat),
                                       int(first["is_canceled"].sum()), len(first))
    print(f"  repeat guests {repeat['is_canceled'].mean():.4f} (n={len(repeat)}), "
          f"first-time guests {first['is_canceled'].mean():.4f} (n={len(first)})")
    print(f"  z = {z_rep:.4f}, p = {p_rep:.3e}, alpha 0.01")
    rep_verdict = ("significant at 0.01" if p_rep < 0.01 else "not significant at 0.01")
    print(f"  verdict: {rep_verdict}; the difference is "
          f"{'in the predicted direction' if repeat['is_canceled'].mean() < first['is_canceled'].mean() else 'opposite to the prediction'}")
    findings.append({
        "finding": "repeat guests cancel less than first-time guests (second pre-registered question)",
        "label": "EXPLORATORY",
        "number": f"{HOLDOUT_YEAR} arrivals, second read: repeat guests "
                  f"{repeat['is_canceled'].mean():.1%} (n={len(repeat)}) against first-time guests "
                  f"{first['is_canceled'].mean():.1%} (n={len(first)}), z={z_rep:.2f}, "
                  f"p={p_rep:.2e}, alpha 0.01",
        "n": len(holdout), "figure": "none (table only)", "script": "evidence.py section 6b",
        "caveat": "Second read of the same 2017 rows, after the lead-time check; disclosed as "
                  "contamination, so this can never be a validated result.",
        "source": "own analysis",
    })

    header("7. Append the inference rows to the finding log")
    frame = pd.DataFrame(findings)
    if FINDINGS_FILE.exists():
        existing = pd.read_csv(FINDINGS_FILE)
        frame = pd.concat([existing, frame], ignore_index=True)
    frame.to_csv(FINDINGS_FILE, index=False)
    print(f"saved {FINDINGS_FILE} with {len(frame)} rows")


if __name__ == "__main__":
    main()
