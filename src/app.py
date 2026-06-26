from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select

from admin.routes import router as admin_router
from api.conversation_routes import router as conversation_router
from api.speech_routes import router as speech_router
from auth.bootstrap import bootstrap_admin_users
from auth.routes import router as auth_router
from auth.security import SESSION_COOKIE_NAME, hash_token, is_past
from core import configure_logging, load_app_env
from database.models import AuthSession, User, UserRole
from database.session import get_session_factory

load_app_env()
configure_logging()

web_dir = Path(__file__).resolve().parent / "web"
web_static_dir = web_dir / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    bootstrap_admin_users()
    yield


app = FastAPI(title="V-VoiceRide API", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=web_static_dir), name="static")
app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(conversation_router)
app.include_router(speech_router)


@app.get("/")
def index(request: Request) -> Response:
    user = _current_user_from_request(request)
    if user is not None:
        if user.role == UserRole.ADMIN.value:
            return RedirectResponse("/admin", status_code=303)
        return RedirectResponse("/app", status_code=303)
    return FileResponse(web_dir / "index.html")


@app.get("/app")
def app_page(request: Request) -> Response:
    user = _current_user_from_request(request)
    if user is None:
        return RedirectResponse("/", status_code=303)
    if user.role != UserRole.USER.value:
        return RedirectResponse("/admin", status_code=303)
    return FileResponse(web_dir / "app.html")


@app.get("/admin")
def admin_page(request: Request) -> Response:
    user = _current_user_from_request(request)
    if user is None:
        return RedirectResponse("/", status_code=303)
    if user.role != UserRole.ADMIN.value:
        return RedirectResponse("/app", status_code=303)
    return FileResponse(web_dir / "admin.html")


def _current_user_from_request(request: Request) -> User | None:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if not token:
        return None

    db = get_session_factory()()
    try:
        auth_session = db.scalar(
            select(AuthSession).where(AuthSession.token_hash == hash_token(token))
        )
        if auth_session is None:
            return None
        if auth_session.revoked_at is not None or is_past(auth_session.expires_at):
            return None
        user = db.get(User, auth_session.user_id)
        if user is None or user.disabled_at is not None:
            return None
        return user
    finally:
        db.close()
