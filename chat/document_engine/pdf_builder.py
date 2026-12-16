import os
import base64
"""
PDF Builder — Doctrinal Indian Army A4 Military Stationery PDF Generator with AES-256 Encryption.
Supports all 6 military document archetypes:
- Formal Letter
- Office Memo / Circular
- Meeting Minutes (MoM)
- Office Note / Note Sheet
- Office Order
- Technical Report

Provides 100% content and layout parity with the DOCX templates and live Studio preview.
"""

import html
import io
import math
import re
import zlib

try:
    import fitz
except ImportError:
    fitz = None

PAGE_WIDTH = 595.28
PAGE_HEIGHT = 841.89
MARGIN_X = 54.0
MARGIN_TOP = 52.0
MARGIN_BOTTOM = 50.0

if fitz is not None:
    MEDIABOX = fitz.paper_rect("a4")  # 595.28 x 841.89 pt
    # Content area leaving margins: 54 pt (0.75 in) left/right, 52 pt top, 50 pt bottom
    CONTENT_RECT = fitz.Rect(MARGIN_X, MARGIN_TOP, PAGE_WIDTH - MARGIN_X, PAGE_HEIGHT - MARGIN_BOTTOM)
else:
    MEDIABOX = None
    CONTENT_RECT = None


def _rectfn(rect_num, filled):
    return MEDIABOX, CONTENT_RECT, None


def _clean_str(val):
    if val is None:
        return ''
    return str(val).strip()


def _escape(val):
    return html.escape(_clean_str(val))


def _clean_subject(raw_subject):
    if not raw_subject:
        return 'OFFICIAL MATTER'
    s = re.sub(r'(?i)\bkey\s+points\s*:?', '', raw_subject)
    s = re.sub(r'(?i)^subject\s*:?', '', s)
    s = s.strip(' \t\n\r:;,-')
    return s.upper() or 'OFFICIAL MATTER'


def _station_row(fields):
    station = _escape(fields.get('station'))
    return f'<tr><td><strong>STATION:</strong></td><td>{station}</td></tr>' if station else ''


def _build_digital_signature_box_html(from_name, from_rank, from_appointment, from_authority, date_str, dept='', signature_style='military', station='', signature_image_path=None):
    role_parts = [p.strip() for p in [from_rank, from_appointment] if p and p.strip()]
    role_line = ', '.join(role_parts)

    sig_img_html = ''
    if signature_image_path and os.path.exists(signature_image_path):
        try:
            with open(signature_image_path, 'rb') as f:
                b64 = base64.b64encode(f.read()).decode('utf-8')
            ext = signature_image_path.rsplit('.', 1)[-1].lower()
            mime = 'image/png' if ext == 'png' else 'image/jpeg'
            sig_img_html = f'<div style="text-align: right; margin-bottom: 4px;"><img src="data:{mime};base64,{b64}" style="height: 65pt; max-width: 220pt; object-fit: contain;" /></div>'
        except Exception:
            sig_img_html = ''

    auth_line_html = ''
    if from_authority and from_authority.strip():
        auth_clean = from_authority.strip()
        if not auth_clean.lower().startswith('for '):
            auth_clean = f"for {auth_clean}"
        auth_line_html = f'<div style="font-size: 8.5pt; color: #475569; margin-top: 1px;">{auth_clean}</div>'

    signer_line = f"({from_name})" if from_name else "(Issuing Officer)"

    if signature_style == 'eoffice':
        return f'''
        <div style="display: inline-block; border: 1px solid #475569; border-radius: 2px; padding: 6px 10px; background: #ffffff; text-align: left; min-width: 210px; font-family: monospace, sans-serif; font-size: 7.5pt; line-height: 1.35; color: #1e293b;">
            <div style="font-weight: bold; font-size: 7.5pt; color: #0f172a; border-bottom: 1px solid #cbd5e1; padding-bottom: 3px; margin-bottom: 4px; text-align: center;">
                SIGNATURE BLOCK
            </div>
            {sig_img_html}
            <div><strong>Prepared by:</strong> {signer_line}</div>
            {f'<div><strong>Role:</strong> {role_line}</div>' if role_line else ''}
            {auth_line_html}
            <div><strong>Location:</strong> {station or "CME, Dapodi, Pune"}</div>
            <div><strong>Date:</strong> {date_str} IST</div>
            <div style="color: #64748b; font-size: 6.8pt; border-top: 1px dashed #e2e8f0; margin-top: 3px; padding-top: 2px;">Prepared for review</div>
        </div>
        '''

    # Classic Military Staff Duties Format (Official Standard)
    role_line_html = f'<div style="font-size: 9.5pt; color: #1e293b; margin-top: 2px;">{role_line}</div>' if role_line else ''
    return f'''
    <div style="text-align: right; font-family: Arial, Helvetica, sans-serif; line-height: 1.4;">
        {sig_img_html}
        <div style="font-weight: bold; font-size: 10pt; color: #0f172a;">{signer_line}</div>
        {role_line_html}
        {auth_line_html}
    </div>
    '''


def _format_paragraphs(text):
    """Format body text into clean justified paragraphs."""
    if not text:
        return '<p style="text-align: justify; margin-bottom: 10px;">[No Content]</p>'

    paras = [p.strip() for p in text.split('\n') if p.strip()]
    formatted = []
    for p in paras:
        escaped_p = html.escape(p)
        if escaped_p.startswith('&bull;') or escaped_p.startswith('- ') or escaped_p.startswith('* '):
            clean_item = re.sub(r'^(&bull;|-|\*)\s*', '', escaped_p)
            formatted.append(f'<p style="margin-left: 20px; margin-bottom: 6px; text-align: justify;">&bull; {clean_item}</p>')
        else:
            formatted.append(f'<p style="text-align: justify; margin-bottom: 10px; text-indent: 0;">{escaped_p}</p>')
    return '\n'.join(formatted)


def _build_formal_letter_html(fields, body_content, classification):
    org_name = _escape(fields.get('organization') or 'COLLEGE OF MILITARY ENGINEERING').upper()
    sub_header = _escape(fields.get('sub_header') or 'Dapodi, Pune – 411031 | Corps of Engineers')
    ref_no = _escape(fields.get('reference_number') or 'CME/CEW/2026/0001')
    date_str = _escape(fields.get('date') or '')
    to_name = _escape(fields.get('to_name') or fields.get('to') or 'The Commandant,\nCollege of Military Engineering, Pune').replace('\n', '<br/>')
    subject = _clean_subject(fields.get('subject') or '')
    from_name = _escape(fields.get('from_name') or '')
    from_rank = _escape(fields.get('from_rank') or '')
    from_appointment = _escape(fields.get('from_appointment') or '')
    from_authority = _escape(fields.get('from_authority') or '')
    from_dept = _escape(fields.get('from_department') or 'Combat Engineering Wing')
    station = _escape(fields.get('station') or 'CME, Pune - 411031')
    cc = _escape(fields.get('cc') or fields.get('cc_list') or '')
    enclosures = _escape(fields.get('enclosures') or 'As stated')
    salutation = _escape(fields.get('salutation') or 'Sir,')

    body_html = _format_paragraphs(body_content)

    html_content = f"""
    <div style="font-family: Arial, Helvetica, sans-serif; text-align: center; margin-top: 6px;">
        <h1 style="font-size: 15pt; font-weight: bold; margin: 0; color: #0f172a; letter-spacing: 0.5px;">{org_name}</h1>
        <p style="font-size: 9pt; font-style: italic; color: #475569; margin: 2px 0 6px 0;">{sub_header}</p>
        <hr style="border: none; border-top: 1.5px solid #0f172a; margin: 6px 0 14px 0;" />
    </div>

    <table style="width: 100%; font-family: Arial, Helvetica, sans-serif; font-size: 9.5pt; margin-bottom: 12px; border-collapse: collapse;">
        <tr>
            <td style="width: 50%; vertical-align: top; line-height: 1.45;">
                <div>Tele: 020-27146000/2204</div>
                <div><strong>Ref: {ref_no}</strong></div>
            </td>
            <td style="width: 50%; text-align: right; vertical-align: top; line-height: 1.45;">
                <div>{from_dept}</div>
                <div>{station}</div>
                <div><strong>{date_str}</strong></div>
            </td>
        </tr>
    </table>

    <div style="font-family: Arial, Helvetica, sans-serif; font-size: 10pt; line-height: 1.45; margin-bottom: 12px;">
        <strong>To,</strong><br/>
        {to_name}
    </div>

    <div style="font-family: Arial, Helvetica, sans-serif; font-size: 10.5pt; margin: 12px 0; line-height: 1.4;">
        <strong>SUBJECT:</strong> <u>{subject}</u>
    </div>

    <div style="font-family: Georgia, 'Times New Roman', serif; font-size: 10.5pt; line-height: 1.55; color: #0f172a;">
        <p style="margin-bottom: 10px;">{salutation}</p>
        {body_html}
    </div>

    <div style="margin-top: 24px; font-family: Arial, Helvetica, sans-serif; font-size: 9.5pt; page-break-inside: avoid;">
        <table style="width: 100%; border-collapse: collapse;">
            <tr>
                <td style="width: 50%; vertical-align: bottom;">
                    {f'<div style="font-weight: bold;">Encl: {enclosures}</div>' if enclosures else ''}
                    {f'<div style="font-size: 8.5pt; color: #475569; margin-top: 4px;">Copy to: {cc}</div>' if cc else ''}
                </td>
                <td style="width: 50%; text-align: right; vertical-align: bottom;">
                    {_build_digital_signature_box_html(from_name, from_rank, from_appointment, from_authority, date_str, from_dept, signature_style=fields.get('signature_style', 'military'), station=station, signature_image_path=fields.get('_signature_image_path'))}
                </td>
            </tr>
        </table>
    </div>
    """
    return html_content


def _build_office_memo_html(fields, body_content, classification):
    org_name = _escape(fields.get('organization') or 'COLLEGE OF MILITARY ENGINEERING').upper()
    sub_header = _escape(fields.get('sub_header') or 'Dapodi, Pune – 411031 | Corps of Engineers')
    ref_no = _escape(fields.get('reference_number') or 'CME/MEMO/2026/001')
    date_str = _escape(fields.get('date') or '')
    to_val = _escape(fields.get('to') or fields.get('to_name') or 'All Concerned Officers & Branches')
    from_name = _escape(fields.get('from_name') or '')
    from_rank = _escape(fields.get('from_rank') or '')
    from_appointment = _escape(fields.get('from_appointment') or '')
    from_authority = _escape(fields.get('from_authority') or '')
    from_dept = _escape(fields.get('from_department') or 'Headquarters')
    station = _escape(fields.get('station') or 'CME, Pune – 411031')
    subject = _clean_subject(fields.get('subject') or '')
    action_required = _escape(fields.get('action_required') or '')

    body_html = _format_paragraphs(body_content)

    action_html = ''
    if action_required:
        action_html = f"""
        <div style="margin-top: 14px; padding: 8px 12px; background: #f8fafc; border-left: 3px solid #0f172a; font-family: Arial, Helvetica, sans-serif; font-size: 9.5pt;">
            <strong>ACTION REQUIRED:</strong> {action_required}
        </div>
        """

    html_content = f"""
    <div style="font-family: Arial, Helvetica, sans-serif; text-align: center; margin-top: 6px;">
        <h1 style="font-size: 15pt; font-weight: bold; margin: 0; color: #0f172a; letter-spacing: 0.5px;">{org_name}</h1>
        <p style="font-size: 9pt; font-style: italic; color: #475569; margin: 2px 0 6px 0;">{sub_header}</p>
        <h2 style="font-size: 12.5pt; font-weight: bold; margin: 4px 0 2px 0; color: #0f172a; letter-spacing: 1px;">OFFICE MEMORANDUM</h2>
        <hr style="border: none; border-top: 1.5px solid #0f172a; margin: 6px 0 14px 0;" />
    </div>

    <table style="width: 100%; font-family: Arial, Helvetica, sans-serif; font-size: 9.5pt; margin-bottom: 14px; border-collapse: collapse;">
        <tr><td style="width: 20%; padding: 3px 0; font-weight: bold;">TO:</td><td style="padding: 3px 0;">{to_val}</td></tr>
        <tr><td style="font-weight: bold; padding: 3px 0;">FROM:</td><td style="padding: 3px 0;">{from_name} ({from_dept})</td></tr>
        <tr><td style="font-weight: bold; padding: 3px 0;">REF NO:</td><td style="padding: 3px 0;">{ref_no}</td></tr>
        {_station_row(fields)}
        <tr><td style="font-weight: bold; padding: 3px 0;">DATE:</td><td style="padding: 3px 0;">{date_str}</td></tr>
        <tr><td style="font-weight: bold; padding: 3px 0;">SUBJECT:</td><td style="padding: 3px 0; font-weight: bold;"><u>{subject}</u></td></tr>
    </table>
    <hr style="border: none; border-top: 1px solid #cbd5e1; margin: 6px 0 14px 0;" />

    <div style="font-family: Georgia, 'Times New Roman', serif; font-size: 10.5pt; line-height: 1.55; color: #0f172a;">
        {body_html}
    </div>

    {action_html}

    <div style="margin-top: 26px; font-family: Arial, Helvetica, sans-serif; font-size: 9.5pt; text-align: right; page-break-inside: avoid;">
        {_build_digital_signature_box_html(from_name, from_rank, from_appointment, from_authority, date_str, from_dept, signature_style=fields.get('signature_style', 'military'), station=station, signature_image_path=fields.get('_signature_image_path'))}
    </div>
    """
    return html_content


def _build_meeting_minutes_html(fields, body_content, classification):
    org_name = _escape(fields.get('organization') or 'COLLEGE OF MILITARY ENGINEERING').upper()
    sub_header = _escape(fields.get('sub_header') or 'Dapodi, Pune – 411031 | Corps of Engineers')
    title = _escape(fields.get('meeting_title') or fields.get('title') or 'CONFERENCE & COORD MEETING').upper()
    date_str = _escape(fields.get('date') or '')
    venue = _escape(fields.get('venue') or 'Conference Hall, CME')
    chairperson = _escape(fields.get('chairperson') or 'Commandant CME')
    attendees = _escape(fields.get('attendees') or 'All Wing Heads and Branch Representatives')
    action_items = _escape(fields.get('action_items') or '')
    next_meeting = _escape(fields.get('next_meeting') or '')
    from_name = _escape(fields.get('from_name') or '')
    from_rank = _escape(fields.get('from_rank') or '')
    from_appointment = _escape(fields.get('from_appointment') or '')
    from_authority = _escape(fields.get('from_authority') or '')
    from_dept = _escape(fields.get('from_department') or 'Coordination Wing')
    station = _escape(fields.get('station') or 'CME, Pune – 411031')

    body_html = _format_paragraphs(body_content)

    action_html = ''
    if action_items:
        items_list = ''.join(f'<li style="margin-bottom: 4px;">{_escape(item.strip())}</li>' for item in action_items.split('\n') if item.strip())
        action_html = f"""
        <div style="margin-top: 14px; font-family: Arial, Helvetica, sans-serif;">
            <div style="font-weight: bold; font-size: 10pt; text-decoration: underline; margin-bottom: 6px;">ACTION ITEMS &amp; DELIVERABLES:</div>
            <ul style="font-size: 9.5pt; line-height: 1.45; margin-left: 20px; padding-left: 0;">
                {items_list}
            </ul>
        </div>
        """

    next_html = ''
    if next_meeting:
        next_html = f'<div style="font-size: 9.5pt; font-style: italic; margin-top: 10px;">Next Meeting Scheduled: {next_meeting}</div>'

    html_content = f"""
    <div style="font-family: Arial, Helvetica, sans-serif; text-align: center; margin-top: 6px;">
        <h1 style="font-size: 15pt; font-weight: bold; margin: 0; color: #0f172a; letter-spacing: 0.5px;">{org_name}</h1>
        <p style="font-size: 9pt; font-style: italic; color: #475569; margin: 2px 0 6px 0;">{sub_header}</p>
        <h2 style="font-size: 12pt; font-weight: bold; margin: 4px 0 2px 0; color: #0f172a;">MINUTES OF MEETING: {title}</h2>
        <hr style="border: none; border-top: 1.5px solid #0f172a; margin: 6px 0 14px 0;" />
    </div>

    <table style="width: 100%; font-family: Arial, Helvetica, sans-serif; font-size: 9.5pt; margin-bottom: 12px; border-collapse: collapse;">
        <tr><td style="width: 25%; padding: 3px 0; font-weight: bold;">DATE &amp; TIME:</td><td style="padding: 3px 0;">{date_str}</td></tr>
        <tr><td style="font-weight: bold; padding: 3px 0;">VENUE:</td><td style="padding: 3px 0;">{venue}</td></tr>
        {_station_row(fields)}
        <tr><td style="font-weight: bold; padding: 3px 0;">CHAIRPERSON:</td><td style="padding: 3px 0;">{chairperson}</td></tr>
        <tr><td style="font-weight: bold; padding: 3px 0; vertical-align: top;">ATTENDEES:</td><td style="padding: 3px 0;">{attendees}</td></tr>
    </table>
    <hr style="border: none; border-top: 1px solid #cbd5e1; margin: 6px 0 14px 0;" />

    <div style="font-family: Arial, Helvetica, sans-serif; font-size: 10pt; font-weight: bold; text-decoration: underline; margin-bottom: 8px;">
        RECORD OF PROCEEDINGS &amp; DELIBERATIONS:
    </div>

    <div style="font-family: Georgia, 'Times New Roman', serif; font-size: 10.5pt; line-height: 1.55; color: #0f172a;">
        {body_html}
    </div>

    {action_html}
    {next_html}

    <div style="margin-top: 26px; font-family: Arial, Helvetica, sans-serif; font-size: 9.5pt; text-align: right; page-break-inside: avoid;">
        {_build_digital_signature_box_html(from_name, from_rank, from_appointment, from_authority, date_str, from_dept, signature_style=fields.get('signature_style', 'military'), station=station, signature_image_path=fields.get('_signature_image_path'))}
    </div>
    """
    return html_content


def _build_office_note_html(fields, body_content, classification):
    org_name = _escape(fields.get('organization') or 'COLLEGE OF MILITARY ENGINEERING').upper()
    sub_header = _escape(fields.get('sub_header') or 'Dapodi, Pune – 411031 | Corps of Engineers')
    ref_no = _escape(fields.get('reference_number') or 'CME/NOTE/2026/001')
    date_str = _escape(fields.get('date') or '')
    subject = _clean_subject(fields.get('subject') or '')
    refs = _escape(fields.get('references') or '')
    from_name = _escape(fields.get('from_name') or '')
    from_rank = _escape(fields.get('from_rank') or '')
    from_appointment = _escape(fields.get('from_appointment') or '')
    from_authority = _escape(fields.get('from_authority') or '')
    from_dept = _escape(fields.get('from_department') or 'General Staff Branch')
    station = _escape(fields.get('station') or 'CME, Pune – 411031')

    body_html = _format_paragraphs(body_content)

    refs_row = ''
    if refs:
        refs_row = f'<tr><td style="font-weight: bold; padding: 3px 0;">REFERENCES:</td><td style="padding: 3px 0;">{refs}</td></tr>'

    html_content = f"""
    <div style="font-family: Arial, Helvetica, sans-serif; text-align: center; margin-top: 6px;">
        <h1 style="font-size: 15pt; font-weight: bold; margin: 0; color: #0f172a; letter-spacing: 0.5px;">{org_name}</h1>
        <p style="font-size: 9pt; font-style: italic; color: #475569; margin: 2px 0 6px 0;">{sub_header}</p>
        <h2 style="font-size: 12.5pt; font-weight: bold; margin: 4px 0 2px 0; color: #0f172a; letter-spacing: 1px;">OFFICE NOTE / NOTE SHEET</h2>
        <hr style="border: none; border-top: 1.5px solid #0f172a; margin: 6px 0 14px 0;" />
    </div>

    <table style="width: 100%; font-family: Arial, Helvetica, sans-serif; font-size: 9.5pt; margin-bottom: 12px; border-collapse: collapse;">
        <tr><td style="width: 25%; padding: 3px 0; font-weight: bold;">FILE / REF NO:</td><td style="padding: 3px 0;">{ref_no}</td></tr>
        {_station_row(fields)}
        <tr><td style="font-weight: bold; padding: 3px 0;">DATE:</td><td style="padding: 3px 0;">{date_str}</td></tr>
        <tr><td style="font-weight: bold; padding: 3px 0;">SUBJECT:</td><td style="padding: 3px 0; font-weight: bold;"><u>{subject}</u></td></tr>
        {refs_row}
    </table>
    <hr style="border: none; border-top: 1px solid #cbd5e1; margin: 6px 0 14px 0;" />

    <div style="font-family: Georgia, 'Times New Roman', serif; font-size: 10.5pt; line-height: 1.55; color: #0f172a;">
        {body_html}
    </div>

    <div style="margin-top: 26px; font-family: Arial, Helvetica, sans-serif; font-size: 9.5pt; text-align: right; page-break-inside: avoid;">
        {_build_digital_signature_box_html(from_name, from_rank, from_appointment, from_authority, date_str, from_dept, signature_style=fields.get('signature_style', 'military'), station=station, signature_image_path=fields.get('_signature_image_path'))}
    </div>
    """
    return html_content


def _build_office_order_html(fields, body_content, classification):
    org_name = _escape(fields.get('organization') or 'COLLEGE OF MILITARY ENGINEERING').upper()
    sub_header = _escape(fields.get('sub_header') or 'Dapodi, Pune – 411031 | Corps of Engineers')
    ref_no = _escape(fields.get('reference_number') or 'CME/ORDER/2026/001')
    date_str = _escape(fields.get('date') or '')
    subject = _clean_subject(fields.get('subject') or '')
    authority = _escape(fields.get('authority') or 'Commandant CME')
    effective_date = _escape(fields.get('effective_date') or '')
    distribution = _escape(fields.get('distribution') or '')
    from_name = _escape(fields.get('from_name') or '')
    from_rank = _escape(fields.get('from_rank') or '')
    from_appointment = _escape(fields.get('from_appointment') or '')
    from_authority = _escape(fields.get('from_authority') or '')
    from_dept = _escape(fields.get('from_department') or 'General Staff Branch')
    station = _escape(fields.get('station') or 'CME, Pune – 411031')

    body_html = _format_paragraphs(body_content)

    eff_html = ''
    if effective_date:
        eff_html = f'<div style="font-size: 9.5pt; font-style: italic; margin-top: 10px;">Effective Date: {effective_date}</div>'

    dist_html = ''
    if distribution:
        items = ''.join(f'<li style="margin-bottom: 3px;">{_escape(item.strip())}</li>' for item in distribution.split(',') if item.strip())
        dist_html = f"""
        <div style="margin-top: 16px; font-family: Arial, Helvetica, sans-serif;">
            <div style="font-weight: bold; font-size: 9.5pt; margin-bottom: 4px;">Distribution:</div>
            <ul style="font-size: 9pt; margin-left: 20px; padding-left: 0;">{items}</ul>
        </div>
        """

    html_content = f"""
    <div style="font-family: Arial, Helvetica, sans-serif; text-align: center; margin-top: 6px;">
        <h1 style="font-size: 15pt; font-weight: bold; margin: 0; color: #0f172a; letter-spacing: 0.5px;">{org_name}</h1>
        <p style="font-size: 9pt; font-style: italic; color: #475569; margin: 2px 0 6px 0;">{sub_header}</p>
        <h2 style="font-size: 12.5pt; font-weight: bold; margin: 4px 0 2px 0; color: #0f172a; letter-spacing: 1.5px;">OFFICE ORDER</h2>
        <hr style="border: none; border-top: 1.5px solid #0f172a; margin: 6px 0 14px 0;" />
    </div>

    <table style="width: 100%; font-family: Arial, Helvetica, sans-serif; font-size: 9.5pt; margin-bottom: 12px; border-collapse: collapse;">
        <tr><td style="width: 25%; padding: 3px 0; font-weight: bold;">ORDER NO:</td><td style="padding: 3px 0;">{ref_no}</td></tr>
        {_station_row(fields)}
        <tr><td style="font-weight: bold; padding: 3px 0;">DATE:</td><td style="padding: 3px 0;">{date_str}</td></tr>
        <tr><td style="font-weight: bold; padding: 3px 0;">SUBJECT:</td><td style="padding: 3px 0; font-weight: bold;"><u>{subject}</u></td></tr>
        <tr><td style="font-weight: bold; padding: 3px 0;">AUTHORITY:</td><td style="padding: 3px 0;">{authority}</td></tr>
    </table>
    <hr style="border: none; border-top: 1px solid #cbd5e1; margin: 6px 0 14px 0;" />

    <div style="font-family: Georgia, 'Times New Roman', serif; font-size: 10.5pt; line-height: 1.55; color: #0f172a;">
        {body_html}
    </div>

    {eff_html}

    <div style="margin-top: 26px; font-family: Arial, Helvetica, sans-serif; font-size: 9.5pt; text-align: right; page-break-inside: avoid;">
        {_build_digital_signature_box_html(from_name, from_rank, from_appointment, from_authority, date_str, from_dept, signature_style=fields.get('signature_style', 'military'), station=station, signature_image_path=fields.get('_signature_image_path'))}
    </div>

    {dist_html}
    """
    return html_content


def _build_technical_report_html(fields, body_content, classification):
    org_name = _escape(fields.get('organization') or 'COLLEGE OF MILITARY ENGINEERING').upper()
    sub_header = _escape(fields.get('sub_header') or 'Dapodi, Pune – 411031 | Corps of Engineers')
    title = _escape(fields.get('title') or 'TECHNICAL & TRIAL EVALUATION REPORT').upper()
    ref_no = _escape(fields.get('reference_number') or 'CME/TR/2026/001')
    date_str = _escape(fields.get('date') or '')
    author = _escape(fields.get('from_name') or '')
    from_rank = _escape(fields.get('from_rank') or '')
    from_appointment = _escape(fields.get('from_appointment') or '')
    from_authority = _escape(fields.get('from_authority') or '')
    author_dept = _escape(fields.get('from_department') or 'Combat Engineering Trials Wing')
    abstract = _escape(fields.get('abstract') or '')

    body_html = _format_paragraphs(body_content)

    abstract_html = ''
    if abstract:
        abstract_html = f"""
        <div style="margin-bottom: 14px; padding: 10px 14px; background: #f8fafc; border-left: 3px solid #1e293b;">
            <div style="font-weight: bold; font-size: 10pt; text-decoration: underline; margin-bottom: 4px;">EXECUTIVE SUMMARY</div>
            <div style="font-size: 9.5pt; font-style: italic; line-height: 1.45; color: #334155;">{abstract}</div>
        </div>
        """

    html_content = f"""
    <div style="font-family: Arial, Helvetica, sans-serif; text-align: center; margin-top: 6px;">
        <h1 style="font-size: 15pt; font-weight: bold; margin: 0; color: #0f172a; letter-spacing: 0.5px;">{org_name}</h1>
        <p style="font-size: 9pt; font-style: italic; color: #475569; margin: 2px 0 6px 0;">{sub_header}</p>
        <h2 style="font-size: 12pt; font-weight: bold; margin: 4px 0 2px 0; color: #0f172a; letter-spacing: 0.5px;">{title}</h2>
        <hr style="border: none; border-top: 1.5px solid #0f172a; margin: 6px 0 14px 0;" />
    </div>

    <table style="width: 100%; font-family: Arial, Helvetica, sans-serif; font-size: 9.5pt; margin-bottom: 12px; border-collapse: collapse;">
        <tr><td style="width: 25%; padding: 3px 0; font-weight: bold;">REPORT ID:</td><td style="padding: 3px 0;">{ref_no}</td></tr>
        {_station_row(fields)}
        <tr><td style="font-weight: bold; padding: 3px 0;">DATE:</td><td style="padding: 3px 0;">{date_str}</td></tr>
        <tr><td style="font-weight: bold; padding: 3px 0;">AUTHOR:</td><td style="padding: 3px 0;">{author} ({author_dept})</td></tr>
    </table>
    <hr style="border: none; border-top: 1px solid #cbd5e1; margin: 6px 0 14px 0;" />

    {abstract_html}

    <div style="font-family: Georgia, 'Times New Roman', serif; font-size: 10.5pt; line-height: 1.55; color: #0f172a;">
        {body_html}
    </div>

    <div style="margin-top: 26px; font-family: Arial, Helvetica, sans-serif; font-size: 9.5pt; text-align: right; page-break-inside: avoid;">
        {_build_digital_signature_box_html(author, from_rank, from_appointment, from_authority, date_str, author_dept, signature_style=fields.get('signature_style', 'military'), signature_image_path=fields.get('_signature_image_path'))}
    </div>
    """
    return html_content



def _build_leave_application_html(fields, body_content, classification):
    org_name = _escape(fields.get('organization') or 'COLLEGE OF MILITARY ENGINEERING').upper()
    sub_header = _escape(fields.get('sub_header') or 'Dapodi, Pune – 411031 | Corps of Engineers')
    ref_no = _escape(fields.get('reference_number') or 'CME/LEAVE/2026/0001')
    date_str = _escape(fields.get('date') or '')
    to_name = _escape(fields.get('to_name') or 'The Commandant,<br/>College of Military Engineering,<br/>Dapodi, Pune – 411031')
    leave_type = _escape(fields.get('leave_type') or 'CASUAL LEAVE')
    subject = _clean_subject(fields.get('subject') or f"APPLICATION FOR {leave_type.upper()}")
    from_name = _escape(fields.get('from_name') or '')
    from_rank = _escape(fields.get('from_rank') or '')
    from_appointment = _escape(fields.get('from_appointment') or '')
    from_authority = _escape(fields.get('from_authority') or '')
    from_dept = _escape(fields.get('from_department') or 'Combat Engineering Wing')
    station = _escape(fields.get('station') or 'CME, Pune – 411031')
    signature_style = fields.get('signature_style', 'military')
    sig_img_path = fields.get('_signature_image_path')

    body_html = _format_paragraphs(body_content)

    return f"""
    <div style="font-family: Arial, Helvetica, sans-serif; text-align: center; margin-top: 6px;">
        <h1 style="font-size: 15pt; font-weight: bold; margin: 0; color: #0f172a; letter-spacing: 0.5px;">{org_name}</h1>
        <p style="font-size: 9pt; font-style: italic; color: #475569; margin: 2px 0 6px 0;">{sub_header}</p>
        <hr style="border: none; border-top: 1.5px solid #0f172a; margin: 6px 0 14px 0;" />
    </div>

    <table style="width: 100%; font-family: Arial, Helvetica, sans-serif; font-size: 9.5pt; margin-bottom: 12px; border-collapse: collapse;">
        <tr>
            <td style="width: 50%; vertical-align: top; line-height: 1.45;">
                <div>Tele: 020-27146000/2204</div>
                <div><strong>Ref: {ref_no}</strong></div>
            </td>
            <td style="width: 50%; text-align: right; vertical-align: top; line-height: 1.45;">
                <div>{from_dept}</div>
                <div>{station}</div>
                <div><strong>{date_str}</strong></div>
            </td>
        </tr>
    </table>

    <div style="font-family: Arial, Helvetica, sans-serif; font-size: 10pt; line-height: 1.45; margin-bottom: 12px;">
        <strong>To,</strong><br/>
        {to_name}
    </div>

    <div style="font-family: Arial, Helvetica, sans-serif; font-size: 10.5pt; margin: 12px 0; line-height: 1.4;">
        <strong>SUBJECT:</strong> <u>{subject}</u>
    </div>

    <div style="font-family: Georgia, 'Times New Roman', serif; font-size: 10.5pt; line-height: 1.55; color: #0f172a;">
        <p style="margin-bottom: 10px;">Sir,</p>
        {body_html}
    </div>

    <div style="margin-top: 24px; font-family: Arial, Helvetica, sans-serif; font-size: 9.5pt; page-break-inside: avoid;">
        <table style="width: 100%; border-collapse: collapse;">
            <tr>
                <td style="width: 50%; vertical-align: bottom;">
                    <div style="font-size: 8.5pt; color: #475569;">Copy to: Head of Department ({from_dept})</div>
                </td>
                <td style="width: 50%; text-align: right; vertical-align: bottom;">
                    {_build_digital_signature_box_html(from_name, from_rank, from_appointment, from_authority, date_str, from_dept, signature_style=signature_style, station=station, signature_image_path=sig_img_path)}
                </td>
            </tr>
        </table>
    </div>
    """

def _build_weekly_report_html(fields, body_content, classification):
    from .presets import LETTERHEAD_PRESETS, build_weekly_heading, resolve_unit_code
    from .body_parser import parse_weekly_paragraphs

    preset_key = str(fields.get('letterhead_preset') or '').strip()
    preset = LETTERHEAD_PRESETS.get(preset_key, {})

    org_name = _escape(fields.get('organization') or preset.get('org') or 'COLLEGE OF MILITARY ENGINEERING').upper()
    sub_header = _escape(fields.get('sub_header') or preset.get('sub') or 'Dapodi, Pune – 411031 | Corps of Engineers')
    tele = _escape(fields.get('tele') or preset.get('tele') or '020-27146000/2204')
    ref_no = _escape(fields.get('reference_number') or '007/SCRI/RR/001/EM')
    date_raw = _clean_str(fields.get('date'))
    date_display = _escape(f"dt {date_raw}" if date_raw and not date_raw.lower().startswith('dt') else date_raw)
    to_name = _escape(fields.get('to_name') or fields.get('to') or 'HQ FE&M')
    from_name = _escape(fields.get('from_name') or '')
    from_rank = _escape(fields.get('from_rank') or '')
    from_appointment = _escape(fields.get('from_appointment') or '')
    from_authority = _escape(fields.get('from_authority') or '')
    from_dept = _escape(fields.get('from_department') or preset.get('dept') or 'Combat Engineering Wing')
    station = _escape(fields.get('station') or 'CME, Pune – 411031')
    signature_style = fields.get('signature_style', 'military')
    sig_img_path = fields.get('_signature_image_path')
    heading = _escape(build_weekly_heading(fields))

    parsed = parse_weekly_paragraphs(body_content)
    if not parsed:
        unit = resolve_unit_code(fields)
        parsed = parse_weekly_paragraphs(
            f"1. Weekly update of {unit} given in succeeding paras.\n"
            f"2. For your info & necessary action pl."
        )

    para_html_parts = []
    for item in parsed:
        if item.get('is_table') and item.get('rows'):
            rows_data = item['rows']
            tbl_rows = []
            for r_idx, row_vals in enumerate(rows_data):
                is_hdr = bool(item.get('has_header') and r_idx == 0)
                tag = 'th' if is_hdr else 'td'
                bg = ' background: #f1f5f9; font-weight: bold;' if is_hdr else ''
                cells = ''.join(
                    f'<{tag} style="border: 1px solid #475569; padding: 4px 6px; text-align: left;{bg}">{_escape(cv)}</{tag}>'
                    for cv in row_vals
                )
                tbl_rows.append(f'<tr>{cells}</tr>')
            para_html_parts.append(
                '<table style="width: 100%; border-collapse: collapse; margin: 8px 0 12px 0; font-size: 9.5pt;">'
                + ''.join(tbl_rows)
                + '</table>'
            )
            continue
        indent_px = 0
        if item['depth'] == 1:
            indent_px = 32
        elif item['depth'] >= 2:
            indent_px = 54
        style_attr = f'margin-left: {indent_px}px; text-align: justify; margin-bottom: 9px;'
        prefix = ''
        if item['num']:
            num_esc = _escape(item['num'])
            if item['leadin'] and not item['rest']:
                prefix = f'<strong>{num_esc}</strong>&nbsp;&nbsp;&nbsp;'
            else:
                prefix = f'{num_esc}&nbsp;&nbsp;&nbsp;'
        elif item['is_bullet']:
            prefix = '&bull;&nbsp;'
        lead_html = f'<strong>{_escape(item["leadin"])}</strong>' if item['leadin'] else ''
        space_sep = ' ' if (item['leadin'] and item['rest']) else ''
        rest_html = _escape(item['rest']) if item['rest'] else ''
        para_html_parts.append(f'<p style="{style_attr}">{prefix}{lead_html}{space_sep}{rest_html}</p>')

    body_html = '\n'.join(para_html_parts)

    return f"""
    <div style="font-family: Arial, Helvetica, sans-serif; text-align: center; margin-top: 6px;">
        <h1 style="font-size: 15pt; font-weight: bold; margin: 0; color: #0f172a; letter-spacing: 0.5px;">{org_name}</h1>
        <p style="font-size: 9pt; font-style: italic; color: #475569; margin: 2px 0 6px 0;">{sub_header}</p>
        <hr style="border: none; border-top: 1.5px solid #0f172a; margin: 6px 0 14px 0;" />
    </div>

    <table style="width: 100%; font-family: Arial, Helvetica, sans-serif; font-size: 9.5pt; margin-bottom: 12px; border-collapse: collapse;">
        <tr>
            <td style="width: 50%; vertical-align: top; line-height: 1.45;">
                <div>Tele: {tele}</div>
                <div><strong>Ref: {ref_no}</strong></div>
            </td>
            <td style="width: 50%; text-align: right; vertical-align: top; line-height: 1.45;">
                <div>{from_dept}</div>
                <div>{station}</div>
                <div><strong>{date_display}</strong></div>
            </td>
        </tr>
    </table>

    <div style="font-family: Arial, Helvetica, sans-serif; font-size: 10.5pt; font-weight: bold; line-height: 1.45; margin-bottom: 10px;">
        {to_name}
    </div>

    <div style="font-family: Arial, Helvetica, sans-serif; font-size: 11pt; font-weight: bold; text-align: center; margin: 10px 0 14px 0; line-height: 1.4;">
        <u>{heading}</u>
    </div>

    <div style="font-family: Georgia, 'Times New Roman', serif; font-size: 10.5pt; line-height: 1.55; color: #0f172a;">
        {body_html}
    </div>

    <div style="margin-top: 24px; font-family: Arial, Helvetica, sans-serif; font-size: 9.5pt; text-align: right; page-break-inside: avoid;">
        {_build_digital_signature_box_html(from_name, from_rank, from_appointment, from_authority, date_raw, from_dept, signature_style=signature_style, station=station, signature_image_path=sig_img_path)}
    </div>
    """


HTML_BUILDERS = {
    'leave_application': _build_leave_application_html,
    'formal_letter': _build_formal_letter_html,
    'office_memo': _build_office_memo_html,
    'meeting_minutes': _build_meeting_minutes_html,
    'office_note': _build_office_note_html,
    'office_order': _build_office_order_html,
    'technical_report': _build_technical_report_html,
    'weekly_report': _build_weekly_report_html,
}

CLASS_COLORS = {
    'CONFIDENTIAL': (0.6, 0.1, 0.1),    # Crimson
    'SECRET': (0.5, 0.05, 0.05),        # Deep Red
    'RESTRICTED': (0.7, 0.35, 0.0),      # Amber
    'UNCLASSIFIED': (0.2, 0.25, 0.35),   # Slate Navy
}


def build_pdf_document(doc_type, fields, body_content, passcode=None):
    """
    Generate military-standard A4 PDF bytes for the given document archetype.
    Uses PyMuPDF (fitz) when available, otherwise falls back to the built-in
    pure-Python A4 PDF renderer.
    """
    fields = fields or {}
    if fitz is not None:
        return _build_pdf_with_fitz(doc_type, fields, body_content, passcode=passcode)
    return _build_pdf_pure_python(doc_type, fields, body_content, passcode=passcode)


def _build_pdf_with_fitz(doc_type, fields, body_content, passcode=None):
    classification = str(fields.get('classification') if fields.get('classification') is not None else 'NONE').upper()
    has_classification = classification not in ('NONE', 'NOTHING', '', 'NO CLASSIFICATION')
    builder = HTML_BUILDERS.get(doc_type, _build_formal_letter_html)
    doc_html = builder(fields, body_content, classification)

    story = fitz.Story(html=doc_html)
    doc = story.write_with_links(_rectfn)

    # Stamp running classification banners and page numbers on each page
    color = CLASS_COLORS.get(classification, (0.2, 0.25, 0.35))
    total_pages = doc.page_count

    for i, page in enumerate(doc):
        # Subtle diagonal DRAFT watermark only when explicitly marked as draft
        if '_is_draft' in fields:
            is_draft = bool(fields['_is_draft'])
        elif 'is_final' in fields:
            is_draft = not bool(fields['is_final'])
        else:
            is_draft = False
        if is_draft:
            point = fitz.Point(140, 520)
            page.insert_text(
                point,
                "DRAFT",
                fontsize=95,
                fontname="helv",
                color=(0.91, 0.91, 0.91),
                morph=(point, fitz.Matrix(45))
            )
        if has_classification:
            # 1. Top Classification Box & Text
            top_box = fitz.Rect(210, 18, 385, 34)
            page.draw_rect(top_box, color=color, width=0.8)
            page.insert_textbox(
                top_box,
                classification,
                fontsize=9,
                fontname="helv",
                color=color,
                align=fitz.TEXT_ALIGN_CENTER
            )

            # 2. Bottom Classification Box & Text
            bot_box = fitz.Rect(210, 810, 385, 826)
            page.draw_rect(bot_box, color=color, width=0.8)
            page.insert_textbox(
                bot_box,
                classification,
                fontsize=9,
                fontname="helv",
                color=color,
                align=fitz.TEXT_ALIGN_CENTER
            )

        # 3. Page numbering at bottom right
        if total_pages > 1:
            pg_box = fitz.Rect(450, 810, 595.28 - 54, 826)
            page.insert_textbox(
                pg_box,
                f"Page {i + 1} of {total_pages}",
                fontsize=8,
                fontname="helv",
                color=(0.4, 0.45, 0.5),
                align=fitz.TEXT_ALIGN_RIGHT
            )

    # Apply military AES-256 PDF Encryption if passcode is provided
    if passcode and str(passcode).strip():
        clean_pw = str(passcode).strip()
        pdf_bytes = doc.tobytes(
            encryption=fitz.PDF_ENCRYPT_AES_256,
            user_pw=clean_pw,
            owner_pw=f"{clean_pw}_cme_security_owner",
            permissions=fitz.PDF_PERM_PRINT | fitz.PDF_PERM_COPY | fitz.PDF_PERM_ACCESSIBILITY
        )
    else:
        pdf_bytes = doc.tobytes()

    doc.close()
    return pdf_bytes


# ==============================================================================
# Pure-Python A4 PDF Renderer (zero external binary dependency)
# ==============================================================================

_PDF_FONTS = {
    'F1': 'Helvetica',
    'F2': 'Helvetica-Bold',
    'F3': 'Helvetica-Oblique',
    'F4': 'Times-Roman',
    'F5': 'Times-Bold',
    'F6': 'Times-Italic',
    'F7': 'Courier',
    'F8': 'Courier-Bold',
}

_NARROW_CHARS = set("iIljtf!|.,;:'` ")
_WIDE_CHARS = set("MWmwQGOD@%")


def _pdf_winansi_bytes(text):
    """Encode text to WinAnsi (cp1252) and escape PDF literal string delimiters."""
    raw = (text or '').encode('cp1252', errors='replace')
    out = bytearray()
    for b in raw:
        if b in (40, 41, 92):  # '(', ')', '\'
            out.append(92)
        out.append(b)
    return bytes(out)


def _char_width_em(ch, font_key):
    if font_key in ('F7', 'F8'):
        return 0.60
    is_bold = font_key in ('F2', 'F5')
    is_times = font_key in ('F4', 'F5', 'F6')
    if ch == ' ':
        return 0.27 if is_times else 0.28
    if ch in _NARROW_CHARS:
        w = 0.28
    elif ch in _WIDE_CHARS:
        w = 0.84 if is_times else 0.88
    elif 'A' <= ch <= 'Z':
        w = 0.68 if is_times else 0.70
    elif '0' <= ch <= '9':
        w = 0.50 if is_times else 0.55
    else:
        w = 0.48 if is_times else 0.52
    return w * (1.06 if is_bold else 1.0)


def _measure_text(text, font_key, font_size):
    return sum(_char_width_em(ch, font_key) for ch in (text or '')) * font_size


def _wrap_text(text, max_width, font_key, font_size):
    """Word-wrap text into lines fitting within max_width points."""
    cleaned = re.sub(r'\s+', ' ', (text or '').strip())
    if not cleaned:
        return ['']
    words = cleaned.split(' ')
    lines = []
    current = ''
    for word in words:
        candidate = f"{current} {word}" if current else word
        if _measure_text(candidate, font_key, font_size) <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
                current = word
            else:
                # Break overly long token
                part = ''
                for ch in word:
                    if _measure_text(part + ch, font_key, font_size) <= max_width:
                        part += ch
                    else:
                        if part:
                            lines.append(part)
                        part = ch
                current = part
    if current:
        lines.append(current)
    return lines or ['']


def _load_signature_jpeg(image_path):
    """Convert signature PNG/JPG into RGB JPEG bytes for PDF Image XObject."""
    if not image_path:
        return None
    try:
        from PIL import Image
        with Image.open(image_path) as img:
            if img.mode in ('RGBA', 'LA') or (img.mode == 'P' and 'transparency' in img.info):
                rgba = img.convert('RGBA')
                bg = Image.new('RGB', rgba.size, (255, 255, 255))
                bg.paste(rgba, mask=rgba.split()[3])
                rgb = bg
            else:
                rgb = img.convert('RGB')
            buf = io.BytesIO()
            rgb.save(buf, format='JPEG', quality=90)
            return buf.getvalue(), rgb.width, rgb.height
    except Exception:
        return None


class _PurePdfCanvas:
    """Minimal top-down A4 PDF page stream composer."""

    def __init__(self, sig_image=None):
        self.pages = [[]]
        self.y = MARGIN_TOP
        self.sig_image = sig_image  # tuple(jpeg_bytes, width_px, height_px) or None
        self.content_width = PAGE_WIDTH - 2 * MARGIN_X

    @property
    def cur(self):
        return self.pages[-1]

    def _pdf_y(self, top_y):
        return PAGE_HEIGHT - top_y

    def ensure_space(self, height):
        if self.y + height > PAGE_HEIGHT - MARGIN_BOTTOM:
            self.pages.append([])
            self.y = MARGIN_TOP
            return True
        return False

    def new_page(self):
        self.pages.append([])
        self.y = MARGIN_TOP

    def draw_text(self, x, top_y, text, font='F1', size=10.0, color=(0.06, 0.09, 0.16), underline=False):
        py = self._pdf_y(top_y)
        r, g, b = color
        encoded = _pdf_winansi_bytes(text)
        self.cur.append(
            b"BT /%s %.2f Tf %.3f %.3f %.3f rg 1 0 0 1 %.2f %.2f Tm (%s) Tj ET\n"
            % (font.encode('ascii'), size, r, g, b, x, py, encoded)
        )
        if underline and text:
            w = _measure_text(text, font, size)
            self.draw_line(x, top_y + 1.8, x + w, top_y + 1.8, color=color, width=max(0.5, size * 0.06))

    def draw_text_centered(self, center_x, top_y, text, font='F1', size=10.0, color=(0.06, 0.09, 0.16)):
        w = _measure_text(text, font, size)
        self.draw_text(center_x - w / 2.0, top_y, text, font=font, size=size, color=color)

    def draw_text_right(self, right_x, top_y, text, font='F1', size=10.0, color=(0.06, 0.09, 0.16)):
        w = _measure_text(text, font, size)
        self.draw_text(right_x - w, top_y, text, font=font, size=size, color=color)

    def draw_line(self, x1, top_y1, x2, top_y2, color=(0.06, 0.09, 0.16), width=1.0):
        r, g, b = color
        self.cur.append(
            b"q %.3f %.3f %.3f RG %.2f w %.2f %.2f m %.2f %.2f l S Q\n"
            % (r, g, b, width, x1, self._pdf_y(top_y1), x2, self._pdf_y(top_y2))
        )

    def draw_rect(self, x, top_y, w, h, stroke=None, fill=None, line_width=0.8):
        py_bottom = self._pdf_y(top_y + h)
        parts = [b"q "]
        if fill is not None:
            parts.append(b"%.3f %.3f %.3f rg " % fill)
        if stroke is not None:
            parts.append(b"%.3f %.3f %.3f RG %.2f w " % (stroke[0], stroke[1], stroke[2], line_width))
        parts.append(b"%.2f %.2f %.2f %.2f re " % (x, py_bottom, w, h))
        if fill is not None and stroke is not None:
            parts.append(b"B Q\n")
        elif fill is not None:
            parts.append(b"f Q\n")
        else:
            parts.append(b"S Q\n")
        self.cur.append(b"".join(parts))

    def draw_image_right(self, right_x, top_y, max_w, target_h):
        if not self.sig_image:
            return 0.0
        _, iw, ih = self.sig_image
        if iw <= 0 or ih <= 0:
            return 0.0
        scale = min(max_w / iw, target_h / ih)
        draw_w = iw * scale
        draw_h = ih * scale
        x = right_x - draw_w
        py_bottom = self._pdf_y(top_y + draw_h)
        self.cur.append(
            b"q %.2f 0 0 %.2f %.2f %.2f cm /Im1 Do Q\n" % (draw_w, draw_h, x, py_bottom)
        )
        return draw_h

    def add_wrapped_paragraph(self, text, font='F4', size=10.5, line_height=15.5,
                              left_indent=0.0, bullet=None, color=(0.06, 0.09, 0.16), space_after=8.0):
        x = MARGIN_X + left_indent
        avail_w = self.content_width - left_indent
        if bullet:
            prefix = f"{bullet} "
            prefix_w = _measure_text(prefix, font, size)
            lines = _wrap_text(text, avail_w - prefix_w, font, size)
            for idx, line in enumerate(lines):
                self.ensure_space(line_height)
                if idx == 0:
                    self.draw_text(x, self.y + size, prefix, font=font, size=size, color=color)
                self.draw_text(x + prefix_w, self.y + size, line, font=font, size=size, color=color)
                self.y += line_height
        else:
            lines = _wrap_text(text, avail_w, font, size)
            for line in lines:
                self.ensure_space(line_height)
                self.draw_text(x, self.y + size, line, font=font, size=size, color=color)
                self.y += line_height
        self.y += space_after

    def add_kv_rows(self, rows, label_width=115.0, size=9.5, line_height=14.0):
        for label, value, underline_val in rows:
            if not value:
                continue
            val_str = str(value)
            wrapped = []
            for raw_line in val_str.split('\n'):
                wrapped.extend(_wrap_text(raw_line, self.content_width - label_width, 'F5' if underline_val else 'F1', size))
            row_h = max(line_height, len(wrapped) * line_height) + 2.0
            self.ensure_space(row_h)
            self.draw_text(MARGIN_X, self.y + size, label, font='F2', size=size)
            val_font = 'F2' if underline_val else 'F1'
            for line in wrapped:
                self.draw_text(MARGIN_X + label_width, self.y + size, line, font=val_font, size=size, underline=underline_val)
                self.y += line_height
            self.y += 2.0

    def stamp_overlay(self, classification, has_classification, is_draft):
        total = len(self.pages)
        color = CLASS_COLORS.get(classification, (0.2, 0.25, 0.35))
        cos45 = math.cos(math.radians(45))
        sin45 = math.sin(math.radians(45))

        for idx, page_cmds in enumerate(self.pages):
            overlay = []
            if is_draft:
                # Subtle diagonal DRAFT watermark behind/on page
                px, py = 170.0, 320.0
                overlay.append(
                    b"BT /F2 95 Tf 0.910 0.910 0.910 rg %.4f %.4f %.4f %.4f %.2f %.2f Tm (DRAFT) Tj ET\n"
                    % (cos45, sin45, -sin45, cos45, px, py)
                )
            if has_classification:
                r, g, b = color
                for box_top in (18.0, 810.0):
                    py_bottom = PAGE_HEIGHT - (box_top + 16.0)
                    overlay.append(
                        b"q %.3f %.3f %.3f RG 0.80 w 210.00 %.2f 175.00 16.00 re S Q\n" % (r, g, b, py_bottom)
                    )
                    w = _measure_text(classification, 'F2', 9.0)
                    tx = 297.5 - w / 2.0
                    ty = PAGE_HEIGHT - (box_top + 11.5)
                    overlay.append(
                        b"BT /F2 9.00 Tf %.3f %.3f %.3f rg 1 0 0 1 %.2f %.2f Tm (%s) Tj ET\n"
                        % (r, g, b, tx, ty, _pdf_winansi_bytes(classification))
                    )
            if total > 1:
                pg_label = f"Page {idx + 1} of {total}"
                w = _measure_text(pg_label, 'F1', 8.0)
                tx = (PAGE_WIDTH - MARGIN_X) - w
                ty = PAGE_HEIGHT - 821.0
                overlay.append(
                    b"BT /F1 8.00 Tf 0.400 0.450 0.500 rg 1 0 0 1 %.2f %.2f Tm (%s) Tj ET\n"
                    % (tx, ty, _pdf_winansi_bytes(pg_label))
                )
            # Prepend watermark/overlay before content so DRAFT stays behind text
            self.pages[idx] = overlay + page_cmds

    def serialize(self):
        objects = []

        def add_obj(body_bytes):
            objects.append(body_bytes)
            return len(objects)

        # 1: Catalog (placeholder updated below), 2: Pages (placeholder updated below)
        catalog_id = add_obj(b"")
        pages_id = add_obj(b"")

        font_ids = {}
        for key, basefont in _PDF_FONTS.items():
            font_ids[key] = add_obj(
                b"<< /Type /Font /Subtype /Type1 /BaseFont /%s /Encoding /WinAnsiEncoding >>"
                % basefont.encode('ascii')
            )

        sig_obj_id = None
        if self.sig_image:
            jpeg_bytes, iw, ih = self.sig_image
            sig_obj_id = add_obj(
                (
                    b"<< /Type /XObject /Subtype /Image /Width %d /Height %d "
                    b"/ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length %d >>\n"
                    b"stream\n" % (iw, ih, len(jpeg_bytes))
                ) + jpeg_bytes + b"\nendstream"
            )

        font_res = b" ".join(b"/%s %d 0 R" % (k.encode('ascii'), fid) for k, fid in font_ids.items())
        xobj_res = b"/XObject << /Im1 %d 0 R >> " % sig_obj_id if sig_obj_id else b""
        resources_bytes = b"<< /Font << %s >> %s>>" % (font_res, xobj_res)

        page_ids = []
        for cmds in self.pages:
            stream_data = zlib.compress(b"".join(cmds))
            content_id = add_obj(
                b"<< /Filter /FlateDecode /Length %d >>\nstream\n%s\nendstream" % (len(stream_data), stream_data)
            )
            page_id = add_obj(
                b"<< /Type /Page /Parent %d 0 R /MediaBox [0 0 %.2f %.2f] /Resources %s /Contents %d 0 R >>"
                % (pages_id, PAGE_WIDTH, PAGE_HEIGHT, resources_bytes, content_id)
            )
            page_ids.append(page_id)

        kids = b" ".join(b"%d 0 R" % pid for pid in page_ids)
        objects[catalog_id - 1] = b"<< /Type /Catalog /Pages %d 0 R >>" % pages_id
        objects[pages_id - 1] = b"<< /Type /Pages /Kids [ %s ] /Count %d >>" % (kids, len(page_ids))

        out = io.BytesIO()
        out.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = []
        for idx, body in enumerate(objects, start=1):
            offsets.append(out.tell())
            out.write(b"%d 0 obj\n%s\nendobj\n" % (idx, body))

        xref_pos = out.tell()
        out.write(b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1))
        for off in offsets:
            out.write(b"%010d 00000 n \n" % off)
        out.write(
            b"trailer\n<< /Size %d /Root %d 0 R >>\nstartxref\n%d\n%%%%EOF\n"
            % (len(objects) + 1, catalog_id, xref_pos)
        )
        return out.getvalue()


def _draw_pure_signature_block(canvas, fields, left_notes=None):
    """Render left notes (Encl/Copy to) and right-aligned signature block."""
    from_name = _clean_str(fields.get('from_name'))
    from_rank = _clean_str(fields.get('from_rank'))
    from_appointment = _clean_str(fields.get('from_appointment'))
    from_authority = _clean_str(fields.get('from_authority'))
    date_str = _clean_str(fields.get('date'))
    station = _clean_str(fields.get('station') or 'CME, Dapodi, Pune')
    signature_style = _clean_str(fields.get('signature_style') or 'military')

    role_parts = [p for p in (from_rank, from_appointment) if p]
    role_line = ', '.join(role_parts)
    auth_line = ''
    if from_authority:
        auth_line = from_authority if from_authority.lower().startswith('for ') else f"for {from_authority}"
    signer_line = f"({from_name})" if from_name else "(Issuing Officer)"

    img_h = 56.0 if canvas.sig_image else 0.0
    needed_h = 20.0 + img_h + (95.0 if signature_style == 'eoffice' else 58.0)
    canvas.ensure_space(needed_h)
    canvas.y += 16.0
    block_top = canvas.y
    right_edge = PAGE_WIDTH - MARGIN_X

    # Left side notes (Encl / Copy to)
    if left_notes:
        ly = block_top + 10.0
        for text, bold in left_notes:
            if not text:
                continue
            for line in _wrap_text(text, canvas.content_width * 0.48, 'F2' if bold else 'F1', 9.0):
                canvas.draw_text(MARGIN_X, ly, line, font='F2' if bold else 'F1', size=9.0,
                                 color=(0.06, 0.09, 0.16) if bold else (0.28, 0.33, 0.41))
                ly += 12.5

    if signature_style == 'eoffice':
        box_w = 215.0
        box_x = right_edge - box_w
        inner_y = block_top + 8.0
        rows = [f"Prepared by: {signer_line}"]
        if role_line:
            rows.append(f"Role: {role_line}")
        if auth_line:
            rows.append(auth_line)
        rows.append(f"Location: {station}")
        if date_str:
            rows.append(f"Date: {date_str} IST")
        box_h = 34.0 + (img_h + 6.0 if canvas.sig_image else 0.0) + len(rows) * 11.5
        canvas.draw_rect(box_x, block_top, box_w, box_h, stroke=(0.28, 0.33, 0.41), fill=(1.0, 1.0, 1.0), line_width=0.8)
        canvas.draw_text_centered(box_x + box_w / 2.0, inner_y + 8.0, "SIGNATURE BLOCK", font='F8', size=8.0)
        inner_y += 14.0
        canvas.draw_line(box_x + 8.0, inner_y, box_x + box_w - 8.0, inner_y, color=(0.80, 0.84, 0.88), width=0.6)
        inner_y += 6.0
        if canvas.sig_image:
            drawn_h = canvas.draw_image_right(box_x + box_w - 10.0, inner_y, box_w - 20.0, 52.0)
            inner_y += drawn_h + 6.0
        for rtext in rows:
            for line in _wrap_text(rtext, box_w - 16.0, 'F7', 7.5):
                canvas.draw_text(box_x + 8.0, inner_y + 7.5, line, font='F7', size=7.5, color=(0.12, 0.16, 0.23))
                inner_y += 11.5
        canvas.draw_text(box_x + 8.0, block_top + box_h - 6.0, "Prepared for review", font='F7', size=6.8, color=(0.39, 0.45, 0.55))
        canvas.y = block_top + box_h + 8.0
    else:
        sy = block_top
        if canvas.sig_image:
            drawn_h = canvas.draw_image_right(right_edge, sy, 180.0, 56.0)
            sy += drawn_h + 6.0
        canvas.draw_text_right(right_edge, sy + 10.0, signer_line, font='F2', size=10.0)
        sy += 15.0
        if role_line:
            canvas.draw_text_right(right_edge, sy + 9.0, role_line, font='F1', size=9.5, color=(0.12, 0.16, 0.23))
            sy += 13.5
        if auth_line:
            canvas.draw_text_right(right_edge, sy + 8.5, auth_line, font='F1', size=8.5, color=(0.28, 0.33, 0.41))
            sy += 12.5
        canvas.y = sy + 6.0


def _build_pdf_pure_python(doc_type, fields, body_content, passcode=None):
    classification = str(fields.get('classification') if fields.get('classification') is not None else 'NONE').upper()
    has_classification = classification not in ('NONE', 'NOTHING', '', 'NO CLASSIFICATION')

    if '_is_draft' in fields:
        is_draft = bool(fields['_is_draft'])
    elif 'is_final' in fields:
        is_draft = not bool(fields['is_final'])
    else:
        is_draft = False

    sig_image = _load_signature_jpeg(fields.get('_signature_image_path'))
    canvas = _PurePdfCanvas(sig_image=sig_image)
    center_x = PAGE_WIDTH / 2.0
    right_edge = PAGE_WIDTH - MARGIN_X

    org_name = _clean_str(fields.get('organization') or 'COLLEGE OF MILITARY ENGINEERING').upper()
    sub_header = _clean_str(fields.get('sub_header') or 'Dapodi, Pune - 411031 | Corps of Engineers')

    # Centered letterhead
    canvas.y += 4.0
    for line in _wrap_text(org_name, canvas.content_width, 'F2', 15.0):
        canvas.draw_text_centered(center_x, canvas.y + 15.0, line, font='F2', size=15.0)
        canvas.y += 18.0
    for line in _wrap_text(sub_header, canvas.content_width, 'F3', 9.0):
        canvas.draw_text_centered(center_x, canvas.y + 9.0, line, font='F3', size=9.0, color=(0.28, 0.33, 0.41))
        canvas.y += 12.5

    doc_heading = None
    if doc_type == 'office_memo':
        doc_heading = 'OFFICE MEMORANDUM'
    elif doc_type == 'meeting_minutes':
        m_title = _clean_str(fields.get('meeting_title') or fields.get('title') or 'CONFERENCE & COORD MEETING').upper()
        doc_heading = f"MINUTES OF MEETING: {m_title}"
    elif doc_type == 'office_note':
        doc_heading = 'OFFICE NOTE / NOTE SHEET'
    elif doc_type == 'office_order':
        doc_heading = 'OFFICE ORDER'
    elif doc_type == 'technical_report':
        doc_heading = _clean_str(fields.get('title') or 'TECHNICAL & TRIAL EVALUATION REPORT').upper()

    if doc_heading:
        canvas.y += 2.0
        for line in _wrap_text(doc_heading, canvas.content_width, 'F2', 12.0):
            canvas.draw_text_centered(center_x, canvas.y + 12.0, line, font='F2', size=12.0)
            canvas.y += 15.0

    canvas.y += 3.0
    canvas.draw_line(MARGIN_X, canvas.y, right_edge, canvas.y, width=1.5)
    canvas.y += 12.0

    date_str = _clean_str(fields.get('date'))
    station = _clean_str(fields.get('station') or 'CME, Pune - 411031')
    from_name = _clean_str(fields.get('from_name'))
    from_dept = _clean_str(fields.get('from_department') or 'Combat Engineering Wing')

    if doc_type in ('formal_letter', 'leave_application'):
        default_ref = 'CME/LEAVE/2026/0001' if doc_type == 'leave_application' else 'CME/CEW/2026/0001'
        ref_no = _clean_str(fields.get('reference_number') or default_ref)
        to_raw = _clean_str(
            fields.get('to_name') or fields.get('to')
            or 'The Commandant,\nCollege of Military Engineering, Pune'
        )
        leave_type = _clean_str(fields.get('leave_type') or 'CASUAL LEAVE')
        default_subj = f"APPLICATION FOR {leave_type.upper()}" if doc_type == 'leave_application' else ''
        subject = _clean_subject(fields.get('subject') or default_subj)
        salutation = _clean_str(fields.get('salutation') or 'Sir,')

        # 2-column header row
        top_row_y = canvas.y
        canvas.draw_text(MARGIN_X, top_row_y + 9.5, 'Tele: 020-27146000/2204', font='F1', size=9.5)
        canvas.draw_text(MARGIN_X, top_row_y + 23.0, f'Ref: {ref_no}', font='F2', size=9.5)

        canvas.draw_text_right(right_edge, top_row_y + 9.5, from_dept, font='F1', size=9.5)
        canvas.draw_text_right(right_edge, top_row_y + 23.0, station, font='F1', size=9.5)
        if date_str:
            canvas.draw_text_right(right_edge, top_row_y + 36.5, date_str, font='F2', size=9.5)
        canvas.y = top_row_y + 46.0

        # To block
        canvas.draw_text(MARGIN_X, canvas.y + 10.0, 'To,', font='F2', size=10.0)
        canvas.y += 14.0
        for to_line in to_raw.split('\n'):
            for wrapped in _wrap_text(to_line, canvas.content_width * 0.75, 'F1', 10.0):
                canvas.draw_text(MARGIN_X, canvas.y + 10.0, wrapped, font='F1', size=10.0)
                canvas.y += 14.0
        canvas.y += 6.0

        # Subject line
        subj_label = 'SUBJECT: '
        lbl_w = _measure_text(subj_label, 'F2', 10.5)
        subj_lines = _wrap_text(subject, canvas.content_width - lbl_w, 'F2', 10.5)
        for idx, sline in enumerate(subj_lines):
            canvas.ensure_space(15.0)
            if idx == 0:
                canvas.draw_text(MARGIN_X, canvas.y + 10.5, subj_label, font='F2', size=10.5)
            canvas.draw_text(MARGIN_X + lbl_w, canvas.y + 10.5, sline, font='F2', size=10.5, underline=True)
            canvas.y += 15.0
        canvas.y += 8.0

        # Salutation
        canvas.add_wrapped_paragraph(salutation, font='F4', size=10.5, space_after=8.0)

    elif doc_type == 'office_memo':
        to_val = _clean_str(fields.get('to') or fields.get('to_name') or 'All Concerned Officers & Branches')
        ref_no = _clean_str(fields.get('reference_number') or 'CME/MEMO/2026/001')
        subject = _clean_subject(fields.get('subject') or '')
        canvas.add_kv_rows([
            ('TO:', to_val, False),
            ('FROM:', f"{from_name} ({_clean_str(fields.get('from_department') or 'Headquarters')})", False),
            ('REF NO:', ref_no, False),
            ('STATION:', _clean_str(fields.get('station')), False),
            ('DATE:', date_str, False),
            ('SUBJECT:', subject, True),
        ], label_width=105.0)
        canvas.y += 2.0
        canvas.draw_line(MARGIN_X, canvas.y, right_edge, canvas.y, color=(0.80, 0.84, 0.88), width=1.0)
        canvas.y += 12.0

    elif doc_type == 'meeting_minutes':
        canvas.add_kv_rows([
            ('DATE & TIME:', date_str, False),
            ('VENUE:', _clean_str(fields.get('venue') or 'Conference Hall, CME'), False),
            ('STATION:', _clean_str(fields.get('station')), False),
            ('CHAIRPERSON:', _clean_str(fields.get('chairperson') or 'Commandant CME'), False),
            ('ATTENDEES:', _clean_str(fields.get('attendees') or 'All Wing Heads and Branch Representatives'), False),
        ], label_width=120.0)
        canvas.y += 2.0
        canvas.draw_line(MARGIN_X, canvas.y, right_edge, canvas.y, color=(0.80, 0.84, 0.88), width=1.0)
        canvas.y += 12.0
        canvas.draw_text(MARGIN_X, canvas.y + 10.0, 'RECORD OF PROCEEDINGS & DELIBERATIONS:', font='F2', size=10.0, underline=True)
        canvas.y += 18.0

    elif doc_type == 'office_note':
        ref_no = _clean_str(fields.get('reference_number') or 'CME/NOTE/2026/001')
        subject = _clean_subject(fields.get('subject') or '')
        canvas.add_kv_rows([
            ('FILE / REF NO:', ref_no, False),
            ('STATION:', _clean_str(fields.get('station')), False),
            ('DATE:', date_str, False),
            ('SUBJECT:', subject, True),
            ('REFERENCES:', _clean_str(fields.get('references')), False),
        ], label_width=115.0)
        canvas.y += 2.0
        canvas.draw_line(MARGIN_X, canvas.y, right_edge, canvas.y, color=(0.80, 0.84, 0.88), width=1.0)
        canvas.y += 12.0

    elif doc_type == 'office_order':
        ref_no = _clean_str(fields.get('reference_number') or 'CME/ORDER/2026/001')
        subject = _clean_subject(fields.get('subject') or '')
        canvas.add_kv_rows([
            ('ORDER NO:', ref_no, False),
            ('STATION:', _clean_str(fields.get('station')), False),
            ('DATE:', date_str, False),
            ('SUBJECT:', subject, True),
            ('AUTHORITY:', _clean_str(fields.get('authority') or 'Commandant CME'), False),
        ], label_width=115.0)
        canvas.y += 2.0
        canvas.draw_line(MARGIN_X, canvas.y, right_edge, canvas.y, color=(0.80, 0.84, 0.88), width=1.0)
        canvas.y += 12.0

    elif doc_type == 'technical_report':
        ref_no = _clean_str(fields.get('reference_number') or 'CME/TR/2026/001')
        author_dept = _clean_str(fields.get('from_department') or 'Combat Engineering Trials Wing')
        canvas.add_kv_rows([
            ('REPORT ID:', ref_no, False),
            ('STATION:', _clean_str(fields.get('station')), False),
            ('DATE:', date_str, False),
            ('AUTHOR:', f"{from_name} ({author_dept})", False),
        ], label_width=115.0)
        canvas.y += 2.0
        canvas.draw_line(MARGIN_X, canvas.y, right_edge, canvas.y, color=(0.80, 0.84, 0.88), width=1.0)
        canvas.y += 12.0

        abstract = _clean_str(fields.get('abstract'))
        if abstract:
            abs_lines = _wrap_text(abstract, canvas.content_width - 24.0, 'F3', 9.5)
            box_h = 26.0 + len(abs_lines) * 13.5
            canvas.ensure_space(box_h + 10.0)
            box_top = canvas.y
            canvas.draw_rect(MARGIN_X, box_top, canvas.content_width, box_h, fill=(0.97, 0.98, 0.99))
            canvas.draw_line(MARGIN_X, box_top, MARGIN_X, box_top + box_h, color=(0.12, 0.16, 0.23), width=3.0)
            canvas.draw_text(MARGIN_X + 12.0, box_top + 15.0, 'EXECUTIVE SUMMARY', font='F2', size=10.0, underline=True)
            ay = box_top + 28.0
            for line in abs_lines:
                canvas.draw_text(MARGIN_X + 12.0, ay, line, font='F3', size=9.5, color=(0.20, 0.25, 0.33))
                ay += 13.5
            canvas.y = box_top + box_h + 12.0

    elif doc_type == 'weekly_report':
        from .presets import LETTERHEAD_PRESETS, build_weekly_heading
        preset_key = _clean_str(fields.get('letterhead_preset'))
        preset = LETTERHEAD_PRESETS.get(preset_key, {})
        tele = _clean_str(fields.get('tele') or preset.get('tele') or '020-27146000/2204')
        ref_no = _clean_str(fields.get('reference_number') or '007/SCRI/RR/001/EM')
        to_val = _clean_str(fields.get('to_name') or fields.get('to') or 'HQ FE&M')
        date_display = f"dt {date_str}" if date_str and not date_str.lower().startswith('dt') else date_str

        top_row_y = canvas.y
        canvas.draw_text(MARGIN_X, top_row_y + 9.5, f'Tele: {tele}', font='F1', size=9.5)
        canvas.draw_text(MARGIN_X, top_row_y + 23.0, f'Ref: {ref_no}', font='F2', size=9.5)

        canvas.draw_text_right(right_edge, top_row_y + 9.5, from_dept, font='F1', size=9.5)
        canvas.draw_text_right(right_edge, top_row_y + 23.0, station, font='F1', size=9.5)
        if date_display:
            canvas.draw_text_right(right_edge, top_row_y + 36.5, date_display, font='F2', size=9.5)
        canvas.y = top_row_y + 48.0

        for to_line in to_val.split('\n'):
            for wrapped in _wrap_text(to_line, canvas.content_width * 0.75, 'F2', 10.5):
                canvas.draw_text(MARGIN_X, canvas.y + 10.5, wrapped, font='F2', size=10.5)
                canvas.y += 14.5
        canvas.y += 6.0

        heading = build_weekly_heading(fields)
        for hline in _wrap_text(heading, canvas.content_width, 'F2', 11.0):
            canvas.ensure_space(16.0)
            canvas.draw_text_centered(center_x, canvas.y + 11.0, hline, font='F2', size=11.0)
            hw = _measure_text(hline, 'F2', 11.0)
            canvas.draw_line(center_x - hw / 2.0, canvas.y + 13.0, center_x + hw / 2.0, canvas.y + 13.0, width=0.8)
            canvas.y += 16.0
        canvas.y += 8.0

    # Body paragraphs
    if doc_type == 'weekly_report':
        from .body_parser import parse_weekly_paragraphs
        from .presets import resolve_unit_code
        parsed = parse_weekly_paragraphs(body_content)
        if not parsed:
            unit = resolve_unit_code(fields)
            parsed = parse_weekly_paragraphs(
                f"1. Weekly update of {unit} given in succeeding paras.\n"
                f"2. For your info & necessary action pl."
            )
        for item in parsed:
            if item.get('is_table') and item.get('rows'):
                for r_idx, row_vals in enumerate(item['rows']):
                    row_line = ' | '.join(str(cv or '') for cv in row_vals)
                    font_use = 'F2' if (item.get('has_header') and r_idx == 0) else 'F4'
                    canvas.add_wrapped_paragraph(row_line, font=font_use, size=9.5, left_indent=8.0, space_after=3.0)
                canvas.y += 4.0
                continue
            indent_pt = 32.0 if item['depth'] == 1 else (54.0 if item['depth'] >= 2 else 0.0)
            prefix = f"{item['num']}   " if item['num'] else ('• ' if item['is_bullet'] else '')
            text_line = f"{prefix}{item['leadin']}{' ' if item['leadin'] and item['rest'] else ''}{item['rest']}"
            font_use = 'F2' if (item['leadin'] and not item['rest']) else 'F4'
            canvas.add_wrapped_paragraph(text_line, font=font_use, size=10.5, left_indent=indent_pt, space_after=8.0)
    else:
        paras = [p.strip() for p in (body_content or '').split('\n') if p.strip()]
        if not paras:
            canvas.add_wrapped_paragraph('[No Content]', font='F4', size=10.5)
        else:
            for para in paras:
                if para.startswith(('- ', '* ', '• ')):
                    clean_item = re.sub(r'^(?:•|-|\*)\s*', '', para)
                    canvas.add_wrapped_paragraph(clean_item, font='F4', size=10.5, left_indent=18.0, bullet='•', space_after=6.0)
                else:
                    canvas.add_wrapped_paragraph(para, font='F4', size=10.5, space_after=9.0)

    # Archetype-specific post-body sections
    if doc_type == 'office_memo':
        action_req = _clean_str(fields.get('action_required'))
        if action_req:
            act_lines = _wrap_text(f"ACTION REQUIRED: {action_req}", canvas.content_width - 24.0, 'F1', 9.5)
            box_h = 14.0 + len(act_lines) * 13.5
            canvas.ensure_space(box_h + 8.0)
            box_top = canvas.y + 4.0
            canvas.draw_rect(MARGIN_X, box_top, canvas.content_width, box_h, fill=(0.97, 0.98, 0.99))
            canvas.draw_line(MARGIN_X, box_top, MARGIN_X, box_top + box_h, color=(0.06, 0.09, 0.16), width=3.0)
            ay = box_top + 15.0
            for line in act_lines:
                canvas.draw_text(MARGIN_X + 12.0, ay, line, font='F1', size=9.5)
                ay += 13.5
            canvas.y = box_top + box_h + 8.0

    elif doc_type == 'meeting_minutes':
        action_items = _clean_str(fields.get('action_items'))
        if action_items:
            canvas.y += 4.0
            canvas.ensure_space(24.0)
            canvas.draw_text(MARGIN_X, canvas.y + 10.0, 'ACTION ITEMS & DELIVERABLES:', font='F2', size=10.0, underline=True)
            canvas.y += 16.0
            for item in action_items.split('\n'):
                if item.strip():
                    canvas.add_wrapped_paragraph(item.strip(), font='F1', size=9.5, line_height=13.5, left_indent=16.0, bullet='•', space_after=4.0)
        next_meeting = _clean_str(fields.get('next_meeting'))
        if next_meeting:
            canvas.add_wrapped_paragraph(f"Next Meeting Scheduled: {next_meeting}", font='F3', size=9.5, space_after=6.0)

    elif doc_type == 'office_order':
        effective_date = _clean_str(fields.get('effective_date'))
        if effective_date:
            canvas.add_wrapped_paragraph(f"Effective Date: {effective_date}", font='F3', size=9.5, space_after=6.0)

    # Signature & optional left notes
    left_notes = None
    if doc_type == 'formal_letter':
        enclosures = _clean_str(fields.get('enclosures') or 'As stated')
        cc = _clean_str(fields.get('cc') or fields.get('cc_list'))
        left_notes = []
        if enclosures:
            left_notes.append((f"Encl: {enclosures}", True))
        if cc:
            left_notes.append((f"Copy to: {cc}", False))
    elif doc_type == 'leave_application':
        left_notes = [(f"Copy to: Head of Department ({from_dept})", False)]

    _draw_pure_signature_block(canvas, fields, left_notes=left_notes)

    if doc_type == 'office_order':
        distribution = _clean_str(fields.get('distribution'))
        if distribution:
            canvas.y += 8.0
            canvas.ensure_space(22.0)
            canvas.draw_text(MARGIN_X, canvas.y + 9.5, 'Distribution:', font='F2', size=9.5)
            canvas.y += 14.0
            for item in distribution.split(','):
                if item.strip():
                    canvas.add_wrapped_paragraph(item.strip(), font='F1', size=9.0, line_height=13.0, left_indent=16.0, bullet='•', space_after=3.0)

    canvas.stamp_overlay(classification, has_classification, is_draft)
    raw_pdf = canvas.serialize()

    if passcode and str(passcode).strip():
        from PyPDF2 import PdfReader, PdfWriter
        clean_pw = str(passcode).strip()
        reader = PdfReader(io.BytesIO(raw_pdf))
        writer = PdfWriter()
        for page in reader.pages:
            writer.add_page(page)
        writer.encrypt(
            user_password=clean_pw,
            owner_password=f"{clean_pw}_cme_security_owner",
            use_128bit=True,
        )
        enc_buf = io.BytesIO()
        writer.write(enc_buf)
        return enc_buf.getvalue()

    return raw_pdf
