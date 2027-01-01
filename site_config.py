# -*- coding: utf-8 -*-
"""site_config.py - הגדרות האתר שאינן נתוני מערכת.
   USERS_API: כתובת ה-Web App של users_admin/Code.gs (ניהול משתמשים חי).
              ריק = הלוח נכנס רק לפי access_map.json, בלי לשונית משתמשים.
   USERS_OWNER: הגיבוב (לא הת"ז) של מי שרואה את לשונית המשתמשים - אסיף.
              אותו גיבוב כבר מופיע ב-access_map.json ובלוח, ולכן אינו סוד."""
USERS_API = "https://script.google.com/macros/s/AKfycbwJyZr8roh7yF0P32iXu2MgMoz95K62urGr_BAVOeAsWhMjqP-J3JQP87XKZanTpxNI/exec"
USERS_OWNER = "41f9510f74c6f9b8cbce9d8e4e8935e07529928654e13e3261cd25397b4c2794"
# כניסה ללוח דרך ניהול הצוות (10.12.2026): מי שלא ברשימת הלוח נבדק/ת בשרת הכניסה של ניהול הצוות (adgordon/server,
# פעולה who - גיבוב אחד, בלי מייל). ניהול הצוות = המקום היחיד שבו מוסיפים אנשים וגם ת"ז. ריק = כמו קודם.
HUB_WHO = "https://script.google.com/macros/s/AKfycbybc8g3EQJ0Ki6YLg7WWwhsUGi_KlIEWcciPugCN0voO1S1INHxTZDHQ5oiPy64gLe0/exec"
# בורר הטיוטות בלוח המפורסם (רק להנהלה): רשימת הטיוטות בענף drafts (version_export --drafts). ריק = בלי בורר
DRAFTS_INDEX = "https://raw.githubusercontent.com/asifbenish-tech/gordon-timetable/drafts/index.json"
# קישור לבדיקת טיוטה (30.12.2026): .../gordon-timetable/?draft=<מזהה> - מי שברשימה רואה את כל הטיוטה, רק לצפייה.
# כל השאר (גם אם קיבלו את הקישור) רואים את הלוח הרגיל שלהם. לסגור את הבדיקה = למחוק את השורה ולפרסם.
DRAFT_REVIEW = {}   # נסגר 01.01.2027: zofia_tali פורסמה. דוגמה: {"<מזהה>": ["שרית", "אלי", "לייה"]}
# מי רואה את בורר הגרסאות בלוח (החלטת המנהל 01.01.2027): רק אלה, לפי שם ב-access_map.json. כל השאר, גם מי שרשום/ה כהנהלה,
# רואים רק את המערכת המפורסמת. ללוח נכנסים הגיבובים (לא השם), כך שזה לא תלוי בשם שניהול הצוות מחזיר.
DRAFT_PICKERS = ["אסיף", "דאפי"]
