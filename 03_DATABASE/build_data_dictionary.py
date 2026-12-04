"""
Generates global_narrative_data_dictionary_v1.xlsx directly from
global_narrative_database_schema_v1.sql and global_narrative_taxonomy_v1.json
using pure Python stdlib (zero external dependencies, valid OOXML SpreadsheetML).
"""

import json
import re
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
SQL_PATH = ROOT / "03_DATABASE" / "global_narrative_database_schema_v1.sql"
TAX_PATH = ROOT / "02_TAXONOMY" / "global_narrative_taxonomy_v1.json"
OUT_XLSX = ROOT / "03_DATABASE" / "global_narrative_data_dictionary_v1.xlsx"

FIELD_METADATA = {
    "narrative_id": ("Unique UUID primary key", "شناسه فنی یکتا", "550e8400-e29b-41d4-a716-446655440000"),
    "family_id": ("UUID primary key of Narrative Family", "شناسه فنی خانواده روایی", "550e8400-e29b-41d4-a716-446655440001"),
    "variant_id": ("UUID primary key of Story Variant", "شناسه فنی نسخه داستان", "550e8400-e29b-41d4-a716-446655440002"),
    "project_code": ("Stable human-readable internal project code", "کد یکتای داخلی پروژه", "NAR-000001 / VAR-000001 / SRC-000001"),
    "canonical_title_en": ("Standard English metadata title", "عنوان استاندارد انگلیسی متادیتا", "The Great Flood Narrative"),
    "local_title": ("Title preserved in original language/script", "عنوان بومی به زبان و خط اصلی", "Atra-hasis / طوفان نوح / मनु और मत्स्य"),
    "summary_en": ("Neutral, documented English scholarly summary", "خلاصه مستند و بی‌طرفانه به انگلیسی", "A deity warns a righteous survivor to build a vessel..."),
    "original_full_text": ("Complete or partial original-language text if permitted", "متن کامل به زبان اصلی (در صورت دسترسی و مجوز)", "Original Akkadian / Persian / Sanskrit text"),
    "text_completeness": ("6-state textual completeness / missing-narrative status", "وضعیت ۶گانه کامل‌بودن متن یا داستان گمشده", "COMPLETE_TEXT / PARTIAL_TEXT / LOST_NARRATIVE"),
    "documentation_status_note": ("Mandatory scholarly note for lost/referenced/reconstructed texts", "توضیح وضعیت مستندات برای متون گمشده یا بازسازی‌شده", "Reconstructed from Neo-Assyrian fragments K.3399"),
    "belief_status_code": ("Community's own belief status (BEL-01..BEL-08)", "جایگاه اعتقادی روایت از نگاه خود جامعه", "BEL-01 (Canonical Scripture) / BEL-07 (Historical)"),
    "estimated_origin_range": ("Estimated narrative origin date range (BCE negative)", "بازه زمانی احتمالی پیدایش روایت", "[-2500, -1800)"),
    "earliest_written_range": ("Earliest known written attestation date range", "بازه نخستین ثبت مکتوب شناخته‌شده", "[-1700, -1600)"),
    "earliest_oral_doc_range": ("Earliest oral fieldwork documentation period", "بازه نخستین ثبت شفاهی", "[1920, 1935)"),
    "manuscript_date_range": ("Date range of surviving manuscript/tablet", "تاریخ لوح یا نسخه خطی موجود", "[-650, -612)"),
    "publication_year": ("Publication year of modern print/digital edition", "سال انتشار نسخه چاپی/دیجیتال", "2003"),
    "evidence_grade": ("5-level documentary evidence grade (A, B, C, D, U)", "درجه‌بندی ۵سطحی اعتبار مستندات", "A (Strong Primary)"),
    "source_confidence": ("Reliability confidence of documentary source", "میزان اطمینان به منبع", "HIGH"),
    "cultural_attribution_confidence": ("Confidence of cultural/community assignment", "میزان اطمینان به انتساب فرهنگی", "HIGH"),
    "chronological_confidence": ("Confidence of origin & attestation dating", "میزان اطمینان به تاریخ‌گذاری", "MEDIUM"),
    "relationship_confidence": ("Confidence of comparative link hypothesis", "میزان اطمینان به فرضیه ارتباط", "LOW / DISPUTED"),
    "access_level": ("Public vs. cultural/copyright restricted visibility", "سطح دسترسی و محدودیت انتشار", "PUBLIC / RESTRICTED_METADATA_ONLY"),
    "community_consent": ("Indigenous/living community consent status", "وضعیت رضایت جامعه صاحب میراث", "OBTAINED / NOT_APPLICABLE"),
    "sacred_sensitive_flag": ("Flags living sacred or culturally sensitive content", "نشانگر محتوای مقدس یا حساس فرهنگی", "FALSE / TRUE"),
    "research_status": ("9-state scholarly review workflow status", "وضعیت ۹گانه چرخه بررسی و انتشار", "DRAFT -> SOURCE_VERIFIED -> PUBLISHED"),
    "ai_assisted": ("Indicates whether AI drafted initial extraction", "نشانگر استفاده کمکی از AI در پیش‌نویس", "TRUE (requires human verified_by_researcher_id)"),
    "verified_by_researcher_id": ("Human scholar/curator who verified the record", "پژوهشگر انسانی تاییدکننده رکورد", "UUID of human reviewer"),
    "summary_embedding": ("1536-d pgvector semantic embedding for cross-lingual search", "بردار معنایی برای جستجوی چندزبانه", "[0.012, -0.044, ...]"),
    "search_vector": ("PostgreSQL auto-generated full-text tsvector", "بردار جستجوی تمام‌متن", "auto-generated tsvector"),
    "geom": ("PostGIS WGS84 geometry (NULL for mythological places)", "مختصات یا محدوده مکانی PostGIS", "POINT(45.636 31.322)"),
    "page_folio_section": ("Exact page, folio, tablet, or line reference in source", "شماره دقیق صفحه، برگ، لوح یا سطر در منبع", "Tablet XI, lines 1-205"),
    "relationship_type": ("9-category comparative connection type", "نوع رابطه تطبیقی (۹ دسته)", "CULTURAL_BORROWING / INDEPENDENT_PARALLEL"),
    "origin_explanation": ("4 scholarly origin models (never inferred automatically)", "مدل تبیین خاستگاه (۴ حالت)", "CULTURAL_TRANSMISSION / INDEPENDENT_EMERGENCE"),
    "supporting_evidence": ("Documented arguments/evidence supporting hypothesis", "شواهد مؤید فرضیه", "Shared bird-sending sequence & Babylonian contact"),
    "contradicting_evidence": ("Scholarly dissent and counter-arguments", "شواهد و استدلال‌های مخالف", "Independent flood ecology in riverine civilizations"),
    "wikidata_qid": ("Linked open data Wikidata identifier", "شناسه مرجع Wikidata", "Q134052 / Q8272"),
    "periodo_uri": ("PeriodO standardized historical period URI", "شناسه استاندارد دوره تاریخی PeriodO", "http://n2t.net/ark:/99152/p06c6g3"),
    "sequence_number": ("Ordered step index of event within story variant", "شماره ترتیب رویداد در داستان", "1, 2, 3..."),
    "propp_function_code": ("Optional Vladimir Propp 31-function tag", "کد اختیاری عملکرد ۳۱گانه پروپ", "PROPP-02 / PROPP-16"),
    "priority_tier": ("6-tier scholarly source priority rank", "اولویت ۶گانه نوع منبع", "PRIMARY_TEXT_MANUSCRIPT"),
    "divergence_axis": ("6 non-judgmental variant divergence dimensions", "محور ۶گانه ثبت اختلاف روایات", "DIV-01 .. DIV-06"),
}


def parse_sql_tables(sql_text: str):
    domain_map = {}
    current_domain = "0. General"
    tables = []

    lines = sql_text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        dom_match = re.match(r"--\s*(DOMAIN\s+\d+:.*)", line)
        if dom_match:
            current_domain = dom_match.group(1).strip()
        tbl_match = re.match(r"CREATE\s+TABLE\s+([a-zA-Z0-9_]+)\s*\(", line, re.IGNORECASE)
        if tbl_match:
            table_name = tbl_match.group(1)
            domain_map[table_name] = current_domain
            i += 1
            col_lines = []
            paren_depth = 1
            while i < len(lines) and paren_depth > 0:
                raw = lines[i]
                # Remove inline comments for depth calculation
                no_comment = raw.split("--")[0]
                paren_depth += no_comment.count("(") - no_comment.count(")")
                if paren_depth > 0:
                    col_lines.append(raw)
                i += 1

            # Join multi-line column definitions cleanly
            fields = []
            buf = ""
            b_depth = 0
            for cl in col_lines:
                stripped = cl.strip()
                if not stripped or stripped.startswith("--"):
                    continue
                code_part = stripped.split("--")[0].strip()
                comment_part = stripped.split("--", 1)[1].strip() if "--" in stripped else ""
                if not code_part:
                    continue
                buf = (buf + " " + code_part).strip()
                b_depth += code_part.count("(") - code_part.count(")")
                if b_depth == 0 and (buf.endswith(",") or stripped == col_lines[-1].strip()):
                    stmt = buf.rstrip(",").strip()
                    buf = ""
                    upper = stmt.upper()
                    if upper.startswith(("PRIMARY KEY", "UNIQUE", "CHECK", "CONSTRAINT", "FOREIGN KEY")):
                        continue
                    parts = stmt.split()
                    if len(parts) < 2:
                        continue
                    fname = parts[0]
                    # Extract data type (handles NUMERIC(5,2), VARCHAR(200), GEOMETRY(Geometry, 4326), vector(1536))
                    rest = stmt[len(fname):].strip()
                    type_match = re.match(
                        r"([A-Za-z0-9_]+(?:\s*\([^)]+\))?(?:\[\])?)",
                        rest
                    )
                    dtype = type_match.group(1) if type_match else parts[1]
                    required = "YES" if ("NOT NULL" in upper or "PRIMARY KEY" in upper) else "NO"
                    constraints = []
                    if "PRIMARY KEY" in upper:
                        constraints.append("PK")
                    if "UNIQUE" in upper:
                        constraints.append("UNIQUE")
                    fk = re.search(r"REFERENCES\s+([a-zA-Z0-9_]+\([^)]+\))", stmt, re.IGNORECASE)
                    if fk:
                        constraints.append("FK -> " + fk.group(1))
                    if "GENERATED ALWAYS" in upper:
                        constraints.append("GENERATED")
                    if "DEFAULT" in upper:
                        constraints.append("HAS DEFAULT")
                    if "CHECK" in upper:
                        constraints.append("CHECK")

                    meta = FIELD_METADATA.get(fname)
                    desc_en = meta[0] if meta else (comment_part if comment_part else f"{fname.replace('_', ' ').title()} attribute on {table_name}")
                    desc_fa = meta[1] if meta else (comment_part if comment_part else f"فیلد {fname} در جدول {table_name}")
                    example = meta[2] if meta else ("UUID" if "UUID" in dtype.upper() else ("TRUE/FALSE" if "BOOL" in dtype.upper() else "—"))
                    fields.append({
                        "domain": current_domain,
                        "table": table_name,
                        "field": fname,
                        "type": dtype,
                        "required": required,
                        "constraints": ", ".join(constraints) if constraints else "—",
                        "desc_en": desc_en,
                        "desc_fa": desc_fa,
                        "example": example
                    })
            tables.append((current_domain, table_name, fields))
            continue
        i += 1
    return tables


def col_letter(idx: int) -> str:
    res = ""
    while idx > 0:
        idx, rem = divmod(idx - 1, 26)
        res = chr(65 + rem) + res
    return res


def build_sheet_xml(rows, col_widths):
    cols_xml = "".join(
        f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>'
        for i, w in enumerate(col_widths, start=1)
    )
    sheet_rows = []
    for r_idx, row in enumerate(rows, start=1):
        style = "1" if r_idx == 1 else ("2" if r_idx % 2 == 0 else "3")
        cells = []
        for c_idx, val in enumerate(row, start=1):
            ref = f"{col_letter(c_idx)}{r_idx}"
            text = escape(str(val if val is not None else ""))
            cells.append(f'<c r="{ref}" t="inlineStr" s="{style}"><is><t xml:space="preserve">{text}</t></is></c>')
        height = ' ht="24" customHeight="1"' if r_idx == 1 else ""
        sheet_rows.append(f'<row r="{r_idx}"{height}>{"".join(cells)}</row>')

    last_col = col_letter(len(col_widths))
    last_row = len(rows)
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<sheetViews><sheetView workbookViewId="0">'
        '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
        '</sheetView></sheetViews>'
        '<sheetFormatPr defaultRowHeight="19"/>'
        f'<cols>{cols_xml}</cols>'
        f'<sheetData>{"".join(sheet_rows)}</sheetData>'
        f'<autoFilter ref="A1:{last_col}{last_row}"/>'
        '</worksheet>'
    )


def write_xlsx(path: Path, sheets):
    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<fonts count="2">'
        '<font><sz val="10"/><name val="Calibri"/></font>'
        '<font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>'
        '</fonts>'
        '<fills count="4">'
        '<fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="gray125"/></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FF1E3A5F"/></patternFill></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FFF4F7FA"/></patternFill></fill>'
        '</fills>'
        '<borders count="2">'
        '<border><left/><right/><top/><bottom/><diagonal/></border>'
        '<border>'
        '<left style="thin"><color rgb="FFD0D7DE"/></left>'
        '<right style="thin"><color rgb="FFD0D7DE"/></right>'
        '<top style="thin"><color rgb="FFD0D7DE"/></top>'
        '<bottom style="thin"><color rgb="FFD0D7DE"/></bottom>'
        '</border>'
        '</borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="4">'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
        '<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf>'
        '<xf numFmtId="0" fontId="0" fillId="3" borderId="1" xfId="0" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>'
        '</cellXfs>'
        '</styleSheet>'
    )

    content_types = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
        '<Default Extension="xml" ContentType="application/xml"/>',
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>',
    ]
    wb_sheets = []
    wb_rels = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
        '<Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>',
    ]

    for idx, (name, _, _) in enumerate(sheets, start=1):
        content_types.append(
            f'<Override PartName="/xl/worksheets/sheet{idx}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        )
        wb_sheets.append(f'<sheet name="{escape(name)}" sheetId="{idx}" r:id="rId{idx}"/>')
        wb_rels.append(
            f'<Relationship Id="rId{idx}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{idx}.xml"/>'
        )

    content_types.append('</Types>')
    wb_rels.append('</Relationships>')

    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets>{"".join(wb_sheets)}</sheets></workbook>'
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        '</Relationships>'
    )

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", "".join(content_types))
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", "".join(wb_rels))
        zf.writestr("xl/styles.xml", styles_xml)
        for idx, (_, rows, widths) in enumerate(sheets, start=1):
            zf.writestr(f"xl/worksheets/sheet{idx}.xml", build_sheet_xml(rows, widths))


def main():
    sql_text = SQL_PATH.read_text(encoding="utf-8")
    tax = json.loads(TAX_PATH.read_text(encoding="utf-8"))
    parsed_tables = parse_sql_tables(sql_text)

    # Sheet 1: Overview & Identifier Registry
    s1_rows = [["Domain", "Tables Count", "Tables Included", "Primary Purpose"]]
    domain_groups = {}
    for dom, tname, _ in parsed_tables:
        domain_groups.setdefault(dom, []).append(tname)
    for dom, tlist in domain_groups.items():
        s1_rows.append([dom, len(tlist), ", ".join(tlist), f"Core tables belonging to {dom}"])
    s1_rows.append(["---", "---", "---", "---"])
    s1_rows.append(["IDENTIFIER LAYER 1", "Internal Project Codes", "NAR-000001, VAR-000001, SRC-000001, CHR-000001, MOT-00001, CON-000001", "Human-readable immutable internal project identifiers"])
    s1_rows.append(["IDENTIFIER LAYER 2", "Technical UUIDs", "UUID v4 (gen_random_uuid)", "System primary/foreign keys across PostgreSQL, API, and Neo4j"])
    s1_rows.append(["IDENTIFIER LAYER 3", "External Scholarly IDs", "ATU, Stith Thompson, Berezkin-Duvakin, Propp, Regional Indexes, Wikidata, PeriodO", "Stored in external_classification_refs; never replaces internal IDs"])

    # Sheet 2: Complete Tables & Fields Dictionary
    s2_rows = [["Domain", "Table Name", "Field Name", "Data Type", "Required", "Constraints / Keys", "Description (EN)", "توضیح (FA)", "Example Value"]]
    for _, _, fields in parsed_tables:
        for f in fields:
            s2_rows.append([
                f["domain"], f["table"], f["field"], f["type"], f["required"],
                f["constraints"], f["desc_en"], f["desc_fa"], f["example"]
            ])

    # Sheet 3: Controlled Enums & Taxonomies
    s3_rows = [["Enum / Vocabulary Group", "Code / Value", "English Label", "Persian Label (فارسی)", "Governance Rule / Notes"]]
    gov = tax["governance_and_quality_enums"]
    for g in gov["evidence_grades"]:
        s3_rows.append(["evidence_grade_enum", g["code"], g["label_en"], g["label_fa"], "Quality of documentary provenance, not literal truth of story"])
    for c in gov["confidence_levels"]:
        s3_rows.append(["confidence_level_enum", c, c.title(), c, "Applied independently across 4 dimensions (Source/Cultural/Chronological/Relationship)"])
    for tc in gov["text_completeness_statuses"]:
        s3_rows.append(["text_completeness_enum", tc["code"], tc["code"].replace("_", " ").title(), tc["label_fa"], "RECONSTRUCTED/LOST/REFERENCED require mandatory documentation_status_note"])
    for st in gov["record_workflow_statuses"]:
        s3_rows.append(["record_workflow_enum", st, st.replace("_", " ").title(), st, "All transitions logged in audit_change_logs"])
    for rt in gov["relationship_types"]:
        s3_rows.append(["relationship_type_enum", rt, rt.replace("_", " ").title(), rt, "Requires explicit hypothesis + supporting/contradicting evidence"])
    for om in gov["origin_explanation_models"]:
        s3_rows.append(["origin_explanation_enum", om, om.replace("_", " ").title(), om, "Never inferred solely from textual similarity"])
    for dv in gov["variant_divergence_axes"]:
        s3_rows.append(["divergence_axis_enum", dv["code"], dv["label_en"], dv["label_fa"], "Non-judgmental comparison between variants"])
    for stier in gov["source_priority_tiers"]:
        s3_rows.append(["source_priority_tier_enum", stier["code"], f"Tier {stier['tier']}", stier["label_fa"], "6-tier scholarly source hierarchy"])
    for bel in tax["religious_traditions"]["community_belief_statuses"]:
        s3_rows.append(["belief_statuses", bel["code"], bel["label_en"], bel["label_fa"], "Respects community's own belief status independently of genre"])

    # Sheet 4: Views & Triggers
    s4_rows = [
        ["Object Name", "Object Type", "Domain / Purpose", "Key Outputs & Behavior"],
        ["trg_enforce_variant_publication_governance", "BEFORE Trigger on story_variants", "Research Governance Guardrail", "Blocks PUBLISHED status if ai_assisted=TRUE without human verified_by_researcher_id, or if zero sources & no documentation_status_note (Principle #1)."],
        ["vw_global_coverage_kpis", "Analytical SQL View", "Global Coverage Dashboard", "Live computation of all 9 KPIs: cultures_identified, sources_catalogued, narratives_collected, variants_documented, motifs_indexed, languages_covered, primary_sources, open_research_gaps, verified_records."],
        ["vw_regional_coverage_matrix", "Analytical SQL View", "Anti-Bias Monitoring (12 Regions)", "Per-region breakdown of communities, variants, sources, oral archives, and open research gaps across REG-01..REG-12."],
        ["vw_knowledge_graph_edges", "Graph Abstraction View", "Lean Knowledge Graph Layer", "Unified edge stream (Story->Motif, Story->Character, Story->Source, Story->Community, Story<->Story Hypotheses) powering Myth & Motif Network on PostgreSQL before Neo4j."]
    ]

    write_xlsx(OUT_XLSX, [
        ("01_Overview_Domains", s1_rows, [32, 16, 48, 52]),
        ("02_Tables_and_Fields", s2_rows, [28, 26, 26, 22, 11, 28, 40, 38, 30]),
        ("03_Controlled_Enums", s3_rows, [26, 28, 28, 36, 48]),
        ("04_Views_and_Triggers", s4_rows, [38, 24, 28, 72]),
    ])
    print(f"Generated {OUT_XLSX} with {len(parsed_tables)} tables and {len(s2_rows) - 1} documented fields.")


if __name__ == "__main__":
    main()
