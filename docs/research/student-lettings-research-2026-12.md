# Student lettings app for Ireland: competitor and integration research

*Research as of 5 December 2026. Eleven research areas, each independently fact-checked against primary sources. Not legal or financial advice.*

## 1. Executive summary

**Bottom line:** Build it, but the gap is narrow: no product combines Bank of Ireland (BOI) rent matching, per-student rent shares and scheduled WhatsApp for Irish landlords. BOI works through a licensed open-banking aggregator; WhatsApp works through Meta's official platform at about €0.014 per reminder (prices Dec 2026).

- **What competitors do:** Irish tools cover RTB compliance and rent ledgers; UK tools model rooms and HMOs but only in GBP with UK banks; US tools run on US payment rails. Of the Irish, UK, US, Australian and student-housing products reviewed, none combines BOI rent matching, per-student shares on a joint lease and scheduled WhatsApp to tenants (§2).
- **Closest competitor: TenantSync** (Irish) claims open-banking rent matching with BOI, AIB, PTSB, EBS, Revolut and N26 every 6 hours, but only from €99/month; its €20 Starter plan has none. Its student module already gives each room a payment reference matched by open banking and lets a parent be the payer. Tenant reminders go by email; WhatsApp is for repair reports only, from €149/month. The BOI claim is unconfirmed and there are no public reviews ([TenantSync](https://tenantsync.ie/property-management-software-ireland)) ([TenantSync pricing](https://tenantsync.ie/pricing)).
- **Other near rivals:** [Tenabl](https://tenabl.app/) (Irish, free beta) chases late rent on WhatsApp but relies on tenants confirming payment; [ZenRent](https://www.zenrent.co.uk/pricing) (UK) sells WhatsApp rent reminders from £19.99/month; [Rentalize](https://rentalize.com/landlord-software/) (Irish) offers bank reconciliation only on its €2,450/month tier.
- **BOI integration is possible, through a licensed aggregator.** BOI's PSD2 account API (365 Online and Business On Line) is free, but only licensed providers may call it ([BOI API FAQ](https://www.bankofireland.com/api/developer/help/)). TrueLayer (Central Bank of Ireland-authorised), Plaid and Salt Edge list both BOI channels as live ([TrueLayer](https://auth.truelayer.com/api/providers?country=ie)). No aggregator publishes prices; a non-Irish benchmark implies about €2.60-€3 per connected landlord per month at 100 landlords (€1.30-€1.50 at 1,000) ([finAPI](https://www.finapi.io/en/prices/)).
- **Recommended route:** TrueLayer first, with Yapily, Salt Edge and Enable Banking as alternatives. GoCardless Bank Account Data, once the cheap option, is closed to new sign-ups (GoCardless's notice is undated; a third-party source dates this to July 2025), and GoCardless is now part of Mollie ([GoCardless](https://bankaccountdata.gocardless.com/new-signups-disabled)). Your own AISP registration needs ≥€150k insurance cover and 6-18+ months (§4).
- **Design constraints:** BOI allows only 4 unattended data refreshes a day, so rent shows within hours, not seconds. Landlords must re-consent every 180 days (BOI's AIS API pages; Yapily and Enable Banking docs) or 90 days (BOI's customer page and developer FAQ; TrueLayer and Tink docs) ([BOI AIS](https://eu1.anypoint.mulesoft.com/exchange/portals/bankofireland/a52d35f4-6c7f-4e2a-97c2-2be7cd7d592c/account-and-transaction)). Physical-key-only BOI users and credit-union accounts cannot connect.
- **Payment matching:** BOI's API leaves payer name, IBAN and reference fields empty and sends only a free-text narrative ([BOI examples](https://eu1.anypoint.mulesoft.com/exchange/portals/bankofireland/a52d35f4-6c7f-4e2a-97c2-2be7cd7d592c/account-information-services-api-40/minor/4.0/pages/Account%20and%20Transaction%20Information%20Examples/)). Use a fixed 8-10 character letters-and-digits reference per tenant (BOI saves one reference per payee), learned payer names for parents and a landlord review queue, with CSV/PDF upload as fallback. The narrative format for incoming credits is unpublished: test before building (§5, §10).
- **Option for certainty:** collect through a regulated provider with the landlord as merchant (Stripe Connect). SEPA Direct Debit costs €0.35 per payment but can be reclaimed for 8 weeks; Pay by Bank costs €3.75 on €700 and covers BOI, PTSB and Revolut, not AIB ([Stripe](https://docs.stripe.com/payments/pay-by-bank)). Never hold rent in the platform's own account (§5).
- **WhatsApp is possible, but only via the official WhatsApp Business Platform.** A utility reminder to an Irish number costs €0.0142 (unchanged on the 1 Jan 2027 card) and has been charged even inside the 24-hour reply window since 1 Oct 2026 ([Meta pricing](https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing)): about €5.70/month for 50 tenants receiving 8 messages each.
- **WhatsApp caveats:** there is no built-in scheduling, so the app schedules. The Groups API needs a blue-tick account and caps groups at 8, so house notices go out as one-to-one messages ([Meta Groups](https://developers.facebook.com/documentation/business-messaging/whatsapp/groups/)). Start with one platform number; add landlords' own numbers later (10 new accounts a week until verified). The founder's Selenium/WhatsApp Web script breaches WhatsApp's terms and must not be productised ([WhatsApp](https://faq.whatsapp.com/5957850900902049/?locale=en_US)).
- **Fallback channels:** SMS costs about €0.06-€0.08 per message through ComReg-compliant providers and needs a registered sender ID (free; unregistered IDs are relabelled "Likely Scam") ([ComReg](https://www.comreg.ie/industry/electronic-communications/nuisance-communications/sms-sender-id-registry/)). Email carries statutory notices (§6).
- **Irish rules that shape the product:** bill rent monthly; deposit and advance rent are capped at one month each, and no tenancy agreement may require more than one month's rent in advance, so no semester billing (the only exception: an SSA tenant who chooses to prepay where rent and tuition go to the same provider) ([RTA s.19B](https://revisedacts.lawreform.ie/eli/2004/act/27/section/19B/revised/en/html)). Since 1 Mar 2026, landlords can end a new tenancy for any reason only in its first 6 months, and every new tenancy needs a rent-setting notice with 3 RTB Rent Register comparables ([RTA s.12](https://revisedacts.lawreform.ie/eli/2004/act/27/section/12/revised/en/html)) ([RTB](https://rtb.ie/renting/rental-law-changes-from-1-march/)). RTB registration costs €40 per tenancy per year (§7).
- **Open legal question:** whether separate room leases in an ordinary shared house count as separate tenancies towards the 4-tenancy "large landlord" test is unresolved; the RTB's one-building answer covers self-contained units. Default to joint leases until a solicitor confirms (§7).
- **Tax hook:** parents can claim the Rent Tax Credit for a student child (€1,000 per person per year, 2024-2028; €1,150 proposed for 2027-2028, not yet law) and should quote the tenancy's RTB number where applicable (a claim can proceed without it, but Revenue may withdraw the credit) ([Revenue](https://www.revenue.ie/en/personal-tax-credits-reliefs-and-exemptions/land-and-property/rent-credit/used-by-child.aspx)), so automatic receipts and annual statements are cheap, high-value features.
- **Market realism:** Ireland has 104,925 private landlords (Q3 2026) ([RTB](https://rtb.ie/wp-content/uploads/2026/12/RTB-Directors-Quarterly-Update-Dec-2026.pdf)), but the student house-share niche is an estimated 7,000-12,000 dwellings, worth about €1.3m-€4.3m a year at full penetration. Plan to sell to all room-let landlords (28,814 hold 2-5 tenancies) and digs hosts (§3).
- **Biggest risks:** TenantSync already claims the BOI must-have; aggregator prices are unknown; Meta may reject one number serving many landlords or reclassify reminders as marketing; Gardaí warn students off landlords who communicate only through WhatsApp, and Gardaí and the CCPC advise against paying by bank transfer ([CCPC](https://www.ccpc.ie/news-and-media/news/article/2026/09/09/student-accommodation--how-can-i-tell-the-genuine-from-a-scam)), so the app must look verified (§9, §10).

## 2. Competitor landscape: what existing apps do

**Bottom line:** Every capability the founder wants exists somewhere, but never together and never for Irish student houses. Irish tools lack room splits and WhatsApp; UK tools lack euro and Irish banks; US tools rely on US payment rails. TenantSync is the only Irish product claiming BOI rent matching.

**2.1 Irish products** (prices checked Dec 2026)

| Product | Target | Price | Rent confirmation | Tenant messaging | Notes |
|---|---|---|---|---|---|
| [TenantSync](https://tenantsync.ie/pricing) | Letting agents; Starter plan for landlords | €20/mo (≤10 units, no open banking); €99 (≤100 units, 1 bank account); €149; €199 | Claims PSD2 matching (AIB, BOI, PTSB, EBS, Revolut, N26) every 6 h, with a review queue for unclear items; provider not named; claim unconfirmed | Email (bulk from €99); branded rent-reminder emails on Growth (€149) and above; tenants report repairs on WhatsApp from €149 ([comparison page](https://tenantsync.ie/tools/best-letting-agent-software-ireland)) | Student module: per-room payment reference, parent as payer, 41-week terms ([student page](https://tenantsync.ie/for-student-accommodation)); no public reviews; app seller is an individual ([App Store](https://apps.apple.com/app/tenantsync/id6752671566)) |
| [Tenabl](https://tenabl.app/) | All landlords | Free (invite-only beta) | Tenant confirms payment in chat; no bank link | WhatsApp-first AI agent; "sends the reminders for you" | No broadcasts or landlord-scheduled messages; WhatsApp API route not disclosed |
| [Rentalize](https://rentalize.com/landlord-software/) | Agents, housing bodies, councils, student operators | From €695/mo; bank reconciliation only on the €2,450/mo tier | GoCardless Direct Debit and Pay by Bank from €695 | Tenant app; automated payment reminders; no WhatsApp | Small-landlord product [Rentalize 360](https://rentalize.com/rentalize-360/) not launched; rent entered manually |
| [propdesk.ie](https://propdesk.ie/) | Self-managing landlords | Free (1 property); €12/mo billed yearly | Manual entry | Email reminders before rent is due | Still uses pre-2026 "RPZ" rent rules |
| [SmartRent.ie](https://smartrent.ie/pricing) | Self-managing landlords | €29/mo (1-3 properties); €89 (4-10) | Tenants pay landlord's account with a unique reference; detection method not stated | Not stated | E-sign; RTB form drafts; Stripe Connect for trades |
| [NestHub](https://irish-property-saas.web.app/) | Irish landlords | €5-€99/mo; €149 open-banking tier is a waitlist | Bank-statement CSV reconciler (from €39) | Email automation | No company name or address published (low confidence) |
| [Lette](https://tech.eu/2026/10/27/lette-raises-65m-to-scale-ai-automation-for-uk-rental-operators/) | Build-to-rent and student-housing operators | Demo only | n/a | AI agents on WhatsApp, SMS, email and voice | $6.5M seed (Oct 2026); enterprise, not small landlords |

- Agent tools exist but do not fit small landlords: [Letman](https://www.letman.ie/pricing) from €250/month ex VAT (≤100 units); [Property CRM](https://images.propertycrm.ie/resources/docs/pcrm_brochure.pdf) €100/month plus €50 per extra user on a 2-year contract, with bulk SMS and WhatsApp listed as a "future development".
- Accounting packages are how most Irish landlords see BOI transactions today: Xero Ireland's BOI feeds come via Tink ([Xero IE](https://www.xero.com/ie/pricing-plans/)) and QuickBooks' via Intuit Ireland ([QuickBooks IE](https://quickbooks.intuit.com/ie/bank-feeds/)). They do not confirm rent per tenant, and Xero will not expose unreconciled lines to other apps (§4).

**2.2 Closest overseas analogues** (prices checked Dec 2026)

| Product | Market | Price | What to learn | Usable in Ireland? |
|---|---|---|---|---|
| [ZenRent](https://www.zenrent.co.uk/pricing) | UK landlords incl. HMOs | Free (1-2 properties); £19.99/mo incl. VAT with WhatsApp | WhatsApp inbox to "send automated rent reminders, maintenance updates, and important notices" ([homepage](https://www.zenrent.co.uk/)); open banking | ✗ UK only |
| [COHO](https://coho.life/management/pricing) | UK HMOs, co-living | £30/mo for ≤12 units, then £2.50 per unit, + VAT | Each room has its own tenancy, rent and deposit; "student groups can sign one contract together"; scheduled house messages in its own app | ✗ |
| [Arthur Online](https://www.arthuronline.co.uk/solutions/student-housing-management-software) | UK landlords and agents | £82.50/mo incl. 55 units, billed yearly ([pricing](https://www.arthuronline.co.uk/pricing)) | Property > room hierarchy; "scheduled reminders, like weekly bin reminders"; rent aligned to student-finance dates; SMS, e-sign and bank feed are paid add-ons | ✗ GBP only |
| [Landlord Vision](https://www.landlordvision.co.uk/banking-integration.html) | UK landlords | £39.97/mo ex VAT (15 tenancies) | Rooms per property with a rent schedule per tenant; joint tenancy counted once | ✗ its "Bank of Ireland" feed is BOI UK (BIC BOFIGB2B) |
| [Hammock](https://www.usehammock.com/) | UK landlords | £8-£31.50/mo + VAT | Open-banking feed reconciles rent; arrears per tenant; late-payment alerts to the landlord | ✗ |
| [OpenRent](https://www.openrent.co.uk/rentcollection/about) | UK landlords | £10/mo per tenancy | A unique bank account per tenancy; payout the same working day | ✗ |
| [TurboTenant](https://support.turbotenant.com/en/articles/17076628-how-to-split-a-charge-between-tenants) | US DIY landlords | Free; $149-$999/yr | "Split a charge": each tenant pays, and is reminded about, only their own share (Oct 2026, web only) | ✗ US rails |
| [Rent Manager](https://www.rentmanager.com/student-housing/) | US student housing | Quote only | Roommates pay separately or one covers another; parents log in to pay and view charges | ✗ |
| [PropertyMe](https://www.propertyme.com.au/features) | Australian agencies | A$145+ per 100 properties | Unique payment details per tenant, so "each payment matches itself to the right property" | ✗ |

**2.3 Capability matrix** (✓ yes; ◐ partly, limited or vendor-claimed; ✗ not offered or not found on vendor pages; ? unclear. Scheduled reminders: ✓ = landlord-scheduled custom messages such as bin day; ◐ = automatic rent reminders only. Checked 5 Dec 2026)

| Product | Ireland (EUR) | BOI rent match | Rooms / split rent | Tenant portal | E-sign | WhatsApp to tenants | Scheduled reminders |
|---|---|---|---|---|---|---|---|
| TenantSync | ✓ | ◐ claimed, €99+ | ◐ per-room reference | ✓ | ✓ | ◐ repairs only, €149+ | ◐ email |
| Tenabl | ✓ | ✗ tenant-confirmed | ✗ | ✗ | ✗ | ✓ | ◐ late rent |
| Rentalize | ✓ | ◐ €2,450 tier | ? add-on | ✓ | ✓ | ✗ | ◐ |
| propdesk.ie | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ◐ email |
| SmartRent.ie | ✓ | ? | ✗ | ✓ | ✓ | ? | ? |
| ZenRent | ✗ | ✗ | ◐ HMO | ✓ | ✗ | ✓ | ◐ |
| COHO | ✗ | ✗ | ✓ | ✓ | ✓ | ✗ | ✓ |
| Arthur Online | ✗ | ✗ | ✓ | ✓ | ◐ add-on | ✗ | ✓ |
| Landlord Vision | ✗ | ✗ BOI UK only | ✓ | ✓ | ✓ | ✗ | ? |
| TurboTenant | ✗ | ✗ | ✓ | ✓ | ✓ | ✗ | ◐ |

**2.4 Table stakes, differentiators and gaps**
- **Table stakes:** tenant portal or app, rent schedule and arrears view, automatic rent reminders (email, push or SMS), e-sign, repair tickets, document storage, and broadcasts to a whole property ([RentRedi reminders](https://help.rentredi.com/en/articles/6140260-automatic-rent-reminders); [DoorLoop messaging](https://www.doorloop.com/features/communication-tools)).
- **Differentiators few products have:**
  - per-tenant shares on a joint lease (TurboTenant since Oct 2026; RentRedi via separate charges per roommate ([RentRedi](https://help.rentredi.com/en/articles/9615565-creating-charges-for-roommates-joint-and-separate)));
  - room-level units for small landlords (COHO, Arthur, Landlord Vision);
  - bank feed matched to the right tenant (Hammock, PropertyMe);
  - landlord-scheduled custom messages (Arthur, COHO);
  - a parent payer login (Rent Manager);
  - utility charges split with the bill attached ([RentRedi utilities](https://help.rentredi.com/en/articles/3879219-how-to-automatically-collect-for-utilities)).
- **Gap: WhatsApp in mainstream long-let software.** Re-checks of 25+ products (Buildium, Arthur, DoorLoop, StarRez, AppFolio, RentRedi, Reapit and others) found no WhatsApp feature. Exceptions: ZenRent and Tenabl (rent reminders), Lanten and Lettie (repairs; a G2 listing also credits Lanten with rent reminders, unconfirmed), Street (estate-agent sales notifications), Lette (enterprise) and India's RentOk ([WhatsApp rent reminders](https://rentok.com/blogs/property-management/rentok-genie-the-best-whatsapp-automation-tool-for-rentals)).
- **Objection to answer:** Landlord Studio calls WhatsApp "a personal messaging app, not a property management tool" ([Landlord Studio](https://www.landlordstudio.com/uk/features/tenant-communication)). An official API channel with a delivery log answers this.
- **Trends:**
  - consolidation: TurboTenant bought TenantCloud (announced 18 Aug 2026) ([LLR Partners](https://llrpartners.com/turbotenant-acquires-tenantcloud-expanding-its-property-management-solution));
  - AI agents answering tenants: DoorLoop 2.0, 12 Oct 2026 ([DoorLoop](https://www.doorloop.com/blog/doorloop-launches-doorloop-2-0-rebuilding-property-management-software-for-what-comes-next));
  - MCP connectors that let ChatGPT or Claude ask "who hasn't paid" and message tenants after confirmation ([Hemlane](https://www.hemlane.com/features/mcp/)).
- **Student housing systems** (StarRez, Kinetic Kx at UCD and TCD, Ireland's TCAS Online, Yardi, Entrata) handle academic-year bed leasing but are enterprise, demo-priced and email/SMS-only ([StarRez](https://www.starrez.com/features/communications)). Irish purpose-built supply has consolidated: Greystar (Canvas) runs 2,171 beds in 5 properties ([Greystar](https://www.greystar.com/business/about-greystar/newsroom/greystar-expands-irish-student-accommodation-portfolio-with-acquisition-of-265-bed-property-in-cork)); Yugo bills "monthly in advance in 8 equal payments" ([Yugo FAQ](https://yugo.com/en-gb/frequently-asked-questions-in-ireland-601962)).
- **Marketplaces bring demand, not operations:** HousingAnywhere charges 8% of contract value + VAT ([HousingAnywhere](https://answers.housinganywhere.com/en/articles/2267534-commission-fee-for-landlords)); Spotahome 8%, 10% or 15% ([Spotahome](https://plans.spotahome.com/)); Daft's student section has no booking or payments ([Daft](https://www.daft.ie/student-accommodation)). With a shortfall of at least 38,900 student beds (§3), landlords need operations tools, not leads.

**2.5 What users praise and punish** (Trustpilot anecdotes; small samples, illustrative only)
- **Payment holds and frozen accounts:** TurboTenant, Baselane, Buildium ([TurboTenant reviews](https://www.trustpilot.com/review/turbotenant.com)).
- **Account suspended because a tenant paid from someone else's account** (Landlord Studio): relevant because parents pay student rent ([reviews](https://uk.trustpilot.com/review/www.landlordstudio.com)).
- **Reminders sent after payment, or every day:** PayProp (only 5 reviews), RentRedi ([PayProp](https://www.trustpilot.com/review/www.payprop.com); [RentRedi](https://www.trustpilot.com/review/rentredi.com)).
- **Fees to pay rent:** AppFolio renters object to "$2.49" per bank debit ([AppFolio](https://www.trustpilot.com/review/appfolio.com)).
- **Praised:** "you let me know when it has cleared my bank" (TenantCloud tenant) ([TenantCloud](https://uk.trustpilot.com/review/www.tenantcloud.com)).

## 3. Customers and market

**Bottom line:** Student house-shares are a small niche (an estimated 7,000-12,000 dwellings), so the business case needs all room-let landlords and digs hosts too. Landlords' pain is chasing and proving rent, deposits and compliance; the payer is often a parent; and students are told to distrust WhatsApp-only landlords.

**3.1 Market size**

| Metric | Value | Source |
|---|---|---|
| Private landlords / private tenancies (Q3 2026) | 104,925 / 240,394 | [RTB quarterly update, Dec 2026](https://rtb.ie/wp-content/uploads/2026/12/RTB-Directors-Quarterly-Update-Dec-2026.pdf) |
| Small landlords (1-3 tenancies) | 88% of landlords, 44% of tenancies; 69,444 have exactly one tenancy | same |
| Landlords with 2-5 / 6-10 tenancies | 28,814 / 4,131 | same |
| Student-specific accommodation tenancies (end-2025) | 39,705 | [RTB Annual Report 2025](https://rtb.ie/wp-content/uploads/2026/11/RTB-Annual-Report-2025.pdf) |
| Full-time students (2024/25) | 215,585 | [Sherry FitzGerald](https://sherryfitz.ie/news/shortage-of-at-least-38900-student-bedspaces-across-dublin-and-the-three-regional-centres-of-cork-galway-and-limerick-at-the-end-of-2025), citing HEA |
| Purpose-built student beds (end-2025) / shortfall | 47,600 / at least 38,900 in Dublin, Cork, Galway and Limerick | same |
| Students living with parents in term time | 48% | [Eurostudent 9](https://hea.ie/assets/uploads/2026/09/Eurostudent-9-Report-September-2026-FINAL.pdf) |
| Room listings, 12 months to Oct 2026 / rooms available on 1 Nov 2026 | ~36,700 / 2,806 | [Daft Q3 2026](https://www.daft.ie/report/rental/daft-ie-rental-report-2026q3-update.pdf) |
| Rent-a-room (digs) relief claimants | 18,180 in 2024 (9,310 in 2020) | [Irish Times, Oct 2026](https://www.irishtimes.com/ireland/2026/10/11/will-rent-a-room-scheme-increase-encourage-more-landlords-to-participate/) |

- **Room rents, Q3 2026** (house-share, no en-suite, single / double per month): Dublin City Centre €823 / €965; Cork City €680 / €789; Galway City €671 / €735; Limerick City €647 / €717; Waterford City €579 / €640. National average €834, up 6.6% a year ([Daft](https://www.daft.ie/report/rental/daft-ie-rental-report-2026q3-update.pdf)).
- **Sizing estimate (research inference, not a published figure):** about 35,000-50,000 students in private shared rentals means 7,000-12,000 houses and a rent pool of about €285m a year. Software at €15-€30 per house per month would be €1.3m-€4.3m a year at 100% penetration.
  - Caveat: Eurostudent's "student accommodation" share is self-reported, so the subtraction behind this estimate is uncertain.
  - The often-quoted ">100,000 students in private rentals" is an Irish Times reporter's framing (2024), not a Threshold statistic.
- **Adjacent segments:** 28,814 landlords with 2-5 tenancies; ~36,700 room listings a year; 18,180 digs hosts, plus a Government target of 10,000 more digs beds by 2035 ([Irish Times, Mar 2026](https://www.irishtimes.com/ireland/education/2026/03/24/after-two-year-delay-government-announces-plan-for-42000-new-beds-for-students)).

**3.2 How rent is paid today**
- **Bank transfer dominates:** 89% of private tenants pay by transfer and 9% in cash; among 19-24 year-olds, 16% pay cash. 66% pay the landlord directly; 2% pay a housemate (6% of those renting under a year) ([RTB tenant survey](https://rtb.ie/wp-content/uploads/2025/05/RTB-Tenants-Research-Survey-2023-Report-13.12.23.V1.pdf); fieldwork 2022-23, all tenants, not students only).
- **Most small landlords self-manage:** 22% of landlords with 1-2 properties use an agent; 31% of those with 3-20 do. "Too much hassle or time" is the top reason medium landlords give for selling (47%) ([RTB landlord surveys](https://rtb.ie/wp-content/uploads/2025/05/RTB-Summary-Report-13.12.23.V1.pdf)).
- **Parents often pay:** others (parents, partners) pay roughly two-thirds or more of full-time undergraduates' accommodation costs; the Eurostudent tables and text conflict on the exact share ([Eurostudent 9](https://hea.ie/assets/uploads/2026/09/Eurostudent-9-Report-September-2026-FINAL.pdf)). Payer names on transfers will often differ from tenant names.
- **Income arrives monthly:** SUSI pays maintenance grants in nine monthly instalments, 10 Sep 2026 to 6 May 2027 ([SUSI](https://www.susi.ie/payments/)).
- **Lease pattern:** 9-month (Sept-May) joint leases are common near colleges (forum evidence only; unconfirmed).

**3.3 Pain points and what they imply**

| Pain | Evidence | Product response |
|---|---|---|
| Scams and trust | Garda: 399 accommodation-fraud reports in 2025 (€680k lost), 230+ in Jan-Jul 2026; disengage if someone "only communicates through Messenger or WhatsApp"; "Never transfer money directly" ([Southern Star](https://www.southernstar.ie/news/an-garda-siochana-issues-student-fraud-warning-ahead-of-cao-offers-4372862)). CCPC: "Do not pay by bank transfer or instant payment" ([CCPC](https://www.ccpc.ie/news-and-media/news/article/2026/09/09/student-accommodation--how-can-i-tell-the-genuine-from-a-scam)) | Verified business sender; RTB-registered badge; card or pay-by-bank option for the first payment |
| Deposits | 1,937 deposit-retention disputes in 2025 (18.74% of 10,334 RTB applications); no deposit protection scheme in force ([RTB Annual Report 2025](https://rtb.ie/wp-content/uploads/2026/11/RTB-Annual-Report-2025.pdf)) | Per-tenant deposit ledger; inventory with dated photos |
| Receipts and tax | Rent Tax Credit requires RTB registration where needed and the RT number "where applicable" ([Revenue](https://www.revenue.ie/en/personal-tax-credits-reliefs-and-exemptions/land-and-property/rent-credit/qualifying-conditions.aspx)) | Automatic receipts; annual statements |
| Bills | Service-charge disputes: a Galway complex raised its charge from €28 to €50 a week ([Irish Times](https://www.irishtimes.com/ireland/housing-planning/2025/09/30/galway-students-face-18-rise-in-accommodation-costs)); DCU budgets about €173 a month for bills ([DCU 2025/26](https://www.dcu.ie/sites/default/files/inline-files/cost-of-attending-university-2025.26-away-from-home.pdf)) | Bill upload and at-cost split |
| Nagging | Reviews punish reminders sent after payment or every day (§2.5) | Remind only when no bank match; cap frequency |
| Regulation | Among small landlords likely to sell, 36% cited regulation (2022 survey) ([RTB](https://rtb.ie/wp-content/uploads/2025/05/RTB-Summary-Report-13.12.23.V1.pdf)); the IPOA landlord body lobbies for the 1-3 vs 4+ split to be eased ([IPOA](https://ipoa.ie/give-smaller-landlords-a-reason-to-stay-ipoa-calls-for-rental-market-reset-in-budget-2027/)) | Compliance engine (§7) |

- Sources conflict on 2024 fraud losses (€617k in a 2025 Garda release vs about €660k in 2026 coverage); the 2025 figure above is consistent across sources.

**3.4 Channel habits**
- WhatsApp is Ireland's most-used network: 81% of online adults use it ([Reuters Institute DNR 2026](https://reutersinstitute.politics.ox.ac.uk/sites/default/files/2026-06/DNR%202026%20FINAL_2.pdf)). 91-99% of internet users aged 16-29 use instant messaging ([CSO 2025](https://www.cso.ie/en/releasesandpublications/ep/p-isshdcb/householddigitalconsumerbehaviour2025/internetactivities)).
- No survey of landlord-student WhatsApp use was found; validate in interviews (§10).

**3.5 Willingness to pay** (Dec 2026)
- **Irish software:** TenantSync €20-€199/month; propdesk €12/month; SmartRent €29-€89/month (§2).
- **Other spend:** IPOA landlord membership from €150 a year ([IPOA](https://ipoa.ie/)); RTB registration €40 per tenancy per year.
- **Agents:** roughly 6-10% of rent plus 23% VAT for management (forum evidence; unconfirmed).
- **Landlord economics:** 54% of small landlords' properties netted under €10,000 a year (2022 survey) ([RTB](https://rtb.ie/wp-content/uploads/2025/05/RTB-Summary-Report-13.12.23.V1.pdf)).
- **Tenants:** fees to pay rent are resented in reviews, and 89% already pay by free bank transfer (§9 on pricing).

## 4. Bank of Ireland integration

**Bottom line:** Yes, it is possible. BOI's PSD2 account-information API covers 365 Online and Business On Line and is free, but only licensed providers may call it, so connect through a licensed aggregator (TrueLayer first). Expect rent to show within hours (4 unattended refreshes a day) and landlords to re-consent every 90-180 days.

**4.1 What BOI's API gives you** (Republic of Ireland; checked Dec 2026)

| Item | Detail | Source |
|---|---|---|
| Standard and cost | UK Open Banking (OBIE) standard, not Berlin Group; account-information API v3.1.8 and v4.0 live for 365 Online and Business On Line (BOL); "no charge" for sandbox or production | [BOI API FAQ](https://www.bankofireland.com/api/developer/help/); [API matrix](https://eu1.anypoint.mulesoft.com/exchange/portals/bankofireland/pages/BOI%20APIs) |
| Data | Accounts, balances and transactions only; up to 1 year of history (credit cards: current cycle); no standing orders, statements or direct-debit lists in Ireland | [BOI sandbox notes](https://eu1.anypoint.mulesoft.com/exchange/portals/boi-sandbox/46c770d4-ee02-4f34-9970-b7df46521ad2/account-and-transaction/minor/4.0/pages/tlx-cq7/Important%20Information%20and%20Bank%20of%20Ireland's%20API%20Implementation/) |
| Payer details | Payer account, payer bank, transaction reference and bank transaction code are "not populated"; payer name and reference appear only in a free-text narrative, which is masked if it holds sensitive data | [AIS 4.0 examples](https://eu1.anypoint.mulesoft.com/exchange/portals/bankofireland/a52d35f4-6c7f-4e2a-97c2-2be7cd7d592c/account-information-services-api-40/minor/4.0/pages/Account%20and%20Transaction%20Information%20Examples/) |
| Refresh limit | No more than 4 calls per 24 h while the landlord is not using the app; unrestricted while they are | [AIS page](https://eu1.anypoint.mulesoft.com/exchange/portals/bankofireland/a52d35f4-6c7f-4e2a-97c2-2be7cd7d592c/account-and-transaction) |
| Re-consent | Developer docs: 180 days for Irish account-information access, in line with [EU rules since 25 Jul 2023](https://eur-lex.europa.eu/eli/reg_del/2022/2360/oj). BOI's customer page and developer FAQ still say "at least every 90 days". Sources conflict: plan for 90, hope for 180 | [AIS page](https://eu1.anypoint.mulesoft.com/exchange/portals/bankofireland/a52d35f4-6c7f-4e2a-97c2-2be7cd7d592c/account-and-transaction); [BOI help](https://www.bankofireland.com/accountaccess/help-roi/) |
| Alerts | No push when money arrives: event notifications cover only payments started through the API and consent revocation; BOI app alerts include no "money in" alert | [Event Notification](https://eu1.anypoint.mulesoft.com/exchange/portals/bankofireland/a52d35f4-6c7f-4e2a-97c2-2be7cd7d592c/event-notification-40/) |
| Who cannot connect | Customers using only a physical security key; BOL users until their administrator grants third-party access; credit-union accounts (exempt from offering access) | [BOI help](https://www.bankofireland.com/accountaccess/help-roi/); [Central Bank FAQ](https://www.centralbank.ie/regulation/psd2-overview/faq) |
| Reliability | Q3 2026: API uptime 99.98%, average response 213.55 ms, error rate 0.40% | [BOI performance](https://www.bankofireland.com/the-second-payment-services-directive/our-online-service-performance/) |
| Not offered in Ireland | Variable recurring payments (VRP), so no recurring "pay by bank" from BOI accounts | [API matrix](https://eu1.anypoint.mulesoft.com/exchange/portals/bankofireland/pages/BOI%20APIs) |

**4.2 Ways to get the data**

| Route | Cost | Time | Verdict |
|---|---|---|---|
| Licensed aggregator passes the data to the app with the landlord's explicit agreement ([EBA Q&A 2018_4098](https://www.eba.europa.eu/single-rule-book-qa/qna/view/publicId/2018_4098)) | Quote only (§4.4) | 4-8 weeks to MVP (estimate) | **Recommended** |
| Own Central Bank AISP registration | No application fee; ≥€150k professional indemnity cover a year (€200k if the SaaS shares the entity); board with independent directors; DORA ([Central Bank](https://www.centralbank.ie/regulation/how-we-regulate/authorisation/payment-authorisation); [EBA PII guidelines](https://www.eba.europa.eu/sites/default/files/documents/10180/1956339/49190ea4-ff21-4702-abd0-6cc2a3d75b22/Guidelines%20on%20PII%20under%20PSD2%20%28EBA-GL-2017-08%29_EN.pdf)) | 6-18+ months (3-month statutory clock from a complete file; the Central Bank warns it "can take over 12 months") | Only at scale; just 6 firms hold active AISP-only registrations in Ireland ([register, 1 Dec 2026](https://registers.centralbank.ie/DownloadsPage.aspx)) |
| Accounting-software feeds (Xero, QuickBooks) | Xero app tiers A$0-A$1,445/month ([Xero](https://developer.xero.com/pricing)) | n/a | **No:** Xero declined on 6 May 2026 to expose unreconciled bank lines ([Xero UserVoice](https://xero.uservoice.com/forums/5528-accounting-api/suggestions/2884040-reconcile-via-the-api)) |
| Statement upload (365 Online CSV of "recent" transactions; BOL 90-day CSV; PDF eStatements) | ~€0 | 1-3 weeks | **Fallback and backfill** ([BOL handbook](https://businessbanking.bankofireland.com/app/uploads/7504404-BOL-Customer-Handbook-Brand-update-June-2026-v1-FA.pdf)) |
| Screen-scraping or sharing bank logins | n/a | n/a | **Never:** unauthorised under PSD2 |

**4.3 Aggregators that reach BOI** (checked in each provider's own coverage data where public, 5 Dec 2026)

| Provider | BOI 365 | BOI BOL | Licence an unregulated startup can use | Re-consent (provider docs) | Notes |
|---|---|---|---|---|---|
| [TrueLayer](https://auth.truelayer.com/api/providers?country=ie) | ✓ "healthy" | ✓ "healthy" | Yes: TrueLayer (Ireland) Ltd, Central Bank of Ireland C433487 | ~90 days in EU | Only profiled aggregator with an Irish licence; EU still on Data API v1 (v3 UK-only); can add pay-by-bank later ([docs](https://docs.truelayer.com/docs/enable-your-users-to-connect-their-bank-account.md)) |
| [Yapily](https://docs.yapily.com/concepts/consent-lifecycle.md) | ✓ | ? | Yes: Yapily Connect UAB (Bank of Lithuania) | 180 days (EEA) | Fewer re-consents; BOI 365 under Yapily's own licence unconfirmed (docs show only the own-licence set-up); BOL support unconfirmed. Also change the row's BOI 365 cell from ✓ to ? |
| [Salt Edge](https://www.saltedge.com/backend/v1/providers?country_code=IE) | ✓ | ✓ | Yes, via Czech AISPs Spendee or BudgetBakers ([terms](https://www.saltedge.com/legal/partner_terms_of_use)) | Configurable | 30 Irish providers; daily refresh and callbacks; avoid its AIB screen-scraping connector |
| [Enable Banking](https://enablebanking.com/docs/faq) | ✓ named | ? | Yes (Finnish FIN-FSA); stated in its FAQ | 180 days | Free evaluation mode; no account-data webhooks; undisclosed monthly minimum ([terms](https://enablebanking.com/terms)) |
| [Tink](https://api.tink.com/api/v1/providers/IE) | ✓ | ◐ beta | Yes | 90 days | Auto-refresh about every 6 h; prices only for existing customers ([Tink](https://tink.com/pricing/)) |
| [Plaid](https://plaid.com/documents/eu_institution_coverage.csv) | ✓ | ✓ | Yes (Plaid B.V.) | Expiry flagged 7 days ahead | EU customers get custom plans only ([Plaid](https://plaid.com/docs/account/billing/)) |
| [GoCardless Bank Account Data](https://bankaccountdata.gocardless.com/new-signups-disabled) | ✓ | ✓ | **Closed to new sign-ups** (undated notice; reportedly since July 2025) | n/a | GoCardless is now part of Mollie (completed 1 Sep 2026) ([GoCardless](https://gocardless.com/blog/mollie-and-gocardless-combine/)) |
| [Token.io](https://token.io/coverage) | ✓ | ✗ | Yes | n/a | No BOI business accounts; enterprise focus |

**4.4 Cost**
- No BOI-capable aggregator publishes new-customer prices (Dec 2026); all route to sales.
- Benchmark only: finAPI's public list price (no Irish coverage) implies €260-€300/month for 100 connected users and €1,300-€1,500 for 1,000, i.e. about €2.60-€3 per user per month at 100 users, falling to €1.30-€1.50 at 1,000 ([finAPI](https://www.finapi.io/en/prices/)).
- Ask each vendor: price per connection, monthly minimum, set-up fee, contract term, and whether a re-consent counts as a new billable connection (§10).

**4.5 Irish-licensed alternatives and the regulatory horizon**
- **Fire.com** (Central Bank payment institution C58301) gives each landlord a unique Irish IBAN with "Lodgment Received" webhooks, for €10/month plus €0.29 per incoming transfer ([Fire pricing](https://www.fire.com/legal/business-pricing/)). Confirmation is instant, but rent lands in Fire, not BOI. Fire and NoFrixion are Irish-licensed firms with account-information permissions; their BOI coverage is unconfirmed.
- **EU Payment Services Regulation (PSR):** Parliament's plenary vote is scheduled for 14 Dec 2026, and it applies about 21 months after entry into force, so likely late 2028 (estimate). The aggregator, not the bank, will then run the 180-day re-consent, and banks must offer customers a dashboard to revoke access ([Council text](https://data.consilium.europa.eu/doc/document/ST-8543-2026-REV-1/en/pdf); [Parliament file](https://oeil.europarl.europa.eu/oeil/en/procedure-file?reference=2023/0210%28COD%29)).

## 5. Confirming rent: payment matching and collection rails

**Bottom line:** BOI sends only a free-text narrative per credit, so matching rests on a fixed per-tenant reference, learned payer names and a landlord review queue. For landlords who want certainty, add an optional collection mode through a regulated provider with the landlord as merchant; the platform must never hold rent in its own account.

**5.1 Reference scheme** (for rent paid straight into the landlord's BOI account)
- **One fixed reference per tenant (or per lease share), not per invoice.** BOI 365 saves the reference with the payee permanently and lets it change only for a once-off payment ([BOI FAQ](https://www.bankofireland.com/help-centre/faq/change-payee-reference-365-online)); standing orders also carry a fixed reference.
- **Letters and digits only** (BOI: "References should include only letters and numbers" ([BOI FAQ](https://bankofireland.com/help-centre/faq/what-is-a-payee-reference))), 8-10 characters with a check character, avoiding O/0 and I/1. Use separate prefixes for rent and deposit, plus a house-level reference for one student paying for the whole house.
- **Show the exact account name and IBAN with copy buttons.** Verification of Payee (live at BOI since 5 Oct 2025) warns payers when names do not match, and the banks' federation names "rent" as a payee label people must fix ([BOI VoP](https://personalbanking.bankofireland.com/ways-to-bank/mobile-banking/verification-of-payee-vop/); [BPFI](https://bpfi.ie/verification-of-payee-vop/)).
- **Warn BOI-banking students** that a new payee is capped at €1,000 a day for 48 hours, so add the landlord as a payee at least 2 days before paying a deposit plus first month ([BOI VoP](https://personalbanking.bankofireland.com/ways-to-bank/mobile-banking/verification-of-payee-vop/)).

**5.2 Matching cascade** (design recommendation)
1. Read credits only; skip reversals and own-account transfers.
2. **Reference hit:** a valid reference (check character verified) plus an amount within tolerance of an open charge is matched automatically.
3. **Learned payer:** a narrative the landlord has confirmed twice (e.g. a parent's name) maps to that tenant automatically.
4. **Name + amount + due window:** fuzzy name match against tenants, guarantors and known payers is shown as a suggestion only.
5. **Amount only:** a low-confidence suggestion.
6. **Unmatched queue:** the landlord assigns the payment and the system learns the payer. Every match stays reversible, with an audit trail.

| Edge case | Handling |
|---|---|
| Partial payment | Allocate to the oldest open charge; the remainder stays in arrears and triggers a nudge |
| Overpayment | Hold as tenant credit; apply to the next charge |
| One student pays for the whole house | House-level reference; split by lease shares or let the landlord split |
| Parent pays from own account | Payer alias per tenant; invite the parent to use the tenant's reference |
| Deposit and rent in one transfer | Split by the expected deposit amount; landlord confirms |
| Cash lodged at a branch or An Post | Usually no reference; goes to the suggestion queue |
| Zippay (bank app, phone-number transfers, up to €1,000/day) | Person-to-person only, no API; treat as a name-only credit ([BPFI](https://bpfi.ie/new-irish-mobile-payment-service-zippay-launches-this-week/)) |
| Reversal or recall | Undo the match; reopen the charge |

**Limits to be honest about**
- **Unknown narrative format:** how incoming SEPA credits from AIB, PTSB, Revolut, N26, bunq and Zippay appear in BOI's narrative is unpublished; the only sample is "Transaction processed on account XXXXXXXX". Test before building (§10).
- **Latency:** with 4 unattended polls a day (e.g. 07:00, 12:00, 17:00, 22:00), worst-case detection is about 5-9 hours; refresh instantly when the landlord opens the app.
- **Weekends:** SEPA Instant is the default for BOI 365 Online transfers where the payee's bank supports it, and lands within 10 seconds, 24/7, so rent can arrive at weekends; due-date logic must use booking times, not business days ([BOI SEPA Instant](https://personalbanking.bankofireland.com/ways-to-bank/mobile-banking/sepa-instant/)).
- **Human error:** typos and missing references will always need a review queue.

**5.3 Collection rails if the app collects rent** (Ireland, provider fees ex VAT, checked Dec 2026)

| Rail | Cost on €700 | Finality and speed | Irish coverage | Notes |
|---|---|---|---|---|
| SEPA Direct Debit: Stripe or Mollie | €0.35 | Confirmed after 6 business days (Stripe); payer can reclaim within 8 weeks without reason | Any SEPA account, including a parent's | Cheapest recurring rail; €3.50 per failed and €15 per disputed debit (Stripe) ([Stripe pricing](https://stripe.com/ie/pricing/local-payment-methods); [Stripe docs](https://docs.stripe.com/payments/sepa-debit)) |
| SEPA Direct Debit: GoCardless | €2.00 (1% + €0.20, capped at €2) | As above | Any SEPA account | Partner model pays landlords directly; now part of Mollie ([GoCardless](https://gocardless.com/en-ie/pricing/)) |
| Stripe Pay by Bank | €3.75 (0.5% + €0.25, capped at €5) | Instant; no chargeback process | BOI, PTSB, Revolut; **not AIB** | Good for deposit plus first month and "pay now" links ([Stripe Pay by Bank](https://docs.stripe.com/payments/pay-by-bank)) |
| Virtual IBAN per tenant (Stripe) | €3.50 (0.5%, capped at €5) | Push payment; not reversible | Any bank; standing orders keep working | First 1,000 virtual IBANs free, then €2 each ([Stripe bank transfers](https://docs.stripe.com/payments/bank-transfers)) |
| Landlord's own Fire account | €0.29 per transfer + €10/month | Instant webhook | Any bank | Per landlord or property; €50 per extra IBAN ([Fire](https://www.fire.com/legal/business-pricing/)) |
| Cards (Stripe, standard EEA) | €10.75 (1.5% + €0.25) | Chargebacks possible | All | Cannot be surcharged to tenants ([Stripe IE](https://stripe.com/ie/pricing)) |

- **Mollie Pay by Bank** (0.45% + €0.25) relaunched on GoCardless technology in Oct 2026 for the Netherlands and UK, with the rest of Europe planned for 2027; Irish coverage is unconfirmed ([The Paypers](https://thepaypers.com/payments/news/mollie-launches-pay-by-bank-following-gocardless-acquisition)).
- **No recurring pay-by-bank (VRP) for Irish payers;** recurring means direct debit, standing order or a monthly pay link.
- **Academic year per room** (9 monthly rents plus deposit, €700 each): Stripe direct debit plus Pay by Bank for the deposit ≈ €6.90; GoCardless ≈ €20; virtual IBAN ≈ €35; cards ≈ €107.50.
- **Monthly only:** semester lump sums are not lawful for private student houses (§7), so do not model them outside student-specific accommodation.

**5.4 Licensing perimeter** (needs Irish legal sign-off)
- **Money remittance:** taking rent into the platform's account and forwarding it is a payment service needing Central Bank authorisation ([PSD2 Art 4(22)](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32015L2366)). Holding client money for a fee also looks like letting-agent work under the PSRA (licence about €1,380 + €200; not re-verified) ([PSRA FAQ](https://www.psr.ie/consumers-information/faqs/)).
- **Stay a technical service provider:** make the landlord the merchant on Stripe Connect direct charges, where Stripe Technology Europe Ltd (a Central Bank e-money institution, C187865) is regulated ([Stripe terms](https://stripe.com/ie/legal/consumer/pay-by-bank-payment-initiation-services)), or use GoCardless's partner model.
- **The commercial-agent exemption narrows** under the PSR (agents for one side only, with real scope to negotiate), so a rent SaaS should not rely on it ([Council text](https://data.consilium.europa.eu/doc/document/ST-8543-2026-REV-1/en/pdf)).
- **No stored balances:** a platform "tenant wallet" or held deposit balance would be e-money (licence with €350,000 initial capital today) ([S.I. 183/2011](https://www.irishstatutebook.ie/eli/2011/si/183/made/en/print)).
- **No surcharging:** fees on SEPA transfers, direct debits and EEA consumer cards cannot be passed to tenants ([PSD2 Art 62(4)](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32015L2366)).
- **Avoid add-on fees:** Stripe Billing (0.7%) and Invoicing (0.4%); schedule debits with the app's own scheduler.

## 6. Messaging: WhatsApp and alternatives

**Bottom line:** WhatsApp works, but only through Meta's official WhatsApp Business Platform (Cloud API). A reminder to an Irish number costs €0.0142, charged even inside the 24-hour reply window since 1 Oct 2026. The app must run its own scheduler and send house notices as one-to-one messages, because the Groups API needs a blue tick and caps groups at 8.

**6.1 Rules that shape the feature** (Meta docs, checked Dec 2026)
- **Templates:** outside a 24-hour window opened by the tenant, only pre-approved templates can be sent. Rent reminders fit the "utility" category; Meta's own example is a payment reminder. Mixed or promotional content is billed as marketing, and Meta can reclassify templates on 1 day's notice ([categorisation](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/template-categorization)). Bin-day and meter-reading notices probably qualify as utility, but test them (§10).
- **Opt-in:** tenants must opt in to messages from a named business; honour opt-outs on or off WhatsApp ([opt-in](https://developers.facebook.com/documentation/business-messaging/whatsapp/getting-opt-in)).
- **Volume limits:** an unverified business can message 250 unique people per 24 hours; Meta Business Verification lifts this to 2,000, then it scales automatically ([limits](https://developers.facebook.com/documentation/business-messaging/whatsapp/messaging-limits)). Rent reminders all fire on the same day, so verify early.
- **No scheduling:** the Cloud API has none. Build a scheduler (Europe/Dublin time, quiet hours) or use Twilio, which schedules 15 minutes to 35 days ahead ([Twilio](https://www.twilio.com/docs/messaging/features/message-scheduling)).
- **Groups:** the Groups API is open only to Official Business Accounts (blue tick: 30+ days on the platform, Business Verification, approved name), allows at most 8 participants, joins by invite link only, supports no buttons and bills per participant ([Groups](https://developers.facebook.com/documentation/business-messaging/whatsapp/groups/); [blue tick](https://developers.facebook.com/documentation/business-messaging/whatsapp/official-business-accounts/)). One-to-one fan-out costs the same, keeps buttons and keeps housemates' numbers private.
- **Buttons and documents:** use at most 3 buttons ("I've paid", "Report a problem", "Pay now" link); with more than 3, WhatsApp shows 2 and hides the rest behind "See all options" ([components](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/components)). PDFs up to 100 MB (receipts, leases) and delivery/read webhooks for the audit log.
- **Content limits:** "debt collection" is a prohibited service, so arrears messages must stay factual reminders. Automated replies need a human escalation path ([policy](https://whatsappbusiness.com/policy/)). The general-purpose AI-chatbot ban does not currently apply in the EEA, after European Commission interim measures in June 2026 ([EC](https://ec.europa.eu/commission/presscorner/api/files/document/print/en/ip_26_1276/IP_26_1276_EN.pdf)); task-specific bots were always allowed.
- **The founder's Selenium/WhatsApp Web script:** unofficial automation breaches WhatsApp's terms; accounts can be banned and WhatsApp says it takes legal action against bulk or automated messaging ([WhatsApp FAQ](https://faq.whatsapp.com/5957850900902049/?locale=en_US)). Fine as a personal tool; never as the product.

**6.2 Price per delivered message to Irish (+353) numbers** (Meta EUR list rates from 1 Oct 2026; unchanged on the 1 Jan 2027 card) ([Meta pricing](https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing))

| Category | Price | Notes |
|---|---|---|
| Utility template (rent due, receipt, bin day) | €0.0142 | Charged inside and outside the 24-hour window since 1 Oct 2026 |
| Marketing template | €0.049 | Avoid; also needs ePrivacy consent |
| Free-form reply inside the window | First 1,000 per number per month free, then €0.0142 | Without a payment method on file, replies stop after the free tier |
| Tenant with a foreign number | That country's rate | e.g. UK utility €0.0182, Germany €0.0456 |

- Meta's public marketing page still says in-window utility messages are free; the developer docs and rate cards above are authoritative.

**6.3 How a SaaS connects**

| Model | How it works | Requirements | Pros | Cons |
|---|---|---|---|---|
| A. One platform number (start here) | SaaS-branded number; landlord named in the message body | Meta Business Verification for >250 recipients a day; no App Review needed for your own account ([permissions](https://developers.facebook.com/documentation/business-messaging/whatsapp/permissions)) | Fastest; one set of templates | All landlords share one quality rating; Meta's terms ban registering accounts "on behalf of" others, so present it as the SaaS's own service ([terms](https://www.facebook.com/legal/Meta-Terms-for-WhatsApp-Business-Platform)); confirm acceptability with Meta |
| B. Landlord's own number (later, premium) | Meta Tech Provider with Embedded Signup v4; landlord can keep the WhatsApp Business app on the same number ("coexistence") | Business Verification, App Review (2 videos), advanced access; 10 new landlords per 7 days until fully verified, then 200; each landlord adds a card ([Embedded Signup](https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/overview.md)) | Landlord's brand; risk isolated; Meta bills landlords directly | Facebook login and card friction; coexistence drops if the landlord's phone is inactive ~14 days ([coexistence](https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/onboarding-business-app-users)) |
| C. Through a provider (BSP) | Twilio or 360dialog in between | Twilio adds $0.005 per message ([Twilio](https://www.twilio.com/en-us/whatsapp/pricing)); 360dialog €49/number/month or partner plans €250-€1,000/month plus €15-€49 per channel ([360dialog](https://360dialog.com/pricing)) | One API for WhatsApp, SMS and scheduling | Extra fees; little value at small scale except Twilio's tooling |

**6.4 Channel comparison** (cost per message to Irish numbers, Dec 2026)

| Channel | Cost | Reach | Scheduling | Use for |
|---|---|---|---|---|
| WhatsApp, Cloud API direct | €0.0142 | 81% of Irish online adults (§3.4) | App | Primary reminders and house notices |
| WhatsApp via Twilio | ~$0.0221 | Same | Built in | Fastest build, with SMS fallback |
| WhatsApp via Infobip | €0.019994 all-in ([Infobip](https://www.infobip.com/whatsapp-business/pricing)) | Same | Platform | Enterprise option |
| SMS via a ComReg-compliant provider | ~€0.06-€0.08 per 160 characters (Twilio $0.0779; Esendex Ireland bundles €0.059-€0.12) ([Twilio](https://www.twilio.com/en-us/sms/pricing/ie); [Esendex](https://www.esendex.ie/pricing)) | Universal on Irish SIMs | Provider or app | Fallback for failed or urgent messages |
| Email | ~€0.0001 (Amazon SES $0.10-$0.16 per 1,000) ([SES](https://aws.amazon.com/ses/pricing/)) | Universal | App | Receipts, statements, statutory notices |
| Web push from a web app | €0 | iPhone only if added to the Home Screen ([WebKit](https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/)) | App | Optional nudges |
| RCS business messaging | $0.0779-$0.1792 | Android only; no Irish carrier offers RCS on iPhone ([Apple](https://support.apple.com/en-ie/108048)) | Provider | Later, if at all |
| WhatsApp Business app (manual) | Free | High | No | Landlords with 1-2 houses only |

- **SMS sender IDs:** branded (alphanumeric) senders must be registered with ComReg (free; sole traders eligible). Unregistered IDs have been relabelled "Likely Scam" since 3 Jul 2025 ([ComReg](https://www.comreg.ie/industry/electronic-communications/nuisance-communications/sms-sender-id-registry/)). Register one platform sender ID; IDs cannot be sub-assigned to landlords ([rules](https://www.comreg.ie/media/2026/02/SMS-Sender-ID-Registry-Rules-Of-Registration-Version-2.0-27-02-2026.pdf)).
- **Cheap EU SMS gateways** (€0.042-€0.05) are not on ComReg's list of compliant providers, so branded messages may be overwritten ([ComReg index](https://www.comreg.ie/industry/electronic-communications/nuisance-communications/sms-sender-id-registry/sender-id-conformity-index/)). Twilio replies work only from some Irish networks, not eir or Three ([Twilio](https://www.twilio.com/en-us/guidelines/ie/sms)).

**6.5 Cost example:** 1 landlord, 10 houses, 50 tenants, 8 messages each a month = 400 messages.
- WhatsApp direct: 400 × €0.0142 = **€5.68/month**. Via Twilio ≈ €7.75; via Infobip €8.00; SMS only ≈ €24-€32.
- Recommended blend (WhatsApp, 10% SMS fallback, email copies): **≈ €8.30/month, about €0.17 per tenant**.
- At 100 such landlords: about €568/month in Meta fees, before any SMS.

**6.6 Compliance**
- **ePrivacy (S.I. 336/2011):** rent, bin and inspection reminders are service messages, not direct marketing, so no marketing consent is needed (legal inference). Never add offers to them: marketing inside a service SMS needs consent, and each message is a separate offence ([S.I. 336/2011](https://www.irishstatutebook.ie/eli/2011/si/336/made/en/print)).
- **GDPR:** the landlord is controller, the SaaS processor, Meta a sub-processor. Let each tenant choose WhatsApp, SMS or email.
- **Statutory notices:** since 1 Mar 2026 notices may be served by email or another "electronic contact point" if the system records sending ([RTA s.6](https://revisedacts.lawreform.ie/eli/2004/act/27/section/6/revised/en/html)). Whether WhatsApp qualifies is untested, so serve formal notices by email plus the portal; WhatsApp carries a courtesy copy.
- **Quiet hours:** none in statute; default to 09:00-20:00 Dublin time, with no overdue reminders on Sundays.

## 7. Irish rules that shape the product

**Bottom line:** Bill rent monthly, cap upfront money at one month's deposit plus one month's rent, give every new tenancy a rent-setting notice with 3 Rent Register comparables, and track the 6-month point after which tenants gain security of tenure. Whether room-by-room leases make a landlord "large" is an open legal question. All of this needs solicitor sign-off before it becomes a rules engine.

**7.1 Which regime applies**
- **Most student houses are ordinary private tenancies.** The RTB: "Simply renting a private property (a room or apartment) to a student does not make the tenancy an SSA" ([RTB SSA page](https://rtb.ie/renting/types-of-tenancies/student-specific-accommodation/)). Student-specific accommodation (SSA) covers purpose-built or designated buildings; whether a house let only to students can qualify is an open question.
- **Digs** (a room in the landlord's own home) are licences outside the Residential Tenancies Act: no RTB registration or rent control. Calling a room let a "licence" does not make it one where the landlord does not live there ([RTB](https://rtb.ie/register-tenancies/register-a-tenancy/who-should-register/)).
- **Rules depend on the tenancy's start date** (before or after 1 Mar 2026), so rules must be effective-dated.

**7.2 Money rules**

| Rule | What the app must do | Source |
|---|---|---|
| Deposit ≤ 1 month's rent and advance rent ≤ 1 month to secure a tenancy, nothing else (including utility advances or holding fees); no agreement may require more than 1 month in advance during the tenancy | Monthly schedules only; validator blocks larger deposits, advances and semester or term invoicing | [RTA s.19B](https://revisedacts.lawreform.ie/eli/2004/act/27/section/19B/revised/en/html); [RTB Student Handbook](https://rtb.ie/wp-content/uploads/2026/08/Student-Renting-Handbook-WEB-English.pdf) |
| Only exception: an SSA tenant who chooses to pay more, with the landlord's agreement, where rent and tuition go to the same provider (since 19 Jul 2024) | Not available to private landlords; hard block with explanation | [RTA s.19B](https://revisedacts.lawreform.ie/eli/2004/act/27/section/19B/revised/en/html) |
| Rent cap from 1 Mar 2026: the lower of 2% a year (pro rata) and CPI; reviews once per 12 months with 90 days' notice; no review at all in a tenancy's first 12 months | Academic-year tenancies never get a review; rent is set fresh for each new tenancy | [RTA s.19](https://revisedacts.lawreform.ie/eli/2004/act/27/section/19/revised/en/html); [RTA s.20](https://revisedacts.lawreform.ie/eli/2004/act/27/section/20/revised/en/html) |
| Market reset only if the last tenancy ended by tenant choice, tenant breach or unsuitability, after 2 years' vacancy, or at the 6-year point; not after a landlord's no-fault ending, even in the first 6 months | Keep a "rent chain" per dwelling; capture tenant-served notices. Unclear whether a fixed term simply expiring counts as tenant choice | [RTB](https://rtb.ie/renting/rental-law-changes-from-1-march/); [Act 3/2026](https://data.oireachtas.ie/ie/oireachtas/act/2026/3/eng/enacted/a0326.pdf) |
| Rent-setting notice for every tenancy created from 1 Mar 2026, with rent and RT numbers of 3 comparable dwellings from the RTB Rent Register; to the tenant at the start and to the RTB within 1 month (since 14 Sep 2026) | Generate the notice; store the comparables search. The Register has no room or shared-house type, so comparables for a single room are unclear | [RTA s.12](https://revisedacts.lawreform.ie/eli/2004/act/27/section/12/revised/en/html); [Rent Register](https://rtb.ie/rtb-rent-register/) |
| Utility "service charges" must be in the agreement; if billed separately they rise only with actual cost; if included in rent the total is rent-capped; never upfront | Keep rent and utilities separate in the ledger; recharge at cost with the bill attached | [RTB Student Handbook](https://rtb.ie/wp-content/uploads/2026/08/Student-Renting-Handbook-WEB-English.pdf) |
| Rent book, receipt or statement for rent and other payments (e.g. utilities) | Automatic receipts and statements (whether a portal statement fully satisfies the 1993 Regulations is unconfirmed) | [RTB sample agreement](https://rtb.ie/wp-content/uploads/2026/03/Sample-Private-Residential-Tenancy-Agreement_Updated-March-2026.pdf) |
| Deposit returned "promptly"; deductions only for arrears, damage beyond wear and tear, unpaid utility bills or insufficient notice; no deposit protection scheme in force | Per-tenant deposit ledger; itemised deductions with photos | [RTB deposits](https://rtb.ie/renting/rights-responsibilities/security-deposits/) |

**7.3 Tenure and notices** (tenancies created from 1 Mar 2026)
- **First 6 months:** any landlord can end the tenancy for any reason, with 90-120 days' notice (the 120-day maximum comes from RTB guidance; its statutory basis is unconfirmed). A fixed term cannot be ended before its agreed end date without a breach ([RTB](https://rtb.ie/renting/tenants-right-to-stay-in-a-rented-property/)).
- **After 6 months, security of tenure:**
  - small landlords (not a company, 1-3 tenancies on the day notice is served) run a 6-year cycle with limited extra grounds (hardship sale, own or family use);
  - large landlords (a company or 4+ tenancies) can end a tenancy only for breach or unsuitability ([RTA s.35B](https://revisedacts.lawreform.ie/eli/2004/act/27/section/35B/revised/en/html)).
- **Consequence for a Sept-May lease** (research inference): to end it without grounds, serve notice before the 6-month point (about February). A 12-month fixed term usually cannot be ended at expiry by a large landlord unless the tenants choose to leave.
- **Open question, not settled:** do separate room leases in an ordinary shared house count as separate tenancies towards the 4-tenancy test? The RTB's "4 tenancies in one building" answer covers buildings "sub-divided to create separate, self-contained units", and the same page says "a landlord can only grant one lease or tenancy over a self-contained dwelling at one time" ([RTB](https://rtb.ie/renting/rental-law-changes-from-1-march/); [RTA s.4](https://revisedacts.lawreform.ie/eli/2004/act/27/section/4/revised/en/html)). Default the product to joint leases; offer room leases only after legal advice.
- **Deadlines with invalidity traps:**
  - Notice of Termination copy to the RTB within 7 days (since 14 Sep 2026; same day from 1 Mar), or the notice is invalid ([RTA s.62](https://revisedacts.lawreform.ie/eli/2004/act/27/section/62/revised/en/html)).
  - Rent arrears: a written warning to the tenant and the RTB; 28 days run from the later receipt, then a 28-day notice ([RTA s.67](https://revisedacts.lawreform.ie/eli/2004/act/27/section/67/revised/en/html)).
- **Notice periods:** landlord 90 days under 6 months, 152 days at 6-12 months; tenant 28 days under 6 months, 35 days at 6-12 months ([RTA s.66](https://revisedacts.lawreform.ie/eli/2004/act/27/section/66/revised/en/html)).
- **Service:** email or another "electronic contact point" with a sending record has been valid since 1 Mar 2026 ([RTA s.6](https://revisedacts.lawreform.ie/eli/2004/act/27/section/6/revised/en/html)). The RTB recommends email with the tenant's written consent and advises against posting termination notices ([RTB guide](https://rtb.ie/renting/ending-a-tenancy/notice-of-termination-guide/)). WhatsApp is untested.
- **SSA only:** terms of at most 41 weeks unless the student asks for longer; students can leave between 1 May and 1 Oct with 28 days' notice; no market reset before 1 Mar 2029.
- **Sources disagree:** several RTB pages still show superseded rules (same-day RTB copies, BER "+7 levels"); the statute as revised to Sept 2026 should drive the rules engine.

**7.4 RTB administration and enforcement**
- **Registration:** within 1 month of the start, then every year. €40 per tenancy per year; €170 composite fee for up to 10 tenancies in the same building registered together on time (the RTB's fee table says '10 or more properties'; confirm with the RTB); late fee €10 a month; no fee for a further registration of the same dwelling within 12 months if filed within a month of the new tenancy ([RTB fees](https://rtb.ie/register-tenancies/register-a-tenancy/registration-fees/)).
- **No API:** registration is an 8-step online wizard or paper form, so the app can only pre-fill, remind and keep evidence ([RTB](https://rtb.ie/register-tenancies/register-a-tenancy/how-to-register/)).
- **Fixed payment notices since 14 Sep 2026:** €100, or €200 for rent breaches, for six breaches including not registering and not giving a rent-setting notice ([RTB news](https://rtb.ie/about/news/important-changes-to-rental-law-from-14-september-2026/)).
- **Public hearings:** adjudication hearings are now public, and reports name parties and the address.
- **Sanctions and damages:** RTB sanctions up to €15,000 plus €15,000 costs; adjudicators can award damages up to €20,000 ([RTB Student Handbook](https://rtb.ie/wp-content/uploads/2026/08/Student-Renting-Handbook-WEB-English.pdf)).
- **Disputes 2025:** 10,334 applications; deposit retention 18.74%, Notice of Termination validity 17.45% ([RTB Annual Report 2025](https://rtb.ie/wp-content/uploads/2026/11/RTB-Annual-Report-2025.pdf)).

**7.5 Tax, data, consumer and other rules**

| Area | Rule (Dec 2026) | Product hook |
|---|---|---|
| Rent Tax Credit | €500 per person (2022-23), then €1,000 (€2,000 jointly assessed) for 2024-2028. Parents can claim for a child under 23 at course start; digs qualify; landlord must not be related; RT number needed "where applicable" ([Revenue](https://www.revenue.ie/en/personal-tax-credits-reliefs-and-exemptions/land-and-property/rent-credit/used-by-child.aspx)). €1,150 / €2,300 for 2027-2028 is proposed in the Finance (No. 2) Bill 2026, which had passed the Dáil but was not law on 5 Dec 2026 ([Oireachtas](https://api.oireachtas.ie/v1/legislation?bill_year=2026&bill_no=98)) | Annual statement per payer and calendar year with the RT number; rent separated from utilities and deposit, which do not qualify |
| Landlord reliefs | Mortgage interest deductible only while RTB-registered; RPRIR relief up to €1,000 (2026 and 2027) needs RTB-registered tenancies on 31 Dec, clawed back on holiday use ([Revenue RPRIR](https://www.revenue.ie/en/personal-tax-credits-reliefs-and-exemptions/land-and-property/rprir/clawback.aspx)) | Registration status drives tax warnings |
| Non-resident landlords | Each tenant must withhold 20% and file a notification with Revenue ([Revenue TDM](https://www.revenue.ie/en/tax-professionals/tdm/income-tax-capital-gains-tax-corporation-tax/part-45/45-01-04a.pdf)) | Flag and guide; never act as collection agent |
| Stamp duty | Residential leases are exempt only if annual rent is ≤ €50,000; a joint lease on a large house can exceed this (1% duty) ([Revenue](https://www.revenue.ie/en/property/stamp-duty/leases/residential-houses-and-apartments.aspx)) | Alert above €50,000 a year |
| Data protection | DPC: no PPSN, ID, bank statements or references from applicants before an offer; PPSN only for RTB registration (the RTB treats tenant PPSN as optional); delete references after move-in ([DPC](https://www.dataprotection.ie/en/dpc-guidance/requesting-personal-data-prospective-tenants)) | Staged application funnel; landlord = controller, SaaS = processor |
| Consumer law | Unfair-terms rules (Consumer Rights Act 2022 Part 6) apply to leases; no 14-day cooling-off for residential lettings ([CRA s.97](https://revisedacts.lawreform.ie/eli/2022/act/37/section/97/revised/en/html)) | Lint lease clauses |
| E-signatures | The RTB's March 2026 template allows electronic signing (clause 45). Leases of a year or less need no written form ([Deasy's Act s.4](https://www.irishstatutebook.ie/eli/1860/act/154/section/4/enacted/en/html)), but the Electronic Commerce Act carve-out for creating leasehold interests means a solicitor's opinion is advised ([ECA s.10](https://revisedacts.lawreform.ie/eli/2000/act/27/section/10/revised/en/html)) | E-sign with consent and audit trail; wet-ink fallback for terms over a year |
| Utilities resale | No CRU landlord-resale rule found; a 2022 electricity licence category for buying "not for own use" is a residual risk ([ERA s.14](https://revisedacts.lawreform.ie/eli/1999/act/23/section/14/revised/en/html)) | Recharge at cost only |
| Summer lets | Holiday lets are outside the Act. Fáilte Ireland's short-term letting register (stays of up to 21 nights) opened on 2 Dec 2026: €25 per unit, numbers in adverts from 2 Feb 2027 ([Fáilte Ireland](https://www.failteireland.ie/en/press-releases/short-term-letting-register)). The Short-Term Letting and Tourism Act 2026 (signed 29 Nov 2026) also makes it an offence to offer "limited stays in student-specific accommodation" outside term unless registered (commencement order pending as of 5 Dec 2026) ([Act](https://data.oireachtas.ie/ie/oireachtas/act/2026/40/eng/enacted/a4026.pdf)) | Later feature; check before marketing summer lets |
| Equal Status | No "No HAP" adverts; "students only" or gender filters carry risk ([ESA s.6](https://revisedacts.lawreform.ie/eli/2000/act/8/section/6/revised/en/html)) | Listing linter |
| TV licence and bins | €160 per premises; arguably one per house on a joint lease and one per room with a TV on room leases (inference) ([TV licence](https://www.tvlicence.ie/home/general-faqs.html)); households must use an authorised waste collector ([mywaste](https://mywaste.ie/dispose-waste/at-home/household-waste-byelaws/)) | Lease clause allocating responsibility; bin-day reminders |

## 8. Supporting building blocks

**Bottom line:** Buy e-signing (BoldSign or DocuSeal) and ID checks (Stripe Identity, €1.25 each); build inventory, repairs, the utilities split and receipts in-house, because no Irish or RTB-specific tools exist for them.

**8.1 Build or buy** (prices checked Dec 2026)

| Block | Best options and prices | Irish fit | Recommendation |
|---|---|---|---|
| E-signing (embedded) | [BoldSign](https://boldsign.com/esignature-api-pricing/): $30/mo incl. 40 envelopes, then $0.75; EU hosting. [DocuSeal](https://www.docuseal.com/pricing): $0.20 per signed document plus one $20/mo seat; EU cloud in Dublin; qualified signatures $2-$4 | Good; the RTB template allows e-signing (clause 45) | **Buy** DocuSeal or BoldSign (≈ $330-$360 a year for ~450 envelopes (more if signings bunch beyond BoldSign's 40 a month)); add an audit trail (signer email/SMS code, IP, timestamps) as PSRA guidance expects ([PSRA](https://www.psr.ie/wp-content/uploads/2022/10/Use-of-Electronic-Signatures-1022.pdf)) |
| E-signing to avoid | [DocuSign](https://ecom.docusign.com/plans-and-pricing/developer) embeds signing only on its custom Enhanced plan (5-user minimum); [Dropbox Sign](https://sign.dropbox.com/products/dropbox-sign-api/pricing) from $250/mo, EU storage only on Premium | Poor value | Skip unless a customer insists |
| ID verification | [Stripe Identity](https://stripe.com/ie/identity) €1.25 per check, first 50 free (Irish public beta); Veriff from $0.80 ($49/mo minimum); Sumsub $1.35 ($149 minimum) | Good | **Buy** Stripe Identity, only after an offer is made (DPC rules, §7) |
| Credit checks and guarantors | Landlords cannot access the Central Credit Register (borrower consent route €12.70) ([CCR](https://www.centralcreditregister.ie/borrower-area/help-and-faq/)); RTB dispute outcomes are searchable; [Housing Hand](https://housinghand.com/help-and-advice/how-much-does-the-irish-guarantor-service-cost-) is the only Irish guarantor service found (€25 onboarding, from €43/month) | Thin | **Build** a light applicant pack: ID check, reference links, guarantor e-sign, optional Housing Hand referral |
| Inventory and condition reports | UK tools only: InventoryBase £35/mo ([pricing](https://www.inventorybase.co.uk/pricing)); Property Inspect from $49/mo with US and Ireland data residency ([pricing](https://www.propertyinspect.com/pricing/)) | None RTB-specific | **Build:** dated, time-stamped photos, tenant comments and e-sign, side-by-side check-out; export an "RTB evidence pack" ([RTB evidence guide](https://rtb.ie/disputes/guide-to-evidence/)) |
| Repairs | [Fixflo](https://www.fixflo.com/pricing): 50-property minimum plus £75/mo; Arthur in GBP | Over-sized | **Build** tickets with photos and status, reported via WhatsApp "Report a problem" |
| Bill splitting | [Splitwise](https://dev.splitwise.com/) API is non-commercial without a licence; UK bills-included services (Split the Bills, UniHomes) have no Irish equivalent | Gap | **Build** a house utility ledger |

**8.2 Utilities in shared student houses**
- **How it works today:** bills are usually extra to rent and shared between housemates ([UL guidance](https://www.ul.ie/accommodation/private-accommodation)). The RTB template has tick-boxes for who pays electricity, gas, internet and refuse, plus a split arrangement ([RTB template](https://rtb.ie/wp-content/uploads/2026/03/Sample-Private-Residential-Tenancy-Agreement_Updated-March-2026.pdf)).
- **Prepay electricity:**
  - Tenants need no landlord permission for Smart Pay-As-You-Go; suppliers send balance alerts to only one extra household member ([CRU handbook](https://www.cru.ie/publications/27207/)). The app can fan low-balance alerts out to the whole house.
  - PrepayPower has a landlord programme: credit mode with a monthly invoice during vacancy, then hand-over to the new tenant ([PrepayPower](https://www.prepaypower.ie/support/property-professional-support/vacant-property)). It charges 45.04c a day with a 12-month minimum term ([pricing](https://www.prepaypower.ie/why-switch/pricing)); Pinergy charges 41c a day ex VAT on a 12-month contract ([Pinergy](https://pinergy.ie/home-electricity/pay-as-you-go/)). Both terms clash with 9-month leases.
  - Electric Ireland's smart prepay tariff shows no daily prepay charge or minimum term ([Electric Ireland](https://www.electricireland.ie/residential/electricity-and-gas/smart-prepay)).
- **Smart-meter data:** ESB Networks lets only the account holder download up to 2 years of usage; there is no third-party API ([ESB Networks](https://www.esbnetworks.ie/services/manage-my-meter/view-my-smart-meter-usage)). Let the account holder upload the file instead.
- **Rules:** recharge at actual cost with the bill attached; never ask for utilities upfront (§7).

**8.3 Documents and receipts**
- **Per-tenancy vault:** lease, inventory, certificates, receipts and notices. Revenue expects business records to be kept for 6 years ([Revenue](https://www.revenue.ie/en/starting-a-business/starting-a-business/keeping-records.aspx)).
- **Receipts:** an automatic receipt for every matched payment, with amount, purpose, date and period.
- **Annual statement:** one per tenant and per payer, carrying the RT number for the Rent Tax Credit (§7).
- **Hosting:** in Ireland or the EU.

## 9. Where the app can win

**Bottom line:** Win on the combination nobody offers: bank-confirmed rent in the landlord's own BOI account, per-student shares on a joint lease, scheduled WhatsApp to tenants and whole houses, and the 2026 Irish rules built in, priced for 2-15-house landlords below TenantSync's €99 open-banking plan.

**9.1 Gaps and how to fill them**

| Gap | Evidence | How the app fills it |
|---|---|---|
| Affordable BOI rent confirmation for small landlords | TenantSync open banking from €99/mo, one account (unconfirmed); Rentalize €2,450/mo; other Irish tools are manual; accounting feeds don't confirm rent per tenant (§2, §4) | Aggregator feed included in the base price; reference scheme, learned payers and review queue (§5) |
| Per-student shares on one joint lease, often paid by parents | TenantSync's student module (€99+) gives each room its own payment reference, matches transfers to rooms by open banking and lets a parent be the payer, but it models room lets, not shares of one joint lease; TurboTenant only added it in Oct 2026 (US, web only); parents pay most undergraduates' accommodation costs (§2, §3) | Lease → charges → per-payer shares; house-level and per-person arrears; private one-to-one nudges, never house-wide shaming |
| Scheduled WhatsApp to individuals and whole houses | No Irish product reviewed lets landlords schedule WhatsApp messages (Tenabl automates late-rent reminders only); ZenRent (UK) sends automated rent reminders; Arthur and COHO schedule only in their own channels (§2) | Official Cloud API, utility templates, app scheduler with quiet hours, one-to-one house fan-out, "I've paid" button, delivery log, SMS/email fallback (§6) |
| Irish 2026 compliance | No tool reviewed generates the rent-setting notice; the RTB has no API; €100-€200 fixed penalties and public hearings since 14 Sep 2026 (§7) | 6-month clock, rent chain, rent-setting notice pack, RTB registration co-pilot, 7-day termination-copy tracker |
| Utilities in shared houses | No Irish bill-splitting or bills-included provider; the RTB requires at-cost charges and nothing upfront; suppliers alert only one extra household member (§7, §8) | Bill upload, split rules, meter-reading photos, at-cost receipts, house-wide low-balance alerts |
| Receipts and tax statements | Parents can claim the Rent Tax Credit with the RT number; Revenue says landlords should give tenants their name, address, tax reference and RTB number at the start of the tenancy (Revenue TDM 15-01-11A) | Automatic receipts; annual statement per payer with the RT number |
| Deposit disputes | 1,937 deposit disputes in 2025; no deposit protection scheme (§3) | Per-tenant deposit ledger; dated-photo inventory; itemised deductions |
| Trust and scams | Gardaí and the CCPC warn against WhatsApp-only landlords and bank-transfer deposits; 399 fraud reports in 2025 (§3) | Verified business sender, visible RTB registration, card or pay-by-bank option for the first payment |

**9.2 Positioning**

> For Irish landlords who let student houses room by room, the app confirms each student's rent straight from your Bank of Ireland account and messages tenants on WhatsApp on schedule.
> Unlike TenantSync or an accounting package, it is built for joint leases with per-student shares, scheduled WhatsApp to tenants and whole houses, and the 2026 RTB rules, at a small-landlord price.

**9.3 Candidate MVP scope** (priority order)

| Priority | Feature | Evidence |
|---|---|---|
| Must | BOI connection through a licensed aggregator (credits only, 4 polls a day plus refresh on open, re-consent reminders); CSV/PDF upload fallback | Founder's must-have; BOI limits (§4) |
| Must | Per-tenant references, matching cascade, review queue, learned payer names | BOI sends narrative only; parents pay (§3, §5) |
| Must | Joint-lease model with per-student shares; room leases behind a flag pending legal advice | Open tenancy-count question (§7) |
| Must | Monthly schedules; deposit and advance-rent validator | RTA s.19B (§7) |
| Must | WhatsApp utility templates from one platform number; scheduler, quiet hours, house fan-out, ≤3 buttons, delivery log; email copies; SMS fallback for urgent messages | Founder's must-have; Meta rules (§6) |
| Must | Tenant and parent portal by magic link, no app install; automatic receipts and annual statements | Tenant reviews object to forced app flows and ID/selfie loops (Goodlord, TurboTenant); Rent Tax Credit (§7) |
| Must | RTB calendar: registration, rent-setting notice pack, 6-month clock, 7-day notice copy | 2026 rules and penalties (§7) |
| Should | E-signed RTB-template lease with audit trail | RTB clause 45; cheap APIs (§8) |
| Should | Utilities ledger with bill upload and at-cost split | No Irish provider (§8) |
| Should | Deposit ledger and check-in/check-out inventory | Deposit disputes (§3) |
| Should | Repairs via WhatsApp "Report a problem" | Lettie, Lanten and TenantSync show demand (§2) |
| Should | Arrears workflow up to the statutory warning to tenant and RTB | RTA s.67 (§7) |
| Later | Optional collection mode on Stripe Connect (direct debit, Pay by Bank, virtual IBAN) | Certainty without holding funds (§5) |
| Later | "Use your own WhatsApp number" via Tech Provider and coexistence | Meta onboarding limits (§6) |
| Later | Digs-host mode and all room-let landlords | Market size (§3) |
| Later | Applicant pack (ID check, guarantor e-sign); Xero/QuickBooks export; summer-let register numbers | §7, §8 |

**9.4 Pricing hypothesis** (to test in interviews, §10)
- **What Irish landlords pay now (Dec 2026):** TenantSync €20/month without open banking and €99 with it; propdesk €12/month; SmartRent €29-€89; NestHub €5-€99; Rentalize from €695 (§2).
- **Comparable plans abroad:** ZenRent £19.99 including WhatsApp; COHO £2.50 per room; agents typically take 6-10% of rent plus VAT (unconfirmed) (§2, §3).
- **TenantSync's tiers are the anchor:** open banking starts at €99/month for up to 100 units, so a 2-15-house landlord pays for capacity they don't need.
- **Hypothesis:**
  - free for one house without a bank feed;
  - about €29-€49/month for up to 5 houses, with BOI matching and WhatsApp included;
  - about €79/month for up to 15 houses;
  - or about €2-€3 per room per month.
- **Unit costs look manageable:** WhatsApp ≈ €0.17 per tenant per month including SMS fallback (§6); aggregator cost unknown, with a non-Irish benchmark of about €2.60-€3 per connected landlord per month at 100 landlords, falling to €1.30-€1.50 at 1,000 (§4).
- **Tenant fees are unworkable:**
  - 89% of tenants already pay by free bank transfer (§3);
  - surcharging transfers, direct debits and EEA consumer cards is banned (§5);
  - reviews punish rent-payment fees (§2.5).

## 10. Open questions and next validation steps

**Bottom line:** Four cheap steps de-risk the plan before building: aggregator quotes, a €1 test-payment matrix into BOI accounts, a solicitor's opinion on room leases and notices, and 10-20 landlord and student interviews.

**Talk to (sales and partner teams)**
- **TrueLayer, Yapily, Enable Banking, Salt Edge** (open banking):
  - price per connection, monthly minimum, set-up fee and term at 100 and 1,000 landlords;
  - whether a re-consent counts as a new billable connection;
  - BOI Business On Line support (unconfirmed at Yapily and Enable Banking);
  - the real BOI re-consent interval (90 or 180 days);
  - credits-only data scope; consent-screen branding; EU data residency; webhooks.
- **Meta or a provider (Twilio, 360dialog)** (WhatsApp):
  - is one SaaS number messaging tenants for many landlords acceptable under Meta's terms;
  - will bin-day, meter-reading and inspection templates be classed as utility;
  - can a sole-trader landlord pass Business Verification;
  - is an EU local-storage region available.
- **Stripe** (collection mode):
  - onboarding individual Irish landlords on Connect; residential rent as a business category;
  - what Verification of Payee shows for Irish virtual IBANs (landlord or platform name);
  - Pay by Bank limits in EUR and AIB coverage plans;
  - scheduling SEPA debits from the app's own scheduler without Stripe Billing.

**Test (before writing matching code)**
- Send €1 payments from AIB, PTSB, Revolut, N26, bunq and Zippay (plus a credit union if possible) to a BOI 365 account and a BOI Business On Line account, with references of 6, 12, 25 and 35 characters.
- Compare the payer name and reference shown in the BOI app and web, the CSV export, the PDF eStatement and two aggregators' API output.
- Also check: pending vs booked items; history depth on Business On Line; actual re-consent prompts; the Verification of Payee result for landlords' account names.
- Submit the 8-10 core WhatsApp templates (rent due, rent received, overdue, bin day, meter reading, inspection, repair update, deposit status) and record their categories.

**Ask a solicitor**
- Do separate room leases in an ordinary shared house create separate tenancies, and do they count towards the 4-tenancy "large landlord" test, RTB composite fees and rent chains?
- Can a house let only to students be student-specific accommodation?
- What is the statutory basis of the 120-day maximum first-six-months notice? Does a fixed term under 6 months end automatically at expiry?
- Does a fixed term simply expiring count as "terminated by the tenant" for a market-rent reset?
- How should a single room evidence 3 Rent Register comparables when the register has no room type?
- Is WhatsApp an "electronic contact point" for serving notices, and is an e-signature valid on a Notice of Termination?
- Does a portal rent statement satisfy the Rent Book Regulations?
- May a landlord accept an unsolicited semester prepayment from a parent in a private house?
- Is receiving BOI data from a licensed aggregator (EBA Q&A data-recipient model) enough, or must the SaaS register as an agent? Who is controller and who is processor?
- At what feature set does the SaaS become a letting agent (PSRA) or a reporting platform under EU DAC7?
- What is the lawful basis for collecting and storing PPSNs to pre-fill RTB forms?
- Can utilities be recharged at cost without an electricity licence? Is a TV licence needed per room on room leases? Is stamp duty due on joint leases above €50,000 a year?

**Interview 10-20 landlords and 10-20 students or parents**
- **Landlords:**
  - portfolio (houses, rooms, joint or room leases);
  - bank and account type (BOI 365 or Business On Line, others);
  - how they check rent today and hours spent chasing it;
  - whether they run a WhatsApp group per house;
  - current spend (agent %, software);
  - reaction to €29, €49 and per-room prices;
  - tolerance for re-consenting every 90-180 days;
  - interest in a "we collect it" mode.
- **Students and parents:**
  - who actually pays, from which bank, by standing order or one-off transfer;
  - reaction to reminders from a business WhatsApp number;
  - privacy expectations within a house;
  - need for Rent Tax Credit statements;
  - deposit and utility-split pain.

## 11. Sources and method

**Bottom line:** Every figure above traces to a dated source checked on 5 December 2026; primary sources (vendor pages, regulators, statutes) were preferred, and adversarial fact-checks overrode the original notes where they disagreed.

**Method**
- Eleven research areas (Irish/UK landlord software; global DIY platforms; student and HMO platforms; voice of customer and market; BOI open banking; aggregators; collection rails; messaging; tenancy law; tax, e-sign and data rules; supporting tools), each researched from primary sources between 4 and 5 Dec 2026.
- Each area was then checked by one or two independent adversarial fact-checkers; their corrections replaced the notes, refuted claims were dropped and unverifiable ones are marked unconfirmed. Web-search budgets ran out during the work, so later checks relied on direct fetches of known primary pages. Sections 2-8 were synthesised directly from the notes and fact-check reports.
- Prices are as displayed on 5 Dec 2026; VAT treatment follows each vendor's page and is often unstated. Estimates and inferences are labelled as such.

**Sources** (grouped by the section where first cited; each listed once)

*§2 Competitor landscape*

- **TenantSync:** [Pricing](https://tenantsync.ie/pricing); [Letting-agent software comparison (Oct 2026)](https://tenantsync.ie/tools/best-letting-agent-software-ireland); [Student accommodation module](https://tenantsync.ie/for-student-accommodation); [iOS App Store listing](https://apps.apple.com/app/tenantsync/id6752671566)
- **Tenabl:** [Homepage](https://tenabl.app/)
- **Rentalize:** [Landlord software and pricing](https://rentalize.com/landlord-software/); [Rentalize 360](https://rentalize.com/rentalize-360/)
- **propdesk.ie:** [Homepage and pricing](https://propdesk.ie/)
- **SmartRent.ie:** [Pricing](https://smartrent.ie/pricing)
- **NestHub:** [Homepage and pricing](https://irish-property-saas.web.app/)
- **tech.eu:** [Lette raises $6.5M (27 Oct 2026)](https://tech.eu/2026/10/27/lette-raises-65m-to-scale-ai-automation-for-uk-rental-operators/)
- **Letman:** [Pricing](https://www.letman.ie/pricing)
- **Property CRM:** [Brochure and quotation (Oct 2026)](https://images.propertycrm.ie/resources/docs/pcrm_brochure.pdf)
- **Xero:** [Ireland pricing plans and bank feeds](https://www.xero.com/ie/pricing-plans/)
- **Intuit:** [QuickBooks Ireland bank feeds](https://quickbooks.intuit.com/ie/bank-feeds/)
- **ZenRent:** [Pricing](https://www.zenrent.co.uk/pricing); [Homepage (WhatsApp integration)](https://www.zenrent.co.uk/)
- **COHO:** [Management pricing](https://coho.life/management/pricing)
- **Arthur Online:** [Student housing software](https://www.arthuronline.co.uk/solutions/student-housing-management-software); [Pricing](https://www.arthuronline.co.uk/pricing)
- **Landlord Vision:** [Banking integration](https://www.landlordvision.co.uk/banking-integration.html)
- **Hammock:** [Homepage and pricing](https://www.usehammock.com/)
- **OpenRent:** [Smart Rent Collection](https://www.openrent.co.uk/rentcollection/about)
- **TurboTenant:** [How to split a charge between tenants (26 Oct 2026)](https://support.turbotenant.com/en/articles/17076628-how-to-split-a-charge-between-tenants)
- **Rent Manager:** [Student housing](https://www.rentmanager.com/student-housing/)
- **PropertyMe:** [Features](https://www.propertyme.com.au/features)
- **RentRedi:** [Automatic rent reminders](https://help.rentredi.com/en/articles/6140260-automatic-rent-reminders); [Charges for roommates, joint and separate](https://help.rentredi.com/en/articles/9615565-creating-charges-for-roommates-joint-and-separate); [Collecting for utilities](https://help.rentredi.com/en/articles/3879219-how-to-automatically-collect-for-utilities)
- **DoorLoop:** [Communication tools](https://www.doorloop.com/features/communication-tools); [DoorLoop 2.0 launch (12 Oct 2026)](https://www.doorloop.com/blog/doorloop-launches-doorloop-2-0-rebuilding-property-management-software-for-what-comes-next)
- **RentOk:** [Genie WhatsApp automation for rentals](https://rentok.com/blogs/property-management/rentok-genie-the-best-whatsapp-automation-tool-for-rentals)
- **Landlord Studio:** [UK tenant communication](https://www.landlordstudio.com/uk/features/tenant-communication)
- **LLR Partners:** [TurboTenant acquires TenantCloud (18 Aug 2026)](https://llrpartners.com/turbotenant-acquires-tenantcloud-expanding-its-property-management-solution)
- **Hemlane:** [MCP connector](https://www.hemlane.com/features/mcp/)
- **StarRez:** [Communications](https://www.starrez.com/features/communications)
- **Greystar:** [Irish student portfolio expands (25 Aug 2026)](https://www.greystar.com/business/about-greystar/newsroom/greystar-expands-irish-student-accommodation-portfolio-with-acquisition-of-265-bed-property-in-cork)
- **Yugo:** [Ireland FAQ](https://yugo.com/en-gb/frequently-asked-questions-in-ireland-601962)
- **HousingAnywhere:** [Commission fee for landlords](https://answers.housinganywhere.com/en/articles/2267534-commission-fee-for-landlords)
- **Spotahome:** [Landlord plans](https://plans.spotahome.com/)
- **Daft.ie:** [Student accommodation section](https://www.daft.ie/student-accommodation)
- **Trustpilot:** [TurboTenant reviews](https://www.trustpilot.com/review/turbotenant.com); [Landlord Studio reviews](https://uk.trustpilot.com/review/www.landlordstudio.com); [PayProp reviews](https://www.trustpilot.com/review/www.payprop.com); [RentRedi reviews](https://www.trustpilot.com/review/rentredi.com); [AppFolio reviews](https://www.trustpilot.com/review/appfolio.com); [TenantCloud reviews](https://uk.trustpilot.com/review/www.tenantcloud.com)

*§3 Customers and market*

- **RTB:** [Director's Quarterly Update (Dec 2026)](https://rtb.ie/wp-content/uploads/2026/12/RTB-Directors-Quarterly-Update-Dec-2026.pdf); [Annual Report 2025](https://rtb.ie/wp-content/uploads/2026/11/RTB-Annual-Report-2025.pdf); [Tenant survey report (Dec 2023)](https://rtb.ie/wp-content/uploads/2025/05/RTB-Tenants-Research-Survey-2023-Report-13.12.23.V1.pdf); [Landlord and tenant surveys summary (Dec 2023)](https://rtb.ie/wp-content/uploads/2025/05/RTB-Summary-Report-13.12.23.V1.pdf)
- **Sherry FitzGerald:** [Student bed shortage (17 Feb 2026)](https://sherryfitz.ie/news/shortage-of-at-least-38900-student-bedspaces-across-dublin-and-the-three-regional-centres-of-cork-galway-and-limerick-at-the-end-of-2025)
- **HEA:** [Eurostudent 9 report (Sep 2026)](https://hea.ie/assets/uploads/2026/09/Eurostudent-9-Report-September-2026-FINAL.pdf)
- **Daft.ie:** [Rental Report Q3 2026](https://www.daft.ie/report/rental/daft-ie-rental-report-2026q3-update.pdf)
- **Irish Times:** [Rent-a-room scheme (11 Oct 2026)](https://www.irishtimes.com/ireland/2026/10/11/will-rent-a-room-scheme-increase-encourage-more-landlords-to-participate/); [Student accommodation strategy (24 Mar 2026)](https://www.irishtimes.com/ireland/education/2026/03/24/after-two-year-delay-government-announces-plan-for-42000-new-beds-for-students); [Galway students face 18% rise (30 Sep 2025)](https://www.irishtimes.com/ireland/housing-planning/2025/09/30/galway-students-face-18-rise-in-accommodation-costs)
- **SUSI:** [Grant payment dates](https://www.susi.ie/payments/)
- **Southern Star:** [Garda student fraud warning (Aug 2026)](https://www.southernstar.ie/news/an-garda-siochana-issues-student-fraud-warning-ahead-of-cao-offers-4372862)
- **CCPC:** [Student accommodation scams (9 Sep 2026)](https://www.ccpc.ie/news-and-media/news/article/2026/09/09/student-accommodation--how-can-i-tell-the-genuine-from-a-scam)
- **Revenue:** [Rent Tax Credit qualifying conditions](https://www.revenue.ie/en/personal-tax-credits-reliefs-and-exemptions/land-and-property/rent-credit/qualifying-conditions.aspx)
- **DCU:** [Cost of attending university 2025/26](https://www.dcu.ie/sites/default/files/inline-files/cost-of-attending-university-2025.26-away-from-home.pdf)
- **IPOA:** [Budget 2027 asks](https://ipoa.ie/give-smaller-landlords-a-reason-to-stay-ipoa-calls-for-rental-market-reset-in-budget-2027/); [Homepage (membership)](https://ipoa.ie/)
- **Reuters Institute:** [Digital News Report 2026](https://reutersinstitute.politics.ox.ac.uk/sites/default/files/2026-06/DNR%202026%20FINAL_2.pdf)
- **CSO:** [Household Digital Consumer Behaviour 2025](https://www.cso.ie/en/releasesandpublications/ep/p-isshdcb/householddigitalconsumerbehaviour2025/internetactivities)

*§4 Bank of Ireland integration*

- **Bank of Ireland:** [Open banking API FAQ](https://www.bankofireland.com/api/developer/help/); [API availability matrix](https://eu1.anypoint.mulesoft.com/exchange/portals/bankofireland/pages/BOI%20APIs); [AIS 4.0 implementation notes](https://eu1.anypoint.mulesoft.com/exchange/portals/boi-sandbox/46c770d4-ee02-4f34-9970-b7df46521ad2/account-and-transaction/minor/4.0/pages/tlx-cq7/Important%20Information%20and%20Bank%20of%20Ireland's%20API%20Implementation/); [AIS 4.0 transaction examples](https://eu1.anypoint.mulesoft.com/exchange/portals/bankofireland/a52d35f4-6c7f-4e2a-97c2-2be7cd7d592c/account-information-services-api-40/minor/4.0/pages/Account%20and%20Transaction%20Information%20Examples/); [Account and transaction API](https://eu1.anypoint.mulesoft.com/exchange/portals/bankofireland/a52d35f4-6c7f-4e2a-97c2-2be7cd7d592c/account-and-transaction); [Third-party account access help (ROI)](https://www.bankofireland.com/accountaccess/help-roi/); [Event Notification API 4.0](https://eu1.anypoint.mulesoft.com/exchange/portals/bankofireland/a52d35f4-6c7f-4e2a-97c2-2be7cd7d592c/event-notification-40/); [Online service performance statistics](https://www.bankofireland.com/the-second-payment-services-directive/our-online-service-performance/); [Business On Line customer handbook (2026)](https://businessbanking.bankofireland.com/app/uploads/7504404-BOL-Customer-Handbook-Brand-update-June-2026-v1-FA.pdf)
- **EUR-Lex:** [Delegated Regulation (EU) 2022/2360](https://eur-lex.europa.eu/eli/reg_del/2022/2360/oj)
- **Central Bank of Ireland:** [PSD2 FAQ](https://www.centralbank.ie/regulation/psd2-overview/faq); [Payment and AISP authorisation](https://www.centralbank.ie/regulation/how-we-regulate/authorisation/payment-authorisation); [Registers (as at 1 Dec 2026)](https://registers.centralbank.ie/DownloadsPage.aspx)
- **EBA:** [Q&A 2018_4098](https://www.eba.europa.eu/single-rule-book-qa/qna/view/publicId/2018_4098); [Guidelines on PII under PSD2](https://www.eba.europa.eu/sites/default/files/documents/10180/1956339/49190ea4-ff21-4702-abd0-6cc2a3d75b22/Guidelines%20on%20PII%20under%20PSD2%20%28EBA-GL-2017-08%29_EN.pdf)
- **Xero:** [Developer app pricing](https://developer.xero.com/pricing); [UserVoice: reconcile via the API (6 May 2026 response)](https://xero.uservoice.com/forums/5528-accounting-api/suggestions/2884040-reconcile-via-the-api)
- **TrueLayer:** [Providers API, Ireland](https://auth.truelayer.com/api/providers?country=ie); [Data API docs](https://docs.truelayer.com/docs/enable-your-users-to-connect-their-bank-account.md)
- **Yapily:** [Consent lifecycle](https://docs.yapily.com/concepts/consent-lifecycle.md)
- **Salt Edge:** [Providers, Ireland](https://www.saltedge.com/backend/v1/providers?country_code=IE); [Partner terms of use](https://www.saltedge.com/legal/partner_terms_of_use)
- **Enable Banking:** [FAQ](https://enablebanking.com/docs/faq); [Terms](https://enablebanking.com/terms)
- **Tink:** [Providers, Ireland](https://api.tink.com/api/v1/providers/IE); [Pricing](https://tink.com/pricing/)
- **Plaid:** [EU institution coverage (24 Nov 2026)](https://plaid.com/documents/eu_institution_coverage.csv); [Billing](https://plaid.com/docs/account/billing/)
- **GoCardless:** [Bank Account Data: new sign-ups disabled](https://bankaccountdata.gocardless.com/new-signups-disabled); [Mollie and GoCardless combine (1 Sep 2026)](https://gocardless.com/blog/mollie-and-gocardless-combine/)
- **Token.io:** [Coverage](https://token.io/coverage)
- **finAPI:** [Prices](https://www.finapi.io/en/prices/)
- **Fire.com:** [Business pricing](https://www.fire.com/legal/business-pricing/)
- **Council of the EU:** [PSR first-reading position (ST 8543/1/26)](https://data.consilium.europa.eu/doc/document/ST-8543-2026-REV-1/en/pdf)
- **European Parliament:** [PSR procedure file 2023/0210(COD)](https://oeil.europarl.europa.eu/oeil/en/procedure-file?reference=2023/0210%28COD%29)

*§5 Payment matching and collection rails*

- **Bank of Ireland:** [Changing a payee reference (365 Online)](https://www.bankofireland.com/help-centre/faq/change-payee-reference-365-online); [What is a payee reference](https://bankofireland.com/help-centre/faq/what-is-a-payee-reference); [Verification of Payee](https://personalbanking.bankofireland.com/ways-to-bank/mobile-banking/verification-of-payee-vop/); [SEPA Instant](https://personalbanking.bankofireland.com/ways-to-bank/mobile-banking/sepa-instant/)
- **BPFI:** [Verification of Payee](https://bpfi.ie/verification-of-payee-vop/); [Zippay launch (9 Mar 2026)](https://bpfi.ie/new-irish-mobile-payment-service-zippay-launches-this-week/)
- **Stripe:** [Ireland local payment methods pricing](https://stripe.com/ie/pricing/local-payment-methods); [SEPA Direct Debit docs](https://docs.stripe.com/payments/sepa-debit); [Pay by Bank docs](https://docs.stripe.com/payments/pay-by-bank); [Bank transfers (virtual IBANs) docs](https://docs.stripe.com/payments/bank-transfers); [Ireland pricing](https://stripe.com/ie/pricing); [Pay by Bank payment initiation terms (Ireland)](https://stripe.com/ie/legal/consumer/pay-by-bank-payment-initiation-services)
- **GoCardless:** [Ireland pricing](https://gocardless.com/en-ie/pricing/)
- **The Paypers:** [Mollie launches Pay by Bank (Oct 2026)](https://thepaypers.com/payments/news/mollie-launches-pay-by-bank-following-gocardless-acquisition)
- **EUR-Lex:** [PSD2, Directive (EU) 2015/2366](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32015L2366)
- **PSRA:** [FAQs](https://www.psr.ie/consumers-information/faqs/)
- **Irish Statute Book:** [S.I. 183/2011 (e-money)](https://www.irishstatutebook.ie/eli/2011/si/183/made/en/print)

*§6 Messaging*

- **Meta:** [Template categorisation](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/template-categorization); [Getting opt-in](https://developers.facebook.com/documentation/business-messaging/whatsapp/getting-opt-in); [Messaging limits](https://developers.facebook.com/documentation/business-messaging/whatsapp/messaging-limits); [Groups API](https://developers.facebook.com/documentation/business-messaging/whatsapp/groups/); [Official Business Accounts](https://developers.facebook.com/documentation/business-messaging/whatsapp/official-business-accounts/); [Template components](https://developers.facebook.com/documentation/business-messaging/whatsapp/templates/components); [WhatsApp pricing and rate cards](https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing); [Permissions and App Review](https://developers.facebook.com/documentation/business-messaging/whatsapp/permissions); [Terms for WhatsApp Business Platform (23 Sep 2026)](https://www.facebook.com/legal/Meta-Terms-for-WhatsApp-Business-Platform); [Embedded Signup overview](https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/overview.md); [Coexistence onboarding](https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/onboarding-business-app-users)
- **Twilio:** [Message scheduling](https://www.twilio.com/docs/messaging/features/message-scheduling); [WhatsApp pricing](https://www.twilio.com/en-us/whatsapp/pricing); [SMS pricing, Ireland](https://www.twilio.com/en-us/sms/pricing/ie); [Ireland SMS guidelines](https://www.twilio.com/en-us/guidelines/ie/sms)
- **WhatsApp:** [Business Messaging Policy (23 Sep 2026)](https://whatsappbusiness.com/policy/); [FAQ on unofficial apps](https://faq.whatsapp.com/5957850900902049/?locale=en_US)
- **European Commission:** [Interim measures on WhatsApp AI access (IP/26/1276)](https://ec.europa.eu/commission/presscorner/api/files/document/print/en/ip_26_1276/IP_26_1276_EN.pdf)
- **360dialog:** [Pricing](https://360dialog.com/pricing)
- **Infobip:** [WhatsApp pricing](https://www.infobip.com/whatsapp-business/pricing)
- **Esendex Ireland:** [Pricing](https://www.esendex.ie/pricing)
- **Amazon:** [SES pricing](https://aws.amazon.com/ses/pricing/)
- **WebKit:** [Web push for iOS web apps](https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/)
- **Apple:** [iPhone carrier features in Europe (3 Dec 2026)](https://support.apple.com/en-ie/108048)
- **ComReg:** [SMS Sender ID Registry](https://www.comreg.ie/industry/electronic-communications/nuisance-communications/sms-sender-id-registry/); [Rules of Registration v2.0](https://www.comreg.ie/media/2026/02/SMS-Sender-ID-Registry-Rules-Of-Registration-Version-2.0-27-02-2026.pdf); [Sender ID conformity index](https://www.comreg.ie/industry/electronic-communications/nuisance-communications/sms-sender-id-registry/sender-id-conformity-index/)
- **Irish Statute Book:** [S.I. 336/2011 (ePrivacy)](https://www.irishstatutebook.ie/eli/2011/si/336/made/en/print)
- **Law Reform Commission:** [RTA 2004 s.6 (service of notices)](https://revisedacts.lawreform.ie/eli/2004/act/27/section/6/revised/en/html)

*§7 Irish rules*

- **RTB:** [Student-specific accommodation](https://rtb.ie/renting/types-of-tenancies/student-specific-accommodation/); [Who should register](https://rtb.ie/register-tenancies/register-a-tenancy/who-should-register/); [Student Renting Handbook (Aug 2026)](https://rtb.ie/wp-content/uploads/2026/08/Student-Renting-Handbook-WEB-English.pdf); [Rental law changes from 1 March 2026](https://rtb.ie/renting/rental-law-changes-from-1-march/); [Rent Register](https://rtb.ie/rtb-rent-register/); [Sample tenancy agreement (Mar 2026)](https://rtb.ie/wp-content/uploads/2026/03/Sample-Private-Residential-Tenancy-Agreement_Updated-March-2026.pdf); [Security deposits](https://rtb.ie/renting/rights-responsibilities/security-deposits/); [Tenants' right to stay](https://rtb.ie/renting/tenants-right-to-stay-in-a-rented-property/); [Notice of termination guide](https://rtb.ie/renting/ending-a-tenancy/notice-of-termination-guide/); [Registration fees](https://rtb.ie/register-tenancies/register-a-tenancy/registration-fees/); [How to register](https://rtb.ie/register-tenancies/register-a-tenancy/how-to-register/); [Changes from 14 September 2026](https://rtb.ie/about/news/important-changes-to-rental-law-from-14-september-2026/)
- **Law Reform Commission:** [RTA 2004 s.19B (deposits, advance rent)](https://revisedacts.lawreform.ie/eli/2004/act/27/section/19B/revised/en/html); [RTA 2004 s.19 (rent)](https://revisedacts.lawreform.ie/eli/2004/act/27/section/19/revised/en/html); [RTA 2004 s.20 (rent reviews)](https://revisedacts.lawreform.ie/eli/2004/act/27/section/20/revised/en/html); [RTA 2004 s.12 (landlord obligations)](https://revisedacts.lawreform.ie/eli/2004/act/27/section/12/revised/en/html); [RTA 2004 s.35B (tenancy of minimum duration)](https://revisedacts.lawreform.ie/eli/2004/act/27/section/35B/revised/en/html); [RTA 2004 s.4 (definitions)](https://revisedacts.lawreform.ie/eli/2004/act/27/section/4/revised/en/html); [RTA 2004 s.62 (notice of termination)](https://revisedacts.lawreform.ie/eli/2004/act/27/section/62/revised/en/html); [RTA 2004 s.67 (arrears)](https://revisedacts.lawreform.ie/eli/2004/act/27/section/67/revised/en/html); [RTA 2004 s.66 (notice periods)](https://revisedacts.lawreform.ie/eli/2004/act/27/section/66/revised/en/html); [Consumer Rights Act 2022 s.97](https://revisedacts.lawreform.ie/eli/2022/act/37/section/97/revised/en/html); [Electronic Commerce Act 2000 s.10](https://revisedacts.lawreform.ie/eli/2000/act/27/section/10/revised/en/html); [Electricity Regulation Act 1999 s.14](https://revisedacts.lawreform.ie/eli/1999/act/23/section/14/revised/en/html); [Equal Status Act 2000 s.6](https://revisedacts.lawreform.ie/eli/2000/act/8/section/6/revised/en/html)
- **Oireachtas:** [Residential Tenancies (Misc. Provisions) Act 2026](https://data.oireachtas.ie/ie/oireachtas/act/2026/3/eng/enacted/a0326.pdf); [Finance (No. 2) Bill 2026 status](https://api.oireachtas.ie/v1/legislation?bill_year=2026&bill_no=98); [Short-Term Letting and Tourism Act 2026](https://data.oireachtas.ie/ie/oireachtas/act/2026/40/eng/enacted/a4026.pdf)
- **Revenue:** [Rent Tax Credit for a student child](https://www.revenue.ie/en/personal-tax-credits-reliefs-and-exemptions/land-and-property/rent-credit/used-by-child.aspx); [RPRIR clawback](https://www.revenue.ie/en/personal-tax-credits-reliefs-and-exemptions/land-and-property/rprir/clawback.aspx); [Non-resident landlord withholding tax manual](https://www.revenue.ie/en/tax-professionals/tdm/income-tax-capital-gains-tax-corporation-tax/part-45/45-01-04a.pdf); [Stamp duty on residential leases](https://www.revenue.ie/en/property/stamp-duty/leases/residential-houses-and-apartments.aspx)
- **Data Protection Commission:** [Requesting personal data from prospective tenants](https://www.dataprotection.ie/en/dpc-guidance/requesting-personal-data-prospective-tenants)
- **Irish Statute Book:** [Deasy's Act 1860 s.4](https://www.irishstatutebook.ie/eli/1860/act/154/section/4/enacted/en/html)
- **Fáilte Ireland:** [Short-term letting register (2 Dec 2026)](https://www.failteireland.ie/en/press-releases/short-term-letting-register)
- **TV Licence:** [General FAQs](https://www.tvlicence.ie/home/general-faqs.html)
- **MyWaste:** [Household waste bye-laws](https://mywaste.ie/dispose-waste/at-home/household-waste-byelaws/)

*§8 Supporting building blocks*

- **BoldSign:** [API pricing](https://boldsign.com/esignature-api-pricing/)
- **DocuSeal:** [Pricing](https://www.docuseal.com/pricing)
- **PSRA:** [Use of electronic signatures (Oct 2022)](https://www.psr.ie/wp-content/uploads/2022/10/Use-of-Electronic-Signatures-1022.pdf)
- **DocuSign:** [Developer plans](https://ecom.docusign.com/plans-and-pricing/developer)
- **Dropbox Sign:** [API pricing](https://sign.dropbox.com/products/dropbox-sign-api/pricing)
- **Stripe:** [Identity, Ireland](https://stripe.com/ie/identity)
- **Central Credit Register:** [Help and FAQ](https://www.centralcreditregister.ie/borrower-area/help-and-faq/)
- **Housing Hand:** [Irish guarantor service cost](https://housinghand.com/help-and-advice/how-much-does-the-irish-guarantor-service-cost-)
- **InventoryBase:** [Pricing](https://www.inventorybase.co.uk/pricing)
- **Property Inspect:** [Pricing](https://www.propertyinspect.com/pricing/)
- **RTB:** [Guide to evidence](https://rtb.ie/disputes/guide-to-evidence/)
- **Fixflo:** [Pricing](https://www.fixflo.com/pricing)
- **Splitwise:** [API terms](https://dev.splitwise.com/)
- **University of Limerick:** [Private accommodation](https://www.ul.ie/accommodation/private-accommodation)
- **CRU:** [Electricity and Gas Suppliers' Handbook](https://www.cru.ie/publications/27207/)
- **PrepayPower:** [Vacant property process](https://www.prepaypower.ie/support/property-professional-support/vacant-property); [Pricing](https://www.prepaypower.ie/why-switch/pricing)
- **Pinergy:** [Pay as you go](https://pinergy.ie/home-electricity/pay-as-you-go/)
- **Electric Ireland:** [Smart prepay](https://www.electricireland.ie/residential/electricity-and-gas/smart-prepay)
- **ESB Networks:** [View smart meter usage](https://www.esbnetworks.ie/services/manage-my-meter/view-my-smart-meter-usage)
- **Revenue:** [Keeping records](https://www.revenue.ie/en/starting-a-business/starting-a-business/keeping-records.aspx)

