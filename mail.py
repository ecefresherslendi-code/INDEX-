"""
mail.py
OTP generation and email sending via Gmail SMTP (smtplib).
"""

import random
import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from config import Config


def generate_otp():
    """Generate a random 6-digit OTP as a zero-padded string."""
    return f"{random.randint(0, 999999):06d}"


def _build_message(to_email, otp, name):
    subject = 'Internship Registration OTP'

    text_body = f"""Hello {name or 'Student'},

Your OTP for Internship Registration is

{otp}

This OTP is valid for five minutes.
Do not share it with anyone.

Regards
Training & Placement Cell
"""

    html_body = f"""
    <div style="font-family: 'Segoe UI', Arial, sans-serif; max-width: 480px; margin: auto;
                border: 1px solid #e2e8f0; border-radius: 12px; overflow: hidden;">
        <div style="background: linear-gradient(135deg,#4f46e5,#7c3aed); padding: 24px; text-align:center;">
            <h2 style="color:#ffffff; margin:0;">Internship Registration OTP</h2>
        </div>
        <div style="padding: 28px; background:#ffffff;">
            <p style="font-size:15px; color:#333;">Hello <b>{name or 'Student'}</b>,</p>
            <p style="font-size:15px; color:#333;">Your OTP for Internship Registration is</p>
            <div style="text-align:center; margin: 20px 0;">
                <span style="display:inline-block; font-size:32px; letter-spacing:8px;
                             font-weight:700; color:#4f46e5; background:#eef2ff;
                             padding:12px 20px; border-radius:8px;">{otp}</span>
            </div>
            <p style="font-size:14px; color:#555;">This OTP is valid for <b>five minutes</b>.<br>
            Do not share it with anyone.</p>
            <hr style="border:none; border-top:1px solid #eee; margin:20px 0;">
            <p style="font-size:13px; color:#888;">Regards,<br>Training &amp; Placement Cell</p>
        </div>
    </div>
    """

    msg = MIMEMultipart('alternative')
    msg['Subject'] = subject
    msg['From'] = f"{Config.MAIL_FROM_NAME} <{Config.EMAIL_ADDRESS}>"
    msg['To'] = to_email
    msg.attach(MIMEText(text_body, 'plain'))
    msg.attach(MIMEText(html_body, 'html'))
    return msg


def send_otp_email(to_email, otp, name=''):
    """
    Send the OTP email using Gmail SMTP over TLS.
    Returns (success: bool, error_message: str or None)
    """
    if not Config.EMAIL_ADDRESS or not Config.EMAIL_PASSWORD:
        return False, 'Email credentials are not configured on the server (.env).'

    msg = _build_message(to_email, otp, name)

    try:
        context = ssl.create_default_context()
        with smtplib.SMTP(Config.SMTP_SERVER, Config.SMTP_PORT, timeout=15) as server:
            server.ehlo()
            server.starttls(context=context)
            server.ehlo()
            server.login(Config.EMAIL_ADDRESS, Config.EMAIL_PASSWORD)
            server.sendmail(Config.EMAIL_ADDRESS, to_email, msg.as_string())
        return True, None
    except smtplib.SMTPAuthenticationError:
        return False, 'SMTP authentication failed. Check EMAIL_ADDRESS/EMAIL_PASSWORD (use a Gmail App Password).'
    except Exception as exc:  # pragma: no cover
        return False, f'Failed to send email: {exc}'
