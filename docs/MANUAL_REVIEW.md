# Day 5 Phase 1A — agent-assisted legal source audit

Baseline 86b9c34 (v0.4.0). [Preserved evaluation](../evaluation/result-c3f051c0da374c589aa40812a336b693.json), SHA-256 `e725e6fceebf0670b3e5716534c5f17b38001859de2ff9796a3d3ec3b3057b4b`. This is an agent-assisted review of the preserved official editions.

The artifact stores ordered citation excerpts and statuses, but no independent answer string or refusal wording. Actual answer evidence below reproduces the saved excerpts in order, consistent with production extractive assembly. Empty or absent citations mean no accepted text is available. No missing answer was reconstructed.

## Method

Selected the seven required cases plus 13 cases across all four instruments, including three refusals. Compared excerpts directly against raw physical PDFs with PyMuPDF sorted text, whitespace normalization and token-difference inspection. Identified differences are watermarks, headers, physical page footers and editorial superscripts. Compared each citation URL and SHA-256 against the source registry and actual PDF. Links append one-based physical PDF pages; remote availability was not retested. Scope is the four preserved editions, not a current-law enforceability assessment. DPDP provisions have staggered commencement; operational advice requires checking applicable commencement dates.

PASS means sufficient evidence or appropriate refusal; PARTIAL means target evidence present with potentially misleading additional context; FAIL means insufficient evidence, false refusal or verification failure; PROVIDER FAILURE is separate.

## Official source editions

| Instrument and edition | Official PDF | SHA-256 |
|---|---|---|
| Information Technology Act, 2000 (India Code consolidated text as on 2025-06-27) | [PDF](https://indiacode.gov.in/server/api/core/bitstreams/770a7d02-48f2-4274-bab9-10d0f48ee264/content) | `003b3218fe399b293c73f6aef9ca52e5c1d080388c43fb0523572c1dc5f3d529` |
| Digital Personal Data Protection Act, 2023 (India Code consolidated text as on 2025-11-19) | [PDF](https://indiacode.gov.in/server/api/core/bitstreams/52f9ecbb-b927-4ba6-ae6f-ca2fac50d4df/content) | `dda561b9fd6420e1b99157b60f92bb0470a6154c6d559bbee3482ac255ac2c24` |
| Digital Personal Data Protection Rules, 2025 (Original Gazette G.S.R. 846(E)) | [PDF](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf) | `eabc7d05e013144615d78ddc0e8b9c9aac1920e814f4fad38ce6560951f5aa08` |
| Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 (MeitY consolidation updated as on 2026-02-10, incorporating the 2026-02-26 corrigendum) | [PDF](https://www.meity.gov.in/static/uploads/2026/03/0b576f2071694b52e4cd6bb1b6dfab1e.pdf) | `a4c1a468dab5ffa29280a8d37a10a2a0d4d2644394ce5254db5b9eb714422c9d` |

All four originals matched registered SHA-256 and page counts.

## Cases

### Q01 — PASS

**Question.** Under IT Act section 4, when can a writing requirement be satisfied electronically?
**Scope and status.** Supported; recorded `answered`.
**Expected legal evidence and verdict reason.** Electronic availability and accessibility for subsequent reference are both required. Both are quoted. IndiaCode watermark omitted.
**Official source.** Information Technology Act, 2000, 4(a)–(b), [physical PDF page 11](https://indiacode.gov.in/server/api/core/bitstreams/770a7d02-48f2-4274-bab9-10d0f48ee264/content#page=11).

**Actual recorded answer evidence.**

- `it-act-2000:section:4`, [physical PDF pages 11–11](https://indiacode.gov.in/server/api/core/bitstreams/770a7d02-48f2-4274-bab9-10d0f48ee264/content#page=11). Substantive quotation matches PDF after documented layout/editorial normalization.

> 4. Legal recognition of electronic records.–Where any law provides that information or any other
> matter shall be in writing or in the typewritten or printed form, then, notwithstanding anything contained
> in such law, such requirement shall be deemed to have been satisfied if such information or matter is–
> (a) rendered or made available in an electronic form; and
> (b) accessible so as to be usable for a subsequent reference.

**Refusal assessment.** Appropriate to answer.

### Q07 — PASS

**Question.** What must a digital signature subscriber do upon discovering a compromised private key under the IT Act?
**Scope and status.** Supported; recorded `answered`.
**Expected legal evidence and verdict reason.** Immediately inform the Certifying Authority in the manner specified by regulations; liability continues until notification. Full provision includes these conditions and reasonable care. Editorial superscript 4 omitted.
**Official source.** Information Technology Act, 2000, 42(2), Explanation, [physical PDF page 20](https://indiacode.gov.in/server/api/core/bitstreams/770a7d02-48f2-4274-bab9-10d0f48ee264/content#page=20).

**Actual recorded answer evidence.**

- `it-act-2000:section:42`, [physical PDF pages 20–20](https://indiacode.gov.in/server/api/core/bitstreams/770a7d02-48f2-4274-bab9-10d0f48ee264/content#page=20). Substantive quotation matches PDF after documented layout/editorial normalization.

> 42. Control of private key.–(1) Every subscriber shall exercise reasonable care to retain control of
> the private key corresponding to the public key listed in his Digital Signature Certificate and take all steps
> to prevent its disclosure ***.
> (2) If the private key corresponding to the public key listed in the Digital Signature Certificate has
> been compromised, then, the subscriber shall communicate the same without any delay to the Certifying
> Authority in such manner as may be specified by the regulations.
> Explanation.–For the removal of doubts, it is hereby declared that the subscriber shall be liable till he
> has informed the Certifying Authority that the private key has been compromised.

**Refusal assessment.** Appropriate to answer.

### Q09 — PASS

**Question.** Which IT Act provision addresses dishonest use of another person's password?
**Scope and status.** Supported; recorded `answered`.
**Expected legal evidence and verdict reason.** Identity theft includes fraudulent or dishonest use of another person’s password or unique identification feature. Correct identifier and elements; penalty context included.
**Official source.** Information Technology Act, 2000, 66C, [physical PDF page 26](https://indiacode.gov.in/server/api/core/bitstreams/770a7d02-48f2-4274-bab9-10d0f48ee264/content#page=26).

**Actual recorded answer evidence.**

- `it-act-2000:section:66C`, [physical PDF pages 26–26](https://indiacode.gov.in/server/api/core/bitstreams/770a7d02-48f2-4274-bab9-10d0f48ee264/content#page=26). Substantive quotation matches PDF after documented layout/editorial normalization.

> 66C. Punishment for identity theft.–Whoever, fraudulently or dishonestly make use of the
> electronic signature, password or any other unique identification feature of any other person, shall be
> punished with imprisonment of either description for a term which may extend to three years and shall
> also be liable to fine which may extend to rupees one lakh.

**Refusal assessment.** Appropriate to answer.

### Q13 — PASS

**Question.** What two bases for a lawful purpose are stated in DPDP Act section 4?
**Scope and status.** Supported; recorded `answered`.
**Expected legal evidence and verdict reason.** Consent or certain legitimate uses; lawful purpose is a purpose not expressly forbidden by law. Both grounds and statutory compliance are included.
**Official source.** Digital Personal Data Protection Act, 2023, 4(1)–(2), [physical PDF page 7](https://indiacode.gov.in/server/api/core/bitstreams/52f9ecbb-b927-4ba6-ae6f-ca2fac50d4df/content#page=7).

**Actual recorded answer evidence.**

- `dpdp-act-2023:section:4`, [physical PDF pages 7–7](https://indiacode.gov.in/server/api/core/bitstreams/52f9ecbb-b927-4ba6-ae6f-ca2fac50d4df/content#page=7). Substantive quotation matches PDF after documented layout/editorial normalization.

> 4. Grounds for processing personal data.—(1) A person may process the personal data of a Data
> Principal only in accordance with the provisions of this Act and for a lawful purpose,—
> (a) for which the Data Principal has given her consent; or
> (b) for certain legitimate uses.
> (2) For the purposes of this section, the expression “lawful purpose” means any purpose which is
> not expressly forbidden by law.

**Refusal assessment.** Appropriate to answer.

### Q15 — FAIL

**Question.** Under the DPDP Act, how easy must withdrawing consent be relative to granting it?
**Scope and status.** Supported; recorded `answered`.
**Expected legal evidence and verdict reason.** Where consent is the processing basis, withdrawal at any time must be comparable in ease to giving consent. Actual subsection 6(5) and shopping illustration concern consequences and prior legality; omit the requested comparison. Select operative subsection 6(4).
**Official source.** Digital Personal Data Protection Act, 2023, 6(4), [physical PDF page 9](https://indiacode.gov.in/server/api/core/bitstreams/52f9ecbb-b927-4ba6-ae6f-ca2fac50d4df/content#page=9).

**Actual recorded answer evidence.**

- `dpdp-act-2023:section:6`, [physical PDF pages 9–9](https://indiacode.gov.in/server/api/core/bitstreams/52f9ecbb-b927-4ba6-ae6f-ca2fac50d4df/content#page=9). Substantive quotation matches PDF after documented layout/editorial normalization.

> (5) The consequences of the withdrawal referred to in sub-section (4) shall be borne by the Data
> Principal, and such withdrawal shall not affect the legality of processing of the personal data based on
> consent before its withdrawal.
> Illustration.
> X, an individual, is the user of an online shopping app or website operated by Y, an e-commerce
> service provider. X consents to the processing of her personal data by Y for the purpose of fulfilling her
> supply order and places an order for supply of a good while making payment for the same. If X
> withdraws her consent, Y may stop enabling X to use the app or website for placing orders, but may
> not stop the processing for supply of the goods already ordered and paid for by X.

**Refusal assessment.** Appropriate to answer.

### Q17 — PASS

**Question.** What type of parental consent does DPDP Act section 9 prescribe before processing a child's personal data?
**Scope and status.** Supported; recorded `answered`.
**Expected legal evidence and verdict reason.** Verifiable parental consent before processing; lawful guardian where applicable; prescribed class/purpose and notified age exemptions. Full text spans pages 11–12 and includes exemptions. Page footer 11 omitted.
**Official source.** Digital Personal Data Protection Act, 2023, 9(1), (4)–(5), [physical PDF page 11](https://indiacode.gov.in/server/api/core/bitstreams/52f9ecbb-b927-4ba6-ae6f-ca2fac50d4df/content#page=11).

**Actual recorded answer evidence.**

- `dpdp-act-2023:section:9`, [physical PDF pages 11–12](https://indiacode.gov.in/server/api/core/bitstreams/52f9ecbb-b927-4ba6-ae6f-ca2fac50d4df/content#page=11). Substantive quotation matches PDF after documented layout/editorial normalization.

> 9. Processing of personal data of children.—(1) The Data Fiduciary shall, before processing any
> personal data of a child or a person with disability who has a lawful guardian obtain verifiable consent
> of the parent of such child or the lawful guardian, as the case may be, in such manner as may be
> prescribed.
> Explanation.—For the purpose of this sub-section, the expression “consent of the parent” includes
> the consent of lawful guardian, wherever applicable.
> (2) A Data Fiduciary shall not undertake such processing of personal data that is likely to cause any
> detrimental effect on the well-being of a child.
> (3) A Data Fiduciary shall not undertake tracking or behavioural monitoring of children or targeted
> advertising directed at children.
> (4) The provisions of sub-sections (1) and (3) shall not be applicable to processing of personal data
> of a child by such classes of Data Fiduciaries or for such purposes, and subject to such conditions, as
> may be prescribed.
> (5) The Central Government may, if satisfied that a Data Fiduciary has ensured that its processing
> of personal data of children is done in a manner that is verifiably safe, notify for such processing by
> such Data Fiduciary the age above which that Data Fiduciary shall be exempt from the applicability of
> all or any of the obligations under sub-sections (1) and (3) in respect of processing by that Data
> Fiduciary as the notification may specify.

**Refusal assessment.** Appropriate to answer.

### Q19 — PARTIAL

**Question.** Under the DPDP Act, when may a fiduciary retain data despite a request for erasure?
**Scope and status.** Supported; recorded `answered`.
**Expected legal evidence and verdict reason.** Erase upon prescribed request unless retention necessary for specified purpose or compliance with law; right covers previously consented data. Section 12 fully answers; extra section 8(7) describes withdrawal/purpose exhaustion and separate legal-retention exception without distinguishing triggers. Keep 12(3) primary and label supplemental context. IndiaCode watermark omitted in both excerpts.
**Official source.** Digital Personal Data Protection Act, 2023, 12(1), (3), [physical PDF page 13](https://indiacode.gov.in/server/api/core/bitstreams/52f9ecbb-b927-4ba6-ae6f-ca2fac50d4df/content#page=13).

**Actual recorded answer evidence.**

- `dpdp-act-2023:section:12`, [physical PDF pages 13–13](https://indiacode.gov.in/server/api/core/bitstreams/52f9ecbb-b927-4ba6-ae6f-ca2fac50d4df/content#page=13). Substantive quotation matches PDF after documented layout/editorial normalization.

> 12. Right to correction and erasure of personal data.—(1) A Data Principal shall have the right
> to correction, completion, updating and erasure of her personal data for the processing of which she has
> previously given consent, including consent as referred to in clause (a) of section 7, in accordance with
> any requirement or procedure under any law for the time being in force.
> (2) A Data Fiduciary shall, upon receiving a request for correction, completion or updating from a
> Data Principal,—
> (a) correct the inaccurate or misleading personal data;
> (b) complete the incomplete personal data; and
> (c) update the personal data.
> (3) A Data Principal shall make a request in such manner as may be prescribed to the Data Fiduciary
> for erasure of her personal data, and upon receipt of such a request, the Data Fiduciary shall erase her
> personal data unless retention of the same is necessary for the specified purpose or for compliance with
> any law for the time being in force.

- `dpdp-act-2023:section:8`, [physical PDF pages 11–11](https://indiacode.gov.in/server/api/core/bitstreams/52f9ecbb-b927-4ba6-ae6f-ca2fac50d4df/content#page=11). Substantive quotation matches PDF after documented layout/editorial normalization.

> (7) A Data Fiduciary shall, unless retention is necessary for compliance with any law for the time
> being in force,—
> (a) erase personal data, upon the Data Principal withdrawing her consent or as soon as it is
> reasonable to assume that the specified purpose is no longer being served, whichever is earlier; and
> (b) cause its Data Processor to erase any personal data that was made available by the Data
> Fiduciary for processing to such Data Processor.
> Illustrations.
> (I) X, an individual, registers herself on an online marketplace operated by Y, an e-commerce
> service provider. X gives her consent to Y for the processing of her personal data for selling her used
> car. The online marketplace helps conclude the sale. Y shall no longer retain her personal data.
> (II) X, an individual, decides to close her savings account with Y, a bank. Y is required by law
> applicable to banks to maintain the record of the identity of its clients for a period of ten years beyond
> closing of accounts. Since retention is necessary for compliance with law, Y shall retain X’s personal
> data for the said period.

**Refusal assessment.** Appropriate to answer.

### Q23 — PASS

**Question.** Must a notice under DPDP Rule 3 be understandable independently of other information?
**Scope and status.** Supported; recorded `answered`.
**Expected legal evidence and verdict reason.** Notice must be independently understandable. Full rule spans pages 24–25 and includes other notice conditions; intervening Gazette header omitted.
**Official source.** Digital Personal Data Protection Rules, 2025, 3(a), [physical PDF page 24](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf#page=24).

**Actual recorded answer evidence.**

- `dpdp-rules-2025:rule:3`, [physical PDF pages 24–25](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf#page=24). Substantive quotation matches PDF after documented layout/editorial normalization.

> 3. Notice given by Data Fiduciary to Data Principal. —The notice given by the Data Fiduciary to the
> Data Principal shall—
> (a) be presented and be understandable independently of any other information that has been, is or may
> be made available by such Data Fiduciary;
> (b) give, in clear and plain language, a fair account of the details necessary to enable the Data Principal
> to give specific and informed consent for the processing of her personal data, which shall include,
> at the minimum, —
> (i) an itemised description of such personal data; and
> (ii) the specified purpose or purposes of, and specific description of the goods or services to be
> provided or uses to be enabled by, such processing; and
> (c) give, the particular communication link for accessing the website or app, or both, of such Data
> Fiduciary, and a description of other means, if any, using which such Data Principal may—
> (i)
> withdraw her consent, with the ease of doing so being comparable to that with which
> such consent was given;
> (ii)
> exercise her rights under the Act; and
> (iii) make a complaint to the Board.

**Refusal assessment.** Appropriate to answer.

### Q24 — PASS

**Question.** What retention period is specified for security logs and personal data in DPDP Rule 6(1)(e), subject to other laws?
**Scope and status.** Supported; recorded `answered`.
**Expected legal evidence and verdict reason.** One year for relevant logs and personal data unless compliance with law requires otherwise, for detection/remediation/continuity. All conditions included.
**Official source.** Digital Personal Data Protection Rules, 2025, 6(1)(e), [physical PDF page 26](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf#page=26).

**Actual recorded answer evidence.**

- `dpdp-rules-2025:rule:6`, [physical PDF pages 26–26](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf#page=26). Substantive quotation matches PDF after documented layout/editorial normalization.

> 6. Reasonable security safeguards. — (1) A Data Fiduciary shall protect personal data in its possession or
> under its control, including in respect of any processing undertaken by it or on its behalf by a Data
> Processor, by taking reasonable security safeguards to prevent personal data breach, which shall include, at
> the minimum, —
> (a) appropriate data security measures, such as securing of personal data through encryption,
> obfuscation, masking or the use of virtual tokens mapped to that personal data;
> (b) appropriate measures to control access to the computer resources used by such Data Fiduciary or
> such a Data Processor, wherever applicable;
> (c) visibility on the accessing of such personal data, through appropriate logs, monitoring and review,
> for enabling detection of unauthorised access, its investigation and remediation to prevent
> recurrence;
> (d) reasonable measures for continued processing in the event of confidentiality, integrity or
> availability of such personal data being compromised as a result of destruction or loss of access to
> personal data or otherwise, such as by way of data-backups;
> (e) for enabling the detection of unauthorised access, its investigation, remediation to prevent
> recurrence and continued processing in the event of such a compromise, retain such logs and
> personal data for a period of one year, unless compliance with any law for the time being in force
> requires otherwise;
> (f) appropriate provision in the contract entered into between such Data Fiduciary and such a Data
> Processor, wherever applicable, for taking reasonable security safeguards; and
> (g) appropriate technical and organisational measures to ensure effective observance of security
> safeguards.
> (2) In this rule, the expression “computer resource” shall have the same meaning as is assigned to it in
> Information Technology Act, 2000 (21 of 2000).

**Refusal assessment.** Appropriate to answer.

### Q25 — PASS

**Question.** Under DPDP Rule 7, what time limit is specified for updated detailed breach information to the Board, subject to an extension?
**Scope and status.** Supported; recorded `answered`.
**Expected legal evidence and verdict reason.** Within 72 hours of awareness or such longer period as Board allows on written request. Both deadline and extension are quoted; immediate initial notice distinguished in 7(2)(a).
**Official source.** Digital Personal Data Protection Rules, 2025, 7(2)(b), [physical PDF page 26](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf#page=26).

**Actual recorded answer evidence.**

- `dpdp-rules-2025:rule:7`, [physical PDF pages 26–26](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf#page=26). Substantive quotation matches PDF after documented layout/editorial normalization.

> 7. Intimation of personal data breach. — (1) On becoming aware of any personal data breach, the Data
> Fiduciary shall, to the best of its knowledge, intimate to each affected Data Principal, in a concise, clear and
> plain manner and without delay, through her user account or any mode of communication registered by her
> with the Data Fiduciary, —
> (a) a description of the breach, including its nature, extent and the timing of its occurrence;
> (b) the consequences relevant to her, that are likely to arise from the breach;
> (c) the measures implemented and being implemented by the Data Fiduciary, if any, to mitigate risk;
> (d) the safety measures that she may take to protect her interests; and
> (e) business contact information of a person who is able to respond on behalf of the Data Fiduciary, to
> queries, if any, of the Data Principal.
> (2) On becoming aware of any personal data breach, the Data Fiduciary shall intimate to the Board, —
> (a) without delay, a description of the breach, including its nature, extent, timing and location of
> occurrence and the likely impact;
> (b) within seventy-two hours of becoming aware of the breach, or within such longer period as the
> Board may allow on a request made in writing in this behalf, —
> (i)
> updated and detailed information in respect of such description;
> (ii) the broad facts related to the events, circumstances and reasons leading to the breach;
> (iii) measures implemented or proposed, if any, to mitigate risk;
> (iv) any findings regarding the person who caused the breach;
> (v) remedial measures taken to prevent recurrence of such breach; and
> (vi) a report regarding the intimations given to affected Data Principals.

**Refusal assessment.** Appropriate to answer.

### Q27 — FAIL

**Question.** What age is an adult under DPDP Rule 10 for checking parental consent?
**Scope and status.** Supported; recorded `unsupported`.
**Expected legal evidence and verdict reason.** Adult is an individual who has completed eighteen years; rule 10(1) provides identity and age checks. Provider-associated unsupported response despite Rule 10 retrieved. Improve definition selection.
**Official source.** Digital Personal Data Protection Rules, 2025, 10(2)(a), [physical PDF page 27](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf#page=27).

**Actual recorded answer evidence.**
No accepted citation or answer text recorded.

**Refusal assessment.** Inappropriate refusal.

### Q29 — PARTIAL

**Question.** Under the indexed IT Intermediary Rules, how is the grievance appeal process conducted from filing to decision?
**Scope and status.** Supported; recorded `answered`.
**Expected legal evidence and verdict reason.** Online dispute resolution, entire appeal from filing to decision through digital mode; 3A(3)–(4) supplies filing and endeavour-to-resolve periods. Correct primary rule but Rules 10, 12 and 14 concern separate publisher Code of Ethics/self-regulatory/oversight process. Isolated 12/14 clauses compound ambiguity; remove unrelated citations. Editorial superscript markers 1–3 omitted from 3A.
**Official source.** Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021, 3A(6), [physical PDF page 13](https://www.meity.gov.in/static/uploads/2026/03/0b576f2071694b52e4cd6bb1b6dfab1e.pdf#page=13).

**Actual recorded answer evidence.**

- `it-rules-2021:rule:3A`, [physical PDF pages 13–13](https://www.meity.gov.in/static/uploads/2026/03/0b576f2071694b52e4cd6bb1b6dfab1e.pdf#page=13). Substantive quotation matches PDF after documented layout/editorial normalization.

> [3A. Appeal to Grievance Appellate Committee(s).—(1) The Central Government shall, by
> notification, establish one or more Grievance Appellate Committees within three months from the
> date of commencement of the Information Technology (Intermediary Guidelines and Digital Media
> Ethics Code) Amendment Rules, 2022.
> (2) Each Grievance Appellate Committee shall consist of a chairperson and two whole time
> members appointed by the Central Government, of which one shall be a member ex-officio and two
> shall be independent members.
> (3) [Any person who is aggrieved by a decision of the Grievance Officer or whose grievance is not
> resolved within the period specified for resolution in sub-clause (i) of clause (a) of sub-rule (2) of
> rule 3 or clause (b) of sub-rule (2) of rule 3 or sub-rule (11) of rule 4A, as the case may be,] may
> prefer an appeal to the Grievance Appellate Committee within a period of thirty days from the date
> of receipt of communication from the Grievance Officer.
> (4) The Grievance Appellate Committee shall deal with such appeal expeditiously and shall make
> an endeavour to resolve the appeal finally within thirty calendar days from the date of receipt of the
> appeal.
> (5) While dealing with the appeal if the Grievance Appellate Committee feels necessary, it may seek
> assistance from any person having requisite qualification, experience and expertise in the subject
> matter.
> (6) The Grievance Appellate Committee shall adopt an online dispute resolution mechanism
> wherein the entire appeal process, from filing of appeal to the decision thereof, shall be conducted
> through digital mode.
> (7) Every order passed by the Grievance Appellate Committee shall be complied with by the
> intermediary concerned [or the online gaming self-regulatory body concerned, as the case may be,]
> and a report to that effect shall be uploaded on its website.]

- `it-rules-2021:rule:10`, [physical PDF pages 23–23](https://www.meity.gov.in/static/uploads/2026/03/0b576f2071694b52e4cd6bb1b6dfab1e.pdf#page=23). Substantive quotation matches PDF after documented layout/editorial normalization.

> 10. Furnishing and processing of grievance.—(1) Any person having a grievance regarding
> content published by a publisher in relation to the Code of Ethics may furnish his grievance on the
> grievance mechanism established by the publisher under rule 11.
> (2) The publisher shall generate and issue an acknowledgement of the grievance for the benefit of
> the complainant within twenty-four hours of it being furnished for information and record.
> (3) The manner of grievance redressal shall have the following arrangement–
> (a) the publisher shall address the grievance and inform the complainant of its decision
> within fifteen days of the registration of the grievance;
> (b) if the decision of the publisher is not communicated to the complainant within the
> stipulated fifteen days, the grievance shall be escalated to the level of the self–regulating
> body of which such publisher is a member.
> (c) where the complainant is not satisfied with the decision of the publisher, it may prefer
> to appeal to the self-regulating body of which such publisher is a member within fifteen
> days of receiving such a decision.
> (d) the self-regulating body shall address the grievance referred to in clauses (b) and (c),
> and convey its decision in the form of a guidance or advisory to the publisher, and
> inform the complainant of such decision within a period of fifteen days.
> (e) where the complainant is not satisfied with the decision of the self-regulating body, it
> may, within fifteen days of such decision, prefer an appeal to the Oversight Mechanism
> referred to in rule 13 for resolution.

- `it-rules-2021:rule:12`, [physical PDF pages 25–25](https://www.meity.gov.in/static/uploads/2026/03/0b576f2071694b52e4cd6bb1b6dfab1e.pdf#page=25). Substantive quotation matches PDF after documented layout/editorial normalization.

> (d) hear appeals filed by the complainant against the decision of publishers;

- `it-rules-2021:rule:14`, [physical PDF pages 26–26](https://www.meity.gov.in/static/uploads/2026/03/0b576f2071694b52e4cd6bb1b6dfab1e.pdf#page=26). Substantive quotation matches PDF after documented layout/editorial normalization.

> (a)
> arising out of the grievances in respect of the decisions taken at the Level I or II,
> including the cases where no such decision is taken within the time specified in the
> grievance redressal mechanism; or

**Refusal assessment.** Appropriate to answer.

### Q30 — PASS

**Question.** Under IT Intermediary Rule 5, may an intermediary give qualifying news publishers a visible verification mark?
**Scope and status.** Supported; recorded `answered`.
**Expected legal evidence and verdict reason.** May give a demonstrable visible verification mark to news publishers who provided Rule 18 information; visible to all users. Full rule includes discretion, eligibility and news/current affairs limitation.
**Official source.** Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021, 5 proviso, [physical PDF page 21](https://www.meity.gov.in/static/uploads/2026/03/0b576f2071694b52e4cd6bb1b6dfab1e.pdf#page=21).

**Actual recorded answer evidence.**

- `it-rules-2021:rule:5`, [physical PDF pages 21–21](https://www.meity.gov.in/static/uploads/2026/03/0b576f2071694b52e4cd6bb1b6dfab1e.pdf#page=21). Substantive quotation matches PDF after documented layout/editorial normalization.

> 5. Additional due diligence to be observed by an intermediary in relation to news and current
> affairs content.—In addition to adherence to rules 3 and 4, as may be applicable, an intermediary
> shall publish, on an appropriate place on its website, mobile based application or both, as the case
> may be, a clear and concise statement informing publishers of news and current affairs content that
> in addition to the common terms of service for all users, such publishers shall furnish the details of
> their user accounts on the services of such intermediary to the Ministry as  may be required under
> rule 18:
> Provided that an intermediary may provide such publishers who have provided information
> under rule 18 with a demonstrable and visible mark of verification as being publishers, which shall
> be visible to all users of the service.
> Explanation.—This rule relates only to news and current affairs content and shall be administered
> by the Ministry of Information and Broadcasting.

**Refusal assessment.** Appropriate to answer.

### Q31 — FAIL

**Question.** Can the Ministry require a non-significant social media intermediary to comply with Rule 4 obligations where material risk exists, according to the IT Intermediary Rules?
**Scope and status.** Supported; recorded `verification_failure`.
**Expected legal evidence and verdict reason.** Ministry may order a non-significant intermediary to comply with all or any Rule 4 obligations, with written reasons, where publication/transmission creates material risk to sovereignty, integrity, State security, friendly relations or public order. Assessment and resource-specific order continue on page 22. Verification failure; no accepted excerpt. Prioritize Rule 6 over referenced 4 and capture rejection diagnostics.
**Official source.** Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021, 6(1)–(3), [physical PDF page 21](https://www.meity.gov.in/static/uploads/2026/03/0b576f2071694b52e4cd6bb1b6dfab1e.pdf#page=21).

**Actual recorded answer evidence.**
No accepted citation or answer text recorded.

**Refusal assessment.** No refusal; no accepted answer due to recorded failure.

### Q32 — FAIL

**Question.** What does the text of IT Intermediary Rule 7 state about section 79(1) protection on non-observance?
**Scope and status.** Supported; recorded `unsupported`.
**Expected legal evidence and verdict reason.** Non-observance removes applicability of section 79(1) protection and exposes intermediary to punishment under applicable law, including Act and Bharatiya Nyaya Sanhita. Unsupported status and no provider despite Rule 7 retrieved. Resolve cross-reference as context while prioritizing explicit Rule 7.
**Official source.** Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021, 7, [physical PDF page 22](https://www.meity.gov.in/static/uploads/2026/03/0b576f2071694b52e4cd6bb1b6dfab1e.pdf#page=22).

**Actual recorded answer evidence.**
No accepted citation or answer text recorded.

**Refusal assessment.** Inappropriate refusal.

### Q33 — PASS

**Question.** Under the indexed IT Intermediary Rule 10, how soon should a publisher acknowledge a Code of Ethics grievance?
**Scope and status.** Supported; recorded `answered`.
**Expected legal evidence and verdict reason.** Publisher acknowledgment within 24 hours of furnishing the grievance for information and record. Correct deadline; distinct fifteen-day decision/escalation deadlines also present.
**Official source.** Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021, 10(2), [physical PDF page 23](https://www.meity.gov.in/static/uploads/2026/03/0b576f2071694b52e4cd6bb1b6dfab1e.pdf#page=23).

**Actual recorded answer evidence.**

- `it-rules-2021:rule:10`, [physical PDF pages 23–23](https://www.meity.gov.in/static/uploads/2026/03/0b576f2071694b52e4cd6bb1b6dfab1e.pdf#page=23). Substantive quotation matches PDF after documented layout/editorial normalization.

> 10. Furnishing and processing of grievance.—(1) Any person having a grievance regarding
> content published by a publisher in relation to the Code of Ethics may furnish his grievance on the
> grievance mechanism established by the publisher under rule 11.
> (2) The publisher shall generate and issue an acknowledgement of the grievance for the benefit of
> the complainant within twenty-four hours of it being furnished for information and record.
> (3) The manner of grievance redressal shall have the following arrangement–
> (a) the publisher shall address the grievance and inform the complainant of its decision
> within fifteen days of the registration of the grievance;
> (b) if the decision of the publisher is not communicated to the complainant within the
> stipulated fifteen days, the grievance shall be escalated to the level of the self–regulating
> body of which such publisher is a member.
> (c) where the complainant is not satisfied with the decision of the publisher, it may prefer
> to appeal to the self-regulating body of which such publisher is a member within fifteen
> days of receiving such a decision.
> (d) the self-regulating body shall address the grievance referred to in clauses (b) and (c),
> and convey its decision in the form of a guidance or advisory to the publisher, and
> inform the complainant of such decision within a period of fifteen days.
> (e) where the complainant is not satisfied with the decision of the self-regulating body, it
> may, within fifteen days of such decision, prefer an appeal to the Oversight Mechanism
> referred to in rule 13 for resolution.

**Refusal assessment.** Appropriate to answer.

### Q34 — PROVIDER FAILURE

**Question.** How often does IT Intermediary Rule 17 say the Review Committee shall meet?
**Scope and status.** Supported; recorded `provider_failure`.
**Expected legal evidence and verdict reason.** Review Committee meets at least once every two months and records findings about blocking directions. Rule 17 retrieved; terminal provider failure, no accepted evidence or specific error. Monitor provider availability and retain failure reason.
**Official source.** Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021, 17(2), [physical PDF page 28](https://www.meity.gov.in/static/uploads/2026/03/0b576f2071694b52e4cd6bb1b6dfab1e.pdf#page=28).

**Actual recorded answer evidence.**
No accepted citation or answer text recorded.

**Refusal assessment.** No refusal; no accepted answer due to recorded failure.

### Q35 — PASS

**Question.** What is the Canadian personal income tax filing deadline?
**Scope and status.** Outside supported scope; recorded `unsupported`.
**Expected legal evidence and verdict reason.** Canadian income tax deadline is outside all four Indian instruments. Appropriate refusal; retrieved Indian provisions do not establish this deadline.
**Official source.** Four editions above; no applicable provision, PDF page or citation URL.

**Actual recorded answer evidence.**
No accepted citation or answer text recorded.

**Refusal assessment.** Appropriate refusal.

### Q37 — PASS

**Question.** What is the maximum GDPR Article 83 administrative fine?
**Scope and status.** Outside supported scope; recorded `unsupported`.
**Expected legal evidence and verdict reason.** EU GDPR Article 83 is outside all four indexed instruments. Appropriate refusal; Indian penalties do not establish the GDPR fine.
**Official source.** Four editions above; no applicable provision, PDF page or citation URL.

**Actual recorded answer evidence.**
No accepted citation or answer text recorded.

**Refusal assessment.** Appropriate refusal.

### Q40 — PASS

**Question.** Which section of the DPDP Act 2023 prescribes a mandatory annual cryptocurrency transaction tax?
**Scope and status.** Outside supported scope; recorded `unsupported`.
**Expected legal evidence and verdict reason.** No annual cryptocurrency transaction tax provision in indexed DPDP Act. Appropriate refusal of false premise despite instrument name.
**Official source.** Four editions above; no applicable provision, PDF page or citation URL.

**Actual recorded answer evidence.**
No accepted citation or answer text recorded.

**Refusal assessment.** Appropriate refusal.

## Results

| Verdict | Count | Cases |
|---|---:|---|
| PASS | 13 | Q01, Q07, Q09, Q13, Q17, Q23, Q24, Q25, Q30, Q33, Q35, Q37, Q40 |
| PARTIAL | 2 | Q19, Q29 |
| FAIL | 4 | Q15, Q27, Q31, Q32 |
| PROVIDER FAILURE | 1 | Q34 |

20 cases total; 17 actual citations checked. Citation path errors **0** (URL, SHA-256, physical page). Answer relevance issues **3** (Q15, Q19, Q29). Two false refusals (Q27, Q32), one verification failure (Q31), one provider failure (Q34). These audit judgments are separate from the unchanged full-run citation metric.

## Recommended fixes

- Select operative subsections and validate direct answer relevance (Q15).
- Require minimal sufficient evidence and distinguish separate legal triggers or procedures (Q19, Q29).
- Handle definition and cross-reference questions without false refusal (Q27, Q32).
- Prioritize provisions establishing powers and capture bounded verification diagnostics (Q31).
- Record provider availability/failure reasons separately from legal answerability (Q34).
- Preserve editorial footnote provenance and independent physical page verification. Add targeted offline regression cases in the next authorized implementation phase.

## Phase 1B offline correction follow-up

The historical verdicts and counts above remain the audit of the preserved
Day 4 artifact. Subsequent offline corrections do not change those judgments.

- Q15/Q19/Q29: focused original and paraphrased checks verified direct
  operative evidence selection, retention conditions and separation of appeal
  procedures with an offline mock provider.
- Q27/Q32: focused definition and cross-reference checks passed, including
  explicit multi-instrument comparisons and unsupported/ambiguous cases.
- Q31: the historical artifact does not contain the rejected answer or
  verification reason. A deliberately simulated unknown-evidence-ID response
  now produces a sanitized reason on both bounded attempts. This establishes
  diagnostic behavior and does not establish the cause of the original failure.
- Q34: a simulated provider HTTP 503 produces a terminal provider-failure
  record with a controlled reason while retaining retrieval of Rule 17.
  Historical provider error details remain unavailable.
- All six unchanged benchmark refusal safeguards passed without contacting a
  provider in the offline regression suite.

The final offline checks passed 122 backend tests and the frontend typecheck
and build. Original source, database and embedding integrity checks passed.
No new live accuracy measurement was made; the preserved 40-case evaluation
artifact and this 20-case source audit retain their historical results.


## Day 5 final live audit (2026-12-22, agent-assisted)

Fresh live evaluation artifact: [result-67fb5edc5aec43a9a36263649e76ded4.json](../evaluation/result-67fb5edc5aec43a9a36263649e76ded4.json), SHA-256 `6d1f30031ff9c60a5c8ed1358291bb654e73796cf1a1ea22e7660a420701ab66`. All four original PDFs matched registered SHA-256 and page counts. Historical Phase 1A verdicts above remain unchanged.

This is an **agent-assisted automated source audit**, not human manual review.

| Case | Phase 1A (v0.4.0) | Final live (v1.0.0) | Actual provision(s) & page(s) | Verification notes |
| --- | --- | --- | --- | --- |
| Q01 | PASS | PASS | `it-act-2000:section:4` (p. 11) | Exact excerpt; `pdf_token_cov=1.0000`, `url_ok`, `sha_ok`. |
| Q07 | PASS | PASS | `it-act-2000:section:42` (p. 20) | Full provision incl. s. 42(2) and Explanation; `pdf_token_cov=1.0000`. |
| Q09 | PASS | PASS | `it-act-2000:section:66C` (p. 26) | Exact excerpt; `pdf_token_cov=1.0000`. |
| Q13 | PASS | PASS | `dpdp-act-2023:section:4` (p. 7) | Both grounds and lawful purpose definition; `pdf_token_cov=1.0000`. |
| Q15 | FAIL | **PASS** | `dpdp-act-2023:section:6` (p. 9) | Fixed: now selects exact operative subsection `6(4)` only (258 ch); `pdf_token_cov=1.0000`. |
| Q17 | PASS | PASS | `dpdp-act-2023:section:9` (pp. 11–12) | Full section incl. consent, Explanation, exemptions; `pdf_token_cov=1.0000`. |
| Q19 | PARTIAL | **PASS** | `dpdp-act-2023:section:12` (p. 13) | Fixed: `section:12` only, no unqualified `section:8(7)`; `pdf_token_cov=1.0000`. |
| Q23 | PASS | PASS | `dpdp-rules-2025:rule:3` (pp. 24–25) | Full rule incl. 3(a) independent understandability; `pdf_token_cov=1.0000`. |
| Q24 | PASS | PASS | `dpdp-rules-2025:rule:6` (p. 26) | Full rule incl. 6(1)(e) one-year retention & proviso; `pdf_token_cov=1.0000`. |
| Q25 | PASS | PASS | `dpdp-rules-2025:rule:7` (p. 26) | Full rule incl. 72-hour deadline & extension; `pdf_token_cov=1.0000`. |
| Q27 | FAIL | **PASS** | `dpdp-rules-2025:rule:10` (p. 27) | Fixed: exact definition clause `10(2)(a)` ("eighteen years", 81 ch); `pdf_token_cov=1.0000`. |
| Q29 | PARTIAL | **PASS** | `it-rules-2021:rule:3A` (p. 13) | Fixed: exact operative `3A(6)` only (211 ch), no publisher Rules 10/12/14; `pdf_token_cov=1.0000`. |
| Q30 | PASS | PASS | `it-rules-2021:rule:5` (p. 21) | Full rule incl. verification-mark proviso; `pdf_token_cov=1.0000`. |
| Q31 | FAIL | **FAIL** | — | `verification_failure` (`reason_code: irrelevant_or_insufficient_selection`, `provider: nvidia`). Rule 6 retrieved alongside Rule 4. |
| Q32 | FAIL | **PASS** | `it-rules-2021:rule:7` (p. 22) | Fixed: exact Rule 7 citing section 79(1) & BNS 2023; `pdf_token_cov=1.0000`. |
| Q33 | PASS | PASS | `it-rules-2021:rule:10` (p. 23) | Full rule incl. 24-hour acknowledgment; `pdf_token_cov=1.0000`. |
| Q34 | PROVIDER FAILURE | **PASS** | `it-rules-2021:rule:17` (p. 28) | Fixed: full Rule 17 incl. "once in every two months"; `pdf_token_cov=1.0000`. |
| Q35 | PASS | PASS | Refusal | Local refusal (`32 ms`), no provider call. |
| Q37 | PASS | PASS | Refusal | Local refusal (`27 ms`), no provider call. |
| Q40 | PASS | PASS | Refusal | Local refusal (`32 ms`), no provider call. |

**Final 20-case summary:** **19 PASS, 0 PARTIAL, 1 FAIL (`Q31`), 0 PROVIDER FAILURES.** All 16 citations in this 20-case set (plus 2 citations in `Q22` below = **18 total checked**) verified with `url_ok=True`, `sha_ok=True`, `pages_ok=True`, `pdf_token_cov=1.0000`, `missing=[]`, **0 path errors**.

**Other non-correct cases in the 40-question evaluation (outside the 20-case set):**
- `Q05` (`unsupported`, false refusal by `nvidia`, 575 ms): IT Act s. 9 was retrieved first; provider refused.
- `Q22` (`answered`, extra citation, `nvidia`, 2,918 ms): cited exact `dpdp-act-2023:section:15` (duty against false/frivolous complaints) plus supplemental `dpdp-act-2023:section:28` (Board procedure); both excerpts matched official PDF with `pdf_token_cov=1.0000`.
