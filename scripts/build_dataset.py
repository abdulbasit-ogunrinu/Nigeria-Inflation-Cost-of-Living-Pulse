"""Consolidate NBS CPI workbooks (2019-2026) into tidy analysis tables.

Decisions (confirmed):
  * Core = NBS "All items less farm produce and energy" (Table2 column c4 in both bases).
  * Base regimes are kept separate; inflation rates are computed within a regime only.
  * State panel is included from Table-5.

Outputs:
  data/clean/national_monthly.csv
  data/clean/divisions_long.csv
  data/clean/state_monthly.csv
  data/metadata.md
"""

from __future__ import annotations

import re
from pathlib import Path
from datetime import datetime

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT
OUT = ROOT / "data" / "clean"
META = ROOT / "data" / "metadata.md"

MONTH_ALIASES = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2, "febuary": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}

OLD_DIV_COUNT = 12                     # 2009 base
NEW_DIV_COUNT = 13                     # 2024 base


def engine_for(path: Path) -> str:
    return "xlrd" if path.suffix.lower() == ".xls" else "openpyxl"


def as_number(value):
    if pd.isna(value):
        return np.nan
    try:
        return float(value)
    except (TypeError, ValueError):
        return np.nan


def parse_month(value):
    if isinstance(value, (pd.Timestamp, datetime)):
        return value.month
    if value is None or pd.isna(value):
        return None
    text = re.sub(r"[^a-z]", "", str(value).lower())
    if text in MONTH_ALIASES:
        return MONTH_ALIASES[text]
    for key, month in MONTH_ALIASES.items():
        if len(key) == 3 and text.startswith(key):
            return month
    return None


def parse_date_month(value):
    if isinstance(value, (pd.Timestamp, datetime)):
        return (value.year, value.month)
    text = str(value)
    match = re.search(r"(19|20)\d{2}[^\d]{1,3}(0?[1-9]|1[0-2])", text)
    if match:
        year = int(match.group(0)[:4])
        month = int(match.group(2))
        return year, month
    return None


def detect_regime(raw: pd.DataFrame) -> str | None:
    """Look at the title rows of a sheet for the base year."""
    text = " ".join(
        str(raw.iat[r, c])
        for r in range(min(4, len(raw)))
        for c in range(raw.shape[1])
    ).lower()
    if "2009" in text:
        return "2009_base"
    if "2024" in text:
        return "2024_base"
    return None


def find_header_row(raw: pd.DataFrame, token: str = "all items", limit: int = 8) -> int | None:
    for r in range(min(limit, len(raw))):
        for c in range(raw.shape[1]):
            value = raw.iat[r, c]
            if isinstance(value, str) and token in value.strip().lower():
                return r
    return None


def find_weights_row(raw: pd.DataFrame, header_row: int, limit: int = 3) -> int | None:
    for r in range(header_row, min(header_row + limit + 1, len(raw))):
        for c in range(min(3, raw.shape[1])):
            value = raw.iat[r, c]
            if isinstance(value, str) and "weight" in value.strip().lower():
                return r
    return None


def normalise_name(value) -> str:
    return re.sub(r"\s+", " ", str(value)).strip()


def parse_label_date(value):
    """Read year/month from cells like '95-Jan', 'Oct-24', or a timestamp."""
    if isinstance(value, (pd.Timestamp, datetime)):
        return value.year, value.month
    if value is None or pd.isna(value):
        return None, None
    text = str(value).strip().lower()
    month = None
    for key, candidate in MONTH_ALIASES.items():
        if key in text:
            month = candidate
            break
    match = re.search(r"\b(\d{2})\b", text)
    year = None
    if match:
        short = int(match.group(1))
        year = 1900 + short if short >= 90 else 2000 + short
    return year, month


def header_key(value) -> str:
    return re.sub(r"[^a-z]", "", str(value).lower())


def canonical_division(name: str) -> str:
    """Collapse case/punctuation variants into one label per basket."""
    key = header_key(name)
    if "nonalcoholic" in key and "food" in key:
        return "Food and non-alcoholic beverages"
    if "alcoholic" in key:
        return ("Alcoholic beverages, tobacco and kola" if "kola" in key
                else "Alcoholic beverages, tobacco and narcotics")
    rules = [
        ("insuranceandfinancialservices", "Insurance and financial services"),
        ("personalcare", "Personal care, social protection and miscellaneous goods and services"),
        ("restaurantsandaccomodationservices", "Restaurants and accommodation services"),
        ("restaurantandhotels", "Restaurants and hotels"),
        ("furnishings", "Furnishings, household equipment and routine maintenance"),
        ("housing", "Housing, water, electricity, gas and other fuels"),
        ("clothing", "Clothing and footwear"),
        ("information", "Information and communication"),
        ("communication", "Communication"),
        ("recreation", "Recreation and culture"),
        ("education", "Education"),
        ("transport", "Transport"),
        ("health", "Health"),
        ("miscellaneous", "Miscellaneous goods and services"),
    ]
    for token, label in rules:
        if token in key:
            return label
    return normalise_name(name)


def parse_table2(path: Path) -> tuple[list[dict], list[dict], str | None]:
    """Return (national rows, division rows, regime) from the Table2 sheet.

    Column positions shifted when NBS rebased, so all columns are located by
    their header text instead of hard-coded indices.
    """
    xls = pd.ExcelFile(path, engine=engine_for(path))
    if "Table2" not in xls.sheet_names:
        return [], [], None
    raw = pd.read_excel(path, sheet_name="Table2", engine=engine_for(path), header=None)
    regime = detect_regime(raw)
    if regime is None:
        return [], [], None
    header_row = find_header_row(raw)
    if header_row is None:
        return [], [], regime

    headers = [normalise_name(raw.iat[header_row, c]).lower() for c in range(raw.shape[1])]
    keys = [header_key(h) for h in headers]
    all_col = next((c for c, h in enumerate(headers) if h == "all items"), None)
    if all_col is None:
        return [], [], regime
    core_col = next(
        (c for c in range(all_col + 1, min(all_col + 4, raw.shape[1]))
         if "energy" in headers[c] or "core" in headers[c]),
        all_col + 2,
    )
    food_col = next(
        (c for c in range(all_col + 1, min(all_col + 7, raw.shape[1]))
         if headers[c].startswith("food")),
        all_col + 4,
    )
    div_start = next(
        (c for c in range(food_col + 1, raw.shape[1])
         if keys[c].startswith("food") and "nonalcoholic" in keys[c]),
        None,
    )
    div_count = OLD_DIV_COUNT if regime == "2009_base" else NEW_DIV_COUNT
    div_cols = list(range(div_start, div_start + div_count)) if div_start is not None else []
    mom_col = next((c for c, k in enumerate(keys) if "monthon" in k), None)
    yoy_col = next((c for c, k in enumerate(keys) if "yearon" in k), None)

    # Weights row: the early data row whose all-items cell is ~100 or ~1000.
    weights_row = None
    for r in range(header_row + 1, min(header_row + 4, len(raw))):
        value = as_number(raw.iat[r, all_col])
        if np.isfinite(value) and (abs(value - 100.0) < 0.01 or abs(value - 1000.0) < 0.01):
            weights_row = r
            break
    divisor = 1000.0 if regime == "2009_base" else 100.0

    div_names, weights = {}, {}
    for c in div_cols:
        name = normalise_name(raw.iat[header_row, c])
        if name and name.lower() != "nan":
            div_names[c] = name
        w = as_number(raw.iat[weights_row, c]) if weights_row is not None else np.nan
        weights[c] = w / divisor if np.isfinite(w) else np.nan

    # Rightmost column carrying date labels (e.g. '95-Jan', 'Oct-24', timestamps).
    label_col = None
    for c in reversed(range(raw.shape[1])):
        if c <= all_col:
            break
        sample = [raw.iat[r, c] for r in range(header_row + 1, min(header_row + 8, len(raw)))]
        if any(isinstance(v, (pd.Timestamp, datetime)) or
               (isinstance(v, str) and parse_month(v) is not None) for v in sample):
            label_col = c
            break

    national, divisions = [], []
    current_year, prev_month = None, None
    for r in range(header_row + 1, len(raw)):
        first = raw.iat[r, 0]
        year_num = as_number(first)
        explicit_year = False
        if 1900 < year_num < 2100:
            current_year = int(year_num)
            explicit_year = True
        if isinstance(first, (pd.Timestamp, datetime)):
            current_year, month = first.year, first.month
            explicit_year = True
        else:
            month = parse_month(first)
            if month is None and raw.shape[1] > 1:
                month = parse_month(raw.iat[r, 1])
        label_year, label_month = (None, None)
        if label_col is not None:
            label_year, label_month = parse_label_date(raw.iat[r, label_col])
        if label_year:
            current_year = label_year
            explicit_year = True
        if label_month:
            month = label_month
        if month is None or current_year is None or not np.isfinite(current_year):
            continue
        month = int(month)
        current_year = int(current_year)
        if (not explicit_year and prev_month is not None and month < prev_month):
            current_year += 1

        idx_all = as_number(raw.iat[r, all_col])
        if not np.isfinite(idx_all) or idx_all <= 0:
            continue
        idx_core = as_number(raw.iat[r, core_col]) if core_col < raw.shape[1] else np.nan
        idx_food = as_number(raw.iat[r, food_col]) if food_col < raw.shape[1] else np.nan
        published_mom = as_number(raw.iat[r, mom_col]) if mom_col is not None else np.nan
        published_yoy = as_number(raw.iat[r, yoy_col]) if yoy_col is not None else np.nan
        month_str = f"{current_year:04d}-{month:02d}"
        national.append({
            "month": month_str,
            "regime": regime,
            "index_all": idx_all,
            "index_food": idx_food,
            "index_core": idx_core,
            "published_mom_all": published_mom,
            "published_yoy_all": published_yoy,
            "source_file": path.name,
        })
        for c, name in div_names.items():
            idx = as_number(raw.iat[r, c]) if c < raw.shape[1] else np.nan
            if np.isfinite(idx) and idx > 0:
                divisions.append({
                    "month": month_str,
                    "regime": regime,
                    "division": name,
                    "weight_share": weights.get(c, np.nan),
                    "index": idx,
                    "source_file": path.name,
                })
        prev_month = month
    return national, divisions, regime


def group_match(key: str) -> str | None:
    if "coreindex" in key or "allitemslessfarmproduceandenergy" in key:
        return "Core (all items less farm produce and energy)"
    if "allitemslessfarmproduce" in key:
        return "All items less farm produce"
    if "allitemslessfoodandnonalcoholicbeverages" in key:
        return "All items less food and non-alcoholic beverages"
    if "allitemslessfood" in key:
        return "All items less food"
    if key == "food":
        return "Food"
    if "food" in key and ("nonalcoholic" in key or "bev" in key):
        return "Food and non-alcoholic beverages"
    if "importedfood" in key:
        return "Imported food"
    if "farmproduce" in key:
        return "Farm produce"
    if key == "energy":
        return "Energy"
    if key == "services":
        return "Services"
    if key == "goods":
        return "Goods"
    return None


def parse_table2_groups(path: Path) -> list[dict]:
    xls = pd.ExcelFile(path, engine=engine_for(path))
    if "Table2" not in xls.sheet_names:
        return []
    raw = pd.read_excel(path, sheet_name="Table2", engine=engine_for(path), header=None)
    regime = detect_regime(raw)
    header_row = find_header_row(raw)
    if regime is None or header_row is None:
        return []
    headers = [normalise_name(raw.iat[header_row, c]).lower() for c in range(raw.shape[1])]
    keys = [header_key(h) for h in headers]
    all_col = next((c for c, h in enumerate(headers) if h == "all items"), None)
    if all_col is None:
        return []
    cols = {}
    for c, key in enumerate(keys):
        group = group_match(key)
        if group is not None and group not in cols.values():
            cols[c] = group
    if not cols:
        return []
    weights_row = None
    for r in range(header_row + 1, min(header_row + 4, len(raw))):
        value = as_number(raw.iat[r, all_col])
        if np.isfinite(value) and (abs(value - 100.0) < 0.01 or abs(value - 1000.0) < 0.01):
            weights_row = r
            break
    divisor = 1000.0 if regime == "2009_base" else 100.0
    label_col = None
    for c in reversed(range(raw.shape[1])):
        if c <= all_col:
            break
        sample = [raw.iat[r, c] for r in range(header_row + 1, min(header_row + 8, len(raw)))]
        if any(isinstance(v, (pd.Timestamp, datetime)) or
               (isinstance(v, str) and parse_month(v) is not None) for v in sample):
            label_col = c
            break
    rows = []
    current_year, prev_month = None, None
    for r in range(header_row + 1, len(raw)):
        first = raw.iat[r, 0]
        year_num = as_number(first)
        explicit_year = False
        if 1900 < year_num < 2100:
            current_year = int(year_num)
            explicit_year = True
        if isinstance(first, (pd.Timestamp, datetime)):
            current_year, month = first.year, first.month
            explicit_year = True
        else:
            month = parse_month(first)
            if month is None and raw.shape[1] > 1:
                month = parse_month(raw.iat[r, 1])
        label_year, label_month = (None, None)
        if label_col is not None:
            label_year, label_month = parse_label_date(raw.iat[r, label_col])
        if label_year:
            current_year = label_year
            explicit_year = True
        if label_month:
            month = label_month
        if month is None or current_year is None or not np.isfinite(current_year):
            continue
        month = int(month)
        current_year = int(current_year)
        if not explicit_year and prev_month is not None and month < prev_month:
            current_year += 1
        month_str = f"{current_year:04d}-{month:02d}"
        for c, group in cols.items():
            idx = as_number(raw.iat[r, c]) if c < raw.shape[1] else np.nan
            if not np.isfinite(idx) or idx <= 0:
                continue
            weight = as_number(raw.iat[weights_row, c]) if weights_row is not None else np.nan
            rows.append({
                "month": month_str,
                "regime": regime,
                "group": group,
                "weight_share": weight / divisor if np.isfinite(weight) else np.nan,
                "index": idx,
                "source_file": path.name,
            })
        prev_month = month
    return rows


def parse_table5(path: Path, regime: str | None) -> list[dict]:
    xls = pd.ExcelFile(path, engine=engine_for(path))
    if "Table-5" not in xls.sheet_names or regime is None:
        return []
    raw = pd.read_excel(path, sheet_name="Table-5", engine=engine_for(path), header=None)

    header_row = None
    state_col = None
    for r in range(min(16, len(raw))):
        for c in range(raw.shape[1]):
            value = raw.iat[r, c]
            if isinstance(value, str) and value.strip().lower() == "state":
                header_row, state_col = r, c
                break
        if header_row is not None:
            break
    if header_row is None:
        return []

    # Find the latest date above the header: it labels the current-month columns.
    date_col, date_value = None, None
    for r in range(max(0, header_row - 4), header_row):
        for c in range(raw.shape[1]):
            value = raw.iat[r, c]
            if parse_date_month(value) is not None:
                if date_col is None or c >= date_col:
                    date_col, date_value = c, value
    if date_col is None:
        return []
    ym = parse_date_month(date_value)
    if ym is None or date_col + 1 >= raw.shape[1]:
        return []
    month_str = f"{ym[0]:04d}-{ym[1]:02d}"
    food_col, all_col = date_col, date_col + 1

    # Published annual change can appear after the index columns.
    annual_col = None
    for c in range(all_col + 1, raw.shape[1]):
        value = raw.iat[header_row, c]
        if isinstance(value, str) and ("annual" in value.lower() or value.strip().lower() == "yoy"):
            annual_col = c
            break

    rows = []
    for r in range(header_row + 1, len(raw)):
        state = normalise_name(raw.iat[r, state_col]) if state_col < raw.shape[1] else ""
        if not state or state.lower() in {"state", "nan"}:
            continue
        food = as_number(raw.iat[r, food_col])
        all_items = as_number(raw.iat[r, all_col])
        if not (np.isfinite(food) and np.isfinite(all_items)):
            continue
        annual = as_number(raw.iat[r, annual_col]) if annual_col is not None else np.nan
        rows.append({
            "month": month_str,
            "regime": regime,
            "state": state,
            "index_food": food,
            "index_all": all_items,
            "published_yoy_all": annual,
            "source_file": path.name,
        })
    return rows


def month_key(value: str) -> int:
    year, month = value.split("-")
    return int(year) * 12 + int(month)


def dedupe(rows: list[dict], keys: list[str]) -> pd.DataFrame:
    """Keep the value from the most recently published workbook per key."""
    frame = pd.DataFrame(rows)
    if frame.empty:
        return frame
    frame["_file_end"] = frame["source_file"].map(
        lambda name: 0  # filled below by caller via sort on month coverage
    )
    frame = frame.sort_values(keys + ["month"]).copy()
    # Prefer the record whose workbook name indicates the latest publication.
    frame["_pub"] = frame["source_file"].map(file_publication_rank)
    frame = frame.sort_values(keys + ["_pub"]).drop_duplicates(keys, keep="last")
    return frame.drop(columns=["_pub", "_file_end"], errors="ignore").reset_index(drop=True)


FILE_MONTHS = {}


def file_publication_rank(filename: str) -> int:
    return FILE_MONTHS.get(filename, 0)


def add_rates(frame: pd.DataFrame) -> pd.DataFrame:
    # State panels have many rows per month, so shifts must be within each state.
    keys = ["regime", "state"] if "state" in frame.columns else ["regime"]
    frame = frame.sort_values(keys + ["month"]).reset_index(drop=True)
    group = frame.groupby(keys, sort=False)
    for column, out in [("index_all", "yoy_all"), ("index_food", "yoy_food"),
                        ("index_core", "yoy_core")]:
        if column in frame.columns:
            frame[out] = (frame[column] / group[column].shift(12) - 1) * 100
    for column, out in [("index_all", "mom_all"), ("index_food", "mom_food"),
                        ("index_core", "mom_core")]:
        if column in frame.columns:
            frame[out] = (frame[column] / group[column].shift(1) - 1) * 100
    return frame


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    META.parent.mkdir(parents=True, exist_ok=True)

    paths = sorted(
        [p for p in RAW.rglob("*") if p.suffix.lower() in {".xls", ".xlsx"} and "CPI 20" in str(p.parent)]
    )
    national_rows, division_rows, state_rows, group_rows = [], [], [], []
    file_log = []

    for path in paths:
        try:
            national, divisions, regime = parse_table2(path)
        except Exception as exc:  # noqa: BLE001 - log and continue
            file_log.append((path, "ERROR Table2", str(exc)[:120]))
            continue
        if not national:
            file_log.append((path, "SKIP", "no Table2 data"))
            continue
        FILE_MONTHS[path.name] = month_key(max(row["month"] for row in national))
        national_rows.extend(national)
        for row in divisions:
            row["division"] = canonical_division(row["division"])
        division_rows.extend(divisions)
        try:
            state_rows.extend(parse_table5(path, regime))
        except Exception as exc:  # noqa: BLE001
            file_log.append((path, "ERROR Table-5", str(exc)[:120]))
        try:
            group_rows.extend(parse_table2_groups(path))
        except Exception as exc:  # noqa: BLE001
            file_log.append((path, "ERROR Table2 groups", str(exc)[:120]))

    national = dedupe(national_rows, ["regime", "month"])
    divisions = dedupe(division_rows, ["regime", "month", "division"])
    states = dedupe(state_rows, ["regime", "month", "state"])
    groups = dedupe(group_rows, ["regime", "month", "group"])

    national = add_rates(national)
    states = add_rates(states)

    # Some late-2024 workbooks append new-base values under an old-base title.
    # Drop any month where our computed YoY contradicts NBS's published YoY.
    bad = national["published_yoy_all"].notna() & (
        (national["yoy_all"] - national["published_yoy_all"]).abs() > 1.0
    )
    bad_months = set(zip(national.loc[bad, "regime"], national.loc[bad, "month"]))
    if bad_months:
        national = national[~bad].reset_index(drop=True)
        divisions = divisions[~divisions.apply(
            lambda row: (row["regime"], row["month"]) in bad_months, axis=1
        )].reset_index(drop=True)
        groups = groups[~groups.apply(
            lambda row: (row["regime"], row["month"]) in bad_months, axis=1
        )].reset_index(drop=True)

    # Division YoY and contributions, computed within each regime.
    divisions = divisions.sort_values(["regime", "division", "month"]).reset_index(drop=True)
    divisions["yoy"] = (divisions["index"] /
                        divisions.groupby(["regime", "division"])["index"].shift(12) - 1) * 100
    divisions["contribution_pp"] = divisions["weight_share"] * divisions["yoy"]

    groups = groups.sort_values(["regime", "group", "month"]).reset_index(drop=True)
    group_index = groups.groupby(["regime", "group"])["index"]
    groups["yoy"] = (groups["index"] / group_index.shift(12) - 1) * 100
    groups["mom"] = (groups["index"] / group_index.shift(1) - 1) * 100

    national.to_csv(OUT / "national_monthly.csv", index=False)
    divisions.to_csv(OUT / "divisions_long.csv", index=False)
    states.to_csv(OUT / "state_monthly.csv", index=False)
    groups.to_csv(OUT / "composite_groups_long.csv", index=False)

    # ---- metadata -------------------------------------------------------
    lines = [
        "# CPI data metadata",
        "",
        "Built by `scripts/build_dataset.py` from the NBS workbooks in this folder.",
        "",
        "## Decisions",
        "",
        "- **Core** = NBS *All items less farm produce and energy* (the published Core Index column in Table2, located by header text in both bases).",
        "- **Base regimes** are kept separate. YoY/MoM are computed within a regime only;",
        "  index levels from different bases are never compared.",
        "- **States** are included from Table-5 (current-month food and all-items indices).",
        "- **Food inflation** uses the NBS `Food` index in Table2 (about 50.7% of the old basket and 28.0% of the new basket), not COICOP division 01.",
        "- **Composite groups** from Table2 (including Food, Imported food, Farm produce, Energy, Services and Goods) are stored in `composite_groups_long.csv`.",
        "",
        "## Base regimes",
        "",
    ]
    for regime, group in national.groupby("regime"):
        months = sorted(group["month"].unique())
        lines.append(f"- `{regime}`: {months[0]} to {months[-1]} ({len(months)} months), "
                     f"{len(group)} national records.")
    lines += [
        "",
        "## Coverage gaps",
        "",
    ]
    for regime, group in national.groupby("regime"):
        months = pd.period_range(group["month"].min(), group["month"].max(), freq="M")
        have = set(pd.PeriodIndex(group["month"].unique(), freq="M"))
        missing = [str(p) for p in months if p not in have]
        lines.append(f"- `{regime}`: {', '.join(missing) if missing else 'none'}.")
    state_missing = []
    states_all = pd.period_range(states["month"].min(), states["month"].max(), freq="M") if not states.empty else []
    have_states = set(pd.PeriodIndex(states["month"].unique(), freq="M")) if not states.empty else set()
    state_missing = [str(p) for p in states_all if p not in have_states]
    lines += [
        f"- state panel: {', '.join(state_missing) if state_missing else 'none'}.",
        "",
        "## Weights",
        "",
    ]
    for regime in sorted(divisions["regime"].unique()):
        weights = (divisions[divisions["regime"] == regime]
                   .groupby("division")["weight_share"].first().sort_values(ascending=False))
        lines.append(f"### {regime}")
        lines.append("")
        lines.append("| Division | Weight share |")
        lines.append("|---|---:|")
        for name, weight in weights.items():
            lines.append(f"| {name} | {weight:.4f} |")
        lines.append("")
    lines += [
        "## Notes",
        "",
        "- The old base has 12 divisions; the new base has 13 (adds insurance/financial services).",
        "- Food & non-alcoholic beverages: ~51.8% of the old basket vs ~40.0% in the new basket.",
        "- Division sets and weights are not comparable across bases; contributions are computed separately.",
        "- Published YoY/MoM columns in Table2 are retained as `published_*` for cross-checks.",
        f"- Rows whose computed YoY disagreed with NBS published YoY by >1 pp were dropped "
        f"({len(bad_months)} month/regime pairs).",
        "",
        "## File log",
        "",
        f"- Workbooks read: {len(paths)}.",
    ]
    for path, status, detail in file_log:
        lines.append(f"- `{path.name}`: {status} — {detail}")
    META.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("national rows:", len(national))
    print("division rows:", len(divisions))
    print("state rows:", len(states))
    print("composite group rows:", len(groups))
    print("regimes:", national["regime"].value_counts().to_dict())
    print("national months per regime:",
          national.groupby("regime")["month"].agg(["min", "max", "count"]).to_dict("index"))
    print("state months:",
          states.groupby("regime")["month"].agg(["min", "max", "count"]).to_dict("index"))
    print("dropped month/regime pairs (YoY mismatch):", bad_months)
    print("skipped files:", len(file_log))
    for entry in file_log[:10]:
        print("  ", entry[1], entry[0].name, entry[2])
    print("outputs:", OUT, "and", META)


if __name__ == "__main__":
    main()
