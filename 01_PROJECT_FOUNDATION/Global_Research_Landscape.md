# Global Research Landscape & Competitive Gap Analysis (v1.0)
**Document ID:** `DOC-02` | **Phase:** Phase 0 (`T0.2`) | **Status:** Baseline Audit

---

## 1. Purpose of the Landscape Audit

Before bulk data collection or engineering, existing scholarly databases, motif/tale-type indexes, digital libraries, and oral-heritage archives must be systematically evaluated to:
1. Avoid duplicating existing catalogs without clear academic differentiation.
2. Adopt authoritative external identifiers (`ATU`, `Stith Thompson`, `Berezkin–Duvakin`, `PeriodO`, `Wikidata`) as interoperability bridges.
3. Define the exact research gaps where **Global Atlas of Myths, Legends & Traditional Narratives** delivers unique scholarly value.

---

## 2. Audit of Existing Databases, Archives & Reference Resources

| # | Platform / Resource | Primary Scope & Strengths | Known Structural Limitations | Role in Our Architecture |
| :---: | :--- | :--- | :--- | :--- |
| **1** | **The Folklore Database** *(Key Benchmark)* | Reports ~286,878 unique narratives; semantic/content search; distribution mapping; integrates ATU, Thompson, and Berezkin–Duvakin. | Self-reported coverage figures should not be mistaken for global completeness; less transparent on multi-tier variantology, sacred belief-status separation, lost/referenced texts, and explicit contradicting-evidence hypothesis modeling. | **Benchmark & Cross-Reference** — Not a replacement; informs our strict focus on documentary transparency, multi-genre unity, and variantology. |
| **2** | **Berezkin–Duvakin Analytical Catalogue** | Extensive global catalog of mythological/folklore motifs with strong emphasis on geographic distribution and deep-time migration hypotheses. | Specialized motif-distribution focus rather than a full multi-genre narrative/text/character/event relational archive with complete manuscripts and translations. | **External Motif Standard (`BEREZKIN`)** — Mapped in `external_classification_refs`. |
| **3** | **UNESCO Intangible Cultural Heritage (ICH)** | Living oral traditions, epics, rituals, songs, intergenerational transmission, and community heritage documentation. | Heritage-element level rather than fine-grained story-variant, event-sequence, character, and motif-level relational indexing. | **Tier-3 Authoritative Oral Heritage Source** in `Global Source Registry`. |
| **4** | **UNESCO Memory of the World (MoW)** | High-authority registry of endangered documentary heritage, ancient manuscripts, inscriptions, and historic archives. | Metadata registry of documentary collections rather than narrative-level decomposition. | **Tier-1 Primary Document Discovery Registry**. |
| **5** | **World Oral Literature Project (WOLP)** | Fieldwork audio/video recordings of endangered oral traditions in direct collaboration with local communities and anthropologists. | Focused on specific endangered collections rather than global cross-genre synthesis. | **Tier-3 Model & Partner Reference** for oral metadata, collector attribution, and community consent. |
| **6** | **Harvard Folklore & Mythology Guides & Univ. of Washington Index Guides** | Authoritative academic bibliographies on classification indexes (ATU, Thompson) and crucial warnings about regional/Eurocentric limitations. | Reference guides rather than queryable databases; highlights the necessity of incorporating **regional tale-type and motif indexes**. | **Methodological Backbone** for Taxonomy v1.0 and Research Protocol v1.0. |
| **7** | **Regional Folklore Databases** *(Dutch, Flemish, Georgian, Danish, Icelandic Sagnagrunnur)* | High-precision local variant recording with collector identity, performance date, geographic locus, and regional language preservation. | Siloed by language/country; heterogeneous schemas and identifier conventions. | **Regional Source Registries & Variantology Exemplars** (integrated via `Regional Indexes`). |
| **8** | **Internet Archive & HathiTrust Digital Library** | Massive repositories of digitized historical folklore collections, 19th/20th-century editions, academic monographs, and older translations. | OCR quality varies; historical collections frequently contain colonial biases and complex multi-layer copyright status. | **Tier-4 & Tier-5 Digital Text Repositories** (always audited for bias & copyright). |
| **9** | **Mythology Index** | Structured attempt to classify myths systematically, highlighting the lack of a unified global mythological taxonomy. | Narrower scope than an integrated archive spanning sacred narratives, folktales, epics, oral traditions, and historical legends. | **Reference Input** for custom Myth sub-genre taxonomy. |

---

## 3. Evaluation of Academic Classification Standards

| Standard | Core Analytical Function | Structural Limitation | Project Integration Strategy |
| :--- | :--- | :--- | :--- |
| **Aarne–Thompson–Uther (ATU)** | International Tale-Type classification of folktales (e.g., `ATU 510A`). | Designed primarily for European/Eurasian folktales; weak coverage of cosmogonic myths, indigenous sacred narratives, and epics. | Stored as optional external cross-reference (`system = 'ATU'`); never the sole master taxonomy. |
| **Stith Thompson Motif-Index** | Granular recurring motif indexing (`A`–`Z`, e.g., `A1010` Deluge, `H36.1` Slipper test). | Historical geographic bias toward European and selected Asian traditions. | Mapped alongside custom universal `Motif` entities (`system = 'THOMPSON'`). |
| **Berezkin–Duvakin** | Global mythological motif distribution across Eurasia, Americas, Africa, Oceania. | Specialized analytical motif clusters, not full narrative/event schemas. | Mapped via external ID (`system = 'BEREZKIN'`). |
| **Vladimir Propp (31 Functions)** | Sequential morphological structure of hero/wonder tales and character spheres. | Best suited to Russian/Eurasian fairy tales; does not generalize cleanly to all cosmogonies or trickster cycles. | Custom 20-event taxonomy (`EVT-01`..`EVT-20`) + optional `propp_function_code` (`P01`–`P31`) per event. |
| **Claude Lévi-Strauss** | Structural binary oppositions (e.g., Chaos/Order, Nature/Culture, Life/Death) and mythemes. | Analytical framework rather than a standalone database indexing standard. | Captured via structured `structural_oppositions` and `mytheme` annotations on variants/families. |
| **Regional Indexes** *(Ikeda/Japanese, Ting/Chinese, El-Shamy/Arab, Jason/Near East, Clarke/West African, etc.)* | Culturally faithful regional tale types and motifs missed by Eurocentric catalogs. | Diverse coding schemes and non-uniform numbering. | Supported natively via extensible `external_classification_systems` table (`system = 'REGIONAL'`). |
| **PeriodO & Wikidata** | Standardized historical period definitions and linked-data authority URIs. | PeriodO lacks some hyper-local indigenous chronologies. | Linked directly via `periodo_uri` / `wikidata_qid` + native local calendar fields. |

---

## 4. Strategic Differentiation Matrix (Our 10 Core Value Pillars)

Because *The Folklore Database* already provides large-scale semantic search and distribution maps, our project's core academic advantage is built on **rigor, documentary unity, ethical transparency, and variantology**:

1. **Unified Multi-Genre Coverage:** Seamlessly connects Myths, Epics, Sacred Narratives, Folktales, Legends, Fables, Ritual/Oral Poetry, Historical Narratives, and Contemporary Legends in one relational graph.
2. **Border-Independent Cultural Identity:** 3-level geographic/civilizational/community hierarchy (`12 Regions` → `Historical Civilizations / Cultural Areas` → `Communities / Languages / Scripts`).
3. **Strict 3-Tier Variantology:** Separates `Narrative Family` → `Story Variant` → `Source Record`, preserving exact 6-axis divergences without declaring any community's version "correct" or "wrong."
4. **Sacred & Belief-Status Integrity:** Independent religious layer documenting each community's own belief stance separately from comparative folklore labels.
5. **6-Layer Temporal Precision:** Strictly separates *Estimated Origin* from *Earliest Written Attestation*, *Earliest Oral Documentation*, *Manuscript Date*, and *Publication Date*, with explicit date ranges and confidence.
6. **Missing & Lost Narrative Tracking:** 6 explicit textual completeness states (`Complete`, `Partial`, `Summary Only`, `Referenced`, `Lost Narrative`, `Reconstructed`), forbidding reconstructions from masquerading as primary texts.
7. **Evidence-Weighted Hypotheses with Dissent:** Every cross-cultural link stores **both Supporting and Contradicting Evidence** and distinguishes Shared Ancestry, Cultural Transmission, Adaptation, and Independent Emergence.
8. **Four Independent Confidence Dimensions:** Source, Cultural Attribution, Chronological, and Relationship confidence scored independently alongside Evidence Grades `A`–`U`.
9. **Indigenous & Oral Heritage Ethics:** Native support for audio/video oral fieldwork, collector metadata, multi-layer copyright, `Community Consent`, `Restricted Access`, and `Removal/Review Requests`.
10. **Transparent Coverage & Gap Dashboard:** Actively prevents Greece/Rome/Egypt/Mesopotamia over-representation by exposing 9 live coverage KPIs and a 9-question community audit checklist across all 12 regions.
