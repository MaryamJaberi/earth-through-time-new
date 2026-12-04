-- ============================================================================
-- EIGHT BENCHMARK RESEARCH QUERIES (PDF Page 17) + COVERAGE & GRAPH QUERIES
-- Target Engine: PostgreSQL 16 + PostGIS (Schema v1.0 / v1.1)
-- ============================================================================

-- Q1: تمام داستان‌هایی که در آن‌ها «سیل بزرگ» رخ می‌دهد
-- (All narratives featuring the Great Flood motif MOT-00001 / Thompson A1010)
SELECT sv.project_code, sv.canonical_title_en, c.name_en AS community,
       r.region_code, sv.text_completeness, sv.evidence_grade
FROM story_variants sv
JOIN variant_motifs vm ON vm.variant_id = sv.variant_id
JOIN motifs m ON m.motif_id = vm.motif_id
JOIN communities c ON c.community_id = sv.primary_community_id
JOIN cultural_spheres cs ON cs.sphere_id = c.sphere_id
JOIN geographic_regions r ON r.region_id = cs.region_id
WHERE m.project_code = 'MOT-00001'
ORDER BY r.region_code, sv.project_code;

-- Q2: تمام فرهنگ‌هایی که داستان «آفرینش از تخم کیهانی» دارند
-- (All cultures with Cosmic Egg creation motif MOT-00004 / Thompson A641)
SELECT DISTINCT c.community_code, c.name_en AS culture, r.name_en AS region,
       sv.project_code, sv.canonical_title_en, sv.source_confidence
FROM communities c
JOIN cultural_spheres cs ON cs.sphere_id = c.sphere_id
JOIN geographic_regions r ON r.region_id = cs.region_id
JOIN story_variants sv ON sv.primary_community_id = c.community_id
JOIN variant_motifs vm ON vm.variant_id = sv.variant_id
JOIN motifs m ON m.motif_id = vm.motif_id
WHERE m.project_code = 'MOT-00004'
ORDER BY r.name_en, c.name_en;

-- Q3: تمام روایت‌هایی که در آن‌ها انسان/قهرمان از جهان مردگان بازمی‌گردد
-- (All narratives featuring Underworld Descent & Return MOT-00005 / Thompson F81)
SELECT sv.project_code, sv.canonical_title_en, c.name_en AS community,
       r.name_en AS region, sv.text_completeness
FROM story_variants sv
JOIN variant_motifs vm ON vm.variant_id = sv.variant_id
JOIN motifs m ON m.motif_id = vm.motif_id
JOIN communities c ON c.community_id = sv.primary_community_id
JOIN cultural_spheres cs ON cs.sphere_id = c.sphere_id
JOIN geographic_regions r ON r.region_id = cs.region_id
WHERE m.project_code = 'MOT-00005'
ORDER BY sv.project_code;

-- Q4: داستان‌هایی که در آن‌ها «اژدها نگهبان گنج» است
-- (Narratives featuring a Treasure-Guarding Dragon MOT-00009 / Thompson B11.6.2)
SELECT sv.project_code, sv.canonical_title_en, c.name_en AS community,
       sv.earliest_written_range, sv.evidence_grade
FROM story_variants sv
JOIN variant_motifs vm ON vm.variant_id = sv.variant_id
JOIN motifs m ON m.motif_id = vm.motif_id
JOIN communities c ON c.community_id = sv.primary_community_id
WHERE m.project_code = 'MOT-00009'
ORDER BY sv.project_code;

-- Q5: تمام روایت‌های مربوط به «خدایان خورشید»
-- (All narratives connected to Sun Deities via motif MOT-00010 or Sun Deity characters)
SELECT DISTINCT sv.project_code, sv.canonical_title_en, c.name_en AS community,
       r.name_en AS region, ch.canonical_name_en AS solar_figure
FROM story_variants sv
JOIN communities c ON c.community_id = sv.primary_community_id
JOIN cultural_spheres cs ON cs.sphere_id = c.sphere_id
JOIN geographic_regions r ON r.region_id = cs.region_id
LEFT JOIN variant_motifs vm ON vm.variant_id = sv.variant_id
LEFT JOIN motifs m ON m.motif_id = vm.motif_id
LEFT JOIN variant_characters vc ON vc.variant_id = sv.variant_id
LEFT JOIN characters ch ON ch.character_id = vc.character_id AND ch.subtype_label ILIKE '%Sun%'
WHERE m.project_code = 'MOT-00010' OR ch.character_id IS NOT NULL
ORDER BY r.name_en, sv.project_code;

-- Q6: روایت‌های مرتبط با «مهاجرت و سفر به جهان دیگر»
-- (Narratives linked to Migration genre/theme GEN-17 / THM-21 or Otherworld Migration motif MOT-00011)
SELECT DISTINCT sv.project_code, sv.canonical_title_en, c.name_en AS community, r.name_en AS region
FROM story_variants sv
JOIN communities c ON c.community_id = sv.primary_community_id
JOIN cultural_spheres cs ON cs.sphere_id = c.sphere_id
JOIN geographic_regions r ON r.region_id = cs.region_id
LEFT JOIN variant_motifs vm ON vm.variant_id = sv.variant_id
LEFT JOIN motifs m ON m.motif_id = vm.motif_id
LEFT JOIN variant_themes vt ON vt.variant_id = sv.variant_id
LEFT JOIN themes t ON t.theme_id = vt.theme_id
WHERE m.project_code = 'MOT-00011' OR t.theme_code = 'THM-21'
ORDER BY r.name_en, sv.project_code;

-- Q7: داستان‌های مشترک یا مشابه در «ایران، هند، یونان و بین‌النهرین»
-- (Cross-cultural parallels across Iran, India, Greece, and Mesopotamia grouped by Narrative Family)
SELECT nf.project_code AS family_code, nf.canonical_title_en AS narrative_family,
       COUNT(DISTINCT sv.variant_id) AS matching_variants,
       STRING_AGG(DISTINCT c.name_en || ' (' || sv.project_code || ')', ' | ' ORDER BY c.name_en || ' (' || sv.project_code || ')') AS cultures_and_variants
FROM narrative_families nf
JOIN story_variants sv ON sv.narrative_family_id = nf.family_id
JOIN communities c ON c.community_id = sv.primary_community_id
WHERE c.community_code IN ('COM-IRN-AVS','COM-IND-VED','COM-GRK-CLS','COM-MESO-AKK','COM-MESO-SUM')
GROUP BY nf.project_code, nf.canonical_title_en
HAVING COUNT(DISTINCT c.community_code) >= 2
ORDER BY matching_variants DESC;

-- Q8: داستان‌هایی که «قدیمی‌ترین سند مکتوب» آن‌ها متعلق به هزاره دوم پیش از میلاد است (2000–1000 BCE)
-- (Narratives whose earliest written attestation overlaps [-2000, -1000) BCE — distinct from estimated origin!)
SELECT sv.project_code, sv.canonical_title_en, c.name_en AS community,
       sv.estimated_origin_range, sv.earliest_written_range, sv.manuscript_date_range,
       sv.chronological_confidence
FROM story_variants sv
JOIN communities c ON c.community_id = sv.primary_community_id
WHERE sv.earliest_written_range && INT4RANGE(-2000, -1000, '[)')
ORDER BY lower(sv.earliest_written_range);

-- BONUS Q9: Global Coverage Dashboard (9 KPIs) & 12-Region Anti-Bias Check
SELECT * FROM vw_global_coverage_kpis;
SELECT * FROM vw_regional_coverage_matrix;
