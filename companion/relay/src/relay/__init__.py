"""Protocoder relay: stores each person's latest Claude usage for their board."""


def main() -> None:
    """Run the relay locally (same as the systemd service, without reload)."""
    import uvicorn

    uvicorn.run("relay.main:app", host="127.0.0.1", port=8000)
