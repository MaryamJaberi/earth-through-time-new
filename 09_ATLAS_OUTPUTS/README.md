# Atlas Outputs & Open Data Releases (Folder 09)

**Release Status:** ✅ **Release `v1.0.0` Published (Gate 9 Verified)**

This directory contains reproducible public Open Data exports and output specifications for the **Global Atlas of Myths, Legends & Traditional Narratives**.

## 1. Official Open Data `v1.0.0` Public Package (`open_data_v1.0/`)

Generated automatically via [`generate_open_data_v1.py`](./generate_open_data_v1.py) strictly under the `PUBLIC_READER` RBAC role (guaranteeing zero leakage of restricted primary texts under Principle #8):

| File | Format | Contents |
| :--- | :---: | :--- |
| [`open_data_v1.0/global_narrative_atlas_v1.0_public.json`](./open_data_v1.0/global_narrative_atlas_v1.0_public.json) | JSON | Full structured dump of 76 balanced published variants across 12 regions (with RBAC redaction on restricted records) |
| [`open_data_v1.0/global_narrative_atlas_v1.0_public.jsonld`](./open_data_v1.0/global_narrative_atlas_v1.0_public.jsonld) | JSON-LD | Linked-Open-Data graph (`schema.org` + `gna` v1.1 ontology + Thompson/Berezkin/ATU motif URIs) |
| [`open_data_v1.0/global_narrative_atlas_v1.0_public.csv`](./open_data_v1.0/global_narrative_atlas_v1.0_public.csv) | CSV | Flat tabular export for R/Python/Excel comparative folklore analysis |
| [`open_data_v1.0/global_coverage_report_v1.0.json`](./open_data_v1.0/global_coverage_report_v1.0.json) | JSON | Live 9 Global Coverage KPIs & 12-region anti-bias distribution matrix |
| [`open_data_v1.0/MANIFEST.json`](./open_data_v1.0/MANIFEST.json) | JSON | Package metadata, dual licensing (`CC BY-SA 4.0` + `Apache 2.0` + TK Labels), and SHA-256 checksums |

## 2. Regenerating Public Open Data Snapshots

```bash
python 09_ATLAS_OUTPUTS/generate_open_data_v1.py
```

## 3. Phase 10 Planned Output Extensions
- **`interactive_maps/`** — Vector tile styles and historical cultural-boundary GeoJSON overlays for scale-out MapLibre deployments.
- **`knowledge_graphs/`** — Periodic GraphML/Cypher exports for Neo4j graph analytics above 50,000 narratives.
- **`comparative_reports/`** — Quarterly Wave-2+ comparative regional research digests.
