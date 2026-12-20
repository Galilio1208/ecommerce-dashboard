"""Update the embedded October 2026 base case or check it without writing."""
import argparse
import csv
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
TABLE = HERE / "MRI.SemanticModel/definition/tables/Allocation.tmdl"
SOURCE = HERE.parent / "report/allocation.csv"
COLUMNS = "code board waiting over_6w over_13w median_tests cap_5pct activity_slots long_wait_slots".split()
PAD = "\t" * 4 + " " * 12


def literal(text):
    if not text.strip() or not text.isprintable() or "#(" in text:
        raise ValueError("Check provider name or code")
    return '"' + text.replace('"', '""') + '"'


def embedded_rows():
    with SOURCE.open(encoding="utf-8", newline="") as file:
        data = csv.reader(file)
        if next(data) != COLUMNS:
            raise ValueError("Unexpected allocation file schema")
        rows = list(data)
    if len(rows) != 15 or len({row[0] for row in rows}) != 15:
        raise ValueError("Expected one row for each of the 15 providers")
    totals = [0] * 5
    lines = []
    for code, board, *values in rows:
        n = list(map(int, values))
        waiting, six, long, median, cap, activity, priority = n
        if not (waiting >= six >= long >= 0 and cap == median // 20
                and 0 <= activity <= cap and 0 <= priority <= min(long, cap)):
            raise ValueError(f"Invalid counts at {code}")
        for i, value in enumerate([long, activity, priority, min(long, activity), min(long, priority)]):
            totals[i] += value
        cells = [literal(code), literal(board), *map(str, n)]
        lines.append(PAD + "{" + ", ".join(cells) + "}")
    if totals != [945, 400, 400, 284, 400]:
        raise ValueError(f"Review the report date, assumptions and expected totals before release. Got {totals}")
    return ",\n".join(lines) + "\n"


def refresh(check):
    model = TABLE.read_text(encoding="utf-8")
    start = PAD + "// CSV rows begin\n"
    end = PAD + "// CSV rows end\n"
    if model.count(start) != 1 or model.count(end) != 1 or model.index(end) < model.index(start):
        raise ValueError("Missing or moved M query markers")
    updated = model.split(start)[0] + start + embedded_rows() + end + model.split(end)[1]

    # Ensure every report field still refers to a declared column or measure.
    names = {"Column": set(re.findall(r"\tcolumn (\w+)", updated)),
             "Measure": set(re.findall(r"\tmeasure '([^']+)'", updated))}
    files = list((HERE / "MRI.Report/definition/pages").rglob("visual.json"))
    if len(files) != 8:
        raise ValueError("Review report layout changes")
    for file in files:
        visual = json.loads(file.read_text(encoding="utf-8"))["visual"]
        for role in visual.get("query", {}).get("queryState", {}).values():
            for projection in role["projections"]:
                [(kind, ref)] = projection["field"].items()
                if ref["Expression"]["SourceRef"]["Entity"] != "Allocation" or ref["Property"] not in names[kind]:
                    raise ValueError(f"Unresolved field in {file}")
    if check and model != updated:
        raise ValueError("Stale Power Query rows. Run refresh.py without --check.")
    if not check:
        TABLE.write_text(updated, encoding="utf-8", newline="\n")
    print("Checked 15 providers and eight visuals. Expected matches are 284 and 400.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare against the CSV without updating TMDL")
    refresh(parser.parse_args().check)
