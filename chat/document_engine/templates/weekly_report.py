"""
Weekly Report (Weekly Update for Commander) Template — Doctrinal CME / SCRI Standard.
"""

from docx.shared import Pt, Inches
from ..styles import (
    FONT_NAME, FONT_NAME_BODY, FONT_SIZE_BODY,
    COLOR_BLACK, ALIGN_LEFT, ALIGN_CENTER, ALIGN_JUSTIFY,
)
from ..presets import build_weekly_heading, resolve_unit_code, LETTERHEAD_PRESETS
from ..body_parser import parse_weekly_paragraphs
from .base_template import (
    create_base_document,
    add_classification_stamp,
    add_header_block,
    add_military_meta_table,
    add_authority_signature_block,
)


def build_weekly_report(fields, body_content):
    """Build a Weekly Update / Weekly Report DOCX matching CME & SCRI conventions."""
    fields = fields or {}
    doc = create_base_document()

    classification = fields.get('classification') if fields.get('classification') is not None else 'NONE'
    preset_key = str(fields.get('letterhead_preset') or '').strip()
    preset = LETTERHEAD_PRESETS.get(preset_key, {})

    ref_no = fields.get('reference_number') or '007/SCRI/RR/001/EM'
    date_str = fields.get('date') or ''
    to_name = fields.get('to_name') or fields.get('to') or 'HQ FE&M'
    from_name = fields.get('from_name') or ''
    from_rank = fields.get('from_rank') or ''
    from_appointment = fields.get('from_appointment') or ''
    from_authority = fields.get('from_authority') or ''
    from_dept = fields.get('from_department') or preset.get('dept') or 'Combat Engineering Wing'
    station = fields.get('station') or 'CME, Pune - 411031'
    signature_style = fields.get('signature_style') or 'military'
    tele = str(fields.get('tele') or preset.get('tele') or '020-27146000/2204').strip()

    # 1. Top Classification Stamp
    add_classification_stamp(doc, classification, is_top=True)

    # 2. CME Letterhead / Formation Header
    add_header_block(
        doc,
        organization=fields.get('organization') or preset.get('org'),
        sub_header=fields.get('sub_header') or preset.get('sub'),
    )

    # 3. Military Metadata Table (update Tele cell if custom tele provided)
    meta_table = add_military_meta_table(
        doc,
        ref_no=ref_no,
        date_str=f"dt {date_str}" if date_str and not str(date_str).lower().startswith('dt') else date_str,
        dept=from_dept,
        station=station,
    )
    if tele and meta_table.cell(0, 0).paragraphs and meta_table.cell(0, 0).paragraphs[0].runs:
        meta_table.cell(0, 0).paragraphs[0].runs[0].text = f"Tele: {tele}\n"

    # 4. Addressee Block (e.g. HQ FE&M)
    p_to = doc.add_paragraph()
    p_to.paragraph_format.space_before = Pt(8)
    p_to.paragraph_format.space_after = Pt(4)
    p_to.paragraph_format.line_spacing = Pt(13)
    r_to_val = p_to.add_run(to_name)
    r_to_val.font.name = FONT_NAME
    r_to_val.font.size = Pt(10.5)
    r_to_val.font.bold = True
    r_to_val.font.color.rgb = COLOR_BLACK

    # 5. Centered Bold Report Title: WEEKLY UPDATE <UNIT>: FROM <FROM> TO <TO>
    heading = build_weekly_heading(fields)
    p_head = doc.add_paragraph()
    p_head.alignment = ALIGN_CENTER
    p_head.paragraph_format.space_before = Pt(8)
    p_head.paragraph_format.space_after = Pt(10)
    r_head = p_head.add_run(heading)
    r_head.font.name = FONT_NAME
    r_head.font.size = Pt(11)
    r_head.font.bold = True
    r_head.font.underline = True
    r_head.font.color.rgb = COLOR_BLACK

    # 6. Hierarchical Numbered Paragraphs with Bold Lead-in Titles
    parsed_items = parse_weekly_paragraphs(body_content)
    if not parsed_items:
        unit = resolve_unit_code(fields)
        parsed_items = parse_weekly_paragraphs(
            f"1. Weekly update of {unit} given in succeeding paras.\n"
            f"2. For your info & necessary action pl."
        )

    for item in parsed_items:
        if item.get('is_table') and item.get('rows'):
            rows_data = item['rows']
            table = doc.add_table(rows=len(rows_data), cols=len(rows_data[0]))
            table.style = 'Table Grid'
            for r_idx, row_vals in enumerate(rows_data):
                is_hdr = bool(item.get('has_header') and r_idx == 0)
                for c_idx, cell_val in enumerate(row_vals):
                    cell = table.cell(r_idx, c_idx)
                    cell.text = ''
                    cp = cell.paragraphs[0]
                    cp.paragraph_format.space_before = Pt(2)
                    cp.paragraph_format.space_after = Pt(2)
                    run = cp.add_run(str(cell_val or ''))
                    run.font.name = FONT_NAME if is_hdr else FONT_NAME_BODY
                    run.font.size = Pt(9.5)
                    run.font.bold = is_hdr
                    run.font.color.rgb = COLOR_BLACK
            spacer = doc.add_paragraph()
            spacer.paragraph_format.space_before = Pt(0)
            spacer.paragraph_format.space_after = Pt(4)
            continue

        p = doc.add_paragraph()
        p.alignment = ALIGN_JUSTIFY
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(7)
        p.paragraph_format.line_spacing = Pt(15)
        if item['depth'] == 1:
            p.paragraph_format.left_indent = Inches(0.45)
        elif item['depth'] >= 2:
            p.paragraph_format.left_indent = Inches(0.75)

        if item['num']:
            r_num = p.add_run(f"{item['num']}   ")
            r_num.font.name = FONT_NAME
            r_num.font.size = FONT_SIZE_BODY
            r_num.font.bold = bool(item['leadin'] and not item['rest'])
            r_num.font.color.rgb = COLOR_BLACK
        elif item['is_bullet']:
            r_bul = p.add_run("• ")
            r_bul.font.name = FONT_NAME
            r_bul.font.size = FONT_SIZE_BODY
            r_bul.font.color.rgb = COLOR_BLACK

        if item['leadin']:
            r_lead = p.add_run(item['leadin'] + (' ' if item['rest'] else ''))
            r_lead.font.name = FONT_NAME
            r_lead.font.size = FONT_SIZE_BODY
            r_lead.font.bold = True
            r_lead.font.color.rgb = COLOR_BLACK

        if item['rest']:
            r_rest = p.add_run(item['rest'])
            r_rest.font.name = FONT_NAME_BODY
            r_rest.font.size = FONT_SIZE_BODY
            r_rest.font.color.rgb = COLOR_BLACK

    # 7. Signature Block
    add_authority_signature_block(
        doc,
        from_name=from_name,
        designation="Issuing Authority",
        dept=from_dept,
        from_rank=from_rank,
        from_appointment=from_appointment,
        from_authority=from_authority,
        date_str=date_str,
        signature_style=signature_style,
        signature_image_path=fields.get('_signature_image_path'),
    )

    # 8. Bottom Classification Stamp
    add_classification_stamp(doc, classification, is_top=False)

    return doc
