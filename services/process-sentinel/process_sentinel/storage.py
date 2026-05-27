from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Protocol

from process_sentinel.models import (
    ApprovalDecision,
    ApprovalDecisionValue,
    AuditEvent,
    Detection,
    EvidenceItem,
    RcaCapaDraft,
    Recommendation,
    RecommendationStatus,
    SentinelRunResult,
)

TERMINAL_RECOMMENDATION_STATUSES: set[RecommendationStatus] = {
    "approved",
    "rejected",
    "deferred",
    "closed",
}
DECISION_STATUSES: set[ApprovalDecisionValue] = {"approved", "rejected", "deferred"}


class InvalidRecommendationTransitionError(ValueError):
    pass


class SentinelStore(Protocol):
    def save_run_result(self, result: SentinelRunResult) -> None: ...

    def list_detections(self) -> list[Detection]: ...

    def get_detection(self, detection_id: str) -> Detection | None: ...

    def list_evidence(self, detection_id: str | None = None) -> list[EvidenceItem]: ...

    def list_recommendations(
        self, status: RecommendationStatus | None = None
    ) -> list[Recommendation]: ...

    def get_recommendation(self, recommendation_id: str) -> Recommendation | None: ...

    def record_decision(
        self,
        *,
        recommendation_id: str,
        decision: ApprovalDecisionValue,
        reviewer: str,
        reason: str,
    ) -> ApprovalDecision: ...

    def list_approval_decisions(
        self, recommendation_id: str | None = None
    ) -> list[ApprovalDecision]: ...

    def list_audit_events(self, recommendation_id: str | None = None) -> list[AuditEvent]: ...

    def build_rca_capa_draft(self, detection_id: str) -> RcaCapaDraft | None: ...


class RcaCapaDraftMixin:
    def get_detection(self, detection_id: str) -> Detection | None:
        raise NotImplementedError

    def list_evidence(self, detection_id: str | None = None) -> list[EvidenceItem]:
        raise NotImplementedError

    def list_recommendations(
        self, status: RecommendationStatus | None = None
    ) -> list[Recommendation]:
        raise NotImplementedError

    def build_rca_capa_draft(self, detection_id: str) -> RcaCapaDraft | None:
        detection = self.get_detection(detection_id)
        if detection is None:
            return None
        evidence_items = self.list_evidence(detection_id)
        recommendation = next(
            (
                item
                for item in self.list_recommendations()
                if item.detection_id == detection.detection_id
            ),
            None,
        )
        return RcaCapaDraft(
            detection_id=detection.detection_id,
            title=f"RCA/CAPA draft for {detection.summary}",
            problem_statement=detection.summary,
            evidence_summary=[item.description for item in evidence_items],
            recommended_containment=(
                recommendation.recommended_action
                if recommendation is not None
                else "No recommendation has been generated."
            ),
            capa_placeholder=(
                "Document root cause, corrective action, preventive action, owner, and due date "
                "after human investigation."
            ),
            human_review_required=True,
        )


class SentinelStateStore(RcaCapaDraftMixin):
    def __init__(self, state_dir: Path) -> None:
        self.state_dir = state_dir
        self.state_dir.mkdir(parents=True, exist_ok=True)

    def save_run_result(self, result: SentinelRunResult) -> None:
        self._write_models("detections.json", result.detections)
        self._write_models("evidence.json", result.evidence_items)
        self._write_models("recommendations.json", result.recommendations)
        for filename in ("approval_decisions.json", "audit_events.json"):
            path = self.state_dir / filename
            if not path.exists():
                path.write_text("[]\n", encoding="utf-8")

    def list_detections(self) -> list[Detection]:
        return self._read_models("detections.json", Detection)

    def get_detection(self, detection_id: str) -> Detection | None:
        return next(
            (
                detection
                for detection in self.list_detections()
                if detection.detection_id == detection_id
            ),
            None,
        )

    def list_evidence(self, detection_id: str | None = None) -> list[EvidenceItem]:
        evidence = self._read_models("evidence.json", EvidenceItem)
        if detection_id is not None:
            evidence = [item for item in evidence if item.detection_id == detection_id]
        return sorted(evidence, key=lambda item: item.timestamp)

    def list_recommendations(
        self, status: RecommendationStatus | None = None
    ) -> list[Recommendation]:
        recommendations = self._read_models("recommendations.json", Recommendation)
        if status is not None:
            recommendations = [
                recommendation
                for recommendation in recommendations
                if recommendation.status == status
            ]
        return recommendations

    def get_recommendation(self, recommendation_id: str) -> Recommendation | None:
        return next(
            (
                recommendation
                for recommendation in self.list_recommendations()
                if recommendation.recommendation_id == recommendation_id
            ),
            None,
        )

    def record_decision(
        self,
        *,
        recommendation_id: str,
        decision: ApprovalDecisionValue,
        reviewer: str,
        reason: str,
    ) -> ApprovalDecision:
        from datetime import UTC, datetime

        if decision not in DECISION_STATUSES:
            msg = f"unsupported recommendation decision: {decision}"
            raise InvalidRecommendationTransitionError(msg)

        recommendations = self.list_recommendations()
        recommendation = next(
            (item for item in recommendations if item.recommendation_id == recommendation_id), None
        )
        if recommendation is None:
            msg = f"recommendation not found: {recommendation_id}"
            raise KeyError(msg)
        if recommendation.status in TERMINAL_RECOMMENDATION_STATUSES:
            msg = (
                f"recommendation {recommendation_id} is already {recommendation.status} "
                "and cannot receive another decision"
            )
            raise InvalidRecommendationTransitionError(msg)

        now = datetime.now(UTC)
        updated = recommendation.model_copy(update={"status": decision})
        recommendations = [
            updated if item.recommendation_id == recommendation_id else item
            for item in recommendations
        ]
        self._write_models("recommendations.json", recommendations)

        approval = ApprovalDecision(
            approval_id=f"apr_{recommendation_id}_{decision}",
            recommendation_id=recommendation_id,
            reviewer=reviewer,
            decision=decision,
            reason=reason,
            created_at=now,
        )
        approvals = self._read_models("approval_decisions.json", ApprovalDecision)
        approvals.append(approval)
        self._write_models("approval_decisions.json", approvals)

        audit_event = AuditEvent(
            audit_event_id=f"aud_{recommendation_id}_{decision}",
            timestamp=now,
            actor=reviewer,
            action=f"recommendation.{decision}",
            entity_type="recommendation",
            entity_id=recommendation_id,
            details={
                "reason": reason,
                "previous_status": recommendation.status,
                "new_status": decision,
            },
        )
        audit_events = self._read_models("audit_events.json", AuditEvent)
        audit_events.append(audit_event)
        self._write_models("audit_events.json", audit_events)
        return approval

    def list_approval_decisions(
        self, recommendation_id: str | None = None
    ) -> list[ApprovalDecision]:
        approvals = self._read_models("approval_decisions.json", ApprovalDecision)
        if recommendation_id is not None:
            approvals = [
                approval
                for approval in approvals
                if approval.recommendation_id == recommendation_id
            ]
        return sorted(approvals, key=lambda approval: approval.created_at)

    def list_audit_events(self, recommendation_id: str | None = None) -> list[AuditEvent]:
        audit_events = self._read_models("audit_events.json", AuditEvent)
        if recommendation_id is not None:
            audit_events = [
                audit_event
                for audit_event in audit_events
                if audit_event.entity_type == "recommendation"
                and audit_event.entity_id == recommendation_id
            ]
        return sorted(audit_events, key=lambda audit_event: audit_event.timestamp)

    def _write_models(self, filename: str, models: list) -> None:
        path = self.state_dir / filename
        path.write_text(
            json.dumps(
                [model.model_dump(mode="json") for model in models],
                indent=2,
                sort_keys=True,
            )
            + "\n",
            encoding="utf-8",
        )

    def _read_models(self, filename: str, model_type):
        path = self.state_dir / filename
        if not path.exists():
            return []
        return [
            model_type.model_validate(item) for item in json.loads(path.read_text(encoding="utf-8"))
        ]


class PostgresSentinelStateStore(RcaCapaDraftMixin):
    def __init__(self, database_url: str) -> None:
        self.database_url = database_url

    def _connect(self):
        import psycopg

        return psycopg.connect(self.database_url)

    def save_run_result(self, result: SentinelRunResult) -> None:
        from psycopg.types.json import Jsonb

        with self._connect() as connection:
            with connection.cursor() as cursor:
                for detection in result.detections:
                    cursor.execute(
                        """
                        insert into detections (
                            detection_id,
                            detection_type,
                            severity,
                            status,
                            created_at,
                            time_window_start,
                            time_window_end,
                            summary,
                            confidence,
                            related_work_order_id,
                            related_asset_ids
                        )
                        values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        on conflict (detection_id) do update set
                            detection_type = excluded.detection_type,
                            severity = excluded.severity,
                            status = excluded.status,
                            created_at = excluded.created_at,
                            time_window_start = excluded.time_window_start,
                            time_window_end = excluded.time_window_end,
                            summary = excluded.summary,
                            confidence = excluded.confidence,
                            related_work_order_id = excluded.related_work_order_id,
                            related_asset_ids = excluded.related_asset_ids
                        """,
                        (
                            detection.detection_id,
                            detection.detection_type,
                            detection.severity,
                            detection.status,
                            detection.created_at,
                            detection.time_window_start,
                            detection.time_window_end,
                            detection.summary,
                            detection.confidence,
                            detection.related_work_order_id,
                            Jsonb(detection.related_asset_ids),
                        ),
                    )
                for evidence in result.evidence_items:
                    cursor.execute(
                        """
                        insert into evidence_items (
                            evidence_id,
                            detection_id,
                            evidence_type,
                            severity,
                            evidence_timestamp,
                            title,
                            description,
                            source_event_ids,
                            related_asset_ids,
                            related_batch_ids,
                            related_work_order_ids,
                            score
                        )
                        values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        on conflict (evidence_id) do update set
                            detection_id = excluded.detection_id,
                            evidence_type = excluded.evidence_type,
                            severity = excluded.severity,
                            evidence_timestamp = excluded.evidence_timestamp,
                            title = excluded.title,
                            description = excluded.description,
                            source_event_ids = excluded.source_event_ids,
                            related_asset_ids = excluded.related_asset_ids,
                            related_batch_ids = excluded.related_batch_ids,
                            related_work_order_ids = excluded.related_work_order_ids,
                            score = excluded.score
                        """,
                        (
                            evidence.evidence_id,
                            evidence.detection_id,
                            evidence.evidence_type,
                            evidence.severity,
                            evidence.timestamp,
                            evidence.title,
                            evidence.description,
                            Jsonb(evidence.source_event_ids),
                            Jsonb(evidence.related_asset_ids),
                            Jsonb(evidence.related_batch_ids),
                            Jsonb(evidence.related_work_order_ids),
                            evidence.score,
                        ),
                    )
                for recommendation in result.recommendations:
                    cursor.execute(
                        """
                        insert into recommendations (
                            recommendation_id,
                            detection_id,
                            status,
                            recommended_action,
                            rationale,
                            risk_level,
                            requires_approval,
                            evidence_ids,
                            created_at
                        )
                        values (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                        on conflict (recommendation_id) do update set
                            detection_id = excluded.detection_id,
                            status = excluded.status,
                            recommended_action = excluded.recommended_action,
                            rationale = excluded.rationale,
                            risk_level = excluded.risk_level,
                            requires_approval = excluded.requires_approval,
                            evidence_ids = excluded.evidence_ids,
                            created_at = excluded.created_at
                        """,
                        (
                            recommendation.recommendation_id,
                            recommendation.detection_id,
                            recommendation.status,
                            recommendation.recommended_action,
                            recommendation.rationale,
                            recommendation.risk_level,
                            recommendation.requires_approval,
                            Jsonb(recommendation.evidence_ids),
                            recommendation.created_at,
                        ),
                    )

    def list_detections(self) -> list[Detection]:
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    select detection_id, detection_type, severity, status, created_at,
                        time_window_start, time_window_end, summary, confidence,
                        related_work_order_id, related_asset_ids
                    from detections
                    order by created_at asc, detection_id asc
                    """
                )
                return [_detection_from_row(row) for row in cursor.fetchall()]

    def get_detection(self, detection_id: str) -> Detection | None:
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    select detection_id, detection_type, severity, status, created_at,
                        time_window_start, time_window_end, summary, confidence,
                        related_work_order_id, related_asset_ids
                    from detections
                    where detection_id = %s
                    """,
                    (detection_id,),
                )
                row = cursor.fetchone()
        return None if row is None else _detection_from_row(row)

    def list_evidence(self, detection_id: str | None = None) -> list[EvidenceItem]:
        query = """
            select evidence_id, detection_id, evidence_type, severity, evidence_timestamp,
                title, description, source_event_ids, related_asset_ids,
                related_batch_ids, related_work_order_ids, score
            from evidence_items
        """
        params: tuple[str, ...] = ()
        if detection_id is not None:
            query += " where detection_id = %s"
            params = (detection_id,)
        query += " order by evidence_timestamp asc, evidence_id asc"
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(query, params)
                return [_evidence_from_row(row) for row in cursor.fetchall()]

    def list_recommendations(
        self, status: RecommendationStatus | None = None
    ) -> list[Recommendation]:
        query = """
            select recommendation_id, detection_id, status, recommended_action, rationale,
                risk_level, requires_approval, evidence_ids, created_at
            from recommendations
        """
        params: tuple[str, ...] = ()
        if status is not None:
            query += " where status = %s"
            params = (status,)
        query += " order by created_at asc, recommendation_id asc"
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(query, params)
                return [_recommendation_from_row(row) for row in cursor.fetchall()]

    def get_recommendation(self, recommendation_id: str) -> Recommendation | None:
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    select recommendation_id, detection_id, status, recommended_action, rationale,
                        risk_level, requires_approval, evidence_ids, created_at
                    from recommendations
                    where recommendation_id = %s
                    """,
                    (recommendation_id,),
                )
                row = cursor.fetchone()
        return None if row is None else _recommendation_from_row(row)

    def record_decision(
        self,
        *,
        recommendation_id: str,
        decision: ApprovalDecisionValue,
        reviewer: str,
        reason: str,
    ) -> ApprovalDecision:
        from datetime import UTC, datetime

        from psycopg.types.json import Jsonb

        if decision not in DECISION_STATUSES:
            msg = f"unsupported recommendation decision: {decision}"
            raise InvalidRecommendationTransitionError(msg)

        now = datetime.now(UTC)
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "select status from recommendations where recommendation_id = %s",
                    (recommendation_id,),
                )
                row = cursor.fetchone()
                if row is None:
                    msg = f"recommendation not found: {recommendation_id}"
                    raise KeyError(msg)
                previous_status = row[0]
                if previous_status in TERMINAL_RECOMMENDATION_STATUSES:
                    msg = (
                        f"recommendation {recommendation_id} is already {previous_status} "
                        "and cannot receive another decision"
                    )
                    raise InvalidRecommendationTransitionError(msg)

                cursor.execute(
                    "update recommendations set status = %s where recommendation_id = %s",
                    (decision, recommendation_id),
                )
                approval = ApprovalDecision(
                    approval_id=f"apr_{recommendation_id}_{decision}",
                    recommendation_id=recommendation_id,
                    reviewer=reviewer,
                    decision=decision,
                    reason=reason,
                    created_at=now,
                )
                cursor.execute(
                    """
                    insert into approval_decisions (
                        approval_id, recommendation_id, reviewer, decision, reason, created_at
                    )
                    values (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        approval.approval_id,
                        approval.recommendation_id,
                        approval.reviewer,
                        approval.decision,
                        approval.reason,
                        approval.created_at,
                    ),
                )
                audit_event = AuditEvent(
                    audit_event_id=f"aud_{recommendation_id}_{decision}",
                    timestamp=now,
                    actor=reviewer,
                    action=f"recommendation.{decision}",
                    entity_type="recommendation",
                    entity_id=recommendation_id,
                    details={
                        "reason": reason,
                        "previous_status": previous_status,
                        "new_status": decision,
                    },
                )
                cursor.execute(
                    """
                    insert into audit_events (
                        audit_event_id, audit_timestamp, actor, action, entity_type,
                        entity_id, details
                    )
                    values (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        audit_event.audit_event_id,
                        audit_event.timestamp,
                        audit_event.actor,
                        audit_event.action,
                        audit_event.entity_type,
                        audit_event.entity_id,
                        Jsonb(audit_event.details),
                    ),
                )
        return approval

    def list_approval_decisions(
        self, recommendation_id: str | None = None
    ) -> list[ApprovalDecision]:
        query = """
            select approval_id, recommendation_id, reviewer, decision, reason, created_at
            from approval_decisions
        """
        params: tuple[str, ...] = ()
        if recommendation_id is not None:
            query += " where recommendation_id = %s"
            params = (recommendation_id,)
        query += " order by created_at asc, approval_id asc"
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(query, params)
                return [_approval_from_row(row) for row in cursor.fetchall()]

    def list_audit_events(self, recommendation_id: str | None = None) -> list[AuditEvent]:
        query = """
            select audit_event_id, audit_timestamp, actor, action, entity_type, entity_id, details
            from audit_events
        """
        params: tuple[str, ...] = ()
        if recommendation_id is not None:
            query += " where entity_type = 'recommendation' and entity_id = %s"
            params = (recommendation_id,)
        query += " order by audit_timestamp asc, audit_event_id asc"
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(query, params)
                return [_audit_from_row(row) for row in cursor.fetchall()]


def configured_storage_backend(storage_backend: str | None = None) -> str:
    return (storage_backend or os.getenv("FACTORY_STORAGE_BACKEND", "jsonl")).strip().lower()


def sentinel_store_from_config(
    *,
    state_dir: Path | None = None,
    database_url: str | None = None,
    storage_backend: str | None = None,
) -> SentinelStore:
    backend = configured_storage_backend(storage_backend)
    if backend == "jsonl":
        return SentinelStateStore(
            state_dir or Path(os.getenv("SENTINEL_STATE_DIR", ".local/storage/sentinel"))
        )
    if backend == "postgres":
        resolved_database_url = database_url or os.getenv("DATABASE_URL")
        if not resolved_database_url:
            msg = "DATABASE_URL is required when FACTORY_STORAGE_BACKEND=postgres"
            raise ValueError(msg)
        return PostgresSentinelStateStore(resolved_database_url)
    msg = f"unsupported FACTORY_STORAGE_BACKEND: {backend}"
    raise ValueError(msg)


def _json_list(value: object) -> list:
    if isinstance(value, str):
        return json.loads(value)
    if isinstance(value, list):
        return value
    msg = f"unsupported json list value from postgres: {type(value).__name__}"
    raise TypeError(msg)


def _json_dict(value: object) -> dict:
    if isinstance(value, str):
        return json.loads(value)
    if isinstance(value, dict):
        return value
    msg = f"unsupported json dict value from postgres: {type(value).__name__}"
    raise TypeError(msg)


def _detection_from_row(row) -> Detection:
    return Detection(
        detection_id=row[0],
        detection_type=row[1],
        severity=row[2],
        status=row[3],
        created_at=row[4],
        time_window_start=row[5],
        time_window_end=row[6],
        summary=row[7],
        confidence=float(row[8]),
        related_work_order_id=row[9],
        related_asset_ids=_json_list(row[10]),
    )


def _evidence_from_row(row) -> EvidenceItem:
    return EvidenceItem(
        evidence_id=row[0],
        detection_id=row[1],
        evidence_type=row[2],
        severity=row[3],
        timestamp=row[4],
        title=row[5],
        description=row[6],
        source_event_ids=_json_list(row[7]),
        related_asset_ids=_json_list(row[8]),
        related_batch_ids=_json_list(row[9]),
        related_work_order_ids=_json_list(row[10]),
        score=float(row[11]),
    )


def _recommendation_from_row(row) -> Recommendation:
    return Recommendation(
        recommendation_id=row[0],
        detection_id=row[1],
        status=row[2],
        recommended_action=row[3],
        rationale=row[4],
        risk_level=row[5],
        requires_approval=row[6],
        evidence_ids=_json_list(row[7]),
        created_at=row[8],
    )


def _approval_from_row(row) -> ApprovalDecision:
    return ApprovalDecision(
        approval_id=row[0],
        recommendation_id=row[1],
        reviewer=row[2],
        decision=row[3],
        reason=row[4],
        created_at=row[5],
    )


def _audit_from_row(row) -> AuditEvent:
    return AuditEvent(
        audit_event_id=row[0],
        timestamp=row[1],
        actor=row[2],
        action=row[3],
        entity_type=row[4],
        entity_id=row[5],
        details=_json_dict(row[6]),
    )
