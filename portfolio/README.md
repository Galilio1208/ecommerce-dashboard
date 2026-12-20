# Saurabh Malik

**Data & Business Analyst** · SQL, Python, Power BI, Tableau and Excel

I use operational data to answer questions about capacity, cost and performance. In the two studies below, I compare an alternative with a baseline, test where the recommendation changes and outline what the business would need to measure in a pilot.

## Healthcare · Where should 400 extra MRI appointments go?

[**Read the Scotland capacity review**](hospital-capacity-review/) · [Power BI and DAX](hospital-capacity-review/powerbi/) · [Excel cost model](hospital-capacity-review/MRI.xlsx) · [SQL checks](hospital-capacity-review/sql/monthly.sql)

Allocating by long waits could match **116 more appointments** to waits of at least 92 days than allocating by recent activity. With a tighter provider limit, the advantage disappears. The first decision is whether local teams can staff the proposed sessions.

[![Scottish MRI planner with allocation controls and provider comparisons](hospital-capacity-review/dashboard.png)](hospital-capacity-review/)

## Energy · What is one more peak worth?

[**Read the California grid study**](grid-peak-planning/) · [Tableau workbook](grid-peak-planning/tableau/Dispatch.twbx) · [Excel contract model](grid-peak-planning/Dispatch.xlsx) · [Decision memo](grid-peak-planning/DECISION.md)

Across four summers a paced dispatch rule caught **one additional peak at the cost of 12 extra calls**. The fixed rule earned more on average, but its worst summer lost $9,075 per MW. The contract price and the operator's loss tolerance both matter.

[![Dispatch comparison with interactive delivery and cost controls](grid-peak-planning/dashboard.png)](grid-peak-planning/)

Both studies use public data. The capacity, cost and contract scenarios are illustrative. Download either project's `dashboard.html` and open it locally to change the assumptions and export results.

## More work

| Business question | Project | Methods |
| --- | --- | --- |
| Which margin belongs in a sales review? | [Ecommerce performance](../) | Excel pivot tables and margin reconciliation |
| Where does acquisition performance diverge? | [Facebook and Instagram](https://github.com/Galilio1208/Meta-Ad-Analysis) | Power BI and funnel metrics |
| Can the claims fields support pricing decisions? | [Motor insurance](https://github.com/Galilio1208/Insurance-Risk-Claim-Analysis) | Power BI and data quality checks |
| Does a larger sales total mean stronger performance per item? | [Grocery retail](https://github.com/Galilio1208/Blinkit-Sales-Analysis-using-Python) | Python, pandas and visual analysis |
| How should constituency and party totals reconcile? | [India's 2024 elections](https://github.com/Galilio1208/Indian-Election-Result-2024-) | SQL joins and window functions |
| Which flight phases warrant investigation? | [Aviation safety](https://github.com/Galilio1208/aviation-accident-dashboard) | Excel, slicers and incident counts |

## Reproduce both studies

From the repository root, use Python 3.12 in a fresh environment. The release includes the public extracts, so only the package installation needs network access.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r portfolio/grid-peak-planning/requirements.txt
python portfolio/verify.py
```

The verification run rebuilds the reports, offline dashboards and Tableau package, checks the Power BI data and references, and runs the test suites including comparisons against the saved Excel values. Native desktop checks are documented in each BI folder.
