# -*- coding: utf-8 -*-
"""staff_sync.py - מושך את האילוצים והמשרות שנקבעו בניהול הצוות (gordon-users) אל בניית המערכת.

   המקור: Firestore של gordon-staff, האוסף tcons/<uid> (הנהלה בלבד). אין מסמך = כמו בקבצי המקור.
   הרשומה זהה לזו של cons_sync.py, ולכן ההמרה ל-overrides היא cons_sync.diff - בלי קוד כפול.

   python staff_sync.py pull                 -> app_data/tcons.json (מקומי, ב-.gitignore) + סיכום
   python staff_sync.py diff <שם הצעה>       -> pull + proposals/<שם>/proposal.json (overrides) -> propose.py
   python staff_sync.py diff <שם> --file X   -> ממה שהמנהל העתיק ("כל האילוצים" -> "העתקה לקלוד" בניהול הצוות), בלי מפתח

   גישה: חשבון שירות של gordon-staff עם הרשאת קריאה בלבד (Cloud Datastore Viewer), מפתח JSON
   במשתנה הסביבה GS_KEY (את המפתח מזינים בהגדרות הסביבה - לא בצ'אט ולא בגיט).
   שום דבר כאן לא משנה את המערכת: התוצאה היא הצעה, והיקף ההשפעה מוצג לפני אישור (כללי הברזל)."""
import re, io, json, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PROJECT = "gordon-staff"
URL = f"https://firestore.googleapis.com/v1/projects/{PROJECT}/databases/(default)/documents/tcons?pageSize=300"

def _decode(v):
    if "stringValue" in v: return v["stringValue"]
    if "integerValue" in v: return int(v["integerValue"])
    if "doubleValue" in v: return v["doubleValue"]
    if "booleanValue" in v: return v["booleanValue"]
    if "nullValue" in v: return None
    if "timestampValue" in v: return v["timestampValue"]
    if "mapValue" in v: return {k: _decode(x) for k, x in v["mapValue"].get("fields", {}).items()}
    if "arrayValue" in v: return [_decode(x) for x in v["arrayValue"].get("values", [])]
    return v

def dec_pairs(tc):
    """ניהול הצוות שומר זוגות [יום, שעה] בתוך tcons כ-"יום,שעה" (Firestore לא שומר רשימה בתוך רשימה). כאן חוזרים לזוגות."""
    if not isinstance(tc, dict): return tc
    pair = lambda x: isinstance(x, str) and re.fullmatch(r"\d+,\d+", x)
    return {k: ([[int(a) for a in x.split(",")] for x in v] if isinstance(v, list) and v and all(pair(x) for x in v) else v) for k, v in tc.items()}

def _dec_row(r):
    if "tcons" in r: r["tcons"] = dec_pairs(r["tcons"])
    if isinstance(r.get("base"), dict): r["base"]["tcons"] = dec_pairs(r["base"].get("tcons"))
    return r

def _token():
    key = os.environ.get("GS_KEY")
    if not key: sys.exit("חסר GS_KEY (מפתח JSON של חשבון שירות לקריאה בלבד של gordon-staff) - ראו בראש הקובץ")
    try:
        from google.oauth2 import service_account
        from google.auth.transport.requests import Request
    except ImportError:
        sys.exit("חסרה הספרייה google-auth:  python -m pip install google-auth requests")
    cred = service_account.Credentials.from_service_account_info(json.loads(key), scopes=["https://www.googleapis.com/auth/datastore"])
    cred.refresh(Request()); return cred.token

def pull():
    import urllib.request
    tok = _token(); rows = []; url = URL
    while url:
        req = urllib.request.Request(url, headers={"Authorization": "Bearer " + tok})
        raw = json.load(urllib.request.urlopen(req, timeout=30))
        if "error" in raw: sys.exit("שגיאת Firestore: " + raw["error"].get("message", "?"))
        for d in raw.get("documents", []):
            r = {k: _decode(v) for k, v in d.get("fields", {}).items()}; r["id"] = d["name"].split("/")[-1]
            rows.append(_dec_row(r))
        nt = raw.get("nextPageToken"); url = (URL + "&pageToken=" + nt) if nt else None
    os.makedirs("app_data", exist_ok=True)
    io.open("app_data/tcons.json", "w", encoding="utf-8").write(json.dumps(rows, ensure_ascii=False, indent=1))
    return rows

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd not in ("pull", "diff"): print(__doc__); sys.exit(2)
    if "--file" in sys.argv:
        rows = json.load(io.open(sys.argv[sys.argv.index("--file") + 1], encoding="utf-8"))
        if isinstance(rows, dict) and rows.get("kind") == "gordon-tcons": rows = rows["rows"]     # "העתקה לקלוד" בניהול הצוות
        rows = rows if isinstance(rows, list) else list(rows.values())
        for r in rows: _dec_row(r)
    else:
        rows = pull()
    print(f"ניהול הצוות: {len(rows)} אנשי צוות עם אילוצים/משרה ששונו")
    import cons_sync
    ov, notes = cons_sync.diff(rows)
    n = sum(len(v) for sec in ov.values() for v in sec.values())
    print(f"שינויים מול קבצי המקור: {n}")
    for sec in ov.values():
        for tab, per in sec.items():
            for t, v in per.items(): print(f"  {tab}[{t}] = {json.dumps(v, ensure_ascii=False)}")
    for x in notes: print("  " + x)
    if cmd == "diff" and len(sys.argv) > 2 and not sys.argv[2].startswith("--"):
        name = sys.argv[2]; d = os.path.join("proposals", name); os.makedirs(d, exist_ok=True)
        cfg = {"_doc": "נוצר מ-staff_sync.py: האילוצים והמשרות שנקבעו בניהול הצוות (tcons)",
               "title": "הצעה: עדכון אילוצים מניהול הצוות", "banner": "הצעה - לא מפורסם",
               "base": "published", "overrides": ov}
        json.dump(cfg, io.open(os.path.join(d, "proposal.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"נכתב proposals/{name}/proposal.json - להריץ: python propose.py {name}")
