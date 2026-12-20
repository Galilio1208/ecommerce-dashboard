"""Create a self-contained, GitHub-readable SVG with no chart dependencies."""
from datetime import date
from html import escape

NAVY, INK, MUTED, LINE = "#102c44", "#14344f", "#496278", "#d8e3ec"
TEAL, BLUE, PALE = "#00766f", "#4967ac", "#e6f5f2"


def draw(path, months, plan, baseline):
    last = months[-1]
    focal = "S08000031"
    title = f"Where could {sum(plan.values()):,} extra MRI slots go?"
    matches = sum(min(last[k].over_13w, n) for k, n in baseline.items())
    elements = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="666" viewBox="0 0 1100 666" role="img">',
        f"<title>{title}</title>",
        "<desc>Long waits rose in Greater Glasgow and Clyde as they fell elsewhere. "
        "Provisional allocation under a 5% capacity limit.</desc>",
        '<g font-family="Arial, Liberation Sans, sans-serif" fill="#14344f">',
    ]
    add = elements.append

    def label(x, y, value, size=18, color=INK, weight=400, anchor="start"):
        add(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}">{escape(str(value))}</text>')

    def rect(x, y, w, h, fill):
        add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"/>')

    rect(0, 0, 1100, 666, "#ffffff")
    rect(0, 0, 1100, 125, NAVY)
    label(38, 40, "MRI     /     NHS SCOTLAND     /     31 OCT 2026", 17, "#95dfd2", 700)
    label(36, 94, title, 43, "#ffffff", 700)
    label(38, 177, "Long waits shifted towards Glasgow", 24, INK, 700)
    label(38, 209, "Open MRI waits of 92 days or more", 18, MUTED)
    series = [m[focal].over_13w for m in months[-6:]]
    remainder = [sum(b.over_13w for k, b in m.items() if k != focal) for m in months[-6:]]
    dates = [date.fromisoformat(m[focal].month).strftime("%b") for m in months[-6:]]
    rect(38, 243, 20, 5, TEAL)
    label(66, 252, "Greater Glasgow and Clyde", 17, TEAL, 700)
    rect(310, 243, 20, 5, BLUE)
    label(338, 252, "Rest of Scotland", 17, BLUE, 700)

    for tick in (0, 200, 400, 600, 800):
        y = 498 - tick * .26
        rect(88, y, 374, 1, LINE)
        label(74, y+6, tick, 16, MUTED, anchor="end")
    for i, name in enumerate(dates):
        label(89+i*74, 527, name, 16, MUTED, anchor="middle")
    for counts, color, dashed in [(series, TEAL, ""), (remainder, BLUE, 'stroke-dasharray="8 6"')]:
        points = [(89 + i*74, round(498 - n*.26, 2)) for i, n in enumerate(counts)]
        coords = " ".join(f"{x},{y}" for x, y in points)
        add(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="4" {dashed}/>')
        for x, y in points:
            add(f'<circle cx="{x}" cy="{y}" r="5" fill="{color}"/>')
        label(473, points[-1][1]+7, counts[-1], 19, color, 700)
    rect(544, 156, 1, 376, LINE)
    label(578, 177, "Provisional split by provider", 24, INK, 700)
    label(578, 209, "Extra slots capped at 5% of recent activity", 18, MUTED)
    for x, t in [(578, "PROVIDER"), (914, "92+ DAYS"), (1056, "SLOTS")]:
        label(x, 262, t, 16, MUTED, 700, "start" if x == 578 else "end")
    groups = sorted(last, key=lambda code: -plan[code])
    rows = [(last[k].name.replace(" and ", " & "), last[k].over_13w, plan[k]) for k in groups[:5]]
    rows.append(("Other providers", sum(last[k].over_13w for k in groups[5:]),
                 sum(plan[k] for k in groups[5:])))
    rows.append(("Scotland", sum(b.over_13w for b in last.values()), sum(plan.values())))
    for i, (name, waits, count) in enumerate(rows):
        y = 295 + 38*i
        if i == 6:
            rect(568, y-25, 502, 36, PALE)
        if i < 6:
            rect(942, y-14, round(75*count/max(plan.values()), 1), 13, "#94d4c9")
        rect(568, y-26, 502, 1, LINE)
        label(578, y, name, 18, INK, 700 if i in (0, 6) else 400)
        label(914, y, waits, 18, INK, 700 if i == 6 else 400, "end")
        label(1056, y, count, 18, TEAL, 700, "end")

    rect(0, 558, 1100, 108, PALE)
    label(38, 608, f"+{sum(plan.values()) - matches}", 39, TEAL, 700)
    label(155, 604, f"potential matches to long waits compared with allocation by activity ({matches}).",
          21, INK, 700)
    label(155, 634, "Public Health Scotland  /  Illustrative scenario. Clinical eligibility and staffing require review.",
          17, MUTED)
    add("</g></svg>")
    path.write_text("\n".join(elements) + "\n", encoding="utf-8")
