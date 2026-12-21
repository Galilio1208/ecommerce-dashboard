"""Source-level denominator, coverage and review controls. Export aggregates only."""
import pandas as pd

TOL = .0005 + 1e-10
SAMPLE = {"both": 4, "price_only": 3, "neither": 3}


def basis_tests(d):
    """Hold the numerator, margin precision and row set fixed across hypotheses."""
    bases = {
        "Sales": d.sales,
        "Order Item Total": d.item_total,
        "Product Price x Quantity": d.price * d.units,
    }
    rows = []
    for name, base in bases.items():
        if base.isna().any() or (base <= 0).any():
            raise ValueError(f"Invalid denominator for {name}")
        mismatch = (d.margin - d.profit / base).abs() > TOL
        error = base * d.margin - d.profit
        rows.append(dict(
            basis=name, rows=len(d), amount=base.sum(), exceptions=int(mismatch.sum()),
            flags_cleared=int((d.margin_flag & ~mismatch).sum()),
            flags_added=int((~d.margin_flag & mismatch).sum()),
            profit_basis_pct=100 * d.profit.sum() / base.sum(),
            signed_difference=error.sum(), absolute_difference=error.abs().sum()
        ))
    return pd.DataFrame(rows)


def review_sample(d):
    """A reproducible diagnostic sample from the three categories with margin flags.

    Pick a mixed-status example first when possible, then fill each stratum
    by absolute margin difference with workbook row number as a tie-break.
    """
    if not d.index.equals(pd.RangeIndex(len(d))):
        raise ValueError("Sampling requires workbook row order")
    if (d.margin_flag & ~d.price_flag).any():
        raise ValueError("Redesign the sample for margin-only exceptions")
    mixed = d.groupby("order_id").status.transform("nunique").gt(1)
    sample = d.loc[d.category.isin(d.loc[d.margin_flag, "category"].unique())].copy()
    sample["data_row"] = sample.index + 2
    sample["mixed"] = mixed.loc[sample.index]
    sample["bucket"] = "neither"
    sample.loc[sample.price_flag, "bucket"] = "price_only"
    sample.loc[sample.margin_flag, "bucket"] = "both"
    sample["magnitude"] = sample.gap.abs()
    selected = []
    for category, group in sample.groupby("category"):
        for bucket, size in SAMPLE.items():
            lines = group[group.bucket == bucket].sort_values(
                ["magnitude", "data_row"], ascending=[False, True])
            if len(lines) < size:
                raise ValueError(f"Insufficient records for {category} / {bucket}")
            mixed_rows = lines[lines.mixed].head(1)
            selected.extend(mixed_rows.index)
            selected.extend(lines.drop(mixed_rows.index).head(size - len(mixed_rows)).index)
    if len(selected) != 30 or len(set(selected)) != 30:
        raise ValueError("Revisit the 30-line sample design")
    return sample.loc[selected]


def pricing_reports(d, scopes):
    sample = review_sample(d)
    design = sample.groupby(["category", "bucket"], as_index=False).agg(
        selected=("data_row", "size"), mixed_status=("mixed", "sum"))
    # Filter orders against the complete workbook before grouping by category.
    # Per-category reports cannot reconstruct an order's status history.
    slices = []
    for label in ("All rows", "COMPLETE or CLOSED rows", "COMPLETE rows",
                  "All rows of ID are COMPLETE"):
        frame = scopes[label]
        x = frame.groupby("category", as_index=False).agg(
            rows=("sales", "size"), sales=("sales", "sum"), profit=("profit", "sum"),
            signed_difference=("gap", "sum"), margin_flags=("margin_flag", "sum"),
            price_flags=("price_flag", "sum")
        )
        x.insert(0, "scope", label)
        x["recorded_pct"] = 100 * x.profit / x.sales
        x["absolute_rank"] = x.signed_difference.abs().rank(method="min", ascending=False).astype(int)
        if x.rows.sum() != len(frame) or x.margin_flags.sum() != frame.margin_flag.sum():
            raise ValueError("Category scope failed to reconcile")
        slices.append(x.sort_values(["absolute_rank", "category"]))
    keys = []
    for cols in (["order_id"], ["order_id", "category"],
                 ["order_id", "category", "status", "units", "price", "sales", "item_total"]):
        keys.append(dict(fields=" + ".join(cols), distinct_combinations=len(d.drop_duplicates(cols)),
                         rows_sharing_key=int(d.duplicated(cols, keep=False).sum())))
    return {
        "basis_comparison": basis_tests(d),
        "scope_categories": pd.concat(slices, ignore_index=True),
        "sample_design": design,
        "candidate_keys": pd.DataFrame(keys),
    }
