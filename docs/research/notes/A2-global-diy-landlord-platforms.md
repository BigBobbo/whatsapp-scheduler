# A2 — Global DIY landlord platforms: feature benchmark and pricing models

Research dimension: what leading DIY landlord/tenant platforms (US/Canada/AU/NZ, plus UK reference points) actually do, how they charge, what users praise or hate, and how they handle roommates, joint leases and room-by-room lets. The context is an Irish student-let SaaS: joint or per-room leases, academic-year terms, rent landing in Bank of Ireland (BOI), and scheduled messaging (ideally WhatsApp).

- **Date of research:** 5 December 2026. Every page cited below was fetched on that date unless another date is given.
- **Method:** I fetched vendor pricing pages, feature pages, help-centre articles, sitemaps, Trustpilot pages, Meta's WhatsApp developer docs and Plaid API docs directly.
- **Limitations (read first):**
  1. The shared WebSearch budget for this workflow run was already used up when this agent started (first query refused). No web searches were run. Everything below comes from directly fetched URLs, so coverage depends on which URLs I could reach.
  2. Some domains refused or blocked fetching: `avail.co` and `support.avail.co` (tool-level block), `zillow.com` and `zillow.zendesk.com` (403), `apartments.com` and `cozy.co` (403), `citizensinformation.ie` (403), `support.propertyme.com` (403), `singlekey.com` (403), and `help.buildium.com` (JS-only shell). So **Avail, Zillow Rental Manager and Apartments.com Rental Manager are NOT verified in this pass**. They are listed only as "not verified" with no prices.
  3. Several vendor pricing tables lost their checkmarks when converted to text. Where per-plan inclusion could not be read, I say so.
- **Evidence labels used throughout:**
  - **[C]** confirmed on the vendor's or authority's own page (a vendor statement of a feature or price).
  - **[M]** vendor marketing or performance claim, not independently verified.
  - **[R]** user-review evidence (Trustpilot; secondary and unrepresentative).
  - **[I]** my inference or judgement.
  - **[NV]** not verified in this pass.
- Source IDs such as [S12] map to the list in section 11.

---

## 1. Summary

1. **Nothing in this benchmark works in Ireland out of the box. [C/I]**
   - US DIY tools are built on US rails: ACH/EFT, US cards, PayNearMe/Western Union cash, TransUnion screening, Schedule E and 1099s, and state leases.
   - Innago explicitly says it "currently serves the U.S. market only" [S41].
   - UK tools (Landlord Studio UK, Arthur, Hammock) and AU/NZ agency tools (PropertyMe, Reapit PM/Console, MRI Property Tree, Kolmeo) do not mention the Republic of Ireland on the pages reviewed.
   - Only Re-Leased (commercial-focused) says its team is active in "United Kingdom & Ireland" and bills in EUR [S74]. Reapit labels its UK site "UK & Ireland" [S81]. Console Cloud is now branded "Reapit PM (formerly Console Cloud)" [S69].
2. **Confirming that rent has landed is solved two ways globally. [C/I]**
   - **(a) The platform processes the payment.** In the US the platform pulls ACH or card, so it knows the payment status itself. Typical tenant fees: $1–$2.50 per ACH payment, about 2.95–3.5% on cards.
   - **(b) The platform reads the landlord's bank and matches deposits.**
     - Plaid bank sync: DoorLoop [S50], Landlord Studio [S62][S63], Hemlane [S45].
     - Open-banking feeds: Hammock UK [S79], Landlord Studio UK via Plaid Financial Ltd [S61].
     - AU agency bank feeds: PropertyMe [S66].
   - The closest analogue to Irish bank-transfer rent is PropertyMe. Each tenant pays to "their own unique MePay Payments details" so "each payment matches itself to the right property" [S66].
   - Plaid's Link API accepts `IE` as a country code [S84]. Coverage of BOI (Republic of Ireland) specifically was not verified.
3. **Roommate splitting with per-person liability tracking is a differentiator, not table stakes, and it is recent. [C/I]**
   - TurboTenant's "Split a Charge Between Tenants" help article is dated 26 Oct 2026 [S19]. Each tenant gets their own payment request, sees only their own share, and is charged late fees and sent reminders only on their own unpaid portion. It is web-only (not in the mobile app).
   - RentRedi offers "joint" charges (any listed tenant can pay) or "separate" charges per roommate [S29].
   - Hemlane's rent-by-room offer uses separate leases per room and a landlord-controlled split [S46].
   - Rent Manager lets roommates pay separately, as a lump sum, or one covering another, and gives parents portal access [S58].
   - AppFolio Plus can switch between "by-the-bed" and "joint-and-several" leasing [S7].
   - Baselane's "split rent" means rent paid in instalments (tenant fee "$30+/mo"). It is NOT splitting between roommates [S36][S37].
4. **WhatsApp: none of the 25+ products reviewed advertises native WhatsApp messaging. [C for pages reviewed; I for the general claim]**
   - Channels are email, SMS, voice, in-app chat or portal, and push.
   - DoorLoop's AI Receptionist covers "calls, texts, portal messages, and email", with no WhatsApp [S51].
   - TurboTenant's automatic rent reminders are "sent by email, not SMS" and "cannot be turned off or customized" [S20].
   - This is the clearest open gap for an Irish/EU product.
   - Meta's pricing rules matter for scheduled reminders:
     - Per-message billing since 1 Jul 2025.
     - Any message sent outside the 24-hour customer-service window must be a pre-approved template.
     - From 1 Oct 2026, service messages above 1,000 per month per number are charged, and utility messages sent inside the window are charged again [S83].
5. **Messaging scope is table stakes; scheduled or campaign messaging is rare. [C/I]**
   - Broadcast to all tenants, one property or one unit is common: RentRedi [S27], DoorLoop [S49], AppFolio [S8], Buildium [S3], TenantCloud message board [S12], Innago "community announcements" [S42], Landlord Studio group SMS [S64].
   - Explicit scheduled or recurring custom messages are found mainly in:
     - Arthur (UK): "scheduled reminders, like weekly bin reminders to tenants" [S77].
     - PropertyMe arrears schedules: "Run multiple schedules at once" [S66].
     - Rule-based rent reminders: RentRedi [S28], TurboTenant (fixed schedule) [S20].
6. **Pricing models have converged on four patterns, with large spread. [C]**
   - **Free for landlords, tenants pay transaction fees:** Innago; TurboTenant Free; Baselane Core; Stessa Essentials; Hemlane Starter; Landlord Studio Go (3 units).
   - **Flat subscription for unlimited units:** RentRedi at $12/mo on annual billing ($29.95 month-to-month) [S26].
   - **Banded annual tiers:** TurboTenant and TenantCloud, $149–$999/yr [S13].
   - **Per-unit with a monthly minimum:**
     - AppFolio $1.49–$5.00/unit, Core has a 50-unit minimum [S6].
     - DoorLoop $2.50–$5.00/unit, minimum $199–$399/mo [S48].
     - Yardi Breeze $1/unit, minimum $100 [S54].
     - RentPost $29 + $1/unit [S55].
     - Landlord Studio $12/mo including 3 units, then $1/unit [S60].
   - **Mid-market flat tiers plus metered add-ons:** Buildium $65/$202/$420 per month plus ePay, e-sign and inspection fees [S1].
   - **AU agency tools:** priced per 100 properties, e.g. PropertyMe A$145–205 per 100 with a 200-property minimum [S65].
7. **AI moved from "assistant" to "agents" in 2025–2026, and tenant messaging is the first target. [C/M]**
   - DoorLoop (Receptionist, Maintenance Ops, Lease Renewal, Rent Collection and Leasing agents) [S48][S52].
   - Buildium Lumina "AI workforce" of five agents [S2].
   - AppFolio Realm-X Performers [S9].
   - Kolmeo agentic AI (news item dated Dec 2026) [S71].
   - PropertyMe "Agentic AI (Coming Soon)" [S65].
   - Re-Leased Credia, backed by a US$120M raise (undated banner) [S75].
   - New in 2026: MCP connectors that let ChatGPT, Claude or Gemini query "who hasn't paid" and send tenant messages after confirmation (Hemlane, every plan including free) [S47]. Also Rent Manager's "MCP Connector" on Premium [S57] and AppFolio's "Realm-X now connects directly to Anthropic's Claude" banner [S9].
8. **Consolidation is happening. [C]**
   - TurboTenant has acquired TenantCloud, which is being rebranded "TurboTenant Business" [S11][S16]. It has also acquired Azibo (press item 6 May 2025) [S15] and is transitioning Rentler users [S17]. TenantCloud and TurboTenant now show identical Free/Essentials/Pro price tables [S10][S13].
   - Console Cloud is now "Reapit PM (formerly Console Cloud)" [S69].
   - MRI owns Property Tree and Palace; propertytree.com and getpalace.com redirect to mrisoftware.com [S70][S82].
   - Arthur Online belongs to Aareon (footer "Copyright © 2026 Aareon") [S78].
   - DoorLoop moved to per-unit "One/Connect/Multiply" plans with AI agents ("DoorLoop 2.0") [S48]. The earlier tiered plans are [NV] from prior knowledge.
9. **What reviews reward and punish. [R]**
   - Rewarded: simple setup, all-in-one, a free landlord side, responsive humans.
   - Punished:
     - Payment holds, account restrictions and verification delays: TurboTenant, Baselane, Buildium ePay "pending for almost 30 days".
     - Tenant convenience fees: AppFolio renters object to "$2.49 to have my checking account debited".
     - Recurring-charge bugs: RentRedi, DoorLoop.
     - Daily late notices to tenants: RentRedi.
     - Upselling and price rises: TurboTenant, DoorLoop.
     - Bot-only support: AppFolio [S85]–[S92].

---

## 2. Profiles (compact) — what each product is, what it costs, and how it fits Ireland

Prices are as shown on the vendor page on 5 Dec 2026, in USD unless stated. "Fit" means fit for Irish small landlords. All US products below assume US banking rails unless noted [I].

### 2.1 US/Canada DIY and small-PM platforms

| Product (owner) | Segment | Pricing (date checked 5 Dec 2026) | Payments and fees | Messaging | Roommates / rooms | Bank feeds | AI 2025–26 | Ireland fit |
|---|---|---|---|---|---|---|---|---|
| **Buildium** (RealPage) | Small–mid PMs, HOAs | "Starting" prices per month: Essential $65, Growth $202, Premium $420. 14-day trial. More than 5,000 units: call [S1] [C] | ePay incoming EFT $2.35 / $1.35 / free 12 months then $0.60 (by plan). Outgoing EFT $0.99. Cards 2.99%. $99 per extra business bank account [S1]. EFT processed same day if entered by 6pm CT. Business bank account required; personal accounts not accepted [S5]. Retail cash payments "powered by PayNearMe" [S97]; listed as a Resident Center option [S3] [C] | Resident Center iOS/Android app. "Send announcements and SMS messages when email isn't enough" [S3]. "Two-way email and SMS threads" [S1] [C]. Scheduled sends not documented [NV] | Student-housing page: "Track multi-occupant leases". Mechanics not described [S4] [C]. No split-rent statement found | Not documented on pages reviewed [NV] | Lumina AI: 5 agents (Maintenance, Leasing, Accounting, Resident Experience, Business Ops), "Write with AI", AI Bill Scan. All Lumina features on Premium. "AI Workforce" priced per account [S1][S2] [C] | EU sign-up pages exist in sitemap (`/buy-now-eu/` etc.) but have no EUR, Ireland or payments content [S94] [C]. No Irish rails [I] |
| **AppFolio** | Mid–large PMs (50+ units) | Core $1.49/unit/mo with 50-unit minimum and minimum spend. Plus $3.20. Max $5.00. Minimums for Plus/Max not public [S6] [C] | Payment fees not on pricing page. Renters on Trustpilot report "$2.49" ACH fees; AppFolio says fees are set by the PM company [S91] [R] | "Bulk email and automated text messages" for community-wide notices; updates to "individuals, groups, or the whole community" [S8] [C]. "Realm-X Assistant & Messages" in Core [S6] | Student Housing on **Plus**: by-the-bed or whole-unit; switch "between by-the-bed and joint-and-several"; Placement Board to "place students in beds with roommates" [S7] [C] | Not stated [NV] | Realm-X assistant, Flows (Plus), Performers (agentic, e.g. maintenance). Banner: "Realm-X now connects directly to Anthropic's Claude" (undated) [S9] [C/M] | No [I] |
| **TurboTenant** (also owns TenantCloud, Azibo, Rentler transition) | DIY landlords; "1m+ landlords, 2m+ units, 12m+ renters" [S14] [M] | Free $0. Essentials $149/yr (1–10 units), $199 (11–30), $299 (31–60), $349 (61+). Pro $199 / $399 / $699 / $999 per year by the same bands. Autopilot full-service by quote; standalone tenant placement $1,500 one-time [S13] [C] | Renter fees: ACH free on Pro vs $2 on Free; card 3.49%; screening $45 (Pro) / $55 (Free). Column mapping inferred from page order [S13] [C/I]. Payouts: free-plan ACH "5–7 business days", paid "2–4", cards "1–3" (page still says "Premium") [S18] [C]. Rent reporting $4.99/mo; renters insurance via SURE from $11/mo [S13] | Central inbox; group messages "ideal for roommates or tenants in the same property"; quick-reply templates; translation [S21][S25]. Group chats are web-only with email/push notifications (article 20 Oct 2026) [S22]. Rent reminders by email only, fixed schedule (−7d, −3d, due date, about +24h and +48h), cannot be customised; up to 10 manual reminders per charge [S20] [C] | **Split a charge**: amounts default to equal and are editable; each tenant receives own payment request; "They don't see their roommates' individual split charges"; late fees and reminders per tenant's outstanding share; web-only; needs 2+ tenants on same lease profile (article 26 Oct 2026) [S19] [C]. Partial payments toggle per lease [S18] | 1 bank account (Free/Essentials), unlimited (Pro) [S13] | Free AI lease-audit tool [S13]. Check-ins: automatic questionnaire after each rent payment (article 15 Sep 2026) [S23] | No [I] |
| **TenantCloud** → "TurboTenant Business" | DIY to small PM | Same Free/Essentials/Pro table as TurboTenant. Business from $100/mo, custom, 14-day trial (adds bank reconciliation, owner/team/vendor tools) [S10] [C]. Free/Essentials/Pro sign-ups go to `rental.turbotenant.com`; Business still to `app.tenantcloud.com` [S10] [C] | "Online Payments Powered By Stripe" (help-collection name) [S98]; fee amounts not on pricing page [S10] | In-app messages; "Property Message Board" posts [S12] [C] | Not found | Connected bank accounts 1/1/unlimited; reconciliation [S10] | "AI Assistant" listed with no details [S93] | No [I] |
| **RentRedi** | DIY landlords | Month-to-month $29.95/mo; 6-month $20/mo; annual $12/mo ("saves $215.40/year"). Unlimited properties, tenants, teammates and bank accounts. Page dated 2 Dec 2026 [S26] [C] | "ACH, card and cash with 2-day payouts" [S26]. $1 ACH convenience fee that the landlord can absorb (help article title) [S32]. Screening tenant-paid $39.99, or $49.99 with Plaid income check. Credit reporting $5.99/mo to all 3 bureaus [S26] [C] | In-app chat; "notifications" to All Properties, a Property or a Unit, delivered "by phone, by email, or both" (article 12 Mar 2025) [S27]. Rent-reminder rules before, on or after due date; default "on the day rent is due and every day after until the rent is paid"; email and in-app (article 19 Aug 2026) [S28] [C] | Joint charge (all listed tenants can pay; partial payments allowed) **or** separate charges per roommate (article 24 Jun 2025) [S29]. "Rent by room" in Units help collection [S33]. Weekly charges, proration, automatic rent increases [S31] [C] | "Bank sync" [S26] | "AI receipts" [S26] | No [I] |
| **Baselane** | DIY landlords; banking-led | Core $0. Smart $20/mo (annual) [S36] [C] | Tenant ACH $2 (waived if rent goes to Baselane account); card 3.49%. Standard 5 business days; Smart 2 days. Same-day ACH 1% (max $15) [S36][S37] [C] | Reminders and landlord email notifications; no tenant messaging described [S37] | "Split rent payments" = "Receive rent in full up front while tenants pay installments". Tenant fee "$30+/mo". **Not** a roommate split [S36][S37] [C/I] | QuickBooks/Xero sync [S36] | AI auto-tagging (Smart) [S36] | No [I] |
| **Stessa** (Roofstock) | Investors and bookkeeping | Essentials free. Manage $15/mo, or $12 billed annually. Pro $35/mo, or $28 billed annually. Banking via Thread Bank; rates "effective as of 09/17/2026" [S38] [C] | ACH, credit and debit cards; "no-fee ACH option for landlords"; automatic late fees and reminders [S39] [C] | Not described | Not found | "Unlimited automated bank data feeds" (all plans) [S38] | Not mentioned [S38] | No [I] |
| **Innago** | DIY landlords | Free for landlords: "We make money through small transaction fees paid by tenants" [S41] [C] | ACH $2; card 2.99%; funds in 1–2 business days; 3-business-day hold for new payers [S41] [C] | Chat plus "community announcements" [S42] [C] | Not found | `/banking/` page exists; details NV | Not found | **Explicitly US-only** [S41] |
| **Rentec Direct** | DIY to PM | Starter $25/mo flat (up to 10 properties). Pro from $50/mo. PM from $50/mo [S43] [C] | Incoming ACH $2 on Starter; free on Pro/PM (1 per active property per month, extras $0.50). Card 3.50% on Starter, 2.95% on Pro/PM. Cash via PayNearMe: $200 setup, $4.99 tenant-paid, minimum 10 payments per month [S43] [C] | Tenant email and SMS notifications [S43] [C] | Not found | Auto bank sync on Pro/PM [S43] | "AI tools and automations" (no detail) [S43] | No [I] |
| **Hemlane** | DIY plus optional services | Starter $0. Basic $28 platform + $2/unit. Essential $28 + $20/unit. Complete $28 + $58/unit (includes PM assistant answering tenants) [S44] [C] | ACH no fee; cards 3%; screening $40 tenant-paid [S44] [C] | Private tenant messaging; "SMS and email tenant communications" (plan unclear) [S44] | Rent-by-room product: "we keep lease terms separate, so each tenant is responsible for their share"; "you can control how to split it" [S46] [C] | Plaid ("Bank connections through Plaid") [S45] | **MCP** for Claude, ChatGPT and Gemini. AI can read rent status and late balances and "Send tenant messages to one tenant, a property, or all tenants" after user confirmation. "Included on every plan, including the free Starter plan" [S47] [C] | No [I] |
| **DoorLoop** | Small–mid PMs | One $2.50/unit/mo (min $199/mo; "as low as $1.50/unit above 100 units"). Connect $4.00/unit (min $299; "Invite only"). Multiply $5.00/unit (min $399). "Save up to 25% on Yearly" [S48] [C] | Card and ACH; automatic late fees; cash via Western Union [S48] [C] | Announcements by email, text, voice call or portal to all or selected tenants; email and portal posts free [S49]. Credits per unit per month: 5 (One), 10 (Connect), 20 (Multiply). Text = 1 credit, voice = 2 credits/min, incoming texts free, extra credits $0.02 / $0.01 [S49]. Dedicated business number; log of "who viewed it and when"; portal announcements can expire on a date [S49] [C]. Scheduling not described; WhatsApp not in help-centre titles [S53] | Not found [S52] | Plaid ("Powered by Plaid"); automatic matching and reconciliation [S50] [C] | AI Assistant (One); agents: Receptionist (calls/texts/portal/email; "Up to 80%" of questions resolved [M]), Maintenance Ops, Lease Renewal, Rent Collection, Leasing [S48][S51][S52] | No [I] |
| **Yardi Breeze** | Small–mid PMs | Residential Breeze $1/unit/mo (min $100). Breeze Premier $1/unit (min $400). Commercial $2/unit (min $200). Affordable $3/unit (Premier). Annual agreement; no onboarding fees on Breeze [S54] [C] | ACH, debit and credit [S54] | "Communicate with prospects and residents by text and email" [S54] [C] | No student category on pricing page [S54] | Not listed | Premier: RentCafe Chat IQ (AI chatbot), AI income verification [S54] | No [I] |
| **RentPost** | Small PMs; multi-segment | $29/mo + $1/unit/mo; 30-day trial; volume pricing above 1,000 units [S55] [C] | ACH $1.50 with 3-day hold; card 2.99% (Amex 3.59%) [S55] [C] | "Communication tools"; tenants message management [S56] | Student housing: "Lease by the unit or bed" [S56] [C] | Trust accounting [S55] | Not mentioned | No [I] |
| **Rent Manager** (LCS) | Mid–large PMs | Basic/Plus/Premium by quote only; Basic aimed at portfolios "up to 100 units" [S57] [C] | Not itemised | Plus: "Text & Phone Broadcast"; texting "requires registration and a purchased phone number" [S57]. Student page: Text Messaging Center; pre-recorded voicemail broadcast [S58] [C] | Student housing: roommates pay "separately, pay through one lump sum, or have one person cover another's rent"; different rent per roommate; **parents log in to pay and view charges** [S58] [C] | "AI-Powered Banking Insights" (Plus) [S57] | AI writing assistant, AI AR/AP, AI report analysis, **MCP Connector** (Premium) [S57] | No [I] |
| **ManageCasa** | Now HOA-centric plus rentals | Base $45/mo, Growth $80, Premium $130 (billed yearly, "save 12%") [S59] [C] | Not listed | In-app messaging, bulk email and postal, message board [S59] | Not found | "Bank connect and sync" (Growth) [S59] | Minii AI [S59] | No ("RentSmart features for United States portfolios") [S59] |
| **Landlord Studio** (NZ-founded; US and UK sites) | DIY landlords | **US:** Go free (3 units); Pro $12/mo ($144/yr) including 3 units, then $1/unit (annual) or $1.20 (monthly); Pro Plus $28/mo ($336/yr) [S60]. **UK:** MTD Go free (3 units, £5 per MTD submission); Pro £15/mo or £12 annual, +£1.20/unit; Pro Plus £30 or £24 [S61] [C] | Tenant ACH $2.50; card 3.49%; partial payments; automated late fees [S60] [C] | Email and SMS to tenants including group SMS, templates, communication log [S64][S95] [C] | Not found | Plaid; US help says "Not all US Banks are currently supported by Plaid" (2021 article) [S63]. UK footer: Plaid Financial Ltd provides AIS [S61] [C] | "Smart expense categorization", "AI-assisted bookkeeping" [S60] | Ireland not mentioned on US or UK site [S60][S61] [C] |
| **Avail** (Realtor.com) | DIY | **[NV]**: `avail.co` blocked to our fetcher; no prices given | [NV] | [NV] | [NV] | [NV] | [NV] | [NV] |
| **Zillow Rental Manager** | DIY | **[NV]**: zillow.com 403 | [NV] | [NV] | [NV] | [NV] | [NV] | [NV] |
| **Apartments.com Rental Manager** (formerly Cozy) | DIY | **[NV]**: apartments.com and cozy.co 403 | [NV] | [NV] | [NV] | [NV] | [NV] | [NV] |

### 2.2 AU/NZ (agency-grade; the best analogue for bank-transfer rent markets)

| Product (owner) | Segment | Pricing | Rent-landing / reconciliation | Messaging | Other notable | Ireland fit |
|---|---|---|---|---|---|---|
| **PropertyMe** | AU/NZ agencies; "Over 6,400 agencies", "1.9 million properties" [S67] [M] | Manage PM (A$, ex GST, per month per 100 properties, minimum 200 properties): Basic $145, Standard $180, Advanced $205. Start-up (up to 100 properties) $190/mo. Payments product $100 per 100 properties. NZ billed in NZD [S65] [C] | Bank Feeds "pulls transactions straight from your bank" (Standard). Tenants pay to "their own unique MePay Payments details" so "each payment matches itself to the right property". MePay Direct Debit via Macquarie; MePay Fast via NPP; "free for tenants and owners". Imports OFX/QIF/CSV [S65][S66] [C] | Unified inbox (email, SMS, chat). SMS 11c incl. GST per 160 characters [S65]. "Chat" is a free SMS alternative with push, read receipts and office hours. Arrears automation: "choose the day, trigger, and message… Run multiple schedules at once" [S66] [C] | Paperless entry inspections that tenants complete with photos and signatures, "Tenants do not need to download an app"; 360° photos [S66]. AI: Reply with AiMe, AiMe Comply, AiMe Connect, Bills AI, "Agentic AI (Coming Soon)" [S65] | AU/NZ only (MePay "only available to Australian real estate agents") [S65] |
| **Reapit PM (formerly Console Cloud)** | AU/NZ agencies | Accelerate/Premium "priced from a minimum spend" plus per extra property; Enterprise by quote; no figures [S68] [C] | Direct debit with transaction fees; trust accounting [S68] | Bulk email/SMS; outbound SMS charged per message; automated SMS arrears [S68] | Region switcher "UK & Ireland" goes to reapit.com; 2025 rebrand [S69] | Indirect (parent Reapit has a UK & Ireland site) [S81] |
| **MRI Property Tree** | AU agencies | Base from A$130/mo per 100 properties (ex GST); Premium and Pro AI by quote [S70] [C] | Trust accounting; arrears management [S70] | "Rules-based SMS and email automation" [S70] | Pro AI tier (AI inspections, AI assistant) [S70] | No |
| **Kolmeo** | AU agencies plus owners and tenants | Agency pricing not on homepage; tenants "0 fees" [S71][S72] [C] | "Integrated payments"; itemised invoices for tenants [S72] | Portal updates; Kleo AI (claims to save about 40% of email time [M]); AI Tenant Assistant for maintenance and questions [S71][S72] | Agentic AI with Affinda (news dated Dec 2026); Kolmeo Plus (energy, internet) [S71] | No |
| **:Different** | AU **agency** (service plus app), not software | Not shown on homepage [S73] | Automated transfers to owners [S73] | Not described | Tech-enabled PM: inspections at start and end of tenancy [S73] | No |
| **Re-Leased** | Commercial-first PM software (NZ origin) | Core/Pro/Enterprise by request; billing in USD, CAD, **EUR**, GBP, AUD, NZD [S74] [C] | Re-Leased Pay (card and direct debit); automated bank reconciliations; Xero/QBO [S74] | Email and letter (Core); plus SMS (Pro) [S74] | Credia AI (Action/Extract/Advise); "US$120M to Bring Agentic AI" banner (undated) [S75] | Team "active in… United Kingdom & Ireland" [S74], but commercial focus [I] |
| **MRI Palace** (NZ) | NZ agencies | Not shown | Trust accounting; reconciliation [S82] | Central dashboard communications [S82] | getpalace.com redirects to MRI [S82] | No |

### 2.3 UK reference points (on the founder's doorstep; not in the original list)

| Product | What matters | Pricing | Ireland |
|---|---|---|---|
| **Arthur Online** (Aareon) | Units can be "a house, a room, a shop…" [S76]. "Flexible hierarchy enables users to break down tenancies by property and room". "Set up scheduled reminders, like weekly bin reminders to tenants". Email, text and tenant app. "Coordinate with tenant student finance payment dates". Xero reconciliation [S77]. Live bank feed; SMS and e-sign via paid integrations [S76] [C] | Standard £82.50/mo including 55 units, then £1.50/unit. Professional £96 including 60, then £1.60. Enterprise £126 including 70, then £1.80. Annual billing [S76] [C] | Not mentioned [S77][S78] |
| **Hammock** | Open-banking feeds "automatically reconcile rent payments"; "arrears balance per property and per tenant"; landlord alerts when payments are "late/missing" [S79] [C] | £8 / £15 / £25 / £31.50 per month + VAT (by property band) [S79] [C] | UK-only signals (HMRC, FCA, "50+ UK bank… feeds") [S79] |
| **PayProp** (linked to Reapit group) | Agent rent collection and reconciliation through client accounts; tenant portal; student-housing page; "£2.6bn processed annually" [M] [S80] | Not shown | Region list excludes Ireland [S80] |

---

## 3. Feature taxonomy: who has what, and is it table stakes?

Status key [I]:
- **TS** = table stakes. Expected by landlords; at least about two-thirds of comparable products have it.
- **COMMON** = widespread in the mid-market or above, but not universal in DIY.
- **DIFF** = differentiator.
- **US-only** = feature tied to US infrastructure; low value in Ireland.

| # | Feature | Verified in this pass (product → evidence) | Status [I] | Irish relevance [I] |
|---|---|---|---|---|
| 1 | Listings and syndication | TurboTenant (25+ sites) [S14]; RentRedi (Zillow, Realtor.com) [S26]; Hemlane (9 sites; +7 for $89/30 days) [S44]; Landlord Studio (20+) [S62] | TS (US DIY) | Medium. Irish lets are listed on Daft.ie/Rent.ie; syndication would need Irish portals |
| 2 | Online applications and screening | TransUnion-based: Buildium $17/$35 [S1]; RentRedi $39.99/$49.99 [S26]; Rentec $14.95–$29.45 / $10–$18 [S43]; RentPost $29/$39 [S55]; Hemlane $40 [S44]; Innago $30–35 (+$10 income) [S41]; TurboTenant $45/$55 [S13]; Baselane $24.99+ [S36]; Landlord Studio from $45 [S60] | TS / US-only | Low (no US-style credit screening in Ireland). Keep applications, references, ID, guarantor capture |
| 3 | Lease templates and e-sign | TurboTenant state leases plus e-sign [S14]; RentRedi unlimited e-sign [S26]; Buildium $5/doc (Essential), $1 (Growth), unlimited (Premium) [S1]; Stessa 1 per month (Manage), 7 per month (Pro) [S38]; Hemlane Basic+ [S44]; Rentec via Dropbox Sign [S43]; Re-Leased via DocuSign (Pro) [S74]; Arthur via integrations at extra fee [S76] | TS | High. Irish templates per RTB rules needed (outside this dimension) |
| 4 | Rent schedules (custom terms, weekly, proration, increases) | RentRedi weekly charges, proration, auto rent increases [S31]; TurboTenant recurring weekly charge [S24]; Arthur aligns to student-finance dates [S77] | TS (basic) / DIFF (academic-calendar aware) | High. Academic-year and semester schedules are a gap |
| 5 | Automatic late fees | TurboTenant [S18]; Stessa [S38][S39]; Baselane [S36]; Innago (flat or %; grace period) [S41]; Hemlane [S44]; Landlord Studio [S60]; DoorLoop [S48]; Re-Leased [S74] | TS (US) | Unclear legally in Ireland (open question) |
| 6 | Payment collection rails | US ACH, card and cash: Buildium (PayNearMe cash) [S3][S5]; Rentec (PayNearMe $4.99) [S43]; DoorLoop (Western Union) [S48]; RentRedi (cash) [S26]. AU: MePay direct debit/NPP [S66]; Reapit PM direct debit [S68]. UK: Arthur/PayProp client accounts [S76][S80] | TS | The Irish equivalent is SEPA credit transfer or standing order (tenant-initiated) or SEPA Direct Debit. **No US tool offers these** [I] |
| 7 | Fast payouts (paid tier) | TurboTenant 2–4 vs 5–7 days [S18]; Baselane 2 vs 5 days [S36]; RentRedi 2-day [S26]; Stessa "accelerated" [S38]; Innago 1–2 days [S41] | COMMON (US) | Low if rent goes straight to the landlord's BOI account |
| 8 | Partial payments | TurboTenant (per-lease toggle) [S18]; RentRedi [S29]; Landlord Studio [S60] | COMMON | High (students pay in instalments, parents top up) |
| 9 | **Split rent among co-tenants (each pays own share)** | TurboTenant split charge (Oct 2026) [S19]; RentRedi separate charges [S29]; Hemlane rent-by-room [S46]; Rent Manager student [S58]; AppFolio student (Plus) [S7]. **Not** Baselane (instalments) [S37] | **DIFF** | **Critical.** Core of the joint-lease house |
| 10 | Room-level units / by-the-bed / HMO | AppFolio by-the-bed (Plus) [S7]; RentPost "unit or bed" [S56]; Hemlane rooms [S46]; RentRedi "rent by room" [S33]; Arthur property > room hierarchy [S77] | **DIFF** (DIY), TS (enterprise student housing) [I] | **Critical** |
| 11 | Bank-feed reconciliation | Stessa [S38]; DoorLoop (Plaid) [S50]; Landlord Studio (Plaid) [S61][S63]; Hemlane (Plaid) [S45]; Rentec Pro [S43]; RentRedi [S26]; TenantCloud [S10]; ManageCasa Growth [S59]; PropertyMe Standard [S65]; Arthur [S76]; Hammock (open banking) [S79]; Re-Leased [S74] | TS (for accounting) | **Critical** (BOI must-have) |
| 12 | Automatic matching of rent to a tenant | PropertyMe unique payment details per tenant [S66]; Hammock "links the payment to the right tenancy" [S79] [R/M]; DoorLoop "automatically matches payments" [S50] [M] | **DIFF** | **Critical.** This is how to confirm "rent landed" without processing the payment |
| 13 | Automated rent reminders | RentRedi rules [S28]; TurboTenant fixed schedule [S20]; Baselane [S37]; Stessa [S39]; Buildium [S5]; Landlord Studio [S60]; Re-Leased [S74] | TS | High. Must work on WhatsApp/SMS, not only email |
| 14 | Tenant portal and mobile app | Buildium Resident Center iOS/Android [S3]; RentRedi landlord and tenant apps plus Spanish app [S26]; TurboTenant web and mobile app inbox [S21]; Innago app [S40]; PropertyMe tenant app [S67]; Kolmeo web portal [S72] | TS | High. Students live on phones; PWA vs native is a design decision |
| 15 | In-app chat | RentRedi [S35]; TurboTenant [S21]; Innago [S42]; TenantCloud [S12]; Hemlane [S44]; PropertyMe Chat [S66]; ManageCasa [S59] | TS | Medium (students prefer WhatsApp; in-app needs push) |
| 16 | SMS | Buildium [S3]; AppFolio [S8]; DoorLoop (credits) [S49]; Rent Manager (registration plus number) [S57]; Yardi Breeze [S54]; Rentec notifications [S43]; Landlord Studio [S64]; PropertyMe (11c) [S65]; Reapit PM [S68]; Property Tree [S70]. **Not** TurboTenant reminders [S20] | COMMON | Medium (fallback channel) |
| 17 | Broadcast to whole property or all tenants | RentRedi (all, property, unit) [S27]; DoorLoop [S49]; AppFolio [S8]; Buildium [S3]; TenantCloud board [S12]; Innago [S42]; Landlord Studio group SMS [S64]; ManageCasa [S59]; Hemlane via MCP [S47] | TS | **Critical** (house-wide notices) |
| 18 | **Scheduled or recurring custom messages** | Arthur (weekly bin reminders) [S77]; PropertyMe arrears schedules [S66]. Rent-reminder rules only: RentRedi [S28], TurboTenant [S20]. DoorLoop portal-announcement expiry (not scheduling) [S49]. Not documented for others | **DIFF** | **Critical** (must-have #2) |
| 19 | **WhatsApp** | **None found** in any product page or help-centre listing reviewed, including DoorLoop [S51][S53], TurboTenant [S21], RentRedi [S27], PropertyMe [S66], Arthur [S76], Reapit [S81] | **GAP** | **Critical** |
| 20 | Group chat for a household | TurboTenant group messages and group chats (web) [S21][S22] | DIFF | High. A per-house WhatsApp group equivalent |
| 21 | Maintenance and vendors | Buildium [S3]; AppFolio [S8]; TurboTenant [S14]; RentRedi (photo/video) [S26]; DoorLoop vendor portal [S48]; Hemlane repair coordination [S44]; Kolmeo AI intake [S72] | TS | High |
| 22 | Move-in/out photo inspections | Buildium ($99 setup + $40–95/mo on Essential) [S1]; AppFolio "Inspections & Unit Turns" [S6]; TurboTenant condition reports [S13]; Rentec mobile [S43]; DoorLoop "AI Inspections" [S52]; PropertyMe tenant-completed, no app download [S66]; Property Tree (Premium) [S70] | COMMON / DIFF (tenant-completed) | High (deposit disputes) |
| 23 | Deposits | RentRedi "Create Charge for Security Deposit" [S31] and refunds through the "Send Money" collection [S96]; TurboTenant "How to Return a Tenant's Security Deposit" [S24]; Baselane deposits [S37]. RentRedi does not hold deposits; they go to the landlord's account [S85] [R/company reply] | TS | High (Irish deposit rules, outside this dimension) |
| 24 | Utility billing, recharging and splitting | RentRedi recurring utility charges, tenant-selected share amounts, attach bills, no provider integration [S30]; TurboTenant split any charge [S19]; Yardi Breeze Premier utility billing add-on [S54]; Kolmeo Plus energy and internet connections [S71] | **DIFF** (DIY) | **High** (Irish student houses split electricity and gas) |
| 25 | Documents | Landlord Studio 10 / 250 / unlimited docs [S60]; DoorLoop unlimited storage [S48]; RentRedi documents [S33] | TS | High |
| 26 | Accounting and tax reports | Stessa Schedule E [S38]; Baselane Schedule E [S36]; Landlord Studio Schedule E, UK MTD [S60][S61]; Buildium 1099 e-file [S1] | TS / US-UK specific | Medium (Irish Form 11 rental schedule would be a niche differentiator [I]) |
| 27 | Owner statements and trust accounting | Rentec PM [S43]; RentPost [S55]; DoorLoop owner portal [S48]; PropertyMe/Property Tree/Reapit PM [S65][S70][S68] | TS (PM tier) | Low (founder targets owner-landlords) |
| 28 | Renters insurance | TurboTenant via SURE from $11/mo [S13]; Buildium from $12/mo [S1]; RentRedi [S26] | COMMON / US-only | Low–medium |
| 29 | Rent reporting to credit bureaus | RentRedi $5.99/mo (3 bureaus) [S26]; TurboTenant $4.99/mo [S13]; Baselane $5/mo [S36] | COMMON / US-only | Low (not applicable in Ireland [I]) |
| 30 | Roles and permissions | RentRedi unlimited teammates [S26]; DoorLoop unlimited users [S48]; Landlord Studio 1/3/10 users [S60]; Baselane role-based (Smart) [S36]; TurboTenant Admin/Assistant [S22] | TS | Medium (co-owners, agents) |
| 31 | APIs and integrations (incl. MCP) | Buildium Open API (Premium) [S1]; AppFolio API read-only (Plus), read/write (Max) [S6]; DoorLoop full API (One) [S48]; Rentec Open API/Zapier [S43]; RentPost GraphQL [S56]; Rent Manager Open API add-on plus MCP [S57]; PropertyMe read API (Advanced) [S65]; Hemlane MCP (all plans) [S47] | COMMON / DIFF (MCP) | Medium |
| 32 | AI (2025–26) | See section 1, item 7 | TS in marketing; DIFF in substance (agentic tenant comms) | Medium–high (an AI WhatsApp concierge is plausible) |
| 33 | Parent or guarantor access | Rent Manager parent login to pay and view charges [S58]; Hemlane data model includes "co-signers" [S47] | **DIFF** | **High** (Irish students' parents often pay) [I] |

---

## 4. Pricing-model comparison (actual numbers; USD unless stated; checked 5 Dec 2026)

### 4.1 Model A — free for landlords, monetised through tenants and add-ons

| Product | Landlord price | Who pays what |
|---|---|---|
| Innago | $0 ("No monthly fee. No setup fee. No contract.") [S40] | Tenants: ACH $2, card 2.99%. Screening $30–35 (+$10 income) [S41] |
| TurboTenant Free | $0 [S13] | Tenants: ACH $2, card 3.49%, screening $55. Landlord Forms Pack $199 on Free [S13] |
| Baselane Core | $0 [S36] | Tenants: ACH $2 (waived if deposited to a Baselane account), card 3.49%. Instalment "split rent" $30+/mo. Rent reporting $5/mo [S36] |
| Stessa Essentials | $0 [S38] | Banking revenue (Thread Bank; APY tiers "effective as of 09/17/2026") [S38] |
| Hemlane Starter | $0 (listings, screening, bank sync, reports; no rent collection) [S44] | Screening $40 tenant-paid [S44] |
| Landlord Studio Go | $0, up to 3 units [S60] | Tenants: ACH $2.50, card 3.49% [S60] |

### 4.2 Model B — flat subscription, unlimited or banded units

| Product | Price | Units |
|---|---|---|
| RentRedi | $29.95/mo monthly; $20/mo on 6-month plan; $12/mo annual [S26] | Unlimited |
| TurboTenant / TenantCloud Essentials | $149 / $199 / $299 / $349 per year [S13][S10] | Bands 1–10 / 11–30 / 31–60 / 61+ |
| TurboTenant / TenantCloud Pro | $199 / $399 / $699 / $999 per year [S13][S10] | Same bands |
| Stessa Manage / Pro | $15 / $35 per month, or $12 / $28 billed annually [S38] | Not unit-priced |
| Baselane Smart | $20/mo (annual) [S36] | — |
| Rentec Starter | $25/mo [S43] | Up to 10 properties |
| ManageCasa | $45 / $80 / $130 per month (billed yearly) [S59] | "Follows the total number of units" (rates not published) |
| Buildium | $65 / $202 / $420 per month "starting" [S1] | Unit tiers not published |
| Hammock (UK) | £8 / £15 / £25 / £31.50 per month + VAT [S79] | 1–3 / 4–10 / 11–20 / 21+ properties |

### 4.3 Model C — per unit (often with base fee or minimum)

| Product | Per unit | Minimum or base |
|---|---|---|
| AppFolio | $1.49 (Core) / $3.20 (Plus) / $5.00 (Max) per unit per month [S6] | Core: 50-unit minimum plus minimum spend; Plus/Max minimums not public |
| DoorLoop | $2.50 (One; down to $1.50 above 100 units) / $4.00 (Connect) / $5.00 (Multiply) [S48] | $199 / $299 / $399 per month |
| Yardi Breeze | $1 residential; $2 commercial; $3 affordable (Premier) [S54] | $100 (Breeze), $400 (Premier), $200 (commercial) |
| RentPost | $1/unit [S55] | + $29/mo base |
| Hemlane | $2 (Basic) / $20 (Essential) / $58 (Complete) per unit [S44] | + $28/mo platform fee |
| Landlord Studio | $1/unit annual, $1.20 monthly beyond 3 [S60]. UK £1.20/unit [S61] | Pro $12/mo; Pro Plus $28/mo (UK £12–£30) |
| Arthur (UK) | £1.50 / £1.60 / £1.80 per extra unit [S76] | £82.50 (55 units) / £96 (60) / £126 (70) per month, annual |
| PropertyMe (AU) | A$145 / $180 / $205 per month per 100 properties, ex GST [S65] | 200-property minimum (Start-up A$190/mo for up to 100) |
| MRI Property Tree (AU) | A$130 per month per 100 properties (Base), ex GST [S70] | — |
| Rent Manager, Reapit PM (Console), Re-Leased, Kolmeo | Not public [S57][S68][S74][S71] | — |

### 4.4 Model D — payment and transaction revenue (sits on top of A–C)

| Revenue line | Examples |
|---|---|
| Incoming ACH/EFT per payment | Buildium $2.35 / $1.35 / $0.60 by plan [S1]; Rentec $2 (Starter) [S43]; RentPost $1.50 [S55]; RentRedi $1 [S32]; Innago/TurboTenant/Baselane $2; Landlord Studio $2.50 |
| Card percentage | 2.95–3.59% (Rentec, RentPost, Buildium 2.99%, Innago 2.99%, Hemlane 3%, TurboTenant/Baselane/Landlord Studio 3.49%) |
| Cash network | Rentec PayNearMe $200 setup + $4.99 per payment [S43]; DoorLoop via Western Union [S48]; Buildium via PayNearMe [S3] |
| Per-message metering | DoorLoop credits: text 1 credit, extra credits $0.01–$0.02 [S49]; PropertyMe SMS A$0.11 [S65]; Reapit PM per-SMS [S68] |
| Per-document e-sign | Buildium $5 (Essential) / $1 (Growth) [S1] |
| Screening | $10–$55 (see feature 2) |
| Insurance, rent reporting, rent instalments | TurboTenant SURE from $11/mo, reporting $4.99/mo [S13]; RentRedi reporting $5.99/mo [S26]; Baselane reporting $5/mo, instalments $30+/mo [S36] |
| Full-service upsell | TurboTenant Autopilot, placement $1,500 [S13]; Hemlane placement from $695, inspections from $300 [S44]; Stessa → Roofstock PM [S38] |

**Takeaway [I].** For owner-landlords with 5–50 rooms, the competitive benchmark is roughly **$0–$30 per month flat** (RentRedi $12/mo annual for unlimited units; TurboTenant Pro $199–$399/yr). Per-unit pricing (DoorLoop at $199/mo minimum, AppFolio at 50 units minimum) is aimed at professional managers. Irish landlords would compare against "free plus a spreadsheet plus WhatsApp". A per-room price of about €1–€3 per month, or a flat €10–€30 per month, would sit inside global norms. This is my inference, not tested.

---

## 5. Messaging deep-dive (must-have #2)

| Product | In-app chat | SMS | Email | Broadcast scope | Scheduled | WhatsApp | Evidence |
|---|---|---|---|---|---|---|---|
| RentRedi | Yes | "by phone" option (ambiguous: SMS or push) | Yes | All properties / property / unit | Rent-reminder rules only | Not found | [S27][S28][S35] |
| TurboTenant | Yes, plus group chat | **No** for reminders ("by email, not SMS"); SMS notifications of new messages mentioned [S21] | Yes | Group messages | Fixed reminder schedule; post-payment check-ins | Not found | [S20][S21][S22][S23] |
| DoorLoop | Portal | Yes (credits) plus business number plus voice | Yes | All or selected tenants; portal posts with expiry | Not described | Not listed | [S49][S51][S53] |
| Buildium | Portal and app | Yes | Yes | Announcements | [NV] | Not found | [S1][S3] |
| AppFolio | Portal | "Automated text messages" | Bulk email | Individuals, groups, community | [NV] | Not found | [S8] |
| Rent Manager | — | Text Messaging Center (needs registration plus number) | — | Text and phone broadcast | [NV] | Not found | [S57][S58] |
| Yardi Breeze | — | Yes | Yes | [NV] | [NV] | Not found | [S54] |
| Innago | Chat | Not mentioned | — | Community announcements | [NV] | Not found | [S41][S42] |
| TenantCloud | Messages | Not mentioned | — | Property message board | [NV] | Not found | [S12] |
| Landlord Studio | — | Yes, including group | Yes, templates | Group | [NV] | Not found | [S64][S95] |
| PropertyMe | Free Chat with push and read receipts | 11c/SMS | Yes | Unified inbox | Arrears schedules | Not found | [S65][S66] |
| Arthur (UK) | App | Via integration (fee) | Yes | — | **Scheduled reminders (e.g. weekly bins)** | Not listed | [S76][S77] |
| Hemlane | Private messaging plus PM assistant (Complete) | Yes (plan unclear) | Yes | One / property / all, via MCP | AI-initiated on confirmation | Not found | [S44][S47] |

**WhatsApp Business Platform constraints for the founder** [C, S83; Meta developer doc fetched 5 Dec 2026]:
- **Billing model:** "Effective July 1, 2025 – Meta charges on a per-message basis." Charges apply only when a message is delivered. User-to-business messages are free.
- **Categories:** marketing, utility and authentication **templates** can be sent at any time. Rent reminders and notices would be utility templates [I]. Free-form "service" replies are allowed only inside the 24-hour customer-service window opened by the user.
- **Free-message rules changed recently:**
  - Service messages were free from 1 Nov 2024.
  - From 1 Oct 2026 each business number gets 1,000 free service messages per month, and charges apply beyond that.
  - Utility messages sent inside the customer-service window were free from 1 Jul 2025, but "resumed charging" from 1 Oct 2026.
- **2027 changes:** Meta changes prices only at quarter starts. Announced 1 Jan 2027 changes cover India, Indonesia and Colombia (not Ireland-specific). Non-profit and government free service messaging is extended to 31 Dec 2027.
- **Ireland (country code 353) per-message rates:** not checked in this pass (open question).

**Implication [I].** Global incumbents get by with email, SMS and in-app messaging because US tenants accept SMS and apps. WhatsApp is the gap. A compliant design needs:
1. A WhatsApp Business Platform sender (direct, or through a BSP such as Twilio or 360dialog).
2. Opt-in captured at onboarding.
3. Pre-approved utility templates for scheduled rent and bill reminders and house notices.
4. Free-form replies inside the 24-hour window.
5. A per-house broadcast implemented as N one-to-one template sends. A group-chat mirror like TurboTenant's needs care because API messages go to individuals.
6. Fallback to SMS or email.

---

## 6. Roommates, joint leases and room-by-room: who handles it and how

| Product | Joint lease, one charge | Per-tenant shares on a joint lease | Separate lease per room or bed | Visibility and liability details | Parents/guarantors | Source |
|---|---|---|---|---|---|---|
| **TurboTenant** | Yes (partial payments toggle) | **Yes**: "Split a Charge Between Tenants" (amounts, default equal; each gets own request) | Not described | Tenant sees only own share; late fees and reminders per tenant's unpaid share; web-only; "two or more tenants on the same lease profile". **Unclear [NV]: whether the landlord sees joint arrears for the whole lease** | Not found | [S18][S19] |
| **RentRedi** | Yes: "Only tenants listed will be able to pay"; partial payments | Yes: create the charge, remove other roommates from it, repeat per roommate | "Rent by room" in Units help | Visibility of roommates' payments not documented | Not found | [S29][S33][S34] |
| **Hemlane** | — | "you can control how to split it" | **Yes**: "we keep lease terms separate, so each tenant is responsible for their share"; tenants placed "into different rooms" | Shared-space maintenance requests | Co-signers in data model [S47] | [S46] |
| **Rent Manager** | Yes ("one lump sum") | Yes ("pay separately"; "Charge different rents… for each roommate separately"); one roommate can cover another | Not described | Roommate move-in/out tracking | **Parents can log in to pay, view charges and submit maintenance** | [S58] |
| **AppFolio (Plus)** | Yes ("joint-and-several") | [NV] | **Yes** ("by-the-bed"); Placement Board for roommates; pre-leasing metrics; bulk lease updates | [NV] | Not mentioned | [S7] |
| **RentPost** | — | — | "Lease by the unit or bed" | — | — | [S56] |
| **Buildium** | "Multi-occupant leases" (mechanics not described) | [NV] | [NV] | — | — | [S4] |
| **Arthur (UK)** | [NV] | [NV] | Property > room hierarchy; units can be rooms | Aligns rent to student-finance dates | — | [S76][S77] |
| **Baselane** | — | **No.** "Split rent" means instalments | — | — | — | [S37] |
| DoorLoop, Stessa, Innago, TenantCloud, Landlord Studio, Yardi Breeze, PropertyMe, Kolmeo | Not found on pages reviewed | — | — | — | — | [S52][S39][S41][S12][S60][S54][S66][S72] |
| Avail, Zillow, Apartments.com | [NV] | [NV] | [NV] | [NV] | [NV] | blocked |

**Patterns worth copying [I]:**
1. **Two lease shapes, one data model.** Use a lease with 1..n tenants and a charge with 1..n payers, each with an assigned amount. A joint lease is a single charge with shares (TurboTenant). A per-room lease is one lease per room (Hemlane, AppFolio). Being able to switch between the two (AppFolio's "by-the-bed and joint-and-several") is valuable for Irish houses that mix both.
2. **Per-share accountability on top of joint liability.** Each student sees and pays only their own share and gets their own reminders (TurboTenant). The landlord's dashboard rolls shares up to house and lease level. TurboTenant does not document house-level roll-up for the landlord [NV], so this is an opportunity.
3. **Property > room hierarchy** (Arthur) for HMO-style lets, with maintenance requests for shared spaces (Hemlane).
4. **Parent payer role** (Rent Manager): parents log in, pay and view charges. This is highly relevant to first-year Irish students [I].
5. **Utilities as split charges with the bill attached** (RentRedi utility charges plus attach a bill; TurboTenant split any charge). No product reviewed integrates with an energy supplier to split actual usage automatically. That is a gap.

---

## 7. How competitors confirm "rent has landed" (mapping to the BOI must-have)

| Pattern | Who | How it works | Fit to Ireland/BOI [I] |
|---|---|---|---|
| Platform-processed payments (ACH pull or card) | All US DIY: TurboTenant, RentRedi, Baselane, Innago, Buildium, DoorLoop, Rentec, RentPost, Landlord Studio US | The platform initiates and settles the payment, so status is known. Funds reach the landlord after 1–7 business days. Fees $1–$2.50 per ACH, about 3–3.5% per card [S13][S18][S26][S36][S41][S43][S55][S60] | Would require being (or partnering with) a regulated payment provider and moving money. Irish tenants usually pay by bank transfer or standing order, so this changes tenant behaviour |
| Bank feed plus auto-categorisation (read-only) | Stessa, DoorLoop (Plaid), Landlord Studio (Plaid; UK via Plaid Financial Ltd), Hemlane (Plaid), Rentec Pro, TenantCloud, ManageCasa | Read-only aggregation of the landlord's bank, with rules and matching [S38][S50][S61][S63][S45][S43][S10][S59] | **Closest to the BOI requirement.** Needs a PSD2 AIS provider covering BOI ROI. Plaid's Link accepts `IE` [S84]; BOI coverage and alternatives not verified here |
| Unique payment details per tenant | PropertyMe MePay | Each tenant pays to "their own unique MePay Payments details", so "each payment matches itself to the right property" [S66] | Strong pattern. In Ireland the equivalent is a unique payment reference per tenant-share (free, but tenants mistype it) or virtual IBANs per tenant (needs a payment-institution partner). Combine with AIS feed matching on amount, payer name and reference |
| Open-banking reconciliation for DIY landlords | Hammock (UK) | Open-banking feeds "automatically reconcile rent payments"; per-tenant arrears; late or missing alerts [S79] | Very close to the founder's need. UK-only; prices £8–£31.50/mo |
| Agency trust-account receipting | PropertyMe, Property Tree, Reapit PM, Palace, PayProp | Bank feeds or statement imports into trust ledgers; arrears schedules [S65][S70][S68][S82][S80] | Over-engineered for owner-landlords, but the arrears-workflow UX is worth copying |

---

## 8. UX patterns: what users praise and what they punish

### 8.1 Praised (landlords)
- **Ease and speed of setup, all-in-one.**
  - TurboTenant: "the easiest, all-in-one app for landlords" (14 Sep 2026); "keeps the whole leasing process organized from the first inquiry to move-in" (16 Oct 2026) [S86] [R].
  - Baselane: setup "was easy" (25 Nov 2026) [S87] [R].
  - Innago: "Great app, very easy to use as a landlord or a tenant" (2 Dec 2026) [S92] [R].
  - Buildium: "keeps everything in one place" (30 Sep 2026) [S89] [R].
- **Free landlord side.** Innago "free on the landlord side" (4 Dec 2026), TrustScore 4.8 from 484 reviews [S92] [R].
- **Human, responsive support.** Baselane 4.8 from 584 reviews, praised for "Fast, effective support" [S87]; Innago callbacks even at weekends [S92] [R].
- **Product patterns vendors highlight that map to praise:**
  - Dedicated business number, so landlords don't share a personal mobile, plus a message log showing "who viewed it and when" (DoorLoop) [S49].
  - Free chat as an SMS alternative with push, read receipts and office hours (PropertyMe) [S66].
  - Message translation and photo/video attachments (TurboTenant) [S25].
  - Spanish tenant app (RentRedi) [S26].
  - Tenant-completed digital inspections without an app download (PropertyMe) [S66].
  - Automatic check-ins after rent payment (TurboTenant) [S23].
  - Arrears schedules (PropertyMe) [S66].

### 8.2 Praised (tenants)
- Paying "in one place" with receipts and autopay; Kolmeo's "zero fees to pay rent" [S72]; seeing "exactly what you're paying for with itemised invoices" [S72] [C/M].
- Maintenance requests with photos or video and status tracking (Buildium Resident Center [S3]; Kolmeo AI Tenant Assistant [S72]).

### 8.3 Punished (both sides) [R]
| Problem | Evidence |
|---|---|
| Payment holds, account restrictions, verification delays | TurboTenant: "My account was restricted without explanation" (18 Nov 2026); refund "up to 10 business days" (28 Nov 2026) [S86]. Baselane: "24-48 hours later and I am still not verified" (26 Nov 2026) [S87]. Buildium: "epay application has been pending for almost 30 days" (9 Nov 2026) [S89]. DoorLoop: "still cannot add my bank account" after 4 months (1 Jul 2026) [S88]. Landlord Studio: account suspended after a tenant paid from someone else's account (9 Nov 2026) [S90] |
| Tenant fees for basic bank payments | AppFolio renters: "$2.49 to have my checking account debited for my rent" (23 Aug 2026); "you get charged a fee to use it to pay rent" (29 Oct 2026) [S91] |
| Recurring charges and ledger bugs | RentRedi: charges not created consistently (9 Nov 2026) [S85]. DoorLoop: reminders "repeatedly added rent charges" (5 Jul 2026) [S88]. Innago: unclear how rent changes affect already-scheduled invoices (4 Dec 2026) [S92] |
| Over-messaging tenants | RentRedi tenant asked for late notices not to be sent "everyday"; RentRedi says this is a landlord setting [S85]. RentRedi's default rule is daily after the due date [S28] |
| Communications failures | Buildium: announcements and texts failed for about a month, so the landlord had to "text your tenants individually" (30 Nov 2026) [S89] |
| Upselling and price changes | TurboTenant: "NOT a nonstop sales pitch" (4 Nov 2026); auto-renewed at a higher tier (23 Oct 2026) [S86]. DoorLoop: "raise[s] prices regularly without warning" (Sep 2026) [S88] |
| Bot-only or slow support | AppFolio: "No human customer service available to renters" (29 Sep 2026); TrustScore 2.0 from 791 reviews [S91]. DoorLoop: about 60-minute phone wait (12 Nov 2026) [S88] |
| Invasive tenant verification | TurboTenant: ID and selfie steps "so invasive" (1 Dec 2026) [S86] |

Trustpilot scores (5 Dec 2026):

| Product | TrustScore | Reviews |
|---|---|---|
| Baselane | 4.8 | 584 |
| Innago | 4.8 | 484 |
| Buildium | 4.2 | 829 |
| RentRedi | 4.0 | 294 |
| TurboTenant | 4.0 | 689 |
| DoorLoop | 3.7 | 283 |
| Landlord Studio | 3.0 | 4 (too few to mean anything) |
| AppFolio | 2.0 | 791 (mostly renters) |

Sources [S85]–[S92]. Trustpilot notes that several of these companies have not recently invited reviews, so samples are skewed [R].

---

## 9. Implications for the founder's app [I]

**Copy**
1. **A shared data model for joint and per-room leases.** Lease (1..n tenants) → charges → per-payer shares. Each student sees and pays only their own share and gets their own reminders (TurboTenant [S19]). The landlord sees totals at house and lease level. Support by-the-room and joint-and-several in the same property (AppFolio [S7]; Hemlane [S46]).
2. **Rent confirmation the AU and UK way, not the US way.**
   - Keep rent going by bank transfer or standing order straight into the landlord's BOI account.
   - Read it through a PSD2 AIS feed. The pattern matches Hammock [S79], Landlord Studio UK and DoorLoop using Plaid [S61][S50], and PropertyMe bank feeds [S66].
   - Auto-match each deposit to a tenant-share using a unique reference, amount and payer name. This copies PropertyMe's "unique payment details per tenant" [S66].
   - Add manual "mark as paid" for cash or parent payments.
3. **Messaging scoped like RentRedi** (all, property, unit/room, person) [S27], with a per-house group thread like TurboTenant's [S22]. Add a message log with delivered/read state (DoorLoop, PropertyMe) [S49][S66] and **true scheduling** such as Arthur's recurring reminders [S77]. Examples of scheduled messages: bin day, rent due, meter reading, end-of-year move-out checklist.
4. **Configurable reminder rules** (RentRedi [S28]), but with caps or quiet hours to avoid daily nagging [S85]. TurboTenant's reminders cannot be customised [S20], which is a weakness to beat.
5. **Utilities as split charges with the bill attached** (RentRedi [S30]; TurboTenant [S19]).
6. **A parent or guarantor payer role** (Rent Manager [S58]).
7. **Rent schedules aligned to the academic calendar and grant or loan dates** (Arthur's student-finance alignment [S77]): semester instalments, pre-leasing for next year (AppFolio [S7]).
8. **Tenant-completed move-in inspections without an app install** (PropertyMe [S66]). Useful for deposit disputes.
9. **Optional AI layer.** An MCP or LLM concierge that answers "who hasn't paid in Rathmines house?" and drafts or sends WhatsApp messages after confirmation (Hemlane MCP [S47]; DoorLoop Receptionist [S51]).

**Avoid**
1. Charging tenants convenience fees for ordinary bank transfers [S91]. Irish transfers are free to tenants [I].
2. Holding funds, or onboarding that freezes landlords for days or weeks (TurboTenant, Baselane, Buildium, DoorLoop complaints) [S86][S87][S89][S88]. Reading bank data instead of moving money avoids most of this [I].
3. US-only features that add no value in Ireland: credit-bureau rent reporting, TransUnion screening, Schedule E, state leases, renters-insurance upsells [I].
4. Opaque upsells and price rises [S86][S88]. Publish simple pricing.
5. Copying US automatic late fees before checking Irish law (open question).

**Gaps to exploit**
1. **WhatsApp-native tenant communications and scheduled reminders.** No reviewed platform offers this [S20][S49][S51][S53][S66][S76].
2. **Ireland and EUR support for DIY landlords.** No reviewed DIY platform supports Irish rails or BOI. Innago is explicitly US-only [S41]. Landlord Studio's US and UK sites do not mention Ireland [S60][S61]. UK tools (Arthur, Hammock) are UK-only on their pages [S77][S79].
3. **Joint-lease share tracking in a student context.** It only arrived at TurboTenant in Oct 2026 and is web-only [S19]. Elsewhere it is enterprise-gated (AppFolio Plus) or quote-based (Rent Manager) [S7][S57].
4. **Utility bill splitting tied to real bills and meter readings.** Only manual charge splitting exists [S30].
5. **Academic-year lifecycle:** pre-letting for next September, summer vacancy, re-letting rooms individually mid-lease [I].

---

## 10. Open questions (for the fact-checker and the final report)
1. **Avail, Zillow Rental Manager and Apartments.com Rental Manager** current features and prices: not verified (domains blocked to the fetcher). Check from another network, especially Zillow's and Apartments.com's roommate rent-splitting and any 2025–26 listing fees.
2. **Date of TurboTenant's TenantCloud acquisition.** The help article gives no date, only "Updated over a month ago" [S16]. Also check the Rentler deal [S17].
3. **When DoorLoop changed** from tiered plans to per-unit One/Connect/Multiply ("DoorLoop 2.0") [S48].
4. **Does TurboTenant's split charge give the landlord a joint (lease-level) arrears view,** and how does it interact with joint-and-several liability? Help article [S19] is silent.
5. **Can any Plaid-based DIY tool (Landlord Studio UK, DoorLoop, Hemlane) connect a Bank of Ireland (ROI) personal or business account in production?** Plaid Link lists `IE` [S84], but those vendors present as US or UK only.
6. **WhatsApp per-message rates for Irish (+353) recipients** in utility and marketing categories after the 1 Oct 2026 changes, and template-approval rules for rent reminders [S83].
7. **Irish legal limits on automated late fees, rent reminders and deposits.** citizensinformation.ie was blocked to this fetcher. Another agent should cover rtb.ie and citizensinformation.ie.
8. **Exact per-plan inclusion** of messaging, inspections and API features where vendor tables lost their checkmarks (Buildium, TenantCloud/TurboTenant, Rentec, Landlord Studio) [S1][S10][S13][S43][S60].
9. **Whether Buildium's EU sign-up pages** (`/buy-now-eu/`, `/guided-tour-eu/`) mean any EU payment support [S94].
10. **Whether Re-Leased's "UK & Ireland" team and EUR billing** reach residential student lets, or are commercial-only [S74].

---

## 11. Sources (all fetched 5 Dec 2026 unless noted; article dates in brackets where shown)

- [S1] Buildium pricing — https://www.buildium.com/pricing/
- [S2] Buildium AI / Lumina — https://www.buildium.com/features/ai-property-management-software/
- [S3] Buildium Resident Center — https://www.buildium.com/features/resident-center/
- [S4] Buildium student housing — https://www.buildium.com/portfolios/student-housing-software/
- [S5] Buildium online rent payments — https://www.buildium.com/features/online-rent-payments/
- [S6] AppFolio pricing — https://www.appfolio.com/pricing
- [S7] AppFolio student housing — https://www.appfolio.com/markets/student-housing
- [S8] AppFolio resident experience — https://www.appfolio.com/resident-experience
- [S9] AppFolio AI (Realm-X) — https://www.appfolio.com/ai
- [S10] TenantCloud pricing (sign-up links to rental.turbotenant.com) — https://www.tenantcloud.com/pricing
- [S11] TenantCloud help, "Get to know TurboTenant Business" — https://support.tenantcloud.com/en/articles/18322001-get-to-know-turbotenant-business
- [S12] TenantCloud help, Communication collection — https://support.tenantcloud.com/en/collections/14481355-communication
- [S13] TurboTenant pricing — https://www.turbotenant.com/pricing/
- [S14] TurboTenant homepage — https://www.turbotenant.com/
- [S15] TurboTenant press (Azibo acquisition, 6 May 2025) — https://www.turbotenant.com/press/
- [S16] TurboTenant help, "Transitioning to TurboTenant… TenantCloud Landlords" — https://support.turbotenant.com/en/articles/16099880-transitioning-to-turbotenant-important-information-for-tenantcloud-landlords
- [S17] TurboTenant help, Transitioning collection (TenantCloud, Rentler, Azibo) — https://support.turbotenant.com/en/collections/19769075-transitioning-to-turbotenant
- [S18] TurboTenant rent collection — https://www.turbotenant.com/collect-rent-payments-online/
- [S19] TurboTenant help, Split a charge [26 Oct 2026] — https://support.turbotenant.com/en/articles/17076628-how-to-split-a-charge-between-tenants
- [S20] TurboTenant help, Rent payment reminders [14 Oct 2026] — https://support.turbotenant.com/en/articles/7915112-how-do-rent-payment-reminders-work
- [S21] TurboTenant messaging page — https://www.turbotenant.com/messages/
- [S22] TurboTenant help, Group chat [20 Oct 2026] — https://support.turbotenant.com/en/articles/11500466-how-to-create-a-group-chat-in-turbotenant
- [S23] TurboTenant help, Check-ins [15 Sep 2026] — https://support.turbotenant.com/en/articles/4470016-touch-base-with-your-tenants-automatically-with-check-ins
- [S24] TurboTenant help, Rent Collection collection — https://support.turbotenant.com/en/collections/2766673-rent-collection
- [S25] TurboTenant help, Messaging collection — https://support.turbotenant.com/en/collections/12826872-messaging
- [S26] RentRedi pricing [page dated 2 Dec 2026] — https://www.rentredi.com/pricing
- [S27] RentRedi help, Send a notification [12 Mar 2025] — https://help.rentredi.com/en/articles/3219304-how-to-send-a-notification-to-tenants
- [S28] RentRedi help, Automatic rent reminders [19 Aug 2026] — https://help.rentredi.com/en/articles/6140260-automatic-rent-reminders
- [S29] RentRedi help, Charges for roommates (joint and separate) [24 Jun 2025] — https://help.rentredi.com/en/articles/9615565-creating-charges-for-roommates-joint-and-separate
- [S30] RentRedi help, Utilities [27 May 2026] — https://help.rentredi.com/en/articles/3879219-how-to-automatically-collect-for-utilities
- [S31] RentRedi help, Creating Charges collection — https://help.rentredi.com/en/collections/19734309-creating-charges
- [S32] RentRedi help, Fees & payment settings — https://help.rentredi.com/en/collections/19734297-fees-payment-settings
- [S33] RentRedi help, Properties & Units ("rent by room") — https://help.rentredi.com/en/collections/19731889-properties-units
- [S34] RentRedi help, Link multiple tenants [5 Jun 2025] — https://help.rentredi.com/en/articles/3787794-link-multiple-tenants-to-a-unit
- [S35] RentRedi reminders and communication page — https://rentredi.com/send-reminders-update-automatically
- [S36] Baselane pricing — https://www.baselane.com/pricing
- [S37] Baselane rent collection — https://www.baselane.com/rent-collection
- [S38] Stessa pricing (banking rates "effective as of 09/17/2026") — https://www.stessa.com/pricing/
- [S39] Stessa rent collection — https://www.stessa.com/rent-collection/
- [S40] Innago pricing — https://innago.com/pricing/
- [S41] Innago FAQ — https://innago.com/faq/
- [S42] Innago tenant communication — https://innago.com/tenant-communication/
- [S43] Rentec Direct pricing — https://www.rentecdirect.com/pricing
- [S44] Hemlane pricing — https://www.hemlane.com/pricing/
- [S45] Hemlane homepage (Plaid) — https://www.hemlane.com/
- [S46] Hemlane rent-by-room — https://www.hemlane.com/property-types/rent-by-room/
- [S47] Hemlane MCP — https://www.hemlane.com/features/mcp/
- [S48] DoorLoop pricing — https://www.doorloop.com/pricing
- [S49] DoorLoop communication tools — https://www.doorloop.com/features/communication-tools
- [S50] DoorLoop bank sync — https://www.doorloop.com/features/bank-sync
- [S51] DoorLoop Receptionist Agent — https://www.doorloop.com/features/receptionist-agent
- [S52] DoorLoop features index — https://www.doorloop.com/features
- [S53] DoorLoop help, Communications & Portals — http://support.doorloop.com/en/collections/19534082-communications-portals
- [S54] Yardi Breeze pricing — https://www.yardibreeze.com/pricing/
- [S55] RentPost pricing — https://www.rentpost.com/pricing
- [S56] RentPost homepage — https://www.rentpost.com/
- [S57] Rent Manager pricing — https://www.rentmanager.com/pricing/
- [S58] Rent Manager student housing — https://www.rentmanager.com/student-housing/
- [S59] ManageCasa pricing — https://managecasa.com/pricing
- [S60] Landlord Studio pricing (US) — https://www.landlordstudio.com/pricing
- [S61] Landlord Studio UK pricing (Plaid Financial Ltd AIS) — https://www.landlordstudio.com/uk/pricing
- [S62] Landlord Studio homepage — https://www.landlordstudio.com/
- [S63] Landlord Studio help, "Why is my bank account not listed?" [13 Sep 2021] — https://help.landlordstudio.com/en/articles/3906775-why-is-my-bank-account-not-listed
- [S64] Landlord Studio help, "How to SMS tenants" [13 Sep 2021] — https://help.landlordstudio.com/en/articles/3906750-how-to-sms-tenants
- [S65] PropertyMe pricing — https://www.propertyme.com.au/pricing
- [S66] PropertyMe features — https://www.propertyme.com.au/features
- [S67] PropertyMe homepage — https://www.propertyme.com.au/
- [S68] Reapit PM (Console) pricing — https://www.console.com.au/pricing/
- [S69] Console homepage ("Reapit PM (formerly Console Cloud)") — https://www.console.com.au/
- [S70] MRI Property Tree (propertytree.com 301 redirect) — https://www.mrisoftware.com/au/products/property-tree/
- [S71] Kolmeo homepage — https://www.kolmeo.com/
- [S72] Kolmeo tenants — https://www.kolmeo.com/tenants
- [S73] :Different — https://www.different.com.au/
- [S74] Re-Leased pricing — https://www.re-leased.com/pricing
- [S75] Re-Leased homepage (US$120M banner; Credia) — https://www.re-leased.com/
- [S76] Arthur Online pricing — https://www.arthuronline.co.uk/pricing/
- [S77] Arthur student housing — https://www.arthuronline.co.uk/solutions/student-housing-management-software
- [S78] Arthur homepage (Aareon) — https://www.arthuronline.co.uk/
- [S79] Hammock — https://www.usehammock.com/
- [S80] PayProp — https://www.payprop.com/
- [S81] Reapit — https://www.reapit.com/
- [S82] MRI Palace NZ (getpalace.com 301 redirect) — https://www.mrisoftware.com/nz/products/palace/
- [S83] Meta, WhatsApp Business Platform pricing (developer docs) — https://developers.facebook.com/docs/whatsapp/pricing/
- [S84] Plaid Link API reference (`country_codes` incl. `IE`) — https://plaid.com/docs/api/link/
- [S85] Trustpilot, RentRedi — https://www.trustpilot.com/review/rentredi.com
- [S86] Trustpilot, TurboTenant — https://www.trustpilot.com/review/turbotenant.com
- [S87] Trustpilot, Baselane — https://www.trustpilot.com/review/baselane.com
- [S88] Trustpilot, DoorLoop — https://www.trustpilot.com/review/doorloop.com
- [S89] Trustpilot, Buildium — https://www.trustpilot.com/review/buildium.com
- [S90] Trustpilot, Landlord Studio — https://www.trustpilot.com/review/landlordstudio.com
- [S91] Trustpilot, AppFolio — https://www.trustpilot.com/review/appfolio.com
- [S92] Trustpilot, Innago — https://www.trustpilot.com/review/innago.com
- [S93] TenantCloud homepage — https://www.tenantcloud.com/
- [S94] Buildium page sitemap (EU sign-up URLs) — https://www.buildium.com/page-sitemap.xml
- [S95] Landlord Studio help, Email and SMS collection — https://help.landlordstudio.com/en/collections/3133104-email-and-sms
- [S96] RentRedi help, Payments collection (incl. "Send Money": refund security deposits) — https://help.rentredi.com/en/collections/19734296-payments
- [S97] Buildium accounting and payments ("Retail Cash Payments, powered by PayNearMe") — https://www.buildium.com/features/accounting-and-payments/
- [S98] TenantCloud help, Landlord collection ("Online Payments Powered By Stripe", "Reconciliation", "Communication") — https://support.tenantcloud.com/en/collections/14417449-landlord

Domains not fetchable in this pass: avail.co, support.avail.co, zillow.com, zillow.zendesk.com, apartments.com, cozy.co, citizensinformation.ie, support.propertyme.com, singlekey.com, help.buildium.com (JS shell).
