"""The relay's HTTP API (see companion/API.md).

No `from __future__ import annotations` here: FastAPI must resolve the
Annotated[..., Depends(...)] hints, which refer to functions defined inside
create_app().

Run locally:   mise run dev
In production: uvicorn relay.main:app --host 127.0.0.1 --port 8000 (systemd)
"""


import logging
import os
import time
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from relay.auth import PEOPLE, Identity, Role, identify, load_keys
from relay.models import UsagePayload, UsageRecord
from relay.store import UsageStore

log = logging.getLogger("relay")
bearer = HTTPBearer(auto_error=False)


def create_app(
    keys: Mapping[str, Identity] | None = None,
    data_dir: Path | None = None,
    production: bool | None = None,
) -> FastAPI:
    """Build the app. Anything not passed in is read from the environment at start-up."""
    if production is None:
        production = os.environ.get("RELAY_ENV", "development") == "production"

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.keys = dict(keys) if keys is not None else load_keys()
        directory = data_dir or Path(os.environ.get("RELAY_DATA_DIR", "data"))
        app.state.store = UsageStore(directory)
        log.info("relay ready: data in %s, production=%s", app.state.store.path, production)
        yield

    app = FastAPI(
        title="Protocoder relay",
        version="1",
        lifespan=lifespan,
        docs_url=None if production else "/docs",
        redoc_url=None,
        openapi_url=None if production else "/openapi.json",
    )

    @app.middleware("http")
    async def access_log(request: Request, call_next):
        response = await call_next(request)
        client = request.headers.get("CF-Connecting-IP") or (
            request.client.host if request.client else "-"
        )
        log.info("%s %s %s -> %d", client, request.method, request.url.path, response.status_code)
        return response

    def known_person(person: str) -> str:
        if person not in PEOPLE:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "unknown person")
        return person

    def caller(
        request: Request,
        credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    ) -> Identity:
        identity = identify(credentials.credentials, request.app.state.keys) if credentials else None
        if identity is None:
            raise HTTPException(
                status.HTTP_401_UNAUTHORIZED,
                "missing or unknown key",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return identity

    def require(identity: Identity, person: str, role: Role) -> None:
        if identity.person != person or identity.role != role:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "key not allowed here")

    @app.get("/healthz")
    def healthz() -> dict[str, bool]:
        return {"ok": True}

    @app.post("/v1/usage/{person}", status_code=status.HTTP_204_NO_CONTENT)
    def post_usage(
        payload: UsagePayload,
        request: Request,
        person: Annotated[str, Depends(known_person)],
        identity: Annotated[Identity, Depends(caller)],
    ) -> Response:
        require(identity, person, Role.WRITER)
        record = UsageRecord(**payload.model_dump(), updated_at=int(time.time()))
        request.app.state.store.put(person, record)
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @app.get("/v1/usage/{person}")
    def get_usage(
        request: Request,
        person: Annotated[str, Depends(known_person)],
        identity: Annotated[Identity, Depends(caller)],
    ) -> UsageRecord:
        require(identity, person, Role.BOARD)
        record = request.app.state.store.get(person)
        if record is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "no data yet")
        return record

    return app


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(name)s %(message)s")
app = create_app()
