"""One messaging pass: create due automatic reminders, then send everything that's due.

    python manage.py messaging_tick              # rules + sending
    python manage.py messaging_tick --no-rules   # only send what's due
    python manage.py messaging_tick --no-send    # only create reminders

Run it every minute. With cron (``crontab -e`` for the app user)::

    * * * * * cd /srv/lettings && .venv/bin/python manage.py messaging_tick >> /var/log/lettings/messaging.log 2>&1

Or with a systemd timer::

    # /etc/systemd/system/lettings-messaging.service
    [Unit]
    Description=Lettings messaging pass

    [Service]
    Type=oneshot
    User=lettings
    WorkingDirectory=/srv/lettings
    EnvironmentFile=/srv/lettings/.env
    ExecStart=/srv/lettings/.venv/bin/python manage.py messaging_tick

    # /etc/systemd/system/lettings-messaging.timer
    [Unit]
    Description=Run the Lettings messaging pass every minute

    [Timer]
    OnCalendar=*-*-* *:*:00
    AccuracySec=5s
    Persistent=true

    [Install]
    WantedBy=timers.target

    sudo systemctl daemon-reload && sudo systemctl enable --now lettings-messaging.timer

Overlapping runs are safe: each message is claimed before it's sent, and every automatic
reminder has a unique dedupe key. Scheduled messages are held during quiet hours
(``MESSAGING_QUIET_HOURS``). If you'd rather run one long-lived process, use
``messaging_worker`` instead.
"""

from django.core.management.base import BaseCommand

from messaging.services import tick


class Command(BaseCommand):
    help = "Run one messaging pass: create due reminders, then send due messages."

    def add_arguments(self, parser):
        parser.add_argument("--no-rules", action="store_true", help="Don't run automatic reminder rules.")
        parser.add_argument("--no-send", action="store_true", help="Don't send due messages.")

    def handle(self, *args, **options):
        rules, sent = tick(rules=not options["no_rules"], send=not options["no_send"])
        if rules is not None:
            self.stdout.write(f"Reminders: {rules}")
        if sent is not None:
            self.stdout.write(f"Sending: {sent}")
