# שינויים של מערכת חנוכה 16.12 - סבב 2 (בקשות המנהל 16.12.2026). רץ מעל v1 (= המפורסם + שינויי המנהל על המקום).
# קשיח: בית א נעול לגמרי (גם התאים של ניר שם), ניר רק שלישי+חמישי בה-ו, מרים/אינס/מירי/דניאל כמבוקש.
import io as _io, json as _json, os as _os
_SK = set(_os.environ.get("XSKIP", "").split(","))   # אבחון: לדלג על קבוצות בקשות (1-6)
_V1 = _json.load(_io.open("baseline_J.json", encoding="utf-8"))
_HOUSE_A = ["א אנה", "א פנינה", "ב אביטל", "ב יערה", "ג לייה", "ג דליה", "ג דניאל"]
_N = 0; _open_a = []
# 1. בית א נעול לגמרי: כל תא נשאר כמו ב-v1, כולל ניר (ג לייה שני ש3, ג דליה חמישי ש3). שינוי בבית א רק באישור מפורש של המנהל (16.12)
if "1" not in _SK:
    for _k, _v in x.items():
        _c, (_d, _h), _t = _k
        if _c in _HOUSE_A and _V1[_c].get(f"{_d},{_h}") == _t:
            if _os.environ.get("ALOCK", "hard") == "hard": m.Add(_v == 1)
            else: EXTRA_OBJ.append(100000 * (1 - _v))   # אבחון: נעילה "כמעט קשיחה" - מראה אילו תאים חייבים לזוז
            _N += 1
if "1" not in _SK:   # שמירה: תא בבית א שאין לו משתנה = היה נעלם בשקט. עוצרים.
    _miss = [(c, k, t) for c in _HOUSE_A for k, t in _V1[c].items() if t and int(k[0]) < 5 and (c, (int(k[0]), int(k[2:])), t) not in x]
    if _miss: raise SystemExit(f"בית א: תאים שאי אפשר לנעול (המורה לא מותר/ת בכיתה): {_miss}")
if "1" not in _SK:   # בית א נעול גם בחצאי הכיתה (תל"ן חגית/הילית) ובחלוקת התל"ן בשכבת א - כמו ב-v1
    _TL = _json.load(_io.open("baseline_tln.json", encoding="utf-8"))
    for (_c, _s, _u), _v in hf.items():
        if _c in _HOUSE_A and _c not in _os.environ.get("XTLN_FREE", "").split(","):
            m.Add(_v == (1 if _TL.get(f"{_c}|{_s[0]},{_s[1]}", "").startswith(f'חצי תל"ן {_u} ') else 0))
    for (_sub, _c, _s), _v in alef_sub.items():
        _val = _TL.get(f"{_c}|{_s[0]},{_s[1]}", "")
        if _val and not _val.startswith("חצי"): m.Add(_v == (1 if _sub in _val.split(" + ") else 0))
print(f"בית א: {_N} תאים נעולים (+ חצאי כיתה ותל\"ן)")

def _cnt(t, c): return sum(v for k, v in x.items() if k[2] == t and k[0] == c)
_HB5 = ["ה דני", "ה תניה", "ו אורנה", "ו שרית"]
# 2. ניר: רק שלישי וחמישי (שלישי 1-4 מגמה), בשתי כיתות ה ושתי כיתות ו בלבד; לכל כיתה 1-2 שעות.
#    ביסודי יש לו 7 משבצות (שלישי 5-6, חמישי 1-5); חמישי ש3 תפוס בג דליה (בית א נעול) -> 6 בה-ו: שתי כיתות × 2 + שתיים × 1.
if "2" not in _SK:
    for _k, _v in x.items():
        if _k[2] == "ניר" and (_k[1][0] not in (2, 4) or _k[0] not in _HB5) and not (_k[0] in _HOUSE_A and _V1[_k[0]].get(f"{_k[1][0]},{_k[1][1]}") == "ניר"): m.Add(_v == 0)
if "2" not in _SK:
    for _c in _HB5: m.Add(_cnt("ניר", _c) >= 1); m.Add(_cnt("ניר", _c) <= 2)
if "2" not in _SK:
    m.Add(sum(_cnt("ניר", _c) for _c in _HB5) == 6)
# 3. מרים: שעה מה תניה עוברת לה דני (ערבית): 1 + 1. שאר הכיתות שלה בבית ב כמו היום
if "3" not in _SK:
    m.Add(_cnt("מרים", "ה דני") == 1); m.Add(_cnt("מרים", "ה תניה") == 1)
if "3" not in _SK:
    m.Add(_cnt("מרים", "ו אורנה") == 2); m.Add(_cnt("מרים", "ו שרית") == 2)
if "3" not in _SK:
    for _c in ["ד מירי", "ד אינס"]: m.Add(_cnt("מרים", _c) == 0)
# 4. אינס: לא בו שרית, שעה בה תניה, שעה בה דני, ד מירי כמו היום (8), כל השאר בכיתתה (7+3 = 10 בלי שישי)
if "4" not in _SK:
    m.Add(_cnt("אינס", "ו שרית") == 0); m.Add(_cnt("אינס", "ו אורנה") == 0)
if "4" not in _SK:
    m.Add(_cnt("אינס", "ה תניה") == 1); m.Add(_cnt("אינס", "ה דני") == 1)
if "4" not in _SK:
    m.Add(_cnt("אינס", "ד מירי") == 8); m.Add(_cnt("אינס", "ד אינס") == 10)
# 5. מירי: יוצאת מכיתה ו (היום היא רק בו אורנה, 2 שעות) ונכנסת לכיתתה: ד מירי 7+2 = 9 (בלי שישי); ד אינס כמו היום (9)
if "5" not in _SK:
    m.Add(_cnt("מירי", "ו אורנה") == 0); m.Add(_cnt("מירי", "ו שרית") == 0)
if "5" not in _SK:
    m.Add(_cnt("מירי", "ד מירי") == 9); m.Add(_cnt("מירי", "ד אינס") == 9)
if "5" not in _SK:
    for _c in ["ה דני", "ה תניה"]: m.Add(_cnt("מירי", _c) == 0)
# 6. דניאל: שעתיים בו שרית
if "6" not in _SK:
    m.Add(_cnt("דניאל", "ו שרית") == 2)
print("bayit_a_1612 סבב 2: בקשות המנהל (קשיח) הוחלו")
# אבחון: XFORCE="כיתה|יום,שעה|מורה;..." - לכפות תא, כדי לראות מה חוסם מילוי חור
for _f in filter(None, _os.environ.get("XFORCE", "").split(";")):
    _c, _dh, _t = _f.split("|"); _d, _h = map(int, _dh.split(","))
    if (_c, (_d, _h), _t) in x: m.Add(x[(_c, (_d, _h), _t)] == 1)
    else: print("XFORCE: אין משתנה", _f)
# אבחון: XCORE=1 - כל תאי v1 כהנחות; מדפיס את קבוצת התאים הסותרת ויוצא
if _os.environ.get("XCORE"):
    from ortools.sat.python import cp_model as _cp
    _lits = {}
    for _c in _V1:
        for _kk, _t in _V1[_c].items():
            if not _t: continue
            _d, _h = map(int, _kk.split(","))
            _key = (_c, (_d, _h), _t)
            if _key in x:
                _b = m.NewBoolVar(f"as_{len(_lits)}"); m.Add(x[_key] == 1).OnlyEnforceIf(_b); _lits[_b.Index()] = _key
            elif _d < 5: print("XCORE: אין משתנה (המורה לא מותר/ת שם):", _key)
    _act = set(_lits)
    for _it in range(15):
        m.ClearAssumptions(); m.AddAssumptions([m.GetBoolVarFromProtoIndex(i) for i in sorted(_act)])
        _sv = _cp.CpSolver(); _sv.parameters.max_time_in_seconds = 240; _sv.parameters.num_workers = 8
        _r = _sv.Solve(m); print("XCORE status", _it, _sv.StatusName(_r))
        if _r != _cp.INFEASIBLE: break
        for _i in _sv.SufficientAssumptionsForInfeasibility(): print("XCORE סותר:", _it, _lits.get(_i), file=open("/tmp/claude-0/s/891988468942/scratchpad/core.txt","a")); _act.discard(_i)
    import sys as _sy; _sy.exit(0)
# 7. (16.12, בקשת המנהל) מחוץ לבית א: כל החוסרים מרוכזים ביומיים, ולא יותר מחוסר אחד באותה שעה -
#    כדי שמורה אחד/ת יוכל/תוכל להיכנס לכל החוסרים. יומיים/שלושה בלתי אפשרי; 4 ימים = המינימום. XHOLEDAYS משנה
if "7" not in _SK:
    _HD = int(_os.environ.get("XHOLEDAYS", "5"))   # עם בית א נעול לגמרי (כולל חצאי כיתה): 2/3/4 ימים בלתי אפשרי (16.12). נשאר: אחד בכל שעה
    _dsel = {d: m.NewBoolVar(f"holeday{d}") for d in range(5)}
    m.Add(sum(_dsel.values()) <= _HD)
    for _d in filter(None, _os.environ.get("XHDAYS", "").split(",")): pass
    if _os.environ.get("XHDAYS"):
        _ok = {int(v) for v in _os.environ["XHDAYS"].split(",")}
        for _d in range(5):
            if _d not in _ok: m.Add(_dsel[_d] == 0)
    _byslot = {}
    for (_c, _s), _e in empty.items():
        if _c in _HOUSE_A: continue
        m.Add(_e <= _dsel[_s[0]])
        _byslot.setdefault(_s, []).append(_e)
    for _s, _es in _byslot.items(): m.Add(sum(_es) <= int(_os.environ.get("XPERSLOT", "1")))
    print(f"חוסרים: מרוכזים בעד {_HD} ימים, לכל היותר אחד בכל שעה")
# אבחון: XDAYCORE=1 - אילו ימים חייבים חוסר (הנחה "אין חוסר ביום d" לכל יום, מדפיס גרעין סותר)
if _os.environ.get("XDAYCORE") and "7" not in _SK:
    from ortools.sat.python import cp_model as _cp
    _out = open("/tmp/claude-0/s/891988468942/scratchpad/daycore.txt", "w")
    _nd = {d: m.NewBoolVar(f"nohole{d}") for d in range(5)}
    for d in range(5): m.Add(_dsel[d] == 0).OnlyEnforceIf(_nd[d])
    _act = set(range(5))
    for _it in range(5):
        m.ClearAssumptions(); m.AddAssumptions([_nd[d] for d in sorted(_act)])
        _sv = _cp.CpSolver(); _sv.parameters.max_time_in_seconds = 300; _sv.parameters.num_workers = 8
        _r = _sv.Solve(m); print("round", _it, _sv.StatusName(_r), file=_out, flush=True)
        if _r != _cp.INFEASIBLE: break
        _core = [d for d in range(5) if _nd[d].Index() in set(_sv.SufficientAssumptionsForInfeasibility())]
        print("core days", _core, file=_out, flush=True); _act -= set(_core)
    import sys as _sy; _sy.exit(0)
