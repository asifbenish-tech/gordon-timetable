# -*- coding: utf-8 -*-
"""python impact.py <run>  - scope of a full side run vs the after-Hanukkah draft and vs published:
   cells moved per class, teachers affected, junior changes, and quality checks."""
import io, json, os, sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = "/home/user/gordon-timetable"
DN = ["ראשון", "שני", "שלישי", "רביעי", "חמישי", "שישי"]
d = os.path.join(HERE, "runs", sys.argv[1])
new = json.load(io.open(os.path.join(d, "sol_J.json"), encoding="utf-8"))
dr = json.load(io.open(os.path.join(ROOT, "proposals/leave_solve/out/sol_J.json"), encoding="utf-8"))
pub = json.load(io.open(os.path.join(ROOT, "baseline_J.json"), encoding="utf-8"))
nh = json.load(io.open(os.path.join(d, "sol_hat_model.json"), encoding="utf-8"))
dh = json.load(io.open(os.path.join(ROOT, "proposals/leave_solve/out/sol_hat_model.json"), encoding="utf-8"))

def cmp(a, b):
    cells = [(c, k) for c in a for k in a[c] if not k.startswith("5,") and a[c][k] != b.get(c, {}).get(k)]
    per_c = collections.Counter(c for c, k in cells)
    tch = collections.Counter()
    for c, k in cells:
        for t in (a[c][k], b.get(c, {}).get(k)):
            if t: tch[t] += 1
    return cells, per_c, tch

cells, per_c, tch = cmp(new, dr)
print(f"מול הטיוטה: {len(cells)} תאים ביסודי")
print("  כיתות: " + ", ".join(f"{c} {n}" for c, n in sorted(per_c.items(), key=lambda x: -x[1])))
print("  מורים: " + ", ".join(f"{t} ({n})" for t, n in tch.most_common()))
cells2, per_c2, tch2 = cmp(new, pub)
print(f"מול המפורסם: {len(cells2)} תאים ביסודי (הטיוטה: {len(cmp(dr, pub)[0])})")
jch = sum(1 for c in nh for k in nh[c] if nh[c][k] != dh.get(c, {}).get(k))
print(f"חטיבה מול הטיוטה: {jch} תאים")
holes = [(c, k) for c in new for k, t in new[c].items() if not t and not k.startswith("5,")]
print(f"חוסרים: {len(holes)}")
if len(sys.argv) > 2:
    for c, k in sorted(cells):
        dd, hh = k.split(","); print(f"   {c} | {DN[int(dd)]} ש{hh}: {dr[c].get(k) or '—'}  ←  {new[c][k] or '—'}")
