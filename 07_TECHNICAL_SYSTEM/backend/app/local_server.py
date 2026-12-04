"""
Zero-Dependency Local HTTP/REST & MVP Web UI Server (Phase 5 MVP).
Exposes the EXACT SAME /api/v1/... endpoints as app/main.py (FastAPI) using Python stdlib
so the entire MVP (API + Research CMS + Interactive Atlas Explorer) runs immediately
without requiring Docker or pip installations!

Run:
    python 07_TECHNICAL_SYSTEM/backend/app/local_server.py --port 8000
"""

import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.engine import AtlasDomainEngine
from app.core.governance import GovernanceError

STATIC_DIR = BACKEND_DIR / "static"


def make_handler(engine: AtlasDomainEngine):
    class AtlasRequestHandler(BaseHTTPRequestHandler):
        def _send_json(self, payload, status=200):
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Atlas-Role, X-Atlas-User")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, PATCH, OPTIONS")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_raw(self, content: str, content_type: str, status=200):
            body = content.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_json_body(self):
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            return json.loads(raw.decode("utf-8"))

        def _role(self) -> str:
            return self.headers.get("X-Atlas-Role", "PUBLIC_READER")

        def _user(self) -> str:
            return self.headers.get("X-Atlas-User", "anonymous")

        def log_message(self, format, *args):
            return  # Keep console clean during tests

        def do_OPTIONS(self):
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Atlas-Role, X-Atlas-User")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, PATCH, OPTIONS")
            self.end_headers()

        def do_GET(self):
            parsed = urlparse(self.path)
            path = parsed.path.rstrip("/") or "/"
            qs = {k: v[0] for k, v in parse_qs(parsed.query).items()}
            role = self._role()

            try:
                if path == "/" or path == "/index.html":
                    idx = STATIC_DIR / "index.html"
                    if idx.exists():
                        return self._send_raw(idx.read_text(encoding="utf-8"), "text/html; charset=utf-8")
                    return self._send_json({"message": "Global Narrative Atlas MVP API", "health": "/api/v1/health"})

                if path.startswith("/static/"):
                    fname = path.split("/static/", 1)[1]
                    target = (STATIC_DIR / fname).resolve()
                    if str(target).startswith(str(STATIC_DIR.resolve())) and target.is_file():
                        mime = "application/javascript; charset=utf-8" if fname.endswith(".js") else (
                            "text/css; charset=utf-8" if fname.endswith(".css") else "text/plain; charset=utf-8"
                        )
                        return self._send_raw(target.read_text(encoding="utf-8"), mime)
                    return self._send_json({"detail": f"Static asset not found: {fname}"}, status=404)

                if path == "/api/v1/health":
                    return self._send_json(engine.health())
                if path == "/api/v1/taxonomy":
                    return self._send_json(engine.taxonomy)
                if path == "/api/v1/families":
                    return self._send_json({"items": engine.list_families()})
                if path == "/api/v1/variants":
                    return self._send_json(engine.search_variants(qs, role))
                if path.startswith("/api/v1/variants/"):
                    code = path.split("/api/v1/variants/")[1]
                    return self._send_json(engine.get_variant(code, role))
                if path == "/api/v1/search/semantic":
                    q = qs.get("q", "")
                    top_k = int(qs.get("top_k", "8"))
                    return self._send_json(engine.semantic_search(q, role, top_k))
                if path == "/api/v1/compare":
                    codes = [c.strip() for c in qs.get("codes", "").split(",") if c.strip()]
                    return self._send_json(engine.compare_variants(codes, role))
                if path == "/api/v1/graph":
                    inc_chr = qs.get("include_characters", "false").lower() in ("true", "1", "yes")
                    return self._send_json(engine.knowledge_graph(qs.get("center"), role, include_characters=inc_chr))
                if path == "/api/v1/encyclopedia/religions":
                    return self._send_json(engine.encyclopedia_religions(role))
                if path == "/api/v1/encyclopedia/characters":
                    return self._send_json(engine.encyclopedia_characters(role, qs.get("category")))
                if path == "/api/v1/encyclopedia/motifs":
                    return self._send_json(engine.encyclopedia_motifs(role))
                if path == "/api/v1/encyclopedia/sources":
                    return self._send_json(engine.encyclopedia_sources(role, qs.get("tier"), qs.get("region")))
                if path == "/api/v1/timeline":
                    return self._send_json(engine.dual_timeline(role, qs.get("family"), qs.get("region")))
                if path == "/api/v1/workflow/queue":
                    return self._send_json(engine.workflow_queue(role))
                if path == "/api/v1/map/geojson":
                    return self._send_json(engine.map_geojson(role))
                if path == "/api/v1/coverage":
                    return self._send_json(engine.coverage_dashboard())
                if path.startswith("/api/v1/catalog/"):
                    kind = path.split("/api/v1/catalog/")[1]
                    return self._send_json({"kind": kind, "items": engine.list_reference(kind)})
                if path.startswith("/api/v1/export/"):
                    fmt = path.split("/api/v1/export/")[1]
                    mime, body = engine.export_data(fmt, role)
                    return self._send_raw(body, mime)

                return self._send_json({"detail": f"Not found: {path}"}, status=404)
            except GovernanceError as exc:
                return self._send_json({"detail": exc.message}, status=exc.status_code)
            except Exception as exc:
                return self._send_json({"detail": str(exc)}, status=500)

        def do_POST(self):
            parsed = urlparse(self.path)
            path = parsed.path.rstrip("/")
            try:
                body = self._read_json_body()
                if path == "/api/v1/variants/draft":
                    res = engine.create_variant_draft(body, self._role(), self._user())
                    return self._send_json(res, status=201)
                if path == "/api/v1/access-requests":
                    res = engine.submit_access_review_request(body)
                    return self._send_json(res, status=201)
                if path == "/api/v1/hypotheses":
                    res = engine.create_hypothesis(body, self._role(), self._user())
                    return self._send_json(res, status=201)
                if path == "/api/v1/divergences":
                    res = engine.create_divergence(body, self._role(), self._user())
                    return self._send_json(res, status=201)
                return self._send_json({"detail": f"Not found: {path}"}, status=404)
            except GovernanceError as exc:
                return self._send_json({"detail": exc.message}, status=exc.status_code)
            except Exception as exc:
                return self._send_json({"detail": str(exc)}, status=500)

        def do_PATCH(self):
            parsed = urlparse(self.path)
            path = parsed.path.rstrip("/")
            try:
                body = self._read_json_body()
                if path.startswith("/api/v1/variants/") and path.endswith("/status"):
                    code = path.split("/api/v1/variants/")[1].rsplit("/status", 1)[0]
                    res = engine.transition_variant_status(
                        code,
                        body.get("new_status", ""),
                        self._role(),
                        self._user(),
                        body.get("reason", ""),
                        body.get("verified_by"),
                    )
                    return self._send_json(res, status=200)
                return self._send_json({"detail": f"Not found: {path}"}, status=404)
            except GovernanceError as exc:
                return self._send_json({"detail": exc.message}, status=exc.status_code)
            except Exception as exc:
                return self._send_json({"detail": str(exc)}, status=500)

    return AtlasRequestHandler


def run_server(host: str = "127.0.0.1", port: int = 8000, db_path: Path | None = None):
    engine = AtlasDomainEngine(db_path=db_path)
    server = ThreadingHTTPServer((host, port), make_handler(engine))
    print(f"Global Narrative Atlas MVP running at http://{host}:{port}")
    print(f"  - Web UI (Atlas + Research CMS): http://{host}:{port}/")
    print(f"  - Health & Coverage API        : http://{host}:{port}/api/v1/health")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Global Narrative Atlas Zero-Setup MVP Server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    run_server(host=args.host, port=args.port)
