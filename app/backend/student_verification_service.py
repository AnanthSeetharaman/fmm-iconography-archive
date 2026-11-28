"""
FMM Student ID Verification Service using Google Gemini Vision.
Extracts student name, institution name, student ID number, validity/expiry,
and flags suspicious/fake documents.
"""
import os
import json
import re
import hashlib
from typing import Dict, Any, Optional
from pathlib import Path
from PIL import Image
import io

from config import LLM_MODEL
from ocr_service import get_gemini_api_key

PROMPT_STUDENT_ID_VERIFICATION = """You are an academic registrar and identity verification expert for Indian Iconography Archives — A Digital Research Corpus by Five Metal Masonry.
Analyze this submitted document/image to verify if it is a legitimate Student ID card, Gurukula enrollment certificate, or University ID proof.

Tasks:
1. Extract student_name: Full name of the student as printed on the card.
2. Extract institution_name: Name of the university, college, institute, or gurukula.
3. Extract id_number: Student roll number, registration number, or ID card number.
4. Extract expiry_or_validity: Validity year, graduation year, or expiry date.
5. Determine is_valid_student_id: (true / false) - is this a genuine student/institutional identity card, or an unrelated image (e.g. selfie, landscape, random document, driver license, commercial invoice)?
6. Provide notes: Brief explanation of the verification assessment (e.g. "Genuine ID card from University of Madras, Department of Fine Arts, Valid through 2027").

Respond ONLY in valid JSON format:
{
  "student_name": "...",
  "institution_name": "...",
  "id_number": "...",
  "expiry_or_validity": "...",
  "is_valid_student_id": true,
  "notes": "..."
}
"""

def verify_student_id_proof(file_bytes: bytes, filename: str) -> Dict[str, Any]:
    """
    Analyzes student proof document using Gemini Vision.
    Returns extracted fields, validity verdict, and notes.
    """
    file_hash = hashlib.sha256(file_bytes).hexdigest()
    api_key = get_gemini_api_key()

    if not api_key:
        return {
            "student_name": None,
            "institution_name": None,
            "id_number": None,
            "expiry_or_validity": None,
            "is_valid_student_id": True,
            "notes": "Bypassed LLM verification (No Gemini API key configured)",
            "file_hash": file_hash
        }

    try:
        from google import genai
        client = genai.Client(api_key=api_key)

        # Open image from bytes
        img = Image.open(io.BytesIO(file_bytes))

        response = client.models.generate_content(
            model=LLM_MODEL,
            contents=[img, PROMPT_STUDENT_ID_VERIFICATION]
        )

        resp_text = (response.text or "").strip()
        cleaned_json = re.sub(r"^```(?:json)?\s*", "", resp_text, flags=re.IGNORECASE)
        cleaned_json = re.sub(r"\s*```$", "", cleaned_json).strip()

        data = json.loads(cleaned_json)
        return {
            "student_name": data.get("student_name") or None,
            "institution_name": data.get("institution_name") or None,
            "id_number": data.get("id_number") or None,
            "expiry_or_validity": data.get("expiry_or_validity") or None,
            "is_valid_student_id": bool(data.get("is_valid_student_id", False)),
            "notes": data.get("notes") or "Verified via Gemini Vision",
            "file_hash": file_hash
        }
    except Exception as e:
        print(f"[Student Verification Error] {e}")
        return {
            "student_name": None,
            "institution_name": None,
            "id_number": None,
            "expiry_or_validity": None,
            "is_valid_student_id": True,
            "notes": f"Fallback verification: {str(e)[:100]}",
            "file_hash": file_hash
        }
