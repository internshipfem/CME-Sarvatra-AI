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


class MessageEditBranchingTests(TestCase):
    def test_edit_message_truncates_subsequent_branch_and_regenerates(self):
        from .models import Message

        user = User.objects.create_user(username='branch_editor')
        self.client.force_login(user)
        conv = Conversation.objects.create(user=user, title='Initial Chat')
        u1 = Message.objects.create(conversation=conv, role='user', content='First question')
        a1 = Message.objects.create(conversation=conv, role='assistant', content='First answer')
        u2 = Message.objects.create(conversation=conv, role='user', content='Follow-up question')
        a2 = Message.objects.create(conversation=conv, role='assistant', content='Follow-up answer')

        captured = {}

        def fake_stream(model, messages, system_prompt=''):
            captured['messages'] = list(messages)
            return iter([{'chunk': 'Branched reply.', 'done': True, 'metrics': {'total_time': 0.2}}])

        with patch('chat.views.ollama_client.stream_chat', side_effect=fake_stream):
            resp = self.client.post(
                reverse('edit_message_stream', args=[conv.id, u1.id]),
                {'prompt': 'Edited first question'},
                content_type='application/json',
            )
            self.assertEqual(resp.status_code, 200)
            events = [
                json.loads(line[6:])
                for line in b''.join(resp.streaming_content).splitlines()
                if line.startswith(b'data: ')
            ]

        self.assertEqual(events[0]['user_message_id'], u1.id)
        self.assertEqual(captured['messages'], [{'role': 'user', 'content': 'Edited first question'}])

        remaining = list(conv.messages.order_by('created_at', 'pk'))
        self.assertEqual(len(remaining), 2)
        self.assertEqual(remaining[0].id, u1.id)
        self.assertEqual(remaining[0].content, 'Edited first question')
        self.assertEqual(remaining[1].role, 'assistant')
        self.assertEqual(remaining[1].content, 'Branched reply.')
        self.assertFalse(Message.objects.filter(pk__in=[a1.id, u2.id, a2.id]).exists())

    def test_edit_message_guards_and_template_rendering(self):
        from .models import Message

        owner = User.objects.create_user(username='msg_owner')
        other = User.objects.create_user(username='msg_other')
        conv = Conversation.objects.create(user=owner, title='Guard Chat')
        u1 = Message.objects.create(conversation=conv, role='user', content='Hello')
        a1 = Message.objects.create(conversation=conv, role='assistant', content='Hi there')

        self.client.force_login(other)
        self.assertEqual(
            self.client.post(
                reverse('edit_message_stream', args=[conv.id, u1.id]),
                {'prompt': 'Hijack'},
                content_type='application/json',
            ).status_code,
            404,
        )

        self.client.force_login(owner)
        self.assertEqual(
            self.client.post(
                reverse('edit_message_stream', args=[conv.id, a1.id]),
                {'prompt': 'Edit assistant'},
                content_type='application/json',
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(
                reverse('edit_message_stream', args=[conv.id, u1.id]),
                {'prompt': '   '},
                content_type='application/json',
            ).status_code,
            400,
        )
        self.assertTrue(Message.objects.filter(pk=a1.id).exists())

        with patch('chat.views.ollama_client.get_installed_models', return_value=['llama3:latest']), \
             patch('chat.views.ollama_client.check_health', return_value=True):
            detail = self.client.get(reverse('chat_detail', args=[conv.id]))
        self.assertEqual(detail.status_code, 200)
        html = detail.content.decode('utf-8')
        self.assertIn(f'data-message-id="{u1.id}"', html)
        self.assertEqual(html.count('onclick="startEditMessage(this)"'), 1)


class LanHostAccessTests(TestCase):
    def test_lan_ip_host_header_is_accepted(self):
        resp = self.client.get(reverse('login'), HTTP_HOST='192.168.1.50')
        self.assertEqual(resp.status_code, 200)


class DefaultAdminTests(TestCase):
    def test_default_admin_login_and_custom_password_preservation(self):
        from .apps import ensure_default_superuser

        ensure_default_superuser()
        self.assertTrue(self.client.login(username='admin', password='admin'))
        self.client.logout()

        admin_user = User.objects.get(username='admin')
        admin_user.set_unusable_password()
        admin_user.save(update_fields=['password'])
        ensure_default_superuser()
        self.assertTrue(self.client.login(username='admin', password='admin'))
        self.client.logout()

        admin_user.set_password('CustomStrongPass!99')
        admin_user.save(update_fields=['password'])
        ensure_default_superuser()
        self.assertFalse(self.client.login(username='admin', password='admin'))
        self.assertTrue(self.client.login(username='admin', password='CustomStrongPass!99'))


class AirGappedAssetAndFallbackTests(TestCase):
    def test_static_assets_serve_with_valid_mime_types_and_no_cdn(self):
        from django.conf import settings as dj_settings

        for asset_path, expected_mime in [
            ('/static/vendor/marked.min.js', 'javascript'),
            ('/static/vendor/highlight.min.js', 'javascript'),
            ('/static/js/nas-search.js', 'javascript'),
            ('/static/js/chat.js', 'javascript'),
            ('/static/vendor/highlight-dark.min.css', 'text/css'),
            ('/static/css/base.css', 'text/css'),
        ]:
            resp = self.client.get(asset_path)
            self.assertEqual(resp.status_code, 200, f'Failed to serve {asset_path}')
            self.assertIn(expected_mime, resp['Content-Type'])
            b''.join(resp.streaming_content)

        for js_name in ('chat.js', 'nas-search.js'):
            js_source = (Path(dj_settings.BASE_DIR) / 'static' / 'js' / js_name).read_text(encoding='utf-8')
            self.assertNotIn('?.', js_source)
            self.assertNotIn('throwIfAborted', js_source)

    def test_assistant_messages_render_fallback_content_without_external_urls(self):
        from .models import Message

        user = User.objects.create_user(username='offline_viewer')
        self.client.force_login(user)
        conv = Conversation.objects.create(user=user, title='Offline Chat')
        Message.objects.create(conversation=conv, role='user', content='Offline user prompt')
        Message.objects.create(conversation=conv, role='assistant', content='Offline assistant reply text')

        with patch('chat.views.ollama_client.get_installed_models', return_value=['llama3:latest']), \
             patch('chat.views.ollama_client.check_health', return_value=True):
            resp = self.client.get(reverse('chat_detail', args=[conv.id]))

        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')
        self.assertNotRegex(html, r'<(?:script|link)[^>]+https?://')
        self.assertIn('Offline user prompt', html)
        self.assertIn('<div class="rendered-markdown"><p style="white-space: pre-wrap;">Offline assistant reply text</p></div>', html)
        self.assertIn('<textarea class="raw-markdown-data" hidden>Offline assistant reply text</textarea>', html)
        self.assertIn('no-store', resp['Cache-Control'])

    def test_pending_generation_endpoint_and_resume_view(self):
        from .models import Message
        from .views import _ACTIVE_GENERATIONS, _ACTIVE_GENERATIONS_LOCK

        user = User.objects.create_user(username='switch_user')
        self.client.force_login(user)
        conv = Conversation.objects.create(user=user, title='Switching Chat')
        u1 = Message.objects.create(conversation=conv, role='user', content='Tell me about Mahatma Gandhi')

        with _ACTIVE_GENERATIONS_LOCK:
            _ACTIVE_GENERATIONS[str(conv.id)] = {
                'token': 'test-token',
                'user_message_id': u1.id,
                'chunks': ['Mahatma ', 'Gandhi was '],
                'done': False,
            }
        try:
            with patch('chat.views.ollama_client.get_installed_models', return_value=['llama3:latest']), \
                 patch('chat.views.ollama_client.check_health', return_value=True):
                page = self.client.get(reverse('chat_detail', args=[conv.id]))
            self.assertEqual(page.status_code, 200)
            html = page.content.decode('utf-8')
            self.assertIn('id="pendingAssistantRow"', html)
            self.assertIn('Mahatma Gandhi was ', html)

            pending_resp = self.client.get(reverse('conversation_pending_api', args=[conv.id]))
            self.assertEqual(pending_resp.status_code, 200)
            self.assertEqual(pending_resp.json()['pending'], True)
            self.assertEqual(pending_resp.json()['content'], 'Mahatma Gandhi was ')
        finally:
            with _ACTIVE_GENERATIONS_LOCK:
                _ACTIVE_GENERATIONS.pop(str(conv.id), None)

        Message.objects.create(conversation=conv, role='assistant', content='Full saved Gandhi biography.')
        done_resp = self.client.get(reverse('conversation_pending_api', args=[conv.id]))
        self.assertEqual(done_resp.status_code, 200)
        self.assertEqual(done_resp.json()['pending'], False)
        self.assertEqual(done_resp.json()['content'], 'Full saved Gandhi biography.')


class WeeklyReportTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='weekly_tester', first_name='Rajesh', last_name='Sharma')
        self.client.force_login(self.user)

    def test_intent_detection_and_zero_required_fields(self):
        from .agents.keyword_detector import detect_document_type
        from .agents.orchestrator import start_document_session

        detected, confidence = detect_document_type(
            'Prepare weekly update for Cdr HQ FE&M on SCRI visits and IR&D projects'
        )
        self.assertEqual(detected, 'weekly_report')
        self.assertGreater(confidence, 0.0)

        session = start_document_session(
            self.user,
            doc_type='weekly_report',
            initial_message='weekly update for Cdr HQ FE&M',
        )
        self.assertEqual(session['doc_type'], 'weekly_report')
        self.assertEqual(session['missing_fields'], [])
        self.assertTrue(session['ready'])

    def test_profile_weekly_defaults_persist_and_populate_session(self):
        from .models import UserProfile
        from .agents.orchestrator import start_document_session

        resp = self.client.post(
            '/api/profile/update/',
            data=json.dumps({
                'first_name': 'Rajesh',
                'last_name': 'Sharma',
                'rank': 'Colonel',
                'appointment': 'OIC, SCRI',
                'authority': 'For Cdr',
                'department': 'FAC OF ELECT & MECH ENGG (SCRI)',
                'default_letterhead': 'feme_scri',
                'default_unit_code': 'SCRI',
                'default_weekly_to': 'HQ FE&M',
                'default_tele': '7532',
                'employee_id': 'IC-55123',
                'signature_style': 'military',
            }),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body['status'], 'ok')
        self.assertEqual(body['profile']['default_letterhead'], 'feme_scri')
        self.assertEqual(body['profile']['default_unit_code'], 'SCRI')
        self.assertEqual(body['profile']['default_weekly_to'], 'HQ FE&M')
        self.assertEqual(body['profile']['default_tele'], '7532')

        prof = UserProfile.objects.get(user=self.user)
        self.assertEqual(prof.default_unit_code, 'SCRI')

        session = start_document_session(self.user, doc_type='weekly_report', initial_message='')
        auto = session['collected_fields']
        self.assertEqual(auto['letterhead_preset'], 'feme_scri')
        self.assertEqual(auto['unit_code'], 'SCRI')
        self.assertEqual(auto['to_name'], 'HQ FE&M')
        self.assertEqual(auto['tele'], '7532')

    def test_zero_field_generation_docx_pdf_fallback_encryption_edit_and_revise(self):
        import io
        import os
        import docx
        from PyPDF2 import PdfReader
        from .models import GeneratedDocument

        # 1. Zero-field generation (all fields optional)
        gen_empty = self.client.post(
            '/api/agent/generate/',
            data=json.dumps({'doc_type': 'weekly_report', 'collected_fields': {}}),
            content_type='application/json',
        )
        self.assertEqual(gen_empty.status_code, 200)
        empty_doc = gen_empty.json()['document']
        self.assertEqual(empty_doc['doc_type'], 'weekly_report')
        self.assertIn('WEEKLY UPDATE', empty_doc['title'].upper())
        empty_record = GeneratedDocument.objects.get(id=empty_doc['document_id'])
        self.addCleanup(lambda p=empty_record.file.path: os.path.exists(p) and os.remove(p))
        self.assertTrue(os.path.exists(empty_record.file.path))

        # 2. Hierarchical content generation + DOCX XML verification
        gen_hier = self.client.post(
            '/api/agent/generate/',
            data=json.dumps({
                'doc_type': 'weekly_report',
                'collected_fields': {
                    'letterhead_preset': 'feme_scri',
                    'unit_code': 'SCRI',
                    'to_name': 'HQ FE&M',
                    'tele': '7532',
                    'from_date': '08 Dec 2026',
                    'to_date': '15 Dec 2026',
                    'from_name': 'Rajesh Sharma',
                    'from_rank': 'Colonel',
                    'from_appointment': 'OIC, SCRI',
                    'from_authority': 'For Cdr',
                    'key_points': (
                        '1. Visits: Delegation from DIAT Pune visited SCRI on 10 Dec 2026.\n'
                        '2. IR&D Projects: Ongoing field evaluation of tactical bridge sensors.\n'
                        '2.1 Field Trials: Conducted calibration trials at CME range.\n'
                        '2.1.1 Telemetry Check: Verified encrypted radio link at 2.4 km.\n'
                        '(a) Nodal Officers: Representatives from FE&M and SCRI attended.'
                    ),
                },
            }),
            content_type='application/json',
        )
        self.assertEqual(gen_hier.status_code, 200)
        hier_id = gen_hier.json()['document']['document_id']
        hier_record = GeneratedDocument.objects.get(id=hier_id)
        self.addCleanup(lambda p=hier_record.file.path: os.path.exists(p) and os.remove(p))

        parsed_doc = docx.Document(hier_record.file.path)
        para_texts = [p.text.strip() for p in parsed_doc.paragraphs if p.text.strip()]
        self.assertTrue(any('WEEKLY UPDATE SCRI: FROM 08 DEC TO 15 DEC 26' in t for t in para_texts))

        sub_2_1 = next(p for p in parsed_doc.paragraphs if p.text.strip().startswith('2.1 '))
        sub_2_1_1 = next(p for p in parsed_doc.paragraphs if p.text.strip().startswith('2.1.1 '))
        self.assertIsNotNone(sub_2_1.paragraph_format.left_indent)
        self.assertIsNotNone(sub_2_1_1.paragraph_format.left_indent)
        self.assertGreater(sub_2_1_1.paragraph_format.left_indent, sub_2_1.paragraph_format.left_indent)
        self.assertTrue(any(r.bold for r in sub_2_1.runs if 'Field Trials:' in r.text or '2.1' in r.text))

        # 3. PyMuPDF PDF export
        pdf_ok = self.client.get(f'/api/documents/{hier_id}/pdf/?preview=1')
        self.assertEqual(pdf_ok.status_code, 200)
        self.assertTrue(pdf_ok.content.startswith(b'%PDF-'))

        # 4. Pure-Python PDF fallback (without PyMuPDF)
        with patch('chat.document_engine.pdf_builder.fitz', None):
            pdf_fallback = self.client.get(f'/api/documents/{hier_id}/pdf/?preview=1')
        self.assertEqual(pdf_fallback.status_code, 200)
        self.assertTrue(pdf_fallback.content.startswith(b'%PDF-'))

        # 5. Encrypted PDF export
        pdf_enc = self.client.get(f'/api/documents/{hier_id}/pdf/?passcode=1234')
        self.assertEqual(pdf_enc.status_code, 200)
        reader = PdfReader(io.BytesIO(pdf_enc.content))
        self.assertTrue(reader.is_encrypted)
        self.assertEqual(reader.decrypt('1234'), 1)

        # 6. Edit endpoint & offline Revise endpoint
        edit_resp = self.client.post(
            f'/api/documents/{hier_id}/update-text/',
            data=json.dumps({
                'content': '1. Visits: Updated inspection summary for HQ FE&M.',
                'fields': {'unit_code': 'SCRI', 'tele': '7532'},
            }),
            content_type='application/json',
        )
        self.assertEqual(edit_resp.status_code, 200)
        hier_record.refresh_from_db()
        self.assertIn('Updated inspection summary', hier_record.generated_content)

        with patch('chat.agents.content_generator.ollama_client.check_health', return_value=False):
            revise_resp = self.client.post(
                f'/api/agent/revise/{hier_id}/',
                data=json.dumps({'comment': 'Add brief note on upcoming industry webinar'}),
                content_type='application/json',
            )
        self.assertEqual(revise_resp.status_code, 200)
        self.assertTrue(revise_resp.json()['document']['generated_content'])

    def test_chat_home_renders_weekly_report_ui_and_presets(self):
        resp = self.client.get('/')
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')
        self.assertIn("startDocumentCreation('weekly_report')", html)
        self.assertIn('data-type="weekly_report"', html)
        self.assertIn('id="sarvatra-presets"', html)
        self.assertIn('id="profLetterhead"', html)
        self.assertIn('id="profUnitCode"', html)
        self.assertIn('id="profWeeklyTo"', html)
        self.assertIn('id="profTele"', html)
        self.assertIn('feme_scri', html)

        types_resp = self.client.get('/api/templates/')
        self.assertEqual(types_resp.status_code, 200)
        weekly_meta = next(t for t in types_resp.json()['document_types'] if t['type'] == 'weekly_report')
        self.assertEqual(weekly_meta['required_fields'], {})
