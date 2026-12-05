# B4a: Irish tenancy law and RTB requirements, mapped to app features (status at 5 December 2026)

**Scope:** what a SaaS portal for landlords letting rooms or houses to third-level students in the Republic of Ireland must support or can automate under the Residential Tenancies Acts and related law, as in force on 5 Dec 2026, including the reforms of 1 March 2026 and 14 September 2026.

**Not legal advice.** This is desk research for product planning. Every rule below needs sign-off from an Irish property solicitor before it is built into a rules engine.

---

## 0. Method, source limits and legend

- **No web searches were run.** The WebSearch tool refused every query because the budget shared across the workflow's agents was already used up. All findings come from fetching primary pages directly:
  - rtb.ie: web pages, PDFs and Word templates, including files uploaded between Feb and Nov 2026.
  - revisedacts.lawreform.ie: the Law Reform Commission's revised text of the RTA 2004, "updated to 25 September 2026" and stated to be "up to date with all changes known to be in force" as of 27 Nov 2026. Also the revised Equal Status Act 2000, Housing (Miscellaneous Provisions) Act 1992, Fire Services Act 1981 and Electronic Commerce Act 2000.
  - revenue.ie and failteireland.ie.
- **Sites that could not be read:**
  - irishstatutebook.ie, citizensinformation.ie, gov.ie and seai.ie returned HTTP 403.
  - ihrec.ie returned HTTP 500.
  - threshold.ie and eur-lex returned empty pages.
  - services.rtb.ie is a JavaScript app and returned no content.
- **Not re-verified as a result:** the text of the Housing (Rent Books) Regulations 1993, article-level text of S.I. 137/2019, the BER regulations (S.I. 243/2012) and Deasy's Act 1860. These are marked [U].
- **Legend:**
  - **[F]** confirmed fact from a primary source (rtb.ie, lawreform.ie revised Acts, revenue.ie, failteireland.ie).
  - **[S]** secondary source.
  - **[I]** my inference or analysis.
  - **[U]** unverified in this session (from background knowledge, because the primary source was blocked).
  - Vendor marketing claims: none apply in this legal dimension.
- **Dates:** all pages were checked on 5 Dec 2026 unless stated otherwise.

---

## 1. Summary bullets (most decision-relevant first)

1. **The 1 March 2026 regime changes academic-year letting.** [F] The regime comes from the Residential Tenancies (Miscellaneous Provisions) Act 2026, No. 3 of 2026, commenced by S.I. 67/2026.
   - Every landlord can still end a new tenancy in its **first six months for any reason**. The RTB template gives a notice window of **90–120 days**.
   - After six months, the tenant has security of tenure:
     - **Large landlord** (company, or 4+ tenancies): open-ended, and ending it needs a breach or "no longer suitable" ground.
     - **Small landlord** (1–3 tenancies): rolling 6-year "Tenancy of Minimum Duration", with a few extra grounds.
   - A landlord-initiated "no-fault" ending, **including one in the first six months, bars resetting rent to market for the next tenancy**. If the tenants leave by their own choice, the reset is allowed. [F] (RTB landlord guide, Feb 2026)
2. **What this means for a Sept–May student let.** [I] To end it lawfully without grounds, the landlord must serve notice before the 6-month point (roughly February), with 90–120 days' notice. The 120-day cap means the latest end date reachable this way is about 10 months after the start.
   - A **12-month fixed term generally cannot be ended at expiry** by a large landlord unless the tenant leaves.
   - The app needs a "6-month clock" and a tenant-notice capture flow. Tenant notices keep the market-rent reset available.
3. **The choice of lease structure decides landlord size.** [F] Each tenancy counts, and "4 tenancies in one building" makes a landlord large.
   - [I] A landlord letting one 5-bed house room by room is "large".
   - A landlord with three houses on joint leases is "small".
4. **Caps on upfront cash.** [F] To secure a tenancy, the landlord may take at most **1 month's deposit plus 1 month's advance rent**, and nothing else (no extra advance utilities or holding fees). A tenancy agreement also cannot require more than one month's rent in advance during the tenancy (s.19B).
   - The only student carve-out is for **student-specific accommodation (SSA)**, where rent and tuition fees are owed to the **same "relevant provider"** (such as a university) (since 19 Jul 2024).
   - [I] So private student houses cannot bill rent by semester. The rent schedule engine should be monthly.
5. **National rent control since 1 Mar 2026.** [F]
   - Increases are capped at the **lower of 2% a year (pro rata) and CPI**. Reviews are allowed once per 12 months with **90 days' notice**.
   - A **rent setting notice** (prescribed form) goes to the tenant and to the RTB at the start of every new tenancy. It must attach an RTB Rent Calculator printout, or **3 comparables from the RTB Rent Register** where rent is reset to market.
   - The old Rent Pressure Zones (ss.24A/24B) were repealed on 1 Mar 2026.
6. **New statutory deadlines, with invalidity traps.** [F]
   - A copy of a landlord's Notice of Termination must reach the RTB **within 7 days** or the notice is **invalid**. This has applied since 14 Sep 2026; from 1 Mar to 13 Sep 2026 it had to be the same day.
   - The rent arrears warning goes to both the tenant and the RTB. The 28 days run from whichever receives it later.
   - Registration: within 1 month of the start, then annually.
   - Since 14 Sep 2026 the RTB can issue **fixed payment notices of €100, or €200 for rent breaches**, for six common breaches, including not registering and not giving a rent setting notice.
   - [I] Deadline and evidence automation is therefore valuable to landlords.
7. **No public RTB API.** [F]
   - Private tenancies are registered through the 8-step portal.rtb.ie wizard or the paper RTB1 form.
   - Notices are uploaded to the RTB Service Centre.
   - Only SSA providers get bulk intake, through an Excel "Tenancy Data Sheet".
   - [I] The app can prepare, pre-fill, remind and keep evidence, but cannot submit to the RTB machine-to-machine.
8. **Email service of notices became law on 1 Mar 2026** (new s.6(1)(ca)). It allows email or another "electronic contact point" where the system records that the message was sent. [F]
   - The RTB recommends email with a **prior written record of the tenant's consent**, and advises **against posting a Notice of Termination**. [F]
   - [I] WhatsApp is untested for statutory notices. Use it for reminders and courtesy copies, and serve the formal notice by email with a signature and audit trail.
9. **Disputes are common and are now public.** [F]
   - In 2025 there were 10,334 dispute applications (up 8%). Top reasons: rent arrears/overholding 23.5%, breach of landlord obligations 20%, **deposit retention 19%**, **validity of a Notice of Termination 17.5%**.
   - Since 14 Sep 2026, **adjudication hearings are public** and reports name the parties and the property address. [I] Evidence trails (inventory photos, receipts, notices) protect landlords' reputations.
10. **SSA is a separate regime.** [F] It covers buildings used solely for students during term (s.3(1A)), including licences.
    - Part 4 security of tenure does not apply, terms are capped at **41 weeks** unless the student asks for longer, landlord notice is at least 28 days, and students can leave with **28 days' notice between 1 May and 1 Oct**.
    - Sub-letting is not allowed, and there are no market resets until **1 Mar 2029** (then once every 3 years).
    - The RTB says simply renting a private house or room to a student does **not** make it SSA. [I] However, the statutory definition is broad, so classifying "dedicated student houses" is an open legal question.
11. **Digs are outside the RTA.** [F] Rooms in the landlord's own home ("digs", rent-a-room) are licences outside the RTA: no registration, no rent control and no RTB disputes. Rent-a-room relief covers up to **€14,000** a year. The Rent Tax Credit can be claimed for digs unless the landlord is related.
12. **Records and tax.** [F]
    - Landlords must give a **rent book, receipt or statement** acknowledging rent and other payments, such as utilities.
    - Tenants, and parents paying for a child aged under 23 at course start, claim the **Rent Tax Credit** (€1,000, or €2,000 for jointly assessed couples, for 2022–2028) and need the tenancy's **RT number "where applicable"**.
    - Landlords claiming **RPRIR** (€1,000 in 2026 and 2027) need the premises let under an RTB-registered tenancy on 31 December.
13. **Summer lets.** [F] Holiday-only lets are excluded from the RTA. The **Short-Term Letting (STL) register** under the Short-Term Letting and Tourism Act 2026 opened on **2 Dec 2026** and covers units let for up to 21 nights at a time.
    - It costs €25 per unit, and registration numbers must appear in all adverts **from 2 Feb 2027**.
14. **Still not in force:** the statutory **Deposit Protection Scheme** from 2015 has never been commenced. The LRC revision of Sept 2026 still lists it as "not commenced". [F]

---

## 2. Legislative map (what is in force, Dec 2026)

| Instrument | Key effect for student lettings | In force | Source |
|---|---|---|---|
| Residential Tenancies Act 2004 (No. 27/2004), as amended | Core code: tenancy obligations (Pt 2), rent (Pt 3), security of tenure (Pt 4), termination (Pt 5), disputes (Pt 6), registration (Pt 7), sanctions (Pt 7A) | 2004 onward; LRC revision updated to 25 Sep 2026 | [F] lawreform.ie front page |
| RT (Amendment) Act 2015 (42/2015) | Deposit Protection Scheme provisions (s.135A, s.16(o) etc.) **not commenced** | n/a | [F] lawreform s.12, s.16, s.134 annotations |
| RT (Amendment) Act 2019 (14/2019) | SSA brought into the RTA (s.3(1A)), including student licences (s.37); annual registration (from 4 Apr 2022); RTB investigation and sanction powers (Part 7A) [U] | 15 Jul 2019 / 4 Jun 2019 / 4 Apr 2022 | [F] s.3, s.134 annotations; RTB "When to register" |
| RT (No. 2) Act 2021 (17/2021) | **s.19B** caps on deposit and advance rent (tenancies created 1 month or more after passing on 9 Jul 2021); SSA notice periods s.66(2B)/(2C) | 9 Jul 2021 | [F] s.19B, s.66 |
| RT (Amendment) Act 2021 (39/2021) | Tenancies of unlimited duration for tenancies starting on or after 11 Jun 2022; amendments to service of notices | 11 Jun 2022 / 11 Dec 2021 | [F] s.28, s.6 |
| Regulation of Providers of Building Works & Misc. Prov. Act 2022 (15/2022) | Current s.66 notice-period tables | 6 Jul 2022 | [F] s.66 |
| RT (Amendment) Act 2024 (22/2024) | s.19B narrowed: extra advance rent only in SSA where rent and tuition go to the same relevant provider; **s.19C 41-week SSA cap** | 19 Jul 2024 (S.I. 358/2024) | [F] s.19B, s.19C |
| RT (Amendment) Act 2025 (5/2025) | Amended s.24B "areas deemed to be RPZs" (the RTB annual report says RPZs were extended nationwide in June 2025) | 20 Jun 2025 | [F] s.24B annotations; RTB AR 2025 |
| **RT (Miscellaneous Provisions) Act 2026 (3/2026)** | National rent control (s.19); RPZ ss.24A/24B repealed; Tenancy of Minimum Duration and small/large landlord (s.34 para 4(c), s.35B); email service (s.6(1)(ca)); NoT copy to RTB (s.62(1A)); rent setting information (s.12(1)(i)); viewing access for sale (s.16(ca)); prescribed forms S.I. 68/2026 | **1 Mar 2026** (S.I. 67/2026; some provisions dated 28 Feb 2026) | [F] s.6, s.12, s.16, s.19, s.24A, s.34, s.35B, s.62 annotations |
| **Housing and RT (Miscellaneous Provisions) Act 2026 (33/2026)** | Commenced in stages:<br>• 31 Jul 2026: garden-unit exclusion s.3(2)(j) (S.I. 396/2026).<br>• 14 Sep 2026 (S.I. 434/2026): NoT and rent-review copy to RTB "within 7 days"; fixed payment notices; s.12(6)–(11) offences; remedial-notice extension s.66(2A); public adjudication hearings; prescribed forms S.I. 435/2026 and 470/2026.<br>• No. 3 commencement order S.I. 497/2026, made 24 Sep 2026: content not verified. | 31 Jul / 14 Sep 2026 | [F] s.3, s.6, s.12, s.62, s.66 annotations; RTB news 31 Aug 2026 |
| Short-Term Letting and Tourism Act 2026 | Fáilte Ireland STL register for lets of 21 nights or fewer; aligned with EU Regulation 2024/1028 | Register opened 2 Dec 2026; numbers required in adverts from 2 Feb 2027 | [F] failteireland.ie |
| Housing (Standards for Rented Houses) Regs 2019 (S.I. 137/2019), made under s.18 of the Housing (MP) Act 1992 | Minimum standards | 1 May 2019 | [F] lawreform 1992 Act s.18 notes |
| Housing (Rent Books) Regs 1993 (S.I. 146/1993), amended by S.I. 751/2004 and S.I. 357/2010, made under s.17 of the 1992 Act | Rent book "or other documentation to the like effect" | 1993 | [F] s.17 notes; content [U] |
| Equal Status Acts 2000–2018 | Discrimination in accommodation (s.6), the housing assistance ground (s.3(3B), from 1 Jan 2016), discriminatory adverts (s.12) | — | [F] lawreform ESA |

**Statutory vocabulary to use in the app** (s.35B, inserted 1 Mar 2026) [F]:
- **"Relevant Part 4 tenancy"**: a Part 4 tenancy beginning on or after 1 March 2026.
- **"Tenancy of minimum duration"**: each continuous 6-year period of a relevant Part 4 tenancy, counted from its start or from each sixth anniversary.
- **Small landlord:** not a company, and landlord under no more than 3 tenancies of dwellings. The test is applied **on the day the Notice of Termination is served**. [F] RTB pages; RTB sample lease cl.38

---

## 3. Rule-by-rule mapping: rule, primary source, app feature

### 3.1 What is covered: tenancy, licence, SSA, digs, holiday lets

| Rule | Source | App implication |
|---|---|---|
| The RTA applies to every dwelling that is the subject of a tenancy. "Tenancy" includes periodic and fixed-term tenancies, whether oral, written or implied (s.3(1), s.5). [F] | lawreform s.3, s.5 | A tenancy exists even without a signed lease. The app should create a "tenancy" record whenever rent is received for exclusive occupation. |
| **Exclusions** under s.3(2): (f) holiday-only lets; **(g) a dwelling within which the landlord also resides**; (h) spouse, civil partner, parent or child of the landlord resides there and there is no written lease; **(j) a detached garden unit** that is exempted development where the main house is the owner's principal private residence (in force 31 Jul 2026; the RTB says it covers units placed after 27 Jul 2026, under planning S.I. 340/2026). [F] | lawreform s.3; RTB garden units page | Tenancy-type classifier: private tenancy, SSA, digs/licence, holiday or short-term let, exempt garden unit. Each type switches on its own rules engine. |
| **Digs / rent-a-room** (a room in the landlord's own home) is a **licence**: no RTB registration, no national rent control, no RTB dispute resolution. [F] | RTB students page; Student Renting 101 (Aug 2026) | Offer a light "licence mode": a licence agreement template, payments and messaging, with no RTB workflows. Show the rent-a-room relief limit of **€14,000**. [F] revenue.ie |
| **Licence or lease test** (RTB): exclusive occupation, rent paid and landlord needing permission to enter point to a lease. Owner access, the right to move the occupant and personal, non-transferable rights point to a licence. "Simply calling an agreement a 'licence' doesn't make it one." Even in bedsits or group homes, occupants "should still have exclusive use of their own room". [F] | RTB "Who should register" | Warn when a landlord who does not live in the property picks a "licence" template for a room. [I] Room lets in a house where the landlord does not live are normally tenancies. |
| **SSA, s.3(1A):** a dwelling, which may be a "residential unit (whether or not self-contained)", in a building or part of a building **used for the sole purpose of housing students during academic term times**:<br>• even if used for other purposes outside term;<br>• even if students may stay outside term;<br>• even if non-students live there to serve that purpose.<br>It **excludes buildings where an individual landlord also resides**. "Student" means someone registered with a relevant provider under the QQAI Act 2012. Licences are covered (2019 Act s.37). [F] | lawreform s.3(1A) | Needs a separate SSA rules profile (see 3.5, 3.6, 3.4). |
| **Disapplied for SSA (s.3(7)):** **Part 4 (security of tenure)**, Schedule 1, ss.60, 70–73, 81, 185, **186**, 195, s.16(k) and (n), s.78(2)–(3) and part of s.135(4)(e). [F] | lawreform s.3(7) | In SSA mode: no 6-month clock, no s.186 exit. |
| The RTB's reading: "Simply renting a private property (a room or apartment) to a student does not make the tenancy an SSA". To qualify, the property is "typically purpose-built or designated" for students and registered as SSA. Section 3(1A)(b) preserves ordinary coverage for dwellings already covered before 2019. [F] | RTB SSA page; s.3(1A)(b) | [I] **Open legal question**: whether a dedicated student house with summer lets falls under s.3(1A). Default to "private residential tenancy" and let counsel decide (see §6). |

### 3.2 Joint and individual tenancies; multiple tenants; replacing a housemate

| Rule | Source | App implication |
|---|---|---|
| Part 4 applies even where a dwelling has several tenants or licensees (s.49(1)). A **Part 4 tenancy can arise once any one tenant has 6 months' continuous occupation** (s.49(2)). [F] | lawreform s.49 | Six-month clock per tenancy, starting from the earliest qualifying tenant. |
| A replacement or additional tenant accepted by the landlord gets Part 4 protection after 6 months. Time spent as a licensee counts if continuous. A licensee lawfully living there may ask to become a tenant, and **the landlord may not unreasonably refuse** (s.50). [F] | lawreform s.50 | Occupant register (tenants and licensees) with a "request to become tenant" workflow and a record of the decision and reasons. |
| One multiple tenant's act cannot prejudice the others' Part 4 rights (s.51). A tenant leaving or dying does not of itself end the others' protection (s.52). [F] | lawreform s.51, s.52 | Per-tenant breach records; avoid "whole-house" penalties. |
| **When one tenant leaves and another joins, the new tenant joins the existing tenancy.** A **new tenancy begins only once all the original tenants have left.** [F] | RTB 1 Mar 2026 FAQ | [I] In a joint tenancy, a mid-year replacement **cannot reset the rent**. The rules (pre or post 1 Mar 2026) stay with the original tenancy. The app should model "tenancy" separately from "tenant". |
| Registration: if at least 1 original tenant remains, **update** the registration (no fee). If all leave, the registration ends automatically and a **new registration** is needed. [F] | RTB "Updating registrations" | Automatic prompt: "update RTB within 1 month" or "new registration". |
| RTB sample lease (Mar 2026): each tenant is **jointly and severally liable**. [F] | RTB sample tenancy agreement | Joint-lease template; per-tenant share of rent and deposit tracked even though liability is joint. |
| Tenant must notify the landlord in writing of every other person who ordinarily lives in the dwelling (s.16(n)). [F] | lawreform s.16 | Occupant declaration form in the tenant portal. |
| **Assignment and sub-letting** need the landlord's written consent (s.16(k)), which the landlord may refuse at its discretion. **If the landlord refuses, the tenant may end the tenancy, even a fixed-term one**, by giving the s.66 notice (s.186). There is an RTB template "refusal of consent to assign or sub-let a fixed term tenancy". [F] | lawreform s.16, s.186; RTB templates (Sep 2026) | "Replace me" workflow: an outgoing student proposes a replacement; the landlord consents or refuses with logged reasons. [I] Refusing gives the student a lawful early exit, so a structured replacement flow protects landlord income. |
| Assignment: the assignee becomes the tenant and the original tenant drops out. An assignee who was not a sub-tenant needs 6 months' occupation for Part 4. A housemate is **not** a sub-tenant. A head tenant must register a sub-tenancy on the paper RTB1 form. **No sub-letting or assignment in SSA.** [F] | RTB "Subletting and assignment" | Deposit hand-over between outgoing and incoming tenants; RTB update. Block sub-letting in SSA mode. |
| Landlord size counts **tenancies**: "if a landlord has 4 tenancies they are a large landlord … it does not matter if the tenancies are in one building". All companies are large. [F] | RTB 1 Mar 2026 FAQ | **Live "landlord size" meter.** Warn before converting joint leases to room leases. A tenant can ask the RTB to confirm landlord size after receiving a Notice of Termination. [F] |

### 3.3 Security of tenure and grounds for termination (tenancies created from 1 March 2026)

**Grounds matrix** [F] (RTB "Rental law changes", landlord PDFs Feb 2026, Student Renting 101 Aug 2026, RTB sample lease Mar 2026, s.34/s.35B)

| Stage of tenancy | Small landlord (not a company, 1–3 tenancies on the day notice is served) | Large landlord (company, or 4+ tenancies) |
|---|---|---|
| First 6 months | **Any reason.** Notice of Termination with 90–120 days' notice and a statement, copied to the RTB within 7 days | Same |
| After 6 months, during the 6-year cycle | Breach (including rent arrears); dwelling no longer suitable; **sale to avoid undue financial or other hardship**; landlord or a close family member needs to live there | **Only** breach, or dwelling no longer suitable |
| At the end of the 6-year cycle | Also: sale; landlord or family occupation; substantial refurbishment; change of use. Otherwise a new 6-year cycle starts | Still only breach or unsuitability ("unlimited duration") |
| SSA (s.3(1A)) | Part 4 does not apply | Same |

**Hardship sale (small landlords)** [F]. The sale proceeds must be needed by the landlord, spouse or civil partner for one of these:
- to provide their principal residence;
- to repay a legally owed debt in full, or pay at least **15% of the asking price within 9 months**;
- after a personal insolvency practitioner has been appointed.

**Documents required with the notice** [F] (RTB Ending a Tenancy guide):

| Ground | Accompanying document |
|---|---|
| Sale | Statutory declaration |
| Landlord or family use | Statutory declaration |
| Refurbishment | Statutory declaration and statement |
| Change of use | Statutory declaration and statement |
| Unsuitability | Statement |
| First 6 months | Statement |

**Offer-back duties** [F]. The landlord must offer the tenancy back to the tenant if:
- **sale**: no sale agreement is signed within 9 months;
- **family use**: the property is re-advertised within 12 months;
- **change of use**: the property is re-let within 12 months;
- **refurbishment**: the property is re-let after the works.

**Tenancies created before 1 March 2026** keep the old rules, with 6 grounds whatever the landlord's size. For tenancies created before 11 Jun 2022, the landlord can also end at the end of a Part 4 term for any reason. [F]

**Fixed-term tenancies** [F]:
- The tenant keeps the same security, and Part 4 runs alongside the fixed term.
- The landlord "cannot end the tenancy before the date you agreed unless the tenant has broken the terms".
- The tenant can end a fixed term early only in these cases:
  - a break clause (the RTB sample lease has an optional one, cl.39);
  - a landlord breach not fixed within a reasonable time (usually 14 days), then 28 days' notice;
  - imminent danger, with 7 days' notice;
  - refusal of consent to assign or sub-let (s.186);
  - mutual agreement.
- Otherwise the tenant "might lose your deposit or have to pay rent for the time left on the lease".
- **s.195:** a tenant with a fixed term of 6 months or more who intends to stay past expiry must tell the landlord between **3 months and 1 month before expiry**. Failing to do so only exposes the tenant to damages for proven loss.

**Worked timeline: Sept–May joint student lease, start 1 Sep 2027 (a post-March-2026 tenancy)** [I], built on the [F] rules above:

| Date | Event | App action |
|---|---|---|
| 1 Sep 2027 | Start. Deposit ≤ 1 month and advance ≤ 1 month. Rent setting notice to the tenants. | Generate and e-sign the lease; issue the rent setting notice; collect the email-service consent. |
| By 1 Oct 2027 | RTB registration (€40), with late fees after that. The rent setting notice must reach the RTB within 1 month (statute); some RTB pages say the same day. | Pre-filled registration data pack; reminder; upload checklist. |
| 1–29 Feb 2028 | **Last window to serve a first-six-months Notice of Termination.** The 6 continuous months end on 29 Feb 2028. With 90–120 days' notice, serving between 1 and 29 Feb 2028 gives an end date between 1 May and 28 Jun 2028; to end exactly on 31 May, serve between 1 and 29 Feb. | "6-month clock" alert. Notice generator using the RTB template wording. Email service. RTB Service Centre copy within 7 days, with a checklist and proof. |
| Alternative | Tenants serve their own notice: 28 days if under 6 months, 35 days if 6–12 months. | Tenant-portal "give notice" flow. **Keeps the market reset for next year.** |
| 1 Mar 2028 (no notice served) | Part 4 arises. Large landlord: open-ended. Small landlord: Tenancy of Minimum Duration to 31 Aug 2033. | Landlord-size check; warn that this outcome usually cannot be undone. |
| Sep 2028 new tenancy | If the 2027–28 tenancy ended by **tenant choice, breach or unsuitability**, rent can reset to market (3 RTB Rent Register comparables). After a landlord's first-six-months termination, **no reset**: rent is capped by the 2%/CPI calculator. | "Rent chain" per dwelling (last rent, date set, RT number, how the tenancy ended). |

- [I] **Practical ceiling:** a fixed term longer than about **6 months + 120 days (≈10 months)** cannot be ended at expiry through the first-six-months route. 12-month leases therefore turn into long-term tenancies unless the tenant leaves.
- [I] **Semester let (Sep–Jan):** to end on 31 Jan, serve the notice between about 3 Oct and 2 Nov, giving 90–120 days.
- [I] **Summer let to non-holiday occupiers shorter than 90 days:** the landlord cannot give the minimum 90 days' notice within the term (see §6).

### 3.4 Notices: form, service, periods, RTB copies

| Rule | Source | App implication |
|---|---|---|
| A valid Notice of Termination (s.62) must:<br>• be **in writing** and **signed** by the landlord or authorised agent (or the tenant);<br>• state the **date of service**;<br>• use any **prescribed form**;<br>• give the **reason** (or, for tenancies of 6 months or less, a statement that the reason is "other than" the listed grounds);<br>• state the **termination date** and that the tenant has the **whole 24 hours** of that day to leave;<br>• state the period for referring a dispute to the RTB. [F] | lawreform s.62; RTB guide | Template engine with mandatory-field validation and no free text in statutory parts. Use the RTB's own templates (Sept 2026 versions). |
| **Copy to the RTB:** the landlord must serve a copy on the RTB **within 7 days** of serving the tenant, otherwise the notice is **invalid** (s.62(1A); "within 7 days" substituted from 14 Sep 2026 by Act 33/2026 s.26; same-day from 1 Mar 2026). The same 7-day rule now applies to **rent review notices**. Submit through the RTB Service Centre, or by post with the Return Form (post not advised). [F] | lawreform s.62; RTB news 31 Aug 2026; NoT guide | Countdown to the RTB copy; upload checklist; store the submission receipt or screenshot. [I] Aim for same-day submission. |
| **Service methods (s.6(1)):** personal delivery; leaving at the residence or nominated address; prepaid post; **electronic means** ("email address, fax number or other electronic contact point used by the person for receiving … electronic messages", where the email or other system records that it was sent; s.6(1)(ca) from 1 Mar 2026); affixing to the property if it is unoccupied. Once properly served, the recipient must prove late receipt (s.6(6)). [F] | lawreform s.6 | Email service with delivery log. Lease clause recording consent to email service at named addresses (RTB sample lease cl.43, Mar 2026). |
| The RTB says: the date of service "must be the exact day that your tenant receives the notice"; **email is recommended** once there is a written record that the tenant agreed to email at that address; **termination notices should not be sent by post**; the notice period "begins the day after the notice is served". [F] | RTB NoT guide; news 31 Aug 2026; sample lease cl.41 | Date maths engine (day after service, 24-hour rule); block "post" for termination notices. |
| **Landlord notice periods (s.66, Table 1):**<br>• under 6 months: **90 days**;<br>• 6 months to under 1 year: **152**;<br>• 1 to under 7 years: **180**;<br>• 7 to under 8 years: **196**;<br>• 8 years or more: **224**.<br>First-six-months termination: "**between 90 and 120 days**" (RTB template, Sep 2026; the statutory source of the 120-day maximum was not found in s.66). [F] | lawreform s.66; RTB template 07.1 | Auto-select the notice period from tenancy length on the service date. |
| **Tenant notice periods (s.66, Table 2):**<br>• under 6 months: **28 days**;<br>• 6 months to under 1 year: **35**;<br>• 1 to under 2 years: **42**;<br>• 2 to under 4 years: **56**;<br>• 4 to under 8 years: **84**;<br>• 8 years or more: **112**. [F] | lawreform s.66 | Tenant-portal notice wizard. |
| Breach: a written warning with a reasonable time to fix, then **28 days**. Serious anti-social behaviour: **7 days**, no warning needed. [F] | s.67; RTB guides | Breach log with warning-letter templates. |
| **Rent arrears:** written notice of the unpaid amount to **both the tenant and the RTB** (in the RTB-specified form). The **28 days run from the later of the two receipts**. Then a 28-day Notice of Termination. The RTB offers the tenant assistance (s.67(3)–(3B), since 1 Aug 2020). [F] | lawreform s.67; RTB landlord guide | Arrears pipeline: friendly reminders (WhatsApp or SMS allowed [I]), then the **statutory warning notice** to tenant and RTB, then a 28-day Notice of Termination. The clock shows "later-of" receipt dates. |
| **SSA:** landlord notice **at least 28 days** (s.66(2B)); tenant **28 days** or longer if they choose (s.66(2C)). Students can end a fixed-term SSA tenancy **between 1 May and 1 Oct for any reason** with 28 days' notice; there is an RTB template "by student where no breach". [F] | lawreform s.66; RTB SSA pages | SSA notice profile. |
| **Dispute windows:** a tenant has **90 days** to challenge a Notice of Termination; **28 days** for breach or arrears notices. [F] Since 14 Sep 2026 an adjudicator can let a party **remedy a non-material defect** (including in accompanying statements or declarations) by a remedial notice within 28 days (s.66(2A)). [F] | RTB guides; lawreform s.66 | Track notice status until the challenge window closes. |
| **Rent review notice:** prescribed form; served **at least 90 days** before the new rent takes effect; copy to the RTB within 7 days; registration updated **within 1 month** of the new rent taking effect. [F] | RTB rent review guide; news 31 Aug 2026 | Rent review wizard combined with the RTB Rent Calculator output. |

### 3.5 Rent setting and increases (national rent control from 1 March 2026)

| Rule | Source | App implication |
|---|---|---|
| Rent may never exceed **market rent** (s.19(1)). | lawreform s.19 | — |
| **Increase cap (s.19(4)):** the lower of (a) **2% of the old rent for each year** since it was last set, **pro rata** for part-years, and (b) the **CSO All-Items CPI ratio**. The RTB must publish a CPI table and a **Rent Calculator** (s.19(4C)), which uses CSO CPM24C01. Reviews **once per 12 months**. [F] | lawreform s.19; RTB Rent Calculator | Build the calculator into the app, or deep-link to it and store the printout. [I] Within a 9-month academic tenancy a rent review is rarely possible. Rent changes happen when a **new** tenancy's rent is set. |
| **New-build exemption:** apartments, and **s.3(1A) SSA buildings**, with a commencement notice or 7-day notice from **10 Jun 2025** follow CPI with **no 2% cap**. [F] | s.19(4)(aa); RTB | Property attribute "commencement notice date". |
| **Market reset allowed** (private tenancies created from 1 Mar 2026) in these cases [F]:<br>• at the start of a new tenancy if the previous one ended by **tenant choice**, **tenant breach** or **unsuitability**;<br>• at the end of each **6-year** cycle;<br>• after **2 years' vacancy** (1 year for a protected structure);<br>• after a **"substantial change"**: floor area up at least 25%, BER up at least 7 levels, or 3 of the listed works.<br>**Not** after a no-fault ending, **including a landlord ending in the first 6 months**. Pre-1 Mar 2026 tenancies: **no reset**, except for substantial change. [F] | RTB pages; s.19(5) | **Rent chain** per dwelling, or per room for room tenancies: last rent, date set, previous RT number, reason the last tenancy ended. |
| **Rent setting notice** (prescribed form; S.I. 68/2026, updated forms S.I. 470/2026) at the **start of every new tenancy**, to the tenant **and** the RTB.<br>• Contents: last rent, date last set, how it was calculated, previous RT number, new rent, plus **either** the RTB Rent Calculator printout **or** a statement that the rent is not above market with **3 comparables (RT numbers) from the RTB Rent Register**.<br>• Not sending it to the RTB makes the notice **invalid** (RTB). [F] | s.12(1)(i), s.19(5B); RTB guides; sample lease cl.25 | Auto-generate the notice; store the Rent Register search results; confirm submission. |
| **Timing to the RTB:** the statute (s.12(1)(i); s.19(5B)) and the RTB guide say "within one month" of the start; some RTB pages say "same day". [F] | as above | [I] Default to same-day upload. |
| **RTB Rent Register:** searchable by Local Electoral Area, bedrooms, floor area (±10% counts as a strong match), BER band and dwelling type (house or apartment). It holds new and annual registrations from the **last 24 months** and returns 30 results per search. **There is no room-let dimension** and no API. A temporary SSA register is published as a PDF. [F] | RTB Rent Register page | [I] Evidencing market rent for a **single room** is unclear (see §6). |
| **SSA rent:** 2%/CPI cap (CPI only for buildings started from 10 Jun 2025). **No reset before 1 Mar 2029**, then **once every 3 years**, and none between SSA tenancies outside that cycle. SSA providers can send rent setting notices through the TDS. [F] | RTB SSA rent page; s.19(5)(ac) | SSA rent profile. |
| **Service charges** (electricity, gas, internet, waste):<br>• If charged separately, they can rise in line with the **actual cost increase** and are not capped by rent control.<br>• If included in rent, the total is capped.<br>• Landlords cannot use charges to get round rent control.<br>• **Utilities cannot be demanded upfront** to secure a tenancy. [F] | RTB Student Renting 101 (Aug 2026) | Utility module: pass actual bills through with evidence (upload the supplier bill), split per tenant, no mark-up. [I] Electricity-resale rules belong to another research dimension (CRU). |
| **Penalties:** an adjudicator or tribunal can order overpaid rent repaid plus **damages up to €20,000**. RTB sanctions run **up to €15,000 plus €15,000 costs**. A fixed payment notice of **€200** applies for rent breaches. Giving false or misleading information is an offence (s.19(6B)–(6G)). The RTB returned **€152,000** of overcharged rent by Q3 2026 and issued compliance notices for **1,264** rent setting breaches. [F] | RTB FAQ; Dec 2026 quarterly update; FPN page | Compliance guardrails: block notices that exceed the calculator cap without a reset ground. |

### 3.6 Deposits, advance rent and payments to secure a tenancy

| Rule | Source | App implication |
|---|---|---|
| **s.19B(1):** no payment may be **sought or required** to secure a tenancy except (a) **advance rent of no more than 1 month** and (b) a **deposit of no more than 1 month**. The opening words were substituted on 19 Jul 2024 (Act 22/2024). For this section, "landlord" includes a person holding out a dwelling as available for letting (s.19B(6)). The RTB adds: "In total, your landlord cannot ask you to pay more than two month's rent … includes any request for advance payment of utilities or other service charges". [F] | lawreform s.19B; Student Renting 101 | Payment-type validator: deposit ≤ 1 month and advance ≤ 1 month; holding, booking and utility-advance fees count toward the cap. |
| **s.19B(2):** a tenancy agreement may **not provide for advance rent of more than 1 month** during the tenancy. [F] | lawreform s.19B | [I] **No semester or termly rent billing** in private student houses. Use monthly or more frequent schedules. |
| **Student exception (s.19B(3)/(3A)):** **only** a tenant of an **s.3(1A) (SSA)** dwelling may, if they wish and the landlord agrees, pay more than 1 month in advance, and **only where rent and tuition fees are owed to the same relevant provider** (since 19 Jul 2024, Act 22/2024). [F] | lawreform s.19B; RTB SSA page; RTB landlord guide (Aug 2026) | [I] Not available to private landlords. Show a hard block with an explanation. |
| Applies to tenancies created one month or more after the RT (No. 2) Act 2021 was passed (9 Jul 2021). [F] | s.19B(5) | — |
| **Breach consequences:** "charging a deposit more than one month's rent", "requesting advance rent beyond one month" and "requiring a student to sign a lease longer than 41 weeks" (SSA) are investigable **improper conduct**. [F] | RTB Annual Report 2025 | — |
| **Return:** "promptly" (s.12(1)(d)). The deposit may be retained to the extent of arrears or charges, or the cost of restoring the dwelling beyond **normal wear and tear** (s.12(4)). The RTB also lists unpaid utility bills and insufficient notice. There is **no fixed number of days**: "as soon as possible … does not have to be returned on the day you move out". [F] | lawreform s.12; RTB deposits page | Move-out workflow: inspection booking, check-out inventory with dated photos, itemised deduction statement with evidence, refund tracking per tenant. |
| Receipts: both parties should get a **signed and dated receipt** for the deposit. The landlord should tell the tenant who holds it and who will return it. [F] | RTB deposits page; landlord checklist | Auto-receipts. |
| **Deposit Protection Scheme:** provisions in the 2015 Act (s.135A, s.16(o)) are **not commenced**, per the LRC revision of 25 Sep 2026. [F] No plans to commence were found [I]. | lawreform s.12/s.16/s.134 annotations | Opportunity: voluntary ring-fenced deposit holding [I], subject to payment-licensing analysis (other dimension). |
| Disputes: **deposit retention was 19%** of the 10,334 RTB applications in 2025. [F] | RTB AR 2025 | Evidence pack export. |

### 3.7 RTB registration

| Rule | Source | App implication |
|---|---|---|
| **When:** apply to register **within 1 month of the start**, then **annually within 1 month of each anniversary** (s.134; annual registration since 4 Apr 2022). Each application covers **one tenancy** (s.134(6)). [F] | lawreform s.134; RTB "When to register" | Per-tenancy registration calendar. |
| **Reminders from the RTB:** 30 days before, on the due date, and 5 days before the late deadline; then a late-fee notice. [F] | RTB "When to register" | Mirror these reminders in-app. |
| **Fees (private, SSA and cost rental):**<br>• **€40 per tenancy per year**;<br>• late fee **€10 per month or part month** (resumed for tenancies starting on or after 1 Mar 2024);<br>• **composite fee €170 for up to 10 tenancies in the same building** registered together on time;<br>• **no fee** for a second or further registration of the same dwelling within 12 months if made within 1 month of the new tenancy's start.<br>AHB: €20, late €5, composite €85. [F] | RTB registration fees page | Fee optimiser: batch room tenancies to use the composite fee; flag free re-registrations. [I] Example: a 5-room house costs €40 as a joint tenancy, €200 as five room tenancies, or €170 composite. |
| **Data required:**<br>• **Landlord:** name, address, **PPSN and date of birth** (or company name and CRO number).<br>• **Property:** address, **Eircode** (must be correct; the address cannot be changed later), type, floor area, **BER (if held)**, local authority.<br>• **Tenancy:** start date, rent, deposit, number of occupants over and under 18, **charges paid by the tenant**.<br>• **Agent** details.<br>• **Tenants:** name, date of birth, contact details (18+); **PPSN "if available"**. [F] | RTB "How to register" | Collect this at onboarding so the RTB wizard can be completed in minutes. [I] PPSN storage needs a data-protection review (see §6). |
| **Channels:** the online **Tenancy Registration Account (portal.rtb.ie)**, 8 steps, drafts kept 60 days. Payment by card, PayPal or SEPA (under €4,000). Paper **RTB1** by post or email. **Sub-tenancies must use paper**. **SSA providers cannot use the portal**: they upload an **Excel Tenancy Data Sheet** (one per development, one row per room) to the **RTB Service Centre**. **No API or private-tenancy bulk upload was found.** [F] | RTB registration pages | [I] **Gap to exploit:** "RTB-ready" data sheets, step-by-step copy panels and evidence capture. Check whether an agent account can file on a landlord's behalf (see §6). |
| **RT number** (format RT-XXXX-XXXXXXXX) in the confirmation letter to landlord **and tenants**, also stored in the account's "Documents". [F] | RTB "How to register" | Store and display the RT number in the tenant portal. Tenants need it for the Rent Tax Credit; parents need it for claims on a child's rent. |
| **Updates:** a rent change within **1 month** of taking effect; tenant changes where 1 or more original tenants remain (free); the start date can only be corrected in writing. [F] | RTB "Updating registrations" | Task generation on events. |
| **Penalties:**<br>• **Fixed payment notice €100** (since 14 Sep 2026; 28 days to pay **and** fix);<br>• criminal: **Class A fine up to €5,000**, up to **12 months**, **€1,000 a day** while continuing, plus RTB costs;<br>• civil: **sanction up to €15,000 plus €15,000 costs per unregistered tenancy**.<br>Disputes are open to tenants and **registered** landlords. [F] (The RTB Annual Report 2025 says "fine of up to €4,000", which conflicts with the website.) | RTB consequences page; FPN page; Student Renting 101 | Compliance dashboard. |
| **Public "Check the Register":** an address-level Found Y/N result, no landlord names, appears within 48 hours of online registration. SSA is on a separate register. [F] | RTB check page | Show a "registered: yes" badge; tenants can check it themselves. |
| **Enforcement scale:** 7,008 registration enforcement notices and letters in 2025; 1,133 compliance notices for non-registration in Q2 2026. [F] | RTB AR 2025; Sep 2026 update | — |
| **Register size:** end-2025 there were 339,217 tenancies (243,598 private; **SSA 36,751** on p.7 versus 39,705 "at a glance"). Q3 2026: 240,394 private tenancies and 104,925 private landlords. [F] | RTB AR 2025; Dec 2026 update | Market sizing: about 105k private landlords. |

### 3.8 Rent records and information to give tenants at the start

| Rule | Source | App implication |
|---|---|---|
| **Rent book:** s.17 of the Housing (MP) Act 1992 lets regulations require a **rent book "or other documentation to the like effect"** (S.I. 146/1993, amended 2004 and 2010). Housing authority officers may inspect records "including machine-readable" ones. [F] Detailed content of the Regulations [U]. | lawreform 1992 Act s.17 | — |
| RTB current wording: landlords must provide "a **rent book, a receipt or statement** that acknowledges payments made for rent and any other payments (e.g. utilities)" (sample lease, Mar 2026). The checklist asks for "a rent book and receipts (if rent not being paid electronically)". [F] | RTB sample lease cl.9/27; checklist | [I] An always-on **digital rent statement** (payments matched from the Bank of Ireland feed, plus receipts) very likely meets the "statement" formulation. Confirm against S.I. 146/1993. |
| **Required or expected at the start:**<br>(1) **Rent setting notice** to the tenant and the RTB (mandatory; s.12(1)(i); fixed payment notice €200).<br>(2) **Landlord or agent contact details** "at all reasonable times" (s.12(1)(e),(f)).<br>(3) Rent book, receipt or statement.<br>(4) **Deposit receipt**.<br>(5) **Information about the property, building services, appliances and maintenance** (minimum-standards rule, per the RTB).<br>(6) RTB confirmation with the **RT number** (sent by the RTB).<br>(7) A written **tenancy agreement** (recommended, not mandatory; a copy before the start).<br>(8) An **inventory report signed by both parties, with dated photos** (recommended).<br>(9) A BER certificate to prospective tenants [U] (S.I. 243/2012). [F] except (9) | RTB landlord checklist; s.12; RTB minimum standards page | **Onboarding pack** generated per tenancy with an e-sign checklist. |
| **E-signing:** RTB sample lease cl.45 says "this Agreement and any amendments … may be entered into and signed electronically". [F] Electronic Commerce Act 2000 s.10(1)(b) carves out "the law governing the manner in which an interest in real property (including a leasehold interest) … may be created", but not "contracts … for the creation … of such interests". [F] [U]/[I] Deasy's Act s.4 requires writing only for terms longer than year-to-year, so student lets under 1 year carry little form risk. | RTB sample lease; lawreform ECA s.10 | E-sign leases and notices. Keep wet-ink as an option for terms over 1 year pending legal advice. |
| **Retention:** Revenue tells Rent Tax Credit claimants to "keep all records related to your rental arrangement". [F] | revenue.ie how-to-claim | Annual rent statement PDF for tenants and parents (tax year Jan–Dec). |

### 3.9 Minimum standards, fire safety, BER, entry and inspection

| Rule | Source | App implication |
|---|---|---|
| **S.I. 137/2019** (in force 1 May 2019) under s.18 of the 1992 Act, as summarised by the RTB:<br>• no damp; structurally sound;<br>• hot and cold water; permanently fixed heater in each bathroom;<br>• heating and ventilation the tenant can control; natural and artificial light;<br>• **window restrictors above 1,400 mm**;<br>• bins and pest control;<br>• **washing machine, plus a dryer if there is no private outdoor space**;<br>• cooking: **4-ring hob, oven, grill, microwave, fridge-freezer, sink** for leases under 10 years; separate storage for food and cleaning products;<br>• safe gas and electrical installations;<br>• **information about the property, building services, appliances and maintenance**. [F] Article-level text [U]. | RTB minimum standards page; lawreform 1992 Act s.18 | Property compliance checklist with photo evidence and renewal reminders (alarm tests, servicing). |
| **Fire safety:** houses need a **fire blanket, a fire detection and alarm system and an emergency evacuation plan**. **Multi-unit buildings** need fire detection and alarms, an evacuation plan and **emergency lighting in common areas**. **Carbon monoxide alarms "where needed"**. [F] | RTB minimum standards; Student Renting 101 | Fire-safety module: alarm test log, evacuation plan template shared through the portal. |
| **Fire Services Act 1981 s.18(2):** the person in control of premises used for sleeping accommodation, "excluding … a dwelling house occupied as a single dwelling", must take all reasonable measures against fire and for occupants' safety. Fire authorities can require fire-safety assessments. [F] [I] Room-by-room lets are more likely to fall within s.18 than a single joint household. | lawreform FSA 1981 s.18 | Higher fire-safety tier for houses let room by room. |
| **Enforcement:** local authorities inspect and can serve **Improvement** and **Prohibition** notices (a ban on re-letting), and prosecute. [F] | RTB minimum standards | Inspection-ready report export. |
| **BER:** RTB registration asks for the BER "if held". The Rent Register matches comparables on BER band. A rent reset after "substantial change" can rely on a BER gain of 7 or more levels. [F] BER certificate required for letting, and BER shown in adverts (S.I. 243/2012) [U]. EU EPBD recast 2024/1275 transposition due 29 May 2026 [U]. | RTB pages | Store the BER certificate and expiry; auto-insert the BER into listings. |
| **Entry and inspection:** the tenant must allow inspection "at reasonable intervals" on "a date and time **agreed in advance with the tenant**" (s.16(c)). The tenant is entitled to "peaceful and exclusive occupation" (s.12(1)(a)). The RTB says the landlord "must get your permission to enter except in emergencies". **New s.16(ca) (1 Mar 2026):** the tenant must allow accompanied viewings by buyers at reasonable intervals on agreed dates if the landlord intends to sell. [F] | lawreform s.16, s.12; Student Renting 101 | **Inspection scheduler** with tenant acceptance (consent logged); emergency-access log. |
| **Repairs:** the landlord must repair within a reasonable time. A tenant may recover reasonable, vouched costs where the landlord refused or failed to repair on request and delay would be unreasonable (health and safety risk or a significant drop in living conditions) (s.12(1)(b) and related paragraphs). Structure insurance and liability cover of at least €250,000 where obtainable (s.12(1)(c),(3)). [F] | lawreform s.12 | Maintenance ticketing with time-stamps; insurance certificate store. |

### 3.10 Equal Status Acts (advertising and tenant selection)

| Rule | Source | App implication |
|---|---|---|
| **No discrimination** in disposing of premises, ending tenancies or **providing accommodation** (s.6(1)), on the grounds of **gender, civil status, family status, sexual orientation, religion, age, disability, race and Traveller community** (s.3(2)), plus victimisation. [F] | lawreform ESA s.3, s.6 | Screening tools must not filter on protected grounds. |
| **Housing assistance ground** (s.3(3B), from 1 Jan 2016) applies to providing accommodation: receipt of rent supplement, **housing assistance (HAP)** or social welfare payments. The landlord may require rent supplement to be paid directly to them (s.6(1A)). The RTB lists "receipt of state housing payments (for example HAP)" as protected. [F] | lawreform ESA s.3; RTB landlord page | Listing linter: block "No HAP" and "no rent allowance". |
| **Exemptions:**<br>• accommodation in part (not a separate, self-contained part) of the provider's **own home** (s.6(2)(d)), which covers digs;<br>• **single-gender** accommodation where embarrassment or loss of privacy can reasonably be expected (s.6(2)(e));<br>• special-purpose categories (religious bodies, refuges, nursing homes and so on) under s.6(5).<br>There is **no explicit exemption for "students only"** lettings. [F] [I] "Students only" or age-banded adverts carry indirect age or family-status risk. | lawreform ESA s.6 | Flag "students only" or gender-restricted adverts for review; allow them only with a reason recorded. |
| **Discriminatory adverts are prohibited** (s.12). IHREC can serve compliance notices. [F] | lawreform ESA s.12 | Same linter. |
| **Complaints:** the complainant notifies the respondent in writing **within 2 months**, then refers to the **WRC within 6 months** (12 months for reasonable cause). Compensation is capped at the District Court's civil contract limit (s.27) [F], **€15,000** [U]. | lawreform ESA s.21, s.27 | Keep records of applicant communications and selection reasons. |

### 3.11 Disputes, enforcement and their scale

| Item | Figure or rule | Source |
|---|---|---|
| Dispute options | Early intervention, then **free phone mediation**, then **adjudication (€30)**, then **tribunal (€30 after mediation, €85 after adjudication)**. Determination Orders are binding and enforceable in the District Court. | [F] RTB AR 2025; Student Renting 101 |
| 2025 volume | **10,334** applications (up 8%); 3,378 adjudication and mediation hearings; 772 tribunal hearings; 2,423 Determination Orders; more than 2,100 withdrawn after early intervention. | [F] RTB AR 2025 |
| 2025 top reasons | Arrears or arrears plus overholding **23.5%**; landlord obligations 20%; **deposit retention 19%**; **NoT validity 17.5%**; overholding 16%. The report notes a rise in tenant challenges to NoT validity in late 2025. | [F] RTB AR 2025 |
| Processing time (cases closed in 2025) | Mediation 10.2 weeks; adjudication 20.4 weeks; tribunal 17.2 weeks. Early intervention 4.3 weeks. | [F] RTB AR 2025 |
| **Public hearings** | For applications made from **14 Sep 2026**, adjudication hearings are **public**; full reports are published "including party names, the property address, evidence and outcome". Mediation stays private. Tribunal hearing notice cut to 10 working days. | [F] RTB news 31 Aug 2026 |
| Damages and sanctions | Damages up to **€20,000** (disputes); sanctions up to **€15,000 plus €15,000 costs** (investigations). 2025: 280 investigations, 58 confirmed sanctions totalling €178,892, highest single sanction €22,000. | [F] Student Renting 101; RTB AR 2025 |
| Fixed payment notices (since 14 Sep 2026) | Six breaches: not registering; not updating details; **not giving rent setting information**; rent above the legal limit; not notifying a rent exemption; incorrect rent review notice. **€200 for rent breaches, €100 for others**; 28 days to pay **and** remedy, otherwise prosecution (fine up to €5,000 and a conviction). | [F] RTB FPN page; news |
| Notices of Termination trend | Q2 2026: 4,031 (50.2% for sale). Q3 2026: 3,751 (down 30.6% year on year). Q1 2026 spike: [I] about 7,060 implied by a 42.9% quarter-on-quarter fall. | [F] RTB quarterly updates Sep and Dec 2026 |
| Tenant screening | The RTB checklist suggests landlords search "the RTB website for all dispute outcomes involving the tenant". | [F] RTB landlord checklist |

**App implication** [I]:
- A dispute-ready evidence vault: lease, notices with service proof, RTB submission receipts, inventory photos, rent ledger, message history.
- One-click export in RTB Dispute Resolution Centre format, using its online uploads (live since Jul 2025).

### 3.12 Summer lets and short-term letting

| Rule | Source | App implication |
|---|---|---|
| The RTA excludes lets where the occupier is entitled to occupy "for the purpose of a holiday only" (s.3(2)(f)). Short-term lets are outside the RTB's remit. [F] | lawreform s.3; RTB students page | Summer-let mode, with the guest's purpose recorded. |
| **STL register** (Short-Term Letting and Tourism Act 2026; Fáilte Ireland):<br>• opened **2 Dec 2026**;<br>• covers units let "for up to 21 nights at a time";<br>• **€25 per unit**;<br>• a number is needed **before advertising**;<br>• existing hosts have 2 months to register;<br>• **the number must appear on adverts and listings from 2 Feb 2027**;<br>• the host self-declares planning compliance;<br>• platforms must display numbers and remove illegal listings. [F] | failteireland.ie (2 pages) | Track the STL number per unit and insert it into listings. [I] Rooms in houses used for student lets may need planning permission for short-term use. |
| SSA buildings stay SSA even if used for other purposes **outside term** (s.3(1A)(a)(i)). [F] | lawreform s.3 | — |
| [I] A summer let to a non-holiday occupier (for example an intern) is a **tenancy**. It needs registration and a rent setting notice, and the landlord can only end it with at least 90 days' notice. See §6 on lets shorter than 90 days. | — | Warn when the summer-let purpose is not a holiday. |

### 3.13 Tax hooks that depend on RTB compliance

| Relief | Rule | Source |
|---|---|---|
| **Rent Tax Credit** (tenants and parents) | **€1,000** a year (**€2,000** for jointly assessed couples) for **2022–2028**.<br>• Parents can claim for a child **aged under 23 at the start of the tax year in which the approved course began**, for property that is the child's term-time main residence.<br>• **Digs qualify** unless the landlord is related.<br>• SSA is included.<br>• Tenancies that must be RTB-registered must be registered.<br>• Claimants provide the **RTB number "where applicable"** (the claim can still be made without it, but the credit may be withdrawn later).<br>• Not available to HAP or other State-supported tenants, or where the landlord is an AHB. | [F] revenue.ie (4 pages) |
| **RPRIR** (landlords) | Maximum relief **€600 (2024), €800 (2025), €1,000 (2026), €1,000 (2027)**. The premises must be let under an **RTB-registered tenancy on 31 December** of the claim year. | [F] revenue.ie RPRIR (published 2 Mar 2026) |
| **Rent-a-room relief** (digs) | Exempt if income is no more than **€14,000**; if it is exceeded, the whole amount becomes taxable. Individuals only. | [F] revenue.ie |

**App implication** [I]:
- An annual **"Rent paid" certificate** for tenants and parents, showing the RT number, landlord details and amounts by tax year.
- A landlord alert if any let is unregistered on 31 December (RPRIR).

---

## 4. Comparison table: rules by letting model

| Dimension | A. Joint tenancy (whole house, one lease) | B. Individual room tenancies (landlord not resident) | C. SSA (s.3(1A)) | D. Digs (landlord lives there) | E. Holiday / STL (21 nights or fewer) |
|---|---|---|---|---|---|
| RTA applies | Yes [F] | Yes [F] | Yes, modified [F] | No [F] | No [F] |
| RTB registration | 1 × €40 a year [F] | N × €40, or composite €170 for up to 10 [F] | Per room, via Excel TDS [F] | No [F] | No; Fáilte STL €25 per unit [F] |
| Counts toward landlord size | 1 tenancy [F] | N tenancies; 4 or more makes a large landlord [F] | Not stated [U] | No [I] | No [I] |
| Rent control | 2%/CPI; resets on new tenancy if tenant chose to leave [F] | Same, per room tenancy [F]/[I] | 2%/CPI; no reset until 1 Mar 2029, then every 3 years [F] | None [F] | None [I] |
| Deposit / advance | ≤1 month / ≤1 month; nothing more during tenancy [F] | Same [F] | Same; extra advance only if rent and tuition go to the same provider [F] | Contract only [I] | Contract only [I] |
| Security of tenure | After 6 months: TMD (small) or unlimited (large) [F] | Same, but landlord is usually "large" [F]/[I] | None (no Part 4) [F] | None [F] | None [F] |
| Maximum term | None, but see the ≈10-month first-six-months ceiling [I] | Same [I] | 41 weeks unless the student asks for longer [F] | None [I] | 21 nights for STL [F] |
| Landlord notice (no fault) | First 6 months: 90–120 days [F] | Same [F] | At least 28 days [F] | Reasonable notice under contract [U] | n/a |
| Tenant notice | 28/35/42… days; fixed term binds subject to s.186 [F] | Same [F] | 28 days; 1 May–1 Oct any reason [F] | Contract [U] | n/a |
| Sub-let / assignment | With consent; refusal lets the tenant terminate (s.186) [F] | Same [F] | Not allowed [F] | n/a | n/a |
| RTB disputes | Yes [F] | Yes [F] | Yes [F] | No [F] | No [F] |
| Rent Tax Credit for tenant or parent | Yes, with RT number [F] | Yes [F] | Yes [F] | Yes, unless related [F] | No [I] |
| Equal Status | Applies [F] | Applies [F] | Applies [F] | Own-home exemption [F] | Applies to services [U] |

---

## 5. Implications for the founder's app

### 5.1 What to copy (already provided free by the RTB)

- **RTB templates (Sept 2026 versions):**
  - Notices of Termination for every ground, including "less than 6 months" and "by student" (SSA).
  - Written warnings for rent arrears and breach.
  - Notice of Rent Setting and Notice of Rent Review (prescribed forms, Sept 2026).
  - Sample tenancy agreement (Mar 2026), including e-sign clause 45, email-service consent clause 43, utilities-split clause 8 and joint-and-several liability.
- [I] Embed the wording exactly and add guided data entry and validation. Never paraphrase statutory text.
- **RTB Rent Calculator** (CSO CPI table) and the **Rent Register** comparables method.
- **RTB checklists** for starting a tenancy and for move-out (inventory, dated photos, meter readings, keys).

### 5.2 What to avoid (legal traps)

1. Collecting **semester or term rent in advance**, holding or booking fees, or **utility advances** beyond the two-month total. [F] s.19B
2. Defaulting to **12-month fixed terms** without explaining their effect on security of tenure. [I]
3. Letting landlords miss the **6-month window**, or serve notices without the **RTB copy within 7 days**. [F]
4. **Posting** Notices of Termination. Serving statutory notices **only by WhatsApp**. [F]/[I]
5. Rent increases above the calculator cap, or **resetting to market after a no-fault ending**. [F]
6. Listing text such as "No HAP", or unreviewed "students only" or "females only" filters. [F]/[I]
7. Calling room lets in houses where the landlord does not live "licences". [F]
8. Charging service charges above actual cost. [F]
9. Treating a mid-year replacement in a joint tenancy as a new tenancy for rent or registration purposes. [F]
10. Storing PPSNs without a clear lawful basis. [I] See §6.

### 5.3 Gaps to exploit (where the official tooling stops)

- **No RTB API.** [F] Build an "RTB co-pilot":
  - pre-filled registration and TDS data;
  - a field-by-field copy panel for the 8-step portal wizard;
  - an evidence locker for receipts and confirmations;
  - deadline engine covering:
    - registration: 1 month, plus annual anniversaries;
    - rent setting notice to the RTB: 1 month (same day as best practice);
    - Notice of Termination and rent review copies: 7 days;
    - registration update after a rent change: 1 month;
    - rent review: 90 days' notice;
    - rent arrears: 28 days from later receipt;
    - challenge windows: 90 and 28 days;
    - s.195 notice window;
    - the 6-month clock.
- **Rent chain ledger** per dwelling or room: last rent, date set, RT number, how the last tenancy ended. This decides whether a market reset is lawful, and auto-builds the rent setting notice.
- **Landlord-size meter** with a lease-structure simulator (joint vs room leases). [I] No incumbent product was observed doing this in this dimension; it is uniquely Irish.
- **Statutory notice service with an audit trail:**
  - e-sign by landlord or agent;
  - send to the tenant's consented email;
  - delivery log;
  - prompt for the RTB Service Centre upload;
  - store the RTB acknowledgement.
- **Two-tier messaging:**
  - **WhatsApp or SMS** for reminders, scheduled house-wide announcements, inspection booking and arrears nudges (informal);
  - **email plus PDF** for anything statutory (rent setting and review, warnings, Notices of Termination).
  - [I] This matches the founder's WhatsApp goal while staying safe under s.6. WhatsApp might arguably qualify as an "other electronic contact point", but that is untested.
- **Bank of Ireland feed → compliance outputs:**
  - automatic **rent receipts and statements** (rent book equivalent);
  - **arrears detection**, which starts the statutory warning-notice workflow;
  - the annual **Rent Tax Credit statement** for students and parents;
  - **proof of tenancy and payments** for disputes (the RTB uses rent-payment evidence to prove tenancies in prosecutions [F] RTB AR 2025).
- **Deposit transparency:** per-tenant deposit sub-ledger inside joint tenancies, itemised deductions with photos, and a timer for prompt return. [I] This differentiates while there is no statutory deposit protection scheme.
- **Public-hearing risk reduction** (since 14 Sep 2026): structured evidence lowers landlords' exposure to adverse published determinations. [I]

### 5.4 Data-model consequences [I]

- **Entities:** Landlord (company flag, tenancy count), Property, Unit (room or whole house), Tenancy (type: private / SSA / licence / holiday; start date; fixed-term end; created before or after 1 Mar 2026; RT number; status; end reason), TenancyParty (tenant, licensee, guarantor; join and leave dates), Notice (type, served date, method, RTB copy date, statutory attachments), RentSetting events, Deposit sub-ledger, UtilityBill (actual cost evidence), Inspection (agreed slot), ComplianceTask.
- **Rules versioning:** effective-dated rules (1 Mar 2026, 14 Sep 2026, future amendments). A tenancy's regime is fixed by its creation date.

---

## 6. Tenancy compliance features checklist

**Must-have (MVP for Irish student lettings)**

| # | Feature | Legal driver |
|---|---|---|
| M1 | Tenancy-type classifier (joint, room, SSA, digs licence, holiday/STL, exempt garden unit) with its own rule profile | s.3, s.3(1A), s.3(2)(f),(g),(j) |
| M2 | Lease generator from the RTB sample agreement (Mar 2026): joint-and-several clause, utilities split, break clause option, **email-service consent**, e-sign | RTB sample lease; s.6 |
| M3 | Deposit and advance validator (each ≤1 month; total ≤2 months including utilities and holding fees; monthly schedule; SSA relevant-provider exception only) | s.19B |
| M4 | Rent setting notice generator: Rent Calculator maths, or 3 Rent Register comparables; send to tenant; RTB upload task | s.12(1)(i), s.19(5B); FPN €200 |
| M5 | Rent chain ledger and market-reset eligibility check (tenant-choice, breach or unsuitability endings; 6-year cycle; 2-year vacancy; no reset after no-fault) | s.19(4)–(5) |
| M6 | RTB registration co-pilot: data capture, due dates (1 month and annual), late-fee warnings, composite-fee batching, RT number storage, updates for tenant or rent changes | s.134; RTB fees |
| M7 | **6-month clock** and first-six-months Notice of Termination window planner (90–120 days), with fixed-term and academic-year warnings | s.28(3), s.34; RTB template |
| M8 | Statutory notice engine (RTB templates; statements and statutory declarations checklist; date-of-service and 24-hour rule; notice-period tables; e-sign; email service log; **RTB copy within 7 days** tracker) | s.6, s.62, s.66, s.67 |
| M9 | Rent arrears workflow: informal reminders, then statutory warning to tenant and RTB (28 days from later receipt), then a 28-day Notice of Termination | s.67(3) |
| M10 | Landlord-size meter (tenancy count on the notice date; company flag) that gates the termination grounds offered | s.34 para 4(c), s.35B |
| M11 | Rent receipts and statements (rent book equivalent) generated from matched bank payments; annual tax-year statement showing the RT number | S.I. 146/1993 [U]; RTB; Revenue |
| M12 | Deposit ledger per tenant; move-out inspection; itemised deductions with evidence; prompt-return timer | s.12(1)(d),(4) |
| M13 | Tenant notice wizard (correct period; fixed-term rules; s.186 assignment-refusal route; SSA 1 May–1 Oct route) | s.66 Table 2, s.186, s.66(2C) |
| M14 | Inspection and access scheduler requiring the tenant's agreement; emergency-access log | s.16(c), s.12(1)(a) |
| M15 | Evidence vault and dispute export (notices, RTB receipts, inventory photos, ledger, messages) | RTB disputes, now public |
| M16 | Listing and screening linter (housing assistance ground, protected grounds, "No HAP") | ESA s.3(3B), s.6, s.12 |

**Should-have (v1.x)**

| # | Feature | Legal driver |
|---|---|---|
| S1 | Replace-a-housemate workflow (consent or refusal record, assignment or new tenant joins, deposit hand-over, RTB update) | s.16(k), s.50, s.186; RTB updating |
| S2 | Minimum-standards and fire-safety compliance checklist with photo evidence; information pack on building services and appliances | S.I. 137/2019; FSA 1981 s.18 |
| S3 | Rent review wizard (once per 12 months; 90 days; prescribed form; RTB copy within 7 days; registration update within 1 month) | s.19, s.22 [U section], RTB |
| S4 | Service-charge (utilities) pass-through with actual-cost evidence and per-tenant split | RTB Student Renting 101 |
| S5 | Occupant register (s.16(n)) and licensee-to-tenant requests (s.50(7)) | RTA |
| S6 | Compliance dashboard showing fixed-payment-notice risk across the portfolio | Act 33/2026 |
| S7 | SSA profile (41-week cap, 28-day notices, no sub-letting, TDS export, 2029 reset calendar) | s.3(1A), s.19C, s.66(2B) |

**Nice-to-have**

| # | Feature | Driver |
|---|---|---|
| N1 | STL register number tracking for summer lets (≤21 nights) and auto-insertion in adverts from 2 Feb 2027 | Short-Term Letting and Tourism Act 2026 |
| N2 | RPRIR "registered on 31 Dec" check and landlord tax pack | revenue.ie RPRIR |
| N3 | Garden-unit exemption helper | s.3(2)(j); S.I. 340/2026 |
| N4 | Voluntary deposit custody (subject to payment-licensing analysis) | No statutory scheme |
| N5 | Multilingual tenant notices and explainers (the RTB publishes a Ukrainian student leaflet) | Good practice |
| N6 | Rent Register comparables helper (search assistant plus saved printouts) | s.19 |

---

## 7. Open questions (for a solicitor or the RTB)

1. **Does a dedicated student house count as SSA?**
   - The case: a house where every room is let only to registered students during academic term, with summer lets outside term.
   - Section 3(1A) is broad. Section 3(1A)(b) preserves ordinary treatment of dwellings already covered before 2019, and the RTB says renting a private property to students "does not make the tenancy an SSA".
   - This matters a great deal: it decides Part 4 security, the 41-week cap and 28-day notice rules.
2. **What is the statutory basis of the 120-day maximum** for a first-six-months landlord notice? The RTB template (Sep 2026) and pages state it, but s.66 as revised has no such cap.
3. **Does a fixed-term tenancy of less than 6 months end automatically** at expiry, or must the landlord serve a 90-day notice? This is critical for semester and summer lets.
4. **How is "3 or fewer tenancies" counted?** Open points: whether SSA counts; co-owned properties; connected companies and spouses; whether a house with one joint tenancy plus licensees counts as one.
5. **Can WhatsApp count as an "other electronic contact point"** under s.6(1)(ca), with an adequate sending record? Is an e-signature acceptable on a Notice of Termination (s.62 requires it to be "signed")? The RTB recommends email with prior written consent.
6. **Rent books:** does a portal statement satisfy "other documentation to the like effect" under S.I. 146/1993 as amended in 2004 and 2010? The Regulations' text could not be accessed.
7. **Market-rent evidence for a single room:** the Rent Register filters by dwelling type, bedrooms, floor area and BER, with no room-let dimension. How do room landlords provide 3 comparables?
8. **Voluntary prepayment** of a semester by a student or parent in a private house: s.19B bans landlords from seeking or requiring it, and agreements from providing for it. Is an unsolicited prepayment lawful to accept?
9. **Deposit Protection Scheme:** any plan to commence the 2015 provisions, or a new scheme? None found. Monitor Budget 2027 and the Programme for Government.
10. **PPSN handling:** may a private software provider collect and store tenants' and landlords' PPSNs to pre-fill RTB forms (Social Welfare Consolidation Act 2005 s.262 rules on PPSN use, and GDPR)? This sits in another dimension; flagged here.
11. **Agent filing:** can a software company register tenancies or upload notices to the RTB as the landlord's "authorised agent" through the portal or Service Centre? What account model applies?
12. **Joint-tenant notices:** must a landlord's notice be addressed to and served on each joint tenant? Can one joint tenant's notice end a joint tenancy for everyone, given ss.51–52? The RTB only says "each tenant must receive an individual Notice of Termination" in the Tyrrelstown context.
13. **Commencement Order No. 3 (S.I. 497/2026)** of Act 33/2026: which provisions did it commence? Not verified.
14. **BER rules:** current text of S.I. 243/2012 and the status of transposing the EPBD recast (EU 2024/1275; deadline 29 May 2026) for rental advert disclosure. Not verified because SEAI and gov.ie were blocked.
15. **Fire Services Act s.18:** does it apply to room-let student houses (not "occupied as a single dwelling") but not to joint-let houses? What standard of "reasonable measures" do fire authorities expect?
16. **Equal Status Acts:** have "students only" adverts been considered by the WRC? Does s.6(2)(e) (single-gender) cover shared houses with shared bathrooms?
17. **Research limitation:** WebSearch was unavailable for this task. A follow-up pass with search should check:
    - Citizens Information and Threshold commentary;
    - the Oireachtas debates on Act 3/2026, including any student-specific amendments;
    - any 2027 announcements (Budget 2027 measures for renters and landlords).

---

## 8. Inconsistencies found in official sources (prefer the statute)

| Topic | Conflicting statements | Resolution |
|---|---|---|
| RTB copy of a Notice of Termination | "Same day" (RTB 1 Mar FAQ, Feb 2026 landlord PDF, Mar 2026 sample lease cl.40) vs "within 7 days" (NoT guide, first-six-months template, s.62(1A)) | Same day from 1 Mar to 13 Sep 2026; **within 7 days from 14 Sep 2026** (Act 33/2026 s.26). [F] |
| Rent setting notice to the RTB | "Same day" (RTB rent page) vs "within one month" (RTB guide; s.12(1)(i); s.19(5B)) | Statute says 1 month; same day is safest. [F]/[I] |
| SSA landlord notice | RTB SSA ending page lists 90–224 day periods; s.66(2B) says "not less than 28 days" for s.3(1A) tenancies | Statute: at least 28 days. [F] |
| Registration deadline | "Within 30 days" (How to register) vs "within one month" (statute, other pages) | Use 1 month and warn at 28 days. [I] |
| Criminal fine for non-registration | RTB AR 2025: "up to €4,000"; website: Class A, up to €5,000 | Website is current. [F] |
| SSA tenancy count at end of 2025 | 36,751 (AR p.7) vs 39,705 (AR "at a glance" and homepage) | Unresolved. |
| Rent review interval | One RTB page mentions a 24-month rule "for RPZs" | Legacy text; current rule is 12 months. [F] |
| Garden-unit exemption date | RTB: units placed after 27 Jul 2026; LRC: s.3(2)(j) inserted 31 Jul 2026 | The planning S.I. date and the RTA commencement date differ. [I] |
| Dispute applicants 2025 | AR layout shows both "55% tenants / 42% landlords" and "56% landlords / 42% tenants" | Unresolved (PDF layout). |

---

## 9. Sources (all accessed 5 Dec 2026)

**Primary: Residential Tenancies Board (rtb.ie)**
- https://www.rtb.ie/ (homepage; 2025 register statistics)
- https://rtb.ie/renting/rental-law-changes-from-1-march/
- https://rtb.ie/renting/tenants-right-to-stay-in-a-rented-property/
- https://rtb.ie/wp-content/uploads/2026/02/New-Rental-Rules-Landlord-Overview.pdf
- https://rtb.ie/wp-content/uploads/2026/02/Ending-a-Tenancy-Landlord-Guide-1.pdf
- https://rtb.ie/renting/how-a-landlord-can-end-a-tenancy/
- https://www.rtb.ie/renting/ending-a-tenancy/how-a-tenant-can-end-a-tenancy/
- https://rtb.ie/renting/ending-a-tenancy/notice-of-termination-guide/
- https://rtb.ie/notice-of-termination-guides/
- https://rtb.ie/resources/category/ending-a-tenancy/ (templates, Sep 2026)
- https://rtb.ie/wp-content/uploads/2026/09/07.1-09262-Notice-of-termination-to-end-a-tenancy-of-less-than-6-months-for-reason-other-than-breach-of-obligations-and-dwelling-not-suitable-to-tenant-needs.docx
- https://rtb.ie/renting/ending-a-tenancy/ending-a-student-specific-accommodation-tenancy/
- https://rtb.ie/renting/beginning-a-tenancy/students/
- https://rtb.ie/students/
- https://rtb.ie/wp-content/uploads/2026/08/Student-Renting-Handbook-WEB-English.pdf (Student Renting 101, Aug 2026)
- https://rtb.ie/wp-content/uploads/2026/08/Guide-for-landlords.pdf (Student Renting 101: The Landlord Guide, Aug 2026)
- https://rtb.ie/renting/types-of-tenancies/student-specific-accommodation/
- https://rtb.ie/renting/types-of-tenancies/
- https://rtb.ie/renting/types-of-tenancies/private-residential-tenancies/
- https://rtb.ie/renting/guide-to-rent-setting-notices/
- https://rtb.ie/renting/guide-to-rent-review-notices/
- https://rtb.ie/renting/setting-and-reviewing-private-rents-from-1-march-2026/
- https://rtb.ie/renting/setting-and-reviewing-ssa-rents/
- https://rtb.ie/rtb-rent-calculator/
- https://rtb.ie/rtb-rent-register/
- https://rtb.ie/renting/rights-responsibilities/security-deposits/
- https://rtb.ie/renting/rights-responsibilities/subletting-and-assignment/
- https://rtb.ie/renting/rights-responsibilities/minimum-standards-for-rental-properties/
- https://rtb.ie/renting/rights-responsibilities/landlord-rights-responsibilities/
- https://rtb.ie/renting/beginning-a-tenancy/landlord-checklist/
- https://rtb.ie/wp-content/uploads/2026/03/Sample-Private-Residential-Tenancy-Agreement_Updated-March-2026.pdf
- https://rtb.ie/register-tenancies/
- https://rtb.ie/register-tenancies/register-a-tenancy/how-to-register/
- https://rtb.ie/register-tenancies/register-a-tenancy/when-to-register/
- https://rtb.ie/register-tenancies/register-a-tenancy/who-should-register/
- https://rtb.ie/register-tenancies/register-a-tenancy/registration-fees/
- https://rtb.ie/register-tenancies/register-a-tenancy/updating-registrations/
- https://rtb.ie/register-tenancies/register-a-tenancy/consequences-of-not-registering/
- https://rtb.ie/register-tenancies/register-a-tenancy/how-to-register-a-student-specific-accommodation-ssa-tenancy/
- https://rtb.ie/register-tenancies/garden-housing-units/
- https://rtb.ie/compliance/check-the-register/
- https://rtb.ie/compliance/fixed-payment-notices/how-do-fixed-payment-notices-work/
- https://rtb.ie/about/news/important-changes-to-rental-law-from-14-september-2026/ (31 Aug 2026)
- https://rtb.ie/about/news/rtb-issues-directors-quarterly-update-on-rental-sector-sept-2026/
- https://rtb.ie/about/news/rtb-issues-directors-quarterly-update-december-2026/ (3 Dec 2026)
- https://rtb.ie/about/news/rtb-launches-rent-setting-notice-awareness-campaign/ (23 Nov 2026)
- https://rtb.ie/wp-content/uploads/2026/11/RTB-Annual-Report-2025.pdf
- https://rtb.ie/data-insights/rtb-data-hub/dispute-applications/

**Primary: Law Reform Commission revised Acts (revisedacts.lawreform.ie; RTA updated to 25 Sep 2026)**
- RTA 2004 front page: https://revisedacts.lawreform.ie/eli/2004/act/27/front/revised/en/html
- RTA sections (pattern https://revisedacts.lawreform.ie/eli/2004/act/27/section/N/revised/en/html), for N = 3, 5, 6, 12, 16, 19, 19B, 19C, 24A, 24B, 28, 34, 35B, 49, 50, 51, 52, 62, 66, 67, 134, 135, 186, 195
- Equal Status Act 2000 s.3, s.6, s.12, s.21, s.27: https://revisedacts.lawreform.ie/eli/2000/act/8/section/6/revised/en/html (and the same pattern for the other sections)
- Housing (Miscellaneous Provisions) Act 1992 s.17 (rent books) and s.18 (standards): https://revisedacts.lawreform.ie/eli/1992/act/18/section/17/revised/en/html ; https://revisedacts.lawreform.ie/eli/1992/act/18/section/18/revised/en/html
- Fire Services Act 1981 s.18: https://revisedacts.lawreform.ie/eli/1981/act/30/section/18/revised/en/html
- Electronic Commerce Act 2000 s.10: https://revisedacts.lawreform.ie/eli/2000/act/27/section/10/revised/en/html

**Primary: Revenue**
- https://www.revenue.ie/en/personal-tax-credits-reliefs-and-exemptions/land-and-property/rent-credit/index.aspx
- https://www.revenue.ie/en/personal-tax-credits-reliefs-and-exemptions/land-and-property/rent-credit/qualifying-conditions.aspx
- https://www.revenue.ie/en/personal-tax-credits-reliefs-and-exemptions/land-and-property/rent-credit/how-to-claim.aspx
- https://www.revenue.ie/en/personal-tax-credits-reliefs-and-exemptions/land-and-property/rent-credit/used-by-child.aspx
- https://www.revenue.ie/en/personal-tax-credits-reliefs-and-exemptions/land-and-property/rprir/index.aspx
- https://www.revenue.ie/en/personal-tax-credits-reliefs-and-exemptions/land-and-property/rprir/qualifying-conditions.aspx
- https://www.revenue.ie/en/personal-tax-credits-reliefs-and-exemptions/land-and-property/rent-a-room-relief/index.aspx

**Primary: Fáilte Ireland**
- https://www.failteireland.ie/en/press-releases/short-term-letting-register (2 Dec 2026)
- https://www.failteireland.ie/en/short-term-letting-register

**Blocked or unavailable (not used):** irishstatutebook.ie (403), citizensinformation.ie (403), gov.ie (403), seai.ie (403), ihrec.ie (500), threshold.ie (empty), eur-lex.europa.eu (empty), services.rtb.ie (JavaScript app).
