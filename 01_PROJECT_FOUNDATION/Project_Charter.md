# Project Charter & Scope Definition (v1.0)
**Global Atlas of Myths, Legends & Traditional Narratives**
**Document ID:** `DOC-01` | **Phase:** Phase 0 (Pre-Project Foundation) | **Status:** Approved Baseline

---

## 1. Project Vision & Mission

Build a comprehensive, academically grounded, multilingual, traceable relational database, knowledge graph, and interactive global atlas of humanity's traditional narratives — encompassing myths, epics, folktales, fairy tales, legends, sacred narratives, fables, parables, supernatural tales, historical folklore, oral poetry, ritual traditions, and extensible contemporary oral narratives.

Unlike a flat story collection, every narrative is decomposed into **linked structured entities** (`Narrative Family` → `Story Variants` → `Source Records`, linked to `Characters`, `Motifs`, `Events`, `Cultures`, `Civilizations`, `Communities`, `Languages`, `Religious Traditions`, `Locations`, `Researchers`, and `Hypotheses with Supporting & Contradicting Evidence`).

## 2. The Five Core Research Questions

The architecture and query capabilities must directly answer:
1. What traditional stories have humans created and transmitted across cultures?
2. When and where did these narratives originate, circulate, or achieve earliest written/oral attestation?
3. What characters, creatures, symbols, themes, motifs, and structural patterns appear within them?
4. What concrete similarities and divergences exist across cultural and historical variants?
5. Are observed parallels best explained by **Shared Ancestry**, **Cultural Transmission**, **Historical Adaptation**, or **Independent Emergence** — and with what degree of evidence and scholarly uncertainty?

## 3. Operational Redefinition of "Completeness"

No archive can possess 100% of humanity's unwritten or lost oral history. Therefore, **project completeness** is rigorously defined by five operational criteria:
- Documenting all identifiable, verifiable narratives from accessible primary, oral, ethnographic, historical, and academic sources.
- Systematically cataloguing unexamined regional archives, oral repositories, and local research communities.
- Explicitly recording **partial, referenced, lost, and scholarly-reconstructed narratives** without ever fabricating missing content.
- Continuously measuring **cultural, regional, linguistic, and genre coverage** alongside explicit **Research Gaps**.
- Maintaining a versioned, continuously updated open research infrastructure.

## 4. Five Locked Baseline Decisions

| # | Decision Area | Locked Project Standard |
| :---: | :--- | :--- |
| **1** | **Textual Unit** | **Both Full Text & Documented Summary.** Full text stored whenever accessible and legally/ethically permitted; neutral documented summary mandatory for every record. |
| **2** | **Language Policy** | **English** as canonical metadata language (`canonical_title`, `summary_en`, taxonomy labels); **native original titles, original-language texts, scripts, and multiple translations** preserved without loss. |
| **3** | **Temporal Scope** | Core focus on traditional and historical narratives across all documented eras, with built-in schema support for recent oral traditions and contemporary legends (`GEN-18`). |
| **4** | **Landscape Reuse** | Audit existing global/regional databases and adopt external scholarly standards (`ATU`, `Stith Thompson`, `Berezkin–Duvakin`, `PeriodO`, `Wikidata`) as parallel cross-references while maintaining independent internal IDs. |
| **5** | **Zero-Exclusion Policy** | **No culture, religion, or community is ever excluded** due to scarcity of written records. Documentation scarcity is recorded transparently as a measurable coverage gap. |

## 5. The Eight Core Subsystems

1. **01. Narrative Archive** — Families, variants, events, multilingual texts, translations, and missing-text statuses.
2. **02. Cultural Atlas** — 3-level geographic/civilizational/community hierarchy decoupled from modern national borders.
3. **03. Mythology & Religion Encyclopedia** — Independent religious layer distinguishing community belief status from comparative taxonomy.
4. **04. Character & Creature Encyclopedia** — 7-category entity encyclopedia preserving distinct cultural identities without forced merging.
5. **05. Motif & Narrative Index** — Motif/event catalog mapped to ATU, Thompson, Berezkin–Duvakin, Propp, Lévi-Strauss, and regional indexes.
6. **06. Source & Research Library** — 6-tier source registry (tablets/MSS to oral audio/video & scholarship) with exact page/folio citations and copyright audit.
7. **07. Comparative Analysis Engine** — 6-axis variant divergence engine + evidence-weighted hypothesis system (supporting + contradicting evidence).
8. **08. Interactive World Atlas** — World Narrative Map, Myth & Motif Network, Dual Historical Timeline, Comparative Story Explorer, Semantic Search, and Global Coverage Dashboard.

## 6. Core Team Roles & Governance Ownership (RACI Summary)

| Role | Primary Ownership | Key Quality Gates |
| :--- | :--- | :--- |
| **Project Lead / Product Architect** | Master schedule, cross-functional coordination, release governance | Gate 0, Gate 5, Gate 7, Gate 9 |
| **Lead Scholar (Mythology & Folklore)** | Taxonomy, Research Protocol, Pilot QA, Peer Review, Academic UAT | Gate 1, Gate 3, Gate 4, Gate 8, Gate 9 |
| **Data Architect / Database Engineer** | PostgreSQL/PostGIS Schema, Data Dictionary, Neo4j Knowledge Graph, JSON-LD | Gate 2, Gate 4, Gate 6 |
| **Backend, Search & DevOps Team** | FastAPI, RBAC, 9-state Workflow, OpenSearch, Embeddings/Vector Search, S3, CI/CD | Gate 5, Gate 6, Gate 9 |
| **Frontend & DataViz Engineering** | Next.js RTL/LTR, Research CMS, MapLibre Map, Network Graph, Dual Timeline, Explorer | Gate 5, Gate 6, Gate 7 |
| **Regional Curators (12 Regions)** | Source Registry, Pilot & Wave-1 balanced documentation, oral archive outreach | Gate 3, Gate 4, Gate 8 |
| **Legal & Cultural Heritage Ethics Advisor** | Multi-layer copyright audit, Community Consent SOP, Sacred/Sensitive access policies | Gate 0, Gate 3, Gate 8, Gate 9 |

## 7. Seven Core Project Control Documents

1. `DOC-01`: Project Charter & Master Plan (v3.0 / Delivery Plan) — **Approved**
2. `DOC-02`: Global Research Landscape Audit — **Phase 0 Delivered**
3. `DOC-03`: Global Narrative Taxonomy v1.0 (`global_narrative_taxonomy_v1.json`) — **Phase 1**
4. `DOC-04`: Database Schema & Data Dictionary v1.0 (`.sql` + `.xlsx`) — **Phase 2**
5. `DOC-05`: Research Protocol v1.0 — **Phase 3**
6. `DOC-06`: Data Quality & Governance Charter v1.0 — **Phase 0 Delivered**
7. `DOC-07`: Technical Architecture Blueprint v1.0 — **Phase 0 Delivered**
