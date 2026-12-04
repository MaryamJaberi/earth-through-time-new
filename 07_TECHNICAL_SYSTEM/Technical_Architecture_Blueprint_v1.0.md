# Technical Architecture Blueprint (v1.0)
**Document ID:** `DOC-07` | **Phase:** Phase 0 (`T0.4`) | **Status:** Approved Target Architecture

---

## 1. Architectural Philosophy: Solo / Micro-Team Lean Core + Zero-Rewrite Scale Path

Calibrated for a **solo / micro-team assisted by AI**, the v1.0 production stack consolidates relational, geospatial, full-text, semantic vector, and knowledge-graph queries inside **one managed PostgreSQL 16 powerhouse (`PostgreSQL + PostGIS + pgvector + FTS + Recursive Graph Views`)** paired with `FastAPI`, `Next.js + MapLibre`, and `S3/R2 Object Storage`. Dedicated `OpenSearch` and `Neo4j` nodes remain cleanly abstracted behind service interfaces and activate only in Phase 10 once corpus volume exceeds ~50,000 narratives — eliminating premature DevOps overhead while delivering 100% of all 8 subsystems in v1.0.

---

## 2. Core Technology Stack

| Layer | Selected Technology | Role & Justification | Activation Phase |
| :--- | :--- | :--- | :---: |
| **Primary Relational DB** | **PostgreSQL 16+** | Acid-compliant source of truth for all 9+1 domains, strict foreign keys, enums, JSONB extensibility, GIN full-text indexes, and row/column audit triggers. | Phase 2 / 5 |
| **Geospatial Engine** | **PostGIS 3.4+** | Native storage & indexing (`GiST`) for exact coordinates, probabilistic historical/cultural territory polygons, and vector tile generation (`ST_AsMVT`). | Phase 2 / 5 |
| **Backend Application API** | **Python 3.12+ / FastAPI** | High-performance async REST/OpenAPI layer, Pydantic v2 validation matching JSON Schemas, RBAC enforcement, 9-state workflow machine, and AI-assisted draft pipelines. | Phase 5 |
| **Full-Text & Faceted Search** | **PostgreSQL FTS → OpenSearch** | Sub-second multi-dimensional faceted filtering across 12 regions, genres, themes, motifs, characters, religions, and 6 date layers. | Phase 5 |
| **Semantic Search** | **Multilingual Embeddings + Vector Search (`pgvector` / OpenSearch k-NN)** | Cross-lingual semantic similarity discovery across summaries and texts (strictly feeding candidate suggestions to scholars, never creating automatic kinship edges). | Phase 5 |
| **Knowledge Graph Layer** | **PostgreSQL Recursive CTEs → Neo4j** | High-speed multi-hop graph traversal across Stories ↔ Characters ↔ Motifs ↔ Cultures ↔ Sources for the *Myth & Motif Network* and comparative diffusion analytics. | Phase 6 |
| **Frontend & Research CMS** | **React / Next.js (TypeScript)** | Full bidirectional `RTL/LTR` multilingual UI (English metadata + Persian/Arabic/Hebrew/CJK/Devanagari/Indigenous scripts), SSR/SEO for public encyclopedias, and rich Research CMS. | Phase 5–7 |
| **Interactive Mapping** | **MapLibre GL JS** | Open-source WebGL vector mapping consuming PostGIS vector tiles for historical cultural layers, region filters, and sacred/mythological site overlays. | Phase 7 |
| **Media & Archival Storage** | **S3-Compatible Object Storage (MinIO / AWS S3 / R2)** | Durable storage for oral fieldwork audio/video, manuscript scans, archival PDFs, and versioned open-data snapshots with signed URLs for `Restricted Access` protection. | Phase 5 |
| **Data Exchange Standards** | **CSV, JSON, JSON-LD** | Interoperable scholarly exports linked to `Wikidata`, `PeriodO`, `ATU`, and `Stith Thompson` URIs. | Phase 5 & 9 |
| **Versioning & Audit** | **Git + PostgreSQL `audit_change_logs`** | Code & taxonomy/schema versioned in Git; every database content edit and workflow transition logged immutably with user ID, timestamp, diff, and justification. | Phase 2 / 5 |

---

## 3. High-Level System Architecture

```
┌────────────────────────────────────────────────────────────────────────────┐
│                     FRONTEND & INTERACTIVE CLIENT LAYER                    │
│  ┌──────────────────────────────┐   ┌────────────────────────────────────┐ │
│  │  Public Atlas & Encyclopedias│   │   Research & Admin CMS (Next.js)   │ │
│  │  • World Narrative Map       │   │   • Structured Multi-Entity Forms  │ │
│  │  • Myth & Motif Network      │   │   • 9-State Peer Review Queue      │ │
│  │  • Dual Historical Timeline  │   │   • Variant Divergence Editor      │ │
│  │  • Comparative Story Explorer│   │   • Oral Media & Consent Uploader  │ │
│  │  • 6 Encyclopedias & Coverage│   │   • Community Removal Request Desk │ │
│  └──────────────┬───────────────┘   └──────────────────┬─────────────────┘ │
└─────────────────┼──────────────────────────────────────┼───────────────────┘
                  │ HTTPS / OpenAPI (REST + Signed Media URLs)
┌─────────────────▼──────────────────────────────────────▼───────────────────┐
│                    APPLICATION & GOVERNANCE API (FastAPI)                  │
│  • RBAC & Cultural Access Filter (blocks Restricted/Sacred content cleanly)│
│  • 9-State Workflow Guardrails (enforces 10 Non-Negotiable Principles)     │
│  • Comparative Engine • Search Orchestrator • CSV/JSON/JSON-LD Exporter    │
└───────┬────────────────────┬───────────────────────┬───────────────┬───────┘
        │                    │                       │               │
┌───────▼──────────┐ ┌───────▼──────────┐ ┌──────────▼─────┐ ┌───────▼───────┐
│ PostgreSQL +     │ │ OpenSearch +     │ │ Neo4j Knowledge│ │ S3-Compatible │
│ PostGIS (SoT)    │ │ Vector Embeddings│ │ Graph (Synced) │ │ Object Storage│
│ • 9+1 Domains    │ │ • Faceted Search │ │ • Multi-hop KG │ │ • Oral Audio  │
│ • Audit Logs     │ │ • Cross-lingual  │ │ • Motif/Story  │ │ • MSS Scans   │
│ • Coverage Views │ │   Semantic Query │ │   Networks     │ │ • Exports     │
└──────────────────┘ └──────────────────┘ └────────────────┘ └───────────────┘
```

---

## 4. Security, Access Control (RBAC) & Cultural Privacy Enforcement

Six standard system roles govern API and UI permissions:
1. **`PUBLIC_READER`:** Views only `Published` records; restricted full texts/audio automatically stripped at API serialization layer (never sent to client browser!).
2. **`REGISTERED_RESEARCHER`:** Can export open datasets (`CSV/JSON/JSON-LD`), save comparative workspaces, and request access to `REGISTERED_SCHOLARS` archival items.
3. **`CURATOR`:** Creates/edits `Draft` and `Extracted` records, uploads source citations and media, proposes hypotheses.
4. **`METADATA_EDITOR`:** Advances records through `Source Verified` and `Metadata Reviewed` after checking citations, taxonomy codes, and copyright status.
5. **`SCHOLARLY_REVIEWER`:** Performs blind/open peer review, verifies 4 confidence dimensions and counter-evidence, approves `Scholarly Reviewed` → `Published` or flags `Disputed`.
6. **`COMMUNITY_REPRESENTATIVE` / `GOVERNANCE_ADMIN`:** Reviews indigenous/sacred records, records `Community Consent`, manages `Restricted Access`, and processes `Removal / Access Review Requests`.

---

## 5. Environments, Backup & Operational Readiness

- **Environments:** Isolated `dev`, `staging` (Pilot/Beta UAT), and `production` environments provisioned via Docker Compose / Infrastructure-as-Code.
- **Database Migrations:** Managed strictly via `Alembic` / versioned SQL scripts synced with Git releases.
- **Disaster Recovery:** Automated daily encrypted PostgreSQL snapshots + point-in-time recovery (PITR) + versioned S3 object buckets with quarterly restore drills prior to v1.0 launch (`T9.4`).
