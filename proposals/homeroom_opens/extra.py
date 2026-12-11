# מחנך/ת פותח/ת את היום בכיתתו/ה ביסודי - העדפה חזקה (קשיח לכל הימים אינו אפשרי), בקשת המנהל 11.12.2026
import data as _dH
_n=0
for _c in CLASSES:
    _hr=_dH.HOMEROOM.get(_c)
    for _d in range(5):
        _k=(_c,(_d,1),_hr)
        if _k in x: EXTRA_OBJ.append(-2000*x[_k]); _n+=1
print(f"homeroom_opens: {_n} פתיחות יום אפשריות (רך, 2000 לכל אחת)")
