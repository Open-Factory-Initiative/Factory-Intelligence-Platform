from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Protocol

from factory_events import EventEnvelope, validate_event


class EventStore(Protocol):
    def append(self, event: EventEnvelope) -> None: ...

    def list_events(self) -> list[EventEnvelope]: ...

    def get_event(self, event_id: str) -> EventEnvelope | None: ...

    def event_ids(self) -> set[str]: ...


class JsonlEventStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, event: EventEnvelope) -> None:
        if event.event_id in self.event_ids():
            return
        with self.path.open("a", encoding="utf-8") as output:
            output.write(json.dumps(event.model_dump(mode="json"), sort_keys=True))
            output.write("\n")

    def list_events(self) -> list[EventEnvelope]:
        if not self.path.exists():
            return []
        events: list[EventEnvelope] = []
        with self.path.open(encoding="utf-8") as input_file:
            for line in input_file:
                if line.strip():
                    events.append(validate_event(json.loads(line)))
        return events

    def get_event(self, event_id: str) -> EventEnvelope | None:
        return next((event for event in self.list_events() if event.event_id == event_id), None)

    def event_ids(self) -> set[str]:
        if not self.path.exists():
            return set()
        return {event.event_id for event in self.list_events()}


class PostgresEventStore:
    def __init__(self, database_url: str) -> None:
        self.database_url = database_url

    def _connect(self):
        import psycopg

        return psycopg.connect(self.database_url)

    def append(self, event: EventEnvelope) -> None:
        from psycopg.types.json import Jsonb

        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    insert into factory_events (
                        event_id,
                        event_type,
                        schema_version,
                        event_timestamp,
                        trace_id,
                        simulated,
                        event_body
                    )
                    values (%s, %s, %s, %s, %s, %s, %s)
                    on conflict (event_id) do nothing
                    """,
                    (
                        event.event_id,
                        event.event_type,
                        event.schema_version,
                        event.timestamp,
                        event.metadata.trace_id,
                        event.metadata.simulated,
                        Jsonb(event.model_dump(mode="json")),
                    ),
                )

    def list_events(self) -> list[EventEnvelope]:
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    select event_body
                    from factory_events
                    order by event_timestamp asc, event_id asc
                    """
                )
                return [validate_event(_json_body(row[0])) for row in cursor.fetchall()]

    def get_event(self, event_id: str) -> EventEnvelope | None:
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    select event_body
                    from factory_events
                    where event_id = %s
                    """,
                    (event_id,),
                )
                row = cursor.fetchone()
        if row is None:
            return None
        return validate_event(_json_body(row[0]))

    def event_ids(self) -> set[str]:
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("select event_id from factory_events")
                return {row[0] for row in cursor.fetchall()}


def configured_storage_backend(storage_backend: str | None = None) -> str:
    return (storage_backend or os.getenv("FACTORY_STORAGE_BACKEND", "jsonl")).strip().lower()


def event_store_from_config(
    *,
    events_store_path: Path | None = None,
    database_url: str | None = None,
    storage_backend: str | None = None,
) -> EventStore:
    backend = configured_storage_backend(storage_backend)
    if backend == "jsonl":
        default_path = Path(os.getenv("FACTORY_EVENTS_STORE", ".local/storage/events.jsonl"))
        return JsonlEventStore(events_store_path or default_path)
    if backend == "postgres":
        resolved_database_url = database_url or os.getenv("DATABASE_URL")
        if not resolved_database_url:
            msg = "DATABASE_URL is required when FACTORY_STORAGE_BACKEND=postgres"
            raise ValueError(msg)
        return PostgresEventStore(resolved_database_url)
    msg = f"unsupported FACTORY_STORAGE_BACKEND: {backend}"
    raise ValueError(msg)


def _json_body(value: object) -> dict:
    if isinstance(value, str):
        return json.loads(value)
    if isinstance(value, dict):
        return value
    msg = f"unsupported event_body type from postgres: {type(value).__name__}"
    raise TypeError(msg)
