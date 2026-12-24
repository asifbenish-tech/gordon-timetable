# -*- coding: utf-8 -*-
"""propose.py - בונה הצעת מערכת בשם, בצד, בלי לגעת במערכת המפורסמת.

   שימוש:  python propose.py <שם> [שניות לפותר]
   ההצעה יושבת ב-proposals/<שם>/proposal.json:
   {
     "title":  "הצעה: ...",            כותרת הלוח
     "banner": "הצעה - לא מפורסם",     הסרט ליד הכותרת
     "base":   "published" | "<שם הצעה אחרת>",   ממה יוצאים (יציבות + סימוני שינוי)
     "env":    {"STAB":"80", ...},      משתני סביבה למנוע (כפתורי ניסוי)
     "rules_off": ["track_day"],        חוקי מדיניות לכיבוי (rules.py)
     "freeze_elem": true | "<קובץ>", "freeze_hat": ...,   להקפיא צד שלם על הבסיס / על פתרון שמור
     "tln_base": "<קובץ tln_map>",     מפת תל"ן שמורה (היציבות מושכת אליה)
     "pins":   [{"class":..,"day":..,"hour":..,"teacher":..,"subject":..,"value":1}],
     "overrides": {"hdata": {...}, "data2": {...}, "data": {...}},   עקיפות נתונים (overrides.py)
     "extra":  "extra.py"               אילוצים נוספים בפייתון (רץ בתוך המנוע)
     "access": ["אסיף", "דאפי"]         מי נכנס/ת ללוח ההצעה (לפי ת"ז); בלי השדה - כל מי שנכנס ללוח הרגיל
     "subst":  {"absent":..,"release":..,"replace":..}   החלפה ישירה בלי לפתור מחדש (ראו subst.py)
     "warm":   "<תיקייה בהצעה>"   נקודת התחלה לפותר (sol_J.json + sol_hat_model.json) במקום המפורסם
   }
   הפלט ב-proposals/<שם>/out/: viewer.html (עם סימוני היה ← נהיה), impact.txt
   (היקף ההשפעה: תאים, כיתות, מורים), sol_*.json, אקסל עם גיליון "שינויים".
   הבנייה ב-proposals/<שם>/build/ - עותק של הריפו, נזרק בכל ריצה.
   שום דבר כאן לא נוגע ב-master, ב-baseline או ב-viewer.html של הריפו."""
import io, json, os, shutil, subprocess, sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.dirname(os.path.abspath(__file__))

def sh(args, cwd, env=None, label=""):
    r = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    tail = [l for l in (r.stdout or "").strip().split("\n") if l.strip()][-2:]
    if label: print("  " + label + ": " + " | ".join(tail))
    return r.returncode, out

def _merge(a, b):
    """מיזוג עמוק: b על גבי a (מילונים מתמזגים, כל השאר מוחלף)."""
    out = dict(a)
    for k, v in b.items():
        out[k] = _merge(out[k], v) if isinstance(out.get(k), dict) and isinstance(v, dict) else v
    return out

def load_cfg(name, chain=()):
    """proposal.json של ההצעה, על גבי ההגדרות של הצעת הבסיס שלה (ושל הבסיס שלה, וכן הלאה):
       overrides מתמזגות, rules_off/pins/extra מצטברים, env/כותרת/הקפאות של ההצעה עצמה גוברות."""
    if name in chain: sys.exit(f"מעגל בהצעות: {' -> '.join(chain + (name,))}")
    pdir = os.path.join(ROOT, "proposals", name)
    cfg = json.load(io.open(os.path.join(pdir, "proposal.json"), encoding="utf-8"))
    cfg["_dir"] = pdir
    cfg["_extras"] = [os.path.join(pdir, cfg["extra"])] if cfg.get("extra") else []
    base = cfg.get("base", "published")
    if base == "published": return cfg
    b = load_cfg(base, chain + (name,))
    out = dict(b); out.update({k: v for k, v in cfg.items() if k not in ("overrides", "rules_off", "pins", "_extras")})
    out["overrides"] = _merge(b.get("overrides", {}), cfg.get("overrides", {}))
    out["rules_off"] = sorted(set(b.get("rules_off", [])) | set(cfg.get("rules_off", [])))
    out["pins"] = b.get("pins", []) + cfg.get("pins", [])
    out["_extras"] = b["_extras"] + cfg["_extras"]
    out["env"] = {**b.get("env", {}), **cfg.get("env", {})}
    out["base"] = base
    return out

def main():
    if len(sys.argv) < 2: print(__doc__); sys.exit(2)
    name = sys.argv[1]; TL = sys.argv[2] if len(sys.argv) > 2 else "200"
    pdir = os.path.join(ROOT, "proposals", name)
    cfg = load_cfg(name)
    bdir = os.path.join(pdir, "build"); odir = os.path.join(pdir, "out")
    # REUSE=1: לא לפתור מחדש - משתמשים בפתרון שכבר בתיקיית build (אחרי תיקון קוד בשלבים שאחרי הפותר).
    # קובצי הקוד (.py/.html) מתרעננים מהריפו; קובצי הפתרון נשארים כפי שהם.
    reuse = os.environ.get("REUSE") == "1" and os.path.exists(os.path.join(bdir, "sol_J.json"))
    if reuse:
        for f in os.listdir(ROOT):
            if f.endswith((".py", ".html")) and os.path.isfile(os.path.join(ROOT, f)): shutil.copy2(os.path.join(ROOT, f), os.path.join(bdir, f))
        shutil.rmtree(os.path.join(bdir, "published"), ignore_errors=True); shutil.copytree(os.path.join(ROOT, "published"), os.path.join(bdir, "published"))
        print("REUSE: משתמש בפתרון הקיים ב-build (בלי פותר ובלי מילוי)")
    else:
        shutil.rmtree(bdir, ignore_errors=True); os.makedirs(bdir)
    os.makedirs(odir, exist_ok=True)

    # 1. עותק נקי של הריפו (קבצים במעקב, בלי PDF) + קלטים מקומיים שאינם בגיט
    files = [] if reuse else subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=ROOT, capture_output=True).stdout.decode("utf-8").split("\0")
    for f in files:
        if not f or f.endswith(".pdf") or f.startswith(("proposals/", "attic/")): continue
        dst = os.path.join(bdir, f); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(os.path.join(ROOT, f), dst)
    for f in (() if reuse else ("ids_local.json", "app_data")):
        src = os.path.join(ROOT, f)
        if os.path.isdir(src): shutil.copytree(src, os.path.join(bdir, f))
        elif os.path.exists(src): shutil.copy2(src, os.path.join(bdir, f))

    # 2. בסיס: המפורסם (baseline_* של הריפו) או הצעה אחרת (ה-out שלה)
    base = cfg.get("base", "published")
    base_viewer = os.path.join(ROOT, "viewer.html"); mid_viewer = None
    if base != "published":
        bo = os.path.join(ROOT, "proposals", base, "out")
        for a, b in (("sol_J.json", "baseline_J.json"), ("sol_hat_model.json", "baseline_hat.json"), ("tln_map.json", "baseline_tln.json"), ("co_zofia3.json", "baseline_co.json")):
            if not os.path.exists(os.path.join(bo, a)):
                if a == "co_zofia3.json": continue
                sys.exit(f"הבסיס '{base}' לא נבנה (חסר {a}) - קודם python propose.py {base}")
            shutil.copy2(os.path.join(bo, a), os.path.join(bdir, b))
        mid_viewer = os.path.join(bo, "viewer.html")
        print(f"בסיס: הצעה '{base}' (ההגדרות שלה יורשות: עקיפות, כללים כבויים, נעילות, אילוצים)")

    # המערכת המפורסמת תמיד זמינה בתיקיית הבנייה (גם כשהיציבות נמדדת מול גרסה אחרת) - לאילוצי הצעה שמשווים למפורסם
    for a, b in (("baseline_J.json", "_pub_J.json"), ("baseline_hat.json", "_pub_hat.json")):
        if os.path.exists(os.path.join(ROOT, a)): shutil.copy2(os.path.join(ROOT, a), os.path.join(bdir, b))
    if cfg.get("stab_from"):   # יציבות מול פתרון שמור בתיקיית ההצעה (למשל הטיוטה שהמנהל כבר ראה) - לשנות ממנו כמה שפחות
        sd = os.path.join(pdir, cfg["stab_from"])
        for a, b in (("sol_J.json", "baseline_J.json"), ("sol_hat_model.json", "baseline_hat.json"), ("tln_map.json", "baseline_tln.json"), ("co_zofia3.json", "baseline_co.json")):
            if os.path.exists(os.path.join(sd, a)): shutil.copy2(os.path.join(sd, a), os.path.join(bdir, b))
        print(f"יציבות מול: {cfg['stab_from']}")

    # 3. סביבה למנוע
    env = dict(os.environ); env.update({k: str(v) for k, v in cfg.get("env", {}).items()}); env["TL"] = TL; env["NODIAG"] = "1"
    if cfg.get("rules_off"): env["RULES_OFF"] = ",".join(cfg["rules_off"])
    # הקפאה: true = על הבסיס; "<קובץ>" = על פתרון שמור בתיקיית ההצעה (שחזור מדויק של הצעה שכבר הוצגה)
    if cfg.get("tln_base"):   # מפת תל"ן שמורה - היציבות (STAB) מושכת אליה, כדי ששעות החצי-כיתה לא יזוזו
        shutil.copy2(os.path.join(pdir, cfg["tln_base"]), os.path.join(bdir, "baseline_tln.json"))
    for key, envk, tmp in (("freeze_elem", "FREEZEJ", "_freeze_J.json"), ("freeze_hat", "FREEZEH", "_freeze_H.json")):
        fz = cfg.get(key)
        if fz is True: env[envk] = "1"
        elif fz: shutil.copy2(os.path.join(pdir, fz), os.path.join(bdir, tmp)); env[envk] = tmp
    if cfg.get("warm") and not reuse:   # רמז לפותר מפתרון קודם של ההצעה (מהיר וטוב יותר משחזור מהמפורסם)
        wd = os.path.join(pdir, cfg["warm"])
        for a, b in (("sol_J.json", "sol_J.json"), ("sol_hat_model.json", "sol_hat.json")):
            if os.path.exists(os.path.join(wd, a)): shutil.copy2(os.path.join(wd, a), os.path.join(bdir, b))
        print(f"warm: נקודת התחלה מ-{cfg['warm']}")
    if cfg.get("pins"):
        json.dump(cfg["pins"], io.open(os.path.join(bdir, "_pins.json"), "w", encoding="utf-8"), ensure_ascii=False); env["PINS"] = "_pins.json"
    if cfg.get("overrides"):
        json.dump(cfg["overrides"], io.open(os.path.join(bdir, "_overrides.json"), "w", encoding="utf-8"), ensure_ascii=False); env["OVERRIDES"] = "_overrides.json"
    if cfg.get("_extras"):   # קובצי extra של כל השרשרת, לפי הסדר (בסיס קודם)
        io.open(os.path.join(bdir, "_extra.py"), "w", encoding="utf-8").write("\n".join(
            f"# ---- {os.path.relpath(f, ROOT)} ----\n" + io.open(f, encoding="utf-8").read() for f in cfg["_extras"]))
        env["EXTRA"] = "_extra.py"

    # קבצים שהמנוע גם קורא וגם כותב (sed_J.json): שומרים את הקלט המקורי, כדי שאבחון/הרצה חוזרת לא יקראו פלט ישן
    if not reuse and os.path.exists(os.path.join(bdir, "sed_J.json")):
        shutil.copy2(os.path.join(bdir, "sed_J.json"), os.path.join(bdir, "_input_sed_J.json"))
    import time as _time; _t0 = _time.time()
    # 4. הצינור (בלי PDF ובלי API - זו הצעה, לא פרסום)
    print(f"בונה הצעה '{name}' (מגבלת זמן {TL} שניות)...")
    if reuse: rc, out = 0, io.open(os.path.join(odir, "engine.log"), encoding="utf-8").read()
    else:   # הלוג נכתב תוך כדי ריצה (out/engine.log) - אפשר לראות את ההתקדמות לפני שהפותר מסיים
        with io.open(os.path.join(odir, "engine.log"), "w", encoding="utf-8") as _lf:
            rc = subprocess.run([sys.executable, "-u", "engine.py"], cwd=bdir, env=env, stdout=_lf, stderr=subprocess.STDOUT).returncode
        out = io.open(os.path.join(odir, "engine.log"), encoding="utf-8").read()
        print("  פותר: " + " | ".join([l for l in out.strip().split("\n") if l.strip()][-2:]))
    if reuse: io.open(os.path.join(odir, "engine.log"), "w", encoding="utf-8").write(out)
    if rc != 0 and "INFEASIBLE" not in out:
        print("\n!!! המנוע קרס (לא בעיית אילוצים). הלוג ב-out/engine.log"); print(out[-2000:]); sys.exit(1)
    if rc == 0 and not reuse and not any(f"status: {s}" in out for s in ("OPTIMAL", "FEASIBLE", "INFEASIBLE", "MODEL_INVALID")):   # UNKNOWN: לא נמצא פתרון בזמן (המנוע יוצא ב-0 גם כש-INFEASIBLE)
        print("\n!!! הפותר לא מצא פתרון בזמן שהוקצב (UNKNOWN). לא מציגים את הפתרון הקודם כהצעה. להריץ שוב עם יותר זמן."); sys.exit(1)
    if rc != 0 or "INFEASIBLE" in out or "MODEL_INVALID" in out:
        print("\n!!! הפותר לא מצא פתרון להצעה. הלוג ב-out/engine.log")
        if "קיבולת" in out: print(out[out.find("קיבולת"):][:1500])
        print("מריץ אבחון (הרפיה אחת בכל פעם)...")
        rc2, out2 = sh([sys.executable, "diagnose.py", "90"], bdir, env); print(out2[-3000:])
        sys.exit(1)
    for script, label in ((() if reuse else (("fill2.py", "ממלא חורים"),)) + (("checks.py", "בדיקות"),)):
        rc, o = sh([sys.executable, script], bdir, env, label)
        if rc != 0 and not (script == "checks.py" and cfg.get("subst")): print(o[-1500:]); sys.exit(1)   # עם subst הבדיקה הקובעת היא אחרי ההחלפות
    if cfg.get("subst"):   # החלפה ישירה בלי לפתור מחדש (subst.py): אחרי הבדיקות, לפני האקסל והלוח
        json.dump(cfg["subst"], io.open(os.path.join(bdir, "_subst.json"), "w", encoding="utf-8"), ensure_ascii=False)
        env["SUBST"] = "_subst.json"
        rc, o = sh([sys.executable, "subst.py"], bdir, env, "החלפות")
        if rc != 0: print(o[-1500:]); sys.exit(1)
        shutil.copy2(os.path.join(bdir, "subst_report.txt"), os.path.join(odir, "subst_report.txt"))
        rc, o = sh([sys.executable, "checks.py"], bdir, env, "בדיקות אחרי ההחלפות")
        if rc != 0: print("!!! המערכת הסופית לא עוברת את הבדיקות:"); print(o[-1500:]); sys.exit(1)
    rc, o = sh([sys.executable, "outGAPS.py"], bdir, env, "אקסל")
    if rc != 0: print(o[-1500:]); sys.exit(1)
    env["PROP_BASE"] = base_viewer; env["PROP_TITLE"] = cfg.get("title", name); env["PROP_BANNER"] = cfg.get("banner", "הצעה - לא מפורסם")
    if mid_viewer: env["PROP_MID"] = mid_viewer
    if cfg.get("access"): env["PROP_ACCESS"] = ",".join(cfg["access"])
    if cfg.get("base_name"): env["PROP_BASE_NAME"] = cfg["base_name"]   # שם הגרסה המפורסמת בבורר הגרסאות
    if cfg.get("rules_doc"): env["PROP_RULES"] = json.dumps(cfg["rules_doc"], ensure_ascii=False)   # לשונית "אילוצים"   # כניסה לפי ת"ז רק לשמות האלה
    rc, o = sh([sys.executable, "make_viewer.py"], bdir, env, "לוח")
    if rc != 0: print(o[-1500:]); sys.exit(1)
    # בודק המציאות (realcheck.py): כל מורה - יסודי+חטיבה+תל"ן+מגמות+סדירויות יחד. אזהרה בלבד, נכנס ל-impact.txt
    _rc_real, _real = sh([sys.executable, "realcheck.py", "viewer.html"], bdir, env)
    _real = [l for l in _real.strip().splitlines() if l.startswith(("בודק המציאות", "  ✗"))] or \
            ["בודק המציאות: נכשל - " + " | ".join(_real.strip().splitlines()[-2:])]
    print("\n".join(_real[:12]))
    # בודק הכללים (rulecheck.py): המערכת הגמורה, כולל עריכות ידניות (subst), מול כל כללי הפותר. אזהרה בלבד
    import rulecheck
    _rr = os.path.join(bdir, "rules_report.txt")
    if os.path.exists(_rr): os.remove(_rr)
    # הצעה עם שינויים ידניים (subst): ה-extra וה-pins הישנים שלה הם הוראות לפותר, לא כללים - לא נבדקים
    rulecheck.run(bdir, {k: v for k, v in env.items() if not (cfg.get("subst") and k in ("EXTRA", "PINS"))})
    _real += io.open(_rr, encoding="utf-8").read().splitlines() if os.path.exists(_rr) else ["בודק הכללים: נכשל - לבדוק ידנית"]
    print("\n".join(_real[-15:]))

    # 5. היקף ההשפעה: מול המפורסם תמיד; ומול הבסיס אם הוא הצעה
    sys.path.insert(0, ROOT)
    from data2 import CLASSES, SLOTS, DAY_NAMES
    from hdata import HCLASSES
    SJ = json.load(io.open(os.path.join(bdir, "sol_J.json"), encoding="utf-8")); SH = json.load(io.open(os.path.join(bdir, "sol_hat.json"), encoding="utf-8"))
    HSL = sorted({tuple(map(int, k.split(","))) for c in SH for k in SH[c]})
    def diff(cur, prev, classes, slots):
        return [(c, d, h, prev.get(c, {}).get(f"{d},{h}") or "", cur.get(c, {}).get(f"{d},{h}") or "")
                for c in classes for (d, h) in slots if (prev.get(c, {}).get(f"{d},{h}") or "") != (cur.get(c, {}).get(f"{d},{h}") or "")]
    def tname(v): return v.split(" – ")[-1] if " – " in v else v
    def report(title, bJ, bH):
        dj = diff(SJ, bJ, CLASSES, SLOTS); dh = diff(SH, bH, HCLASSES, HSL)
        L = [f"== {title} ==", f"יסודי: {len(dj)} תאים | חטיבה: {len(dh)} תאים"]
        byc = collections.Counter(c for c, *_ in dj + dh)
        L.append("לפי כיתה: " + (", ".join(f"{c} {n}" for c, n in sorted(byc.items())) or "—"))
        ts = collections.Counter()
        for c, d, h, a, b in dj + dh:
            for v in (a, b):
                for t in tname(v).split(" + "):
                    if t: ts[t] += 1
        L.append("מורים מעורבים: " + (", ".join(f"{t} ({n})" for t, n in ts.most_common()) or "—"))
        for c, d, h, a, b in sorted(dh) + sorted(dj):
            L.append(f"  {c} | {DAY_NAMES[d]} ש{h}: {a or '—'}  ←  {b or '—'}")
        # שעות לפי יום למורים המעורבים: לפני ← אחרי
        def perday(sol_j, sol_h, t):
            n = [0] * 6
            for c in sol_j:
                for k, v in sol_j[c].items():
                    if v == t: n[int(k.split(",")[0])] += 1
            for c in sol_h:
                for k, v in sol_h[c].items():
                    if t in tname(v or "").split(" + "): n[int(k.split(",")[0])] += 1
            return n
        if ts:
            L.append("שעות לפי יום (א ב ג ד ה ו): לפני ← אחרי")
            for t in sorted(ts):
                if t in ("חסר מורה", "מגמות", 'תל"ן'): continue
                p, q = perday(bJ, bH, t), perday(SJ, SH, t)
                L.append(f"  {t:8s} {' '.join(map(str, p))} (סה\"כ {sum(p)})  ←  {' '.join(map(str, q))} (סה\"כ {sum(q)})")
        return L, dj + dh
    BJ = json.load(io.open(os.path.join(ROOT, "baseline_J.json"), encoding="utf-8")); BH = json.load(io.open(os.path.join(ROOT, "baseline_hat.json"), encoding="utf-8"))
    lines, cells = report("מול המערכת המפורסמת", BJ, BH)
    if base != "published":
        bo = os.path.join(ROOT, "proposals", base, "out")   # להשוואה: הפלט המוצג של הבסיס (לא תוויות המודל)
        bJ = json.load(io.open(os.path.join(bo, "sol_J.json"), encoding="utf-8")); bH = json.load(io.open(os.path.join(bo, "sol_hat.json"), encoding="utf-8"))
        l2, _ = report(f"מול הבסיס (הצעה '{base}')", bJ, bH); lines += [""] + l2
    if cfg.get("stab_from") and os.path.exists(os.path.join(pdir, cfg["stab_from"], "sol_hat.json")):   # מול הגרסה שהמנהל כבר ראה
        sd = os.path.join(pdir, cfg["stab_from"])
        l3, _ = report(f"מול הגרסה הקודמת ({cfg['stab_from']})", json.load(io.open(os.path.join(sd, "sol_J.json"), encoding="utf-8")),
                       json.load(io.open(os.path.join(sd, "sol_hat.json"), encoding="utf-8")))
        lines += [""] + l3
    # שורת סיכום בעברית בראש היקף ההשפעה (כלל 2) + רישום הריצה לשחזור
    import re as _re, hashlib as _hl
    _p1 = next((l for l in out.splitlines() if l.startswith("שלב 1")), "")
    _holes = sum(1 for c in SJ for k, v in SJ[c].items() if (not v or v == "חסר מורה") and not k.startswith("5,"))
    _proved = "נקבע בשינויים ידניים, לא ע\"י הפותר" if cfg.get("subst") else "מוכח שאי אפשר פחות" if "OPTIMAL" in _p1 else "לא הוכח שזה המינימום"
    _dj = sum(1 for _ in diff(SJ, BJ, CLASSES, SLOTS)); _dh = sum(1 for _ in diff(SH, BH, HCLASSES, HSL))
    _summary = f"סיכום: {_holes} שעות בלי מורה ביסודי ({_proved}) · מול המפורסם {_dj} תאים ביסודי, {_dh} בחטיבה · זמן ריצה {int(_time.time()-_t0)} שנ'"
    lines = [_summary, ""] + _real + [""] + lines
    try:
        _git = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        _cfgh = _hl.sha1(io.open(os.path.join(pdir, "proposal.json"), "rb").read()).hexdigest()[:10]
        json.dump({"proposal": name, "git": _git, "proposal_json_sha1": _cfgh, "status_line": _p1, "holes": _holes,
                   "changed_elem_vs_published": _dj, "changed_jun_vs_published": _dh, "seconds": int(_time.time()-_t0), "reuse": reuse},
                  io.open(os.path.join(odir, "run_manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception as _e: print("manifest:", _e)
    text = "\n".join(lines)
    io.open(os.path.join(odir, "impact.txt"), "w", encoding="utf-8").write(text)
    print("\n" + "\n".join(lines[:4]) + f"\n  (הרשימה המלאה ב-out/impact.txt)")

    # 6. אקסל: המערכות של ההצעה + גיליון "שינויים"
    try:
        from openpyxl import load_workbook
        from openpyxl.styles import Font, PatternFill, Alignment
        wb = load_workbook(os.path.join(bdir, "מערכות שעות.xlsx"))
        ws = wb.create_sheet("שינויים", 0); ws.sheet_view.rightToLeft = True
        for col, w in zip("ABCDE", (14, 10, 6, 30, 30)): ws.column_dimensions[col].width = w
        ws.append([cfg.get("title", name)]); ws["A1"].font = Font(bold=True, size=13)
        for l in lines[1:4]: ws.append([l])
        ws.append([]); ws.append(["כיתה", "יום", "שעה", "היה", "נהיה"])
        for c in ws[ws.max_row]: c.font = Font(bold=True); c.fill = PatternFill("solid", fgColor="EEE8DC")
        for c, d, h, a, b in sorted(cells, key=lambda z: (z[0] in CLASSES, z[0], z[1], z[2])):
            ws.append([c, DAY_NAMES[d], h, a or "—", b or "—"])
        wb.save(os.path.join(odir, f"מערכות שעות - {name}.xlsx")); print(f"  אקסל: out/מערכות שעות - {name}.xlsx")
    except Exception as e:
        print("  אקסל: דילוג (" + str(e) + ")")

    for f in ("viewer.html", "sol_J.json", "sol_hat.json", "sol_hat_model.json", "tln_map.json", "fills.json", "co_zofia3.json"):
        if os.path.exists(os.path.join(bdir, f)): shutil.copy2(os.path.join(bdir, f), os.path.join(odir, f))
    print(f"\nהצעה '{name}' מוכנה: proposals/{name}/out/viewer.html  (לא מפורסם - רק אחרי אישור)")

if __name__ == "__main__": main()
