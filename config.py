"""
config.py
Central configuration for the Internship E-Mail Collection Portal.
All secrets are loaded from environment variables via python-dotenv.
"""

import os
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class Config:
    # ---------------------------------------------------------------
    # Flask core
    # ---------------------------------------------------------------
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-key-please-change-in-env-file')
    WTF_CSRF_ENABLED = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = 1800  # 30 minutes

    # ---------------------------------------------------------------
    # Mail / SMTP (Gmail)
    # ---------------------------------------------------------------
    EMAIL_ADDRESS = os.environ.get('EMAIL_ADDRESS', '')
    EMAIL_PASSWORD = os.environ.get('EMAIL_PASSWORD', '')
    SMTP_SERVER = os.environ.get('SMTP_SERVER', 'smtp.gmail.com')
    SMTP_PORT = int(os.environ.get('SMTP_PORT', 587))
    MAIL_FROM_NAME = os.environ.get('MAIL_FROM_NAME', 'Training & Placement Cell')

    # ---------------------------------------------------------------
    # Admin credentials
    # ---------------------------------------------------------------
    ADMIN_USERNAME = os.environ.get('ADMIN_USERNAME', 'admin')
    # If ADMIN_PASSWORD_HASH is not supplied in .env, fall back to a hash of
    # ADMIN_PASSWORD (plaintext, only for first-run convenience) or 'admin123'.
    _env_hash = os.environ.get('ADMIN_PASSWORD_HASH', '').strip()
    if _env_hash:
        ADMIN_PASSWORD_HASH = _env_hash
    else:
        ADMIN_PASSWORD_HASH = generate_password_hash(
            os.environ.get('ADMIN_PASSWORD', 'admin123')
        )

    # ---------------------------------------------------------------
    # Excel storage
    # ---------------------------------------------------------------
    EXCEL_FILE = os.path.join(BASE_DIR, 'students.xlsx')
    SHEET_NAME = 'Students'

    # ---------------------------------------------------------------
    # OTP settings
    # ---------------------------------------------------------------
    OTP_EXPIRY_SECONDS = 300      # 5 minutes
    OTP_MAX_ATTEMPTS = 5
    OTP_RESEND_SECONDS = 60

    # ---------------------------------------------------------------
    # Dropdown options
    # ---------------------------------------------------------------
    YEARS = ['1st Year', '2nd Year', '3rd Year', '4th Year']
    BRANCHES = ['ECE', 'EEE', 'CSE', 'CSM', 'CSIT', 'AIML', 'AI&DS', 'MECH', 'CIVIL']

    # ---------------------------------------------------------------
    # Registration ID
    # ---------------------------------------------------------------
    REG_ID_PREFIX = 'INT'
    REG_ID_YEAR = os.environ.get('REG_ID_YEAR', '2026')
