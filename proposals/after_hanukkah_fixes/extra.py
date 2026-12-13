# תיקונים של מערכת אחרי חנוכה (בקשת המנהל 13.12.2026) - כולם העדפות (רכות); 0 חורים נשאר קשיח (HOLES_FIRST)
import data as _dT
_HOUSE_A=["א אנה","א פנינה","ב אביטל","ב יערה","ג לייה","ג דליה","ג דניאל"]
_HOUSE_B=["ד מירי","ד אינס","ה דני","ה תניה","ו אורנה","ו שרית"]
_HR=lambda c:_dT.HOMEROOM[c]
# 1. בית א: יותר שעות של המחנך/ת בכיתתו/ה
EXTRA_OBJ += [-400*x[k] for k in x if k[0] in _HOUSE_A and k[2]==_HR(k[0])]
# 2. ד אינס: יותר שעות של אינס בכיתתה; בלי אינס בו שרית; בלי פיצולי תל"ן בכיתתה
EXTRA_OBJ += [-400*x[k] for k in x if k[0]=="ד אינס" and k[2]=="אינס"]
EXTRA_OBJ += [3000*x[k] for k in x if k[0]=="ו שרית" and k[2]=="אינס"]
EXTRA_OBJ += [1500*hf[k] for k in hf if k[0]=="ד אינס"]
# 3. המחנך/ת פותח/ת את הבוקר (בתים א+ב)
EXTRA_OBJ += [-2000*x[(c,(d,1),_HR(c))] for c in _HOUSE_A+_HOUSE_B for d in range(5) if (c,(d,1),_HR(c)) in x]
# 4. לפחות שעתיים של המחנך/ת בכיתתו/ה בכל יום עבודה (בתים א+ב) - כל שעה חסרה עולה 1500
for _c in _HOUSE_A+_HOUSE_B:
    for _d in range(5):
        _v=[x[k] for k in x if k[0]==_c and k[2]==_HR(_c) and k[1][0]==_d]
        if len(_v)<2: continue
        _s=m.NewIntVar(0,2,f"hm2_{_c}_{_d}"); m.Add(_s>=2-sum(_v)); EXTRA_OBJ.append(1500*_s)
# 5. יערה: כמה שיותר בא-ב ובכיתתה; לא בו שרית; דניאל במקומה בו שרית
EXTRA_OBJ += [-300*x[k] for k in x if k[2]=="יערה" and k[0][0] in "אב"]
EXTRA_OBJ += [-300*x[k] for k in x if k[2]=="יערה" and k[0]=="ב יערה"]
EXTRA_OBJ += [3000*x[k] for k in x if k[2]=="יערה" and k[0]=="ו שרית"]
_dn=[x[k] for k in x if k[2]=="דניאל" and k[0]=="ו שרית"]
if _dn:
    _dz=m.NewIntVar(0,2,"dan_vs"); m.Add(_dz<=sum(_dn)); EXTRA_OBJ.append(-5000*_dz)
print("after_hanukkah_fixes: 5 בקשות המנהל (רכות) הוחלו")
