"""CancelScope: the descriptive analysis. Run after check_data.py: python eda.py Exploration uses arrivals in 2015 and 2016 only; the 2017 holdout is read once, in evidence.py, and never here. Figures go to figures/, the interactive chart to figures/cancel_rate_lead_band_exploratory.html, and the descriptive findings to findings_log.csv."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px

DATA_FILE = Path("data/hotels.csv")
FIGURE_DIR = Path("figures")
FINDINGS_FILE = Path("findings_log.csv")
MIN_N = 100
LEAD_BANDS = [-1, 7, 30, 90, 180, 10_000]
LEAD_LABELS = ["0-7 days", "8-30 days", "31-90 days", "91-180 days", "181+ days"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]
EXPLORE_YEARS = [2015, 2016]
HOLDOUT_YEAR = 2017


def header(title):
    """Print a section header so the console output maps onto the report."""
    print("\n" + "=" * 78)
    print(title)
    print("=" * 78)


def rate_table(frame, column, minimum=MIN_N):
    """Cancellation rate by group with n and a small-group flag."""
    table = frame.groupby(column, observed=True)["is_canceled"].agg(["mean", "count"])
    table = table.rename(columns={"mean": "cancel_rate", "count": "n"})
    table["flagged_small"] = table["n"] < minimum
    return table.sort_values("cancel_rate", ascending=False)


def load_exploration():
    """Load, de-duplicate and keep only the arrivals used for exploration."""
    raw = pd.read_csv(DATA_FILE)
    data = raw.drop_duplicates().copy()
    data["lead_band"] = pd.cut(data["lead_time"], bins=LEAD_BANDS, labels=LEAD_LABELS)
    data["arrival_month"] = pd.Categorical(data["arrival_date_month"], categories=MONTHS,
                                           ordered=True)
    explore = data[data["arrival_date_year"].isin(EXPLORE_YEARS)].copy()
    return raw, data, explore


def main():
    FIGURE_DIR.mkdir(exist_ok=True)
    findings = []

    header("1. Load, de-duplicate, and set the 2017 arrivals aside")
    raw, data, explore = load_exploration()
    print(f"raw rows {len(raw)}, duplicate rows {len(raw) - len(data)}, "
          f"exploration rows {len(explore)}")
    print(f"rows arriving in {HOLDOUT_YEAR}: {int((data['arrival_date_year'] == HOLDOUT_YEAR).sum())}, "
          f"kept out of this script and read once in evidence.py")
    print(f"overall cancellation rate on the exploration rows "
          f"{explore['is_canceled'].mean():.4f} ({int(explore['is_canceled'].sum())} of "
          f"{len(explore)})")

    header("2. Univariate numeric: lead_time and adr")
    for column in ["lead_time", "adr"]:
        series = explore[column]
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
            "n": len(series), "figure": f"figures/{column}_hist_box.png",
            "script": "eda.py section 2",
            "caveat": "Outliers are kept; they are plausible bookings, not data errors.",
            "source": "own analysis",
        })

    header("3. Univariate categorical")
    categorical = ["hotel", "deposit_type", "market_segment", "customer_type"]
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    for axis, column in zip(axes.ravel(), categorical):
        counts = explore[column].value_counts()
        proportions = (counts / len(explore)).round(4)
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
        table = rate_table(explore, column)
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
        table = rate_table(explore, column)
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

    monthly = explore.groupby("arrival_month", observed=True)["is_canceled"].agg(["mean", "count"])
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
        "caveat": "Two seasons only, 2015 and 2016; the pattern is not a forecast.",
        "source": "own analysis",
    })

    header("5. P(cancel | group) against P(group | cancel), deposit_type")
    deposit = rate_table(explore, "deposit_type")
    total_cancelled = int(explore["is_canceled"].sum())
    for name, row in deposit.iterrows():
        cancelled_in_group = int(round(row.cancel_rate * row.n))
        print(f"{name:<14} P(cancel | {name}) = {row.cancel_rate:.1%} | "
              f"P({name} | cancel) = {cancelled_in_group / total_cancelled:.1%}")
    print("the two numbers differ because the groups have very different sizes: a small group can "
          "have a high cancellation rate and still be a small share of all cancellations")

    header("6. Confounder check: does the hotel gap survive inside market segments?")
    overall_gap = (rate_table(explore, "hotel").loc["City Hotel", "cancel_rate"]
                   - rate_table(explore, "hotel").loc["Resort Hotel", "cancel_rate"])
    strata = explore.pivot_table(index="market_segment", columns="hotel", values="is_canceled",
                                 aggfunc="mean")
    counts = explore.pivot_table(index="market_segment", columns="hotel", values="is_canceled",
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
    positions = range(len(both.index))
    ax.bar([p - 0.2 for p in positions], both["City Hotel"] * 100, width=0.4, label="City Hotel")
    ax.bar([p + 0.2 for p in positions], both["Resort Hotel"] * 100, width=0.4, label="Resort Hotel")
    ax.set_xticks(list(positions), both.index, rotation=30, ha="right")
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

    header("7. Interactive exploratory chart")
    band_table = explore.groupby(["hotel", "lead_band"], observed=True)["is_canceled"].agg(["mean", "count"])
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

    header("8. Finding log, descriptive rows only")
    pd.DataFrame(findings).to_csv(FINDINGS_FILE, index=False)
    print(f"saved {FINDINGS_FILE} with {len(findings)} descriptive findings; evidence.py appends "
          f"the inference rows")


if __name__ == "__main__":
    main()
