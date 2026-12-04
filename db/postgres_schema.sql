-- Global Myth Atlas v1.0 — Production PostgreSQL + PostGIS Schema
-- Implements Section 6 & 7 of the Executive & Architecture Document.

CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE locations (
    location_id VARCHAR(32) PRIMARY KEY,
    place_name TEXT NOT NULL,
    historical_name TEXT,
    modern_name TEXT,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    geom GEOGRAPHY(POINT, 4326),
    geographic_region TEXT NOT NULL,
    country TEXT,
    historical_territory TEXT,
    geographic_notes TEXT
);

CREATE TABLE languages (
    language_id VARCHAR(32) PRIMARY KEY,
    language_name TEXT NOT NULL,
    native_name TEXT,
    language_family TEXT NOT NULL,
    language_branch TEXT,
    historical_or_living VARCHAR(20) DEFAULT 'historical',
    writing_system TEXT,
    language_period TEXT,
    language_identifiers TEXT
);

CREATE TABLE cultures (
    culture_id VARCHAR(32) PRIMARY KEY,
    name TEXT NOT NULL,
    alternative_names TEXT[],
    self_designation TEXT,
    geographic_region TEXT NOT NULL,
    historical_period TEXT,
    associated_languages TEXT[],
    associated_traditions TEXT[],
    cultural_notes TEXT,
    certainty_level CHAR(1) DEFAULT 'A'
);

CREATE TABLE traditions (
    tradition_id VARCHAR(32) PRIMARY KEY,
    name TEXT NOT NULL,
    tradition_type TEXT NOT NULL,
    parent_tradition VARCHAR(32) REFERENCES traditions(tradition_id),
    geographic_distribution TEXT,
    historical_period TEXT,
    living_or_historical VARCHAR(20) DEFAULT 'historical',
    description TEXT,
    community_notes TEXT
);

CREATE TABLE sources (
    source_id VARCHAR(32) PRIMARY KEY,
    title TEXT NOT NULL,
    author TEXT,
    editor TEXT,
    translator TEXT,
    source_type TEXT NOT NULL,
    original_language TEXT,
    publication_date TEXT,
    composition_date TEXT,
    edition TEXT,
    volume TEXT,
    page_or_section TEXT,
    repository TEXT,
    stable_url TEXT,
    doi_or_identifier TEXT,
    access_date DATE,
    copyright_status TEXT DEFAULT 'مالکیت عمومی',
    source_reliability_notes TEXT
);

CREATE TABLE stories (
    story_id VARCHAR(32) PRIMARY KEY,
    canonical_title TEXT NOT NULL,
    en_title TEXT,
    alternative_titles TEXT[],
    thematic_category TEXT NOT NULL,
    short_description TEXT NOT NULL,
    long_summary TEXT,
    primary_genre TEXT DEFAULT 'اسطوره',
    narrative_scope TEXT,
    cultural_context TEXT,
    earliest_known_attestation TEXT,
    proposed_origin_period TEXT,
    research_status TEXT DEFAULT 'در حال تحلیل',
    visibility VARCHAR(20) DEFAULT 'public',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE story_variants (
    variant_id VARCHAR(32) PRIMARY KEY,
    story_id VARCHAR(32) NOT NULL REFERENCES stories(story_id) ON DELETE CASCADE,
    original_title TEXT,
    original_language TEXT,
    translated_title TEXT NOT NULL,
    culture_id VARCHAR(32) REFERENCES cultures(culture_id),
    tradition_id VARCHAR(32) REFERENCES traditions(tradition_id),
    location_id VARCHAR(32) REFERENCES locations(location_id),
    language_id VARCHAR(32) REFERENCES languages(language_id),
    source_id VARCHAR(32) REFERENCES sources(source_id),
    narrator_or_author TEXT,
    recording_date TEXT,
    estimated_composition_year INTEGER,
    estimated_composition_date TEXT,
    oral_tradition_note TEXT,
    hero_role TEXT,
    antagonist_role TEXT,
    weapon_or_method TEXT,
    outcome_summary TEXT,
    documented_level_1 TEXT NOT NULL,
    interpretation_level_2 TEXT,
    hypothesis_level_3 TEXT,
    confidence_level CHAR(1) DEFAULT 'B',
    completeness TEXT DEFAULT 'خلاصه تحلیلی',
    provenance TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE motifs (
    motif_id VARCHAR(32) PRIMARY KEY,
    canonical_label TEXT NOT NULL,
    description TEXT,
    motif_category TEXT NOT NULL,
    motif_subcategory TEXT,
    motif_definition TEXT,
    inclusion_criteria TEXT,
    exclusion_criteria TEXT,
    related_motifs TEXT[],
    classification_system TEXT DEFAULT 'GMA / Stith Thompson',
    external_identifier TEXT
);

CREATE TABLE variant_motifs (
    variant_id VARCHAR(32) REFERENCES story_variants(variant_id) ON DELETE CASCADE,
    motif_id VARCHAR(32) REFERENCES motifs(motif_id) ON DELETE CASCADE,
    notes TEXT,
    PRIMARY KEY (variant_id, motif_id)
);

CREATE TABLE characters (
    character_id VARCHAR(32) PRIMARY KEY,
    canonical_name TEXT NOT NULL,
    original_name TEXT,
    alternative_names TEXT[],
    entity_type TEXT NOT NULL,
    culture_id VARCHAR(32) REFERENCES cultures(culture_id),
    tradition_id VARCHAR(32) REFERENCES traditions(tradition_id),
    roles TEXT,
    attributes TEXT,
    relationships TEXT,
    first_known_attestation TEXT,
    notes TEXT
);

CREATE TABLE variant_characters (
    variant_id VARCHAR(32) REFERENCES story_variants(variant_id) ON DELETE CASCADE,
    character_id VARCHAR(32) REFERENCES characters(character_id) ON DELETE CASCADE,
    role_in_variant TEXT,
    PRIMARY KEY (variant_id, character_id)
);

CREATE TABLE hypotheses (
    hypothesis_id VARCHAR(32) PRIMARY KEY,
    story_id VARCHAR(32) REFERENCES stories(story_id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    hypothesis_type TEXT NOT NULL,
    claim TEXT NOT NULL,
    related_stories TEXT[],
    assumptions TEXT,
    method TEXT,
    confidence_level CHAR(1) DEFAULT 'C',
    status TEXT DEFAULT 'در حال بررسی',
    author_or_researcher TEXT,
    review_date DATE
);

CREATE TABLE evidences (
    evidence_id VARCHAR(32) PRIMARY KEY,
    hypothesis_id VARCHAR(32) NOT NULL REFERENCES hypotheses(hypothesis_id) ON DELETE CASCADE,
    source_id VARCHAR(32) REFERENCES sources(source_id),
    evidence_type TEXT NOT NULL,
    observation TEXT NOT NULL,
    argument TEXT,
    supports_or_challenges VARCHAR(16) NOT NULL CHECK (supports_or_challenges IN ('supports', 'challenges')),
    limitations TEXT,
    confidence CHAR(1) DEFAULT 'B',
    researcher_notes TEXT
);

CREATE TABLE connections (
    connection_id VARCHAR(32) PRIMARY KEY,
    story_id VARCHAR(32) REFERENCES stories(story_id) ON DELETE CASCADE,
    source_variant_id VARCHAR(32) NOT NULL REFERENCES story_variants(variant_id) ON DELETE CASCADE,
    target_variant_id VARCHAR(32) NOT NULL REFERENCES story_variants(variant_id) ON DELETE CASCADE,
    relationship_type VARCHAR(24) NOT NULL CHECK (relationship_type IN ('common_origin', 'diffusion', 'independent')),
    connection_description TEXT NOT NULL,
    evidence_ids TEXT[],
    confidence_level CHAR(1) DEFAULT 'C',
    status TEXT DEFAULT 'موقت'
);

CREATE TABLE citations (
    citation_id VARCHAR(32) PRIMARY KEY,
    source_id VARCHAR(32) NOT NULL REFERENCES sources(source_id) ON DELETE CASCADE,
    variant_id VARCHAR(32) REFERENCES story_variants(variant_id) ON DELETE CASCADE,
    page TEXT,
    line TEXT,
    chapter TEXT,
    tablet_or_inscription TEXT,
    paragraph TEXT,
    quotation TEXT,
    paraphrase TEXT,
    claim_id TEXT
);

CREATE TABLE research_projects (
    research_id VARCHAR(32) PRIMARY KEY,
    title TEXT NOT NULL,
    research_question TEXT NOT NULL,
    scope TEXT,
    methods TEXT,
    selected_stories TEXT[],
    researcher TEXT,
    status TEXT DEFAULT 'فعال',
    start_date DATE,
    completion_date DATE,
    findings TEXT,
    unresolved_questions TEXT
);

-- Full-text search indexes
CREATE INDEX idx_stories_fts ON stories USING GIN (to_tsvector('simple', canonical_title || ' ' || short_description));
CREATE INDEX idx_variants_fts ON story_variants USING GIN (to_tsvector('simple', translated_title || ' ' || documented_level_1));
CREATE INDEX idx_locations_geom ON locations USING GIST (geom);
