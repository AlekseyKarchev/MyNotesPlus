# Appointments (meetings, doctor visits ...)

Page **Appointments** (left list, or the tab on the phone). Every appointment has: title, type (choose Doctor, Dentist, Meeting, Lawyer, Bank, Other or write your own word), date, time,
address, phone, comments and a **reminder**: a number of minutes, hours or days before the start (empty = no reminder).

- Tap the address to open it on the map, tap the phone number to call. The check mark = done, the pencil = edit, the bin = delete (asks Yes / No).
- The list is grouped: Today, Tomorrow, This week, Later, Past. Past and done ones are pale.
- The time is saved in UTC together with the time zone of the device that set it, so a reminder is right after a clock change.
- Everybody sees only their own appointments.

## Reminder message in the app
Every minute the page asks the server which reminders are due. A green message appears at the top: title, time, address, phone,
with **Open** and **Dismiss**. It shows while the app is open (a tab or the app on the home screen). It comes back only if you change
the time or the reminder of that appointment. A meeting that is done, or more than a day past, does not remind.

## Reminder e-mail (to one address)
On the Appointments page: "Send reminders to this e-mail" -> Save -> Send test. One address for the whole account.
When the reminder time arrives, one e-mail goes to that address (title, time, address, phone, comments). Empty address = no e-mails.

The server needs a mail service. Any **free SMTP** works; the settings are environment variables (the password is never stored in the database):

| Variable | Meaning |
|---|---|
| `MYNOTES_SMTP_HOST` | server name, for example `smtp.gmail.com` (empty = e-mail is off) |
| `MYNOTES_SMTP_PORT` | `587` (default) or `465` |
| `MYNOTES_SMTP_SECURITY` | `starttls` (default, port 587) or `ssl` (port 465) |
| `MYNOTES_SMTP_USER` | login of the mail account |
| `MYNOTES_SMTP_PASSWORD` | its password |
| `MYNOTES_SMTP_FROM` | the sender address (empty = the user) |

### The settings file
Put the settings in the file `data/mail.env` (one `NAME=value` per line, it is read when the app starts, it is NOT in git, never share it).
Real environment variables override it. The recipient is not in this file: it is the e-mail address in **Account**.

### Free options
- **Brevo** (recommended here): 300 e-mails a day, free. Register at brevo.com; Senders -> add your address and confirm it with the code; SMTP & API -> SMTP -> Generate a new SMTP key.
  `smtp-relay.brevo.com`, port 587, user = the Login shown there (`...@smtp-brevo.com`), password = the whole key, `MYNOTES_SMTP_FROM` = the verified sender address.
- **Gmail** (free): turn on 2-step verification in your Google account, then create an **app password** (Google Account -> Security -> App passwords).
  `smtp.gmail.com`, port 587, user = your Gmail address, password = the 16-letter app password. About 500 e-mails a day.
- Mailjet, SMTP2GO and others with a free plan work the same way.

At home:

    cd backend
    MYNOTES_SMTP_HOST=smtp.gmail.com MYNOTES_SMTP_USER=you@gmail.com MYNOTES_SMTP_PASSWORD='abcd efgh ijkl mnop' python app.py

The running app sends the due e-mails by itself every minute (one background thread). If sending fails (wrong password, no internet)
it waits 10 minutes and tries again; nothing is lost and no e-mail is sent twice.

### On the free host (alwaysdata)
The site sleeps when nobody uses it, so a background thread is not enough. Put the `MYNOTES_SMTP_*` variables in the site's environment and add a
**scheduled task** (Advanced -> Scheduled tasks), every 5 minutes:

    /home/ACCOUNT/mynotesplus/.venv/bin/python /home/ACCOUNT/mynotesplus/backend/manage_reminders.py send --hosted

(`--hosted` = the data folder `~/mynotesplus-data` of the hosting; `ACCOUNT` is your alwaysdata account). It sends what is due and ends.

## What is not built
Repeating appointments, several reminders for one appointment, e-mail to other people, push messages when the app is closed
(needs HTTPS and the app on the home screen: a possible next step), a calendar grid.

## Files
`appointment_repository.py` (table `appointments`, time zones, what is due), `appointments_api.py` (routes, checks), `mailer.py` (SMTP),
`reminder_worker.py` (the e-mail sender), `manage_reminders.py` (one round from a scheduled task), frontend `appointments.js`,
`appointmentsView.js`. Tests: `backend/tests/test_appointments.py` (fake mailer, no network).

## If the e-mail does not arrive
- Account -> **Send test** shows the reason. "refused the user name or password" = wrong login or key (Brevo: the login is `...@smtp-brevo.com`, the password is the whole SMTP key).
- Check the Spam folder. In Brevo (Transactional -> Logs) you can see if the mail was accepted and delivered. An unverified sender, or a `MYNOTES_SMTP_FROM` that is not the verified one, makes Brevo drop the mail.
- A failed send is not shown in the log. The app waits 10 minutes and tries again; the appointment is marked "sent" only when the mail server accepted the mail.
- `CERTIFICATE_VERIFY_FAILED` on a Mac with python.org Python: the package `certifi` (in `requirements.txt`) fixes it, the mailer uses it by itself.
- Gmail may close the connection right at the login (`Connection unexpectedly closed`) for a new account or from a company network. Use Brevo then.
- Appointments with a reminder are checked every minute, and only while the app is running. Changing the time or the reminder of an appointment sends its e-mail again.
