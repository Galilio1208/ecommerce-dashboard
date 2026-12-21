"""Build a private mapping request or reconcile an independently supplied ledger.

A worksheet coordinate locates a row only in this exact workbook. It is never
accepted as the source system's line key. No customer attributes are exported.
"""
import argparse
import csv
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path

from audit import SOURCE_SHA, annotate, check_pivots, load
from controls import review_sample

FIELDS = ["workbook_sha256", "data_row", "source_line_id", "ledger_sales", "ledger_profit",
          "profit_definition_ref", "status_policy_ref", "exception_ref"]
CENT = Decimal(".01")


def request(d, path, sample=False):
    indices = review_sample(d).data_row if sample else range(2, len(d)+2)
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        for address in indices:
            writer.writerow(dict(workbook_sha256=SOURCE_SHA, data_row=address))


def amount(text):
    try:
        value = Decimal(text)
    except InvalidOperation as error:
        raise ValueError("Invalid ledger amount") from error
    if not value.is_finite():
        raise ValueError("Non-finite ledger amount")
    return value


def inspect(d, path):
    """Count line-level exceptions and report offsets as well as net differences."""
    lines, source_ids = set(), set()
    issues = Counter()
    definitions, policies = set(), set()
    differences = dict(sales_net=Decimal(0), profit_net=Decimal(0),
                       sales_absolute=Decimal(0), profit_absolute=Decimal(0))
    lookup = list(d[["sales", "profit", "margin_flag", "price_flag"]].itertuples(index=False))
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != FIELDS:
            raise ValueError("Unexpected mapping columns")
        for raw in reader:
            if None in raw or None in raw.values():
                raise ValueError("Invalid row width")
            r = {k: v.strip() for k, v in raw.items()}
            if r["workbook_sha256"] != SOURCE_SHA:
                raise ValueError("Different workbook revision")
            address = int(r["data_row"])
            if address in lines or not 2 <= address <= len(d)+1:
                raise ValueError("Duplicate or unknown workbook coordinate")
            lines.add(address)
            line = lookup[address-2]
            key = r["source_line_id"]
            if not key:
                issues["missing_source_key"] += 1
            elif key in source_ids:
                raise ValueError("Source key assigned to multiple rows")
            else:
                source_ids.add(key)
            if not r["profit_definition_ref"] or not r["status_policy_ref"]:
                issues["missing_definition_or_scope"] += 1
            else:
                definitions.add(r["profit_definition_ref"])
                policies.add(r["status_policy_ref"])
            if (line.price_flag or line.margin_flag) and not r["exception_ref"]:
                issues["missing_exception_evidence"] += 1
            for field in ["sales", "profit"]:
                text = r["ledger_" + field]
                if not text:
                    issues["missing_" + field] += 1
                    continue
                delta = amount(text) - Decimal(str(getattr(line, field)))
                differences[field + "_net"] += delta
                differences[field + "_absolute"] += abs(delta)
                if abs(delta) > CENT:
                    issues[field + "_outside_cent"] += 1
    if len(lines) != len(d):
        issues["unsubmitted_rows"] = len(d) - len(lines)
    if len(definitions) > 1 or len(policies) > 1:
        issues["mixed_policy_versions"] += 1
    for field in ["sales", "profit"]:
        if abs(differences[field + "_net"]) > CENT:
            issues[field + "_net_outside_cent"] += 1
    return dict(issues), differences


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    task = parser.add_mutually_exclusive_group(required=True)
    task.add_argument("--sample", type=Path, help="Request the 30 diagnostic rows")
    task.add_argument("--request", type=Path, help="Request the full workbook mapping")
    task.add_argument("--check", type=Path, help="Read a completed mapping outside the repository")
    args = parser.parse_args()
    raw, pivots = load()
    data = annotate(raw)
    check_pivots(data, pivots)
    if args.check:
        issues, differences = inspect(data, args.check)
        print("Issue counts", issues)
        print("Ledger less workbook on supplied values", differences)
        if issues:
            raise SystemExit("HOLD. Reconcile the workbook and obtain the missing evidence.")
        print("Technical checks passed. Controller review of the mapping and references is pending.")
    else:
        request(data, args.sample or args.request, sample=bool(args.sample))
