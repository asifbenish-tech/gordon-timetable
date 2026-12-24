# -*- coding: utf-8 -*-
"""rulecheck.py - בודק מערכת גמורה (מהפותר, מטיוטה או מעריכה ידנית) מול כל כללי הפותר.

   python rulecheck.py                 המערכת שבתיקייה הזו (sol_J.json, sol_hat.json, tln_map.json)
   python rulecheck.py <שם הצעה>       מה שבנוי ב-proposals/<שם>/build
   python rulecheck.py --accept        רושם את כל השבירות של המערכת הזו כחריגים מאושרים
                                       (published/exceptions.json). רק אחרי שהמנהל אישר ופורסם (approve.py קורא לזה).
   התוצאה: rules_report.json/txt. "חדש" = לא ברשימת החריגים שהמנהל אישר."""
import io, json, os, re, subprocess, sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
D = ["ראשון", "שני", "שלישי", "רביעי", "חמישי", "שישי"]

# תיאור קצר בעברית לפי תוכן שורת הקוד; מה שלא כאן מקבל את ההערה הסמוכה בקוד
def _comment(fn, ln):
    try: L = io.open(fn, encoding="utf-8").read().split("\n")
    except FileNotFoundError: return ""
    if "#" in L[ln - 1] and not L[ln - 1].strip().startswith("#"):
        c = L[ln - 1].split("#", 1)[1].strip()
        if re.search("[א-ת]{3}", c): return c
    for i in range(ln - 2, max(-1, ln - 30), -1):
        s = L[i].strip()
        if s.startswith("#") and re.search("[א-ת]{3}", s): return s.strip("#-= ").strip()
        if s.startswith('"""'): return s.strip('"').strip()
        if s.startswith("def "): 
            for j in range(i + 1, i + 3):
                if '"""' in L[j]: return L[j].strip().strip('"')
    return ""

def _fixvals(g):
    J = json.load(io.open("sol_J.json", encoding="utf-8")); H = json.load(io.open("sol_hat.json", encoding="utf-8"))
    T = json.load(io.open("tln_map.json", encoding="utf-8")); fx = {}
    for (c, s, t), v in g["x"].items(): fx[v.index] = int(J[c].get(f"{s[0]},{s[1]}") == t)
    cover = {(c, fc["teacher"]) for c, fc in g["FRIDAY_COVER"].items()}
    def lab(c, s):
        v = H[c].get(f"{s[0]},{s[1]}") or ""
        if v.startswith("ליווי – "): return ""
        if s[0] == 5 and " – " in v and (c, v.split(" – ")[1]) in cover: return v.split(" – ")[0] + " – חסר מורה"
        return v
    for (c, s, sj, t), v in g["hx"].items(): fx[v.index] = int(lab(c, s) == f"{sj} – {t}")
    miss = [(c, s, lab(c, s)) for c in g["HCLASSES"] for s in g["HSLOTS"] if lab(c, s) and tuple([c, s] + lab(c, s).split(" – ")) not in g["hx"]]
    for (c, s, u), v in g["hf"].items():
        m = T.get(f"{c}|{s[0]},{s[1]}", ""); fx[v.index] = int(m.startswith('חצי תל"ן ' + u + " "))
    for (u, c, s), v in g["alef_sub"].items():
        fx[v.index] = int(u in T.get(f"{c}|{s[0]},{s[1]}", "").split(" + "))
    return fx, miss, J

def run_audit(g):
    import modelkit
    m = g["m"]; fx, miss, J = _fixvals(g); bad = modelkit.audit(m, fx)
    if bad is None: print("AUDIT: נכשל (אין פתרון גם בלי הכללים)"); sys.exit(3)
    key = {v.index: ("e", k) for k, v in g["x"].items()}; key.update({v.index: ("h", k) for k, v in g["hx"].items()})
    P = m.Proto(); rows = []
    for i, val in bad:
        ct = P.constraints[i]; fn, ln = m.src.get(i, ("?", 0)); ks = []
        if ct.has_linear():
            for v in ct.linear.vars:
                if v in key and fx.get(v): ks.append(key[v])
        allk = [key[v] for v in (ct.linear.vars if ct.has_linear() else []) if v in key]
        cells = [f"{k[0]} {D[k[1][0]]} ש{k[1][1]}: {k[-1]}" for _, k in ks]
        who = sorted({k[-1] for _, k in allk}); cls = sorted({k[0] for _, k in allk})
        rows.append({"sig": modelkit.signature(P, ct), "value": val, "rule": _comment(fn, ln), "src": f"{fn}:{ln}",
                     "teachers": who if len(who) <= 3 else [], "classes": cls if len(cls) <= 3 else [], "cells": cells[:8],
                     "vars": [] if ks or allk else [P.variables[v].name for v in list(ct.linear.vars)[:6]] if ct.has_linear() else []})
    exc = {(e["class"], e["day"], e["hour"], e["teacher"], e["why"]) for e in g["_EXC"]["cells"]}
    forced = [{"class": c, "day": s[0], "hour": s[1], "teacher": t, "why": why(g, c, s, t)} for c, s, t in g["_forced"]
              if J[c].get(f"{s[0]},{s[1]}") == t and (c, s[0], s[1], t, why(g, c, s, t)) not in exc]
    json.dump({"cells": forced, "rules": rows, "junior_missing": miss}, io.open("rules_report.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    seen = collections.OrderedDict()
    for r in rows: seen.setdefault((r["rule"], tuple(r["cells"]) or tuple(r["teachers"] + r["classes"])), r)
    L = [f"בודק הכללים: {len(seen)} כללים + {len(forced)} שיבוצים חסומים שלא אושרו" if seen or forced or miss else "בודק הכללים: ✔ אין חריגה חדשה"]
    for f in forced: L.append(f"  ✗ {f['class']} {D[f['day']]} ש{f['hour']}: {f['teacher']} - {f['why']}")
    for c, s, v in miss: L.append(f"  ✗ {c} {D[s[0]]} ש{s[1]}: {v} - לא מוכר לפותר")
    for r in seen.values():
        L.append(f"  ✗ {r['rule'] or r['src']} [{r['src']}]" + (" | " + ", ".join(r["cells"]) if r["cells"] else " | " + ", ".join(r["teachers"] + r["classes"] + r["vars"])))
    io.open("rules_report.txt", "w", encoding="utf-8").write("\n".join(L)); print("\n".join(L))

def why(g, c, s, t):
    DN = g["DAY_NAMES"]
    if DN[s[0]] in g["DAYS_OFF2"].get(t, []): return "יום חופש"
    if s in g["UNAVAIL2"].get(t, []): return "שעה חסומה"
    if s in g["EVENTS2"].get(t, []): return "בזמן הדרכה/ישיבה"
    if t in g["MAGAMA"].get(s, []): return "בזמן מגמה"
    return "לא ברשימת המורים של הכיתה"

def accept():
    """רושם מחדש (לא מוסיף) את כל מה שהמערכת הנוכחית שוברת - תמיד רק חריגים של המפורסמת של עכשיו."""
    import modelkit
    rep = run(".", {**os.environ, "NO_EXC": "1"})
    if rep is None: sys.exit("בודק הכללים נכשל - רשימת החריגים לא עודכנה")
    rules = [{k: r[k] for k in ("sig", "value", "rule", "teachers", "classes", "cells")} for r in {(r["sig"], r["value"]): r for r in rep["rules"]}.values()]
    json.dump({"_doc": "חריגים שהמנהל אישר במערכת המפורסמת: הכללים נשארים, וכל כלל מתרחב רק עד הערך שאושר. נכתב ע\"י approve.py / rulecheck.py --accept",
               "cells": rep["cells"], "rules": rules}, io.open(modelkit.EXC_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"חריגים מאושרים: {len(rep['cells'])} תאים, {len(rules)} כללים")

def run(bdir=".", env=None):
    e = dict(env or os.environ); e["AUDIT"] = "1"; e.pop("FREEZEJ", None); e.pop("FREEZEH", None)
    r = subprocess.run([sys.executable, "engine.py"], cwd=bdir, env=e, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode: print((r.stdout + r.stderr)[-1500:]); return None
    return json.load(io.open(os.path.join(bdir, "rules_report.json"), encoding="utf-8"))

if __name__ == "__main__":
    if "--accept" in sys.argv: accept(); sys.exit(0)
    a = [z for z in sys.argv[1:] if not z.startswith("--")]
    env = dict(os.environ); b = "."
    if a:
        b = os.path.join("proposals", a[0], "build")
        for k, f in (("OVERRIDES", "_overrides.json"), ("EXTRA", "_extra.py"), ("PINS", "_pins.json")):
            if os.path.exists(os.path.join(b, f)): env[k] = f
    rep = run(b, env)
    if rep is None: sys.exit(1)
    print(io.open(os.path.join(b, "rules_report.txt"), encoding="utf-8").read())
