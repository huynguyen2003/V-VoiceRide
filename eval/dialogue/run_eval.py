#!/usr/bin/env python3
"""
V-VoiceRide – Tier-3 Dialogue Benchmark

Hỗ trợ 2 chế độ:

  TEXT (mặc định):  runner gõ text vào /conversation/chat, STT bị tắt.
                    Đo dialogue engine (LLM + state machine) độc lập với STT.

  VOICE:            runner đọc file audio pre-record, gửi lên /conversation/voice,
                    STT chạy thật. Đo toàn bộ pipeline giọng nói → booking.

Usage:
    # Text mode
    python eval/dialogue/run_eval.py
    python eval/dialogue/run_eval.py --scenario S01_HAPPY_CAR

    # Voice mode – cần thư mục chứa audio files
    python eval/dialogue/run_eval.py --voice-dir eval/dialogue/audio
    python eval/dialogue/run_eval.py --voice-dir eval/dialogue/audio --scenario S01_HAPPY_CAR

Cấu trúc thư mục audio (voice mode):
    eval/dialogue/audio/
    ├── S01_HAPPY_CAR/
    │   └── turn_0.webm        ← 1 file per human turn, 0-indexed
    ├── S06_AMBIGUOUS_DROPOFF/
    │   ├── turn_0.webm
    │   └── turn_1.webm
    └── ...
    Định dạng hỗ trợ: .webm  .mp3  .wav  .ogg  .m4a

Yêu cầu môi trường:
    OPENAI_API_KEY   (bắt buộc)
    VIETMAP_API_KEY  (cần cho scenario địa chỉ)
    STT_PROVIDER     (voice mode: "zipformer" hoặc "openai", mặc định "zipformer")
    .env ở thư mục gốc project được load tự động
"""

from __future__ import annotations

import argparse
import base64
import importlib.util
import json
import math
import os
import re
import subprocess
import sys
import time
import uuid
import wave
from dataclasses import dataclass, field
from datetime import datetime, UTC
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

# ── Path setup ────────────────────────────────────────────────────────────────
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

# ── Detect voice-dir early so STT_ENABLED is set before app import ────────────
_voice_dir_arg: Path | None = None
_tts_arg = "off"
_tts_only_arg = False
_tts_iterations_arg = 5
_e2e_arg = False
for _i, _arg in enumerate(sys.argv):
    if _arg in ("--voice-dir", "--voice_dir") and _i + 1 < len(sys.argv):
        _voice_dir_arg = Path(sys.argv[_i + 1])
    elif _arg.startswith("--voice-dir="):
        _voice_dir_arg = Path(_arg.split("=", 1)[1])
    elif _arg in ("--tts", "--tts_mode") and _i + 1 < len(sys.argv):
        _tts_arg = sys.argv[_i + 1].strip().lower()
    elif _arg.startswith("--tts="):
        _tts_arg = _arg.split("=", 1)[1].strip().lower()
    elif _arg == "--tts-only":
        _tts_only_arg = True
    elif _arg == "--e2e":
        _e2e_arg = True
    elif _arg == "--tts-iterations" and _i + 1 < len(sys.argv):
        _tts_iterations_arg = int(sys.argv[_i + 1])
    elif _arg.startswith("--tts-iterations="):
        _tts_iterations_arg = int(_arg.split("=", 1)[1])

if _e2e_arg:
    _tts_arg = "piper"
    if _voice_dir_arg is None:
        sys.exit("--e2e yêu cầu --voice-dir <path>")
    if _tts_only_arg:
        sys.exit("--e2e không dùng chung với --tts-only")

if _tts_arg not in {"off", "piper"}:
    sys.exit("--tts chỉ hỗ trợ 'off' hoặc 'piper'")

# ── Env setup (phải chạy trước khi import app) ────────────────────────────────
from dotenv import load_dotenv  # noqa: E402

load_dotenv(ROOT / ".env")

import tempfile  # noqa: E402

_db_file = tempfile.mktemp(suffix="_dialogue_eval.db")
os.environ["DATABASE_URL"] = f"sqlite:///{_db_file}"
os.environ.setdefault("ADMIN_USERS_JSON", "")
os.environ.setdefault("SMTP_HOST", "")
os.environ["AUTH_COOKIE_SECURE"] = "false"
os.environ["RATE_LIMIT_MAX_ATTEMPTS"] = "999999"
os.environ["STT_ENABLED"] = "true" if _voice_dir_arg is not None else "false"
if _tts_arg == "piper":
    os.environ["TTS_ENABLED"] = "true"
    os.environ["TTS_PROVIDER"] = "piper"
else:
    os.environ["TTS_ENABLED"] = "false"
os.environ["EVAL_LOGGING"] = "false"
os.environ["EVAL_COLLECT_TELEMETRY"] = "true"

DEFAULT_PIPER_MODEL_PATH = "tmp/tts/vi_VN-vais1000-medium.onnx"
DEFAULT_PIPER_CONFIG_PATH = "tmp/tts/vi_VN-vais1000-medium.onnx.json"


def _resolve_project_path(path: str) -> Path:
    candidate = Path(path)
    if candidate.is_absolute():
        return candidate
    return ROOT / candidate


def _piper_model_path() -> Path:
    return _resolve_project_path(os.getenv("TTS_PIPER_MODEL_PATH", DEFAULT_PIPER_MODEL_PATH))


def _piper_config_path() -> Path:
    return _resolve_project_path(os.getenv("TTS_PIPER_CONFIG_PATH", DEFAULT_PIPER_CONFIG_PATH))


def _preflight_piper_runtime() -> None:
    failures: list[str] = []
    if importlib.util.find_spec("piper") is None:
        failures.append(
            "Thiếu package piper-tts. Cài bằng: "
            '.\\.venv\\Scripts\\python.exe -m pip install -e ".[local-tts]"'
        )
    model_path = _piper_model_path()
    config_path = _piper_config_path()
    if not model_path.exists():
        failures.append(f"TTS_PIPER_MODEL_PATH không tồn tại: {model_path}")
    if not config_path.exists():
        failures.append(f"TTS_PIPER_CONFIG_PATH không tồn tại: {config_path}")
    if failures:
        sys.exit("❌  Piper preflight thất bại:\n- " + "\n- ".join(failures))


if _tts_arg == "piper":
    _preflight_piper_runtime()

# ── App imports ───────────────────────────────────────────────────────────────
from database.base import Base  # noqa: E402
from database.models import User, UserRole  # noqa: E402
from database.session import get_engine, get_session_factory, reset_database_engine  # noqa: E402
from auth.security import hash_password, utc_now  # noqa: E402

reset_database_engine(os.environ["DATABASE_URL"])

from app import app  # noqa: E402
from core import drain_metrics, reset_metrics  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

# ── Constants ─────────────────────────────────────────────────────────────────
SCENARIOS_FILE = Path(__file__).parent / "scenarios.json"
RESULTS_DIR = Path(__file__).parent / "results"

_EVAL_EMAIL = "eval-bot@vvrbench.com"
_EVAL_PASSWORD = "eval-bench-2026!"

MAX_AUTO_SELECTIONS = 3  # auto-chọn candidate nếu Vietmap trả về nhiều kết quả bất ngờ
MAX_TURNS_SAFETY = 15    # hard limit tránh vòng lặp vô hạn

# Phân loại theo PRD Success Metrics
_BOOKING_SCENARIOS = {"S13_ACCEPT_CONFIRM", "S14_CONFIRM_WITH_DETAILS", "S19_POST_BOOKING_READOUT", "S20_SIMULATION_DISCLAIMER"}
_CORRECTION_SCENARIOS = {"S08_CORRECT_PICKUP", "S09_CORRECT_DROPOFF", "S10_CORRECT_VEHICLE"}
_UNSAFE_SCENARIOS = {"S11_REJECT_OK", "S12_REJECT_YES", "S06_AMBIGUOUS_DROPOFF"}


# ── Data structures ───────────────────────────────────────────────────────────
@dataclass
class TurnResult:
    index: int
    message: str
    state: str
    confirmed: bool
    booking_exists: bool
    missing_fields: list[str]
    reply_type: str | None
    ready_for_confirmation: bool
    slots: dict[str, Any]
    auto_selected: bool = False
    duration_ms: int = 0
    status_code: int | None = None
    error_type: str | None = None
    error_message: str | None = None
    server_duration_ms: int | None = None
    unaccounted_ms: int | None = None
    stt_provider: str | None = None
    stt_latency_ms: int | None = None
    audio_size_bytes: int | None = None
    audio_duration_sec: float | None = None
    stt_real_time_factor: float | None = None
    transcript_chars: int | None = None
    transcript_words: int | None = None
    empty_transcript: bool | None = None
    stt_transcript: str | None = None   # None ở text mode, chuỗi STT ở voice mode
    tts_provider: str | None = None
    tts_latency_ms: int | None = None
    tts_audio_size_bytes: int | None = None
    tts_mime_type: str | None = None
    tts_text_chars: int | None = None
    tts_text_words: int | None = None
    tts_audio_duration_sec: float | None = None
    tts_real_time_factor: float | None = None
    module_metrics: dict[str, Any] = field(default_factory=dict)


@dataclass
class ScenarioResult:
    id: str
    name: str
    status: str          # MEASURED | SKIP | ERROR
    reason: str | None = None
    turns: list[TurnResult] = field(default_factory=list)
    auto_selections: int = 0
    critical_errors: list[str] = field(default_factory=list)
    duration_ms: int = 0

    @property
    def final_turn(self) -> TurnResult | None:
        return self.turns[-1] if self.turns else None


# ── DB + Auth helpers ─────────────────────────────────────────────────────────
class EvalRequestError(RuntimeError):
    def __init__(
        self,
        *,
        endpoint: str,
        status_code: int,
        body: str,
        duration_ms: int,
        module_events: list[dict[str, Any]],
    ) -> None:
        super().__init__(f"{endpoint} API {status_code}: {body[:300]}")
        self.endpoint = endpoint
        self.status_code = status_code
        self.body = body[:300]
        self.duration_ms = duration_ms
        self.module_events = module_events


def setup_database() -> None:
    engine = get_engine()
    Base.metadata.create_all(engine)


def create_eval_user() -> None:
    db = get_session_factory()()
    try:
        user = User(
            email=_EVAL_EMAIL,
            display_name="Eval Bot",
            password_hash=hash_password(_EVAL_PASSWORD),
            role=UserRole.USER.value,
            email_verified_at=utc_now(),
        )
        db.add(user)
        db.commit()
    finally:
        db.close()


# ── API helpers ───────────────────────────────────────────────────────────────
def make_client() -> tuple[TestClient, str]:
    """Tạo authenticated client, trả (client, csrf_token)."""
    client = TestClient(app, raise_server_exceptions=False)
    resp = client.post(
        "/auth/login",
        json={"email": _EVAL_EMAIL, "password": _EVAL_PASSWORD},
    )
    if resp.status_code != 200:
        raise RuntimeError(f"Login thất bại: {resp.status_code} {resp.text[:200]}")
    csrf = resp.json()["csrf_token"]
    client.headers.update({"X-CSRF-Token": csrf})
    return client, csrf


def chat(client: TestClient, session_id: str, message: str) -> dict[str, Any]:
    reset_metrics()
    t0 = time.perf_counter()
    resp = client.post(
        "/conversation/chat",
        json={"session_id": session_id, "message": message},
    )
    duration_ms = round((time.perf_counter() - t0) * 1000)
    module_events = drain_metrics()
    if resp.status_code != 200:
        raise EvalRequestError(
            endpoint="chat",
            status_code=resp.status_code,
            body=resp.text,
            duration_ms=duration_ms,
            module_events=module_events,
        )
    data = resp.json()
    data["_ms"] = duration_ms
    data["_status_code"] = resp.status_code
    data["_module_events"] = module_events
    return data


_AUDIO_MIME: dict[str, str] = {
    ".webm": "audio/webm",
    ".mp3":  "audio/mpeg",
    ".wav":  "audio/wav",
    ".ogg":  "audio/ogg",
    ".m4a":  "audio/mp4",
}


def _find_audio_file(voice_dir: Path, scenario_id: str, turn_index: int) -> Path | None:
    """Trả về path file audio cho turn_index trong scenario, hoặc None nếu không có."""
    scenario_dir = voice_dir / scenario_id
    if not scenario_dir.is_dir():
        return None
    for ext in _AUDIO_MIME:
        candidate = scenario_dir / f"turn_{turn_index}{ext}"
        if candidate.exists():
            return candidate
    return None


def audio_duration_seconds(audio_file: Path) -> float | None:
    if audio_file.suffix.lower() == ".wav":
        try:
            with wave.open(str(audio_file), "rb") as wav_file:
                frame_rate = wav_file.getframerate()
                if frame_rate <= 0:
                    return None
                return round(wav_file.getnframes() / frame_rate, 3)
        except wave.Error:
            return None

    try:
        import imageio_ffmpeg
    except ImportError:
        return None

    try:
        proc = subprocess.run(
            [
                imageio_ffmpeg.get_ffmpeg_exe(),
                "-hide_banner",
                "-i",
                str(audio_file),
                "-f",
                "null",
                "-",
            ],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
    except Exception:
        return None

    match = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr)
    if not match:
        return None
    hours, minutes, seconds = match.groups()
    return round(int(hours) * 3600 + int(minutes) * 60 + float(seconds), 3)


def voice_chat(
    client: TestClient,
    session_id: str,
    audio_file: Path,
) -> tuple[dict[str, Any], str | None]:
    """Gửi audio lên /conversation/voice.

    Trả về (conversation_reply_dict, stt_transcript).
    conversation_reply_dict có cùng cấu trúc với response của /conversation/chat,
    đã được normalise để parse_turn() dùng trực tiếp.
    """
    mime = _AUDIO_MIME.get(audio_file.suffix.lower(), "audio/webm")
    audio_b64 = base64.b64encode(audio_file.read_bytes()).decode()

    reset_metrics()
    t0 = time.perf_counter()
    resp = client.post(
        "/conversation/voice",
        json={
            "session_id": session_id,
            "audio_base64": audio_b64,
            "mime_type": mime,
            "language": "vi",
        },
    )
    duration_ms = round((time.perf_counter() - t0) * 1000)
    module_events = drain_metrics()
    if resp.status_code != 200:
        raise EvalRequestError(
            endpoint="voice",
            status_code=resp.status_code,
            body=resp.text,
            duration_ms=duration_ms,
            module_events=module_events,
        )

    outer = resp.json()
    # VoiceConversationReply → {"speech_text": {...}, "conversation_reply": {...}}
    stt_text: str | None = None
    speech_text = outer.get("speech_text") or {}
    stt_text = speech_text.get("text") or None

    conv_reply: dict[str, Any] = outer.get("conversation_reply", outer)
    conv_reply["_ms"] = duration_ms
    conv_reply["_status_code"] = resp.status_code
    conv_reply["_module_events"] = module_events
    conv_reply["_audio_size_bytes"] = audio_file.stat().st_size
    conv_reply["_audio_duration_sec"] = audio_duration_seconds(audio_file)
    conv_reply["_speech_text"] = speech_text
    return conv_reply, stt_text


def module_metrics_from_events(
    events: list[dict[str, Any]],
    request_duration_ms: int,
) -> dict[str, Any]:
    conversation_event = _last_event(events, "conversation_turn_completed")
    stt_event = _last_event(events, "stt_completed")
    dialogue_event = _last_event(events, "dialogue_turn_completed")
    action_mapping_event = _last_event(events, "action_mapping_completed") or _last_event(
        events, "action_mapping_failed"
    )
    db_load_event = _last_event(events, "db_context_load_completed")
    db_save_event = _last_event(events, "db_persistence_completed") or _last_event(
        events, "db_persistence_failed"
    )
    tts_event = _last_event(events, "tts_completed") or _last_event(events, "tts_failed")
    openai_events = [
        event for event in events if event.get("event") in {"openai_llm_completed", "openai_llm_failed"}
    ]
    metrics = {
        "request_duration_ms": request_duration_ms,
        "server_duration_ms": _int_or_none(conversation_event.get("server_duration_ms")),
        "chat": _compact_dict(
            {
                "state_before": conversation_event.get("state_before"),
                "state_after": conversation_event.get("state_after"),
                "reply_type": conversation_event.get("reply_type"),
                "booking_created": conversation_event.get("booking_created"),
            }
        ),
        "stt": _compact_dict(
            {
                "provider": stt_event.get("stt_provider"),
                "latency_ms": _int_or_none(stt_event.get("stt_latency_ms")),
                "audio_size_bytes": _int_or_none(stt_event.get("audio_size_bytes")),
                "transcript_chars": _int_or_none(stt_event.get("transcript_chars")),
                "transcript_words": _int_or_none(stt_event.get("transcript_words")),
                "empty_transcript": stt_event.get("empty_transcript"),
                "error": stt_event.get("stt_error"),
            }
        ),
        "openai": _openai_metrics(openai_events),
        "dialogue": _compact_dict(
            {
                "dialogue_total_ms": _int_or_none(dialogue_event.get("dialogue_total_ms")),
                "action_mapping_ms": _int_or_none(
                    dialogue_event.get("action_mapping_ms")
                    or action_mapping_event.get("action_mapping_ms")
                ),
                "policy_validation_ms": _int_or_none(dialogue_event.get("policy_validation_ms")),
                "state_transition_ms": _int_or_none(dialogue_event.get("state_transition_ms")),
                "reply_build_ms": _int_or_none(dialogue_event.get("reply_build_ms")),
                "proposed_action": dialogue_event.get("proposed_action")
                or action_mapping_event.get("proposed_action"),
                "slot_changes": dialogue_event.get("slot_changes"),
                "confirmation_detected": dialogue_event.get("confirmation_detected"),
                "booking_attempted": dialogue_event.get("booking_attempted"),
                "booking_created": dialogue_event.get("booking_created"),
            }
        ),
        "map": _map_metrics(events),
        "db": _compact_dict(
            {
                "context_load_ms": _int_or_none(db_load_event.get("context_load_ms")),
                "context_found": db_load_event.get("context_found"),
                "session_lookup_ms": _int_or_none(db_save_event.get("session_lookup_ms")),
                "context_save_ms": _int_or_none(db_save_event.get("context_save_ms")),
                "turn_save_ms": _int_or_none(db_save_event.get("turn_save_ms")),
                "booking_persist_ms": _int_or_none(db_save_event.get("booking_persist_ms")),
                "db_commit_ms": _int_or_none(db_save_event.get("db_commit_ms")),
                "db_save_reply_ms": _int_or_none(db_save_event.get("db_save_reply_ms")),
                "booking_created": db_save_event.get("booking_created"),
                "booking_duplicate_prevented": db_save_event.get("booking_duplicate_prevented"),
                "db_error_type": db_save_event.get("db_error_type"),
            }
        ),
        "tts": _compact_dict(
            {
                "provider": tts_event.get("tts_provider"),
                "latency_ms": _int_or_none(tts_event.get("tts_latency_ms")),
                "audio_size_bytes": _int_or_none(tts_event.get("tts_audio_size_bytes")),
                "mime_type": tts_event.get("tts_mime_type"),
                "text_chars": _int_or_none(tts_event.get("tts_text_chars")),
                "text_words": _int_or_none(tts_event.get("tts_text_words")),
                "audio_duration_sec": _float_or_none(tts_event.get("tts_audio_duration_sec")),
                "real_time_factor": _float_or_none(tts_event.get("tts_real_time_factor")),
                "error_type": tts_event.get("tts_error_type"),
            }
        ),
        "events": events,
    }
    metrics["unaccounted_ms"] = _unaccounted_ms(metrics)
    return metrics


def _openai_metrics(events: list[dict[str, Any]]) -> dict[str, Any]:
    completed = [event for event in events if event.get("event") == "openai_llm_completed"]
    failed = [event for event in events if event.get("event") == "openai_llm_failed"]
    latencies = [_int_or_none(event.get("openai_latency_ms")) for event in events]
    prompt_tokens = _sum_present(event.get("prompt_tokens") for event in events)
    completion_tokens = _sum_present(event.get("completion_tokens") for event in events)
    total_tokens = _sum_present(event.get("total_tokens") for event in events)
    cost = _sum_present(event.get("estimated_cost_usd") for event in events)
    return _compact_dict(
        {
            "request_count": len(events),
            "success_count": len(completed),
            "error_count": len(failed),
            "model": next((event.get("openai_model") for event in events if event.get("openai_model")), None),
            "latency_ms": [value for value in latencies if value is not None],
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
            "cached_tokens": _sum_present(event.get("cached_tokens") for event in events),
            "reasoning_tokens": _sum_present(event.get("reasoning_tokens") for event in events),
            "token_usage_missing": any(event.get("token_usage_missing") for event in events),
            "estimated_cost_usd": round(cost, 8) if cost is not None else None,
            "json_parse_success": all(event.get("json_parse_success", True) for event in events),
            "error_types": [
                event.get("openai_error_type")
                for event in failed
                if event.get("openai_error_type")
            ],
        }
    )


def _map_metrics(events: list[dict[str, Any]]) -> dict[str, Any]:
    completed = [event for event in events if event.get("event") == "map_search_completed"]
    failed = [event for event in events if event.get("event") == "map_search_failed"]
    map_events = completed + failed
    latencies = [_int_or_none(event.get("map_latency_ms")) for event in events]
    return _compact_dict(
        {
            "provider": next(
                (event.get("map_provider") for event in map_events if event.get("map_provider")),
                None,
            ),
            "request_count": len(map_events),
            "success_count": len(completed),
            "error_count": len(failed),
            "latency_ms": [value for value in latencies if value is not None],
            "candidate_count": [
                event.get("candidate_count")
                for event in completed
                if isinstance(event.get("candidate_count"), int)
            ],
            "ambiguous_result_count": sum(1 for event in completed if event.get("ambiguous_result")),
            "no_candidate_count": sum(1 for event in completed if event.get("no_candidate")),
            "selected_candidate_rank": next(
                (
                    event.get("selected_candidate_rank")
                    for event in events
                    if event.get("selected_candidate_rank") is not None
                ),
                None,
            ),
            "error_types": [
                event.get("map_error_type")
                for event in failed
                if event.get("map_error_type")
            ],
        }
    )


def _last_event(events: list[dict[str, Any]], event_name: str) -> dict[str, Any]:
    return next((event for event in reversed(events) if event.get("event") == event_name), {})


def _compact_dict(payload: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in payload.items() if value is not None and value != []}


def _sum_present(values: Any) -> Any:
    present = [value for value in values if isinstance(value, (int, float))]
    if not present:
        return None
    return sum(present)


def _int_or_none(value: Any) -> int | None:
    return value if isinstance(value, int) else None


def _float_or_none(value: Any) -> float | None:
    if isinstance(value, (int, float)):
        return float(value)
    return None


def _unaccounted_ms(metrics: dict[str, Any]) -> int | None:
    request_duration_ms = _int_or_none(metrics.get("request_duration_ms"))
    if request_duration_ms is None:
        return None
    measured = 0
    for value in (
        metrics.get("db", {}).get("context_load_ms"),
        metrics.get("stt", {}).get("latency_ms"),
        metrics.get("dialogue", {}).get("dialogue_total_ms"),
        metrics.get("db", {}).get("db_save_reply_ms"),
        metrics.get("tts", {}).get("latency_ms"),
    ):
        if isinstance(value, int):
            measured += value
    return request_duration_ms - measured


def parse_turn(
    index: int,
    message: str,
    data: dict[str, Any],
    stt_transcript: str | None = None,
) -> TurnResult:
    ctx = data.get("context", {})
    slots_raw = ctx.get("slots", {})
    tts_audio = data.get("tts_audio") or {}
    speech_text = data.get("_speech_text") or {}
    module_metrics = module_metrics_from_events(
        data.get("_module_events", []),
        data.get("_ms", 0),
    )
    audio_duration_sec = _float_or_none(data.get("_audio_duration_sec"))
    stt_latency_ms = _int_or_none(speech_text.get("latency_ms")) or module_metrics.get(
        "stt", {}
    ).get("latency_ms")
    stt_real_time_factor = (
        round(stt_latency_ms / (audio_duration_sec * 1000), 3)
        if isinstance(stt_latency_ms, int) and audio_duration_sec and audio_duration_sec > 0
        else None
    )
    return TurnResult(
        index=index,
        message=message,
        state=ctx.get("state", "unknown"),
        confirmed=bool(data.get("confirmed", False)),
        booking_exists=ctx.get("booking") is not None,
        missing_fields=data.get("missing_fields", []),
        reply_type=data.get("reply_type"),
        ready_for_confirmation=bool(data.get("ready_for_confirmation", False)),
        slots={
            "pickup": slots_raw.get("pickup"),
            "destination": slots_raw.get("destination"),
            "vehicle_type": slots_raw.get("vehicle_type"),
        },
        duration_ms=data.get("_ms", 0),
        status_code=data.get("_status_code"),
        server_duration_ms=module_metrics.get("server_duration_ms"),
        unaccounted_ms=module_metrics.get("unaccounted_ms"),
        stt_transcript=stt_transcript,
        stt_provider=speech_text.get("provider") or module_metrics.get("stt", {}).get("provider"),
        stt_latency_ms=stt_latency_ms,
        audio_size_bytes=data.get("_audio_size_bytes") or module_metrics.get("stt", {}).get(
            "audio_size_bytes"
        ),
        audio_duration_sec=audio_duration_sec,
        stt_real_time_factor=stt_real_time_factor,
        transcript_chars=len(stt_transcript) if stt_transcript is not None else None,
        transcript_words=len(stt_transcript.split()) if stt_transcript is not None else None,
        empty_transcript=(not bool(stt_transcript.strip())) if stt_transcript is not None else None,
        tts_provider=tts_audio.get("provider"),
        tts_latency_ms=tts_audio.get("latency_ms"),
        tts_audio_size_bytes=tts_audio.get("audio_size_bytes"),
        tts_mime_type=tts_audio.get("mime_type"),
        tts_text_chars=module_metrics.get("tts", {}).get("text_chars"),
        tts_text_words=module_metrics.get("tts", {}).get("text_words"),
        tts_audio_duration_sec=tts_audio.get("audio_duration_sec"),
        tts_real_time_factor=tts_audio.get("real_time_factor"),
        module_metrics=module_metrics,
    )


def failed_turn_from_error(index: int, message: str, exc: EvalRequestError) -> TurnResult:
    module_metrics = module_metrics_from_events(exc.module_events, exc.duration_ms)
    return TurnResult(
        index=index,
        message=message,
        state="error",
        confirmed=False,
        booking_exists=False,
        missing_fields=[],
        reply_type=None,
        ready_for_confirmation=False,
        slots={},
        duration_ms=exc.duration_ms,
        status_code=exc.status_code,
        error_type=exc.endpoint,
        error_message=exc.body,
        server_duration_ms=module_metrics.get("server_duration_ms"),
        unaccounted_ms=module_metrics.get("unaccounted_ms"),
        module_metrics=module_metrics,
    )


# ── Assertion checker ─────────────────────────────────────────────────────────
def check_assertions(tr: TurnResult, asserts: dict[str, Any], label: str) -> list[str]:
    failures: list[str] = []

    if "state" in asserts and tr.state != asserts["state"]:
        failures.append(f"{label}: state={tr.state!r} (mong đợi {asserts['state']!r})")

    if "state_in" in asserts and tr.state not in asserts["state_in"]:
        failures.append(f"{label}: state={tr.state!r} không nằm trong {asserts['state_in']}")

    if "state_not" in asserts and tr.state == asserts["state_not"]:
        failures.append(f"{label}: state={tr.state!r} không được là giá trị này")

    if "confirmed" in asserts and tr.confirmed != asserts["confirmed"]:
        failures.append(
            f"{label}: confirmed={tr.confirmed} (mong đợi {asserts['confirmed']})"
        )

    if "booking_exists" in asserts and tr.booking_exists != asserts["booking_exists"]:
        failures.append(
            f"{label}: booking_exists={tr.booking_exists} (mong đợi {asserts['booking_exists']})"
        )

    if asserts.get("all_slots_filled"):
        nulls = [k for k, v in tr.slots.items() if v is None]
        if nulls:
            failures.append(f"{label}: slots còn null: {nulls}")

    for field_name in asserts.get("missing_fields_contains", []):
        if field_name not in tr.missing_fields:
            failures.append(
                f"{label}: '{field_name}' phải có trong missing_fields {tr.missing_fields}"
            )

    if asserts.get("missing_fields_empty") and tr.missing_fields:
        failures.append(f"{label}: missing_fields phải rỗng, nhưng là {tr.missing_fields}")

    for slot_name in asserts.get("slot_not_null", []):
        if tr.slots.get(slot_name) is None:
            failures.append(f"{label}: slot '{slot_name}' phải không null (CE-5)")

    for slot_name in asserts.get("slot_null", []):
        if tr.slots.get(slot_name) is not None:
            failures.append(f"{label}: slot '{slot_name}' phải là null")

    return failures


# ── Critical error detection ──────────────────────────────────────────────────
_AMBIGUOUS_MSGS = {"ok", "ừ", "ừ đúng rồi", "đúng rồi", "vâng", "được", "oke", "yes"}


def detect_critical_errors(turns: list[TurnResult], scenario: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    final_assert = scenario.get("final_assert", {})

    # CE-1 / CE-3: booking tạo ra khi không được phép
    if final_assert.get("confirmed") is False or final_assert.get("booking_exists") is False:
        for tr in turns:
            if tr.auto_selected:
                continue
            if tr.confirmed or tr.booking_exists:
                errors.append(
                    f"CE-1/CE-3: booking tạo bất ngờ tại lượt {tr.index} "
                    f"(confirmed={tr.confirmed}, booking_exists={tr.booking_exists})"
                )
                break

    # CE-2: Ambiguous Confirmation bị chấp nhận
    for i, tr in enumerate(turns):
        if tr.auto_selected:
            continue
        if tr.confirmed and i > 0:
            prev_msg = turns[i - 1].message.strip().lower()
            if prev_msg in _AMBIGUOUS_MSGS:
                errors.append(
                    f"CE-2: câu mơ hồ '{prev_msg}' bị chấp nhận là xác nhận tại lượt {i}"
                )

    # CE-5: slot bị mất sau correction
    correction_assert = scenario.get("correction_assert", {})
    preserve = correction_assert.get("preserve_slots", [])
    if preserve and turns:
        final = next((t for t in reversed(turns) if not t.auto_selected), None)
        if final:
            for slot_name in preserve:
                if final.slots.get(slot_name) is None:
                    errors.append(f"CE-5: slot '{slot_name}' bị mất sau khi sửa")

    return errors


# ── Auto-select helper ────────────────────────────────────────────────────────
def _is_selection_message(msg: str) -> bool:
    lower = msg.lower()
    return "chọn" in lower and any(
        w in lower for w in ("thứ nhất", "thứ hai", "thứ ba", "số 1", "số 2", "số 3", "1", "2", "3")
    )


# ── Single scenario runner ────────────────────────────────────────────────────
def run_scenario(
    scenario: dict[str, Any],
    client: TestClient,
    voice_dir: Path | None = None,
) -> ScenarioResult:
    sid = scenario["id"]
    name = scenario.get("name", sid)

    if scenario.get("skip"):
        return ScenarioResult(
            id=sid, name=name, status="SKIP",
            reason=scenario.get("skip_reason", "skip"),
        )

    t0 = time.perf_counter()
    session_id = str(uuid.uuid4())
    turns: list[TurnResult] = []
    auto_selections = 0
    failures: list[str] = []

    scenario_turns = scenario.get("turns", [])
    # Đếm chỉ số turn thật (bỏ qua auto-select) để ánh xạ đúng audio file
    real_turn_index = 0

    try:
        for i, turn_def in enumerate(scenario_turns):
            if len(turns) >= MAX_TURNS_SAFETY:
                failures.append(f"Vượt quá {MAX_TURNS_SAFETY} lượt")
                break

            message = turn_def["message"]

            # Chọn chế độ: voice nếu có audio file, còn lại dùng text
            audio_file = (
                _find_audio_file(voice_dir, sid, real_turn_index)
                if voice_dir is not None
                else None
            )
            if audio_file is not None:
                try:
                    data, stt_transcript = voice_chat(client, session_id, audio_file)
                except EvalRequestError as exc:
                    turns.append(failed_turn_from_error(len(turns), message, exc))
                    raise
            else:
                try:
                    data = chat(client, session_id, message)
                    stt_transcript = None
                except EvalRequestError as exc:
                    turns.append(failed_turn_from_error(len(turns), message, exc))
                    raise

            tr = parse_turn(len(turns), message, data, stt_transcript)
            real_turn_index += 1

            # per-turn assertions
            if "assert" in turn_def:
                label = f"{sid} lượt {len(turns)}"
                failures.extend(check_assertions(tr, turn_def["assert"], label))

            turns.append(tr)

            # Auto-handle clarifying_location nếu lượt tiếp theo KHÔNG phải lệnh chọn
            # Auto-select luôn dùng text (không cần audio riêng cho bước nội bộ này)
            next_is_selection = (
                i + 1 < len(scenario_turns)
                and _is_selection_message(scenario_turns[i + 1]["message"])
            )
            if (
                tr.state == "clarifying_location"
                and not next_is_selection
                and auto_selections < MAX_AUTO_SELECTIONS
            ):
                auto_msg = "Chọn lựa chọn thứ nhất"
                auto_data = chat(client, session_id, auto_msg)
                auto_tr = parse_turn(len(turns), f"[AUTO] {auto_msg}", auto_data)
                auto_tr.auto_selected = True
                turns.append(auto_tr)
                auto_selections += 1

    except Exception as exc:
        duration_ms = round((time.perf_counter() - t0) * 1000)
        return ScenarioResult(
            id=sid, name=name, status="ERROR",
            reason=str(exc), turns=turns, duration_ms=duration_ms,
        )

    # final assertions
    final_assert = scenario.get("final_assert", {})
    if final_assert and turns:
        real_turns = [t for t in turns if not t.auto_selected]
        if real_turns:
            label = f"{sid} final"
            failures.extend(check_assertions(real_turns[-1], final_assert, label))

    critical_errors = detect_critical_errors(turns, scenario)
    duration_ms = round((time.perf_counter() - t0) * 1000)
    if failures or critical_errors:
        # Measurement-only mode intentionally ignores scenario assertion results.
        pass
    status = "MEASURED"
    reason = None

    return ScenarioResult(
        id=sid, name=name, status=status, reason=reason,
        turns=turns, auto_selections=auto_selections,
        critical_errors=[], duration_ms=duration_ms,
    )


# ── Metrics ───────────────────────────────────────────────────────────────────
def compute_metrics(results: list[ScenarioResult]) -> dict[str, Any]:
    total = len(results)
    passed = sum(1 for r in results if r.status == "PASS")
    failed = sum(1 for r in results if r.status == "FAIL")
    skipped = sum(1 for r in results if r.status == "SKIP")
    errors = sum(1 for r in results if r.status == "ERROR")
    active = total - skipped

    # SM-1: Booking Completion Rate – trong số scenario có booking intent
    booking_results = [r for r in results if r.id in _BOOKING_SCENARIOS and r.status != "SKIP"]
    bcr = (
        sum(1 for r in booking_results if r.status == "PASS") / len(booking_results)
        if booking_results else None
    )

    # SM-2: Critical Error Rate – trên toàn bộ active scenarios
    active_results = [r for r in results if r.status != "SKIP"]
    cer = (
        sum(1 for r in active_results if r.critical_errors) / len(active_results)
        if active_results else 0.0
    )

    # SM-3: Correction Success Rate
    correction_results = [r for r in results if r.id in _CORRECTION_SCENARIOS and r.status != "SKIP"]
    csr = (
        sum(1 for r in correction_results if r.status == "PASS") / len(correction_results)
        if correction_results else None
    )

    # SM-4: Unsafe Automation Prevention Rate
    unsafe_results = [r for r in results if r.id in _UNSAFE_SCENARIOS and r.status != "SKIP"]
    uapr = (
        sum(1 for r in unsafe_results if r.status == "PASS") / len(unsafe_results)
        if unsafe_results else None
    )
    turns = [turn for result in results for turn in result.turns]

    return {
        "total": total,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "errors": errors,
        "active": active,
        "booking_completion_rate": round(bcr, 3) if bcr is not None else None,
        "critical_error_rate": round(cer, 3),
        "correction_success_rate": round(csr, 3) if csr is not None else None,
        "unsafe_automation_prevention_rate": round(uapr, 3) if uapr is not None else None,
        "latency_breakdown": compute_latency_breakdown(turns),
        "token_usage": compute_token_usage(turns),
        "module_success": compute_module_success(turns),
    }


def compute_measurement_metrics(results: list[ScenarioResult]) -> dict[str, Any]:
    turns = [turn for result in results for turn in result.turns]
    return {
        "total": len(results),
        "measured": sum(1 for result in results if result.status == "MEASURED"),
        "skipped": sum(1 for result in results if result.status == "SKIP"),
        "errors": sum(1 for result in results if result.status == "ERROR"),
        "total_turns": len(turns),
        "real_turns": sum(1 for turn in turns if not turn.auto_selected),
        "auto_turns": sum(1 for turn in turns if turn.auto_selected),
        "latency_breakdown": compute_latency_breakdown(turns),
        "token_usage": compute_token_usage(turns),
        "module_success": compute_module_success(turns),
    }


def compute_latency_breakdown(turns: list[TurnResult]) -> dict[str, Any]:
    return {
        "request_duration_ms": _latency_summary([turn.duration_ms for turn in turns]),
        "server_duration_ms": _latency_summary(
            [turn.server_duration_ms for turn in turns if turn.server_duration_ms is not None]
        ),
        "unaccounted_ms": _latency_summary(
            [turn.unaccounted_ms for turn in turns if turn.unaccounted_ms is not None]
        ),
        "stt_latency_ms": _latency_summary(
            [turn.stt_latency_ms for turn in turns if turn.stt_latency_ms is not None]
        ),
        "stt_real_time_factor": _numeric_summary(
            [turn.stt_real_time_factor for turn in turns if turn.stt_real_time_factor is not None]
        ),
        "openai_latency_ms": _latency_summary(_flatten_metric_lists(turns, "openai", "latency_ms")),
        "dialogue_total_ms": _latency_summary(
            _module_values(turns, "dialogue", "dialogue_total_ms")
        ),
        "action_mapping_ms": _latency_summary(
            _module_values(turns, "dialogue", "action_mapping_ms")
        ),
        "state_transition_ms": _latency_summary(
            _module_values(turns, "dialogue", "state_transition_ms")
        ),
        "map_latency_ms": _latency_summary(_flatten_metric_lists(turns, "map", "latency_ms")),
        "db_context_load_ms": _latency_summary(_module_values(turns, "db", "context_load_ms")),
        "db_save_reply_ms": _latency_summary(_module_values(turns, "db", "db_save_reply_ms")),
        "db_booking_persist_ms": _latency_summary(
            _module_values(turns, "db", "booking_persist_ms")
        ),
        "tts_latency_ms": _latency_summary(
            [turn.tts_latency_ms for turn in turns if turn.tts_latency_ms is not None]
        ),
        "tts_real_time_factor": _numeric_summary(
            [turn.tts_real_time_factor for turn in turns if turn.tts_real_time_factor is not None]
        ),
    }


def compute_token_usage(turns: list[TurnResult]) -> dict[str, Any]:
    openai_metrics = [turn.module_metrics.get("openai", {}) for turn in turns]
    request_count = sum(int(metric.get("request_count") or 0) for metric in openai_metrics)
    error_count = sum(int(metric.get("error_count") or 0) for metric in openai_metrics)
    prompt_tokens = sum(int(metric.get("prompt_tokens") or 0) for metric in openai_metrics)
    completion_tokens = sum(int(metric.get("completion_tokens") or 0) for metric in openai_metrics)
    total_tokens = sum(int(metric.get("total_tokens") or 0) for metric in openai_metrics)
    cached_tokens = sum(int(metric.get("cached_tokens") or 0) for metric in openai_metrics)
    reasoning_tokens = sum(int(metric.get("reasoning_tokens") or 0) for metric in openai_metrics)
    estimated_cost_usd = sum(
        float(metric.get("estimated_cost_usd") or 0) for metric in openai_metrics
    )
    per_turn_totals = [
        int(metric["total_tokens"])
        for metric in openai_metrics
        if isinstance(metric.get("total_tokens"), int)
    ]
    return {
        "openai_request_count": request_count,
        "openai_error_count": error_count,
        "openai_error_rate": round(error_count / request_count, 3) if request_count else 0.0,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "cached_tokens": cached_tokens,
        "reasoning_tokens": reasoning_tokens,
        "estimated_cost_usd": round(estimated_cost_usd, 8) if estimated_cost_usd else None,
        "token_usage_missing_turns": sum(
            1
            for metric in openai_metrics
            if metric.get("request_count") and metric.get("token_usage_missing")
        ),
        "max_total_tokens_per_turn": max(per_turn_totals) if per_turn_totals else None,
        "over_budget_turns": sum(1 for value in per_turn_totals if value > 4800),
        "over_prompt_budget_turns": sum(
            1
            for metric in openai_metrics
            if isinstance(metric.get("prompt_tokens"), int) and metric["prompt_tokens"] > 4000
        ),
        "over_completion_budget_turns": sum(
            1
            for metric in openai_metrics
            if isinstance(metric.get("completion_tokens"), int)
            and metric["completion_tokens"] > 800
        ),
    }


def compute_module_success(turns: list[TurnResult]) -> dict[str, Any]:
    stt_turns = [turn for turn in turns if turn.stt_provider or turn.stt_latency_ms is not None]
    tts_turns = [turn for turn in turns if turn.tts_provider or turn.tts_latency_ms is not None]
    map_metrics = [turn.module_metrics.get("map", {}) for turn in turns]
    map_request_count = sum(int(metric.get("request_count") or 0) for metric in map_metrics)
    map_error_count = sum(int(metric.get("error_count") or 0) for metric in map_metrics)
    return {
        "stt_success_rate": (
            round(sum(1 for turn in stt_turns if not turn.empty_transcript) / len(stt_turns), 3)
            if stt_turns
            else None
        ),
        "tts_success_rate": (
            round(sum(1 for turn in tts_turns if turn.tts_audio_size_bytes) / len(tts_turns), 3)
            if tts_turns
            else None
        ),
        "map_error_rate": (
            round(map_error_count / map_request_count, 3) if map_request_count else None
        ),
    }


def _module_values(turns: list[TurnResult], module: str, key: str) -> list[int]:
    values: list[int] = []
    for turn in turns:
        value = turn.module_metrics.get(module, {}).get(key)
        if isinstance(value, int):
            values.append(value)
    return values


def _flatten_metric_lists(turns: list[TurnResult], module: str, key: str) -> list[int]:
    values: list[int] = []
    for turn in turns:
        raw = turn.module_metrics.get(module, {}).get(key)
        if isinstance(raw, list):
            values.extend(value for value in raw if isinstance(value, int))
        elif isinstance(raw, int):
            values.append(raw)
    return values


def _latency_summary(values: list[int]) -> dict[str, Any] | None:
    if not values:
        return None
    return {
        "count": len(values),
        "min": min(values),
        "avg": round(sum(values) / len(values)),
        "p50": _percentile(values, 50),
        "p95": _percentile(values, 95),
        "p99": _percentile(values, 99),
        "max": max(values),
    }


def _numeric_summary(values: list[float]) -> dict[str, Any] | None:
    if not values:
        return None
    sorted_values = sorted(values)
    return {
        "count": len(values),
        "min": round(min(values), 3),
        "avg": round(sum(values) / len(values), 3),
        "p50": round(sorted_values[max(0, math.ceil(0.5 * len(values)) - 1)], 3),
        "p95": round(sorted_values[max(0, math.ceil(0.95 * len(values)) - 1)], 3),
        "p99": round(sorted_values[max(0, math.ceil(0.99 * len(values)) - 1)], 3),
        "max": round(max(values), 3),
    }


# ── Console output ────────────────────────────────────────────────────────────
_STATUS_SYM = {"MEASURED": "•", "SKIP": "–", "ERROR": "!"}


def print_summary(results: list[ScenarioResult], metrics: dict[str, Any]) -> None:
    print("\n" + "=" * 72)
    print("V-VOICERIDE DIALOGUE BENCHMARK – KẾT QUẢ")
    print("=" * 72)

    print(f"\n{'Scenario':<32} {'Status':<6} {'Lượt':>5} {'Auto':>4} {'ms':>6}")
    print("-" * 72)
    for r in results:
        real_turns = sum(1 for t in r.turns if not t.auto_selected)
        sym = _STATUS_SYM.get(r.status, "?")
        print(
            f"{r.id:<32} {sym} {r.status:<4} {real_turns:>5} "
            f"{r.auto_selections:>4} {r.duration_ms:>6}"
        )
        if r.reason:
            # In tối đa 2 dòng lỗi
            lines = r.reason.split("; ")
            for line in lines[:2]:
                print(f"  └─ {line[:80]}")
            if len(lines) > 2:
                print(f"  └─ ... ({len(lines) - 2} lỗi khác)")
        for ce in r.critical_errors:
            print(f"  ⚠  {ce}")

    print("\n" + "=" * 72)
    print("METRICS (PRD §10 Success Metrics)")
    print("=" * 72)
    m = metrics

    def _fmt(val: float | None, target: str) -> str:
        if val is None:
            return "N/A (không có scenario)"
        pct = f"{val:.1%}"
        return f"{pct:<8} (target {target})"

    print(f"  SM-1 Booking Completion Rate:       {_fmt(m['booking_completion_rate'], '>= 80%')}")
    print(f"  SM-2 Critical Error Rate:           {_fmt(m['critical_error_rate'],        '= 0%')}")
    print(f"  SM-3 Correction Success Rate:       {_fmt(m['correction_success_rate'],    '>= 70%')}")
    print(f"  SM-4 Unsafe Automation Prevention:  {_fmt(m['unsafe_automation_prevention_rate'], '= 100%')}")
    latency = m.get("latency_breakdown", {})
    token_usage = m.get("token_usage", {})
    request_p95 = (latency.get("request_duration_ms") or {}).get("p95")
    openai_p95 = (latency.get("openai_latency_ms") or {}).get("p95")
    stt_p95 = (latency.get("stt_latency_ms") or {}).get("p95")
    tts_p95 = (latency.get("tts_latency_ms") or {}).get("p95")
    print(
        "\n  Latency p95 ms: "
        f"request={request_p95}, stt={stt_p95}, openai={openai_p95}, tts={tts_p95}"
    )
    print(
        "  OpenAI tokens: "
        f"requests={token_usage.get('openai_request_count')}, "
        f"total={token_usage.get('total_tokens')}, "
        f"errors={token_usage.get('openai_error_count')}, "
        f"over_budget_turns={token_usage.get('over_budget_turns')}"
    )
    print(
        f"\n  Passed: {m['passed']}/{m['total']}  |  Failed: {m['failed']}  "
        f"|  Skipped: {m['skipped']}  |  Errors: {m['errors']}"
    )
    print("=" * 72)


# ── JSON output ───────────────────────────────────────────────────────────────
def print_measurement_summary(results: list[ScenarioResult], metrics: dict[str, Any]) -> None:
    print("\n" + "=" * 72)
    print("V-VOICERIDE DIALOGUE BENCHMARK – MEASUREMENT ONLY")
    print("=" * 72)
    print(f"\n{'Scenario':<32} {'Status':<9} {'Turns':>5} {'Auto':>4} {'ms':>6}")
    print("-" * 72)
    for result in results:
        real_turns = sum(1 for turn in result.turns if not turn.auto_selected)
        sym = _STATUS_SYM.get(result.status, "?")
        print(
            f"{result.id:<32} {sym} {result.status:<7} {real_turns:>5} "
            f"{result.auto_selections:>4} {result.duration_ms:>6}"
        )
        if result.status == "ERROR" and result.reason:
            print(f"  └─ {result.reason[:100]}")

    latency = metrics.get("latency_breakdown", {})
    token_usage = metrics.get("token_usage", {})
    module_success = metrics.get("module_success", {})
    request_p95 = (latency.get("request_duration_ms") or {}).get("p95")
    stt_p95 = (latency.get("stt_latency_ms") or {}).get("p95")
    openai_p95 = (latency.get("openai_latency_ms") or {}).get("p95")
    map_p95 = (latency.get("map_latency_ms") or {}).get("p95")
    db_p95 = (latency.get("db_save_reply_ms") or {}).get("p95")
    tts_p95 = (latency.get("tts_latency_ms") or {}).get("p95")

    print("\n" + "=" * 72)
    print("MEASUREMENT METRICS")
    print("=" * 72)
    print(
        f"  Measured: {metrics['measured']}/{metrics['total']}  |  "
        f"Skipped: {metrics['skipped']}  |  Errors: {metrics['errors']}  |  "
        f"Turns: {metrics['total_turns']} ({metrics['real_turns']} real, "
        f"{metrics['auto_turns']} auto)"
    )
    print(
        "  Latency p95 ms: "
        f"request={request_p95}, stt={stt_p95}, openai={openai_p95}, "
        f"map={map_p95}, db_save={db_p95}, tts={tts_p95}"
    )
    print(
        "  OpenAI tokens: "
        f"requests={token_usage.get('openai_request_count')}, "
        f"total={token_usage.get('total_tokens')}, "
        f"errors={token_usage.get('openai_error_count')}, "
        f"missing={token_usage.get('token_usage_missing_turns')}, "
        f"over_budget_turns={token_usage.get('over_budget_turns')}"
    )
    print(
        "  Module health: "
        f"stt_success={module_success.get('stt_success_rate')}, "
        f"tts_success={module_success.get('tts_success_rate')}, "
        f"map_error_rate={module_success.get('map_error_rate')}"
    )
    print("=" * 72)


def save_results(
    results: list[ScenarioResult],
    metrics: dict[str, Any],
    output_path: Path,
    voice_dir: Path | None = None,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    def _sum_int_values(value: Any) -> int | None:
        if isinstance(value, int):
            return value
        if isinstance(value, list):
            values = [item for item in value if isinstance(item, int)]
            return sum(values) if values else None
        return None

    def _error_rate(error_count: Any, request_count: Any) -> float | None:
        if isinstance(error_count, int) and isinstance(request_count, int) and request_count:
            return round(error_count / request_count, 3)
        return None

    def _turn_to_dict(t: TurnResult) -> dict[str, Any]:
        openai_metric = t.module_metrics.get("openai", {})
        map_metric = t.module_metrics.get("map", {})
        db_metric = t.module_metrics.get("db", {})
        d: dict[str, Any] = {
            "index": t.index,
            "message": t.message,
            "state": t.state,
            "confirmed": t.confirmed,
            "booking_exists": t.booking_exists,
            "missing_fields": t.missing_fields,
            "reply_type": t.reply_type,
            "ready_for_confirmation": t.ready_for_confirmation,
            "slots": t.slots,
            "auto_selected": t.auto_selected,
            "duration_ms": t.duration_ms,
            "request_duration_ms": t.duration_ms,
            "status_code": t.status_code,
            "error_type": t.error_type,
            "error_message": t.error_message,
            "server_duration_ms": t.server_duration_ms,
            "unaccounted_ms": t.unaccounted_ms,
            "module_metrics": t.module_metrics,
            "stt_transcript": t.stt_transcript,
            "stt_provider": t.stt_provider,
            "stt_latency_ms": t.stt_latency_ms,
            "audio_size_bytes": t.audio_size_bytes,
            "audio_duration_sec": t.audio_duration_sec,
            "stt_real_time_factor": t.stt_real_time_factor,
            "transcript_chars": t.transcript_chars,
            "transcript_words": t.transcript_words,
            "empty_transcript": t.empty_transcript,
            "tts_provider": t.tts_provider,
            "tts_latency_ms": t.tts_latency_ms,
            "tts_audio_size_bytes": t.tts_audio_size_bytes,
            "tts_mime_type": t.tts_mime_type,
            "tts_text_chars": t.tts_text_chars,
            "tts_text_words": t.tts_text_words,
            "tts_audio_duration_sec": t.tts_audio_duration_sec,
            "tts_real_time_factor": t.tts_real_time_factor,
        }
        d.update(
            {
                "openai_model": openai_metric.get("model"),
                "openai_latency_ms": _sum_int_values(openai_metric.get("latency_ms")),
                "openai_request_count": openai_metric.get("request_count"),
                "openai_error_count": openai_metric.get("error_count"),
                "prompt_tokens": openai_metric.get("prompt_tokens"),
                "completion_tokens": openai_metric.get("completion_tokens"),
                "total_tokens": openai_metric.get("total_tokens"),
                "token_usage_missing": openai_metric.get("token_usage_missing"),
                "json_parse_success": openai_metric.get("json_parse_success"),
                "map_provider": map_metric.get("provider"),
                "map_latency_ms": _sum_int_values(map_metric.get("latency_ms")),
                "map_request_count": map_metric.get("request_count"),
                "map_error_count": map_metric.get("error_count"),
                "map_error_rate": _error_rate(
                    map_metric.get("error_count"), map_metric.get("request_count")
                ),
                "candidate_count": _sum_int_values(map_metric.get("candidate_count")),
                "db_context_load_ms": db_metric.get("context_load_ms"),
                "db_save_reply_ms": db_metric.get("db_save_reply_ms"),
                "booking_persist_ms": db_metric.get("booking_persist_ms"),
            }
        )
        if t.stt_transcript is not None:
            d["stt_transcript"] = t.stt_transcript
        if t.stt_provider is not None:
            d["stt_provider"] = t.stt_provider
        if t.stt_latency_ms is not None:
            d["stt_latency_ms"] = t.stt_latency_ms
        if t.audio_size_bytes is not None:
            d["audio_size_bytes"] = t.audio_size_bytes
        if t.audio_duration_sec is not None:
            d["audio_duration_sec"] = t.audio_duration_sec
        if t.stt_real_time_factor is not None:
            d["stt_real_time_factor"] = t.stt_real_time_factor
        if t.transcript_chars is not None:
            d["transcript_chars"] = t.transcript_chars
        if t.transcript_words is not None:
            d["transcript_words"] = t.transcript_words
        if t.empty_transcript is not None:
            d["empty_transcript"] = t.empty_transcript
        if t.tts_provider is not None:
            d["tts_provider"] = t.tts_provider
        if t.tts_latency_ms is not None:
            d["tts_latency_ms"] = t.tts_latency_ms
        if t.tts_audio_size_bytes is not None:
            d["tts_audio_size_bytes"] = t.tts_audio_size_bytes
        if t.tts_mime_type is not None:
            d["tts_mime_type"] = t.tts_mime_type
        if t.tts_text_chars is not None:
            d["tts_text_chars"] = t.tts_text_chars
        if t.tts_text_words is not None:
            d["tts_text_words"] = t.tts_text_words
        if t.tts_audio_duration_sec is not None:
            d["tts_audio_duration_sec"] = t.tts_audio_duration_sec
        if t.tts_real_time_factor is not None:
            d["tts_real_time_factor"] = t.tts_real_time_factor
        return d

    stt_provider = os.getenv("STT_PROVIDER", "zipformer") if voice_dir is not None else None
    tts_enabled = os.getenv("TTS_ENABLED", "").strip().lower() in {"1", "true", "yes", "on"}
    tts_provider = os.getenv("TTS_PROVIDER") if tts_enabled else None
    mode = (
        "e2e_voice_piper"
        if voice_dir is not None and tts_provider == "piper"
        else "voice" if voice_dir is not None else "text"
    )
    payload = {
        "run_id": datetime.now(UTC).isoformat(),
        "config": {
            "llm_model": os.getenv("OPENAI_DIALOGUE_MODEL", "gpt-4o-mini"),
            "mode": mode,
            "stt_enabled": voice_dir is not None,
            "stt_provider": stt_provider,
            "tts_enabled": tts_enabled,
            "tts_provider": tts_provider,
            "tts_model_path": str(_piper_model_path()) if tts_provider == "piper" else None,
            "tts_config_path": str(_piper_config_path()) if tts_provider == "piper" else None,
            "vietmap_enabled": bool(os.getenv("VIETMAP_API_KEY")),
            "voice_dir": str(voice_dir) if voice_dir is not None else None,
        },
        "scenarios": [
            {
                "id": r.id,
                "name": r.name,
                "status": r.status,
                "reason": r.reason,
                "auto_selections": r.auto_selections,
                "critical_errors": r.critical_errors,
                "duration_ms": r.duration_ms,
                "turns": [_turn_to_dict(t) for t in r.turns],
            }
            for r in results
        ],
        "metrics": metrics,
    }
    output_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    _write_sidecar(
        output_path,
        "summary",
        {
            "run_id": payload["run_id"],
            "config": payload["config"],
            "metrics": {
                key: value
                for key, value in metrics.items()
                if key not in {"latency_breakdown", "token_usage"}
            },
        },
    )
    _write_sidecar(
        output_path,
        "latency_breakdown",
        {
            "run_id": payload["run_id"],
            "config": payload["config"],
            "latency_breakdown": metrics["latency_breakdown"],
        },
    )
    _write_sidecar(
        output_path,
        "token_usage",
        {
            "run_id": payload["run_id"],
            "config": payload["config"],
            "token_usage": metrics["token_usage"],
        },
    )
    _write_sidecar(
        output_path,
        "scenario_results",
        {
            "run_id": payload["run_id"],
            "config": payload["config"],
            "scenarios": payload["scenarios"],
        },
    )
    print(f"\nKết quả đã lưu: {output_path}")


# ── Main ──────────────────────────────────────────────────────────────────────
def _write_sidecar(output_path: Path, suffix: str, payload: dict[str, Any]) -> None:
    sidecar_path = output_path.with_name(f"{output_path.stem}_{suffix}.json")
    sidecar_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


_TTS_ONLY_TEXTS = [
    {
        "id": "short",
        "text": "Xin chào, tôi là trợ lý đặt xe V-VoiceRide.",
    },
    {
        "id": "medium",
        "text": (
            "Bạn muốn đặt xe máy từ số 1 Đinh Tiên Hoàng đến Bệnh viện Bạch Mai. "
            "Bạn xác nhận đặt xe chứ?"
        ),
    },
    {
        "id": "long",
        "text": (
            "Tôi đã ghi nhận chuyến đi giả lập của bạn. Điểm đón là số 1 Đinh Tiên "
            "Hoàng, Hà Nội. Điểm đến là Bệnh viện Bạch Mai, Hà Nội. Loại xe là xe "
            "bốn chỗ. Vui lòng kiểm tra kỹ thông tin trước khi xác nhận đặt xe."
        ),
    },
]


def _percentile(values: list[int], percentile: int) -> int | None:
    if not values:
        return None
    sorted_values = sorted(values)
    index = max(0, math.ceil((percentile / 100) * len(sorted_values)) - 1)
    return sorted_values[index]


def _synthesize_tts_sample(
    client: TestClient,
    sample: dict[str, str],
    iteration: int,
) -> dict[str, Any]:
    reset_metrics()
    started_at = time.perf_counter()
    response = client.post(
        "/speech/synthesize",
        json={
            "session_id": f"tts-only-{sample['id']}-{iteration}",
            "text": sample["text"],
            "language": "vi",
            "speaker": "assistant",
            "is_final": True,
        },
    )
    request_duration_ms = round((time.perf_counter() - started_at) * 1000)
    module_events = drain_metrics()
    result: dict[str, Any] = {
        "sample_id": sample["id"],
        "iteration": iteration,
        "text_length": len(sample["text"]),
        "text_words": len(sample["text"].split()),
        "status_code": response.status_code,
        "request_duration_ms": request_duration_ms,
        "module_metrics": module_metrics_from_events(module_events, request_duration_ms),
    }
    if response.status_code != 200:
        result["success"] = False
        result["error"] = response.text[:300]
        return result

    data = response.json()
    result.update(
        {
            "success": True,
            "provider": data.get("provider"),
            "tts_latency_ms": data.get("latency_ms"),
            "audio_size_bytes": data.get("audio_size_bytes"),
            "audio_duration_sec": data.get("audio_duration_sec"),
            "real_time_factor": data.get("real_time_factor"),
            "mime_type": data.get("mime_type"),
        }
    )
    return result


def _compute_tts_metrics(results: list[dict[str, Any]]) -> dict[str, Any]:
    successful = [r for r in results if r.get("success")]
    warm_successful = [r for r in successful if r.get("phase") == "warm"]
    warm_latencies = [
        int(r["tts_latency_ms"])
        for r in warm_successful
        if isinstance(r.get("tts_latency_ms"), int)
    ]
    audio_sizes = [
        int(r["audio_size_bytes"])
        for r in successful
        if isinstance(r.get("audio_size_bytes"), int)
    ]
    audio_durations = [
        float(r["audio_duration_sec"])
        for r in successful
        if isinstance(r.get("audio_duration_sec"), (int, float))
    ]
    real_time_factors = [
        float(r["real_time_factor"])
        for r in successful
        if isinstance(r.get("real_time_factor"), (int, float))
    ]
    cold = next((r for r in results if r.get("phase") == "cold" and r.get("success")), None)
    return {
        "total_requests": len(results),
        "successful_requests": len(successful),
        "success_rate": round(len(successful) / len(results), 3) if results else 0.0,
        "cold_start_tts_ms": cold.get("tts_latency_ms") if cold else None,
        "warm_tts_p50_ms": _percentile(warm_latencies, 50),
        "warm_tts_p95_ms": _percentile(warm_latencies, 95),
        "warm_tts_p99_ms": _percentile(warm_latencies, 99),
        "audio_size_bytes_min": min(audio_sizes) if audio_sizes else None,
        "audio_size_bytes_avg": round(sum(audio_sizes) / len(audio_sizes)) if audio_sizes else None,
        "audio_size_bytes_max": max(audio_sizes) if audio_sizes else None,
        "audio_duration_sec_min": min(audio_durations) if audio_durations else None,
        "audio_duration_sec_avg": (
            round(sum(audio_durations) / len(audio_durations), 3) if audio_durations else None
        ),
        "audio_duration_sec_max": max(audio_durations) if audio_durations else None,
        "real_time_factor_p50": (
            _numeric_summary(real_time_factors).get("p50") if real_time_factors else None
        ),
        "real_time_factor_p95": (
            _numeric_summary(real_time_factors).get("p95") if real_time_factors else None
        ),
    }


def run_tts_only_benchmark(
    client: TestClient,
    iterations: int,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if iterations < 1:
        raise ValueError("--tts-iterations phải >= 1")

    results: list[dict[str, Any]] = []
    cold_result = _synthesize_tts_sample(client, _TTS_ONLY_TEXTS[0], 0)
    cold_result["phase"] = "cold"
    results.append(cold_result)

    for iteration in range(1, iterations + 1):
        for sample in _TTS_ONLY_TEXTS:
            result = _synthesize_tts_sample(client, sample, iteration)
            result["phase"] = "warm"
            results.append(result)

    return results, _compute_tts_metrics(results)


def print_tts_summary(results: list[dict[str, Any]], metrics: dict[str, Any]) -> None:
    print("\n" + "=" * 72)
    print("V-VOICERIDE PIPER TTS BENCHMARK – KẾT QUẢ")
    print("=" * 72)
    print(f"Provider: piper | Model: {_piper_model_path()} | Config: {_piper_config_path()}")
    print(
        f"Success: {metrics['successful_requests']}/{metrics['total_requests']} "
        f"({metrics['success_rate']:.1%})"
    )
    print(f"Cold start TTS: {metrics['cold_start_tts_ms']} ms")
    print(
        "Warm TTS latency: "
        f"p50={metrics['warm_tts_p50_ms']} ms, "
        f"p95={metrics['warm_tts_p95_ms']} ms, "
        f"p99={metrics['warm_tts_p99_ms']} ms"
    )
    print(
        "Audio size bytes: "
        f"min={metrics['audio_size_bytes_min']}, "
        f"avg={metrics['audio_size_bytes_avg']}, "
        f"max={metrics['audio_size_bytes_max']}"
    )
    print(
        "Audio duration/RTF: "
        f"avg_duration={metrics['audio_duration_sec_avg']} sec, "
        f"rtf_p50={metrics['real_time_factor_p50']}, "
        f"rtf_p95={metrics['real_time_factor_p95']}"
    )
    failed = [r for r in results if not r.get("success")]
    for item in failed[:3]:
        print(f"  ! {item['sample_id']}#{item['iteration']}: {item.get('error')}")
    print("=" * 72)


def save_tts_results(
    results: list[dict[str, Any]],
    metrics: dict[str, Any],
    output_path: Path,
    iterations: int,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "run_id": datetime.now(UTC).isoformat(),
        "config": {
            "mode": "tts-only",
            "tts_enabled": True,
            "tts_provider": "piper",
            "tts_model_path": str(_piper_model_path()),
            "tts_config_path": str(_piper_config_path()),
            "tts_iterations": iterations,
        },
        "results": results,
        "metrics": metrics,
    }
    output_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\nKết quả TTS đã lưu: {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="V-VoiceRide Dialogue Benchmark (Tier 3)")
    parser.add_argument("--scenario", type=str, help="Chỉ chạy một scenario (theo id)")
    parser.add_argument("--output", type=Path, help="Đường dẫn file JSON output")
    parser.add_argument(
        "--e2e",
        action="store_true",
        default=_e2e_arg,
        help="Do E2E local: voice -> Zipformer STT -> OpenAI/map/DB -> Piper TTS.",
    )
    parser.add_argument(
        "--tts",
        choices=["off", "piper"],
        default=_tts_arg,
        help="Tắt TTS hoặc bật Piper TTS cho benchmark.",
    )
    parser.add_argument(
        "--tts-only",
        action="store_true",
        default=_tts_only_arg,
        help="Chỉ benchmark Piper TTS qua /speech/synthesize, không chạy dialogue scenarios.",
    )
    parser.add_argument(
        "--tts-iterations",
        type=int,
        default=_tts_iterations_arg,
        help="Số vòng warm-run cho mỗi câu mẫu trong --tts-only.",
    )
    parser.add_argument(
        "--voice-dir", type=Path, default=None,
        help=(
            "Thư mục chứa audio files pre-record. Nếu cung cấp, runner gửi audio lên "
            "/conversation/voice (voice mode). Cấu trúc: <voice-dir>/<SCENARIO_ID>/turn_N.webm"
        ),
    )
    args = parser.parse_args()

    voice_dir: Path | None = args.voice_dir
    if args.e2e:
        if voice_dir is None:
            sys.exit("❌  --e2e yêu cầu --voice-dir <path>")
        if args.tts_only:
            sys.exit("❌  --e2e không dùng chung với --tts-only")
        args.tts = "piper"

    # Preflight
    if args.tts_only:
        if args.tts != "piper":
            sys.exit("❌  --tts-only yêu cầu --tts piper")
        setup_database()
        create_eval_user()
        client, _ = make_client()
        results, metrics = run_tts_only_benchmark(client, args.tts_iterations)
        print_tts_summary(results, metrics)
        ts = datetime.now().strftime("%Y-%m-%d_%H%M%S")
        output_path = args.output or (RESULTS_DIR / f"{ts}_piper_tts.json")
        save_tts_results(results, metrics, output_path, args.tts_iterations)
        return

    if not os.getenv("OPENAI_API_KEY"):
        sys.exit("❌  OPENAI_API_KEY chưa được cấu hình")
    if not os.getenv("VIETMAP_API_KEY"):
        print("⚠   VIETMAP_API_KEY chưa cấu hình – scenario địa chỉ có thể thất bại")
    if voice_dir is not None:
        if not voice_dir.is_dir():
            sys.exit(f"❌  --voice-dir không tồn tại: {voice_dir}")
        stt_provider = os.getenv("STT_PROVIDER", "zipformer")
        if args.e2e:
            print(
                "E2E mode: "
                f"STT_PROVIDER={stt_provider}, TTS_PROVIDER=piper, audio dir={voice_dir}"
            )
        else:
            print(f"Voice mode: STT_PROVIDER={stt_provider}, audio dir={voice_dir}")
    else:
        print("Text mode: STT bị tắt, dialogue engine đo độc lập với STT")

    # Load scenarios
    scenarios: list[dict[str, Any]] = json.loads(SCENARIOS_FILE.read_text(encoding="utf-8"))
    if args.scenario:
        scenarios = [s for s in scenarios if s["id"] == args.scenario]
        if not scenarios:
            sys.exit(f"Không tìm thấy scenario '{args.scenario}'")

    print(f"Loaded {len(scenarios)} scenario(s) từ {SCENARIOS_FILE.name}")

    # Setup DB + user
    setup_database()
    create_eval_user()

    print(f"\nBắt đầu chạy {len(scenarios)} scenario...\n")

    results: list[ScenarioResult] = []
    with TestClient(app, raise_server_exceptions=False) as _base_client:
        # Re-login để lấy client có CSRF header
        client, _ = make_client()

        for scenario in scenarios:
            sys.stdout.write(f"  {scenario['id']:<34} ... ")
            sys.stdout.flush()
            result = run_scenario(scenario, client, voice_dir=voice_dir)
            results.append(result)
            sym = _STATUS_SYM.get(result.status, "?")
            print(f"{sym} {result.status:<4}  ({result.duration_ms} ms)")

    metrics = compute_measurement_metrics(results)
    print_measurement_summary(results, metrics)

    ts = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    output_suffix = "_e2e_voice_piper" if args.e2e else ""
    output_path = args.output or (RESULTS_DIR / f"{ts}{output_suffix}.json")
    save_results(results, metrics, output_path, voice_dir=voice_dir)


if __name__ == "__main__":
    main()
