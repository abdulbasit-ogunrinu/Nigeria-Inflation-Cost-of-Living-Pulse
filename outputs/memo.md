# Nigeria Inflation & Cost-of-Living Pulse — research memo

**Question.** How have headline, food and core inflation evolved since 2019, where have they diverged, and what is driving household cost-of-living pressure?

## Findings

1. **Two regimes, one story of sustained inflation.** Under the 2009 base (2019-01 to 2024-09), headline averaged 19.0% YoY, food 22.3% and NBS core 15.8%. Under the 2024 base (2023-01 to 2026-10), the averages were 24.5%, 26.9% and 21.9%.
2. **Food has persistently outrun headline; core has lagged.** The food–headline gap averaged 3.2 pp in the old base and 2.4 pp in the new base, peaking at 6.8 pp in 2024-04. Core ran 2.6 pp below headline on average in the new base, with the largest downside gap of 7.3 pp in 2024-03.
3. **Recent disinflation is mostly base effects, not collapse in monthly pressure.** At 2026-10, headline was 14.1% YoY while MoM was 0.43% (annualised 5.3%). Of the YoY rate, 13.6 pp came from the previous 11 months and 0.5 pp from the current month plus interaction.
4. **COICOP drivers are concentrated in food and services.** In 2026-10 the largest positive contributors were Food and non-alcoholic beverages (7.5 pp); Restaurants and accommodation services (2.4 pp); Housing, water, electricity, gas and other fuels (1.3 pp). Food and non-alcoholic beverages alone contributed 53.0% of the 14.06 pp headline rate. The 13 division contributions sum to 14.08 pp.
5. **Food subcategories are not publishable from the supplied workbooks.** The NBS files contain composite aggregates, not cereal/meat/fish-level indices. Available food-related YoY rates at 2026-10 were: Food 19.1%; Farm produce 18.4%; Imported food 8.4%. These aggregates overlap and must not be summed.
6. **State experiences differ sharply.** At 2026-10, all-items inflation ranged from 6.1% in Taraba to 28.7% in Imo, a 22.5 pp spread around a national rate of 14.1%.
7. **Rebasing changes the basket, not the overlapping YoY rates.** The NBS Food index weight falls from 50.7% to 28.0%, while the COICOP food-and-drinks division falls from 51.8% to 40.0%; the new basket adds insurance and financial services. Across the 21 months observed under both bases, headline YoY differs by 0.00 pp on average (correlation 1.00): the back-series preserves the historical rates. Index levels are never spliced.
8. **Cost-of-living reading.** Within the old base the all-items price level rose 190.7% from Jan 2019 to Sep 2024; within the new base it rose 120.2% from Jan 2023 to 2026-10, with the NBS Food index up 140.4%. Because food carries a large weight and rises faster than core, households face a heavier burden than the core rate suggests.

## Method and caveats

- Core means NBS *all items less farm produce and energy*, not a custom non-food aggregate. Food inflation means the NBS `Food` index, not COICOP division 01; the division is used only for contribution analysis.
- YoY and MoM are computed within one base regime only; no 2009-base level is compared with a 2024-base level.
- Computed YoY matches the published Table2 rate to 0.00 pp on average across 103 matched months.
- Division contributions use base-specific NBS weights times division YoY; food-related aggregate weights overlap and are not additive.
- The supplied workbooks do not include food subcategory indices, so objective 5 requires an additional NBS price-subgroup source.
- The state panel has gaps in Nov 2024–Jan 2025; state comparisons use available months only.
- Source: NBS monthly CPI workbooks, Jan 2019–Oct 2026. Full tables are in `outputs/tables/`; cleaning decisions are in `data/metadata.md`.
