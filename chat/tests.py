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
