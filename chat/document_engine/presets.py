"""
Centralized Military Formations, Dropdown Presets, and Weekly Report Period Helpers.
Single source of truth shared by Django views, Document Studio UI, Settings modal,
and DOCX/PDF builders.
"""

import re
from datetime import datetime, timedelta


LETTERHEAD_PRESETS = {
    'hq_cme': {
        'label': 'HQ CME Dapodi (Command Standard)',
        'org': 'COLLEGE OF MILITARY ENGINEERING',
        'sub': 'Dapodi, Pune - 411031 | Corps of Engineers',
        'dept': 'Combat Engineering Wing',
        'unit_code': 'HQ CME',
        'tele': '020-27146000/2204',
        'keywords': ['hq cme', 'headquarters cme', 'headquarters'],
    },
    'fce': {
        'label': 'Faculty of Combat Engineering (FCE)',
        'org': 'FACULTY OF COMBAT ENGINEERING',
        'sub': 'College of Military Engineering, Dapodi, Pune – 411031',
        'dept': 'Faculty of Combat Engineering',
        'unit_code': 'FCE',
        'tele': '020-27146000/2204',
        'keywords': ['combat engineering', 'fce'],
    },
    'feme': {
        'label': 'Faculty of Elec & Mech Engineering (FEME)',
        'org': 'FACULTY OF ELEC & MECH ENGINEERING',
        'sub': 'College of Military Engineering, Dapodi, Pune – 411031',
        'dept': 'Faculty of Electrical & Mechanical Engineering',
        'unit_code': 'FE&M',
        'tele': '020-27146000/2204',
        'keywords': ['elec & mech', 'feme', 'electrical and mechanical'],
    },
    'feme_scri': {
        'label': 'Fac of Elect & Mech Engg (SCRI)',
        'org': 'FAC OF ELECT & MECH ENGG (SCRI)',
        'sub': 'College of Military Engineering, Dapodi, Pune – 411031',
        'dept': 'SCRI, Faculty of Electrical & Mechanical Engineering',
        'unit_code': 'SCRI',
        'tele': '7532',
        'keywords': ['scri', 'elect & mech engg (scri)', 'fac of elect'],
    },
    'ctw': {
        'label': 'Cadets Training Wing (CTW)',
        'org': 'CADETS TRAINING WING',
        'sub': 'College of Military Engineering, Dapodi, Pune – 411031',
        'dept': 'Cadets Training Wing',
        'unit_code': 'CTW',
        'tele': '020-27146000/2204',
        'keywords': ['cadets training wing', 'ctw'],
    },
    'cme_it': {
        'label': 'Faculty of Information Technology (CME-IT)',
        'org': 'FACULTY OF INFORMATION TECHNOLOGY',
        'sub': 'College of Military Engineering, Dapodi, Pune – 411031',
        'dept': 'Faculty of Information Technology',
        'unit_code': 'CME-IT',
        'tele': '020-27146000/2204',
        'keywords': ['information technology', 'cme-it', 'it wing'],
    },
}

UNIT_CODE_PRESETS = [
    'SCRI',
    'FE&M',
    'FCE',
    'CTW',
    'CME-IT',
    'HQ CME',
]

WEEKLY_ADDRESSEE_PRESETS = [
    'HQ FE&M',
    'HQ CME',
    'Cdr, F E&M',
    'The Commandant, CME',
    'HQ ARTRAC',
]

TELE_PRESETS = [
    '7532',
    '020-27146000/2204',
    '020-27146000',
]

RANK_PRESETS = [
    'Lieutenant',
    'Captain',
    'Major',
    'Lt Colonel',
    'Lt Col',
    'Colonel',
    'Col',
    'Brigadier',
    'Major General',
    'Lt General',
    'General',
    'Scientist / Officer',
]

APPOINTMENT_PRESETS = [
    'OIC, SCRI',
    'HoD, SCRI',
    'Adjutant',
    'SO-1',
    'GSO-1 (Trg)',
    'Officer Commanding',
    'Directing Staff',
]

AUTHORITY_PRESETS = [
    'For Cdr',
    'For Offg Cdr',
    'for Commandant CME',
    'for Cdr F E&M',
]

DEPARTMENT_PRESETS = [
    'Combat Engineering Wing',
    'FAC OF ELECT & MECH ENGG (SCRI)',
    'Faculty of Combat Engineering',
    'Faculty of Electrical & Mechanical Engineering',
    'Cadets Training Wing',
    'Faculty of Information Technology',
    'Headquarters CME',
]

WEEKLY_CATEGORY_PRESETS = [
    'General Weekly Update (All Sections)',
    'IR&D Projects & Trials',
    'Visits & Industry Interactions',
    'Internships & Academic Courses',
    'VC, Seminars & Briefings',
    'Training & MES Works',
]

REPORTING_PERIOD_PRESETS = [
    'Current Week (Last 7 Days)',
    'Since Last Report',
    'Previous Week',
    'This Month to Date',
    'Custom Dates',
]

CLOSING_NOTE_PRESETS = [
    'For your info & necessary action pl.',
    'For your necessary action pl.',
    'For your info pl.',
    'Submitted for perusal and necessary action, please.',
    'None (Omit closing para)',
]

WEEKLY_SECTION_SNIPPETS = [
    {
        'id': 'visit',
        'label': '+ Add Visit / Delegation',
        'template': 'Vis. [Visitor Rank & Name / Firm] visited [Unit/Lab] on [Date] for [purpose/review].',
    },
    {
        'id': 'ird',
        'label': '+ Add IR&D Project Update',
        'template': 'IR&D Projects.\n[Project Name]. [Current milestone, trials, or case file status as on Date].',
    },
    {
        'id': 'trial',
        'label': '+ Add Field Trial / Demo',
        'template': 'Trials / Demo. [Preliminary/Acceptance trials of Equipment] conducted at [Location] on [Date] with reps of [Firm/Unit].',
    },
    {
        'id': 'vc',
        'label': '+ Add VC / Conference',
        'template': 'VC / Conference. VC chaired by [Authority] was held on [Date] regarding [agenda/deliverables].',
    },
    {
        'id': 'internship',
        'label': '+ Add Internship / Course',
        'template': 'Internship / Course. [Batch/Course details, selection status, or student briefing conducted on Date].',
    },
    {
        'id': 'procurement',
        'label': '+ Add Procurement / MES Work',
        'template': 'Procurement / Works. [Case file/GeM bid/work status submitted to Authority on Date].',
    },
]


def _parse_date_flexible(val):
    if not val:
        return None
    clean = re.sub(r'\s+', ' ', str(val).strip())
    for fmt in ('%d %b %Y', '%d %B %Y', '%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y', '%d %b %y', '%d %B %y'):
        try:
            return datetime.strptime(clean, fmt)
        except ValueError:
            continue
    return None


def compute_reporting_period_dates(period_name=None, ref_date=None, last_to_date=None):
    """Compute (from_date_str, to_date_str) in 'DD Mon YYYY' military format."""
    end_dt = _parse_date_flexible(ref_date) or datetime.now()
    name = (period_name or '').lower()
    if 'since last' in name:
        last_dt = _parse_date_flexible(last_to_date)
        start_dt = last_dt if last_dt and last_dt <= end_dt else (end_dt - timedelta(days=7))
    elif 'previous' in name:
        end_dt = end_dt - timedelta(days=7)
        start_dt = end_dt - timedelta(days=7)
    elif 'month' in name:
        start_dt = end_dt.replace(day=1)
    else:
        start_dt = end_dt - timedelta(days=7)
    return start_dt.strftime('%d %b %Y'), end_dt.strftime('%d %b %Y')


def format_weekly_period_range(from_date='', to_date='', fallback_date=''):
    """
    Format reporting window matching reference Weekly Updates:
    - Same year: '03 DEC TO 10 DEC 26'
    - Cross-year: '30 DEC 25 TO 04 JAN 26'
    """
    if not from_date or not to_date:
        calc_from, calc_to = compute_reporting_period_dates(ref_date=fallback_date)
        from_date = from_date or calc_from
        to_date = to_date or calc_to

    dt_from = _parse_date_flexible(from_date)
    dt_to = _parse_date_flexible(to_date)

    if dt_from and dt_to:
        to_part = dt_to.strftime('%d %b %y').upper()
        if dt_from.year == dt_to.year:
            from_part = dt_from.strftime('%d %b').upper()
        else:
            from_part = dt_from.strftime('%d %b %y').upper()
        return f"FROM {from_part} TO {to_part}"

    from_clean = str(from_date or '').strip().upper()
    to_clean = str(to_date or '').strip().upper()
    if from_clean and to_clean:
        return f"FROM {from_clean} TO {to_clean}"
    if to_clean:
        return f"AS ON {to_clean}"
    return datetime.now().strftime('AS ON %d %b %y').upper()


def resolve_unit_code(fields):
    """Derive concise unit/cell label (e.g., SCRI, FCE, HQ CME) from fields."""
    fields = fields or {}
    explicit = str(fields.get('unit_code') or '').strip()
    if explicit:
        return explicit.upper()
    preset_key = str(fields.get('letterhead_preset') or '').strip()
    if preset_key in LETTERHEAD_PRESETS:
        return LETTERHEAD_PRESETS[preset_key]['unit_code']
    dept = str(fields.get('from_department') or '').strip()
    m = re.search(r'\(([A-Za-z0-9&-]{2,12})\)', dept)
    if m:
        return m.group(1).upper()
    if 'scri' in dept.lower():
        return 'SCRI'
    return 'SCRI'


def build_weekly_heading(fields):
    """Build centered uppercase heading: 'WEEKLY UPDATE SCRI: FROM 03 DEC TO 10 DEC 26'."""
    fields = fields or {}
    custom_subj = str(fields.get('subject') or '').strip()
    if custom_subj and custom_subj.lower() not in ('official matter', 'weekly report', 'weekly update'):
        return custom_subj.upper()
    unit = resolve_unit_code(fields)
    period = format_weekly_period_range(
        fields.get('from_date', ''),
        fields.get('to_date', ''),
        fallback_date=fields.get('date', ''),
    )
    return f"WEEKLY UPDATE {unit}: {period}"


def get_client_presets():
    """Return JSON-serializable presets dict for templates and JS."""
    letterheads = {
        key: {
            'label': val['label'],
            'org': val['org'],
            'sub': val['sub'],
            'dept': val['dept'],
            'unit_code': val['unit_code'],
            'tele': val['tele'],
        }
        for key, val in LETTERHEAD_PRESETS.items()
    }
    return {
        'letterheads': letterheads,
        'unit_codes': UNIT_CODE_PRESETS,
        'weekly_addressees': WEEKLY_ADDRESSEE_PRESETS,
        'teles': TELE_PRESETS,
        'ranks': RANK_PRESETS,
        'appointments': APPOINTMENT_PRESETS,
        'authorities': AUTHORITY_PRESETS,
        'departments': DEPARTMENT_PRESETS,
        'weekly_categories': WEEKLY_CATEGORY_PRESETS,
        'reporting_periods': REPORTING_PERIOD_PRESETS,
        'closing_notes': CLOSING_NOTE_PRESETS,
        'weekly_snippets': WEEKLY_SECTION_SNIPPETS,
    }
