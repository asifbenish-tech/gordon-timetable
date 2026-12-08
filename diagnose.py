# -*- coding: utf-8 -*-
"""diagnose.py - כשהפותר נופל (INFEASIBLE): מריץ אוטומטית 'הרפיה אחת בכל פעם' ומדווח
   אילו הרפיות בודדות מחזירות פתרון. go.py מריץ את זה לבד אחרי INFEASIBLE (NODIAG=1 מבטל).
   הרצה ידנית: python diagnose.py [שניות לכל ניסוי, ברירת מחדל 45]
   הניסויים: כל חוק מדיניות ב-rules.py בנפרד (RULES_OFF), וכן כפתורי המנוע:
   בלי נעילות (PINS), בלי הקפאות (FREEZEJ/FREEZEH). הסביבה הנוכחית (PINS, RULES_OFF...) נשמרת.
   כל ניסוי רץ בתיקייה משלו (המנוע כותב קבצים - ניסויים מקבילים לא דורסים זה את זה),
   עם עובד אחד (4 ניסויים במקביל על 4 ליבות), בלי שלב החוסרים, ועם קובץ המעגלים המקורי (_input_sed_J.json).
   ✔ = יש פתרון · ✗ = אין פתרון (מוכח) · ? = לא הספיק להחליט בזמן."""
import io, os, shutil, subprocess, sys, tempfile, concurrent.futures as cf
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import rules
TL = sys.argv[1] if len(sys.argv) > 1 else "45"
base = dict(os.environ); base["TL"] = TL; base["NODIAG"] = "1"; base["WORKERS"] = "1"; base["STALL"] = "0"
base.pop("HOLES_FIRST", None)
already_off = [i for i in base.get("RULES_OFF", "").split(",") if i]
HERE = os.getcwd()
_SKIP = shutil.ignore_patterns("__pycache__", "*.xlsx", "*.pdf", "viewer.html", "index.html", "_diag_*")

def run(label, env):
    d = tempfile.mkdtemp(prefix="_diag_", dir=HERE)
    try:
        shutil.copytree(HERE, d, ignore=_SKIP, dirs_exist_ok=True)
        if os.path.exists(os.path.join(d, "_input_sed_J.json")):   # הקלט המקורי, לא פלט של הרצה קודמת
            shutil.copy2(os.path.join(d, "_input_sed_J.json"), os.path.join(d, "sed_J.json"))
        r = subprocess.run([sys.executable, "engine.py"], cwd=d, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        st = next((l.split("status:")[1].strip() for l in r.stdout.splitlines() if l.startswith("status:")), "ERROR")
        return label, st
    finally:
        shutil.rmtree(d, ignore_errors=True)

jobs = []
for r in rules.RULES:
    if not r["active"] or r["id"] in already_off: continue
    e = dict(base); e["RULES_OFF"] = ",".join(already_off + [r["id"]])
    jobs.append((f"[{r['id']}] {r['name']}", e))
for k, lab in (("PINS", "בלי הנעילות (PINS)"), ("FREEZEJ", "בלי הקפאת היסודי"), ("FREEZEH", "בלי הקפאת החטיבה")):
    if base.get(k):
        e = dict(base); e.pop(k); jobs.append((lab, e))
if not base.get("REGS_OFF"):
    e = dict(base); e["REGS_OFF"] = "1"; jobs.append(("בלי הסדירויות (הדרכות/ישיבות - data2.REGS)", e))
if base.get("EXTRA"):
    e = dict(base); e.pop("EXTRA"); jobs.append(("בלי אילוצי ההצעה (extra.py)", e))
print(f"אבחון: {len(jobs)} ניסויים, עד {TL} שניות כל אחד, 4 במקביל (עובד אחד לכל ניסוי)...")
ok, bad, unk = [], [], []
MARK = {"OPTIMAL": "✔", "FEASIBLE": "✔", "INFEASIBLE": "✗"}
with cf.ThreadPoolExecutor(max_workers=4) as ex:
    for label, st in ex.map(lambda j: run(*j), jobs):
        (ok if st in ("OPTIMAL", "FEASIBLE") else bad if st == "INFEASIBLE" else unk).append((label, st))
        print(f"  {MARK.get(st, '?')} {label}: {st}")
print()
if ok:
    print("הרפיה אחת מספיקה - כל אחת מאלה לבדה מחזירה פתרון:")
    for label, _ in ok: print("   •", label)
elif unk:
    print(f"{len(unk)} ניסויים לא הספיקו להחליט (?). להריץ שוב עם יותר זמן: python diagnose.py 180")
else:
    print("אף הרפיה בודדת לא מספיקה. כנראה חשבון קיבולת (ראו 'קיבולת' בפלט הפותר, או python capacity.py),")
    print("או שילוב של כמה כללים. הצעד הבא: python diagnose.py עם RULES_OFF=<כלל> כדי לבדוק זוגות.")
