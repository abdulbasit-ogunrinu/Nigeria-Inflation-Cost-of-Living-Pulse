from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "clean"
OUT = ROOT / "outputs"
TABLES = OUT / "tables"

OLD = "2009_base"
NEW = "2024_base"
WINDOWS = {OLD: ("2019-01", "2024-09"), NEW: ("2023-01", "2026-10")}
FOOD_GROUPS = [
    "Food",
    "Imported food",
    "Farm produce",
    "Food and non-alcoholic beverages",
    "All items less food",
    "All items less food and non-alcoholic beverages",
]


def window(frame: pd.DataFrame) -> pd.DataFrame:
    parts = []
    for regime, (start, end) in WINDOWS.items():
        part = frame[(frame["regime"] == regime) &
                     (frame["month"] >= start) & (frame["month"] <= end)].copy()
        parts.append(part)
    return pd.concat(parts, ignore_index=True).sort_values(["regime", "month"])


def fmt(value, digits: int = 1) -> str:
    if pd.isna(value):
        return "n/a"
    return f"{value:,.{digits}f}"


def save(frame: pd.DataFrame, name: str) -> None:
    frame.to_csv(TABLES / name, index=False)


def phase(month: str) -> str:
    if month <= "2020-02":
        return "Pre-COVID"
    if month <= "2021-12":
        return "COVID and reopening"
    if month <= "2023-06":
        return "Global/fuel shock"
    if month <= "2024-09":
        return "Devaluation and subsidy removal"
    return "Rebased series"


def cumulative(frame: pd.DataFrame, regime: str, start: str, end: str, column: str) -> float:
    part = frame[(frame["regime"] == regime) &
                 (frame["month"] >= start) & (frame["month"] <= end)][column].dropna()
    if len(part) < 2:
        return np.nan
    return (part.iloc[-1] / part.iloc[0] - 1) * 100


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)

    national = pd.read_csv(CLEAN / "national_monthly.csv")
    divisions = pd.read_csv(CLEAN / "divisions_long.csv")
    states = pd.read_csv(CLEAN / "state_monthly.csv")
    groups_path = CLEAN / "composite_groups_long.csv"
    groups = pd.read_csv(groups_path) if groups_path.exists() else pd.DataFrame()

    nat = window(national)
    div = window(divisions)
    sta = window(states)
    grp = window(groups) if not groups.empty else pd.DataFrame()
    nat["phase"] = nat["month"].map(phase)

    latest_new = nat[nat["regime"] == NEW].sort_values("month").tail(1)
    latest_old = nat[nat["regime"] == OLD].sort_values("month").tail(1)
    if latest_new.empty:
        raise SystemExit("No new-base national rows found; check the cleaned data.")
    new_latest = latest_new.iloc[0]
    old_latest = latest_old.iloc[0] if not latest_old.empty else None
    new_month = new_latest["month"]
    headline_new = float(new_latest["yoy_all"])

    series_summary = []
    for regime, frame in nat.groupby("regime"):
        for column, name in [("yoy_all", "Headline"), ("yoy_food", "Food"),
                             ("yoy_core", "Core")]:
            values = frame.dropna(subset=[column])
            peak = values.loc[values[column].idxmax()]
            trough = values.loc[values[column].idxmin()]
            series_summary.append({
                "regime": regime, "series": name, "months": len(values),
                "mean_yoy": values[column].mean(), "median_yoy": values[column].median(),
                "min_yoy": values[column].min(), "max_yoy": values[column].max(),
                "peak_month": peak["month"], "trough_month": trough["month"],
                "first_month": values.iloc[0]["month"], "first_yoy": values.iloc[0][column],
                "last_month": values.iloc[-1]["month"], "last_yoy": values.iloc[-1][column],
            })
    series_summary = pd.DataFrame(series_summary)
    save(series_summary, "national_summary.csv")

    phase_summary = (nat.groupby(["regime", "phase"], as_index=False)
                     .agg(months=("month", "count"), headline=("yoy_all", "mean"),
                          food=("yoy_food", "mean"), core=("yoy_core", "mean"),
                          mom_headline=("mom_all", "mean")))
    save(phase_summary, "phase_summary.csv")

    gaps = nat[["regime", "month", "yoy_all", "yoy_food", "yoy_core", "phase"]].copy()
    gaps["food_minus_headline"] = gaps["yoy_food"] - gaps["yoy_all"]
    gaps["core_minus_headline"] = gaps["yoy_core"] - gaps["yoy_all"]
    gaps["food_gap_12m"] = (gaps.groupby("regime")["food_minus_headline"]
                            .transform(lambda x: x.rolling(12, min_periods=6).mean()))
    gaps["core_gap_12m"] = (gaps.groupby("regime")["core_minus_headline"]
                            .transform(lambda x: x.rolling(12, min_periods=6).mean()))
    save(gaps, "inflation_gaps.csv")
    gap_extremes = pd.concat([
        gaps.nlargest(6, "food_minus_headline"),
        gaps.nsmallest(6, "food_minus_headline"),
        gaps.nlargest(6, "core_minus_headline"),
        gaps.nsmallest(6, "core_minus_headline"),
    ]).drop_duplicates(["regime", "month"]).sort_values("month")
    save(gap_extremes, "gap_extremes.csv")

    momentum = nat[nat["regime"] == NEW].tail(36)[
        ["month", "yoy_all", "mom_all", "yoy_food", "mom_food", "yoy_core", "mom_core"]
    ].copy()
    momentum["annualised_mom"] = ((1 + momentum["mom_all"] / 100) ** 12 - 1) * 100
    momentum["inherited_pp"] = ((1 + momentum["yoy_all"] / 100) /
                                (1 + momentum["mom_all"] / 100) - 1) * 100
    momentum["interaction_pp"] = momentum["mom_all"] / 100 * momentum["inherited_pp"]
    momentum["current_plus_interaction_pp"] = momentum["mom_all"] + momentum["interaction_pp"]
    momentum["mom_all_12m_avg"] = momentum["mom_all"].rolling(12, min_periods=6).mean()
    save(momentum, "momentum_decomposition.csv")

    latest_div = div[(div["regime"] == NEW) & (div["month"] == new_month)].copy()
    latest_div = latest_div.sort_values("contribution_pp", ascending=False)
    contribution_sum = float(latest_div["contribution_pp"].sum())
    save(latest_div, "division_contributions_latest.csv")
    months_new = sorted(div[div["regime"] == NEW]["month"].unique())
    previous_month = months_new[-13] if len(months_new) >= 13 else months_new[0]
    previous_div = div[(div["regime"] == NEW) & (div["month"] == previous_month)].copy()
    previous_div = previous_div.sort_values("contribution_pp", ascending=False).head(5)
    save(previous_div, "division_contributions_year_ago.csv")

    div = div.copy()
    div["year"] = div["month"].str[:4]
    div["regime_year"] = div["regime"].str.replace("_base", "", regex=False) + " " + div["year"]
    annual_contrib = (div.groupby(["regime", "regime_year", "division"], as_index=False)
                      .agg(mean_yoy=("yoy", "mean"), mean_contribution_pp=("contribution_pp", "mean")))
    save(annual_contrib, "division_contributions_annual.csv")

    if not grp.empty:
        grp_latest = grp[(grp["regime"] == NEW) & (grp["month"] == new_month) &
                         grp["group"].isin(FOOD_GROUPS)].copy()
        grp_latest["contribution_pp"] = grp_latest["weight_share"] * grp_latest["yoy"]
        grp_latest = grp_latest.sort_values("yoy", ascending=False)
        save(grp_latest, "food_groups_latest.csv")
        grp = grp.copy()
        grp["year"] = grp["month"].str[:4]
        grp_annual = (grp[grp["group"].isin(FOOD_GROUPS)]
                      .groupby(["regime", "year", "group"], as_index=False)
                      .agg(mean_yoy=("yoy", "mean"), weight_share=("weight_share", "first")))
        save(grp_annual, "food_groups_annual.csv")
    else:
        grp_latest = pd.DataFrame()

    state_latest = sta[(sta["regime"] == NEW) & (sta["month"] == new_month)].copy()
    state_latest = state_latest.dropna(subset=["yoy_all"])
    if state_latest.empty and not sta[sta["regime"] == NEW].empty:
        state_month = sta[sta["regime"] == NEW]["month"].max()
        state_latest = sta[(sta["regime"] == NEW) & (sta["month"] == state_month)].copy()
    state_month = state_latest.iloc[0]["month"] if not state_latest.empty else new_month
    state_latest = state_latest.sort_values("yoy_all")
    save(state_latest, "state_latest.csv")

    state_frame = sta.dropna(subset=["yoy_all"]).copy()
    state_frame["year"] = state_frame["month"].str[:4]
    state_annual = (state_frame.groupby(["regime", "year", "state"], as_index=False)
                    .agg(mean_yoy_all=("yoy_all", "mean"), mean_yoy_food=("yoy_food", "mean")))
    save(state_annual, "state_annual_summary.csv")

    dispersion = (state_frame.groupby(["regime", "month"])["yoy_all"]
                  .agg(["min", "max", "mean", "std", "count"]).reset_index())
    dispersion["spread"] = dispersion["max"] - dispersion["min"]
    dispersion = dispersion.merge(
        nat[["regime", "month", "yoy_all"]].rename(columns={"yoy_all": "national_yoy"}),
        on=["regime", "month"], how="left")
    save(dispersion, "state_dispersion.csv")

    old_part = national[(national["regime"] == OLD) &
                        (national["month"] >= WINDOWS[OLD][0]) &
                        (national["month"] <= WINDOWS[OLD][1])][
                            ["month", "yoy_all", "yoy_food", "yoy_core"]]
    new_part = national[(national["regime"] == NEW) &
                        (national["month"] >= WINDOWS[NEW][0]) &
                        (national["month"] <= WINDOWS[NEW][1])][
                            ["month", "yoy_all", "yoy_food", "yoy_core"]]
    overlap = old_part.rename(columns={c: f"{c}_old" for c in
                                       ["yoy_all", "yoy_food", "yoy_core"]}).merge(
        new_part.rename(columns={c: f"{c}_new" for c in
                                 ["yoy_all", "yoy_food", "yoy_core"]}), on="month")
    for column in ["yoy_all", "yoy_food", "yoy_core"]:
        overlap[f"diff_{column}"] = overlap[f"{column}_new"] - overlap[f"{column}_old"]
    save(overlap, "rebasing_overlap.csv")

    weights = divisions.groupby(["regime", "division"])["weight_share"].first().reset_index()
    weights = weights.pivot(index="division", columns="regime", values="weight_share")
    for regime in [OLD, NEW]:
        if regime not in weights.columns:
            weights[regime] = np.nan
    weights["change_pp"] = (weights[NEW] - weights[OLD]) * 100
    weights = weights.reset_index()
    save(weights, "methodology_weights.csv")

    validation = nat.dropna(subset=["published_yoy_all", "yoy_all"]).copy()
    validation["abs_diff"] = (validation["yoy_all"] - validation["published_yoy_all"]).abs()
    validation_summary = pd.DataFrame([{
        "matched_months": len(validation),
        "mean_abs_diff_pp": validation["abs_diff"].mean(),
        "max_abs_diff_pp": validation["abs_diff"].max(),
    }])
    save(validation_summary, "published_yoy_validation.csv")

    plt.style.use("seaborn-v0_8-whitegrid")
    fig, axes = plt.subplots(3, 2, figsize=(14, 13))
    fig.suptitle("Nigeria inflation and cost-of-living pulse, 2019–2026", fontsize=17,
                 fontweight="bold")
    colors = {"Headline": "#1f4e79", "Food": "#c0392b", "Core": "#148f77"}

    for ax, regime, title in zip(
        axes[0], [OLD, NEW],
        ["Headline / food / core — 2009 base (2019–2024)",
         "Headline / food / core — 2024 base (2023–2026)"],
    ):
        part = nat[nat["regime"] == regime].copy()
        part["date"] = pd.PeriodIndex(part["month"], freq="M").to_timestamp()
        for column, label in [("yoy_all", "Headline"), ("yoy_food", "Food"),
                              ("yoy_core", "Core")]:
            ax.plot(part["date"], part[column], label=label, color=colors[label],
                    linewidth=1.8 if label == "Headline" else 1.4)
        ax.set_title(title, fontsize=11)
        ax.set_ylabel("YoY %")
        ax.legend(fontsize=8, ncol=3, frameon=False)
        ax.tick_params(labelsize=8)

    for ax, column, title in zip(
        axes[1], ["food_minus_headline", "core_minus_headline"],
        ["Food minus headline (pp)", "Core minus headline (pp)"],
    ):
        for regime, color in [(OLD, "#1f4e79"), (NEW, "#d17c00")]:
            part = gaps[gaps["regime"] == regime].copy()
            part["date"] = pd.PeriodIndex(part["month"], freq="M").to_timestamp()
            ax.plot(part["date"], part[column], color=color, linewidth=1.5,
                    label="2009 base" if regime == OLD else "2024 base")
            rolling = "food_gap_12m" if column == "food_minus_headline" else "core_gap_12m"
            ax.plot(part["date"], part[rolling], color=color, linewidth=1.0,
                    linestyle="--", alpha=0.7)
        ax.axhline(0, color="grey", linewidth=0.8)
        ax.set_title(title, fontsize=11)
        ax.set_ylabel("pp")
        ax.legend(fontsize=8, frameon=False)
        ax.tick_params(labelsize=8)

    ax = axes[2, 0]
    top = latest_div.head(10).iloc[::-1]
    labels = [name[:44] for name in top["division"]]
    bars = ax.barh(labels, top["contribution_pp"], color="#2c6eaa")
    ax.set_title(f"Division contributions to headline YoY — {new_month} (pp)", fontsize=11)
    ax.set_xlabel("percentage points")
    ax.tick_params(labelsize=8)
    for bar, value in zip(bars, top["contribution_pp"]):
        ax.text(value, bar.get_y() + bar.get_height() / 2, f" {value:.1f}",
                va="center", fontsize=8)

    ax = axes[2, 1]
    if not state_latest.empty:
        ordered = state_latest.sort_values("yoy_all")
        ax.scatter(ordered["yoy_all"], range(len(ordered)), s=18, color="#8e44ad")
        ax.axvline(headline_new, color="#c0392b", linestyle="--", linewidth=1.2,
                   label=f"national {headline_new:.1f}%")
        ax.set_yticks(range(len(ordered)))
        ax.set_yticklabels(ordered["state"], fontsize=6)
        ax.set_title(f"State all-items YoY — {state_month}", fontsize=11)
        ax.set_xlabel("YoY %")
        ax.legend(fontsize=8, frameon=False)
    else:
        ax.text(0.5, 0.5, "No state data for latest month", ha="center", va="center")
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(OUT / "small_multiples.png", dpi=150)
    plt.close(fig)

    fig, axes = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
    recent = momentum.tail(24).copy()
    recent["date"] = pd.PeriodIndex(recent["month"], freq="M").to_timestamp()
    axes[0].plot(recent["date"], recent["yoy_all"], label="Headline YoY", color="#1f4e79")
    axes[0].plot(recent["date"], recent["annualised_mom"], label="Annualised MoM",
                 color="#d17c00", linestyle="--")
    axes[0].set_title("YoY versus annualised current-month momentum")
    axes[0].set_ylabel("%")
    axes[0].legend(fontsize=9, frameon=False)
    axes[1].bar(recent["date"], recent["inherited_pp"], label="Inherited 11 months",
                color="#7f8c8d")
    axes[1].bar(recent["date"], recent["current_plus_interaction_pp"],
                bottom=recent["inherited_pp"], label="Current month + interaction",
                color="#c0392b")
    axes[1].set_title("Decomposition of headline YoY (percentage points)")
    axes[1].set_ylabel("pp")
    axes[1].legend(fontsize=9, frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / "momentum.png", dpi=150)
    plt.close(fig)

    if not overlap.empty:
        fig, axes = plt.subplots(2, 1, figsize=(11, 7), sharex=True)
        dates = pd.PeriodIndex(overlap["month"], freq="M").to_timestamp()
        axes[0].plot(dates, overlap["yoy_all_old"], label="2009 base", color="#1f4e79")
        axes[0].plot(dates, overlap["yoy_all_new"], label="2024 base", color="#d17c00")
        axes[0].set_title("Same months measured under both CPI bases — headline YoY")
        axes[0].set_ylabel("YoY %")
        axes[0].legend(fontsize=9, frameon=False)
        axes[1].bar(dates, overlap["diff_yoy_all"], color="#2c6eaa")
        axes[1].axhline(0, color="grey", linewidth=0.8)
        axes[1].set_title("New base minus old base (pp)")
        axes[1].set_ylabel("pp")
        fig.tight_layout()
        fig.savefig(OUT / "rebasing_comparison.png", dpi=150)
        plt.close(fig)

    heat_rank = (annual_contrib.groupby("division")["mean_contribution_pp"]
                 .apply(lambda x: x.abs().mean()).sort_values(ascending=False).head(8).index)
    heat_data = annual_contrib[annual_contrib["division"].isin(heat_rank)]
    heat_data = heat_data.pivot(index="regime_year", columns="division",
                                values="mean_contribution_pp").fillna(0)
    fig, ax = plt.subplots(figsize=(11, 5))
    image = ax.imshow(heat_data.values, aspect="auto", cmap="RdYlBu_r")
    ax.set_xticks(range(len(heat_data.columns)))
    ax.set_xticklabels([name[:26] for name in heat_data.columns], rotation=45, ha="right",
                       fontsize=8)
    ax.set_yticks(range(len(heat_data.index)))
    ax.set_yticklabels(heat_data.index, fontsize=8)
    fig.colorbar(image, ax=ax, label="mean contribution (pp)")
    ax.set_title("Annual COICOP division contributions to headline inflation")
    fig.tight_layout()
    fig.savefig(OUT / "contribution_heatmap.png", dpi=150)
    plt.close(fig)

    if not grp.empty:
        group_part = grp[(grp["regime"] == NEW) & (grp["group"].isin(FOOD_GROUPS))].copy()
        group_part["date"] = pd.PeriodIndex(group_part["month"], freq="M").to_timestamp()
        fig, ax = plt.subplots(figsize=(12, 6))
        for group, color in zip(
            ["Food", "Imported food", "Farm produce", "Food and non-alcoholic beverages"],
            ["#c0392b", "#d17c00", "#8e44ad", "#148f77"],
        ):
            part = group_part[group_part["group"] == group]
            if not part.empty:
                ax.plot(part["date"], part["yoy"], label=group, color=color, linewidth=1.5)
        ax.set_title("Food-related aggregate inflation — 2024 base")
        ax.set_ylabel("YoY %")
        ax.legend(fontsize=9, frameon=False)
        fig.tight_layout()
        fig.savefig(OUT / "food_groups.png", dpi=150)
        plt.close(fig)

    if not dispersion.empty:
        part = dispersion[dispersion["regime"] == NEW].copy()
        part["date"] = pd.PeriodIndex(part["month"], freq="M").to_timestamp()
        fig, ax = plt.subplots(figsize=(12, 6))
        ax.plot(part["date"], part["min"], color="#148f77", label="lowest state")
        ax.plot(part["date"], part["max"], color="#c0392b", label="highest state")
        ax.plot(part["date"], part["national_yoy"], color="#1f4e79", linewidth=1.8,
                label="national headline")
        ax.set_title("State dispersion versus national headline — 2024 base")
        ax.set_ylabel("YoY %")
        ax.legend(fontsize=9, frameon=False)
        fig.tight_layout()
        fig.savefig(OUT / "state_dispersion.png", dpi=150)
        plt.close(fig)

    old_mean = nat[nat["regime"] == OLD]
    new_mean = nat[nat["regime"] == NEW]
    gap_old = gaps[gaps["regime"] == OLD]
    gap_new = gaps[gaps["regime"] == NEW]
    widest_food = gaps.loc[gaps["food_minus_headline"].idxmax()]
    widest_core_gap = gaps.loc[gaps["core_minus_headline"].idxmin()]
    latest_momentum = momentum.iloc[-1]
    top3 = latest_div.head(3)
    food_row = latest_div[latest_div["division"] == "Food and non-alcoholic beverages"]
    food_share = (float(food_row.iloc[0]["contribution_pp"]) / headline_new * 100
                  if not food_row.empty and headline_new != 0 else np.nan)
    state_low = state_latest.iloc[0] if not state_latest.empty else None
    state_high = state_latest.iloc[-1] if not state_latest.empty else None
    overlap_abs = overlap["diff_yoy_all"].abs().mean() if not overlap.empty else np.nan
    overlap_corr = overlap["yoy_all_old"].corr(overlap["yoy_all_new"]) if len(overlap) > 2 else np.nan
    food_weight_old = groups[(groups["regime"] == OLD) & (groups["group"] == "Food")][
        "weight_share"].iloc[0] if not groups.empty else np.nan
    food_weight_new = groups[(groups["regime"] == NEW) & (groups["group"] == "Food")][
        "weight_share"].iloc[0] if not groups.empty else np.nan
    food_div_old = weights.loc[weights["division"] == "Food and non-alcoholic beverages", OLD]
    food_div_new = weights.loc[weights["division"] == "Food and non-alcoholic beverages", NEW]
    food_div_old = float(food_div_old.iloc[0]) if len(food_div_old) else np.nan
    food_div_new = float(food_div_new.iloc[0]) if len(food_div_new) else np.nan
    validation_mean = validation_summary.iloc[0]["mean_abs_diff_pp"]
    cum_old = cumulative(national, OLD, "2019-01", "2024-09", "index_all")
    cum_new = cumulative(national, NEW, "2023-01", "2026-10", "index_all")
    cum_food_new = cumulative(national, NEW, "2023-01", "2026-10", "index_food")
    food_bits = "; ".join(
        f"{row.group} {fmt(row.yoy)}%" for row in grp_latest.itertuples()
        if row.group in ["Food", "Imported food", "Farm produce"]
    ) if not grp_latest.empty else "not available"

    memo = []
    memo.append("# Nigeria Inflation & Cost-of-Living Pulse — research memo")
    memo.append("")
    memo.append("**Question.** How have headline, food and core inflation evolved since 2019, "
                "where have they diverged, and what is driving household cost-of-living pressure?")
    memo.append("")
    memo.append("## Findings")
    memo.append("")
    memo.append(
        f"1. **Two regimes, one story of sustained inflation.** Under the 2009 base "
        f"(2019-01 to 2024-09), headline averaged {fmt(old_mean['yoy_all'].mean())}% YoY, "
        f"food {fmt(old_mean['yoy_food'].mean())}% and NBS core "
        f"{fmt(old_mean['yoy_core'].mean())}%. Under the 2024 base (2023-01 to 2026-10), "
        f"the averages were {fmt(new_mean['yoy_all'].mean())}%, "
        f"{fmt(new_mean['yoy_food'].mean())}% and {fmt(new_mean['yoy_core'].mean())}%."
    )
    memo.append(
        f"2. **Food has persistently outrun headline; core has lagged.** The food–headline gap "
        f"averaged {fmt(gap_old['food_minus_headline'].mean())} pp in the old base and "
        f"{fmt(gap_new['food_minus_headline'].mean())} pp in the new base, peaking at "
        f"{fmt(widest_food['food_minus_headline'])} pp in {widest_food['month']}. Core ran "
        f"{fmt(abs(gap_new['core_minus_headline'].mean()))} pp below headline on average in "
        f"the new base, with the largest downside gap of "
        f"{fmt(abs(widest_core_gap['core_minus_headline']))} pp in {widest_core_gap['month']}."
    )
    memo.append(
        f"3. **Recent disinflation is mostly base effects, not collapse in monthly pressure.** "
        f"At {new_month}, headline was {fmt(headline_new)}% YoY while MoM was "
        f"{fmt(latest_momentum['mom_all'], 2)}% (annualised "
        f"{fmt(latest_momentum['annualised_mom'])}%). Of the YoY rate, "
        f"{fmt(latest_momentum['inherited_pp'])} pp came from the previous 11 months and "
        f"{fmt(latest_momentum['current_plus_interaction_pp'])} pp from the current month "
        f"plus interaction."
    )
    memo.append(
        f"4. **COICOP drivers are concentrated in food and services.** In {new_month} the "
        f"largest positive contributors were "
        + "; ".join(f"{row.division} ({row.contribution_pp:.1f} pp)"
                    for row in top3.itertuples())
        + f". Food and non-alcoholic beverages alone contributed "
          f"{fmt(food_share)}% of the {fmt(headline_new, 2)} pp headline rate. The 13 "
          f"division contributions sum to {fmt(contribution_sum, 2)} pp."
    )
    memo.append(
        f"5. **Food subcategories are not publishable from the supplied workbooks.** The NBS "
        f"files contain composite aggregates, not cereal/meat/fish-level indices. Available "
        f"food-related YoY rates at {new_month} were: {food_bits}. These aggregates overlap "
        f"and must not be summed."
    )
    if state_low is not None and state_high is not None:
        memo.append(
            f"6. **State experiences differ sharply.** At {state_month}, all-items inflation "
            f"ranged from {fmt(state_low['yoy_all'])}% in {state_low['state']} to "
            f"{fmt(state_high['yoy_all'])}% in {state_high['state']}, a "
            f"{fmt(state_high['yoy_all'] - state_low['yoy_all'])} pp spread around a national "
            f"rate of {fmt(headline_new)}%."
        )
    memo.append(
        f"7. **Rebasing changes the basket, not the overlapping YoY rates.** The NBS Food "
        f"index weight falls from {fmt(food_weight_old * 100)}% to "
        f"{fmt(food_weight_new * 100)}%, while the COICOP food-and-drinks division falls from "
        f"{fmt(food_div_old * 100)}% to {fmt(food_div_new * 100)}%; the new basket adds "
        f"insurance and financial services. Across the {len(overlap)} months observed under "
        f"both bases, headline YoY differs by {fmt(overlap_abs, 2)} pp on average "
        f"(correlation {fmt(overlap_corr, 2)}): the back-series preserves the historical "
        f"rates. Index levels are never spliced."
    )
    memo.append(
        f"8. **Cost-of-living reading.** Within the old base the all-items price level rose "
        f"{fmt(cum_old)}% from Jan 2019 to Sep 2024; within the new base it rose "
        f"{fmt(cum_new)}% from Jan 2023 to {new_month}, with the NBS Food index up "
        f"{fmt(cum_food_new)}%. Because food carries a large weight and rises faster than "
        f"core, households face a heavier burden than the core rate suggests."
    )
    memo += [
        "",
        "## Method and caveats",
        "",
        f"- Core means NBS *all items less farm produce and energy*, not a custom non-food "
        f"aggregate. Food inflation means the NBS `Food` index, not COICOP division 01; the "
        f"division is used only for contribution analysis.",
        "- YoY and MoM are computed within one base regime only; no 2009-base level is "
        "compared with a 2024-base level.",
        f"- Computed YoY matches the published Table2 rate to {fmt(validation_mean, 2)} pp "
        f"on average across {len(validation)} matched months.",
        "- Division contributions use base-specific NBS weights times division YoY; "
        "food-related aggregate weights overlap and are not additive.",
        "- The supplied workbooks do not include food subcategory indices, so objective 5 "
        "requires an additional NBS price-subgroup source.",
        "- The state panel has gaps in Nov 2024–Jan 2025; state comparisons use available "
        "months only.",
        "- Source: NBS monthly CPI workbooks, Jan 2019–Oct 2026. Full tables are in "
        "`outputs/tables/`; cleaning decisions are in `data/metadata.md`.",
        "",
    ]
    (OUT / "memo.md").write_text("\n".join(memo), encoding="utf-8")

    print("national summary rows:", len(series_summary))
    print("latest new-base month:", new_month, "headline YoY:", round(headline_new, 2))
    print("top contributions:")
    print(latest_div.head(5)[["division", "weight_share", "yoy", "contribution_pp"]].to_string(index=False))
    print("contribution sum:", round(contribution_sum, 2), "headline:", round(headline_new, 2))
    print("overlap months:", len(overlap), "mean abs headline diff:", round(overlap_abs, 2))
    print("state range:", state_low["state"] if state_low is not None else None,
          state_high["state"] if state_high is not None else None)
    print("wrote", OUT / "memo.md", "and", len(list(TABLES.glob('*.csv'))), "tables")


if __name__ == "__main__":
    main()
