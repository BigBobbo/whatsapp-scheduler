# A1 - Irish & UK landlord / property-management software (competitive scan)

Research date: 5 December 2026. All "[P]" pages were fetched on 5 Dec 2026 unless stated.
Scope: software a SELF-MANAGING landlord with ~1-50 lettable units (rooms count) in the Republic of Ireland (ROI) could use; UK tools as the nearest analogue; agent CRMs and accounting tools for context.

Evidence labels used throughout:
- **[P]** primary page (vendor site, help centre, official body) fetched 5 Dec 2026
- **[S]** secondary (software directory, press, review site, or a search-result summary of a page I could not fetch myself)
- **[V]** vendor marketing claim, not independently verified
- **[I]** my own inference / analysis

Research limitation: the shared web-search budget for this run ran out partway through. Later items were checked by fetching known primary URLs directly. Items I could not verify are flagged in section 7 (Open questions) and were not guessed.

"Bank of Ireland" below always means **Bank of Ireland in the Republic of Ireland (BOI ROI)** unless marked "BOI UK".

---

## 1. Summary (headline findings)

1. **Only one Irish landlord product publicly claims automatic rent matching against a BOI ROI account: TenantSync.** It says it uses PSD2 Open Banking for AIB, Bank of Ireland, Revolut, PTSB, EBS and N26 ("18 connected Irish banks"), syncs every 6 hours, and sends ambiguous payments to a review queue [P][V]. Open Banking is **not** on its €20/month Starter plan. It starts on Standard at €99/month (1 bank account, up to 100 units) [P]. The company is very young: CRO 806853, the App Store seller is an individual, and there are zero reviews anywhere [P]. It now markets itself mainly to letting and estate agents [P]. Its BOI claim has not been independently verified.
2. **Other Irish landlord tools do not automate bank confirmation.**
   - **propdesk.ie** (free for 1 property; Pro €12/month billed yearly) logs payments manually and sends reminders by email [P].
   - **SmartRent.ie** (€29/month for 1-3 properties; €89/month for 4-10) has tenants pay into the landlord's own account with a unique reference. It does not say how receipt is confirmed [P].
   - **Rentalize 360** (for 1-50 homes) has not launched and has no price yet. It records bank transfers, cash and cheques manually [P].
   - **Rentalize Core** offers Open Banking reconciliation only on its Professional tier at **€2,450/month** [P].
3. **The reliable route to a BOI ROI bank feed today is accounting software.**
   - Xero Ireland's pricing page says feeds for AIB, Bank of Ireland (personal and business) and PTSB come via **Tink**, and other banks need manual import [P]. Xero imports transactions once per business day [P].
   - QuickBooks Ireland lists Bank of Ireland (PSD2) [P].
   - Sage Ireland lists BOI Business On Line and 365 online [S].
   - Big Red Cloud connects through **Plaid**. BOI Business On Line users must first enable third-party data sharing [P].
   - Irish feeds have been fragile before: Xero switched off ROI feeds from 1 Jan 2021 because of Brexit passporting, and restored them around late 2022 [P][S].
4. **BOI ROI's own Open Banking rules add friction.** BOI asks customers to re-authenticate third-party data sharing **at least every 90 days**. Business On Line users also need their administrator to grant Open Banking access [P]. Any always-on rent check has to handle repeated re-consent.
5. **No Irish or UK landlord product found offers *scheduled* WhatsApp broadcasts to tenants or to a whole house.** The WhatsApp offerings found are:
   - **Tenabl** (Irish, DividedSea Ltd, "Made in Ireland"): a WhatsApp-first "AI rental agent" in free beta with Irish landlords. Tenants confirm rent and report repairs by WhatsApp, and late rent triggers reminders. It does not collect rent and names no bank connection [P].
   - **ZenRent** (UK): WhatsApp inbox for rent reminders and notices, from £19.99/month including VAT [P].
   - **Lettie** and **Lanten** (UK): WhatsApp for maintenance only [S][V].
   - **TenantSync**: WhatsApp for *contractors* only, from €149/month [P].
   - **Lette** (Dublin/London): AI agents on WhatsApp, SMS, email and voice for large operators (BTR, PBSA), not small landlords [P].
   - **Property CRM** (Ennis): lists WhatsApp as a "short-term future development" [P].
   - **Arthur Online**: WhatsApp only through third-party connectors [S].
6. **Room-level and joint-tenancy modelling is weak in Irish tools and better in UK tools.**
   - No Irish landlord product mentions room or bed lets. TenantSync's student-accommodation page has no content [P].
   - UK tools do it: Landlord Vision lets you create rooms per property, set a rent schedule per tenant, and counts a joint tenancy once [P]. Arthur Online treats a "unit" as anything lettable, including a room [P]. Hammock and August advertise HMO support [P]. COHO prices per room (£1 + VAT per room per month) [S].
7. **UK self-managing-landlord tools are not realistic for an ROI student landlord.** They price in GBP, connect only to UK banks, and are built around UK compliance (Making Tax Digital, deposit protection, England's Renters' Rights Act). This covers Hammock (TrueLayer), Landlord Studio (Plaid feeds only in US/UK/Canada; rent collection US-only), August (Plaid, UK), OpenRent (UK; £10/month rent collection), Lendlord (Plaid), Landlord Vision and Arthur [P]. Landlord Vision's "Bank of Ireland B365" logo carries BIC **BOFIGB2B**, i.e. **BOI UK**, not ROI [P].
8. **Most Irish software is aimed at agents, AHBs or councils, not small landlords.** Letman (Topfloor), Property CRM (€100/month first user + €50 per extra user, ex VAT, 2-year contract), EstatePilot, Reapit, Tilt Affinity (60+ Irish AHBs), Rentalize Core/Select, and agent-side Fixflo and Re-Leased [P/S]. The self-managing Irish student landlord is under-served [I].
9. **Irish rental law changed on 1 March 2026, and every tool must model the new rules [P, RTB].**
   - National rent control: one increase per year of 2% or CPI, whichever is lower. This replaces Rent Pressure Zones.
   - Landlords can end any tenancy in its first 6 months for any reason. They must send the Notice of Termination to the tenant and the RTB on the same day.
   - After 6 months, termination grounds depend on whether the landlord has 1-3 tenancies or 4+ (or is a company).
   - A **rent-setting notice** with 3 comparables from the RTB Rent Register is mandatory.
   - RTB registration costs €40/year per tenancy, or a €170 composite fee for up to 10 tenancies in the same building registered together, on time.
   - Only Rentalize ("2026 rent review calculator") and TenantSync ("national rent cap") visibly market the 2026 rules. None of the tools seen generates the rent-setting notice. propdesk still uses "RPZ" language [P][I].
10. **No public RTB filing API was found.** The RTB's registration page describes only the online portal and paper RTB1, with no bulk upload or API [P]. Every product prepares data or forms and the landlord files on the RTB portal (TenantSync, Rentalize, SmartRent, propdesk) [P]. Automated RTB filing appears unavailable to anyone [I].
11. **Reviews:**
    - UK incumbents with substantial review bases: Landlord Vision 4.8/5 (369 Trustpilot reviews), Hammock 4.5/5 (110), OpenRent 4.4/5 (8,889, company-wide), Arthur Online 3.4/5 (542; complaints about support, outages and billing) [P].
    - Irish entrants (TenantSync, Rentalize, propdesk, SmartRent, Tenabl) have no meaningful public reviews yet [P/S].

---

## 2. Irish rules that landlord software must handle (context only; legal researcher should confirm)

| Rule | Detail | Source |
|---|---|---|
| RTB registration timing | Register within 30 days of the tenancy start, then re-register on each anniversary. Online via the "Tenancy Registration Account" portal, or on paper (RTB1). Agents can register for landlords. Sub-tenancies are paper-only. No bulk upload or API is described. | [P] https://rtb.ie/register-tenancies/register-a-tenancy/how-to-register/ |
| RTB fees | €40/year per private, student-specific (SSA) or cost-rental tenancy. Composite fee of **€170 for up to 10 tenancies in the same building** registered together and on time. Late fee €10 per month or part month. AHBs pay €20 (composite €85). | [P] https://rtb.ie/register-tenancies/register-a-tenancy/registration-fees/ |
| Rules from 1 March 2026 (new tenancies only) | Any tenancy can be ended in the first 6 months for any reason, with the Notice of Termination sent to tenant **and RTB the same day**. After 6 months the grounds are restricted. Landlords with **4+ tenancies (or a company)** can rely only on tenant breach or the property no longer suiting the tenant's needs. Landlords with **1-3 tenancies** get extra grounds within a 6-year "Tenancy of Minimum Duration" cycle. Landlord size is assessed on the day notice is served. | [P] https://rtb.ie/renting/rental-law-changes-from-1-march-2/ ; https://rtb.ie/wp-content/uploads/2026/02/New-Rental-Rules-Landlord-Overview.pdf |
| National rent control | From 1 March 2026, private tenancies and SSA can rise once a year by 2% or CPI, whichever is lower. This **replaces RPZs**. Market reset is allowed for new private tenancies only in limited cases. SSA resets are allowed only once every 3 years, from 1 March 2029. | [P] same RTB page |
| Rent-setting notice and Rent Register | At the start of a tenancy the landlord must give the tenant and the RTB a notice explaining how rent was set, with 3 examples from the RTB Rent Register. Adjudicators can award damages of up to €20,000. | [P] same RTB page; RTB Student Renting handbook (Aug 2026) |
| Deposits and advance rent | Deposit of at most 1 month, plus advance rent of at most 1 month. Total to secure a tenancy is at most 2 months, **including any upfront utilities or service charges**. A student may pay more than 1 month in advance only if paying rent and tuition to the same provider and the landlord agrees. | [P] https://rtb.ie/wp-content/uploads/2026/08/Student-Renting-Handbook-WEB-English.pdf |
| Utilities and service charges | Separate charges (electricity, gas, internet, waste) must be set out in the agreement, including how they are reviewed. They cannot be used to get around rent control. Tenants cannot be asked to pay utilities upfront. | [P] RTB Student Renting handbook |
| SSA specifics | Agreements should not exceed 41 weeks unless the student asks for longer. Students can end an SSA tenancy between 1 May and 1 October on 28 days' notice. No sub-letting. The private-tenancy termination rules "do not apply to SSA". | [P] RTB Student Renting handbook |
| Digs / rent-a-room | A room in the landlord's own home is a licence. It is outside the RTB's remit and needs no registration. | [P] RTB Student Renting handbook |
| Where students find rooms | gov.ie says many Irish institutions use **StudentPad** and **Accommodation Pad** for off-campus and digs listings. | [S] gov.ie "Rent a room to a student" (direct fetch blocked, 403) |

[I] Consequences for software:
- Room-by-room leases create **multiple tenancies**. That means more RTB registrations, though the €170 composite fee covers up to 10 in one building.
- Multiple tenancies may also push a landlord over the **4-tenancy "large landlord" threshold**, which cuts their termination grounds after month 6. This needs legal confirmation.
- Whether a private house let only to students counts as "SSA" decides whether the 41-week and 1 May-1 Oct rules apply (open question).

---

## 3. Profiles - Irish-built or Irish-focused products

### 3.1 TenantSync (tenantsync.ie) - Irish lettings and compliance platform, the only Irish tool claiming BOI ROI Open Banking
- **Company:** TenantSync LTD, Ireland, Company No. 806853. "Built and supported in Ireland." Covers Dublin, Cork, Galway, Limerick, Waterford and nationwide [P]. The iOS app seller is listed as an individual (Mamadou Diallo). Version history runs from 1.1.4 (28 Feb) to 2.3.7 (23 Nov), the copyright is 2026, and there are no ratings [P App Store].
- **Target:** The homepage now says "Sales and lettings software for Irish estate and letting agents". The **Starter** plan is for self-managing landlords [P].
- **Pricing [P] (checked 5 Dec 2026; euro, flat monthly, VAT treatment of plans not stated; 14-day trial, no card):**

| Plan | €/month | Units | Users | Open Banking accounts | Notable extras |
|---|---|---|---|---|---|
| Starter | 20 | ≤10 | 1 | **none** | Tenant portal, online lease signing, email notifications, email/SMS contractor dispatch, RTB templates |
| Standard | 99 | ≤100 | 3 | 1 | Bulk tenant email broadcast, applicant screening, analytics |
| Growth | 149 | ≤200 | 5 | 3 | PSRA module, branding, **WhatsApp for contractors**, recurring invoices, bulk RTB compliance |
| Premium | 199 | ≤300 | 10 | 5 | Account manager, API access |
| Custom / Enterprise | quoted | 300+ / multi-branch | — | — | Webhooks, white-label, SLA |

  - The joining price is fixed for 24 months, with 90 days' notice of any later change.
  - The "Sales" add-on is free until 31 May 2027, then **€79/month including VAT from 1 June 2027** [P].
  - Directory listings show inconsistent older prices ("from €29", "from €99") [S].
- **Bank and rent:**
  - Its FAQ lists PSD2 Open Banking with "AIB, Bank of Ireland, Revolut, PTSB, EBS, N26" and claims "18 connected Irish banks".
  - Transactions sync every 6 hours and are matched to tenancies. Ambiguous payments go to a review queue. Arrears are flagged the same day [P][V].
  - The aggregator is not named. No independent confirmation.
- **RTB:**
  - Registration and renewal deadlines are calculated from the lease start, with overdue flags, Part 4 tracking and a weekday-morning digest.
  - Registrations and renewals are prepared for the landlord to submit on the RTB portal.
  - A national rent-cap calculator (lower of 2% or CPI) is also offered as a free tool [P].
- **Other features:**
  - Tenant portal on all plans. E-signing on all plans, including Starter. iOS and Android apps.
  - Maintenance coordination across app, email, SMS and WhatsApp. Documents and storage.
  - Daft/MyHome lead handling [S].
  - Free migration [P].
- **Not found:** tenant deposit handling (only "booking deposits" in the sales module), utilities, room or bed modelling, and any scheduled reminders or chase sequence for tenants [P].
- **Reviews:** none on Capterra, GetApp, Software Advice or the App Store [S][P].

### 3.2 Rentalize (rentalize.com, formerly rentalize.ie) - Irish platform for agents, AHBs and councils; landlord product "360" not yet launched
- **Company:** Rentalize Software Limited, Dublin 8, CRO 765596, incorporated 2024. "Platform in production with a local authority" [P]. Capterra says it has been in production with Meath County Council since 2022, which conflicts with the 2024 incorporation date [S].
- **Products and pricing [P]:**
  - **Select** (tenant selection for councils and AHBs) from **€12,000/year**.
  - **Core** (50-5,000 homes):
    - Essential €199/month (≤25 properties; per the vendor's 14 Jun 2026 blog).
    - Growth **€695/month** (100 properties, 10 staff) or £599 in the UK.
    - Professional **€2,450/month** (500 properties, 40 staff).
    - Enterprise priced by portfolio.
    - Paying annually gives 2 months free. Extra staff cost €35/month.
  - **Rentalize 360** (browser portal for private landlords with **1-50 homes**): pricing "will be announced soon". The landlord app is "in testing", not in app stores [P]. Some directories and a third-party blog cite "from €15/month early access" [S], which is unconfirmed.
- **Core features [P]:**
  - Free tenant app (iOS/Android) to pay rent, report repairs with photos, sign leases and message the agent.
  - Recurring invoices. Tenants can pay by card or PayPal.
  - **GoCardless Direct Debit and Instant Bank Pay from Growth. Open Banking reconciliation only from Professional.** Banks are not named.
  - Automated payment reminders and arrears alerts. E-signatures. Maintenance with contractors and SLAs.
  - RTB one-click registration export and renewal tracking, "2026 rent review calculator", Part 4 tracking, S.I. 137 standards, BER alerts, HAP.
  - Talia AI assistant. No WhatsApp. Its blog criticises running maintenance over WhatsApp because there is no audit trail [P].
- **360 features [P]:**
  - Rent roll (collected vs expected, who owes what). Payments are **recorded manually** as bank transfer, cash or cheque.
  - Arrears alerts and a daily summary. A combined deadline list covering RTB, rent reviews and safety checks.
  - "Tenant Messaging" (channel unspecified). E-signed leases. Deposit held on each tenancy page.
  - The landlord files with the RTB and serves notices themselves.
  - Rooms are not mentioned. Maintenance may be a paid add-on.

### 3.3 propdesk.ie - Irish budget landlord ledger with RTB reminders
- **Positioning:** "Made in Ireland". Residential and commercial landlords, from one property to larger portfolios. The company name is not shown on the site [P].
- **Pricing [P]:** Free (€0, one property, all features). **Pro €12/month billed yearly (€144/year)** or €14/month billed six-monthly (€84 per 6 months), unlimited properties.
- **Features [P]:**
  - Rent ledger per tenancy, overdue view, and email reminders before rent is due.
  - Free web portal for tenants: balance, lease, maintenance with photos.
  - RTB registration and renewal tracking, "RPZ" rent-change checks (pre-2026 terminology), insurance and lease-event email alerts.
  - Templates and legal notice generation. Expense and receipt logging with Form 11/Form 12 statements.
  - Personal and company ownership. AI assistant over your own records. **EU hosting (Frankfurt).**
- **Not offered or not mentioned:** bank feeds (payments are logged manually), SMS/WhatsApp, e-sign, deposits, utilities, rooms, landlord mobile app [P].

### 3.4 SmartRent.ie - Irish self-management workspace (landlord, tenants, trades)
- **Positioning:** Does not act as a letting agent or hold client money [P].
- **Pricing [P]:** **Essential €29/month or €290/year (1-3 properties)**; **Professional €89/month or €890/year (4-10 properties)**, with team access. 11+ properties: contact the vendor. Free for tenants and tradespeople. 14-day trial.
- **Features [P]:**
  - Tenants pay into the **landlord's own bank account using a unique reference**, and receipts are generated automatically. How payment is detected is not stated; no bank feed is named.
  - Free tenant portal to apply, pay, log repairs and download receipts.
  - Trades quotes and payment through **Stripe Connect**.
  - RPZ/affordability calculator. Records RTB registrations **and deposits**. Copy-ready RTB forms, which the landlord files.
  - BER, gas, electrical and insurance expiry alerts. Draft tenancy agreements, document vault, **e-signatures**.
  - Listings with virtual tours and viewing booking.
- **Not stated:** messaging channels, utilities, rooms, mobile app [P].

### 3.5 Tenabl (tenabl.app) - Irish WhatsApp-first "AI rental agent" (beta); nearest match to the founder's messaging idea
- **Company:** DividedSea Limited t/a Tenabl, "Made in Ireland". Founders and address not listed [P].
- **Status and price [P]:** "Live in beta with Irish landlords". Access is by invite (request with email or WhatsApp number). **Free during beta**, with pricing to be announced before public launch.
- **How it works [P]:**
  - Tenants confirm rent, report repairs with photos and get updates **over WhatsApp**. Tenants need no app or login.
  - Landlords can ask the agent questions on WhatsApp (e.g. a lease date or a receipt). **Late rent triggers reminders.**
  - Repairs are tracked through Reported, Booked and Fixed stages.
  - Bills are linked to the right property (example: a €86 electricity bill). Receipts are photographed and filed. Leases and key dates are searchable.
  - The landlord iOS app is in beta. GDPR stated.
- **Rent:** Tenabl **does not take rent**. Tenants pay the landlord as before and Tenabl tracks it. No open banking or bank (including BOI) is named [P].
- **Not mentioned:** scheduled or broadcast/group messages, e-sign, deposits, RTB features, room modelling, whether it uses the WhatsApp Business Platform [P].
- [I] This is the closest direct competitor to a WhatsApp-centred student-landlord app. It is very early stage with no pricing, and its rent check appears to rely on tenant confirmation rather than the bank.

### 3.6 Lette (lette.ai) - Dublin-founded AI agents for large residential operators (not small landlords)
- **Funding:** Founded in Dublin, March 2025. **$1.4M pre-seed** (Oct 2025, led by Pitchdrive) [S]. **$6.5M seed** reported 27 Oct 2026, led by Peak, with angels including Intercom co-founder Des Traynor [S].
- **Offices:** London and Dublin [S].
- **Product [P][S]:**
  - AI agents for build-to-rent, PBSA, co-living, single-family rental and private rented operators.
  - Handle enquiries through leasing, resident support, maintenance, **arrears and collections**, and compliance.
  - Channels: app, email, **WhatsApp, SMS, voice**, 24/7, multilingual.
  - Writes back to the operator's PMS (Yardi, MRI, RealPage).
  - Markets: UK and Ireland, with more European markets planned for **2027** [S].
  - Pricing not public (demo only) [P].
- **Relevance [I]:** Shows WhatsApp and AI resident-communication is attracting investor money in Ireland. It targets enterprise, so it does not compete for 1-50-unit landlords.

### 3.7 Letman (letman.ie, Topfloor Systems Ltd) - Irish lettings software for agents and property managers
- **Company:** Topfloor describes itself as "Ireland's largest supplier of residential lettings, block management and communications software", with 20+ years of property software [P]. Directories say founded 2003 [S].
- **Features [P]:** Tenancy administration under the Residential Tenancies Act 2004 as amended (agreements, rent reviews, notices, key dates). Client accounting. **MyLetman** landlord and tenant portal as an optional add-on. Cloud-hosted.
- **Pricing:** By units, monthly, no upfront licence; no figures on the site [P]. Directories cite **€250-€650/month ex VAT**, with the entry plan at 100 units [S].
- **Other claims [S]:** SEPA payment files, RPZ maximum-rent calculation, RTB notices, iOS and Android apps.
- **Not stated:** bank feeds, SMS/WhatsApp [P].

### 3.8 Property CRM (propertycrm.ie, Ennis, Co. Clare) - Irish agent CRM with a lettings module
- **Features [P]:**
  - Sales and lettings. Integrations with Daft.ie, MyHome.ie, PropertyPal, Eircode, Outlook 365 and DocuSign.
  - SMS (including bulk) and email templates with mail merge.
  - Reports: reconcile rental payments, arrears, deposits held, rent reviews. Client and office accounts. Repairs app.
  - Hosted on Microsoft Azure.
- **Pricing [P, brochure quotation dated Oct 2026]:**
  - Software: **€100/month for the first user and €50/month per additional user, ex VAT, on a 2-year contract**.
  - Integrations free. Data import €250-350.
  - Website: €1,800 (white-label) or €3,800 (bespoke), plus €25/month maintenance.
- **Messaging:** WhatsApp is listed under "Short-term Future Developments" [P]. No bank feed is mentioned.

### 3.9 Other Irish or Irish-market items (brief)
| Product | What it is | Relevance | Source |
|---|---|---|---|
| EstatePilot | Agency software for ROI estate agents and auctioneers covering sales, lettings and auctions. Integrates with Daft, MyHome, Outlook and Stripe. "Flat rate" pricing, amount not public. | Agent tool | [S] Capterra UK listing |
| Tilt Affinity | Housing management for Irish AHBs (rent, arrears, differential rent, cost-rental reviews). 60+ Irish organisations, e.g. Tuath and Focus Ireland. Trading name of Curo Software Ltd (Warrenpoint, NI; Dublin 2 office). Tilt was formerly RentPro. Arthur Online agreed to buy Tilt in July 2021. | AHB tool | [P] https://tiltaffinity.com/ ; [S] Aareon/press |
| Reapit | UK and Irish agency CRM. Directories say it serves UK, Ireland, Australia and Denmark. Its support wiki has a "Daft & MyHome - Irish portal overview" page (login required). WhatsApp only via a third-party Chrome extension (SalesRook). Pricing not public. | Agent tool | [S] |
| Acquaint CRM | UK agency CRM (Wallingford, Oxfordshire) with telephony, SMS and a REST API. A Rentalize blog names it among Irish-market options. | Agent tool | [S] |
| RentDodo | Irish tenant ID and income verification ("TenantCert"; bank-connected income check over 6 months). Free for tenants; landlords and agents pay (amount not stated). Launched around late March 2024. | Screening, not management | [S] https://www.echolive.ie/nationalnews/arid-41365165.html |
| Myroom | Galway room-rental marketplace. Seeker profiles; listing tied to an Irish phone number; **€4.99 per listing**. National launch March 2026. No management features. | Marketing channel | [S] thinkbusiness.ie |
| Twinly Homes | Irish QR-code tenant "house manual". Free, Starter Kit €39 one-off per property, Landlord Pro €29 per property per month. No rent tracking or RTB. | Adjacent | [P] twinlyhomes.com article (updated Nov 2026) |
| MARC | Dublin/NY AI "spend intelligence" for institutional landlords (5,000-35,000+ units). $1M pre-seed Feb 2026; $5M seed Oct 2026. | Out of scope | [S] tech.eu, techbuzzireland |
| RentPackage | Free "global" property software. Capterra's "for Irish users" wording looks templated by region. G2 says founded 2019. 0 reviews. | Low confidence | [S] |
| Daft.ie / MyHome.ie | Listing portals. No landlord rent-collection or management tools found. TheJournal.ie (Mar 2026) headline reports a Daft ChatGPT app; article not read. | Listing channel | [S] https://www.thejournal.ie/daft-chatgpt-app-6990287-Mar2026 |

---

## 4. Profiles - UK products (closest analogous market)

### 4.1 UK self-managing-landlord tools

**Landlord Vision** (landlordvision.co.uk) - landlords from 1 property to large portfolios; UK-focused
- **Pricing [P] (GBP, ex VAT, monthly or annual with 15% annual saving; 2-week trial; billed per tenancy, counted once however many tenants):**
  - Starter: 4 tenancies. Prices shown are £19.97/£21.97, plus a promo "£7.99/mo, 60% off for 2 years" (labels unclear on the page).
  - Standard: 10 tenancies, £1.10 per extra tenancy (price did not render).
  - **Premium £39.97/month** for 15 tenancies, £1.30 per extra.
  - **Enterprise £84.97/month** for 25 tenancies, £1.50 per extra.
- **Features by tier [P]:**
  - Starter: Open Banking bank feeds, compliance, MTD.
  - Standard: tenant portal, service desk, e-signatures, legal documents.
  - Premium: **SMS** to tenants and contacts, mail merge, work orders.
  - Enterprise: Xero, tenant referencing.
- **Room and joint-tenancy modelling:** FAQ says "create rooms per property and set a rent schedule per tenant" [P]. This is the best-documented room model found.
- **Bank coverage [P]:** About 40 UK bank logos. "BANK OF IRELAND B365" is shown with BIC **BOFIGB2B**, i.e. **BOI UK**. No evidence of ROI or EUR support. Its blog says feeds check hourly [S].
- **Messaging:** SMS and email. No WhatsApp [S].
- **Reviews:** Trustpilot **4.8/5 (369)**. Praise for support. Complaints that accounting and bank reconciliation are hard to use, and about setup learning curve and cost [P].

**Arthur Online** (arthuronline.co.uk) - landlords and agents (Capterra: 25-300 units); owned by Aareon (deal closing planned 29 Jan 2021)
- **Pricing [P] (GBP, billed annually, VAT not stated):**
  - Standard **£82.50/month** including 55 units, then £1.50/unit.
  - Professional £96/month including 60 units, then £1.60/unit.
  - Enterprise £126/month including 70 units, then £1.80/unit.
- **All plans [P]:** tenant portal and app, owner and contractor access, live bank feed and reconciliation, email and in-app messaging, **SMS**, mail merge, e-signatures, Xero, Zapier, referencing, work orders, automated events.
  - Professional and above add message templates, rent reviews and white-label.
  - A "unit" can be a room.
- **WhatsApp:** only via third-party connectors (Integrately, Whippy). A case study says the landlord uses Arthur's in-app messaging *instead of* WhatsApp group chats [S].
- **Ireland:** GBP pricing, no Irish features. Capterra Ireland rates it 3.9/5 (16 reviews) [S].
- **Reviews:** Trustpilot **3.4/5 (542)**. Recurring 2026 complaints: slow or unresponsive support, outages, billing and cancellation problems, agreement templates not updated for new renters' rules [P].

**Hammock** (usehammock.com) - "the accounting platform for UK landlords"
- **Pricing [P] (GBP, ex VAT, 20% off annual, 30-day trial):** Basic £8/month (1-3 properties), Standard £15 (4-10), Plus £25 (11-20), Beyond £31.50 (21+).
- **Bank and rent [P]:** Open Banking via **TrueLayer**, unlimited feeds, real-time automatic rent reconciliation, landlord notified of late or missing rent. Read-only access; cannot initiate payments [S].
- **Other:** HMO feature (plan mapping inconsistent), MTD [P].
- **Not offered:** tenant portal, tenant messaging, e-sign, deposits, maintenance [P].
- **Coverage:** UK only.
- **Reviews:** Trustpilot **4.5/5 (110)**. Main complaint is phone support access [P].

**Lendlord** (lendlord.io) - UK landlord platform (also has finance-broking services)
- **Pricing [P]:** Free; **Premium £12/month or £99/year**; **Premium Plus £36/month or £299/year**.
- **Features by tier [P]:**
  - Premium: Open Banking via **Plaid** (up to 3 accounts), Tenants App (up to 10 tenants), tenant communications (channels unspecified), e-signatures (15/month), MTD.
  - Premium Plus: unlimited accounts, tenants and e-signatures.
- **Coverage:** UK (it also has a Canada plans page) [S].
- **Reviews:** Trustpilot 4.8/5 (57), but mostly about finance deals, not the software [P].

**Landlord Studio** (landlordstudio.com) - global small-landlord accounting and management app
- **Pricing:**
  - US [P]: Go free (3 units); Pro $12/month ($144/year); Pro Plus $28/month; extra units $1-1.20.
  - UK [P]: MTD Go free; **Pro £15/month + VAT (£12 annual)**; Pro Plus £30/month + VAT (£24 annual); 3 units included, then £1.20 + VAT per unit.
- **Ireland [P]:**
  - Listed on Xero's Irish app store (4.8/5, 6 reviews).
  - **Bank feeds via Plaid only in the USA, UK and Canada** (help centre). **Online rent collection is US-only** (Xero IE listing).
  - No EUR or Ireland pricing.
- **Features:** Automated rent reminders and receipts (Pro), manual emails, tenant portal, maintenance [P].
- **Reviews:** Capterra 4.9/5 (146) [S]. Trustpilot 3.0 (4 reviews). One Nov 2026 complaint describes an account suspended after a tenant paid from someone else's account [P].
- [I] In Ireland it works only as a manual ledger plus Xero sync.

**August** (augustapp.com) - UK landlords (England, Scotland, Wales)
- **Pricing [P] (GBP; annual saves 20%):** Free (2 tenancies, 1 bank account); Growth **£8.99/month** (5); Portfolio £14.99 (20); Portfolio+ £29.99 (unlimited).
- **Bank and payments [P]:**
  - Open Banking via **Plaid**.
  - **Tenants pay by Open Banking payment initiation:** they pick their bank in the app and confirm a pre-filled payment. Free for both sides. No automatic recurring payments; standing orders still possible.
  - In-app reminders before rent is due.
- **Other features [P]:** Free tenant app (rent, documents, maintenance), e-signing, HMO support, MTD.

**OpenRent** (openrent.co.uk) - UK letting portal with add-on management
- **Smart Rent Collection [P]:** **£10/month (VAT exempt)**, requires the "Rent Now" package.
  - Each tenancy gets a **unique bank account**. Same-day payout to the landlord.
  - Automatic late-rent chasing and referral to legal partners. Dashboard.
  - UK only.
- **Reviews:** Trustpilot **4.4/5 (8,889, company-wide)**. One complaint says it was "tricky to confirm that the first month's rent had been paid" [P].

**ZenRent** (zenrent.co.uk) - UK landlords, including HMO
- **Pricing [P] (GBP, includes VAT, monthly):** Essential free (1-2 properties, no WhatsApp); **Standard £19.99 (2-10 properties, WhatsApp)**; Professional £29.99 (unlimited, WhatsApp).
- **Features [P]:**
  - **WhatsApp messaging to tenants from one inbox** for rent reminders, maintenance updates, notices and queries. Scheduling and API type not stated.
  - Open Banking bank link (paid plans), tenant portal with payments, maintenance work orders.
  - Gas, EPC and EICR certificate alerts, MTD.

**Lettie** - UK WhatsApp maintenance-reporting AI
- **Pricing:** **Free for up to 4 properties**; from **£2.50 per property per month** beyond [S, Landlord Today 6 Aug 2026]. Capterra lists £5/£10/£20 tiers [S].
- **Features [S]:** Tenants report via WhatsApp with photo analysis and a time-stamped audit trail. Integrates with Street.co.uk.

**COHO** (coho.life) - UK shared-living, HMO and co-living management plus listings
- **Features [P]:** Tenant onboarding, compliance documents, maintenance, in-app messaging, SMS viewing confirmations.
- **Pricing [S, Capterra AU]:** **£1 + VAT per room (or single let) per month**.

**StuRents** (sturents.com) - UK student-property marketplace with operator tools
- **Features [P]:** Enquiry and tenancy messages, **broadcast messages and group chats** (on the "Operations" upgrade), automations. Pricing is on separate pages that were not fetched. UK only.

### 4.2 UK agent-side platforms (serve agents, not small landlords)
| Product | Who it serves | Ireland | Pricing (as checked) | Messaging / notable | Source |
|---|---|---|---|---|---|
| Goodlord | UK letting agents: referencing, e-sign, embedded rent collection, accounting (2025) | No Irish presence found | Not public (pricing URL returned 404) | Used Tink for open-banking income checks in referencing (2023) | [S] |
| Fixflo | Agents and property managers: repairs portal, contractor app | Irish customers exist, e.g. Liberty Blue (Waterford) case study [V] | Plan "price on request" + **£75/month software fee**; **minimum 50 properties**; contractor marketplace from £0.30/unit/month; GBP | Texts and emails; no WhatsApp listed | [P] fixflo.com/pricing/lettings |
| Re-Leased | Commercial and mixed portfolios | "United Kingdom & Ireland" active market; EUR is a billing currency | Price on request (Core / Pro / Enterprise) | Tenant portal and app, arrears automation, SMS (Pro) | [P] re-leased.com/pricing |
| Property Hive | Agency websites (WordPress plugin) + free CRM | UK portals only; no Daft/MyHome | £199-£1,499/year ex VAT (1-10 sites) | Not a landlord tool | [P] wp-property-hive.com/pricing |
| Alto, Jupix, Expert Agent (Alto Software Group) | UK estate and letting agent CRMs; ASG spun out of Houseful (Zoopla group) Jan 2025 | No Irish evidence | Not public | — | [S] |
| Reapit | UK and Irish agency CRM | Yes (agents) | Not public | WhatsApp via third-party extension only | [S] |
| Street.co.uk | UK agency CRM | — | Demo only | **Automated WhatsApp notifications** (valuations, viewings, offers) | [P] street.co.uk/integrations/whatsapp |
| Lanten | WhatsApp maintenance hub for agents | — | about £1/door/month, £50 minimum [V] | Tenants keep using normal WhatsApp; staff work in a web app | [S] |

---

## 5. Accounting tools Irish landlords use, and how they get BOI ROI feeds

| Tool | BOI ROI feed? | Mechanism / notes | Source |
|---|---|---|---|
| **Xero (Ireland)** | **Yes**: Bank of Ireland **personal and business** | "Bank feeds are delivered via **Tink** for AIB (personal & business), Bank of Ireland (personal & business), and PTSB. Other banks require manual import." Transactions are pulled **each business day**. History: Irish feeds were switched off from 1 Jan 2021 because Xero's UK FCA licence could not be passported after Brexit. Xero then set up an EU entity and live feeds were returning by Oct 2022. Prices on the IE page displayed in USD to my fetcher (Starter $32, Standard $54, Premium $82 per month, with 90% off the first 3 months); EUR figures not captured. | [P] xero.com/ie/pricing-plans ; xero.com/ie/accounting-software ; blog.xero.com (updated 28 Oct 2025) ; [S] beyond.ie (31 Oct 2022) |
| **QuickBooks Online (Ireland)** | Listed | The IE bank-feeds page lists Bank of Ireland, AIB, Fire, Revolut, Transferwise and Ulster Bank, "PSD2 Open Banking compliant", at "no extra cost". It does not specify ROI vs UK. EEA connectivity moved to Intuit Ireland Software Ltd (2024). The community reports BOI reconnection problems. | [P] quickbooks.intuit.com/ie/bank-feeds ; [S] Intuit help, community |
| **Sage Accounting (Ireland)** | Listed | Sage IE says it connects to Bank of Ireland, AIB, Ulster Bank, Revolut, HSBC and PTSB. Its supported-banks page lists BOI "Business On Line" and "365 online". Sage 50 community threads report BOI connection failures. | [S] (sage.com/en-ie pages returned 403 to my fetch) |
| **Big Red Cloud** (Irish; formerly Big Red Book) | Via Plaid | Open Banking "securely connects directly to your Bank through **Plaid**". **BOI Business On Line users must enable third-party data sharing in BOL settings first.** CSV import is the fallback. | [P] bigredcloud.freshdesk.com article |
| **Bullet** (Irish, bullethq.ie) | Not stated | Says it is registered as an **Account Information Service Provider**. Revolut integration mentioned in a testimonial. Price is in an image, not readable. | [P] bullethq.ie |
| **Surf Accounts** (Irish) | Unknown | Site returned HTTP 530 at check. Apideck lists it as "not yet supported". No BOI evidence found. | [S] |
| **Landlord Vision** (UK) | BOI **UK** only | B365 logo with BIC BOFIGB2B | [P] |
| **Landlord Studio** | No | Plaid feeds US/UK/Canada only | [P] |

**BOI ROI Open Banking rules [P] (bankofireland.com/accountaccess/help-roi):**
- Channels: 365 online (personal) and Business On Line (business). Covers current, demand-deposit and credit-card accounts.
- For account-information access, BOI asks customers to **authenticate at least every 90 days**.
- Business On Line users need **administrator-granted access** before using Open Banking.
- Disconnection: 365 Profile > Open Banking Connections, or BOL Admin > Open Banking Connections.

**Payment-collection rails seen in this market:**
- **GoCardless (EUR) [P]:** Standard 1% + €0.20 per transaction, capped at €2 domestic/eurozone; Advanced 1.25% + €0.20, capped at €2.50; no monthly fee for most users (page dated 3 Dec 2026). Used by Rentalize (Direct Debit and Instant Bank Pay).
- **Stripe:** used by SmartRent (trades payments) and EstatePilot [P/S].
- **Card/PayPal:** Rentalize tenant portal [P].
- **Unique-reference bank transfer:** SmartRent [P].
- **Unique virtual account per tenancy:** OpenRent, UK [P].
- **Open Banking payment initiation:** August, UK, via Plaid [P].

---

## 6. Comparison tables

### 6.1 Commercial snapshot (self-managing-landlord tools)
| Product | Origin | Target | Ireland fit | Entry price for a small landlord (checked 5 Dec 2026) | Reviews |
|---|---|---|---|---|---|
| TenantSync | IE | Agents; Starter for landlords | Built for IE (EUR, RTB) | €20/month (no Open Banking); €99/month with Open Banking | none |
| Rentalize 360 / Core | IE | 360: landlords 1-50; Core: agents/AHBs | Built for IE and UK | 360: TBA (not launched); Core from €199/month; Open Banking at €2,450/month | few or none |
| propdesk.ie | IE | Self-managing landlords | Built for IE | Free (1 property); €12/month billed yearly | none found |
| SmartRent.ie | IE | Self-managing landlords | Built for IE | €29/month (1-3); €89/month (4-10) | none found |
| Tenabl | IE | All landlords (WhatsApp AI) | Built for IE (beta) | Free in beta; pricing TBA | none (beta) |
| Landlord Vision | UK | Landlords | GBP; BOI UK only | Premium £39.97/month ex VAT (15 tenancies) | TP 4.8 (369) |
| Arthur Online | UK (Aareon) | Landlords and agents | GBP; no IE features | £82.50/month (55 units, billed annually) | TP 3.4 (542) |
| Hammock | UK | Landlords (accounting) | UK only | £8-£31.50/month ex VAT | TP 4.5 (110) |
| Lendlord | UK | Landlords | UK | Free; £12/month or £99/year | TP 4.8 (57, mixed) |
| Landlord Studio | Global (US and UK sites) | Small landlords | App available; no IE feeds or collection | £15/month + VAT (UK) / $12 (US) | Capterra 4.9 (146) [S] |
| August | UK | Landlords | UK only | Free (2 tenancies); £8.99/month | — |
| OpenRent | UK | Landlords | UK only | £10/month rent collection | TP 4.4 (8,889) |
| ZenRent | UK | Landlords, HMO | UK only | Free (1-2); £19.99/month incl VAT with WhatsApp | — |
| COHO | UK | HMO / co-living | UK only | £1 + VAT per room per month [S] | — |

### 6.2 Capability matrix (Y = yes per vendor page; "-" = not found/not mentioned; ~ = partial)
| Product | Tenant portal | Rent schedule & arrears | Auto bank match | **BOI ROI** | Payment rails | Email | SMS | WhatsApp | Automated / scheduled reminders | E-sign | Deposits | Maintenance | Rooms / HMO / joint | Mobile app | RTB / IE rules |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TenantSync | Y | Y | Y (6-hourly, Standard+) | **Claimed [V]** | bank transfer (AIS match) | Y (+bulk) | contractors | contractors only (Growth+) | deadline digests; tenant reminders unclear | Y | - | Y | - | Y | Y (dates, Part 4, cap calc; landlord files) |
| Rentalize Core | Y (app) | Y | Professional tier only | banks not named | card, PayPal, GoCardless DD / Instant Bank Pay | ? (in-app messaging; channels unspecified) | - | - (anti-WhatsApp stance) | Y (payment reminders) | Y | UK protection only | Y | - | Y | Y (RTB export, 2026 calc, Part 4, HAP) |
| Rentalize 360 | tenant app (separate) | Y (manual entry) | - | - | manual | ? | - | - | arrears alerts / daily summary | Y | field | add-on | - | not launched | tracking only |
| propdesk.ie | Y (web) | Y (manual) | - | - | manual | Y | - | - | email before due | - | - | Y | - | web | Y (dates, "RPZ" checks) |
| SmartRent.ie | Y | Y | - (unique ref) | - | bank transfer; Stripe Connect for trades | ? | ? | ? | compliance alerts | Y | records | Y | - | - | Y (forms, RPZ calc) |
| Tenabl | via WhatsApp | Y (tracking) | - | - | tenant pays as usual | - | - | **Y (core)** | late-rent reminders | - | - | Y | - | iOS beta | - |
| Landlord Vision | Y (Standard+) | Y | Y (hourly [S]) | **BOI UK only** | — | Y | Y (Premium+) | - | "early warning" | Y | - | Y | **Y (rooms, per-tenant schedules)** | Y | n/a (UK) |
| Arthur Online | Y (+app) | Y | Y | - | — | Y | Y | third-party only | Y (automated events) | Y | - | Y | Y (unit = room) | Y | n/a |
| Hammock | - | Y | Y (TrueLayer) | - | — | - | - | - | landlord alerts only | - | - | - | HMO | Y | n/a |
| Lendlord | Y (Tenants App) | Y | Y (Plaid) | - | — | ? | ? | - | ? | Y | ? | ? | ? | Y | n/a |
| Landlord Studio | Y | Y | US/UK/CA only | - | US-only collection | Y | - | - | Y (Pro) | separate page | - | Y | ? (has a student-housing marketing page [S]) | Y | n/a |
| August | Y (app) | Y | Y (Plaid) | - | Open Banking pay-by-bank | opt. | opt. | - | Y (in-app) | Y | - | Y | HMO | Y | n/a |
| OpenRent | Y | Y | own accounts | - | unique account per tenancy | Y | ? | - | auto chasing | ~ (contracts via Rent Now [S]) | ? | — | - | ? | n/a |
| ZenRent | Y | Y | Y (Open Banking) | - | portal payments | ? | ? | **Y (inbox)** | ? | - | - | Y | HMO | ? | n/a |

---

## 7. What an Irish student landlord could realistically use today [I, built on the facts above]

1. **Irish landlord tools usable now:**
   - **TenantSync Standard (€99/month)** is the only one claiming automatic BOI ROI rent matching. Caveats:
     - new and unreviewed; now agent-oriented;
     - no room or bed model;
     - no tenant-facing WhatsApp;
     - the BOI claim is unverified.
   - **propdesk.ie** (€0-€12/month) and **SmartRent.ie** (€29-€89/month): cheap Irish ledgers with RTB helpers and tenant portals, but rent confirmation is manual.
   - **Tenabl** (free beta): WhatsApp-first, but unproven. Rent is confirmed by the tenant rather than read from the bank.
2. **The "bank truth" layer most Irish landlords can get today** is **Xero, QuickBooks, Sage or Big Red Cloud** connected to BOI ROI. Xero uses Tink; Big Red Cloud uses Plaid. The landlord then reconciles rent by hand or in a spreadsheet, without tenant-level arrears logic, tenant portal or messaging.
3. **UK tools** (Landlord Vision, Arthur) have the best room/HMO and tenant-portal models. In ROI they are only manual ledgers: GBP, no BOI ROI feed, UK compliance content.
   - Hammock, August, OpenRent, Lendlord and ZenRent rely on UK banks or payment rails and are not viable.
4. **Agent CRMs** (Letman, Property CRM, Reapit, Rentalize Core, Fixflo, Goodlord, Alto) are too expensive or agent-shaped for 1-50 units. Examples: Property CRM €100/month on a 2-year contract; Rentalize Growth €695/month; Fixflo minimum of 50 properties.

## 8. Implications for the founder's app

**Copy (proven patterns):**
- AIS bank matching with a **review queue for ambiguous payments** and same-day arrears flags (TenantSync). Hourly or real-time refresh as a UK benchmark (Landlord Vision, Hammock).
- **Unique payment reference per tenant or tenancy** (SmartRent) or a unique account per tenancy (OpenRent), so matching is reliable.
- **Pay-by-bank link** with a pre-filled amount and reference (August's payment-initiation flow) as an optional tenant payment path.
- **Room-level data model with per-tenant rent schedules, counting a joint tenancy once** (Landlord Vision). Per-room pricing (COHO £1/room) as a pricing reference.
- **WhatsApp inbox for reminders, notices and maintenance** (ZenRent, Tenabl). WhatsApp repair triage with photo capture and a **time-stamped audit trail** (Lettie, Lanten). Lettie's audit-trail framing answers Rentalize's "WhatsApp has no audit trail" criticism.
- **Free tier for 1-2 properties** is the market norm (propdesk, August, ZenRent, Lendlord, Landlord Studio, Lettie up to 4).
- EU data hosting (propdesk: Frankfurt) and income/expense statements for Form 11 (propdesk).

**Avoid:**
- Heavy, agent-style complexity, slow support, and billing or cancellation friction: Arthur's main Trustpilot complaints.
- Locking accounts when rent comes from a **third party**. A Landlord Studio review describes a suspension after a tenant paid from someone else's account. Student rent is often paid by parents, so the model must allow multiple payers per tenant [I].
- Out-of-date legal templates (an Arthur complaint). Irish rules changed on 1 March 2026, and propdesk still says "RPZ".
- Long contracts (Property CRM's 2-year term) and per-plan caps on bank accounts (TenantSync's 1/3/5).

**Gaps to exploit:**
1. **Affordable BOI ROI rent confirmation for small landlords.** Today it costs €99/month (TenantSync) or €2,450/month (Rentalize Professional). The alternative is a general accounting package with no tenant logic.
2. **Joint-lease rent split by payer.** One lease, five students and possibly parents paying separate transfers. Each transfer must be matched to a share, with house-level and per-person arrears. Not seen in Irish tools [I].
3. **Academic-year lifecycle.** Sept-May and semester leases, re-letting for the next year, the 6-month mark, and SSA windows (41 weeks; 1 May-1 Oct, 28-day notice) where SSA applies. Not modelled by any tool found [I].
4. **Scheduled WhatsApp messaging, to an individual or a whole house.** Examples: rent-due reminders, bin days, meter-reading requests, end-of-year checkout. No Irish or UK landlord product offers scheduled or group WhatsApp broadcasts. Tenabl (beta) is reactive; StuRents offers broadcasts in-app, not on WhatsApp.
5. **Utilities for shared houses.** Electricity and gas bill capture, split per room or tenant, meter readings at move-in and move-out, and compliance with the RTB rule that charges must be in the agreement and not paid upfront. Only Tenabl links bills to a property.
6. **Deposit workflow.** Receipts, check-in/out photo inventory, deductions and timely return. Irish tools at most record the deposit amount (SmartRent, Rentalize 360).
7. **2026 Irish rules engine** [I]:
   - Rent-setting notice generator with 3 RTB Rent Register comparables.
   - 2%/CPI cap calculator.
   - 6-month termination window and same-day RTB copy of the Notice of Termination.
   - **Count of tenancies for the 1-3 vs 4+ test.** Room-by-room leases can tip a landlord into "large landlord" status (needs legal confirmation).
   - Bundling RTB registrations to use the €170 composite fee (up to 10 tenancies, same building).
8. **Trust and distribution.** Irish entrants have no reviews yet, so the market is open. Student-specific channels already exist: StudentPad and Accommodation Pad used by institutions, and Myroom (€4.99 per listing).

---

## 9. Open questions (not resolved in this run)

1. Does TenantSync's BOI ROI Open Banking connection actually work for **Business On Line** and **365 online** accounts? Which aggregator does it use, and how does it handle BOI's ≥90-day re-authentication? This needs a hands-on trial.
2. Is BOI ROI's re-authentication interval really 90 days today? BOI's help page says "at least every 90 days". The EU RTS amendment allowed 180 days for TPP-initiated access; another workstream should check.
3. Does a private house let exclusively to students count as **Student Specific Accommodation (SSA)**? This affects termination rules, the 41-week limit, advance-rent rules and the 1 May-1 Oct exit window.
4. Do **separate room leases in one house** each count as a "tenancy" for the 4+ "large landlord" test, and for RTB composite-fee bundling? (Probably yes for registration; legal confirmation needed.)
5. How does Tenabl confirm rent in practice (tenant self-report, bank, or other)? What will it charge, and when does it launch publicly? Does it use the WhatsApp Business Platform with scheduled templates?
6. Rentalize 360 launch date and price. Is "€15/month early access" ([S]) real?
7. Bank feeds for Surf Accounts and Bullet: BOI ROI coverage and provider not confirmed.
8. Xero Ireland EUR plan prices (my fetch showed USD); Sage IE pages blocked (403).
9. Not researched because of the search budget: PayProp in Ireland; UK student utility-bill-splitting services; the status of Ireland's tenant deposit protection scheme; Goodlord/Reapit/Alto prices (not public); StuRents and COHO pricing pages; Irish landlord forum (boards.ie) sentiment on these tools.
10. WhatsApp Business Platform rules and costs for automated rent reminders, which may restrict scheduled marketing-type messages. This is for the messaging workstream.

---

## 10. Sources (all accessed 5 Dec 2026; [P] primary, [S] secondary)

Irish products
- [P] https://tenantsync.ie ; https://tenantsync.ie/pricing ; https://tenantsync.ie/solutions
- [P] https://apps.apple.com/app/tenantsync/id6752671566
- [S] https://www.capterra.ie/software/1079790/TenantSync ; https://www.getapp.ie/software/2082763/tenantsync (403 on direct fetch; content via search summaries)
- [P] https://rentalize.com/ ; https://rentalize.com/rentalize-360/ ; https://rentalize.com/best-property-management-software-irish-landlords-2026/ (vendor blog, 14 Jun 2026)
- [S] https://www.capterra.com/p/10048576/Rentalize/
- [P] https://propdesk.ie/
- [P] https://smartrent.ie/
- [P] https://tenabl.app/
- [P] https://lette.ai/ ; [S] https://tech.eu/2026/10/27/lette-raises-65m-to-scale-ai-automation-for-uk-rental-operators/ ; https://bdaily.co.uk/articles/2025/10/21/lette-ai-raises-14-million-to-scale-platform
- [P] https://www.letman.ie/
- [P] https://propertycrm.ie/features.html ; https://images.propertycrm.ie/resources/docs/pcrm_brochure.pdf (quotation dated Oct 2026)
- [S] https://www.capterra.co.uk/software/1239051/EstatePilot
- [P] https://tiltaffinity.com/ ; [S] https://www.aareon.co.uk/News/Aareon-acquires-best-in-class-SaaS-player-Arthur-Online.607329.html
- [S] https://www.echolive.ie/nationalnews/arid-41365165.html (RentDodo, 1 Apr 2024)
- [S] https://www.thinkbusiness.ie/articles/myroom-national-room-rental-platform-irish-launch/
- [P] https://twinlyhomes.com/resources/landlord-software-ireland (updated Nov 2026)
- [S] https://tech.eu/2026/02/10/ai-native-proptech-startup-marc-backed-by-a-group-of-angel-investors/ ; https://techbuzzireland.com/2026/10/22/real-estate-spend-intelligence-platform-marc-raises-5m-to-accelerate-north-american-expansion
- [S] https://www.g2.com/products/rentpackage/reviews
- [S] https://www.capterra.ie/software/37359/reapit-property-sales
- [S] https://www.thejournal.ie/daft-chatgpt-app-6990287-Mar2026 (headline only)

UK products
- [P] https://www.landlordvision.co.uk/pricing/ ; https://www.landlordvision.co.uk/banking-integration.html ; https://uk.trustpilot.com/review/www.landlordvision.co.uk
- [P] https://www.arthuronline.co.uk/pricing ; https://uk.trustpilot.com/review/arthuronline.co.uk ; [S] https://www.capterra.ie/software/145260/arthur-online ; https://integrately.com/integrations/arthur-online/whatsapp
- [P] https://www.usehammock.com/pricing ; https://uk.trustpilot.com/review/usehammock.com ; [S] https://www.usehammock.com/open-banking/
- [P] https://intercom.help/lendlord/en/articles/12126305-lendlord-plans-features-guide ; https://uk.trustpilot.com/review/lendlord.io
- [P] https://www.landlordstudio.com/pricing ; https://www.landlordstudio.com/uk/pricing ; https://help.landlordstudio.com/en/articles/3906690-how-to-setup-bank-feeds-desktop ; https://apps.xero.com/ie/app/landlord-studio ; https://uk.trustpilot.com/review/www.landlordstudio.com
- [P] https://www.augustapp.com/pricing ; https://intercom.help/august-fdb1e1d54834/en/articles/9832711-how-payments-work-in-august
- [P] https://www.openrent.co.uk/rentcollection/about ; https://uk.trustpilot.com/review/www.openrent.co.uk
- [P] https://www.zenrent.co.uk/ ; https://www.zenrent.co.uk/pricing
- [S] https://www.landlordtoday.co.uk/breaking-news/2026/08/free-maintenance-reporting-tech-for-small-scale-landlords/ ; https://www.capterra.co.uk/software/1085782/Lettie
- [P] https://www.coho.life/ ; [S] https://www.capterra.com.au/software/1022425/coho
- [P] https://sturents.com/
- [P] https://www.fixflo.com/pricing/lettings ; [S] https://fixflo.com/resources/success-stories/libertyblue-2
- [P] https://www.re-leased.com/pricing
- [P] https://wp-property-hive.com/pricing/
- [S] https://onlinemarketplaces.com/articles/houseful-spins-off-alto-software-group
- [P] https://street.co.uk/integrations/whatsapp ; [S] https://lanten-site.pages.dev/pricing.html
- [S] https://blog.goodlord.co/how-to-automate-rent-collection (Goodlord pricing URL https://www.goodlord.com/pricing returned 404)

Accounting, banking, payments
- [P] https://www.xero.com/ie/pricing-plans/ ; https://www.xero.com/ie/accounting-software/ ; https://www.xero.com/ie/programme/open-banking/ ; https://blog.xero.com/news-events/uk-bank-feeds-reliability/
- [S] https://beyond.ie/accounting-advice-ireland/xero-return-of-live-bank-feeds-other-news/
- [P] https://quickbooks.intuit.com/ie/bank-feeds
- [S] https://www.sage.com/en-ie/sage-business-cloud/accounting/features/connect-my-bank/ ; https://www.sage.com/en-ie/integrated-payment-solutions/supported-banks/ (403 on direct fetch)
- [S] https://communityhub.sage.com/gb/sage-50-accounts/f/general-discussion-ireland/258841/firewall-whitelist-query---bank-of-ireland-connection-issue-in-sage-application/619760
- [P] https://bigredcloud.freshdesk.com/support/solutions/articles/157000368693-setting-up-bank-feeds-open-banking-connections
- [P] https://www.bullethq.ie/ ; [S] https://www.apideck.com/accounting-software/surf-accounts.md
- [P] https://www.bankofireland.com/accountaccess/help-roi/
- [P] https://gocardless.com/en-ie/pricing/
- [S] https://www.boards.ie/discussion/2058049345/xero-and-sage-bank-feeds (undated anecdote)

Irish official
- [P] https://rtb.ie/register-tenancies/register-a-tenancy/how-to-register/
- [P] https://rtb.ie/register-tenancies/register-a-tenancy/registration-fees/
- [P] https://rtb.ie/renting/rental-law-changes-from-1-march-2/
- [P] https://rtb.ie/wp-content/uploads/2026/02/New-Rental-Rules-Landlord-Overview.pdf
- [P] https://rtb.ie/wp-content/uploads/2026/08/Student-Renting-Handbook-WEB-English.pdf
- [S] https://www.gov.ie/en/service/b1d3f-find-and-advertise-student-accommodation-and-digs (403 on direct fetch)
