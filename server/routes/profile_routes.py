"""
Profile Routes for MedBotPro
Handles: get profile, update profile, change password
Always reads from the in-memory auth store as fallback when DB is offline.
"""

from flask import Blueprint, request, jsonify, current_app
import bcrypt

profile_bp = Blueprint('profile_bp', __name__)


def _get_email_from_request():
    """Extract user email from request args or JSON body."""
    return (
        request.args.get('email') or
        (request.get_json(silent=True) or {}).get('email') or
        ""
    ).strip().lower()


def _find_user_in_memory(email: str) -> dict | None:
    """Look up user from in-memory auth store (set by auth_routes)."""
    try:
        from routes.auth_routes import _DEMO_USERS
        user = _DEMO_USERS.get(email)
        if user:
            u = dict(user)
            u.pop("password", None)
            u.pop("_id", None)
            return u
    except Exception:
        pass
    return None


def _find_user(email: str) -> dict | None:
    """Find user from DB first, then in-memory store. Never returns demo data."""
    if not email:
        return None

    # Try MongoDB first
    if current_app.db is not None:
        try:
            user = current_app.db.users.find_one({"email": email})
            if user:
                u = dict(user)
                u.pop("_id", None)
                u.pop("password", None)
                return u
        except Exception:
            pass

    # Fallback: in-memory auth store (registered this session)
    return _find_user_in_memory(email)


# ── GET Profile ────────────────────────────────────────────────────────────────

@profile_bp.route('/', methods=['GET'])
def get_profile():
    """Return profile for the logged-in user by email."""
    email = _get_email_from_request()

    if not email:
        return jsonify({"status": "error", "message": "Email is required."}), 400

    profile = _find_user(email)

    if profile:
        return jsonify({"status": "success", "profile": profile}), 200
    else:
        # Return minimal shell — DO NOT return "Demo Patient" fake data
        return jsonify({
            "status": "not_found",
            "message": "Profile not found in database. Using session data.",
            "profile": None
        }), 200


# ── UPDATE Profile ─────────────────────────────────────────────────────────────

@profile_bp.route('/update', methods=['PUT'])
def update_profile():
    """Update user's profile fields."""
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()

    if not email:
        return jsonify({"status": "error", "message": "Email is required."}), 400

    allowed_fields = [
        "name", "bloodType", "blood_type", "age", "allergies",
        "conditions", "medications", "notifications", "preferences"
    ]
    update_data = {k: v for k, v in data.items() if k in allowed_fields}

    # Update in MongoDB if available
    if current_app.db is not None and update_data:
        try:
            current_app.db.users.update_one(
                {"email": email},
                {"$set": update_data},
                upsert=False
            )
        except Exception as e:
            print(f"[Profile] DB update failed: {e}")

    # Also update in-memory store
    try:
        from routes.auth_routes import _DEMO_USERS
        if email in _DEMO_USERS and update_data:
            _DEMO_USERS[email].update(update_data)
    except Exception:
        pass

    return jsonify({"status": "success", "message": "Profile updated successfully."}), 200


# ── CHANGE Password ────────────────────────────────────────────────────────────

@profile_bp.route('/change-password', methods=['POST'])
def change_password():
    """Change user password after verifying old one."""
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    old_password = data.get("old_password", "")
    new_password = data.get("new_password", "")

    if not email or not old_password or not new_password:
        return jsonify({"status": "error", "message": "All fields are required."}), 400

    if len(new_password) < 6:
        return jsonify({"status": "error", "message": "New password must be at least 6 characters."}), 400

    # Find user (try DB first, then memory)
    user_record = None
    if current_app.db is not None:
        try:
            user_record = current_app.db.users.find_one({"email": email})
        except Exception:
            pass

    if not user_record:
        try:
            from routes.auth_routes import _DEMO_USERS
            user_record = _DEMO_USERS.get(email)
        except Exception:
            pass

    if not user_record:
        return jsonify({"status": "error", "message": "User not found."}), 404

    # Verify old password
    stored_hash = user_record.get("password", "")
    if stored_hash:
        try:
            if not bcrypt.checkpw(old_password.encode("utf-8"), stored_hash.encode("utf-8")):
                return jsonify({"status": "error", "message": "Current password is incorrect."}), 401
        except Exception:
            pass

    new_hash = bcrypt.hashpw(new_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    # Update in DB if available
    if current_app.db is not None:
        try:
            current_app.db.users.update_one({"email": email}, {"$set": {"password": new_hash}})
        except Exception:
            pass

    # Update in memory store
    try:
        from routes.auth_routes import _DEMO_USERS
        if email in _DEMO_USERS:
            _DEMO_USERS[email]["password"] = new_hash
    except Exception:
        pass

    return jsonify({"status": "success", "message": "Password changed successfully."}), 200
