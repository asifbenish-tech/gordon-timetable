# -*- coding: utf-8 -*-
"""עקיפות נתונים להצעות (propose.py). OVERRIDES=<קובץ json> עם מפתחות
   "data" / "data2" / "hdata"; כל אחד = {שם משתנה: ערך}. מילון מתמזג
   (מפתח קיים מוחלף, חדש נוסף, ערך null מוחק); כל דבר אחר מוחלף.
   מפתחות "א|ב" הופכים לזוג (למשל OVR: "ט אסיף|חינוך"), מפתחות ספרתיים
   ל-int (day_until: {"1":4}), ורשימות [יום,שעה] לזוגות ((1,3) ולא [1,3] -
   אחרת בדיקת 'in' נכשלת בשקט). מנגנון להצעות בלבד - לא לפרסום."""
import io, json, os

import re as _re
_SLOT = lambda a: bool(_re.fullmatch(r"\d+,\d+", a))

def _conv(v):
    if isinstance(v, dict):
        out = {}
        for k, x in v.items():
            if isinstance(k, str) and "|" in k:
                k = tuple(int(a) if a.lstrip("-").isdigit() else (tuple(int(b) for b in a.split(",")) if _SLOT(a) else a)
                          for a in k.split("|"))   # "2|1" -> (2,1); "ג לייה|2,5" -> ("ג לייה",(2,5)) - למשל FIXED_LESSONS
            elif isinstance(k, str) and k.lstrip("-").isdigit(): k = int(k)
            out[k] = _conv(x)
        return out
    if isinstance(v, list):
        if len(v) == 2 and all(isinstance(a, int) for a in v): return tuple(v)
        return [_conv(a) for a in v]
    return v

# שכבת המפורסם (published/overrides.json): ההחלטות של המערכת המפורסמת שעוד לא נאפו לקבצי המקור
# ("מערכת אחרי חנוכה", 10.12.2026). חלה תמיד - בשורש ובכל הצעה - ועליה עקיפות ההצעה (OVERRIDES).
# PUBLISHED_LAYER=0 מכבה (לבדיקות / שחזור מערכת ישנה).
PUBLISHED = os.path.join("published", "overrides.json")

def layers():
    out = []
    if os.environ.get("PUBLISHED_LAYER", "1") != "0" and os.path.exists(PUBLISHED): out.append(("PUBLISHED", PUBLISHED))
    if os.environ.get("OVERRIDES"): out.append(("OVERRIDES", os.environ["OVERRIDES"]))
    return out

def apply(g, section, only=None):
    """only=[שמות]: להחיל שוב רק את אלה, בשקט - אחרי גזירה מחדש של טבלה נגזרת (EVENTS2/HEV מ-REGS),
       כך שעקיפה של REGS מגיעה לטבלה, ועקיפה ישירה של מורה בטבלה עדיין גוברת."""
    for label, p in layers(): _apply_file(g, section, only, label, p)

def _apply_file(g, section, only, label, p):
    ov = json.load(io.open(p, encoding="utf-8")).get(section) or {}
    if only is not None: ov = {k: v for k, v in ov.items() if k in only}
    for name, val in ov.items():
        val = _conv(val)
        cur = g.get(name)
        if isinstance(cur, dict) and isinstance(val, dict):
            for k, x in val.items():
                if x is None: cur.pop(k, None)
                elif isinstance(cur.get(k), dict) and isinstance(x, dict):
                    for kk, xx in x.items():          # גם בפנים: null = השדה יורד (למשל ביטול "בלי חלונות")
                        if xx is None: cur[k].pop(kk, None)
                        else: cur[k][kk] = xx
                else: cur[k] = x
        else:
            g[name] = val
    if ov and only is None and label == "OVERRIDES": print(f"OVERRIDES[{section}]: {', '.join(ov)}")
