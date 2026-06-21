"""
Lab Report Routes for MedBotPro
Handles: file upload, multi-layer OCR/Vision extraction, AI analysis, MongoDB storage.

OCR Pipeline (lab_routes uses EnhancedOCRService):
  PDF  → PyMuPDF digital text → (sparse?) → rasterize pages → OpenCV preprocess → PaddleOCR → Gemini Vision
  Image → OpenCV preprocess → PaddleOCR → (sparse?) → Gemini Vision
"""

from flask import Blueprint, request, jsonify
from services.enhanced_ocr_service import EnhancedOCRService
from services.gemini_service import GeminiService
import datetime
import json
import re
import os

lab_bp = Blueprint('lab_bp', __name__)


def _try_db():
    try:
        from database_setup import db_manager
        if db_manager.is_connected():
            return db_manager.get_database()
    except Exception:
        pass
    return None


def _build_analysis_prompt(raw_text: str, is_sparse: bool = False) -> str:
    sparse_note = (
        "\nIMPORTANT: The OCR extraction from this document was imperfect and may be partial or noisy. "
        "Please do your best to identify any medical test names, values, and units in the text. "
        "If the text is unclear, still provide a summary of what you can identify and note any limitations.\n"
    ) if is_sparse else ""

    return f"""You are an expert clinical laboratory analyst. Analyze the following extracted lab report text and provide a comprehensive structured analysis.
{sparse_note}
Lab Report Text:
{raw_text[:6000]}

Return ONLY a valid JSON object with this EXACT structure (no markdown fences, no extra text):
{{
  "title": "Lab Report Analysis",
  "summary": "A 3-4 sentence plain-English summary of the overall results. Mention key findings, what is normal, and what is abnormal or concerning.",
  "insights": [
    {{
      "name": "Exact test name (e.g., Hemoglobin, Blood Glucose, WBC Count)",
      "value": "Exact result value with unit (e.g., 12.5 g/dL)",
      "reference": "Reference/normal range if available (e.g., 13.0-17.0 g/dL)",
      "status": "Normal",
      "msg": "2-3 sentences: what this test measures, what this result means, and any important implication."
    }}
  ],
  "recommendations": "Specific actionable recommendations based on the results.",
  "health_score": 80,
  "urgent_flags": []
}}

RULES:
1. status MUST be exactly one of: \"Normal\", \"High\", \"Low\", \"Critical\", \"Borderline\"
2. Include EVERY test result found in the report as a separate insight
3. health_score: integer 0-100 (90-100=excellent, 70-89=good, 50-69=borderline, <50=concerning)
4. urgent_flags: list strings for critical values needing immediate attention
5. If OCR text is partial/noisy, still analyze what is available — do not return empty insights
6. Do NOT include placeholder or empty entries"""


@lab_bp.route('/analyze', methods=['POST'])
def analyze_lab_report():
    """Handle real file upload, extract text via enhanced OCR pipeline, then analyze with AI."""
    if 'file' not in request.files:
        return jsonify({"error": "No file uploaded. Please attach a PDF, image, or text file."}), 400

    file = request.files['file']
    if not file.filename:
        return jsonify({"error": "No file selected."}), 400

    patient_id = request.form.get('patientId', 'anonymous')
    user_email = request.form.get('userEmail', 'anonymous')

    try:
        file_bytes = file.read()
        filename = file.filename
        filename_lower = filename.lower()
        raw_text = ""
        extraction_method = "unknown"

        # ── Step 1: Extract text from the uploaded file ────────────────────────
        if filename_lower.endswith('.pdf'):
            print(f"[Lab] Extracting PDF: {filename} ({len(file_bytes)} bytes)")
            raw_text = EnhancedOCRService.extract_from_pdf(file_bytes)
            extraction_method = "PDF (PyMuPDF + PaddleOCR)"

        elif filename_lower.endswith(('.jpg', '.jpeg', '.png', '.webp', '.bmp', '.tiff', '.tif')):
            print(f"[Lab] Extracting image: {filename} ({len(file_bytes)} bytes)")
            raw_text = EnhancedOCRService.extract_from_image(file_bytes, filename)
            extraction_method = "Image (OpenCV + PaddleOCR)"

        elif filename_lower.endswith(('.txt', '.csv')):
            try:
                raw_text = file_bytes.decode('utf-8', errors='replace')
            except Exception:
                raw_text = file_bytes.decode('latin-1', errors='replace')
            extraction_method = "plain text"

        else:
            return jsonify({
                "error": "Unsupported file format. Please upload a PDF, JPG, PNG, or TXT file."
            }), 400

        print(f"[Lab] Extraction done: {len(raw_text)} chars via {extraction_method}")

        # ── Step 2: Decide if extraction was sparse ─────────────────────────────
        is_sparse = len(raw_text.strip()) < 150

        # If truly nothing was extracted, return a clear error
        if len(raw_text.strip()) < 5:
            return jsonify({
                "error": (
                    "Could not extract any readable text from the uploaded file. "
                    "Please ensure: (1) The image/scan is clear and well-lit. "
                    "(2) Try a higher resolution scan (300 DPI+). "
                    "(3) Upload a digital PDF version if available."
                )
            }), 422

        # ── Step 3: AI Analysis ─────────────────────────────────────────────────
        analysis_prompt = _build_analysis_prompt(raw_text, is_sparse=is_sparse)
        ai_response = GeminiService.call_raw(analysis_prompt)
        print(f"[Lab] AI response: {len(ai_response or '')} chars")

        # ── Step 4: Parse JSON response ─────────────────────────────────────────
        parsed = None
        if ai_response:
            # Strip markdown code fences
            clean = re.sub(r'^```(?:json)?\s*', '', ai_response.strip(), flags=re.MULTILINE)
            clean = re.sub(r'\s*```\s*$', '', clean.strip(), flags=re.MULTILINE)
            json_match = re.search(r'\{.*\}', clean, re.DOTALL)
            if json_match:
                try:
                    parsed = json.loads(json_match.group())
                except json.JSONDecodeError as je:
                    print(f"[Lab] JSON parse error: {je} — raw: {ai_response[:200]}")

        analyzed_at = datetime.datetime.utcnow().strftime("%B %d, %Y at %H:%M")

        if parsed:
            parsed["date"] = analyzed_at
            parsed.setdefault("title", "Lab Report Analysis")
            parsed.setdefault("summary", "Analysis complete.")
            parsed.setdefault("insights", [])
            parsed.setdefault("recommendations", "Consult a healthcare professional for interpretation.")
            parsed.setdefault("urgent_flags", [])
            parsed.setdefault("health_score", None)
            result_data = parsed
        else:
            # Fallback — still show what the AI said in text form
            result_data = {
                "title": "Lab Report Analysis",
                "date": analyzed_at,
                "summary": (
                    ai_response[:600] if ai_response
                    else f"Text extracted ({len(raw_text)} chars) but AI could not produce structured output. Please try again."
                ),
                "insights": [],
                "recommendations": "Please consult a healthcare professional to review these results.",
                "urgent_flags": [],
                "health_score": None,
            }

        # ── Step 5: Save to MongoDB ─────────────────────────────────────────────
        db = _try_db()
        if db is not None:
            try:
                report_doc = {
                    "patientId": patient_id,
                    "userEmail": user_email.lower().strip(),
                    "filename": filename,
                    "extraction_method": extraction_method,
                    "extracted_text": raw_text[:4000],
                    "analysis": json.dumps(result_data),
                    "health_score": result_data.get("health_score"),
                    "analyzed_at": analyzed_at,
                    "created_at": datetime.datetime.utcnow(),
                }
                res = db.lab_reports.insert_one(report_doc)
                result_data["report_db_id"] = str(res.inserted_id)
                print(f"[Lab] Saved report to MongoDB: {res.inserted_id}")
            except Exception as e:
                print(f"[Lab] MongoDB save error: {e}")

        return jsonify({"status": "success", "data": result_data}), 200

    except Exception as e:
        import traceback
        print(f"[Lab] Unexpected error:\n{traceback.format_exc()}")
        return jsonify({"error": f"Analysis failed: {str(e)[:200]}"}), 500


@lab_bp.route('/history', methods=['GET'])
def get_lab_history():
    """Return past lab report analyses for a user."""
    user_email = request.args.get('userEmail', '').strip().lower()
    if not user_email:
        return jsonify({"status": "error", "message": "userEmail is required"}), 400

    reports = []
    db = _try_db()
    if db is not None:
        try:
            from database_setup import db_manager
            query = {"userEmail": user_email}
            if db_manager.db_type == "mongodb_local":
                cursor = db.lab_reports.find(query).sort("created_at", -1).limit(20)
            else:
                cursor = db.lab_reports.find(query, sort=("created_at", -1), limit=20)

            for doc in cursor:
                title = doc.get("filename", "Lab Report")
                summary = ""
                health_score = doc.get("health_score")
                try:
                    analysis = json.loads(doc.get("analysis", "{}"))
                    title = analysis.get("title", title)
                    summary = analysis.get("summary", "")[:150]
                    if health_score is None:
                        health_score = analysis.get("health_score")
                except Exception:
                    pass

                reports.append({
                    "id": str(doc.get("_id", doc.get("id", ""))),
                    "filename": doc.get("filename", ""),
                    "title": title,
                    "summary": summary,
                    "analyzed_at": doc.get("analyzed_at", ""),
                    "health_score": health_score,
                })
        except Exception as e:
            print(f"[Lab History] DB error: {e}")

    return jsonify({"status": "success", "reports": reports}), 200


@lab_bp.route('/report/<report_id>', methods=['GET'])
def get_report(report_id: str):
    """Fetch a specific report's full analysis by MongoDB ID."""
    db = _try_db()
    if db is None:
        return jsonify({"error": "Database unavailable"}), 503
    try:
        from bson import ObjectId
        try:
            doc = db.lab_reports.find_one({"_id": ObjectId(report_id)})
        except Exception:
            doc = db.lab_reports.find_one({"_id": report_id})
        if not doc:
            return jsonify({"error": "Report not found"}), 404
        analysis = {}
        try:
            analysis = json.loads(doc.get("analysis", "{}"))
        except Exception:
            pass
        analysis["date"] = doc.get("analyzed_at", "")
        return jsonify({"status": "success", "data": analysis}), 200
    except Exception as e:
        return jsonify({"error": str(e)[:200]}), 500
