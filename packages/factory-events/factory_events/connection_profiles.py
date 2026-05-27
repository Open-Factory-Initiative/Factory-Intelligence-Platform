from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Protocol = Literal["opcua", "mqtt", "bacnet"]
ConnectionHealthState = Literal["unknown", "healthy", "degraded", "failed", "disabled"]
AcquisitionMode = Literal["poll", "subscribe"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SecretReference(StrictModel):
    ref: str = Field(min_length=1)
    purpose: Literal["username_password", "token", "client_key", "other"]


class CertificateReference(StrictModel):
    ref: str = Field(min_length=1)
    purpose: Literal["client_certificate", "trusted_server_certificate", "ca_certificate"]


class AcquisitionSettings(StrictModel):
    mode: AcquisitionMode
    poll_interval_seconds: float | None = Field(default=None, gt=0)
    subscription_interval_seconds: float | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def validate_mode_settings(self) -> AcquisitionSettings:
        if self.mode == "poll":
            if self.poll_interval_seconds is None:
                msg = "poll acquisition requires poll_interval_seconds"
                raise ValueError(msg)
            if self.subscription_interval_seconds is not None:
                msg = "poll acquisition cannot define subscription_interval_seconds"
                raise ValueError(msg)
        if self.mode == "subscribe":
            if self.subscription_interval_seconds is None:
                msg = "subscribe acquisition requires subscription_interval_seconds"
                raise ValueError(msg)
            if self.poll_interval_seconds is not None:
                msg = "subscribe acquisition cannot define poll_interval_seconds"
                raise ValueError(msg)
        return self


class OpcUaConnectionConfig(StrictModel):
    node_ids: list[str] = Field(min_length=1)
    namespace_uris: list[str] = Field(default_factory=list)
    security_mode: Literal["none", "sign", "sign_and_encrypt"] = "none"
    security_policy: str | None = None
    auth_secret_ref: SecretReference | None = None
    client_certificate_ref: CertificateReference | None = None
    trusted_server_certificate_ref: CertificateReference | None = None


class MqttConnectionConfig(StrictModel):
    client_id: str = Field(min_length=1)
    topic_filters: list[str] = Field(min_length=1)
    qos: Literal[0, 1, 2] = 0
    use_tls: bool = True
    auth_secret_ref: SecretReference | None = None
    ca_certificate_ref: CertificateReference | None = None
    client_certificate_ref: CertificateReference | None = None


class BacnetConnectionConfig(StrictModel):
    device_instance: int = Field(ge=0, le=4_194_303)
    object_references: list[str] = Field(min_length=1)
    network_number: int | None = Field(default=None, ge=0, le=65_535)


class ProtocolConnectionProfile(StrictModel):
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    protocol: Protocol
    enabled: bool
    description: str | None = None
    endpoint: str = Field(min_length=1)
    acquisition: AcquisitionSettings
    mapping_reference: str = Field(min_length=1)
    health_state: ConnectionHealthState = "unknown"
    created_at: datetime
    updated_at: datetime
    opcua: OpcUaConnectionConfig | None = None
    mqtt: MqttConnectionConfig | None = None
    bacnet: BacnetConnectionConfig | None = None

    @field_validator("created_at", "updated_at")
    @classmethod
    def require_utc_timestamp(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() != UTC.utcoffset(value):
            msg = "connection profile timestamps must be timezone-aware UTC datetimes"
            raise ValueError(msg)
        return value

    @model_validator(mode="after")
    def validate_profile_rules(self) -> ProtocolConnectionProfile:
        if self.updated_at < self.created_at:
            msg = "updated_at must be greater than or equal to created_at"
            raise ValueError(msg)

        configured_protocols = [
            protocol
            for protocol, config in {
                "opcua": self.opcua,
                "mqtt": self.mqtt,
                "bacnet": self.bacnet,
            }.items()
            if config is not None
        ]
        if configured_protocols != [self.protocol]:
            msg = "profile.protocol must match exactly one protocol config block"
            raise ValueError(msg)

        if self.protocol == "mqtt" and self.acquisition.mode != "subscribe":
            msg = "mqtt profiles must use subscribe acquisition"
            raise ValueError(msg)
        if self.protocol == "bacnet" and self.acquisition.mode != "poll":
            msg = "bacnet profiles must use poll acquisition"
            raise ValueError(msg)
        return self

    def to_redacted_dict(self) -> dict[str, Any]:
        """Serialize the profile for APIs without raw credential or certificate values."""
        return self.model_dump(mode="json", exclude_none=True)


def validate_connection_profile(data: dict[str, Any]) -> ProtocolConnectionProfile:
    return ProtocolConnectionProfile.model_validate(data)
