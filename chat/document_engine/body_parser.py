"""
Shared Staff Duties Hierarchical Body Parser.
Parses numbered paragraphs ('1.', '2.', '3.1', '3.1.1', '(a)') and splits short
bold lead-in titles cleanly for DOCX, PyMuPDF PDF, and Pure-Python PDF builders.
"""

import re

_ABBREV_ENDINGS = {
    'm/s', 'dr', 'prof', 'mr', 'mrs', 'ms', 'col', 'lt', 'maj', 'gen', 'brig',
    'capt', 'sub', 'hav', 'nk', 'sep', 'hon', 'retd', 'no', 'dt', 'sr', 'jr',
    'st', 'vs', 'etc', 'e.g', 'i.e', 'fig', 'ref', 'approx', 'w.e.f', 'wef',
}

_NUM_PREFIX_RE = re.compile(r'^(\d+(?:\.\d+)*\.?|\([a-z0-9]+\)|[a-z]\))\s+(.*)$', re.IGNORECASE)
_BULLET_PREFIX_RE = re.compile(r'^(?:•|-|\*)\s+(.*)$')


def _split_leadin(text):
    """
    Split a short bold lead-in heading from paragraph body text, e.g.:
    'Composite Modular Ramp (CMR). Preliminary trials...' -> ('Composite Modular Ramp (CMR).', 'Preliminary trials...')
    Leaves single-sentence paragraphs like 'Weekly update of SCRI given in succeeding paras.' unsplit.
    """
    if not text:
        return '', ''
    stripped = text.strip()
    # Look for a short lead-in ending in '.' or ':' followed by whitespace and more text
    pos = 0
    while pos < min(len(stripped), 75):
        m = re.search(r'[.:](?=\s+\S)', stripped[pos:])
        if not m:
            break
        split_at = pos + m.end()
        candidate = stripped[:split_at].strip()
        rest = stripped[split_at:].strip()
        token_before = candidate[:-1].rstrip().split()[-1].lower() if candidate[:-1].strip() else ''
        if token_before in _ABBREV_ENDINGS or (len(token_before) <= 2 and token_before.isalpha() and candidate.endswith('.')):
            pos = split_at
            continue
        words = candidate.split()
        if 1 <= len(words) <= 8 and len(candidate) <= 68 and rest:
            return candidate, rest
        break
    return '', stripped


def parse_weekly_paragraphs(body_content):
    """
    Parse raw body text into structured paragraph dicts:
      {
        'num': str,       # e.g. '1.', '3.1', '(a)', or ''
        'depth': int,     # 0 (top-level), 1 (3.1 / bullet), 2 (3.1.1)
        'leadin': str,    # optional short bold lead-in heading
        'rest': str,      # remaining regular body text
        'is_bullet': bool,
      }
    """
    items = []
    for raw_line in (body_content or '').splitlines():
        line = raw_line.strip()
        if not line:
            continue

        num = ''
        depth = 0
        is_bullet = False
        body_part = line

        m_num = _NUM_PREFIX_RE.match(line)
        if m_num:
            num = m_num.group(1)
            body_part = m_num.group(2).strip()
            clean_num = num.rstrip('.')
            if num.startswith('(') or num.endswith(')'):
                depth = 1
            elif '.' in clean_num:
                dots = clean_num.count('.')
                depth = 2 if dots >= 2 else 1
            else:
                if not num.endswith('.'):
                    num = num + '.'
                depth = 0
        else:
            m_bul = _BULLET_PREFIX_RE.match(line)
            if m_bul:
                is_bullet = True
                depth = 1
                body_part = m_bul.group(1).strip()

        leadin, rest = _split_leadin(body_part)
        # Do not bold the entire paragraph if it's a single short heading-only item like 'IR&D Projects.'
        # Wait: in reference docs, '3. IR&D Projects.' IS bold when standalone section header!
        if not leadin and rest and len(rest.split()) <= 6 and len(rest) <= 55 and num and not is_bullet:
            # Check if it's a section title (e.g. 'IR&D Projects.' or 'Visit.') vs closing/intro sentence
            lower_rest = rest.lower()
            if not any(w in lower_rest for w in ('given in', 'given below', 'succeeding', 'for your info', 'for info', 'necessary action')):
                leadin = rest
                rest = ''

        items.append({
            'num': num,
            'depth': depth,
            'leadin': leadin,
            'rest': rest,
            'is_bullet': is_bullet,
        })
    return items
