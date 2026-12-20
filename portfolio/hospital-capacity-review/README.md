# MRI capacity planning across NHS Scotland

**How should a planning team divide 400 extra MRI appointments among 15 providers?** This independent case study uses Public Health Scotland's published waiting lists and activity figures. The additional appointments and staffing limits are planning assumptions.

![Scottish MRI waits over 13 weeks by region from May to October 2026, with proposed slot allocations for October](report/review.svg)

## Explore the allocation

[Download the interactive planner](https://github.com/Galilio1208/ecommerce-dashboard/raw/refs/heads/main/portfolio/hospital-capacity-review/dashboard.html) · [Power BI project](powerbi/) · [Excel cost model](MRI.xlsx) · [Approval checklist](HANDOVER.md)

Save the HTML file and open it in a browser. Try 600 slots with a 5% ceiling, then raise it to 8%. The difference shows where provider capacity limits the value of buying more appointments.

[![Interactive planner comparing slot allocations and possible matches for each provider](dashboard.png)](https://github.com/Galilio1208/ecommerce-dashboard/raw/refs/heads/main/portfolio/hospital-capacity-review/dashboard.html)

The [Power BI report](powerbi/) uses Power Query and DAX to compare providers in the base case. Download the full project folder and refresh it in Power BI Desktop. In Excel, change the completion rate and cost per allocated slot. The illustrative £140 rate is a planning assumption. The workbook charges for all 400 slots, including any used for shorter waits.

## Executive decision memo

**Approve a provisional allocation by long waits, subject to local capacity checks.** Give Greater Glasgow and Clyde first call on 225 slots and Lothian on 71. Issue final bookings only after clinical teams validate the list and confirm staff, scanners and reporting time. [Review all 15 allocations](report/allocation.csv).

Scotland had **24,123 open MRI waits** on 31 October 2026. Of these, 4,809 exceeded six weeks and 945 exceeded 13 weeks. The national count above 13 weeks fell from 975 in June to 945 in October. That small change masks a sharp shift. Greater Glasgow and Clyde rose from 318 to 569, while the rest of Scotland fell from 657 to 376.

At the assumed 5% capacity ceiling, allocating by completed tests puts 284 slots where there are enough waits over 13 weeks to use them. Allocating by long waits raises that upper bound to 400. The other 116 activity-based slots could still benefit people with shorter waits. **The advantage depends on which waits the programme aims to reach.**

| Operating constraint | Potential matches by activity | Potential matches by long waits | Decision |
|---|---:|---:|---|
| 2% ceiling, 400 slots | 239 | 239 | Confirm capacity before buying more sessions |
| 5% ceiling, 400 slots | 284 | 400 | Reserve by long waits and verify locally |
| 5% ceiling, 600 slots | 414 | 533 | Hold 67 slots pending a new capacity offer |
| 8% ceiling, 600 slots | 414 | 600 | Validate extra staffing and costs before scaling |

At 90% completion, 400 matched appointments would yield **360 completed scans** if all matched waits were eligible. [Explore 18 scenarios](report/scenarios.csv), including 80% completion.

### Where the plan could fail

- **Rural access.** Western Isles has 44 waits over 13 weeks out of 230 open waits, yet its median monthly volume of 52 tests limits it to two extra slots. Ask local teams about visiting capacity, travel support and patient preferences before accepting this split.
- **Outdated lists.** A two-month delay reduced potential matches to an average of **384 versus 313** for the activity rule across [eight historical comparisons](report/replay.csv). The long-wait rule led in all eight. Refresh the allocation before bookings open. The comparisons use overlapping windows and revised census data, so they measure sensitivity to stale information.
- **Clinical priority.** Urgent care and individual suitability take precedence over wait duration. Track completed additional scans for eligible long waits, cancellations, displaced routine sessions and new six-week breaches alongside cost per additional scan. Pause expansion if extra sessions displace urgent work.

## How the model works

1. [SQLite](sql/monthly.sql) separates monthly completed tests from month-end waiting lists. Each board's figures must reconcile in aggregate to Scotland's published totals for every month and wait band. A rolling three-month median of completed tests estimates typical activity.
2. [Python](review.py) caps additional slots at the chosen percentage of that median, rounded down. The long-wait rule weights each provider by open waits of 92 days or more. The comparator weights providers by median test volume. Both respect the same activity ceiling. The former can allocate up to the size of the long-wait queue and the latter up to the whole waiting list.
3. Both rules use **Webster apportionment** with caps. For every available slot, choose the eligible provider with the lowest `(2 × allocated + 1) / weight`. Break exact ties by board code. This minimises the sum of squared allocations divided by weight at a fixed assigned volume, keeping shares proportional where caps allow.
4. For each provider, potential matches equal the minimum of allocated slots, open long waits and the applicable activity ceiling. The historical check freezes the proposed split at month *t* and recalculates that minimum using counts and ceilings at *t + 2*. The final replay column shows the upper bound from reallocating at the later date.

Waiting lists count **waits**, potentially several per person. Aggregates cannot identify which waits persist, what would have happened under routine care, or whether an additional session could be staffed. Actual impact requires follow-up on bookings and incremental completions. The 13-week cutoff defines this exercise's priority group.

## Reproduce the review

Run from this folder with Python 3.10+ and its standard SQLite module. The included snapshot supports an offline run without package installation.

```sh
python review.py
python dashboard.py
python powerbi/refresh.py --check
python -m unittest discover -s tests -v
```

The review validates the inputs and regenerates the three CSV reports and [decision graphic](report/review.svg). Tests cover missing counts, duplicate rows, age-band reconciliation, caps, allocation optimality and historical results.

## Data and attribution

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Source data © Public Health Scotland. This independent analysis carries no NHS endorsement.

- [Diagnostic waiting times](https://www.opendata.nhs.scot/dataset/diagnostic-waiting-times) supplies the board and national waiting and activity tables for the October 2026 release. The [snapshot](data/mri.csv) retains MRI only, November 2025 through October 2026, with 17 waiting bands and one total activity row per geography and month. The `tests` measure is the activity total. `S92000003` is the national control.
- [Health board codes](https://www.opendata.nhs.scot/dataset/geography-codes-and-labels) and [special health board codes](https://www.opendata.nhs.scot/dataset/non-standard-geography-codes-and-labels/resource/0450a5a2-f600-4569-a9ae-5d6317141899) provide [display names](data/providers.csv). The extract shortens common prefixes.
- Optionally run `python extract.py` before the review to redownload and verify the six source files. [Exact URLs and SHA-256 checksums](extract.py) pin this release. Public Health Scotland may replace files as statistics are revised. The committed snapshot remains usable offline.

The dashboard generator checks the published scenario results before embedding them in the HTML file. The Excel test compares the saved base case with the CSV. See the [handover notes](HANDOVER.md) for the refresh steps.
