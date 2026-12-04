-- ============================================================================
-- PILOT VALIDATION SEED SAMPLES (Phase 2 — T2.5 Architecture Verification)
-- Demonstrates:
--   1. Strict 3-tier Family -> Variant -> Source separation (Great Flood NAR-000001)
--   2. Four distinct cultural variants (Mesopotamian, Biblical, South Asian, Greek)
--   3. Belief-status separation (BEL-01 Sacred Scripture vs BEL-07 Historical)
--   4. Missing/Lost Narrative record (LOST_NARRATIVE with mandatory status note)
--   5. 6-Axis Variant Divergence record (non-judgmental comparison)
--   6. Evidence-weighted Hypothesis with BOTH Supporting & Contradicting Evidence
--   7. Explicit Research Gap tracking for under-documented regions
-- ============================================================================

BEGIN;

-- 1. Core Scripts & Languages
INSERT INTO scripts (iso_15924_code, name_en, direction) VALUES
  ('Xsux', 'Sumero-Akkadian Cuneiform', 'LTR'),
  ('Hebr', 'Hebrew', 'RTL'),
  ('Deva', 'Devanagari', 'LTR'),
  ('Grek', 'Greek', 'LTR'),
  ('Latn', 'Latin', 'LTR'),
  ('Arab', 'Arabic / Perso-Arabic', 'RTL')
ON CONFLICT DO NOTHING;

INSERT INTO languages (iso_639_3_code, name_en, native_name, language_family, is_extinct, wikidata_qid) VALUES
  ('akk', 'Akkadian', 'lišānum akkadītum', 'Afroasiatic (Semitic)', TRUE, 'Q35518'),
  ('hbo', 'Biblical Hebrew', 'עִבְרִית מִקְרָאִית', 'Afroasiatic (Semitic)', FALSE, 'Q1982248'),
  ('san', 'Vedic & Classical Sanskrit', 'संस्कृतम्', 'Indo-European (Indo-Iranian)', FALSE, 'Q11059'),
  ('grc', 'Ancient Greek', 'Ἀρχαία Ἑλληνική', 'Indo-European (Hellenic)', TRUE, 'Q35497'),
  ('eng', 'English', 'English', 'Indo-European (Germanic)', FALSE, 'Q1860')
ON CONFLICT DO NOTHING;

-- 2. Geographic Regions (All 12 Regions seeded for vw_regional_coverage_matrix)
INSERT INTO geographic_regions (region_code, name_en, name_fa) VALUES
  ('REG-01', 'Middle East & West Asia', 'خاورمیانه و غرب آسیا'),
  ('REG-02', 'North & East Africa', 'شمال و شرق آفریقا'),
  ('REG-03', 'Europe', 'اروپا'),
  ('REG-04', 'South Asia', 'جنوب آسیا'),
  ('REG-05', 'East Asia', 'شرق آسیا'),
  ('REG-06', 'Southeast Asia', 'جنوب شرق آسیا'),
  ('REG-07', 'Central America & Mexico', 'آمریکای مرکزی و مکزیک'),
  ('REG-08', 'South America', 'آمریکای جنوبی'),
  ('REG-09', 'North America', 'آمریکای شمالی'),
  ('REG-10', 'Oceania', 'اقیانوسیه'),
  ('REG-11', 'Sub-Saharan Africa', 'آفریقای جنوب صحرا'),
  ('REG-12', 'North Asia & Circumpolar Arctic', 'آسیای شمالی و مناطق قطبی')
ON CONFLICT DO NOTHING;

-- 3. Belief Statuses, Event Types, Genres & Themes (Subset needed for sample seed)
INSERT INTO belief_statuses (belief_code, label_en, label_fa) VALUES
  ('BEL-01', 'Canonical Sacred Scripture / Revelation', 'متن مقدس و وحیانی رسمی'),
  ('BEL-02', 'Living Sacred / Ritual Truth', 'حقیقت مقدس و آیینی زنده'),
  ('BEL-07', 'Historical / Extinct Belief System', 'باور دینی تاریخی/منقرض‌شده')
ON CONFLICT DO NOTHING;

INSERT INTO event_types (event_type_code, label_en, label_fa) VALUES
  ('EVT-03', 'Prophecy', 'پیشگویی'),
  ('EVT-07', 'Journey', 'سفر'),
  ('EVT-11', 'Sacrifice', 'قربانی'),
  ('EVT-17', 'Punishment', 'مجازات'),
  ('EVT-20', 'Restoration', 'بازگشت نظم')
ON CONFLICT DO NOTHING;

INSERT INTO genres (genre_code, hierarchy_level, label_en, label_fa) VALUES
  ('GEN-01', 1, 'Myth', 'اسطوره'),
  ('GEN-02', 1, 'Epic', 'حماسه'),
  ('GEN-06', 1, 'Sacred Narrative', 'روایت دینی و مقدس')
ON CONFLICT DO NOTHING;

INSERT INTO themes (theme_code, label_en, label_fa) VALUES
  ('THM-06', 'Catastrophe', 'فاجعه'),
  ('THM-03', 'Gods & Divinity', 'خدایان و الوهیت'),
  ('THM-24', 'Transformation', 'دگرگونی')
ON CONFLICT DO NOTHING;

INSERT INTO religious_traditions (tradition_code, name_en, name_fa, is_living) VALUES
  ('REL-01', 'Abrahamic Traditions', 'سنت‌های ابراهیمی', TRUE),
  ('REL-03', 'Indic Traditions', 'سنت‌های هندی', TRUE),
  ('REL-05', 'Ancient Mediterranean & Near Eastern', 'ادیان باستانی مدیترانه و خاور نزدیک', FALSE)
ON CONFLICT DO NOTHING;

-- 4. Cultural Spheres & Communities
INSERT INTO cultural_spheres (sphere_code, region_id, name_en, name_fa)
SELECT 'CUL-01.1', region_id, 'Mesopotamian', 'بین‌النهرین' FROM geographic_regions WHERE region_code = 'REG-01'
UNION ALL
SELECT 'CUL-01.4', region_id, 'Levantine & Jewish Traditions', 'شام و سنت‌های یهودی' FROM geographic_regions WHERE region_code = 'REG-01'
UNION ALL
SELECT 'CUL-03.1', region_id, 'Classical Mediterranean', 'مدیترانه کلاسیک' FROM geographic_regions WHERE region_code = 'REG-03'
UNION ALL
SELECT 'CUL-04.1', region_id, 'Vedic & Sanskritic', 'سنت‌های ودایی و سانسکریت' FROM geographic_regions WHERE region_code = 'REG-04'
ON CONFLICT DO NOTHING;

INSERT INTO communities (community_code, sphere_id, name_en, endonym, is_living_community)
SELECT 'COM-MESO-AKK', sphere_id, 'Babylonian / Akkadian', 'Akkadû', FALSE FROM cultural_spheres WHERE sphere_code = 'CUL-01.1'
UNION ALL
SELECT 'COM-HEB-ANC', sphere_id, 'Ancient Israelite / Jewish', 'יִשְׂרָאֵל', TRUE FROM cultural_spheres WHERE sphere_code = 'CUL-01.4'
UNION ALL
SELECT 'COM-GRK-CLS', sphere_id, 'Ancient Greek', 'Ἕλληνες', FALSE FROM cultural_spheres WHERE sphere_code = 'CUL-03.1'
UNION ALL
SELECT 'COM-IND-VED', sphere_id, 'Vedic / Hindu Tradition', 'सनातन धर्म', TRUE FROM cultural_spheres WHERE sphere_code = 'CUL-04.1'
ON CONFLICT DO NOTHING;

-- 5. Lead Curator & Primary Sources
INSERT INTO researchers (full_name, role_type, affiliation) VALUES
  ('Pilot Lead Curator', 'PROJECT_CURATOR', 'Global Narrative Atlas Project');

INSERT INTO sources (project_code, priority_tier, source_type, title_en, original_title, composition_date_range, manuscript_date_range, repository_name, shelfmark_archive_id, original_text_copyright, translation_copyright, evidence_grade)
VALUES
  ('SRC-100001', 'PRIMARY_TEXT_MANUSCRIPT', 'Clay Tablet', 'Standard Babylonian Epic of Gilgamesh (Tablet XI)', 'Ša naqba īmuru', '[-1300, -1000)', '[-668, -627)', 'British Museum', 'K.3375 (Library of Ashurbanipal)', 'PUBLIC_DOMAIN', 'COPYRIGHT_CHECK_PER_EDITION', 'A'),
  ('SRC-100002', 'PRIMARY_TEXT_MANUSCRIPT', 'Sacred Scripture / Manuscript', 'Book of Genesis (Chapters 6–9)', 'בְּרֵאשִׁית', '[-900, -400)', '[-200, 100)', 'Dead Sea Scrolls / Masoretic Tradition', '4QGen / Aleppo & Leningrad Codices', 'PUBLIC_DOMAIN', 'COPYRIGHT_CHECK_PER_EDITION', 'A'),
  ('SRC-100003', 'PRIMARY_TEXT_MANUSCRIPT', 'Vedic Prose Text', 'Shatapatha Brahmana (1.8.1)', 'शतपथब्राह्मण', '[-800, -600)', '[1200, 1800)', 'Classical Sanskrit Manuscript Traditions', 'SB 1.8.1.1-10', 'PUBLIC_DOMAIN', 'PUBLIC_DOMAIN_EGGLING_1882', 'A'),
  ('SRC-100004', 'PRIMARY_TEXT_MANUSCRIPT', 'Classical Mythography', 'Bibliotheca of Pseudo-Apollodorus (1.7.2)', 'Βιβλιοθήκη', '[50, 200)', '[1300, 1500)', 'Bibliothèque nationale de France', 'Bib. 1.7.2', 'PUBLIC_DOMAIN', 'PUBLIC_DOMAIN_FRAZER_1921', 'B')
ON CONFLICT DO NOTHING;

-- 6. Motifs & External Standard Crosswalk (Thompson & Berezkin)
INSERT INTO motifs (project_code, preferred_label_en, preferred_label_fa, definition, category, confidence) VALUES
  ('MOT-00001', 'Great Deluge / Universal Flood', 'سیل بزرگ جهانی', 'Cataclysmic flood destroying most of humanity, survived by a warned protagonist.', 'Catastrophe', 'HIGH'),
  ('MOT-00002', 'Birds Sent Out to Test Receding Floodwaters', 'ارسال پرندگان برای آزمودن فرونشستن آب', 'Survivor releases birds (dove, raven, swallow) to detect dry land.', 'Catastrophe', 'HIGH')
ON CONFLICT DO NOTHING;

INSERT INTO external_classification_refs (entity_type, entity_id, system_code, external_code, notes)
SELECT 'MOTIF', motif_id, 'THOMPSON', 'A1010', 'Deluge' FROM motifs WHERE project_code = 'MOT-00001'
UNION ALL
SELECT 'MOTIF', motif_id, 'BEREZKIN', 'C5', 'Great flood motif cluster' FROM motifs WHERE project_code = 'MOT-00001'
UNION ALL
SELECT 'MOTIF', motif_id, 'THOMPSON', 'A1021.2', 'Bird scouts sent out from ark' FROM motifs WHERE project_code = 'MOT-00002'
ON CONFLICT DO NOTHING;

-- 7. Narrative Family: Flood Narrative (NAR-000001)
INSERT INTO narrative_families (project_code, canonical_title_en, summary_en, earliest_estimated_origin, earliest_attestation_range, evidence_grade, source_confidence, chronological_confidence, research_status)
VALUES (
  'NAR-000001',
  'The Great Flood Narrative Family',
  'Cross-cultural analytical family grouping narratives in which a cataclysmic flood destroys the world or humanity while a warned survivor preserves life. Grouping is structural and does not assert a single historical origin for all variants.',
  '[-2600, -1800)',
  '[-1700, -1600)',
  'A', 'HIGH', 'MEDIUM', 'SOURCE_VERIFIED'
) ON CONFLICT DO NOTHING;

-- 8. Story Variants (4 Cultural Variants + 1 Lost Narrative Example)
-- Inserted as SOURCE_VERIFIED first, linked to sources, then verified humanly before PUBLISHED!
INSERT INTO story_variants (
  project_code, narrative_family_id, canonical_title_en, local_title,
  text_completeness, summary_en, belief_status_code,
  estimated_origin_range, earliest_written_range, manuscript_date_range,
  structural_oppositions, evidence_grade, source_confidence, cultural_attribution_confidence, chronological_confidence,
  access_level, research_status, ai_assisted, verified_by_researcher_id
)
SELECT
  'VAR-000001', f.family_id, 'Mesopotamian Flood of Utnapishtim (Gilgamesh XI)', 'Ša naqba īmuru — Tablet XI',
  'COMPLETE_TEXT',
  'Ea secretly warns Utnapishtim through a reed wall that the divine assembly led by Enlil plans a deluge. Utnapishtim builds a vast cube-shaped boat, preserves family, craftsmen, and animals, releases a dove, swallow, and raven, offers sacrifice on Mount Nimush, and receives immortality.',
  'BEL-07', '[-2100, -1700)', '[-1700, -1600)', '[-668, -627)',
  ARRAY['Chaos vs. Order', 'Immortality vs. Mortality'], 'A', 'HIGH', 'HIGH', 'HIGH',
  'PUBLIC', 'SOURCE_VERIFIED', TRUE, r.researcher_id
FROM narrative_families f, researchers r WHERE f.project_code = 'NAR-000001' AND r.full_name = 'Pilot Lead Curator'
UNION ALL
SELECT
  'VAR-000002', f.family_id, 'Biblical Flood Narrative of Noah (Genesis 6–9)', 'מַבּוּל / תֵּבַת נֹחַ',
  'COMPLETE_TEXT',
  'God commands righteous Noah to build an ark to preserve his family and pairs of living creatures before a world-cleansing flood. After rain ceases and waters subside, Noah sends a raven and dove, disembarks on Mount Ararat, offers sacrifice, and receives the rainbow covenant.',
  'BEL-01', '[-1200, -600)', '[-700, -400)', '[-200, 100)',
  ARRAY['Chaos vs. Order', 'Sacred vs. Profane'], 'A', 'HIGH', 'HIGH', 'MEDIUM',
  'PUBLIC', 'SOURCE_VERIFIED', TRUE, r.researcher_id
FROM narrative_families f, researchers r WHERE f.project_code = 'NAR-000001' AND r.full_name = 'Pilot Lead Curator'
UNION ALL
SELECT
  'VAR-000003', f.family_id, 'South Asian Flood of Manu and the Fish (Matsya)', 'मनु और मत्स्य (Shatapatha Brahmana)',
  'COMPLETE_TEXT',
  'A small fish seeks protection from Manu, grows immense, warns him of an imminent flood, instructs him to build a ship, and tows the vessel to the northern mountains. Afterward Manu performs a sacrificial offering from which Ida is born to renew humanity.',
  'BEL-02', '[-1200, -700)', '[-800, -600)', '[1200, 1800)',
  ARRAY['Nature vs. Culture', 'Chaos vs. Order'], 'A', 'HIGH', 'HIGH', 'MEDIUM',
  'PUBLIC', 'SOURCE_VERIFIED', TRUE, r.researcher_id
FROM narrative_families f, researchers r WHERE f.project_code = 'NAR-000001' AND r.full_name = 'Pilot Lead Curator'
UNION ALL
SELECT
  'VAR-000004', f.family_id, 'Greek Flood of Deucalion and Pyrrha', 'Δευκαλίων καὶ Πύρρα',
  'COMPLETE_TEXT',
  'Warned by Prometheus, Deucalion and Pyrrha build a chest and survive Zeus''s flood for nine days before landing on Mount Parnassus. Guided by an oracle, they cast stones behind them—the bones of Mother Earth—which transform into a renewed human race.',
  'BEL-07', '[-900, -500)', '[-500, -400)', '[1300, 1500)',
  ARRAY['Nature vs. Culture', 'Chaos vs. Order'], 'B', 'HIGH', 'HIGH', 'MEDIUM',
  'PUBLIC', 'SOURCE_VERIFIED', TRUE, r.researcher_id
FROM narrative_families f, researchers r WHERE f.project_code = 'NAR-000001' AND r.full_name = 'Pilot Lead Curator'
ON CONFLICT DO NOTHING;

-- Missing / Lost Narrative Demonstration Record (Page 20)
INSERT INTO story_variants (
  project_code, narrative_family_id, canonical_title_en,
  text_completeness, documentation_status_note, summary_en,
  belief_status_code, evidence_grade, source_confidence, cultural_attribution_confidence, chronological_confidence,
  access_level, research_status, ai_assisted, verified_by_researcher_id
)
SELECT
  'VAR-000005', f.family_id, 'Lost Berossus Babyloniaca Full Flood Account (Indirectly Referenced)',
  'REFERENCED',
  'Original Greek text of Berossus (3rd century BCE) is lost; Xisuthrus flood narrative survives only via excerpts quoted by Alexander Polyhistor, Eusebius, and Syncellus.',
  'Hellenistic-Babylonian version of the deluge naming Xisuthrus who buries sacred tablets at Sippar before sailing through the flood; preserved only through secondary ancient citations.',
  'BEL-07', 'C', 'MEDIUM', 'HIGH', 'MEDIUM',
  'PUBLIC', 'PUBLISHED', FALSE, r.researcher_id
FROM narrative_families f, researchers r WHERE f.project_code = 'NAR-000001' AND r.full_name = 'Pilot Lead Curator'
ON CONFLICT DO NOTHING;

-- 9. Link Sources with Exact Page/Tablet Citations & Promote VAR-000001..000004 to PUBLISHED
INSERT INTO variant_sources (variant_id, source_id, page_folio_section, is_primary_attestation)
SELECT v.variant_id, s.source_id, 'Tablet XI, lines 1-205', TRUE FROM story_variants v, sources s WHERE v.project_code='VAR-000001' AND s.project_code='SRC-100001'
UNION ALL
SELECT v.variant_id, s.source_id, 'Genesis 6:5 - 9:17', TRUE FROM story_variants v, sources s WHERE v.project_code='VAR-000002' AND s.project_code='SRC-100002'
UNION ALL
SELECT v.variant_id, s.source_id, 'Shatapatha Brahmana 1.8.1.1-10', TRUE FROM story_variants v, sources s WHERE v.project_code='VAR-000003' AND s.project_code='SRC-100003'
UNION ALL
SELECT v.variant_id, s.source_id, 'Bibliotheca 1.7.2', TRUE FROM story_variants v, sources s WHERE v.project_code='VAR-000004' AND s.project_code='SRC-100004'
ON CONFLICT DO NOTHING;

-- Now trigger allows transition to PUBLISHED because sources + human verifier exist!
UPDATE story_variants
SET research_status = 'PUBLISHED'
WHERE project_code IN ('VAR-000001','VAR-000002','VAR-000003','VAR-000004');

-- 10. Non-Judgmental 6-Axis Variant Divergence Example (DIV-03 Ending & DIV-06 Religious Elements)
INSERT INTO variant_divergences (variant_a_id, variant_b_id, divergence_axis, summary_en, variant_a_detail, variant_b_detail, researcher_id)
SELECT
  va.variant_id, vb.variant_id, 'DIV-06',
  'Divergent theology of flood causation and divine unity.',
  'Polytheistic assembly disagrees; Enlil initiates flood over human noise while Ea secretly warns Utnapishtim.',
  'Monotheistic deity acts with moral purpose against human corruption and establishes an enduring covenant with all creation.',
  r.researcher_id
FROM story_variants va, story_variants vb, researchers r
WHERE va.project_code='VAR-000001' AND vb.project_code='VAR-000002' AND r.full_name='Pilot Lead Curator';

-- 11. Comparative Hypothesis with BOTH Supporting AND Contradicting Evidence (Pages 12 & 45-46)
INSERT INTO narrative_connections_hypotheses (
  project_code, source_variant_id, target_variant_id,
  relationship_type, origin_explanation, hypothesis_statement,
  supporting_evidence, contradicting_evidence,
  researcher_id, relationship_confidence, review_status
)
SELECT
  'CON-000001', va.variant_id, vb.variant_id,
  'CULTURAL_BORROWING', 'CULTURAL_TRANSMISSION',
  'Near Eastern textual transmission between Mesopotamian flood traditions (Gilgamesh/Atrahasis) and the Biblical Flood narrative via Levantine-Babylonian literary contact.',
  'Close sequence parallels including divine warning, pitch-sealed ark construction, bird-scouting episode (raven and dove), mountain grounding, and post-flood sacrifice pleasing the deity.',
  'Distinct monotheistic moral framework, covenantal theology, and differing ark dimensions and durations; some scholars argue for shared broader West Semitic oral stock rather than direct literary copying.',
  r.researcher_id, 'HIGH', 'SCHOLARLY_REVIEWED'
FROM story_variants va, story_variants vb, researchers r
WHERE va.project_code='VAR-000001' AND vb.project_code='VAR-000002' AND r.full_name='Pilot Lead Curator'
ON CONFLICT DO NOTHING;

INSERT INTO narrative_connections_hypotheses (
  project_code, source_variant_id, target_variant_id,
  relationship_type, origin_explanation, hypothesis_statement,
  supporting_evidence, contradicting_evidence,
  researcher_id, relationship_confidence, review_status, is_similarity_only_flag
)
SELECT
  'CON-000002', va.variant_id, vb.variant_id,
  'DISPUTED_RELATIONSHIP', 'UNDETERMINED',
  'Debated historical relationship between Mesopotamian deluge accounts and the early Vedic Manu-Matsya flood narrative.',
  'Broad structural parallel of divine warning and ship survival on northern mountains; ancient Indus-Mesopotamian trade contacts.',
  'Absence of bird-scouting motif, central role of growing fish savior (Matsya), distinct sacrificial renewal via Ida, and plausibility of independent river-basin flood traditions.',
  r.researcher_id, 'DISPUTED', 'SCHOLARLY_REVIEWED', TRUE
FROM story_variants va, story_variants vb, researchers r
WHERE va.project_code='VAR-000001' AND vb.project_code='VAR-000003' AND r.full_name='Pilot Lead Curator'
ON CONFLICT DO NOTHING;

-- 12. Explicit Anti-Bias Research Gaps Seeded for Coverage Dashboard
INSERT INTO research_gaps (region_id, gap_category, severity, description)
SELECT region_id, 'MISSING_ORAL_RECORDS', 'CRITICAL', 'Sub-Saharan African oral cosmogony and deluge variants require direct consultation of ELLAF and regional fieldwork archives prior to Wave-1 completion.'
FROM geographic_regions WHERE region_code = 'REG-11'
UNION ALL
SELECT region_id, 'UNEXAMINED_ARCHIVE', 'HIGH', 'Circumpolar Arctic & Siberian oral narratives (Olonkho, Chukchi, Sámi) awaiting Phase 4/8 extraction and native-language verification.'
FROM geographic_regions WHERE region_code = 'REG-12';

COMMIT;
