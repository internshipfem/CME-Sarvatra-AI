"""
Smart dropdown suggestion management, per-profile default seeding,
and frecency + context ranking for Document Studio fields.
"""

import json
import re
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .models import FieldSuggestion, UserProfile


SUGGESTION_GROUPS = [
    {'key': 'routing', 'label': 'Addressees & Routing'},
    {'key': 'content', 'label': 'Content & Subject'},
    {'key': 'officer', 'label': 'Officer & Signatory'},
    {'key': 'meetings_leave', 'label': 'Meetings & Leave'},
]

SUGGESTION_CATEGORIES = [
    {'key': 'recipient', 'label': 'Recipients (To)', 'multi': False, 'group': 'routing'},
    {'key': 'cc_distribution', 'label': 'CC / Distribution / Attendees', 'multi': True, 'group': 'routing'},
    {'key': 'authority', 'label': 'Authorities', 'multi': False, 'group': 'routing'},
    {'key': 'references', 'label': 'References', 'multi': False, 'group': 'routing'},
    {'key': 'subject', 'label': 'Subjects & Titles', 'multi': False, 'group': 'content'},
    {'key': 'report_category', 'label': 'Weekly Focus / Categories', 'multi': False, 'group': 'content'},
    {'key': 'section_snippet', 'label': 'Quick-Insert Snippets', 'multi': False, 'group': 'content'},
    {'key': 'action_required', 'label': 'Action Required', 'multi': False, 'group': 'content'},
    {'key': 'enclosures', 'label': 'Enclosures', 'multi': False, 'group': 'content'},
    {'key': 'from_name', 'label': 'Signatory Names', 'multi': False, 'group': 'officer'},
    {'key': 'from_rank', 'label': 'Ranks', 'multi': False, 'group': 'officer'},
    {'key': 'from_appointment', 'label': 'Appointments / Roles', 'multi': False, 'group': 'officer'},
    {'key': 'from_authority', 'label': 'Signing Authorities (For)', 'multi': False, 'group': 'officer'},
    {'key': 'from_department', 'label': 'Departments / Wings', 'multi': False, 'group': 'officer'},
    {'key': 'station', 'label': 'Stations / Locations', 'multi': False, 'group': 'officer'},
    {'key': 'venue', 'label': 'Venues', 'multi': False, 'group': 'meetings_leave'},
    {'key': 'chairperson', 'label': 'Chairpersons', 'multi': False, 'group': 'meetings_leave'},
    {'key': 'leave_type', 'label': 'Leave Types', 'multi': False, 'group': 'meetings_leave'},
    {'key': 'station_address', 'label': 'Leave / Contact Addresses', 'multi': False, 'group': 'meetings_leave'},
    {'key': 'relieving_officer', 'label': 'Relieving Officers', 'multi': False, 'group': 'meetings_leave'},
]

VALID_CATEGORIES = {c['key'] for c in SUGGESTION_CATEGORIES}

FIELD_TO_CATEGORY = {
    'to_name': 'recipient',
    'to': 'recipient',
    'cc_list': 'cc_distribution',
    'cc': 'cc_distribution',
    'distribution': 'cc_distribution',
    'attendees': 'cc_distribution',
    'subject': 'subject',
    'title': 'subject',
    'meeting_title': 'subject',
    'report_category': 'report_category',
    'venue': 'venue',
    'chairperson': 'chairperson',
    'authority': 'authority',
    'leave_type': 'leave_type',
    'station_address': 'station_address',
    'relieving_officer': 'relieving_officer',
    'enclosures': 'enclosures',
    'action_required': 'action_required',
    'references': 'references',
    'from_name': 'from_name',
    'from_rank': 'from_rank',
    'from_appointment': 'from_appointment',
    'from_authority': 'from_authority',
    'from_department': 'from_department',
    'station': 'station',
}

MULTI_VALUE_CATEGORIES = {c['key'] for c in SUGGESTION_CATEGORIES if c['multi']}

DEFAULT_PROFILE_SUGGESTIONS = {
    'recipient': [
        'The Commandant, CME Pune',
        'The Deputy Commandant, CME Pune',
        'Head of Faculty (FCE)',
        'Head of Faculty (FEME)',
        'Head of Faculty (CME-IT)',
        'Adjutant, HQ CME',
        'Officer Commanding, Trg Bn',
        'All Wing / Faculty Heads',
    ],
    'cc_distribution': [
        'Commandant Sectt',
        'Deputy Commandant Sectt',
        'Adjutant Branch',
        'Trg Coord Cell',
        'Quartermaster Branch',
        'IT Cell, CME',
        'File Copy',
    ],
    'venue': [
        'Conference Hall, HQ CME',
        'FCE Briefing Room',
        'Academic Block Seminar Hall',
        'Commandant Conference Room',
    ],
    'authority': [
        'HQ CME Standing Orders',
        'Commandant CME Approval',
        'Army Order / SOP Guidelines',
        'DGMT / ARTRAC Training Directive',
    ],
    'leave_type': [
        'Casual Leave',
        'Annual Leave',
        'Station Leave',
        'Sick Leave',
        'Earned Leave',
    ],
    'from_rank': [
        'Lieutenant',
        'Captain',
        'Major',
        'Lt Colonel',
        'Colonel',
        'Brigadier',
        'Major General',
        'Lt General',
    ],
    'from_appointment': [
        'Adjutant',
        'SO-1',
        'SO-2',
        'Officer Commanding',
        'Chief Instructor',
        'Instructor Class A',
        'Quartermaster',
    ],
    'from_authority': [
        'for Commandant CME',
        'for Deputy Commandant',
        'for Chief Instructor',
    ],
    'from_department': [
        'Combat Engineering Wing',
        'Faculty of Combat Engineering',
        'Faculty of Elec & Mech Engineering',
        'Cadets Training Wing',
        'Faculty of Information Technology',
        'Headquarters CME',
    ],
    'station': [
        'CME, Pune – 411031',
        'Dapodi, Pune – 411031',
        'c/o 56 APO',
        'c/o 99 APO',
    ],
    'enclosures': [
        'As stated above',
        'Copy of SOP attached',
        'Schedule & Nominal Roll attached',
    ],
    'action_required': [
        'For information and necessary action',
        'For compliance by due date',
        'For perusal and approval',
    ],
    'report_category': [
        'General Weekly Update (All Sections)',
        'IR&D Projects & Trials',
        'Visits & Industry Interactions',
        'Internships & Academic Courses',
        'VC, Seminars & Briefings',
        'Training & MES Works',
    ],
}

IGNORED_PLACEHOLDER_PREFIXES = ('[', 'e.g.', 'issuing officer')


def normalize_suggestion_value(value):
    collapsed = re.sub(r'\s+', ' ', str(value or '')).strip()
    return collapsed, collapsed.lower()


def is_admin_user(user):
    return bool(user and user.is_authenticated and (user.is_staff or user.is_superuser))


def ensure_user_defaults_seeded(user):
    """Seed common military/CME dropdown defaults into a user's profile once."""
    if not user or not user.is_authenticated:
        return
    profile, _ = UserProfile.objects.get_or_create(user=user)
    if profile.defaults_seeded:
        return

    with transaction.atomic():
        profile = UserProfile.objects.select_for_update().get(pk=profile.pk)
        if profile.defaults_seeded:
            return
        existing_keys = set(
            FieldSuggestion.objects.filter(user=user).values_list('category', 'normalized_value')
        )
        to_create = []
        for category, values in DEFAULT_PROFILE_SUGGESTIONS.items():
            for val in values:
                clean_val, norm_val = normalize_suggestion_value(val)
                if clean_val and (category, norm_val) not in existing_keys:
                    existing_keys.add((category, norm_val))
                    to_create.append(FieldSuggestion(
                        user=user,
                        category=category,
                        value=clean_val,
                        normalized_value=norm_val,
                        is_default=True,
                    ))
        if to_create:
            FieldSuggestion.objects.bulk_create(to_create)
        profile.defaults_seeded = True
        profile.save(update_fields=['defaults_seeded'])


def _parse_doc_type_counts(raw_json):
    try:
        parsed = json.loads(raw_json or '{}')
        return parsed if isinstance(parsed, dict) else {}
    except Exception:
        return {}


def compute_frecency_score(item, now, doc_type=''):
    """
    Smart score combining pinning, time-decayed frequency, strong recency boost,
    and active document-type context.
    """
    score = 1000.0 if item.is_pinned else 0.0
    if item.last_used_at and item.use_count > 0:
        days_ago = max(0.0, (now - item.last_used_at).total_seconds() / 86400.0)
        decayed_freq = item.use_count / (1.0 + 0.15 * days_ago)
        if days_ago <= (1.0 / 24.0):
            recency_bonus = 8.0
        elif days_ago <= 1.0:
            recency_bonus = 4.0
        elif days_ago <= 7.0:
            recency_bonus = 1.5
        else:
            recency_bonus = 0.0
        doc_counts = _parse_doc_type_counts(item.doc_type_counts)
        context_bonus = min(int(doc_counts.get(doc_type, 0) or 0), 10) * 1.2 if doc_type else 0.0
        score += decayed_freq + recency_bonus + context_bonus
    elif not item.is_default:
        score += 0.5
    else:
        score += 0.1
    return round(score, 4)


def serialize_suggestion(item, score=0.0):
    return {
        'id': str(item.id),
        'category': item.category,
        'value': item.value,
        'use_count': item.use_count,
        'last_used_at': item.last_used_at.isoformat() if item.last_used_at else None,
        'is_pinned': item.is_pinned,
        'is_default': item.is_default,
        'is_global': item.user_id is None,
        'score': score,
    }


def get_ranked_suggestions(user, category=None, doc_type=''):
    """
    Return merged personal + admin-shared suggestions ordered by smart frecency.
    Personal entries override shared defaults of the same normalized value so each
    user has isolated frequency/recency and pin preferences.
    """
    ensure_user_defaults_seeded(user)

    qs = FieldSuggestion.objects.filter(Q(user=user) | Q(user__isnull=True))
    if category:
        qs = qs.filter(category=category)

    merged = {}
    # Load shared defaults first, then overlay personal records
    for item in qs.order_by('user_id'):
        key = (item.category, item.normalized_value)
        if item.user_id is not None or key not in merged:
            merged[key] = item

    now = timezone.now()
    grouped = {c['key']: [] for c in SUGGESTION_CATEGORIES} if not category else {category: []}

    scored = []
    for item in merged.values():
        score = compute_frecency_score(item, now, doc_type=doc_type)
        scored.append((score, item.last_used_at.timestamp() if item.last_used_at else 0.0, item.value.lower(), item))

    scored.sort(key=lambda row: (-row[0], -row[1], row[2]))

    for score, _, _, item in scored:
        grouped.setdefault(item.category, []).append(serialize_suggestion(item, score=score))

    return grouped


def upsert_suggestion(user, category, raw_value, *, is_pinned=False, is_global=False, is_default=False):
    """Create or update a personal or admin-shared suggestion without duplicating."""
    clean_val, norm_val = normalize_suggestion_value(raw_value)
    if not clean_val:
        return None
    clean_val = clean_val[:255]
    norm_val = norm_val[:255]

    owner = None if is_global else user
    existing = FieldSuggestion.objects.filter(
        user=owner,
        category=category,
        normalized_value=norm_val,
    ).first()

    if existing:
        existing.value = clean_val
        if is_pinned:
            existing.is_pinned = True
        existing.save(update_fields=['value', 'is_pinned'])
        return existing

    return FieldSuggestion.objects.create(
        user=owner,
        category=category,
        value=clean_val,
        normalized_value=norm_val,
        is_pinned=is_pinned,
        is_default=is_default,
    )


_NOISY_TYPO_RE = re.compile(
    r'\b(?:sned|ot\s+hod|requiremnt|cpapcity|mordern|becasue|becuse|becoz|plz)\b',
    re.IGNORECASE,
)
_NOISY_PROMPT_PREFIX_RE = re.compile(
    r'^(?:hod|hof|please|kindly|write|draft|send|sned|prepare|create|make|a\s+new\s+lab)\b',
    re.IGNORECASE,
)
_TRAILING_STOPWORD_RE = re.compile(
    r'\b(?:with|for|of|to|in|on|at|by|from|and|or|the|a|an)$',
    re.IGNORECASE,
)


def is_noisy_auto_learn_value(category, clean_val):
    """Reject raw messy prompt fragments/typos from auto-learning into dropdowns."""
    val = str(clean_val or '').strip()
    if not val:
        return True
    if _NOISY_TYPO_RE.search(val):
        return True
    if category == 'subject':
        words = val.split()
        if len(words) > 12 or len(val) > 110:
            return True
        if val[0].islower() and len(words) >= 4:
            return True
        if _NOISY_PROMPT_PREFIX_RE.match(val) and len(words) >= 4:
            return True
        if _TRAILING_STOPWORD_RE.search(val) and len(words) >= 5:
            return True
    return False


def clear_non_default_suggestions(user, category=None):
    """Bulk-delete non-default, unpinned personal suggestions for cleanup."""
    if not user or not user.is_authenticated:
        return 0
    qs = FieldSuggestion.objects.filter(user=user, is_default=False, is_pinned=False)
    if category:
        qs = qs.filter(category=category)
    deleted_count, _ = qs.delete()
    return deleted_count


def record_field_suggestions_usage(user, doc_type, fields):
    """
    Learn non-empty values used during document creation/editing for this user only,
    updating use_count, last_used_at, and doc_type_counts for smart ranking.
    """
    if not user or not user.is_authenticated or not isinstance(fields, dict):
        return

    ensure_user_defaults_seeded(user)
    now = timezone.now()

    for field_name, category in FIELD_TO_CATEGORY.items():
        raw_val = fields.get(field_name)
        if not raw_val or not isinstance(raw_val, str):
            continue

        if category in MULTI_VALUE_CATEGORIES:
            candidates = [part.strip() for part in re.split(r'[,;\n]+', raw_val) if part.strip()]
        else:
            candidates = [raw_val.strip()]

        for candidate in candidates:
            clean_val, norm_val = normalize_suggestion_value(candidate)
            if not clean_val or len(clean_val) > 180:
                continue
            if norm_val.startswith(IGNORED_PLACEHOLDER_PREFIXES):
                continue
            if is_noisy_auto_learn_value(category, clean_val):
                continue

            item = FieldSuggestion.objects.filter(
                user=user,
                category=category,
                normalized_value=norm_val,
            ).first()

            if item is None:
                item = FieldSuggestion(
                    user=user,
                    category=category,
                    value=clean_val,
                    normalized_value=norm_val,
                    use_count=0,
                    doc_type_counts='{}',
                )

            item.value = clean_val
            item.use_count = (item.use_count or 0) + 1
            item.last_used_at = now
            counts = _parse_doc_type_counts(item.doc_type_counts)
            if doc_type:
                counts[doc_type] = int(counts.get(doc_type, 0) or 0) + 1
            item.doc_type_counts = json.dumps(counts)
            item.save()


_ROLE_SHORTHAND_EXPANSIONS = {
    'hod': ('head of faculty', 'head of department', 'hod', 'faculty head'),
    'hof': ('head of faculty', 'faculty head', 'hod'),
    'head': ('head of faculty', 'head of department', 'all wing / faculty heads', 'head'),
    'comdt': ('the commandant', 'commandant'),
    'commandant': ('the commandant', 'commandant'),
    'dy': ('deputy commandant',),
    'deputy': ('deputy commandant',),
    'adjt': ('adjutant',),
    'adjutant': ('adjutant',),
    'oc': ('officer commanding',),
    'qm': ('quartermaster',),
    'trg': ('trg coord', 'trg bn', 'training'),
    'it': ('cme-it', 'it cell', 'information technology'),
    'cmeit': ('cme-it', 'information technology'),
    'fce': ('fce', 'combat engineering'),
    'feme': ('feme', 'elec & mech', 'electrical', 'mechanical'),
    'mech': ('feme', 'elec & mech', 'mechanical'),
    'elec': ('feme', 'elec & mech', 'electrical'),
    'cl': ('casual leave',),
    'al': ('annual leave',),
    'el': ('earned leave',),
    'sl': ('sick leave', 'station leave'),
    'hq': ('hq cme', 'headquarters'),
    'ci': ('chief instructor',),
    'so1': ('so-1',),
    'so2': ('so-2',),
}

_RESOLVER_FILLER = {
    'the', 'of', 'for', 'to', 'at', 'in', 'a', 'an', 'and', 'sir', 'madam',
    'dept', 'department', 'wing', 'branch', 'section',
}

_CANDIDATE_GENERIC_WORDS = {
    'the', 'of', 'for', 'to', 'at', 'in', 'a', 'an', 'and', 'head', 'heads',
    'faculty', 'wing', 'branch', 'cell', 'cme', 'pune', 'hq', 'all', 'officer',
    'leave', 'cme-it',
}

_DOMAIN_CONTEXT_GROUPS = [
    (
        ('fce', 'combat engineering'),
        {
            'fce', 'combat', 'bridge', 'bridging', 'demolition', 'explosive',
            'mine', 'mines', 'fortification', 'civil', 'construction', 'survey',
            'structural', 'field',
        },
    ),
    (
        ('feme', 'elec & mech', 'electrical', 'mechanical'),
        {
            'feme', 'elec', 'mech', 'mechanical', 'electrical', 'cnc', 'lathe',
            'workshop', 'machine', 'machinery', 'diesel', 'generator', 'motor',
            'vehicle', 'turbine', 'hvac', 'welding', 'automobile', 'lathes',
        },
    ),
    (
        ('cme-it', 'information technology', 'it cell'),
        {
            'it', 'cme-it', 'computer', 'computers', 'software', 'server',
            'servers', 'network', 'cyber', 'radar', 'wifi', 'lan', 'database',
            'laptop', 'pc', 'printer', 'portal', 'programming', 'coding', 'lab',
            'simulator', 'simulators', 'hardware',
        },
    ),
    (
        ('trg bn', 'trg coord', 'cadets training wing', 'ctw'),
        {
            'cadet', 'cadets', 'training', 'trg', 'parade', 'drill', 'curriculum',
            'exam', 'exams', 'schedule', 'roster', 'course', 'sports', 'ctw',
        },
    ),
    (
        ('quartermaster',),
        {
            'ration', 'rations', 'uniform', 'store', 'stores', 'indent', 'issue',
            'procure', 'procurement', 'furniture', 'mess', 'accommodation', 'qm',
            'quartermaster', 'supply', 'supplies', 'equipment',
        },
    ),
    (
        ('adjutant',),
        {
            'discipline', 'pass', 'posting', 'nominal', 'roll', 'orderly',
            'adjutant', 'adjt', 'welfare', 'ceremony', 'duty', 'duties',
        },
    ),
    (
        ('sick leave',),
        {'sick', 'medical', 'hospital', 'doctor', 'surgery', 'dental', 'illness', 'health'},
    ),
    (
        ('station leave',),
        {'station', 'outstation', 'home', 'travel', 'journey', 'hometown'},
    ),
]

_PLURAL_HINT_WORDS = {'all', 'every', 'each', 'both', 'heads', 'wings', 'branches', 'departments', 'faculties'}


def _tokenize_words(text):
    return [t for t in re.findall(r'[a-z0-9]+(?:-[a-z0-9]+)?', str(text or '').lower()) if t]


def resolve_suggestion_value(category, raw_value, ranked_items, prompt_text=''):
    """
    Resolve a short or ambiguous value (e.g. 'hod', 'comdt', 'qm', 'cl') against the
    user's ranked dropdown suggestions, using full-prompt context when multiple
    options match (e.g. picking CME-IT vs FEME vs FCE HOD from prompt clues) and
    falling back to the user's frecency/pinned dropdown ranking.
    Returns `raw_value` unchanged if no confident dropdown match exists.
    """
    clean_raw, raw_norm = normalize_suggestion_value(raw_value)
    if not clean_raw or not ranked_items:
        return clean_raw

    # Only inspect concise role/label fragments (not whole multi-sentence blocks)
    if len(clean_raw) > 85:
        return clean_raw

    raw_tokens = [t for t in _tokenize_words(raw_norm) if t not in _RESOLVER_FILLER]
    if not raw_tokens:
        return clean_raw

    prompt_lower = str(prompt_text or '').lower()
    prompt_token_set = set(_tokenize_words(prompt_lower))
    is_plural_intent = bool(prompt_token_set.intersection(_PLURAL_HINT_WORDS)) or any(
        t in _PLURAL_HINT_WORDS for t in _tokenize_words(raw_norm)
    )

    best_value = None
    best_total = -1.0

    for item in ranked_items:
        cand_val = item.get('value') or ''
        _, cand_norm = normalize_suggestion_value(cand_val)
        if not cand_norm:
            continue

        if raw_norm == cand_norm:
            return cand_val

        cand_tokens = set(_tokenize_words(cand_norm))
        # Also include hyphen-split subtokens (e.g. 'cme-it' -> 'cme', 'it')
        cand_subtokens = set(cand_tokens)
        for ct in cand_tokens:
            if '-' in ct:
                cand_subtokens.update(ct.split('-'))

        matched_all_tokens = True
        match_quality = 0.0
        used_shorthand = False

        for tok in raw_tokens:
            expansions = _ROLE_SHORTHAND_EXPANSIONS.get(tok, ())
            if tok in cand_subtokens:
                match_quality += 110.0
            elif len(tok) >= 3 and any(ct.startswith(tok) for ct in cand_subtokens):
                match_quality += 90.0
            elif len(tok) >= 4 and tok in cand_norm:
                match_quality += 85.0
            elif expansions and any(exp in cand_norm for exp in expansions):
                match_quality += 95.0
                used_shorthand = True
            else:
                matched_all_tokens = False
                break

        if not matched_all_tokens:
            continue

        # Extra unrequested qualifier guard: e.g. raw='commandant' shouldn't prefer
        # 'Deputy Commandant' over 'The Commandant, CME Pune'
        extra_penalty = 0.0
        for qual in ('deputy', 'assistant', 'vice'):
            if qual in cand_subtokens and qual not in raw_tokens and qual not in prompt_token_set:
                extra_penalty += 140.0

        # Plural broadcast ('All Wing / Faculty Heads') shouldn't beat specific HOD on singular 'hod'
        if ('all wing' in cand_norm or cand_norm.startswith('all ')) and not is_plural_intent:
            extra_penalty += 110.0

        # Context disambiguation across the entire prompt ('which hod and stuff')
        context_score = 0.0
        for markers, domain_words in _DOMAIN_CONTEXT_GROUPS:
            if any(m in cand_norm for m in markers):
                domain_hits = len(prompt_token_set.intersection(domain_words))
                if domain_hits:
                    context_score += domain_hits * 130.0

        # Direct overlap between distinctive candidate tokens (like custom 'robotics', 'signals') and prompt
        distinctive_cand = [t for t in cand_subtokens if len(t) >= 2 and t not in _CANDIDATE_GENERIC_WORDS and t not in raw_tokens]
        for dt in distinctive_cand:
            if dt in prompt_token_set:
                context_score += 150.0

        # Coverage + frecency tie-breaker from FieldSuggestion
        freq_bonus = min(float(item.get('score') or 0.0), 80.0)
        coverage_bonus = 40.0 * (len(raw_tokens) / max(len(cand_tokens), 1))

        # Only resolve when raw text is shorthand, single/short fragment, or token-covered match
        if not used_shorthand and len(raw_tokens) > len(cand_tokens):
            continue

        total = match_quality + context_score + freq_bonus + coverage_bonus - extra_penalty
        if total > best_total:
            best_total = total
            best_value = cand_val

    return best_value or clean_raw


_PROMPT_RESOLVABLE_CATEGORIES = {
    'recipient',
    'cc_distribution',
    'venue',
    'authority',
    'leave_type',
    'station',
}


def resolve_fields_against_suggestions(user, doc_type, fields, prompt_text='', target_keys=None):
    """
    Resolve prompt-extracted shorthand/abbreviated field values (e.g. 'hod', 'qm', 'cl')
    against this user's saved/seeded smart dropdowns + prompt context.
    """
    if not user or not user.is_authenticated or not isinstance(fields, dict):
        return fields

    grouped = get_ranked_suggestions(user, doc_type=doc_type)
    updated = dict(fields)

    for field_name, category in FIELD_TO_CATEGORY.items():
        if category not in _PROMPT_RESOLVABLE_CATEGORIES:
            continue
        if target_keys is not None and field_name not in target_keys:
            continue
        raw_val = updated.get(field_name)
        if not raw_val or not isinstance(raw_val, str):
            continue

        ranked = grouped.get(category) or []
        if not ranked:
            continue

        if category in MULTI_VALUE_CATEGORIES:
            parts = [p.strip() for p in re.split(r'[,;\n]+', raw_val) if p.strip()]
            resolved_parts = []
            seen_norm = set()
            for part in parts:
                res = resolve_suggestion_value(category, part, ranked, prompt_text=prompt_text)
                norm = res.lower()
                if norm not in seen_norm:
                    seen_norm.add(norm)
                    resolved_parts.append(res)
            updated[field_name] = ', '.join(resolved_parts)
        else:
            updated[field_name] = resolve_suggestion_value(category, raw_val, ranked, prompt_text=prompt_text)

    return updated
