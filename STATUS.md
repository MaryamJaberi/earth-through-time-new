# Project Status — Global Narrative Atlas (`global-narrative-atlas`)

## What It Is
Global Atlas of Myths, Legends & Traditional Narratives (`v1.0.0`, Gate 9 Verified) — an academically grounded, multilingual, anti-bias database, knowledge graph, and interactive atlas of humanity's traditional stories, beliefs, characters, motifs, and comparative hypotheses.

## What Works Now
- All 9 phases (Phases 0–9) complete and Gate 9 GO-LIVE verified (see `RELEASE_NOTES_v1.0.md` and `08_QUALITY_AND_GOVERNANCE/Release_v1.0_Governance_and_Security_Audit.md`).
- Frozen Taxonomy v1.1 (`02_TAXONOMY/`) and 44-table PostgreSQL 16 + PostGIS + `pgvector` schema (`03_DATABASE/`) with 405 documented fields and migrations.
- Balanced Wave-1 corpus (`06_PILOT_DATASET/`): 76 verified story variants across 6 narrative families, 12 global regions (5–11 per region), 55 cultural communities, 55 ISO 639-3 languages, 61 authoritative sources (`05_SOURCE_REGISTRY/`), 44 characters/deities, 18 cross-indexed motifs, and 11 hypotheses (100% with contradicting evidence).
- All 8 technical subsystems (`07_TECHNICAL_SYSTEM/`): faceted + semantic search, offline SVG world map, religion & character encyclopedias, motif index, source library, comparative explorer, force-directed canvas graph, dual historical timeline, 7-role RBAC + community sovereignty desk, and AI anti-hallucination quarantine gate.
- Load-tested at 167.5 req/s (120 concurrent requests, 0 errors, p95 = 158.66 ms).
- Docker Compose setup (`docker-compose.yml`) and `.env.example`.

## What Is Half-Done
- Not yet hosted on a public production domain (ready for deployment via Docker Compose / PostgreSQL).
- Future expansion waves beyond the 76-variant Wave-1 corpus.
- Potential alignment/consolidation with `global-myth-atlas` and `iran-earth-myth-atlas` to be decided.

## Known Bugs / Security Notes
- No hardcoded secrets or `.env` files found (only `.env.example`).
- 7/7 penetration surfaces audited with zero restricted-access leaks (Gate 9 report).

## Tech Stack
- Python 3, SQLite (WAL) / PostgreSQL 16 + PostGIS + `pgvector`, Docker Compose
- HTML5 `<canvas>` / SVG interactive frontend, JSON Schema validation

## Where Data / Images Live
- Taxonomy: `02_TAXONOMY/`
- Database schemas & migrations: `03_DATABASE/`
- Source registry: `05_SOURCE_REGISTRY/`
- Datasets & SQL seeds: `06_PILOT_DATASET/`
- App code & assets: `07_TECHNICAL_SYSTEM/`, `09_ATLAS_OUTPUTS/`
- Foundation & governance docs: `01_PROJECT_FOUNDATION/`, `04_RESEARCH_PROTOCOL/`, `08_QUALITY_AND_GOVERNANCE/`

## Live Link
- None yet (local / Docker Compose deployment ready)
