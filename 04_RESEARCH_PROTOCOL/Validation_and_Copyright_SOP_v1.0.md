# Validation, Peer Review, Copyright & Community Rights SOP (v1.0)
**Document ID:** `DOC-05B` | **Phase:** Phase 3 (`T3.2`) | **Status:** Binding Operational Checklist

---

## 1. Record Promotion Checklist (`DRAFT` → `PUBLISHED`)

Every story variant (`VAR-`), narrative family (`NAR-`), and comparative hypothesis (`CON-`) moves strictly through gated checkpoints:

| Transition | Mandatory Verification Checklist | Enforced By |
| :--- | :--- | :--- |
| **`DRAFT` → `EXTRACTED`** | Mandatory core fields populated (`canonical_title_en`, `summary_en`, `text_completeness`, `genre_codes`, `narrative_family_id`); passes `narrative_record.schema.json`. | JSON Schema + FastAPI |
| **`EXTRACTED` → `SOURCE_VERIFIED`** | Every citation verified against an actual `SRC-` record with exact `page_folio_section` (or explicit `documentation_status_note` for `LOST_NARRATIVE` / `REFERENCED`); **zero AI-hallucinated editions, years, or shelfmarks**; `verified_by_researcher_id` assigned. | Human Curator (`Source Verification`) |
| **`SOURCE_VERIFIED` → `METADATA_REVIEWED`** | Genres (L1–L4), Themes, Motifs (`Thompson`/`Berezkin`), Events (`EVT`/`Propp`), 3-level Cultural Hierarchy, Belief Status (`BEL-01..08`), 6-layer Temporal Ranges, and 4 independent Confidence Scores verified. | Curator / Metadata Editor |
| **`METADATA_REVIEWED` → `SCHOLARLY_REVIEWED`** | Comparative hypotheses checked for `contradicting_evidence` and `is_similarity_only_flag`; variant divergences logged non-judgmentally across `DIV-01..06`; 4-layer copyright and indigenous consent audited. | Lead Scholar / Domain Reviewer |
| **`SCHOLARLY_REVIEWED` → `PUBLISHED`** | Database trigger `trg_enforce_variant_publication_governance` passes; `access_level` and `sacred_sensitive_flag` verified so restricted texts/audio are never exposed publicly; `audit_change_logs` entry written. | PostgreSQL Trigger + Lead Approver |

---

## 2. Evidence Grade (`A`–`U`) Assignment Rubric

- **Grade `A`:** Directly verified against Tier-1 (primary tablet, manuscript, inscription, canonical text) or Tier-3 (documented fieldwork recording with named storyteller, date, community, and collector).
- **Grade `B`:** Confirmed across ≥2 independent Tier-4 or Tier-5 peer-reviewed academic/historical folklore collections.
- **Grade `C`:** Single secondary source, indirect classical citation (e.g., lost author quoted by later historian), or incomplete provenance.
- **Grade `D`:** Reported existence without directly verifiable text/edition currently inspected.
- **Grade `U`:** Initial intake placeholder prior to assessment (not eligible for `SCHOLARLY_REVIEWED`).

---

## 3. Four-Layer Copyright Decision Matrix

Before storing `original_full_text`, `translated_full_text`, or `media_assets`:

| Asset Layer | Allowed Public Display | Restricted Action if In-Copyright |
| :--- | :--- | :--- |
| **1. Original Ancient Text** | Public Domain (`PUBLIC`) unless living sacred/indigenous restriction applies. | If living oral heritage without consent → `RESTRICTED_METADATA_ONLY`. |
| **2. Modern Translation** | Only if translator copyright expired (e.g., pre-1929/PD) or open license (`CC-BY`/`CC0`). | Store ONLY neutral original `summary_en` + bibliographic citation to copyrighted edition; set `translation_copyright = 'IN_COPYRIGHT_SUMMARY_ONLY'`. |
| **3. Manuscript Images/Scans** | Only under open museum license (e.g., CC0 / CC-BY British Museum, BnF Gallica, Metropolitan Museum). | Link externally via `digital_url` without mirroring restricted scans. |
| **4. Oral Audio/Video Recordings** | Requires explicit `community_consent = 'OBTAINED'` + archive permission + performer credit. | Keep in private S3/R2 bucket with `access_level = 'COMMUNITY_ONLY'` or `'REGISTERED_SCHOLARS'`. |

---

## 4. Indigenous & Living Sacred Heritage Protocol

1. **Sacred Belief Respect:** Never classify living scripture or ceremonial law solely under `Fairy Tale` or `Folktale` without recording `BEL-01` or `BEL-02`.
2. **Pre-Viewing Cultural Notices:** Any record with `sacred_sensitive_flag = TRUE` must display `cultural_warning_note` and `attribution_requirements` in UI and API responses.
3. **Rapid Takedown / Access Review SLA:** Requests logged in `access_review_requests` (`WITHDRAW_RECORD`, `RESTRICT_ACCESS`, `CORRECT_METADATA`) must immediately shift sensitive content to `RESTRICTED_METADATA_ONLY` while under review, preserving transparency in `audit_change_logs`.

---

## 5. Solo / Micro-Team + AI Daily Anti-Hallucination Checklist

Before clicking "Verify" on any AI-assisted draft (`ai_assisted = TRUE`):
- [ ] Does the cited book, tablet, manuscript shelfmark, or URL genuinely exist?
- [ ] Is the `page_folio_section` checked directly against the real text/edition?
- [ ] Are external IDs (`ATU`, `Thompson`, `Berezkin`, `Wikidata`, `PeriodO`) confirmed rather than guessed?
- [ ] Are `estimated_origin_range` and `earliest_written_range` cleanly separated without invented single years?
- [ ] Is a genuine counter-argument written in `contradicting_evidence` for every comparative link?
