import io
import json
import tempfile
from unittest.mock import patch
from zipfile import ZipFile
from xml.etree import ElementTree
from pathlib import Path

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from .models import Conversation, GeneratedDocument


class StationRevisionTests(TestCase):
    def test_chat_download_uses_selected_draft_and_preserves_content(self):
        user = User.objects.create_user(username='editor')
        self.client.force_login(user)
        conversation = Conversation.objects.create(user=user)
        fields = {'station': 'Pune', 'subject': 'Workshop schedule', 'date': '09 Dec 2026'}
        original = GeneratedDocument.objects.create(
            user=user, conversation=conversation, document_type='office_memo', title=fields['subject'],
            fields_json=json.dumps(fields), generated_content='Original body.', is_final=False,
        )
        other = GeneratedDocument.objects.create(user=user, conversation=conversation, title='Other draft')
        with tempfile.TemporaryDirectory() as media, self.settings(MEDIA_ROOT=media), patch(
            'chat.agents.orchestrator.revise_content', side_effect=AssertionError('Unexpected model call')
        ):
            response = self.client.post(reverse('send_message_stream', args=[conversation.id]), {
                'document_id': str(original.id),
                'prompt': 'Change the station to Mumbai and keep the subject and date.',
            }, content_type='application/json')
            self.assertEqual(response.status_code, 200)
            b''.join(response.streaming_content)
            revised = GeneratedDocument.objects.exclude(pk__in=[original.pk, other.pk]).get()
            self.assertEqual(json.loads(revised.fields_json), dict(fields, station='Mumbai'))
            response = self.client.get(reverse('download_document_api', args=[revised.id]))
            self.assertEqual(response.status_code, 200)
            with ZipFile(io.BytesIO(b''.join(response.streaming_content))) as word:
                xml = ElementTree.fromstring(word.read('word/document.xml'))
            text = ' '.join(xml.itertext())
            for value in ['Mumbai', fields['subject'].upper(), fields['date'], 'Original body.']:
                self.assertIn(value.casefold(), text.casefold())
            original.refresh_from_db()
            other.refresh_from_db()
            self.assertEqual(json.loads(original.fields_json), fields)
            self.assertEqual((other.title, other.version, other.fields_json), ('Other draft', 1, '{}'))
            self.assertEqual(revised.previous_version_id, original.id)
            response = self.client.post(
                reverse('revise_document_api', args=[revised.id]),
                {'restore_previous': True},
                content_type='application/json',
            )
            self.assertEqual(response.status_code, 200)
            restored = GeneratedDocument.objects.get(pk=response.json()['document']['document_id'])
            self.assertEqual(json.loads(restored.fields_json), fields)
            self.assertEqual(restored.previous_version_id, revised.id)

    def test_private_media_has_no_direct_route(self):
        response = self.client.get('/media/generated_docs/draft.docx')
        self.assertEqual(response.status_code, 404)


class HostedNasTests(TestCase):
    def test_search_and_source_access_require_nas_readers_membership(self):
        user = User.objects.create_user(username='reader')
        self.client.force_login(user)
        conversation = Conversation.objects.create(user=user)
        chat_url = reverse('send_message_stream', args=[conversation.id])
        question = {'prompt': 'What is the inspection deadline?', 'search_nas': True}
        with tempfile.TemporaryDirectory() as directory, self.settings(NAS_SEARCH_ROOT=directory):
            contents = b'The inspection deadline is 20 December.'
            (Path(directory) / 'circular.txt').write_bytes(contents)
            self.assertEqual(self.client.post(chat_url, question, content_type='application/json').status_code, 403)
            readers = Group.objects.create(name='NAS Readers')
            user.groups.add(readers)
            with patch('chat.views.ollama_client.stream_chat', return_value=iter([
                {'chunk': '20 December [1].', 'done': True},
            ])):
                response = self.client.post(chat_url, question, content_type='application/json')
                self.assertEqual(response.status_code, 200)
                events = [json.loads(line[6:]) for line in b''.join(response.streaming_content).splitlines()
                          if line.startswith(b'data: ')]
            source = events[0]['nas_sources'][0]
            self.assertEqual(source['name'], 'circular.txt')
            self.assertIn('20 December', source['excerpt'])
            download = self.client.get(source['url'])
            self.assertEqual(b''.join(download.streaming_content), contents)
            user.groups.remove(readers)
            self.assertEqual(self.client.get(source['url']).status_code, 404)


class UiBrandingTests(TestCase):
    def test_rendered_pages_omit_ollama_branding(self):
        user = User.objects.create_user(username='ui_viewer')
        for url in [reverse('login'), reverse('register')]:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200)
            self.assertNotIn('ollama', resp.content.decode('utf-8').lower())

        self.client.force_login(user)
        with patch('chat.views.ollama_client.get_installed_models', return_value=['llama3:latest']), \
             patch('chat.views.ollama_client.check_health', return_value=True):
            resp = self.client.get(reverse('chat_home'))
        self.assertEqual(resp.status_code, 200)
        self.assertNotIn('ollama', resp.content.decode('utf-8').lower())

    def test_stream_error_message_omits_ollama_and_triggers_fallback(self):
        import requests
        from .ollama_client import OllamaClient
        from .agents.content_generator import generate_content

        client = OllamaClient(base_url='http://127.0.0.1:11434')
        with patch('chat.ollama_client.requests.post', side_effect=requests.exceptions.ConnectionError('refused')):
            items = list(client.stream_chat('llama3:latest', [{'role': 'user', 'content': 'hi'}]))
        self.assertEqual(len(items), 1)
        self.assertNotIn('ollama', items[0]['chunk'].lower())
        self.assertIn('AI engine', items[0]['chunk'])

        with patch('chat.agents.content_generator.ollama_client.get_installed_models', return_value=['llama3:latest']), \
             patch('chat.agents.content_generator.ollama_client.check_health', return_value=True), \
             patch('chat.agents.content_generator.ollama_client.stream_chat', return_value=iter(items)):
            result = generate_content('formal_letter', {'subject': 'Test Letter'})
        self.assertIn('(military engine)', result['model'])
        self.assertNotIn('Error communicating', result['content'])


class PdfExtractionTests(TestCase):
    @staticmethod
    def _build_minimal_pdf(text):
        stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode('latin-1')
        objects = [
            b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
            b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
            b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n",
            b"4 0 obj << /Length %d >> stream\n%s\nendstream endobj\n" % (len(stream), stream),
            b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
        ]
        pdf = bytearray(b"%PDF-1.4\n")
        offsets = []
        for obj in objects:
            offsets.append(len(pdf))
            pdf.extend(obj)
        xref_start = len(pdf)
        pdf.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode('ascii'))
        for off in offsets:
            pdf.extend(f"{off:010d} 00000 n \n".encode('ascii'))
        pdf.extend(
            f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_start}\n%%EOF\n".encode('ascii')
        )
        return bytes(pdf)

    def test_upload_and_search_extract_pdf_text(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from .file_parser import extract_search_sections

        pdf_bytes = self._build_minimal_pdf('Operational PDF Read Check')
        sections = extract_search_sections(pdf_bytes, '.pdf')
        self.assertEqual(len(sections), 1)
        self.assertIn('Operational PDF Read Check', sections[0]['text'])

        user = User.objects.create_user(username='pdf_reader')
        self.client.force_login(user)
        with tempfile.TemporaryDirectory() as media, self.settings(MEDIA_ROOT=media):
            upload = SimpleUploadedFile('brief.pdf', pdf_bytes, content_type='application/pdf')
            resp = self.client.post(reverse('upload_file_api'), {'file': upload})
        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertGreater(payload['char_count'], 0)
        self.assertIn('Operational PDF Read Check', payload['preview'])

    def test_cmap_compat_handles_non_bmp_odd_length_hex(self):
        import PyPDF2._cmap as cmap
        from .file_parser import _ensure_pypdf2_cmap_compat

        _ensure_pypdf2_cmap_compat()
        map_dict = {}
        int_entry = []
        cmap.parse_bfrange(b'01c2   01c3   1f39c', map_dict, int_entry, None)
        self.assertEqual(map_dict['\u01c2'], '\U0001f39c')
        self.assertEqual(map_dict['\u01c3'], '\U0001f39d')

        map_dict_ch = {}
        int_entry_ch = []
        cmap.parse_bfchar(b'0001 1f600', map_dict_ch, int_entry_ch)
        self.assertEqual(map_dict_ch['\x01'], '\U0001f600')


class PdfExportAndPrintTests(TestCase):
    def test_download_and_preview_pdf_endpoints(self):
        import io
        import PyPDF2

        user = User.objects.create_user(username='pdf_exporter')
        self.client.force_login(user)
        fields = {
            'subject': 'Annual Inspection Directive',
            'from_name': 'Maj R Verma',
            'from_rank': 'Major',
            'from_appointment': 'Adjutant',
            'date': '10 Dec 2026',
            'classification': 'CONFIDENTIAL',
        }
        doc = GeneratedDocument.objects.create(
            user=user,
            document_type='formal_letter',
            title=fields['subject'],
            fields_json=json.dumps(fields),
            generated_content='1. All wings shall submit readiness reports by 15 Dec 2026.',
            is_final=True,
        )

        resp = self.client.get(reverse('download_pdf_api', args=[doc.id]) + '?decrypted=1')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp['Content-Type'], 'application/pdf')
        self.assertIn('attachment;', resp['Content-Disposition'])
        reader = PyPDF2.PdfReader(io.BytesIO(resp.content))
        text = '\n'.join(p.extract_text() for p in reader.pages)
        self.assertIn('ANNUAL INSPECTION DIRECTIVE', text)
        self.assertIn('readiness reports', text)
        self.assertIn('CONFIDENTIAL', text)

        preview = self.client.get(reverse('download_pdf_api', args=[doc.id]) + '?preview=1&decrypted=1')
        self.assertEqual(preview.status_code, 200)
        self.assertIn('inline;', preview['Content-Disposition'])

        doc.set_lock_pin('4321', hint='test', encrypt_export=True)
        enc_resp = self.client.get(reverse('download_pdf_api', args=[doc.id]) + '?passcode=4321')
        self.assertEqual(enc_resp.status_code, 200)
        enc_reader = PyPDF2.PdfReader(io.BytesIO(enc_resp.content))
        self.assertTrue(enc_reader.is_encrypted)
        self.assertGreater(enc_reader.decrypt('4321'), 0)
        self.assertIn('readiness reports', enc_reader.pages[0].extract_text())

    def test_pdf_suggested_and_custom_filenames(self):
        from .agents.orchestrator import suggest_document_title, suggest_document_filename

        user = User.objects.create_user(username='pdf_namer')
        self.client.force_login(user)

        inferred_title = suggest_document_title(
            'technical_report',
            {'reference_number': 'CME/ENGI/2026/0001'},
            '## Technical Report\n\n**Title:** Network Resilience in Hilly Terrain\n\n**Author:** Officer',
        )
        self.assertEqual(inferred_title, 'Network Resilience in Hilly Terrain')
        self.assertEqual(
            suggest_document_filename('Untitled Document', 'technical_report', {}, '## Technical Report\n\n**Title:** Network Resilience in Hilly Terrain'),
            'Network_Resilience_in_Hilly_Terrain.pdf',
        )

        doc = GeneratedDocument.objects.create(
            user=user,
            document_type='technical_report',
            title='Untitled Document',
            fields_json=json.dumps({'reference_number': 'CME/ENGI/2026/0001'}),
            generated_content='## Technical Report\n\n**Title:** Network Resilience in Hilly Terrain\n\n1. Body text.',
            is_final=True,
        )
        resp = self.client.get(reverse('download_pdf_api', args=[doc.id]) + '?decrypted=1')
        self.assertEqual(resp.status_code, 200)
        self.assertIn('filename="Network_Resilience_in_Hilly_Terrain.pdf"', resp['Content-Disposition'])

        custom = self.client.get(reverse('download_pdf_api', args=[doc.id]) + '?decrypted=1&filename=../My Custom Brief.pdf')
        self.assertEqual(custom.status_code, 200)
        self.assertIn('filename="My_Custom_Brief.pdf"', custom['Content-Disposition'])


class SidebarAndDocumentDeleteTests(TestCase):
    def test_sidebar_tabs_collapse_and_removed_labels(self):
        user = User.objects.create_user(username='sidebar_user')
        self.client.force_login(user)
        docs = [
            GeneratedDocument.objects.create(
                user=user,
                document_type='formal_letter',
                title=f'Document Item {i:02d}',
                generated_content='Body text.',
            )
            for i in range(12)
        ]

        with patch('chat.views.ollama_client.get_installed_models', return_value=['llama3:latest']), \
             patch('chat.views.ollama_client.check_health', return_value=True):
            resp = self.client.get(reverse('chat_home'))

        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')
        self.assertNotIn('Air-Gap Node', html)
        self.assertNotIn('currentChatTitle', html)
        self.assertNotIn('>New Chat<', html)
        self.assertIn('id="btnCollapseSidebar"', html)
        self.assertIn('id="btnExpandSidebar"', html)
        self.assertIn('id="tabBtnChats"', html)
        self.assertIn('id="tabBtnDocs"', html)
        self.assertIn('id="documentsNav"', html)
        for doc in docs:
            self.assertIn(doc.title, html)
            self.assertIn(f"startInlineDocDelete(event, '{doc.id}')", html)

    def test_delete_document_api_owner_and_isolation(self):
        from django.core.files.base import ContentFile

        owner = User.objects.create_user(username='doc_owner')
        other = User.objects.create_user(username='doc_other')

        with tempfile.TemporaryDirectory() as media, self.settings(MEDIA_ROOT=media):
            doc = GeneratedDocument.objects.create(
                user=owner,
                document_type='office_memo',
                title='Disposable Draft',
                generated_content='Test content.',
            )
            doc.file.save('disposable.docx', ContentFile(b'PK\x03\x04dummy'), save=True)
            saved_path = Path(doc.file.path)
            self.assertTrue(saved_path.exists())

            self.client.force_login(other)
            forbidden_resp = self.client.post(reverse('delete_document_api', args=[doc.id]))
            self.assertEqual(forbidden_resp.status_code, 404)
            self.assertTrue(GeneratedDocument.objects.filter(pk=doc.id).exists())
            self.assertTrue(saved_path.exists())

            self.client.force_login(owner)
            ok_resp = self.client.post(reverse('delete_document_api', args=[doc.id]))
            self.assertEqual(ok_resp.status_code, 200)
            self.assertEqual(ok_resp.json()['status'], 'ok')
            self.assertFalse(GeneratedDocument.objects.filter(pk=doc.id).exists())
            self.assertFalse(saved_path.exists())
