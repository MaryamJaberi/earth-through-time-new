# -*- coding: utf-8 -*-
"""
Iran-Zamin & Earth Myth Atlas — Unified Backend Server
Connects:
  1) Earth Through Time + Tabar Wiki (/earth/ and /earth/tabar/)
  2) Staged Atlas Data (Iran Dynasties, Thematic Panels, Paleogeography, Civilizations)
  3) Global Myth Atlas 14-Table SQLite Database (10 myth dossiers, 54+ variants, 38+ connections)
Centered around Iran-Zamin (فلات ایران و ایران‌زمین).
"""

import json
import mimetypes
import sqlite3
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT_DIR = Path(__file__).resolve().parent
DB_PATH = ROOT_DIR / "db" / "myth_atlas.db"
PUBLIC_DIR = ROOT_DIR / "public"
EARTH_DIR = ROOT_DIR / "earth"
DANESHSARA_DIR = ROOT_DIR / "daneshsara"
ATLAS_JSON = EARTH_DIR / "data" / "atlas" / "atlasData.json"
THEMATIC_JSON = EARTH_DIR / "data" / "atlas" / "thematicMapData.json"

# Prehistoric & Geological milestones of Iran-Zamin bridging Earth-Through-Time -> Elamites
IRAN_DEEP_PREHISTORY = [
    {
        "id": "iran_tethys",
        "nameFa": "اقیانوس تتیس و پیدایش فلات ایران",
        "nameEn": "Tethys Ocean & Rise of the Iranian Plateau",
        "periodDisplay": "۵۰ تا ۲۰ میلیون سال پیش",
        "startYear": -50000000,
        "endYear": -20000000,
        "capitals": "زاگرس و البرز در حال برخاستن",
        "keyAchievementFa": "برخورد صفحه عربستان به اوراسیا، بسته شدن اقیانوس تتیس، شکل‌گیری رشته‌کوه‌های زاگرس و البرز و پیدایش بستر جغرافیایی فلات ایران.",
        "worldSyncFa": "گسترش پستانداران پس از انقراض دایناسورها؛ شکل‌گیری هیمالیا و آلپ.",
        "earthLink": "earth/index.html#era-eocene",
        "stageType": "geology"
    },
    {
        "id": "iran_paleolithic",
        "nameFa": "پارینه‌سنگی زاگرس و گذرگاه خروج از آفریقا",
        "nameEn": "Zagros Paleolithic & Human Crossroads",
        "periodDisplay": "۷۰٬۰۰۰ تا ۱۲٬۰۰۰ پ.م.",
        "startYear": -70000,
        "endYear": -12000,
        "capitals": "غارهای بیستون، کلدر، شانیدر، قلعه‌بزی، یافته",
        "keyAchievementFa": "زیست هم‌زمان نئاندرتال‌ها و انسان‌های خردمند (هومو ساپینس) در زاگرس؛ فلات ایران به عنوان چهارراه اصلی مهاجرت انسان‌ها به شرق و غرب اوراسیا.",
        "worldSyncFa": "ورود انسان خردمند به اروپا و استرالیا؛ آخرین بیشینه یخبندان (LGM).",
        "earthLink": "earth/tabar/index.html",
        "stageType": "prehistory"
    },
    {
        "id": "iran_neolithic",
        "nameFa": "انقلاب نوسنگی، گنج‌دره، سیلک و جیرفت",
        "nameEn": "Neolithic Zagros, Sialk, Shahr-e Sukhteh & Jiroft",
        "periodDisplay": "۸٬۰۰۰ تا ۳٬۲۰۰ پ.م.",
        "startYear": -8000,
        "endYear": -3200,
        "capitals": "تپه گنج‌دره، تپه سیلک کاشان، شهر سوخته، جیرفت، شوش",
        "keyAchievementFa": "نخستین شواهد اهلی‌سازی بز در گنج‌دره، سفالگری پیشرفته، شهرسازی اولیه، انیمیشن سفالی جام شهر سوخته و تجارت سنگ لاجورد.",
        "worldSyncFa": "شکل‌گیری نخستین روستاها در هلال خصیب، چاتال‌هویوک آناتولی و دره نیل.",
        "earthLink": "earth/tabar/index.html",
        "stageType": "prehistory"
    }
]

# Synchronized world context for each Iranian Dynasty (from atlasData.json)
WORLD_SYNC_BY_DYNASTY = {
    "elam_pilot": "هم‌زمان با سومر و اکد (حماسه گیلگمش و زیوسودرا)، پادشاهی کهن مصر (متون اهرام)، تمدن دره سند و ریگ‌ودا در هند، و امپراتوری هیتی در آناتولی (تارحونت و ایلیویانکا).",
    "medes": "هم‌زمان با هومر و هزیود در یونان (ایلیاد و تئوگونیا)، امپراتوری آشور نو (کتابخانه آشوربانیپال)، و عصر اوپانیشادها در هند.",
    "achaemenid_pilot": "هم‌زمان با عصر کلاسیک یونان (آتن و دموکراسی)، بودا در هند، کنفوسیوس و لائوتسه در چین، و تدوین نهایی تورات در بابل و شام.",
    "parthian_pilot": "هم‌زمان با جمهوری و امپراتوری روم، سلسله هان در چین (گشایش جاده ابریشم میان ایران و چین)، و گسترش بودیسم در آسیای میانه.",
    "sasanian_pilot": "هم‌زمان با امپراتوری بیزانس، تدوین نهایی اوستا و متون پهلوی (بندهشن)، ثبت تاریخ ارمنستان (موسی خورنی)، و عصر کلاسیک مایا (پالنکه).",
    "tahirid_saffarid_samanid": "هم‌زمان با عصر زرین علم (ابن‌سینا، بیرونی، رازی)، سرایش شاهنامه فردوسی (بازآفرینی اسطوره‌های کهن ایران)، عصر وایکینگ‌ها در اسکاندیناوی و سلسله سونگ در چین.",
    "seljuk": "هم‌زمان با ثبت ادای شاعرانه و نیبلونگن‌لید در اروپا، مابینوگیون در ولز، و جنگ‌های صلیبی در شرق مدیترانه.",
    "safavid_pilot": "هم‌زمان با رنسانس اروپا، امپراتوری عثمانی و گورکانیان هند، و ثبت مکتوب پوپول ووه (مایا) و کدکس‌های آزتک در آمریکا.",
    "qajar_pahlavi_modern": "هم‌زمان با عصر باستان‌شناسی مدرن، رمزگشایی خط میخی (بیستون)، ثبت سنت‌های شفاهی پلینزی و آفریقا، و پیدایش اسطوره‌شناسی تطبیقی علمی."
}


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def load_json_safe(path: Path):
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def fetch_unified_data():
    atlas = load_json_safe(ATLAS_JSON)
    thematic = load_json_safe(THEMATIC_JSON)

    # Enrich Iranian dynasties with world sync context & combine with deep prehistory
    dynasties = []
    for pre in IRAN_DEEP_PREHISTORY:
        dynasties.append(pre)
    for d in atlas.get("IRAN_DYNASTIES_DATA", []):
        item = dict(d)
        item["worldSyncFa"] = WORLD_SYNC_BY_DYNASTY.get(d["id"], "")
        item["stageType"] = "dynasty"
        item["earthLink"] = "earth/index.html#era-present"
        dynasties.append(item)

    conn = get_db()
    try:
        stories = [dict(r) for r in conn.execute("SELECT * FROM stories ORDER BY story_id").fetchall()]
        cultures = [dict(r) for r in conn.execute("SELECT * FROM cultures ORDER BY name").fetchall()]
        languages = [dict(r) for r in conn.execute("SELECT * FROM languages ORDER BY language_name").fetchall()]
        locations = [dict(r) for r in conn.execute("SELECT * FROM locations ORDER BY place_name").fetchall()]
        motifs = [dict(r) for r in conn.execute("SELECT * FROM motifs ORDER BY motif_id").fetchall()]
        sources = [dict(r) for r in conn.execute("SELECT * FROM sources ORDER BY source_id").fetchall()]
        connections = [dict(r) for r in conn.execute("SELECT * FROM connections ORDER BY connection_id").fetchall()]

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
            d["is_iran"] = d.get("culture_id") == "CUL-IRN"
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
            "iran": {
                "timeline": dynasties,
                "thematicPanels": atlas.get("IRAN_THEMATIC_PANELS", []),
                "civilizations": atlas.get("CIVILIZATIONS_CATALOG", []),
                "paleoEpochs": atlas.get("PALEOGEOGRAPHY_EPOCHS", []),
                "massExtinctions": atlas.get("MASS_EXTINCTIONS", []),
                "scholarlySources": atlas.get("SCHOLARLY_SOURCES_CATALOG", []),
                "boundaryEpochs": thematic.get("HISTORICAL_BOUNDARY_EPOCHS", []),
            },
            "myth": {
                "stories": stories,
                "variants": variants,
                "cultures": cultures,
                "languages": languages,
                "locations": locations,
                "motifs": motifs,
                "sources": sources,
                "connections": connections,
                "hypotheses": hypotheses,
            },
            "kpis": {
                "iranEras": len(dynasties),
                "stories": len(stories),
                "variants": len(variants),
                "iranVariants": sum(1 for v in variants if v["is_iran"]),
                "cultures": len(cultures),
                "connections": len(connections),
            },
        }
    finally:
        conn.close()


class UnifiedAtlasHandler(BaseHTTPRequestHandler):
    def _send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _serve_file(self, base_dir: Path, rel_path: str):
        if rel_path.endswith("/") or rel_path == "":
            rel_path = rel_path + "index.html"
        file_path = (base_dir / rel_path.lstrip("/")).resolve()
        if not str(file_path).startswith(str(base_dir.resolve())):
            self.send_error(403, "Forbidden")
            return
        if file_path.is_dir():
            file_path = file_path / "index.html"
        if not file_path.is_file():
            self.send_error(404, "Not Found")
            return
        ctype, _ = mimetypes.guess_type(str(file_path))
        if not ctype:
            ctype = "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        content = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _read_json_body(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        return json.loads(raw.decode("utf-8"))

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/unified":
            self._send_json(fetch_unified_data())
            return
        if path == "/api/health":
            self._send_json({"status": "ok", "project": "Iran-Zamin & Earth Myth Atlas"})
            return

        # Mount full Earth-Through-Time + Tabar Wiki under /earth/
        if path == "/earth":
            self.send_response(301)
            self.send_header("Location", "/earth/")
            self.end_headers()
            return
        if path.startswith("/earth/"):
            rel = path[len("/earth/"):]
            self._serve_file(EARTH_DIR, rel)
            return

        # Mount Daneshsara Tabar & Genetics Wiki under /daneshsara/
        if path == "/daneshsara":
            self.send_response(301)
            self.send_header("Location", "/daneshsara/tabar/")
            self.end_headers()
            return
        if path.startswith("/daneshsara/"):
            rel = path[len("/daneshsara/"):]
            self._serve_file(DANESHSARA_DIR, rel)
            return

        # Serve Unified Hub from public/
        self._serve_file(PUBLIC_DIR, path)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/variants":
            try:
                payload = self._read_json_body()
                variant_id = f"VAR-U-{uuid.uuid4().hex[:6].upper()}"
                conn = get_db()
                try:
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
        print(f"[IranEarthMythAtlas] {self.address_string()} - {format % args}")


def run_server(host="127.0.0.1", port=8770):
    server = ThreadingHTTPServer((host, port), UnifiedAtlasHandler)
    print(f"Iran-Zamin & Earth Myth Atlas running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()
