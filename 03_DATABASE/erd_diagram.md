# Entity-Relationship Diagram (ERD) & Identifier Registry — v1.0
**Document ID:** `DOC-04B` | **Database:** PostgreSQL 16 + PostGIS + pgvector

---

## 1. Core Relational Architecture (3-Tier Separation)

```mermaid
erDiagram
    NARRATIVE_FAMILIES ||--o{ STORY_VARIANTS : "contains cultural/historical variants"
    STORY_VARIANTS ||--o{ VARIANT_SOURCES : "attested in (page/folio)"
    SOURCES ||--o{ VARIANT_SOURCES : "documents"
    SOURCES ||--o{ MEDIA_ASSETS : "stores audio/video/scans"
    STORY_VARIANTS ||--o{ VARIANT_TRANSLATIONS : "has multiple translations"
    STORY_VARIANTS ||--o{ NARRATIVE_EVENTS : "ordered sequence (EVT + Propp)"
    STORY_VARIANTS ||--o{ VARIANT_MOTIFS : "indexed with"
    MOTIFS ||--o{ VARIANT_MOTIFS : "appears in"
    NARRATIVE_EVENTS ||--o{ EVENT_MOTIFS : "instantiates"
    MOTIFS ||--o{ EVENT_MOTIFS : "linked to"
    STORY_VARIANTS ||--o{ VARIANT_CHARACTERS : "features"
    CHARACTERS ||--o{ VARIANT_CHARACTERS : "acts in"
    STORY_VARIANTS ||--o{ VARIANT_GENRES : "multi-genre (L1-L4)"
    GENRES ||--o{ VARIANT_GENRES : "classifies"
    STORY_VARIANTS ||--o{ VARIANT_THEMES : "multi-theme"
    THEMES ||--o{ VARIANT_THEMES : "tags"
    GEOGRAPHIC_REGIONS ||--o{ CULTURAL_SPHERES : "contains"
    CULTURAL_SPHERES ||--o{ COMMUNITIES : "contains"
    COMMUNITIES ||--o| COMMUNITY_COVERAGE_AUDITS : "9-question audit"
    COMMUNITIES ||--o{ STORY_VARIANTS : "transmits"
    RELIGIOUS_TRADITIONS ||--o{ VARIANT_RELIGIOUS_TRADITIONS : "associated with"
    STORY_VARIANTS ||--o{ VARIANT_RELIGIOUS_TRADITIONS : "holds belief status"
    STORY_VARIANTS ||--o{ VARIANT_DIVERGENCES : "6-axis comparison"
    STORY_VARIANTS ||--o{ NARRATIVE_CONNECTIONS_HYPOTHESES : "comparative link + counter-evidence"
    NARRATIVE_CONNECTIONS_HYPOTHESES ||--o{ HYPOTHESIS_SOURCES : "supporting/contradicting citations"
    SOURCES ||--o{ HYPOTHESIS_SOURCES : "cites"
```

---

## 2. Three-Layer Identifier Registry

| Layer | Format / Example | Scope | Mutability Policy |
| :---: | :--- | :--- | :--- |
| **1. Internal Project Code** | `NAR-000001` (Family), `VAR-000001` (Variant), `SRC-000001` (Source), `CHR-000001` (Character), `MOT-00001` (Motif), `CON-000001` (Connection) | Citation-friendly permanent human & URL identifiers | **Immutable** once assigned; withdrawn records keep code as `WITHDRAWN`. |
| **2. Technical UUID** | `UUID v4` (`gen_random_uuid()`) | Primary keys, foreign keys, API references, Neo4j node IDs | **Immutable** system key. |
| **3. External Reference IDs** | `ATU 510A`, `Thompson A1010`, `Berezkin C5`, `Wikidata Q134052`, `PeriodO ark:/99152/...`, `Regional (El-Shamy, Ikeda, Ting)` | Academic interoperability & linked open data (`JSON-LD`) | **Multi-valued & Optional** in `external_classification_refs`; never replaces Layer 1 or 2. |
