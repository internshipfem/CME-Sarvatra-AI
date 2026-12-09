"""Search the Windows host's approved, read-only NAS folder."""

import logging
import re
from hashlib import sha256
from pathlib import Path

from django.conf import settings
from django.core import signing
from django.core.cache import cache
from django.urls import reverse

from .file_parser import extract_search_sections

logger = logging.getLogger(__name__)
EXTENSIONS = {'.txt', '.md', '.markdown', '.csv', '.tsv', '.pdf', '.docx'}
STOP_WORDS = set('the a an to of in on for and or is are was be by from with which what who when where does do did how please tell me about'.split())
MAX_FILE_BYTES = 4 * 1024 * 1024
MAX_SCAN_BYTES = 24 * 1024 * 1024
SOURCE_SALT = 'sarvatra.hosted-nas-source'


def can_search(user):
    return bool(settings.NAS_SEARCH_ROOT and user.is_authenticated and
                user.groups.filter(name='NAS Readers').exists())


def resolve_source(root, name):
    if Path(name).name != name or name in {'.', '..'}:
        raise ValueError('Invalid source name')
    candidate = root / name
    if candidate.is_symlink() or candidate.resolve(strict=True).parent != root:
        raise ValueError('Source outside the approved folder')
    if candidate.suffix.lower() not in EXTENSIONS or not candidate.is_file():
        raise ValueError('Unsupported source')
    return candidate


def search(question):
    terms = set(re.findall(r'\w+', question.casefold())) - STOP_WORDS
    if not terms:
        return []
    root = Path(settings.NAS_SEARCH_ROOT).resolve(strict=True)
    results = []
    scanned_bytes = 0
    for index, entry in enumerate(root.iterdir()):
        if index >= 256 or scanned_bytes >= MAX_SCAN_BYTES:
            break
        if entry.suffix.lower() not in EXTENSIONS:
            continue
        try:
            source = resolve_source(root, entry.name)
            stat = source.stat()
            if stat.st_size > MAX_FILE_BYTES or scanned_bytes + stat.st_size > MAX_SCAN_BYTES:
                continue
            scanned_bytes += stat.st_size
            fingerprint = (str(source), stat.st_size, stat.st_mtime_ns)
            cache_key = 'nas:' + sha256(repr(fingerprint).encode()).hexdigest()
            sections = cache.get(cache_key)
            # Reopen the file even on a cache hit so current host access applies.
            with source.open('rb') as handle:
                if sections is None:
                    data = handle.read(MAX_FILE_BYTES + 1)
                    if len(data) > MAX_FILE_BYTES:
                        continue
                    if source.suffix.lower() in {'.pdf', '.docx'}:
                        sections = extract_search_sections(data, source.suffix.lower())
                    else:
                        sections = [{'location': '', 'text': data.decode('utf-8-sig', 'replace')[:40000]}]
                    cache.set(cache_key, sections, timeout=300)
        except (OSError, ValueError):
            continue
        except Exception:
            logger.warning('Could not extract a NAS search document', exc_info=True)
            continue

        best_passage = None
        best_score = 0
        for section in sections:
            for number, line in enumerate(section['text'].splitlines(), 1):
                for offset in range(0, len(line), 900):
                    excerpt = line[offset:offset + 900]
                    score = len(terms.intersection(re.findall(r'\w+', excerpt.casefold())))
                    if score > best_score:
                        best_score = score
                        best_passage = {
                            'name': source.name, 'line': number, 'location': section['location'],
                            'excerpt': excerpt, 'nas_path': str(source),
                        }
        if best_passage:
            token = signing.dumps([source.name, stat.st_size, stat.st_mtime_ns], salt=SOURCE_SALT)
            best_passage['url'] = reverse('hosted_nas_source_api', args=[token])
            results.append((best_score, best_passage))
    results.sort(key=lambda item: (-item[0], item[1]['name'].casefold()))
    return [passage for _, passage in results[:3]]
