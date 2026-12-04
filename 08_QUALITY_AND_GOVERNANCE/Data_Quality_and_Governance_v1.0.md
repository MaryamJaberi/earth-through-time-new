# Data Quality, Research Integrity & Cultural Governance Charter (v1.0)
**Document ID:** `DOC-06` | **Phase:** Phase 0 (`T0.3`) | **Status:** Binding Project Standard

---

## 1. Ten Non-Negotiable Research Governance Principles

Every database constraint, API permission, research workflow, and UI component must strictly enforce these ten principles:

1. **Mandatory Provenance:** No narrative may reach `Published` status without verifiable source documentation or an explicit textual/documentation status explaining its evidentiary state.
2. **Separation of Reconstructions:** Scholarly reconstructions (`Reconstructed`) are strictly separated from primary/original texts and clearly labeled in both the database and user interface.
3. **Chronological Rigor:** Estimated origin dates and historical recording/attestation dates are never conflated; uncertain dates use ranges and confidence levels rather than fabricated single years.
4. **No Automatic Kinship Inference:** Narrative or textual similarity never automatically implies common historical origin; historical relationships are always modeled as evidence-based hypotheses.
5. **Respect for Living Sacred Traditions:** Sacred narratives are never labeled in a derogatory or reductive way; each community's own belief status is recorded independently of comparative analysis.
6. **Preservation of Divergent Variants:** Conflicting or diverse cultural versions of a narrative are never flattened, merged, or judged "right vs. wrong"; every variant retains independent status with explicit divergence notes.
7. **Linguistic & Native Fidelity:** Native titles, original-language texts, scripts, and indigenous community names are preserved alongside English canonical metadata.
8. **Dissent & Counter-Evidence:** Contradictory sources, scholarly disagreements, and counter-arguments (`contradicting_evidence`) are first-class citizens in the database.
9. **Copyright & Heritage Rights:** Multi-layer copyright and living community heritage rights (`Community Consent`, `Restricted Access`, `Attribution`) are strictly respected before publication.
10. **Transparent Uncertainty:** Uncertain, disputed, or incomplete data is published openly with explicit confidence ratings rather than hidden or fabricated.

---

## 2. Evidence Grading System (`evidence_grade`)

Grades measure the **quality and verifiability of documentary evidence**, *never* the literal/historical truth of supernatural events inside a story.

| Grade | Label | Definition |
| :---: | :--- | :--- |
| **`A`** | **Strong Primary Documentation** | Verified primary historical text (tablet, papyrus, inscription, critical manuscript) or rigorous scholarly/ethnographic oral recording with complete provenance. |
| **`B`** | **Good Secondary Documentation** | Corroborated by multiple independent, peer-reviewed academic or authoritative historical secondary sources. |
| **`C`** | **Limited Documentation** | Supported by a single secondary source, incomplete historical metadata, or unverified transcription. |
| **`D`** | **Reported Only** | Narrative reported or attested indirectly, without sufficient primary textual or archival evidence currently accessible. |
| **`U`** | **Unknown / Unassessed** | Insufficient information currently available to evaluate evidentiary standing. |

---

## 3. Four Independent Confidence Dimensions (`confidence_level`)

A narrative may come from an impeccable primary manuscript (`Source Confidence = HIGH`) while its original date of creation remains unknown (`Chronological Confidence = LOW`). Therefore, four scores are stored **independently** on a standardized scale (`HIGH`, `MEDIUM`, `LOW`, `UNCERTAIN`, `DISPUTED`):

1. **`source_confidence`** — How reliable, authentic, and well-attributed is the documentary source?
2. **`cultural_attribution_confidence`** — How solidly attested is the assignment of this variant to a specific culture/community?
3. **`chronological_confidence`** — How reliable are the estimated origin and attestation date ranges?
4. **`relationship_confidence`** — How strong is the evidentiary support for a proposed comparative/historical link between narratives?

---

## 4. Textual Completeness & Missing Narrative Classification (`text_completeness_status`)

| Status Code | Definition | Display & Governance Rule |
| :--- | :--- | :--- |
| `COMPLETE_TEXT` | Full text of the variant is extant and available (subject to copyright/access rules). | Eligible for full-text display if license & consent permit. |
| `PARTIAL_TEXT` | Only fragments, damaged tablets, or excerpts survive. | Must display lacuna/fragment notes. |
| `SUMMARY_ONLY` | Full text is restricted, copyrighted, or unavailable; only a documented summary is stored. | Link to external source/repository when available. |
| `REFERENCED` | Narrative is only mentioned or alluded to inside another extant text. | Must cite the referencing document (`page/folio`). |
| `LOST_NARRATIVE` | Historical existence of the narrative is documented, but the text itself is lost. | Preserved explicitly to prevent historical blind spots. |
| `RECONSTRUCTED` | Scholarly synthesis reconstructed from multiple indirect sources or fragments. | **Hard UI/API Rule:** Always displays a prominent banner distinguishing it from primary text. |

---

## 5. Nine-State Record Review Workflow (`record_status`)

Every state transition is logged permanently in `audit_change_logs` with `changed_by_user_id`, `changed_at`, and `change_reason`:

```
Draft ──▶ Extracted ──▶ Source Verified ──▶ Metadata Reviewed ──▶ Scholarly Reviewed ──▶ Published
                                                                                             │
                                                        ┌────────────────────────────────────┼────────────────────────────────────┐
                                                        ▼                                    ▼                                    ▼
                                                    Disputed                            Superseded                           Withdrawn
```

- **AI-Assisted Draft Rule:** Any AI-extracted record enters strictly as `Draft` with `ai_assisted = TRUE` and cannot advance to `Source Verified` or `Published` without verified human scholarly review.

---

## 6. Multi-Layer Copyright & Indigenous Cultural Rights Framework

### 6.1 Separate Copyright Audit Layers
Ancient origin of a myth **does not** make modern editions public domain. Every `Source` and `Media Asset` audits four layers separately:
1. **Original Text** (Public Domain vs. Living Oral Heritage)
2. **Modern Translation / Critical Edition** (Translator/Publisher Copyright)
3. **Manuscript Photography / Scans** (Museum/Library Imaging Rights)
4. **Oral Audio / Video Field Recordings** (Performer, Community, Collector & Archive Rights)

### 6.2 Cultural Rights & Community Sovereignty Controls
Every variant, source, and media record supports:
- **`access_level`:** `PUBLIC`, `RESTRICTED_METADATA_ONLY`, `REGISTERED_SCHOLARS`, `COMMUNITY_ONLY`, `EMBARGOED`.
- **`community_consent_status`:** `NOT_APPLICABLE`, `OBTAINED`, `PENDING`, `DECLINED`, `CONDITIONAL`.
- **`sacred_sensitive_flag` & `cultural_warning_note`:** Triggers respectful pre-viewing notices or hides restricted sacred texts/audio while retaining catalog metadata if permitted.
- **`attribution_requirements` & `cultural_ownership_notes`:** Mandatory display of community custodianship and storyteller/collector credit.
- **`access_review_requests` Workflow:** Dedicated database table and public/community submission path allowing heritage communities to request metadata corrections, access restrictions, or withdrawal (`Withdrawn`).
