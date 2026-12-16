"""CancelScope: exploratory analysis, confidence intervals and hypothesis tests.

Run after check_data.py:

    python eda.py

Every number printed here is used in EDA_REPORT.md. Figures go to figures/, the interactive
chart to figures/cancel_rate_lead_band_exploratory.html, and the finding log to
findings_log.csv.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
from scipy import stats

DATA_FILE = Path("data/hotels.csv")
FIGURE_DIR = Path("figures")
FINDINGS_FILE = Path("findings_log.csv")
SEED = 42
ALPHA = 0.05
BOOTSTRAP_ROUNDS = 2000
PERMUTATION_ROUNDS = 5000
MIN_N = 100
LEAD_BANDS = [-1, 7, 30, 90, 180, 10_000]
LEAD_LABELS = ["0-7 days", "8-30 days", "31-90 days", "91-180 days", "181+ days"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]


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


def rate_table(frame, column, minimum=MIN_N):
    """Cancellation rate by group with n and a small-group flag."""
    table = frame.groupby(column, observed=True)["is_canceled"].agg(["mean", "count"])
    table = table.rename(columns={"mean": "cancel_rate", "count": "n"})
    table["flagged_small"] = table["n"] < minimum
    return table.sort_values("cancel_rate", ascending=False)


def main():
    FIGURE_DIR.mkdir(exist_ok=True)
    findings = []

    header("1. Load and de-duplicate")
    raw = pd.read_csv(DATA_FILE)
    data = raw.drop_duplicates().copy()
    data["lead_band"] = pd.cut(data["lead_time"], bins=LEAD_BANDS, labels=LEAD_LABELS)
    data["arrival_month"] = pd.Categorical(data["arrival_date_month"], categories=MONTHS,
                                           ordered=True)
    print(f"raw rows {len(raw)}, duplicate rows {len(raw) - len(data)}, analysing {len(data)}")
    print(f"overall cancellation rate {data['is_canceled'].mean():.4f} "
          f"({int(data['is_canceled'].sum())} of {len(data)})")

    header("2. Univariate numeric: lead_time and adr")
    for column in ["lead_time", "adr"]:
        series = data[column]
        q1, q3 = series.quantile([0.25, 0.75])
        iqr = q3 - q1
        low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        outliers = int(((series < low) | (series > high)).sum())
        print(f"{column}: mean {series.mean():.2f}, median {series.median():.2f}, "
              f"sd {series.std():.2f}, skew {series.skew():.2f}")
        print(f"  IQR fences [{low:.2f}, {high:.2f}] flag {outliers} rows "
              f"({outliers / len(series):.1%})")
        print("  decision: keep every row and show the box plot beside the histogram, because "
              "a long lead time or a high nightly rate is a real booking pattern, not a typo")
        fig, axes = plt.subplots(1, 2, figsize=(11, 4))
        axes[0].hist(series, bins=60, color="#2f6fb0")
        axes[0].set_title(f"{column}: most bookings sit low, a long tail runs right")
        axes[0].set_xlabel(f"{column} ({'days before arrival' if column == 'lead_time' else 'EUR per night'})")
        axes[0].set_ylabel("Bookings")
        axes[1].boxplot(series, vert=True, widths=0.4)
        axes[1].set_title(f"{column}: the tail beyond the fences is kept, not cut")
        axes[1].set_ylabel(f"{column} ({'days' if column == 'lead_time' else 'EUR'})")
        axes[1].set_xticks([])
        fig.tight_layout()
        fig.savefig(FIGURE_DIR / f"{column}_hist_box.png", dpi=150, bbox_inches="tight")
        plt.close(fig)
        findings.append({
            "finding": f"{column} is right-skewed with {outliers} rows beyond the 1.5xIQR fences",
            "label": "EXPLORATORY", "number": f"skew {series.skew():.2f}, median {series.median():.1f}",
            "n": len(series), "figure": f"figures/{column}_hist_box.png", "script": "eda.py section 2",
            "caveat": "Outliers are kept; they are plausible bookings, not data errors.",
            "source": "own analysis",
        })

    header("3. Univariate categorical")
    categorical = ["hotel", "deposit_type", "market_segment", "customer_type"]
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    for axis, column in zip(axes.ravel(), categorical):
        counts = data[column].value_counts()
        proportions = (counts / len(data)).round(4)
        print(f"\n{column}:\n" + pd.DataFrame({"n": counts, "share": proportions}).to_string())
        axis.bar(counts.index.astype(str), counts.values, color="#2f6fb0")
        axis.set_title(f"{column}: {counts.index[0]} dominates the file")
        axis.set_xlabel(column.replace("_", " "))
        axis.set_ylabel("Bookings")
        axis.set_ylim(bottom=0)
        plt.setp(axis.get_xticklabels(), rotation=30, ha="right")
    fig.tight_layout()
    fig.savefig(FIGURE_DIR / "categorical_counts.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    header("4. Bivariate: cancellation rate by group")
    for column in ["hotel", "lead_band", "deposit_type", "market_segment", "customer_type"]:
        table = rate_table(data, column)
        print(f"\nby {column}:\n" + table.round(4).to_string())
        findings.append({
            "finding": f"cancellation rate varies by {column.replace('_', ' ')}",
            "label": "EXPLORATORY",
            "number": ", ".join(f"{index} {row.cancel_rate:.1%} (n={row.n})"
                                for index, row in table.iterrows()),
            "n": int(table["n"].sum()),
            "figure": "figures/cancel_rate_by_hotel.png" if column == "hotel"
            else "figures/cancel_rate_by_market_segment.png" if column == "market_segment"
            else "figures/cancel_rate_by_deposit.png" if column == "deposit_type"
            else "figures/cancel_rate_by_lead_band.png",
            "script": "eda.py section 4",
            "caveat": "Association only; nothing here shows what caused a cancellation.",
            "source": "own analysis",
        })

    for column, filename, title in (
        ("hotel", "cancel_rate_by_hotel.png", "City bookings cancel more often than resort bookings"),
        ("deposit_type", "cancel_rate_by_deposit.png",
         "Non-refundable bookings cancel least, but they are a chosen minority"),
        ("market_segment", "cancel_rate_by_market_segment.png",
         "Online and group bookings cancel far more than corporate bookings"),
        ("lead_band", "cancel_rate_by_lead_band.png",
         "The further ahead the booking, the more often it is cancelled"),
    ):
        table = rate_table(data, column)
        fig, ax = plt.subplots(figsize=(9, 4.5))
        ax.bar(table.index.astype(str), table["cancel_rate"] * 100, color="#2f6fb0")
        for position, (index, row) in enumerate(table.iterrows()):
            ax.text(position, row.cancel_rate * 100 + 1, f"{row.cancel_rate:.1%}\nn={row.n}",
                    ha="center", fontsize=8)
        ax.set_title(title)
        ax.set_xlabel(column.replace("_", " "))
        ax.set_ylabel("Cancellation rate (%)")
        ax.set_ylim(0, max(table["cancel_rate"] * 100) * 1.3)
        plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
        fig.tight_layout()
        fig.savefig(FIGURE_DIR / filename, dpi=150, bbox_inches="tight")
        plt.close(fig)

    monthly = data.groupby("arrival_month", observed=True)["is_canceled"].agg(["mean", "count"])
    print("\nby arrival month (calendar order):\n" + monthly.round(4).to_string())
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.plot(monthly.index.astype(str), monthly["mean"] * 100, marker="o", color="#2f6fb0")
    ax.set_title("Cancellations peak for arrivals in the late-spring and summer months")
    ax.set_xlabel("Arrival month")
    ax.set_ylabel("Cancellation rate (%)")
    ax.set_ylim(bottom=0)
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
    fig.tight_layout()
    fig.savefig(FIGURE_DIR / "cancel_rate_by_month.png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    findings.append({
        "finding": "cancellation rate varies by arrival month",
        "label": "EXPLORATORY",
        "number": ", ".join(f"{month} {row['mean']:.1%}" for month, row in monthly.iterrows()),
        "n": int(monthly["count"].sum()), "figure": "figures/cancel_rate_by_month.png",
        "script": "eda.py section 4",
        "caveat": "January 2017 is a partial month in this file, so its point is less reliable.",
        "source": "own analysis",
    })

    header("5. P(cancel | group) against P(group | cancel), deposit_type")
    deposit = rate_table(data, "deposit_type")
    total_cancelled = int(data["is_canceled"].sum())
    for name, row in deposit.iterrows():
        cancelled_in_group = int(round(row.cancel_rate * row.n))
        print(f"{name:<14} P(cancel | {name}) = {row.cancel_rate:.1%} | "
              f"P({name} | cancel) = {cancelled_in_group / total_cancelled:.1%}")
    print("the two numbers differ because the groups have very different sizes: a small group can "
          "have a high cancellation rate and still be a small share of all cancellations")

    header("6. Confounder check: does the hotel gap survive inside market segments?")
    overall_gap = (rate_table(data, "hotel").loc["City Hotel", "cancel_rate"]
                   - rate_table(data, "hotel").loc["Resort Hotel", "cancel_rate"])
    strata = data.pivot_table(index="market_segment", columns="hotel", values="is_canceled",
                              aggfunc="mean")
    counts = data.pivot_table(index="market_segment", columns="hotel", values="is_canceled",
                              aggfunc="count")
    print(f"overall gap City minus Resort: {overall_gap:.4f} "
          f"({overall_gap * 100:.1f} percentage points)")
    print("\nrate within each market segment:\n" + strata.round(4).to_string())
    print("\ncounts:\n" + counts.to_string())
    both = strata.dropna()
    gaps = (both["City Hotel"] - both["Resort Hotel"]).dropna()
    print(f"\nsegments with both hotels: {len(gaps)}; gap positive in {int((gaps > 0).sum())} of them; "
          f"mean gap {gaps.mean():.4f}")
    fig, ax = plt.subplots(figsize=(10, 5))
    positions = np.arange(len(both.index))
    ax.bar(positions - 0.2, both["City Hotel"] * 100, width=0.4, label="City Hotel")
    ax.bar(positions + 0.2, both["Resort Hotel"] * 100, width=0.4, label="Resort Hotel")
    ax.set_xticks(positions, both.index, rotation=30, ha="right")
    ax.set_title("Inside most segments the city hotel still cancels more, so the gap is not only mix")
    ax.set_xlabel("Market segment")
    ax.set_ylabel("Cancellation rate (%)")
    ax.set_ylim(bottom=0)
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIGURE_DIR / "confounder_market_segment_by_hotel.png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    findings.append({
        "finding": "the city-versus-resort gap is smaller inside most market segments but does not vanish",
        "label": "EXPLORATORY",
        "number": f"overall gap {overall_gap * 100:.1f} pp; positive in {int((gaps > 0).sum())} of "
                  f"{len(gaps)} shared segments; mean within-segment gap {gaps.mean() * 100:.1f} pp",
        "n": int(counts.sum().sum()), "figure": "figures/confounder_market_segment_by_hotel.png",
        "script": "eda.py section 6",
        "caveat": "Market segment is one candidate confounder; channel and country were not stratified.",
        "source": "own analysis",
    })

    header("7. Confidence intervals")
    total = len(data)
    successes = int(data["is_canceled"].sum())
    low, high = wilson_interval(successes, total)
    rng = np.random.default_rng(SEED)
    bootstrap_rates = [rng.choice(data["is_canceled"].to_numpy(), size=total, replace=True).mean()
                       for _ in range(BOOTSTRAP_ROUNDS)]
    boot_low, boot_high = np.percentile(bootstrap_rates, [2.5, 97.5])
    print(f"overall rate {successes / total:.4f}, Wilson 95% CI [{low:.4f}, {high:.4f}], "
          f"bootstrap 95% CI [{boot_low:.4f}, {boot_high:.4f}] ({BOOTSTRAP_ROUNDS} resamples)")
    for hotel_name, row in rate_table(data, "hotel").iterrows():
        successes_hotel = int(round(row.cancel_rate * row.n))
        hotel_low, hotel_high = wilson_interval(successes_hotel, int(row.n))
        print(f"  {hotel_name}: {row.cancel_rate:.4f}, 95% CI [{hotel_low:.4f}, {hotel_high:.4f}], "
              f"n={int(row.n)}")

    cancelled = data.loc[data["is_canceled"] == 1, "lead_time"].to_numpy()
    kept = data.loc[data["is_canceled"] == 0, "lead_time"].to_numpy()
    for name, series in (("cancelled", cancelled), ("not cancelled", kept)):
        draws = [np.median(rng.choice(series, size=len(series), replace=True))
                 for _ in range(BOOTSTRAP_ROUNDS)]
        draw_low, draw_high = np.percentile(draws, [2.5, 97.5])
        print(f"median lead time, {name}: {np.median(series):.0f} days, "
              f"95% bootstrap CI [{draw_low:.0f}, {draw_high:.0f}], n={len(series)}")

    header("8. Hypothesis tests, with H0/H1 written before each run")
    print("Test A - H0: the cancellation rate is the same in both hotels (two-sided, alpha 0.05);")
    print("         H1: the rates differ. Scope: bookings arriving 2015-2016.")
    early = data[data["arrival_date_year"].isin([2015, 2016])]
    city = early[early["hotel"] == "City Hotel"]
    resort = early[early["hotel"] == "Resort Hotel"]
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

    print("\nTest B - H0: deposit type and cancellation are independent (two-sided, alpha 0.05);")
    print("         H1: they are associated. Scope: all de-duplicated bookings.")
    deposit_counts = pd.crosstab(data["deposit_type"], data["is_canceled"])
    chi2_b, p_b, dof_b, expected = stats.chi2_contingency(deposit_counts, correction=False)
    print(deposit_counts.to_string())
    print(f"  chi-square {chi2_b:.1f} on {dof_b} dof, p = {p_b:.3e}")
    print(f"  smallest expected count {expected.min():.1f}; "
          f"{'below' if expected.min() < 5 else 'above'} the 5-per-cell rule")

    header("9. Permutation test for the hotel difference")
    rng = np.random.default_rng(SEED)
    combined = early["is_canceled"].to_numpy()
    observed = abs(city["is_canceled"].mean() - resort["is_canceled"].mean())
    extreme = 0
    for _ in range(PERMUTATION_ROUNDS):
        shuffled = rng.permutation(combined)
        diff = abs(shuffled[:len(city)].mean() - shuffled[len(city):].mean())
        extreme += diff >= observed
    permutation_p = (extreme + 1) / (PERMUTATION_ROUNDS + 1)
    print(f"observed gap {observed:.4f}; permutation p = {permutation_p:.4f} over "
          f"{PERMUTATION_ROUNDS} shuffles; SciPy z-test p = {p_value:.3e}")

    header("10. Holdout confirmation on 2017 arrivals")
    print("pre-written before touching 2017: H0: the cancellation rate for bookings made 91+ days "
          "ahead equals the rate for bookings made within 30 days (two-sided, alpha 0.05); "
          "H1: it is higher for the longer lead time. If H0 is rejected with the same direction, "
          "the finding is labelled VALIDATED.")
    later = data[data["arrival_date_year"] == 2017]
    long_lead = later[later["lead_time"] >= 91]
    short_lead = later[later["lead_time"] <= 30]
    z_hold, p_hold = two_proportion_test(int(short_lead["is_canceled"].sum()), len(short_lead),
                                        int(long_lead["is_canceled"].sum()), len(long_lead))
    print(f"  2017: 91+ days {long_lead['is_canceled'].mean():.4f} (n={len(long_lead)}), "
          f"0-30 days {short_lead['is_canceled'].mean():.4f} (n={len(short_lead)})")
    print(f"  z = {z_hold:.4f}, p = {p_hold:.3e}")
    validated = bool(p_hold < ALPHA and long_lead["is_canceled"].mean() > short_lead["is_canceled"].mean())
    print(f"  label: {'VALIDATED' if validated else 'EXPLORATORY'}")
    findings.append({
        "finding": "bookings made 91 or more days ahead cancel more than bookings made within 30 days",
        "label": "VALIDATED" if validated else "EXPLORATORY",
        "number": f"2017: {long_lead['is_canceled'].mean():.1%} (n={len(long_lead)}) against "
                  f"{short_lead['is_canceled'].mean():.1%} (n={len(short_lead)}), p={p_hold:.2e}",
        "n": len(later), "figure": "figures/cancel_rate_by_lead_band.png", "script": "eda.py section 10",
        "caveat": "2017 covers January to part of the year only, so it is one partial season.",
        "source": "own analysis",
    })

    header("11. Interactive exploratory chart")
    band_table = data.groupby(["hotel", "lead_band"], observed=True)["is_canceled"].agg(["mean", "count"])
    band_table = band_table.reset_index().rename(columns={"mean": "cancel_rate", "count": "n"})
    figure = px.bar(band_table, x="lead_band", y="cancel_rate", color="hotel", barmode="group",
                    hover_data={"n": True, "cancel_rate": ":.3f"},
                    labels={"lead_band": "Lead time band (days before arrival)",
                            "cancel_rate": "Cancellation rate (share of bookings)",
                            "hotel": "Hotel"})
    figure.update_layout(title="Exploratory: cancellation rate by lead-time band and hotel",
                         yaxis_tickformat=".0%")
    figure.write_html(FIGURE_DIR / "cancel_rate_lead_band_exploratory.html")
    print("saved figures/cancel_rate_lead_band_exploratory.html")

    header("12. Finding log")
    pd.DataFrame(findings).to_csv(FINDINGS_FILE, index=False)
    print(f"saved {FINDINGS_FILE} with {len(findings)} findings")


if __name__ == "__main__":
    main()
