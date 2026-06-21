"""
Support Routes for MedBotPro
Handles: contact support, get user messages, admin reply
Uses in-memory fallback when MongoDB is offline.
"""

from flask import Blueprint, request, jsonify, current_app
import datetime
import uuid

support_bp = Blueprint('support_bp', __name__)

# In-memory fallback store (used when MongoDB is offline)
_SUPPORT_STORE: list = []


def _try_db():
    try:
        from database_setup import db_manager
        if db_manager.is_connected():
            return db_manager.get_database()
    except Exception:
        pass
    return None


@support_bp.route('/contact', methods=['POST'])
def contact_support():
    """Save a support request and return confirmation."""
    data = request.get_json() or {}
    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    subject = data.get("subject", "General Inquiry").strip()
    message = data.get("message", "").strip()

    if not name or not email or not message:
        return jsonify({"status": "error", "message": "Name, email, and message are required."}), 400

    support_doc = {
        "id": str(uuid.uuid4()),
        "name": name,
        "email": email,
        "subject": subject,
        "message": message,
        "submitted_at": datetime.datetime.utcnow().isoformat(),
        "status": "open",
        "admin_reply": None,
        "replied_at": None
    }

    db = _try_db()
    if db is not None:
        try:
            doc_to_insert = dict(support_doc)
            result = db.support_requests.insert_one(doc_to_insert)
            if hasattr(result, 'inserted_id'):
                support_doc["_id"] = str(result.inserted_id)
        except Exception as e:
            print(f"[Support] DB insert failed: {e}")
            _SUPPORT_STORE.append(support_doc)
    else:
        _SUPPORT_STORE.append(support_doc)

    return jsonify({
        "status": "success",
        "message": "Your support request has been received. Our team will get back to you within 24 hours.",
        "ticket_id": support_doc["id"]
    }), 200


@support_bp.route('/my-messages', methods=['GET'])
def get_user_messages():
    """Get support messages for a specific user (by email)."""
    email = request.args.get('email', '').strip().lower()
    if not email:
        return jsonify({"status": "error", "message": "Email is required."}), 400

    messages = []
    db = _try_db()

    if db is not None:
        try:
            for m in db.support_requests.find({"email": email}).sort("submitted_at", -1):
                m["_id"] = str(m["_id"])
                messages.append(m)
        except Exception as e:
            print(f"[Support My Messages] DB error: {e}")

    # Also check in-memory store
    mem_messages = [m for m in _SUPPORT_STORE if m.get("email") == email]
    # Merge: avoid duplicates by id
    existing_ids = {m.get("id") for m in messages}
    for m in mem_messages:
        if m.get("id") not in existing_ids:
            messages.append(m)

    # Sort by submitted_at descending
    messages.sort(key=lambda x: x.get("submitted_at", ""), reverse=True)

    return jsonify({"status": "success", "messages": messages}), 200


@support_bp.route('/all', methods=['GET'])
def get_all_messages():
    """Get all support messages (admin use)."""
    admin_key = request.headers.get("X-Admin-Key") or request.args.get("adminKey")
    if admin_key != "medbot-admin-2026":
        return jsonify({"error": "Unauthorized."}), 403

    messages = []
    db = _try_db()

    if db is not None:
        try:
            status_filter = request.args.get('status', '')
            query = {"status": status_filter} if status_filter else {}
            for m in db.support_requests.find(query).sort("submitted_at", -1).limit(200):
                m["_id"] = str(m["_id"])
                messages.append(m)
        except Exception as e:
            print(f"[Support All] DB error: {e}")

    # Merge in-memory
    existing_ids = {m.get("id") for m in messages}
    for m in _SUPPORT_STORE:
        if m.get("id") not in existing_ids:
            messages.append(m)

    messages.sort(key=lambda x: x.get("submitted_at", ""), reverse=True)

    return jsonify({"status": "success", "messages": messages, "count": len(messages)}), 200


@support_bp.route('/reply/<ticket_id>', methods=['POST'])
def admin_reply(ticket_id: str):
    """Admin replies to a support ticket."""
    admin_key = request.headers.get("X-Admin-Key") or request.args.get("adminKey")
    if admin_key != "medbot-admin-2026":
        return jsonify({"error": "Unauthorized."}), 403

    data = request.get_json() or {}
    reply_text = data.get("reply", "").strip()
    if not reply_text:
        return jsonify({"status": "error", "message": "Reply text is required."}), 400

    replied_at = datetime.datetime.utcnow().isoformat()
    updated = False

    db = _try_db()
    if db is not None:
        try:
            db.support_requests.update_one(
                {"id": ticket_id},
                {"$set": {"admin_reply": reply_text, "replied_at": replied_at, "status": "replied"}}
            )
            updated = True
        except Exception as e:
            print(f"[Support Reply] DB error: {e}")

    # Update in-memory store
    for m in _SUPPORT_STORE:
        if m.get("id") == ticket_id:
            m["admin_reply"] = reply_text
            m["replied_at"] = replied_at
            m["status"] = "replied"
            updated = True
            break

    if not updated:
        return jsonify({"status": "error", "message": "Ticket not found."}), 404

    return jsonify({"status": "success", "message": "Reply sent successfully."}), 200


@support_bp.route('/resolve/<ticket_id>', methods=['PUT'])
def resolve_ticket(ticket_id: str):
    """Mark a support ticket as resolved."""
    admin_key = request.headers.get("X-Admin-Key") or request.args.get("adminKey")
    if admin_key != "medbot-admin-2026":
        return jsonify({"error": "Unauthorized."}), 403

    resolved_at = datetime.datetime.utcnow().isoformat()

    db = _try_db()
    if db is not None:
        try:
            db.support_requests.update_one(
                {"id": ticket_id},
                {"$set": {"status": "resolved", "resolved_at": resolved_at}}
            )
        except Exception as e:
            print(f"[Support Resolve] DB error: {e}")

    for m in _SUPPORT_STORE:
        if m.get("id") == ticket_id:
            m["status"] = "resolved"
            m["resolved_at"] = resolved_at
            break

    return jsonify({"status": "success", "message": "Ticket resolved."}), 200
