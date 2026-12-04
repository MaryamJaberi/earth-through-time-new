-- ============================================================================
-- MIGRATION 001: Database Schema v1.0 -> v1.1 (Gate 4 Pilot QA Freeze)
-- Driven by empirical findings documented in Pilot_QA_and_Comparative_Report_v1.0.md:
--   1. Add DIV-07 (Performance & Ritual Context Differences) to divergence_axis_enum
--   2. Add oral_composition_range INT4RANGE to story_variants (separating ancient
--      structured oral composition such as Rigveda/Avesta from physical writing)
--   3. Add variant_media_assets M:N bridge table with start/end audio timestamps
--      for multi-story oral fieldwork recordings
-- ============================================================================

BEGIN;

-- 1. Extend divergence_axis_enum with DIV-07
ALTER TYPE divergence_axis_enum ADD VALUE IF NOT EXISTS 'DIV-07';

-- 2. Add 7th independent temporal layer: ancient/structured oral composition range
ALTER TABLE story_variants
    ADD COLUMN IF NOT EXISTS oral_composition_range INT4RANGE;

COMMENT ON COLUMN story_variants.oral_composition_range IS
    'Period of structured oral composition (e.g., Vedic/Avestan/Homeric/Polynesian) distinct from earliest_written_range and modern fieldwork earliest_oral_doc_range.';

-- 3. Add direct variant <-> media_assets bridge with exact audio/video timestamps
CREATE TABLE IF NOT EXISTS variant_media_assets (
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

CREATE INDEX IF NOT EXISTS idx_variant_media_variant ON variant_media_assets (variant_id);

COMMIT;
