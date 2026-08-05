# Internship E-Mail Collection Portal

A production-ready Flask web app for collecting and verifying students'
internship-notification emails. Students register with their roll number,
name, year and branch, verify their Gmail address with a one-time password
(OTP), and their details are appended to an Excel workbook (`students.xlsx`).
An admin dashboard provides search, filters, sorting, charts, editing,
deleting and Excel export — no database required.

---

## 1. Features

- Glassmorphism registration form with live client + server-side validation
- Gmail OTP verification (6-digit code, 5-minute expiry, 5 max attempts,
  60-second resend cooldown)
- Duplicate roll-number / email protection
- Auto-generated sequential Registration IDs (`INT20260001`, `INT20260002`, ...)
- Excel storage via `openpyxl` — file is created automatically, styled, and
  only ever appended to (never bulk-overwritten)
- Success / receipt page with download & print
- Secure hashed-password admin login (`/admin`), session-based auth
- Admin dashboard: stat cards, bar/pie charts (Chart.js), searchable +
  sortable + paginated table, edit/delete, Excel export
- CSRF protection (Flask-WTF), dark/light mode toggle, toast notifications,
  loading spinner, AOS scroll animations, responsive mobile layout

---

## 2. Project Structure

```
InternshipPortal/
├── app.py                  # Main Flask application (routes)
├── config.py                # Configuration loaded from .env
├── mail.py                  # OTP generation + Gmail SMTP sending
├── excel.py                  # All openpyxl read/write operations
├── requirements.txt
├── .env.example              # Copy to .env and fill in your values
├── students.xlsx             # Auto-created on first run
├── templates/
│   ├── base.html
│   ├── index.html            # Registration form + OTP UI
│   ├── success.html          # Confirmation / receipt page
│   ├── admin_login.html
│   ├── admin_dashboard.html
│   ├── edit_student.html
│   └── 404.html
└── static/
    ├── css/style.css
    ├── js/script.js          # Registration form + OTP logic
    ├── js/dashboard.js       # Admin dashboard table logic
    ├── images/favicon.svg
    └── uploads/               # Reserved for future file uploads
```

---

## 3. Installation

### 3.1 Prerequisites
- Python 3.9+
- A Gmail account with 2-Step Verification enabled (for the App Password)

### 3.2 Clone / open the project in VS Code

```bash
cd InternshipPortal
```

### 3.3 Create and activate a virtual environment

**Windows (PowerShell):**
```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3.4 Install dependencies

```bash
pip install -r requirements.txt
```

### 3.5 Configure environment variables

Copy the example file and edit it:

```bash
cp .env.example .env      # Windows: copy .env.example .env
```

Open `.env` and set:

```
SECRET_KEY=<a long random string>
EMAIL_ADDRESS=your-college-cell@gmail.com
EMAIL_PASSWORD=<16-character Gmail App Password>
ADMIN_USERNAME=admin
ADMIN_PASSWORD=<choose a strong password>
```

Generate a secure `SECRET_KEY`:
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

### 3.6 Run the app

```bash
python app.py
```

Visit **http://127.0.0.1:5000** for the registration form and
**http://127.0.0.1:5000/admin** for the admin dashboard.

---

## 4. Creating a Gmail App Password

Gmail blocks plain-password SMTP logins for third-party apps, so you need an
**App Password**:

1. Go to your [Google Account](https://myaccount.google.com/security).
2. Enable **2-Step Verification** if it isn't already on.
3. Go to **Security → 2-Step Verification → App passwords**.
4. Choose app "Mail" and device "Other", name it e.g. *Internship Portal*.
5. Google generates a 16-character password (e.g. `abcd efgh ijkl mnop`).
6. Copy it (remove spaces) into `EMAIL_PASSWORD` in your `.env` file.
7. `EMAIL_ADDRESS` should be the full Gmail address that owns that App Password.

> If SMTP login fails, double-check that you used the **App Password**, not
> your normal Gmail password, and that 2-Step Verification is enabled.

---

## 5. Admin Access

- URL: `/admin`
- Default username: `admin` (from `ADMIN_USERNAME` in `.env`)
- Default password: whatever you set as `ADMIN_PASSWORD` in `.env`
  (e.g. `Admin@123` — **change this before deploying**)
- The password is never stored in plaintext: `config.py` hashes it with
  Werkzeug's `generate_password_hash` at startup. For stricter production
  setups, pre-compute a hash and set `ADMIN_PASSWORD_HASH` in `.env` instead
  of `ADMIN_PASSWORD`:
  ```bash
  python -c "from werkzeug.security import generate_password_hash as g; print(g('YourStrongPassword'))"
  ```

---

## 6. How Data Is Stored

- `students.xlsx` is created automatically on first run with a styled
  header row (columns: Registration ID, Roll Number, Student Name, Year,
  Branch, Email, Verified, Date, Time).
- New registrations are **appended** — the file is never overwritten in bulk.
- A file lock (`threading.Lock`) protects concurrent writes.
- Admins can edit or delete individual rows from the dashboard, or download
  the full workbook via **Export Excel**.

---

## 7. Deployment Notes

This app is ready for small-scale deployment (departmental server, campus
intranet, or a single-dyno cloud host):

- Set `debug=False` in `app.py` (`app.run(debug=False, ...)`) for production.
- Serve behind a production WSGI server, e.g.:
  ```bash
  pip install gunicorn
  gunicorn -w 2 -b 0.0.0.0:8000 app:app
  ```
- Put a reverse proxy (Nginx) in front for HTTPS termination.
- Keep `.env` out of version control (`.gitignore` it) and rotate
  `SECRET_KEY` / Gmail App Password if ever exposed.
- Because storage is a single Excel file, this design suits small-to-medium
  registration drives (hundreds–low thousands of rows). For heavier
  concurrent load, migrate `excel.py`'s functions to a real database.

---

## 8. Troubleshooting

| Problem | Likely Cause / Fix |
|---|---|
| `SMTP authentication failed` | You used your normal Gmail password instead of an App Password, or 2-Step Verification isn't enabled. |
| OTP email never arrives | Check spam folder; verify `EMAIL_ADDRESS`/`EMAIL_PASSWORD` in `.env`; confirm outbound port 587 isn't blocked by your network/firewall. |
| "Email credentials are not configured on the server" | `.env` is missing or `EMAIL_ADDRESS`/`EMAIL_PASSWORD` are blank. |
| `students.xlsx` locked / permission error | Close the file if it's open in Excel while the app is running. |
| CSRF token errors on submit | Make sure cookies are enabled in the browser and you didn't leave the tab open across a server restart (session expired). |
| Admin login fails with correct password | Confirm `ADMIN_USERNAME`/`ADMIN_PASSWORD` in `.env` match what you're typing, and restart the app after changing `.env`. |
| Port 5000 already in use | Change the port in `app.py`'s `app.run(..., port=5000)` or stop the other process using it. |

---

## 9. Screenshots

_Add screenshots of the registration page, OTP flow, success page, and admin
dashboard here after your first run, e.g.:_

```
docs/screenshots/registration.png
docs/screenshots/otp-verification.png
docs/screenshots/success.png
docs/screenshots/admin-dashboard.png
```

---

## 10. Tech Stack

**Frontend:** HTML5, CSS3, Bootstrap 5, vanilla JavaScript, Bootstrap Icons,
Font Awesome, Google Fonts (Poppins/Inter), AOS scroll animations, Chart.js

**Backend:** Python, Flask, Flask-WTF (CSRF), Werkzeug (password hashing),
openpyxl (Excel), email-validator, python-dotenv, smtplib (Gmail SMTP)

---

Developed for Internship Registration Portal — Training & Placement Cell.
