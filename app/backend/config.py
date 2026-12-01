import os
from pathlib import Path

# Load app/.env (untracked) into the environment for local development.
_env_file = Path(__file__).resolve().parent.parent / ".env"
if _env_file.exists():
    for _line in _env_file.read_text().splitlines():
        _line = _line.strip()
        if _line and not _line.startswith("#") and "=" in _line:
            _k, _v = _line.split("=", 1)
            os.environ.setdefault(_k.strip(), _v.strip().strip('"').strip("'"))

# Base Paths
BACKEND_DIR = Path(__file__).resolve().parent
APP_DIR = BACKEND_DIR.parent
DATA_DIR = BACKEND_DIR / "data"
STORAGE_DIR = BACKEND_DIR / "storage"
IMAGES_STORAGE_DIR = STORAGE_DIR / "images"
FRONTEND_DIR = APP_DIR / "frontend"

# Ensure directories exist
DATA_DIR.mkdir(parents=True, exist_ok=True)
IMAGES_STORAGE_DIR.mkdir(parents=True, exist_ok=True)

# DuckDB Database file path
DB_FILE = str(DATA_DIR / "fmm_archive.duckdb")

# Host / Port (Dynamic for Google Cloud Run / App Engine)
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", 8000))

# Google OAuth 2.0 Configuration
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "893504416277-m9fr2cmanrj6qh56v3latu38meedmoq4.apps.googleusercontent.com")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "")

# Session signing key. MUST be set in production (same value on every instance).
JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "")
if not JWT_SECRET_KEY:
    import secrets as _secrets
    JWT_SECRET_KEY = _secrets.token_urlsafe(48)
    print("[config] WARNING: JWT_SECRET_KEY not set; using a random key. "
          "Sessions will reset on restart and will not work across instances.")

# One-click demo/admin login. Must stay OFF in production.
ALLOW_DEMO_LOGIN = os.environ.get("ALLOW_DEMO_LOGIN", "false").strip().lower() in ("1", "true", "yes")
SESSION_COOKIE_NAME = "fmm_auth_token"

# Razorpay Configuration
RAZORPAY_KEY_ID = os.environ.get("RAZORPAY_KEY_ID", "")
RAZORPAY_KEY_SECRET = os.environ.get("RAZORPAY_KEY_SECRET", "")
RAZORPAY_WEBHOOK_SECRET = os.environ.get("RAZORPAY_WEBHOOK_SECRET", "")

# LLM & Vision Model Configuration
LLM_MODEL = os.environ.get("LLM_MODEL", "gemini-3.8-flash")
LLM_LODEL = LLM_MODEL  # Compatibility alias
LLM_FALLBACK_MODELS = [
    m for m in dict.fromkeys([LLM_MODEL, "gemini-3.8-flash", "gemini-3.5-flash", "gemini-3-flash-preview"]) if m
]

PROMPT_OCR = (
    "You are an expert epigraphist and Shilpa Shastra scholar specializing in South Indian bronze iconography. "
    "Transcribe all text from this iconography plate with 100% precision and scholarly fidelity. "
    "Preserve Sanskrit IAST transliteration diacritics (such as Gaṇeśa, Āsīna, Mūṣika, Triśuṇḍa, Lalitāsana, etc.). "
    "Extract study titles, numbered classification points, mudras, attributes, and regional notes exactly as they appear. "
    "Output only the transcribed text without conversational preamble or commentary."
)

PROMPT_ICONOGRAPHY_VALIDATION = (
    "You are a strict domain verifier and epigraphist for Indian Iconography Archives — A Digital Research Corpus by Five Metal Masonry. "
    "Analyze the provided image and determine whether it belongs to the domain of South Asian sacred iconography, "
    "Shilpa Shastra, Hindu/Buddhist/Jain sculptures, sacred bronzes (Panchaloha), temple art, stone reliefs, "
    "iconographic diagrams, mudras, asanas, temple architecture, manuscript illustrations, or epigraphic study plates. "
    "If the image is completely unrelated—such as a personal portrait/selfie, everyday personal photo, modern clothing/fashion, "
    "domestic animal, modern vehicle, food, commercial receipt, computer screenshot, cartoon, or general unrelated photograph—it must be strictly rejected.\n\n"
    "Respond ONLY with a valid JSON object in this exact format:\n"
    "{\n"
    '  "is_valid": true,\n'
    '  "reason": "Clear scholarly explanation of why the image is accepted as sacred iconography/Shilpa Shastra or why it is rejected as unrelated content."\n'
    "}"
)
PROMPT_VALIDATION = PROMPT_ICONOGRAPHY_VALIDATION

