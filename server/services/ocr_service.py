"""
OCR Service for MedBotPro
Extracts text from PDF lab reports using PyMuPDF.
"""

import fitz  # PyMuPDF


class OCRService:

    @staticmethod
    def extract_text_from_pdf(filepath_or_bytes) -> str:
        """
        Extract all text from a PDF, page by page.
        Returns the full extracted text or an error string.
        """
        text_parts = []
        try:
            if isinstance(filepath_or_bytes, bytes):
                doc = fitz.open(stream=filepath_or_bytes, filetype="pdf")
            else:
                doc = fitz.open(filepath_or_bytes)

            total_pages = len(doc)
            for page_num, page in enumerate(doc):
                # Primary extraction
                page_text = page.get_text("text")

                # If primary gives almost nothing, try block layout mode
                if len(page_text.strip()) < 30:
                    page_text = page.get_text("blocks")
                    if isinstance(page_text, list):
                        page_text = "\n".join(
                            str(b[4]) for b in page_text if len(b) > 4
                        )

                if page_text and page_text.strip():
                    text_parts.append(f"--- Page {page_num + 1} of {total_pages} ---\n{page_text.strip()}")

            doc.close()

            full_text = "\n\n".join(text_parts).strip()

            if not full_text:
                return "PDF opened successfully but no text could be extracted. The document may be image-only (scanned). Please try uploading a clearer scan or a text-based PDF."

            return full_text

        except Exception as e:
            print(f"[OCR] PyMuPDF error: {e}")
            return f"PDF parsing failed: {str(e)[:200]}"
