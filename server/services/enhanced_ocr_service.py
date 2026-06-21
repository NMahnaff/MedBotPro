"""
Enhanced OCR Service for MedBotPro
Multi-layer text extraction pipeline for medical lab reports.

Primary OCR Engine: EasyOCR (PyTorch-based, works on Windows CPU)
Fallback:          Gemini Vision API (if quota available)
PDF text:          PyMuPDF (for digital/text-based PDFs)
Image Preprocessing: OpenCV (upscale, grayscale, denoise, binarize)

Supports: PDF, JPG, PNG, WEBP, BMP
"""

import io
import os
import logging
from typing import Optional, List

import fitz          # PyMuPDF
import cv2
import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)

# ── EasyOCR singleton (lazy-loaded, downloads model on first use ~100MB) ──────
_easyocr_reader = None
_easyocr_failed = False

def _get_easyocr():
    """Lazy-load EasyOCR reader (CPU mode, English)."""
    global _easyocr_reader, _easyocr_failed
    if _easyocr_reader is not None:
        return _easyocr_reader
    if _easyocr_failed:
        return None
    try:
        import easyocr
        # gpu=False ensures CPU-only mode — no GPU required
        _easyocr_reader = easyocr.Reader(['en'], gpu=False, verbose=False)
        print("[OCR] EasyOCR initialised OK (CPU mode)")
        return _easyocr_reader
    except Exception as e:
        print(f"[OCR] EasyOCR init failed: {e}")
        _easyocr_failed = True
        return None


# ── OpenCV Preprocessing Strategies ──────────────────────────────────────────

def _decode_image(img_bytes: bytes) -> Optional[np.ndarray]:
    """Safely decode image bytes to BGR numpy array."""
    try:
        arr = np.frombuffer(img_bytes, dtype=np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is not None:
            return img
    except Exception:
        pass
    try:
        pil = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        return cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
    except Exception as e:
        print(f"[OCR] Image decode failed: {e}")
        return None


def _upscale_if_small(img: np.ndarray, min_side: int = 1200) -> np.ndarray:
    """Upscale small images — improves OCR accuracy significantly."""
    h, w = img.shape[:2]
    longest = max(h, w)
    if longest < min_side:
        scale = min_side / longest
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    return img


def _preprocess_variants(img_bytes: bytes) -> List[np.ndarray]:
    """
    Generate multiple preprocessed variants of an image.
    Returns a list of BGR arrays, best candidates for OCR.
    """
    base = _decode_image(img_bytes)
    if base is None:
        return []

    variants = []

    # Variant 0: Upscaled raw colour
    v0 = _upscale_if_small(base.copy())
    variants.append(v0)

    # Variant 1: Grayscale (clean text on white background)
    gray = cv2.cvtColor(v0, cv2.COLOR_BGR2GRAY)
    v1 = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    variants.append(v1)

    # Variant 2: Gentle denoise + sharpen (good for phone photos)
    denoised = cv2.fastNlMeansDenoising(gray, h=7)
    kernel = np.array([[0, -0.5, 0], [-0.5, 3, -0.5], [0, -0.5, 0]])
    sharpened = cv2.filter2D(denoised, -1, kernel)
    sharpened = np.clip(sharpened, 0, 255).astype(np.uint8)
    v2 = cv2.cvtColor(sharpened, cv2.COLOR_GRAY2BGR)
    variants.append(v2)

    # Variant 3: CLAHE + Otsu binarize (best for low contrast scans)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)
    _, binary = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    v3 = cv2.cvtColor(binary, cv2.COLOR_GRAY2BGR)
    variants.append(v3)

    return variants


# ── EasyOCR Runner ────────────────────────────────────────────────────────────

def _run_easyocr(img_bgr: np.ndarray) -> str:
    """Run EasyOCR on a BGR numpy array and return extracted text."""
    reader = _get_easyocr()
    if reader is None:
        return ""
    try:
        # EasyOCR accepts numpy array (BGR or RGB) or file path
        # detail=1 gives us [[box, text, confidence], ...]
        results = reader.readtext(img_bgr, detail=1, paragraph=False)
        if not results:
            return ""
        lines = []
        for (box, text, confidence) in results:
            if text and text.strip() and confidence > 0.15:  # low threshold for medical scans
                lines.append(text.strip())
        return "\n".join(lines)
    except Exception as e:
        print(f"[OCR] EasyOCR run error: {type(e).__name__}: {e}")
        return ""


def _run_easyocr_all_variants(img_bytes: bytes) -> str:
    """
    Run EasyOCR on all preprocessing variants, return the richest result.
    """
    variants = _preprocess_variants(img_bytes)
    if not variants:
        return ""

    best_text = ""
    for i, variant in enumerate(variants):
        try:
            text = _run_easyocr(variant)
            print(f"[OCR] Variant {i}: {len(text)} chars")
            if len(text) > len(best_text):
                best_text = text
        except Exception as e:
            print(f"[OCR] Variant {i} failed: {e}")

    return best_text


# ── Gemini Vision Fallback ────────────────────────────────────────────────────

def _gemini_vision_extract(img_bytes: bytes) -> str:
    """Use Gemini Vision API as a last-resort fallback when OCR is sparse."""
    gemini_key = os.getenv("GEMINI_API_KEY", "")
    if not gemini_key:
        return ""
    try:
        import google.generativeai as genai
        genai.configure(api_key=gemini_key)
        pil_img = Image.open(io.BytesIO(img_bytes))
        prompt = (
            "You are a medical OCR specialist. Extract ALL text from this medical lab report image "
            "exactly as it appears. Include every test name, value, unit, and reference range. "
            "Preserve the structure. Return only the extracted text, nothing else."
        )
        for model_name in ["models/gemini-2.0-flash", "models/gemini-2.0-flash-lite", "models/gemini-1.5-flash"]:
            try:
                model = genai.GenerativeModel(model_name)
                resp = model.generate_content([prompt, pil_img])
                if resp and resp.text and len(resp.text.strip()) > 30:
                    print(f"[OCR] Gemini Vision: {model_name} ({len(resp.text)} chars)")
                    return resp.text.strip()
            except Exception as e:
                err = str(e)
                if "429" in err or "quota" in err.lower():
                    print("[OCR] Gemini quota exceeded — skipping")
                    break
                print(f"[OCR] Gemini {model_name}: {err[:80]}")
    except Exception as e:
        print(f"[OCR] Gemini Vision setup failed: {e}")
    return ""


# ── PDF Extraction ────────────────────────────────────────────────────────────

def _extract_from_digital_pdf(file_bytes: bytes) -> str:
    """Extract embedded text from a digital PDF using PyMuPDF."""
    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        pages_text = []
        for page_num, page in enumerate(doc):
            text = page.get_text("text").strip()
            if len(text) < 40:
                blocks = page.get_text("blocks")
                if isinstance(blocks, list):
                    text = "\n".join(
                        str(b[4]).strip() for b in blocks if len(b) > 4 and b[4].strip()
                    )
            if text.strip():
                pages_text.append(f"--- Page {page_num+1} ---\n{text}")
        doc.close()
        return "\n\n".join(pages_text)
    except Exception as e:
        print(f"[OCR] PyMuPDF extract failed: {e}")
        return ""


def _extract_from_scanned_pdf(file_bytes: bytes) -> str:
    """
    For image-based PDFs: rasterize at 300 DPI → EasyOCR on each page.
    Falls back to Gemini Vision if EasyOCR gives < 50 chars per page.
    """
    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        pages_text = []
        max_pages = min(len(doc), 6)

        for page_num in range(max_pages):
            page = doc[page_num]
            mat = fitz.Matrix(300 / 72, 300 / 72)  # 300 DPI
            pix = page.get_pixmap(matrix=mat, alpha=False)
            img_bytes_page = pix.tobytes("png")

            # Run EasyOCR with all preprocessing variants
            page_text = _run_easyocr_all_variants(img_bytes_page)
            print(f"[OCR] PDF Page {page_num+1} EasyOCR: {len(page_text)} chars")

            # Gemini fallback for sparse pages
            if len(page_text.strip()) < 50:
                gemini_text = _gemini_vision_extract(img_bytes_page)
                if len(gemini_text) > len(page_text):
                    page_text = gemini_text
                    print(f"[OCR] PDF Page {page_num+1} used Gemini: {len(page_text)} chars")

            if page_text.strip():
                pages_text.append(f"--- Page {page_num+1} ---\n{page_text.strip()}")

        doc.close()
        return "\n\n".join(pages_text)
    except Exception as e:
        print(f"[OCR] Scanned PDF extraction failed: {e}")
        return ""


# ── Public API ────────────────────────────────────────────────────────────────

class EnhancedOCRService:
    """Multi-layer OCR pipeline for medical lab reports."""

    @staticmethod
    def extract_from_pdf(file_bytes: bytes) -> str:
        """
        PDF extraction pipeline:
        1. PyMuPDF digital text (fast, perfect)
        2. If sparse → rasterize pages → EasyOCR → Gemini Vision fallback
        """
        print("[OCR] Starting PDF extraction")

        digital_text = _extract_from_digital_pdf(file_bytes)
        if len(digital_text.strip()) > 100:
            print(f"[OCR] Digital PDF text: {len(digital_text)} chars")
            return digital_text

        print("[OCR] Sparse digital text — treating as scanned PDF")
        scanned_text = _extract_from_scanned_pdf(file_bytes)

        # Return the better result
        if len(scanned_text.strip()) >= len(digital_text.strip()):
            print(f"[OCR] Scanned PDF result: {len(scanned_text)} chars")
            return scanned_text
        return digital_text

    @staticmethod
    def extract_from_image(file_bytes: bytes, filename: str = "image.jpg") -> str:
        """
        Image extraction pipeline:
        1. EasyOCR with 4 OpenCV preprocessing strategies (takes best)
        2. Gemini Vision fallback if EasyOCR is sparse
        """
        print(f"[OCR] Starting image extraction: {filename}")

        # Try all preprocessing variants with EasyOCR
        best_text = _run_easyocr_all_variants(file_bytes)
        print(f"[OCR] EasyOCR best result: {len(best_text)} chars")

        # Gemini fallback if OCR is sparse
        if len(best_text.strip()) < 80:
            print("[OCR] Sparse EasyOCR — trying Gemini Vision")
            gemini_text = _gemini_vision_extract(file_bytes)
            if len(gemini_text) > len(best_text):
                print(f"[OCR] Gemini Vision result: {len(gemini_text)} chars")
                return gemini_text

        return best_text
