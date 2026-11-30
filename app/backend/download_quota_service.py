"""
PDF Download Quota, Velocity Guard & Archival License Policy Service.

All limits are live-configurable from Admin Hub -> Membership Plans & Rates
(backed by `param_config` under `param_group = 'download_limits'`).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple

from database import get_db

DOWNLOAD_LIMIT_DEFAULTS: Dict[str, Tuple[str, str, str]] = {
    "student_monthly_plate_limit": ("5", "integer", "Plate PDFs allowed per 30 days on Student Monthly plan"),
    "student_annual_plate_limit": ("40", "integer", "Plate PDFs allowed per 365 days on Student Annual plan"),
    "scholar_monthly_plate_limit": ("12", "integer", "Plate PDFs allowed per 30 days on Scholar Monthly plan"),
    "scholar_annual_plate_limit": ("120", "integer", "Plate PDFs allowed per 365 days on Scholar Annual plan"),
    "student_study_pdf_limit": ("1", "integer", "Full Study/Series PDFs allowed per rolling window for Student"),
    "student_study_pdf_window_days": ("60", "integer", "Rolling window (days) for Student full Study PDFs (60 = bi-monthly)"),
    "scholar_study_pdf_limit": ("1", "integer", "Full Study/Series PDFs allowed per rolling window for Scholar"),
    "scholar_study_pdf_window_days": ("30", "integer", "Rolling window (days) for Scholar full Study PDFs (30 = monthly)"),
    "study_pdf_min_membership_days": ("45", "integer", "Minimum active membership days required for Monthly plans to unlock full Study PDFs (Annual unlocks Day 1)"),
    "velocity_hourly_limit": ("5", "integer", "Maximum PDF downloads per user per rolling hour (anti-scraping)"),
    "velocity_daily_limit": ("10", "integer", "Maximum PDF downloads per user per rolling 24 hours (anti-scraping)"),
    "enable_pdf_license_footer": ("true", "boolean", "Stamp personalized archival license footer (name & email) on downloaded PDFs"),
}

_AUDIT_SCHEMA_READY = False


def ensure_download_quota_schema(conn) -> None:
    """Ensures `pdf_download_audit` table and default `param_config` download_limits rows exist."""
    global _AUDIT_SCHEMA_READY
    if _AUDIT_SCHEMA_READY:
        return
    conn.execute("""
        CREATE TABLE IF NOT EXISTS pdf_download_audit (
            id VARCHAR PRIMARY KEY,
            user_id VARCHAR NOT NULL,
            user_email VARCHAR,
            download_type VARCHAR NOT NULL,
            resource_id VARCHAR NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    for idx_sql in [
        "CREATE INDEX IF NOT EXISTS idx_pdf_dl_user_time ON pdf_download_audit (user_id, created_at);",
        "CREATE INDEX IF NOT EXISTS idx_pdf_dl_user_type_time ON pdf_download_audit (user_id, download_type, created_at);",
    ]:
        try:
            conn.execute(idx_sql)
        except Exception:
            pass

    for key, (default_val, vtype, desc) in DOWNLOAD_LIMIT_DEFAULTS.items():
        try:
            row = conn.execute(
                "SELECT id FROM param_config WHERE param_group = 'download_limits' AND param_key = ? LIMIT 1;",
                (key,),
            ).fetchone()
            if not row:
                conn.execute(
                    """
                    INSERT INTO param_config (
                        id, param_group, param_key, param_value, value_type, description,
                        is_sensitive, created_by, updated_by
                    ) VALUES (?, 'download_limits', ?, ?, ?, ?, FALSE, 'system', 'system');
                    """,
                    (uuid.uuid4().hex[:8], key, default_val, vtype, desc),
                )
        except Exception:
            pass
    _AUDIT_SCHEMA_READY = True


def get_download_policy(conn=None) -> Dict[str, Any]:
    """Reads live download quota policy from `param_config` (plus existing `trial_download_limit`)."""
    own = conn is None
    if own:
        conn = get_db()
    try:
        ensure_download_quota_schema(conn)
        rows = conn.execute(
            "SELECT param_key, param_value FROM param_config WHERE param_group = 'download_limits';"
        ).fetchall()
        raw = {r[0]: str(r[1]).strip() for r in rows if r[0] and r[1] is not None}

        trial_row = conn.execute(
            "SELECT param_value FROM param_config WHERE param_key = 'trial_download_limit' LIMIT 1;"
        ).fetchone()
        trial_limit = int(trial_row[0]) if (trial_row and str(trial_row[0]).strip().isdigit()) else 1

        def _int(k: str) -> int:
            val = raw.get(k, DOWNLOAD_LIMIT_DEFAULTS[k][0])
            try:
                return max(0, int(str(val).strip()))
            except Exception:
                return int(DOWNLOAD_LIMIT_DEFAULTS[k][0])

        def _bool(k: str) -> bool:
            val = raw.get(k, DOWNLOAD_LIMIT_DEFAULTS[k][0]).strip().lower()
            return val in ("true", "1", "yes", "on")

        return {
            "trial_plate_limit": trial_limit,
            "student_monthly_plate_limit": _int("student_monthly_plate_limit"),
            "student_annual_plate_limit": _int("student_annual_plate_limit"),
            "scholar_monthly_plate_limit": _int("scholar_monthly_plate_limit"),
            "scholar_annual_plate_limit": _int("scholar_annual_plate_limit"),
            "student_study_pdf_limit": _int("student_study_pdf_limit"),
            "student_study_pdf_window_days": max(1, _int("student_study_pdf_window_days")),
            "scholar_study_pdf_limit": _int("scholar_study_pdf_limit"),
            "scholar_study_pdf_window_days": max(1, _int("scholar_study_pdf_window_days")),
            "study_pdf_min_membership_days": _int("study_pdf_min_membership_days"),
            "velocity_hourly_limit": _int("velocity_hourly_limit"),
            "velocity_daily_limit": _int("velocity_daily_limit"),
            "enable_pdf_license_footer": _bool("enable_pdf_license_footer"),
        }
    finally:
        if own:
            conn.close()


def update_download_policy(updates: Dict[str, Any], actor: str = "admin") -> Dict[str, Any]:
    """Updates one or more download policy settings in `param_config` immediately."""
    conn = get_db()
    try:
        ensure_download_quota_schema(conn)
        for key, (default_val, vtype, desc) in DOWNLOAD_LIMIT_DEFAULTS.items():
            if key not in updates or updates[key] is None:
                continue
            val = updates[key]
            if vtype == "boolean":
                str_val = "true" if str(val).strip().lower() in ("true", "1", "yes", "on") else "false"
            else:
                str_val = str(max(0, int(val)))
            row = conn.execute(
                "SELECT id FROM param_config WHERE param_group = 'download_limits' AND param_key = ? LIMIT 1;",
                (key,),
            ).fetchone()
            if row:
                conn.execute(
                    "UPDATE param_config SET param_value = ?, updated_by = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?;",
                    (str_val, actor, row[0]),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO param_config (
                        id, param_group, param_key, param_value, value_type, description,
                        is_sensitive, created_by, updated_by
                    ) VALUES (?, 'download_limits', ?, ?, ?, ?, FALSE, ?, ?);
                    """,
                    (uuid.uuid4().hex[:8], key, str_val, vtype, desc, actor, actor),
                )
        if "trial_plate_limit" in updates and updates["trial_plate_limit"] is not None:
            t_val = str(max(0, int(updates["trial_plate_limit"])))
            trow = conn.execute("SELECT id FROM param_config WHERE param_key = 'trial_download_limit' LIMIT 1;").fetchone()
            if trow:
                conn.execute(
                    "UPDATE param_config SET param_value = ?, updated_by = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?;",
                    (t_val, actor, trow[0]),
                )
        conn.commit()
        return get_download_policy(conn)
    finally:
        conn.close()


def _parse_dt(val: Any) -> Optional[datetime]:
    if not val:
        return None
    if isinstance(val, datetime):
        return val if val.tzinfo else val.replace(tzinfo=timezone.utc)
    s = str(val).strip()
    if not s:
        return None
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def _get_user_plan_context(conn, user: Dict[str, Any]) -> Dict[str, Any]:
    """Resolves user's tier ('trial' | 'student' | 'scholar' | 'admin'), billing cycle ('monthly' | 'annual'), and active membership tenure in days."""
    role = str(user.get("role") or "").strip().lower()
    if role in ("admin", "curator"):
        return {"tier": "admin", "billing_cycle": "annual", "tenure_days": 9999}

    uid = str(user.get("sub") or user.get("id") or "")
    tier_raw = str(user.get("subscription_tier") or user.get("membership_tier") or "").strip().lower()
    billing_cycle = "annual" if ("annual" in tier_raw or "year" in tier_raw) else "monthly"
    tenure_days = 0
    now = datetime.now(timezone.utc)

    # Check active user_subscriptions if present
    try:
        sub = conn.execute(
            """
            SELECT tier, billing_cycle, created_at
            FROM user_subscriptions
            WHERE user_id = ? AND LOWER(status) IN ('active', 'trialing', 'paid')
            ORDER BY created_at DESC LIMIT 1;
            """,
            (uid,),
        ).fetchone()
        if sub:
            pcode = str(sub[0] or "").lower()
            bcyc = str(sub[1] or "").lower()
            if "annual" in pcode or "year" in pcode or "annual" in bcyc or "year" in bcyc:
                billing_cycle = "annual"
            if pcode:
                tier_raw = pcode
            start_dt = _parse_dt(sub[2])
            if start_dt:
                tenure_days = max(0, (now - start_dt).days)
    except Exception:
        try:
            sub2 = conn.execute(
                """
                SELECT tier, created_at
                FROM user_subscriptions
                WHERE user_id = ? AND LOWER(status) IN ('active', 'trialing', 'paid')
                ORDER BY created_at DESC LIMIT 1;
                """,
                (uid,),
            ).fetchone()
            if sub2:
                if sub2[0]:
                    tier_raw = str(sub2[0]).lower()
                    if "annual" in tier_raw or "year" in tier_raw:
                        billing_cycle = "annual"
                start_dt = _parse_dt(sub2[1])
                if start_dt:
                    tenure_days = max(0, (now - start_dt).days)
        except Exception:
            pass

    # Fallback to users table created_at / subscription_tier
    if tenure_days == 0 or not tier_raw:
        try:
            urow = conn.execute(
                "SELECT subscription_tier, created_at FROM users WHERE id = ? LIMIT 1;",
                (uid,),
            ).fetchone()
            if urow:
                if not tier_raw and urow[0]:
                    tier_raw = str(urow[0]).strip().lower()
                if "annual" in tier_raw or "year" in tier_raw:
                    billing_cycle = "annual"
                cdt = _parse_dt(urow[1])
                if cdt and tenure_days == 0:
                    tenure_days = max(0, (now - cdt).days)
        except Exception:
            pass

    if "student" in tier_raw:
        tier = "student"
    elif "scholar" in tier_raw or "pro" in tier_raw or "patron" in tier_raw or "paid" in tier_raw:
        tier = "scholar"
    elif "trial" in tier_raw or role == "trial":
        tier = "trial"
    else:
        tier = "trial"

    return {"tier": tier, "billing_cycle": billing_cycle, "tenure_days": tenure_days}


def check_and_record_pdf_download(
    conn,
    user: Optional[Dict[str, Any]],
    download_type: str,
    resource_id: str,
    record_on_allow: bool = True,
) -> Tuple[bool, int, Optional[str], Optional[str]]:
    """
    Enforces PDF download quotas, 45+ day / Annual gate for full Study PDFs, and velocity limits.
    Returns: (allowed, http_status, error_message, license_footer_text)
    """
    ensure_download_quota_schema(conn)
    policy = get_download_policy(conn)

    # License footer (for non-admin authenticated users when enabled)
    license_footer: Optional[str] = None
    if user and policy.get("enable_pdf_license_footer"):
        uname = (user.get("full_name") or user.get("name") or user.get("email") or "Archive Member").strip()
        uemail = (user.get("email") or "").strip()
        ident = f"{uname} ({uemail})" if (uemail and uemail.lower() != uname.lower()) else uname
        license_footer = f"Licensed for personal scholarly use to {ident} · Indian Iconography Archives by Five Metal Masonry"

    if not user:
        return False, 401, "Please sign in with an active membership to download archival PDFs.", None

    ctx = _get_user_plan_context(conn, user)
    if ctx["tier"] == "admin":
        return True, 200, None, None  # Admins/Curators exempt from quotas and footer

    uid = str(user.get("sub") or user.get("id") or "")
    uemail = str(user.get("email") or "")
    now = datetime.now(timezone.utc)

    # 1. Velocity cap (anti-scraping: hourly & daily)
    hr_limit = policy["velocity_hourly_limit"]
    day_limit = policy["velocity_daily_limit"]
    if hr_limit > 0:
        hr_cnt = conn.execute(
            "SELECT COUNT(*) FROM pdf_download_audit WHERE user_id = ? AND created_at >= ?;",
            (uid, now - timedelta(hours=1)),
        ).fetchone()[0]
        if int(hr_cnt) >= hr_limit:
            return (
                False, 429,
                f"Hourly PDF download limit reached ({hr_limit} PDFs/hour). Unlimited online reading remains available — please try again shortly.",
                None,
            )
    if day_limit > 0:
        day_cnt = conn.execute(
            "SELECT COUNT(*) FROM pdf_download_audit WHERE user_id = ? AND created_at >= ?;",
            (uid, now - timedelta(days=1)),
        ).fetchone()[0]
        if int(day_cnt) >= day_limit:
            return (
                False, 429,
                f"Daily PDF download limit reached ({day_limit} PDFs/day). Unlimited online reading remains available — your daily allowance resets in 24 hours.",
                None,
            )

    tier = ctx["tier"]
    bcyc = ctx["billing_cycle"]
    tenure_days = ctx["tenure_days"]

    # 2. Full Study / Series PDF Rules
    if download_type == "study":
        if tier == "trial":
            return (
                False, 403,
                "Full Study PDFs are not included on the Free Trial. Upgrade to an Annual Student or Scholar plan for immediate full Study PDF downloads.",
                None,
            )
        min_days = policy["study_pdf_min_membership_days"]
        if bcyc != "annual" and tenure_days < min_days:
            rem_days = max(1, min_days - tenure_days)
            return (
                False, 403,
                f"Full Study PDF downloads unlock immediately on Annual plans, or after {min_days} days of active Monthly membership ({rem_days} day{'s' if rem_days != 1 else ''} remaining). Individual Plate PDFs and unlimited online reading remain available.",
                None,
            )

        if tier == "student":
            s_lim = policy["student_study_pdf_limit"]
            s_win = policy["student_study_pdf_window_days"]
            label = f"{s_lim} full Study PDF per {s_win} days (bi-monthly)"
        else:
            s_lim = policy["scholar_study_pdf_limit"]
            s_win = policy["scholar_study_pdf_window_days"]
            label = f"{s_lim} full Study PDF per {s_win} days (monthly)"

        if s_lim <= 0:
            return False, 403, "Full Study PDF downloads are currently disabled for this plan tier.", None

        used = conn.execute(
            "SELECT COUNT(*) FROM pdf_download_audit WHERE user_id = ? AND download_type = 'study' AND created_at >= ?;",
            (uid, now - timedelta(days=s_win)),
        ).fetchone()[0]
        if int(used) >= s_lim:
            return (
                False, 429,
                f"You have used your full Study PDF allowance ({label}). Unlimited online reading and individual Plate PDFs remain available.",
                None,
            )

    # 3. Individual Plate PDF Rules
    else:
        if tier == "trial":
            p_lim = policy["trial_plate_limit"]
            used = conn.execute(
                "SELECT COUNT(*) FROM pdf_download_audit WHERE user_id = ? AND download_type = 'plate';",
                (uid,),
            ).fetchone()[0]
            if int(used) >= p_lim:
                return (
                    False, 403,
                    f"Free Trial includes {p_lim} Plate PDF download. Upgrade to a Student or Scholar plan for monthly/annual PDF allowances.",
                    None,
                )
        else:
            if tier == "student":
                p_lim = policy["student_annual_plate_limit"] if bcyc == "annual" else policy["student_monthly_plate_limit"]
            else:
                p_lim = policy["scholar_annual_plate_limit"] if bcyc == "annual" else policy["scholar_monthly_plate_limit"]
            p_win = 365 if bcyc == "annual" else 30
            period_lbl = "year" if bcyc == "annual" else "30 days"
            if p_lim <= 0:
                return False, 403, "Plate PDF downloads are not enabled for this plan tier.", None
            used = conn.execute(
                "SELECT COUNT(*) FROM pdf_download_audit WHERE user_id = ? AND download_type = 'plate' AND created_at >= ?;",
                (uid, now - timedelta(days=p_win)),
            ).fetchone()[0]
            if int(used) >= p_lim:
                return (
                    False, 429,
                    f"You have reached your Plate PDF allowance ({p_lim} Plate PDFs per {period_lbl}). Unlimited online reading remains available.",
                    None,
                )

    if record_on_allow:
        conn.execute(
            """
            INSERT INTO pdf_download_audit (id, user_id, user_email, download_type, resource_id, created_at)
            VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP);
            """,
            (f"dl_{uuid.uuid4().hex[:12]}", uid, uemail, download_type, str(resource_id)),
        )
        conn.commit()

    return True, 200, None, license_footer
