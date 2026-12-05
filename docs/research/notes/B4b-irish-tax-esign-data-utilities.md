# B4b — Irish tax, e-signature, data-protection, consumer & utility rules → features for a student-letting app

Research date: **5 December 2026**. Jurisdiction: Republic of Ireland. Context: landlords who own several houses let **room-by-room to third-level students**. Usually one **joint lease** per house, sometimes **one lease per room**. Terms follow the academic year and are usually under 12 months.

**Evidence labels used throughout**
- **[P]** = primary source, fetched and read on 5 Dec 2026. This covers revenue.ie, rtb.ie, revisedacts.lawreform.ie, dataprotection.ie, cru.ie, statute text, and RTB, Revenue and DPC PDFs.
- **[S]** = secondary source, such as a law firm, news outlet or accountancy body.
- **[K]** = background knowledge that I could not re-verify in this session. The web-search budget ran out part-way through, and irishstatutebook.ie, gov.ie, citizensinformation.ie and oireachtas.ie returned 403 to automated fetches. Treat [K] items as "verify before relying".
- **[I]** = my own inference or recommendation.

---

## 1. Summary (most decision-relevant first)

1. **Rent Tax Credit (RTC) is the biggest tenant-facing tax feature.**
   - Values [P]:
     - 2022–2023: €500 single / €1,000 jointly assessed couple.
     - 2024–2026: €1,000 / €2,000. The 2024 increase was applied retrospectively by Finance Act 2024.
   - Finance Act 2025 extended the credit to **31 Dec 2028** [P: Revenue TDM 15-01-11A, Dec 2025].
   - **Budget 2027** (6 Oct 2026) raises it to **€1,150 / €2,300 for 2027 and 2028** [S: KPMG, Grant Thornton, Chartered Accountants Ireland, Irish Times]. The legal vehicle is the **Finance (No. 2) Bill 2026**, published 19 Oct 2026. An "as amended" text exists. **I could not confirm enactment as at 5 Dec 2026.**
   - The credit is 20% of rent that both **fell due and was paid** in the calendar (tax) year, capped at the amounts above and limited to the claimant's income tax.
2. **RTC depends on the landlord's RTB compliance.** Revenue TDM 15-01-11A [P] says:
   - Where a tenancy must be RTB-registered, it must actually be registered for the tenant to qualify.
   - Digs and rent-a-room licences qualify without registration.
   - Claimants are asked for: the landlord's **name, correspondence address (with Eircode), residence status and PPSN or tax reference**; the **LPT property ID**; the **RTB registration number** (format `RTXXXX-XXXXXXXX`); tenancy start and end dates; and gross rent paid.
   - Landlords "should provide this information to a tenant at the commencement of a tenancy". Alternatively they can lodge it directly with Revenue through myEnquiries.
   - Deposits, utilities, board, laundry, repair contributions and **prior-year arrears are excluded**.
   - The RTB shares tenancy data with Revenue every year (RTA s.147A(1)(a)). From 1 Mar 2026, Revenue can also request further details on possibly unregistered tenancies, **including PPSNs** (s.147A(1)(b)) [P: RTB privacy statement].
3. **Parents can claim the RTC for a student child** [P]. The conditions are:
   - The child is on an approved course. This means an undergraduate course of at least 2 years, or a postgraduate course of 1–4 years. **PhDs are excluded.**
   - The child was **under 23 at the start of the tax year in which they first started an approved course**.
   - The property is the child's main residence during term.
   - There is **no family relationship of any kind** with the landlord.
   - Digs and rent-a-room arrangements also qualify for parents (Finance (No. 2) Act 2023, retrospective to 2022).
   - SUSI grants do not disqualify. HAP, RAS and Rent Supplement do.
   - On a joint lease, each payer claims only their own share. An occupant the landlord has not consented to cannot claim.
4. **Rent-a-Room Relief:**
   - Current limit: **€14,000/yr gross** (since 2017), including meals and laundry. If income goes over the limit, **the whole amount becomes taxable**.
   - Lets of 28 consecutive days or less are excluded, unless the occupant is a student or meets another listed exception [P: TDM 07-01-32, Jan 2026].
   - **From 1 Jan 2027: €16,000**. Separately, the relief extends to new detached "auxiliary dwellings" of 32–45 m² from **27 Jul 2026 to 31 Dec 2030** [S: KPMG, Grant Thornton, Finance (No. 2) Bill 2026].
   - It applies only where the landlord **lives in the house**. It is therefore **not available to the founder's core customers** (multi-house landlords), only to a possible "digs" segment.
5. **Landlord tax compliance hooks** [P]:
   - Allowable expenses include **RTB registration costs**, insurance, repairs, management fees and wear-and-tear (**12.5%/yr over 8 years**).
   - **Mortgage interest is deductible only while the tenancy is RTB-registered.**
   - **LPT and the landlord's own labour are not deductible.**
   - **Residential Premises Rental Income Relief (RPRIR):** €600 (2024), €800 (2025), €1,000 (2026) and €1,000 (2027). It requires RTB-registered tenancies, LPT compliance and a valid tax clearance certificate on 31 December. No extension beyond 2027 was found.
   - Net rental income of €5,000 or less is returned through myAccount. Above €5,000, the landlord must use self-assessment (Form 11, due 31 October of the following year).
   - Records must be kept for **6 years** under s.886 TCA [K].
6. **Non-resident landlords: an operational trap for tenants.**
   - Where rent is paid directly to a non-resident landlord, **each paying tenant must withhold 20%** and file a Rental Notification (RN) on Revenue's NLWT system (myAccount or ROS).
   - Revenue expects individual tenants to file within about **7 days of paying**, and collection agents by the 1st of the following month [P: TDM 45-01-04A, Oct 2025].
   - The alternative is an **Irish-resident collection agent**.
   - Form R185 is obsolete for rents paid after 30 Jun 2023.
7. **E-signing student tenancies is legally low-risk, and the RTB itself endorses it.**
   - Electronic Commerce Act 2000 **s.10(1)(b)** carves out "the law governing the manner in which an interest in real property (including a leasehold interest in such property) may be created, acquired, disposed of or registered, other than contracts (whether or not under seal) for the creation, acquisition or disposal of such interests" [P].
   - **The ECA contains no short-lease exception.** But tenancies "from year to year or any lesser period" need **no writing at all** under Deasy's Act s.4 [S]. LCLRA 2009 s.63 exempts "a grant … of a tenancy not required to be by deed" from the deed rule [P].
   - The **RTB's own March 2026 template** includes clause 45: *"The Landlord and the Tenant agree that this Agreement and any amendments to it may be entered into and signed electronically."* [P]
   - Since **1 Mar 2026**, RTA s.6(1)(ca) allows service of notices **by email or other electronic contact point**, provided the sending system keeps a record [P].
   - ECA s.13(2)(b): an e-signature to a private person requires that person's **consent** [P].
   - Safest approach: an advanced e-signature (AES) with explicit consent and a full audit trail. Use wet ink, or a qualified e-signature (QES) plus legal advice, for terms over one year and for any deed.
8. **GDPR: the DPC's landlord guidance is specific** [P: DPC guidance, July 2019].
   - **No PPSN, bank details, utility bills, references or ID at the viewing or application stage.** These may be collected only from the preferred applicant once an offer is made.
   - Collecting the PPSN to register with the RTB falls under Art 6(1)(c), **legal obligation**.
   - Avoid relying on consent, because of the power imbalance between landlord and tenant.
   - **Delete references once the tenancy is taken up.**
   - RTA s.136(1)(f) requires the tenant's PPSN "unless it cannot be ascertained by reasonable inquiry". The RTB online system treats it as optional [P].
9. **Consumer law applies to standard tenancy agreements** [P].
   - Consumer Rights Act 2022 **Part 6** (unfair terms; ss.126–140) covers consumer contracts concluded from 29 Nov 2022. It has **no land or tenancy exclusion**.
   - s.134 requires terms to be transparent.
   - s.132(1)(h) blacklists a term giving the trader a shorter termination notice period than the consumer.
   - Schedule 5 grey-lists disproportionate compensation, unilateral variation, automatic renewal and terms the consumer never saw.
   - **Part 5 (distance-selling information and 14-day cancellation) excludes "a contract for rental of accommodation for residential purposes"** (s.97(3)(b)). An online-signed lease therefore carries **no cooling-off right**.
10. **Utilities:**
    - **I found no CRU rule on landlords reselling electricity, and no Irish "maximum resale price"** (unlike Ofgem in Great Britain). The Electricity Regulation Act 1999 licenses "supply … to final customers", meaning customers who buy for their own use [P].
    - The binding constraints come from **RTB rules** [P: RTB Student Handbook, Aug 2026]:
      - Utility "service charges" must be set out in the agreement.
      - If billed separately, they may rise only in line with actual cost.
      - If included in rent, they are capped by rent control.
      - They cannot be used to get around rent control.
      - **Tenants cannot be asked to pay upfront for utilities.**
      - Deposits may be docked for unpaid utility bills.
    - CRU Supplier Handbook [P]: installing a prepayment meter for a tenant needs auditable landlord permission, but **Smart PAYG needs none**.
11. **TV licence:** €160/yr [P: tvlicence.ie]. The duty falls on whoever "keep[s] or ha[s] in his or her possession" a TV set (Broadcasting Act 2009 s.142). "Premises" includes "a part of a building occupied as a separate dwelling … whether or not the occupier … shares … any accommodation, amenity or facility" (s.140) [P]. So a house on **one joint lease ≈ one licence**, while **separately let rooms with TVs may each need one** [I]. The revised Act (to 12 Jun 2026) shows no Part 9 amendments.
12. **Waste:** under the model household-waste bye-laws, every household must use an **authorised collector** (or regularly use a civic amenity site) and keep **documentary evidence**. Penalties are a fixed payment notice of up to **€75** and, on conviction, a fine of up to **€2,500** [P: mywaste.ie]. The landlord must provide suitable pest-proof bins [P: RTB template clause 32].
13. **AML:** property service providers acting as letting intermediaries are AML "designated persons" **only where monthly rent totals ≥ €10,000** (CJA 2010 s.25(1)(f), from 23 Apr 2021) [P]. The EU AML Regulation (from 10 Jul 2027) keeps the €10k/month letting threshold [K]. **Student lettings fall far below it.**
14. **New find — stamp duty.** A residential lease is exempt only if the term is ≤35 years (or indefinite) **and annual rent ≤ €50,000** (leases executed on or after 18 Dec 2023). Otherwise duty is **1% of average annual rent** [P: Revenue]. A **joint lease of a large student house** (for example 6–8 rooms × €750–900 a month) can exceed €50k a year. Separate room leases will not [I].

---

## 2. Rule profiles and comparison tables

### 2.1 Rent Tax Credit (s.473B TCA 1997) — Revenue TDM Part 15-01-11A (last updated Dec 2025) [P]

**Values by year**

| Tax year | Single | Jointly assessed couple | Status |
|---|---|---|---|
| 2022 | €500 | €1,000 | Law [P] |
| 2023 | €500 | €1,000 | Law [P] |
| 2024 | €1,000 | €2,000 | Law; increase was retrospective (Finance Act 2024) [P] |
| 2025 | €1,000 | €2,000 | Law [P] |
| 2026 | €1,000 | €2,000 | Law (extended to 2028 by Finance Act 2025) [P] |
| 2027 | **€1,150** | **€2,300** | Budget 2027 / Finance (No. 2) Bill 2026 s.4 (section numbering changed between versions [S]). **Enactment unconfirmed** at 5 Dec 2026 [S] |
| 2028 | **€1,150** | **€2,300** | As 2027 [S] |
| 2029+ | — | — | Not legislated |

**Mechanics** [P]
- Credit = lowest of (a) 20% × rent paid, (b) 20% × "specified amount", and (c) the claimant's income tax. The specified amount is €5,000 single / €10,000 couple for 2024–2028, which rises to €5,750 / €11,500 under the 2027 change [I: arithmetic].
- The credit is not set against USC or PRSI.
- There is **one credit per year per claimant**, however many properties or children are involved. Example 18: three children at UCD, but the couple's credit is still capped at €2,000.
- Parents who are not jointly assessed can each claim up to the single cap on their own contribution (Example 19).

**Qualifying payment** [P]
- Means amounts paid for "use, occupation, enjoyment and special possession".
- **Excludes:** security deposit, repair or maintenance contributions, and "board, laundry or other services". The overview page also excludes **utilities**.
- Digs with meals must be apportioned. Revenue says landlords "should assist their tenants in breaking down the rental payment" (Example 2).
- Rent must have **fallen due and been paid in the same tax year**. Paying last year's arrears this January does not count (Example 3).

**Qualifying tenancy** [P]
- Either (1) an RTB-registrable tenancy that **has been registered**, or (2) a **licence of room(s) in another person's principal private residence** (digs or rent-a-room).
- Excluded: tenancies of 50 years or more, and rent-to-buy arrangements.
- It must be "entered into with the consent of the landlord". An unauthorised sharer cannot claim (Example 4).

**Excluded claimants and landlords** [P]
- Supported tenants (HAP, RAS, Rent Supplement), even if they pay a top-up.
- **SUSI recipients are not excluded.**
- Landlords that are Approved Housing Bodies or Housing Associations.
- Ministers and Oireachtas members, for allowance-funded accommodation.

**Relationship tests** [P]

| Scenario | Rule |
|---|---|
| Tenant's own home or second home | Excluded if the landlord is the tenant's parent or child. Other relatives are allowed only if the tenancy is RTB-registrable **and** registered. So a digs arrangement with a relative is excluded. |
| Parent paying for a child | **No relationship of any kind** between the claimant or child and the landlord |

**Child conditions** [P]
- The child is on an approved course. This includes EU and UK courses, but the **property must be in the State**.
- It is the child's main residence during term. Going home at weekends is fine.
- The child was **under 23 at the start of the tax year in which they first started an approved course**.
- The parent must give the **child's PPSN, date of birth and course details**.

**Claim process** [P]
- **Prior years:** myAccount → "Review your tax for the previous 4 years" → Income Tax Return → Tax Credits & Reliefs → "You and Your Family" → Rent Tax Credit. Chargeable persons claim on Form 11.
- **Current year (PAYE):** myAccount → "Manage your tax [current year]". The portion of the credit already due is refunded through payroll (on the cumulative basis), and the rest is spread over the remaining pay periods.
- No documents are uploaded at claim stage. Revenue runs compliance checks and may withdraw relief if documents are not provided. **Revenue may ask the landlord directly** for documents.

**Information the claimant is asked for** (TDM §7.1) [P]

| # | Item | Who in practice holds it | App can supply? |
|---|---|---|---|
| 1 | Whether the property is used by the claimant or by their child | Tenant/parent | Prefill |
| 2 | Child's PPSN, date of birth, course | Parent | No. Parent's own data; do not collect [I] |
| 3 | Purpose of use (PPR, second home, approved course) | Tenant | Prefill |
| 4 | Property address with **Eircode** | Landlord | **Yes** |
| 5 | **LPT property ID** | Landlord | **Yes** |
| 6 | Tenancy type (RTB-registered or rent-a-room) | Landlord | **Yes** |
| 7 | **RTB registration number** (`RTXXXX-XXXXXXXX`) | Landlord (RTB letter) | **Yes** |
| 8 | Tenancy start and estimated end date | Lease | **Yes** |
| 9 | Family relationship with the landlord | Tenant | Tenant declares |
| 10 | Landlord or agent **name, address with Eircode, residence status, PPSN/tax reference** | Landlord | **Yes, with landlord opt-in.** Alternative: landlord lodges it via myEnquiries |
| 11 | Name of payee if different (e.g. agent) | Landlord | **Yes** |
| 12 | **Gross rent paid in the year** (excluding deposit, utilities, services, prior-year arrears) | Ledger | **Yes**, per payer and per calendar year |

Revenue: "Landlords are expected to help their tenants claim their entitlements." Landlords "should provide a copy of the rental agreement to tenants at the commencement of a tenancy" and statements on request "as soon as possible" [P].

### 2.2 Rent-a-Room Relief (s.216A TCA) — TDM Part 07-01-32 (last updated Jan 2026) [P]

| Item | Rule |
|---|---|
| Who | Individuals only; not companies or partnerships |
| Where | Room(s) in the landlord's **sole or main residence** in the State. The landlord may be renting it themselves. Self-contained units **attached** to the home qualify (e.g. basement flat, converted attached garage). **Detached units do not**, except the new auxiliary-dwelling extension below |
| Annual limit | €10,000 (2008–14) → €12,000 (2015–16) → **€14,000 (2017–2026)** → **€16,000 from 1 Jan 2027** [S: Bill]. Split equally between co-owners. From 2027 the limit covers the main residence plus any qualifying auxiliary dwelling [S] |
| Auxiliary dwellings | New detached units of **32–45 m²** under the 2026 planning exemption, with local-authority notification. Applies **27 Jul 2026 – 31 Dec 2030** [S: KPMG, Grant Thornton] |
| Gross test | Gross receipts **including meals, cleaning and laundry**; no expenses deducted. If the limit is exceeded, **all** income is taxable, not just the excess |
| Short lets | Excluded if the letting is ≤28 consecutive days (from 2019), **unless** the occupant is (i) incapacitated, (ii) staying ≥4 consecutive days a week for ≥4 consecutive weeks, or (iii) **a full- or part-time student in the State**, including language students |
| Family | Rent paid by a child to a parent (or the parent's spouse or civil partner) does not qualify. Other relatives are fine |
| Employer link | Excluded where the payer is the landlord's employer or a connected person |
| Effect | The income is also exempt from PRSI and USC. It must still be shown on the tax return ("Exempt Income"). The landlord can opt out each year. Mortgage Interest Tax Credit and CGT principal-private-residence relief are unaffected |
| RTB | Registration is **not** required where landlord and occupier share the same self-contained unit (a licence). It **is** required for a self-contained unit within the landlord's home |
| RTC interaction | The tenant can still claim the RTC unless related to the landlord. Parents can claim for digs unless related |

**Tenancy, licence and SSA status**

| Arrangement | Legal form | RTB registration | RTB disputes | RTC available? | Rent-a-room relief? |
|---|---|---|---|---|---|
| Private house share. Landlord lives elsewhere; joint lease or per-room leases. **This is the founder's core case** | Tenancy | **Yes**: within 30 days / one month of start, then annually; €40 each | Yes | Yes, if registered and unrelated (relatives: only if registered) | **No** |
| Student Specific Accommodation (PBSA or university) | Tenancy or licence. Each room is a separate registration | Yes, using a Tenancy Data Sheet | Yes | Yes | No |
| Digs: room in the landlord's own home | **Licence**, outside the RTB | No | No | Yes, if unrelated; parents too if unrelated | **Yes** (≤€14k; €16k from 2027) |

Sources: RTB Student Renting Handbook (Aug 2026), RTB student landlord guide (Aug 2026), TDMs [P]. The RTB says calling something a "licence" doesn't make it one. It looks at the nature of the agreement, whether the property is shared with the landlord, the tenant's control and the parties' intention [P].

### 2.3 Landlord income-tax record keeping and reliefs [P unless marked]

| Rule | Source | App feature [I] |
|---|---|---|
| Rental profit is taxed under Case V. Keep "full and accurate records of all expenses for each rental property" | revenue.ie: what expenses are allowed | Per-property ledger of income and expenses, with receipts attached |
| **Allowable:** rates, ground rent, fire and public-liability insurance, maintenance (cleaning, decorating), repairs, pre-letting management, advertising, legal and accountancy fees, **landlord-borne services not repaid by tenants** (electricity, heating, phone, service charges, water, refuse), certain mortgage-protection premiums, expenses between lettings, capital allowances, retrofitting deduction, **"the cost of registering with the RTB"** | revenue.ie: allowed | Revenue-aligned expense categories; utility pass-through accounting (recharges are income, bills are expenses) |
| **Mortgage interest** is deductible only if the loan funded purchase, improvement or repair, and **only while the tenancy is RTB-registered** | revenue.ie: allowed | Warn if RTB registration has lapsed, because it puts the interest deduction at risk |
| Wear-and-tear: **12.5%/yr for 8 years** on furniture and white goods | revenue.ie; TDM 07-01-32 fn 4 | Asset register with depreciation schedule |
| **Not allowable:** most pre-letting expenses, post-letting expenses, capital improvements, uneconomic lettings, gaps where the landlord occupied the property, interest before first letting, **LPT**, own labour | revenue.ie: not allowed | Flag non-deductible items |
| Filing: net rent ≤€5,000 → myAccount (Form 12); >€5,000 → self-assessment Form 11 via ROS. Deadline **31 Oct** of the following year | revenue.ie | Year-end Form 11 rental schedule export |
| **Residential Premises Rental Income Relief** (s.480C): lowest of the cap or 20% of Case V income. Caps: **€600 (2024), €800 (2025), €1,000 (2026), €1,000 (2027)**; one relief per year. On 31 Dec the landlord must own the premises, hold a **valid tax clearance certificate**, be **LPT-compliant**, and have the premises rented under an **RTB-registered tenancy** (or actively marketed etc.). Not available if let to a connected person. Clawback if the property leaves the market (4-year rule [S]) | revenue.ie RPRIR pages; TDM 15-03-04 | RPRIR eligibility checklist on 31 Dec, covering RTB status, LPT, tax clearance expiry and connected persons |
| Record retention **6 years** (s.886 TCA) | [K] irishstatutebook (fetch blocked) | Retention policy of at least 6 years after the end of the tax year, longer if under enquiry |
| RTB data goes to Revenue annually (s.147A(1)(a)): names, addresses, Eircode, start date, rent and frequency, active status. From 1 Mar 2026, Revenue may request more on possibly unregistered tenancies, incl. PPSNs (s.147A(1)(b)) | RTB privacy statement | Reconcile the RTB-registered rent with the ledger, and warn on mismatches |
| **RTB fees:** €40/yr per tenancy (private and SSA); late €10/month (resumed 1 Mar 2024); composite €170 (the page contradicts itself on "up to 10" vs "10 or more"). No fee for a further registration within 12 months if made within one month of the new tenancy | rtb.ie registration fees | Fee forecast; deductible-expense auto-entry |

### 2.4 Non-resident landlords: NLWT (ss.238, 1034, 1041 TCA) — TDM 45-01-04A (updated Oct 2025) [P]

- A tenant paying rent **directly** to a landlord whose usual place of abode is outside the State must deduct **20%** (standard rate), pay it to Revenue and file an **RN**. The RN includes the landlord's name and address, the **LPT ID**, and the landlord's email and phone.
  - Filing is through **myAccount ("Manage My Record" → Manage NLWT) or ROS**.
  - Options are a single RN, a monthly repeat RN with direct debit (the first debit must be more than 7 days ahead), or a CSV batch.
  - The tenant gives the landlord a PDF acknowledgement.
- **Timing.** The law says "forthwith". Revenue reads this as **≤7 days after payment** for individual tenants. Collection agents must file by the **1st day of the following month**. Weekly payers may file one monthly RN.
- **Liability.** A tenant who pays 80% but never remits the 20% is liable for it.
- **Joint ownership with one non-resident owner:** an RN is needed for that owner's share.
- **Collection agent:** any **Irish-resident** person the landlord chooses.
  - If the agent operates NLWT, it is **not** chargeable and the landlord files their own Form 11 or CT1 claiming the credits.
  - If it does not, it is a chargeable agent under s.1034 and must file and self-assess.
- **Form R185** is obsolete for rents paid after 30 Jun 2023.
- **App relevance [I]:** in a shared student house paying a non-resident landlord directly, **every paying student** would need to operate NLWT. The app should:
  - capture landlord residence status at onboarding;
  - show tenants a net (80%) payment amount plus a prepared RN data sheet, or push the landlord towards an Irish-resident collection agent;
  - **not** become the collection agent by default, because that brings liability.

### 2.5 Stamp duty on leases (Stamp Duties Consolidation Act 1999) [P: revenue.ie]

| Item | Rule |
|---|---|
| Residential exemption | Lease of a house or apartment where the **term is ≤35 years or indefinite and annual rent is ≤ €50,000**. This applies to leases executed from 18 Dec 2023; earlier thresholds differ. No return is needed when exempt |
| Rate if not exempt | **1% of average annual rent** (term ≤35 years); 6% for 35–100 years; 12% for >100 years |
| Licences | Not chargeable, except under s.31B. A "licence" with the characteristics of a lease is charged as a lease |
| Filing | Stamp Duty Return on ROS, or Form SDR 3E via myEnquiries for PAYE-only filers |
| [K] | The accountable person for a lease is normally the **lessee**. Filing and payment are due within 44 days of execution. **Verify.** I could not confirm how "annual rent" is computed for terms under 1 year |
| App relevance [I] | Warn when the **total annual rent on a joint lease exceeds €50,000** (e.g. 6 rooms × €700 × 12 = €50,400). Per-room leases stay under the threshold |

### 2.6 Electronic signatures and tenancy formalities

**Statutory map**

| Instrument | Formal requirement | Source | E-sign OK? | Recommended level [I] |
|---|---|---|---|---|
| Student tenancy ≤1 year (Sept–May, semester, SSA ≤41 weeks) | **No writing needed.** Deasy's Act s.4 requires a deed or signed note in writing only for terms "not being from year to year or any lesser period" [S]. LCLRA 2009 s.62(1) requires a deed for legal estates "subject to section 63"; s.63 exempts "a grant or assignment of a tenancy not required to be by deed" [P]. The RTB says agreements "can be oral, written or implied" [P] | Deasy's Act s.4 [S]; LCLRA ss.62–63 [P]; RTB Handbook [P] | **Yes.** No formality is needed, so the ECA s.10 carve-out does not bite [I]. **RTB template clause 45 expressly contemplates it** [P] | AES-grade: email + SMS OTP, identity binding, tamper-evident PDF, audit trail, explicit consent clause |
| Fixed term >1 year | Deed or note in writing **signed by the landlord** or an agent authorised in writing (Deasy's s.4) [S] | as above | **Risky.** s.10(1)(b) means ECA s.13 cannot be relied on for "the manner in which [a leasehold interest] may be created". eIDAS Art 2(3) leaves national form rules intact [K] | Wet-ink landlord signature, or QES only after legal advice. Tenant may still e-sign [I] |
| Agreement for lease, reservation or holding-deposit contract | Contract for the disposition of land: needs writing and signature to be enforceable (LCLRA s.51(1); "conveyance" includes a lease) [P] | ECA s.10(1)(b) **carve-back**: "other than contracts (whether or not under seal) for the creation, acquisition or disposal of such interests" [P] | **Yes** | AES |
| Licence (digs, SSA licence) | Not an interest in land | CMS guide: licences to occupy can be e-signed [S] | **Yes** | SES/AES |
| Deed (e.g. a lease over 21 years, or company execution) | Individual: signed in the presence of an attesting witness and delivered (LCLRA s.64(2)) [P] | — | **No** in practice | Wet ink |
| Notices (rent review, warning, termination) | In writing; termination notice signed (RTA s.62 [K]) | RTA s.6(1)(ca): from **1 Mar 2026** service may be "by electronic means to an email address … or other electronic contact point used by the person … where a record that the notice … has been sent is made for the sender" [P] | **Service by email: yes.** Signature format: no RTB guidance found | Sign with a wet-ink scan or AES; email with logged delivery; send to the RTB **at the same time** (otherwise invalid) [P: RTB Feb 2026] |
| Parent guarantor agreement | A guarantee must be in writing and signed (Statute of Frauds (Ireland) 1695 s.2) [K] | Not excluded by ECA s.10 [I] | Yes, with consent | AES, with the guarantor's identity verified |
| Inventory, deposit receipt, house rules | None | — | Yes | SES |

**Electronic Commerce Act 2000** (revised to 1 Jun 2025; current as of 27 Nov 2026) [P]
- **s.10(1):** "Sections 12 to 23 are without prejudice to—" four categories:
  - (a) wills, codicils and testamentary instruments, trusts and enduring powers of attorney;
  - **(b)** the real-property carve-out quoted in §1(7) above;
  - (c) affidavits and statutory or sworn declarations;
  - (d) court and tribunal rules.
  - This applies "except to the extent that regulations under section 3 may from time to time prescribe".
- **s.10(2):** the Minister may extend the Act to these areas by regulation.
- The only use so far is the **Electronic Commerce Act 2000 (Application of sections 12 to 23 to Registered Land) Regulations 2022** (in force 9 Feb 2022). These let Tailte Éireann (formerly the PRA) accept e-documents. Practice has **not changed** [S: Maples Feb 2024; Philip Lee 2022/2024].
- **s.13(1):** where law requires or permits a signature, "an electronic signature may be used".
- **s.13(2)(b):** for a private person, only "if the person to whom the signature is required or permitted to be given consents". Consent can be implied, but best practice is an express clause [S: CMS].
- **s.12:** writing can be electronic, subject to the recipient's consent.
- **s.16:** where a seal is required, an advanced e-signature based on a qualified certificate can satisfy it.
- **s.19:** electronic contracts shall not be denied validity.
- The Law Society asked in 2024 for s.10 to be amended [S]. **No amendment had been made** as of the revised text.

**eIDAS (Regulation (EU) 910/2014)** [K]
- Art 25(1): an e-signature shall not be denied legal effect or admissibility solely because it is electronic or is not qualified.
- Art 25(2): a **QES has the equivalent legal effect of a handwritten signature**.
- Art 26: an AES must be uniquely linked to and capable of identifying the signatory, created with data under the signatory's sole control, and make any later change to the data detectable. The ECA s.2 definition matches [P].

**eIDAS 2.0 (Regulation (EU) 2024/1183)**
- Member States must offer an EU Digital Identity Wallet by about **24 Dec 2026** (some sources say 6 Dec) [S].
- Art 5a(5)(g): wallets must let users sign with a **QES free of charge for non-professional purposes**. "Professional" is undefined [S: CSC white paper; Adobe].
- Acceptance obligations for regulated private relying parties start about Dec 2027 [S].
- **Ireland:** the "Government Digital Wallet" is in pilot. A public consultation ran 13 May–24 Jun 2026. Access is via MyGovID, and a public launch is targeted for end-2026 [S: Biometric Update Apr 2026; Lexology; Silicon Republic].
- [I] From 2027 students could sign leases with a **free QES** from the wallet. This is worth designing for (e.g. through a signing vendor's EUDI integration), but it is not needed for validity.

**RTB stance and market practice**
- **RTB Residential Tenancy Agreement template** (updated March 2026; for tenancies from 1 Mar 2026; **not** for SSA, AHB or cost-rental) [P]:
  - **Clause 45:** e-signing agreed. If the parties don't agree, they print it, cross out clause 45 and sign in wet ink.
  - **Clause 43 (Part G):** service methods include electronic means, plus tick-boxes for the landlord's and tenants' **consent to receive notices by email** at named addresses.
  - **Clause 8:** allocates electricity, gas/oil, internet and refuse/waste between landlord and tenant and describes the split.
  - **Clause 32:** the landlord must provide pest- and vermin-proof bins.
- **University and PBSA practice:**
  - The UCD Residences "Licence to Reside" states: "This Agreement shall be entered into by e-signature and no question shall be raised as to its validity" [S: search extract of UCD licence PDF; the 25/26 PDF returned 403].
  - The UL licence term is set by the online application [S].
  - Private PBSA operators (Yugo, Aparto, Uninest, etc.) were **not verified** in this session. Search budget was exhausted.
- **Letting-agent practice:**
  - Daft.ie had a "Your Digital Tenancy Agreement" page (daft.ie/digital-tenancy). It returned **404 on 5 Dec 2026**, so its current status is unknown [S].
  - CMS (Feb 2021) said leases creating a legal interest must be executed "under hand" or "under seal", while licences to occupy can be e-signed [S]. This is a conservative commercial-property view.

### 2.7 GDPR and DPC rules for landlords and a SaaS processor

**Data-item matrix** (DPC guidance July 2019 [P] unless marked)

| Data item | When it may be collected | Lawful basis | Retention / handling [I unless marked] |
|---|---|---|---|
| Name, contact details, viewing slot | Enquiry or viewing | Art 6(1)(b) (pre-contract steps) | Delete unsuccessful applicants promptly (e.g. ≤3 months after the room is let) [I] |
| Proof of ability to pay (payslips, bank statements, SUSI letter, guarantor) | **Only for the preferred applicant, after a conditional offer.** The DPC found it "difficult … to justify … extensive collection of personal data such as financial statements, utility bills, references, PPSNs … from numerous, or all, interested parties at the initial stages" [P] | 6(1)(b) or 6(1)(f) | Allow redacted statements. Keep a "verified" flag, not the file [I] |
| References (previous landlord, employer) | Preferred applicant | Legitimate interests, with proportionality shown [P] | "Should not be retained once the tenant has taken up the offer of a tenancy" [P] |
| Photo ID | After the contract is signed. The DPC said there may be legitimate reasons then [S: Irish Times 2018] | 6(1)(b)/(f) | Prefer "ID sighted on [date]" over storing a copy [I] |
| **PPSN** | At lease signing, **solely to register with the RTB** [P] | **Art 6(1)(c)** (legal obligation) [P] | RTA s.136(1)(f) requires it "unless it cannot be ascertained by reasonable inquiry". The RTB online form treats it as optional but "highly recommended". For SSA, enter "X" to confirm it was requested [P]. Only specified bodies and their agents may use PPSNs; private bodies may not use them for private purposes [P: gov.ie; K: SWCA 2005 s.262]. **Encrypt, restrict access, never reuse** [I] |
| Bank / direct-debit details | During the tenancy (rent, deposit refund) | 6(1)(b) | Security is singled out by the DPC [P] |
| Rent ledger, receipts, tax statements | During and after the tenancy | 6(1)(b)/(c) | ≥6 years (Revenue) [K] |
| Tenancy agreement, notices, messages | During and after the tenancy | 6(1)(b)/(f) | ~6 years after the tenancy ends (contract limitation period) [K/I]; also evidence for RTB disputes |
| CCTV footage (exterior of the house) | Only if justified | 6(1)(f) + DPIA + signage | DPC: a **30-day** period can be justified; "difficult to justify retention beyond one month" unless an incident is identified [P: DPC CCTV guidance Nov 2023]. **Avoid cameras in shared interior areas** (privacy, "peaceful and exclusive occupation") [I] |

**Other GDPR points**
- **Consent is a poor lawful basis** given the landlord–tenant imbalance [P].
- **Landlord = controller; SaaS = processor** for tenant data. An **Art 28(3) contract** is mandatory, covering instructions, confidentiality, security, sub-processor authorisation and flow-down, help with data-subject rights, deletion or return, and audits [K].
  - Sub-processors (Meta/WhatsApp, SMS and email providers, open-banking providers, e-sign vendor, hosting) must be listed.
  - Transfers to the US can rely on the EU-US Data Privacy Framework (adequacy decision of 10 Jul 2023). The General Court upheld it on 3 Sep 2025 (*Latombe*, T-553/23), and an appeal was reported [K].
  - The SaaS becomes a **controller** for its own account, billing and marketing data and for any analytics it does for its own purposes [K].
- Data-subject requests must be answered within **one month** (Art 12(3), extendable by two months) [K]. Breach notification to the DPC is due within **72h** (Art 33) [K]. The app needs tooling for both.
- **Data shared onward** [P: RTB privacy statement]:
  - Landlord → RTB at registration (legal obligation).
  - RTB → local authorities (quarterly), Revenue (annually, s.147A), DSP (HAP data and Accommodation Recognition Payment checks), SEAI (BER and floor area), CSO (anonymised), Gardaí (DPA 2018 s.41).
  - Landlord → Revenue on request, to support a tenant's RTC claim [P: TDM].
  - Tenants should be told all of this in the privacy notice.

### 2.8 Consumer protection

- **Consumer Rights Act 2022, Part 6 (ss.126–140)** [P: revisedacts, updated to 20 Nov 2026]:
  - **Scope:** applies to consumer contracts concluded on or after the day it commenced; the Act applies from **29 Nov 2022**.
  - **Exclusions:** employment, succession, family law and company or partnership formation. Terms reflecting mandatory statutory provisions (such as RTA rules) are also excluded. **There is no exclusion for land or tenancies.**
  - **Definitions:** a "trader" acts for business purposes. A landlord letting several houses is very likely a trader [I]. A student tenant is a consumer.
  - **s.134:** terms must be "concise, plain and intelligible" and "legible and presented clearly".
  - **s.132 (always unfair):** includes (h) "grant the trader a shorter notice period to terminate the contract" than the consumer must give, and (g) an exclusive right to interpret terms.
  - **Schedule 5 (presumed unfair):** item 3 (keeping sums when the consumer doesn't proceed), item 5 ("disproportionately high sum in compensation", e.g. punitive late fees or deposit forfeiture), item 9 (automatic renewal of a fixed term), item 10 (binding the consumer to terms they had no real chance to see), item 11 (unilateral variation without a valid reason).
  - CJEU *Asbeek Brusse* (C-488/11, 30 May 2013) confirmed the Unfair Terms Directive covers residential leases between a business landlord and a consumer tenant [K].
- **Part 5 (pre-contract information and 14-day cancellation for distance and off-premises contracts) does not apply** to "a contract for rental of accommodation for residential purposes" (s.97(3)(b)) [P].
  - Online-signed leases therefore have **no cooling-off period**.
  - Ancillary paid services sold to tenants (e.g. a cleaning package) may still be covered [I].
- **Part 4 (service contracts)** also excludes residential rental contracts (s.75(3)(a)) [P].

### 2.9 Utilities, TV licence, waste

| Area | Rule (source) | App implication [I] |
|---|---|---|
| **Electricity resale/recharging** | No CRU landlord-resale rule or maximum resale price found on cru.ie or in the Supplier Handbook [P search of handbook text]. ERA 1999 s.14(1)(b) licenses supply "to eligible customers". "Supply" = "supply through electric lines to final customers for consumption"; "final customer" = "a customer who purchases electricity for own use" [P]. A landlord who holds the account and recharges at cost is the supplier's customer. Recharging is a tenancy service charge, not licensed supply [I] | Recharge **at cost** only. Attach the supplier bill and show the split method. Never mark up |
| RTB limits on utility "service charges" | Must be "clearly explained in advance and outlined" in the agreement, including how and when they are reviewed. **If billed separately, increases are limited to actual cost increases**, and receipts or bills are good practice. **If included in rent, the total is capped by rent control.** They cannot be used to circumvent rent control. **Tenants cannot be asked to pay upfront for utilities** to secure a tenancy. The total upfront amount (deposit plus advance rent) is capped at 2 months [P: RTB Student Handbook Aug 2026]. RTB registration records which utilities the tenant pays [P] | Ledger must keep **rent and service charges separate** from day one. This is also needed for RTC, which excludes utilities. Block "utility deposits" |
| Deposits | Deductions are allowed for unpaid rent, damage beyond normal wear and tear, **unpaid utility bills**, and insufficient notice [P] | Utility reconciliation at move-out from final meter reads |
| CRU Supplier Handbook (CRU/2022/49, v4.1 June 2022; published 4 Apr 2023) [P] | Prepayment meter or budget controller for a tenant: suppliers should keep an **"auditable record of permission from the owner/landlord"** (8.1.7a). **"Landlord permission is not required for a customer who wants to sign up to a Smart PAYG tariff"** (9.3.4d). If the account holder leaves, the supplier must write to the **new occupant** before disconnecting (5.6.2) | Move-in/move-out checklist: meter reads (photo, timestamp), account-holder change, landlord permission record |
| Account in the landlord's vs tenants' name | Household-customer protections (arrears, disconnection, vulnerable-customer registers) attach to the **account holder** under the Handbook [P/I] | Note in the lease which party holds each account. Let tenants hold their own accounts on joint leases |
| Gas | Equivalent supply-licensing regime (Gas (Interim) (Regulation) Act 2002) [K] | Same recharge-at-cost approach |
| Broadband | EECC Art 105: consumer contracts may not impose an initial commitment over **24 months** [K]. Typical 12–24 month minimum terms clash with 9-month student leases [I] | Landlord-held broadband recharged as a service charge, or 30-day rolling plans |
| **TV licence** | €160/yr; collected by An Post [P: tvlicence.ie]. s.142: a person "shall not keep or have in his or her possession … a television set" without a licence. s.140 "premises" includes "a part of a building occupied as a separate dwelling … whether or not the occupier … shares … any accommodation, amenity or facility" [P]. S.I. 319/2009 exempts certain classes of apparatus [P annotation]. The revised Act (to 12 Jun 2026) shows no Part 9 amendments [P] | Lease clause allocating responsibility. Joint lease: one licence for the house. Room leases: each room with a TV is arguably separate premises [I]. If the landlord supplies a living-room TV, decide who licenses it |
| **Household waste** | Model bye-laws: "Every household must use a waste collector or regularly use a civic amenity site or recycling centre". Proof means contract, receipts or a bin-sharing consent letter. Segregation is required. **Fixed payment notice up to €75; fine up to €2,500 on conviction.** Councils "have or will be adopting similar Bye-Laws" [P: mywaste.ie]. Landlord must provide pest-proof bins outside the property unless a management company controls waste [P: RTB template clause 32]. Minimum standards include "access to bin storage facilities" [P: RTB Handbook] | Per-house "waste service" record: holder, provider, permit, collection days, proof upload. Bin-day reminders. Bin-sharing letter template |
| BER | BER rating, floor area and bed spaces are now required RTB registration particulars (s.136(1)(i), amended from 1 Mar 2026) [P] | Store BER, floor area and bed spaces per property and room |

### 2.10 AML and other thresholds

| Rule | Detail | Relevance |
|---|---|---|
| CJA (Money Laundering and Terrorist Financing) Act 2010 s.25(1)(f), as substituted 23 Apr 2021 (Act 3/2021; S.I. 188/2021) [P] | Designated person: "a property service provider including a property service provider acting as an intermediary in the letting of immovable property, but only in respect of transactions for which the monthly rent amounts to a total of at least €10,000". A PSP is defined by the Property Services (Regulation) Act 2011 | Student lets are far below the threshold. Landlords letting their own property are not PSPs. **But if the SaaS itself provides letting or management services, PSRA licensing may apply. Sibling research to confirm** [I] |
| EU AML Regulation (EU) 2024/1624, applies **10 Jul 2027** [K] | Same €10,000/month threshold for letting intermediaries. Separately, a **€10,000 cash-payment cap** applies to persons trading in goods or providing services [K] | Negligible for student lets. Log cash receipts anyway |
| DAC7 (Directive (EU) 2021/514) [K] | Platform operators that enable rental of immovable property must report sellers' (landlords') income to tax authorities annually by 31 Jan. Software that only processes payments or only lists or advertises is excluded | **Open question:** does the app become a "reporting platform operator" if it adds listings, applications and rent collection? |
| Short-term rental (EU Reg 2024/1028, from 20 May 2026) [K]; Irish STL register (Fáilte Ireland) [K, status unverified] | Summer tourist lets of student rooms may need registration or planning permission (rent pressure zones) | Do not market summer short lets without a compliance check |

---

## 3. Implications for the founder's app

### 3.1 Copy (proven patterns or official artefacts)
- **RTB template structure** (March 2026) as the default lease, with:
  - clause 45 (e-sign consent);
  - clause 43 (email-service consent with named addresses);
  - clause 8 (utilities allocation);
  - clause 32 (refuse).
- Add student-specific schedules: house rules, utility-split method, guarantor addendum, academic-year end date.
- **Revenue's RTC field list (TDM §7.1)** as an auto-generated **"Rent Tax Credit pack"**. It contains:
  - property address with Eircode;
  - LPT ID;
  - RT number;
  - tenancy start and end dates;
  - landlord name, address, residence status and tax reference (or "lodged with Revenue" if the landlord opts out);
  - payee;
  - **qualifying rent paid per calendar year, per payer**, with deposits, utilities, services and prior-year arrears excluded.
  - Revenue explicitly expects landlords to give tenants this information.
- **Revenue's NLWT RN data layout:** landlord name and address, LPT ID, email, phone, gross amount, 20% withheld. Use it to prefill tenants' RNs.
- **RTB Tenancy Data Sheet logic for SSA-like per-room registrations:** one row per room, PPSN "X" flag, BER, floor area, bed spaces.

### 3.2 Avoid
- Collecting **PPSN, ID, bank statements, utility bills or references at the application stage**. This is a DPC-documented bad practice, and the DPC made a letting agency stop it in its 2014 case study.
- Relying on **consent** as the lawful basis for tenant data.
- Keeping PPSNs or ID copies unencrypted or "just in case".
- **Bundling utilities into a single "rent" figure.** This breaks RTC calculations, triggers the rent-control cap on the whole bundle, and makes it hard to defend service-charge increases.
- **Marking up** recharged utilities, and asking for **upfront utility payments or deposits**.
- Lease clauses that are blacklisted or grey-listed under CRA 2022:
  - landlord notice shorter than the tenant's;
  - unilateral variation;
  - automatic renewal;
  - disproportionate fees or deposit forfeiture;
  - clauses giving the landlord sole power to interpret terms.
- Making the **SaaS the NLWT collection agent** or the rent collector without a licensing and tax analysis.
- Serving legal notices **only** by WhatsApp. Use email with logged delivery, as covered by s.6(1)(ca), plus post. Termination and arrears-warning notices must go to the **RTB at the same time**.
- Landlord-operated **interior CCTV** in shared houses.

### 3.3 Gaps to exploit (where incumbents are weak) [I]
1. **One-click tax statements for tenants *and* parents.** Statements are per calendar year (an academic-year lease spans two tax years) and per payer. They are pre-validated against RTC rules: unrelated landlord, RTB registered, rent separated from services, due and paid in the same year. Add an explainer for parents covering the under-23 rule, approved courses and the PhD exclusion.
2. **RTB-compliance dashboard** tied to tax consequences:
   - lapsed registration → tenants lose the RTC, the landlord loses the mortgage-interest deduction and RPRIR, and Revenue gets an s.147A mismatch;
   - annual renewal on the anniversary;
   - €10/month late-fee exposure;
   - one registration per room lease vs one per joint lease.
3. **Landlord Case V pack:** Revenue expense categories, wear-and-tear schedule, RTB fees auto-booked, utilities pass-through, LPT flagged as non-deductible, RPRIR checklist on 31 Dec, 6-year archive. Export for Form 11 or an accountant.
4. **Non-resident landlord mode:** NLWT warnings, 80/20 split, RN prefill and reminders within 7 days.
5. **GDPR-by-design lettings funnel**, staged as enquiry → viewing → offer → lease. Fields unlock only at the stage the DPC allows, with automatic deletion timers for unsuccessful applicants and references.
6. **Evidence-grade utilities module:** bill upload, meter-read photos, split rules (equal, by room, by days in occupancy), service-charge review notices. This supports RTB disputes and the "actual cost" rule.
7. **Stamp-duty alert** when a joint lease's annual rent exceeds €50,000.
8. **Compliance checklists:** waste service proof, TV-licence allocation, BER, bins.
9. **Future-proof e-sign** ready for **EUDI-wallet QES** (free for consumers for non-professional use) once Ireland's Government Digital Wallet launches.

---

## 4. Open questions / to verify
1. **Finance (No. 2) Bill 2026 enactment.** Is it law, and on what date, with the RTC at €1,150/€2,300 and Rent-a-Room at €16,000? Confirm the final section numbers. Oireachtas, president.ie and gov.ie returned 403.
2. **E-signed notices of termination.** RTA s.62 requires a signed written notice. Does the ECA s.10(1)(b) carve-out (law governing "disposal" of a leasehold interest) affect e-signed notices? No RTB guidance was found. Also: do in-app messages or WhatsApp count as an "other electronic contact point" under s.6(1)(ca)?
3. **Deasy's Act s.4 exact wording** for fixed terms of exactly 12 months, e.g. whether a 51-week vs a 12-month fixed term changes the formality. The official text was blocked; I relied on secondary sources.
4. **TV licence guidance for house shares and students** (Citizens Information and An Post FAQ pages were not retrievable). Has any **2025–2026 reform** been legislated, such as a new collection agent or a device-neutral definition? None was visible in the revised Act to 12 Jun 2026.
5. **Local waste bye-laws** with landlord-specific duties (Dublin City, Cork City, Galway, Limerick). Only the national model text was reviewed.
6. **CRU:** confirm directly that no landlord-resale rule or price cap exists for electricity or gas. Is a time-of-use smart tariff recharge to tenants an issue?
7. **Stamp duty:** how "annual rent" is computed for leases under 1 year; the accountable person; the 44-day deadline. Is a >€50k joint lease common in the founder's portfolio?
8. **DAC7 and PSRA:** at what feature set (listings, applications, rent collection) does the SaaS become a reporting platform operator or a property service provider? Coordinate with the payments and licensing sibling.
9. **RTC edge cases:** rent paid in advance across the 31 Dec boundary (due date vs payment date); lump-sum semester payments; parents paying through the student's account.
10. **PBSA operators' signing practice** (Yugo, Aparto, Uninest, Host): not verified (search budget exhausted).
11. **Rent books:** the Housing (Rent Books) Regulations' exemption where rent is paid electronically. The RTB checklist implies one, but I did not verify it.
12. **Irish Government Digital Wallet:** will it offer QES at launch (Dec 2026 – 2027)?
13. **Retention schedule:** RTB dispute time limits (e.g. 90 days to dispute a notice of termination [P]; others), used to set retention for notices and messages.

---

## 5. Checklist — "tax, signing, data and utilities features" for the app

**Tax**
- [ ] Ledger that separates **rent / service charges (utilities) / deposit / advance rent / fees**, per tenant and per **payer** (parent or guarantor), with both due date and paid date.
- [ ] **Rent Tax Credit pack** per tenant or payer and calendar year, with all TDM §7.1 fields. Landlord can either share the tax reference or record "lodged with Revenue via myEnquiries". Include a digs meal/board apportionment helper.
- [ ] Tenant portal shows the **RT number**, LPT ID, Eircode and tenancy dates. One-tap PDF statement.
- [ ] Explainer for parents: under-23 rule, approved courses, unrelated landlord, PhD exclusion.
- [ ] RTB registration tracker: 30-day / one-month deadline, anniversary renewals, €40 fee, €10/month late-fee alerts, per-room vs joint-lease logic, BER, floor area and bed spaces fields.
- [ ] Landlord Case V module: Revenue expense categories, RTB-fee auto-entry, 12.5% × 8-year wear-and-tear, interest flagged if RTB lapses, LPT marked non-deductible, Form 11 export, 6-year archive.
- [ ] RPRIR checklist on 31 Dec: RTB, LPT, tax clearance expiry, connected persons. Rent-a-room threshold meter for digs (€14k; **€16k from 2027**) with a "whole amount taxable" warning.
- [ ] **Non-resident landlord flag** → NLWT tenant guidance, 80/20 split, RN prefill, reminders within 7 days, or a collection-agent workflow.
- [ ] Stamp-duty warning when joint-lease annual rent exceeds €50,000.

**Signing and notices**
- [ ] Lease builder based on the **RTB March 2026 template**, plus student schedules. CRA-2022 unfair-terms linter: notice symmetry, no auto-renewal, no unilateral variation, proportionate fees.
- [ ] AES-grade e-signature (identity binding, OTP, tamper-evident PDF, audit trail, timestamps) with an **explicit e-sign consent clause** (clause 45) and a fallback to wet ink.
- [ ] Guard rail: fixed terms over 1 year or deed-type documents → wet ink, or QES after legal review.
- [ ] Notice centre: email-service consent capture (clause 43); **RTA s.6(1)(ca)** delivery logs; rent-review (90 days), arrears warning (≥28 days, to tenant **and RTB same day**) and termination templates; simultaneous RTB submission reminder; no WhatsApp-only service.
- [ ] Guarantor (parent) addendum with e-signature and identity check.
- [ ] Roadmap: EUDI-wallet QES (free for consumers' non-professional use) once Ireland's wallet is live.

**Data protection**
- [ ] Staged applicant funnel: enquiry data only, then conditional-offer documents (redaction supported), then lease data (PPSN only for RTB). Auto-delete unsuccessful applicants and references.
- [ ] PPSN vault: field-level encryption, purpose-locked to RTB export, access logging, "requested / not available" flag.
- [ ] Article 28 data processing agreement in the landlord terms; public sub-processor list (WhatsApp/Meta, SMS, email, open banking, e-sign, hosting); EU hosting; DPF or SCC transfer basis.
- [ ] Data-subject request tooling: export and delete per tenant, one-month SLA. Breach workflow (72h). Records of processing.
- [ ] Privacy-notice generator for landlords listing RTB, Revenue and local-authority sharing.
- [ ] CCTV policy module (exterior only, signage, 30-day retention, DPIA template), or advise against CCTV.

**Utilities and household compliance**
- [ ] Utilities module: account-holder register per house; bill upload; split rules; recharge **at cost** with an attached bill; service-charge review notices; no upfront utility charges.
- [ ] Move-in / move-out meter reads (photo plus timestamp), account-change checklist, landlord permission log for prepayment meters, final utility reconciliation against the deposit.
- [ ] TV-licence allocation in the lease (joint vs per-room), with a reminder.
- [ ] Waste-service record (provider, permit, proof), bin-day and segregation reminders, bin-sharing letter template.
- [ ] Property compliance fields: BER certificate, floor area, bed spaces, Eircode, LPT ID.

---

## 6. Sources (fetched 5 Dec 2026 unless stated)

**Revenue (primary)**
- Rent Tax Credit overview: https://www.revenue.ie/en/personal-tax-credits-reliefs-and-exemptions/land-and-property/rent-credit/index.aspx
- TDM Part 15-01-11A Rent Tax Credit (updated Dec 2025): https://www.revenue.ie/en/tax-professionals/tdm/income-tax-capital-gains-tax-corporation-tax/part-15/15-01-11A.pdf
- Rent-a-Room Relief overview: https://www.revenue.ie/en/personal-tax-credits-reliefs-and-exemptions/land-and-property/rent-a-room-relief/index.aspx
- TDM Part 07-01-32 Rent-a-Room Relief (updated Jan 2026): https://www.revenue.ie/en/tax-professionals/tdm/income-tax-capital-gains-tax-corporation-tax/part-07/07-01-32.pdf
- Revenue eBrief 005/26 (from search; not opened): https://www.revenue.ie/en/tax-professionals/ebrief/2026/no-0052026.aspx
- Allowed expenses: https://www.revenue.ie/en/property/rental-income/irish-rental-income/what-expenses-are-allowed.aspx
- Not-allowed expenses: https://www.revenue.ie/en/property/rental-income/irish-rental-income/what-expenses-are-not-allowed.aspx
- Declaring rental income: https://www.revenue.ie/en/property/rental-income/irish-rental-income/how-do-you-declare-your-rental-income.aspx
- Guide to self-assessment (31 Oct deadline): https://www.revenue.ie/en/self-assessment-and-self-employment/guide-to-self-assessment/index.aspx
- RPRIR qualifying conditions: https://www.revenue.ie/en/personal-tax-credits-reliefs-and-exemptions/land-and-property/rprir/qualifying-conditions.aspx
- RPRIR amounts: https://revenue.ie/en/personal-tax-credits-reliefs-and-exemptions/land-and-property/rprir/how-much-can-you-claim.aspx
- RPRIR TDM 15-03-04 (from search): https://www.revenue.ie/en/tax-professionals/tdm/income-tax-capital-gains-tax-corporation-tax/part-15/15-03-04.pdf
- NLWT tenants: https://www.revenue.ie/en/property/rental-income/nlwt/tenants.aspx
- NLWT collection agents: https://www.revenue.ie/en/property/rental-income/nlwt/collection-agents.aspx
- Tenant withholds tax: https://www.revenue.ie/en/property/rental-income/non-resident-landlords/tenant-withholds-tax.aspx
- TDM 45-01-04A NLWT (updated Oct 2025): https://www.revenue.ie/en/tax-professionals/tdm/income-tax-capital-gains-tax-corporation-tax/part-45/45-01-04a.pdf
- Stamp duty on leases: https://www.revenue.ie/en/property/stamp-duty/leases/index.aspx
- Residential lease exemption: https://www.revenue.ie/en/property/stamp-duty/leases/residential-houses-and-apartments.aspx
- Lease rates: https://www.revenue.ie/en/property/stamp-duty/leases/rates.aspx
- Paying on residential leases: https://www.revenue.ie/en/property/stamp-duty/leases/paying-stamp-duty-on-residential-leases.aspx
- Lease vs licence: https://www.revenue.ie/en/property/stamp-duty/leases/difference-between-a-lease-and-a-license.aspx
- TCA 1997 s.886 (records; [K], fetch blocked): https://www.irishstatutebook.ie/eli/1997/act/39/section/886

**Budget 2027 / Finance (No. 2) Bill 2026**
- Bill as initiated: https://data.oireachtas.ie/ie/oireachtas/bill/2026/98/eng/initiated/b9826d.pdf
- Bill as amended: https://data.oireachtas.ie/ie/oireachtas/bill/2026/98/eng/ver_a/b98a26d.pdf
- Bill page (403): https://www.oireachtas.ie/en/bills/bill/2026/98/
- Department of Finance press release (403): https://www.gov.ie/en/department-of-finance/press-releases/department-of-finance-publishes-finance-bill-no2-2026/
- KPMG, property [S]: https://kpmg.com/ie/en/insights/tax/finance-bill-2026/property-construction.html
- KPMG, headlines [S]: https://kpmg.com/ie/en/insights/tax/finance-bill-2026/headlines.html
- Grant Thornton [S]: https://www.grantthornton.ie/insights/factsheets/finance-no.-2-bill-2026-key-measures-and-tax-implications-for-irish-businesses/
- Accounts Advice Centre [S]: https://www.accountsadvicecentre.ie/special-finance-no-2-bill-2026-income-tax-provisions-explained/
- William Fry [S]: https://www.williamfry.com/knowledge/budget-2027/
- TheJournal, 6 Oct 2026 [S]: https://www.thejournal.ie/rental-tax-credit-budget-2027-7183984-Oct2026/
- Irish Times, 6 Oct 2026 [S]: https://www.irishtimes.com/your-money/2026/10/06/budget-ireland-2027-main-points/
- Chartered Accountants Ireland [S]: https://www.charteredaccountants.ie/budget-updates/budget-2027/news/budget-2027-housing-and-property-measures
- Finance Act 2026 (Act 24 of 2026, 15 Jul 2026; mid-year, energy taxes): https://www.irishstatutebook.ie/eli/2026/act/24/enacted/en/html

**Statute (Law Reform Commission revised acts — primary)**
- Electronic Commerce Act 2000 (revised to 1 Jun 2025): https://revisedacts.lawreform.ie/eli/2000/act/27/revised/en/html
- ECA 2000 s.10 (ISB; 403): https://www.irishstatutebook.ie/eli/2000/act/27/section/10/enacted/en/html
- Land and Conveyancing Law Reform Act 2009 (revised to 31 Dec 2025): https://revisedacts.lawreform.ie/eli/2009/act/27/revised/en/html
- RTA 2004 s.6: https://revisedacts.lawreform.ie/eli/2004/act/27/section/6/revised/en/html
- RTA 2004 s.136: https://revisedacts.lawreform.ie/eli/2004/act/27/section/136/revised/en/html
- Deasy's Act s.4 (ISB; 403): https://www.irishstatutebook.ie/1860/en/act/pub/0154/sec0004.html
- Deasy's Act s.4 secondary [S]: https://legalguide.ie/lease-requirements/2/
- Consumer Rights Act 2022 (revised to 20 Nov 2026): https://revisedacts.lawreform.ie/eli/2022/act/37/revised/en/html
- CRA 2022 s.127: https://revisedacts.lawreform.ie/eli/2022/act/37/section/127/revised/en/html
- CRA 2022 s.132: https://revisedacts.lawreform.ie/eli/2022/act/37/section/132/revised/en/html
- CRA 2022 Schedule 5: https://revisedacts.lawreform.ie/eli/2022/act/37/schedule/5/revised/en/html
- Electricity Regulation Act 1999 s.14: https://revisedacts.lawreform.ie/eli/1999/act/23/section/14/revised/en/html
- Electricity Regulation Act 1999 s.2: https://revisedacts.lawreform.ie/eli/1999/act/23/section/2/revised/en/html
- Broadcasting Act 2009 s.140: https://revisedacts.lawreform.ie/eli/2009/act/18/section/140/revised/en/html
- Broadcasting Act 2009 s.142: https://revisedacts.lawreform.ie/eli/2009/act/18/section/142/revised/en/html
- CJA 2010 s.25: https://revisedacts.lawreform.ie/eli/2010/act/6/section/25/revised/en/html
- CJA 2010 s.24: https://revisedacts.lawreform.ie/eli/2010/act/6/section/24/revised/en/html

**RTB (primary)**
- Sample tenancy agreement (Mar 2026): https://rtb.ie/wp-content/uploads/2026/03/Sample-Private-Residential-Tenancy-Agreement_Updated-March-2026.pdf
- Student Renting Handbook (Aug 2026): https://rtb.ie/wp-content/uploads/2026/08/Student-Renting-Handbook-WEB-English.pdf
- Landlord guide to renting to students (Aug 2026): https://rtb.ie/wp-content/uploads/2026/08/Guide-for-landlords.pdf
- Ending a tenancy, landlord guide (Feb 2026): https://rtb.ie/wp-content/uploads/2026/02/Ending-a-Tenancy-Landlord-Guide-1.pdf
- How to register: https://rtb.ie/register-tenancies/register-a-tenancy/how-to-register/
- Registering SSA: https://rtb.ie/register-tenancies/register-a-tenancy/how-to-register-a-student-specific-accommodation-ssa-tenancy/
- Registration fees: https://rtb.ie/register-tenancies/register-a-tenancy/registration-fees/
- Privacy statement: https://rtb.ie/about/privacy-statement/

**E-signature (EU and practice)**
- eIDAS [K]: https://eur-lex.europa.eu/eli/reg/2014/910/oj
- eIDAS 2.0 [K]: https://eur-lex.europa.eu/eli/reg/2024/1183/oj
- CSC white paper [S]: https://cloudsignatureconsortium.org/wp-content/uploads/2024/10/CSC-White-Paper-The-EU-digital-identity-wallet-a-new-tool-for-remote-signing-with-qualified-electronic-signatures.pdf
- Biometric Update [S]: https://www.biometricupdate.com/202604/ireland-on-track-for-eudiw-deadline-with-launch-of-digital-wallet-in-2026
- Lexology [S]: https://www.lexology.com/library/detail.aspx?g=da4243ce-2796-4fb3-bdfa-18f66dece169
- Silicon Republic [S]: https://www.siliconrepublic.com/enterprise/ireland-digital-wallet-eu-data-official-2026-id
- CMS guide [S]: https://cms.law/en/int/expert-guides/cms-expert-guide-to-e-signatures-in-real-estate-documents/ireland
- Philip Lee [S]: https://www.philiplee.ie/an-overview-of-e-signatures-and-their-use-in-real-estate-transactions-in-ireland/
- Maples [S]: https://maples.com/wp-content/uploads/2024/02/Electronic-Signatures-and-Registered-Land-No-Change-in-Practice-Despite-New-Irish-Regulations.pdf
- Law Society Gazette, 2020 [S]: https://lawsociety.ie/gazette/in-depth/e-signatures
- UCD licence 23/24 [S, search extract]: https://www.ucd.ie/residences/t4media/Licence%20To%20Reside%20202324.pdf
- UCD licence 25/26 (403): https://www.ucd.ie/residences/t4media/UCD%20LICENCE%20TO%20RESIDE%2025_26.pdf
- Daft digital tenancy (404 on 5 Dec 2026): https://www.daft.ie/digital-tenancy

**Data protection**
- DPC, prospective tenants (Jul 2019): https://www.dataprotection.ie/en/dpc-guidance/requesting-personal-data-prospective-tenants
- DPC, prospective tenants PDF: https://www.dataprotection.ie/sites/default/files/uploads/2019-07/190710%20Requesting%20Personal%20Data%20from%20Prospective%20Tenants.pdf
- DPC, data before viewing (Jun 2021) [S summary]: https://www.dataprotection.ie/en/dpc-guidance/guidance-collection-personal-data-prior-viewing-property
- DPC CCTV for controllers (Nov 2023): https://dataprotection.ie/sites/default/files/uploads/2025-01/CCTV%20Guidance%20Data%20Controllers_November%202023%20EN.pdf
- DPC domestic CCTV (May 2026): https://www.dataprotection.ie/sites/default/files/uploads/2026-05/Domestic_CCTV_A5_ENG_Final.pdf
- Irish Times 2018 [S]: https://www.irishtimes.com/news/ireland/irish-news/landlords-should-not-seek-photos-and-pps-numbers-dpc-says-1.3708353
- gov.ie, who can use my PPSN (from search): https://www.gov.ie/en/department-of-social-protection/collections/who-can-use-my-personal-public-service-pps-number/
- GDPR [K]: https://eur-lex.europa.eu/eli/reg/2016/679/oj

**Consumer**
- CJEU C-488/11 *Asbeek Brusse* [K]: https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:62011CJ0488

**Utilities, TV and waste**
- CRU Supplier Handbook page: https://www.cru.ie/publications/27207/
- CRU Supplier Handbook PDF: https://cruie-live-96ca64acab2247eca8a850a7e54b-5b34f62.divio-media.com/documents/CRU202249-Electricity-and-Gas-Suppliers-Handbook-2022.pdf
- CRU energy rights: https://www.cru.ie/en-ie/consumer-information/your-rights/energy/
- TV licence: https://www.tvlicence.ie/
- Household waste bye-laws: https://mywaste.ie/dispose-waste/at-home/household-waste-byelaws/
- EECC [K]: https://eur-lex.europa.eu/eli/dir/2018/1972/oj

**AML and other EU**
- AMLR [K]: https://eur-lex.europa.eu/eli/reg/2024/1624/oj
- DAC7 [K]: https://eur-lex.europa.eu/eli/dir/2021/514/oj
- Short-term rental regulation [K]: https://eur-lex.europa.eu/eli/reg/2024/1028/oj
