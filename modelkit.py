# -*- coding: utf-8 -*-
"""modelkit.py - המודל של המנוע, עם זיכרון: כל אילוץ יודע מאיזו שורה בקוד הוא בא.
   מזה נגזרים שני דברים:
   1. בדיקת מערכת קיימת מול *כל* כללי הפותר (AUDIT=1, דרך rulecheck.py) - גם מערכת שנערכה ביד.
   2. חריגים מאושרים (published/exceptions.json): כלל שהמערכת המפורסמת שוברת באישור המנהל מתרחב
      בדיוק עד לערך שאושר - ולא יותר. כך הפותר תמיד יודע לשחזר את המפורסמת, וכלל שלא נשבר נשאר קשיח.
   החריג מזוהה לפי תוכן האילוץ (המשתנים והתחום), לא לפי מספר שורה. הצעה שמשנה את הכלל עצמו
   (יום חופש חדש, מכסה אחרת) מקבלת אילוץ אחר - והחריג הישן לא חל עליו."""
import hashlib, io, json, os, sys
from ortools.sat.python import cp_model

EXC_FILE = os.path.join("published", "exceptions.json")

class Model(cp_model.CpModel):
    def __init__(self):
        super().__init__(); self.src = {}
        # ortools מגדיר את Add/AddImplication... כמאפיינים של המופע, ולכן העטיפה נעשית גם כאן על המופע
        for old, new in (("Add", "add"), ("AddMaxEquality", "add_max_equality"), ("AddImplication", "add_implication")):
            setattr(self, old, self._wrap(getattr(super(), new)))
    def _note(self, c, depth=2):
        f = sys._getframe(depth)
        try: self.src[c.index] = (os.path.basename(f.f_code.co_filename) if "published" not in f.f_code.co_filename else "published/extra.py", f.f_lineno)
        except Exception: pass
        return c
    def _wrap(self, f):
        return lambda *a, **k: self._note(f(*a, **k))

def load_exceptions():
    if os.environ.get("PUBLISHED_LAYER", "1") == "0" or os.environ.get("NO_EXC") or not os.path.exists(EXC_FILE):
        return {"cells": [], "rules": []}
    return json.load(io.open(EXC_FILE, encoding="utf-8"))

def _name(P, i): return P.variables[i].name if i >= 0 else "~" + P.variables[-i - 1].name

def signature(P, ct):
    enf = sorted(_name(P, i) for i in ct.enforcement_literal)
    if ct.has_linear():
        L = ct.linear
        body = ("lin", sorted((_name(P, v), int(c)) for v, c in zip(L.vars, L.coeffs)), [int(z) for z in L.domain])
    elif ct.has_bool_or(): body = ("or", sorted(_name(P, i) for i in ct.bool_or.literals))
    elif ct.has_bool_and(): body = ("and", sorted(_name(P, i) for i in ct.bool_and.literals))
    else: return None
    return hashlib.sha1(json.dumps([enf, body], ensure_ascii=False).encode("utf-8")).hexdigest()[:16]

def _widen(dom, v):
    iv = [(dom[i], dom[i + 1]) for i in range(0, len(dom), 2)] + [(v, v)]
    iv.sort(); out = [list(iv[0])]
    for a, b in iv[1:]:
        if a <= out[-1][1] + 1: out[-1][1] = max(out[-1][1], b)
        else: out.append([a, b])
    return [z for p in out for z in p]

def apply_exceptions(m, exc):
    """מרחיב כל כלל שברשימת החריגים עד הערך שאושר. מחזיר כמה חלו."""
    want = {}
    for r in exc.get("rules", []): want.setdefault(r["sig"], []).append(r)
    if not want: return 0
    P = m.Proto(); n = 0
    for ct in P.constraints:
        sg = signature(P, ct)
        if sg not in want: continue
        n += 1
        if ct.has_linear():
            d = [int(z) for z in ct.linear.domain]
            for r in want[sg]: d = _widen(d, r["value"])
            ct.linear.domain.clear(); ct.linear.domain.extend(d)
        else:                                   # אילוץ לוגי: אין "ערך" - מבוטל נקודתית
            ct.clear_constraint() if hasattr(ct, "clear_constraint") else ct.clear()
    return n

def audit(m, fixed):
    """fixed = {אינדקס משתנה: ערך}. מוצא את מספר הכללים הקטן ביותר שהמערכת הזו שוברת.
       מחזיר [(אינדקס אילוץ, ערך או None)], או None אם אין תשובה."""
    P = cp_model.CpModel(); P.Proto().copy_from(m.Proto()); Q = P.Proto()
    for i, v in fixed.items():
        Q.variables[i].domain.clear(); Q.variables[i].domain.extend([v, v])
    rel = {}
    for i in range(len(Q.constraints)):
        ct = Q.constraints[i]
        if not (ct.has_linear() or ct.has_bool_or() or ct.has_bool_and()): continue
        b = P.new_bool_var(f"_ok{i}"); rel[i] = b
        ct.enforcement_literal.append(b.index)
    P.maximize(sum(rel.values()))
    s = cp_model.CpSolver(); s.parameters.num_workers = max(4, os.cpu_count() or 4); s.parameters.max_time_in_seconds = 120
    st = s.solve(P)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return None
    sol = s.response_proto.solution; out = []
    for i, b in rel.items():
        if s.value(b): continue
        ct = m.Proto().constraints[i]
        val = sum(int(c) * int(sol[v]) for v, c in zip(ct.linear.vars, ct.linear.coeffs)) if ct.has_linear() else None
        out.append((i, val))
    return out
