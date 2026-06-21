"""
Admin Routes for MedBotPro
Reads from MongoDB (local) + in-memory fallback stores.
Requires X-Admin-Key header or adminKey query param.
"""

from flask import Blueprint, request, jsonify
import datetime

admin_bp = Blueprint('admin_bp', __name__)

ADMIN_KEY = "medbot-admin-2026"


def _require_admin():
    key = request.headers.get("X-Admin-Key") or request.args.get("adminKey")
    return key == ADMIN_KEY


def _try_db():
    try:
        from database_setup import db_manager
        if db_manager.is_connected():
            return db_manager.get_database()
    except Exception:
        pass
    return None


def _safe_str_id(doc: dict) -> dict:
    """Ensure _id is a string regardless of DB type."""
    if "_id" in doc:
        doc["_id"] = str(doc["_id"])
    elif "id" in doc:
        doc["_id"] = str(doc["id"])
    return doc


def _get_all_users_combined():
    """Get users from DB + in-memory _DEMO_USERS store."""
    users = []
    seen_emails = set()

    db = _try_db()
    if db is not None:
        try:
            from database_setup import db_manager
            if db_manager.db_type == "mongodb_local":
                # MongoDB: use projection and cursor sort
                cursor = db.users.find({}, {"password": 0}).sort("created_at", -1).limit(200)
                for u in cursor:
                    u = _safe_str_id(u)
                    users.append(u)
                    seen_emails.add(u.get("email", ""))
            else:
                # SQLite: find() returns a list, sort handled internally
                rows = db.users.find({}, sort=("created_at", -1), limit=200)
                for u in rows:
                    u.pop("password", None)
                    u = _safe_str_id(u)
                    users.append(u)
                    seen_emails.add(u.get("email", ""))
        except Exception as e:
            print(f"[Admin Users] DB error: {e}")

    # Also pull from in-memory auth store
    try:
        from routes.auth_routes import _DEMO_USERS
        for email, u in _DEMO_USERS.items():
            if email not in seen_emails:
                safe_u = {k: v for k, v in u.items() if k not in ("password", "_id")}
                users.append(safe_u)
                seen_emails.add(email)
    except Exception as e:
        print(f"[Admin Users] Memory store error: {e}")

    return users


def _get_all_support_combined():
    """Get support messages from DB + in-memory support store."""
    messages = []
    seen_ids = set()

    db = _try_db()
    if db is not None:
        try:
            from database_setup import db_manager
            if db_manager.db_type == "mongodb_local":
                cursor = db.support_requests.find({}).sort("submitted_at", -1).limit(500)
                for m in cursor:
                    m = _safe_str_id(m)
                    messages.append(m)
                    seen_ids.add(m.get("id", m.get("_id", "")))
            else:
                rows = db.support_requests.find({}, sort=("submitted_at", -1), limit=500)
                for m in rows:
                    m = _safe_str_id(m)
                    messages.append(m)
                    seen_ids.add(m.get("id", m.get("_id", "")))
        except Exception as e:
            print(f"[Admin Support] DB error: {e}")

    try:
        from routes.support_routes import _SUPPORT_STORE
        for m in _SUPPORT_STORE:
            if m.get("id") not in seen_ids:
                messages.append(m)
                seen_ids.add(m.get("id"))
    except Exception as e:
        print(f"[Admin Support] Memory store error: {e}")

    messages.sort(key=lambda x: x.get("submitted_at", ""), reverse=True)
    return messages


def _get_chat_count():
    """Count chats from DB + in-memory."""
    count = 0
    db = _try_db()
    if db is not None:
        try:
            count = db.chats.count_documents({})
        except Exception:
            pass

    try:
        from routes.chat_routes import _CHAT_HISTORY
        count += len(_CHAT_HISTORY)
    except Exception:
        pass

    return count


@admin_bp.route('/db-status', methods=['GET'])
def get_db_status():
    """Return database connection status for Admin panel display."""
    if not _require_admin():
        return jsonify({"error": "Unauthorized."}), 403
    try:
        from database_setup import db_manager
        info = db_manager.get_db_info()
        return jsonify({"status": "success", "db": info}), 200
    except Exception as e:
        return jsonify({"status": "error", "db": {"connected": False, "label": "Error", "type": "none"}}), 200


@admin_bp.route('/stats', methods=['GET'])
def get_stats():
    if not _require_admin():
        return jsonify({"error": "Unauthorized. Admin key required."}), 403

    users = _get_all_users_combined()
    support = _get_all_support_combined()
    chat_count = _get_chat_count()
    open_tickets = len([m for m in support if m.get("status") == "open"])

    db = _try_db()
    stats = {
        "total_users": len(users),
        "total_chats": chat_count,
        "total_support_requests": len(support),
        "open_support_requests": open_tickets,
        "database_connected": db is not None,
        "generated_at": datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
    }

    return jsonify({"status": "success", "stats": stats}), 200


@admin_bp.route('/overview', methods=['GET'])
def get_admin_overview():
    if not _require_admin():
        return jsonify({"error": "Unauthorized. Admin key required."}), 403

    users = _get_all_users_combined()
    support = _get_all_support_combined()
    chat_count = _get_chat_count()

    # Get vitals count
    vitals_count = 0
    db = _try_db()
    if db is not None:
        try:
            vitals_count = db.vitals.count_documents({})
        except Exception:
            pass

    overview_data = {
        "total_users": len(users),
        "total_chats": chat_count,
        "total_support_messages": len(support),
        "total_vitals": vitals_count,
        "system_status": "healthy" if db is not None else "degraded",
        "last_updated": datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    }

    return jsonify({"status": "success", "data": overview_data}), 200


@admin_bp.route('/users', methods=['GET'])
def get_all_users():
    if not _require_admin():
        return jsonify({"error": "Unauthorized. Admin key required."}), 403

    users = _get_all_users_combined()
    return jsonify({"status": "success", "users": users, "count": len(users)}), 200


@admin_bp.route('/support-messages', methods=['GET'])
def get_support_messages():
    if not _require_admin():
        return jsonify({"error": "Unauthorized. Admin key required."}), 403

    status_filter = request.args.get('status', '')
    messages = _get_all_support_combined()

    if status_filter:
        messages = [m for m in messages if m.get("status") == status_filter]

    return jsonify({"status": "success", "messages": messages, "count": len(messages)}), 200


@admin_bp.route('/support-messages/<ticket_id>/reply', methods=['POST'])
def reply_support_message(ticket_id: str):
    """Admin sends a reply to a support ticket."""
    if not _require_admin():
        return jsonify({"error": "Unauthorized. Admin key required."}), 403

    data = request.get_json() or {}
    reply_text = data.get("reply", "").strip()
    if not reply_text:
        return jsonify({"status": "error", "message": "Reply text is required."}), 400

    replied_at = datetime.datetime.utcnow().isoformat()
    updated = False

    db = _try_db()
    if db is not None:
        try:
            # Try by id field
            res = db.support_requests.update_one(
                {"id": ticket_id},
                {"$set": {"admin_reply": reply_text, "replied_at": replied_at, "status": "replied"}}
            )
            if res.matched_count == 0:
                # Try by ObjectId
                from bson import ObjectId
                db.support_requests.update_one(
                    {"_id": ObjectId(ticket_id)},
                    {"$set": {"admin_reply": reply_text, "replied_at": replied_at, "status": "replied"}}
                )
            updated = True
        except Exception as e:
            print(f"[Admin Reply] DB error: {e}")

    try:
        from routes.support_routes import _SUPPORT_STORE
        for m in _SUPPORT_STORE:
            if m.get("id") == ticket_id:
                m["admin_reply"] = reply_text
                m["replied_at"] = replied_at
                m["status"] = "replied"
                updated = True
                break
    except Exception:
        pass

    if not updated:
        return jsonify({"status": "error", "message": "Ticket not found."}), 404

    return jsonify({"status": "success", "message": "Reply sent successfully."}), 200


@admin_bp.route('/support-messages/<ticket_id>/resolve', methods=['PUT'])
def resolve_support_message(ticket_id: str):
    if not _require_admin():
        return jsonify({"error": "Unauthorized. Admin key required."}), 403

    resolved_at = datetime.datetime.utcnow().isoformat()

    db = _try_db()
    if db is not None:
        try:
            db.support_requests.update_one(
                {"id": ticket_id},
                {"$set": {"status": "resolved", "resolved_at": resolved_at}}
            )
        except Exception:
            try:
                from bson import ObjectId
                db.support_requests.update_one(
                    {"_id": ObjectId(ticket_id)},
                    {"$set": {"status": "resolved", "resolved_at": resolved_at}}
                )
            except Exception as e:
                print(f"[Admin Resolve] DB error: {e}")

    try:
        from routes.support_routes import _SUPPORT_STORE
        for m in _SUPPORT_STORE:
            if m.get("id") == ticket_id:
                m["status"] = "resolved"
                m["resolved_at"] = resolved_at
                break
    except Exception:
        pass

    return jsonify({"status": "success", "message": "Ticket resolved."}), 200


@admin_bp.route('/chats', methods=['GET'])
def get_all_chats():
    if not _require_admin():
        return jsonify({"error": "Unauthorized. Admin key required."}), 403

    chats = []
    user_email = request.args.get('userEmail', '')
    db = _try_db()

    if db is not None:
        try:
            from database_setup import db_manager
            query = {"userEmail": user_email} if user_email else {}
            if db_manager.db_type == "mongodb_local":
                cursor = db.chats.find(query).sort("timestamp", -1).limit(100)
                for c in cursor:
                    c = _safe_str_id(c)
                    if isinstance(c.get("timestamp"), datetime.datetime):
                        c["timestamp"] = c["timestamp"].strftime("%Y-%m-%d %H:%M:%S")
                    chats.append(c)
            else:
                rows = db.chats.find(query, sort=("timestamp", -1), limit=100)
                for c in rows:
                    c = _safe_str_id(c)
                    chats.append(c)
        except Exception as e:
            print(f"[Admin Chats] DB error: {e}")

    try:
        from routes.chat_routes import _CHAT_HISTORY
        seen_ids = {c.get("_id") for c in chats}
        for c in _CHAT_HISTORY:
            if c.get("_id") not in seen_ids:
                if not user_email or c.get("userEmail") == user_email:
                    chats.append(c)
    except Exception:
        pass

    return jsonify({"status": "success", "chats": chats, "count": len(chats)}), 200


@admin_bp.route('/delete-user/<user_id>', methods=['DELETE'])
def delete_user(user_id: str):
    if not _require_admin():
        return jsonify({"error": "Unauthorized. Admin key required."}), 403

    db = _try_db()
    if db is not None:
        try:
            from bson import ObjectId
            db.users.delete_one({"_id": ObjectId(user_id)})
        except Exception as e:
            print(f"[Admin Delete] DB error: {e}")

    try:
        from routes.auth_routes import _DEMO_USERS
        to_delete = [email for email, u in _DEMO_USERS.items() if u.get("id") == user_id]
        for email in to_delete:
            del _DEMO_USERS[email]
    except Exception:
        pass

    return jsonify({"status": "success", "message": "User deleted."}), 200


@admin_bp.route('/activity', methods=['GET'])
def get_activity():
    """Get recent activity log."""
    if not _require_admin():
        return jsonify({"error": "Unauthorized. Admin key required."}), 403

    activity = []
    users = _get_all_users_combined()
    support = _get_all_support_combined()

    db = _try_db()
    chat_count = 0
    if db is not None:
        try:
            chat_count = db.chats.count_documents({})
        except Exception:
            pass

    try:
        from routes.chat_routes import _CHAT_HISTORY
        chat_count += len(_CHAT_HISTORY)
    except Exception:
        pass

    return jsonify({
        "status": "success",
        "activity": {
            "total_users": len(users),
            "total_chats": chat_count,
            "total_support": len(support),
            "open_tickets": len([m for m in support if m.get("status") == "open"]),
            "recent_registrations": [
                {"name": u.get("name"), "email": u.get("email"), "created_at": u.get("created_at", "N/A")}
                for u in users[:5]
            ]
        }
    }), 200
