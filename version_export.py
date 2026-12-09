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

def push_drafts(pub, draft):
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
        vs = [v for v in cur.get("versions", []) if v.get("id") not in ("published", draft["id"])]
        out = json.dumps({"kind": "gordon-ttversions", "versions": [pub] + vs + [draft]}, ensure_ascii=False)
        assert not re.search(r"\b\d{9}\b", out), "נמצא מספר בן 9 ספרות - לא דוחפים"
        io.open(f, "w", encoding="utf-8").write(out)
        io.open(os.path.join(wt, "README.md"), "w", encoding="utf-8").write(
            "# טיוטות מערכת לניהול הצוות\n\nנכתב ע\"י `version_export.py --drafts`. ניהול הצוות (gordon-users) טוען מכאן טיוטות לבד.\n"
            "לא מה שהמורים רואים (זה master). בלי ת\"ז.\n")
        run("add", "ttversions.json", "README.md", cwd=wt)
        if run("diff", "--cached", "--quiet", cwd=wt, ok=True).returncode == 0: print("drafts: אין שינוי"); return
        run("-c", "user.name=Claude", "-c", "user.email=noreply@anthropic.com", "commit", "-q", "-m",
            f"טיוטה: {draft['name']} ({draft['built']})\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01UHZD12L6CuqA75Jij3NNyF", cwd=wt)
        r = run("push", "-q", "origin", "HEAD:refs/heads/drafts", cwd=wt, ok=True)
        print("drafts: נדחף לענף drafts ✔" if r.returncode == 0 else "drafts: הדחיפה נכשלה - " + r.stderr[-300:])
    finally:
        run("worktree", "remove", "--force", wt, ok=True); shutil.rmtree(wt, ignore_errors=True)

if __name__ == "__main__":
    DRAFTS = "--drafts" in sys.argv
    if DRAFTS: sys.argv.remove("--drafts")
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
    if DRAFTS: push_drafts(pub, draft)
