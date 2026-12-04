"""
Production FastAPI Application (Release v1.0.0)
Run with: uvicorn app.main:app --reload --port 8000
OpenAPI Docs available at: http://localhost:8000/docs
"""

from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, Header, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .core.engine import AtlasDomainEngine
from .core.governance import GovernanceError

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
engine = AtlasDomainEngine()

app = FastAPI(
    title="Global Atlas of Myths, Legends & Traditional Narratives API",
    version="1.0.0",
    description=(
        "Academically rigorous, multilingual REST API enforcing the 10 Non-Negotiable "
        "Research Governance Principles, 9-state workflow, RBAC Restricted-Access protection, "
        "multi-dimensional & semantic search, comparative engine, knowledge graph, and JSON-LD export."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SourceCitationIn(BaseModel):
    source_code: str
    page_folio_section: str


class VariantDraftIn(BaseModel):
    family_code: str = Field(..., examples=["NAR-000002"])
    title_en: str
    local_title: Optional[str] = None
    community_code: Optional[str] = None
    region_code: Optional[str] = None
    religion_code: Optional[str] = None
    belief_code: Optional[str] = "BEL-08"
    text_completeness: str = "SUMMARY_ONLY"
    documentation_status_note: Optional[str] = None
    summary_en: str
    original_full_text: Optional[str] = None
    evidence_grade: str = "U"
    source_confidence: str = "UNCERTAIN"
    cultural_confidence: str = "UNCERTAIN"
    chronological_confidence: str = "UNCERTAIN"
    access_level: str = "PUBLIC"
    community_consent: str = "NOT_APPLICABLE"
    sacred_sensitive_flag: bool = False
    ai_assisted: bool = True
    sources: List[SourceCitationIn] = []
    genres: List[str] = ["GEN-01"]
    motifs: List[str] = []


class StatusTransitionIn(BaseModel):
    new_status: str
    reason: str = ""
    verified_by: Optional[str] = None


class AccessReviewRequestIn(BaseModel):
    target_variant_code: str
    requester_name: str
    community_affiliation: Optional[str] = None
    request_type: str = Field(..., examples=["RESTRICT_ACCESS", "ADD_WARNING", "CORRECT_METADATA", "WITHDRAW_RECORD"])
    request_details: str


class HypothesisIn(BaseModel):
    source_variant: str
    target_variant: str
    rel_type: str
    origin_model: str = "UNDETERMINED"
    statement: str
    supporting_evidence: str
    contradicting_evidence: Optional[str] = None
    confidence: str = "UNCERTAIN"
    similarity_only: bool = False


class DivergenceIn(BaseModel):
    variant_a: str
    variant_b: str
    axis: str
    summary_en: str
    a_detail: str
    b_detail: str


def _handle(fn):
    try:
        return fn()
    except GovernanceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)


@app.get("/", include_in_schema=False)
def serve_mvp_ui():
    idx = STATIC_DIR / "index.html"
    if idx.exists():
        return FileResponse(str(idx))
    return {"message": "Global Narrative Atlas API v1.0.0", "docs": "/docs"}


@app.get("/api/v1/health")
def health():
    return engine.health()


@app.get("/api/v1/taxonomy")
def get_taxonomy():
    return engine.taxonomy


@app.get("/api/v1/families")
def list_families():
    return {"items": engine.list_families()}


@app.get("/api/v1/variants")
def search_variants(
    family: Optional[str] = None,
    region: Optional[str] = None,
    community: Optional[str] = None,
    religion: Optional[str] = None,
    motif: Optional[str] = None,
    theme: Optional[str] = None,
    genre: Optional[str] = None,
    completeness: Optional[str] = None,
    evidence_grade: Optional[str] = None,
    status: Optional[str] = None,
    written_from: Optional[int] = None,
    written_to: Optional[int] = None,
    q: Optional[str] = None,
    x_atlas_role: str = Header(default="PUBLIC_READER"),
):
    params = {
        "family": family, "region": region, "community": community, "religion": religion,
        "motif": motif, "theme": theme, "genre": genre, "completeness": completeness,
        "evidence_grade": evidence_grade, "status": status,
        "written_from": written_from, "written_to": written_to, "q": q,
    }
    return _handle(lambda: engine.search_variants(params, x_atlas_role))


@app.get("/api/v1/variants/{code}")
def get_variant(code: str, x_atlas_role: str = Header(default="PUBLIC_READER")):
    return _handle(lambda: engine.get_variant(code, x_atlas_role))


@app.post("/api/v1/variants/draft", status_code=201)
def create_variant_draft(
    payload: VariantDraftIn,
    x_atlas_role: str = Header(default="PUBLIC_READER"),
    x_atlas_user: str = Header(default="anonymous"),
):
    return _handle(lambda: engine.create_variant_draft(payload.model_dump(), x_atlas_role, x_atlas_user))


@app.patch("/api/v1/variants/{code}/status")
def transition_status(
    code: str,
    payload: StatusTransitionIn,
    x_atlas_role: str = Header(default="PUBLIC_READER"),
    x_atlas_user: str = Header(default="anonymous"),
):
    return _handle(
        lambda: engine.transition_variant_status(
            code, payload.new_status, x_atlas_role, x_atlas_user, payload.reason, payload.verified_by
        )
    )


@app.get("/api/v1/search/semantic")
def semantic_search(
    q: str = Query(..., min_length=2),
    top_k: int = Query(default=8, ge=1, le=25),
    x_atlas_role: str = Header(default="PUBLIC_READER"),
):
    return _handle(lambda: engine.semantic_search(q, x_atlas_role, top_k))


@app.get("/api/v1/compare")
def compare_variants(
    codes: str = Query(..., description="Comma-separated variant codes e.g. VAR-000010,VAR-000011"),
    x_atlas_role: str = Header(default="PUBLIC_READER"),
):
    code_list = [c.strip() for c in codes.split(",") if c.strip()]
    return _handle(lambda: engine.compare_variants(code_list, x_atlas_role))


@app.get("/api/v1/graph")
def knowledge_graph(
    center: Optional[str] = None,
    include_characters: bool = False,
    x_atlas_role: str = Header(default="PUBLIC_READER"),
):
    return _handle(lambda: engine.knowledge_graph(center, x_atlas_role, include_characters=include_characters))


@app.get("/api/v1/encyclopedia/religions")
def encyclopedia_religions(x_atlas_role: str = Header(default="PUBLIC_READER")):
    return _handle(lambda: engine.encyclopedia_religions(x_atlas_role))


@app.get("/api/v1/encyclopedia/characters")
def encyclopedia_characters(
    category: Optional[str] = None,
    x_atlas_role: str = Header(default="PUBLIC_READER"),
):
    return _handle(lambda: engine.encyclopedia_characters(x_atlas_role, category))


@app.get("/api/v1/encyclopedia/motifs")
def encyclopedia_motifs(x_atlas_role: str = Header(default="PUBLIC_READER")):
    return _handle(lambda: engine.encyclopedia_motifs(x_atlas_role))


@app.get("/api/v1/encyclopedia/sources")
def encyclopedia_sources(
    tier: Optional[str] = None,
    region: Optional[str] = None,
    x_atlas_role: str = Header(default="PUBLIC_READER"),
):
    return _handle(lambda: engine.encyclopedia_sources(x_atlas_role, tier, region))


@app.get("/api/v1/timeline")
def dual_timeline(
    family: Optional[str] = None,
    region: Optional[str] = None,
    x_atlas_role: str = Header(default="PUBLIC_READER"),
):
    return _handle(lambda: engine.dual_timeline(x_atlas_role, family, region))


@app.get("/api/v1/workflow/queue")
def workflow_queue(x_atlas_role: str = Header(default="PUBLIC_READER")):
    return _handle(lambda: engine.workflow_queue(x_atlas_role))


@app.post("/api/v1/hypotheses", status_code=201)
def create_hypothesis(
    payload: HypothesisIn,
    x_atlas_role: str = Header(default="PUBLIC_READER"),
    x_atlas_user: str = Header(default="anonymous"),
):
    return _handle(lambda: engine.create_hypothesis(payload.model_dump(), x_atlas_role, x_atlas_user))


@app.post("/api/v1/divergences", status_code=201)
def create_divergence(
    payload: DivergenceIn,
    x_atlas_role: str = Header(default="PUBLIC_READER"),
    x_atlas_user: str = Header(default="anonymous"),
):
    return _handle(lambda: engine.create_divergence(payload.model_dump(), x_atlas_role, x_atlas_user))


@app.get("/static/{filename}", include_in_schema=False)
def serve_static_asset(filename: str):
    target = (STATIC_DIR / filename).resolve()
    if not str(target).startswith(str(STATIC_DIR.resolve())) or not target.exists():
        raise HTTPException(status_code=404, detail="Static asset not found")
    return FileResponse(str(target))


@app.get("/api/v1/map/geojson")
def map_geojson(x_atlas_role: str = Header(default="PUBLIC_READER")):
    return _handle(lambda: engine.map_geojson(x_atlas_role))


@app.get("/api/v1/coverage")
def coverage_dashboard():
    return engine.coverage_dashboard()


@app.get("/api/v1/catalog/{kind}")
def list_reference(kind: str):
    return _handle(lambda: {"kind": kind, "items": engine.list_reference(kind)})


@app.post("/api/v1/access-requests", status_code=201)
def submit_access_request(payload: AccessReviewRequestIn):
    return _handle(lambda: engine.submit_access_review_request(payload.model_dump()))


@app.get("/api/v1/export/{fmt}")
def export_data(fmt: str, x_atlas_role: str = Header(default="PUBLIC_READER")):
    mime, body = _handle(lambda: engine.export_data(fmt, x_atlas_role))
    return Response(content=body, media_type=mime)
