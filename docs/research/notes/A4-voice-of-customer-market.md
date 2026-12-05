# A4 - Voice of customer, Irish student-rental pain points and market size

Research date: 5 December 2026. Scope: an Irish SaaS for landlords letting rooms in houses to third-level students.

Evidence labels used throughout:
- [F] = confirmed fact from a primary or official source (RTB, HEA, Revenue, Garda, CCPC, Daft.ie report PDF, vendor pricing page for its own prices).
- [S] = secondary source (newspaper, professional firm, aggregator). Reliable but one step removed.
- [V] = vendor marketing claim (not independently verified).
- [R] = user review or forum post (anecdotal; Trustpilot/App Store/Capterra/boards.ie). Ratings and quotes are as displayed on the date checked.
- [I] = my own inference or arithmetic. Treat as hypothesis.

Method limits (important for the fact-checker):
- reddit.com is blocked to our crawler (search API returns "domain not accessible"); no Reddit evidence could be gathered.
- boards.ie, capterra.*, g2.com and softwareadvice.* return HTTP 403 to the fetcher. Items from those sites below are from search-result snippets only (marked "snippet") and should be re-checked in a browser.
- The shared WebSearch budget ran out part-way through; later items were verified by fetching known URLs only. Some gaps are listed in Section 7.
- PDFs (RTB, HEA Eurostudent, Daft) were downloaded and text-extracted locally with pdftotext; figures quoted are from the extracted text.

---

## 1. Summary (headline findings)

1. **Landlord base is overwhelmingly micro, but the founder's niche is small.** At end-Q3 2026 the RTB counted 104,925 private landlords and 240,394 private tenancies; 88% of landlords are "small" (1-3 tenancies) and they provide 44% of tenancies; 69,444 landlords (66%) have exactly one tenancy. Only 28,814 landlords hold 2-5 tenancies and 4,131 hold 6-10 [F]. My triangulation puts the private shared-house *student* segment at roughly 35,000-50,000 students in ~7,000-12,000 dwellings [I] (Section 2.6). A student-only product is a niche; room-let/house-share landlords generally (~36,700 room listings/year on Daft) and digs hosts (18,180 rent-a-room claimants in 2024) are natural adjacent segments.
2. **Student supply squeeze is structural and worsening on the PBSA side.** PBSA stock is ~47,600 beds (end-2025, Sherry FitzGerald) or ~49,000 (PBSA Council, Sept 2026); shortfall of at least 38,900 beds in Dublin/Cork/Galway/Limerick; PBSA delivery collapsed from 2,611 beds (2020) to 257 (2025) [S]. Government strategy (24 Mar 2026) needs 42,000 beds by 2035, 10,000 of them from digs [S]. So private shared houses and digs stay essential for years - good for the founder's customers.
3. **Room rents 2026 (Daft Q3 2026, house-share, no ensuite):** single/double - Dublin City Centre EUR 823/965, Cork City 680/789, Galway City 671/735, Limerick City 647/717, Waterford City 579/640; national average room EUR 834/month, +6.6% y/y [F]. Dublin room availability is 40% below the 2015-2019 norm [F].
4. **How rent is actually paid:** 89% of private tenants pay by bank transfer, 9% cash; among 19-24 year-olds 16% pay cash; 66% pay the landlord directly, 2% pay "another housemate" (6% among those renting under a year) [F, RTB 2022/23 survey]. Only 22% of small landlords use a letting agent [F]. Parents pay most student accommodation costs: for full-time undergraduates living away from home, 79-86% of accommodation spend is paid by someone else (transfers in kind) [F, Eurostudent 9]. => the payer is often not the tenant; cash still exists; receipts matter.
5. **Reconciliation is both the must-have and the top source of anger in reviews.** Recurrent complaints: payment-chasing messages sent after the tenant already paid (PayProp), daily late-rent nags (RentRedi), ledger "cleared" but money not in bank / rent sent to wrong account (Buildium), partial payments confusing the ledger (Landlord Studio) [R]. Tenants explicitly praise "you let me know when it has cleared my bank" (TenantCloud) [R]. Landlord Studio's bank feeds are "available in the US, UK, CAN only" (not Ireland) [V/F listing]; Irish newcomer TenantSync claims PSD2 Open Banking with AIB/Bank of Ireland/PTSB/EBS/Revolut/N26 but only from its EUR 99/month tier [V]. Gap: cheap, reliable BOI matching for 2-15-house landlords.
6. **WhatsApp is double-edged.** An Garda Siochana (25 Aug 2026) tells students to "disengage immediately" if a person only communicates via Messenger or WhatsApp; CCPC (9 Sept 2026) tells students to pay deposits by card and avoid bank transfers/instant payments [S/F]. ICOS found >1 in 4 international students hunt via group chats/social media, where scams concentrate [S]. A landlord tool using WhatsApp must look verified and mirror every message in the portal.
7. **Regulatory churn is a core landlord pain, and a product hook.** New tenancies from 1 March 2026: security of tenure after 6 months, 6-year cycles, "small" (1-3 tenancies) vs "large" (4+) landlord termination grounds, mandatory rent-setting notice [F]. From 14 Sept 2026: RTB fixed payment notices (EUR 100; EUR 200 for rent breaches), NoT copy to RTB within 7 days, and *public* adjudication hearings with names/addresses published [F]. Landlords selling cite regulation (36% in RTB 2022 survey); SCSI: 71% of agents expected more exits after June 2025 changes [F/S]. [I] Letting rooms on separate leases can make a 3-house landlord a "large landlord" (e.g., 3 houses x 5 room-leases = 15 tenancies) - confirm with legal research.
8. **Student-side disputes centre on deposits, receipts and bills.** RTB deposit-retention disputes: 1,093 (2021) -> 1,207 (2022) -> 1,606 (2023) -> 1,811 (2024, 19% of 9,564 applications) [F]. A deposit protection scheme was legislated in 2015 but never implemented [S]. Separate service charges (e.g., EUR 28 -> 50/week at a Galway complex) and utilities (~EUR 173/month per DCU's 2025/26 budget) cause friction; RTB says landlords should provide receipts/bills [S/F].
9. **Scams shape tenant onboarding.** Garda accommodation-fraud reports: ~320 (2023), 351 (2024), 399 (2025, ~EUR 680k), 230+ in Jan-Jul 2026 (> EUR 400k); 34% of victims are students under 25 (2024 data) [S citing Garda]. A verified-landlord + RTB-registration badge + traceable first payment is a differentiator.
10. **Willingness to pay is modest.** Signals: IPOA membership "from EUR 150 per annum"; RTB registration EUR 40/tenancy/year; Daft ad EUR 209-300 per listing (user-reported); TenantSync EUR 20-199/month; Landlord Studio USD 12/month + USD 1/unit; agents roughly 6-10% of rent + 23% VAT (weak evidence) [F/V/R/S]. Tenants resent fees to pay rent (TurboTenant, TenantCloud reviews) [R]; with ~89% paying by free bank transfer, a tenant-paid fee model looks unviable in Ireland [I].
11. **Tax rules create demand for proper receipts and RTB numbers.** Parents can claim the Rent Tax Credit for a student child's rent (incl. digs), RTB number required "where applicable" or the credit may be withdrawn; credit EUR 1,000 per person in 2025-2026, rising to EUR 1,150 for 2027-2028 (Budget 2027) [F/S]. Rent-a-room threshold rises EUR 14,000 -> 16,000 from 1 Jan 2027 [S].
12. **Lease patterns:** SSA (purpose-built) agreements max 41 weeks unless the student asks for longer; private student houses commonly 9-month (Sept-May) leases (forum evidence), some semester-only contracts; digs often Sunday/Monday-Friday [F/S/R]. Room rents "turn over so often that few were held far below market", so the March 2026 market-reset rule mattered little for house-shares (Daft commentary) [F].

---

## 2. Market sizing

### 2.1 RTB register - landlords and tenancies (latest: Q3 2026, published 3 Dec 2026)

Source: RTB Director's Quarterly Update Dec 2026 (PDF) and news release [F].

| Metric (end-quarter) | Q4 2024 | Q2 2026 | Q3 2026 |
|---|---|---|---|
| Private landlords | 105,594 | 105,555 | **104,925** (+1.1% y/y, -0.6% q/q) |
| Registered private tenancies | - | 241,072 | **240,394** (+1.5% y/y) |
| Total registered (private + cost rental + AHB) | - | 306,313 | 308,092 |
| Landlords with 1 tenancy | 70,040 | 69,801 | **69,444** (provide 24.5% of tenancies) |
| Landlords with 2-5 tenancies | 28,842 | 29,049 | **28,814** |
| 6-10 tenancies | 4,219 | 4,182 | **4,131** |
| 11-20 | 1,601 | 1,638 | 1,651 |
| 21-50 | 647 | 609 | 604 |
| 51-99 | 125 | 139 | 141 |
| 100+ | 120 | 137 | 140 |
| Small landlords (1-3 tenancies), share of landlords / of tenancies | - | 88.2% / 44.3% | 88% / 44% |
| Share of tenancies held by 100+ landlords | - | 15.6% | 16% (Dublin 31%, outside Dublin 4%) |

Other RTB facts [F]:
- Student Specific Accommodation (SSA) tenancies/licences registered: 33,704 (end-2023), 36,521 (end-2024) (RTB Annual Report 2024).
- Registration fee: EUR 40 per private tenancy per year (annual registration since 4 Apr 2022), EUR 40 per SSA tenancy, reductions for multiple registrations, late fees may apply (RTB Annual Report 2024, notes to accounts).
- New private/cost-rental tenancies are 54% apartments / 46% houses; 2-3 bed dwellings are two-thirds of tenancies (Q2/Q3 2026).
- RTB/ESRI Rent Index Q2 2026: new tenancies EUR 1,953/month (+12.8% y/y), existing EUR 1,548 (+4.3%). Q1 2026 new-tenancy averages: Dublin City EUR 2,301, Galway City 2,004, Limerick City 1,921, Cork City 1,903 (Sept 2026 update).
- Notices of termination: 7,062 in Q1 2026 (record; 60% "landlord intends to sell"), 4,031 in Q2 (50.2% sale), 3,751 in Q3 (48.4% sale; -30.6% y/y).
- Dispute applications: 2,616 (Q2 2026), 2,679 (Q3 2026). Top Q3 reasons: rent arrears/arrears+overholding 30%, overholding 24%, breach of landlord obligations 20%.
- Caveat: the "Profile of the Register" series starts Q2 2023 and is not comparable with older RTB landlord counts (older series inflated by duplicates/inactive tenancies).

### 2.2 Landlord exit trend

- [F] Landlord count is broadly flat in the new series (105,594 Q4 2024 -> 104,925 Q3 2026) while the share of tenancies held by 100+ landlords rose for 14 consecutive quarters to 16%.
- [S, IPOA citing RTB] Dublin: tenancies held by 1-3-tenancy landlords fell from 40.4% (Q1 2024) to 36.5% (Q1 2026) (Roscommon Herald/Irish Examiner, 27 May 2026).
- [S] IPOA (Irish Times, 26 Aug 2026): rental-law amendments from March "further shrunk the rental pool available to students"; many landlords reportedly selling rather than entering six-year tenancy cycles.
- [S] SCSI Residential Market Monitor (June-July 2025, n=175 agents; RTE 14 Sept 2025): 71% expect more landlords to leave after the June 2025 changes; 29% of residential sales are landlord disposals (40% a year earlier).
- [F] RTB small-landlord survey (2022 fieldwork, n=500, 1-2 properties; published Dec 2023): 27% of properties likely/very likely to be sold within 5 years; drivers: no longer wish to be a landlord 48%, tax too high 45%, not profitable 43%, regulatory environment 36%; 54% of properties net < EUR 10,000/yr; ~8% loss-making; 90% rate tenant relationship positive; 88% unlikely to buy another rental.
- [S] Budget 2027 (6 Oct 2026): CGT standard rate cut from 33% to 31% for disposals from 7 Oct 2026 (William Fry; ACCA). [I] Marginally lowers the cost of exit.
- [S] IPOA asks (1 Oct 2026) include raising the "large landlord" threshold from 4 to 10 tenancies - signals that the 1-3 vs 4+ line bites for small portfolio landlords.

### 2.3 Students: numbers and living arrangements

| Metric | Value | Source |
|---|---|---|
| HEA enrolments 2024/25 (all modes) | 278,880 (UG 212,345; PG 66,535); 77.3% full-time; non-Irish-domiciled 44,535 | HEA Key Facts (via search; the 2026 page is now password-protected), ICEF/courses.ie [S] |
| Full-time students in HEA-registered HEIs 2024/25 | 215,585 | Sherry FitzGerald release citing HEA, 17 Feb 2026 [S] |
| Live with parents in term time (all students) | 48% (FT undergrads 53%; FT postgrads 27%; under-22s 59%) | HEA Eurostudent 9 (2025 survey, publ. Sept 2026), Table 5.1, N=11,386 [F] |
| Live with other people (students/friends) | 35% overall (FT UG 35%, FT PG 42%) | same [F] |
| Of those not living with parents: live in "student accommodation e.g. halls" | 41% overall; FT UG 49%; FT PG 35% | Table 5.2, N=5,872 [F] |
| Monthly accommodation spend, FT UG not living with parents | EUR 767 (employed) / 849 (not employed), cash + paid-by-others | Table 4.12 [F] |
| Share of that accommodation spend paid by others (parents/partners) | 79% (employed FT UG) / 86% (not employed FT UG) | Table 4.14 [F] (report text says "66 percent" for the latter - internal inconsistency; table value used) |
| Accommodation share of total student spending | 44% (avg EUR 798/month, all students) | Table 4.11 [F] |
| Housing as a source of stress | 11% "constantly"; 50% "not at all" | Fig 9.12 [F] |
| Students "using the private rental market" | "more than 100,000" (of >250,000 returning) | Threshold, Irish Times 15 Aug 2024 [S] |

### 2.4 PBSA, campus beds and digs

- [S] PBSA stock end-2025: 47,600 beds; shortfall >= 38,900 bed spaces across Dublin, Cork, Galway, Limerick (53,000 on a stricter Dublin commuting assumption); student-to-bed ratio Dublin 2.7, regions 1.3-2.5; ~2,600 beds under construction, ~13,800 permitted of which 35% on hold; extra 9,900-11,700 beds needed by 2030 (Sherry FitzGerald, 17 Feb 2026).
- [S] PBSA Council (Irish Times, 3 Sept 2026): ~49,000 PBSA beds for >250,000 FT students ("one in five"); delivery fell from 2,611 beds (2020) to 257 (2025); >14,000 consented beds unstarted (7,000+ in Dublin); all-in cost EUR 190-215k/bed Dublin.
- [S] National Student Accommodation Strategy 2026-2035 (published 24 Mar 2026): ~42,000 beds needed by 2035 incl. an existing deficit of 15,000; 32,000 via PBSA (nomination agreements on campus land) and 10,000 via rent-a-room/digs; EUR 250m by 2030; no new beds by Sept 2026; VAT on student accommodation sales cut 13.5% -> 9% (Irish Times / Irish Examiner, 24 Mar 2026). gov.ie page returned 403 to the fetcher.
- [S] Digs: HEI-advertised digs beds ~2,178 (30 Apr 2024); ~2,000 (2022) -> 5,000+ (Sept 2026). Rent-a-room relief claims (taxpayer units): 9,310 (2020), 10,730 (2021), 14,180 (2022), 16,580 (2023), 18,180 (2024) (Dept of Finance via Irish Times 11 Oct 2026). UCC: >1,000 of 26,000 students in digs; Maynooth: ~1,650 of ~5,000 seeking accommodation end up in digs (Irish Times 29 Aug 2025).
- [S] Rent-a-room threshold: EUR 14,000 -> EUR 16,000 from 1 Jan 2027 (Budget 2027; William Fry highlights; ACCA; Irish Times). First rise since 2017. Extended to detached garden units (32-45 m2) retrospectively from 27 July 2026. Cap is all-in (rent + utilities/services); exceeding it makes the whole amount taxable (Irish Times Aug 2025).

### 2.5 Rents and lease patterns

**Room rents - Daft.ie Rental Report Q3 2026 (published Nov 2026), average listed monthly rents, % y/y** [F]

| Market | Single in house, no ensuite | Double in house, no ensuite | Single in house, ensuite | Double in house, ensuite |
|---|---|---|---|---|
| Dublin City Centre | EUR 823 (+3.5%) | EUR 965 (+2.5%) | EUR 924 | EUR 1,106 |
| North Dublin City | 795 | 919 | 951 | 1,058 |
| South Dublin City | 806 | 933 | 965 | 1,115 |
| Cork City | 680 (+6.9%) | 789 (+7.7%) | 840 | 911 |
| Galway City | 671 (+11.2%) | 735 (+7.4%) | 773 | 830 |
| Limerick City | 647 (+5.4%) | 717 (+7.0%) | 765 | 851 |
| Waterford City | 579 (+8.3%) | 640 (+2.7%) | n/a | 765 |

Other Daft Q3 2026 points [F]: national average room rent EUR 834 (+1.8% q/q, +6.6% y/y; 41% above pre-Covid); rooms available 1 Nov 2026: 2,806 nationally (+31% y/y, 17% below 2015-19 avg), Dublin 1,071 (+15%, 40% below 2015-19 avg), four other cities 384 (+67%, 31% below avg); ~36,700 room listings nationally and ~4,900 in the four cities in the 12 months to October. Average market rent for a whole home EUR 2,239 (+7.3% y/y). Commentary: lettings timed for the 1 March 2026 reset carried ~3% higher asking rents for whole homes, but "House-shares ... show no such jump ... room rents turn over so often that few were held far below market."

**Campus / PBSA price points**
- [S] On-campus 2025/26 academic-year prices (Irish Times, 11 Aug 2025): UCD EUR 5,722-11,888; TCD 6,066-10,085; DCU 6,035-6,872; UCC 3,816-8,585; University of Galway 3,258-7,925; Maynooth 4,668-6,353; UL 5,416-7,905; TU Dublin none.
- [S, listing snapshots via search snippets] Dublin PBSA 2025/26: Casita Montrose 41-week ensuite EUR 342/week (EUR 14,022 total); LIV Student Dublin utilities charged separately at EUR 32/week; Yugo 2026/27 "from EUR 296-348/week". Re-check on operator sites.
- [S] Galway (Cuirt na Coiribe, Mezzino): EUR 182 -> 199/week (one-semester contract; two-semester equivalent EUR 185), mandatory service charge EUR 28 -> 50/week; RTB said service-charge increases are allowed if always separate and cost-based, and landlords should provide receipts/bills (Irish Times, 30 Sept 2025).
- [S] DCU "Cost of attending 2025/26 away from home" (25 June 2025): average single room EUR 796/month; gas/electricity EUR 125, internet 30, bins 18 (~EUR 173/month bills); total Sept 2025-May 2026 EUR 16,398 (9 months).
- [S] Digs: ~EUR 150-250/week in Dublin (digs.ie per Irish Times Aug 2025); examples Dublin EUR 750/month Sunday-Friday, Galway EUR 700/month with meals, Limerick EUR 120/week (Irish Times May 2024).

**Lease patterns**
- [F] SSA (purpose-built/college): agreement "should not be more than 41 weeks unless you ask for longer"; student may end between 1 May and 1 Oct on 28 days' notice; no subletting; advance rent max 1 month unless paying tuition to same provider (RTB Student Renting Handbook, Aug 2026).
- [F] "Simply renting a private property (a room or apartment) to a student does not make the tenancy an SSA" - ordinary student houses are standard private tenancies (RTB SSA page). Digs (room in landlord's own home) = licence, outside RTB.
- [R, boards.ie snippets] "around colleges, a 9 month lease is very much the norm" for student houses; some 12-month leases with reduced June-August rent; "most landlords prefer a joint lease ... joint and several liability". (threads 2057976718, 2056367673, 2057545220; pages 403 to fetcher.)
- [S] Semester-only contracts exist in PBSA (Mezzino). Digs frequently Sunday-Friday or Monday-Friday; Revenue accepts four-day-a-week digs for relief.
- [F] Deposit max 1 month's rent; advance rent max 1 month; total to secure a tenancy max 2 months including any advance utilities/service charges (RTB handbook).

### 2.6 Rough TAM triangulation for the founder's niche [I]

Assumptions (all mine; replace with better data when found):
- FT students 215,585 (2024/25). Split assumed ~180k FT UG / ~36k FT PG (HEA gives UG 212k, PG 67k all modes; 77% FT overall).
- Not living with parents (Eurostudent 9): FT UG 47% -> ~85k; FT PG 73% -> ~26k. Total ~111k.
- Not in "student accommodation": FT UG 51% -> ~43k; FT PG 65% -> ~17k. Total ~60k.
- Remove digs (~5k-10k), students living with partners/own families (~10-15k). Remaining in private shared rentals: **~35k-50k students**, consistent with Threshold's ">100,000 in the private rental market" minus ~47-49k PBSA beds and digs.
- At 4-5 students per dwelling: **~7,000-12,000 student houses/apartments**, concentrated in Dublin, Cork, Galway, Limerick, Maynooth, Waterford and TU towns.
- Annual rent pool: ~40k students x ~EUR 750 x 9.5 months = **~EUR 285m/yr**. Letting-agent-equivalent fees (8-10% + VAT) ~EUR 28-35m/yr; software at EUR 15-30 per house per month = **~EUR 1.3m-4.3m ARR at 100% penetration**.
- Implication: student-only is small. Adjacent segments: all house-share/room-let landlords (Daft ~36,700 room listings/yr nationally), digs hosts (18,180 claimants 2024, Government target +10,000, threshold EUR 16k from 2027), and small landlords generally (28,814 with 2-5 tenancies).

---

## 3. How small Irish landlords letting to students operate today

Evidence (mostly official surveys; direct forum evidence limited by access):
- **Self-managed**: 22% of small landlords (1-2 properties) use a letting agent (RTB surveys 2020 and 2022) [F]. Tenants: 66% pay landlord directly, 28% pay an agent, 4% pay family they live with, 2% pay another housemate (6% for those renting <1 year) [F, RTB tenant survey 2022/23, n=982].
- **Payment rails**: bank transfer 89%, cash 9%, cheque 1%; age 19-24: transfer 84%, cash 16%; 97% of agent-collected rent by bank transfer [F]. The RTB tells students to get "a rent book and receipts (if rent is not being paid electronically)" and to avoid paying deposits in cash [F]. RTB landlord guide (Aug 2026): "Keep clear records of all payments and communications"; "Give your tenant a rent receipt or statement acknowledging rent payments"; inventory "with dated photos" [F].
- **Who actually pays**: parents/partners pay 79-86% of FT undergraduates' accommodation spend when living away (Eurostudent 9, Table 4.14) [F] -> payer names on bank transfers often differ from tenant names [I].
- **Leases**: joint leases with joint-and-several liability preferred by many landlords; 9-month academic-year leases common near colleges (boards.ie snippets) [R]. University guides push written agreements, inventories, photos, receipts (UL accommodation guide; Maynooth "license to reside" checklist: "How will rent be paid ... weekly/fortnightly/monthly?") [S].
- **Listing channels**: Daft.ie (users report EUR 209-300 per ad; "Around 8 out of 10 enquiries go completely unanswered") [R]; university platforms such as UCC StudentPad (students-only access, sample agreements) [S]; HEI digs registers [S].
- **Compliance admin**: RTB registration within one month of start and annually on the anniversary (EUR 40/tenancy) [F]; rent-setting notice to tenant and RTB at start of every new tenancy since 1 Mar 2026 [F]; NoT copy to RTB within 7 days (from 14 Sept 2026) [F]. Landlord pain with the RTB portal: "Have to re enter login details in between every task"; "I have had to resort to filling in a physical form for the last few years" (Trustpilot, RTB, 1.2/5 from 155 reviews; Jun/Aug 2026) [R].
- **Communication**: no accessible survey quantifies WhatsApp use between Irish landlords and student tenants (Reddit blocked; boards.ie 403). An RTB tribunal report (TR1124-008281, 2024) references WhatsApp communications with a landlord, showing such messages end up as dispute evidence [S, snippet]. [I] WhatsApp groups per house are very likely common; validate in interviews.
- **Digs hosts**: payments weekly or monthly, "cash, electronic transfer, or similar"; agreements should state if the room is 7-day or Sunday evening-Friday; recommended written licence covering rent, deposit, utilities, notice, inventory, house rules (Irish Times Aug 2025) [S]. Many digs have no contract; students "can be evicted without warning" (Irish Times May 2024) [S].
- **Association support**: IPOA membership "from EUR 150 per annum" with free templates, helpline, briefings; IPOA webinar 20 Jan 2027 on "licence vs lease" (signals ongoing confusion) [F, ipoa.ie].

---

## 4. Student-renter pain points 2024-2026 (with statistics)

| Pain point | Evidence | Label/source |
|---|---|---|
| Shortage | PBSA shortfall >= 38,900 beds (end-2025); Dublin 2.7 students per bed; Government deficit estimate 15,000; Dublin rooms 40% below 2015-19 availability; "there simply is not enough accommodation available" (IPOA, Aug 2026) | [S] Sherry Fitz; [S] NSAS; [F] Daft; [S] Irish Times |
| Cost | Accommodation = 44% of student spending; FT UG away from home EUR 767-849/month; DCU 9-month budget EUR 16,398; room rents +6.6% y/y | [F] Eurostudent 9; [S] DCU; [F] Daft |
| Scams / deposit fraud | Garda reports: ~320 (2023, ~EUR 550k), 351 (2024, ~EUR 660k; another release gave EUR 617k), 399 (2025, EUR 680k), 230+ Jan-Jul 2026 (> EUR 400k); avg victim age 31; 59% reported >7 days late; students under 25 = 34% of victims (2024); ~1 in 3 cases Aug-Sept. ICOS survey (late 2023, n=819): 13% of international students scammed, only 11% reported. Typical: "landlord abroad", same property shown to many, keys don't work, deposit/holding fee before viewing | [S] Echo 25 Aug 2026; [S] Law Society Gazette 25 Aug 2025; [S] Southern Star 25 Aug 2026; [S] Irish Times 15 Aug 2024 |
| Channel risk | Garda: disengage if the person "only communicates through Messenger or WhatsApp"; avoid cash, money-transfer apps, crypto; use credit card. CCPC (9 Sept 2026): pay by card where possible, "Avoid bank transfers and instant payments", check the RTB register, get written receipts | [S]/[F] |
| Deposit return disputes | RTB deposit-retention disputes 1,811 in 2024 (19% of applications), up from 1,093 in 2021; 2021 determinations: 69% full refund, 25% partial, 7% none; Threshold: 744 households (2023), 729 renters (2024) sought help; tactics: cleaning fees, "ghosting"; deposits often carried between tenancies so tenants lack funds for next deposit; scheme legislated 2015, never commenced | [F] RTB AR 2024; [S] Irish Times 28 Apr 2024; [S] Irish Examiner 22 Jan 2025 |
| Missing receipts / records | RTB checklists ask "Do you have a written record and receipt for the deposit?"; rent book/receipts if not paid electronically; Revenue may later demand the RTB number and records for Rent Tax Credit or withdraw the credit | [F] RTB handbook; [F] Revenue |
| Utilities / service charges | Service charges allowed if separate and cost-based; can't be used to dodge rent caps; can't be demanded upfront to secure a tenancy; deposit deductions allowed for unpaid bills; take final meter readings. Example disputes: Galway EUR 28 -> 50/week service charge; DCU on-campus total +~7% mainly via service charges (Minister: "not in the spirit of the law") | [F] RTB handbook; [S] Irish Times 30 Sept 2025 |
| Digs / licensee confusion | Digs = licence, no RTB registration, no RTB disputes; "Simply calling an agreement a 'licence' doesn't make it one" (RTB looks at sharing with owner, control, intention); students in digs report curfew-like rules, kitchen limits, eviction without warning, refusal to end at Christmas/summer | [F] RTB landlord guide Aug 2026; [S] Irish Times May 2024 |
| Mental load | Maynooth SU: searching for accommodation had "a negative impact on their mental health" | [S] Irish Times Aug 2025 |

---

## 5. Voice of customer - reviews of comparable apps

Ratings as displayed on the date checked (5 Dec 2026 unless noted). Quotes are short excerpts; reviewer role inferred where not stated.

| Product (market) | Rating (source, n) | Landlord praise | Landlord complaints | Tenant praise | Tenant complaints | Link |
|---|---|---|---|---|---|---|
| TenantCloud (US) | Trustpilot 4.4 (227); G2 4.4 (284, snippet) | "made it simple for me to be my own property manager" (5*, Sep 2026); alerts "when a repair is needed or rent is due" | Capterra snippet: "steep price increases last year, then changed payment processors and added/increased payment processing fees"; "$1 charge to the tenants to pay rent was a big one"; G2 snippet: "surprise fees for tenants" | "you let me know when it has cleared my bank" (5*, 3 Dec 2026); "Auto pay ... piece of mind" | "steep monthly fee for its 'credit boost' option" (Nov 2026) | uk.trustpilot.com/review/www.tenantcloud.com |
| Goodlord (UK lettings) | Trustpilot 4.3 (45,190) | referencing "fantastic" | landlord: "left hundreds of pounds out of pocket, having also paid premiums for protection" (1*, Dec 2026) | "Very swift and convenient during a stressful moving period" | "The app takes you round in circles asking you to submit the same information over and over" (1*, 3 Dec 2026); deposit payment link "kept timing out" | uk.trustpilot.com/review/www.goodlord.co |
| Landlord Studio (US/UK DIY) | Trustpilot 3.0 (4); Capterra 4.9 (146, snippet); Irish App Store 4.8 from only 4 ratings | "Easy to use, mobile first and lots of accounting features" (5*, Nov 2026) | "$144 wasted" (free tier can't test product, Sep 2026); account suspended after tenant paid from another person's account: "my tenants can't even pay me rent" (Nov 2026); app reviews: "partial payments when a tenant is late already seem to confuse" it; "I wish it could integrate with the bank" | "extremely easy for them to set up" (online payment) | - | uk.trustpilot.com/review/www.landlordstudio.com; justuseapp.com/en/app/1109898840/landlord-studio/reviews; apps.apple.com/ie/app/landlord-studio/id1109898840 |
| PayProp (UK/ZA rent collection) | Trustpilot 2.5 (5) | - | "It cannot even export as a CSV so at year end literally have to go through property by property" (Jul 2026); "not an accounting system" | - | "Request payment on text 2 days after acknowledging you've paid! Massively flawed" (Nov 2025); "They text each and every day none stop just a error in my bank" (Mar 2025) | trustpilot.com/review/www.payprop.com |
| RentRedi (US) | Trustpilot 4.0 (294) | reminders praised | "they can't even get there system to consistently create charges that you set up" (Nov 2026); "Many bugs and the customer service is getting bad" (Sep 2026) | "I love the reminder" | "the notifications for late rent don't need to be sent everyday, maybe once a week" (3*, Aug 2026); can't use checking account for e-check | trustpilot.com/review/rentredi.com |
| TurboTenant (US) | Trustpilot 4.0 (689) | "would definitely recommend ... to other private landlords" | payment hold: "blocked the account - after taking the money" ($3,900, Nov 2026); auto-renewed "premium level ($299) without my request"; "every response I've received has been automated" | - | "you will be paying more then you agreed to in your lease" (convenience fees, Oct 2026); "so invasive ... uploading an id and taking a selfie" (Dec 2026) | trustpilot.com/review/turbotenant.com |
| Buildium (US) | Trustpilot 4.2 (829) | "easy to navigate" | "sent collected rents to the wrong bank account three months in a row" (Oct 2026); "transactions showing up as cleared in the ledger weren't making it into my bank account"; "a little pricey for one property" (Nov 2026) | - | - | trustpilot.com/review/buildium.com |
| Arthur Online (UK) | Trustpilot 3.4 (542); Capterra 3.9 (16, snippet); from GBP 19/month (snippet) | support "dealt with so professionally and promptly" | "Complicated platform and really not userfriendly" (May 2026); "push you into using additional paid services like Xero"; "impossible to get hold of anyone"; can't find how to cancel; charged twice for a reference | - | - | uk.trustpilot.com/review/arthuronline.co.uk |
| HousingAnywhere (EU mid-term rentals, used by internationals) | Trustpilot 3.3 (6,178) | - | landlord surprised by end-of-stay charges | payment support refund (5*) | "Tenant Protection Fee should be outlined clearer" (Sep 2026); "The fee is too high"; "lost the full deposit" to a scam despite paying via platform | ie.trustpilot.com/review/housinganywhere.com |
| Daft.ie (Irish portal) | Trustpilot 1.9 (63) | - | "Three hundred euros for a basic ad is ridiculous" (May 2026); EUR 209 ad "ridiculously high" (Apr 2024) | - | "Lots of scams on this website" (Sep 2025); "Dublin landlords don't respond on this site" (Sep 2026) | ie.trustpilot.com/review/www.daft.ie |
| RTB online services (regulator) | Trustpilot 1.2 (155; unclaimed profile) | - | re-login "between every task"; paper forms; adjudication "took over 14 months" | - | dispute cancelled without explanation | ie.trustpilot.com/review/rtb.ie |

Recurring themes [I, synthesised from the above]:
- **Landlords**: per-unit and tier pricing that feels expensive for 1-3 properties (Buildium, Landlord Studio trial); price/processor changes without warning (TenantCloud, TurboTenant auto-renew); reconciliation errors (Buildium, PayProp, Landlord Studio partial payments); clunky/complex UX and hard-to-reach support (Arthur, RentRedi, TurboTenant); forced migrations (RentRedi); bank-feed gaps outside US/UK (Landlord Studio feeds US/UK/CA only).
- **Tenants**: fees to pay rent (TurboTenant, TenantCloud); forced app flows that loop or demand ID + selfie (Goodlord, TurboTenant); notification spam and false "you owe" nags after paying (RentRedi, PayProp); deposit/scam protection that fails when needed (HousingAnywhere). What tenants like: auto-pay, reminders before due date, explicit "payment received/cleared" confirmations, quick landlord replies.

---

## 6. Willingness-to-pay signals

| Signal | Value | Label/source |
|---|---|---|
| TenantSync (Irish, (c) 2026) | Starter EUR 20/month (up to 10 units, 1 user, **no Open Banking**); Standard EUR 99 (up to 100 units, 3 users, Open Banking 1 bank account); Growth EUR 149 (200 units); Premium EUR 199 (300 units); "no setup fees, per-property charges, or percentage-of-rent charges"; 14-day trial; banks named: AIB, Bank of Ireland, PTSB, EBS, Revolut, N26 ("18 Irish banks connected"), sync every 6 hours; RTB deadlines, rent-cap calculator; no WhatsApp/SMS mentioned. Capterra/GetApp listings show older/different prices (EUR 29 / EUR 99) and 0 reviews | [V] tenantsync.ie (checked 5 Dec 2026); [S] directory snippets |
| Landlord Studio | Go free (3 units); Pro USD 12/month (USD 144/yr) incl. 3 units then USD 1/unit/month (USD 1.20 monthly billing); Pro Plus USD 28/month; iOS Ireland in-app "1 User Monthly" EUR 17.99; bank feeds "available in the US, UK, CAN only" | [F] landlordstudio.com/pricing; [V] apps.xero.com/ie listing; [F] Irish App Store |
| TenantCloud | Starter USD 25, Growth USD 35, Pro USD 60 per month | [S] Capterra snippet |
| Arthur Online | from GBP 19/month | [S] Capterra UK snippet |
| Letting agents (Ireland) | roughly 6-10% of monthly rent + 23% VAT for management (boards.ie anecdote: "average is 6% + Vat @23%", one agent "EUR 40 per month + VAT"; low-quality guide: ~10% management + 8-10% of first month for tenant-finding). No authoritative 2025-26 survey found | [R]/[S], low confidence |
| Agent extras | South Dublin agent charging outgoing tenant EUR 200 + VAT "administrative fee" for mid-lease transfer; disputed at RTB; Threshold called it excessive (TheJournal, 20 Sept 2025) | [S] |
| Landlord association | IPOA membership "from EUR 150 per annum" | [F] ipoa.ie |
| Compliance spend | RTB registration EUR 40/tenancy/yr; fixed payment notices EUR 100-200 from 14 Sept 2026; RTB sanctions up to EUR 15,000 + costs up to EUR 15,000 | [F] |
| Advertising | Daft ad EUR 209-300 per listing (user-reported) | [R] |
| Landlord economics | 54% of small-landlord properties net < EUR 10k/yr (2022) | [F] RTB survey |
| Tenant tolerance for fees | Negative: convenience fees, ACH fees, platform/protection fees (TurboTenant, TenantCloud, HousingAnywhere). Irish tenants overwhelmingly pay by bank transfer (89%). RTB: total upfront max 2 months incl. any advance utilities/service charges | [R]; [F] |

[I] For a landlord with 3 houses x 5 rooms (~EUR 11,000/month rent in Cork at ~EUR 735/room): agent management at 8-10% + VAT is ~EUR 1,080-1,350/month; software at EUR 30-60/month is ~0.3-0.5% of rent. Landlord Studio Pro would be ~USD 24/month (15 units); TenantSync with BOI Open Banking is EUR 99/month. A "per house" or flat small-portfolio price with BOI matching included would undercut TenantSync's Open Banking tier.

---

## 7. Regulatory context that drives landlord/tenant behaviour (brief; legal research should confirm)

- [F] New tenancies from 1 Mar 2026 (RTB "Rental law changes from 1 March 2026"): security of tenure after 6 continuous months; 6-year "Tenancy of Minimum Duration" cycle; landlord may end any tenancy in first 6 months for any reason (NoT to tenant and RTB); large landlords (4+ tenancies, or any company) can end only for breach or unsuitability; small landlords (1-3) keep sale/family/refurbishment/change-of-use grounds; size assessed on the day the NoT is served; "Four tenancies in one building still counts as large"; fixed-term tenants keep the same protections; rent caps 2% or CPI (lower); market reset allowed at start of a new tenancy only if the previous one ended by tenant choice, breach or unsuitability; rent-setting notice with three RTB Rent Register comparables required. SSA: no market reset until 1 Mar 2029, then every 3 years.
- [F] From 14 Sept 2026 (Housing and Residential Tenancies (Miscellaneous Provisions) Act 2026, per RTB news 31 Aug 2026): fixed payment notices (EUR 200 rent breach, EUR 100 others) for failing to register, update details, give rent-setting info, notify exemptions, or give correct rent review notice; all adjudication hearings public with published reports including names and addresses (applications from 14 Sept 2026); NoT/rent review copy to RTB within 7 days; rent setting/review notices may be emailed; NoTs should not be posted (email recommended).
- [F] RTB rent-setting-notice awareness campaign launched 23 Nov 2026: failing to provide one "may face fines or criminal prosecution".
- [I] Implications to verify: (a) per-room leases multiply tenancies (and RTB fees, notices) and can tip a 2-3-house student landlord into "large landlord" status; (b) students on 9-month fixed terms in private houses pass the 6-month mark, so a landlord can't simply decline a student who wants to stay unless a valid ground exists; (c) public hearings raise the value of a clean, timestamped record of payments, notices and messages.
- [F] Rent Tax Credit: available 2022-2028; parents can claim for a child's accommodation used to attend an approved course (child under 23 at start of the tax year in which they first started; digs qualify; not if related to landlord); RTB number "where applicable", credit may be withdrawn if not provided later (Revenue). [S] Value EUR 1,000/person (EUR 2,000 jointly assessed) in 2025 and 2026 - Budget 2026 kept EUR 1,000 and extended the credit to 2028 (Dept of Finance release; Crowe/PwC summaries via search); EUR 1,150 (EUR 2,300 jointly assessed) for 2027-2028 per Budget 2027 (ACCA; William Fry). Earlier years differ (e.g., Finance Act 2023 set EUR 750 for 2024-2025 before a later increase) - check Revenue's "how much can you claim" page (returned 404 when fetched). Claims: 316,750 for tax year 2024; 170,410 for 2025 as of Jan 2026 (Irish Examiner, 27 Jan 2026).

---

## 8. Implications for the founder's app

### Copy
- **Bank-verified "rent received" status** (the BOI must-have) with three states: *received in bank (matched)*, *tenant says paid / awaiting bank*, *unmatched incoming payment*. Tenants value "it has cleared my bank" confirmations (TenantCloud review) - send them a receipt automatically when matched.
- **Flat, small-portfolio pricing without per-room penalties** (TenantSync markets "no per-property charges"); room-let houses would be punished by per-unit pricing [I].
- **Receipts and statements by default**: per-payment receipts, annual rent statement with landlord name, address and RTB tenancy number (for Rent Tax Credit claims by parents/students), deposit receipt, inventory with dated photos - all things RTB/Revenue/CCPC tell tenants to ask for.
- **RTB compliance calendar**: registration within 1 month and annual anniversaries, rent-setting notice at each new tenancy, NoT/rent review copies within 7 days, fixed-payment-notice risk flags.
- **Deposit ledger** with move-in/move-out evidence and itemised deductions (deposit retention = 19% of RTB disputes in 2024; no state custodial scheme).
- **Utility/service-charge transparency**: upload bills, auto-split per tenant, show receipts (RTB says landlords should provide receipts/bills; service charges a live dispute area).

### Avoid
- **Tenant-paid fees to pay rent** or mandatory card rails (resented in reviews; free SEPA transfer is the Irish norm; upfront charges capped at 2 months total) [R/F/I].
- **Automated arrears nags before a bank match is confirmed**, and daily reminders (PayProp/RentRedi complaints). Require landlord confirmation or a grace window; cap frequency; let tenants pick the channel.
- **Invasive forced onboarding** (ID + selfie) and looping app flows (TurboTenant, Goodlord) - offer magic-link/no-download access for tenants and parents [I].
- **Group-shaming arrears** in house-wide chats; keep money matters 1:1 even on joint leases (privacy) [I].
- **Opaque price changes / auto-renewals / processor switches** (TenantCloud, TurboTenant, RentRedi) - trust is the product.
- **Unofficial-looking WhatsApp contact**: Garda/CCPC frame WhatsApp-only landlords as scam signals; use a verified business sender, consistent branding, and mirror all messages in the portal [I].

### Gaps to exploit
- **Cheap BOI matching for 2-15-house landlords**: Landlord Studio has no Irish bank feeds; TenantSync gates Open Banking at EUR 99/month [V/F].
- **Payer != tenant matching**: parents pay most student rent; joint leases with 4-5 separate payers, partial payments, lead-tenant collection (2-6% pay a housemate). Build payer aliases (parent names/IBANs), split-payment allocation and per-person balances within a joint tenancy.
- **Cash support**: 16% of 19-24-year-old renters pay cash - allow landlord-recorded cash with instant e-receipt.
- **Scam-proof onboarding as a selling point to students/parents**: verified landlord identity, visible RTB registration, viewing-before-payment workflow, and (optionally) a card-payable first deposit for chargeback protection - addressing CCPC/Garda advice while keeping ongoing rent on free bank transfer [I].
- **Academic-year templates**: 9-month/semester schedules, summer-rate options, end-of-year checkout (meter readings, inventory photos, deposit timeline) aligned with RTB rules; SSA-style 41-week logic only where the property is genuinely SSA.
- **Digs-host mode** (adjacent segment): licence agreement templates, Sunday-Friday schedules, all-in income tracker against the EUR 16,000 rent-a-room cap from 2027 (exceeding it taxes the lot), receipts for students' Rent Tax Credit.
- **Audit-ready message log** for RTB disputes now that hearings are public.

---

## 9. Open questions

1. How many landlords let primarily to students, and how many student houses exist? RTB does not segment by tenant type; HEI accommodation offices (e.g., UCC StudentPad, UL, University of Galway) may hold landlord/listing counts.
2. Prevalence of joint vs per-room leases among multi-house student landlords, and the RTB's treatment for the 1-3 vs 4+ landlord-size test (legal research to confirm).
3. Are student landlords switching to digs/licences, 12-month leases, non-student lets or selling because of the March 2026 rules? (IPOA asserts shrinkage; no quantified study found.)
4. Actual WhatsApp usage between Irish landlords and student tenants (Reddit and boards.ie inaccessible here) - validate in 10-20 landlord interviews.
5. Current letting-agent management fees for student houses in Cork/Galway/Limerick/Dublin (no authoritative source found).
6. Does TenantSync's Bank of Ireland (ROI) Open Banking feed work reliably, via which AISP, and what reconnection frequency (PSD2 re-consent)? Vendor claim only, zero reviews.
7. Legality/acceptability of passing payment-processing costs to tenants under RTA rent and upfront-payment rules.
8. Utilities in student houses: who holds accounts, typical split disputes, CRU rules on landlord resale of electricity (other research stream).
9. HEA 2025/26 enrolment data (2026 Key Facts page password-protected at time of checking).
10. RTB 2025 Annual Report (deposit-retention dispute count for 2025) not located.
11. Garda 2024 accommodation-fraud losses: EUR 617k (Aug 2025 release via Law Society Gazette) vs ~EUR 660k (Aug 2026 release via Echo) - reconcile with garda.ie (page returned 503).
12. Eurostudent 9 internal inconsistency on share of accommodation paid by others (66% in text vs 86% in Table 4.14).

---

## 10. Sources (checked 5 Dec 2026 unless stated)

Official / primary
- RTB Director's Quarterly Update Dec 2026 (Q3 2026 data): https://rtb.ie/wp-content/uploads/2026/12/RTB-Directors-Quarterly-Update-Dec-2026.pdf ; release: https://rtb.ie/about/news/rtb-issues-directors-quarterly-update-december-2026/
- RTB Director's Quarterly Update Sept 2026 (Q2 2026): https://rtb.ie/wp-content/uploads/2026/09/RTB-Directors-Quarterly-Update-Sept-2026-Final.pdf
- RTB May 2026 update (Q1 2026): https://rtb.ie/?p=56562
- RTB Annual Report and Accounts 2024: https://rtb.ie/wp-content/uploads/2025/09/Annual-Report-2024.pdf
- RTB rental sector survey summary (Dec 2023; 2022 fieldwork): https://rtb.ie/wp-content/uploads/2025/05/RTB-Summary-Report-13.12.23.V1.pdf
- RTB tenants research report (Dec 2023): https://rtb.ie/wp-content/uploads/2025/05/RTB-Tenants-Research-Survey-2023-Report-13.12.23.V1.pdf
- RTB letting agent report (Dec 2023; no fee data): https://rtb.ie/wp-content/uploads/2025/05/RTB-Letting-Agent-Report-13.12.23.V1.pdf
- RTB rental law changes from 1 March 2026: https://rtb.ie/renting/rental-law-changes-from-1-march-2/
- RTB changes from 14 Sept 2026: https://rtb.ie/about/news/important-changes-to-rental-law-from-14-september-2026/
- RTB rent setting notice campaign (23 Nov 2026): https://rtb.ie/about/news/rtb-launches-rent-setting-notice-awareness-campaign/
- RTB student renting page: https://rtb.ie/students/
- RTB SSA page: https://rtb.ie/renting/types-of-tenancies/student-specific-accommodation/
- RTB Student Renting Handbook (Aug 2026): https://rtb.ie/wp-content/uploads/2026/08/Student-Renting-Handbook-WEB-English.pdf
- RTB "Renting to students? The Landlord Guide" (Aug 2026): https://rtb.ie/wp-content/uploads/2026/08/Guide-for-landlords.pdf
- HEA Eurostudent 9 report (2025 survey; Sept 2026): https://hea.ie/assets/uploads/2026/09/Eurostudent-9-Report-September-2026-FINAL.pdf ; announcement https://hea.ie/2026/09/23/new-hea-eurostudent-report-highlights-student-experiences-in-ireland/
- HEA Key Facts (2024/25 figures; 2026 page password-protected): https://hea.ie/statistics/data-publications/key-facts-figures/
- Revenue Rent Tax Credit - child's accommodation: https://www.revenue.ie/en/personal-tax-credits-reliefs-and-exemptions/land-and-property/rent-credit/used-by-child.aspx ; qualifying conditions: https://www.revenue.ie/en/personal-tax-credits-reliefs-and-exemptions/land-and-property/rent-credit/qualifying-conditions.aspx ; how to claim: https://www.revenue.ie/en/personal-tax-credits-reliefs-and-exemptions/land-and-property/rent-credit/how-to-claim.aspx
- Garda student fraud warning 25 Aug 2026 (503 when fetched; content via Southern Star/Echo): https://www.garda.ie/en/about-us/our-departments/office-of-corporate-communications/press-releases/2026/august/25-08-2026-an-garda-siochana-issues-student-fraud-warning-ahead-of-cao-offers-25th-august-2026.html
- CCPC column 9 Sept 2026: https://www.ccpc.ie/news-and-media/news/article/2026/09/09/student-accommodation--how-can-i-tell-the-genuine-from-a-scam
- Daft.ie Rental Report Q3 2026: https://www.daft.ie/report/rental/daft-ie-rental-report-2026q3-update.pdf ; Q1 2026: https://www.rte.ie/documents/news/2026/05/daft.ie-rental-report-2026q1.pdf ; archive: https://www.daft.ie/report
- DCU cost of attending 2025/26 (away from home): https://www.dcu.ie/sites/default/files/inline-files/cost-of-attending-university-2025.26-away-from-home.pdf
- UCC landlord/homeowner page: https://www.ucc.ie/en/accommodation/landlordorhomeowner/ ; UL accommodation guide: https://ul.ie/media/53673/download ; Maynooth guidance: https://www.maynoothuniversity.ie/sites/default/files/assets/document//Student-Tenant-Landlord-Relationship.pdf
- IPOA: https://www.ipoa.ie/ ; statements https://ipoa.ie/ipoa-statement-on-the-rtbs-quaterly-report/ , https://ipoa.ie/give-smaller-landlords-a-reason-to-stay-ipoa-calls-for-rental-market-reset-in-budget-2027/

Secondary (news / professional)
- Sherry FitzGerald student accommodation review (17 Feb 2026): https://sherryfitz.ie/news/shortage-of-at-least-38900-student-bedspaces-across-dublin-and-the-three-regional-centres-of-cork-galway-and-limerick-at-the-end-of-2025
- Irish Times, PBSA Council VAT ask (3 Sept 2026): https://www.irishtimes.com/business/2026/09/03/student-accommodation-lobby-group-seeks-vat-removal-from-building-costs-for-student-beds/
- Irish Times, NSAS 42,000 beds (24 Mar 2026): https://www.irishtimes.com/ireland/education/2026/03/24/after-two-year-delay-government-announces-plan-for-42000-new-beds-for-students ; Irish Examiner digs +10,000: https://www.irishexaminer.com/news/politics/arid-41816054.html ; gov.ie strategy (403): https://www.gov.ie/en/department-of-further-and-higher-education-research-innovation-and-science/publications/national-student-accommodation-strategy-2026-2035
- Irish Times, on-campus prices 2025/26 (11 Aug 2025): https://www.irishtimes.com/ireland/housing-planning/2025/08/11/student-accommodation-ucd-has-the-most-expensive-campus-room-at-11888
- Irish Times, Galway service charges (30 Sept 2025): https://www.irishtimes.com/ireland/housing-planning/2025/09/30/galway-students-face-18-rise-in-accommodation-costs
- Irish Times, rent-a-room (29 Aug 2025): https://www.irishtimes.com/your-money/2025/08/29/rent-a-room-offers-homeowners-a-14000-tax-free-windfall-and-students-a-place-to-stay
- Irish Times, digs (20 May 2024): https://www.irishtimes.com/ireland/education/2024/05/20/unregulated-student-digs-a-home-away-from-home-or-an-isolating-experience
- Irish Times, rent-a-room increase (11 Oct 2026): https://www.irishtimes.com/ireland/2026/10/11/will-rent-a-room-scheme-increase-encourage-more-landlords-to-participate/
- William Fry Budget 2027: https://www.williamfry.com/knowledge/budget-2027/ ; ACCA Budget 2027: https://abmagazine.accaglobal.com/global/articles/2026/oct/business/budget-2027--key-measures.html
- Irish Examiner, Rent Tax Credit claims (27 Jan 2026): https://www.irishexaminer.com/news/politics/arid-41782682.html
- Echo Live, Garda fraud statistics (25 Aug 2026): https://www.echolive.ie/nationalnews/arid-41901532.html ; Southern Star (25 Aug 2026): https://www.southernstar.ie/news/an-garda-siochana-issues-student-fraud-warning-ahead-of-cao-offers-4372862 ; Law Society Gazette (25 Aug 2025): https://www.lawsociety.ie/gazette/top-stories/2025/august/spike-in-digs-fraud-as-students-return-to-college/
- Irish Times, Scamwatch/ICOS survey (15 Aug 2024): https://www.irishtimes.com/ireland/education/2024/08/15/scamwatch-threshold-urges-students-to-carry-out-thorough-checks-before-paying-rental-deposits
- Irish Times, CAO/accommodation (26 Aug 2026): https://www.irishtimes.com/ireland/housing-planning/2026/08/26/third-level-students-warned-of-tightening-accommodation-options-as-cao-offers-come-in/
- Irish Times, deposits (28 Apr 2024): https://www.irishtimes.com/ireland/housing-planning/2024/04/28/some-landlords-ghosting-tenants-seeking-deposits-imposing-unnecessary-cleaning-fees ; Irish Examiner, Threshold (22 Jan 2025): https://www.irishexaminer.com/news/arid-41558740.html
- RTE, SCSI monitor (14 Sept 2025): https://www.rte.ie/news/2025/0914/1533340-landlords-estate-agents
- Irish Examiner / Roscommon Herald, IPOA (27 May 2026): https://www.irishexaminer.com/business/economy/arid-41852253.html ; https://www.roscommonherald.ie/ireland-facing-a-rental-market-takeover-by-institutional-investors-ipoa-warns_arid-99520.html
- Irish Times letter, PBSA Council (11 Feb 2026): https://www.irishtimes.com/opinion/letters/2026/02/11/new-rental-laws-see-missed-opportunity-for-student-accommodation
- TheJournal, agent admin fee (20 Sept 2025): https://www.thejournal.ie/letting-agent-fees-6814943-Sep2025/
- TheJournal, Rent Tax Credit/RTB number (1 Oct 2024): https://www.thejournal.ie/?p=6502243

Vendors / reviews
- TenantSync: https://tenantsync.ie/ ; Capterra (403): https://www.capterra.com/p/10032949/TenantSync/
- Landlord Studio pricing: https://www.landlordstudio.com/pricing ; Xero app listing (IE): https://apps.xero.com/ie/app/landlord-studio ; Irish App Store: https://apps.apple.com/ie/app/landlord-studio/id1109898840 ; app reviews aggregator: https://justuseapp.com/en/app/1109898840/landlord-studio/reviews ; Trustpilot: https://uk.trustpilot.com/review/www.landlordstudio.com ; Capterra IE (snippet): https://www.capterra.ie/reviews/182473/landlord-studio
- TenantCloud Trustpilot: https://uk.trustpilot.com/review/www.tenantcloud.com ; G2 (403, snippet): https://www.g2.com/products/tenantcloud/reviews ; Capterra (403, snippet): https://www.capterra.com/p/133029/TenantCloud/reviews/
- Goodlord Trustpilot: https://uk.trustpilot.com/review/www.goodlord.co
- PayProp Trustpilot: https://www.trustpilot.com/review/www.payprop.com
- RentRedi Trustpilot: https://www.trustpilot.com/review/rentredi.com
- TurboTenant Trustpilot: https://www.trustpilot.com/review/turbotenant.com
- Buildium Trustpilot: https://www.trustpilot.com/review/buildium.com
- Arthur Online Trustpilot: https://uk.trustpilot.com/review/arthuronline.co.uk ; Capterra (snippet): https://www.capterra.com/p/145260/Arthur-Online/reviews/
- HousingAnywhere Trustpilot: https://ie.trustpilot.com/review/housinganywhere.com
- Daft.ie Trustpilot: https://ie.trustpilot.com/review/www.daft.ie
- RTB Trustpilot: https://ie.trustpilot.com/review/rtb.ie
- boards.ie threads (403 to fetcher; snippet-level): https://www.boards.ie/discussion/2057545220/renting-to-multiple-individuals ; https://www.boards.ie/discussion/2057976718/rent-for-last-month-of-tenancy ; https://www.boards.ie/discussion/2056367673/breaking-a-12-month-lease ; https://www.boards.ie/discussion/2058402254/non-resident-landlord-avoiding-management-fees ; https://www.boards.ie/discussion/comment/123259751
- Low-quality fee guide (flagged): https://perfectproperty.pages.dev/estate-agent-fees-comparison
- PBSA listing snapshots (via search snippets): https://www.casita.com/student-accommodation/1121-montrose-dublin-ireland ; https://www.casita.com/student-accommodation/1170-liv-student-dublin-dublin-ireland ; https://www.studentcrowd.com/student-accommodation-l1054971-dublin
- RTB tribunal report referencing WhatsApp (snippet): https://rtb.ie/wp-content/uploads/2025/11/TR1124-008281-DR0424-94975-Tribunal-report.pdf
