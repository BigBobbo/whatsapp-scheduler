"""Long-running messaging worker: runs a messaging pass every 60 seconds until stopped.

    python manage.py messaging_worker                # every 60 seconds
    python manage.py messaging_worker --interval 30

Each pass is the same as ``messaging_tick``: create due automatic reminders, then send due
messages (scheduled ones are held during quiet hours). Stops cleanly on Ctrl+C or SIGTERM after
finishing the current pass.

systemd service (``/etc/systemd/system/lettings-messaging-worker.service``)::

    [Unit]
    Description=Lettings messaging worker
    After=network-online.target
    Wants=network-online.target

    [Service]
    User=lettings
    WorkingDirectory=/srv/lettings
    EnvironmentFile=/srv/lettings/.env
    ExecStart=/srv/lettings/.venv/bin/python manage.py messaging_worker
    Restart=always
    RestartSec=10

    [Install]
    WantedBy=multi-user.target

    sudo systemctl daemon-reload && sudo systemctl enable --now lettings-messaging-worker

Use either this worker or the ``messaging_tick`` timer/cron. Running both is safe (messages are
claimed before sending), just wasteful.
"""

import logging
import signal
import threading

from django.core.management.base import BaseCommand
from django.db import close_old_connections

from messaging.services import tick

logger = logging.getLogger("messaging")


class Command(BaseCommand):
    help = "Run messaging passes in a loop (every 60 seconds by default)."

    def add_arguments(self, parser):
        parser.add_argument("--interval", type=int, default=60, help="Seconds between passes (default 60).")
        parser.add_argument("--max-passes", type=int, default=0, help="Stop after this many passes (0 = never).")

    def handle(self, *args, **options):
        interval = max(int(options["interval"]), 1)
        max_passes = max(int(options["max_passes"]), 0)
        stop = threading.Event()

        def request_stop(signum, frame):
            self.stdout.write("Stopping after this pass…")
            stop.set()

        previous = {}
        if threading.current_thread() is threading.main_thread():
            for sig in (signal.SIGINT, signal.SIGTERM):
                previous[sig] = signal.signal(sig, request_stop)
        self.stdout.write(f"Messaging worker started (every {interval} seconds).")
        passes = 0
        try:
            while not stop.is_set():
                close_old_connections()
                try:
                    rules, sent = tick()
                    self.stdout.write(f"Reminders: {rules}. Sending: {sent}.")
                except Exception:
                    logger.exception("Messaging pass failed; trying again next time")
                finally:
                    close_old_connections()
                passes += 1
                if max_passes and passes >= max_passes:
                    break
                stop.wait(interval)
        finally:
            for sig, handler in previous.items():
                signal.signal(sig, handler)
        self.stdout.write("Messaging worker stopped.")
