"""
Chat Routes for MedBotPro
Handles: send message, session-based history, delete
"""

from flask import Blueprint, request, jsonify, current_app
from services.gemini_service import GeminiService
import datetime
import uuid

chat_bp = Blueprint('chat_bp', __name__)

# In-memory fallback store when MongoDB is unavailable
# Structure: [{_id, session_id, patientId, userEmail, user_message, ai_response, timestamp_str, ...}]
_CHAT_HISTORY: list = []


def _try_db():
    """Return db if connected and working, else None."""
    try:
        from database_setup import db_manager
        if db_manager.is_connected():
            return db_manager.get_database()
    except Exception:
        pass
    return None


@chat_bp.route('/', methods=['POST'])
def process_chat():
    """Process a chat message and save to history."""
    data = request.get_json() or {}
    user_message = data.get('message', '').strip()
    patient_id = data.get('patientId', 'anonymous')
    user_email = data.get('userEmail', 'anonymous')
    session_id = data.get('session_id', str(uuid.uuid4()))
    image_data = data.get('image_data')  # base64 encoded image

    if not user_message and not image_data:
        return jsonify({"error": "No message provided"}), 400

    # Get AI response — NEVER let this throw to the client
    try:
        if image_data:
            ai_response_text = GeminiService.call_gemini_with_image(user_message, image_data, patient_id)
        else:
            ai_response_text = GeminiService.call_gemini_api(user_message, patient_id)
    except Exception as e:
        print(f"[Chat] AI call error: {e}")
        # Use the built-in fallback response system
        ai_response_text = GeminiService.get_fallback(user_message)

    now = datetime.datetime.utcnow()
    chat_doc = {
        "_id": str(uuid.uuid4()),
        "session_id": session_id,
        "patientId": patient_id,
        "userEmail": user_email,
        "user_message": user_message,
        "ai_response": ai_response_text,
        "timestamp": now,
        "timestamp_str": now.strftime("%Y-%m-%d %H:%M:%S"),
        "has_image": bool(image_data)
    }

    db = _try_db()
    if db is not None:
        try:
            from database_setup import db_manager
            if db_manager.db_type == "mongodb_local":
                doc_to_insert = {k: v for k, v in chat_doc.items() if k != '_id'}
                result = db.chats.insert_one(doc_to_insert)
                chat_doc["_id"] = str(result.inserted_id)
            else:
                db.chats.insert_one(chat_doc)
        except Exception as e:
            print(f"[Chat] DB insert failed: {e}")
            _CHAT_HISTORY.append(chat_doc)
    else:
        _CHAT_HISTORY.append(chat_doc)

    return jsonify({
        "response": ai_response_text,
        "status": "success",
        "is_verified": True,
        "session_id": session_id,
        "chat_id": chat_doc["_id"]
    }), 200


@chat_bp.route('/sessions', methods=['GET'])
def get_chat_sessions():
    """Get distinct chat sessions for a user (for sidebar). Groups messages by session_id."""
    user_email = request.args.get('userEmail', '')
    patient_id = request.args.get('patientId', '')

    sessions = {}   # session_id -> session_dict
    db = _try_db()

    def _build_sessions(chats):
        """Process a list of chat docs into session groups."""
        for c in chats:
            sid = c.get("session_id", str(c.get("_id", c.get("id", ""))))
            ts = c.get("timestamp")
            ts_str = (
                ts.strftime("%Y-%m-%d %H:%M") if isinstance(ts, datetime.datetime)
                else str(ts or "")
            )
            if sid not in sessions:
                # First time we see this session — record first message as title
                sessions[sid] = {
                    "session_id": sid,
                    "first_message": (c.get("user_message") or "New conversation")[:60],
                    "time": ts_str,
                    "last_time": ts_str,
                    "message_count": 1,
                }
            else:
                sessions[sid]["message_count"] += 1
                # Track the most recent message time for sidebar ordering
                if ts_str > sessions[sid]["last_time"]:
                    sessions[sid]["last_time"] = ts_str

    if db is not None:
        try:
            from database_setup import db_manager
            query = {}
            if user_email:
                query['userEmail'] = user_email
            elif patient_id:
                query['patientId'] = patient_id

            if query:
                # Sort ascending so the FIRST message of each session is processed first
                if db_manager.db_type == "mongodb_local":
                    chats = list(db.chats.find(query).sort("timestamp", 1).limit(500))
                else:
                    chats = list(db.chats.find(query, sort=("timestamp", 1), limit=500))
                _build_sessions(chats)
        except Exception as e:
            print(f"[Chat Sessions] DB error: {e}")

    # Fallback to in-memory
    if not sessions:
        filtered = [
            c for c in sorted(_CHAT_HISTORY, key=lambda x: x.get('timestamp_str', ''), reverse=False)
            if (user_email and c.get('userEmail') == user_email) or
               (patient_id and c.get('patientId') == patient_id)
        ]
        _build_sessions([
            {**c, 'timestamp': None, 'timestamp_str': c.get('timestamp_str', '')}
            for c in filtered
        ])

    # Sort by most recent message time, newest first
    session_list = sorted(
        sessions.values(),
        key=lambda x: x.get("last_time", x["time"]),
        reverse=True
    )
    # Remove internal tracking field before returning
    for s in session_list:
        s.pop("last_time", None)

    return jsonify({"status": "success", "sessions": session_list}), 200


@chat_bp.route('/history', methods=['GET'])
def get_chat_history():
    """Get chat messages — filtered by session or user."""
    user_email = request.args.get('userEmail', '')
    patient_id = request.args.get('patientId', '')
    session_id = request.args.get('session_id', '')
    limit = int(request.args.get('limit', 50))

    history = []
    db = _try_db()

    if db is not None:
        try:
            from database_setup import db_manager
            query = {}
            if session_id:
                query['session_id'] = session_id
            elif user_email:
                query['userEmail'] = user_email
            elif patient_id:
                query['patientId'] = patient_id

            if db_manager.db_type == "mongodb_local":
                chats = db.chats.find(query).sort("timestamp", 1).limit(limit)
            else:
                chats = db.chats.find(query, sort=("timestamp", 1), limit=limit)

            for c in chats:
                history.append({
                    "id": str(c.get("_id", c.get("id", ""))),
                    "session_id": c.get("session_id", ""),
                    "user_message": c.get("user_message", ""),
                    "ai_response": c.get("ai_response", ""),
                    "timestamp": c.get("timestamp_str", str(c.get("timestamp", ""))),
                    "has_image": bool(c.get("has_image", False))
                })
        except Exception as e:
            print(f"[Chat History] DB error: {e}")

    if not history and _CHAT_HISTORY:
        filtered = [
            c for c in _CHAT_HISTORY
            if (session_id and c.get('session_id') == session_id) or
               (not session_id and user_email and c.get('userEmail') == user_email) or
               (not session_id and patient_id and c.get('patientId') == patient_id)
        ]
        for c in filtered[-limit:]:
            history.append({
                "id": c.get("_id", ""),
                "session_id": c.get("session_id", ""),
                "user_message": c.get("user_message", ""),
                "ai_response": c.get("ai_response", ""),
                "timestamp": c.get("timestamp_str", ""),
                "has_image": c.get("has_image", False)
            })

    return jsonify({"status": "success", "history": history}), 200


@chat_bp.route('/delete/<chat_id>', methods=['DELETE'])
def delete_chat(chat_id: str):
    """Delete a specific chat message."""
    db = _try_db()
    if db is not None:
        try:
            from database_setup import db_manager
            if db_manager.db_type == "mongodb_local":
                from bson import ObjectId
                try:
                    db.chats.delete_one({"_id": ObjectId(chat_id)})
                except Exception:
                    # If chat_id is a UUID string, try deleting by string _id
                    db.chats.delete_one({"_id": chat_id})
            else:
                db.chats.delete_one({"id": chat_id})
        except Exception as e:
            print(f"[Delete Chat] DB error: {e}")

    global _CHAT_HISTORY
    _CHAT_HISTORY = [c for c in _CHAT_HISTORY if c.get("_id") != chat_id]
    return jsonify({"status": "success", "message": "Chat deleted."}), 200


@chat_bp.route('/delete-session/<session_id>', methods=['DELETE'])
def delete_session(session_id: str):
    """Delete all messages in a chat session."""
    data = request.get_json() or {}
    user_email = data.get('userEmail', '')

    db = _try_db()
    if db is not None:
        try:
            query = {"session_id": session_id}
            if user_email:
                query["userEmail"] = user_email
            db.chats.delete_many(query)
        except Exception as e:
            print(f"[Delete Session] DB error: {e}")

    global _CHAT_HISTORY
    _CHAT_HISTORY = [c for c in _CHAT_HISTORY if c.get("session_id") != session_id]
    return jsonify({"status": "success", "message": "Chat session deleted."}), 200


@chat_bp.route('/delete-all', methods=['DELETE'])
def delete_all_chats():
    """Delete all chats for a user."""
    data = request.get_json() or {}
    user_email = data.get('userEmail', '')
    patient_id = data.get('patientId', '')

    db = _try_db()
    if db is not None:
        try:
            query = {}
            if user_email:
                query['userEmail'] = user_email
            elif patient_id:
                query['patientId'] = patient_id
            if query:
                db.chats.delete_many(query)
        except Exception as e:
            print(f"[Delete All Chats] DB error: {e}")

    global _CHAT_HISTORY
    _CHAT_HISTORY = [
        c for c in _CHAT_HISTORY
        if not (c.get('userEmail') == user_email or c.get('patientId') == patient_id)
    ]
    return jsonify({"status": "success", "message": "All chats deleted."}), 200
