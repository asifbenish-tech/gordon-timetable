# -*- coding: utf-8 -*-
"""rules.py — חוקי מדיניות מוצהרים. כל חוק: שם, תיאור, מתג הפעלה, ופונקציה.
   לביטול חוק: active=False. לשונית 'אילוצים' בלוח נבנית אוטומטית מכאן.
   ctx = globals() של המנוע: m, x (יסודי), hx/hfree (חטיבה), HSLOTS, T9, duty..."""


def r_tamir_subjects(c):
    """תמיר: חינוך/היסטוריה/אזרחות/תנ"ך בכיתות ט — שעתיים כל אחד, אצלו בלבד."""
    m, hx, HSLOTS = c["m"], c["hx"], c["HSLOTS"]
    NEED, OVR = c["NEED"], c["OVR"]
    # המספרים מתוכנית הלימודים (NEED/OVR ב-hdata) - לא עותק כאן. ט אסיף: היסטוריה
    # לפי OVR (השעה ברביעי ש7 ירדה, 06.09).
    for cls, subj in (("ט תמיר", "חינוך"), ("ט אסיף", "אזרחות"), ("ט אסיף", "היסטוריה"),
                      ("ט תמיר", "היסטוריה"), ("ט תמיר", "אזרחות"), ("ט תמיר", 'תנ"ך')):
        n = OVR.get((cls, subj), NEED[subj]["ט"])
        v = [hx[(cls, s2, subj, "תמיר")] for s2 in HSLOTS if (cls, s2, subj, "תמיר") in hx]
        if v: m.Add(sum(v) == n)


def r_leah_not_late(c):
    """תנ"ך של לייה — לא בשעות 6-7 (לא בסוף היום)."""
    m, hx = c["m"], c["hx"]
    for k in [k for k in hx if k[3] == "לייה" and k[1][1] >= 6]:
        m.Add(hx[k] == 0)


def r_het_monday5(c):
    """ח גלית: יום שני — שעה 5 מאוישת (יום של 5+ שעות)."""
    m, hfree = c["m"], c["hfree"]
    m.Add(hfree[("ח גלית", (1, 5))] == 0)


def r_track_day(c):
    """יום המגמות: אחרי 4 שעות מגמה — ש5 שיעור חינוך עם המחנך (בח: מתמטיקה עם
       המורה החיצוני, כי גלית במעגל שיח); בט גם ש6-7 ריקות והולכים הביתה."""
    m, hx, hfree, T9 = c["m"], c["hx"], c["hfree"], c["T9"]
    v5 = [hx[k] for k in hx if k[0] == "ז נעמי" and k[1] == (2, 5) and k[2] == "חינוך"]
    if v5: m.Add(sum(v5) == 1)
    # ז אלי: אלי בכיתתו בש5; פעם בשלושה שבועות במפגשה ומחליף בכיתה (המנהל, 09.12)
    m.Add(c["hfree"][("ז אלי", (2, 5))] == 0)
    for k in [k for k in hx if k[0] == "ז אלי" and k[1] == (2, 5) and k[3] == "חסר מורה"]:
        m.Add(hx[k] == 0)
    va5 = [hx[k] for k in hx if k[0] == "ז אלי" and k[1] == (2, 5) and k[3] == "אלי"]
    if va5: m.Add(sum(va5) == 1)

    m.Add(hfree[("ח גלית", (2, 5))] == 0)
    for k in [k for k in hx if k[0] == "ח גלית" and k[1] == (2, 5) and k[3] in ("גלית", "חסר מורה")]:
        m.Add(hx[k] == 0)
    for c9 in T9:
        v5 = [hx[k] for k in hx if k[0] == c9 and k[1] == (4, 5) and k[2] == "חינוך"]
        if v5: m.Add(sum(v5) == 1)
        for hb in c["MAG_H"]["ט"].get("free_after", []): m.Add(hfree[(c9, (4, hb))] == 1)


def r_sifrut_historia(c):
    """ספרות (נעמי) והיסטוריה (אלי): לפחות שעה אישית בכל כיתת ז ובח (שיר משלימה בשישי)."""
    m, hx, HSLOTS = c["m"], c["hx"], c["HSLOTS"]
    for cz in ("ז נעמי", "ז אלי", "ח גלית"):
        for subj, t in (("ספרות", "נעמי"), ("היסטוריה", "אלי")):
            if cz == "ז אלי" and subj == "ספרות": continue   # ז אלי: שתי שעות הספרות אצל שיר בשישי (אלי 8 בכיתתו)
            v = [hx[(cz, s2, subj, t)] for s2 in HSLOTS if (cz, s2, subj, t) in hx]
            if v: m.Add(sum(v) >= 1)


def r_thursday_67(c):
    """חמישי 6-7: תמיר לא מלמד (חוץ מז נעמי); אלי חסום שם (HEV) - הדרישה שיהיה עם כיתתו בוטלה."""
    m, hx = c["m"], c["hx"]
    for k in [k for k in hx if k[3] == "תמיר" and k[1] in ((4, 6), (4, 7)) and k[0] != "ז נעמי"]:
        m.Add(hx[k] == 0)
    va = [hx[k] for k in hx if k[0] == "ז אלי" and k[1] in ((4, 6), (4, 7)) and k[3] == "אלי"]
    if va: m.Add(sum(va) >= 1)


def r_duty_days(c):
    """סידור חדר אוכל חטיבה: נעמי-שלישי, אלי-שני, ח-חמישי, תמיר-ראשון, אסיף-רביעי."""
    m, duty = c["m"], c["duty"]
    for dc, dd in {"ז נעמי": 2, "ז אלי": 1, "ח גלית": 4, "ט תמיר": 0, "ט אסיף": 3}.items():
        m.Add(duty[(dc, dd)] == 1)


def r_asif_tue5(c):
    """אסיף: שיעור החינוך שאחרי המגמות בשלישי ש5 — שלו; חסר בסוף היום."""
    m, hx = c["m"], c["hx"]
    k = ("ט אסיף", (2, 5), "חינוך", "אסיף")
    if k in hx: m.Add(hx[k] == 1)


def r_galit_spread(c):
    """גלית בכיתתה גם בתחילת השבוע: לפחות שיעור אחד בראשון ואחד ברביעי."""
    m, hx, HDAY = c["m"], c["hx"], c["HDAY"]
    for d in (0, 3):
        v = [hx[k] for k in hx if k[0] == "ח גלית" and k[1][0] == d and k[3] == "גלית"]
        if v: m.Add(sum(v) >= 1)


def r_hadracha_sunday(c):
    """הדרכות ראשון (data2.REGS): המורים לא מלמדים בשעת ההדרכה. נקרא מהטבלאות בפועל (EVENTS2/HEV),
       כך שעקיפה של מורה בהצעה גוברת. החסימה עצמה כבר ב-EVENTS2/HEV - לבדיקה באבחון: REGS_OFF=1."""
    from data2 import REGS, EVENTS2
    from hdata import HEV
    m, x, hx = c["m"], c["x"], c["hx"]
    for r in REGS:
        if r["day"] != 0 or r["kind"] not in ("block", "teach") or r["who"] == "*": continue
        for h in r["hours"]:
            for t in r["who"]:
                if (0, h) in EVENTS2.get(t, []):
                    for k in [k for k in x if k[2] == t and k[1] == (0, h)]: m.Add(x[k] == 0)
                if (0, h) in HEV.get(t, []):
                    for k in [k for k in hx if k[3] == t and k[1] == (0, h)]: m.Add(hx[k] == 0)


def r_tln_ines_sunday(c):
    """התל"ן של ד אינס — ביום ראשון (חגית לא זמינה ברביעי)."""
    m, x = c["m"], c["x"]
    for k in [k for k in x if k[0] == "ד אינס" and k[2] == 'תל"ן' and k[1][0] != 0]:
        m.Add(x[k] == 0)


def r_naomi_sifrut_asif(c):
    """ספרות בט אסיף — שעה אחת עם נעמי במהלך השבוע, לא בשישי."""
    m, hx, HSLOTS = c["m"], c["hx"], c["HSLOTS"]
    v = [hx[("ט אסיף", s2, "ספרות", "נעמי")] for s2 in HSLOTS
         if ("ט אסיף", s2, "ספרות", "נעמי") in hx and s2[0] != 5]
    if v: m.Add(sum(v) == 1)
    for k in [k for k in hx if k[0] == "ט אסיף" and k[2] == "ספרות" and k[1][0] == 5]:
        m.Add(hx[k] == 0)


def r_naomi_sifrut_tet(c):
    """ספרות בט תמיר — נעמי בעצמה, לא חסר מורה."""
    m, hx, HSLOTS = c["m"], c["hx"], c["HSLOTS"]
    v = [hx[("ט תמיר", s2, "ספרות", "נעמי")] for s2 in HSLOTS
         if ("ט תמיר", s2, "ספרות", "נעמי") in hx]
    if v: m.Add(sum(v) == 1)


def r_tamir_tue_covered(c):
    """ט תמיר: יום שלישי בלי חסר מורה — כל שעה עם מורה אמיתי."""
    m, hx = c["m"], c["hx"]
    for k in [k for k in hx if k[0] == "ט תמיר" and k[1][0] == 2 and k[3] == "חסר מורה"]:
        m.Add(hx[k] == 0)


def r_aravit_tamir(c):
    """ערבית בט תמיר — שתי השעות עם מרים, לא חסר מורה."""
    m, hx, HSLOTS = c["m"], c["hx"], c["HSLOTS"]
    v = [hx[("ט תמיר", s2, "ערבית", "מרים")] for s2 in HSLOTS
         if ("ט תמיר", s2, "ערבית", "מרים") in hx]
    if v: m.Add(sum(v) == 2)


def r_tamir_friday_own(c):
    """תמיר בשישי: רק עם הכיתה שלו (ט תמיר)."""
    m, hx = c["m"], c["hx"]
    for k in [k for k in hx if k[3] == "תמיר" and k[1][0] == 5 and k[0] != "ט תמיר"]:
        m.Add(hx[k] == 0)


def r_hila_math_tet(c):
    """הילה: בדיוק 4 שעות מתמטיקה בכל כיתת ט (החמישית - שישי עם צבי)."""
    m, hx = c["m"], c["hx"]
    for cls in ("ט תמיר", "ט אסיף"):
        v = [hx[k] for k in hx if k[0] == cls and k[2] == "מתמטיקה" and k[3] == "הילה"]
        if v: m.Add(sum(v) == 4)


def r_eighth_hour(c):
    """שעה שמינית: רק ח גלית בשני, ורק כשאין ברירה (קנס)."""
    m, hfree = c["m"], c["hfree"]
    for cls in c["HCLASSES"]:
        for d in range(5):
            if (cls, (d, 8)) not in hfree: continue
            if (cls, d) == ("ח גלית", 1): c["OBJ_H"] = c["OBJ_H"] + 400 * hfree[(cls, (d, 8))].Not()
            else: m.Add(hfree[(cls, (d, 8))] == 1)


def r_science_tet_real(c):
    """מדעים בט אסיף - שיעור אמיתי עם הילה, לא שעת "חסר מורה" של שישי."""
    m, hx = c["m"], c["hx"]
    for k in [k for k in hx if k[0] == "ט אסיף" and k[2] == "מדעים" and k[3] == "חסר מורה"]:
        m.Add(hx[k] == 0)


def r_ines_mirit(c):
    """אינס: 8 שעות בד מירי ולא בה תניה."""
    m, x, NONFRI = c["m"], c["x"], c["NONFRI"]
    for cls, n in (("ד מירי", 8), ("ה תניה", 0)):
        v = [x[(cls, s, "אינס")] for s in NONFRI if (cls, s, "אינס") in x]
        if v: m.Add(sum(v) == n)


def r_sima_four(c):
    """סימה: בדיוק 4 שעות בכל אחת מכיתותיה (ד-ו)."""
    m, x, NONFRI = c["m"], c["x"], c["NONFRI"]
    for cls in ("ד מירי", "ד אינס", "ה דני", "ה תניה", "ו אורנה", "ו שרית"):
        v = [x[(cls, s, "סימה")] for s in NONFRI if (cls, s, "סימה") in x]
        if v: m.Add(sum(v) == 4)


def r_pani_pe_overlap(c):
    """פאני: כמה שפחות חפיפה עם בלוקי הספורט של החטיבה (קנס; ביטול מלא אינו אפשרי)."""
    x = c["x"]
    v = [x[(cls, (d, h), "פאני")] for d, hs in c["PE_BLOCKS"].items() for h in hs for cls in c["CLASSES"] if (cls, (d, h), "פאני") in x]
    c["OBJ_E"] = c["OBJ_E"] + 500 * sum(v)


def r_zayin_friday_full(c):
    """כיתות ז: שישי מלא — כל 4 השעות עם שיעור (המחנך; בז אלי — שיר)."""
    m, hfree = c["m"], c["hfree"]
    for cz in ("ז נעמי", "ז אלי"):
        for h in (1, 2, 3, 4):
            m.Add(hfree[(cz, (5, h))] == 0)


RULES = [
    {"id": "tln_ines_sunday", "name": "תל\"ן ד אינס בראשון", "active": True, "fn": r_tln_ines_sunday,
     "desc": "חגית לא מלמדת ברביעי; שעתיים התל\"ן של ד אינס (יעל+חגית) עוברות ליום ראשון."},
    {"id": "tamir_tue_covered", "name": "ט תמיר — שלישי מאויש", "active": True, "fn": r_tamir_tue_covered,
     "desc": "אין חסר מורה בט תמיר ביום שלישי."},
    {"id": "aravit_tamir", "name": "ערבית ט תמיר מאוישת", "active": True, "fn": r_aravit_tamir,
     "desc": "שתי שעות הערבית של ט תמיר — עם מרים, בלי חסר מורה."},
    {"id": "naomi_sifrut_asif", "name": "ספרות בט אסיף עם נעמי", "active": True, "fn": r_naomi_sifrut_asif,
     "desc": "שעת הספרות של ט אסיף — עם נעמי, במהלך השבוע ולא בשישי."},
    {"id": "naomi_sifrut_tet", "name": "נעמי מלמדת ספרות בט תמיר", "active": True, "fn": r_naomi_sifrut_tet,
     "desc": "שעת הספרות של ט תמיר — אצל נעמי, לא חסר מורה."},
    {"id": "hila_math_tet", "name": "הילה - 4 מתמטיקה בכל ט", "active": True, "fn": r_hila_math_tet,
     "desc": "הילה מלמדת בדיוק 4 שעות מתמטיקה בכל כיתת ט; החמישית בשישי עם צבי."},
    {"id": "eighth_hour", "name": "שעה שמינית", "active": True, "fn": r_eighth_hour,
     "desc": "שעה 8 רק בח גלית ביום שני, ורק כשאין ברירה."},
    {"id": "science_tet_real", "name": "מדעים בט אסיף", "active": True, "fn": r_science_tet_real,
     "desc": "המדעים בט אסיף נלמדים עם הילה, לא בשעות החוסר של שישי."},
    {"id": "ines_mirit", "name": "אינס בד מירי", "active": False,   # כבוי מ-20.12 (שינויים במערכת חנוכה: אינס בה תניה, 6 בד מירי)
     "fn": r_ines_mirit,
     "desc": "אינס 8 שעות בד מירי, ולא בה תניה."},
    {"id": "sima_four", "name": "סימה 4 בכל כיתה", "active": True, "fn": r_sima_four,
     "desc": "סימה בדיוק 4 שעות בכל אחת מכיתות ד-ו."},
    {"id": "pani_pe_overlap", "name": "פאני וספורט החטיבה", "active": True, "fn": r_pani_pe_overlap,
     "desc": "כמה שפחות שעות של פאני בזמן הספורט השכבתי של החטיבה."},
    {"id": "tamir_friday_own", "name": "תמיר בשישי עם כיתתו", "active": False, "fn": r_tamir_friday_own,
     "desc": "כבוי מ-03.10: בשישי ש3 תמיר מלמד היסטוריה בט אסיף (FIXED_H)."},
    {"id": "zayin_friday_full", "name": "שישי מלא בכיתות ז", "active": True, "fn": r_zayin_friday_full,
     "desc": "כל 4 שעות שישי מאוישות בכיתות ז — עם המחנך (בז אלי: שיר)."},
    {"id": "hadracha_sunday", "name": "הדרכות יום ראשון", "active": True, "fn": r_hadracha_sunday,
     "desc": "מי שבהדרכה ביום ראשון (טבלת הסדירויות) לא מלמד/ת בשעה הזו - למשל גלית וסימה בש5 (אנגלית, סיגל), שרית ואורנה בש1 (עברית, קטיה)."},
    {"id": "galit_spread", "name": "גלית עם כיתתה בראשון וברביעי", "active": True, "fn": r_galit_spread,
     "desc": "לפחות שיעור אחד של גלית בח בראשון ולפחות אחד ברביעי — לא הכל בסוף השבוע."},
    {"id": "tamir_subjects", "name": "המקצועות של תמיר בט", "active": True, "fn": r_tamir_subjects,
     "desc": 'חינוך, היסטוריה, אזרחות ותנ"ך בכיתות ט — שעתיים כל אחד (חינוך 3 בט אסיף; היסטוריה 1 בט אסיף), תמיר בלבד. שעת הגיבוש בשישי נספרת לו — 24 שעות.'},
    {"id": "leah_not_late", "name": "תנ\"ך לייה לא בסוף היום", "active": True, "fn": r_leah_not_late,
     "desc": "שיעורי התנ\"ך של לייה בח רק בשעות 1-5."},
    {"id": "het_monday5", "name": "ח גלית — שני 5+ שעות", "active": True, "fn": r_het_monday5,
     "desc": "יום שני של ח לא מסתיים אחרי 4 שעות."},
    {"id": "track_day", "name": "יום המגמות", "active": True, "fn": r_track_day,
     "desc": "מגמות ש1-4, ואז ש5: חינוך עם המחנך (ז נעמי, ט); בח - מורה אחר (גלית במפגשה); בז אלי - אלי (פעם בשלושה שבועות במפגשה ומחליף בכיתה). ואז הביתה."},
    {"id": "sifrut_historia", "name": "ספרות והיסטוריה", "active": True, "fn": r_sifrut_historia,
     "desc": "נעמי (ספרות) ואלי (היסטוריה) — לפחות שעה אישית בכל כיתת ז ובח; בז אלי הספרות כולה אצל שיר בשישי."},
    {"id": "thursday_67", "name": "חמישי 6-7", "active": True, "fn": r_thursday_67,
     "desc": "תמיר ואלי לא מלמדים בשעות 6-7 של חמישי."},
    {"id": "duty_days", "name": "תורנות חדר אוכל חטיבה", "active": True, "fn": r_duty_days,
     "desc": "ז נעמי-שלישי · ז אלי-שני · ח-חמישי · ט תמיר-ראשון · ט אסיף-רביעי (בש5 עם המחנך)."},
    {"id": "asif_tue5", "name": "אסיף בשלישי ש5", "active": True, "fn": r_asif_tue5,
     "desc": "החינוך שאחרי המגמות בכיתתו — איתו; אם יש חסר הוא בסוף היום."},
]


def apply(ctx):
    n = 0
    _off = [i for i in __import__("os").environ.get("RULES_OFF", "").split(",") if i]
    for r in RULES:
        if r["id"] in _off: r["active"] = False; print(f"rules: {r['id']} כבוי (RULES_OFF)")
    for r in RULES:
        if r["active"]:
            r["fn"](ctx); n += 1
    print(f"rules: הוחלו {n}/{len(RULES)} חוקים")


def export():
    """ללשונית האילוצים בלוח."""
    return [(r["name"] + ("" if r["active"] else " (כבוי)"), r["desc"]) for r in RULES]
