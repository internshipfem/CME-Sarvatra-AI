import os
"""
Orchestrator — coordinates the full document creation flow.
detect → collect fields → generate content → build DOCX → save to DB
"""

import json
import logging
import re
from datetime import datetime

from django.core.files.base import ContentFile

from ..models import GeneratedDocument
from ..field_suggestions import resolve_fields_against_suggestions
from .keyword_detector import detect_document_type, DOCUMENT_TYPE_LABELS
from .field_extractor import (
    auto_fill_sender,
    extract_fields_from_message,
    parse_natural_prompt_to_fields,
    check_missing_fields,
    get_required_fields,
    get_optional_fields,
)
from .content_generator import generate_content, revise_content
from ..document_engine.docx_builder import build_document

logger = logging.getLogger(__name__)


PLACEHOLDER_TITLES = {
    'untitled', 'untitled document', 'official matter', 'official document', 'no content',
}


def _clean_title_candidate(text, max_len=80):
    if not text:
        return ''
    cleaned = re.sub(r'[#*_`]+', '', str(text)).strip()
    cleaned = re.sub(r'\s+', ' ', cleaned).strip(' .:-–—"\'')
    if not cleaned or cleaned.lower() in PLACEHOLDER_TITLES:
        return ''
    if len(cleaned) > max_len:
        truncated = cleaned[:max_len].rsplit(' ', 1)[0].strip(' .:-–—')
        return truncated or cleaned[:max_len]
    return cleaned


def suggest_document_title(doc_type, fields, generated_text=''):
    """Derive a meaningful document title from fields or generated content."""
    fields = fields or {}
    if doc_type == 'weekly_report':
        from ..document_engine.presets import build_weekly_heading
        return build_weekly_heading(fields)
    for key in ('subject', 'meeting_title', 'title'):
        cand = _clean_title_candidate(fields.get(key))
        if cand:
            return cand

    type_label = DOCUMENT_TYPE_LABELS.get(doc_type, (doc_type or 'Document').replace('_', ' ').title())
    generic_headings = {type_label.lower(), 'technical report', 'formal letter', 'office memorandum',
                        'office memo', 'office note', 'office order', 'minutes of meeting', 'leave application'}

    if generated_text:
        for line in generated_text.splitlines():
            stripped = re.sub(r'^[#>\-\*\s]+', '', line).strip()
            if not stripped:
                continue
            m = re.match(r'^(?:\*\*)?(?:title|subject)\s*:\*?\*?\s*(.+)$', stripped, flags=re.IGNORECASE)
            if m:
                cand = _clean_title_candidate(m.group(1))
                if cand and cand.lower() not in generic_headings:
                    return cand

        for line in generated_text.splitlines():
            stripped = re.sub(r'^[#>\-\*\s]+', '', line).strip()
            if not stripped:
                continue
            if re.match(r'^(?:\*\*)?(?:author|date|from|to|ref|reference)\s*:', stripped, flags=re.IGNORECASE):
                continue
            cand = _clean_title_candidate(stripped, max_len=70)
            if cand and cand.lower() not in generic_headings:
                return cand

    ref_no = _clean_title_candidate(fields.get('reference_number'), max_len=30)
    if ref_no:
        return f"{type_label} ({ref_no})"
    return f"{type_label} ({format_date_military()})"


def suggest_document_filename(title='', doc_type='', fields=None, generated_content='', ext='pdf'):
    """Build a filesystem-safe suggested filename with extension."""
    fields = fields or {}
    resolved = _clean_title_candidate(title, max_len=60)
    if not resolved:
        resolved = suggest_document_title(doc_type, fields, generated_content)
    safe = re.sub(r'[^A-Za-z0-9_\-\s]+', '', resolved)
    safe = re.sub(r'[\s]+', '_', safe).strip('_-.')[:55]
    if not safe:
        safe = re.sub(r'[^A-Za-z0-9_\-]+', '_', doc_type or 'Document').strip('_') or 'Document'
    clean_ext = ext.lstrip('.').lower() or 'pdf'
    return f"{safe}.{clean_ext}"


def clean_subject(raw_subject):
    """Sanitize subject field by removing accidental copy-pasted 'Key Points:' or 'Subject:' labels."""
    if not raw_subject:
        return 'Official Matter'
    s = re.sub(r'(?i)\bkey\s+points\s*:?', '', raw_subject)
    s = re.sub(r'(?i)^subject\s*:?', '', s)
    s = s.strip(' \t\n\r:;,-')
    return s or 'Official Matter'


def increment_reference_number(ref_str):
    """Increment the last integer segment in a reference number while preserving zero-padding."""
    raw = str(ref_str or '').strip()
    if not raw:
        return ''
    matches = list(re.finditer(r'\d+', raw))
    if not matches:
        return raw
    # Prefer the numeric segment inside /.../ or at the end (e.g. 007/SCRI/RR/136/EM -> 136)
    target = matches[-1]
    if len(matches) > 1 and target.end() == len(raw):
        pass
    elif len(matches) >= 2:
        # Pick the last segment of >=2 digits if available (skips leading 007 when trailing is /EM)
        multi_digit = [m for m in matches if len(m.group(0)) >= 2]
        if multi_digit:
            target = multi_digit[-1]
    num_str = target.group(0)
    next_val = str(int(num_str) + 1).zfill(len(num_str))
    return raw[:target.start()] + next_val + raw[target.end():]


def generate_reference_number(doc_type, department='', user=None):
    """Auto-generate reference number, incrementing the user's previous ref for this doc_type if present."""
    if user is not None:
        prev_doc = (
            GeneratedDocument.objects
            .filter(user=user, document_type=doc_type)
            .order_by('-created_at')
            .first()
        )
        if prev_doc and prev_doc.fields_json:
            try:
                prev_fields = json.loads(prev_doc.fields_json)
            except Exception:
                prev_fields = {}
            prev_ref = str(prev_fields.get('reference_number') or '').strip()
            if prev_ref:
                return increment_reference_number(prev_ref)

    clean_dept = re.sub(r'[^A-Za-z0-9]', '', department)[:4].upper() or 'GEN'
    year = datetime.now().year
    count = GeneratedDocument.objects.filter(
        document_type=doc_type,
        created_at__year=year,
    ).count() + 1
    return f"CME/{clean_dept}/{year}/{count:04d}"


def format_date_military():
    """Military date format. No LLM."""
    return datetime.now().strftime("%d %b %Y")


def start_document_session(user, doc_type, initial_message=''):
    """
    Start a document creation session.
    Returns a session dict with auto-filled fields and what's still needed.
    """
    sender_info = auto_fill_sender(user)
    ref_number = generate_reference_number(doc_type, sender_info.get('from_department', ''), user=user)
    date_str = format_date_military()

    collected = {
        'from_name': sender_info['from_name'],
        'from_employee_id': sender_info['from_employee_id'],
        'from_department': sender_info['from_department'],
        'reference_number': ref_number,
        'date': date_str,
    }
    if sender_info.get('default_letterhead'):
        collected['letterhead_preset'] = sender_info['default_letterhead']
    if sender_info.get('default_tele'):
        collected['tele'] = sender_info['default_tele']

    last_weekly_to_date = ''
    if doc_type == 'weekly_report':
        from ..document_engine.presets import compute_reporting_period_dates, LETTERHEAD_PRESETS
        prev_weekly = (
            GeneratedDocument.objects
            .filter(user=user, document_type='weekly_report')
            .order_by('-created_at')
            .first()
        )
        if prev_weekly and prev_weekly.fields_json:
            try:
                prev_w_fields = json.loads(prev_weekly.fields_json)
                last_weekly_to_date = str(prev_w_fields.get('to_date') or '').strip()
            except Exception:
                last_weekly_to_date = ''

        from_dt, to_dt = compute_reporting_period_dates(ref_date=date_str)
        collected['reporting_period'] = 'Current Week (Last 7 Days)'
        collected['from_date'] = from_dt
        collected['to_date'] = to_dt
        collected['to_name'] = sender_info.get('default_weekly_to') or 'HQ FE&M'
        lh_preset = LETTERHEAD_PRESETS.get(collected.get('letterhead_preset', ''), {})
        collected['unit_code'] = sender_info.get('default_unit_code') or lh_preset.get('unit_code') or 'SCRI'
        if not collected.get('tele') and lh_preset.get('tele'):
            collected['tele'] = lh_preset['tele']
        collected['closing_note'] = 'For your info & necessary action pl.'

    if initial_message:
        extracted = extract_fields_from_message(initial_message, doc_type)
        if 'subject' in extracted:
            extracted['subject'] = clean_subject(extracted['subject'])
        collected.update(extracted)

    missing = check_missing_fields(doc_type, collected)

    return {
        'doc_type': doc_type,
        'doc_type_label': DOCUMENT_TYPE_LABELS.get(doc_type, doc_type),
        'collected_fields': collected,
        'missing_fields': [
            {'name': name, 'label': info['label'], 'prompt': info['prompt']}
            for name, info in missing
        ],
        'auto_filled': {
            'from_name': sender_info['from_name'],
            'date': date_str,
            'reference_number': ref_number,
            'last_weekly_to_date': last_weekly_to_date,
        },
        'ready': len(missing) == 0,
    }


def process_field_response(session_data, field_values):
    """Process user's field responses and update the session."""
    collected = session_data.get('collected_fields', {})
    if 'subject' in field_values:
        field_values['subject'] = clean_subject(field_values['subject'])
    collected.update(field_values)

    doc_type = session_data['doc_type']
    missing = check_missing_fields(doc_type, collected)

    session_data['collected_fields'] = collected
    session_data['missing_fields'] = [
        {'name': name, 'label': info['label'], 'prompt': info['prompt']}
        for name, info in missing
    ]
    session_data['ready'] = len(missing) == 0

    return session_data


def create_document(user, session_data, model_name=None, conversation=None):
    """
    Full document creation: LLM generates content → python-docx builds DOCX → saves to DB.
    """
    doc_type = session_data['doc_type']
    fields = dict(session_data.get('collected_fields') or {})

    # If user supplied a standalone natural-language prompt/instruction (or pasted free-form text
    # into Directives while recipient/subject are empty), extract structured fields safely.
    prompt_instruction = (session_data.get('prompt_instruction') or fields.get('prompt_instruction') or '').strip()
    if not prompt_instruction and doc_type != 'weekly_report':
        raw_directives = (fields.get('key_points') or fields.get('agenda_items') or '').strip()
        subj_key_probe = 'meeting_title' if doc_type == 'meeting_minutes' else ('title' if doc_type == 'technical_report' else 'subject')
        if raw_directives and not str(fields.get(subj_key_probe) or '').strip():
            prompt_instruction = raw_directives

    if prompt_instruction:
        parsed_fields = parse_natural_prompt_to_fields(prompt_instruction, doc_type, existing_fields=fields)
        for k, v in parsed_fields.items():
            if k == 'classification' and fields.get('classification') in (None, '', 'NONE'):
                fields['classification'] = v
            elif k == 'date' and v and not session_data.get('date_explicitly_set'):
                fields['date'] = v
            elif k == '_subject_needs_ai_polish':
                fields['_subject_needs_ai_polish'] = True
            elif not str(fields.get(k) or '').strip():
                fields[k] = v
        fields['prompt_instruction'] = prompt_instruction

    # Smartly resolve abbreviations / short roles (e.g. 'to hod', 'cc qm') against this
    # user's profile dropdowns + prompt/subject context.
    context_text = ' '.join(
        str(fields.get(k) or '')
        for k in ('prompt_instruction', 'subject', 'title', 'meeting_title', 'key_points', 'agenda_items')
    ).strip()
    fields = resolve_fields_against_suggestions(user, doc_type, fields, prompt_text=context_text)

    # Clean subject
    if 'subject' in fields:
        fields['subject'] = clean_subject(fields['subject'])

    # Step 0: Resolve digital signature asset image
    fields.pop('_signature_image_path', None)
    sig_asset_id = fields.get('_signature_asset_id')
    sig_asset = None
    if sig_asset_id and sig_asset_id != 'none':
        try:
            from ..models import SignatureAsset
            sig_asset = SignatureAsset.objects.get(id=sig_asset_id, user=user)
            if sig_asset.image and os.path.exists(sig_asset.image.path):
                fields['_signature_image_path'] = sig_asset.image.path
        except Exception:
            pass
    elif not fields.get('_no_signature'):
        try:
            from ..models import SignatureAsset
            sig_asset = SignatureAsset.objects.filter(user=user, is_default=True).first()
            if sig_asset and sig_asset.image and os.path.exists(sig_asset.image.path):
                fields['_signature_image_path'] = sig_asset.image.path
        except Exception:
            pass

    # Step 1: Generate content via LLM (or smart military naturalizer fallback)
    result = generate_content(doc_type, fields, model_name=model_name)
    generated_text = result['content']

    ai_subject = (result.get('suggested_subject') or '').strip()
    if ai_subject and fields.get('_subject_needs_ai_polish'):
        subj_target_key = 'meeting_title' if doc_type == 'meeting_minutes' else ('title' if doc_type == 'technical_report' else 'subject')
        fields[subj_target_key] = ai_subject
        if subj_target_key != 'subject':
            fields['subject'] = ai_subject

    fields.pop('_subject_needs_ai_polish', None)

    # Step 2: Build DOCX file
    persist_fields = {k: v for k, v in fields.items() if k != 'prompt_instruction'}
    docx_bytes = build_document(doc_type, persist_fields, generated_text)

    # Step 3: Save to database
    title = suggest_document_title(doc_type, persist_fields, generated_text)
    filename = f"{doc_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"

    doc = GeneratedDocument.objects.create(
        user=user,
        conversation=conversation,
        document_type=doc_type,
        title=title,
        fields_json=json.dumps(persist_fields, default=str),
        generated_content=generated_text,
        model_used=result['model'],
        generation_time=result['generation_time'],
        file_size=len(docx_bytes),
        signature_asset=sig_asset,
        is_final=True,
    )
    doc.file.save(filename, ContentFile(docx_bytes), save=True)

    safe_fields = {k: v for k, v in fields.items() if not str(k).startswith('_') and k != 'prompt_instruction'}

    return {
        'document_id': str(doc.id),
        'title': title,
        'doc_type': doc_type,
        'doc_type_label': DOCUMENT_TYPE_LABELS.get(doc_type, doc_type),
        'generated_content': generated_text,
        'fields': safe_fields,
        'model_used': result['model'],
        'generation_time': result['generation_time'],
        'file_size': doc.format_size(),
        'filename': filename,
        'version': doc.version,
        'is_locked': doc.is_locked,
        'lock_hint': doc.lock_hint,
        'encrypt_export': doc.encrypt_export,
        'is_final': doc.is_final,
        'download_url': f"/api/documents/{doc.id}/download/",
        'pdf_download_url': f"/api/documents/{doc.id}/pdf/",
        'suggested_pdf_filename': suggest_document_filename(title, doc_type, fields, generated_text, ext='pdf'),
    }



STATION_EDIT = re.compile(
    r'\b(?:change|set|update)\s+(?:the\s+)?station\s+to\s+'
    r'(?P<station>.+?)(?=\s+and\s+(?:keep|leave|change|set|update)\b|[.;]?$)',
    re.IGNORECASE,
)


def _extract_parameter_updates(instruction, fields):
    """
    Detect parameter modifications from user revision prompt
    (e.g., date, letterhead, wing, subject, recipient, classification).
    """
    updated = dict(fields)
    inst_lower = instruction.lower()
    station_edit = STATION_EDIT.search(instruction)
    if station_edit:
        updated['station'] = station_edit.group('station').strip(' ,')

    # 1. Date update: e.g. "change date to 20 Nov 2026", "date 15/12/2026"
    date_match = re.search(
        r'(?:change|update|set|make)\s+(?:the\s+)?date\s+(?:to\s+)?([0-9]{1,2}\s+[A-Za-z]{3,9}\s+[0-9]{4}|[0-9]{1,2}[/-][0-9]{1,2}[/-][0-9]{2,4})',
        inst_lower
    )
    if date_match:
        updated['date'] = date_match.group(1).title()

    # 2. Letterhead / Formation update
    from ..document_engine.presets import LETTERHEAD_PRESETS
    matched_lh = False
    for preset_key, preset_data in LETTERHEAD_PRESETS.items():
        if any(k in inst_lower for k in preset_data.get('keywords', [])):
            updated['letterhead_preset'] = preset_key
            updated['organization'] = preset_data['org']
            updated['sub_header'] = preset_data['sub']
            updated['from_department'] = preset_data['dept']
            matched_lh = True
            break
    if not matched_lh:
        lh_match = re.search(r'(?:change|set|update)\s+(?:the\s+)?letterhead\s+(?:to\s+)?(.+)', instruction, flags=re.IGNORECASE)
        if lh_match:
            custom_lh = lh_match.group(1).strip().rstrip('.')
            updated['letterhead_preset'] = 'custom'
            updated['organization'] = custom_lh.upper()

    # 3. Subject update – stop capture at comma, semicolon, or ' and <verb>'
    subj_match = re.search(r'(?:change|update|set)\s+(?:the\s+)?subject\s+(?:to\s+)?([^,;]+?)(?:\s+and\s+(?:change|update|set)\b|[,;]|$)', instruction, flags=re.IGNORECASE)
    if subj_match:
        new_sub = subj_match.group(1).strip().rstrip('.')
        if new_sub:
            updated['subject'] = clean_subject(new_sub)

    # 4. Recipient update – require explicit 'recipient' or 'addressee' keyword to avoid
    #    false-positives from 'change to <classification>' / 'change to landscape' etc.
    recip_match = re.search(r'(?:change|update|set)\s+(?:the\s+)?(?:recipient|addressee|to_name|to name)\s+(?:to\s+)?(.+)', instruction, flags=re.IGNORECASE)
    if recip_match:
        new_recip = recip_match.group(1).strip().rstrip('.')
        # Guard: reject if the value is a classification keyword
        _cls_words = {'secret', 'confidential', 'restricted', 'unclassified'}
        if new_recip.lower() not in _cls_words:
            updated['to_name'] = new_recip
            updated['to'] = new_recip

    # 5. Classification update
    if 'secret' in inst_lower:
        updated['classification'] = 'SECRET'
    elif 'confidential' in inst_lower:
        updated['classification'] = 'CONFIDENTIAL'
    elif 'restricted' in inst_lower:
        updated['classification'] = 'RESTRICTED'
    elif 'unclassified' in inst_lower:
        updated['classification'] = 'UNCLASSIFIED'

    return updated

def revise_document(document_id, revision_instruction, user, restore_previous=False):
    """Revise an existing document via user instruction, or retry fresh if instruction is empty."""
    original = GeneratedDocument.objects.get(id=document_id, user=user)
    source = original.previous_version if restore_previous else original
    try:
        original_fields = json.loads(source.fields_json) if source.fields_json else {}
    except Exception:
        original_fields = {}

    revision_instruction = (revision_instruction or '').strip()

    station_edit = STATION_EDIT.match(revision_instruction)
    station_only = station_edit and re.fullmatch(
        r'(?:\s+and\s+(?:keep|leave)\s+(?:the\s+)?(?:subject|date)'
        r'(?:\s+and\s+(?:the\s+)?(?:subject|date))?(?:\s+unchanged)?)?[.!;]?',
        revision_instruction[station_edit.end():], re.IGNORECASE,
    )
    if restore_previous:
        result = {'content': source.generated_content, 'model': source.model_used, 'generation_time': 0}
    elif station_only:
        original_fields['station'] = station_edit.group('station').strip(' ,')
        result = {'content': original.generated_content, 'model': original.model_used, 'generation_time': 0}
    elif revision_instruction:
        # Dynamically update metadata parameters from user query (date, letterhead, subject, etc.)
        prev_snapshot = dict(original_fields)
        original_fields = _extract_parameter_updates(revision_instruction, original_fields)
        changed_keys = {
            k for k, v in original_fields.items()
            if prev_snapshot.get(k) != v
        }
        if changed_keys:
            original_fields = resolve_fields_against_suggestions(
                user,
                original.document_type,
                original_fields,
                prompt_text=revision_instruction,
                target_keys=changed_keys,
            )
        # LLM revision call applying user's modification instructions
        result = revise_content(
            original.generated_content,
            revision_instruction,
            model_name=original.model_used,
        )
    else:
        # Fresh retry generation with the same fields
        result = generate_content(
            original.document_type,
            original_fields,
            model_name=original.model_used,
        )

    new_text = result['content']
    docx_bytes = build_document(original.document_type, original_fields, new_text)

    filename = f"{original.document_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_v{original.version + 1}.docx"
    revised_title = suggest_document_title(original.document_type, original_fields, new_text)

    doc = GeneratedDocument.objects.create(
        user=user,
        conversation=original.conversation,
        document_type=original.document_type,
        title=revised_title,
        fields_json=json.dumps(original_fields),
        generated_content=new_text,
        model_used=result['model'],
        generation_time=result['generation_time'],
        file_size=len(docx_bytes),
        version=original.version + 1,
        previous_version=original,
        is_locked=original.is_locked,
        pin_hash=original.pin_hash,
        lock_hint=original.lock_hint,
        encrypt_export=original.encrypt_export,
        is_final=original.is_final,
        signature_asset=original.signature_asset,
    )
    doc.file.save(filename, ContentFile(docx_bytes), save=True)

    return {
        'document_id': str(doc.id),
        'title': doc.title,
        'doc_type': doc.document_type,
        'doc_type_label': DOCUMENT_TYPE_LABELS.get(doc.document_type, doc.document_type),
        'generated_content': new_text,
        'fields': original_fields,
        'model_used': result['model'],
        'generation_time': result['generation_time'],
        'file_size': doc.format_size(),
        'filename': filename,
        'version': doc.version,
        'previous_version_id': str(original.id),
        'is_locked': doc.is_locked,
        'lock_hint': doc.lock_hint,
        'encrypt_export': doc.encrypt_export,
        'is_final': doc.is_final,
        'download_url': f"/api/documents/{doc.id}/download/",
        'pdf_download_url': f"/api/documents/{doc.id}/pdf/",
        'suggested_pdf_filename': suggest_document_filename(doc.title, doc.document_type, original_fields, new_text, ext='pdf'),
    }
