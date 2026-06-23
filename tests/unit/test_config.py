import os

from core import load_app_env


def test_load_app_env_loads_project_env() -> None:
    os.environ.pop("OPENAI_STT_MODEL", None)

    load_app_env()

    assert os.environ["OPENAI_STT_MODEL"] == "gpt-4o-mini-transcribe"
