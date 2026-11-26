# Nigeria Inflation & Cost-of-Living Pulse

**Comprehensive project documentation — method, findings and answers**

This README documents the project purpose, data pipeline, methodology, visualisations, key findings and answers to every research question.

> **Note:** Follow [this link](https://abdulbasit-ogunrinu.github.io/Nigeria-Inflation-Cost-of-Living-Pulse/dashboard.html) to view the live dashboard.

---

## 1. Project overview

**One-line project:** Explain how headline, food and core inflation in Nigeria have evolved since 2019, where they have diverged, which COICOP expenditure divisions and food-related aggregates are driving pressure, how inflation differs across states, and what this implies for household cost of living — without ever comparing index levels across CPI base years.

**Study period:** January 2019 to October 2026.

**CPI regimes:**

| Regime | Base | Analysis window | Notes |
|---|---|---|---|
| `2009_base` | November 2009 = 100 | 2019-01 to 2024-09 | 12 COICOP divisions; weights sum to 1000 |
| `2024_base` | 2024 = 100 | 2023-01 to 2026-10 | 13 COICOP divisions; weights sum to 100; back-series starts 1995 |

The two regimes are kept separate throughout. YoY and MoM rates are computed **within** a regime only. Index levels from the old and new bases are never spliced or directly compared.

---

## 2. Research questions

### Main research question

> How has inflation in Nigeria evolved from 2019 to 2026, how have headline, food and core inflation diverged over this period, and which expenditure divisions have contributed most to recent inflationary pressures?

### Specific research questions

1. How have headline, food and core inflation rates changed in Nigeria between 2019 and 2026?
2. During which periods did food inflation and core inflation diverge most significantly from headline inflation?
3. How do month-on-month (MoM) and year-on-year (YoY) inflation trends differ, and what do these differences reveal about changing price pressures?
4. Which COICOP expenditure divisions have contributed most to headline inflation, and how has their contribution changed over time?
5. Within the food category, which subcategories have been the major contributors to food inflation?
6. How does inflation vary across Nigerian states, and which states have experienced the highest and lowest inflation rates?
7. How have changes in the CPI base year, basket composition and expenditure weights affected the measurement and interpretation of inflation?
8. What do the observed inflation patterns suggest about the cost-of-living pressures experienced by Nigerian households?

### Project hypotheses

| Hypothesis | Finding |
|---|---|
| H1: Food is the volatile driver of headline swings; core is stickier and lags on the way down. | Supported for most of the period. Food ran above headline by 3.2 pp in the old base and 2.4 pp in the new base. Core was below headline on average in the new base, although it moved above headline in late 2025 and early 2026. |
| H2: Part of the recent YoY path reflects base effects, not fresh monthly pressure. | Strongly supported. In October 2026, 13.6 pp of the 14.1 pp headline YoY rate came from the previous 11 months, while the current month plus interaction added only 0.5 pp. |
| H3: Food, housing/utilities and transport account for the bulk of the latest rate. | Partly supported. Food remains dominant; restaurants and accommodation moved into second place in 2026, ahead of housing and transport. |

---

## 3. Aim and objectives

### Aim

To analyse the evolution of inflation and cost-of-living pressures in Nigeria from 2019 to 2026, examining trends and divergence in headline, food and core inflation; identifying the expenditure divisions driving inflationary pressures; and investigating geographical differences in inflation across Nigerian states.

### Objectives

| # | Objective | Output |
|---|---|---|
| 1 | Acquire and prepare monthly CPI data from the NBS, national and state-level, 2019–2026 | `CPI 2019/` to `CPI 2026/`, `data/clean/`, `data/metadata.md` |
| 2 | Examine MoM and YoY trends for headline, food and core inflation | `outputs/tables/national_summary.csv`, `phase_summary.csv`, `momentum_decomposition.csv` |
| 3 | Assess divergence of food and core relative to headline | `outputs/tables/inflation_gaps.csv`, `gap_extremes.csv` |
| 4 | Identify major inflation drivers using COICOP division contributions | `outputs/tables/division_contributions_*.csv` |
| 5 | Investigate food subcategories responsible for food inflation | `outputs/tables/food_groups_latest.csv`, `food_groups_annual.csv`; true subcategory indices are absent from the supplied workbooks |
| 6 | Compare geographical variation across states | `outputs/tables/state_latest.csv`, `state_annual_summary.csv`, `state_dispersion.csv` |
| 7 | Evaluate CPI methodology changes and rebasing implications | `outputs/tables/methodology_weights.csv`, `rebasing_overlap.csv` |
| 8 | Communicate findings through visualisations, summaries and a concise report | `outputs/*.png`, `outputs/dashboard.html`, `outputs/tables/` |

---

## 4. Data sources and acquisition

### Primary source

The analysis uses the NBS monthly CPI Excel workbooks already stored in the project folders:

- `CPI 2019/`
- `CPI 2020/`
- `CPI 2021/`
- `CPI 2022/`
- `CPI 2023/`
- `CPI 2024/`
- `CPI 2025/`
- `CPI 2026/`

A total of **91 workbooks** were read. The latest month available is **October 2026**.

### Source landscape

| Source | What it provides | Use in this project |
|---|---|---|
| NBS Nigeria official site — Publications / CPI | Monthly CPI bulletins with national, state, urban/rural, COICOP division indices and weights | Primary source; workbooks supplied locally |
| NBS e-Library | Archived CPI publications, older base-series files, methodology and rebasing notes | Useful for methodological verification; live URLs not verified during the build |
| NBS data portal / API | Programmatic CPI pulls | Not required because monthly workbooks were already available |
| CBN Statistical Bulletin / Monthly Economic Report | CPI-derived inflation and commentary | External cross-check only |
| World Bank Open Data / IMF IFS | Annual or monthly national inflation | Cross-check only; too coarse for division or state work |
| Commercial mirrors | Headline series | Not used; licensing and detail limitations |

---

## 5. Definitions and methodological guardrails

### Core definitions

| Term | Definition used |
|---|---|
| Headline | All-items CPI YoY percentage change |
| Food inflation | NBS `Food` index from Table 2, not COICOP division 01. Weight share: about 50.7% in the old base and 28.0% in the new base |
| Food and non-alcoholic beverages division | COICOP division 01 used only for contribution analysis. Weight share: 51.8% in the old base and 40.0% in the new base |
| Core | NBS published Core Index: **all items less farm produce and energy**, located by header text in both bases |
| YoY | `(Index_t / Index_t-12 − 1) × 100`, computed within one base regime |
| MoM | `(Index_t / Index_t-1 − 1) × 100`, computed within one base regime |
| Annualised MoM | `((1 + MoM/100)^12 − 1) × 100` |
| Division contribution | `division weight share × division YoY`, using weights from the same base as the index |

### Rebasing rule

The workbooks contain two measurement regimes: November 2009 = 100 and 2024 = 100. The analysis:

- computes growth rates only within one regime;
- flags every row with a `regime` field;
- keeps regimes as separate lines in charts;
- never compares an old-base index level with a new-base index level;
- does not splice the series;
- compares YoY **rates** in the overlap only as a diagnostic, not index levels.

### MoM/YoY decomposition

The headline YoY rate is decomposed as:

```text
YoY = inherited 11-month carryover + current-month MoM + interaction
```

where:

```text
carryover = ((1 + YoY/100) / (1 + MoM/100) − 1) × 100
interaction = (MoM/100) × carryover
```

This separates inherited price increases from fresh monthly pressure.

---

## 6. What was built

### Pipeline

1. `scripts/build_dataset.py`
   - reads all 91 NBS Excel workbooks;
   - detects base regime from table titles;
   - parses Table 2 for national headline, food and core indices;
   - parses COICOP divisions and base-specific weights;
   - parses Table-5 for state food and all-items indices;
   - extracts additional composite groups such as Food, Imported food, Farm produce, Energy, Services and Goods;
   - deduplicates by keeping the most recently published workbook value;
   - computes YoY and MoM within each regime and group;
   - validates computed YoY against NBS published YoY;
   - writes the cleaned datasets and metadata.

2. `scripts/analyze.py`
   - reads the cleaned datasets;
   - builds summaries, gap series, momentum decomposition, contributions, food aggregates, state comparisons and rebasing diagnostics;
   - writes 16 CSV tables to `outputs/tables/`;
   - writes the executive summary outputs;
   - produces six charts.

### File structure

```text
Nigeria Inflation & Cost-of-Living Pulse/
├── CPI 2019/ ... CPI 2026/          Raw NBS workbooks
├── README.md                        This document
├── requirements.txt                 Python dependencies
├── data/
│   ├── metadata.md                  Cleaning and rebasing decisions
│   └── clean/
│       ├── national_monthly.csv
│       ├── divisions_long.csv
│       ├── state_monthly.csv
│       └── composite_groups_long.csv
├── outputs/
│   ├── dashboard.html               Responsive static dashboard
│   ├── dashboard.png                PNG version of the dashboard
│   ├── small_multiples.png
│   ├── momentum.png
│   ├── rebasing_comparison.png
│   ├── contribution_heatmap.png
│   ├── food_groups.png
│   ├── state_dispersion.png
│   └── tables/                      16 analysis tables
└── scripts/
    ├── build_dataset.py
    ├── analyze.py
    └── build_dashboard.py
```

### Cleaning and validation decisions

- Rows whose computed YoY disagreed with NBS published YoY by more than 1 pp were dropped: three old-base month/regime pairs in late 2024.
- Published YoY validation: 103 matched months, mean absolute difference effectively 0.00 pp (`outputs/tables/published_yoy_validation.csv`).
- State panel coverage gaps: January 2023 and November 2024 to January 2025.
- The old base has 12 divisions; the new base has 13 and adds insurance and financial services.
- Division sets and weights are not comparable across bases; contributions are computed separately.

---

## 7. Deliverables

| Deliverable | Description | Location |
|---|---|---|
| Cleaned datasets | National, COICOP division, state and composite-group panels | `data/clean/` |
| Inflation analysis | Headline, food and core YoY/MoM, gaps, phase summaries, momentum decomposition | `outputs/tables/` |
| Trend visualisations | Small multiples, momentum, rebasing, contributions, food aggregates, state dispersion | `outputs/*.png` |
| Contribution analysis | Latest, year-ago and annual COICOP division contributions | `outputs/tables/division_contributions_*.csv` |
| State comparison | Latest state ranking, annual summaries, dispersion time series | `outputs/tables/state_*.csv` |
| Methodology audit | Weights, rebasing overlap, validation | `outputs/tables/methodology_weights.csv`, `rebasing_overlap.csv` |
| Executive summary | Key findings and implications | This README |
| Static dashboard | Responsive one-page KPI dashboard in HTML and PNG | `outputs/dashboard.html`, `outputs/dashboard.png` |

---

## 8. Findings and visualisations

### 8.1 Headline, food and core inflation by regime

![Small multiples of headline, food and core inflation, gaps, contributions and states](outputs/small_multiples.png)

Under the 2009 base from January 2019 to September 2024:

- headline averaged **19.0%** YoY;
- food averaged **22.3%** YoY;
- NBS core averaged **15.8%** YoY;
- by September 2024 the rates were **32.7%**, **37.8%** and **27.4%** respectively.

Under the 2024 base from January 2023 to October 2026:

- headline averaged **24.5%** YoY;
- food averaged **26.9%** YoY;
- core averaged **21.9%** YoY;
- by October 2026 the rates had fallen to **14.1%**, **19.1%** and **10.8%** respectively.

Phase averages in the old base show the escalation clearly:

| Phase | Headline | Food | Core | MoM headline |
|---|---:|---:|---:|---:|
| Pre-COVID | 11.5% | 13.9% | 9.8% | 0.93% |
| COVID and reopening | 15.4% | 18.6% | 12.5% | 1.26% |
| Global/fuel shock | 19.9% | 22.1% | 17.1% | 1.72% |
| Devaluation and subsidy removal | 30.4% | 35.7% | 24.7% | 2.45% |
| Rebased series, 2024 base | 21.4% | 22.1% | 20.8% | 1.35% |

### 8.2 Food–headline and core–headline divergence

The food–headline gap averaged **3.2 pp** in the 2009-base window and **2.4 pp** in the 2024-base window. It peaked at **6.8 pp in April 2024**, during the devaluation and subsidy-removal phase.

The picture reverses in parts of 2025 and 2026: food inflation fell below headline, reaching about **−6.2 pp in January 2026**. Core, which had averaged **2.6 pp below headline** in the new base, moved above headline in late 2025 and early 2026.

The largest downside core gap was **−7.3 pp in March 2024**. By December 2025 core was about **3.5 pp above headline**, showing that food and core can diverge in opposite directions depending on the phase of the cycle.

### 8.3 MoM momentum versus YoY base effects

![YoY versus annualised MoM and decomposition of headline inflation](outputs/momentum.png)

At October 2026:

- headline YoY was **14.06%**;
- MoM was **0.43%**, or **5.3% annualised**;
- **13.57 pp** of the YoY rate was inherited from the previous 11 months;
- current-month MoM plus interaction contributed only **0.49 pp**.

This means the fall in headline YoY by late 2026 mostly reflects earlier price rises dropping out of the 12-month window, not a complete disappearance of monthly price pressure.

### 8.4 COICOP division contributions

Top contributors to headline YoY in October 2026:

| Division | Weight | YoY | Contribution |
|---|---:|---:|---:|
| Food and non-alcoholic beverages | 40.0% | 18.6% | 7.46 pp |
| Restaurants and accommodation services | 12.9% | 18.7% | 2.42 pp |
| Housing, water, electricity, gas and other fuels | 8.4% | 15.0% | 1.26 pp |
| Transport | 10.7% | 11.5% | 1.22 pp |
| Health | 6.1% | 9.6% | 0.58 pp |

Food and non-alcoholic beverages alone contributed **53.0%** of the 14.06 pp headline rate. All 13 divisions sum to **14.08 pp**, very close to headline because contributions were computed with base-specific NBS weights.

Compared with October 2025, food remained the largest contributor, but restaurants and accommodation overtook transport and health; housing moved back into the top three.

![Annual COICOP division contribution heatmap](outputs/contribution_heatmap.png)

### 8.5 Food-related aggregates

![Food-related aggregate inflation in the 2024 base](outputs/food_groups.png)

At October 2026, the available food-related aggregate YoY rates were:

| Aggregate | Weight | YoY | Contribution to all-items |
|---|---:|---:|---:|
| Food and non-alcoholic beverages | 40.0% | 18.6% | 7.46 pp |
| Food | 28.0% | 19.1% | 5.35 pp |
| Farm produce | 26.6% | 18.4% | 4.89 pp |
| Imported food | 17.3% | 8.4% | 1.45 pp |

These aggregates overlap and must **not** be summed. They are useful indicators, but they are not COICOP food subcategories.

### 8.6 State-level inflation

![State dispersion versus national headline inflation](outputs/state_dispersion.png)

At October 2026, state all-items inflation ranged from:

- **6.1% in Taraba** to **28.7% in Imo**, a spread of **22.5 pp** around a national rate of **14.1%**.

Five lowest states:

| State | YoY |
|---|---:|
| Taraba | 6.1% |
| Sokoto | 6.7% |
| Ekiti | 7.6% |
| Ogun | 8.5% |
| Oyo | 8.8% |

Five highest states:

| State | YoY |
|---|---:|
| Imo | 28.7% |
| Enugu | 22.8% |
| Kaduna | 21.5% |
| Niger | 21.5% |
| Abia | 21.1% |

The national figure therefore hides substantial geographic dispersion.

### 8.7 Rebasing and basket changes

![Headline inflation under both bases during the overlap](outputs/rebasing_comparison.png)

Key measurement changes:

| Item | 2009 base | 2024 base | Change |
|---|---:|---:|---:|
| NBS Food index weight | 50.7% | 28.0% | −22.7 pp |
| COICOP food and non-alcoholic beverages | 51.8% | 40.0% | −11.8 pp |
| Housing, water, electricity, gas and other fuels | 16.7% | 8.4% | −8.3 pp |
| Transport | 6.5% | 10.7% | +4.2 pp |
| Restaurants and accommodation | 1.2% | 12.9% | +11.8 pp |
| Insurance and financial services | — | 0.47% | New division |

Across the **21 overlap months**, January 2023 to September 2024, headline YoY under the two bases differs by **0.00 pp on average**, with correlation **1.00**. The NBS back-series preserves historical YoY rates; the break is in index levels, basket composition and weights, not in the overlapping YoY rates. Index levels are never spliced.

### 8.8 Cost-of-living reading

Within the old base, the all-items price level rose **190.7%** from January 2019 to September 2024. Within the new base, it rose **120.2%** from January 2023 to October 2026, while the NBS Food index rose **140.4%** over the same new-base period.

Because food still carries a large weight and has risen faster than core for most of the period, households face a heavier effective burden than the core inflation rate alone suggests. The latest deceleration in headline YoY also overstates the improvement in current monthly affordability: inherited base effects account for the overwhelming share of the October 2026 YoY rate.

---

## 9. Answers to the specific research questions

### Q1. How have headline, food and core inflation changed between 2019 and 2026?

Headline inflation rose from about **11.4% in January 2019** to a peak of **34.2% in June 2024** in the old base, then eased to **32.7% by September 2024**. In the new base it peaked at **34.8% in December 2024** and fell to **14.1% by October 2026**.

Food inflation followed the same broad path but at a higher level: **13.5% in January 2019**, a peak of about **40.9% in June 2024**, and **19.1% in October 2026**. Core inflation rose from **10.6% in January 2019** to **27.4% in September 2024** in the old base and fell to **10.8% in October 2026** in the new base.

The broad phases are pre-COVID low double digits, COVID-era acceleration, 2022 global/food/fuel pressure, the 2023–2024 devaluation and subsidy-removal surge, and post-2025 disinflation under the rebased series.

### Q2. When did food and core diverge most from headline?

Food diverged most strongly above headline during the 2023–2024 devaluation and subsidy-removal phase. The peak food–headline gap was **6.8 pp in April 2024**.

Core's largest negative divergence from headline was **−7.3 pp in March 2024**. In the rebased period, the direction changed: food fell below headline by as much as **6.2 pp in January 2026**, while core moved above headline by about **3.5 pp in December 2025**.

### Q3. How do MoM and YoY trends differ, and what do they reveal?

YoY inflation is a 12-month comparison and can remain high because of past price increases. MoM inflation measures current price pressure.

At October 2026, headline YoY was **14.1%** but MoM was only **0.43%**. The decomposition shows that **13.6 pp** of the YoY rate was inherited from the previous 11 months, with only **0.5 pp** from the current month plus interaction. The decline in YoY therefore reflects base effects as much as, or more than, a sharp fall in current monthly price pressure.

### Q4. Which COICOP divisions contributed most to headline inflation, and how did the ranking change?

In October 2026, the largest contributors were food and non-alcoholic beverages (**7.46 pp**), restaurants and accommodation (**2.42 pp**), housing/utilities (**1.26 pp**), transport (**1.22 pp**) and health (**0.58 pp**).

A year earlier, transport and health were larger contributors than they are now, while restaurants and accommodation and food remained at the top. Food's contribution rose from **6.17 pp in October 2025** to **7.46 pp in October 2026**.

### Q5. Which food subcategories were the major contributors to food inflation?

This question cannot be fully answered from the supplied NBS workbooks. They contain the NBS Food index and composite aggregates such as imported food and farm produce, but not cereal, meat, fish, vegetable or other detailed food subgroup indices.

The available evidence at October 2026 is:

- Food: **19.1% YoY**
- Farm produce: **18.4% YoY**
- Imported food: **8.4% YoY**
- Food and non-alcoholic beverages division: **18.6% YoY**

These suggest broad domestically produced food pressure was stronger than imported food pressure, but a true COICOP food-subcategory ranking requires an additional NBS price-subgroup dataset.

### Q6. How does inflation vary across states?

State inflation varies widely. In October 2026, the range was **6.1% to 28.7%**, a **22.5 pp** spread around the national headline rate of **14.1%**. Taraba, Sokoto, Ekiti, Ogun and Oyo had the lowest rates; Imo, Enugu, Kaduna, Niger and Abia had the highest.

This shows that the national average masks substantial regional differences, likely reflecting local supply conditions, food production, transport costs and market structure.

### Q7. How have base-year, basket and weight changes affected measurement and interpretation?

The rebasing from November 2009 = 100 to 2024 = 100 changed the basket composition and weights. The number of COICOP divisions rose from 12 to 13; food's weight fell from **50.7%** to **28.0%** for the NBS Food index and from **51.8%** to **40.0%** for the food and non-alcoholic beverages division; housing weight fell sharply; transport and restaurants/accommodation gained weight.

In the 21 months where both series are available, YoY rates are effectively identical, meaning the NBS back-series preserves historical rates. The practical implication is that rebasing changes the interpretation of contributions and household exposure going forward, but not the overlapping YoY history. Index levels remain non-comparable across bases and are never spliced.

### Q8. What do the patterns suggest about household cost-of-living pressures?

Households experienced a long period in which food prices rose faster than headline and much faster than core. Cumulative price levels rose **190.7%** within the old base from January 2019 to September 2024 and **120.2%** within the new base from January 2023 to October 2026; the new-base Food index rose **140.4%**.

The latest slowdown in headline inflation is real but partly inherited from base effects. With food still contributing about half of headline inflation and state inflation ranging from single digits to nearly 29%, the average household experience is both food-heavy and highly location-dependent.

---

## 10. Complete answer to the main question

Inflation in Nigeria between 2019 and 2026 moved from low double-digit rates before COVID to a broad acceleration through the pandemic, the 2022 global/fuel shock and especially the 2023–2024 devaluation and subsidy-removal period. Headline inflation peaked above 34%, food peaked above 40%, and core peaked in the high 20s. Food inflation consistently outran headline for much of the period, with the largest gap in April 2024, while core generally lagged but became relatively sticky in the later rebased period.

By October 2026, headline inflation had fallen to 14.1%, but most of that rate was inherited from earlier monthly increases. The latest inflationary pressure is concentrated in food and non-alcoholic beverages, which contributed 7.46 pp, followed by restaurants and accommodation, housing/utilities and transport. State-level inflation ranged from 6.1% to 28.7%, showing that the national rate hides large geographic differences.

Rebasing changed the basket and weights but preserved overlapping YoY rates, so the analysis keeps the two regimes separate and never compares index levels across bases. Overall, the cost-of-living burden remains severe: food has risen faster than core for most of the period, food dominates the latest headline rate, and the apparent disinflation is driven more by base effects than by a collapse in current monthly price pressure.

---

## 11. Executive summary

The main findings are:

1. Old-base averages: headline 19.0%, food 22.3%, core 15.8%; new-base averages: 24.5%, 26.9%, 21.9%.
2. Food–headline gap averaged 3.2 pp in the old base and 2.4 pp in the new base, peaking at 6.8 pp in April 2024.
3. In October 2026, 13.6 of 14.1 pp of headline YoY was inherited from the previous 11 months.
4. Food and non-alcoholic beverages contributed 7.5 pp, or 53% of the October 2026 headline rate.
5. Food subcategories are not available in the supplied workbooks; only composite food aggregates can be reported.
6. State inflation ranged from 6.1% in Taraba to 28.7% in Imo.
7. Rebasing changed weights, not overlapping YoY rates; index levels are never spliced.
8. Household cost-of-living pressure remains heavy because food rises faster than core and dominates the basket contribution.

---

## 12. Static dashboard

A responsive one-page dashboard was built from the final cleaned outputs using a modern card layout and Montserrat typography.

- Live dashboard: [dashboard.html](https://abdulbasit-ogunrinu.github.io/Nigeria-Inflation-Cost-of-Living-Pulse/dashboard.html)
- Static HTML: [`outputs/dashboard.html`](outputs/dashboard.html)
- PNG image: [`outputs/dashboard.png`](outputs/dashboard.png)

The dashboard shows headline YoY and MoM, food and core YoY, the state inflation spread, the latest division contribution table, momentum decomposition notes, phase averages, rebasing notes, food aggregate readings and all six embedded charts. The layout adapts to desktop, tablet and mobile widths without horizontal overflow. It is generated by `scripts/build_dashboard.py`.

---

## 13. Limitations and caveats

- The supplied NBS workbooks do not include detailed food subcategory indices, so only composite food aggregates can be reported.
- Index levels from the 2009 and 2024 bases are never compared directly.
- Division contributions depend on base-specific NBS weights and may differ slightly from headline because of rounding and coverage.
- Food inflation uses the NBS Food index, not COICOP division 01; the division is used only for contribution analysis.
- Core means NBS *all items less farm produce and energy*, not a custom non-food aggregate.
- The state panel has gaps in November 2024 to January 2025, and one earlier gap in January 2023.
- Three old-base month/regime pairs in late 2024 were dropped because computed YoY disagreed with NBS published YoY by more than 1 pp.
- Live NBS download URLs were not verified during the build; the workbooks were supplied locally.
- External drivers such as exchange-rate changes and fuel subsidy removal are used as context, not as variables in the CPI dataset.

---

## 14. Reproducing the analysis

### Dependencies

```bash
pip install -r requirements.txt
```

### Commands

```bash
python scripts/build_dataset.py
python scripts/analyze.py
python scripts/build_dashboard.py
```

`build_dataset.py` re-reads all 91 Excel workbooks and may take several minutes. `analyze.py` is fast and regenerates all tables, charts and summary outputs from the cleaned CSV files. `build_dashboard.py` renders the HTML dashboard and its PNG screenshot using Chrome/Edge via Playwright.

### Success criterion

A reader can reproduce every number in this README from `data/clean/`, and can see exactly which base regime each number belongs to.
