from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

from factory_events import ProtocolConnectionProfile
from factory_ingestion.storage import EventStore, event_store_from_config
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from process_sentinel.storage import (
    InvalidRecommendationTransitionError,
    SentinelStore,
    sentinel_store_from_config,
)
from pydantic import BaseModel, Field

from factory_api.connection_profiles import (
    ConnectionProfileIdMismatchError,
    ConnectionProfileStore,
    DuplicateConnectionProfileError,
    serialize_connection_profile_for_browser,
)
from factory_api.connection_tests import test_connection_profile_data
from factory_api.context_questions import (
    ContextQuestionRequest,
    RuntimeContext,
    answer_context_question,
)
from factory_api.domain import DomainData, build_demo_domain_data

DEFAULT_CORS_ORIGINS = (
    "http://127.0.0.1:3000",
    "http://localhost:3000",
    "http://127.0.0.1:3001",
    "http://localhost:3001",
)
RecommendationStatusQuery = Literal[
    "draft",
    "proposed",
    "needs_review",
    "approved",
    "rejected",
    "deferred",
    "closed",
]


class ApiNotFoundError(Exception):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message


class ApiConflictError(Exception):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message


class RecommendationDecisionRequest(BaseModel):
    reviewer: str = Field(min_length=1)
    reason: str = Field(min_length=1)


def create_app(
    *,
    events_store_path: Path | None = None,
    sentinel_state_dir: Path | None = None,
    connection_profiles_store_path: Path | None = None,
    domain_data: DomainData | None = None,
    storage_backend: str | None = None,
    database_url: str | None = None,
    source_mode: str | None = None,
    connector_mode: str | None = None,
) -> FastAPI:
    resolved_events_store = events_store_path or Path(
        os.getenv("FACTORY_EVENTS_STORE", ".local/storage/events.jsonl")
    )
    resolved_state_dir = sentinel_state_dir or Path(
        os.getenv("SENTINEL_STATE_DIR", ".local/storage/sentinel")
    )
    resolved_connection_profiles_store = connection_profiles_store_path or Path(
        os.getenv("FACTORY_CONNECTION_PROFILES_STORE", ".local/storage/connection_profiles.json")
    )
    resolved_domain_data = domain_data or build_demo_domain_data()
    resolved_storage_backend = (
        storage_backend or os.getenv("FACTORY_STORAGE_BACKEND", "jsonl")
    ).strip().lower()
    resolved_database_url = database_url or os.getenv("DATABASE_URL")
    resolved_source_mode = (
        source_mode or os.getenv("FACTORY_SOURCE_MODE", "external_demo_factory")
    ).strip().lower()
    resolved_connector_mode = (
        connector_mode or os.getenv("FACTORY_CONNECTOR_MODE", "read_only")
    ).strip().lower()

    app = FastAPI(
        title="Factory Intelligence Platform API",
        version="0.1.0",
        description="External-source Process Sentinel runtime API.",
    )
    cors_origins = configured_cors_origins()
    if cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_headers=["accept", "content-type"],
            allow_methods=["DELETE", "GET", "OPTIONS", "POST", "PUT"],
            allow_origins=cors_origins,
        )

    @app.exception_handler(ApiNotFoundError)
    def not_found_handler(_request: object, exc: ApiNotFoundError) -> JSONResponse:
        return JSONResponse(
            status_code=404,
            content={"error": {"code": exc.code, "message": exc.message}},
        )

    @app.exception_handler(ApiConflictError)
    def conflict_handler(_request: object, exc: ApiConflictError) -> JSONResponse:
        return JSONResponse(
            status_code=409,
            content={"error": {"code": exc.code, "message": exc.message}},
        )

    @app.exception_handler(RequestValidationError)
    def validation_error_handler(_request: object, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "request_validation_failed",
                    "message": "Request validation failed.",
                    "issues": [
                        {
                            "loc": list(error["loc"]),
                            "msg": str(error["msg"]),
                            "type": str(error["type"]),
                        }
                        for error in exc.errors()
                    ],
                }
            },
        )

    def event_store() -> EventStore:
        return event_store_from_config(
            events_store_path=resolved_events_store,
            database_url=resolved_database_url,
            storage_backend=resolved_storage_backend,
        )

    def sentinel_store() -> SentinelStore:
        return sentinel_store_from_config(
            state_dir=resolved_state_dir,
            database_url=resolved_database_url,
            storage_backend=resolved_storage_backend,
        )

    def connection_profile_store() -> ConnectionProfileStore:
        return ConnectionProfileStore(resolved_connection_profiles_store)

    def domain() -> DomainData:
        return resolved_domain_data

    def runtime_health() -> dict[str, str]:
        return {
            "status": "ok",
            "source_mode": resolved_source_mode,
            "storage_backend": resolved_storage_backend,
            "connector_mode": resolved_connector_mode,
        }

    @app.get("/health")
    def health() -> dict:
        return {
            **runtime_health(),
            "simulator_backed": False,
            "simulator_backed_migration_note": (
                "Deprecated compatibility field. Use source_mode and connector_mode "
                "for runtime source metadata."
            ),
            "events_store": str(resolved_events_store),
            "sentinel_state_dir": str(resolved_state_dir),
            "connection_profiles_store": str(resolved_connection_profiles_store),
        }

    @app.post("/context/questions")
    def answer_context_question_endpoint(request: ContextQuestionRequest) -> dict:
        response = answer_context_question(
            request,
            RuntimeContext(
                health=runtime_health(),
                connection_profiles=connection_profile_store().list_profiles(),
                domain=domain(),
                detections=sentinel_store().list_detections(),
                evidence=sentinel_store().list_evidence(),
                recommendations=sentinel_store().list_recommendations(),
            ),
        )
        return response.model_dump(mode="json")

    @app.get("/events")
    def list_events(event_type: str | None = None) -> list[dict]:
        events = event_store().list_events()
        if event_type is not None:
            events = [event for event in events if event.event_type == event_type]
        return [event.model_dump(mode="json") for event in events]

    @app.post("/connection-profiles", status_code=201)
    def create_connection_profile(profile: ProtocolConnectionProfile) -> dict:
        try:
            stored_profile = connection_profile_store().create_profile(profile)
        except DuplicateConnectionProfileError as exc:
            raise_conflict("connection_profile_exists", str(exc))
        return serialize_connection_profile_for_browser(stored_profile)

    @app.get("/connection-profiles")
    def list_connection_profiles() -> list[dict]:
        return [
            serialize_connection_profile_for_browser(profile)
            for profile in connection_profile_store().list_profiles()
        ]

    @app.get("/connection-profiles/{profile_id}")
    def get_connection_profile(profile_id: str) -> dict:
        profile = connection_profile_store().get_profile(profile_id)
        if profile is None:
            raise_not_found(
                "connection_profile_not_found",
                f"Connection profile not found: {profile_id}",
            )
        return serialize_connection_profile_for_browser(profile)

    @app.put("/connection-profiles/{profile_id}")
    def update_connection_profile(profile_id: str, profile: ProtocolConnectionProfile) -> dict:
        try:
            updated_profile = connection_profile_store().replace_profile(profile_id, profile)
        except ConnectionProfileIdMismatchError as exc:
            raise_conflict("connection_profile_id_mismatch", str(exc))
        if updated_profile is None:
            raise_not_found(
                "connection_profile_not_found",
                f"Connection profile not found: {profile_id}",
            )
        return serialize_connection_profile_for_browser(updated_profile)

    @app.post("/connection-profiles/{profile_id}/disable")
    def disable_connection_profile(profile_id: str) -> dict:
        profile = connection_profile_store().disable_profile(profile_id)
        if profile is None:
            raise_not_found(
                "connection_profile_not_found",
                f"Connection profile not found: {profile_id}",
            )
        return serialize_connection_profile_for_browser(profile)

    @app.delete("/connection-profiles/{profile_id}", status_code=204)
    def delete_connection_profile(profile_id: str) -> None:
        deleted = connection_profile_store().delete_profile(profile_id)
        if not deleted:
            raise_not_found(
                "connection_profile_not_found",
                f"Connection profile not found: {profile_id}",
            )

    @app.post("/connection-profiles/{profile_id}/test")
    def test_connection_profile(profile_id: str) -> dict:
        profile_data = connection_profile_store().get_profile_data(profile_id)
        if profile_data is None:
            raise_not_found(
                "connection_profile_not_found",
                f"Connection profile not found: {profile_id}",
            )
        return test_connection_profile_data(profile_data).model_dump(mode="json")

    @app.get("/events/{event_id}")
    def get_event(event_id: str) -> dict:
        event = event_store().get_event(event_id)
        if event is None:
            raise_not_found("event_not_found", f"Event not found: {event_id}")
        return event.model_dump(mode="json")

    @app.get("/sites")
    def list_sites() -> list[dict]:
        return [item.model_dump(mode="json") for item in domain().sites]

    @app.get("/sites/{site_id}")
    def get_site(site_id: str) -> dict:
        site = domain().get_site(site_id)
        if site is None:
            raise_not_found("site_not_found", f"Site not found: {site_id}")
        return site.model_dump(mode="json")

    @app.get("/areas")
    def list_areas(site_id: str | None = None) -> list[dict]:
        areas = domain().areas
        if site_id is not None:
            areas = [area for area in areas if area.site_id == site_id]
        return [item.model_dump(mode="json") for item in areas]

    @app.get("/areas/{area_id}")
    def get_area(area_id: str) -> dict:
        area = domain().get_area(area_id)
        if area is None:
            raise_not_found("area_not_found", f"Area not found: {area_id}")
        return area.model_dump(mode="json")

    @app.get("/equipment")
    def list_equipment(area_id: str | None = None) -> list[dict]:
        equipment = domain().equipment
        if area_id is not None:
            equipment = [item for item in equipment if item.area_id == area_id]
        return [item.model_dump(mode="json") for item in equipment]

    @app.get("/equipment/{equipment_id}")
    def get_equipment(equipment_id: str) -> dict:
        equipment = domain().get_equipment(equipment_id)
        if equipment is None:
            raise_not_found("equipment_not_found", f"Equipment not found: {equipment_id}")
        return equipment.model_dump(mode="json")

    @app.get("/process-signals")
    def list_process_signals(equipment_id: str | None = None) -> list[dict]:
        signals = domain().process_signals
        if equipment_id is not None:
            signals = [signal for signal in signals if signal.equipment_id == equipment_id]
        return [item.model_dump(mode="json") for item in signals]

    @app.get("/process-signals/{signal_id}")
    def get_process_signal(signal_id: str) -> dict:
        signal = domain().get_process_signal(signal_id)
        if signal is None:
            raise_not_found("process_signal_not_found", f"Process signal not found: {signal_id}")
        return signal.model_dump(mode="json")

    @app.get("/batches")
    def list_batches(area_id: str | None = None, status: str | None = None) -> list[dict]:
        batches = domain().batches
        if area_id is not None:
            batches = [batch for batch in batches if batch.area_id == area_id]
        if status is not None:
            batches = [batch for batch in batches if batch.status == status]
        return [item.model_dump(mode="json") for item in batches]

    @app.get("/batches/{batch_id}")
    def get_batch(batch_id: str) -> dict:
        batch = domain().get_batch(batch_id)
        if batch is None:
            raise_not_found("batch_not_found", f"Batch not found: {batch_id}")
        return batch.model_dump(mode="json")

    @app.get("/quality-results")
    def list_quality_results(batch_id: str | None = None) -> list[dict]:
        results = domain().quality_results
        if batch_id is not None:
            results = [result for result in results if result.batch_id == batch_id]
        return [item.model_dump(mode="json") for item in results]

    @app.get("/quality-results/{quality_result_id}")
    def get_quality_result(quality_result_id: str) -> dict:
        result = domain().get_quality_result(quality_result_id)
        if result is None:
            raise_not_found(
                "quality_result_not_found", f"Quality result not found: {quality_result_id}"
            )
        return result.model_dump(mode="json")

    @app.get("/deviations")
    def list_deviations(batch_id: str | None = None) -> list[dict]:
        deviations = domain().deviations
        if batch_id is not None:
            deviations = [deviation for deviation in deviations if deviation.batch_id == batch_id]
        return [item.model_dump(mode="json") for item in deviations]

    @app.get("/deviations/{deviation_id}")
    def get_deviation(deviation_id: str) -> dict:
        deviation = domain().get_deviation(deviation_id)
        if deviation is None:
            raise_not_found("deviation_not_found", f"Deviation not found: {deviation_id}")
        return deviation.model_dump(mode="json")

    @app.get("/alerts")
    def list_alerts(batch_id: str | None = None, status: str | None = None) -> list[dict]:
        alerts = domain().alerts
        if batch_id is not None:
            alerts = [alert for alert in alerts if alert.batch_id == batch_id]
        if status is not None:
            alerts = [alert for alert in alerts if alert.status == status]
        return [item.model_dump(mode="json") for item in alerts]

    @app.get("/alerts/{alert_id}")
    def get_alert(alert_id: str) -> dict:
        alert = domain().get_alert(alert_id)
        if alert is None:
            raise_not_found("alert_not_found", f"Alert not found: {alert_id}")
        return alert.model_dump(mode="json")

    @app.get("/investigations")
    def list_investigations(status: str | None = None) -> list[dict]:
        investigations = domain().investigations
        if status is not None:
            investigations = [
                investigation for investigation in investigations if investigation.status == status
            ]
        return [item.model_dump(mode="json") for item in investigations]

    @app.get("/investigations/{investigation_id}")
    def get_investigation(investigation_id: str) -> dict:
        investigation = domain().get_investigation_detail(investigation_id)
        if investigation is None:
            raise_not_found(
                "investigation_not_found", f"Investigation not found: {investigation_id}"
            )
        return investigation.model_dump(mode="json")

    @app.get("/sentinel/detections")
    def list_detections() -> list[dict]:
        return [item.model_dump(mode="json") for item in sentinel_store().list_detections()]

    @app.get("/sentinel/detections/{detection_id}")
    def get_detection(detection_id: str) -> dict:
        detection = sentinel_store().get_detection(detection_id)
        if detection is None:
            raise_not_found("detection_not_found", f"Detection not found: {detection_id}")
        return detection.model_dump(mode="json")

    @app.get("/sentinel/detections/{detection_id}/evidence")
    def list_detection_evidence(detection_id: str) -> list[dict]:
        if sentinel_store().get_detection(detection_id) is None:
            raise_not_found("detection_not_found", f"Detection not found: {detection_id}")
        return [
            item.model_dump(mode="json") for item in sentinel_store().list_evidence(detection_id)
        ]

    @app.get("/recommendations")
    def list_recommendations(status: RecommendationStatusQuery | None = None) -> list[dict]:
        return [
            item.model_dump(mode="json")
            for item in sentinel_store().list_recommendations(status=status)
        ]

    @app.get("/recommendations/{recommendation_id}")
    def get_recommendation(recommendation_id: str) -> dict:
        recommendation = sentinel_store().get_recommendation(recommendation_id)
        if recommendation is None:
            raise_not_found(
                "recommendation_not_found", f"Recommendation not found: {recommendation_id}"
            )
        return recommendation.model_dump(mode="json")

    @app.get("/recommendations/{recommendation_id}/decisions")
    def list_recommendation_decisions(recommendation_id: str) -> list[dict]:
        if sentinel_store().get_recommendation(recommendation_id) is None:
            raise_not_found(
                "recommendation_not_found", f"Recommendation not found: {recommendation_id}"
            )
        return [
            serialize_approval_decision(item)
            for item in sentinel_store().list_approval_decisions(recommendation_id)
        ]

    @app.get("/recommendations/{recommendation_id}/audit")
    def list_recommendation_audit(recommendation_id: str) -> list[dict]:
        if sentinel_store().get_recommendation(recommendation_id) is None:
            raise_not_found(
                "recommendation_not_found", f"Recommendation not found: {recommendation_id}"
            )
        return [
            item.model_dump(mode="json")
            for item in sentinel_store().list_audit_events(recommendation_id)
        ]

    @app.post("/recommendations/{recommendation_id}/approve")
    def approve_recommendation(
        recommendation_id: str, request: RecommendationDecisionRequest
    ) -> dict:
        return _record_decision(recommendation_id, "approved", request)

    @app.post("/recommendations/{recommendation_id}/reject")
    def reject_recommendation(
        recommendation_id: str, request: RecommendationDecisionRequest
    ) -> dict:
        return _record_decision(recommendation_id, "rejected", request)

    @app.post("/recommendations/{recommendation_id}/defer")
    def defer_recommendation(
        recommendation_id: str, request: RecommendationDecisionRequest
    ) -> dict:
        return _record_decision(recommendation_id, "deferred", request)

    @app.get("/reports/rca-capa-drafts/{detection_id}")
    def get_rca_capa_draft(detection_id: str) -> dict:
        draft = sentinel_store().build_rca_capa_draft(detection_id)
        if draft is None:
            raise_not_found("detection_not_found", f"Detection not found: {detection_id}")
        return draft.model_dump(mode="json")

    def _record_decision(
        recommendation_id: str, decision: str, request: RecommendationDecisionRequest
    ) -> dict:
        try:
            approval = sentinel_store().record_decision(
                recommendation_id=recommendation_id,
                decision=decision,
                reviewer=request.reviewer,
                reason=request.reason,
            )
        except KeyError:
            raise_not_found(
                "recommendation_not_found", f"Recommendation not found: {recommendation_id}"
            )
        except InvalidRecommendationTransitionError as exc:
            raise_conflict("invalid_recommendation_transition", str(exc))
        return serialize_approval_decision(approval)

    return app


def raise_not_found(code: str, message: str) -> None:
    raise ApiNotFoundError(code, message)


def raise_conflict(code: str, message: str) -> None:
    raise ApiConflictError(code, message)


def serialize_approval_decision(approval) -> dict:
    response = approval.model_dump(mode="json")
    response["timestamp"] = response["created_at"]
    return response


def configured_cors_origins() -> list[str]:
    raw_origins = os.getenv("FACTORY_API_CORS_ORIGINS")
    if raw_origins is None:
        return list(DEFAULT_CORS_ORIGINS)
    return [origin.strip() for origin in raw_origins.split(",") if origin.strip()]


app = create_app()
