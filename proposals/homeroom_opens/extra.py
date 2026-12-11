# מחנך/ת פותח/ת את היום ביסודי (בקשת המנהל 11.12.2026): רך לכל הימים + קשיח ליערה בראשון ולשרית בשלישי
import data as _dH
for _c in CLASSES:
    _hr=_dH.HOMEROOM.get(_c)
    for _d in range(5):
        _k=(_c,(_d,1),_hr)
        if _k in x: EXTRA_OBJ.append(-2000*x[_k])
for _c,_d in (("ב יערה",0),("ו שרית",2)):
    _k=(_c,(_d,1),_dH.HOMEROOM[_c])
    if _k in x: m.Add(x[_k]==1)
    else: print("homeroom_opens: אין משתנה", _c, _d)
