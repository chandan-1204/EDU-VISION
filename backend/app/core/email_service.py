"""
app/core/email_service.py
-------------------------
Production-grade email dispatch service for EDU-VISION.
Sends branded, HTML-escaped verification OTP, onboarding, password reset,
and account-approval emails.
"""

from __future__ import annotations

import html
import logging
import smtplib
import threading
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional
from urllib.parse import quote

from app.core.config import settings

logger = logging.getLogger(__name__)


def _login_url() -> str:
    return f"{settings.FRONTEND_URL.rstrip('/')}/login"


def _build_otp_html(
    otp_code: str,
    recipient_name: Optional[str] = None,
    purpose: str = "Identity Verification",
) -> str:
    """Render an HTML-escaped email for OTP verification."""
    name_display = html.escape(recipient_name.strip() if recipient_name and recipient_name.strip() else "Learner")
    purpose_display = html.escape(purpose or "Identity Verification")
    otp_display = html.escape(str(otp_code))
    sender_display = html.escape(settings.SMTP_FROM_EMAIL)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>EDU VISION Verification Code</title>
</head>
<body style="margin:0;padding:0;background-color:#f8fafc;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#1e293b;">
  <div style="max-width:560px;margin:40px auto;background:#fff;border-radius:16px;overflow:hidden;border:1px solid #e2e8f0;">
    <div style="background:linear-gradient(135deg,#0f172a 0%,#1e1b4b 100%);padding:36px 32px 30px;text-align:center;">
      <h1 style="margin:0;font-size:26px;font-weight:800;color:#fff;">EDU VISION</h1>
      <p style="margin:8px 0 0;color:#94a3b8;font-size:13px;">Official Verification &amp; Security Notice</p>
    </div>
    <div style="padding:32px;">
      <div style="font-size:17px;font-weight:600;color:#0f172a;margin-bottom:12px;">Hello {name_display},</div>
      <p style="font-size:14px;line-height:1.6;color:#475569;margin-bottom:24px;">
        You requested a one-time verification code for your <strong>EDU VISION</strong> account ({purpose_display}).
        Please enter the verification code below:
      </p>
      <div style="background:#eff6ff;border:2px dashed #3b82f6;border-radius:14px;padding:24px;text-align:center;margin:28px 0;">
        <div style="font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:1.5px;color:#2563eb;margin-bottom:8px;">One-Time Verification Code</div>
        <div style="font-family:Consolas,Menlo,monospace;font-size:38px;font-weight:800;letter-spacing:10px;color:#1d4ed8;">{otp_display}</div>
        <div style="font-size:12px;color:#64748b;margin-top:8px;">Valid for 15 minutes only</div>
      </div>
      <p style="font-size:12px;color:#475569;line-height:1.5;background:#f1f5f9;border-left:4px solid #6366f1;padding:12px 16px;border-radius:6px;">
        <strong>Security Tip:</strong> Never share your verification code with anyone. If you did not make this request, safely disregard this email.
      </p>
    </div>
    <div style="background:#f8fafc;border-top:1px solid #e2e8f0;padding:20px 32px;text-align:center;font-size:12px;color:#94a3b8;">
      Dispatched by <strong>EDU VISION Academic Platform</strong> ({sender_display})
    </div>
  </div>
</body>
</html>"""


def _build_approval_html(
    recipient_name: Optional[str] = None,
    role: str = "Student",
    institution_name: Optional[str] = None,
) -> str:
    """Render an HTML-escaped email for account approval."""
    name_display = html.escape(recipient_name.strip() if recipient_name and recipient_name.strip() else "User")
    role_display = html.escape((role or "Student").capitalize())
    inst_display = html.escape(institution_name or "Your Institution")
    login_href = html.escape(_login_url(), quote=True)
    sender_display = html.escape(settings.SMTP_FROM_EMAIL)

    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Account Approved - EDU VISION</title></head>
<body style="margin:0;padding:0;background-color:#f8fafc;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#1e293b;">
  <div style="max-width:560px;margin:40px auto;background:#fff;border-radius:16px;overflow:hidden;border:1px solid #e2e8f0;">
    <div style="background:linear-gradient(135deg,#065f46 0%,#0f172a 100%);padding:36px 32px;text-align:center;color:#fff;">
      <h1 style="margin:8px 0 0;font-size:24px;">Welcome to EDU VISION</h1>
      <p style="margin:6px 0 0;color:#a7f3d0;font-size:13px;">Institution Approved</p>
    </div>
    <div style="padding:32px;">
      <h2 style="font-size:18px;color:#0f172a;">Hello {name_display},</h2>
      <p style="font-size:14px;line-height:1.6;color:#475569;">
        Your <strong>{role_display}</strong> account for <strong>{inst_display}</strong> has been approved and activated by your institution administrator.
      </p>
      <div style="text-align:center;margin:24px 0;">
        <a href="{login_href}" style="display:inline-block;padding:12px 28px;background:#4f46e5;color:#fff;text-decoration:none;border-radius:10px;font-weight:700;font-size:14px;">Log In to EDU VISION &rarr;</a>
      </div>
    </div>
    <div style="background:#f8fafc;border-top:1px solid #e2e8f0;padding:20px 32px;text-align:center;font-size:12px;color:#94a3b8;">
      Dispatched by <strong>EDU VISION</strong> ({sender_display})
    </div>
  </div>
</body>
</html>"""


def _build_token_action_html(
    recipient_name: Optional[str],
    action_title: str,
    description: str,
    action_url: str,
    button_label: str,
    expires_minutes: int,
) -> str:
    """Render an HTML-escaped onboarding / password-reset action email."""
    name_display = html.escape(recipient_name.strip() if recipient_name and recipient_name.strip() else "User")
    title_display = html.escape(action_title)
    desc_display = html.escape(description)
    label_display = html.escape(button_label)
    safe_url = html.escape(action_url, quote=True)
    sender_display = html.escape(settings.SMTP_FROM_EMAIL)

    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>{title_display} - EDU VISION</title></head>
<body style="margin:0;padding:0;background-color:#f8fafc;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#1e293b;">
  <div style="max-width:560px;margin:40px auto;background:#fff;border-radius:16px;overflow:hidden;border:1px solid #e2e8f0;">
    <div style="background:linear-gradient(135deg,#0f172a 0%,#1e1b4b 100%);padding:32px;text-align:center;color:#fff;">
      <h1 style="margin:0;font-size:24px;">EDU VISION</h1>
      <p style="margin:8px 0 0;color:#94a3b8;font-size:13px;">{title_display}</p>
    </div>
    <div style="padding:32px;">
      <h2 style="font-size:18px;color:#0f172a;">Hello {name_display},</h2>
      <p style="font-size:14px;line-height:1.6;color:#475569;">{desc_display}</p>
      <div style="text-align:center;margin:24px 0;">
        <a href="{safe_url}" style="display:inline-block;padding:12px 28px;background:#4f46e5;color:#fff;text-decoration:none;border-radius:10px;font-weight:700;font-size:14px;">{label_display}</a>
      </div>
      <p style="font-size:12px;color:#64748b;line-height:1.5;">
        This link expires in {expires_minutes} minutes and can only be used once. If you did not expect this email, you may safely ignore it.
      </p>
    </div>
    <div style="background:#f8fafc;border-top:1px solid #e2e8f0;padding:20px 32px;text-align:center;font-size:12px;color:#94a3b8;">
      Dispatched by <strong>EDU VISION</strong> ({sender_display})
    </div>
  </div>
</body>
</html>"""


def _send_smtp_sync(
    to_email: str,
    subject: str,
    html_body: str,
    text_body: Optional[str] = None,
) -> bool:
    """Synchronous SMTP dispatch with proper socket cleanup and credential fallback."""
    if settings.TESTING:
        logger.info("[TESTING MODE] Suppressed email dispatch (Subject: %s)", subject)
        return True

    from_email = settings.SMTP_FROM_EMAIL
    from_name = settings.SMTP_FROM_NAME or "EDU VISION"
    from_header = f'"{from_name}" <{from_email}>'

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = from_header
    msg["To"] = to_email
    msg["Reply-To"] = from_email

    if text_body:
        msg.attach(MIMEText(text_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    auth_attempts = []
    if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
        auth_attempts.append((settings.SMTP_USERNAME, settings.SMTP_PASSWORD, "primary"))
    if (
        settings.SMTP_FALLBACK_USERNAME
        and settings.SMTP_FALLBACK_PASSWORD
        and (
            settings.SMTP_FALLBACK_USERNAME != settings.SMTP_USERNAME
            or settings.SMTP_FALLBACK_PASSWORD != settings.SMTP_PASSWORD
        )
    ):
        auth_attempts.append((settings.SMTP_FALLBACK_USERNAME, settings.SMTP_FALLBACK_PASSWORD, "fallback"))
    if not auth_attempts:
        logger.warning("SMTP credentials are not configured; skipping email delivery.")
        return False

    last_error: Optional[Exception] = None

    for auth_user, auth_pass, mode in auth_attempts:
        server = None
        try:
            logger.info(
                "Attempting SMTP delivery via %s:%s (mode=%s)",
                settings.SMTP_HOST,
                settings.SMTP_PORT,
                mode,
            )
            if settings.SMTP_PORT == 465:
                server = smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=12)
            else:
                server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=12)

            server.ehlo()
            if settings.SMTP_TLS and settings.SMTP_PORT != 465:
                server.starttls()
                server.ehlo()
            server.login(auth_user, auth_pass)
            server.sendmail(from_email, [to_email], msg.as_string())
            logger.info("Successfully delivered email (mode=%s)", mode)
            return True
        except Exception as ex:
            last_error = ex
            logger.warning("SMTP delivery attempt failed for mode=%s: %s", mode, type(ex).__name__)
        finally:
            if server is not None:
                try:
                    server.quit()
                except Exception:
                    try:
                        server.close()
                    except Exception:
                        pass

    logger.error("Failed to send email after exhausting configured SMTP modes: %s", type(last_error).__name__ if last_error else "unknown")
    return False


def send_email_async(
    to_email: str,
    subject: str,
    html_body: str,
    text_body: Optional[str] = None,
) -> None:
    """Dispatch email in a background thread so HTTP handlers stay non-blocking."""
    thread = threading.Thread(
        target=_send_smtp_sync,
        args=(to_email, subject, html_body, text_body),
        daemon=True,
        name="edu-vision-email-worker",
    )
    thread.start()


def send_otp_email(
    to_email: str,
    otp_code: str,
    recipient_name: Optional[str] = None,
    purpose: str = "Identity Verification",
) -> None:
    subject = "Your EDU VISION verification code"
    text_body = (
        f"Hello {recipient_name or 'Learner'},\n\n"
        f"Your EDU VISION one-time verification code is: {otp_code}\n"
        f"This code is valid for 15 minutes. Never share it with anyone.\n"
    )
    html_body = _build_otp_html(otp_code=otp_code, recipient_name=recipient_name, purpose=purpose)
    send_email_async(to_email=to_email, subject=subject, html_body=html_body, text_body=text_body)


def send_account_approved_email(
    to_email: str,
    recipient_name: Optional[str] = None,
    role: str = "Student",
    institution_name: Optional[str] = None,
) -> None:
    subject = "Your EDU VISION Account has been Approved & Activated!"
    login_url = _login_url()
    text_body = (
        f"Hello {recipient_name or 'User'},\n\n"
        f"Your {role} account for {institution_name or 'your institution'} has been approved.\n"
        f"Log in at: {login_url}\n"
    )
    html_body = _build_approval_html(recipient_name=recipient_name, role=role, institution_name=institution_name)
    send_email_async(to_email=to_email, subject=subject, html_body=html_body, text_body=text_body)


def send_password_reset_email(
    to_email: str,
    reset_token: str,
    recipient_name: Optional[str] = None,
    expires_minutes: int = 30,
) -> None:
    action_url = f"{settings.FRONTEND_URL.rstrip('/')}/reset-password?token={quote(reset_token)}"
    subject = "Reset your EDU VISION password"
    text_body = (
        f"Hello {recipient_name or 'User'},\n\n"
        f"Use the single-use link below to reset your password (expires in {expires_minutes} minutes):\n"
        f"{action_url}\n"
    )
    html_body = _build_token_action_html(
        recipient_name=recipient_name,
        action_title="Password Reset Request",
        description="We received a request to reset your EDU VISION password. Click below to choose a new password.",
        action_url=action_url,
        button_label="Reset Password",
        expires_minutes=expires_minutes,
    )
    send_email_async(to_email=to_email, subject=subject, html_body=html_body, text_body=text_body)


def send_onboarding_email(
    to_email: str,
    setup_token: str,
    recipient_name: Optional[str] = None,
    role: str = "User",
    institution_name: Optional[str] = None,
    expires_minutes: int = 1440,
) -> None:
    action_url = f"{settings.FRONTEND_URL.rstrip('/')}/reset-password?token={quote(setup_token)}&mode=onboarding"
    subject = "Set up your EDU VISION account"
    text_body = (
        f"Hello {recipient_name or 'User'},\n\n"
        f"An administrator provisioned a {role} account for you at {institution_name or 'your institution'}.\n"
        f"Set your password using this single-use link (expires in {expires_minutes // 60} hours):\n"
        f"{action_url}\n"
    )
    html_body = _build_token_action_html(
        recipient_name=recipient_name,
        action_title="Account Provisioned — Set Password",
        description=f"Your {role} account for {institution_name or 'your institution'} is ready. Set your password to sign in.",
        action_url=action_url,
        button_label="Set Your Password",
        expires_minutes=expires_minutes,
    )
    send_email_async(to_email=to_email, subject=subject, html_body=html_body, text_body=text_body)
