"""Recalculate the saved Excel pivots and isolate the two sources of the margin gap."""
from hashlib import sha256
from math import isclose
from pathlib import Path
from warnings import catch_warnings, filterwarnings

import pandas as pd
from openpyxl import load_workbook

from controls import pricing_reports

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "Ecommerce_Dashboard.xlsx"
REPORTS = ROOT / "reports"
SOURCE_SHA = "03ca4da655fba5783575ab348bbbc1643b465cc45065df4941653f66f834c809"
COLUMNS = {
    "Category Name": "category", "Customer Segment": "segment", "Market": "market",
    "Order Customer Id": "customer", "Order Date": "date", "Order Id": "order_id",
    "Order Item Total": "item_total", "Order Quantity": "units", "Product Price": "price",
    "Profit Margin": "margin", "Profit Per Order": "profit", "Sales": "sales",
    "Order Country": "country", "Order Status": "status", "Shipping Mode": "shipping",
}


def load():
    """Read values only. Saving through openpyxl would discard slicers."""
    if sha256(SOURCE.read_bytes()).hexdigest() != SOURCE_SHA:
        raise ValueError("Different source workbook. Review the schema and saved pivot filters.")
    with catch_warnings():
        filterwarnings("ignore", message=".*extension is not supported and will be removed")
        book = load_workbook(SOURCE, data_only=True, read_only=True)
        try:
            rows = book["Data"].values
            header = next(rows)
            cols = [header.index(name) for name in COLUMNS]
            frame = pd.DataFrame.from_records(
                (tuple(row[i] for i in cols) for row in rows), columns=list(COLUMNS.values())
            )
            pivots = {s.title: list(s.iter_rows(min_row=4, values_only=True))
                      for s in book if s.title not in {"Data", "Dashboard"}}
        finally:
            book.close()
    return frame, pivots


def check_pivots(df, pivots):
    """Rebuild both the selected groups and the reported amount for each group."""
    checks = []

    def compare(sheet, label, saved, computed, tolerance=.01):
        if not isclose(saved, computed, rel_tol=0, abs_tol=tolerance):
            raise ValueError(f"{sheet} / {label} differs from saved Excel value")
        checks.append((sheet, label, saved, computed, tolerance))

    for row in (0, 2):
        for i, (label, value, tolerance) in enumerate([
            ("Sales", df.sales.sum(), .01), ("Profit", df.profit.sum(), .01),
            ("Units", df.units.sum(), 0), ("Average margin", df.margin.mean(), 1e-10),
        ]):
            compare("KPI", f"{label} row {row+4}", pivots["KPI"][row][i], value, tolerance)

    months = dict(enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1))
    categories = df.groupby("category").sales.sum()
    countries = df.groupby("country").sales.sum().nlargest(10)
    for sheet, values, offset in [
        ("Trend Line", df.groupby(df.date.dt.month.map(months)).sales.sum(), 0),
        ("Market Distribution", df.groupby("market").sales.sum(), 0),
        ("Customer Segment", df.groupby("segment").sales.sum(), 0),
        ("Top 5", categories.nlargest(5), 0),
        ("Top 5", categories.nsmallest(5), 8),
        ("Country", countries, 0),
    ]:
        table = pivots[sheet]
        if sorted(row[offset] for row in table[:-1]) != sorted(values.index):
            raise ValueError(f"Unexpected groups in {sheet}")
        for row in table[:-1]:
            name = row[offset]
            compare(sheet, name, row[offset+1], values[name])
            if sheet == "Country":
                compare(sheet, name + " share", row[2], values[name] / values.sum(), 1e-10)
        compare(sheet, f"Subtotal column {offset+2}", table[-1][offset+1], values.sum())
    return pd.DataFrame(checks, columns=["sheet", "metric", "saved", "recalculated", "abs_tolerance"])


def annotate(df):
    if df.isna().any().any() or (df[["sales", "units", "price"]] <= 0).any().any():
        raise ValueError("Incomplete source or invalid sales, units or price")
    if (df.margin - df.margin.round(3)).abs().max() > 1e-10:
        raise ValueError("Revisit the margin precision tolerance")
    # Half a unit in the last decimal place, with a small binary arithmetic allowance.
    return df.assign(
        implied=df.sales * df.margin,
        gap=df.sales * df.margin - df.profit,
        margin_flag=(df.margin - df.profit / df.sales).abs() > .0005 + 1e-10,
        price_flag=(df.sales - df.units * df.price).abs() > .01,
    )


def summarise(d):
    sales = d.sales.sum()
    return dict(rows=len(d), order_ids=d.order_id.nunique(), units=d.units.sum(),
                sales=sales, item_total=d.item_total.sum(), profit=d.profit.sum(),
                mean_margin_pct=100*d.margin.mean(), weighted_margin_pct=100*d.implied.sum()/sales,
                profit_sales_pct=100*d.profit.sum()/sales, implied_less_recorded=d.gap.sum(),
                margin_flags=d.margin_flag.sum(), price_flags=d.price_flag.sum(),
                flagged_sales=d.sales[d.margin_flag].sum())


def reports(d):
    orders = d.groupby("order_id")
    consistent = orders.status.transform("nunique").eq(1)
    complete = d.status.eq("COMPLETE")
    scopes = {
        "All rows": d,
        "Excluding CANCELED and SUSPECTED_FRAUD rows": d[~d.status.isin(["CANCELED", "SUSPECTED_FRAUD"])],
        "COMPLETE or CLOSED rows": d[d.status.isin(["COMPLETE", "CLOSED"])],
        "COMPLETE rows": d[complete],
        "All rows of ID are COMPLETE": d[consistent & complete],
        "Mixed status IDs": d[~consistent],
        "Rows within margin tolerance": d[~d.margin_flag],
        "Rows within both tolerances": d[~(d.margin_flag | d.price_flag)],
    }
    result = {"scope": pd.DataFrame([dict(scope=k, **summarise(v)) for k, v in scopes.items()])}
    for field in ("status", "category"):
        result[field] = pd.DataFrame(
            [{field: k, **summarise(v)} for k, v in d.groupby(field)]
        ).sort_values(["margin_flags", "sales"], ascending=False)
    fields = ["status", "customer", "date", "country", "shipping", "profit"]
    multiple = orders[fields].nunique().gt(1)
    result["order_grain"] = pd.DataFrame({
        "measure": ["distinct_IDs", "multirow_IDs"] + ["multiple_" + f for f in fields],
        "order_ids": [orders.ngroups, orders.size().gt(1).sum()] + multiple.sum().tolist(),
    })
    result["exceptions"] = d.groupby(["margin_flag", "price_flag"]).agg(
        rows=("sales", "size"), sales=("sales", "sum"), profit=("profit", "sum"),
        implied_less_recorded=("gap", "sum")
    ).reset_index()
    result.update(pricing_reports(d, scopes))
    return result


def run():
    from visual import render
    source, pivots = load()
    d = annotate(source)
    checks = check_pivots(d, pivots)
    tables = reports(d)
    REPORTS.mkdir(exist_ok=True)
    for name, table in tables.items():
        table.to_csv(REPORTS / f"{name}.csv", index=False, float_format="%.4f")
    checks.to_csv(REPORTS / "pivot_checks.csv", index=False, float_format="%.12f")
    render(tables, REPORTS / "margin.svg")
    print(f"Reconciled {len(checks)} pivot values on {len(d):,} rows")
    print(tables["scope"].iloc[0].to_string())


if __name__ == "__main__":
    run()
