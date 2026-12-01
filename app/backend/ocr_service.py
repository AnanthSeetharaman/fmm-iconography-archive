from embedding_service import text_to_dense_vector
import os
import sys
import re
import json
import uuid
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional
from database import get_db
from config import (
    IMAGES_STORAGE_DIR,
    LLM_MODEL,
    LLM_LODEL,
    PROMPT_OCR,
    PROMPT_ICONOGRAPHY_VALIDATION,
    PROMPT_VALIDATION,
)

# Common OCR character repairs for Sanskrit / IAST diacritics
OCR_CORRECTION_RULES = [
    (r"\bGaQeSa\b", "Gaṇeśa"),
    (r"\bGaQapati\b", "Gaṇapati"),
    (r"\bÄsTna\b", "Āsīna"),
    (r"\bäsrna\b", "āsīna"),
    (r"\bÄSiNA\b", "ĀSĪNA"),
    (r"\bMü\$kavähana\b", "Mūṣikavāhana"),
    (r"\bmü#ika\b", "mūṣika"),
    (r"\bTriSuQ4a\b", "Triśuṇḍa"),
    (r"\bTriSutpda\b", "Triśuṇḍa"),
    (r"\bpaöcamukha\b", "pañcamukha"),
    (r"\bPaficamukha\b", "Pañcamukha"),
    (r"\bA#Cabhuja\b", "Aṣṭabhuja"),
    (r"\bDagabhuja\b", "Daśabhuja"),
    (r"\bSthänaka\b", "Sthānaka"),
    (r"\bpadmäsana\b", "padmāsana"),
    (r"\bsukhäsana\b", "sukhāsana"),
    (r"\blalitäsana\b", "lalitāsana"),
    (r"\bardhaparyahkäsana\b", "ardhaparyaṅkāsana"),
    (r"\bbhadräsana\b", "bhadrāsana"),
    (r"\bsthala-puräQa\b", "sthala-purāṇa"),
    (r"\bÄdi Vinäyaka\b", "Ādi Vināyaka"),
    (r"\bSundä-bheda\b", "Śuṇḍā-bheda"),
    (r"\bBähu-bheda\b", "Bāhu-bheda"),
    (r"\bSODASA-BÅUJA\b", "ṢOḌAŚA-BHUJA"),
    (r"\bDAKSINAVARTL•:\b", "DAKṢIṆĀVARTA"),
    (r"\bAMKARA MURTI\b", "SAṄKARA MŪRTI"),
]

def get_gemini_api_key() -> str:
    """
    Retrieves the Google Gemini Vision API key with hierarchical resolution:
    1. Database param_config table (param_key = 'gemini_api_key')
    2. Environment variable (GEMINI_API_KEY)
    """
    try:
        conn = get_db()
        row = conn.execute(
            "SELECT param_value FROM param_config WHERE param_key = 'gemini_api_key' AND param_value IS NOT NULL AND TRIM(param_value) != ''"
        ).fetchone()
        conn.close()
        if row and row[0] and row[0].strip():
            return row[0].strip()
    except Exception as e:
        pass

    return os.environ.get("GEMINI_API_KEY", "").strip()


def get_active_gemini_model() -> str:
    """
    Retrieves the active Gemini model ID with hierarchical resolution:
    1. Database param_config table (param_group = 'ocr', param_key = 'gemini_model')
    2. Environment variable / config.LLM_MODEL (default 'gemini-3.8-flash')
    """
    try:
        conn = get_db()
        row = conn.execute(
            "SELECT param_value FROM param_config WHERE param_key = 'gemini_model' AND param_value IS NOT NULL AND TRIM(param_value) != '' LIMIT 1"
        ).fetchone()
        conn.close()
        if row and row[0] and str(row[0]).strip():
            return str(row[0]).strip()
    except Exception:
        pass
    return LLM_MODEL


def get_active_vertex_location() -> str:
    """
    Retrieves the active Vertex AI endpoint location:
    1. Database param_config table (param_group = 'ocr', param_key = 'vertex_ai_location')
    2. Environment variable VERTEX_AI_LOCATION
    3. Default 'global'
    """
    try:
        conn = get_db()
        row = conn.execute(
            "SELECT param_value FROM param_config WHERE param_key = 'vertex_ai_location' AND param_value IS NOT NULL AND TRIM(param_value) != '' LIMIT 1"
        ).fetchone()
        conn.close()
        if row and row[0] and str(row[0]).strip():
            return str(row[0]).strip()
    except Exception:
        pass
    return os.environ.get("VERTEX_AI_LOCATION") or "global"


_GENAI_CLIENT_CACHE: Dict[Tuple[str, str, str], Any] = {}


def get_genai_client(location: Optional[str] = None):
    """
    Returns a cached, authenticated google.genai.Client:
    1. On Google Cloud Run (K_SERVICE set), uses Vertex AI with Application Default Credentials (ADC)
       against the GCP project (complies with org policies that disallow API keys).
    2. Otherwise uses GEMINI_API_KEY if configured, with Vertex AI ADC as a final fallback.
    """
    from google import genai

    is_cloud_run = bool(os.environ.get("K_SERVICE"))
    gcp_project = (
        os.environ.get("GCP_PROJECT_ID")
        or os.environ.get("GOOGLE_CLOUD_PROJECT")
        or "fivemetalmasonry-archive"
    )
    vertex_location = location or get_active_vertex_location()

    if is_cloud_run:
        cache_key = ("vertex", gcp_project, vertex_location)
        if cache_key in _GENAI_CLIENT_CACHE:
            return _GENAI_CLIENT_CACHE[cache_key]
        try:
            client = genai.Client(vertexai=True, project=gcp_project, location=vertex_location)
            _GENAI_CLIENT_CACHE[cache_key] = client
            return client
        except Exception as e:
            print(f"[GenAI] Vertex AI ADC init failed on Cloud Run, trying API key fallback: {e}")

    api_key = get_gemini_api_key()
    if api_key:
        cache_key = ("apikey", api_key[:12], "")
        if cache_key in _GENAI_CLIENT_CACHE:
            return _GENAI_CLIENT_CACHE[cache_key]
        client = genai.Client(api_key=api_key)
        _GENAI_CLIENT_CACHE[cache_key] = client
        return client

    cache_key = ("vertex", gcp_project, vertex_location)
    if cache_key in _GENAI_CLIENT_CACHE:
        return _GENAI_CLIENT_CACHE[cache_key]
    try:
        client = genai.Client(vertexai=True, project=gcp_project, location=vertex_location)
        _GENAI_CLIENT_CACHE[cache_key] = client
        return client
    except Exception:
        return None


def validate_iconography_image(image_path: str) -> Tuple[bool, str]:
    """
    Validates with Google Gemini Vision whether the uploaded image belongs to the domain
    of sacred iconography, Shilpa Shastra, Hindu/Buddhist/Jain sculptures, sacred bronzes (Panchaloha),
    temple architecture, mudras, asanas, or epigraphic study plates.
    Rejects unrelated images (such as selfies, personal portraits, domestic animals, receipts, vehicles, everyday objects).
    Returns (is_valid: bool, reason: str).
    """
    client = get_genai_client()
    if not client:
        print("Gemini Iconography Validation: No Gemini client available; skipping image domain verification.")
        return True, "Domain validation bypassed (offline/no credentials configured)."

    try:
        from PIL import Image

        img = Image.open(image_path)

        response = client.models.generate_content(
            model=LLM_MODEL,
            contents=[img, PROMPT_ICONOGRAPHY_VALIDATION]
        )

        resp_text = (response.text or "").strip()
        if not resp_text:
            return True, "Empty validation response received from Gemini."

        # Strip optional markdown code fences
        cleaned_json = re.sub(r"^```(?:json)?\s*", "", resp_text, flags=re.IGNORECASE)
        cleaned_json = re.sub(r"\s*```$", "", cleaned_json).strip()

        try:
            data = json.loads(cleaned_json)
            is_valid = bool(data.get("is_valid", False))
            reason = data.get("reason", "Validation check completed.")
            return is_valid, reason
        except Exception:
            # Fallback regex extraction if JSON is wrapped in commentary
            m = re.search(r'"is_valid"\s*:\s*(true|false)', cleaned_json, re.IGNORECASE)
            r_m = re.search(r'"reason"\s*:\s*"([^"]+)"', cleaned_json, re.IGNORECASE)
            reason = r_m.group(1) if r_m else resp_text
            if m:
                is_valid = m.group(1).lower() == "true"
                return is_valid, reason

            if "false" in resp_text.lower() and ("reject" in resp_text.lower() or "not related" in resp_text.lower() or "invalid" in resp_text.lower()):
                return False, resp_text

            return True, reason
    except Exception as e:
        print(f"Gemini Iconography Validation error: {e}")
        return True, f"Validation warning: {e}"


def run_gemini_vision_ocr(image_path: str) -> str:
    """
    Executes Google Gemini Vision OCR using the configured LLM_MODEL with specialized Shilpa Shastra prompt.
    Preserves Sanskrit IAST transliterations, canonical titles, and iconometric descriptions.
    """
    try:
        client = get_genai_client()
        if not client:
            print("Gemini Vision: No Gemini client available (ADC or GEMINI_API_KEY)")
            return ""
        
        from PIL import Image
        
        img = Image.open(image_path)
        
        response = client.models.generate_content(
            model=LLM_MODEL,
            contents=[img, PROMPT_OCR]
        )
        if response and response.text:
            return response.text.strip()
        return ""
    except Exception as e:
        print(f"Gemini Vision OCR error: {e}")
        return ""

def get_gcp_vision_client():
    from google.cloud import vision
    from config import BACKEND_DIR
    sa_file = BACKEND_DIR / "gcp_sa_key.json"
    if sa_file.exists():
        return vision.ImageAnnotatorClient.from_service_account_file(str(sa_file))
    return vision.ImageAnnotatorClient()

def run_gcp_vision_ocr(image_path: str) -> str:
    """
    Executes Google Cloud Vision Document Text Detection (99.5%+ scholar-grade OCR).
    Free tier allows 1,000 document/image pages per month at zero cost.
    Automatically uses service account key locally, or GCP Cloud Run IAM credentials in production.
    """
    try:
        from google.cloud import vision
        client = get_gcp_vision_client()

        with open(image_path, "rb") as image_file:
            img_bytes = image_file.read()

        image = vision.Image(content=img_bytes)
        response = client.document_text_detection(image=image)

        if response.error.message:
            print(f"GCP Vision OCR warning: {response.error.message}")
            return ""

        return response.full_text_annotation.text or ""
    except Exception as e:
        print(f"GCP Vision API error: {e}")
        return ""

def run_windows_native_ocr(image_path: str) -> str:
    """
    Executes Windows Native OCR (Windows.Media.Ocr) through PowerShell.
    Works out-of-the-box on Windows 10/11 with 0 external dependencies.
    """
    ps_script = f"""
    Add-Type -AssemblyName System.Runtime.WindowsRuntime
    $asTaskGeneric = [System.WindowsRuntimeSystemExtensions].GetMethods() | ? {{ $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' }} | Select-Object -First 1

    Function Await($WinRtTask, $ResultType) {{
        $netTask = $asTaskGeneric.MakeGenericMethod($ResultType).Invoke($null, @($WinRtTask))
        $netTask.Wait(-1) | Out-Null
        $netTask.Result
    }}

    [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime] | Out-Null
    [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType = WindowsRuntime] | Out-Null
    [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime] | Out-Null

    $file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync('{os.path.abspath(image_path)}')) ([Windows.Storage.StorageFile])
    $stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    $decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
    $result = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
    [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
    Write-Output $result.Text
    """

    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True
        )
        return proc.stdout.strip()
    except Exception as e:
        print(f"Windows OCR warning: {e}")
        return ""

def perform_ocr(image_path: str, engine: str = "gcp_vision") -> Tuple[str, str, str]:
    """
    Scholar OCR Dispatcher:
    1. 'gcp_vision' (Default): Google Cloud Vision API Document Text Detection (1,000 free calls/month,
       99.5%+ scholar accuracy). Falls back to Gemini Vision or Windows Native OCR.
    2. 'gemini_vision': Google Gemini Vision Model (configured via LLM_MODEL).
    3. 'windows_native': Windows.Media.Ocr subsystem (offline Windows).
    Returns: (raw_ocr_text, cleaned_ocr_text, engine_name_used)
    """
    engine_used = engine
    raw_ocr = ""

    if engine in ("gcp_vision", "google_cloud_vision", "default"):
        raw_ocr = run_gcp_vision_ocr(image_path)
        if raw_ocr:
            engine_used = "google_cloud_vision"
        else:
            print("GCP Cloud Vision returned empty or failed, attempting fallbacks...")
            raw_ocr = run_gemini_vision_ocr(image_path)
            if raw_ocr:
                engine_used = f"{LLM_MODEL} (fallback)"
            else:
                raw_ocr = run_windows_native_ocr(image_path)
                engine_used = "windows_media_ocr (fallback)"
    elif engine == "gemini_vision":
        raw_ocr = run_gemini_vision_ocr(image_path)
        if raw_ocr:
            engine_used = LLM_MODEL
        else:
            print("Gemini Vision returned empty or failed, attempting GCP Vision fallback...")
            raw_ocr = run_gcp_vision_ocr(image_path)
            if raw_ocr:
                engine_used = "google_cloud_vision (fallback)"
            else:
                raw_ocr = run_windows_native_ocr(image_path)
                engine_used = "windows_media_ocr (fallback)"
    elif engine == "windows_native":
        raw_ocr = run_windows_native_ocr(image_path)
        engine_used = "windows_media_ocr"
    else:
        raw_ocr = run_gcp_vision_ocr(image_path)
        if raw_ocr:
            engine_used = "google_cloud_vision"
        else:
            raw_ocr = run_gemini_vision_ocr(image_path) or run_windows_native_ocr(image_path)
            engine_used = LLM_MODEL if raw_ocr else "fallback"

    cleaned = clean_ocr_text(raw_ocr) if raw_ocr else ""
    return raw_ocr, cleaned, engine_used

def clean_ocr_text(raw_text: str) -> str:
    """Normalizes OCR text and fixes common diacritic encoding artifacts."""
    text = raw_text
    for pattern, replacement in OCR_CORRECTION_RULES:
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text).strip()
    return text



def extract_plate_structured_metadata(raw_text: str, image_filename: Optional[str] = None) -> Dict[str, Any]:
    """
    Extracts structured epigraphic metadata from plate OCR text:
    - series_banner: Detected series (e.g. 'GOD IS IN THE DETAILS')
    - study_title: Extracted divinity / subject title (e.g. 'MAHESVARI', 'PARVATI with SKANDA and an attendant')
    - period: Canonical dating (e.g. '11th Century A.D')
    - provenance: Museum / Temple location (e.g. 'Govt. Museum, Chennai, TN')
    - ayudhas_and_attributes: Detected weapons, mudras, attributes
    - iconographic_annotations: Structured scholarly observations/sentences
    """
    if not raw_text:
        return {
            "series_banner": "FIVE METAL MASONRY",
            "study_title": "Archival Plate Study",
            "period": "11th Century A.D",
            "provenance": "Govt. Museum, Chennai, TN",
            "ayudhas_and_attributes": [],
            "iconographic_annotations": []
        }

    lines = [ln.strip() for ln in re.split(r"[\r\n]+", raw_text) if ln.strip()]

    # 1. Detect Series Banner
    banner = "FIVE METAL MASONRY"
    if any("GOD IS IN THE DETAILS" in ln.upper() for ln in lines):
        banner = "GOD IS IN THE DETAILS"
    elif any("PANCHALOHA" in ln.upper() for ln in lines):
        banner = "PANCHALOHA PRIMER"

    # 2. Extract Period & Provenance
    period = ""
    provenance = ""
    for ln in lines:
        if not period:
            p_match = re.search(r"\b\d{1,2}(?:st|nd|rd|th)?\s+Century(?:\s+[A-Z.]+)?(?=$|\s|[.,;])", ln, re.I)
            if p_match:
                period = p_match.group(0).strip(" .,;")
        if not provenance:
            if any(k in ln.lower() for k in ("museum", "temple", "gallery", "collection")):
                cleaned_loc = re.sub(r"^[.\-•–—\s,]+", "", ln).strip(" .–—•\t")
                # Capture full institution name including preceding city/qualifier (e.g. "Thanjavur Museum, TN")
                prov_match = re.search(
                    r"((?:[A-Za-z][A-Za-z.'\-]+\s+){0,4}(?:Museum|Temple|Gallery|Collection)[^.\n]*(?:,\s*[^.\n]+)*)",
                    cleaned_loc,
                    re.I,
                )
                provenance = prov_match.group(1).strip(" .–—•\t") if prov_match else cleaned_loc

    # 3. Extract Study Title Header
    from ocr_grouping_service import extract_study_header
    title = extract_study_header(raw_text, "")

    # 4. Known Iconographic Attributes & Ayudhas
    KNOWN_ATTRIBUTES = {
        "trisula", "pasa", "abhaya", "kapala", "bringipada", "varada",
        "anjali", "chin", "dhyana", "kataka", "kartari", "chakra",
        "sankha", "gada", "padma", "parasu", "damaru", "agni",
        "khatvanga", "sarpa", "valaya", "makuta", "kundala"
    }

    ayudhas: List[str] = []
    meaningful: List[str] = []
    banner_skip = {"FIVE METAL MASONRY", "GOD IS IN THE DETAILS", "FMM", "5MM", "SMM"}

    for ln in lines:
        c = re.sub(r"^[.\-•–—\s]+", "", ln).strip()
        if not c or c.upper() in banner_skip or c == title or c == period or c == provenance:
            continue
        if "century" in c.lower() or "museum" in c.lower():
            continue
        if c.lower() in KNOWN_ATTRIBUTES:
            if c.capitalize() not in ayudhas:
                ayudhas.append(c.capitalize())
        else:
            meaningful.append(c)

    # 5. Group sentences into clean iconographic annotations
    annotations: List[str] = []
    buf: List[str] = []
    for m in meaningful:
        buf.append(m)
        if m.endswith(".") or len(" ".join(buf)) > 90:
            clean_s = " ".join(buf).strip(" •–—	")
            if len(clean_s) > 10 and not re.search(r"5?MM|FMM|FIVE METAL|ARCHIVE", clean_s, re.I):
                annotations.append(clean_s)
            buf = []
    if buf:
        clean_s = " ".join(buf).strip(" •–—	")
        if len(clean_s) > 10 and not re.search(r"5?MM|FMM|FIVE METAL|ARCHIVE", clean_s, re.I):
            annotations.append(clean_s)

    return {
        "series_banner": banner,
        "study_title": title or "Sacred Bronze Plate",
        "period": period or "11th Century A.D",
        "provenance": provenance or "Govt. Museum, Chennai, TN",
        "ayudhas_and_attributes": ayudhas,
        "iconographic_annotations": annotations
    }

def extract_candidate_proposals(cleaned_text: str) -> List[Dict[str, Any]]:
    """
    Extracts Layer 2 candidate entities from slide text matching against DuckDB taxonomy.
    """
    conn = get_db()
    # Load taxonomy terms and aliases
    terms = conn.execute("""
        SELECT t.id, t.canonical_name, t.iast_name, tt.name AS category
        FROM taxonomy_terms t
        JOIN taxonomy_types tt ON t.taxonomy_type_id = tt.id
    """).fetchall()

    aliases = conn.execute("""
        SELECT a.alias, a.term_id, t.canonical_name, t.iast_name, tt.name
        FROM term_aliases a
        JOIN taxonomy_terms t ON a.term_id = t.id
        JOIN taxonomy_types tt ON t.taxonomy_type_id = tt.id
        WHERE a.is_searchable = TRUE
    """).fetchall()
    conn.close()

    proposals = []
    text_lower = cleaned_text.lower()
    matched_term_ids = set()

    # 1. Match aliases
    for row in aliases:
        alias_str, term_id, canon, iast, cat = row
        if re.search(r"\b" + re.escape(alias_str.lower()) + r"\b", text_lower):
            if term_id not in matched_term_ids:
                matched_term_ids.add(term_id)
                idx = text_lower.find(alias_str.lower())
                start = max(0, idx - 40)
                end = min(len(cleaned_text), idx + len(alias_str) + 40)
                snippet = cleaned_text[start:end].strip()

                proposals.append({
                    "id": f"prop_{uuid.uuid4().hex[:8]}",
                    "term_id": term_id,
                    "canonical_name": canon,
                    "iast_name": iast,
                    "category": cat,
                    "matched_alias": alias_str,
                    "confidence": 0.95,
                    "evidence_snippet": f"...{snippet}...",
                    "approved": True
                })

    # 2. Match canonical terms
    for row in terms:
        term_id, canon, iast, cat = row
        if term_id not in matched_term_ids:
            if re.search(r"\b" + re.escape(canon.lower()) + r"\b", text_lower):
                matched_term_ids.add(term_id)
                idx = text_lower.find(canon.lower())
                start = max(0, idx - 40)
                end = min(len(cleaned_text), idx + len(canon) + 40)
                snippet = cleaned_text[start:end].strip()

                proposals.append({
                    "id": f"prop_{uuid.uuid4().hex[:8]}",
                    "term_id": term_id,
                    "canonical_name": canon,
                    "iast_name": iast,
                    "category": cat,
                    "matched_alias": None,
                    "confidence": 0.98,
                    "evidence_snippet": f"...{snippet}...",
                    "approved": True
                })


    # 3. AUTONOMOUS ICONOGRAPHY PATTERN DISCOVERY (Self-Learning Layer)
    # Detects newly introduced Mudras, Asanas, Vahanas, and Ayudhas not yet in taxonomy
    iconography_patterns = [
        # Mudra / Hasta pattern (e.g. "Sikhara literally means upright thumb...", "Abhaya hasta", "Jnana mudra")
        (r"\b([A-Z][a-zāīūṛśṣñṭḍṇ]+)\s+(?:literally\s+means|mudrā|mudra|hasta|gesture)", "Iconographic Element", "Mudra"),
        (r"\b([A-Z][a-zāīūṛśṣñṭḍṇ]+āsana|asina|sthānaka|tribhaṅga|tribhanga|lalitāsana)\b", "Iconographic Element", "Postural Asana"),
        (r"\b([A-Z][a-zāīūṛśṣñṭḍṇ]+vāhana|mūṣika|mooshika|garuda|nandi|mayura)\b", "Iconographic Element", "Vahana Mount"),
        (r"\b(prabhāvaḷi|prabhavali|triśūla|chakra|aṅkuśa|pāśa|damaru|agni|veṇu|flute)\b", "Iconographic Element", "Ayudha Attribute")
    ]

    for pat, cat, subcat in iconography_patterns:
        matches = re.finditer(pat, cleaned_text, re.IGNORECASE)
        for m in matches:
            raw_entity = m.group(1).capitalize()
            # Clean up suffix if needed
            clean_entity = re.sub(r'(literally|means)', '', raw_entity, flags=re.I).strip()
            if len(clean_entity) < 3:
                continue

            # Standardize entity title
            if subcat == "Mudra" and not clean_entity.lower().endswith("mudra") and not clean_entity.lower().endswith("hasta"):
                canonical_candidate = f"{clean_entity} Mudra"
            else:
                canonical_candidate = clean_entity

            # Check if already matched
            already_matched = any(p["canonical_name"].lower() == canonical_candidate.lower() for p in proposals)
            if not already_matched:
                new_term_id = f"t_{clean_entity.lower().replace(' ', '_')}"
                idx = m.start()
                start = max(0, idx - 40)
                end = min(len(cleaned_text), idx + 60)
                snippet = cleaned_text[start:end].strip()

                proposals.append({
                    "id": f"prop_auto_{uuid.uuid4().hex[:6]}",
                    "term_id": new_term_id,
                    "canonical_name": canonical_candidate,
                    "iast_name": canonical_candidate,
                    "category": cat,
                    "matched_alias": clean_entity,
                    "confidence": 0.94,
                    "evidence_snippet": f"...{snippet}...",
                    "is_new_discovery": True,
                    "subcat": subcat,
                    "approved": True
                })

    return proposals

def get_ocr_context() -> Dict[str, Any]:
    """
    Returns existing studies, series, and taxonomy categories to populate
    the Target Monograph selector and proposal category editors.
    """
    conn = get_db()
    try:
        studies_raw = conn.execute("""
            SELECT s.id, s.title, s.slug, s.study_number, s.series_id, ser.name AS series_name, s.total_slides, s.access_level
            FROM studies s
            LEFT JOIN series ser ON s.series_id = ser.id
            ORDER BY s.study_number ASC, s.title ASC
        """).fetchall()
        studies = []
        for r in studies_raw:
            studies.append({
                "id": r[0],
                "title": r[1],
                "slug": r[2],
                "study_number": r[3] or r[0],
                "series_id": r[4],
                "series_name": r[5] or "General Series",
                "total_slides": r[6] or 0,
                "access_level": r[7] or "public"
            })

        series_raw = conn.execute(
            "SELECT id, name, slug, scope, COALESCE(study_status, 'ongoing') FROM series ORDER BY sort_order ASC, name ASC"
        ).fetchall()
        series = [
            {
                "id": r[0],
                "name": r[1],
                "slug": r[2],
                "scope": r[3] or "",
                "study_status": str(r[4] or "ongoing").strip().lower(),
            }
            for r in series_raw
        ]

        categories = [
            {"code": "Mudra", "name": "Mudra / Hasta (Hand Gesture)"},
            {"code": "Asana", "name": "Asana (Posture / Stance)"},
            {"code": "Divinity", "name": "Divinity (Deity / Manifestation)"},
            {"code": "Ayudha", "name": "Ayudha (Weapon / Sacred Attribute)"},
            {"code": "Vahana", "name": "Vahana (Sacred Mount)"},
            {"code": "Form", "name": "Form (Murti Bheda)"},
            {"code": "Iconographic Element", "name": "Iconographic Element / Ornament"}
        ]
        profiles = []
        try:
            from gitd_profile_service import list_ocr_profiles
            profiles = list_ocr_profiles(conn)
        except Exception as _pe:
            print(f"[OCR Context] profiles load warning: {_pe}")
        return {"studies": studies, "series": series, "categories": categories, "profiles": profiles}
    finally:
        conn.close()

def create_new_study(title: str, subtitle: Optional[str] = None, series_id: int = 1, access_level: str = "member_only") -> Dict[str, Any]:
    """
    Creates a new research iconograph study in the studies table with proper foreign keys.
    Default access level is 'member_only' (premium).
    """
    conn = get_db()
    try:
        # Validate foreign key series_id
        ser_row = conn.execute("SELECT id, name FROM series WHERE id = ?", (series_id,)).fetchone()
        if not ser_row:
            raise ValueError(f"Foreign key violation: series_id {series_id} not found in series table.")

        clean_slug = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')
        if not clean_slug:
            clean_slug = f"study-{uuid.uuid4().hex[:6]}"

        existing_slug = conn.execute("SELECT id FROM studies WHERE slug = ?", (clean_slug,)).fetchone()
        if existing_slug:
            clean_slug = f"{clean_slug}-{uuid.uuid4().hex[:4]}"

        study_id = f"s_{clean_slug[:24]}"
        existing_id = conn.execute("SELECT id FROM studies WHERE id = ?", (study_id,)).fetchone()
        if existing_id:
            study_id = f"s_{uuid.uuid4().hex[:12]}"

        from gitd_profile_service import (
            format_backend_plate_number,
            format_display_plate_number,
            is_series_ongoing,
            next_ongoing_plate_number,
        )
        if is_series_ongoing(conn, int(series_id)):
            next_num = next_ongoing_plate_number(conn, int(series_id))
            study_num_db = format_backend_plate_number(next_num)
            study_num_disp = format_display_plate_number(next_num)
        else:
            count_studies = conn.execute("SELECT COUNT(*) FROM studies WHERE series_id = ?", (series_id,)).fetchone()[0]
            study_num_db = f"Study {count_studies + 1:04d}" if (count_studies + 1) > 999 else f"Study {count_studies + 1:03d}"
            study_num_disp = study_num_db
        sub = subtitle or f"Iconographical research iconograph on {title}"
        summary = f"{title} — {sub}. Curated iconographic documentation in Indian Iconography Archives (A Digital Research Corpus by Five Metal Masonry)."
        study_vec = text_to_dense_vector(f"{title} {sub} {ser_row[1]}")

        car_tier = "free" if access_level == "public" else "scholar_pro"
        now_ts = datetime.now(timezone.utc)
        conn.execute("""
            INSERT INTO studies (
                id, series_id, slug, title, subtitle, study_number, summary_markdown,
                access_level, total_slides, cover_image_url, required_tier, embedding, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, '/storage/images/default_cover.jpg', ?, ?, ?)
        """, (study_id, series_id, clean_slug, title, sub, study_num_db, summary, access_level, car_tier, study_vec, now_ts))

        return {
            "id": study_id,
            "title": title,
            "slug": clean_slug,
            "study_number": study_num_disp,
            "series_id": series_id,
            "series_name": ser_row[1],
            "total_slides": 0,
            "access_level": access_level
        }
    finally:
        conn.close()

def create_new_series(name: str, scope: Optional[str] = None) -> Dict[str, Any]:
    """
    Creates a new editorial series in the series table.
    """
    conn = get_db()
    try:
        clean_slug = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')
        existing = conn.execute("SELECT id FROM series WHERE slug = ? OR LOWER(name) = LOWER(?)", (clean_slug, name.strip())).fetchone()
        if existing:
            raise ValueError(f"An editorial series named '{name}' already exists.")

        max_row = conn.execute("SELECT COALESCE(MAX(id), 0) FROM series").fetchone()
        new_id = max_row[0] + 1
        scope_val = scope or f"Archival research iconograph series covering {name}"
        ser_vec = text_to_dense_vector(f"{name} {scope_val}")

        conn.execute("""
            INSERT INTO series (id, slug, name, scope, status, study_status, sort_order, embedding)
            VALUES (?, ?, ?, ?, 'active', 'ongoing', ?, ?)
        """, (new_id, clean_slug, name.strip(), scope_val, new_id, ser_vec))

        return {
            "id": new_id,
            "name": name.strip(),
            "slug": clean_slug,
            "scope": scope_val,
            "study_status": "ongoing",
        }
    finally:
        conn.close()

def commit_curator_approval(
    study_id: str,
    slide_number: Optional[int],
    slide_title: str,
    image_rel_url: str,
    raw_ocr: str,
    cleaned_ocr: str,
    approved_proposals: List[Dict[str, Any]],
    ocr_engine: str = LLM_MODEL,
    is_public: bool = False,
    study_title: Optional[str] = None,
    study_number: Optional[str] = None,
    access_level: str = "member_only",
    series_id: Optional[int] = None,
    gitd_extraction: Optional[Dict[str, Any]] = None,
    is_front_matter: bool = False,
    front_matter_label: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Commits an approved slide and its edited proposals into the database.
    Strictly verifies and populates foreign key relations across:
      studies -> study_slides (self-contained OCR + tags + embeddings)
      studies + taxonomy_terms -> study_taxonomy_mappings
      studies + study_slides + taxonomy_terms -> ai_metadata_proposals
      taxonomy_types -> taxonomy_terms -> term_aliases
    Plus series-specific tables (plate_object_metadata, plate_annotations, plate_taxonomy,
    ocr_processing_runs, search_documents) when GITD_V1 profile is active.
    """
    conn = get_db()
    slide_id = f"sl_{uuid.uuid4().hex[:12]}"
    is_gitd = bool(
        (isinstance(gitd_extraction, dict) and gitd_extraction.get("profile_id") == "GITD_V1")
        or series_id == 9
    )
    is_ayudha = bool(
        (isinstance(gitd_extraction, dict) and gitd_extraction.get("profile_id") == "AYUDHA_V1")
        or series_id == 7
    )
    eff_series_id = int(series_id) if series_id else (9 if is_gitd else (7 if is_ayudha else 1))

    from editorial_service import ensure_editorial_columns, extract_faithful_plate_text_and_refs, derive_material_iconographic_tags
    ensure_editorial_columns(conn)

    from gitd_profile_service import (
        format_backend_plate_number,
        is_series_ongoing,
        next_completed_content_plate_number,
        next_ongoing_plate_number,
        to_roman_lower,
    )
    raw_snum = (study_number or "").strip()
    eff_is_fm = bool(is_front_matter)
    eff_fm_label = (front_matter_label or "").strip() or None
    if not eff_is_fm and raw_snum and re.match(r"^(title(\s+page)?|overview|contents(\s+[ivxlcdm\d]+)?|front\s+matter.*)$", raw_snum, flags=re.I):
        eff_is_fm = True
        eff_fm_label = eff_fm_label or raw_snum
    if eff_is_fm and not eff_fm_label:
        eff_fm_label = raw_snum if raw_snum and not raw_snum.lower().startswith("plate") else "Front Matter"

    # Check if study exists; auto-create if missing to avoid orphan FK.
    study_row = conn.execute("SELECT id, total_slides FROM studies WHERE id = ?", (study_id,)).fetchone()
    if not study_row:
        clean_title = study_title or slide_title or "Curated Iconography Study"
        acc = access_level if access_level in ("public", "member_only", "scholar_tier", "premium") else "member_only"
        if eff_is_fm:
            fm_cnt_row = conn.execute(
                """
                SELECT COUNT(*)
                FROM study_slides sl
                JOIN studies st ON st.id = sl.study_id
                WHERE st.series_id = ? AND COALESCE(sl.is_front_matter, FALSE) = TRUE
                """,
                (eff_series_id,),
            ).fetchone()
            fm_idx = (int(fm_cnt_row[0] or 0) if fm_cnt_row else 0) + 1
            stud_num = f"Front Matter {to_roman_lower(fm_idx)}"
        elif is_series_ongoing(conn, eff_series_id):
            if not raw_snum or re.match(r"^study\s*\d+$", raw_snum, flags=re.I):
                stud_num = format_backend_plate_number(next_ongoing_plate_number(conn, eff_series_id))
            else:
                m_num = re.search(r"(\d+)\s*$", raw_snum)
                stud_num = format_backend_plate_number(int(m_num.group(1))) if m_num else raw_snum
        else:
            m_plate = re.match(r"^plate\s+(\d+)\s*$", raw_snum, flags=re.I)
            if m_plate:
                stud_num = format_backend_plate_number(int(m_plate.group(1)))
            elif not raw_snum or re.match(r"^study\s*\d+$", raw_snum, flags=re.I):
                stud_num = format_backend_plate_number(next_completed_content_plate_number(conn, eff_series_id))
            else:
                stud_num = raw_snum
        study_vec = text_to_dense_vector(f"{clean_title} {slide_title} {cleaned_ocr}")
        clean_slug = re.sub(r'[^a-z0-9]+', '-', study_id.lower()).strip('-')
        car_tier = "free" if acc == "public" else "scholar_pro"
        now_ts = datetime.now(timezone.utc)
        conn.execute("""
            INSERT INTO studies (id, series_id, slug, title, subtitle, study_number, summary_markdown, access_level, total_slides, cover_image_url, required_tier, status, embedding, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 'Curated Research Iconograph', ?, 0, ?, ?, 'published', ?, ?)
        """, (study_id, eff_series_id, clean_slug, clean_title, f"Iconograph on {clean_title}", stud_num, acc, image_rel_url, car_tier, study_vec, now_ts))

    # Calculate actual sequential slide number
    cur_count = conn.execute("SELECT COUNT(*) FROM study_slides WHERE study_id = ?", (study_id,)).fetchone()[0]
    effective_slide_number = cur_count + 1

    # 1. Insert the plate (study_slides) — keep raw_ocr separate from faithful plate_text; unreviewed AI notes stay unpublished
    faithful_pt, extracted_refs = extract_faithful_plate_text_and_refs(raw_ocr or "", slide_title=slide_title or "")
    slide_vec = text_to_dense_vector(f"{slide_title} {faithful_pt or cleaned_ocr}")
    plate_tags = []
    for _p in (approved_proposals or []):
        _nm = (_p.get("canonical_name") or "").strip()
        if _nm:
            plate_tags.append(_nm)
    if not plate_tags:
        plate_tags = derive_material_iconographic_tags(slide_title or "", "", faithful_pt)
    tags_vec = text_to_dense_vector(" ".join(plate_tags) if plate_tags else slide_title)
    conn.execute("""
        INSERT INTO study_slides (
            id, study_id, slide_number, slide_title, image_url, thumbnail_url,
            caption, extracted_ocr_text, cleaned_text, visual_elements_summary, sort_order,
            embedding, is_public, tags, tags_embedding, ocr_engine, language_tag, word_count, confidence_avg, tokens_json,
            plate_text, overview, plate_references, iconographic_tags, ai_draft_notes, review_status, content_version,
            is_front_matter, front_matter_label
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'en-US', ?, 0.98, '{}', ?, ?, ?, ?, ?, 'pending_review', 1, ?, ?)
    """, (
        slide_id, study_id, effective_slide_number, slide_title, image_rel_url, image_rel_url,
        f"Curated plate {effective_slide_number}", raw_ocr, faithful_pt or cleaned_ocr, "High-resolution iconography plate",
        effective_slide_number, slide_vec, bool(is_public), plate_tags, tags_vec, ocr_engine, len((faithful_pt or cleaned_ocr or "").split()),
        faithful_pt, f"Archival study plate: {slide_title}", extracted_refs or None, json.dumps(plate_tags, ensure_ascii=False), cleaned_ocr or None,
        eff_is_fm, eff_fm_label
    ))

    # 3. Update studies.total_slides and cover_image_url
    conn.execute("""
        UPDATE studies 
        SET total_slides = ?, cover_image_url = COALESCE(cover_image_url, ?)
        WHERE id = ?
    """, (effective_slide_number, image_rel_url, study_id))

    # 4. Insert approved proposals, auto-create new taxonomy terms, and link study mappings
    mappings_count = 0
    new_terms_count = 0
    new_aliases_count = 0

    for p in approved_proposals:
        canon_name = (p.get("canonical_name") or "").strip()
        if not canon_name:
            continue

        cat_name = (p.get("category") or "Iconographic Element").strip()
        iast_name = (p.get("iast_name") or canon_name).strip()
        evidence = (p.get("evidence_snippet") or f"Curated iconographic reference for {canon_name}").strip()
        conf_val = float(p.get("confidence") or 0.95)

        term_id = p.get("term_id")
        if not term_id:
            slug_stem = re.sub(r'[^a-z0-9]+', '_', canon_name.lower()).strip('_')
            term_id = f"t_{slug_stem}"

        # Resolve taxonomy_type_id to guarantee valid foreign key (1 to 6)
        cat_lower = cat_name.lower()
        if "divin" in cat_lower or "deity" in cat_lower or "god" in cat_lower:
            type_id = 1
        elif "form" in cat_lower or "murti" in cat_lower:
            type_id = 2
        elif "place" in cat_lower or "temple" in cat_lower:
            type_id = 4
        elif "period" in cat_lower or "dynasty" in cat_lower:
            type_id = 5
        elif "source" in cat_lower or "shastra" in cat_lower:
            type_id = 6
        else:
            type_id = 3  # Iconographic Element (Mudra, Asana, Ayudha, Vahana, etc.)

        # Check if term exists; if not, create it with foreign key to taxonomy_types
        term_exists = conn.execute("SELECT id FROM taxonomy_terms WHERE id = ?", (term_id,)).fetchone()
        if not term_exists:
            term_slug = re.sub(r'[^a-z0-9]+', '-', canon_name.lower()).strip('-')
            term_vec = text_to_dense_vector(f"{canon_name} {iast_name} {cat_name}")
            conn.execute("""
                INSERT INTO taxonomy_terms (id, taxonomy_type_id, canonical_name, iast_name, slug, description, embedding)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (term_id, type_id, canon_name, iast_name, term_slug, f"Curated {cat_name} plate concept", term_vec))
            new_terms_count += 1

            # Auto-seed searchable aliases
            alias_list = [canon_name]
            if iast_name and iast_name != canon_name:
                alias_list.append(iast_name)
            if "mudra" in canon_name.lower():
                alias_list.append(canon_name.lower().replace("mudra", "hasta").strip().title())
            for a in set(alias_list):
                if len(a) >= 3:
                    aid = f"al_{term_id}_{re.sub(r'[^a-z0-9]+', '_', a.lower())}"
                    # check alias exists
                    if not conn.execute("SELECT id FROM term_aliases WHERE id = ?", (aid,)).fetchone():
                        conn.execute("""
                            INSERT INTO term_aliases (id, term_id, alias, alias_type, is_searchable)
                            VALUES (?, ?, ?, 'canonical_variant', TRUE)
                        """, (aid, term_id, a))
                        new_aliases_count += 1

        # Insert into ai_metadata_proposals (FK: study_id, slide_id, mapped_term_id)
        prop_id = f"pr_{uuid.uuid4().hex[:8]}"
        conn.execute("""
            INSERT INTO ai_metadata_proposals VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, 'approved', 'Approved and verified by curator in Visual Ingestion Studio'
            )
        """, (
            prop_id, study_id, slide_id, effective_slide_number,
            cat_name.lower(), canon_name, term_id, conf_val, evidence
        ))

        # Insert into study_taxonomy_mappings (FK: study_id, term_id)
        map_id = f"m_{uuid.uuid4().hex[:8]}"
        conn.execute("""
            INSERT INTO study_taxonomy_mappings VALUES (
                ?, ?, ?, 'materially_discussed', ?, ?, TRUE, 'Curator approved via Visual OCR Studio'
            )
        """, (
            map_id, study_id, term_id, conf_val, json.dumps([effective_slide_number])
        ))
        mappings_count += 1

    gitd_res = None
    ayudha_res = None
    if isinstance(gitd_extraction, dict) and gitd_extraction.get("profile_id") == "GITD_V1":
        try:
            from gitd_profile_service import commit_gitd_plate_extraction
            merged_ext = dict(gitd_extraction)
            if approved_proposals:
                merged_ext["suggested_tags"] = approved_proposals
            if cleaned_ocr and cleaned_ocr.strip():
                merged_ext["verbatim_spatial_text"] = cleaned_ocr.strip()
            gitd_res = commit_gitd_plate_extraction(
                conn=conn,
                plate_id=slide_id,
                study_id=study_id,
                extraction=merged_ext,
                actor="curator",
                run_type="upload",
                preserve_approved=False,
                update_study_title=(not study_row),
            )
        except Exception as _ge:
            print(f"[GITD Commit] warning: {_ge}")
    elif isinstance(gitd_extraction, dict) and gitd_extraction.get("profile_id") == "AYUDHA_V1" and not eff_is_fm:
        try:
            from ayudha_profile_service import commit_ayudha_plate_extraction, sanitise_ayudha_searchable_prose
            merged_ay = dict(gitd_extraction)
            if approved_proposals:
                merged_ay["suggested_tags"] = approved_proposals
            if cleaned_ocr and cleaned_ocr.strip():
                merged_ay["verbatim_spatial_text"] = cleaned_ocr.strip()
                merged_ay["searchable_prose_sanitised"] = sanitise_ayudha_searchable_prose(cleaned_ocr.strip())
            ayudha_res = commit_ayudha_plate_extraction(
                conn=conn,
                plate_id=slide_id,
                study_id=study_id,
                extraction=merged_ay,
                actor="curator",
                run_type="upload",
                preserve_approved=False,
                update_study_title=(not study_row),
            )
        except Exception as _ae:
            print(f"[AYUDHA Commit] warning: {_ae}")
    else:
        try:
            from core_search_schema import reindex_plate_search_document
            reindex_plate_search_document(conn, slide_id)
            conn.commit()
        except Exception:
            try:
                conn.commit()
            except Exception:
                pass

    conn.close()

    # Build List of Tables Impacted audit
    tables_impacted = [
        {
            "table_name": "study_slides",
            "operation": "INSERT",
            "rows_impacted": 1,
            "description": f"Plate {effective_slide_number} recorded in '{study_id}' (URI: {image_rel_url})"
        },
        {
            "table_name": "studies",
            "operation": "UPDATE",
            "rows_impacted": 1,
            "description": f"Study '{study_id}' total_slides updated to {effective_slide_number}"
        },
        {
            "table_name": "ai_metadata_proposals",
            "operation": "INSERT",
            "rows_impacted": mappings_count,
            "description": f"{mappings_count} curator-edited proposals committed with evidence"
        },
        {
            "table_name": "study_taxonomy_mappings",
            "operation": "INSERT",
            "rows_impacted": mappings_count,
            "description": f"{mappings_count} controlled Layer 3 taxonomy connections mapped"
        }
    ]

    if new_terms_count > 0:
        tables_impacted.append({
            "table_name": "taxonomy_terms",
            "operation": "INSERT",
            "rows_impacted": new_terms_count,
            "description": f"{new_terms_count} newly discovered controlled terms added to taxonomy"
        })
    if new_aliases_count > 0:
        tables_impacted.append({
            "table_name": "term_aliases",
            "operation": "INSERT",
            "rows_impacted": new_aliases_count,
            "description": f"{new_aliases_count} phonetic and spelling aliases registered"
        })
    if gitd_res and gitd_res.get("status") == "success":
        tables_impacted.extend([
            {"table_name": "plate_object_metadata", "operation": "UPSERT", "rows_impacted": 1, "description": "GITD primary sculptural identification metadata stored"},
            {"table_name": "plate_annotations", "operation": "INSERT", "rows_impacted": gitd_res.get("annotations_count", 0), "description": "Independent spatial OCR annotations & hotspots stored"},
            {"table_name": "plate_taxonomy", "operation": "UPSERT", "rows_impacted": len(gitd_res.get("tags_committed", [])), "description": "Evidence-backed Tier 1-3 taxonomy mappings indexed"},
            {"table_name": "search_documents", "operation": "UPSERT", "rows_impacted": 1, "description": "Hybrid TSVECTOR + metadata search index refreshed"},
        ])
    if ayudha_res and ayudha_res.get("status") == "committed":
        tables_impacted.extend([
            {"table_name": "plate_attribute_metadata", "operation": "UPSERT", "rows_impacted": 1, "description": "Ayudha attribute identification & isolated prose stored"},
            {"table_name": "plate_classifications", "operation": "INSERT", "rows_impacted": 3, "description": "Graphical Guna checkbox states (Sāttvika / Rājasika / Tāmasika) stored"},
            {"table_name": "plate_content_segments", "operation": "INSERT", "rows_impacted": ayudha_res.get("segments_count", 0), "description": "Categorised attribute prose segments stored"},
            {"table_name": "plate_illustrations", "operation": "INSERT", "rows_impacted": ayudha_res.get("illustrations_count", 0), "description": "Segmented attribute illustration hotspots stored"},
            {"table_name": "attribute_assertions", "operation": "INSERT", "rows_impacted": ayudha_res.get("assertions_count", 0), "description": "Scoped relationship & numerical assertions stored"},
            {"table_name": "plate_taxonomy", "operation": "UPSERT", "rows_impacted": ayudha_res.get("tags_count", 0), "description": "Disambiguated Tier 1-3 taxonomy mappings indexed"},
            {"table_name": "search_documents", "operation": "UPSERT", "rows_impacted": 1, "description": "Index-isolated TSVECTOR + relationship search index refreshed"},
        ])

    return {
        "status": "success",
        "message": f"Plate {effective_slide_number} successfully ingested into the Digital Archive!",
        "slide_id": slide_id,
        "study_id": study_id,
        "effective_slide_number": effective_slide_number,
        "image_url": image_rel_url,
        "tables_impacted": tables_impacted
    }



PROMPT_SCHOLARLY_ENRICHMENT = """You are the Chief Epigraphist and Sanskrit Curator for the Five Metal Masonry (FMM) Digital Iconography Archive, specializing in classical South Indian sacred bronzes (Panchaloha / Pañcaloha), temple architecture, and canonical Shilpa Shastras (Kāśyapa Śilpa Śāstra, Mānasāra, Mayamata, Śrītattvanidhi, Agamas).

TASK:
Review, Cleanse, Enrich, and Format the raw or preliminary OCR text of a sacred iconography study plate into a world-class, scholarly curatorial reading.

CLEANSING RULES:
1. Strip all watermark noise, background margins, repetitive banner artifacts, web URLs, and OCR garbage. Specifically remove artifacts like:
   - "MADHYASUTRA OR BRAHMAS MAULI", "MADHYASUTRA OR RA", "MADHVASUTRA", "PUTASUTRA AHYA SUTRA TRASUTRA TASUTRA SUTRA"
   - "FIVE METAL MASONRY", "FI METAL MASNRY", "FIVE AL MASONRY", "5 MM", "5 M M", "5.M"
   - "www", "ww wwwww", "www fivemetalmasonry com"
   - "USH KE", "USH", "KES BHI AK", "JA JA", "GUBBE", "ASA", "JODID"
2. Fix all OCR misreadings, typos, and broken words (e.g. "fivel" -> "five", "cconch" -> "conch", "tje" -> "the").

ENRICHMENT RULES:
1. Use exact International Alphabet of Sanskrit Transliteration (IAST) diacritics for all Sanskrit, Tamil, and Agamic terminology:
   - Pañcaloha, Madhūcchiṣṭavidhāna, Tālamāna, Sūtra, Makuṭa, Kuṇḍala, Hāra, Yajñopavīta, Skandamālā, Kaṭisūtra, Mekhalā
   - Āyudhas: Aṅkuśa, Pāśa, Śaṅkha, Cakra, Śūla, Paraśu, Gadā, Śrīvatsa, Agni, Ḍamaru
   - Hastas & Mudrās: Abhaya, Varada, Katyavilambita, Lola, Kaṭakamukha, Sūcī, Vismaya, Dhyāna, Gajahasta
   - Postures: Āsīna, Sthānaka, Śayana, Samabhaṅga, Ābhaṅga, Tribhaṅga, Atibhaṅga, Lalitāsana, Padmāsana, Sukhāsana
   - Architecture & Halo: Prabhāvalī / Prabhāmaṇḍala / Tiruvācci, Kīrtimukha, Pīṭha (Bhadrapīṭha, Padmapīṭha)
   - Canonical texts: Kāśyapa Śilpa Śāstra, Mayamata, Mānasāra, Śrītattvanidhi, Agamas
2. Elevate the tone to authoritative, dignified, scholarly English appropriate for museum curators, epigraphists, and art historians.

FORMATTING RULES:
1. Structure into elegant Markdown:
   - An informative heading: `### <Subject / Title>`
   - Polished introductory and explanatory paragraphs.
   - Bulleted or numbered lists for attributes, dimensions, sequence, or table-of-contents items.
   - Canonical source citation at the end: `*Source: <Canon/Authority>*`
2. Output ONLY the cleansed, enriched markdown text. Do not wrap in markdown code blocks (```markdown), do not include chat preamble or meta commentary.
"""


def enrich_and_format_scholarly_text(raw_text: str, study_title: Optional[str] = "", image_url: Optional[str] = "") -> Tuple[str, str]:
    """
    Cleanses watermarks, repetitive banners, and OCR noise; enriches with canonical IAST diacritics;
    and formats into scholarly Markdown paragraphs, lists, and citations.
    Uses Gemini when API key is available, with high-accuracy heuristic fallback.
    """
    if not raw_text or not raw_text.strip():
        return "", "No text provided to enrich."

    # Heuristic pre-clean of obvious watermark junk
    cleaned = re.sub(r"(?i)\b(?:MADHYASUTRA\s+OR\s+[A-Z\s]+|PUTASUTRA(?:\s+[A-Z]+)*)\b", " ", raw_text)
    cleaned = re.sub(r"(?i)\b(?:FIVE\s+METAL\s+MASONRY|FI\s+METAL\s+MASNRY|FIVE\s+AL\s+MASONRY|5\s*M\s*\.?\s*M)\b", " ", cleaned)
    cleaned = re.sub(r"(?i)\b(?:www(?:\s+w+)?|USH\s+KE|KES\s+BHI\s+AK|GUBBE|JODID)\b", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    client = get_genai_client()
    if client:
        try:
            prompt = (
                f"{PROMPT_SCHOLARLY_ENRICHMENT}\n\n"
                f"PLATE TITLE / CONTEXT: {study_title or 'Archival Plate'}\n"
                f"RAW / OCR TEXT:\n{raw_text}\n"
            )
            response = client.models.generate_content(
                model=LLM_MODEL,
                contents=prompt
            )
            resp_text = (response.text or "").strip()
            if resp_text:
                resp_text = re.sub(r"^```(?:markdown)?\s*", "", resp_text, flags=re.IGNORECASE)
                resp_text = re.sub(r"\s*```$", "", resp_text).strip()
                return resp_text, "Cleansed and enriched via Gemini AI scholarly curation."
        except Exception as e:
            print(f"Gemini scholarly enrichment error: {e}")

    # Fallback heuristic cleanser + IAST enricher
    text = clean_ocr_text(cleaned)
    for p, r in OCR_CORRECTION_RULES:
        text = re.sub(p, r, text, flags=re.IGNORECASE)

    # Wrap in clean markdown if plain
    title_line = f"### {study_title}\n\n" if study_title and not text.startswith("#") else ""
    formatted = f"{title_line}{text}"
    return formatted, "Cleaned watermarks and normalized IAST diacritics (rule-based)."


# ============================================================================
# SECTION 14: 4-LAYER STRUCTURED JSON AI PROCESSING ENGINE
# (Faithful Text Extraction -> Visual Analysis -> Contextual Classification ->
#  Evidence-Backed Controlled Taxonomy Candidates)
# ============================================================================
PROMPT_4LAYER_STRUCTURED_OCR = """You are assisting in the processing and indexing of traditional Indian iconographic research material for Indian Iconography Archives (A Digital Research Corpus by Five Metal Masonry).
Your primary objective is accurate search and retrieval of relevant archival content.

Follow these four layers strictly and return ONLY valid JSON (no Markdown fences, no commentary).
GLOBAL SPELLING RULE (IAST STANDARD): Use strict IAST (International Alphabet of Sanskrit Transliteration) diacritics (ā, ī, ū, ṛ, ṝ, ṃ, ḥ, ṅ, ñ, ṭ, ḍ, ṇ, ś, ṣ) consistently for ALL Sanskrit terms across `layer_1_plate_text`, `layer_3_context`, `bibliographic_references`, and `layer_4_suggested_tags.candidate` (e.g., Śiva, Viṣṇu, Gaṇeśa, Sūrya, Aruṇa, Anūru, Apasmāra-puruṣa, Dakṣiṇāmūrti, Naṭarāja, Yajñopavīta, Skandamālā, Tālamāna, Daśatāla, Navatāla, Śilpa Śāstra, Śilparatna, Vīṇā, Cāmara, Makara-kuṇḍala, Nūpura, Aṣṭa-Dikpālaka). Keep standard English words and modern author/dynasty names (e.g. Pallava, Chola, Vijayanagara, C. Sivaramamurti, Prof. S. K. Ramachandra Rao) clean in English. For EVERY Sanskrit tag candidate, ALWAYS populate `aliases` with plain ASCII (diacritic-free) and common English/phonetic spellings (e.g. for "Viṣṇu" -> ["Vishnu", "Visnu"]; for "Vīṇā" -> ["Vina", "Veena"]; for "Cāmara" -> ["Camara", "Chamara", "Fly whisk"]) so users searching in English or non-IAST Sanskrit find the plate seamlessly.

1. Text extraction (layer_1_plate_text) — Extract ONLY the main narrative, explanatory, editorial prose text (or clean alphabetical lexical definitions on Dictionary pages) faithfully from the supplied archival plate. Preserve original terminology, spelling, and paragraphs without paraphrasing or expanding. STRICTLY EXCLUDE all text embedded inside diagrams, illustrations, anatomical callouts, measurement/proportion arrows (e.g. "1 TALA", "SUKHA/TUFT", "MUKHA/FACE", "Torso 3 TALAS"), compass/directional wheel callouts around figures (e.g. Ashta-Dikpalaka directional labels), floating figure letters ("a.", "b.", "1a.", "2b."), series footers, bibliographic reference lines (put those in bibliographic_references), and decorative border/watermark noise (e.g. FIVE METAL MASONRY, 5MM). If the plate is purely a diagram/illustration with no prose paragraphs, return an empty string "" for layer_1_plate_text.
2. Visual analysis (layer_2_visual_elements) — Identify visual elements present in the plate (divinities, mythological characters, postures, hand gestures, attributes, ornaments, attire, headgear, vahana, sculptural elements, iconometric annotations). Do not assign precise iconographic identities where visual evidence is insufficient (e.g. use "Dance Posture" rather than an unverified technical karana).
3. Contextual analysis (layer_3_context) — Adapt your analysis to the actual plate type and study series. For character/divinity/mythics plates, look for dimensions such as character_name, associated_with, type_classification, role, form_features_countenance_posture, ornamentation_attire_attributes, accompanied_by, and legend_narrative. For iconometry (Tala), metallurgy/primer (Panchaloha Primer), dictionary, stylistic timeline, or temple/detail plates, extract the dimensions actually studied on that plate (such as proportional scale/tala-mana, sutra/bhanga geometry, casting technique/material, anatomical anga/upanga parts, dynastic period/style, temple/place, or lexical headwords). Always omit inapplicable fields rather than forcing character fields onto non-character plates, and ALWAYS populate incidental_details (passing/parenthetical mentions NOT studied on this plate—e.g. do NOT list Vishnu for Aruna merely because Garuda is parenthetically called "the vehicle of Visnu") and bibliographic_references (explicit textual sources and authors cited on the plate; never invent references).
4. Taxonomy generation (layer_4_suggested_tags) — Convert the materially studied items from the dimensions above into concise, clean iconographic tags (typically 6–12 per plate). Reuse existing term_id from the master controlled vocabulary wherever possible; propose a clean canonical label (with term_id: null) when a key subject or trait (such as "Surya (Sun-god)", "Half-developed form", "Bereft of lower limbs", "Charioteer") is not yet in the vocabulary. For EVERY candidate tag, provide:
   - term_id (existing ID or null if new canonical term)
   - candidate (concise preferred display name)
   - aliases (list of alternate spellings, Sanskrit/IAST, or English equivalents from the plate, e.g. ["Muyalaka", "Anuru"])
   - category (one of: Character / Subject, Associated Divinity, Type / Classification, Role, Form / Posture / Countenance, Ornamentation / Attire / Attribute, Accompanied By, Legend / Narrative, Iconometry, Sculptural Element)
   - relevance_level ("Primary", "Material", "Supporting", or "Incidental")
   - evidence_type ("Text", "Visual", "Both", or "Inferred")
   - evidence_text (exact supporting phrase from the plate)
   - confidence_score (0.0 to 1.0)
   - recommended_status ("Approved" for well-supported Primary/Material/Supporting, "Suggested" for contextual inference, "Rejected" for incidental/parenthetical mentions)
   STRICT EXCLUSION: Never tag incidental parenthetical mentions (e.g. Vishnu on Aruna), never tag bibliographic authors/books as iconographic tags (keep them in bibliographic_references), and never generate generic tags like Panchaloha or Navatala unless explicitly studied on the plate.
5. Supplementary notes (ai_draft_notes) — Keep any supplementary scholarly interpretation separate from layer_1_plate_text and flagged for author review.

Core principle: Index what is materially studied or discussed, not everything merely depicted or parenthetically mentioned.

Return strict JSON matching this schema:
{
  "layer_1_plate_text": "...",
  "layer_2_visual_elements": [{"category": "...", "label": "...", "confidence": 0.9, "evidence_region": "..."}],
  "layer_3_context": {
    "character_name": "...",
    "associated_with": ["..."],
    "type_classification": ["..."],
    "role": ["..."],
    "form_features_countenance_posture": ["..."],
    "ornamentation_attire_attributes": ["..."],
    "accompanied_by": ["..."],
    "legend_narrative": ["..."],
    "incidental_details": ["..."],
    "bibliographic_references": ["..."]
  },
  "layer_4_suggested_tags": [
    {
      "term_id": "t_... or null",
      "candidate": "...",
      "aliases": ["..."],
      "category": "...",
      "relevance_level": "Primary|Material|Supporting|Incidental",
      "evidence_type": "Text|Visual|Both|Inferred",
      "evidence_text": "...",
      "confidence_score": 0.95,
      "recommended_status": "Approved|Suggested|Rejected"
    }
  ],
  "ai_draft_notes": ""
}
"""


def run_4layer_structured_ocr_analysis(
    raw_ocr: str,
    slide_title: str = "",
    image_bytes: Optional[bytes] = None,
) -> Dict[str, Any]:
    """
    Executes the Section 14 4-layer structured JSON OCR & evidence-backed taxonomy pipeline.
    Uses Gemini Vision JSON mode when GEMINI_API_KEY is available, with a faithful
    deterministic 4-layer fallback against the live master vocabulary in Supabase PostgreSQL.
    """
    from database import get_db
    from editorial_service import extract_faithful_plate_text_and_refs
    from core_search_schema import _MASTER_VOCABULARY, _extract_evidence_excerpt
    from gateway_service import _APPROVED_TAXONOMY_NODES

    faithful_text, refs_str = extract_faithful_plate_text_and_refs(raw_ocr or "", slide_title=slide_title or "")

    # Load live controlled taxonomy vocabulary to constrain AI suggestions
    conn = get_db()
    try:
        vocab_rows = conn.execute("""
            SELECT t.id, t.canonical_name, tt.name AS group_name
            FROM taxonomy_terms t
            JOIN taxonomy_types tt ON tt.id = t.taxonomy_type_id
            WHERE COALESCE(t.is_active, TRUE) = TRUE
            ORDER BY tt.id, t.canonical_name;
        """).fetchall()
    finally:
        conn.close()

    client = get_genai_client()
    if client and (image_bytes or faithful_text):
        try:
            from google.genai import types as gtypes
            vocab_lines = "\n".join(f"- {r[0]}: {r[1]} ({r[2]})" for r in vocab_rows[:120])
            user_prompt = (
                f"{PROMPT_4LAYER_STRUCTURED_OCR}\n\n"
                f"MASTER CONTROLLED VOCABULARY:\n{vocab_lines}\n\n"
                f"PLATE TITLE: {slide_title or 'Archival Plate'}\n"
                f"PRELIMINARY RAW OCR:\n{raw_ocr or ''}\n"
            )
            contents: Any = [user_prompt]
            if image_bytes:
                contents.append(gtypes.Part.from_bytes(data=image_bytes, mime_type="image/jpeg"))
            resp = client.models.generate_content(model=LLM_MODEL, contents=contents)
            raw_json = (resp.text or "").strip()
            raw_json = re.sub(r"^```(?:json)?\s*", "", raw_json, flags=re.IGNORECASE)
            raw_json = re.sub(r"\s*```$", "", raw_json).strip()
            parsed = json.loads(raw_json)
            if isinstance(parsed, dict) and parsed.get("layer_1_plate_text"):
                parsed["engine"] = "gemini_4layer_json"
                return parsed
        except Exception as e:
            print(f"[4-Layer OCR] Gemini structured JSON fallback triggered: {e}")

    # Deterministic 4-layer fallback using exact evidence extraction against controlled vocabulary
    vocab_group_map = {r[0]: (r[1], r[2]) for r in vocab_rows}
    all_matchers: Dict[str, Tuple[List[str], str]] = {}
    for tid, _, _, _, _, _, _, pats in _APPROVED_TAXONOMY_NODES:
        if pats:
            all_matchers[tid] = (pats, "Material")
    for tid, _, _, _, _, _, _, pats, def_lvl in _MASTER_VOCABULARY:
        if pats:
            all_matchers[tid] = (pats, def_lvl)

    strict_explicit = {"t_panchaloha", "t_navatala", "t_talamana", "t_asina"}
    suggested_tags = []
    materially_discussed = []
    supporting_mentions = []

    for tid, (pats, def_lvl) in all_matchers.items():
        if tid not in vocab_group_map:
            continue
        cname, gname = vocab_group_map[tid]
        title_hit = next((p for p in pats if re.search(p, slide_title or "", re.IGNORECASE)), None)
        body_hit = next((p for p in pats if re.search(p, faithful_text or "", re.IGNORECASE)), None)
        ref_hit = next((p for p in pats if re.search(p, refs_str or "", re.IGNORECASE)), None)
        if tid in strict_explicit and not body_hit:
            continue
        if not (title_hit or body_hit or ref_hit):
            continue
        if title_hit:
            lvl = "Primary"
            ev = _extract_evidence_excerpt(slide_title or "", title_hit)
            conf = 0.98
        elif body_hit:
            lvl = "Supporting" if def_lvl == "Supporting" else "Material"
            ev = _extract_evidence_excerpt(faithful_text or "", body_hit)
            conf = 0.92
        else:
            lvl = "Supporting"
            ev = _extract_evidence_excerpt(refs_str or "", ref_hit)
            conf = 0.88
        if lvl in ("Primary", "Material"):
            materially_discussed.append(cname)
        else:
            supporting_mentions.append(cname)
        suggested_tags.append({
            "term_id": tid,
            "candidate": cname,
            "category": gname,
            "relevance_level": lvl,
            "evidence_type": "Text",
            "evidence_text": ev,
            "confidence_score": conf,
            "recommended_status": "Approved",
        })

    return {
        "engine": "deterministic_4layer_json",
        "layer_1_plate_text": faithful_text,
        "layer_2_visual_elements": [],
        "layer_3_context": {
            "primary_subject": slide_title or (materially_discussed[0] if materially_discussed else "Archival Plate"),
            "study_purpose": "Iconographic documentation and scholarly reference.",
            "materially_discussed": materially_discussed[:10],
            "supporting_mentions": supporting_mentions[:12],
            "incidental_details": [],
            "bibliographic_references": [r.strip() for r in (refs_str or "").split(";") if r.strip()],
        },
        "layer_4_suggested_tags": suggested_tags,
        "ai_draft_notes": "",
    }
