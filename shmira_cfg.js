// הגדרות לוח השמירות - מקום אחד, נקרא גם מ-shmira.html וגם מכרטיס הפורטל (shmira_next.js).
// USERS_API: שרת המשתמשים של לוח המערכות (אותו ערך כמו USERS_API ב-site_config.py).
// DUTY_API: כתובת ה-Web App של shmira_admin/Code.gs. ריק = הלוח מ-shmira_board.json,
//           והסידור נשמר רק במכשיר של העורך (מצב ניסיון).
// LABEL: איך להציג שם (להבדיל בין שמות פרטיים זהים).
window.SHMIRA_CFG = {
  USERS_API: "https://script.google.com/macros/s/AKfycbwJyZr8roh7yF0P32iXu2MgMoz95K62urGr_BAVOeAsWhMjqP-J3JQP87XKZanTpxNI/exec",
  DUTY_API: "https://script.google.com/macros/s/AKfycbzLU5maiaRLBj0KDiTA0LrXEM_UZk1PLdh2dXsUt4BklUuOJHx7d78TosZfDY2k7Ae6/exec",
  LABEL: {"אורנה": "אורנה לוי", "גלית": "גלית ב", "גלית זינגר": "גלית ז", "לי-אור": "ליאור שפירא", "שיר": "שיר אופיר"}
};
