# -*- coding: utf-8 -*-
"""version_export.py - קובץ גרסאות מערכת לניהול הצוות (gordon-users): לכל גרסה, לכל איש צוות,
   המערכת השבועית + האילוצים והמשרה כפי שהם בגרסה הזו.

   python version_export.py <הצעה> <מזהה> "<שם>" [<קובץ פלט>]
       למשל: python version_export.py leave_solve after_hanukkah "מערכת אחרי חנוכה"
             ... --drafts   גם דוחף לענף drafts, וניהול הצוות טוען משם לבד (בלי קובץ)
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

RAW = "https://raw.githubusercontent.com/asifbenish-tech/gordon-timetable"

def draft_timetable(bdir, overrides):
    """timetable.json של הטיוטה (אותו פורמט כמו המפורסם - outAPI.py) מתוך תיקיית הבנייה של ההצעה.
       ניהול השעות מייבא אותו בחלון "ייבוא מערכת שעות" כמו את המפורסם."""
    env = dict(os.environ); env.pop("OVERRIDES", None)
    if overrides: env["OVERRIDES"] = overrides
    r = subprocess.run([sys.executable, "outAPI.py"], cwd=bdir, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0: sys.exit("outAPI נכשל בטיוטה:\n" + (r.stdout + r.stderr)[-1500:])
    return io.open(os.path.join(bdir, "timetable.json"), encoding="utf-8").read()

BOARD_KEYS = ["built","commit","cons","elem","gaps","house_teachers","jun","rules","slotfree","teachers","tfree","trules","util","sol","full_names","diff","tdiff"]

def board_package(viewer_path, name):
    """חבילת לוח לטיוטה: המפתחות של DATA שהלוח המפורסם מחליף כשההנהלה בוחרת בטיוטה (בורר הגרסאות בלוח)."""
    d = viewer_data(viewer_path)
    pk = {k: d[k] for k in BOARD_KEYS if k in d}
    pk["name"] = name
    return json.dumps(pk, ensure_ascii=False)

def push_drafts(pub, draft, tt_json=None, board_json=None):
    """--drafts: הטיוטה נכנסת לקובץ ttversions.json בענף drafts של הריפו (אישור המנהל 09.12 - הריפו ציבורי, בלי ת"ז).
       ניהול הצוות טוען משם לבד, בכל כניסה של ההנהלה, טיוטה חדשה יותר מזו שבמאגר. טיוטות אחרות בקובץ נשארות."""
    import tempfile, shutil
    run = lambda *a, cwd=ROOT, ok=False: subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, encoding="utf-8", check=not ok)
    has = run("ls-remote", "--heads", "origin", "drafts").stdout.strip() != ""
    if has: run("fetch", "-q", "origin", "drafts:refs/remotes/origin/drafts")
    wt = tempfile.mkdtemp(prefix="_drafts_", dir=os.path.join(ROOT, ".."))
    try:
        if has: run("worktree", "add", "-q", "--detach", wt, "origin/drafts")
        else: run("worktree", "add", "-q", "--detach", wt, "HEAD"); run("checkout", "-q", "--orphan", "drafts_tmp", cwd=wt); run("rm", "-rqf", ".", cwd=wt)
        f = os.path.join(wt, "ttversions.json"); cur = {"kind": "gordon-ttversions", "versions": []}
        if os.path.exists(f): cur = json.load(io.open(f, encoding="utf-8"))
        drop = set(DROP) | {"published", draft["id"]}
        vs = [v for v in cur.get("versions", []) if v.get("id") not in drop]
        for d in DROP:
            if os.path.exists(os.path.join(wt, "tt", d + ".json")): run("rm", "-q", "tt/" + d + ".json", cwd=wt)
        mine = [] if ONLYPUB else [draft]   # --only-published: רק לרענן את המפורסמת (ולהוריד טיוטות עם --drop)
        out = json.dumps({"kind": "gordon-ttversions", "versions": [pub] + vs + mine}, ensure_ascii=False)
        assert not re.search(r"\b\d{9}\b", out), "נמצא מספר בן 9 ספרות - לא דוחפים"
        io.open(f, "w", encoding="utf-8").write(out)
        # המערכת של הטיוטה לייבוא בניהול השעות + אינדקס של כל הגרסאות (המפורסמת = master)
        add = ["ttversions.json", "README.md", "index.json"]
        if tt_json and not ONLYPUB:
            assert not re.search(r"\b\d{9}\b", tt_json), "נמצא מספר בן 9 ספרות במערכת הטיוטה - לא דוחפים"
            os.makedirs(os.path.join(wt, "tt"), exist_ok=True)
            io.open(os.path.join(wt, "tt", draft["id"] + ".json"), "w", encoding="utf-8").write(tt_json); add.append("tt/" + draft["id"] + ".json")
        if board_json and not ONLYPUB:
            assert not re.search(r"\b\d{9}\b", board_json), "נמצא מספר בן 9 ספרות בלוח הטיוטה - לא דוחפים"
            os.makedirs(os.path.join(wt, "boards"), exist_ok=True)
            io.open(os.path.join(wt, "boards", draft["id"] + ".json"), "w", encoding="utf-8").write(board_json); add.append("boards/" + draft["id"] + ".json")
        for d in DROP:
            if os.path.exists(os.path.join(wt, "boards", d + ".json")): run("rm", "-q", "boards/" + d + ".json", cwd=wt)
        idx = [{"id": "published", "name": pub["name"].replace(" (המפורסמת)", "") + " (המפורסמת - מה שהמורים רואים)", "status": "published", "url": RAW + "/master/timetable.json"}]
        for v in vs + mine:
            if os.path.exists(os.path.join(wt, "tt", v["id"] + ".json")):
                idx.append({"id": v["id"], "name": v["name"], "status": v.get("status", "draft"), "at": v.get("at", ""), "built": v.get("built", ""),
                            "url": RAW + "/drafts/tt/" + v["id"] + ".json",
                            **({"board": RAW + "/drafts/boards/" + v["id"] + ".json"} if os.path.exists(os.path.join(wt, "boards", v["id"] + ".json")) else {})})
        try: from site_config import USERS_API as _UA   # שמות המקצועות שהמחנכים כותבים בלוח (קריאה ציבורית: {subjects: {"כיתה|יום,שעה": מקצוע}})
        except Exception: _UA = ""
        io.open(os.path.join(wt, "index.json"), "w", encoding="utf-8").write(json.dumps({"kind": "gordon-tt-index", "versions": idx, "subjects_api": _UA}, ensure_ascii=False, indent=1))
        io.open(os.path.join(wt, "README.md"), "w", encoding="utf-8").write(
            "# טיוטות מערכת לניהול הצוות\n\nנכתב ע\"י `version_export.py --drafts`. ניהול הצוות (gordon-users) טוען מכאן טיוטות לבד.\n"
            "לא מה שהמורים רואים (זה master). בלי ת\"ז.\n\n"
            "- `ttversions.json` - גרסאות לניהול הצוות (מערכת שבועית לכל איש צוות + אילוצים)\n"
            "- `tt/<מזהה>.json` - המערכת של כל טיוטה בפורמט של timetable.json (לייבוא בניהול השעות)\n"
            "- `index.json` - רשימת הגרסאות לבחירה בניהול השעות\n")
        run("add", *add, cwd=wt)
        if run("diff", "--cached", "--quiet", cwd=wt, ok=True).returncode == 0: print("drafts: אין שינוי"); return
        run("-c", "user.name=Claude", "-c", "user.email=noreply@anthropic.com", "commit", "-q", "-m",
            (f"המפורסמת: {pub['name']}" if ONLYPUB else f"טיוטה: {draft['name']} ({draft['built']})") + f"\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01UHZD12L6CuqA75Jij3NNyF", cwd=wt)
        r = run("push", "-q", "origin", "HEAD:refs/heads/drafts", cwd=wt, ok=True)
        print("drafts: נדחף לענף drafts ✔" if r.returncode == 0 else "drafts: הדחיפה נכשלה - " + r.stderr[-300:])
    finally:
        run("worktree", "remove", "--force", wt, ok=True); shutil.rmtree(wt, ignore_errors=True)

if __name__ == "__main__":
    DROP = []
    while "--drop" in sys.argv:   # --drop <מזהה>: טיוטה שפורסמה/ננטשה יוצאת מענף drafts (מניהול הצוות - מוחקים ידנית)
        i = sys.argv.index("--drop"); DROP.append(sys.argv[i + 1]); del sys.argv[i:i + 2]
    ONLYPUB = "--only-published" in sys.argv
    if ONLYPUB: sys.argv.remove("--only-published")
    DRAFTS = "--drafts" in sys.argv
    if DRAFTS: sys.argv.remove("--drafts")
    if len(sys.argv) < 4: print(__doc__); sys.exit(2)
    prop, vid, vname = sys.argv[1:4]
    vstatus = "draft"
    if "--status" in sys.argv: vstatus = sys.argv[sys.argv.index("--status") + 1]; del sys.argv[sys.argv.index("--status"):sys.argv.index("--status") + 2]   # draft = בעבודה, experiment = ניסוי (לצפייה)
    pdir = os.path.join(ROOT, "proposals", prop); bdir = os.path.join(pdir, "build")
    outf = sys.argv[4] if len(sys.argv) > 4 else os.path.join(pdir, "out", f"גרסאות מערכת - {vname}.json")
    try: _PUBN = json.load(io.open(os.path.join(ROOT, "published", "meta.json"), encoding="utf-8")).get("name", "")
    except Exception: _PUBN = ""
    pub = version("published", (_PUBN + " (המפורסמת)") if _PUBN else "המערכת המפורסמת", "published", viewer_data(os.path.join(ROOT, "viewer.html")), constraints(ROOT))
    ov = os.path.join(bdir, "_overrides.json")
    draft = version(vid, vname, vstatus, viewer_data(os.path.join(pdir, "out", "viewer.html")),
                    constraints(bdir, ov if os.path.exists(ov) else None))
    io.open(outf, "w", encoding="utf-8").write(json.dumps({"kind": "gordon-ttversions", "versions": [pub, draft]}, ensure_ascii=False))
    s = io.open(outf, encoding="utf-8").read()
    assert not re.search(r"\b\d{9}\b", s), "נמצא מספר בן 9 ספרות - לא מייצאים"
    print(f"נכתב: {outf} ({len(s)//1024} KB) · {len(pub['teachers'])} / {len(draft['teachers'])} מורים")
    if DRAFTS: push_drafts(pub, draft, draft_timetable(bdir, ov if os.path.exists(ov) else None),
                           board_package(os.path.join(pdir, "out", "viewer.html"), vname))
