-- ============================================================================
-- GLOBAL ATLAS OF MYTHS, LEGENDS & TRADITIONAL NARRATIVES
-- Database Schema v1.1 (Gate 4 Frozen) (PostgreSQL 16+ | PostGIS 3.4+ | pgvector | FTS)
-- Document ID: DOC-04 | Phase 4 Gate 4 Freeze Deliverable
-- Calibrated for Lean Unified Core (Solo / Micro-Team + AI, Zero-Rewrite Scale)
-- ============================================================================

BEGIN;

-- ----------------------------------------------------------------------------
-- 0. EXTENSIONS
-- ----------------------------------------------------------------------------
CREATE EXTENSION IF NOT EXISTS pgcrypto;      -- gen_random_uuid()
CREATE EXTENSION IF NOT EXISTS postgis;       -- Geospatial points & historical polygons
CREATE EXTENSION IF NOT EXISTS pg_trgm;       -- Fuzzy multilingual title/text search
CREATE EXTENSION IF NOT EXISTS vector;        -- pgvector for cross-lingual semantic search

-- ----------------------------------------------------------------------------
-- 1. CONTROLLED VOCABULARY ENUMS (Synced 1:1 with global_narrative_taxonomy_v1.json)
-- ----------------------------------------------------------------------------
CREATE TYPE evidence_grade_enum AS ENUM ('A', 'B', 'C', 'D', 'U');

CREATE TYPE confidence_level_enum AS ENUM (
    'HIGH', 'MEDIUM', 'LOW', 'UNCERTAIN', 'DISPUTED'
);

CREATE TYPE text_completeness_enum AS ENUM (
    'COMPLETE_TEXT',
    'PARTIAL_TEXT',
    'SUMMARY_ONLY',
    'REFERENCED',
    'LOST_NARRATIVE',
    'RECONSTRUCTED'
);

CREATE TYPE record_workflow_enum AS ENUM (
    'DRAFT',
    'EXTRACTED',
    'SOURCE_VERIFIED',
    'METADATA_REVIEWED',
    'SCHOLARLY_REVIEWED',
    'PUBLISHED',
    'DISPUTED',
    'SUPERSEDED',
    'WITHDRAWN'
);

CREATE TYPE relationship_type_enum AS ENUM (
    'SAME_NARRATIVE_FAMILY',
    'SHARED_MOTIF',
    'POSSIBLE_COMMON_ANCESTRY',
    'CULTURAL_BORROWING',
    'HISTORICAL_ADAPTATION',
    'TRANSLATION_RELATIONSHIP',
    'SIMILAR_STRUCTURE',
    'INDEPENDENT_PARALLEL',
    'DISPUTED_RELATIONSHIP'
);

CREATE TYPE origin_explanation_enum AS ENUM (
    'SHARED_ANCESTRY',
    'CULTURAL_TRANSMISSION',
    'ADAPTATION',
    'INDEPENDENT_EMERGENCE',
    'UNDETERMINED'
);

CREATE TYPE source_priority_tier_enum AS ENUM (
    'PRIMARY_TEXT_MANUSCRIPT',
    'ARCHAEOLOGICAL_EPIGRAPHIC',
    'ORAL_ETHNOGRAPHIC_ARCHIVE',
    'HISTORICAL_FOLKLORE_COLLECTION',
    'ACADEMIC_PEER_REVIEWED',
    'REPUTABLE_SECONDARY_REFERENCE'
);

CREATE TYPE access_level_enum AS ENUM (
    'PUBLIC',
    'RESTRICTED_METADATA_ONLY',
    'REGISTERED_SCHOLARS',
    'COMMUNITY_ONLY',
    'EMBARGOED'
);

CREATE TYPE community_consent_enum AS ENUM (
    'NOT_APPLICABLE',
    'OBTAINED',
    'PENDING',
    'DECLINED',
    'CONDITIONAL'
);

CREATE TYPE geometry_mode_enum AS ENUM (
    'POINT',
    'PROBABILISTIC_POLYGON',
    'MYTHOLOGICAL_NON_SPATIAL'
);

CREATE TYPE divergence_axis_enum AS ENUM (
    'DIV-01', -- Character Differences
    'DIV-02', -- Event Sequence Differences
    'DIV-03', -- Ending Differences
    'DIV-04', -- Moral / Philosophical Message Differences
    'DIV-05', -- Gender & Power Role Differences
    'DIV-06', -- Religious & Cultural Element Differences
    'DIV-07'  -- Performance & Ritual Context Differences (Added in v1.1 Pilot Freeze)
);

-- Sequences for human-readable stable internal project codes
CREATE SEQUENCE seq_narrative_family_code START 1;
CREATE SEQUENCE seq_story_variant_code    START 1;
CREATE SEQUENCE seq_source_code           START 1;
CREATE SEQUENCE seq_character_code        START 1;
CREATE SEQUENCE seq_motif_code            START 1;
CREATE SEQUENCE seq_connection_code       START 1;

-- ============================================================================
-- DOMAIN 1: LANGUAGE & SCRIPTS
-- ============================================================================
CREATE TABLE scripts (
    script_id       UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    iso_15924_code  VARCHAR(10) UNIQUE NOT NULL,
    name_en         VARCHAR(120) NOT NULL,
    direction       VARCHAR(3) NOT NULL DEFAULT 'LTR' CHECK (direction IN ('LTR', 'RTL', 'TTB')),
    notes           TEXT
);

CREATE TABLE languages (
    language_id     UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    iso_639_3_code  VARCHAR(10) UNIQUE,
    glottocode      VARCHAR(16) UNIQUE,
    name_en         VARCHAR(150) NOT NULL,
    native_name     VARCHAR(150),
    language_family VARCHAR(150),
    is_extinct      BOOLEAN NOT NULL DEFAULT FALSE,
    is_endangered   BOOLEAN NOT NULL DEFAULT FALSE,
    default_script_id UUID REFERENCES scripts(script_id),
    wikidata_qid    VARCHAR(32),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================================
-- DOMAIN 2: GEOGRAPHY (PostGIS — Decoupled from Modern Nation-State Borders)
-- ============================================================================
CREATE TABLE geographic_regions (
    region_id       UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    region_code     VARCHAR(16) UNIQUE NOT NULL, -- REG-01 .. REG-12
    name_en         VARCHAR(150) NOT NULL,
    name_fa         VARCHAR(150),
    description     TEXT,
    region_geom     GEOMETRY(MultiPolygon, 4326)
);

CREATE TABLE locations (
    location_id     UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_code    VARCHAR(32) UNIQUE NOT NULL,
    name_en         VARCHAR(200) NOT NULL,
    native_name     VARCHAR(200),
    location_category VARCHAR(16) NOT NULL CHECK (
        location_category IN ('LOC-01','LOC-02','LOC-03','LOC-04','LOC-05','LOC-06','LOC-07','LOC-08')
    ),
    geometry_mode   geometry_mode_enum NOT NULL DEFAULT 'POINT',
    geom            GEOMETRY(Geometry, 4326), -- NULL permitted for purely mythological places
    region_id       UUID REFERENCES geographic_regions(region_id),
    wikidata_qid    VARCHAR(32),
    pleiades_uri    TEXT,
    description     TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_locations_geom ON locations USING GIST (geom);

CREATE TABLE historical_territories (
    territory_id    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name_en         VARCHAR(200) NOT NULL,
    native_name     VARCHAR(200),
    region_id       UUID NOT NULL REFERENCES geographic_regions(region_id),
    start_year_bce_ce INTEGER, -- Negative = BCE, Positive = CE
    end_year_bce_ce   INTEGER,
    periodo_uri     TEXT,
    boundary_geom   GEOMETRY(MultiPolygon, 4326),
    notes           TEXT
);

CREATE INDEX idx_historical_territories_geom ON historical_territories USING GIST (boundary_geom);

-- ============================================================================
-- DOMAIN 3: CULTURES, CIVILIZATIONS & COMMUNITIES (3-Level Hierarchy + Coverage)
-- ============================================================================
CREATE TABLE cultural_spheres (
    sphere_id       UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    sphere_code     VARCHAR(24) UNIQUE NOT NULL, -- CUL-01.1 etc.
    region_id       UUID NOT NULL REFERENCES geographic_regions(region_id),
    name_en         VARCHAR(200) NOT NULL,
    name_fa         VARCHAR(200),
    historical_span VARCHAR(150),
    periodo_uri     TEXT,
    wikidata_qid    VARCHAR(32),
    description     TEXT
);

CREATE TABLE communities (
    community_id    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    community_code  VARCHAR(32) UNIQUE NOT NULL,
    sphere_id       UUID NOT NULL REFERENCES cultural_spheres(sphere_id),
    name_en         VARCHAR(200) NOT NULL,
    endonym         VARCHAR(200), -- Self-designation in native language
    primary_language_id UUID REFERENCES languages(language_id),
    is_living_community BOOLEAN NOT NULL DEFAULT TRUE,
    is_under_documented BOOLEAN NOT NULL DEFAULT FALSE,
    wikidata_qid    VARCHAR(32),
    cultural_notes  TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 9-Question Coverage Audit Checklist per Cultural Community (Section 9 of PDF)
CREATE TABLE community_coverage_audits (
    audit_id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    community_id                UUID UNIQUE NOT NULL REFERENCES communities(community_id) ON DELETE CASCADE,
    q1_community_identified     BOOLEAN NOT NULL DEFAULT TRUE,
    q2_native_names_recorded    BOOLEAN NOT NULL DEFAULT FALSE,
    q3_historical_sources_checked BOOLEAN NOT NULL DEFAULT FALSE,
    q4_oral_archives_checked    BOOLEAN NOT NULL DEFAULT FALSE,
    q5_sacred_narratives_checked BOOLEAN NOT NULL DEFAULT FALSE,
    q6_genre_diversity_checked  BOOLEAN NOT NULL DEFAULT FALSE,
    q7_primary_sources_located  BOOLEAN NOT NULL DEFAULT FALSE,
    q8_local_scholar_identified BOOLEAN NOT NULL DEFAULT FALSE,
    q9_remaining_gaps_notes     TEXT,
    primary_sources_pct         NUMERIC(5,2) DEFAULT 0 CHECK (primary_sources_pct BETWEEN 0 AND 100),
    oral_archives_pct           NUMERIC(5,2) DEFAULT 0 CHECK (oral_archives_pct BETWEEN 0 AND 100),
    religious_narratives_pct    NUMERIC(5,2) DEFAULT 0 CHECK (religious_narratives_pct BETWEEN 0 AND 100),
    local_folktales_pct         NUMERIC(5,2) DEFAULT 0 CHECK (local_folktales_pct BETWEEN 0 AND 100),
    regional_research_pct       NUMERIC(5,2) DEFAULT 0 CHECK (regional_research_pct BETWEEN 0 AND 100),
    last_audited_at             TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================================
-- DOMAIN 4: INDEPENDENT RELIGION & BELIEF-STATUS LAYER
-- ============================================================================
CREATE TABLE religious_traditions (
    tradition_id    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tradition_code  VARCHAR(16) UNIQUE NOT NULL, -- REL-01 .. REL-10
    parent_tradition_id UUID REFERENCES religious_traditions(tradition_id),
    name_en         VARCHAR(200) NOT NULL,
    name_fa         VARCHAR(200),
    is_living       BOOLEAN NOT NULL DEFAULT TRUE,
    wikidata_qid    VARCHAR(32),
    description     TEXT
);

CREATE TABLE belief_statuses (
    belief_code     VARCHAR(16) PRIMARY KEY, -- BEL-01 .. BEL-08
    label_en        VARCHAR(200) NOT NULL,
    label_fa        VARCHAR(200),
    description     TEXT
);

-- ============================================================================
-- DOMAIN 5: CLASSIFICATION (Open Genres L1-L4, Themes, Events, Motifs, External IDs)
-- ============================================================================
CREATE TABLE genres (
    genre_id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    genre_code      VARCHAR(32) UNIQUE NOT NULL, -- GEN-01, GEN-01.1, GEN-01.1.1 ...
    parent_genre_id UUID REFERENCES genres(genre_id),
    hierarchy_level SMALLINT NOT NULL CHECK (hierarchy_level BETWEEN 1 AND 5),
    label_en        VARCHAR(160) NOT NULL,
    label_fa        VARCHAR(160),
    is_custom_regional BOOLEAN NOT NULL DEFAULT FALSE,
    definition      TEXT
);

CREATE TABLE themes (
    theme_id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    theme_code      VARCHAR(24) UNIQUE NOT NULL, -- THM-01 .. THM-24+
    parent_theme_id UUID REFERENCES themes(theme_id),
    label_en        VARCHAR(160) NOT NULL,
    label_fa        VARCHAR(160),
    definition      TEXT
);

CREATE TABLE event_types (
    event_type_code VARCHAR(16) PRIMARY KEY, -- EVT-01 .. EVT-20+
    label_en        VARCHAR(150) NOT NULL,
    label_fa        VARCHAR(150),
    definition      TEXT
);

CREATE TABLE motifs (
    motif_id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_code        VARCHAR(32) UNIQUE NOT NULL DEFAULT ('MOT-' || LPAD(nextval('seq_motif_code')::TEXT, 5, '0')),
    preferred_label_en  VARCHAR(250) NOT NULL,
    preferred_label_fa  VARCHAR(250),
    definition          TEXT NOT NULL,
    category            VARCHAR(120),
    scholarly_references TEXT,
    known_distribution_notes TEXT,
    confidence          confidence_level_enum NOT NULL DEFAULT 'MEDIUM',
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE motif_relations (
    motif_id            UUID NOT NULL REFERENCES motifs(motif_id) ON DELETE CASCADE,
    related_motif_id    UUID NOT NULL REFERENCES motifs(motif_id) ON DELETE CASCADE,
    relation_kind       VARCHAR(64) NOT NULL DEFAULT 'RELATED', -- BROADER, NARROWER, RELATED
    PRIMARY KEY (motif_id, related_motif_id),
    CHECK (motif_id <> related_motif_id)
);

-- External standard cross-references (ATU, Thompson, Berezkin, Propp, Regional, Wikidata, PeriodO)
CREATE TABLE external_classification_refs (
    ref_id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    entity_type     VARCHAR(32) NOT NULL CHECK (entity_type IN ('NARRATIVE_FAMILY','STORY_VARIANT','MOTIF','CHARACTER','LOCATION')),
    entity_id       UUID NOT NULL,
    system_code     VARCHAR(32) NOT NULL CHECK (system_code IN ('ATU','THOMPSON','BEREZKIN','PROPP','REGIONAL','WIKIDATA','PERIODO','OTHER')),
    regional_index_name VARCHAR(150), -- Populated when system_code = 'REGIONAL'
    external_code   VARCHAR(120) NOT NULL,
    external_uri    TEXT,
    match_confidence confidence_level_enum NOT NULL DEFAULT 'HIGH',
    notes           TEXT,
    UNIQUE (entity_type, entity_id, system_code, external_code)
);

CREATE INDEX idx_ext_refs_entity ON external_classification_refs (entity_type, entity_id);
CREATE INDEX idx_ext_refs_code   ON external_classification_refs (system_code, external_code);

-- ============================================================================
-- DOMAIN 6: RESEARCHERS, SOURCES, MANUSCRIPTS & ORAL MEDIA ARCHIVES
-- ============================================================================
CREATE TABLE researchers (
    researcher_id   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    full_name       VARCHAR(200) NOT NULL,
    native_name     VARCHAR(200),
    role_type       VARCHAR(64) NOT NULL CHECK (role_type IN (
        'PROJECT_CURATOR','SCHOLARLY_REVIEWER','HISTORICAL_COLLECTOR',
        'ETHNOGRAPHER','TRANSLATOR','COMMUNITY_CUSTODIAN','AUTHOR'
    )),
    affiliation     VARCHAR(250),
    orcid_id        VARCHAR(40) UNIQUE,
    wikidata_qid    VARCHAR(32),
    bio_notes       TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Full 19-field Source Model + 6-Tier Priority + Multi-Layer Copyright Audit
CREATE TABLE sources (
    source_id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_code            VARCHAR(32) UNIQUE NOT NULL DEFAULT ('SRC-' || LPAD(nextval('seq_source_code')::TEXT, 6, '0')),
    priority_tier           source_priority_tier_enum NOT NULL,
    source_type             VARCHAR(80) NOT NULL, -- Clay Tablet, Papyrus, Manuscript, Oral Audio, Book, Journal Article, etc.
    title_en                VARCHAR(400) NOT NULL,
    original_title          VARCHAR(400),
    author_collector_id     UUID REFERENCES researchers(researcher_id),
    editor_name             VARCHAR(250),
    translator_name         VARCHAR(250),
    publication_date_text   VARCHAR(100),
    composition_date_range  INT4RANGE, -- BCE negative, CE positive
    manuscript_date_range   INT4RANGE,
    repository_name         VARCHAR(300), -- Museum, National Library, Oral Archive
    shelfmark_archive_id    VARCHAR(200),
    language_id             UUID REFERENCES languages(language_id),
    region_id               UUID REFERENCES geographic_regions(region_id),
    digital_url             TEXT,
    persistent_identifier   VARCHAR(150), -- DOI / ISBN / ISSN / ARK
    -- Separate Multi-Layer Copyright & Access Assessment (Page 15 & 48)
    original_text_copyright VARCHAR(120) NOT NULL DEFAULT 'UNKNOWN',
    translation_copyright   VARCHAR(120) NOT NULL DEFAULT 'NOT_APPLICABLE',
    scan_media_copyright    VARCHAR(120) NOT NULL DEFAULT 'NOT_APPLICABLE',
    access_license          VARCHAR(150),
    access_level            access_level_enum NOT NULL DEFAULT 'PUBLIC',
    community_consent       community_consent_enum NOT NULL DEFAULT 'NOT_APPLICABLE',
    reliability_notes       TEXT,
    evidence_grade          evidence_grade_enum NOT NULL DEFAULT 'U',
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_sources_tier_region ON sources (priority_tier, region_id);

-- Oral Audio/Video & Manuscript Scans in S3/R2 Object Storage
CREATE TABLE media_assets (
    media_id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id           UUID REFERENCES sources(source_id) ON DELETE SET NULL,
    media_type          VARCHAR(32) NOT NULL CHECK (media_type IN ('ORAL_AUDIO','ORAL_VIDEO','MANUSCRIPT_IMAGE','ARCHIVE_PDF','MAP_OVERLAY')),
    storage_object_key  TEXT NOT NULL, -- S3/R2 key (never raw public URL if restricted)
    mime_type           VARCHAR(100) NOT NULL,
    duration_seconds    INTEGER,
    recorded_at_text    VARCHAR(100),
    performer_credit    VARCHAR(250),
    access_level        access_level_enum NOT NULL DEFAULT 'PUBLIC',
    community_consent   community_consent_enum NOT NULL DEFAULT 'NOT_APPLICABLE',
    copyright_license   VARCHAR(150) NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================================
-- DOMAIN 7: NARRATIVE CORE (Strict 3-Tier: Family -> Variant -> Source Record)
-- ============================================================================
CREATE TABLE narrative_families (
    family_id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_code            VARCHAR(32) UNIQUE NOT NULL DEFAULT ('NAR-' || LPAD(nextval('seq_narrative_family_code')::TEXT, 6, '0')),
    canonical_title_en      VARCHAR(300) NOT NULL,
    summary_en              TEXT NOT NULL,
    earliest_estimated_origin INT4RANGE, -- e.g., [-3000, -2100]
    earliest_attestation_range INT4RANGE,
    periodo_uri             TEXT,
    wikidata_qid            VARCHAR(32),
    evidence_grade          evidence_grade_enum NOT NULL DEFAULT 'U',
    source_confidence       confidence_level_enum NOT NULL DEFAULT 'UNCERTAIN',
    chronological_confidence confidence_level_enum NOT NULL DEFAULT 'UNCERTAIN',
    research_status         record_workflow_enum NOT NULL DEFAULT 'DRAFT',
    ai_assisted             BOOLEAN NOT NULL DEFAULT FALSE,
    verified_by_researcher_id UUID REFERENCES researchers(researcher_id),
    summary_embedding       vector(1536), -- Semantic cross-lingual search via pgvector
    search_vector           TSVECTOR GENERATED ALWAYS AS (
        to_tsvector('english', coalesce(canonical_title_en, '') || ' ' || coalesce(summary_en, ''))
    ) STORED,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_families_fts ON narrative_families USING GIN (search_vector);

CREATE TABLE story_variants (
    variant_id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_code            VARCHAR(32) UNIQUE NOT NULL DEFAULT ('VAR-' || LPAD(nextval('seq_story_variant_code')::TEXT, 6, '0')),
    narrative_family_id     UUID NOT NULL REFERENCES narrative_families(family_id) ON DELETE RESTRICT,
    canonical_title_en      VARCHAR(300) NOT NULL,
    local_title             VARCHAR(300),
    original_language_id    UUID REFERENCES languages(language_id),
    original_script_id      UUID REFERENCES scripts(script_id),
    -- Textual Completeness & Missing Narrative Tracking (Page 20)
    text_completeness       text_completeness_enum NOT NULL DEFAULT 'SUMMARY_ONLY',
    documentation_status_note TEXT, -- Required explanation when LOST/REFERENCED/RECONSTRUCTED
    summary_en              TEXT NOT NULL,
    original_full_text      TEXT,   -- Preserved in native language/script if permitted
    is_reconstruction_warning BOOLEAN GENERATED ALWAYS AS (text_completeness = 'RECONSTRUCTED') STORED,
    -- Cultural, Geographic & Belief Context
    primary_community_id    UUID REFERENCES communities(community_id),
    primary_location_id     UUID REFERENCES locations(location_id),
    belief_status_code      VARCHAR(16) REFERENCES belief_statuses(belief_code),
    collector_id            UUID REFERENCES researchers(researcher_id),
    collection_date_text    VARCHAR(120),
    performance_context     TEXT,   -- Ritual season, oral performance setting, audience
    -- 6 Independent Temporal Layers (Pages 15-16 & 40)
    historical_period_label VARCHAR(200),
    periodo_uri             TEXT,
    local_calendar_date     VARCHAR(150),
    estimated_origin_range  INT4RANGE,
    oral_composition_range  INT4RANGE, -- Structured ancient oral composition (v1.1)
    earliest_written_range  INT4RANGE,
    earliest_oral_doc_range INT4RANGE,
    manuscript_date_range   INT4RANGE,
    publication_year        INTEGER,
    -- Structural & Narratology Annotations (Lévi-Strauss & Narratology)
    narratology_profile     JSONB NOT NULL DEFAULT '{}'::JSONB,
    structural_oppositions  TEXT[], -- e.g., ARRAY['Chaos vs. Order', 'Life vs. Death']
    variant_notes           TEXT,
    known_limitations       TEXT,
    -- Four Independent Confidence Dimensions + Evidence Grade (Pages 15 & 47)
    evidence_grade                  evidence_grade_enum NOT NULL DEFAULT 'U',
    source_confidence               confidence_level_enum NOT NULL DEFAULT 'UNCERTAIN',
    cultural_attribution_confidence confidence_level_enum NOT NULL DEFAULT 'UNCERTAIN',
    chronological_confidence        confidence_level_enum NOT NULL DEFAULT 'UNCERTAIN',
    -- Cultural Sovereignty, Consent & Access Rights (Page 48)
    access_level            access_level_enum NOT NULL DEFAULT 'PUBLIC',
    community_consent       community_consent_enum NOT NULL DEFAULT 'NOT_APPLICABLE',
    sacred_sensitive_flag   BOOLEAN NOT NULL DEFAULT FALSE,
    cultural_warning_note   TEXT,
    attribution_requirements TEXT,
    cultural_ownership_notes TEXT,
    -- Workflow Governance & AI Anti-Hallucination Tracking
    research_status         record_workflow_enum NOT NULL DEFAULT 'DRAFT',
    ai_assisted             BOOLEAN NOT NULL DEFAULT FALSE,
    created_by_researcher_id UUID REFERENCES researchers(researcher_id),
    verified_by_researcher_id UUID REFERENCES researchers(researcher_id),
    -- Search & Semantic Vectors
    summary_embedding       vector(1536),
    search_vector           TSVECTOR GENERATED ALWAYS AS (
        to_tsvector('english',
            coalesce(canonical_title_en, '') || ' ' ||
            coalesce(local_title, '') || ' ' ||
            coalesce(summary_en, '') || ' ' ||
            coalesce(variant_notes, '')
        )
    ) STORED,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    -- Hard Integrity Constraint: Reconstructed text must never be unmarked or lack explanation
    CONSTRAINT chk_reconstructed_note CHECK (
        text_completeness NOT IN ('RECONSTRUCTED','LOST_NARRATIVE','REFERENCED')
        OR (documentation_status_note IS NOT NULL AND length(trim(documentation_status_note)) > 0)
    )
);

CREATE INDEX idx_variants_family  ON story_variants (narrative_family_id);
CREATE INDEX idx_variants_status  ON story_variants (research_status, access_level);
CREATE INDEX idx_variants_fts     ON story_variants USING GIN (search_vector);
CREATE INDEX idx_variants_trgm    ON story_variants USING GIN (canonical_title_en gin_trgm_ops);

CREATE TABLE variant_alternative_titles (
    alt_title_id    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    variant_id      UUID NOT NULL REFERENCES story_variants(variant_id) ON DELETE CASCADE,
    title_text      VARCHAR(300) NOT NULL,
    language_id     UUID REFERENCES languages(language_id),
    script_id       UUID REFERENCES scripts(script_id),
    transliteration VARCHAR(300),
    title_kind      VARCHAR(50) DEFAULT 'ALTERNATIVE' -- NATIVE, SCHOLARLY, FOLK, ARCHAIC
);

CREATE TABLE variant_translations (
    translation_id  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    variant_id      UUID NOT NULL REFERENCES story_variants(variant_id) ON DELETE CASCADE,
    target_language_id UUID NOT NULL REFERENCES languages(language_id),
    translated_title VARCHAR(300),
    translated_summary TEXT,
    translated_full_text TEXT,
    translator_id   UUID REFERENCES researchers(researcher_id),
    source_id       UUID REFERENCES sources(source_id),
    translation_year INTEGER,
    copyright_status VARCHAR(120) NOT NULL DEFAULT 'UNKNOWN',
    access_level    access_level_enum NOT NULL DEFAULT 'PUBLIC',
    quality_notes   TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Many-to-Many Exact Provenance Citation Bridge (Page 44: exact Page/Folio/Section)
CREATE TABLE variant_sources (
    variant_source_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    variant_id      UUID NOT NULL REFERENCES story_variants(variant_id) ON DELETE CASCADE,
    source_id       UUID NOT NULL REFERENCES sources(source_id) ON DELETE RESTRICT,
    page_folio_section VARCHAR(200), -- e.g., "Tablet XI, lines 1-205" or "p. 42-48"
    citation_quote  TEXT,
    is_primary_attestation BOOLEAN NOT NULL DEFAULT FALSE,
    evidence_notes  TEXT,
    UNIQUE (variant_id, source_id, page_folio_section)
);


-- Direct Variant <-> Media Assets Bridge with Audio/Video Timestamps (Added in v1.1 Pilot Freeze)
CREATE TABLE variant_media_assets (
    variant_media_id    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    variant_id          UUID NOT NULL REFERENCES story_variants(variant_id) ON DELETE CASCADE,
    media_id            UUID NOT NULL REFERENCES media_assets(media_id) ON DELETE CASCADE,
    media_role          VARCHAR(64) NOT NULL DEFAULT 'ORAL_PERFORMANCE' CHECK (
        media_role IN ('ORAL_PERFORMANCE','MANUSCRIPT_WITNESS','RITUAL_CONTEXT','MAP_REFERENCE','ILLUSTRATION')
    ),
    start_timestamp_sec INTEGER CHECK (start_timestamp_sec IS NULL OR start_timestamp_sec >= 0),
    end_timestamp_sec   INTEGER CHECK (end_timestamp_sec IS NULL OR end_timestamp_sec >= 0),
    segment_notes       TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (variant_id, media_id, start_timestamp_sec),
    CHECK (end_timestamp_sec IS NULL OR start_timestamp_sec IS NULL OR end_timestamp_sec >= start_timestamp_sec)
);

CREATE INDEX idx_variant_media_variant ON variant_media_assets (variant_id);

-- Ordered Narrative Events per Variant (Distinct from Motifs! Page 45)
CREATE TABLE narrative_events (
    event_id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    variant_id      UUID NOT NULL REFERENCES story_variants(variant_id) ON DELETE CASCADE,
    sequence_number SMALLINT NOT NULL CHECK (sequence_number > 0),
    event_type_code VARCHAR(16) NOT NULL REFERENCES event_types(event_type_code),
    propp_function_code VARCHAR(16), -- Optional PROPP-01 .. PROPP-31
    description_en  TEXT NOT NULL,
    location_id     UUID REFERENCES locations(location_id),
    source_evidence VARCHAR(250),
    UNIQUE (variant_id, sequence_number)
);

-- Multi-Select Classification & Cultural Bridge Tables (Zero Comma-Separated Fields!)
CREATE TABLE variant_genres (
    variant_id      UUID NOT NULL REFERENCES story_variants(variant_id) ON DELETE CASCADE,
    genre_id        UUID NOT NULL REFERENCES genres(genre_id) ON DELETE RESTRICT,
    is_primary      BOOLEAN NOT NULL DEFAULT FALSE,
    PRIMARY KEY (variant_id, genre_id)
);

CREATE TABLE variant_themes (
    variant_id      UUID NOT NULL REFERENCES story_variants(variant_id) ON DELETE CASCADE,
    theme_id        UUID NOT NULL REFERENCES themes(theme_id) ON DELETE RESTRICT,
    PRIMARY KEY (variant_id, theme_id)
);

CREATE TABLE variant_motifs (
    variant_id      UUID NOT NULL REFERENCES story_variants(variant_id) ON DELETE CASCADE,
    motif_id        UUID NOT NULL REFERENCES motifs(motif_id) ON DELETE RESTRICT,
    confidence      confidence_level_enum NOT NULL DEFAULT 'HIGH',
    evidence_note   TEXT,
    PRIMARY KEY (variant_id, motif_id)
);

CREATE TABLE event_motifs (
    event_id        UUID NOT NULL REFERENCES narrative_events(event_id) ON DELETE CASCADE,
    motif_id        UUID NOT NULL REFERENCES motifs(motif_id) ON DELETE RESTRICT,
    PRIMARY KEY (event_id, motif_id)
);

CREATE TABLE variant_communities (
    variant_id      UUID NOT NULL REFERENCES story_variants(variant_id) ON DELETE CASCADE,
    community_id    UUID NOT NULL REFERENCES communities(community_id) ON DELETE RESTRICT,
    attribution_role VARCHAR(64) NOT NULL DEFAULT 'ORIGIN_OR_TRANSMITTER',
    PRIMARY KEY (variant_id, community_id)
);

CREATE TABLE variant_religious_traditions (
    variant_id      UUID NOT NULL REFERENCES story_variants(variant_id) ON DELETE CASCADE,
    tradition_id    UUID NOT NULL REFERENCES religious_traditions(tradition_id) ON DELETE RESTRICT,
    belief_status_code VARCHAR(16) REFERENCES belief_statuses(belief_code),
    PRIMARY KEY (variant_id, tradition_id)
);

CREATE TABLE variant_locations (
    variant_id      UUID NOT NULL REFERENCES story_variants(variant_id) ON DELETE CASCADE,
    location_id     UUID NOT NULL REFERENCES locations(location_id) ON DELETE RESTRICT,
    location_role   VARCHAR(64) NOT NULL DEFAULT 'NARRATIVE_SETTING', -- SETTING, ORIGIN_PLACE, COLLECTION_SITE
    PRIMARY KEY (variant_id, location_id, location_role)
);

-- ============================================================================
-- DOMAIN 8: CHARACTERS & CREATURES (Independent Cultural Identity Preserved!)
-- ============================================================================
CREATE TABLE characters (
    character_id    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_code    VARCHAR(32) UNIQUE NOT NULL DEFAULT ('CHR-' || LPAD(nextval('seq_character_code')::TEXT, 6, '0')),
    canonical_name_en VARCHAR(200) NOT NULL,
    native_name     VARCHAR(200),
    character_category VARCHAR(16) NOT NULL CHECK (
        character_category IN ('CHR-01','CHR-02','CHR-03','CHR-04','CHR-05','CHR-06','CHR-07')
    ),
    subtype_label   VARCHAR(120),
    primary_community_id UUID REFERENCES communities(community_id),
    primary_tradition_id UUID REFERENCES religious_traditions(tradition_id),
    language_id     UUID REFERENCES languages(language_id),
    gender_aspect   VARCHAR(80),
    attributes_json JSONB NOT NULL DEFAULT '{}'::JSONB, -- Domains, symbols, powers, epithets
    description_en  TEXT,
    wikidata_qid    VARCHAR(32),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE character_alternative_names (
    alt_name_id     UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    character_id    UUID NOT NULL REFERENCES characters(character_id) ON DELETE CASCADE,
    name_text       VARCHAR(200) NOT NULL,
    language_id     UUID REFERENCES languages(language_id),
    name_kind       VARCHAR(64) DEFAULT 'EPITHET_OR_VARIANT'
);

CREATE TABLE character_relationships (
    rel_id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_character_id UUID NOT NULL REFERENCES characters(character_id) ON DELETE CASCADE,
    target_character_id UUID NOT NULL REFERENCES characters(character_id) ON DELETE CASCADE,
    relationship_label VARCHAR(100) NOT NULL, -- PARENT_OF, CONSORT_OF, ADVERSARY_OF, CULTURAL_PARALLELS
    confidence      confidence_level_enum NOT NULL DEFAULT 'HIGH',
    notes           TEXT,
    CHECK (source_character_id <> target_character_id)
);

CREATE TABLE variant_characters (
    variant_id      UUID NOT NULL REFERENCES story_variants(variant_id) ON DELETE CASCADE,
    character_id    UUID NOT NULL REFERENCES characters(character_id) ON DELETE RESTRICT,
    narrative_role  VARCHAR(100) NOT NULL, -- PROTAGONIST, ANTAGONIST, DONOR, HELPER, DEITY, TRICKSTER
    propp_sphere    VARCHAR(64),
    role_notes      TEXT,
    PRIMARY KEY (variant_id, character_id, narrative_role)
);

CREATE TABLE event_characters (
    event_id        UUID NOT NULL REFERENCES narrative_events(event_id) ON DELETE CASCADE,
    character_id    UUID NOT NULL REFERENCES characters(character_id) ON DELETE RESTRICT,
    action_role     VARCHAR(100),
    PRIMARY KEY (event_id, character_id)
);

-- ============================================================================
-- DOMAIN 9: COMPARATIVE ANALYSIS, VARIANT DIVERGENCES & HYPOTHESES
-- ============================================================================
-- 6-Axis Non-Judgmental Variant Divergence Log (Page 20)
CREATE TABLE variant_divergences (
    divergence_id   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    variant_a_id    UUID NOT NULL REFERENCES story_variants(variant_id) ON DELETE CASCADE,
    variant_b_id    UUID NOT NULL REFERENCES story_variants(variant_id) ON DELETE CASCADE,
    divergence_axis divergence_axis_enum NOT NULL,
    summary_en      TEXT NOT NULL,
    variant_a_detail TEXT NOT NULL,
    variant_b_detail TEXT NOT NULL,
    researcher_id   UUID REFERENCES researchers(researcher_id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (variant_a_id <> variant_b_id)
);

-- Connections & Evidence-Based Hypotheses with Mandatory Uncertainty & Counter-Evidence (Pages 12 & 45-46)
CREATE TABLE narrative_connections_hypotheses (
    connection_id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_code            VARCHAR(32) UNIQUE NOT NULL DEFAULT ('CON-' || LPAD(nextval('seq_connection_code')::TEXT, 6, '0')),
    source_variant_id       UUID NOT NULL REFERENCES story_variants(variant_id) ON DELETE CASCADE,
    target_variant_id       UUID NOT NULL REFERENCES story_variants(variant_id) ON DELETE CASCADE,
    relationship_type       relationship_type_enum NOT NULL,
    origin_explanation      origin_explanation_enum NOT NULL DEFAULT 'UNDETERMINED',
    hypothesis_statement    TEXT NOT NULL,
    supporting_evidence     TEXT NOT NULL,
    contradicting_evidence  TEXT, -- Explicit space for scholarly dissent & counter-arguments
    researcher_id           UUID REFERENCES researchers(researcher_id),
    relationship_confidence confidence_level_enum NOT NULL DEFAULT 'UNCERTAIN',
    review_status           record_workflow_enum NOT NULL DEFAULT 'DRAFT',
    is_similarity_only_flag BOOLEAN NOT NULL DEFAULT FALSE, -- Guards against equating similarity with common origin
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (source_variant_id <> target_variant_id)
);

CREATE TABLE hypothesis_sources (
    hypothesis_source_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    connection_id   UUID NOT NULL REFERENCES narrative_connections_hypotheses(connection_id) ON DELETE CASCADE,
    source_id       UUID NOT NULL REFERENCES sources(source_id) ON DELETE RESTRICT,
    stance          VARCHAR(20) NOT NULL CHECK (stance IN ('SUPPORTING','CONTRADICTING','NEUTRAL')),
    page_reference  VARCHAR(150),
    notes           TEXT
);

-- ============================================================================
-- DOMAIN 10: GOVERNANCE, IMMUTABLE AUDIT LOG, ACCESS REQUESTS & RESEARCH GAPS
-- ============================================================================
CREATE TABLE audit_change_logs (
    log_id          BIGSERIAL PRIMARY KEY,
    table_name      VARCHAR(100) NOT NULL,
    record_id       UUID NOT NULL,
    action_type     VARCHAR(20) NOT NULL CHECK (action_type IN ('INSERT','UPDATE','STATUS_CHANGE','DELETE')),
    old_status      record_workflow_enum,
    new_status      record_workflow_enum,
    changed_by      UUID REFERENCES researchers(researcher_id),
    changed_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    change_reason   TEXT,
    diff_payload    JSONB
);

CREATE INDEX idx_audit_record ON audit_change_logs (table_name, record_id, changed_at DESC);

-- Community Sovereignty: Removal or Access Review Requests (Page 48)
CREATE TABLE access_review_requests (
    request_id      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    target_entity_type VARCHAR(32) NOT NULL CHECK (target_entity_type IN ('STORY_VARIANT','SOURCE','MEDIA_ASSET')),
    target_entity_id UUID NOT NULL,
    requester_name  VARCHAR(200) NOT NULL,
    community_affiliation VARCHAR(250),
    request_type    VARCHAR(40) NOT NULL CHECK (request_type IN ('RESTRICT_ACCESS','ADD_WARNING','CORRECT_METADATA','WITHDRAW_RECORD')),
    request_details TEXT NOT NULL,
    request_status  VARCHAR(32) NOT NULL DEFAULT 'OPEN' CHECK (request_status IN ('OPEN','UNDER_REVIEW','APPROVED_APPLIED','DECLINED_WITH_NOTE')),
    resolution_notes TEXT,
    submitted_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at     TIMESTAMPTZ
);

-- Explicit Research Gap Registry (Section 12d & Page 21)
CREATE TABLE research_gaps (
    gap_id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    region_id       UUID REFERENCES geographic_regions(region_id),
    community_id    UUID REFERENCES communities(community_id),
    tradition_id    UUID REFERENCES religious_traditions(tradition_id),
    gap_category    VARCHAR(64) NOT NULL CHECK (gap_category IN (
        'UNEXAMINED_ARCHIVE','MISSING_ORAL_RECORDS','UNDER_REPRESENTED_GENRE',
        'LANGUAGE_TRANSLATION_NEEDED','COPYRIGHT_BLOCKED','SCHOLAR_OUTREACH_NEEDED'
    )),
    severity        VARCHAR(16) NOT NULL DEFAULT 'MEDIUM' CHECK (severity IN ('CRITICAL','HIGH','MEDIUM','LOW')),
    description     TEXT NOT NULL,
    is_resolved     BOOLEAN NOT NULL DEFAULT FALSE,
    identified_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at     TIMESTAMPTZ
);

-- ============================================================================
-- GOVERNANCE GUARDRAIL TRIGGER (Enforces Non-Negotiable Principle #1 + AI Gate)
-- ============================================================================
CREATE OR REPLACE FUNCTION enforce_variant_publication_governance()
RETURNS TRIGGER AS $$
DECLARE
    v_source_count INTEGER;
BEGIN
    IF NEW.research_status = 'PUBLISHED' THEN
        -- Rule 1: AI-assisted records MUST have human verification before publishing
        IF NEW.ai_assisted = TRUE AND NEW.verified_by_researcher_id IS NULL THEN
            RAISE EXCEPTION 'Governance Violation: AI-assisted variant % cannot be PUBLISHED without human verified_by_researcher_id.', NEW.project_code;
        END IF;

        -- Rule 2: Non-Negotiable Principle #1 (Source provenance or explicit missing-text note)
        SELECT COUNT(*) INTO v_source_count
        FROM variant_sources
        WHERE variant_id = NEW.variant_id;

        IF v_source_count = 0 AND (NEW.documentation_status_note IS NULL OR length(trim(NEW.documentation_status_note)) = 0) THEN
            RAISE EXCEPTION 'Governance Violation (Principle 1): Variant % cannot be PUBLISHED without a linked Source or explicit documentation_status_note.', NEW.project_code;
        END IF;
    END IF;

    NEW.updated_at := NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_enforce_variant_publication_governance
BEFORE INSERT OR UPDATE ON story_variants
FOR EACH ROW
EXECUTE FUNCTION enforce_variant_publication_governance();

-- ============================================================================
-- ANALYTICAL & DASHBOARD VIEWS (9 Global Coverage KPIs + Lean Knowledge Graph)
-- ============================================================================

-- View 1: All 9 Global Coverage Dashboard KPIs (Page 21)
CREATE OR REPLACE VIEW vw_global_coverage_kpis AS
SELECT
    (SELECT COUNT(*) FROM communities) AS cultures_identified,
    (SELECT COUNT(*) FROM sources) AS sources_catalogued,
    (SELECT COUNT(*) FROM narrative_families) AS narratives_collected,
    (SELECT COUNT(*) FROM story_variants) AS variants_documented,
    (SELECT COUNT(*) FROM motifs) AS motifs_indexed,
    (SELECT COUNT(DISTINCT original_language_id) FROM story_variants WHERE original_language_id IS NOT NULL) AS languages_covered,
    (SELECT COUNT(*) FROM sources WHERE priority_tier IN ('PRIMARY_TEXT_MANUSCRIPT','ARCHAEOLOGICAL_EPIGRAPHIC')) AS primary_sources,
    (SELECT COUNT(*) FROM research_gaps WHERE is_resolved = FALSE) AS open_research_gaps,
    (SELECT COUNT(*) FROM story_variants WHERE research_status IN ('SOURCE_VERIFIED','METADATA_REVIEWED','SCHOLARLY_REVIEWED','PUBLISHED')) AS verified_records;

-- View 2: Regional Coverage Anti-Bias Matrix (12 Regions)
CREATE OR REPLACE VIEW vw_regional_coverage_matrix AS
SELECT
    r.region_code,
    r.name_en AS region_name,
    COUNT(DISTINCT c.community_id) AS communities_count,
    COUNT(DISTINCT sv.variant_id) AS variants_count,
    COUNT(DISTINCT s.source_id) AS sources_count,
    COUNT(DISTINCT s.source_id) FILTER (WHERE s.priority_tier = 'ORAL_ETHNOGRAPHIC_ARCHIVE') AS oral_sources_count,
    COUNT(DISTINCT rg.gap_id) FILTER (WHERE rg.is_resolved = FALSE) AS open_gaps_count
FROM geographic_regions r
LEFT JOIN cultural_spheres cs ON cs.region_id = r.region_id
LEFT JOIN communities c ON c.sphere_id = cs.sphere_id
LEFT JOIN story_variants sv ON sv.primary_community_id = c.community_id
LEFT JOIN sources s ON s.region_id = r.region_id
LEFT JOIN research_gaps rg ON rg.region_id = r.region_id
GROUP BY r.region_code, r.name_en
ORDER BY r.region_code;

-- View 3: Unified Lean Knowledge Graph Edge View (PostgreSQL Graph Layer -> Neo4j-ready)
CREATE OR REPLACE VIEW vw_knowledge_graph_edges AS
SELECT 'STORY_VARIANT'::TEXT AS source_type, vm.variant_id AS source_id,
       'HAS_MOTIF'::TEXT AS edge_type, 'MOTIF'::TEXT AS target_type, vm.motif_id AS target_id,
       vm.confidence::TEXT AS confidence
FROM variant_motifs vm
UNION ALL
SELECT 'STORY_VARIANT', vc.variant_id, 'FEATURES_CHARACTER', 'CHARACTER', vc.character_id, 'HIGH'
FROM variant_characters vc
UNION ALL
SELECT 'STORY_VARIANT', vs.variant_id, 'ATTESTED_IN_SOURCE', 'SOURCE', vs.source_id, 'HIGH'
FROM variant_sources vs
UNION ALL
SELECT 'STORY_VARIANT', sv.variant_id, 'BELONGS_TO_COMMUNITY', 'COMMUNITY', sv.primary_community_id, sv.cultural_attribution_confidence::TEXT
FROM story_variants sv WHERE sv.primary_community_id IS NOT NULL
UNION ALL
SELECT 'STORY_VARIANT', h.source_variant_id, h.relationship_type::TEXT, 'STORY_VARIANT', h.target_variant_id, h.relationship_confidence::TEXT
FROM narrative_connections_hypotheses h;

COMMIT;
