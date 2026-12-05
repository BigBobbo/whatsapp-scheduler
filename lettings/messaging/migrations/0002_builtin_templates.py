"""Create the built-in message templates (rent due soon, rent overdue, bin day, ...)."""

from django.db import migrations


def create_builtin_templates(apps, schema_editor):
    from messaging.defaults import ensure_builtin_templates

    ensure_builtin_templates(apps.get_model("messaging", "MessageTemplate"))


class Migration(migrations.Migration):
    dependencies = [
        ("messaging", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(create_builtin_templates, migrations.RunPython.noop),
    ]
