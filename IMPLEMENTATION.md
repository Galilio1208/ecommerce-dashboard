# Ecommerce margin · Pricing controls and handover

[Overview](README.md) · [Business case](BUSINESS_CASE.md) · [Basis comparison](reports/basis_comparison.csv) · [Inclusion rules](reports/scope_categories.csv) · [Ledger checker](ledger_gate.py)

## Executive decision

**Hold repricing. Start the ledger trace in Cardio Equipment.** It accounts for 72.86% of the full workbook’s signed difference. It also ranks first under every tested status rule below. The order of the next two investigations changes once Finance narrows the scope.

| Inclusion rule | Cardio Equipment gap | Next category by magnitude |
| --- | ---: | --- |
| All rows | $262,592.12 | Water Sports |
| COMPLETE or CLOSED rows | $148,953.66 | Camping & Hiking |
| COMPLETE rows | $102,985.35 | Camping & Hiking |
| Every row of the order ID is COMPLETE | $59,703.60 | Camping & Hiking |

Each amount is implied profit less recorded profit for the same rows. The gaps describe fields that disagree. They do not measure losses, savings or the effect of changing a price.

## Which denominator should Finance use?

The [sensitivity test](controls.py) keeps the workbook’s row margin, profit and 110,764 records fixed. For each candidate denominator, compare the recorded margin with profit divided by that amount using a 0.05 percentage-point tolerance plus a small precision allowance.

| Candidate basis | Rows outside tolerance | Cleared vs Sales | Newly flagged | Sum of absolute dollar differences |
| --- | ---: | ---: | ---: | ---: |
| Sales | 7,416 | — | — | $1,081,722 |
| Order Item Total | 103,320 | 470 | 96,374 | $707,357 |
| Product Price × Quantity | 15,553 | 5,119 | 13,256 | $3,233,906 |

Sales has the fewest flags. Order Item Total minimizes the sum of absolute differences. Applying Product Price × Quantity across the board clears 5,119 original flags while introducing 13,256 others. Choosing the most convenient statistic could change the reported KPI without fixing its definition. **Ask Finance for the recognized amount, discount treatment and allocation rule before changing the calculation.**

## Business requirements

The pricing manager needs an exception queue and a clear release condition. The controller owns the profit definition, denominator, status policy and acceptance tolerance. The source steward owns stable line keys. Merchandising investigates prices and discounts. The analyst maintains the audit and assigns exceptions.

| ID | Requirement | Owner | Acceptance evidence |
| --- | --- | --- | --- |
| C1 | Preserve the source and reproduce the dashboard | Analytics | [64 pivot checks](reports/pivot_checks.csv) pass at their recorded tolerances |
| C2 | Show how the denominator and status scope affect the decision | Controller | [Three alternatives](reports/basis_comparison.csv) and [four category rankings](reports/scope_categories.csv) reconcile to the workbook |
| C3 | Trace both flagged and comparison records to source lines | Source steward | [Sample design](reports/sample_design.csv) covers all nine category and flag combinations |
| C4 | Prevent missing mappings and offsetting line differences from clearing release | Finance systems | [Negative tests](tests/test_ledger_gate.py) cover duplicate keys, missing amounts, inconsistent policies, stale versions and net cancellation |
| C5 | Approve the recognition rule before use | Controller and pricing manager | Signed definition, verified mapping and effective date, all pending |

## Architecture and operating process

```mermaid
flowchart LR
    A[Read-only Excel snapshot] --> B[Checksum and saved pivots]
    B --> C[Validated workbook rows]
    C --> D[Compare three bases]
    C --> E[Classify status across complete order IDs]
    E --> F[Aggregate categories within each scope]
    D --> G[Public reports and offline dashboard]
    F --> G
    C --> H[Private mapping request]
    H --> I[Independent ledger records]
    I --> J[Per-line and aggregate controls]
```

```mermaid
flowchart TD
    A[Freeze workbook] --> B{Internal checks pass?}
    B -->|No| C[Quarantine the refresh]
    B -->|Yes| D[Investigate 30 diagnostic lines]
    D --> E[Controller defines basis and status policy]
    E --> F[Obtain full mapping and ledger evidence]
    F --> G{Key coverage and amounts reconcile?}
    G -->|No| H[Resolve differences with source owners]
    H --> F
    G -->|Yes| I[Controller reviews supporting evidence]
    I --> J{Sign-off recorded?}
    J -->|No| K[Hold pricing decision]
    J -->|Yes| L[Release versioned KPI]
```

## Data quality and sampling

- Of 41,029 distinct order IDs, 17,507 span multiple statuses. Determine eligibility using the complete order history **before** splitting by category. Mixing independently aggregated reports would lose that information.
- [Key profiling](reports/candidate_keys.csv) finds 24,660 rows sharing an order ID and category pair. A seven-field tuple happens to separate all rows, but contains mutable financial values and status. A correction could change that key. Obtain the original line identifier.
- The 30-line diagnostic request selects ten rows per affected category. Each contributes four with both flags, three with a price flag alone and three within tolerance. Within each group, choose one mixed-status order if available, then fill by descending absolute dollar gap with workbook position breaking ties. Eighteen selected rows belong to mixed-status orders.
- This targeted sample tests possible failure mechanisms. It cannot estimate prevalence or authorize the full file. The public reports contain aggregates. No source-line mapping or independent ledger was supplied.

## Private reconciliation and UAT

Run [the workbook audit](README.md#reproduce-the-audit) first. Use an access-controlled directory outside the repository. The example assumes the parent folder is private. Each request creates a new file and refuses to replace an existing one.

```sh
python ledger_gate.py --sample ../diagnostic.csv
python ledger_gate.py --request ../mapping.csv
python ledger_gate.py --check ../mapping.csv
```

The request includes the workbook fingerprint and physical row number on the Data tab, counting the header as row 1. These are pointers within the frozen workbook. The source steward supplies the independent `source_line_id`, `ledger_sales` and `ledger_profit`. Finance supplies one consistent `profit_definition_ref` and `status_policy_ref` across the file. Use `exception_ref` to link the resolution for each price or margin flag.

This release tests the full file against **Sales** and the summed **Profit Per Order** field. It assumes one ledger row per workbook row and a proposed $0.01 tolerance at both line and total level. A different approved basis, recognition window or split allocation requires a new reconciliation design. Reference strings document where a reviewer should look. The script cannot authenticate supporting documents or demonstrate that another system supplied the amounts.

| User test | Expected outcome |
| --- | --- |
| Submit a blank full request | Hold with 110,764 missing source keys and 20,815 missing exception references |
| Submit only the 30 diagnostic rows | Hold with 110,734 unsubmitted rows |
| Duplicate a source ID or change the workbook fingerprint | Stop validation |
| Add $1 to one profit line and subtract $1 from another | Zero net difference, $2 absolute difference and two blocking exceptions |
| Supply a complete matching test fixture | Technical checks pass. Finance still owns sign-off. |

## Rollout and limits

1. **First close.** Investigate the nine sample groups with invoices, price schedules and adjustment logs. Document which field and grain each source actually represents.
2. **Parallel close.** Compare the signed policy with the existing KPI on the same frozen rows. Reconcile each amount to source lines and compare aggregate totals. Track investigation time and unresolved records by owner.
3. **Release.** Record the scope, version, effective date and controller approval. If any input, control or definition changes, keep the last approved measure until the next reconciliation passes.

The 2016–2017 workbook cannot establish present-day demand, a causal price effect or audited profit. It supports a controlled data-quality decision.
