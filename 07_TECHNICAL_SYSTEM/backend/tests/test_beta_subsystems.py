"""
Phase 6 & 7 Full-Feature Beta Test Suite (Gate 7 Verification).
Tests ALL 4 Specialized Encyclopedias (03-06), Dual Historical Timeline (08.3),
Multi-Layer Graph with Characters & Edge Evidence (08.2), 9-State Workflow Queue,
Live Hypothesis/Divergence Creation, and All Modular Static Assets (CSS/JS/HTML).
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


def http_req(port: int, method: str, path: str, body=None, role="PUBLIC_READER", user="beta_tester"):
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


def run_beta_tests():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "beta_atlas.db"
        engine = AtlasDomainEngine(db_path=db_path)
        server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(engine))
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        try:
            # 1. Modular Static Assets Served Cleanly (HTML, CSS, 4 JS modules) + Path Traversal Blocked
            for asset, expected_mime in [
                ("/static/styles.css", "text/css"),
                ("/static/viz_map.js", "application/javascript"),
                ("/static/viz_graph.js", "application/javascript"),
                ("/static/viz_timeline.js", "application/javascript"),
                ("/static/app.js", "application/javascript"),
            ]:
                st, ct, body = http_req(port, "GET", asset)
                assert st == 200 and expected_mime in ct and len(body) > 500, f"Asset failed: {asset} st={st}"
            st_trav, _, _ = http_req(port, "GET", "/static/../app/main.py")
            assert st_trav == 404, f"Path traversal should return 404, got {st_trav}"
            print("[PASS 01/09] All 5 modular CSS/JS assets served cleanly & path traversal blocked (404).")

            # 2. Subsystem 03: Mythology & Religion Encyclopedia
            st, _, rel = http_req(port, "GET", "/api/v1/encyclopedia/religions")
            assert st == 200 and len(rel["items"]) == 10 and len(rel["belief_statuses"]) == 8
            abrahamic = next(x for x in rel["items"] if x["code"] == "REL-01")
            assert any(b["code"] == "BEL-01" for b in abrahamic["belief_breakdown"])
            print("[PASS 02/09] Subsystem 03 (Religion Encyclopedia): 10 branches & independent belief-status breakdown verified.")

            # 3. Subsystem 04: Character & Creature Encyclopedia
            st, _, chars = http_req(port, "GET", "/api/v1/encyclopedia/characters")
            assert st == 200 and chars["count"] == 44 and len(chars["categories"]) == 7
            st_f, _, div_chars = http_req(port, "GET", "/api/v1/encyclopedia/characters?category=CHR-01")
            assert st_f == 200 and div_chars["count"] >= 12
            print(f"[PASS 03/09] Subsystem 04 (Character Encyclopedia): {chars['count']} characters across 7 categories verified.")

            # 4. Subsystem 05: Motif & Narrative Index (+ Propp 31 & EVT 20)
            st, _, mots = http_req(port, "GET", "/api/v1/encyclopedia/motifs")
            assert st == 200 and mots["count"] == 18 and len(mots["propp_31_functions"]) == 31 and len(mots["events_taxonomy"]) == 20
            flood_m = next(x for x in mots["items"] if x["code"] == "MOT-00001")
            assert flood_m["variant_count"] == 11 and len(flood_m["region_spread"]) >= 6, f"Unexpected flood_m: {flood_m}"
            print(f"[PASS 04/09] Subsystem 05 (Motif Index): {mots['count']} motifs, 31 Propp functions & global spread verified.")

            # 5. Subsystem 06: Source & Research Library (6 Priority Tiers + 4-Layer Copyright)
            st, _, srcs = http_req(port, "GET", "/api/v1/encyclopedia/sources")
            assert st == 200 and srcs["count"] == 61 and len(srcs["tiers"]) == 6
            st_oral, _, oral_srcs = http_req(port, "GET", "/api/v1/encyclopedia/sources?tier=ORAL_ETHNOGRAPHIC_ARCHIVE")
            assert st_oral == 200 and oral_srcs["count"] >= 20
            print(f"[PASS 05/09] Subsystem 06 (Source Library): {srcs['count']} sources across 6 tiers ({oral_srcs['count']} oral archives) verified.")

            # 6. Subsystem 08.3: Dual Historical Timeline (Separating Oral Composition vs. Writing)
            st, _, tl = http_req(port, "GET", "/api/v1/timeline")
            assert st == 200 and tl["count"] == 76 and len(tl["era_bands"]) == 6
            rigveda = next(x for x in tl["items"] if x["code"] == "VAR-000038")
            assert rigveda["oral_comp_lo"] == -1500 and rigveda["written_lo"] == 500
            print(f"[PASS 06/09] Subsystem 08.3 (Dual Historical Timeline): {tl['count']} variants, 6 era bands & Rigveda oral-vs-written separation verified.")

            # 7. Subsystem 08.2: Multi-Layer Graph with Characters & Clickable Edge Counter-Evidence
            st, _, g = http_req(port, "GET", "/api/v1/graph?center=VAR-000037&include_characters=true")
            types = {n["type"] for n in g["nodes"]}
            hyp_edges = [e for e in g["edges"] if e.get("statement")]
            assert st == 200 and {"VARIANT", "MOTIF", "CHARACTER"}.issubset(types)
            assert len(hyp_edges) >= 1 and bool(hyp_edges[0]["contradicting_evidence"])
            print(f"[PASS 07/09] Subsystem 08.2 (Force Graph): Multi-layer VARIANT+MOTIF+CHARACTER graph ({g['node_count']} nodes) & edge counter-evidence verified.")

            # 8. Editorial 9-State Workflow Queue RBAC
            st_pub, _, _ = http_req(port, "GET", "/api/v1/workflow/queue", role="PUBLIC_READER")
            assert st_pub == 403
            st_rev, _, q = http_req(port, "GET", "/api/v1/workflow/queue", role="SCHOLARLY_REVIEWER")
            assert st_rev == 200 and q["count"] == 76 and "allowed_next" in q["items"][0]
            print("[PASS 08/09] Editorial 9-State Queue: PUBLIC_READER blocked (403); SCHOLARLY_REVIEWER granted (200).")

            # 9. Live Creation of Hypothesis & 7-Axis Divergence (incl. v1.1 DIV-07)
            st_h, _, h_new = http_req(port, "POST", "/api/v1/hypotheses", {
                "source_variant": "VAR-000024", "target_variant": "VAR-000027",
                "rel_type": "INDEPENDENT_PARALLEL", "origin_model": "INDEPENDENT_EMERGENCE",
                "statement": "Parallel fire-acquisition trickster structure in Greece (Prometheus) and Polynesia (Māui).",
                "supporting_evidence": "Trickster hero steals/extracts fire from elder deity for humanity.",
                "contradicting_evidence": "Zero historical transmission corridor between Archaic Greece and Aotearoa.",
                "confidence": "HIGH", "similarity_only": True
            }, role="CURATOR")
            assert st_h == 201 and h_new["code"].startswith("CON-")
            st_d, _, d_new = http_req(port, "POST", "/api/v1/divergences", {
                "variant_a": "VAR-000025", "variant_b": "VAR-000027", "axis": "DIV-07",
                "summary_en": "Winter solstice royal festival context vs. Polynesian genealogical trickster cycle.",
                "a_detail": "Performed/commemorated in Iranian Sadeh fire festival.",
                "b_detail": "Transmitted in Māori whakapapa oral cycles explaining fire-ploughing timber."
            }, role="CURATOR")
            assert st_d == 201 and d_new["axis"] == "DIV-07"
            print(f"[PASS 09/09] Live Hypothesis ({h_new['code']}) & v1.1 DIV-07 Divergence creation verified.")

            print("\nALL 9 PHASE 6 & 7 BETA SUBSYSTEM TESTS PASSED 100% (GATE 7 VERIFIED).")
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    run_beta_tests()
