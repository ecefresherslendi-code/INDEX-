"""
excel.py
All Excel (.xlsx) read/write operations using openpyxl.
The students.xlsx file is created automatically if missing.
Data is appended only, never overwritten in bulk.
"""

import os
import threading
from datetime import datetime

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from config import Config

_lock = threading.RLock()

COLUMNS = [
    'Registration ID',
    'Roll Number',
    'Student Name',
    'Year',
    'Branch',
    'Email',
    'Verified',
    'Date',
    'Time',
]

HEADER_FILL = PatternFill(start_color='1F4E78', end_color='1F4E78', fill_type='solid')
HEADER_FONT = Font(color='FFFFFF', bold=True, size=11, name='Calibri')
THIN_BORDER = Border(
    left=Side(style='thin', color='B7C4CE'),
    right=Side(style='thin', color='B7C4CE'),
    top=Side(style='thin', color='B7C4CE'),
    bottom=Side(style='thin', color='B7C4CE'),
)


def init_excel():
    """Create students.xlsx with a styled header row if it doesn't already exist."""
    if os.path.exists(Config.EXCEL_FILE):
        return

    wb = Workbook()
    ws = wb.active
    ws.title = Config.SHEET_NAME

    for col_idx, col_name in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = THIN_BORDER

    widths = [16, 14, 26, 12, 10, 30, 10, 14, 12]
    for i, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = width

    ws.freeze_panes = 'A2'
    wb.save(Config.EXCEL_FILE)


def _load_workbook():
    init_excel()
    return load_workbook(Config.EXCEL_FILE)


def _style_row(ws, row_idx):
    for col_idx in range(1, len(COLUMNS) + 1):
        cell = ws.cell(row=row_idx, column=col_idx)
        cell.border = THIN_BORDER
        cell.alignment = Alignment(horizontal='center', vertical='center')


def get_all_students():
    """Return a list of dicts, one per student row."""
    with _lock:
        wb = _load_workbook()
        ws = wb[Config.SHEET_NAME]
        students = []
        for row in ws.iter_rows(min_row=2, values_only=True):
            if row[0] is None:
                continue
            student = dict(zip(COLUMNS, row))
            students.append(student)
        return students


def roll_number_exists(roll_number, exclude_reg_id=None):
    roll_number = str(roll_number).strip().lower()
    for s in get_all_students():
        if str(s['Roll Number']).strip().lower() == roll_number:
            if exclude_reg_id and s['Registration ID'] == exclude_reg_id:
                continue
            return True
    return False


def email_exists(email, exclude_reg_id=None):
    email = str(email).strip().lower()
    for s in get_all_students():
        if str(s['Email']).strip().lower() == email:
            if exclude_reg_id and s['Registration ID'] == exclude_reg_id:
                continue
            return True
    return False


def generate_registration_id():
    """Generate the next sequential registration ID, e.g. INT20260001."""
    students = get_all_students()
    prefix = f"{Config.REG_ID_PREFIX}{Config.REG_ID_YEAR}"
    max_seq = 0
    for s in students:
        reg_id = str(s.get('Registration ID', ''))
        if reg_id.startswith(prefix):
            try:
                seq = int(reg_id[len(prefix):])
                max_seq = max(max_seq, seq)
            except ValueError:
                continue
    next_seq = max_seq + 1
    return f"{prefix}{next_seq:04d}"


def append_student(data):
    """
    Append a new verified student row to the Excel file.
    data: dict with keys roll_number, name, year, branch, email
    Returns the created registration_id.
    """
    with _lock:
        wb = _load_workbook()
        ws = wb[Config.SHEET_NAME]

        # Duplicate check performed again inside the lock for safety
        for row in ws.iter_rows(min_row=2, values_only=True):
            if row[0] is None:
                continue
            if str(row[1]).strip().lower() == str(data['roll_number']).strip().lower():
                raise ValueError('Duplicate roll number')
            if str(row[5]).strip().lower() == str(data['email']).strip().lower():
                raise ValueError('Duplicate email')

        reg_id = generate_registration_id()
        now = datetime.now()
        new_row = [
            reg_id,
            data['roll_number'],
            data['name'],
            data['year'],
            data['branch'],
            data['email'],
            'Yes',
            now.strftime('%d-%m-%Y'),
            now.strftime('%H:%M:%S'),
        ]
        ws.append(new_row)
        _style_row(ws, ws.max_row)
        wb.save(Config.EXCEL_FILE)
        return reg_id


def get_student(reg_id):
    for s in get_all_students():
        if s['Registration ID'] == reg_id:
            return s
    return None


def update_student(reg_id, data):
    """Update Name / Year / Branch / Email for an existing registration."""
    with _lock:
        wb = _load_workbook()
        ws = wb[Config.SHEET_NAME]
        updated = False
        for row in ws.iter_rows(min_row=2):
            if row[0].value == reg_id:
                row[2].value = data.get('name', row[2].value)
                row[3].value = data.get('year', row[3].value)
                row[4].value = data.get('branch', row[4].value)
                row[5].value = data.get('email', row[5].value)
                updated = True
                break
        if updated:
            wb.save(Config.EXCEL_FILE)
        return updated


def delete_student(reg_id):
    with _lock:
        wb = _load_workbook()
        ws = wb[Config.SHEET_NAME]
        row_to_delete = None
        for row in ws.iter_rows(min_row=2):
            if row[0].value == reg_id:
                row_to_delete = row[0].row
                break
        if row_to_delete:
            ws.delete_rows(row_to_delete)
            wb.save(Config.EXCEL_FILE)
            return True
        return False


def get_stats():
    students = get_all_students()
    today = datetime.now().strftime('%d-%m-%Y')

    total = len(students)
    today_count = sum(1 for s in students if s['Date'] == today)
    verified_count = sum(1 for s in students if s['Verified'] == 'Yes')
    branches = {}
    years = {}
    for s in students:
        branches[s['Branch']] = branches.get(s['Branch'], 0) + 1
        years[s['Year']] = years.get(s['Year'], 0) + 1

    return {
        'total': total,
        'today': today_count,
        'verified': verified_count,
        'branch_count': len(branches),
        'branches': branches,
        'years': years,
    }
