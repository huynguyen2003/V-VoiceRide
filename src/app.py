from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from api.conversation_routes import router as conversation_router
from api.speech_routes import router as speech_router
from core import configure_logging, load_app_env

load_app_env()
configure_logging()

app = FastAPI(title="V-VoiceRide API")
web_dir = Path(__file__).resolve().parent / "web"
web_static_dir = web_dir / "static"
app.mount("/static", StaticFiles(directory=web_static_dir), name="static")
app.include_router(conversation_router)
app.include_router(speech_router)


@app.get("/")
def index() -> FileResponse:
    return FileResponse(web_dir / "index.html")
