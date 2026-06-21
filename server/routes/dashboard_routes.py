"""
Dashboard Routes for MedBotPro
Handles: health score, vitals, recent activity
"""

from flask import Blueprint, request, jsonify, current_app
import datetime
import time

dashboard_bp = Blueprint('dashboard_bp', __name__)


def _try_db():
    try:
        from database_setup import db_manager
        if db_manager.is_connected():
            return db_manager.get_database()
    except Exception:
        pass
    return None


@dashboard_bp.route('/', methods=['GET'])
def get_dashboard():
    """Fetch user dashboard data: vitals, health score, recent activity."""
    user_email = request.args.get('userEmail', '').strip().lower()
    if not user_email:
        return jsonify({"error": "userEmail is required"}), 400
    
    # Check cache first for performance
    cache_key = f"dashboard_{user_email}"
    current_time = time.time()
    
    if hasattr(current_app, 'cache') and cache_key in current_app.cache:
        cached_data, timestamp = current_app.cache[cache_key]
        if current_time - timestamp < current_app.cache_timeout:
            return jsonify(cached_data), 200

    patient_id = request.args.get('patientId', 'anonymous')

    recent_activity = []
    vitals = None
    health_score_data = None

    db = _try_db()

    # --- Recent Activity (from chat history) ---
    if db is not None:
        try:
            query = {}
            if user_email:
                query['userEmail'] = user_email
            elif patient_id and patient_id != 'anonymous':
                query['patientId'] = patient_id

            if query:
                chats = db.chats.find(query).sort("timestamp", -1).limit(5)
                for c in chats:
                    ts = c.get("timestamp")
                    ts_str = ts.strftime("%b %d at %H:%M") if isinstance(ts, datetime.datetime) else str(ts)
                    recent_activity.append({
                        "type": "chat",
                        "message": c.get("user_message", "")[:80],
                        "response_preview": c.get("ai_response", "")[:100],
                        "time": ts_str
                    })
        except Exception as e:
            print(f"[Dashboard] DB chat error: {e}")

    # Fallback to in-memory chat history
    if not recent_activity:
        try:
            from routes.chat_routes import _CHAT_HISTORY
            filtered = [
                c for c in _CHAT_HISTORY
                if (user_email and c.get('userEmail') == user_email) or
                   (patient_id and patient_id != 'anonymous' and c.get('patientId') == patient_id)
            ]
            for c in list(reversed(filtered))[:5]:
                ts = c.get("timestamp_str", "")
                recent_activity.append({
                    "type": "chat",
                    "message": c.get("user_message", "")[:80],
                    "response_preview": c.get("ai_response", "")[:100],
                    "time": ts
                })
        except Exception:
            pass

    # --- Vitals (from health store) ---
    try:
        from routes.health_routes import _VITALS_STORE
        if user_email and user_email in _VITALS_STORE:
            vitals = _VITALS_STORE[user_email]
    except Exception:
        pass

    if not vitals and db is not None:
        try:
            v = db.vitals.find_one({"email": user_email})
            if v:
                v.pop("_id", None)
                vitals = v
        except Exception:
            pass

    # --- Health Score ---
    if vitals:
        try:
            from routes.health_routes import _calculate_health_score
            profile = {}
            try:
                from routes.auth_routes import _DEMO_USERS
                u = _DEMO_USERS.get(user_email, {})
                profile = {"age": u.get("age", 0), "allergies": u.get("allergies", [])}
            except Exception:
                pass
            if db is not None:
                try:
                    u = db.users.find_one({"email": user_email})
                    if u:
                        profile = {"age": u.get("age", 0), "allergies": u.get("allergies", [])}
                except Exception:
                    pass
            health_score_data = _calculate_health_score(vitals, profile)
        except Exception as e:
            print(f"[Dashboard] Health score error: {e}")

    # Build vitals display
    vitals_display = None
    if vitals:
        hr = vitals.get("heart_rate")
        sys_v = vitals.get("bp_systolic")
        dia_v = vitals.get("bp_diastolic")
        temp = vitals.get("temp_f")

        vitals_display = {
            "heart_rate": f"{hr} bpm" if hr else None,
            "blood_pressure": f"{sys_v}/{dia_v}" if sys_v and dia_v else None,
            "temp": f"{temp}°F" if temp else None
        }

    return jsonify({
        "health_score": health_score_data,
        "vitals": vitals_display,
        "raw_vitals": vitals,  # raw numbers for VitalsModal pre-population
        "recent_activity": recent_activity,
        "has_vitals": vitals is not None
    }), 200

