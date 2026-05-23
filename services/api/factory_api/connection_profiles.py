from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from factory_events import ProtocolConnectionProfile, validate_connection_profile

REFERENCE_FIELD_SUFFIXES = ("_secret_ref", "_certificate_ref")


class DuplicateConnectionProfileError(ValueError):
    pass


class ConnectionProfileIdMismatchError(ValueError):
    pass


class ConnectionProfileStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def list_profiles(self) -> list[ProtocolConnectionProfile]:
        return [
            validate_connection_profile(item)
            for item in self.list_profile_data()
        ]

    def list_profile_data(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        return json.loads(self.path.read_text(encoding="utf-8"))

    def get_profile(self, profile_id: str) -> ProtocolConnectionProfile | None:
        return next((profile for profile in self.list_profiles() if profile.id == profile_id), None)

    def get_profile_data(self, profile_id: str) -> dict[str, Any] | None:
        return next(
            (
                profile
                for profile in self.list_profile_data()
                if isinstance(profile, dict) and profile.get("id") == profile_id
            ),
            None,
        )

    def create_profile(self, profile: ProtocolConnectionProfile) -> ProtocolConnectionProfile:
        stored_profiles = self.list_profiles()
        if any(item.id == profile.id for item in stored_profiles):
            msg = f"connection profile already exists: {profile.id}"
            raise DuplicateConnectionProfileError(msg)
        stored_profile = self._validate_before_storage(profile)
        stored_profiles.append(stored_profile)
        self._write_profiles(stored_profiles)
        return stored_profile

    def replace_profile(
        self, profile_id: str, profile: ProtocolConnectionProfile
    ) -> ProtocolConnectionProfile | None:
        if profile.id != profile_id:
            msg = "path profile_id must match request body id"
            raise ConnectionProfileIdMismatchError(msg)

        replacement = self._validate_before_storage(profile)
        stored_profiles = self.list_profiles()
        replaced = False
        updated_profiles: list[ProtocolConnectionProfile] = []
        for stored_profile in stored_profiles:
            if stored_profile.id == profile_id:
                updated_profiles.append(replacement)
                replaced = True
            else:
                updated_profiles.append(stored_profile)
        if not replaced:
            return None
        self._write_profiles(updated_profiles)
        return replacement

    def disable_profile(self, profile_id: str) -> ProtocolConnectionProfile | None:
        stored_profiles = self.list_profiles()
        updated_profiles: list[ProtocolConnectionProfile] = []
        disabled_profile: ProtocolConnectionProfile | None = None
        for profile in stored_profiles:
            if profile.id == profile_id:
                disabled_profile = profile.model_copy(
                    update={"enabled": False, "health_state": "disabled"}
                )
                updated_profiles.append(disabled_profile)
            else:
                updated_profiles.append(profile)
        if disabled_profile is None:
            return None
        self._write_profiles(updated_profiles)
        return disabled_profile

    def delete_profile(self, profile_id: str) -> bool:
        stored_profiles = self.list_profiles()
        kept_profiles = [profile for profile in stored_profiles if profile.id != profile_id]
        if len(kept_profiles) == len(stored_profiles):
            return False
        self._write_profiles(kept_profiles)
        return True

    def _validate_before_storage(
        self, profile: ProtocolConnectionProfile
    ) -> ProtocolConnectionProfile:
        return validate_connection_profile(profile.model_dump(mode="json"))

    def _write_profiles(self, profiles: list[ProtocolConnectionProfile]) -> None:
        self.path.write_text(
            json.dumps(
                [profile.model_dump(mode="json") for profile in profiles],
                indent=2,
                sort_keys=True,
            )
            + "\n",
            encoding="utf-8",
        )


def serialize_connection_profile_for_browser(profile: ProtocolConnectionProfile) -> dict[str, Any]:
    return redact_connection_profile_references(profile.model_dump(mode="json", exclude_none=True))


def redact_connection_profile_references(value: Any, *, field_name: str | None = None) -> Any:
    if isinstance(value, list):
        return [redact_connection_profile_references(item) for item in value]
    if isinstance(value, dict):
        if field_name is not None and field_name.endswith(REFERENCE_FIELD_SUFFIXES):
            return {
                "configured": True,
                "purpose": value["purpose"],
            }
        return {
            key: redact_connection_profile_references(item, field_name=key)
            for key, item in value.items()
        }
    return value
