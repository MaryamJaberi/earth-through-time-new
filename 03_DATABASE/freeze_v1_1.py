"""
Gate 4 Freeze Builder:
Produces frozen v1.1 artifacts incorporating all 4 Pilot QA discoveries:
  - 02_TAXONOMY/global_narrative_taxonomy_v1.1.json
  - 03_DATABASE/global_narrative_database_schema_v1.1.sql
  - 03_DATABASE/global_narrative_data_dictionary_v1.1.xlsx
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "03_DATABASE"))
import build_data_dictionary as bdd


def freeze_taxonomy():
    tax_v10 = json.loads((ROOT / "02_TAXONOMY" / "global_narrative_taxonomy_v1.json").read_text(encoding="utf-8"))
    pilot = json.loads((ROOT / "06_PILOT_DATASET" / "pilot_dataset_v1.json").read_text(encoding="utf-8"))

    tax_v10["schema_metadata"]["version"] = "1.1.0"
    tax_v10["schema_metadata"]["status"] = "GATE_4_FROZEN_AFTER_PILOT_QA"
    tax_v10["schema_metadata"]["changelog_v1_1"] = [
        "Added TMP-07 (oral_composition_range) to separate ancient structured oral composition (e.g., Rigveda, Avesta) from physical writing and modern ethnographic recording.",
        "Added DIV-07 (Performance & Ritual Context Differences) to variant_divergence_axes.",
        "Expanded pilot_motif_seed_catalog from 10 to 14 verified motifs (MOT-00001..MOT-00014)."
    ]

    # 1. Add TMP-07 temporal field
    fields = tax_v10["temporal_layers"]["independent_fields"]
    if not any(f["code"] == "TMP-07" for f in fields):
        fields.insert(2, {
            "code": "TMP-07",
            "field": "oral_composition_range",
            "label_fa": "دوره سرایش شفاهی ساختاریافته کهن (متمایز از کتابت و ضبط مدرن)"
        })

    # 2. Add DIV-07 divergence axis
    axes = tax_v10["governance_and_quality_enums"]["variant_divergence_axes"]
    if not any(a["code"] == "DIV-07" for a in axes):
        axes.append({
            "code": "DIV-07",
            "label_en": "Performance & Ritual Context Differences",
            "label_fa": "تفاوت زمینه اجرایی، فصلی و آیینی روایت"
        })

    # 3. Expand motif seed catalog to all 14 pilot-verified motifs
    expanded_motifs = []
    for m in pilot["motifs"]:
        ext = {}
        if m.get("thompson"):
            ext["THOMPSON"] = m["thompson"]
        if m.get("berezkin"):
            ext["BEREZKIN"] = m["berezkin"]
        if m.get("atu"):
            ext["ATU"] = m["atu"]
        expanded_motifs.append({
            "code": m["code"],
            "label_en": m["label_en"],
            "label_fa": m["label_fa"],
            "external_ids": ext
        })
    tax_v10["pilot_motif_seed_catalog"] = expanded_motifs

    out_tax = ROOT / "02_TAXONOMY" / "global_narrative_taxonomy_v1.1.json"
    out_tax.write_text(json.dumps(tax_v10, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[OK] Froze {out_tax.name}")
    return tax_v10


def freeze_schema():
    sql = (ROOT / "03_DATABASE" / "global_narrative_database_schema_v1.sql").read_text(encoding="utf-8")

    # Header version bump
    sql = sql.replace("Database Schema v1.0", "Database Schema v1.1 (Gate 4 Frozen)")
    sql = sql.replace("Phase 2 Deliverable", "Phase 4 Gate 4 Freeze Deliverable")

    # 1. Add DIV-07 to divergence_axis_enum
    sql = sql.replace(
        "    'DIV-06'  -- Religious & Cultural Element Differences\n);",
        "    'DIV-06', -- Religious & Cultural Element Differences\n"
        "    'DIV-07'  -- Performance & Ritual Context Differences (Added in v1.1 Pilot Freeze)\n);"
    )

    # 2. Add oral_composition_range to story_variants
    sql = sql.replace(
        "    estimated_origin_range  INT4RANGE,\n    earliest_written_range  INT4RANGE,",
        "    estimated_origin_range  INT4RANGE,\n"
        "    oral_composition_range  INT4RANGE, -- Structured ancient oral composition (v1.1)\n"
        "    earliest_written_range  INT4RANGE,"
    )

    # 3. Add variant_media_assets bridge table right after variant_sources
    bridge_sql = """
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
"""
    anchor = "-- Ordered Narrative Events per Variant (Distinct from Motifs! Page 45)"
    assert anchor in sql, "Anchor not found in schema v1.0!"
    sql = sql.replace(anchor, bridge_sql + "\n" + anchor)

    out_sql = ROOT / "03_DATABASE" / "global_narrative_database_schema_v1.1.sql"
    out_sql.write_text(sql, encoding="utf-8")
    print(f"[OK] Froze {out_sql.name}")
    return out_sql


def freeze_data_dictionary(out_sql: Path):
    bdd.SQL_PATH = out_sql
    bdd.TAX_PATH = ROOT / "02_TAXONOMY" / "global_narrative_taxonomy_v1.1.json"
    bdd.OUT_XLSX = ROOT / "03_DATABASE" / "global_narrative_data_dictionary_v1.1.xlsx"
    bdd.FIELD_METADATA["oral_composition_range"] = (
        "Structured ancient oral composition period distinct from physical writing (v1.1)",
        "دوره سرایش شفاهی ساختاریافته کهن (متمایز از کتابت و ضبط مدرن)",
        "[-1500, -1000) for Rigveda"
    )
    bdd.FIELD_METADATA["start_timestamp_sec"] = (
        "Start timestamp in seconds within an oral audio/video recording (v1.1)",
        "زمان شروع روایت در فایل صوتی/ویدیویی شفاهی (ثانیه)",
        "252"
    )
    bdd.FIELD_METADATA["end_timestamp_sec"] = (
        "End timestamp in seconds within an oral audio/video recording (v1.1)",
        "زمان پایان روایت در فایل صوتی/ویدیویی شفاهی (ثانیه)",
        "1125"
    )
    bdd.main()


if __name__ == "__main__":
    freeze_taxonomy()
    out_sql = freeze_schema()
    freeze_data_dictionary(out_sql)
    print("\nGATE 4 FREEZE (VERSION 1.1) COMPLETED SUCCESSFULLY.")
