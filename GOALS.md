# Goals — Earth Through Time / Chrono Atlas + Tabar wiki

> **DRAFT — proposed by Claude on 2026-12-04. Not approved by Maryam. Nothing here is a commitment until she approves it.**

## Proposed goal

Make Earth Through Time a trustworthy, sourced teaching atlas: every one of its timeline stops shows what Earth, life and people looked like at that moment, says where each claim comes from and how certain it is, and labels every future view as a projection — with Tabar growing alongside it, in small reviewed versions, as the Persian, «فرگشت»-based wiki of human origins that tells the story of peoples, not races.

## Target user

A curious Persian- or English-speaking learner — a student, teacher or podcast listener (for example, of «خداحافظ آفریقا») — who wants to see deep time on one map and follow a human-origins question to its sources, on a phone as easily as on a laptop.

## What "done" means

For this goal (not for the project forever), "done" would mean:
- Every timeline stop has a named source and an uncertainty note, and its date has been checked against a stated reference (the ICS chart for geologic time).
- Future stops (+10, +100, +1,000 years) are labelled as projections/assumptions everywhere they appear, in both languages.
- The staged prototype data in `data/atlas/` is either wired into the live site with its sources shown, or explicitly set aside.
- Tabar's open gaps are tracked on its gaps page, and each released version was reviewed by Maryam before the next.
- The atlas and Tabar both work at 390 px phone width.

## Success criteria

| # | Metric | Target | How measured | Baseline (2026-12-04) |
|---|---|---|---|---|
| 1 | Timeline stops whose date is checked against the International Chronostratigraphic Chart (or another named reference for human/historical stops) | 32 / 32 | A checklist per stop recorded in `STATUS.md`, with the reference cited | 0 / 32 checked (STATUS.md, Known Bugs); 32 / 32 already carry a `sources` and an `uncertainty` field |
| 2 | Tabar articles with a full body (not a short stub) and at least one cited source | ≥ 95% of articles | Load `tabar/data/wiki*.js` and count articles with body ≥ 300 characters and a source link | 115 / 124 have a full body (9 short); source coverage not yet counted |
| 3 | Open Tabar gaps | Down from today's level, with each closed gap linked to the article or file that closed it | Count `gaps` items on articles plus `WIKI.extraGaps` | 72 article gaps + 9 site-wide gaps |
| 4 | Mobile usability | Zero blocking issues at 390 px on `index.html` and `tabar/index.html` | The external user-path tests in the portfolio repo (`tests/`) plus a manual check | 1 known issue: era buttons hard to reach at 390 px (last run 18 Nov 2026) |
| 5 | Staged prototype data decided | 2 / 2 files in `data/atlas/` either shown on the live site with sources, or marked "not used" | Inspect which pages load the files | 0 / 2 (both staged, unused) |

## Questions for Maryam

1. **Does Tabar stay inside this project, or should it become its own project with its own repository and goals?** Today it is the faster-growing half (124 articles, its own tools and data), and the answer changes what "done" means for the atlas.
2. **Which language is the site's primary content language?** The brief says site content is in US English, but the live site defaults to Persian (`lang.js`) and Tabar is Persian-only. The answer decides whether the success criteria require full parity between the two languages.
3. **Should the myth atlases now on the `import/*` branches become part of this project's goal at all**, or stay separate projects? (The merge itself is handled in the MERGE_PROPOSALS document; this only asks whether myths belong in this goal.)

## Based on

- [docs/project-brief.fa.md](docs/project-brief.fa.md) — goal, firm decisions («فرگشت», "peoples, not races", persistent IDs, "absence of data ≠ absence of people", every piece of content published with its source), next step.
- [AGENTS.md](AGENTS.md) — no React conversion, no build step, future always labelled as projection/assumption.
- [STATUS.md](STATUS.md) — all baselines above (counts taken on 2026-12-04).
- [README.md](README.md) — "Honest limits" and the 18 Nov 2026 test notes.
- [prototype/README.md](prototype/README.md) — what the staged data is, and the unsupported "28 periods / 98 events" claim.
