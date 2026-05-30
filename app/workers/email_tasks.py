import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from loguru import logger

from app.core.config import settings
from app.workers.celery_app import celery_app


def _send_email(to: str, subject: str, html_body: str) -> None:
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
    msg["To"] = to
    msg.attach(MIMEText(html_body, "html"))

    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
        server.starttls()
        server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
        server.sendmail(settings.SMTP_FROM_EMAIL, to, msg.as_string())


@celery_app.task(name="app.workers.email_tasks.send_verification_email_task", bind=True, max_retries=3)
def send_verification_email_task(self, email: str, full_name: str, token: str) -> None:
    try:
        verify_url = f"{settings.FRONTEND_URL}/verify-email?token={token}"
        html = f"""
        <html><body>
        <h2>Welcome to SmartMenuQR, {full_name}!</h2>
        <p>Please verify your email by clicking the link below:</p>
        <a href="{verify_url}" style="padding:12px 24px;background:#FF6B35;color:white;text-decoration:none;border-radius:4px;">
            Verify Email
        </a>
        <p>This link expires in 24 hours.</p>
        </body></html>
        """
        _send_email(email, "Verify your SmartMenuQR email", html)
        logger.info(f"Verification email sent to {email}")
    except Exception as exc:
        logger.error(f"Failed to send verification email to {email}: {exc}")
        raise self.retry(exc=exc, countdown=60)


@celery_app.task(name="app.workers.email_tasks.send_password_reset_email_task", bind=True, max_retries=3)
def send_password_reset_email_task(self, email: str, full_name: str, token: str) -> None:
    try:
        reset_url = f"{settings.FRONTEND_URL}/reset-password?token={token}"
        html = f"""
        <html><body>
        <h2>Password Reset Request</h2>
        <p>Hi {full_name}, click below to reset your password. This link expires in 1 hour.</p>
        <a href="{reset_url}" style="padding:12px 24px;background:#FF6B35;color:white;text-decoration:none;border-radius:4px;">
            Reset Password
        </a>
        <p>If you didn't request this, ignore this email.</p>
        </body></html>
        """
        _send_email(email, "Reset your SmartMenuQR password", html)
        logger.info(f"Password reset email sent to {email}")
    except Exception as exc:
        logger.error(f"Failed to send password reset email to {email}: {exc}")
        raise self.retry(exc=exc, countdown=60)
