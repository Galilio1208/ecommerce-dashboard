"""Compare two ways to allocate extra MRI appointments across Scottish boards."""
import csv
import sqlite3
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Board:
    month: str
    code: str
    name: str
    waiting: int
    over_6w: int
    over_13w: int
    tests: int
    median_tests: int


def warehouse():
    db = sqlite3.connect(":memory:")
    db.executescript((ROOT / "sql/monthly.sql").read_text())
    for source, statement in [
        ("providers", "INSERT INTO provider VALUES (?, ?)"),
        ("mri", "INSERT INTO observation VALUES (?, ?, ?, ?)"),
    ]:
        with (ROOT / "data" / (source + ".csv")).open(newline="") as stream:
            rows = csv.reader(stream)
            next(rows)
            db.executemany(statement, rows)
    return db


def history(db):
    for view in ("missing", "mismatches"):
        error = db.execute(f"SELECT * FROM {view} LIMIT 1").fetchone()
        if error:
            raise ValueError(f"{view} in source data at {error}")
    if (db.execute("SELECT COUNT(*) FROM provider").fetchone()[0] != 16 or
            db.execute("SELECT COUNT(*) FROM observation").fetchone()[0] != 16 * 12 * 18):
        raise ValueError("Unexpected scope for this release")
    result = {}
    for raw in db.execute("SELECT * FROM monthly WHERE median_tests IS NOT NULL ORDER BY month_end, board"):
        board = Board(*raw)
        result.setdefault(board.month, {})[board.code] = board
    return list(result.values())


def allocate(boards, budget=400, cap_pct=5, policy="long"):
    """Webster apportionment with integer caps, resolving exact ties by board code."""
    if policy not in ("long", "activity") or budget < 0 or not 0 <= cap_pct <= 100:
        raise ValueError("Check policy, budget and cap")
    weights, caps = {}, {}
    for key, board in boards.items():
        weights[key] = board.over_13w if policy == "long" else board.median_tests
        eligible = board.over_13w if policy == "long" else board.waiting
        caps[key] = min(eligible, board.median_tests * cap_pct // 100)
    slots = dict.fromkeys(boards, 0)
    for _ in range(budget):
        candidates = [k for k in boards if weights[k] and slots[k] < caps[k]]
        if not candidates:
            break
        # Assign the next slot at the smallest increase in sum(slots² / weight).
        winner = min(candidates, key=lambda k: (Fraction(2 * slots[k] + 1, weights[k]), k))
        slots[winner] += 1
    return slots


def matched(slots, observed, cap_pct=5):
    """Upper bound on long waits that could use the slots on a given census date."""
    return sum(min(n, observed[k].over_13w, observed[k].median_tests * cap_pct // 100)
               for k, n in slots.items())


def save(file, headers, rows):
    with (ROOT / "report" / file).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(headers)
        writer.writerows(rows)


def run():
    months = history(warehouse())
    last = months[-1]
    plan = allocate(last)
    baseline = allocate(last, policy="activity")
    save("allocation.csv", ["code", "board", "waiting", "over_6w", "over_13w", "median_tests",
                            "cap_5pct", "activity_slots", "long_wait_slots"],
         [(b.code, b.name, b.waiting, b.over_6w, b.over_13w, b.median_tests, b.median_tests // 20,
           baseline[b.code], plan[b.code])
          for b in sorted(last.values(), key=lambda b: -b.over_13w)])
    scenarios = []
    for rate in (2, 5, 8):
        for budget in (200, 400, 600):
            for rule in ("activity", "long"):
                assigned = allocate(last, budget, rate, rule)
                possible = matched(assigned, last, rate)
                scenarios.append((rate, budget, rule, sum(assigned.values()), budget - sum(assigned.values()),
                                  possible, round(possible * .8, 1), round(possible * .9, 1)))
    save("scenarios.csv", ["cap_pct", "budget", "policy", "assigned", "unassigned", "possible_matches",
                           "expected_at_80pct", "expected_at_90pct"], scenarios)

    # Plan on each historical census, then test against a different, later census.
    replay = []
    for start, end in zip(months, months[2:]):
        replay.append((next(iter(start.values())).month, next(iter(end.values())).month,
                       matched(allocate(start, policy="activity"), end),
                       matched(allocate(start), end), sum(allocate(end).values())))
    save("replay.csv", ["plan_as_of", "check_as_of", "activity_matches", "long_wait_matches",
                        "rematched_at_check_date"], replay)

    from chart import draw
    draw(ROOT / "report/review.svg", months, plan, baseline)


if __name__ == "__main__":
    run()
