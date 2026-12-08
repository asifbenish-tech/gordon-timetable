# -*- coding: utf-8 -*-
"""realcheck.py - בודק המציאות: עובר על המערכת האישית של כל מורה בלוח הבנוי (viewer.html),
   כלומר על מה שהמורה באמת יראה - יסודי, חטיבה, תל"ן, מגמות, הצטרפויות וסדירויות יחד - ומחפש:
     1. מורה בשני מקומות באותה שעה (חוץ משיעור משותף לכמה כיתות - ראו _JOINT_OK);
     2. הוראה בזמן סדירות חוסמת (הדרכה, ישיבה, מעגל שיח, ישיבת מרכזי) - data2.REGS;
     3. הוראה ביום החופש.
   בודק בלתי תלוי במנוע: לא משנה כלום, רק מדווח. propose.py מריץ אותו על כל הצעה (אזהרה בלבד).
   הרצה: python realcheck.py [viewer.html]   קוד יציאה 1 אם נמצאו התנגשויות."""
import io, json, re, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from data2 import REGS, DAY_NAMES

TEACH = {"יסודי", "חטיבה", 'תל"ן', "מגמות"}
# סדירויות שחוסמות (תוויות בלוח). "note" ואסיפת צוות - תצוגה בלבד
BLOCK_LBL = {r["name"] for r in REGS if r["kind"] == "block"} | {"מפגשה (מעגלי שיח)", "ישיבת מרכזי בית חינוך"}
# חריגים מוכרים - כל אחד עם סיבה. מפתח: (מורה, יום, שעה) או (מורה, None, None) לכל השבוע
from hdata import ELI_TUE_CLASS
EXC = {
    **{("אלי", 2, h): "אלי בכיתתו בשעות המפגשה של שלישי (hdata.ELI_TUE_CLASS)" for h in ELI_TUE_CLASS},
}

def _subj(lbl):
    return lbl.split(" · ", 1)[1] if " · " in lbl else ""

def _joint_ok(items):
    """כמה שורות באותה שעה שהן שיעור אחד: כל השורות בחטיבה עם אותו מקצוע (חנ"ג שכבתי, תגבור משותף, JOINT),
       או מגמה שהמורה מלווה יחד עם שורת חטיבה של אותה מגמה."""
    sides = {s for s, _ in items}
    if sides == {"חטיבה"} and len({_subj(l) for _, l in items}) == 1: return True
    return False

def check(path="viewer.html"):
    s = io.open(path, encoding="utf-8").read()
    D = json.loads(re.search(r"const DATA=(\{.*?\});\n", s).group(1))
    issues = []
    for t, evs in sorted(D["teachers"].items()):
        cons = D["cons"].get(t, {})
        by = {}
        for side, d, h, lbl in evs: by.setdefault((d, h), []).append((side, lbl))
        for (d, h), items in sorted(by.items()):
            teach = [(s2, l) for s2, l in items if s2 in TEACH]
            if not teach: continue
            where = f"{t}: {DAY_NAMES[d]} ש{h}"
            exc = EXC.get((t, d, h)) or EXC.get((t, None, None))
            if exc: continue
            if len(teach) > 1 and not _joint_ok(teach):
                issues.append(("כפל", where, " | ".join(l for _, l in teach)))
            blk = [l for s2, l in items if s2 == "סדירות" and l in BLOCK_LBL]
            if blk:
                issues.append(("סדירות", where, f"{' + '.join(l for _, l in teach)}  בזמן  {' + '.join(blk)}"))
            off = set(cons.get("off_elem", [])) | set(cons.get("off_jun", []))
            if DAY_NAMES[d] in off:
                issues.append(("חופש", where, f"{' + '.join(l for _, l in teach)} ביום החופש"))
    return issues

if __name__ == "__main__":
    iss = check(sys.argv[1] if len(sys.argv) > 1 else "viewer.html")
    KIND = {"כפל": "מורה בשני מקומות", "סדירות": "הוראה בזמן סדירות", "חופש": "הוראה ביום חופש"}
    if not iss:
        print("בודק המציאות: אין התנגשויות ✔"); sys.exit(0)
    print(f"בודק המציאות: {len(iss)} התנגשויות")
    for k, w, txt in iss: print(f"  ✗ [{KIND[k]}] {w} - {txt}")
    sys.exit(1)
