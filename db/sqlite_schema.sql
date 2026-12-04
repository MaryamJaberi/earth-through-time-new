-- Global Myth Atlas v1.0 — Local SQLite Schema (14 Core Entities + Junction Tables)
-- Faithfully implements Section 7 of the Executive & Architecture Document.

PRAGMA foreign_keys = ON;

-- 1. Location (موقعیت جغرافیایی)
CREATE TABLE IF NOT EXISTS locations (
    location_id TEXT PRIMARY KEY,
    place_name TEXT NOT NULL,
    historical_name TEXT,
    modern_name TEXT,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    geographic_region TEXT NOT NULL,
    country TEXT,
    historical_territory TEXT,
    geographic_notes TEXT
);

-- 2. Language (زبان)
CREATE TABLE IF NOT EXISTS languages (
    language_id TEXT PRIMARY KEY,
    language_name TEXT NOT NULL,
    native_name TEXT,
    language_family TEXT NOT NULL,
    language_branch TEXT,
    historical_or_living TEXT DEFAULT 'historical',
    writing_system TEXT,
    language_period TEXT,
    language_identifiers TEXT
);

-- 3. Culture (فرهنگ و تمدن)
CREATE TABLE IF NOT EXISTS cultures (
    culture_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    alternative_names TEXT,
    self_designation TEXT,
    geographic_region TEXT NOT NULL,
    historical_period TEXT,
    associated_languages TEXT,
    associated_traditions TEXT,
    cultural_notes TEXT,
    certainty_level TEXT DEFAULT 'A'
);

-- 4. Tradition (سنت فرهنگی یا دینی)
CREATE TABLE IF NOT EXISTS traditions (
    tradition_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    tradition_type TEXT NOT NULL,
    parent_tradition TEXT,
    geographic_distribution TEXT,
    historical_period TEXT,
    living_or_historical TEXT DEFAULT 'historical',
    description TEXT,
    community_notes TEXT
);

-- 5. Source (منبع)
CREATE TABLE IF NOT EXISTS sources (
    source_id TEXT PRIMARY KEY,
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
    access_date TEXT,
    copyright_status TEXT DEFAULT 'مالکیت عمومی',
    source_reliability_notes TEXT
);

-- 6. Story (داستان / پرونده موضوعی اصلی)
CREATE TABLE IF NOT EXISTS stories (
    story_id TEXT PRIMARY KEY,
    canonical_title TEXT NOT NULL,
    en_title TEXT,
    alternative_titles TEXT,
    thematic_category TEXT NOT NULL,
    short_description TEXT NOT NULL,
    long_summary TEXT,
    primary_genre TEXT DEFAULT 'اسطوره',
    narrative_scope TEXT,
    cultural_context TEXT,
    earliest_known_attestation TEXT,
    proposed_origin_period TEXT,
    research_status TEXT DEFAULT 'در حال تحلیل',
    visibility TEXT DEFAULT 'public',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- 7. StoryVariant (نسخه داستان در یک تمدن و منبع مشخص)
CREATE TABLE IF NOT EXISTS story_variants (
    variant_id TEXT PRIMARY KEY,
    story_id TEXT NOT NULL REFERENCES stories(story_id) ON DELETE CASCADE,
    original_title TEXT,
    original_language TEXT,
    translated_title TEXT NOT NULL,
    culture_id TEXT REFERENCES cultures(culture_id),
    tradition_id TEXT REFERENCES traditions(tradition_id),
    location_id TEXT REFERENCES locations(location_id),
    language_id TEXT REFERENCES languages(language_id),
    source_id TEXT REFERENCES sources(source_id),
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
    confidence_level TEXT DEFAULT 'B',
    completeness TEXT DEFAULT 'خلاصه تحلیلی',
    provenance TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- 8. Motif (موتیف / عنصر روایی تکرارشونده)
CREATE TABLE IF NOT EXISTS motifs (
    motif_id TEXT PRIMARY KEY,
    canonical_label TEXT NOT NULL,
    description TEXT,
    motif_category TEXT NOT NULL,
    motif_subcategory TEXT,
    motif_definition TEXT,
    inclusion_criteria TEXT,
    exclusion_criteria TEXT,
    related_motifs TEXT,
    classification_system TEXT DEFAULT 'GMA / Stith Thompson',
    external_identifier TEXT
);

-- Many-to-Many: Variant <-> Motif
CREATE TABLE IF NOT EXISTS variant_motifs (
    variant_id TEXT NOT NULL REFERENCES story_variants(variant_id) ON DELETE CASCADE,
    motif_id TEXT NOT NULL REFERENCES motifs(motif_id) ON DELETE CASCADE,
    notes TEXT,
    PRIMARY KEY (variant_id, motif_id)
);

-- 9. Character (شخصیت، خدا، قهرمان یا هیولا)
CREATE TABLE IF NOT EXISTS characters (
    character_id TEXT PRIMARY KEY,
    canonical_name TEXT NOT NULL,
    original_name TEXT,
    alternative_names TEXT,
    entity_type TEXT NOT NULL,
    culture_id TEXT REFERENCES cultures(culture_id),
    tradition_id TEXT REFERENCES traditions(tradition_id),
    roles TEXT,
    attributes TEXT,
    relationships TEXT,
    first_known_attestation TEXT,
    notes TEXT
);

-- Many-to-Many: Variant <-> Character
CREATE TABLE IF NOT EXISTS variant_characters (
    variant_id TEXT NOT NULL REFERENCES story_variants(variant_id) ON DELETE CASCADE,
    character_id TEXT NOT NULL REFERENCES characters(character_id) ON DELETE CASCADE,
    role_in_variant TEXT,
    PRIMARY KEY (variant_id, character_id)
);

-- 10. Hypothesis (فرضیه پژوهشی)
CREATE TABLE IF NOT EXISTS hypotheses (
    hypothesis_id TEXT PRIMARY KEY,
    story_id TEXT REFERENCES stories(story_id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    hypothesis_type TEXT NOT NULL,
    claim TEXT NOT NULL,
    related_stories TEXT,
    assumptions TEXT,
    method TEXT,
    confidence_level TEXT DEFAULT 'C',
    status TEXT DEFAULT 'در حال بررسی',
    author_or_researcher TEXT DEFAULT 'تیم پژوهشی Global Myth Atlas',
    review_date TEXT
);

-- 11. Evidence (شواهد موافق و مخالف)
CREATE TABLE IF NOT EXISTS evidences (
    evidence_id TEXT PRIMARY KEY,
    hypothesis_id TEXT NOT NULL REFERENCES hypotheses(hypothesis_id) ON DELETE CASCADE,
    source_id TEXT REFERENCES sources(source_id),
    evidence_type TEXT NOT NULL,
    observation TEXT NOT NULL,
    argument TEXT,
    supports_or_challenges TEXT NOT NULL CHECK (supports_or_challenges IN ('supports', 'challenges')),
    limitations TEXT,
    confidence TEXT DEFAULT 'B',
    researcher_notes TEXT
);

-- 12. Connection (ارتباط میان دو نسخه روایت)
CREATE TABLE IF NOT EXISTS connections (
    connection_id TEXT PRIMARY KEY,
    story_id TEXT REFERENCES stories(story_id) ON DELETE CASCADE,
    source_variant_id TEXT NOT NULL REFERENCES story_variants(variant_id) ON DELETE CASCADE,
    target_variant_id TEXT NOT NULL REFERENCES story_variants(variant_id) ON DELETE CASCADE,
    relationship_type TEXT NOT NULL CHECK (relationship_type IN ('common_origin', 'diffusion', 'independent')),
    connection_description TEXT NOT NULL,
    evidence_ids TEXT,
    confidence_level TEXT DEFAULT 'C',
    status TEXT DEFAULT 'موقت'
);

-- 13. Citation (استناد دقیق به صفحه/لوح/بند)
CREATE TABLE IF NOT EXISTS citations (
    citation_id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES sources(source_id) ON DELETE CASCADE,
    variant_id TEXT REFERENCES story_variants(variant_id) ON DELETE CASCADE,
    page TEXT,
    line TEXT,
    chapter TEXT,
    tablet_or_inscription TEXT,
    paragraph TEXT,
    quotation TEXT,
    paraphrase TEXT,
    claim_id TEXT
);

-- 14. ResearchProject (پرونده تحقیق / پایلوت)
CREATE TABLE IF NOT EXISTS research_projects (
    research_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    research_question TEXT NOT NULL,
    scope TEXT,
    methods TEXT,
    selected_stories TEXT,
    researcher TEXT,
    status TEXT DEFAULT 'فعال',
    start_date TEXT,
    completion_date TEXT,
    findings TEXT,
    unresolved_questions TEXT
);
