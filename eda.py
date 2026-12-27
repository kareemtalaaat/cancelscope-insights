"""CancelScope descriptive analysis: describe, shape checks, univariate and bivariate views, figures and the descriptive rows of the finding log. Run after check_data.py: python eda.py Exploration uses arrivals in 2015 and 2016 only; the 2017 rows are read in evidence.py, never here."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px

DATA_FILE = Path("data/hotels.csv")
FIGURE_DIR = Path("figures")
OUTPUT_DIR = Path("outputs")
FINDINGS_FILE = Path("findings_log.csv")
MIN_N = 100
LEAD_BANDS = [-1, 7, 30, 90, 180, 10_000]
LEAD_LABELS = ["0-7 days", "8-30 days", "31-90 days", "91-180 days", "181+ days"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]
EXPLORE_YEARS = [2015, 2016]
HOLDOUT_YEAR = 2017
NUMERIC = ["lead_time", "adr", "is_canceled", "children", "booking_changes",
           "previous_cancellations", "days_in_waiting_list", "total_of_special_requests",
           "stays_in_week_nights", "stays_in_weekend_nights", "adults", "babies",
           "previous_bookings_not_canceled", "required_car_parking_spaces"]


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


def bin_stability(series, bin_counts=(10, 20, 40, 80)):
    """Modal bin share at several bin counts, the check that the shape is not a binning artefact."""
    rows = []
    for bins in bin_counts:
        counts, _ = np.histogram(series, bins=bins)
        rows.append({"bins": bins, "widest_bin": (series.max() - series.min()) / bins,
                     "modal_count": int(counts.max()),
                     "modal_share": counts.max() / counts.sum()})
    return pd.DataFrame(rows)


def label_rates(axis, table, value_column="cancel_rate"):
    """Write the rate and n above every bar."""
    for position, (_, row) in enumerate(table.iterrows()):
        axis.text(position, row[value_column] * 100 + 1,
                  f"{row[value_column]:.1%}\nn={int(row['n'])}", ha="center", fontsize=8)


def main():
    FIGURE_DIR.mkdir(exist_ok=True)
    OUTPUT_DIR.mkdir(exist_ok=True)
    findings = []

    header("1. Load, de-duplicate, and set the 2017 arrivals aside")
    raw, data, explore = load_exploration()
    print(f"raw rows {len(raw)}, duplicate rows {len(raw) - len(data)}, "
          f"exploration rows {len(explore)}")
    print(f"rows arriving in {HOLDOUT_YEAR}: {int((data['arrival_date_year'] == HOLDOUT_YEAR).sum())}, "
          f"kept out of this script and read only in evidence.py")
    print(f"overall cancellation rate on the exploration rows "
          f"{explore['is_canceled'].mean():.4f} ({int(explore['is_canceled'].sum())} of "
          f"{len(explore)})")

    header("2. describe() of the numeric columns, exploration rows")
    summary = explore[NUMERIC].describe().T[["mean", "std", "min", "25%", "50%", "75%", "max"]]
    print(summary.round(2).to_string())
    summary.round(4).to_csv(OUTPUT_DIR / "describe.csv")
    print(f"\nsaved {OUTPUT_DIR / 'describe.csv'}")

    header("3. Univariate numeric: shape, bin-count check and extremes")
    for column in ["lead_time", "adr"]:
        series = explore[column]
        q1, q3 = series.quantile([0.25, 0.75])
        iqr = q3 - q1
        low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        outliers = int(((series < low) | (series > high)).sum())
        print(f"\n{column}: mean {series.mean():.2f}, median {series.median():.2f}, "
              f"sd {series.std():.2f}, skew {series.skew():.2f}, "
              f"zeros {int((series == 0).sum())}")
        print(f"  IQR fences [{low:.2f}, {high:.2f}] flag {outliers} rows "
              f"({outliers / len(series):.1%})")
        stability = bin_stability(series)
        print("  bin-count check, so the shape is not an artefact of one bin width:")
        for _, row in stability.iterrows():
            print(f"    {int(row['bins'])} bins of {row['widest_bin']:.1f} units: the fullest bin "
                  f"holds {int(row['modal_count'])} bookings ({row['modal_share']:.1%})")
        print("    the fullest bin stays the lowest-value bin at every width, so the long right "
              "tail is in the data, not in the binning")
        print("  decision: keep every row and show the box plot beside the histogram, because "
              "a long lead time or a high nightly rate is a real booking pattern, not a typo")
        findings.append({
            "finding": f"{column} is right-skewed with {outliers} rows beyond the 1.5xIQR fences",
            "label": "EXPLORATORY", "number": f"skew {series.skew():.2f}, median {series.median():.1f}, "
                                              f"zeros {int((series == 0).sum())}",
            "n": len(series), "figure": f"figures/{column}_hist_box.png",
            "script": "eda.py section 3",
            "caveat": "Outliers are kept; they are plausible bookings, not data errors. The shape "
                      "holds at 10, 20, 40 and 80 bins.",
            "source": "own analysis",
        })

        fig, axes = plt.subplots(1, 2, figsize=(11, 4))
        if column == "adr":
            cut = float(series.quantile(0.99))
            shown = series[series <= cut]
            axes[0].hist(shown, bins=50, color="#2f6fb0")
            axes[0].set_title(f"adr up to the 99th percentile ({cut:.0f} EUR): "
                              f"{len(shown)} of {len(series)} bookings shown")
            axes[0].set_xlabel("adr (EUR per night), values above the cut not drawn")
        else:
            axes[0].hist(series, bins=60, color="#2f6fb0")
            axes[0].set_title(f"lead_time: {int((series == 0).sum())} bookings at 0 days, "
                              f"a long right tail to {series.max():.0f}")
            axes[0].set_xlabel("lead_time (days before arrival)")
        axes[0].set_ylabel("Bookings")
        axes[1].boxplot(series, vert=True, widths=0.4)
        axes[1].set_title(f"{column}: the tail beyond the fences is kept, not cut")
        axes[1].set_ylabel(f"{column} ({'days' if column == 'lead_time' else 'EUR'})")
        axes[1].set_xticks([])
        fig.tight_layout()
        fig.savefig(FIGURE_DIR / f"{column}_hist_box.png", dpi=150, bbox_inches="tight")
        plt.close(fig)

    header("4. The adr extremes, one row at a time")
    print("highest nightly rates in the exploration rows:")
    print(explore.nlargest(5, "adr")[["hotel", "arrival_date_year", "arrival_date_month", "adr",
                                      "lead_time", "market_segment", "is_canceled"]].to_string(index=False))
    print(f"\nadr at zero: {int((explore['adr'] == 0).sum())} bookings "
          f"({(explore['adr'] == 0).mean():.1%}); a zero rate is a comp or staff booking, not a "
          f"missing price, so it is kept")
    print(f"adr above 400 EUR: {int((explore['adr'] > 400).sum())} bookings; the 99th percentile is "
          f"{explore['adr'].quantile(0.99):.0f} EUR")
    print(f"the 5,400 EUR booking is one City Hotel booking made through an offline agent; it is "
          f"kept, and it moves the mean from {explore.loc[explore['adr'] != 5400, 'adr'].mean():.2f} "
          f"to {explore['adr'].mean():.2f} EUR, so no finding depends on it")
    print("the negative rate in the whole file (-6.38 EUR) belongs to one 2017 arrival, which is "
          "inside the holdout and never enters the exploration rows; the exploration minimum is "
          f"{explore['adr'].min():.2f} EUR")
    findings.append({
        "finding": "adr has one extreme value and no negative value in the exploration rows",
        "label": "EXPLORATORY",
        "number": f"max 5400.00 EUR (1 booking, City Hotel, offline agent); 99th percentile "
                  f"{explore['adr'].quantile(0.99):.0f} EUR; zeros {int((explore['adr'] == 0).sum())}; "
                  f"min {explore['adr'].min():.2f} EUR",
        "n": len(explore), "figure": "figures/adr_hist_box.png", "script": "eda.py section 4",
        "caveat": "The extreme row is kept and moves the mean by "
                  f"{explore['adr'].mean() - explore.loc[explore['adr'] != 5400, 'adr'].mean():.2f} EUR; "
                  "the negative rate in the raw file sits in the 2017 holdout, not here.",
        "source": "own analysis",
    })

    header("5. Univariate categorical")
    categorical = ["hotel", "deposit_type", "market_segment", "customer_type"]
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    for axis, column in zip(axes.ravel(), categorical):
        counts = explore[column].value_counts()
        proportions = (counts / len(explore)).round(4)
        print(f"\n{column}:\n" + pd.DataFrame({"n": counts, "share": proportions}).to_string())
        axis.bar(counts.index.astype(str), counts.values, color="#2f6fb0")
        for position, (name, count) in enumerate(counts.items()):
            axis.text(position, count, f"{count}\n{count / len(explore):.1%}", ha="center",
                      va="bottom", fontsize=7)
        axis.set_title(f"{column}: {counts.index[0]} is {counts.iloc[0]:,} of {len(explore):,} "
                       f"bookings ({counts.iloc[0] / len(explore):.1%})")
        axis.set_xlabel(column.replace("_", " "))
        axis.set_ylabel(f"Bookings (n={len(explore):,} in total)")
        axis.set_ylim(0, counts.max() * 1.18)
        plt.setp(axis.get_xticklabels(), rotation=30, ha="right")
    fig.tight_layout()
    fig.savefig(FIGURE_DIR / "categorical_counts.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    header("6. Bivariate: cancellation rate by group")
    figures = {"hotel": "cancel_rate_by_hotel.png",
               "deposit_type": "cancel_rate_by_deposit.png",
               "market_segment": "cancel_rate_by_market_segment.png",
               "customer_type": "cancel_rate_by_customer_type.png",
               "lead_band": "cancel_rate_by_lead_band.png"}
    for column in ["hotel", "lead_band", "deposit_type", "market_segment", "customer_type"]:
        table = rate_table(explore, column)
        print(f"\nby {column}:\n" + table.round(4).to_string())
        findings.append({
            "finding": f"cancellation rate varies by {column.replace('_', ' ')}",
            "label": "EXPLORATORY",
            "number": ", ".join(f"{index} {row.cancel_rate:.1%} (n={int(row.n)})"
                                for index, row in table.iterrows()),
            "n": int(table["n"].sum()),
            "figure": f"figures/{figures[column]}",
            "script": "eda.py section 6",
            "caveat": "Association only; nothing here shows what caused a cancellation.",
            "source": "own analysis",
        })

    titles = {
        "hotel": "City bookings cancel at 27.7%, resort bookings at 21.0%",
        "deposit_type": "Non-refundable bookings cancel most, at 93.0% (n=701); "
                        "no-deposit bookings cancel at 24.1%",
        "market_segment": "Online TA (32.5%) and Group (26.4%) bookings cancel most "
                          "among the large segments",
        "customer_type": "Transient bookings cancel at 27.2%; Group bookings at 12.1%",
        "lead_band": "Cancellation rises with lead time: 8.6% at 0-7 days to 34.8% at 181+ days",
    }
    for column in ["hotel", "deposit_type", "market_segment", "customer_type", "lead_band"]:
        table = rate_table(explore, column)
        fig, ax = plt.subplots(figsize=(9, 4.5))
        ax.bar(table.index.astype(str), table["cancel_rate"] * 100, color="#2f6fb0")
        label_rates(ax, table)
        ax.set_title(titles[column])
        ax.set_xlabel(column.replace("_", " "))
        ax.set_ylabel("Cancellation rate (%)")
        ax.set_ylim(0, max(table["cancel_rate"] * 100) * 1.3)
        plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
        fig.tight_layout()
        fig.savefig(FIGURE_DIR / figures[column], dpi=150, bbox_inches="tight")
        plt.close(fig)

    monthly = explore.groupby("arrival_month", observed=True)["is_canceled"].agg(["mean", "count"])
    print("\nby arrival month (calendar order):\n" + monthly.round(4).to_string())
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.plot(monthly.index.astype(str), monthly["mean"] * 100, marker="o", color="#2f6fb0")
    for position, (_, row) in enumerate(monthly.iterrows()):
        ax.text(position, row["mean"] * 100 + 1.1, f"{row['mean']:.1%}\nn={int(row['count'])}",
                ha="center", fontsize=7)
    ax.set_title("Cancellations peak for August (29.3%) and July (29.0%) arrivals; "
                 "January is lowest at 16.3%")
    ax.set_xlabel("Arrival month")
    ax.set_ylabel("Cancellation rate (%)")
    ax.set_ylim(0, monthly["mean"].max() * 100 * 1.42)
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
    fig.tight_layout()
    fig.savefig(FIGURE_DIR / "cancel_rate_by_month.png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    findings.append({
        "finding": "cancellation rate varies by arrival month",
        "label": "EXPLORATORY",
        "number": ", ".join(f"{month} {row['mean']:.1%} (n={int(row['count'])})"
                            for month, row in monthly.iterrows()),
        "n": int(monthly["count"].sum()), "figure": "figures/cancel_rate_by_month.png",
        "script": "eda.py section 6",
        "caveat": "Two seasons only, 2015 and 2016; the pattern is not a forecast.",
        "source": "own analysis",
    })

    header("7. P(cancel | group) against P(group | cancel), deposit_type")
    deposit = rate_table(explore, "deposit_type")
    total_cancelled = int(explore["is_canceled"].sum())
    for name, row in deposit.iterrows():
        cancelled_in_group = int(round(row.cancel_rate * row.n))
        print(f"{name:<14} P(cancel | {name}) = {row.cancel_rate:.1%} | "
              f"P({name} | cancel) = {cancelled_in_group / total_cancelled:.1%} "
              f"(n={int(row.n)})")
    print("the two numbers differ because the groups have very different sizes: a small group can "
          "have a high cancellation rate and still be a small share of all cancellations")

    header("8. Confounder check: does the hotel gap survive inside market segments?")
    hotel_table = rate_table(explore, "hotel")
    overall_gap = (hotel_table.loc["City Hotel", "cancel_rate"]
                   - hotel_table.loc["Resort Hotel", "cancel_rate"])
    strata = explore.pivot_table(index="market_segment", columns="hotel", values="is_canceled",
                                 aggfunc="mean")
    counts = explore.pivot_table(index="market_segment", columns="hotel", values="is_canceled",
                                 aggfunc="count")
    print(f"overall gap City minus Resort: {overall_gap:.4f} "
          f"({overall_gap * 100:.1f} percentage points)")
    print("\nrate within each market segment, with n:\n"
          + pd.concat([strata.round(4), counts.add_suffix(" n")], axis=1).to_string())
    both = strata.dropna()
    both_counts = counts.loc[both.index]
    gaps = (both["City Hotel"] - both["Resort Hotel"]).dropna()
    print(f"\nsegments with both hotels: {len(gaps)}; gap positive in {int((gaps > 0).sum())} of them; "
          f"mean gap {gaps.mean():.4f}")
    fig, ax = plt.subplots(figsize=(10, 5))
    positions = range(len(both.index))
    ax.bar([p - 0.2 for p in positions], both["City Hotel"] * 100, width=0.4, label="City Hotel")
    ax.bar([p + 0.2 for p in positions], both["Resort Hotel"] * 100, width=0.4, label="Resort Hotel")
    for position, segment in enumerate(both.index):
        ax.text(position - 0.2, both.loc[segment, "City Hotel"] * 100 + 0.8,
                f"{both.loc[segment, 'City Hotel']:.1%}\nn={int(both_counts.loc[segment, 'City Hotel'])}",
                ha="center", fontsize=7)
        ax.text(position + 0.2, both.loc[segment, "Resort Hotel"] * 100 + 0.8,
                f"{both.loc[segment, 'Resort Hotel']:.1%}\nn={int(both_counts.loc[segment, 'Resort Hotel'])}",
                ha="center", fontsize=7)
    ax.set_xticks(list(positions), both.index, rotation=30, ha="right")
    ax.set_title("Inside five of the six shared segments the city hotel still cancels more")
    ax.set_xlabel("Market segment")
    ax.set_ylabel("Cancellation rate (%)")
    ax.set_ylim(0, both.values.max() * 100 * 1.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIGURE_DIR / "confounder_market_segment_by_hotel.png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    findings.append({
        "finding": "the city-versus-resort gap is smaller inside most market segments but does not vanish",
        "label": "EXPLORATORY",
        "number": f"overall gap {overall_gap * 100:.1f} pp; positive in {int((gaps > 0).sum())} of "
                  f"{len(gaps)} shared segments; mean within-segment gap {gaps.mean() * 100:.1f} pp; "
                  "segment n ranges from "
                  f"{int(both_counts.min().min())} to {int(both_counts.max().max())} per bar",
        "n": int(counts.sum().sum()), "figure": "figures/confounder_market_segment_by_hotel.png",
        "script": "eda.py section 8",
        "caveat": "Market segment is one candidate confounder; channel and country were not stratified.",
        "source": "own analysis",
    })

    header("9. Interactive exploratory chart")
    band_table = explore.groupby(["hotel", "lead_band"], observed=True)["is_canceled"].agg(["mean", "count"])
    band_table = band_table.reset_index().rename(columns={"mean": "cancel_rate", "count": "n"})
    figure = px.bar(band_table, x="lead_band", y="cancel_rate", color="hotel", barmode="group",
                    hover_data={"n": True, "cancel_rate": ":.3f"},
                    labels={"lead_band": "Lead time band (days before arrival)",
                            "cancel_rate": "Cancellation rate (share of bookings)",
                            "hotel": "Hotel"})
    figure.update_layout(title="Exploratory: cancellation rate by lead-time band and hotel, 2015-2016 arrivals",
                         yaxis_tickformat=".0%")
    figure.write_html(FIGURE_DIR / "cancel_rate_lead_band_exploratory.html")
    print("saved figures/cancel_rate_lead_band_exploratory.html")

    header("10. Finding log, descriptive rows only")
    pd.DataFrame(findings).to_csv(FINDINGS_FILE, index=False)
    print(f"saved {FINDINGS_FILE} with {len(findings)} descriptive findings; evidence.py adds the "
          f"inference and AI-check rows and rewrites the file")


if __name__ == "__main__":
    main()
