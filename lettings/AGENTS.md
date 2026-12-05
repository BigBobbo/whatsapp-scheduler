# Working on the lettings app

Django 6.1 app for Irish landlords who let rooms to students. Server-rendered templates,
a little htmx, plain CSS. Python 3.13. Read this before changing anything.

## Run things

```bash
cd /home/user/whatsapp-scheduler/lettings
.venv/bin/python manage.py check
.venv/bin/python manage.py makemigrations <your_app>     # ALWAYS name your app
.venv/bin/python manage.py test <your_app>               # tests use an in-memory DB
.venv/bin/python manage.py seed_demo --reset             # demo data (landlord@example.com / lettings-demo-2026)
```

Several people work in this tree at the same time. Only run `makemigrations` and `test` for your
own app. If `check` fails because of a half-written file in someone else's app, wait a minute and
retry; never edit their files. Do not run `git` commands that change state (no commit, stash,
checkout, reset).

## Layout and ownership

| Path | What | Notes |
|---|---|---|
| `config/` | settings, root urls | Shared. Don't edit; ask for changes in your summary. |
| `core/` | layout templates, CSS/JS, mixins, utils, test factories, `seed_demo` | Shared. Don't edit (except the owner listed below). |
| `accounts/` | `User` (email login), `Organisation` (landlord business), `Membership` (role) | Shared. |
| `properties/` | `Property` (house), `Room` | |
| `tenancies/` | `Tenant`, `Guarantor`, `Tenancy` (joint or individual), `TenancyMember` (tenant on a tenancy, room, rent/deposit share, payment reference), `TenantInvitation`; `services.py` | |
| `ledger/` | `Charge`, `Payment`, `Allocation`; `services.py` (schedules, payments, balances, arrears) | |
| `banking/` `messaging/` `utilities/` `deposits/` `maintenance/` `documents/` `portal/` `dashboard/` | modules | Each starts as a placeholder (`views.py`, `urls.py`). Replace them. |

Model changes in shared apps must be **additive** (new nullable/defaulted fields, new models). Never
rename or remove fields others use. Put cross-app logic in the owning app's `services.py` and call it.

## Domain rules (already implemented, use them)

- Money: `DecimalField(max_digits=10, decimal_places=2)`; use `core.utils.money()` and the `|eur` filter.
- Dates: `core.utils.today()` (Europe/Dublin). Due dates are dates, not datetimes.
- A tenancy is `joint` (one lease for the house, every tenant on it) or `individual` (one room).
  Each `TenancyMember` has its own `rent_share` per period and a unique `payment_reference`
  (e.g. `RK7M3QX`) the tenant quotes on bank transfers.
- Rent schedule: `ledger.services.generate_rent_schedule(tenancy)` (idempotent). Rent in advance,
  periods anchored on the start date, pro rata for partial periods.
- Record money: `ledger.services.record_payment(org, amount=..., received_on=..., member=...)`
  allocates oldest-first. Whole-house payments: `allocate_payment(payment, plan=[(charge, amount), ...])`.
- Add a one-off charge (utility share, fee, instalment): `ledger.services.add_charge(member, kind=..., description=..., amount=..., due_date=..., source_type="app.model", source_id=str(pk))`.
- Balances: `member_balance(member, as_of)`, `tenancy_balances(tenancy)`, `arrears(org)`,
  `collection_summary(org, month)`, `statement(member)`.
- Who lives where: `tenancies.services.active_members(organisation=..., property=..., on=...)`;
  tenant's current tenancy: `current_member_for_user(user)`.

## Access control (non-negotiable)

- Landlord views: `LandlordRequiredMixin` / `@landlord_required` from `core.mixins`; filter every
  queryset by `request.organisation` (`OrgScopedMixin` for CBVs). Fetch objects with
  `get_object_or_404(Model, pk=pk, organisation=request.organisation)` (or via the relation path).
- Viewer-role members are read-only (the mixins already block POST for them).
- Tenant views: `TenantRequiredMixin` / `@tenant_required`; they set `request.tenant_member` and
  `request.tenant_members`. A tenant only ever sees their own membership's data (plus house-level
  items explicitly shared with the house).
- Write tests proving another organisation's user gets 404 and a tenant can't open landlord pages.

## UI conventions

- Landlord pages extend `landlord/base.html` and fill `page_title`, `page_actions`, `content`.
  Tenant pages extend `portal/base.html` and fill `content`. Templates live in
  `<app>/templates/<app>/...`.
- Use the existing CSS (`core/static/core/app.css`): `card`, `card flush`, `card-head`, `grid grid-2|3|4`,
  `stat` (`label`/`value`/`sub`), `table` (+ `responsive` with `data-label` on each `td` for phones),
  `num` for money columns, `btn`/`btn primary`/`btn small`/`btn danger`, `form-grid`/`field`/`helptext`,
  `empty`, `tabs`, `list`, `kv`, `callout`, `code-box`, `progress`. Badges: `{% badge status %}`.
  Money: `{{ amount|eur }}`. Don't add new CSS files; if you need a few rules, put a small
  `<style>` block in your template's `head` block.
- Plain, friendly copy, sentence case, Irish/UK spelling ("organisation", "cheque"), euro amounts.
  Every list has an empty state that says what to do next.
- Forms: render fields explicitly or with `{{ form }}` inside `<div class="djform">`.
- htmx is loaded (`hx-post`, `hx-target`, ...) and the CSRF header is set on `<body>`; use it for
  small in-place updates only. Pages must work without JavaScript where practical.

## Demo data

Each module may add `<app>/demo.py` with `def seed(organisation): ...` that creates realistic demo
rows for the demo organisation (idempotent). The integrator calls it from `seed_demo`.

## Definition of done for a module

`manage.py check` clean; `manage.py test <app>` green with meaningful tests (services + views +
access control); migrations created for your app only; no edits outside your paths; a short
summary of URLs, services and anything others must wire up.
