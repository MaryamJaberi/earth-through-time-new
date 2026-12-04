# Global Atlas of Myths, Legends & Traditional Narratives (`v1.0.0`)
**اطلس جهانی اسطوره‌ها، افسانه‌ها و روایت‌های سنتی — نسخه رسمی `v1.0.0` (Gate 9 Verified)**

> *A Worldwide, Academically Grounded, Multilingual Database, Knowledge Graph, and Interactive Atlas of Humanity's Traditional Stories, Beliefs, Characters, Motifs, and Narrative Connections.*

[![Release](https://img.shields.io/badge/release-v1.0.0-brightgreen.svg)](RELEASE_NOTES_v1.0.md)
[![Gate 9](https://img.shields.io/badge/Gate%209-GO--LIVE%20APPROVED-success.svg)](08_QUALITY_AND_GOVERNANCE/Release_v1.0_Governance_and_Security_Audit.md)
[![Taxonomy](https://img.shields.io/badge/taxonomy-v1.1.0-blue.svg)](02_TAXONOMY/global_narrative_taxonomy_v1.1.json)
[![Schema](https://img.shields.io/badge/PostgreSQL%2016%20%2B%20PostGIS%20%2B%20pgvector-44%20tables-informational.svg)](03_DATABASE/global_narrative_database_schema_v1.1.sql)

---

## Release `v1.0.0` Headline Metrics (Gate 9 Verified)

- **76 Verified Story Variants** across **6 Global Narrative Families**, **55 Cultural Communities**, and **55 ISO 639-3 Languages** (**100%** native-title fidelity).
- **Anti-Bias 12-Region Balance:** Every single one of the **12 global regions** contains **5–11 variants**; combined `REG-01 + REG-03` share dropped from **47.6%** (Pilot) to **26.32%**.
- **61 Authoritative Sources** across all **6 Priority Tiers** (including **22 Oral Ethnographic Archives**) with **4-layer copyright separation**.
- **All 10 Religious Traditions** (`REL-01`–`REL-10`), **all 8 Belief Statuses** (`BEL-01`–`BEL-08`), and **all 6 Text Completeness States** (`COMPLETE_TEXT`, `PARTIAL_TEXT`, `SUMMARY_ONLY`, `REFERENCED`, `LOST_NARRATIVE`, `RECONSTRUCTED`).
- **44 Characters & Deities**, **18 Cross-Indexed Motifs** (Thompson / Berezkin / ATU), **17 Mapped Cultural Locations**, **7 Multi-Axis Divergences** (incl. v1.1 `DIV-07`), and **11 Comparative Hypotheses** (100% with explicit `contradicting_evidence`).
- **Security & Load Hardening:** `10/10` Non-Negotiable Principles PASS, `7/7` penetration surfaces with **zero Restricted-Access leaks**, and **120 concurrent HTTP requests / 8 threads** passing at **167.5 req/s**, **0 errors**, **`p95 = 158.66 ms`** (after O(1) batch hydration + SQLite WAL hardening).

See full launch details in [`RELEASE_NOTES_v1.0.md`](RELEASE_NOTES_v1.0.md) and the formal Gate 9 certificate in [`08_QUALITY_AND_GOVERNANCE/Release_v1.0_Governance_and_Security_Audit.md`](08_QUALITY_AND_GOVERNANCE/Release_v1.0_Governance_and_Security_Audit.md).

---

## Project Architecture & 9-Folder Repository Layout

| Folder | Key Deliverables | Status |
| :--- | :--- | :---: |
| `01_PROJECT_FOUNDATION/` | `Project_Charter.md`, `Global_Research_Landscape.md`, `Master_Delivery_Plan_v1.0.md`, `gantt_roadmap.html` (Interactive 32-Week Gantt Chart) | ✅ Complete |
| `02_TAXONOMY/` | `global_narrative_taxonomy_v1.json` & Gate-4 Frozen `global_narrative_taxonomy_v1.1.json` (20 Genres L1–L4, 24 Themes, 20 Events + 31 Propp, 12 Regions × 3 Levels, 10 Religious Branches, 7 Temporal Layers, 7 Divergence Axes) | ✅ Frozen v1.1 |
| `03_DATABASE/` | `global_narrative_database_schema_v1.1.sql` (44 tables, 11 enums, 3 views, 1 governance trigger), `migrations/001_v1_0_to_v1_1.sql`, `global_narrative_data_dictionary_v1.1.xlsx` (405 fields), `erd_diagram.md`, JSON Schema, `validate_deliverables.py` | ✅ Frozen v1.1 |
| `04_RESEARCH_PROTOCOL/` | `Research_Protocol_v1.0.md` & `Validation_and_Copyright_SOP_v1.0.md` (6 Scholarly Standards, 4-Layer Copyright, Indigenous Consent & AI Anti-Hallucination Gate) | ✅ Complete |
| `05_SOURCE_REGISTRY/` | `global_source_registry_v1.json` (42 base sources + 19 Wave-1 sources = **61 total sources** across 12 regions & 6 tiers) | ✅ Complete |
| `06_PILOT_DATASET/` | `pilot_dataset_v1.json` (42 pilot variants), `wave1_antibiased_expansion.json` (+34 anti-bias variants = **76 total**), `pilot_seed_full.sql`, `wave1_seed_v1_0.sql` (`1,292` SQL lines, 0 broken FKs), `queries_8_research_scenarios.sql`, `Pilot_QA_and_Comparative_Report_v1.0.md` | ✅ Wave-1 v1.0 |
| `07_TECHNICAL_SYSTEM/` | `Technical_Architecture_Blueprint_v1.0.md`, `backend/` (`FastAPI` + Zero-Setup `local_server.py` + WAL/Batch `AtlasDomainEngine` + All 8 Subsystems UI: 4 Encyclopedias, World Map, Force Graph, Dual Timeline, Comparative Explorer, Coverage Dashboard, 9-State CMS Queue + **3 automated test suites PASS**), `frontend/` (`Next.js + MapLibre`), root `docker-compose.yml` | ✅ Release v1.0 |
| `08_QUALITY_AND_GOVERNANCE/` | `Data_Quality_and_Governance_v1.0.md`, `Release_v1.0_Governance_and_Security_Audit.md`, `release_v1_audit_metrics.json` | ✅ Gate 9 Certified |
| `09_ATLAS_OUTPUTS/` | `generate_open_data_v1.py` & Official Public `open_data_v1.0/` bundle (`JSON`, `JSON-LD`, `CSV`, `Coverage Report`, `MANIFEST.json` with SHA-256 checksums) | ✅ Published v1.0 |

---

## Core Baseline Decisions (Locked)

1. **Text Scope:** Store **both Full Text** (when accessible and legally/ethically permitted) and **Documented Summary** (for all records).
2. **Language Standard:** **English** is the canonical metadata language; **original titles, original texts, scripts, and multiple translations** are preserved natively.
3. **Temporal Scope:** Core focus on traditional and historical narratives, with native extensibility for recent oral traditions and contemporary legends (`GEN-18`), explicitly separating Estimated Origin, Oral Composition (`TMP-07`), Written/Oral Documentation, and Manuscript dates.
4. **Prior Landscape Audit:** Reuse established academic identifiers (`ATU`, `Stith Thompson`, `Berezkin–Duvakin`, `PeriodO`, `Wikidata`) without duplicating existing repositories blindly.
5. **Zero-Exclusion Principle:** No culture, religion, or community is ever omitted for lacking written sources; documentation gaps are explicitly modeled and visualized.

---

## Quick Start

### 1. Local Zero-Dependency Launch (Python 3.10+ Stdlib Only)
```bash
python 07_TECHNICAL_SYSTEM/backend/app/local_server.py --port 8000
# Open http://127.0.0.1:8000/ in your browser
```

### 2. Full Production Docker Stack (`PostgreSQL 16 + PostGIS + pgvector + MinIO + FastAPI + Next.js`)
```bash
cp .env.example .env
docker compose up --build
```

### 3. Reproducible Automated Verification Suite (100% Pass)
```bash
python 03_DATABASE/validate_deliverables.py
python 06_PILOT_DATASET/build_and_test_pilot.py
python 06_PILOT_DATASET/compile_wave1_v1_0.py
python 07_TECHNICAL_SYSTEM/backend/tests/test_mvp_api_live.py
python 07_TECHNICAL_SYSTEM/backend/tests/test_beta_subsystems.py
python 07_TECHNICAL_SYSTEM/backend/tests/test_release_v1_audit.py
python 09_ATLAS_OUTPUTS/generate_open_data_v1.py
```
