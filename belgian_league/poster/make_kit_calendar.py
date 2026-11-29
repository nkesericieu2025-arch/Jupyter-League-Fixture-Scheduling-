"""Write the calendar figure as TikZ (poster/figures/calendar_kits.tex) and its legend.
Rows: each club's kit. Columns: rounds 1-14. Each cell: house (home) or plane (away)
and the opponent's code. Unmet wishes are framed and numbered.
Run from the project folder:  python poster/make_kit_calendar.py
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "poster" / "figures"


def read(p):
    with open(ROOT / p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


teams = read("data/teams.csv")
codes = [t["code"] for t in teams]
code_of = {t["name"]: t["code"] for t in teams}
names = {"CLU": "Club Brugge", "CER": "Cercle Brugge", "AND": "Anderlecht", "FCB": "FC Brussels",
         "STA": "Standard", "GNK": "Genk", "GNT": "Gent", "STV": "Sint-Truiden"}
cell = {}
for m in read("results/usecase_schedule.csv"):
    r, h, a = int(m["round"]), code_of[m["home"]], code_of[m["away"]]
    cell[h, r] = ("home", a)
    cell[a, r] = ("away", h)
unmet = [(v["i"], int(v["r"])) for v in read("results/usecase_violations_integrated.csv")]

CW, CH, LW = 2.6, 2.5, 2.5          # cell width, cell height, kit column (cm)
L = [r"\begin{tikzpicture}[x=1cm, y=1cm]"]
for r in range(1, 15):
    L.append(rf"\node[font=\Large\bfseries] at ({LW + (r - 0.5) * CW:.2f},0.75) {{{r}}};")
L.append(rf"\node[font=\normalsize] at ({LW + 3.5 * CW:.2f},1.75) {{first half: rounds 1--7}};")
L.append(rf"\node[font=\normalsize] at ({LW + 10.5 * CW:.2f},1.75) {{second half mirrors the first}};")
for k, team in enumerate(codes):
    y = -(k + 0.5) * CH
    if k % 2:   # zebra rows make a club's season easy to follow left to right
        L.append(rf"\fill[black!5] ({LW:.2f},{-k * CH:.2f}) rectangle ({LW + 14 * CW:.2f},{-(k + 1) * CH:.2f});")
    L.append(rf"\node at ({LW / 2:.2f},{y:.2f}) {{\kit{team}{{1.6cm}}}};")
    for r in range(1, 15):
        side, opp = cell[team, r]
        x = LW + (r - 1) * CW
        icon = r"\iconHome{0.85cm}" if side == "home" else r"\iconAway{0.85cm}"
        weight = r"\bfseries" if side == "home" else ""
        L.append(rf"\node at ({x + CW / 2:.2f},{y + 0.5:.2f}) {{{icon}}};")
        L.append(rf"\node[inner sep=0pt, font=\normalsize{weight}] at ({x + CW / 2:.2f},{y - 0.55:.2f}) {{{opp}}};")
total_w, total_h = LW + 14 * CW, len(codes) * CH
for k in range(len(codes) + 1):
    L.append(rf"\draw[black!22, line width=1pt] ({LW:.2f},{-k * CH:.2f}) -- ({total_w:.2f},{-k * CH:.2f});")
for r in range(15):
    L.append(rf"\draw[black!22, line width=1pt] ({LW + r * CW:.2f},0.2) -- ({LW + r * CW:.2f},{-total_h:.2f});")
L.append(rf"\draw[black!80, line width=4pt] ({LW + 7 * CW:.2f},2.2) -- ({LW + 7 * CW:.2f},{-total_h - 0.1:.2f});")
for n, (team, r) in enumerate(unmet, start=1):
    y0, x0 = -codes.index(team) * CH, LW + (r - 1) * CW
    L.append(rf"\draw[vcol, line width=4pt] ({x0 + 0.07:.2f},{y0 - 0.07:.2f}) rectangle ({x0 + CW - 0.07:.2f},{y0 - CH + 0.07:.2f});")
    L.append(rf"\node[circle, fill=vcol, text=white, font=\bfseries\scriptsize, inner sep=1.2pt] at ({x0 + CW - 0.07:.2f},{y0 - 0.07:.2f}) {{{n}}};")
L.append(r"\end{tikzpicture}")
(FIG / "calendar_kits.tex").write_text("\n".join(L) + "\n", encoding="utf-8")

leg = [r"\begin{tabularx}{\linewidth}{@{}*{4}{X}@{}}"]
for row in (codes[:4], codes[4:]):
    leg.append(" & ".join(rf"\kit{c}{{1.5cm}}\ \textbf{{{c}}} {names[c]}" for c in row) + r" \\[2mm]")
leg.append(r"\end{tabularx}")
(FIG / "calendar_legend.tex").write_text("\n".join(leg) + "\n", encoding="utf-8")
print("unmet:", unmet)
