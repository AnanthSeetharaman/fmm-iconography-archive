import secrets
import json
import time
import os
import sys
import uuid
import shutil
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple

from fastapi import FastAPI, UploadFile, File, Form, Query, HTTPException, Request, Body
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from html import escape as html_escape
from fastapi.responses import JSONResponse, FileResponse, RedirectResponse, Response, StreamingResponse, HTMLResponse
from pydantic import BaseModel

from config import ALLOW_DEMO_LOGIN, IMAGES_STORAGE_DIR, FRONTEND_DIR, HOST, PORT, GOOGLE_CLIENT_ID, SESSION_COOKIE_NAME, APP_DIR, LLM_MODEL
from database import init_duckdb_schema, get_db, get_param
from search_service import scholar_search, get_autocomplete
from ocr_service import (
    perform_ocr,
    clean_ocr_text,
    extract_candidate_proposals,
    extract_plate_structured_metadata,
    commit_curator_approval,
    validate_iconography_image,
    get_ocr_context,
    create_new_study,
    create_new_series,
    enrich_and_format_scholarly_text,
)
from ocr_grouping_service import infer_study_groupings
from auth_service import (
    verify_google_id_token,
    create_session_token,
    verify_session_token,
    upsert_user,
    get_current_user_from_request
)
from razorpay_service import create_subscription_order, verify_payment_signature
from email_service import (
    APP_BASE_URL,
    email_enabled,
    send_magic_link,
    send_otp_code,
    send_welcome,
    send_student_application_received,
    send_student_decision,
    send_student_payment_reminder,
    send_student_dormant_notice,
    send_student_activated_notice,
    send_payment_receipt,
    send_admin_registration_alert,
    send_trial_reminder,
)
from pdf_service import generate_study_pdf, generate_image_only_pdf, get_or_create_series_pdf, get_or_create_plate_file
import billing_service as _billing_service
from billing_routes import router as _billing_admin_router
import subscription_service as _subscription_service
from subscription_routes import router as _subscription_router
from editorial_service import (
    ensure_editorial_columns,
    backfill_editorial_fields,
    parse_tags_json,
    extract_faithful_plate_text_and_refs,
    derive_material_iconographic_tags,
)
from gateway_service import (
    ensure_gateway_tables_and_seed,
    invalidate_gateway_tiles_cache,
    list_gateway_tiles,
)
from core_search_schema import (
    ensure_core_search_schema,
    reindex_plate_search_document,
)
from core_search_engine import core_hybrid_search

# Initialize FastAPI App
app = FastAPI(
    title="Five Metal Masonry (FMM) Iconography Archive API",
    description="Professional Scholar Archive with DuckDB, OCR Ingestion, Re-Ranking, Google OAuth, and DRM Protection",
    version="1.4.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# Enable HTTP GZip compression for responses > 1000 bytes (75-85% payload reduction)
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Security Headers Middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    # Prevent XSS
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    # Permissions Policy (restrict camera, mic, geolocation)
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    # Cache-Control headers for static assets and HTML
    p = request.url.path
    if any(p.endswith(ext) for ext in [".js", ".css", ".svg", ".png", ".jpg", ".avif", ".ico", ".woff", ".woff2"]):
        response.headers["Cache-Control"] = "public, max-age=86400, stale-while-revalidate=604800"
    elif p in ("/", "/index.html"):
        response.headers["Cache-Control"] = "no-cache, must-revalidate" 
    # CSP: Allow same-origin, Google fonts/CDN, Google Identity Services, and Razorpay
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://accounts.google.com https://cdnjs.cloudflare.com https://checkout.razorpay.com https://*.razorpay.com https://cdn.razorpay.com; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://accounts.google.com; "
        "font-src 'self' https://fonts.gstatic.com; "
        "img-src 'self' data: https://images.unsplash.com https://*.googleusercontent.com https://*.razorpay.com https://storage.googleapis.com blob:; "
        "connect-src 'self' https://accounts.google.com https://api.razorpay.com https://lumberjack.razorpay.com https://*.razorpay.com https://storage.googleapis.com; "
        "frame-src 'self' blob: https://accounts.google.com https://api.razorpay.com https://checkout.razorpay.com https://*.razorpay.com; "
        "object-src 'none'; "
        "base-uri 'self';"
    )
    return response

# Initialize DuckDB Schema on startup
@app.on_event("startup")
def on_startup():
    init_duckdb_schema()


def check_active_subscription(user_id):
    """Check if a user has an active paid or trial subscription."""
    if not user_id:
        return False
    try:
        conn = get_db()
        result = conn.execute(
            """SELECT COUNT(*) FROM user_subscriptions 
               WHERE user_id = ? 
                 AND status = 'active' 
                 AND tier IN ('trial_member', 'trial', 'student', 'scholar', 'scholar_pro', 'member', 'patron')
                 AND (next_billing_date IS NULL OR next_billing_date >= CURRENT_TIMESTAMP)""",
            (str(user_id),)
        ).fetchone()
        conn.close()
        return bool(result and result[0] > 0)
    except Exception:
        return False

def ensure_trial_subscription(user_id: str, email: str = "") -> dict:
    """Provisions a free-trial membership for users signing in via Google SSO or trial flow.

    Trial length is driven by the `trial_duration_days` param_config value (default 30).
    """
    conn = get_db()
    try:
        existing = conn.execute(
            "SELECT id, tier, status, next_billing_date FROM user_subscriptions WHERE user_id = ?",
            (str(user_id),)
        ).fetchone()
        if existing:
            return {
                "id": existing[0],
                "tier": existing[1],
                "status": existing[2],
                "expires_at": str(existing[3]) if existing[3] else None
            }

        # Configurable trial duration (validated int -> safe to inline in INTERVAL)
        try:
            trial_days = int(float(get_param(conn, "trial_duration_days", "7") or 7))
        except Exception:
            trial_days = 7
        if trial_days <= 0:
            trial_days = 7

        from datetime import datetime, timedelta, timezone
        expires_at = datetime.now(timezone.utc) + timedelta(days=trial_days)
        sub_id = f"sub_trial_{uuid.uuid4().hex[:8]}"
        conn.execute("""
            INSERT INTO user_subscriptions (id, user_id, tier, status, billing_cycle, amount_inr, payment_due_amount, next_billing_date, payment_method)
            VALUES (?, ?, 'trial_member', 'active', 'trial', 0.0, 0.0, ?, 'google_sso');
        """, (sub_id, str(user_id), expires_at))
        conn.commit()
        if email:
            send_welcome(email, email.split("@")[0].replace(".", " ").title(), trial_days)
        return {
            "id": sub_id,
            "tier": "trial_member",
            "status": "active",
            "is_new_trial": True
        }
    except Exception as e:
        print(f"Error provisioning trial subscription: {e}")
        return {}
    finally:
        conn.close()

# Mount Static Storage (Slide Images)
app.mount("/storage/images", StaticFiles(directory=str(IMAGES_STORAGE_DIR)), name="storage_images")

# Student Proofs Storage Directory
STUDENT_PROOFS_DIR = APP_DIR / "backend" / "storage" / "student_proofs"
STUDENT_PROOFS_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/storage/student_proofs", StaticFiles(directory=str(STUDENT_PROOFS_DIR)), name="student_proofs")

# Mount Archival Raw Images Directory if present
IMAGES_ARCHIVE_DIR = APP_DIR.parent / "Images-archieve"
if IMAGES_ARCHIVE_DIR.exists():
    app.mount("/Images-archieve", StaticFiles(directory=str(IMAGES_ARCHIVE_DIR)), name="images_archieve")
    app.mount("/Images-archive", StaticFiles(directory=str(IMAGES_ARCHIVE_DIR)), name="images_archive")


# ----------------------------------------------------------------------------
# 0. AUTHENTICATION & GOOGLE OAUTH 2.0 ENDPOINTS
# ----------------------------------------------------------------------------

class GoogleAuthPayload(BaseModel):
    id_token: str

class DemoAuthPayload(BaseModel):
    role: str = "scholar"
    name: Optional[str] = None
    email: Optional[str] = None

@app.get("/api/health")
def api_health():
    """Health check endpoint for Google Cloud Run container liveness probe."""
    return {"status": "healthy", "service": "fmm-iconography-archive", "engine": "duckdb"}

# ----------------------------------------------------------------------------
# CONFIG API: Externalized Application Configuration
# ----------------------------------------------------------------------------

_config_cache = {}
_config_cache_time = 0

@app.get("/api/config")
def api_get_config(group: Optional[str] = Query(None)):
    """Returns public (non-sensitive) configuration parameters. Optionally filter by param_group."""
    global _config_cache, _config_cache_time
    now = time.time()
    cache_key = group or "__all__"
    if cache_key in _config_cache and (now - _config_cache_time < 120):
        return _config_cache[cache_key]

    conn = get_db()
    if group:
        rows = conn.execute(
            "SELECT param_group, param_key, param_value, value_type, description FROM param_config WHERE param_group = ? AND is_sensitive = FALSE ORDER BY param_group, param_key",
            (group,)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT param_group, param_key, param_value, value_type, description FROM param_config WHERE is_sensitive = FALSE ORDER BY param_group, param_key"
        ).fetchall()
    conn.close()

    result = {}
    for r in rows:
        grp, key, val, vtype, desc = r
        if grp not in result:
            result[grp] = {}
        # Cast value based on type
        if vtype == "number":
            try: val = float(val) if "." in val else int(val)
            except: pass
        elif vtype == "boolean":
            val = val.lower() in ("true", "1", "yes")
        result[grp][key] = {"value": val, "type": vtype, "description": desc}

    if "enable_demo_login" in result.get("features", {}):
        result["features"]["enable_demo_login"]["value"] = ALLOW_DEMO_LOGIN

    res_obj = {"config": result}
    _config_cache[cache_key] = res_obj
    _config_cache_time = now
    return res_obj

@app.get("/api/config/all")
def api_get_all_config(request: Request):
    """Returns ALL configuration (including sensitive). Requires admin role."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required to view all configuration")

    conn = get_db()
    rows = conn.execute(
        "SELECT id, param_group, param_key, param_value, value_type, description, is_sensitive, created_by, updated_by, created_at, updated_at FROM param_config ORDER BY param_group, param_key"
    ).fetchall()
    conn.close()

    return {"configs": [
        {
            "id": r[0], "param_group": r[1], "param_key": r[2],
            "param_value": r[3] if not r[6] else "***REDACTED***",
            "value_type": r[4], "description": r[5], "is_sensitive": r[6],
            "created_by": r[7], "updated_by": r[8],
            "created_at": str(r[9]) if r[9] else None,
            "updated_at": str(r[10]) if r[10] else None
        } for r in rows
    ]}

class ConfigUpdatePayload(BaseModel):
    param_value: str

@app.put("/api/config/{config_id}")
def api_update_config(config_id: str, payload: ConfigUpdatePayload, request: Request):
    """Updates a configuration parameter. Requires admin role."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required to update configuration")

    conn = get_db()
    existing = conn.execute("SELECT id FROM param_config WHERE id = ?", (config_id,)).fetchone()
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail="Configuration parameter not found")

    conn.execute(
        "UPDATE param_config SET param_value = ?, updated_by = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (payload.param_value, user.get("email", "admin"), config_id)
    )
    conn.commit()
    conn.close()
    _COLLECTIONS_CACHE.clear()
    return {"status": "success", "message": f"Configuration {config_id} updated"}

class ConfigCreatePayload(BaseModel):
    param_group: str
    param_key: str
    param_value: str
    value_type: str = "string"
    description: str = ""
    is_sensitive: bool = False

@app.post("/api/config")
def api_create_config(payload: ConfigCreatePayload, request: Request):
    """Creates a new configuration parameter. Requires admin role."""
    import uuid
    user = get_current_user_from_request(request)
    if not user or user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    conn = get_db()
    # Check for duplicates
    dup = conn.execute(
        "SELECT id FROM param_config WHERE param_group = ? AND param_key = ?",
        (payload.param_group, payload.param_key)
    ).fetchone()
    if dup:
        conn.close()
        raise HTTPException(status_code=409, detail=f"Config '{payload.param_group}.{payload.param_key}' already exists")

    config_id = str(uuid.uuid4())[:8]
    conn.execute(
        "INSERT INTO param_config (id, param_group, param_key, param_value, value_type, description, is_sensitive, created_by, updated_by) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (config_id, payload.param_group, payload.param_key, payload.param_value, payload.value_type, payload.description, payload.is_sensitive, user.get("email", "admin"), user.get("email", "admin"))
    )
    conn.commit()
    conn.close()
    return {"status": "success", "id": config_id}

@app.delete("/api/config/{config_id}")
def api_delete_config(config_id: str, request: Request):
    """Deletes a configuration parameter. Requires admin role."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    conn = get_db()
    conn.execute("DELETE FROM param_config WHERE id = ?", (config_id,))
    conn.commit()
    conn.close()
    return {"status": "success", "message": f"Configuration {config_id} deleted"}

@app.get("/api/auth/config")
def api_auth_config():
    """Returns public authentication configuration for frontend initialization."""
    client_id = GOOGLE_CLIENT_ID
    trial_days = 7
    try:
        conn = get_db()
        row = conn.execute("SELECT param_value FROM param_config WHERE param_group = 'gcp' AND param_key = 'google_client_id'").fetchone()
        if row and row[0] and row[0].strip():
            client_id = row[0].strip()
        td_row = conn.execute("SELECT param_value FROM param_config WHERE param_group = 'pricing' AND param_key = 'trial_duration_days'").fetchone()
        if td_row and td_row[0]:
            trial_days = int(float(td_row[0]))
        conn.close()
    except Exception:
        pass
    return {
        "google_client_id": client_id,
        "auth_enabled": True,
        "trial_enabled": True,
        "trial_duration_days": trial_days
    }

@app.post("/api/auth/google")
def api_auth_google(payload: GoogleAuthPayload):
    """
    Verifies Google ID Token and logs the user in with 30-Day Scholar Pro Trial membership.
    """
    try:
        user_info = verify_google_id_token(payload.id_token)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    user = upsert_user(
        email=user_info["email"],
        full_name=user_info["name"],
        avatar_url=user_info["picture"],
        google_sub=user_info["google_sub"]
    )
    
    # Automatically provision 30-day Scholar Pro trial membership for Google SSO members
    trial_info = ensure_trial_subscription(user["id"], user["email"])
    
    is_admin = user.get("role") == "admin"
    is_curator = user.get("role") == "curator"
    has_sub = is_admin or is_curator or check_active_subscription(user["id"])
    
    user["has_active_sub"] = has_sub
    user["subscription_tier"] = "admin" if is_admin else ("curator" if is_curator else "trial_member")
    user["tier_name"] = "Super Administrator" if is_admin else ("Admin Curator" if is_curator else "Scholar Pro (7-Day Free Trial)")
    
    token = create_session_token(user)
    response = JSONResponse({
        "status": "success",
        "user": user,
        "token": token,
        "trial_info": trial_info
    })
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        max_age=7 * 24 * 3600
    )
    return response


# ----------------------------------------------------------------------------
# PASSWORDLESS MAGIC LINK AUTHENTICATION (Zero Passwords Captured/Stored)
# ----------------------------------------------------------------------------
class MagicLinkRequest(BaseModel):
    email: str
    name: Optional[str] = None

class MagicLinkVerifyPayload(BaseModel):
    token: str


def _ensure_magic_link_table(conn) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS magic_link_tokens (
            token VARCHAR PRIMARY KEY,
            email VARCHAR NOT NULL,
            name VARCHAR NOT NULL,
            expires_at BIGINT NOT NULL
        );
    """)


def _save_magic_link_token(token: str, email: str, name: str, expires_at: int) -> None:
    conn = get_db()
    try:
        _ensure_magic_link_table(conn)
        conn.execute("DELETE FROM magic_link_tokens WHERE expires_at < ?;", (int(time.time()),))
        conn.execute(
            "INSERT INTO magic_link_tokens (token, email, name, expires_at) VALUES (?, ?, ?, ?);",
            (token, email, name, int(expires_at)),
        )
        conn.commit()
    finally:
        conn.close()


def _delete_magic_link_token(token: str) -> None:
    conn = get_db()
    try:
        _ensure_magic_link_table(conn)
        conn.execute("DELETE FROM magic_link_tokens WHERE token = ?;", (token,))
        conn.commit()
    finally:
        conn.close()


def _peek_magic_link_token(token: str) -> Optional[Dict[str, Any]]:
    if not token:
        return None
    conn = get_db()
    try:
        _ensure_magic_link_table(conn)
        row = conn.execute(
            "SELECT email, name, expires_at FROM magic_link_tokens WHERE token = ?;",
            (token,),
        ).fetchone()
        conn.commit()
        if not row or int(row[2]) < int(time.time()):
            return None
        return {"email": row[0], "name": row[1], "expires_at": int(row[2])}
    finally:
        conn.close()


def _consume_magic_link_token(token: str) -> Optional[Dict[str, Any]]:
    if not token:
        return None
    conn = get_db()
    try:
        _ensure_magic_link_table(conn)
        row = conn.execute(
            "SELECT email, name, expires_at FROM magic_link_tokens WHERE token = ?;",
            (token,),
        ).fetchone()
        conn.execute(
            "DELETE FROM magic_link_tokens WHERE token = ? OR expires_at < ?;",
            (token, int(time.time())),
        )
        conn.commit()
        if not row or int(row[2]) < int(time.time()):
            return None
        return {"email": row[0], "name": row[1], "expires_at": int(row[2])}
    finally:
        conn.close()


def _expired_magic_link_html() -> HTMLResponse:
    html = (
        "<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<title>Sign-in link expired — Indian Iconography Archives</title></head>"
        "<body style='margin:0;background:#f6f1e7;font-family:Georgia,serif;color:#1f1c18;display:flex;min-height:100vh;align-items:center;justify-content:center;padding:24px'>"
        "<div style='max-width:460px;background:#fffdf8;border:1px solid #dfd5c2;padding:32px;text-align:center'>"
        "<div style='font-size:11px;letter-spacing:0.18em;text-transform:uppercase;color:#8a6d2f;font-weight:700;margin-bottom:2px'>Indian Iconography Archives</div>"
        "<div style='font-size:11.5px;color:#6b645c;margin-bottom:12px'>A Digital Research Corpus by Five Metal Masonry</div>"
        "<h1 style='font-size:22px;font-weight:normal;margin:0 0 12px'>Sign-in link expired or already used</h1>"
        "<p style='font-size:15px;line-height:1.6;color:#4a4339;margin:0 0 22px'>For security, each sign-in link works once and expires after 15 minutes. Please request a fresh verification code on the Archives website.</p>"
        "<a href='/#search' style='display:inline-block;padding:12px 24px;background:#8a6d2f;color:#fffdf8;text-decoration:none;font-size:14px;border-radius:3px'>Return to the Archives</a>"
        "</div></body></html>"
    )
    return HTMLResponse(content=html, status_code=400)


@app.post("/api/auth/magic-link/request")
def api_request_magic_link(payload: MagicLinkRequest, request: Request):
    """
    Generates a secure, passwordless magic link token persisted in the database
    so it survives Cloud Run scale-to-zero and multi-instance routing.
    """
    _check_rate_limit(request, "auth_magic_link", max_requests=12, window_seconds=600)
    email = payload.email.strip().lower()
    if not email or "@" not in email:
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")

    token = secrets.token_urlsafe(32)
    name = payload.name or email.split("@")[0].replace(".", " ").title()
    _save_magic_link_token(token, email, name, int(time.time()) + 900)  # 15 minutes

    if email_enabled():
        # Never return the token to the caller: only the mailbox owner can sign in.
        sent = send_magic_link(email, name, token)
        if not sent:
            _delete_magic_link_token(token)
            raise HTTPException(status_code=502, detail="We could not send the sign-in email. Please try again shortly.")
        return {
            "status": "success",
            "message": f"A sign-in link has been emailed to {email}. It is valid for 15 minutes.",
            "email": email,
            "email_sent": True
        }

    # Local development fallback (SMTP not configured): return the token directly.
    return {
        "status": "success",
        "message": f"Secure sign-in link generated for {email}.",
        "email": email,
        "email_sent": False,
        "token": token,
        "verify_url": f"/api/auth/magic-link/verify?token={token}"
    }


@app.get("/api/auth/magic-link/verify")
def api_verify_magic_link_get(token: str):
    """
    Validates token without consuming it on GET and renders a human confirmation button.
    No auto-submit script is used so headless email security scanners (Google Workspace /
    Apple Mail / Microsoft Safe Links) cannot consume the one-time token before the user clicks.
    """
    data = _peek_magic_link_token(token)
    if not data:
        return _expired_magic_link_html()

    safe_tok = html_escape(token, quote=True)
    safe_email = html_escape(data.get("email", ""))
    html = (
        "<!doctype html><html><head><meta charset='utf-8'><meta name='robots' content='noindex'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<title>Confirm Sign-In — Indian Iconography Archives</title></head>"
        "<body style='margin:0;background:#f6f1e7;font-family:Georgia,serif;color:#1f1c18;display:flex;min-height:100vh;align-items:center;justify-content:center;padding:24px'>"
        "<form method='POST' action='/api/auth/magic-link/complete' style='max-width:440px;width:100%;background:#fffdf8;border:1px solid #dfd5c2;padding:32px;text-align:center;box-sizing:border-box'>"
        "<input type='hidden' name='token' value='" + safe_tok + "'>"
        "<div style='font-size:11px;letter-spacing:0.18em;text-transform:uppercase;color:#8a6d2f;font-weight:700;margin-bottom:2px'>Indian Iconography Archives</div>"
        "<div style='font-size:11.5px;color:#6b645c;margin-bottom:12px'>A Digital Research Corpus by Five Metal Masonry</div>"
        "<h1 style='font-size:22px;font-weight:normal;margin:0 0 10px'>Confirm your sign-in</h1>"
        "<p style='font-size:14.5px;line-height:1.55;color:#4a4339;margin:0 0 22px'>Tap below to enter the Archives as <strong>" + safe_email + "</strong>.</p>"
        "<button type='submit' style='width:100%;padding:13px 24px;background:#8a6d2f;color:#fffdf8;border:0;font-family:Georgia,serif;font-size:15px;border-radius:4px;cursor:pointer'>Confirm &amp; Enter the Archives</button>"
        "</form></body></html>"
    )
    return HTMLResponse(content=html, status_code=200)


@app.post("/api/auth/magic-link/complete")
def api_verify_magic_link_complete(token: str = Form(...)):
    """Consumes magic link token via POST, sets session cookie, and redirects to the archive."""
    data = _consume_magic_link_token(token)
    if not data:
        return _expired_magic_link_html()

    email = data["email"]
    name = data["name"]
    is_admin = email.lower() in {"contact@fivemetalmasonry.com", "ananth.seetharaman@gmail.com"}
    role = "admin" if is_admin else ("curator" if "curator" in email else "scholar")

    user = upsert_user(email=email, full_name=name, role=role)
    ensure_trial_subscription(user["id"], email)

    session_token = create_session_token(user)
    response = RedirectResponse(url="/#search", status_code=303)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=session_token,
        httponly=True,
        samesite="lax",
        max_age=7 * 24 * 3600
    )
    return response


@app.post("/api/auth/magic-link/verify")
def api_verify_magic_link_post(payload: MagicLinkVerifyPayload):
    """Verifies magic link token via JSON POST and establishes authenticated session with 30-Day Trial."""
    data = _consume_magic_link_token(payload.token)
    if not data:
        raise HTTPException(status_code=400, detail="Sign-in link is invalid or has expired.")

    email = data["email"]
    name = data["name"]
    is_admin = email.lower() in {"contact@fivemetalmasonry.com", "ananth.seetharaman@gmail.com"}
    role = "admin" if is_admin else ("curator" if "curator" in email else "scholar")

    user = upsert_user(email=email, full_name=name, role=role)
    trial_info = ensure_trial_subscription(user["id"], email)

    has_sub = is_admin or role == "curator" or check_active_subscription(user["id"])
    user["has_active_sub"] = has_sub
    user["subscription_tier"] = "admin" if is_admin else ("curator" if role == "curator" else "trial_member")
    user["tier_name"] = "Super Administrator" if is_admin else ("Admin Curator" if role == "curator" else "Scholar Pro (7-Day Free Trial)")

    session_token = create_session_token(user)
    response = JSONResponse({
        "status": "success",
        "user": user,
        "token": session_token,
        "trial_info": trial_info
    })
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=session_token,
        httponly=True,
        samesite="lax",
        max_age=7 * 24 * 3600
    )
    return response


# ----------------------------------------------------------------------------
# UNIFIED ARCHIVES REGISTRATION (Student & Scholar Access)
# ----------------------------------------------------------------------------
MAX_ID_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB
ALLOWED_ID_EXTENSIONS = {".jpg", ".jpeg", ".png", ".pdf"}
ALLOWED_ID_MIMES = {"image/jpeg", "image/jpg", "image/png", "application/pdf"}


def _ensure_registration_tables(conn) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS archive_registrations (
            id VARCHAR PRIMARY KEY,
            user_id VARCHAR NOT NULL,
            access_type VARCHAR NOT NULL,
            first_name VARCHAR NOT NULL,
            last_name VARCHAR NOT NULL,
            email VARCHAR NOT NULL,
            contact_number VARCHAR NOT NULL,
            whatsapp_opt_in BOOLEAN DEFAULT FALSE,
            email_updates_opt_in BOOLEAN DEFAULT FALSE,
            institution_name VARCHAR,
            id_valid_until VARCHAR,
            id_proof_file_id VARCHAR,
            id_proof_url VARCHAR,
            id_proof_filename VARCHAR,
            id_proof_mime VARCHAR,
            id_proof_size_bytes BIGINT,
            id_card_hash VARCHAR,
            status VARCHAR DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS registration_id_files (
            id VARCHAR PRIMARY KEY,
            registration_id VARCHAR NOT NULL,
            filename VARCHAR NOT NULL,
            content_type VARCHAR NOT NULL,
            size_bytes BIGINT NOT NULL,
            content_base64 TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    try:
        conn.execute("ALTER TABLE archive_registrations ADD COLUMN IF NOT EXISTS email_updates_opt_in BOOLEAN DEFAULT FALSE;")
    except Exception:
        pass
    try:
        conn.execute("ALTER TABLE archive_registrations ADD COLUMN IF NOT EXISTS country_of_residence VARCHAR DEFAULT 'IN';")
    except Exception:
        pass
    try:
        conn.execute("ALTER TABLE archive_registrations ADD COLUMN IF NOT EXISTS ip_country VARCHAR;")
    except Exception:
        pass
    _ensure_policy_acceptances_table(conn)
    _ensure_user_profiles_table(conn)
    _ensure_otp_challenges_table(conn)


OTP_EXPIRY_SECONDS = 600      # 10 minutes
OTP_RESEND_COOLDOWN = 60      # 60 seconds
OTP_MAX_ATTEMPTS = 5          # 5 failed attempts per challenge
SESSION_MAX_AGE_SECONDS = 30 * 24 * 3600  # 30-day persistent login


def _mask_email(email: str) -> str:
    parts = (email or "").split("@")
    if len(parts) != 2:
        return email
    local, domain = parts[0], parts[1]
    if len(local) <= 2:
        masked_local = local[0] + "***" if local else "***"
    else:
        masked_local = local[0] + "***" + local[-1]
    return f"{masked_local}@{domain}"


def _hash_otp_code(email: str, code: str) -> str:
    """Hashes a 6-digit OTP using HMAC-SHA256 with server secret; never stores plaintext OTPs."""
    import hashlib
    import hmac
    pepper = os.environ.get("SESSION_SECRET", "fmm-archive-otp-secret-key")
    msg = f"{email.strip().lower()}:{code.strip()}".encode("utf-8")
    return hmac.new(pepper.encode("utf-8"), msg, hashlib.sha256).hexdigest()


def _ensure_otp_challenges_table(conn) -> None:
    """Creates hashed one-time 6-digit OTP challenge table (PostgreSQL & DuckDB safe)."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS auth_otp_challenges (
            email VARCHAR PRIMARY KEY,
            purpose VARCHAR NOT NULL,
            code_hash VARCHAR NOT NULL,
            expires_at BIGINT NOT NULL,
            attempts INTEGER DEFAULT 0,
            last_sent_at BIGINT NOT NULL,
            pending_meta_json TEXT
        );
    """)


def _upsert_otp_challenge(conn, email: str, purpose: str, code: str, pending_meta: Optional[dict] = None) -> None:
    _ensure_otp_challenges_table(conn)
    clean_email = email.strip().lower()
    now_ts = int(time.time())
    exp_ts = now_ts + OTP_EXPIRY_SECONDS
    code_hash = _hash_otp_code(clean_email, code)
    meta_str = json.dumps(pending_meta) if pending_meta is not None else None
    existing = conn.execute(
        "SELECT email FROM auth_otp_challenges WHERE email = ? LIMIT 1;",
        (clean_email,),
    ).fetchone()
    if existing:
        conn.execute(
            """
            UPDATE auth_otp_challenges
            SET purpose = ?, code_hash = ?, expires_at = ?, attempts = 0, last_sent_at = ?, pending_meta_json = ?
            WHERE email = ?;
            """,
            (purpose, code_hash, exp_ts, now_ts, meta_str, clean_email),
        )
    else:
        conn.execute(
            """
            INSERT INTO auth_otp_challenges (email, purpose, code_hash, expires_at, attempts, last_sent_at, pending_meta_json)
            VALUES (?, ?, ?, ?, 0, ?, ?);
            """,
            (clean_email, purpose, code_hash, exp_ts, now_ts, meta_str),
        )


ISO_COUNTRY_RE = re.compile(r"^[A-Z]{2}$")


def _normalize_country_iso(val: Optional[str], default: str = "IN") -> str:
    raw = (val or "").strip()
    if not raw:
        return default
    up = raw.upper()
    if ISO_COUNTRY_RE.match(up):
        return up
    name_map = {
        "INDIA": "IN",
        "UNITED STATES": "US",
        "USA": "US",
        "UNITED KINGDOM": "GB",
        "UK": "GB",
        "SINGAPORE": "SG",
        "AUSTRALIA": "AU",
        "CANADA": "CA",
        "GERMANY": "DE",
        "FRANCE": "FR",
        "UNITED ARAB EMIRATES": "AE",
        "UAE": "AE",
        "MALAYSIA": "MY",
        "NEW ZEALAND": "NZ",
        "JAPAN": "JP",
        "NETHERLANDS": "NL",
        "SWITZERLAND": "CH",
        "IRELAND": "IE",
        "SRI LANKA": "LK",
        "NEPAL": "NP",
    }
    return name_map.get(up, default)


def _derive_ip_country(request: Optional[Request]) -> Optional[str]:
    """Derives trusted server-side IP country from cloud edge/proxy headers (never client params)."""
    if not request:
        return None
    for hdr in ("x-appengine-country", "cf-ipcountry", "x-country-code"):
        val = (request.headers.get(hdr) or "").strip().upper()
        if ISO_COUNTRY_RE.match(val) and val not in {"XX", "T1", "ZZ"}:
            return val
    return None


def _ensure_user_profiles_table(conn) -> None:
    """Stores user-editable ISO 3166-1 alpha-2 country of residence (PostgreSQL & DuckDB safe)."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS user_profiles (
            user_id VARCHAR PRIMARY KEY,
            country_of_residence VARCHAR NOT NULL DEFAULT 'IN',
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)


def _get_user_country_of_residence(conn, user_id: str) -> str:
    _ensure_user_profiles_table(conn)
    row = conn.execute(
        "SELECT country_of_residence FROM user_profiles WHERE user_id = ? LIMIT 1;",
        (user_id,),
    ).fetchone()
    if row and row[0]:
        return _normalize_country_iso(row[0], default="IN")
    return "IN"


def _set_user_country_of_residence(conn, user_id: str, country_iso: str) -> str:
    from datetime import datetime, timezone
    iso = _normalize_country_iso(country_iso, default="IN")
    _ensure_user_profiles_table(conn)
    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)
    existing = conn.execute(
        "SELECT user_id FROM user_profiles WHERE user_id = ? LIMIT 1;",
        (user_id,),
    ).fetchone()
    if existing:
        conn.execute(
            "UPDATE user_profiles SET country_of_residence = ?, updated_at = ? WHERE user_id = ?;",
            (iso, now_utc, user_id),
        )
    else:
        conn.execute(
            "INSERT INTO user_profiles (user_id, country_of_residence, updated_at) VALUES (?, ?, ?);",
            (user_id, iso, now_utc),
        )
    return iso


POLICY_VERSION_CURRENT = "1.0"

# Lightweight in-memory sliding-window rate limiter (auth, search, downloads)
from collections import deque as _rl_deque
import threading as _rl_threading

_RATE_LIMIT_LOCK = _rl_threading.Lock()
_RATE_LIMIT_BUCKETS: Dict[str, Any] = {}


def _check_rate_limit(request: Optional[Request], bucket: str, max_requests: int, window_seconds: int) -> None:
    """Enforces per-IP sliding-window rate limit on sensitive endpoints."""
    ip_addr, _ = _extract_client_meta(request)
    key = f"{bucket}:{ip_addr or 'unknown'}"
    now = time.time()
    cutoff = now - window_seconds
    with _RATE_LIMIT_LOCK:
        dq = _RATE_LIMIT_BUCKETS.get(key)
        if dq is None:
            dq = _rl_deque()
            _RATE_LIMIT_BUCKETS[key] = dq
        while dq and dq[0] < cutoff:
            dq.popleft()
        if len(dq) >= max_requests:
            retry_after = max(1, int(window_seconds - (now - dq[0])))
            raise HTTPException(
                status_code=429,
                detail="Too many requests. Please wait a moment and try again.",
                headers={"Retry-After": str(retry_after)},
            )
        dq.append(now)


def _ensure_account_deletion_table(conn) -> None:
    """Creates account deletion & data erasure request tracking table (PostgreSQL & DuckDB safe)."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS account_deletion_requests (
            id VARCHAR PRIMARY KEY,
            user_id VARCHAR NOT NULL,
            email VARCHAR NOT NULL,
            reason TEXT,
            status VARCHAR DEFAULT 'requested',
            requested_at_utc TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            ip_address VARCHAR
        );
    """)


def _ensure_policy_acceptances_table(conn) -> None:
    """Creates immutable policy acceptance & consent audit table (PostgreSQL & DuckDB safe)."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS policy_acceptances (
            id VARCHAR PRIMARY KEY,
            user_id VARCHAR NOT NULL,
            email VARCHAR,
            policy_id VARCHAR NOT NULL,
            policy_version VARCHAR NOT NULL,
            acceptance_action VARCHAR NOT NULL,
            consent_purpose VARCHAR NOT NULL,
            accepted_at_utc TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            ip_address VARCHAR,
            user_agent VARCHAR
        );
    """)


def _extract_client_meta(request: Optional[Request]) -> Tuple[Optional[str], Optional[str]]:
    if not request:
        return None, None
    fwd = (request.headers.get("x-forwarded-for") or "").split(",")[0].strip()
    ip_addr = fwd or (request.client.host if request.client else None)
    ua = (request.headers.get("user-agent") or "")[:240] or None
    return ip_addr, ua


def _record_policy_acceptance(
    conn,
    user_id: str,
    email: Optional[str],
    policy_id: str,
    acceptance_action: str,
    consent_purpose: str,
    policy_version: str = POLICY_VERSION_CURRENT,
    request: Optional[Request] = None,
) -> str:
    """Appends an immutable policy acceptance / consent record with UTC timestamp."""
    from datetime import datetime, timezone

    _ensure_policy_acceptances_table(conn)
    rec_id = f"pol_{uuid.uuid4().hex[:14]}"
    accepted_at = datetime.now(timezone.utc).replace(tzinfo=None)
    ip_addr, ua = _extract_client_meta(request)
    conn.execute(
        """
        INSERT INTO policy_acceptances (
            id, user_id, email, policy_id, policy_version,
            acceptance_action, consent_purpose, accepted_at_utc, ip_address, user_agent
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            rec_id,
            user_id,
            (email or "").strip().lower() or None,
            policy_id,
            policy_version,
            acceptance_action,
            consent_purpose,
            accepted_at,
            ip_addr,
            ua,
        ),
    )
    return rec_id


def _detect_valid_id_file(file_bytes: bytes, filename: str, content_type: Optional[str]) -> Tuple[str, str]:
    """Validates extension, MIME, and magic bytes for JPG/JPEG/PNG/PDF uploads."""
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_ID_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file format. Please upload your College ID as JPG, JPEG, PNG, or PDF.",
        )
    if content_type and content_type.lower().split(";")[0].strip() not in ALLOWED_ID_MIMES:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Allowed formats: JPG, JPEG, PNG, or PDF.",
        )
    if file_bytes.startswith(b"\xff\xd8\xff"):
        return ".jpg", "image/jpeg"
    if file_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png", "image/png"
    if file_bytes.startswith(b"%PDF-"):
        return ".pdf", "application/pdf"
    raise HTTPException(
        status_code=400,
        detail="The uploaded file does not appear to be a valid JPG, PNG, or PDF document.",
    )


@app.post("/api/auth/register")
async def api_archive_register(
    request: Request,
    access_type: str = Form(...),
    first_name: str = Form(...),
    last_name: str = Form(...),
    email: str = Form(...),
    contact_number: str = Form(...),
    whatsapp_opt_in: bool = Form(False),
    email_updates_opt_in: bool = Form(False),
    terms_privacy_accepted: bool = Form(False),
    marketing_updates_opt_in: bool = Form(False),
    country_of_residence: str = Form("IN"),
    institution_name: Optional[str] = Form(None),
    id_valid_until: Optional[str] = Form(None),
    college_id_file: Optional[UploadFile] = File(None),
):
    """
    Unified Archives registration for Student Access or Scholar Access.
    - Requires explicit Terms of Service agreement and Privacy Policy acknowledgment.
    - Captures first name, last name, email ID, contact number, and optional update preferences.
    - For Student Access: requires institution name, College ID validity/expiry date (>= today),
      and a valid College ID upload (JPG, JPEG, PNG, or PDF; max 5 MB).
    - Persists registration, immutable policy acceptance records & private ID file in DB, links
      Student applications into the Curator approval queue, and emails a passwordless sign-in link.
    """
    import base64
    import hashlib
    from datetime import date

    _check_rate_limit(request, "auth_register", max_requests=12, window_seconds=600)

    if not terms_privacy_accepted:
        raise HTTPException(
            status_code=400,
            detail="You must agree to the Terms of Service and acknowledge the Privacy Policy to register.",
        )

    atype = (access_type or "").strip().lower()
    if atype not in {"student", "scholar"}:
        raise HTTPException(status_code=400, detail="Access type must be 'student' or 'scholar'.")

    fname = (first_name or "").strip()
    lname = (last_name or "").strip()
    clean_email = (email or "").strip().lower()
    phone = (contact_number or "").strip()

    if not fname or not lname:
        raise HTTPException(status_code=400, detail="First name and last name are required.")
    if not clean_email or "@" not in clean_email or "." not in clean_email.split("@")[-1]:
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")
    digits_only = re.sub(r"\D", "", phone)
    if len(digits_only) < 7 or len(digits_only) > 15:
        raise HTTPException(status_code=400, detail="Please enter a valid contact number (7 to 15 digits).")

    full_name = f"{fname} {lname}".strip()
    clean_inst = (institution_name or "").strip() or None
    clean_expiry = (id_valid_until or "").strip() or None

    proof_bytes = None
    proof_mime = None
    proof_filename = None
    doc_hash = None

    if atype == "student":
        if not clean_inst:
            raise HTTPException(status_code=400, detail="Please enter your College / University / Institution name.")
        if not clean_expiry:
            raise HTTPException(status_code=400, detail="Please enter your College ID expiry / validity date.")
        try:
            exp_date = date.fromisoformat(clean_expiry)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid expiry date format. Please use YYYY-MM-DD.")
        if exp_date < date.today():
            raise HTTPException(
                status_code=400,
                detail="Your College ID appears to have expired. Please upload a currently valid student ID.",
            )
        if not college_id_file or not college_id_file.filename:
            raise HTTPException(status_code=400, detail="Please upload a copy of your current valid College ID.")

        proof_bytes = await college_id_file.read()
        if not proof_bytes:
            raise HTTPException(status_code=400, detail="The uploaded College ID file is empty.")
        if len(proof_bytes) > MAX_ID_UPLOAD_BYTES:
            raise HTTPException(
                status_code=413,
                detail="File is too large. Maximum allowed size for College ID uploads is 5 MB.",
            )

        _, proof_mime = _detect_valid_id_file(proof_bytes, college_id_file.filename, college_id_file.content_type)
        proof_filename = Path(college_id_file.filename).name[:160]
        doc_hash = hashlib.sha256(proof_bytes).hexdigest()

    is_admin = clean_email in {"contact@fivemetalmasonry.com", "ananth.seetharaman@gmail.com"}
    role = "admin" if is_admin else "scholar"
    user = upsert_user(email=clean_email, full_name=full_name, role=role)
    user_id = user["id"]
    ensure_trial_subscription(user_id, clean_email)

    reg_id = f"reg_{uuid.uuid4().hex[:10]}"
    file_id = None
    proof_url = None

    conn = get_db()
    try:
        _ensure_registration_tables(conn)

        if atype == "student" and proof_bytes is not None:
            # Prevent duplicate ID card reuse across different accounts
            dup_id = conn.execute(
                "SELECT id FROM user_subscriptions WHERE id_card_hash = ? AND user_id != ?;",
                (doc_hash, user_id),
            ).fetchone()
            if dup_id:
                raise HTTPException(
                    status_code=400,
                    detail="This College ID document has already been submitted under another account.",
                )

            file_id = f"idfile_{uuid.uuid4().hex[:12]}"
            proof_url = f"/api/admin/registration-id/{file_id}"
            b64_data = base64.b64encode(proof_bytes).decode("ascii")
            conn.execute(
                """
                INSERT INTO registration_id_files (id, registration_id, filename, content_type, size_bytes, content_base64)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (file_id, reg_id, proof_filename, proof_mime, len(proof_bytes), b64_data),
            )

            # Wire into existing user_subscriptions Curator approval queue
            existing_sub = conn.execute(
                "SELECT id FROM user_subscriptions WHERE user_id = ?;",
                (user_id,),
            ).fetchone()
            sub_id = existing_sub[0] if existing_sub else f"sub_std_{uuid.uuid4().hex[:8]}"
            notes = f"Registered via Archives form. Contact: {phone}. WhatsApp: {'Yes' if whatsapp_opt_in else 'No'}. ID valid until: {clean_expiry}."
            if existing_sub:
                conn.execute(
                    """
                    UPDATE user_subscriptions
                    SET tier = 'student', status = 'pending_approval', verification_status = 'pending',
                        institution_name = ?, id_proof_url = ?, amount_inr = 350.0,
                        billing_cycle = 'monthly', id_card_hash = ?,
                        llm_extracted_name = ?, llm_extracted_institution = ?,
                        llm_verification_status = 'submitted_registration', llm_verification_notes = ?
                    WHERE id = ?;
                    """,
                    (clean_inst, proof_url, doc_hash, full_name, clean_inst, notes, sub_id),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO user_subscriptions (
                        id, user_id, tier, status, verification_status, institution_name,
                        id_proof_url, amount_inr, billing_cycle, payment_method, id_card_hash,
                        llm_extracted_name, llm_extracted_institution,
                        llm_verification_status, llm_verification_notes
                    ) VALUES (?, ?, 'student', 'pending_approval', 'pending', ?, ?, 350.0, 'monthly', 'student_proof', ?, ?, ?, 'submitted_registration', ?);
                    """,
                    (sub_id, user_id, clean_inst, proof_url, doc_hash, full_name, clean_inst, notes),
                )

        reg_status = "pending_student_verification" if atype == "student" else "active_trial"
        effective_updates_opt_in = bool(marketing_updates_opt_in or email_updates_opt_in)
        clean_country = _normalize_country_iso(country_of_residence, default="")
        if not clean_country:
            raise HTTPException(status_code=400, detail="Please select your country of residence.")
        ip_country = _derive_ip_country(request)
        _set_user_country_of_residence(conn, user_id, clean_country)
        conn.execute(
            """
            INSERT INTO archive_registrations (
                id, user_id, access_type, first_name, last_name, email, contact_number,
                whatsapp_opt_in, email_updates_opt_in, institution_name, id_valid_until,
                id_proof_file_id, id_proof_url, id_proof_filename, id_proof_mime,
                id_proof_size_bytes, id_card_hash, status, country_of_residence, ip_country
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                reg_id, user_id, atype, fname, lname, clean_email, phone,
                bool(whatsapp_opt_in), effective_updates_opt_in, clean_inst, clean_expiry,
                file_id, proof_url, proof_filename, proof_mime,
                len(proof_bytes) if proof_bytes else None, doc_hash, reg_status,
                clean_country, ip_country,
            ),
        )
        # Immutable policy acceptance & consent audit records
        _record_policy_acceptance(
            conn, user_id, clean_email, "terms_of_service", "accepted", "registration",
            request=request,
        )
        _record_policy_acceptance(
            conn, user_id, clean_email, "privacy_policy", "acknowledged", "registration",
            request=request,
        )
        if marketing_updates_opt_in:
            _record_policy_acceptance(
                conn, user_id, clean_email, "marketing_updates", "opted_in", "marketing_updates",
                request=request,
            )
        if whatsapp_opt_in:
            _record_policy_acceptance(
                conn, user_id, clean_email, "whatsapp_updates", "opted_in", "whatsapp_updates",
                request=request,
            )
        # Generate 6-digit passwordless OTP (hashed, 10-minute expiry, 60-second cooldown)
        existing_ch = conn.execute(
            "SELECT last_sent_at FROM auth_otp_challenges WHERE email = ? LIMIT 1;",
            (clean_email,),
        ).fetchone()
        now_ts = int(time.time())
        if existing_ch and (now_ts - int(existing_ch[0])) < OTP_RESEND_COOLDOWN:
            wait_sec = OTP_RESEND_COOLDOWN - (now_ts - int(existing_ch[0]))
            raise HTTPException(
                status_code=429,
                detail=f"A verification code was just sent. Please wait {wait_sec} seconds before requesting another.",
                headers={"Retry-After": str(wait_sec)},
            )

        otp_code = f"{secrets.randbelow(1000000):06d}"
        pending_meta = {
            "user_id": user_id,
            "reg_id": reg_id,
            "access_type": atype,
            "first_name": fname,
            "last_name": lname,
            "full_name": full_name,
            "contact_number": phone,
            "country_of_residence": clean_country,
            "institution_name": clean_inst,
            "id_valid_until": clean_expiry,
            "whatsapp_opt_in": bool(whatsapp_opt_in),
            "marketing_updates_opt_in": bool(marketing_updates_opt_in),
        }
        _upsert_otp_challenge(conn, clean_email, "register", otp_code, pending_meta=pending_meta)
        conn.commit()
    finally:
        conn.close()

    # Send 6-digit verification code via SMTP (never returned in API response)
    email_sent = False
    if email_enabled():
        email_sent = send_otp_code(clean_email, otp_code, minutes=10)
        if not email_sent:
            raise HTTPException(
                status_code=502,
                detail="We could not deliver your verification code right now. Please check your email address and try again.",
            )
        if atype == "student" and clean_inst:
            send_student_application_received(clean_email, full_name, clean_inst)
        try:
            adm_conn = get_db()
            admin_email = get_param(adm_conn, "admin_email", "contact@fivemetalmasonry.com") or "contact@fivemetalmasonry.com"
            adm_conn.close()
        except Exception:
            admin_email = "contact@fivemetalmasonry.com"
        send_admin_registration_alert(
            admin_email=admin_email,
            access_type=atype,
            full_name=full_name,
            applicant_email=clean_email,
            contact_number=phone,
            whatsapp_opt_in=bool(whatsapp_opt_in),
            email_updates_opt_in=bool(marketing_updates_opt_in),
            institution_name=clean_inst,
            id_valid_until=clean_expiry,
        )

    return {
        "status": "verification_required",
        "purpose": "register",
        "email": clean_email,
        "masked_email": _mask_email(clean_email),
        "expires_in": OTP_EXPIRY_SECONDS,
        "resend_after": OTP_RESEND_COOLDOWN,
        "email_sent": email_sent,
        "message": f"We sent a 6-digit verification code to {_mask_email(clean_email)}.",
    }


class OtpRequestLoginPayload(BaseModel):
    email: str


class OtpVerifyPayload(BaseModel):
    email: str
    code: str
    purpose: Optional[str] = "login"


class OtpResendPayload(BaseModel):
    email: str
    purpose: Optional[str] = "login"


@app.post("/api/auth/otp/request-login")
def api_otp_request_login(payload: OtpRequestLoginPayload, request: Request):
    """
    Passwordless Login Step 1: sends a 6-digit one-time code to an existing registered email.
    Does NOT implicitly create new accounts for unknown emails.
    """
    _check_rate_limit(request, "otp_login_req", max_requests=10, window_seconds=600)
    clean_email = (payload.email or "").strip().lower()
    if not clean_email or "@" not in clean_email or "." not in clean_email.split("@")[-1]:
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")

    conn = get_db()
    try:
        _ensure_otp_challenges_table(conn)
        u_row = conn.execute("SELECT id, full_name FROM users WHERE LOWER(email) = ? LIMIT 1;", (clean_email,)).fetchone()
        if not u_row:
            raise HTTPException(
                status_code=404,
                detail="We could not find an account for this email address. Please create an account to register.",
            )

        existing_ch = conn.execute(
            "SELECT last_sent_at FROM auth_otp_challenges WHERE email = ? LIMIT 1;",
            (clean_email,),
        ).fetchone()
        now_ts = int(time.time())
        if existing_ch and (now_ts - int(existing_ch[0])) < OTP_RESEND_COOLDOWN:
            wait_sec = OTP_RESEND_COOLDOWN - (now_ts - int(existing_ch[0]))
            raise HTTPException(
                status_code=429,
                detail=f"Please wait {wait_sec} seconds before requesting a new login code.",
                headers={"Retry-After": str(wait_sec)},
            )

        otp_code = f"{secrets.randbelow(1000000):06d}"
        _upsert_otp_challenge(conn, clean_email, "login", otp_code, pending_meta={"user_id": u_row[0]})
        conn.commit()
    finally:
        conn.close()

    if email_enabled():
        sent = send_otp_code(clean_email, otp_code, minutes=10)
        if not sent:
            raise HTTPException(
                status_code=502,
                detail="Unable to deliver the login code right now. Please try again shortly.",
            )

    return {
        "status": "code_sent",
        "purpose": "login",
        "email": clean_email,
        "masked_email": _mask_email(clean_email),
        "expires_in": OTP_EXPIRY_SECONDS,
        "resend_after": OTP_RESEND_COOLDOWN,
        "message": f"We sent a 6-digit login code to {_mask_email(clean_email)}.",
    }


@app.post("/api/auth/otp/resend")
def api_otp_resend(payload: OtpResendPayload, request: Request):
    """Resends a fresh 6-digit OTP after enforcing the 60-second server-side cooldown."""
    _check_rate_limit(request, "otp_resend", max_requests=8, window_seconds=600)
    clean_email = (payload.email or "").strip().lower()
    if not clean_email or "@" not in clean_email:
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")

    conn = get_db()
    try:
        _ensure_otp_challenges_table(conn)
        row = conn.execute(
            "SELECT purpose, last_sent_at, pending_meta_json FROM auth_otp_challenges WHERE email = ? LIMIT 1;",
            (clean_email,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=400, detail="No active verification request found. Please start again.")

        purpose, last_sent_at, meta_str = row[0], int(row[1]), row[2]
        now_ts = int(time.time())
        elapsed = now_ts - last_sent_at
        if elapsed < OTP_RESEND_COOLDOWN:
            wait_sec = OTP_RESEND_COOLDOWN - elapsed
            raise HTTPException(
                status_code=429,
                detail=f"Please wait {wait_sec} seconds before resending a code.",
                headers={"Retry-After": str(wait_sec)},
            )

        otp_code = f"{secrets.randbelow(1000000):06d}"
        pending_meta = json.loads(meta_str) if meta_str else None
        _upsert_otp_challenge(conn, clean_email, purpose, otp_code, pending_meta=pending_meta)
        conn.commit()
    finally:
        conn.close()

    if email_enabled():
        sent = send_otp_code(clean_email, otp_code, minutes=10)
        if not sent:
            raise HTTPException(status_code=502, detail="Could not deliver the verification code. Please try again.")

    return {
        "status": "code_sent",
        "masked_email": _mask_email(clean_email),
        "expires_in": OTP_EXPIRY_SECONDS,
        "resend_after": OTP_RESEND_COOLDOWN,
        "message": f"A new 6-digit code has been sent to {_mask_email(clean_email)}.",
    }


@app.post("/api/auth/otp/verify")
def api_otp_verify(payload: OtpVerifyPayload, request: Request):
    """
    Verifies a 6-digit one-time code (preserving leading zeros, max 5 attempts, 10-min expiry).
    Deletes challenge on success (one-time use) and sets a 30-day persistent HttpOnly session cookie.
    """
    import hmac

    _check_rate_limit(request, "otp_verify", max_requests=20, window_seconds=600)
    clean_email = (payload.email or "").strip().lower()
    clean_code = re.sub(r"\D", "", payload.code or "")
    if not clean_email or "@" not in clean_email:
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")
    if len(clean_code) != 6:
        raise HTTPException(status_code=400, detail="Please enter the 6-digit verification code.")

    conn = get_db()
    try:
        _ensure_otp_challenges_table(conn)
        row = conn.execute(
            """
            SELECT purpose, code_hash, expires_at, attempts, pending_meta_json
            FROM auth_otp_challenges WHERE email = ? LIMIT 1;
            """,
            (clean_email,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=400, detail="Verification code expired or already used. Please request a new code.")

        purpose, stored_hash, expires_at, attempts, meta_str = row[0], row[1], int(row[2]), int(row[3] or 0), row[4]
        now_ts = int(time.time())
        if now_ts > expires_at:
            conn.execute("DELETE FROM auth_otp_challenges WHERE email = ?;", (clean_email,))
            conn.commit()
            raise HTTPException(status_code=400, detail="This verification code has expired. Please request a new code.")

        if attempts >= OTP_MAX_ATTEMPTS:
            conn.execute("DELETE FROM auth_otp_challenges WHERE email = ?;", (clean_email,))
            conn.commit()
            raise HTTPException(status_code=429, detail="Too many incorrect attempts. Please request a new verification code.")

        expected_hash = _hash_otp_code(clean_email, clean_code)
        if not hmac.compare_digest(expected_hash, stored_hash):
            new_attempts = attempts + 1
            if new_attempts >= OTP_MAX_ATTEMPTS:
                conn.execute("DELETE FROM auth_otp_challenges WHERE email = ?;", (clean_email,))
                conn.commit()
                raise HTTPException(status_code=429, detail="Too many incorrect attempts. Please request a new verification code.")
            conn.execute(
                "UPDATE auth_otp_challenges SET attempts = ? WHERE email = ?;",
                (new_attempts, clean_email),
            )
            conn.commit()
            rem = OTP_MAX_ATTEMPTS - new_attempts
            raise HTTPException(
                status_code=400,
                detail=f"Incorrect verification code. {rem} attempt{'s' if rem != 1 else ''} remaining.",
            )

        # Valid one-time code -> consume immediately so it cannot be reused
        conn.execute("DELETE FROM auth_otp_challenges WHERE email = ?;", (clean_email,))
        conn.commit()

        u_row = conn.execute("SELECT id, full_name, role FROM users WHERE LOWER(email) = ? LIMIT 1;", (clean_email,)).fetchone()
        meta = json.loads(meta_str) if meta_str else {}
        full_name = (u_row[1] if u_row and u_row[1] else meta.get("full_name") or clean_email.split("@")[0])
        existing_role = (u_row[2] if u_row and u_row[2] else None)
    finally:
        conn.close()

    is_admin = clean_email in {"contact@fivemetalmasonry.com", "ananth.seetharaman@gmail.com"}
    role = "admin" if is_admin else (existing_role or "scholar")
    user = upsert_user(email=clean_email, full_name=full_name, role=role)
    ensure_trial_subscription(user["id"], clean_email)

    session_token = create_session_token(user)
    response = JSONResponse({
        "status": "success",
        "purpose": purpose,
        "user": user,
        "message": f"Welcome, {full_name}! You are now signed in.",
    })
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=session_token,
        httponly=True,
        samesite="lax",
        max_age=SESSION_MAX_AGE_SECONDS,
    )
    return response


@app.get("/api/admin/registration-id/{file_id}")
def api_get_registration_id_file(file_id: str, request: Request):
    """Admin/Curator-only endpoint to inspect an uploaded student College ID proof."""
    import base64

    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ["admin", "curator"]:
        raise HTTPException(status_code=403, detail="Forbidden: Reserved for Administrators and Curators.")

    conn = get_db()
    try:
        _ensure_registration_tables(conn)
        row = conn.execute(
            "SELECT filename, content_type, content_base64 FROM registration_id_files WHERE id = ?;",
            (file_id,),
        ).fetchone()
    finally:
        conn.close()

    if not row:
        raise HTTPException(status_code=404, detail="Uploaded College ID document not found.")

    filename, content_type, b64_data = row
    raw = base64.b64decode(b64_data)
    safe_name = re.sub(r'[^A-Za-z0-9._-]', '_', filename or 'college_id')
    return Response(
        content=raw,
        media_type=content_type or "application/octet-stream",
        headers={"Content-Disposition": f'inline; filename="{safe_name}"'},
    )


@app.get("/api/admin/registrations")
def api_list_archive_registrations(request: Request):
    """Admin/Curator list of all Archives registrations."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ["admin", "curator"]:
        raise HTTPException(status_code=403, detail="Forbidden: Reserved for Administrators and Curators.")

    conn = get_db()
    try:
        _ensure_registration_tables(conn)
        rows = conn.execute(
            """
            SELECT id, access_type, first_name, last_name, email, contact_number,
                   whatsapp_opt_in, email_updates_opt_in, institution_name,
                   id_valid_until, id_proof_url, id_proof_filename, id_proof_size_bytes,
                   status, created_at
            FROM archive_registrations
            ORDER BY created_at DESC;
            """
        ).fetchall()
    finally:
        conn.close()

    return {
        "registrations": [
            {
                "id": r[0],
                "access_type": r[1],
                "first_name": r[2],
                "last_name": r[3],
                "email": r[4],
                "contact_number": r[5],
                "whatsapp_opt_in": bool(r[6]),
                "email_updates_opt_in": bool(r[7]),
                "institution_name": r[8],
                "id_valid_until": r[9],
                "id_proof_url": r[10],
                "id_proof_filename": r[11],
                "id_proof_size_bytes": r[12],
                "status": r[13],
                "created_at": str(r[14]) if r[14] else None,
            }
            for r in rows
        ]
    }


def _ensure_trial_reminder_table(conn) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS trial_reminder_logs (
            user_id VARCHAR NOT NULL,
            reminder_type VARCHAR NOT NULL,
            sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (user_id, reminder_type)
        );
    """)


@app.post("/api/admin/send-trial-reminders")
def api_send_trial_reminders(request: Request, dry_run: bool = False):
    """
    Sends automated Day 5 ('2 days left') and Day 7 ('trial ended') reminder emails
    to active free-trial members. Tracks sent notices in `trial_reminder_logs` so no
    member ever receives duplicate reminders.

    Authorized via either:
      - Signed-in Admin/Curator session, OR
      - `X-Cron-Secret` header matching CRON_SECRET / JWT_SECRET_KEY (for GitHub Actions daily cron).
    """
    from datetime import datetime, timezone
    from config import JWT_SECRET_KEY

    cron_header = (request.headers.get("x-cron-secret") or "").strip()
    expected_cron = (os.environ.get("CRON_SECRET") or JWT_SECRET_KEY or "").strip()
    is_cron_ok = bool(cron_header and expected_cron and secrets.compare_digest(cron_header, expected_cron))

    if not is_cron_ok:
        user = get_current_user_from_request(request)
        if not user or user.get("role") not in ["admin", "curator"]:
            raise HTTPException(status_code=403, detail="Forbidden: Admin session or valid X-Cron-Secret required.")

    now = datetime.now(timezone.utc)
    conn = get_db()
    sent_list = []
    skipped_list = []

    try:
        _ensure_trial_reminder_table(conn)
        rows = conn.execute("""
            SELECT s.user_id, u.email, u.full_name, s.next_billing_date
            FROM user_subscriptions s
            JOIN users u ON s.user_id = u.id
            WHERE s.tier IN ('trial_member', 'trial')
              AND s.status = 'active'
              AND s.next_billing_date IS NOT NULL
              AND LOWER(u.role) NOT IN ('admin', 'curator');
        """).fetchall()

        already_sent = {
            (r[0], r[1])
            for r in conn.execute("SELECT user_id, reminder_type FROM trial_reminder_logs;").fetchall()
        }

        for uid, email, full_name, exp_raw in rows:
            if not email or not exp_raw:
                continue
            if isinstance(exp_raw, str):
                try:
                    exp_dt = datetime.fromisoformat(exp_raw.replace("Z", "+00:00"))
                except ValueError:
                    continue
            else:
                exp_dt = exp_raw
            if exp_dt.tzinfo is None:
                exp_dt = exp_dt.replace(tzinfo=timezone.utc)

            hours_left = (exp_dt - now).total_seconds() / 3600.0
            reminder_type = None
            days_left = 0

            # Day 5 window: between 0 and 60 hours (~2.5 days) before expiry
            if 0 < hours_left <= 60:
                reminder_type = "day5_expiring_soon"
                days_left = max(1, int(round(hours_left / 24.0)))
            # Day 7 expiry window: expired within the last 7 days
            elif -168 <= hours_left <= 0:
                reminder_type = "day7_expired"
                days_left = 0
            else:
                continue

            if (uid, reminder_type) in already_sent:
                skipped_list.append({"email": email, "type": reminder_type, "reason": "already_sent"})
                continue

            if dry_run:
                sent_list.append({"email": email, "type": reminder_type, "days_left": days_left, "dry_run": True})
                continue

            if email_enabled():
                ok = send_trial_reminder(email, full_name or email.split("@")[0], days_left)
                if ok:
                    conn.execute(
                        "INSERT INTO trial_reminder_logs (user_id, reminder_type) VALUES (?, ?);",
                        (uid, reminder_type),
                    )
                    sent_list.append({"email": email, "type": reminder_type, "days_left": days_left})
                else:
                    skipped_list.append({"email": email, "type": reminder_type, "reason": "smtp_failed"})
            else:
                skipped_list.append({"email": email, "type": reminder_type, "reason": "smtp_disabled"})

        conn.commit()
    finally:
        conn.close()

    return {
        "status": "success",
        "dry_run": dry_run,
        "sent_count": len(sent_list),
        "sent": sent_list,
        "skipped_count": len(skipped_list),
    }

@app.post("/api/auth/demo-login")
def api_auth_demo_login(payload: DemoAuthPayload):
    """
    Facilitates 1-click Scholar, Curator, or Super Admin sign-in for testing.
    Disabled unless ALLOW_DEMO_LOGIN=true (never enable in production).
    """
    if not ALLOW_DEMO_LOGIN:
        raise HTTPException(status_code=403, detail="Demo login is disabled.")
    if payload.role == "admin" or (payload.email and payload.email.lower() == "ananth.seetharaman@gmail.com"):
        email = "ananth.seetharaman@gmail.com"
        name = payload.name or "Ananth Seetharaman (Admin)"
        role = "admin"
        avatar = "https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?w=100&auto=format&fit=crop&q=80"
    elif payload.role == "curator":
        email = payload.email or "curator.ramanujam@fivemetalmasonry.com"
        name = payload.name or "Dr. K. Ramanujam (Curator)"
        role = "curator"
        avatar = "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=100&auto=format&fit=crop&q=80"
    elif payload.role == "trial" or (payload.email and "trial" in payload.email.lower()):
        email = payload.email or "scholar.trial@fmm-archive.org"
        name = payload.name or "Trial Scholar Member (Google SSO)"
        role = "scholar"
        avatar = "https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?w=100&auto=format&fit=crop&q=80"
    else:
        email = payload.email or "scholar.ananta@fmm-archive.org"
        name = payload.name or "Ananta (Visiting Scholar)"
        role = "scholar"
        avatar = "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=100&auto=format&fit=crop&q=80"

    user = upsert_user(
        email=email,
        full_name=name,
        avatar_url=avatar,
        role=role
    )
    
    # If trial role or Google SSO email, provision trial subscription
    if payload.role == "trial" or (payload.email and ("@" in payload.email and ("gmail" in payload.email.lower() or "trial" in payload.email.lower()))):
        ensure_trial_subscription(user["id"], user["email"])

    token = create_session_token(user)
    # Enrich user with subscription status
    is_admin = role == "admin"
    is_curator = role == "curator"
    has_sub = is_admin or is_curator or check_active_subscription(user.get("id", ""))
    user["has_active_sub"] = has_sub
    user["subscription_tier"] = "admin" if is_admin else ("curator" if is_curator else ("trial_member" if has_sub else "free"))
    user["tier_name"] = "Super Administrator" if is_admin else ("Admin Curator" if is_curator else ("Scholar Pro (7-Day Free Trial)" if has_sub else "Visiting Scholar (Free)"))
    response = JSONResponse({
        "status": "success",
        "user": user,
        "token": token
    })
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        max_age=7 * 24 * 3600
    )
    return response

@app.get("/api/auth/me")
def api_auth_me(request: Request):
    """
    Returns the currently logged-in user profile.
    """
    user_payload = get_current_user_from_request(request)
    if not user_payload:
        return {"authenticated": False, "user": None}
    
    user_role = user_payload.get("role", "scholar")
    user_id = user_payload["sub"]
    # Admins and curators always have full access; scholars need active subscription
    has_sub = user_role in ("admin", "curator") or check_active_subscription(user_id)

    is_admin = user_role == "admin"
    is_curator = user_role == "curator"

    # Read the real subscription snapshot so the UI can reflect the actual tier,
    # payment status, and (for students) verification state.
    sub_tier = sub_status = verification_status = None
    if not (is_admin or is_curator):
        try:
            conn = get_db()
            row = conn.execute(
                "SELECT tier, status, verification_status FROM user_subscriptions WHERE user_id = ? ORDER BY created_at DESC LIMIT 1",
                (user_id,)
            ).fetchone()
            conn.close()
            if row:
                sub_tier, sub_status, verification_status = row[0], row[1], row[2]
        except Exception:
            pass

    if is_admin:
        tier, tier_name = "admin", "Super Administrator"
    elif is_curator:
        tier, tier_name = "curator", "Admin Curator"
    elif sub_status == "active" and sub_tier in ("student", "scholar_pro", "scholar"):
        tier = sub_tier
        tier_name = "Student Scholar" if sub_tier == "student" else "Scholar Pro"
    elif has_sub:
        tier, tier_name = "trial_member", "Scholar Pro (Trial Member)"
    else:
        # Not yet active: could be a free visitor or a student pending/approved-unpaid
        tier = sub_tier if sub_tier else "free"
        tier_name = "Visiting Scholar (Free)"

    try:
        pconn = get_db()
        try:
            user_country = _get_user_country_of_residence(pconn, user_id)
        finally:
            pconn.close()
    except Exception:
        user_country = "IN"

    return {
        "authenticated": True,
        "user": {
            "id": user_id,
            "email": user_payload["email"],
            "full_name": user_payload["name"],
            "avatar_url": user_payload.get("avatar_url", ""),
            "role": user_role,
            "has_active_sub": has_sub,
            "subscription_tier": tier,
            "subscription_status": sub_status,
            "verification_status": verification_status,
            "tier_name": tier_name,
            "country_of_residence": user_country,
        }
    }

@app.post("/api/auth/logout")
def api_auth_logout():
    """Logs out user and clears session cookie."""
    response = JSONResponse({"status": "success", "message": "Logged out successfully"})
    response.delete_cookie(SESSION_COOKIE_NAME)
    return response

# ----------------------------------------------------------------------------
# PAYMENT & SUBSCRIPTION ENDPOINTS (Domestic GST 18% + International Export)
# ----------------------------------------------------------------------------
from decimal import Decimal, ROUND_HALF_UP

GST_SAC_CODE = "998439"
GST_RATE_PERCENT = Decimal("18")
SUPPLIER_GSTIN = "33ADGPV3799Q1ZG"
SUPPLIER_STATE = "Tamil Nadu"
GSTIN_REGEX = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")

# Eight approved pricing configurations in exact integer INR paise (defaults; overridden live by Admin Configuration)
APPROVED_PRICING_PAISE = {
    ("IN", "student", "monthly"): 14900,
    ("IN", "student", "annual"): 149900,
    ("IN", "scholar_pro", "monthly"): 39900,
    ("IN", "scholar_pro", "annual"): 399900,
    ("INTL", "student", "monthly"): 50000,
    ("INTL", "student", "annual"): 550000,
    ("INTL", "scholar_pro", "monthly"): 100000,
    ("INTL", "scholar_pro", "annual"): 1100000,
}

_DEFAULT_MEMBERSHIP_PLANS_CFG: Dict[str, Any] = {
    "gst_rate_percent": 18.0,
    "trial_days": 7,
    "trial_pdf_downloads": 1,
    "annual_savings_label": "Save ~16%",
    "tiers": [
        {
            "id": "free_explorer",
            "name": "Free Explorer",
            "badge": "",
            "tagline": "Public access to introductory studies, selected iconographic references & collection previews.",
            "is_free": True,
            "featured": False,
            "requires_id_proof": False,
            "enabled": True,
            "display_order": 1,
            "in_monthly_inr": 0.0,
            "in_annual_inr": 0.0,
            "intl_monthly_inr": 0.0,
            "intl_annual_inr": 0.0,
            "cta_label": "Explore Public Archive",
            "features": [
                "Introductory archival studies & public plates",
                "Selected iconographic references & terminology",
                "Collection previews & search discovery",
            ],
            "excluded_features": [
                "Full archive viewing access",
                "Archival PDF downloads",
            ],
        },
        {
            "id": "student",
            "name": "Student Scholar",
            "badge": "Student Discount",
            "tagline": "Subsidized research access plan for students.",
            "is_free": False,
            "featured": False,
            "requires_id_proof": True,
            "enabled": True,
            "display_order": 2,
            "in_monthly_inr": 149.0,
            "in_annual_inr": 1499.0,
            "intl_monthly_inr": 500.0,
            "intl_annual_inr": 5500.0,
            "cta_label": "Register with Student ID",
            "features": [
                "7-Day Free Trial on registration (1 PDF download)",
                "Valid Student ID required on signup",
                "Curator review & expedited verification",
                "All Iconographs & Slides unlocked",
                "Unlimited 300 DPI PDF downloads",
            ],
            "excluded_features": [],
        },
        {
            "id": "scholar_pro",
            "name": "Scholar Pro",
            "badge": "Instant Access",
            "tagline": "Researchers, collectors, practitioners & iconography enthusiasts.",
            "is_free": False,
            "featured": True,
            "requires_id_proof": False,
            "enabled": True,
            "display_order": 3,
            "in_monthly_inr": 399.0,
            "in_annual_inr": 3999.0,
            "intl_monthly_inr": 1000.0,
            "intl_annual_inr": 11000.0,
            "cta_label": "Upgrade to Scholar",
            "features": [
                "7-Day Free Trial on registration (1 PDF download)",
                "Instant activation (No ID proof needed)",
                "All iconographs with full slide carousels",
                "Unlimited 300 DPI PDF downloads",
                "Early access to newly ingested studies",
            ],
            "excluded_features": [],
        },
    ],
}

_MEMBERSHIP_PLANS_CACHE: Optional[Tuple[float, Dict[str, Any]]] = None


def _normalize_membership_tiers(raw_tiers: Any) -> List[Dict[str, Any]]:
    if not isinstance(raw_tiers, list) or len(raw_tiers) == 0:
        return list(_DEFAULT_MEMBERSHIP_PLANS_CFG["tiers"])
    out: List[Dict[str, Any]] = []
    seen = set()
    for idx, t in enumerate(raw_tiers):
        if not isinstance(t, dict):
            continue
        raw_id = str(t.get("id") or t.get("name") or f"tier_{idx+1}").strip().lower()
        tid = re.sub(r"[^a-z0-9_]+", "_", raw_id).strip("_") or f"tier_{idx+1}"
        if tid in seen:
            tid = f"{tid}_{idx+1}"
        seen.add(tid)
        is_free = bool(t.get("is_free", False))
        feats = t.get("features")
        if isinstance(feats, str):
            feats = [ln.strip() for ln in feats.splitlines() if ln.strip()]
        elif not isinstance(feats, list):
            feats = []
        ex_feats = t.get("excluded_features")
        if isinstance(ex_feats, str):
            ex_feats = [ln.strip() for ln in ex_feats.splitlines() if ln.strip()]
        elif not isinstance(ex_feats, list):
            ex_feats = []
        out.append({
            "id": tid,
            "name": str(t.get("name") or tid.replace("_", " ").title()).strip()[:80],
            "badge": str(t.get("badge") or "").strip()[:40],
            "tagline": str(t.get("tagline") or "").strip()[:220],
            "is_free": is_free,
            "featured": bool(t.get("featured", False)),
            "requires_id_proof": bool(t.get("requires_id_proof", False)),
            "enabled": bool(t.get("enabled", True)),
            "display_order": int(t.get("display_order") or (idx + 1)),
            "in_monthly_inr": 0.0 if is_free else max(1.0, round(float(t.get("in_monthly_inr") or 0), 2)),
            "in_annual_inr": 0.0 if is_free else max(1.0, round(float(t.get("in_annual_inr") or 0), 2)),
            "intl_monthly_inr": 0.0 if is_free else max(1.0, round(float(t.get("intl_monthly_inr") or 0), 2)),
            "intl_annual_inr": 0.0 if is_free else max(1.0, round(float(t.get("intl_annual_inr") or 0), 2)),
            "cta_label": str(t.get("cta_label") or ("Explore Public Archive" if is_free else f"Choose {t.get('name') or 'Plan'}")).strip()[:60],
            "features": [str(f).strip() for f in feats if str(f).strip()][:12],
            "excluded_features": [str(f).strip() for f in ex_feats if str(f).strip()][:6],
        })
    out.sort(key=lambda x: (x["display_order"], x["id"]))
    return out


def _get_live_membership_plans_config(force_refresh: bool = False) -> Dict[str, Any]:
    global _MEMBERSHIP_PLANS_CACHE
    import copy, time as _t
    now = _t.monotonic()
    if not force_refresh and _MEMBERSHIP_PLANS_CACHE and (now - _MEMBERSHIP_PLANS_CACHE[0]) < 120.0:
        return _MEMBERSHIP_PLANS_CACHE[1]
    cfg = copy.deepcopy(_DEFAULT_MEMBERSHIP_PLANS_CFG)
    try:
        conn = get_db()
        try:
            row = conn.execute(
                "SELECT param_value FROM param_config WHERE param_key = 'membership_plans_json' LIMIT 1;"
            ).fetchone()
            if row and row[0]:
                saved = json.loads(row[0])
                if isinstance(saved, dict):
                    for k in ("gst_rate_percent", "trial_days", "trial_pdf_downloads", "annual_savings_label"):
                        if k in saved and saved[k] is not None:
                            cfg[k] = saved[k]
                    if isinstance(saved.get("tiers"), list) and len(saved["tiers"]) > 0:
                        cfg["tiers"] = _normalize_membership_tiers(saved["tiers"])
                    else:
                        # Backward compatibility with older dict format
                        for t in cfg["tiers"]:
                            if isinstance(saved.get(t["id"]), dict):
                                t.update(saved[t["id"]])
        finally:
            conn.close()
    except Exception:
        pass
    # Also attach legacy shortcuts for backward compatibility
    for t in cfg["tiers"]:
        if t["id"] in ("free_explorer", "student", "scholar_pro"):
            cfg[t["id"]] = t
    _MEMBERSHIP_PLANS_CACHE = (now, cfg)
    return cfg


def _get_live_base_paise_and_gst(pricing_region: str, tier_key: str, cycle: str) -> Tuple[int, Decimal]:
    cfg = _get_live_membership_plans_config()
    gst_pct = Decimal(str(cfg.get("gst_rate_percent", 18.0)))
    field = f"{'in' if pricing_region == 'IN' else 'intl'}_{cycle}_inr"
    for t in cfg.get("tiers", []):
        if t["id"] == tier_key or (tier_key == "scholar" and t["id"] == "scholar_pro"):
            val_inr = float(t.get(field) or 0)
            if val_inr > 0:
                return int(round(val_inr * 100)), gst_pct
    fallback_key = (pricing_region, tier_key if tier_key in ("student", "scholar_pro") else "scholar_pro", cycle)
    return APPROVED_PRICING_PAISE[fallback_key], gst_pct


def _evaluate_country_tax_matrix(
    tier_key: str,
    cycle: str,
    residence_iso: str,
    billing_iso: str,
    billing_state: str = "",
    ip_country: Optional[str] = None,
    override_base_paise: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Implements the consolidated Country & Tax Validation Decision Matrix:
    - Billing address is the primary operational reference; IP is corroborating evidence.
    - Maintains independent pricing_region ('IN' | 'INTL') and tax_treatment fields.
    - Domestic (India) supplies: base + 18% GST (CGST 9% + SGST 9% in Tamil Nadu; IGST 18% elsewhere).
    - International supplies: qualifying zero-rated export under LUT (0% Indian GST) only when
      billing is outside India; flags discrepancies rather than silently waiving GST on Indian billing.
    """
    res_iso = _normalize_country_iso(residence_iso, default="IN")
    bill_iso = _normalize_country_iso(billing_iso, default=res_iso)
    ip_iso = _normalize_country_iso(ip_country, default="") if ip_country else None

    validation_status = "verified"
    review_reason = None
    tax_provisional = False

    if bill_iso == "IN":
        # Billing in India -> always domestic pricing & 18% Indian GST (no zero-rating)
        pricing_region = "IN"
        if res_iso != "IN":
            validation_status = "review_required"
            review_reason = "Declared residence is overseas while billing address is in India — Indian GST assessed."
    else:
        # Billing is overseas
        pricing_region = "INTL"
        if res_iso == "IN":
            validation_status = "review_required"
            tax_provisional = True
            review_reason = "Declared residence is India while billing address is overseas — please confirm residence and billing details."
        elif ip_iso == "IN":
            validation_status = "review_required"
            tax_provisional = True
            review_reason = "IP location indicates India while residence and billing are overseas — export eligibility is provisional pending confirmation."
        elif ip_iso and ip_iso != bill_iso:
            validation_status = "verified"
            tax_provisional = False
            review_reason = f"Overseas IP ({ip_iso}) differs from billing country ({bill_iso}); travel or VPN noted."
        elif not ip_iso:
            # Unavailable IP data — provisional export until billing evidence confirmed
            tax_provisional = True

    live_base_paise, live_gst_pct = _get_live_base_paise_and_gst(pricing_region, tier_key, cycle)
    base_paise = (
        int(override_base_paise)
        if override_base_paise is not None
        else live_base_paise
    )

    # Pull Admin-editable Supplier GSTIN, SAC Code, GST %, Registered State & Export LUT dynamically
    active_sac = GST_SAC_CODE
    active_gst_pct = live_gst_pct
    active_supplier_gstin = "33ADGPV3799Q1ZG"
    active_reg_state = "tamil nadu"
    active_reg_code = "33"
    active_lut_approved = True
    try:
        _bconn = get_db()
        try:
            _bcfg = _billing_service.get_active_billing_settings(_bconn)
            if _bcfg:
                active_sac = str(_bcfg.get("sac_code") or GST_SAC_CODE).strip()
                active_gst_pct = Decimal(str(_bcfg.get("gst_rate_pct") if _bcfg.get("gst_rate_pct") is not None else live_gst_pct))
                active_supplier_gstin = str(_bcfg.get("supplier_gstin") or active_supplier_gstin).strip()
                active_reg_state = str(_bcfg.get("registered_state") or "Tamil Nadu").strip().lower()
                active_reg_code = str(_bcfg.get("registered_state_code") or "33").strip()
                active_lut_approved = bool(_bcfg.get("export_lut_approved", True))
        finally:
            _bconn.close()
    except Exception:
        pass

    if pricing_region == "IN":
        gst_paise = int((Decimal(base_paise) * active_gst_pct / Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        total_paise = base_paise + gst_paise
        norm_state = (billing_state or "").strip().lower()
        is_intra_state = (
            norm_state == active_reg_state
            or norm_state.replace(" ", "") == active_reg_state.replace(" ", "")
            or (active_reg_state == "tamil nadu" and norm_state in {"tamil nadu", "tamilnadu", "tn", "33"})
            or norm_state == active_reg_code
        )
        if is_intra_state:
            cgst_paise = gst_paise // 2
            sgst_paise = gst_paise - cgst_paise
            igst_paise = 0
            tax_type = "CGST+SGST"
            tax_treatment = "DOMESTIC_CGST_SGST"
        else:
            cgst_paise = 0
            sgst_paise = 0
            igst_paise = gst_paise
            tax_type = "IGST"
            tax_treatment = "DOMESTIC_IGST"
        gst_rate_pct = float(active_gst_pct)
    else:
        if not active_lut_approved:
            validation_status = "review_required"
            tax_provisional = True
            review_reason = (review_reason + " " if review_reason else "") + "Export LUT approval is not enabled in Billing Settings."
        gst_paise = 0
        cgst_paise = 0
        sgst_paise = 0
        igst_paise = 0
        total_paise = base_paise
        tax_type = "EXPORT_ZERO_RATED"
        tax_treatment = "EXPORT_ZERO_RATED_LUT"
        gst_rate_pct = 0

    return {
        "sac_code": active_sac,
        "supplier_gstin": active_supplier_gstin,
        "currency": "INR",
        "pricing_region": pricing_region,
        "residence_country": res_iso,
        "billing_country": bill_iso,
        "ip_country": ip_iso,
        "gst_rate_percent": gst_rate_pct,
        "cgst_rate_percent": (gst_rate_pct / 2.0) if tax_type == "CGST+SGST" else 0,
        "sgst_rate_percent": (gst_rate_pct / 2.0) if tax_type == "CGST+SGST" else 0,
        "igst_rate_percent": gst_rate_pct if tax_type == "IGST" else 0,
        "tax_type": tax_type,
        "tax_treatment": tax_treatment,
        "validation_status": validation_status,
        "tax_provisional": tax_provisional,
        "review_reason": review_reason,
        "base_paise": base_paise,
        "gst_paise": gst_paise,
        "cgst_paise": cgst_paise,
        "sgst_paise": sgst_paise,
        "igst_paise": igst_paise,
        "total_paise": total_paise,
        "base_inr": float(Decimal(base_paise) / Decimal("100")),
        "gst_inr": float(Decimal(gst_paise) / Decimal("100")),
        "cgst_inr": float(Decimal(cgst_paise) / Decimal("100")),
        "sgst_inr": float(Decimal(sgst_paise) / Decimal("100")),
        "igst_inr": float(Decimal(igst_paise) / Decimal("100")),
        "total_inr": float(Decimal(total_paise) / Decimal("100")),
    }


def _compute_gst_breakdown(base_inr: float, billing_state: str = "", billing_country: str = "IN") -> Dict[str, Any]:
    """Backward-compatible wrapper around _evaluate_country_tax_matrix for domestic/international breakdowns."""
    bill_iso = _normalize_country_iso(billing_country, default="IN")
    base_paise = int((Decimal(str(base_inr)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) * 100))
    return _evaluate_country_tax_matrix(
        tier_key="scholar_pro",
        cycle="monthly",
        residence_iso=bill_iso,
        billing_iso=bill_iso,
        billing_state=billing_state,
        ip_country=None,
        override_base_paise=base_paise,
    )


def _ensure_payment_orders_table(conn) -> None:
    """Creates bound payment order & GST/Export invoice snapshot table (PostgreSQL & DuckDB safe)."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS payment_orders_invoices (
            order_id VARCHAR PRIMARY KEY,
            invoice_number VARCHAR,
            user_id VARCHAR NOT NULL,
            email VARCHAR,
            tier VARCHAR NOT NULL,
            billing_cycle VARCHAR NOT NULL,
            duration_days INTEGER NOT NULL,
            sac_code VARCHAR NOT NULL,
            currency VARCHAR NOT NULL,
            tax_type VARCHAR NOT NULL,
            base_paise BIGINT NOT NULL,
            gst_paise BIGINT NOT NULL,
            cgst_paise BIGINT NOT NULL,
            sgst_paise BIGINT NOT NULL,
            igst_paise BIGINT NOT NULL,
            total_paise BIGINT NOT NULL,
            billing_name VARCHAR,
            billing_country VARCHAR,
            billing_state VARCHAR,
            billing_address TEXT,
            billing_postal_code VARCHAR,
            customer_gstin VARCHAR,
            status VARCHAR DEFAULT 'created',
            razorpay_payment_id VARCHAR,
            policy_version VARCHAR,
            created_at_utc TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            paid_at_utc TIMESTAMP
        );
    """)
    for col_ddl in (
        "ALTER TABLE payment_orders_invoices ADD COLUMN IF NOT EXISTS residence_country VARCHAR;",
        "ALTER TABLE payment_orders_invoices ADD COLUMN IF NOT EXISTS ip_country VARCHAR;",
        "ALTER TABLE payment_orders_invoices ADD COLUMN IF NOT EXISTS pricing_region VARCHAR;",
        "ALTER TABLE payment_orders_invoices ADD COLUMN IF NOT EXISTS tax_treatment VARCHAR;",
        "ALTER TABLE payment_orders_invoices ADD COLUMN IF NOT EXISTS validation_status VARCHAR;",
        "ALTER TABLE payment_orders_invoices ADD COLUMN IF NOT EXISTS review_reason TEXT;",
    ):
        try:
            conn.execute(col_ddl)
        except Exception:
            pass


class PaymentVerifyRequest(BaseModel):
    razorpay_payment_id: str
    razorpay_order_id: str
    razorpay_signature: str
    tier: Optional[str] = "scholar"
    billing_cycle: Optional[str] = "monthly"

class CreateOrderPayload(BaseModel):
    tier: str = "scholar"
    billing_cycle: str = "monthly"
    policies_accepted: bool = False
    billing_name: Optional[str] = None
    billing_country: Optional[str] = "India"
    billing_state: Optional[str] = None
    billing_address: Optional[str] = None
    billing_postal_code: Optional[str] = None
    customer_gstin: Optional[str] = None

def _resolve_paid_tier(tier: Optional[str], billing_cycle: Optional[str] = "monthly"):
    """Maps any requested tier (built-in or admin-created) + billing_cycle to (tier_key, price_config_key, default_price_inr, cycle, duration_days)."""
    t = (tier or "scholar_pro").strip().lower()
    if t == "qa_live_10":
        return "qa_live_10", "qa_live_10_inr", 10.0, "monthly", 1
    if t == "scholar":
        t = "scholar_pro"
    cycle = "annual" if (billing_cycle or "").strip().lower() in ("annual", "yearly", "year") else "monthly"
    days = 365 if cycle == "annual" else 30
    cfg = _get_live_membership_plans_config()
    for item in cfg.get("tiers", []):
        if item["id"] == t and not item.get("is_free"):
            price_val = float(item.get(f"in_{cycle}_inr") or 399.0)
            return item["id"], f"{item['id']}_{cycle}_inr", price_val, cycle, days
    if t == "student":
        if cycle == "annual":
            return "student", "student_annual_inr", 1499.0, "annual", days
        return "student", "student_monthly_inr", 149.0, "monthly", days
    if cycle == "annual":
        return "scholar_pro", "scholar_annual_inr", 3999.0, "annual", days
    return "scholar_pro", "scholar_monthly_inr", 399.0, "monthly", days


@app.get("/api/payment/quote")
def api_payment_quote(
    request: Request,
    tier: str = Query("scholar"),
    billing_cycle: str = Query("monthly"),
    billing_state: str = Query("Tamil Nadu"),
    billing_country: str = Query("IN"),
    residence_country: Optional[str] = Query(None),
):
    """Returns server-calculated regional pricing, GST/Export tax split, SAC 998439, and exact total in paise & INR."""
    tier_key, _, _, cycle, duration_days = _resolve_paid_tier(tier, billing_cycle)
    if tier_key == "qa_live_10":
        u_chk = get_current_user_from_request(request)
        if not u_chk or u_chk.get("role") != "admin":
            raise HTTPException(status_code=403, detail="Admin access required for QA live smoke test tier.")
    bill_iso = _normalize_country_iso(billing_country, default="IN")
    res_iso = _normalize_country_iso(residence_country, default=bill_iso) if residence_country else bill_iso
    ip_iso = _derive_ip_country(request)
    breakdown = _evaluate_country_tax_matrix(
        tier_key=tier_key,
        cycle=cycle,
        residence_iso=res_iso,
        billing_iso=bill_iso,
        billing_state=billing_state,
        ip_country=ip_iso,
        override_base_paise=1000 if tier_key == "qa_live_10" else None,
    )
    breakdown.update({"tier": tier_key, "billing_cycle": cycle, "duration_days": duration_days})
    return breakdown


@app.post("/api/payment/create-order")
def api_create_order(request: Request, payload: Optional[CreateOrderPayload] = Body(default=None)):
    """Creates a Razorpay order for the exact regional/GST total in paise and binds it to user & billing record."""
    user = get_current_user_from_request(request)
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized. Please sign in to upgrade.")

    if not (payload and payload.policies_accepted):
        raise HTTPException(
            status_code=400,
            detail="You must agree to the Terms of Service, Membership, Cancellation & Refund Policy, and Copyright & Usage Policy before proceeding to payment.",
        )

    b_name = (payload.billing_name or user.get("name") or "").strip()
    b_country_iso = _normalize_country_iso(payload.billing_country, default="IN")
    b_state = (payload.billing_state or "").strip()
    b_addr = (payload.billing_address or "").strip()
    b_postal = (payload.billing_postal_code or "").strip()
    b_gstin = (payload.customer_gstin or "").strip().upper() or None

    if not b_name:
        raise HTTPException(status_code=400, detail="Please enter your full name for billing.")
    if not b_country_iso or not b_state:
        raise HTTPException(status_code=400, detail="Please provide your billing country and state/province.")
    if not b_addr or not b_postal:
        raise HTTPException(status_code=400, detail="Please provide your billing address and postal code.")
    if b_gstin and b_country_iso == "IN" and not GSTIN_REGEX.match(b_gstin):
        raise HTTPException(
            status_code=400,
            detail="Invalid GSTIN format. Please enter a valid 15-character GSTIN (e.g. 33ADGPV3799Q1ZG) or leave it blank.",
        )
    if b_country_iso != "IN":
        b_gstin = None

    tier_key, _, _, cycle, duration_days = _resolve_paid_tier(
        payload.tier if payload else "scholar",
        payload.billing_cycle if payload else "monthly",
    )
    if tier_key == "qa_live_10" and user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required for QA live smoke test tier.")
    ip_iso = _derive_ip_country(request)

    conn = get_db()
    try:
        # Student is a proof-gated tier: require curator/admin approval before payment.
        if tier_key == "student":
            row = conn.execute(
                "SELECT verification_status FROM user_subscriptions WHERE user_id = ? LIMIT 1",
                (user["sub"],)
            ).fetchone()
            vstatus = (row[0] if row else None)
            if vstatus != "approved":
                raise HTTPException(
                    status_code=403,
                    detail="Your Student application must be approved by a curator before payment. Please submit your Student ID for review first."
                )

        res_iso = _get_user_country_of_residence(conn, user["sub"])
        tax = _evaluate_country_tax_matrix(
            tier_key=tier_key,
            cycle=cycle,
            residence_iso=res_iso,
            billing_iso=b_country_iso,
            billing_state=b_state,
            ip_country=ip_iso,
            override_base_paise=1000 if tier_key == "qa_live_10" else None,
        )

        # Log immutable policy acceptances before creating payment order
        _record_policy_acceptance(
            conn, user["sub"], user.get("email"), "terms_of_service", "accepted", "membership_checkout",
            request=request,
        )
        _record_policy_acceptance(
            conn, user["sub"], user.get("email"), "membership_refund", "accepted", "membership_checkout",
            request=request,
        )
        _record_policy_acceptance(
            conn, user["sub"], user.get("email"), "copyright_usage", "accepted", "membership_checkout",
            request=request,
        )
        conn.commit()
    finally:
        conn.close()

    order = create_subscription_order(
        amount_inr=tax["total_inr"],
        user_id=user["sub"],
        tier=f"{tax['pricing_region']}_{tier_key}_{cycle}",
        amount_paise=tax["total_paise"],
        extra_notes={
            "sac_code": GST_SAC_CODE,
            "pricing_region": tax["pricing_region"],
            "tax_treatment": tax["tax_treatment"],
            "base_paise": tax["base_paise"],
            "gst_paise": tax["gst_paise"],
            "place_of_supply": f"{b_state}, {b_country_iso}",
            "customer_gstin": b_gstin or "",
        },
    )
    if "error" in order:
        raise HTTPException(status_code=500, detail=order["error"])

    order_id = order.get("id")
    # Persist bound order + immutable regional & tax snapshot
    conn2 = get_db()
    try:
        from datetime import datetime, timezone
        _ensure_payment_orders_table(conn2)
        conn2.execute(
            """
            INSERT INTO payment_orders_invoices (
                order_id, user_id, email, tier, billing_cycle, duration_days,
                sac_code, currency, tax_type,
                base_paise, gst_paise, cgst_paise, sgst_paise, igst_paise, total_paise,
                billing_name, billing_country, billing_state, billing_address, billing_postal_code,
                customer_gstin, status, policy_version, created_at_utc,
                residence_country, ip_country, pricing_region, tax_treatment, validation_status, review_reason
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'created', ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                order_id, user["sub"], user.get("email"), tier_key, cycle, duration_days,
                GST_SAC_CODE, "INR", tax["tax_type"],
                tax["base_paise"], tax["gst_paise"], tax["cgst_paise"], tax["sgst_paise"],
                tax["igst_paise"], tax["total_paise"],
                b_name, b_country_iso, b_state, b_addr, b_postal,
                b_gstin, POLICY_VERSION_CURRENT, datetime.now(timezone.utc).replace(tzinfo=None),
                tax["residence_country"], tax["ip_country"], tax["pricing_region"],
                tax["tax_treatment"], tax["validation_status"], tax["review_reason"],
            ),
        )
        conn2.commit()
    finally:
        conn2.close()

    from config import RAZORPAY_KEY_ID
    return {
        "order_id": order_id,
        "amount": order.get("amount"),
        "currency": order.get("currency"),
        "key_id": RAZORPAY_KEY_ID,
        "tier": tier_key,
        "billing_cycle": cycle,
        "amount_inr": tax["total_inr"],
        "tax_breakdown": tax,
    }

@app.post("/api/payment/verify")
def api_verify_payment(payload: PaymentVerifyRequest, request: Request):
    """
    Verifies Razorpay signature, order binding, amount, currency & status idempotently,
    activates membership, records GST invoice number, and emails the GST Tax Invoice.
    """
    from datetime import datetime, timedelta, timezone
    from razorpay_service import fetch_payment_details

    user = get_current_user_from_request(request)
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")

    is_valid = verify_payment_signature(
        payload.razorpay_payment_id,
        payload.razorpay_order_id,
        payload.razorpay_signature
    )

    if not is_valid:
        raise HTTPException(status_code=400, detail="Invalid payment signature")

    user_id = user["sub"]
    now_utc = datetime.now(timezone.utc)

    conn = get_db()
    try:
        _ensure_payment_orders_table(conn)
        ord_row = conn.execute(
            """
            SELECT order_id, invoice_number, user_id, email, tier, billing_cycle, duration_days,
                   sac_code, currency, tax_type, base_paise, gst_paise, cgst_paise, sgst_paise,
                   igst_paise, total_paise, billing_name, billing_country, billing_state,
                   billing_address, billing_postal_code, customer_gstin, status, razorpay_payment_id
            FROM payment_orders_invoices
            WHERE order_id = ? LIMIT 1;
            """,
            (payload.razorpay_order_id,),
        ).fetchone()

        if ord_row:
            if str(ord_row[2]) != str(user_id):
                raise HTTPException(status_code=403, detail="Order does not belong to the signed-in account.")
            # Idempotency: if already verified & paid, return success without double-activating
            if ord_row[22] == "paid":
                return {
                    "status": "success",
                    "idempotent": True,
                    "invoice_number": ord_row[1],
                    "tier": ord_row[4],
                    "billing_cycle": ord_row[5],
                    "amount_inr": float(Decimal(ord_row[15]) / Decimal("100")),
                    "message": f"Payment already confirmed (Invoice {ord_row[1]}). Your membership is active.",
                }
            tier_key = ord_row[4]
            cycle = ord_row[5]
            duration_days = int(ord_row[6])
            expected_paise = int(ord_row[15])
            expected_currency = ord_row[8] or "INR"
        else:
            tier_key, price_key, default_price, cycle, duration_days = _resolve_paid_tier(payload.tier, payload.billing_cycle)
            price_raw = get_param(conn, price_key, str(default_price))
            try:
                base_inr = float(price_raw)
            except Exception:
                base_inr = default_price
            fallback_tax = _compute_gst_breakdown(base_inr)
            expected_paise = fallback_tax["total_paise"]
            expected_currency = "INR"

        # Strictly confirm captured status, amount, currency & order binding from Razorpay
        rzp_payment = fetch_payment_details(payload.razorpay_payment_id)
        if not rzp_payment:
            raise HTTPException(
                status_code=400,
                detail="Unable to confirm payment record with Razorpay. Please try again or contact support.",
            )
        if rzp_payment.get("order_id") and rzp_payment.get("order_id") != payload.razorpay_order_id:
            raise HTTPException(status_code=400, detail="Payment order mismatch.")
        if rzp_payment.get("amount") is not None and int(rzp_payment.get("amount")) != expected_paise:
            raise HTTPException(status_code=400, detail="Paid amount does not match expected order total.")
        if rzp_payment.get("currency") and str(rzp_payment.get("currency")).upper() != expected_currency:
            raise HTTPException(status_code=400, detail="Payment currency mismatch.")
        if rzp_payment.get("status") not in {"captured", "authorized"}:
            raise HTTPException(status_code=400, detail=f"Payment is not captured (status: {rzp_payment.get('status')}).")

        amount_inr = float(Decimal(expected_paise) / Decimal("100"))
        next_billing_dt = now_utc + timedelta(days=duration_days)
        invoice_number = f"FMM-INV-{now_utc.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        issued_doc = None

        if ord_row:
            conn.execute(
                """
                UPDATE payment_orders_invoices
                SET status = 'paid', razorpay_payment_id = ?, invoice_number = ?, paid_at_utc = ?
                WHERE order_id = ?;
                """,
                (payload.razorpay_payment_id, invoice_number, now_utc.replace(tzinfo=None), payload.razorpay_order_id),
            )
            try:
                _billing_service.ensure_billing_schema(conn)
                issued_doc = _billing_service.issue_or_get_invoice_document(
                    conn, payload.razorpay_order_id, actor="system:payment_verify"
                )
                if issued_doc and issued_doc.get("document_number"):
                    invoice_number = issued_doc["document_number"]
            except Exception as _doc_err:
                print(f"[billing] invoice issuance warning: {_doc_err}")

        _ensure_student_workflow_columns(conn)
        sub_id = f"sub_{uuid.uuid4().hex[:12]}"
        res = conn.execute("SELECT id FROM user_subscriptions WHERE user_id = ?", (user_id,)).fetchone()
        if res:
            conn.execute("""
                UPDATE user_subscriptions 
                SET tier = ?, status = 'active', payment_method = 'razorpay', 
                    verification_status = 'approved', billing_cycle = ?,
                    last_payment_date = CURRENT_TIMESTAMP, 
                    next_billing_date = ?,
                    amount_inr = ?,
                    payment_due_at = NULL,
                    dormant_at = NULL
                WHERE user_id = ?
            """, (tier_key, cycle, next_billing_dt, amount_inr, user_id))
        else:
            conn.execute("""
                INSERT INTO user_subscriptions 
                (id, user_id, tier, status, billing_cycle, amount_inr, payment_method, verification_status, last_payment_date, next_billing_date) 
                VALUES (?, ?, ?, 'active', ?, ?, 'razorpay', 'approved', CURRENT_TIMESTAMP, ?)
            """, (sub_id, user_id, tier_key, cycle, amount_inr, next_billing_dt))
        if tier_key == "student":
            try:
                conn.execute(
                    "UPDATE archive_registrations SET status = 'active' WHERE user_id = ? AND access_type = 'student';",
                    (user_id,),
                )
            except Exception:
                pass
        conn.commit()

        tier_label = "Student Scholar" if tier_key == "student" else ("Admin Live Smoke Test" if tier_key == "qa_live_10" else "Scholar Pro")
        invoice_data = None
        if ord_row:
            _bcfg = _billing_service.get_active_billing_settings(conn)
            invoice_data = {
                "invoice_number": invoice_number,
                "invoice_date": now_utc.strftime("%d %b %Y"),
                "order_id": payload.razorpay_order_id,
                "payment_id": payload.razorpay_payment_id,
                "valid_from": now_utc.strftime("%d %b %Y"),
                "valid_until": next_billing_dt.strftime("%d %b %Y"),
                "sac_code": ord_row[7],
                "gst_rate_pct": float(_bcfg.get("gst_rate_pct") or 18),
                "supplier_legal_name": _bcfg.get("legal_name"),
                "supplier_address": _bcfg.get("registered_address"),
                "supplier_gstin": _bcfg.get("supplier_gstin"),
                "tax_type": ord_row[9],
                "base_inr": float(Decimal(ord_row[10]) / Decimal("100")),
                "gst_inr": float(Decimal(ord_row[11]) / Decimal("100")),
                "cgst_inr": float(Decimal(ord_row[12]) / Decimal("100")),
                "sgst_inr": float(Decimal(ord_row[13]) / Decimal("100")),
                "igst_inr": float(Decimal(ord_row[14]) / Decimal("100")),
                "total_inr": amount_inr,
                "place_of_supply": f"{ord_row[18]}, {ord_row[17]}",
                "billing_address": f"{ord_row[19]}, {ord_row[18]} - {ord_row[20]}, {ord_row[17]}",
                "customer_gstin": ord_row[21],
            }
        if user.get("email"):
            send_payment_receipt(
                user["email"],
                (ord_row[16] if ord_row and ord_row[16] else user.get("name") or "Scholar"),
                f"{tier_label} ({cycle.title()})",
                amount_inr,
                invoice_data=invoice_data,
            )
        return {
            "status": "success",
            "invoice_number": invoice_number,
            "tier": tier_key,
            "billing_cycle": cycle,
            "amount_inr": amount_inr,
            "valid_until": next_billing_dt.strftime("%d %b %Y"),
            "message": f"Payment confirmed! Invoice {invoice_number} emailed. Your {tier_label} ({cycle.title()}) membership is active until {next_billing_dt.strftime('%d %b %Y')}."
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.post("/api/payment/webhook")
async def api_razorpay_webhook(request: Request):
    """
    Server-to-server Razorpay Webhook handler (HMAC-SHA256 verified via X-Razorpay-Signature).
    Handles `payment.captured` and `order.paid` idempotently for both Membership orders
    and On-Demand PDF orders so payments always unlock even if the buyer closes their browser.
    """
    import hashlib
    import hmac
    from datetime import datetime, timedelta, timezone
    from config import RAZORPAY_WEBHOOK_SECRET

    secret = (RAZORPAY_WEBHOOK_SECRET or os.environ.get("RAZORPAY_WEBHOOK_SECRET", "")).strip()
    if not secret:
        raise HTTPException(status_code=503, detail="Razorpay webhook secret not configured.")

    raw_body = await request.body()
    sig_header = (request.headers.get("X-Razorpay-Signature") or "").strip()
    if not sig_header:
        raise HTTPException(status_code=400, detail="Missing X-Razorpay-Signature header.")

    expected_sig = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected_sig, sig_header):
        raise HTTPException(status_code=400, detail="Invalid webhook signature.")

    try:
        event_data = json.loads(raw_body.decode("utf-8"))
    except Exception:
        raise HTTPException(status_code=400, detail="Malformed webhook JSON payload.")

    event_name = (event_data.get("event") or "").strip()
    event_id = (request.headers.get("X-Razorpay-Event-Id") or "").strip() or hashlib.sha256(raw_body).hexdigest()[:32]
    pay_entity = ((event_data.get("payload") or {}).get("payment") or {}).get("entity") or {}
    ord_entity = ((event_data.get("payload") or {}).get("order") or {}).get("entity") or {}
    order_id = str(pay_entity.get("order_id") or ord_entity.get("id") or "").strip()
    payment_id = str(pay_entity.get("id") or "").strip()

    now_utc = datetime.now(timezone.utc)
    conn = get_db()
    try:
        _ensure_payment_orders_table(conn)
        _billing_service.ensure_billing_schema(conn)

        # Deduplicate webhook deliveries by event_id (BIL-043)
        dup_wh = conn.execute(
            "SELECT event_id, status FROM billing_webhook_events WHERE event_id = ? LIMIT 1",
            (event_id,),
        ).fetchone()
        if dup_wh:
            return {"status": "ok", "idempotent": True, "duplicate_event": True, "event_id": event_id, "order_id": order_id}

        conn.execute(
            """
            INSERT INTO billing_webhook_events (
                event_id, event_type, order_id, payment_id, environment, status, payload_json
            ) VALUES (?, ?, ?, ?, 'live', 'received', ?)
            """,
            (event_id, event_name, order_id or None, payment_id or None, raw_body.decode("utf-8", errors="replace")[:12000]),
        )

        # Record payment attempt for auditability
        if order_id and payment_id:
            fail_reason = " ".join(filter(None, [str(pay_entity.get("error_code") or ""), str(pay_entity.get("error_description") or "")])) or None
            conn.execute(
                """
                INSERT INTO billing_payment_attempts (
                    attempt_id, order_id, provider_payment_id, status, method, amount_paise, failure_reason, environment
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'live')
                """,
                (
                    f"att_{uuid.uuid4().hex[:12]}",
                    order_id,
                    payment_id,
                    str(pay_entity.get("status") or event_name),
                    str(pay_entity.get("method") or ""),
                    int(pay_entity.get("amount") or 0),
                    fail_reason,
                ),
            )

        # Additive Razorpay subscription.* webhook dispatch (preserves one-time & On-Demand handlers untouched)
        if event_name.startswith("subscription."):
            sub_res = _subscription_service.process_subscription_webhook_event(conn, event_name, event_data)
            conn.execute(
                "UPDATE billing_webhook_events SET status = 'processed', processed_at = CURRENT_TIMESTAMP WHERE event_id = ?",
                (event_id,),
            )
            conn.commit()
            return {"status": "ok", "handled": "subscription", "event": event_name, "result": sub_res}

        if event_name not in ("payment.captured", "order.paid"):
            # Out-of-order safety: never downgrade a paid order on late failed/authorized events (BIL-044)
            if event_name == "payment.failed" and order_id:
                conn.execute(
                    "UPDATE payment_orders_invoices SET status = 'failed' WHERE order_id = ? AND status NOT IN ('paid', 'refunded')",
                    (order_id,),
                )
            conn.execute(
                "UPDATE billing_webhook_events SET status = 'ignored', processed_at = CURRENT_TIMESTAMP WHERE event_id = ?",
                (event_id,),
            )
            conn.commit()
            return {"status": "ignored", "event": event_name, "event_id": event_id}

        if not order_id:
            conn.execute(
                "UPDATE billing_webhook_events SET status = 'ignored', processed_at = CURRENT_TIMESTAMP WHERE event_id = ?",
                (event_id,),
            )
            conn.commit()
            return {"status": "ignored", "reason": "no_order_id", "event_id": event_id}

        ord_row = conn.execute(
            """
            SELECT order_id, invoice_number, user_id, email, tier, billing_cycle, duration_days,
                   sac_code, tax_type, base_paise, gst_paise, cgst_paise, sgst_paise, igst_paise,
                   total_paise, billing_name, billing_country, billing_state, billing_address,
                   billing_postal_code, customer_gstin, status
            FROM payment_orders_invoices
            WHERE order_id = ? LIMIT 1;
            """,
            (order_id,),
        ).fetchone()
        if ord_row:
            if ord_row[21] == "paid":
                conn.execute(
                    "UPDATE billing_webhook_events SET status = 'duplicate_already_paid', processed_at = CURRENT_TIMESTAMP WHERE event_id = ?",
                    (event_id,),
                )
                conn.commit()
                return {"status": "ok", "handled": "membership", "idempotent": True, "order_id": order_id}
            user_id = ord_row[2]
            ord_email = ord_row[3]
            tier_key = ord_row[4]
            cycle = ord_row[5]
            duration_days = int(ord_row[6] or 30)
            amount_inr = float(Decimal(int(ord_row[14] or 0)) / Decimal("100"))
            next_billing_dt = now_utc + timedelta(days=duration_days)
            invoice_number = ord_row[1] or f"FMM-INV-{now_utc.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
            conn.execute(
                """
                UPDATE payment_orders_invoices
                SET status = 'paid', razorpay_payment_id = COALESCE(NULLIF(?, ''), razorpay_payment_id),
                    invoice_number = ?, paid_at_utc = ?
                WHERE order_id = ?;
                """,
                (payment_id, invoice_number, now_utc.replace(tzinfo=None), order_id),
            )
            try:
                issued_doc = _billing_service.issue_or_get_invoice_document(conn, order_id, actor="system:webhook")
                if issued_doc and issued_doc.get("doc_number"):
                    invoice_number = issued_doc["doc_number"]
            except Exception as _doc_err:
                print(f"[billing] webhook invoice issuance warning: {_doc_err}")
            conn.execute(
                "UPDATE billing_webhook_events SET status = 'processed', processed_at = CURRENT_TIMESTAMP WHERE event_id = ?",
                (event_id,),
            )
            _ensure_student_workflow_columns(conn)
            sub_row = conn.execute("SELECT id FROM user_subscriptions WHERE user_id = ? LIMIT 1;", (user_id,)).fetchone()
            if sub_row:
                conn.execute(
                    """
                    UPDATE user_subscriptions
                    SET tier = ?, status = 'active', payment_method = 'razorpay',
                        verification_status = 'approved', billing_cycle = ?,
                        last_payment_date = CURRENT_TIMESTAMP, next_billing_date = ?, amount_inr = ?
                    WHERE user_id = ?;
                    """,
                    (tier_key, cycle, next_billing_dt.replace(tzinfo=None), amount_inr, user_id),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO user_subscriptions (
                        id, user_id, tier, status, billing_cycle, amount_inr, payment_method,
                        verification_status, last_payment_date, next_billing_date, created_at
                    ) VALUES (?, ?, ?, 'active', ?, ?, 'razorpay', 'approved', CURRENT_TIMESTAMP, ?, CURRENT_TIMESTAMP);
                    """,
                    (f"sub_{uuid.uuid4().hex[:12]}", user_id, tier_key, cycle, amount_inr, next_billing_dt.replace(tzinfo=None)),
                )
            conn.commit()
            if ord_email:
                _bcfg = _billing_service.get_active_billing_settings(conn)
                tier_label = "Student Scholar" if tier_key == "student" else ("Admin Live Smoke Test" if tier_key == "qa_live_10" else "Scholar Pro")
                invoice_data = {
                    "invoice_number": invoice_number,
                    "invoice_date": now_utc.strftime("%d %b %Y"),
                    "order_id": order_id,
                    "payment_id": payment_id,
                    "valid_from": now_utc.strftime("%d %b %Y"),
                    "valid_until": next_billing_dt.strftime("%d %b %Y"),
                    "sac_code": ord_row[7],
                    "gst_rate_pct": float(_bcfg.get("gst_rate_pct") or 18),
                    "supplier_legal_name": _bcfg.get("legal_name"),
                    "supplier_address": _bcfg.get("registered_address"),
                    "supplier_gstin": _bcfg.get("supplier_gstin"),
                    "tax_type": ord_row[8],
                    "base_inr": float(Decimal(int(ord_row[9] or 0)) / Decimal("100")),
                    "gst_inr": float(Decimal(int(ord_row[10] or 0)) / Decimal("100")),
                    "cgst_inr": float(Decimal(int(ord_row[11] or 0)) / Decimal("100")),
                    "sgst_inr": float(Decimal(int(ord_row[12] or 0)) / Decimal("100")),
                    "igst_inr": float(Decimal(int(ord_row[13] or 0)) / Decimal("100")),
                    "total_inr": amount_inr,
                    "place_of_supply": f"{ord_row[17]}, {ord_row[16]}",
                    "billing_address": f"{ord_row[18]}, {ord_row[17]} - {ord_row[19]}, {ord_row[16]}",
                    "customer_gstin": ord_row[20],
                }
                send_payment_receipt(
                    ord_email,
                    ord_row[15] or "Scholar",
                    f"{tier_label} ({cycle.title()})",
                    amount_inr,
                    invoice_data=invoice_data,
                )
            return {"status": "ok", "handled": "membership", "order_id": order_id, "invoice_number": invoice_number}

        try:
            od_row = conn.execute(
                "SELECT id, status FROM ondemand_pdf_orders WHERE razorpay_order_id = ? LIMIT 1;",
                (order_id,),
            ).fetchone()
            if od_row:
                if od_row[1] == "paid":
                    return {"status": "ok", "handled": "ondemand_pdf", "idempotent": True, "order_id": order_id}
                conn.execute(
                    """
                    UPDATE ondemand_pdf_orders
                    SET status = 'paid', razorpay_payment_id = COALESCE(NULLIF(?, ''), razorpay_payment_id),
                        paid_at = CURRENT_TIMESTAMP
                    WHERE id = ?;
                    """,
                    (payment_id, od_row[0]),
                )
                conn.commit()
                return {"status": "ok", "handled": "ondemand_pdf", "order_id": order_id}
        except Exception:
            pass

        return {"status": "ok", "handled": "unmatched", "order_id": order_id}
    finally:
        conn.close()


# ----------------------------------------------------------------------------
# 1. SCHOLAR SEARCH & DISCOVERY ENDPOINTS
# ----------------------------------------------------------------------------

_TAXONOMY_LOOKUP_CACHE: Optional[Tuple[float, Dict[str, Any]]] = None


@app.get("/api/taxonomy/lookup")
def api_taxonomy_lookup(response: Response):
    """Returns active controlled taxonomy terms & alias lookup for direct tag-to-Relevance-Map URL resolution (5-min TTL cache)."""
    global _TAXONOMY_LOOKUP_CACHE
    import time as _t
    now = _t.monotonic()
    response.headers["Cache-Control"] = "public, max-age=300, stale-while-revalidate=600"
    if _TAXONOMY_LOOKUP_CACHE and (now - _TAXONOMY_LOOKUP_CACHE[0]) < 300.0:
        return _TAXONOMY_LOOKUP_CACHE[1]
    from embedding_service import strip_diacritics
    conn = get_db()
    try:
        rows = conn.execute("""
            SELECT t.id, t.canonical_name, COALESCE(t.iast_name, '')
            FROM taxonomy_terms t
            WHERE COALESCE(t.is_active, TRUE) = TRUE;
        """).fetchall()
        by_name: Dict[str, Dict[str, str]] = {}
        by_id: Dict[str, str] = {}
        for tid, cname, iast in rows:
            if not cname:
                continue
            by_id[tid] = cname
            entry = {"term_id": tid, "name": cname}
            by_name[cname.strip().lower()] = entry
            asc = strip_diacritics(cname).strip().lower()
            if asc and asc not in by_name:
                by_name[asc] = entry
            if iast:
                ia_l = iast.strip().lower()
                if ia_l not in by_name:
                    by_name[ia_l] = entry
        payload = {"by_name": by_name, "by_id": by_id}
        _TAXONOMY_LOOKUP_CACHE = (now, payload)
        return payload
    finally:
        conn.close()


@app.get("/api/search")
def api_search(
    request: Request,
    q: Optional[str] = Query(None, description="Scholar query"),
    series_id: Optional[int] = Query(None, description="Series ID filter"),
    divinity: Optional[str] = Query(None, description="Divinity filter"),
    element: Optional[str] = Query(None, description="Iconographic element filter"),
    subject_group: Optional[str] = Query(None, description="Controlled taxonomy group code filter"),
    textual_source: Optional[str] = Query(None, description="Bibliographic / textual source filter"),
    taxonomy_ids: Optional[str] = Query(None, description="Comma-separated approved taxonomy IDs"),
    access_level: Optional[str] = Query(None, description="Access level: public, member_only, all"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0)
):
    from database import log_behavior
    _check_rate_limit(request, "search", max_requests=120, window_seconds=60)
    user = get_current_user_from_request(request)
    user_role = (user.get("role") if user else "guest") or "guest"
    user_id = user.get("sub") if user else None
    can_access_all = (user_role in ["admin", "curator"]) or bool(user_id and check_active_subscription(user_id))
    parsed_tax_ids = [t.strip() for t in (taxonomy_ids or "").split(",") if t.strip()] or None
    log_behavior(
        user_id=user_id,
        event_type="search_query",
        payload=f"q={q}&series={series_id}&divinity={divinity}&taxonomy_ids={taxonomy_ids}&subject_group={subject_group}",
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent")
    )
    res = core_hybrid_search(
        query=q,
        series_id=series_id,
        divinity=divinity,
        element=element,
        subject_group=subject_group,
        textual_source=textual_source,
        access_level=access_level,
        taxonomy_ids=parsed_tax_ids,
        can_access_all=can_access_all,
        limit=limit,
        offset=offset,
    )
    if isinstance(res, dict) and q and (series_id is None or int(series_id) == 5):
        try:
            from mythics_profile_service import evaluate_mythics_query
            _mconn = get_db()
            try:
                mythics_eval = evaluate_mythics_query(_mconn, q)
                blocked_reason = mythics_eval.get("blocked_assertion")
                boosted_plates = mythics_eval.get("boosted_plates") or []
                if blocked_reason:
                    res["exact_relationship_match"] = False
                    res["assertion_notice"] = blocked_reason
                    if isinstance(res.get("results"), list):
                        res["results"] = [
                            it for it in res["results"]
                            if int(it.get("series_id") or 0) != 5
                        ]
                        res["total"] = len(res["results"])
                    if isinstance(res.get("map_nodes"), list):
                        res["map_nodes"] = [
                            it for it in res["map_nodes"]
                            if int(it.get("series_id") or 0) != 5
                        ]
                elif boosted_plates:
                    existing_by_pid = {}
                    for it in (res.get("results") or []):
                        mpid = it.get("matched_plate_id")
                        if mpid:
                            existing_by_pid[str(mpid)] = it
                        for sl in (it.get("slides") or []):
                            if sl.get("slide_id"):
                                existing_by_pid[str(sl["slide_id"])] = it
                    existing_map_pids = {
                        str(n.get("plate_id") or "") for n in (res.get("map_nodes") or [])
                    }
                    from gitd_profile_service import normalize_plate_label_for_display
                    from urllib.parse import quote as _m_url_quote
                    for bp in boosted_plates:
                        bp_sid = str(bp["slide_id"])
                        bp_score = float(bp["score"])
                        bp_tier = bp["tier"]
                        bp_ev = bp["evidence"]
                        if bp_sid in existing_by_pid:
                            item = existing_by_pid[bp_sid]
                            item["affinity_score"] = max(float(item.get("affinity_score") or 0), bp_score)
                            item["rank_score"] = max(float(item.get("rank_score") or 0), bp_score + (6.0 if bp_tier == "Primary" else 0.0))
                            item["mythics_tier"] = bp_tier
                            item["mythics_evidence"] = bp_ev
                            cues = list(item.get("match_cues") or [])
                            if bp_ev not in cues:
                                cues.insert(0, bp_ev)
                            item["match_cues"] = cues[:4]
                        else:
                            row = _mconn.execute(
                                """
                                SELECT s.id, s.slug, s.title, s.subtitle, s.study_number,
                                       ser.id, ser.name, s.access_level, s.cover_image_url, s.total_slides, s.summary_markdown,
                                       sl.id, sl.slide_number, sl.slide_title, sl.image_url, sl.caption,
                                       COALESCE(sl.extracted_ocr_text, sl.cleaned_text, ''), COALESCE(sl.is_public, FALSE), sl.iconographic_tags
                                FROM study_slides sl
                                JOIN studies s ON s.id = sl.study_id
                                JOIN series ser ON ser.id = s.series_id
                                WHERE sl.id = ? LIMIT 1;
                                """,
                                (bp_sid,),
                            ).fetchone()
                            if not row:
                                continue
                            (st_id, slug, st_title, st_sub, st_num, ser_id_r, ser_name_r, acc_lvl,
                             cover_img, tot_slides, summary, sl_id, sl_num, sl_title, sl_img,
                             sl_cap, sl_pt, sl_pub, sl_tags_raw) = row
                            if access_level == "public" and not sl_pub:
                                continue
                            if access_level == "member_only" and sl_pub:
                                continue
                            can_view = bool(sl_pub or can_access_all)
                            try:
                                sl_tags = json.loads(sl_tags_raw) if isinstance(sl_tags_raw, str) and sl_tags_raw.startswith("[") else []
                            except Exception:
                                sl_tags = []
                            disp_study_num = normalize_plate_label_for_display(st_num)
                            needs_sub = acc_lvl in ("scholar_tier", "premium", "member_only")
                            new_item = {
                                "study_id": st_id,
                                "slug": slug,
                                "title": st_title,
                                "subtitle": st_sub,
                                "study_number": disp_study_num,
                                "series_id": ser_id_r,
                                "series_name": ser_name_r,
                                "access_level": acc_lvl,
                                "cover_image_url": cover_img,
                                "total_slides": tot_slides or 1,
                                "summary_markdown": summary,
                                "affinity_score": bp_score,
                                "confidence_score": 96.0 if bp_tier == "Primary" else 84.0,
                                "rank_score": bp_score + (6.0 if bp_tier == "Primary" else 0.0),
                                "match_cues": [bp_ev],
                                "matched_in": ["mythics_structured", "plate_text"],
                                "approved_tags": sl_tags[:6],
                                "requires_subscription": needs_sub,
                                "matched_corpus_snippet": bp_ev,
                                "matched_slide_number": int(sl_num or 1),
                                "matched_plate_id": sl_id,
                                "matching_plates_count": 1,
                                "matching_plates": [{
                                    "plate_id": sl_id,
                                    "slide_number": int(sl_num or 1),
                                    "score": bp_score,
                                    "matched_in": ["mythics_structured"],
                                    "snippet": bp_ev,
                                    "is_public": bool(sl_pub),
                                }],
                                "is_lexicon_filtered": False,
                                "mythics_tier": bp_tier,
                                "mythics_evidence": bp_ev,
                                "slides": [{
                                    "slide_id": sl_id,
                                    "slide_number": int(sl_num or 1),
                                    "slide_title": sl_title,
                                    "image_url": sl_img,
                                    "caption": sl_cap if can_view else "Member-only archival plate.",
                                    "cleaned_text": sl_pt if can_view else "",
                                    "is_public": bool(sl_pub),
                                    "can_access": can_view,
                                    "locked": not can_view,
                                    "tags": sl_tags,
                                    "has_term_hit": True,
                                    "hit_kind": "mythics_structured",
                                    "hit_detail": bp_ev,
                                    "snippet": bp_ev,
                                    "matched_snippet": bp_ev,
                                }],
                            }
                            if not isinstance(res.get("results"), list):
                                res["results"] = []
                            res["results"].append(new_item)
                            if bp_sid not in existing_map_pids:
                                if not isinstance(res.get("map_nodes"), list):
                                    res["map_nodes"] = []
                                res["map_nodes"].append({
                                    "plate_id": sl_id,
                                    "study_id": st_id,
                                    "series_id": ser_id_r,
                                    "series_name": ser_name_r,
                                    "title": sl_title or st_title,
                                    "plate_badge": disp_study_num,
                                    "thumbnail_url": sl_img if can_view else None,
                                    "image_url": sl_img if can_view else None,
                                    "is_public": bool(sl_pub),
                                    "can_access": can_view,
                                    "locked": not can_view,
                                    "relevance_level": bp_tier,
                                    "relevance_score": bp_score,
                                    "match_cue": bp_ev,
                                    "snippet": bp_ev,
                                    "deep_link": f"/#plate/{sl_id}?highlight={_m_url_quote(q)}",
                                })
                    if isinstance(res.get("results"), list):
                        res["results"].sort(
                            key=lambda x: (
                                1 if x.get("mythics_tier") == "Primary" else 0,
                                float(x.get("rank_score") or 0),
                                float(x.get("affinity_score") or 0),
                            ),
                            reverse=True,
                        )
                        res["total"] = len(res["results"])
            finally:
                _mconn.close()
        except Exception as _me:
            print(f"[MYTHICS_V1 Search Integration] warning: {_me}")

    if user_role != "admin" and isinstance(res, dict):
        try:
            _vconn = get_db()
            try:
                dis_series = {
                    int(r[0]) for r in _vconn.execute("SELECT id FROM series WHERE COALESCE(is_enabled, TRUE) = FALSE;").fetchall()
                }
                dis_plates = {
                    str(r[0]) for r in _vconn.execute(
                        "SELECT sl.id FROM study_slides sl JOIN studies st ON st.id = sl.study_id LEFT JOIN series ser ON ser.id = st.series_id "
                        "WHERE COALESCE(sl.is_enabled, TRUE) = FALSE OR COALESCE(ser.is_enabled, TRUE) = FALSE;"
                    ).fetchall()
                }
            finally:
                _vconn.close()
            if dis_series or dis_plates:
                def _is_visible_item(it):
                    pid = str(it.get("plate_id") or it.get("id") or "")
                    sid = it.get("series_id")
                    if pid and pid in dis_plates:
                        return False
                    if sid is not None and int(sid) in dis_series:
                        return False
                    return True
                if isinstance(res.get("results"), list):
                    res["results"] = [it for it in res["results"] if _is_visible_item(it)]
                    res["total"] = len(res["results"])
                if isinstance(res.get("map_nodes"), list):
                    res["map_nodes"] = [it for it in res["map_nodes"] if _is_visible_item(it)]
        except Exception as _ve:
            print(f"[Search Visibility Filter] warning: {_ve}")
    return res


class SearchClickPayload(BaseModel):
    query: Optional[str] = None
    study_id: Optional[str] = None
    plate_id: Optional[str] = None


@app.post("/api/search/click")
def api_record_search_click(payload: SearchClickPayload):
    """Records anonymised search result click-through for Section 15 Search Analytics."""
    conn = get_db()
    try:
        q_clean = (payload.query or "").strip().lower()
        row = conn.execute(
            "SELECT id FROM search_analytics WHERE LOWER(COALESCE(query_raw, '')) = ? ORDER BY created_at DESC LIMIT 1;",
            (q_clean,),
        ).fetchone()
        if row:
            conn.execute(
                "UPDATE search_analytics SET clicked_study_id = ?, clicked_plate_id = ? WHERE id = ?;",
                (payload.study_id, payload.plate_id, row[0]),
            )
        else:
            conn.execute(
                """
                INSERT INTO search_analytics (id, query_raw, query_normalized, result_count, clicked_study_id, clicked_plate_id)
                VALUES (?, ?, ?, 1, ?, ?);
                """,
                (f"sa_{uuid.uuid4().hex[:14]}", payload.query, q_clean, payload.study_id, payload.plate_id),
            )
        conn.commit()
        return {"status": "ok"}
    except Exception:
        return {"status": "ignored"}
    finally:
        conn.close()


class PlateTagReviewDecision(BaseModel):
    term_id: str
    review_status: str  # Approved | Rejected | Suggested
    relevance_level: Optional[str] = None  # Primary | Material | Supporting | Incidental
    evidence_text: Optional[str] = None
    evidence_type: Optional[str] = None


class PlateTagReviewBatchPayload(BaseModel):
    decisions: List[PlateTagReviewDecision]


@app.get("/api/admin/plates/{plate_id}/tag-review")
def api_admin_get_plate_tag_review(plate_id: str, request: Request):
    """Returns evidence-backed candidate & approved tags for the Section 8 Review Suggested Tags UI."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ("admin", "curator"):
        raise HTTPException(status_code=403, detail="Admin or curator privileges required.")
    conn = get_db()
    try:
        ensure_core_search_schema(conn)
        pl = conn.execute("""
            SELECT sl.id, sl.study_id, sl.slide_title, sl.image_url, COALESCE(sl.plate_text, sl.extracted_ocr_text, ''),
                   ser.name, st.study_number
            FROM study_slides sl
            JOIN studies st ON st.id = sl.study_id
            LEFT JOIN series ser ON ser.id = st.series_id
            WHERE sl.id = ? LIMIT 1;
        """, (plate_id,)).fetchone()
        if not pl:
            raise HTTPException(status_code=404, detail="Plate not found.")

        rows = conn.execute("""
            SELECT pt.id, pt.term_id, t.canonical_name, tt.name AS category,
                   pt.relevance_level, pt.evidence_type, pt.evidence_text,
                   pt.confidence_score, pt.review_status, pt.reviewed_at
            FROM plate_taxonomy pt
            JOIN taxonomy_terms t ON t.id = pt.term_id
            JOIN taxonomy_types tt ON tt.id = t.taxonomy_type_id
            WHERE pt.plate_id = ?
            ORDER BY CASE pt.relevance_level WHEN 'Primary' THEN 1 WHEN 'Material' THEN 2 WHEN 'Supporting' THEN 3 ELSE 4 END,
                     t.canonical_name ASC;
        """, (plate_id,)).fetchall()

        tags = [
            {
                "id": r[0],
                "term_id": r[1],
                "candidate": r[2],
                "category": r[3],
                "relevance_level": r[4],
                "evidence_type": r[5],
                "evidence_text": r[6] or "",
                "confidence_score": float(r[7] or 0.9),
                "review_status": r[8],
                "reviewed_at": r[9].isoformat() if hasattr(r[9], "isoformat") else str(r[9] or ""),
            }
            for r in rows
        ]
        return {
            "plate": {
                "id": pl[0],
                "study_id": pl[1],
                "title": pl[2],
                "image_url": pl[3],
                "plate_text": pl[4],
                "series_name": pl[5],
                "study_number": pl[6],
            },
            "tags": tags,
        }
    finally:
        conn.close()


@app.post("/api/admin/plates/{plate_id}/tag-review")
def api_admin_save_plate_tag_review(plate_id: str, payload: PlateTagReviewBatchPayload, request: Request):
    """Approves, rejects, or adds evidence-backed plate tags and immediately re-indexes search_documents."""
    from datetime import datetime, timezone
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ("admin", "curator"):
        raise HTTPException(status_code=403, detail="Admin or curator privileges required.")
    conn = get_db()
    try:
        ensure_core_search_schema(conn)
        pl = conn.execute("SELECT id, study_id FROM study_slides WHERE id = ? LIMIT 1;", (plate_id,)).fetchone()
        if not pl:
            raise HTTPException(status_code=404, detail="Plate not found.")
        study_id = pl[1]
        now_utc = datetime.now(timezone.utc).replace(tzinfo=None)

        updated = 0
        for d in payload.decisions:
            st = d.review_status.strip().capitalize()
            if st not in ("Approved", "Rejected", "Suggested"):
                st = "Suggested"
            rl = (d.relevance_level or "Material").strip().capitalize()
            if rl not in ("Primary", "Material", "Supporting", "Incidental"):
                rl = "Material"
            ev_type = (d.evidence_type or "Text").strip().capitalize()
            existing = conn.execute(
                "SELECT id FROM plate_taxonomy WHERE plate_id = ? AND term_id = ? LIMIT 1;",
                (plate_id, d.term_id),
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE plate_taxonomy
                    SET review_status = ?, relevance_level = ?,
                        evidence_text = COALESCE(?, evidence_text),
                        reviewed_at = ?
                    WHERE id = ?;
                    """,
                    (st, rl, d.evidence_text, now_utc, existing[0]),
                )
            else:
                pt_id = f"pt_{plate_id}_{d.term_id}"[:64]
                conn.execute(
                    """
                    INSERT INTO plate_taxonomy (
                        id, plate_id, study_id, term_id, relevance_level,
                        evidence_type, evidence_text, confidence_score,
                        review_status, reviewed_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, 0.95, ?, ?);
                    """,
                    (pt_id, plate_id, study_id, d.term_id, rl, ev_type, d.evidence_text or "Curator approved", st, now_utc),
                )
            updated += 1

        # Immediately re-index search_documents so changes reflect live in search!
        reindex_plate_search_document(conn, plate_id)
        conn.commit()
        return {"status": "success", "plate_id": plate_id, "updated_tags": updated, "reindexed": True}
    finally:
        conn.close()


@app.get("/api/admin/search-analytics")
def api_admin_search_analytics(request: Request):
    """Returns Section 15 anonymised search analytics metrics for the Administrator Dashboard."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ("admin", "curator"):
        raise HTTPException(status_code=403, detail="Admin or curator privileges required.")
    conn = get_db()
    try:
        ensure_core_search_schema(conn)
        totals = conn.execute("""
            SELECT COUNT(*),
                   SUM(CASE WHEN zero_results THEN 1 ELSE 0 END),
                   SUM(CASE WHEN clicked_study_id IS NOT NULL THEN 1 ELSE 0 END),
                   COALESCE(AVG(latency_ms), 0)
            FROM search_analytics;
        """).fetchone()

        frequent = conn.execute("""
            SELECT query_normalized, COUNT(*) AS cnt, ROUND(AVG(result_count)::numeric, 1) AS avg_res
            FROM search_analytics
            WHERE query_normalized IS NOT NULL AND TRIM(query_normalized) <> ''
            GROUP BY query_normalized
            ORDER BY cnt DESC LIMIT 12;
        """).fetchall()

        zero_res = conn.execute("""
            SELECT query_raw, COUNT(*) AS cnt
            FROM search_analytics
            WHERE zero_results = TRUE AND query_raw IS NOT NULL AND TRIM(query_raw) <> ''
            GROUP BY query_raw
            ORDER BY cnt DESC LIMIT 12;
        """).fetchall()

        excessive = conn.execute("""
            SELECT query_raw, COUNT(*) AS cnt, MAX(result_count) AS max_res
            FROM search_analytics
            WHERE excessive_results = TRUE AND query_raw IS NOT NULL AND TRIM(query_raw) <> ''
            GROUP BY query_raw
            ORDER BY max_res DESC LIMIT 10;
        """).fetchall()

        most_accessed = conn.execute("""
            SELECT sa.clicked_study_id, COALESCE(st.title, sa.clicked_study_id), COUNT(*) AS clicks
            FROM search_analytics sa
            LEFT JOIN studies st ON st.id = sa.clicked_study_id
            WHERE sa.clicked_study_id IS NOT NULL
            GROUP BY sa.clicked_study_id, st.title
            ORDER BY clicks DESC LIMIT 10;
        """).fetchall()

        total_searches = int(totals[0] or 0)
        zero_count = int(totals[1] or 0)
        click_count = int(totals[2] or 0)
        ctr_pct = round((click_count / total_searches) * 100.0, 1) if total_searches > 0 else 0.0

        return {
            "summary": {
                "total_searches": total_searches,
                "zero_result_searches": zero_count,
                "click_through_rate_pct": ctr_pct,
                "avg_latency_ms": round(float(totals[3] or 0), 1),
            },
            "frequently_searched": [{"term": r[0], "count": int(r[1]), "avg_results": float(r[2] or 0)} for r in frequent],
            "zero_result_terms": [{"term": r[0], "count": int(r[1])} for r in zero_res],
            "excessive_result_terms": [{"term": r[0], "count": int(r[1]), "max_results": int(r[2] or 0)} for r in excessive],
            "most_accessed_studies": [{"study_id": r[0], "title": r[1], "clicks": int(r[2])} for r in most_accessed],
        }
    finally:
        conn.close()


class GatewayTileUpdatePayload(BaseModel):
    title: Optional[str] = None
    subtitle: Optional[str] = None
    image_url: Optional[str] = None
    alt_text: Optional[str] = None
    credit_text: Optional[str] = None
    source_url: Optional[str] = None
    license_info: Optional[str] = None
    taxonomy_ids: Optional[List[str]] = None
    display_order: Optional[int] = None
    is_active: Optional[bool] = None


@app.get("/api/admin/members")
def api_admin_list_members(request: Request):
    """Admin/Curator unified Members Directory joining users, latest subscription, and latest activity."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ("admin", "curator"):
        raise HTTPException(status_code=403, detail="Administrator or Curator privileges required.")

    conn = get_db()
    try:
        # Map paid On-Demand PDF purchases per user_id / email
        od_by_uid: Dict[str, int] = {}
        od_by_email: Dict[str, int] = {}
        try:
            od_rows = conn.execute(
                """
                SELECT user_id, LOWER(COALESCE(guest_email, '')), COUNT(*)
                FROM ondemand_pdf_orders
                WHERE status = 'paid'
                GROUP BY user_id, LOWER(COALESCE(guest_email, ''));
                """
            ).fetchall()
            for ouid, oem, ocnt in od_rows:
                if ouid:
                    od_by_uid[str(ouid)] = od_by_uid.get(str(ouid), 0) + int(ocnt or 0)
                if oem:
                    od_by_email[str(oem)] = od_by_email.get(str(oem), 0) + int(ocnt or 0)
        except Exception:
            pass

        rows = conn.execute(
            """
            WITH latest_sub AS (
                SELECT DISTINCT ON (user_id)
                       user_id, tier, status, billing_cycle, amount_inr,
                       payment_method, created_at AS sub_created_at,
                       last_payment_date, next_billing_date
                FROM user_subscriptions
                ORDER BY user_id, created_at DESC NULLS LAST
            ),
            latest_act AS (
                SELECT user_id, MAX(created_at) AS last_activity_at
                FROM user_behavior_logs
                WHERE user_id IS NOT NULL
                GROUP BY user_id
            )
            SELECT u.id, COALESCE(u.full_name, ''), COALESCE(u.email, ''), COALESCE(u.role, 'free'),
                   u.created_at, u.last_login_at,
                   COALESCE(s.tier, 'free'), COALESCE(s.status, 'free'),
                   COALESCE(s.billing_cycle, ''), s.amount_inr, COALESCE(s.payment_method, ''),
                   COALESCE(s.last_payment_date, s.sub_created_at), s.next_billing_date,
                   a.last_activity_at
            FROM public.users u
            LEFT JOIN latest_sub s ON s.user_id = u.id
            LEFT JOIN latest_act a ON a.user_id = u.id
            ORDER BY COALESCE(a.last_activity_at, u.last_login_at, u.created_at) DESC NULLS LAST;
            """
        ).fetchall()
    finally:
        conn.close()

    def _iso(v):
        if v is None:
            return None
        return v.isoformat() if hasattr(v, "isoformat") else str(v)

    members = []
    kpis = {"total": 0, "active_paid": 0, "trial": 0, "free": 0, "staff": 0, "ondemand_buyers": 0}
    for r in rows:
        (uid, fname, email, role, created_at, last_login,
         tier, status, cycle, amt, pay_method, sub_start, expires_at, last_act) = r
        # Pick the most recent timestamp between last_login_at and last_activity_at
        last_acc = last_act if (last_act and (not last_login or str(last_act) > str(last_login))) else (last_login or last_act)
        od_count = max(od_by_uid.get(str(uid), 0), od_by_email.get((email or "").lower(), 0))
        is_od_buyer = od_count > 0
        kpis["total"] += 1
        if is_od_buyer:
            kpis["ondemand_buyers"] += 1
        rl = (role or "").lower()
        st_l = (status or "").lower()
        tr_l = (tier or "").lower()
        if rl in ("admin", "curator"):
            kpis["staff"] += 1
        elif st_l == "active" and tr_l in ("trial", "trial_member"):
            kpis["trial"] += 1
        elif st_l == "active" and tr_l not in ("free", ""):
            kpis["active_paid"] += 1
        else:
            kpis["free"] += 1

        members.append({
            "id": uid,
            "full_name": fname or email.split("@")[0],
            "email": email,
            "role": role,
            "tier": tier,
            "status": status,
            "billing_cycle": cycle,
            "amount_inr": float(amt) if amt is not None else None,
            "payment_method": pay_method,
            "is_ondemand_buyer": is_od_buyer,
            "ondemand_orders_count": od_count,
            "ondemand_flag": "OD-BUYER" if is_od_buyer else "",
            "joined_at": _iso(created_at),
            "subscription_start": _iso(sub_start),
            "expires_at": _iso(expires_at),
            "last_accessed": _iso(last_acc),
        })

    return {"kpis": kpis, "members": members}


@app.get("/api/membership-plans")
def api_get_membership_plans(response: Response):
    """Returns live admin-configured membership plans, regional INR rates, GST %, and free trial limits."""
    response.headers["Cache-Control"] = "public, max-age=120"
    return _get_live_membership_plans_config()


@app.put("/api/admin/membership-plans")
def api_admin_update_membership_plans(payload: Dict[str, Any], request: Request):
    """Administrator-only: saves full dynamic membership tiers (add/edit/reorder/delete) & regional rates."""
    global _MEMBERSHIP_PLANS_CACHE
    user = get_current_user_from_request(request)
    if not user or user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Administrator privileges required.")

    current = _get_live_membership_plans_config(force_refresh=True)
    new_cfg: Dict[str, Any] = {
        "gst_rate_percent": max(0.0, min(50.0, float(payload.get("gst_rate_percent", current.get("gst_rate_percent", 18.0))))),
        "trial_days": max(0, min(90, int(payload.get("trial_days", current.get("trial_days", 7))))),
        "trial_pdf_downloads": max(0, min(50, int(payload.get("trial_pdf_downloads", current.get("trial_pdf_downloads", 1))))),
        "annual_savings_label": str(payload.get("annual_savings_label", current.get("annual_savings_label", "Save ~16%"))).strip()[:40],
        "tiers": _normalize_membership_tiers(payload.get("tiers") if isinstance(payload.get("tiers"), list) else current.get("tiers")),
    }

    conn = get_db()
    try:
        json_val = json.dumps(new_cfg, ensure_ascii=False)
        existing = conn.execute("SELECT 1 FROM param_config WHERE param_key = 'membership_plans_json';").fetchone()
        if existing:
            conn.execute(
                "UPDATE param_config SET param_value = ?, updated_at = CURRENT_TIMESTAMP WHERE param_key = 'membership_plans_json';",
                (json_val,),
            )
        else:
            conn.execute(
                """
                INSERT INTO param_config (param_key, param_value, param_group, label, value_type, is_public, display_order)
                VALUES ('membership_plans_json', ?, 'membership', 'Membership Plans & Regional Rates (JSON)', 'string', TRUE, 99);
                """,
                (json_val,),
            )
        # Sync legacy scalar keys if student / scholar_pro exist
        tiers_by_id = {t["id"]: t for t in new_cfg["tiers"]}
        sync_pairs = [
            ("trial_days", str(new_cfg["trial_days"])),
            ("trial_pdf_downloads", str(new_cfg["trial_pdf_downloads"])),
        ]
        if "student" in tiers_by_id:
            sync_pairs.append(("student_monthly_inr", str(tiers_by_id["student"]["in_monthly_inr"])))
            sync_pairs.append(("student_annual_inr", str(tiers_by_id["student"]["in_annual_inr"])))
        if "scholar_pro" in tiers_by_id:
            sync_pairs.append(("scholar_monthly_inr", str(tiers_by_id["scholar_pro"]["in_monthly_inr"])))
            sync_pairs.append(("scholar_annual_inr", str(tiers_by_id["scholar_pro"]["in_annual_inr"])))
        for pk, pv in sync_pairs:
            conn.execute(
                "UPDATE param_config SET param_value = ?, updated_at = CURRENT_TIMESTAMP WHERE param_key = ?;",
                (pv, pk),
            )
        conn.commit()
    finally:
        conn.close()

    _MEMBERSHIP_PLANS_CACHE = None
    return {"status": "saved", "plans": _get_live_membership_plans_config(force_refresh=True)}


@app.get("/api/gateway-tiles")
def api_get_gateway_tiles(response: Response, include_inactive: bool = False):
    """Returns database-backed Visual Gateway tiles ('The Language of Iconography') ordered by display_order."""
    conn = get_db()
    try:
        tiles = list_gateway_tiles(conn, include_inactive=include_inactive)
        response.headers["Cache-Control"] = "public, max-age=120"
        return {"tiles": tiles}
    finally:
        conn.close()


@app.put("/api/admin/gateway-tiles/{tile_id}")
def api_admin_update_gateway_tile(tile_id: str, payload: GatewayTileUpdatePayload, request: Request):
    """Allows administrators/curators to update gateway tile images, alt text, credits, order, and taxonomy mappings without code changes."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ("admin", "curator"):
        raise HTTPException(status_code=403, detail="Admin or curator privileges required.")
    conn = get_db()
    try:
        ensure_gateway_tables_and_seed(conn)
        exists = conn.execute("SELECT id FROM homepage_gateway_tiles WHERE id = ?;", (tile_id,)).fetchone()
        if not exists:
            raise HTTPException(status_code=404, detail="Gateway tile not found.")
        updates = []
        params = []
        if payload.title is not None:
            updates.append("title = ?"); params.append(payload.title.strip())
        if payload.subtitle is not None:
            updates.append("subtitle = ?"); params.append(payload.subtitle.strip())
        if payload.image_url is not None:
            updates.append("image_url = ?"); params.append(payload.image_url.strip())
        if payload.alt_text is not None:
            updates.append("alt_text = ?"); params.append(payload.alt_text.strip())
        if payload.credit_text is not None:
            updates.append("credit_text = ?"); params.append(payload.credit_text.strip())
        if payload.source_url is not None:
            updates.append("source_url = ?"); params.append(payload.source_url.strip())
        if payload.license_info is not None:
            updates.append("license_info = ?"); params.append(payload.license_info.strip())
        if payload.taxonomy_ids is not None:
            updates.append("taxonomy_ids_json = ?"); params.append(json.dumps([str(x).strip() for x in payload.taxonomy_ids if str(x).strip()]))
        if payload.display_order is not None:
            updates.append("display_order = ?"); params.append(int(payload.display_order))
        if payload.is_active is not None:
            updates.append("is_active = ?"); params.append(bool(payload.is_active))
        if updates:
            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(tile_id)
            conn.execute(f"UPDATE homepage_gateway_tiles SET {', '.join(updates)} WHERE id = ?;", params)
            conn.commit()
        return {"status": "success", "tile_id": tile_id, "tiles": list_gateway_tiles(conn, include_inactive=True)}
    finally:
        conn.close()


@app.get("/api/admin/gateway-taxonomy-options")
def api_admin_gateway_taxonomy_options(request: Request):
    """Returns approved taxonomy terms (roots first, then descendants) for Visual Gateway configuration."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ("admin", "curator"):
        raise HTTPException(status_code=403, detail="Admin or curator privileges required.")
    conn = get_db()
    try:
        ensure_gateway_tables_and_seed(conn)
        rows = conn.execute("""
            SELECT t.id, t.canonical_name, t.iast_name, t.parent_id, tt.name AS type_name
            FROM taxonomy_terms t
            JOIN taxonomy_types tt ON tt.id = t.taxonomy_type_id
            WHERE COALESCE(t.is_active, TRUE) = TRUE
            ORDER BY CASE WHEN t.parent_id IS NULL THEN 0 ELSE 1 END, t.taxonomy_type_id, t.canonical_name ASC;
        """).fetchall()
        return {
            "terms": [
                {
                    "id": r[0],
                    "canonical_name": r[1],
                    "iast_name": r[2] or "",
                    "parent_id": r[3],
                    "type_name": r[4],
                }
                for r in rows
            ]
        }
    finally:
        conn.close()


@app.post("/api/admin/gateway-tiles/{tile_id}/image")
async def api_admin_upload_gateway_tile_image(
    tile_id: str,
    request: Request,
    file: UploadFile = File(...),
    apply_museum_grade: bool = Form(True),
):
    """
    Uploads a new image for a Visual Gateway tile, automatically crops to 4:3 (640x480),
    optionally applies subtle museum-grade tonal polish, stores in GCS/local storage,
    and updates homepage_gateway_tiles.image_url immediately.
    """
    from PIL import Image, ImageEnhance, ImageFilter, ImageOps
    from storage_service import upload_image
    import io as _io, math as _math

    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ("admin", "curator"):
        raise HTTPException(status_code=403, detail="Admin or curator privileges required.")

    raw_bytes = await file.read()
    if not raw_bytes or len(raw_bytes) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Please upload an image file up to 10 MB.")

    try:
        im = Image.open(_io.BytesIO(raw_bytes))
        im = ImageOps.exif_transpose(im).convert("RGB")
    except Exception:
        raise HTTPException(status_code=400, detail="Unsupported or corrupted image file. Use JPEG, PNG, or WebP.")

    fitted = ImageOps.fit(im, (640, 480), method=Image.LANCZOS, centering=(0.5, 0.5))

    if apply_museum_grade:
        fitted = ImageEnhance.Color(fitted).enhance(0.84)
        fitted = ImageEnhance.Contrast(fitted).enhance(1.08)
        fitted = fitted.filter(ImageFilter.UnsharpMask(radius=1.1, percent=85, threshold=3))
        w, h = fitted.size
        vig = Image.new("L", (w, h), 255)
        vp = vig.load()
        cx, cy = w * 0.5, h * 0.48
        for y in range(h):
            dy = (y - cy) / (h * 0.58)
            for x in range(w):
                dx = (x - cx) / (w * 0.62)
                d = _math.hypot(dx, dy)
                if d > 0.70:
                    fall = min(1.0, (d - 0.70) / 0.85)
                    vp[x, y] = int(255 * (1.0 - 0.40 * (fall ** 1.6)))
        fitted = Image.composite(fitted, Image.new("RGB", (w, h), (10, 9, 8)), vig)

    out_buf = _io.BytesIO()
    fitted.save(out_buf, format="JPEG", quality=88, optimize=True)
    jpg_bytes = out_buf.getvalue()

    image_url, err = upload_image(jpg_bytes, f"{tile_id}.jpg", content_type="image/jpeg", folder="images/gateway")
    if err or not image_url:
        raise HTTPException(status_code=500, detail=f"Image upload failed: {err or 'unknown error'}")

    conn = get_db()
    try:
        ensure_gateway_tables_and_seed(conn)
        exists = conn.execute("SELECT id FROM homepage_gateway_tiles WHERE id = ?;", (tile_id,)).fetchone()
        if not exists:
            raise HTTPException(status_code=404, detail="Gateway tile not found.")
        conn.execute(
            "UPDATE homepage_gateway_tiles SET image_url = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?;",
            (image_url, tile_id),
        )
        conn.commit()
        invalidate_gateway_tiles_cache()
        return {"status": "success", "tile_id": tile_id, "image_url": image_url}
    finally:
        conn.close()

@app.get("/api/autocomplete")
def api_autocomplete(q: str = Query(..., min_length=1)):
    return get_autocomplete(prefix=q, limit=8)

_COLLECTIONS_CACHE: dict = {}

@app.get("/api/collections")
@app.get("/api/series")
def api_get_collections(request: Request, response: Response):
    """
    Public Collections Showcase endpoint themed after fivemetalmasonry.com/collections.
    Returns the curated Series Collections (Panchaloha Primer, Tala, Mythics,
    Dictionary of Iconography, God is in the Details) with metadata, plate count,
    public plate count, and cover images. Cached in-memory for 5 minutes for instant loads.
    """
    user = get_current_user_from_request(request)
    user_role = user.get("role") if user else "guest"

    # Fast path for unauthenticated/guest requests (no DB needed when warm!)
    now = time.time()
    if not user:
        cached_guest = _COLLECTIONS_CACHE.get(("guest", False))
        if cached_guest and (now - cached_guest["ts"] < 300):
            response.headers["Cache-Control"] = "public, max-age=180"
            return cached_guest["payload"]

    conn = get_db()
    
    # Check user subscription
    has_active_sub = False
    if user and user.get("sub"):
        sub = conn.execute("""
            SELECT COUNT(*) FROM user_subscriptions
            WHERE user_id = ? AND status = 'active'
              AND (next_billing_date IS NULL OR next_billing_date >= CURRENT_TIMESTAMP);
        """, (user.get("sub"),)).fetchone()
        if sub and sub[0] > 0:
            has_active_sub = True

    cache_key = (user_role, has_active_sub)
    cached_entry = _COLLECTIONS_CACHE.get(cache_key)
    if cached_entry and (now - cached_entry["ts"] < 300):
        conn.close()
        response.headers["Cache-Control"] = "private, max-age=120" if user else "public, max-age=180"
        return cached_entry["payload"]

    ensure_editorial_columns(conn)
    from editorial_service import get_new_plate_badge_days, is_plate_new
    new_badge_days = get_new_plate_badge_days(conn)
    new_counts_by_series: Dict[int, int] = {}
    if new_badge_days > 0:
        try:
            pub_rows = conn.execute(
                """
                SELECT st.series_id, sl.published_at
                FROM study_slides sl
                JOIN studies st ON st.id = sl.study_id
                WHERE sl.published_at IS NOT NULL
                  AND COALESCE(sl.is_enabled, TRUE) = TRUE
                  AND COALESCE(sl.is_front_matter, FALSE) = FALSE;
                """
            ).fetchall()
            for r_sid, r_pub in pub_rows:
                if is_plate_new(r_pub, new_badge_days):
                    sid_int = int(r_sid)
                    new_counts_by_series[sid_int] = new_counts_by_series.get(sid_int, 0) + 1
        except Exception:
            pass
    is_admin_viewer = (user_role == "admin")
    vis_where = "" if is_admin_viewer else "WHERE COALESCE(s.is_enabled, TRUE) = TRUE AND COALESCE(sl.is_enabled, TRUE) = TRUE"
    series_rows = conn.execute(f"""
        SELECT s.id, s.name, s.slug, s.scope,
               count(distinct st.id) as total_studies,
               count(sl.id) as total_slides,
               sum(case when sl.is_public = true then 1 else 0 end) as public_plates,
               min(sl.image_url) as cover_image_url,
               COALESCE(s.study_status, 'ongoing') as study_status,
               sum(case when COALESCE(sl.is_front_matter, false) = false then 1 else 0 end) as content_plates,
               sum(case when COALESCE(sl.is_front_matter, false) = true then 1 else 0 end) as front_matter_plates,
               sum(case when sl.is_public = true and COALESCE(sl.is_front_matter, false) = false then 1 else 0 end) as public_content_plates,
               COALESCE(s.is_enabled, TRUE) as is_enabled
        FROM series s
        JOIN studies st ON st.series_id = s.id
        JOIN study_slides sl ON sl.study_id = st.id
        {vis_where}
        GROUP BY s.id, s.name, s.slug, s.scope, s.study_status, s.is_enabled, s.sort_order
        HAVING count(sl.id) > 0
        ORDER BY COALESCE(s.sort_order, s.id) ASC, s.id ASC;
    """).fetchall()

    can_access_all = user_role in ["admin", "curator"] or has_active_sub

    series_list = []
    for row in series_rows:
        s_id, s_name, s_slug, s_scope, tot_st, tot_sl, pub_pl, cover, s_status, cnt_pl, fm_pl, pub_cnt_pl, s_enabled = row
        tot_pl = int(cnt_pl or 0) if int(cnt_pl or 0) > 0 else int(tot_sl or 0)
        fm_pl = int(fm_pl or 0)
        pub_cnt_pl = int(pub_cnt_pl or 0)
        is_ongoing_ser = str(s_status or "ongoing").strip().lower() == "ongoing"
        cov_order = (
            "CASE WHEN COALESCE(sl.is_front_matter, FALSE) THEN 0 ELSE 1 END ASC, "
            "CASE WHEN COALESCE(sl.is_front_matter, FALSE) THEN st.id ELSE '' END ASC, "
            + (
                "sl.is_public DESC, st.created_at DESC, st.study_number DESC, sl.slide_number ASC"
                if is_ongoing_ser
                else "st.id ASC, sl.slide_number ASC, sl.id ASC"
            )
        )
        cov_vis_filter = "" if is_admin_viewer else "AND COALESCE(sl.is_enabled, TRUE) = TRUE"
        best_cov = conn.execute(f"""
            SELECT sl.image_url
            FROM studies st
            JOIN study_slides sl ON sl.study_id = st.id
            WHERE st.series_id = ? AND sl.image_url IS NOT NULL {cov_vis_filter}
            ORDER BY {cov_order}
            LIMIT 1;
        """, (s_id,)).fetchone()
        if best_cov and best_cov[0]:
            cover = best_cov[0]
        theme_tag = "Foundational Studies"
        if s_id == 1 or s_slug == "panchaloha-primer":
            theme_tag = "Foundational Studies"
            s_name = "Panchaloha Primer"
            s_scope = "An introduction to Panchaloha, traditional lost-wax casting, iconography, iconometry and the fundamentals of Indian bronze sculpture."
        elif s_id == 2 or s_slug == "dictionary-of-iconography":
            theme_tag = "Iconographic Terminology"
            s_name = "Dictionary of Iconography"
            s_scope = "An illustrated reference to traditional iconographic terminology, covering postures, hand gestures, attributes, ornaments, attire and sculptural elements."
        elif s_id == 3 or s_slug == "tala":
            theme_tag = "Iconometry & Proportions"
            s_name = "Tala \u2014 System of Iconometry"
            s_scope = "A study of traditional iconometric principles, systems of measurement and prescribed sculptural proportions as documented in \u015bilpa-\u015b\u0101stra texts."
        elif s_id == 5 or s_slug == "mythics":
            theme_tag = "Mythology & Iconography"
            s_name = "Mythics"
            s_scope = "An exploration of mythological characters, divine forms and narratives through their iconographic representations in Indian sculptural traditions."
        elif s_id == 7 or s_slug == "ayudha":
            theme_tag = "Divine Attributes & Weapons"
            s_name = "Ayudha"
            s_scope = "An alphabetical study of the weapons, implements and symbolic objects held by deities in Indian iconography, examining each \u0101yudha through its form, identifying features, manner of representation, and divine associations."
        elif s_id == 9 or s_slug == "god-is-in-the-details":
            theme_tag = "Sculptural Details"
            s_name = "God is in the Details"
            s_scope = "Detailed photographic documentation of sculptural elements, mudr\u0101s, ornaments and iconographic craft details in Indian bronzes."

        series_list.append({
            "id": s_id,
            "series_id": s_id,
            "name": s_name,
            "title": s_name,
            "slug": s_slug,
            "scope": s_scope,
            "subtitle": s_scope,
            "summary": s_scope,
            "theme_tag": theme_tag,
            "study_status": (s_status or "ongoing").lower(),
            "total_studies": tot_st,
            "total_plates": tot_pl,
            "content_plates": tot_pl,
            "front_matter_plates": fm_pl,
            "total_slides": int(tot_sl or tot_pl),
            "public_plates": pub_pl or 0,
            "public_content_plates": pub_cnt_pl,
            "cover_image_url": cover or "/assets/shilpa_shastra_iconography.jpg",
            "can_access": can_access_all or (pub_pl and pub_pl > 0),
            "is_enabled": bool(s_enabled),
            "is_series": True,
            "new_plates_count": new_counts_by_series.get(int(s_id), 0),
            "has_new_plates": new_counts_by_series.get(int(s_id), 0) > 0,
            "new_plate_badge_days": new_badge_days,
            "pdf_url": f"/api/series/{s_id}/pdf"
        })

    all_rows_where = "" if is_admin_viewer else "WHERE COALESCE(s.is_enabled, TRUE) = TRUE"
    all_rows = conn.execute(f"""
        SELECT s.id, s.name, s.slug, s.scope,
               COALESCE(s.study_status, 'ongoing') as study_status,
               count(sl.id) as total_plates,
               COALESCE(s.is_enabled, TRUE) as is_enabled
        FROM series s
        LEFT JOIN studies st ON st.series_id = s.id
        LEFT JOIN study_slides sl ON sl.study_id = st.id AND ({'TRUE' if is_admin_viewer else 'COALESCE(sl.is_enabled, TRUE) = TRUE'})
        {all_rows_where}
        GROUP BY s.id, s.name, s.slug, s.scope, s.study_status, s.is_enabled, s.sort_order
        ORDER BY COALESCE(s.sort_order, s.id) ASC, s.id ASC
    """).fetchall()
    all_series = []
    upcoming_list = []
    for r in all_rows:
        rid, rname, rslug, rscope, rstatus, rplates, renabled = r
        display_name = "Tala \u2014 System of Iconometry" if (rid == 3 or rslug == "tala") else rname
        item_obj = {
            "id": rid,
            "name": display_name,
            "slug": rslug,
            "scope": rscope or "",
            "study_status": (rstatus or "ongoing").lower(),
            "is_enabled": bool(renabled),
            "is_published": bool(rplates and rplates > 0),
            "total_plates": rplates or 0
        }
        all_series.append(item_obj)
        if not rplates:
            upcoming_list.append(item_obj)

    # 14-day rolling count of newly published enabled content plates (same rule as NEW badge)
    try:
        new_plates_14d = int(
            conn.execute("""
                SELECT COUNT(*)
                FROM study_slides sl
                JOIN studies st ON st.id = sl.study_id
                JOIN series se ON se.id = st.series_id
                LEFT JOIN dictionary_plate_meta dpm ON dpm.plate_id = sl.id
                WHERE COALESCE(sl.is_enabled, TRUE) = TRUE
                  AND COALESCE(se.is_enabled, TRUE) = TRUE
                  AND COALESCE(sl.is_front_matter, FALSE) = FALSE
                  AND (dpm.plate_type IS NULL OR dpm.plate_type = 'definition_plate')
                  AND COALESCE(sl.published_at, sl.created_at) >= NOW() - INTERVAL '14 days';
            """).fetchone()[0] or 0
        )
    except Exception:
        new_plates_14d = 0

    conn.close()
    payload = {
        "status": "success",
        "total_collections": len(series_list),
        "new_plates_14d": new_plates_14d,
        "user_role": user_role,
        "has_active_sub": has_active_sub,
        "collections": series_list,
        "series": series_list,
        "upcoming_studies": upcoming_list,
        "all_series": all_series
    }
    _COLLECTIONS_CACHE[cache_key] = {"ts": now, "payload": payload}
    response.headers["Cache-Control"] = "private, max-age=30" if user else "public, max-age=60"
    return payload

def clean_archival_title(t: str) -> str:
    if not t:
        return ""
    if "—M—y—t—h—i—c—s—" in t or (t.count("—") > 4 and "—" in t):
        t = re.sub(r'—+([A-Za-z0-9])', r'\1', t)
        t = re.sub(r'([A-Za-z0-9])—+', r'\1', t)
        t = re.sub(r'\s{2,}', ' ', t)
        t = t.replace('- ', ' - ').replace(' -', ' - ')
        t = re.sub(r'Mythics(\d+)', r'Mythics #\1: ', t)
        t = re.sub(r'\s*—+\s*', ' — ', t)
        t = re.sub(r'\s{2,}', ' ', t).strip(' —-')
    elif "�" in t:
        t = t.replace("�", " — ")
        t = re.sub(r'\s*—+\s*', ' — ', t)
        t = re.sub(r'\s{2,}', ' ', t).strip()
    return t

def clean_archival_text(text: str) -> str:
    if not text:
        return ""
    t = text
    # Strip watermarks dynamically
    t = re.sub(r'\b5\s*MM\b', '', t, flags=re.IGNORECASE)
    t = re.sub(r'\bFIVE METAL MASONRY\b', '', t, flags=re.IGNORECASE)
    t = re.sub(r'https?://(?:www\.)?fivemetalmasonry\.com[^\s]*', '', t, flags=re.IGNORECASE)
    t = re.sub(r'(?:^|\s)www\.fivemetalmasonry\.com(?:\s|$)', ' ', t, flags=re.IGNORECASE)
    # Strip standalone MM watermark lines
    t = re.sub(r'(?m)^[\s\W]*MM[\s\W]*$', '', t)
    return t.strip()

@app.get("/api/series/{series_id}/plates")
def api_get_series_plates(series_id: str, request: Request):
    """
    Returns all child plates for a given series arranged in strictly sequential plate number order.
    Includes plate metadata, access flags, OCR snippets, and series information.
    """
    user = get_current_user_from_request(request)
    user_role = user.get("role") if user else "guest"
    conn = get_db()

    # Check user subscription & tier
    has_active_sub = False
    sub_tier = "free"
    if user and user.get("sub"):
        sub_row = conn.execute("""
            SELECT tier FROM user_subscriptions
            WHERE user_id = ? AND status = 'active'
              AND (next_billing_date IS NULL OR next_billing_date >= CURRENT_TIMESTAMP)
            ORDER BY created_at DESC LIMIT 1;
        """, (user.get("sub"),)).fetchone()
        if sub_row:
            has_active_sub = True
            sub_tier = sub_row[0] or "free"

    is_paid_sub = sub_tier in ["student", "scholar", "scholar_pro", "member", "patron"]
    is_trial_sub = sub_tier in ["trial_member", "trial"]
    can_access_all = user_role in ["admin", "curator"] or is_paid_sub

    ser = conn.execute("""
        SELECT id, name, slug, scope, COALESCE(study_status, 'ongoing'), COALESCE(is_enabled, TRUE)
        FROM series
        WHERE CAST(id AS TEXT) = ? OR slug = ?
        LIMIT 1;
    """, (str(series_id), str(series_id))).fetchone()

    if not ser:
        conn.close()
        raise HTTPException(status_code=404, detail=f"Series '{series_id}' not found")

    s_id, s_name, s_slug, s_scope, s_study_status, s_is_enabled = ser
    is_admin_viewer = (user_role == "admin")
    if not bool(s_is_enabled) and not is_admin_viewer:
        conn.close()
        raise HTTPException(status_code=404, detail="This iconographic study is currently unavailable.")

    is_ongoing = str(s_study_status or "ongoing").strip().lower() == "ongoing"
    # Active 7-Day Free Trial grants full viewing access across all series (PDF downloads remain limited to 1)
    can_access_volume = can_access_all or is_trial_sub

    ensure_editorial_columns(conn)
    from editorial_service import get_new_plate_badge_days, is_plate_new
    new_badge_days = get_new_plate_badge_days(conn)
    row_num_order = (
        "st.created_at ASC, st.study_number ASC, sl.slide_number ASC, sl.id ASC"
        if is_ongoing
        else "st.id ASC, sl.slide_number ASC, sl.id ASC"
    )
    outer_display_order = (
        "CASE WHEN COALESCE(sl.is_front_matter, FALSE) THEN 0 ELSE 1 END ASC, "
        "CASE WHEN COALESCE(sl.is_front_matter, FALSE) THEN st.id ELSE '' END ASC, "
        + ("seq_num DESC" if is_ongoing else "seq_num ASC")
    )
    plate_vis_filter = "" if is_admin_viewer else "AND COALESCE(sl.is_enabled, TRUE) = TRUE"
    plates_raw = conn.execute(f"""
        SELECT 
            ROW_NUMBER() OVER (ORDER BY {row_num_order}) as seq_num,
            st.id as study_id,
            st.title as study_title,
            st.study_number,
            st.created_at as study_created_at,
            sl.id as slide_id,
            sl.slide_number,
            sl.slide_title,
            sl.image_url,
            sl.thumbnail_url,
            sl.caption,
            sl.cleaned_text,
            sl.is_public,
            sl.overview,
            sl.plate_text,
            sl.additional_notes,
            sl.plate_references,
            sl.iconographic_tags,
            sl.review_status,
            sl.content_version,
            COALESCE(sl.is_front_matter, FALSE) as is_front_matter,
            sl.front_matter_label,
            COALESCE(sl.is_enabled, TRUE) as is_enabled,
            sl.published_at
        FROM studies st
        JOIN study_slides sl ON sl.study_id = st.id
        WHERE st.series_id = ? {plate_vis_filter}
        ORDER BY {outer_display_order};
    """, (s_id,)).fetchall()

    from gitd_profile_service import (
        format_display_plate_number,
        normalize_plate_label_for_display,
        to_roman_lower,
    )
    is_staff = user_role in ["admin", "curator"]
    total_fm_plates = sum(1 for r in plates_raw if bool(r[20]))
    total_content_plates = len(plates_raw) - total_fm_plates
    eff_total_plates = total_content_plates if total_content_plates > 0 else len(plates_raw)

    plates = []
    fm_seq_counter = 0
    content_seq_counter = 0
    for p in plates_raw:
        (
            seq_num, st_id, st_title, st_num, st_created,
            sl_id, sl_num, sl_title, img_url, thumb_url,
            caption, cleaned_text, is_pub,
            ed_overview, ed_plate_text, ed_add_notes, ed_refs, ed_tags, ed_status, ed_ver,
            raw_is_fm, raw_fm_label, raw_is_enabled, raw_published_at
        ) = p
        plate_is_new = (not bool(raw_is_fm)) and bool(raw_is_enabled) and is_plate_new(raw_published_at, new_badge_days)
        pub_at_iso = raw_published_at.isoformat() if hasattr(raw_published_at, "isoformat") else (str(raw_published_at) if raw_published_at else None)

        is_plate_public = bool(is_pub)
        can_access_plate = can_access_volume or is_plate_public
        is_fm = bool(raw_is_fm)

        if is_fm:
            fm_seq_counter += 1
            plate_num = None
            fm_idx = fm_seq_counter
            fm_rom = to_roman_lower(fm_seq_counter)
            fm_tot_rom = to_roman_lower(total_fm_plates)
            fm_lbl = (raw_fm_label or "").strip() or f"Front Matter {fm_rom}"
            disp_plate_badge = fm_lbl
            disp_study_num = f"Front Matter {fm_rom}"
        elif is_ongoing:
            content_seq_counter += 1
            plate_num = max(1, total_content_plates - content_seq_counter + 1)
            disp_plate_badge = format_display_plate_number(plate_num, total=eff_total_plates)
            disp_study_num = normalize_plate_label_for_display(st_num, total=eff_total_plates) or disp_plate_badge
            fm_idx = None
            fm_rom = None
            fm_tot_rom = None
            fm_lbl = None
        else:
            content_seq_counter += 1
            plate_num = content_seq_counter
            disp_plate_badge = format_display_plate_number(plate_num, total=eff_total_plates)
            disp_study_num = normalize_plate_label_for_display(st_num, total=eff_total_plates) or disp_plate_badge
            if disp_study_num.lower().startswith("index"):
                disp_study_num = disp_plate_badge
            fm_idx = None
            fm_rom = None
            fm_tot_rom = None
            fm_lbl = None

        clean_st_title = clean_archival_title(st_title or "")
        display_title = clean_archival_title(sl_title or st_title or disp_plate_badge)
        overview_val = (ed_overview or clean_archival_text(caption or "")).strip()
        plate_text_val = (ed_plate_text if ed_plate_text is not None else clean_archival_text(cleaned_text or "")).strip()
        rev_status = (ed_status or "reviewed").strip().lower()
        # Only publish additional_notes when reviewed & non-empty (or staff preview)
        add_notes_val = (ed_add_notes or "").strip() if (rev_status == "reviewed" or is_staff) else ""
        refs_val = (ed_refs or "").strip()
        tags_list = parse_tags_json(ed_tags)
        pub_date = st_created.strftime("%d %b %Y") if hasattr(st_created, "strftime") else None

        snippet = (overview_val or plate_text_val or "")[:200].strip()
        if snippet and len(overview_val or plate_text_val or "") > 200:
            snippet += "..."

        plates.append({
            "id": sl_id,
            "plate_number": plate_num,
            "plate_badge": disp_plate_badge,
            "is_front_matter": is_fm,
            "front_matter_label": fm_lbl,
            "front_matter_index": fm_idx,
            "front_matter_roman": fm_rom,
            "front_matter_total_roman": fm_tot_rom,
            "study_id": st_id,
            "study_title": clean_st_title,
            "study_number": disp_study_num,
            "series_id": s_id,
            "series_name": s_name,
            "series_slug": s_slug,
            "published_date": pub_date,
            "slide_id": sl_id,
            "slide_number": sl_num,
            "title": display_title,
            "image_url": img_url if can_access_plate else None,
            "thumbnail_url": thumb_url or img_url,
            "overview": overview_val if can_access_plate else ((overview_val[:160] + "...") if len(overview_val) > 160 else overview_val),
            "plate_text": plate_text_val if can_access_plate else "",
            "additional_notes": add_notes_val if can_access_plate else "",
            "references": refs_val if can_access_plate else "",
            "iconographic_tags": tags_list if can_access_plate else tags_list[:3],
            "review_status": rev_status,
            "content_version": int(ed_ver or 1),
            "caption": overview_val if can_access_plate else ((overview_val[:140] + "...") if overview_val else ""),
            "cleaned_text": plate_text_val if can_access_plate else (snippet or ""),
            "snippet": snippet,
            "is_public": is_plate_public,
            "is_enabled": bool(raw_is_enabled),
            "published_at": pub_at_iso,
            "is_new": plate_is_new,
            "can_access": can_access_plate
        })

    conn.close()
    return {
        "status": "success",
        "series": {
            "id": s_id,
            "series_id": s_id,
            "name": s_name,
            "slug": s_slug,
            "scope": s_scope,
            "is_enabled": bool(s_is_enabled),
            "study_status": str(s_study_status or "ongoing").strip().lower(),
            "total_plates": eff_total_plates,
            "content_plates": total_content_plates,
            "front_matter_plates": total_fm_plates,
            "total_slides": len(plates),
            "public_plates": sum(1 for p in plates if p["is_public"]),
            "public_content_plates": sum(1 for p in plates if p["is_public"] and not p["is_front_matter"]),
            "pdf_url": f"/api/series/{s_id}/pdf"
        },
        "plates": plates,
        "user_role": user_role,
        "has_active_sub": has_active_sub
    }

@app.get("/api/studies/{study_id}")
def api_get_study(study_id: str, request: Request):
    from database import log_behavior
    _check_rate_limit(request, "search", max_requests=120, window_seconds=60)
    user = get_current_user_from_request(request)
    log_behavior(
        user_id=user["sub"] if user else None,
        event_type="study_view",
        resource_id=study_id,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent")
    )
    conn = get_db()
    ensure_editorial_columns(conn)
    study = conn.execute("""
        SELECT s.id, s.slug, s.title, s.subtitle, s.study_number,
               ser.name AS series_name, s.access_level, s.summary_markdown,
               s.cover_image_url, s.total_slides, ser.id AS series_id,
               ser.slug AS series_slug, s.created_at
        FROM studies s
        JOIN series ser ON s.series_id = ser.id
        WHERE s.id = ? OR s.slug = ?
    """, (study_id, study_id)).fetchone()

    if not study:
        conn.close()
        raise HTTPException(status_code=404, detail="Iconograph study not found")

    sid = study[0]
    slug = study[1]

    # Non-Premium Rule: Free scholars get Study 001 (s_ganesa_001) or public studies.
    # Other studies are reserved for Student / Scholar members or Admin/Curator staff.
    user_role = user.get("role") if user else "guest"
    user_email = user.get("email") if user else None
    is_free_study = (sid == "s_ganesa_001" or slug == "ganesa-variations-in-iconography" or study[6] == "public")
    is_staff = user_role in ["admin", "curator"]

    has_premium_access = False
    trial_limit_reached = False
    study_limit = 3
    if is_free_study or is_staff:
        has_premium_access = True
    elif user_email:
        # Check if user purchased this study or has an active subscription
        paid = conn.execute("""
            SELECT COUNT(*) FROM premium_download_requests 
            WHERE LOWER(user_email) = LOWER(?) AND (study_id = ? OR status = 'approved' OR status = 'completed');
        """, (user_email, sid)).fetchone()
        sub = conn.execute("""
            SELECT tier FROM user_subscriptions
            WHERE user_id = ? AND status = 'active'
              AND (next_billing_date IS NULL OR next_billing_date >= CURRENT_TIMESTAMP)
            LIMIT 1;
        """, (user.get("sub", ""),)).fetchone()
        has_paid = bool(paid and paid[0] > 0)
        sub_tier = sub[0] if sub else None

        if has_paid:
            has_premium_access = True
        elif sub_tier in ("trial_member", "trial"):
            # Active 7-Day Free Trial grants full viewing access across the entire archive
            # (PDF downloads are strictly limited to 1 across the trial period).
            has_premium_access = True
        elif sub_tier:
            # Paid Student / Scholar tiers: full access
            has_premium_access = True

    if not has_premium_access:
        # Free Explorer gating:
        # 1. If the study's series already has explicit public front-matter plates (e.g. first 3 / up to ToC),
        #    only plates marked is_public=true are unblurred; all others are returned locked/blurred.
        # 2. Otherwise (standalone multi-slide study), expose the first 3 slides and blur the rest.
        all_slides = conn.execute("""
            SELECT id, slide_number, slide_title, image_url, thumbnail_url,
                   caption, extracted_ocr_text, cleaned_text, visual_elements_summary, is_public,
                   overview, plate_text, additional_notes, plate_references, iconographic_tags, review_status, content_version
            FROM study_slides
            WHERE study_id = ?
            ORDER BY slide_number ASC
        """, (sid,)).fetchall()

        series_has_public = False
        if study[10] is not None:
            sc = conn.execute("""
                SELECT COUNT(*) FROM study_slides sl
                JOIN studies st ON sl.study_id = st.id
                WHERE st.series_id = ? AND sl.is_public = true;
            """, (study[10],)).fetchone()
            series_has_public = bool(sc and sc[0] > 0)

        try:
            prev_count = int(float(get_param(conn, "guest_slide_preview_count", "3") or 3))
        except Exception:
            prev_count = 3

        preview_slides = []
        unlocked_count = 0
        for idx, sl in enumerate(all_slides):
            if series_has_public:
                can_view = bool(sl[9])
            else:
                can_view = bool(sl[9]) or (idx < prev_count)
            if can_view:
                unlocked_count += 1
            ov_val = (sl[10] or sl[5] or "").strip()
            pt_val = (sl[11] or "").strip()
            rev_st = (sl[15] or "reviewed").strip().lower()
            add_nt = (sl[12] or "").strip() if rev_st == "reviewed" else ""
            rf_val = (sl[13] or "").strip()
            tg_val = parse_tags_json(sl[14])
            preview_slides.append({
                "id": sl[0],
                "slide_number": sl[1],
                "slide_title": sl[2],
                "image_url": sl[3] if can_view else None,
                "thumbnail_url": sl[4] or sl[3],
                "overview": ov_val if can_view else ((ov_val[:140] + "...") if len(ov_val) > 140 else ov_val),
                "plate_text": pt_val if can_view else "",
                "additional_notes": add_nt if can_view else "",
                "references": rf_val if can_view else "",
                "iconographic_tags": tg_val if can_view else tg_val[:3],
                "review_status": rev_st,
                "content_version": int(sl[16] or 1),
                "caption": ov_val if can_view else ((ov_val[:120] + "...") if ov_val else ""),
                "raw_ocr": sl[6] if (can_view and is_staff) else "",
                "cleaned_text": pt_val if can_view else "",
                "summary": sl[8] if can_view else "",
                "is_public": bool(sl[9]),
                "is_locked": not can_view,
            })
        preview_basis = "explicit" if series_has_public else "first_3"
        conn.close()

        lock_title = "Free Explorer Preview"
        lock_message = (
            "Free Explorer shows the introductory plates (up to Table of Contents / first 3 slides). "
            "Register for a complimentary 7-day free trial (full viewing access + 1 PDF download), or "
            "subscribe to Student Scholar (\u20b9175.82/mo) or Scholar Pro (\u20b9470.82/mo)."
        )
        pub_dt = study[12].strftime("%d %b %Y") if (len(study) > 12 and hasattr(study[12], "strftime")) else None
        return {
            "id": study[0],
            "slug": study[1],
            "title": study[2],
            "subtitle": study[3],
            "study_number": study[4],
            "series_name": study[5],
            "series_slug": study[11] if len(study) > 11 else None,
            "published_date": pub_dt,
            "access_level": study[6],
            "summary": study[7],
            "cover_image_url": study[8],
            "total_slides": study[9],
            "series_id": study[10],
            "is_premium_locked": True,
            "trial_limit_reached": trial_limit_reached,
            "lock_title": lock_title,
            "lock_message": lock_message,
            "is_preview": unlocked_count > 0,
            "preview_count": unlocked_count,
            "preview_basis": preview_basis,
            "slides": preview_slides,
            "taxonomy": []
        }

    # Fetch all slides with structured editorial fields
    slides = conn.execute("""
        SELECT id, slide_number, slide_title, image_url, thumbnail_url,
               caption, extracted_ocr_text, cleaned_text, visual_elements_summary, is_public,
               overview, plate_text, additional_notes, plate_references, iconographic_tags, review_status, content_version
        FROM study_slides
        WHERE study_id = ?
        ORDER BY slide_number ASC
    """, (sid,)).fetchall()

    # Fetch taxonomy mappings
    mappings = conn.execute("""
        SELECT t.canonical_name, t.iast_name, tt.name AS category,
               m.relevance_level, m.slide_numbers
        FROM study_taxonomy_mappings m
        JOIN taxonomy_terms t ON m.term_id = t.id
        JOIN taxonomy_types tt ON t.taxonomy_type_id = tt.id
        WHERE m.study_id = ?
    """, (sid,)).fetchall()

    conn.close()

    pub_dt = study[12].strftime("%d %b %Y") if (len(study) > 12 and hasattr(study[12], "strftime")) else None
    slide_dicts = []
    for sl in slides:
        ov_val = (sl[10] or sl[5] or "").strip()
        pt_val = (sl[11] or "").strip()
        rev_st = (sl[15] or "reviewed").strip().lower()
        add_nt = (sl[12] or "").strip() if (rev_st == "reviewed" or is_staff) else ""
        rf_val = (sl[13] or "").strip()
        tg_val = parse_tags_json(sl[14])
        slide_dicts.append({
            "id": sl[0],
            "slide_number": sl[1],
            "slide_title": sl[2],
            "image_url": sl[3],
            "thumbnail_url": sl[4],
            "overview": ov_val,
            "plate_text": pt_val,
            "additional_notes": add_nt,
            "references": rf_val,
            "iconographic_tags": tg_val,
            "review_status": rev_st,
            "content_version": int(sl[16] or 1),
            "caption": ov_val,
            "raw_ocr": sl[6] if is_staff else "",
            "cleaned_text": pt_val,
            "summary": sl[8],
            "is_public": bool(sl[9]),
        })

    return {
        "id": study[0],
        "slug": study[1],
        "title": study[2],
        "subtitle": study[3],
        "study_number": study[4],
        "series_name": study[5],
        "series_slug": study[11] if len(study) > 11 else None,
        "published_date": pub_dt,
        "access_level": study[6],
        "summary": study[7],
        "cover_image_url": study[8],
        "total_slides": study[9],
        "series_id": study[10],
        "slides": slide_dicts,
        "taxonomy": [
            {
                "term": m[0],
                "iast": m[1],
                "category": m[2],
                "relevance": m[3],
                "slides": m[4]
            } for m in mappings
        ]
    }

@app.get("/api/studies/{study_id}/pdf")
def api_download_study_pdf(study_id: str, request: Request):
    """
    Default Download as PDF action for iconograph studies.
    Enforces download quotas:
      - Public Studies: Free direct download for all visitors and scholars
      - Member-only Studies / Free Trial: Exactly 1 download permitted across trial period
      - Student (₹350/mo) / Scholar Pro (₹750/mo) / Admin: Unlimited downloads
    """
    user = get_current_user_from_request(request)
    user_id = user.get("sub", "guest") if user else "guest"
    user_email = user.get("email", "Visiting Scholar / Guest") if user else "Visiting Scholar / Guest"
    conn = get_db()

    # 1. Fetch study data
    study = conn.execute("""
        SELECT s.id, s.slug, s.title, s.subtitle, s.study_number,
               ser.name AS series_name, s.access_level, s.summary_markdown,
               s.cover_image_url, s.total_slides
        FROM studies s
        JOIN series ser ON s.series_id = ser.id
        WHERE s.id = ? OR s.slug = ?
    """, (study_id, study_id)).fetchone()

    if not study:
        conn.close()
        raise HTTPException(status_code=404, detail="Iconograph study not found")

    sid, slug, title, subtitle, study_num, ser_name, access_level, summary, cover_img, total_slides = study

    # 2. Check On-Demand License first (bypasses quotas), then access permissions & rolling PDF download quotas
    license_footer: Optional[str] = None
    is_public = (access_level == "public" or sid == "s_ganesa_001" or slug == "ganesa-variations-in-iconography")
    lic_id_param = (request.query_params.get("license_id") or "").strip()
    lic_ok = None
    if not is_public:
        from ondemand_pdf_service import find_active_user_license, ensure_ondemand_schema
        ensure_ondemand_schema(conn)
        if lic_id_param:
            lrow = conn.execute(
                "SELECT license_id, user_name, user_email, max_downloads, download_count FROM user_pdf_licenses WHERE license_id = ? AND resource_type = 'study' AND resource_id = ? AND LOWER(status) = 'active' AND download_count < max_downloads LIMIT 1;",
                (lic_id_param, str(sid)),
            ).fetchone()
            if lrow:
                conn.execute("UPDATE user_pdf_licenses SET download_count = download_count + 1, updated_at = CURRENT_TIMESTAMP WHERE license_id = ?;", (lrow[0],))
                conn.commit()
                lic_ok = {"license_id": lrow[0], "user_name": lrow[1], "user_email": lrow[2]}
        if not lic_ok and user:
            lic_ok = find_active_user_license(conn, user.get("sub") or user.get("id"), "study", str(sid), consume=True)

        if lic_ok:
            ident = f"{lic_ok.get('user_name') or 'Archive Member'} ({lic_ok.get('user_email')})" if lic_ok.get("user_email") else (lic_ok.get("user_name") or "Archive Member")
            license_footer = f"Licensed for personal scholarly use to {ident} · Indian Iconography Archives by Five Metal Masonry"
        else:
            if not user:
                conn.close()
                raise HTTPException(
                    status_code=401,
                    detail="Authentication required. Please sign in or purchase this Study PDF On-Demand."
                )
            from download_quota_service import check_and_record_pdf_download
            ok_dl, dl_status, dl_err, license_footer = check_and_record_pdf_download(
                conn, user, download_type="study", resource_id=str(sid), record_on_allow=True
            )
            if not ok_dl:
                conn.close()
                raise HTTPException(status_code=dl_status, detail=dl_err)

    # Fetch all slides
    slides = conn.execute("""
        SELECT id, slide_number, slide_title, image_url, thumbnail_url,
               caption, extracted_ocr_text, cleaned_text, visual_elements_summary
        FROM study_slides
        WHERE study_id = ?
        ORDER BY slide_number ASC
    """, (sid,)).fetchall()

    # Fetch taxonomy mappings
    mappings = conn.execute("""
        SELECT t.canonical_name, t.iast_name, tt.name AS category,
               m.relevance_level, m.slide_numbers
        FROM study_taxonomy_mappings m
        JOIN taxonomy_terms t ON m.term_id = t.id
        JOIN taxonomy_types tt ON t.taxonomy_type_id = tt.id
        WHERE m.study_id = ?
    """, (sid,)).fetchall()

    # Record download log
    dl_id = f"dl_{uuid.uuid4().hex[:10]}"
    if user_id:
        try:
            conn.execute("""
                INSERT INTO user_downloads (id, user_id, study_id, license_ref, resolution, downloaded_at)
                VALUES (?, ?, ?, 'pdf_export', '300dpi_master', CURRENT_TIMESTAMP);
            """, (dl_id, user_id, sid))
            conn.commit()
        except Exception:
            pass
    conn.close()

    study_dict = {
        "id": sid,
        "slug": slug,
        "title": title,
        "subtitle": subtitle,
        "study_number": study_num,
        "series_name": ser_name,
        "access_level": access_level,
        "summary": summary,
        "cover_image_url": cover_img,
        "slides": [
            {
                "slide_number": sl[1],
                "slide_title": sl[2],
                "image_url": sl[3],
                "caption": sl[5],
                "raw_ocr": sl[6],
                "cleaned_text": sl[7]
            } for sl in slides
        ],
        "taxonomy": [
            {
                "term": m[0],
                "iast": m[1],
                "category": m[2]
            } for m in mappings
        ]
    }

    pdf_buffer = generate_study_pdf(study_dict, user_email=user_email)
    safe_filename = f"{slug or 'study'}_fmm_iconograph.pdf"

    return Response(
        content=pdf_buffer.getvalue(),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{safe_filename}"',
            "X-Download-License": dl_id
        }
    )

@app.get("/api/series/{series_id}/pdf")
def api_download_series_pdf(series_id: str, request: Request):
    """
    Download an entire curatorial series as a single images-only PDF:
    every plate image from every study in the series, one image per page,
    ordered by study number then slide number.
    Enforces the 1-PDF Free Trial limit (Admins, Curators, and paid Student/Scholar tiers get unlimited downloads).
    """
    _check_rate_limit(request, "plate_download", max_requests=30, window_seconds=60)
    user = get_current_user_from_request(request)
    user_role = user.get("role") if user else "guest"
    is_staff = user_role in ["admin", "curator"]
    user_id = user.get("sub") if user else None

    lic_id_param = (request.query_params.get("license_id") or "").strip()
    if not is_staff and (not user or not user_id) and not lic_id_param:
        raise HTTPException(
            status_code=401,
            detail="Please sign in or purchase this Study PDF On-Demand to download."
        )

    conn = get_db()
    license_footer: Optional[str] = None
    if not is_staff:
        from ondemand_pdf_service import find_active_user_license, ensure_ondemand_schema
        ensure_ondemand_schema(conn)
        lic_ok = None
        if lic_id_param:
            lrow = conn.execute(
                "SELECT license_id, user_name, user_email FROM user_pdf_licenses WHERE license_id = ? AND resource_type = 'series' AND LOWER(status) = 'active' AND download_count < max_downloads LIMIT 1;",
                (lic_id_param,),
            ).fetchone()
            if lrow:
                conn.execute("UPDATE user_pdf_licenses SET download_count = download_count + 1, updated_at = CURRENT_TIMESTAMP WHERE license_id = ?;", (lrow[0],))
                conn.commit()
                lic_ok = {"license_id": lrow[0], "user_name": lrow[1], "user_email": lrow[2]}
        if not lic_ok and user_id:
            lic_ok = find_active_user_license(conn, user_id, "series", str(series_id), consume=True)
        if lic_ok:
            ident = f"{lic_ok.get('user_name') or 'Archive Member'} ({lic_ok.get('user_email')})" if lic_ok.get("user_email") else (lic_ok.get("user_name") or "Archive Member")
            license_footer = f"Licensed for personal scholarly use to {ident} · Indian Iconography Archives by Five Metal Masonry"
        else:
            from download_quota_service import check_and_record_pdf_download
            ok_dl, dl_status, dl_err, license_footer = check_and_record_pdf_download(
                conn, user, download_type="study", resource_id=f"series_{series_id}", record_on_allow=True
            )
            if not ok_dl:
                conn.close()
                raise HTTPException(status_code=dl_status, detail=dl_err)

    series = None
    try:
        ser_int = int(series_id)
        series = conn.execute("SELECT id, name, slug, COALESCE(study_status, 'ongoing') FROM series WHERE id = ?", (ser_int,)).fetchone()
    except ValueError:
        pass
    if not series:
        series = conn.execute("SELECT id, name, slug, COALESCE(study_status, 'ongoing') FROM series WHERE slug = ?", (series_id,)).fetchone()

    if not series:
        conn.close()
        raise HTTPException(status_code=404, detail="Series not found")
    ser_id, ser_name, ser_slug, ser_status = series[0], series[1], series[2], series[3]
    is_ongoing_pdf = str(ser_status or "ongoing").strip().lower() == "ongoing"

    pdf_order = (
        "s.created_at DESC, s.study_number DESC, ss.slide_number ASC"
        if is_ongoing_pdf
        else "s.study_number ASC, s.id ASC, ss.slide_number ASC"
    )
    rows = conn.execute(f"""
        SELECT ss.image_url
        FROM studies s
        JOIN study_slides ss ON ss.study_id = s.id
        WHERE s.series_id = ?
        ORDER BY {pdf_order}
    """, (ser_id,)).fetchall()

    if user_id and not is_staff:
        try:
            conn.execute("""
                INSERT INTO user_downloads (id, user_id, study_id, license_ref, resolution, downloaded_at)
                VALUES (?, ?, ?, 'series_pdf', '300dpi_master', CURRENT_TIMESTAMP);
            """, (f"dl_{uuid.uuid4().hex[:10]}", user_id, f"series_{ser_id}"))
            conn.commit()
        except Exception:
            pass
    conn.close()

    image_urls = [r[0] for r in rows if r[0]]
    if not image_urls:
        raise HTTPException(status_code=404, detail="No plate images found for this series.")

    series_slug = ser_slug or ser_name
    if license_footer:
        from pdf_service import generate_image_only_pdf, sanitize_filename_part
        pdf_buf = generate_image_only_pdf(image_urls, license_footer=license_footer)
        canonical_filename = f"{sanitize_filename_part(series_slug, 'series')}.pdf"
        return StreamingResponse(
            pdf_buf,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{canonical_filename}"'},
        )
    cached_pdf_path, canonical_filename = get_or_create_series_pdf(series_slug, image_urls)

    return FileResponse(
        path=str(cached_pdf_path),
        media_type="application/pdf",
        filename=canonical_filename,
        headers={"Content-Disposition": f'attachment; filename="{canonical_filename}"'}
    )


class DownloadLimitsUpdatePayload(BaseModel):
    trial_plate_limit: Optional[int] = None
    student_monthly_plate_limit: Optional[int] = None
    student_annual_plate_limit: Optional[int] = None
    scholar_monthly_plate_limit: Optional[int] = None
    scholar_annual_plate_limit: Optional[int] = None
    student_study_pdf_limit: Optional[int] = None
    student_study_pdf_window_days: Optional[int] = None
    scholar_study_pdf_limit: Optional[int] = None
    scholar_study_pdf_window_days: Optional[int] = None
    study_pdf_min_membership_days: Optional[int] = None
    velocity_hourly_limit: Optional[int] = None
    velocity_daily_limit: Optional[int] = None
    enable_pdf_license_footer: Optional[bool] = None


@app.get("/api/membership/download-policy")
def api_public_download_policy():
    """Public: Returns current PDF download allowances for Membership Plans transparency."""
    from download_quota_service import get_download_policy
    return get_download_policy()


@app.get("/api/admin/download-limits")
def api_admin_get_download_limits(request: Request):
    """Admin: Returns all configurable PDF download quota & IP protection settings."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ("admin", "curator"):
        raise HTTPException(status_code=403, detail="Administrator access required.")
    from download_quota_service import get_download_policy
    return get_download_policy()


@app.put("/api/admin/download-limits")
def api_admin_update_download_limits(payload: DownloadLimitsUpdatePayload, request: Request):
    """Admin: Updates PDF download quotas, 45+ day gate, velocity caps, and license footer toggle."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ("admin", "curator"):
        raise HTTPException(status_code=403, detail="Administrator access required.")
    from download_quota_service import update_download_policy
    actor = user.get("email") or user.get("username") or "admin"
    updated = update_download_policy(payload.model_dump(exclude_none=True), actor=actor)
    return {"status": "updated", "policy": updated}


# ==============================================================================
# ON-DEMAND PDF DOWNLOADS: CONFIG, PRICING QUOTE, RAZORPAY CHECKOUT & LICENSES
# ==============================================================================

class OnDemandConfigUpdatePayload(BaseModel):
    enabled: Optional[bool] = None
    allow_guest_purchase: Optional[bool] = None
    plate_base_price_inr: Optional[int] = None
    compact_study_price_inr: Optional[int] = None
    standard_study_price_inr: Optional[int] = None
    flagship_study_price_inr: Optional[int] = None
    intl_plate_base_price_inr: Optional[int] = None
    intl_compact_study_price_inr: Optional[int] = None
    intl_standard_study_price_inr: Optional[int] = None
    intl_flagship_study_price_inr: Optional[int] = None
    annual_member_discount_pct: Optional[int] = None
    monthly_member_discount_pct: Optional[int] = None
    max_redownloads: Optional[int] = None
    gst_pct: Optional[int] = None
    series_tiers: Optional[Dict[str, str]] = None


class OnDemandQuotePayload(BaseModel):
    resource_type: str  # 'plate' | 'series' | 'study'
    resource_id: str
    pricing_region: Optional[str] = "IN"


class OnDemandOrderPayload(BaseModel):
    resource_type: str
    resource_id: str
    guest_email: Optional[str] = None
    guest_name: Optional[str] = None
    pricing_region: Optional[str] = "IN"


class OnDemandVerifyPayload(BaseModel):
    resource_type: str
    resource_id: str
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: Optional[str] = None
    guest_email: Optional[str] = None
    guest_name: Optional[str] = None
    pricing_region: Optional[str] = "IN"


@app.get("/api/ondemand/config")
def api_public_ondemand_config():
    """Public: Returns live On-Demand PDF rates, discounts, and enabled state."""
    from ondemand_pdf_service import get_ondemand_config
    return get_ondemand_config(include_series_list=False)


@app.get("/api/admin/ondemand/config")
def api_admin_get_ondemand_config(request: Request):
    """Admin: Returns full On-Demand PDF config including per-series tier list."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ("admin", "curator"):
        raise HTTPException(status_code=403, detail="Administrator access required.")
    from ondemand_pdf_service import get_ondemand_config
    return get_ondemand_config(include_series_list=True)


@app.put("/api/admin/ondemand/config")
def api_admin_update_ondemand_config(payload: OnDemandConfigUpdatePayload, request: Request):
    """Admin: Updates On-Demand PDF rates, discounts, and per-series tier assignments."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ("admin", "curator"):
        raise HTTPException(status_code=403, detail="Administrator access required.")
    from ondemand_pdf_service import update_ondemand_config
    actor = user.get("email") or user.get("username") or "admin"
    updated = update_ondemand_config(payload.model_dump(exclude_none=True), actor=actor)
    return {"status": "updated", "config": updated}


@app.post("/api/ondemand/quote")
def api_ondemand_quote(payload: OnDemandQuotePayload, request: Request):
    """Returns exact live On-Demand price breakdown (member discount, GST, total, or existing license)."""
    user = get_current_user_from_request(request)
    from ondemand_pdf_service import quote_ondemand_pdf
    conn = get_db()
    try:
        return quote_ondemand_pdf(conn, user, payload.resource_type, payload.resource_id, pricing_region=payload.pricing_region)
    finally:
        conn.close()


@app.post("/api/ondemand/create-order")
def api_ondemand_create_order(payload: OnDemandOrderPayload, request: Request):
    """Creates a Razorpay order for a single Plate PDF or full Study/Series PDF (requires free archive account)."""
    user = get_current_user_from_request(request)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Please sign in or create a free archive account to purchase & download an On-Demand PDF (no paid membership required).",
        )
    from ondemand_pdf_service import create_ondemand_razorpay_order
    conn = get_db()
    try:
        return create_ondemand_razorpay_order(
            conn, user, payload.resource_type, payload.resource_id,
            guest_email=payload.guest_email or user.get("email"),
            guest_name=payload.guest_name or user.get("name"),
            pricing_region=payload.pricing_region,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        conn.close()


@app.post("/api/ondemand/verify-payment")
def api_ondemand_verify_payment(payload: OnDemandVerifyPayload, request: Request):
    """Verifies Razorpay payment, issues permanent user_pdf_licenses record, and returns download URL."""
    user = get_current_user_from_request(request)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Please sign in to verify your On-Demand PDF purchase.",
        )
    from ondemand_pdf_service import verify_and_issue_ondemand_license
    conn = get_db()
    try:
        return verify_and_issue_ondemand_license(
            conn, user, payload.resource_type, payload.resource_id,
            razorpay_order_id=payload.razorpay_order_id,
            razorpay_payment_id=payload.razorpay_payment_id,
            razorpay_signature=payload.razorpay_signature,
            guest_email=payload.guest_email or user.get("email"),
            guest_name=payload.guest_name or user.get("name"),
            pricing_region=payload.pricing_region,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        conn.close()


@app.get("/api/ondemand/my-licenses")
def api_ondemand_my_licenses(request: Request):
    """Returns all active On-Demand PDF licenses owned by the signed-in user."""
    user = get_current_user_from_request(request)
    if not user:
        raise HTTPException(status_code=401, detail="Sign in to view your licensed PDF downloads.")
    uid = str(user.get("sub") or user.get("id") or "")
    from ondemand_pdf_service import list_user_ondemand_licenses
    conn = get_db()
    try:
        return {"licenses": list_user_ondemand_licenses(conn, uid)}
    finally:
        conn.close()


@app.get("/api/plates/{plate_id}")
def api_get_single_plate(plate_id: str, request: Request):
    """Returns structured archival plate & editorial metadata with server-side membership gating."""
    user = get_current_user_from_request(request)
    user_role = user.get("role") if user else "guest"
    is_staff = user_role in ["admin", "curator"]
    user_id = user.get("sub") if user else None

    conn = get_db()
    try:
        ensure_editorial_columns(conn)
        has_active_sub = False
        if user_id:
            sub_row = conn.execute("""
                SELECT tier FROM user_subscriptions
                WHERE user_id = ? AND status = 'active'
                  AND (next_billing_date IS NULL OR next_billing_date >= CURRENT_TIMESTAMP)
                ORDER BY created_at DESC LIMIT 1;
            """, (user_id,)).fetchone()
            if sub_row and sub_row[0]:
                has_active_sub = True

        row = conn.execute("""
            SELECT sl.id, sl.study_id, sl.slide_number, sl.slide_title, sl.image_url, sl.thumbnail_url,
                   sl.caption, sl.extracted_ocr_text, sl.is_public,
                   sl.overview, sl.plate_text, sl.additional_notes, sl.plate_references,
                   sl.iconographic_tags, sl.review_status, sl.content_version,
                   st.title AS study_title, st.study_number, st.access_level, st.created_at,
                   ser.id AS series_id, ser.name AS series_name, ser.slug AS series_slug,
                   COALESCE(ser.study_status, 'ongoing') AS series_study_status,
                   COALESCE(sl.is_front_matter, FALSE) AS is_front_matter,
                   sl.front_matter_label
            FROM study_slides sl
            JOIN studies st ON st.id = sl.study_id
            LEFT JOIN series ser ON ser.id = st.series_id
            WHERE sl.id = ? LIMIT 1;
        """, (plate_id,)).fetchone()

        if not row:
            raise HTTPException(status_code=404, detail="Plate not found")

        (
            pid, st_id, sl_num, sl_title, img_url, thumb_url,
            caption, raw_ocr, is_pub,
            ed_overview, ed_plate_text, ed_add_notes, ed_refs,
            ed_tags, ed_status, ed_ver,
            st_title, st_num, acc_lvl, st_created,
            ser_id, ser_name, ser_slug, ser_status,
            raw_is_fm, raw_fm_label
        ) = row

        can_access = bool(is_staff or has_active_sub or is_pub or acc_lvl == "public" or st_id == "s_ganesa_001")
        ov_val = (ed_overview or clean_archival_text(caption or "")).strip()
        pt_val = (ed_plate_text or "").strip()
        rev_st = (ed_status or "reviewed").strip().lower()
        add_nt = (ed_add_notes or "").strip() if (rev_st == "reviewed" or is_staff) else ""
        rf_val = (ed_refs or "").strip()
        tags_list = parse_tags_json(ed_tags)
        pub_date = st_created.strftime("%d %b %Y") if hasattr(st_created, "strftime") else None

        gitd_bundle = None
        ayudha_bundle = None
        if can_access:
            try:
                from gitd_profile_service import get_plate_gitd_bundle
                b = get_plate_gitd_bundle(conn, pid)
                if b.get("has_gitd_data"):
                    gitd_bundle = b
            except Exception:
                pass
            try:
                from ayudha_profile_service import get_plate_ayudha_bundle
                ab = get_plate_ayudha_bundle(conn, pid)
                if ab.get("has_ayudha_data"):
                    ayudha_bundle = ab
            except Exception:
                pass
            tandava_bundle = None
            try:
                from tandava_profile_service import get_plate_tandava_payload
                tb = get_plate_tandava_payload(conn, pid)
                if tb and tb.get("has_tandava_data"):
                    tandava_bundle = tb
            except Exception:
                pass
            mythics_bundle = None
            try:
                from mythics_profile_service import get_plate_mythics_bundle
                mb = get_plate_mythics_bundle(conn, pid)
                if mb and mb.get("has_mythics_data"):
                    mythics_bundle = mb
            except Exception:
                pass
        else:
            tandava_bundle = None
            mythics_bundle = None

        from gitd_profile_service import (
            format_display_plate_number,
            normalize_plate_label_for_display,
            to_roman_lower,
        )
        is_ongoing_ser = str(ser_status or "ongoing").strip().lower() == "ongoing"
        is_fm_slide = (not is_ongoing_ser) and bool(raw_is_fm)

        if is_fm_slide:
            resolved_plate_num = None
            disp_badge = (raw_fm_label or "").strip() or "Front Matter"
            disp_study_num = st_num or disp_badge
        elif is_ongoing_ser:
            resolved_plate_num = sl_num or 1
            if st_num:
                m_pnum = re.search(r"(\d+)\s*$", str(st_num).strip())
                if m_pnum:
                    resolved_plate_num = int(m_pnum.group(1))
            disp_badge = format_display_plate_number(resolved_plate_num)
            disp_study_num = normalize_plate_label_for_display(st_num) or disp_badge
        else:
            # Completed series content plate: compute 1-based rank among non-front-matter slides
            rank_row = conn.execute(
                """
                SELECT COUNT(*)
                FROM study_slides sl2
                JOIN studies st2 ON st2.id = sl2.study_id
                WHERE st2.series_id = ?
                  AND COALESCE(sl2.is_front_matter, FALSE) = FALSE
                  AND (
                      st2.id < ?
                      OR (st2.id = ? AND (sl2.slide_number < ? OR (sl2.slide_number = ? AND sl2.id <= ?)))
                  )
                """,
                (ser_id, st_id, st_id, sl_num or 1, sl_num or 1, pid),
            ).fetchone()
            resolved_plate_num = int(rank_row[0] or 1) if rank_row else (sl_num or 1)
            disp_badge = format_display_plate_number(resolved_plate_num)
            disp_study_num = normalize_plate_label_for_display(st_num) or disp_badge
            if disp_study_num.lower().startswith("index"):
                disp_study_num = disp_badge

        return {
            "id": pid,
            "slide_id": pid,
            "study_id": st_id,
            "study_title": clean_archival_title(st_title or ""),
            "study_number": disp_study_num,
            "series_id": ser_id,
            "series_name": ser_name or "Indian Iconography Archives",
            "series_slug": ser_slug or "archive",
            "series_study_status": str(ser_status or "ongoing").strip().lower(),
            "is_front_matter": is_fm_slide,
            "front_matter_label": (raw_fm_label or "").strip() or None if is_fm_slide else None,
            "plate_number": resolved_plate_num,
            "plate_badge": disp_badge,
            "slide_number": sl_num or 1,
            "title": clean_archival_title(sl_title or st_title or disp_badge),
            "image_url": img_url if can_access else None,
            "thumbnail_url": thumb_url or img_url,
            "overview": ov_val if can_access else ((ov_val[:160] + "...") if len(ov_val) > 160 else ov_val),
            "plate_text": pt_val if can_access else "",
            "additional_notes": add_nt if can_access else "",
            "references": rf_val if can_access else "",
            "iconographic_tags": tags_list if can_access else tags_list[:3],
            "raw_ocr_text": raw_ocr if is_staff else None,
            "review_status": rev_st,
            "content_version": int(ed_ver or 1),
            "published_date": pub_date,
            "is_public": bool(is_pub),
            "can_access": can_access,
            "gitd": gitd_bundle,
            "ayudha": ayudha_bundle,
            "tandava": tandava_bundle,
            "mythics": mythics_bundle,
        }
    finally:
        conn.close()


class EditorialPlateUpdatePayload(BaseModel):
    overview: Optional[str] = None
    plate_text: Optional[str] = None
    additional_notes: Optional[str] = None
    references: Optional[str] = None
    iconographic_tags: Optional[List[str]] = None
    review_status: Optional[str] = None


@app.get("/api/tandava/index")
def api_tandava_karana_index(
    request: Request,
    q: Optional[str] = None,
    set_number: Optional[int] = None,
):
    """Section 15: Dynamically generated 108 Tandava Karana Index from approved child records."""
    user = get_current_user_from_request(request)
    has_full_access = bool(
        user and (
            user.get("role") in ("admin", "curator")
            or user.get("has_full_access")
            or str(user.get("membership_tier") or "").lower() in ("scholar", "student", "trial", "patron")
        )
    )
    from tandava_profile_service import get_tandava_karana_index
    conn = get_db()
    try:
        return get_tandava_karana_index(conn, q=q, set_number=set_number, has_full_access=has_full_access)
    finally:
        conn.close()


@app.get("/api/tandava/completeness")
def api_tandava_completeness_report(request: Request):
    """Section 20: Backend Completeness Validation Report for 108 Tandava."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ("admin", "curator"):
        raise HTTPException(status_code=403, detail="Curator or Administrator access required.")
    from tandava_profile_service import generate_tandava_completeness_report
    return generate_tandava_completeness_report()


def _user_has_dictionary_member_access(request: Request) -> bool:
    user = get_current_user_from_request(request)
    if not user:
        return False
    return bool(
        user.get("role") in ("admin", "curator")
        or user.get("has_full_access")
        or str(user.get("membership_tier") or "").lower() in ("scholar", "student", "trial", "patron")
    )


@app.get("/api/dictionary/entries")
def api_dictionary_entries(
    request: Request,
    q: str = "",
    letter: str = "All",
    category: str = "all",
    page: int = 1,
    page_size: int = 24,
):
    """DICTIONARY_V1: Authorised alphabetical, category, and full-text query for Dictionary View."""
    from dictionary_profile_service import query_dictionary_entries
    has_access = _user_has_dictionary_member_access(request)
    return query_dictionary_entries(
        has_member_access=has_access,
        q=q,
        letter=letter,
        category=category,
        page=page,
        page_size=page_size,
    )


@app.get("/api/dictionary/eligible-terms")
def api_dictionary_eligible_terms(request: Request):
    """DICTIONARY_V1: Lightweight index of authorised terms eligible for the contextual [book] icon."""
    from dictionary_profile_service import get_eligible_dictionary_terms_index
    has_access = _user_has_dictionary_member_access(request)
    terms = get_eligible_dictionary_terms_index(has_member_access=has_access)
    return {"count": len(terms), "has_member_access": has_access, "terms": terms}


@app.get("/api/dictionary/contextual")
def api_dictionary_contextual_definition(request: Request, term: str = ""):
    """DICTIONARY_V1: Authorised contextual definition lookup for iconographic tag [book] icon."""
    from dictionary_profile_service import lookup_contextual_definition
    has_access = _user_has_dictionary_member_access(request)
    return lookup_contextual_definition(term=term, has_member_access=has_access)


@app.get("/api/dictionary/plates/{plate_id}")
def api_dictionary_plate_entries(plate_id: str, request: Request):
    """DICTIONARY_V1: Approved dictionary entries & normalised bounding boxes for a source plate."""
    from dictionary_profile_service import get_plate_dictionary_entries
    has_access = _user_has_dictionary_member_access(request)
    return get_plate_dictionary_entries(plate_id=plate_id, has_member_access=has_access)


@app.get("/api/dictionary/revisions")
def api_dictionary_revisions(request: Request):
    """DICTIONARY_V1: Admin/curator batch ingestion revision history."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ("admin", "curator"):
        raise HTTPException(status_code=403, detail="Curator or Administrator access required.")
    from dictionary_profile_service import ensure_dictionary_schema
    conn = get_db()
    try:
        ensure_dictionary_schema(conn)
        rows = conn.execute(
            """
            SELECT revision_id, profile_id, profile_version, status, model_used,
                   total_plates, definition_plates, non_definition_plates,
                   total_cards, total_entries, quarantined_plates, started_at, completed_at
            FROM dictionary_batch_runs
            ORDER BY started_at DESC
            LIMIT 25;
            """
        ).fetchall()
        return {
            "revisions": [
                {
                    "revision_id": r[0], "profile_id": r[1], "profile_version": r[2],
                    "status": r[3], "model_used": r[4], "total_plates": r[5],
                    "definition_plates": r[6], "non_definition_plates": r[7],
                    "total_cards": r[8], "total_entries": r[9], "quarantined_plates": r[10],
                    "started_at": str(r[11]), "completed_at": str(r[12]) if r[12] else None,
                }
                for r in rows
            ]
        }
    finally:
        conn.close()


@app.post("/api/admin/dictionary/rollback/{revision_id}")
def api_admin_dictionary_rollback(revision_id: str, request: Request):
    """DICTIONARY_V1: Atomic rollback of a dictionary batch revision (DICT-126)."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ("admin", "curator"):
        raise HTTPException(status_code=403, detail="Curator or Administrator access required.")
    from dictionary_profile_service import rollback_dictionary_revision
    try:
        return rollback_dictionary_revision(revision_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.put("/api/admin/plates/{plate_id}/editorial")
def api_admin_update_plate_editorial(plate_id: str, payload: EditorialPlateUpdatePayload, request: Request):
    """
    Admin/Curator editorial workflow endpoint:
    Updates reviewed overview, faithful plate_text, verified additional_notes, references,
    and controlled iconographic_tags while preserving raw extracted_ocr_text untouched
    and incrementing content_version.
    """
    from datetime import datetime, timezone

    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ["admin", "curator"]:
        raise HTTPException(status_code=403, detail="Admin or Curator access required.")

    conn = get_db()
    try:
        ensure_editorial_columns(conn)
        cur = conn.execute(
            """
            SELECT overview, plate_text, additional_notes, plate_references, iconographic_tags, review_status, content_version
            FROM study_slides WHERE id = ? LIMIT 1;
            """,
            (plate_id,),
        ).fetchone()
        if not cur:
            raise HTTPException(status_code=404, detail="Plate not found")

        new_ov = payload.overview.strip() if payload.overview is not None else cur[0]
        new_pt = payload.plate_text.strip() if payload.plate_text is not None else cur[1]
        new_an = (payload.additional_notes.strip() or None) if payload.additional_notes is not None else cur[2]
        new_rf = (payload.references.strip() or None) if payload.references is not None else cur[3]
        new_tg = json.dumps(payload.iconographic_tags, ensure_ascii=False) if payload.iconographic_tags is not None else cur[4]
        new_st = (payload.review_status or cur[5] or "reviewed").strip().lower()
        if new_st not in {"draft", "pending_review", "reviewed"}:
            raise HTTPException(status_code=400, detail="review_status must be 'draft', 'pending_review', or 'reviewed'.")
        new_ver = int(cur[6] or 1) + 1
        now_utc = datetime.now(timezone.utc).replace(tzinfo=None)

        conn.execute(
            """
            UPDATE study_slides
            SET overview = ?, plate_text = ?, additional_notes = ?, plate_references = ?,
                iconographic_tags = ?, review_status = ?, last_reviewed_at = ?, content_version = ?
            WHERE id = ?;
            """,
            (new_ov, new_pt, new_an, new_rf, new_tg, new_st, now_utc, new_ver, plate_id),
        )
        try:
            reindex_plate_search_document(conn, plate_id)
        except Exception:
            pass
        conn.commit()
        return {"status": "success", "plate_id": plate_id, "review_status": new_st, "content_version": new_ver, "reindexed": True}
    finally:
        conn.close()


@app.get("/api/plates/{plate_id}/download")
def api_download_plate(plate_id: str, request: Request, format: str = "pdf"):
    """
    Download an individual plate strictly as a standalone single-page PDF,
    with canonical naming convention:
    {series_slug}_plate_{number:02d}_{title}.pdf

    STRICT CANONICAL POLICY:
    Direct image downloads (.png/.jpg) are forbidden. All user downloads
    must strictly be served as PDFs (single-plate PDF, study PDF, or series PDF).

    DOWNLOAD QUOTA ENFORCEMENT:
    - Free Trial members: Exactly 1 single-plate PDF download allowed across the trial period.
    - Paid Student / Scholar Pro / Admin: Unlimited downloads.
    - Guest users (not signed in): Prompt to sign in / activate 7-Day Free Trial.
    """
    _check_rate_limit(request, "plate_download", max_requests=30, window_seconds=60)
    user = get_current_user_from_request(request)
    user_role = user.get("role") if user else "guest"
    is_admin = user_role in ["admin", "curator"]
    user_id = user.get("sub") if user else None

    conn = get_db()
    row = conn.execute("""
        SELECT ss.id, ss.slide_number, ss.slide_title, ss.image_url, ser.slug, ser.name, s.id
        FROM study_slides ss
        JOIN studies s ON ss.study_id = s.id
        LEFT JOIN series ser ON s.series_id = ser.id
        WHERE ss.id = ?
    """, (plate_id,)).fetchone()

    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Plate not found")

    pid, slide_num, slide_title, image_url, ser_slug, ser_name, study_id = row
    series_slug = ser_slug or ser_name or "series"

    license_footer: Optional[str] = None
    lic_id_param = (request.query_params.get("license_id") or "").strip()
    if not is_admin:
        from ondemand_pdf_service import find_active_user_license, ensure_ondemand_schema
        ensure_ondemand_schema(conn)
        lic_ok = None
        if lic_id_param:
            lrow = conn.execute(
                "SELECT license_id, user_name, user_email FROM user_pdf_licenses WHERE license_id = ? AND resource_type = 'plate' AND resource_id = ? AND LOWER(status) = 'active' AND download_count < max_downloads LIMIT 1;",
                (lic_id_param, str(pid)),
            ).fetchone()
            if lrow:
                conn.execute("UPDATE user_pdf_licenses SET download_count = download_count + 1, updated_at = CURRENT_TIMESTAMP WHERE license_id = ?;", (lrow[0],))
                conn.commit()
                lic_ok = {"license_id": lrow[0], "user_name": lrow[1], "user_email": lrow[2]}
        if not lic_ok and user_id:
            lic_ok = find_active_user_license(conn, user_id, "plate", str(pid), consume=True)
        if lic_ok:
            ident = f"{lic_ok.get('user_name') or 'Archive Member'} ({lic_ok.get('user_email')})" if lic_ok.get("user_email") else (lic_ok.get("user_name") or "Archive Member")
            license_footer = f"Licensed for personal scholarly use to {ident} · Indian Iconography Archives by Five Metal Masonry"
        else:
            if not user or not user_id:
                conn.close()
                raise HTTPException(
                    status_code=401,
                    detail="Please sign in or purchase this Plate PDF On-Demand."
                )
            from download_quota_service import check_and_record_pdf_download
            ok_dl, dl_status, dl_err, license_footer = check_and_record_pdf_download(
                conn, user, download_type="plate", resource_id=str(pid), record_on_allow=True
            )
            if not ok_dl:
                conn.close()
                raise HTTPException(status_code=dl_status, detail=dl_err)

    try:
        if license_footer:
            from pdf_service import generate_image_only_pdf, sanitize_filename_part
            pdf_buf = generate_image_only_pdf([image_url], license_footer=license_footer)
            safe_ser = sanitize_filename_part(series_slug, "series")
            safe_title = sanitize_filename_part(slide_title or f"plate_{slide_num or 1}", "plate")
            filename = f"{safe_ser}_plate_{int(slide_num or 1):02d}_{safe_title}.pdf"
            dl_id = f"dl_pl_{uuid.uuid4().hex[:8]}"
            conn.close()
            return StreamingResponse(
                pdf_buf,
                media_type="application/pdf",
                headers={
                    "Content-Disposition": f'attachment; filename="{filename}"',
                    "X-Download-License": dl_id,
                },
            )
        file_path, filename, media_type = get_or_create_plate_file(
            plate_id=pid,
            series_slug=series_slug,
            slide_number=slide_num or 1,
            slide_title=slide_title or f"plate_{slide_num or 1}",
            image_url=image_url,
            format_type="pdf" # Strictly enforce PDF format; no direct images
        )
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=f"Failed to prepare plate download: {str(e)}")

    # Record download in user_downloads for quota tracking and licensing
    dl_id = f"dl_pl_{uuid.uuid4().hex[:8]}"
    if user_id:
        try:
            conn.execute("""
                INSERT INTO user_downloads (id, user_id, study_id, slide_id, license_ref, resolution, downloaded_at)
                VALUES (?, ?, ?, ?, ?, '300_dpi', CURRENT_TIMESTAMP);
            """, (dl_id, user_id, study_id or "study", pid, dl_id))
            conn.commit()
        except Exception as e:
            print(f"[user_downloads] Error logging plate download: {e}")

    conn.close()

    return FileResponse(
        path=str(file_path),
        media_type="application/pdf",
        filename=filename,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Download-License": dl_id
        }
    )


_taxonomy_cache = None
_taxonomy_cache_time = 0

@app.get("/api/taxonomy/hierarchy")
def api_taxonomy_hierarchy():
    global _taxonomy_cache, _taxonomy_cache_time
    now = time.time()
    if _taxonomy_cache and (now - _taxonomy_cache_time < 300):
        return _taxonomy_cache

    conn = get_db()
    series = conn.execute("SELECT id, slug, name, scope, status FROM series ORDER BY sort_order ASC").fetchall()
    categories = conn.execute("SELECT id, code, name FROM taxonomy_types ORDER BY id ASC").fetchall()
    terms = conn.execute("""
        SELECT t.id, t.canonical_name, t.iast_name, t.slug, tt.code, t.parent_id
        FROM taxonomy_terms t
        JOIN taxonomy_types tt ON t.taxonomy_type_id = tt.id
        WHERE t.is_active = TRUE
        ORDER BY t.display_order ASC
    """).fetchall()
    dictionary = conn.execute("SELECT id, slug, headword, iast_headword, part_of_speech, definition FROM dictionary_entries").fetchall()
    conn.close()

    res = {
        "series": [{"id": s[0], "slug": s[1], "name": s[2], "scope": s[3], "status": s[4]} for s in series],
        "categories": [{"id": c[0], "code": c[1], "name": c[2]} for c in categories],
        "terms": [{"id": t[0], "name": t[1], "iast": t[2], "slug": t[3], "category": t[4], "parent_id": t[5]} for t in terms],
        "dictionary": [{"id": d[0], "slug": d[1], "headword": d[2], "iast": d[3], "pos": d[4], "definition": d[5]} for d in dictionary]
    }
    _taxonomy_cache = res
    _taxonomy_cache_time = now
    return res

# ----------------------------------------------------------------------------
# 1.1 STUDENT MEMBERSHIP VERIFICATION & ONBOARDING WORKFLOW
# ----------------------------------------------------------------------------

@app.post("/api/membership/student-apply")
async def api_student_apply(
    request: Request,
    institution_name: str = Form(...),
    proof_file: Optional[UploadFile] = File(None),
    id_proof_file: Optional[UploadFile] = File(None)
):
    """
    Onboarding: Student Tier application (₹350/mo).
    1. Authenticates applicant and ensures user record exists.
    2. Enforces unique email check (duplicate email prevention).
    3. Runs LLM Gemini Vision analysis on the uploaded Student ID to extract:
       - Student Name
       - University / Institution Name
       - Student ID / Roll Number
       - ID Card Hash (SHA-256) to prevent duplicate ID cards across accounts.
    4. Uploads document to GCS/Storage.
    5. Places subscription into 'pending_approval' for Curator review with LLM audit data.
    """
    user = get_current_user_from_request(request)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required. Please sign in before applying.")

    actual_proof = proof_file or id_proof_file
    if not actual_proof:
        raise HTTPException(status_code=400, detail="Student ID proof document is required.")

    user_id = user["sub"]
    user_email = user.get("email", "").strip().lower()
    user_name = user.get("name") or user.get("full_name", "Student Scholar")

    # Read proof bytes
    proof_bytes = await actual_proof.read()
    if not proof_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    # 1. Calculate document SHA-256 hash for duplicate ID detection
    import hashlib
    doc_hash = hashlib.sha256(proof_bytes).hexdigest()

    conn = get_db()

    # 1. Ensure user row exists in 'users' table to maintain foreign key integrity
    user_in_db = conn.execute("SELECT id FROM users WHERE id = ?;", (user_id,)).fetchone()
    if not user_in_db:
        # Check if email is already registered to a different account
        by_email = conn.execute("SELECT id FROM users WHERE LOWER(email) = ?;", (user_email,)).fetchone()
        if by_email and by_email[0] != user_id:
            conn.close()
            raise HTTPException(
                status_code=400,
                detail="Duplicate email detected: This email address is already associated with an existing account. Please sign in with that account."
            )
        else:
            conn.execute("""
                INSERT INTO users (id, email, full_name, role)
                VALUES (?, ?, ?, 'scholar')
                ON CONFLICT (email) DO UPDATE SET full_name = EXCLUDED.full_name;
            """, (user_id, user_email, user_name))

    # 2. Check if this user already has an active or approved subscription
    existing_for_user = conn.execute("""
        SELECT id, status, verification_status FROM user_subscriptions 
        WHERE user_id = ?;
    """, (user_id,)).fetchone()

    if existing_for_user and existing_for_user[1] in ['active', 'approved']:
        conn.close()
        raise HTTPException(
            status_code=400,
            detail=f"You already have an {existing_for_user[1]} student subscription. Duplicate applications are not allowed."
        )

    # 3. Prevent duplicate emails across different user accounts
    dup_email_sub = conn.execute("""
        SELECT s.id FROM user_subscriptions s 
        JOIN users u ON s.user_id = u.id 
        WHERE LOWER(u.email) = ? AND s.user_id != ? AND s.status != 'rejected';
    """, (user_email, user_id)).fetchone()

    if dup_email_sub:
        conn.close()
        raise HTTPException(
            status_code=400,
            detail="Duplicate email detected: An application under this email address already exists. Please sign in to your existing account."
        )

    # 4. Prevent duplicate ID cards (same student ID document used by multiple accounts)
    dup_id_card = conn.execute("""
        SELECT user_id, institution_name, id FROM user_subscriptions 
        WHERE id_card_hash = ? AND user_id != ?;
    """, (doc_hash, user_id)).fetchone()

    if dup_id_card:
        conn.close()
        raise HTTPException(
            status_code=400,
            detail="Duplicate ID detected: This student ID document has already been submitted by another account. Please upload your own authentic ID card."
        )

    # 4. LLM Verification via Google Gemini Vision
    from student_verification_service import verify_student_id_proof
    llm_analysis = verify_student_id_proof(proof_bytes, actual_proof.filename or "student_id.jpg")

    extracted_name = llm_analysis.get("student_name")
    extracted_inst = llm_analysis.get("institution_name")
    extracted_id_no = llm_analysis.get("id_number")
    is_valid_id = llm_analysis.get("is_valid_student_id", True)
    verif_notes = llm_analysis.get("notes", "")

    # Reject blatant non-ID documents flagged by LLM
    if not is_valid_id and "reject" in verif_notes.lower():
        conn.close()
        raise HTTPException(
            status_code=400,
            detail=f"Verification Failed: The uploaded document does not appear to be a valid Student ID card. ({verif_notes})"
        )

    # 5. Store document using storage_service (GCS / Supabase / Local)
    from storage_service import upload_image
    proof_url, storage_err = upload_image(
        proof_bytes,
        filename=actual_proof.filename or f"proof_{user_id}.jpg",
        content_type=actual_proof.content_type,
        folder="student_proofs"
    )

    final_institution = extracted_inst or institution_name

    # 6. Check existing subscription record for this user
    existing = conn.execute("SELECT id, status, verification_status FROM user_subscriptions WHERE user_id = ?", (user_id,)).fetchone()
    sub_id = existing[0] if existing else f"sub_std_{uuid.uuid4().hex[:8]}"

    if existing:
        conn.execute("""
            UPDATE user_subscriptions
            SET tier = 'student', status = 'pending_approval', verification_status = 'pending',
                institution_name = ?, id_proof_url = ?, amount_inr = 350.0,
                billing_cycle = 'monthly', id_card_hash = ?,
                llm_extracted_name = ?, llm_extracted_institution = ?,
                llm_extracted_id_number = ?, llm_verification_status = 'verified_by_llm',
                llm_verification_notes = ?
            WHERE id = ?;
        """, (
            final_institution, proof_url, doc_hash,
            extracted_name, extracted_inst, extracted_id_no, verif_notes, sub_id
        ))
    else:
        conn.execute("""
            INSERT INTO user_subscriptions (
                id, user_id, tier, status, verification_status, institution_name,
                id_proof_url, amount_inr, billing_cycle, payment_method, id_card_hash,
                llm_extracted_name, llm_extracted_institution, llm_extracted_id_number,
                llm_verification_status, llm_verification_notes
            ) VALUES (?, ?, 'student', 'pending_approval', 'pending', ?, ?, 350.0, 'monthly', 'student_proof', ?, ?, ?, ?, 'verified_by_llm', ?);
        """, (
            sub_id, user_id, final_institution, proof_url, doc_hash,
            extracted_name, extracted_inst, extracted_id_no, verif_notes
        ))

    conn.close()

    send_student_application_received(user_email, extracted_name or user_name, final_institution)

    return {
        "status": "success",
        "message": f"Student ID verified and submitted! Recognized: {extracted_name or user_name} ({final_institution}). Your ₹350/mo Student tier application is now pending curator approval.",
        "subscription_id": sub_id,
        "tier": "student",
        "verification_status": "pending",
        "llm_extracted": {
            "name": extracted_name,
            "institution": extracted_inst,
            "id_number": extracted_id_no,
            "notes": verif_notes
        }
    }

_STUDENT_WORKFLOW_COLS_READY = False


def _ensure_student_workflow_columns(conn) -> None:
    """Idempotently adds 48h payment window, reminder tracking, and dormancy columns to user_subscriptions."""
    global _STUDENT_WORKFLOW_COLS_READY
    if _STUDENT_WORKFLOW_COLS_READY:
        return
    alters = [
        "ALTER TABLE user_subscriptions ADD COLUMN IF NOT EXISTS payment_due_at TIMESTAMP;",
        "ALTER TABLE user_subscriptions ADD COLUMN IF NOT EXISTS reminder_count INTEGER DEFAULT 0;",
        "ALTER TABLE user_subscriptions ADD COLUMN IF NOT EXISTS last_reminder_sent_at TIMESTAMP;",
        "ALTER TABLE user_subscriptions ADD COLUMN IF NOT EXISTS dormant_at TIMESTAMP;",
        "ALTER TABLE user_subscriptions ADD COLUMN IF NOT EXISTS review_notes TEXT;",
    ]
    for stmt in alters:
        try:
            conn.execute(stmt)
        except Exception:
            pass
    try:
        conn.commit()
    except Exception:
        pass
    _STUDENT_WORKFLOW_COLS_READY = True


def _create_student_payment_link(sub_id: str, user_id: str, due_dt_utc: datetime) -> str:
    """Generates a time-limited signed 48-hour payment link for approved students."""
    import jwt as _jwt
    from config import JWT_SECRET_KEY
    exp_ts = int(due_dt_utc.replace(tzinfo=timezone.utc).timestamp()) if due_dt_utc.tzinfo is None else int(due_dt_utc.timestamp())
    tok = _jwt.encode(
        {"typ": "student_payment_link", "sub_id": sub_id, "user_id": user_id, "exp": exp_ts},
        JWT_SECRET_KEY,
        algorithm="HS256",
    )
    return f"{APP_BASE_URL.rstrip('/')}/membership?student_pay={tok}"


def _fmt_due_utc_ist(due_dt_utc: datetime) -> str:
    dt_utc = due_dt_utc.replace(tzinfo=timezone.utc) if due_dt_utc.tzinfo is None else due_dt_utc.astimezone(timezone.utc)
    dt_ist = dt_utc + timedelta(hours=5, minutes=30)
    return dt_ist.strftime("%d %b %Y, %I:%M %p IST")


def _compute_student_workflow_state(vstatus: Optional[str], status: Optional[str]) -> str:
    vs = (vstatus or "pending").strip().lower()
    st = (status or "").strip().lower()
    if vs == "rejected" or st == "rejected":
        return "rejected"
    if st == "active":
        return "active"
    if st == "dormant":
        return "dormant"
    if vs == "approved" or st == "approved":
        return "awaiting_payment"
    return "pending"


@app.get("/api/student/payment-link/validate")
def api_validate_student_payment_link(token: str = Query(..., min_length=10)):
    """Validates a 48-hour signed student payment link emailed upon approval or reminder."""
    import jwt as _jwt
    from config import JWT_SECRET_KEY

    try:
        payload = _jwt.decode(token, JWT_SECRET_KEY, algorithms=["HS256"])
        if payload.get("typ") != "student_payment_link":
            raise ValueError("Invalid token type")
    except _jwt.ExpiredSignatureError:
        return {
            "valid": False,
            "state": "expired_dormant",
            "message": "This 48-hour direct email payment link has expired and your application is now Dormant. Your Student ID approval remains on file — sign in below and complete payment anytime to self-activate automatically.",
        }
    except Exception:
        return {
            "valid": False,
            "state": "invalid",
            "message": "This payment link is invalid. Sign in below to check your Student membership status.",
        }

    sub_id = payload.get("sub_id")
    conn = get_db()
    try:
        _ensure_student_workflow_columns(conn)
        row = conn.execute(
            """
            SELECT status, verification_status, payment_due_at
            FROM user_subscriptions WHERE id = ? LIMIT 1;
            """,
            (sub_id,),
        ).fetchone()
        if not row:
            return {"valid": False, "state": "invalid", "message": "Student application record not found."}
        st, vs, due_at = (row[0] or "").lower(), (row[1] or "").lower(), row[2]
        if st == "active":
            return {"valid": False, "state": "already_active", "message": "Your Student Scholar membership is already active!"}
        if st == "dormant" or vs != "approved":
            return {
                "valid": False,
                "state": "expired_dormant",
                "message": "This 48-hour direct email payment link has expired and your application is currently Dormant. Your Student ID approval remains on file — sign in below and complete payment anytime to self-activate automatically.",
            }
        now_naive = datetime.now(timezone.utc).replace(tzinfo=None)
        if due_at and hasattr(due_at, "timestamp"):
            due_naive = due_at.replace(tzinfo=None) if getattr(due_at, "tzinfo", None) else due_at
            if now_naive >= due_naive:
                return {
                    "valid": False,
                    "state": "expired_dormant",
                    "message": "This 48-hour payment window has closed and your application is moving to Dormant. Sign in below to pay and self-activate automatically.",
                }
            hrs_left = max(1, int((due_naive - now_naive).total_seconds() // 3600))
            return {
                "valid": True,
                "state": "awaiting_payment",
                "hours_remaining": hrs_left,
                "payment_due_display": _fmt_due_utc_ist(due_naive),
                "message": f"Student ID approved! Complete payment below within {hrs_left}h (by {_fmt_due_utc_ist(due_naive)}) to activate Student Scholar access.",
            }
        return {
            "valid": True,
            "state": "awaiting_payment",
            "hours_remaining": 48,
            "message": "Student ID approved! Sign in and complete payment below to activate Student Scholar access.",
        }
    finally:
        conn.close()


@app.get("/api/admin/student-applications")
def api_get_student_applications(request: Request):
    """
    Admin & Curator review queue for submitted student IDs with 48h payment window & dormancy telemetry.
    """
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ["admin", "curator"]:
        raise HTTPException(status_code=403, detail="Forbidden: Reserved for Administrators and Curators.")

    conn = get_db()
    _ensure_student_workflow_columns(conn)
    rows = conn.execute("""
        SELECT s.id, s.user_id, u.full_name, u.email, s.institution_name,
               s.id_proof_url, s.verification_status, s.status, s.amount_inr,
               s.created_at, s.verified_by, s.verified_at,
               s.llm_extracted_name, s.llm_extracted_institution,
               s.llm_extracted_id_number, s.llm_verification_status, s.llm_verification_notes,
               s.payment_due_at, COALESCE(s.reminder_count, 0), s.last_reminder_sent_at,
               s.dormant_at, s.review_notes
        FROM user_subscriptions s
        LEFT JOIN users u ON s.user_id = u.id
        WHERE s.tier = 'student'
        ORDER BY s.created_at DESC;
    """).fetchall()
    conn.close()

    now_naive = datetime.now(timezone.utc).replace(tzinfo=None)
    apps = []
    for r in rows:
        due_at = r[17]
        hrs_left = None
        due_disp = None
        if due_at and hasattr(due_at, "strftime"):
            due_naive = due_at.replace(tzinfo=None) if getattr(due_at, "tzinfo", None) else due_at
            hrs_left = round((due_naive - now_naive).total_seconds() / 3600.0, 1)
            due_disp = _fmt_due_utc_ist(due_naive)
        wf_state = _compute_student_workflow_state(r[6], r[7])
        apps.append({
            "id": r[0],
            "user_id": r[1],
            "full_name": r[2] or "Scholar Applicant",
            "email": r[3] or "N/A",
            "institution_name": r[4] or "Academic Institution",
            "id_proof_url": r[5],
            "verification_status": r[6] or "pending",
            "status": r[7],
            "workflow_state": wf_state,
            "amount_inr": r[8] or 149.0,
            "created_at": str(r[9]),
            "verified_by": r[10],
            "verified_at": str(r[11]) if r[11] else None,
            "llm_name": r[12],
            "llm_institution": r[13],
            "llm_id_number": r[14],
            "llm_status": r[15],
            "llm_notes": r[16],
            "payment_due_at": str(due_at) if due_at else None,
            "payment_due_display": due_disp,
            "hours_remaining": hrs_left,
            "reminder_count": int(r[18] or 0),
            "last_reminder_sent_at": str(r[19]) if r[19] else None,
            "dormant_at": str(r[20]) if r[20] else None,
            "review_notes": r[21],
        })

    return {"status": "success", "count": len(apps), "applications": apps}


class StudentReviewPayload(BaseModel):
    action: str  # 'approve', 'reject', 'resend_payment', 'reopen_window', 'activate'
    notes: Optional[str] = None
    billing_cycle: Optional[str] = "monthly"


@app.post("/api/admin/student-applications/{sub_id}/review")
def api_review_student_application(sub_id: str, payload: StudentReviewPayload, request: Request):
    """
    Admin & Curator endpoint for Student Approval lifecycle:
      - approve: validates ID, starts 48h payment window, emails signed 48h payment link
      - reject: marks rejected, emails optional reviewer note
      - resend_payment: resends active signed payment link email
      - reopen_window: re-opens a fresh 48h window for a Dormant/expired student & emails fresh link
      - activate: activates an Approved or Dormant student once payment is confirmed
    """
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ["admin", "curator"]:
        raise HTTPException(status_code=403, detail="Forbidden: Reserved for Administrators and Curators.")

    action = (payload.action or "").strip().lower()
    if action not in ("approve", "reject", "resend_payment", "reopen_window", "activate"):
        raise HTTPException(status_code=400, detail="Action must be approve, reject, resend_payment, reopen_window, or activate")

    conn = get_db()
    try:
        _ensure_student_workflow_columns(conn)
        sub = conn.execute(
            "SELECT id, user_id, status, verification_status, payment_due_at FROM user_subscriptions WHERE id = ?;",
            (sub_id,),
        ).fetchone()
        if not sub:
            raise HTTPException(status_code=404, detail="Subscription application not found")

        _, target_uid, cur_status, cur_vstatus, cur_due_at = sub
        reviewer_email = user.get("email", "admin@fivemetalmasonry.com")
        now_utc = datetime.now(timezone.utc)
        now_naive = now_utc.replace(tzinfo=None)
        applicant = conn.execute("SELECT email, full_name FROM users WHERE id = ?;", (target_uid,)).fetchone()
        app_email = applicant[0] if applicant else None
        app_name = (applicant[1] if applicant and applicant[1] else "Scholar")
        note_clean = (payload.notes or "").strip() or None

        if action in ("approve", "reopen_window"):
            due_dt = now_naive + timedelta(hours=48)
            conn.execute(
                """
                UPDATE user_subscriptions
                SET verification_status = 'approved',
                    status = 'approved',
                    verified_by = ?,
                    verified_at = ?,
                    payment_due_at = ?,
                    reminder_count = 0,
                    last_reminder_sent_at = NULL,
                    dormant_at = NULL,
                    review_notes = COALESCE(?, review_notes)
                WHERE id = ?;
                """,
                (reviewer_email, now_naive, due_dt, note_clean, sub_id),
            )
            try:
                conn.execute(
                    "UPDATE archive_registrations SET status = 'approved' WHERE user_id = ? AND access_type = 'student';",
                    (target_uid,),
                )
            except Exception:
                pass
            conn.commit()
            pay_url = _create_student_payment_link(sub_id, target_uid, due_dt)
            due_str = _fmt_due_utc_ist(due_dt)
            if app_email:
                send_student_decision(app_email, app_name, True, payment_url=pay_url, payment_due_str=due_str)
            msg = (
                f"Student approved — 48-hour payment link emailed (expires {due_str})."
                if action == "approve"
                else f"Fresh 48-hour payment window opened and emailed (expires {due_str})."
            )
            return {"status": "success", "message": msg, "action": action, "sub_id": sub_id, "payment_due_display": due_str}

        if action == "resend_payment":
            if (cur_status or "").lower() != "approved" or not cur_due_at:
                raise HTTPException(status_code=400, detail="Can only resend payment link while in Awaiting Payment (48h) window. Use Re-open 48h Window for dormant students.")
            due_naive = cur_due_at.replace(tzinfo=None) if getattr(cur_due_at, "tzinfo", None) else cur_due_at
            if now_naive >= due_naive:
                raise HTTPException(status_code=400, detail="The 48-hour window has expired. Use Re-open 48h Window to issue a fresh payment link.")
            hrs_left = max(1, int((due_naive - now_naive).total_seconds() // 3600))
            pay_url = _create_student_payment_link(sub_id, target_uid, due_naive)
            due_str = _fmt_due_utc_ist(due_naive)
            if app_email:
                send_student_payment_reminder(app_email, app_name, hrs_left, pay_url, due_str, is_final=(hrs_left <= 12))
            return {"status": "success", "message": f"Payment reminder resent ({hrs_left}h remaining).", "action": action, "sub_id": sub_id}

        if action == "activate":
            cycle = "annual" if (payload.billing_cycle or "").lower() == "annual" else "monthly"
            next_dt = now_naive + timedelta(days=(365 if cycle == "annual" else 30))
            conn.execute(
                """
                UPDATE user_subscriptions
                SET verification_status = 'approved',
                    status = 'active',
                    billing_cycle = ?,
                    last_payment_date = ?,
                    next_billing_date = ?,
                    payment_due_at = NULL,
                    dormant_at = NULL,
                    verified_by = COALESCE(verified_by, ?),
                    verified_at = COALESCE(verified_at, ?),
                    review_notes = COALESCE(?, review_notes)
                WHERE id = ?;
                """,
                (cycle, now_naive, next_dt, reviewer_email, now_naive, note_clean, sub_id),
            )
            try:
                conn.execute(
                    "UPDATE archive_registrations SET status = 'active' WHERE user_id = ? AND access_type = 'student';",
                    (target_uid,),
                )
            except Exception:
                pass
            conn.commit()
            valid_str = next_dt.strftime("%d %b %Y")
            if app_email:
                send_student_activated_notice(app_email, app_name, valid_until_str=valid_str)
            return {"status": "success", "message": f"Student membership activated through {valid_str}.", "action": action, "sub_id": sub_id}

        # Reject
        conn.execute(
            """
            UPDATE user_subscriptions
            SET verification_status = 'rejected',
                status = 'rejected',
                verified_by = ?,
                verified_at = ?,
                payment_due_at = NULL,
                dormant_at = NULL,
                review_notes = ?
            WHERE id = ?;
            """,
            (reviewer_email, now_naive, note_clean, sub_id),
        )
        try:
            conn.execute(
                "UPDATE archive_registrations SET status = 'rejected' WHERE user_id = ? AND access_type = 'student';",
                (target_uid,),
            )
        except Exception:
            pass
        conn.commit()
        if app_email:
            send_student_decision(app_email, app_name, False, rejection_reason=note_clean)
        return {"status": "success", "message": "Student application rejected and applicant notified.", "action": action, "sub_id": sub_id}
    finally:
        conn.close()


@app.post("/api/admin/process-student-payment-windows")
def api_process_student_payment_windows(request: Request):
    """
    Idempotent processor for the 48-hour Student Payment Window (24h + 36h reminders -> 48h Dormant).
    Authorized via Admin session OR X-Cron-Secret header (GitHub Actions every 2h).
    """
    from config import JWT_SECRET_KEY
    cron_hdr = (request.headers.get("X-Cron-Secret") or "").strip()
    expected_cron = (os.environ.get("CRON_SECRET") or JWT_SECRET_KEY or "").strip()
    is_cron = bool(cron_hdr and expected_cron and cron_hdr == expected_cron)
    if not is_cron:
        user = get_current_user_from_request(request)
        if not user or user.get("role") not in ["admin", "curator"]:
            raise HTTPException(status_code=403, detail="Forbidden: Admin session or X-Cron-Secret required.")

    conn = get_db()
    try:
        _ensure_student_workflow_columns(conn)
        rows = conn.execute(
            """
            SELECT s.id, s.user_id, u.email, u.full_name, s.verified_at, s.payment_due_at,
                   COALESCE(s.reminder_count, 0)
            FROM user_subscriptions s
            LEFT JOIN users u ON s.user_id = u.id
            WHERE s.tier = 'student'
              AND s.verification_status = 'approved'
              AND s.status = 'approved'
              AND s.payment_due_at IS NOT NULL;
            """
        ).fetchall()

        now_naive = datetime.now(timezone.utc).replace(tzinfo=None)
        rem_24_sent = 0
        rem_36_sent = 0
        marked_dormant = 0

        for sub_id, uid, email, fname, ver_at, due_at, rem_cnt in rows:
            if not due_at or not hasattr(due_at, "strftime"):
                continue
            due_naive = due_at.replace(tzinfo=None) if getattr(due_at, "tzinfo", None) else due_at
            ver_naive = (
                (ver_at.replace(tzinfo=None) if getattr(ver_at, "tzinfo", None) else ver_at)
                if ver_at and hasattr(ver_at, "strftime")
                else (due_naive - timedelta(hours=48))
            )
            name = fname or "Scholar"

            # 1. >= 48h elapsed -> move to Dormant (preserve verification_status = 'approved' for self-activation!)
            if now_naive >= due_naive:
                conn.execute(
                    """
                    UPDATE user_subscriptions
                    SET status = 'dormant',
                        dormant_at = ?
                    WHERE id = ?;
                    """,
                    (now_naive, sub_id),
                )
                try:
                    conn.execute(
                        "UPDATE archive_registrations SET status = 'dormant' WHERE user_id = ? AND access_type = 'student';",
                        (uid,),
                    )
                except Exception:
                    pass
                marked_dormant += 1
                if email:
                    send_student_dormant_notice(email, name)
                continue

            # 2. Check 36h final reminder (reminder_count < 2) or 24h reminder (reminder_count < 1)
            elapsed_h = (now_naive - ver_naive).total_seconds() / 3600.0
            hrs_left = max(1, int((due_naive - now_naive).total_seconds() // 3600))
            pay_url = _create_student_payment_link(sub_id, uid, due_naive)
            due_str = _fmt_due_utc_ist(due_naive)

            if elapsed_h >= 36.0 and int(rem_cnt) < 2:
                conn.execute(
                    "UPDATE user_subscriptions SET reminder_count = 2, last_reminder_sent_at = ? WHERE id = ?;",
                    (now_naive, sub_id),
                )
                rem_36_sent += 1
                if email:
                    send_student_payment_reminder(email, name, hrs_left, pay_url, due_str, is_final=True)
            elif elapsed_h >= 24.0 and int(rem_cnt) < 1:
                conn.execute(
                    "UPDATE user_subscriptions SET reminder_count = 1, last_reminder_sent_at = ? WHERE id = ?;",
                    (now_naive, sub_id),
                )
                rem_24_sent += 1
                if email:
                    send_student_payment_reminder(email, name, hrs_left, pay_url, due_str, is_final=False)

        conn.commit()
        return {
            "status": "success",
            "checked": len(rows),
            "reminders_24h_sent": rem_24_sent,
            "reminders_36h_sent": rem_36_sent,
            "marked_dormant": marked_dormant,
        }
    finally:
        conn.close()

# ----------------------------------------------------------------------------
# 2. OCR INGESTION & VISUAL APPROVAL STUDIO (ROUTE GUARDED)
# ----------------------------------------------------------------------------

@app.post("/api/ocr/upload")
async def api_ocr_upload(
    request: Request,
    file: Optional[UploadFile] = File(None),
    files: Optional[List[UploadFile]] = File(None),
    study_slug: str = Form("ganesa-variations-in-iconography"),
    series_id: Optional[int] = Form(None),
    engine: str = Form("gcp_vision")
):
    """
    Guarded route: Multi-file / single-file OCR ingestion for series.
    Requires authenticated Curator or Admin session.
    """
    user = get_current_user_from_request(request)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Authentication required. Please sign in with an authorized Curator or Administrator Google account to upload slides."
        )
    if user.get("role") not in ["curator", "admin"]:
        raise HTTPException(
            status_code=403,
            detail="Forbidden: Visiting Scholar accounts lack Curator ingestion permissions."
        )

    target_dir = IMAGES_STORAGE_DIR / study_slug
    target_dir.mkdir(parents=True, exist_ok=True)

    # Collect all uploaded files
    upload_list = []
    if files:
        upload_list.extend(files)
    if file and file not in upload_list:
        upload_list.append(file)

    if not upload_list:
        raise HTTPException(status_code=400, detail="No image file(s) provided for OCR ingestion.")

    results = []
    for f in upload_list:
        clean_orig = re.sub(r"[^a-zA-Z0-9._-]+", "_", (f.filename or "plate.png")).strip("_") or "plate.png"
        safe_filename = f"upload_{uuid.uuid4().hex[:6]}_{clean_orig}"
        file_path = target_dir / safe_filename

        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(f.file, buffer)

        # 1. Domain Validation Guard (skip redundant extra Gemini round-trip for authenticated Admin/Curator series uploads)
        if not (series_id and user.get("role") in ["curator", "admin"]):
            is_valid, validation_reason = validate_iconography_image(str(file_path))
            if not is_valid:
                if file_path.exists():
                    try:
                        file_path.unlink()
                    except Exception:
                        pass
                raise HTTPException(
                    status_code=400,
                    detail=f"Upload rejected for '{f.filename}': Image is not related to Shilpa Shastra or sacred iconography. {validation_reason}"
                )

        # 2 & 2b. Check active series profile FIRST so GITD_V1 can run Gemini Spatial AI + GCS upload
        # in parallel (skipping redundant sequential Cloud Vision pre-pass and shaving 4-6s per plate).
        from concurrent.futures import ThreadPoolExecutor as _TPE
        from gitd_profile_service import get_active_profile_for_series, run_gitd_spatial_extraction

        _pconn = get_db()
        try:
            active_prof = get_active_profile_for_series(_pconn, series_id=series_id, study_slug=study_slug, raw_ocr="")
        finally:
            _pconn.close()

        def _upload_to_gcs_task() -> str:
            _local_url = f"/storage/images/{study_slug}/{safe_filename}"
            _is_cloud_run = bool(os.environ.get("K_SERVICE"))
            try:
                _sc_conn = get_db()
                _sp = dict(_sc_conn.execute(
                    "SELECT param_key, param_value FROM param_config WHERE param_group = 'storage';"
                ).fetchall())
                _sc_conn.close()
                if _sp.get("storage_provider") == "gcs" and _sp.get("gcs_bucket_name"):
                    from google.cloud import storage as _gcs
                    import mimetypes as _mt
                    _bname = _sp["gcs_bucket_name"].strip()
                    _prefix = (_sp.get("gcs_images_prefix") or "images").strip("/")
                    _base = (_sp.get("gcs_public_base_url") or "https://storage.googleapis.com").rstrip("/")
                    _client = _gcs.Client(project=_sp.get("gcs_project_id") or None)
                    _blob_path = f"{_prefix}/{study_slug}/{safe_filename}"
                    _blob = _client.bucket(_bname).blob(_blob_path)
                    _blob.upload_from_filename(str(file_path), content_type=_mt.guess_type(safe_filename)[0] or "image/jpeg")
                    return f"{_base}/{_bname}/{_blob_path}"
            except Exception as _gcs_err:
                print(f"[OCR Upload] GCS upload failed: {_gcs_err}")
                if _is_cloud_run:
                    raise HTTPException(
                        status_code=502,
                        detail=f"Cloud Storage upload failed for bucket '{_sp.get('gcs_bucket_name', 'fmm-iconography-media')}': {_gcs_err}. Ensure the Cloud Run service account has Storage Object Admin on the bucket."
                    )
            return _local_url

        _precomputed_gitd_ext = None
        if active_prof and active_prof.get("profile_id") == "GITD_V1":
            with _TPE(max_workers=2) as _pool:
                _gitd_fut = _pool.submit(run_gitd_spatial_extraction, str(file_path), None, "")
                _gcs_fut = _pool.submit(_upload_to_gcs_task)
                _precomputed_gitd_ext = _gitd_fut.result()
                rel_url = _gcs_fut.result()
            cleaned_ocr = (_precomputed_gitd_ext or {}).get("verbatim_spatial_text") or ""
            raw_ocr = cleaned_ocr
            engine_used = "vertex_gemini" if (_precomputed_gitd_ext or {}).get("ai_mode") == "vertex_gemini" else "gcp_vision"
            if not raw_ocr:
                raw_ocr, cleaned_ocr, engine_used = perform_ocr(str(file_path), engine)
        else:
            with _TPE(max_workers=2) as _pool:
                _ocr_fut = _pool.submit(perform_ocr, str(file_path), engine)
                _gcs_fut = _pool.submit(_upload_to_gcs_task)
                raw_ocr, cleaned_ocr, engine_used = _ocr_fut.result()
                rel_url = _gcs_fut.result()
            if not active_prof:
                _pconn2 = get_db()
                try:
                    active_prof = get_active_profile_for_series(_pconn2, series_id=series_id, study_slug=study_slug, raw_ocr=raw_ocr)
                finally:
                    _pconn2.close()

        if not raw_ocr:
            if file_path.exists():
                try:
                    file_path.unlink()
                except Exception:
                    pass
            raise HTTPException(
                status_code=502,
                detail=(
                    f"OCR extraction failed for '{f.filename}'. Both Google Cloud Vision and Gemini Vision "
                    f"returned no text (check that GEMINI_API_KEY has active billing/credits in Google AI Studio "
                    f"or that Cloud Vision API is enabled on GCP project fivemetalmasonry-archive)."
                ),
            )

        def _normalize_title_to_iast(raw_t: Optional[str]) -> Optional[str]:
            if not raw_t or not str(raw_t).strip():
                return raw_t
            t = str(raw_t).strip()
            # If already contains IAST diacritics and not ALL CAPS, preserve it
            has_diacritics = any(ord(c) > 127 for c in t)
            if has_diacritics and not t.isupper():
                return t
            _CANON_IAST = {
                "vishnu": "Viṣṇu", "visnu": "Viṣṇu",
                "siva": "Śiva", "shiva": "Śiva",
                "nataraja": "Naṭarāja", "natesa": "Naṭeśa",
                "ganesa": "Gaṇeśa", "ganesha": "Gaṇeśa", "ganapati": "Gaṇapati",
                "parvati": "Pārvatī", "sivakami": "Śivakāmī", "shivakami": "Śivakāmī",
                "devi": "Devī", "durga": "Durgā", "kali": "Kālī",
                "lakshmi": "Lakṣmī", "laksmi": "Lakṣmī", "sarasvati": "Sarasvatī",
                "krishna": "Kṛṣṇa", "krsna": "Kṛṣṇa", "rama": "Rāma", "sita": "Sītā",
                "hanuman": "Hanumān", "subrahmanya": "Subrahmaṇya", "karttikeya": "Kārttikeya",
                "skanda": "Skanda", "murugan": "Murugan", "ayyappan": "Ayyappan",
                "dakshinamurti": "Dakṣiṇāmūrti", "daksinamurti": "Dakṣiṇāmūrti",
                "somaskanda": "Somāskanda", "ardhanarisvara": "Ardhanārīśvara",
                "umamahesvara": "Umāmaheśvara", "bhikshatana": "Bhikṣāṭana",
                "kankalamurti": "Kaṅkālamūrti", "kalyanasundara": "Kalyāṇasundara",
                "chandesa": "Caṇḍeśa", "candesvara": "Caṇḍeśvara",
                "tripurantaka": "Tripurāntaka", "kalari": "Kālāri", "kalarimurti": "Kālārimūrti",
                "vrishabhavahana": "Vṛṣabhavāhana", "vinadhara": "Vīṇādhara",
                "bhairava": "Bhairava", "virabhadra": "Vīrabhadra",
                "narasimha": "Narasiṁha", "varaha": "Varāha", "vamana": "Vāmana",
                "venugopala": "Veṇugopāla", "kaliyamardana": "Kāliyamardana",
                "sridevi": "Śrīdevī", "bhudevi": "Bhūdevī",
                "tirumangai alvar": "Tirumaṅgai Āḻvār", "andal": "Āṇḍāḷ",
                "manikkavacakar": "Māṇikkavācakar", "sundaramurti": "Sundaramūrti",
                "apparswami": "Appar", "sambandar": "Sambandar",
                "apasmara": "Apasmāra", "apsaras": "Apsaras", "garuda": "Garuḍa",
                "nandi": "Nandī", "brahma": "Brahmā", "indra": "Indra", "agni": "Agni",
                "surya": "Sūrya", "chandra": "Candra", "yama": "Yama", "varuna": "Varuṇa",
                "kubera": "Kubera", "mahishasuramardini": "Mahiṣāsuramardinī",
            }
            norm_key = re.sub(r"\s+", " ", re.sub(r"[^a-zA-Z0-9\s]", "", t)).strip().lower()
            if norm_key in _CANON_IAST:
                return _CANON_IAST[norm_key]
            # Check master taxonomy_terms for canonical IAST match
            try:
                _tconn = get_db()
                try:
                    trow = _tconn.execute(
                        "SELECT canonical_name FROM taxonomy_terms WHERE LOWER(REGEXP_REPLACE(canonical_name, '[^a-zA-Z0-9 ]', '', 'g')) = ? OR LOWER(canonical_name) = ? LIMIT 1;",
                        (norm_key, t.lower()),
                    ).fetchone()
                    if trow and trow[0]:
                        return trow[0]
                finally:
                    _tconn.close()
            except Exception:
                pass
            # Multi-word partial IAST substitution + Title Case if ALL CAPS
            words = t.split()
            mapped = []
            changed = False
            for w in words:
                wk = re.sub(r"[^a-zA-Z0-9]", "", w).lower()
                if wk in _CANON_IAST:
                    mapped.append(_CANON_IAST[wk])
                    changed = True
                else:
                    mapped.append(w.title() if t.isupper() else w)
            return " ".join(mapped) if (changed or t.isupper()) else t

        inferred_title = None
        if active_prof and active_prof.get("profile_id") == "GITD_V1":
            gitd_ext = _precomputed_gitd_ext or run_gitd_spatial_extraction(image_path=str(file_path), raw_ocr=raw_ocr)
            cleaned_ocr = gitd_ext.get("verbatim_spatial_text") or cleaned_ocr
            proposals = gitd_ext.get("suggested_tags") or extract_candidate_proposals(cleaned_ocr)
            structured_meta = gitd_ext
            obj_m = gitd_ext.get("object_metadata") or {}
            raw_inferred = obj_m.get("plate_title") or obj_m.get("divine_form") or obj_m.get("object_name")
            inferred_title = _normalize_title_to_iast(raw_inferred)
            if inferred_title and isinstance(obj_m, dict):
                obj_m["plate_title"] = inferred_title
            engine_used = f"{engine_used} + GITD_V{active_prof.get('version', '1.0')}"
        elif active_prof and active_prof.get("profile_id") == "AYUDHA_V1":
            from ayudha_profile_service import run_ayudha_extraction
            ay_ext = run_ayudha_extraction(image_path=str(file_path), raw_ocr=raw_ocr)
            cleaned_ocr = ay_ext.get("verbatim_spatial_text") or cleaned_ocr
            proposals = ay_ext.get("suggested_tags") or extract_candidate_proposals(ay_ext.get("searchable_prose_sanitised") or cleaned_ocr)
            structured_meta = ay_ext
            attr_m = ay_ext.get("attribute_metadata") or {}
            inferred_title = (
                f"{attr_m['title_iast']} ({attr_m['english_equivalent']})"
                if attr_m.get("title_iast") and attr_m.get("english_equivalent")
                else (attr_m.get("title_iast") or attr_m.get("plate_title"))
            )
            engine_used = f"{engine_used} + AYUDHA_V{active_prof.get('version', '1.0')}"
        else:
            proposals = extract_candidate_proposals(cleaned_ocr)
            structured_meta = extract_plate_structured_metadata(raw_ocr, f.filename)

        results.append({
            "filename": safe_filename,
            "original_filename": f.filename,
            "image_url": rel_url,
            "engine_used": engine_used,
            "raw_ocr": raw_ocr,
            "cleaned_ocr": cleaned_ocr,
            "word_count": len(cleaned_ocr.split()),
            "proposals": proposals,
            "structured_metadata": structured_meta,
            "inferred_title": inferred_title,
            "active_profile": {
                "profile_id": active_prof["profile_id"],
                "name": active_prof["name"],
                "version": active_prof["version"],
            } if active_prof else None,
        })

    # Backward compatible return: single slide fields at root + uploaded_slides array
    first_res = results[0]
    return {
        "filename": first_res["filename"],
        "image_url": first_res["image_url"],
        "engine_used": first_res["engine_used"],
        "raw_ocr": first_res["raw_ocr"],
        "cleaned_ocr": first_res["cleaned_ocr"],
        "word_count": first_res["word_count"],
        "proposals": first_res["proposals"],
        "structured_metadata": first_res.get("structured_metadata"),
        "inferred_title": first_res.get("inferred_title"),
        "active_profile": first_res.get("active_profile"),
        "uploaded_slides": results,
        "total_uploaded": len(results)
    }


def _hard_delete_plate_cascade(conn, plate_id: str):
    """
    Safely deletes a plate and all FK-dependent child rows (and its parent study if empty).
    Checks information_schema.tables first so it works cleanly with autocommit=True connections.
    """
    row = conn.execute(
        "SELECT id, study_id, slide_title FROM study_slides WHERE id = ?;",
        (plate_id,),
    ).fetchone()
    if not row:
        return None
    _, study_id, slide_title = row

    existing_tables = {
        r[0]
        for r in conn.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public';"
        ).fetchall()
    }

    fk_slide_children = conn.execute(
        """
        SELECT DISTINCT tc.table_name, kcu.column_name
        FROM information_schema.table_constraints tc
        JOIN information_schema.key_column_usage kcu ON tc.constraint_name = kcu.constraint_name
        JOIN information_schema.constraint_column_usage ccu ON ccu.constraint_name = tc.constraint_name
        WHERE tc.constraint_type = 'FOREIGN KEY' AND ccu.table_name = 'study_slides';
        """
    ).fetchall()

    slide_targets = list(dict.fromkeys(
        [(r[0], r[1]) for r in fk_slide_children] + [
            ("ai_metadata_proposals", "slide_id"),
            ("slide_ocr_data", "slide_id"),
            ("plate_taxonomy", "plate_id"),
            ("plate_annotations", "plate_id"),
            ("plate_object_metadata", "plate_id"),
            ("plate_content_segments", "plate_id"),
            ("plate_attribute_metadata", "plate_id"),
            ("plate_classifications", "plate_id"),
            ("plate_illustrations", "plate_id"),
            ("attribute_assertions", "plate_id"),
            ("plate_edit_audit", "plate_id"),
            ("ocr_processing_runs", "plate_id"),
        ]
    ))

    for tbl, col in slide_targets:
        if tbl not in existing_tables:
            continue
        try:
            conn.execute(f"DELETE FROM {tbl} WHERE {col} = ?;", (plate_id,))
        except Exception as _ce:
            print(f"[Delete Cascade] skipped {tbl}.{col}: {_ce}")

    conn.execute("DELETE FROM study_slides WHERE id = ?;", (plate_id,))

    study_deleted = False
    if study_id:
        rem = conn.execute(
            "SELECT COUNT(*) FROM study_slides WHERE study_id = ?;",
            (study_id,),
        ).fetchone()
        if rem and int(rem[0] or 0) == 0:
            fk_study_children = conn.execute(
                """
                SELECT DISTINCT tc.table_name, kcu.column_name
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu ON tc.constraint_name = kcu.constraint_name
                JOIN information_schema.constraint_column_usage ccu ON ccu.constraint_name = tc.constraint_name
                WHERE tc.constraint_type = 'FOREIGN KEY' AND ccu.table_name = 'studies' AND tc.table_name != 'study_slides';
                """
            ).fetchall()
            study_targets = list(dict.fromkeys(
                [(r[0], r[1]) for r in fk_study_children] + [
                    ("ai_metadata_proposals", "study_id"),
                    ("study_taxonomy_mappings", "study_id"),
                    ("premium_download_requests", "study_id"),
                    ("user_downloads", "study_id"),
                    ("ocr_processing_runs", "study_id"),
                ]
            ))
            for tbl, col in study_targets:
                if tbl not in existing_tables:
                    continue
                try:
                    conn.execute(f"DELETE FROM {tbl} WHERE {col} = ?;", (study_id,))
                except Exception as _se:
                    print(f"[Delete Cascade] skipped {tbl}.{col}: {_se}")
            conn.execute("DELETE FROM studies WHERE id = ?;", (study_id,))
            study_deleted = True

    return {"plate_id": plate_id, "slide_title": slide_title, "study_id": study_id, "study_deleted": study_deleted}


@app.delete("/api/admin/plates/{plate_id}")
def api_admin_delete_plate(plate_id: str, request: Request):
    """
    Admin-only endpoint to permanently delete any live ingested plate (and clean up
    all dependent annotations, metadata, taxonomy mappings, and empty parent study).
    """
    user = get_current_user_from_request(request)
    if not user or user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Administrator access required to delete live plates.")

    conn = get_db()
    try:
        res = _hard_delete_plate_cascade(conn, plate_id)
        if not res:
            raise HTTPException(status_code=404, detail=f"Plate '{plate_id}' not found.")
        conn.commit()
        try:
            _COLLECTIONS_CACHE.clear()
        except Exception:
            pass
        return {"status": "deleted", **res}
    finally:
        conn.close()


class VisibilityTogglePayload(BaseModel):
    is_enabled: bool


@app.patch("/api/admin/plates/{plate_id}/visibility")
def api_admin_toggle_plate_visibility(plate_id: str, payload: VisibilityTogglePayload, request: Request):
    """Admin-only: Enable or disable an individual plate (hidden from guests, registered users, and paid members when disabled)."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Administrator access required.")

    conn = get_db()
    try:
        row = conn.execute("SELECT id, slide_title FROM study_slides WHERE id = ?;", (plate_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Plate '{plate_id}' not found.")
        conn.execute(
            "UPDATE study_slides SET is_enabled = ? WHERE id = ?;",
            (bool(payload.is_enabled), plate_id),
        )
        conn.commit()
        try:
            _COLLECTIONS_CACHE.clear()
        except Exception:
            pass
        return {
            "status": "updated",
            "plate_id": plate_id,
            "slide_title": row[1],
            "is_enabled": bool(payload.is_enabled),
        }
    finally:
        conn.close()


@app.patch("/api/admin/series/{series_id}/visibility")
def api_admin_toggle_series_visibility(series_id: int, payload: VisibilityTogglePayload, request: Request):
    """Admin-only: Enable or disable an entire study/series (hidden from guests, registered users, and paid members when disabled)."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Administrator access required.")

    conn = get_db()
    try:
        row = conn.execute("SELECT id, name FROM series WHERE id = ?;", (series_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Series '{series_id}' not found.")
        conn.execute(
            "UPDATE series SET is_enabled = ? WHERE id = ?;",
            (bool(payload.is_enabled), series_id),
        )
        conn.commit()
        try:
            _COLLECTIONS_CACHE.clear()
        except Exception:
            pass
        return {
            "status": "updated",
            "series_id": series_id,
            "name": row[1],
            "is_enabled": bool(payload.is_enabled),
        }
    finally:
        conn.close()


@app.get("/api/ocr/context")
def api_ocr_context():
    """
    Returns available studies, series, and taxonomy categories for OCR Studio.
    """
    return get_ocr_context()

class CreateStudyRequest(BaseModel):
    title: str
    subtitle: Optional[str] = None
    series_id: int = 1
    access_level: Optional[str] = "member_only"

@app.post("/api/ocr/studies/create")
def api_ocr_create_study(req: CreateStudyRequest, request: Request):
    """
    Guarded route: Creates a new study iconograph linked to a valid series_id.
    Default access level is member_only.
    """
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ["curator", "admin"]:
        raise HTTPException(
            status_code=401,
            detail="Authentication required. Please sign in with an authorized Curator or Administrator account."
        )
    try:
        new_study = create_new_study(
            title=req.title,
            subtitle=req.subtitle,
            series_id=req.series_id,
            access_level=req.access_level or "public"
        )
        return {"status": "success", "study": new_study}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

class CreateSeriesRequest(BaseModel):
    name: str
    scope: Optional[str] = None

@app.post("/api/ocr/series/create")
def api_ocr_create_series(req: CreateSeriesRequest, request: Request):
    """
    Guarded route: Creates a new editorial series.
    """
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ["curator", "admin"]:
        raise HTTPException(
            status_code=401,
            detail="Authentication required. Please sign in with an authorized Curator or Administrator account."
        )
    try:
        new_series = create_new_series(name=req.name, scope=req.scope)
        return {"status": "success", "series": new_series}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

class ApproveSlideRequest(BaseModel):
    study_id: str
    slide_number: Optional[int] = None
    slide_title: str
    image_url: str
    raw_ocr: str
    cleaned_ocr: str
    approved_proposals: List[Dict[str, Any]]
    ocr_engine: Optional[str] = LLM_MODEL
    is_public: bool = False
    study_title: Optional[str] = None
    study_number: Optional[str] = None
    access_level: Optional[str] = "member_only"
    series_id: Optional[int] = None
    structured_metadata: Optional[Dict[str, Any]] = None
    is_front_matter: bool = False
    front_matter_label: Optional[str] = None
    save_as_draft: bool = False
    draft_batch_id: Optional[str] = None
    draft_batch_label: Optional[str] = None

class ApproveBatchRequest(BaseModel):
    slides: List[ApproveSlideRequest]
    save_as_draft: bool = False
    draft_batch_id: Optional[str] = None
    draft_batch_label: Optional[str] = None


def _ensure_draft_batch(conn, batch_id: Optional[str], series_id: Optional[int], batch_label: Optional[str], created_by: str) -> str:
    if batch_id:
        row = conn.execute("SELECT id FROM ocr_draft_batches WHERE id = ?;", (batch_id,)).fetchone()
        if row:
            return batch_id
    new_id = f"batch_{uuid.uuid4().hex[:8]}"
    series_name = "Archival Study"
    if series_id:
        srow = conn.execute("SELECT name FROM series WHERE id = ?;", (series_id,)).fetchone()
        if srow and srow[0]:
            series_name = srow[0]
    ts_str = datetime.now(timezone.utc).strftime("%d %b %Y · %H:%M UTC")
    lbl = (batch_label or "").strip() or f"{series_name} · {ts_str}"
    conn.execute(
        """
        INSERT INTO ocr_draft_batches (id, batch_label, series_id, series_name, created_by, status)
        VALUES (?, ?, ?, ?, ?, 'draft');
        """,
        (new_id, lbl, series_id, series_name, created_by),
    )
    return new_id


@app.post("/api/ocr/approve")
def api_ocr_approve(req: ApproveSlideRequest, request: Request):
    """
    Guarded route: Commits reviewed slide into the database (either Live or as a Draft Batch item)
    and returns the detailed 'List of Tables Impacted'.
    """
    user = get_current_user_from_request(request)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Authentication required. Please sign in with an authorized Curator or Administrator Google account to approve slides."
        )
    if user.get("role") not in ["curator", "admin"]:
        raise HTTPException(
            status_code=403,
            detail="Forbidden: Only Curators or Administrators can commit changes to the archive taxonomy."
        )

    res = commit_curator_approval(
        study_id=req.study_id,
        slide_number=req.slide_number,
        slide_title=req.slide_title,
        image_rel_url=req.image_url,
        raw_ocr=req.raw_ocr,
        cleaned_ocr=req.cleaned_ocr,
        approved_proposals=req.approved_proposals,
        ocr_engine=req.ocr_engine or LLM_MODEL,
        is_public=req.is_public,
        study_title=req.study_title,
        study_number=req.study_number,
        access_level=req.access_level or "member_only",
        series_id=req.series_id,
        gitd_extraction=req.structured_metadata,
        is_front_matter=req.is_front_matter,
        front_matter_label=req.front_matter_label,
    )
    if req.save_as_draft and res.get("slide_id"):
        dconn = get_db()
        try:
            ensure_editorial_columns(dconn)
            b_id = _ensure_draft_batch(
                dconn,
                batch_id=req.draft_batch_id,
                series_id=req.series_id,
                batch_label=req.draft_batch_label,
                created_by=user.get("email") or user.get("sub") or "admin",
            )
            dconn.execute(
                "UPDATE study_slides SET is_enabled = FALSE, review_status = 'draft', draft_batch_id = ?, published_at = NULL WHERE id = ?;",
                (b_id, res["slide_id"]),
            )
            dconn.commit()
            res["saved_as_draft"] = True
            res["draft_batch_id"] = b_id
        finally:
            dconn.close()
    elif res.get("slide_id"):
        pconn = get_db()
        try:
            ensure_editorial_columns(pconn)
            pconn.execute(
                "UPDATE study_slides SET published_at = CURRENT_TIMESTAMP WHERE id = ?;",
                (res["slide_id"],),
            )
            pconn.commit()
        finally:
            pconn.close()
    _COLLECTIONS_CACHE.clear()
    _HERO_SLIDES_CACHE.clear()
    return res

@app.post("/api/ocr/approve-batch")
def api_ocr_approve_batch(req: ApproveBatchRequest, request: Request):
    """
    Guarded route: Commits multiple reviewed slides in batch for a study (either Live or as a Draft Batch).
    """
    user = get_current_user_from_request(request)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Authentication required. Please sign in with an authorized Curator or Administrator Google account to approve slides."
        )
    if user.get("role") not in ["curator", "admin"]:
        raise HTTPException(
            status_code=403,
            detail="Forbidden: Only Curators or Administrators can commit changes to the archive taxonomy."
        )

    if not req.slides:
        raise HTTPException(status_code=400, detail="No slides provided in batch request.")

    committed_slides = []
    combined_tables_impacted = {}
    batch_is_draft = bool(req.save_as_draft)
    active_batch_id = req.draft_batch_id

    if batch_is_draft:
        dconn = get_db()
        try:
            first_ser = req.slides[0].series_id if req.slides else None
            active_batch_id = _ensure_draft_batch(
                dconn,
                batch_id=req.draft_batch_id,
                series_id=first_ser,
                batch_label=req.draft_batch_label,
                created_by=user.get("email") or user.get("sub") or "admin",
            )
            dconn.commit()
        finally:
            dconn.close()
    
    for s in req.slides:
        res = commit_curator_approval(
            study_id=s.study_id,
            slide_number=s.slide_number,
            slide_title=s.slide_title,
            image_rel_url=s.image_url,
            raw_ocr=s.raw_ocr,
            cleaned_ocr=s.cleaned_ocr,
            approved_proposals=s.approved_proposals,
            ocr_engine=s.ocr_engine or LLM_MODEL,
            is_public=s.is_public,
            study_title=s.study_title,
            study_number=s.study_number,
            access_level=s.access_level or "member_only",
            series_id=s.series_id,
            gitd_extraction=s.structured_metadata,
            is_front_matter=s.is_front_matter,
            front_matter_label=s.front_matter_label,
        )
        if batch_is_draft and res.get("slide_id"):
            dconn = get_db()
            try:
                ensure_editorial_columns(dconn)
                dconn.execute(
                    "UPDATE study_slides SET is_enabled = FALSE, review_status = 'draft', draft_batch_id = ?, published_at = NULL WHERE id = ?;",
                    (active_batch_id, res["slide_id"]),
                )
                dconn.commit()
            finally:
                dconn.close()
        elif res.get("slide_id"):
            pconn = get_db()
            try:
                ensure_editorial_columns(pconn)
                pconn.execute(
                    "UPDATE study_slides SET published_at = CURRENT_TIMESTAMP WHERE id = ?;",
                    (res["slide_id"],),
                )
                pconn.commit()
            finally:
                pconn.close()
        committed_slides.append({
            "slide_id": res.get("slide_id"),
            "effective_slide_number": res.get("effective_slide_number"),
            "image_url": res.get("image_url")
        })
        for item in res.get("tables_impacted", []):
            tbl = item["table_name"]
            if tbl not in combined_tables_impacted:
                combined_tables_impacted[tbl] = {
                    "table_name": tbl,
                    "operation": item["operation"],
                    "rows_impacted": 0
                }
            combined_tables_impacted[tbl]["rows_impacted"] += item["rows_impacted"]

    tables_impacted_list = [
        {
            "table_name": v["table_name"],
            "operation": v["operation"],
            "rows_impacted": v["rows_impacted"],
            "description": f"{v['rows_impacted']} records committed across {len(req.slides)} plate(s)"
        }
        for v in combined_tables_impacted.values()
    ]

    distinct_studies = {s.study_id for s in req.slides}
    _COLLECTIONS_CACHE.clear()
    _HERO_SLIDES_CACHE.clear()
    return {
        "status": "draft_saved" if batch_is_draft else "committed",
        "saved_as_draft": batch_is_draft,
        "draft_batch_id": active_batch_id if batch_is_draft else None,
        "slides_committed": len(committed_slides),
        "studies_committed": len(distinct_studies),
        "committed_slides": committed_slides,
        "tables_impacted": tables_impacted_list,
    }


class GeminiModelUpdatePayload(BaseModel):
    gemini_model: str
    vertex_ai_location: Optional[str] = None


ACTIVE_GEMINI_FLASH_MODELS = [
    {"id": "gemini-3.8-flash", "label": "Gemini 3.8 Flash (GA · Recommended)", "stage": "GA"},
    {"id": "gemini-3.7-flash", "label": "Gemini 3.7 Flash (GA)", "stage": "GA"},
    {"id": "gemini-3.6-flash", "label": "Gemini 3.6 Flash (GA)", "stage": "GA"},
    {"id": "gemini-3.5-flash", "label": "Gemini 3.5 Flash (GA)", "stage": "GA"},
    {"id": "gemini-3.5-flash-lite", "label": "Gemini 3.5 Flash-Lite (Fastest · Low Cost)", "stage": "GA"},
    {"id": "gemini-3-flash-preview", "label": "Gemini 3 Flash (Preview)", "stage": "Preview"},
]


@app.get("/api/admin/ocr/gemini-model")
def api_get_active_gemini_model(request: Request):
    """Curator/Admin: Returns the active Vertex AI Gemini model and list of applicable models."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ["curator", "admin"]:
        raise HTTPException(status_code=403, detail="Curator or Administrator access required.")

    from ocr_service import get_active_gemini_model, get_active_vertex_location
    active_model = get_active_gemini_model()
    vertex_location = get_active_vertex_location()

    models = list(ACTIVE_GEMINI_FLASH_MODELS)
    if active_model and not any(m["id"] == active_model for m in models):
        models.insert(0, {"id": active_model, "label": f"{active_model} (Custom Active)", "stage": "Custom"})

    return {
        "active_model": active_model,
        "vertex_location": vertex_location,
        "available_models": models,
    }


@app.put("/api/admin/ocr/gemini-model")
def api_update_active_gemini_model(payload: GeminiModelUpdatePayload, request: Request):
    """Curator/Admin: Updates the active Vertex AI Gemini model in param_config immediately."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ["curator", "admin"]:
        raise HTTPException(status_code=403, detail="Curator or Administrator access required.")

    model_id = (payload.gemini_model or "").strip()
    if not model_id or len(model_id) > 80:
        raise HTTPException(status_code=400, detail="Valid Gemini model ID is required.")

    actor = user.get("email") or user.get("username") or "admin"
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT id FROM param_config WHERE param_group = 'ocr' AND param_key = 'gemini_model' LIMIT 1"
        ).fetchone()
        if row:
            conn.execute(
                "UPDATE param_config SET param_value = ?, updated_by = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (model_id, actor, row[0]),
            )
        else:
            conn.execute(
                "INSERT INTO param_config (id, param_group, param_key, param_value, value_type, description, is_sensitive, created_by, updated_by) VALUES (?, 'ocr', 'gemini_model', ?, 'string', ?, FALSE, ?, ?)",
                (uuid.uuid4().hex[:8], model_id, "Active Vertex AI Gemini model ID for GITD spatial extraction & OCR", actor, actor),
            )
        if payload.vertex_ai_location and payload.vertex_ai_location.strip():
            loc_val = payload.vertex_ai_location.strip()
            lrow = conn.execute(
                "SELECT id FROM param_config WHERE param_group = 'ocr' AND param_key = 'vertex_ai_location' LIMIT 1"
            ).fetchone()
            if lrow:
                conn.execute(
                    "UPDATE param_config SET param_value = ?, updated_by = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (loc_val, actor, lrow[0]),
                )
        conn.commit()
        return {"status": "updated", "active_model": model_id}
    finally:
        conn.close()


class DraftBatchActionPayload(BaseModel):
    plate_ids: Optional[List[str]] = None


@app.get("/api/ocr/draft-batches")
def api_list_draft_batches(request: Request):
    """Curator/Admin: Lists all Draft Batches that still contain draft plates, newest first."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ["curator", "admin"]:
        raise HTTPException(status_code=403, detail="Curator or Administrator access required.")

    conn = get_db()
    try:
        batch_rows = conn.execute(
            """
            SELECT b.id, b.batch_label, b.series_id, COALESCE(s.name, b.series_name, 'Archival Study'),
                   b.created_by, b.created_at
            FROM ocr_draft_batches b
            LEFT JOIN series s ON s.id = b.series_id
            ORDER BY b.created_at DESC;
            """
        ).fetchall()

        batches = []
        total_draft_plates = 0
        for br in batch_rows:
            bid, blbl, bsid, bsname, buser, bcreated = br
            p_rows = conn.execute(
                """
                SELECT sl.id, sl.study_id, sl.slide_title, st.study_number,
                       sl.image_url, sl.thumbnail_url, sl.cleaned_text, sl.iconographic_tags,
                       sl.is_public, st.series_id, sl.overview, sl.plate_text, sl.additional_notes
                FROM study_slides sl
                JOIN studies st ON st.id = sl.study_id
                WHERE sl.draft_batch_id = ? AND (sl.review_status = 'draft' OR COALESCE(sl.is_enabled, TRUE) = FALSE)
                ORDER BY sl.id ASC;
                """,
                (bid,),
            ).fetchall()
            if not p_rows:
                continue
            plates = []
            for pr in p_rows:
                pid, pstid, ptitle, pstnum, pimg, pthumb, ptext, ptags, ppub, pserid, pov, pptext, padd = pr
                wc = len((ptext or "").split())
                try:
                    tlist = json.loads(ptags) if isinstance(ptags, str) and ptags.strip().startswith("[") else []
                except Exception:
                    tlist = []
                plates.append({
                    "id": pid,
                    "slide_id": pid,
                    "study_id": pstid,
                    "title": ptitle or "Untitled Plate",
                    "study_title": ptitle or "Untitled Plate",
                    "study_number": pstnum or "",
                    "plate_badge": pstnum or "Draft",
                    "image_url": pimg or "",
                    "thumbnail_url": pthumb or pimg or "",
                    "overview": pov or "",
                    "plate_text": pptext or ptext or "",
                    "cleaned_text": ptext or "",
                    "additional_notes": padd or "",
                    "iconographic_tags": tlist,
                    "word_count": wc,
                    "tag_count": len(tlist),
                    "is_public": bool(ppub),
                    "is_enabled": False,
                    "can_access": True,
                    "series_id": pserid,
                    "series_name": bsname,
                })
            total_draft_plates += len(plates)
            batches.append({
                "id": bid,
                "batch_label": blbl,
                "series_id": bsid,
                "series_name": bsname,
                "created_by": buser or "admin",
                "created_at": bcreated.strftime("%d %b %Y, %H:%M UTC") if hasattr(bcreated, "strftime") else str(bcreated or ""),
                "plate_count": len(plates),
                "plates": plates,
            })

        return {
            "status": "ok",
            "total_batches": len(batches),
            "total_draft_plates": total_draft_plates,
            "batches": batches,
        }
    finally:
        conn.close()


@app.post("/api/ocr/draft-batches/{batch_id}/publish")
def api_publish_draft_batch(batch_id: str, payload: DraftBatchActionPayload, request: Request):
    """Curator/Admin: Publishes an entire Draft Batch or selected plate_ids to Live."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ["curator", "admin"]:
        raise HTTPException(status_code=403, detail="Curator or Administrator access required.")

    conn = get_db()
    try:
        ensure_editorial_columns(conn)
        if payload.plate_ids:
            published = 0
            for pid in payload.plate_ids:
                conn.execute(
                    "UPDATE study_slides SET is_enabled = TRUE, review_status = 'approved', draft_batch_id = NULL, published_at = CURRENT_TIMESTAMP WHERE id = ? AND draft_batch_id = ?;",
                    (pid, batch_id),
                )
                published += 1
        else:
            cnt = conn.execute(
                "SELECT COUNT(*) FROM study_slides WHERE draft_batch_id = ?;",
                (batch_id,),
            ).fetchone()
            published = int(cnt[0] or 0) if cnt else 0
            conn.execute(
                "UPDATE study_slides SET is_enabled = TRUE, review_status = 'approved', draft_batch_id = NULL, published_at = CURRENT_TIMESTAMP WHERE draft_batch_id = ?;",
                (batch_id,),
            )

        rem = conn.execute("SELECT COUNT(*) FROM study_slides WHERE draft_batch_id = ?;", (batch_id,)).fetchone()
        remaining = int(rem[0] or 0) if rem else 0
        if remaining == 0:
            conn.execute("UPDATE ocr_draft_batches SET status = 'published' WHERE id = ?;", (batch_id,))
        conn.commit()
        _COLLECTIONS_CACHE.clear()
        _HERO_SLIDES_CACHE.clear()
        return {"status": "published", "batch_id": batch_id, "published_count": published, "remaining_in_batch": remaining}
    finally:
        conn.close()


@app.post("/api/ocr/draft-batches/{batch_id}/discard")
def api_discard_draft_batch(batch_id: str, payload: DraftBatchActionPayload, request: Request):
    """Curator/Admin: Permanently discards an entire Draft Batch or selected plate_ids."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ["curator", "admin"]:
        raise HTTPException(status_code=403, detail="Curator or Administrator access required.")

    conn = get_db()
    try:
        if payload.plate_ids:
            targets = []
            for pid in payload.plate_ids:
                r = conn.execute("SELECT id, study_id FROM study_slides WHERE id = ? AND draft_batch_id = ?;", (pid, batch_id)).fetchone()
                if r:
                    targets.append(r)
        else:
            targets = conn.execute("SELECT id, study_id FROM study_slides WHERE draft_batch_id = ?;", (batch_id,)).fetchall()

        discarded = 0
        for pid, _st_id in targets:
            res = _hard_delete_plate_cascade(conn, pid)
            if res:
                discarded += 1

        rem = conn.execute("SELECT COUNT(*) FROM study_slides WHERE draft_batch_id = ?;", (batch_id,)).fetchone()
        remaining = int(rem[0] or 0) if rem else 0
        if remaining == 0:
            conn.execute("UPDATE ocr_draft_batches SET status = 'discarded' WHERE id = ?;", (batch_id,))
        conn.commit()
        _COLLECTIONS_CACHE.clear()
        return {"status": "discarded", "batch_id": batch_id, "discarded_count": discarded, "remaining_in_batch": remaining}
    finally:
        conn.close()

class InferGroupsPlate(BaseModel):
    index: int
    slide_number: Optional[int] = None
    slide_title: Optional[str] = None
    raw_ocr: Optional[str] = ""
    cleaned_ocr: Optional[str] = ""
    image_url: Optional[str] = None

class InferGroupsRequest(BaseModel):
    series_id: Optional[int] = None
    plates: List[InferGroupsPlate]

@app.post("/api/ocr/infer-groups")
def api_ocr_infer_groups(req: InferGroupsRequest, request: Request):
    """
    Curator-guarded: infer how a bulk batch of plates groups into studies.
    Header-primary (TOC optional), attaching to existing studies in the series.
    Gemini when reachable, deterministic heuristic fallback otherwise.
    """
    user = get_current_user_from_request(request)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required to infer study groupings.")
    if user.get("role") not in ["curator", "admin"]:
        raise HTTPException(status_code=403, detail="Forbidden: Only Curators or Administrators can run study grouping.")

    if not req.plates:
        raise HTTPException(status_code=400, detail="No plates provided for grouping.")

    plates = [p.dict() for p in req.plates]
    return infer_study_groupings(series_id=req.series_id, plates=plates)


class EnrichOcrRequest(BaseModel):
    text: str
    study_title: Optional[str] = ""
    image_url: Optional[str] = ""

@app.post("/api/ocr/enrich-format")
def api_ocr_enrich_format(req: EnrichOcrRequest, request: Request):
    """
    Curator/Admin route: Cleanses watermarks & noise, enriches with canonical IAST diacritics,
    and formats into structured scholarly Markdown paragraphs, lists, and citations.
    """
    user = get_current_user_from_request(request)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Authentication required. Please sign in with an authorized Curator or Administrator account to enrich text."
        )
    if user.get("role") not in ["curator", "admin"]:
        raise HTTPException(
            status_code=403,
            detail="Forbidden: Only Curators or Administrators can run curatorial enrichment."
        )

    if not req.text or not req.text.strip():
        raise HTTPException(status_code=400, detail="No text provided for enrichment.")

    enriched_text, summary = enrich_and_format_scholarly_text(
        raw_text=req.text,
        study_title=req.study_title or "",
        image_url=req.image_url or ""
    )

    return {
        "status": "success",
        "enriched_text": enriched_text,
        "cleanse_summary": summary
    }


class UpdateOcrProfilePayload(BaseModel):
    name: Optional[str] = None
    version: Optional[str] = None
    prompt_instructions: Optional[str] = None
    config: Optional[Dict[str, Any]] = None


class ReprocessGitdRequest(BaseModel):
    plate_ids: Optional[List[str]] = None
    mode: str = "preview"  # "preview" or "commit"
    preserve_approved: bool = True


@app.get("/api/ocr/profiles")
def api_list_ocr_profiles(request: Request):
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ["curator", "admin"]:
        raise HTTPException(status_code=403, detail="Admin or Curator access required.")
    from gitd_profile_service import list_ocr_profiles
    conn = get_db()
    try:
        return {"status": "success", "profiles": list_ocr_profiles(conn)}
    finally:
        conn.close()


@app.put("/api/ocr/profiles/{profile_id}")
def api_update_ocr_profile(profile_id: str, payload: UpdateOcrProfilePayload, request: Request):
    user = get_current_user_from_request(request)
    if not user or user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Administrator access required to edit processing profiles.")
    from gitd_profile_service import update_ocr_profile
    conn = get_db()
    try:
        updated = update_ocr_profile(conn, profile_id, payload.dict(exclude_unset=True), actor=user.get("email", "admin"))
        return {"status": "success", "profile": updated}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    finally:
        conn.close()


@app.get("/api/ocr/series/{series_id}/plates")
def api_list_series_plates_for_ocr(series_id: int, request: Request):
    """Lists existing plates in a series for selective or full-series reprocessing in Visual OCR Studio (Section 22)."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ["curator", "admin"]:
        raise HTTPException(status_code=403, detail="Admin or Curator access required.")
    from gitd_profile_service import (
        ensure_gitd_schema_and_profile,
        is_series_ongoing,
        normalize_plate_label_for_display,
    )
    from ayudha_profile_service import ensure_ayudha_schema_and_profile
    conn = get_db()
    try:
        ensure_gitd_schema_and_profile(conn)
        ensure_ayudha_schema_and_profile(conn)
        ocr_list_order = (
            "st.created_at DESC, st.study_number DESC, sl.slide_number ASC, sl.id ASC"
            if is_series_ongoing(conn, int(series_id))
            else "st.study_number ASC, sl.slide_number ASC, sl.id ASC"
        )
        rows = conn.execute(
            f"""
            SELECT sl.id, sl.study_id, st.title, sl.slide_number, sl.slide_title,
                   sl.image_url, sl.iconographic_tags, sl.review_status,
                   COALESCE(om.object_name, am.title_iast),
                   om.period_original,
                   COALESCE(om.current_location_original, am.selected_categories_json),
                   GREATEST(
                       (SELECT COUNT(*) FROM plate_annotations pa WHERE pa.plate_id = sl.id),
                       (SELECT COUNT(*) FROM plate_content_segments pcs WHERE pcs.plate_id = sl.id)
                   ) AS ann_cnt,
                   st.study_number
            FROM study_slides sl
            JOIN studies st ON st.id = sl.study_id
            LEFT JOIN plate_object_metadata om ON om.plate_id = sl.id
            LEFT JOIN plate_attribute_metadata am ON am.plate_id = sl.id
            WHERE st.series_id = ?
            ORDER BY {ocr_list_order};
            """,
            (series_id,),
        ).fetchall()
        total_cnt = len(rows)
        plates = []
        for r in rows:
            plates.append({
                "plate_id": r[0],
                "study_id": r[1],
                "study_title": r[2],
                "study_number": normalize_plate_label_for_display(r[12], total=total_cnt),
                "slide_number": r[3],
                "slide_title": r[4],
                "image_url": r[5],
                "tags": parse_tags_json(r[6]),
                "review_status": r[7] or "reviewed",
                "object_name": r[8],
                "period": r[9],
                "current_location": r[10],
                "annotations_count": int(r[11] or 0),
            })
        return {"status": "success", "series_id": series_id, "count": len(plates), "plates": plates}
    finally:
        conn.close()


@app.get("/api/series/{series_id}/index")
def api_get_series_index(series_id: int, request: Request):
    """
    Unified Linkable Study Index (Table of Contents) for any series.
    Returns content plates only (excluding Front Matter) with Plate No + Full Title,
    preserving 108 Tandava's grouped Set/Karana structure and Mythics' 62/61 reconciled manifest.
    """
    user = get_current_user_from_request(request)
    user_role = (user.get("role") if user else "guest") or "guest"
    user_id = user.get("sub") if user else None
    is_admin_viewer = user_role in ("admin", "curator")
    has_active_sub = bool(user_id and check_active_subscription(user_id))
    can_access_all = is_admin_viewer or has_active_sub

    conn = get_db()
    try:
        ensure_editorial_columns(conn)
        ser_row = conn.execute(
            "SELECT id, name, slug, COALESCE(study_status, 'ongoing'), COALESCE(is_enabled, TRUE) FROM series WHERE id = ? LIMIT 1;",
            (series_id,),
        ).fetchone()
        if not ser_row or (not bool(ser_row[4]) and not is_admin_viewer):
            raise HTTPException(status_code=404, detail="Study not found.")
        ser_id, ser_name, ser_slug, ser_status, _ = ser_row

        from editorial_service import get_new_plate_badge_days, is_plate_new
        from gitd_profile_service import format_display_plate_number
        new_badge_days = get_new_plate_badge_days(conn)

        # 1. 108 Tandava (Series #6): Grouped Karana Index (Set 1..18)
        if int(ser_id) == 6:
            from tandava_profile_service import get_tandava_karana_index
            t_idx = get_tandava_karana_index(conn)
            raw_items = t_idx.get("items") or []
            pub_map = {
                str(r[0]): bool(r[1])
                for r in conn.execute(
                    """
                    SELECT sl.id, COALESCE(sl.is_public, FALSE)
                    FROM study_slides sl
                    JOIN studies st ON st.id = sl.study_id
                    WHERE st.series_id = 6;
                    """
                ).fetchall()
            }
            items = []
            for it in raw_items:
                pid = str(it.get("plate_id") or "")
                is_pub = pub_map.get(pid, False)
                knum = int(it.get("karana_number") or 0)
                snum = int(it.get("set_number") or 1)
                items.append({
                    "plate_id": pid,
                    "karana_number": knum,
                    "set_number": snum,
                    "display_number": f"Karana {knum:02d}",
                    "title": it.get("normalised_name") or it.get("original_name") or f"Karana {knum:02d}",
                    "meaning": it.get("meaning") or "",
                    "is_public": is_pub,
                    "can_access": bool(is_pub or can_access_all),
                    "is_new": False,
                    "deep_link": f"/#plate/{pid}",
                })
            return {
                "status": "success",
                "series_id": int(ser_id),
                "series_name": ser_name,
                "series_slug": ser_slug,
                "study_status": ser_status,
                "index_type": "karana_grouped",
                "total_entries": len(items),
                "sets_present": t_idx.get("sets_present") or sorted({x["set_number"] for x in items}),
                "items": items,
            }

        # 2. Mythics (Series #5): Reconciled 62-entry manifest across 61 printed positions (content plates only)
        if int(ser_id) == 5:
            from mythics_profile_service import ensure_mythics_schema_and_profile
            ensure_mythics_schema_and_profile(conn)
            rows = conn.execute(
                """
                SELECT m.display_order, m.printed_number, m.canonical_subject, m.slide_id,
                       m.duplicate_number_flag, sl.study_id, sl.slide_title,
                       COALESCE(sl.is_public, FALSE), sl.published_at
                FROM mythics_manifest_entries m
                JOIN study_slides sl ON sl.id = m.slide_id
                WHERE COALESCE(sl.is_front_matter, FALSE) = FALSE
                  AND COALESCE(sl.is_enabled, TRUE) = TRUE
                ORDER BY m.display_order ASC;
                """
            ).fetchall()
            items = []
            for disp_ord, printed_num, canon_subj, pid, dup_flag, st_id, sl_title, is_pub, pub_at in rows:
                clean_t = clean_archival_title(sl_title or canon_subj or f"Plate {disp_ord:03d}")
                clean_t = re.sub(r"^Mythics\s*#\d+\s*:\s*", "", clean_t, flags=re.IGNORECASE).strip() or canon_subj
                items.append({
                    "plate_id": str(pid),
                    "study_id": str(st_id),
                    "plate_number": int(disp_ord),
                    "display_number": f"Plate {int(disp_ord):03d}",
                    "printed_number": int(printed_num),
                    "duplicate_number_flag": bool(dup_flag),
                    "badge_note": f"Printed #{int(printed_num)}" if dup_flag else None,
                    "title": clean_t,
                    "is_public": bool(is_pub),
                    "can_access": bool(is_pub or can_access_all),
                    "is_new": is_plate_new(pub_at, new_badge_days),
                    "deep_link": f"/#plate/{pid}",
                })
            return {
                "status": "success",
                "series_id": int(ser_id),
                "series_name": ser_name,
                "series_slug": ser_slug,
                "study_status": ser_status,
                "index_type": "mythics_manifest",
                "total_entries": len(items),
                "printed_positions": 61,
                "items": items,
            }

        # 3. Standard Study Index (all other current & future series — content plates only)
        rows = conn.execute(
            """
            SELECT sl.id, sl.study_id, sl.slide_number, sl.slide_title, st.title, st.study_number,
                   COALESCE(sl.is_public, FALSE), sl.published_at
            FROM study_slides sl
            JOIN studies st ON st.id = sl.study_id
            WHERE st.series_id = ?
              AND COALESCE(sl.is_front_matter, FALSE) = FALSE
              AND COALESCE(sl.is_enabled, TRUE) = TRUE
            ORDER BY st.id ASC, sl.slide_number ASC, sl.id ASC;
            """,
            (series_id,),
        ).fetchall()

        total_cnt = len(rows)
        pad_width = 3 if total_cnt >= 100 else 2
        items = []
        for idx_i, (pid, st_id, sl_num, sl_title, st_title, st_num, is_pub, pub_at) in enumerate(rows, start=1):
            raw_title = (sl_title or "").strip()
            if not raw_title or re.match(r"^(?:plate|slide|page)\s*#?\d+$", raw_title, flags=re.IGNORECASE):
                raw_title = (st_title or "").strip() or f"Plate {idx_i:0{pad_width}d}"
            clean_t = clean_archival_title(raw_title)
            # Avoid redundant "Plate 01:" prefix when Plate No is already displayed separately
            clean_t = re.sub(r"^(?:Plate|Study)\s*#?\d+\s*[:\-–—]\s*", "", clean_t, flags=re.IGNORECASE).strip() or clean_t
            disp_num = format_display_plate_number(idx_i) if pad_width == 2 else f"Plate {idx_i:03d}"
            items.append({
                "plate_id": str(pid),
                "study_id": str(st_id),
                "plate_number": idx_i,
                "slide_number": int(sl_num or idx_i),
                "display_number": disp_num,
                "title": clean_t,
                "is_public": bool(is_pub),
                "can_access": bool(is_pub or can_access_all),
                "is_new": is_plate_new(pub_at, new_badge_days),
                "deep_link": f"/#plate/{pid}",
            })

        return {
            "status": "success",
            "series_id": int(ser_id),
            "series_name": ser_name,
            "series_slug": ser_slug,
            "study_status": ser_status,
            "index_type": "standard",
            "total_entries": len(items),
            "items": items,
        }
    finally:
        conn.close()


@app.get("/api/mythics/manifest")
@app.get("/api/series/5/manifest")
def api_get_mythics_manifest():
    """Returns the reconciled 62-entry Mythics Study Index across 61 printed positions (duplicate #33 preserved)."""
    from mythics_profile_service import get_mythics_manifest, MYTHICS_PROFILE_ID, MYTHICS_PROFILE_VERSION
    conn = get_db()
    try:
        entries = get_mythics_manifest(conn)
        return {
            "status": "success",
            "series_id": 5,
            "profile_id": MYTHICS_PROFILE_ID,
            "profile_version": MYTHICS_PROFILE_VERSION,
            "printed_positions": 61,
            "total_entries": len(entries),
            "duplicate_number_33_flagged": any(e.get("duplicate_number_flag") for e in entries),
            "entries": entries,
        }
    finally:
        conn.close()


@app.post("/api/ocr/reprocess-mythics")
def api_reprocess_mythics_series(request: Request):
    """
    One-time idempotent batch refresh for Series #5 (Mythics) under MYTHICS_V1.
    Preserves original artwork, image_url, verbatim OCR, and Book View sequence.
    """
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ["curator", "admin"]:
        raise HTTPException(status_code=403, detail="Admin or Curator access required.")
    from mythics_profile_service import reprocess_mythics_series
    conn = get_db()
    try:
        res = reprocess_mythics_series(conn)
        _COLLECTIONS_CACHE.clear()
        _HERO_SLIDES_CACHE.clear()
        return {"status": "success", **res}
    finally:
        conn.close()


@app.post("/api/ocr/reprocess-ayudha")
def api_reprocess_ayudha_series(payload: ReprocessGitdRequest, request: Request):
    """
    Section 24: Reprocess Series — Ayudha (selective or full series).
    Supports `mode='preview'` and `mode='commit'`, preserving approved locks and permanent URLs.
    """
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ["curator", "admin"]:
        raise HTTPException(status_code=403, detail="Admin or Curator access required.")
    from ayudha_profile_service import reprocess_ayudha_plates
    conn = get_db()
    try:
        res = reprocess_ayudha_plates(
            conn=conn,
            plate_ids=payload.plate_ids,
            mode=payload.mode,
            preserve_approved=payload.preserve_approved,
            actor=user.get("email", "admin"),
        )
        if payload.mode == "commit":
            _COLLECTIONS_CACHE.clear()
            _HERO_SLIDES_CACHE.clear()
        return res
    finally:
        conn.close()


@app.post("/api/ocr/reprocess-gitd")
def api_reprocess_gitd_series(payload: ReprocessGitdRequest, request: Request):
    """
    Section 22: Reprocess Series — God is in the Details (selective or full series).
    Supports `mode='preview'` (compare existing vs newly extracted metadata/tags/notes)
    and `mode='commit'` (apply changes, log audit trail, preserve permanent URLs & access levels).
    """
    import urllib.request
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ["curator", "admin"]:
        raise HTTPException(status_code=403, detail="Admin or Curator access required.")
    from gitd_profile_service import (
        GITD_SERIES_ID,
        ensure_gitd_schema_and_profile,
        run_gitd_spatial_extraction,
        commit_gitd_plate_extraction,
    )

    conn = get_db()
    try:
        ensure_gitd_schema_and_profile(conn)
        sql = """
            SELECT sl.id, sl.study_id, sl.slide_title, sl.image_url,
                   COALESCE(sl.extracted_ocr_text, sl.plate_text, ''), sl.iconographic_tags, sl.review_status,
                   (SELECT COUNT(*) FROM study_slides s2 WHERE s2.study_id = sl.study_id) AS sibling_cnt
            FROM study_slides sl
            JOIN studies st ON st.id = sl.study_id
            WHERE st.series_id = ?
        """
        params: List[Any] = [GITD_SERIES_ID]
        if payload.plate_ids:
            ph = ",".join(["?"] * len(payload.plate_ids))
            sql += f" AND sl.id IN ({ph})"
            params.extend(payload.plate_ids)
        sql += " ORDER BY sl.slide_number ASC, sl.id ASC;"
        rows = conn.execute(sql, params).fetchall()

        items = []
        for pid, st_id, cur_title, img_url, raw_ocr, cur_tags_raw, rev_st, sib_cnt in rows:
            img_bytes = None
            if img_url:
                try:
                    if str(img_url).startswith("http"):
                        with urllib.request.urlopen(str(img_url), timeout=15) as resp:
                            img_bytes = resp.read()
                    else:
                        rel_clean = str(img_url).lstrip("/")
                        cand_p1 = BACKEND_DIR / rel_clean
                        cand_p2 = FRONTEND_DIR / rel_clean
                        for cp in (cand_p1, cand_p2):
                            if cp.exists():
                                img_bytes = cp.read_bytes()
                                break
                except Exception as _ie:
                    print(f"[GITD Reprocess] image fetch warning for {pid}: {_ie}")

            ext = run_gitd_spatial_extraction(image_bytes=img_bytes, raw_ocr=raw_ocr or "")
            new_obj = ext.get("object_metadata") or {}
            new_tags = [t["canonical_name"] for t in (ext.get("suggested_tags") or []) if t.get("approved") is not False]
            old_tags = parse_tags_json(cur_tags_raw)

            commit_info = None
            if payload.mode == "commit":
                commit_info = commit_gitd_plate_extraction(
                    conn=conn,
                    plate_id=pid,
                    study_id=st_id,
                    extraction=ext,
                    actor=user.get("email", "admin"),
                    run_type="reprocess_plate" if payload.plate_ids else "reprocess_series",
                    preserve_approved=payload.preserve_approved,
                    update_study_title=(int(sib_cnt or 1) == 1),
                )

            items.append({
                "plate_id": pid,
                "study_id": st_id,
                "image_url": img_url,
                "before": {
                    "slide_title": cur_title,
                    "tags": old_tags,
                    "review_status": rev_st,
                },
                "after": {
                    "object_metadata": new_obj,
                    "annotations_count": len(ext.get("annotations") or []),
                    "tags": new_tags,
                    "added_tags": [t for t in new_tags if t not in old_tags],
                    "removed_tags": [t for t in old_tags if t not in new_tags],
                    "plate_notes_markdown": ext.get("plate_notes_markdown") or "",
                },
                "committed": commit_info,
            })

        return {
            "status": "success",
            "mode": payload.mode,
            "processed_count": len(items),
            "items": items,
        }
    finally:
        conn.close()


# ----------------------------------------------------------------------------
# 3. ARCHIVE DATA STUDIO & ROW EXPLORER (ROUTE GUARDED - ADMIN ONLY)
# ----------------------------------------------------------------------------

class UpdateUserRolePayload(BaseModel):
    email: str
    role: str
    full_name: Optional[str] = None

@app.post("/api/admin/users/role")
def api_admin_update_role(payload: UpdateUserRolePayload, request: Request):
    """
    Super Admin endpoint to grant or modify user roles (admin, curator, scholar).
    """
    user = get_current_user_from_request(request)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required. Please sign in.")
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Forbidden: Only System Administrators can modify user roles.")
    
    clean_email = payload.email.strip().lower()
    clean_role = payload.role.strip().lower()
    if clean_role not in ["admin", "curator", "scholar"]:
        raise HTTPException(status_code=400, detail="Invalid role. Must be 'admin', 'curator', or 'scholar'.")
    
    conn = get_db()
    existing = conn.execute("SELECT id, full_name FROM users WHERE LOWER(email) = ?;", (clean_email,)).fetchone()
    if existing:
        conn.execute("UPDATE users SET role = ? WHERE LOWER(email) = ?;", (clean_role, clean_email))
        target_name = existing[1]
    else:
        new_id = f"usr_{uuid.uuid4().hex[:10]}"
        target_name = payload.full_name or clean_email.split('@')[0].capitalize()
        conn.execute("""
            INSERT INTO users (id, email, full_name, avatar_url, role)
            VALUES (?, ?, ?, 'https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?w=100&auto=format&fit=crop&q=80', ?);
        """, (new_id, clean_email, target_name, clean_role))
    
    conn.close()
    return {
        "status": "success",
        "message": f"User '{clean_email}' successfully assigned to '{clean_role}' role.",
        "email": clean_email,
        "role": clean_role
    }


_telemetry_cache = None
_telemetry_cache_time = 0

@app.get("/api/archival/telemetry")
def api_archival_telemetry():
    """
    Public route: Returns summary statistics and live table row counts 
    across the 4-tier data architecture for Data Studio telemetry.
    Optimized with pg_stat_user_tables single query and 60-second in-memory caching.
    """
    global _telemetry_cache, _telemetry_cache_time
    now = time.time()
    if _telemetry_cache and (now - _telemetry_cache_time < 60):
        return _telemetry_cache

    conn = get_db()
    table_stats = {}
    total_tables = 0

    try:
        if hasattr(conn, "_cur"):
            rows = conn.execute("""
                SELECT relname, n_live_tup
                FROM pg_stat_user_tables
                WHERE schemaname = 'public'
            """).fetchall()
            for r in rows:
                table_stats[r[0]] = max(0, int(r[1]))
            total_tables = len(table_stats)
        else:
            tables = conn.execute("SHOW TABLES;").fetchall()
            total_tables = len(tables)
            for t in tables:
                tname = t[0]
                try:
                    count = conn.execute(f"SELECT COUNT(*) FROM {tname}").fetchone()[0]
                    table_stats[tname] = count
                except Exception:
                    table_stats[tname] = 0
    finally:
        conn.close()

    res = {
        "status": "success",
        "engine": "postgres" if hasattr(conn, "_cur") else "duckdb",
        "total_tables": total_tables,
        "tables": table_stats
    }
    _telemetry_cache = res
    _telemetry_cache_time = now
    return res

@app.get("/api/admin/tables")

def api_list_tables(request: Request):
    """
    Guarded route: Lists all archive database tables and row counts.
    Restricted strictly to Administrator role (Curators access Visual OCR Studio only).
    """
    user = get_current_user_from_request(request)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Authentication required. Please sign in with an Administrator account."
        )
    if user.get("role") != "admin":
        raise HTTPException(
            status_code=403,
            detail="Forbidden: Data Studio is reserved for System Administrators. Curators have access to the Visual OCR Studio."
        )

    conn = get_db()
    tables = conn.execute("SHOW TABLES;").fetchall()
    table_stats = []
    
    # Categorization mapping for organized browsing
    def get_table_category(tname):
        if tname in ["studies", "study_slides", "series"]:
            return "core", "Core Content", 1
        elif tname in ["taxonomy_terms", "taxonomy_types", "term_aliases", "study_taxonomy_mappings", "ai_metadata_proposals", "dictionary_entries"]:
            return "taxonomy", "Controlled Taxonomy", 2
        elif tname in ["places", "periods_dynasties"]:
            return "geography", "Geography & Eras", 3
        elif tname in ["users", "user_subscriptions", "user_downloads", "user_behavior_logs", "premium_download_requests"]:
            return "telemetry", "Access & Telemetry", 4
        return "system", "Internal Schema", 5

    for t in tables:
        tname = t[0]
        count_res = conn.execute(f"SELECT COUNT(*) FROM {tname};").fetchone()
        row_count = count_res[0] if count_res else 0
        cols = conn.execute(f"PRAGMA table_info('{tname}')").fetchall()
        cat_key, cat_label, cat_order = get_table_category(tname)
        table_stats.append({
            "table_name": tname,
            "name": tname,
            "row_count": row_count,
            "category": cat_key,
            "category_label": cat_label,
            "category_order": cat_order,
            "columns": [{"name": c[1], "type": c[2]} for c in cols]
        })
    conn.close()
    
    # Sort tables cleanly by category order then table name
    table_stats.sort(key=lambda x: (x["category_order"], x["table_name"]))
    return {"tables": table_stats}

@app.get("/api/admin/tables/{table_name}")
@app.get("/api/admin/tables/{table_name}/rows")
def api_get_table_rows(
    table_name: str,
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    search: Optional[str] = Query(None),
    sort_by: Optional[str] = Query(None),
    sort_dir: Optional[str] = Query("asc"),
    filter_col: Optional[str] = None,
    filter_val: Optional[str] = None
):
    """
    Guarded route: Fetches paginated rows for any archive database table.
    Restricted strictly to Administrator role.
    """
    user = get_current_user_from_request(request)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Authentication required. Please sign in with an Administrator account."
        )
    if user.get("role") != "admin":
        raise HTTPException(
            status_code=403,
            detail="Forbidden: Data Studio is reserved for System Administrators. Curators have access to the Visual OCR Studio."
        )

    conn = get_db()
    
    valid_tables = [r[0] for r in conn.execute("SHOW TABLES;").fetchall()]
    if table_name not in valid_tables:
        conn.close()
        raise HTTPException(status_code=400, detail=f"Invalid table name: {table_name}")

    cols = conn.execute(f"PRAGMA table_info('{table_name}')").fetchall()
    col_names = [c[1] for c in cols]

    count_sql = f"SELECT COUNT(*) FROM {table_name}"
    where_clauses = []
    params = []

    if search:
        search_terms = []
        for c in col_names:
            search_terms.append(f"CAST({c} AS VARCHAR) ILIKE ?")
            params.append(f"%{search}%")
        where_clauses.append(f"({' OR '.join(search_terms)})")

    if filter_col and filter_val and filter_col in col_names:
        where_clauses.append(f"CAST({filter_col} AS VARCHAR) ILIKE ?")
        params.append(f"%{filter_val}%")

    if where_clauses:
        count_sql += " WHERE " + " AND ".join(where_clauses)

    total_rows = conn.execute(count_sql, params).fetchone()[0]

    select_sql = f"SELECT * FROM {table_name}"
    if where_clauses:
        select_sql += " WHERE " + " AND ".join(where_clauses)

    if sort_by and sort_by in col_names:
        dir_clean = "DESC" if sort_dir and sort_dir.lower() == "desc" else "ASC"
        select_sql += f" ORDER BY {sort_by} {dir_clean}"

    offset = (page - 1) * page_size
    select_sql += f" LIMIT {page_size} OFFSET {offset}"

    raw_rows = conn.execute(select_sql, params).fetchall()
    conn.close()

    result_rows = []
    for r in raw_rows:
        row_dict = {}
        for idx, col in enumerate(col_names):
            val = r[idx]
            if col == "embedding" and val is not None:
                if isinstance(val, (list, tuple)) and len(val) >= 3:
                    row_dict[col] = f"[FLOAT[128]: {val[0]:.2f}, {val[1]:.2f}, {val[2]:.2f}, ...]"
                else:
                    row_dict[col] = str(val)
            else:
                row_dict[col] = str(val) if val is not None else None
        result_rows.append(row_dict)

    return {
        "table_name": table_name,
        "columns": col_names,
        "total_rows": total_rows,
        "page": page,
        "page_size": page_size,
        "rows": result_rows
    }

# ----------------------------------------------------------------------------
# 4. DIGITAL RIGHTS MANAGEMENT & GPAY PREMIUM FLOW
# ----------------------------------------------------------------------------

class GPayPaymentRequest(BaseModel):
    study_id: str
    user_email: str
    transaction_ref: str
    amount_inr: float = 499.0

@app.post("/api/payment/simulate-gpay")
def api_simulate_gpay(req: GPayPaymentRequest, request: Request):
    from config import ALLOW_DEMO_LOGIN
    if not ALLOW_DEMO_LOGIN:
        raise HTTPException(status_code=404, detail="Not found")
    conn = get_db()
    req_id = f"pay_{uuid.uuid4().hex[:10]}"
    conn.execute("""
        INSERT INTO premium_download_requests VALUES (?, ?, ?, 'gpay', ?, ?, 'approved', CURRENT_TIMESTAMP)
    """, (req_id, req.study_id, req.user_email, req.transaction_ref, req.amount_inr))

    # Phase 2: Track user download license & subscription history
    user = get_current_user_from_request(request)
    user_id = user["sub"] if user else None
    dl_id = f"dl_{uuid.uuid4().hex[:10]}"
    try:
        conn.execute("""
            INSERT INTO user_downloads (id, user_id, study_id, license_ref, resolution, downloaded_at)
            VALUES (?, ?, ?, ?, '300dpi_master', CURRENT_TIMESTAMP);
        """, (dl_id, user_id, req.study_id, req_id))
    except Exception:
        pass

    sub_id = f"sub_{uuid.uuid4().hex[:10]}"
    try:
        conn.execute("""
            INSERT INTO user_subscriptions (id, user_id, tier, status, amount_inr, last_payment_date, payment_method)
            VALUES (?, ?, 'scholar_pro', 'active', ?, CURRENT_TIMESTAMP, 'gpay');
        """, (sub_id, user_id, req.amount_inr))
    except Exception:
        pass

    conn.close()

    return {
        "status": "success",
        "message": "Payment verified successfully via Google Pay UPI.",
        "download_license_id": req_id,
        "license_expiry": "Valid for 72 hours",
        "study_id": req.study_id,
        "notice": "Phase 2 subscription & download record created in DuckDB."
    }

@app.get("/api/gallery/3d-data")
def api_gallery_3d_data():
    """
    Returns slide plates formatted for Three.js WebGL 3D Sacred Bronze Gallery.
    """
    conn = get_db()
    rows = conn.execute("""
        SELECT 
            s.id AS slide_id,
            st.id AS study_id,
            st.title AS study_title,
            ser.name AS series_name,
            s.slide_number,
            s.slide_title,
            s.image_url
        FROM study_slides s
        JOIN studies st ON s.study_id = st.id
        JOIN series ser ON st.series_id = ser.id
        ORDER BY s.slide_number
    """).fetchall()

    slides = []
    for r in rows:
        slides.append({
            "slide_id": r[0],
            "study_id": r[1],
            "study_title": r[2],
            "series_name": r[3],
            "slide_number": r[4],
            "slide_title": r[5] or f"Plate {r[4]}",
            "image_url": format_media_url(r[6])
        })

    conn.close()
    return {
        "status": "success",
        "total_slides": len(slides),
        "slides": slides
    }

def format_media_url(url: Optional[str]) -> Optional[str]:
    """Ensures media URL has a leading slash for local relative paths,
    while leaving full HTTP/HTTPS remote storage URLs untouched."""
    if not url:
        return url
    u = url.strip()
    if u.startswith("http://") or u.startswith("https://") or u.startswith("/"):
        return u
    return f"/{u}"

from collections import OrderedDict

_HERO_SLIDES_CACHE: dict = {}
_THUMB_CACHE: "OrderedDict[str, bytes]" = OrderedDict()
_THUMB_CACHE_MAX = 160
_ALLOWED_THUMB_PREFIX = "https://storage.googleapis.com/fmm-iconography-media/"


@app.get("/api/thumb")
def api_get_thumbnail(
    url: str = Query(..., description="GCS archival media URL"),
    w: int = Query(480, ge=120, le=1080)
):
    """
    Fast, memory-bounded thumbnail resizer for UI cards (e.g. Recently Added carousel).
    Strictly restricted to FMM GCS media bucket so multi-megabyte 300 DPI PNGs load
    as ~25-45 KB JPEGs instead of 3+ MB raw plates.
    """
    from urllib.parse import unquote
    from io import BytesIO
    from PIL import Image as PILImage
    import urllib.request as _urlreq

    clean_url = url.strip().replace(" ", "%20")
    if not clean_url.startswith(_ALLOWED_THUMB_PREFIX):
        raise HTTPException(status_code=400, detail="Unsupported media origin")

    cache_key = f"{w}:{clean_url}"
    cached = _THUMB_CACHE.get(cache_key)
    if cached is not None:
        _THUMB_CACHE.move_to_end(cache_key)
        return Response(
            content=cached,
            media_type="image/jpeg",
            headers={"Cache-Control": "public, max-age=86400, immutable"}
        )

    try:
        req = _urlreq.Request(clean_url, headers={"User-Agent": "FMM-Thumb/1.0"})
        with _urlreq.urlopen(req, timeout=10) as resp:
            raw_bytes = resp.read()
        with PILImage.open(BytesIO(raw_bytes)) as img:
            if img.mode in ("RGBA", "LA", "P"):
                bg = PILImage.new("RGB", img.size, (20, 18, 15))
                if img.mode == "P":
                    img = img.convert("RGBA")
                bg.paste(img, mask=img.split()[-1] if img.mode in ("RGBA", "LA") else None)
                img = bg
            elif img.mode != "RGB":
                img = img.convert("RGB")
            if img.width > w:
                new_h = max(1, int(img.height * (w / float(img.width))))
                img = img.resize((w, new_h), PILImage.Resampling.LANCZOS)
            out = BytesIO()
            img.save(out, format="JPEG", quality=80, optimize=True, progressive=True)
            thumb_bytes = out.getvalue()
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Thumbnail generation failed: {e}")

    _THUMB_CACHE[cache_key] = thumb_bytes
    while len(_THUMB_CACHE) > _THUMB_CACHE_MAX:
        _THUMB_CACHE.popitem(last=False)

    return Response(
        content=thumb_bytes,
        media_type="image/jpeg",
        headers={"Cache-Control": "public, max-age=86400, immutable"}
    )


@app.get("/api/hero-slides")
def api_hero_slides(response: Response, limit: int = Query(6, ge=1, le=12)):
    """
    Returns featured open-access archival plates for the landing-page carousel
    and 'Recently Added to the Archives' section, with a 5-minute in-memory TTL
    cache and lightweight /api/thumb URLs for instant card rendering.
    """
    from urllib.parse import quote

    now = time.time()
    cached_entry = _HERO_SLIDES_CACHE.get(limit)
    if cached_entry and (now - cached_entry["ts"] < 30):
        response.headers["Cache-Control"] = "public, max-age=30"
        return cached_entry["payload"]

    conn = get_db()
    rows = conn.execute("""
        SELECT
            s.id AS slide_id,
            s.slide_number,
            s.slide_title,
            s.image_url,
            st.id AS study_id,
            st.title AS study_title,
            st.subtitle AS study_subtitle,
            st.access_level,
            st.total_slides,
            st.series_id,
            s.is_public,
            COALESCE(s.published_at, s.created_at) AS added_at
        FROM study_slides s
        JOIN studies st ON s.study_id = st.id
        JOIN series ser ON ser.id = st.series_id
        LEFT JOIN dictionary_plate_meta dpm ON dpm.plate_id = s.id
        WHERE s.image_url IS NOT NULL AND s.image_url != ''
          AND COALESCE(s.is_enabled, TRUE) = TRUE
          AND COALESCE(ser.is_enabled, TRUE) = TRUE
          AND COALESCE(s.is_front_matter, FALSE) = FALSE
          AND (dpm.plate_type IS NULL OR dpm.plate_type = 'definition_plate')
        ORDER BY
            COALESCE(s.published_at, s.created_at) DESC,
            s.slide_number DESC
        LIMIT ?
    """, (limit * 6,)).fetchall()
    conn.close()

    # Diversify across studies first so the carousel shows a balanced mix
    selected = []
    seen_series = set()
    leftovers = []
    for r in rows:
        ser_key = r[9] if r[9] is not None else r[4]
        if ser_key not in seen_series:
            seen_series.add(ser_key)
            selected.append(r)
        else:
            leftovers.append(r)
        if len(selected) >= limit:
            break
    for r in leftovers:
        if len(selected) >= limit:
            break
        selected.append(r)

    slides = []
    for r in selected:
        slide_number, slide_title, image_url = r[1], r[2], r[3]
        study_title, study_subtitle, access_level, total_slides = r[5], r[6], r[7], r[8]
        series_id, is_public, created_at = r[9], bool(r[10]), r[11]
        date_added = ""
        if created_at:
            try:
                if hasattr(created_at, "strftime"):
                    date_added = created_at.strftime("%d %b %Y").lstrip("0")
                else:
                    from datetime import datetime as _dt
                    date_added = _dt.fromisoformat(str(created_at).replace("Z", "+00:00")).strftime("%d %b %Y").lstrip("0")
            except Exception:
                date_added = str(created_at)[:10]
        if total_slides:
            badge = f"Featured Study \u00b7 Plate {slide_number} of {total_slides}"
        else:
            badge = "Featured Study \u00b7 Featured Plate"
        full_img = format_media_url(image_url)
        thumb_url = (
            f"/api/thumb?url={quote(full_img, safe='')}&w=480"
            if full_img and full_img.startswith(_ALLOWED_THUMB_PREFIX)
            else full_img
        )
        slides.append({
            "badge": badge,
            "plate_label": f"Plate {slide_number} of {total_slides}" if total_slides and total_slides > 1 else f"Plate {slide_number}",
            "date_added": date_added,
            "slide_number": slide_number,
            "total_slides": total_slides,
            "title": slide_title or study_title or f"Plate {slide_number}",
            "sub": study_subtitle or "Traditional Indian Iconography & Shilpa Shastra",
            "img": full_img,
            "thumb_url": thumb_url,
            "study_id": r[4],
            "study_title": study_title or "",
            "series_id": series_id,
            "is_public": is_public
        })

    payload = {"status": "success", "count": len(slides), "slides": slides}
    _HERO_SLIDES_CACHE[limit] = {"ts": now, "payload": payload}
    response.headers["Cache-Control"] = "public, max-age=300"
    return payload


def _prewarm_homepage_caches():
    """Background warm-up on startup so study covers, numbers, and recent plates load instantly."""
    import threading as _th
    from concurrent.futures import ThreadPoolExecutor

    def _run():
        try:
            dummy_resp = Response()
            # 1. Warm hero-slides & recent thumbnails
            hero_data = api_hero_slides(dummy_resp, limit=6)
            urls = [s.get("img") for s in (hero_data.get("slides") or []) if s.get("img")]

            # 2. Warm study cover URLs from DB
            conn = get_db()
            cover_rows = conn.execute("""
                SELECT min(sl.image_url)
                FROM series s
                JOIN studies st ON st.series_id = s.id
                JOIN study_slides sl ON sl.study_id = st.id
                GROUP BY s.id
                HAVING count(sl.id) > 0
            """).fetchall()
            conn.close()
            for r in cover_rows:
                if r and r[0]:
                    urls.append(format_media_url(r[0]))

            # 3. Pre-generate 480px thumbnails in parallel (strictly bounded)
            unique_urls = [u for u in dict.fromkeys(urls) if u and u.startswith(_ALLOWED_THUMB_PREFIX)][:12]
            with ThreadPoolExecutor(max_workers=4) as pool:
                for u in unique_urls:
                    pool.submit(api_get_thumbnail, u, 480)
        except Exception as e:
            print(f"[Prewarm] Skipped: {e}")

    _th.Thread(target=_run, daemon=True).start()


@app.on_event("startup")
def _on_startup_prewarm():
    try:
        conn = get_db()
        try:
            backfill_editorial_fields(conn)
        finally:
            conn.close()
    except Exception as e:
        print(f"[startup] Editorial backfill note: {e}")
    _prewarm_homepage_caches()

# ----------------------------------------------------------------------------
# 5. FRONTEND SPA SERVING
# ----------------------------------------------------------------------------

# Serve Frontend Index, Direct Public Pages & Policy Routes (Razorpay / Compliance Clean URLs)
@app.get("/")
@app.get("/about")
@app.get("/about-us")
@app.get("/membership")
@app.get("/pricing")
@app.get("/why-archives")
@app.get("/using-the-archives")
@app.get("/faqs")
@app.get("/faq")
@app.get("/privacy-policy")
@app.get("/terms-of-service")
@app.get("/terms")
@app.get("/terms-and-conditions")
@app.get("/copyright-usage")
@app.get("/membership-cancellation-refund")
@app.get("/membership-refund")
@app.get("/cancellation-and-refund")
@app.get("/refund-policy")
@app.get("/digital-delivery")
@app.get("/contact-grievance")
@app.get("/contact")
@app.get("/contact-us")
def serve_frontend_index():
    index_file = FRONTEND_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file, headers={"Cache-Control": "no-cache, must-revalidate"})
    return {"message": "FMM Iconography Archive API is running. Angular UI loading..."}


class AccountPreferencesPayload(BaseModel):
    marketing_updates_opt_in: bool = False
    whatsapp_opt_in: bool = False
    country_of_residence: Optional[str] = None


class AccountDeletionPayload(BaseModel):
    reason: Optional[str] = None


@app.get("/api/account/preferences")
def api_get_account_preferences(request: Request):
    """Returns the signed-in user's communication consent status and pending deletion request, if any."""
    user = get_current_user_from_request(request)
    if not user:
        raise HTTPException(status_code=401, detail="Please sign in to view your privacy preferences.")

    user_id = user["sub"]
    conn = get_db()
    try:
        _ensure_policy_acceptances_table(conn)
        _ensure_account_deletion_table(conn)

        def _latest_opt_in(policy_id: str) -> bool:
            row = conn.execute(
                """
                SELECT acceptance_action FROM policy_acceptances
                WHERE user_id = ? AND policy_id = ?
                ORDER BY accepted_at_utc DESC LIMIT 1;
                """,
                (user_id, policy_id),
            ).fetchone()
            if not row:
                return False
            return str(row[0]).lower() == "opted_in"

        marketing_opt_in = _latest_opt_in("marketing_updates")
        whatsapp_opt_in = _latest_opt_in("whatsapp_updates")

        del_row = conn.execute(
            """
            SELECT id, status, requested_at_utc FROM account_deletion_requests
            WHERE user_id = ? ORDER BY requested_at_utc DESC LIMIT 1;
            """,
            (user_id,),
        ).fetchone()
        deletion_request = None
        if del_row:
            deletion_request = {
                "id": del_row[0],
                "status": del_row[1],
                "requested_at_utc": str(del_row[2]) if del_row[2] is not None else None,
            }

        country_of_residence = _get_user_country_of_residence(conn, user_id)

        return {
            "status": "success",
            "email": user.get("email"),
            "country_of_residence": country_of_residence,
            "marketing_updates_opt_in": marketing_opt_in,
            "whatsapp_opt_in": whatsapp_opt_in,
            "deletion_request": deletion_request,
        }
    finally:
        conn.close()


@app.post("/api/account/preferences")
def api_update_account_preferences(payload: AccountPreferencesPayload, request: Request):
    """Allows signed-in users to grant or withdraw optional marketing and WhatsApp consent."""
    user = get_current_user_from_request(request)
    if not user:
        raise HTTPException(status_code=401, detail="Please sign in to update your privacy preferences.")

    user_id = user["sub"]
    email = user.get("email")
    conn = get_db()
    try:
        _ensure_policy_acceptances_table(conn)
        _record_policy_acceptance(
            conn,
            user_id,
            email,
            "marketing_updates",
            "opted_in" if payload.marketing_updates_opt_in else "withdrawn",
            "marketing_updates",
            request=request,
        )
        _record_policy_acceptance(
            conn,
            user_id,
            email,
            "whatsapp_updates",
            "opted_in" if payload.whatsapp_opt_in else "withdrawn",
            "whatsapp_updates",
            request=request,
        )
        try:
            conn.execute(
                """
                UPDATE archive_registrations
                SET email_updates_opt_in = ?, whatsapp_opt_in = ?
                WHERE user_id = ?;
                """,
                (bool(payload.marketing_updates_opt_in), bool(payload.whatsapp_opt_in), user_id),
            )
        except Exception:
            pass
        updated_country = None
        if payload.country_of_residence:
            updated_country = _set_user_country_of_residence(conn, user_id, payload.country_of_residence)
        conn.commit()
        return {
            "status": "success",
            "country_of_residence": updated_country or _get_user_country_of_residence(conn, user_id),
            "marketing_updates_opt_in": bool(payload.marketing_updates_opt_in),
            "whatsapp_opt_in": bool(payload.whatsapp_opt_in),
            "message": "Your account and privacy preferences have been updated.",
        }
    finally:
        conn.close()


@app.post("/api/account/delete-request")
def api_request_account_deletion(payload: AccountDeletionPayload, request: Request):
    """Logs an authenticated account deletion & personal data erasure request."""
    from datetime import datetime, timezone

    _check_rate_limit(request, "account_delete", max_requests=5, window_seconds=3600)
    user = get_current_user_from_request(request)
    if not user:
        raise HTTPException(status_code=401, detail="Please sign in to submit an account deletion request.")

    user_id = user["sub"]
    email = (user.get("email") or "").strip().lower()
    reason = (payload.reason or "").strip()[:500] or None
    req_id = f"del_{uuid.uuid4().hex[:10]}"
    ip_addr, _ = _extract_client_meta(request)
    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)

    conn = get_db()
    try:
        _ensure_account_deletion_table(conn)
        conn.execute(
            """
            INSERT INTO account_deletion_requests (id, user_id, email, reason, status, requested_at_utc, ip_address)
            VALUES (?, ?, ?, ?, 'requested', ?, ?);
            """,
            (req_id, user_id, email, reason, now_utc, ip_addr),
        )
        _record_policy_acceptance(
            conn,
            user_id,
            email,
            "privacy_policy",
            "account_deletion_requested",
            "account_deletion",
            request=request,
        )
        conn.commit()
        return {
            "status": "success",
            "request_id": req_id,
            "message": f"Account deletion request ({req_id}) received. We will acknowledge within 48 hours and process erasure in accordance with our Privacy Policy and applicable legal retention duties.",
        }
    finally:
        conn.close()


@app.get("/api/admin/policy-acceptances")
def api_admin_policy_acceptances(
    request: Request,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    policy_id: Optional[str] = None,
):
    """Admin/Curator-only audit log of immutable policy acceptance & consent records."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in {"admin", "curator"}:
        raise HTTPException(status_code=403, detail="Admin or curator access required.")

    conn = get_db()
    try:
        _ensure_policy_acceptances_table(conn)
        if policy_id:
            rows = conn.execute(
                """
                SELECT id, user_id, email, policy_id, policy_version,
                       acceptance_action, consent_purpose, accepted_at_utc, ip_address, user_agent
                FROM policy_acceptances
                WHERE policy_id = ?
                ORDER BY accepted_at_utc DESC
                LIMIT ? OFFSET ?;
                """,
                (policy_id.strip(), limit, offset),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT id, user_id, email, policy_id, policy_version,
                       acceptance_action, consent_purpose, accepted_at_utc, ip_address, user_agent
                FROM policy_acceptances
                ORDER BY accepted_at_utc DESC
                LIMIT ? OFFSET ?;
                """,
                (limit, offset),
            ).fetchall()
        records = [
            {
                "id": r[0],
                "user_id": r[1],
                "email": r[2],
                "policy_id": r[3],
                "policy_version": r[4],
                "acceptance_action": r[5],
                "consent_purpose": r[6],
                "accepted_at_utc": str(r[7]) if r[7] is not None else None,
                "ip_address": r[8],
                "user_agent": r[9],
            }
            for r in rows
        ]
        return {"status": "success", "count": len(records), "records": records}
    finally:
        conn.close()

# Mount frontend directory for static assets

# ==============================================================================
# CURATORIAL CRUD MAINTENANCE & AUDIT ROUTES
# ==============================================================================
import crud_service

@app.get("/api/crud/audit/logs")
def api_list_audit_logs(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    table_name: Optional[str] = None
):
    """Fetches chronological audit trail of all curatorial CRUD operations."""
    logs = crud_service.list_audit_logs(limit=limit, offset=offset, table_name=table_name)
    return {"status": "success", "count": len(logs), "logs": logs}

@app.get("/api/crud/fk-options/{field_name}")
def api_crud_fk_options(field_name: str):
    """Returns dropdown options for a foreign key field."""
    try:
        options = crud_service.get_fk_options(field_name)
        return {"field": field_name, "options": options}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/crud/cascade/{entity}/{record_id}")
async def cascade_impact(entity: str, record_id: str):
    """Return cascade impact tree for a record — used before confirming delete."""
    try:
        impact = crud_service.get_cascade_impact(entity, record_id)
        return impact
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/crud/{entity}")
def api_crud_list(
    entity: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    search: Optional[str] = None,
    sort_by: Optional[str] = None,
    sort_dir: str = "desc"
):
    """Lists paginated records for series, studies, dictionary, or catalog."""
    try:
        data = crud_service.list_records(entity, page=page, page_size=page_size,
                                         search=search, sort_by=sort_by, sort_dir=sort_dir)
        return data
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/crud/{entity}/{record_id}")
def api_crud_get(entity: str, record_id: str):
    """Gets a single record by ID."""
    try:
        rec = crud_service.get_record(entity, record_id)
        if not rec:
            raise HTTPException(status_code=404, detail=f"Record '{record_id}' not found in {entity}.")
        return {"status": "success", "record": rec}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/crud/{entity}")
async def api_crud_create(entity: str, request: Request):
    """Creates a new record with automatic audit tracking."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ["curator", "admin"]:
        raise HTTPException(status_code=401, detail="Authentication required. Sign in as Curator or Administrator.")
    
    try:
        body = await request.json()
        new_rec = crud_service.create_record(
            entity=entity,
            data=body,
            user_email=user.get("email", "curator@fivemetalmasonry.com"),
            user_role=user.get("role", "curator")
        )
        return {"status": "success", "message": f"Created new {entity} record successfully.", "record": new_rec}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.put("/api/crud/{entity}/{record_id}")
async def api_crud_update(entity: str, record_id: str, request: Request):
    """Updates an existing record and logs changes in audit trail."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ["curator", "admin"]:
        raise HTTPException(status_code=401, detail="Authentication required. Sign in as Curator or Administrator.")
    
    try:
        body = await request.json()
        updated_rec = crud_service.update_record(
            entity=entity,
            record_id=record_id,
            data=body,
            user_email=user.get("email", "curator@fivemetalmasonry.com"),
            user_role=user.get("role", "curator")
        )
        return {"status": "success", "message": f"Updated {entity} record '{record_id}' successfully.", "record": updated_rec}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.delete("/api/crud/{entity}/{record_id}")
def api_crud_delete(entity: str, record_id: str, request: Request, cascade: bool = False):
    """Deletes a record with relational safeguards and logs audit trail."""
    user = get_current_user_from_request(request)
    if not user or user.get("role") not in ["curator", "admin"]:
        raise HTTPException(status_code=401, detail="Authentication required. Sign in as Curator or Administrator.")
    
    try:
        result = crud_service.delete_record(
            entity=entity,
            record_id=record_id,
            cascade=cascade,
            user_email=user.get("email", "curator@fivemetalmasonry.com"),
            user_role=user.get("role", "curator")
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


app.include_router(_billing_admin_router)
app.include_router(_subscription_router)
app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend_static")


if __name__ == "__main__":
    import uvicorn
    print(f"Starting FMM Iconography Archive server on http://{HOST}:{PORT}")
    uvicorn.run(app, host=HOST, port=PORT)


