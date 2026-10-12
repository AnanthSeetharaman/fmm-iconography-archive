import os
import mimetypes
import uuid
from pathlib import Path
from typing import Optional, Tuple
from dotenv import load_dotenv

load_dotenv()

STORAGE_BACKEND = os.getenv("STORAGE_BACKEND", "local").lower()
GCS_BUCKET_NAME = os.getenv("GCS_BUCKET_NAME", "fmm-sacred-bronzes-archive")

# Supabase Storage options
SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
SUPABASE_BUCKET_NAME = os.getenv("SUPABASE_BUCKET_NAME", "documents")

def upload_image(file_bytes: bytes, filename: str, content_type: Optional[str] = None, folder: str = "plates") -> Tuple[str, Optional[str]]:
    """
    Uploads an image/document file to the configured storage backend (GCS, Supabase Storage, or Local).
    Returns (file_url, error_message).
    """
    ext = Path(filename).suffix or ".jpg"
    unique_name = f"{uuid.uuid4().hex}{ext}"
    if not content_type:
        content_type = mimetypes.guess_type(filename)[0] or "image/jpeg"

    # 1. GCS Backend
    if STORAGE_BACKEND == "gcs":
        try:
            from google.cloud import storage
            client = storage.Client()
            bucket = client.bucket(GCS_BUCKET_NAME)
            blob = bucket.blob(f"{folder}/{unique_name}")
            blob.upload_from_string(file_bytes, content_type=content_type)
            # Public standard URL format
            url = f"https://storage.googleapis.com/{GCS_BUCKET_NAME}/{folder}/{unique_name}"
            return url, None
        except Exception as e:
            # Fallback to local if GCS upload credentials are not set on local dev
            print(f"[Storage Warning] GCS upload failed: {e}. Falling back to local storage.")

    # 2. Supabase Storage Backend (Built-in 1GB Free CDN storage)
    if STORAGE_BACKEND == "supabase":
        try:
            from supabase import create_client
            supabase = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
            res = supabase.storage.from_(SUPABASE_BUCKET_NAME).upload(
                path=f"{folder}/{unique_name}",
                file=file_bytes,
                file_options={"content-type": content_type}
            )
            # Public Supabase URL
            url = f"{SUPABASE_URL}/storage/v1/object/public/{SUPABASE_BUCKET_NAME}/{folder}/{unique_name}"
            return url, None
        except Exception as e:
            print(f"[Storage Warning] Supabase upload failed: {e}. Falling back to local storage.")

    # 3. Local Storage Backend (Default fallback)
    from config import IMAGES_STORAGE_DIR, BACKEND_DIR
    if folder == "student_proofs":
        proofs_dir = BACKEND_DIR / "storage" / "student_proofs"
        proofs_dir.mkdir(parents=True, exist_ok=True)
        local_path = proofs_dir / unique_name
        with open(local_path, "wb") as f:
            f.write(file_bytes)
        return f"/storage/student_proofs/{unique_name}", None

    local_path = IMAGES_STORAGE_DIR / unique_name
    with open(local_path, "wb") as f:
        f.write(file_bytes)
    return f"/storage/images/{unique_name}", None
