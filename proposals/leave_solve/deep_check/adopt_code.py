# -*- coding: utf-8 -*-
"""Generic, default-off knobs for the repo (run only after the principal approves a package):
   data2.FIXED_FREE, data2.PE_SWAP, engine _zho fix, checks #5 data-driven, propose.py "stab_from".
   All defaults keep the published system identical (verify with proposals/refactor_check)."""
import io, os, sys
ROOT = os.environ.get("ADOPT_ROOT", "/home/user/gordon-timetable")

def patch(rel, old, new):
    p = os.path.join(ROOT, rel); s = io.open(p, encoding="utf-8").read()
    assert s.count(old) == 1, f"{rel}: patch point found {s.count(old)}x: {old[:70]}"
    io.open(p, "w", encoding="utf-8").write(s.replace(old, new))

# ---- data2: two knobs, default off ----
patch("data2.py", "FILL_MIN2 = False\n",
      "FILL_MIN2 = False\n"
      "# מורה של שיעורים קבועים (FIXED_LESSONS - צבי) רשאי/ת ללמד שעות רגילות ביסודי גם במשבצות האלה: {מורה: [(יום, שעה), ...]}.\n"
      "# המנוע: שאר הזמן נשאר רק השיעורים הקבועים. ברירת מחדל: אף אחד\n"
      "FIXED_FREE = {}\n"
      "# פאני וחסן יכולים להחליף כיתות: כל כיתה שומרת על מספר שעות הספורט שלה וכל מורה על סך השעות שלו/ה. ברירת מחדל: כבוי\n"
      "PE_SWAP = False\n")

# ---- engine: PE_SWAP ----
patch("engine.py", "for t,(cap,cls) in POOL.items():\n    for c in cls: allowed[c].add(t)\n",
      "for t,(cap,cls) in POOL.items():\n    for c in cls: allowed[c].add(t)\n"
      "if PE_SWAP:   # data2: פאני וחסן יכולים להחליף כיתות (כל כיתה עם הספורט שלה)\n"
      "    for c in CLASSES:\n"
      "        if rem.get(\"חסן\",{}).get(c,0)+rem.get(\"פאני\",{}).get(c,0)>0: allowed[c]|={\"חסן\",\"פאני\"}\n")
patch("engine.py", "        if v: m.Add(sum(v)==rem.get(t,{}).get(c,0))\n",
      "        if v and not PE_SWAP: m.Add(sum(v)==rem.get(t,{}).get(c,0))\n"
      "if PE_SWAP:   # כל כיתה - אותו מספר שעות ספורט; כל מורה - אותו סך שעות\n"
      "    for c in CLASSES:\n"
      "        v=[x[(c,s,t)] for t in (\"חסן\",\"פאני\") for s in NONFRI if (c,s,t) in x]\n"
      "        if v: m.Add(sum(v)==rem.get(\"חסן\",{}).get(c,0)+rem.get(\"פאני\",{}).get(c,0))\n"
      "    for t in (\"חסן\",\"פאני\"):\n"
      "        m.Add(sum(x[(c,s,t)] for c in CLASSES for s in NONFRI if (c,s,t) in x)==sum(rem.get(t,{}).values()))\n")
# ---- engine: FIXED_FREE ----
patch("engine.py", "    for _k in [k for k in x if k[2]==_ft and (k[0],k[1]) not in FIXED_LESSONS]:\n",
      "    for _k in [k for k in x if k[2]==_ft and (k[0],k[1]) not in FIXED_LESSONS and k[1] not in FIXED_FREE.get(_ft,())]:   # FIXED_FREE: data2\n")
# ---- engine: צבי joins הילה only where he is not teaching elementary ----
patch("engine.py", 'if out[_c].get(f"{_s[0]},{_s[1]}","").endswith("– הילה")}   # רק אם באמת השיעור של הילה נשאר שם',
      'if out[_c].get(f"{_s[0]},{_s[1]}","").endswith("– הילה")   # רק אם באמת השיעור של הילה נשאר שם\n'
      '          and not any(sol.Value(_v9) for (_c9,_s9,_t9),_v9 in x.items() if _t9=="צבי" and _s9==_s)}   # ולא כשהוא מלמד אז ביסודי (FIXED_FREE)')

# ---- checks #5: a תל"ן teacher may teach a class from her QUOTA or her ELEM_POOL classes; teachers with 0 תל"ן hours are regular teachers ----
patch("checks.py", "from data2 import CLASSES, SLOTS, DAY_NAMES, DAYS_OFF2, HOMEROOM, FRIDAY_TEACHER, QUOTA\n",
      "from data2 import CLASSES, SLOTS, DAY_NAMES, DAYS_OFF2, HOMEROOM, FRIDAY_TEACHER, QUOTA, ELEM_POOL, TLN_HOURS\n")
patch("checks.py", '''        if S[c][f"{d},{h}"] in ("יעל", "חגית", "יפעת", "הילית", "מאמי") and c not in QUOTA.get(S[c][f"{d},{h}"], {}):   # מורת תל"ן שהיא גם מורה בכיתה (QUOTA) - מותר''',
      '''        _t5 = S[c][f"{d},{h}"]
        if _t5 in _TLN5 and c not in QUOTA.get(_t5, {}) and c not in _pool5(_t5):   # מורת תל"ן שהיא גם מורה בכיתה (QUOTA / ELEM_POOL) - מותר''')
patch("checks.py", "# 5. מורות תל\"ן לא בכיתות\n",
      "# 5. מורות תל\"ן לא בכיתות (מורה בלי שעות תל\"ן בהצעה - למשל יפעת כמחנכת - היא מורה רגילה)\n"
      "_TLN5 = {t for t in (\"יעל\", \"חגית\", \"יפעת\", \"הילית\") if TLN_HOURS.get(t, 1)} | {\"מאמי\"}\n"
      "def _pool5(t):\n"
      "    v = ELEM_POOL.get(t)\n"
      "    if not v: return set()\n"
      "    return set(CLASSES) if v[1] == \"*\" else (set(v[1]) if isinstance(v[1], (list, tuple)) else {c for c in CLASSES if c[0] in v[1]})\n")

# ---- propose.py: stab_from = stability against a saved solution in the proposal folder (e.g. the draft the principal saw) ----
patch("propose.py", "    # 3. סביבה למנוע\n",
      "    if cfg.get(\"stab_from\"):   # יציבות מול פתרון שמור בתיקיית ההצעה (למשל הטיוטה שהמנהל כבר ראה) - לשנות ממנו כמה שפחות\n"
      "        sd = os.path.join(pdir, cfg[\"stab_from\"])\n"
      "        for a, b in ((\"sol_J.json\", \"baseline_J.json\"), (\"sol_hat_model.json\", \"baseline_hat.json\"), (\"tln_map.json\", \"baseline_tln.json\"), (\"co_zofia3.json\", \"baseline_co.json\")):\n"
      "            if os.path.exists(os.path.join(sd, a)): shutil.copy2(os.path.join(sd, a), os.path.join(bdir, b))\n"
      "        print(f\"יציבות מול: {cfg['stab_from']}\")\n\n"
      "    # 3. סביבה למנוע\n")
patch("propose.py", "    text = \"\\n\".join(lines)\n",
      "    if cfg.get(\"stab_from\") and os.path.exists(os.path.join(pdir, cfg[\"stab_from\"], \"sol_hat.json\")):   # מול הגרסה שהמנהל כבר ראה\n"
      "        sd = os.path.join(pdir, cfg[\"stab_from\"])\n"
      "        l3, _ = report(f\"מול הגרסה הקודמת ({cfg['stab_from']})\", json.load(io.open(os.path.join(sd, \"sol_J.json\"), encoding=\"utf-8\")),\n"
      "                       json.load(io.open(os.path.join(sd, \"sol_hat.json\"), encoding=\"utf-8\")))\n"
      "        lines += [\"\"] + l3\n"
      "    text = \"\\n\".join(lines)\n")
print("repo knobs applied (all default off)")
