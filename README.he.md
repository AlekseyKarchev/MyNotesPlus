# MyNotesPlus

[English](README.md) | [Русский](README.ru.md) | **עברית**

פתקים אישיים עם תיקיות, תת-תיקיות, צבעים, תמונות, קישורים והערות מעוצבות.
עובד באנדרואיד, באייפון ובמחשב. הנתונים נשארים במחשב שלכם.

## יכולות

**פתקים**
- כותרת, תיקייה, קישור, כמה תמונות (מוקטנות בדפדפן ונבדקות בשרת) והערה מעוצבת (מודגש, נטוי, קו תחתון, גודל)
- בכל פתק מוצג תאריך היצירה (השרת קובע אותו, אי אפשר לשנות)
- אפשר לערוך כותרת וטקסט ישירות על הכרטיס; הפתק נפתח בחלון גדול עם גלריה; אפשר להעתיק פתק ולגרור אותו לתיקייה אחרת
- מועדפים: לוחצים על הלב בפתק, ודף **Favorites** מציג רק פתקים כאלה
- חיפוש לפי כותרת והערה, וגם לפי מילים שנאמרות או נכתבות בסרטון שבקישור

**סדר בפתקים**
- תגיות (לחיצה על תגית מסננת), הצמדת פתק לראש הרשימה, פתק מתבנית (Recipe, Trip, Flight ... או שלכם)
- סל מחזור עם שחזור (30 יום) והיסטוריית שינויים לכל פתק עם שחזור בלחיצה. פרטים: [docs/NOTES-FEATURES.md](docs/NOTES-FEATURES.md)

**תיקיות**
- תיקיות ותת-תיקיות עד 3 רמות, צבע אחד לכל תיקייה ראשית, שמות ייחודיים בכל רמה
- **All notes** מציג את רשימת התיקיות הראשיות; תיקייה פתוחה מציגה את תת-התיקיות שלה ככרטיסים מעל הפתקים
- שינוי שם ומחיקה של תיקייה מהכרטיס שלה או מהעץ בצד; העתקה והדבקה, וגרירה להעברה או להעתקה
- כפתור אחד סוגר את כל התיקיות הפתוחות בעץ

**פגישות ותורים (רופאים וכד')**
- תאריך, שעה, כתובת, טלפון והערות; לחיצה על הכתובת פותחת מפה, ולחיצה על הטלפון מחייגת
- תזכורת כמה שעות או ימים מראש: הודעה מופיעה בראש האפליקציה, ומייל נשלח לכתובת אחת שבחרתם (כל שירות SMTP חינמי)

**תמלול סרטונים (קישורי YouTube ו-Facebook)**
- כתוביות או זיהוי דיבור (Whisper) הופכים את הסרטון לטקסט; מתווספים אליו כותרת הדף, התיאור עם הקישורים והתגובות המובילות
- טקסט שמצויר על תמונת הסרטון (מחירים, קישורים, כיתובים) נקרא באמצעות OCR ומתווסף גם הוא
- אפשר לכתוב או לתקן את הטקסט ידנית, לפתוח אותו בחלון נפרד, להעתיק אותו ולחפש בו

**מראה ושימוש**
- לוח שנה חודשי לפגישות
- פריסה לטלפון עם לשוניות, ופריסה למחשב עם עץ תיקיות; תצוגת כרטיסים או שורות; מצב מסך מלא
- מצב יום או מצב כהה, נבחרים בשני כפתורים (שמש / ירח)
- טקסט בעברית, ברוסית ובאנגלית (עם תמיכה בכתיבה מימין לשמאל); אפשר להוסיף למסך הבית של הטלפון
- כל מחיקה שואלת "Are you sure you want to delete ...?" (Yes / No); לפני התשובה Yes דבר לא נמחק ממסד הנתונים

**חשבונות וייצוא**
- כניסה עם סיסמה, לכל משתמש נתונים פרטיים משלו; דף מנהל: יצירה, איפוס סיסמה, השבתה ומחיקה של חשבונות
- ייצוא פתק, תיקייה או הכול ל-PDF (כמה קבצים מגיעים בקובץ zip)
- תיעוד Swagger / OpenAPI של כל ה-API (`backend/openapi.yaml`)

## מבנה הפרויקט

    backend/    API ב-Python + Flask (הוא גם מגיש את קבצי הממשק)
      app.py            מכאן מתחילים
      openapi.yaml      חוזה Swagger / OpenAPI של כל ה-API
      mynotes/          מחלקה קטנה אחת בכל קובץ
    frontend/   הממשק: HTML, CSS ומודולי JavaScript רגילים (בלי בנייה, בלי CDN)
      index.html, css/styles.css, js/*.js, icons/, manifest.webmanifest
    data/       notes.db ו-uploads/ (נוצרים בהרצה הראשונה, לא נכנסים ל-git)

## חשבונות (כניסה)

לכל מי שמשתמש באפליקציה יש חשבון, והוא רואה רק את התיקיות, הפתקים והתמונות **שלו**. שני תפקידים: `admin`
(יוצר חשבונות, מאפס סיסמאות, משבית ומוחק חשבונות; רואה כמה פתקים יש בחשבון, אבל לא את הפתקים עצמם)
ו-`user`. אין הרשמה פומבית: מנהל יוצר חשבונות, לכל אחד סיסמה זמנית שחובה להחליף בכניסה הראשונה.

    cd backend
    python manage_users.py create-admin NAME          # המנהל הראשון (מקבל את הפתקים שנוצרו לפני החשבונות)
    python manage_users.py create NAME --generate     # משתמש עם סיסמה זמנית (--final = הסיסמה סופית)
    python manage_users.py list | reset-password NAME | disable NAME | enable NAME | delete NAME

כשאין שום חשבון, האפליקציה לא דורשת כניסה (לשימוש ביתי בלבד). באפליקציה: השם שלכם (למטה בצד) -> Account:
החלפת סיסמה, יציאה, ולמנהלים "Manage users" = הדף `/admin` (הוספת אנשים, קביעה או איפוס סיסמה, השבתה, מינוי למנהל, מחיקה).

## שרת חינמי (מומלץ)

**[docs/ALWAYSDATA-GUIDE.md](docs/ALWAYSDATA-GUIDE.md)** (ברוסית): אירוח חינמי ב-alwaysdata, צעד אחר צעד. נקודת הכניסה
לאירוח `backend/wsgi.py` לא עולה כל עוד אין מנהל. `scripts/make-deploy-zip.sh` אורז את התוכנה להעלאה.

## שימוש יומיומי (טלפון, מכל מקום)

הדרכה צעד אחר צעד: **[docs/SETUP-GUIDE.md](docs/SETUP-GUIDE.md)** (ברוסית): הפעלה אוטומטית, גישה מהטלפון מכל מקום עם Tailscale, גיבויים.

## הרצה

    cd backend
    pip install -r requirements.txt
    python app.py

בטרמינל מודפסות שתי כתובות:

- `https://localhost:5443` למחשב הזה
- `https://192.168.x.x:5443` לטלפון (אותה רשת Wi-Fi)

הגדרות (משתני סביבה): `PORT` (ברירת מחדל 5443), `HOST` (`0.0.0.0` = גם מהטלפון באותה רשת Wi-Fi, ברירת מחדל; `127.0.0.1` = רק מהמחשב הזה),
`MYNOTES_DATA_DIR` (היכן נמצאים `notes.db` ו-`uploads/`).
האפליקציה עובדת ב-**https** (תעודה בחתימה עצמית נוצרת ב-`data/tls/`; הדפדפן מזהיר עד שתסמכו עליה, ראו [docs/HTTPS.md](docs/HTTPS.md)). `MYNOTES_LOCAL_TLS=0` מחזיר http רגיל.
ברירת המחדל היא פורט 5443 (פורט 5000 תפוס על ידי AirPlay ב-macOS). פורט אחר: `PORT=8080 python app.py`.

## תיעוד ה-API (Swagger)

החוזה נמצא ב-`backend/openapi.yaml`. כשהשרת רץ הוא זמין בכתובת
`https://localhost:5443/api/openapi.yaml`. כדי לראות אותו כדף Swagger, הדביקו את הקובץ ב-
https://editor.swagger.io (אונליין) או פתחו אותו בתוסף OpenAPI של PyCharm.

## פגישות ומיילי תזכורת

הדף **Appointments** (הרשימה בצד, או לשונית בטלפון): כותרת, סוג (Doctor, Dentist, Meeting ... או מילה משלכם), תאריך, שעה, כתובת, טלפון, הערות ותזכורת
"N דקות / שעות / ימים מראש". כשהזמן מגיע מופיעה הודעה ירוקה בראש האפליקציה (היא צריכה להיות פתוחה), ומייל אחד נשלח לכתובת שב-**Account**.

כדי לקבל מיילים צריך שולח, כל שירות SMTP חינמי. בקצרה עם **Brevo** (300 מיילים ביום, בחינם):

1. הירשמו ב-https://www.brevo.com. הוסיפו ואשרו כתובת שולח (Senders), ואז צרו **מפתח SMTP** (SMTP & API -> SMTP). שימו לב ל-*Login* (`...@smtp-brevo.com`).
2. צרו את הקובץ `data/mail.env` (הוא לא נכנס ל-git, אל תשתפו אותו):

        MYNOTES_SMTP_HOST=smtp-relay.brevo.com
        MYNOTES_SMTP_PORT=587
        MYNOTES_SMTP_SECURITY=starttls
        MYNOTES_SMTP_USER=<ה-Login מ-Brevo>
        MYNOTES_SMTP_FROM=<כתובת השולח המאושרת>
        MYNOTES_SMTP_PASSWORD=<כל מפתח ה-SMTP>

3. הפעילו מחדש את האפליקציה. ב-**Account** כתבו את כתובת המייל שלכם ולחצו **Send test**.

גם Gmail עם סיסמת אפליקציה מתאים (`smtp.gmail.com`), אבל לפעמים Google סוגר את החיבור מחשבון חדש או מרשת של חברה. פרטים, שירותים נוספים,
משימה מתוזמנת ב-alwaysdata ופתרון תקלות: [docs/APPOINTMENTS.md](docs/APPOINTMENTS.md).

## תמלול קישורי YouTube / Facebook

בפתק עם קישור כזה יש כפתור בועת דיבור: הוא יוצר טקסט מהסרטון (כתוביות YouTube או זיהוי דיבור Whisper
במחשב שלכם), וחיפוש מוצא מילים שנאמרו בסרטון. טקסט שמצויר על התמונה נקרא באמצעות OCR.
החבילות הנוספות מותקנות בפקודה `.venv/bin/python -m pip install -r backend/requirements-transcripts.txt`.
פרטים: `docs/TRANSCRIPTS.md`.

## הוספה למסך הבית של הטלפון

- אייפון (Safari): "שיתוף", ואז "הוסף למסך הבית"
- אנדרואיד (Chrome): תפריט שלוש הנקודות, ואז "הוסף למסך הבית" או "התקן אפליקציה"

## ייצוא ל-PDF

הכפתור "Export PDF" בסרגל הכלים (או סמל ההורדה על תיקייה או פתק): בוחרים תיקיות, ואז PDF אחד לכל תיקייה, אחד לכל פתק,
או PDF אחד עם הכול. כמה קבצים מגיעים בקובץ zip שבו התיקיות משקפות את שלכם; כל שם מתחיל במספר כדי לשמור על
הסדר. נדרשות החבילות שב-`requirements.txt` (`fpdf2`, `uharfbuzz`) והגופנים שב-`backend/fonts/` (DejaVu Sans:
לטינית, קירילית, עברית). אימוג'י ותווים סיניים או יפניים אינם בגופן הזה.

## גיבוי

`scripts/backup.sh` יוצר קובץ `.tar.gz` אחד ובטוח של מסד הנתונים והתמונות ב-`~/MyNotesPlus-backups` (עובד בזמן שהאפליקציה רצה, שומר 30 גיבויים).
`scripts/autostart.sh install` מפעיל את האפליקציה אוטומטית בכניסה למערכת (macOS).

## מפת הקוד של השרת

| קובץ | מחלקה | תפקיד |
|---|---|---|
| database.py | Database | פותח את SQLite ומריץ שאילתות |
| comment_cleaner.py | CommentCleaner | משאיר בהערות רק מודגש, נטוי, קו תחתון וגודל |
| link_cleaner.py | LinkCleaner | מתיר רק קישורי http/https |
| user_repository.py / auth_api.py / users_api.py | UserRepository, AuthApi, UsersApi | חשבונות, כניסה (/login, cookie, 5 ניסיונות ואז המתנה של 5 דקות), סיסמאות זמניות, ניהול משתמשים |
| workspace.py / workspace_api.py | Workspaces | נותן לכל בקשה רק את התיקיות והפתקים של המשתמש המחובר |
| login_throttle.py / secret_key.py | LoginThrottle, load_secret_key | הגנה מפני ניחוש סיסמאות, המפתח שחותם את ה-cookie של הכניסה |
| duplicator.py | Duplicator | מעתיק פתק או תיקייה שלמה עם התמונות |
| pdf_document.py | PdfDocument | מצייר פתקים ל-PDF (טקסט, תמונות, עברית, סימניות) |
| exporter.py | Exporter | PDF לכל תיקייה / פתק / הכול, zip עם תיקיות ממוספרות |
| export_api.py | ExportApi | /api/export ו-/api/notes/{id}/pdf |
| picture_store.py | PictureStore | בודק, שומר ומוחק קובצי תמונות |
| type_repository.py | TypeRepository | תיקיות מקוננות עד 3 רמות, שמות ייחודיים בכל רמה |
| note_repository.py | NoteRepository | פתקים והתמונות שלהם |
| types_api.py / notes_api.py | TypesApi / NotesApi | נתיבי ה-API |
| site_routes.py | SiteRoutes | קובצי הממשק, העלאות, openapi.yaml |
| transcript_repository.py | TranscriptRepository | תמלולים וחיפוש טקסט מלא (SQLite FTS5) |
| transcriber.py | Transcriber | קישור -> טקסט: כתוביות YouTube, או צליל + Whisper, בתוספת הטקסט שעל התמונה |
| screen_reader.py | ScreenReader | קורא טקסט שמצויר על פריימים של סרטון (OCR, rapidocr) |
| transcript_worker.py | TranscriptWorker | תור ברקע, משימה אחת בכל פעם |
| transcripts_api.py | TranscriptsApi | /api/notes/{id}/transcript, /api/transcripts, /api/search |
| video_link.py | VideoLink | מותרות רק כתובות YouTube ו-Facebook |
| appointment_repository.py / appointments_api.py | AppointmentRepository, AppointmentsApi | פגישות, אזורי זמן, מה הגיע זמנו; הנתיבים |
| mailer.py / reminder_worker.py | Mailer, ReminderWorker | מיילי תזכורת דרך כל שירות SMTP (`docs/APPOINTMENTS.md`) |
| notes_app.py | NotesApp | מרכיב הכול ומפעיל את השרת |

## מפת הקוד של הממשק (frontend/js)

main.js (התחלה, לחיצות), state.js (מה על המסך), api.js (קריאות לשרת), render.js (ציור),
editor.js (חלון הפתק), inline.js (עריכת שדה אחד בכרטיס או בשורה), viewer.js (תצוגה גדולה של פתק), folders.js (ניהול תיקיות), folderActions.js (שינוי שם ומחיקה של תיקייה), colors.js, confirm.js (חלונות Yes / No), theme.js (בהיר / כהה / אוטומטי), transcriptDialog.js (חלון התמלול),
selectors.js, nav.js (בחירת תיקייה / כניסה לתיקייה), dnd.js (גרירה ושחרור), clipboard.js (העתקה / הדבקה), export.js (חלון ייצוא ל-PDF), dom.js.

פריסה למחשב (חלון ברוחב 720px ומעלה): חלון אחד ממוסגר עם חלקים נפרדים שנגללים לבד:
חלק שמאלי 1 = עץ התיקיות (`sideTree.js`: מונים, פתיחה / סגירה, "+ folder" לתיקייה ראשית ו-
"+ sub-folder" בכל רמה, לחיצה כפולה על תיקייה הופכת אותה לשורש הראשי, הכפתור "Main root" מחזיר אחורה), חלק שמאלי 2 = צבע התיקייה הנבחרת (`sideColor.js`),
`side.js` מחבר ביניהם, מימין = שורת חיפוש, נתיב וכרטיסים. בחלון צר מ-720px משתמשים בפריסת הטלפון עם הלשוניות.

## הערות

- ב-Windows ייתכן שתתבקשו לאשר ל-Python לעבור בחומת האש בהרצה הראשונה. אשרו עבור רשתות פרטיות.
- כדי שהטלפון יגיע לאפליקציה, המחשב חייב להיות דלוק והפקודה `python app.py` חייבת לרוץ.
- לשימוש מחוץ ל-Wi-Fi הביתי, העלו את התוכנה לשרת קטן או השתמשו ב-VPN פרטי כמו Tailscale.

---

© 2026 Aleksey Karchev. כל הזכויות שמורות, ראו [LICENSE](LICENSE).
