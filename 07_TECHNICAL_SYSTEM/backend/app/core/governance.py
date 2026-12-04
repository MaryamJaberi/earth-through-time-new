"""
RBAC, 9-State Workflow State Machine, Restricted-Access Redaction,
and 10 Non-Negotiable Governance Enforcement (DOC-06).
"""

from typing import Any, Dict, Set

VALID_ROLES: Set[str] = {
    "PUBLIC_READER",
    "REGISTERED_RESEARCHER",
    "CURATOR",
    "METADATA_EDITOR",
    "SCHOLARLY_REVIEWER",
    "COMMUNITY_REPRESENTATIVE",
    "GOVERNANCE_ADMIN",
}

ELEVATED_ROLES: Set[str] = {
    "CURATOR",
    "METADATA_EDITOR",
    "SCHOLARLY_REVIEWER",
    "COMMUNITY_REPRESENTATIVE",
    "GOVERNANCE_ADMIN",
}

REVIEW_ROLES: Set[str] = {
    "METADATA_EDITOR",
    "SCHOLARLY_REVIEWER",
    "COMMUNITY_REPRESENTATIVE",
    "GOVERNANCE_ADMIN",
}

PUBLISH_ROLES: Set[str] = {
    "SCHOLARLY_REVIEWER",
    "GOVERNANCE_ADMIN",
}

WORKFLOW_STATES = [
    "DRAFT",
    "EXTRACTED",
    "SOURCE_VERIFIED",
    "METADATA_REVIEWED",
    "SCHOLARLY_REVIEWED",
    "PUBLISHED",
    "DISPUTED",
    "SUPERSEDED",
    "WITHDRAWN",
]

ALLOWED_TRANSITIONS = {
    "DRAFT": {"EXTRACTED", "WITHDRAWN"},
    "EXTRACTED": {"SOURCE_VERIFIED", "DRAFT", "WITHDRAWN"},
    "SOURCE_VERIFIED": {"METADATA_REVIEWED", "EXTRACTED", "DISPUTED", "WITHDRAWN"},
    "METADATA_REVIEWED": {"SCHOLARLY_REVIEWED", "SOURCE_VERIFIED", "DISPUTED", "WITHDRAWN"},
    "SCHOLARLY_REVIEWED": {"PUBLISHED", "METADATA_REVIEWED", "DISPUTED", "WITHDRAWN"},
    "PUBLISHED": {"DISPUTED", "SUPERSEDED", "WITHDRAWN"},
    "DISPUTED": {"METADATA_REVIEWED", "SCHOLARLY_REVIEWED", "PUBLISHED", "WITHDRAWN"},
    "SUPERSEDED": {"WITHDRAWN"},
    "WITHDRAWN": {"DRAFT"},
}


class GovernanceError(Exception):
    def __init__(self, message: str, status_code: int = 403):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def normalize_role(role: str | None) -> str:
    if not role:
        return "PUBLIC_READER"
    r = role.strip().upper()
    return r if r in VALID_ROLES else "PUBLIC_READER"


def can_view_variant(variant: Dict[str, Any], role: str) -> bool:
    """PUBLIC_READER and REGISTERED_RESEARCHER only see PUBLISHED/DISPUTED non-embargoed records."""
    status = variant.get("research_status", "DRAFT")
    access = variant.get("access_level", "PUBLIC")

    if role in ELEVATED_ROLES:
        return True
    if status not in ("PUBLISHED", "DISPUTED"):
        return False
    if access in ("COMMUNITY_ONLY", "EMBARGOED"):
        return False
    if access == "REGISTERED_SCHOLARS" and role == "PUBLIC_READER":
        return False
    return True


def serialize_variant_for_role(variant: Dict[str, Any], role: str) -> Dict[str, Any]:
    """
    Hard API-layer serialization filter enforcing:
      - Cultural Rights & Restricted Access (never leak restricted full texts to public!)
      - Principle #2: Explicit warning banner for RECONSTRUCTED texts
      - Principle #5 & 9: Sacred/sensitive cultural notices & attribution requirements
    """
    out = dict(variant)
    access = out.get("access_level", "PUBLIC")
    is_restricted = access != "PUBLIC" and role not in ELEVATED_ROLES

    if is_restricted:
        # Strip full text and private details at serialization boundary
        out["original_full_text"] = None
        out["redacted_for_access_policy"] = True
        out["access_notice"] = (
            "Full text and ceremonial/oral media are restricted under community custodianship "
            f"policy ({access}). Metadata summary shown for scholarly transparency."
        )
    else:
        out["redacted_for_access_policy"] = False

    # Mandatory Principle #2 banner for scholar reconstructions
    if out.get("text_completeness") == "RECONSTRUCTED":
        out["reconstruction_banner"] = (
            "SCHOLARLY RECONSTRUCTION: This entry is synthesized comparatively from indirect witnesses "
            "and must NOT be treated as an extant primary text."
        )

    # Mandatory Principle #5/9 sacred/cultural notice
    if out.get("sacred_sensitive_flag"):
        out["cultural_notice"] = out.get("cultural_warning_note") or (
            "Sacred / Culturally Sensitive Tradition: Held with reverence by its living heritage community. "
            "Respect belief status and community attribution guidelines."
        )

    return out


def validate_status_transition(
    variant: Dict[str, Any],
    new_status: str,
    role: str,
    verified_by: str | None,
    source_count: int,
) -> None:
    new_status = new_status.strip().upper()
    if new_status not in WORKFLOW_STATES:
        raise GovernanceError(f"Invalid workflow status '{new_status}'.", status_code=400)

    old_status = variant.get("research_status", "DRAFT")
    if new_status != old_status and new_status not in ALLOWED_TRANSITIONS.get(old_status, set()):
        raise GovernanceError(
            f"Disallowed workflow transition: {old_status} -> {new_status}.",
            status_code=400,
        )

    if role not in ELEVATED_ROLES:
        raise GovernanceError(f"Role '{role}' cannot modify workflow state.", status_code=403)

    if new_status in ("SOURCE_VERIFIED", "METADATA_REVIEWED") and role not in REVIEW_ROLES and role != "CURATOR":
        raise GovernanceError(f"Role '{role}' lacks permission for '{new_status}'.", status_code=403)

    if new_status in ("SCHOLARLY_REVIEWED", "PUBLISHED") and role not in PUBLISH_ROLES:
        raise GovernanceError(
            f"Role '{role}' cannot promote records to '{new_status}'. Requires SCHOLARLY_REVIEWER or GOVERNANCE_ADMIN.",
            status_code=403,
        )

    if new_status == "PUBLISHED":
        # AI Anti-Hallucination Gate
        effective_verifier = verified_by or variant.get("verified_by")
        if variant.get("ai_assisted") and (not effective_verifier or not str(effective_verifier).strip()):
            raise GovernanceError(
                "Governance Violation (AI Anti-Hallucination Gate): AI-assisted record cannot be PUBLISHED without human verified_by.",
                status_code=422,
            )
        # Non-Negotiable Principle #1
        doc_note = variant.get("documentation_status_note")
        if source_count == 0 and (not doc_note or not str(doc_note).strip()):
            raise GovernanceError(
                "Governance Violation (Principle #1): Cannot PUBLISH without a linked Source or explicit documentation_status_note.",
                status_code=422,
            )
