# Deploy the relay on the miniserver (and switch the reader to it)

_Written 2026-12-19 for Rory. Covers Phases 6 and 7 of
[usage-api-plan.md](usage-api-plan.md), with the real names filled in._

| | |
|---|---|
| Public URL | `https://protocoder.stellardragon.net` |
| Relay listens on | `127.0.0.1:8000` on the miniserver (never exposed directly) |
| Tunnel target | `http://localhost:8000` |
| Code on the server | `/opt/protocoder/protocoder` (owned by the `protocoder` user) |
| Keys on the server | `/etc/protocoder/relay.env` |
| Service | `protocoder-relay` (systemd) |

## 0. On your Mac: push the code

The server clones from GitHub, so commit and push the `companion/` changes
(relay, tests, `API.md`, deploy files) to `main` first.

## 1. On the miniserver: check port 8000 is free

```bash
sudo ss -ltnp | grep ':8000 ' || echo "port 8000 is free"
```

If something else already uses 8000, pick another port (e.g. 8017) and use it
everywhere this guide says 8000: the service file's `--port`, the `curl`
checks and the tunnel target.

## 2. Create the service user and give it read access to the repo

```bash
sudo useradd --system --create-home --home-dir /opt/protocoder --shell /bin/bash protocoder
sudo -iu protocoder
ssh-keygen -t ed25519 -N "" -f ~/.ssh/id_ed25519 -C protocoder-miniserver
cat ~/.ssh/id_ed25519.pub
```

Add that public key as a **read-only deploy key** at
<https://github.com/roryleitch/protocoder/settings/keys> (title: `miniserver`,
leave "Allow write access" unticked). Then, still as `protocoder`:

```bash
ssh -o StrictHostKeyChecking=accept-new -T git@github.com
# expect: "Hi roryleitch/protocoder! You've successfully authenticated..."
```

## 3. Install mise, clone, build (still as `protocoder`)

```bash
curl https://mise.run | sh
echo 'eval "$(~/.local/bin/mise activate bash)"' >> ~/.bashrc
exec bash
git clone git@github.com:roryleitch/protocoder.git
cd protocoder/companion/relay
mise trust && mise install
uv sync --no-dev
mkdir -p data
mise run keys
exit
```

`mise run keys` prints four `KEY_...=` lines. Save them in your password
manager: you need them in step 4, your writer key in step 7, and Luis needs
their two. Don't reuse the local test keys from your Mac's `relay.env`.

## 4. Put the keys on the server

```bash
sudo install -d -m 755 /etc/protocoder
sudo install -m 600 /opt/protocoder/protocoder/companion/relay/deploy/relay.env.production.example /etc/protocoder/relay.env
sudoedit /etc/protocoder/relay.env
```

Make the file look like this, with your four new keys:

```bash
RELAY_ENV=production
RELAY_DATA_DIR=/opt/protocoder/protocoder/companion/relay/data
KEY_RORY_WRITER=<new key>
KEY_RORY_BOARD=<new key>
KEY_LUIS_WRITER=<new key>
KEY_LUIS_BOARD=<new key>
```

## 5. Install and start the service

```bash
sudo cp /opt/protocoder/protocoder/companion/relay/deploy/protocoder-relay.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now protocoder-relay
systemctl status protocoder-relay --no-pager
curl -s http://127.0.0.1:8000/healthz
```

Expect `active (running)` and `{"ok":true}`. If it fails, read the log:

```bash
journalctl -u protocoder-relay -n 50 --no-pager
```

`Set these to random keys...` means a key in `/etc/protocoder/relay.env` is
missing or too short; fix it and `sudo systemctl restart protocoder-relay`.

## 6. Cloudflare

1. Zero Trust → Networks → Tunnels → your tunnel → **Public hostnames** →
   Add: subdomain `protocoder`, domain `stellardragon.net`, type **HTTP**,
   URL **`localhost:8000`**.
2. stellardragon.net → Security settings → Bot traffic → turn **Bot Fight
   Mode off** (it can't be bypassed per hostname and would challenge the
   reader and the board).

Check from your Mac and from your phone on the IoT Wi-Fi:

```bash
curl -s https://protocoder.stellardragon.net/healthz
curl -s -o /dev/null -w "%{http_code}\n" https://protocoder.stellardragon.net/v1/usage/rory
```

Expect `{"ok":true}` and `401`.

## 7. On your Mac: point the reader at the server

Create `~/.config/protocoder/reader.toml`:

```toml
relay_url = "https://protocoder.stellardragon.net"
person = "rory"
writer_key = "<your new KEY_RORY_WRITER>"
poll_seconds = 300
```

```bash
chmod 600 ~/.config/protocoder/reader.toml
cd ~/Development/protocoder/companion/reader
mise run once
curl -s -H "Authorization: Bearer <your new KEY_RORY_BOARD>" https://protocoder.stellardragon.net/v1/usage/rory
```

Expect the log line `sent to relay`, then your usage as JSON.

## 8. On your Mac: run the reader in the background

Create `~/Library/LaunchAgents/net.protocoder.reader.plist`:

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

```bash
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.protocoder.reader.plist
tail -f ~/Library/Logs/protocoder-reader.log
```

If macOS asks whether `python` may use the Keychain item, choose **Always
Allow**. After a reboot, the relay's `updated_at` should keep moving.

To reload after changing the plist or the code:

```bash
launchctl bootout gui/$(id -u)/net.protocoder.reader
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.protocoder.reader.plist
```

## 9. Hand over to Luis

Send Luis, privately: `KEY_LUIS_WRITER`, `KEY_LUIS_BOARD`, the URL and
`companion/API.md`. His board polls `GET /v1/usage/luis` with the board key.

## Updating the relay later

```bash
sudo -iu protocoder
cd protocoder && git pull
cd companion/relay && uv sync --no-dev
exit
sudo systemctl restart protocoder-relay
```

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Cloudflare 502 / 1033 | Relay not running, or the tunnel points at the wrong port |
| HTML challenge page instead of JSON | Bot Fight Mode or a WAF rule is still on |
| 401 from the reader | Writer key in `reader.toml` doesn't match the server |
| 403 | Right key, wrong person or role (e.g. board key used to POST) |
| `rate limited` in the reader log | Normal after too many calls; it backs off up to 30 minutes |
