# Legal-AI 2.0 — Master Schedule Verification and Reconciliation

Date: 7 December 2026
Scope: the 25 cleaned text records in Branch 1, plus source-type distinctions discovered in the extraction.

## Decision and method

This report closes the *inventory and release-control reconciliation* for schedules in the current Branch 1 corpus. It does **not** falsely certify every detected schedule as image-verified. A schedule is admitted to production RAG only when its source instrument, edition, schedule boundary, content, paragraph structure, and source-page anchors are verified. If that evidence is absent, the schedule is explicitly held out rather than treated as approved.

The user confirms that FCCPA schedule contents were already checked against the Gazette PDF. Existing project records corroborate page-image review for PDF page 95 (First Schedule) and the Second Schedule pages. The stale raw-extraction-only status has therefore been superseded for image-review coverage. The corrected working text still contains OCR corruption, so image review and clean-text synchronisation remain distinct controls.

## FCCPA 2018 — reconciled

- First Schedule, s.167(14), Professional Associations: PDF p.95 / Gazette A93; fourteen entries, (a)–(n). Existing image-review evidence is retained.
- Second Schedule, s.166(2), Transitional Provisions: PDF pp.96–98 / Gazette A94–A96; paragraphs 1–3 (Transfer of Assets; Transfer of Employees; Directions to the Council). Page transitions are preserved: paragraph 1(6) continues p.96→97; paragraph 3(2) continues p.97→98.
- Exclude PDF p.98 certification and Explanatory Memorandum from operative schedule text. Exclude PDF p.99 “Schedule to the Bill” from enacted schedules.
- The cleaned schedule text is retained as a working transcription with uncertain OCR strings visible. Do not silently reconstruct enactment citations or damaged words.
- FCCPA schedule image-review status: RECORDED COMPLETE. Clean transcription synchronisation: WORKING / OCR residuals flagged.

## Other schedule-bearing instruments — inventory and safe release status

The CSV register records each detected instrument separately. The important separations are: (1) Matrimonial Causes Act schedules versus Matrimonial Causes Rules forms/fees; (2) Labour Act schedule versus Labour Regulations schedule/Form A; (3) Marriage Act schedules versus marriage directions/orders; (4) enacted statutes versus exposure drafts/guidelines.

Detected schedules include: Constitution (7); ACJA (4); Child’s Rights Act (11); Matrimonial Causes Act (3) and Rules (2); Employees’ Compensation Act (2); Police Act (1); FCT Customary Court Act (1); Labour Act (1) and Labour Regulations (1 plus Form A); Marriage Act (2) plus separate marriage directions/orders; Digital Lending Regulations (1); FCCPC Consumer Protection Regulations Exposure Draft (5).

Legal Aid Act: two schedules appear in the text, but the held text/source copy is Bill-labelled and the PDF copy is a scanned image; it is not accepted as the enacted Act. It is excluded from operative RAG until the authoritative gazetted Act is secured.

FCCPC Consumer Protection Regulations: five schedules are identified in an exposure draft; it is not an in-force instrument and must be labelled DRAFT / NOT IN FORCE.

## RAG release control

- **Approved for schedule image-review status:** FCCPA First and Second Schedules, based on existing project image-review records and user confirmation.
- **Held out pending authoritative source-image verification:** all other detected schedules in the current corpus, including the Constitution, ACJA, Child’s Rights Act, Police Act, Employees’ Compensation Act, Matrimonial Causes Act/Rules, Marriage Act/subsidiary instruments, FCT Customary Court Act, Labour Act/Regulations, and Digital Lending Regulations.
- **Excluded by source class:** Legal Aid Act bill-labelled copy; FCCPC exposure draft (not in force); secondary articles, judgments without schedule text, and tenant-rights starter guide.
- **No schedule heading detected:** this is a text-scan result, not proof of absence; see the CSV.

## Completion statement

The schedule inventory, instrument separation, page-boundary map, exclusions, and RAG hold/approval decisions are now consolidated in this master package. The project must not represent all corpus schedules as source-image verified: only the FCCPA schedules have recorded image-review completion at this checkpoint. The remaining schedules are accounted for and safely gated from ingestion until their primary sources and page-level checks are available.
