# Lettings

Rent, tenants and messages for Irish landlords who let rooms to students.

- **Landlord app:** houses and rooms; joint or individual tenancies; a rent ledger showing who has
  and hasn't paid; matching of Bank of Ireland statement imports to tenants; scheduled reminders
  by WhatsApp (official Cloud API) or email; utility bill splitting; deposits; maintenance;
  documents and e-signing.
- **Tenant portal:** what's owed and paid, how to pay (with a personal payment reference),
  receipts and Rent Tax Credit statements, bills, deposit, documents to sign, and problem
  reports.

The research behind the product decisions (competitors, Bank of Ireland open banking, WhatsApp
rules and costs, Irish tenancy law) is in [`../docs/research/`](../docs/research/) (report: `student-lettings-research-2026-12.md`; feature map: `../docs/app-features.html`).

## Quick start

```bash
cd lettings
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env            # optional: defaults work for local development
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_demo
.venv/bin/python manage.py runserver
```

Open http://localhost:8000 and log in:

| Who | Email | Password |
|---|---|---|
| Landlord (demo business with 3 houses) | `landlord@example.com` | `lettings-demo-2026` |
| Tenant (Aoife, 14 College Road, Cork) | `aoife@example.com` | `lettings-demo-2026` |

All demo names, addresses, phone numbers and bank details are fictional.
`seed_demo --reset` rebuilds the demo data. `createsuperuser` gives you `/admin/`.

Run the tests with `.venv/bin/python manage.py test`.

## How it fits together

| App | Responsibility |
|---|---|
| `core` | Layout, CSS, access-control mixins, money/date helpers, demo data |
| `accounts` | Email-login users, landlord organisations and roles (owner, manager, viewer) |
| `properties` | Houses and rooms |
| `tenancies` | Tenants, guarantors, joint/individual tenancies, members' rent shares and payment references, portal invitations, compliance warnings |
| `ledger` | Charges, payments and allocations; rent schedules; balances, arrears, statements, receipts and Rent Tax Credit statements |
| `banking` | Bank statement import (Bank of Ireland CSV first), automatic matching of credits to tenants, review queue, aggregator interface |
| `messaging` | Templates, WhatsApp/email/SMS channels, scheduling, reminder rules, WhatsApp webhook |
| `utilities` | Utility bills split between housemates, meter readings |
| `deposits` | Deposit register, deductions with evidence, returns |
| `maintenance` | Problem reports, updates, photos |
| `documents` | Document library and simple electronic signatures with an audit trail |
| `portal` | The tenant-facing site |
| `dashboard` | The landlord's home page |

Key rules live in services, not views: `ledger/services.py` (rent schedules, allocation,
balances), `tenancies/services.py` (tenancy creation, who lives where, compliance warnings),
`banking/matching.py`, `messaging/services.py`.

## Background jobs

Two commands should run on a schedule in production:

```bash
# Every minute: send due messages and run reminder rules (rent due soon / overdue, bin day...)
python manage.py messaging_tick
# About 4 times a day (Bank of Ireland allows 4 unattended refreshes per 24h): pull bank feeds
python manage.py banking_sync
```

Use cron, a systemd timer (like the WhatsApp reminder script in this repository), or a worker
process (`python manage.py messaging_worker`).

### Bank feeds (Enable Banking)

Automatic Bank of Ireland feeds use [Enable Banking](https://enablebanking.com), a licensed
open-banking provider. Its API is free in "restricted" mode, which reads only accounts you link
yourself (for testing or personal use); serving other landlords needs a paid production contract.

1. Sign in at https://enablebanking.com/sign-in/, register an application (Sandbox first), and
   whitelist your redirect URL(s): `https://<your-domain>/bank/accounts/<id>/connected/`.
   The browser downloads `<application id>.pem`; keep it out of git.
2. Set `ENABLE_BANKING_APPLICATION_ID` and `ENABLE_BANKING_PRIVATE_KEY_PATH`.
3. Check the bank names: `python manage.py banking_aspsps --country IE`.
4. In the app: Bank > Accounts > edit the account > "Open banking connection" > Connect.
   Business On Line users need their administrator to allow open banking first.

`banking_sync` then fetches new payments up to 4 times a day, and the app warns 14 days before
the bank's consent (up to 180 days) runs out.

## Configuration

Settings come from environment variables (see `.env.example`). For production set at least
`DEBUG=0`, `SECRET_KEY`, `ALLOWED_HOSTS`, `SITE_URL`, `DATABASE_URL` (Postgres;
`pip install -r requirements-prod.txt`) and an email backend.

WhatsApp uses Meta's official WhatsApp Business Platform (Cloud API). Without credentials,
messages go to the console so you can develop safely. To send for real you need a Meta
business portfolio, a WhatsApp business phone number, approved message templates, and these
variables: `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_BUSINESS_ACCOUNT_ID`,
`WHATSAPP_APP_SECRET`, `WHATSAPP_WEBHOOK_VERIFY_TOKEN`. Point Meta's webhook at
`https://<your-domain>/messages/webhooks/whatsapp/` (subscribe to the `messages` field; set `WHATSAPP_APP_SECRET` so webhook signatures are checked).

Don't use WhatsApp Web automation (like the Selenium script elsewhere in this repository) for
tenants: it breaks WhatsApp's terms and can get the number banned.
