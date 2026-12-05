# A3: Student-housing, co-living, HMO and room-by-room platforms (incl. Ireland)

Research dimension A3 for a founder planning a SaaS product for Irish landlords who let houses room-by-room to third-level students. The leases follow the academic year, usually as one joint lease per house and sometimes as one lease per room. The two must-haves are (1) automatic confirmation that rent has landed in the landlord's Bank of Ireland account and (2) easy messaging of tenants, ideally scheduled and ideally over WhatsApp.

- **Date checked:** 5 December 2026. Every price below was read on that date unless another date is given.
- **Legend:**
  - **[F]** Fact from an official or primary source (statute, regulator, the vendor's own pricing or help page).
  - **[V]** Vendor marketing claim, not independently verified.
  - **[S]** Secondary source: an aggregator, news story, directory, or a search-engine snippet of a page I could not open.
  - **[I]** My own inference.
- **Limits of this pass:**
  - These sites blocked direct fetches, so their claims come from search snippets and are labelled [S]: Yardi (Cloudflare challenge), gov.ie, ucd.ie, irl.eu-supply.com, and Capterra.
  - The shared web-search budget ran out near the end. A few items are therefore marked "not verified".
  - Some pages that earlier sources pointed to no longer exist. The Host Dublin page now returns 404, and the Uninest site returned HTTP 522. This is flagged where relevant.
- **Scope:** This file covers student, PBSA, co-living and HMO software and channels. Generic landlord property-management tools, bank and open-banking APIs, and WhatsApp Business policy are covered in depth by other dimensions. They appear here only where a student or HMO product uses them.

---

## 1. Summary

1. **The enterprise PBSA and university systems solve the academic-year cycle, but they are built for operators with hundreds of beds, sold through demos, and none of them advertises WhatsApp.**
   - The systems are StarRez, Kinetic Kx, Yardi Voyager Student / RentCafe Student IQ, Entrata Student, RealPage Student and the Irish vendor TCAS Online.
   - Features they cover:
     - Leasing by bed or room on academic terms [S, Yardi].
     - Roommate self-selection and roommate agreements [V, StarRez].
     - Guarantor portals [S, Yardi].
     - Bulk move-ins [V, StarRez; S, Yardi].
     - Renewal intent and waitlists [V, Entrata].
     - Deposit reconciliation at departure [S, Kx].
   - Communications are email, SMS, portal or app, and text or chat. No native WhatsApp was found in any of them [F/V, StarRez comms page; S, Yardi].
   - Entrata says it targets operators with "500+ beds" [V].
   - No public prices were found for StarRez, Kx, Yardi, Entrata, RealPage or TCAS.
2. **Kinetic (Kx) is the incumbent in Irish university residences.**
   - UCD Residences runs bookings and property management on Kinetic Solutions [S, UCD privacy notice, Dec 2024].
   - TCD published a notice to renew Kx support [S, eu-supply notice].
   - Kinetic says it "partners with 80% of higher education institutions in the UK and Ireland" [V, Oct 2023].
   - TCAS Online is a Dublin- and Hertfordshire-based PMS covering student, build-to-rent and co-living, with unpublished "unit-based" pricing [V]. A directory claims it holds ">65% of the Irish student bed market" [S, undated, unverified].
3. **For small landlords, the closest room-by-room analogues are UK products, and none of them operates in Ireland or in euro.**
   - COHO: GBP 30/month for up to 12 units, then GBP 2.50 per unit per month [F].
   - Concurrent, StuRents' property-management system: GBP 0.18 to 1.35 per bed space per month, with monthly minimums of GBP 180 to 1,350 [F].
   - Both offer per-room rent schedules, joint or individual contracts, e-signing, automated reminders and targeted group messaging.
   - Neither offers WhatsApp. Both price in GBP and are built around UK compliance (Right to Rent, deposit protection, HMO licensing).
4. **There is one direct Irish competitor on both must-haves: TenantSync.ie.**
   - It is an Irish company (company no. 806853) with a student-accommodation module [F/V].
   - Bank side: it advertises PSD2 open-banking rent matching naming "AIB, Bank of Ireland, PTSB, EBS, Revolut, N26". Transactions sync every 6 hours, with a review queue for unclear items, from EUR 99/month (Standard, up to 100 units, 1 bank account) [V]. The page means Bank of Ireland in the Republic of Ireland, given the euro pricing and the Irish bank list [I].
   - Student module [V]:
     - Academic-year, semester and summer stays.
     - 41-week terms and 28-day notice.
     - Weekly or instalment rent, with parents as payers.
     - RTB Form 1 drafts with the SSA box ticked.
     - Deposit and advance-rent checks against the one-month limits.
   - WhatsApp: used only for repairs and contractors, on the Growth plan at EUR 149/month [V]. Tenant rent reminders go by email.
   - Announced for 2027: a Sales add-on at EUR 79/month including VAT from 1 June 2027 [F, pricing page].
5. **WhatsApp is the clear gap.**
   - In this segment, WhatsApp appears only in maintenance triage: Lanten (UK, GBP 1 per unit per month, GBP 50 minimum) and TenantSync's Growth plan.
   - Yardi's own Chat IQ covers chat and text. WhatsApp for Yardi comes only through third parties such as Frontdesk [S].
   - Scheduled WhatsApp messages to a whole house or to individual tenants, such as rent-due nudges, bin day and inspection notices, were not found in any student, HMO or PBSA product reviewed. COHO offers scheduled house messages ("rent reminders, bin day notices, house meeting dates") through its own app channel, not WhatsApp [V].
6. **Irish law makes UK-style termly or semester rent plans unlawful for the founder's houses. Payment schedules must be monthly or shorter.**
   - Statute: RTA 2004 s.19B, as substituted on 19 July 2024.
     - A deposit and advance rent are each capped at one month's rent.
     - "A tenancy agreement shall not provide for an advance payment of rent, during the currency of the tenancy" above one month.
     - More than one month may be paid in advance only by a student-specific accommodation (SSA) tenant who pays tuition fees and rent to a single "relevant provider" [F].
   - UK operators bill in three instalments matched to Student Loans Company dates [S, St Andrews; S, Cardiff].
   - Ireland's SUSI pays maintenance grants in nine monthly instalments (higher education: 10 Sep 2026 to 6 May 2027) [F]. This supports monthly rent schedules [I].
   - Yugo Ireland bills its "licence to reside" in "8 equal payments", monthly in advance [F, Yugo Ireland FAQ].
   - An aggregator listing for aparto's The Loom in Dublin shows 15- and 16-week instalments [S]. This looks inconsistent with s.19B and is probably stale or UK-template data [I].
7. **RTB rules shape the product. Most of the founder's houses will be ordinary private tenancies, not SSA.**
   - The RTB says "Simply renting a private property (a room or apartment) to a student does not make the tenancy an SSA" [F].
   - The statutory test in s.3(1A) is a building "used for the sole purpose of providing residential accommodation to students during academic term times" [F]. Whether a whole house let only to students can qualify is an open legal question.
   - Private tenancies created from 1 March 2026 follow new rules [F, RTB]:
     - The tenant gains security of tenure after 6 months.
     - A 6-year tenancy cycle applies.
     - Landlords with 4 or more tenancies, and all company landlords, can end a tenancy only for tenant breach or because the property no longer suits the tenant.
   - Whether a house is let on one joint lease or on separate room tenancies may therefore change a landlord's legal status [I]. This needs legal verification.
   - RTB registration [F]:
     - EUR 40 per tenancy each year.
     - A EUR 170 composite fee covers up to 10 tenancies in the same building when registered on time.
     - The late fee is EUR 10 per month.
     - For SSA, each room must be registered.
8. **Marketplaces bring demand but are not operations tools. Booking commissions are high.**
   - HousingAnywhere: 8% of total contract value plus VAT, minimum EUR 60 plus VAT for a room [F].
   - Spotahome Dublin: 8% per booking, plus an optional rent guarantee [V].
   - Uniplaces and Amber: commission on confirmed bookings at a rate not published [F/V].
   - Daft.ie has a student section with "For Rent" and "To Share" tabs covering about 70 colleges. It has no booking or payment features [F].
   - University off-campus registers are mostly StudentPad (Pad Group, UK). UL, UCC, Maynooth and TU Dublin use it, and UCD runs "Accommodation Pad". They provide listings, alerts and message boards, with no payments [F/S].
   - Demand context [F, Sherry FitzGerald, Feb 2026]: Ireland had 47,600 PBSA beds at end-2025 against 215,585 full-time students in 2024/25, and a deficit of at least 38,900 beds in Dublin, Cork, Galway and Limerick. Founder's landlords rarely need demand tools [I].
9. **Guarantors and parents matter, but Irish supply is thin.**
   - Housing Hand has an Irish guarantor page, last updated 18 March 2025 [F]. Irish prices are not published.
   - UK student pricing on Housing Hand's own pages conflicts: "from GBP 40 a month" on one page, and "60-95% of your share of the monthly rent, subject to a minimum of GBP 295" on another [V/S].
   - Entrata's Homebody Guaranty is US-only [V]. RentCafe has guarantor portals [S]. TenantSync lets "a parent or guarantor ... be the payer and get copies of invoices and reminders" [V].
10. **Bills-included and bill-splitting services are a UK category with no Irish equivalent found.**
    - The UK services are UniHomes, Fused, Glide and acasa.
    - RTB guidance says service charges must be "clearly explained in advance" and must not be used "to circumvent national rent control rules" [F, RTB Student Handbook, Aug 2026].
    - The founder's must-have on electricity tracking is therefore an under-served niche [I].

---

## 2. Irish context that shapes student-platform features (legal and market)

The legal detail belongs to another dimension. This section records only the rules that decide which student-platform features can be copied into Ireland.

| Topic | Rule (Ireland) | Source | Product consequence [I] |
|---|---|---|---|
| Tenancy types | Three types: private residential tenancy; SSA ("accommodation provided exclusively for students during the academic year ... university-operated ... and privately operated"); and digs / rent-a-room, which is a licence where the landlord lives in the home and falls outside the RTB [F] | RTB Student Renting Handbook (Aug 2026); RTB SSA page | The product needs a per-tenancy "regime" field (private / SSA / licence) that drives rules, templates and notices. |
| SSA statutory test | s.3(1A) RTA 2004, inserted 15 July 2019: "a building, or part of a building, used for the sole purpose of providing residential accommodation to students during academic term times". It excludes buildings where an individual landlord also lives. "Student" means a person registered with a "relevant provider". No planning-permission condition appears in the revised text [F] | revisedacts.lawreform.ie s.3 | Open question: can a whole house let only to students qualify as SSA? The RTB says ordinary lets to students are not SSA. |
| Deposit and advance rent | Deposit ≤ 1 month; advance rent ≤ 1 month; the tenancy agreement cannot provide advance rent above 1 month during the tenancy. Exception (since 19 July 2024): SSA tenant paying tuition and rent to the same relevant provider. Applies to tenancies created from 9 Aug 2021 [F]. The RTB handbook adds: "In total, your landlord cannot ask you to pay more than two month's rent to secure a tenancy. This includes any request for advance payment of utilities or other service charges" [F] | revisedacts.lawreform.ie s.19B; RTB handbook p.8 | Monthly (or shorter) schedules only, with an "advance-rent guard" and validation of deposit and upfront totals. UK-style termly plans cannot be offered. |
| SSA specifics | Agreement "should not be more than 41 weeks unless you ask for longer"; the student can end an SSA tenancy "between 1 May and 1 October with 28 days' notice for any reason"; no sub-letting; SSA rents cannot reset to market until 1 March 2029, then once every 3 years [F] | RTB handbook pp.3, 8, 16; RTB landlord guide | Templates for 41-week terms and an end-of-year exit window (if SSA). |
| New private tenancies from 1 March 2026 | Security of tenure after 6 continuous months. New tenancies run as a 6-year "Tenancy of Minimum Duration". Landlords with 4+ tenancies (or any company) may end only for breach or unsuitability. Landlords with 1-3 tenancies have extra grounds. Rent rises once a year by 2% or CPI, whichever is lower. Market reset between tenancies only if the last one ended by tenant choice, tenant breach or unsuitability. "Fixed-term tenants keep the same security of tenure and six-year cycle." Size is counted by tenancies on the day a notice is served: "A landlord with four tenancies in one sub-divided building is still large." [F] | rtb.ie/?p=55283 | Track each tenancy's 6-month date, the landlord's tenancy count, and evidence that a departure was tenant-initiated (needed for a lawful market reset). Joint vs. per-room leases may change "large landlord" status (needs legal check). |
| RTB registration | Register within 1 month of start and every year on the anniversary. EUR 40 per tenancy; EUR 170 composite fee for up to 10 tenancies in the same building if on time; late fee EUR 10/month (resumed for tenancies from 1 March 2024); no fee for a re-let of the same room within 12 months. SSA: "Each room in a unit must be registered"; SSA providers file a Tenancy Data Sheet, as online registration "is not currently available for SSA providers" [F] | RTB fees page; RTB SSA registration page | Registration calendar per tenancy; composite-fee check; Form/TDS pre-fill. |
| Landlord checklist | RTB landlord guide (Aug 2026): use the RTB sample tenancy agreement; take a deposit and issue a receipt; "Do an inventory report with dated photos"; "Keep clear records of all payments and communications"; give rent receipts or statements; give notice of inspections. Fines up to EUR 15,000 plus costs up to EUR 15,000 [F] | RTB Guide for landlords (Aug 2026) | Core features: e-signed RTB-based lease, receipts, dated-photo inventories, a message and payment audit log, inspection notices. |
| Deposit return | "as soon as possible"; deductions only for "unpaid rent, damage beyond normal wear and tear, unpaid utility bills, or insufficient notice" [F] | RTB handbook p.15 | Deposit-settlement workflow restricted to these deduction categories. |
| Rent setting notice | At the start of a tenancy the landlord must give the tenant and the RTB a notice explaining how the rent was set; the RTB says to give three examples from the RTB Rent Register [F] | RTB handbook p.9; rtb.ie/?p=55283 | Generate the rent-setting notice with comparables. |
| Digs | Licence, outside the RTB. TU Dublin 2026/27 caps for owner-occupied digs (bills included): single 7 days/week EUR 185/week or EUR 740/month; single 5 days/week EUR 145/week or EUR 580/month. Deposit ≤ 1 month and deposit plus upfront rent ≤ 2 months under the DFHERIS framework. Rent-a-Room relief up to EUR 14,000/year [F, as stated by TU Dublin] | TU Dublin host-family page | Out of the founder's core segment, but digs compete for the same students. |
| Student income timing | SUSI maintenance grants are "paid directly into your bank account by electronic fund transfer (EFT) in nine instalments"; higher education dates run 10 Sep 2026 to 6 May 2027, one per month [F] | susi.ie/payments | Monthly due dates, ideally aligned a few days after SUSI payment dates [I]. |
| Market size | PBSA stock 47,600 beds (end-2025); 215,585 full-time students (2024/25); deficit of at least 38,900 beds in the four main cities (53,000 under a shorter-commute assumption); about 2,600 beds under construction; 13,800 permitted, 35% of them on hold [F] | Sherry FitzGerald, 17 Feb 2026 | The private house-share segment remains structurally needed. |
| Room prices | Daft Room Rental Report Q4 2025: average double room in a shared home EUR 775/month (as cited by TheJournal) [S] | thejournal.ie (Apr 2026) | Benchmark for a "rent per room" data model. |

---

## 3. Enterprise PBSA and university housing systems

### 3.1 Comparison table

| System | Segment | Irish presence | Public pricing | Student-specific features (evidence) | Payments | Messaging (WhatsApp?) |
|---|---|---|---|---|---|---|
| **StarRez** (StarRez Inc., US/AU) | Universities, PBSA, BTR | No Irish customer found (not verified either way) | Not public ("Request Pricing") | Room self-selection; "Real-time roommate search, communication and matching"; roommate agreements tracked by staff; scheduled move-ins "to avoid congestion"; mobile inspections; ESA tracking; "Flexible Gender Options" [V] | "automatic recurring payments", "flexible billing due dates"; integrations named: PayPal, SagePay, Xero, Quadient, Oracle; DocuSign, Twilio, Salesforce, Workday [V] | Email (drag-and-drop templates, AI drafting), SMS broadcast, Resident Portal, two-way portal, trigger-based automated email/SMS [V]. **No WhatsApp** on the communications page [F, absence]. Chainels (Dutch tenant app) lists a StarRez integration as "coming soon" [V] |
| **Kinetic Solutions: KxStudent / KxWelcome / KxEngage** (UK, Volaris-owned) | UK and Irish universities, PBSA | **UCD** Residences bookings and property management run on Kinetic Solutions [S, UCD privacy notice Dec 2024]. **TCD** notice to renew Kx support for residential accommodation management "for staff and student residents including financial management" [S] | Not public | Application to departure; G2 lists "departure management and deposit reconciliation" and "summer and short-stay booking management" [S]. KxEngage white-label apps (e.g., "Reaseheath Engage", "PfP Students"): announcements and reminders, space booking, surveys, digital door keys, maintenance reporting, billing [S, App Store] | Billing in app [S] | Announcements in app; channels not specified. No WhatsApp found |
| **TCAS Online** (TCAS Software Services Ltd; Dublin 2 and Welwyn Garden City) | Student, BTR, co-living ("hybrid" PMS) | Irish-founded. Raised EUR 650k in 2013 (Enterprise Ireland, Kernel Capital) [S, Silicon Republic]. Crunchbase calls it "market leader in Ireland ... over 65% of the current Irish Student Bed market" [S, undated] | "Flexible unit-based pricing", "threshold pricing", amounts not published [V] | Self-service resident portal, parcel collection; API to payment gateways, finance systems and deposit-protection schemes [V]. Only named customer: Code Student Accommodation [V] | Via API to gateways [V] | Not described |
| **Yardi Voyager Student Housing / RentCafe Student IQ / MyCafe Student app** (US) | Large PBSA (US, UK, EU, APAC) | Press-release title: "Fresh Property Group Consolidates Residential for Rent Operations on Yardi" (UK and Ireland) [S]. No Irish student deployment confirmed | Not public | Voyager: "nonstandard and custom academic leasing periods including semesters and quarters", "joint and several leases", units, rooms and beds, "mass move-ins and move-outs". Student IQ: leasing "by unit, room or bed for standard or academic terms", "Match roommates and perform bulk move-ins", "prospect and guarantor portals" with "step-by-step lease execution" [S, yardi.com via search snippets; site behind Cloudflare] | Yardi Payment Processing; Yardi Energy Suite [S] | RentCafe Chat IQ: AI chat and text, proactive rent and renewal reminders (Apr 2025) [S]. **No native WhatsApp**; a third-party AI vendor (Frontdesk) claims WhatsApp on top of Yardi [S] |
| **Entrata Student** (US) | US off-campus student housing, "operators managing 500+ beds" [V] | None found | Not public | Nov 2025 update [V]: ELI+ Leasing AI for Student; "true Student Waitlist" by lease term, floor plan and space option; "Renewal Signal" (yes/maybe/no); Bulk Unit Assignment; automatic pricing rebuilds; **Homebody Guaranty** (one-click guarantor substitute). 2026 roadmap [V]: Smart Assign; ELI+ Renewals AI: Student; Student Roommate Matching in the Homebody app (groups, chat, roommate agreements) | ResidentPay, Payments AI; Deposit Alternative [V] | "Message Center"; channels not specified on the student pages [V]. No WhatsApp found |
| **RealPage Student** (OneSite Student, LOFT, formerly ActiveBuilding) (US) | US student housing | None found | Not public | "potential roommate matching" before move-in; per-student deposits and damages with by-the-bed leasing (older brochure) [V] | "credit, debit, checks, ACH, phone payments and money orders", "locally, domestically or internationally, by parent or student"; rent and utilities on one itemised bill [V] | Email and text, mass messaging, drip campaigns; 24/7 contact centre; push only for packages. **No WhatsApp** [V] |
| **Concurrent** (StuRents' PMS, UK; rebranded Oct 2023 for student, BTR and co-living) [S/V] | UK student landlords, agents, PBSA | No (GBP, UK compliance; StuRents lists only 20 UK city hubs) [F] | **Pro GBP 0.18, Business GBP 0.50, Enterprise GBP 1.35 per bed space per month; monthly minimums GBP 180 / 500 / 1,350**; processing 0.40% + 35p (Pro) or 0.20% + 35p (Business and Enterprise); referencing GBP 6.50-16; MyDeposits custodial GBP 0-2.50 [F, pricing page, checked 5 Dec 2026]. The Apr 2024 blog quoted 0.15% + 35p and 0.30% + 15p, so fees have changed [F] | Channel manager to 50+ portals; Book Now; e-sign with "deposits and compliance handled automatically"; automated reconciliation linked to contract instalments; deeds of assignment and cancellations re-flow rent; rent credits and refunds [V] | "Direct debit, SEPA, Open Banking, and most major debit cards"; local-currency payment for international students [V, Apr 2024] | Email, SMS and app; automated rent reminders and renewal notices; custom groups "by building, contract type, or arrears status" [V]. **No WhatsApp** |

### 3.2 What PBSA systems do for the academic-year cycle

| Capability | Who evidences it | Notes |
|---|---|---|
| Term-based leases (semesters, quarters, academic year) | Yardi Voyager [S]; Entrata (waitlist "by lease term") [V]; TenantSync (academic year, semester, summer) [V] | In Ireland, SSA terms are ≤ 41 weeks unless the student requests more [F]. |
| Bed- or room-level inventory | Yardi (unit, room, bed) [S]; RealPage (by-the-bed) [V]; COHO and TenantSync (per room) [V] | The founder needs room-level for both joint and individual leases. |
| Group or roommate matching, room self-selection | StarRez [V]; RealPage questionnaire [V]; Entrata roadmap 2026 [V]; RoomSync (3rd-party add-on) [S] | Matching is less relevant for whole-house friend groups; group booking matters more [I]. |
| Parent and guarantor portals | Yardi Student IQ "guarantor portals" [S]; RealPage (parent pays; guarantor emails and texts) [V]; Entrata Homebody Guaranty [V]; TenantSync (parent as payer) [V]; COHO (guarantor e-sign via email) [V] | |
| Instalment plans | Yugo Ireland 8 monthly [F]; UK university and PBSA three-instalment plans tied to student-loan dates [S]; TenantSync "weekly, per semester, in three instalments, or on custom dates" [V] | Under Irish s.19B, schedules that take more than 1 month in advance are not allowed except SSA with tuition from the same provider [F]. TenantSync's semester option may be non-compliant for private tenancies [I]. |
| Renewals and rebooking for next year | Entrata Renewal Signal, renewals dashboard, Student Waitlist [V]; UL current-resident applications via portal; CAO first-year lottery 1-31 March [S, ul.ie] | Key cycle: renew or relet decisions in Jan-Mar for September [I]. |
| Bulk check-in and check-out | StarRez scheduled move-ins [V]; Yardi mass move-ins and move-outs [S]; Entrata Facilities Pro Turn Dashboard and Make Ready Board [V] | |
| Damage and deposit settlement | RealPage per-student damages [V]; Kx deposit reconciliation [S]; TenantSync bulk deposit returns [V] | Irish deductions are limited to RTB categories [F]. |
| Resident comms | Email, SMS, portal and app everywhere; **WhatsApp nowhere natively** | Gap (see §7). |

---

## 4. Small-landlord, HMO and co-living management tools

| Tool | Segment and geography | Pricing (checked 5 Dec 2026) | Room-level and student features | Payments | Messaging |
|---|---|---|---|---|---|
| **COHO** (coho.life; England and Wales company) | UK HMO, house-share, rent-to-rent, letting agents | **Compact GBP 30/month (≤12 units); Growth GBP 2.50 per unit per month (13-100); Scale custom (>100); ex-VAT; annual billing saves 10%; unlimited users.** A "unit" is a room or single-let property. Add-ons: eSign GBP 1/envelope; referencing from GBP 18.50; migration GBP 7.50/unit (20+); training from GBP 80/hour [F] | "Each room with its own tenancy, rent and deposit"; single lets with joint tenants; "Student groups can sign one contract together"; HMO licence, fire and gas compliance reminders; maintenance; guarantors emailed to e-sign [V] | Rent matching and arrears chasing (methods not named); rent collection "included" [V] | Message Centre plus tenant app; scheduled messages ("rent reminders, bin day notices, house meeting dates") via an Atrium App Store app [V]. **No SMS or WhatsApp mentioned**. No Ireland or EUR |
| **Concurrent** | see §3.1 | from GBP 180/month minimum | | | |
| **TenantSync** (Irish) | see §6.6 | EUR 20-199/month | | | |
| **Lanten** (Lanten Ltd, UK) | UK property managers; its blog positions it for student HMOs and co-living, 50-1,000 beds [V] | **GBP 1 per unit per month, or GBP 0.90 on annual; GBP 50/month minimum; no setup fee** [F] | AI maintenance agent: triage, contractor dispatch and tracking, landlord reports [V] | n/a | **"WhatsApp + email triage"**; contractors "Get jobs by WhatsApp or email, no portal" [V]. Whether it uses the official Business API, and whether broadcasts or rent reminders exist, is not stated |
| **PadSplit** (US) | US room-by-room "co-living" marketplace and operating platform | Booking fee = "100% of the first 10 days of membership dues" per occupancy; service fee = "8% of all member payments that are settled within the month"; fees only on settled payments (article updated 23 Oct 2026) [F]. Move-in fee capped at USD 500 per room [S, help article Aug 2026] | Weekly or biweekly member dues chosen by the member; furnished rooms; flexible stays [F/V] | Platform collects weekly or biweekly; host payouts monthly on settled funds [F] | In-platform (not reviewed). Not in Ireland |
| **Habyt** (Berlin co-living operator) / **Common** (US) | Operator, not software for third parties | n/a | Habyt and Common merger announced Jan 2023 [S, The Real Deal 11 Jan 2023]; Propmodo later reported Habyt "had to shut down Common" [S] | n/a | No Irish presence found |
| **Spaceflow** (Prague tenant-experience app) | Resident app: newsfeed, community, perks, building integrations [S] | Not public | Acquired by Hydda (Sweden) in 2026 per CB Insights [S, single source] | n/a | App newsfeed. No WhatsApp found |
| **Chainels** (NL) | Tenant and resident app ("TenantOS") | Not public | StarRez integration "coming soon" [V] | n/a | App notifications; WhatsApp not mentioned |

Notes:
- Generic UK landlord apps such as ZenRent (UK, GBP 19.99/month, "WhatsApp integration" per a directory [S]) and Arthur Online were not profiled here. They belong to the generic-tools dimension.
- Bill-management services (UK only) [S]:
  - Fused: one monthly payment, split and charged to each housemate.
  - Glide: utilities combined "into an equal bill that is split monthly"; a Manchester student-newspaper investigation reported tenants receiving bailiff letters when Glide had not paid a water company.
  - acasa (Oh Goodlord Ltd): app for setting up and splitting bills.
  - UniHomes: bundles utilities into one monthly payment; agents earn "uncapped" referral commission [V]. In 2022, openDemocracy reported that UniHomes told student tenants their bills would "likely be going up" or no longer be included [S].
- **No Irish bills-included or bill-splitting operator was found** [I, search-limited].

---

## 5. Marketplaces and demand channels

| Platform | Model | Ireland? | Landlord pricing | Tenant fees | Payments handled | Messaging |
|---|---|---|---|---|---|---|
| **StuRents** | UK student listings, enquiry-based ("Request more details", "Arrange viewing", "Book now") | **No**: 20 UK city hubs [F] | Listings plans per location per month plus VAT, 12-month commitment: Pro GBP 100, Business GBP 200, Enterprise GBP 500 [F, app.concurrent.co.uk] | Free | Via Concurrent PMS | Enquiries by message or email; masked phone |
| **UniHomes** | UK bills-included student lets portal and bills packages | No (UK only) [F] | Not published; demo only [F] | Bills package fee (students) | Utilities, not rent | n/a |
| **Accommodation for Students (AFS)** | UK listings; has an Irish section `/ie` ("Student Accommodation Ireland": Dublin, Cork, Galway, Limerick) [F] | **Yes (listings)** | UK landlords (ex-VAT): GBP 29 (1 month), GBP 69 (3), GBP 99 (6), GBP 149 (12) per property; agents GBP 195 per city per month (feed) or GBP 29 per property per month; PBSA on request [F]. No Irish price shown | Free | No | Enquiries by email and SMS |
| **Amber (amberstudent.com)** | Global booking platform | **Yes**: many Dublin listings | Free listing; commission on confirmed bookings, "varies by property, market, inventory type and partnership structure"; "individual landlords with a single room" and HMOs may list [F/V]. A 12% Dublin commission seen in a search snippet could not be verified | Booking deposits (e.g., EUR 340 long stay on one Dublin listing) [F, listing] | Booking deposit; "monthly installments" per listing | Platform |
| **HousingAnywhere** | Mid-term rentals marketplace (EU) | **Yes**: Dublin listings | **8% of total contract value plus VAT** (contract value = monthly rent × period); minimum EUR 60 plus VAT (rooms) or EUR 100 plus VAT (apartments); may be lower by location; deducted from the first-month payout [F, help article 9 Apr 2025] | "Tenant Protection" fee "approximately 25%-40% of the rent (minimum of EUR 175)" on the first month (outside NL); 2.5% service fee on later payment requests (outside UK/US) [F] | First month held, paid out 48 h after move-in; payment requests for rent and deposits; no rent guarantee [F] | Free chat |
| **Spotahome** | Mid-term rentals marketplace | **Yes**: Dublin landlord page | **"8% fee per booking"**, no subscription [V] | Not stated on the landlord page | First month via SEPA 48 h after move-in; monthly rent "paid on the 5th" (also "5th business day"); "Spotahome Plus" rent guarantee up to 12 months; damage cover up to 2 months' rent; deposit paid directly to landlord [V] | Chat. "57.9% of booking requests [in Dublin] come from students" [V] |
| **Uniplaces** | Student rentals marketplace (EU) | **Yes**: Dublin listings exist [S, listing URLs] | Free listing; commission on confirmed bookings (rate not shown) [F] | Service fee (amount not shown); landlord admin fees (e.g., EUR 100 on some Dublin listings) [S] | First month paid to landlord "24 hours after move-in"; "does not collect security deposits" [F] | Platform |
| **Student.com, UniAcco, University Living, Casita** | PBSA booking aggregators | Dublin PBSA listings exist (UniAcco, Casita) [S] | Not verified | Not verified | Booking only | Platform |
| **SpareRoom** | UK and US flatshare | **No Irish site found** (UK default; US for NY, SF, LA; spareroom.ie did not resolve) [F/I] | n/a | n/a | n/a | n/a |
| **Roomster** | Global room and roommate listings | Claims "192 countries"; "English (IE)" language option [V] | Free to list [V] | Paid weekly or monthly subscriptions to read and respond to messages (amounts not shown) [V] | No | In-app |
| **PadSplit** | US only | No | see §4 | | | |
| **Daft.ie** (Distilled) | Irish property portal; Student Accommodation section with "For Rent" and "To Share" tabs; about 70 institutions incl. NI [F] | **Yes (dominant)** | Not verified (search budget) | Free | **No booking or payments** [F] | Email enquiries |
| **Rent.ie** | Irish portal; described as most useful for "house shares, student rooms and short lets" [S] | Yes | Not verified | | No | |
| **StudentPad / Accommodation Pad** (university registers) | University-run off-campus portals on Pad Group software | **Yes**: UL (accommodation.ul.ie, Studentpad Ltd), UCC (studentpad.ucc.ie), Maynooth, TU Dublin [F/S]; UCD "Accommodation Pad" [S] | Set by each university (UK examples: Warwick GBP 200 plus VAT per property; Unipol Nottingham about GBP 143 per advert incl. VAT) [S]. TU Dublin page mentions no fee [F] | Free | No [F] | "Message Board", enquiry list, email alerts [F, UL] |

---

## 6. Ireland specifically

### 6.1 PBSA operators

| Operator | Irish footprint (latest seen) | Contract and payment model | Resident tech and comms | Source and date |
|---|---|---|---|---|
| **Yugo** | Dublin and Cork listed [F] | "licence to reside"; fees paid "monthly in advance"; total "in 8 equal payments"; "credit/debit payments or by direct bank transfer"; guarantor contacted "as a last resort"; tenant must arrange contents insurance; Wi-Fi included [F] | YugoStudent app (UK/EU: parcels, events, maintenance reporting, announcements) [S, App Store]. The US YugoStudent app's package ID "com.homebody.yugo" suggests it is built on Entrata's Homebody [I/S]. Parcel reminders by email [F] | Yugo Ireland FAQ (checked 5 Dec 2026) |
| **aparto** ("Student housing operations ltd t/a aparto"; PSRA licence 004325) | Ireland: **Dublin only**, "Prices from EUR 300 per week"; plus UK, IT, ES, FR; Valencia "Coming 2027" [F] | The Loom (Dublin 8) via UniAcco: 41-week stays (26 Aug 2026 to 9 Jun 2027) at EUR 300-304/week; "Full payment or 4 instalments" but a 5-row table with 15- and 16-week instalments; one week's rent deposit; inconsistent guarantor location (Irish, UK or "local"); EUR 200 takeover fee (policy updated 14 Oct 2025) [S]. **Multi-month instalments appear inconsistent with s.19B** [I] | Not described | apartostudent.com; uniacco.com/ireland/dublin/loom |
| **Greystar (brand: Canvas Student)** | **2,171 student beds across 5 Irish properties (Dublin, Galway, Cork)** after buying Copley Court, Cork (265 beds), per the release datelined 25 Aug 2026 [F]. The earlier 25 Jun 2026 release gave 1,906 beds across 4 properties, and Church Street was to run under "Canvas, Greystar's pan-European student accommodation brand" [F] | Not reviewed | Not stated | Greystar press releases (25 Jun 2026; 25/26 Aug 2026) |
| **GSA / Uninest** | GSA traded in Dublin and Cork as Uninest (Broadstone Hall, Kavanagh Court, New Mill, Ardcairn House, The Tannery, Dominick Place) [S, 2017-2019 sources] | Not verified | Not verified. **unineststudents.ie returned HTTP 522 on 5 Dec 2026** | Older press; site down |
| **Host** | Previously Point Campus, Dublin 1 (966 beds per Host news) [S]. **Host's site now lists 21 UK cities and no Dublin; the Point Campus page returns 404** [F, 5 Dec 2026] | n/a | n/a | host-students.com |
| **Campus Living (Atalia Student Residences DAC)** | University of Galway's on-campus villages (Corrib, Goldcrest, Dunlin), 1,800+ capacity; wholly owned subsidiary of the university [S]. Not the Australian "Campus Living Villages" | Not reviewed | Not reviewed | campusaccommodation.ie (snippet) |
| **Others mentioned** | Nido Living (Cork, 3 locations) [S]; Liv Student (Valeo) previously ran Church Street, Dublin [S]; Elkstone completed a 345-bed Galway scheme (Jun 2026) [S]; Fresh (UK and Ireland) on Yardi [S] | Not verified | Not verified | Search snippets |

### 6.2 University residences and their systems
- **UCD**:
  - Residences bookings and property management run on Kinetic Solutions [S, privacy notice Dec 2024].
  - Residents use the "Living at UCD" app for events and maintenance, and the Residences Portal at residences.ucd.ie for maintenance requests [S].
  - Off-campus listings run through "UCD Accommodation Pad" [S].
- **TCD**: contract notice to renew Kinetic Kx support and maintenance [S].
- **UL**:
  - On-campus applications go through an "Accommodation Portal".
  - CAO first-years are allocated by lottery, with the portal open 1 March to 31 March.
  - The earliest 2026/27 check-in is Sunday 30 August 2026, and the spring semester check-in is 17 January 2027 [S, ul.ie snippets].
  - Off-campus listings use Studentpad [F].
- **University of Galway**: Campus Living / Atalia, as in §6.1 [S].
- **Kinetic** says it "partners with 80% of higher education institutions in the UK and Ireland" [V, Oct 2023].

### 6.3 Off-campus registers
- StudentPad belongs to Pad Group (Brough, UK). Pad Group says its first platform launched in 1999 and claims 80 to 100+ universities [V].
- Universities run their own StudentPad site and may charge landlords [S].
- The UL instance offers [F]:
  - a "Hot List" of saved properties;
  - an "Enquiry List" for viewing requests;
  - email alerts;
  - a public "Message Board";
  - a rent "Fact Finder".
- It offers no booking or payments [F].
- TU Dublin says StudentPad listings are reviewed before publication [S]. Its host-family page states: "TU Dublin acts solely as a facilitator and does not oversee the property or agreements" [F].

### 6.4 Digs and homestay
- Digs are licences outside the RTB [F].
- TU Dublin sets 2026/27 rent caps for owner-occupied digs and supplies a sample licence agreement [F].
- Rent-a-Room relief is up to EUR 14,000 a year [F, via TU Dublin; the revenue.ie page URL returned 404 on 5 Dec 2026].
- A gov.ie service page ("Rent a room to a student") says many institutions use "Student Pad and Accommodation Pad" [S; gov.ie returned 403 to the fetcher].
- A HEA survey cited by gov.ie said digs housed 19% of respondents [S, survey date unknown].

### 6.5 Guarantors
- **Housing Hand** (UK and Ireland):
  - Its Irish page says that if you lack an Irish guarantor and cannot "pay 6-12 months of rent upfront", Housing Hand "can stand as your guarantor". It does no credit check, and the co-signer does not need to be a homeowner or Irish resident. The page was last updated 18 March 2025 [F].
  - Irish fees are not published.
  - UK fees are inconsistent: "from GBP 40 a month" on the students page [V] vs. "60-95% of your share of the monthly rent, subject to a minimum of GBP 295" on the guarantor-service page [S].
  - [I] Irish law caps advance rent at 1 month (s.19B), so "6-12 months upfront" cannot lawfully be required for Irish private or SSA tenancies, except SSA with tuition paid to the same provider. The page probably reflects UK or international practice.
- No other Irish student guarantor provider was found (search-limited).

### 6.6 Irish software startups targeting student landlords
**TenantSync.ie** (TenantSync LTD, company no. 806853; "Updated 25 October 2026") is the most direct competitor.

Plans (EUR per month; VAT treatment of plan prices not stated) [F]:

| Plan | Price/month | Units | Team members | Open-banking bank accounts |
|---|---|---|---|---|
| Starter | EUR 20 | ≤ 10 | 1 | none |
| Standard | EUR 99 | ≤ 100 | 3 | 1 |
| Growth | EUR 149 | ≤ 200 | 5 | 3 |
| Premium | EUR 199 | ≤ 300 | 10 | 5 |
| Custom / Enterprise | quoted | 300+ / multi-branch | sized / unlimited | not stated |

Commercial terms [F]:
- 14-day trial, no card needed.
- No setup fee and no minimum term.
- Price fixed for 24 months.
- Sales add-on free until 31 May 2027, then EUR 79/month including VAT from 1 June 2027.

Open banking [V]:
- "AIB, Bank of Ireland, PTSB, EBS, Revolut, N26 and more".
- "Transactions sync every six hours".
- Payments are "scored against active leases and open invoices", with ambiguous items sent to "a review queue with ranked candidates".
- The open-banking provider (AISP) is not named.
- The student page says each room has its "own payment reference".

Student module [V]:
- Bookings by academic year, semester, summer, any dates, or open-ended.
- Bulk intake of rooms and apartments.
- Form 1 per agreement with the SSA box ticked, plus an SSA register export.
- 41-week terms and 28 days' notice.
- Rent "weekly, per semester, in three instalments, or on custom dates".
- Parent or guarantor as payer.
- Deposit and advance rent "checked against the one-month limits".
- Move-out inventories and bulk deposit refunds.

Messaging [V]:
- Email notifications on all plans; bulk tenant email on Standard and above.
- SMS only for contractor dispatch.
- WhatsApp for tenant repair reports and contractors on Growth (EUR 149) and above.
- No scheduled WhatsApp rent reminders.

Review platforms (Capterra, GetApp) describe "PSD2 Open Banking to AIB, Bank of Ireland, and Revolut" [S].

[I] TenantSync already covers the Bank of Ireland must-have on paper, at EUR 99/month. The founder's differentiation must come from:
- WhatsApp scheduling to tenants and houses;
- joint-lease per-tenant tracking;
- utilities splitting;
- a student and parent UX;
- proven reliability of the BOI feed.

Its "per semester / three instalments" option should be checked against s.19B.

**TCAS Online**: see §3.1. It is enterprise-oriented and has not raised money since its 2013 round of EUR 650k [S].

**Letman**: Irish, "on the market since 2003", "From EUR 195/mo (up to 100 units), plus EUR 0.60/unit/mo for the landlord portal" [S]. This comes only from TenantSync's competitor comparison (Oct 2026); it is generic, not student-specific.

**Others**:
- No other Irish startup focused on student landlords or student renters was found.
- Houseshare AI (houseshare.ai) offers rent records, shared expenses and listings for "rooms or shared homes". Its country is not stated and Ireland is not mentioned [F].

---

## 7. Capability matrix: the founder's two must-haves

### 7.1 Rent confirmation in a Bank of Ireland (Republic of Ireland) account

| Product | How rent is confirmed | Irish bank support | Evidence |
|---|---|---|---|
| TenantSync | PSD2 open-banking feed from the landlord's Irish account, every 6 h, matched to lease and invoice, with a review queue | **Names Bank of Ireland (RoI)**, AIB, PTSB, EBS, Revolut, N26 | [V] tenantsync.ie (Oct 2026); [S] Capterra/GetApp |
| Concurrent (StuRents) | Platform collects (DD, open-banking payment, card, SEPA) and reconciles automatically | No Irish bank named; UK focus | [V] |
| COHO | "Rent matching" (method not named) | Not stated; UK | [V] |
| Spotahome / HousingAnywhere / Uniplaces | Platform takes the first month (and for Spotahome, monthly rent) and pays out by SEPA | Payout to any SEPA account; not a bank-feed check | [V/F] |
| StarRez / Yardi / Entrata / RealPage / Kx | Card or ACH payments via PSPs; AR ledgers | No Irish bank-feed integration advertised | [V/S] |
| PadSplit | Platform-collected weekly payments | US | [F] |

[I] Only TenantSync advertises Bank of Ireland (RoI) bank-feed rent matching in this segment. Enterprise PBSA products avoid the problem by collecting payments themselves through card or direct-debit PSPs.

### 7.2 Messaging (individual and house, scheduled, WhatsApp)

| Product | Channels | Scheduled or automated | Group or house targeting | WhatsApp |
|---|---|---|---|---|
| StarRez | Email, SMS, portal, two-way | Triggers for email and SMS | "Broadcast SMS messages to all your residents" | No [F, absence] |
| Concurrent | Email, SMS, app | Rent reminders, renewals, maintenance updates | Groups by building, contract type, arrears | No |
| COHO | Message Centre, tenant app, email (guarantors) | Scheduled messages (rent reminders, bin day, house meetings) via Atrium app | Per house (implied) [I] | No |
| Yardi RentCafe Chat IQ | AI chat and text | Proactive rent and renewal reminders | n/a | Only via third parties [S] |
| RealPage LOFT | Email, text, push (packages) | Drip campaigns | Mass messaging | No |
| Entrata | Message Center, Homebody app; AI agents | Renewal AI (2026) | Not stated | Not found |
| Kx (KxEngage) | App announcements | Reminders | Not stated | Not found |
| TenantSync | Email (tenants), SMS (contractors) | Renewal reminders, compliance digests | Bulk tenant email | **Repairs and contractors only** (Growth+) |
| Lanten | WhatsApp and email | Contractor "nudges" | n/a | **Yes, maintenance triage** |
| Marketplaces (HousingAnywhere, Spotahome, Uniplaces, Amber, Roomster) | In-platform chat | n/a | n/a | No |

[I] **Gap:** no student, HMO or PBSA product found offers scheduled WhatsApp broadcasts to tenants (house-level or individual) for rent-due nudges, arrears, bins, inspections or end-of-year logistics. The norm is email, SMS and app. WhatsApp appears only for maintenance (Lanten; TenantSync Growth plan). WhatsApp Business Platform rules are left to the messaging dimension and were not verified here. These include business-initiated template messages, opt-in, pricing, group messaging, and whether one number can serve both the API and the Business app.

---

## 8. Student-specific (academic-year cycle) features that generic landlord tools lack: a checklist for the founder

| # | Feature | Seen in | Irish adaptation and constraint |
|---|---|---|---|
| 1 | **Academic-year lease templates** (Sept-May, semester, summer short-let), dated by college calendar | Yardi; TenantSync; UL dates | SSA ≤ 41 weeks [F]. For private tenancies, track the 6-month security-of-tenure date (new tenancies from 1 Mar 2026) [F]. Semester-only (<6 months) lets behave differently [I, verify]. |
| 2 | **Room- or bed-level inventory and pricing** with a per-room payment reference | COHO; TenantSync; Yardi; RealPage | Supports both one joint lease per house and per-room leases. |
| 3 | **Joint vs. individual liability modes**, with per-tenant shares inside a joint lease (who has and hasn't paid their share) | COHO ("Student groups can sign one contract together"; per-room tenancies); Yardi "joint and several leases" | [I] Gap: a house ledger showing per-student shares plus joint liability. Tenancy count affects "large landlord" status [F/I]. |
| 4 | **Group booking and house application** (friends book a whole house; lead tenant; replacements via assignment) | Entrata roadmap (groups and roommate agreements); StarRez roommate agreements; Concurrent deeds of assignment | Subletting and assignment are not allowed in SSA [F]. |
| 5 | **Parent / guarantor portal** (guarantor e-sign, payer role, copies of invoices and reminders) | Yardi; RealPage; TenantSync; COHO | Housing Hand is the only Irish guarantor service found. |
| 6 | **Monthly instalment schedules aligned to grant dates** | Yugo Ireland (8 monthly); SUSI (9 monthly, Sept-May) | **No termly or semester advance plans** for private houses (s.19B) [F]. Validate deposit ≤ 1 month and total ≤ 2 months upfront incl. utilities [F]. |
| 7 | **Renewal intent and next-year rebooking** (renew/maybe/no; waitlist; relet calendar Jan-Mar) | Entrata Renewal Signal and Student Waitlist | Record tenant-initiated departures (needed for a lawful market reset) [F/I]. |
| 8 | **Bulk move-in / move-out** with time slots, digital check-in, key handover | StarRez; Yardi; Entrata | RTB: inventory "with dated photos" [F]. |
| 9 | **Deposit settlement and damage allocation** (per student vs. communal) | RealPage; Kx; TenantSync | Deductions limited to RTB categories; return "as soon as possible" [F]. No deposit-protection scheme is referenced in the RTB student guides; the landlord holds the deposit [F/I]. |
| 10 | **Utilities: bills-included or split** (meter readings in and out, per-tenant split, top-ups) | UK only: UniHomes, Fused, Glide, acasa | Service charges must be explained upfront and must not circumvent rent caps [F]. No Irish provider found, so this is an opportunity [I]. |
| 11 | **Compliance automation**: RTB registration per tenancy, composite fee, annual renewal, rent-setting notice with 3 comparables, sample-agreement-based lease | TenantSync (Form 1 / RTB1 prefill, SSA register) | Fees EUR 40 / EUR 170 composite; late EUR 10/month [F]. |
| 12 | **House-level and segment messaging, scheduled**, multilingual for international students | StarRez, Concurrent (email/SMS); COHO (scheduled app messages) | **WhatsApp scheduling is the gap** [I]. |
| 13 | **Maintenance triage in chat** (photo intake, contractor dispatch) | Lanten; TenantSync (WhatsApp, Growth plan) | Same WhatsApp channel as rent nudges [I]. |
| 14 | **International-student flows** (guarantor substitutes, "No Visa No Pay", local-currency payments) | Yugo ("No Visa No Pay" page) [F, link only]; Concurrent local-currency payments [V] | Lower priority for small Irish house-shares [I]. |
| 15 | **Summer lets / short-stay** inventory between academic years | Kx (summer and short-stay booking) [S]; TenantSync (summer bookings) | Short-term lets are outside the RTB remit [F]. Short-term-letting regulation needs checking (not covered here). |

---

## 9. Implications for the founder's app

### Copy
- COHO's model of per-room rent, tenancy and deposit plus "student groups sign one contract together", priced per unit (GBP 2.50/room). This is the best-matched small-landlord HMO design [F/V].
- TenantSync's Irish compliance surface:
  - Form 1 pre-fill;
  - SSA flag and register;
  - one-month deposit and advance-rent guard;
  - parent-as-payer;
  - review queue for unclear bank matches.
- Concurrent's targeted group messaging "by building, contract type, or arrears status", and its automatic re-flow of rent schedules after an assignment or cancellation [V].
- Entrata's "Renewal Signal" and student waitlist for next year's relet cycle [V].
- StarRez's scheduled move-in slots and roommate-agreement tracking (adapted as a "house agreement": cleaning rota, bills split, quiet hours) [V/I].
- The RTB checklist as product scaffolding: written agreement, deposit receipt, dated-photo inventory, a log of payments and communications, notice of inspections [F].

### Avoid
- UK-style termly or semester advance-rent plans and "6-12 months upfront" alternatives for international students. Under s.19B these are not lawful for Irish private or SSA tenancies, except SSA with tuition paid to the same provider [F/I].
- Marketplace economics (8-12%+ of contract value) as the business model. Irish student demand far exceeds supply (deficit of 38,900+ beds), so landlords will pay for operations, not leads [F/I].
- Enterprise-style monthly minimums (Concurrent's GBP 180/month minimum) or demo-only pricing. Small landlords respond to transparent per-room or flat tiers (COHO; TenantSync EUR 20-199) [F/I].
- Assuming SSA rules apply to ordinary house-shares. The RTB says they do not by default [F].
- Relying on informal WhatsApp groups. Competitors argue WhatsApp is "a personal messaging app, not a property management tool" [S, Landlord Studio]. The answer is an official API channel with an audit log [I].

### Gaps to exploit
1. **Scheduled WhatsApp messaging** to individual tenants and whole houses (rent due, arrears, bins, inspections, move-out logistics), with delivery and read logs kept as RTB-grade records. None found in the segment [I].
2. **Per-tenant visibility inside a joint lease**: which housemate has paid their share, with automatic nudges to that person only, plus a landlord "house paid / part-paid" view. Not seen in small-landlord tools [I].
3. **BOI-verified rent confirmation that is demonstrably reliable.** TenantSync claims it, so being first is not available. Quality is the lever: real-time vs. 6-hourly sync, match accuracy, and BOI business-account coverage [I].
4. **Electricity and utilities splitting for Irish house-shares** (meter photos in and out, per-tenant allocation, top-ups), with no Irish equivalent to UniHomes, Fused or Glide [I].
5. **Irish academic-cycle compliance assistant**: 6-month tenure date, landlord tenancy count (small vs. large), tenant-initiated termination evidence, rent-setting notice, RTB registration and composite fee [I].
6. **Parent portal** for parents who pay Irish students' rent, which generic Irish landlord tools lack [I].

---

## 10. Open questions
1. Can a privately owned house let only to students during academic term qualify as SSA under s.3(1A)? The RTB says an ordinary letting to a student is not SSA, but the statute has no planning or HEI condition. The answer decides whether the 41-week, 1 May-1 Oct exit-window and SSA rent-reset rules apply, or the 6-year private-tenancy cycle (legal dimension).
2. For tenancies created from 1 March 2026, how should academic-year fixed-term lets of private houses be run when landlords hold 4 or more tenancies? A related question: does a joint lease count as one tenancy for the "large landlord" test and for RTB registration, compared with per-room tenancies?
3. Is TenantSync's "per semester / three instalments" billing compliant with s.19B for private tenancies (e.g., if charged in arrears)? Does any Irish PBSA still sell multi-month instalments, as the aparto/UniAcco listing suggests?
4. TenantSync's BOI integration:
   - Which AISP does it use?
   - Does it support BOI business current accounts?
   - What are the consent-renewal cadence and the real-world match rate?
   - Is there a public customer count?
5. Do Irish PBSA operators (Yugo, aparto, Greystar/Canvas, GSA/Uninest) use WhatsApp for resident communications? Nothing public was found. Which PMS does each run (Yardi, Entrata, StarRez, TCAS)?
6. Who operates Point Campus (Dublin) now that Host no longer lists Dublin? Is GSA/Uninest still operating in Ireland (its site was down on 5 Dec 2026)?
7. What are Daft.ie and Rent.ie ad prices for "To Share" and student listings in 2026? Not verified (search budget exhausted).
8. Which of StarRez, Kx and TCAS run the on-campus residences at UL, DCU, Maynooth, UCC and University of Galway?
9. Is there any Irish bills-included or utility-splitting service for student houses? None was found, but the search was limited.
10. Does an Irish state deposit-protection scheme exist in 2026? The RTB student guides do not mention one; confirm in the legal dimension.
11. Housing Hand Ireland: what are the euro fees, and which Irish PBSA or private landlords accept it?

---

## 11. Sources (all accessed 5 December 2026 unless noted)

**Official / legal (Ireland)**
- RTB, Student specific accommodation: https://rtb.ie/renting/types-of-tenancies/student-specific-accommodation/
- RTB, How to register an SSA tenancy: https://rtb.ie/register-tenancies/register-a-tenancy/how-to-register-a-student-specific-accommodation-ssa-tenancy/
- RTB, Registration fees: https://rtb.ie/register-tenancies/register-a-tenancy/registration-fees/
- RTB, Rental law changes from 1 March 2026: https://rtb.ie/?p=55283
- RTB, Student renting hub: https://rtb.ie/students/
- RTB, Student Renting Handbook (Aug 2026, PDF): https://rtb.ie/wp-content/uploads/2026/08/Student-Renting-Handbook-WEB-English.pdf
- RTB, Student Renting 101: The Landlord Guide (Aug 2026, PDF): https://rtb.ie/wp-content/uploads/2026/08/Guide-for-landlords.pdf
- RTA 2004 s.19B (revised): https://revisedacts.lawreform.ie/eli/2004/act/27/section/19B/revised/en/html
- RTA 2004 s.3 (revised; s.3(1A) SSA test): https://revisedacts.lawreform.ie/eli/2004/act/27/section/3/revised/en/html
- SUSI payments: https://www.susi.ie/payments/
- TU Dublin, info for host families/landlords (digs caps, Rent-a-Room relief): https://www.tudublin.ie/for-students/student-services-and-support/accommodation--living-in-dublin/campus-commute/information-for-host-families-landlords/
- gov.ie, Rent a room to a student (403 to fetcher; snippet only) [S]: https://www.gov.ie/en/service/b1d3f-find-and-advertise-student-accommodation-and-digs

**Enterprise PBSA / university systems**
- StarRez PBSA: https://www.starrez.com/solutions/student-property-management-pbsa
- StarRez communications: https://starrez.com/features/communications
- StarRez Room & Roommate: https://www.starrez.com/features/roommate-matching
- Chainels x StarRez: https://getchainels.com/marketplace/integrations/starrez
- Kinetic press release (Oct 2023): https://www.highereddive.com/press-release/20231020-kinetics-market-leading-solution-comes-to-north-america/
- UCD privacy notice, Kinetic (snippet; 403) [S]: https://www.ucd.ie/estates/t4media/Booking%20and%20Property%20Management%20System%20Privacy%20Notice%20Dec24.pdf
- TCD Kx contract notice (snippet; 403) [S]: https://irl.eu-supply.com/ctm/Supplier/PublicTenders/ViewNotice/277602
- KxStudent on G2 (snippet) [S]: https://www.g2.com/products/kxstudent/discuss
- KxEngage-powered app example (snippet) [S]: https://apps.apple.com/us/app/-/id6751619244
- TCAS Online: https://tcasonline.com/
- TCAS funding 2013 (snippet) [S]: https://www.siliconrepublic.com/start-ups/student-accommodation-site-tcas-raises-650000-investment
- TCAS Crunchbase (snippet) [S]: https://www.crunchbase.com/organization/tcas-online
- Yardi student housing (snippet; Cloudflare) [S]: https://www.yardi.com/market/student-housing/
- Yardi RentCafe Student IQ (snippet; Cloudflare) [S]: https://www.yardi.com/product/rentcafe-student-iq/
- Yardi Chat IQ reminders, Apr 2025 (snippet) [S]: https://www.yardi.com/?p=362756
- Third-party WhatsApp-on-Yardi claim (snippet) [S]: https://www.myaifrontdesk.com/es/multifamily/yardi-ai-integration
- Entrata Student update (14 Nov 2025): https://www.entrata.com/blog/entrata-student-whats-new-whats-next
- Entrata student housing: https://www.entrata.com/industries/student-housing
- Entrata large-portfolio article (Apr 2026): https://www.entrata.com/industries-student-housing/what-is-student-housing-property-management-software-for-large-portfolios
- RealPage student renter engagement: https://www.realpage.com/student/renter-engagement/

**Small-landlord / HMO / co-living**
- COHO HMO page: https://coho.life/management/hmo-management-software
- COHO pricing: https://coho.life/management/pricing
- Concurrent: https://concurrent.co.uk
- Concurrent pricing: https://concurrent.co.uk/pricing
- Concurrent tenant communications: https://concurrent.co.uk/products/tenant-communications
- StuRents rent-collection article (11 Apr 2024): https://sturents.com/student-accommodation-news/en/2024/04/11/how-to-simplify-rent-collection-and-reconciliation-/3294
- StuRents listings pricing: https://app.concurrent.co.uk/listings/pricing/
- StuRents home: https://sturents.com/
- Concurrent launch (snippet) [S]: https://propertyreporter.co.uk/sturents-launches-new-cross-sector-property-management-platform.html
- Lanten: https://lanten-site.pages.dev/
- Lanten buyer's guide (2 Mar 2025): https://lanten-site.pages.dev/blog/property-management-maintenance-software-buyers-guide.html
- PadSplit earnings payout FAQ (updated 23 Oct 2026): https://www.padsplit.com/help/article/earnings-payout-faqs-41256504946836
- PadSplit move-in fees (snippet) [S]: https://www.padsplit.com/help/article/move-in-fees-what-hosts-need-to-know-52375279974036
- Habyt and Common merger (snippet) [S]: https://therealdeal.com/2023/01/11/co-living-firm-common-merges-with-german-counterpart
- Common shutdown (snippet) [S]: https://propmodo.com/?p=9316
- Spaceflow acquisition (snippet) [S]: https://www.cbinsights.com/company/spaceflow
- Landlord Studio on WhatsApp (snippet) [S]: https://www.landlordstudio.com/uk/features/tenant-communication

**Marketplaces**
- UniHomes partners: https://www.unihomes.co.uk/partner-with-us
- openDemocracy on UniHomes (2022, snippet) [S]: https://www.opendemocracy.net/en/unihomes-students-rent-increase-energy-bills-cost-of-living/
- Fused packages (snippet) [S]: https://fusedbills.co.uk/packages
- Glide bill sharing (snippet) [S]: https://glide.co.uk/blog/2018/07/bill-sharing-for-students/
- Mancunion investigation of bill-splitting firms (snippet) [S]: https://mancunion.com/?p=34605
- AFS advertise: https://accommodationforstudents.com/advertise
- AFS Ireland: https://www.accommodationforstudents.com/ie
- Amber list your property: https://amberstudent.com/list
- Amber Dublin listing example: https://amberstudent.com/places/kimmage-road-lower-dublin-1905112542596
- HousingAnywhere landlord commission: https://answers.housinganywhere.com/en/articles/2267534-commission-fee-for-landlords
- HousingAnywhere pricing: https://housinganywhere.com/pricing
- Spotahome Dublin landlord page: https://landlord.spotahome.com/ll/rent-dublin
- Uniplaces help: https://www.uniplaces.com/help/
- Uniplaces Dublin listing example (snippet) [S]: https://uniplaces.com/accommodation/dublin/710478
- SpareRoom FAQ: https://www.spareroom.co.uk/content/info-faq/
- Roomster: https://www.roomster.com/
- Daft.ie student accommodation: https://www.daft.ie/student-accommodation
- TheJournal, bed spaces and Daft Q4 2025 room report (snippet) [S]: https://www.thejournal.ie/clare-street-dublin-bed-spaces-7007748-Apr2026/
- UK university landlord ad fees (snippets) [S]: https://warwick.ac.uk/services/accommodation/professional-property-services/studentpad/landlord/landlord-charges ; https://www.unipol.org.uk/landlords/advertising/nottingham-advertising-fees

**Ireland: operators, universities, guarantors, startups**
- Yugo Ireland FAQ: https://yugo.com/en-gb/frequently-asked-questions-in-ireland-601962
- YugoStudent app (snippet) [S]: https://apps.apple.com/gb/app/yugostudent/id6458742977
- aparto: https://apartostudent.com/
- The Loom on UniAcco [S]: https://uniacco.com/ireland/dublin/loom
- Greystar Ireland (25 Jun 2026): https://www.greystar.com/business/about-greystar/newsroom/greystar-expands-irish-student-accommodation-portfolio-with-acquisition-of-property-in-dublin
- Greystar Cork, Copley Court (dateline 25 Aug 2026): https://www.greystar.com/business/about-greystar/newsroom/greystar-expands-irish-student-accommodation-portfolio-with-acquisition-of-265-bed-property-in-cork
- Host: https://host-students.com/
- GSA/Uninest (older, snippet) [S]: https://www.businesspost.ie/news/british-firm-gsa-create-5000-student-beds-ireland-441065
- Campus Living / Atalia (snippet) [S]: https://www.campusaccommodation.ie/students/
- Sherry FitzGerald (17 Feb 2026): https://sherryfitz.ie/news/shortage-of-at-least-38900-student-bedspaces-across-dublin-and-the-three-regional-centres-of-cork-galway-and-limerick-at-the-end-of-2025
- UL Studentpad: https://www.accommodation.ul.ie/About
- UL CAO applicants (snippet) [S]: https://www.ul.ie/accommodation/applying/cao-applicants
- Pad Group blog (11 Mar 2026): https://www.pad-group.com/blog/early-spring-planning-supporting-students-strengthening-supply-and-preparing-for-market-change
- UCC StudentPad (snippet) [S]: https://studentpad.ucc.ie
- Maynooth Studentpad (snippet) [S]: https://maynoothuniversity.ie/node/328929
- UCD off-campus / Accommodation Pad (snippet; 403) [S]: https://www.ucd.ie/residences/bookinginfo/offcampus
- UCD Living at UCD app (snippet) [S]: https://www.ucd.ie/residences/currentresidents/livingatucd
- Housing Hand Ireland: https://housinghand.com/help-and-advice/how-do-i-get-an-irish-guarantor
- Housing Hand students: https://housinghand.com/who-we-support/students
- Housing Hand guarantor service, UK fee formula (snippet) [S]: https://www.housinghand.co.uk/guarantor-service
- TenantSync student accommodation: https://tenantsync.ie/for-student-accommodation
- TenantSync pricing: https://tenantsync.ie/pricing
- TenantSync PMS page (open-banking bank list): https://tenantsync.ie/property-management-software-ireland
- TenantSync comparison blog (4 Oct 2026; vendor content): https://blog.tenantsync.ie/articles/best-property-management-software-letting-agents-ireland.html
- Houseshare AI: https://houseshare.ai/solutions/student-rentals

**UK instalment norms (contrast)**
- St Andrews payment deadlines (snippet) [S]: https://www.st-andrews.ac.uk/guides/payment-deadlines/
- Cardiff accommodation payments (snippet) [S]: https://www.cardiff.ac.uk/new-students/before-you-arrive/accommodation-and-moving-here/university-accommodation/paying-for-your-accommodation
