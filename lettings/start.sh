#!/bin/sh
# Container entrypoint: migrate, optionally load demo data, run the message scheduler in the
# background (one container keeps hosting costs down), then serve the site with gunicorn.
set -e
python manage.py migrate --noinput
if [ "${SEED_DEMO:-0}" = "1" ]; then
  python manage.py seed_demo
fi
if [ "${RUN_MESSAGING_WORKER:-1}" = "1" ]; then
  python manage.py messaging_worker &
fi
exec gunicorn config.wsgi --bind "0.0.0.0:${PORT:-8000}" --workers "${WEB_CONCURRENCY:-2}" --access-logfile - --timeout 60
