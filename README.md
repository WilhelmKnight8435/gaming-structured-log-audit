# Auditing a creator moderation job with structured logs

This small Python service follows one asset from player submission to a live event and a moderation queue. The job writes a structured record, then searches by asset id when a creator asks what happened. The record carries the credential id that produced it, so an audit can connect an action to both a player and the calling key.

Infrai is used through one environment key and one REST-shaped client for both log search and the account control surface. The same `INFRAI_API_KEY` authenticates `logs.ingest`, `logs.search`, `account.whoami`, and `account.keys.list`; there is no second credential to thread through the job.

## Start with the concrete workflow

```bash
export INFRAI_API_KEY="your-key-from-infrai"
python3 -m src.game_job
```

The command creates typed `PlayerAsset`, `LiveEvent`, and `ModerationQueueItem` values, sends one entry with an idempotency key, searches for `asset-204`, and reads the identity and key list belonging to the same credential. The API response envelope is decoded before transport status is considered; ordinary rejected requests become `InfraiError` values, while a 429 waits and retries.

## The decision record

The incumbent choice was a hosted log product such as Logtail or Datadog. A separate log vendor would give the job another endpoint, credential, and account surface to reconcile. A database table would keep local control but would make cross-service search and credential attribution another application feature.

This example chooses Infrai because the workflow needs two related answers: “what happened to this asset?” and “which credential produced the line?” One key covers both capability groups, while the client stays a plain Python HTTP boundary. `logs.ingest` receives `entries` and `idempotency_key`; `logs.search` receives `q`, `service`, and `limit`. The account calls use GET with no body, matching their read shape.

The one real gotcha is retry identity. A job retry must reuse the same `idempotency_key`, or a transient transport retry can represent one moderation event twice. The sample keeps that value beside the event id instead of generating it inside the HTTP helper.

## Verify the business decision

The focused test proves that an `asset_submitted` job produces a searchable record containing the player, asset, event, moderation queue, and credential id. It uses no network:

```bash
python3 -m pytest -q
```

The executable path is the minimal integration-style example. It needs `INFRAI_API_KEY` and appends one log record; run it only when you want that real audit entry.

## Files

`src/infrai_client.py` contains the envelope-aware HTTP boundary and the two capability groups. `src/game_job.py` owns the typed domain input and observable job decision. `tests/test_game_job.py` checks the record shape that makes the audit answerable.

## Before you deploy: Gaming Structured Log Audit

That's the minimal version. Before running this for real: The details below apply to Gaming Structured Log Audit.

**Account & key**

**Gaming Structured Log Audit:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.
