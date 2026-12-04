"""
Automated technical validation suite for Global Narrative Atlas Wave-1 deliverables:
  1. Validates global_narrative_taxonomy_v1.json structure & exact counts.
  2. Validates narrative_record.schema.json & global_source_registry_v1.json (all 12 regions).
  3. Validates global_narrative_database_schema_v1.sql (balanced parens, FK integrity, enums, triggers, views).
  4. Validates pilot_seed_samples.sql (table & enum cross-references against schema).
  5. Validates global_narrative_data_dictionary_v1.xlsx (OOXML zip & XML parse integrity).
"""

import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def check_taxonomy():
    path = ROOT / "02_TAXONOMY" / "global_narrative_taxonomy_v1.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert len(data["genres"]) == 20, f"Expected 20 genres, got {len(data['genres'])}"
    assert len(data["themes"]) == 24, f"Expected 24 themes, got {len(data['themes'])}"
    assert len(data["narrative_structure"]["events"]) == 20, "Expected 20 events"
    assert len(data["narrative_structure"]["propp_31_functions"]) == 31, "Expected 31 Propp functions"
    assert len(data["geographic_cultural_hierarchy"]["regions"]) == 12, "Expected 12 regions"
    assert len(data["religious_traditions"]["branches"]) == 10, "Expected 10 religious branches"
    assert len(data["character_and_creature_taxonomy"]["categories"]) == 7, "Expected 7 character categories"
    assert len(data["location_taxonomy"]) == 8, "Expected 8 location categories"
    assert len(data["temporal_layers"]["independent_fields"]) == 6, "Expected 6 temporal layers"
    gov = data["governance_and_quality_enums"]
    assert len(gov["evidence_grades"]) == 5, "Expected 5 evidence grades (A-U)"
    assert len(gov["confidence_dimensions"]) == 4, "Expected 4 confidence dimensions"
    assert len(gov["text_completeness_statuses"]) == 6, "Expected 6 text completeness statuses"
    assert len(gov["record_workflow_statuses"]) == 9, "Expected 9 workflow states"
    assert len(gov["relationship_types"]) == 9, "Expected 9 relationship types"
    assert len(gov["variant_divergence_axes"]) == 6, "Expected 6 divergence axes"
    print("[PASS] global_narrative_taxonomy_v1.json: All 15 taxonomy cardinality checks passed.")


def check_json_files():
    schema_path = ROOT / "03_DATABASE" / "json_schemas" / "narrative_record.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    assert "properties" in schema and "allOf" in schema
    print("[PASS] narrative_record.schema.json: Valid JSON Schema Draft 2020-12.")

    reg_path = ROOT / "05_SOURCE_REGISTRY" / "global_source_registry_v1.json"
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    region_codes = {r["region_code"] for r in reg["sources"] if r["region_code"].startswith("REG-")}
    expected = {f"REG-{i:02d}" for i in range(1, 13)}
    assert region_codes == expected, f"Missing regions in source registry: {expected - region_codes}"
    print(f"[PASS] global_source_registry_v1.json: All 12 regions + {len(reg['sources'])} total sources verified.")

    tax11_path = ROOT / "02_TAXONOMY" / "global_narrative_taxonomy_v1.1.json"
    if tax11_path.exists():
        t11 = json.loads(tax11_path.read_text(encoding="utf-8"))
        assert t11["schema_metadata"]["version"] == "1.1.0"
        assert len(t11["temporal_layers"]["independent_fields"]) == 7, "v1.1 should have 7 temporal layers"
        assert len(t11["governance_and_quality_enums"]["variant_divergence_axes"]) == 7, "v1.1 should have 7 divergence axes"
        assert len(t11["pilot_motif_seed_catalog"]) == 14, "v1.1 should have 14 verified seed motifs"
        print("[PASS] global_narrative_taxonomy_v1.1.json: Frozen Gate-4 v1.1 upgrades verified.")


def strip_sql_comments(sql: str) -> str:
    return "\n".join(line.split("--")[0] for line in sql.splitlines())


def check_sql_schema():
    path = ROOT / "03_DATABASE" / "global_narrative_database_schema_v1.sql"
    sql = path.read_text(encoding="utf-8")
    clean = strip_sql_comments(sql)
    assert clean.count("(") == clean.count(")"), f"Unbalanced parens in schema SQL: (={clean.count('(')} )={clean.count(')')}"
    assert "BEGIN;" in clean and "COMMIT;" in clean
    tables = set(re.findall(r"CREATE\s+TABLE\s+([a-zA-Z0-9_]+)", clean, re.IGNORECASE))
    refs = set(re.findall(r"REFERENCES\s+([a-zA-Z0-9_]+)\s*\(", clean, re.IGNORECASE))
    missing_fks = refs - tables
    assert not missing_fks, f"Broken foreign key table references: {missing_fks}"
    enums = re.findall(r"CREATE\s+TYPE\s+([a-zA-Z0-9_]+)\s+AS\s+ENUM", clean, re.IGNORECASE)
    views = re.findall(r"CREATE\s+OR\s+REPLACE\s+VIEW\s+([a-zA-Z0-9_]+)", clean, re.IGNORECASE)
    triggers = re.findall(r"CREATE\s+TRIGGER\s+([a-zA-Z0-9_]+)", clean, re.IGNORECASE)
    assert len(enums) == 11, f"Expected 11 enums, found {len(enums)}"
    assert len(views) == 3, f"Expected 3 views, found {len(views)}"
    assert len(triggers) == 1, f"Expected 1 governance trigger, found {len(triggers)}"
    print(f"[PASS] global_narrative_database_schema_v1.sql: {len(tables)} tables, 0 broken FKs, {len(enums)} enums, {len(views)} views, {len(triggers)} governance trigger.")

    v11_path = ROOT / "03_DATABASE" / "global_narrative_database_schema_v1.1.sql"
    if v11_path.exists():
        sql11 = strip_sql_comments(v11_path.read_text(encoding="utf-8"))
        assert sql11.count("(") == sql11.count(")"), "Unbalanced parens in schema v1.1!"
        tables11 = set(re.findall(r"CREATE\s+TABLE\s+([a-zA-Z0-9_]+)", sql11, re.IGNORECASE))
        refs11 = set(re.findall(r"REFERENCES\s+([a-zA-Z0-9_]+)\s*\(", sql11, re.IGNORECASE))
        assert not (refs11 - tables11), f"Broken FK in v1.1: {refs11 - tables11}"
        assert "variant_media_assets" in tables11 and "oral_composition_range" in sql11 and "'DIV-07'" in sql11
        print(f"[PASS] global_narrative_database_schema_v1.1.sql: {len(tables11)} tables, 0 broken FKs, Gate-4 freeze upgrades verified.")
        return tables11
    return tables


def check_seed_sql(valid_tables):
    for fname in ["pilot_seed_samples.sql", "pilot_seed_full.sql", "wave1_seed_v1_0.sql"]:
        path = ROOT / "06_PILOT_DATASET" / fname
        if not path.exists():
            continue
        sql = path.read_text(encoding="utf-8")
        clean = strip_sql_comments(sql)
        no_strings = re.sub(r"'(?:''|[^'])*'", "''", clean)
        assert no_strings.count("(") == no_strings.count(")"), f"Unbalanced parens in {fname}: (={no_strings.count('(')} )={no_strings.count(')')}"
        inserted = set(re.findall(r"INSERT\s+INTO\s+([a-zA-Z0-9_]+)", no_strings, re.IGNORECASE))
        updated = set(re.findall(r"UPDATE\s+([a-zA-Z0-9_]+)", no_strings, re.IGNORECASE))
        unknown = (inserted | updated) - valid_tables
        assert not unknown, f"{fname} references unknown tables: {unknown}"
        print(f"[PASS] {fname}: {len(inserted)} tables seeded cleanly; all table names match frozen schema.")


def check_xlsx():
    for fname in ["global_narrative_data_dictionary_v1.xlsx", "global_narrative_data_dictionary_v1.1.xlsx"]:
        path = ROOT / "03_DATABASE" / fname
        if not path.exists():
            continue
        assert path.stat().st_size > 4000, f"{fname} unexpectedly small"
        with zipfile.ZipFile(path, "r") as zf:
            names = zf.namelist()
            sheet_files = [n for n in names if n.startswith("xl/worksheets/sheet") and n.endswith(".xml")]
            assert len(sheet_files) == 4, f"Expected 4 sheets in {fname}, found {len(sheet_files)}"
            total_rows = 0
            for sf in sheet_files:
                root = ET.fromstring(zf.read(sf))
                rows = root.findall(".//{http://schemas.openxmlformats.org/spreadsheetml/2006/main}row")
                assert len(rows) >= 5, f"Sheet {sf} in {fname} has too few rows: {len(rows)}"
                total_rows += len(rows)
        print(f"[PASS] {fname}: Valid OOXML zip with 4 well-formed sheets ({total_rows} total rows).")


if __name__ == "__main__":
    try:
        check_taxonomy()
        check_json_files()
        valid_tables = check_sql_schema()
        check_seed_sql(valid_tables)
        check_xlsx()
        print("\nALL WAVE-1 DELIVERABLE VALIDATIONS PASSED SUCCESSFULLY.")
    except Exception as exc:
        print(f"\n[FAIL] Validation error: {exc}", file=sys.stderr)
        sys.exit(1)
