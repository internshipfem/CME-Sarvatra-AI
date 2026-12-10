"""
Management command: python manage.py backup_db
Backs up db.sqlite3 to backups/ directory. Keeps last 7 backups.
Air-gap compliant backup management for CME Pune node.
"""
import os
import sqlite3
from contextlib import closing
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile
from datetime import datetime
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings


class Command(BaseCommand):
    help = 'Save a SQLite snapshot and its media to a private backup ZIP. Keeps the last seven ZIPs.'

    def handle(self, *args, **kwargs):
        db_path = Path(settings.DATABASES['default']['NAME'])
        if not db_path.exists():
            raise CommandError(f'Database file not found at {db_path}')

        backup_dir = db_path.parent / 'backups'
        backup_dir.mkdir(exist_ok=True)

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        dest = backup_dir / f'sarvatra_{timestamp}.zip'

        try:
            with TemporaryDirectory(dir=backup_dir) as workspace:
                working = Path(workspace)
                snapshot = working / 'db.sqlite3'
                with closing(sqlite3.connect(db_path.resolve().as_uri() + '?mode=ro', uri=True)) as source:
                    with closing(sqlite3.connect(snapshot)) as target:
                        source.backup(target)
                media_root = Path(settings.MEDIA_ROOT)
                with ZipFile(working / dest.name, 'w', ZIP_DEFLATED) as archive:
                    archive.write(snapshot, 'db.sqlite3')
                    for file in media_root.rglob('*'):
                        if file.is_file() and not file.is_symlink() and file.resolve().is_relative_to(media_root.resolve()):
                            archive.write(file, Path('media') / file.relative_to(media_root))
                (working / dest.name).replace(dest)
            size_kb = os.path.getsize(dest) / 1024
            self.stdout.write(self.style.SUCCESS(f'[OK] Database backup created: {dest.name} ({size_kb:.1f} KB)'))
        except (OSError, sqlite3.Error) as error:
            raise CommandError(f'Backup failed: {error}') from error

        # Retention policy: Keep only last 7 backups
        backups = sorted(backup_dir.glob('sarvatra_*.zip'))
        while len(backups) > 7:
            oldest = backups.pop(0)
            try:
                oldest.unlink()
                self.stdout.write(f'[Pruned] Removed old database backup: {oldest.name}')
            except Exception:
                pass
