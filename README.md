# Ecommerce margin audit

[Interactive case study](https://galilio1208.github.io/Galilio1208/cases/ecommerce.html) · [2-minute walkthrough](https://galilio1208.github.io/Galilio1208/cases/ecommerce.html#film) · [Implementation and acceptance tests](IMPLEMENTATION.md)

[![Verify analysis](https://github.com/Galilio1208/ecommerce-dashboard/actions/workflows/analysis.yml/badge.svg?branch=main)](https://github.com/Galilio1208/ecommerce-dashboard/actions/workflows/analysis.yml) · [Portfolio](https://galilio1208.github.io/Galilio1208/) · [Business requirements and acceptance tests](BUSINESS_CASE.md) · [Live dashboard](https://galilio1208.github.io/Galilio1208/dashboards/ecommerce.html)

**Saurabh Malik** · [Data and business analysis portfolio](https://github.com/Galilio1208)

[Excel dashboard](Ecommerce_Dashboard.xlsx) · [Dashboard preview](images/dashboard-overview.png) · [Original project report](docs/Ecommerce_Dashboard_Report.pdf) · [Reconciliation results](reports/scope.csv)

**Review Cardio Equipment before changing prices.** It leads recorded sales at $4.66 million. Its sales-weighted margin is 10.63%, yet recorded profit divided by sales is only 5.00%. The underlying fields need reconciliation before either figure can guide a promotion.

![Of the 1.43 percentage point gap, sales weighting explains 0.07 points and field differences explain 1.36. Cardio Equipment has 4,816 exceptions.](reports/margin.svg)

**The priority survives four inclusion rules.** Cardio Equipment remains first by the magnitude of its net gap even when every row of an order must be complete. A global switch to Product Price × Quantity would clear 5,119 flags and introduce 13,256 others. Compare [three candidate bases](reports/basis_comparison.csv), [four category rankings](reports/scope_categories.csv) and the [private ledger reconciliation process](IMPLEMENTATION.md#private-reconciliation-and-uat).

## Why the card differs from the totals

The Excel dashboard averages the margin field across 110,764 rows dated 2016–2017. Weighting those margins by sales brings the result from 10.86% to 10.79%. Multiplying each margin by its sales amount implies **$360,387 more profit** than the workbook records. That difference explains the remaining 1.36 percentage points. It represents a reconciliation issue and establishes no financial loss.

- **Finance** can use $2,495,874 divided by $26,474,659, or **9.43%**, to describe the entire file. Agree which statuses count as recognised sales and confirm whether profit uses `Sales` or `Order Item Total` as its basis. The latter totals $20.72 million.
- **Data owners** should trace source line IDs, price and quantity mappings, discounts and adjustments in [three categories](reports/category.csv). Cardio Equipment accounts for $262,592 of the net difference. On the 103,348 rows within rounding tolerance, both weighted calculations give 10.82%. Excluding the other rows would remove $5.40 million of sales and change the mix.

## What counts as an order?

The quantity card totals **284,209 units**. There are 41,029 distinct order IDs. All 27,998 multirow IDs have varying values for `Profit Per Order`. The audit follows Excel by summing that field across rows. Without a unique line ID or source ledger, its additivity remains unverified.

| Inclusion rule | Rows | Distinct IDs | Sales | Profit / sales |
|---|---:|---:|---:|---:|
| All nine statuses | 110,764 | 41,029 | $26.47m | 9.43% |
| COMPLETE or CLOSED rows | 55,834 | 26,947 | $13.58m | 9.38% |
| COMPLETE rows | 42,382 | 22,102 | $10.35m | 9.35% |
| Every row of the ID is COMPLETE | 21,479 | 10,242 | $5.49m | 9.18% |

[Order checks](reports/order_grain.csv) find 17,507 IDs spanning several statuses and 25,964 spanning several countries. These scenarios illustrate sensitivity to the inclusion rule. Avoid adding distinct IDs across [statuses](reports/status.csv). Confirm whether the fields refer to individual items, shipments or entire orders before reporting completion rates.

## Reproduce the audit

Run from this directory with Python 3.11 or 3.12. The code checks the source checksum, reads the saved workbook without modifying it and exports aggregate results only.

```sh
python -m pip install -r requirements.txt
python audit.py
python dashboard.py
python -m unittest discover -s tests -v
```

- [64 Excel checks](reports/pivot_checks.csv) compare saved values with calculations from the Data tab. The monthly pivot combines both years. Country shares use the displayed top ten as their denominator. The US represents 24.77% of that group and 14.02% of all sales.
- [Row checks](reports/exceptions.csv) allow half the last recorded decimal place in margin, or 0.05 percentage points, plus a floating-point allowance. All 7,416 margin exceptions also differ by more than $0.01 on `Sales` versus `Product Price × Order Quantity`. Another 13,399 rows fail only the price check. These are review flags because the source lacks a pricing specification.

The [dashboard generator](dashboard.py) embeds the checked reports in a [self-contained HTML file](dashboard.html). Download it to explore the results offline.
