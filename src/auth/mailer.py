from __future__ import annotations

import logging
import os
import smtplib
from email.message import EmailMessage

logger = logging.getLogger(__name__)


class EmailDeliveryError(RuntimeError):
    """Raised when SMTP delivery fails."""


def send_verification_email(to_email: str, verify_url: str) -> None:
    host = os.getenv("SMTP_HOST", "").strip()
    from_email = os.getenv("SMTP_FROM_EMAIL", "no-reply@v-voiceride.local").strip()
    if not host:
        logger.info("Verification link for %s: %s", to_email, verify_url)
        return

    message = EmailMessage()
    message["Subject"] = "Xác minh email V-VoiceRide"
    message["From"] = from_email
    message["To"] = to_email
    message.set_content(
        "Chào bạn,\n\n"
        "Hãy mở liên kết sau để xác minh email và kích hoạt tài khoản V-VoiceRide:\n\n"
        f"{verify_url}\n\n"
        "Nếu bạn không đăng ký tài khoản này, hãy bỏ qua email."
    )

    port = int(os.getenv("SMTP_PORT", "587"))
    username = os.getenv("SMTP_USERNAME", "").strip()
    password = os.getenv("SMTP_PASSWORD", "")
    use_tls = os.getenv("SMTP_USE_TLS", "true").strip().lower() == "true"

    try:
        with smtplib.SMTP(host, port, timeout=10) as smtp:
            if use_tls:
                smtp.starttls()
            if username:
                smtp.login(username, password)
            smtp.send_message(message)
    except Exception as exc:
        raise EmailDeliveryError("Could not send verification email.") from exc

