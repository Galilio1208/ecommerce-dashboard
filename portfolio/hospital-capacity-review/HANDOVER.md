# MRI pilot approval and handover

**Decision owner** — diagnostic services planning lead. The proposed pilot reserves additional MRI sessions for waits of at least 92 days. The allocation unit is one appointment at a provider. Each provider controls eligibility and clinical sequencing.

## Before releasing slots

| Requirement | Acceptance test | Owner and action on failure |
| --- | --- | --- |
| Reconcile the monthly census | The [SQL checks](sql/monthly.sql) find no missing observations or differences from the national figures. The release has 15 providers and a separate national control. | Data lead stops the refresh and compares release versions. |
| Respect local constraints | For each provider the allocation stays within the rounded-down capacity limit. The proposed long-wait allocation also stays within its long-wait count. Assigned plus unassigned equals the budget. | Operations validates scanner hours, staff and reporting cover. Reallocate after lowering any unsupported offer. |
| Demonstrate the value of targeting | At 400 slots and 5%, the dashboard, spreadsheet and Power BI totals must agree on 284 activity matches and 400 long-wait matches. At 2% the dashboard must show 239 under both rules. | Analyst compares the [provider rows](report/allocation.csv) before sign-off. Equal matches at 2% trigger a capacity review. |
| Protect access | Clinical leads confirm urgency rules and review transport, accessibility and travel time for remote communities. No funded slot replaces routine capacity. | Booking lead holds any disputed sessions and records why. |

## What to measure

Record the baseline before offering sessions. In a live pilot, retain individual booking data inside the provider's approved system. Share only disclosure-controlled aggregates.

| Weekly measure | Denominator or comparison | Owner |
| --- | --- | --- |
| Completed long-wait scans | Eligible additional scans completed divided by slots allocated. Record cancellations and inappropriate referrals separately. | Booking lead |
| Programme cost per completed long-wait scan | Actual extra staffing, reporting, travel and equipment costs divided by qualifying completions. Leave undefined at zero completions. | Finance |
| Displaced care | Compare urgent cancellations and completed routine sessions with the pre-pilot rota. Review new six-week breaches and uneven access by provider. | Clinical lead |

Investigate any displaced urgent work immediately. Before expansion, compare the change in completions with similar providers awaiting rollout and review referral volumes and case mix. The national queue may fall for other reasons. A potential match alone cannot establish the effect of the pilot.

## Refresh the release

1. Keep the original snapshot for comparison. Run the [documented commands](README.md#reproduce-the-review) in order. For a different month, review source URLs, hashes, coverage, clinical definitions, dates and test expectations before updating them.
2. Follow the [Power BI instructions](powerbi/). Run the release check again after refreshing the embedded provider table.
3. Keep an untouched copy of the Excel base case. For a replacement snapshot, sort [allocation.csv](report/allocation.csv) in report order and paste **values only** for `board`, `over_13w`, `cap_5pct`, `activity_slots` and `long_wait_slots` into B13:F27. Changes in provider count require resizing the model. Confirm C9 and F9 with finance. Recalculate in Excel and save.
4. Rerun the tests, including [the workbook comparison](tests/test_workbook.py). Confirm that the two reports, dashboard labels, assumptions and previews carry the same release date before publishing.
