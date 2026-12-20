import smtplib
import ssl
from email.message import EmailMessage
from app.core.config import Settings


def send_password_reset_email(settings: Settings, recipient: str, token: str) -> None:
    if not settings.smtp_host or not settings.smtp_sender:
        raise ValueError("SMTP host and sender must be configured")

    message = EmailMessage()
    message["Subject"] = "Reset your LINGUAMIND password"
    message["From"] = settings.smtp_sender
    message["To"] = recipient
    message.set_content(
        "Use this link within 30 minutes to reset your password:\n\n"
        f"{settings.frontend_url.rstrip('/')}/reset-password?token={token}\n\n"
        "If you did not request this, you can ignore this email."
    )

    if settings.smtp_use_ssl:
        with smtplib.SMTP_SSL(
            settings.smtp_host,
            settings.smtp_port,
            timeout=10,
            context=ssl.create_default_context(),
        ) as server:
            if settings.smtp_username:
                server.login(settings.smtp_username, settings.smtp_password or "")
            server.send_message(message)
    else:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as server:
            if settings.smtp_use_tls:
                server.starttls(context=ssl.create_default_context())
            if settings.smtp_username:
                server.login(settings.smtp_username, settings.smtp_password or "")
            server.send_message(message)
