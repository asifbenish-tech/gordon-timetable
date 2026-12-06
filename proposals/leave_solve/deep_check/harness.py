# -*- coding: utf-8 -*-
"""Side experiments on top of proposals/leave_solve (מערכת אחרי חנוכה). Nothing here touches the repo.
   python harness.py <scenario[+scenario...]> [P1T] [--full]
   Default: phase 1 only (minimum number of elementary holes, proven if OPTIMAL).
   --full: phase 1 + phase 2 (stability etc.), writes sol_J.json / sol_hat.json in the run dir."""
import io, json, os, re, shutil, subprocess, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = "/home/user/gordon-timetable"
SRC = os.path.join(ROOT, "proposals", "leave_solve")
HERE = os.path.dirname(os.path.abspath(__file__))
ZVI_SLOTS = [[1, 1], [1, 2], [2, 2], [2, 4], [2, 6]]

S = {}
S["base"] = {}
# ---- deep: regular/homeroom teachers may move hours between classes (total unchanged, min-2 kept) ----
S["deep"] = {"ov": {"data2": {"ELEM_POOL": {t: [0, "*"] for t in ("דליה", "מירי", "יפעת", "צופיה", "פנינה", "שרית", "תניה", "שחר")}}}}
# ---- dhouse: like deep, but each teacher moves only inside her/his own house (בית א = א-ג, בית ב = ד-ו) ----
_A = ["א אנה", "א פנינה", "ב אביטל", "ב יערה", "ג לייה", "ג דליה", "ג דניאל"]
_B = ["ד מירי", "ד אינס", "ה דני", "ה תניה", "ו אורנה", "ו שרית"]
S["dhouse"] = {"ov": {"data2": {"ELEM_POOL": {"דליה": [1, _A], "יפעת": [0, _A], "צופיה": [0, _A], "פנינה": [0, _A], "שחר": [0, _A],
                                               "מירי": [0, _B], "שרית": [0, _B], "תניה": [0, _B]}}}}
# ---- y: only יפעת may teach in other classes of בית א (her total unchanged) ----
S["y"] = {"ov": {"data2": {"ELEM_POOL": {"יפעת": [0, _A]}}}}
# ---- sarit14: שרית's 14 hours in her class become hard (in leave_solve they are soft, 3000 per missing hour) ----
S["sarit14"] = {"post": "\nm.Add(_sh==0)   # ניסוי: שרית 14 בכיתתה - קשיח\n"}
# ---- keep: no teacher teaches fewer elementary hours than in the draft (no unused paid hours); new teachers and צבי excluded ----
S["keep"] = {"post": '''
import json as _j9, io as _i9
_dr9 = _j9.load(_i9.open("_draft_J.json", encoding="utf-8"))
_cnt9 = collections.Counter(t for c in _dr9 for k, t in _dr9[c].items() if t and not k.startswith("5,"))
for _t9, _n9 in _cnt9.items():
    if _t9 in ('תל"ן', "טלי", "ליאת", "ניר", "ענבל", "צבי"): continue
    _v9 = [x[k] for k in x if k[2] == _t9]
    if _v9: m.Add(sum(_v9) >= _n9)
'''}
# ---- pe: the two PE teachers may swap classes (each class keeps its PE hours, each teacher keeps her/his total) ----
S["pe"] = {"env": {"PE_SWAP": "1"}}
# ---- zvi: free 2 of צבי's 5 hours with הילה (Mon 1-2, Tue 2/4/6) for elementary teaching ----
S["zvi"] = {"ov": {"data2": {"FIXED_FREE": {"צבי": ZVI_SLOTS}, "ELEM_POOL": {"צבי": [2, "*"]}, "MAXQ2": {"צבי": 7}}},
            "post": '''
# ---- ניסוי צבי: עד 2 שעות רגילות ביסודי, רק בשעות שבהן הצטרף להילה; לפחות שעתיים בכיתה (כולל משחקי חשיבה) ----
_zr=[x[k] for k in x if k[2]=="צבי" and (k[0],k[1]) not in FIXED_LESSONS]
m.Add(sum(_zr)<=2)
for _c in CLASSES:
    _v=[x[k] for k in x if k[2]=="צבי" and k[0]==_c and (k[0],k[1]) not in FIXED_LESSONS]
    if not _v: continue
    if any(t2=="צבי" and c2==_c for (c2,s2),(t2,l2) in FIXED_LESSONS.items()): continue
    _in=m.NewBoolVar(f"zmin2_{_c}")
    m.Add(sum(_v)>=2).OnlyEnforceIf(_in); m.Add(sum(_v)==0).OnlyEnforceIf(_in.Not())
'''}
# ---- zvim: like zvi, but only Monday 1-2 (his two hours with הילה in ח גלית) ----
S["zvim"] = dict(S["zvi"]); S["zvim"]["ov"] = {"data2": {"FIXED_FREE": {"צבי": [[1, 1], [1, 2]]}, "ELEM_POOL": {"צבי": [2, "*"]}, "MAXQ2": {"צבי": 7}}}
# ---- hh: חגית / הילית up to 2 regular hours each, only where and when they already teach תל"ן ----
S["hh"] = {"ov": {"data2": {"ELEM_POOL": {"חגית": [2, "*"], "הילית": [2, "*"]}}},
           "pre": 'MIN2_SKIP_EXTRA = {"חגית", "הילית"}\n',
           "post": '''
# ---- ניסוי חגית/הילית: שעה רגילה רק בכיתה שבה יש לה תל"ן, רק ביום שהיא בבית הספר, לא במקביל לתל"ן ----
def _tln_duty(u, s):
    v=[hf[k] for k in hf if k[2]==u and k[1]==s]
    v+=[x[(c,s,'תל"ן')] for c in CLASSES if c not in ALEF and u in TLN_PAIR.get(c,()) and (c,s,'תל"ן') in x]
    if u=="חגית": v+=[x[(c,s,'תל"ן')] for c in ALEF if (c,s,'תל"ן') in x]
    if u in ALEF_SUBS: v+=[alef_sub[(u,c,s)] for c in ALEF if (u,c,s) in alef_sub]
    return v
for _u in ("חגית","הילית"):
    _cls=set(c for c in CLASSES if c not in ALEF and _u in TLN_PAIR.get(c,()))
    if _u=="חגית" or _u in ALEF_SUBS: _cls|=set(ALEF)
    for _k in [k for k in x if k[2]==_u]:
        if _k[0] not in _cls or not _tfree(_u,_k[1]): m.Add(x[_k]==0)
    for _s in NONFRI:
        _reg=[x[k] for k in x if k[2]==_u and k[1]==_s]
        if not _reg: continue
        _du=_tln_duty(_u,_s)
        if _du: m.Add(sum(_reg)+sum(_du)<=1)
        _day=[v for s2 in NONFRI if s2[0]==_s[0] for v in _tln_duty(_u,s2)]
        for _r in _reg:
            if _day: m.Add(_r<=sum(_day))
            else: m.Add(_r==0)
'''}
# ---- naomi: נעמי up to 4 elementary hours (her position 20, teaches 16), min-2 ----
S["naomi"] = {"ov": {"data2": {"ELEM_POOL": {"נעמי": [4, "*"]}}}}

def merge(a, b):
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(a.get(k), dict): merge(a[k], v)
        else: a[k] = v
    return a

def patch(path, old, new, count=1):
    s = io.open(path, encoding="utf-8").read()
    assert s.count(old) == count, f"patch point not found ({s.count(old)}x) in {path}: {old[:60]}"
    io.open(path, "w", encoding="utf-8").write(s.replace(old, new))

def build(name, scen):
    d = os.path.join(HERE, "runs", name)
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(os.path.join(SRC, "build"), d, ignore=shutil.ignore_patterns("__pycache__", "*.xlsx", "viewer.html"))
    # restore every tracked input file from the repo (the build dir holds outputs that are also inputs, e.g. sed_J.json)
    files = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True).stdout.decode("utf-8").split("\0")
    for f in files:
        if not f or f.endswith(".pdf") or f.startswith(("proposals/", "attic/", "snapshots/")): continue
        src = os.path.join(ROOT, f); dst = os.path.join(d, f)
        if os.path.isfile(src):
            os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst)
    shutil.copy2(os.path.join(SRC, "out", "sol_J.json"), os.path.join(d, "_draft_J.json"))
    # warm start = the current after-Hanukkah solution (5 holes)
    shutil.copy2(os.path.join(SRC, "out", "sol_J.json"), os.path.join(d, "sol_J.json"))
    if HINT:   # elementary hint from an earlier side run (its phase-1 solution)
        _hp = os.path.join(HERE, "runs", HINT, "p1_J.json")
        if not os.path.exists(_hp): _hp = os.path.join(HERE, "runs", HINT, "sol_J.json")
        _h = json.load(io.open(_hp, encoding="utf-8"))
        _w = json.load(io.open(os.path.join(d, "sol_J.json"), encoding="utf-8"))
        for _c in _h:
            for _k, _t in _h[_c].items(): _w.setdefault(_c, {})[_k] = _t
        json.dump(_w, io.open(os.path.join(d, "sol_J.json"), "w", encoding="utf-8"), ensure_ascii=False)
    shutil.copy2(os.path.join(SRC, "out", "sol_hat_model.json"), os.path.join(d, "sol_hat.json"))
    ov = json.load(io.open(os.path.join(d, "_overrides.json"), encoding="utf-8"))
    pre, post, env = "", "", {}
    for sc in scen:
        merge(ov, json.loads(json.dumps(S[sc].get("ov", {}))))
        pre += S[sc].get("pre", ""); post += S[sc].get("post", ""); env.update(S[sc].get("env", {}))
    json.dump(ov, io.open(os.path.join(d, "_overrides.json"), "w", encoding="utf-8"), ensure_ascii=False)
    ex = io.open(os.path.join(d, "_extra.py"), encoding="utf-8").read()
    io.open(os.path.join(d, "_extra.py"), "w", encoding="utf-8").write(pre + ex + "\n" + post)
    patch(os.path.join(d, "_extra.py"), "_MIN2_SKIP = {\"פאני\", \"חסן\", 'תל\"ן'} | {t for (t, _l) in FIXED_LESSONS.values()}",
          "_MIN2_SKIP = {\"פאני\", \"חסן\", 'תל\"ן'} | {t for (t, _l) in FIXED_LESSONS.values()} | set(globals().get(\"MIN2_SKIP_EXTRA\", ()))")
    e = os.path.join(d, "engine.py")
    # FIXED_FREE: slots where a FIXED_LESSONS teacher may also teach regular elementary hours
    patch(e, "    for _k in [k for k in x if k[2]==_ft and (k[0],k[1]) not in FIXED_LESSONS]:",
             "    for _k in [k for k in x if k[2]==_ft and (k[0],k[1]) not in FIXED_LESSONS and k[1] not in globals().get('FIXED_FREE',{}).get(_ft,())]:")
    # PE_SWAP: PE teachers allowed in every class; per-class PE total and per-teacher total kept
    patch(e, "    for c in cls: allowed[c].add(t)\n",
             "    for c in cls: allowed[c].add(t)\nif os.environ.get('PE_SWAP')=='1':\n    for c in CLASSES:\n        if rem.get('חסן',{}).get(c,0)+rem.get('פאני',{}).get(c,0)>0: allowed[c]|={'חסן','פאני'}\n")
    patch(e, "        if v: m.Add(sum(v)==rem.get(t,{}).get(c,0))\n",
             "        if v and os.environ.get('PE_SWAP')!='1': m.Add(sum(v)==rem.get(t,{}).get(c,0))\n"
             "if os.environ.get('PE_SWAP')=='1':\n"
             "    for c in CLASSES:\n"
             "        v=[x[(c,s,t)] for t in ('חסן','פאני') for s in NONFRI if (c,s,t) in x]\n"
             "        if v: m.Add(sum(v)==rem.get('חסן',{}).get(c,0)+rem.get('פאני',{}).get(c,0))\n"
             "    for t in ('חסן','פאני'):\n"
             "        v=[x[(c,s,t)] for c in CLASSES for s in NONFRI if (c,s,t) in x]\n"
             "        m.Add(sum(v)==sum(rem.get(t,{}).values()))\n")
    # צבי joins הילה only where he is not teaching elementary
    patch(e, 'if out[_c].get(f"{_s[0]},{_s[1]}","").endswith("– הילה")}',
             'if out[_c].get(f"{_s[0]},{_s[1]}","").endswith("– הילה") and not any(sol.Value(_v9) for (_c9,_s9,_t9),_v9 in x.items() if _t9=="צבי" and _s9==_s)}')
    # HOLES_ONLY: report phase 1 and stop
    patch(e, "    _st1=_s1.Solve(m)\n",
             "    class _P1(cp_model.CpSolverSolutionCallback):\n"
             "        def __init__(self): super().__init__(); self.b=None\n"
             "        def on_solution_callback(self):\n"
             "            if self.b is None or self.objective_value<self.b-0.5:\n"
             "                self.b=self.objective_value; print(f'  p1: {self.objective_value:.0f} חוסרים אחרי {self.wall_time:.0f}s (גבול {self.best_objective_bound:.0f})',flush=True)\n"
             "    _st1=_s1.Solve(m,_P1())\n")
    patch(e, "        m.Add(sum(empty.values())<=_h1)\n",
             "        if _os.environ.get('HOLES_ONLY')=='1':\n"
             "            print('P1BOUND:',_s1.BestObjectiveBound(),flush=True)\n"
             "            print('HOLES:',json.dumps([[c,s[0],s[1]] for (c,s),v in sorted(empty.items()) if _s1.Value(v)],ensure_ascii=False),flush=True)\n"
             "            json.dump({c:{f'{s[0]},{s[1]}':next((t for t in allowed[c] if (c,s,t) in x and _s1.Value(x[(c,s,t)])),'') for s in NONFRI} for c in CLASSES},io.open('p1_J.json','w',encoding='utf-8'),ensure_ascii=False)\n"
             "            raise SystemExit(0)\n"
             "        m.Add(sum(empty.values())<=_h1)\n")
    patch(e, '        print("שלב 1 נכשל:",_s1.StatusName(_st1),flush=True)\n',
             '        print("שלב 1 נכשל:",_s1.StatusName(_st1),flush=True)\n'
             "        if _os.environ.get('HOLES_ONLY')=='1': raise SystemExit(3)\n")
    return d, env

FH = False
HINT = None
SD = False
def run(name, scen, p1t, full):
    d, senv = build(name, scen)
    env = dict(os.environ)
    env.update({"OVERRIDES": "_overrides.json", "EXTRA": "_extra.py", "PINS": "_pins.json", "HOLES_FIRST": "1",
                "P1T": str(p1t), "TL": str(p1t + 400), "NODIAG": "1", "WORKERS": "4"})
    if not os.environ.get("STAB"): env.pop("STAB", None)
    if not full: env["HOLES_ONLY"] = "1"
    if SD:   # stability against the after-Hanukkah draft (change as little as possible from what the principal already saw)
        for a, b in (("sol_J.json", "baseline_J.json"), ("sol_hat_model.json", "baseline_hat.json"), ("tln_map.json", "baseline_tln.json"), ("co_zofia3.json", "baseline_co.json")):
            if os.path.exists(os.path.join(SRC, "out", a)): shutil.copy2(os.path.join(SRC, "out", a), os.path.join(d, b))
    if FH:   # junior high frozen on the after-Hanukkah draft (elementary-only search: faster proofs, no junior changes)
        shutil.copy2(os.path.join(SRC, "out", "sol_hat_model.json"), os.path.join(d, "_freeze_H.json")); env["FREEZEH"] = "_freeze_H.json"
    env.update(senv)
    t0 = time.time()
    with io.open(os.path.join(d, "run.log"), "w", encoding="utf-8") as lf:
        rc = subprocess.run([sys.executable, "-u", "engine.py"], cwd=d, env=env, stdout=lf, stderr=subprocess.STDOUT).returncode
    log = io.open(os.path.join(d, "run.log"), encoding="utf-8").read()
    p1 = [l for l in log.splitlines() if l.startswith("שלב 1")]
    holes = next((l[6:].strip() for l in log.splitlines() if l.startswith("HOLES:")), "")
    res = {"name": name, "rc": rc, "secs": round(time.time() - t0), "phase1": p1[-1] if p1 else "", "holes": json.loads(holes) if holes else None}
    if rc not in (0,):
        res["tail"] = log[-1500:]
    io.open(os.path.join(HERE, "results.jsonl"), "a", encoding="utf-8").write(json.dumps(res, ensure_ascii=False) + "\n")
    print(json.dumps(res, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    scen = sys.argv[1].split("+")
    p1t = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 600
    full = "--full" in sys.argv
    FH = "--fh" in sys.argv
    SD = "--sd" in sys.argv
    if "--hint" in sys.argv: HINT = sys.argv[sys.argv.index("--hint") + 1]
    name = "_".join(scen) + ("_fh" if FH else "_jf") + ("_sd" if SD else "") + ("_full" if full else "")
    for sc in scen: assert sc in S, sc
    run(name, [s for s in scen if s != "base"], p1t, full)
