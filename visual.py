"""Build the margin reconciliation graphic directly from the audit tables."""
from html import escape


def render(tables, path):
    total = tables["scope"].iloc[0]
    groups = tables["category"].query("margin_flags > 0")
    mean, weighted, ratio = total[["mean_margin_pct", "weighted_margin_pct", "profit_sales_pct"]]
    navy, muted, dark = "#163451", "#46627a", "#122e49"
    teal, orange, pale = "#00746b", "#aa451b", "#e5edf3"
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="610" viewBox="0 0 1040 610" role="img">',
        '<title>Weighting and field differences behind the margin gap</title>',
        '<g font-family="Arial, Liberation Sans, sans-serif">',
    ]

    def label(x, y, value, size=18, colour=navy, bold=False, anchor="start"):
        parts.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
                     f'font-weight="{700 if bold else 400}" fill="{colour}">{escape(str(value))}</text>')

    def bar(x, y, width, height, colour):
        parts.append(f'<rect x="{x}" y="{y}" width="{width:.2f}" height="{height}" fill="{colour}"/>')

    bar(0, 0, 1040, 610, "#ffffff")
    bar(0, 0, 1040, 100, dark)
    label(35, 32, "ECOMMERCE     /     2016–2017     /     ALL ORDER STATUSES", 15, "#98dfd5", True)
    label(33, 77, f"What explains the {mean-ratio:.2f} percentage point gap?", 36, "#ffffff", True)
    for x, value, title in [(36, mean, "Dashboard average"), (370, weighted, "Sales-weighted margin"),
                            (708, ratio, "Profit divided by sales")]:
        label(x, 148, title, 20, muted)
        label(x-2, 202, f"{value:.2f}%", 44, navy, True)
    bar(326, 130, 2, 74, pale)
    bar(664, 130, 2, 74, pale)

    share = (mean-weighted)/(mean-ratio)
    bar(36, 240, 968*share, 19, teal)
    bar(36+968*share, 240, 968*(1-share), 19, orange)
    label(36, 293, f"Weighting accounts for {mean-weighted:.2f} points", 19, teal, True)
    label(1004, 293, f"Field differences account for {weighted-ratio:.2f} points", 19, orange, True, "end")
    bar(36, 323, 968, 1, pale)
    label(36, 367, f"Three categories account for all {total.margin_flags:,} flagged rows", 25, navy, True)
    label(36, 397, "Rows where recorded margin and profit divided by sales differ beyond rounding", 18, muted)
    for i, row in enumerate(groups.itertuples()):
        y = 430 + 44*i
        label(36, y+16, row.category, 19, navy)
        bar(248, y, 652, 19, pale)
        bar(248, y, 652*row.margin_flags/groups.margin_flags.max(), 19, orange)
        label(1004, y+16, f"{row.margin_flags:,}", 19, navy, True, "end")
    bar(0, 562, 1040, 48, "#f1f6fa")
    label(36, 593, f"Source   /   Ecommerce_Dashboard.xlsx     •     {total.rows:,} rows     •     Margin tolerance of 0.05 percentage points", 16, muted)
    path.write_text("\n".join(parts + ["</g></svg>"]) + "\n", encoding="utf-8")
