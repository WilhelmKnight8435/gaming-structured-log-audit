import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))

from src.game_job import JobRequest, LiveEvent, ModerationQueueItem, PlayerAsset, build_entries


def test_moderation_log_keeps_asset_event_and_credential_for_audit():
    job = JobRequest(
        PlayerAsset("p1", "asset-9", "video", "pending"),
        LiveEvent("e1", "p1", "asset-9", "asset_submitted"),
        ModerationQueueItem("asset-9", "creator-review", 1),
    )

    entry = build_entries(job, credential_id="key-7")[0]

    assert entry["context"] == {
        "player_id": "p1",
        "asset_id": "asset-9",
        "event_id": "e1",
        "queue": "creator-review",
        "credential_id": "key-7",
    }
