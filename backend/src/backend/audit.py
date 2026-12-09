import ipaddress
import json
from datetime import UTC, datetime
from typing import Any

from azure.core.exceptions import ResourceExistsError, ResourceNotFoundError
from azure.storage.blob import ContainerClient
from pydantic import BaseModel


class AuditEvent(BaseModel):
    timestamp: datetime
    event: str
    client: str
    details: dict[str, Any]


def mask_client(client: str) -> str:
    """Shorten an IP for public display; the stored log keeps the full address.

    IPv4 keeps the first two octets, IPv6 the first three groups (the /48 site
    prefix). Anything else is not shown at all.
    """
    try:
        address = ipaddress.ip_address(client)
    except ValueError:
        return "anonymous"
    if address.version == 4:
        first, second, *_ = str(address).split(".")
        return f"{first}.{second}.x.x"
    groups = address.exploded.split(":")[:3]
    return ":".join(group.lstrip("0") or "0" for group in groups) + ":…"


class AuditLog:
    """Append-only audit trail: one append blob per day, one JSON line per event."""

    def __init__(self, container: ContainerClient) -> None:
        self._container = container

    def record(self, event: str, client: str, **details: Any) -> AuditEvent:
        entry = AuditEvent(
            timestamp=datetime.now(UTC), event=event, client=client, details=details
        )
        blob = self._container.get_blob_client(self._blob_name(entry.timestamp))
        try:
            blob.create_append_blob(if_none_match="*")
        except ResourceExistsError:
            pass
        blob.append_block((entry.model_dump_json() + "\n").encode())
        return entry

    def recent(self, limit: int = 50) -> list[AuditEvent]:
        blob = self._container.get_blob_client(self._blob_name(datetime.now(UTC)))
        try:
            lines = blob.download_blob().readall().decode().splitlines()
        except ResourceNotFoundError:
            return []
        return [AuditEvent(**json.loads(line)) for line in reversed(lines[-limit:])]

    @staticmethod
    def _blob_name(moment: datetime) -> str:
        return f"{moment:%Y/%m/%d}.jsonl"
