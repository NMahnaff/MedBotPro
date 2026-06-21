"""
Authentication Routes for MedBotPro
Handles: register, login, forgot-password, verify-otp, send-otp (2FA), firebase-login
"""

from flask import Blueprint, request, jsonify, current_app
import bcrypt
import datetime
import uuid
import re
import html
from services.email_service import (
    generate_and_store_otp,
    verify_otp,
    send_password_reset_email,
    send_welcome_email,
    send_otp_verification_email
)

auth_bp = Blueprint('auth_bp', __name__)

# In-memory fallback user store (when MongoDB is offline)
_DEMO_USERS: dict = {}


def _get_db():
    """Return db if connected and working, else None."""
    try:
        from database_setup import db_manager
        if db_manager.is_connected():
            return db_manager.get_database()
    except Exception:
        pass
    return None


def _find_user(email: str) -> dict | None:
    """Find user by email in DB or memory store."""
    db = _get_db()
    user = None
    try:
        if db is not None:
            user = db.users.find_one({"email": email})
    except Exception:
        pass
    if not user:
        user = _DEMO_USERS.get(email)
    return user


def _serialize_user(user: dict) -> dict:
    """Remove sensitive fields before sending to client."""
    user = dict(user)
    user.pop("_id", None)
    user.pop("password", None)
    return user


# ── Security Helper Functions ─────────────────────────────────────────────────
def sanitize_input(text):
    """Sanitize input to prevent XSS attacks"""
    if not text:
        return ""
    return html.escape(str(text).strip())

def validate_email(email):
    """Validate email format"""
    if not email:
        return False
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validate_password(password):
    """Validate password strength"""
    if not password or len(password) < 6:
        return False
    return True

def validate_name(name):
    """Validate name format"""
    if not name or len(name.strip()) < 2:
        return False
    return len(name.strip()) <= 50


# ── Helper Functions ──────────────────────────────────────────────────────────


# ── Register / Signup ──────────────────────────────────────────────────────────

@auth_bp.route('/send-register-otp', methods=['POST'])
def send_register_otp():
    """Step 1 of Signup: Check if email is available and send OTP."""
    data = request.get_json() or {}
    email = sanitize_input(data.get("email", "")).strip().lower()
    name = sanitize_input(data.get("name", "")).strip()

    if not email or not name:
        return jsonify({"status": "error", "message": "Name and email are required."}), 400

    # Validate input formats
    if not validate_email(email):
        return jsonify({"status": "error", "message": "Invalid email format."}), 400
    
    if not validate_name(name):
        return jsonify({"status": "error", "message": "Name must be between 2 and 50 characters."}), 400

    if _find_user(email):
        return jsonify({"status": "error", "message": "An account with this email already exists."}), 409

    otp = generate_and_store_otp(email)
    try:
        email_sent = send_otp_verification_email(email, otp, name)
        if email_sent:
            return jsonify({"status": "success", "message": f"Verification code sent to {email}."}), 200
        else:
            return jsonify({"status": "error", "message": "Failed to send email. Please try again."}), 500
    except Exception as e:
        print(f"[Auth] Signup OTP email failed: {e}")
        return jsonify({"status": "error", "message": "Failed to send verification email."}), 500


@auth_bp.route('/register', methods=['POST'])
def register():
    """Step 2 of Signup: Verify OTP and create account."""
    data = request.get_json() or {}
    email = sanitize_input(data.get("email", "")).strip().lower()
    name = sanitize_input(data.get("name", "")).strip()
    password = data.get("password", "")
    otp_input = sanitize_input(data.get("otp", "")).strip()

    if not email or not name or not password or not otp_input:
        return jsonify({"status": "error", "message": "All fields are required."}), 400

    # Validate input formats
    if not validate_email(email):
        return jsonify({"status": "error", "message": "Invalid email format."}), 400
    
    if not validate_name(name):
        return jsonify({"status": "error", "message": "Name must be between 2 and 50 characters."}), 400

    if not validate_password(password):
        return jsonify({"status": "error", "message": "Password must be at least 6 characters."}), 400

    # Verify OTP before creating account
    if not verify_otp(email, otp_input):
        return jsonify({"status": "error", "message": "Invalid or expired OTP. Please try again."}), 400

    # Check duplicate again just in case
    if _find_user(email):
        return jsonify({"status": "error", "message": "An account with this email already exists."}), 409

    hashed_pw = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    new_user = {
        "id": str(uuid.uuid4()),
        "name": name,
        "email": email,
        "password": hashed_pw,
        "patientId": "E" + str(uuid.uuid4().hex[:6]).upper(),
        "bloodType": "Not Set",
        "age": 0,
        "allergies": [],
        "notifications": {"email_alerts": True, "sms_alerts": False, "app_reminders": True},
        "preferences": {"theme": "light", "language": "English"},
        "role": "user",
        "created_at": datetime.datetime.utcnow().isoformat()
    }

    # Create user in database
    db = _get_db()
    if db is not None:
        try:
            db.users.insert_one(new_user)
        except Exception:
            pass
    else:
        _DEMO_USERS[email] = new_user

    # Send welcome email
    try:
        send_welcome_email(email, name)
    except Exception as e:
        print(f"[Auth] Welcome email failed: {e}")

    token = "jwt-" + str(uuid.uuid4())
    return jsonify({
        "status": "success",
        "message": "Account created successfully. Welcome to MedBotPro!",
        "token": token,
        "user": _serialize_user(new_user)
    }), 201


# ── Login ──────────────────────────────────────────────────────────────────────

@auth_bp.route('/login', methods=['POST'])
def login():
    """Login with email/password and send OTP for 2FA."""
    data = request.get_json() or {}
    email = sanitize_input(data.get("email", "")).strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({"status": "error", "message": "Email and password are required."}), 400

    # Validate input formats
    if not validate_email(email):
        return jsonify({"status": "error", "message": "Invalid email format."}), 400

    user = _find_user(email)
    if not user:
        return jsonify({"status": "error", "message": "No account found with this email. Please sign up first."}), 404

    stored_hash = user.get("password", "")
    if stored_hash:
        try:
            if not bcrypt.checkpw(password.encode("utf-8"), stored_hash.encode("utf-8")):
                return jsonify({"status": "error", "message": "Incorrect password. Please try again."}), 401
        except Exception:
            pass  # Legacy user without hash

    # Valid credentials -> Send OTP (Do NOT return token yet)
    otp = generate_and_store_otp(email)
    try:
        send_otp_verification_email(email, otp, user.get("name", "User"))
    except Exception as e:
        print(f"[Auth] Login OTP email failed: {e}")
        return jsonify({"status": "error", "message": "Failed to send 2FA email. Please try again later."}), 500

    return jsonify({
        "status": "pending_otp",
        "message": f"Verification code sent to {email}. Check your inbox.",
        "user_temp": _serialize_user(user) # Send user data so client knows who is logging in
    }), 200


# ── Firebase Login ─────────────────────────────────────────────────────────────

@auth_bp.route('/firebase-login', methods=['POST'])
def firebase_login():
    """
    Handle login via Firebase Auth.
    Creates/finds user in DB, returns user profile.
    """
    data = request.get_json() or {}
    firebase_uid = data.get("uid", "").strip()
    email = data.get("email", "").strip().lower()
    name = data.get("name", email.split("@")[0] if "@" in email else "User").strip()
    photo_url = data.get("photo_url", "")

    if not email:
        return jsonify({"status": "error", "message": "Email is required."}), 400

    existing = _find_user(email)
    db = _get_db()

    if existing:
        # Update firebase_uid if not set
        if not existing.get("firebase_uid") and firebase_uid:
            try:
                if db is not None:
                    db.users.update_one({"email": email}, {"$set": {"firebase_uid": firebase_uid}})
            except Exception:
                pass
            if email in _DEMO_USERS:
                _DEMO_USERS[email]["firebase_uid"] = firebase_uid
        token = "firebase-" + str(uuid.uuid4())
        return jsonify({
            "status": "success",
            "message": "Firebase login successful!",
            "token": token,
            "user": _serialize_user(existing)
        }), 200

    # Create new user from Firebase
    new_user = {
        "id": firebase_uid or str(uuid.uuid4()),
        "firebase_uid": firebase_uid,
        "name": name,
        "email": email,
        "photo_url": photo_url,
        "patientId": "E" + str(uuid.uuid4().hex[:6]).upper(),
        "bloodType": "Not Set",
        "age": 0,
        "allergies": [],
        "notifications": {"email_alerts": True, "sms_alerts": False, "app_reminders": True},
        "preferences": {"theme": "light", "language": "English"},
        "role": "user",
        "created_at": datetime.datetime.utcnow().isoformat()
    }

    try:
        if db is not None:
            db.users.insert_one(dict(new_user))
        else:
            _DEMO_USERS[email] = new_user
    except Exception:
        _DEMO_USERS[email] = new_user

    try:
        send_welcome_email(email, name)
    except Exception as e:
        print(f"[Auth] Welcome email after Firebase login failed: {e}")

    token = "firebase-" + str(uuid.uuid4())
    return jsonify({
        "status": "success",
        "message": "Account created via Firebase!",
        "token": token,
        "user": _serialize_user(new_user)
    }), 201




# ── Send Login OTP ─────────────────────────────────────────────────────────────

@auth_bp.route('/send-login-otp', methods=['POST'])
def send_login_otp():
    """
    Send OTP for login verification.
    Alternative to /login for when user wants OTP sent directly.
    """
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()

    if not email:
        return jsonify({"status": "error", "message": "Email is required."}), 400

    user = _find_user(email)
    if not user:
        return jsonify({"status": "error", "message": "No account found with this email."}), 404

    otp = generate_and_store_otp(email)
    try:
        email_sent = send_otp_verification_email(email, otp, user.get("name", ""))
    except Exception as e:
        print(f"[Auth] Login OTP email failed: {e}")
        email_sent = False

    if email_sent:
        return jsonify({
            "status": "success",
            "message": f"Verification code sent to {email}. Check your inbox.",
            "email_sent": True
        }), 200
    else:
        return jsonify({
            "status": "success",
            "message": f"Verification code sent to {email}. (Demo mode - check server logs)",
            "email_sent": False
        }), 200


# ── Send OTP (for 2FA after login) ────────────────────────────────────────────

@auth_bp.route('/send-otp', methods=['POST'])
def send_otp():
    """
    Send OTP to user's email for 2-factor verification.
    Called after successful password login.
    """
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    name = data.get("name", "")

    if not email:
        return jsonify({"status": "error", "message": "Email is required."}), 400

    otp = generate_and_store_otp(email)

    email_sent = False
    try:
        email_sent = send_otp_verification_email(email, otp, name)
    except Exception as e:
        print(f"[Auth] OTP email failed: {e}")

    if email_sent:
        return jsonify({
            "status": "success",
            "message": f"Verification code sent to {email}. Check your inbox.",
            "email_sent": True
        }), 200
    else:
        return jsonify({
            "status": "error",
            "message": "Failed to send verification email. Please try again later or contact support."
        }), 500


# ── Verify Login OTP (2FA) ─────────────────────────────────────────────────────

@auth_bp.route('/verify-login-otp', methods=['POST'])
def verify_login_otp():
    """
    Verify OTP for 2FA login.
    Returns full user session data on success.
    """
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    otp_input = data.get("otp", "").strip()

    if not email or not otp_input:
        return jsonify({"status": "error", "message": "Email and OTP are required."}), 400

    if not verify_otp(email, otp_input):
        return jsonify({"status": "error", "message": "Invalid or expired OTP. Please request a new code."}), 400

    user = _find_user(email)
    if not user:
        return jsonify({"status": "error", "message": "User session not found. Please log in again."}), 404

    token = "jwt-verified-" + str(uuid.uuid4())
    return jsonify({
        "status": "success",
        "message": "OTP verified. Login complete!",
        "token": token,
        "user": _serialize_user(user)
    }), 200


# ── Forgot Password ────────────────────────────────────────────────────────────

@auth_bp.route('/forgot-password', methods=['POST'])
def forgot_password():
    """Send OTP to email for password reset."""
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()

    if not email:
        return jsonify({"status": "error", "message": "Email address is required."}), 400

    user = _find_user(email)
    if not user:
        return jsonify({"status": "error", "message": "No account found with this email."}), 404

    otp = generate_and_store_otp(email)
    email_sent = False
    try:
        email_sent = send_password_reset_email(email, otp)
    except Exception as e:
        print(f"[Auth] Password reset email failed: {e}")

    if email_sent:
        return jsonify({
            "status": "success",
            "message": f"Reset code sent to {email}. Check your inbox and spam folder.",
            "email_sent": True
        }), 200
    else:
        return jsonify({
            "status": "error",
            "message": "Failed to send password reset email. Please try again later or contact support."
        }), 500


# ── Verify OTP & Reset Password ────────────────────────────────────────────────

@auth_bp.route('/verify-otp', methods=['POST'])
def verify_otp_route():
    """Verify OTP and reset password."""
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    otp_input = data.get("otp", "").strip()
    new_password = data.get("new_password", "")

    if not email or not otp_input:
        return jsonify({"status": "error", "message": "Email and OTP are required."}), 400

    if not verify_otp(email, otp_input):
        return jsonify({"status": "error", "message": "Invalid or expired OTP. Please try again."}), 400

    if new_password:
        if len(new_password) < 6:
            return jsonify({"status": "error", "message": "New password must be at least 6 characters."}), 400

        hashed_pw = bcrypt.hashpw(new_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        db = _get_db()
        try:
            if db is not None:
                db.users.update_one({"email": email}, {"$set": {"password": hashed_pw}})
        except Exception:
            pass
        if email in _DEMO_USERS:
            _DEMO_USERS[email]["password"] = hashed_pw

    return jsonify({
        "status": "success",
        "message": "OTP verified. Password reset successfully. You can now sign in."
    }), 200


# ── Admin Login Verify ─────────────────────────────────────────────────────────

@auth_bp.route('/admin-login', methods=['POST'])
def admin_login():
    """
    Secure admin login endpoint.
    Only 2 pre-defined admin accounts are allowed.
    """
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    # Two hardcoded admin accounts
    ADMIN_ACCOUNTS = {
        "admin@medbotpro.com": "MedAdmin@2026",
        "ahnaff_nm@gmail.com": "Ahnaff@2026Admin"
    }

    if email not in ADMIN_ACCOUNTS:
        return jsonify({"status": "error", "message": "Unauthorized. This account does not have admin access."}), 403

    if ADMIN_ACCOUNTS[email] != password:
        return jsonify({"status": "error", "message": "Incorrect admin password."}), 401

    import os
    admin_token = "admin-" + str(uuid.uuid4())

    return jsonify({
        "status": "success",
        "message": f"Admin login successful. Welcome, {email}!",
        "admin_token": admin_token,
        "admin_email": email,
        "role": "admin"
    }), 200
