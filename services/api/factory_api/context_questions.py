from __future__ import annotations

from typing import Literal

from factory_events import ProtocolConnectionProfile
from process_sentinel.models import Detection, EvidenceItem, Recommendation
from pydantic import BaseModel, Field, model_validator

from factory_api.domain import DomainData

ContextQuestionConfidence = Literal["supported", "partial", "unsupported"]

ACTIVE_DETECTION_STATUSES = {
    "new",
    "investigating",
    "recommendation_created",
    "acknowledged",
}
PENDING_RECOMMENDATION_STATUSES = {"draft", "proposed", "needs_review"}
SEVERITY_RANK = {"high": 3, "medium": 2, "low": 1}
EXAMPLE_QUESTIONS = [
    "What is the current site and batch context?",
    "What is the most important finding right now?",
    "Why was the primary detection flagged?",
    "How many recommendations are pending review?",
    "What is the API and source health?",
]


class ContextQuestionRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)

    @model_validator(mode="after")
    def strip_and_validate_question(self) -> ContextQuestionRequest:
        stripped = self.question.strip()
        if not stripped:
            msg = "question must not be empty"
            raise ValueError(msg)
        self.question = stripped
        return self


class ContextQuestionSource(BaseModel):
    type: str = Field(min_length=1)
    id: str = Field(min_length=1)
    label: str = Field(min_length=1)
    href: str = Field(min_length=1)


class ContextQuestionResponse(BaseModel):
    question: str
    answer: str
    confidence: ContextQuestionConfidence
    sources: list[ContextQuestionSource]
    suggested_questions: list[str] = Field(default_factory=list)


class RuntimeContext(BaseModel):
    health: dict[str, str]
    connection_profiles: list[ProtocolConnectionProfile]
    domain: DomainData
    detections: list[Detection]
    evidence: list[EvidenceItem]
    recommendations: list[Recommendation]


def answer_context_question(
    request: ContextQuestionRequest,
    context: RuntimeContext,
) -> ContextQuestionResponse:
    question_key = request.question.lower()

    if _asks_about_health(question_key):
        return _answer_health(request.question, context)
    if _asks_why_detection_was_flagged(question_key):
        return _answer_detection_evidence(request.question, context)
    if _asks_about_recommendations(question_key):
        return _answer_recommendations(request.question, context)
    if _asks_about_detections(question_key):
        return _answer_detections(request.question, context)
    if _asks_about_current_context(question_key):
        return _answer_current_context(request.question, context, question_key)
    return _unsupported(request.question)


def _answer_current_context(
    question: str,
    context: RuntimeContext,
    question_key: str,
) -> ContextQuestionResponse:
    detection = _select_primary_detection(context.detections)
    batch = _select_current_batch(context.domain)
    asset = _select_current_asset(context.domain, detection)
    area = _select_current_area(context.domain, batch, asset)
    site = _select_current_site(context.domain, area, batch)
    work_order_id = detection.related_work_order_id if detection is not None else None

    answer = (
        f"Current context is {site.name if site else 'an unknown site'}, "
        f"{area.name if area else 'an unknown area'}, "
        f"{asset.name if asset else 'an unlinked asset'}, "
        f"batch {batch.batch_id if batch else 'unavailable'}, "
        f"work order {work_order_id or 'unavailable'}, and product "
        f"{batch.product_name if batch else 'unavailable'}."
    )
    confidence: ContextQuestionConfidence = "supported"
    if any(term in question_key for term in ("operator", "supervisor", "shift")):
        answer += (
            " Operator, supervisor, and shift assignment are not present in the "
            "current browser-safe context."
        )
        confidence = "partial"

    sources: list[ContextQuestionSource] = []
    if site is not None:
        sources.append(
            ContextQuestionSource(
                type="site",
                id=site.site_id,
                label=site.name,
                href="/",
            )
        )
    if area is not None:
        sources.append(
            ContextQuestionSource(
                type="area",
                id=area.area_id,
                label=area.name,
                href="/",
            )
        )
    if asset is not None:
        sources.append(
            ContextQuestionSource(
                type="asset",
                id=asset.equipment_id,
                label=asset.name,
                href="/tag-source-browser",
            )
        )
    if batch is not None:
        sources.append(
            ContextQuestionSource(
                type="batch",
                id=batch.batch_id,
                label=batch.batch_id,
                href="/",
            )
        )
    if work_order_id is not None and detection is not None:
        sources.append(
            ContextQuestionSource(
                type="work_order",
                id=work_order_id,
                label=work_order_id,
                href=f"/detections/{detection.detection_id}",
            )
        )
    return ContextQuestionResponse(
        question=question,
        answer=answer,
        confidence=confidence,
        sources=sources,
    )


def _answer_detections(question: str, context: RuntimeContext) -> ContextQuestionResponse:
    active_detections = _active_detections(context.detections)
    primary = _select_primary_detection(context.detections)
    if primary is None:
        return ContextQuestionResponse(
            question=question,
            answer="There are no active Process Sentinel detections in the current runtime state.",
            confidence="supported",
            sources=[
                ContextQuestionSource(
                    type="detection_list",
                    id="sentinel-detections",
                    label="Process Sentinel detections",
                    href="/detections",
                )
            ],
        )

    return ContextQuestionResponse(
        question=question,
        answer=(
            f"There are {len(active_detections)} active Process Sentinel detections. "
            f"The highest-priority finding is {primary.summary} "
            f"({primary.detection_id}) with {primary.severity} severity, "
            f"{primary.status} status, and {round(primary.confidence * 100)}% confidence."
        ),
        confidence="supported",
        sources=[_detection_source(primary)],
    )


def _answer_detection_evidence(question: str, context: RuntimeContext) -> ContextQuestionResponse:
    primary = _select_primary_detection(context.detections)
    if primary is None:
        return ContextQuestionResponse(
            question=question,
            answer=(
                "No primary detection is available, so there is no evidence "
                "summary to explain yet."
            ),
            confidence="partial",
            sources=[],
        )
    evidence_items = [
        item for item in context.evidence if item.detection_id == primary.detection_id
    ]
    if not evidence_items:
        return ContextQuestionResponse(
            question=question,
            answer=(
                f"{primary.summary} is the primary detection, but no evidence items are "
                "available in the current Sentinel state."
            ),
            confidence="partial",
            sources=[_detection_source(primary)],
        )

    evidence_summary = "; ".join(item.description for item in evidence_items[:3])
    return ContextQuestionResponse(
        question=question,
        answer=f"{primary.summary} was flagged because {evidence_summary}",
        confidence="supported",
        sources=[
            _detection_source(primary),
            *[
                ContextQuestionSource(
                    type="evidence",
                    id=item.evidence_id,
                    label=item.title,
                    href=f"/detections/{primary.detection_id}",
                )
                for item in evidence_items[:3]
            ],
        ],
    )


def _answer_recommendations(question: str, context: RuntimeContext) -> ContextQuestionResponse:
    pending = [
        recommendation
        for recommendation in context.recommendations
        if recommendation.status in PENDING_RECOMMENDATION_STATUSES
    ]
    if not pending:
        return ContextQuestionResponse(
            question=question,
            answer="There are no pending governed recommendations in the current runtime state.",
            confidence="supported",
            sources=[
                ContextQuestionSource(
                    type="recommendation_list",
                    id="recommendations",
                    label="Recommendation review",
                    href="/recommendations",
                )
            ],
        )

    statuses = ", ".join(
        f"{recommendation.recommendation_id}: {recommendation.status}"
        for recommendation in pending[:3]
    )
    return ContextQuestionResponse(
        question=question,
        answer=(
            f"There are {len(pending)} pending governed recommendations. Current "
            f"recommendation status: {statuses}."
        ),
        confidence="supported",
        sources=[
            ContextQuestionSource(
                type="recommendation",
                id=recommendation.recommendation_id,
                label=recommendation.recommended_action,
                href=f"/recommendations?detection_id={recommendation.detection_id}",
            )
            for recommendation in pending[:3]
        ],
    )


def _answer_health(question: str, context: RuntimeContext) -> ContextQuestionResponse:
    enabled_profiles = [
        profile for profile in context.connection_profiles if profile.enabled
    ]
    disabled_profiles = [
        profile for profile in context.connection_profiles if not profile.enabled
    ]
    health = context.health
    return ContextQuestionResponse(
        question=question,
        answer=(
            f"The API reports {health.get('status', 'unknown')} health, "
            f"{health.get('source_mode', 'unknown')} source mode, "
            f"{health.get('storage_backend', 'unknown')} storage, and "
            f"{health.get('connector_mode', 'unknown')} connector mode. "
            f"There are {len(enabled_profiles)} enabled and {len(disabled_profiles)} "
            "disabled connection profiles visible to the browser."
        ),
        confidence="supported",
        sources=[
            ContextQuestionSource(
                type="health",
                id="api-health",
                label="API health",
                href="/protocol-diagnostics",
            ),
            ContextQuestionSource(
                type="connection_profiles",
                id="connection-profiles",
                label="Connection profiles",
                href="/connections",
            ),
        ],
    )


def _unsupported(question: str) -> ContextQuestionResponse:
    return ContextQuestionResponse(
        question=question,
        answer=(
            "I can only answer deterministic questions about current factory context, "
            "Process Sentinel detections, evidence, recommendations, and browser-safe "
            "runtime health. Try one of the example questions below."
        ),
        confidence="unsupported",
        sources=[],
        suggested_questions=EXAMPLE_QUESTIONS,
    )


def _asks_about_current_context(question_key: str) -> bool:
    return any(
        term in question_key
        for term in (
            "site",
            "area",
            "line",
            "asset",
            "batch",
            "work order",
            "product",
            "context",
            "operator",
            "supervisor",
            "shift",
        )
    )


def _asks_about_detections(question_key: str) -> bool:
    return any(
        term in question_key
        for term in ("detection", "finding", "findings", "important", "priority", "count")
    )


def _asks_why_detection_was_flagged(question_key: str) -> bool:
    return any(term in question_key for term in ("why", "flagged", "evidence"))


def _asks_about_recommendations(question_key: str) -> bool:
    return any(
        term in question_key
        for term in ("recommendation", "recommendations", "pending", "status")
    )


def _asks_about_health(question_key: str) -> bool:
    return any(
        term in question_key
        for term in ("health", "api", "source", "connector", "connection", "profile", "storage")
    )


def _active_detections(detections: list[Detection]) -> list[Detection]:
    return [item for item in detections if item.status in ACTIVE_DETECTION_STATUSES]


def _select_primary_detection(detections: list[Detection]) -> Detection | None:
    active_detections = _active_detections(detections)
    if not active_detections:
        return None
    return sorted(
        active_detections,
        key=lambda item: (SEVERITY_RANK[item.severity], item.confidence),
        reverse=True,
    )[0]


def _select_current_batch(domain: DomainData):
    return next(
        (batch for batch in domain.batches if batch.status in {"running", "held"}),
        domain.batches[0] if domain.batches else None,
    )


def _select_current_asset(domain: DomainData, detection: Detection | None):
    related_asset_id = (
        detection.related_asset_ids[0] if detection and detection.related_asset_ids else None
    )
    return next(
        (asset for asset in domain.equipment if asset.equipment_id == related_asset_id),
        domain.equipment[0] if domain.equipment else None,
    )


def _select_current_area(domain: DomainData, batch, asset):
    return next(
        (
            area
            for area in domain.areas
            if area.area_id in {getattr(asset, "area_id", None), getattr(batch, "area_id", None)}
        ),
        domain.areas[0] if domain.areas else None,
    )


def _select_current_site(domain: DomainData, area, batch):
    return next(
        (
            site
            for site in domain.sites
            if site.site_id in {getattr(area, "site_id", None), getattr(batch, "site_id", None)}
        ),
        domain.sites[0] if domain.sites else None,
    )


def _detection_source(detection: Detection) -> ContextQuestionSource:
    return ContextQuestionSource(
        type="detection",
        id=detection.detection_id,
        label=detection.summary,
        href=f"/detections/{detection.detection_id}",
    )
