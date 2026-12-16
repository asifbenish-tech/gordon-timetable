# -*- coding: utf-8 -*-
# כללי המערכת המפורסמת "מערכת אחרי חנוכה" (פורסמה 10.12.2026), מתוך proposals/leave_solve/extra.py.
# רץ בכל הרצה של המנוע (גם בהצעות שיוצאות מ-"published"), לפני ה-extra של ההצעה. PUBLISHED_LAYER=0 מכבה.
# אילוצים להצעת leave_solve (רץ בתוך engine.py, עם כל משתני המודל)

# ---- יפעת: מחנכת ב אביטל וגם מורת תל"ן - לא בשני המקומות באותה שעה ----
for _s in NONFRI:
    _reg = [x[k] for k in x if k[2] == "יפעת" and k[1] == _s]
    _tl = [v for k, v in hf.items() if k[2] == "יפעת" and k[1] == _s]
    _tl += [x[(c, _s, 'תל"ן')] for c in CLASSES if c not in ALEF and "יפעת" in TLN_PAIR.get(c, ()) and (c, _s, 'תל"ן') in x]
    _tl += [alef_sub[("יפעת", c, _s)] for c in ALEF if ("יפעת", c, _s) in alef_sub]
    if _reg and _tl: m.Add(sum(_reg) + sum(_tl) <= 1)

# ---- צופיה: בדיוק שעתיים אנגלית בכל כיתת ג ----
for _c in ("ג לייה", "ג דליה", "ג דניאל"):
    _v = [x[(_c, s, "צופיה")] for s in NONFRI if (_c, s, "צופיה") in x]
    m.Add(sum(_v) == 2)

# ---- שרית: יוצאת מו אורנה (השעתיים שלה עוברות לכיתתה) ----
for _k in [k for k in x if k[2] == "שרית" and k[0] == "ו אורנה"]: m.Add(x[_k] == 0)

# ---- ליאת: רביעי + עוד יום אחד לכל היותר ----
_ld = []
for _d in (0, 1, 2, 4):
    _b = m.NewBoolVar(f"liat_d{_d}"); _ld.append(_b)
    for _k in [k for k in x if k[2] == "ליאת" and k[1][0] == _d]: m.Add(x[_k] <= _b)
m.Add(sum(_ld) <= 1)
# 06.12: אם ליאת עובדת - אחד מהיומיים הוא רביעי (יום אחר רק יחד עם רביעי)
_lw = m.NewBoolVar("liat_wed")
for _k in [k for k in x if k[2] == "ליאת" and k[1][0] == 3]: m.Add(x[_k] <= _lw)
for _b in _ld: m.Add(_b <= _lw)

_MIN2_EX = {tuple(p) for p in MIN2_EXEMPT}   # data2: זוגות מורה-כיתה שהמנהל ביקש להם שעה אחת
# ---- ניר: שלישי (מגמה) + עד יומיים נוספים; בכל כיתה שהוא נכנס אליה - לפחות שעתיים ----
_nd = []
for _d in (0, 1, 3, 4):
    _b = m.NewBoolVar(f"nir_d{_d}"); _nd.append(_b)
    for _k in [k for k in x if k[2] == "ניר" and k[1][0] == _d]: m.Add(x[_k] <= _b)
m.Add(sum(_nd) <= 2)
for _c in CLASSES:
    _v = [x[k] for k in x if k[2] == "ניר" and k[0] == _c]
    if _v and ("ניר", _c) not in _MIN2_EX:
        _u = m.NewBoolVar(f"nir_in_{_c}")
        m.Add(sum(_v) >= 2).OnlyEnforceIf(_u); m.Add(sum(_v) == 0).OnlyEnforceIf(_u.Not())

# ---- עדיף שמורה ילמד כמה שיותר שעות באותה כיתה: קנס על כל כיתה נוספת למורה שאינו המחנך ----
_POOLT = set(POOL) | {"מרים", "דניאל", "יערה"}
for _t in sorted(_POOLT):
    for _c in CLASSES:
        if HOMEROOM.get(_c) == _t: continue
        _v = [x[k] for k in x if k[2] == _t and k[0] == _c]
        if not _v: continue
        _u = m.NewBoolVar(f"use_{_t}_{_c}")
        for _vv in _v: m.Add(_vv <= _u)
        EXTRA_OBJ.append(250 * _u)

# ---- טלי: עדיפה בב אביטל (מכירה את הכיתה) ----
EXTRA_OBJ += [-150 * x[k] for k in x if k[2] == "טלי" and k[0] == "ב אביטל"]

# ---- מרים / חטיבה (כללי הצעת מרים v5): אין שעה שמינית; כיתות ז מסיימות בשלישי בש6 ----
for _k in hfree:
    if _k[1][1] == 8 and _k[1][0] < 5: m.Add(hfree[_k] == 1)
for _c in ("ז אלי", "ז נעמי"):
    for _h in (7, 8):
        if (_c, (2, _h)) in hfree: m.Add(hfree[(_c, (2, _h))] == 1)
print("leave_solve extra: יפעת תל\"ן/כיתה, צופיה 2 בכל ג, שרית, ליאת, ניר, ריכוז שעות, טלי בב אביטל, מרים")

# ---- שרית: 14 שעות בכיתתה (כולל שישי) = 12 שיש לה היום + השעתיים מו אורנה ----
_fx = sum(1 for (c, s), t in fixed.items() if t == "שרית" and c == "ו שרית")
_sv = sum(x[k] for k in x if k[2] == "שרית" and k[0] == "ו שרית")
_sh = m.NewIntVar(0, 14, "sarit_short"); m.Add(_sv + _sh >= 14 - _fx)
EXTRA_OBJ.append(3000 * _sh)        # רך וחזק

# ---- פינת חי: אבי לא נשאר לבד עם כיתה - בשעות פינת החי תמיד יש מורה ----
from data import PINAT_CHAI as _PC
for (_c, _s) in _PC:
    if (_c, _s) in empty: m.Add(empty[(_c, _s)] == 0)

# ---- ענבל (08.12): שני ימים (MAXDAYS=2), בלי שעה 6 - ראו מפרט 08.12 ----

# ---- המורים החדשים/המגדילים יחד: עד 40 שעות בכיתות (בלי 4 שעות המגמה של ניר) - המנהל 06.12 ----
# טלי: 8 השעות שהיו לה נשארות במקומן ואינן נספרות ב-30 - רק השעות שנוספות לה (המנהל 06.12)
_TALI_OLD = [('ב אביטל', 1, 2), ('ב אביטל', 1, 4), ('ב אביטל', 2, 4), ('ב אביטל', 2, 5), ('ב יערה', 1, 3), ('ב יערה', 1, 6), ('ב יערה', 2, 3), ('ב יערה', 2, 6)]
for (_c, _d, _h) in _TALI_OLD:
    if (_c, (_d, _h), "טלי") in x: m.Add(x[(_c, (_d, _h), "טלי")] == 1)
m.Add(sum(x[k] for k in x if k[2] in ("טלי", "ניר", "ליאת", "ענבל")) - len(_TALI_OLD) <= 41)   # 08.12: 41 - שעה לניר בג לייה   # 06.12: הוגדל מ-30 ל-40

# ---- תל"ן אחרי יפעת: יעל בחמישי - השעתיים שהיו לה + עוד שעתיים לכל היותר; חגית - רק בימים שהיא כבר בבית הספר + רביעי ----
_yt = [v for k, v in hf.items() if k[2] == "יעל" and k[1][0] == 4]
_yt += [x[(c, s2, 'תל"ן')] for c in CLASSES if "יעל" in TLN_PAIR.get(c, ()) for s2 in NONFRI if s2[0] == 4 and (c, s2, 'תל"ן') in x]
_yt += [alef_sub[("יעל", c, s2)] for c in ALEF for s2 in NONFRI if s2[0] == 4 and ("יעל", c, s2) in alef_sub]
m.Add(sum(_yt) <= 4)
for _k in [k for k in hf if k[2] == "חגית" and k[1][0] not in (0, 1, 2, 3)]: m.Add(hf[_k] == 0)

# ---- מרים: שיעור אחד עובר מחמישי לראשון (המנהל 06.12) - בחמישי עד 6 שעות, בראשון לפחות 3 (יסודי + חטיבה) ----
def _mir_day(_d):
    return [x[k] for k in x if k[2] == "מרים" and k[1][0] == _d] + [hx[k] for k in hx if k[3] == "מרים" and k[1][0] == _d]
m.Add(sum(_mir_day(4)) <= 6)
m.Add(sum(_mir_day(0)) >= 3)

# ---- לפחות שעתיים בכיתה (המנהל 06.12): מורה שנכנס/ת לכיתה שאינה כיתתו/ה - 0 או לפחות 2 שעות בשבוע ----
# חוץ מספורט (מכסה קבועה לכל כיתה), משחקי חשיבה (FIXED_LESSONS) ותל"ן.
_MIN2_SKIP = {"פאני", "חסן", 'תל"ן', "אופיר"} | {t for (t, _l) in FIXED_LESSONS.values()}
_nm2 = 0
for _c in CLASSES:
    for _t in sorted(allowed[_c]):
        if _t in _MIN2_SKIP or _t == HOMEROOM.get(_c) or (_t, _c) in _MIN2_EX: continue
        _v = [x[(_c, s2, _t)] for s2 in NONFRI if (_c, s2, _t) in x]
        if len(_v) < 2:
            for _vv in _v: m.Add(_vv == 0)
            continue
        _in = m.NewBoolVar(f"min2_{_t}_{_c}")
        m.Add(sum(_v) >= 2).OnlyEnforceIf(_in); m.Add(sum(_v) == 0).OnlyEnforceIf(_in.Not()); _nm2 += 1
print(f"לפחות שעתיים בכיתה: {_nm2} זוגות מורה-כיתה")

# ==== בדיקת עומק 06.12 (אושר ע"י המנהל): מעברים בתוך הבית + צבי + פאני/חסן (ראו deep_check/README.md) ====
# ---- צבי: עד 2 שעות רגילות ביסודי, רק בשעות שבהן הצטרף להילה (FIXED_FREE); לפחות שעתיים בכיתה (כולל משחקי חשיבה) ----
if FIXED_FREE.get("צבי"):
    m.Add(sum(x[k] for k in x if k[2]=="צבי" and (k[0],k[1]) not in FIXED_LESSONS)<=2)
    for _c in CLASSES:
        _v=[x[k] for k in x if k[2]=="צבי" and k[0]==_c and (k[0],k[1]) not in FIXED_LESSONS]
        if not _v or any(t2=="צבי" and c2==_c for (c2,s2),(t2,l2) in FIXED_LESSONS.items()): continue
        _in=m.NewBoolVar(f"zmin2_{_c}")
        m.Add(sum(_v)>=2).OnlyEnforceIf(_in); m.Add(sum(_v)==0).OnlyEnforceIf(_in.Not())
# ---- שרית: 14 שעות בכיתתה - קשיח ----
m.Add(_sh==0)
# ---- (רך, 07.12) אף מורה לא מלמד/ת פחות שעות מבגרסה הקודמת (baseline_J = הטיוטה, stab_from) - בלי שעות משרה לא מנוצלות ----
import json as _j9, io as _i9
_dr9=_j9.load(_i9.open("baseline_J.json",encoding="utf-8"))
_cnt9=collections.Counter(t for c in _dr9 for k,t in _dr9[c].items() if t and not k.startswith("5,"))
for _t9,_n9 in _cnt9.items():
    if _t9 in ('תל"ן',"טלי","ליאת","ניר","ענבל","צבי"): continue
    _v9=[x[k] for k in x if k[2]==_t9]
    if _v9:   # 07.12: רך (היה קשיח) - הטיוטה הקודמת נבנתה כשלייה הייתה בשני מקומות (מעגל + תנ"ך), ולכן אי אפשר לשמור את כל הספירות
        _lost9=m.NewIntVar(0,_n9,f"lost_{_t9}"); m.Add(sum(_v9)+_lost9>=_n9); EXTRA_OBJ.append(4000*_lost9)

# ---- אופיר (07.12, המנהל): שעה אחת בו אורנה ושעה אחת בו שרית (מגמת חדשנות - פטור מכלל השעתיים) ----
for _c in ("ו אורנה","ו שרית"):
    _v=[x[k] for k in x if k[2]=="אופיר" and k[0]==_c]
    if _v: m.Add(sum(_v)==1)

# ---- מחנך/ת פותח/ת את היום בכיתתו/ה (07.12, המנהל: "לנסות") - רך: קנס על כל יום עבודה שבו מישהו אחר בש1 ----
_OPEN_W = 6000   # שווה כ-6 תאים שזזים (STAB 1000)
for _c, _t in HOMEROOM.items():
    for _d in range(5):
        _k = (_c, (_d, 1), _t)
        if _k in x: EXTRA_OBJ.append(_OPEN_W * (1 - x[_k]))

# ---- מעגלי שיח (07.12, המנהל): כל מחנך/ת בקבוצה (שני ש3-4 או שלישי ש5-6), מותר להחליף קבוצה; גודל כל קבוצה 7-11 ----
pass   # 07.12: הקבוצות לא חייבות להיות שוות - 7 עד 11 בכל קבוצה (CIRCLE_SIZE)

# ---- ניר (07.12, המנהל): אותן שעות בכיתות המקבילות - ה דני = ה תניה, ו אורנה = ו שרית ----
for _p1, _p2 in ((("ה דני","ה תניה"), ("ו אורנה","ו שרית")) if NIR_PARALLEL else ()):
    m.Add(sum(x[k] for k in x if k[2]=="ניר" and k[0]==_p1) == sum(x[k] for k in x if k[2]=="ניר" and k[0]==_p2))

# ---- לייה / אורנה (07.12, המנהל): לייה שעתיים בג דליה ולא בו אורנה; אורנה בכיתתה ולא בג דליה ----
def _cnt(_t,_c): return sum(x[k] for k in x if k[2]==_t and k[0]==_c)
m.Add(_cnt("לייה","ו אורנה")==0); m.Add(_cnt("לייה","ג דליה")==LEAH_DALIA_HOURS); m.Add(_cnt("אורנה","ג דליה")==0)
# המנהל: אורנה רק בכיתתה; לייה רק בכיתתה ובג דליה
m.Add(sum(x[k] for k in x if k[2]=="אורנה" and k[0]!="ו אורנה")==0)
m.Add(sum(x[k] for k in x if k[2]=="לייה" and k[0] not in ("ג לייה","ג דליה"))==0)

# ==================== מפרט המנהל 08.12 - קשיח: ימים, סדירויות, ה+ו בלי שעה בודדת, תניה+אורנה, ענבל, יפעת. השאר "עדיף" ====================
import json as _jS, io as _iS
import os as _osS
# העוגן של כללי 08.12 ("כמו במפורסם", "הימים של אביטל"...) = המערכת עד חנוכה, שעליה נכתבו - קבוע (published/anchor_*),
# לא "מה שמפורסם עכשיו" (אחרי הפרסום אביטל כבר בלי שעות, ויפעת הייתה נשארת בלי ימי עבודה)
_pj, _ph = "published/anchor_J.json", "published/anchor_hat.json"
_PJ=_jS.load(_iS.open(_pj,encoding="utf-8")); _PH=_jS.load(_iS.open(_ph,encoding="utf-8"))
def _pcells(t): return {(c,(int(k[0]),int(k[2]))) for c in _PJ for k,v in _PJ[c].items() if v==t and not k.startswith("5,")}
def _pdays(t):
    d={int(k[0]) for c in _PJ for k,v in _PJ[c].items() if v==t}
    d|={int(k[0]) for c in _PH for k,v in _PH[c].items() if v and t in v.split(" – ")[-1].split(" + ")}
    return d
def _cls(t,c): return [x[k] for k in x if k[2]==t and k[0]==c]
# --- קשיח 1: ימי עבודה כמו במפורסם (חריגים: מורים חדשים/מגדילים; יפעת = הימים של אביטל) ---
_NEWT={"טלי","ניר","ענבל","ליאת","חגית","יעל","יפעת","צבי"}
for _t in {k[2] for k in x}|{k[3] for k in hx}:
    if _t in _NEWT or _t=='תל"ן': continue
    _dd=_pdays(_t)
    if not _dd: continue
    for _k in [k for k in x if k[2]==_t and k[1][0] not in _dd]: m.Add(x[_k]==0)
    for _k in [k for k in hx if k[3]==_t and k[1][0] not in _dd]: m.Add(hx[_k]==0)
for _k in [k for k in x if k[2]=="יפעת" and k[1][0] not in _pdays("אביטל")]: m.Add(x[_k]==0)
# --- קשיח 3: ה+ו - אין מורה לשעה אחת (חוץ מאופיר: שעה אחת בכל כיתת ו) ---
for _c in [c for c in CLASSES if c[0] in "הו"]:
    for _t in sorted(allowed[_c]):
        if _t in ("אופיר",'תל"ן') or _t==HOMEROOM.get(_c) or (_t,_c) in _MIN2_EX: continue
        _v=_cls(_t,_c)
        if not _v: continue
        _in=m.NewBoolVar(f"hv2_{_t}_{_c}"); m.Add(sum(_v)>=2).OnlyEnforceIf(_in); m.Add(sum(_v)==0).OnlyEnforceIf(_in.Not())
# --- קשיח 4: תניה ואורנה - המערכת שהייתה להן ---
for _t in ("תניה","אורנה"):
    _pc=_pcells(_t)
    for _k in [k for k in x if k[2]==_t]: m.Add(x[_k]==(1 if (_k[0],_k[1]) in _pc else 0))
# --- קשיח 5: ענבל - אין שעה 6 (מועדונית) ---
for _k in [k for k in x if k[2]=="ענבל" and k[1][1]>=6]: m.Add(x[_k]==0)
# --- קשיח 6: יפעת רק בב אביטל ---
for _k in [k for k in x if k[2]=="יפעת" and k[0] not in ("ב אביטל","ב יערה")]: m.Add(x[_k]==0)
m.Add(sum(_cls("יפעת","ב יערה"))<=2)   # 08.12: מותר ליפעת שעתיים בב יערה
# --- עדיף (קנסות) ---
_W=600
def _keep(t,w=_W):   # כמה שפחות שינוי מהמפורסם ביסודי
    _pc=_pcells(t)
    for _k in [k for k in x if k[2]==t]:
        EXTRA_OBJ.append(w*((1-x[_k]) if (_k[0],_k[1]) in _pc else x[_k]))
for _t in ("דני","תמיר","חסן","מרים"): _keep(_t)
_av={s for (c,s) in _pcells("אביטל") if c=="ב אביטל"}
EXTRA_OBJ += [_W*x[k] for k in x if k[2]=="יפעת" and k[1] not in _av]           # יפעת בשעות של אביטל
def _short(expr,n,w=_W,tag=""):
    _s=m.NewIntVar(0,max(n,0),f"sh_{tag}"); m.Add(expr+_s>=n); EXTRA_OBJ.append(w*_s)
EXTRA_OBJ += [_W*x[k] for k in x if k[2]=="צופיה" and k[0] not in ("א אנה","ג לייה","ג דליה","ג דניאל")]
_short(sum(_cls("צופיה","א אנה")),10,tag="zof")
_short(sum(_cls("טלי","א אנה")),6,tag="tali_a"); EXTRA_OBJ.append(_W*m.NewIntVar(0,0,"z0"))
_tx=m.NewIntVar(0,20,"tali_ov"); m.Add(sum(_cls("טלי","א אנה"))-_tx<=7); EXTRA_OBJ.append(_W*_tx)
EXTRA_OBJ += [_W*x[k] for k in x if k[2]=="טלי" and ((k[1][0]==1 and k[1][1]<2) or (k[1][0]==2 and k[1][1]<3))]   # טלי: מסגרת שני/שלישי
EXTRA_OBJ += [_W*x[k] for k in x if k[2]=="פנינה" and k[0]!="א פנינה"]
_short(sum(_cls("פנינה","א פנינה")),17,tag="pnina")
_short(sum(_cls("יערה","ב יערה")),sum(1 for (c,s) in _pcells("יערה") if c=="ב יערה"),tag="yaara")
# 08.12: דליה רשאית לצאת מכיתתה (בוטל הקנס)
_short(sum(_cls("דליה","ג דניאל")),6,tag="dalia_d")
_short(sum(_cls("מירי","ד מירי")),6,tag="miri_m"); _short(sum(_cls("מירי","ד אינס")),8,tag="miri_i")
_short(sum(_cls("אינס","ד מירי")),6,tag="ines_m"); _short(sum(_cls("אינס","ד אינס")),6,tag="ines_i")
EXTRA_OBJ += [300*x[k] for k in x if k[2]=="יערה" and k[0][0]=="ו"]
EXTRA_OBJ += [300*x[k] for k in x if k[2]=="אינס" and k[0][0] in "הו"]
print("מפרט 08.12: הוחל (קשיח + עדיף)")
# ---- 08.12: תמיר שעתיים בכל כיתת ו ----
for _c in ("ו אורנה","ו שרית"): m.Add(sum(_cls("תמיר",_c))==2)   # 08.12: שעתיים בכל כיתת ו
# ---- 08.12: שרית - לא יום שלם עם הכיתה בשני (עדיף עד 4 שעות שם ביום שני) ----
_sm=m.NewIntVar(0,6,"sarit_mon"); m.Add(sum(x[k] for k in x if k[2]=="שרית" and k[0]=="ו שרית" and k[1][0]==1)-_sm<=4); EXTRA_OBJ.append(1500*_sm)
