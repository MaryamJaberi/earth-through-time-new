"""
Official Open Data v1.0.0 Public Export Generator (Phase 9 Release).
Exports strictly through AtlasDomainEngine using role='PUBLIC_READER' so that
RBAC Restricted-Access & Community Sovereignty redaction (Principle #8) is guaranteed.

Outputs into 09_ATLAS_OUTPUTS/open_data_v1.0/:
  - global_narrative_atlas_v1.0_public.json
  - global_narrative_atlas_v1.0_public.jsonld
  - global_narrative_atlas_v1.0_public.csv
  - global_coverage_report_v1.0.json
  - MANIFEST.json (SHA-256 checksums, counts & public redaction verification)
"""

import hashlib
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "07_TECHNICAL_SYSTEM" / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.engine import AtlasDomainEngine

OUT_DIR = REPO_ROOT / "09_ATLAS_OUTPUTS" / "open_data_v1.0"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def generate_package():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmpdir:
        engine = AtlasDomainEngine(db_path=Path(tmpdir) / "export_v1.db")

        _, json_str = engine.export_data("json", role="PUBLIC_READER")
        _, jsonld_str = engine.export_data("jsonld", role="PUBLIC_READER")
        _, csv_str = engine.export_data("csv", role="PUBLIC_READER")
        coverage = engine.coverage_dashboard()

        # Hard safety check before writing public Open Data artifacts
        restricted_marker = "Original / Restricted Primary Text Slot for Ungud"
        assert restricted_marker not in json_str, "FATAL: Restricted text leaked into JSON export!"
        assert restricted_marker not in jsonld_str, "FATAL: Restricted text leaked into JSON-LD export!"
        assert restricted_marker not in csv_str, "FATAL: Restricted text leaked into CSV export!"

        files = {
            "global_narrative_atlas_v1.0_public.json": json_str,
            "global_narrative_atlas_v1.0_public.jsonld": jsonld_str,
            "global_narrative_atlas_v1.0_public.csv": csv_str,
            "global_coverage_report_v1.0.json": json.dumps(coverage, indent=2, ensure_ascii=False),
        }

        manifest_files = []
        for fname, content in files.items():
            fpath = OUT_DIR / fname
            fpath.write_text(content, encoding="utf-8")
            manifest_files.append({
                "filename": fname,
                "bytes": fpath.stat().st_size,
                "sha256": sha256_file(fpath),
            })

        parsed_json = json.loads(json_str)
        manifest = {
            "package_name": "Global Atlas of Myths, Legends & Traditional Narratives — Open Data Release v1.0.0",
            "release_version": "1.0.0",
            "taxonomy_version": "1.1.0",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "export_role": "PUBLIC_READER",
            "restricted_access_redaction_verified": True,
            "license": {
                "metadata_and_taxonomy": "CC BY-SA 4.0",
                "software_and_schema": "Apache 2.0",
                "indigenous_and_community_heritage": "Traditional Knowledge (TK) Labels & Community Consent Policy (Restricted records exported as metadata-only)",
            },
            "record_counts": {
                "published_variants": parsed_json["count"],
                "regions_covered": len(coverage["regional_matrix"]),
                "kpis": coverage["kpis"],
            },
            "files": manifest_files,
        }
        (OUT_DIR / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

        print(f"[PASS] Generated official Open Data v1.0.0 package in {OUT_DIR}:")
        for f in manifest_files:
            print(f"       - {f['filename']} ({f['bytes']:,} bytes, sha256={f['sha256'][:12]}...)")
        print(f"       - MANIFEST.json (verified PUBLIC_READER redaction; {parsed_json['count']} public variants)")


if __name__ == "__main__":
    generate_package()
