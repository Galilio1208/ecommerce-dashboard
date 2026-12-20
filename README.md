# Ecommerce sales and profitability

**Saurabh Malik** · [Data and business analysis portfolio](https://github.com/Galilio1208) · [MRI capacity planning](https://github.com/Galilio1208/Healthcare-Capacity-Planning-Analytics) · [Electricity peak response](https://github.com/Galilio1208/Energy-Demand-Optimization-Analytics)

[Excel workbook](Ecommerce_Dashboard.xlsx) · [Project report](docs/Ecommerce_Dashboard_Report.pdf) · [KPI cards](images/kpi-cards.png)

## Which margin should finance use?

The dashboard shows **$26,474,659 in sales** and **$2,495,874 in profit**. That gives a **9.43%** margin on total sales. The 10.86% card answers a different question. Its pivot table averages the margin recorded on each row, giving a small sale the same weight as a large one.

Use the ratio of total profit to total sales for a portfolio review. Keep the average row margin for comparisons within a similar order mix. The 1.43 percentage point gap is a reason to check the contribution of high-value orders.

![Ecommerce sales, profit, monthly trend, markets and product categories](images/dashboard-overview.png)

## How to investigate the gap

1. Open the Excel dashboard and confirm the order-status filter. Agree with finance which cancellations, pending orders and other statuses belong in recognised sales.
2. Hold dates and order status constant. Compare [customer segments](images/segment.png), then split each by [market](images/market.png) and [country](images/country.png). Use the same profit and sales filters for each comparison.
3. Check the [monthly sales trend](images/trend.png) and product mix. Before recommending a promotion, calculate profit per unit and verify how discounts and shipping costs enter the profit field.

The dashboard uses Excel pivot tables, charts, a timeline and slicers. The order quantity card sums units. Use a distinct order identifier if the question is about order count.

## Other case studies

| Study | Decision | Tools |
| --- | --- | --- |
| [Scottish MRI capacity](https://github.com/Galilio1208/Healthcare-Capacity-Planning-Analytics) | Where could extra sessions reach the most long waits? | Python, SQL, Power BI, Excel |
| [California electricity demand](https://github.com/Galilio1208/Energy-Demand-Optimization-Analytics) | When does avoiding a large loss justify more event calls? | Python, SQL, Tableau, Excel |
