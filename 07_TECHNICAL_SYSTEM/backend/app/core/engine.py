"""
AtlasDomainEngine — Core Relational, Semantic, Graph, Comparative,
Governance & Open-Data Export Service (Release v1.0.0).

Runs zero-setup against a persistent SQLite database hydrated directly from:
  - 02_TAXONOMY/global_narrative_taxonomy_v1.1.json
  - 05_SOURCE_REGISTRY/global_source_registry_v1.json
  - 06_PILOT_DATASET/pilot_dataset_v1.json
  - 06_PILOT_DATASET/wave1_antibiased_expansion.json
While exposing identical domain contracts for PostgreSQL 16 + PostGIS + pgvector in Docker.
"""

import csv
import io
import json
import math
import re
import sqlite3
import uuid
from collections import Counter, deque
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .governance import (
    ELEVATED_ROLES,
    GovernanceError,
    can_view_variant,
    normalize_role,
    serialize_variant_for_role,
    validate_status_transition,
)

REPO_ROOT = Path(__file__).resolve().parents[4]
TAX_V11_PATH = REPO_ROOT / "02_TAXONOMY" / "global_narrative_taxonomy_v1.1.json"
REG_PATH = REPO_ROOT / "05_SOURCE_REGISTRY" / "global_source_registry_v1.json"
PILOT_PATH = REPO_ROOT / "06_PILOT_DATASET" / "pilot_dataset_v1.json"
WAVE1_PATH = REPO_ROOT / "06_PILOT_DATASET" / "wave1_antibiased_expansion.json"
DEFAULT_DB_PATH = REPO_ROOT / "07_TECHNICAL_SYSTEM" / "backend" / "data" / "atlas_mvp.db"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def tokenize(text: str) -> List[str]:
    cleaned = re.sub(r"[^\w\u0600-\u06FF]+", " ", (text or "").lower())
    words = [w for w in cleaned.split() if len(w) >= 2]
    # Add character 3-grams for cross-script / morphological fuzzy similarity
    grams = []
    for w in words:
        if len(w) >= 4:
            for i in range(len(w) - 2):
                grams.append("~" + w[i : i + 3])
    return words + grams


class AtlasDomainEngine:
    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or DEFAULT_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.taxonomy = json.loads(TAX_V11_PATH.read_text(encoding="utf-8"))
        self._init_db()
        self._build_semantic_index()

    @contextmanager
    def _connect(self):
        con = sqlite3.connect(str(self.db_path), timeout=10.0)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON;")
        con.execute("PRAGMA busy_timeout = 5000;")
        try:
            yield con
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            con.close()

    def _init_db(self) -> None:
        with self._connect() as con:
            con.execute("PRAGMA journal_mode = WAL;")
            con.execute("PRAGMA synchronous = NORMAL;")
            con.execute("PRAGMA temp_store = MEMORY;")
            con.executescript("""
            CREATE TABLE IF NOT EXISTS regions (
                region_code TEXT PRIMARY KEY,
                name_en TEXT NOT NULL,
                name_fa TEXT
            );
            CREATE TABLE IF NOT EXISTS communities (
                community_code TEXT PRIMARY KEY,
                region_code TEXT NOT NULL REFERENCES regions(region_code),
                sphere TEXT NOT NULL,
                name_en TEXT NOT NULL,
                endonym TEXT,
                lang TEXT,
                living INTEGER DEFAULT 1,
                under_documented INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS sources (
                source_code TEXT PRIMARY KEY,
                region_code TEXT,
                priority_tier TEXT NOT NULL,
                source_type TEXT NOT NULL,
                title_en TEXT NOT NULL,
                original_title TEXT,
                repository_name TEXT,
                shelfmark_archive_id TEXT,
                digital_url TEXT,
                original_text_copyright TEXT,
                translation_copyright TEXT,
                scan_media_copyright TEXT,
                access_level TEXT DEFAULT 'PUBLIC',
                community_consent TEXT DEFAULT 'NOT_APPLICABLE',
                evidence_grade TEXT DEFAULT 'U'
            );
            CREATE TABLE IF NOT EXISTS motifs (
                code TEXT PRIMARY KEY,
                label_en TEXT NOT NULL,
                label_fa TEXT,
                thompson TEXT,
                berezkin TEXT,
                atu TEXT
            );
            CREATE TABLE IF NOT EXISTS characters (
                code TEXT PRIMARY KEY,
                name_en TEXT NOT NULL,
                native_name TEXT,
                category TEXT NOT NULL,
                subtype TEXT,
                community_code TEXT REFERENCES communities(community_code)
            );
            CREATE TABLE IF NOT EXISTS locations (
                code TEXT PRIMARY KEY,
                name_en TEXT NOT NULL,
                category TEXT NOT NULL,
                geometry_mode TEXT NOT NULL,
                lon REAL,
                lat REAL,
                region_code TEXT REFERENCES regions(region_code)
            );
            CREATE TABLE IF NOT EXISTS narrative_families (
                code TEXT PRIMARY KEY,
                title_en TEXT NOT NULL,
                summary_en TEXT NOT NULL,
                origin_lo INTEGER,
                origin_hi INTEGER,
                attestation_lo INTEGER,
                attestation_hi INTEGER,
                evidence_grade TEXT DEFAULT 'A'
            );
            CREATE TABLE IF NOT EXISTS story_variants (
                code TEXT PRIMARY KEY,
                family_code TEXT NOT NULL REFERENCES narrative_families(code),
                title_en TEXT NOT NULL,
                local_title TEXT,
                community_code TEXT REFERENCES communities(community_code),
                region_code TEXT REFERENCES regions(region_code),
                religion_code TEXT,
                belief_code TEXT,
                location_code TEXT REFERENCES locations(code),
                text_completeness TEXT NOT NULL DEFAULT 'SUMMARY_ONLY',
                documentation_status_note TEXT,
                summary_en TEXT NOT NULL,
                original_full_text TEXT,
                origin_lo INTEGER,
                origin_hi INTEGER,
                oral_comp_lo INTEGER,
                oral_comp_hi INTEGER,
                written_lo INTEGER,
                written_hi INTEGER,
                oral_doc_lo INTEGER,
                oral_doc_hi INTEGER,
                ms_lo INTEGER,
                ms_hi INTEGER,
                evidence_grade TEXT NOT NULL DEFAULT 'U',
                source_confidence TEXT NOT NULL DEFAULT 'UNCERTAIN',
                cultural_confidence TEXT NOT NULL DEFAULT 'UNCERTAIN',
                chronological_confidence TEXT NOT NULL DEFAULT 'UNCERTAIN',
                access_level TEXT NOT NULL DEFAULT 'PUBLIC',
                community_consent TEXT NOT NULL DEFAULT 'NOT_APPLICABLE',
                sacred_sensitive_flag INTEGER NOT NULL DEFAULT 0,
                cultural_warning_note TEXT,
                research_status TEXT NOT NULL DEFAULT 'DRAFT',
                ai_assisted INTEGER NOT NULL DEFAULT 0,
                verified_by TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                CHECK (
                    text_completeness NOT IN ('RECONSTRUCTED','LOST_NARRATIVE','REFERENCED')
                    OR (documentation_status_note IS NOT NULL AND length(trim(documentation_status_note)) > 0)
                )
            );
            CREATE TABLE IF NOT EXISTS variant_sources (
                variant_code TEXT NOT NULL REFERENCES story_variants(code) ON DELETE CASCADE,
                source_code TEXT NOT NULL REFERENCES sources(source_code),
                page_folio_section TEXT NOT NULL,
                is_primary INTEGER DEFAULT 1,
                PRIMARY KEY (variant_code, source_code, page_folio_section)
            );
            CREATE TABLE IF NOT EXISTS variant_genres (
                variant_code TEXT NOT NULL REFERENCES story_variants(code) ON DELETE CASCADE,
                genre_code TEXT NOT NULL,
                PRIMARY KEY (variant_code, genre_code)
            );
            CREATE TABLE IF NOT EXISTS variant_themes (
                variant_code TEXT NOT NULL REFERENCES story_variants(code) ON DELETE CASCADE,
                theme_code TEXT NOT NULL,
                PRIMARY KEY (variant_code, theme_code)
            );
            CREATE TABLE IF NOT EXISTS variant_motifs (
                variant_code TEXT NOT NULL REFERENCES story_variants(code) ON DELETE CASCADE,
                motif_code TEXT NOT NULL REFERENCES motifs(code),
                PRIMARY KEY (variant_code, motif_code)
            );
            CREATE TABLE IF NOT EXISTS variant_characters (
                variant_code TEXT NOT NULL REFERENCES story_variants(code) ON DELETE CASCADE,
                character_code TEXT NOT NULL REFERENCES characters(code),
                narrative_role TEXT DEFAULT 'KEY_ACTOR',
                PRIMARY KEY (variant_code, character_code)
            );
            CREATE TABLE IF NOT EXISTS narrative_events (
                variant_code TEXT NOT NULL REFERENCES story_variants(code) ON DELETE CASCADE,
                seq INTEGER NOT NULL,
                event_type_code TEXT NOT NULL,
                propp_function_code TEXT,
                description_en TEXT NOT NULL,
                PRIMARY KEY (variant_code, seq)
            );
            CREATE TABLE IF NOT EXISTS variant_divergences (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                variant_a TEXT NOT NULL REFERENCES story_variants(code) ON DELETE CASCADE,
                variant_b TEXT NOT NULL REFERENCES story_variants(code) ON DELETE CASCADE,
                axis TEXT NOT NULL,
                summary_en TEXT NOT NULL,
                a_detail TEXT NOT NULL,
                b_detail TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS hypotheses (
                code TEXT PRIMARY KEY,
                source_variant TEXT NOT NULL REFERENCES story_variants(code) ON DELETE CASCADE,
                target_variant TEXT NOT NULL REFERENCES story_variants(code) ON DELETE CASCADE,
                rel_type TEXT NOT NULL,
                origin_model TEXT NOT NULL,
                statement TEXT NOT NULL,
                supporting_evidence TEXT NOT NULL,
                contradicting_evidence TEXT,
                confidence TEXT NOT NULL,
                similarity_only INTEGER NOT NULL DEFAULT 0,
                review_status TEXT NOT NULL DEFAULT 'SCHOLARLY_REVIEWED'
            );
            CREATE TABLE IF NOT EXISTS research_gaps (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                region_code TEXT REFERENCES regions(region_code),
                category TEXT NOT NULL,
                severity TEXT NOT NULL,
                description TEXT NOT NULL,
                is_resolved INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS audit_change_logs (
                log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                table_name TEXT NOT NULL,
                record_code TEXT NOT NULL,
                action_type TEXT NOT NULL,
                old_status TEXT,
                new_status TEXT,
                changed_by TEXT NOT NULL,
                changed_at TEXT NOT NULL,
                reason TEXT
            );
            CREATE TABLE IF NOT EXISTS access_review_requests (
                request_id TEXT PRIMARY KEY,
                target_variant_code TEXT NOT NULL REFERENCES story_variants(code),
                requester_name TEXT NOT NULL,
                community_affiliation TEXT,
                request_type TEXT NOT NULL,
                request_details TEXT NOT NULL,
                request_status TEXT NOT NULL DEFAULT 'OPEN',
                submitted_at TEXT NOT NULL
            );
            """)

            existing = con.execute("SELECT COUNT(*) FROM story_variants").fetchone()[0]
            if existing == 0:
                self._seed_from_pilot(con)

    def _seed_from_pilot(self, con: sqlite3.Connection) -> None:
        reg = json.loads(REG_PATH.read_text(encoding="utf-8"))
        pilot = json.loads(PILOT_PATH.read_text(encoding="utf-8"))
        wave1 = json.loads(WAVE1_PATH.read_text(encoding="utf-8")) if WAVE1_PATH.exists() else {}
        now = utc_now_iso()

        all_communities = list(pilot["communities"]) + list(wave1.get("additional_communities", []))
        all_sources = list(reg["sources"]) + list(wave1.get("additional_sources", []))
        all_motifs = list(pilot["motifs"]) + list(wave1.get("additional_motifs", []))
        all_characters = list(pilot["characters"]) + list(wave1.get("additional_characters", []))
        all_locations = list(pilot["locations"]) + list(wave1.get("additional_locations", []))
        all_variants = list(pilot["story_variants"]) + list(wave1.get("additional_variants", []))
        all_divergences = list(pilot["variant_divergences"]) + list(wave1.get("additional_divergences", []))
        all_hypotheses = list(pilot["hypotheses"]) + list(wave1.get("additional_hypotheses", []))

        for r in self.taxonomy["geographic_cultural_hierarchy"]["regions"]:
            con.execute(
                "INSERT OR IGNORE INTO regions VALUES (?, ?, ?)",
                (r["code"], r["label_en"], r["label_fa"]),
            )
        for c in all_communities:
            con.execute(
                "INSERT OR IGNORE INTO communities VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    c["community_code"], c["region_code"], c["sphere"], c["name_en"],
                    c["endonym"], c["lang"], int(c["living"]), int(c["under_documented"]),
                ),
            )
        for s in all_sources:
            con.execute(
                "INSERT OR IGNORE INTO sources VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    s["source_code"], s["region_code"], s["priority_tier"], s["source_type"],
                    s["title_en"], s.get("original_title"), s.get("repository_name"),
                    s.get("shelfmark_archive_id"), s.get("digital_url"),
                    s["original_text_copyright"], s["translation_copyright"],
                    s["scan_media_copyright"], s["access_level"],
                    s["community_consent"], s["evidence_grade"],
                ),
            )
        for m in all_motifs:
            con.execute(
                "INSERT OR IGNORE INTO motifs VALUES (?,?,?,?,?,?)",
                (m["code"], m["label_en"], m["label_fa"], m.get("thompson"), m.get("berezkin"), m.get("atu")),
            )
        for ch in all_characters:
            con.execute(
                "INSERT OR IGNORE INTO characters VALUES (?,?,?,?,?,?)",
                (ch["code"], ch["name_en"], ch["native"], ch["cat"], ch["sub"], ch["community"]),
            )
        for loc in all_locations:
            con.execute(
                "INSERT OR IGNORE INTO locations VALUES (?,?,?,?,?,?,?)",
                (loc["code"], loc["name_en"], loc["cat"], loc["mode"], loc["lon"], loc["lat"], loc["region"]),
            )
        for f in pilot["narrative_families"]:
            con.execute(
                "INSERT OR IGNORE INTO narrative_families VALUES (?,?,?,?,?,?,?,?)",
                (f["code"], f["title_en"], f["summary_en"], f["origin"][0], f["origin"][1], f["attestation"][0], f["attestation"][1], f["grade"]),
            )

        for v in all_variants:
            orig = v.get("origin_range") or [None, None]
            ocomp = v.get("oral_comp_range") or [None, None]
            writ = v.get("written_range") or [None, None]
            odoc = v.get("oral_range") or [None, None]
            ms = v.get("ms_range") or [None, None]
            sample_full = (
                f"[Original / Restricted Primary Text Slot for {v['local_title'] or v['title_en']}]"
                if v["completeness"] in ("COMPLETE_TEXT", "PARTIAL_TEXT")
                else None
            )
            con.execute(
                """INSERT OR IGNORE INTO story_variants VALUES
                (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    v["code"], v["family"], v["title_en"], v.get("local_title"),
                    v["community"], v["region"], v["religion"], v["belief"], v.get("location"),
                    v["completeness"], v.get("doc_note"), v["summary_en"], sample_full,
                    orig[0], orig[1], ocomp[0], ocomp[1], writ[0], writ[1], odoc[0], odoc[1], ms[0], ms[1],
                    v["grade"], v["conf"][0], v["conf"][1], v["conf"][2],
                    v["access"], v.get("consent", "NOT_APPLICABLE"), int(v.get("sacred_flag", False)),
                    v.get("doc_note") if v.get("sacred_flag") else None,
                    "PUBLISHED", 1, "Lead Pilot & Wave-1 Curator", now, now,
                ),
            )
            con.execute(
                "INSERT OR IGNORE INTO variant_sources VALUES (?, ?, ?, 1)",
                (v["code"], v["source_code"], v["citation"]),
            )
            for gc in v.get("genres", []):
                con.execute("INSERT OR IGNORE INTO variant_genres VALUES (?, ?)", (v["code"], gc))
            for tc in v.get("themes", []):
                con.execute("INSERT OR IGNORE INTO variant_themes VALUES (?, ?)", (v["code"], tc))
            for mc in v.get("motifs", []):
                con.execute("INSERT OR IGNORE INTO variant_motifs VALUES (?, ?)", (v["code"], mc))
            for chc in v.get("characters", []):
                con.execute("INSERT OR IGNORE INTO variant_characters VALUES (?, ?, 'KEY_ACTOR')", (v["code"], chc))
            for ev in v.get("events", []):
                con.execute(
                    "INSERT OR IGNORE INTO narrative_events VALUES (?, ?, ?, ?, ?)",
                    (v["code"], ev["seq"], ev["code"], ev.get("propp"), ev["desc"]),
                )

        for d in all_divergences:
            con.execute(
                "INSERT INTO variant_divergences (variant_a, variant_b, axis, summary_en, a_detail, b_detail) VALUES (?,?,?,?,?,?)",
                (d["variant_a"], d["variant_b"], d["axis"], d["summary_en"], d["a_detail"], d["b_detail"]),
            )
        for h in all_hypotheses:
            con.execute(
                "INSERT OR IGNORE INTO hypotheses VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (
                    h["code"], h["source_variant"], h["target_variant"], h["rel_type"],
                    h["origin_model"], h["statement"], h["supporting"], h["contradicting"],
                    h["confidence"], int(h["similarity_only"]), "SCHOLARLY_REVIEWED",
                ),
            )
        for g in pilot["research_gaps"]:
            con.execute(
                "INSERT INTO research_gaps (region_code, category, severity, description, is_resolved) VALUES (?,?,?,?,0)",
                (g["region"], g["category"], g["severity"], g["desc"]),
            )
        con.execute(
            "INSERT INTO audit_change_logs (table_name, record_code, action_type, new_status, changed_by, changed_at, reason) VALUES (?,?,?,?,?,?,?)",
            (
                "story_variants",
                "RELEASE-V1.0-SEED",
                "INSERT",
                "PUBLISHED",
                "Lead Pilot & Wave-1 Curator",
                now,
                f"Release v1.0.0 balanced global hydration ({len(all_variants)} verified variants across 12 regions, {len(all_sources)} sources).",
            ),
        )
        con.commit()

    def _build_semantic_index(self) -> None:
        """Build lightweight TF-IDF + char-ngram vector index for zero-setup semantic similarity search."""
        with self._connect() as con:
            rows = con.execute("""
                SELECT v.code, v.title_en, v.local_title, v.summary_en, c.name_en AS comm,
                       GROUP_CONCAT(m.label_en, ' ') AS motif_labels
                FROM story_variants v
                LEFT JOIN communities c ON c.community_code = v.community_code
                LEFT JOIN variant_motifs vm ON vm.variant_code = v.code
                LEFT JOIN motifs m ON m.code = vm.motif_code
                GROUP BY v.code
            """).fetchall()

        self._doc_tokens: Dict[str, Counter] = {}
        df: Counter = Counter()
        for r in rows:
            blob = " ".join(filter(None, [r["title_en"], r["local_title"], r["summary_en"], r["comm"], r["motif_labels"]]))
            toks = Counter(tokenize(blob))
            self._doc_tokens[r["code"]] = toks
            for term in toks:
                df[term] += 1

        n_docs = max(len(rows), 1)
        self._idf = {t: math.log((1 + n_docs) / (1 + cnt)) + 1.0 for t, cnt in df.items()}
        self._doc_vecs: Dict[str, Tuple[Dict[str, float], float]] = {}
        for code, tf in self._doc_tokens.items():
            vec = {t: freq * self._idf.get(t, 1.0) for t, freq in tf.items()}
            norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
            self._doc_vecs[code] = (vec, norm)

    def _hydrate_variants_batch(self, con: sqlite3.Connection, rows: List[sqlite3.Row], role: str) -> List[Dict[str, Any]]:
        """Batch-hydrates variants in O(1) SQL queries instead of N+1 per-variant lookups."""
        visible_dicts = []
        for r in rows:
            rd = dict(r)
            if can_view_variant(rd, role):
                visible_dicts.append(rd)
        if not visible_dicts:
            return []

        codes = [d["code"] for d in visible_dicts]
        placeholders = ",".join(["?"] * len(codes))

        comms = {
            r["community_code"]: dict(r)
            for r in con.execute("SELECT community_code, name_en, endonym, sphere, lang FROM communities")
        }
        regs = {
            r["region_code"]: dict(r)
            for r in con.execute("SELECT region_code, name_en, name_fa FROM regions")
        }
        locs = {
            r["code"]: dict(r)
            for r in con.execute("SELECT code, name_en, category, geometry_mode, lon, lat FROM locations")
        }

        genres_map: Dict[str, List[str]] = {c: [] for c in codes}
        for r in con.execute(f"SELECT variant_code, genre_code FROM variant_genres WHERE variant_code IN ({placeholders})", codes):
            genres_map[r["variant_code"]].append(r["genre_code"])

        themes_map: Dict[str, List[str]] = {c: [] for c in codes}
        for r in con.execute(f"SELECT variant_code, theme_code FROM variant_themes WHERE variant_code IN ({placeholders})", codes):
            themes_map[r["variant_code"]].append(r["theme_code"])

        motifs_map: Dict[str, List[Dict[str, Any]]] = {c: [] for c in codes}
        for r in con.execute(
            f"""SELECT vm.variant_code, m.code, m.label_en, m.label_fa, m.thompson, m.berezkin, m.atu
                FROM variant_motifs vm JOIN motifs m ON m.code=vm.motif_code
                WHERE vm.variant_code IN ({placeholders})""",
            codes,
        ):
            rd = dict(r)
            vc = rd.pop("variant_code")
            motifs_map[vc].append(rd)

        chars_map: Dict[str, List[Dict[str, Any]]] = {c: [] for c in codes}
        for r in con.execute(
            f"""SELECT vc.variant_code, ch.code, ch.name_en, ch.native_name, ch.category, ch.subtype, vc.narrative_role
                FROM variant_characters vc JOIN characters ch ON ch.code=vc.character_code
                WHERE vc.variant_code IN ({placeholders})""",
            codes,
        ):
            rd = dict(r)
            vc = rd.pop("variant_code")
            chars_map[vc].append(rd)

        sources_map: Dict[str, List[Dict[str, Any]]] = {c: [] for c in codes}
        for r in con.execute(
            f"""SELECT vs.variant_code, s.source_code, s.title_en, s.priority_tier, s.repository_name,
                       s.shelfmark_archive_id, s.evidence_grade, vs.page_folio_section,
                       s.original_text_copyright, s.translation_copyright
                FROM variant_sources vs JOIN sources s ON s.source_code=vs.source_code
                WHERE vs.variant_code IN ({placeholders})""",
            codes,
        ):
            rd = dict(r)
            vc = rd.pop("variant_code")
            sources_map[vc].append(rd)

        events_map: Dict[str, List[Dict[str, Any]]] = {c: [] for c in codes}
        for r in con.execute(
            f"""SELECT variant_code, seq, event_type_code, propp_function_code, description_en
                FROM narrative_events WHERE variant_code IN ({placeholders}) ORDER BY seq""",
            codes,
        ):
            rd = dict(r)
            vc = rd.pop("variant_code")
            events_map[vc].append(rd)

        out = []
        for d in visible_dicts:
            code = d["code"]
            d["sacred_sensitive_flag"] = bool(d.get("sacred_sensitive_flag"))
            d["ai_assisted"] = bool(d.get("ai_assisted"))
            comm = comms.get(d["community_code"])
            reg = regs.get(d["region_code"])
            loc = locs.get(d.get("location_code")) if d.get("location_code") else None
            d["community_name"] = comm["name_en"] if comm else None
            d["community_endonym"] = comm["endonym"] if comm else None
            d["cultural_sphere"] = comm["sphere"] if comm else None
            d["language_code"] = comm["lang"] if comm else None
            d["region_name_en"] = reg["name_en"] if reg else None
            d["region_name_fa"] = reg["name_fa"] if reg else None
            d["location"] = dict(loc) if loc else None
            d["genres"] = genres_map[code]
            d["themes"] = themes_map[code]
            d["motifs"] = motifs_map[code]
            d["characters"] = chars_map[code]
            d["sources"] = sources_map[code]
            d["events"] = events_map[code]
            out.append(serialize_variant_for_role(d, role))
        return out

    def _hydrate_variant(self, con: sqlite3.Connection, row: sqlite3.Row, role: str) -> Dict[str, Any]:
        d = dict(row)
        code = d["code"]
        d["sacred_sensitive_flag"] = bool(d.get("sacred_sensitive_flag"))
        d["ai_assisted"] = bool(d.get("ai_assisted"))

        comm = con.execute("SELECT name_en, endonym, sphere, lang FROM communities WHERE community_code=?", (d["community_code"],)).fetchone()
        reg = con.execute("SELECT name_en, name_fa FROM regions WHERE region_code=?", (d["region_code"],)).fetchone()
        loc = con.execute("SELECT code, name_en, category, geometry_mode, lon, lat FROM locations WHERE code=?", (d["location_code"],)).fetchone() if d.get("location_code") else None

        d["community_name"] = comm["name_en"] if comm else None
        d["community_endonym"] = comm["endonym"] if comm else None
        d["cultural_sphere"] = comm["sphere"] if comm else None
        d["language_code"] = comm["lang"] if comm else None
        d["region_name_en"] = reg["name_en"] if reg else None
        d["region_name_fa"] = reg["name_fa"] if reg else None
        d["location"] = dict(loc) if loc else None

        d["genres"] = [r["genre_code"] for r in con.execute("SELECT genre_code FROM variant_genres WHERE variant_code=?", (code,))]
        d["themes"] = [r["theme_code"] for r in con.execute("SELECT theme_code FROM variant_themes WHERE variant_code=?", (code,))]
        d["motifs"] = [dict(r) for r in con.execute("""
            SELECT m.code, m.label_en, m.label_fa, m.thompson, m.berezkin, m.atu
            FROM variant_motifs vm JOIN motifs m ON m.code=vm.motif_code WHERE vm.variant_code=?
        """, (code,))]
        d["characters"] = [dict(r) for r in con.execute("""
            SELECT ch.code, ch.name_en, ch.native_name, ch.category, ch.subtype, vc.narrative_role
            FROM variant_characters vc JOIN characters ch ON ch.code=vc.character_code WHERE vc.variant_code=?
        """, (code,))]
        d["sources"] = [dict(r) for r in con.execute("""
            SELECT s.source_code, s.title_en, s.priority_tier, s.repository_name, s.shelfmark_archive_id,
                   s.evidence_grade, vs.page_folio_section, s.original_text_copyright, s.translation_copyright
            FROM variant_sources vs JOIN sources s ON s.source_code=vs.source_code WHERE vs.variant_code=?
        """, (code,))]
        d["events"] = [dict(r) for r in con.execute(
            "SELECT seq, event_type_code, propp_function_code, description_en FROM narrative_events WHERE variant_code=? ORDER BY seq",
            (code,),
        )]
        return serialize_variant_for_role(d, role)

    # ------------------------------------------------------------------------
    # READ & MULTI-DIMENSIONAL SEARCH ENDPOINTS
    # ------------------------------------------------------------------------
    def health(self) -> Dict[str, Any]:
        with self._connect() as con:
            v_cnt = con.execute("SELECT COUNT(*) FROM story_variants").fetchone()[0]
            s_cnt = con.execute("SELECT COUNT(*) FROM sources").fetchone()[0]
        return {
            "status": "ok",
            "version": "1.0.0",
            "engine": "unified-relational-semantic-v1.0",
            "variants_loaded": v_cnt,
            "sources_loaded": s_cnt,
            "taxonomy_version": self.taxonomy["schema_metadata"]["version"],
        }

    def list_families(self) -> List[Dict[str, Any]]:
        with self._connect() as con:
            rows = con.execute("""
                SELECT f.*, COUNT(v.code) AS variant_count
                FROM narrative_families f
                LEFT JOIN story_variants v ON v.family_code = f.code
                GROUP BY f.code ORDER BY f.code
            """).fetchall()
            return [dict(r) for r in rows]

    def search_variants(self, params: Dict[str, Any], role: str) -> Dict[str, Any]:
        role = normalize_role(role)
        where = ["1=1"]
        args: List[Any] = []

        if params.get("family"):
            where.append("v.family_code = ?")
            args.append(params["family"])
        if params.get("region"):
            where.append("v.region_code = ?")
            args.append(params["region"])
        if params.get("community"):
            comms = [c.strip() for c in str(params["community"]).split(",") if c.strip()]
            where.append(f"v.community_code IN ({','.join(['?']*len(comms))})")
            args.extend(comms)
        if params.get("religion"):
            where.append("v.religion_code = ?")
            args.append(params["religion"])
        if params.get("completeness"):
            where.append("v.text_completeness = ?")
            args.append(params["completeness"])
        if params.get("evidence_grade"):
            where.append("v.evidence_grade = ?")
            args.append(params["evidence_grade"])
        if params.get("status"):
            where.append("v.research_status = ?")
            args.append(params["status"])
        if params.get("motif"):
            where.append("EXISTS (SELECT 1 FROM variant_motifs vm WHERE vm.variant_code=v.code AND vm.motif_code=?)")
            args.append(params["motif"])
        if params.get("theme"):
            where.append("EXISTS (SELECT 1 FROM variant_themes vt WHERE vt.variant_code=v.code AND vt.theme_code=?)")
            args.append(params["theme"])
        if params.get("genre"):
            where.append("EXISTS (SELECT 1 FROM variant_genres vg WHERE vg.variant_code=v.code AND vg.genre_code=?)")
            args.append(params["genre"])
        if params.get("written_from") is not None and str(params.get("written_from")) != "":
            where.append("v.written_hi IS NOT NULL AND v.written_hi > ?")
            args.append(int(params["written_from"]))
        if params.get("written_to") is not None and str(params.get("written_to")) != "":
            where.append("v.written_lo IS NOT NULL AND v.written_lo < ?")
            args.append(int(params["written_to"]))
        if params.get("q"):
            q = f"%{params['q']}%"
            where.append("(v.title_en LIKE ? OR v.local_title LIKE ? OR v.summary_en LIKE ? OR v.code LIKE ?)")
            args.extend([q, q, q, q])

        sql = f"SELECT v.* FROM story_variants v WHERE {' AND '.join(where)} ORDER BY v.code"
        with self._connect() as con:
            rows = con.execute(sql, args).fetchall()
            items = self._hydrate_variants_batch(con, rows, role)
        return {"count": len(items), "role": role, "items": items}

    def get_variant(self, code: str, role: str) -> Dict[str, Any]:
        role = normalize_role(role)
        with self._connect() as con:
            row = con.execute("SELECT * FROM story_variants WHERE code = ?", (code,)).fetchone()
            if not row:
                raise GovernanceError(f"Variant '{code}' not found.", status_code=404)
            if not can_view_variant(dict(row), role):
                raise GovernanceError(f"Access denied to variant '{code}' for role '{role}'.", status_code=403)
            item = self._hydrate_variant(con, row, role)
            item["divergences"] = [dict(r) for r in con.execute(
                "SELECT * FROM variant_divergences WHERE variant_a=? OR variant_b=?", (code, code)
            )]
            item["hypotheses"] = [dict(r) for r in con.execute(
                "SELECT * FROM hypotheses WHERE source_variant=? OR target_variant=?", (code, code)
            )]
            return item

    def semantic_search(self, query: str, role: str, top_k: int = 8) -> Dict[str, Any]:
        """Vector cosine similarity search (TF-IDF/ngram locally; pgvector Embeddings in Postgres)."""
        role = normalize_role(role)
        q_toks = Counter(tokenize(query))
        if not q_toks:
            return {"query": query, "count": 0, "items": []}
        q_vec = {t: freq * self._idf.get(t, 1.0) for t, freq in q_toks.items()}
        q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0

        scored = []
        for code, (d_vec, d_norm) in self._doc_vecs.items():
            dot = sum(val * d_vec.get(t, 0.0) for t, val in q_vec.items())
            sim = dot / (q_norm * d_norm)
            if sim > 0.02:
                scored.append((sim, code))
        scored.sort(reverse=True)

        results = []
        with self._connect() as con:
            for sim, code in scored[:top_k * 2]:
                row = con.execute("SELECT * FROM story_variants WHERE code=?", (code,)).fetchone()
                if row and can_view_variant(dict(row), role):
                    item = self._hydrate_variant(con, row, role)
                    item["semantic_score"] = round(sim, 4)
                    results.append(item)
                    if len(results) >= top_k:
                        break
        return {
            "query": query,
            "note": "Semantic similarity surfaces candidate parallels only; it NEVER asserts historical kinship automatically.",
            "count": len(results),
            "items": results,
        }

    # ------------------------------------------------------------------------
    # COMPARATIVE ENGINE & KNOWLEDGE GRAPH
    # ------------------------------------------------------------------------
    def compare_variants(self, codes: List[str], role: str) -> Dict[str, Any]:
        if len(codes) < 2:
            raise GovernanceError("Provide at least 2 variant codes to compare.", status_code=400)
        variants = [self.get_variant(c, role) for c in codes[:5]]

        motif_sets = [{m["code"] for m in v["motifs"]} for v in variants]
        shared_motifs = sorted(list(set.intersection(*motif_sets))) if motif_sets else []
        all_motifs = sorted(list(set.union(*motif_sets))) if motif_sets else []

        theme_sets = [set(v["themes"]) for v in variants]
        shared_themes = sorted(list(set.intersection(*theme_sets))) if theme_sets else []

        placeholders = ",".join(["?"] * len(codes))
        with self._connect() as con:
            divs = [dict(r) for r in con.execute(
                f"SELECT * FROM variant_divergences WHERE variant_a IN ({placeholders}) AND variant_b IN ({placeholders})",
                codes + codes,
            )]
            hyps = [dict(r) for r in con.execute(
                f"SELECT * FROM hypotheses WHERE source_variant IN ({placeholders}) AND target_variant IN ({placeholders})",
                codes + codes,
            )]

        return {
            "compared_codes": codes,
            "variants": variants,
            "shared_motifs": shared_motifs,
            "all_motifs": all_motifs,
            "shared_themes": shared_themes,
            "logged_divergences": divs,
            "comparative_hypotheses": hyps,
            "scholarly_warning": "Shared motifs do not prove shared ancestry; review contradicting_evidence on every hypothesis.",
        }

    def knowledge_graph(
        self, center: Optional[str], role: str, include_characters: bool = False, max_nodes: int = 90
    ) -> Dict[str, Any]:
        role = normalize_role(role)
        nodes: Dict[str, Dict[str, Any]] = {}
        edges: List[Dict[str, Any]] = []

        with self._connect() as con:
            variants = [dict(r) for r in con.execute("""
                SELECT v.code, v.title_en, v.family_code, v.region_code, v.community_code,
                       c.name_en AS community_name, v.evidence_grade, v.research_status, v.access_level
                FROM story_variants v LEFT JOIN communities c ON c.community_code=v.community_code
            """).fetchall()]
            visible_codes = {v["code"] for v in variants if can_view_variant(v, role)}

            for v in variants:
                if v["code"] in visible_codes:
                    nodes[v["code"]] = {
                        "id": v["code"], "type": "VARIANT", "label": v["title_en"],
                        "region": v["region_code"], "family": v["family_code"],
                        "community": v["community_name"], "grade": v["evidence_grade"],
                    }

            for m in con.execute("SELECT code, label_en, label_fa, thompson, berezkin FROM motifs").fetchall():
                nodes[m["code"]] = {
                    "id": m["code"], "type": "MOTIF", "label": m["label_en"],
                    "label_fa": m["label_fa"], "thompson": m["thompson"], "berezkin": m["berezkin"],
                }

            for vm in con.execute("SELECT variant_code, motif_code FROM variant_motifs").fetchall():
                if vm["variant_code"] in visible_codes:
                    edges.append({"source": vm["variant_code"], "target": vm["motif_code"], "type": "HAS_MOTIF", "confidence": "HIGH"})

            if include_characters:
                for ch in con.execute("SELECT code, name_en, native_name, category, subtype FROM characters").fetchall():
                    nodes[ch["code"]] = {
                        "id": ch["code"], "type": "CHARACTER", "label": ch["name_en"],
                        "native": ch["native_name"], "category": ch["category"], "subtype": ch["subtype"],
                    }
                for vc in con.execute("SELECT variant_code, character_code, narrative_role FROM variant_characters").fetchall():
                    if vc["variant_code"] in visible_codes and vc["character_code"] in nodes:
                        edges.append({
                            "source": vc["variant_code"], "target": vc["character_code"],
                            "type": "FEATURES_CHARACTER", "confidence": "HIGH",
                        })

            for h in con.execute("""
                SELECT code, source_variant, target_variant, rel_type, origin_model,
                       statement, supporting_evidence, contradicting_evidence, confidence, similarity_only
                FROM hypotheses
            """).fetchall():
                if h["source_variant"] in visible_codes and h["target_variant"] in visible_codes:
                    edges.append({
                        "id": h["code"], "source": h["source_variant"], "target": h["target_variant"],
                        "type": h["rel_type"], "origin_model": h["origin_model"], "confidence": h["confidence"],
                        "statement": h["statement"], "supporting_evidence": h["supporting_evidence"],
                        "contradicting_evidence": h["contradicting_evidence"],
                        "similarity_only": bool(h["similarity_only"]),
                    })

        # Prune isolated nodes
        used_ids = set()
        for e in edges:
            used_ids.add(e["source"])
            used_ids.add(e["target"])
        nodes = {k: v for k, v in nodes.items() if k in used_ids or k == center}

        if center and center in nodes:
            adj: Dict[str, List[str]] = {}
            for e in edges:
                adj.setdefault(e["source"], []).append(e["target"])
                adj.setdefault(e["target"], []).append(e["source"])
            visited = {center}
            q = deque([(center, 0)])
            while q and len(visited) < max_nodes:
                cur_n, depth = q.popleft()
                if depth >= 2:
                    continue
                for nxt in adj.get(cur_n, []):
                    if nxt not in visited:
                        visited.add(nxt)
                        q.append((nxt, depth + 1))
            edges = [e for e in edges if e["source"] in visited and e["target"] in visited]
            nodes = {k: v for k, v in nodes.items() if k in visited}

        return {"center": center, "node_count": len(nodes), "edge_count": len(edges), "nodes": list(nodes.values()), "edges": edges}

    # ------------------------------------------------------------------------
    # PHASE 6 & 7: 4 SPECIALIZED ENCYCLOPEDIAS, DUAL TIMELINE & EDITORIAL QUEUE
    # ------------------------------------------------------------------------
    def encyclopedia_religions(self, role: str) -> Dict[str, Any]:
        """Subsystem 03: Mythology & Religion Encyclopedia (separating belief status from taxonomy)."""
        role = normalize_role(role)
        belief_map = {b["code"]: b for b in self.taxonomy["religious_traditions"]["community_belief_statuses"]}
        branches = self.taxonomy["religious_traditions"]["branches"]
        with self._connect() as con:
            rows = [dict(r) for r in con.execute("""
                SELECT v.code, v.title_en, v.local_title, v.religion_code, v.belief_code,
                       v.region_code, v.text_completeness, v.evidence_grade, v.sacred_sensitive_flag,
                       v.research_status, v.access_level, c.name_en AS community_name
                FROM story_variants v LEFT JOIN communities c ON c.community_code=v.community_code
                ORDER BY v.code
            """).fetchall()]

        visible = [r for r in rows if can_view_variant(r, role)]
        items = []
        for b in branches:
            b_vars = [r for r in visible if r["religion_code"] == b["code"]]
            belief_counts: Dict[str, int] = {}
            for r in b_vars:
                bc = r.get("belief_code") or "BEL-08"
                belief_counts[bc] = belief_counts.get(bc, 0) + 1
            items.append({
                "code": b["code"],
                "label_en": b["label_en"],
                "label_fa": b["label_fa"],
                "sub_branches": b["sub_branches"],
                "variant_count": len(b_vars),
                "belief_breakdown": [
                    {"code": k, "label_en": belief_map.get(k, {}).get("label_en", k), "label_fa": belief_map.get(k, {}).get("label_fa", k), "count": v}
                    for k, v in sorted(belief_counts.items())
                ],
                "variants": [
                    {"code": r["code"], "title_en": r["title_en"], "community": r["community_name"], "belief_code": r["belief_code"], "sacred_flag": bool(r["sacred_sensitive_flag"])}
                    for r in b_vars
                ],
            })
        return {"policy": self.taxonomy["religious_traditions"]["policy"], "belief_statuses": list(belief_map.values()), "items": items}

    def encyclopedia_characters(self, role: str, category: Optional[str] = None) -> Dict[str, Any]:
        """Subsystem 04: Character & Creature Encyclopedia (preserving independent cultural identities)."""
        role = normalize_role(role)
        cat_map = {c["code"]: c for c in self.taxonomy["character_and_creature_taxonomy"]["categories"]}
        with self._connect() as con:
            sql = """
                SELECT ch.*, c.name_en AS community_name, c.region_code, r.name_fa AS region_fa
                FROM characters ch
                LEFT JOIN communities c ON c.community_code=ch.community_code
                LEFT JOIN regions r ON r.region_code=c.region_code
            """
            args: List[Any] = []
            if category:
                sql += " WHERE ch.category = ?"
                args.append(category)
            sql += " ORDER BY ch.category, ch.code"
            chars = [dict(r) for r in con.execute(sql, args).fetchall()]

            for ch in chars:
                c_meta = cat_map.get(ch["category"], {})
                ch["category_en"] = c_meta.get("label_en", ch["category"])
                ch["category_fa"] = c_meta.get("label_fa", ch["category"])
                vrows = [dict(r) for r in con.execute("""
                    SELECT v.code, v.title_en, v.family_code, v.research_status, v.access_level, vc.narrative_role
                    FROM variant_characters vc JOIN story_variants v ON v.code=vc.variant_code
                    WHERE vc.character_code=?
                """, (ch["code"],)).fetchall()]
                ch["appearances"] = [
                    {"code": vr["code"], "title_en": vr["title_en"], "family_code": vr["family_code"], "role": vr["narrative_role"]}
                    for vr in vrows if can_view_variant(vr, role)
                ]
        return {
            "policy": self.taxonomy["character_and_creature_taxonomy"]["policy"],
            "categories": self.taxonomy["character_and_creature_taxonomy"]["categories"],
            "count": len(chars),
            "items": chars,
        }

    def encyclopedia_motifs(self, role: str) -> Dict[str, Any]:
        """Subsystem 05: Motif & Narrative Index (Thompson, Berezkin, ATU, Events & Propp 31)."""
        role = normalize_role(role)
        with self._connect() as con:
            motifs = [dict(r) for r in con.execute("SELECT * FROM motifs ORDER BY code").fetchall()]
            for m in motifs:
                vrows = [dict(r) for r in con.execute("""
                    SELECT v.code, v.title_en, v.region_code, v.community_code, v.research_status, v.access_level, c.name_en AS community_name
                    FROM variant_motifs vm
                    JOIN story_variants v ON v.code=vm.variant_code
                    LEFT JOIN communities c ON c.community_code=v.community_code
                    WHERE vm.motif_code=?
                    ORDER BY v.region_code, v.code
                """, (m["code"],)).fetchall()]
                vis = [vr for vr in vrows if can_view_variant(vr, role)]
                m["variant_count"] = len(vis)
                m["region_spread"] = sorted(list({vr["region_code"] for vr in vis if vr["region_code"]}))
                m["variants"] = [{"code": vr["code"], "title_en": vr["title_en"], "community": vr["community_name"], "region_code": vr["region_code"]} for vr in vis]
        return {
            "count": len(motifs),
            "items": motifs,
            "events_taxonomy": self.taxonomy["narrative_structure"]["events"],
            "propp_31_functions": self.taxonomy["narrative_structure"]["propp_31_functions"],
        }

    def encyclopedia_sources(self, role: str, tier: Optional[str] = None, region: Optional[str] = None) -> Dict[str, Any]:
        """Subsystem 06: Source & Research Library (6-Tier Priority + 4-Layer Copyright + Linked Variants)."""
        role = normalize_role(role)
        where = ["1=1"]
        args: List[Any] = []
        if tier:
            where.append("s.priority_tier = ?")
            args.append(tier)
        if region:
            where.append("s.region_code = ?")
            args.append(region)
        with self._connect() as con:
            rows = [dict(r) for r in con.execute(
                f"SELECT s.* FROM sources s WHERE {' AND '.join(where)} ORDER BY s.priority_tier, s.source_code", args
            ).fetchall()]
            for s in rows:
                vrows = [dict(r) for r in con.execute("""
                    SELECT v.code, v.title_en, v.research_status, v.access_level, vs.page_folio_section
                    FROM variant_sources vs JOIN story_variants v ON v.code=vs.variant_code
                    WHERE vs.source_code=?
                """, (s["source_code"],)).fetchall()]
                s["attested_variants"] = [
                    {"code": vr["code"], "title_en": vr["title_en"], "citation": vr["page_folio_section"]}
                    for vr in vrows if can_view_variant(vr, role)
                ]
        return {
            "tiers": self.taxonomy["governance_and_quality_enums"]["source_priority_tiers"],
            "count": len(rows),
            "items": rows,
        }

    def dual_timeline(self, role: str, family: Optional[str] = None, region: Optional[str] = None) -> Dict[str, Any]:
        """Subsystem 08.3: Dual Historical Timeline separating Origin/Oral Composition from Written/Fieldwork Attestation."""
        role = normalize_role(role)
        where = ["1=1"]
        args: List[Any] = []
        if family:
            where.append("v.family_code = ?")
            args.append(family)
        if region:
            where.append("v.region_code = ?")
            args.append(region)
        with self._connect() as con:
            rows = [dict(r) for r in con.execute(f"""
                SELECT v.code, v.family_code, v.title_en, v.local_title, v.region_code, v.text_completeness,
                       v.origin_lo, v.origin_hi, v.oral_comp_lo, v.oral_comp_hi,
                       v.written_lo, v.written_hi, v.oral_doc_lo, v.oral_doc_hi, v.ms_lo, v.ms_hi,
                       v.chronological_confidence, v.evidence_grade, v.research_status, v.access_level,
                       c.name_en AS community_name, r.name_fa AS region_fa
                FROM story_variants v
                LEFT JOIN communities c ON c.community_code=v.community_code
                LEFT JOIN regions r ON r.region_code=v.region_code
                WHERE {' AND '.join(where)}
                ORDER BY COALESCE(v.origin_lo, v.written_lo, v.oral_doc_lo, 2000) ASC
            """, args).fetchall()]
        items = [r for r in rows if can_view_variant(r, role)]
        era_bands = [
            {"id": "BRONZE", "label_en": "Bronze Age", "label_fa": "عصر مفرغ", "start": -3300, "end": -1200},
            {"id": "IRON", "label_en": "Iron Age", "label_fa": "عصر آهن", "start": -1200, "end": -500},
            {"id": "CLASSICAL", "label_en": "Classical Antiquity", "label_fa": "دوره کلاسیک", "start": -500, "end": 500},
            {"id": "MEDIEVAL", "label_en": "Medieval Era", "label_fa": "سده‌های میانه", "start": 500, "end": 1500},
            {"id": "EARLY_MOD", "label_en": "Early Modern", "label_fa": "دوران مدرن آغازین", "start": 1500, "end": 1800},
            {"id": "MODERN_ORAL", "label_en": "Modern Ethnography", "label_fa": "ثبت شفاهی مدرن", "start": 1800, "end": 2026},
        ]
        return {"era_bands": era_bands, "count": len(items), "items": items}

    def workflow_queue(self, role: str) -> Dict[str, Any]:
        """Editorial 9-State Review Queue for Research CMS."""
        role = normalize_role(role)
        if role not in ELEVATED_ROLES:
            raise GovernanceError("Editorial workflow queue requires CURATOR or higher role.", status_code=403)
        from .governance import ALLOWED_TRANSITIONS
        with self._connect() as con:
            rows = [dict(r) for r in con.execute("""
                SELECT v.code, v.family_code, v.title_en, v.research_status, v.ai_assisted,
                       v.verified_by, v.text_completeness, v.evidence_grade, v.access_level, v.updated_at,
                       (SELECT COUNT(*) FROM variant_sources vs WHERE vs.variant_code=v.code) AS source_count
                FROM story_variants v
                ORDER BY CASE WHEN v.research_status = 'PUBLISHED' THEN 1 ELSE 0 END, v.updated_at DESC
            """).fetchall()]
        for r in rows:
            r["ai_assisted"] = bool(r["ai_assisted"])
            r["allowed_next"] = sorted(list(ALLOWED_TRANSITIONS.get(r["research_status"], set())))
        return {"role": role, "count": len(rows), "items": rows}

    def create_hypothesis(self, payload: Dict[str, Any], role: str, user: str) -> Dict[str, Any]:
        role = normalize_role(role)
        if role not in ELEVATED_ROLES:
            raise GovernanceError(f"Role '{role}' cannot create comparative hypotheses.", status_code=403)
        req = ["source_variant", "target_variant", "rel_type", "origin_model", "statement", "supporting_evidence"]
        missing = [k for k in req if not payload.get(k)]
        if missing:
            raise GovernanceError(f"Missing required fields: {', '.join(missing)}", status_code=400)
        if payload["source_variant"] == payload["target_variant"]:
            raise GovernanceError("source_variant and target_variant must be different.", status_code=400)
        now = utc_now_iso()
        with self._connect() as con:
            cnt = con.execute("SELECT COUNT(*) FROM hypotheses").fetchone()[0]
            code = f"CON-{cnt + 1:06d}"
            while con.execute("SELECT 1 FROM hypotheses WHERE code=?", (code,)).fetchone():
                cnt += 1
                code = f"CON-{cnt + 1:06d}"
            con.execute(
                "INSERT INTO hypotheses VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (
                    code, payload["source_variant"], payload["target_variant"], payload["rel_type"],
                    payload["origin_model"], payload["statement"], payload["supporting_evidence"],
                    payload.get("contradicting_evidence") or "Counter-evidence review pending.",
                    payload.get("confidence", "UNCERTAIN"), int(bool(payload.get("similarity_only", False))), "DRAFT",
                ),
            )
            con.execute(
                "INSERT INTO audit_change_logs (table_name, record_code, action_type, new_status, changed_by, changed_at, reason) VALUES (?,?,?,?,?,?,?)",
                ("hypotheses", code, "INSERT", "DRAFT", user, now, f"Added hypothesis {payload['source_variant']} <-> {payload['target_variant']}"),
            )
        return {"code": code, "status": "DRAFT", **payload}

    def create_divergence(self, payload: Dict[str, Any], role: str, user: str) -> Dict[str, Any]:
        role = normalize_role(role)
        if role not in ELEVATED_ROLES:
            raise GovernanceError(f"Role '{role}' cannot log variant divergences.", status_code=403)
        req = ["variant_a", "variant_b", "axis", "summary_en", "a_detail", "b_detail"]
        missing = [k for k in req if not payload.get(k)]
        if missing:
            raise GovernanceError(f"Missing required fields: {', '.join(missing)}", status_code=400)
        now = utc_now_iso()
        with self._connect() as con:
            cur = con.execute(
                "INSERT INTO variant_divergences (variant_a, variant_b, axis, summary_en, a_detail, b_detail) VALUES (?,?,?,?,?,?)",
                (payload["variant_a"], payload["variant_b"], payload["axis"], payload["summary_en"], payload["a_detail"], payload["b_detail"]),
            )
            div_id = cur.lastrowid
            con.execute(
                "INSERT INTO audit_change_logs (table_name, record_code, action_type, changed_by, changed_at, reason) VALUES (?,?,?,?,?,?)",
                ("variant_divergences", f"DIV-{div_id}", "INSERT", user, now, f"Logged {payload['axis']} divergence"),
            )
        return {"id": div_id, **payload}

    # ------------------------------------------------------------------------
    # COVERAGE DASHBOARD, ENCYCLOPEDIA LISTS & MAP GEOJSON
    # ------------------------------------------------------------------------
    def coverage_dashboard(self) -> Dict[str, Any]:
        with self._connect() as con:
            kpis = {
                "cultures_identified": con.execute("SELECT COUNT(*) FROM communities").fetchone()[0],
                "sources_catalogued": con.execute("SELECT COUNT(*) FROM sources").fetchone()[0],
                "narratives_collected": con.execute("SELECT COUNT(*) FROM narrative_families").fetchone()[0],
                "variants_documented": con.execute("SELECT COUNT(*) FROM story_variants").fetchone()[0],
                "motifs_indexed": con.execute("SELECT COUNT(*) FROM motifs").fetchone()[0],
                "languages_covered": con.execute("SELECT COUNT(DISTINCT lang) FROM communities").fetchone()[0],
                "primary_sources": con.execute("SELECT COUNT(*) FROM sources WHERE priority_tier IN ('PRIMARY_TEXT_MANUSCRIPT','ARCHAEOLOGICAL_EPIGRAPHIC')").fetchone()[0],
                "open_research_gaps": con.execute("SELECT COUNT(*) FROM research_gaps WHERE is_resolved = 0").fetchone()[0],
                "verified_records": con.execute("SELECT COUNT(*) FROM story_variants WHERE research_status IN ('SOURCE_VERIFIED','METADATA_REVIEWED','SCHOLARLY_REVIEWED','PUBLISHED')").fetchone()[0],
            }
            regional = [dict(r) for r in con.execute("""
                SELECT r.region_code, r.name_en, r.name_fa,
                       (SELECT COUNT(*) FROM communities c WHERE c.region_code=r.region_code) AS communities,
                       (SELECT COUNT(*) FROM story_variants v WHERE v.region_code=r.region_code) AS variants,
                       (SELECT COUNT(*) FROM sources s WHERE s.region_code=r.region_code) AS sources,
                       (SELECT COUNT(*) FROM sources s WHERE s.region_code=r.region_code AND s.priority_tier='ORAL_ETHNOGRAPHIC_ARCHIVE') AS oral_sources,
                       (SELECT COUNT(*) FROM research_gaps g WHERE g.region_code=r.region_code AND g.is_resolved=0) AS open_gaps
                FROM regions r ORDER BY r.region_code
            """).fetchall()]
            gaps = [dict(r) for r in con.execute("SELECT * FROM research_gaps WHERE is_resolved=0 ORDER BY id").fetchall()]
        return {"kpis": kpis, "regional_matrix": regional, "open_gaps": gaps}

    def map_geojson(self, role: str) -> Dict[str, Any]:
        """PostGIS-compatible GeoJSON FeatureCollection for MapLibre GL JS."""
        role = normalize_role(role)
        # Region centroids fallback for variants without exact point location
        centroids = {
            "REG-01": (46.0, 33.0), "REG-02": (31.2, 26.8), "REG-03": (15.0, 50.0),
            "REG-04": (78.9, 22.0), "REG-05": (116.0, 35.5), "REG-06": (121.0, 16.8),
            "REG-07": (-92.0, 17.5), "REG-08": (-75.0, -12.0), "REG-09": (-114.0, 44.0),
            "REG-10": (175.0, -28.0), "REG-11": (14.0, 2.0), "REG-12": (128.0, 62.0),
        }
        features = []
        with self._connect() as con:
            rows = con.execute("""
                SELECT v.code, v.title_en, v.family_code, v.region_code, v.religion_code, v.belief_code,
                       v.text_completeness, v.evidence_grade, v.research_status, v.access_level,
                       c.name_en AS community, l.lon, l.lat, l.name_en AS loc_name, l.geometry_mode
                FROM story_variants v
                LEFT JOIN communities c ON c.community_code = v.community_code
                LEFT JOIN locations l ON l.code = v.location_code
            """).fetchall()
            for r in rows:
                rd = dict(r)
                if not can_view_variant(rd, role):
                    continue
                lon, lat = rd["lon"], rd["lat"]
                precision = "EXACT_POINT"
                if lon is None or lat is None:
                    lon, lat = centroids.get(rd["region_code"], (0.0, 0.0))
                    precision = "REGION_APPROX"
                features.append({
                    "type": "Feature",
                    "geometry": {"type": "Point", "coordinates": [lon, lat]},
                    "properties": {
                        "code": rd["code"], "title_en": rd["title_en"], "family_code": rd["family_code"],
                        "region_code": rd["region_code"], "community": rd["community"],
                        "religion_code": rd["religion_code"], "belief_code": rd["belief_code"],
                        "text_completeness": rd["text_completeness"], "evidence_grade": rd["evidence_grade"],
                        "location_name": rd["loc_name"], "spatial_precision": precision,
                    },
                })
        return {"type": "FeatureCollection", "features": features}

    def list_reference(self, kind: str) -> List[Dict[str, Any]]:
        table_map = {
            "sources": "SELECT * FROM sources ORDER BY source_code",
            "characters": "SELECT ch.*, c.name_en AS community_name FROM characters ch LEFT JOIN communities c ON c.community_code=ch.community_code ORDER BY ch.code",
            "motifs": "SELECT * FROM motifs ORDER BY code",
            "communities": "SELECT * FROM communities ORDER BY region_code, community_code",
            "hypotheses": "SELECT * FROM hypotheses ORDER BY code",
            "audit_logs": "SELECT * FROM audit_change_logs ORDER BY log_id DESC LIMIT 100",
            "access_requests": "SELECT * FROM access_review_requests ORDER BY submitted_at DESC",
        }
        if kind not in table_map:
            raise GovernanceError(f"Unknown reference catalog '{kind}'.", status_code=404)
        with self._connect() as con:
            return [dict(r) for r in con.execute(table_map[kind]).fetchall()]

    # ------------------------------------------------------------------------
    # WRITE, WORKFLOW GOVERNANCE & COMMUNITY SOVEREIGNTY ENDPOINTS
    # ------------------------------------------------------------------------
    def create_variant_draft(self, payload: Dict[str, Any], role: str, user: str) -> Dict[str, Any]:
        """Creates a new Story Variant strictly quarantined in DRAFT (or EXTRACTED) status."""
        role = normalize_role(role)
        if role not in ELEVATED_ROLES:
            raise GovernanceError(f"Role '{role}' cannot create narrative drafts.", status_code=403)

        required = ["family_code", "title_en", "summary_en", "text_completeness"]
        missing = [k for k in required if not payload.get(k)]
        if missing:
            raise GovernanceError(f"Missing required fields: {', '.join(missing)}", status_code=400)

        completeness = payload["text_completeness"]
        doc_note = payload.get("documentation_status_note")
        if completeness in ("RECONSTRUCTED", "LOST_NARRATIVE", "REFERENCED") and (not doc_note or not str(doc_note).strip()):
            raise GovernanceError(
                f"Governance Violation (Principle #2): '{completeness}' requires a non-empty documentation_status_note.",
                status_code=422,
            )

        now = utc_now_iso()
        ai_assisted = 1 if payload.get("ai_assisted", False) else 0
        # AI drafts MUST enter strictly as DRAFT
        initial_status = "DRAFT" if ai_assisted else payload.get("research_status", "DRAFT")
        if initial_status not in ("DRAFT", "EXTRACTED"):
            raise GovernanceError("New submissions must enter in DRAFT or EXTRACTED status.", status_code=422)

        with self._connect() as con:
            cnt = con.execute("SELECT COUNT(*) FROM story_variants").fetchone()[0]
            code = f"VAR-{cnt + 1:06d}"
            while con.execute("SELECT 1 FROM story_variants WHERE code=?", (code,)).fetchone():
                cnt += 1
                code = f"VAR-{cnt + 1:06d}"

            con.execute(
                """INSERT INTO story_variants (
                    code, family_code, title_en, local_title, community_code, region_code,
                    religion_code, belief_code, text_completeness, documentation_status_note,
                    summary_en, original_full_text, evidence_grade, source_confidence,
                    cultural_confidence, chronological_confidence, access_level,
                    community_consent, sacred_sensitive_flag, research_status, ai_assisted,
                    verified_by, created_at, updated_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    code, payload["family_code"], payload["title_en"], payload.get("local_title"),
                    payload.get("community_code"), payload.get("region_code"),
                    payload.get("religion_code"), payload.get("belief_code", "BEL-08"),
                    completeness, doc_note, payload["summary_en"], payload.get("original_full_text"),
                    payload.get("evidence_grade", "U"), payload.get("source_confidence", "UNCERTAIN"),
                    payload.get("cultural_confidence", "UNCERTAIN"), payload.get("chronological_confidence", "UNCERTAIN"),
                    payload.get("access_level", "PUBLIC"), payload.get("community_consent", "NOT_APPLICABLE"),
                    int(bool(payload.get("sacred_sensitive_flag", False))),
                    initial_status, ai_assisted, None, now, now,
                ),
            )
            for s in payload.get("sources", []):
                con.execute(
                    "INSERT OR IGNORE INTO variant_sources VALUES (?, ?, ?, 1)",
                    (code, s["source_code"], s["page_folio_section"]),
                )
            for gc in payload.get("genres", ["GEN-01"]):
                con.execute("INSERT OR IGNORE INTO variant_genres VALUES (?, ?)", (code, gc))
            for mc in payload.get("motifs", []):
                con.execute("INSERT OR IGNORE INTO variant_motifs VALUES (?, ?)", (code, mc))

            con.execute(
                "INSERT INTO audit_change_logs (table_name, record_code, action_type, new_status, changed_by, changed_at, reason) VALUES (?,?,?,?,?,?,?)",
                ("story_variants", code, "INSERT", initial_status, user, now, f"Created variant draft (ai_assisted={bool(ai_assisted)})."),
            )
            con.commit()

        self._build_semantic_index()
        return self.get_variant(code, role)

    def transition_variant_status(
        self, code: str, new_status: str, role: str, user: str, reason: str = "", verified_by: Optional[str] = None
    ) -> Dict[str, Any]:
        role = normalize_role(role)
        with self._connect() as con:
            row = con.execute("SELECT * FROM story_variants WHERE code=?", (code,)).fetchone()
            if not row:
                raise GovernanceError(f"Variant '{code}' not found.", status_code=404)
            variant = dict(row)
            src_cnt = con.execute("SELECT COUNT(*) FROM variant_sources WHERE variant_code=?", (code,)).fetchone()[0]

            validate_status_transition(variant, new_status, role, verified_by, src_cnt)

            now = utc_now_iso()
            eff_verifier = verified_by or variant.get("verified_by")
            if new_status in ("SOURCE_VERIFIED", "SCHOLARLY_REVIEWED", "PUBLISHED") and not eff_verifier and not variant.get("ai_assisted"):
                eff_verifier = user

            con.execute(
                "UPDATE story_variants SET research_status=?, verified_by=?, updated_at=? WHERE code=?",
                (new_status, eff_verifier, now, code),
            )
            con.execute(
                "INSERT INTO audit_change_logs (table_name, record_code, action_type, old_status, new_status, changed_by, changed_at, reason) VALUES (?,?,?,?,?,?,?,?)",
                ("story_variants", code, "STATUS_CHANGE", variant["research_status"], new_status, user, now, reason or "Workflow state transition"),
            )
            con.commit()
        return self.get_variant(code, role)

    def submit_access_review_request(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Community Sovereignty Desk: logs request and immediately restricts sensitive variants pending review."""
        required = ["target_variant_code", "requester_name", "request_type", "request_details"]
        missing = [k for k in required if not payload.get(k)]
        if missing:
            raise GovernanceError(f"Missing required fields: {', '.join(missing)}", status_code=400)

        req_id = f"REQ-{uuid.uuid4().hex[:8].upper()}"
        now = utc_now_iso()
        target = payload["target_variant_code"]
        rtype = payload["request_type"]

        with self._connect() as con:
            row = con.execute("SELECT code FROM story_variants WHERE code=?", (target,)).fetchone()
            if not row:
                raise GovernanceError(f"Target variant '{target}' not found.", status_code=404)

            con.execute(
                "INSERT INTO access_review_requests VALUES (?,?,?,?,?,?,?,?)",
                (req_id, target, payload["requester_name"], payload.get("community_affiliation"), rtype, payload["request_details"], "OPEN", now),
            )
            # Protective SLA: immediately protect text on RESTRICT_ACCESS or WITHDRAW_RECORD pending human governance review
            if rtype in ("RESTRICT_ACCESS", "WITHDRAW_RECORD"):
                con.execute(
                    "UPDATE story_variants SET access_level='RESTRICTED_METADATA_ONLY', updated_at=? WHERE code=?",
                    (now, target),
                )
                con.execute(
                    "INSERT INTO audit_change_logs (table_name, record_code, action_type, changed_by, changed_at, reason) VALUES (?,?,?,?,?,?)",
                    ("story_variants", target, "UPDATE", payload["requester_name"], now, f"Auto-restricted pending community request {req_id} ({rtype})."),
                )
            con.commit()

        return {
            "request_id": req_id,
            "target_variant_code": target,
            "request_status": "OPEN",
            "protective_restriction_applied": rtype in ("RESTRICT_ACCESS", "WITHDRAW_RECORD"),
            "submitted_at": now,
        }

    # ------------------------------------------------------------------------
    # OPEN DATA EXPORT (CSV / JSON / JSON-LD — Respects RBAC Redaction!)
    # ------------------------------------------------------------------------
    def export_data(self, fmt: str, role: str) -> Tuple[str, str]:
        data = self.search_variants({}, role)["items"]
        fmt = fmt.lower()

        if fmt == "json":
            return "application/json; charset=utf-8", json.dumps(
                {"exported_at": utc_now_iso(), "count": len(data), "items": data},
                indent=2,
                ensure_ascii=False,
            )

        if fmt == "jsonld":
            graph = []
            for v in data:
                graph.append({
                    "@id": f"https://global-narrative-atlas.org/variants/{v['code']}",
                    "@type": "schema:CreativeWork",
                    "identifier": v["code"],
                    "name": v["title_en"],
                    "alternateName": v.get("local_title"),
                    "inLanguage": v.get("language_code"),
                    "abstract": v["summary_en"],
                    "gna:narrativeFamily": v["family_code"],
                    "gna:community": v.get("community_name"),
                    "gna:region": v.get("region_code"),
                    "gna:beliefStatus": v.get("belief_code"),
                    "gna:textCompleteness": v["text_completeness"],
                    "gna:evidenceGrade": v["evidence_grade"],
                    "gna:motifs": [
                        {
                            "code": m["code"],
                            "label": m["label_en"],
                            "thompson": m.get("thompson"),
                            "berezkin": m.get("berezkin"),
                            "atu": m.get("atu"),
                        }
                        for m in v["motifs"]
                    ],
                })
            doc = {
                "@context": {
                    "schema": "https://schema.org/",
                    "gna": "https://global-narrative-atlas.org/ontology/v1.1#",
                    "wikidata": "https://www.wikidata.org/entity/",
                    "periodo": "http://n2t.net/ark:/99152/",
                },
                "exported_at": utc_now_iso(),
                "@graph": graph,
            }
            return "application/ld+json; charset=utf-8", json.dumps(doc, indent=2, ensure_ascii=False)

        if fmt == "csv":
            buf = io.StringIO()
            fields = [
                "code", "family_code", "title_en", "local_title", "community_name",
                "region_code", "religion_code", "belief_code", "text_completeness",
                "evidence_grade", "source_confidence", "access_level", "research_status",
            ]
            writer = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            for v in data:
                writer.writerow(v)
            return "text/csv; charset=utf-8", buf.getvalue()

        raise GovernanceError("Unsupported export format. Use csv, json, or jsonld.", status_code=400)
