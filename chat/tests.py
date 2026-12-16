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
        with patch('chat.agents.content_generator.ollama_client.check_health', return_value=False):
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
        with patch('chat.agents.content_generator.ollama_client.check_health', return_value=False):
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


class OptionalDocumentFieldsTests(TestCase):
    def test_all_document_types_generate_with_no_mandatory_fields(self):
        from django.conf import settings as dj_settings

        js_source = (Path(dj_settings.BASE_DIR) / 'static' / 'js' / 'chat.js').read_text(encoding='utf-8')
        self.assertNotIn('input.required = true', js_source)

        user = User.objects.create_user(username='optional_doc_user')
        self.client.force_login(user)

        doc_types = [
            'formal_letter', 'office_memo', 'meeting_minutes',
            'office_note', 'office_order', 'technical_report', 'leave_application', 'weekly_report',
        ]
        with tempfile.TemporaryDirectory() as media, self.settings(MEDIA_ROOT=media), \
             patch('chat.agents.content_generator.ollama_client.check_health', return_value=False):
            for doc_type in doc_types:
                start_resp = self.client.post(
                    reverse('start_document_session_api'),
                    {'doc_type': doc_type, 'initial_message': ''},
                    content_type='application/json',
                )
                self.assertEqual(start_resp.status_code, 200)
                self.assertEqual(start_resp.json()['missing_fields'], [])
                self.assertTrue(start_resp.json()['ready'])

                gen_resp = self.client.post(
                    reverse('generate_document_api'),
                    {'doc_type': doc_type, 'collected_fields': {}},
                    content_type='application/json',
                )
                self.assertEqual(gen_resp.status_code, 200, f'Failed for {doc_type}: {gen_resp.content}')
                doc_id = gen_resp.json()['document']['document_id']
                dl_resp = self.client.get(reverse('download_document_api', args=[doc_id]))
                self.assertEqual(dl_resp.status_code, 200)
                b''.join(dl_resp.streaming_content)
                dl_resp.close()
                pdf_resp = self.client.get(reverse('download_pdf_api', args=[doc_id]) + '?decrypted=1')
                self.assertEqual(pdf_resp.status_code, 200)
                pdf_resp.close()


class FieldSuggestionTests(TestCase):
    def test_profile_isolation_and_default_seeding(self):
        from .models import FieldSuggestion, UserProfile

        user_a = User.objects.create_user(username='officer_alpha')
        user_b = User.objects.create_user(username='officer_bravo')

        self.client.force_login(user_a)
        resp_a = self.client.get(reverse('list_field_suggestions_api'))
        self.assertEqual(resp_a.status_code, 200)
        data_a = resp_a.json()
        self.assertIn('recipient', data_a['suggestions'])
        self.assertTrue(len(data_a['suggestions']['recipient']) > 0)
        self.assertTrue(UserProfile.objects.get(user=user_a).defaults_seeded)

        # User A adds a custom recipient; User B must never see it
        add_resp = self.client.post(
            reverse('add_field_suggestion_api'),
            {'category': 'recipient', 'value': 'Alpha Confidential Unit', 'is_pinned': False},
            content_type='application/json',
        )
        self.assertEqual(add_resp.status_code, 200)

        self.client.force_login(user_b)
        resp_b = self.client.get(reverse('list_field_suggestions_api'))
        self.assertEqual(resp_b.status_code, 200)
        b_values = [item['value'] for item in resp_b.json()['suggestions']['recipient']]
        self.assertIn('The Commandant, CME Pune', b_values)
        self.assertNotIn('Alpha Confidential Unit', b_values)

    def test_frecency_and_doc_type_context_ranking(self):
        from datetime import timedelta
        from django.utils import timezone
        from .models import FieldSuggestion

        user = User.objects.create_user(username='rank_tester')
        self.client.force_login(user)
        # Trigger default seeding first
        self.client.get(reverse('list_field_suggestions_api'))

        now = timezone.now()
        # Alphabetically earlier ("AAA...") but old and used once
        FieldSuggestion.objects.create(
            user=user,
            category='recipient',
            value='AAA Legacy Office',
            normalized_value='aaa legacy office',
            use_count=1,
            last_used_at=now - timedelta(days=90),
            doc_type_counts={'office_memo': 1},
        )
        # High recent use + formal_letter context
        FieldSuggestion.objects.create(
            user=user,
            category='recipient',
            value='ZZZ Command Signals',
            normalized_value='zzz command signals',
            use_count=6,
            last_used_at=now - timedelta(hours=1),
            doc_type_counts={'formal_letter': 5},
        )
        # High total count (12) but context is leave_application
        FieldSuggestion.objects.create(
            user=user,
            category='recipient',
            value='MMM Quartermaster Branch',
            normalized_value='mmm quartermaster branch',
            use_count=8,
            last_used_at=now - timedelta(hours=1),
            doc_type_counts={'leave_application': 8},
        )

        resp_letter = self.client.get(reverse('list_field_suggestions_api') + '?category=recipient&doc_type=formal_letter')
        vals_letter = [x['value'] for x in resp_letter.json()['suggestions']['recipient']]
        self.assertLess(vals_letter.index('ZZZ Command Signals'), vals_letter.index('AAA Legacy Office'))

        resp_leave = self.client.get(reverse('list_field_suggestions_api') + '?category=recipient&doc_type=leave_application')
        vals_leave = [x['value'] for x in resp_leave.json()['suggestions']['recipient']]
        self.assertLess(vals_leave.index('MMM Quartermaster Branch'), vals_leave.index('ZZZ Command Signals'))

    def test_auto_learn_on_generate_and_profile_crud(self):
        from .models import FieldSuggestion

        user = User.objects.create_user(username='gen_learner')
        self.client.force_login(user)

        with tempfile.TemporaryDirectory() as media, self.settings(MEDIA_ROOT=media), \
             patch('chat.agents.content_generator.ollama_client.check_health', return_value=False):
            gen_resp = self.client.post(
                reverse('generate_document_api'),
                {
                    'doc_type': 'office_memo',
                    'collected_fields': {
                        'to_name': 'Chief Instructor, FCE',
                        'cc_list': 'Registrar CME, OIC Labs',
                        'subject': 'Quarterly Equipment Audit',
                        'station': 'CME Pune',
                    },
                },
                content_type='application/json',
            )
            self.assertEqual(gen_resp.status_code, 200)
            doc_id = gen_resp.json()['document']['document_id']
            # Ensure generated files cleanup on Windows before TemporaryDirectory exits
            dl_resp = self.client.get(reverse('download_document_api', args=[doc_id]))
            b''.join(dl_resp.streaming_content)
            dl_resp.close()

        list_resp = self.client.get(reverse('list_field_suggestions_api')).json()['suggestions']
        rec_vals = [x['value'] for x in list_resp['recipient']]
        cc_vals = [x['value'] for x in list_resp['cc_distribution']]
        subj_vals = [x['value'] for x in list_resp['subject']]
        self.assertIn('Chief Instructor, FCE', rec_vals)
        self.assertIn('Registrar CME', cc_vals)
        self.assertIn('OIC Labs', cc_vals)
        self.assertIn('Quarterly Equipment Audit', subj_vals)

        # Edit, pin, and delete an item via Profile Manager APIs
        target = next(x for x in list_resp['subject'] if x['value'] == 'Quarterly Equipment Audit')
        upd_resp = self.client.post(
            reverse('update_field_suggestion_api', args=[target['id']]),
            {'value': 'Annual Equipment Audit', 'is_pinned': True},
            content_type='application/json',
        )
        self.assertEqual(upd_resp.status_code, 200)
        self.assertEqual(upd_resp.json()['suggestion']['value'], 'Annual Equipment Audit')
        self.assertTrue(upd_resp.json()['suggestion']['is_pinned'])

        del_resp = self.client.post(reverse('delete_field_suggestion_api', args=[target['id']]))
        self.assertEqual(del_resp.status_code, 200)
        self.assertFalse(FieldSuggestion.objects.filter(id=target['id']).exists())

    def test_admin_shared_defaults_and_non_admin_restriction(self):
        from .models import FieldSuggestion

        admin_user = User.objects.create_superuser(username='cmd_admin', password='pw', email='a@b.c')
        regular_user = User.objects.create_user(username='std_officer')

        # Non-admin trying to create is_global=True is rejected
        self.client.force_login(regular_user)
        forb_resp = self.client.post(
            reverse('add_field_suggestion_api'),
            {'category': 'venue', 'value': 'Unauthorized Hall', 'is_global': True},
            content_type='application/json',
        )
        self.assertEqual(forb_resp.status_code, 403)

        # Admin creates shared CME-wide default
        self.client.force_login(admin_user)
        ok_resp = self.client.post(
            reverse('add_field_suggestion_api'),
            {'category': 'venue', 'value': 'CME Main Auditorium', 'is_global': True, 'is_pinned': True},
            content_type='application/json',
        )
        self.assertEqual(ok_resp.status_code, 200)
        global_id = ok_resp.json()['suggestion']['id']
        self.assertTrue(ok_resp.json()['suggestion']['is_global'])

        # Regular user sees shared default but cannot edit/delete it
        self.client.force_login(regular_user)
        reg_list = self.client.get(reverse('list_field_suggestions_api') + '?category=venue').json()['suggestions']['venue']
        self.assertTrue(any(x['value'] == 'CME Main Auditorium' and x['is_global'] for x in reg_list))

        edit_forb = self.client.post(
            reverse('update_field_suggestion_api', args=[global_id]),
            {'value': 'Hacked Auditorium'},
            content_type='application/json',
        )
        self.assertEqual(edit_forb.status_code, 403)
        del_forb = self.client.post(reverse('delete_field_suggestion_api', args=[global_id]))
        self.assertEqual(del_forb.status_code, 403)

        # Using shared default creates a personal shadow copy rather than mutating the global row for everyone
        with tempfile.TemporaryDirectory() as media, self.settings(MEDIA_ROOT=media), \
             patch('chat.agents.content_generator.ollama_client.check_health', return_value=False):
            self.client.post(
                reverse('generate_document_api'),
                {'doc_type': 'meeting_minutes', 'collected_fields': {'venue': 'CME Main Auditorium'}},
                content_type='application/json',
            )
        global_obj = FieldSuggestion.objects.get(id=global_id)
        self.assertEqual(global_obj.use_count, 0)
        self.assertTrue(FieldSuggestion.objects.filter(user=regular_user, category='venue', value='CME Main Auditorium').exists())


class StandalonePromptAndStudioUiTests(TestCase):
    def test_unordered_prompt_extraction_for_multiple_doc_types(self):
        from .agents.field_extractor import parse_natural_prompt_to_fields

        # Reasoning ("because ...") placed BEFORE addressee ("to ...") and CC/enclosures
        letter_prompt = (
            "because 3 CNC machines broke down yesterday and trainees cannot practice, "
            "please send to Commandant CME regarding urgent workshop CNC repair, "
            "cc Quartermaster Branch and IT Cell, enclosing vendor inspection report, "
            "action required before 20 Dec 2026"
        )
        parsed = parse_natural_prompt_to_fields(letter_prompt, 'formal_letter')
        self.assertEqual(parsed.get('to_name'), 'Commandant CME')
        self.assertEqual(parsed.get('subject'), 'Urgent Workshop CNC Repair')
        self.assertEqual(parsed.get('cc_list'), 'Quartermaster Branch, IT Cell')
        self.assertEqual(parsed.get('enclosures'), 'vendor inspection report')
        self.assertEqual(parsed.get('action_required'), '20 Dec 2026')
        self.assertIn('CNC machines broke down', parsed.get('key_points', ''))

        # Unordered leave prompt
        leave_prompt = (
            "because I have family dental surgery in Pune, Major Verma will cover my duties, "
            "Casual Leave from 22 Dec 2026 to 24 Dec 2026, staying at Pune Officers Mess"
        )
        leave_fields = parse_natural_prompt_to_fields(leave_prompt, 'leave_application')
        self.assertEqual(leave_fields.get('leave_type'), 'Casual Leave')
        self.assertEqual(leave_fields.get('from_date'), '22 Dec 2026')
        self.assertEqual(leave_fields.get('to_date'), '24 Dec 2026')
        self.assertEqual(leave_fields.get('relieving_officer'), 'Major Verma')
        self.assertEqual(leave_fields.get('station_address'), 'Pune Officers Mess')

    def test_generate_document_api_with_standalone_prompt_and_ui_controls(self):
        from .models import FieldSuggestion

        user = User.objects.create_user(username='prompt_user')
        self.client.force_login(user)

        with patch('chat.views.ollama_client.get_installed_models', return_value=['llama3:latest']), \
             patch('chat.views.ollama_client.check_health', return_value=False):
            home_html = self.client.get(reverse('chat_home')).content.decode('utf-8')
        self.assertIn('id="studioSidebarResizer"', home_html)
        self.assertIn('id="btnStudioSidebarToggle"', home_html)
        self.assertIn('id="btnStudioSidebarExpand"', home_html)
        self.assertIn('id="docRegenerateComment"', home_html)

        with tempfile.TemporaryDirectory() as media, self.settings(MEDIA_ROOT=media), \
             patch('chat.agents.content_generator.ollama_client.check_health', return_value=False):
            resp = self.client.post(
                reverse('generate_document_api'),
                {
                    'doc_type': 'formal_letter',
                    'collected_fields': {},
                    'prompt_instruction': (
                        "because the radar simulator power unit failed during lab drills, "
                        "write to Head of Faculty (CME-IT) about urgent simulator overhaul, "
                        "cc Adjutant Branch"
                    ),
                },
                content_type='application/json',
            )
            self.assertEqual(resp.status_code, 200)
            doc = resp.json()['document']
            self.assertEqual(doc['fields'].get('to_name'), 'Head of Faculty (CME-IT)')
            self.assertEqual(doc['fields'].get('cc_list'), 'Adjutant Branch')
            self.assertIn('simulator overhaul', doc['fields'].get('subject', '').lower())

            # Verify DOCX embeds extracted To and Subject
            dl_resp = self.client.get(reverse('download_document_api', args=[doc['document_id']]))
            self.assertEqual(dl_resp.status_code, 200)
            with ZipFile(io.BytesIO(b''.join(dl_resp.streaming_content))) as word:
                xml_text = ' '.join(ElementTree.fromstring(word.read('word/document.xml')).itertext())
            dl_resp.close()
            self.assertIn('Head of Faculty (CME-IT)', xml_text)
            self.assertIn('Adjutant Branch', xml_text)

            # Manual field value is never overwritten by prompt extraction
            resp_manual = self.client.post(
                reverse('generate_document_api'),
                {
                    'doc_type': 'formal_letter',
                    'collected_fields': {'to_name': 'Explicit Officer Override'},
                    'prompt_instruction': 'send to Someone Else regarding Radar Test',
                },
                content_type='application/json',
            )
            self.assertEqual(resp_manual.status_code, 200)
            self.assertEqual(resp_manual.json()['document']['fields'].get('to_name'), 'Explicit Officer Override')

        # Auto-learned extracted subject should now exist in FieldSuggestion
        self.assertTrue(
            FieldSuggestion.objects.filter(user=user, category='subject', value__icontains='simulator overhaul').exists()
        )

    def test_smart_hod_and_shorthand_resolution_from_dropdown_and_prompt(self):
        from .field_suggestions import upsert_suggestion

        user_a = User.objects.create_user(username='hod_prompt_a')
        user_b = User.objects.create_user(username='hod_prompt_b')
        upsert_suggestion(user_a, 'recipient', 'HOD Robotics Engineering', is_pinned=False)
        self.client.force_login(user_a)

        with tempfile.TemporaryDirectory() as media, self.settings(MEDIA_ROOT=media), \
             patch('chat.agents.content_generator.ollama_client.check_health', return_value=False):
            # 1. 'to hod' + server/network/IT context -> Head of Faculty (CME-IT)
            r1 = self.client.post(
                reverse('generate_document_api'),
                {
                    'doc_type': 'formal_letter',
                    'collected_fields': {},
                    'prompt_instruction': 'send to hod because the computer server network is down, cc qm and it',
                },
                content_type='application/json',
            )
            self.assertEqual(r1.status_code, 200)
            f1 = r1.json()['document']['fields']
            self.assertEqual(f1.get('to_name'), 'Head of Faculty (CME-IT)')
            self.assertEqual(f1.get('cc_list'), 'Quartermaster Branch, IT Cell, CME')

            # 2. 'to hod' + CNC/workshop mechanical context -> Head of Faculty (FEME)
            r2 = self.client.post(
                reverse('generate_document_api'),
                {
                    'doc_type': 'formal_letter',
                    'collected_fields': {},
                    'prompt_instruction': 'write to hod regarding CNC lathe workshop calibration',
                },
                content_type='application/json',
            )
            self.assertEqual(r2.status_code, 200)
            self.assertEqual(r2.json()['document']['fields'].get('to_name'), 'Head of Faculty (FEME)')

            # 3. 'to hod' + custom user dropdown 'HOD Robotics Engineering' -> picks custom entry
            r3 = self.client.post(
                reverse('generate_document_api'),
                {
                    'doc_type': 'formal_letter',
                    'collected_fields': {},
                    'prompt_instruction': 'send to hod about robotics lab sensor upgrade',
                },
                content_type='application/json',
            )
            self.assertEqual(r3.status_code, 200)
            self.assertEqual(r3.json()['document']['fields'].get('to_name'), 'HOD Robotics Engineering')

            # 4. Specific unknown designation like 'Brigadier Verma' is NOT overwritten
            r4 = self.client.post(
                reverse('generate_document_api'),
                {
                    'doc_type': 'formal_letter',
                    'collected_fields': {},
                    'prompt_instruction': 'send to Brigadier Verma regarding inspection visit',
                },
                content_type='application/json',
            )
            self.assertEqual(r4.status_code, 200)
            self.assertEqual(r4.json()['document']['fields'].get('to_name'), 'Brigadier Verma')

        # 5. Profile isolation: user_b must NOT resolve 'to hod' with robotics context to user_a's private option
        self.client.force_login(user_b)
        with tempfile.TemporaryDirectory() as media, self.settings(MEDIA_ROOT=media), \
             patch('chat.agents.content_generator.ollama_client.check_health', return_value=False):
            rb = self.client.post(
                reverse('generate_document_api'),
                {
                    'doc_type': 'formal_letter',
                    'collected_fields': {},
                    'prompt_instruction': 'send to hod about robotics lab sensor upgrade',
                },
                content_type='application/json',
            )
            self.assertEqual(rb.status_code, 200)
            to_b = rb.json()['document']['fields'].get('to_name', '')
            self.assertNotEqual(to_b, 'HOD Robotics Engineering')
            self.assertTrue(to_b.startswith('Head of Faculty ('))

    def test_polished_subject_handles_typos_stopwords_and_ai_subject_line(self):
        user = User.objects.create_user(username='subj_polisher')
        self.client.force_login(user)

        messy_prompt = 'sned ot hod for requesting new lab pc with rtx 4070ti or powerfull make it formal'

        # 1. Offline mode (typed in Directives directly, empty To & Subject): resolves To and formalizes Subject
        with tempfile.TemporaryDirectory() as media, self.settings(MEDIA_ROOT=media), \
             patch('chat.agents.content_generator.ollama_client.check_health', return_value=False):
            r_off = self.client.post(
                reverse('generate_document_api'),
                {
                    'doc_type': 'formal_letter',
                    'collected_fields': {'key_points': messy_prompt},
                },
                content_type='application/json',
            )
            self.assertEqual(r_off.status_code, 200)
            f_off = r_off.json()['document']['fields']
            self.assertEqual(f_off.get('to_name'), 'Head of Faculty (CME-IT)')
            subj_off = f_off.get('subject', '')
            self.assertNotIn('sned', subj_off.lower())
            self.assertNotIn('hod', subj_off.lower())
            self.assertNotIn('make it formal', subj_off.lower())
            self.assertFalse(subj_off.lower().endswith(' with'))
            self.assertIn('Lab PC', subj_off)

        # 2. Online mode: consumes AI SUBJECT_LINE header and strips it from generated body
        stream_chunks = [
            {'chunk': 'SUBJECT_LINE: Procurement of High-Performance Laboratory PCs with RTX 4070Ti\n\n1. It is submitted that the existing lab PCs require replacement.', 'done': True},
        ]
        with tempfile.TemporaryDirectory() as media, self.settings(MEDIA_ROOT=media), \
             patch('chat.agents.content_generator.ollama_client.get_installed_models', return_value=['gemma:latest']), \
             patch('chat.agents.content_generator.ollama_client.check_health', return_value=True), \
             patch('chat.agents.content_generator.ollama_client.stream_chat', return_value=iter(stream_chunks)):
            r_on = self.client.post(
                reverse('generate_document_api'),
                {
                    'doc_type': 'formal_letter',
                    'collected_fields': {},
                    'prompt_instruction': messy_prompt,
                    'model_name': 'gemma:latest',
                },
                content_type='application/json',
            )
            self.assertEqual(r_on.status_code, 200)
            doc_on = r_on.json()['document']
            self.assertEqual(doc_on['fields'].get('to_name'), 'Head of Faculty (CME-IT)')
            self.assertEqual(
                doc_on['fields'].get('subject'),
                'Procurement of High-Performance Laboratory PCs with RTX 4070Ti',
            )
            self.assertNotIn('SUBJECT_LINE:', doc_on['generated_content'])
            self.assertTrue(doc_on['generated_content'].startswith('1.'))


class ProductivityCarryForwardAndViewerTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='prod_tester', first_name='Eashwar', last_name='Venkatesh')
        self.other_user = User.objects.create_user(username='other_prod_tester')
        self.client.force_login(self.user)

    def test_reference_auto_increment_and_since_last_report_dates(self):
        from .agents.orchestrator import increment_reference_number, start_document_session
        from .document_engine.presets import compute_reporting_period_dates
        from .models import GeneratedDocument

        self.assertEqual(increment_reference_number('007/SCRI/RR/136/EM'), '007/SCRI/RR/137/EM')
        self.assertEqual(increment_reference_number('CME/CEW/2026/0004'), 'CME/CEW/2026/0005')

        GeneratedDocument.objects.create(
            user=self.user,
            document_type='weekly_report',
            title='WEEKLY UPDATE SCRI: FROM 03 DEC TO 10 DEC 26',
            fields_json=json.dumps({
                'reference_number': '007/SCRI/RR/136/EM',
                'from_date': '03 Dec 2026',
                'to_date': '10 Dec 2026',
                'unit_code': 'SCRI',
            }),
            generated_content='1. Weekly update of SCRI given in succeeding paras.\n2. IR&D Projects.',
        )

        session = start_document_session(self.user, 'weekly_report', '')
        self.assertEqual(session['auto_filled']['reference_number'], '007/SCRI/RR/137/EM')
        self.assertEqual(session['auto_filled']['last_weekly_to_date'], '10 Dec 2026')

        f_dt, t_dt = compute_reporting_period_dates('Since Last Report', ref_date='16 Dec 2026', last_to_date='10 Dec 2026')
        self.assertEqual((f_dt, t_dt), ('10 Dec 2026', '16 Dec 2026'))

    def test_previous_weeks_list_and_standalone_view_tab(self):
        from .models import GeneratedDocument

        doc1 = GeneratedDocument.objects.create(
            user=self.user,
            document_type='weekly_report',
            title='WEEKLY UPDATE SCRI: FROM 26 NOV TO 03 DEC 26',
            fields_json=json.dumps({'reference_number': '007/SCRI/RR/135/EM', 'from_date': '26 Nov 2026', 'to_date': '03 Dec 2026'}),
            generated_content='1. Weekly update of SCRI given in succeeding paras.\n2. RATS trials.',
        )
        doc2 = GeneratedDocument.objects.create(
            user=self.user,
            document_type='weekly_report',
            title='WEEKLY UPDATE SCRI: FROM 03 DEC TO 10 DEC 26',
            fields_json=json.dumps({'reference_number': '007/SCRI/RR/136/EM', 'from_date': '03 Dec 2026', 'to_date': '10 Dec 2026'}),
            generated_content='1. Weekly update of SCRI given in succeeding paras.\n2. CMR tank passes.',
        )
        locked_doc = GeneratedDocument.objects.create(
            user=self.user,
            document_type='weekly_report',
            title='Locked Secret Update',
            fields_json=json.dumps({'reference_number': '007/SCRI/RR/137/EM'}),
            generated_content='Secret body should stay hidden',
        )
        locked_doc.set_lock_pin('4321', hint='Test PIN')

        list_resp = self.client.get('/api/documents/?doc_type=weekly_report&include_content=1')
        self.assertEqual(list_resp.status_code, 200)
        docs = list_resp.json()['documents']
        self.assertEqual(len(docs), 3)
        unlocked_map = {d['id']: d for d in docs}
        self.assertIn('CMR tank passes.', unlocked_map[str(doc2.id)]['generated_content'])
        self.assertIn('RATS trials.', unlocked_map[str(doc1.id)]['generated_content'])
        self.assertNotIn('generated_content', unlocked_map[str(locked_doc.id)])

        # Open unlocked doc in separate tab
        view_resp = self.client.get(reverse('view_document_page', args=[doc2.id]))
        self.assertEqual(view_resp.status_code, 200)
        view_html = view_resp.content.decode('utf-8')
        self.assertIn('CMR tank passes.', view_html)
        self.assertIn(f'/?clone={doc2.id}', view_html)

        # Locked doc prompts for PIN and hides content until unlocked
        locked_resp = self.client.get(reverse('view_document_page', args=[locked_doc.id]))
        self.assertEqual(locked_resp.status_code, 200)
        self.assertNotIn('Secret body should stay hidden', locked_resp.content.decode('utf-8'))
        unlock_resp = self.client.post(reverse('view_document_page', args=[locked_doc.id]), {'pin': '4321'})
        self.assertEqual(unlock_resp.status_code, 200)
        self.assertIn('Secret body should stay hidden', unlock_resp.content.decode('utf-8'))

        # Non-owner gets 404
        self.client.force_login(self.other_user)
        self.assertEqual(self.client.get(reverse('view_document_page', args=[doc1.id])).status_code, 404)

    def test_grouped_suggestions_and_studio_ui_controls_rendered(self):
        sugg_resp = self.client.get(reverse('list_field_suggestions_api'))
        self.assertEqual(sugg_resp.status_code, 200)
        payload = sugg_resp.json()
        self.assertIn('groups', payload)
        group_keys = [g['key'] for g in payload['groups']]
        self.assertEqual(group_keys, ['routing', 'content', 'officer', 'meetings_leave'])

        home_html = self.client.get('/').content.decode('utf-8')
        self.assertIn('id="studioCarryBox"', home_html)
        self.assertIn('id="carryPrevDocSelect"', home_html)
        self.assertIn('id="btnStudioOpenTab"', home_html)
        self.assertIn('id="suggCategoryRail"', home_html)
        self.assertIn('id="suggScopePills"', home_html)

    def test_all_html_handlers_and_weekly_date_helpers_defined_in_js(self):
        import re
        from django.conf import settings as dj_settings

        base_dir = Path(dj_settings.BASE_DIR)
        js_src = (base_dir / 'static' / 'js' / 'chat.js').read_text(encoding='utf-8')
        nas_src = (base_dir / 'static' / 'js' / 'nas-search.js').read_text(encoding='utf-8')
        html_src = (base_dir / 'templates' / 'chat' / 'index.html').read_text(encoding='utf-8')

        self.assertIn('function parseWeeklyDateInput(', js_src)
        self.assertIn('function toggleStudioCarryAccordion(', js_src)

        all_js = js_src + '\n' + nas_src
        defined = set(re.findall(r'(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\(', all_js))
        defined.update(re.findall(r'window\.([A-Za-z_$][\w$]*)\s*=', all_js))

        builtins = {'event', 'if', 'return', 'window', 'this', 'true', 'false'}
        for expr in re.findall(r'on(?:click|change|input|submit|keydown)\s*=\s*"([^"]+)"', html_src):
            for fn in re.findall(r'(?<![.\w$])([A-Za-z_$][\w$]*)\s*\(', expr):
                if fn in builtins or fn.startswith(('stop', 'prevent')):
                    continue
                self.assertIn(fn, defined, f'Missing JS function `{fn}` referenced in HTML handler: {expr}')


class ProductivityUiAndPortableBuildTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='buildtester', password='secret')
        self.client.force_login(self.user)

    def test_noisy_auto_learn_filtered_and_bulk_clear_preserves_defaults(self):
        from .models import FieldSuggestion
        from .field_suggestions import (
            clear_non_default_suggestions,
            is_noisy_auto_learn_value,
            record_field_suggestions_usage,
            upsert_suggestion,
        )

        self.assertTrue(is_noisy_auto_learn_value('subject', 'sned ot hod for pc'))
        self.assertTrue(is_noisy_auto_learn_value('subject', 'please draft a memo for pc'))
        self.assertTrue(is_noisy_auto_learn_value('subject', 'hod requesting lab with 10+ pc with good gpu'))
        self.assertTrue(is_noisy_auto_learn_value('subject', 'X' * 120))
        self.assertFalse(is_noisy_auto_learn_value('subject', 'Procurement of Rugged Workstations'))
        self.assertFalse(is_noisy_auto_learn_value('to', 'HQ ARTRAC Shimla'))

        record_field_suggestions_usage(self.user, 'formal_letter', {
            'subject': 'please draft a memo for pc lab asap',
            'to': 'HQ ARTRAC Shimla',
            'from_name': '[Issuing Officer]',
        })
        self.assertFalse(
            FieldSuggestion.objects.filter(user=self.user, category='subject', value__icontains='please draft').exists()
        )
        self.assertFalse(
            FieldSuggestion.objects.filter(user=self.user, category='from_name', value='[Issuing Officer]').exists()
        )
        self.assertTrue(
            FieldSuggestion.objects.filter(user=self.user, category='recipient', value='HQ ARTRAC Shimla').exists()
        )

        # Add a global default and a personal snippet, then bulk-clear personal entries
        upsert_suggestion(self.user, 'recipient', 'Shared HQ Default', is_global=True, is_default=True)
        upsert_suggestion(self.user, 'section_snippet', '4. Cyber Audit. Audited all standalone terminals.')

        deleted_to = clear_non_default_suggestions(self.user, category='recipient')
        self.assertGreaterEqual(deleted_to, 1)
        self.assertTrue(FieldSuggestion.objects.filter(user__isnull=True, is_default=True, category='recipient', value='Shared HQ Default').exists())
        self.assertFalse(FieldSuggestion.objects.filter(user=self.user, is_default=False, is_pinned=False, category='recipient').exists())

        clear_resp = self.client.post(
            reverse('clear_field_suggestions_api'),
            data=json.dumps({'category': 'section_snippet'}),
            content_type='application/json',
        )
        self.assertEqual(clear_resp.status_code, 200)
        self.assertEqual(clear_resp.json().get('deleted'), 1)

    def test_section_snippet_category_add_and_list(self):
        add_resp = self.client.post(
            reverse('add_field_suggestion_api'),
            data=json.dumps({
                'category': 'section_snippet',
                'value': '3. Lab Trials. Evaluated field sensors on 12 Dec 2026.',
            }),
            content_type='application/json',
        )
        self.assertEqual(add_resp.status_code, 200)
        list_resp = self.client.get(reverse('list_field_suggestions_api'))
        payload = list_resp.json()
        cat_keys = [c['key'] for c in payload.get('categories', [])]
        self.assertIn('section_snippet', cat_keys)
        snippets = payload.get('suggestions', {}).get('section_snippet', [])
        self.assertTrue(any('Lab Trials.' in s['value'] for s in snippets))

    def test_pipe_table_rendering_across_parser_docx_pdf_and_doc_view(self):
        from docx import Document as DocxDocument
        from .document_engine.body_parser import parse_weekly_paragraphs
        from .document_engine.docx_builder import build_document
        from .document_engine.pdf_builder import _build_pdf_pure_python, build_pdf_document
        from .models import GeneratedDocument

        body_with_table = (
            "1. Summary of ongoing equipment procurement at CME.\n"
            "| Ser | Item | Qty | Status |\n"
            "| --- | --- | --- | --- |\n"
            "| 1 | Rugged Workstation | 12 | Delivered |\n"
            "| 2 | Network Switch | 4 | Pending |\n"
            "2. Reference is invited for information."
        )
        parsed = parse_weekly_paragraphs(body_with_table)
        table_blocks = [b for b in parsed if b.get('is_table')]
        self.assertEqual(len(table_blocks), 1)
        self.assertTrue(table_blocks[0]['has_header'])
        self.assertEqual(len(table_blocks[0]['rows']), 3)
        self.assertEqual(table_blocks[0]['rows'][1][1], 'Rugged Workstation')

        fields = {
            'to': 'HQ FE&M',
            'subject': 'WEEKLY UPDATE HQ CME: FROM 08 DEC TO 15 DEC 26',
            'key_points': body_with_table,
            'classification': 'NONE',
            'reference_number': 'CME/01',
            'date': '15 Dec 2026',
            'station': 'CME Pune',
        }
        docx_bytes = build_document('weekly_report', fields, body_with_table)
        loaded_docx = DocxDocument(io.BytesIO(docx_bytes))
        self.assertTrue(any('Rugged Workstation' in cell.text for t in loaded_docx.tables for r in t.rows for cell in r.cells))

        pdf_bytes = build_pdf_document('weekly_report', fields, body_with_table)
        self.assertTrue(pdf_bytes.startswith(b'%PDF-'))

        fallback_pdf = _build_pdf_pure_python('weekly_report', fields, body_with_table)
        self.assertTrue(fallback_pdf.startswith(b'%PDF-'))

        doc_obj = GeneratedDocument.objects.create(
            user=self.user,
            document_type='weekly_report',
            title='Weekly Table Report',
            fields_json=json.dumps({'to': 'HQ FE&M', 'subject': 'Table Report'}),
            generated_content=body_with_table,
        )
        view_resp = self.client.get(reverse('view_document_page', args=[doc_obj.id]))
        self.assertEqual(view_resp.status_code, 200)
        view_html = view_resp.content.decode('utf-8')
        self.assertIn('<table class="dv-table">', view_html)
        self.assertIn('Rugged Workstation', view_html)

    def test_ui_enhancements_no_native_popups_and_portable_build_integrity(self):
        import re
        from unittest.mock import patch
        from django.conf import settings as dj_settings
        import run_desktop

        home_html = self.client.get('/').content.decode('utf-8')
        self.assertIn("startDocumentCreation('leave_application')", home_html)
        self.assertIn('id="studioDocTypeSelect"', home_html)
        self.assertNotIn('doc-type-selector-pills', home_html)
        self.assertIn('id="sidebarDocSearch"', home_html)
        self.assertIn('id="sidebarDocTypePills"', home_html)
        self.assertIn('id="btnClearLearnedSuggestions"', home_html)
        self.assertIn('id="sarvatraConfirmModal"', home_html)

        base_dir = Path(dj_settings.BASE_DIR)
        for rel_js in ('static/js/chat.js', 'static/js/nas-search.js'):
            js_src = (base_dir / rel_js).read_text(encoding='utf-8')
            self.assertNotIn('?.', js_src, f'Optional chaining not allowed in {rel_js}')
            self.assertNotIn('throwIfAborted', js_src, f'throwIfAborted not allowed in {rel_js}')
            self.assertIsNone(re.search(r'(?<![.\w$])alert\s*\(', js_src), f'Native alert() left in {rel_js}')
            self.assertIsNone(re.search(r'(?<![.\w$])confirm\s*\(', js_src), f'Native confirm() left in {rel_js}')

        spec_src = (base_dir / 'OllamaChat.spec').read_text(encoding='utf-8')
        for mod in ('chat.field_suggestions', 'chat.hosted_search', 'chat.agents.orchestrator', 'chat.document_engine.body_parser'):
            self.assertIn(mod, spec_src)
        self.assertIn("os.path.join(BASE_DIR, 'chat', 'migrations')", spec_src)

        for bat_name in ('start_server.bat', 'run_app.bat'):
            bat_src = (base_dir / bat_name).read_text(encoding='utf-8')
            self.assertIn('venv\\Scripts\\python.exe', bat_src)
            self.assertIn('run_desktop.py', bat_src)

        with patch('run_desktop.is_sarvatra_running', return_value=True):
            port, running = run_desktop.resolve_bind_port('0.0.0.0', 80)
            self.assertEqual(port, 80)
            self.assertTrue(running)

        with patch('run_desktop.is_sarvatra_running', return_value=False), \
             patch('run_desktop._can_bind_port', side_effect=lambda h, p: p == 8000):
            port, running = run_desktop.resolve_bind_port('0.0.0.0', 80)
            self.assertEqual(port, 8000)
            self.assertFalse(running)
