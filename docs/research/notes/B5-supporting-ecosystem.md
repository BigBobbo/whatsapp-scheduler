# B5 — Supporting building blocks: e-sign, ID/referencing, inventory, maintenance, utilities, documents

Research dimension for an Irish SaaS for landlords who let rooms in houses to third-level students (joint or per-room leases, Sept–May or one-semester terms).
Checked: **5 December 2026**. All prices are as shown on the cited page on that date unless stated otherwise.

**Evidence tags used throughout**
- **[F]** = confirmed on a primary source (official body, statute, or the vendor's own pricing/help/docs page) fetched this session.
- **[V]** = vendor marketing claim (vendor's own words, not independently checked).
- **[S]** = secondary source (third-party blog/aggregator/press), not confirmed on a primary page.
- **[I]** = my own inference or calculation.
- **[U]** = background knowledge or not verifiable this session; treat as unverified.

**Method and limits.** Web search plus direct fetches of vendor pricing pages, help centres, GitHub READMEs, and official Irish sources (rtb.ie, dataprotection.ie, centralcreditregister.ie, revenue.ie, revisedacts.lawreform.ie, cru.ie, esbnetworks.ie, safeelectric.ie). The shared web-search budget ran out partway through. After that, facts were checked only by fetching known URLs directly. Some sites blocked automated fetches: citizensinformation.ie, irishstatutebook.ie, signable.co.uk, adobe.com, revolut.com, tradesmen.ie, nolettinggo.co.uk, hammock.app (rate-limited), and rgii.ie (503). Items that depend on those sites are marked [U] or listed under Open questions.

---

## 1. Summary

1. **E-signing student tenancy agreements is standard practice in Ireland, and the regulator's own template now provides for it. One legal nuance remains.**
   - The RTB's *Residential Tenancy Agreement template* (V5, 1 March 2026) includes clause 45: "The Landlord and the Tenant agree that this Agreement and any amendments to it may be entered into and signed electronically". If either party does not agree, the template says to print it, cross out clause 45 and use wet ink [F].
   - However, s.10(1)(b) of the Electronic Commerce Act 2000 carves out "the law governing the manner in which an interest in real property (including a leasehold interest) may be created…". The carve-out does not cover *contracts* for such interests. S.I. 55/2022 extended e-signature validity to *registered* land [F].
   - DocuSign's Ireland legality guide still lists documents that create leasehold interests as needing a handwritten signature "unless and until Tailte Éireann" determines otherwise [F, vendor legal guide].
   - **Founder action:** get an Irish solicitor's one-page opinion before launch. Ship SES with explicit e-sign consent, a full audit trail, and a wet-ink fallback [I].
2. **Embedded e-signing APIs: BoldSign and DocuSeal are the best-value options for a seasonal, Irish-hosted portal. DocuSign and Dropbox Sign are expensive for embedding.**
   - **BoldSign:** US$30/month includes 40 envelopes, then US$0.75 per envelope. Embedded signing is included. EU hosting is available [F].
   - **DocuSeal:** US$0.20 per completed document via API or embedding, plus one Pro seat at US$20 per user per month. Its EU cloud is on AWS in Dublin [F]. It is also AGPL open source, so it can be self-hosted.
   - **DocuSign:** on the current developer price list, embedded signing appears **only in the custom "Enhanced" plan (5-user minimum)**. Starter costs US$50/month, Intermediate US$300/month and Advanced US$480/month, and none of them includes embedded signing [F].
   - **Dropbox Sign:** embedded signing needs the Standard API plan (from US$250/month billed yearly). EU data residency is only on API Premium, which is quote-only [F].
3. **ID verification: Stripe Identity is now available to Irish businesses** (self-serve public beta) at **€1.25 per successful document + selfie check**, with the first 50 free and no monthly minimum [F]. Veriff, Sumsub and iDenfy have monthly minimums of US$49, US$149 and US$135 [F/S]. Didit is the cheapest at US$0.33 per check, but that is a vendor claim [V].
4. **Irish GDPR limits are strict and specific.** DPC guidance (July 2019) says three things [F]:
   - ID, references and financial data should be collected only from the preferred tenant after an offer is made, not at viewing or application stage.
   - The tenant's PPSN should be collected only after acceptance, and only to register the tenancy with the RTB.
   - Landlord and employer references should not be kept once the tenancy has been taken up.

   The RTB says tenant PPSN and date of birth are *not required* for registration, only "highly recommended" [F]. A 2023 DPC case study found that asking for ID, proof of address, references, 2 months of bank statements and a PPSN at application stage was excessive [F].
5. **No landlord-accessible consumer credit referencing exists in Ireland.**
   - The Central Credit Register releases information only to a lender or to the borrower. Borrowers get their own report free. Third parties acting for a borrower, with consent, pay €12.70 per request [F].
   - The RTB publicly states that "Landlords may use RTB dispute records to screen potential tenants", and its dispute outcomes are searchable [F].
   - Guarantor services exist (Housing Hand says it covers Ireland), but Irish pricing is not published [F/V].
   - **This is a product gap** [I].
6. **Inventory and check-in reports are what win RTB deposit disputes.**
   - The RTB template recommends a joint inspection at the start and shortly before the end, using the RTB inventory and condition report. It recommends photographs exchanged electronically and every page signed [F].
   - The RTB *Guide to evidence* lists the start and end inventory, photographs, invoices, and emails, letters and texts as deposit-dispute evidence. Audio or video can only be shown if notified in advance [F].
   - Mature tools are UK-built: InventoryBase from £35/month with an API, Imfuna Let from £35/month, Inventory Hive £30/month for 50 properties, and Property Inspect from US$49/month with an "US & Ireland" data-residency option [F/V].
   - None is Irish- or RTB-specific. **Build a light RTB-aligned module, or integrate the InventoryBase API** [I].
7. **Maintenance SaaS (Fixflo, Arthur, Plentific) is UK-centric and over-sized for small Irish student landlords.**
   - Fixflo has a 50-property minimum plus a £75/month software fee [F].
   - Arthur Online prices in GBP from £82.50/month, its apps are on UK stores, and its site does not mention Ireland [F].
   - A built-in ticketing flow (photos, status, contractor assignment) is better. It could link to Safe Electric's CRU-sponsored register of Registered Electrical Contractors [F].
8. **Utilities in Irish student houses are usually extra to rent and shared between housemates.**
   - University of Limerick: students "are responsible for associated bills which are shared with other housemates" (electricity, heating oil, weekly refuse, TV licence) [F].
   - The RTB template has a tick-box utilities clause (electricity, gas/oil, internet, refuse) plus a free-text "arrangement" box, e.g. "each Tenant pays a portion of the bill or an equal share" [F].
   - Landlords must give a rent book, receipt or statement covering "rent and any other payments … (e.g. for utilities)" [F].
9. **Prepay electricity rules and offers relevant to shared houses:**
   - CRU rules: a tenant does **not** need landlord permission to go on Smart Pay-As-You-Go, but legacy prepayment meter installs need an auditable record of landlord permission. Suppliers must offer balance and disconnection alerts to **only one** extra household member [F].
   - PrepayPower runs a landlord ("Property Professionals") programme. It covers vacant-period credit mode with a monthly invoice to the landlord and a change-of-tenancy hand-over [F].
   - Anyone with the PrepayPower account number can make a once-off top-up, with no login [F].
   - Prepay costs extra and ties customers in: PrepayPower charges 45.04c/day, Pinergy 41c/day plus VAT, and both have **12-month contracts**. That mismatches 9-month leases [F].
10. **Smart-meter data is not available to third parties in practice.**
    - ESB Networks lets the account holder download an HDF (Harmonised Downloadable File) with up to 2 years of interval data. Access requires the name and mobile number to match the supplier's records [F].
    - No third-party or consent API was found on ESB Networks pages [F, absence noted]. Status of any CRU data-access code is an open question.
11. **Bill-splitting:**
    - The Splitwise API is explicitly **not for commercial use** without a commercial licence [F].
    - Tricount (bunq) is "Free. No ads. No limits." [V].
    - The UK has bills-included student services (Split the Bills, UniHomes). **No Irish equivalent was found**, which is an opportunity [F/I].
12. **Documents and receipts carry Irish-specific value.**
    - From 1 March 2026, landlords must serve a rent-setting notice on the tenant and the RTB at commencement, citing 3 comparables from the RTB register [F].
    - The Rent Tax Credit is available for 2022–2028 at €1,000 per person per year. Parents can claim for a student child under 23 at course start, including digs. Claimants are asked for the tenancy's RTB number "where applicable" [F].
    - An **annual per-tenant rent statement carrying the RTB number** is a cheap, high-value feature [I].

---

## 2. E-signature

### 2.1 Irish legal position (what the app must respect)

| Point | Evidence |
|---|---|
| eIDAS applies directly; supplemented by Electronic Commerce Act 2000 (ECA). SES "shall not be denied legal effect" (Art 25(1) eIDAS); only QES equals handwriting (Art 25(2)). | DocuSign Ireland legality guide [F, vendor legal page] https://www.docusign.com/products/electronic-signature/legality/ireland |
| ECA s.10(1)(b): ss.12–23 are "without prejudice to" the law on the manner in which an interest in real property, *including a leasehold interest*, is created/acquired/disposed of/registered — **excluding contracts** for such interests. | Revised Act (Law Reform Commission) [F] https://revisedacts.lawreform.ie/eli/2000/act/27/section/10/revised/en/html |
| S.I. 55/2022 (made 9 Feb 2022) applies ss.12–23 to *registered* land; unregistered land "for the time being" remains outside. Practitioners (Maples 2024 note) say "no change in practice". | Search summaries of SI text and Maples/Chambers [S]; LRC editorial note confirms SI exists [F]. |
| DocuSign guide: documents creating leasehold interests = "Handwritten … this requirement applies with respect to registered land unless and until Tailte Eireann … issues a determination that such documents can be signed electronically". It also lists "consumer agreements" as SES-appropriate. | [F, vendor legal guide] same DocuSign URL |
| CMS expert guide (dated 8 Feb 2021, i.e. **pre-S.I. 55/2022**) lists "Leases and sub-leases" among documents that cannot be e-signed and take legal effect. | [S/F dated] https://cms.law/en/int/expert-guides/cms-expert-guide-to-e-signatures-in-real-estate-documents/ireland |
| ECA requires the counterparty's **consent** to e-signature; best practice is an express clause. | Law Society Gazette "Sign o' the times", 9 Sept 2020 [F] https://lawsociety.ie/gazette/in-depth/e-signatures ; CMS guide [S] |
| **RTB template (V5 01.03.26) clause 45** expressly provides for electronic signing; note says if the parties do not agree, print, cross out clause 45, wet-ink sign. The template applies to new private tenancies from 1 March 2026; it excludes Student Specific Accommodation (PBSA by "relevant providers"), so it **does** fit private houses let to students. | [F] https://rtb.ie/wp-content/uploads/2026/03/Sample-Private-Residential-Tenancy-Agreement_Updated-March-2026.pdf |
| PSRA (regulator of letting agents) guidance (Oct 2022): e-signatures approved for PSRA documents; system must be secure/encrypted and tamper-evident; "full audit trail" incl. "device type, IP address, dates, times, emails"; two-factor recommended; "Simply using a scanned electronic signature where no authentication or auditable system exists is not permissible." | [F] https://www.psr.ie/wp-content/uploads/2022/10/Use-of-Electronic-Signatures-1022.pdf |
| Precedent: Daft.ie launched digital tenancy agreements with Swiftcourt on 30 Jan 2018 (free to Daft users). The Daft page now returns 404 (5 Dec 2026). Swiftcourt's Irish tenancy agreement costs **€6** per contract, is e-signed and stored tamper-evident. | Swiftcourt announcement [S]; https://swiftcourt.com/en/contracts/residential-tenancy-agreement [F]; https://www.daft.ie/digital-tenancy (404) [F] |

**Practical reading for the founder [I]:**
- Student lets are short tenancies, usually under 1 year. They are not deeds and are not registered, and the RTA 2004 protections attach whether or not there is a written lease [U].
- The RTB's own 2026 template invites e-signature. So **SES with consent, a strong audit trail (PSRA-style) and a wet-ink fallback** is the defensible baseline.
- AES/QES is not needed for tenancy agreements. Guarantor agreements must be "in writing and signed" (Statute of Frauds, background [U]); SES with consent should satisfy this, but include it in the solicitor's opinion.
- Do not market e-signed leases as deeds.

### 2.2 E-signature API comparison (embedded signing, EU fit)

Prices are as displayed on 5 Dec 2026. "$" pages without a currency code are probably USD.

| Vendor | API / embedded pricing | Embedded signing? | eIDAS levels | EU data residency | Audit trail / notes | Irish fit verdict |
|---|---|---|---|---|---|---|
| **DocuSign** (developer plans) | Starter **$50/mo** ($600/yr), "starting amount of 40 envelopes/month"; Intermediate **$300/mo** ($3,600/yr), 100/mo; Advanced **$480/mo** ($5,760/yr); Enhanced = contact sales, **5-user minimum** [F] | **Only Enhanced** ("Embedded signing: Does Not Include" for Starter/Intermediate/Advanced; embedded *sending* included in all) [F] | SES standard; AES/QES add-ons exist [U] | Europe region offered; account region fixed at provisioning; "Transaction Data" (names, emails, audit metadata) may be hashed and copied to other regions; page updated 14 Apr 2026 [F] | "Real-time audit trail" in all plans; bulk send only Advanced+; SMS & phone authentication not on Starter/Intermediate [F] | **Poor value for a tenant portal.** Use only if a customer demands DocuSign. Remote (email) signing on Intermediate is possible but clunky. |
| **Dropbox Sign** API | Essentials "starting at 50 signature requests/mo", **$75/mo billed yearly ($900/yr)**; Standard "starting at 100/mo", **$250/mo billed yearly ($3,000/yr)**; Premium = custom. Slider prices are JavaScript-driven, so confirm at checkout. [F] | Essentials = non-embedded only; **Standard = embedded signing/requesting**; Premium = embedded templates (help page updated 4 Dec 2025) [F] | "Electronic ID (eID) … QES" feature listed (tier not clear) [F] | EU storage region available **only on UI Premium / API Premium**; "a temporary copy of the document is moved to our US servers where processing is performed" (updated 11 Nov 2026) [F] | Test mode free [F] | **Medium-poor.** Embedded flows cost $3k/yr+, and EU residency is quote-only. |
| **BoldSign** (Syncfusion) | "Starts at **$30/mo**, includes **40 envelopes**", then **$0.75/envelope**; e.g. 500/mo = $375 [F] | **Yes**: embedded requesting, signing, templates, custom fields, branding; ID verification listed [F] | "eIDAS SES"; "QES-compliant signatures" section on security page [V] | Hosted on GCP and Azure in "US East, EU, Canada and Australia" [F] | Free sandbox (watermark, deleted after 14 days) [F] | **Strong fit.** Pay-per-envelope suits seasonal (May–Sept) peaks, and there is an EU region. |
| **Yousign** (becoming **Youtrust**) | Plus **€104/mo or €1,248/yr**; Pro **€129/mo or €1,548/yr**; each "500 simple eSignatures/year"; overage **€2.00** per signature; Scale custom. FAQ says API plans are billed yearly. Excl. VAT [F] | Yes, iFramed signature flow on Plus/Pro [F] | SES, AES and QES listed for all tiers, priced as add-ons [F] | French/EU vendor [U]; hosting not stated on pricing page | Verify (ID) add-on from Plus [F]. Rebrand announced Nov 2025; website migration mid-July 2026; app migration "by 2027"; Yousign name kept for the e-sign product [S/F] | **Good if AES/QES is ever needed**, e.g. guarantors abroad. Pricey per signature for SES volume. Brand transition in 2026–27. |
| **Zoho Sign** API | Credits only: **5 credits per API envelope**; minimum purchase 500 credits; credits don't expire; no subscription fee; per-credit price rendered by JavaScript, so **not visible** [F] | Embedded signing listed for API plan [F] | "Trust services" consume extra credits; levels not stated [F] | Zoho EU data centre exists [U] | SMS delivery consumes credits [F] | **Possible.** Need a quote for the credit price. |
| **PandaDoc** API | Free (5 docs/mo; page also says "first 60 documents free", which conflicts); **API Developer $40/mo, 40 docs/mo**; Enterprise custom [F] | Embedded signing exists as a product; not listed per plan [F] | "eIDAS compliance" claimed [V] | Not stated [F] | Document generation strength [V] | **Possible.** Cheap entry, but unclear EU residency. |
| **signNow** (airSlate) | Official page not retrievable. Third-party claims: API from ~$84–$146/mo; AWS Marketplace "API Starter 500 invites/year $1,000" [S] | Reportedly yes [S] | ? | ? | — | **Unverified.** Do not shortlist without a quote. |
| **Signable** (UK) | Site blocked. Capterra: API on "Small Business £31/mo"; PAYG ~£1.60/envelope [S] | ? | UK/EU SES [U] | UK [U] | — | **Unverified.** UK-centric. |
| **Adobe Acrobat Sign** | Not retrievable (adobe.com blocked). API/embedding is enterprise-quoted [U] | Enterprise [U] | AES/QES via TSPs [U] | EU data centres [U] | — | **Overkill** for an SMB SaaS. |
| **Skribble** (Swiss) | Starter €0/user + per signature: SES €1, AES €3, QES €5; Team €23/user/mo (unlimited SES, 72 AES/QES per user/yr); **Pro €36/user/mo incl. API**; Scale on request; excl. VAT; undated page [F] | API on Pro/Scale [F] | **SES/AES/QES** [F]; QES ID: one-time €22.50, valid up to 5 years [F] | "Hosted in Switzerland … does not process data in the US" [V] | — | **Niche.** Best-in-class AES/QES, not needed for leases. |
| **Documenso** (open source) | Free 5 docs/mo; Individual $25/mo ($300/yr); **Teams $40/mo ($480/yr, 5 users, embedded signing)**; **Platform $250/mo ($3,000/yr: unlimited API, embedded + white-label)**; Enterprise custom (page dated 4 Nov 2026) [F] | Teams and Platform [F] | **SES "Compliant"; AES "Planned (H2 2026)"; QES "Planned (H2 2026)"** per compliance page (still "planned" on 5 Dec 2026) [F] | EU hosting claimed in former docs page, now 410 Gone [S]; not confirmed on current pages | **AGPL-3.0**; Docker/K8s self-host [F] | **Good.** Self-host in EU or use Platform; check that the Teams licence allows multi-tenant embedding. |
| **DocuSeal** (open source) | Cloud Pro **$20/user/mo**; **API & embedding: $0.20 per document signed** (one submission with multiple signers = 1 document); sandbox free; on-prem Pro $240/user/yr; open-source free [F] | Yes (embedded signing form, form builder; React/Vue/Angular/JS) [F] | No eIDAS AES/QES mentioned [F] | **docuseal.eu "hosted on AWS in the EU (Dublin, Ireland)"** [F] | AGPLv3 + s.7(b) additional terms [F] | **Strong fit.** Cheapest per joint lease, and the EU cloud is in Dublin. |
| **OpenSign** (open source) | Pricing page not rendered; README: free cloud "unlimited documents" [V] | API yes; embedding unclear [F] | None mentioned [F] | Self-host anywhere [F] | AGPL-3.0 [F] | **Fallback** for self-hosting. |

**Cost model [I].** Envelopes are seasonal: roughly 70% are sent in May–Sept.
- Scenario A: 50 landlords × 4 houses, joint lease plus inventory sign-off, about 450 envelopes/yr.
- Scenario B: about 3,000 envelopes/yr, with many per-room leases.

| Vendor | Scenario A | Scenario B | Notes |
|---|---|---|---|
| BoldSign | ≈ $450/yr | ≈ $2,250/yr | $30 × 12 base plus $0.75 overage in peak months |
| DocuSeal | ≈ $330/yr | ≈ $840/yr | $0.20/document plus one Pro seat |
| Dropbox Sign Standard | $3,000/yr | Higher tier needed | 100/month allowance |
| Yousign Plus | ≈ €1,248/yr | ≈ €6,250/yr | €2 overage per signature |
| DocuSign | Quote only | Quote only | Embedded signing needs Enhanced |

**Joint leases favour per-document pricing (DocuSeal) over per-signer or per-envelope caps** [I].

---

## 3. Tenant ID verification and referencing

### 3.1 Irish rules that constrain the feature

| Rule | Evidence |
|---|---|
| DPC guidance "Requesting Personal Data from Prospective Tenants" (last updated July 2019). Collect minimum data. Extensive collection of "financial statements, utility bills, references, PPSNs, etc." from many interested parties at viewing or advert stage is hard to justify. Collect such data only once a preferred tenant is offered (offer usually conditional on references and ability to pay). | [F] https://www.dataprotection.ie/sites/default/files/uploads/2019-07/190710%20Requesting%20Personal%20Data%20from%20Prospective%20Tenants.pdf |
| Same guidance: collecting tenant PPSN "so that the landlord can register the tenancy with the RTB" uses legal basis Art 6(1)(c). References from previous landlords or employers "should not be retained once the tenant has taken up the offer". Store PPSNs and bank details securely. | [F] same |
| DPC case study (General Accountability, 2023): a letting agent collected ID copies, proof of address, employment and landlord references, two months of bank statements and a PPSN at application stage. Found contrary to Art 5(1)(c) (data minimisation). | [F] https://dataprotection.ie/en/dpc-guidance/case-studies/general-accountability/complaint-excessive-personal-data-requested-letting-agent |
| RTB registration: landlord PPSN + DOB required (private landlords). Tenants: name, DOB and contact details for all tenants 18+; PPSN "if you have it". "While it's not required, providing your tenants' PPSN or date of birth is highly recommended" (the page is internally inconsistent on DOB). Register within 30 days; re-register every year on the anniversary. | [F] https://rtb.ie/register-tenancies/register-a-tenancy/how-to-register/ |
| Biometric face-matching = special-category data (GDPR Art 9). A DPIA and an explicit-consent or other Art 9 basis are likely needed. | [I] (general GDPR; not Irish-specific guidance found) |

**Design consequence [I]:** run IDV and referencing only for the selected applicant, after the offer. Make PPSN an optional field used only for RTB registration, with masked storage and deletion at tenancy end plus the legal retention period. Auto-delete references when the tenancy starts.

### 3.2 IDV vendors

| Vendor | Price (date checked 5 Dec 2026) | Minimum | Ireland availability | Notes | Irish fit verdict |
|---|---|---|---|---|---|
| **Stripe Identity** | **€1.25 per successful verification** (document + selfie) on the IE page; first 50 free; custom pricing above 2,000/mo [F] | None | Ireland listed; Irish businesses are in **"self-serve public beta"** (general availability only GB/JP/US) [F] | Unsupported uses include US-FCRA housing eligibility (applies only to US-FCRA-covered activity), minors under 16, and resale [F] | **Best default.** No minimum, simple, and pairs with Stripe if used for deposits. Note the beta status. |
| **Veriff** | Essential **$0.80** / Plus **$1.39** / Premium **$1.89** per verification; AML add-on +$0.64; ongoing monitoring +$0.09 [F] | **$49 / $99 / $209 per month** [F] | EU vendor (Estonia) [U] | 15-day trial with 50 live checks; data retention 3–6 months (+$0.30 for 2 years) [F] | Good. The monthly minimum hurts off-season. |
| **Sumsub** | Basic **$1.35**; Compliance **$1.85** (AML, address) [F] | **$149 / $299 per month** [F] | Global [U] | — | Over-specified (AML-grade). |
| **iDenfy** | Basic ~$1.35 (min $135/mo); Premium ~$1.30 (min $325/mo) per iDenfy billing docs, via search summary [S] | Yes [S] | EU (Lithuania) [U] | Pricing page blocked (403) | OK, but has a minimum. |
| **Didit** | Full KYC **$0.33** per finished session; ID-only $0.15, liveness $0.10, face match $0.05, proof of address $0.20; Free plan **$10 credit/month** (≈30 checks) **effective 1 Nov 2026**; Growth $99/mo, Scale $299/mo [F, vendor page] | None [V] | Global [V] | Its free tier changed in Nov 2026 (previously described as 500 free/month) [S] | Cheapest. Vet maturity, GDPR terms and where data is processed. |
| **Onfido (Entrust IDV)** | **Not public** (quote) [S] | — | Global [U] | Enterprise sales | Not for an MVP. |
| **Yoti** | Mixed: component prices £0.10–£0.30 seen on Yoti pages; UK G-Cloud doc (Jan 2026) lists £1.80 per liveness check plus set-up and minimums [S] | ? | UK-centred; reusable Digital ID app [U] | — | Unverified for Ireland. |
| **EU Digital Identity Wallet** (future) | — | — | Commission: Member States must provide EUDI Wallets "by the end of 2026"; banks and others obliged to accept (page updated 24 Nov 2026) [F] https://digital-strategy.ec.europa.eu/en/policies/eudi-regulation | Ireland's wallet status not checked [U] | **Watch for 2027.** It could replace paid IDV for EU students. |

**IDV cost sketch [I]:** 1,000 tenant checks per year, peaking over 4 months.

| Vendor | Approx. annual cost |
|---|---|
| Stripe | ≈ €1,190 |
| Veriff Essential | ≈ $1,190 (minimums paid in idle months) |
| Sumsub Basic | ≈ $2,540 |
| Didit | ≈ $210–330 |

### 3.3 Credit checks and referencing in Ireland

| Option | What is allowed / available | Evidence | Verdict |
|---|---|---|---|
| **Central Credit Register (CCR, Central Bank)** | Information "released only when a lender or the borrower to whom the information relates requests access". Individuals get their own report **free** (online; PPSN needed). "Third parties, who are requesting a credit report on behalf of a borrower and with the consent of the borrower … are charged **€12.70** per credit report request." | [F] https://www.centralcreditregister.ie/borrower-area/help-and-faq/ | Landlords cannot query it directly. A tenant *could* volunteer a report, but the DPC's minimisation principle makes asking for one risky [I]. |
| Credit Reporting Act 2013 | s.16 limits lenders' (credit information providers') use to credit purposes; s.29 makes misuse an offence. Revised Act updated to 1 Aug 2026. | [F] https://revisedacts.lawreform.ie/eli/2013/act/45/revised/en/pdf?annotations=false | No landlord channel. No explicit statutory ban on asking a tenant for their own report was found [F, absence]. |
| **RTB dispute outcomes** | Searchable Determination Orders and outcomes. "**Landlords may use RTB dispute records to screen potential tenants.**" | [F] https://rtb.ie/disputes/dispute-outcomes-and-orders/ | Free and official. The app can deep-link to it (manual search). |
| Court judgments | Registered judgments published in Stubbs Gazette and commercial databases; courts.ie judgments are free but not a debtor index | [S] | Paid, and of marginal value for students. |
| Landlord / employer references | Allowed after offer (legitimate interests); delete after tenancy starts (DPC) | [F] DPC guidance | Build a reference-request form (email/WhatsApp link) with auto-deletion. |
| Irish tenant-referencing product | **None identified** (broad search found agent-run checks only) | [S/I] | **Gap.** Most student tenants have no credit history anyway [I]. |

### 3.4 Guarantors

| Option | Facts | Verdict |
|---|---|---|
| **Housing Hand** | Irish help page (updated 18 Mar 2025): "If you do not have an Irish guarantor and cannot pay 6-12 months of rent upfront, Housing Hand can stand as your guarantor"; open to students and professionals, Irish or international [F]. Calls itself "the UK and Ireland's leading rent guarantor" [V]. UK page: £20 onboarding, monthly plans "from £40/month" [F, UK]. UK university partner schemes ~5–5.5% of annual rent [S]. **Irish price not published.** | Useful for international students. Integrate as a referral; confirm Irish terms. |
| Parent guarantor (typical for domestic students) | Guarantee should be written and signed [U] | Offer a guarantor e-sign flow plus guarantor IDV [I]. |

### 3.5 UK comparators (for UX benchmarking, not usable in Ireland)

| Product | Price | What it checks |
|---|---|---|
| **Goodlord referencing via NRLA** ("Powered by Goodlord") | Full tenant/guarantor reference **£23.40 member / £40.20 non-member**; Priority £36.00 / £50.40; Company £48 / £60; ID upgrade £7.20 / £19.20 (all incl. VAT) [F] | Credit, residential history, ID, income and affordability. Priority adds Open Banking/HMRC/payroll income checks and PEP/sanctions. "On average … returned in just 26 hours" [V] |
| **Homeppl** | Not public [S] | Open-banking affordability, behavioural and fraud checks. Savings route needs 36× monthly rent [S] |

https://www.nrla.org.uk/services/tenant-checks/tenant-referencing

---

## 4. Inventory / check-in–check-out condition reports

### 4.1 What the RTB says (design spec for the module)

- **Template Schedule 1 (Inventory)** [F]:
  - "At the start of a tenancy and shortly before it ends, landlords and tenants should carry out a joint inspection … It is recommended that landlords and tenants complete the inventory and condition report on the RTB website … take photographs during the joint inspections and then exchange them electronically."
  - "Each page of the inventory … should be signed and dated by both."
  - The RTB resource page is "RTB Tenancy Agreement Inventory and Condition Report" (format not visible to the fetcher). https://rtb.ie/resource/rtb-tenancy-agreement-inventory-and-condition-report/
- **Deposit rules (RTB)** [F]:
  - Deposit no more than one month's rent, with a signed, dated receipt.
  - Return "as soon as possible" after the tenancy ends.
  - Allowed deductions: rent arrears, unpaid bills the tenant is responsible for, damage beyond normal wear and tear, and insufficient notice or early ending of a fixed term.
  - The landlord cannot hold the tenant's belongings.
  - https://rtb.ie/renting/rights-responsibilities/security-deposits/
  - Template clauses 12, 13 and 28 mirror these rules, and the "normal wear and tear" note says landlords cannot require tenants to remedy it [F].
- **RTB Guide to evidence (deposit cases)** [F]:
  - Lists "Photographic evidence".
  - Lists "Inventory and condition report at the start of the tenancy and end of the tenancy".
  - Lists "Cleaning or redecorating invoices" and "Outstanding utility bills".
  - Lists communications "including emails, letters and text messages".
  - "You cannot submit audio or video evidence before the hearing", but you can tell the RTB in advance that you want to show it.
  - https://rtb.ie/disputes/guide-to-evidence/
- Advance rent: the template notes "Tenants cannot be asked to pay more than one month's rent in advance (exceptions apply for student specific accommodation …)" [F]. Whether the student exception extends to private houses is an **open question**.

### 4.2 Tools

| Tool | Price | Evidence features | Ireland | Irish fit verdict |
|---|---|---|---|---|
| **InventoryBase** (UK) | Solo **£35/mo** (£350/yr), Duo £45, Team £75, Pro £349 (ex UK VAT); unlimited reports; 100–1,000 properties included then 20p each; 14-day trial [F] | Remote or in-person **tenant e-signatures**; tenant self-inspection reports; **side-by-side check-out with before/after photos**; 360° and video; offline app; **REST API (OAuth2) + webhooks**, Zapier, Reapit [F] | Not mentioned; no EUR [F] | **Best integration candidate** (API plus tenant e-sign). GBP billing. |
| **Imfuna Let** (UK) | Starter **£35/mo** (£420/yr monthly, £350 annual), Professional £60/mo (£720/£600), Business £85/mo (£1,020/£850); add-ons: AI speech-to-text £20/user/mo, compliance dashboard £49/mo; 30-day trial [F] | Photos "time-stamped and GPS-located, even with no signal"; tenant comments and e-signature; integrations with Fixflo, The Depositary, DPS (UK deposit schemes) [F/V] | UK-oriented (UK certificates: Gas Safety, EICR) [F] | Good evidence model; UK compliance content doesn't map to Ireland. |
| **Inventory Hive** (UK) | **£30/mo or £300/yr + VAT**: unlimited reports, 50 properties; branding add-on £385/yr [F] | "InventorySign tenant feedback platform", paperless tenant process [V] | Not stated [F] | Cheap for small landlords; UK-centric. |
| **Property Inspect** | Solo **$49/mo** (1 user, 100 properties), Standard $97/mo, Pro $275/mo (10 users, CRM integrations), Enterprise custom ("Secure API Access") [F] | "Every photo, edit, timestamp, signature and GPS point — cryptographically sealed"; "Deposit-dispute evidence" [V] | **"Regional data residency: US & Ireland"** in the plan comparison [F] | **Interesting.** Offers Irish data residency. Pricing shown in USD (display may be region-dependent). |
| SnapInspect | USD plans, unlimited inspections, 14-day trial (figures not extractable) [F] | Deposit-oriented checklists [V] | ? | Not assessed further. |
| No Letting Go | UK inventory-clerk service; site blocked (403) | — | Not verified [U] | Not assessed. |
| "Zipinventory" | zipinventory.com is a **restaurant/retail stock tool** (Altametrics, **$125 per location/month**), *not* a property inventory product [F] | — | — | **Irrelevant** (likely mis-identification in brief). |
| "Kiwi" | Could not identify a property-inventory product of this name (search budget exhausted) | — | — | Unverified. |

**Build vs buy [I]:**
- The core evidence features are commodity: timestamped and GPS EXIF-preserving photos, room and item condition, tenant comment window, e-sign, check-out comparison, and a deduction ledger linked to photos and invoices.
- An RTB-aligned "evidence pack" PDF export would be a differentiator. No tool above produces one.
- For joint leases, record per-room plus common-area condition, and attribute damage per tenant where possible. Deposits are often individual even on a joint lease.

---

## 5. Maintenance / repair requests

### 5.1 Irish obligations that shape the workflow (RTB template 2026)

- Tenant must give access at reasonable intervals on agreed times, and "must notify the Landlord … of any defect that arises" (clause 15) [F].
- Clause 29 [F]:
  - The landlord must keep the structure and interior in repair, replace fittings and meet minimum standards and fire safety.
  - The landlord **must reimburse "reasonable and vouched expenses"** if the landlord refuses or fails to repair, or cannot be contacted, and postponing the repair would be unreasonable because of "a significant risk posed to health or safety" or "a significant reduction in the living environment".
  - This argues for an auditable request log with timestamps.
- Clause 24: the landlord must provide contact details "by which the Tenant may at all reasonable times contact the Landlord" [F].
- Clause 32: the landlord must provide suitable pest- and vermin-proof bins (unless they have no control over waste) [F].

### 5.2 Tools

| Tool | Price | Features | Ireland | Irish fit verdict |
|---|---|---|---|---|
| **Fixflo** (UK) | "Price on request" + **£75/month software fee**; **minimum 50 properties**; Contractor Marketplace from **£0.30/unit/month**; services from £300 (ex VAT, new customers) [F] | Picture-based multilingual reporting, troubleshooting pop-ups, contractor app, quotes/invoices, landlord approvals, PPM, API docs link; "Over 2,000 agencies" [F/V] | No Ireland mention; GBP only [F] | **Too big** for small Irish landlords. Its "troubleshooting before reporting" UX is worth copying. |
| **Arthur Online** (Aareon) | Standard **£82.50/mo** (55 units, then £1.50/unit), Professional £96 (60, £1.60), Enterprise £126 (70, £1.80); billed annually [F] | Maintenance module, work orders, contractor app (quotes/invoices), tenant portal/app, bank reconciliation and live bank feed, digital signatures [F] | GBP; UK app stores; no Ireland mention [F] | Full UK PMS. **Not an Irish fit** (and likely competitor territory). |
| **Plentific** | Not public | Enterprise R&M platform plus vetted contractor marketplace for housing providers [V] | No Ireland mention on homepage [F] | Enterprise/social-housing focus. Not relevant. |
| **Hammock** (UK) | Not verified (site rate-limited) | UK landlord banking/rent tracking [U] | UK [U] | Not relevant to ROI. |
| Generic (in-app tickets + WhatsApp/email notifications, Trello/Jira-style board) | Build cost only | — | — | **Recommended for MVP** [I]. |

### 5.3 Irish contractor networks and registers

| Network | Facts | Use in app |
|---|---|---|
| **Safe Electric** (CRU-sponsored scheme) | Holds the register of all **Registered Electrical Contractors (RECs)**; "Find a Registered Electrical Contractor" search; REC "must provide you with a certificate of completion"; report illegal works; change-of-contractor inspection minimum **€250** [F] https://www.safeelectric.ie/ | Contractor profile field "REC number". Remind landlords to store completion certificates in the document vault. |
| **RGII** (Register of Gas Installers of Ireland) | Site returned 503 on 5 Dec 2026. Background: CRU-designated register of gas installers [U] | Same pattern (RGII number, certificates). |
| Tradesmen.ie and other job marketplaces | Blocked or unreachable this session [U] | Optional deep-link only. No Irish marketplace API identified. |

---

## 6. Utilities in Irish shared student houses

### 6.1 How it is typically handled

| Source | What it says |
|---|---|
| **University of Limerick** off-campus page | "Usually students are required to sign a lease agreement for an academic year and … pay rental fees monthly. Students living in off campus accommodation are responsible for associated bills which are shared with other housemates." Budget for: electricity, heating oil (if applicable), weekly refuse collection, bedding, inventory, cable/TV connection, **TV licence**. Booking deposit "equivalent to one month's rent". [F] https://www.ul.ie/accommodation/private-accommodation |
| **UCC** private rentals page | Questions to ask: "Are bills included? If not included, how often are bills to be paid?". Verify the landlord's RTB number (format xxxx-xxxxxxxx) by emailing registrations@rtb.ie. UCC uses StudentPad listings. [F] https://www.ucc.ie/en/accommodation/privaterentals/ |
| **RTB template clause 8** | Tick who is responsible for Electricity, Gas/oil, Internet, Refuse/waste, plus other items. If the tenant is responsible, set out the arrangement, "e.g. the Tenant pays the provider directly, each Tenant pays a portion of the bill or an equal share". Clause 27: the landlord must give a rent book, receipt or statement for rent "and any other payments … (e.g. for utilities)". [F] |

**Observed patterns [I]:**
- (a) Bills in one tenant's name, split informally. This is the most common pattern per the university guidance.
- (b) Landlord keeps the account and recharges by meter reading or bill share, with receipts required under clause 27.
- (c) "Bills included", sometimes with a cap.
- (d) Prepay meter.

The founder's app should support (b), (c) and (d) natively and help (a) with a split ledger.

### 6.2 Prepay / pay-as-you-go electricity

| Supplier | Facts (5 Dec 2026) | Shared-house relevance | Irish fit |
|---|---|---|---|
| **PrepayPower** (Yuno Limited t/a PrepayPower) | **Property Professionals / Vacant Property process** [F]: the landlord calls, emails or **WhatsApps** an account manager. During vacancy a Smart Pay meter is put "into a credit mode" and the landlord is **invoiced monthly**. For new tenants (with permission) an account is set up in their name and switched to debit (prepay) mode. A previous resident's balance is cleared. Claimed change-of-tenancy retention "consistently running at 80%" [V]. **Once-off online top-up needs only the account number + email + mobile** (multiples of €5, no login) [F]. App top-ups and **Auto Top Up** [F]. Payzone shops [F]. **Prepayment Service Charge 45.04c/day** [F]. **12-month minimum term with termination fee** [F]. EAB €2,093.38 inc. VAT "correct as of 01/10/26"; Winter Price Freeze 13 Oct 2026–1 Mar 2027 [F]. | Any housemate can top up the shared meter. The landlord process handles summer vacancy. | **Best landlord-ready prepay.** Contract length vs 9-month leases needs checking via the landlord route. |
| **Pinergy** | PAYG "12 Month Contract"; app top-ups, scheduled and auto top-ups. EAB €2,196.99 incl. VAT, based on unit rate 37.82c, standing charge 71.25c/day, PSO 4.80c/day, **Prepayment Charge 41c/day** (all ex 9% VAT; arithmetic checks out) [F]. App "designed exclusively for Pinergy customers" [F]. | Prepay surcharge ≈ €163/yr incl. VAT [I] | OK. Expensive standing plus prepay charges. |
| **Electric Ireland** | Offers "Smart Meter Prepay Plans" ("Smart Prepay"). Help topics cover emergency credit, "credit-friendly times", repaying an outstanding balance with Smart Prepay [F]. Prices not extracted. | — | Available. Details not verified. |
| Energia / Flogas / SSE Airtricity / Bord Gáis | PAYG offers not confirmed on fetched homepages [U] | — | Unverified. |

**CRU rules (Electricity and Gas Suppliers' Handbook 2022, v4.1, ref CRU202249, published 17 June 2022; CRU says it published an update 4 Apr 2023)** [F] https://www.cru.ie/publications/27207/ (PDF linked there):
- **8.1.7(a):** before a (legacy) prepayment meter or budget controller is installed, the supplier needs the customer's consent. "If the customer is a tenant in a rental property, an auditable record of permission from the owner/landlord of the property should be retained".
- **Smart PAYG (9.3.4(d)):** "**Landlord permission is not required for a customer who wants to sign up to a Smart PAYG tariff.**"
- **9.3.4(b)(iv) and (c)(iii):** suppliers must offer "up to **one** additional household member (or person nominated by the customer)" the regular balance messages and disconnection alerts. That fits shared houses of 4–6 students badly. **An app could fill this gap** by fanning out low-balance alerts to the whole house [I].
- PAYG disconnection only after a "Midnight Balance at or below zero for two nights in a row"; balance messages and disconnection warnings cannot be separately charged.
- **5.10:** where an account holder closes the account (e.g. students leaving), the supplier must write to the new occupant at least **10 working days** before disconnecting for "no registered account holder".
- Debt recoverable through a prepayment meter is limited to energy-supply debt (8.1.11c).

### 6.3 Smart meters and ESB Networks data

- CRU homepage: "**Over 2 million smart meters** have now been installed in homes and businesses across Ireland" [F] https://www.cru.ie/
- ESB Networks online account: users can "download your smart meter data". The **HDF** "shows up to two years of electricity usage", even across supplier switches. Access depends on "your name and mobile number match[ing] what you provided to your electricity supplier", i.e. the **account holder only** [F].
  - https://www.esbnetworks.ie/services/manage-my-meter/view-my-smart-meter-usage
  - https://www.esbnetworks.ie/my-account/online-account-services
- **No third-party / consent-based data API was found** on ESB Networks pages [F, absence]. Status of any CRU "smart meter data access" framework, and of EU interoperability rules for metering data (Implementing Reg. (EU) 2023/1162 [U]), is an **open question**.
- **Implication [I]:**
  - Automatic per-house consumption feeds are not available.
  - A practical alternative: let the account holder upload the HDF CSV. The app can parse 30-minute data to apportion or forecast bills, e.g. to show the house "€ per week so far".
  - Per-room sub-metering is not possible with one meter per house.

### 6.4 Landlord recharging / reselling electricity

- **No CRU rule on landlords recharging tenants was found** on the CRU consumer pages or in the Suppliers' Handbook [F, absence].
- Electricity supply to final customers is licensed under the Electricity Regulation Act 1999 [U]. Whether recharging at cost, or a fixed "utilities fee", counts as supply is a **legal open question**.
- The RTB template treats utility recharges as "other payments" that must be receipted (clause 27), and lists unpaid utility bills as a valid deposit deduction [F].
- **Founder guidance [I]:** recharge at cost, show the underlying bill (PDF) and the split method, issue receipts, and avoid a margin until legal advice is obtained.

### 6.5 Bins, TV licence, broadband

- **Bins:** the landlord must provide suitable bins (clause 32). The collection service is ticked to the landlord or tenant in clause 8. UL tells students to budget for "weekly refuse collection" [F].
- **TV licence:** fee **€160**, "collected by An Post" (tvlicence.ie) [F]. Whether one licence covers a whole house shared on a joint lease, or each separately-let room needs one, could not be verified: citizensinformation.ie blocked, tvlicence.ie FAQ removed. **Open question.**
- **Broadband:** usually a contract in one tenant's name [U]. No Irish data fetched.

### 6.6 Bill-splitting apps

| App | Price / terms | Integration possibility | Irish fit |
|---|---|---|---|
| **Splitwise** | Pro removes limits and ads; free tier has an unstated daily expense cap [F]. **API: "not intended for commercial use"; "may not be used in connection with any fee-based service"**; a commercial licence is needed via developers@splitwise.com, possibly conditional on Splitwise Pro [F] https://dev.splitwise.com/ | **Do not build on it** without a licence. | Popular, but blocked for a SaaS. |
| **Tricount** (bunq) | "Free. No ads. No limits." (no daily cap); connect a bunq Card to log shared expenses automatically; payment requests [V/F]. bunq ownership implied by the site [F]; acquisition date not verified [U] | No public API found [U] | Good consumer option to recommend. |
| **Settle Up** | API exists (api.settleup.io) [F]; pricing not on homepage [F] | Possible (check terms) | Unassessed. |
| **Splid** | German site (Impressum); details not retrievable [F] | — | Unassessed. |
| **Revolut group bills / Groups** | revolut.com blocked this session [U] | No | Very widely used by Irish students [U]. Unverified. |

**Implication [I]:** build an in-app house utility ledger (bill PDF upload, equal or custom split, who-paid, reminders, receipts). Do not depend on Splitwise.

### 6.7 Bills-included services (UK) and Irish equivalents

| Service | Facts | Ireland |
|---|---|---|
| **Split the Bills** (STB2 Ltd, Sheffield) | Energy ("uncapped gas and electricity"), Virgin Media broadband, water, TV licence. "All in one monthly bill, split equally", with **separate Direct Debits per housemate**. "No upfront payment or deposit". Landlord & agent section. ">14 years" [F/V] https://www.splitthebills.co.uk/ | Not mentioned |
| **UniHomes** | Bills-included student listings (houses, halls, rooms) plus an all-inclusive utilities package (gas, electricity, broadband, water, insurance). Free listing for agents [F/V] https://www.unihomes.co.uk/ | UK cities only |
| **Glide** | Site now presents **managed connectivity** (fibre, managed Wi-Fi) for student accommodation and BTR (Glide Student & Residential Ltd); no energy bundling on homepage [F] https://www.glide.co.uk/ | Not mentioned |
| **Fused**, **Acasa** | Domains unreachable on 5 Dec 2026 [F]; status unknown [U] | — |
| **Irish equivalent** | **None found.** PBSA operators include bills, but no Irish "bills-splitting provider for sharers" was identified [I/U] | **Gap / partnership opportunity** (e.g. PrepayPower landlord programme plus in-app split) |

---

## 7. Document storage and digital rent receipts/statements

| Requirement / opportunity | Evidence | App feature [I] |
|---|---|---|
| Landlord **must** provide "a rent book, receipt or statement that acknowledges payments of rent and any other payments … (e.g. for utilities)" (template clauses 9 and 27). Statutory basis: Housing (Miscellaneous Provisions) Act 1992 s.17 (rent book "or other documentation to the like effect"); regulations S.I. 146/1993, 751/2004, 357/2010. | [F] RTB template; https://revisedacts.lawreform.ie/eli/1992/act/18/section/17/revised/en/html | Auto-issue receipts and statements per tenant on payment match. Downloadable "rent book" view. |
| **Notice service by email** allowed where the person uses that address and the system records sending (clause 43(a)(iv)). Template has tick boxes for tenant and landlord consent to email service. | [F] RTB template | Capture email-service consent at e-sign. Keep send logs (supports messaging must-have). |
| **From 1 March 2026**: at commencement, the landlord must serve the tenant **and the RTB** a notice stating rent last set, date, how calculated, the previous tenancy's registration number, rent payable, and **registration numbers of 3 comparable dwellings** from the RTB register. Changes apply only to tenancies created from 1 March 2026; 6-year minimum tenancies; RTB Rent Register live 1 March. | [F] RTB template clause 25; RTB news 25 Feb 2026 https://rtb.ie/?p=55557 | Rent-setting notice generator with a comparables checklist (manual entry). Store proof of service. |
| **Rent Tax Credit**: available **2022–2028**; **€1,000** per person per year (2024–2028; €2,000 jointly assessed couples); parents can claim for a child "under 23 at the start of the tax year in which … first commenced an approved course"; includes "rent-a-room"/digs; no claim where parties are related. Claimants should give the tenancy's RTB number "where applicable" (claim not blocked if missing, but credit may later be withdrawn). Keep records. | [F] https://www.revenue.ie/en/personal-tax-credits-reliefs-and-exemptions/land-and-property/rent-credit/index.aspx (+ used-by-child, how-to-claim, qualifying-conditions sub-pages) | **Annual per-tenant rent statement** (amount paid in tax year, address, landlord name, RTB number). Joint leases: show each tenant's own payments. **Strong differentiator for parents.** |
| Record retention | Revenue (business records): "You must keep the original of these documents for **six years**"; digital copies possible [F] https://www.revenue.ie/en/starting-a-business/starting-a-business/keeping-records.aspx . DPC: storage limitation (delete references, etc.) [F] | Retention policy per document type (tax: 6 years; references: delete at move-in; IDV images: delete after check). |
| EU hosting | DocuSeal EU cloud on AWS Dublin [F]. Hyperscaler regions in Dublin (AWS eu-west-1, Azure North Europe) [U]. | Host files in Ireland/EU; encrypt; per-tenancy vault (lease, inventory, certificates, receipts, notices). |

---

## 8. Implications for the founder's app

**Copy**
- RTB 2026 template structure as the contract backbone. Use clause 8 (utilities), clause 9 (payment method / IBAN), clause 27 (receipts), clause 43 (email service consent), clause 45 (e-sign consent) and Schedule 1 (inventory). Pre-fill per house and per tenant.
- BoldSign-style or DocuSeal-style embedded signing with per-document pricing. Joint lease = one document with N signers. Add a wet-ink fallback path, as the RTB note suggests.
- PSRA-grade audit trail: signer email/phone OTP, IP, device, timestamps, document hash, and a completion certificate stored with the lease.
- InventoryBase and Imfuna evidence model: time-stamped, GPS-located photos, tenant comment window, tenant e-sign, side-by-side check-out.
- Fixflo's "troubleshoot before you report" step in maintenance requests.
- PrepayPower's landlord vacancy and change-of-tenancy hand-over as a partner flow.

**Avoid**
- Collecting PPSN, bank statements, references or ID at enquiry or viewing stage (DPC). Keeping references after move-in. Demanding CCR reports.
- DocuSign or Dropbox Sign for embedded flows unless a customer pays for them. Embedded signing is only on DocuSign Enhanced and Dropbox Sign Standard (from $250/mo), and EU residency only on Dropbox Sign Premium.
- Building on the Splitwise API (non-commercial terms).
- UK-only stacks (Arthur, Fixflo, Hammock, Goodlord) whose compliance content (deposit schemes, Right to Rent, EICR/Gas Safety) does not map to Ireland.
- Implying an e-signed lease is a deed, or that QES is needed.
- Adding a margin to recharged electricity before legal advice.

**Gaps to exploit**
1. **No Irish tenant-referencing or guarantor workflow.** A GDPR-minimal "applicant pack" fills it: offer, then IDV (Stripe €1.25), landlord/employer reference links, a guarantor e-sign, an optional Housing Hand referral, and auto-deletion.
2. **No RTB-aligned inventory/evidence tool.** Export an "RTB evidence pack": inventory start and end, photos with timestamps, invoices, messages, and the payment ledger.
3. **No Irish bills-splitting / bills-included service for shared student houses.** Offer a utility ledger with equal or custom splits and receipts. Add house-wide low-balance alerts, which fill the CRU "one extra household member" gap. Accept HDF uploads for usage insight.
4. **Rent Tax Credit statements** with the RTB number, for students and parents.
5. **2026 rent-setting notice generator** and RTB registration reminders (30-day and annual).

---

## 9. Open questions (for fact-checker / founder)

1. Does ECA s.10(1)(b) affect the validity of an **e-signed fixed-term student lease** (under 1 year; registered vs unregistered land)? Has Tailte Éireann made any determination under S.I. 55/2022? Get a solicitor's opinion, ideally citing Deasy's Act s.4 writing requirements.
2. Does the **advance-rent exception for students** apply to private houses or only to Student Specific Accommodation? The RTB template wording suggests SSA only.
3. **TV licence:** one per shared house (joint lease) vs per separately-let room (individual room leases)? Is any device-neutral reform scheduled for 2027?
4. Is there any **CRU rule or decision on landlords recharging or reselling electricity** to tenants (licensing, at-cost limit)?
5. Status and timeline of **third-party smart-meter data access** in Ireland (CRU data access framework, ESB Networks consent API, EU 2023/1162 compliance).
6. Irish pricing, acceptance and terms of **Housing Hand**; any Irish university partnerships.
7. Any **Irish bills-included or bill-splitting provider** for shared student houses?
8. PAYG details at **Energia, Flogas, SSE Airtricity, Bord Gáis**: prepay charges, minimum terms, landlord programmes, multi-user alerts.
9. Can PrepayPower's landlord route avoid the 12-month minimum term (or its termination fee) for 9-month tenancies?
10. Prices not retrievable this session: **Zoho Sign credit price, signNow API, Signable API, Adobe Acrobat Sign API, Onfido/Entrust, Yoti, iDenfy (official page), Hammock, No Letting Go, SnapInspect**.
11. Does **Documenso Teams** (US$40/mo) permit embedding for third-party customers in a multi-tenant SaaS, or is **Platform** (US$250/mo) required? Has Documenso delivered AES/QES (still "Planned (H2 2026)" on 5 Dec 2026)?
12. **Stripe Identity** in Ireland is "public beta". Any SLA or GDPR processor terms specific to Irish businesses? Is the first-50-free offer one-off?
13. Irish **EUDI wallet** availability (end-2026 deadline) and whether private relying parties such as landlord apps can request attributes in 2027.
14. Whether the **RTB inventory and condition report** is a downloadable form or online tool (could be mirrored in-app).
15. RTB **deposit protection scheme**: any revival in the 2025–2026 reforms? Not mentioned on the RTB deposits page [F, absence].
16. Revolut **group bills / shared pockets** feature set in Ireland (site blocked).

---

## 10. Sources (fetched or checked 5 Dec 2026 unless noted)

**Irish official**
- RTB Residential Tenancy Agreement template V5 (01.03.26): https://rtb.ie/wp-content/uploads/2026/03/Sample-Private-Residential-Tenancy-Agreement_Updated-March-2026.pdf
- RTB news, rental law changes from 1 March 2026 (25 Feb 2026): https://rtb.ie/?p=55557
- RTB security deposits: https://rtb.ie/renting/rights-responsibilities/security-deposits/
- RTB guide to evidence: https://rtb.ie/disputes/guide-to-evidence/
- RTB dispute outcomes and orders: https://rtb.ie/disputes/dispute-outcomes-and-orders/
- RTB how to register: https://rtb.ie/register-tenancies/register-a-tenancy/how-to-register/
- RTB inventory and condition report resource: https://rtb.ie/resource/rtb-tenancy-agreement-inventory-and-condition-report/
- DPC guidance, prospective tenants (July 2019): https://www.dataprotection.ie/sites/default/files/uploads/2019-07/190710%20Requesting%20Personal%20Data%20from%20Prospective%20Tenants.pdf
- DPC case study, letting agent excessive data: https://dataprotection.ie/en/dpc-guidance/case-studies/general-accountability/complaint-excessive-personal-data-requested-letting-agent
- Central Credit Register help and FAQ: https://www.centralcreditregister.ie/borrower-area/help-and-faq/
- Credit Reporting Act 2013 (revised to 1 Aug 2026): https://revisedacts.lawreform.ie/eli/2013/act/45/revised/en/pdf?annotations=false
- Electronic Commerce Act 2000 s.10 (revised): https://revisedacts.lawreform.ie/eli/2000/act/27/section/10/revised/en/html
- S.I. 55/2022 (not fetched; 403): https://www.irishstatutebook.ie/2022/en/si/0055.html
- Housing (Misc. Provisions) Act 1992 s.17: https://revisedacts.lawreform.ie/eli/1992/act/18/section/17/revised/en/html
- PSRA, use of electronic signatures (Oct 2022): https://www.psr.ie/wp-content/uploads/2022/10/Use-of-Electronic-Signatures-1022.pdf
- Revenue Rent Tax Credit: https://www.revenue.ie/en/personal-tax-credits-reliefs-and-exemptions/land-and-property/rent-credit/index.aspx
  - used-by-child: https://www.revenue.ie/en/personal-tax-credits-reliefs-and-exemptions/land-and-property/rent-credit/used-by-child.aspx
  - how-to-claim: https://www.revenue.ie/en/personal-tax-credits-reliefs-and-exemptions/land-and-property/rent-credit/how-to-claim.aspx
  - qualifying-conditions: https://www.revenue.ie/en/personal-tax-credits-reliefs-and-exemptions/land-and-property/rent-credit/qualifying-conditions.aspx
- Revenue, keeping records: https://www.revenue.ie/en/starting-a-business/starting-a-business/keeping-records.aspx
- CRU homepage (smart meter count): https://www.cru.ie/
- CRU Supplier Handbook page: https://www.cru.ie/publications/27207/
- CRU Supplier Handbook PDF (CRU202249 v4.1): https://cruie-live-96ca64acab2247eca8a850a7e54b-5b34f62.divio-media.com/documents/CRU202249-Electricity-and-Gas-Suppliers-Handbook-2022.pdf
- ESB Networks, view my smart meter usage: https://www.esbnetworks.ie/services/manage-my-meter/view-my-smart-meter-usage
- ESB Networks, online account services: https://www.esbnetworks.ie/my-account/online-account-services
- Safe Electric: https://www.safeelectric.ie/
- TV licence: https://www.tvlicence.ie/
- University of Limerick private accommodation: https://www.ul.ie/accommodation/private-accommodation
- UCC private rentals: https://www.ucc.ie/en/accommodation/privaterentals/
- EU EUDI Regulation page: https://digital-strategy.ec.europa.eu/en/policies/eudi-regulation

**E-signature**
- DocuSign developer plans: https://ecom.docusign.com/plans-and-pricing/developer
- DocuSign data residency: https://www.docusign.com/privacy/data-residency
- DocuSign Ireland legality guide: https://www.docusign.com/products/electronic-signature/legality/ireland
- Dropbox Sign API pricing: https://sign.dropbox.com/products/dropbox-sign-api/pricing
- Dropbox Sign API plan/workflow help page: https://help.dropbox.com/plans/how-much-does-the-dropbox-sign-api-cost
- Dropbox Sign data residency: https://help.dropbox.com/security/dropbox-sign-data-residency
- BoldSign API pricing: https://boldsign.com/esignature-api-pricing/
- BoldSign security policy: https://boldsign.com/security-policy/
- Yousign/Youtrust API pricing: https://youtrust.com/pricing-api
- Yousign rebrand: https://yousign.com/yousign-becomes-youtrust [S]
- Maddyness on the rebrand: https://www.maddyness.com/2025/11/06/en-2026-yousign-deviendra-youtrust/ [S]
- Zoho Sign API pricing: https://www.zoho.com/sign/api/pricing.html ; https://zoho.com/sign/pricing-api.html
- PandaDoc API pricing: https://www.pandadoc.com/api/pricing/
- Skribble pricing: https://www.skribble.com/pricing/
- Documenso pricing: https://documenso.com/pricing ; compliance: https://documenso.com/compliance ; repo: https://github.com/documenso/documenso
- DocuSeal pricing: https://www.docuseal.com/pricing ; server location FAQ: https://www.docuseal.com/faq/where-are-the-cloud-servers-located ; repo: https://github.com/docusealco/docuseal
- OpenSign repo: https://github.com/OpenSignLabs/OpenSign
- Law Society Gazette, e-signatures (9 Sept 2020): https://lawsociety.ie/gazette/in-depth/e-signatures
- CMS guide (Feb 2021): https://cms.law/en/int/expert-guides/cms-expert-guide-to-e-signatures-in-real-estate-documents/ireland
- Maples note, e-signatures and registered land [S]: https://maples.com/knowledge/electronic-signatures-and-registered-land-no-change-in-practice-despite-new-irish-regulations
- Swiftcourt Ireland tenancy agreement: https://swiftcourt.com/en/contracts/residential-tenancy-agreement
- Daft.ie / Swiftcourt partnership announcement [S]: https://swiftcourt.com/en/blog/daftie-swiftcourt-partnership-announcement
- Daft.ie digital tenancy (404 on 5 Dec 2026): https://www.daft.ie/digital-tenancy
- signNow pricing [S]: https://superdupr.com/blog/signnow-pricing ; https://aws.amazon.com/marketplace/pp/B09L1HGSSS
- Signable pricing [S]: https://www.capterra.com/p/150325/Signable/pricing/

**ID / referencing**
- Stripe Identity (IE page): https://stripe.com/ie/identity ; docs: https://docs.stripe.com/identity ; use cases: https://docs.stripe.com/identity/use-cases
- Veriff pricing: https://www.veriff.com/pricing
- Sumsub pricing: https://sumsub.com/pricing/
- Didit pricing: https://www.didit.me/pricing
- iDenfy billing docs [S]: https://documentation.idenfy.com/resources/billing/pay-as-you-go
- Onfido/Entrust pricing (competitor page) [S]: https://didit.me/blog/didit-vs-onfido/
- Yoti G-Cloud pricing document (Jan 2026) [S]: https://assets.applytosupply.digitalmarketplace.service.gov.uk/g-cloud-15/documents/702818/615462452489660-pricing-document-2026-01-28-0928.pdf
- Housing Hand, Irish guarantor help page: https://housinghand.com/help-and-advice/how-do-i-get-an-irish-guarantor ; guarantor service: https://housinghand.com/guarantor-service
- NRLA / Goodlord referencing: https://www.nrla.org.uk/services/tenant-checks/tenant-referencing
- Homeppl [S]: https://homeppl.com/faqs

**Inventory / maintenance**
- InventoryBase pricing: https://www.inventorybase.co.uk/pricing ; features: https://www.inventorybase.co.uk/features
- Inventory Hive pricing: https://www.inventoryhive.co.uk/pricing
- Imfuna Let pricing: https://www.imfuna.com/let-uk/pricing/ ; home: https://www.imfuna.com/
- Property Inspect pricing: https://www.propertyinspect.com/pricing/
- SnapInspect pricing: https://www.snapinspect.com/pricing
- Zip Inventory (Altametrics): https://www.zipinventory.com/pricing
- Fixflo pricing: https://www.fixflo.com/pricing
- Arthur Online pricing: https://www.arthuronline.co.uk/pricing/
- Plentific: https://www.plentific.com/en-gb/

**Utilities / bill-splitting**
- PrepayPower vacant property process: https://www.prepaypower.ie/support/property-professional-support/vacant-property
- PrepayPower top-up pages: https://www.prepaypower.ie/topping/top-now ; https://www.prepaypower.ie/support/topping-support/app-top ; https://www.prepaypower.ie/support/topping-support/how-top
- PrepayPower pricing: https://www.prepaypower.ie/why-switch/pricing
- PrepayPower Classic vs Smart Pay: https://www.prepaypower.ie/support/electricity-support/classic-pay-v-smart-pay
- Pinergy pay-as-you-go: https://pinergy.ie/home-electricity/pay-as-you-go/ ; app: https://pinergy.ie/home-electricity/pinergy-app/
- Electric Ireland smart prepay: https://www.electricireland.ie/residential/electricity-and-gas/smart-prepay ; help: https://www.electricireland.ie/residential/help/pay-as-you-go
- Splitwise Pro: https://www.splitwise.com/pro ; API: https://dev.splitwise.com/
- Tricount: https://tricount.com/
- Settle Up: https://settleup.io/
- Splid: https://splid.app/
- Split the Bills: https://www.splitthebills.co.uk/
- UniHomes: https://www.unihomes.co.uk/
- Glide: https://www.glide.co.uk/
