"""
app/core/email_service.py
-------------------------
Production-grade email dispatch service for EDU-VISION.
Sends branded, responsive HTML & plain-text verification OTPs and notification emails.

Official Sender:
  From: "EDU VISION" <eduvision2027@gmail.com>
"""

from __future__ import annotations

import logging
import smtplib
import threading
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional

from app.core.config import settings

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# HTML Email Templates
# ---------------------------------------------------------------------------

def _build_otp_html(
    otp_code: str,
    recipient_name: Optional[str] = None,
    purpose: str = "Identity Verification",
) -> str:
    """Render a premium responsive HTML email for OTP verification."""
    name_display = recipient_name.strip() if recipient_name and recipient_name.strip() else "Learner"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>EDU VISION Verification Code</title>
  <style>
    body {{
      margin: 0;
      padding: 0;
      background-color: #f8fafc;
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
      color: #1e293b;
      -webkit-font-smoothing: antialiased;
    }}
    .email-container {{
      max-width: 560px;
      margin: 40px auto;
      background: #ffffff;
      border-radius: 16px;
      overflow: hidden;
      border: 1px solid #e2e8f0;
      box-shadow: 0 10px 25px -5px rgba(15, 23, 42, 0.08);
    }}
    .header {{
      background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 100%);
      padding: 36px 32px 30px;
      text-align: center;
    }}
    .header-badge {{
      display: inline-block;
      padding: 4px 12px;
      background: rgba(6, 182, 212, 0.15);
      border: 1px solid rgba(6, 182, 212, 0.4);
      border-radius: 9999px;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.8px;
      color: #38bdf8;
      text-transform: uppercase;
      margin-bottom: 12px;
    }}
    .header h1 {{
      margin: 0;
      font-size: 26px;
      font-weight: 800;
      color: #ffffff;
      letter-spacing: -0.5px;
    }}
    .header p {{
      margin: 8px 0 0;
      color: #94a3b8;
      font-size: 13px;
    }}
    .body-content {{
      padding: 32px;
    }}
    .greeting {{
      font-size: 17px;
      font-weight: 600;
      color: #0f172a;
      margin-bottom: 12px;
    }}
    .message {{
      font-size: 14px;
      line-height: 1.6;
      color: #475569;
      margin-bottom: 24px;
    }}
    .otp-card {{
      background: linear-gradient(180deg, #eff6ff 0%, #f8fafc 100%);
      border: 2px dashed #3b82f6;
      border-radius: 14px;
      padding: 24px;
      text-align: center;
      margin: 28px 0;
    }}
    .otp-label {{
      font-size: 12px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 1.5px;
      color: #2563eb;
      margin-bottom: 8px;
    }}
    .otp-value {{
      font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, Courier, monospace;
      font-size: 38px;
      font-weight: 800;
      letter-spacing: 10px;
      color: #1d4ed8;
      margin: 4px 0;
      text-indent: 10px;
    }}
    .otp-expiry {{
      font-size: 12px;
      color: #64748b;
      margin-top: 8px;
    }}
    .security-notice {{
      background: #f1f5f9;
      border-left: 4px solid #6366f1;
      border-radius: 6px;
      padding: 12px 16px;
      font-size: 12px;
      color: #475569;
      line-height: 1.5;
      margin-bottom: 24px;
    }}
    .footer {{
      background: #f8fafc;
      border-top: 1px solid #e2e8f0;
      padding: 24px 32px;
      text-align: center;
      font-size: 12px;
      color: #94a3b8;
      line-height: 1.6;
    }}
    .footer strong {{
      color: #64748b;
    }}
  </style>
</head>
<body>
  <div class="email-container">
    <div class="header">
      <div class="header-badge">VTU Academic Intelligence</div>
      <h1>EDU VISION</h1>
      <p>Official Verification & Security Notice</p>
    </div>
    <div class="body-content">
      <div class="greeting">Hello {name_display},</div>
      <div class="message">
        You requested a one-time verification code for your <strong>EDU VISION</strong> account ({purpose}).
        Please enter the verification code below to confirm your request:
      </div>

      <div class="otp-card">
        <div class="otp-label">One-Time Verification Code</div>
        <div class="otp-value">{otp_code}</div>
        <div class="otp-expiry">⏱ Valid for 15 minutes only</div>
      </div>

      <div class="security-notice">
        <strong>Security Tip:</strong> Never share your verification code with anyone. EDU VISION administrators will never ask for your OTP. If you did not make this request, you can safely disregard this email.
      </div>
    </div>
    <div class="footer">
      Sent automatically by <strong>EDU VISION Academic Platform</strong>.<br>
      Official institutional dispatch: <a href="mailto:eduvision2027@gmail.com" style="color: #6366f1; text-decoration: none;">eduvision2027@gmail.com</a><br>
      &copy; 2026 EDU VISION. All rights reserved.
    </div>
  </div>
</body>
</html>
"""


def _build_approval_html(
    recipient_name: Optional[str] = None,
    role: str = "Student",
    institution_name: Optional[str] = None,
) -> str:
    """Render a congratulatory HTML email for account approval."""
    name_display = recipient_name.strip() if recipient_name and recipient_name.strip() else "User"
    inst_display = institution_name or "Your Institution"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Account Approved - EDU VISION</title>
  <style>
    body {{
      margin: 0; padding: 0; background-color: #f8fafc;
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
      color: #1e293b;
    }}
    .email-container {{
      max-width: 560px; margin: 40px auto; background: #ffffff;
      border-radius: 16px; overflow: hidden; border: 1px solid #e2e8f0;
      box-shadow: 0 10px 25px -5px rgba(15, 23, 42, 0.08);
    }}
    .header {{
      background: linear-gradient(135deg, #065f46 0%, #0f172a 100%);
      padding: 36px 32px; text-align: center; color: #fff;
    }}
    .body-content {{ padding: 32px; }}
    .badge {{
      display: inline-block; padding: 4px 12px; background: #dcfce7;
      color: #166534; border-radius: 9999px; font-size: 11px; font-weight: 700;
      text-transform: uppercase; margin-bottom: 12px;
    }}
    .btn {{
      display: inline-block; padding: 12px 28px; background: linear-gradient(135deg, #06b6d4, #6366f1);
      color: #ffffff; text-decoration: none; border-radius: 10px; font-weight: 700; font-size: 14px;
      margin: 20px 0;
    }}
    .footer {{
      background: #f8fafc; border-top: 1px solid #e2e8f0; padding: 20px 32px;
      text-align: center; font-size: 12px; color: #94a3b8;
    }}
  </style>
</head>
<body>
  <div class="email-container">
    <div class="header">
      <span class="badge">Account Activated</span>
      <h1 style="margin: 8px 0 0; font-size: 24px;">Welcome to EDU VISION</h1>
      <p style="margin: 6px 0 0; color: #a7f3d0; font-size: 13px;">Institution Approved</p>
    </div>
    <div class="body-content">
      <h2 style="font-size: 18px; color: #0f172a;">Hello {name_display},</h2>
      <p style="font-size: 14px; line-height: 1.6; color: #475569;">
        Great news! Your <strong>{role.capitalize()}</strong> account for <strong>{inst_display}</strong> has been officially approved and activated by your institution administrator.
      </p>
      <p style="font-size: 14px; line-height: 1.6; color: #475569;">
        You can now log in to the EDU VISION portal to access your personalized academic analytics, VTU curriculum intelligence, and learning tools.
      </p>
      <div style="text-align: center;">
        <a href="http://localhost:8443/#/login" class="btn">Log In to EDU VISION &rarr;</a>
      </div>
    </div>
    <div class="footer">
      Dispatched by <strong>EDU VISION</strong> &bull; <a href="mailto:eduvision2027@gmail.com" style="color: #6366f1;">eduvision2027@gmail.com</a>
    </div>
  </div>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# Synchronous SMTP Transport
# ---------------------------------------------------------------------------

def _send_smtp_sync(
    to_email: str,
    subject: str,
    html_body: str,
    text_body: Optional[str] = None,
) -> bool:
    """
    Synchronous SMTP dispatch with dual-credential fallback.
    Ensures outgoing email always has From: "EDU VISION" <eduvision2027@gmail.com>.
    """
    if settings.TESTING:
        logger.info("[TESTING MODE] Suppressed email dispatch to %s (Subject: %s)", to_email, subject)
        return True

    from_email = settings.SMTP_FROM_EMAIL or "eduvision2027@gmail.com"
    from_name = settings.SMTP_FROM_NAME or "EDU VISION"
    from_header = f'"{from_name}" <{from_email}>'

    # Build MIME message
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = from_header
    msg["To"] = to_email
    msg["Reply-To"] = from_email

    if text_body:
        msg.attach(MIMEText(text_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    # Credential candidates: primary first, fallback second
    primary_user = settings.SMTP_USERNAME
    primary_pass = settings.SMTP_PASSWORD
    fallback_user = settings.SMTP_FALLBACK_USERNAME
    fallback_pass = settings.SMTP_FALLBACK_PASSWORD

    auth_attempts = []
    if primary_user and primary_pass:
        auth_attempts.append((primary_user, primary_pass, "primary"))
    if fallback_user and fallback_pass and (fallback_user != primary_user or fallback_pass != primary_pass):
        auth_attempts.append((fallback_user, fallback_pass, "fallback"))

    # If no credentials configured, try without authentication (e.g. local relay)
    if not auth_attempts:
        auth_attempts.append((None, None, "unauthenticated"))

    last_error: Optional[Exception] = None

    for auth_user, auth_pass, mode in auth_attempts:
        try:
            logger.info("Attempting SMTP delivery to %s via %s:%s (mode=%s)", to_email, settings.SMTP_HOST, settings.SMTP_PORT, mode)

            if settings.SMTP_PORT == 465:
                server = smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=12)
            else:
                server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=12)

            server.ehlo()
            if settings.SMTP_TLS and settings.SMTP_PORT != 465:
                server.starttls()
                server.ehlo()

            if auth_user and auth_pass:
                server.login(auth_user, auth_pass)

            # Note: envelope sender uses from_email
            server.sendmail(from_email, [to_email], msg.as_string())
            server.quit()

            logger.info("Successfully delivered email to %s (Subject: %s, from: %s, via=%s)", to_email, subject, from_email, mode)
            return True

        except (smtplib.SMTPAuthenticationError, smtplib.SMTPException, Exception) as ex:
            last_error = ex
            logger.warning("SMTP delivery attempt failed for mode=%s (%s): %s", mode, auth_user, ex)
            continue

    logger.error(
        "Failed to send email to %s after exhausting all auth modes. Last error: %s. "
        "Please check SMTP settings in backend/.env for %s.",
        to_email, last_error, from_email,
    )
    return False


# ---------------------------------------------------------------------------
# Public Email Dispatch API (Non-blocking Asynchronous)
# ---------------------------------------------------------------------------

def send_email_async(
    to_email: str,
    subject: str,
    html_body: str,
    text_body: Optional[str] = None,
) -> None:
    """
    Dispatch an email asynchronously in a detached daemon thread.
    Prevents blocking FastAPI HTTP request handlers.
    """
    thread = threading.Thread(
        target=_send_smtp_sync,
        args=(to_email, subject, html_body, text_body),
        daemon=True,
        name=f"email-worker-{to_email}",
    )
    thread.start()


def send_otp_email(
    to_email: str,
    otp_code: str,
    recipient_name: Optional[str] = None,
    purpose: str = "Identity Verification",
) -> None:
    """
    Send a 6-digit OTP code to a user from official address eduvision2027@gmail.com.
    Dispatches asynchronously in background.
    """
    subject = f"{otp_code} is your EDU VISION verification code"
    text_body = (
        f"Hello {recipient_name or 'Learner'},\n\n"
        f"Your EDU VISION one-time verification code is: {otp_code}\n\n"
        f"This code is valid for 15 minutes. Never share this code with anyone.\n\n"
        f"Official Sender: eduvision2027@gmail.com\n"
        f"— EDU VISION Academic Platform"
    )
    html_body = _build_otp_html(
        otp_code=otp_code,
        recipient_name=recipient_name,
        purpose=purpose,
    )

    send_email_async(
        to_email=to_email,
        subject=subject,
        html_body=html_body,
        text_body=text_body,
    )


def send_account_approved_email(
    to_email: str,
    recipient_name: Optional[str] = None,
    role: str = "Student",
    institution_name: Optional[str] = None,
) -> None:
    """
    Send an account approval and activation email to a student/teacher.
    """
    subject = "Your EDU VISION Account has been Approved & Activated!"
    text_body = (
        f"Hello {recipient_name or 'User'},\n\n"
        f"Your {role} account for {institution_name or 'your institution'} has been approved and activated by your administrator.\n\n"
        f"You can now log in at: http://localhost:8443/#/login\n\n"
        f"— EDU VISION Academic Platform (eduvision2027@gmail.com)"
    )
    html_body = _build_approval_html(
        recipient_name=recipient_name,
        role=role,
        institution_name=institution_name,
    )

    send_email_async(
        to_email=to_email,
        subject=subject,
        html_body=html_body,
        text_body=text_body,
    )
