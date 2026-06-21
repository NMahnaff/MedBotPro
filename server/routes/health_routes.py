"""
Health Vitals Routes for MedBotPro
Handles: save/retrieve user vitals, calculate health score
"""

from flask import Blueprint, request, jsonify, current_app
import datetime

health_bp = Blueprint('health_bp', __name__)

# In-memory vitals store: {email: {heart_rate, bp_systolic, bp_diastolic, temp_f, updated_at}}
_VITALS_STORE: dict = {}


def _try_db():
    try:
        if current_app.db is not None:
            current_app.db.list_collection_names()
            return current_app.db
    except Exception:
        pass
    return None


def _calculate_health_score(vitals: dict, profile: dict) -> dict:
    """
    Calculate a real health score from user data.
    Returns: {score: int, label: str, factors: list, tips: list}
    """
    score = 100
    factors = []
    tips = []

    hr = vitals.get("heart_rate")
    bp_sys = vitals.get("bp_systolic")
    bp_dia = vitals.get("bp_diastolic")
    temp_f = vitals.get("temp_f")
    age = profile.get("age", 0)
    allergies = profile.get("allergies", [])

    has_any_data = any([hr, bp_sys, temp_f])

    if not has_any_data:
        return {
            "score": None,
            "label": "No Data",
            "factors": ["No vitals entered yet. Please update your vitals."],
            "tips": ["Add your heart rate, blood pressure, and temperature to get your health score."],
            "requires_data": True
        }

    # Heart rate scoring
    if hr:
        if 60 <= hr <= 100:
            factors.append("Normal heart rate")
        elif 50 <= hr < 60:
            score -= 5
            factors.append("Slightly low heart rate")
            tips.append("Your heart rate is slightly low. Stay hydrated and rest.")
        elif 100 < hr <= 110:
            score -= 10
            factors.append("Elevated heart rate")
            tips.append("Your heart rate is elevated. Rest, avoid caffeine, and stay hydrated.")
        elif hr > 110 or hr < 50:
            score -= 25
            factors.append("Abnormal heart rate — consult a doctor")
            tips.append("Your heart rate is outside normal range. Please consult a doctor.")

    # Blood pressure scoring
    if bp_sys and bp_dia:
        if bp_sys < 120 and bp_dia < 80:
            factors.append("Normal blood pressure")
        elif bp_sys < 130 and bp_dia < 80:
            score -= 5
            factors.append("Elevated blood pressure")
            tips.append("Reduce sodium intake and manage stress.")
        elif bp_sys < 140 or bp_dia < 90:
            score -= 15
            factors.append("High blood pressure (Stage 1)")
            tips.append("Consider consulting a doctor about blood pressure management.")
        elif bp_sys >= 140 or bp_dia >= 90:
            score -= 30
            factors.append("High blood pressure (Stage 2) — see a doctor")
            tips.append("Your blood pressure is high. Please see a doctor promptly.")
        elif bp_sys < 90:
            score -= 15
            factors.append("Low blood pressure")
            tips.append("Increase fluid intake and avoid standing up too quickly.")

    # Temperature scoring
    if temp_f:
        if 97.0 <= temp_f <= 99.0:
            factors.append("Normal body temperature")
        elif 99.1 <= temp_f <= 100.4:
            score -= 10
            factors.append("Slightly elevated temperature (low-grade fever)")
            tips.append("You may have a low-grade fever. Rest and stay hydrated.")
        elif temp_f > 100.4:
            score -= 25
            factors.append("Fever — monitor closely")
            tips.append("You have a fever. Take Paracetamol, rest, and see a doctor if it persists over 48 hours.")

    # Age-based deductions
    if age and age > 60:
        score -= 5
        tips.append("Regular health check-ups are especially important at your age.")

    # Allergies
    if allergies and len(allergies) > 0:
        score -= 2
        factors.append(f"{len(allergies)} known allerg{'y' if len(allergies) == 1 else 'ies'} on record")

    score = max(0, min(100, score))

    if score >= 85:
        label = "Excellent"
    elif score >= 70:
        label = "Good"
    elif score >= 55:
        label = "Fair"
    elif score >= 40:
        label = "Poor"
    else:
        label = "Critical"

    return {
        "score": score,
        "label": label,
        "factors": factors if factors else ["Vitals within normal range"],
        "tips": tips if tips else ["Keep maintaining a healthy lifestyle!"],
        "requires_data": False
    }


@health_bp.route('/vitals', methods=['POST'])
def save_vitals():
    """Save user vitals."""
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    if not email:
        return jsonify({"status": "error", "message": "Email is required."}), 400

    vitals = {
        "email": email,
        "heart_rate": data.get("heart_rate"),          # int bpm
        "bp_systolic": data.get("bp_systolic"),         # int mmHg
        "bp_diastolic": data.get("bp_diastolic"),       # int mmHg
        "temp_f": data.get("temp_f"),                   # float °F
        "updated_at": datetime.datetime.utcnow().isoformat()
    }

    # Store in memory
    _VITALS_STORE[email] = vitals

    # Also persist to DB if available
    db = _try_db()
    if db is not None:
        try:
            db.vitals.update_one({"email": email}, {"$set": vitals}, upsert=True)
        except Exception as e:
            print(f"[Vitals] DB error: {e}")

    return jsonify({"status": "success", "message": "Vitals saved successfully."}), 200


@health_bp.route('/vitals', methods=['GET'])
def get_vitals():
    """Get user vitals."""
    email = request.args.get("email", "").strip().lower()
    if not email:
        return jsonify({"status": "error", "message": "Email is required."}), 400

    vitals = None

    db = _try_db()
    if db is not None:
        try:
            v = db.vitals.find_one({"email": email})
            if v:
                v.pop("_id", None)
                vitals = v
        except Exception as e:
            print(f"[Vitals Get] DB error: {e}")

    if not vitals:
        vitals = _VITALS_STORE.get(email)

    return jsonify({"status": "success", "vitals": vitals}), 200


@health_bp.route('/score', methods=['GET'])
def get_health_score():
    """Calculate health score for user."""
    email = request.args.get("email", "").strip().lower()
    if not email:
        return jsonify({"status": "error", "message": "Email is required."}), 400

    vitals = _VITALS_STORE.get(email, {})
    profile = {}

    db = _try_db()
    if db is not None:
        try:
            v = db.vitals.find_one({"email": email})
            if v:
                v.pop("_id", None)
                vitals = v
            u = db.users.find_one({"email": email})
            if u:
                profile = {"age": u.get("age", 0), "allergies": u.get("allergies", [])}
        except Exception as e:
            print(f"[Health Score] DB error: {e}")

    if not profile:
        try:
            from routes.auth_routes import _DEMO_USERS
            u = _DEMO_USERS.get(email, {})
            profile = {"age": u.get("age", 0), "allergies": u.get("allergies", [])}
        except Exception:
            pass

    result = _calculate_health_score(vitals, profile)
    return jsonify({"status": "success", **result}), 200
