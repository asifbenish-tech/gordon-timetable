# -*- coding: utf-8 -*-
"""version_export.py - קובץ גרסאות מערכת לניהול הצוות (gordon-users): לכל גרסה, לכל איש צוות,
   המערכת השבועית + האילוצים והמשרה כפי שהם בגרסה הזו.

   python version_export.py <הצעה> <מזהה> "<שם>" [<קובץ פלט>]
       למשל: python version_export.py leave_solve after_hanukkah "מערכת אחרי חנוכה"
             python version_export.py leave_extreme after_hanukkah_extreme "גרסת אקסטרים אחרי חנוכה" --status experiment
   הקובץ כולל שתי גרסאות: "published" (מה שהמורים רואים עכשיו) והגרסה של ההצעה (טיוטה).
   בלי ת"ז ובלי פרטים אישיים. הטיוטה נשמרת בניהול הצוות במאגר שרק ההנהלה קוראת (ttversions) -
   לא בקובץ ציבורי. שום דבר לא מתפרסם למורים."""
import io, json, os, re, subprocess, sys, datetime
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.dirname(os.path.abspath(__file__))

def viewer_data(path):
    s = io.open(path, encoding="utf-8").read()
    return json.loads(re.search(r"const DATA\s*=\s*(\{.*?\});\s*\n", s, re.S).group(1))

def constraints(cwd, overrides=None):
    """cons_sync.current() בתיקייה (עם העקיפות של ההצעה, אם יש) - אותה רשומה כמו בלוח ובניהול הצוות."""
    env = dict(os.environ); env.pop("OVERRIDES", None)
    if overrides: env["OVERRIDES"] = overrides
    out = subprocess.run([sys.executable, "-c", "import cons_sync,json,sys;sys.stdout.reconfigure(encoding='utf-8');print('@@'+json.dumps(cons_sync.current(),ensure_ascii=False))"],
                         cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8")
    line = next((l for l in out.stdout.splitlines() if l.startswith("@@")), None)
    if not line: sys.exit("cons_sync נכשל:\n" + out.stderr[-1500:])
    return json.loads(line[2:])

def version(vid, name, status, data, cons):
    return {"id": vid, "name": name, "status": status, "at": datetime.datetime.now().isoformat(timespec="seconds"),
            "built": data.get("built", ""), "teachers": data["teachers"], "full_names": data.get("full_names", {}), "constraints": cons}

if __name__ == "__main__":
    if len(sys.argv) < 4: print(__doc__); sys.exit(2)
    prop, vid, vname = sys.argv[1:4]
    vstatus = "draft"
    if "--status" in sys.argv: vstatus = sys.argv[sys.argv.index("--status") + 1]; del sys.argv[sys.argv.index("--status"):sys.argv.index("--status") + 2]   # draft = בעבודה, experiment = ניסוי (לצפייה)
    pdir = os.path.join(ROOT, "proposals", prop); bdir = os.path.join(pdir, "build")
    outf = sys.argv[4] if len(sys.argv) > 4 else os.path.join(pdir, "out", f"גרסאות מערכת - {vname}.json")
    pub = version("published", "המערכת המפורסמת", "published", viewer_data(os.path.join(ROOT, "viewer.html")), constraints(ROOT))
    ov = os.path.join(bdir, "_overrides.json")
    draft = version(vid, vname, vstatus, viewer_data(os.path.join(pdir, "out", "viewer.html")),
                    constraints(bdir, ov if os.path.exists(ov) else None))
    io.open(outf, "w", encoding="utf-8").write(json.dumps({"kind": "gordon-ttversions", "versions": [pub, draft]}, ensure_ascii=False))
    s = io.open(outf, encoding="utf-8").read()
    assert not re.search(r"\b\d{9}\b", s), "נמצא מספר בן 9 ספרות - לא מייצאים"
    print(f"נכתב: {outf} ({len(s)//1024} KB) · {len(pub['teachers'])} / {len(draft['teachers'])} מורים")
