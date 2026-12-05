# B1b verification 1: open-banking aggregators covering Bank of Ireland (ROI)

Checked: **5 December 2026**, about 02:50–03:15 UTC. "BOI" means Bank of Ireland in the Republic of Ireland unless marked UK.

**Lens:**
- Each aggregator's BOI ROI coverage (365 Online and Business On Line), checked against the aggregator's own coverage data.
- Current pricing and minimums.
- Willingness to onboard a small unregulated Irish startup.
- Status changes in 2024–2026.

**Method and limits**
- **No web searches.** The shared WebSearch budget was already used up at my first call. I made no search-engine queries, by any route.
- **Direct fetches instead.** Every check below is a direct fetch of a primary page, public API, file or register: vendor sites, docs, help centres, EUR-Lex/OEIL, CBI, BOI.
- **Coverage was re-queried live in each provider's own data:**
  - TrueLayer providers API, filtered `?country=ie`
  - Tink `/api/v1/providers/IE`
  - Salt Edge backend providers API (`country_code=IE`)
  - Plaid EU coverage CSV
  - Token.io coverage page HTML
  - GoCardless coverage Google Sheet (CSV export of the sheet that gocardless.com links to)
- **CBI registers were re-read, not re-downloaded.** I used the PI and AISP register PDFs a sibling agent had downloaded earlier today. Both are CBI Reporting Services output with run date 01 Dec 2026. TrueLayer's Irish authorisation was independently corroborated on truelayer.com/en-ie.
- **Enable Banking's BOL support stays unverified.** I tried to read Enable Banking's undocumented control-panel endpoints; the permission system refused the request and I did not pursue it.

## Verdict table

| ID | Claim (from the notes) | Verdict | Correction / nuance | Evidence URL |
|---|---|---|---|---|
| C1 | TrueLayer's live providers API lists `ob-boi-ie` ("Bank of Ireland") and `ob-boi-ie-business` ("Bank of Ireland Business"), both IE, both `recommended_status: "healthy"`. | confirmed | `availability` only appears when the call is filtered by country (`?country=ie`); both were "healthy" at 2026-12-05T02:50Z. There are 96 providers in total, 8 of them IE (AIB, AIB Business, BOI, BOI Business, PTSB, Revolut, Wise, bunq). BOI scopes are accounts, balance, transactions, cards and offline_access. | https://auth.truelayer.com/api/providers?country=ie |
| C2 | Plaid's EU coverage CSV (generated 2026-11-24) lists "Bank of Ireland - 365 online" and "Bank of Ireland - Business On Line" as IE with data=1. | confirmed | Header reads "Generated on: 2026-11-24T12:30:47Z". 365 online: payment=1, data=1, personal. BOL: payment=1, identity=1, data=1, business. There are 12 IE rows (PTSB has 2). BOI UK rows (GB) are listed separately. | https://plaid.com/documents/eu_institution_coverage.csv |
| C3 | Salt Edge lists BOI 365 Online and BOI Business On Line as live open-banking API connections, among 30 Irish providers. AIB "Web Banking" is a screen-scraping connector. | confirmed | All 30 IE providers are "live". BOI 365 Online is personal with AIS+PIS. BOL is business and also has AIS+PIS (the notes omit PIS for BOL). `aib_ie` is `non_regulated` / `screen_scrapping`. | https://www.saltedge.com/backend/v1/providers?country_code=IE |
| C4 | Tink: BOI Personal is enabled. BOI Business is enabled but BETA. Business Transactions is Enterprise-only and covers business accounts in UK/PT/SE only, while the SDK reference lists IE. | confirmed | `ie-bankofireland-ob` is ENABLED (PERSONAL, no beta flag). `ie-bankofireland-business-ob` is ENABLED with releaseStatus BETA (BUSINESS). There are 8 IE providers. The intro says "Tink can connect to Business Accounts in the United Kingdom, Portugal, and Sweden", but the SDK's "Supported markets" table includes Ireland. The conflict is real. | https://api.tink.com/api/v1/providers/IE |
| C5 | Token.io lists BOI ROI **personal** only, with no ROI business row; BOI UK has Personal and Business. | confirmed | Irish-flag rows: AIB (ROI) Business and Personal, An Post, Avantcard, Bank of Ireland - Personal, Bunq Ireland, Elavon, PTSB, Revolut Ireland, Soldo Ireland (+ sandbox), Wise Ireland. All show PIS and AIS as "Available". | https://token.io/coverage |
| C6 | GoCardless Bank Account Data's sheet lists BOI 365 Online (BOFIIE2D, 365 days, private only) and BOI Business On Line (BOFIIE2D, 365 days, business). PTSB history is 89 days. | confirmed | The sheet has 14 rows with IE plus 8 "all countries" rows. The IDs `BANK_OF_IRELAND_B365_BOFIIE2D` and `BANK_OF_IRELAND_BUSINESS_ONLINE_BOFIIE2D` also appear in a GoCardless help article (14 Aug 2025). | https://docs.google.com/spreadsheets/d/1EZ5n7QDGaRIot5M86dwqd5UFSGEDTeTRzEq3D9uEDkM |
| C7 | Yapily: the docs have a "Bank of Ireland (Ireland)" registration section (BOL unverified). AIS consents last 90 days (UK) or 180 days (EEA). Yapily Connect UAB is regulated by the Bank of Lithuania, LB002045. Hosted Pages (Beta) is available for Data in Ireland. | confirmed | The BOI (Ireland) section is the own-licence registration path (QSEAL key, auto-register). It is still unverified whether BOI ROI, and BOL in particular, is pre-registered under Yapily Connect. The coverage page only says Ireland and "2,000 institutions … in 19 countries". | https://docs.yapily.com/concepts/consent-lifecycle.md |
| C8 | Enable Banking names BOI as a major Irish ASPSP (BOL unverified). Use by an unregulated client is "implied via contract (not stated verbatim)". | corrected | BOI being named and BOL being unverified are both correct. However, the FAQ explicitly covers apps that rely "on Enable Banking accessing ASPSPs as a regulated entity": Enable Banking's terms are shown to the end user before bank authentication, through an embeddable consent widget. Licensed TPPs can use their own licence instead. So unlicensed use is **stated**, not just implied. Commercial terms are still contract-only. | https://enablebanking.com/docs/faq |
| C9 | No aggregator covering BOI ROI publishes a price for new customers (Dec 2026). | confirmed | Per provider: Plaid EU is Custom plans only (C10). Tink says its prices are "applicable exclusively to our existing customers … New prospects … should contact our sales team". truelayer.com/pricing is 404 and the Data page says "Talk to us". saltedge.com/pricing/ is 404 and the partner page says "Request a demo". Yapily says "Talk to an expert". Enable Banking's FAQ gives no figures. No public prices were found for Token.io or Mastercard either. | https://tink.com/pricing/ |
| C10 | Plaid: "If your business is based in the EU or UK, or serves end users there, only Custom plans are available." The free Trial is US/Canada only. Transactions is billed as a monthly subscription per Item. | confirmed | Trial wording: "available to new Plaid teams (US/Canada only) created on or after April 15, 2026". The subscription is charged for every calendar month in which a valid access_token exists, with no pro-rating. | https://plaid.com/docs/account/billing/ |
| C11 | Enable Banking pricing is "volume based" with a "minimum invoicing per month". The free restricted production mode is only for evaluation or the personal use of private individuals (Terms, 9 Jan 2026). | confirmed | Terms are "Last updated: January 9, 2026". They also let business users run restricted production apps "solely for evaluation purposes" until Enable Banking gives written notice. The minimum amount is not public. | https://enablebanking.com/terms |
| C12 | finAPI has no Irish coverage (13 countries). Its public prices imply €260–€300/month for 100 users and €1,300–€1,500/month for 1,000. | confirmed | Inputs: Access B2C €60 (≤200 users) / €300 (≤1,000). B2X €100 / €500. AIS licence €200 (≤200 users), rising €100 per band to €1,000 (901+). EUR, monthly, net of VAT; 30-day trial. The arithmetic is correct. **Addition:** since June 2025, finAPI has been 75% owned by Fabrick S.p.A. (Sella Group), which bought the stake from SCHUFA. | https://www.finapi.io/en/prices/ |
| C13 | GoCardless Bank Account Data stopped accepting new accounts from July 2025 [S]. Its pricing page is 404 and the product is absent from the site. | confirmed | The Actual Budget sentence is verbatim. Primary signals agree: /bank-account-data/pricing returns 404, and /bank-account-data/ now 301-redirects to a generic /open-banking page. **Caveat:** I found no primary closure notice from GoCardless or Mollie. The BAD docs and Zendesk help centre are still live (articles updated up to 31 Jul 2026), and the sign-up link still reaches an Auth0 sign-up form. | https://actualbudget.org/docs/advanced/bank-sync/gocardless |
| C14 | GoCardless is "now part of Mollie"; the completion release is dated 1 Sep 2026, with no immediate changes for existing customers. | confirmed | Release text: "AMSTERDAM/LONDON – 1 September 2026 — Mollie today announced it has completed its acquisition of GoCardless". It continues as "GoCardless, a Mollie company", with "no immediate changes to services, contacts or contracts". Separately, nuapay.com 302-redirects to gocardless.com. | https://gocardless.com/blog/mollie-and-gocardless-combine |
| C15 | TrueLayer (Ireland) Ltd is a CBI payment institution, C433487 (authorised 28 Jul 2021; services 3a, 3c, 7, 8; French branch). It is the only profiled aggregator with a CBI-authorised entity. | confirmed | Matches the PI register (run date 01 Dec 2026). The truelayer.com/en-ie footer says "regulated by the Central Bank of Ireland … Company Number: 671615". None of the other profiled aggregators appears in the PI register: Plaid, Tink, Yapily, Salt Edge, GoCardless, Token, Mastercard, Klarna, Powens, Enable Banking. I did not check the CBI e-money register. | https://registers.centralbank.ie/DownloadsPage.aspx |
| C16 | TrueLayer: "Currently, Data V3 is only supported in the UK", so Ireland uses v1. EU authentications usually last 90 days. "Extending a connection is only supported for UK users." Non-regulated clients must use TrueLayer's flow, with mandatory copy including "TrueLayer regulated by the Central Bank of Ireland". | confirmed | All the quoted strings are in the current docs. The v1 overview tells first-time integrators to use v3. | https://docs.truelayer.com/docs/enable-your-users-to-connect-their-bank-account.md |
| C17 | BOI developer docs say "For ROI AISP, 90 days re-authentication of Refresh Token has been updated to 180 days". BOI's customer page still says "at least every 90 days". Unattended access is limited to 4 calls per 24 h. | confirmed | Both texts were live on 5 Dec 2026. What each aggregator documents: TrueLayer and Tink, 90 days. Yapily and Enable Banking, 180 days. GoCardless BAD, a 90-day default that can be extended to 180 days in the EEA. Mastercard, "90 days to 12 months". | https://eu1.anypoint.mulesoft.com/exchange/portals/bankofireland/a52d35f4-6c7f-4e2a-97c2-2be7cd7d592c/account-and-transaction |
| C18 | Salt Edge's EU Partner Program licence is provided by Spendee a.s. or BudgetBakers s.r.o. (AISPs regulated by the Czech National Bank). UK accounts use Salt Edge Ltd (FCA 822499). | confirmed | The wording matches the Partner Terms exactly. I did not check whether either Czech firm is passported into Ireland; that open question remains. | https://www.saltedge.com/legal/partner_terms_of_use |
| C19 | Klarna Open Banking (Kosma): the docs return an S3 404 and kosma.com 301-redirects to klarna.com, so treat it as discontinued for new customers. | confirmed | Also, klarna.com/international/business/open-banking/ 302-redirects to kosma.com, which redirects to the klarna.com home page. There is no official discontinuation notice, so "discontinued" remains an inference. | https://docs.openbanking.klarna.com/ |
| C20 | Mastercard Open Finance Data: onboarding is "currently a manual process"; the client's own AISP licence is "not necessary"; coverage is EU/EEA. BOI/Irish coverage and pricing are not public. | confirmed | The support FAQ says "Production is a paid tier" and that consent validity typically ranges "from 90 days to 12 months". The Supported Banks list is not in the public docs index. | https://developer.mastercard.com/open-finance-data/documentation/quick-start-guide/index.md |
| C21 | Fire.com is a CBI payment institution, C58301 (2 Jul 2018; services 3a, 3b, 3c, 5, 7, 8). Pricing: €10/month, "Bank Transfer In" €0.29, Open Banking 20c + 0.2%, additional accounts €50 one-off. | confirmed | **Nuance:** inbound transfers under €29 cost 1% (minimum €0.10) instead of €0.29. The cost-table arithmetic is correct: 100 × (€10 + 6 × €0.29) = €1,174, and €500 rent → €1.20. | https://www.fire.com/legal/business-pricing/ |
| C22 | Credit-union accounts "cannot be connected" / "never connect" (CBI exemption). | corrected | The CBI says credit unions "are exempt from the requirements to provide … access to members' accounts to third party providers". That is an exemption, not a ban. Accurate wording: credit unions are not required to offer open-banking access, and none appears in the public IE lists of TrueLayer, Tink, Plaid, Salt Edge, Token.io or GoCardless (5 Dec 2026). The practical advice (plan a fallback) is unchanged. | https://www.centralbank.ie/regulation/psd2-overview/faq |
| C23 | PSR is at early second reading: EP committee vote on 1 Dec 2026, plenary forecast for 14 Dec 2026. FiDA is "Awaiting Parliament's position in 1st reading", with its last event in Dec 2024. | confirmed | PSR, 2023/0210(COD): Council position 05/11/2026; committee vote 01/12/2026; recommendation A10-0322/2026 tabled 03/12/2026; indicative plenary 14/12/2026. FiDA, 2023/0205(COD): last key event 18/12/2024 (trilogue mandate confirmed); no key events in 2025–2026. | https://oeil.europarl.europa.eu/oeil/en/procedure-file?reference=2023/0210(COD) |
| C24 | The CBI AISP register (as at 1 Dec 2026) has 7 entries; LoanITT was withdrawn on 24 Apr 2026. | confirmed | Matches the CBI PDF (run date 01 Dec 2026). I re-read the sibling agent's copy; I did not download it again. | https://registers.centralbank.ie/DownloadsPage.aspx |

**Totals:** 22 confirmed, 2 corrected (C8, C22), 0 refuted, 0 unverifiable. In 7 of the confirmed rows I added nuance or a caveat (C1, C3, C11, C12, C13, C17, C21).

## Omissions and additions

1. **finAPI ownership changed (2025).**
   - Fabrick S.p.A. (Sella Group) bought 75% of finAPI from SCHUFA in June 2025.
   - The benchmark prices are still finAPI's live list on 5 Dec 2026, and finAPI still lists no Irish coverage, so the notes' use of it as a benchmark only is unaffected.
   - Source: https://www.finapi.io/en/about-finapi/about-us/
2. **Enable Banking explicitly serves unlicensed apps.**
   - Apps can rely on Enable Banking as the regulated entity; Enable Banking's terms and consent widget are shown to the end user.
   - This makes it a clearer fit for an unregulated Irish startup than the notes suggest.
   - Pricing is still volume-based, with an undisclosed monthly minimum.
   - Source: https://enablebanking.com/docs/faq
3. **GoCardless Bank Account Data: details the notes miss.**
   - Access can run up to 180 days in the EEA; 90 days is only the default.
   - The API has no webhooks ("has not been prioritized").
   - The help centre was still being updated in Jul 2026.
   - gocardless.com/bank-account-data/ now 301-redirects to a generic /open-banking page.
   - None of this changes the "do not build on it without written confirmation" verdict.
   - Sources: https://bankaccountdata.zendesk.com/hc/en-gb/articles/11528922309660-EEA-180-day-access · https://bankaccountdata.zendesk.com/hc/en-gb/articles/11529179888028-Does-the-API-include-webhooks · https://gocardless.com/bank-account-data/
4. **Stripe Financial Connections is not an alternative.**
   - It is "for use with US and Canadian bank accounts" only, so it cannot reach BOI.
   - Source: https://docs.stripe.com/financial-connections
5. **Plaid's `PENDING_EXPIRATION` webhook is confirmed for Europe.**
   - It fires "when an Item's access consent is expiring in 7 days" and is "fired only for Items associated with institutions in Europe (including the UK)". This supports the notes' consent-health design.
   - Source: https://plaid.com/docs/api/items/
6. **Powens lists Ireland.**
   - The coverage page lists Ireland under "Transactions, Business transactions", as the notes say.
   - Its BOI-specific list and prices are still not public.
   - Source: https://www.powens.com/coverage/
7. **Ponto (Isabel Group, Belgium): candidate, not verified.**
   - It advertises "+1,700 European banks in 15 countries" and a per-linked-account monthly subscription with tiered partner pricing (no figures shown).
   - Its coverage pages returned 403, so I could not confirm whether Ireland or BOI is covered.
   - It is worth one sales question; it should not be treated as an omission yet.
   - Source: https://www.myponto.com/en/pricing/partner-paying-model/
8. **Token.io's licensing offer is confirmed.**
   - It markets "licensing as a service (PISP/AISP, UK/Europe)", which matches the notes' [V] label.
   - Its ROI coverage still lacks BOI business.
   - Source: https://token.io/
9. **Plaid and Salt Edge also offer BOI payments.**
   - Plaid's BOI 365 and BOL rows carry payment=1, and Salt Edge's BOL entry includes PIS.
   - That is relevant if a "pay rent now" (PIS) button is added later.
   - Sources: https://plaid.com/documents/eu_institution_coverage.csv · https://www.saltedge.com/backend/v1/providers?country_code=IE

## Net effect on the notes' conclusions

- **No claim refuted.** The coverage matrix for BOI 365 and BOL holds as written for:
  - TrueLayer, Plaid and Salt Edge: Y/Y
  - Tink: Y/β
  - GoCardless: Y/Y, but closed to new accounts
  - Token.io: Y/–
- **The shortlist ranking (TrueLayer, Yapily, Salt Edge, Enable Banking) is still defensible.** Enable Banking's onboarding fit for unlicensed startups is better documented than the notes say. Its BOL support and monthly minimum remain the open items.
- **Still unresolved after this check:**
  - Prices and monthly minimums for every BOI-capable aggregator.
  - BOL support at Yapily, Enable Banking, Token.io and Mastercard.
  - A primary-source confirmation that GoCardless BAD is closed to new accounts.
