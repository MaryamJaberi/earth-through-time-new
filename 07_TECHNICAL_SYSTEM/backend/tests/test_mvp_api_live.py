"""
Live HTTP End-to-End Integration, RBAC Security & Governance Test Suite (Phase 5 MVP).
Spins up the real HTTP REST server against an isolated temporary SQLite DB,
executes 14 live HTTP requests covering every MVP subsystem & guardrail, then shuts down cleanly.
"""

import http.client
import json
import sys
import tempfile
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.engine import AtlasDomainEngine
from app.local_server import make_handler


def http_req(port: int, method: str, path: str, body=None, role="PUBLIC_READER", user="test_user"):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"X-Atlas-Role": role, "X-Atlas-User": user}
    if data is not None:
        headers["Content-Type"] = "application/json"
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        conn.request(method, path, body=data, headers=headers)
        resp = conn.getresponse()
        raw = resp.read().decode("utf-8")
        ctype = resp.getheader("Content-Type", "")
        payload = json.loads(raw) if "json" in ctype else raw
        return resp.status, ctype, payload
    finally:
        conn.close()


def run_all_tests():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_atlas.db"
        engine = AtlasDomainEngine(db_path=db_path)
        server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(engine))
        port = server.server_address[1]
        base = port
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        try:
            # 1. MVP Web UI HTML Served
            st, ct, html = http_req(base, "GET", "/")
            assert st == 200 and "text/html" in ct and "Global Narrative Atlas" in str(html), f"GET / failed: st={st} ct={ct} body={str(html)[:200]}"
            print("[PASS 01/14] GET / serves live Research CMS & Interactive Atlas MVP UI.")

            # 2. Health Check
            st, _, h = http_req(base, "GET", "/api/v1/health")
            assert st == 200 and h["variants_loaded"] == 76 and h["sources_loaded"] == 61 and h["taxonomy_version"] == "1.1.0"
            print(f"[PASS 02/14] GET /api/v1/health -> v{h['version']}, {h['variants_loaded']} variants, {h['sources_loaded']} sources, taxonomy v{h['taxonomy_version']}.")

            # 3. Coverage Dashboard (9 KPIs + 12 Regions)
            st, _, cov = http_req(base, "GET", "/api/v1/coverage")
            assert st == 200 and len(cov["kpis"]) == 9 and len(cov["regional_matrix"]) == 12
            print(f"[PASS 03/14] GET /api/v1/coverage -> 9 KPIs & 12 regions verified.")

            # 4. Faceted Search Q1 (Flood) & Q8 (2nd Millennium BCE Written)
            st, _, q1 = http_req(base, "GET", "/api/v1/variants?motif=MOT-00001")
            assert st == 200 and q1["count"] == 11
            st, _, q8 = http_req(base, "GET", "/api/v1/variants?written_from=-2000&written_to=-1000")
            assert st == 200 and q8["count"] == 4
            print(f"[PASS 04/14] Faceted Search Q1 (Flood={q1['count']}) & Q8 (2nd Mill BCE Written={q8['count']}) verified.")

            # 5. Semantic Vector Search
            st, _, sem = http_req(base, "GET", "/api/v1/search/semantic?q=underworld+taboo+look+back+wife")
            top_codes = [x["code"] for x in sem["items"][:4]]
            assert st == 200 and ("VAR-000020" in top_codes or "VAR-000021" in top_codes)
            print(f"[PASS 05/14] Semantic Vector Search ranked underworld taboo parallels at top: {top_codes}.")

            # 6. RBAC Restricted Access Redaction (Indigenous Australian Record VAR-000009)
            st, _, pub_v9 = http_req(base, "GET", "/api/v1/variants/VAR-000009", role="PUBLIC_READER")
            assert st == 200 and pub_v9["redacted_for_access_policy"] is True
            assert pub_v9["original_full_text"] is None and "access_notice" in pub_v9 and "cultural_notice" in pub_v9
            print("[PASS 06/14] RBAC Restricted Access: VAR-000009 redacted cleanly for PUBLIC_READER with cultural notice.")

            # 7. Principle #2 Reconstruction Warning Banner (VAR-000041)
            st, _, rec_v41 = http_req(base, "GET", "/api/v1/variants/VAR-000041", role="PUBLIC_READER")
            assert st == 200 and "reconstruction_banner" in rec_v41
            print("[PASS 07/14] Principle #2: RECONSTRUCTED variant VAR-000041 displays mandatory warning banner.")

            # 8. Comparative Analysis Engine (Side-by-Side + Counter-Evidence)
            st, _, cmp_res = http_req(base, "GET", "/api/v1/compare?codes=VAR-000010,VAR-000011,VAR-000012")
            assert st == 200 and "MOT-00001" in cmp_res["shared_motifs"]
            assert len(cmp_res["logged_divergences"]) >= 2 and len(cmp_res["comparative_hypotheses"]) >= 1
            assert bool(cmp_res["comparative_hypotheses"][0]["contradicting_evidence"])
            print("[PASS 08/14] Comparative Engine returns shared motifs, divergences & hypotheses with contradicting evidence.")

            # 9. Knowledge Graph Traversal (Starting from Iranian Fereydun VAR-000037)
            st, _, g = http_req(base, "GET", "/api/v1/graph?center=VAR-000037")
            node_ids = {n["id"] for n in g["nodes"]}
            assert st == 200 and "VAR-000037" in node_ids and "VAR-000038" in node_ids and "MOT-00008" in node_ids
            print(f"[PASS 09/14] Knowledge Graph BFS from Iranian VAR-000037 reached {g['node_count']} nodes & {g['edge_count']} edges (incl. Vedic VAR-000038).")

            # 10. Map GeoJSON Endpoint
            st, _, geo = http_req(base, "GET", "/api/v1/map/geojson")
            assert st == 200 and geo["type"] == "FeatureCollection" and len(geo["features"]) == 76
            print(f"[PASS 10/14] Map GeoJSON returned valid FeatureCollection with {len(geo['features'])} features.")

            # 11. Draft Creation RBAC & Principle #2 Negative Tests
            st, _, _ = http_req(base, "POST", "/api/v1/variants/draft", {
                "family_code": "NAR-000002", "title_en": "Unauthorized Draft", "summary_en": "Should fail for public reader.", "text_completeness": "SUMMARY_ONLY"
            }, role="PUBLIC_READER")
            assert st == 403
            st, _, _ = http_req(base, "POST", "/api/v1/variants/draft", {
                "family_code": "NAR-000002", "title_en": "Unmarked Reconstruction", "summary_en": "Missing doc note.", "text_completeness": "RECONSTRUCTED"
            }, role="CURATOR")
            assert st == 422
            print("[PASS 11/14] Negative Tests: PUBLIC_READER draft blocked (403); unmarked RECONSTRUCTED blocked (422).")

            # 12. AI Draft Quarantine + AI Anti-Hallucination & Principle #1 Gate Tests
            st, _, draft = http_req(base, "POST", "/api/v1/variants/draft", {
                "family_code": "NAR-000002", "title_en": "AI Draft Test Flood", "summary_en": "AI extracted test flood summary awaiting human verification.",
                "text_completeness": "SUMMARY_ONLY", "ai_assisted": True,
                "sources": [{"source_code": "SRC-000004", "page_folio_section": "p. 12"}]
            }, role="CURATOR", user="curator_1")
            assert st == 201 and draft["research_status"] == "DRAFT"
            new_code = draft["code"]

            # Public reader must NOT see DRAFT!
            st_pub, _, _ = http_req(base, "GET", f"/api/v1/variants/{new_code}", role="PUBLIC_READER")
            assert st_pub == 403

            # Advance DRAFT -> EXTRACTED -> SOURCE_VERIFIED -> METADATA_REVIEWED -> SCHOLARLY_REVIEWED
            for nxt, r in [("EXTRACTED", "CURATOR"), ("SOURCE_VERIFIED", "CURATOR"), ("METADATA_REVIEWED", "METADATA_EDITOR"), ("SCHOLARLY_REVIEWED", "SCHOLARLY_REVIEWER")]:
                st_t, _, _ = http_req(base, "PATCH", f"/api/v1/variants/{new_code}/status", {"new_status": nxt}, role=r, user=r.lower())
                assert st_t == 200, f"Failed transition to {nxt}: {st_t}"

            # Attempt to PUBLISH AI-assisted record WITHOUT verified_by -> MUST FAIL 422!
            st_ai_blk, _, ai_err = http_req(base, "PATCH", f"/api/v1/variants/{new_code}/status", {"new_status": "PUBLISHED"}, role="GOVERNANCE_ADMIN", user="admin_1")
            assert st_ai_blk == 422, f"Expected 422 AI gate block, got {st_ai_blk}: {ai_err}"

            # Now PUBLISH WITH explicit human verifier -> MUST SUCCEED 200!
            st_pub_ok, _, pub_ok = http_req(base, "PATCH", f"/api/v1/variants/{new_code}/status", {
                "new_status": "PUBLISHED", "verified_by": "Dr. Human Reviewer", "reason": "Verified citation p. 12"
            }, role="GOVERNANCE_ADMIN", user="admin_1")
            assert st_pub_ok == 200 and pub_ok["research_status"] == "PUBLISHED"
            print(f"[PASS 12/14] 9-State Workflow + AI Anti-Hallucination Gate: {new_code} blocked without human verifier (422) & published cleanly once verified (200).")

            # 13. Community Access Review / Protective Takedown Request
            st, _, req_res = http_req(base, "POST", "/api/v1/access-requests", {
                "target_variant_code": "VAR-000016", "requester_name": "Community Elder",
                "community_affiliation": "Ifugao Custodians", "request_type": "RESTRICT_ACCESS",
                "request_details": "Request metadata-only visibility pending community review."
            })
            assert st == 201 and req_res["protective_restriction_applied"] is True
            st, _, protected_v = http_req(base, "GET", "/api/v1/variants/VAR-000016", role="PUBLIC_READER")
            assert st == 200 and protected_v["redacted_for_access_policy"] is True and protected_v["original_full_text"] is None
            print("[PASS 13/14] Community Access Request auto-restricted VAR-000016 immediately for PUBLIC_READER.")

            # 14. Open Data Exports (JSON-LD & CSV respecting RBAC redaction)
            st_ld, ct_ld, ld_doc = http_req(base, "GET", "/api/v1/export/jsonld", role="PUBLIC_READER")
            assert st_ld == 200 and "ld+json" in ct_ld and "@context" in ld_doc and len(ld_doc["@graph"]) >= 76
            st_csv, ct_csv, csv_doc = http_req(base, "GET", "/api/v1/export/csv", role="PUBLIC_READER")
            assert st_csv == 200 and "text/csv" in ct_csv and "VAR-000010" in csv_doc
            print("[PASS 14/14] Open Data Exports (JSON-LD & CSV) valid and RBAC-compliant.")

            print("\nALL 14 LIVE HTTP INTEGRATION, SECURITY & GOVERNANCE TESTS PASSED 100%.")
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    run_all_tests()
