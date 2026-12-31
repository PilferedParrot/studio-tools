"""Regenerate the figure in this directory with python3 chart.py."""
from replay import Path, load, difference, mean

folder = Path(__file__).parent
laps = load(folder / "frames.csv")
series = difference(laps)
ink, dim, teal, gold = "#edf6ff", "#afc5dd", "#4ee3c3", "#ffbc76"
svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 480" width="960" height="480" role="img">',
       '<title>Extra game GPU time with five pulsing status lights, averaged over two runs</title>',
       '<rect width="960" height="480" rx="16" fill="#0a1c32"/>',
       '<g font-family="DejaVu Sans, sans-serif">']


def label(x, y, text, size=16, color=dim, weight=400, align="start"):
    svg.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
               f'font-weight="{weight}" text-anchor="{align}">{text}</text>')


def line(y, color, dash=""):
    svg.append(f'<path d="M85 {y} H895" stroke="{color}" {dash}/>')


label(42, 42, "PILFERED PARROT    /    FIELD NOTES     01", 15, teal, 700)
label(42, 85, "What changed along the drive?", 32, ink, 700)
label(42, 117, "Game GPU time per frame in ms    •    pulsing lights minus steady lights", 18)
for i in range(5):
    y = 370 - 50 * i
    line(y, "#40546b" if i else dim)
    label(69, y+5, f"{i/2:.1f}", 15, dim, 400, "end")
for i, delta in enumerate(series):
    y = 370 - max(0, delta*100)
    color = teal if delta >= 0 else gold
    svg.append(f'<rect x="{87+i*18}" y="{y}" width="14" height="{abs(delta)*100}" '
               f'rx="1.5" fill="{color}"><title>{10*i}–{10*i+10} m    {delta:+.3f} ms</title></rect>')
line(370 - mean(series)*100, ink, 'stroke-width="2" stroke-dasharray="6 5"')
for i in range(6):
    label(85+162*i, 404, str(i*90)+" m", 15, dim, 400, "middle")
label(42, 452, f"Mean   {mean(series):+.3f} ms", 19, ink, 700)
label(915, 452, f"Slower with pulses in {sum(x>0 for x in series)} of 45 sections", 18, teal, 700, "end")
svg.append('</g></svg>')
(folder / "drive.svg").write_text("\n".join(svg)+"\n", encoding="utf-8")
