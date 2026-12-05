# B1a: Bank of Ireland (ROI). Open-banking access, licensing, data quality, fallbacks and reconciliation

Research date: 5 December 2026. Scope: Bank of Ireland in the Republic of Ireland ("BOI ROI", The Governor and Company of the Bank of Ireland). Bank of Ireland (UK) plc is a separate legal entity on the Open Banking Directory and is out of scope except where contrasted.

Evidence labels:
- **[F]** confirmed fact from a primary source (BOI, regulator, legislation, official vendor docs).
- **[V]** vendor marketing claim.
- **[S]** secondary source (press, blogs, forums, community configs).
- **[I]** my own inference or calculation.

Method note: I read BOI's live MuleSoft Anypoint developer portal pages, BOI customer and business-banking pages and PDFs (including the BOL Customer Handbook, April 2026 edition), the Central Bank of Ireland (CBI) registers (as at 1 Dec 2026), EUR-Lex texts (PSD2, RTS 2018/389, Delegated Reg. 2022/2360, IPR 2024/886, DORA), EBA and EDPB documents, and Xero, Intuit and Stripe pages. The shared web-search budget ran out partway through. Items I could not verify are marked "not verified" and listed in Section 9. They include the Sage, Surf Accounts and Big Red Book feeds, the exact narrative format of incoming credits at BOI, and Revolut/N26/bunq payer-name formats.

---

## 1. Summary

1. **BOI ROI has a working PSD2 account-information API, and BOI does not charge for it.** It follows the UK Open Banking (OBIE) standard, not Berlin Group. AIS v3.1.8 and v4.0 are both marked Live for ROI 365 Online and ROI Business On Line (BOL). Docs are on MuleSoft Anypoint portals (`bankofireland`, `boi-sandbox`). Sandbox and production are both free ("There is no charge for using either the Sandbox or the production environment"). [F] Sources: BOI API FAQ; BOI APIs matrix.
2. **Production access requires PSD2 authorisation.** You need registration as an AISP by an NCA (the CBI, or another EEA NCA via passporting), eIDAS QWAC and QSealC certificates (ROI accepts *only* eIDAS PSD2-profile certificates), enrolment in the Open Banking Directory with a Software Statement, and Dynamic Client Registration with BOI. ROI and UK are onboarded separately. [F] Source: BOI Getting Started.
3. **ROI AIS covers only accounts, balances and transactions.** Beneficiaries, standing orders, statements, parties and direct debits are not available for ROI. History is up to **1 year** for current and demand-deposit accounts; credit cards return only the current statement cycle. Unattended (landlord-not-present) access is capped at **4 calls per 24 h**. Access tokens last 5 minutes. **ROI refresh tokens last 180 days**, so the landlord must re-authenticate with BOI roughly twice a year. [F] Source: BOI AIS implementation pages.
4. **Biggest data-quality problem: BOI does not populate payer fields in the API.** The list of fields BOI says it does *not* populate includes `DebtorAccount`, `DebtorAgent`, `TransactionReference`, `BankTransactionCode`, `StatementReference` and `SupplementaryData`. You get an amount, dates, a status, a BOI proprietary code (about 190 codes such as "Credit", "Lodgement", "Funds Transfer") and a free-text `TransactionInformation` narrative, which is masked if it contains sensitive data. The payer's name and the tenant's reference can therefore only be found by **parsing that narrative**. Its exact format for incoming SEPA credits is not published (open question). [F] / [I]
5. **The API does not push a notification when money arrives.** BOI's Event Notification API (v4.0, Live for ROI) covers SEPA Instant *payment-initiation* settlement and consent revocation only. Detecting rent means polling: up to 4 times a day unattended, or whenever the landlord opens the app. SEPA Instant credits now land in ≤10 s, 24/7, so **polling frequency, not clearing, sets the detection latency**. [F] / [I]
6. **Landlords authenticate in the BOI mobile app.** App-to-app and browser-to-app redirection have been available since Nov 2020, and the BOI app has replaced the old KeyCode app. **Customers who use only a physical security key (PSK) cannot use open banking.** For BOL, the administrator must enable "Access to Third Party" and give the user "View Accounts" permission, and login uses a 6-digit code from the Approve app. [F]
7. **Getting your own CBI AISP registration is slow and expensive.** The CBI AISP register (as at 1 Dec 2026) lists **6 active AISPs, 1 withdrawn, and no agents**. There is no application fee, no capital requirement and no safeguarding requirement. You do need Irish "substance", a board with independent non-executive directors, Fitness & Probity-approved PCF holders, DORA compliance, AML compliance if you are a "designated person", and **professional indemnity insurance (PII) under the EBA formula**. By my calculation the PII floor for a new AIS-only firm is **€150k of cover a year, or €200k if the same entity runs other business**, with no excess allowed. The statutory decision period is 3 months from a complete application, but the CBI warns gathering the information "can take over 12 months". [F] / [I]
8. **A startup does not need its own licence to use the data.** EBA Q&A 2018_4098 says a licensed AISP may transmit consolidated account information to a third party, such as the landlord SaaS, with the account holder's explicit agreement. GDPR then governs the third party's use. TrueLayer (Ireland) Ltd is a CBI-authorised payment institution whose permissions include AIS (service 8). Other aggregators passport in; the sibling report covers them. The UK-style "agent of an AISP" model has **no registered example in Ireland** (no agents on the CBI AISP register, and none for TrueLayer IE). [F] / [I]
9. **Reading BOI data through accounting software does not work for rent confirmation.** Xero formally declined on 6 May 2026 to expose unreconciled bank-statement lines through its public API. Only reconciled transactions are readable. QuickBooks' Irish bank feeds are run by **Intuit Ireland Software Ltd**, a CBI-registered AISP since 2 Apr 2024, and I found no documented API for unreviewed feed lines. [F] / [I]
10. **Non-API fallbacks:**
    - 365 Online: CSV export of "recent" transactions from current and demand-deposit accounts. Not available for credit cards or in the mobile app.
    - BOL: 90-day statement export as CSV.
    - eStatements as PDF.
    - MT940 daily statements for larger businesses (fees not published).
    - BOL File Gateway handles pain.001/pain.008 uploads and pain.002 reports only. I found no camt.053 or BAI statement service.
    - BOI's documented app alerts do **not** include incoming-credit ("money in") alerts.
    [F]
11. **SEPA Instant and Verification of Payee (VoP) change the rent experience.**
    - SEPA Instant is BOI's **default** for 365 Online payments, at no extra fee.
    - VoP has been live at BOI since 5 Oct 2025 (legal deadline 9 Oct 2025). BPFI specifically names "rent" as a vague payee label people must fix.
    - BOI imposes a **€1,000 daily limit for the first 48 hours** on new payees. This affects students paying a deposit plus first month.
    - VoP checks the payee name only. It does not change what payer data the landlord's API feed shows, which is still narrative only.
    [F]
12. **Collecting rent through the platform gives deterministic matching but changes the money flow.** Examples: Stripe "SEPA Bank Transfer" with a virtual IBAN per customer at 0.5% capped at €5; Stripe SEPA Direct Debit at €0.35; GoCardless at 1% + €0.20 capped at €2 (Standard plan). The trade-off is that rent no longer lands directly in the landlord's BOI account, and SEPA Direct Debit gives payers an unconditional 8-week refund right. Prices checked 5 Dec 2026. [F]

**Bottom line [I]:** Build the BOI connection through a licensed aggregator, reading only credits and polling about 4 times a day. Add a fixed, per-tenant alphanumeric reference scheme, a matching engine that tolerates messy narratives, and CSV/PDF upload as a fallback. Consider per-tenant virtual IBANs or pay-by-bank as an optional "premium certainty" collection mode. Do not pursue your own AISP registration until scale justifies it.

---

## 2. Profiles and comparison tables

### 2.1 BOI ROI open-banking offering: portals, standard, versions

| Item | Detail | Label / source |
|---|---|---|
| Portals | MuleSoft Anypoint Exchange portals: `eu1.anypoint.mulesoft.com/exchange/portals/bankofireland/` (production docs) and `/boi-sandbox/` (sandbox docs). Legacy `/openbanking/` portal (2019 v2.0 docs) is still online. The FAQ also points to "Developer Hub: developer.bankofireland.com". Legacy BOI "Third Party Hub" manual onboarding was retired on 6 July 2020 in favour of DCR. | [F] Anypoint portal home; BOI API news page |
| Standard | OBIE (UK Open Banking) Read/Write APIs: "We currently provide the Open Banking Read/Write APIs that were developed by Open Banking Limited." Sandbox and production use the same specs as the UK (CMA9). | [F] BOI API FAQ |
| Versions | AIS documented as conforming to OBIE Account & Transaction spec **v3.1.8**; a "4.0" asset family also exists (AIS, PIS, CoF, Event Notification 4.0). DCR **v3.3**. | [F] Anypoint AIS pages; BOI APIs matrix |
| Services | AIS, PIS, CoF (CBPII); Event Notifications; VRP (UK only). | [F] BOI APIs matrix |
| Sandbox | Free. Not regulated. 500 requests/hour per API. Test eIDAS certificates via the `qtsp-batch` API. Sandbox apps cannot be promoted to production. **Keyfactor certificates will be supported in sandbox from 10 December 2026** (Entrust remains supported). | [F] BOI API FAQ; Getting Started |
| Cost to TPPs | "There is no charge for using either the Sandbox or the production environment." | [F] BOI API FAQ |
| Announcements page | bankofireland.com/api is stale. The last dated news is Nov 2020 (App-to-App and Browser-to-App redirection). The Anypoint portal is current (it carries the Dec 2026 Keyfactor note). | [F] |

### 2.2 Endpoint matrix (BOI "BOI APIs" page)

Column order follows the page's header labels: BOI Sandbox | Bank of Ireland (ROI) 365 online | ROI BOL | Bank of Ireland UK 365 online | UK BOL. The page flattens the table, so the mapping is inferred from label order [I]. Legend: L = Live, NA = not available on channel, FV = future version.

| API / endpoint | Sandbox | ROI 365 | ROI BOL | UK 365 | UK BOL |
|---|---|---|---|---|---|
| AIS v4.0: consents, /accounts, /balances, /transactions | FV | **L** | **L** | L | L |
| AIS v3.1.8: consents, /accounts, /balances, /transactions | L | **L** | **L** | L | L |
| AIS: /beneficiaries, /scheduled-payments | L (3.1.8) | NA | NA | L | L |
| AIS: /standing-orders, /statements, /statements/{id}/file | L (3.1.8) | NA | NA | L | NA |
| AIS: /parties, /party, /direct-debits, /offers | NA | NA | NA | NA | NA |
| PIS v4.0: domestic payments | FV | L | L | L | L |
| PIS: domestic scheduled payments (v4.0) | FV | L | FV | L | L |
| PIS: file payments (v3.1.8) | L | NA | L | NA | L |
| PIS: international payments | L | FV | FV | FV | FV |
| CBPII (funds confirmation) v4.0 | FV | L | L | L | L |
| Event Notification v4.0 (subscriptions, /events) | FV | L | L | L | L |
| **VRP v3.1.10 (domestic VRP)** | L | **NA** | **NA** | L | L |

Implications [I]:
- ROI gives you balances and transactions and nothing richer.
- **There is no VRP in ROI**, so the UK-style "sweeping" or recurring pay-by-bank for rent is not possible from BOI accounts.
- PIS from a tenant's BOI account works (domestic payments, and SEPA Instant via TPPs per BOI's customer page).

### 2.3 Accounts and channels covered (ROI)

| Topic | Detail | Label / source |
|---|---|---|
| Channels | Two separate OAuth authorisation servers: `auth.ob.bankofireland.com/oauth/as/b365/` (365 Online) and `/oauth/as/bol/` (Business On Line). "365 credentials will not work on Business On Line and vice versa." | [F] Getting Started; BOI 2020 notice (search snippet) |
| Accounts | "Online payment accounts" visible in 365 Online or BOL: current accounts, demand-deposit accounts, credit cards. API docs list PCA, BCA, Demand Deposit, consumer and commercial credit cards. Accounts must be visible in the online channel to be selectable. | [F] BOI help-roi; BOI API FAQ; AIS implementation notes |
| Joint accounts | Joint personal accounts need joint-holder access enabled for open banking. BOI treats joint requests "as if both of you have made the request". | [F] BOI API FAQ; help-roi |
| BOL prerequisites | Administrator must enable "Access to Third Party" plus user permissions ("View Accounts" for AIS, "Make Payments" for PIS). Admins manage and disconnect TPPs under Admin > Open Banking Connections. | [F] BOI API FAQ; help-roi |
| Newer business platform | None found. BOL is still BOI's business channel per the BOL Customer Handbook (April 2026 edition, June 2026 brand update). The Approve App is mandatory for login, push approvals and one-time codes. | [F] BOL Handbook |
| Revocation | 365: Profile > Open Banking Connections. BOL: Admin > Open Banking Connections. Since an Aug-2022 release, revocation disables refresh tokens and fires an event notification. | [F] help-roi; AIS implementation notes |

### 2.4 Transaction data available via BOI AIS (ROI)

| Field (OBIE) | Populated by BOI? | Notes | Label / source |
|---|---|---|---|
| TransactionId | Yes | "Each transaction gets a unique identifier" (consumer credit cards excepted in older docs). Use for de-duplication. | [F] |
| Amount, CreditDebitIndicator | Yes | | [F] example |
| Status | Yes | Example shows "Pending"; how pending items behave in production is undocumented. | [F] example; open question |
| BookingDateTime, ValueDateTime | Yes | | [F] example |
| TransactionInformation (narrative) | Yes | **Only source of payer name and reference.** "Narrative is masked if it contains sensitive payment data." | [F] |
| ProprietaryBankTransactionCode.Code | Yes | About 190 codes. Credit-side codes include "Credit" (611, 612, 616, 688, 760, 840, 850, 878, 930, 970, 990), "Lodgement" (600, 610, 649, 739, 769), "Funds Transfer" (30, 270, 310, 331–335, 548, 549, 569, 621, 623, 629, 640, 830, 931–935), "Standing Order" (200, 960), "Reversal" (0). No explicit SEPA or SEPA Instant code labels. | [F] Transaction Codes page |
| Balance (per transaction) | Partial | "The balance is returned on the last transaction date, not for each transaction." | [F] |
| TransactionReference, StatementReference | **No** | Listed as "not populated by BOI". | [F] AIS v4.0 and v3.1.8 examples pages |
| DebtorAccount, DebtorAgent, CreditorAccount, CreditorAgent | **No** | Same list. No payer IBAN, BIC or structured name. | [F] |
| BankTransactionCode (ISO), ChargeAmount, CurrencyExchange, CardInstrument, SupplementaryData, TransactionMutability | **No** | Same list. | [F] |
| Permissions honoured | 17–18 listed, including **ReadTransactionsCredits** and ReadTransactionsDebits as separate permissions. ReadParty, ReadPartyPSU and ReadOffers are rejected. ReadPAN returns a masked PAN. | Requesting credits only is a data-minimisation option; check whether the aggregator lets you choose permissions. | [F] AIS page; [I] |
| History | "Up to one year of data for PCA, BCA and Demand Deposit accounts, from the current date"; credit cards: current statement cycle only. | BOL's own UI keeps 90 days; whether BOL accounts return 12 months through the API is unconfirmed. | [F]; open question |
| Pagination / filtering | Pagination for PCA, BCA, DDA only; filtering supported. | | [F] |

### 2.5 Limits, tokens, consent, re-authentication

| Rule | BOI ROI implementation | Legal basis | Label / source |
|---|---|---|---|
| Unattended access | "no more than four times in a 24-hour period" when the PSU isn't actively requesting. Unrestricted when the PSU is present (signalled by the `x-fapi-customer-ip-address` header). | RTS 2018/389 Art 36(5): ≤4 per 24 h unless the AISP and ASPSP agree more, with PSU consent. | [F] AIS v4.0 page; EUR-Lex |
| Access token | 5 minutes (`expires_in: 299`). | | [F] |
| Refresh token / re-auth | "For ROI AISP, 90 days re-authentication of Refresh Token has been updated to 180 days." UK: long-lived. Remaining refresh-token duration is exposed in the ID token. | Delegated Reg. (EU) 2022/2360, new Art 10a: SCA required at first AISP access and when "more than 180 days have elapsed"; applies from **25 July 2023**. | [F] |
| Consent duration | "agreed between the TPP and the customer and can be long-lived", but bounded by the 180-day re-auth. | | [F] BOI API FAQ |
| Inconsistency | BOI's *customer* PSD2 page still says "we will ask you to authenticate yourself at least every 90 days". | Treat the developer docs (180 days) as authoritative, and expect customer confusion. | [F] help-roi; [I] |
| Re-registration risk | BOI notice: certain certificate changes require TPPs to register a new client ID, which "will also invalidate all pre-existing long lived consents". | Relevant only if you run your own licence. | [S] search snippet of BOI API notice; not re-verified |

### 2.6 SCA journey (ROI)

- **365 Online with the app**: login with 3 digits of the 365 PIN or biometrics (biometrics not allowed for payments); payments need a swipe to approve. **Without the app**: user ID, date of birth and 3 PIN digits, then approve in the BOI app. [F] help-roi
- **BOL**: username plus a 6-digit Secure Code from the Approve app. [F] help-roi
- App-to-App and Browser-to-App redirection have been live since Nov 2020 [F BOI API news]. "The Bank of Ireland app replaces the KeyCode app previously used to login to use Open Banking services." [F] help-roi
- **PSK users excluded**: "As PSK users do not have a registered mobile device, they can't approve requests and so cannot use open banking." [F] help-roi
- PIS SEPA Instant payments made via a TPP trigger an outcome notification on the customer's primary device if notifications are enabled. [F] help-roi

### 2.7 Availability, performance, fallback, known issues

| Topic | Finding | Label |
|---|---|---|
| Quarterly API stats | RTS Art 32(4) requires ASPSPs to "publish on their website quarterly statistics on the availability and performance of the dedicated interface". **I could not locate BOI's publication** on bankofireland.com/api or the Anypoint portal. PTSB, by contrast, publishes quarterly PDFs up to Q2 2026. | [F] RTS; [F] PTSB index; BOI open question |
| Fallback (contingency) | BOI FAQ: "A fallback is available in the UK from 14 March 2020" (Notification for Fallback form with eIDAS cert). No ROI fallback is described. Whether the CBI exempted BOI under Art 33(6) was not verified. | [F] / open |
| Documented defects | Some foreign-currency transactions on Commercial Credit Cards don't match the online channel (no fix date). Standing orders with payee account numbers under 8 digits cause a 500 error (fix planned; UK-relevant). Replaced credit cards return 403 until the customer re-consents. | [F] AIS implementation notes |
| Field reports | QuickBooks community: users "unable to connect and update with the Bank of Ireland" (undated). Around Finance (11 Oct 2026): AIB/BOI Xero connections "needed closer checking for interruptions and incomplete data". | [S] |

### 2.8 What BOI ROI does NOT offer (relevant gaps)

- No VRP in ROI, so no recurring pay-by-bank mandates from BOI accounts. [F]
- No transaction or "credit received" webhooks. [F]
- No payer IBAN, payer name field or structured remittance field in AIS. [F]
- No statements endpoint for ROI (the matrix shows NA). The sandbox notes say statements are PDF-only and not for BOL. [F]
- No commercial/bilateral "corporate API" offering for SMEs found (not verified exhaustively).

---

## 3. Production access and licensing

### 3.1 What BOI requires before you can call ROI production

1. Regulation by a National Competent Authority, "e.g., the Central Bank of Ireland or the FCA". For ROI that in practice means an EEA authorisation (CBI or passported). [F] BOI API FAQ
2. eIDAS **QWAC** (transport) and **QSealC** (signing) certificates on the PSD2 ETSI profile. For ROI, BOI accepts "only valid eIDAS certificates that comply with the PSD2 ETSI Profile". Key size up to 2048-bit; a full chain is required. [F] Getting Started
3. Enrolment as a TPP in the **Open Banking Directory**, plus a software statement (SSA). "ROI and UK are separate legal entities on the OBIE Directory", so onboard to each separately. [F]
4. **Dynamic Client Registration** (DCR v3.3) with the SSA and certificates. Each new application needs a fresh DCR. [F]
5. Cost of eIDAS certificates and of Directory enrolment: **not checked** (get QTSP quotes).

### 3.2 CBI AISP registration: process, timeline, cost drivers

| Item | Detail | Label / source |
|---|---|---|
| Legal basis | European Union (Payment Services) Regulations 2018, Reg. 25(1)(b); "payment service 8" (AIS). | [F] CBI register; application form |
| Process | Read CBI "Expectations" (April 2024), then submit a Key Facts Document (15–20 pages) at least 5 working days before an initial meeting. Stage 1: exploratory, including a key information check. Stage 2: assessment, with interviews of PCF candidates, ending in a "Minded to Register" or "Minded to Refuse" letter. Stage 3: decision. | [F] CBI payment authorisation page |
| Timeline | Statutory: "complete its assessment within 3 months of the receipt of the application" (once complete). CBI also says "it can take over 12 months" for firms to provide all required information. Service standards: key information check within 10 business days; assessment 90 business days (clock pauses during information requests). | [F] |
| Precedent | CRIF RealTime Ireland announced registration "in less than 4 months" on 15 Jul 2019. The current CBI register shows CRIF's registration date as 22 Apr 2024, which may mean a re-registration (unexplained). | [S] BIIA; [F] register |
| Fees | No application fee; an annual Industry Funding levy applies once registered (amount not checked). | [F] |
| Expectations (AISP) | Firms must show "substance in Ireland"; a board with executive, non-executive and **independent** non-executive directors; PCF role-holders with "sufficient proximity" (triple-hatting has never been approved); a wind-down plan; data-protection and outsourcing analysis. **Capital and safeguarding do not apply to AISPs.** AML/CFT expectations apply only if the AISP is a "designated person" under s.25(4) Criminal Justice Act 2010; if so, PCF-52 and an MLRO are required. The CBI "may, on a case-by-case basis, apply greater flexibility" to AISPs. | [F] CBI Expectations (Apr 2024), App. 1 |
| DORA | AISPs are explicitly in scope (Recital 37; Art 2(1)(c)). They are not among the entities given the simplified framework in Art 16. DORA has applied since 17 Jan 2025. | [F] DORA text; CBI DORA page |
| PII | Required; the CBI asks applicants to submit the EBA PII calculator workbook. | [F] CBI Expectations |

### 3.3 PII minimum: worked calculation (EBA/GL/2017/08)

Formula [F]: Minimum PII = risk-profile amount + type-of-activity amount + size-of-activity amount.
- Risk profile (AIS): value of refund requests, with a floor of €50,000 if none are forecast (GL 5.4), **plus** the "number of accessed accounts" indicator (40% of the first 10,000 accounts, 25% up to 100k, and so on), also floored at 50,000 (GL 5.10).
- Type of activity: 0 for AIS-only (GL 6.2), **+€50,000 if the firm also runs non-payment business** unless it is ring-fenced, e.g. a separate entity (GL 6.5–6.6).
- Size (AIS): 40% of the first 100 clients, 25% of clients 101–10,000, and so on, floored at 50,000 (GL 7.2, 7.4).
- The policy must have **no excess or deductible** that could prejudice refunds (GL 1.4).

Worked example [I]. A startup forecasting 5,000 landlord clients and 10,000 accounts gets:
- accounts indicator 0.4 × 10,000 = 4,000, so the €50k floor applies;
- clients 0.4 × 100 + 0.25 × 4,900 = 1,265, so the €50k floor applies;
- refunds €50k floor.

Total: **€150,000 of cover a year** in a separate AIS entity, or **€200,000** if the SaaS business sits in the same entity. The premium is not public.

### 3.4 Operating under someone else's licence (Ireland)

| Model | How it works | Irish evidence | Label |
|---|---|---|---|
| **Data recipient of a licensed AISP** (the common EU aggregator model) | The aggregator is the AISP. The landlord consents in the aggregator's flow, and the aggregator transmits data to the SaaS "with the PSU's explicit agreement". The SaaS's own use is then governed by GDPR. | EBA Q&A 2018_4098 (final, 13 Sep 2019): PSD2 does "not require that the AISP provides the consolidated information to the PSU"; "The AISP may therefore transmit the consolidated information to a third party with the PSU's explicit agreement." | [F] |
| Agent of an AISP | Agent acts on behalf of the AISP. The principal registers the agent with its NCA and is responsible for it. In the UK, agents may not present AIS "in its own right" and cannot obtain consent themselves. | PSD2 Art 33(2) treats AISPs as payment institutions (with exclusions), and Art 19 governs agents. **The CBI AISP register (1 Dec 2026) lists no agents**; TrueLayer (Ireland) Ltd lists none either. TrueLayer's agent description is UK/FCA-based (2020). | [F] register; [S] TrueLayer blog |
| Technical service provider | Pure tech vendor to a licensed AISP; not regulated. | UK framing (TrueLayer docs). | [S] |

Ireland-relevant licensed AIS providers:

| Entity | Licence (as found) | Label |
|---|---|---|
| TrueLayer (Ireland) Limited | CBI PI **C433487**, authorised 28 Jul 2021. Payment services 3a, 3c, **7 (PIS), 8 (AIS)**. Has a French branch. | [F] CBI PI register |
| Circit Limited | CBI AISP C176625, 25 Feb 2019 | [F] |
| CRIF RealTime Ireland Limited | CBI AISP C190092, 22 Apr 2024 | [F] |
| Verge Capital Limited (t/a Finclude, Finstream) | CBI AISP C191059, 9 Mar 2020 | [F] |
| Experian Ireland Limited | CBI AISP C223438, 9 Jun 2022 | [F] |
| Gleman Software Development Limited | CBI AISP C271148, 5 Sep 2024 | [F] |
| Intuit Ireland Software Limited | CBI AISP C521254, 2 Apr 2024 (powers QuickBooks EEA bank feeds) | [F] |
| LoanITT Limited | CBI AISP C431903, **withdrawn 24 Apr 2026** | [F] |
| Enable Banking Oy | "Registered Account Information Service Provider regulated by Finnish Financial Supervisory Authority (FIN-FSA)"; passported. BOI coverage not confirmed on its homepage. | [V] |
| Salt Edge (Partner Program) | Markets access "without own PSD2 licence". Licence cited is UK FCA; EU coverage for Irish banks not verified. | [V]/[S] |
| GoCardless Bank Account Data (ex-Nordigen) | Status for new sign-ups not verified. The GoCardless site banner says "GoCardless is now part of Mollie". | [V], unverified |
| Tink, Plaid, Yapily, Token | Not verified here; see the sibling aggregator report. | — |

Third-party trackers (Open Banking Tracker) list BOI as reachable via Plaid, Tink and TrueLayer [S]. Yapily's docs describe a "Bank of Ireland (Ireland)" configuration requiring the client's own QWAC and QSealC, i.e. a bring-your-own-licence mode [V].

### 3.5 EU regulatory pipeline (current status and 2027 items)

| Item | Status (5 Dec 2026) | Label |
|---|---|---|
| **PSR** (Payment Services Regulation, 2023/0210(COD)) | Early second reading. Council first-reading position published **5 Nov 2026**. EP ECON second-reading vote **1 Dec 2026**. Recommendation tabled 3 Dec 2026. **Indicative plenary 14 Dec 2026**. Not yet in the Official Journal, so application dates are unknown (expect 2028+; not verified). Re-check its open-banking provisions (permission dashboards, SCA renewal) once published. | [F] EP Legislative Observatory |
| FiDA (Financial Data Access, 2023/0205(COD)) | "Awaiting Parliament's position in 1st reading". No provisional agreement listed. | [F] |
| Instant Payments Regulation 2024/886 | Euro-area PSPs: receive by 9 Jan 2025, send by 9 Oct 2025, VoP by 9 Oct 2025. **Euro-area payment institutions and e-money institutions must send and receive SEPA Instant by 9 April 2027.** VoP must be free of charge (Art 5b(2)). | [F] EUR-Lex PDF |
| DORA | Applies to AISPs from 17 Jan 2025. | [F] |

---

## 4. Accounting-software bank feeds for BOI (and the "piggyback" idea)

| Product | BOI ROI feed status | How it's delivered | Can a third-party app read the raw BOI lines via its API? | Label |
|---|---|---|---|---|
| **Xero** | Irish feeds stopped 1 Jan 2021 after Brexit. Restored from late Oct 2022 (AIB first, BOI "a short time" later). Choose "Bank of Ireland 365 vs Bank of Ireland Business banking". Up to 12 months of history on connect. Refreshes about twice a day. | Xero's 2020 page said it was "not authorised to provide AISP services by any regulator in any other EU country, except for the UK". The current Irish feed provider and licence basis were **not verified**. | **No.** Xero admin, **6 May 2026**: "we will not be adding the ability to reconcile bank statement lines via the API". Unreconciled lines are "raw" banking data Xero won't redistribute. Finance API "Bank Statements Plus" is limited to finance-focused scenarios, "not designed or licensed for broad, high-volume access to raw bank feeds". Legacy partner arrangements are not being extended. Only *reconciled* bank transactions are readable. | [S] Beyond Accounting 31 Oct 2022; [F] Xero UserVoice |
| Xero app pricing (if you integrate anyway) | — | AUD, ex-tax, per app: Starter 5 connections free; **Core 50 connections A$35/mo**; **Plus 1,000 A$245/mo** (App Certification required); **Advanced 10,000 A$1,445/mo** (security assessment); Enterprise POA. Overage A$2.40/GB. New model live for new apps from 2 Mar 2026 (per trade press). | — | [F] developer.xero.com/pricing (checked 5 Dec 2026); [S] for dates |
| **QuickBooks Online (IE)** | Marketing lists "Allied Irish Bank, Bank of Ireland, Fire, Revolut, Transferwise, Ulster Bank". Community posts report BOI connection failures (undated). | **Intuit Ireland Software Ltd, CBI-registered AISP (C521254) since 2 Apr 2024.** The CBI requires KYC verification of QuickBooks users with automated feeds: documents within 30 days of request, otherwise "your automated bank feeds will be deactivated". | No documented public endpoint for unreviewed ("For Review") bank-feed lines; only posted entities (deposits etc.). **Not verified with Intuit docs.** Intuit help says feed transactions may take up to 48 h to arrive. | [V] QB IE; [F] CBI register; [F] QB IE CBI FAQ; [I] |
| Sage Business Cloud (IE), Surf Accounts, Big Red Book / Big Red Cloud, BrightBooks | An SEO site claims BOI feeds for Sage, Big Red Cloud and BrightBooks ("last verified April 2026"). Direct confirmation **not obtained** (search budget exhausted; vendor pages returned 404/530). | Not verified | Not assessed | [S] vendors.ie, low reliability |

Conclusion [I]: piggybacking on accounting software adds latency (twice-daily import plus manual reconciliation), depends on the landlord using that package, and is blocked at the API layer for raw lines (Xero, explicitly). It is not a route to "has rent landed?". At most it is a later integration for *exporting* the rent ledger to the landlord's books.

---

## 5. Non-API fallbacks

| Route | What's available | Limits | Label / source |
|---|---|---|---|
| 365 Online CSV | "download your recent transaction history in CSV" for current and demand-deposit accounts, from the bottom of "Recent Transactions". | "This option is not available using the Mobile or tablet apps." Not available for credit cards. Date range undocumented; a forum reports only about 60 recent transactions (old, [S]). | [F] BOI business 365 page; BOI help |
| CSV layout | Community converter config: `Date, Details/Payee, Debit(Outflow), Credit(Inflow), Balance`; dates `dd/mm/yyyy`; filename is a UUID. | Verify against a real export. | [S] bank2ynab.conf |
| BOL CSV | "Export the 90 day account statement to your computer in CSV format"; BOL keeps transactions online for 90 days. | 90-day window. | [F] BOL Handbook (Apr 2026) |
| eStatements (PDF) | Permanent record. Ordered statements are produced overnight for next-day download. The App Store listing says statements can be viewed and exported for the last 7 years. | PDF parsing needed. | [F] BOI pages; [V] App Store |
| MT940 | "electronic daily statement where a detailed balance and transaction report is sent on a daily basis"; aimed at "large and multinational businesses". | Fees not published (call 0818 210 619). Channel not stated. MT942/camt not offered on the page. | [F] BOI e-Payments page |
| BOL File Gateway | Upload pain.001 / pain.008; download **pain.002** reports (SEPA Instant pain.002 within 1 minute). | Payment status only, **no incoming-credit statements** (no camt.053/054 found). | [F] File Gateway Guide (Sept 2025) |
| App/SMS alerts | Documented alerts: fraud warnings, actions required, confirmations of the user's own actions, payment/transfer alerts, card spend alerts (personal credit card spend alerts added 2025). | **No "money in" or credit-received alert documented**, so email/SMS alert parsing is not a viable rent signal. | [F] BOI alerts FAQ (updated 6 Aug 2024); App Store release notes |
| Screen-scraping / credential sharing | — | Not viable. PSD2 Art 67(2)(c) requires an AISP to "identify itself towards the account servicing payment service provider(s)" every session and communicate securely. BOI exposes a dedicated interface. Unlicensed scraping of payment accounts would be unauthorised AIS. | [F] PSD2; [I] |

Parsing approach [I]:
- **CSV:** strict schema detection, de-duplication by (date, amount, normalised narrative, running balance), overlap merging across uploads, and a landlord-confirmed column map.
- **PDF:** a text-layer parser per BOI statement template, with OCR fallback and balance-continuity checks (opening + credits − debits = closing). Flag anything that doesn't reconcile.
- **UX:** accept multiple files and detect the account by IBAN printed on the PDF.

---

## 6. Reconciliation design

### 6.1 What the BOI feed gives you [F]
Per credit you get:
- `TransactionId` (stable, for idempotency)
- amount
- booking and value dates
- status
- a proprietary code
- a **free-text narrative**

You do not get a payer IBAN, a payer-name field or a structured reference. The running balance appears only on the last transaction. Consequences [I]:
- The reference must survive inside the narrative. Make it short and alphanumeric.
- Payer-name matching is fuzzy text matching on the narrative.
- Balance-continuity checks per transaction aren't possible from the API (they are possible on PDFs).

### 6.2 Reference scheme (recommended)

| Design choice | Why | Label |
|---|---|---|
| **Static reference per tenant (or per lease-share)**, not per invoice | BOI 365 saves the reference with the payee permanently ("the reference you enter will be permanently saved with the payee details"). It can only be overridden for a "once-off SEPA payment". Standing orders also use a fixed reference. | [F] BOI help; [I] |
| **Letters and digits only**, uppercase, no spaces or hyphens | BOI: "References should include only letters and numbers." | [F] |
| **Short (≈8–10 chars)** with a check character (mod-97 or Luhn-style), avoiding O/0 and I/1 | A forum reports BOI 365's reference field accepts only 25 characters. SEPA allows 140 characters of unstructured remittance info and a 35-character End-to-End ID, but sending apps and the recipient's narrative may truncate. | [S] boards.ie (search snippet); [I] |
| **Separate prefixes for rent and deposit** (e.g. `R7KQ2M4X`, `D7KQ2M4X`) and a **house-level reference** for whole-house payments | Lets one payment be allocated without guesswork. | [I] |
| Show the **exact BOI account name plus IBAN** with copy buttons, and tell tenants VoP may show "close match" | Prevents VoP no-match friction. BPFI tells payers to replace vague labels such as "rent" with the real account name. | [F] BPFI; [I] |

### 6.3 Matching cascade [I]
1. Pre-filter to credits only (request `ReadTransactionsCredits` if the aggregator allows it). Skip "Reversal" (code 0) and own-account transfers.
2. **Reference hit:** normalise the narrative and look for a valid reference token (check digit verified; allow edit distance 1 if the check digit still validates). Auto-match if the amount is within the expected tolerance for an open charge.
3. **Learned payer alias:** fingerprint narratives previously confirmed by the landlord (e.g. "J MURPHY" maps to tenant X, paid by a parent). Auto-match with high confidence after 2+ confirmations.
4. **Name plus amount plus window:** token-based fuzzy match (e.g. Jaro-Winkler on surname and first initial) against tenants, guarantors and known payers, combined with exact expected amounts (monthly rent, semester lump sum, deposit) and a due-date window. Result is a **suggestion** only.
5. **Amount-only unique candidate:** suggestion with low confidence.
6. **Unmatched queue:** the landlord assigns the payment, and the system learns the alias.
7. Every auto-match stays reversible, with an audit trail.

### 6.4 Edge cases

| Case | Handling [I] |
|---|---|
| Partial payment | Allocate FIFO to the oldest open charge; leave the remainder in arrears; notify. |
| Overpayment / prepayment | Hold a tenant credit balance and auto-apply to the next charge. |
| One student pays for the whole house (joint lease) | Use the house-level reference. Allocate by lease shares or let the landlord split. Keep the payer-of-record distinct from beneficiaries. |
| Parents pay from their own accounts | Payer alias table per tenant. Invite the guarantor or payer to use the tenant's reference. |
| Semester or academic-year lump sum | Allocate across several monthly charges. |
| Deposit vs rent in one transfer | Split by expected deposit amount; prompt the landlord to confirm. |
| Combined payments (tenant pays rent and utilities) | Charge-type priority rules configurable by the landlord. |
| Returns, recalls, reversals | Reverse the match on reversal codes or a negative credit; re-open the charge. |
| Cash lodgements (branch, An Post) | "Lodgement" codes (600, 610, …); often no reference. Use the suggestion queue. |
| Zippay (launched March 2026 by AIB, BOI, PTSB; phone-number P2P; send limit €1,000/day; no fee) | Narrative format unknown; treat like a name-only credit. Discourage for rent above €1,000. ([S] RTÉ 9 Mar 2026) |
| Revolut, N26, bunq payers | Payer name and reference formats not verified. Run live tests (§9). Expect the account-holder name, possibly upper-case or truncated. |
| BOI new-payee limit | Students banking with BOI: **€1,000/day for 48 h** after adding a new payee. Tell them to add the landlord as a payee at least 48 h before a large deposit, or split it. ([F] BOI VoP page) |
| Non-EUR or international payments | Flag for manual review (FX amount mismatch). |

### 6.5 Effect of SEPA Instant and VoP

- **Speed:** SEPA Instant credits within 10 s, 24/7 ([F] CBI; BOI). BOI made SEPA Instant the default on 365 Online, with no additional fee [F]. Rent can therefore "land" at weekends and on bank holidays, so due-date and late-fee logic must use value or booking timestamps, not business days [I]. Detection is then limited by AIS polling (≤4 unattended per day). Practical schedule: about 07:00, 12:00, 17:00 and 22:00 Irish time, plus an immediate refresh when the landlord opens the dashboard. That gives roughly 5–9 h worst-case detection unattended [I].
- **Event notifications:** a PISP *initiating* a SEPA Instant payment from a BOI account gets a "Resource Update" event when it is settled or rejected [F]. This only helps payments initiated through the platform (pay-by-bank).
- **VoP** (BOI from 5 Oct 2025; IPR Art 5c by 9 Oct 2025):
  - The payer's bank checks the payee name against the IBAN.
  - On a close match, the payer is shown the real account name.
  - For joint accounts, BOI matches "at least one account holder".
  - For businesses, the name must be the legal name or a trading name recorded at the bank.
  - Existing payees saved under nicknames will always get a mismatch response until corrected.
  [F] BOI VoP page; BPFI; IPR.
  
  For the founder [I]: publish the exact account name per property and warn landlords who use trading names. VoP does **not** improve what the landlord's AIS feed shows about the *payer*.
- **Pooled accounts:** if the platform ever collects into a pooled account held on behalf of multiple landlords, IPR Art 5c(1)(c) requires the PSP holding that account to confirm whether the indicated payee is among the multiple payees. That is a VoP design point for virtual-IBAN providers. [F] / [I]

### 6.6 Data protection (tenants are "silent parties")
- EDPB Guidelines 06/2020 (v2.0, 15 Dec 2020): data of payers into the PSU's account are "silent party data". Processing can rest on the controller's legitimate interest to perform the contract with the PSU, with technical measures so the data "are not processed for a purpose other than the purpose for which [they] were originally collected". Further use, e.g. marketing, is not allowed. [F]
- PSD2 Art 67(2)(f): the AISP must "not use, access or store any data for purposes other than for performing the account information service explicitly requested by the payment service user". [F]
- [I] Recommendations:
  - Request credits only.
  - Discard non-matching transactions after matching.
  - Encourage landlords to use a dedicated rent account.
  - Sign a DPA with landlords.
  - Never use payer data for marketing.

---

## 7. Ranked options

Costs exclude the founder's own engineering salaries unless stated. Effort and latency figures are [I] estimates.

| Rank | Option | Cost | Effort | Latency to "rent landed" | Reliability | Key risks |
|---|---|---|---|---|---|---|
| **1** | **Licensed aggregator reads the landlord's BOI (365/BOL) account** (EBA Q&A data-recipient model), credits only, plus reference scheme and matching engine | Aggregator fees (mostly not public; see sibling report). BOI charges nothing [F]. Legal opinion on the Irish perimeter. | 4–8 weeks to MVP | SEPA Instant lands ≤10 s; detected at the next poll (≤4/day) or instantly when the landlord is present. Standard SEPA D+0/1. | Medium-high: BOI API plus aggregator uptime; narrative-only data means some manual matching. | 180-day re-auth churn (schedule reminders; avoid expiry in September/January peaks). PSK-only and BOL-admin friction. Narrative format unknown. Aggregator shutdown or pricing changes (multi-aggregator abstraction advisable). GDPR silent-party data. |
| **2** | **Collect via the platform**: per-tenant virtual IBAN (e.g. Stripe SEPA Bank Transfer), SEPA Direct Debit, or pay-by-bank (PIS) | Stripe IE: SEPA Bank Transfer **0.5%, cap €5** per successful charge, first 1,000 VBANs free then €2/VBAN. Stripe SEPA DD **€0.35** (+€3.50 failed, €15 disputed). Stripe Pay by Bank 0.5% + €0.25, cap €5 (Irish availability unconfirmed). GoCardless Standard **1% + €0.20, cap €2**, Advanced 1.25% + €0.20, cap €2.50 (ex-VAT). Checked 5 Dec 2026 [F]. | 3–6 weeks plus landlord KYC (Connect) | Webhook-driven, near-real-time; deterministic matching | High matching accuracy (the IBAN or mandate identifies the tenant) | Money no longer lands directly in the landlord's BOI account (payout delay; trust). **SEPA DD: unconditional 8-week refund right** (PSD2 Art 76–77). Platform becomes part of the payment flow, so use a licensed partner (own PI/EMI licence otherwise). VoP name shown for VBANs needs checking. |
| **3** | **Statement upload** (365 CSV, BOL 90-day CSV, PDF eStatements) | ~€0 external | 1–3 weeks | Manual (whenever the landlord uploads) | Depends on landlord discipline. CSV coverage limited ("recent"; 90 days on BOL; no credit-card export; not in mobile app). | Parser drift if BOI changes formats; user effort. Good MVP and fallback when consent lapses. |
| **4** | **Own CBI AISP registration**, then direct BOI DCR | No application fee. PII ≥ €150–200k cover/yr (premium not public). Board with INEDs, PCFs, compliance, DORA, audit, eIDAS certs, legal. Annual levy. | 6–18+ months [CBI: 3 months statutory after a complete file; ">12 months" possible] | Same as Option 1: the BOI 4/day limit still applies. | Same API. More control, no aggregator margin, but you must build and maintain every bank (AIB, PTSB, Revolut, …). | Heavy governance for a small team. Only 6 AISPs registered in Ireland. Ongoing supervisory burden. Consent loss on re-registration. |
| **5** | Accounting-feed piggyback (Xero/QuickBooks) | Xero partner plans A$0–1,445+/mo by connections [F] | 2–4 weeks | Twice-daily import plus manual reconciliation; raw lines unavailable | Low for this purpose | Xero refuses raw/unreconciled lines (6 May 2026); QuickBooks has no documented endpoint; only works if the landlord uses that package. |
| **6** | Bank alerts or email parsing | — | — | — | Not viable | BOI documents no incoming-credit alerts. |
| **7** | Screen-scraping or credential sharing | — | — | — | — | Unlawful or unauthorised under PSD2 identification rules and bank terms. Do not do this. |

Recommended combination [I]:
- **Option 1 as the core**, with **Option 3** built in from day one as fallback and onboarding backfill.
- Offer **Option 2 (virtual IBANs or pay-by-bank)** as a premium "zero-chase" mode for landlords who prefer certainty over direct landing.
- Revisit **Option 4** only if aggregator costs exceed roughly the cost of a compliance team, or if PSR changes alter the economics.

---

## 8. Implications for the founder's app

**Copy**
- Credits-only AIS consent and a "connection health" panel showing days until the 180-day re-auth, with reminders 14 and 3 days before expiry.
- Static, short alphanumeric per-tenant references with a check digit; house-level references for joint payers.
- A learning alias matcher with a landlord confirmation queue, as accounting tools do.

**Avoid**
- Promising "instant rent confirmation" unattended: BOI's 4/day limit applies.
- Relying on payer IBAN or name fields: BOI doesn't send them.
- Per-month invoice references: BOI payees store one fixed reference.
- Building on Xero or QuickBooks feeds.
- Using the PSU-present header except when the landlord really is present (compliance risk).

**Gaps to exploit**
- **VoP-aware tenant onboarding**: exact account name, IBAN copy, the 48-hour new-payee note.
- **Re-auth scheduling around the academic year.** For example, connect in late August, prompt re-consent in January, and avoid expiry during the September rush.
- **Smart allocation** for joint leases (one payer, many tenants), parents and semester lump sums.
- **Optional VBAN collection** for landlords who want certainty.
- Exports of the rent ledger to Xero and QuickBooks: write direction only.

---

## 9. Open questions

1. **Exact BOI narrative (`TransactionInformation`) for incoming credits** from AIB, PTSB, Revolut, N26, bunq, credit unions and Zippay. Does it include the payer name, the remittance info, both, and at what length? Is it the same in the 365 UI, the CSV, the PDF and the API? **Test plan:** send €1 payments with references of 6, 12, 25 and 35 characters from each payer bank to a BOI 365 account and a BOL account. Compare the UI, CSV, eStatement and an aggregator's API output.
2. Does BOI return **pending** items for incoming SEPA (standard and Instant) via AIS, or booked only?
3. Do BOL accounts return 12 months of history via AIS, given BOL's own 90-day online window?
4. Where (if anywhere) does BOI publish its RTS Art 32(4) quarterly API availability and performance statistics? Was BOI ROI exempted from the fallback mechanism by the CBI?
5. Is the 4/24h unattended cap applied per account, per consent or per endpoint? Do aggregators negotiate higher frequencies with BOI (permitted under RTS Art 36(5) with PSU consent)?
6. Which aggregators let a client request **ReadTransactionsCredits only** from BOI?
7. Irish legal perimeter: does a SaaS that displays a rent ledger derived from AIS data, received under the EBA Q&A data-recipient model, need to be an agent or AISP itself? Get CBI-facing legal advice. Are AIS agents of passported AISPs active in Ireland (check the EBA central register)?
8. Cost of eIDAS QWAC/QSealC certificates, Open Banking Directory enrolment and the CBI industry-funding levy for AISPs (not checked).
9. The provider and licence behind Xero's current Irish BOI feed; Intuit's API position on unreviewed feed lines; and BOI feed status for Sage, Surf Accounts, Big Red Book and Big Red Cloud (unverified).
10. PSR final text, once published in the Official Journal: changes to AIS SCA renewal and 180 days, permission dashboards, and application dates (likely 2028+).
11. What VoP returns for platform virtual IBANs (Stripe or others): platform name or landlord name? Does it cause tenant "no match" warnings?
12. Why the CBI register date for CRIF RealTime Ireland is 22 Apr 2024 when registration was announced in 2019 (re-registration?).

---

## 10. Sources (accessed 4–5 Dec 2026)

**Bank of Ireland: developer**
- BOI API Support FAQs: https://www.bankofireland.com/api/developer/help/
- BOI API News & Announcements (last item Nov 2020): https://www.bankofireland.com/api/
- Anypoint portal home: https://eu1.anypoint.mulesoft.com/exchange/portals/bankofireland/
- Getting Started (certificates, endpoints, Keyfactor note): https://eu1.anypoint.mulesoft.com/exchange/portals/bankofireland/pages/Getting Started/
- BOI APIs endpoint matrix: https://eu1.anypoint.mulesoft.com/exchange/portals/bankofireland/pages/BOI APIs
- AIS v3.1.8 asset (4/day, 180-day ROI refresh token): https://eu1.anypoint.mulesoft.com/exchange/portals/bankofireland/a52d35f4-6c7f-4e2a-97c2-2be7cd7d592c/account-and-transaction
- AIS 4.0 asset: https://eu1.anypoint.mulesoft.com/exchange/portals/bankofireland/a52d35f4-6c7f-4e2a-97c2-2be7cd7d592c/account-information-services-api-40/
- AIS 4.0 examples ("not populated by BOI" list): https://eu1.anypoint.mulesoft.com/exchange/portals/bankofireland/a52d35f4-6c7f-4e2a-97c2-2be7cd7d592c/account-information-services-api-40/minor/4.0/pages/Account and Transaction Information Examples/
- Sandbox AIS 4.0 implementation notes (1-year history, masking, defects): https://eu1.anypoint.mulesoft.com/exchange/portals/boi-sandbox/46c770d4-ee02-4f34-9970-b7df46521ad2/account-and-transaction/minor/4.0/pages/tlx-cq7/Important%20Information%20and%20Bank%20of%20Ireland's%20API%20Implementation/
- Sandbox AIS 4.0 examples: https://eu1.anypoint.mulesoft.com/exchange/portals/boi-sandbox/46c770d4-ee02-4f34-9970-b7df46521ad2/account-and-transaction/minor/4.0/pages/Account%20and%20Transaction%20Information%20Examples/
- Transaction Codes: https://eu1.anypoint.mulesoft.com/exchange/portals/boi-sandbox/46c770d4-ee02-4f34-9970-b7df46521ad2/account-and-transaction/minor/4.0/pages/Transaction%20Codes/
- Event Notification 4.0: https://eu1.anypoint.mulesoft.com/exchange/portals/bankofireland/a52d35f4-6c7f-4e2a-97c2-2be7cd7d592c/event-notification-40/
- Legacy v2.0 implementation notes (2019): https://eu1.anypoint.mulesoft.com/exchange/portals/openbanking/6a2657bd-ba58-4320-bd66-987539ebf9e3/account-and-transaction-api-sandbox/minor/2.0/pages/Important Information %26 Bank of Ireland’s API Implementation

**Bank of Ireland: customer and business**
- PSD2 & Open Banking Services (ROI): https://www.bankofireland.com/accountaccess/help-roi/
- BOL Customer Handbook (April 2026; June 2026 brand update): https://businessbanking.bankofireland.com/app/uploads/7504404-BOL-Customer-Handbook-Brand-update-June-2026-v1-FA.pdf
- BOL File Gateway Guide (Sept 2025): https://businessbanking.bankofireland.com/app/uploads/6248130-BOI-Business-On-Line-File-Gateway-Guide-Sept-2025-v4-FA_7766076.pdf
- SEPA CT and SEPA Instant Originators Guide V03: https://businessbanking.bankofireland.com/app/uploads/6174176-SEPA-INST_VOP-SEPA-Credit-transfers-originators-guide-V03-FA_7675230.pdf
- MT940 / e-Payments page: https://businessbanking.bankofireland.com/?p=2895
- Export transactions FAQ: https://www.bankofireland.com/help-centre/faq/can-i-make-changes-to-transactions-on-my-estatements
- 365 for business customers (CSV export, not in apps): https://businessbanking.bankofireland.com/support-centre/business-banking/365-online/365-phone-and-digital-banking-for-business-banking-customers/
- Mobile app alerts FAQ (updated 6 Aug 2024): https://bankofireland.com/help-centre/faq/about-mobile-app-alerts-push-notifications
- BOI app, App Store (release notes 2024–2026): https://apps.apple.com/ie/app/bank-of-ireland-mobile-banking/id520821023
- SEPA Instant: https://personalbanking.bankofireland.com/ways-to-bank/mobile-banking/sepa-instant/
- Verification of Payee: https://personalbanking.bankofireland.com/ways-to-bank/mobile-banking/verification-of-payee-vop/
- Payee reference: https://bankofireland.com/help-centre/faq/what-is-a-payee-reference
- Change payee reference: https://www.bankofireland.com/help-centre/faq/change-payee-reference-365-online

**Regulators and legislation**
- CBI payment authorisation (process, timelines, fees): https://www.centralbank.ie/regulation/how-we-regulate/authorisation/payment-authorisation
- CBI Expectations for PI/EMI authorisation and AISP registration (April 2024): https://www.centralbank.ie/docs/default-source/regulation/industry-market-sectors/payment-institutions/authorisation-process/expectations-for-piemi-authorisation-and-aisp-registration.pdf
- CBI AISP application form: https://www.centralbank.ie/docs/default-source/Regulation/industry-market-sectors/Electronic-Money-Institutions/Forms/application-for-registration-as-an-account-information-service-provider.docx
- CBI registers (AISP register and PI register, as at 01 Dec 2026): https://registers.centralbank.ie/DownloadsPage.aspx
- CBI Instant Payments explainer: https://www.centralbank.ie/InstantPayments
- CBI DORA page: https://www.centralbank.ie/regulation/digital-operational-resilience-act-dora
- EBA Guidelines on PII under PSD2 (EBA/GL/2017/08): https://www.eba.europa.eu/sites/default/files/documents/10180/1956339/49190ea4-ff21-4702-abd0-6cc2a3d75b22/Guidelines%20on%20PII%20under%20PSD2%20%28EBA-GL-2017-08%29_EN.pdf
- EBA Q&A 2018_4098: https://www.eba.europa.eu/single-rule-book-qa/qna/view/publicId/2018_4098
- Delegated Reg. (EU) 2022/2360 (180-day, Art 10a): https://eur-lex.europa.eu/eli/reg_del/2022/2360/oj
- RTS (EU) 2018/389 (Art 32(4), 33(6), 36(5)): https://eur-lex.europa.eu/eli/reg_del/2018/389/oj
- Instant Payments Regulation (EU) 2024/886: https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=CELEX:32024R0886
- PSD2 (EU) 2015/2366 (Art 19, 33, 67, 76–77): https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=CELEX:32015L2366
- DORA (EU) 2022/2554: https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=CELEX:32022R2554
- EDPB Guidelines 06/2020 (PSD2–GDPR): https://www.edpb.europa.eu/sites/default/files/files/file1/edpb_guidelines_202006_psd2_afterpublicconsultation_en.pdf
- EP Legislative Observatory, PSR 2023/0210(COD): https://oeil.europarl.europa.eu/oeil/en/procedure-file?reference=2023/0210(COD)
- EP Legislative Observatory, FiDA 2023/0205(COD): https://oeil.europarl.europa.eu/oeil/en/procedure-file?reference=2023/0205(COD)
- BPFI VoP press release (3 Oct 2025): https://bpfi.ie/verification-of-payee-vop/
- BPFI additional VoP information for businesses: https://bpfi.ie/payrightnow/additional-vop-information-for-businesses/
- BPFI SEPA Instant (receive Jan 2025, send Oct 2025): https://bpfi.ie/payrightnow/sepa-instant-payments/

**Accounting software**
- Xero UserVoice "Reconcile via the API" (admin response 6 May 2026): https://xero.uservoice.com/forums/5528-accounting-api/suggestions/2884040-reconcile-via-the-api
- Xero developer partner plans: https://developer.xero.com/pricing
- Xero IE open banking page (2020, legacy): https://www.xero.com/ie/programme/open-banking/
- Beyond Accounting, Xero Irish feeds return (31 Oct 2022) [S]: https://beyond.ie/accounting-advice-ireland/xero-return-of-live-bank-feeds-other-news/
- Around Finance, Live bank feeds in Xero (11 Oct 2026) [S]: https://aroundfinance.ie/live-bank-feeds-in-xero-ireland/
- QuickBooks IE, CBI requirements FAQ: https://quickbooks.intuit.com/learn-support/en-ie/help-article/bank-connectivity/faq-central-bank-ireland-cbi-requirements/L7CfZnF2m_IE_en_IE
- QuickBooks IE bank feeds (marketing): https://quickbooks.intuit.com/ie/bank-feeds
- QuickBooks community, BOI reconnection issues [S]: https://quickbooks.intuit.com/learn-support/global/banking/i-am-having-problems-with-bank-of-ireland-re-connection-after/00/942867
- vendors.ie Irish bank feeds comparison [S, low reliability]: https://vendors.ie/irish-bank-feeds-accounting-software

**Collection, aggregators and other**
- Stripe IE pricing: https://stripe.com/ie/pricing
- Stripe IE local payment methods pricing: https://stripe.com/ie/pricing/local-payment-methods
- GoCardless pricing: https://gocardless.com/en-ie/pricing/
- GoCardless Bank Account Data page: https://gocardless.com/bank-account-data/
- TrueLayer, data chain and agents (26 Mar 2020) [V/S]: https://truelayer.com/blog/data-chain-agents/
- Enable Banking homepage [V]: https://enablebanking.com/
- Salt Edge Partner Program [V] (search snippet only): https://www.saltedge.com/partner_program
- Yapily BOI institution configuration [V]: https://docs.yapily.com/institution-configurations/uk/Bank-of-Ireland.md
- CRIF RealTime Ireland registration (15 Jul 2019) [S]: https://www.biia.com/open-banking-crif-announces-successful-registration-as-an-aisp-with-the-central-bank-of-ireland/
- RTÉ Zippay Q&A (9 Mar 2026) [S]: https://www.rte.ie/news/2026/0309/1562269-zippay-questions-answers
- bank2ynab community config (BOI CSV layout) [S]: https://raw.githubusercontent.com/bank2ynab/bank2ynab/master/bank2ynab.conf
- PTSB PSD2 statistics index (comparison): https://www.ptsb.ie/psd2/psd2-availability-performance-statistics/
