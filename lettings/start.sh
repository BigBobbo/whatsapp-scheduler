#!/bin/sh
# Container entrypoint: migrate, optionally load demo data, run the message scheduler in the
# background, plus the bank feed check every 6 hours (one container keeps hosting costs down), then serve the site with gunicorn.
set -e
python manage.py migrate --noinput
if [ "${REMOVE_DEMO_DATA:-0}" = "1" ]; then
  python manage.py seed_demo --remove
fi
if [ "${SEED_DEMO:-0}" = "1" ]; then
  python manage.py seed_demo
fi
if [ "${RUN_MESSAGING_WORKER:-1}" = "1" ]; then
  python manage.py messaging_worker &
fi
if [ "${RUN_BANK_SYNC:-1}" = "1" ]; then
  # Bank of Ireland allows 4 unattended refreshes a day: check every 6 hours.
  (while true; do python manage.py banking_sync || true; sleep "${BANK_SYNC_INTERVAL:-21600}"; done) &
fi
if [ "${RUN_BACKUPS:-1}" = "1" ]; then
  # A data backup shortly after start, then every 24 hours (kept for BACKUP_KEEP days).
  (sleep 300; while true; do python manage.py backup_data || true; sleep 86400; done) &
fi
exec gunicorn config.wsgi --bind "0.0.0.0:${PORT:-8000}" --workers "${WEB_CONCURRENCY:-2}" --access-logfile - --timeout 60
