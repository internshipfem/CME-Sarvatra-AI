# -*- mode: python ; coding: utf-8 -*-
import os
import sys

block_cipher = None

BASE_DIR = os.path.abspath(SPECPATH)

datas = [
    (os.path.join(BASE_DIR, 'templates'), 'templates'),
    (os.path.join(BASE_DIR, 'static'), 'static'),
    (os.path.join(BASE_DIR, 'chat', 'migrations'), os.path.join('chat', 'migrations')),
]
if os.path.isdir(os.path.join(BASE_DIR, 'staticfiles')):
    datas.append((os.path.join(BASE_DIR, 'staticfiles'), 'staticfiles'))

try:
    from PyInstaller.utils.hooks import collect_submodules
    _chat_submodules = collect_submodules('chat')
    _ollama_submodules = collect_submodules('ollama_web')
except Exception:
    _chat_submodules = []
    _ollama_submodules = []

hiddenimports = sorted(set([
    'chat',
    'chat.apps',
    'chat.models',
    'chat.views',
    'chat.urls',
    'chat.admin',
    'chat.ollama_client',
    'chat.file_parser',
    'chat.forms',
    'chat.field_suggestions',
    'chat.hosted_search',
    'chat.agents',
    'chat.agents.content_generator',
    'chat.agents.field_extractor',
    'chat.agents.keyword_detector',
    'chat.agents.orchestrator',
    'chat.agents.prompts',
    'chat.document_engine',
    'chat.document_engine.body_parser',
    'chat.document_engine.docx_builder',
    'chat.document_engine.pdf_builder',
    'chat.document_engine.presets',
    'chat.document_engine.styles',
    'chat.document_engine.templates',
    'chat.document_engine.templates.base_template',
    'chat.document_engine.templates.extended_templates',
    'chat.document_engine.templates.formal_letter',
    'chat.document_engine.templates.leave_application',
    'chat.document_engine.templates.meeting_minutes',
    'chat.document_engine.templates.office_memo',
    'chat.document_engine.templates.weekly_report',
    'chat.management',
    'chat.management.commands',
    'chat.management.commands.backup_db',
    'ollama_web',
    'ollama_web.urls',
    'ollama_web.wsgi',
    'ollama_web.asgi',
    'ollama_web.settings',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.db.backends.sqlite3',
    'django.core.management.commands.runserver',
    'django.core.management.commands.migrate',
    'django.core.management.commands.collectstatic',
    'requests',
    'PyPDF2',
    'docx',
    'lxml',
    'waitress',
    'PIL',
    'fitz',
    'msoffcrypto',
    'Crypto',
    'olefile',
] + _chat_submodules + _ollama_submodules))

a = Analysis(
    ['run_desktop.py'],
    pathex=[BASE_DIR],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'matplotlib', 'numpy', 'scipy', 'tensorflow', 'tensorboard', 'keras', 'cv2', 'tensorflow_io_gcs_filesystem'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='SarvatraAI',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
