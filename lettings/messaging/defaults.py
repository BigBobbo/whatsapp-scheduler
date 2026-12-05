"""Built-in message templates every landlord can use (``organisation`` is blank).

Wording rules followed here:
- Service (utility) messages only: factual, polite, no promotions. WhatsApp bans debt-collection
  messages, so overdue reminders state the facts and how to pay, nothing more.
- No body starts or ends with a placeholder (Meta rejects such templates).
- ``whatsapp_template_name``/``whatsapp_parameters``/``whatsapp_buttons`` describe the version to
  submit once in WhatsApp Manager (use ``rendering.meta_body`` to get the {{1}} wording). Until it
  is approved, WhatsApp sends of these templates fail and fall back to email.

``ensure_builtin_templates`` is idempotent. It also runs from a data migration, so it accepts the
historical model and ignores fields that model doesn't have.
"""

DEFAULT_TEMPLATES = [
    {
        "key": "rent_due_soon",
        "name": "Rent due soon",
        "category": "utility",
        "subject": "Rent due {due_date}",
        "body": (
            "Hi {first_name}, this is a reminder from {landlord} that your rent of {amount_due} for "
            "{property} is due on {due_date}. Please pay by bank transfer to IBAN {iban} using your "
            "reference {payment_reference} so we can match it. Your rent schedule is in the tenant "
            "portal: {portal_url}\n\nThank you!"
        ),
        "whatsapp_template_name": "lettings_rent_due_soon",
        "whatsapp_language": "en_GB",
        "whatsapp_parameters": "first_name,landlord,amount_due,property,due_date,iban,payment_reference,portal_url",
        "whatsapp_buttons": "I_PAID",
    },
    {
        "key": "rent_overdue",
        "name": "Rent overdue",
        "category": "utility",
        "subject": "Rent of {amount_due} not received yet",
        "body": (
            "Hi {first_name}, our records show that the rent of {amount_due} for {property}, due on "
            "{due_date}, hasn't reached {landlord} yet. If you've already paid, thank you, and please "
            "ignore this message. If not, please pay to IBAN {iban} using your reference "
            "{payment_reference}. If something's wrong, just reply and let us know."
        ),
        "whatsapp_template_name": "lettings_rent_overdue",
        "whatsapp_language": "en_GB",
        "whatsapp_parameters": "first_name,amount_due,property,due_date,landlord,iban,payment_reference",
        "whatsapp_buttons": "I_PAID",
    },
    {
        "key": "bin_day",
        "name": "Bin day",
        "category": "utility",
        "subject": "Bins out tonight at {property}",
        "body": (
            "Hi {first_name}, a reminder from {landlord}: the bins at {property} go out tonight for "
            "collection in the morning. Thanks!"
        ),
        "whatsapp_template_name": "lettings_bin_day",
        "whatsapp_language": "en_GB",
        "whatsapp_parameters": "first_name,landlord,property",
        "whatsapp_buttons": "",
    },
    {
        "key": "meter_reading",
        "name": "Meter reading request",
        "category": "utility",
        "subject": "Meter reading for {property}, please",
        "body": (
            "Hi {first_name}, {landlord} here. Could you reply with the electricity meter reading at "
            "{property}? Just the numbers on the display is perfect. We use it to split the bill fairly. "
            "Thanks!"
        ),
        "whatsapp_template_name": "lettings_meter_reading",
        "whatsapp_language": "en_GB",
        "whatsapp_parameters": "first_name,landlord,property",
        "whatsapp_buttons": "",
    },
    {
        "key": "inspection_notice",
        "name": "Inspection notice",
        "category": "utility",
        "subject": "Routine inspection at {property}",
        "body": (
            "Hi {first_name}, {landlord} would like to carry out a routine inspection at {property} soon. "
            "We'll confirm the day and time with you at least 24 hours beforehand. If there's anything "
            "you'd like us to look at, report it in the tenant portal ({portal_url}) or reply to this "
            "message."
        ),
        "whatsapp_template_name": "lettings_inspection_notice",
        "whatsapp_language": "en_GB",
        "whatsapp_parameters": "first_name,landlord,property,portal_url",
        "whatsapp_buttons": "REPORT_PROBLEM",
    },
    {
        "key": "portal_welcome",
        "name": "Portal welcome",
        "category": "utility",
        "subject": "Your tenant portal for {property}",
        "body": (
            "Hi {first_name}, welcome to {property}! {landlord} uses a tenant portal for your lease, rent "
            "schedule, bills and documents, and for reporting problems. Sign in at {portal_url} to get "
            "started. Your payment reference for rent is {payment_reference}, so please quote it on "
            "every transfer."
        ),
        "whatsapp_template_name": "lettings_portal_welcome",
        "whatsapp_language": "en_GB",
        "whatsapp_parameters": "first_name,property,landlord,portal_url,payment_reference",
        "whatsapp_buttons": "",
    },
    {
        "key": "payment_received",
        "name": "Payment received",
        "category": "utility",
        "subject": "Payment received, thank you",
        "body": (
            "Hi {first_name}, good news: your payment of {amount_paid} has arrived in our account. Thank you! "
            "Your updated rent statement is in the tenant portal: {portal_url}\n\n"
            "From {landlord}. No need to reply."
        ),
        "whatsapp_template_name": "lettings_payment_received",
        "whatsapp_language": "en_GB",
        "whatsapp_parameters": "first_name,amount_paid,portal_url,landlord",
        "whatsapp_buttons": "",
    },
]


def ensure_builtin_templates(model=None) -> list:
    """Create or refresh the built-in templates. Returns them in ``DEFAULT_TEMPLATES`` order."""
    if model is None:
        from .models import MessageTemplate as model
    field_names = {f.name for f in model._meta.get_fields()}
    templates = []
    for spec in DEFAULT_TEMPLATES:
        values = {k: v for k, v in spec.items() if k in field_names and k != "key"}
        template, created = model.objects.get_or_create(
            organisation=None, key=spec["key"], defaults={**values, "is_active": True}
        )
        if not created:
            changed = [k for k, v in values.items() if getattr(template, k) != v]
            if changed:
                for k in changed:
                    setattr(template, k, values[k])
                template.save(update_fields=changed)
        templates.append(template)
    return templates
