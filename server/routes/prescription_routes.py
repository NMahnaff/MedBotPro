"""
Prescription Routes for MedBotPro
Handles: image/text upload, handwriting extraction via VisionService, 
         medication structuring via Gemini call_raw(), MongoDB storage.
"""

from flask import Blueprint, request, jsonify
from services.vision_service import VisionService
from services.gemini_service import GeminiService
import datetime
import uuid
import json
import re

prescription_bp = Blueprint('prescription_bp', __name__)


def _try_db():
    try:
        from database_setup import db_manager
        if db_manager.is_connected():
            return db_manager.get_database()
    except Exception:
        pass
    return None


@prescription_bp.route('/digitize', methods=['POST'])
def digitize_prescription():
    """Handle prescription image/text upload, extract and structure medication details."""
    if 'file' not in request.files:
        return jsonify({"error": "No file uploaded."}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No file selected."}), 400

    patient_id = request.form.get('patientId', 'anonymous')
    user_email = request.form.get('userEmail', 'anonymous')

    try:
        file_bytes = file.read()
        filename = file.filename.lower()

        # ── Step 1: Extract text from the prescription ─────────────────────────
        extracted_text = ""

        if filename.endswith(('.jpg', '.jpeg', '.png', '.webp', '.bmp', '.gif')):
            # Use VisionService (Gemini Vision → OpenAI Vision fallback)
            extracted_text = VisionService.extract_handwriting(file_bytes)

        elif filename.endswith('.pdf'):
            from services.ocr_service import OCRService
            extracted_text = OCRService.extract_text_from_pdf(file_bytes)

        elif filename.endswith(('.txt', '.csv')):
            # Safe UTF-8 decode with replacement for any non-encodable chars
            extracted_text = file_bytes.decode('utf-8', errors='replace')

        else:
            extracted_text = f"Unsupported format: {filename}. Please upload an image (JPG/PNG) or text file."

        # Ensure we have something to work with
        if not extracted_text or not extracted_text.strip():
            extracted_text = f"File received: {filename}. No text could be extracted."

        # Clean extracted_text of any problematic characters before sending to AI
        extracted_text = extracted_text.encode('utf-8', errors='replace').decode('utf-8')

        # ── Step 2: Structure with Gemini call_raw() ──────────────────────────
        structure_prompt = f"""You are a clinical pharmacist. The following text was extracted from a prescription:

"{extracted_text[:2000]}"

Parse this into a structured list of medications. Look for medication names, dosages, frequencies, and durations.

Return ONLY a valid JSON object (no markdown, no extra text):
{{
  "reminders": [
    {{
      "med": "Medication Name + Dosage (e.g., Amoxicillin 500mg)",
      "instruction": "When and how to take it (e.g., Take 1 capsule 3 times daily after meals)",
      "icon": "💊",
      "frequency": "e.g., 3x daily",
      "duration": "e.g., 7 days"
    }}
  ],
  "raw_text": "Brief summary of the extracted prescription text",
  "warnings": "Any important drug interaction warnings or general notes (empty string if none)",
  "doctor": "Doctor name if found, else empty string",
  "patient": "Patient name if found, else empty string"
}}

Extract EACH medication separately. If no medications can be identified, return an empty reminders array."""

        # Use call_raw() — NOT call_gemini_api() — to avoid chatbot system prompt interference
        structured_response = GeminiService.call_raw(structure_prompt)

        # ── Step 3: Parse the structured response ─────────────────────────────
        parsed = None
        if structured_response:
            clean = re.sub(r'^```(?:json)?\s*', '', structured_response.strip(), flags=re.MULTILINE)
            clean = re.sub(r'\s*```$', '', clean.strip(), flags=re.MULTILINE)
            json_match = re.search(r'\{.*\}', clean, re.DOTALL)
            if json_match:
                try:
                    parsed = json.loads(json_match.group())
                except json.JSONDecodeError:
                    pass

        analyzed_at = datetime.datetime.utcnow().strftime("%B %d, %Y at %H:%M")

        if parsed and parsed.get("reminders") is not None:
            response_data = {
                "status": "success",
                "reminders": parsed.get("reminders", []),
                "raw_text": parsed.get("raw_text", extracted_text[:500]),
                "warnings": parsed.get("warnings", ""),
                "doctor": parsed.get("doctor", ""),
                "patient": parsed.get("patient", ""),
                "analyzed_at": analyzed_at,
            }
        else:
            # Fallback: return the raw extraction text as a single reminder
            response_data = {
                "status": "success",
                "reminders": [
                    {
                        "med": "Prescription Analyzed",
                        "instruction": extracted_text[:300].encode('utf-8', errors='replace').decode('utf-8'),
                        "icon": "💊",
                        "frequency": "As prescribed",
                        "duration": "As directed"
                    }
                ],
                "raw_text": extracted_text[:500],
                "warnings": "",
                "doctor": "",
                "patient": "",
                "analyzed_at": analyzed_at,
            }

        # ── Step 4: Save to MongoDB ────────────────────────────────────────────
        db = _try_db()
        if db is not None:
            try:
                presc_doc = {
                    "id": str(uuid.uuid4()),
                    "patientId": patient_id,
                    "userEmail": user_email,
                    "filename": file.filename,
                    "extracted_text": extracted_text[:1000],
                    "structured_data": json.dumps(response_data.get("reminders", [])),
                    "analyzed_at": analyzed_at,
                }
                db.prescriptions.insert_one(presc_doc)
            except Exception as e:
                print(f"[Prescription] MongoDB save error: {e}")

        return jsonify(response_data), 200

    except Exception as e:
        # Ensure error message is safe for JSON serialization
        err_msg = str(e).encode('utf-8', errors='replace').decode('utf-8')
        print(f"[Prescription] Error: {err_msg}")
        return jsonify({"error": f"Failed to digitize prescription: {err_msg[:200]}"}), 500


@prescription_bp.route('/history', methods=['GET'])
def get_prescription_history():
    """Return past prescription analyses for a user."""
    user_email = request.args.get('userEmail', '').strip().lower()
    if not user_email:
        return jsonify({"status": "error", "message": "userEmail is required"}), 400

    prescriptions = []
    db = _try_db()
    if db is not None:
        try:
            from database_setup import db_manager
            query = {"userEmail": user_email}
            if db_manager.db_type == "mongodb_local":
                cursor = db.prescriptions.find(query).sort("analyzed_at", -1).limit(20)
            else:
                cursor = db.prescriptions.find(query, sort=("analyzed_at", -1), limit=20)

            for doc in cursor:
                # Try to extract doctor/patient names from structured data
                doctor_name = ""
                patient_name = ""
                try:
                    structured = json.loads(doc.get("structured_data", "[]"))
                    # structured_data is the reminders list; doctor/patient stored elsewhere
                except Exception:
                    pass

                prescriptions.append({
                    "id": str(doc.get("_id", doc.get("id", ""))),
                    "filename": doc.get("filename", ""),
                    "doctor_name": doc.get("doctor_name", doctor_name),
                    "patient_name": doc.get("patient_name", patient_name),
                    "raw_text": doc.get("extracted_text", "")[:300],
                    "analyzed_at": doc.get("analyzed_at", ""),
                })
        except Exception as e:
            print(f"[Prescription History] DB error: {e}")

    return jsonify({"status": "success", "prescriptions": prescriptions}), 200
