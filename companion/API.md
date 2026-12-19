# Protocoder relay API (v1)

Base URL: `https://protocoder.stellardragon.net`

All bodies are JSON. All times are integer Unix epoch seconds (UTC).
Percentages are numbers from 0 to 100.

## People

`rory`, `luis`

## Authentication

Every request except `GET /healthz` must send:

    Authorization: Bearer <key>

Each person has two keys:

| Key    | Used by                 | Allowed                      |
|--------|-------------------------|------------------------------|
| writer | that person's Mac reader | `POST /v1/usage/{person}`   |
| board  | that person's CYD board  | `GET /v1/usage/{person}`    |

A key only works for its own person and role.

## Errors

| Status | Meaning                                   |
|--------|-------------------------------------------|
| 401    | Missing or unknown key                    |
| 403    | Valid key, but wrong person or wrong role |
| 404    | Unknown person, or no data yet            |
| 422    | Body failed validation                    |

## POST /v1/usage/{person}

Auth: that person's writer key.

Body:

```json
{
  "five_hour": 23.5,
  "five_hour_resets_at": 1766170800,
  "seven_day": 41.2,
  "seven_day_resets_at": 1766600000,
  "read_at": 1766160000
}
```

- `five_hour`, `seven_day`: 0 to 100.
- `*_resets_at`: may be `null` when no window is active.
- `read_at`: when the reader got the numbers from Anthropic.

Response: `204 No Content`.

## GET /v1/usage/{person}

Auth: that person's board key.

Response `200`:

```json
{
  "five_hour": 23.5,
  "five_hour_resets_at": 1766170800,
  "seven_day": 41.2,
  "seven_day_resets_at": 1766600000,
  "read_at": 1766160000,
  "updated_at": 1766160005
}
```

- `updated_at`: when the relay received the last POST.
- `404` if the relay has no data for that person yet.

## GET /healthz

No auth. Response `200`: `{"ok": true}`

## Board behaviour

- Poll every 30 seconds.
- If `now - updated_at > 1200` (20 minutes), show the offline face.
- If `now >= five_hour_resets_at`, treat `five_hour` as 0 until new data arrives.
- Trust a bundle of root CA certificates; do not pin one certificate
  (Cloudflare renews and can change its certificate).

## Versioning

Breaking changes go under `/v2/`. `/v1/` keeps working until both boards
are updated.
