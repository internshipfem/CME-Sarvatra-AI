import os
import io
import re
import binascii
import logging
import zipfile
import xml.etree.ElementTree as ET

logger = logging.getLogger(__name__)

# Max characters of extracted text to include in prompt context
MAX_EXTRACTED_CHARS = 40000
_CMAP_PATCHED = False


def _decode_cmap_hex(token):
    """Decode a PDF ToUnicode hex token, including odd-length or non-BMP codepoints."""
    val = int(token, 16)
    if len(token) % 2 == 1 or (len(token) in (5, 6) and val > 0xFFFF):
        if 0 <= val <= 0x10FFFF:
            return chr(val)
    padded = token if len(token) % 2 == 0 else b'0' + token
    encoding = 'charmap' if len(padded) < 4 else 'utf-16-be'
    return binascii.unhexlify(padded).decode(encoding, 'replace')


def _decode_cmap_key(token, key_bytes):
    padded = token if len(token) % 2 == 0 else b'0' + token
    encoding = 'charmap' if key_bytes == 1 else 'utf-16-be'
    return binascii.unhexlify(padded).decode(encoding, 'replace')


def _ensure_pypdf2_cmap_compat():
    """Guard PyPDF2._cmap against odd-length or non-BMP Unicode targets."""
    global _CMAP_PATCHED
    if _CMAP_PATCHED:
        return
    try:
        import PyPDF2._cmap as cmap
    except Exception:
        return

    orig_parse_bfrange = cmap.parse_bfrange
    orig_parse_bfchar = cmap.parse_bfchar

    def safe_parse_bfrange(l, map_dict, int_entry, multiline_rg):
        try:
            return orig_parse_bfrange(l, map_dict, int_entry, multiline_rg)
        except (binascii.Error, UnicodeDecodeError, ValueError):
            lst = [x for x in l.split(b' ') if x]
            if not lst:
                return None
            nbi = max(len(lst[0]), len(lst[1])) if len(lst) >= 2 else len(lst[0])
            key_bytes = max(1, (nbi + 1) // 2)
            map_dict[-1] = key_bytes
            fmt = b'%%0%dX' % (key_bytes * 2)
            closure_found = False

            if multiline_rg is not None:
                a, b = multiline_rg
                for sq in lst[1:]:
                    if sq == b']':
                        closure_found = True
                        break
                    try:
                        map_dict[_decode_cmap_key(fmt % a, key_bytes)] = _decode_cmap_hex(sq)
                        int_entry.append(a)
                    except Exception:
                        pass
                    a += 1
                return None if closure_found else (a, b)

            if len(lst) >= 3:
                a = int(lst[0], 16)
                b = int(lst[1], 16)
                if lst[2] == b'[':
                    for sq in lst[3:]:
                        if sq == b']':
                            closure_found = True
                            break
                        try:
                            map_dict[_decode_cmap_key(fmt % a, key_bytes)] = _decode_cmap_hex(sq)
                            int_entry.append(a)
                        except Exception:
                            pass
                        a += 1
                    return None if closure_found else (a, b)

                c = int(lst[2], 16)
                while a <= b:
                    try:
                        map_dict[_decode_cmap_key(fmt % a, key_bytes)] = chr(c) if 0 <= c <= 0x10FFFF else ''
                        int_entry.append(a)
                    except Exception:
                        pass
                    a += 1
                    c += 1
            return None

    def safe_parse_bfchar(l, map_dict, int_entry):
        try:
            return orig_parse_bfchar(l, map_dict, int_entry)
        except (binascii.Error, UnicodeDecodeError, ValueError):
            lst = [x for x in l.split(b' ') if x]
            if not lst:
                return
            key_bytes = max(1, len(lst[0]) // 2)
            map_dict[-1] = key_bytes
            while len(lst) > 1:
                try:
                    map_to = '' if lst[1] == b'.' else _decode_cmap_hex(lst[1])
                    map_dict[_decode_cmap_key(lst[0], key_bytes)] = map_to
                    int_entry.append(int(lst[0], 16))
                except Exception:
                    pass
                lst = lst[2:]

    cmap.parse_bfrange = safe_parse_bfrange
    cmap.parse_bfchar = safe_parse_bfchar
    _CMAP_PATCHED = True


def _extract_pdf_pages_pypdf2(source, max_pages=None):
    import PyPDF2
    _ensure_pypdf2_cmap_compat()

    reader = PyPDF2.PdfReader(source)
    if reader.is_encrypted:
        decrypted = 0
        try:
            decrypted = reader.decrypt('')
        except Exception:
            decrypted = 0
        if not decrypted:
            raise ValueError('Password-protected PDF')

    pages = []
    limit = len(reader.pages) if max_pages is None else min(len(reader.pages), max_pages)
    for index in range(limit):
        page_text = ''
        try:
            page_text = reader.pages[index].extract_text() or ''
        except Exception as e:
            logger.debug(f"PyPDF2 page {index + 1} extraction error: {e}")
        pages.append(page_text)
    return pages


def _extract_pdf_pages_fitz(source, is_bytes=False, max_pages=None):
    import fitz
    doc = fitz.open(stream=source, filetype='pdf') if is_bytes else fitz.open(source)
    try:
        if doc.needs_pass and not doc.authenticate(''):
            raise ValueError('Password-protected PDF')
        limit = len(doc) if max_pages is None else min(len(doc), max_pages)
        return [(doc[index].get_text() or '') for index in range(limit)]
    finally:
        doc.close()


def _extract_pdf_pages(source, is_bytes=False, max_pages=None):
    """Extract per-page text using PyPDF2, falling back to PyMuPDF (fitz) when needed."""
    pages = None
    last_error = None
    try:
        reader_input = io.BytesIO(source) if is_bytes else source
        pages = _extract_pdf_pages_pypdf2(reader_input, max_pages=max_pages)
    except ValueError:
        raise
    except Exception as e:
        last_error = e
        logger.debug(f"PyPDF2 PDF extraction failed, attempting fallback: {e}")

    if not pages or not any(p.strip() for p in pages):
        try:
            fitz_pages = _extract_pdf_pages_fitz(source, is_bytes=is_bytes, max_pages=max_pages)
            if fitz_pages and any(p.strip() for p in fitz_pages):
                return fitz_pages
            if pages is None:
                return fitz_pages
        except ValueError:
            raise
        except ImportError:
            if pages is None and last_error is not None:
                raise last_error
        except Exception as e:
            if pages is None:
                raise last_error or e

    return pages or []


def extract_search_sections(data, extension):
    """Extract bounded, addressable passages from a file read by the browser."""
    if extension == '.pdf':
        pages = _extract_pdf_pages(data, is_bytes=True, max_pages=100)
        budget = MAX_EXTRACTED_CHARS
        sections = []
        for index, raw_text in enumerate(pages):
            content = (raw_text or '')[:budget]
            if content.strip():
                sections.append({'location': f'page {index + 1}', 'text': content})
                budget -= len(content)
            if not budget:
                break
        return sections

    with zipfile.ZipFile(io.BytesIO(data)) as package:
        document = package.getinfo('word/document.xml')
        if document.file_size > 2 * 1024 * 1024:
            raise ValueError('Document exceeds extraction limit')
        namespace = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
        root = ET.fromstring(package.read(document))
        paragraphs = [
            ''.join(node.itertext()) for node in root.iter(namespace + 'p')
        ]
        text = '\n'.join(paragraphs)[:MAX_EXTRACTED_CHARS]
        return [{'location': 'document text', 'text': text}] if text.strip() else []


def extract_text_from_file(file_path, original_filename=None):
    """
    Extract readable text from uploaded files (text, code, json, csv, pdf, doc, docx).
    Returns extracted string content.
    """
    filename = original_filename or os.path.basename(file_path)
    ext = os.path.splitext(filename)[1].lower()

    extracted = ""
    try:
        # 1. Plain text / Code / Structured data
        text_extensions = {
            '.txt', '.md', '.markdown', '.py', '.js', '.jsx', '.ts', '.tsx',
            '.html', '.htm', '.css', '.scss', '.json', '.xml', '.yaml', '.yml',
            '.csv', '.tsv', '.sql', '.log', '.ini', '.cfg', '.conf', '.env',
            '.bat', '.ps1', '.sh', '.c', '.cpp', '.h', '.hpp', '.java', '.cs',
            '.go', '.rs', '.php', '.rb', '.r', '.dockerfile'
        }

        if ext in text_extensions or ext == '' or filename.startswith('.'):
            encodings = ['utf-8', 'utf-8-sig', 'cp1252', 'latin-1', 'gb18030']
            for enc in encodings:
                try:
                    with open(file_path, 'r', encoding=enc, errors='replace') as f:
                        extracted = f.read()
                    break
                except Exception:
                    continue

        # 2. PDF Files
        elif ext == '.pdf':
            extracted = _extract_pdf(file_path, filename)

        # 3. Modern Word Documents (.docx)
        elif ext == '.docx':
            extracted = _extract_docx(file_path, filename)

        # 4. Legacy Word Documents (.doc)
        elif ext == '.doc':
            extracted = _extract_doc(file_path, filename)

        else:
            # Fallback: attempt text read anyway
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    extracted = f.read(50000)
            except Exception as e:
                extracted = f"[Binary or unsupported file format: {ext}]"

    except Exception as e:
        logger.error(f"Error processing file {filename}: {e}")
        extracted = f"[Failed to extract text from {filename}: {str(e)}]"

    # Clean and check character length
    if len(extracted) > MAX_EXTRACTED_CHARS:
        original_len = len(extracted)
        extracted = extracted[:MAX_EXTRACTED_CHARS] + f"\n\n[... Note: Document truncated to first {MAX_EXTRACTED_CHARS} of {original_len} characters ...]"

    return extracted


def _extract_pdf(file_path, filename):
    try:
        pages = _extract_pdf_pages(file_path, is_bytes=False)
        pages_text = [
            f"--- Page {idx + 1} ---\n{page_text.strip()}"
            for idx, page_text in enumerate(pages)
            if page_text and page_text.strip()
        ]

        extracted = "\n\n".join(pages_text)
        if not extracted.strip():
            extracted = (
                f"[Notice: No selectable digital text was found in '{filename}'. "
                f"This document appears to be a scanned image or photograph saved as a PDF. "
                f"Without optical character recognition (OCR), text inside image scans cannot be read directly. "
                f"Please upload a document with digital selectable text (such as a Word .docx, .doc, .txt, or digital PDF with text).]"
            )
        return extracted
    except ValueError as e:
        logger.warning(f"PDF '{filename}' is encrypted or unreadable: {e}")
        return f"[Notice: '{filename}' is password-protected and could not be read without unlocking.]"
    except Exception as e:
        logger.error(f"Error parsing PDF {filename}: {e}")
        return f"[Error reading PDF {filename}: {e}]"


def _extract_docx(file_path, filename):
    # Method A: python-docx (paragraphs + tables)
    try:
        import docx
        doc = docx.Document(file_path)
        parts = []

        # Paragraphs
        for p in doc.paragraphs:
            txt = p.text.strip()
            if txt:
                parts.append(txt)

        # Tables
        for table in doc.tables:
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells if c.text.strip()]
                if cells:
                    parts.append(" | ".join(cells))

        extracted = "\n\n".join(parts)
        if extracted.strip():
            return extracted
    except Exception as e:
        logger.warning(f"python-docx parsing failed on {filename}, attempting XML fallback: {e}")

    # Method B: Direct XML extraction from docx zip container
    try:
        with zipfile.ZipFile(file_path, 'r') as z:
            xml_content = z.read('word/document.xml')
        root = ET.fromstring(xml_content)
        texts = []
        for elem in root.iter():
            if elem.tag.endswith('}t') and elem.text:
                texts.append(elem.text)
        return " ".join(texts)
    except Exception as e:
        logger.error(f"Error parsing DOCX {filename}: {e}")
        return f"[Error reading DOCX {filename}: {e}]"


def _extract_doc(file_path, filename):
    """
    Extract readable text runs from legacy binary Word (.doc) files.
    """
    try:
        with open(file_path, 'rb') as f:
            content = f.read()

        # Extract UTF-16LE text runs (min 3 readable characters)
        utf16_runs = re.findall(rb'(?:[\x20-\x7e\r\n\t]\x00){3,}', content)
        utf16_texts = [r.decode('utf-16le', errors='ignore').strip() for r in utf16_runs]

        # Extract ASCII/ANSI runs (min 4 readable characters)
        ascii_runs = re.findall(rb'[\x20-\x7e\r\n\t]{4,}', content)
        ascii_texts = [r.decode('latin-1', errors='ignore').strip() for r in ascii_runs]

        # Filter out common OLE binary metadata strings
        noise = {
            'Normal.dot', 'Microsoft Word', 'Root Entry', 'WordDocument',
            'SummaryInformation', 'DocumentSummaryInformation', 'CompObj',
            'Table', 'Data', 'ObjectPool', 'Times New Roman', 'Arial', 'Calibri'
        }

        # Choose the representation with higher total content
        all_candidates = utf16_texts if sum(len(x) for x in utf16_texts) > sum(len(x) for x in ascii_texts) else ascii_texts
        valid_blocks = []
        for block in all_candidates:
            cleaned = block.strip()
            if len(cleaned) >= 2 and cleaned not in noise:
                valid_blocks.append(cleaned)

        if valid_blocks:
            return "\n\n".join(valid_blocks)
        return f"[Notice: Could not extract readable text from legacy binary Word file '{filename}'. Please re-save as .docx or .txt.]"
    except Exception as e:
        logger.error(f"Error parsing DOC {filename}: {e}")
        return f"[Error reading legacy DOC {filename}: {e}]"
