# -*- coding: utf-8 -*-
"""python analyze.py <run name> [p1|sol]  - what a side run changed vs the after-Hanukkah draft:
   holes, and per teacher the class allocation (hours per class) before -> after."""
import io, json, os, sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = "/home/user/gordon-timetable"
DN = ["ראשון", "שני", "שלישי", "רביעי", "חמישי", "שישי"]
name = sys.argv[1]; which = sys.argv[2] if len(sys.argv) > 2 else "p1"
d = os.path.join(HERE, "runs", name)
new = json.load(io.open(os.path.join(d, "p1_J.json" if which == "p1" else "sol_J.json"), encoding="utf-8"))
old = json.load(io.open(os.path.join(ROOT, "proposals/leave_solve/out/sol_J.json"), encoding="utf-8"))
pub = json.load(io.open(os.path.join(ROOT, "baseline_J.json"), encoding="utf-8"))

def alloc(S):
    a = collections.defaultdict(collections.Counter)
    for c, row in S.items():
        for k, t in row.items():
            if t and not k.startswith("5,"): a[t][c] += 1
    return a

holes = sorted((c, k) for c in new for k, t in new[c].items() if not t and not k.startswith("5,"))
print(f"חוסרים ({len(holes)}):", ", ".join(f"{c} {DN[int(k.split(',')[0])]} ש{k.split(',')[1]}" for c, k in holes))
ao, an = alloc(old), alloc(new)
print("\nשינויים בחלוקת השעות לכיתות (טיוטה -> ניסוי):")
for t in sorted(set(ao) | set(an)):
    if t == 'תל"ן': continue
    if ao[t] != an[t]:
        cs = sorted(set(ao[t]) | set(an[t]))
        print(f"  {t}: " + " · ".join(f"{c} {ao[t][c]}->{an[t][c]}" for c in cs if ao[t][c] != an[t][c])
              + f"   (סה\"כ {sum(ao[t].values())}->{sum(an[t].values())})")
ncell = sum(1 for c in new for k in new[c] if not k.startswith("5,") and new[c][k] != old.get(c, {}).get(k))
npub = sum(1 for c in new for k in new[c] if not k.startswith("5,") and new[c][k] != pub.get(c, {}).get(k))
print(f"\nתאים שונים ביסודי: מול הטיוטה {ncell} | מול המפורסם {npub}")
if len(sys.argv) > 3:
    for t in sys.argv[3].split(","):
        print(f"\n{t}:")
        for c in new:
            for k, tt in sorted(new[c].items()):
                if tt == t: print(f"   {DN[int(k.split(',')[0])]} ש{k.split(',')[1]}: {c}" + ("" if old[c].get(k) == t else f"  (בטיוטה: {old[c].get(k) or 'חוסר'})"))
