# CPI data metadata

Built by `scripts/build_dataset.py` from the NBS workbooks in this folder.

## Decisions

- **Core** = NBS *All items less farm produce and energy* (the published Core Index column in Table2, located by header text in both bases).
- **Base regimes** are kept separate. YoY/MoM are computed within a regime only;
  index levels from different bases are never compared.
- **States** are included from Table-5 (current-month food and all-items indices).
- **Food inflation** uses the NBS `Food` index in Table2 (about 50.7% of the old basket and 28.0% of the new basket), not COICOP division 01.
- **Composite groups** from Table2 (including Food, Imported food, Farm produce, Energy, Services and Goods) are stored in `composite_groups_long.csv`.

## Base regimes

- `2009_base`: 1995-01 to 2024-09 (357 months), 357 national records.
- `2024_base`: 1995-01 to 2026-10 (382 months), 382 national records.

## Coverage gaps

- `2009_base`: none.
- `2024_base`: none.
- state panel: 2023-01, 2024-11, 2024-12, 2025-01.

## Weights

### 2009_base

| Division | Weight share |
|---|---:|
| Food and non-alcoholic beverages | 0.5180 |
| Housing, water, electricity, gas and other fuels | 0.1673 |
| Clothing and footwear | 0.0765 |
| Transport | 0.0651 |
| Furnishings, household equipment and routine maintenance | 0.0503 |
| Education | 0.0394 |
| Health | 0.0300 |
| Miscellaneous goods and services | 0.0166 |
| Restaurant & Hotels | 0.0121 |
| Alcoholic beverages, tobacco and kola | 0.0109 |
| Recreation and culture | 0.0069 |
| Communication | 0.0068 |

### 2024_base

| Division | Weight share |
|---|---:|
| Food and non-alcoholic beverages | 0.4002 |
| Restaurants and accommodation services | 0.1292 |
| Transport | 0.1066 |
| Housing, water, electricity, gas and other fuels | 0.0842 |
| Education | 0.0620 |
| Health | 0.0606 |
| Clothing and footwear | 0.0504 |
| Personal care, social protection and miscellaneous goods and services | 0.0329 |
| Information and communication | 0.0329 |
| Furnishings, household equipment and routine maintenance | 0.0296 |
| Insurance and financial services | 0.0047 |
| Alcoholic beverages, tobacco and narcotics | 0.0037 |
| Recreation and culture | 0.0031 |

## Notes

- The old base has 12 divisions; the new base has 13 (adds insurance/financial services).
- Food & non-alcoholic beverages: ~51.8% of the old basket vs ~40.0% in the new basket.
- Division sets and weights are not comparable across bases; contributions are computed separately.
- Published YoY/MoM columns in Table2 are retained as `published_*` for cross-checks.
- Rows whose computed YoY disagreed with NBS published YoY by >1 pp were dropped (3 month/regime pairs).

## File log

- Workbooks read: 91.
