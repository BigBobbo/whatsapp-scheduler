# B3 - Messaging tenants: WhatsApp Business Platform and alternatives (Ireland, checked 5 Dec 2026)

Scope: how a landlord SaaS for Irish student lets can message tenants one-to-one and per house, including scheduled or recurring reminders (rent due or overdue, bin day, meter readings, inspections). Covers the WhatsApp Business Platform (Cloud API), BSPs, unofficial automation, the free WhatsApp Business app, SMS, email, push, RCS, Telegram, Apple Messages for Business, Messenger and Viber, plus Irish and EU compliance, and what landlord software already offers.

Evidence labels used throughout:
- **[P]** confirmed on a primary source (Meta/WhatsApp docs, legislation, regulator, vendor's own pricing page), fetched 4-5 Dec 2026 unless a date is given.
- **[S]** secondary source (blog, reseller, news); treat as indicative.
- **[V]** vendor marketing claim.
- **[I]** my own inference or calculation.

Method note: about 120 web searches and page fetches were run. The shared web-search budget ran out near the end, so a few items (Messenger tags, Viber, Apple Messages for Business proactive messages, Esendex and Vodafone Ireland bulk-SMS prices, a WhatsApp-only adoption figure for Irish 18-24s) were checked only partly or not at all. They are flagged in section 12. Prices exclude VAT unless stated.

---

## 1. Summary

1. **WhatsApp works for this product, but only through the official Business Platform (Cloud API).** At Meta list price, a rent or bin-day reminder to an Irish (+353) number costs **€0.0142 (US$0.0171) per delivered utility template**. A marketing template costs **€0.049 (US$0.0592)**. Ireland is billed in Meta's "Rest of Western Europe" band. [P for the band and per-message model; Meta's rate-card file was not opened, so the rate is S, consistent across 5 secondary sources]
2. **The 1 October 2026 pricing change matters for this product.** Utility templates sent inside an open 24-hour customer-service window were free from 1 Jul 2025 to 30 Sep 2026. They are now **charged**. Free-form "service" replies are free only up to **1,000 per business phone number per month**, then charged at the utility rate. [P] In practice every reminder the app sends will be billed. At this price that is still small: about **€5.70/month for 50 tenants x 8 messages**. [I]
3. **WhatsApp has no native scheduling.** Every recurring reminder must come from the app's own scheduler (cron or queue). The only exceptions are Twilio's Message Scheduling (15 min to 35 days ahead, through a Messaging Service) and paid "business broadcasts" in the WhatsApp Business app. [P]
4. **Posting into WhatsApp groups is effectively not available to a startup.** The Groups API is limited to businesses with an **Official Business Account (blue tick)**, caps groups at **8 participants**, is invite-link only, doesn't support interactive buttons, and bills **per delivered participant**. [P] A per-house notice should therefore be **fanned out as 1:1 messages**. That costs the same, keeps tenants' numbers private, and keeps the buttons. [I]
5. **There are two viable SaaS models.**
   - **(A) One platform number** under the SaaS brand. This is the fastest route, and only the founder's company needs Meta Business Verification.
   - **(B) Become a Meta Tech Provider** and onboard each landlord's own number with **Embedded Signup**. This needs Business Verification, App Review with two screen-recorded videos, and Advanced access. Onboarding is capped at **10 new accounts per rolling 7 days**, rising to 200 after verification. Each landlord must add their own payment card to Meta. Under **Coexistence**, a landlord can keep using the WhatsApp Business app on the same number. [P]

   Model A first, with B later, is the pragmatic path. [I]
6. **The founder's current Selenium / WhatsApp Web approach can't be used for a commercial product.** Unofficial clients violate WhatsApp's Terms. Accounts can be temporarily or permanently banned. Since 7 Dec 2019 WhatsApp says it takes legal action against unauthorised bulk or automated messaging, even on off-platform evidence. [P]
7. **SMS is the fallback, not the primary channel.** It costs about **€0.042-€0.05 per 160-character segment** through EU aggregators and **US$0.0779** through Twilio, roughly 3-5x WhatsApp utility. [P] Alphanumeric sender IDs must be registered with **ComReg's SMS Sender ID Registry**. Registration is free and sole traders are eligible. Unregistered IDs have been relabelled **"Likely Scam"** since 3 Jul 2025, and blocking is deferred with no date as of 3 Dec 2026. [P] Twilio doesn't support Irish domestic long codes, so SMS through Twilio is in practice one-way. [P]
8. **Reach.** WhatsApp is the most-used social or messaging network in Ireland. **81%** of online adults use it for any purpose (Reuters Institute DNR 2026, Ireland, n≈2,053). **99% of female and 91% of male internet users aged 16-29** use instant messaging (CSO, Dec 2025). [P] No WhatsApp-only figure for 18-24s was found.
9. **Compliance.**
   - **ePrivacy:** rent, bin and inspection reminders are service messages, not direct marketing, so S.I. 336/2011 Reg. 13 consent doesn't apply. But Reg. 13(7) makes it an offence to put marketing inside a non-marketing SMS without consent, and each message counts as a separate offence. [P]
   - **WhatsApp opt-in:** WhatsApp separately requires opt-in that names the business. [P]
   - **Debt collection:** WhatsApp's policy lists "debt collection" among prohibited services, so arrears messages must stay factual payment reminders. [P/I]
   - **New since 1 Mar 2026:** statutory RTA notices can be served "by electronic means to an email address ... or other electronic contact point", provided the system keeps a record of sending (RTA 2004 s.6(1)(ca)). [P] Whether WhatsApp counts as such a contact point needs legal advice. [I]
10. **Competitors.** Mainstream landlord and student-housing tools I sampled (Buildium, Arthur Online, DoorLoop, StarRez, Landlord Studio, Re-Leased, Hammock) offer email, SMS, portal or in-app messaging and automated rent reminders. **None advertised WhatsApp.** [P for each page; the "none" conclusion holds only for this sample] A WhatsApp-first tenant channel with action buttons ("I've paid", "Report a problem") linked to bank reconciliation is a clear gap. [I]
11. **Recommended mix and cost.** WhatsApp utility templates as the primary channel, the in-app inbox plus email as the record, SMS fallback only for failed or urgent messages, and optional web push. Variable cost is about **€8/month** for the 50-tenant case (about €0.15 per tenant per month) with direct Cloud API, or about €9-10 through Twilio. [I]

---

## 2. WhatsApp Business Platform (Cloud API): profile, Dec 2026

### 2.1 Building blocks

| Item | Current state | Label |
|---|---|---|
| Products | WhatsApp Business **app** (free, manual, on a phone) and the WhatsApp Business **Platform** (Cloud API, hosted by Meta). Coexistence lets one number use both. | P |
| Governing terms | "Meta Terms for WhatsApp Business Platform" (old URL whatsapp.com/legal/business-solution-terms now redirects there), last modified **23 Sep 2026**. Contracting entity for businesses outside US/Canada: **Meta Platforms Ireland Limited** (s.1.2). | P |
| Messaging policy | WhatsApp Business Messaging Policy (now merged with the Commerce Policy), last updated **23 Sep 2026**. | P |
| Business portfolio | Needed for every WABA. In Embedded Signup the customer selects or creates one and owns the assets. The partner cannot restrict the customer's access. | P |
| Payment method | Required for paid messages. Tech Provider clients add their own card. Solution Partners can extend a credit line. Businesses with no payment method by 30 Sep 2026 get service messages only within the free tier. | P |

### 2.2 Onboarding and eligibility (relevant to sole-trader landlords)

- **Business Verification is not needed to start.** Unverified portfolios can send business-initiated messages to **250 unique users per rolling 24 h** (portfolio-level), register **2 phone numbers**, and hold **250 templates per WABA**. Verification, or partner verification, or 2,000 high-quality deliveries in 30 days, unlocks **2,000/24h**. After that, limits scale automatically to 10K, 100K and unlimited when quality is high and at least half the current limit was used in the last 7 days. Verified portfolios get 20 numbers and 6,000 templates. [P: messaging-limits, phone-numbers and templates pages]
  - Implication [I]: a typical landlord (10-60 tenants) never needs verification. The SaaS's own platform number does, because rent-day traffic is concentrated.
- **Documents for Irish Business Verification** (secondary list from WATI, updated 16 Jun 2026): CRO ("An Oifig um Chlárú Cuideachtaí"), business bank statement, business tax certificate, certificate of incorporation, certificate of registration, utility bill. Meta's step-by-step also asks for a working HTTPS website. [S] **Whether an individual landlord with no company or business-name registration passes is unconfirmed** (see section 12).
- **Display name** [P]
  - Reviewed against Meta's display-name guidelines when the business moves to a higher messaging limit, and again after any change.
  - Up to **10 changes per 30 days**. After approval the number must be re-registered within 14 days.
  - If rejected, the status is `DECLINED`; you can edit or appeal.
- **Phone number** [P]
  - Must be owned, have a country and area code (no short codes), and be able to receive SMS or a voice call.
  - Landlines and VoIP are allowed but must accept the registration call. A number in use on consumer WhatsApp must be deleted there first.
  - Two-step verification PIN is required. Default throughput is **80 messages/s per number**, up to 1,000 automatically. Coexistence numbers are fixed at 20 messages/s.
- **Official Business Account (blue tick)** [P]: at least 30 days on the platform, Business Verification passed, 2FA, approved display name, policy compliance. A denied request can be resubmitted after 30 days. Secondary sources add a "notability" test (press coverage etc.) that the current Meta page doesn't mention. [S]

### 2.3 SaaS models: platform number vs each landlord's own number

| Model | How it works | Requirements | Pros | Cons | Label |
|---|---|---|---|---|---|
| **A. Platform number** | SaaS owns one WABA and number (display name = SaaS brand). Templates name the landlord in the body, e.g. "Reminder from {{landlord}}...". Opt-in names the SaaS. | Founder's company: Meta portfolio, Business Verification for higher limits, payment method. App Review is probably not needed when messaging only from its own WABA [I, not verified]. | Fastest. One set of templates and webhooks. The 1,000 free service replies per month are shared across all landlords on the number. | All landlords share one quality rating and messaging limit, so one bad landlord can hurt everyone. Tenants see the SaaS brand, not the landlord. Terms don't expressly cover "one business messaging on behalf of many". s.4.1(c) bans reselling or renting the platform and s.4.1(g) bans impersonation. | P (terms text), I (assessment) |
| **B. Tech Provider + Embedded Signup** | Each landlord clicks "Login with Facebook", creates or chooses a portfolio and WABA, verifies their number. SaaS gets a business token and subscribes webhooks. | Founder: Meta app, **Business Verification before App Review**, App Review with **2 videos** (send a message; create a template), **Advanced access** to `whatsapp_business_messaging` and `whatsapp_business_management`. Onboarding limit **10 new accounts per 7 days**, **200** after BV, App Review and Access Verification. Each landlord adds their own payment method. Embedded Signup **v2/v3 deprecated 15 Oct 2026**; use v4. | Landlord's own brand and number. Risk isolated per landlord. Meta bills landlords directly, so the SaaS doesn't front message costs. Coexistence: landlord keeps the WhatsApp Business app on the same number (chat history syncs up to 180 days). | Onboarding friction: Facebook login, Meta portfolio, credit card. More engineering. Coexistence disables the landlord's broadcast lists and caps throughput at 20 messages/s. | P |
| **C. Through a BSP's ISV program** (e.g. Twilio Tech Provider Program, 360dialog Partner Platform) | As B, but the BSP's APIs and console sit in between. | Twilio: Meta app approval plus a Twilio "Partner Solution" link, **typically 3-4 weeks**. One Twilio subaccount per customer. | Unified SMS, WhatsApp and RCS, with fallback and scheduling, in one API. | BSP fees. 360dialog Partner Platform starts at €250/month. | P (Twilio docs), P (360dialog pricing) |

Solution Partner (BSP) status is "a lengthy process" and gives a credit line plus partner-led business verification. Partner-led verification is only for Select and Premier Solution Partners, not Tech Providers. Not realistic for a startup. [P]

### 2.4 Message templates, categories and approval

- Outside the 24-hour customer-service window, **only approved templates** can be sent. The categories are **Marketing, Utility and Authentication**. [P]
- **Utility**
  - Must be non-promotional, and either specific to or requested by the user (account, order, service, transaction) or essential to the user.
  - Meta's own examples include **"payment reminders"** under account alerts, e.g. "Reminder: Your monthly payment for {{service}} will be billed on {{date}}". [P]
  - Rent-due and overdue reminders fit this pattern. Bin-day, meter-reading and inspection notices are tenancy service updates and probably fit too, but expect to test. [I]
- **Mixed or unclear content is classified as Marketing**, e.g. an update with a promo, or a template containing only "{{1}}". Since 9 Apr 2025, a utility submission judged to be marketing is approved as Marketing. [P]
- **Reclassification and enforcement** [P]
  - Approved utility templates can be moved to Marketing on **1 day's notice**, or instantly after a misuse warning (from 16 Apr 2025).
  - Escalation: warning, then utility rate-limit (at least 7 days), then template restriction (7 or 30 days), then portfolio restriction (30 days). You have 60 days to appeal.
- **Review time**: "up to 24 hours", machine-learning assisted. Common rejections are parameter formatting, policy breaches (e.g. asking for full card or account numbers), length, and duplicates. [P]
- **Components** [P]
  - Optional header: text up to 60 characters, image, video, or **document (PDF)**. Body up to 1,024 characters.
  - Up to **10 buttons**: up to 10 quick-reply buttons (label up to 25 characters); up to **2 URL buttons**, each with 1 dynamic suffix, e.g. a pay-link token; 1 phone button; 1 copy-code button.
  - Limits: 100 template creations per hour per WABA; 250 templates per WABA if unverified, 6,000 if verified.
- **Interactive session messages** (inside the window) [P]: reply buttons (max **3**, labels up to 20 characters) and list messages (max **10 rows**, titles up to 24 characters). The header can be a document or image.

### 2.5 The 24-hour customer-service window and opt-in

- **Window** [P]
  - A user message or call opens a 24-hour window, and every further user message resets it.
  - Free-form ("non-template") messages are allowed only while the window is open.
  - From **1 Oct 2026**, non-template "service" messages are free up to **1,000 per business phone number per month** (resets monthly, no rollover), then charged at the utility rate.
- **Free entry point (FEP)** [P]: opens only when a user messages from a click-to-WhatsApp ad (Android or iOS) and the business replies within the window. It lasts up to 7 days, so it's irrelevant here.
- **Opt-in** [P]
  - Policy: you may contact people only if they gave you their number or username **and** opted in to "receive subsequent messages or calls from you". The method is up to you but must comply with law.
  - Developer docs add that the opt-in must "clearly state that a person is opting in to receive communication from the business" and **name the business**.
  - Opt-outs (on or off WhatsApp) must be honoured. Best practice is opt-in per message category.

### 2.6 Pricing for Ireland (per delivered message; recipient +353)

Meta has charged **per delivered message since 1 Jul 2025** (conversation pricing is deprecated). Price depends on the category and the recipient's country code. Ireland (+353) sits in **"Rest of Western Europe"**, with AT, BE, DK, FI, NO, PT, SE and CH. [P]

| Category | EUR list rate | USD list rate | Notes |
|---|---|---|---|
| Marketing template | **€0.0490** | **$0.0592** | No volume tiers. Per-user marketing frequency caps apply (error 131049). |
| Utility template | **€0.0142** | **$0.0171** | Volume tiers apply, but irrelevant at landlord scale. **Charged even inside an open window since 1 Oct 2026.** |
| Authentication template | €0.0142 | $0.0171 | Not needed for this use case. |
| Service (free-form reply in window) | Free for the first 1,000 per number per month, then **€0.0142** | Free for the first 1,000, then $0.0171 | Service messages were free 1 Nov 2024 to 30 Sep 2026. |
| Meta Business Agent (Meta's AI replies) | $2.00 per 1M tokens (about 4-5 US cents per message per Meta's estimate) | | Added Jul/Aug 2026. Optional. |

- **Sources for the rates.** EUR figures come from Keaz (cites Meta's EUR list-rate card effective 1 Oct 2026; page stamped 18 Nov 2026) and Whapier (EUR card effective 1 Jul 2026). USD figures come from Formbeep (USD card effective 1 Oct 2026; updated 3 Dec 2026), Gupshup's Oct 2025 rate card, and Gallabox. Gallabox's $0.0681/$0.0197 is exactly the base rate plus 15%, i.e. it includes Gallabox's markup. [S] Infobip's own all-in Ireland price, €0.019994 utility and €0.0704 marketing, is consistent with Meta €0.0142/€0.049 plus Infobip's margin. [P]
- **I couldn't open Meta's rate-card file itself.** The rates are consistent across 5+ independent sources, so confidence is medium-high.
- **Nearby markets for comparison** (EUR, Jul 2026 card) [S]: UK €0.0526 marketing / €0.0182 utility; Germany €0.1131 / €0.0456; Netherlands €0.1323 / €0.0414; France €0.0712 / €0.0248; Spain €0.0585 / €0.0166.
- **International students** are billed at **their own country-code rate**. Meta currently doesn't deliver marketing templates to US numbers at all. [P]
- **Billing currency** [P]: EUR is available (alongside USD, GBP, AUD, INR, IDR, plus MXN, AED etc. added in 2026). Currency is chosen at account creation; currency-migration APIs exist.
- **Change calendar** [P]
  - Rate changes happen only on 1 Jan, 1 Apr, 1 Jul or 1 Oct. Notice is 1 month for rate cards and 6 months for model changes.
  - **1 Jan 2027 announced changes:** USD rates fall for India and Indonesia; INR and IDR cards change; Colombia rises. [P]
  - Formbeep says the Rest of Western Europe USD rates are unchanged on 1 Jan 2027. [S] The EUR card effective 1 Jan 2027 was not checked (see section 12).

### 2.7 Limits, quality, enforcement

- **Messaging limits** count unique users reached **outside** a service window in a moving 24 h, at **portfolio level**, shared across all numbers. Tiers are 250, 2K, 10K, 100K and unlimited. The old `messaging_limit_tier` field is deprecated. [P]
  - [I] For model A, rent reminders all fire on the 1st of the month, so plan the ramp-up (verification, then usage-driven scaling) or stagger sends across days.
- **Quality**: automatic scaling needs high-quality messages. Users can block or report; Meta "may limit" volume based on that feedback and escalates restrictions for violations. [P]
- **Per-user marketing caps**: marketing templates may silently fail with error 131049 when a user has had too many marketing messages. Only marketing is affected. [P] One secondary source said the caps aren't active for EEA/UK sender numbers, but the current Meta page doesn't say so. [S, unresolved]

### 2.8 Groups, Communities, Channels, broadcast

| Option | Can the app use it? | Facts |
|---|---|---|
| **Groups API (Cloud API)** | Only with an Official Business Account (blue tick) | Open "to all businesses with an Official Business Account". **Max 8 participants**, up to 10,000 groups per number, 1 Cloud API business per group. **Invite-link only**: tenants must tap to join. Supports text, media and text/media templates. **Not supported**: interactive messages, auth templates, commerce, disappearing or view-once messages, calling, editing or deleting. Not available for Business-app or coexistence numbers. **Billed per delivered participant**; any member's message opens a group service window. From 1 Oct 2026, group utility is charged even in-window and group service draws on the same 1,000 free tier. Group utility is not eligible for volume tiers. [P] Kapso (6 Jun 2026) concludes "most businesses can't use the API yet". [S] |
| **1:1 fan-out to each tenant in a house** | Yes, recommended | Same cost as a group (groups bill per participant). Keeps the interactive buttons. Doesn't expose tenants' numbers to each other, which also suits GDPR data minimisation. [I] |
| **Landlord's ordinary WhatsApp group** (created on the landlord's phone) | Manual only | The app can't post to it officially. Automating it means unofficial tooling (section 4). [I] |
| **Communities / Channels** | Not through the API | Channels are one-to-many and not targeted per house, and they are listed as **not supported on Cloud API** in the coexistence feature table. [P] Communities are an app feature. [I] |
| **Broadcast lists (Business app)** | Manual | See section 5. Disabled once a number is onboarded to coexistence. [P] |

### 2.9 Media, documents, interactivity, webhooks, scheduling

- **Media** [P]: PDF and other documents up to **100 MB** (TXT, XLS(X), DOC(X), PPT(X), PDF); images up to 5 MB; video and audio up to 16 MB. Uploaded media IDs last 30 days.
  - [I] This is suitable for receipts, statements, lease PDFs and inspection reports.
- **Interactive** [P]: reply buttons, lists and template quick-reply buttons. Example: "I've paid" fires a webhook → the app checks the bank feed or asks for proof. "Report a problem" opens a maintenance ticket. URL buttons with a per-tenant suffix work as pay links.
  - Checkout or in-WhatsApp payment templates are documented for India only. [P]
- **Status webhooks** [P]: `sent`, `delivered`, `read`, `failed` (with an errors array), `played`. The status webhook includes `pricing.type` (regular / free_customer_service / free_entry_point / free_group_customer_service), `pricing.category` and, for free service, `subtype` (free_tier / paid_exempt).
  - [I] These drive SMS fallback and audit logs.
- **Scheduling** [P]: Cloud API has no scheduling, so the app needs its own job scheduler. Twilio's Messaging Service can schedule WhatsApp, SMS and RCS **15 min to 35 days** ahead, needs pre-approved templates, and doesn't cancel when a user opts out. Twilio's "Engagement Suite" (link shortening, click tracking, scheduling) costs **US$0.015 per outbound message, first 1,000 per month free** (Twilio Ireland pricing page).

### 2.10 2025-2026 policy and product changes to track

| Date | Change | Relevance | Label |
|---|---|---|---|
| 1 Jul 2025 | Per-message pricing replaced conversation pricing. In-window utility made free (until 30 Sep 2026). | Cost model | P |
| 15 Oct 2025 (new) / **15 Jan 2026** (existing users) | **General-purpose AI chatbots banned.** AI providers are prohibited when AI is the "primary (rather than incidental or ancillary) functionality" (Terms s.4.7). Business-specific bots (e.g. a maintenance-triage assistant) remain allowed. Platform Data may not train AI models, but private fine-tuning is allowed. | Keep any AI assistant task-specific, with human escalation paths (policy requires "prompt, clear, direct escalation paths" for automated replies). | P (terms text), S (dates: TechCrunch 18 Oct 2025) |
| Early Apr 2026 | **Business-scoped user IDs (BSUIDs)** appear in all webhooks (`user_id`). | Store BSUID next to the phone number. | P |
| 29 Jun 2026 | Businesses can reserve **usernames**. Users adopt usernames gradually during 2026. | | P |
| Jul 2026 | API sends to BSUID supported. A user with a username may have their phone number withheld from webhooks, unless the business messaged or called them in the last 30 days or they are in the contact book. | The app identifies tenants by phone, so it must handle number-less webhooks. | P |
| 1 Jul 2026 | New "Meta Business Agent" category ($2 per 1M tokens). 16 billing currencies. UK, Italy and Spain marketing rates up. | | P |
| 15 Oct 2026 | Embedded Signup v2/v3 deprecated, so build on v4. | Model B engineering | P |
| **1 Oct 2026** | **Service messages charged after 1,000 free per number per month. In-window utility charged.** 40 rates updated. Marketing max-price feature. | Main cost driver | P |
| 23 Sep 2026 | Messaging Policy and Platform Terms updated. | Re-read before launch | P |
| 1 Jan 2027 | Rate-card changes for India, Indonesia and Colombia. | No announced change for Rest of Western Europe USD | P / S |
| 2025-26 | WhatsApp testing **monthly broadcast caps** for individuals and businesses (TechCrunch 18 Mar 2025, e.g. 30 per month in the test). WhatsApp FAQ: "People in some countries might see a monthly broadcast limit" (rolling out gradually). | Manual Business-app broadcasting isn't a scalable plan | S / P |

---

## 3. BSPs and inbox tools: fees and fit for a small multi-tenant SaaS

All BSPs below pass Meta's per-message fee on (at cost unless noted) and add their own fee.

| Provider | Model / fees (as published) | Ireland notes | Fit for this SaaS | Label |
|---|---|---|---|---|
| **Meta Cloud API direct** | No platform fee. Meta list rates only. | €0.0142 utility / €0.049 marketing | Cheapest. You build the scheduler, fallback and template management. Tech Provider status is needed for model B. | P |
| **Twilio** | **US$0.005 per message, inbound or outbound**, plus Meta fee. US$0.001 per failed message. No monthly fee. Scheduling via Engagement Suite (US$0.015 per message after the first 1,000 per month free). Tech Provider Program for ISVs (Embedded Signup, subaccounts, about 3-4 weeks). | Utility to IE ≈ $0.0171 + $0.005 = **$0.0221**. SMS to IE $0.0779. RCS IE basic $0.0779 / single $0.1792. | **Best developer fit for a small team**: one API for WhatsApp, SMS and RCS with fallback and scheduling. Adds about 30% to the WhatsApp unit cost. | P |
| **360dialog** | **€49 per number per month (Regular)**, €99 (Premium), €500 (Scale), Meta fees with "no markup". **Partner Platform** (for ISVs): Starter **€250/month** (5 regular channels; €49 per channel quoted), Growth €500, Premium €1,000. | | Good for model A (one number). Per-number fees make model B expensive below about 5-10 landlords. | P / V ("no markup") |
| **Infobip** | All-in per-message prices, no separate fee shown. Pay-as-you-go or sales. | **Ireland: utility, authentication and "free form" €0.019994; marketing €0.0704** (Cloud) / €0.064 (formerly MM Lite). Page "last updated 4 Dec 2026". | Enterprise-oriented. About 40% above Meta for utility. | P |
| **Vonage** | Platform fee per message "as low as €0.0001" plus Meta fee (search-result snippet; pricing page returned 403). From 1 Oct 2026 in-window outbound no longer free. | | Cheap per-message fee, but not verified. | S |
| **Sinch** | Two charges: Meta plus Sinch's contract-based per-message fee. Sinch's fee applies even to Meta-free messages. | Not public | Sales-led. | S (Sinch support) |
| **Bird (MessageBird)** | **US$0.005 per outbound message (all categories)** plus Meta. Inbound free. Pay-as-you-go; plans need a monthly deposit (Startup $15 … Scale $2,500) with 10-20% off Bird's fee. | Only US example rates shown | Similar to Twilio, less tooling. | P |
| **Gupshup** | Self-serve standard fee US$0.001 per message. **6% markup on Cloud API marketing from 1 Jan 2026** (Gupshup support article). | | India-centric. | S |
| **WATI** | Growth **$59/month** (annual, 3 users), Pro $119, Business $279. Meta charges extra; markup not stated on page. Broadcasts 15k per month on Growth. Extra number $29 per month. | | A team inbox for **one** business, not an embeddable multi-tenant backend. Could be a landlord's stop-gap. | P |
| **respond.io** | Starter **$99/month** (monthly) or $79 (annual), Growth $199/$159, Advanced $349/$279. WhatsApp fees not included. Contact-based caps (MACs). | | Same as WATI: omnichannel inbox, not a backend. | P |
| **Trengo** | Base **€149/month** (monthly) or €119 (annual), Boost €349/€299, Pro €599/€499. WhatsApp broadcasting add-on **€59/month**. Meta fees extra. | | Same. | P |

Bottom line [I]:
- For the SaaS backend, use **direct Cloud API**, which is lowest cost and needed for Tech Provider status anyway.
- Alternatively use **Twilio**, which is the fastest build with SMS fallback, scheduling and ISV tooling. Twilio's $0.005 per message matters little at about 400 messages per landlord per month (about $2).
- 360dialog's per-number subscription is fine for a single platform number. Per-landlord numbers are only worth it once landlords pay for "own-number" branding.
- WATI, respond.io and Trengo are agent inboxes. They don't fit as the engine of a multi-landlord product.

---

## 4. Unofficial automation (Selenium / WhatsApp Web, whatsapp-web.js, Baileys)

- **Terms of Service (EEA, effective 17 Aug 2026; provider WhatsApp Ireland Limited)** prohibit:
  - accessing or using the Services "through automated or other means" in unauthorised ways;
  - creating accounts by automated means;
  - creating "software or APIs that function substantially the same as our Services" for third-party use. [P]
- **WhatsApp FAQ on unofficial apps**: "Using these apps or linking your WhatsApp account to unofficial versions of WhatsApp violates our Terms of Service". Accounts "might also be temporarily or permanently banned", or restricted, including the ability to link devices. [P]
- **WhatsApp FAQ on bulk/automated messaging**: "Our products are not intended for bulk or automated messaging". "Beginning on December 7, 2019, WhatsApp will take legal action" against those engaged in or assisting such abuse, even based only on off-platform evidence such as a company's public statements. [P]
- **The libraries themselves.** whatsapp-web.js README: "WhatsApp does not allow bots or unofficial clients on their platform, so this shouldn't be considered totally safe." Baileys: "not affiliated ... We discourage any stalkerware, bulk or automated messaging usage". [P]
- **Assessment [I]: not viable commercially.**
  - A SaaS that sends on behalf of many landlords through their personal or Business-app sessions would be "assisting" abuse in exactly the way WhatsApp says it pursues.
  - Bans hit the landlord's own number, and with it their whole tenant relationship.
  - There's no SLA. DOM or protocol changes break the scripts. The scripts hold a logged-in session, i.e. cookies or keys for every landlord's account. That is a security and GDPR liability.
  - There are no compliant delivery statuses, and scaling requires many phones or sessions.
- **The founder's personal Selenium script** (weekly reminders through WhatsApp Web with a persistent Chrome profile) is a reasonable personal tool, but it should not be productised. [I]

---

## 5. WhatsApp Business app (free)

- **Broadcast lists** [S + WhatsApp FAQ snippet]: up to **256 contacts per list**. Only recipients who saved the business's number receive them. Replies arrive as 1:1 chats. [P]
  - Lists can be created from labels (Chats > Lists). [P]
  - **Monthly broadcast limits are rolling out "in some countries"**. [P]
  - Broadcast lists become read-only once a number joins Cloud API coexistence. [P]
- **"Business broadcasts"** [P product page + S]
  - Reach customers "even if they haven't saved your contact number".
  - Can be **scheduled** ahead of time.
  - Paid per message at marketing-type rates, only in limited countries, and reviewed by Meta. [S]
  - Irish availability and price not confirmed.
- **Other tools**: greeting and away messages (away messages schedulable), quick replies, labels, catalog, and Meta's Business AI or "Meta Business Agent". [P/S]
  - There's no general "send later" for normal chats. A consumer scheduled-messages feature was reported in beta or rolling out in late 2026, but this is unverified. [S]
- **Fit [I]**: fine for a landlord with 1-2 houses doing it by hand, but no API, no per-tenant personalisation at scale, and no audit trail. Its main relevance is **coexistence**: a landlord already on the Business app can be onboarded to the SaaS without changing number.

---

## 6. Alternatives

### 6.1 SMS to Irish mobiles

| Provider | Price to IE (per 160-char GSM segment) | Notes | Label |
|---|---|---|---|
| **Twilio** | **US$0.0779 outbound**, $0.0075 inbound (current as of Nov 2026) | Alphanumeric sender ID **pre-registration required** (about 2 weeks; no ComReg mention on Twilio page). Dynamic alpha not preserved. **Domestic long codes not supported by Twilio.** International long codes not supported on Meteor (eir) and Three. Short codes not supported. Concatenation supported. Guidance: "send only during the end user's daytime hours". | P |
| **Plivo** | US$0.0664-0.0699 by carrier (Vodafone $0.0687, Three $0.0699, eir $0.0690) | No date shown | P |
| **BudgetSMS** | **€0.050** (all IE operators), €0.052 default; updated 2 Dec 2026 | Alpha senders must be registered (they arrange it for a fee). "Likely Scam" overwrite noted. | P |
| **OVHcloud (IE)** | **€0.042** (143-SMS pack, €6) down to €0.0336 at very high volume; 0.7 credits per SMS for Ireland | No date | P |
| **Messente** | €0.045 pay-as-you-go / €0.028 commitment (page doesn't confirm these are Ireland rates) | | P (rate not country-confirmed) |
| **TextMagic** | US$0.049 generic. **$10/month per number or sender ID** | Ireland-specific rate not shown | P |
| **Infobip / Vonage / Esendex** | Not public to me (403 or not found) | | - |

Segment maths [I]: GSM-7 messages are 160 characters, or 153 per part when concatenated. Unicode (emoji, some accents) cuts this to 70 or 67. A typical reminder with a pay-link is about 1.2-2 segments.

**ComReg SMS Sender ID Registry** (Decision D14/24; page modified 3 Dec 2026) [P]:
- **Who must register.** All organisations using **alphanumeric** sender IDs for A2P SMS to Irish mobiles, either directly or through their SMS provider. Ordinary mobile numbers don't need registering.
- **Status.** Unregistered IDs have been **modified to "Likely Scam" since 3 Jul 2025**. Blocking was scheduled for 3 Oct 2025 but **deferred** (update of 19 Sep 2025). The page still says blocking will start "at a later date". As of 3 Dec 2026, 22,646 sender IDs and 16,716 owners were registered.
- **Rules of Registration v2.0** (27 Feb 2026):
  - **No fee** at present (ComReg may introduce one). First come, first served.
  - **3-11 characters**, at least one letter, not generic (e.g. "SMS", "Verify"), not predominantly numbers.
  - Normally **at most 20 IDs per owner**. Shared sender IDs are allowed only for Participating Aggregators.
  - **Sole traders and partnerships are eligible** with an Irish VAT number, or proof of business or income-tax registration.
- **Implication [I].** Register one platform sender ID, e.g. "RentHub", and name the landlord in the message body. Per-landlord sender IDs mean each landlord registering, or an aggregator doing it for them.

### 6.2 Email (transactional)

| Service | Price | Label |
|---|---|---|
| Amazon SES | **$0.10 per 1,000** (à la carte); attachments $0.12/GB; dedicated IP $24.95/month | P |
| Postmark | Free 100 per month; **Basic $15/month for 10,000**, overage $1.80 per 1,000 | P |
| Resend | Free **3,000 per month (100 per day)**; Pro $20/month for 50,000 | P |
| SendGrid | Pricing page redirected to Twilio; not re-checked | - |

Email has near-universal reach (students also have institutional addresses) and is the natural record for receipts, statements and statutory notices. Open rates are unknown. [I]

### 6.3 Push

- **Web push for a PWA** [P]: iOS/iPadOS **16.4+** support web push only for web apps **added to the Home Screen**. Permission must be requested on a user gesture, using the standard Push/Notifications APIs and service workers. No Apple developer account is needed.
  - Apple planned to disable Home Screen web apps in the EU in iOS 17.4 but **reversed on 1 Mar 2024**. They remain available for WebKit-based web apps. [S: TechCrunch/MacRumors]
- **Ireland OS share (StatCounter, Nov 2026)**: Android 52.77%, iOS 47.22%. This is web-traffic share, not the student population. [P]
- **Native push** (FCM/APNs): no per-message cost, but needs native apps and app-store accounts. [I]

### 6.4 Other channels

| Channel | Irish status | Cost | Fit | Label |
|---|---|---|---|---|
| **RCS Business Messaging** | Twilio lists Ireland as supported "to at least one major carrier" (8 Oct 2026). It needs carrier approval with opt-in evidence, a STOP-handling video and sample messages. **No Irish operator supports RCS on iPhone** (BSG, 23 Sep 2026), so the channel effectively reaches Android only. | Twilio IE: basic $0.0779, single (rich) $0.1792 | Later option, with SMS fallback. | P (Twilio) / S (BSG) |
| **Telegram bot** | Free Bot API. **"Bots can't start conversations with users"**: a user must message the bot or add it to a group first. Limits: about 1 message/s per chat, 20/min in groups, about 30/s bulk. Paid broadcasts cost 0.1 Stars per message over 30/s. Telegram is not among Ireland's top-6 networks in DNR 2026. | €0 | Low reach; optional. | P / I |
| **Apple Messages for Business** | Requires an **Apple-approved Messaging Service Provider (MSP)**. Entry points are customer-initiated (Message-us link, QR, Maps). iPhone only. Proactive "notification" examples exist on Apple's page, but rules and Irish availability are unverified. | MSP pricing not public | Poor fit for reminders. | P / unverified |
| **Facebook Messenger** | 24-hour standard window plus a few message tags (not re-verified in 2026; Meta docs pages didn't render). Messenger isn't separately ranked in DNR 2026; Facebook is used by 61% of Irish online adults, but younger users are moving away (CSO / Irish Times Dec 2025 headline). | No Meta per-message fee (not re-verified) | Weak. | S / I |
| **Viber** | Not researched (search budget). Not among Ireland's top-6 networks. | n/a | Skip. | I |

### 6.5 Adoption in Ireland

- **Reuters Institute Digital News Report 2026, Ireland** (online sample n=2,053): WhatsApp used **for any purpose by 81%**, the top network (Facebook 61%, YouTube 65%, Instagram 53%, TikTok 29%, X 19%). WhatsApp for news: 27% (+4). [P]
- **CSO Household Digital Consumer Behaviour 2025** (published 5 Dec 2025): **99% of female and 91% of male internet users aged 16-29 used instant messaging** (SMS, WhatsApp, Messenger, Instagram, Viber etc.). [P]
- **Mobile**: 5.54m cellular connections, 104% of population, end-2025 (DataReportal, Digital 2026 Ireland). [S]
- **Gap**: no WhatsApp-only 18-24 figure found. Ipsos B&A's tracker last showed 81% WhatsApp account ownership among adults 15+ (Jan 2022). [S]

---

## 7. Compliance (Ireland/EU)

### 7.1 ePrivacy: S.I. 336/2011 (Irish ePrivacy Regulations) [P: irishstatutebook.ie]

- **"Electronic mail"** means "any text, voice, sound or image message including an SMS message sent over a public communications network which can be stored in the network or in the recipient's terminal equipment until it is collected".
  - [I] WhatsApp messages very likely fall within this, since OTT messaging services are electronic communications services under the EECC. Have a lawyer confirm.
- **Reg. 13(1)**: no unsolicited **direct-marketing** communication by electronic mail to a natural person without consent.
- **Reg. 13(11) "soft opt-in"**: allowed only for marketing your own similar products to a customer whose details were obtained in a sale. They must be offered an easy, free opt-out at collection and in every message, and the sale or last marketing contact must be within **12 months**.
- **Reg. 13(7)**: "A person shall not ... send ... an SMS message for a **non-marketing purpose which includes information intended for the purpose of direct marketing** unless" the recipient consented.
  - [I] Never add offers (insurance, broadband, energy switching, "refer a friend") to rent or bin reminders.
- **Penalties.** Each message is a **separate offence** (Reg. 13(13)(b)). The burden of proving consent is on the sender (13(14)). Fines on summary conviction are a class A fine (up to €5,000). On indictment, up to **€250,000 for a company** or **€50,000 for an individual** (13(15)).
- **Service vs marketing.** Rent-due, overdue, inspection, meter-reading and bin reminders are **service/tenancy communications**, not direct marketing, so ePrivacy consent isn't needed. The **WhatsApp opt-in is still mandatory** under Meta policy. [P policy / I classification]

### 7.2 GDPR [I unless noted]

- **Lawful basis**:
  - Art. 6(1)(b) (contract) for tenancy-administration messages: rent schedule, receipts, house notices.
  - Art. 6(1)(c) (legal obligation) for statutory notices.
  - Art. 6(1)(f) (legitimate interests) for operational nudges such as bin day.
  - Consent only for marketing.
  - Make the **channel** a tenant choice (WhatsApp, SMS, email or portal), so nobody is forced onto Meta.
- **Roles**:
  - Landlord = controller; SaaS = processor.
  - In model A, Meta/WhatsApp is the SaaS's **sub-processor**.
  - In model B, the landlord contracts with Meta directly (Meta Terms) and the SaaS is their "Solution Provider".
  - WhatsApp Business Data Processing Terms (updated **22 Aug 2025**): WhatsApp processes Customer Data **as processor**. Meta companies and third parties are authorised sub-processors, which "may be based in ... the EEA or the United States". Transfers run under the **WhatsApp Business Data Transfer Addendum** where WhatsApp Ireland Limited is the contracting entity. [P]
  - Note: the Platform Terms name **Meta Platforms Ireland Limited** as the contracting entity. Reconcile this with counsel. [P/open]
- **Data residency**: Cloud API "local storage" can pin message data at rest to a chosen country (data in use may be processed internationally for up to 60 minutes). Whether an EU region is offered was not confirmed. [P/open]
- **Data minimisation**: 1:1 fan-out avoids exposing housemates' numbers to each other, which a group would do. [I]

### 7.3 Residential Tenancies Act: electronic service of notices (new in 2026) [P: revisedacts.lawreform.ie]

- **RTA 2004 s.6(1)(ca)**, inserted **1 Mar 2026** by the Residential Tenancies (Miscellaneous Provisions) Act 2026 (No. 3 of 2026), s.5, S.I. 67/2026, allows service:
  - "by sending it by electronic means to an email address, fax number or **other electronic contact point used by the person for receiving emails, faxes or other electronic messages**,"
  - "where a record that the notice or other document has been sent is made for the sender by the email system, fax machine or other electronic system used".
- Further amendments came on 14 Sep 2026 (Housing and Residential Tenancies (Miscellaneous Provisions) Act 2026).
- **Implications [I]**:
  - Keep immutable send logs: message IDs, timestamps, delivery and read webhooks.
  - Serve formal notices at least by **email plus the portal**, optionally plus a WhatsApp document message.
  - Whether WhatsApp is a qualifying "electronic contact point", and how signature or form requirements for specific notices (e.g. termination) are met electronically, needs Irish legal advice and RTB guidance.

### 7.4 WhatsApp-specific policy constraints [P]

- Opt-in naming the business. Honour opt-outs on or off WhatsApp.
- No impersonation of another business.
- Don't forward one customer's chat to another.
- "Debt collection" is among prohibited products and services, so keep arrears messages as factual account or payment reminders, not collection-agency style. [I]
- Automated replies are allowed in the 24-hour window but need human escalation paths.
- Anti-discrimination language includes "family status".

### 7.5 Quiet hours

- No Irish statutory quiet hours for SMS or WhatsApp were found. [I/open]
- Twilio's Irish guideline: send "only during the end user's daytime hours unless the message is urgent". [P]
- Suggested default [I]: 09:00-20:00 Europe/Dublin, with no overdue-rent messages on Sundays or late evenings, and an emergency override (e.g. water leak, fire-safety inspection).

---

## 8. What landlord and tenant apps offer for messaging (sample)

| Product (market) | Messaging features found | WhatsApp? | Label |
|---|---|---|---|
| **Buildium** (US) | Resident Center: "Send announcements and SMS messages when email isn't enough". Schedule automated reminders for payments and renewals. Message individual residents in the portal or app. | Not mentioned | P |
| **Arthur Online** (UK) | "Arthur's e-mail, text and in-app notifications". Automated reminders (overdue rent, urgent updates, repairs, welcome). Templates sent individually or in batches. | Not mentioned | P |
| **DoorLoop** (US) | Communication Center: mass email, text, voice call or portal message to all or some tenants. Monthly **communication credits per unit** (5/10/20 by plan; text = 1 credit, call = 2/min; emails and portal free). Automated rent reminders. | Not mentioned | P |
| **StarRez** (student housing, global) | Branded email templates, **bulk SMS** "to all your residents", two-way resident portal, trigger-based email/SMS automation. | Not mentioned | P |
| **Landlord Studio** | Automatic rent reminders and late fees (Pro); tenant app for payments and repairs. Channel not stated. | Not mentioned | P |
| **Re-Leased** (commercial, AU/NZ/UK/US/CA) | Tenant portal and apps, Outlook/Gmail integration, automated arrears credit control. | Not mentioned | P |
| **Hammock** (UK) | Open-banking bank feeds that auto-reconcile rent and notify the **landlord** of late or missing payments. No tenant messaging shown. | No | P |
| **Fixflo** (UK repairs) | Picture-based tenant reporting portal (40+ languages). | Not mentioned | P |

Pattern [I]: email, SMS and portal messaging with automated rent reminders and bulk announcements is table stakes. Message credits bundled per unit (DoorLoop) are a useful pricing precedent. No sampled long-let tool advertised WhatsApp, even though it is the dominant channel for Irish young adults. This sample is not exhaustive; companion files A1 and A3 cover Irish/UK landlord software and student or co-living platforms in depth.

---

## 9. Master comparison table (Irish numbers, Dec 2026)

| Channel | Cost per message to Irish numbers | Setup effort | Reach among Irish students | Scheduling | Group / broadcast | Compliance risk |
|---|---|---|---|---|---|---|
| **WhatsApp Cloud API: utility template** (direct) | **€0.0142** ($0.0171). Replies within 24 h free up to 1,000 per number per month, then €0.0142 | Medium (Meta app, templates, webhooks). High for model B (Tech Provider, App Review, Embedded Signup) | **Very high**: WhatsApp 81% of Irish online adults; instant messaging 91-99% of 16-29s | None native; app scheduler | 1:1 fan-out (recommended). Groups API needs blue tick, 8 participants max | **Low**, provided opt-in is held, content stays utility-only, and quality is maintained |
| WhatsApp marketing template | €0.049 | Same | Same | Same | Same | Medium (consent under ePrivacy, per-user caps) |
| WhatsApp via Twilio | Meta + $0.005 (≈ $0.0221 utility) | Medium-low (good SDKs, ISV program 3-4 weeks) | Same | **Yes** (15 min-35 days; $0.015 per message after the first 1,000 free per month) | Same | Low |
| WhatsApp via 360dialog | Meta at cost + **€49 per number per month** | Medium | Same | App | Same | Low |
| WhatsApp via Infobip | **€0.019994** utility / €0.0704 marketing (all-in) | Medium (sales-led) | Same | Platform feature (not verified) | Same | Low |
| WhatsApp Business app (manual) | Free (business broadcasts paid) | Very low | High | Away messages; paid business broadcasts | Lists of 256 (saved contacts only); monthly caps rolling out | Low if manual. Can't automate. |
| Unofficial WhatsApp Web automation | "Free" | Low to build, high to maintain | High until banned | DIY | Can post to groups | **Very high** (ToS breach, bans, stated legal action, credential custody) |
| **SMS** (registered alphanumeric, one-way) | **€0.042-€0.05** (OVH, BudgetSMS) to **$0.0779** (Twilio) per segment | Low-medium (ComReg registration, free) | Universal on Irish SIMs. Weaker for students on foreign SIMs. | Provider (Twilio) or app | Bulk | Low-medium (Reg. 13(7); "Likely Scam" if unregistered) |
| **Email** | ≈ €0.0001 (SES) or free tiers | Low | Universal | App | Yes | Low (service content) |
| **Web push (PWA)** | €0 | Low-medium | Only tenants who install the PWA (iOS needs Home Screen) and opt in | App | Per device | Low |
| Native app push | €0 | High (native apps) | App installers only | App | Topics | Low |
| RCS (Twilio) | $0.0779 basic / $0.1792 rich | Medium-high (carrier approval) | Android only | Twilio | No | Medium |
| Telegram bot | €0 | Low | Low; user must start the bot | App | Bots can join groups | Low |
| Apple Messages for Business | MSP pricing, not public | High (MSP + Apple) | iPhone users; customer-initiated | n/a | n/a | n/a |
| Messenger | No Meta fee (not re-verified) | Medium | Declining among young people | App | No | Medium |

---

## 10. Recommended channel strategy and cost

### 10.1 Strategy [I]

1. **Build a channel-agnostic notification service.**
   - Per-tenant channel preferences and a consent log (timestamp, wording, channel).
   - Scheduler in Europe/Dublin time with quiet hours.
   - Template library mapped to WhatsApp templates, SMS text and email.
   - Status tracking from webhooks.
2. **Make WhatsApp utility templates the primary channel.** Planned templates:
   - rent due (T-3 days), rent received (receipt PDF), rent overdue (T+2, T+7; factual wording)
   - bin day (to the week's rota tenant, or the whole house)
   - meter-reading request with a reply flow, utility bill split notice
   - inspection or maintenance-visit notice, deposit status
   - Quick-reply buttons: **"I've paid"**, **"Report a problem"**, **"Talk to landlord"**. URL button for a per-tenant pay link.
   - Send 1:1. "House" messages are a fan-out to all tenants on that house's lease or rooms.
3. **Fallback logic.** If WhatsApp shows `failed`, or there's no `delivered` within N hours, for critical messages (rent overdue, access notice, emergencies), send SMS from a **ComReg-registered sender ID**, then email.
4. **Record channel.** Keep an in-app inbox plus email for receipts, statements and formal notices (RTA s.6(1)(ca) record keeping). WhatsApp can carry a copy as a PDF document message.
5. **Optional web push** for PWA users. It's free, and suits nudges like "your housemate uploaded the electricity bill".
6. **Phasing**:
   - **Phase 1 (MVP):** one SaaS-branded number on Cloud API, direct or through Twilio. Get Business Verification early to lift the 250-per-24h cap.
   - **Phase 2:** become a Tech Provider and offer "use your own WhatsApp number" through Embedded Signup v4 with coexistence, as a premium feature.
   - Watch for Groups API eligibility (blue tick) later. It isn't needed for MVP.
7. **Avoid**:
   - unofficial WhatsApp automation;
   - marketing content in service messages;
   - general-purpose AI chat on WhatsApp (keep AI task-specific with human escalation);
   - relying on WhatsApp alone for statutory notices;
   - unregistered SMS sender IDs.

### 10.2 Rough monthly cost: 1 landlord, 10 houses, 50 tenants, about 8 messages per tenant per month = 400 outbound

Assumptions [I]:
- All 400 messages are business-initiated **utility templates** to +353 numbers, which is the worst case since in-window utility is now billable anyway.
- 100 tenant replies or button taps per month; 160-character SMS.
- Meta list price in EUR. US$ converted at Meta's implied card ratio of about 0.83.
- VAT excluded.

| Scenario | Calculation | Monthly variable cost |
|---|---|---|
| WhatsApp Cloud API direct (platform number) | 400 × €0.0142. Replies: service messages free within 1,000 per number per month (shared across all landlords in model A) | **€5.68** |
| WhatsApp via Twilio | 400 × ($0.0171 + $0.005) + 100 inbound × $0.005 | **$9.34** (≈ €7.75) |
| WhatsApp via Infobip | 400 × €0.019994 | **€8.00** |
| WhatsApp via 360dialog, dedicated number for this landlord | €49 + €5.68 | **€54.68** (one shared platform number: €49 spread across all landlords + €5.68) |
| WATI subscription (landlord self-serve, not embeddable) | $59 + Meta fees | ≈ **$66** |
| SMS only | 400 × €0.05 (BudgetSMS) / 400 × $0.0779 (Twilio) | **€20** / **$31.16** (double if 2 segments) |
| Email only | 400 × $0.0001 (SES) or free tier | **≈ €0** |
| **Recommended blend** | WhatsApp 400 × €0.0142 + SMS fallback for about 10% (40 × €0.05) + email copies + web push | **≈ €7.70 per month (≈ €0.15 per tenant per month)** |

Scale check [I]:
- 100 such landlords (5,000 tenants) means 40,000 messages and about **€568/month in Meta fees**, passed through, plus about $200 if using Twilio.
- The platform number's 1,000 free service replies would be used up quickly. Additional replies cost €0.0142 each.
- Weekly bin reminders are half the volume in this example. Sending one to the week's rota tenant, rather than the whole house, cuts cost and noise.

---

## 11. Implications for the founder's app

**Copy**
- Automated rent reminders and late notices, bulk announcements to all or some tenants, templates, and per-unit message credits (Buildium, Arthur, DoorLoop).
- Bulk SMS plus a two-way portal for student housing (StarRez).
- Open-banking auto-reconciliation that notifies the landlord (Hammock). Pair it with the BOI bank-feed work stream so that "I've paid" becomes a check, not a promise.

**Avoid**
- Productising the Selenium / WhatsApp Web approach.
- Groups API dependence.
- Marketing inside service messages (Reg. 13(7)).
- Collection-style arrears wording.
- Unregistered SMS sender IDs.
- Treating WhatsApp as the only legal-notice channel.

**Gaps to exploit**
- **WhatsApp-native tenant comms with action buttons**, which no sampled long-let tool advertises.
- Per-house fan-out with privacy.
- Quiet-hours scheduling and audit trails that support the new RTA e-service provision.
- "Bring your own number" via coexistence, so landlords keep their existing WhatsApp history.
- Including about 10 messages per tenant per month in the subscription costs the SaaS only about €0.15.

---

## 12. Open questions / not verified

1. **Sole-trader verification.** Can an individual Irish landlord with no CRO or business-name registration pass Meta Business Verification (e.g. Revenue tax registration, utility bill)? It only matters above 250 recipients per 24 h, or for model B at scale.
2. **Model A acceptability.** Will Meta accept one SaaS-branded number messaging tenants on behalf of many landlords? The Terms neither allow nor ban it explicitly; the resale (s.4.1(c)) and impersonation rules are relevant. Confirm with Meta or a BSP.
3. **Template classification.** Will Meta classify bin-day, meter-reading and inspection reminders as **utility**? Submit test templates early.
4. **Exact Meta rate card.** Confirm the Rest of Western Europe rates in Meta's own EUR card (Oct 2026 and the **1 Jan 2027** card). The rates here are consistent across secondary sources only.
5. **RTA service by WhatsApp.** Does WhatsApp qualify as an "other electronic contact point" under RTA s.6(1)(ca)? How are form or signature requirements for particular notices met electronically? RTB guidance after Mar 2026 was not checked.
6. **ComReg blocking date.** No date set as of 3 Dec 2026.
7. **Two-way SMS on Irish numbers.** Which providers offer Irish mobile long numbers for two-way A2P (Twilio doesn't)?
8. **RCS in Ireland.** Which Irish carriers support RBM? When will RCS on iPhone come to Ireland?
9. **Groups API details.** Does the 8-participant cap include the business? Will the blue-tick (OBA) requirement relax? Is there a notability test in practice?
10. **Usernames.** When do usernames reach Irish users, and how will phone-withheld tenants affect identity matching?
11. **WhatsApp-only adoption for Irish 18-24s.** No primary figure found; Ipsos B&A or a USI survey could supply one.
12. **Meta legal entities and data residency.** Which Meta entity contracts with Irish businesses (Meta Platforms Ireland per the Terms vs WhatsApp Ireland in the Data Processing Terms)? What does the transfer addendum contain? Is a Cloud API local-storage region available in the EU?
13. **Paid "business broadcasts" in Ireland.** Are they available in the WhatsApp Business app, and at what price? Are monthly broadcast caps applied in Ireland?
14. **Not verified because the search budget ran out**: Messenger message-tag rules for 2026; Viber Business pricing and usage; Apple Messages for Business proactive "Business Updates" in Ireland; Esendex, Vodafone Ireland and other Irish bulk-SMS prices; Infobip and Vonage SMS prices for Ireland; WhatsApp Flows availability in utility templates.

---

## 13. Sources (fetched 4-5 Dec 2026 unless dated)

**Meta / WhatsApp primary**
- Pricing (per-message, Oct 2026 changes, currencies, 2027 changes): https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing and https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing.md
- Interactive pricing page: https://whatsappbusiness.com/products/platform-pricing/
- Groups API: https://developers.facebook.com/documentation/business-messaging/whatsapp/groups/
- Groups pricing: https://developers.facebook.com/documentation/business-messaging/whatsapp/groups/pricing.md
- Messaging limits: https://developers.facebook.com/documentation/business-messaging/whatsapp/messaging-limits
- Official Business Accounts: https://developers.facebook.com/documentation/business-messaging/whatsapp/official-business-accounts/
- Template categorisation: https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/template-categorization
- Template review: https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/template-review.md
- Templates overview (limits): https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/overview.md
- Template components: https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/components.md
- Per-user marketing limits: https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/marketing-templates/per-user-limits/
- Opt-in: https://developers.facebook.com/documentation/business-messaging/whatsapp/getting-opt-in
- BSUIDs and usernames: https://developers.facebook.com/documentation/business-messaging/whatsapp/business-scoped-user-ids
- Become a Tech Provider: https://developers.facebook.com/documentation/business-messaging/whatsapp/solution-providers/get-started-for-tech-providers
- Solution provider types: https://developers.facebook.com/documentation/business-messaging/whatsapp/solution-providers/overview/
- Partner-led business verification: https://developers.facebook.com/documentation/business-messaging/whatsapp/solution-providers/partner-led-business-verification.md
- Embedded Signup overview: https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/overview.md
- Onboarding as Tech Provider: https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/onboarding-customers-as-a-tech-provider.md
- Coexistence: https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/onboarding-business-app-users
- Display names: https://developers.facebook.com/documentation/business-messaging/whatsapp/display-names
- Phone numbers: https://developers.facebook.com/documentation/business-messaging/whatsapp/business-phone-numbers/phone-numbers
- Throughput: https://developers.facebook.com/documentation/business-messaging/whatsapp/throughput.md
- Media: https://developers.facebook.com/documentation/business-messaging/whatsapp/business-phone-numbers/media.md
- Reply buttons: https://developers.facebook.com/documentation/business-messaging/whatsapp/messages/interactive-reply-buttons-messages.md
- List messages: https://developers.facebook.com/documentation/business-messaging/whatsapp/messages/interactive-list-messages.md
- Status webhooks: https://developers.facebook.com/documentation/business-messaging/whatsapp/webhooks/reference/messages/status.md
- Local storage: https://developers.facebook.com/documentation/business-messaging/whatsapp/local-storage
- Meta Terms for WhatsApp Business Platform (modified 23 Sep 2026): https://www.facebook.com/legal/Meta-Terms-for-WhatsApp-Business-Platform
- Business Messaging Policy (updated 23 Sep 2026): https://whatsappbusiness.com/policy/
- Business Data Processing Terms (22 Aug 2025): https://www.whatsapp.com/legal/business-data-processing-terms
- EEA Terms of Service (effective 17 Aug 2026): https://www.whatsapp.com/legal/terms-of-service-eea
- FAQ, unofficial apps: https://faq.whatsapp.com/1217634902127718
- FAQ, bulk/automated messaging and legal action: https://faq.whatsapp.com/5957850900902049/?locale=en_US
- FAQ, Business app broadcast lists: https://faq.whatsapp.com/653415899610349/?cms_platform=android
- FAQ, broadcast (monthly limit): https://faq.whatsapp.com/iphone/23782313
- Business broadcasts: https://whatsappbusiness.com/resources/resource-library/business-broadcasts-whatsapp/ and https://whatsappbusiness.com/resources/resource-library/business-broadcast/

**Secondary on WhatsApp rates and features**
- Keaz WhatsApp facts (EUR RoWE rates; 18 Nov 2026): https://keaz.app/whatsapp-facts
- Whapier EUR calculator (Jul 2026 card): https://whapier.com/whatsapp-api-pricing-calculator
- Formbeep (USD Oct 2026 card; updated 3 Dec 2026): https://formbeep.com/whatsapp-api-pricing/
- Gallabox rate card (includes markup): https://docs.gallabox.com/pricing-and-billing/whatsapp-pricing/rate-card.md
- Kapso, Groups API in 2026 (6 Jun 2026): https://kapso.com/blog/whatsapp-groups-api-state-2026
- TechCrunch, AI chatbot ban (18 Oct 2025): https://techcrunch.com/2025/10/18/whatssapp-changes-its-terms-to-bar-general-purpose-chatbots-from-its-platform/
- TechCrunch, broadcast limits (18 Mar 2025): https://techcrunch.com/2025/03/18/whatsapp-will-soon-limit-number-of-broadcast-messages-users-and-businesses-can-send/
- WATI, Meta verification documents by country (16 Jun 2026): https://support.wati.io/en/articles/11463208-facebook-business-verification-required-documents-by-country
- whatsapp-web.js README: https://github.com/pedroslopez/whatsapp-web.js
- Baileys README: https://github.com/WhiskeySockets/Baileys

**BSPs and inbox tools**
- Twilio WhatsApp pricing: https://www.twilio.com/en-us/whatsapp/pricing
- Twilio Tech Provider Program: https://www.twilio.com/docs/whatsapp/isv/tech-provider-program
- Twilio Message Scheduling: https://twilio.com/docs/messaging/features/message-scheduling and https://support.twilio.com/hc/en-us/articles/4412165297947-Message-Scheduling-FAQs-and-Limitations
- 360dialog pricing (4 Dec 2026): https://360dialog.com/pricing
- Infobip WhatsApp pricing (updated 4 Dec 2026): https://www.infobip.com/whatsapp-business/pricing
- Bird WhatsApp pricing: https://bird.com/en-gb/pricing/whatsapp
- Vonage WhatsApp pricing (403 on fetch; snippet only): https://www.vonage.com/communications-apis/messages/features/whatsapp/pricing/
- Sinch: https://support.app.sinch.com/hc/en-us/articles/17433223449103-How-WhatsApp-pricing-works
- Gupshup 6% marketing markup (Jan 2026): https://support.gupshup.io/hc/en-us/articles/53700207494169-Gupshup-fee-changes-to-Cloud-API-marketing-w-e-f-1st-Jan-2026
- WATI pricing: https://www.wati.io/pricing/
- respond.io pricing: https://respond.io/pricing
- Trengo pricing: https://trengo.com/prices

**SMS, RCS, email, push, Telegram, Apple**
- Twilio Ireland SMS/RCS pricing (Nov 2026): https://www.twilio.com/en-us/sms/pricing/ie
- Twilio Ireland SMS guidelines: https://www.twilio.com/en-us/guidelines/ie/sms
- Twilio Ireland RCS guidelines: https://www.twilio.com/en-us/guidelines/ie/rcs
- Twilio RCS regions (8 Oct 2026): https://www.twilio.com/docs/rcs/regional
- Plivo Ireland: https://www.plivo.com/sms/pricing/ie/
- BudgetSMS Ireland (2 Dec 2026): https://www.budgetsms.net/sms-gateway-pricing/ie/ireland/
- OVHcloud SMS IE: https://www.ovhcloud.com/en-ie/sms/prices/
- Messente: https://messente.com/pricing
- TextMagic: https://www.textmagic.com/sms-pricing/
- ComReg SMS Sender ID Registry (modified 3 Dec 2026): https://www.comreg.ie/industry/electronic-communications/nuisance-communications/sms-sender-id-registry/
- ComReg Rules of Registration v2.0 (27 Feb 2026): https://www.comreg.ie/media/2026/02/SMS-Sender-ID-Registry-Rules-Of-Registration-Version-2.0-27-02-2026.pdf
- BSG, Apple RCS on iPhone (23 Sep 2026): https://bsg.world/blog/news/apple-rcs-on-iphone-business-messaging
- Amazon SES: https://aws.amazon.com/ses/pricing/
- Postmark: https://postmarkapp.com/pricing
- Resend: https://resend.com/pricing
- WebKit, web push on iOS 16.4 (16 Feb 2023): https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/
- MacRumors, EU web-app reversal (1 Mar 2024): https://www.macrumors.com/2024/03/01/apple-walks-back-decision-to-disable-eu-web-apps/
- StatCounter Ireland mobile OS (Nov 2026): https://gs.statcounter.com/os-market-share/mobile/ireland
- Telegram bots: https://core.telegram.org/bots and https://core.telegram.org/bots/faq
- Apple Messages for Business: https://register.apple.com/resources/messages/messaging-documentation/

**Adoption**
- Reuters Institute DNR 2026 (Ireland page, p.95): https://reutersinstitute.politics.ox.ac.uk/sites/default/files/2026-06/DNR%202026%20FINAL_2.pdf
- CSO Household Digital Consumer Behaviour 2025 (5 Dec 2025): https://www.cso.ie/en/releasesandpublications/ep/p-isshdcb/householddigitalconsumerbehaviour2025/internetactivities
- DataReportal, Digital 2026 Ireland: https://datareportal.com/reports/digital-2026-ireland

**Law and regulators**
- S.I. 336/2011: https://www.irishstatutebook.ie/eli/2011/si/336/made/en/print
- DPC FAQ on electronic direct marketing: https://dataprotection.ie/en/faqs/direct-marketing/what-rules-apply-electronic-direct-marketing
- RTA 2004 s.6 (revised, incl. s.6(1)(ca) from 1 Mar 2026): https://revisedacts.lawreform.ie/eli/2004/act/27/section/6/revised/en/html

**Landlord and housing apps (messaging features)**
- Buildium Resident Center: https://www.buildium.com/features/resident-center/
- Arthur Online stakeholder management: https://www.arthuronline.co.uk/features/stakeholder-management
- DoorLoop communication tools: https://www.doorloop.com/features/communication-tools
- StarRez communications: https://www.starrez.com/features/communications
- Landlord Studio: https://www.landlordstudio.com/
- Re-Leased: https://www.re-leased.com/
- Hammock: https://www.usehammock.com/
- Fixflo: https://www.fixflo.com/
