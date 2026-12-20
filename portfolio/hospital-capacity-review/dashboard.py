"""Build an offline decision tool with the same allocation code as the report."""
import csv
import json
from statistics import mean

from review import ROOT, allocate, history, matched, warehouse


def read_csv(name):
    with (ROOT / 'report' / name).open(encoding='utf-8', newline='') as source:
        return list(csv.DictReader(source))


def scenarios():
    """Generate provider detail and check agreement with the scenario totals."""
    report = read_csv('scenarios.csv')
    months = history(warehouse())
    boards = months[-1]
    latest = next(iter(boards.values())).month
    waits = sum(b.over_13w for b in boards.values())
    plans = {}
    for cap in (2, 5, 8):
        for budget in (200, 400, 600):
            plan = {}
            for policy in ('activity', 'long'):
                slots = allocate(boards, budget, cap, policy)
                count = matched(slots, boards, cap)
                row, = (r for r in report if int(r['cap_pct']) == cap
                        and int(r['budget']) == budget and r['policy'] == policy)
                if int(row['assigned']) != sum(slots.values()) or int(row['possible_matches']) != count:
                    raise ValueError("Regenerate the scenario report with review.py")
                plan[policy] = slots
                plan[policy + 'Count'] = count
            plan['rows'] = [
                dict(provider=b.name, waits=b.over_13w, ceiling=b.median_tests * cap // 100,
                     targeted=plan['long'][k], activity=plan['activity'][k])
                for k, b in boards.items()
            ]
            plan['rows'].sort(key=lambda r: (-r['targeted'], -r['waits'], r['provider']))
            del plan['activity'], plan['long']
            plans[f'{budget}-{cap}'] = plan
    replay = read_csv('replay.csv')
    means = {key: round(mean(int(r[key + '_matches']) for r in replay))
             for key in ('activity', 'long_wait')}
    return dict(plans=plans, latest=latest, waits=waits, replay=replay, means=means)


HTML = r"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>MRI capacity planner | Scotland</title>
<style>
:root{--ink:#122d36;--green:#006c63;--aqua:#8de8cf;--muted:#4e666c;--line:#d7e1e0;--bg:#f2f6f5;--rust:#b34b25}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 "Segoe UI",Arial,sans-serif;font-variant-numeric:tabular-nums}
main,header>div{max-width:1256px;margin:auto;padding:0 38px}
header{background:white;border-bottom:1px solid var(--line)}
header>div,.flex,.top,button,.legend,.brand{display:flex;gap:12px;align-items:center}
header>div,.top,.spread{justify-content:space-between}
header>div{min-height:70px}
.brand{font-size:15px;font-weight:700;letter-spacing:-.2px}
.brand span{font-weight:400;padding-left:15px;border-left:1px solid var(--line)}
.brand svg{width:32px}
small,span,p{color:var(--muted)}
small{font-size:13px}
button,label{cursor:pointer;font-family:inherit;line-height:1.3}
button{background:white;border:1px solid var(--line);border-radius:8px;color:var(--green);font-weight:600;font-size:14px;padding:10px 15px;gap:8px}
button:hover{background:#e8f5f0}
button:focus-visible,input:focus-visible+span,summary:focus-visible{outline:3px solid #2167bf;outline-offset:3px}
.top{margin:30px 0 24px}
h1,h2,h3,p{margin:0}
h1{font-size:clamp(32px,3vw,42px);line-height:1.2;letter-spacing:-1.6px;margin-bottom:6px}
h2{font-size:21px;letter-spacing:-.55px;line-height:1.3}
h3{font-size:15px}
.controls{gap:24px}
fieldset,legend{border:0;padding:0;margin:0}
fieldset{min-width:0}
legend{font-size:13px;font-weight:600;margin-bottom:7px}
.choices{display:flex;border:1px solid #cbd9d7;border-radius:10px;background:white;padding:3px}
input{position:absolute;opacity:0;width:1px;height:1px}
label{flex:1}
label span{display:block;padding:7px 17px;color:var(--ink);text-align:center;font-size:14px;font-weight:600;border-radius:7px}
label:hover span{background:var(--bg)}
input:checked+span{background:var(--green);color:white}
.kpi{background:#103d40;color:white;display:grid;grid-template-columns:1.12fr 1fr 1fr 1fr;border-radius:15px;padding:25px 0}
.kpi>div{padding:0 28px}
.kpi>div+div{border-left:1px solid #406266}
.kpi h3{font-size:14px;color:#dbedeb;font-weight:500}
.kpi b{display:block;font-size:39px;line-height:1.28;letter-spacing:-1.1px;margin:5px 0}
.kpi>div:nth-child(2) b{color:var(--aqua)}
.kpi span{font-size:13px;color:#b9d6d5}
.grid{display:grid;grid-template-columns:1.83fr 1fr;gap:20px;margin:20px 0}
article{border-radius:15px;border:1px solid var(--line);background:white;padding:25px 26px;min-width:0}
article p{font-size:14px;margin-top:5px}
.legend{font-size:13px;gap:20px;margin:22px 0 13px;flex-wrap:wrap}
.legend span{display:flex;gap:7px;align-items:center}
mark,i{width:15px;height:9px;background:var(--green);border-radius:2px;display:inline-block}
i{background:var(--rust);height:14px;width:3px}
.row{display:grid;grid-template-columns:minmax(145px,35%) 1fr 36px;gap:14px;align-items:center;min-height:42px;font-size:14px;border-top:1px solid #edf2f1}
.row b{text-align:right}
.row div{background:#eff3f3;height:12px;border-radius:3px;position:relative}
.row mark,.row i{position:absolute;left:0;height:100%;top:0}
.row i{top:-4px;height:20px;box-shadow:0 0 0 1.3px white}
.row em{font-style:normal}
#more{margin-top:12px;padding:7px 0;border:none}
.compare{margin:25px 0 0;font-size:14px}
.bar{background:#edf3f3;height:17px;margin:7px 0 15px;border-radius:4px;overflow:hidden}
.bar div{background:var(--green);height:100%}
#act{background:repeating-linear-gradient(-45deg,#7c9198,#7c9198 5px,#97aab0 5px,#97aab0 8px)}
.note{border-top:1px solid var(--line);padding-top:20px;margin-top:23px}
.note h3{display:flex;align-items:center;gap:8px;color:var(--green)}
.note p{font-size:14px;line-height:1.6;margin-top:9px}
.note strong{color:var(--ink)}
#outlook{font-size:13px}
details{margin-top:20px}
summary{color:var(--green);cursor:pointer;font-weight:600}
summary:hover{text-decoration:underline}
.scroll{overflow:auto;margin-top:12px}
table{width:100%;border-collapse:collapse}
th,td{text-align:right;padding:8px 12px;border-bottom:1px solid var(--line);font-size:14px}
th{font-weight:600}
th:first-child,td:first-child{text-align:left}
footer{padding:20px 0 32px;font-size:13px;line-height:1.65;color:var(--muted)}
@media(max-width:1030px){
 .top{align-items:flex-start;flex-direction:column;gap:18px}
 .kpi>div{padding:0 16px}.grid{grid-template-columns:1.6fr 1fr}
 .row{font-size:13px;gap:8px;padding:5px 0}
 article{padding:21px}
}
@media(max-width:800px){
 main,header>div{padding:0 18px}.brand span{display:none}
 .grid{grid-template-columns:1fr}
 .kpi{grid-template-columns:1fr 1fr;row-gap:18px}
 .kpi>div:nth-child(3){border-left:none}
 .kpi b{font-size:32px}
}
@media(max-width:510px){
 .brand{gap:7px;font-size:14px}.brand svg{width:26px}
 header>div{min-height:60px}.top{margin:20px 0}
 header button{font-size:13px;padding:8px}
 .controls{width:100%;gap:12px}
 fieldset{flex:1}label span{padding:7px 2px;font-size:13px}
 .kpi h3,.kpi span{font-size:12px}.kpi>div{padding:0 11px}
 .row{grid-template-columns:38% 1fr 26px}.legend{gap:9px;font-size:12px}
 article{padding:17px}.legend span{gap:4px}
}
@media print{header button,#more{display:none}.kpi{print-color-adjust:exact}article{break-inside:avoid}}
</style>
</head>
<body>
<header><div>
<div class="brand"><svg viewBox="0 0 36 36" aria-hidden="true">
<rect width="36" height="36" rx="9" fill="#006c63"/>
<circle cx="18" cy="17" r="10" stroke="#91ead7" stroke-width="3.5" fill="none"/>
<path d="M9 26h18M14 21h8" stroke="white" stroke-width="3.4" stroke-linecap="round"/></svg>
Service planning <span>Diagnostic imaging</span></div>
<button id="save"><svg width="16" height="16" viewBox="0 0 20 20" stroke="currentColor" fill="none" stroke-width="1.8" aria-hidden="true"><path d="M10 2v11m-4-4 4 4 4-4M2 13v4h16v-4"/></svg>Export CSV</button>
</div></header>
<main>
<div class="top">
<div><h1>MRI capacity planner</h1>
<p id="context"></p></div>
<div class="controls flex">
<fieldset><legend>Extra slots</legend><div class="choices" id="budgets"></div></fieldset>
<fieldset><legend>Provider ceiling</legend><div class="choices" id="rates"></div></fieldset>
</div></div>
<section class="kpi" aria-live="polite" aria-label="Long-wait allocation model">
<div><h3>Possible matches</h3><b id="total"></b><span id="coverage"></span></div>
<div><h3>Additional matches</h3><b id="gain"></b><span>vs activity allocation</span></div>
<div><h3>Unassigned slots</h3><b id="free"></b><span id="used"></span></div>
<div><h3>Expected scans</h3><b id="expected"></b><span>at 90% attendance</span></div>
</section>
<div class="grid">
<article>
<h2>Extra slots by provider</h2>
<p>Ranked by slots allocated to waits of 92 days or more.</p>
<div class="legend"><span><mark></mark>Long-wait allocation</span><span><i></i>Activity allocation</span></div>
<div id="providers"></div>
<button id="more" aria-expanded="false" aria-controls="providers"></button>
</article>
<article>
<h2>How many slots match?</h2>
<p>Each rule uses the same local capacity limits.</p>
<div class="compare">
<div class="flex spread">Long waits <strong id="longLabel"></strong></div>
<div class="bar"><div id="long"></div></div>
<div class="flex spread">Recent activity <strong id="actLabel"></strong></div>
<div class="bar"><div id="act"></div></div>
</div>
<p id="outlook"></p>
<section class="note">
<h3><svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="10" cy="10" r="9"/><path d="M5 10h10l-4-4m4 4-4 4"/></svg>Planning implication</h3>
<p id="advice"></p>
</section>
</article>
</div>
<article>
<h2>Would the plan hold up after two months?</h2>
<p id="replay"></p>
<details><summary>Review historical checks</summary>
<div class="scroll">
<table aria-label="Possible matches two months after planning in 2026">
<thead><tr><th>Plan date</th><th>Check date</th><th>Long waits</th><th>Activity</th><th>Updated plan</th></tr></thead>
<tbody id="checks"></tbody>
</table></div>
</details>
<details><summary>How the model works</summary>
<p>The provider ceiling limits extra slots to a percentage of the median monthly MRI tests in the last three months, rounded down. Confirm staffing and scanner time before committing capacity.</p>
<p>One rule weights slots by waits of at least 92 days. The other uses recent test activity. Both use Webster apportionment within provider limits. The first stops assigning slots once all eligible waits are covered locally. An activity slot may instead serve a shorter wait.</p>
<p>A possible match means a slot and a long wait coexist at the same provider. Counts represent waiting list entries. They cannot identify individual patients, clinical urgency or actual completions. Attendance is a scenario assumption. Historical checks compare later aggregate lists without following individual entries.</p>
</details>
</article>
<footer>Independent planning exercise using Public Health Scotland diagnostic waiting times and activity data under the Open Government Licence v3.0.</footer>
</main>
<script>
'use strict';
const data = DATABLOCK;
const byId = id => document.getElementById(id);
const date = s => new Date(s+'T12:00:00').toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric'});
const write = (id, value) => byId(id).textContent = value;
let expanded = false;
function choices(id, values, suffix) {
  byId(id).innerHTML = values.map((x,i) => `<label><input type="radio" name="${id}" value="${x}" ${i===1?'checked':''}><span>${x}${suffix}</span></label>`).join('');
  byId(id).onchange = render;
}
const selected = id => Number(document.querySelector('input[name="'+id+'"]:checked').value);
function current() {
  const budget = selected('budgets'), cap = selected('rates');
  return {budget,cap,...data.plans[budget+'-'+cap]};
}
function render() {
  const {budget,cap,rows,longCount:n,activityCount:a} = current();
  write('context',`Scotland · ${rows.length} providers · ${date(data.latest)}`);
  write('total',n);
  write('coverage',`${(100*n/data.waits).toFixed(1)}% of ${data.waits} long waits`);
  write('gain',(n>a?'+':'')+(n-a));
  write('free',budget-n);
  write('used',`${n} of ${budget} assigned`);
  write('expected',Number((n*.9).toFixed(1)));
  for(const [id,count] of [['act',a],['long',n]]) {
    write(id+'Label',count+' / '+budget);
    byId(id).style.width = 100*count/budget+'%';
  }
  write('outlook',`At 80% attendance, the long-wait plan would deliver an estimated ${Number((n*.8).toFixed(1))} scans.`);
  const top = rows[0];
  const other = data.plans[budget+'-'+(cap===2?5:8)].longCount;
  write('advice',n<budget
    ? `Local limits leave ${budget-n} slots unassigned. Raising the ceiling from ${cap}% to ${cap===2?5:8}% could match ${other-n} more waits. Check staffing before increasing the budget.`
    : `Confirm ${top.targeted} slots with ${top.provider} first. This provider accounts for ${Math.round(top.targeted/n*100)}% of the plan. Recheck the list before releasing appointments.`);
  const scale = Math.max(...rows.map(r=>Math.max(r.targeted,r.activity)));
  byId('providers').replaceChildren();
  for(const r of rows.slice(0,expanded?rows.length:6)) {
    const row=document.createElement('div');
    row.className='row';
    row.title=`${r.provider} · ${r.waits} long waits · ${r.ceiling} slot ceiling · ${r.targeted} targeted slots vs ${r.activity} by activity`;
    row.setAttribute('role','img');
    row.setAttribute('aria-label',row.title);
    row.innerHTML=`<em></em><div><mark style="width:${r.targeted/scale*100}%"></mark><i style="left:${r.activity/scale*100}%"></i></div><b>${r.targeted}</b>`;
    row.querySelector('em').textContent = r.provider;
    byId('providers').append(row);
  }
  write('more',expanded?'Show top six ↑':`Show all ${rows.length} providers ↓`);
  byId('more').setAttribute('aria-expanded',expanded);
}
byId('more').onclick=()=>{expanded=!expanded;render()};
byId('save').onclick=()=>{
  const {budget,cap,rows} = current();
  const csv = [['month_end','budget','cap_pct','provider','long_waits','slot_ceiling','long_wait_slots','activity_slots','activity_matches'],
    ...rows.map(r=>[data.latest,budget,cap,r.provider,r.waits,r.ceiling,r.targeted,r.activity,Math.min(r.activity,r.waits)])]
    .map(row=>row.map(v=>'"'+String(v).replaceAll('"','""')+'"').join(',')).join('\r\n');
  const link=document.createElement('a');
  link.href=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));
  link.download=`mri-${budget}-slots-${cap}pct.csv`;
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};
write('replay',`At 400 slots and a 5% ceiling, ${data.replay.length} historical checks averaged ${data.means.long_wait} possible matches for the long-wait plan and ${data.means.activity} for the activity plan. This comparison stays fixed as you change the scenario above.`);
byId('checks').innerHTML=data.replay.map(r=>`<tr><td>${date(r.plan_as_of)}</td><td>${date(r.check_as_of)}</td><td>${r.long_wait_matches}</td><td>${r.activity_matches}</td><td>${r.rematched_at_check_date}</td></tr>`).join('');
choices('budgets',[200,400,600],'');
choices('rates',[2,5,8],'%');
render();
</script>
</body>
</html>
"""


if __name__ == '__main__':
    payload = json.dumps(scenarios(), separators=(',', ':')).replace('<', r'\u003c')
    (ROOT / 'dashboard.html').write_text(HTML.replace('DATABLOCK', payload), encoding='utf-8')
