# -*- coding: utf-8 -*-
"""subst.py - החלפה ישירה בלי לפתור מחדש: כל שיעור נשאר במקומו, מתחלף רק מי שמלמד.
   רץ מתוך propose.py (שדה "subst" בהצעה), אחרי המנוע והבדיקות ולפני האקסל והלוח.
   קלט: SUBST=<json>   {"absent":  {"<מורה>": "<סיבה>"},              -> התאים שלו/ה: "חסר מורה"
                         "release": [{"teacher","classes","reason"}],   -> מורה שמשתחרר/ת מכיתות
                         "replace": [{"from","to","classes","slots"?}],  -> מי נכנס/ת במקום
                         "set": [{"class","day","hour","teacher","reason"?}],  -> תא בודד (לפני ההחלפות)
                         "co_remove": ["anna|2,1", ...]}  -> שעות "מקבילה" של צופיה (co_zofia3.json) שמתבטלות
   סדר: release, replace, absent. כל מה שלא הוחלף נשאר "חסר מורה" עם הסיבה.
   פלט: sol_J.json ו-tln_map.json מעודכנים, _flags.json (תא -> סיבה, ללוח), subst_report.txt.
   יסודי בלבד (כרגע כל ההחלפות ביסודי). לא נוגע בשום קובץ של הריפו - רק בתיקיית הבנייה."""
import io, json, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from data2 import CLASSES, SLOTS, DAY_NAMES, DAYS_OFF2, UNAVAIL2, TCONS, NIHUL, load_sed
from hdata import HCLASSES

CFG = json.load(io.open(os.environ["SUBST"], encoding="utf-8"))
S = json.load(io.open("sol_J.json", encoding="utf-8"))
H = json.load(io.open("sol_hat.json", encoding="utf-8"))
TLN = json.load(io.open("tln_map.json", encoding="utf-8"))
try: CO = json.load(io.open("co_zofia3.json", encoding="utf-8"))   # צופיה מצטרפת לשיעור (מקבילה)
except Exception: CO = {}
CO_CLS = {"anna": "א אנה", "pnina": "א פנינה"}
SED = load_sed()
K = lambda d, h: f"{d},{h}"
HOLE = "חסר מורה"
flags = {}          # כיתה -> מפתח -> {"kind": "hole"|"conflict", "msg": ...}
log = []

def flag(c, k, kind, msg):
    f = flags.setdefault(c, {}).setdefault(k, {"kind": kind, "msg": msg})
    if f["msg"] != msg and msg not in f["msg"]: f["msg"] += " · " + msg
    if kind == "conflict": f["kind"] = "conflict"

def slot_ok(slots, d, h): return not slots or [d, h] in slots

# 0. שעות מקבילה שמתבטלות (למשל צופיה מובילה לבד כשהמחנכת נעדרת, או עוברת לכיתה אחרת)
for key in CFG.get("co_remove", []):
    if CO.pop(key, None) is not None:
        d, h = map(int, key.split("|")[1].split(","))
        log.append(f"מקבילה {CO_CLS.get(key.split('|')[0], key)} | {DAY_NAMES[d]} ש{h}: צופיה לא מצטרפת יותר")

# 1. מורה שמשתחרר/ת מכיתות (למשל צופיה עוברת לא אנה): התאים נשארים בלי מורה
for r in CFG.get("release", []):
    for c in r["classes"]:
        for d, h in SLOTS:
            if S[c].get(K(d, h)) == r["teacher"]:
                S[c][K(d, h)] = HOLE; flag(c, K(d, h), "hole", r["reason"])
                log.append(f"שחרור  {c} | {DAY_NAMES[d]} ש{h}: {r['teacher']} ← חסר מורה ({r['reason']})")

changed = []        # (כיתה, d, h, המורה החדש/ה)
# 1ב. תא בודד: מי מלמד/ת בו (או "חסר מורה" עם סיבה)
for r in CFG.get("set", []):
    c, d, h, t = r["class"], r["day"], r["hour"], r["teacher"]
    old = S[c].get(K(d, h)); S[c][K(d, h)] = t
    if t == HOLE: flag(c, K(d, h), "hole", r.get("reason", ""))
    else: changed.append((c, d, h, t))
    log.append(f"תא     {c} | {DAY_NAMES[d]} ש{h}: {old} ← {t}" + (f" ({r['reason']})" if r.get("reason") else ""))

# 2. החלפה: מי נכנס/ת במקום (באותם תאים בדיוק)
for r in CFG.get("replace", []):
    for c in r["classes"]:
        for d, h in SLOTS:
            k = K(d, h)
            if S[c].get(k) == r["from"] and slot_ok(r.get("slots"), d, h):
                S[c][k] = r["to"]; changed.append((c, d, h, r["to"]))
                log.append(f"החלפה  {c} | {DAY_NAMES[d]} ש{h}: {r['from']} ← {r['to']}")
            # חצי כיתה: "חצי תל"ן X · חצי שיעור <from>" - גם בתיאור
            tk = f"{c}|{k}"
            if tk in TLN and ("שיעור " + r["from"]) in TLN[tk] and slot_ok(r.get("slots"), d, h):
                TLN[tk] = TLN[tk].replace("שיעור " + r["from"], "שיעור " + r["to"])

# 3. נעדרים: כל מה שנשאר שלהם/ן = חסר מורה
for t, why in CFG.get("absent", {}).items():
    for c in CLASSES:
        for d, h in SLOTS:
            k = K(d, h)
            if S[c].get(k) == t:
                S[c][k] = HOLE; flag(c, k, "hole", f"{t} - {why}")
                log.append(f"חוסר   {c} | {DAY_NAMES[d]} ש{h}: {t} ← חסר מורה ({why})")
            tk = f"{c}|{k}"
            if tk in TLN and ("שיעור " + t) in TLN[tk]:
                TLN[tk] = TLN[tk].replace("שיעור " + t, "שיעור " + HOLE)

# 4. בדיקת התאים החדשים: האם המורה שנכנס/ה באמת פנוי/ה?
CM = {"שני": 1, "שלישי": 2}
def conflicts(t, c, d, h):
    out = []
    if DAY_NAMES[d] in DAYS_OFF2.get(t, []): out.append(f"יום החופש של {t}")
    un = UNAVAIL2.get(t, [])
    cf = TCONS.get(t, {})
    if (isinstance(un, list) and (d, h) in un) or (d, h) in cf.get("no_slots", []) \
       or (d in cf.get("day_until", {}) and h > cf["day_until"][d]) or ("max_hour" in cf and h > cf["max_hour"]):
        out.append(f"{t} לא זמינ/ה בשעה הזו (אילוץ)")
    for c2 in CLASSES:
        if c2 != c and S[c2].get(K(d, h)) == t: out.append(f"{t} גם ב{c2}")
    for c2 in HCLASSES:
        v = H[c2].get(K(d, h)) or ""
        if t in v.split(" – ")[-1].split(" + "): out.append(f"{t} גם ב{c2} (חטיבה)")
    for tk, v in TLN.items():
        c2, k2 = tk.split("|")
        if k2 != K(d, h): continue
        names = v.replace('חצי תל"ן ', "").split(" · ")[0].split(" + ")
        if t in names: out.append(f'{t} בתל"ן ב{c2}' + (" (חצי הכיתה השני)" if c2 == c else ""))
    for day, dn in CM.items():
        if d == dn and t in SED.get("קבוצת " + day, []) and h in SED.get("מעגלי שיח " + day, []): out.append(f"{t} במפגשה")
    if t == "צופיה":
        for key in CO:
            if key.split("|")[1] == K(d, h) and CO_CLS.get(key.split("|")[0]) != c:
                out.append(f"צופיה במקבילה ב{CO_CLS.get(key.split('|')[0])}")
    if d == 2 and t in NIHUL and h in SED.get("ישיבת ניהול שלישי", []): out.append(f"{t} בישיבת ניהול")
    return out

for c, d, h, t in changed:
    for msg in conflicts(t, c, d, h):
        flag(c, K(d, h), "conflict", msg)

# 4ב. תל"ן של מי שנכנס/ה, מול האילוצים שלה/ו (יום חופש שהשתנה בהצעה וכד')
for t in sorted({r["to"] for r in CFG.get("replace", [])}):
    for tk, v in sorted(TLN.items()):
        c2, k2 = tk.split("|"); d, h = map(int, k2.split(","))
        if t in v.replace('חצי תל"ן ', "").split(" · ")[0].split(" + ") and DAY_NAMES[d] in DAYS_OFF2.get(t, []):
            flag(c2, k2, "conflict", f'התל"ן של {t} ביום החופש שלה/ו')

json.dump(S, io.open("sol_J.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
json.dump(TLN, io.open("tln_map.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
json.dump(CO, io.open("co_zofia3.json", "w", encoding="utf-8"), ensure_ascii=False)
json.dump(flags, io.open("_flags.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)

# דוח: חוסרים ובעיות, לפי כיתה ושעה
rep = ["== החלפות ==", *log, "", "== תאים בעייתיים (המורה אינו/ה פנוי/ה) =="]
ordc = {c: i for i, c in enumerate(CLASSES)}
items = sorted(((c, k, f) for c, m in flags.items() for k, f in m.items()),
               key=lambda z: (ordc.get(z[0], 99), tuple(map(int, z[1].split(",")))))
for c, k, f in items:
    if f["kind"] == "conflict":
        d, h = map(int, k.split(",")); rep.append(f"  {c} | {DAY_NAMES[d]} ש{h}: {S[c][k]} - {f['msg']}")
rep += ["", "== חסר מורה =="]
for c, k, f in items:
    if f["kind"] == "hole":
        d, h = map(int, k.split(",")); rep.append(f"  {c} | {DAY_NAMES[d]} ש{h}: {f['msg']}")
nh = sum(1 for *_, f in items if f["kind"] == "hole"); nc = sum(1 for *_, f in items if f["kind"] == "conflict")
rep.insert(0, f"סיכום: {len([l for l in log if l.startswith('החלפה')])} החלפות | {nc} תאים בעייתיים | {nh} תאים בלי מורה\n")
io.open("subst_report.txt", "w", encoding="utf-8").write("\n".join(rep) + "\n")
print(rep[0].strip())
