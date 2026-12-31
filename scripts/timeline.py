"""Regenerate the exact SVG from the synthetic scenarios after installation."""
from pathlib import Path
from silencescope.engine import evaluate, impact
from silencescope.model import instant, policy, read, silences

root = Path(__file__).resolve().parents[1]
p = policy(read(root / "examples/policy.json"))
svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1060 540" role="img">',
       '<title>Alertmanager • checkout | UTC 10:00–11:00</title>',
       '<desc>Candidate loses coverage for 15 minutes. Approved schedule retains one alert.</desc>',
       '<rect width="1060" height="540" rx="20" fill="#0c192b"/>']
white, teal, blue, red, gray = "#eff5ff", "#59e0bf", "#83b4ff", "#ff887d", "#a4b9d5"


def label(x, y, value, color=white, size=18, weight=500, anchor="start"):
    svg.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
               f'font-family="DejaVu Sans, sans-serif" font-weight="{weight}" '
               f'text-anchor="{anchor}">{value}</text>')


def pos(t):
    return 220 + (t-p.horizon[0]) * 13 // 60_000_000


def bar(start, end, y, color):
    svg.append(f'<rect x="{pos(start)}" y="{y}" width="{pos(end)-pos(start)}" '
               f'height="24" rx="5" fill="{color}"/>')


label(34, 46, "SilenceScope", white, 28, 700)
label(1000, 44, "CHECKOUT     /     UTC     /     MIN  1 OF 2", gray, 16, 600, "end")
for i in range(7):
    x = 220+130*i
    label(x, 92, f"10:{10*i:02}" if i != 6 else "11:00", gray, 16, 500, "middle")
    svg.append(f'<path d="M{x} 105 V510" stroke="#2b4059" stroke-dasharray="4 4"/>')
for name, offset in [("candidate", 134), ("approved", 386)]:
    snapshot = silences(read(root / f"examples/{name}.json"))
    matrix = impact(p, snapshot)
    report = evaluate(p, snapshot)
    gap = report["groups"][0]
    color = red if gap["deficitUs"] else teal
    label(34, offset, report["decision"], color, 20, 700)
    label(220, offset, f'{gap["deficitUs"]//60_000_000} min  /  below minimum', color, 18, 600)
    y = offset + 20
    for key in ["api", "probe"]:
        for sid, span in matrix[key].items():
            label(34, y+19, f"{key}  /  {sid}", gray)
            bar(*span, y, blue if key == "api" else teal)
            label(pos(span[0])+10, y+18, f"{(span[1]-span[0])//60_000_000} min", "#0c192b", 15, 700)
            y += 43
    for deficit in gap["deficits"]:
        a, b = instant(deficit["start"]), instant(deficit["end"])
        label(34, y+19, "0 of 2", red, 18, 700)
        bar(a, b, y, red)
        label(pos(a)+10, y+18, "10:20 – 10:35", "#0c192b", 15, 700)
svg.append("</svg>")
(root/"docs/images/timeline.svg").write_bytes(("\n".join(svg)+"\n").encode())
