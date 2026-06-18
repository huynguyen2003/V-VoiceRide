from pathlib import Path

from dotenv import load_dotenv


def load_app_env() -> None:
    """Load cấu hình từ file .env ở thư mục gốc dự án."""

    env_path = Path(__file__).resolve().parents[2] / ".env"
    load_dotenv(env_path)
