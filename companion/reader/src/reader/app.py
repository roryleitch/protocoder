"""The reader's main loop: Keychain -> usage endpoint -> relay, every few minutes."""

from __future__ import annotations

import argparse
import logging
import random
import sys
import time
from typing import Callable

import httpx

from reader.config import Config, ConfigError, load_config
from reader.keychain import NotSignedInError, Token, read_token
from reader.relay_client import RelayError, post_usage
from reader.usage import RateLimited, TokenExpired, UsageError, fetch_usage, to_payload

log = logging.getLogger("reader")

BACKOFF_STEPS = (300, 600, 1200, 1800)  # seconds after the 1st, 2nd, 3rd, 4th+ 429
MAX_JITTER = 30


def backoff_delay(
    strikes: int, retry_after: float | None, rand: Callable[[], float] = random.random
) -> float:
    """Seconds to wait after `strikes` consecutive 429s (strikes >= 1)."""
    step = BACKOFF_STEPS[min(strikes, len(BACKOFF_STEPS)) - 1]
    if retry_after is not None:
        step = max(step, retry_after)
    return step + rand() * MAX_JITTER


class Reader:
    """One polling round at a time; keeps the 429 strike count between rounds."""

    def __init__(
        self,
        config: Config,
        client: httpx.Client,
        token_source: Callable[[], Token] = read_token,
        clock: Callable[[], float] = time.time,
        send: bool = True,
    ) -> None:
        self.config = config
        self.client = client
        self.token_source = token_source
        self.clock = clock
        self.send = send and bool(config.relay_url)
        self.strikes = 0

    def run_once(self) -> float:
        """Do one round; return how many seconds to sleep before the next."""
        normal = float(self.config.poll_seconds)
        try:
            token = self.token_source()
            raw = fetch_usage(self.client, token.access_token)
        except NotSignedInError as err:
            log.error("%s", err)
            return normal
        except TokenExpired:
            log.warning("token expired; waiting for Claude Code to refresh it")
            return normal
        except RateLimited as err:
            self.strikes += 1
            delay = backoff_delay(self.strikes, err.retry_after)
            log.warning("rate limited (strike %d); next try in %.0f s", self.strikes, delay)
            return delay
        except UsageError as err:
            log.warning("usage fetch failed: %s", err)
            return normal

        self.strikes = 0
        try:
            payload = to_payload(raw, now=int(self.clock()))
        except UsageError as err:
            log.error("couldn't understand the usage response: %s", err)
            return normal

        log.info(
            "5h %.1f%% (resets %s), 7d %.1f%%",
            payload["five_hour"],
            _fmt_time(payload["five_hour_resets_at"]),
            payload["seven_day"],
        )

        if self.send:
            try:
                post_usage(self.client, self.config, payload)
                log.info("sent to relay")
            except RelayError as err:
                log.warning("relay update failed: %s (will retry next round)", err)
        return normal


def _fmt_time(epoch: int | None) -> str:
    return time.strftime("%H:%M", time.localtime(epoch)) if epoch else "n/a"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="reader", description=__doc__)
    parser.add_argument("--once", action="store_true", help="do one round and exit")
    parser.add_argument("--dry-run", action="store_true", help="don't send to the relay")
    parser.add_argument("-v", "--verbose", action="store_true", help="debug logging")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    # httpx logs full request lines at INFO; keep it quiet so nothing sensitive leaks
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)

    try:
        config = load_config()
    except ConfigError as err:
        sys.exit(f"config error: {err}")
    if not config.relay_url:
        log.info("no relay configured; printing only")
    log.info("starting: %r", config)

    with httpx.Client(
        timeout=10.0, headers={"User-Agent": "protocoder-reader/0.1"}
    ) as client:
        reader = Reader(config, client, send=not args.dry_run)
        try:
            while True:
                delay = reader.run_once()
                if args.once:
                    return
                time.sleep(delay)
        except KeyboardInterrupt:
            log.info("stopped")
