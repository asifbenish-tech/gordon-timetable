# -*- coding: utf-8 -*-
import io, json, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
DN = ["ראשון", "שני", "שלישי", "רביעי", "חמישי", "שישי"]
a = json.load(io.open("/home/user/gordon-timetable/proposals/leave_solve/out/tln_map.json", encoding="utf-8"))
b = json.load(io.open(os.path.join("runs", sys.argv[1], "tln_map.json"), encoding="utf-8"))
ks = sorted(set(a) | set(b))
ch = [(k, a.get(k, ""), b.get(k, "")) for k in ks if a.get(k, "") != b.get(k, "")]
print(f'תל"ן: {len(ch)} שינויים מול הטיוטה')
for k, x, y in ch:
    c, s = k.split("|"); d, h = s.split(",")
    print(f"   {c} | {DN[int(d)]} ש{h}: {x or '—'}  ←  {y or '—'}")
