"""
app.py
Internship E-Mail Collection Portal - Main Flask Application.

Run with:  python app.py
"""

import io
import re
import time
from datetime import datetime
from functools import wraps

from flask import (
    Flask, render_template, request, redirect, url_for,
    session, jsonify, flash, send_file, abort
)
from flask_wtf import CSRFProtect
from werkzeug.security import check_password_hash
from email_validator import validate_email, EmailNotValidError

from config import Config
import excel
import mail

app = Flask(__name__)
app.config.from_object(Config)
csrf = CSRFProtect(app)

NAME_RE = re.compile(r'^[A-Za-z ]+$')
ROLL_RE = re.compile(r'^[A-Za-z0-9\-\/]+$')

excel.init_excel()


# =====================================================================
# Helpers
# =====================================================================

def admin_required(view_func):
    @wraps(view_func)
    def wrapper(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return redirect(url_for('admin_login'))
        return view_func(*args, **kwargs)
    return wrapper


def validate_registration_fields(form):
    """Server-side validation. Returns (errors_dict, cleaned_data)."""
    errors = {}
    roll_number = (form.get('roll_number') or '').strip()
    name = (form.get('name') or '').strip()
    year = (form.get('year') or '').strip()
    branch = (form.get('branch') or '').strip()
    email = (form.get('email') or '').strip().lower()

    if not roll_number:
        errors['roll_number'] = 'Roll number is required.'
    elif not ROLL_RE.match(roll_number):
        errors['roll_number'] = 'Roll number contains invalid characters.'
    elif excel.roll_number_exists(roll_number):
        errors['roll_number'] = 'This roll number is already registered.'

    if not name:
        errors['name'] = 'Name is required.'
    elif len(name) < 3:
        errors['name'] = 'Name must be at least 3 characters.'
    elif not NAME_RE.match(name):
        errors['name'] = 'Name can only contain alphabets and spaces.'

    if year not in Config.YEARS:
        errors['year'] = 'Please select a valid year.'

    if branch not in Config.BRANCHES:
        errors['branch'] = 'Please select a valid branch.'

    if not email:
        errors['email'] = 'Email is required.'
    else:
        try:
            valid = validate_email(email, check_deliverability=False)
            email = valid.normalized
            if not email.endswith('@gmail.com'):
                errors['email'] = 'Please use a valid Gmail address.'
            elif excel.email_exists(email):
                errors['email'] = 'This email is already registered.'
        except EmailNotValidError:
            errors['email'] = 'Please enter a valid email address.'

    cleaned = {
        'roll_number': roll_number,
        'name': name,
        'year': year,
        'branch': branch,
        'email': email,
    }
    return errors, cleaned


# =====================================================================
# Public routes
# =====================================================================

@app.route('/')
def index():
    return render_template('index.html', years=Config.YEARS, branches=Config.BRANCHES)


@app.route('/send-otp', methods=['POST'])
def send_otp():
    data = request.get_json(silent=True) or request.form
    errors, cleaned = validate_registration_fields(data)

    if errors:
        return jsonify({'success': False, 'errors': errors}), 400

    # Server-side resend cooldown
    last_sent = session.get('otp_last_sent_at')
    if last_sent and (time.time() - last_sent) < Config.OTP_RESEND_SECONDS:
        remaining = int(Config.OTP_RESEND_SECONDS - (time.time() - last_sent))
        return jsonify({
            'success': False,
            'errors': {'email': f'Please wait {remaining}s before requesting another OTP.'}
        }), 429

    otp = mail.generate_otp()
    sent, err = mail.send_otp_email(cleaned['email'], otp, cleaned['name'])

    if not sent:
        return jsonify({'success': False, 'errors': {'email': err}}), 500

    session['otp'] = otp
    session['otp_email'] = cleaned['email']
    session['otp_created_at'] = time.time()
    session['otp_last_sent_at'] = time.time()
    session['otp_attempts'] = 0
    session['otp_verified'] = False
    session['pending_form'] = cleaned

    return jsonify({
        'success': True,
        'message': f"OTP sent to {cleaned['email']}",
        'resend_after': Config.OTP_RESEND_SECONDS,
    })


@app.route('/verify-otp', methods=['POST'])
def verify_otp():
    data = request.get_json(silent=True) or request.form
    entered_otp = (data.get('otp') or '').strip()

    stored_otp = session.get('otp')
    created_at = session.get('otp_created_at')

    if not stored_otp or not created_at:
        return jsonify({'success': False, 'message': 'No OTP request found. Please request a new OTP.'}), 400

    if time.time() - created_at > Config.OTP_EXPIRY_SECONDS:
        session.pop('otp', None)
        return jsonify({'success': False, 'message': 'OTP has expired. Please request a new OTP.'}), 400

    attempts = session.get('otp_attempts', 0)
    if attempts >= Config.OTP_MAX_ATTEMPTS:
        session.pop('otp', None)
        return jsonify({'success': False, 'message': 'Maximum attempts exceeded. Please request a new OTP.'}), 400

    if entered_otp != stored_otp:
        session['otp_attempts'] = attempts + 1
        remaining = Config.OTP_MAX_ATTEMPTS - session['otp_attempts']
        return jsonify({
            'success': False,
            'message': f'Invalid OTP. {remaining} attempt(s) remaining.'
        }), 400

    session['otp_verified'] = True
    return jsonify({'success': True, 'message': 'Email Verified'})


@app.route('/submit', methods=['POST'])
def submit():
    if not session.get('otp_verified'):
        flash('Please verify your email with OTP before submitting.', 'danger')
        return redirect(url_for('index'))

    errors, cleaned = validate_registration_fields(request.form)

    pending = session.get('pending_form', {})
    if cleaned['email'] != pending.get('email') or cleaned['roll_number'] != pending.get('roll_number'):
        flash('Form data does not match the verified details. Please verify OTP again.', 'danger')
        return redirect(url_for('index'))

    if errors:
        for msg in errors.values():
            flash(msg, 'danger')
        return redirect(url_for('index'))

    try:
        reg_id = excel.append_student(cleaned)
    except ValueError as exc:
        flash(str(exc), 'danger')
        return redirect(url_for('index'))

    # Clear OTP / pending session data
    for key in ('otp', 'otp_email', 'otp_created_at', 'otp_attempts',
                'otp_verified', 'pending_form', 'otp_last_sent_at'):
        session.pop(key, None)

    return redirect(url_for('success', reg_id=reg_id))


@app.route('/success/<reg_id>')
def success(reg_id):
    student = excel.get_student(reg_id)
    if not student:
        abort(404)
    return render_template('success.html', student=student)


# =====================================================================
# Admin routes
# =====================================================================

@app.route('/admin', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if username == Config.ADMIN_USERNAME and check_password_hash(Config.ADMIN_PASSWORD_HASH, password):
            session['admin_logged_in'] = True
            session.permanent = True
            return redirect(url_for('admin_dashboard'))

        flash('Invalid username or password.', 'danger')
        return redirect(url_for('admin_login'))

    if session.get('admin_logged_in'):
        return redirect(url_for('admin_dashboard'))

    return render_template('admin_login.html')


@app.route('/admin/logout')
@admin_required
def admin_logout():
    session.pop('admin_logged_in', None)
    flash('You have been logged out.', 'info')
    return redirect(url_for('admin_login'))


@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    students = excel.get_all_students()
    stats = excel.get_stats()
    return render_template(
        'admin_dashboard.html',
        students=students,
        stats=stats,
        years=Config.YEARS,
        branches=Config.BRANCHES,
    )


@app.route('/admin/edit/<reg_id>', methods=['GET', 'POST'])
@admin_required
def edit_student(reg_id):
    student = excel.get_student(reg_id)
    if not student:
        abort(404)

    if request.method == 'POST':
        name = (request.form.get('name') or '').strip()
        year = (request.form.get('year') or '').strip()
        branch = (request.form.get('branch') or '').strip()
        email = (request.form.get('email') or '').strip().lower()

        errors = []
        if not name or len(name) < 3 or not NAME_RE.match(name):
            errors.append('Please enter a valid name (letters only, min 3 characters).')
        if year not in Config.YEARS:
            errors.append('Please select a valid year.')
        if branch not in Config.BRANCHES:
            errors.append('Please select a valid branch.')
        try:
            valid = validate_email(email, check_deliverability=False)
            email = valid.normalized
        except EmailNotValidError:
            errors.append('Please enter a valid email address.')

        if not errors and excel.email_exists(email, exclude_reg_id=reg_id):
            errors.append('This email is already used by another student.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('edit_student.html', student=student, years=Config.YEARS, branches=Config.BRANCHES)

        excel.update_student(reg_id, {'name': name, 'year': year, 'branch': branch, 'email': email})
        flash('Student record updated successfully.', 'success')
        return redirect(url_for('admin_dashboard'))

    return render_template('edit_student.html', student=student, years=Config.YEARS, branches=Config.BRANCHES)


@app.route('/admin/delete/<reg_id>', methods=['POST'])
@admin_required
def delete_student(reg_id):
    deleted = excel.delete_student(reg_id)
    if deleted:
        flash('Student record deleted.', 'success')
    else:
        flash('Student record not found.', 'danger')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/export')
@admin_required
def export_excel():
    excel.init_excel()
    return send_file(
        Config.EXCEL_FILE,
        as_attachment=True,
        download_name=f"students_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )


@app.route('/admin/api/students')
@admin_required
def api_students():
    """JSON endpoint used for live search/filter on the dashboard."""
    return jsonify(excel.get_all_students())


# =====================================================================
# Error handlers
# =====================================================================

@app.errorhandler(404)
def not_found(e):
    return render_template('404.html'), 404


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
