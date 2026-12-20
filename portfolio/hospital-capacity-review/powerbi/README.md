# Scottish MRI capacity in Power BI

The interactive report compares how many waits of **92 days or more** could receive an extra appointment under each plan. Both plans allocate the same 400 appointments, with each provider limited to 5% of its recent median monthly activity.

## Open and check

1. Download the complete `powerbi` folder and keep its structure intact. Open [MRI.pbip](MRI.pbip) in a current [Power BI Desktop for Windows](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview) release with Power BI Projects, PBIR and TMDL support.
2. Choose **Home → Refresh**. Power Query imports the 15 public, aggregated provider rows embedded in [Allocation.tmdl](MRI.SemanticModel/definition/tables/Allocation.tmdl). No service credentials or local file paths are needed.
3. Check the four cards with all providers selected, then select the Greater Glasgow and Clyde bar. Click outside the bars to restore the national view.

| Filter | Long waits | Activity matches | Priority matches | Extra matches |
|---|---:|---:|---:|---:|
| Scotland | 945 | 284 | 400 | 116 |
| Greater Glasgow and Clyde | 569 | 107 | 225 | 118 |

**Why can one provider gain more than Scotland overall?** The priority plan shifts slots across providers. Some providers lose matches and the national gain reflects both those losses and the gains elsewhere. The DAX measures use `SUMX` to limit matches to eligible waits *within each provider* before adding them up. The table shows how many slots move, how many long waits remain unmatched and what share each provider could cover. A blank percentage means there are no long waits at that provider.

## Rebuild the embedded data

Run these commands from the hospital project directory with Power BI closed. The first rebuilds [allocation.csv](../report/allocation.csv). The second updates the M query, and the third checks the embedded rows and report field references. Reopen and refresh in Desktop.

```bash
python review.py
python powerbi/refresh.py
python powerbi/refresh.py --check
```

This report covers the **31 October 2026** snapshot. The refresh script checks the published base case. For a different release, review the date in the page header, provider list, reconciliation totals and acceptance checks before changing the guardrails.

## Verification

The project metadata and report definitions passed [Microsoft Fabric JSON schema](https://github.com/microsoft/json-schemas/tree/main/fabric) checks. The custom theme passed Microsoft's Power BI theme schema 2.157, and Microsoft's Power Query parser accepted the embedded query. Microsoft’s Tabular Object Model 19.114.8 loaded the TMDL model with nine columns, eight measures and one partition. The CSV reconciliation and field checks passed. Desktop rendering and DAX execution still require the Windows checks above.

[Data source, limitations and decision memo](../README.md)
