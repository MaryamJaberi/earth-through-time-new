# Research Protocol & AI-Assisted Curation SOP (v1.0)
**Document ID:** `DOC-05` | **Phase:** Phase 3 (`T3.1–T3.2`) | **Status:** Operational Baseline (Solo / Micro-Team + AI)

---

## 1. Six Mandatory Scholarly Standards

### 1.1 Narrative Extraction Standard
- Never collapse multiple cultural versions into one flat story. Always identify:
  1. **Narrative Family (`NAR-`)**: Shared analytical umbrella (e.g., *Flood Narratives*).
  2. **Story Variant (`VAR-`)**: Specific cultural, historical, linguistic, or local version.
  3. **Source Record (`SRC-`)**: Exact manuscript, tablet, ethnographic recording, or scholarly edition attesting the variant.
- Record `text_completeness` honestly (`COMPLETE_TEXT`, `PARTIAL_TEXT`, `SUMMARY_ONLY`, `REFERENCED`, `LOST_NARRATIVE`, `RECONSTRUCTED`). Never fill lacunae silently.

### 1.2 Neutral Documented Summary Standard (`summary_en`)
- Summaries must be written in neutral, descriptive academic English (120–300 words).
- Describe plot events, actors, and ending without mocking, romanticizing, or imposing external theological value judgments.
- For living sacred narratives (`BEL-01`, `BEL-02`), explicitly respect the tradition's framing while keeping analytical tags in separate taxonomy fields.

### 1.3 Source Provenance & Citation Standard
- Every `variant_sources` link MUST specify exact location (`page_folio_section`: e.g., `"Tablet XI, lines 1–205"`, `"Book I, ch. 7.2"`, `"p. 142–146"`, or audio timestamp `"00:04:12–00:18:45"`).
- Follow the 6-Tier Priority Hierarchy: Primary Texts/Manuscripts (Tier 1) → Archaeological/Epigraphic (Tier 2) → Oral/Ethnographic Archives (Tier 3) → Historical Folklore Collections (Tier 4) → Peer-Reviewed Scholarship (Tier 5) → Secondary Encyclopedias (Tier 6).

### 1.4 Multilingual & Translation Standard
- Preserve `local_title` and `original_full_text` in their native script (`UTF-8` with ISO 15924 script code) plus scholarly transliteration where helpful.
- Record every translation separately in `variant_translations` with translator identity, year, and **independent copyright status**.

### 1.5 Six-Layer Chronological Dating Standard
- Never enter a fabricated single year when history is uncertain; always use integer ranges (`INT4RANGE`, negative = BCE, positive = CE).
- Strictly separate:
  1. `historical_period_label` + `periodo_uri`
  2. `estimated_origin_range` (hypothetical oral/cultural emergence)
  3. `earliest_written_range` (oldest known text)
  4. `earliest_oral_doc_range` (oldest ethnographic recording)
  5. `manuscript_date_range` (physical age of surviving witness)
  6. `publication_year` (modern print/digital edition)
- Assign `chronological_confidence` independently of `source_confidence`.

### 1.6 Deduplication vs. Variant Differentiation Guideline
- **Duplicate (Merge):** Two records citing the exact same text/witness from the same edition/performance with no narrative difference.
- **Distinct Variant (Keep Separate):** Two records differing in community, time period, language/dialect, storyteller, or any of the **6 Divergence Axes** (`DIV-01` Characters, `DIV-02` Event Sequence, `DIV-03` Ending, `DIV-04` Moral Message, `DIV-05` Gender/Power Roles, `DIV-06` Religious/Cultural Elements). Log concrete differences in `variant_divergences`.

---

## 2. AI-Assisted Extraction & Anti-Hallucination Protocol (Solo / Micro-Team + AI)

When using LLMs/AI assistants to accelerate curation, **five hard rules** apply:
1. **Source-First Grounding:** AI may only extract/summarize from a verified source text, manuscript edition, or scholarly PDF explicitly provided from `Global Source Registry` — **never** from ungrounded parametric memory alone.
2. **Mandatory `DRAFT` Quarantine:** Every AI-generated record MUST enter the database with `ai_assisted = TRUE` and `research_status = 'DRAFT'`.
3. **Database-Enforced Human Verification:** The PostgreSQL trigger `trg_enforce_variant_publication_governance` automatically **blocks** any `ai_assisted = TRUE` record from entering `PUBLISHED` until a human curator verifies citations and sets `verified_by_researcher_id`.
4. **Zero Fabricated Citations or Dates:** Human verification checks every `page_folio_section`, `ATU`/`Thompson`/`Berezkin` code, date range, and native-language spelling against the source before advancing to `SOURCE_VERIFIED`.
5. **Counter-Evidence Check:** For every comparative hypothesis (`CON-`), the reviewer must actively document at least one alternative explanation or `contradicting_evidence` note before approval.
