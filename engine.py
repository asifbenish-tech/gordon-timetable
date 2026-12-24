# -*- coding: utf-8 -*-
# ============================================================
#  engine.py - פותר מאוחד: יסודי + חטיבה במודל CP-SAT אחד (המקור ההיסטורי: attic/solveALL.py)
#  היתרון: הפותר רואה שרשראות השפעה בין שני בתי הספר -
#  הזזת מורה ביסודי משפיעה מיידית על החטיבה ולהפך.
# ============================================================

# -*- coding: utf-8 -*-
import io, json, collections, os
from ortools.sat.python import cp_model
from data2 import *

NONFRI=[s for s in SLOTS if s[0]!=5]; FRI=[s for s in SLOTS if s[0]==5]
DEU=[c for c in CLASSES if c[0] in "דהו"]; B_CL=[c for c in CLASSES if c.startswith("ב ")]
G_CL=[c for c in CLASSES if c[0]=="ג"]
POOL={t:(cap, list(cls) if isinstance(cls,list) else (list(CLASSES) if cls=="*" else [c for c in CLASSES if c[0] in cls]))
      for t,(cap,cls) in ELEM_POOL.items()}   # ELEM_POOL ב-data2 - מקור אחד
TLN_OFF2=TLN_DAYS_OFF; TLN_UN2=TLN_BLOCKED   # data2 - מקור אחד (תל"ן גמיש על 4 ימים)

def blk(t):
    b=set()
    for dn in DAYS_OFF2.get(t,[]):
        for h in range(1,9): b.add((DIDX[dn],h))
    for s in UNAVAIL2.get(t,[])+EVENTS2.get(t,[]): b.add(s)
    for (d,h),tt in MAGAMA.items():
        if t in tt: b.add((d,h))
    return b
# TCONS.class_hours עם מינימום/תקרה מעל 0 = המורה מותר/ת בכיתה גם בלי מכסה או POOL
CH_ALLOW={t:[c for c,(lo,hi) in cf.get("class_hours",{}).items() if c in CLASSES and hi!=0] for t,cf in TCONS.items() if t not in ABSENT}
CH_ALLOW={t:v for t,v in CH_ALLOW.items() if v}
BLOCK={t:blk(t) for t in set(list(QUOTA)+list(POOL)+list(CH_ALLOW))}
ALEF=["א אנה","א פנינה"]
def tb(c):
    b=set()
    subs_c = (["חגית"]+list(ALEF_SUBS)) if c in ALEF else list(TLN_PAIR[c])
    for sub in subs_c:
        for dn in TLN_OFF2[sub]:
            for h in range(1,9): b.add((DIDX[dn],h))
        for s in TLN_UN2[sub]: b.add(s)
        for (d,h),tt in MAGAMA.items():
            if sub in tt: b.add((d,h))
    return b
TB={c:tb(c) for c in CLASSES}

fixed={(c,s):FRIDAY_TEACHER[c] for c in CLASSES for s in FRI}
# החלפה בשישי: תניה נכנסת לכיתה של דני ודני לכיתה שלה, באותה שעה בדיוק.
# כך היא מגיעה ל-6 שעות בכיתה של דני, בלי מורה שלישי שנכנס במקומם.
FRI_SWAP=3
fixed[("ה דני",(5,FRI_SWAP))]="תניה"     # תניה נכנסת לכיתה של דני
fixed[("ה תניה",(5,FRI_SWAP))]="דני"     # ודני לכיתה שלה - באותה שעה, בלי מורה שלישי
rem={t:dict(v) for t,v in QUOTA.items()}
for (c,s),t in fixed.items(): rem[t][c]-=1

import modelkit
m=modelkit.Model()          # כל אילוץ זוכר מאיזו שורה הוא בא (modelkit.py): בדיקת מערכת קיימת + חריגים מאושרים
_AUDIT=os.environ.get("AUDIT")=="1"
_EXC=modelkit.load_exceptions()
# ---- חטיבה: ספורט שכבתי, 3 שעות רצופות בראשון ובחמישי/רביעי -> חוסם את שרית וחסן ----
pe={}
for tag,d,maxst in (("sun",0,3),("wed",3,4)):
    st=[m.NewBoolVar(f"pe{tag}{h}") for h in range(1,maxst+1)]
    m.Add(sum(st)==1)
    m.Add(st[1 if tag=="sun" else 3]==1)   # קבוע: ראשון 2-4 (שרית בהדרכה בש1), רביעי 4-6
    for h in range(1,DAY_HOURS[d]+1):
        v=m.NewBoolVar(f"peh{tag}{h}")
        src=[st[k-1] for k in range(max(1,h-2),h+1) if k<=maxst]
        if src: m.AddMaxEquality(v,src)
        else: m.Add(v==0)
        pe[(d,h)]=v

allowed=collections.defaultdict(set)
for t,q in rem.items():
    for c in q: allowed[c].add(t)
for t,(cap,cls) in POOL.items():
    for c in cls: allowed[c].add(t)
for t,cs in CH_ALLOW.items():
    for c in cs: allowed[c].add(t)
if PE_SWAP:   # data2: פאני וחסן יכולים להחליף כיתות (כל כיתה עם הספורט שלה)
    for c in CLASSES:
        if rem.get("חסן",{}).get(c,0)+rem.get("פאני",{}).get(c,0)>0: allowed[c]|={"חסן","פאני"}

x={}
for c in CLASSES:
    for t in allowed[c]:
        b=TB[c] if t=='תל"ן' else BLOCK[t]
        for s in NONFRI:
            if s in b: continue
            x[(c,s,t)]=m.NewBoolVar(f"x{c}{s}{t}")
# תאים שאושרו למרות שהמורה חסום/ה שם או לא ברשימת מורי הכיתה (published/exceptions.json); AUDIT: כל תא של המערכת הנבדקת
_xcells=[(e["class"],(e["day"],e["hour"]),e["teacher"]) for e in _EXC["cells"]
         if __import__("rulecheck").why(globals(),e["class"],(e["day"],e["hour"]),e["teacher"])==e["why"]]   # רק אם הסיבה היא זו שאושרה: יום חופש חדש גובר על חריג ישן
if _AUDIT:
    _aJ=json.load(io.open("sol_J.json",encoding="utf-8")); _known=set(BLOCK)|{'תל"ן'}
    _xcells+=[(c,s,_aJ[c].get(f"{s[0]},{s[1]}")) for c in CLASSES for s in NONFRI if _aJ[c].get(f"{s[0]},{s[1]}") in _known]
_forced=[]
for _c,_s,_t in _xcells:
    if (_c,_s,_t) in x or _t in ABSENT: continue
    allowed[_c].add(_t); x[(_c,_s,_t)]=m.NewBoolVar(f"x{_c}{_s}{_t}"); _forced.append((_c,_s,_t))
# שרית/חסן חסומים בשעות הספורט של החטיבה
for c in CLASSES:
    for t in ("שרית","חסן"):
        for (d,h),v in pe.items():
            if (c,(d,h),t) in x: m.Add(x[(c,(d,h),t)]+v<=1)

# צופיה: חמישי חופש (DAYS_OFF2), שני/רביעי משעה 3 (TCONS) - בנתונים ב-data2
# צופיה מלמדת בא פנינה בשלישי ש6 (פנינה במעגל שיח 5-6) - מכסה את הכיתה
if ZOFIA_CO and ("א פנינה",(2,6),"צופיה") in x: m.Add(x[("א פנינה",(2,6),"צופיה")]==1)

# חסן ופאני מורי ספורט: מכסה לכל כיתה קשיחה (שעה נוספת = שיעור ספורט שלישי)
for t in ("חסן","פאני"):
    for c in CLASSES:
        v=[x[(c,s,t)] for s in NONFRI if (c,s,t) in x]
        if v and not PE_SWAP: m.Add(sum(v)==rem.get(t,{}).get(c,0))   # מספר שעות הספורט של כל מורה בכל כיתה - קבוע
if PE_SWAP:   # כל כיתה - אותו מספר שעות ספורט; כל מורה - אותו סך שעות
    for c in CLASSES:
        v=[x[(c,s,t)] for t in ("חסן","פאני") for s in NONFRI if (c,s,t) in x]
        if v: m.Add(sum(v)==rem.get("חסן",{}).get(c,0)+rem.get("פאני",{}).get(c,0))
    for t in ("חסן","פאני"):
        m.Add(sum(x[(c,s,t)] for c in CLASSES for s in NONFRI if (c,s,t) in x)==sum(rem.get(t,{}).values()))

# מגבלות ימי עבודה (MAXDAYS ב-data2 - אותו מקור גם ל-fill2)
for _t,_maxd in MAXDAYS.items():
    _dv=[]
    for d in range(5):
        b=m.NewBoolVar(f"wd_{_t}_{d}"); _dv.append(b)
        if any(_t in tt for (dd,hh),tt in MAGAMA.items() if dd==d): m.Add(b==1)   # יום של מגמה הוא יום עבודה
        for c in CLASSES:
            for h in range(1,DAY_HOURS[d]+1):
                if (c,(d,h),_t) in x: m.Add(x[(c,(d,h),_t)]<=b)
    m.Add(sum(_dv)<=_maxd)

CIR_MON=[t for t in CIRCLE_BASE["שני"]+CIRCLE_ADD.get("שני",[]) if t not in ABSENT]     # data2.CIRCLE_BASE
CIR_TUE=[t for t in CIRCLE_BASE["שלישי"]+CIRCLE_ADD.get("שלישי",[]) if t not in ABSENT]
# NIHUL: מ-data2 (import *)
blkh={}
for tag,d in (("m",1),("u",2)):
    st=[m.NewBoolVar(f"{tag}st{k}") for k in (1,3,5)]      # בלוקים אמיתיים בלבד
    m.Add(sum(st)==1)
    for h in range(1,DAY_HOURS[d]+1):
        v=m.NewBoolVar(f"{tag}h{h}")
        src=[st[i] for i,k in enumerate((1,3,5)) if k<=h<=k+1]
        if src: m.AddMaxEquality(v,src)
        else: m.Add(v==0)
        blkh[(tag,h)]=v
nst=[m.NewBoolVar(f"n{k}") for k in (3,5)]                  # ישיבת ניהול: 3-4 או 5-6
m.Add(sum(nst)==1)   # ישיבת ניהול: 3-4 או 5-6 - הפותר בוחר
nb={}
for h in range(1,DAY_HOURS[2]+1):
    v=m.NewBoolVar(f"nb{h}")
    src=[nst[i] for i,k in enumerate((3,5)) if k<=h<=k+1]
    if src: m.AddMaxEquality(v,src)
    else: m.Add(v==0)
    nb[h]=v
ALLC=CIR_MON+CIR_TUE
gm={}
OFF2={"גלית":["שני"],"אלי":["שישי"],"נעמי":["חמישי"],"תמיר":["שלישי"]}
for t in ALLC:
    v=m.NewBoolVar(f"g_{t}"); gm[t]=v
    off=DAYS_OFF2.get(t) or OFF2.get(t,[])
    if "שני" in off:   m.Add(v==0)
    if "שלישי" in off: m.Add(v==1)
m.Add(sum(gm.values())>=CIRCLE_SIZE[0]); m.Add(sum(gm.values())<=CIRCLE_SIZE[1])   # data2.CIRCLE_SIZE: גודל קבוצת שני
m.Add(gm["נעמי"]==1)     # נעמי בקבוצת שני - פנויה בשלישי 5-6
JH=["אסיף","אלי","נעמי","גלית","תמיר"]
m.Add(sum(gm[t] for t in JH)>=1); m.Add(sum(gm[t] for t in JH)<=4)
for t in ALLC:                                   # מי שבמגמות ג' לא יכול בקבוצת שלישי באותן שעות
    for (d,h),tt in MAGAMA.items():
        if d==2 and t in tt: m.Add(blkh[("u",h)]+gm[t].Not()<=1)
for c in CLASSES:
    for t in allowed[c]:
        if t in gm:
            for h in range(1,DAY_HOURS[1]+1):
                if (c,(1,h),t) in x: m.Add(x[(c,(1,h),t)]+blkh[("m",h)]+gm[t]<=2)
            for h in range(1,DAY_HOURS[2]+1):
                if (c,(2,h),t) in x: m.Add(x[(c,(2,h),t)]+blkh[("u",h)]+gm[t].Not()<=2)
        for h in range(1,DAY_HOURS[2]+1):
            if t in NIHUL and (c,(2,h),t) in x: m.Add(x[(c,(2,h),t)]+nb[h]<=1)
for h in range(1,DAY_HOURS[2]+1):                            # אין חפיפה בין השתיים
    m.Add(blkh[("u",h)]+nb[h]<=1)
for h in (1,2): m.Add(blkh[("m",h)]==0)                      # שני 1-2 = חווה חקלאית
for t in set(CIR_TUE)|set(NIHUL):                            # מגמות חוסמות את המפגשים
    for (d,h),tt in MAGAMA.items():
        if d==2 and t in tt:
            if t in CIR_TUE: m.Add(blkh[("u",h)]==0)
            if t in NIHUL:   m.Add(nb[h]==0)

# ---- תיקונים לפי המשוב ----
# צופיה: 2 שעות אנגלית בכל כיתת ג, וסה"כ עד 18 (ZOFIA_CO=False: לפי QUOTA בלבד, בלי מקבילות)
for c,n in ((("ג לייה",2),("ג דליה",2),("ג דניאל",3)) if ZOFIA_CO else ()):
    v=[x[(c,s,"צופיה")] for s in NONFRI if (c,s,"צופיה") in x]
    if v: m.Add(sum(v)==n)
v=[x[(c,s,"צופיה")] for c in CLASSES for s in NONFRI if (c,s,"צופיה") in x]
if ZOFIA_CO: m.Add(sum(v)==18-4-3)                   # משרה 18: 11 שעות החלפה + 4 בשישי (א אנה)
                                        # + 3 שעות מקבילות (2 עם אנה, 1 עם פנינה)
# צופיה: יום חופש חמישי
# שעות מקבילות של צופיה (מצטרפת לשיעור, לא מחליפה מורה).
# עם אנה - שעתיים קבועות: שלישי ש1-ש2.
# עם פנינה - שעה אחת, המיקום לבחירת הפותר.
CO_FIX={"anna":[(2,1),(2,2)]}          # ירדה השעה של שני ש5
co={}
for tag,cls,hr,n in ((("anna","א אנה","אנה",2),("pnina","א פנינה","פנינה",1)) if ZOFIA_CO else ()):
    vs=[]
    for sl in NONFRI:
        b=m.NewBoolVar(f"co{tag}{sl}")
        if tag in CO_FIX:
            m.Add(b==(1 if sl in CO_FIX[tag] else 0))
        if sl[0]==4 or (sl[0] in (1,3) and sl[1] in (1,2)) or sl in BLOCK["צופיה"]:
            # גם השעות המקבילות כפופות לאילוצים שלה: חמישי חופש, שני/רביעי
            # מתחילים בשעה 3, והדרכת שפה בראשון ש2
            m.Add(b==0); vs.append(b); co[(tag,sl)]=b; continue
        if sl[0]==2 and sl[1] in nb:              # לא בזמן ישיבת מרכזי בית חינוך
            m.Add(b+nb[sl[1]]<=1)
        k=(cls,sl,hr)
        if k in x: m.Add(x[k]==1).OnlyEnforceIf(b)
        else:      m.Add(b==0)
        for c2 in CLASSES:                       # אינה יכולה ללמד במקום אחר באותה שעה
            kk=(c2,sl,"צופיה")
            if kk in x: m.Add(x[kk]+b<=1)
        vs.append(b); co[(tag,sl)]=b
    m.Add(sum(vs)==n)
for sl in (NONFRI if ZOFIA_CO else ()):         # ולא בשתי מקבילות בו-זמנית
    m.Add(co[("anna",sl)]+co[("pnina",sl)]<=1)

# טלי: ימי העבודה שלה - MAXDAYS ב-data2 (היה כאן עותק קבוע של "יומיים")
# אורנה: כמה שיותר בכיתה שלה
orna=[x[("ו אורנה",s,"אורנה")] for s in NONFRI if ("ו אורנה",s,"אורנה") in x]

# נעילת שעות אסיף/תמיר ביסודי לימים ראשון/שני בלבד (יציבות מול מודל החטיבה)
for c in CLASSES:
    for s2 in NONFRI:
        if s2[0]==1 and (c,s2,"אסיף") in x: m.Add(x[(c,s2,"אסיף")]==0)   # שני = חופש
        # תמיר: הנעילה לראשון/שני הוסרה - הוא ממלא את שעות אלי בו', בלי חלונות (NOGAP_CROSS)

# מרים סטאז עברית (miriam_staj): כל 15 שעות היסודי מנוצלות, לפחות 7 בשכבות א-ג
_mv=[x[k] for k in x if k[2]=="מרים"]
m.Add(sum(_mv)>=13)
_ml=[x[k] for k in x if k[2]=="מרים" and k[0][0] in "אבג"]
m.Add(sum(_ml)>=6)

empty={}
for c in CLASSES:
    for s in NONFRI:
        e=m.NewBoolVar(f"e{c}{s}"); empty[(c,s)]=e
        m.Add(sum(x[(c,s,t)] for t in allowed[c] if (c,s,t) in x)+e==1)

pen=[]
for c in CLASSES:
    for t in allowed[c]:
        tgt=rem.get(t,{}).get(c,0)
        v=[x[(c,s,t)] for s in NONFRI if (c,s,t) in x]
        if not v: continue
        if tgt>0:
            sh=m.NewIntVar(0,tgt,f"s{t}{c}"); ov=m.NewIntVar(0,10,f"o{t}{c}")
            m.Add(sum(v)+sh-ov==tgt); pen += [100*sh,100*ov]
        else:
            u=m.NewIntVar(0,32,f"u{t}{c}"); m.Add(u==sum(v)); pen.append(30*u)
        # התקרה היומית נועדה למורה עם מכסה קטנה שלא ייערם ביום אחד - לא
        # למחנך/ת בכיתתו/ה. אינס נתפסה בה: 12 פחות 4 שעות שישי קבועות = 8,
        # ושעות חצי-הכיתה נספרות לה, ולכן אחרי בוקר של חצי-כיתה היא לא
        # יכלה להישאר עם הכיתה. הפטור למחנכים לא מזיז אף תא (נבדק).
        if tgt<=8 and t!=HOMEROOM[c]:
            nd=sum(1 for d in range(5) if any((c,(d,h),t) in x for h in range(1,DAY_HOURS[d]+1)))
            cap=max(2,-(-tgt//max(nd,1)))
            cap=DAYCAP_EXC.get((c,t),cap)         # חריגים ב-data2 (למשל לי-אור בד מירי: 3)
            for d in range(5):
                dv=[x[(c,(d,h),t)] for h in range(1,DAY_HOURS[d]+1) if (c,(d,h),t) in x]
                if dv: m.Add(sum(dv)<=cap)   # מורה מקצועי/ת: לא יותר מדי שעות באותה כיתה באותו יום
for t,(cap,cls) in POOL.items():
    _pv=sum(x[(c,s,t)] for c in cls for s in NONFRI if (c,s,t) in x)
    m.Add(_pv<=sum(rem.get(t,{}).get(c,0) for c in cls)+cap)   # תקרת השעות ביסודי של המורה (ELEM_POOL + מכסות)
for t,q in MAXQ2.items():
    v=[x[(c,s,t)] for c in CLASSES for s in NONFRI if (c,s,t) in x]
    fx=sum(1 for (c,s),tt in fixed.items() if tt==t)
    if v: m.Add(sum(v)<=q-HATIVA2.get(t,0)-fx)

alef_sub={}
for c in ALEF:
    for s2 in NONFRI:
        for sub in ALEF_SUBS:
            alef_sub[(sub,c,s2)]=m.NewBoolVar(f"as_{sub}_{c}_{s2}")
for c in ALEF:
    for s2 in NONFRI:
        k=(c,s2,'תל"ן')
        tot=sum(alef_sub[(sub,c,s2)] for sub in ALEF_SUBS)
        if k in x: m.Add(tot==x[k])          # בכל שעת תל"ן בדיוק אחת מהן
        else: m.Add(tot==0)
    for sub in ALEF_SUBS:                    # כל אחת - מספר השעות שלה (ALEF_SUBS, ברירת מחדל 1)
        m.Add(sum(alef_sub[(sub,c,s2)] for s2 in NONFRI)==ALEF_SUBS[sub])

subs=collections.defaultdict(list)
for c in CLASSES:
    _p = ["חגית"] if c in ALEF else list(TLN_PAIR[c])
    for sub in _p: subs[sub].append(c)
# הילית ויפעת בשכבת א: שעה אחת כל אחת - מטופל בנפרד למטה
_SUB_BASE={sub:[c for c in CLASSES if sub in TLN_PAIR[c] and c not in ALEF] for sub in ALEF_SUBS}
for s in NONFRI:
    for t in set(list(rem)+list(POOL)):
        if t=='תל"ן': continue
        v=[x[(c,s,t)] for c in CLASSES if (c,s,t) in x]
        fx=sum(1 for c in CLASSES if fixed.get((c,s))==t)
        if v: m.Add(sum(v)<=1-fx)
    for sub,cs in subs.items():
        v=[x[(c,s,'תל"ן')] for c in cs if (c,s,'תל"ן') in x]
        if v: m.Add(sum(v)<=1)
    # הילית: כיתות רגילות + לכל היותר אחת מכיתות א באותה שעה
    for sub,base in _SUB_BASE.items():
        vv=[x[(c,s,'תל"ן')] for c in base if (c,s,'תל"ן') in x]
        aa=[alef_sub[(sub,c,s)] for c in ALEF if (sub,c,s) in alef_sub]
        if vv or aa: m.Add(sum(vv)+sum(aa)<=1)

# מורה שאינו/ה המחנך/ת: לא יותר משעתיים רצוף באותה כיתה
for _c8 in CLASSES:
    for _t8 in allowed[_c8]:
        if _t8=='תל"ן' or _t8==HOMEROOM[_c8]: continue
        # חריג נקודתי: לי-אור בד מירי בחמישי ש1-ש3 (בקשת המנהל 05.09).
        # ההחלפה מול אינס בש3 היא ישירה, ולכן הבלוק שלה נעשה בן 3 שעות.
        if (_c8,_t8)==("ד מירי","לי-אור"): continue
        for _d8 in range(5):
            for _h8 in range(1,DAY_HOURS[_d8]-1):
                _w=[x[(_c8,(_d8,_h8+i),_t8)] for i in range(3) if (_c8,(_d8,_h8+i),_t8) in x]
                if len(_w)==3: m.Add(sum(_w)<=2)
# ספורט יסודי (פאני+חסן): שיעור אחד ליום לכל היותר
for c in CLASSES:
    for d in range(5):
        dv=[x[(c,(d,h),t)] for t in ("פאני","חסן") for h in range(1,DAY_HOURS[d]+1) if (c,(d,h),t) in x]
        if dv: m.Add(sum(dv)<=1)
# ================= תל"ן =================
# שעה "מלאה": שתי מורות תל"ן, כל אחת עם חצי כיתה.
# שעה "חצויה": מורת תל"ן אחת עם חצי כיתה, החצי השני בשיעור רגיל עם מורה אחר/ת.
# לכל כיתה: 2*מלאות + חצויות = 4 יחידות-חצי (כלומר שעתיים תל"ן לכל תלמיד).
TLN_T=list(TLN_HOURS)
TLN_Q=TLN_HOURS     # מכסות קבועות - לא יורדות (data2)
def _tfree(u,s):
    if DAY_NAMES[s[0]] in TLN_OFF2[u]: return False
    if s in TLN_UN2[u]: return False
    if u in MAGAMA.get(s,[]): return False
    return True
hf={}
for c in CLASSES:
    if c in ALEF: continue                          # כיתות א' - מנגנון נפרד (חגית + משלימה)
    for s in NONFRI:
        _reg=[x[(c,s,t)] for t in allowed[c] if t!='תל"ן' and (c,s,t) in x]
        if not _reg: continue
        for u in TLN_PAIR[c]:                        # רק מורות התל"ן של הכיתה
            if not _tfree(u,s): continue
            v=m.NewBoolVar(f"hf{c}{s}{u}"); hf[(c,s,u)]=v
            m.Add(v<=sum(_reg))                     # חצי הכיתה בשיעור רגיל
        _hs=[hf[(c,s,u)] for u in TLN_PAIR[c] if (c,s,u) in hf]
        if _hs: m.Add(sum(_hs)<=1)                  # מורת תל"ן אחת לכל שעה חצויה
for c in CLASSES:
    full=[x[(c,s,'תל"ן')] for s in NONFRI if (c,s,'תל"ן') in x]
    halves=[hf[(c,s,u)] for s in NONFRI for u in TLN_T if (c,s,u) in hf]
    if c in ALEF:
        if full: m.Add(sum(full)==2)                # כיתות א: חגית שעתיים + משלימה
    else:
        if c in TLN_SOLO and full: m.Add(sum(full)==0)   # מורה אחת: אין שעה מלאה
        for u in TLN_PAIR[c]:                       # שעתיים מכל מורת תל"ן של הכיתה (מורה יחידה: 4 חצאים)
            hu=[hf[(c,s,u)] for s in NONFRI if (c,s,u) in hf]
            m.Add(sum(full)+sum(hu)==(4 if c in TLN_SOLO else 2))
    if halves:                                      # שעה חצויה = אין תל"ן מלא באותה שעה
        for s in NONFRI:
            _h2=[hf[(c,s,u)] for u in TLN_PAIR.get(c,()) if (c,s,u) in hf]
            if _h2 and (c,s,'תל"ן') in x: m.Add(sum(_h2)+x[(c,s,'תל"ן')]<=1)
    ps=[]
    for d in range(5):
        for h in range(1,DAY_HOURS[d]):
            a2,b2=(c,(d,h),'תל"ן'),(c,(d,h+1),'תל"ן')
            if a2 in x and b2 in x:
                p=m.NewBoolVar(f"p{c}{d}{h}"); m.Add(x[a2]+x[b2]==2).OnlyEnforceIf(p); ps.append(p)
    if ps and (TLN_CONSEC[c] or c in ALEF):         # שתי שעות מלאות - ברצף
        _tw=m.NewBoolVar(f"tw{c}")
        m.Add(sum(full)>=2).OnlyEnforceIf(_tw); m.Add(sum(full)<=1).OnlyEnforceIf(_tw.Not())
        m.Add(sum(ps)>=1).OnlyEnforceIf(_tw)
# מכסת כל מורת תל"ן - קבועה
def _full_h(u):
    v=[]
    for c in CLASSES:
        if c in ALEF:
            if u=="חגית": v+=[x[(c,s,'תל"ן')] for s in NONFRI if (c,s,'תל"ן') in x]
        elif u in TLN_PAIR.get(c,()):
            v+=[x[(c,s,'תל"ן')] for s in NONFRI if (c,s,'תל"ן') in x]
    return v
_TLN_TOT={}
for u in TLN_T:
    hv=[hf[k] for k in hf if k[2]==u]
    av=[alef_sub[(u,c,s2)] for c in ALEF for s2 in NONFRI if (u,c,s2) in alef_sub] if u in ALEF_SUBS else []
    _TLN_TOT[u]=_full_h(u)+hv+av
    m.Add(sum(_TLN_TOT[u])==TLN_Q[u])
for s in NONFRI:                                    # מורת תל"ן - בכיתה אחת בכל רגע
    for u in TLN_T:
        v=[hf[(c,s,u)] for c in CLASSES if (c,s,u) in hf]
        v+=[x[(c,s,'תל"ן')] for c in CLASSES if (c,s,'תל"ן') in x and c not in ALEF and u in TLN_PAIR.get(c,())]
        if u=="חגית": v+=[x[(c,s,'תל"ן')] for c in ALEF if (c,s,'תל"ן') in x]
        if u in ALEF_SUBS: v+=[alef_sub[(u,c,s)] for c in ALEF if (u,c,s) in alef_sub]
        if len(v)>1: m.Add(sum(v)<=1)
# ---- תל"ן: שעתיים מלאות רצופות, בלי פיצול חצי-כיתה ----
# כל כיתה של יעל מקבלת אותה כבלוק של שעתיים רצופות - חוץ מ-ד אינס, שבה
# בלוק מלא אינו פתיר (נבדק גם לבדה), ולכן היא נשארת בפיצול חצי-כיתה.
# בשני יעל מלמדת רק בלוקים מלאים, ולכן היום שלה מתחלק לשלוש כיתות
# בשעות 1-2 / 3-4 / 5-6. ה תניה מקובעת לשני; שאר הימים לבחירת הפותר.
TLN_FIXED_DAY={"ה תניה":1}                                     # כיתה -> יום קבוע
TLN_FULL_CONSEC=[c for c in CLASSES
                 if "יעל" in TLN_PAIR.get(c,()) and c!="ד אינס" and c not in TLN_SOLO]   # שעתיים רצוף
for _cf,_df in list(TLN_FIXED_DAY.items())+[(c,None) for c in TLN_FULL_CONSEC]:
    if _df is not None:
        for _s in NONFRI:
            if _s[0]!=_df and (_cf,_s,'תל"ן') in x: m.Add(x[(_cf,_s,'תל"ן')]==0)
    for _kf in [k for k in hf if k[0]==_cf]: m.Add(hf[_kf]==0)   # בלי חצי כיתה
    _adj=[]
    for _dd in ([_df] if _df is not None else range(5)):
        for _hf2 in range(1,DAY_HOURS[_dd]):
            _a2,_b3=(_cf,(_dd,_hf2),'תל"ן'),(_cf,(_dd,_hf2+1),'תל"ן')
            if _a2 in x and _b3 in x:
                _pf=m.NewBoolVar(f"tfd{_cf}{_dd}{_hf2}")
                m.Add(x[_a2]+x[_b3]==2).OnlyEnforceIf(_pf); _adj.append(_pf)
    if _adj: m.Add(sum(_adj)>=1)                                 # השעתיים ברצף
# בשני: יעל רק בבלוקים מלאים, בלי חצאי כיתה - כך היום נחלק לשלוש כיתות
for _ky in [k for k in hf if k[2]=="יעל" and k[1][0]==1]: m.Add(hf[_ky]==0)
# ד אינס: שתי שעות החצי-כיתה של כל מורת תל"ן ברצף. היום נבחר ע"י הפותר -
# קיבוע חגית ליום שני פתיר אבל מוסיף חוסר רביעי, ולכן ויתרנו עליו.
for _u,_days in (("יעל",range(5)),("חגית",range(5))):
    _iad=[]
    for _di in _days:
        for _hi in range(1,DAY_HOURS[_di]):
            _k1,_k2=("ד אינס",(_di,_hi),_u),("ד אינס",(_di,_hi+1),_u)
            if _k1 in hf and _k2 in hf:
                _pi=m.NewBoolVar(f"iad{_u}{_di}{_hi}")
                m.Add(hf[_k1]+hf[_k2]==2).OnlyEnforceIf(_pi); _iad.append(_pi)
    if _iad: m.Add(sum(_iad)>=1)

# ד אינס: בכל שעה חצויה, החצי שנשאר בכיתה הוא עם אינס עצמה - לא עם מורה
# אחר/ת. כך שתי שעות החצי-כיתה של יעל (וגם של חגית) הן שעות של המחנכת.
for _kh in [k for k in hf if k[0]=="ד אינס"]:
    _kr=("ד אינס",_kh[1],"אינס")
    if _kr in x: m.Add(hf[_kh]<=x[_kr])
    else:        m.Add(hf[_kh]==0)

# שיעורים שהמנהל קבע ידנית (FIXED_LESSONS ב-data.py): מקובעים במקומם,
# ואותם מורים לא מלמדים ביסודי בשום שעה אחרת - אחרת הפותר משתמש בהם
# לסתימת חוסרים (צבי קיבל 7 שעות במקום 2).
if "fixed_lessons" not in RELAX:
    for (_fc,_fs),(_ft,_flbl) in FIXED_LESSONS.items():
        if (_fc,_fs,_ft) in x: m.Add(x[(_fc,_fs,_ft)]==1)
    for _ft in {t for (t,_l) in FIXED_LESSONS.values()}:
        for _k in [k for k in x if k[2]==_ft and (k[0],k[1]) not in FIXED_LESSONS and k[1] not in FIXED_FREE.get(_ft,())]:   # FIXED_FREE: data2
            m.Add(x[_k]==0)
else:   # RELAX: השיעורים הקבועים יכולים לזוז - אותו מספר בכל כיתה, בכל שעה שהמורה עובד/ת
    for _ft in {t for (t,_l) in FIXED_LESSONS.values()}:
        _fcnt=collections.Counter(c for (c,s),(t,l) in FIXED_LESSONS.items() if t==_ft)
        for _c,_n in _fcnt.items():
            m.Add(sum(x[k] for k in x if k[2]==_ft and k[0]==_c)>=_n)

if "pins" not in RELAX:   # החלפות ישירות ישנות (RELAX ב-data2 משחרר)
    # שני ש2: דניאל עובר לה דני במקום אנה, ומרים נכנסת במקומו לג דניאל
    # (בקשת המנהל 03.09; מרים עלתה ל-25 שעות פרונטליות).
    if ("ה דני",(1,2),"דניאל") in x: m.Add(x[("ה דני",(1,2),"דניאל")]==1)
    if ("ג דניאל",(1,2),"מרים") in x: m.Add(x[("ג דניאל",(1,2),"מרים")]==1)

    # חמישי ש3: החלפה ישירה בין לי-אור לאינס (בקשת המנהל 05.09) - לי-אור
    # עוברת מו שרית לד מירי, ואינס בכיוון ההפוך. שתי השעות האחרות של
    # לי-אור בד מירי באותו יום נשארות במקומן, ולכן ההחלפה נוגעת בשתי
    # מערכות בלבד ולא גוררת מורה שלישי/ת.
    if ("ד מירי",(4,3),"לי-אור") in x: m.Add(x[("ד מירי",(4,3),"לי-אור")]==1)
    if ("ו שרית",(4,3),"אינס") in x: m.Add(x[("ו שרית",(4,3),"אינס")]==1)
    for _hL in (1,2):
        if ("ד מירי",(4,_hL),"לי-אור") in x: m.Add(x[("ד מירי",(4,_hL),"לי-אור")]==1)

    # ראשון ש4: החלפה ישירה - אינס חוזרת לכיתתה, מרים נכנסת לו שרית במקומה
    # (בקשת המנהל 16.09; אינס ולי-אור לא נכנסות לו שרית).
    if ("ד אינס",(0,4),"אינס") in x: m.Add(x[("ד אינס",(0,4),"אינס")]==1)
    if ("ו שרית",(0,4),"מרים") in x: m.Add(x[("ו שרית",(0,4),"מרים")]==1)

    # שלישי ש1: מירי נכנסת לד אינס במקום אביטל (בקשת המנהל 03.09);
    # את השעה שהיא עוזבת בכיתתה לוקח צבי - ראה FIXED_LESSONS.
    if ("ד אינס",(2,1),"מירי") in x: m.Add(x[("ד אינס",(2,1),"מירי")]==1)

    # ראשון ש2 = הדרכת שפה (קטיה): אנה, פנינה וצופיה בהדרכה, ולכן א אנה זקוקה
    # למורה מבחוץ. אינס לא נכנסת לשם (בקשת המנהל 03.09) - מירי מחליפה אותה,
    # ואינס לוקחת במקום את השעה בכיתתה שלה.
    if ("א אנה",(0,2),"אינס") in x: m.Add(x[("א אנה",(0,2),"אינס")]==0)
    if ("א אנה",(0,2),"מירי") in x: m.Add(x[("א אנה",(0,2),"מירי")]==1)
    if ("ד אינס",(0,2),"אינס") in x: m.Add(x[("ד אינס",(0,2),"אינס")]==1)

# אינס: 2 מדעים ברצף - כל יום חוץ משלישי (יום החופש החדש שלה). הכיתות: INES_SCI_PAIR (data2)
for c in INES_SCI_PAIR:
    ps=[]
    for d in (0,1,3,4):
        for h in range(1,DAY_HOURS[d]):
            a,b2=(c,(d,h),"אינס"),(c,(d,h+1),"אינס")
            if a in x and b2 in x:
                p=m.NewBoolVar(f"q{c}{d}{h}"); m.Add(x[a]+x[b2]==2).OnlyEnforceIf(p); ps.append(p)
    if ps: m.Add(sum(ps)==1)
# סידור חדר אוכל ה+ו: המחנך/ת בשעה 4 ביום קבוע (ימים שונים)
EDUTY={"ה דני":3,"ה תניה":0,"ו אורנה":2,"ו שרית":1}   # רביעי/ראשון/שלישי/שני
for _c,_d in EDUTY.items():
    _k=(_c,(_d,4),HOMEROOM[_c])
    if _k in x and "eduty" not in RELAX: m.Add(x[_k]==1)

# אסיף/תמיר: שעה בכל כיתת ו (ELEM_RULE_OFF ב-data2: מורה שהכלל הזה מבוטל לו בהצעה)
for t in [t for t in ("אסיף","תמיר") if t not in ELEM_RULE_OFF]:
    for c in CLASSES:
        v=[x[(c,s,t)] for s in NONFRI if (c,s,t) in x]
        if v:
            if c.startswith("ו ") and (t+"V") not in set(os.environ.get("REL","").split(",")): m.Add(sum(v)==(0 if t=="אסיף" else 2))   # אסיף יצא; תמיר 2 בכל כיתת ו (במקום אלי)
            else: m.Add(sum(v)==0)
# חווה חקלאית: מחנכות ג' עם הכיתה בשני ש1-2 (רך)
farm=[]
for c in FARM_CLASSES:
    for s in FARM_SLOTS:
        k=(c,s,HOMEROOM[c])
        if k in x: farm.append(x[k])
keepg=[gm[t] for t in CIR_MON]+[gm[t].Not() for t in CIR_TUE]
OBJ_E=(-300*sum(orna)+10000*sum(empty.values())+sum(pen)+200*(len(farm)-sum(farm))+400*(len(keepg)-sum(keepg)))

# ---- נעילת סדירויות לפי sed_J.json (החלטות מאושרות) ----
_SEDF=__import__('data2').load_sed()
for _t in ALLC:
    if False: pass
    elif _t in CIRCLE_FREE:          pass                # הצעה: מותר להעביר בין קבוצת שני לשלישי (data2)
    elif _t=="אלי":                  m.Add(gm[_t]==0)   # קבוצת שלישי (קבוע)
    elif _t=="שרית":                 m.Add(gm[_t]==0)   # לקבוצת שלישי (תורנות שני ש4)
    elif _t in _SEDF["קבוצת שני"]:   m.Add(gm[_t]==1)
    elif _t in _SEDF["קבוצת שלישי"]: m.Add(gm[_t]==0)
# שלישי: רק שני שילובים אפשריים (מגמות תופסות 1-4). נעילה למצב המקורי.
for _h in range(1,7):
    if ("u",_h) in blkh: m.Add(blkh[("u",_h)]==(1 if _h in (5,6) else 0))
if "nihul" not in RELAX: m.Add(nst[0]==1)
_hm={3,4}   # מעגל שני 10:00-11:30
for _h in range(1,7):
    if ("m",_h) in blkh: m.Add(blkh[("m",_h)]==(1 if _h in _hm else 0))

# ---- חסימת מורי חטיבה בצד היסודי לפי ימי החופש והסדירויות שלהם ----
from hdata import HOFF as _HOFF, HEV as _HEV, HDAY as _HDAY
MAXH=max(_HDAY)   # השעה האחרונה ביום (7; 8 אם יפתחו שעה שמינית ב-hdata)
# אלי: בדיוק שעתיים מתמטיקה בכל אחת מכיתות ו
for _c6 in ("ו אורנה","ו שרית"):
    _v6=[x[k] for k in x if k[2]=="אלי" and k[0]==_c6]
    if _v6: m.Add(sum(_v6)==2)
_MENT=["אלי","גלית","תמיר","נעמי","צבי","רובי"]
for _t in _MENT:
    for _k in [k for k in x if k[2]==_t]:
        _d,_h=_k[1]
        if DAY_NAMES[_d] in _HOFF.get(_t,[]) or (_d,_h) in _HEV.get(_t,[]):
            m.Add(x[_k]==0)


# ================= צד החטיבה (בתוך אותו מודל) =================
# -*- coding: utf-8 -*-
import io, json, collections
from ortools.sat.python import cp_model
from hdata import *
from data2 import CLASSES as ECL, SLOTS as ESL

E=None
HSED=__import__('data2').load_sed()
hebusy=collections.defaultdict(set)                       # מורה -> משבצות תפוסות ביסודי
pass  # הקישור ליסודי נעשה במודל המאוחד
HCM={"שני":1,"שלישי":2}
for day in ("שני","שלישי"):
    for t in HSED["קבוצת "+day]:
        for h in HSED["מעגלי שיח "+day]: hebusy[t].add((HCM[day],h))
for t in NIHUL:
    for h in HSED["ישיבת ניהול שלישי"]: hebusy[t].add((2,h))

# אלי: קבוצת שלישי קבוע - בלי תלות ב-sed הישן
hebusy["אלי"].discard((HCM["שני"],3)); hebusy["אלי"].discard((HCM["שני"],4))
hebusy["אלי"].add((HCM["שלישי"],6))
for _h in ELI_TUE_CLASS: hebusy["אלי"].discard((HCM["שלישי"],_h))   # hdata.ELI_TUE_CLASS: שעות המפגשה שבהן אלי בכיתתו
def htblk(t):
    b=set(hebusy.get(t,()))
    for dn in HOFF.get(t,[]):
        for h in range(1,MAXH+1): b.add((DIDX[dn],h))
    for s in HEV.get(t,[]): b.add(s)
    for (_fc,_fs),_ft in fixed.items():        # שישי ביסודי (שיבוץ קבוע): המורה תפוס/ה גם לחטיבה
        if _ft==t and _fs[0]==5: b.add(_fs)
    return b

# מודל משותף (מוגדר בצד היסודי)
# ---- חינוך גופני שכבתי: ראשון ש1-3 ורביעי ש4-6, שעה לכל שכבה ----
hpe={}
for d,hrs in PE_BLOCKS.items():
    for g in "זחט":
        for h in hrs: hpe[(g,d,h)]=m.NewBoolVar(f"hpe{g}{d}{h}")
    for g in "זחט": m.Add(sum(hpe[(g,d,h)] for h in hrs)==1)
    for h in hrs:   m.Add(sum(hpe[(g,d,h)] for g in "זחט")==1)

pairs=collections.defaultdict(list)                       # class -> [(subject,teacher)]
for c in HCLASSES:
    g=GRADE[c]
    for subj,per in NEED.items():
        if per[g]==0: continue
        if subj=="חינוך":
            pairs[c].append((subj,HHOME[c]))
            if c=="ז אלי": pairs[c].append((subj,"שיר"))


        elif subj=="שירה בציבור":
            _sing = HHOME[c]
            if HHOME[c]=="אלי": _sing="שיר"          # אלי בחופש בשישי
            if c=="ט אסיף":     _sing="חסר מורה"      # שישי בכיתת אסיף: ללא מורה עד גיוס
            pairs[c].append((subj,_sing))
        elif subj=="מגמות": pairs[c].append((subj,"מגמות"))
        elif subj=="חינוך גופני": pairs[c].append((subj,"שרית + חסן"))
        else:
            for t in POOLS[subj].get(g,[]): pairs[c].append((subj,t))
# MISSING_FRI: ט אסיף בשישי - אסיף בחופש ואין מורה. השעות מסומנות "חסר מורה".
_MC="ט אסיף"
for _c9 in HCLASSES:
    for _sj in sorted({sj for (sj,_t) in pairs[_c9] if _t not in ("מגמות","שרית + חסן")}):
        if (_sj,"חסר מורה") not in pairs[_c9]: pairs[_c9].append((_sj,"חסר מורה"))


hx={}
for c in HCLASSES:
    for (subj,t) in pairs[c]:
        b=set() if t in ("מגמות","שרית + חסן") else htblk(t)
        for s in HSLOTS:
            if s in b: continue
            hx[(c,s,subj,t)]=m.NewBoolVar(f"hx{c}{s}{subj}{t}")

vend={}
vgap={}
hfree={}
for c in HCLASSES:
    for s in HSLOTS:
        f=m.NewBoolVar(f"f{c}{s}"); hfree[(c,s)]=f
        m.Add(sum(hx[(c,s,sj,t)] for (sj,t) in pairs[c] if (c,s,sj,t) in hx)+f==1)
    g=GRADE[c]
    for subj,per in NEED.items():
        if per[g]==0: continue
        v=[hx[(c,s,subj,t)] for s in HSLOTS for (sj,t) in pairs[c] if sj==subj and (c,s,subj,t) in hx]
        m.Add(sum(v)==OVR.get((c,subj),per[g]))   # OVR ב-hdata: מקור אחד

# מגמות: בלוקים קבועים
for c in HCLASSES:
    g=GRADE[c]; blk=MAG_H["ט" if g=="ט" else "ז+ח"]
    for s in HSLOTS:
        k=(c,s,"מגמות","מגמות")
        if k in hx: m.Add(hx[k]==(1 if (s[0]==blk["day"] and s[1] in blk["hours"]) else 0))
# חינוך גופני: לפי הבלוקים השכבתיים
for c in HCLASSES:
    g=GRADE[c]
    for s in HSLOTS:
        k=(c,s,"חינוך גופני","שרית + חסן")
        if k not in hx: continue
        if s in [(d,h) for d,hrs in PE_BLOCKS.items() for h in hrs]:
            m.Add(hx[k]==hpe[(g,s[0],s[1])])
        else: m.Add(hx[k]==0)
# אופיר: שעה אחת בכל כיתת ז, יום שלישי בלבד
for c in HCLASSES:
    for s2 in HSLOTS:
        _k=(c,s2,"העשרה טכנולוגית","אופיר")
        if _k in hx and s2[0]!=2: m.Add(hx[_k]==0)

# ארז: רביעי + חמישי, בכל יום 2 שעות בכל כיתת ז (לא חייב רצוף)
for _c in [c for c in HCLASSES if GRADE[c]=="ז"]:
    for _d in (3,4):
        _v=[hx[(_c,(_d,h),"אנגלית","ארז")] for h in range(1,HDAY[_d]+1) if (_c,(_d,h),"אנגלית","ארז") in hx]
        if _v: m.Add(sum(_v)==2)

# נעמי: רווח באמצע היום - לא יותר מ-3 שעות הוראה ברצף (א'-ה'); שישי 4 שעות מלאות
_nb={}
for _dn in range(6):
    for _hn in range(1,HDAY[_dn]+1):
        _vn=[hx[k] for k in hx if k[3]=="נעמי" and k[1]==(_dn,_hn)]
        if not _vn: continue
        _b=m.NewBoolVar(f"nm{_dn}{_hn}"); m.AddMaxEquality(_b,_vn); _nb[(_dn,_hn)]=_b
_fri=[_nb[(5,_hn)] for _hn in range(1,HDAY[5]+1) if (5,_hn) in _nb]
if _fri and "NB" not in set(os.environ.get("REL","").split(",")): m.Add(sum(_fri)==4)

# ארז: ארבע שעותיו בכל יום ירוכזו - בלי חלון גדול באמצע היום
EREZ_SPAN=4                      # 4 שעות בתוך 4 משבצות = בלי חלון כלל
for _de in (3,4):
    _bz={}
    for _he in range(1,HDAY[_de]+1):
        _ve=[hx[(_ce,(_de,_he),"אנגלית","ארז")] for _ce in HCLASSES
             if (_ce,(_de,_he),"אנגלית","ארז") in hx]
        if not _ve: continue
        _be=m.NewBoolVar(f"ez{_de}{_he}"); m.AddMaxEquality(_be,_ve); _bz[_he]=_be
    for _h1 in _bz:
        for _h2 in _bz:
            if _h2-_h1+1>EREZ_SPAN: m.Add(_bz[_h1]+_bz[_h2]<=1)

# שיר: מחליפה את אלי עם כיתתו בשישי (מגיעה רק ביום זה)
shir_fri=[hx[("ז אלי",(5,h),sj,"שיר")] for h in range(1,5)
          for (sj,t) in pairs["ז אלי"] if t=="שיר" and ("ז אלי",(5,h),sj,"שיר") in hx]
shir_all=[hx[("ז אלי",(5,h),sj,"שיר")] for h in (1,3,4)
          for (sj,t) in pairs["ז אלי"] if t=="שיר" and ("ז אלי",(5,h),sj,"שיר") in hx]
if shir_all: m.Add(sum(shir_all)>=2)   # שיר עם הכיתה בשישי, לפחות שעתיים

# נעילות קבועות ביסודי (data2.ELEM_PINS): החלטות המנהל
for _c,_s,_t in ELEM_PINS:
    if (_c,_s,_t) in x: m.Add(x[(_c,_s,_t)]==1)
    else: print(f"ELEM_PINS: אין משתנה ל-{(_c,_s,_t)} - מדלג")
# נעילות קבועות (hdata.FIXED_H): משבצות ריקות ושיעורים במקום קבוע
for _c,_d,_h in FIXED_H.get("free",[]):
    if (_c,(_d,_h)) in hfree: m.Add(hfree[(_c,(_d,_h))]==1)
for _c,_d,_h,_sj,_t in FIXED_H.get("set",[]):
    if (_c,(_d,_h),_sj,_t) in hx: m.Add(hx[(_c,(_d,_h),_sj,_t)]==1)
    else: print(f"FIXED_H: אין משתנה ל-{(_c,(_d,_h),_sj,_t)} - מדלג")

# גלית: שני שיעורים משותפים עם ארז בכיתות ז (נספר במכסה שלה)
gj={}
for c in [c for c in HCLASSES if GRADE[c]=="ז"]:
    for h in range(1,HDAY[3]+1):
        if (3,h) in HEV.get("גלית",[]): continue
        _ke=(c,(3,h),"אנגלית","ארז")
        if _ke in hx:
            b=m.NewBoolVar(f"gj{c}{h}")
            m.Add(b<=hx[_ke])                       # רק כשארז מלמד שם
            gj[(c,h)]=b
for _zc in [c for c in HCLASSES if GRADE[c]=="ז"]:
    _zv=[b for (c2,h2),b in gj.items() if c2==_zc]
    if _zv: m.Add(sum(_zv)==1)                    # שעה אחת בכל כיתת ז
m.Add(sum(gj.values())==2)
for h in range(1,HDAY[3]+1):                        # לא כשגלית מלמדת בעצמה
    _gv=[hx[k] for k in hx if k[3]=="גלית" and k[1]==(3,h)]
    _gh=[b for (c2,h2),b in gj.items() if h2==h]
    if _gv and _gh: m.Add(sum(_gv)+sum(_gh)<=1)
_gx=[hx[k] for k in hx if k[3]=="גלית"]
m.Add(sum(_gx)+sum(gj.values())<=CAP["גלית"])       # נספר במכסה

# אלי: נוכחות מוגברת בכיתה שלו - תנ"ך ורב מלל בז אלי
eli_own=[hx[("ז אלי",s2,sj,"אלי")] for s2 in HSLOTS
         for (sj,t) in pairs["ז אלי"] if t=="אלי" and sj in ('תנ"ך',"רב מלל","חינוך")
         and ("ז אלי",s2,sj,"אלי") in hx]
_all_eli=[hx[(c,s2,sj,"אלי")] for c in HCLASSES for s2 in HSLOTS
          for (sj,t) in pairs[c] if t=="אלי" and (c,s2,sj,"אלי") in hx]
# אלי: 8 שעות בכיתתו, 6 בז נעמי (תנ"ך+היסטוריה), 4 בח גלית, 2 מגמות = 20
_eli_own=[hx[("ז אלי",s2,sj,"אלי")] for s2 in HSLOTS for (sj,t) in pairs["ז אלי"] if t=="אלי" and ("ז אלי",s2,sj,"אלי") in hx]
_eli_nmi=[hx[("ז נעמי",s2,sj,"אלי")] for s2 in HSLOTS for (sj,t) in pairs["ז נעמי"] if t=="אלי" and ("ז נעמי",s2,sj,"אלי") in hx]
# אלי לא יכול להיות בח גלית בשעה שביעית (רביעי - גיאוגרפיה). עדיף שהשעה
# תעבור ליום אחר (למשל חמישי) ולא שמורה שאינו מחנך ייכנס במקומו. בקשת המנהל 03.09.
for _k7 in [k for k in hx if k[0]=="ח גלית" and k[3]=="אלי" and k[1][1]==7]:
    m.Add(hx[_k7]==0)
_REL=set(os.environ.get("REL","").split(","))
_ch=[hx[("ז אלי",s2,"חינוך","אלי")] for s2 in HSLOTS if ("ז אלי",s2,"חינוך","אלי") in hx]

_tn=[hx[("ז אלי",s2,'תנ"ך',"אלי")] for s2 in HSLOTS if ("ז אלי",s2,'תנ"ך',"אלי") in hx]
if _tn: m.Add(sum(_tn)==2)          # תנ"ך של כיתתו - אלי
_rm=[hx[("ז אלי",s2,"רב מלל","אלי")] for s2 in HSLOTS if ("ז אלי",s2,"רב מלל","אלי") in hx]
if _rm: m.Add(sum(_rm)==3)

# ---- שיעורים משותפים לשתי כיתות ט (ספרות של נעמי, ושיעור של תמיר בשישי) ----
T9=[c for c in HCLASSES if GRADE[c]=="ט"]
litS={}; tjS={}
# ספרות נעמי: שעה נפרדת בכל כיתת ט (לא מאוחד) - האכיפה הכמותית ב-rules_rm
# שיעור כפול: תמיר מלמד את שתי כיתות ט יחד בשעה אחת בשישי (2 מהמכסה)
for s2 in [(5,h) for h in (1,3,4)]:
    subs={sj for (sj,t) in pairs[T9[0]] if t=="תמיר"} & {sj for (sj,t) in pairs[T9[1]] if t=="תמיר"}
    for sj in sorted(subs):
        kk=[(c,s2,sj,"תמיר") for c in T9]
        if all(k in hx for k in kk):
            b=m.NewBoolVar(f"tj{s2}{sj}")
            for k in kk: m.Add(hx[k]==1).OnlyEnforceIf(b)
            tjS[(s2,sj)]=b
m.Add(sum(tjS.values())==0)   # בוטל: תמיר בשישי רק עם כיתתו

# מורה אחד בכל רגע (כולל מול היסודי)
for s in HSLOTS:
    for t in set(CAP):        # ספורט שכבתי = שתי כיתות יחד, מנוהל ע"י hpe
        v=[hx[(c,s,sj,t)] for c in HCLASSES for (sj,tt) in pairs[c] if tt==t and (c,s,sj,t) in hx]
        if not v: continue
        allow=[]
        if t=="נעמי" and s in litS: allow.append(litS[s])
        if t=="תמיר":
            allow += [b for (ss,sj2),b in tjS.items() if ss==s]
            if s==(5,2): allow.append(1)          # שירה בציבור כפולה
        for _j in JOINT:                          # שיעור משותף (hdata.JOINT): מורה אחד, כמה כיתות
            if t==_j["teacher"] and s==(_j["day"],_j["hour"]): allow.append(len(_j["classes"])-1)
        m.Add(sum(v)<=1+sum(allow)) if allow else m.Add(sum(v)<=1)
for _j in JOINT:                                  # השיעור המשותף מתקיים בכל הכיתות שלו
    for _c in _j["classes"]:
        _k=(_c,(_j["day"],_j["hour"]),_j["subject"],_j["teacher"])
        if _k in hx: m.Add(hx[_k]==1)
        else: print(f"JOINT: אין משתנה ל-{_k} (המקצוע/המורה לא בתוכנית של הכיתה)")
# תקרות מורים
for t,cap in CAP.items():
    v=[hx[(c,s,sj,t)] for c in HCLASSES for s in HSLOTS for (sj,tt) in pairs[c] if tt==t and (c,s,sj,t) in hx]
    if v: m.Add(sum(v)<=cap)   # CAP הוא תקציב החטיבה בלבד
# מתמטיקה ז: הדר 8 שעות (4+4), שני+חמישי בלבד; בשלישי ש5 אלי נכנס לכיתתו (זמני)
hadar=[hx[(c,s,"מתמטיקה","הדר")] for c in HCLASSES for s in HSLOTS if (c,s,"מתמטיקה","הדר") in hx]
# הדר: בדיוק יומיים, בכל יום 2 שעות בכל כיתת ז (2+2)
for _c in [c for c in HCLASSES if GRADE[c]=="ז"]:
    _tot=[hx[(_c,s,"מתמטיקה","הדר")] for s in HSLOTS if (_c,s,"מתמטיקה","הדר") in hx]
    if _tot: m.Add(sum(_tot)==4)

hd_act={d:m.NewBoolVar(f"hd_day{d}") for d in range(5)}
for d in range(5):
    _v=[hx[(_c2,(d,h),"מתמטיקה","הדר")] for _c2 in HCLASSES if GRADE[_c2]=="ז"
        for h in range(1,HDAY[d]+1) if (_c2,(d,h),"מתמטיקה","הדר") in hx]
    if _v:
        for _vv in _v: m.Add(_vv<=hd_act[d])
        _min=1 if d==2 else 2                     # בשלישי מותר שעה אחת (ש5 בלבד קיימת לז)
        m.Add(sum(_v)>=_min*hd_act[d])
    else: m.Add(hd_act[d]==0)
m.Add(sum(hd_act.values())<=3)

# "חסר מורה": רק בט אסיף, רק בשישי, בדיוק 4 שעות
# ט אסיף בשישי: אסיף בחופש -> בדיוק 4 שעות חסרות
# בט אסיף חסר מורה נרשם כחינוך בלבד (miss_hinuch)
for _k in [k for k in hx if k[0]==_MC and k[3]=="חסר מורה" and k[2]!="חינוך" and k[1][0]!=5]:
    m.Add(hx[_k]==0)
# אנגלית=גלית ושפה=נעמי/אסיף - חסר מורה אסור בהן (no_miss_eng)
for _k in [k for k in hx if k[3]=="חסר מורה" and k[2] in ("אנגלית","שפה")]:
    m.Add(hx[_k]==0)
# שעת גיבוש שכבת ט: שישי ש1, שתי כיתות ט יחד - אין שיעור רגיל במשבצת
for _c9g in T9: m.Add(hfree[(_c9g,(5,1))]==1)
# ט תמיר: שישי מלא - ש2-4 מאוישות (עם הגיבוש בש1 = 4 שעות, גם אחרי שהכיתה
# ויתרה על שעה שבועית). כך ההורדה נופלת באמצע השבוע ולא בשישי.
for _h9 in (3,4): m.Add(hfree[("ט תמיר",(5,_h9))]==0)
# שישי: "חסר מורה" רק בכיתות FRIDAY_COVER (hdata), בדיוק miss שעות - המלווה נכנס בפועל,
# והשעות נרשמות כחסר מורה במודל כדי שעדיין ייספרו לתוכנית הלימודים של הכיתה.
for _c,_fc in FRIDAY_COVER.items():
    _miss_fri=[hx[k] for k in hx if k[3]=="חסר מורה" and k[0]==_c and k[1][0]==5]
    if _miss_fri: m.Add(sum(_miss_fri)==_fc["miss"])
for _k in [k for k in hx if k[3]=="חסר מורה" and k[1][0]==5 and k[0] not in FRIDAY_COVER]:
    m.Add(hx[_k]==0)                      # בשאר הכיתות אין חוסר בשישי
# שלישי: כל הכיתות עד שעה 6 - מותר "חסר מורה" בקנס
for _k in [k for k in hx if k[3]=="חסר מורה" and k[1][0]!=5 and not (k[1][0]==2 and k[1][1] in (5,6))
]:
    m.Add(hx[_k]==0)                               # חסר מורה: שלישי 5-6 (בקנס) או שישי ט אסיף
MISSING=[hx[k] for k in hx if k[3]=="חסר מורה" and k[1][0]!=5]
for c in HCLASSES:
    _lt=5 if GRADE[c] in "זח" else 6
    for h in range(1,_lt+1): m.Add(hfree[(c,(2,h))]==0)
    if GRADE[c] in "זח" and c not in TUE6_STAY: m.Add(hfree[(c,(2,6))]==1)     # סוף יום המגמות (חריגים: hdata.TUE6_STAY)

# (הבלוקים הועברו ל-rules.py: tamir_subjects, leah, het_monday5, track_day, sifrut_historia, thursday_67)

# (תמיר בשישי רק עם כיתתו: rules.py tamir_friday_own)

# שירה בציבור: יום שישי שעה 2, כל החטיבה יחד באולם חדר האוכל
for c in HCLASSES:
    for s2 in HSLOTS:
        _sg = "שיר" if HHOME[c]=="אלי" else ("חסר מורה" if c=="ט אסיף" else HHOME[c])
        k=(c,s2,"שירה בציבור",_sg)
        if k in hx: m.Add(hx[k]==(1 if s2==(5,2) else 0))

# יום שישי: עדיף מחנך הכיתה, אחרת המחנך המקביל
GH2={"ז":["נעמי","אלי"],"ח":["גלית"],"ט":["תמיר","אסיף"]}
fri=[]
for c in HCLASSES:
    for h in range(1,5):
        fri += [hx[(c,(5,h),sj,t)] for (sj,t) in pairs[c]
                if t in GH2[GRADE[c]] and (c,(5,h),sj,t) in hx]

# סידור חדר אוכל: המחנך/ת עם הכיתה בשעה 5, פעם בשבוע, כל כיתה ביום אחר (לא שישי)
duty={}
for c in HCLASSES:
    for d in range(5):
        duty[(c,d)]=m.NewBoolVar(f"duty{c}{d}")
        k=(c,(d,5),"חינוך",HHOME[c])
        opts=[hx[(c,(d,5),sj,t)] for (sj,t) in pairs[c] if t==HHOME[c] and (c,(d,5),sj,t) in hx]
        if opts: m.Add(sum(opts)>=1).OnlyEnforceIf(duty[(c,d)])
        else:    m.Add(duty[(c,d)]==0)
    m.Add(sum(duty[(c,d)] for d in range(5))==1)
for d in range(5):
    m.Add(sum(duty[(c,d)] for c in HCLASSES)<=1)
# (עבר ל-rules.py: duty_days)

# אסיף מלמד בשישי עם הכיתה שלו (לפחות שעתיים)
asif_fri=[hx[("ט אסיף",(5,h),sj,"אסיף")] for h in (1,3,4)
          for (sj,t) in pairs["ט אסיף"] if t=="אסיף" and ("ט אסיף",(5,h),sj,"אסיף") in hx]
if asif_fri: m.Add(sum(asif_fri)>=2)

# ==== חלוקת רב מלל ותנ"ך בכיתות ט (rules_rm) ====
# אסיף: שעת החינוך השנייה שלו בשעה שישית
# (עבר ל-rules.py: asif_tue5)
# רב מלל ט בוטל - הוחלף בהיסטוריה/ספרות
_v=[hx[("ט תמיר",s2,'תנ"ך',"תמיר")] for s2 in HSLOTS if ("ט תמיר",s2,'תנ"ך',"תמיר") in hx]
if _v: m.Add(sum(_v)==2)

# ח גלית: שעת החינוך הנוספת = שעה שביעית עם גלית (galit_h7)
_g6=("ח גלית",(1,6),"חינוך","גלית")
if _g6 in hx: m.Add(hx[_g6]==1)   # חינוך עם גלית בסוף יום שני (ש6)

# ח גלית: מינימום 5 שעות לימוד בכל יום א-ה (hg_min)
# אלי לא מלמד בשכבת ט כלל (no_eli_9); תנ"ך ט אסיף = תמיר
for _k in [k for k in hx if k[0] in T9 and k[3]=="אלי"]:
    m.Add(hx[_k]==0)
_v9=[hx[k] for k in hx if k[0]=="ט אסיף" and k[2]=='תנ"ך' and k[3]=="תמיר"]
if _v9: m.Add(sum(_v9)==2)
# מאמי: מלמדת רק חמישי 5-6, עד שעתיים (mami_thu)
for _k in [k for k in hx if k[3]=="מאמי" and k[1] not in ((4,5),(4,6))]:
    m.Add(hx[_k]==0)
_mv2=[hx[k] for k in hx if k[3]=="מאמי"]
if _mv2: m.Add(sum(_mv2)<=2)

# תנ"ך של לייה בח גלית: שיעור כפול רצוף (leah_double)
_ld=[]
for _d in range(6):
    for _h in range(1,HDAY[_d]):
        _a=("ח גלית",(_d,_h),'תנ"ך',"לייה"); _b2=("ח גלית",(_d,_h+1),'תנ"ך',"לייה")
        if _a in hx and _b2 in hx:
            _pv=m.NewBoolVar(f"ld{_d}{_h}")
            m.Add(hx[_a]+hx[_b2]==2).OnlyEnforceIf(_pv)
            _ld.append(_pv)
if _ld: m.Add(sum(_ld)==1)

# ראשון ש5 וחמישי ש5 חייבים שיעור (h5_pin)
m.Add(hfree[("ח גלית",(0,5))]==0)
m.Add(hfree[("ח גלית",(4,5))]==0)
for _d in range(5):
    _occ=[m.NewBoolVar(f"hgm{_d}{_h}") for _h in range(1,HDAY[_d]+1)]
    for _h,_b in zip(range(1,HDAY[_d]+1),_occ):
        m.Add(hfree[("ח גלית",(_d,_h))]+_b==1)
    m.Add(sum(_occ)>=min(4,HDAY[_d]))   # מינימום 4 (30 שעות שבועיות לא מאפשרות 5 בכל יום)

# ח גלית: שישי מלא - כל 4 השעות עם מורה (galit_fri_full)
for _h in range(1,5):
    m.Add(hfree[("ח גלית",(5,_h))]==0)

# מקצועות ליבה: לפחות שיעור כפול אחד בשבוע (שתי שעות רצופות)
CORE=["מתמטיקה","אנגלית","שפה","מדעים"]
for c in HCLASSES:
    for subj in CORE:
        if NEED[subj][GRADE[c]]<2: continue
        ps=[]
        for d in range(6):
            for h in range(1,HDAY[d]):
                a=[hx[(c,(d,h),subj,t)] for (sj,t) in pairs[c] if sj==subj and (c,(d,h),subj,t) in hx]
                b=[hx[(c,(d,h+1),subj,t)] for (sj,t) in pairs[c] if sj==subj and (c,(d,h+1),subj,t) in hx]
                if a and b:
                    pv=m.NewBoolVar(f"dbl{c}{subj}{d}{h}")
                    m.Add(sum(a)==1).OnlyEnforceIf(pv); m.Add(sum(b)==1).OnlyEnforceIf(pv)
                    ps.append(pv)
        if ps: m.Add(sum(ps)>=1)

# החטיבה מסיימת לא לפני שעה 5 (למעט שישי שהוא בן 4 שעות)
vend={}
for c in HCLASSES:
    for d in range(5):
        last = 6 if d==2 else min(5,HDAY[d])
        for h in range(1,last+1):
            if d==2 and GRADE[c]=="ט": m.Add(hfree[(c,(d,h))]==0)   # ט: שלישי מלא עד 6
            else:
                _w = 2500 if d==2 else 1               # שלישי כמעט-חובה לשאר
                b=m.NewBoolVar(f"ve{c}{d}{h}"); m.Add(hfree[(c,(d,h))]<=b); vend[(c,d,h,_w)]=b

# אין חלונות באמצע היום - חלון רק בסוף
for c in HCLASSES:
    for d in range(6):
        for h in range(1,HDAY[d]):
            if d==5 and h==1 and GRADE[c]=="ט": continue   # שישי ש1 ט: שעת גיבוש (לא חלון)
            m.AddImplication(hfree[(c,(d,h))], hfree[(c,(d,h+1))])

# פיזור: לא יותר מ-2 שעות של אותו מקצוע ביום (חוץ ממגמות/ספורט)
for c in HCLASSES:
    for subj in NEED:
        if subj in ("מגמות","חינוך גופני"): continue
        for d in range(6):
            v=[hx[(c,(d,h),subj,t)] for h in range(1,HDAY[d]+1) for (sj,t) in pairs[c] if sj==subj and (c,(d,h),subj,t) in hx]
            if v: m.Add(sum(v)<=SPREAD_EXC.get((c,subj,d),2))   # hdata.SPREAD_EXC: חריגים (כיתה, מקצוע, יום) -> תקרה
# עדיף לסיים מוקדם: קנס על שעות מאוחרות
late=[]
for c in HCLASSES:
    for (d,h) in HSLOTS:
        if h>=6: late.append(hfree[(c,(d,h))].Not())
# עדיף מורה אחד למקצוע בכיתה - למזער פיצול
split=[]
for c in HCLASSES:
    for subj in NEED:
        if subj in ("מגמות","חינוך גופני","חינוך"): continue
        ts=sorted({t for (sj,t) in pairs[c] if sj==subj})
        if len(ts)<2: continue
        us=[]
        for t in ts:
            u=m.NewBoolVar(f"u{c}{subj}{t}")
            v=[hx[(c,s,subj,t)] for s in HSLOTS if (c,s,subj,t) in hx]
            if v:
                m.AddMaxEquality(u,v); us.append(u)
        if us:
            n=m.NewIntVar(0,len(us),f"n{c}{subj}"); m.Add(n==sum(us)); split.append(n)

# עדיף שהמחנך/ת ילמד/תלמד רב מלל בכיתה שלו/ה
own=[hx[(c,s,"רב מלל",HHOME[c])] for c in HCLASSES for s in HSLOTS
     if (c,s,"רב מלל",HHOME[c]) in hx]
# עדיף מחנך מאותה שכבה (המקביל) על פני מורה משכבה אחרת
GH={"ז":["נעמי","אלי"],"ח":["גלית"],"ט":["תמיר","אסיף"]}
same=[]
for c in HCLASSES:
    for (sj,t) in pairs[c]:
        if sj in ("מגמות","חינוך גופני","חינוך"): continue
        if t in GH[GRADE[c]]:
            same += [hx[(c,s,sj,t)] for s in HSLOTS if (c,s,sj,t) in hx]
OBJ_H=(9500*sum(MISSING)+sum(400*_k[3]*_v for _k,_v in vend.items())+5*sum(late) - 80*sum(eli_own) - 150*sum(fri) - 50*sum(hadar) - 200*sum(own) - 120*sum(same) + 60*sum(split))
# חייב למלא בדיוק את מספר השעות -> hfree נקבע ע"י האילוצים


# ================= קישור צולב: מורה אחד בכל רגע =================
_ET=set(k[2] for k in x); _HT=set(k[3] for k in hx)
CROSS=sorted(_ET & _HT)
_nlink=0
for _t in CROSS:
    for _d in range(6):
        for _h in range(1,MAXH+1):
            _ev=[x[k] for k in x  if k[2]==_t and k[1]==(_d,_h)]
            _hv=[hx[k] for k in hx if k[3]==_t and k[1]==(_d,_h)]
            if _ev and _hv:
                m.Add(sum(_ev)+sum(_hv)<=1); _nlink+=1
print(f"קישור צולב: {len(CROSS)} מורים משותפים, {_nlink} אילוצי בו-זמניות")
# ---- מעגלי שיח גם בחטיבה: מי שבקבוצת שני לא מלמד/ת בשני בשעות המפגש, ומי שבקבוצת שלישי - לא בשלישי (07.12).
#      עד עכשיו הקבוצה נבדקה רק מול היסודי, ולכן לייה הועברה לקבוצת שני בזמן התנ"ך שלה בח גלית.
_ncir=0
for _t in [t for t in ALLC if t in CIRCLE_FREE]:   # רק מי שמותר לו להחליף קבוצה (השאר - נעולים כמו בחטיבה, hebusy)
    for _k in [k for k in hx if k[3]==_t and k[1][0] in (1,2) and k[2]!="מגמות"]:
        _d,_h=_k[1]
        if _d==1 and ("m",_h) in blkh: m.Add(hx[_k]+blkh[("m",_h)]+gm[_t]<=2); _ncir+=1
        if _d==2 and ("u",_h) in blkh: m.Add(hx[_k]+blkh[("u",_h)]+gm[_t].Not()<=2); _ncir+=1
print(f"מעגלי שיח מול החטיבה: {_ncir} אילוצים")

# ---- תקרה כוללת אמיתית (יסודי+חטיבה) למורים המשותפים ----
_MAG={"אסיף":4,"אלי":2,"חסן":6,"שרית":2,"רובי":2,"מאמי":4,"יעל":4,"חגית":2,"אופיר":2,"תמיר":4}   # תמיר: 24 כולל 4 שעות ליווי מגמות (המנהל 08.12)
_QUOTA={"אלי":20,"גלית":20,"נעמי":20,"צבי":12,"רובי":6}          # חטיבה בלבד
_QUOTA.update({_t:MAXQ2[_t] for _t in ("תמיר","מרים","לייה","אסיף","שרית","חסן")})  # MAXQ2 = מקור אחד
_TOTCAP={t:q-_MAG.get(t,0) for t,q in _QUOTA.items()}   # מכסה פחות שעות המגמה
for _t,_capv in _TOTCAP.items():
    _ev=[x[k] for k in x  if k[2]==_t]
    _hv=[hx[k] for k in hx if k[3]==_t]
    if _ev or _hv: m.Add(sum(_ev)+sum(_hv)<=_capv)   # המשרה הכוללת (יסודי + חטיבה, בלי שעות המגמה)

# ---- TCONS: אילוצי מורים אישיים (data2.TCONS) - מקור אחד, יסודי + חטיבה יחד ----
# ההגדרות עצמן בטבלה; כאן רק ההחלה הגנרית. להוסיף אילוץ למורה = שורה ב-data2.
import collections as _tc
_TV=_tc.defaultdict(list)                        # (מורה,(יום,שעה)) -> משתני שיבוץ בשני בתי הספר
for _k,_v in x.items():  _TV[(_k[2],_k[1])].append(_v)
for _k,_v in hx.items(): _TV[(_k[3],_k[1])].append(_v)
_ntc=0
def _tc_zero(vs):
    global _ntc
    for _v in vs: m.Add(_v==0); _ntc+=1   # שעה/כיתה חסומה למורה (אילוצי המורה)
for _t,_cf in TCONS.items():
    _busyx=set(_cf.get("busy_extra",[]))|set(_HEV.get(_t,[]))|set(EVENTS2.get(_t,[]))|set(UNAVAIL2.get(_t,[]))
    _dayb=[]
    for _d in range(6):
        for _h in range(1,MAXH+1):
            if (_h>_cf.get("max_hour",99) or _h>_cf.get("day_until",{}).get(_d,99)
                    or (_d,_h) in _cf.get("no_slots",[])):
                _tc_zero(_TV.get((_t,(_d,_h)),[]))
        if _cf.get("no_last"):                   # השעה האחרונה לפי אורך היום בכל בית ספר
            _tc_zero([x[k] for k in x if k[2]==_t and k[1]==(_d,DAY_HOURS[_d])])
            _tc_zero([hx[k] for k in hx if k[3]==_t and k[1]==(_d,HDAY[_d])])
        for _sj in _cf.get("no_last_subject",[]):
            _tc_zero([hx[k] for k in hx if k[3]==_t and k[2]==_sj and k[1]==(_d,HDAY[_d])])
        _dv=[v for _h in range(1,MAXH+1) for v in _TV.get((_t,(_d,_h)),[])]
        if _dv and _d in _cf.get("day_range",{}):          # שעות ביום מסוים: (מינימום, מקסימום)
            _lo,_hi=_cf["day_range"][_d]; m.Add(sum(_dv)>=_lo); m.Add(sum(_dv)<=_hi)
        if _dv and "max_per_day" in _cf: m.Add(sum(_dv)<=_cf["max_per_day"])
        if "max_days" in _cf:
            _b=m.NewBoolVar(f"tcd_{_t}_{_d}"); _dayb.append(_b)
            for _v in _dv: m.Add(_v<=_b)
        if "min_per_day" in _cf and _dv:
            _tot=m.NewIntVar(0,len(_dv),f"tct_{_t}_{_d}"); m.Add(_tot==sum(_dv))
            _u=m.NewBoolVar(f"tcu_{_t}_{_d}")
            # יום עבודה: לפחות כמה שעות
            m.Add(_tot>=_cf["min_per_day"]).OnlyEnforceIf(_u); m.Add(_tot==0).OnlyEnforceIf(_u.Not())
        if _cf.get("no_gaps") or "max_gap" in _cf:
            _busy={}
            for _h in range(1,MAXH+1):
                if (_cf.get("no_gaps") or _cf.get("events_busy")) and (_d,_h) in _busyx: _busy[_h]=1; continue   # אירוע = תפוס, לא חלון
                _vv=_TV.get((_t,(_d,_h)),[])
                if not _vv: continue
                _b=m.NewBoolVar(f"tcb_{_t}_{_d}_{_h}"); m.AddMaxEquality(_b,_vv); _busy[_h]=_b
            _hs=sorted(_busy)
            _mg=0 if _cf.get("no_gaps") else _cf["max_gap"]
            for _i in range(len(_hs)):
                for _j in range(_i+1,len(_hs)):
                    if _hs[_j]-_hs[_i]-1<=_mg: continue      # חלון באורך מותר
                    _between=[_busy[_hs[_kk]] for _kk in range(_i+1,_j)]
                    if any(isinstance(_e,int) for _e in _between): continue   # אירוע באמצע = אין חלון
                    _e1,_e2=_busy[_hs[_i]],_busy[_hs[_j]]
                    if isinstance(_e1,int) and isinstance(_e2,int): continue    # שני אירועים - אין מה לאכוף
                    _lhs=(0 if isinstance(_e1,int) else _e1)+(0 if isinstance(_e2,int) else _e2)
                    _rhs=1-(1 if isinstance(_e1,int) else 0)-(1 if isinstance(_e2,int) else 0)
                    m.Add(_lhs-sum(_between)<=_rhs)
    if _dayb: m.Add(sum(_dayb)<=_cf["max_days"])   # עד כמה ימי עבודה בשבוע
    # שעות לפי כיתה (כולל שישי), כיתות מותרות, תקרה יומית ביסודי, רצף, יום חובה
    if "splits" not in RELAX:
        for _c,(_lo,_hi) in _cf.get("class_hours",{}).items():
            _cv=[x[k] for k in x if k[2]==_t and k[0]==_c]+[hx[k] for k in hx if k[3]==_t and k[0]==_c and k[2]!="מגמות"]
            _cx=sum(1 for (cc,ss),tt in fixed.items() if tt==_t and cc==_c)
            if not _cv: continue
            if _lo: m.Add(sum(_cv)>=_lo-_cx)   # לפחות כך וכך שעות של המורה בכיתה
            if _hi is not None: m.Add(sum(_cv)<=_hi-_cx)   # לכל היותר כך וכך שעות של המורה בכיתה
    if _cf.get("only_classes"):
        _tc_zero([x[k] for k in x if k[2]==_t and k[0] not in _cf["only_classes"] and k[0] not in _cf.get("class_hours",{})])
    for _d,_n in _cf.get("elem_day_max",{}).items():
        _ev=[x[k] for k in x if k[2]==_t and k[1][0]==_d]
        if _ev: m.Add(sum(_ev)<=_n)   # תקרת שעות ביסודי באותו יום
    if _cf.get("max_run"):
        _r=_cf["max_run"]
        for _d in range(5):
            for _h in range(1,HDAY[_d]-_r+1):
                _w=[_TV.get((_t,(_d,_h+_i)),[]) for _i in range(_r+1)]
                if all(_w): m.Add(sum(v for w in _w for v in w)<=_r)   # לא יותר מדי שעות הוראה ברצף
    if "must_day" in _cf:
        _mb=m.NewBoolVar(f"tcm_{_t}")
        for _v in [v for _h in range(1,MAXH+1) for v in _TV.get((_t,(_cf["must_day"],_h)),[])]: m.Add(_v<=_mb)
        for _d in range(6):
            if _d==_cf["must_day"]: continue
            for _h in range(1,MAXH+1):
                for _v in _TV.get((_t,(_d,_h)),[]): m.Add(_v<=_mb)
        m.Add(sum(v for _h in range(1,MAXH+1) for v in _TV.get((_t,(_cf["must_day"],_h)),[]))>=_mb)   # יום שחייב להיות מימי העבודה
print(f"TCONS: {len(TCONS)} מורים, {_ntc} משבצות חסומות")

# ---- PARALLEL_EQ: כיתות מקבילות - אותו סך שעות שבועי (לא חייבות לסיים יחד) ----
import collections as _cl
_bygrade=_cl.defaultdict(list)
for _c in HCLASSES: _bygrade[GRADE[_c]].append(_c)
_neq=0
for _g,_cs in _bygrade.items():
    if len(_cs)<2: continue
    _tot=[]
    for _c in _cs:
        _v=[hx[k] for k in hx if k[0]==_c]
        _iv=m.NewIntVar(0,45,f"pq_{_c}")
        m.Add(_iv==sum(_v)); _tot.append(_iv)
    # ההפרש המותר = ההפרש בין תוכניות הלימודים של הכיתות (ט תמיר: שעה אחת פחות)
    _plan={_c:sum(OVR.get((_c,_sj),_per[_g]) for _sj,_per in NEED.items() if _per[_g] or (_c,_sj) in OVR)
           for _c in _cs}
    for _i in range(1,len(_tot)):
        m.Add(_tot[_i]-_tot[0]==_plan[_cs[_i]]-_plan[_cs[0]]); _neq+=1
print(f"שוויון מקבילות: {_neq} אילוצים")

# ---- WARM START: רמז מהפתרון הקודם -> פתרון מהיר בהרבה ----
_H={}
try:
    _pE=json.load(io.open("sol_J.json",encoding="utf-8"))
    for k,v in x.items():
        _c,(_d,_h),_t = k
        _H[v.Index()]=(v, 1 if _pE.get(_c,{}).get(f"{_d},{_h}")==_t else 0)
    _pH=json.load(io.open("sol_hat.json",encoding="utf-8"))
    for k,v in hx.items():
        _c,(_d,_h),_sj,_t = k
        _H[v.Index()]=(v, 1 if _pH.get(_c,{}).get(f"{_d},{_h}")==f"{_sj} – {_t}" else 0)
    for _vv,_val in _H.values(): m.AddHint(_vv,_val)
    print(f"warm start: {len(_H)} רמזים")
except Exception as _e:
    print("ללא warm start:",_e)

# ================= יציבות: לשנות כמה שפחות מול המערכת המפורסמת =================
# baseline_J/hat.json = הפתרון שהמורים רואים. כל תא שמאבד את המורה שהיה בו
# עולה STAB נקודות. כך שינוי מבוקש מזיז רק מה שהכרחי, במקום לבנות הכול מחדש
# (אילוץ קטן על ד' הזיז 132 תאים כשהפותר היה חופשי). הקובץ מתעדכן רק
# באישור (approve.py). STAB=0 מבטל.
STAB=int(os.environ.get("STAB","80"))
_stab=[]; _lock=[]
if STAB:
    try:
        _bE=json.load(io.open("baseline_J.json",encoding="utf-8"))
        for k,v in x.items():
            _c,(_d,_h),_t=k
            if _bE.get(_c,{}).get(f"{_d},{_h}")==_t: _stab.append(1-v)
        _bH=json.load(io.open("baseline_hat.json",encoding="utf-8"))
        for k,v in hx.items():
            _c,(_d,_h),_sj,_t=k
            if _bH.get(_c,{}).get(f"{_d},{_h}")==f"{_sj} – {_t}": _stab.append(1-v)
        # שעות התל"ן החצויות: גם הן צריכות יציבות. בלי זה כל הרצה מחדש הזיזה
        # אותן שעה קדימה/אחורה (לפתרון שקול), והדיף הראה "שינויים" בלי סיבה.
        try:
            _bT=json.load(io.open("baseline_tln.json",encoding="utf-8"))
            for (_c,_s2,_u),v in hf.items():
                _bv=_bT.get(f"{_c}|{_s2[0]},{_s2[1]}","")
                if _bv.startswith("חצי") and _bv.split('חצי תל"ן ')[1].split(" · ")[0]==_u:
                    _stab.append(1-v)
        except FileNotFoundError:
            print('baseline_tln.json חסר - התל"ן החצוי בלי יציבות (יתווסף באישור הבא)')
        # השעות שבהן צופיה מצטרפת לא אנה/א פנינה (co_zofia3): גם הן קפצו בין ריצות
        # שקולות ("+ צופיה" עבר מש3 לש5 בלי סיבה) - לכן גם להן יציבות מול המאושר.
        try:
            _bC=json.load(io.open("baseline_co.json",encoding="utf-8"))
            for (_tag,_sl),_b in co.items():
                if _bC.get(f"{_tag}|{_sl[0]},{_sl[1]}"): _stab.append(1-_b)
        except FileNotFoundError:
            print('baseline_co.json חסר - שעות צופיה המקבילות בלי יציבות (יתווסף באישור הבא)')
        _lock=[1-v for (_c,(_d,_h),_t),v in x.items() if _c in LOCKED_CLASSES and _bE.get(_c,{}).get(f"{_d},{_h}")==_t]
        if _lock: print(f"כיתות נעולות: {len(set(LOCKED_CLASSES))} כיתות, {len(_lock)} תאים (data2.LOCKED_CLASSES)")
        print(f"יציבות: {len(_stab)} תאים מהמערכת המפורסמת, משקל {STAB}")
    except Exception as _e:
        print("ללא יציבות:",_e); _stab=[]

# ================= חוקי מדיניות (rules.py) =================
import rules as _rules
_rules.apply(globals())

# ================= מטרה משולבת + פתרון =================
# פיזור חורים (spread_holes): קנס על כיתה עם יותר מחור אחד
_sp_pen=[]
for _c in CLASSES:
    _hv=[empty[(_c,_s)] for _s in NONFRI if (_c,_s) in empty]
    if _hv:
        _ex=m.NewIntVar(0,32,f"exh_{_c}")
        m.Add(_ex>=sum(_hv)-1)
        _sp_pen.append(_ex)
# עידוד תל"ן בשלישי אחה"צ - יפעת יכולה לכסות את שעות המחסור
_tln_tue=[x[(c,(2,h),'תל"ן')] for c in CLASSES for h in (3,4,5,6)
          if (c,(2,h),'תל"ן') in x]
# יעל: ראשון ורביעי - ב-data2.TLN_DAYS_OFF (היה כאן קבוע)
for _d5 in range(5):                                # יפעת: יום עבודה 0 או 3-6 שעות
    _fd=[v for k,v in hf.items() if k[2]=="יפעת" and k[1][0]==_d5]
    _fd+=[x[(c,(_d5,h),'תל"ן')] for c in CLASSES if c not in ALEF and "יפעת" in TLN_PAIR.get(c,())
          for h in range(1,DAY_HOURS[_d5]+1) if (c,(_d5,h),'תל"ן') in x]
    _fd+=[alef_sub[("יפעת",c,(_d5,h))] for c in ALEF for h in range(1,DAY_HOURS[_d5]+1)
          if ("יפעת",c,(_d5,h)) in alef_sub]
    if _fd:
        _on=m.NewBoolVar(f"yfd{_d5}")
        m.Add(sum(_fd)<=6*_on); m.Add(sum(_fd)>=3*_on)
_HOMEHALF=[]                                        # עדיפות: המחנך/ת מלמד/ת את החצי השני
for (c,s2,u),v in hf.items():
    k3=(c,s2,HOMEROOM[c])
    if k3 in x:
        b3=m.NewBoolVar(f"hh{c}{s2}{u}")
        m.Add(b3<=v); m.Add(b3<=x[k3]); _HOMEHALF.append(b3)
# ================= דוח קיבולת: משבצות פנויות מול שעות נדרשות =================
# חשבון פשוט לפני הפותר. גירעון כאן = INFEASIBLE בטוח; מרווח 0-1 = צפוף.
# CAPONLY=1 מדפיס ויוצא (python capacity.py).
def _capacity_report():
    rows=[]
    # --- מורים ---
    _avail=collections.defaultdict(set); _need=collections.Counter(); _shared=collections.Counter()
    for (_c,_s,_t) in x: _avail[_t].add(_s)
    for (_c,_s),_t in fixed.items(): _avail[_t].add(_s)   # שישי ביסודי - קבוע, לא במשתנים
    for (_c,_s,_sj,_t) in hx: _avail[_t].add(_s)
    for _t,_q in QUOTA.items(): _need[_t]+=sum(_q.values())
    for _c in HCLASSES:
        _g=GRADE[_c]
        for _sj,_per in NEED.items():
            _n=OVR.get((_c,_sj),_per[_g])
            if not _n: continue
            _ts=[t for (sj,t) in pairs[_c] if sj==_sj and t!="חסר מורה"]
            if len(_ts)==1: _need[_ts[0]]+=_n
            else:
                for t in _ts: _shared[t]+=_n
    for _t in sorted(set(_need)|set(_shared)):
        if _t in ("מגמות","שרית + חסן",'תל"ן',"חסר מורה"): continue
        _a=len(_avail.get(_t,())); _n=_need[_t]; _sh=_shared[_t]
        # שעות שישי ביסודי קבועות (המחנך/ת) - נספרות בשני הצדדים, אין צורך לתקן
        _m=_a-_n
        flag="✗ גירעון" if _m<0 else ("⚠ צפוף" if _m<=1 else "")
        if flag: rows.append(f"  {_t:8s} משבצות {_a:3d} | נדרש {_n:3d}"+(f" (+עד {_sh} משותף)" if _sh else "")+f" | מרווח {_m:+d} {flag}")
    # --- כיתות ---
    for _c in CLASSES:
        _slots=sum(DAY_HOURS); _req=sum(QUOTA[t].get(_c,0) for t in QUOTA)+2   # +2 תל"ן
        _m=_slots-_req
        if _m<-3: rows.append(f"  {_c:8s} משבצות {_slots} | יעדי מכסות {_req} (רכים) | פער {_m:+d} ⚠ היעדים גדולים מהשבוע")
    for _c in HCLASSES:
        _g=GRADE[_c]; _req=sum(OVR.get((_c,_sj),_per[_g]) for _sj,_per in NEED.items() if _per[_g] or (_c,_sj) in OVR)
        # משבצות שסגורות בכללים קבועים: ט - חמישי 6-7 (יום המגמות) + שישי ש1 (גיבוש); ז/ח - שלישי ש6 (סוף יום המגמות)
        _closed=3 if _g=="ט" else 1
        _slots=sum(HDAY)-_closed; _m=_slots-_req
        rows.append(f"  {_c:8s} משבצות {_slots} (אחרי כללים קבועים) | תוכנית {_req} | מרווח {_m:+d}"+(" ✗ גירעון" if _m<0 else (" ⚠ צפוף - כל נעילה נוספת עלולה להפיל" if _m<=1 else "")))
    print("קיבולת (משבצות פנויות מול נדרש; רק מקרים צפופים/גירעון):")
    print("\n".join(rows) if rows else "  הכל עם מרווח")
_capacity_report()
if os.environ.get("CAPONLY"): raise SystemExit(0)

# ================= כפתורי ניסוי (משתני סביבה) =================
# FREEZEJ=<קובץ|1>  מקפיא את היסודי על פתרון (1 = baseline_J.json).
# FREEZEH=<קובץ|1>  מקפיא את החטיבה על פתרון (1 = baseline_hat.json).
# PINS=<קובץ json>  נעילות נקודתיות: [{"class":..,"day":0-5,"hour":1-8,"teacher":..,"subject":..(חטיבה),"value":1|0}]
# RULES_OFF=id1,id2 מכבה חוקי מדיניות (rules.py). OVERRIDES=<json> עוקף נתונים (overrides.py).
# כולם לניסויים והצעות (propose.py) - לא לפרסום.
def _freeze(env, default, keys, lab):
    _f=os.environ.get(env)
    if not _f: return
    _sol=json.load(io.open(default if _f=="1" else _f,encoding="utf-8")); _n=0
    for k,v in keys.items():
        _c,(_d,_h)=k[0],k[1]; _want=lab(k)
        if _sol.get(_c,{}).get(f"{_d},{_h}")==_want: m.Add(v==1); _n+=1
    print(f"{env}: {_n} תאים קפואים")
_freeze("FREEZEJ","baseline_J.json",x,lambda k:k[2])
_freeze("FREEZEH","baseline_hat.json",hx,lambda k:f"{k[2]} – {k[3]}")
_PUBL=os.environ.get("PUBLISHED_LAYER","1")!="0"   # שכבת המפורסם (published/): נעילות + כללים של המערכת המפורסמת
_pins=(json.load(io.open("published/pins.json",encoding="utf-8")) if _PUBL and os.path.exists("published/pins.json") else [])
if os.environ.get("PINS"): _pins=_pins+json.load(io.open(os.environ["PINS"],encoding="utf-8"))
if _pins:
    _np=0
    for _p in _pins:
        _c,_d,_h,_t,_v=_p["class"],int(_p["day"]),int(_p["hour"]),_p["teacher"],int(_p.get("value",1))
        _k=(_c,(_d,_h),_p["subject"],_t) if "subject" in _p else (_c,(_d,_h),_t)
        _tab=hx if "subject" in _p else x
        if _k in _tab: m.Add(_tab[_k]==_v); _np+=1
        else: print(f"PINS: אין משתנה ל-{_k} (מורה חסום/לא מלמד שם) - מדלג")
    print(f"PINS: {_np} נעילות")
# EXTRA=<קובץ py>  אילוצים נוספים להצעה: הקובץ רץ כאן עם כל משתני המודל (m, x, hx, hfree, ...).
# EXTRA_OBJ: איברים שההצעה מוסיפה למטרה (רך) - רשימה ריקה כברירת מחדל
EXTRA_OBJ=[]
if _PUBL and os.path.exists("published/extra.py"):
    exec(compile(io.open("published/extra.py",encoding="utf-8").read(), "published/extra.py", "exec"))
    print("EXTRA: published/extra.py (המערכת המפורסמת) הוחל")
if os.environ.get("EXTRA"):
    exec(compile(io.open(os.environ["EXTRA"],encoding="utf-8").read(), os.environ["EXTRA"], "exec"))
    print(f"EXTRA: {os.environ['EXTRA']} הוחל")
_nexc=modelkit.apply_exceptions(m,_EXC)
if _nexc: print(f"חריגים מאושרים: {_nexc} כללים, {len(_EXC['cells'])} תאים (published/exceptions.json)")
if _AUDIT:                       # בדיקת מערכת קיימת מול כל הכללים - בלי לפתור (rulecheck.py)
    import rulecheck; rulecheck.run_audit(globals()); raise SystemExit(0)
m.Minimize(OBJ_E + OBJ_H + 6000*sum(_sp_pen) - 1500*sum(_tln_tue) - 120*sum(_HOMEHALF) + STAB*sum(_stab) + 100000*sum(_lock) + sum(EXTRA_OBJ))
sol=cp_model.CpSolver()
import os as _os, threading as _thr, time as _time
sol.parameters.max_time_in_seconds=float(_os.environ.get("TL","150"))
# עובדים = מספר הליבות (8 עובדים על 4 ליבות = כל אחד בחצי מהירות). WORKERS=<n> לשינוי
sol.parameters.num_workers=int(_os.environ.get("WORKERS",str(max(4,_os.cpu_count() or 4))))
sol.parameters.random_seed=7
# ---- התקדמות + עצירה כשאין שיפור (STALL שניות בלי פתרון טוב יותר; 0 = עד TL) ----
class _Prog(cp_model.CpSolverSolutionCallback):
    def __init__(self): super().__init__(); self.best=None; self.t_best=0.0; self.n=0
    def on_solution_callback(self):
        _o=self.objective_value; self.n+=1
        if self.best is None or _o<self.best-0.5:
            self.best=_o; self.t_best=self.wall_time
            _h=sum(self.value(v) for v in empty.values())
            print(f"  פתרון #{self.n}: אחרי {self.wall_time:.0f} שנ' · חוסרים ביסודי {_h} · ציון {_o:.0f} · גבול תחתון {self.best_objective_bound:.0f}",flush=True)
_prog=_Prog(); _STALL=float(_os.environ.get("STALL","120")); _done=[False]
def _watch():
    _t0=_time.time()
    while not _done[0]:
        _time.sleep(3)
        if _STALL and _prog.best is not None and (_time.time()-_t0)-_prog.t_best>_STALL:
            print(f"  אין שיפור {_STALL:.0f} שנ' - עוצר (הפתרון הטוב נמצא אחרי {_prog.t_best:.0f} שנ')",flush=True)
            sol.stop_search(); break
_t_solve=_time.time()
# ---- HOLES_FIRST=1: שני שלבים. שלב 1 - רק כמה שפחות חוסרים (בעיה פשוטה, לרוב מוכחת עד הסוף).
#      שלב 2 - המטרה המלאה (יציבות, מכסות, העדפות), בלי להוסיף חוסרים, מתחיל מהפתרון של שלב 1.
if _os.environ.get("HOLES_FIRST")=="1":
    _OBJ_FULL=type(m.Proto().objective)(); _OBJ_FULL.copy_from(m.Proto().objective)
    m.Minimize(sum(empty.values()))
    _s1=cp_model.CpSolver(); _s1.parameters.num_workers=sol.parameters.num_workers; _s1.parameters.random_seed=7
    _s1.parameters.max_time_in_seconds=float(_os.environ.get("P1T","180"))
    _st1=_s1.Solve(m)
    if _st1 in (cp_model.OPTIMAL,cp_model.FEASIBLE):
        _h1=int(round(_s1.ObjectiveValue()))
        print(f"שלב 1 (רק חוסרים): {_h1} חוסרים ביסודי - {_s1.StatusName(_st1)}{' (מוכח: אי אפשר פחות)' if _st1==cp_model.OPTIMAL else ''} · {_s1.WallTime():.0f} שנ'",flush=True)
        m.Add(sum(empty.values())<=_h1)
        m.ClearHints()
        _r=_s1.ResponseProto()
        m.Proto().solution_hint.vars.extend(range(len(_r.solution))); m.Proto().solution_hint.values.extend(_r.solution)
    else:
        print("שלב 1 נכשל:",_s1.StatusName(_st1),flush=True)
    m.Proto().objective.copy_from(_OBJ_FULL)
    _left=float(_os.environ.get("TL","150"))-(_time.time()-_t_solve)
    sol.parameters.max_time_in_seconds=max(60.0,_left)
_thr.Thread(target=_watch,daemon=True).start()
st=sol.Solve(m,_prog); _done[0]=True
print(f"זמן פותר: {_time.time()-_t_solve:.0f} שנ' · {_prog.n} פתרונות · עובדים {sol.parameters.num_workers}")
print("status:", sol.StatusName(st))

if st in (cp_model.OPTIMAL,cp_model.FEASIBLE):
    print("obj:",sol.ObjectiveValue(),"empty:",sum(sol.Value(v) for v in empty.values()))
    if _lock: print("כיתות נעולות שזזו:",sum(sol.Value(v) for v in _lock),"תאים")
    print("farm ok:",sum(sol.Value(v) for v in farm),"/",len(farm))
    peh={d:[h for h in range(1,DAY_HOURS[d]+1) if sol.Value(pe[(d,h)])] for d in (0,3)}
    print("ספורט חטיבה: ראשון",peh[0],"| רביעי",peh[3]);print("יום חופש צופיה: חמישי (קבוע)")
    mb=[h for h in range(1,7) if ("m",h) in blkh and sol.Value(blkh[("m",h)])]
    ub=[h for h in range(1,7) if ("u",h) in blkh and sol.Value(blkh[("u",h)])]
    nbh=[h for h in range(1,7) if h in nb and sol.Value(nb[h])]
    io.open("sed_J.json","w",encoding="utf-8").write(json.dumps(
      {"מעגלי שיח שני":mb,"מעגלי שיח שלישי":ub,"ישיבת ניהול שלישי":nbh,
       "קבוצת שני":sorted(t for t in ALLC if sol.Value(gm[t]) and t not in SED_EXEMPT),"קבוצת שלישי":sorted(t for t in ALLC if not sol.Value(gm[t]) and t not in SED_EXEMPT)},ensure_ascii=False,indent=1))
    out={c:{f"{s[0]},{s[1]}":(fixed[(c,s)] if s[0]==5 else
        next((t for t in allowed[c] if (c,s,t) in x and sol.Value(x[(c,s,t)])),"")) for s in SLOTS} for c in CLASSES}
    tlnmap={}
    for c in CLASSES:
        for s2 in NONFRI:
            k=(c,s2,'תל"ן')
            if k in x and sol.Value(x[k]):
                if c in ALEF:
                    other=[sub for sub in ALEF_SUBS if sol.Value(alef_sub[(sub,c,s2)])]
                    tlnmap[f"{c}|{s2[0]},{s2[1]}"]="חגית + "+(other[0] if other else "?")
                else:
                    tlnmap[f"{c}|{s2[0]},{s2[1]}"]=" + ".join(TLN_PAIR[c])
    for (c,s2,u),v in hf.items():
        if sol.Value(v):
            _other=next((t for t in allowed[c] if t!='תל"ן' and (c,s2,t) in x and sol.Value(x[(c,s2,t)])),"?")
            tlnmap[f"{c}|{s2[0]},{s2[1]}"]=f"חצי תל\"ן {u} · חצי שיעור {_other}"
    io.open("tln_map.json","w",encoding="utf-8").write(json.dumps(tlnmap,ensure_ascii=False,indent=1))
    io.open("co_zofia3.json","w",encoding="utf-8").write(json.dumps(
        {tag+"|"+f"{sl[0]},{sl[1]}":1 for (tag,sl),b in co.items() if sol.Value(b)},ensure_ascii=False))
    io.open("sol_J.json","w",encoding="utf-8").write(json.dumps(out,ensure_ascii=False,indent=1))
    io.open("pe_blocks.json","w",encoding="utf-8").write(json.dumps(peh,ensure_ascii=False))
    dev=[]
    for c in CLASSES:
        cnt=collections.Counter(out[c].values())
        for t in sorted(set(list(cnt)+[k for k,v in QUOTA.items() if c in v])):
            g,tg=cnt.get(t,0),QUOTA.get(t,{}).get(c,0)
            if g!=tg: dev.append(f"{c} | {t} | בסדין {tg} | בפועל {g} | {g-tg:+d}")
    io.open("dev_J.txt","w",encoding="utf-8").write("\n".join(dev))
    print("deviations:",len(dev))


# ================= פלט צד החטיבה =================
if st in (cp_model.OPTIMAL,cp_model.FEASIBLE):
    out={}
    for c in HCLASSES:
        out[c]={}
        for s in HSLOTS:
            got=[(sj,t) for (sj,t) in pairs[c] if (c,s,sj,t) in hx and sol.Value(hx[(c,s,sj,t)])]
            out[c][f"{s[0]},{s[1]}"]= (f"{got[0][0]} – {got[0][1]}" if got else "")
    io.open("sol_hat_model.json","w",encoding="utf-8").write(json.dumps(out,ensure_ascii=False,indent=1))   # תוויות המודל (להקפאה מדויקת)
    for _c9g,_f1 in FRIDAY_H1.items():                           # שישי ש1: שעת הגיבוש עוד לא התחילה בפועל -
        if _c9g in out and not out[_c9g].get("5,1"): out[_c9g]["5,1"]="ליווי – "+_f1["teacher"]   # כל כיתה עם מלווה
    for _c9g,_fc in FRIDAY_COVER.items():                        # המלווה נכנס במקום "חסר מורה" בשישי
        for _h5 in range(1,HDAY[5]+1):
            _v5=out[_c9g].get(f"5,{_h5}","")
            if "חסר מורה" in _v5: out[_c9g][f"5,{_h5}"]=_v5.replace("חסר מורה",_fc["teacher"])
    io.open("sol_hat.json","w",encoding="utf-8").write(json.dumps(out,ensure_ascii=False,indent=1))
    peo={f"{DAY_NAMES[d]} ש{h}":g for (g,d,h) in hpe if sol.Value(hpe[(g,d,h)])}
    io.open("duty.json","w",encoding="utf-8").write(json.dumps(
        {c:DAY_NAMES[[d for d in range(5) if sol.Value(duty[(c,d)])][0]] for c in HCLASSES},
        ensure_ascii=False,indent=1))
    io.open("pe_hat.json","w",encoding="utf-8").write(json.dumps(peo,ensure_ascii=False,indent=1))
    _gjo={f"{c}|{3},{h}":"גלית" for (c,h),b in gj.items() if sol.Value(b)}
    io.open("galit_erez.json","w",encoding="utf-8").write(json.dumps(_gjo,ensure_ascii=False))
    # צבי: 15 שעות בתקן, 9 כבר משובצות (5 יסודי + 4 שישי). מצטרף (לא מחליף)
    # לשיעורי הילה בימים שני ושלישי - רק בשעות שאינן מתנגשות עם השיעורים
    # הקבועים שלו (FIXED_LESSONS ב-data.py). מתוך שעות הילה בשני-שלישי,
    # שלוש מתנגשות (שני ש3-4 = ד אינס/ג לייה; שלישי ש3 = ג דניאל) ונשארו
    # בחוץ. יוצא 5 שעות במקום 6 - ר' הערה למנהל.
    ZVI_HILA=[("ח גלית",(1,1)),("ח גלית",(1,2)),
              ("ט תמיר",(2,2)),("ט תמיר",(2,6)),("ט אסיף",(2,4))]
    _zho={f"{_c}|{_s[0]},{_s[1]}":"צבי" for (_c,_s) in ZVI_HILA
          if out[_c].get(f"{_s[0]},{_s[1]}","").endswith("– הילה")   # רק אם באמת השיעור של הילה נשאר שם
          and not any(sol.Value(_v9) for (_c9,_s9,_t9),_v9 in x.items() if _t9=="צבי" and _s9==_s)}   # ולא כשהוא מלמד אז ביסודי (FIXED_FREE)
    io.open("zvi_hila.json","w",encoding="utf-8").write(json.dumps(_zho,ensure_ascii=False))
    _tjo=[{"day":ss[0],"hour":ss[1],"subj":sj} for (ss,sj),b in tjS.items() if sol.Value(b)]
    io.open("tj.json","w",encoding="utf-8").write(json.dumps(_tjo,ensure_ascii=False))
    io.open("viol_report.txt","w",encoding="utf-8").write(chr(10).join(
        [f"מסיים מוקדם: {c} {DAY_NAMES[d]} ש{h}" for (c,d,h,_w2),v in sorted(vend.items()) if sol.Value(v)]) or "אין חריגות")
    print("filled:",sum(1 for c in HCLASSES for s in HSLOTS if out[c][f'{s[0]},{s[1]}']),
          "/",sum(sum(v[GRADE[c]] for v in NEED.values()) for c in HCLASSES))


# ================= fills.json: תאי כיסוי (לצביעה באקסל) =================
if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
    _S=json.load(io.open("sol_J.json",encoding="utf-8"))
    _FILLSET={"אלי","גלית","תמיר","נעמי","צבי","רובי"}
    _fills={}
    for _c in CLASSES:
        for (_d,_h) in SLOTS:
            _t=_S[_c][f"{_d},{_h}"]
            if _t in _FILLSET:
                _fills[f"{_c}|{_d},{_h}"]=_t
    io.open("fills.json","w",encoding="utf-8").write(json.dumps(_fills,ensure_ascii=False,indent=1))
    print("fills:",len(_fills),"תאי כיסוי ממורי חטיבה")
