# Protocoder usage API: plan for writing it in Python

_Written 2026-12-19 for Rory. Snapshot of the live plan doc (https://claude.ai/artifact/83SoRAiLpfpJhGktqvRC9B); the doc may be newer. Status 2026-12-20: Phases 0-6 are done; the relay is live at `https://protocoder.stellardragon.net`. The exact deploy and launchd commands are in [deploy-relay-miniserver.md](deploy-relay-miniserver.md)._

Your step-by-step route to writing Protocoder’s usage API yourself, in Python: a **reader** on each Mac and a **relay** on your Ubuntu miniserver, published through Cloudflare Tunnel. Each phase has tasks, hints (not finished code), what you’ll learn and a checkpoint to pass before moving on.

## What you’re building

```
Mac (Rory, Luis)                       Miniserver (Ubuntu)                     CYD board (IoT Wi-Fi)
READER                                 RELAY (FastAPI)                       
reads token from Keychain   ─HTTPS──▶  Cloudflare Tunnel → 127.0.0.1:8000  ◀─HTTPS─ polls every ~30 s
polls /api/oauth/usage every 5 min      stores latest usage per person          GET /v1/usage/{person}
POST /v1/usage/{person}                 data/usage.json
```

- **Reader** runs on each Mac as a launchd agent. It reads the Claude Code token from the macOS Keychain, asks the undocumented usage endpoint for the numbers and posts only those numbers to the relay. The token never leaves the Mac.
- **Relay** runs on the miniserver, listening only on `127.0.0.1:8000`. Your existing Cloudflare Tunnel gets a new public hostname that points at it. No inbound ports, no Cloudflare Access: the relay’s own per-person keys decide who can read and write.
- The relay’s GET response is the **contract with the firmware**, so Luis agrees it before any board code is written.

## The stack

| Part | Choice | Why |
| --- | --- | --- |
| Python | 3.15, pinned in `.python-version` | Modern typing, `tomllib` built in, easy for uv to install on Ubuntu and macOS. |
| Tool versions and tasks | **mise** | Pins Python and uv versions on both Macs and the miniserver; `mise run test` style tasks. |
| Packages and lockfile | **uv** | Fast installs, `uv.lock` gives identical package versions everywhere. |
| Reader HTTP client | **httpx** | Timeouts by default, clean errors, easy to mock with **respx**. |
| Relay web framework | **FastAPI** + Pydantic, served by **uvicorn** | Validation from type hints, `TestClient` for tests, `Depends` for auth. |
| Relay storage | dict in memory, saved to `data/usage.json` | Survives restarts, nothing extra to run. Only the latest value matters. |
| Tests | **pytest** (+ respx) | Same runner for both programs. |
| Publishing | **Cloudflare Tunnel**, new hostname on your existing tunnel, no Access | Already running on the miniserver; Cloudflare does HTTPS. |
| Running for good | **launchd** on the Macs, **systemd** on the miniserver | The native service managers on each OS. |
| Repo layout | `companion/reader/`, `companion/relay/`, `companion/API.md` | Two independent projects that share only the JSON shape. |

## Phase 0: Set up the projects (≈45 min)

1. Install mise and hook it into zsh, then open a new terminal:

```bash
brew install mise
echo 'eval "$(mise activate zsh)"' >> ~/.zshrc
```

2. In the repo, create `companion/reader/` and `companion/relay/`.
3. Create `companion/reader/mise.toml`:

```yaml
[tools]
python = "3.15"
uv = "latest"

[settings]
python.uv_venv_auto = "source"

[tasks.test]
run = "uv run pytest"

[tasks.run]
run = "uv run python -m reader"
```

4. Create `companion/relay/mise.toml`:

```yaml
[tools]
python = "3.15"
uv = "latest"

[settings]
python.uv_venv_auto = "source"

[env]
_.file = "relay.env"

[tasks.test]
run = "uv run pytest"

[tasks.dev]
run = "uv run fastapi dev src/relay/main.py"
```

5. Create `companion/relay/relay.env.example` (committed), then copy it to `relay.env` (ignored) and put real random keys in the copy:

```bash
RELAY_ENV=development
KEY_RORY_WRITER=change-me
KEY_RORY_BOARD=change-me
KEY_LUIS_WRITER=change-me
KEY_LUIS_BOARD=change-me
```

6. Create `companion/.gitignore`:

```gitignore
.venv/
__pycache__/
*.pyc
.pytest_cache/
*.env
config.toml
reader.toml
data/
```

7. In each folder, install the tools, create the project and add packages:

```bash
# companion/reader
mise trust && mise install
uv init --python 3.15
uv add httpx
uv add --dev pytest respx

# companion/relay
mise trust && mise install
uv init --python 3.15
uv add "fastapi[standard]"
uv add --dev pytest
```

**Checkpoint:** `mise run test` runs (with zero tests) in both folders, and `which python` inside each folder points into its `.venv`.

## Phase 1: Explore the usage endpoint by hand (≈1 hour)

Goal: see the real data before writing code around it. The endpoint is **undocumented** and can change, so trust what you see over any write-up.

**Shortcut:** `companion/reader/scripts/explore_usage.py` does steps 2–5 for you without ever printing the token. From `companion/reader/`:

```bash
python3 scripts/explore_usage.py --save     # check token, call endpoint once, save fixture
python3 scripts/explore_usage.py --expiry-only   # daily: has the token been refreshed?
```

1. Make sure Claude Code is installed and signed in on your Mac (`claude`, then `/login`).
2. Read the stored credentials: `security find-generic-password -s "Claude Code-credentials" -w`. Expect JSON with a `claudeAiOauth` object holding `accessToken`, `refreshToken` and `expiresAt` (milliseconds). **Never paste, commit or log this.**
3. Call the endpoint with curl: `GET https://api.anthropic.com/api/oauth/usage` with `Authorization: Bearer <accessToken>` and `anthropic-beta: oauth-2025-04-20`.
4. Record the shape. Expect `five_hour` and `seven_day` objects with `utilization` and `resets_at`. Check: is `utilization` 0–100 or 0–1? Is `resets_at` ISO-8601 or epoch? What does a reset window look like (null, missing)?
5. Note `expiresAt` and check again tomorrow. **Key risk:** you mostly use the desktop app, not Claude Code. Find out whether the token stays fresh if you don’t run Claude Code. The reader will **not** refresh it itself (refresh tokens can rotate and log Claude Code out). If it expires, the fix is a scheduled `claude -p "hi"` once a day, or simply opening Claude Code now and then.

**Checkpoint:** an anonymised example response saved as `companion/reader/tests/fixtures/usage_example.json`.

**Learn:** bearer auth and headers, the macOS Keychain, OAuth access vs refresh tokens.

## Phase 2: Reader v1, print the usage (≈2–3 hours)

Goal: `uv run python -m reader` prints your 5-hour usage every 5 minutes.

**Done for you:** the reader is written in `companion/reader/src/reader/` (`app.py`, `keychain.py`, `usage.py`, `config.py`, `relay_client.py`) with tests in `companion/reader/tests/`. It also covers Phase 5: with no `reader.toml` it only prints; with one, it posts to the relay. Read it through as the reference for the bullets below, then run `mise run test` and `uv run python -m reader --once`.

Suggested layout: `reader/__main__.py` (the loop), `reader/keychain.py`, `reader/usage.py`, `tests/`.

- `read_token() -> str` in `keychain.py`: `subprocess.run(["security", "find-generic-password", "-s", "Claude Code-credentials", "-w"], capture_output=True, text=True, check=True)`, then `json.loads` and return the access token. Raise your own `NotSignedInError` with a helpful message if it fails.
- `fetch_usage(client: httpx.Client, token: str) -> dict` in `usage.py`: one GET. Create the client once with `httpx.Client(timeout=10)`. Map status codes: 200 → data; 401 → raise `TokenExpired` (re-read the Keychain next round); 429 → raise `RateLimited`; anything else → log and retry next round.
- `to_payload(raw: dict, now: int) -> dict`: turn the raw response into **your** shape, every time as integer epoch seconds: `{"five_hour": 23.5, "five_hour_resets_at": 1766170800, "seven_day": 41.2, "seven_day_resets_at": 1766600000, "read_at": 1766160000}`. All parsing of Anthropic’s format lives here, so a format change touches one function.
- `main()`: loop with `time.sleep`, catching the errors above.

Polling rules:

- Every **5 minutes**, never faster.
- On 429, back off 5 → 10 → 20 → 30 minutes (cap) plus up to 30 s of random jitter; reset after a success.
- Use the `logging` module with timestamps. Log status codes and timings, **never** the token.

**Tests:** `to_payload` against your fixture; missing `five_hour`; a `resets_at` in the past. Mock the Keychain with `monkeypatch` on `subprocess.run`, and the endpoint with `respx` (`respx.get(URL).mock(return_value=httpx.Response(429))`), so tests never touch the real Keychain or network.

**Checkpoint:** runs for 30 minutes while you use Claude; the 5-hour number rises and there are no 429s.

**Learn:** `subprocess`, custom exceptions, backoff with jitter, mocking.

## Phase 3: Write the API contract (≈1 hour)

Create `companion/API.md` with the content below and **send it to Luis**; the firmware depends on it. Make the four real keys with `python -c "import secrets; print(secrets.token_urlsafe(32))"`.

````markdown
# Protocoder relay API (v1)

Base URL: `https://protocoder.<your-domain>`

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
````

**Checkpoint:** Luis has read `API.md` and agreed the GET response.

## Phase 4: Relay v1, on your Mac (≈3–4 hours)

Goal: `mise run dev` serves the relay at `http://127.0.0.1:8000`.

Suggested layout (uv's `src/` layout): `src/relay/main.py` (app and routes), `src/relay/auth.py`, `src/relay/store.py`, `src/relay/models.py`, `tests/`.

- `models.py`: a Pydantic `UsagePayload` with `Field(ge=0, le=100)` on the percentages and `int | None` for the reset times. FastAPI then returns `422` for bad input by itself.
- `auth.py`: at start-up, read `KEY_RORY_WRITER`, `KEY_RORY_BOARD`, `KEY_LUIS_WRITER` and `KEY_LUIS_BOARD` from the environment (mise loads them from `relay.env` locally; systemd loads them on the miniserver) into a map `key → (person, role)`. A dependency reads the bearer token with FastAPI’s `HTTPBearer`, compares it against each key with `hmac.compare_digest`, and returns `(person, role)` or raises `401`. Each route checks the path’s person and the role, raising `403` on a mismatch.
- `store.py`: a small class holding a dict. After each write, save to `data/usage.json` by writing a temp file and calling `os.replace`, so a crash never leaves half a file. Load it at start-up. Take the data folder from an env var `RELAY_DATA_DIR` (default `data`).
- `main.py`: create the app with `docs_url=None, redoc_url=None` when `RELAY_ENV=production`, because nothing sits in front of it on the internet.

**Tests** with `TestClient`: POST then GET round-trip; missing key → 401; wrong key → 401; Rory’s board key reading `luis` → 403; board key trying to POST → 403; percentage 150 → 422; a new store loaded from the saved file has the data.

**Checkpoint:** all tests pass, and `curl` against the local relay works.

**Learn:** REST design, authentication vs authorisation, dependency injection, atomic writes.

## Phase 5: Connect reader to relay (≈1 hour)

1. Create `companion/reader/reader.example.toml` (committed, placeholders only):

```toml
# Copy to ~/.config/protocoder/reader.toml and fill in.
relay_url = "http://127.0.0.1:8000"
person = "rory"
writer_key = "paste-your-writer-key-here"
poll_seconds = 300
```

2. Copy it to your real config and lock it down:

```bash
mkdir -p ~/.config/protocoder
cp companion/reader/reader.example.toml ~/.config/protocoder/reader.toml
chmod 600 ~/.config/protocoder/reader.toml
```

Then put your real writer key in it. The reader loads it with `tomllib`.

3. After each successful read, POST the payload to `{relay_url}/v1/usage/{person}` with `Authorization: Bearer <writer_key>`. If the relay is unreachable, log it and try next round. Don’t queue old readings; only the newest matters.

**Checkpoint:** reader on your Mac → relay on your Mac → `curl` GET with the board key shows your live usage.

## Phase 6: Deploy the relay on the miniserver (≈2 hours)

1. **Service user.** Create a system user whose home is `/opt/protocoder`. mise and uv put Python inside that home, and the service can then read it:

```bash
sudo useradd --system --create-home --home-dir /opt/protocoder --shell /bin/bash protocoder
```

2. **Install and build as that user.** The repo is private, so first add a read-only **deploy key** for the miniserver on GitHub (repo Settings → Deploy keys) and clone over SSH:

```bash
sudo -iu protocoder
curl https://mise.run | sh
echo 'eval "$(~/.local/bin/mise activate bash)"' >> ~/.bashrc
exec bash
git clone git@github.com:roryleitch/protocoder.git
cd protocoder/companion/relay
touch relay.env            # mise.toml expects it; real keys live in /etc
mise trust && mise install
uv sync --no-dev
mkdir -p data
exit
```

3. **Secrets.** Create the folder, then `/etc/protocoder/relay.env` with your real keys:

```bash
sudo install -d -m 755 /etc/protocoder
sudoedit /etc/protocoder/relay.env
sudo chmod 600 /etc/protocoder/relay.env
```

```bash
RELAY_ENV=production
RELAY_DATA_DIR=/opt/protocoder/protocoder/companion/relay/data
KEY_RORY_WRITER=paste-real-key
KEY_RORY_BOARD=paste-real-key
KEY_LUIS_WRITER=paste-real-key
KEY_LUIS_BOARD=paste-real-key
```

4. **systemd service.** Create `/etc/systemd/system/protocoder-relay.service` (systemd doesn’t load your shell, so it runs the project’s own uvicorn, not mise):

```ini
[Unit]
Description=Protocoder usage relay
After=network-online.target
Wants=network-online.target

[Service]
User=protocoder
Group=protocoder
WorkingDirectory=/opt/protocoder/protocoder/companion/relay
EnvironmentFile=/etc/protocoder/relay.env
ExecStart=/opt/protocoder/protocoder/companion/relay/.venv/bin/uvicorn relay.main:app --host 127.0.0.1 --port 8000
Restart=on-failure
RestartSec=5
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/opt/protocoder/protocoder/companion/relay/data

[Install]
WantedBy=multi-user.target
```

Then start it and check it locally:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now protocoder-relay
curl http://127.0.0.1:8000/healthz
journalctl -u protocoder-relay -f   # logs
```

5. **Add the hostname to your existing tunnel.** In the Cloudflare dashboard (Zero Trust → Networks → Tunnels → your tunnel → Public hostnames) add `protocoder.<your-domain>` → `http://localhost:8000`. Your `cloudflared` runs as a normal system service, so `localhost` reaches the relay directly. If the tunnel is managed from a local `config.yml` instead, add this rule to its `ingress:` list above the catch-all line, then `sudo systemctl restart cloudflared`:

```yaml
  - hostname: protocoder.<your-domain>
    service: http://localhost:8000
```

6. **Turn Bot Fight Mode off** for the domain (Security settings → Bot traffic). Cloudflare says it [may challenge API traffic and can’t be skipped with WAF rules](https://developers.cloudflare.com/bots/get-started/bot-fight-mode/), which would break the reader and the board. Check no other WAF or challenge rule matches the hostname.
7. **Real client IPs:** requests arrive from `cloudflared` on localhost, so log the `CF-Connecting-IP` header rather than the socket address.
8. **Firewall:** nothing to open. Port 8000 stays private to the server.
9. **Updating later:** `sudo -iu protocoder`, `cd protocoder && git pull`, `cd companion/relay && uv sync --no-dev`, `exit`, then `sudo systemctl restart protocoder-relay`.

**Checkpoint:** from your phone on the **IoT Wi-Fi**, `https://protocoder.<your-domain>/healthz` loads, and `GET /v1/usage/rory` with no key returns 401. Point your Mac reader at the public URL. Then test from the CYD early with a tiny sketch that GETs `/healthz`, since an ESP32 is the client Cloudflare is most likely to treat differently.

**Learn:** systemd, Cloudflare Tunnel ingress, secrets on a server, why auth lives in the app when nothing sits in front.

## Phase 7: Run the reader by itself (≈1 hour)

1. Create `~/Library/LaunchAgents/net.protocoder.reader.plist` (launchd has a minimal `PATH`, so call `security` as `/usr/bin/security` in your code):

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>net.protocoder.reader</string>
    <key>ProgramArguments</key>
    <array>
        <string>/Users/roryleitch/Development/protocoder/companion/reader/.venv/bin/python</string>
        <string>-m</string>
        <string>reader</string>
    </array>
    <key>WorkingDirectory</key>
    <string>/Users/roryleitch/Development/protocoder/companion/reader</string>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>/Users/roryleitch/Library/Logs/protocoder-reader.log</string>
    <key>StandardErrorPath</key>
    <string>/Users/roryleitch/Library/Logs/protocoder-reader.log</string>
</dict>
</plist>
```

2. Commit a copy as `companion/reader/launchd.example.plist` with `roryleitch` replaced by `YOUR-USERNAME`, for Luis.
3. Load it, and reload after changes:

```bash
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.protocoder.reader.plist
# after editing the plist or the code:
launchctl bootout gui/$(id -u)/net.protocoder.reader
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.protocoder.reader.plist
tail -f ~/Library/Logs/protocoder-reader.log
```

The first Keychain read from the agent may show an “allow access” prompt; choose **Always Allow**.

**Checkpoint:** reboot, touch nothing, and the relay’s `updated_at` keeps moving.

## Phase 8: Hand over and polish

- Give Luis the board URL, their board key, their writer key and `API.md`, plus a short guide for running their own reader (Phases 0, 1, 5 and 7).
- **Board certificates:** the board sees Cloudflare’s certificate, which Cloudflare renews and can issue from several authorities. Don’t pin one certificate; give the board a small bundle of root certificates (or the ESP32 core’s built-in bundle).
- Polish, in order of value: a `mise run status` task that prints what the relay holds; an alert to yourself if a reader goes quiet for an hour; history in SQLite later, if the customiser website wants graphs.

## Risks

- The usage endpoint is **undocumented** and could change or vanish; keeping all parsing in `to_payload` limits the damage.
- Using it is a grey area in Anthropic’s terms; keeping the token on your Mac keeps the risk small.
- The token may expire if Claude Code isn’t run (Phase 1, step 5).
- With no Cloudflare Access, the keys are the only protection: keep them out of git and rotate one if it leaks.

## Further reading

- Project notes: `memory/rory/research/cyd-build-plan.md` and `memory/rory/research/claude-usage-data.md`.
- [mise Python cookbook](https://mise.jdx.dev/mise-cookbook/python.html) for the mise + uv setup.
- [Reverse-engineering Claude Code’s OAuth and usage API](https://apoorva87.github.io/RevEng101/UsageDashboard/Claude/docs/claude_oauth_guide.html) (community write-up; check against what you see).
- FastAPI tutorial (fastapi.tiangolo.com/tutorial), httpx and respx docs, uv docs (docs.astral.sh/uv).
