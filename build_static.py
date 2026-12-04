# -*- coding: utf-8 -*-
"""
Static Site Builder for GitHub Pages (maryamjaberi.github.io)
Exports the SQLite database + Iran Atlas JSON into dist/data/unified-data.json
and bundles public/ + earth/ into dist/ so the entire combined project runs
100% statically on GitHub Pages with zero backend required!
"""

import json
import shutil
from pathlib import Path
from server import fetch_unified_data

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"


def build_static():
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)

    # Copy frontend files and img/ directory
    for f in (ROOT / "public").iterdir():
        if f.is_file():
            shutil.copy2(f, DIST / f.name)
        elif f.is_dir():
            shutil.copytree(f, DIST / f.name)

    # Copy earth-through-time + tabar + daneshsara/tabar
    shutil.copytree(ROOT / "earth", DIST / "earth")
    if (ROOT / "daneshsara").exists():
        shutil.copytree(ROOT / "daneshsara", DIST / "daneshsara")

    # Export unified JSON snapshot from SQLite + atlasData.json
    data_dir = DIST / "data"
    data_dir.mkdir(exist_ok=True)
    unified = fetch_unified_data()
    out_json = data_dir / "unified-data.json"
    out_json.write_text(json.dumps(unified, ensure_ascii=False, indent=2), encoding="utf-8")

    # Add .nojekyll for GitHub Pages
    (DIST / ".nojekyll").write_text("", encoding="utf-8")

    print(f"Static GitHub Pages build ready at: {DIST}")
    print(f"Exported unified-data.json ({out_json.stat().st_size // 1024} KB) with KPIs: {unified['kpis']}")


if __name__ == "__main__":
    build_static()
