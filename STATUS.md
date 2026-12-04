# Project Status — Iran-Zamin & Earth Myth Atlas (`iran-earth-myth-atlas`)

## What It Is
Unified interactive Persian atlas combining Earth Through Time (`earth-through-time` / Chrono Atlas), Tabar & Genetics wiki, Daneshsara data layers, and the 14-table Global Myth Atlas — centered on the Iranian plateau (53°E) with a 12-station continuous timeline from Tethys/geological formation to modern Iran alongside contemporary world myths.

## What Works Now
- Local Python web server (`server.py`, runs on `http://127.0.0.1:8770`) serving the unified atlas, `/earth/`, and `/earth/tabar/`.
- Static site builder (`build_static.py`) generating the deployable bundle in `dist/` (which is published to `maryamjaberi.github.io/iran-myth-atlas/`).
- Integrated 14-table SQLite myth database (`db/`), Earth Through Time views (`earth/`), and Daneshsara reference layers (`daneshsara/`).

## What Is Half-Done
- Separate local workspace from `earth-through-time-new`, `global-myth-atlas`, and `global-narrative-atlas`; merging/consolidation strategy to be decided later.
- Static build currently synced manually into `maryamjaberi.github.io/iran-myth-atlas/` rather than via automated CI.

## Known Bugs / Security Notes
- No hardcoded secrets or `.env` files found. (Note: `daneshsara/` contains English URL slugs like `persona-mask-role-history-of-a-category` that can trigger naive `sk-` regex scanners — verified false positive.)

## Tech Stack
- Python 3 (`server.py`, `build_static.py`, SQLite)
- Static HTML5, CSS3, JavaScript, D3/SVG maps

## Where Data / Images Live
- Database & JSON data: `db/`, `daneshsara/`, `earth/`
- Frontend source: `public/`
- Built static output: `dist/`

## Live Link
- https://maryamjaberi.github.io/iran-myth-atlas/
