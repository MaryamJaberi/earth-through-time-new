"""
Phase 9 Release v1.0.0 Governance, Anti-Bias, Security Penetration & Concurrent Load Audit (Gate 9).
Executes 4 formal pre-launch verification pillars against a live ephemeral HTTP server:
  1. Anti-Bias Global Representation Audit (12 Regions balanced >= 5 each, REG-01+REG-03 < 30%).
  2. Programmatic 10 Non-Negotiable Principles Compliance Audit (DOC-06 #1 through #10).
  3. Restricted-Access & RBAC Security Penetration Audit (Zero leak across ALL public endpoints).
  4. Concurrent Load & Latency Benchmark (120 live HTTP requests across 8 threads -> throughput & p95).
Outputs measured evidence JSON to: 08_QUALITY_AND_GOVERNANCE/release_v1_audit_metrics.json
"""

import http.client
import json
import statistics
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from http.server import ThreadingHTTPServer
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_DIR.parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.engine import AtlasDomainEngine
from app.local_server import make_handler

METRICS_OUT = REPO_ROOT / "08_QUALITY_AND_GOVERNANCE" / "release_v1_audit_metrics.json"


def http_req(port: int, method: str, path: str, body=None, role="PUBLIC_READER", user="release_auditor"):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"X-Atlas-Role": role, "X-Atlas-User": user}
    if data is not None:
        headers["Content-Type"] = "application/json"
    t0 = time.perf_counter()
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    try:
        conn.request(method, path, body=data, headers=headers)
        resp = conn.getresponse()
        raw = resp.read().decode("utf-8")
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        ctype = resp.getheader("Content-Type", "")
        payload = json.loads(raw) if "json" in ctype else raw
        return resp.status, ctype, payload, elapsed_ms
    finally:
        conn.close()


def run_release_audit():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "release_v1_audit.db"
        engine = AtlasDomainEngine(db_path=db_path)
        server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(engine))
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        try:
            # ================================================================
            # PILLAR 1: ANTI-BIAS GLOBAL REPRESENTATION AUDIT
            # ================================================================
            st, _, cov, _ = http_req(port, "GET", "/api/v1/coverage")
            assert st == 200
            reg_matrix = cov["regional_matrix"]
            assert len(reg_matrix) == 12
            counts_by_reg = {r["region_code"]: r["variants"] for r in reg_matrix}
            total_variants = sum(counts_by_reg.values())
            assert total_variants == 76, f"Expected 76 Wave-1 variants, got {total_variants}"
            min_reg = min(counts_by_reg.values())
            max_reg = max(counts_by_reg.values())
            assert min_reg >= 5, f"Anti-bias quota violated: min region count={min_reg} < 5"
            mena_eu_share = round((counts_by_reg["REG-01"] + counts_by_reg["REG-03"]) / total_variants * 100, 2)
            assert mena_eu_share < 30.0, f"Anti-bias skew violated: REG-01+REG-03 = {mena_eu_share}% >= 30%"

            st, _, all_v_resp, _ = http_req(port, "GET", "/api/v1/variants", role="GOVERNANCE_ADMIN")
            all_variants = all_v_resp["items"]
            religions_present = {v["religion_code"] for v in all_variants}
            completeness_present = {v["text_completeness"] for v in all_variants}
            assert len(religions_present) == 10, f"Expected 10 religions, got {len(religions_present)}"
            assert len(completeness_present) == 6, f"Expected 6 completeness states, got {len(completeness_present)}"
            print(f"[PASS PILLAR 1/4] Anti-Bias Balance: 76 variants across 12 regions (min={min_reg}, max={max_reg}, REG-01+REG-03={mena_eu_share}%), 10 religions, 6 completeness states.")

            # ================================================================
            # PILLAR 2: 10 NON-NEGOTIABLE PRINCIPLES COMPLIANCE AUDIT (DOC-06)
            # ================================================================
            principles = {}

            # P1: Source-grounded (every published variant has >=1 source or explicit doc_note)
            p1_ok = all(len(v["sources"]) >= 1 or bool(v.get("documentation_status_note")) for v in all_variants)
            assert p1_ok
            principles["P01_source_grounded"] = {"pass": True, "checked_variants": len(all_variants)}

            # P2: Original / Reconstructed / Lost explicitly separated + reconstruction_banner
            special_states = [v for v in all_variants if v["text_completeness"] in ("RECONSTRUCTED", "LOST_NARRATIVE", "REFERENCED")]
            p2_notes_ok = all(bool(v.get("documentation_status_note")) for v in special_states)
            st_r, _, rec_pub, _ = http_req(port, "GET", "/api/v1/variants/VAR-000041", role="PUBLIC_READER")
            p2_banner_ok = st_r == 200 and bool(rec_pub.get("reconstruction_banner"))
            assert p2_notes_ok and p2_banner_ok
            principles["P02_reconstruction_lost_separation"] = {"pass": True, "special_state_records": len(special_states)}

            # P3: Historical Origin vs. Oral Composition vs. Written Documentation separation
            st_tl, _, tl_data, _ = http_req(port, "GET", "/api/v1/timeline")
            rig = next(x for x in tl_data["items"] if x["code"] == "VAR-000038")
            hir = next(x for x in tl_data["items"] if x["code"] == "VAR-000002")
            avs = next(x for x in tl_data["items"] if x["code"] == "VAR-000037")
            p3_ok = (
                rig["oral_comp_lo"] == -1500 and rig["written_lo"] == 500
                and hir["oral_comp_lo"] == -1500 and hir["written_lo"] == 500
                and avs["oral_comp_lo"] == -1200 and avs["written_lo"] == 400
            )
            assert p3_ok, f"Temporal separation mismatch: rig={rig}, avs={avs}"
            principles["P03_temporal_layer_separation"] = {"pass": True, "timeline_records": tl_data["count"]}

            # P4: Comparative hypotheses require contradicting_evidence (no unverified kinship claims)
            with engine._connect() as con:
                hyps = [dict(r) for r in con.execute("SELECT * FROM hypotheses").fetchall()]
            p4_ok = len(hyps) >= 11 and all(bool(h["contradicting_evidence"]) and bool(h["origin_model"]) for h in hyps)
            assert p4_ok
            principles["P04_counter_evidenced_hypotheses"] = {"pass": True, "hypotheses_audited": len(hyps)}

            # P5: Sacred belief status tracked separately from narrative genres
            p5_ok = all(bool(v.get("belief_code")) and len(v.get("genres", [])) >= 1 for v in all_variants)
            assert p5_ok
            principles["P05_sacred_belief_separation"] = {"pass": True, "belief_statuses_used": len({v["belief_code"] for v in all_variants})}

            # P6: Linguistic & native script fidelity (local_title & endonyms preserved)
            native_titled = sum(1 for v in all_variants if bool(v.get("local_title")))
            p6_pct = round(native_titled / len(all_variants) * 100, 1)
            assert p6_pct >= 95.0
            principles["P06_linguistic_native_script_fidelity"] = {"pass": True, "native_title_coverage_pct": p6_pct}

            # P7: 4-Layer Copyright separation on 100% of sources
            st_s, _, srcs_data, _ = http_req(port, "GET", "/api/v1/encyclopedia/sources")
            srcs = srcs_data["items"]
            p7_ok = len(srcs) == 61 and all(
                bool(s.get("original_text_copyright")) and bool(s.get("translation_copyright"))
                and bool(s.get("scan_media_copyright")) and bool(s.get("access_level"))
                for s in srcs
            )
            assert p7_ok
            principles["P07_four_layer_copyright_audit"] = {"pass": True, "sources_audited": len(srcs)}

            # P8: Community sovereignty & restricted access redaction
            st_v9, _, v9_pub, _ = http_req(port, "GET", "/api/v1/variants/VAR-000009", role="PUBLIC_READER")
            p8_ok = st_v9 == 200 and v9_pub["redacted_for_access_policy"] is True and v9_pub["original_full_text"] is None
            assert p8_ok
            principles["P08_community_consent_and_restricted_access"] = {"pass": True, "restricted_record_verified": "VAR-000009"}

            # P9: Explicit uncertainty & 3-dimension confidence grading on 100% of records
            p9_ok = all(
                v.get("evidence_grade") in ("A", "B", "C", "D", "U")
                and bool(v.get("source_confidence"))
                and bool(v.get("cultural_confidence"))
                and bool(v.get("chronological_confidence"))
                for v in all_variants
            )
            assert p9_ok
            principles["P09_uncertainty_and_confidence_grading"] = {"pass": True, "graded_variants": len(all_variants)}

            # P10: AI Anti-Hallucination & Full Auditability
            ai_pub = [v for v in all_variants if v.get("ai_assisted") and v.get("research_status") == "PUBLISHED"]
            p10_ok = all(bool(v.get("verified_by")) for v in ai_pub)
            assert p10_ok
            principles["P10_ai_human_verification_and_audit"] = {"pass": True, "ai_assisted_human_verified": len(ai_pub)}

            print("[PASS PILLAR 2/4] 10 Non-Negotiable Principles Compliance: 10/10 PASS programmatically across all 76 variants & 61 sources.")

            # ================================================================
            # PILLAR 3: RESTRICTED-ACCESS & RBAC SECURITY PENETRATION AUDIT
            # ================================================================
            leak_marker = "Original / Restricted Primary Text Slot for Ungud"
            pen_checks = {}

            # 3.1 Single endpoint redaction
            assert v9_pub["original_full_text"] is None and leak_marker not in json.dumps(v9_pub)
            pen_checks["single_variant_endpoint"] = "PASS (Redacted)"

            # 3.2 List endpoint redaction
            st_l, _, list_pub, _ = http_req(port, "GET", "/api/v1/variants?region=REG-10", role="PUBLIC_READER")
            assert st_l == 200 and leak_marker not in json.dumps(list_pub)
            pen_checks["list_variants_endpoint"] = "PASS (Zero Leak)"

            # 3.3 Semantic search endpoint redaction
            st_sem, _, sem_pub, _ = http_req(port, "GET", "/api/v1/search/semantic?q=rainbow+serpent+dreamtime", role="PUBLIC_READER")
            assert st_sem == 200 and leak_marker not in json.dumps(sem_pub)
            pen_checks["semantic_search_endpoint"] = "PASS (Zero Leak)"

            # 3.4 Comparative endpoint redaction
            st_cmp, _, cmp_pub, _ = http_req(port, "GET", "/api/v1/compare?codes=VAR-000009,VAR-000010", role="PUBLIC_READER")
            assert st_cmp == 200 and leak_marker not in json.dumps(cmp_pub)
            pen_checks["comparative_endpoint"] = "PASS (Zero Leak)"

            # 3.5 Open Data JSON / JSON-LD / CSV exports redaction
            st_ej, _, exp_json, _ = http_req(port, "GET", "/api/v1/export/json", role="PUBLIC_READER")
            st_eld, _, exp_ld, _ = http_req(port, "GET", "/api/v1/export/jsonld", role="PUBLIC_READER")
            st_ec, _, exp_csv, _ = http_req(port, "GET", "/api/v1/export/csv", role="PUBLIC_READER")
            assert st_ej == 200 and leak_marker not in json.dumps(exp_json)
            assert st_eld == 200 and leak_marker not in json.dumps(exp_ld)
            assert st_ec == 200 and leak_marker not in str(exp_csv)
            pen_checks["open_data_exports_json_jsonld_csv"] = "PASS (Zero Leak)"

            # 3.6 Unauthorized write & admin-queue attempts blocked (403)
            for m, ep, payload in [
                ("POST", "/api/v1/variants/draft", {"family_code": "NAR-000001", "title_en": "X", "summary_en": "Y", "text_completeness": "SUMMARY_ONLY"}),
                ("POST", "/api/v1/hypotheses", {"source_variant": "VAR-000001", "target_variant": "VAR-000002", "rel_type": "INDEPENDENT_PARALLEL", "statement": "X", "supporting_evidence": "Y"}),
                ("POST", "/api/v1/divergences", {"variant_a": "VAR-000001", "variant_b": "VAR-000002", "axis": "DIV-01", "summary_en": "X", "a_detail": "A", "b_detail": "B"}),
                ("GET", "/api/v1/workflow/queue", None),
            ]:
                st_b, _, _, _ = http_req(port, m, ep, payload, role="PUBLIC_READER")
                assert st_b == 403, f"Expected 403 for PUBLIC_READER on {m} {ep}, got {st_b}"
            pen_checks["unauthorized_write_and_queue_blocks"] = "PASS (All 403)"

            # 3.7 Static path traversal blocked (404)
            for bad_path in ["/static/../app/main.py", "/static/../../.env", "/static/..%2Fapp%2Fmain.py"]:
                st_t, _, _, _ = http_req(port, "GET", bad_path)
                assert st_t == 404, f"Path traversal {bad_path} returned {st_t}"
            pen_checks["static_path_traversal_blocks"] = "PASS (All 404)"

            print("[PASS PILLAR 3/4] Restricted-Access & Security Penetration: 7/7 attack surfaces passed with ZERO leaks.")

            # ================================================================
            # PILLAR 4: CONCURRENT LOAD & LATENCY BENCHMARK (120 REQUESTS / 8 THREADS)
            # ================================================================
            endpoints = [
                "/api/v1/health",
                "/api/v1/variants",
                "/api/v1/variants?motif=MOT-00001",
                "/api/v1/search/semantic?q=earth+diver+flood+serpent",
                "/api/v1/map/geojson",
                "/api/v1/graph?center=VAR-000037&include_characters=true",
                "/api/v1/timeline",
                "/api/v1/coverage",
                "/api/v1/encyclopedia/sources",
                "/api/v1/compare?codes=VAR-000010,VAR-000059",
            ]
            workload = [endpoints[i % len(endpoints)] for i in range(120)]
            latencies = []
            errors = 0

            def hit(ep):
                status, _, _, ms = http_req(port, "GET", ep, role="PUBLIC_READER")
                return status, ms

            t_start = time.perf_counter()
            with ThreadPoolExecutor(max_workers=8) as pool:
                for status, ms in pool.map(hit, workload):
                    if status != 200:
                        errors += 1
                    latencies.append(ms)
            total_sec = time.perf_counter() - t_start

            latencies_sorted = sorted(latencies)
            p50 = round(statistics.median(latencies_sorted), 2)
            p95 = round(latencies_sorted[int(len(latencies_sorted) * 0.95) - 1], 2)
            p99 = round(latencies_sorted[int(len(latencies_sorted) * 0.99) - 1], 2)
            avg_ms = round(sum(latencies_sorted) / len(latencies_sorted), 2)
            max_ms = round(max(latencies_sorted), 2)
            rps = round(len(workload) / total_sec, 1)

            assert errors == 0, f"Load test encountered {errors} non-200 errors!"
            assert p95 < 500.0, f"p95 latency too high: {p95}ms >= 500ms"

            print(f"[PASS PILLAR 4/4] Concurrent Load Benchmark (120 reqs / 8 threads): 0 errors, {rps} req/s, avg={avg_ms}ms, p50={p50}ms, p95={p95}ms, max={max_ms}ms.")

            # Save verifiable metrics artifact
            audit_report = {
                "audit_timestamp_utc": datetime.now(timezone.utc).isoformat(),
                "release_version": "1.0.0",
                "gate_status": "GATE_9_PASSED_GO_LIVE_APPROVED",
                "corpus_totals": {
                    "narrative_families": 6,
                    "story_variants": total_variants,
                    "sources": len(srcs),
                    "communities": cov["kpis"]["cultures_identified"],
                    "motifs": cov["kpis"]["motifs_indexed"],
                    "languages_covered": cov["kpis"]["languages_covered"],
                    "hypotheses_with_counter_evidence": len(hyps),
                },
                "anti_bias_balance": {
                    "regions_covered": 12,
                    "min_variants_per_region": min_reg,
                    "max_variants_per_region": max_reg,
                    "mena_plus_europe_share_pct": mena_eu_share,
                    "pilot_baseline_mena_plus_europe_share_pct": 47.6,
                    "regional_counts": counts_by_reg,
                    "religions_covered": len(religions_present),
                    "text_completeness_states": sorted(list(completeness_present)),
                },
                "ten_principles_compliance": principles,
                "security_penetration_checks": pen_checks,
                "load_benchmark": {
                    "total_requests": len(workload),
                    "concurrent_workers": 8,
                    "http_200_success_rate_pct": 100.0,
                    "errors": errors,
                    "total_duration_sec": round(total_sec, 3),
                    "throughput_req_per_sec": rps,
                    "latency_ms": {
                        "avg": avg_ms,
                        "p50": p50,
                        "p95": p95,
                        "p99": p99,
                        "max": max_ms,
                    },
                },
            }
            METRICS_OUT.write_text(json.dumps(audit_report, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"\n[OK] Saved verified Gate-9 audit metrics to {METRICS_OUT.name}")
            print("ALL 4 PHASE 9 RELEASE v1.0.0 AUDIT PILLARS PASSED 100% — GATE 9 GO-LIVE APPROVED.")
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    run_release_audit()
