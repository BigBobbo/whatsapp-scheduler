# B2 - Rent collection rails and payment providers in Ireland (status checked 5 December 2026)

Research dimension: how a SaaS platform for Irish student landlords can COLLECT rent so payment status is known by construction (webhook from the payment rail) rather than inferred from bank feeds; what it costs on a EUR 700/month room; how competitors do it; and what the regulatory perimeter is.

## 0. Method, labels and limitations

- All pages below were fetched directly on 5 Dec 2026 (WebFetch or curl of the primary page). Where a page shows its own date it is quoted.
- **The shared WebSearch budget for this workflow was exhausted at the start of this task**, so no web searches were run. Everything here comes from direct fetches of primary pages whose URLs were known or discovered by following links from vendor/official homepages. Some sites blocked automated fetching (revolut.com, aib.ie, ptsb.ie, clear.bank, bankingcircle.com, irishstatutebook.ie via WebFetch [curl worked], europeanpaymentscouncil.eu, synchpayments.ie [DNS not allowed in this session]); facts about those are marked unverified.
- Labels used throughout:
  - **[C]** confirmed on a primary source (vendor pricing/docs page, legislation, official Irish body) on 5 Dec 2026.
  - **[V]** vendor marketing claim (primary source, but promotional/unquantified).
  - **[I]** my inference/analysis.
  - **[B]** background knowledge NOT re-verified in this session - fact-checker should verify.
- All prices are as displayed on the vendor page on 5 Dec 2026, in the currency shown, per successful transaction unless stated, excluding VAT where the page says so. "Not public" = not shown on the page.
- "Bank of Ireland" below means Bank of Ireland in the Republic of Ireland (ROI) unless explicitly marked UK.

---

## 1. Summary (headline findings)

1. **Only a regulated partner should touch the money.** If the platform receives rent into its own account and forwards it, that is "money remittance" under PSD2 (Art 4(22)) and requires Central Bank of Ireland authorisation as a payment institution [C for definitions; I for application]. The clean route is the "technical service provider" model (PSD2 Art 3(j): never "entering at any time into possession of the funds") with the landlord as the merchant on a regulated PSP: Stripe Connect (direct charges), GoCardless partner/OAuth, or Mollie platform. Stripe's own SEPA DD terms prohibit "Payment aggregators that aren't integrated with Stripe Connect" [C].
2. **The commercial-agent loophole is closing.** The Council adopted its first-reading position on the new Payment Services Regulation (PSR) on 29 Oct 2026; EP second-reading plenary is indicatively 14 Dec 2026 [C]. The text limits the exclusion to agents acting "solely on behalf of the payer or solely on behalf of the payee, but not both" AND with "actual scope to negotiate ... or to conclude" the sale [C]. A rent SaaS that does not negotiate lettings cannot rely on it [I]. PSR applies 21 months after entry into force (Arts 51/58 on name-matching: 27 months) [C] - i.e. likely late 2028 if published in early 2027 [I].
3. **Cheapest automated rail = SEPA Direct Debit.** Stripe (Irish account): EUR 0.35 per successful debit, EUR 3.50 per failed debit, EUR 15 per dispute [C]. Mollie: EUR 0.35 [C]. GoCardless Ireland: 1% + EUR 0.20 capped at EUR 2 (Standard) / 1.25% + EUR 0.20 capped at EUR 2.50 (Advanced) [C]. On a EUR 700 room: Stripe/Mollie EUR 0.35 vs GoCardless EUR 2.00.
4. **But DD is slow and reversible.** Stripe treats SEPA DD as successful only at T+6 business days; payers can dispute "without providing a reason for up to 8 weeks", banks "automatically honor these disputes", and up to 13 months as unauthorised; there is no merchant evidence/appeal stage [C]. The new PSR keeps the unconditional 8-week DD refund (Art 66) [C]. For student rent this means a tenant or parent can claw back ~2 months' rent; the landlord's recourse is outside the rail (RTB) [I].
5. **Pay by Bank in Ireland exists but coverage is patchy.** Stripe Pay by Bank is generally available for Irish payers but lists only **Bank of Ireland, PTSB and Revolut** - **AIB is not listed** [C]. Price for an Irish Stripe account: 0.5% + EUR 0.25, capped at EUR 5 (EUR 3.75 on EUR 700) [C]; no dispute/chargeback process; refunds possible for 730 days [C]. Mollie Pay by Bank covers Irish consumer banks (banks not named) at 0.45% + EUR 0.25 [C]. AIB's own portal does offer a "Payments" PSD2 API [C], so the AIB gap is provider-specific.
6. **No variable recurring payments (VRP) in Ireland.** Stripe's recurring Pay by Bank is a UK-only private preview built on Bacs DD; GoCardless VRP is "GBP only - restricted to a limited group of sectors"; TrueLayer recurring payments are UK-only [C]. In Ireland, recurring = SEPA DD, standing order, or a monthly pay-by-bank link [I].
7. **Virtual IBAN per tenant (UK "OpenRent/Goodlord" model) is available in Ireland via Stripe**: EUR bank transfers with IBAN localisation for DE, FR, **IE** and NL; 0.5% capped at EUR 5 (EUR 3.50 on EUR 700); first 1,000 virtual account numbers free, then EUR 2 each; max 50,000 per account [C]. Funds are push payments (standing order), so no chargebacks [C - "Bank transfer payments can't be reversed except for USD and CAD"]. Fire.com (Irish PI, CBI ref C58301) gives a unique IE IBAN per account but charges EUR 50 per additional account + EUR 10/month [C] - fine per property, too expensive per tenant.
8. **Cards and wallets are 10-30x the cost and cannot be surcharged to tenants for EEA consumer cards or SEPA payments** (PSD2 Art 62(4)) [C]. Stripe IE: 1.5% + EUR 0.25 standard EEA cards (EUR 10.75 on EUR 700), 2.8% + EUR 0.25 premium EEA (EUR 19.85), 3.15% + EUR 0.25 international (+2% FX) [C]. Revolut Pay via Stripe: 1.5% + EUR 0.25, recurring supported, but disputes possible for 120 days under Revolut buyer protection [C].
9. **Zippay (AIB/BOI/PTSB, delivered by Nexi) is live but P2P only**: send up to EUR 1,000/day, request up to EUR 500 per request, split with up to 30 contacts; no merchant or API offering is mentioned [C]. It cannot give the platform payment status by construction [I].
10. **SEPA Instant is now mandatory at Irish banks**: euro-area PSPs had to receive instant credit transfers from 9 Jan 2025 and send them plus offer Verification of Payee (VoP) from 9 Oct 2025, at no more than the price of a normal transfer; payment and e-money institutions in the euro area must send/receive instant by **9 April 2027** [C]. BOI's student account page advertises SEPA Instant and Zippay in-app [C].
11. **Competitor patterns**: UK tools that "know" rent status collect it themselves via a unique account per tenant/tenancy (OpenRent: GBP 10/month per tenancy, same-working-day payout, client money protection; Goodlord: "unique payment ID"/"unique account numbers") or run client accounts (PayProp: CMP NatWest client accounts, "less than 1%" of volume + GBP 600-2,000 setup + licence from GBP 79/month). Hammock and Arthur only read bank feeds. US apps (TurboTenant, Baselane) push card fees (3.49%) and sometimes ACH fees (USD 2) onto tenants - not legally replicable in Ireland for SEPA/consumer cards [C + I].
12. **Irish deposit context**: deposit capped at one month's rent; total upfront capped at two months (deposit + 1 month advance), except a student in student-specific accommodation paying rent and tuition to the same provider; the statutory Deposit Protection Scheme in the 2015 Act is "not yet in effect" [C]. So the landlord (or a PSRA-licensed agent) holds deposits; a platform holding them would be holding client money [I].
13. **Recommended stack for small student landlords** [I]: Stripe Connect with the landlord as connected account (direct charges; "Stripe handles pricing" to avoid platform-side Connect fees) -> SEPA DD from the student's or parent's account as the default monthly rail (EUR 0.35) -> Pay by Bank for move-in money (deposit + first month: instant, non-disputable; covers BOI/PTSB/Revolut) -> a per-tenant IE virtual IBAN for tenants who insist on standing orders (EUR 3.50 per EUR 700) -> cards only as a last resort -> payouts to the landlord's BOI account (Stripe IE settlement timing: 7 calendar days for new accounts, then 3 business days by default; SEPA DD funds available T+6 business days; first payout typically 7-14 days after the first live payment). GoCardless (partner/OAuth) is the simpler DD-only alternative at EUR 2 per payment.

---

## 2. Profiles and comparison tables

### 2.1 Rail-level comparison (Ireland, EUR, as of 5 Dec 2026)

| Rail | Who initiates | Status known by construction? | Time to "paid" | Reversible by payer? | Recurring without payer action? | Irish bank coverage | Indicative cost on EUR 700 |
|---|---|---|---|---|---|---|---|
| SEPA Direct Debit (Core) | Payee (pull) | Yes (PSP webhooks) | Stripe: T+6 business days [C]; GoCardless SEPA Core clears in 3 interbank working days [C]; Mollie settlement 9 business days [C] | Yes: 8 weeks no-questions, 13 months unauthorised [C] | Yes | Any SEPA IBAN (AIB, BOI, PTSB, Revolut IE, N26 DE, Wise BE...) [C - Stripe customer countries list] | EUR 0.35 (Stripe, Mollie) to EUR 2.00 (GoCardless Std) [C] |
| Pay by Bank (PIS / open banking, single) | Payer authorises each payment in bank app | Yes | Near-real-time authorisation; Stripe standard payout timing; Mollie "RoE: 2 days" settlement [C] | No chargeback process (Stripe) [C] | No (no VRP in IE) [C] | Stripe: BOI, PTSB, Revolut only [C]; Mollie: IE listed, banks unnamed [C] | EUR 3.75 (Stripe), EUR 3.40 (Mollie), EUR 1.60 (Fire) [C] |
| Credit transfer / standing order to per-tenant virtual IBAN | Payer (push) | Yes (VBAN identifies payer) | Minutes (SCT Inst) to 1 business day (SCT) [I] | No (EUR transfers not reversible) [C] | Yes if tenant sets a standing order | Any bank | EUR 3.50 (Stripe, cap EUR 5) [C]; EUR 0.29 into a Fire account [C] |
| Credit transfer to landlord's own BOI account | Payer (push) | No - needs bank feed (AIS) inference (see B1 notes) | Same | No | Standing order | Any bank | EUR 0 platform rail cost |
| Cards (debit/credit), Apple/Google Pay | Payer; can be stored for merchant-initiated | Yes | Instant auth; standard payout | Yes (chargebacks; Stripe EUR 20 dispute fee) [C] | Yes (stored card) | All | EUR 10.75 (Stripe EEA standard) to EUR 22.30+ (international) [C] |
| Revolut Pay (wallet) | Payer | Yes | Real-time | Yes, 120 days via Revolut buyer protection [C] | Yes [C] | Revolut users | EUR 10.75 (Stripe) [C] |
| Zippay | Payer (P2P) | No (no merchant/API) | Instant | n/a | No | AIB, BOI, PTSB customers [C] | EUR 0 (bank P2P) [I] |

### 2.2 SEPA Direct Debit providers

| Provider | Price (IE / EUR) | Failure / dispute fees | Timing | Limits / notes | Platform model |
|---|---|---|---|---|---|
| **Stripe** (contracting entity for EEA users: Stripe Payments Europe, Limited [C]; CBI-authorised EMI [B]) | EUR 0.35 per successful charge; +2% if FX [C] | EUR 3.50 failed payment; EUR 15.00 disputed payment [C]. Automatic Billing retries (max 2, within 30 days) not charged failure fees [C] | "Payment confirmation timing: At least 6 business days after submission"; funds available T+6 at 00:00 UTC; cutoff 10:30 CET [C] | EUR 10,000 per transaction; new users "initial weekly limit of 10,000 EUR" [C]. Mandate collected online (implicitly signed); pre-notification can be as late as 2 calendar days (standard rule 14 days) [C]. Refunds within 180 days [C]. Requires "Approval required"/extra verification [C] | Connect supported; request `sepa_debit_payments` capability per connected account; separate mandate per connected account; mandates cannot be cloned for destination charges [C] |
| **GoCardless** | Standard 1% + EUR 0.20, capped at EUR 2; Advanced 1.25% + EUR 0.20, capped at EUR 2.50; international 2%/2.25% + EUR 0.20; prices exclude VAT [C] | Not listed on pricing page [C - absent] | SEPA Core: "3 interbank working days" to clear; GoCardless submits 1 working day before due date; pre-notify 2 weeks or shorter if agreed; bank returns up to 5 business days; refunds 8 weeks; unauthorised 13 months (page "Last edited Aug 2026") [C] | Advanced adds Success+ ("recover up to 70%" of failed payments [V]) and Verified Mandates [C]. Add-ons: +EUR 50/month own name on statements; +EUR 200/month custom checkout [C] | Partner/OAuth: each landlord has own GoCardless account; GoCardless verifies and "pays users directly, so you don't need to worry about security or compliance" [C]; partner earns 10% of GoCardless fees OR charges app fees that "can't be more than 50% of a payment" (not both) [C] |
| **Mollie** | EUR 0.35 [C] | Not stated [C - absent] | Settlement delay "9 business days"; chargeback within 8 weeks; unauthorised report within 13 months; refunds valid 365 days [C] | Mandate created via a first payment (Bancontact, iDEAL, ... "Pay by Bank") - page does not mention direct IBAN entry [C]. Merchant locations: EEA, UK, Switzerland [C] | Platform offering exists ("Contact our platform team") [V]; details not verified |
| **Adyen** | Fixed processing fee (shown as USD 0.13 on the US-localised page) + EUR 0.27 [C] | Not public | Not checked | "We do have a minimum invoice depending on industry or business model" - amount not public [C] | Adyen for Platforms [B]; not suited to a seed-stage SaaS [I] |

Suitability for students [I unless marked]:
- Students often keep low balances -> insufficient-funds failures (Stripe EUR 3.50 each [C]). Schedule debits a few days after typical income dates (e.g. SUSI grant / part-time pay) and let the mandate be from a parent's account (SEPA DD payer need not be the tenant).
- International students: SEPA DD works on any SEPA IBAN, including Revolut, Wise and N26 accounts (Stripe customer countries list covers all SEPA [C]). Non-SEPA students need card/pay-in for the first payments.
- The 8-week unconditional refund right is the main risk for landlords; mitigate with Pay by Bank for deposit + first month, house-level arrears alerts, and quick RTB escalation (other dimension).

### 2.3 Pay-by-bank (PIS / open banking) providers - Irish coverage

| Provider | Irish payer coverage | Price | Recurring/VRP | Regulatory status / notes |
|---|---|---|---|---|
| **Stripe Pay by Bank** | Generally available for customers in Finland, **Ireland**, UK; Irish banks: **Bank of Ireland, PTSB, Revolut** ("Accounts with the same bank in other countries aren't supported") - **AIB absent** [C] | 0.5% + EUR 0.25, cap EUR 5; +1.5% international; +2% FX [C] | Recurring = private preview, combines first payment with **Bacs** DD (UK) [C] | No dispute process; refunds up to 730 days, free (processing fee not refunded); late funds -> `payment_method_provider_timeout` and auto-return [C]. Connect supported (direct, destination, SCT) [C]. Business location IE eligible [C] |
| **Mollie Pay by Bank** | Consumer countries include **IE**; banks chosen at checkout, not named; "some banks may only support Instant SCT" [C] | 0.45% + EUR 0.25 [C] | "Recurring: No", but can be the first payment for recurring (SEPA DD) [C] | Settlement: "NL & UK: instant", "RoE: 2 days" [C] |
| **GoCardless Pay by Bank** | Docs: one-off Pay by Bank in "GBP (Faster Payments), EUR (SEPA Instant)"; Irish bank coverage not confirmed [C/unknown] | Not on IE pricing page [C - absent] | VRP "GBP only - restricted to a limited group of sectors" [C] | "Instant first payment" (open banking payment while setting up a DD mandate) described in docs; country scope not stated [C] |
| **Fire.com Open Payments** | "integrated with all major banks and account providers" [V]; Irish PI | Open Banking "20c + 0.2% of the value of the request" (EUR 1.60 on EUR 700) + EUR 10/month account [C] | Not mentioned | Fire Financial Services Ltd (Fire-EU) "regulated as a Payment Institution by the Central Bank of Ireland, Reference No: C58301" [C]. Funds land in the landlord's own Fire account (IE IBAN), not BOI [C/I] |
| **TrueLayer** | Ireland listed among EU countries using the redirect flow [C]; bank list only in logged-in Console [C] | Not public [C] | Recurring payments described only for UK (sweeping VRP, Bacs DD "GBP only") [C] | EUR default scheme SEPA Credit; `instant_only`/`instant_preferred` options [C]; merchant accounts with IBANs [C] |
| **Yapily** | Ireland listed in country coverage; banks not named [C] | Not public [C] | Sells VRP and Commercial VRP products (markets not stated) [C] | Yapily Connect Ltd (FCA 827001), Yapily Connect UAB (Bank of Lithuania LB002045) - licence-as-a-service [C] |
| **Volt** | Ireland listed with rail "SCT Inst"; "90-99% bank coverage in each market" [C/V] | Not public | Not stated | Also sells virtual IBANs [C] |
| **Token.io** | Not verified (page rendered empty) | - | - | - |
| **Adyen** | Open Banking listed only for Germany and UK [C] | USD 0.13 + EUR 0.50 (DE/UK) [C] | - | - |

Observations [I]:
- For the three banks the founder names (AIB, BOI, Revolut), Stripe covers two; AIB payers must be routed to SEPA DD or a VBAN transfer unless another PIS provider (Mollie/TrueLayer/Yapily/Volt/Fire) is confirmed for AIB.
- Pay by Bank gives instant, non-reversible confirmation - ideal for deposit + first month, and for "pay arrears now" links sent by WhatsApp/SMS (messaging dimension).
- The EU has no VRP mandate; EPC's SEPA Payment Account Access (SPAA) scheme exists [B] but its page could not be fetched and no Irish bank participation was found.

### 2.4 Virtual IBANs / dedicated accounts for automatic reconciliation

| Provider | IBAN country | Price | Who it is for | Notes |
|---|---|---|---|---|
| **Stripe bank transfers (customer balance / VBANs)** | "IBAN localization for DE, FR, IE, and NL" [C] | 0.5% per successful charge, EUR 5 cap; EUR 0.50 per refund; first 1,000 VBANs free then EUR 2.00 per VBAN; 50,000 VBAN limit per account [C] | Any Stripe account in IE (EUR) [C] | Customer balance absorbs over/under-payments; unreconciled funds auto-returned after 75 days, swept to balance at 90 days if no bank details [C]; senders should use beneficiary name exactly matching the Stripe business name [C]; not available via Payment Links; Invoices only `send_invoice`; with Connect, `on_behalf_of` not supported - for direct charges the connected account must activate bank transfers [C] |
| **Fire.com** | "Each Fire account has a unique IE IBAN" [C] | EUR 10/month; inbound/outbound transfer EUR 0.29 (1% under EUR 29, min EUR 0.10); additional account EUR 50 once-off; direct debits paid out EUR 0.29 [C] | Businesses incorporated in UK/IE; "may accept applications from sole traders based in the United Kingdom or Ireland"; personal accounts closed to new applicants since Sept 2024 [C] | Accounts can be opened "in real-time" via API [C]; SCT Inst outbound "within less than 10 seconds" [C]. Good for one IBAN per property owned by the landlord; uneconomic per tenant [I] |
| **Modulr** (Modulr Finance B.V., DNB-licensed EMI, R182870) | Local IBANs incl. "Dutch (NL), Spanish (ES), French (FR), and Irish (IE)" "to reduce ... IBAN discrimination" [C] | SMB plans priced in GBP (e.g. Bronze GBP 20-30/month); EUR pay-ins/outs via SCT and SCT Inst; platform pricing custom [C] | Payroll product "also available for customers in Ireland" [C]; platform/enterprise for vIBANs [I] | Sales-led |
| **Swan** (ACPR EMI, REGAFI 86245, authorised 04/06/2020) | FR, DE, ES, NL, IT [C] | "Starting from 2990EUR/m" [C] | Embedded-finance platforms | No IE IBAN [C - not listed] |
| **Treezor** | Local IBANs in France, Germany, Italy, Spain; virtual IBANs [C] | Not public | Platforms | No IE IBAN [C - not listed] |
| ClearBank Europe, Banking Circle, Currencycloud | Not verified (sites blocked/JS-only) | Not public | Regulated PSPs/fintechs [B] | Infrastructure for licensed firms; not a fit pre-licence [I] |
| Revolut Business API, Wise Business | Not verified (revolut.com 403; Wise page silent on IBAN country) | - | - | Wise EUR details are Belgian IBANs [B]; Revolut moved Irish customers to IE IBANs [B] |

IBAN discrimination: SEPA rules prohibit payees/payers from requiring an account in a specific Member State (SEPA Regulation 260/2012, Art 9 [B]; Treezor: "although SEPA regulations prohibit all discrimination based on the origin of an IBAN, certain entities ... continue to favor domestic IBANs" [V]). Practical consequence [I]: accept tenant mandates from any SEPA IBAN (LT/BE/DE fintech accounts are common among students); present tenants with an **IE** VBAN to avoid distrust.

Verification of Payee (VoP) [I, based on IPR C]: since 9 Oct 2025 a tenant's bank shows match/no-match for the name entered against the destination IBAN. VBAN names must match what the app tells tenants to type (Stripe already warns beneficiary name must match the Stripe business name [C]); mismatch warnings will scare tenants. Test BOI/AIB/Revolut VoP responses for Stripe IE VBANs before launch.

### 2.5 Cards, wallets, Apple/Google Pay

| Item | Stripe (IE account) [C] | Mollie [C] | Adyen [C] |
|---|---|---|---|
| Standard EEA consumer cards | 1.5% + EUR 0.25 | 1.80% + EUR 0.25 | Interchange++ + 0.60% + processing fee |
| Premium EEA cards | 2.8% + EUR 0.25 | EEA commercial 2.90% + EUR 0.25 | IC++ |
| UK cards | 2.5% + EUR 0.25 | non-EEA 3.25% + EUR 0.25 | IC++ |
| International cards | 3.15% + EUR 0.25, +2% if FX | non-EEA 3.25% + EUR 0.25 | IC++ |
| Apple Pay / Google Pay | Priced as underlying card (logos only) | "Rate defined by card used" | "Defined by card used" |
| Revolut Pay | 1.5% + EUR 0.25 (+2% FX) | Not listed | - |
| Card disputes | EUR 20 per dispute | - | - |

Revolut Pay via Stripe [C]: IE business location eligible; customer locations UK and EU; recurring "Yes"; disputes "Yes" - customers have "up to 120 calendar days from the date of purchase to file a dispute" under Revolut's Buyer Protection Policy; refunds up to 180 days.

Surcharging [C]: PSD2 Art 62(4) - "the payee shall not request charges for the use of payment instruments for which interchange fees are regulated" (EEA consumer cards) and for "payment services to which Regulation (EU) No 260/2012 applies" (SEPA credit transfers and direct debits). Art 62(3) caps any permitted charge at "the direct costs borne by the payee". [I] So unlike US rent apps, an Irish rent platform cannot pass DD, pay-by-bank (a SEPA credit transfer) or EEA consumer card fees to tenants per payment; build the cost into the landlord subscription. Commercial and non-EEA cards may be outside the ban but capped at direct cost - get advice.

### 2.6 Irish instant / P2P

- **Zippay** [C, zippay.ie]: "provided in collaboration by AIB, Bank of Ireland, and PTSB and delivered by Nexi as payment technology provider"; "Available in your banking app"; send up to EUR 1,000 per day (min EUR 1, bank limits may apply); request up to EUR 500 per request, up to 30 open requests; split a payment with up to 30 contacts. No merchant/business payments or API are mentioned. BOI: Zippay only in the mobile app, not web/tablet [C, BOI digital banking page]. The Synch Payments site could not be reached from this session (DNS blocked), so any merchant roadmap is unverified.
  - [I] Zippay is useful socially (housemates splitting electricity bills) but gives the platform no data; payments to the landlord via Zippay would have to be detected through a bank feed.
- **SEPA Instant** [C, Regulation (EU) 2024/886]: euro-area PSPs - receive by 9 Jan 2025, send by 9 Oct 2025, Verification of Payee by 9 Oct 2025, charges parity from 9 Jan 2025 (Art 5b(3)); must allow instant "through all of the same payment initiation channels" as other credit transfers (Art 5a(4)(a)). Payment and e-money institutions in euro-area Member States: send and receive by **9 April 2027**. Non-euro Member States: receive 9 Jan 2027, send 9 July 2027.
  - BOI Third Level account page: "Send money instantly with Zippay, make SEPA Instant transfers"; daily online transfer limit EUR 20,000; no monthly maintenance fee while studying [C].
  - AIB/PTSB pages blocked fetching; their obligation is the IPR deadline above [C for the law; unverified for product pages].
- **Revolut-to-Revolut**: instant and free between Revolut users [B]. If a landlord banks with Revolut Business, Revolut-paying tenants settle instantly [I]. Revolut Business API/pricing could not be fetched (403).

### 2.7 How landlord tools collect rent (who holds money, who pays)

| Tool (market) | Collection model | Who holds funds | Fees and who pays | Source |
|---|---|---|---|---|
| **OpenRent** (UK) | "We provide tenants with a unique bank account for your tenancy, and they pay into that"; payment "sent to you the same working day"; automatic late-payment chasing; landlord bank details kept private | OpenRent says it doesn't "hold funds, and pass money directly to your bank account as it lands"; also cites client money protection and "over GBP 2.3 billion in rent and deposit payments" | Smart Rent Collection "GBP 10 (VAT exempt)" monthly, paid by landlord; needs Rent Now (tenancy creation) | [C] openrent.co.uk/rentcollection/about, /our-pricing |
| **Goodlord** (UK, agent-facing) | Collects move-in monies, holding deposits, chases rent; "Every Goodlord tenant gets a unique payment ID"; "automated rent reminders and unique account numbers" | Goodlord payments platform (client money) | Not public | [C/V] goodlord.com/letting-agent-solutions/tenant-payments |
| **PayProp** (UK, agents) | Tenants pay into PayProp client accounts; automated reconciliation and payouts | "CMP-recognised NatWest client accounts" | Monthly service fee "Less than 1%" of processing volume; once-off setup GBP 600-2,000; licence from GBP 79/pm; payer of fees = agent (usually recharged to landlords) [I] | [C] payprop.com/uk/pricing |
| **Hammock** (UK, landlords) | Does NOT collect: read-only open-banking feeds via TrueLayer ("no payments can be initiated") | Landlord's bank | GBP 8/month (1-3 properties) to GBP 31.50/month (21+), +VAT | [C] usehammock.com/pricing |
| **Arthur Online** (UK/IE agents) | Bank feed + statement upload reconciliation; Xero | Agent/landlord bank | From GBP 82.50/month (55 units) to GBP 126/month (70 units), extra GBP 1.50-1.80/unit, billed annually | [C] arthuronline.co.uk/pricing |
| **TurboTenant** (US) | Online rent payments | Platform PSP | Renter pays: ACH "Free" for Pro landlords, USD 2 for free landlords; card 3.49%; Pro USD 199/yr (1-10 units) | [C] turbotenant.com/pricing |
| **Baselane** (US) | ACH, debit, credit; optional Baselane bank account | Thread Bank, Member FDIC | ACH USD 2 (landlord covers, passes to tenant, or waives via Baselane account); card 3.49% paid by tenant; payout 5 business days, 2 with "Smart" | [C] baselane.com/rent-collection |
| **RentRedi** (US) | ACH, card, cash; "2-day payouts" | Platform PSP | Landlord subscription USD 12-29.95/month; per-payment fees not listed | [C] rentredi.com/pricing |

Patterns [I]:
- Tools that are agents (OpenRent, Goodlord, PayProp) hold or pass through client money under UK letting-agent client money rules; in Ireland the equivalent would trigger PSRA licensing and possibly PSD2 authorisation (see 2.8). An Irish SaaS should copy the UX (unique account per tenant, reminders, chasers, same-day visibility) but keep the money with Stripe/GoCardless and the landlord.
- US tenant-pays fee models do not port to Ireland for SEPA and EEA consumer card payments (Art 62(4)).
- GBP 10/month per tenancy (OpenRent) is a useful anchor for what UK landlords pay for collection-with-status.

### 2.8 Regulatory perimeter in Ireland

**A. When is a platform touching rent a payment institution?**
- PSD2 (Directive (EU) 2015/2366), transposed in Ireland by S.I. No. 6 of 2018 [B for the S.I. text - irishstatutebook blocked WebFetch]:
  - Money remittance (Art 4(22)) [C]: "funds are received from a payer, without any payment accounts being created in the name of the payer or the payee, for the sole purpose of transferring a corresponding amount to a payee ... and/or where such funds are received on behalf of and made available to the payee". Collecting rent into a platform account and paying landlords fits this [I].
  - Commercial agent exclusion (Art 3(b)) [C]: transactions "through a commercial agent authorised via an agreement to negotiate or conclude the sale or purchase of goods or services on behalf of only the payer or only the payee". Recital 11 [C]: agents acting for both sides "should be excluded only if they do not, at any time enter into possession or control of client funds."
  - Technical service provider exclusion (Art 3(j)) [C]: services "which support the provision of payment services, without them entering at any time into possession of the funds to be transferred" (excludes PIS and AIS). This is the category a SaaS using Stripe Connect / GoCardless partner fits [I].
  - Initial capital (Art 7) [C]: EUR 20,000 (money remittance only), EUR 50,000 (PIS), EUR 125,000 (services 1-5).
  - Safeguarding (Art 10) [C]: user funds held at end of the business day following receipt must be segregated in a separate account at a credit institution / secure liquid assets, or covered by insurance/guarantee.
- **PSR / PSD3 (the PSD2 replacement)** [C]:
  - Political agreement 27 Nov 2025 (European Commission page). Council first-reading positions adopted 29 Oct 2026 (PSR doc 8543/1/26 REV 1; PSD3 doc 8535/1/26 REV 1, dated 4 Nov 2026). Both procedures "Awaiting Parliament 2nd reading", indicative plenary 14 Dec 2026 (OEIL).
  - PSR Art 2(3)(c) (Council text): exclusion only where "(i) the commercial agent is authorised via an agreement to negotiate or conclude the sale or purchase of goods or services solely on behalf of the payer or solely on behalf of the payee, but not both of them; and (ii) such agreement gives the commercial agent actual scope to negotiate with the payer or payee or to conclude the sale or purchase". Recital 10: platforms acting for both buyers and sellers without "actual scope or autonomy to negotiate or to conclude" are not excluded. EBA guidelines due 12 months after entry into force, possibly with "a repository of use cases".
  - PSR Art 124: applies "21 months from the date of entry into force"; Arts 51 and 58 (name/IBAN matching for all credit transfers and PSP liability) at 27 months. [I] If published in the OJ in Q1 2027, application roughly Q4 2028-Q1 2029.
  - PSR Art 66: DD refund requests within eight weeks; the PSP's right to refuse "shall not apply in the case of direct debits" - unconditional DD refund stays.
  - PSD3 Art 5 initial capital (Council text): EUR 40,000 (money remittance only), EUR 50,000 (PIS), EUR 150,000 (services 1-5), EUR 250,000 (e-money issuance).
- [I] Implication: never pool rent in a platform bank account. Use the regulated PSP as merchant-of-record infrastructure with the landlord as the merchant (Stripe direct charges; GoCardless merchant accounts via OAuth). Avoid Stripe destination charges/separate charges and transfers for rent: the platform becomes the charge owner, its balance is debited for refunds/disputes, and SEPA DD mandates name the platform unless `on_behalf_of` is used [C, Stripe Connect docs].

**B. Using regulated partners - what they cover**
- Stripe Connect (IE) pricing [C]: if "Stripe handles pricing for your users": no monthly active account fee, no per-payout fee. If "You handle pricing": EUR 2 per monthly active account + 0.25% + EUR 0.10 per payout; Instant Payouts 1%; cross-border payouts from 0.25%.
- Stripe direct charges [C]: "Funds always settle in the country of the connected account"; refunds and chargebacks reduce the connected account's balance; the platform takes an application fee; recommended for SaaS. Destination charges: refunds/chargebacks reduce the platform's balance.
- Stripe payouts in Ireland [C]: "Initial settlement timing" 7 calendar days, "Default settlement timing" 3 business days (Stripe moves accounts automatically when they qualify); first payout typically within 7-14 days after first live payment; minimum payout EUR 1; daily/weekly/monthly/manual schedules. SEPA DD funds available T+6 business days [C]. Stripe "payout.paid"-type events show the transfer was sent; arrival in the landlord's BOI account can be cross-checked with the AIS feed (B1 dimension) [I].
- Hidden Stripe fees to avoid [C]: Stripe Billing 0.7% of billing volume (pay-as-you-go) - EUR 4.90 on EUR 700; Stripe Invoicing Starter 0.4% per paid invoice (Plus 0.5%) - EUR 2.80 on EUR 700. Stripe documents saving a SEPA DD mandate with SetupIntents and using "the stored PaymentMethod to collect future payments without prompting the customer" [C], so the platform's own scheduler can create debits without Billing [I].
- GoCardless partner [C]: GoCardless verifies users' businesses and "handles payment regulation"; payouts go to the user's own bank account; revenue share 10% of GoCardless fees, or app fees up to 50% of a payment (not both). GoCardless's EEA regulated entity for Irish merchants was not shown on its legal pages (only GoCardless Ltd, FCA 597190) [C]; an EEA entity (GoCardless SAS, France) is used for EEA merchants [B].

**C. Property Services Regulatory Authority (PSRA) - Irish letting-agent licensing**
- Property Services (Regulation) Act 2011 s.2 [C]: "property service" means the provision, for consideration, in the State, of (a) auction of property other than land, (b) purchase or sale of land, (c) "the letting of land", (d) property management services (defined as management of a multi-unit development on behalf of a management body). "Client moneys" are moneys received by a licensee in the course of providing a property service, held in a "client account".
- PSRA FAQ [C, timestamp 2 June 2026]: persons providing letting of land in the State "require a licence from the Authority before providing such services"; licence fee EUR 1,380 (company, partnership or sole trader) + EUR 200 contribution to the Property Services Compensation Fund.
- PSRA letting page [C, updated 12 Aug 2026]: "If management of the property is to be provided once the property has been let, this must be addressed in the Property Services Agreement."
- [I] A platform that collects and holds rent "on behalf of" landlords for a fee looks like a letting agent handling client moneys. A platform that only provides software, with rent paid to the landlord's own PSP account, is far less exposed. Get an Irish legal opinion before marketing "we collect your rent".

**D. Deposits and upfront payments (Ireland)**
- RTB [C]: "A landlord cannot ask for a deposit that is more than one month's rent." Tenants have a right to "Receipts for rent and other payments" [C, RTB students page].
- Citizens Information [C, page edited 5 March 2026]: "You cannot be forced to make upfront payments of more than 2 month's rent. This includes a deposit of a month's rent and one month's rent in advance." Students in student-specific tenancies can opt out only "if the student is paying rent and tuition to the same provider". "The Residential Tenancies (Amendment) Act 2015 provides for a tenancy deposit protection scheme, where the RTB would manage and hold deposits ... These provisions are not yet in effect."
- [I] With no statutory custodial scheme, deposits sit with the landlord. Platform options: (a) collect the deposit as a Pay by Bank payment into the landlord's connected account and record it (Stripe Pay by Bank refunds are possible for 730 days and can be partial, which fits deposit returns with deductions [C]); (b) note that a refund on a direct charge fails if the connected account balance is insufficient (non-card methods "fail" rather than pend [C]) - the landlord must keep or top up funds; (c) do not hold deposits in a platform account.
- Rent books/receipts [C, Citizens Information rent books page, edited 11 Sept 2025]: for EFT payments the landlord must record the payment in the rent book or give a written receipt within 3 months showing amount, purpose, date and period; parties can agree that the EFT record counts as a receipt. [I] Auto-generated receipts per payment are a cheap compliance feature.

**E. Cross-dimension legal flags (not rails, but material)** [C, Citizens Information "Changes to the rules for renting from March 2026", edited 18 Sept 2026]
- Residential Tenancies (Miscellaneous Provisions) Act 2026: tenancies created on or after 1 March 2026 become "tenancies of minimum duration" (6-year cycles) once the tenant has rented for 6 months without a valid notice of termination; "larger landlords" = 4+ tenancies or a property containing 4+ tenancies (companies always larger). Tenants can still end tenancies with notice. [I] Academic-year lets in houses (not student-specific accommodation) may cross the 6-month mark - the legal dimension should check how this affects Sept-May leases and room-by-room tenancies.
- From 1 March 2026 notices can be sent electronically (e.g. email) to a contact point the other person uses; "The electronic system you use must record that the notice has been sent." Relevant to the messaging dimension (WhatsApp/SMS audit trail).

### 2.9 Cost on a EUR 700/month room (per payment, ex VAT, provider fees only; platform's own fee excluded)

| Rail / provider | Formula [C] | Cost on EUR 700 | Cost on EUR 3,150 semester lump sum [I computed] | Notes |
|---|---|---|---|---|
| SEPA DD - Stripe | EUR 0.35 | **EUR 0.35** | EUR 0.35 | +EUR 3.50 per failure, +EUR 15 per dispute; T+6 confirmation |
| SEPA DD - Mollie | EUR 0.35 | EUR 0.35 | EUR 0.35 | mandate via first Pay by Bank payment (EUR 3.40 on that payment) |
| SEPA DD - GoCardless Standard | 1% + EUR 0.20, cap EUR 2 | EUR 2.00 | EUR 2.00 | Advanced: EUR 2.50 |
| SEPA DD - Adyen | processing fee + EUR 0.27 | ~EUR 0.38-0.40 [I] | same | minimum invoice applies |
| Pay by Bank - Stripe | 0.5% + EUR 0.25, cap EUR 5 | EUR 3.75 | EUR 5.00 | BOI/PTSB/Revolut only |
| Pay by Bank - Mollie | 0.45% + EUR 0.25 | EUR 3.40 | EUR 14.43 | no cap shown |
| Open Banking - Fire | 20c + 0.2% | EUR 1.60 | EUR 6.50 | + EUR 10/month Fire account |
| VBAN transfer - Stripe | 0.5%, cap EUR 5 | EUR 3.50 | EUR 5.00 | first 1,000 VBANs free |
| Inbound transfer to Fire account | EUR 0.29 | EUR 0.29 | EUR 0.29 | + EUR 10/month; EUR 50 per extra IBAN |
| Card - Stripe standard EEA | 1.5% + EUR 0.25 | EUR 10.75 | EUR 47.50 | not surchargeable |
| Card - Stripe premium EEA | 2.8% + EUR 0.25 | EUR 19.85 | EUR 88.45 | |
| Card - Stripe international (+FX) | 3.15% + EUR 0.25 (+2%) | EUR 22.30 (EUR 36.30) | EUR 99.48 (EUR 162.48) | |
| Card - Mollie EEA consumer | 1.80% + EUR 0.25 | EUR 12.85 | EUR 56.95 | |
| Revolut Pay - Stripe | 1.5% + EUR 0.25 | EUR 10.75 | EUR 47.50 | |
| Add-on: Stripe Billing | 0.7% | +EUR 4.90 | +EUR 22.05 | avoid by own scheduler |
| Add-on: Stripe Invoicing Starter | 0.4% | +EUR 2.80 | +EUR 12.60 | |
| Add-on: Stripe Connect "you handle pricing" | 0.25% + EUR 0.10 per payout; EUR 2/active account/month | ~EUR 1.75 + share of EUR 0.10 and EUR 2 | ~EUR 7.88 + ... | avoid by "Stripe handles pricing" |

Academic year per room (9 monthly rents + EUR 700 deposit = 10 payments of EUR 700) [I computed]:
- Stripe: DD for 9 rents + Pay by Bank for deposit = 9 x 0.35 + 3.75 = **EUR 6.90**
- GoCardless Standard (all DD): 10 x 2.00 = **EUR 20.00**
- Stripe VBAN/standing order for all: 10 x 3.50 = **EUR 35.00**
- Stripe Pay by Bank monthly links: 10 x 3.75 = **EUR 37.50**
- Fire (landlord-owned account, transfers): 10 x 0.29 = EUR 2.90 + EUR 120/yr account fee per landlord + EUR 50 per extra IBAN
- Stripe EEA card for everything: 10 x 10.75 = **EUR 107.50**

Per 5-bed house per month on Stripe DD: 5 x EUR 0.35 = EUR 1.75.

---

## 3. Implications for the founder's app

### Copy
- **"Status by construction" via a regulated PSP, landlord as merchant**: Stripe Connect direct charges (landlord onboarded as connected account, KYC by Stripe, payouts to the landlord's BOI IBAN) or GoCardless OAuth partner. The app listens to webhooks (payment succeeded/failed/disputed, payout paid) and shows per-tenant and per-house status. The "BOI vital" requirement is then met by: rent status from the PSP + payout reference matching in BOI (optionally confirmed via AIS, see B1 notes) [I].
- **Unique account per tenant** (OpenRent/Goodlord pattern) via Stripe IE-localised VBANs for tenants who prefer standing orders; no chargebacks; automatic attribution even for odd amounts [C for features; I for fit].
- **Pay-by-bank for move-in money** (deposit + first month) - instant, strongly authenticated, not disputable; partial refunds up to 730 days for deposit returns [C].
- **Automated reminders and chasers** before/after due dates (Goodlord, OpenRent) - pairs with the messaging dimension; a "pay now" Pay by Bank link in a WhatsApp/SMS reminder converts arrears quickly [I].
- **Receipts that meet Irish rent-book rules** (amount, purpose, date, period) generated per payment [C rule; I feature].

### Design for the joint-lease reality [I]
- Model the lease (joint or individual) separately from payment obligations: always create one obligation per occupant (room share), each with its own payer (student or parent) and rail (DD mandate / VBAN / card). Show both "per tenant" and "per house" arrears, because under a joint tenancy all tenants are liable for the whole rent while the landlord wants to know who is short.
- Allow "payer is not the tenant" (parents): DD mandates and VBAN payments from a parent's account; receipts addressed to the tenant with payer shown.
- Support semester or annual lump sums: capped fees (Stripe PbB/VBAN cap EUR 5; GoCardless cap EUR 2) make large payments cheap; Stripe DD limit EUR 10,000 per transaction and EUR 10,000/week for new users [C].
- Utilities: per-occupant split of electricity bills can reuse the same rails (one-off DD or pay link); Zippay "split" cannot be integrated [C/I].

### Avoid
- Pooling rent or deposits in a platform bank account (PI/EMI licence risk; PSRA client-money risk) [I based on C].
- Relying on the commercial agent exclusion - narrowed by the PSR [C].
- Stripe Billing (0.7%) and Invoicing (0.4%) for simple rent schedules [C].
- Destination charges for rent (platform bears disputes/refunds) [C].
- Surcharging tenants for DD, pay-by-bank or EEA consumer cards [C Art 62(4)].
- Making cards the default (EUR 10.75-36.30 per EUR 700) [C].
- Adyen/Swan/ClearBank-type infrastructure at seed stage (minimum invoices, EUR 2,990+/month, licence prerequisites) [C/B].

### Gaps to exploit [I]
- AIB payers are not covered by Stripe Pay by Bank - a provider that covers AIB for pay-by-bank (to be confirmed: Mollie, TrueLayer, Yapily, Volt, Fire) would remove the main coverage gap; otherwise default AIB users to DD.
- No Irish equivalent of OpenRent's GBP 10/month "unique account per tenancy + same-day visibility" was identified in this session (not searched - search budget exhausted); the Stripe VBAN + Connect stack makes it buildable in Ireland at ~EUR 3.50 per EUR 700 payment, or ~EUR 0.35 with DD.
- Student-specific flows (parent payer, semester lump sums, academic-year schedules, international first payments by card) are absent from generic landlord tools reviewed.
- The 9 April 2027 instant-payment deadline for PIs/EMIs (e.g. Fire, Stripe's EMI, Modulr, Wise) should make instant push payments into virtual IBANs standard across providers in 2027 [C deadline; I effect].

### Recommended rail stack (small student landlords; tenants mostly AIB/BOI/Revolut) [I]
1. Landlord onboarding: Stripe Connect (Stripe-hosted onboarding, "Stripe handles pricing" so the landlord pays Stripe's fees directly; platform charges a subscription or application fee). Payout schedule weekly/monthly to the landlord's BOI IE IBAN.
2. Move-in: deposit + first month via Stripe Pay by Bank (BOI/PTSB/Revolut) - EUR 5.00 on a EUR 1,400 combined payment (cap); AIB users: SEPA DD (EUR 0.35, but 6 business days and reversible) or VBAN transfer (EUR 5.00 cap).
3. Monthly rent: SEPA DD mandate from student or parent (EUR 0.35 per EUR 700), pre-notified by the app (Stripe allows notice as late as 2 calendar days if the mandate says so).
4. Opt-out path: tenant-specific IE VBAN for standing orders (EUR 3.50 per EUR 700; non-reversible).
5. Last resort: cards / Revolut Pay / Apple Pay (EUR 10.75+), mainly for non-EEA students' first payment.
6. Alternative if the founder prefers GoCardless's DD tooling (notifications, Success+ retries, Verified Mandates): GoCardless partner at EUR 2.00 per EUR 700 (EUR 2.50 Advanced), partner revenue 10% of GoCardless fees or an app fee.

---

## 4. Open questions (for fact-checker / next research round)

1. Which pay-by-bank providers actually support **AIB** (and An Post Money, credit unions) for Irish payers today? Stripe lists only BOI, PTSB, Revolut; TrueLayer's bank list sits behind its Console; Mollie and Yapily do not name banks.
2. Does GoCardless offer Pay by Bank / "instant first payment" to Irish payers in EUR, and which GoCardless entity contracts with and is authorised for Irish merchants (GoCardless SAS? [B])? What are GoCardless's SEPA failure/chargeback fees in Ireland (not on the pricing page)?
3. Stripe Connect for individual (non-company) Irish landlords: KYC requirements, acceptance of residential rent as a business category, and whether connected-account balances can hold a deposit for a full academic year (manual payouts limits).
4. Stripe SEPA DD product table shows "Off-session payments: not supported" while the save-for-future guide says stored mandates can collect future payments - confirm the right API pattern for platform-scheduled debits without Stripe Billing.
5. Will Irish banks' Verification of Payee return "match" for Stripe IE VBANs named after the landlord/connected account? Test with BOI, AIB, Revolut.
6. Legal: does a SaaS that schedules and initiates collections on landlords' own PSP accounts, and charges per payment, fall within "property service" (letting) under the 2011 Act? How does the Central Bank view the technical-service-provider exclusion for such platforms?
7. Final PSR/PSD3 adoption: EP plenary indicatively 14 Dec 2026 - confirm vote, OJ publication date, and therefore the 21-month application date.
8. Revolut Pay direct (Revolut Business merchant) pricing in Ireland; Revolut Business API ability to create per-tenant IBANs; Wise Business EUR IBAN country for Irish users - sites blocked or silent.
9. ClearBank Europe, Banking Circle, Currencycloud: IBAN countries, minimums - sites blocked.
10. Zippay merchant/API roadmap (Synch Payments site unreachable here).
11. Rent Tax Credit: parents paying a student child's rent can claim [B]; confirm current amount/years and what landlord details/receipts the app should show (revenue.ie URLs tried returned 404).
12. Tenancy law (cross-dimension): how the 2026 tenancy-of-minimum-duration rules apply to Sept-May student lets in houses and to room-by-room tenancies counted as "4 or more tenancies".
13. Fire.com: will it onboard individual landlords (sole traders "may" be accepted)? Is "Minimum fee EUR 1.25" on the pricing page tied to FX only (layout suggests FX)?

---

## 5. Sources (all accessed 5 Dec 2026)

Stripe
- https://stripe.com/ie/pricing (cards, SEPA DD headline, Connect, payouts, disputes)
- https://stripe.com/ie/pricing/local-payment-methods (SEPA DD EUR 0.35 / EUR 3.50 failed / EUR 15 disputed; SEPA bank transfer 0.5% cap EUR 5, VBAN terms; Pay by Bank 0.5% + EUR 0.25 cap EUR 5; Revolut Pay 1.5% + EUR 0.25)
- https://docs.stripe.com/payments/sepa-debit (timing T+6, limits, disputes 8 weeks/13 months, mandates, Connect rules, prohibited aggregators)
- https://docs.stripe.com/payments/sepa-debit/set-up-payment.md?payment-ui=elements (saved mandates for future payments)
- https://docs.stripe.com/payments/bank-transfers (IBAN localisation DE/FR/IE/NL; customer balance; 75/90-day rules; Connect limits)
- https://docs.stripe.com/payments/pay-by-bank (IE GA; BOI, PTSB, Revolut; no disputes; 730-day refunds; recurring private preview with Bacs)
- https://docs.stripe.com/payments/revolut-pay (IE eligible; recurring; 120-day disputes)
- https://docs.stripe.com/connect/charges (direct vs destination charges, refunds/disputes)
- https://stripe.com/ie/connect/pricing (EUR 2/active account; 0.25% + EUR 0.10 per payout when platform handles pricing)
- https://docs.stripe.com/payouts (Ireland 7 calendar days initial / 3 business days default; min EUR 1)
- https://stripe.com/ie/billing/pricing (0.7%)
- https://stripe.com/ie/invoicing/pricing (0.4% / 0.5%)
- https://stripe.com/ie/legal/ssa (contracting entity Stripe Payments Europe, Limited)

GoCardless
- https://gocardless.com/en-ie/pricing/ (1% + EUR 0.20 cap EUR 2; 1.25% + EUR 0.20 cap EUR 2.50)
- https://gocardless.com/guides/sepa/timings/ (last edited Aug 2026)
- https://docs.gocardless.com/billing-requests/overview (Pay by Bank GBP/EUR SEPA Instant; VRP GBP only)
- https://docs.gocardless.com/docs/partner-integrations ; https://docs.gocardless.com/docs/partner-integrations/how-partner-integrations-work ; https://docs.gocardless.com/docs/partner-integrations/reconciliation-and-payouts (own accounts; payouts direct; 10% revenue share or app fee <=50%)
- https://gocardless.com/en-ie/legal/ (GoCardless Ltd FCA 597190 only)

Mollie / Adyen
- https://www.mollie.com/en/pricing
- https://www.mollie.com/en/payments/pay-by-bank
- https://docs.mollie.com/docs/pay-by-bank (IE consumers; RoE settlement 2 days)
- https://docs.mollie.com/docs/sepa-direct-debit (settlement 9 business days; first payment methods)
- https://www.adyen.com/pricing (US-localised view)

Open banking / vIBAN providers
- https://docs.truelayer.com/ ; https://docs.truelayer.com/docs/supported-providers-table.md ; https://docs.truelayer.com/docs/eu-payments-ui-reference.md ; https://docs.truelayer.com/docs/select-a-scheme-for-payments.md ; https://docs.truelayer.com/docs/bank-on-file-basics.md ; https://docs.truelayer.com/docs/merchant-accounts.md
- https://www.yapily.com/pricing ; https://www.yapily.com/coverage
- https://www.volt.io/ ; https://www.volt.io/market-coverage/
- https://fire.com/ ; https://fire.com/services/open-banking-payments/ ; https://fire.com/services/payment-and-accounts/ ; https://fire.com/support/faqs/ ; https://fire.com/legal/business-pricing/
- https://www.modulrfinance.com/ ; https://www.modulrfinance.com/product/account-services ; https://www.modulrfinance.com/pricing
- https://www.swan.io/pricing ; https://www.swan.io/
- https://www.treezor.com/services/local-iban/ ; https://www.treezor.com/services/virtual-iban/
- https://wise.com/ie/business/
- https://developer.aib.ie/api-products-benefits-ROI (AIB ROI APIs: Accounts, Payments, Confirmation of Funds, Credit Cards)

Irish instant / banks
- https://www.zippay.ie/
- https://personalbanking.bankofireland.com/bank/current-accounts/third-level-account/
- https://personalbanking.bankofireland.com/ways-to-bank/mobile-banking/digital-banking/

EU law
- https://eur-lex.europa.eu/eli/reg/2024/886/oj/eng (Instant Payments Regulation)
- https://eur-lex.europa.eu/eli/dir/2015/2366/oj/eng (PSD2: recital 11, Arts 3(b), 3(j), 4(22), 7, 10, 62, 71, 76, 77)
- https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:52023PC0367 (PSR proposal, recital 11, 18-month proposal)
- https://finance.ec.europa.eu/consumer-finance-and-payments/payment-services/payment-services_en (political agreement 27 Nov 2025)
- https://oeil.europarl.europa.eu/oeil/en/procedure-file?reference=2023/0210(COD) (PSR status)
- https://oeil.europarl.europa.eu/oeil/en/procedure-file?reference=2023/0209(COD) (PSD3 status)
- https://data.consilium.europa.eu/doc/document/ST-8543-2026-REV-1/en/pdf (PSR Council first-reading position: Art 2(3)(c), Art 66, Art 124)
- https://data.consilium.europa.eu/doc/document/ST-8535-2026-REV-1/en/pdf (PSD3 Council first-reading position: Art 5 initial capital, Annex I)
- https://www.ecb.europa.eu/paym/integration/retail/instant_payments/html/index.en.html (context only)

Irish official
- https://www.irishstatutebook.ie/eli/2011/act/40/section/2/enacted/en/html (Property Services (Regulation) Act 2011 s.2 - fetched via curl)
- https://www.psr.ie/consumers-information/faqs/ ; https://www.psr.ie/licensees/letters-of-engagement/letting/
- https://rtb.ie/renting/rights-responsibilities/security-deposits/ ; https://rtb.ie/renting/beginning-a-tenancy/students/
- https://www.citizensinformation.ie/en/housing/renting-a-home/tenants-rights-and-responsibilities/tenants-rights-and-obligations/
- https://www.citizensinformation.ie/en/housing/renting-a-home/tenants-rights-and-responsibilities/rent-books/
- https://www.citizensinformation.ie/en/housing/renting-a-home/tenants-rights-and-responsibilities/sharing-rented-accommodation/
- https://www.citizensinformation.ie/en/housing/renting-a-home/changes-to-the-rules-for-renting-from-march-2026/

Landlord tools
- https://www.openrent.co.uk/rentcollection/about ; https://www.openrent.co.uk/our-pricing
- https://www.goodlord.com/letting-agent-solutions/tenant-payments ; https://www.goodlord.com/platform/integrations/payments-integrations
- https://www.payprop.com/uk/pricing
- https://www.usehammock.com/pricing
- https://www.arthuronline.co.uk/pricing/
- https://www.turbotenant.com/pricing/
- https://www.baselane.com/rent-collection
- https://rentredi.com/pricing/

Tried but blocked/unavailable (no facts taken from them): revolut.com (403), aib.ie and ptsb.ie (403), clear.bank (403), bankingcircle.com (403/404), europeanpaymentscouncil.eu (403), synchpayments.ie (DNS not allowed), token.io and currencycloud.com (JS-only), avail.co (fetch refused), revenue.ie Rent Tax Credit URLs (404), gocardless instant-bank-pay pages (404).
