"""Build a standalone finance review from audit.py's aggregate CSV files."""
import csv
import json
from math import isclose
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read(name):
    with (ROOT / "reports" / f"{name}.csv").open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def numeric(name):
    return [{k: v if k == name else float(v) for k, v in row.items()} for row in read(name)]


def snapshot():
    """Only additive metrics cross partitions. Order IDs can occur more than once."""
    categories = numeric("category")
    scopes = numeric("scope")
    statuses = numeric("status")
    total = next(r for r in scopes if r["scope"] == "All rows")
    checks = read("pivot_checks")
    exceptions = read("exceptions")
    grain = {r["measure"]: int(r["order_ids"]) for r in read("order_grain")}
    if len(checks) != 64 or any(not isclose(
        float(r["saved"]), float(r["recalculated"]), rel_tol=0,
        abs_tol=float(r["abs_tolerance"]) + 1e-12
    ) for r in checks):
        raise ValueError("Run the workbook pivot audit before exporting")
    if len(categories) != 50 or len(scopes) != 8 or len(statuses) != 9:
        raise ValueError("Review the release dimensions")
    if len({c["category"] for c in categories}) != len(categories):
        raise ValueError("Duplicate category labels")
    if total["order_ids"] != grain["distinct_IDs"]:
        raise ValueError("Order counts disagree")
    for group in (categories, statuses):
        for key in ("rows", "units", "sales", "item_total", "profit", "implied_less_recorded",
                    "price_flags", "margin_flags", "flagged_sales"):
            # CSV amounts are rounded to four decimal places.
            if abs(sum(row[key] for row in group) - total[key]) > .005:
                raise ValueError(f"Aggregate mismatch in {key}")
    # Only infer category and scope overlaps after checking that no margin
    # exception anywhere in this file passes the price test.
    buckets = {(r["margin_flag"], r["price_flag"]): int(r["rows"]) for r in exceptions}
    if buckets != {
        ("True", "True"): total["margin_flags"],
        ("False", "True"): total["price_flags"] - total["margin_flags"],
        ("False", "False"): total["rows"] - total["price_flags"],
    }:
        raise ValueError("Review the flag intersections before using the breakdown")
    for row in categories + scopes + statuses:
        if not 0 <= row["margin_flags"] <= row["price_flags"] <= row["rows"] or row["sales"] <= 0:
            raise ValueError("Unexpected flag counts or sales")
    basis = [{k: v if k == "basis" else float(v) for k, v in row.items()}
             for row in read("basis_comparison")]
    if len(basis) != 3 or any(
        b["rows"] != total["rows"] or
        b["exceptions"] != total["margin_flags"] + b["flags_added"] - b["flags_cleared"]
        for b in basis
    ):
        raise ValueError("Unreconciled denominator alternatives")
    slices = read("scope_categories")
    ranks = {}
    for key in dict.fromkeys(r["scope"] for r in slices):
        control = next(r for r in scopes if r["scope"] == key)
        selected = [r for r in slices if r["scope"] == key]
        if sum(int(r["rows"]) for r in selected) != control["rows"] or abs(
            sum(float(r["signed_difference"]) for r in selected) - control["implied_less_recorded"]
        ) > .005:
            raise ValueError("Unreconciled category snapshot")
        ranks[key] = sorted(selected, key=lambda r: int(r["absolute_rank"]))[:3]
    if len(ranks) != 4:
        raise ValueError("Expected four inclusion rules")
    return dict(categories=categories, scopes=scopes, statuses=statuses, grain=grain,
                checks=len(checks), basis=basis, ranks=ranks)


PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Margin reconciliation · Ecommerce finance review</title>
<style>
:root{--navy:#102b3a;--teal:#076b68;--amber:#df9c36;--paper:#f9f7f0;--ink:#526872;--line:#dde3df}
*{box-sizing:border-box}body{margin:0;background:var(--paper);font:15px/1.45 system-ui,sans-serif;color:var(--navy);font-variant-numeric:tabular-nums}
.wrap{max-width:1240px;padding:0 34px;margin:auto}h1,h2,h3,p{margin:0}h1{font-size:36px;letter-spacing:-1.3px;line-height:1.18}h2{font-size:22px;letter-spacing:-.6px}h3{font-size:16px}p,.sub{font-size:14px;color:var(--ink)}
header{background:var(--navy);color:#fff;padding:24px 0 29px}.eyebrow{font-size:11px;font-weight:730;letter-spacing:1.55px;text-transform:uppercase;color:var(--teal)}
header .eyebrow{color:#a6d9ce}header p{color:#c1d2d7;margin-top:7px}
.row,.title,.tool,.hero,.strip,.board,.labels{display:flex;align-items:center;justify-content:space-between;gap:12px}
.title{margin-bottom:18px}.title a{color:#fff;text-underline-offset:4px;font-size:13px}
.hero{align-items:flex-end;gap:32px}.hero>div:first-child{flex:1}.hero>div:last-child{text-align:right}
.hero strong{font-size:34px;line-height:1.1;letter-spacing:-1px;color:#ffce79}
.strip{padding:15px 0 19px;gap:0}.strip>div{flex:1;padding:3px 20px;border-left:1px solid #d6dad4}.strip>div:first-child{padding-left:0;border-left:0}
.strip b{display:block;font-size:23px;letter-spacing:-.6px}.strip span{font-size:13px;color:var(--ink)}
.board{align-items:stretch;gap:17px}.panel{background:#fff;border:1px solid var(--line);border-radius:14px;min-width:0;padding:22px 24px}
aside{flex:1}.detail{flex:1.31}.panel .eyebrow{margin-bottom:4px}
button,select,input{font:inherit;font-size:14px;color:var(--navy)}select,input{border:1px solid #cbd7d8;height:38px;border-radius:7px;background:#fff;min-width:0;max-width:100%;padding:6px 9px}
select,button,summary{cursor:pointer}button{border:0;background:transparent}button:focus-visible,select:focus-visible,input:focus-visible,summary:focus-visible{outline:3px solid var(--amber);outline-offset:2px}
.tool{margin:13px 0;gap:8px}.tool input{width:45%}.tool select{flex:1}.labels{font-size:12px;color:var(--ink);padding:0 10px 7px;border-bottom:1px solid var(--line)}
#queue{height:316px;overflow-y:auto;scrollbar-color:#b7c9c6 #fff;scrollbar-width:thin}
.pick{padding:10px;display:flex;width:100%;justify-content:space-between;align-items:center;gap:8px;border-bottom:1px solid #edf1f0;text-align:left}
.pick:focus-visible{outline-offset:-3px}.pick:hover{background:#f7faf9}.pick[aria-pressed=true]{background:#e7f4ef;box-shadow:inset 3px 0 var(--teal)}
.pick b{font-weight:650}.pick em{font-style:normal;font-weight:650}.pick>span{width:59%}.rail{display:block;background:#e4edec;height:5px;border-radius:4px;margin-top:6px;overflow:hidden}.rail i{display:block;background:var(--teal);height:100%}
.pick[aria-pressed=true] em{color:var(--teal)}.empty{padding:22px 6px}.quiet{font-size:13px;color:var(--ink);margin:13px 0 0}
.detail .row{flex-wrap:wrap}#category{font-size:25px;line-height:1.24}.badge{padding:5px 9px;border-radius:5px;background:#fef1d9;color:#794901;font-size:12px;font-weight:650}
.summary{margin:14px 0 17px;display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.summary small,.scopegrid small{display:block;color:var(--ink);font-size:12px}.summary strong{font-size:18px;letter-spacing:-.3px}
.compare{background:#f3f7f6;border-radius:9px;padding:11px 14px;display:grid;gap:7px;font-size:14px}.compare b{font-weight:650}.compare .row:last-child{border-top:1px solid #d6e2df;padding-top:8px;color:#075d55}
.flagtitle{margin-top:17px}.stack{display:flex;height:14px;border-radius:4px;overflow:hidden;margin:10px 0 7px}.both{background:var(--amber)}.price{background:#117d77}.clean{background:#dce5e3}
.legend{display:flex;gap:13px;justify-content:space-between;flex-wrap:wrap;font-size:13px}.dot{display:inline-block;width:9px;height:9px;margin-right:6px;border-radius:2px}
.note{font-size:14px;margin-top:15px;padding:12px 14px;background:#fffaed;border-left:3px solid var(--amber);line-height:1.5}
.explain{margin-top:17px}summary{font-size:15px;font-weight:640}.explain[open] summary{margin-bottom:12px}.explain p+p{margin-top:9px}
#scope{margin-top:17px;scroll-margin-top:10px}#scope .row{flex-wrap:wrap}.scopegrid{display:grid;grid-template-columns:repeat(4,1fr);gap:17px;margin:18px 0}.scopegrid b{font-size:20px;letter-spacing:-.4px}
.scopegrid>div{border-top:1px solid var(--line);padding-top:9px}footer{padding:18px 0 28px;font-size:13px;color:var(--ink)}.mobile{display:none}
@media(max-width:970px){.wrap{padding:0 18px}.panel{padding:18px 16px}.strip>div{padding:2px 12px}.strip b{font-size:20px}.board{gap:12px}.tool{flex-wrap:wrap}.tool input{width:100%}.summary strong{font-size:16px}}
@media(max-width:760px){.hero,.board{display:block}.hero>div:last-child{text-align:left;margin-top:15px}.hero strong{font-size:28px}.strip{display:grid;grid-template-columns:1fr 1fr;gap:11px}.strip>div{padding:0;border:0}.strip>div:last-child{display:none}
.board{display:flex;flex-direction:column}.detail{order:-1}#category{display:none}.panel{width:100%}.mobile{display:block;width:100%;margin:7px 0 15px}
.scopegrid{grid-template-columns:1fr 1fr}.summary{grid-template-columns:1fr 1fr}.summary>div:last-child{grid-column:1/-1}.summary strong{font-size:17px}.tool input{width:44%}.title{flex-wrap:wrap}.eyebrow{letter-spacing:1.15px}
.legend{gap:6px 12px}.wrap{padding:0 13px}h1{font-size:30px}h2{font-size:20px}header{padding:18px 0}.compare{font-size:13px}.note{font-size:13px}.detail .row{gap:6px}.scopegrid b{font-size:18px}}
.tablewrap{overflow:auto}table{border-collapse:collapse;width:100%;font-size:14px;white-space:nowrap;margin-top:12px}
th,td{padding:9px 12px;border-bottom:1px solid var(--line);text-align:right}
thead{background:#edf5f3}th:first-child,td:first-child{text-align:left}
#scoperank{margin-top:16px}#basis{margin-top:17px}
</style>
</head>
<body>
<header><div class="wrap">
<div class="title"><span class="eyebrow">Ecommerce &nbsp; / &nbsp; Finance review &nbsp; / &nbsp; 2016–17</span><a href="#scope">Compare reporting scopes ↓</a></div>
<div class="hero"><div><h1>Margin reconciliation</h1><p id="intro"></p></div>
<div><strong id="gap"></strong><p>Implied profit less recorded profit</p></div></div>
</div></header>
<main class="wrap">
<div class="strip" id="overview"></div>
<div class="board">
<aside class="panel">
<div class="eyebrow">All workbook rows</div><h2>Category review queue</h2>
<div class="tool">
<input type="search" id="search" aria-label="Search categories" placeholder="Find a category">
<select id="sort" aria-label="Rank categories by">
<option value="margin_flags">Margin flags</option>
<option value="price_flags">Price flags</option>
<option value="price_only">Price only</option>
<option value="implied_less_recorded">Absolute gap</option>
<option value="flagged_sales">Margin-flagged sales</option>
<option value="sales">Total sales</option>
</select>
</div>
<div class="labels"><span id="count"></span><span id="rankTitle"></span></div>
<div id="queue"></div>
<p class="quiet">Choose a row to inspect it. Bars use the largest value across all categories as their scale.</p>
</aside>
<section class="panel detail" aria-label="Selected category">
<div class="eyebrow">Category detail &nbsp; / &nbsp; All statuses</div>
<select id="quick" class="mobile" aria-label="Inspect category"></select>
<div aria-live="polite">
<div class="row"><h2 id="category"></h2><span id="badge" class="badge"></span></div>
<div class="summary" id="summary"></div>
<div class="compare" id="compare"></div>
<div class="row flagtitle"><h3>Price and margin checks</h3><span class="sub" id="rows"></span></div>
<div id="stack" class="stack" aria-hidden="true"></div>
<div class="legend" id="legend"></div>
<p id="exposure" class="quiet"></p>
<p class="quiet">The price check compares sales with unit price × quantity to within $0.01. The margin check allows 0.05 percentage points for rounding.</p><div class="note" id="action"></div>
</div>
</section>
</div>
<details class="panel explain">
<summary>Which rows are flagged, and why do the margins differ?</summary>
<p><b>Price check.</b> Flag a row when Sales differs from Product Price × Order Quantity by more than $0.01. Discounts and price overrides need source confirmation. Order Item Total is a separate workbook field.</p>
<p><b>Margin check.</b> Flag a row when the margin field differs from Profit Per Order divided by Sales by more than 0.05 percentage points, allowing for floating-point precision. This threshold accounts for rounding to three decimal places.</p>
<p id="overlap"></p>
<p><b>Reconciliation.</b> The workbook card averages row margins. The weighted margin instead divides the sum of each row’s margin times Sales by total Sales. Subtract recorded profit from that implied profit to get the signed dollar gap. Opposing differences can cancel. This comparison establishes no financial loss.</p>
</details>
<section class="panel" id="basis">
<div class="eyebrow">Accounting policy &nbsp; / &nbsp; All rows</div>
<h2>Would a different sales basis reconcile more rows?</h2>
<p class="quiet">Hold recorded profit and each row’s margin constant. Change the denominator and compare with the Sales baseline. Absolute differences sum the magnitude of each row’s discrepancy before offsets.</p>
<div class="tablewrap"><table><thead><tr><th>Denominator</th><th>Flags</th><th>Cleared</th><th>Added</th><th>Profit / basis</th><th>Net gap</th><th>Absolute differences</th></tr></thead><tbody id="policy"></tbody></table></div>
<div class="note"><b>Hold pricing approval.</b> Sales has the fewest exceptions. Order Item Total has the smallest sum of absolute differences. Confirm the governing definition, line IDs and ledger amounts before choosing a basis.</div>
</section>
<section class="panel" id="scope">
<div class="eyebrow">Separate sensitivity check</div>
<div class="row"><h2>Which rows should finance include?</h2>
<select id="rule" aria-label="Choose a reporting scope"></select></div>
<p class="quiet">This selection changes only the figures below. The category queue above always uses all statuses. Four inclusion rules also have category rankings computed directly from workbook rows.</p>
<div class="scopegrid" id="scopegrid" aria-live="polite"></div>
<p id="difference"></p>
<div id="scoperank"><h3>Three largest absolute gaps for this scope</h3>
<div class="tablewrap"><table><thead><tr><th>Category</th><th>Rows</th><th>Margin flags</th><th>Recorded margin</th><th>Signed gap</th></tr></thead><tbody id="top"></tbody></table></div>
</div>
<p class="quiet" id="warning"></p>
</section>
<footer id="source"></footer>
</main>
<script>
"use strict";
const report=__DATA__;
const find=id=>document.getElementById(id);
const total=report.scopes.find(r=>r.scope==="All rows");
const number=n=>n.toLocaleString("en-US");
const cash=(n,d=0)=>n.toLocaleString("en-US",{style:"currency",currency:"USD",minimumFractionDigits:d,maximumFractionDigits:d});
const pct=n=>n.toFixed(2)+"%";
const block=(tag,value,style="")=>{
 const node=document.createElement(tag);
 if(value!==null)node.textContent=value;
 if(style)node.className=style;
 return node;
};
function field(key,title,value){
 const cell=block("div",null);
 cell.append(block(key==="overview"?"span":"small",title),block(key==="summary"?"strong":"b",value));
 find(key).append(cell);
}
const all=report.categories;
const first=all.slice().sort((a,b)=>b.margin_flags-a.margin_flags)[0];
let selected=first;
find("intro").textContent="Review "+first.category+" first. Three categories contain all "+number(total.margin_flags)+" margin flags.";
find("gap").textContent=cash(total.implied_less_recorded);
field("overview","Recorded sales",cash(total.sales));
field("overview","Row mean",pct(total.mean_margin_pct));
field("overview","Weighted margin",pct(total.weighted_margin_pct));
field("overview","Profit / sales",pct(total.profit_sales_pct));
field("overview","Margin flags",number(total.margin_flags));
for(const r of all.slice().sort((a,b)=>a.category.localeCompare(b.category))){
 find("quick").add(new Option(r.category,r.category));
}
function pick(r){
 selected=r;
 find("quick").value=r.category;
 find("category").textContent=r.category;
 find("badge").textContent=number(r.margin_flags)+" margin flags";
 find("summary").replaceChildren();
 field("summary","Recorded sales",cash(r.sales));
 field("summary","Order item total",cash(r.item_total));
 field("summary","Recorded profit",cash(r.profit));
 find("compare").replaceChildren();
 for(const [title,value] of [
  ["Mean of row margins",pct(r.mean_margin_pct)],
  ["Sales-weighted margin",pct(r.weighted_margin_pct)],
  ["Recorded profit / sales",pct(r.profit_sales_pct)],
  ["Implied less recorded",cash(r.implied_less_recorded,2)]
 ]){
  const row=block("div",null,"row");
  row.append(block("span",title),block("b",value));find("compare").append(row);
 }
 find("rows").textContent=number(r.rows)+" rows";
 find("legend").replaceChildren();find("stack").replaceChildren();
 for(const [name,label,value] of [["both","Both",r.margin_flags],["price","Price only",r.price_flags-r.margin_flags],["clean","Neither",r.rows-r.price_flags]]){
  const strip=block("span",null,name);
  strip.style.width=(value/r.rows*100)+"%";
  find("stack").append(strip);
  const item=block("span",null);
  item.append(block("i",null,"dot "+name),document.createTextNode(label+" "),block("b",number(value)));
  find("legend").append(item);
 }
 find("exposure").textContent=number(r.price_flags)+" price flags in total. Rows with both flags account for "+cash(r.flagged_sales)+" of sales ("+pct(100*r.flagged_sales/r.sales)+").";
 find("action").textContent=r.margin_flags
 ? "Trace price, quantity and discounts to source lines before repricing. This category accounts for "+pct(100*r.implied_less_recorded/total.implied_less_recorded)+" of the net workbook gap."
 : "No row exceeds the margin tolerance. Sample price-only flags for discount or override evidence before changing the pricing rule.";
 for(const item of find("queue").querySelectorAll("button"))item.setAttribute("aria-pressed",String(item.dataset.name===r.category));
}
function listing(){
 const key=find("sort").value;
 const score=r=>key==="price_only"?r.price_flags-r.margin_flags:Math.abs(r[key]);
 const highest=Math.max(...all.map(score));
 const filter=find("search").value.trim().toLowerCase();
 const choices=all.filter(r=>r.category.toLowerCase().includes(filter)).sort((a,b)=>score(b)-score(a)||b.sales-a.sales);
 find("queue").replaceChildren();find("queue").scrollTop=0;
 find("rankTitle").textContent=find("sort").selectedOptions[0].text;
 find("count").textContent=choices.length+" of "+all.length+" categories";
 if(!choices.length)find("queue").append(block("p","No matches. Clear the search to see all categories.","empty"));
 for(const r of choices){
  const button=block("button",null,"pick");
  button.dataset.name=r.category;
  button.setAttribute("aria-pressed",String(r===selected));
  const label=block("span",r.category), rail=block("span",null,"rail"), bar=block("i",null);
  bar.style.width=(highest?100*score(r)/highest:0)+"%";
  rail.append(bar);label.append(rail);
  button.append(label,block("em",key.includes("sales")||key==="implied_less_recorded"?cash(score(r),key==="implied_less_recorded"?2:0):number(score(r))));
  button.onclick=()=>{pick(r);if(window.innerWidth<=760)find("quick").scrollIntoView({block:"start"})};
  find("queue").append(button);
 }
}
find("search").oninput=listing;
find("sort").onchange=listing;
find("quick").onchange=()=>pick(all.find(r=>r.category===find("quick").value));
find("overlap").textContent="All "+number(total.margin_flags)+" margin flags also fail the price check. Another "+number(total.price_flags-total.margin_flags)+" rows fail only the price check. The stacked bar counts each row once.";
find("warning").textContent=number(report.grain.multiple_status)+" IDs span several statuses. Never add distinct IDs across groups. Profit is summed at row level as in Excel. Confirm it is additive before sign-off.";
find("source").textContent="Source · Ecommerce_Dashboard.xlsx   /   "+number(total.rows)+" rows   /   "+report.checks+" saved pivot values reconciled   /   USD";
function tableRow(target,values){
 const row=block("tr",null);
 for(const value of values)row.append(block("td",value));
 find(target).append(row);
}
for(const r of report.basis){
 tableRow("policy",[r.basis,number(r.exceptions),number(r.flags_cleared),number(r.flags_added),
  pct(r.profit_basis_pct),cash(r.signed_difference),cash(r.absolute_difference)]);
}
const scopes=[...report.scopes,...report.statuses];
scopes.forEach((r,i)=>find("rule").add(new Option(r.scope||"Status · "+r.status,String(i))));
function showScope(){
 const r=scopes[Number(find("rule").value)];
 find("scopegrid").replaceChildren();
 for(const [title,v] of [
  ["Rows",number(r.rows)],["Distinct order IDs",number(r.order_ids)],["Recorded sales",cash(r.sales)],["Recorded profit",cash(r.profit)],
  ["Row mean",pct(r.mean_margin_pct)],["Weighted margin",pct(r.weighted_margin_pct)],["Profit / sales",pct(r.profit_sales_pct)],["Signed gap",cash(r.implied_less_recorded,2)]
 ])field("scopegrid",title,v);
 const ranks=report.ranks[r.scope]||[];
 find("scoperank").hidden=!ranks.length;
 find("top").replaceChildren();
 for(const item of ranks){
  tableRow("top",[item.category,number(+item.rows),number(+item.margin_flags),
   pct(+item.recorded_pct),cash(+item.signed_difference,2)]);
 }
 const change=r.profit_sales_pct-total.profit_sales_pct;
 find("difference").textContent=number(r.margin_flags)+" margin flags and "+number(r.price_flags)+" price flags. "+
 (r===total?"All nine statuses are included.":pct(100*r.sales/total.sales)+" of full sales remain. Profit / sales changes by "+(change>0?"+":"")+change.toFixed(2)+" percentage points versus all rows.");
}
find("rule").onchange=showScope;
listing();pick(first);showScope();
</script>
</body>
</html>
"""


def build():
    data = snapshot()
    if sum(c["margin_flags"] > 0 for c in data["categories"]) != 3:
        raise ValueError("Revisit the category headline")
    payload = json.dumps(data, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    (ROOT / "dashboard.html").write_text(PAGE.replace("__DATA__", payload), encoding="utf-8")


if __name__ == "__main__":
    build()
