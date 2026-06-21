"""
Vision Service for MedBotPro
Deciphers handwritten medical prescriptions.

Priority:
1. Google Gemini Vision (gemini-1.5-pro) — best handwriting recognition
2. OpenAI GPT-4o Vision (via ChatAnywhere proxy) — fallback with timeout
3. Structured fallback message — if both APIs fail
"""

import os
import base64


class VisionService:

    # Gemini vision models in priority order
    _GEMINI_VISION_MODELS = [
        "models/gemini-2.5-flash",
        "models/gemini-2.0-flash",
        "models/gemini-2.0-flash-lite",
    ]

    @staticmethod
    def extract_handwriting(image_bytes: bytes) -> str:
        """
        Extract medical text from a handwritten prescription image.
        Tries Gemini Vision first, then OpenAI GPT-4o via ChatAnywhere proxy.
        """
        result = VisionService._try_gemini_vision(image_bytes)
        if result and len(result.strip()) > 20 and "failed" not in result.lower()[:30]:
            return result

        result = VisionService._try_openai_vision(image_bytes)
        if result and len(result.strip()) > 20 and "failed" not in result.lower()[:30]:
            return result

        return VisionService._get_mock_result()

    @staticmethod
    def _try_gemini_vision(image_bytes: bytes) -> str:
        """Use Google Gemini Vision to analyze handwritten prescriptions."""
        api_key = os.getenv("GEMINI_API_KEY", "")
        if not api_key:
            print("[Gemini Vision] No API key configured.")
            return ""

        for model_name in VisionService._GEMINI_VISION_MODELS:
            try:
                import google.generativeai as genai
                import PIL.Image
                import io

                genai.configure(api_key=api_key)
                model = genai.GenerativeModel(model_name)
                image = PIL.Image.open(io.BytesIO(image_bytes))

                prompt = (
                    "You are a medical transcription specialist. "
                    "Carefully examine this handwritten doctor's prescription image and extract:\n\n"
                    "1. **Doctor/Clinic Name** (if visible)\n"
                    "2. **Patient Name** (if visible)\n"
                    "3. **Date** (if visible)\n"
                    "4. **Medicines Prescribed** — list each with:\n"
                    "   - Medicine name\n"
                    "   - Dosage (e.g., 500mg, 10ml)\n"
                    "   - Frequency (e.g., twice daily, after meals)\n"
                    "   - Duration (e.g., 5 days, 1 week)\n"
                    "5. **Special Instructions** (e.g., drink plenty of water, avoid alcohol)\n"
                    "6. **Follow-up Date** (if mentioned)\n\n"
                    "If any part is illegible, note it as '[illegible]'. "
                    "Format the response clearly with headers and bullet points."
                )

                response = model.generate_content([prompt, image])
                if response and response.text and len(response.text.strip()) > 20:
                    print(f"[Gemini Vision] Success with {model_name}")
                    return str(response.text).strip()

            except Exception as e:
                err = str(e)
                print(f"[Gemini Vision] {model_name} failed: {err[:120]}")
                if any(k in err.lower() for k in ("quota", "rate", "not found", "deprecated")):
                    continue
                break

        return ""

    @staticmethod
    def _try_openai_vision(image_bytes: bytes) -> str:
        """
        Fallback: OpenAI GPT-4o Vision via ChatAnywhere proxy.
        Includes timeout=30 and max_retries=1 for stability.
        """
        api_key = os.getenv("OPENAI_API_KEY", "")
        if not api_key:
            print("[OpenAI Vision] No API key configured.")
            return ""

        try:
            from openai import OpenAI

            client = OpenAI(
                api_key=api_key,
                base_url="https://api.chatanywhere.tech/v1",
                timeout=30.0,       # 30-second hard timeout
                max_retries=1,      # Retry once on network error
            )

            b64_image = base64.b64encode(image_bytes).decode("utf-8")

            response = client.chat.completions.create(
                model="gpt-4o",
                messages=[{
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": (
                                "You are a medical transcription specialist. "
                                "Extract all medical information from this handwritten prescription: "
                                "doctor name, patient name, date, medicines with dosages, "
                                "frequencies, durations, and any special instructions. "
                                "Format clearly with bullet points."
                            )
                        },
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/jpeg;base64,{b64_image}"}
                        }
                    ]
                }],
                max_tokens=1000,
            )

            content = response.choices[0].message.content
            if content and len(content.strip()) > 20:
                print("[OpenAI Vision] Success via ChatAnywhere proxy")
                return content.strip()

        except Exception as e:
            err_type = type(e).__name__
            print(f"[OpenAI Vision] {err_type}: {str(e)[:150]}")

        return ""

    @staticmethod
    def _get_mock_result() -> str:
        """Return a user-friendly message when all vision APIs fail."""
        return (
            "**Image Analysis Unavailable**\n\n"
            "The AI could not read this prescription image. This can happen when:\n"
            "- The image is blurry or low resolution\n"
            "- The handwriting is very small or unclear\n"
            "- The image has poor lighting\n\n"
            "**What you can do:**\n"
            "- Try taking a clearer photo in good lighting\n"
            "- Make sure the prescription fills most of the frame\n"
            "- Try again after retaking the photo\n\n"
            "**Alternatively**, you can type out the medicine names in the Symptom Chat and ask about them directly."
        )
