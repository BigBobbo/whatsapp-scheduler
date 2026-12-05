# B1b: Open-banking aggregators that give a startup read access to Bank of Ireland (ROI) accounts

Research date: **5 December 2026**. Scope: aggregators and data providers that can give a small Irish SaaS read (AIS) access to **Bank of Ireland, Republic of Ireland** accounts: personal (**365 Online**) and business (**Business On Line, BOL**). The use case is rent reconciliation: detecting incoming rent credits in landlords' BOI accounts.

**Labels used throughout**
- **[F]** fact confirmed on a primary page, API or register
- **[V]** vendor marketing claim
- **[S]** secondary source
- **[I]** my own inference

"BOI" means Bank of Ireland **ROI** unless marked "UK".

**Method and limitations**
- The shared WebSearch budget was exhausted before this task started, so **no web searches were run**.
- Every fact below comes from direct fetches of vendor pages, developer docs (incl. `llms.txt` indexes), **public coverage APIs and files** queried on 5 Dec 2026, official registers (CBI) and EU sources (EUR-Lex, OEIL).
- Three consequences of working without search:
  - No independent reviews (e.g. G2, Reddit) or leaked price lists were consulted.
  - The "reliability" findings below rely on observable signals (provider health flags, beta flags, BOI's published uptime), not on reputation surveys.
  - The CBI register text was extracted from the CBI register PDFs "as at 01 Dec 2026". The PDFs had already been downloaded into the shared scratchpad. I confirmed on the CBI downloads page that these registers exist.
- One secondary source is used. It covers GoCardless Bank Account Data closing to new sign-ups.

---

## 1. Summary

1. **Several aggregators provably reach both BOI 365 Online and BOI Business On Line (ROI).** Each was checked on 5 Dec 2026 in the provider's own public coverage data:
   - **TrueLayer** [F]:
     - `ob-boi-ie` ("Bank of Ireland") and `ob-boi-ie-business` ("Bank of Ireland Business") appear in the live providers API.
     - Both are flagged `"recommended_status":"healthy"` (updated 2026-12-05T02:12Z).
   - **Plaid** [F]: the EU coverage CSV (generated 2026-11-24) lists "Bank of Ireland - 365 online" and "Bank of Ireland - Business On Line", both IE, both with data=1.
   - **Salt Edge** [F]:
     - Lists "Bank of Ireland 365 Online" and "Bank of Ireland Business On Line" as live, open-banking API connections.
     - This is among 30 Irish providers in total, incl. An Post, EBS, N26 and bunq.
   - **Tink** [F]: BOI Personal is enabled; BOI Business is enabled but flagged **BETA**.
   - **GoCardless Bank Account Data** [F]: both 365 Online and BOL are in its coverage sheet, but see item 3.
   - **Token.io** [F]: lists BOI **personal** (ROI) only, with no ROI business entry.
   - **Yapily** [F]: documents a "Bank of Ireland (Ireland)" registration. Whether it supports BOL is unverified.
   - **Enable Banking** [F]: names BOI as a major Irish ASPSP. Whether it supports BOL is unverified.
2. **No aggregator that covers BOI ROI publishes a price for new customers (Dec 2026).**
   - Plaid [F]: "If your business is based in the EU or UK, or serves end users there, only Custom plans are available."
   - Tink [F]: its price list applies "exclusively to our existing customers". New customers must "contact sales".
   - TrueLayer and Salt Edge [F]: pricing pages return 404, and both point to sales.
   - Yapily [F]: no prices published.
   - Enable Banking [F]: "volume based" with a "minimum invoicing per month".
   - The only public EU list price found is **finAPI** [F], which **does not cover Ireland**. Used as a benchmark only, it implies roughly **€260–€300/month for 100 users** and **€1,300–€1,500/month for 1,000 users**, including the fee for using finAPI's AIS licence.
3. **GoCardless Bank Account Data (formerly Nordigen) was the free or cheap entry point, and it is no longer an option for a new startup.**
   - [S] Actual Budget docs: "From July 2025 onwards, GoCardless has stopped accepting new Bank Account Data accounts."
   - [F] The Bank Account Data pricing page now returns 404, and the product is absent from the gocardless.com sitemaps.
   - [F] GoCardless itself is now "part of Mollie" (acquisition completed; release dated 1 Sep 2026).
   - **No like-for-like replacement was found.** Hobbyist tools moved to Enable Banking [S].
4. **TrueLayer is the only profiled aggregator with its own Central Bank of Ireland-authorised entity.**
   - TrueLayer (Ireland) Limited is a payment institution, ref **C433487**, authorised 28 Jul 2021, with services 7 (PIS) and 8 (AIS) [F].
   - EU consent copy for unregulated clients must say "TrueLayer regulated by the Central Bank of Ireland" [F].
   - Caveats [F]:
     - TrueLayer's new **Data API v3 is "only supported in the UK"**, so Ireland uses Data API v1.
     - EU connections typically last **90 days**.
     - "Extend a connection" (renewing consent without a bank login) is **UK-only**.
5. **BOI itself sets the hard constraints, and they apply whichever aggregator is chosen:**
   - **Re-authentication cadence:**
     - BOI developer docs [F]: "For ROI AISP, 90 days re-authentication of Refresh Token has been updated to 180 days".
     - BOI's customer help page [F] still says "at least every 90 days".
     - What the landlord actually experiences depends on the aggregator: TrueLayer and Tink docs say 90 days [F]; Yapily and Enable Banking say 180 days for the EEA [F].
   - **Unattended access:** limited to **4 calls per 24 h** [F]. The founder's app will typically detect rent within hours, not seconds [I].
   - **BOL access:** the Business On Line administrator must grant "group access" first [F].
   - **PSK users:** customers who use only a physical security key "cannot use open banking" [F].
   - **Approval device:** 365 users approve in the BOI mobile app ("You need the Bank of Ireland mobile app to approve open banking requests"); BOL users log in with the BOL "Approve app" Secure Code [F].
6. **Push notifications for new transactions are uncommon.**
   - These providers do push data-change events [F]:
     - Tink (`account-transactions:modified`)
     - Plaid (`SYNC_UPDATES_AVAILABLE`)
     - Salt Edge (callbacks plus `daily_refresh`)
     - Mastercard Open Finance (webhooks on refresh)
   - TrueLayer v1 only notifies when an async job completes [F].
   - Enable Banking documents only payment-status webhooks [F].
   - GoCardless Bank Account Data documents none [F].
7. **Salt Edge has the broadest Irish list, but an unusual licence chain.**
   - Its EU Partner Program is provided by **Spendee a.s. or BudgetBakers s.r.o.**, both Czech AISPs regulated by the Czech National Bank, not by a Salt Edge entity [F].
   - Its AIB list also contains one **screen-scraping** ("non_regulated") connector [F].
8. **Ranked shortlist for an early-stage Irish startup:**
   1. TrueLayer
   2. Yapily
   3. Salt Edge
   4. Enable Banking

   - Backups: Tink and Plaid.
   - Exclude: GoCardless Bank Account Data (closed), Token.io (no BOI business; enterprise focus), finAPI (no Ireland), Finexer and Moneyhub (UK-only), Fintecture/Brite/Volt (payments-led), Codat (a wrapper over Plaid/TrueLayer), and Klarna Open Banking/Kosma (its developer docs are gone).
9. **Fire.com is a useful complement, not an aggregator.**
   - It is an Irish payment institution (CBI **C58301**, services incl. 7 and 8) [F].
   - It offers unique IBANs per landlord, "Lodgment Received" webhooks and open-banking payment requests at **20c + 0.2%** [F].
   - This gives deterministic, near-real-time rent confirmation, but the rent lands in Fire rather than in BOI [I].
10. **Regulatory horizon:**
    - PSR and PSD3 are at early second reading [F]. The EP committee voted on 1 Dec 2026, and the **plenary is forecast for 14 Dec 2026**.
    - FiDA (open finance) is stalled [F]. It is "Awaiting Parliament's position in 1st reading", and the last event was in Dec 2024.
    - No change to BOI AIS mechanics is expected before the PSR applies. Application dates are not yet published [I].

---

## 2. BOI ROI open banking: facts every aggregator inherits

| Topic | Finding | Label / source |
|---|---|---|
| Channels in scope | 365 Online (personal) and Business On Line (business). "All customers who have an online payment account can use these services." Online payment account = "current account, demand deposit account or a credit card account". | [F] https://www.bankofireland.com/accountaccess/help-roi/ |
| BOL prerequisite | "your Business On Line administrator will need to provide you with the necessary group access" | [F] same |
| PSK users | "As PSK users do not have a registered mobile device, they can't approve requests and so cannot use open banking." | [F] same |
| Approval device | 365: "You need the Bank of Ireland mobile app to approve open banking requests"; "The Bank of Ireland app replaces the KeyCode app previously used". BOL: "If using your Business On Line profile, you will already be using the Approve app"; login = BOL username + 6-digit Secure Code from the Approve app. Enable Banking adds app-to-app redirect for BOI (KeyCode replaced "since 2023"). | [F] help-roi; [V] https://enablebanking.com/docs/markets/ie |
| Consent dashboard | 365: Profile → "Open Banking Connections". BOL: Admin → "Open Banking Connections" → Disconnect. | [F] help-roi |
| Re-auth cadence | Developer docs: "For ROI AISP, 90 days re-authentication of Refresh Token has been updated to 180 days." Customer page still says "we will ask you to authenticate yourself at least every 90 days". | [F] BOI Anypoint AIS asset (URL in Sources); help-roi |
| Legal basis for 180 days | Delegated Reg. (EU) 2022/2360, new Art 10a: SCA is needed when information is accessed via an AISP "for the first time" and when "more than 180 days have elapsed". It applies from **25 July 2023**. | [F] EUR-Lex 32022R2360 |
| Unattended frequency | "whenever the payment service user does not actively request such information, no more than four times in a 24-hour period". Aggregator docs repeat the 4/day cap (Yapily, Enable Banking, GoCardless, TrueLayer). | [F] BOI AIS asset; Yapily data-restrictions; Enable Banking FAQ |
| API standard | "We currently provide documentation for the Open Banking Read/Write APIs that were developed by Open Banking Limited." Docs cover "Bank of Ireland (ROI) and Bank of Ireland UK". | [F] https://developer.bankofireland.com/locale-en.json |
| API reliability | Q3 2026 "API Channel": **99.98% uptime**, AISP average response **213.55 ms**, error rate **0.40%**. 365 and BOL channels: 100.00%. | [F] https://www.bankofireland.com/the-second-payment-services-directive/our-online-service-performance/ |
| Credit unions | CBI: credit unions are exempt from providing "access to members' accounts to third party providers". The landlord's or tenants' credit-union accounts cannot be connected. | [F] https://www.centralbank.ie/regulation/psd2-overview/faq |
| Other BOI details | Sibling report B1a, not re-checked here: BOI ROI AIS returns accounts, balances and transactions only; up to ~1 year history; no push for incoming credits; BOI charges nothing. | [S] /tmp/claude-0/s/630044610228/scratchpad/research/B1a-boi-open-banking-direct.md |

**Regulatory status of the startup** [F + I]:
- An unregulated firm must obtain BOI data through a licensed AISP. Two quotes:
  - TrueLayer: "If you're not regulated as an AISP, you must retrieve PSU account information through a regulated AISP such as TrueLayer".
  - Yapily: "Access to bank APIs ... is restricted to licensed Third Party Providers".
- The alternative is registering with the CBI as an AISP. The CBI AISP register (as at 1 Dec 2026) holds only 7 entries, one of them withdrawn on 24 Apr 2026; see 3.19.
- Whether the startup's display of a landlord's transactions back to that landlord requires an agent registration in Ireland is a legal question. Sibling report B1a cites EBA Q&A 2018_4098, under which an AISP may pass data to a third party with the PSU's explicit agreement [S]. See Open questions.

---

## 3. Provider profiles

### 3.1 TrueLayer (UK / Ireland)

**Coverage (IE)** [F], live providers API https://auth.truelayer.com/api/providers, fetched 5 Dec 2026:
- 96 providers in total, 8 of them Irish:
  - `ob-aib`, `ob-aib-business`
  - `ob-boi-ie` (Bank of Ireland), `ob-boi-ie-business` (Bank of Ireland Business)
  - `ob-ptsb`, `ob-revolut-ie`, `ob-transferwise-ie` (Wise), `xs2a-bunq-ie`
- BOI scopes are accounts, balance, transactions, cards and offline_access. Unlike AIB, BOI has **no direct_debits or standing_orders scopes**.
- Both BOI entries carry `availability.recommended_status: "healthy"`.
- Not listed: N26, An Post, EBS.

**Licence** [F]:
- TrueLayer (Ireland) Limited, company 671615, "regulated by the Central Bank of Ireland" (https://truelayer.com/en-ie/).
- CBI register of payment institutions: **C433487**, authorised **28 Jul 2021**, services **3a, 3c, 7, 8**, with a French branch.
- UK entity: TrueLayer Ltd, FCA FRN 901096.

**Unregulated clients** [F]:
- "Non-regulated and agents of TrueLayer customers must use TrueLayer's flow" (Data API v1 overview).
- Mandatory consent copy for unregulated EU clients includes "TrueLayer regulated by the Central Bank of Ireland".
- TrueLayer must review custom consent UIs ("Submit your UIs for review").

**API version caveat** [F]:
- Data API v3 page: "Currently, Data V3 is only supported in the UK."
- The v1 page tells first-time integrators to use v3.
- So an Irish build sits on **v1**, the older API [I: a sign that EU data access is a lower investment priority].

**Consent** [F]:
- "In general, authentications expire after a set period of time ... usually 90 days. The exception is the UK".
- Consent copy states the duration "90 days" when `offline_access` is used.
- "Extending a connection is only supported for UK users. For users in the EU, you need to use a `refresh_token` or reauthenticate with a new `access_token` for ongoing access to user data."

**Refresh and webhooks** [F]:
- Requests can be async (`async=true`, `webhook_uri`). A webhook fires when results are ready; it is not a "new transaction" push.
- The API reference says the end-user IP header is "Necessary to overcome 4 calls per day rate limits" when the user is present.
- There is no TrueLayer-scheduled background refresh in v1 [I: from the docs reviewed].

**Transaction fields** [F]:
- `description`, `transaction_category`, `merchant_name`.
- `meta.provider_reference`, `meta.counter_party_preferred_name`, `meta.counter_party_iban`, `provider_transaction_id`.
- `transaction_classification` and `merchant_name` are "supported for banks in the UK, Ireland and France".

**Pricing** [F]:
- https://truelayer.com/pricing/ returns 404. The Data page says "Talk to us".
- The docs imply billing **per connection per month**: use `connections/extend` rather than a new connection, because "This avoids double billing within a single month".

**Onboarding:** Console sign-up and a free sandbox are self-serve [F]. Production terms are not public.

**Reliability signals:** live per-provider health status and a provider-availability webhook (payments) [F].

**Strategic note** [I]: the website emphasises Pay by Bank. Data is still marketed ("Talk to us"), but v3 being UK-only suggests EU data is in maintenance mode.

### 3.2 Yapily (UK / Lithuania)

**Coverage** [F / V]:
- Coverage page lists Ireland; headline figures "2,000 Banks and institutions" and "19 Countries and counting, with the majority of banks covered in the UK and Germany" [V].
- Docs include a **"Bank of Ireland (Ireland)"** registration section (QWAC/QSEAL eIDAS certificates in an SSA on the Open Banking Directory) [F]. [I] That section describes the bring-your-own-licence path; availability of BOI ROI under Yapily Connect (Yapily's licence) still needs confirming in the Institutions API.
- Docs also include configuration pages for AIB, PTSB, and Danske Bank Ireland Business [F].
- Hosted Pages (Beta) is available for **Data** in Ireland [F].
- Not verified: BOL support and the full Irish list. The Institutions API needs credentials.

**Licence** [F]:
- Yapily Connect Ltd: FCA 827001.
- **Yapily Connect UAB**: "regulated by the Bank of Lithuania with no. LB002045".
- Yapily Ltd: "not a regulated entity".

**Unregulated clients** [F]:
- "Yapily Connect (Recommended for most)"; "Time to go live: Days (use Yapily's existing registrations)".
- The end user sees "Yapily Connect Ltd/UAB" on bank screens.
- Mandatory consent-screen elements: "We have partnered with Yapily Connect ...", the expiry date, and links to Yapily's terms.

**Consent** [F]:
- "AIS consents expire after 90 days (UK) or **180 days (EEA)**."
- In the EEA, re-authentication with SCA goes through the re-authorise endpoint.
- Reminder messaging before expiry is expected.

**Refresh and webhooks** [F]:
- The 4/day unattended cap applies (429 when exceeded).
- Webhooks exist for payments, consent events and "data access notifications" (from the docs index).
- No new-transaction push was identified [I].

**Transaction fields** [F]: `description`, `reference`, `transactionInformation`, `payerDetails`/`payeeDetails`, `proprietaryBankTransactionCode`, `isoBankTransactionCode`, `enrichment` (Data Plus), plus Transaction Hash for de-duplication.

**Pricing** [F]: none published ("Pricing designed around your business needs"; "Talk to an expert").

### 3.3 Salt Edge (Canada / UK; EU via Czech AISPs)

**Coverage (IE)** [F], `https://www.saltedge.com/backend/v1/providers?country_code=IE` (the data source behind https://www.saltedge.com/products/account_information/coverage/ie), fetched 5 Dec 2026. There are **30 live Irish providers**:
- BOI and AIB:
  - **Bank of Ireland 365 Online** (personal; open_banking / api; AIS + PIS)
  - **Bank of Ireland Business On Line** (business; open_banking / api)
  - AIB personal, AIB Business, and "Allied Irish Banks Web Banking" (**non_regulated / screen_scrapping**)
- Other Irish banks: PTSB (AIS), EBS, Revolut, N26, bunq, **An Post Bank**, An Post Money Credit Card, Avantcard
- Others: Wise, Barclays, Barclays Corporate, HSBCnet, Danske Business, Soldo, Swan, Juni, Wamo, SumUp, Airwallex, Curve, Crypto.com, Elavon, European Depositary Bank, ING WB, PayPal

**Licence chain** [F], Partner Terms:
- For UK accounts the Company is Salt Edge Limited (FCA 822499).
- For EU/EEA accounts "the Company is either: (i) **Spendee a.s.** ... regulated by the Czech National Bank as an account information service provider, or (ii) **BudgetBakers s.r.o.** ... regulated by the Czech National Bank".

**Unregulated clients** [F / V]:
- Partner Program: "No PSD2 licence? Access real-time bank data from all Europe in 15 minutes" [V].
- Partners start in "pending" status (fake and sandbox banks only), then "Test", then "Live" [F].
- Requirements include 2FA and a consent-revocation option [F].

**Refresh and webhooks** [F]:
- `daily_refresh` means "the connection should be automatically refreshed by Salt Edge, defaults to true".
- Callbacks: success, failure, notify and destroy ("recommended way of synchronizing data").

**Transaction fields** [F]: `description`, `extra.payer`, `payer_information`, `payee`, `payee_information`, `posting_date`, plus categorisation and merchant identification.

**Pricing** [F]: the /pricing page returns 404; the partner page says "Request a demo".

### 3.4 Enable Banking (Finland)

**Coverage** [F / V]:
- Ireland page lists major ASPSPs: "AIB, Bank of Ireland, Permanent TSB, Revolut".
- "The vast majority of credit unions operating in Ireland do not provide Open Banking APIs."
- "Irish ASPSPs exclusively expose redirect-based authentication flows that follow the UK Open Banking security profile."
- "Initiation of Instant SEPA Credit Transfers (SCT Inst) is not yet supported by incumbent Irish banks". This conflicts with BOI's own page, which describes open-banking-initiated SEPA Instant notifications; see Open questions.
- [V] Home page: "One PSD2-compliant API connects you to 2,700+ banks across 30 European countries, business and personal accounts alike. We use official bank APIs only".
- Not verified: BOL support.

**Licence** [F]: "Registered Account Information Service Provider regulated by Finnish Financial Supervisory Authority (FIN-FSA)". Enable Banking Oy, business ID 2988499-7.

**Pricing** [F]:
- "Our pricing is volume based. The cost depends on the number of accounts accessed and payments made per month. There is a minimum invoicing per month".
- Free "restricted" production mode (linked accounts only) is for "evaluation purposes or for the personal use of private individuals". It is not for business use (Terms, last updated 9 Jan 2026).

**Consent** [F]: "For the majority of ASPSPs, this value corresponds to 180 days" (`maximum_consent_validity`).

**Refresh and webhooks** [F]:
- "many ASPSPs have the limit of 4 times a day"; on a rate-limit error, resume after 6 hours.
- The only documented webhook is the **Payment Status Webhook**, so AIS data must be polled.

**Data** [V]: harmonised format, or "the bank's original format" on request.

### 3.5 Tink (Sweden; owned by Visa)

**Coverage (IE)** [F], public endpoint `https://api.tink.com/api/v1/providers/IE`, fetched 5 Dec 2026. There are 8 providers:
- AIB (personal) and AIB Business (BETA)
- **Bank of Ireland Personal** (`ie-bankofireland-ob`, enabled) and **Bank of Ireland Business** (`ie-bankofireland-business-ob`, **BETA**)
- N26 (BETA), Permanent TSB, Revolut, and Wise (BETA)
- The Transactions SDK lists IE as a supported market.

**Business accounts caveat** [F]:
- "Business Transactions is an **Enterprise-only** product with limited market availability. Tink can connect to Business Accounts in the United Kingdom, Portugal, and Sweden."
- This conflicts with the SDK reference, which lists IE as a Business Transactions market.
- Treat BOL via Tink as unproven [I].

**Pricing** [F]:
- Standard plan: "Contact us", self-serve "Get Started", "Tink's license".
- Enterprise: "Custom pricing".
- "The prices listed on this page are applicable exclusively to our existing customers".

**Consent** [F]: continuous access "for 90 days (which is the maximum consent time)", per the docs. Consents are renewed through the Tink Link "update-consent" flow.

**Refresh and webhooks** [F]:
- Automatic refresh "usually happens every 6 hours".
- Webhooks: `refresh:finished`, `account-transactions:modified`, `account-transactions:deleted`.

**Fields** [F] (Business Transactions doc): original and cleaned descriptions, bank transaction reference, merchant name and MCC (where available).

**Entity:** Tink AB, per the © notice [F]. The Visa ownership dates from 2022 [background, not re-verified].

### 3.6 Plaid (EU via Plaid B.V.)

**Coverage (IE)** [F], https://plaid.com/documents/eu_institution_coverage.csv ("Generated on: 2026-11-24"). There are 12 IE rows:
- AIB Personal and AIB Business
- **BOI 365 online** (data=1, personal) and **BOI Business On Line** (data=1, identity=1, business)
- Monzo, **N26**, Revolut, SumUp, Wise, Woolsocks, and PTSB (data)
- Not listed: bunq, An Post, EBS.

**Licence** [F]: "Plaid B.V. ... authorised and supervised by De Nederlandsche Bank (DNB) under registration number R179714".

**Pricing** [F]:
- "**If your business is based in the EU or UK, or serves end users there, only Custom plans are available.**"
- The free Trial is "US/Canada only".
- Transactions is billed as a **monthly subscription per Item** while an access token exists.

**Refresh and webhooks** [F]:
- Updates "typically between one and four times per day".
- `SYNC_UPDATES_AVAILABLE` webhook; `/transactions/refresh` is a paid add-on.
- **`PENDING_EXPIRATION` fires 7 days before EU consent expiry**, and `consent_expiration_time` is exposed on the Item.

**SDK** [I]: the Link SDKs for web and mobile are mature and best-documented. The drawback is the sales-led, Custom-only EU contract.

### 3.7 GoCardless Bank Account Data (formerly Nordigen)

**Status:**
- [S] "From July 2025 onwards, GoCardless has stopped accepting new Bank Account Data accounts" (https://actualbudget.org/docs/advanced/bank-sync/gocardless). Actual's provider list also marks it "not accepting new accounts".
- [F] https://gocardless.com/bank-account-data/pricing/ returns 404.
- [F] Bank Account Data pages are absent from the en-GB and en-IE sitemaps, and /bank-account-data/coverage/ redirects to a Google Sheet.
- [F] The sign-up route still loads an Auth0 sign-up form, but a working form does not prove that new accounts are approved.
- [F] "GoCardless is now part of Mollie" (completed; release dated 1 Sep 2026). "no immediate changes to services ... or contracts" for existing customers.
- [F] nuapay.com now 302-redirects to gocardless.com, so the Irish-founded Nuapay brand appears to be absorbed.

**Licence** [F]:
- EU AIS: GoCardless SAS, "authorised by the ACPR ... Bank Code (CIB) 17118, for the provision of account information services".
- UK AIS: GoCardless Ltd, FCA 597190.

**Coverage (IE)** [F], coverage sheet:

| Institution | Max history | Account types |
|---|---|---|
| BOI 365 Online (BOFIIE2D) | 365 days | private yes, business no |
| BOI Business On Line (BOFIIE2D) | 365 days | business yes |
| PTSB | **89 days** | |
| AIB | 730 days | AIB "doesn't return account holder name" |
| AIB Corporate | | |

- Also listed: EBS, Revolut, bunq, Fire, HSBCnet, Barclays IE, Soldo, ING WB and Pleo. N26, Wise (EEA), Stripe and PayPal are listed as "ALL" countries.

**Technical** [F]:
- Up to 24 months of history and 90 days of access by default.
- Banks may limit to "4 API calls per day for every account", per endpoint.
- **No webhooks documented.**
- Fields: `remittanceInformationUnstructured`, `debtorName`, `debtorAccount`, `endToEndId`, `bankTransactionCode`, `additionalInformation`.
- `internalTransactionId` can change on reconnect.

**Verdict** [I]: do not build on it unless GoCardless or Mollie confirms in writing that new accounts are accepted.

### 3.8 Token.io

**Coverage** [F], https://token.io/coverage. Irish rows show both Payments and Data as "Available":
- AIB (ROI) Business, AIB (ROI) Personal
- An Post, Avantcard, **Bank of Ireland - Personal**, Bunq Ireland, Elavon, PTSB, Revolut Ireland, Soldo, Wise Ireland
- There is **no BOI ROI business row**; BOI UK has Personal and Business.

**Licence:** "Use Token's AIS license or bring your own" [V].

**Positioning** [I]: an A2A payments infrastructure vendor selling to banks, PSPs and large merchants. Pricing is not public. It is a poor fit for an early-stage landlord app that needs BOL.

### 3.9 Mastercard Open Finance Data (Europe) (formerly Aiia / Mastercard Open Banking)

- [V] Product listing (developer.mastercard.com llms.txt index): "Connect your applications to ~3,000 European banks to access financial data and enable seamless payments".
- [F] Support FAQ:
  - A customer's own AISP licence "is not necessary".
  - Supports "banks ... across the European Union and European Economic Area (EEA)".
  - Data refresh is "Scheduled ... (for example, daily)", plus on-demand and webhooks.
- [F] "Ongoing consent is valid for a specified duration (for example, 90 days or 12 months)"; validity "typically ranging from 90 days to 12 months" by use case and bank. Bank re-auth expiry triggers a webhook. [I] For EEA banks the 180-day SCA rule still applies underneath.
- [F] "Onboarding for Open Finance Data is currently a manual process. Contact us".
- Not verified: **BOI and Irish coverage**. The Supported Banks list is not public.
- Pricing is not public.

### 3.10 Powens (France; includes Unnax)

- [F] Coverage page lists **Ireland** under "Transactions, Business transactions", alongside FR, PT, BE, AT, ES, DE, LU, CZ, IT and NL.
- [V] "1,800+ financial institutions across Europe". A "Startup Program" exists, with no published terms or prices.
- [F] Licence: Powens is a "payment institution" registered with the ACPR, CIB 16948.
- Not verified: the BOI-specific list. Pricing is not public.

### 3.11 Bridge (by BPCE, France)

- [F] The API's provider filter enum includes `IE`, but the provider list needs credentials, so Irish banks are unverified.
- [F] The pricing page has no prices ("Réserver une démo").
- [V] "700+ clients actifs", "10 M de comptes bancaires synchronisés chaque jour".
- France-centric [I].

### 3.12 finAPI (Germany): no Ireland, but public prices (benchmark)

- [F] AIS and PIS "in 13 European countries": AT, BE, CZ, FR, DE, HU, IT, NL, RO, SK, SI, ES, UK. **Ireland is not listed.**
- [F] Prices, EUR, net of VAT, monthly:
  - Access B2C: up to 200 users €60 flat; up to 1,000 users €300; 1,001–5,000 users €0.30 per user.
  - Access B2X: €100 / €500 / €0.50 per user.
  - Using finAPI's "PSD2 licences" (AIS, incl. finAPI web form): up to 200 users €200, plus €100 for each further band of 100, reaching **€1,000 at 901+**.
  - Licences are cumulative and "net prices, plus VAT". Access includes one country ("Add-on International" for more: €20 up to 200 users, €100 up to 1,000) and one automated update per day ("Add-on Batch" for up to 4 a day: same €20/€100 scale).
  - 30-day free trial.

### 3.13 Fintecture (France)

[F] "établissement de paiement ... ACPR sous le N°17248". Its products are transfer-based (Virement Immédiat or Intelligent). There is no Irish or AIS proposition on the site. Not relevant.

### 3.14 Brite (Sweden)

[F] Brite AB, authorised by Finansinspektionen; a payments provider. The website blocks automated fetches (403). No AIS or Irish data proposition was found. Not relevant.

### 3.15 Volt

[F] The docs index shows payments, payouts and **"Verify (AIS)" (account-ownership proof)**. There is no continuous transaction-feed product [I]. Not relevant for rent reconciliation.

### 3.16 Codat

[F] Its banking integrations are **Plaid and TrueLayer**: "You'll need to register with your chosen provider". It adds no Irish coverage and adds a layer of cost and complexity [I]. Only relevant if accounting-system data is also needed.

### 3.17 Klarna Open Banking (Kosma)

- [F] `docs.openbanking.klarna.com` returns an S3 404 ("NoSuchKey ... docs/index.html").
- [F] `kosma.com` 301-redirects to klarna.com.
- [I] There is no longer any developer-facing third-party open-banking offering. Treat it as discontinued for new customers.

### 3.18 UK-only providers: Finexer and Moneyhub

- [F] Finexer: "Open banking infrastructure for the new wave of UK fintech". Its plans (Startup "Discounted pricing", Standard, Enterprise) show no figures.
- [F] Moneyhub: FCA 809360; no EU or Irish proposition.
- Both are excluded.

### 3.19 Irish players

**Fire.com** (Fire Financial Services Ltd):
- [F] CBI PI register C58301, authorised 2 Jul 2018, services 3a, 3b, 3c, 5, 7, 8.
- [F] Business account pricing:
  - €10/month
  - "Bank transfer in" €0.29
  - "Open banking payments" **20c + 0.2%**
  - Additional accounts €50 one-off
- [F] Webhooks: "Lodgment Received", "Payment Request Payment Received", "Fire Open Payment Lodgment Received".
- [V] The blog (2 Jul 2025) pitches property management: "Issue unique IBANs linked directly to each landlord instantly", "Fire's API-accessible accounts with webhook notifications for lodgements".
- [I] Fire is not a BOI aggregator. It is an alternative rent-receiving rail, or a pay-by-bank initiator.

**CBI Register of Account Information Service Providers** (as at 1 Dec 2026) [F]:

| Ref | Name | Registered | Withdrawn |
|---|---|---|---|
| C176625 | Circit Limited | 25 Feb 2019 | |
| C190092 | CRIF RealTime Ireland Limited | 22 Apr 2024 | |
| C191059 | Verge Capital Limited t/a Finclude, Finstream, Verge.Capital | 9 Mar 2020 | |
| C223438 | Experian Ireland Limited | 9 Jun 2022 | |
| C271148 | Gleman Software Development Limited t/a Bullet | 5 Sep 2024 | |
| C431903 | LoanITT Limited t/a Loanitt, Kyiper | 5 Nov 2021 | **24 Apr 2026** |
| C521254 | Intuit Ireland Software Limited | 2 Apr 2024 | |

- [I] None of these is a general-purpose developer aggregator. Their use cases are audit confirmations, credit and lending, and accounting.
- [F] Payment institutions holding AIS (service 8) include TrueLayer (Ireland) Ltd, Fire, and Fexco Corporate Payments Ltd (C55083; services 6, 7, 8).
- Other aggregators serve Ireland by **passporting** from SE, LT, NL, FI, FR and CZ.

---

## 4. Comparison tables

### 4.1 Irish institution coverage

All checks on 5 Dec 2026 in each provider's own public data. Key: **Y** = listed; **β** = listed as beta; **–** = not in that list (which does not prove it is unsupported); **?** = not verifiable without credentials.

| Provider (data source) | BOI 365 (ROI personal) | BOI BOL (ROI business) | AIB | PTSB | EBS | Revolut | N26 | bunq | An Post | Credit unions |
|---|---|---|---|---|---|---|---|---|---|---|
| TrueLayer (providers API) | Y ("healthy") | Y ("healthy") | Y (+Business) | Y | – | Y | – | Y | – | – |
| Plaid (EU CSV 24 Nov 2026) | Y | Y | Y (+Business) | Y | – | Y | Y | – | – | – |
| Tink (providers/IE API) | Y | **β** | Y (+Business β) | Y | – | Y | β | – | – | – |
| Salt Edge (backend API) | Y | Y | Y (+Business; +1 scraping) | Y | Y | Y | Y | Y | Y (Bank + Money CC) | – |
| GoCardless BAD (sheet) | Y | Y | Y (+Corporate) | Y (89-day history) | Y | Y | Y ("ALL") | Y | – | – |
| Token.io (coverage page) | Y | **–** | Y (+Business) | Y | – | Y | – | Y | Y | – |
| Yapily (docs) | Y (registration doc) | ? | Y (config) | Y (config) | ? | ? | ? | ? | ? | – |
| Enable Banking (IE page) | Y (named) | ? | Y | Y | ? | Y | ? | ? | ? | – ("vast majority ... do not provide") |
| Mastercard Open Finance | ? | ? | ? | ? | ? | ? | ? | ? | ? | – |
| Powens | ? (IE listed) | ? | ? | ? | ? | ? | ? | ? | ? | – |
| finAPI | **No Ireland** | | | | | | | | | |

### 4.2 Commercial and onboarding

| Provider | Entity serving Irish users (regulator) | Can an unregulated startup use the provider's licence? | Self-serve start | Public price? (5 Dec 2026) |
|---|---|---|---|---|
| TrueLayer | TrueLayer (Ireland) Ltd (**CBI** C433487) | Yes; must use TrueLayer flow and mandatory copy; UI review | Console + sandbox | No (pricing page 404) |
| Yapily | Yapily Connect UAB (Bank of Lithuania LB002045) | Yes (Yapily Connect) | Console; Hosted Pages β | No |
| Salt Edge | Spendee a.s. / BudgetBakers s.r.o. (Czech National Bank) | Yes (Partner Program) | Pending → Test → Live | No (pricing page 404) |
| Enable Banking | Enable Banking Oy (FIN-FSA) | Implied via contract (not stated verbatim) | Control Panel; free restricted mode (evaluation/personal only) | No (volume-based + monthly minimum) |
| Tink | Tink AB (Sweden) | Yes (Standard = "Tink's license") | "Get Started" | No ("existing customers" only) |
| Plaid | Plaid B.V. (DNB R179714) | Yes | Dashboard, but EU = **Custom plan only** | No |
| GoCardless BAD | GoCardless SAS (ACPR) | Existing customers only | Closed to new accounts since Jul 2025 [S] | Page removed |
| Token.io | Not checked | "Token's AIS license or bring your own" | Contact sales | No |
| Mastercard OF Data | Mastercard (AISP) | Yes | **Manual onboarding** via sales | No |
| Powens | Powens SAS (ACPR CIB 16948) | Implied | Contact; Startup Program | No |
| finAPI (benchmark) | finAPI (BaFin) | Yes (paid "PSD2 licences" add-on) | 30-day free trial | **Yes** |
| Fire.com (alternative rail) | Fire Financial Services (**CBI** C58301) | n/a (account provider) | Sign-up | **Yes** |

### 4.3 Technical

| Provider | EU consent and re-auth (per provider docs) | Unattended refresh | Push notifications | Fields that help rent matching |
|---|---|---|---|---|
| TrueLayer | ~90 days; bank re-auth; `extend` is UK-only | Client polls; 4/day unless user-present IP header | Async job-completion webhook (v1) | description, `provider_reference`, `counter_party_preferred_name`, `counter_party_iban` |
| Yapily | **180 days (EEA)**; re-authorise with SCA | Client polls; 4/day | Payment/consent webhooks | reference, transactionInformation, payer/payee details, ISO/proprietary codes |
| Salt Edge | `period_days` configurable | Salt Edge `daily_refresh` (default on) | Callbacks (success/fail/notify/destroy) | description, payer, payer_information, payee |
| Enable Banking | `valid_until`; **180 days** for most ASPSPs | Client polls; 4/day; retry after 6 h | None for AIS (payment status only) | Harmonised or raw bank format |
| Tink | 90 days (docs); update-consent flow | Auto ~every 6 h | `account-transactions:modified` etc. | Original and cleaned description, bank reference |
| Plaid | `consent_expiration_time`; **PENDING_EXPIRATION 7 days ahead** | 1–4×/day (paid on-demand refresh) | `SYNC_UPDATES_AVAILABLE` | name, merchant_name, category |
| GoCardless BAD | 90 days default (custom up to institution max) | Client polls; ≤4/day per endpoint | None | remittanceInformationUnstructured, debtorName, debtorAccount, endToEndId |
| Mastercard OF | 90 days to 12 months (examples); bank re-auth via webhook | Scheduled (e.g. daily) + on-demand | Webhooks | not reviewed |
| *BOI API itself* | *180-day ROI refresh-token re-auth* | *4 per 24 h unattended* | *No push for incoming credits (B1a)* | *OBIE Read/Write v3.1.x fields (B1a)* |

### 4.4 Indicative monthly cost for 100 and 1,000 landlord bank connections

| Option | Basis | 100 connections | 1,000 connections |
|---|---|---|---|
| TrueLayer | Not public; billing implied per connection per month | Quote needed | Quote needed |
| Yapily | Not public | Quote needed | Quote needed |
| Salt Edge | Not public | Quote needed | Quote needed |
| Enable Banking | Not public; "minimum invoicing per month" plus volume | ≥ monthly minimum (unknown) | Quote needed |
| Tink | Not public for new customers | Quote needed | Quote needed |
| Plaid | Custom only in EU; Transactions = per-Item monthly subscription | Quote needed | Quote needed |
| **Benchmark: finAPI list price** (no Irish coverage) | Public EUR list, net of VAT | **€260** (B2C €60 + AIS licence €200) to **€300** (B2X €100 + €200) | **€1,300** (B2C €300 + AIS licence €1,000) to **€1,500** (B2X €500 + €1,000) |
| Alternative: Fire.com rent account per landlord | Public: €10/month + €0.29 per incoming transfer | Example: 100 landlords × 6 tenants → 100 × (€10 + 6 × €0.29) = **€1,174/month** (usually borne by landlords) | 1,000 landlords → **€11,740/month** |
| Alternative: Fire open-banking payment request | Public: 20c + 0.2% per payment | €500 rent → €1.20 per payment | same unit cost |

Notes on the cost table:
- [I] The benchmark shows the order of magnitude an EU aggregator charges when the client uses the aggregator's licence. It is **not** a BOI price.
- Request at least three quotes covering:
  - per-connection price
  - monthly minimum
  - set-up fee
  - contract term
  - re-authentication billing (does a re-link count as a new connection?)
  - overage on refresh calls
- One landlord may hold several accounts behind one connection.

---

## 5. Ranked shortlist for an early-stage Irish startup (BOI transaction data for rent reconciliation)

**1. TrueLayer**
- Why:
  - Verified BOI 365 and BOL providers, both "healthy".
  - Irish-regulated (CBI) AISP, so consent screens cite the Central Bank of Ireland. This is a trust benefit with Irish landlords [I].
  - Explicit support for unregulated clients.
  - Useful counterparty and reference fields.
  - Same vendor for pay-by-bank later (PIS permission held).
- Risks:
  - EU is on legacy Data v1; v3 is UK-only.
  - 90-day re-auth in EU docs.
  - Pricing and minimums unknown.
  - Payments-first strategy.
- Ask: minimums, per-connection price, a 180-day EU consent roadmap, and the Data v3 EU timeline.

**2. Yapily**
- Why:
  - Licence-as-a-service via Yapily Connect UAB.
  - **180-day EEA consents**, i.e. 2 re-auths a year instead of 4.
  - Hosted Pages for Data in Ireland (β).
  - Rich transaction fields.
- Risks: BOL coverage unverified; pricing not public; consent screens show "Yapily Connect".
- Ask: confirm BOI ROI business support live, pricing, and webhook events for data.

**3. Salt Edge**
- Why:
  - Broadest verified Irish list (BOI 365 + BOL, An Post, EBS, N26, bunq).
  - Automatic daily refresh and callbacks; a Partner Program built for unlicensed firms.
- Risks:
  - EU licence is provided by third-party Czech AISPs (Spendee, BudgetBakers), so diligence on the licence chain, passporting into Ireland and GDPR roles is needed.
  - One scraping connector exists (avoid it).
  - Pricing not public.

**4. Enable Banking**
- Why:
  - Cheap to evaluate (restricted mode with the founder's own accounts).
  - 180-day consents; strong business-account positioning; transparent docs; raw bank data available.
- Risks: no AIS webhooks; monthly minimum; BOL unverified.

**Backups:**
- **Tink**: BOI personal is GA, but business is β and Business Transactions is Enterprise-only and lists no IE business coverage.
- **Plaid**: excellent SDK and BOI 365 + BOL data, but EU is Custom-plan-only with no published minimum.

**Not recommended now:**
- GoCardless BAD (closed to new accounts)
- Token.io (no BOI ROI business)
- Mastercard OF (manual, enterprise; Irish coverage unverified)
- Powens and Bridge (Irish coverage unverified)
- finAPI (no Ireland)
- Fintecture, Brite, Volt (payments)
- Codat (wrapper)
- Klarna Kosma (gone)
- Finexer, Moneyhub (UK)

**Long-term option:** register directly with the CBI as an AISP. The CBI AISP-only register lists just 7 firms (6 still active). This needs PII/insurance and BOI onboarding via the OB Directory with eIDAS certificates (see B1a) [I].

---

## 6. Implications for the founder's app

### Copy (proven patterns)
- Use the aggregator's **hosted or licensed consent flow** (TrueLayer auth dialog, Yapily Hosted Pages, Tink Link, Salt Edge Connect). Do not seek an AISP licence at launch.
- Build a **consent-health scheduler**:
  - Track the expiry date per connection (Plaid exposes `consent_expiration_time` and warns 7 days ahead; Yapily expects pre-expiry reminders).
  - Send the landlord reminders through the app's own scheduled messaging (WhatsApp, SMS or email) with a one-tap re-link [I]. This reuses the founder's messaging must-have.
- Use **user-present refreshes**: trigger a refresh whenever the landlord opens the dashboard. TrueLayer documents the end-user IP header "to overcome 4 calls per day rate limits". Run background polling at most 4 times a day.
- Use a **deterministic matching key**: give each tenant (or each lease) a unique payment reference. Match on amount, reference (`remittanceInformationUnstructured` / `provider_reference` / `reference`) and payer name (`debtorName` / `counter_party_preferred_name` / `payerDetails`). Use idempotency hashes, because GoCardless says internal IDs can change after re-link and Yapily offers a Transaction Hash.
- **Request credits-only data scope** where possible, to minimise data and reassure landlords [I].

### Avoid
- Building on GoCardless Bank Account Data (closed to new accounts; ownership change to Mollie).
- Promising "instant" rent confirmation from AIS alone. The 4/day unattended cap and polling-only providers make it hours. For real-time confirmation, offer **pay-by-bank (PIS)** or a dedicated rent IBAN (Fire) as an option [I].
- Assuming every BOI customer can connect:
  - BOL users need admin "group access".
  - PSK-only users cannot connect.
  - Credit-union accounts never connect.
  - Each needs a fallback, e.g. CSV statement import; see B1a for the BOL 90-day CSV.
- Assuming 180-day consents: the outcome depends on the aggregator (TrueLayer and Tink docs say 90).
- Salt Edge's AIB "Web Banking" screen-scraping connector. Use the open_banking ones.

### Gaps to exploit (aggregator-related)
- Irish landlords mix personal (365) and business (BOL) accounts. Support both, plus Revolut and AIB, in one "connect your bank" step. This is a differentiator only if the chosen aggregator covers BOL; verify before launch.
- Present a "**connection health**" panel (days until re-auth; last successful sync), because BOI's own help page and the developer docs disagree on 90 vs 180 days, which will confuse users [I].
- Optional premium: a "**rent account**" on Fire-style unique IBANs per landlord or property, with lodgement webhooks. This gives perfect reconciliation, and the funds can be swept to BOI [I].

---

## 7. Open questions (to resolve with vendors, counsel or tests)

1. **Prices:** per-connection or per-account monthly price, monthly minimum, set-up fee and term at 100 and 1,000 connections for TrueLayer, Yapily, Salt Edge, Enable Banking, Tink and Plaid. Does a re-auth or re-link count as a new billable connection?
2. **BOL coverage** at Yapily, Enable Banking, Token.io and Mastercard. When does Tink's BOI Business leave beta, and is it usable on the Standard plan or only via Enterprise Business Transactions?
3. **Real field population for BOI incoming SEPA credits:** payer name, remittance info, end-to-end ID. Test with a live 365 and a live BOL account through two aggregators.
4. **Effective re-auth cadence per aggregator for BOI ROI (90 vs 180 days).** BOI's developer docs say 180 for ROI AISP; TrueLayer and Tink docs say 90.
5. **Regulatory perimeter:** does showing a landlord their own BOI transactions, plus derived rent status, require the startup to be a registered agent of the AISP in Ireland, or is the EBA Q&A 2018_4098 data-recipient model enough? What GDPR controller/processor split applies?
6. **Salt Edge licence chain:** are Spendee a.s. and BudgetBakers s.r.o. passported to provide AIS in Ireland (CNB register / CBI notifications)? What consent-screen branding results?
7. **GoCardless BAD after Mollie:** written confirmation of the sign-up status and roadmap.
8. **TrueLayer:** timeline for Data v3 (with reconfirmation) in the EU. Will Data v1 EU be sunset?
9. **SEPA Instant via PIS from BOI:**
   - BOI's help page describes open-banking-initiated SEPA Instant notifications.
   - Enable Banking says incumbent Irish banks don't yet support SCT Inst initiation.
   - Resolve this before designing a "pay rent now" button.
10. **EU data residency and sub-processors** for each shortlisted aggregator. Not checked in this pass.
11. **PSR/PSD3 final text** (plenary forecast 14 Dec 2026): application dates and any changes to AIS permission dashboards and the 180-day rule. FiDA is stalled (awaiting EP first-reading position).

---

## 8. Sources (all accessed 5 Dec 2026 unless stated)

**Bank of Ireland / regulators / EU**
- BOI open banking help (ROI): https://www.bankofireland.com/accountaccess/help-roi/
- BOI PSD2 page: https://www.bankofireland.com/the-second-payment-services-directive/
- BOI API performance Q3 2026: https://www.bankofireland.com/the-second-payment-services-directive/our-online-service-performance/
- BOI Developer Hub (locale strings): https://developer.bankofireland.com/ and https://developer.bankofireland.com/locale-en.json
- BOI AIS asset (180-day ROI refresh token; 4/24 h): https://eu1.anypoint.mulesoft.com/exchange/portals/bankofireland/a52d35f4-6c7f-4e2a-97c2-2be7cd7d592c/account-and-transaction
- CBI registers download page (PI and AISP registers as at 01 Dec 2026): https://registers.centralbank.ie/DownloadsPage.aspx
- CBI PSD2 FAQ (credit unions exemption): https://www.centralbank.ie/regulation/psd2-overview/faq
- Delegated Reg. (EU) 2022/2360 (Art 10a; applies 25 Jul 2023): https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32022R2360
- RTS 2018/389 (Art 36(5) 4/day): https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32018R0389 (fetch returned empty; wording taken from BOI and aggregator docs)
- OEIL PSR 2023/0210(COD): https://oeil.europarl.europa.eu/oeil/en/procedure-file?reference=2023/0210(COD)
- OEIL PSD3 2023/0209(COD): https://oeil.europarl.europa.eu/oeil/en/procedure-file?reference=2023/0209(COD)
- OEIL FiDA 2023/0205(COD): https://oeil.europarl.europa.eu/oeil/en/procedure-file?reference=2023/0205(COD)
- Sibling report (BOI direct API): /tmp/claude-0/s/630044610228/scratchpad/research/B1a-boi-open-banking-direct.md

**TrueLayer**
- Providers API: https://auth.truelayer.com/api/providers
- Irish site footer: https://truelayer.com/en-ie/
- Legal: https://truelayer.com/legal/
- Data page: https://truelayer.com/data/
- Pricing (404): https://truelayer.com/pricing/
- Docs:
  - https://docs.truelayer.com/llms.txt
  - https://docs.truelayer.com/docs/data-api-basics.md
  - https://docs.truelayer.com/docs/general-data-api-concepts.md
  - https://docs.truelayer.com/docs/extend-a-connection.md
  - https://docs.truelayer.com/docs/ux-for-reconfirmation-of-consent.md
  - https://docs.truelayer.com/docs/enable-your-users-to-connect-their-bank-account.md
  - https://docs.truelayer.com/docs/collect-user-consent.md
  - https://docs.truelayer.com/docs/what-is-open-banking.md
  - https://docs.truelayer.com/docs/asynchronous-calls-and-webhooks.md
  - https://docs.truelayer.com/docs/transaction-data-reference.md
  - https://docs.truelayer.com/reference/getaccounttransactions.md
  - https://docs.truelayer.com/docs/supported-providers-table.md

**Plaid**
- Billing: https://plaid.com/docs/account/billing/
- EU coverage explorer: https://plaid.com/docs/institutions/europe/
- EU coverage CSV: https://plaid.com/documents/eu_institution_coverage.csv
- Transactions: https://plaid.com/docs/transactions/
- Items / webhooks: https://plaid.com/docs/api/items/
- EU footer: https://plaid.com/en-eu/

**Tink**
- Pricing: https://tink.com/pricing/
- Providers IE: https://api.tink.com/api/v1/providers/IE
- Docs:
  - https://docs.tink.com/resources/transactions/transactions-sdk-reference
  - https://docs.tink.com/resources/business-transactions/introduction-to-business-transactions
  - https://docs.tink.com/resources/business-transactions/business-transactions-sdk-reference
  - https://docs.tink.com/resources/transactions/refresh-data
  - https://docs.tink.com/resources/transactions/continuous-connect-to-a-bank-account
  - https://docs.tink.com/resources/transactions/webhooks-for-transactions
- Legal: https://tink.com/legal/

**Yapily**
- Site footer: https://www.yapily.com/
- Pricing: https://www.yapily.com/pricing
- Coverage: https://www.yapily.com/coverage
- Docs:
  - https://docs.yapily.com/concepts/licensing-and-registration.md
  - https://docs.yapily.com/concepts/consent-lifecycle.md
  - https://docs.yapily.com/institution-configurations/uk/Bank-of-Ireland.md
  - https://docs.yapily.com/registration-configurations/countries/ireland.md
  - https://docs.yapily.com/tools-and-services/yapily-connect/overview.md
  - https://docs.yapily.com/tools-and-services/yapily-connect/yapilyconnect-ux-ais-guidelines.md
  - https://docs.yapily.com/tools-and-services/hosted-pages/overview.md
  - https://docs.yapily.com/data/financial-data-resources/data-restrictions.md
  - https://docs.yapily.com/api-reference/financial-data/get-account-transactions.md
  - https://docs.yapily.com/getting-started/overview.md

**Salt Edge**
- Coverage IE: https://www.saltedge.com/products/account_information/coverage/ie
- Providers API: https://www.saltedge.com/backend/v1/providers?country_code=IE
- Partner Program: https://www.saltedge.com/products/account_information/partner_program
- Partner Terms: https://www.saltedge.com/legal/partner_terms_of_use
- Partners API docs: https://docs.saltedge.com/partners/v1/
- Product: https://www.saltedge.com/products/account_information
- Pricing (404): https://www.saltedge.com/pricing

**Enable Banking**
- Home page (coverage claim): https://enablebanking.com/
- Ireland: https://enablebanking.com/docs/markets/ie
- FAQ: https://enablebanking.com/docs/faq
- Terms (9 Jan 2026): https://enablebanking.com/terms
- Business: https://enablebanking.com/business
- Linked accounts: https://enablebanking.com/docs/api/linked-accounts
- Webhooks: https://enablebanking.com/docs/api/webhooks
- KB: https://enablebanking.com/knowledge-base/what-makes-enable-banking-different-to-other-open-banking-providers

**GoCardless / Nordigen**
- Product page: https://gocardless.com/bank-account-data/
- Coverage sheet: https://docs.google.com/spreadsheets/d/1EZ5n7QDGaRIot5M86dwqd5UFSGEDTeTRzEq3D9uEDkM (redirect from https://gocardless.com/bank-account-data/coverage/)
- Pricing (404): https://gocardless.com/bank-account-data/pricing/
- Docs:
  - https://docs.gocardless.com/bank-account-data/overview
  - https://docs.gocardless.com/bank-account-data/quick-start-guide
  - https://docs.gocardless.com/docs/bank-account-data/output-transaction-details
- Mollie deal: https://gocardless.com/blog/mollie-and-gocardless-combine/
- SSO footer (entities): https://bankaccountdata.gocardless.com/signup/
- [S] https://actualbudget.org/docs/advanced/bank-sync/gocardless and https://actualbudget.org/docs/advanced/bank-sync/
- Nuapay redirect: https://www.nuapay.com/

**Others**
- Token.io coverage: https://token.io/coverage
- Mastercard Open Finance Data:
  - https://developer.mastercard.com/product/open-finance-europe/ (JS page; claim read from https://developer.mastercard.com/llms.txt)
  - https://developer.mastercard.com/open-finance-data/documentation/support/index.md
  - https://developer.mastercard.com/open-finance-data/documentation/quick-start-guide/index.md
  - https://developer.mastercard.com/open-finance-data/documentation/consent-management/index.md
- Powens: https://www.powens.com/coverage/ · https://www.powens.com/startup-program/ · https://www.powens.com/sas-legal-notice/ · https://docs.powens.com/documentation/integration-guides/transactions/introduction-to-transactions.md
- Bridge: https://bridgeapi.io/pricing · https://docs.bridgeapi.io/reference/getproviders.md
- finAPI: https://www.finapi.io/en/products/country-coverage/ · https://www.finapi.io/en/prices/
- Fintecture: https://www.fintecture.com/
- Brite: https://docs.britepayments.com/
- Volt: https://docs.volt.io/llms.txt
- Codat: https://docs.codat.io/integrations/banking/overview/ · https://docs.codat.io/integrations/banking/truelayer/banking-truelayer/
- Klarna/Kosma: https://docs.openbanking.klarna.com/ (404) · https://www.kosma.com/ (301 → klarna.com)
- Finexer: https://finexer.com/pricing/
- Moneyhub: https://moneyhub.com/
- Fire.com: https://www.fire.com/legal/business-pricing/ · https://docs.fire.com/docs/webhooks.md · https://www.fire.com/blog/simplifying-payments-for-property-management-at-scale/ · https://www.fire.com/the-fire-api/
