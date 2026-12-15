"""
Field extraction from user messages — regex, NOT LLM.
Also handles auto-filling sender info from user profile.
"""

import re


# Required fields per document type
REQUIRED_FIELDS = {
    'formal_letter': {
        'to_name': {'label': 'To (Name & Designation)', 'prompt': 'Who is this letter addressed to? (Name & Designation)'},
        'subject': {'label': 'Subject', 'prompt': 'What is the subject of this letter?'},
        'key_points': {'label': 'Key Points', 'prompt': 'What key points should the letter cover? (brief bullet points)'},
    },
    'office_memo': {
        'to': {'label': 'To (Department/Person)', 'prompt': 'Who is this memo addressed to?'},
        'subject': {'label': 'Subject', 'prompt': 'What is the subject of this memo?'},
        'key_points': {'label': 'Key Points / Body', 'prompt': 'What should the memo cover?'},
    },
    'meeting_minutes': {
        'meeting_title': {'label': 'Meeting Title', 'prompt': 'What was the meeting title/topic?'},
        'venue': {'label': 'Venue', 'prompt': 'Where was the meeting held?'},
        'chairperson': {'label': 'Chairperson', 'prompt': 'Who chaired the meeting?'},
        'attendees': {'label': 'Attendees', 'prompt': 'Who attended? (comma-separated names)'},
        'agenda_items': {'label': 'Agenda / Key Discussions', 'prompt': 'What were the main agenda items and discussions?'},
    },
    'office_note': {
        'subject': {'label': 'Subject', 'prompt': 'What is the subject of this note?'},
        'key_points': {'label': 'Background & Proposal', 'prompt': 'What is the background and what are you proposing?'},
    },
    'office_order': {
        'subject': {'label': 'Subject', 'prompt': 'What is this order about?'},
        'authority': {'label': 'Authority / Reference', 'prompt': 'Under what authority or reference is this order issued?'},
        'key_points': {'label': 'Order Details', 'prompt': 'What are the key directives/instructions?'},
    },
    'technical_report': {
        'title': {'label': 'Report Title', 'prompt': 'What is the title of this report?'},
        'key_points': {'label': 'Sections & Content', 'prompt': 'What topics/sections should the report cover?'},
    },
    'leave_application': {
        'leave_type': {'label': 'Leave Type', 'prompt': 'What type of leave? (Casual Leave / Annual Leave / Station Leave)'},
        'from_date': {'label': 'From Date', 'prompt': 'From which date? (DD MMM YYYY)'},
        'to_date': {'label': 'To Date', 'prompt': 'To which date? (DD MMM YYYY)'},
        'key_points': {'label': 'Reason for Leave', 'prompt': 'State the reason for proceeding on leave.'},
    },
    'weekly_report': {},
}

# Optional fields per document type
OPTIONAL_FIELDS = {
    'formal_letter': {
        'cc_list': {'label': 'CC List', 'prompt': 'Anyone to CC? (comma-separated, or skip)'},
        'enclosures': {'label': 'Enclosures', 'prompt': 'Any enclosures to mention? (or skip)'},
    },
    'office_memo': {
        'action_required': {'label': 'Action Required', 'prompt': 'Any specific action required? (or skip)'},
    },
    'meeting_minutes': {
        'action_items': {'label': 'Action Items', 'prompt': 'Any action items with owners? (or skip)'},
        'next_meeting': {'label': 'Next Meeting Date', 'prompt': 'When is the next meeting? (or skip)'},
    },
    'office_note': {
        'references': {'label': 'References', 'prompt': 'Any reference documents? (or skip)'},
    },
    'office_order': {
        'effective_date': {'label': 'Effective Date', 'prompt': 'When does this take effect? (default: today, or skip)'},
        'distribution': {'label': 'Distribution List', 'prompt': 'Distribution list? (or skip)'},
    },
    'technical_report': {
        'abstract': {'label': 'Abstract/Summary', 'prompt': 'Brief abstract? (or let AI generate)'},
    },
    'leave_application': {
        'station_address': {'label': 'Station / Contact Address During Leave', 'prompt': 'Address or contact during leave? (or skip)'},
        'relieving_officer': {'label': 'Relieving / Handover Officer', 'prompt': 'Name of relieving officer? (or skip)'},
    },
    'weekly_report': {
        'report_category': {'label': 'Primary Focus / Category', 'prompt': 'Select focus area (or leave General Weekly Update)'},
        'reporting_period': {'label': 'Reporting Period', 'prompt': 'Select period (Current Week / Previous Week / Custom)'},
        'from_date': {'label': 'Period From', 'prompt': 'Start date (DD MMM YYYY, optional)'},
        'to_date': {'label': 'Period To', 'prompt': 'End date (DD MMM YYYY, optional)'},
        'to_name': {'label': 'Addressee HQ', 'prompt': 'HQ / Commander addressee (default: HQ FE&M)'},
        'unit_code': {'label': 'Unit / Wing Code', 'prompt': 'Unit / Cell label (e.g. SCRI, FCE)'},
        'key_points': {'label': 'Weekly Updates & Activities', 'prompt': 'Visits, IR&D projects, trials, VCs, internships (optional)'},
        'closing_note': {'label': 'Closing Remark', 'prompt': 'Closing line (optional)'},
        'tele': {'label': 'Tele / Intercom', 'prompt': 'Tele number (optional)'},
        'subject': {'label': 'Custom Heading Override', 'prompt': 'Optional custom title'},
    },
}


def get_required_fields(doc_type):
    """Return the required fields definition for a document type."""
    return REQUIRED_FIELDS.get(doc_type, {})


def get_optional_fields(doc_type):
    """Return the optional fields definition for a document type."""
    return OPTIONAL_FIELDS.get(doc_type, {})


def extract_fields_from_message(message, doc_type):
    """
    Extract obvious fields from user message using regex. Pure Python.
    Returns a dict of field_name -> extracted_value.
    """
    return parse_natural_prompt_to_fields(message, doc_type, existing_fields=None)


# Stop lookahead allowing unordered natural-language prompt clauses in any sequence
_CLAUSE_STOP = (
    r'(?=\s*(?:[.;\n]|$'
    r'|,\s*(?:and\s+)?(?:cc|copy|to\b|about|regarding|concerning|subject|title|because|since|so\s+that|for|under|effective|action|deadline|enclos|attach|ref(?:erence)?|venue|held|chair|attend|from\s+\d|stay(?:ing)?|contact|reliev|handover|mark|classif)'
    r'|\b(?:about|regarding|concerning|on\s+the\s+topic\s+of|subject\s*:|title\s*:|because\b|since\b|so\s+that\b|in\s+order\s+to\b|that\b'
    r'|for\s+(?:request(?:ing)?|need(?:ing)?|procur(?:e|ing)|repair(?:ing)?|upgrad(?:e|ing)|conduct(?:ing)?|approv(?:al|ing)|sanction(?:ing)?|urgent|issue\s+of|the\s+(?:urgent|purpose|issue|matter|repair|procurement)|a\s+|an\s+)\b'
    r'|to\s+(?:inform|tell|request|fix|repair|approve|grant|sanction|notify|discuss|clarify|get|conduct|make|ask)\b'
    r'|addressed\s+to\b|cc(?:\s+list|\s+to)?\b|copy\s+to\b|also\s+(?:inform|notify|send\s+to|cc)\b|distribute\s+to\b|distribution(?:\s+list)?\b'
    r'|enclos(?:ing|ed|ures?)\b|attach(?:ed|ing|ments?)\b|under\s+(?:the\s+)?authority\b|authority\s*[:\-]|effective\s+(?:from|date)\b|w\.?e\.?f\.?\b'
    r'|action\s+(?:required|needed|items?|by)\b|deadline\b|held\s+(?:at|in)\b|venue\s*[:\-]|chair(?:ed|person)\b|attend(?:ed|ees)\b'
    r'|from\s+(?:date\s+)?\d|relieving\s+officer\b|handover\s+to\b|stay(?:ing)?\s+at\b|contact\s+address\b|leave\s+address\b'
    r'|mark(?:ed)?\s+(?:as\s+)?(?:secret|confidential|restricted|unclassified)\b'
    r'|dated\s+\d)\b))'
)

_NON_RECIPIENT_VERBS = (
    'do ', 'make ', 'get ', 'send ', 'write ', 'create ', 'draft ', 'fix ', 'repair ', 'resolve ',
    'attend ', 'conduct ', 'approve ', 'grant ', 'sanction ', 'proceed ', 'inform ', 'notify ',
    'cover ', 'explain ', 'request ', 'clarify ', 'ensure ', 'complete ', 'submit ', 'check ',
    'meet ', 'take ', 'give ', 'keep ', 'stop ', 'start ', 'run ', 'the extent', 'work ',
)


def _clean_extracted_val(val):
    if not val:
        return ''
    cleaned = re.sub(r'\s+', ' ', str(val)).strip(' \t\n\r:;,-.')
    return cleaned


def _split_people_or_units(raw):
    cleaned = _clean_extracted_val(raw)
    if not cleaned:
        return ''
    # Convert "A, B and C" / "A and B" to clean comma-separated list
    parts = re.split(r'\s*,\s*|\s+\band\b\s+', cleaned, flags=re.IGNORECASE)
    kept = [p.strip(' .;') for p in parts if p and p.strip(' .;')]
    return ', '.join(kept)


_MINOR_SUBJECT_WORDS = {
    'a', 'an', 'the', 'of', 'for', 'to', 'in', 'on', 'at', 'by', 'with',
    'and', 'or', 'from', 'as', 'per', 'vs', 'via', 'into', 'upon',
}

_TRAILING_STOPWORDS = {
    'with', 'for', 'of', 'to', 'in', 'on', 'at', 'by', 'from', 'and', 'or',
    'the', 'a', 'an', 'as', 'is', 'are', 'was', 'were', 'that', 'which',
    'because', 'since', 'due', 'into', 'onto', 'upon', 'per', 'regarding', 'about',
}

_UPPER_TECH_TERMS = {
    'pc': 'PC', 'pcs': 'PCs', 'rtx': 'RTX', 'gtx': 'GTX', 'gpu': 'GPU', 'gpus': 'GPUs',
    'cpu': 'CPU', 'ram': 'RAM', 'ssd': 'SSD', 'hdd': 'HDD', 'os': 'OS',
    'cme': 'CME', 'cme-it': 'CME-IT', 'fce': 'FCE', 'feme': 'FEME', 'ctw': 'CTW',
    'hq': 'HQ', 'hod': 'HOD', 'hof': 'HOF', 'sop': 'SOP', 'sops': 'SOPs',
    'it': 'IT', 'ai': 'AI', 'cnc': 'CNC', 'lan': 'LAN', 'wan': 'WAN', 'wifi': 'WiFi',
    'cctv': 'CCTV', 'ac': 'AC', 'ups': 'UPS', 'led': 'LED', 'lcd': 'LCD', 'cad': 'CAD',
    'mom': 'MoM', 'qm': 'QM', 'oc': 'OC', 'trng': 'Trg', 'trg': 'Trg', 'po': 'PO',
    'ii': 'II', 'iii': 'III', 'iv': 'IV', 'v': 'V', 'usb': 'USB', 'hdmi': 'HDMI',
}


def normalize_prompt_typos(text):
    """Fix common fast-typing typos in routing/request prose safely."""
    if not text:
        return ''
    out = re.sub(r'\s+', ' ', str(text)).strip()
    typo_subs = [
        (r'\b(?:sned|semd|snde|snd)\b', 'send'),
        (r'\b(send|write|forward|submit|draft|letter|memo|note|mail)\s+ot\b', r'\1 to'),
        (r'\bot\s+(hod|hof|commandant|comdt|adjutant|adjt|oc|qm|ci)\b', r'to \1'),
        (r'\bteh\b', 'the'),
        (r'\badn\b', 'and'),
        (r'\b(?:becasue|becuse|becoz|bcause)\b', 'because'),
        (r'\b(?:requst|reqest|requets|reqst)(ing|ed|s)?\b', r'request\1'),
        (r'\b(?:regaring|regading|regrding|rgarding)\b', 'regarding'),
        (r'\b(?:powerfull|poweful|powerfu)\b', 'powerful'),
        (r'\b(?:documnet|documet|dcument)\b', 'document'),
        (r'\b(?:maintanance|maintenence|maintance)\b', 'maintenance'),
        (r'\b(?:equipmnt|equpment|equipemnt)\b', 'equipment'),
        (r'\b(?:improtant|importnt)\b', 'important'),
        (r'\b(?:urgentt|urget)\b', 'urgent'),
    ]
    for pat, repl in typo_subs:
        out = re.sub(pat, repl, out, flags=re.IGNORECASE)
    return out


def _strip_meta_tone_commands(text):
    """Strip conversational tone/length commands ('make it formal', 'keep it brief', etc.)."""
    if not text:
        return ''
    cleaned = re.sub(
        r'\b(?:please\s+|kindly\s+)?(?:make|keep|write|draft)\s+(?:it|this|doc|document|letter|memo)?\s*'
        r'(?:more\s+|very\s+)?(?:formal|official|concise|brief|short|shorter|professional|polite|authoritative|strict)\b',
        '', text, flags=re.IGNORECASE,
    )
    cleaned = re.sub(
        r'\b(?:in\s+)?(?:a\s+)?(?:formal|official|polite|concise)\s+(?:tone|style|manner|way)\b',
        '', cleaned, flags=re.IGNORECASE,
    )
    cleaned = re.sub(r'\s+', ' ', cleaned).strip(' \t\n\r:;,-.')
    return cleaned


def _smart_subject_case(phrase):
    """Apply clean military/official Title Case while keeping acronyms and tech codes crisp."""
    words = phrase.split()
    out = []
    last_idx = len(words) - 1
    for i, w in enumerate(words):
        bare = w.strip('.,:;()[]{}\'"')
        lower = bare.lower()
        if lower in _UPPER_TECH_TERMS:
            styled = _UPPER_TECH_TERMS[lower]
            out.append(w.replace(bare, styled) if bare else w)
        elif re.match(r'^\d+[a-z]{1,4}$', lower) or re.match(r'^[a-z]{1,3}\d+[a-z]*$', lower):
            # Model numbers / tech specs like 4070ti -> 4070Ti, i7 -> i7
            if lower.endswith('ti'):
                styled = lower[:-2].upper() + 'Ti'
            else:
                styled = w.upper() if len(lower) <= 5 and lower.startswith(('rtx', 'gtx')) else bare
            out.append(w.replace(bare, styled) if bare else w)
        elif 0 < i < last_idx and lower in _MINOR_SUBJECT_WORDS:
            out.append(w.lower())
        elif bare and bare[0].isalpha():
            styled = bare[0].upper() + bare[1:]
            out.append(w.replace(bare, styled, 1))
        else:
            out.append(w)
    return ' '.join(out)


def polish_subject_line(raw_subject):
    """Transform rough prompt clauses into a clean, grammatical official subject line."""
    if not raw_subject:
        return ''
    cand = normalize_prompt_typos(raw_subject)
    cand = _strip_meta_tone_commands(cand)
    cand = re.sub(
        r'^(?:(?:please|kindly)\s+|i\s+need\s+(?:(?:a|an|to)\s+)?|(?:write|draft|make|create|send|submit|forward)\s+(?:(?:this|it)\s+)?(?:(?:a|an|the)\s+)?)?'
        r'(?:(?:formal\s+letter|office\s+memo|memo|letter|note\s+sheet|office\s+note|office\s+order|order|minutes|mom|technical\s+report|report|leave\s+application|document)\s+)?',
        '', cand, flags=re.IGNORECASE,
    ).strip(' ,.:;-')
    # Strip addressee fragments like "to hod for ..." or "hod regarding ..."
    cand = re.sub(
        r'^(?:to\s+(?:the\s+)?[^,;.]*?\s+(?:regarding|about|concerning|for|because|since|on)\s+)',
        '', cand, flags=re.IGNORECASE,
    )
    cand = re.sub(
        r'^(?:hod|hof|commandant|comdt|adjutant|adjt|oc|qm|head of faculty(?:\s*\([^)]+\))?)\s+(?:regarding|about|concerning|for)\s+',
        '', cand, flags=re.IGNORECASE,
    )
    cand = re.sub(r'^(?:that\s+|for\s+|the\s+|about\s+|regarding\s+)', '', cand, flags=re.IGNORECASE).strip(' ,.:;-')

    # Convert conversational gerund/verb openings into crisp official subject openings
    verb_rewrites = [
        (r'^request(?:ing)?\s+(?:for\s+)?to\s+', 'Request to '),
        (r'^request(?:ing)?\s+(?:for\s+|of\s+)?', 'Request for '),
        (r'^(?:for\s+)?need(?:ing)?\s+(?:of\s+|for\s+)?', 'Requirement of '),
        (r'^requir(?:ing|e)\s+(?:of\s+|for\s+)?', 'Requirement of '),
        (r'^want(?:ing)?\s+to\s+procure\s+', 'Procurement of '),
        (r'^want(?:ing)?\s+to\s+', 'Request to '),
        (r'^procur(?:e|ing)\s+', 'Procurement of '),
        (r'^repair(?:ing)?\s+', 'Repair of '),
        (r'^upgrad(?:e|ing)\s+', 'Upgradation of '),
        (r'^conduct(?:ing)?\s+', 'Conduct of '),
    ]
    for pat, repl in verb_rewrites:
        new_cand = re.sub(pat, repl, cand, flags=re.IGNORECASE)
        if new_cand != cand:
            cand = new_cand
            break

    # Trim vague trailing alternatives like "or powerful" / "or similar" / "etc"
    cand = re.sub(r'\s+or\s+(?:powerful|better|similar|equivalent|anything\s+else|more)\b.*$', '', cand, flags=re.IGNORECASE)
    cand = re.sub(r'\s+(?:etc\.?|pls|please)\s*$', '', cand, flags=re.IGNORECASE)

    words = [w for w in cand.split() if w]
    if not words:
        return ''
    if len(words) > 11:
        words = words[:11]

    # Never end on a dangling preposition, article, or conjunction
    while len(words) > 2 and words[-1].lower().strip('.,;:') in _TRAILING_STOPWORDS:
        words.pop()

    snippet = ' '.join(words).strip(' ,.:;-')
    if len(snippet) > 76:
        snippet = snippet[:76].rsplit(' ', 1)[0].strip(' ,.:;-')
        s_words = snippet.split()
        while len(s_words) > 2 and s_words[-1].lower().strip('.,;:') in _TRAILING_STOPWORDS:
            s_words.pop()
        snippet = ' '.join(s_words)

    if not snippet:
        return ''
    return _smart_subject_case(snippet)


def _synthesize_subject_from_prompt(prompt_text):
    """Derive a concise title/subject when the prompt states only what/why without 'subject:'."""
    if not prompt_text:
        return ''
    text = normalize_prompt_typos(prompt_text)

    # Prefer explicit reason / what clause ("because ...", "since ...") if substantial
    why_match = re.search(
        r'(?:because|since|reason\s*(?:is|:))\s+(?:the\s+)?(.+?)(?:[.;\n]|$)',
        text, re.IGNORECASE,
    )
    cand = why_match.group(1).strip() if why_match else text
    return polish_subject_line(cand)


def _extract_key_points_lines(prompt_text):
    """Turn free-form unordered prose into clean directive/body lines."""
    if not prompt_text:
        return ''
    raw_lines = re.split(r'[\n;]+|(?<=[.!?])\s+', prompt_text.strip())
    points = []
    seen = set()
    for chunk in raw_lines:
        line = re.sub(r'\s+', ' ', chunk).strip(' \t\n\r-•*')
        if not line:
            continue
        # If very short purely routing fragment like "To Commandant CME", keep context only if no other content
        norm = line.lower()
        if norm not in seen:
            seen.add(norm)
            points.append(line)
    return '\n'.join(points)


def parse_natural_prompt_to_fields(prompt_text, doc_type, existing_fields=None):
    """
    Parse free-form, unordered natural-language prompt text into structured
    Document Studio fields without requiring a fixed phrase order.
    Existing non-empty user fields in `existing_fields` are preserved.
    """
    if not prompt_text or not str(prompt_text).strip():
        return {}

    raw_text = str(prompt_text).strip()
    text = normalize_prompt_typos(raw_text)
    existing = existing_fields or {}
    fields = {}

    def _can_set(key):
        return not str(existing.get(key) or '').strip()

    recip_key = 'to_name' if doc_type == 'formal_letter' else 'to'
    cc_key = 'cc_list' if doc_type == 'formal_letter' else ('distribution' if doc_type == 'office_order' else 'cc')
    subj_key = 'meeting_title' if doc_type == 'meeting_minutes' else ('title' if doc_type == 'technical_report' else 'subject')

    # 1. Classification
    cls_match = re.search(
        r'\b(?:mark(?:ed)?\s+(?:as\s+)?|classif(?:y|ied|ication)\s*(?:as|:)?\s*)?(SECRET|CONFIDENTIAL|RESTRICTED|UNCLASSIFIED)\b',
        text, re.IGNORECASE,
    )
    if cls_match:
        fields['classification'] = cls_match.group(1).upper()

    # 2. Explicit dates (range or single)
    date_pat = r'([0-9]{1,2}\s+[A-Za-z]{3,9}(?:\s+[0-9]{2,4})?|[0-9]{1,2}[/-][0-9]{1,2}[/-][0-9]{2,4})'
    range_match = re.search(
        rf'\bfrom\s+(?:date\s+)?{date_pat}\s+(?:to|till|until|-)\s+{date_pat}',
        text, re.IGNORECASE,
    )
    if range_match:
        if _can_set('from_date'):
            fields['from_date'] = range_match.group(1).strip().title()
        if _can_set('to_date'):
            fields['to_date'] = range_match.group(2).strip().title()

    single_date = re.search(rf'\bdated?\s*[:=]?\s*{date_pat}', text, re.IGNORECASE)
    if single_date:
        fields['date'] = single_date.group(1).strip().title()

    eff_match = re.search(rf'(?:effective(?:\s+from|\s+date)?|w\.?e\.?f\.?)\s*[:\-]?\s*(.+?){_CLAUSE_STOP}', text, re.IGNORECASE)
    if eff_match and _can_set('effective_date'):
        eff_val = _clean_extracted_val(eff_match.group(1))
        if eff_val:
            fields['effective_date'] = eff_val

    # 3. CC / Distribution / Attendees
    cc_match = re.search(
        rf'(?:cc(?:\s+list|\s+to)?|copy\s+to|also\s+(?:inform|notify|send\s+to|cc)|distribute\s+to|distribution(?:\s+list)?)\s*[:\-]?\s*(.+?){_CLAUSE_STOP}',
        text, re.IGNORECASE,
    )
    if cc_match:
        cc_val = _split_people_or_units(cc_match.group(1))
        if cc_val and _can_set(cc_key):
            fields[cc_key] = cc_val

    att_match = re.search(rf'(?:attendees|attended\s+by)\s*[:\-]?\s*(.+?){_CLAUSE_STOP}', text, re.IGNORECASE)
    if att_match and _can_set('attendees'):
        att_val = _split_people_or_units(att_match.group(1))
        if att_val:
            fields['attendees'] = att_val

    # 4. Recipient ("to ...", "addressed to ...", "send/write/forward to ...", "inform ...")
    recip_patterns = [
        rf'(?:addressed\s+to|(?:send|write|forward|submit|draft)\s+(?:this|it|a\s+\w+|the\s+\w+)?\s*to)\s*(?:the\s+)?(.+?){_CLAUSE_STOP}',
        rf'(?:^|[.;,\n]\s*)to\s*[:\-]?\s*(?:the\s+)?(.+?){_CLAUSE_STOP}',
        rf'\binform\s+(?:the\s+)?(.+?){_CLAUSE_STOP}',
    ]
    for pat in recip_patterns:
        for m in re.finditer(pat, text, re.IGNORECASE):
            cand = _clean_extracted_val(m.group(1))
            if not cand or len(cand) < 2:
                continue
            cand_lower = cand.lower()
            if any(cand_lower.startswith(v) for v in _NON_RECIPIENT_VERBS):
                continue
            if re.match(r'^\d{1,2}\s+[A-Za-z]{3,9}', cand):
                continue
            if _can_set(recip_key):
                fields[recip_key] = cand
            break
        if recip_key in fields:
            break

    # 5. Subject / Title / Meeting Title
    subj_patterns = [
        rf'(?:subject|meeting\s+title|title|re)\s*[:\-]\s*(.+?){_CLAUSE_STOP}',
        rf'\b(?:subject\s+is|regarding|concerning|about|on\s+the\s+topic\s+of|for\s+meeting\s+on)\s+(.+?){_CLAUSE_STOP}',
    ]
    for pat in subj_patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            raw_sub = _clean_extracted_val(m.group(1))
            sub_val = polish_subject_line(raw_sub) or raw_sub
            if sub_val and len(sub_val) > 2:
                if _can_set(subj_key):
                    fields[subj_key] = sub_val
                if subj_key != 'subject' and _can_set('subject'):
                    fields['subject'] = sub_val
                break

    if doc_type != 'weekly_report' and _can_set(subj_key) and subj_key not in fields:
        synthesized = _synthesize_subject_from_prompt(text)
        if synthesized:
            fields[subj_key] = synthesized
            if subj_key != 'subject' and _can_set('subject'):
                fields['subject'] = synthesized
            fields['_subject_needs_ai_polish'] = True

    # 6. Venue, Chairperson, Authority, Enclosures, References, Action Required, Station
    venue_m = re.search(rf'(?:venue|held\s+(?:at|in)|location)\s*[:\-]?\s*(.+?){_CLAUSE_STOP}', text, re.IGNORECASE)
    if venue_m and _can_set('venue'):
        val = _clean_extracted_val(venue_m.group(1))
        if val:
            fields['venue'] = val

    chair_m = re.search(rf'(?:chair(?:person|ed(?:\s+by)?))\s*[:\-]?\s*(.+?){_CLAUSE_STOP}', text, re.IGNORECASE)
    if chair_m and _can_set('chairperson'):
        val = _clean_extracted_val(chair_m.group(1))
        if val:
            fields['chairperson'] = val

    auth_m = re.search(rf'(?:under\s+(?:the\s+)?authority(?:\s+of)?|authority(?:\s*[:\-]|/reference))\s*(.+?){_CLAUSE_STOP}', text, re.IGNORECASE)
    if auth_m and _can_set('authority'):
        val = _clean_extracted_val(auth_m.group(1))
        if val:
            fields['authority'] = val

    encl_m = re.search(rf'(?:enclos(?:ures?|ing)|attach(?:ed|ing|ments?))\s*[:\-]?\s*(.+?){_CLAUSE_STOP}', text, re.IGNORECASE)
    if encl_m and _can_set('enclosures'):
        val = _clean_extracted_val(encl_m.group(1))
        if val:
            fields['enclosures'] = val

    ref_m = re.search(rf'(?:references?|with\s+ref(?:erence)?\s+to)\s*[:\-]?\s*(.+?){_CLAUSE_STOP}', text, re.IGNORECASE)
    if ref_m and _can_set('references'):
        val = _clean_extracted_val(ref_m.group(1))
        if val:
            fields['references'] = val

    act_m = re.search(rf'(?:action\s+(?:required|needed|items?)(?:\s+(?:by|before|on))?|deadline(?:\s+is)?(?:\s+(?:by|before|on))?)\s*[:\-]?\s*(.+?){_CLAUSE_STOP}', text, re.IGNORECASE)
    if act_m:
        val = _clean_extracted_val(act_m.group(1))
        if val:
            act_key = 'action_items' if doc_type == 'meeting_minutes' else 'action_required'
            if _can_set(act_key):
                fields[act_key] = val

    # 7. Leave-specific fields
    leave_m = re.search(
        r'\b((?:Casual|Annual|Earned|Sick|Medical|Station|Paternity|Maternity|Privilege|Study)\s+Leave)\b',
        text, re.IGNORECASE,
    )
    if leave_m and _can_set('leave_type'):
        fields['leave_type'] = leave_m.group(1).title()

    rel_m = re.search(
        rf'(?:relieving\s+officer|handover(?:\s+duties)?\s+to|duties\s+(?:handled|looked\s+after|covered)\s+by)\s*[:\-]?\s*(.+?){_CLAUSE_STOP}',
        text, re.IGNORECASE,
    )
    if rel_m and _can_set('relieving_officer'):
        val = _clean_extracted_val(rel_m.group(1))
        if val:
            fields['relieving_officer'] = val
    elif _can_set('relieving_officer'):
        rel_will = re.search(r'\b([A-Z][\w. ]{2,40}?)\s+will\s+(?:cover|handle|look\s+after)\s+(?:my\s+)?duties\b', text)
        if rel_will:
            fields['relieving_officer'] = _clean_extracted_val(rel_will.group(1))

    addr_m = re.search(
        rf'(?:stay(?:ing)?\s+at|contact\s+address(?:\s+during\s+leave)?|leave\s+address|address\s+during\s+leave)\s*[:\-]?\s*(.+?){_CLAUSE_STOP}',
        text, re.IGNORECASE,
    )
    if addr_m and _can_set('station_address'):
        val = _clean_extracted_val(addr_m.group(1))
        if val:
            fields['station_address'] = val

    # 8. Core body / key_points (or agenda_items for MoM)
    points_key = 'agenda_items' if doc_type == 'meeting_minutes' else 'key_points'
    extracted_points = _extract_key_points_lines(raw_text)
    if extracted_points:
        existing_pts = str(existing.get(points_key) or '').strip()
        if not existing_pts:
            fields[points_key] = extracted_points

    fields['prompt_instruction'] = raw_text
    return fields


def auto_fill_sender(user):
    """Pull sender details from logged-in user's profile. No LLM."""
    from ..models import UserProfile
    profile = UserProfile.objects.filter(user=user).first()
    full_name = f"{user.first_name} {user.last_name}".strip()
    return {
        'from_name': full_name or user.username,
        'from_employee_id': profile.employee_id if profile else '',
        'from_department': (profile.department if profile and profile.department else 'Combat Engineering Wing'),
        'from_rank': profile.rank if profile else '',
        'from_appointment': profile.appointment if profile else '',
        'from_authority': profile.authority if profile else '',
        'signature_style': profile.signature_style if profile else 'military',
        'signature_text': profile.signature_text if profile else '',
        'default_letterhead': profile.default_letterhead if profile and profile.default_letterhead else 'hq_cme',
        'default_unit_code': profile.default_unit_code if profile else '',
        'default_weekly_to': profile.default_weekly_to if profile and profile.default_weekly_to else 'HQ FE&M',
        'default_tele': profile.default_tele if profile else '',
    }


def check_missing_fields(doc_type, collected_fields):
    """All document creation fields are optional; return no missing required fields."""
    return []
