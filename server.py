# -*- coding: utf-8 -*-
"""
Global Myth Atlas v1.0 — Local REST API & Web Server
Zero external dependencies (Python 3 standard library + SQLite).
"""

import json
import mimetypes
import sqlite3
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT_DIR = Path(__file__).resolve().parent
DB_PATH = ROOT_DIR / "db" / "myth_atlas.db"
PUBLIC_DIR = ROOT_DIR / "public"


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def fetch_bootstrap_data():
    conn = get_db()
    try:
        stories = [dict(r) for r in conn.execute("SELECT * FROM stories ORDER BY story_id").fetchall()]
        cultures = [dict(r) for r in conn.execute("SELECT * FROM cultures ORDER BY name").fetchall()]
        languages = [dict(r) for r in conn.execute("SELECT * FROM languages ORDER BY language_name").fetchall()]
        locations = [dict(r) for r in conn.execute("SELECT * FROM locations ORDER BY place_name").fetchall()]
        motifs = [dict(r) for r in conn.execute("SELECT * FROM motifs ORDER BY motif_id").fetchall()]
        sources = [dict(r) for r in conn.execute("SELECT * FROM sources ORDER BY source_id").fetchall()]
        connections = [dict(r) for r in conn.execute("SELECT * FROM connections ORDER BY connection_id").fetchall()]
        characters = [dict(r) for r in conn.execute("""
            SELECT c.*, cu.name AS culture_name
            FROM characters c
            LEFT JOIN cultures cu ON c.culture_id = cu.culture_id
            ORDER BY c.character_id
        """).fetchall()]

        variants_raw = conn.execute("""
            SELECT
                v.*,
                cu.name AS culture_name,
                cu.geographic_region AS culture_region,
                l.language_name,
                l.language_family,
                loc.place_name,
                loc.latitude,
                loc.longitude,
                loc.geographic_region,
                s.title AS source_title,
                s.source_type,
                st.canonical_title AS story_title
            FROM story_variants v
            LEFT JOIN cultures cu ON v.culture_id = cu.culture_id
            LEFT JOIN languages l ON v.language_id = l.language_id
            LEFT JOIN locations loc ON v.location_id = loc.location_id
            LEFT JOIN sources s ON v.source_id = s.source_id
            LEFT JOIN stories st ON v.story_id = st.story_id
            ORDER BY v.estimated_composition_year ASC
        """).fetchall()

        vm_rows = conn.execute("SELECT variant_id, motif_id FROM variant_motifs").fetchall()
        vm_map = {}
        for row in vm_rows:
            vm_map.setdefault(row["variant_id"], []).append(row["motif_id"])

        variants = []
        for r in variants_raw:
            d = dict(r)
            d["motif_ids"] = vm_map.get(d["variant_id"], [])
            variants.append(d)

        hypotheses_raw = conn.execute("SELECT * FROM hypotheses ORDER BY hypothesis_id").fetchall()
        evidences_raw = conn.execute("""
            SELECT e.*, s.title AS source_title
            FROM evidences e
            LEFT JOIN sources s ON e.source_id = s.source_id
        """).fetchall()
        ev_map = {}
        for ev in evidences_raw:
            ev_map.setdefault(ev["hypothesis_id"], []).append(dict(ev))

        hypotheses = []
        for h in hypotheses_raw:
            hd = dict(h)
            hd["evidences"] = ev_map.get(hd["hypothesis_id"], [])
            hypotheses.append(hd)

        return {
            "stories": stories,
            "variants": variants,
            "cultures": cultures,
            "languages": languages,
            "locations": locations,
            "motifs": motifs,
            "sources": sources,
            "connections": connections,
            "hypotheses": hypotheses,
            "characters": characters,
            "kpis": {
                "stories": len(stories),
                "variants": len(variants),
                "cultures": len(cultures),
                "motifs": len(motifs),
                "connections": len(connections),
                "sources": len(sources),
            },
        }
    finally:
        conn.close()


class MythAtlasHandler(BaseHTTPRequestHandler):
    def _send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        return json.loads(raw.decode("utf-8"))

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/bootstrap":
            self._send_json(fetch_bootstrap_data())
            return

        if path == "/api/health":
            self._send_json({"status": "ok", "db": str(DB_PATH)})
            return

        # Static file serving
        rel = "index.html" if path in ("/", "") else path.lstrip("/")
        file_path = (PUBLIC_DIR / rel).resolve()
        if not str(file_path).startswith(str(PUBLIC_DIR.resolve())) or not file_path.is_file():
            self.send_error(404, "Not Found")
            return

        ctype, _ = mimetypes.guess_type(str(file_path))
        if not ctype:
            ctype = "application/octet-stream"
        if ctype.startswith("text/") or ctype == "application/javascript":
            ctype += "; charset=utf-8"

        content = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/variants":
            try:
                payload = self._read_json_body()
                variant_id = f"VAR-U-{uuid.uuid4().hex[:6].upper()}"
                conn = get_db()
                try:
                    # Optional custom source creation
                    source_id = payload.get("source_id")
                    custom_source = (payload.get("custom_source") or "").strip()
                    if custom_source:
                        source_id = f"SRC-U-{uuid.uuid4().hex[:5].upper()}"
                        conn.execute(
                            "INSERT INTO sources (source_id, title, source_type) VALUES (?,?,?)",
                            (source_id, custom_source, "منبع افزوده‌شده توسط پژوهشگر"),
                        )

                    year_val = payload.get("estimated_composition_year")
                    try:
                        year_val = int(year_val) if year_val not in (None, "") else 0
                    except ValueError:
                        year_val = 0

                    conn.execute(
                        """INSERT INTO story_variants (
                            variant_id, story_id, original_title, translated_title,
                            culture_id, location_id, language_id, source_id,
                            estimated_composition_year, estimated_composition_date, oral_tradition_note,
                            hero_role, antagonist_role, weapon_or_method, outcome_summary,
                            documented_level_1, interpretation_level_2, hypothesis_level_3, confidence_level
                        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (
                            variant_id,
                            payload["story_id"],
                            payload.get("original_title", ""),
                            payload["translated_title"],
                            payload.get("culture_id"),
                            payload.get("location_id"),
                            payload.get("language_id"),
                            source_id,
                            year_val,
                            payload.get("estimated_composition_date", "نامشخص"),
                            payload.get("oral_tradition_note", ""),
                            payload.get("hero_role", ""),
                            payload.get("antagonist_role", ""),
                            payload.get("weapon_or_method", ""),
                            payload.get("outcome_summary", ""),
                            payload["documented_level_1"],
                            payload.get("interpretation_level_2", ""),
                            payload.get("hypothesis_level_3", ""),
                            payload.get("confidence_level", "C"),
                        ),
                    )
                    for m_id in payload.get("motif_ids", []):
                        conn.execute(
                            "INSERT OR IGNORE INTO variant_motifs (variant_id, motif_id) VALUES (?,?)",
                            (variant_id, m_id),
                        )
                    conn.commit()
                    self._send_json({"ok": True, "variant_id": variant_id}, status=201)
                finally:
                    conn.close()
            except Exception as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=400)
            return

        if path == "/api/connections":
            try:
                payload = self._read_json_body()
                conn_id = f"CON-U-{uuid.uuid4().hex[:6].upper()}"
                conn = get_db()
                try:
                    conn.execute(
                        """INSERT INTO connections (
                            connection_id, story_id, source_variant_id, target_variant_id,
                            relationship_type, connection_description, confidence_level
                        ) VALUES (?,?,?,?,?,?,?)""",
                        (
                            conn_id,
                            payload["story_id"],
                            payload["source_variant_id"],
                            payload["target_variant_id"],
                            payload["relationship_type"],
                            payload["connection_description"],
                            payload.get("confidence_level", "C"),
                        ),
                    )
                    conn.commit()
                    self._send_json({"ok": True, "connection_id": conn_id}, status=201)
                finally:
                    conn.close()
            except Exception as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=400)
            return

        self.send_error(404, "Endpoint not found")

    def log_message(self, format, *args):
        print(f"[GlobalMythAtlas] {self.address_string()} - {format % args}")


def run_server(host="127.0.0.1", port=8765):
    if not DB_PATH.exists():
        from db.seed_data import seed_database
        seed_database(reset=True)
    server = ThreadingHTTPServer((host, port), MythAtlasHandler)
    print(f"Global Myth Atlas running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()
