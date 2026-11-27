from dataclasses import asdict, dataclass
from typing import Any

from .infrai_client import infrai


@dataclass(frozen=True)
class PlayerAsset:
    player_id: str
    asset_id: str
    kind: str
    moderation_status: str


@dataclass(frozen=True)
class LiveEvent:
    event_id: str
    player_id: str
    asset_id: str
    event_type: str


@dataclass(frozen=True)
class ModerationQueueItem:
    asset_id: str
    queue: str
    priority: int


@dataclass(frozen=True)
class JobRequest:
    player: PlayerAsset
    event: LiveEvent
    moderation: ModerationQueueItem


def build_entries(request: JobRequest, credential_id: str) -> list[dict[str, Any]]:
    return [{
        "level": "info",
        "service": "creator-moderation-job",
        "message": "asset moderation queued",
        "context": {
            "player_id": request.player.player_id,
            "asset_id": request.player.asset_id,
            "event_id": request.event.event_id,
            "queue": request.moderation.queue,
            "credential_id": credential_id,
        },
    }]


def run_job(request: JobRequest, credential_id: str, idempotency_key: str) -> dict[str, Any]:
    """Append one traceable job record, then return the search query used for audit."""
    result = infrai.logs.ingest(
        entries=build_entries(request, credential_id),
        idempotency_key=idempotency_key,
    )
    return {"ingested": result, "audit_query": request.player.asset_id}


def search_asset(asset_id: str) -> dict[str, Any]:
    return infrai.logs.search(q=asset_id, service="creator-moderation-job", limit="20")


def account_snapshot() -> dict[str, Any]:
    return {"identity": infrai.account.whoami(), "keys": infrai.account.keys.list()}


if __name__ == "__main__":
    job = JobRequest(
        PlayerAsset("player-17", "asset-204", "avatar", "pending"),
        LiveEvent("event-88", "player-17", "asset-204", "asset_submitted"),
        ModerationQueueItem("asset-204", "creator-review", 2),
    )
    print(run_job(job, credential_id="runtime-key", idempotency_key="job-event-88"))
    print(search_asset("asset-204"))
    print(account_snapshot())
