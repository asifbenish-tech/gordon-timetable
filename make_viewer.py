# -*- coding: utf-8 -*-
"""מייצר viewer.html - צופה מערכות אינטראקטיבי מנתוני הפתרון."""
import io, json
from data2 import CLASSES, SLOTS, DAY_NAMES, DAY_HOURS, HOMEROOM, QUOTA, APP_ALIAS, LESSON_LABEL, PINAT_CHAI, PINAT_TEACHER
from hdata import HCLASSES, HSLOTS, HDAY, HHOME, NEED, GRADE, OVR, FRIDAY_H1, FRIDAY_COVER, JOINT, ELI_TUE_CLASS as _ETC0

try: _FULLN={k:v for k,v in json.load(io.open("names_map.json",encoding="utf-8")).items() if v}
except Exception: _FULLN={}
try: _ACCESS=json.load(io.open("access_map.json",encoding="utf-8"))
except Exception: _ACCESS={}
# לוח של הצעה: PROP_ACCESS="שם,שם" - רק תעודות הזהות של האנשים האלה נכנסות (שאר הגיבובים לא מוטבעים)
import os as _os0
if _os0.environ.get("PROP_ACCESS"):
    _allow={n.strip() for n in _os0.environ["PROP_ACCESS"].split(",") if n.strip()}
    _ACCESS={h:v for h,v in _ACCESS.items() if v.get("n") in _allow}
    print(f"הצעה: כניסה רק ל-{len(_ACCESS)} תעודות ({', '.join(sorted(_allow))})")
S   = json.load(io.open("sol_J.json",  encoding="utf-8"))
H   = json.load(io.open("sol_hat.json",encoding="utf-8"))
TLN = json.load(io.open("tln_map.json",encoding="utf-8"))
FIL = json.load(io.open("fills.json",  encoding="utf-8"))
SED = __import__('data2').load_sed()
try: DUTY = json.load(io.open("duty.json",encoding="utf-8"))
except Exception: DUTY = {}
try: CO = json.load(io.open("co_zofia3.json",encoding="utf-8"))
except Exception: CO = {}

from data2 import MAG_ROLES as _MR, MAG_EXT as _ME   # מגמות - מקור אחד ב-data2
MAGROLES={f"{d},{h}":v for (d,h),v in _MR.items()}
EXT={f"{d},{h}":v for (d,h),v in _ME.items()}
MAGT={k:" · ".join(f"{t} {r}" for t,r in v)+(" · "+EXT[k] if k in EXT else "") for k,v in MAGROLES.items()}
CM={"שני":1,"שלישי":2}
from data2 import NIHUL, REGS, UNAVAIL2, UNAVAIL_NOTE   # ישיבת מרכזי בית חינוך - מקור אחד

def away_map(hr):
    out={}
    for day in ("שני","שלישי"):
        if hr in SED.get("קבוצת "+day,[]):
            for h in SED["מעגלי שיח "+day]: out[f"{CM[day]},{h}"]="מפגשה (מעגלי שיח)"
    if hr in NIHUL:
        for h in SED["ישיבת ניהול שלישי"]: out[f"2,{h}"]="ישיבת מרכזי בית חינוך"
    return out

def _home_busy(hr, c, d, h):
    """האם מחנך/ת הכיתה תפוס/ה במקום אחר באותה שעה? מחזיר את הסיבה, או None.
       בלי הבדיקה הזו תא של חוסר הציג את המחנך/ת ככיסוי גם כשהיא מלמדת
       כיתה אחרת באותו רגע - כלומר שיבץ אותה בשתי כיתות בו-זמנית."""
    for c2 in CLASSES:
        if c2 != c and S[c2].get(f"{d},{h}") == hr: return c2
    for c2 in HCLASSES:
        v = H[c2].get(f"{d},{h}") or ""
        if hr in v.split(" – ")[-1].split(" + "): return c2   # 'שרית + חסן' = שניהם תפוסים
    a = away_map(hr).get(f"{d},{h}")
    if a: return a
    # יום חופש / שעה חסומה / בחופשה: המחנך/ת לא בבית הספר - אין "כיסוי זמני" (צופיה הוצגה בחמישי)
    from data2 import DAYS_OFF2 as _DO2, ABSENT as _AB2, tcons_blocked as _tcb, UNAVAIL2 as _UN2
    if hr in _AB2: return "חופשה"
    from data2 import EVENTS2 as _EV2
    if (d, h) in _EV2.get(hr, []): return "הדרכה/ישיבה"
    for _tk, _tv in TLN.items():                      # מחנך/ת שהיא גם מורת תל"ן (יפעת)
        if _tk.endswith(f"|{d},{h}") and hr in _tv.replace('חצי תל"ן ', "").split(" · ")[0].split(" + "): return 'תל"ן ב' + _tk.split("|")[0]
    if DAY_NAMES[d] in _DO2.get(hr, []): return f"יום החופש ({DAY_NAMES[d]})"
    if _tcb(hr, d, h) or (isinstance(_UN2.get(hr), list) and (d, h) in _UN2[hr]): return "שעה חסומה"
    return None

# הצעה עם החלפה ישירה (subst.py): תאים בלי מורה ותאים שבהם המורה שנכנס/ה אינו/ה פנוי/ה
try: FLAGS = json.load(io.open("_flags.json", encoding="utf-8"))
except Exception: FLAGS = {}
# שם שיעור שנקבע בהחלפה ישירה (subst.py "set" עם label, או "" כשהמורה הקבוע/ה יצא/ה) - גובר על LESSON_LABEL
try: _LABELS = json.load(io.open("_labels.json", encoding="utf-8"))
except Exception: _LABELS = {}
def _lesson_label(c, d, h):
    k = f"{c}|{d},{h}"
    return _LABELS[k] if k in _LABELS else LESSON_LABEL.get((c, (d, h)))
elem={}
for c in CLASSES:
    cells={}
    for (d,h) in SLOTS:
        k=f"{d},{h}"; t=S[c][k]; cell={"t":t}
        if t=='תל"ן' and f"{c}|{k}" in TLN: cell["t"]='תל"ן · '+TLN[f"{c}|{k}"]; cell["k"]="tln"
        elif t=='תל"ן': cell["k"]="tln"
        elif not t:
            _bz=_home_busy(HOMEROOM[c],c,d,h)
            if _bz: cell["t"]="חסר מורה"; cell["s"]=f"{HOMEROOM[c]} ב{_bz}"; cell["k"]="hole"
            else:   cell["t"]=HOMEROOM[c]; cell["s"]="מחנך/ת הכיתה - זמני"; cell["k"]="hole"
        elif f"{c}|{k}" in FIL: cell["k"]="fill"
        if t==HOMEROOM[c]: cell["k"]="home"
        if t and _lesson_label(c,d,h): cell["s"]=_lesson_label(c,d,h)
        _tk=f"{c}|{k}"
        if t and t!='תל"ן' and _tk in TLN and TLN[_tk].startswith("חצי"):
            _tu=TLN[_tk].split('חצי תל"ן ')[1].split(" · ")[0]
            cell["co"]='½ הכיתה בתל"ן · '+_tu
            cell["k"]="half"
        # פינת חי: המורה שכבר בכיתה נשאר/ת בתא, ומצטרפים המקצוע ואבי
        if (c,(d,h)) in PINAT_CHAI and cell.get("t"):
            cell["s"] = "פינת חי"
            # לא לדרוס סימון קיים בתא (חצי כיתה בתל"ן וכד') - להוסיף אליו
            _pco = "+ " + PINAT_TEACHER
            cell["co"] = (cell["co"] + " · " + _pco) if cell.get("co") else _pco
        _fl = FLAGS.get(c, {}).get(k)
        if t == "חסר מורה": cell["t"] = "חסר מורה"; cell["k"] = "hole"; cell["s"] = (_fl or {}).get("msg", "")
        elif _fl and _fl["kind"] == "conflict": cell["flag"] = _fl["msg"]
        cells[k]=cell
    _ED={"ה דני":3,"ה תניה":0,"ו אורנה":2,"ו שרית":1}
    if c in _ED:
        _kk=f"{_ED[c]},4"
        if _kk in cells:
            cells[_kk]["co"]="סידור חדר אוכל 🍽"
    for k,v in away_map(HOMEROOM[c]).items():
        if k in cells and cells[k].get("k")!="hole": cells[k]["away"]=v
    if c=="א אנה":
        for key in CO:
            d,h=key.split("|")[1].split(","); kk=f"{d},{h}"
            if key.startswith("anna") and kk in cells: cells[kk]["co"]="+ צופיה"
    if c=="א פנינה":
        for key in CO:
            d,h=key.split("|")[1].split(","); kk=f"{d},{h}"
            if key.startswith("pnina") and kk in cells: cells[kk]["co"]="+ צופיה"
    _plan=[]
    _actual={}
    for (d,h) in SLOTS:
        t=S[c][f"{d},{h}"]
        if t and t!='תל"ן': _actual[t]=_actual.get(t,0)+1
    _planned={t:q[c] for t,q in QUOTA.items() if c in q}
    # שם כשובר-שוויון: בלי זה הסדר משתנה בין ריצות ויוצר הבדל מדומה בקובץ
    for t in sorted(set(_planned)|set(_actual), key=lambda z:(-(_planned.get(z,0)), z)):
        _plan.append({"n":t,"want":_planned.get(t,0),"got":_actual.get(t,0)})
    _full=sum(1 for (d,h) in SLOTS if S[c][f"{d},{h}"]=='תל"ן')
    _halfs=sum(1 for (d,h) in SLOTS if TLN.get(f"{c}|{d},{h}","").startswith("חצי"))
    _plan.append({"n":'תל"ן (לכל תלמיד/ה)',"want":2,"got":_full+_halfs//2})
    elem[c]={"home":HOMEROOM[c],"cells":cells,"hours":DAY_HOURS,"plan":_plan}

try: GJ=json.load(io.open("galit_erez.json",encoding="utf-8"))
except Exception: GJ={}
try: ZH=json.load(io.open("zvi_hila.json",encoding="utf-8"))
except Exception: ZH={}
jun={}
for c in HCLASSES:
    cells={}
    for (d,h) in HSLOTS:
        k=f"{d},{h}"; v=H[c][k]; cell={}
        if not v: cell={"t":"","k":"off"}
        else:
            subj,t=(v.split(" – ")+[""])[:2]
            if subj=="מגמות": cell={"t":"מגמות","s":MAGT.get(k,""),"k":"mag"}
            elif subj=="שירה בציבור": cell={"t":"שירה בציבור","s":"כל החטיבה","k":"mag"}
            elif subj=="שעת גיבוש": cell={"t":"שעת גיבוש","s":"שתי כיתות ט יחד","k":"mag"}   # כרגע לא בשימוש - ראו "ליווי"
            elif subj=="ליווי":                      # שישי ש1 זמני: עוד אין שעת גיבוש (FRIDAY_H1 ב-hdata)
                # התצוגה בלבד - בפתרון היא נשארת "ליווי" ואינה נספרת בתוכנית.
                _sh=(FRIDAY_H1.get(c) or {}).get("show")
                cell={"t":_sh,"s":t} if _sh else {"t":t}
                if _sh and t==HHOME[c]: cell["k"]="home"
            elif t=="שרית + חסן": cell={"t":subj,"s":"שרית + חסן (שכבתי)","k":"pe"}
            elif t=="חסר מורה": cell={"t":subj,"s":"חסר מורה","k":"hole"}
            elif d==5 and c in FRIDAY_COVER and t==FRIDAY_COVER[c]["teacher"] and subj!="שירה בציבור":
                _sh=FRIDAY_COVER[c].get("show")          # המלווה בשישי: עם מקצוע (show) או רק נוכחות
                cell={"t":_sh,"s":t} if _sh else {"t":t}
            else:
                cell={"t":subj,"s":t}
                if t==HHOME[c]: cell["k"]="home"
        if f"{c}|{k}" in GJ: cell["co"]="+ גלית"
        if f"{c}|{k}" in ZH: cell["co"]="+ צבי"
        for _j in JOINT:                              # שיעור משותף (hdata.JOINT)
            if c in _j["classes"] and (d,h)==(_j["day"],_j["hour"]) and cell.get("t")==_j["subject"]: cell["co"]=_j.get("label","שיעור משותף")
        if h==8 and cell.get("t") and "co" not in cell: cell["co"]="שעה שמינית"
        cells[k]=cell
    for _h5 in _ETC0:                             # hdata.ELI_TUE_CLASS: אלי בכיתתו בשעות המפגשה (החלטת המנהל 09.12)
        if c=="ז אלי" and f"2,{_h5}" in cells and cells[f"2,{_h5}"].get("s")=="אלי":
            cells[f"2,{_h5}"]["co"]="פעם בשלושה שבועות אלי במפגשה - מחליף בכיתה"
    dd=DUTY.get(c)
    if dd:
        for _d2,_dn2 in enumerate(DAY_NAMES):
            if _dn2==dd and f"{_d2},5" in cells:
                cells[f"{_d2},5"]["co"]="סידור חדר אוכל 🍽"
    _plan=[]
    _cnt={}; _mis={}
    for (d,h) in HSLOTS:
        v=H[c][f"{d},{h}"]
        if not v: continue
        sj=v.split(" – ")[0]; t=(v.split(" – ")+[""])[1]
        _cnt[sj]=_cnt.get(sj,0)+1
        if t=="חסר מורה": _mis[sj]=_mis.get(sj,0)+1
    g=GRADE[c]
    for sj,per in NEED.items():
        if per[g]==0: continue
        # OVR הוא מקור האמת לחריגי התוכנית (כמו ב-engine וב-checks). בלי זה
        # הטבלה הציגה "חסר/עודף" מדומה - למשל חינוך 2 מול 3 בט אסיף.
        _plan.append({"n":sj,"want":OVR.get((c,sj),per[g]),"got":_cnt.get(sj,0),"miss":_mis.get(sj,0)})
    jun[c]={"home":HHOME[c],"cells":cells,"hours":HDAY,"duty":dd,"plan":_plan}

teachers={}
def add_t(t,side,d,h,label):
    teachers.setdefault(t,[]).append([side,d,h,label])
# כשכיתה מתפצלת או מלמדים בה שניים - כל מורה רואה במערכת שלו עם מי
def _half_tln(c,d,h):        # מורת התל"ן שלוקחת חצי כיתה בתא הזה, אם יש
    v=TLN.get(f"{c}|{d},{h}","")
    return v.split('חצי תל"ן ')[1].split(" · ")[0] if v.startswith("חצי") else None
for c in CLASSES:
    for (d,h) in SLOTS:
        t=S[c][f"{d},{h}"]
        if t and t!='תל"ן':
            _u=_half_tln(c,d,h)
            _lb=_lesson_label(c,d,h)
            add_t(t,"יסודי",d,h,f"{c} · חצי כיתה עם {_u}" if _u else (f"{c} · {_lb}" if _lb else c))
for k,v in TLN.items():
    c,sl=k.split("|"); d,h=map(int,sl.split(","))
    if v.startswith("חצי"):
        _u=v.split('חצי תל"ן ')[1].split(" · ")[0]
        _with=S[c].get(f"{d},{h}") or HOMEROOM[c]
        add_t(_u,"תל\"ן",d,h,f"{c} · חצי כיתה עם {_with}")
    else:
        _pair=v.split(" + ")
        for sub in _pair:
            _oth=[z for z in _pair if z!=sub]
            add_t(sub,"תל\"ן",d,h,f"{c} · עם {' · '.join(_oth)}" if _oth else c)
for c in HCLASSES:
    for (d,h) in HSLOTS:
        v=H[c][f"{d},{h}"]
        if not v: continue
        subj,t=(v.split(" – ")+[""])[:2]
        if t and t not in ("מגמות","חסר מורה","שכבת ט יחד"):   # שירה בציבור/גיבוש כן נספרים למי שמלווה בפועל
            if t=="שרית + חסן":
                add_t("שרית","חטיבה",d,h,f"{c} · {subj}"); add_t("חסן","חטיבה",d,h,f"{c} · {subj}")
            else:
                _cov=(d==5 and c in FRIDAY_COVER and t==FRIDAY_COVER[c]["teacher"] and subj!="שירה בציבור")
                _lbl = c if (subj=="ליווי" or (_cov and not FRIDAY_COVER[c].get("show"))) else f"{c} · {subj}"
                add_t(t,"חטיבה",d,h,_lbl)

# צופיה מצטרפת לשיעור (לא מחליפה) - שתי המורות רואות זו את זו במערכת
for _ck,_cls,_home in (("anna","א אנה","אנה"),("pnina","א פנינה","פנינה")):
    for _key in CO:
        if not _key.startswith(_ck): continue
        _d4,_h4=map(int,_key.split("|")[1].split(","))
        add_t("צופיה","יסודי",_d4,_h4,f"{_cls} · עם {_home}")
        for _ev in teachers.get(_home,[]):      # להוסיף לתווית הקיימת, לא לשכפל שעה
            if _ev[1]==_d4 and _ev[2]==_h4 and _ev[3]==_cls: _ev[3]=f"{_cls} · עם צופיה"
# ---------- מגמות: שעות המורים המובילים ----------
# GJ ו-ZH נכתבים כקבצים נפרדים ולכן יכולים להתיישן מול sol_hat - ואז נצייר
# מורה בכיתה שבה הוא בכלל לא נמצא. checks.py חוסם את זה בצינור; כאן מזהירים
# גם כשמריצים make_viewer לבד. (גלית הופיעה ככה בט תמיר ובז נעמי יחד.)
# האם המורה מלמד/ת בחטיבה בשעה הזו. חייב לפצל על " + ": שיעור חנ"ג שכבתי
# נרשם "חינוך גופני – שרית + חסן", וחיפוש endswith על השם לבדו מפספס את
# שניהם ומציג אותם כפנויים. (הבאג הופיע כך בראשון ש4 אצל שרית.)
def _in_hat(t, d, h):
    if h > HDAY[d]: return False
    for cc in HCLASSES:
        v = H[cc][f"{d},{h}"] or ""
        if " – " in v and t in v.split(" – ")[1].split(" + "): return True
    return False

def _elsewhere(t,d,h):
    out=[cc for cc in HCLASSES if h<=HDAY[d] and " – " in (H[cc][f"{d},{h}"] or "")
         and t in (H[cc][f"{d},{h}"] or "").split(" – ")[1].split(" + ")]
    return out+[cc for cc in CLASSES if h<=DAY_HOURS[d] and S[cc][f"{d},{h}"]==t]
for k2 in GJ:
    c2,sl=k2.split("|"); d2,h2=map(int,sl.split(","))
    _w=[x for x in _elsewhere("גלית",d2,h2) if x!=c2]
    if _w: print(f'אזהרה: galit_erez.json אומר גלית ב{c2} {DAY_NAMES[d2]} ש{h2}, אבל היא ב{" + ".join(_w)}')
    add_t("גלית","חטיבה",d2,h2,c2+" · אנגלית (עם ארז)")
for (_pc,(_pd,_ph)) in sorted(PINAT_CHAI, key=lambda z:(z[1],z[0])):
    add_t(PINAT_TEACHER,"יסודי",_pd,_ph,f"{_pc} · פינת חי")
for k3 in ZH:
    c3,sl3=k3.split("|"); d3,h3=map(int,sl3.split(","))
    _w=[x for x in _elsewhere("צבי",d3,h3) if x!=c3]
    if _w: print(f'אזהרה: zvi_hila.json אומר צבי ב{c3} {DAY_NAMES[d3]} ש{h3}, אבל הוא ב{" + ".join(_w)}')
    add_t("צבי","חטיבה",d3,h3,c3+" · מתמטיקה (עם הילה)")
# ---------- מחויבויות שאינן הוראה: מעגלים, ניהול, הדרכות, ישיבות ----------
_CM2={"שני":1,"שלישי":2}
from hdata import ELI_TUE_CLASS as _ETC   # אלי בכיתתו בשעות האלה של מפגשת שלישי (זמני) - לא להציג אותו בשני מקומות
for _day in ("שני","שלישי"):
    for _t in SED.get("קבוצת "+_day,[]):
        for _h in SED["מעגלי שיח "+_day]:
            _lbl="מפגשה (מעגלי שיח)"
            if _t=="אלי" and _day=="שלישי" and _h in _ETC: _lbl="מפגשה (פעם בשלושה שבועות - מחליף בכיתה)"
            add_t(_t,"סדירות",_CM2[_day],_h,_lbl)
for _t in NIHUL:
    for _h in SED.get("ישיבת ניהול שלישי",[3,4]):
        add_t(_t,"סדירות",2,_h,"ישיבת מרכזי בית חינוך")
# סדירויות: data2.REGS (מקור אחד). "teach" נספרת כשעת הוראה ביסודי; אסיפת צוות ("*") - בסוף, לכל המורים
for _r in REGS:
    if _r.get("hide") or _r["who"]=="*": continue
    for _t in _r["who"]:
        for _h in _r["hours"]:
            add_t(_t,"יסודי" if _r["kind"]=="teach" else "סדירות",_r["day"],_h,_r["name"])
for _t,_lbl in UNAVAIL_NOTE.items():   # אילוץ אישי עם הסבר (למשל "מתחילה ב-10:00")
    for (_d,_h) in UNAVAIL2.get(_t,[]): add_t(_t,"סדירות",_d,_h,_lbl)
for k,lst in MAGROLES.items():
    d,h=map(int,k.split(","))
    for t,role in lst:
        _oth=[f"{z} ({r})" for z,r in lst if z!=t]
        add_t(t,"מגמות",d,h,"מגמת "+role+(" · במקביל: "+" · ".join(_oth) if _oth else ""))
for _r in [r for r in REGS if r["who"]=="*"]:   # אסיפת צוות - כל המורים
    for _t in list(teachers):
        for _h in _r["hours"]: add_t(_t,"סדירות",_r["day"],_h,_r["name"])

# ---------- לוח סדירויות: מתי כל מחויבות ומי משתתף ----------
_cmt={}
_KINDS=("הדרכ","מפגשה","ישיב","אסיפ","פגיש")   # "פגיש" - פגישות הנהלה ופגישות אישיות
for _t,_evs in teachers.items():
    for _side,_d,_h,_lbl in _evs:
        if _side=="סדירות" and any(_k in _lbl for _k in _KINDS):
            _cmt.setdefault((_d,_h,_lbl),[]).append(_t)
_ALLN=sum(1 for t in teachers)
commit=[]
for (_d,_h,_lbl),_ps in sorted(_cmt.items()):
    _ps=sorted(set(_ps))
    commit.append({"d":_d,"h":_h,"n":_lbl,"p":("כל המורים" if len(_ps)>=20 else " · ".join(_ps))})

# ---------- ניצול שעות מול מכסה ----------
# QUOTA_FILE ב-data2.py - מקור אחד גם ל-util.py, שהחזיק עותק שהתיישן
from data2 import QUOTA_FILE
util=[]
for t,q in sorted(QUOTA_FILE.items(), key=lambda kv:-kv[1]):
    ev=teachers.get(t,[])
    ye=sum(1 for e in ev if e[0]=="יסודי"); ch=sum(1 for e in ev if e[0]=="חטיבה")
    tl=sum(1 for e in ev if e[0]=='תל"ן'); mg=sum(1 for e in ev if e[0]=="מגמות")
    tot=ye+ch+tl+mg
    util.append({"t":t,"ye":ye,"ch":ch,"tl":tl,"mg":mg,"tot":tot,"q":q,"left":q-tot})

# ---------- חוסרים + פתרונות ----------
gapl=[]
# ---- מי פנוי לכל חוסר: חישוב מועמדים אמיתי ----
from data2 import DAYS_OFF2, UNAVAIL2, EVENTS2, MAGAMA, tcons_blocked, tcons_text, FIXED_ONLY, FIXED_DAYS
try: from data2 import HATIVA2
except Exception: HATIVA2={}
from hdata import HOFF as _HOFF, HEV as _HEV, PE_BLOCKS as _PEB_ALL
_CM={"שני":1,"שלישי":2}
# מורי היסודי שנבדקים כמועמדים לחוסר. המכסה נלקחת מ-QUOTA_FILE - מקור אחד,
# אחרת עדכון מכסה מזיז את התצוגה ולא את רשימת המועמדים (מרים 23 מול 25).
from data2 import ABSENT as _ABS, ELEM_POOL as _EPOOL
_QF={t:QUOTA_FILE[t] for t in (
 "מרים","צופיה","טלי","לי-אור","שחר","דניאל","דני","אינס","מירי","אנה","פנינה",
 "אביטל","יערה","לייה","דליה","תניה","אורנה","סימה","פאני","חסן","שרית")
 if t in QUOTA_FILE and t not in _ABS}                      # נעדרים לא מועמדים לכיסוי
from data2 import COVER_EXTRA as _CX
_QF.update({t:QUOTA_FILE[t] for t in _CX if t in QUOTA_FILE and t not in _ABS})   # מורים חדשים (הצעה) - data2.COVER_EXTRA
# ניצול בפועל מתוך util (יסודי+חטיבה+תל"ן+מגמות), לא רק היסודי. קודם חסן
# הופיע כמועמד עם "16 שעות פנויות" בזמן שהוא בפועל 26/26.
_load={u["t"]:u["tot"] for u in util}
# מפת התפוסות מתוך teachers - אותו מקור שממנו נבנית כל מערכת בלוח. כך
# "מי פנוי" תמיד מסכים עם מה שרואים: שיעור, חנ"ג שכבתי, מגמה, תל"ן,
# הצטרפות לשיעור של מורה אחר/ת, הדרכה או ישיבה - הכל נספר כתפוס.
# קודם נבדקו רק הכיתות, ולכן שרית הופיעה כפנויה בראשון ש4 בזמן שלימדה
# חנ"ג שכבתי בח גלית, וצופיה כפנויה בשעות שבהן היא מצטרפת לאנה ולפנינה.
_BUSY={}
for _bt,_bevs in teachers.items():
    for _bs,_bd,_bh,_bl in _bevs: _BUSY.setdefault((_bd,_bh),set()).add(_bt)
def _free_for(d,h):
    out=[]
    for t,q in _QF.items():
        if _load.get(t,0)>=q: continue
        if t in FIXED_ONLY: continue                 # רק שיעורים קבועים ביסודי
        off=list(DAYS_OFF2.get(t) or [])
        if t=="טלי" and DAY_NAMES[d] not in ("שני","שלישי"): continue
        if t=="שחר" and DAY_NAMES[d] not in ("שני","שלישי","רביעי"): continue
        if DAY_NAMES[d] in off: continue
        if (d,h) in (UNAVAIL2.get(t,[])+EVENTS2.get(t,[])+_HEV.get(t,[])): continue
        if tcons_blocked(t,d,h,DAY_HOURS[d]): continue
        if t in MAGAMA.get((d,h),[]): continue
        if t in _BUSY.get((d,h),()): continue
        bad=False
        for day in ("שני","שלישי"):
            if t in SED.get("קבוצת "+day,[]) and _CM[day]==d and h in SED["מעגלי שיח "+day]: bad=True
        if t in NIHUL and d==2 and h in SED["ישיבת ניהול שלישי"]: bad=True
        if t in ("שרית","חסן") and h in _PEB_ALL.get(d,()): bad=True   # ספורט שכבתי חטיבה (PE_BLOCKS)
        if not bad: out.append({"t":t,"left":q-_load.get(t,0)})
    out.sort(key=lambda z:-z["left"])
    return out[:6]
def _free_ext(d,h,exclude=()):
    """פנויים בזמן אך במכסה מלאה - אופציית הגדלת משרה"""
    out=[]
    for t,q in _QF.items():
        if t in exclude or _load.get(t,0)<q: continue
        if t in FIXED_ONLY: continue                 # רק שיעורים קבועים ביסודי
        off=list(DAYS_OFF2.get(t) or [])
        if t=="טלי" and DAY_NAMES[d] not in ("שני","שלישי"): continue
        if t=="שחר" and DAY_NAMES[d] not in ("שני","שלישי","רביעי"): continue
        if DAY_NAMES[d] in off: continue
        if (d,h) in (UNAVAIL2.get(t,[])+EVENTS2.get(t,[])+_HEV.get(t,[])): continue
        if tcons_blocked(t,d,h,DAY_HOURS[d]): continue
        if t in MAGAMA.get((d,h),[]): continue
        if t in _BUSY.get((d,h),()): continue
        bad=False
        for day in ("שני","שלישי"):
            if t in SED.get("קבוצת "+day,[]) and _CM[day]==d and h in SED["מעגלי שיח "+day]: bad=True
        if t in NIHUL and d==2 and h in SED["ישיבת ניהול שלישי"]: bad=True
        if t in ("שרית","חסן") and h in _PEB_ALL.get(d,()): bad=True   # ספורט שכבתי חטיבה (PE_BLOCKS)
        if not bad: out.append({"t":t,"left":0,"ext":1})
    return out[:5]
def _why(c,d,h):
    hr=HOMEROOM.get(c)
    if not hr: return ""
    if DAY_NAMES[d] in (DAYS_OFF2.get(hr) or []): return f"{hr} (מחנך/ת) בחופש ביום {DAY_NAMES[d]}"
    for day in ("שני","שלישי"):
        if hr in SED.get("קבוצת "+day,[]) and _CM[day]==d and h in SED["מעגלי שיח "+day]:
            return f"{hr} (מחנך/ת) במפגשה (מעגל שיח)"
    if hr in ["לייה","שרית","יערה","צופיה","אסיף","אלי"] and d==2 and h in SED["ישיבת ניהול שלישי"]:
        return f"{hr} (מחנך/ת) בישיבת מרכזי בית חינוך"
    if hr in MAGAMA.get((d,h),[]): return f"{hr} (מחנך/ת) מוביל/ה מגמה"
    return f"{hr} (מחנך/ת) מלמד/ת כיתה אחרת"
for c in CLASSES:
    for (d,h) in SLOTS:
        if not S[c][f"{d},{h}"]:
            _c1=_free_for(d,h)
            gapl.append({"c":c,"d":DAY_NAMES[d],"h":h,"lvl":"elem",
                         "why":_why(c,d,h),"cand":_c1+_free_ext(d,h,[z["t"] for z in _c1])})
for c in HCLASSES:
    for (d,h) in HSLOTS:
        v=H[c][f"{d},{h}"]
        if v and "חסר מורה" in v:
            gapl.append({"c":c,"d":DAY_NAMES[d],"h":h,"lvl":"jun",
                         "subj":v.split(" – ")[0],
                         "why":("אסיף (מחנך) בחופש בשישי" if c=="ט אסיף" and d==5
                                else "אין מורה זמין למקצוע בשעה זו"),
                         "cand":_free_for(d,h)+_free_ext(d,h)})
SOLUTIONS=[
 {"t":"להחזיר מורה חטיבה אחד ליסודי","d":"אלי או גלית לבדם כיסו 9 שעות כשהורשו. הכי אפקטיבי — מורה אחד סוגר את רוב החוסרים.","i":"גבוהה"},
 {"t":"לשחרר את שחר ממגבלת השעה האחרונה","d":"היא לא משובצת בשעה אחרונה של אף יום. ביטול המגבלה סוגר מיידית את החוסרים בשעה 6 בשלישי.","i":"גבוהה"},
 {"t":"להזיז את יום החופש של דליה","d":"ג׳ דליה חסרה מורה בכמה שעות בחמישי — דליה בחופש והמורים הפנויים תפוסים. יום חופש אחר פותר את כולם.","i":"בינונית"},
 {"t":"להוריד לשרית מגמה בשלישי","d":"שרית נותנת 10 שעות שבועיות לחטיבה ולמגמות, ולכן ו׳ שרית נשארת חשופה. שחרור משעתיים מגמה מחזיר אותה לכיתה.","i":"בינונית"},
 {"t":"להעלות את לי-אור ל-10 שעות בפועל","d":"אישרת להעלות אותה מ-8 ל-10. יש לה מקום פנוי במכסה.","i":"נמוכה"},
 {"t":"להוציא את גלית ממעגל השיח בשלישי","d":"ח׳ גלית מסיימת שלישי בשעה 4 בלבד. בשעות 5-6 גלית עצמה במעגל שיח ושאר מורי ח׳ בחופש.","i":"נקודתית"},
]
# ---- מפת "מי פנוי" לכל משבצת בשבוע, לשימוש התצוגה (לחיצה על תא) ----
# אותם כללים בדיוק כמו ברשימת המועמדים לחוסר - רק בלי הקיצוץ ל-6/5 הראשונים.
SLOTFREE={}
for _fd in range(6):
    for _fh in range(1,max(max(DAY_HOURS),max(HDAY))+1):
        if _fh>max(DAY_HOURS[_fd],HDAY[_fd]): continue
        _fr=_free_for(_fd,_fh)
        _fx=_free_ext(_fd,_fh,exclude=[z["t"] for z in _fr])
        SLOTFREE[f"{_fd},{_fh}"]={"free":_fr,"full":[z["t"] for z in _fx]}
        # שומר נגד נסיגה: מי שמוצג כפנוי חייב להיות פנוי באמת
        for _z in [z["t"] for z in _fr]+[z["t"] for z in _fx]:
            assert _z not in _BUSY.get((_fd,_fh),()), \
                f'"מי פנוי" טועה: {_z} מוצג/ת כפנוי/ה ב{DAY_NAMES[_fd]} ש{_fh} אבל תפוס/ה'

# ---- שעות פנויות לכל מורה (כולל מורי החטיבה, שאינם ב-_QF) ----
# משבצת נחשבת פנויה אם: אין למורה אירוע בה, אינה ביום חופש, ואינה חסומה
# באילוץ קבוע/סדירות/מגמה. בלי זה מורי חטיבה נראו כאילו אין להם שעה פנויה.
def _blocked(t,d,h):
    if DAY_NAMES[d] in (DAYS_OFF2.get(t) or []): return True
    if DAY_NAMES[d] in _HOFF.get(t,[]): return True
    if t in FIXED_ONLY and DAY_NAMES[d] not in FIXED_DAYS[t] and d<5: return True   # ביסודי רק בימי השיעורים הקבועים
    if (d,h) in (UNAVAIL2.get(t,[])+EVENTS2.get(t,[])+_HEV.get(t,[])): return True
    if tcons_blocked(t,d,h,DAY_HOURS[d] if d<len(DAY_HOURS) else None): return True
    if t in MAGAMA.get((d,h),[]): return True
    for _dy in ("שני","שלישי"):
        if t in SED.get("קבוצת "+_dy,[]) and _CM[_dy]==d and h in SED["מעגלי שיח "+_dy]: return True
    if t in NIHUL and d==2 and h in SED.get("ישיבת ניהול שלישי",[]): return True
    return False
TFREE={}
for _t in teachers:
    if _t in ("מגמות","חסר מורה","שכבת ט יחד","שרית + חסן"): continue
    _busy={f"{e[1]},{e[2]}" for e in teachers[_t]}
    # שעה 7 קיימת רק בחטיבה - למורה שמלמד/ת רק ביסודי אין משמעות להציע אותה
    _sides={e[0] for e in teachers[_t]}
    _jun = "חטיבה" in _sides
    _elem = ("יסודי" in _sides) or ('תל"ן' in _sides)
    _sl=[]
    for _d in range(6):
        _mx = max(DAY_HOURS[_d] if _elem else 0, HDAY[_d] if _jun else 0) or DAY_HOURS[_d]
        for _h in range(1,max(max(DAY_HOURS),max(HDAY))+1):
            if _h>_mx: continue
            if f"{_d},{_h}" in _busy or _blocked(_t,_d,_h): continue
            _sl.append(f"{_d},{_h}")
    TFREE[_t]=_sl

# ---------- אילוצי מערכת ----------
import rules as _R
# כללי יסוד - החלקים שנגזרים מנתונים נכתבים מהנתונים עצמם (טקסט ידני התיישן: ספורט 1-3,
# "תנ"ך ז ללא מורה", שוויון יומי, גיבוש בשישי). הטקסט החופשי - רק מה שאין לו נתון.
from hdata import PE_BLOCKS as _PEB, FRIDAY_H1 as _FH1, FRIDAY_COVER as _FC, MAG_H as _MAGH
_DS="אבגדהו"
_wk_e=" ".join(f"{_DS[d]}{n}" for d,n in enumerate(DAY_HOURS))
_wk_h=" ".join(f"{_DS[d]}{n}" for d,n in enumerate(HDAY))
_fri=[]
for _c9,_f in _FH1.items(): _fri.append(f"{_c9} ש1: {(_f.get('show') or 'ליווי')} עם {_f['teacher']}")
for _c9,_f in _FC.items(): _fri.append(f"{_c9}: {_f['teacher']} נכנס ב-{_f['miss']} שעות (במקום המחנך)")
SYS_CORE=[
 ("מבנה השבוע",f"יסודי: {_wk_e}. חטיבה: {_wk_h} (ז+ח בשלישי ו-ט בחמישי מסתיימים בש5, יום המגמות)."),
 ("יום המגמות","ז+ח בשלישי, ט בחמישי: מגמות ש1-4, שיעור חינוך עם המחנך בש5, ובזה מסתיים היום. מי מלווה כל מגמה - בלשונית \"לוח סדירויות\"."),
 ("שישי ביסודי","המחנך/ת בלבד עם הכיתה (א אנה: צופיה)."),
 ("שירה בציבור","כל החטיבה בשישי ש2, אצל המחנך ונספרת לו."),
 ("מפגשה (מעגלי שיח) - שני "+"-".join(map(str,SED["מעגלי שיח שני"][::len(SED["מעגלי שיח שני"])-1])),"עם: "+", ".join(SED["קבוצת שני"])+"."),
 ("מפגשה (מעגלי שיח) - שלישי "+"-".join(map(str,SED["מעגלי שיח שלישי"][::len(SED["מעגלי שיח שלישי"])-1])),"עם: "+", ".join(SED["קבוצת שלישי"])+"."),
 ("ישיבת מרכזי בית חינוך","שלישי "+"-".join(map(str,SED["ישיבת ניהול שלישי"][::len(SED["ישיבת ניהול שלישי"])-1]))+": "+", ".join(NIHUL)+"."),
 ("אסיפת צוות","ראשון 6-7: כל המורים."),
 ("חינוך גופני שכבתי","חטיבה: "+" ו".join(f"{DAY_NAMES[d]} {min(h)}-{max(h)}" for d,h in sorted(_PEB.items()))+", שרית+חסן, שעה לכל שכבה."),
 ("חווה חקלאית","כיתות ג בשני 1-2 עם המחנכות."),
 ("סידור חדר אוכל - חטיבה","כל כיתת חטיבה פעם בשבוע בש5 עם המחנך, כל כיתה ביום אחר."),
 ("סידור חדר אוכל - ה+ו","משמרת ראשונה, שעה 4 עם המחנך/ת: ה דני-רביעי, ה תניה-ראשון, ו אורנה-שלישי, ו שרית-שני. בנוסף, כל שבוע כיתה אחרת נכנסת בחמישי (רוטציה חודשית)."),
 ("שוויון מקבילות","כיתות מקבילות באותה שכבה לומדות אותו סך שעות שבועי (לא חייבות לסיים יחד בכל יום)."),
 ("חלונות","אין חלונות באמצע יום - שחרור רק בסוף היום."),
 ("תל\"ן","שעתיים בכל כיתה; יעל, חגית, יפעת והילית מלמדות תל\"ן ומעט מגמה בלבד."),
 ("שישי בשכבת ט","; ".join(_fri)+"."),
 ("חוסרים ביסודי","במשבצות ללא מורה מחנך/ת הכיתה נכנס/ת בינתיים - שיבוץ זמני עד לסגירת החוסר."),
]
SYS_RULES=[("["+r["id"]+"] "+r["name"]+("" if r["active"] else " — כבוי"),r["desc"]) for r in _R.RULES]
SYS_RULES+= [("— כללי היסוד של המנוע —","הכללים הבאים מובנים במנוע (engine.py). שינוי שלהם דורש עריכת קוד:")]+SYS_CORE
# ---- כללי היסוד של היסודי (קבועים בתוך engine.py) - כדי שהמנהל יראה את כולם ויוכל לבקש לשנות ----
from data2 import (HOME_MIN as _HM, ELEM_POOL as _EP, MAXDAYS as _MD, ELEM_PINS as _PINS, NIHUL as _NH,
                   INES_SCI_PAIR as _ISP, DAYCAP_EXC as _DCX, FARM_CLASSES as _FC, ABSENT as _ABX)
from data import FIXED_LESSONS as _FXL, TLN_PAIR as _TP
def _pool_txt():
    out=[]
    for t,(cap,cls) in sorted(_EP.items()):
        if t in _ABX: continue
        cl="כל הכיתות" if cls=="*" else (", ".join(cls) if isinstance(cls,list) else "שכבות "+cls)
        out.append(f"{t} עד {cap} ({cl})")
    return " · ".join(out)
ELEM_CORE=[
 ("שישי","בכל כיתה רק המחנך/ת (4 שעות). ה דני ↔ ה תניה: דני ותניה מתחלפים בשישי ש3."),
 ("ספורט (פאני, חסן)","מספר השעות בכל כיתה קבוע בדיוק; לכל היותר שיעור ספורט אחד ביום לכיתה. שרית וחסן לא ביסודי בשעות הספורט של החטיבה."),
 ("מורים צפים (בלי מכסה קבועה לכיתה)",_pool_txt()+"."),
 ("משרות","אף מורה לא עובר/ת את המשרה (MAXQ2) פחות השעות בחטיבה; ימי עבודה מקסימליים: "+", ".join(f"{t} {n}" for t,n in sorted(_MD.items()) if t not in _ABX)+"."),
 ("מכסות לכיתה","לכל מורה יעד שעות בכל כיתה (QUOTA). סטייה מהיעד אפשרית אבל עולה בקנס; מורה צף/ה בכיתה בלי יעד - קנס קטן לכל שעה."),
 ("רצף בכיתה","מורה שאינו המחנך/ת: לא יותר משעתיים רצוף באותה כיתה. מורה עם מכסה קטנה: תקרה יומית בכיתה (חריגים: "+", ".join(f"{t} ב{c} עד {n}" for (c,t),n in _DCX.items())+")."),
 ("מחנכים",("מינימום שעות בכיתה: "+", ".join(f"{c} {n}" for c,n in _HM.items())+". " if _HM else "")+"דני: 11 בכיתתו + 9 בה תניה. תניה: 11 בכיתתה + 6 בה דני. אורנה: עדיפות לכמה שיותר שעות בכיתתה."),
 ("דניאל","לכל היותר שעתיים בכל כיתת ו."),
 ("מרים (סטאז' עברית)","לפחות 13 שעות ביסודי, מתוכן לפחות 6 בא-ג; עד 5 שעות יסודי ביום (בשלישי עד 4)."),
 ("כיתות ו","תמיר: בדיוק שעתיים בכל כיתת ו; אסיף: אפס; אלי: בדיוק שעתיים מתמטיקה בכל כיתת ו; אופיר: רק בשלישי."),
 ("שיעורים קבועים","משחקי חשיבה (צבי) - בדיוק במשבצות: "+", ".join(f"{c} {DAY_NAMES[d]} ש{h}" for (c,(d,h)) in _FXL)+"; צבי לא מלמד ביסודי בשום שעה אחרת."),
 ("נעילות של המנהל","ELEM_PINS: "+", ".join(f"{t} ב{c} {DAY_NAMES[d]} ש{h}" for c,(d,h),t in _PINS)+". ועוד, בתוך המנוע: דניאל בה דני שני ש2, מרים בג דניאל שני ש2, אינס בו שרית חמישי ש3, אינס בד אינס ראשון ש2+ש4, מרים בו שרית ראשון ש4, מירי בד אינס שלישי ש1, מירי בא אנה ראשון ש2 (הדרכת שפה)."),
 ("אינס - מדעים","זוג שעות רצוף בכל אחת מ: "+", ".join(_ISP)+" (לא בשלישי)."),
 ("סידור חדר אוכל ה+ו","המחנך/ת בכיתה בשעה 4: ה דני רביעי, ה תניה ראשון, ו אורנה שלישי, ו שרית שני."),
 ("מפגשה וישיבות","מפגשה בשני ש3-4 / בשלישי ש5-6 לפי קבוצות (בשני ש1-2 אין - חווה חקלאית). ישיבת מרכזי בית חינוך בשלישי: "+", ".join(_NH)+". מי שבמגמה בשלישי לא בקבוצת שלישי."),
 ("חווה חקלאית","עדיפות שמחנכות ג ("+", ".join(_FC)+") יהיו עם הכיתה בשני ש1-2."),
 ("תל\"ן","בכל כיתה שעתיים לכל תלמיד: שעה מלאה (שתי מורות, כל אחת עם חצי) או שעה חצויה (מורה אחת עם חצי, החצי השני עם מורה הכיתה). זוגות: "+"; ".join(f"{c}: {' + '.join(p)}" for c,p in _TP.items())+". מכסת כל מורת תל\"ן קבועה. ה תניה - תל\"ן בשני; כיתות של יעל - שעתיים מלאות ברצף; בד אינס החצאים ברצף ועם אינס."),
 ("חוסרים","כל שעה בלי מורה עולה ביוקר (הכי יקר במודל), ועוד קנס על כיתה עם יותר מחוסר אחד."),
 ("יציבות","כל תא שמשתנה מול המערכת המפורסמת עולה קנס קטן - כך רק מה שהכרחי זז."),
]
SYS_RULES+= [("— כללי היסוד של היסודי —","קבועים במנוע. כל אחד מהם אפשר לשנות - אמרו לקלוד מה לשנות:")]+ELEM_CORE
# חוקים מיוחדים של ההצעה/המערכת שבעבודה (proposal.json, שדה rules_doc)
# החלטות המערכת המפורסמת (published/rules_doc.json) - מוצגות בלשונית האילוצים בכל לוח (גם בהצעות שיוצאות ממנה)
if _os0.environ.get("PUBLISHED_LAYER","1")!="0" and _os0.path.exists("published/rules_doc.json"):
    _prd=json.load(io.open("published/rules_doc.json",encoding="utf-8"))
    if _prd: SYS_RULES+= [("— החלטות המערכת המפורסמת —","מה שנקבע בבקשות המנהל למערכת שמתפרסמת עכשיו:")]+[(r[0],r[1]) for r in _prd if isinstance(r,(list,tuple)) and len(r)>=2]
if _os0.environ.get("PROP_RULES"):
    SYS_RULES+= [("— חוקים מיוחדים למערכת הזו —","נקבעו בבקשות המנהל עבור המערכת הזו בלבד:")]+[(r[0],r[1]) for r in json.loads(_os0.environ["PROP_RULES"])]
SYS_RULES.insert(0,("איך משנים חוק?","כל חוק מדיניות מופיע עם מזהה בסוגריים. כדי לכבות, לשנות או למחוק - אמרו לקלוד את המזהה (למשל: \"תכבה את thursday_67\") והשינוי ייכנס בריצה הבאה. החוקים שמורים בקובץ rules.py."))
# ---------- אילוצי מורים ----------
from data2 import DAYS_OFF2 as _DO
from hdata import HOFF as _HO
from data2 import TEACH_DESC as _TEACH_SUBJ   # תיאור 'מה מלמד/ת' - מקור אחד ב-data2
# ---- מיפוי לאפליקציה (school-gordon): כיתות ומורים -> המזהים באתר ----
def _build_app_map():
    try:
        AC = json.load(io.open("app_data/v10_2026-2027_classes.json", encoding="utf-8"))["value"]
        AT = json.load(io.open("app_data/v10_2026-2027_teachers.json", encoding="utf-8"))["value"]
    except Exception:
        return {"classes": {}, "teachers": {}}
    alias = {v: k for k, v in APP_ALIAS.items()}   # שם בפותר -> שם באפליקציה
    cmap = {}
    for c in list(HOMEROOM) + list(HHOME.keys()):
        grade, home = c.split(" ", 1)
        first = alias.get(home, home).split()[0]
        for ac in AC:
            if ac.get("grade") == grade and (ac.get("name") or "").split()[0] == first:
                cmap[c] = {"app_id": ac["id"], "app_name": ac.get("name"), "grade": grade}
                break
    tmap = {}
    # ממוין: איטרציה על set משנה סדר בין ריצות ויוצרת הבדל מדומה בקובץ
    for t in sorted(set(list(HOMEROOM.values()) + list(HHOME.values())) | set(teachers)):
        first = alias.get(t, t)
        for at in AT:
            if (at.get("name") or "").strip().split()[0:1] == [first]:
                tmap[t] = {"app_id": at["id"],
                           "full_name": " ".join(((at.get("name") or "") + " " + (at.get("lastName") or "")).split())}
                break
    return {"classes": cmap, "teachers": tmap}
APP_MAP = _build_app_map()
# app_data/ (מקומי, לא בגיט) חסר בסביבה זו -> המיפוי האחרון שנבנה ממנו (app_map_cache.json, כבר
# מפורסם ב-timetable.json). בלי זה בנייה בלי app_data מוחקת את המזהים שהאפליקציה קוראת.
if APP_MAP["classes"] or APP_MAP["teachers"]:
    io.open("app_map_cache.json","w",encoding="utf-8").write(json.dumps(APP_MAP,ensure_ascii=False,indent=1,sort_keys=True))
else:
    try: APP_MAP = json.load(io.open("app_map_cache.json",encoding="utf-8")); print("app_map: מהמטמון (אין app_data)")
    except Exception: print("אזהרה: אין app_data ואין app_map_cache.json - מזהי האפליקציה ריקים")

def _now():   # שעון ישראל, כדי שחותמת העדכון תהיה מובנת
    import datetime
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo("Asia/Jerusalem"))
    except Exception:
        return datetime.datetime.utcnow()+datetime.timedelta(hours=3)

TR=[]
for t,subj in _TEACH_SUBJ.items():
    off=_DO.get(t) or _HO.get(t) or []
    ev=teachers.get(t,[])
    _tc=tcons_text(t)                       # אילוצי TCONS (data2) - אותו מקור כמו המנוע
    if _tc: subj=subj+" · "+_tc
    TR.append({"t":t,"off":", ".join(off) if off else "—","subj":subj,"n":len(ev)})
_HOUSES={"A":{"name":"בית א","kind":"elem","classes":[c for c in CLASSES if c[0] in "אבג"]},
         "B":{"name":"בית ב","kind":"elem","classes":[c for c in CLASSES if c[0] in "דהו"]},
         "C":{"name":"בית ג","kind":"jun","classes":list(HCLASSES)}}
_HT={}
for _hk,_hv in _HOUSES.items():
    _cset=set(_hv["classes"]); _ts=set()
    for _t2,_evs in teachers.items():
        for _side,_d3,_h3,_lbl in _evs:
            _cls=_lbl.split(" · ")[0] if _side=="חטיבה" else _lbl
            if _side in ("יסודי","חטיבה",'תל"ן') and _cls in _cset: _ts.add(_t2); break
    _HT[_hk]=sorted(_ts)
# ---- אילוצי מורים למסך העריכה (הנהלה): מה שמופיע כאן הוא מה שהמנוע מקבל ----
from data2 import TCONS as _TC, MAXDAYS as _MD, QUOTA as _EQ
from hdata import CAP as _HCAP, HEV as _HEV2
_cons={}
for _t in sorted(set(_EQ)|set(_HCAP)|set(_TC)|set(_DO)|set(_HO)):
    if _t in ('תל"ן',"מגמות","חסר מורה","שרית + חסן","מדעים חיצוני"): continue
    _in_e=_t in _EQ or _t in _DO; _in_j=_t in _HCAP or _t in _HO
    _ev={}
    for (_d,_h) in EVENTS2.get(_t,[]): _ev[f"{_d},{_h}"]="סדירות"
    for (_d,_h) in _HEV2.get(_t,[]): _ev[f"{_d},{_h}"]=_ev.get(f"{_d},{_h}","ישיבה/הדרכה")
    for (_d,_h),_ts in MAGAMA.items():
        if _t in _ts: _ev[f"{_d},{_h}"]="מגמות"
    _cons[_t]={"side":"both" if (_in_e and _in_j) else ("jun" if _in_j else "elem"),
               "off_elem":list(_DO.get(_t) or []),"off_jun":list(_HO.get(_t) or []),
               "events":_ev,"unavail":[f"{_d},{_h}" for (_d,_h) in UNAVAIL2.get(_t,[])],
               "tcons":{k:(v if not isinstance(v,dict) else {str(a):b for a,b in v.items()}) for k,v in _TC.get(_t,{}).items()},
               "maxdays":_MD.get(_t)}
data={"cons":_cons,"rules":SYS_RULES,"trules":TR,"util":util,"gaps":gapl,"slotfree":SLOTFREE,"tfree":TFREE,"sol":SOLUTIONS,"elem":elem,"jun":jun,"teachers":{k:sorted(v,key=lambda z:(z[1],z[2])) for k,v in sorted(teachers.items())},"commit":commit,
      "days":DAY_NAMES,"legend_sed":{k:v for k,v in SED.items() if "קבוצת" not in k},
      "full_names":_FULLN,"access":_ACCESS,"houses":_HOUSES,"house_teachers":_HT,"app_map":APP_MAP,
      "built":_now().strftime("%d.%m.%Y %H:%M")}
# שם המערכת המפורסמת (published/meta.json) - בכותרת הלוח, בבורר הגרסאות, ב-timetable.json ובאפליקציות
try: TT_NAME=json.load(io.open("published/meta.json",encoding="utf-8")).get("name","")
except Exception: TT_NAME=""
if TT_NAME and not _os0.environ.get("PROP_BASE"): data["tt_name"]=TT_NAME
# ניהול משתמשים חי (users_admin/Code.gs) - רק בלוח המפורסם; לוח הצעה נשאר עם הרשימה המוטבעת
from site_config import USERS_API, USERS_OWNER
if USERS_API and not _os0.environ.get("PROP_BASE") and not _os0.environ.get("PROP_ACCESS"):
    data["users_api"] = USERS_API; data["users_owner"] = USERS_OWNER
    try:
        from site_config import HUB_WHO as _HW   # כניסה דרך ניהול הצוות - רק בלוח המפורסם (לוחות הצעה - הרשימה המוטבעת בלבד)
        if _HW: data["hub_who"] = _HW
        from site_config import DRAFTS_INDEX as _DI   # בורר טיוטות להנהלה - רק בלוח המפורסם
        if _DI: data["drafts_index"] = _DI
    except ImportError: pass

# ---- לוח של הצעה (propose.py): PROP_BASE=<viewer.html מפורסם> [PROP_MID=<הצעת ביניים>] ----
# מוסיף DATA.diff/DATA.tdiff: תא -> {"was": מה שהיה, "src": ""|"y"} (y = שונה רק בהצעה
# הנוכחית ביחס להצעת הביניים), ו-DATA.prop לכותרת ולסרט. הלוח הרגיל לא מושפע.
import os as _os, re as _re
def _load_data(path):
    _s=io.open(path,encoding="utf-8").read()
    return json.loads(_re.search(r"^const DATA=(\{.*\});?$",_s,_re.M).group(1))
def _txt(c): return (c["t"]+((" – "+c["s"]) if c.get("s") else "")) if c and c.get("t") else ""
def _tmap(T):
    r={}
    for t,ev in T.items():
        for side,d,h,lbl in ev:
            if side=="סדירות": continue
            r.setdefault(t,{}).setdefault(f"{d},{h}",[]).append(lbl)
    return {t:{k:" · ".join(sorted(v)) for k,v in kv.items()} for t,kv in r.items()}
if _os.environ.get("PROP_BASE"):
    _B=_load_data(_os.environ["PROP_BASE"]); _M=_load_data(_os.environ["PROP_MID"]) if _os.environ.get("PROP_MID") else None
    _diff={}
    for _side in ("elem","jun"):
        for _cls,_info in data[_side].items():
            for _key,_c in _info["cells"].items():
                _new=_txt(_c); _old=_txt(_B.get(_side,{}).get(_cls,{}).get("cells",{}).get(_key))
                if _new==_old: continue
                _src=""
                if _M is not None:
                    _oldm=_txt(_M.get(_side,{}).get(_cls,{}).get("cells",{}).get(_key))
                    if _new!=_oldm: _src="y"; _old=_oldm
                _diff.setdefault(_cls,{})[_key]={"was":_old or "—","src":_src}
    _TD,_TB=_tmap(data["teachers"]),_tmap(_B["teachers"]); _TM=_tmap(_M["teachers"]) if _M else None
    _tdiff={}
    for _t in set(_TD)|set(_TB):
        for _key in set(_TD.get(_t,{}))|set(_TB.get(_t,{})):
            _new=_TD.get(_t,{}).get(_key,""); _old=_TB.get(_t,{}).get(_key,"")
            if _new==_old: continue
            _src=""
            if _TM is not None:
                _oldm=_TM.get(_t,{}).get(_key,"")
                if _new!=_oldm: _src="y"; _old=_oldm
            _tdiff.setdefault(_t,{})[_key]={"was":_old or "—","src":_src}
    # התנגשויות (subst.py): גם במערכת האישית של המורה - כתום במקום ירוק, עם הסיבה
    for _cls,_m in FLAGS.items():
        for _key,_f in _m.items():
            if _f.get("kind")!="conflict": continue
            _c=data["elem"].get(_cls,{}).get("cells",{}).get(_key,{})
            _who={_c.get("t","")}
            if _c.get("k")=="tln": _who|=set(_c.get("t","").split(" · ")[-1].split(" + "))
            for _t in _who & set(data["teachers"]):
                if _t in _f["msg"]: _tdiff.setdefault(_t,{}).setdefault(_key,{})["bad"]=_f["msg"]
    data["diff"]=_diff; data["tdiff"]=_tdiff
    data["prop"]={"title":_os.environ.get("PROP_TITLE",""),"banner":_os.environ.get("PROP_BANNER","הצעה")}
    # בחירת גרסה בלוח: המערכת המפורסמת מוטבעת כאן כדי שאפשר יהיה לעבור אליה ובחזרה (בלי סימוני שינוי)
    _SWAP=["built","commit","cons","elem","gaps","house_teachers","jun","rules","slotfree","teachers","tfree","trules","util","sol","full_names"]
    data["alt"]={k:_B[k] for k in _SWAP if k in _B}
    data["versions"]=[{"id":"cur","name":(_os.environ.get("PROP_TITLE") or "הגרסה בעבודה")+" (בעבודה)"},
                      {"id":"alt","name":_os.environ.get("PROP_BASE_NAME") or (TT_NAME+" (המפורסמת)" if TT_NAME else "המערכת המפורסמת")}]
    print(f"הצעה: {sum(len(v) for v in _diff.values())} תאים שונים ב-{len(_diff)} כיתות, {len(_tdiff)} מורים")

# ---- גיליון "מערכות מורים" באקסל - מאותו DATA.teachers שהלוח מציג ----
def _teachers_sheet(xlsx="מערכות שעות.xlsx"):
    import os
    if not os.path.exists(xlsx): return
    from openpyxl import load_workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.comments import Comment
    wb=load_workbook(xlsx)
    if "מערכות מורים" in wb.sheetnames: wb.remove(wb["מערכות מורים"])
    ws=wb.create_sheet("מערכות מורים", min(len(wb.sheetnames), max(0,wb.sheetnames.index("ניצול שעות") if "ניצול שעות" in wb.sheetnames else len(wb.sheetnames))))
    ws.sheet_view.rightToLeft=True
    _HF=Font(bold=True); _CEN=Alignment(horizontal="center",vertical="center",wrap_text=True)
    _BO=Border(*[Side(style="thin",color="BBBBBB")]*4); _HDR=PatternFill("solid",fgColor="DDEBF7")
    _SED=PatternFill("solid",fgColor="F2F2F2"); _CHG=PatternFill("solid",fgColor="FFF2A8")
    ws["A1"]="מערכות שעות לכל מורה (יסודי + חטיבה + תל\"ן + מגמות + סדירויות)"; ws["A1"].font=Font(bold=True,size=14)
    _maxh=max(max(DAY_HOURS),max(HDAY)); _r=3
    _util={u["t"]:u for u in util}
    for t in sorted(data["teachers"], key=lambda z:_FULLN.get(z,z)):
        if t in ("מגמות","חסר מורה","שרית + חסן","שכבת ט יחד"): continue
        per={}; sed_only={}
        for side,d,h,lbl in data["teachers"][t]:
            k=(d,h); txt=("◦ "+lbl) if side=="סדירות" else (lbl+("" if side=="יסודי" else f" ({side})"))
            per[k]=(per[k]+" · " if k in per else "")+txt; sed_only[k]=sed_only.get(k,True) and side=="סדירות"
        u=_util.get(t); n=sum(1 for k,v in sed_only.items() if not v)
        ws.cell(row=_r,column=1,value=_FULLN.get(t,t)).font=Font(bold=True,size=12)
        ws.cell(row=_r,column=2,value=(f"משובץ {u['tot']} מתוך {u['q']} שעות" if u else f"{n} שעות בשבוע"))
        for i,dn in enumerate(DAY_NAMES):
            c=ws.cell(row=_r+1,column=2+i,value=dn); c.fill=_HDR; c.font=_HF; c.alignment=_CEN; c.border=_BO
        tdf=(data.get("tdiff") or {}).get(t,{})
        for h in range(1,_maxh+1):
            ws.cell(row=_r+1+h,column=1,value=h).font=_HF
            for d in range(6):
                c=ws.cell(row=_r+1+h,column=2+d,value=per.get((d,h),"")); c.alignment=_CEN; c.border=_BO
                if per.get((d,h)) and sed_only.get((d,h)): c.fill=_SED
                if f"{d},{h}" in tdf:
                    _q=tdf[f"{d},{h}"]; c.fill=_CHG; c.comment=Comment(("היה: "+_q["was"] if "was" in _q else "")+(("\n⚠ "+_q["bad"]) if _q.get("bad") else ""),"הצעה")
        # מתחת למערכת: כמה שעות בכל כיתה (ובחטיבה - גם לפי מקצוע)
        import collections as _co
        _bycls=_co.Counter(); _bysub=_co.defaultdict(_co.Counter); _other=_co.Counter()
        for side,d,h,lbl in data["teachers"][t]:
            if side=="סדירות": continue
            if side=="חטיבה" and " · " in lbl:
                _c,_sj=lbl.split(" · ",1); _bycls[_c]+=1; _bysub[_c][_sj.split(" · ")[0]]+=1
            elif side in ("יסודי",'תל"ן'):
                _c=lbl.split(" · ")[0]; _bycls[_c]+=1
                if side=='תל"ן': _bysub[_c]['תל"ן']+=1
            else: _other[side if side!="מגמות" else "מגמות"]+=1
        _rr=_r+_maxh+2
        ws.cell(row=_rr,column=1,value="שעות לפי כיתה:").font=_HF
        _lines=[f"{_c}: {_n}"+((" ("+", ".join(f"{sj} {k}" for sj,k in _bysub[_c].most_common())+")") if _bysub.get(_c) else "") for _c,_n in sorted(_bycls.items(),key=lambda z:(-z[1],z[0]))]
        _lines+=[f"{_k}: {_n}" for _k,_n in _other.items()]
        _lines.append(f"סה\"כ: {sum(_bycls.values())+sum(_other.values())}")
        for _i,_ln in enumerate(_lines):
            c=ws.cell(row=_rr+_i,column=2,value=_ln); c.alignment=Alignment(horizontal="right")
        _r=_rr+len(_lines)+2
    ws.column_dimensions["A"].width=14
    for d in range(6): ws.column_dimensions[chr(ord("B")+d)].width=30
    # ---- גיליון "חוסרים": אותם חוסרים שהלוח מציג (לשונית "חוסרים"), עם סיבה ומועמדים ----
    if "חוסרים" in wb.sheetnames: wb.remove(wb["חוסרים"])
    _pos=wb.sheetnames.index("מגמות חטיבה") if "מגמות חטיבה" in wb.sheetnames else len(wb.sheetnames)
    wg=wb.create_sheet("חוסרים",_pos); wg.sheet_view.rightToLeft=True
    _g=data["gaps"]
    wg["A1"]=f"משבצות ללא מורה: {len(_g)}"; wg["A1"].font=Font(bold=True,size=14)
    for i,hh in enumerate(["כיתה","יום","שעה","למה","מי פנוי/ה (מועמדים)"]):
        c=wg.cell(row=3,column=1+i,value=hh); c.fill=_HDR; c.font=_HF; c.border=_BO
    for ri,g in enumerate(_g):
        cand=", ".join(x["t"]+(" (מעבר למכסה)" if x.get("ext") else "") for x in g.get("cand",[])) or "אין"
        _why=g.get("why","")
        if "מפגשה" in _why or "מעגל שיח" in _why:   # המפגשה פעם בשלושה שבועות - בשאר השבועות המחנך/ת נכנס/ת
            _why+=" - פעם בשלושה שבועות; בשאר השבועות המחנך/ת נכנס/ת (זמני)"
        for ci,v in enumerate([g["c"],g["d"],g["h"],_why,cand]):
            c=wg.cell(row=4+ri,column=1+ci,value=v); c.border=_BO; c.alignment=Alignment(horizontal="right",wrap_text=True)
    for col,w in zip("ABCDE",(12,10,6,50,40)): wg.column_dimensions[col].width=w
    wb.save(xlsx); print(f"אקסל: גיליונות מערכות מורים וחוסרים עודכנו ({xlsx})")
html = io.open("viewer_template.html", encoding="utf-8").read()
html = html.replace("/*__DATA__*/", "const DATA="+json.dumps(data,ensure_ascii=False)+";")
io.open("viewer.html","w",encoding="utf-8").write(html)
try: _teachers_sheet()
except Exception as _e: print("אקסל: גיליון מערכות מורים לא נכתב:", _e)
# index.html - הפניה עם חותמת גרסה שנקבעת בזמן הריצה (Date.now).
# קודם החותמת הוטבעה כאן בזמן הבנייה, ולכן דפדפן ששמר את index.html
# במטמון המשיך להפנות לגרסה הישנה - וזו בדיוק הסיבה שמורה יכול היה
# לראות מערכת לא מעודכנת. עכשיו התוכן של index.html קבוע (אפשר
# לשמור אותו במטמון בלי נזק) והכתובת של הלוח ייחודית בכל כניסה.
_v = _now().strftime("%Y%m%d%H%M")
io.open("index.html", "w", encoding="utf-8").write(
 '<!doctype html>\n<html lang="he" dir="rtl">\n<head>\n<meta charset="utf-8">\n'
 '<title>\u05dc\u05d5\u05d7 \u05d2\u05d5\u05e8\u05d3\u05d5\u05df</title>\n'
 '<script>location.replace("viewer.html?v=" + Date.now());</script>\n'
 '<noscript><meta http-equiv="refresh" content="0; url=viewer.html?v=' + _v + '"></noscript>\n'
 '</head>\n<body>\n<p style="font-family:sans-serif;text-align:center;margin-top:3rem">\n'
 '\u05de\u05e2\u05d1\u05d9\u05e8 \u05dc\u05dc\u05d5\u05d7 \u05d4\u05de\u05e2\u05e8\u05db\u05d5\u05ea\u2026 '
 '<a href="viewer.html?v=' + _v + '">\u05dc\u05d7\u05e6\u05d5 \u05db\u05d0\u05df \u05d0\u05dd '
 '\u05dc\u05d0 \u05d4\u05d5\u05e2\u05d1\u05e8\u05ea\u05dd</a>\n</p>\n'
 '</body>\n</html>\n')
print("viewer.html נוצר,", len(html)//1024, "KB | index.html v="+_v)
