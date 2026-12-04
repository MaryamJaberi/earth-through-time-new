# Global Narrative Atlas — Release Notes `v1.0.0`

**Release Date:** 2026-12-04  
**Release Tag:** `v1.0.0`  
**Core Taxonomy & Schema Freeze:** `v1.1.0` (44 PostgreSQL + PostGIS + `pgvector` tables, 405 documented fields)  
**Gate 9 Status:** ✅ **GO-LIVE APPROVED** (See [`08_QUALITY_AND_GOVERNANCE/Release_v1.0_Governance_and_Security_Audit.md`](08_QUALITY_AND_GOVERNANCE/Release_v1.0_Governance_and_Security_Audit.md))

---

## 1. Highlights of Release `v1.0.0`

The **Global Atlas of Myths, Legends & Traditional Narratives** (`v1.0.0`) delivers an academically rigorous, multilingual, anti-bias global research platform and open-data corpus across all **8 core subsystems** and **12 global cultural regions**:

### Balanced Global Wave-1 Corpus (Phase 8 Anti-Bias Expansion)
- **76 Verified Story Variants** across **6 Global Narrative Families**, **55 Cultural Communities**, and **55 ISO 639-3 Languages** (100% native-title fidelity).
- **Anti-Bias Geographic Equilibrium:** Every single one of the **12 global regions** contains between **5 and 11 verified variants**; combined Middle East (`REG-01`) + Europe (`REG-03`) concentration was reduced from **47.6%** (Pilot) down to **26.32%**.
- **61 Authoritative Sources** across all **6 Priority Tiers** (including **22 Oral Ethnographic Archives**) with complete **4-layer copyright metadata**.
- **All 10 Religious Traditions** (`REL-01`–`REL-10`), **all 8 Belief Statuses** (`BEL-01`–`BEL-08`), and **all 6 Text Completeness States** (`COMPLETE_TEXT`, `PARTIAL_TEXT`, `SUMMARY_ONLY`, `REFERENCED`, `LOST_NARRATIVE`, `RECONSTRUCTED`).
- **44 Characters & Deities**, **18 Cross-Indexed Motifs** (Thompson / Berezkin / ATU), **17 Mapped Cultural/Sacred Locations**, **7 Multi-Axis Divergences** (including v1.1 `DIV-07` oral performance context), and **11 Comparative Hypotheses** — **100% carrying explicit contradicting evidence**.

### All 8 Subsystems Live & Verified (Phases 5–7)
1. **Subsystem 01 — Narrative Archive & Multi-Dimensional Search:** Faceted filtering across all 8 benchmark queries (PDF p. 17) + TF-IDF/char-ngram Cosine Semantic Vector Search (`pgvector` ready in PostgreSQL).
2. **Subsystem 02 & 08.1 — Interactive World Narrative Map:** Offline continental SVG map with golden-angle point de-overlap, non-modern cultural attribution, precision/grade/family color modes, and GeoJSON export.
3. **Subsystem 03 — Mythology & Religion Encyclopedia:** 10 global religious branches with independent community belief-status breakdowns.
4. **Subsystem 04 — Character & Creature Encyclopedia:** 44 searchable archetypes across 7 categories with native scripts.
5. **Subsystem 05 — Motif & Narrative Index:** 18 global motifs cross-linked to Thompson/Berezkin/ATU, plus 31 Propp functions and 20 narrative event types.
6. **Subsystem 06 — Source & Research Library:** 61 sources filterable by 6 priority tiers with 4-layer copyright & repository/shelfmark provenance.
7. **Subsystem 07 — Comparative Analysis Explorer:** Side-by-side multi-variant comparison, shared motif intersection, 7-axis divergence logs, and counter-evidenced scholarly hypotheses.
8. **Subsystem 08.2 & 08.3 — Force-Directed Myth/Motif Graph & Dual Historical Timeline:** Interactive HTML5 `<canvas>` physics graph (variants + motifs + characters + clickable hypothesis evidence inspector) and Dual Timeline explicitly separating Estimated Origin, Oral Composition (`TMP-07`), Written/Oral Fieldwork Documentation, and Surviving Manuscript dates.

### Hardened Research Governance, Security & Performance (Phase 9)
- **10/10 Non-Negotiable Principles (`DOC-06`)** enforced at database, API, and UI layers.
- **7-Role RBAC + Community Sovereignty Desk:** Immediate protective auto-restriction SLA on community requests; zero restricted primary-text leakage verified across all 7 public API/export endpoints.
- **AI Anti-Hallucination Guardrail:** AI-assisted drafts enter strictly in `DRAFT` quarantine and are hard-blocked (`HTTP 422`) from `PUBLISHED` without explicit human reviewer verification.
- **O(1) Batch Hydration + SQLite WAL Hardening:** Reduced concurrent `p95` latency by **5.6×** (from `889.89 ms` down to **`158.66 ms`** at `167.5 req/s`, `0` errors across 120 concurrent requests).

---

## 2. Official Open Data `v1.0.0` Package

Generated strictly via `PUBLIC_READER` role (`09_ATLAS_OUTPUTS/generate_open_data_v1.py`) with SHA-256 verification and confirmed zero restricted-text leaks:

- [`09_ATLAS_OUTPUTS/open_data_v1.0/global_narrative_atlas_v1.0_public.json`](09_ATLAS_OUTPUTS/open_data_v1.0/global_narrative_atlas_v1.0_public.json)
- [`09_ATLAS_OUTPUTS/open_data_v1.0/global_narrative_atlas_v1.0_public.jsonld`](09_ATLAS_OUTPUTS/open_data_v1.0/global_narrative_atlas_v1.0_public.jsonld)
- [`09_ATLAS_OUTPUTS/open_data_v1.0/global_narrative_atlas_v1.0_public.csv`](09_ATLAS_OUTPUTS/open_data_v1.0/global_narrative_atlas_v1.0_public.csv)
- [`09_ATLAS_OUTPUTS/open_data_v1.0/global_coverage_report_v1.0.json`](09_ATLAS_OUTPUTS/open_data_v1.0/global_coverage_report_v1.0.json)
- [`09_ATLAS_OUTPUTS/open_data_v1.0/MANIFEST.json`](09_ATLAS_OUTPUTS/open_data_v1.0/MANIFEST.json)

---

## 3. Quick Start (Local Zero-Dependency & Docker Production)

### Local Zero-Dependency Launch (Python 3.10+ stdlib only)
```bash
python 07_TECHNICAL_SYSTEM/backend/app/local_server.py
# Open http://127.0.0.1:8000 in your browser (RTL Persian UI + Live REST API)
```

### Production Stack (PostgreSQL 16 + PostGIS + `pgvector` + FastAPI + MinIO + Next.js)
```bash
cp .env.example .env
docker compose up --build
```

### Full Automated Verification Suite (100% Pass)
```bash
python 03_DATABASE/validate_deliverables.py
python 06_PILOT_DATASET/build_and_test_pilot.py
python 06_PILOT_DATASET/compile_wave1_v1_0.py
python 07_TECHNICAL_SYSTEM/backend/tests/test_mvp_api_live.py
python 07_TECHNICAL_SYSTEM/backend/tests/test_beta_subsystems.py
python 07_TECHNICAL_SYSTEM/backend/tests/test_release_v1_audit.py
```

---

## 4. Phase 10 Handoff — Continuous Global Research Program (Post-v1.0)

With Gate 9 complete, the project transitions into **Phase 10 (Ongoing Program)**:
1. **Quarterly Anti-Bias Content Waves (`Wave-2` → `Wave-N`):** Expand toward 500+ variants focusing on under-documented oral traditions in Africa, Oceania, Amazonia, Siberia, Central Asia, and Adivasi South Asia, while enforcing `< 30%` combined cap on `REG-01 + REG-03`.
2. **Oral Audio/Video Provenance (`variant_media_assets`):** Populate timestamped recordings from ELAR, PARADISEC, and AILLA with community consent governance.
3. **Scale-Out Architecture Trigger (`> 50,000` Narratives):** Promote from unified PostgreSQL (`pgvector` + Recursive CTEs) to dedicated `OpenSearch` and `Neo4j` sync workers per [`07_TECHNICAL_SYSTEM/Technical_Architecture_Blueprint_v1.0.md`](07_TECHNICAL_SYSTEM/Technical_Architecture_Blueprint_v1.0.md).
4. **Annual Taxonomy & Governance Reviews:** Review open `research_gaps`, `access_review_requests`, and community feedback before minor/major releases (`v1.1`, `v2.0`).
