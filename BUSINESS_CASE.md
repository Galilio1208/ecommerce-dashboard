# Pricing review | Which margin should finance sign off?

[Audit](README.md) · [Comparison by scope](reports/scope.csv) · [Exception groups](reports/exceptions.csv)

**Release decision — hold category repricing.** A working margin for the full extract is 9.43% of sales. Approval requires a definition of recognized sales and evidence that row profit is additive. This is a proposed business process for a historical workbook. No client review or saving is claimed.

## Business requirements and roles

The pricing manager needs to know which categories deserve review before the next promotion. Finance owns the recognition rule and approves the denominator. Merchandising supplies price and discount examples. The source owner maps order lines to ledger entries. The analyst reproduces the workbook and preserves exceptions, including records that would disappear under a narrower status filter.

**In scope** are the workbook’s nine statuses, its saved pivot values and line-level arithmetic. Returns, cost allocation, elasticity and price recommendations require evidence beyond the extract.

## From dashboard reading to controlled review

| Current shortcut to avoid | Proposed control |
| --- | --- |
| Take the margin card into a pricing meeting | Recreate the card, weight by sales and compare with total profit divided by sales |
| Assume each order ID has one status | Count rows and unique IDs separately. Show the result under different status rules |
| Delete mismatches | Keep gross totals, group flags by category and send examples for source review |

```mermaid
flowchart LR
  A[Freeze extract] --> B{64 pivot checks pass?}
  B -->|No| C[Hold refresh]
  B -->|Yes| D[Reconcile margins by category]
  D --> E{Ledger and scope approved?}
  E -->|No| F[Log exceptions with owners]
  F --> D
  E -->|Yes| G[Release versioned KPI]
```

## KPI dictionary

| Measure | Definition and unit | Interpretation |
| --- | --- | --- |
| Sales | Sum of Sales in dollars over selected rows | Keep Order Item Total separate until the ledger mapping is confirmed |
| Displayed margin | Arithmetic mean of the margin fractions × 100 | Each row receives one vote |
| Sales-weighted margin | 100 × sum of sales × row margin, divided by total sales | Each dollar receives one vote |
| Recorded margin | 100 × sum of Profit Per Order divided by sum of Sales | Assumes additive row profit. Withhold ratios for zero sales |
| Reconciliation gap | Sum of sales × row margin minus total profit, in dollars | Net discrepancy across the same rows. Opposing errors can cancel |
| Review flags | Absolute margin disagreement over 0.05 percentage points allowing for precision, or price × quantity differing from sales by over $0.01 | Review each flag independently and count overlap once |

## Functional requirements and user acceptance

Read each row as a user need, implementation and acceptance test against this version. Tests define proposed sign-off criteria.

| ID and user story | Required behavior | Acceptance example and evidence |
| --- | --- | --- |
| M1 · As controller I need to reproduce the card | Compare saved and recalculated values at recorded tolerance | All [64 checks](reports/pivot_checks.csv) pass. On a mismatch the refresh must stop |
| M2 · As pricing manager I need to isolate weighting | Show all three rates at the same scope, rounding only for display | All 110,764 rows yield 10.86%, 10.79% and 9.43% respectively. [Scope](reports/scope.csv) |
| M3 · As data owner I need an exception queue | Separate price-only from overlapping flags | 7,416 fail both, 13,399 fail only price. [Cardio Equipment](reports/category.csv) has 4,816 margin flags |
| M4 · As finance lead I need an explicit recognition rule | Compare completed lines against wholly completed IDs | 42,382 completed rows become 21,479 rows when every row for an ID must be complete. Keep the two scopes distinct. [Order checks](reports/order_grain.csv) |

## Pilot economics and rollout

Start with Cardio Equipment. Its $262,592 discrepancy represents about 73% of the $360,387 net gap. It measures the amount to explain, not recoverable cash. As a planning example, reviewing 30 lines for 10 minutes each at $50 per hour costs **$250**. A reusable correction that saves one analyst hour per close at the same rate recovers that time in five closes. Measure actual handling time before extending the review.

1. **First close.** Finance samples flagged and unflagged lines, including mixed-status orders. Record source IDs, signed definitions, unexplained differences and owners.
2. **Parallel close.** Run old and proposed measures side by side. Require pivot agreement and a ledger tie-out within the controller’s approved tolerance.
3. **Release or hold.** Version the rule, scope and approval date. If totals drift, keep the last approved view, isolate the failing batch and rerun [the tests](tests/) after correction.
