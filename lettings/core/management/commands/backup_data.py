"""Write a compressed JSON backup of all app data and keep the last BACKUP_KEEP days.

    python manage.py backup_data            # writes BACKUP_DIR/lettings-YYYYMMDD-HHMM.json.gz
    python manage.py loaddata <file>        # restore into an empty, migrated database

Uploaded files (leases, bills, photos) live in MEDIA_ROOT on the same volume and aren't included.
The site admin can download backups from /accounts/backups/ to keep a copy off Railway.
"""

import gzip
import io
import time
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.utils import timezone

EXCLUDE = ["contenttypes", "auth.permission", "sessions", "admin.logentry"]


class Command(BaseCommand):
    help = "Back up all app data to a gzipped JSON file."

    def handle(self, *args, **options):
        folder = Path(settings.BACKUP_DIR)
        folder.mkdir(parents=True, exist_ok=True)
        name = f"lettings-{timezone.localtime():%Y%m%d-%H%M}.json.gz"
        buffer = io.StringIO()
        call_command("dumpdata", natural_foreign=True, exclude=EXCLUDE, indent=None, stdout=buffer)
        tmp = folder / (name + ".part")
        with gzip.open(tmp, "wt", encoding="utf-8") as fh:
            fh.write(buffer.getvalue())
        tmp.rename(folder / name)
        cutoff = time.time() - settings.BACKUP_KEEP * 86400
        removed = 0
        for old in folder.glob("lettings-*.json.gz"):
            if old.stat().st_mtime < cutoff:
                old.unlink()
                removed += 1
        self.stdout.write(f"Backup written: {folder / name} ({(folder / name).stat().st_size:,} bytes); {removed} old removed.")
