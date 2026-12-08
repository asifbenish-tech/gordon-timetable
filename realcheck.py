# -*- coding: utf-8 -*-
"""realcheck.py - בודק המציאות: עובר על המערכת האישית של כל מורה בלוח הבנוי (viewer.html),
   כלומר על מה שהמורה באמת יראה - יסודי, חטיבה, תל"ן, מגמות, הצטרפויות וסדירויות יחד - ומחפש:
     1. מורה בשני מקומות באותה שעה (חוץ משיעור משותף אמיתי: hdata.JOINT, או חנ"ג שכבתי - אותה שכבה);
     2. הוראה בזמן סדירות חוסמת (הדרכה, ישיבה, מעגל שיח, ישיבת מרכזי) - data2.REGS;
     3. הוראה ביום החופש (תל"ן: TLN_DAYS_OFF).
   בודק בלתי תלוי במנוע: לא משנה כלום, רק מדווח. propose.py מריץ אותו על כל הצעה (אזהרה בלבד).
   הרצה: python realcheck.py                 - הלוח המפורסם (viewer.html)
         python realcheck.py <שם הצעה>       - proposals/<שם>/out/viewer.html, עם העקיפות של ההצעה
         python realcheck.py <קובץ html>     (לוח הצעה: רק מתוך propose, או עם OVERRIDES של ההצעה)
   קוד יציאה 1 אם נמצאו התנגשויות, 2 אם לא ניתן לבדוק."""
import io, json, os, re, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
arg = sys.argv[1] if len(sys.argv) > 1 else "viewer.html"
if not arg.endswith(".html"):   # שם הצעה: הלוח שלה + העקיפות שלה (הנתונים שהמנוע ראה)
    _pd = os.path.join(HERE, "proposals", arg)
    _ovp = os.path.join(_pd, "build", "_overrides.json")
    if os.path.exists(_ovp): os.environ["OVERRIDES"] = _ovp
    os.environ["REALCHECK_PROP"] = arg
    arg = os.path.join(_pd, "out", "viewer.html")
from data2 import REGS, DAY_NAMES, TLN_DAYS_OFF
from hdata import ELI_TUE_CLASS, JOINT, GRADE

TEACH = {"יסודי", "חטיבה", 'תל"ן', "מגמות"}
# סדירויות שחוסמות (תוויות בלוח). "note" ואסיפת צוות - תצוגה בלבד
BLOCK_LBL = {r["name"] for r in REGS if r["kind"] == "block"} | {"מפגשה (מעגלי שיח)", "ישיבת מרכזי בית חינוך"}
# חריגים מוכרים לבדיקת הסדירויות בלבד (כפל וחופש נבדקים תמיד) - כל אחד עם סיבה: (מורה, יום, שעה)
EXC = {
    **{("אלי", 2, h): "אלי בכיתתו בשעות המפגשה של שלישי (hdata.ELI_TUE_CLASS)" for h in ELI_TUE_CLASS},
}
PE_TEACHERS = {"שרית", "חסן"}

def _cls(lbl): return lbl.split(" · ", 1)[0]
def _subj(lbl): return lbl.split(" · ", 1)[1] if " · " in lbl else ""

def _joint_ok(t, d, h, items):
    """כמה שורות באותה שעה שהן שיעור אחד אמיתי: שיעור משותף מ-hdata.JOINT (אותו מורה, שעה, מקצוע וכיתות),
       או חנ"ג שכבתי של שרית/חסן - כל הכיתות באותה שכבה."""
    if {s for s, _ in items} != {"חטיבה"}: return False
    classes = {_cls(l) for _, l in items}; subj = {_subj(l) for _, l in items}
    if len(classes) < len(items) or len(subj) != 1: return False
    for j in JOINT:
        if j["teacher"] == t and j["day"] == d and j["hour"] == h and classes <= set(j["classes"]) and j["subject"] in subj:
            return True
    if t in PE_TEACHERS and subj == {"חינוך גופני"} and len({GRADE.get(c) for c in classes}) == 1:
        return True
    return False

def check(path):
    s = io.open(path, encoding="utf-8").read()
    D = json.loads(re.search(r"const DATA=(\{.*?\});\n", s).group(1))
    if D.get("prop") and not any(os.environ.get(k) for k in ("OVERRIDES", "PROP_TITLE", "REALCHECK_PROP")):   # propose מגדיר PROP_TITLE
        raise SystemExit("לוח הצעה בלי העקיפות שלה - להריץ: python realcheck.py <שם ההצעה>")
    issues = []
    for t, evs in sorted(D["teachers"].items()):
        cons = D["cons"].get(t, {})
        by = {}
        for side, d, h, lbl in evs: by.setdefault((d, h), []).append((side, lbl))
        for (d, h), items in sorted(by.items()):
            teach = [(s2, l) for s2, l in items if s2 in TEACH]
            if not teach: continue
            where = f"{t}: {DAY_NAMES[d]} ש{h}"
            what = " + ".join(l for _, l in teach)
            if len(teach) > 1 and not _joint_ok(t, d, h, teach):
                issues.append(("כפל", where, " | ".join(l for _, l in teach)))
            blk = [l for s2, l in items if s2 == "סדירות" and l in BLOCK_LBL]
            if blk and (t, d, h) not in EXC:
                issues.append(("סדירות", where, f"{what}  בזמן  {' + '.join(blk)}"))
            for side, l in teach:
                off = set(TLN_DAYS_OFF.get(t, [])) if side == 'תל"ן' else \
                      set(cons.get("off_jun" if side == "חטיבה" else "off_elem", [])) | (set(cons.get("off_jun", [])) if side == "מגמות" else set())
                if DAY_NAMES[d] in off:
                    issues.append(("חופש", where, f"{l} ביום החופש")); break
    return issues

if __name__ == "__main__":
    if not os.path.exists(arg): print(f"בודק המציאות: אין לוח ב-{arg}"); sys.exit(2)
    iss = check(arg)
    KIND = {"כפל": "מורה בשני מקומות", "סדירות": "הוראה בזמן סדירות", "חופש": "הוראה ביום חופש"}
    if not iss:
        print("בודק המציאות: אין התנגשויות ✔"); sys.exit(0)
    print(f"בודק המציאות: {len(iss)} התנגשויות")
    for k, w, txt in iss: print(f"  ✗ [{KIND[k]}] {w} - {txt}")
    sys.exit(1)
