"""
Email Service for MedBotPro
Primary: SendGrid API
Fallback: Gmail SMTP
"""

import os
import random
import string
import time
from datetime import datetime

# In-memory OTP store (keyed by email): {email: {otp, expires_at}}
_OTP_STORE: dict = {}


# ── OTP Generation & Verification ─────────────────────────────────────────────

def _generate_otp(length: int = 6) -> str:
    """Generate a numeric OTP."""
    return ''.join(random.choices(string.digits, k=length))


def generate_and_store_otp(email: str) -> str:
    """Generate OTP and store it with 5-minute expiry (per user request)."""
    otp = _generate_otp()
    _OTP_STORE[email.lower()] = {
        "otp": otp,
        "expires_at": time.time() + 300  # 5 minutes
    }
    print(f"[OTP] Generated for {email}: {otp}")
    return otp


def verify_otp(email: str, otp: str) -> bool:
    """Verify OTP for email. Returns True if valid and not expired."""
    email = email.lower().strip()
    record = _OTP_STORE.get(email)
    if not record:
        return False
    if time.time() > record["expires_at"]:
        del _OTP_STORE[email]
        return False
    if record["otp"] != str(otp).strip():
        return False
    del _OTP_STORE[email]
    return True


# ── SendGrid Email Sender ──────────────────────────────────────────────────────

def _send_via_sendgrid(to_email: str, subject: str, html_body: str) -> bool:
    """Send email using SendGrid API."""
    api_key = os.getenv("SENDGRID_API_KEY", "")
    from_email = os.getenv("SENDGRID_FROM_EMAIL", "noreply@medbotpro.com")
    from_name = os.getenv("SENDGRID_FROM_NAME", "MedBotPro")

    if not api_key or not api_key.startswith("SG."):
        print("[SendGrid] API key not configured or invalid.")
        return False

    try:
        import urllib.request
        import urllib.error
        import json

        payload = json.dumps({
            "personalizations": [{"to": [{"email": to_email}]}],
            "from": {"email": from_email, "name": from_name},
            "subject": subject,
            "content": [{"type": "text/html", "value": html_body}]
        }).encode("utf-8")

        req = urllib.request.Request(
            url="https://api.sendgrid.com/v3/mail/send",
            data=payload,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            method="POST"
        )

        with urllib.request.urlopen(req, timeout=10) as response:
            status = response.getcode()
            if status in (200, 202):
                print(f"[SendGrid] Email sent to {to_email} — Status: {status}")
                return True

    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="ignore")
        print(f"[SendGrid] HTTP Error {e.code}: {body[:200]}")
    except Exception as e:
        print(f"[SendGrid] Error: {e}")

    return False


def _send_via_gmail(to_email: str, subject: str, html_body: str) -> bool:
    """Send email via Gmail SMTP as fallback."""
    import smtplib
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart

    user = os.getenv("EMAIL_USER", "")
    password = os.getenv("EMAIL_PASSWORD", "")

    if not user or not password:
        print("[Gmail] EMAIL_USER/EMAIL_PASSWORD not configured.")
        return False

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = f"MedBotPro <{user}>"
        msg["To"] = to_email
        msg.attach(MIMEText(html_body, "html"))

        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.ehlo()
            server.starttls()
            server.login(user, password)
            server.sendmail(user, to_email, msg.as_string())

        print(f"[Gmail] Email sent to {to_email}: {subject}")
        return True
    except Exception as e:
        print(f"[Gmail] Failed: {e}")
        return False


def send_email(to_email: str, subject: str, html_body: str) -> bool:
    """
    Main send_email function.
    Tries SendGrid first, falls back to Gmail SMTP.
    """
    # Try SendGrid first
    if _send_via_sendgrid(to_email, subject, html_body):
        return True

    # Fallback to Gmail
    if _send_via_gmail(to_email, subject, html_body):
        return True

    print(f"[Email] All send methods failed for {to_email}")
    return False


# ── Email Templates ────────────────────────────────────────────────────────────

def send_password_reset_email(to_email: str, otp: str) -> bool:
    """Send password reset OTP email via SendGrid."""
    subject = "MedBotPro — Password Reset Code"
    html = f"""
    <!DOCTYPE html>
    <html>
    <body style="margin:0;padding:0;background:#f1f5f9;font-family:Arial,sans-serif;">
      <div style="max-width:480px;margin:40px auto;background:white;border-radius:20px;overflow:hidden;box-shadow:0 4px 20px rgba(0,0,0,0.1);">
        <div style="background:linear-gradient(135deg,#3b82f6,#6366f1);padding:32px;text-align:center;">
          <div style="width:64px;height:64px;background:rgba(255,255,255,0.2);border-radius:16px;display:inline-flex;align-items:center;justify-content:center;margin-bottom:16px;font-size:32px;">💊</div>
          <h1 style="color:white;margin:0;font-size:24px;">Password Reset</h1>
          <p style="color:rgba(255,255,255,0.8);margin-top:8px;">Your reset code is below</p>
        </div>
        <div style="padding:32px;">
          <p style="color:#475569;text-align:center;">Enter this code to reset your MedBotPro password:</p>
          <div style="background:#f8faff;border-radius:12px;padding:24px;text-align:center;border:2px dashed #3b82f6;margin:20px 0;">
            <div style="font-size:48px;font-weight:bold;letter-spacing:12px;color:#3b82f6;font-family:monospace;">{otp}</div>
            <p style="color:#94a3b8;font-size:13px;margin:12px 0 0;">Valid for 5 minutes only</p>
          </div>
          <div style="background:#fef3c7;border-radius:8px;padding:12px 16px;">
            <p style="color:#92400e;font-size:13px;margin:0;">⚠️ If you did not request this, please ignore this email. Your account is safe.</p>
          </div>
        </div>
        <div style="padding:16px 32px;background:#f8faff;text-align:center;">
          <p style="color:#94a3b8;font-size:12px;margin:0;">MedBotPro — AI Healthcare Assistant &nbsp;|&nbsp; {datetime.utcnow().strftime("%B %d, %Y")}</p>
        </div>
      </div>
    </body>
    </html>
    """
    return send_email(to_email, subject, html)


def send_otp_verification_email(to_email: str, otp: str, name: str = "") -> bool:
    """Send OTP for 2-step login verification."""
    subject = "MedBotPro — Login Verification Code"
    html = f"""
    <!DOCTYPE html>
    <html>
    <body style="margin:0;padding:0;background:#f1f5f9;font-family:Arial,sans-serif;">
      <div style="max-width:480px;margin:40px auto;background:white;border-radius:20px;overflow:hidden;box-shadow:0 4px 20px rgba(0,0,0,0.1);">
        <div style="background:linear-gradient(135deg,#10b981,#059669);padding:32px;text-align:center;">
          <h1 style="color:white;margin:0;font-size:24px;">Login Verification</h1>
          <p style="color:rgba(255,255,255,0.8);margin-top:8px;">Hello{' ' + name if name else ''}! Verify your login</p>
        </div>
        <div style="padding:32px;">
          <p style="color:#475569;text-align:center;">Your MedBotPro verification code:</p>
          <div style="background:#f0fdf4;border-radius:12px;padding:24px;text-align:center;border:2px dashed #10b981;margin:20px 0;">
            <div style="font-size:48px;font-weight:bold;letter-spacing:12px;color:#10b981;font-family:monospace;">{otp}</div>
            <p style="color:#94a3b8;font-size:13px;margin:12px 0 0;">Valid for 5 minutes only</p>
          </div>
          <p style="color:#64748b;font-size:14px;text-align:center;">If you didn't try to log in, please change your password immediately.</p>
        </div>
        <div style="padding:16px 32px;background:#f8faff;text-align:center;">
          <p style="color:#94a3b8;font-size:12px;margin:0;">MedBotPro — AI Healthcare Assistant &nbsp;|&nbsp; {datetime.utcnow().strftime("%B %d, %Y")}</p>
        </div>
      </div>
    </body>
    </html>
    """
    return send_email(to_email, subject, html)


def send_welcome_email(to_email: str, name: str) -> bool:
    """Send welcome email on successful registration."""
    subject = "Welcome to MedBotPro!"
    html = f"""
    <!DOCTYPE html>
    <html>
    <body style="margin:0;padding:0;background:#f1f5f9;font-family:Arial,sans-serif;">
      <div style="max-width:480px;margin:40px auto;background:white;border-radius:20px;overflow:hidden;box-shadow:0 4px 20px rgba(0,0,0,0.1);">
        <div style="background:linear-gradient(135deg,#3b82f6,#6366f1);padding:32px;text-align:center;">
          <h1 style="color:white;margin:0;font-size:28px;">Welcome, {name}!</h1>
          <p style="color:rgba(255,255,255,0.8);margin-top:8px;">Your AI healthcare companion is ready</p>
        </div>
        <div style="padding:32px;">
          <p style="color:#475569;">You can now use all MedBotPro features:</p>
          <ul style="color:#475569;line-height:2;">
            <li>💬 Chat with AI about your health symptoms</li>
            <li>🧪 Upload lab reports for instant AI analysis</li>
            <li>💊 Digitize your handwritten prescriptions</li>
            <li>📊 Track your health score and vitals</li>
          </ul>
          <div style="background:#eff6ff;border-radius:8px;padding:12px 16px;">
            <p style="color:#1d4ed8;font-size:13px;margin:0;">
              Always consult a qualified healthcare professional for serious symptoms.
              MedBotPro is an AI tool and not a replacement for medical advice.
            </p>
          </div>
        </div>
        <div style="padding:16px 32px;background:#f8faff;text-align:center;">
          <p style="color:#94a3b8;font-size:12px;margin:0;">MedBotPro — AI Healthcare Assistant</p>
        </div>
      </div>
    </body>
    </html>
    """
    return send_email(to_email, subject, html)
