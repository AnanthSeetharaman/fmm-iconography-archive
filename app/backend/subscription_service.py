"""
Five Metal Masonry — Indian Iconography Archives
Recurring Payments & Domestic Subscription Management Engine (Version 1.0)

Additive extension preserving existing one-time Razorpay checkout & Admin Billing Hub:
- Domestic INR recurring only (Card Recurring, UPI AutoPay, eMandate); international recurring strictly disabled.
- Versioned Razorpay plan mappings (tier + interval + currency + gross paise + environment).
- Server-authoritative quotes with expiry, explicit consent capture, idempotent attempt locking.
- Exactly-once cycle fulfilment (unique provider_payment_id & provider_invoice_id per environment).
- Calendar-accurate paid intervals (month-end & leap-day safe, start inclusive / end exclusive, no grace period).
- Immediate cancellation preserving paid-through access; recovery & failed-renewal state tracking.
- Seamless integration with billing_service.py (same atomic ARC/... invoice sequence, PDFs, email logs, audit log).
- Normalized MRR (excl. GST) and ARR run-rate calculation for Admin Hub Subscriptions tab.
"""

from __future__ import annotations

import calendar
import hashlib
import json
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Callable, Dict, List, Optional, Tuple

import billing_service as bs
import razorpay_service as rzp

IST = bs.IST

DEFAULT_RECURRING_SETTINGS: Dict[str, Any] = {
    "domestic_autopay_enabled": True,
    "international_recurring_enabled": False,  # Locked OFF for v1.0
    "monthly_total_count": 12,
    "annual_total_count": 5,
    "supported_methods": ["card", "upi", "emandate"],
    "upcoming_reminder_days": 3,
    "reconciliation_cadence_minutes": 15,
    "quote_ttl_minutes": 15,
    "consent_policy_version": "v1.0-2026-12-01",
    "future_start_supported": True,
}

# Approved domestic base rates (fallback if membership_plans_config not customized)
DEFAULT_DOMESTIC_BASE_PAISE: Dict[Tuple[str, str], int] = {
    ("student", "monthly"): 14900,
    ("student", "annual"): 149900,
    ("scholar_pro", "monthly"): 39900,
    ("scholar_pro", "annual"): 399900,
}

TERMINAL_SUB_STATES = {"cancelled", "completed", "expired"}
ACTIVE_MRR_STATES = {"active", "authenticated"}


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _now_ist() -> datetime:
    return datetime.now(IST)


def _add_calendar_months(dt_utc: datetime, months: int) -> datetime:
    """
    Calendar-accurate month/year addition matching Razorpay's billing calendar
    (handles month-end e.g. Jan 31 -> Feb 28/29 and leap-day Feb 29 -> Feb 28 next year).
    """
    y = dt_utc.year + (dt_utc.month - 1 + months) // 12
    m = (dt_utc.month - 1 + months) % 12 + 1
    last_day = calendar.monthrange(y, m)[1]
    d = min(dt_utc.day, last_day)
    return dt_utc.replace(year=y, month=m, day=d)


def compute_cycle_end(start_utc: datetime, billing_cycle: str) -> datetime:
    """Computes exclusive cycle end timestamp aligned to billing calendar."""
    months = 12 if billing_cycle == "annual" else 1
    return _add_calendar_months(start_utc, months)


def _normalize_tier(tier: str) -> str:
    t = (tier or "scholar_pro").strip().lower()
    if t in ("scholar", "scholar_pro", "pro"):
        return "scholar_pro"
    if t == "student":
        return "student"
    raise ValueError(f"Unsupported recurring tier: {tier}. Only Student and Scholar domestic plans are eligible.")


def _normalize_cycle(cycle: str) -> str:
    c = (cycle or "monthly").strip().lower()
    if c in ("annual", "yearly", "year"):
        return "annual"
    if c in ("monthly", "month"):
        return "monthly"
    raise ValueError(f"Unsupported billing cycle: {cycle}.")


def _plan_fingerprint(tier: str, cycle: str, currency: str, amount_paise: int, env: str) -> str:
    raw = f"{tier}|{cycle}|{currency.upper()}|{int(amount_paise)}|{env.lower()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


# ---------------------------------------------------------------------------
# 1. ADDITIVE SCHEMA (REUSES EXISTING billing_* & user_subscriptions TABLES)
# ---------------------------------------------------------------------------

_SUB_SCHEMA_READY = False


def ensure_subscription_schema(conn) -> None:
    """Idempotently creates additive Recurring Payments & Subscription tables (once per process)."""
    global _SUB_SCHEMA_READY
    if _SUB_SCHEMA_READY:
        return
    bs.ensure_billing_schema(conn)
    ddls = [
        """
        CREATE TABLE IF NOT EXISTS subscription_settings_versions (
            version_id VARCHAR PRIMARY KEY,
            settings_json TEXT NOT NULL,
            updated_by VARCHAR,
            reason TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS subscription_plan_versions (
            plan_version_id VARCHAR PRIMARY KEY,
            fingerprint VARCHAR NOT NULL,
            tier VARCHAR NOT NULL,
            billing_cycle VARCHAR NOT NULL,
            razorpay_period VARCHAR NOT NULL,
            razorpay_interval INTEGER NOT NULL DEFAULT 1,
            currency VARCHAR NOT NULL DEFAULT 'INR',
            base_paise INTEGER NOT NULL,
            gst_rate_pct DOUBLE PRECISION NOT NULL,
            gst_paise INTEGER NOT NULL,
            amount_paise INTEGER NOT NULL,
            provider_plan_id VARCHAR NOT NULL,
            environment VARCHAR NOT NULL DEFAULT 'test',
            version_number INTEGER NOT NULL DEFAULT 1,
            is_active BOOLEAN NOT NULL DEFAULT TRUE,
            effective_from VARCHAR NOT NULL,
            request_json TEXT,
            response_json TEXT,
            created_by VARCHAR,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS subscription_consents (
            consent_id VARCHAR PRIMARY KEY,
            user_id VARCHAR NOT NULL,
            email VARCHAR,
            tier VARCHAR NOT NULL,
            billing_cycle VARCHAR NOT NULL,
            plan_version_id VARCHAR NOT NULL,
            policy_version VARCHAR NOT NULL,
            renewal_mode VARCHAR NOT NULL DEFAULT 'automatic',
            authorised_amount_paise INTEGER NOT NULL,
            currency VARCHAR NOT NULL DEFAULT 'INR',
            total_count INTEGER NOT NULL,
            billing_snapshot_json TEXT NOT NULL,
            ip_country VARCHAR,
            consented_at_utc TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS subscription_attempts (
            attempt_id VARCHAR PRIMARY KEY,
            quote_id VARCHAR NOT NULL,
            user_id VARCHAR NOT NULL,
            tier VARCHAR NOT NULL,
            billing_cycle VARCHAR NOT NULL,
            plan_version_id VARCHAR NOT NULL,
            consent_id VARCHAR,
            amount_paise INTEGER NOT NULL,
            base_paise INTEGER NOT NULL,
            gst_paise INTEGER NOT NULL,
            gst_rate_pct DOUBLE PRECISION NOT NULL,
            tax_type VARCHAR NOT NULL,
            total_count INTEGER NOT NULL,
            currency VARCHAR NOT NULL DEFAULT 'INR',
            environment VARCHAR NOT NULL DEFAULT 'test',
            provider_subscription_id VARCHAR,
            status VARCHAR NOT NULL DEFAULT 'quoted',
            billing_snapshot_json TEXT NOT NULL,
            quote_expires_at TIMESTAMP NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS membership_subscriptions (
            subscription_id VARCHAR PRIMARY KEY,
            user_id VARCHAR NOT NULL,
            email VARCHAR,
            tier VARCHAR NOT NULL,
            billing_cycle VARCHAR NOT NULL,
            plan_version_id VARCHAR NOT NULL,
            consent_id VARCHAR,
            provider_subscription_id VARCHAR UNIQUE NOT NULL,
            environment VARCHAR NOT NULL DEFAULT 'test',
            status VARCHAR NOT NULL DEFAULT 'created',
            mandate_status VARCHAR NOT NULL DEFAULT 'pending',
            payment_method_label VARCHAR,
            paid_count INTEGER NOT NULL DEFAULT 0,
            total_count INTEGER NOT NULL DEFAULT 12,
            base_paise INTEGER NOT NULL,
            gst_paise INTEGER NOT NULL,
            amount_paise INTEGER NOT NULL,
            currency VARCHAR NOT NULL DEFAULT 'INR',
            current_period_start TIMESTAMP,
            current_period_end TIMESTAMP,
            next_charge_at TIMESTAMP,
            cancel_requested_at TIMESTAMP,
            cancelled_at TIMESTAMP,
            cancel_reason TEXT,
            cancelled_by VARCHAR,
            billing_snapshot_json TEXT,
            last_synced_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS subscription_cycles (
            cycle_id VARCHAR PRIMARY KEY,
            subscription_id VARCHAR NOT NULL,
            user_id VARCHAR NOT NULL,
            cycle_number INTEGER NOT NULL DEFAULT 1,
            environment VARCHAR NOT NULL DEFAULT 'test',
            provider_invoice_id VARCHAR,
            provider_payment_id VARCHAR,
            order_id VARCHAR,
            archives_invoice_number VARCHAR,
            period_start TIMESTAMP,
            period_end TIMESTAMP,
            base_paise INTEGER NOT NULL DEFAULT 0,
            cgst_paise INTEGER NOT NULL DEFAULT 0,
            sgst_paise INTEGER NOT NULL DEFAULT 0,
            igst_paise INTEGER NOT NULL DEFAULT 0,
            paid_amount_paise INTEGER NOT NULL DEFAULT 0,
            currency VARCHAR NOT NULL DEFAULT 'INR',
            fulfilment_status VARCHAR NOT NULL DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            fulfilled_at TIMESTAMP
        );
        """,
    ]
    for ddl in ddls:
        conn.execute(ddl)

    # Unique indexes for exactly-once fulfilment & plan mapping safety
    idx_ddls = [
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_sub_cycle_env_pay ON subscription_cycles (environment, provider_payment_id) WHERE provider_payment_id IS NOT NULL;",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_sub_cycle_env_inv ON subscription_cycles (environment, provider_invoice_id) WHERE provider_invoice_id IS NOT NULL;",
    ]
    for iddl in idx_ddls:
        try:
            conn.execute(iddl)
        except Exception:
            pass

    cnt = conn.execute("SELECT COUNT(*) FROM subscription_settings_versions;").fetchone()[0]
    if not cnt:
        conn.execute(
            "INSERT INTO subscription_settings_versions (version_id, settings_json, updated_by, reason) VALUES (?, ?, 'system', 'Initial domestic AutoPay defaults');",
            ("sset_v0001", json.dumps(DEFAULT_RECURRING_SETTINGS)),
        )
    conn.commit()
    _SUB_SCHEMA_READY = True


# ---------------------------------------------------------------------------
# 2. RECURRING SETTINGS (VERSIONED, AUDITED, INTERNATIONAL LOCKED OFF)
# ---------------------------------------------------------------------------

def get_recurring_settings(conn) -> Dict[str, Any]:
    ensure_subscription_schema(conn)
    row = conn.execute(
        "SELECT version_id, settings_json, updated_by, reason, created_at FROM subscription_settings_versions ORDER BY created_at DESC LIMIT 1;"
    ).fetchone()
    merged = dict(DEFAULT_RECURRING_SETTINGS)
    if row:
        try:
            merged.update(json.loads(row[1] or "{}"))
        except Exception:
            pass
        merged["version_id"] = row[0]
        merged["updated_by"] = row[2]
        merged["reason"] = row[3]
        merged["updated_at"] = str(row[4]) if row[4] else None
    # Hard lock for v1.0 release: international recurring is ALWAYS disabled
    merged["international_recurring_enabled"] = False
    return merged


def save_recurring_settings(conn, updates: Dict[str, Any], actor: str, reason: str = "Admin recurring settings update") -> Dict[str, Any]:
    ensure_subscription_schema(conn)
    before = get_recurring_settings(conn)
    merged = {k: before.get(k, v) for k, v in DEFAULT_RECURRING_SETTINGS.items()}
    for k, v in (updates or {}).items():
        if k in DEFAULT_RECURRING_SETTINGS and v is not None:
            merged[k] = v
    # Enforce v1.0 boundaries
    merged["international_recurring_enabled"] = False
    mc = int(merged.get("monthly_total_count") or 12)
    ac = int(merged.get("annual_total_count") or 5)
    if mc < 1 or mc > 120:
        raise ValueError("Monthly cycle count must be between 1 and 120.")
    if ac < 1 or ac > 30:
        raise ValueError("Annual cycle count must be between 1 and 30.")
    merged["monthly_total_count"] = mc
    merged["annual_total_count"] = ac
    merged["domestic_autopay_enabled"] = bool(merged.get("domestic_autopay_enabled", True))
    merged["future_start_supported"] = bool(merged.get("future_start_supported", True))

    vid = f"sset_{uuid.uuid4().hex[:10]}"
    conn.execute(
        "INSERT INTO subscription_settings_versions (version_id, settings_json, updated_by, reason) VALUES (?, ?, ?, ?);",
        (vid, json.dumps(merged), actor, reason),
    )
    bs.record_billing_audit(
        conn, actor=actor, action="update_recurring_settings", entity_type="subscription_settings",
        entity_id=vid, reason=reason, before_obj=before, after_obj=merged,
    )
    conn.commit()
    merged["version_id"] = vid
    return merged


# ---------------------------------------------------------------------------
# 3. LIVE DOMESTIC PRICING & RAZORPAY PLAN PROVISIONING / VERSIONING
# ---------------------------------------------------------------------------

def _get_live_domestic_base_paise(conn, tier: str, cycle: str) -> int:
    """Reads live domestic base INR from membership_plans_config (or approved defaults)."""
    t = _normalize_tier(tier)
    c = _normalize_cycle(cycle)
    try:
        row = conn.execute(
            "SELECT param_value FROM system_params WHERE param_key = 'membership_plans_config' LIMIT 1;"
        ).fetchone()
        if row and row[0]:
            cfg = json.loads(row[0])
            for item in cfg.get("tiers", []):
                if item.get("id") == t:
                    val = item.get(f"in_{c}_inr")
                    if val is not None and float(val) > 0:
                        return int((Decimal(str(val)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    except Exception:
        pass
    return DEFAULT_DOMESTIC_BASE_PAISE[(t, c)]


def compute_domestic_recurring_amounts(
    conn,
    tier: str,
    cycle: str,
    billing_state: str = "Tamil Nadu",
) -> Dict[str, Any]:
    """Server-authoritative integer-paise domestic GST calculation using active Billing Settings."""
    t = _normalize_tier(tier)
    c = _normalize_cycle(cycle)
    bcfg = bs.get_active_billing_settings(conn)
    base_paise = _get_live_domestic_base_paise(conn, t, c)
    tax = bs.compute_billing_tax(
        base_paise=base_paise,
        billing_country="IN",
        billing_state=billing_state or "Tamil Nadu",
        customer_gstin=None,
        settings=bcfg,
    )
    return {
        "tier": t,
        "billing_cycle": c,
        "currency": "INR",
        "base_paise": tax["base_paise"],
        "gst_rate_pct": tax["gst_rate_pct"],
        "gst_paise": tax["gst_paise"],
        "cgst_paise": tax["cgst_paise"],
        "sgst_paise": tax["sgst_paise"],
        "igst_paise": tax["igst_paise"],
        "total_paise": tax["total_paise"],
        "tax_type": tax["tax_type"],
        "sac_code": tax["sac_code"],
        "supplier_gstin": bcfg.get("supplier_gstin", ""),
        "billing_settings_version_id": bcfg.get("version_id"),
    }


def provision_domestic_plan(
    conn,
    tier: str,
    cycle: str,
    actor: str = "system",
    environment: Optional[str] = None,
    provider_create_fn: Optional[Callable[..., dict]] = None,
) -> Dict[str, Any]:
    """
    Idempotently provisions or reuses the active Razorpay plan mapping for (tier, cycle, gross_paise, env).
    - Reuses matching active fingerprint (REC-016).
    - Creates a new version & retires old mapping when price or GST % changes gross amount (REC-074).
    - Validates provider response amount, currency & period before activating (REC-018).
    """
    ensure_subscription_schema(conn)
    t = _normalize_tier(tier)
    c = _normalize_cycle(cycle)
    env = (environment or rzp.get_razorpay_environment() or "test").lower()
    if env == "unconfigured":
        env = "test"

    pricing = compute_domestic_recurring_amounts(conn, t, c)
    amount_paise = pricing["total_paise"]
    rzp_period = "yearly" if c == "annual" else "monthly"
    fp = _plan_fingerprint(t, c, "INR", amount_paise, env)

    existing = conn.execute(
        """
        SELECT plan_version_id, provider_plan_id, version_number, amount_paise, base_paise, gst_rate_pct, gst_paise, is_active
        FROM subscription_plan_versions
        WHERE fingerprint = ? AND environment = ? AND is_active = TRUE
        LIMIT 1;
        """,
        (fp, env),
    ).fetchone()
    if existing:
        return {
            "plan_version_id": existing[0],
            "provider_plan_id": existing[1],
            "version_number": int(existing[2]),
            "tier": t,
            "billing_cycle": c,
            "razorpay_period": rzp_period,
            "amount_paise": int(existing[3]),
            "base_paise": int(existing[4]),
            "gst_rate_pct": float(existing[5]),
            "gst_paise": int(existing[6]),
            "environment": env,
            "reused": True,
        }

    # Determine next version number for this tier+cycle+env
    max_v = conn.execute(
        "SELECT COALESCE(MAX(version_number), 0) FROM subscription_plan_versions WHERE tier = ? AND billing_cycle = ? AND environment = ?;",
        (t, c, env),
    ).fetchone()[0]
    next_v = int(max_v or 0) + 1
    plan_label = f"Archives {'Student' if t == 'student' else 'Scholar'} {'Annual' if c == 'annual' else 'Monthly'} v{next_v}"

    creator = provider_create_fn or rzp.create_razorpay_plan
    req_payload = {
        "name": plan_label,
        "amount_paise": amount_paise,
        "period": rzp_period,
        "interval": 1,
        "currency": "INR",
        "notes": {"app": "5MM_ARCHIVES", "tier": t, "cycle": c, "version": f"v{next_v}", "fingerprint": fp},
    }
    resp = creator(**req_payload)
    if not resp or resp.get("error") or not resp.get("id"):
        err_msg = (resp or {}).get("error") or "Empty provider plan response"
        bs.record_billing_exception(conn, "plan_provisioning_failed", f"Plan {plan_label} failed: {err_msg}", severity="high")
        raise ValueError(f"Razorpay plan provisioning failed: {err_msg}")

    # Strict response verification before activation (REC-018)
    resp_item = resp.get("item") or {}
    resp_amt = int(resp_item.get("amount") or resp.get("amount") or 0)
    resp_cur = str(resp_item.get("currency") or resp.get("currency") or "").upper()
    resp_per = str(resp.get("period") or "").lower()
    if resp_amt != amount_paise or resp_cur != "INR" or resp_per != rzp_period:
        bs.record_billing_exception(
            conn, "plan_response_mismatch",
            f"Provider plan {resp.get('id')} mismatch: got ({resp_amt}, {resp_cur}, {resp_per}) expected ({amount_paise}, INR, {rzp_period})",
            severity="high",
        )
        raise ValueError("Provider plan response mismatch — activation rejected and flagged.")

    # Retire any older active mapping for this tier+cycle+env (keep historical rows intact!)
    conn.execute(
        "UPDATE subscription_plan_versions SET is_active = FALSE WHERE tier = ? AND billing_cycle = ? AND environment = ? AND is_active = TRUE;",
        (t, c, env),
    )
    pvid = f"spv_{uuid.uuid4().hex[:12]}"
    eff_date = _now_ist().strftime("%Y-%m-%d")
    conn.execute(
        """
        INSERT INTO subscription_plan_versions (
            plan_version_id, fingerprint, tier, billing_cycle, razorpay_period, razorpay_interval,
            currency, base_paise, gst_rate_pct, gst_paise, amount_paise, provider_plan_id,
            environment, version_number, is_active, effective_from, request_json, response_json, created_by
        ) VALUES (?, ?, ?, ?, ?, 1, 'INR', ?, ?, ?, ?, ?, ?, ?, TRUE, ?, ?, ?, ?);
        """,
        (
            pvid, fp, t, c, rzp_period,
            pricing["base_paise"], pricing["gst_rate_pct"], pricing["gst_paise"], amount_paise,
            str(resp["id"]), env, next_v, eff_date,
            json.dumps(req_payload), json.dumps(resp), actor,
        ),
    )
    bs.record_billing_audit(
        conn, actor=actor, action="provision_subscription_plan", entity_type="subscription_plan_version",
        entity_id=pvid, reason=f"Provisioned {plan_label} ({resp['id']})",
        after_obj={"provider_plan_id": resp["id"], "amount_paise": amount_paise, "period": rzp_period, "version": next_v},
    )
    conn.commit()
    return {
        "plan_version_id": pvid,
        "provider_plan_id": str(resp["id"]),
        "version_number": next_v,
        "tier": t,
        "billing_cycle": c,
        "razorpay_period": rzp_period,
        "amount_paise": amount_paise,
        "base_paise": pricing["base_paise"],
        "gst_rate_pct": pricing["gst_rate_pct"],
        "gst_paise": pricing["gst_paise"],
        "environment": env,
        "reused": False,
    }


def provision_all_domestic_plans(
    conn,
    actor: str = "admin",
    environment: Optional[str] = None,
    provider_create_fn: Optional[Callable[..., dict]] = None,
) -> List[Dict[str, Any]]:
    """Provisions all 4 domestic INR recurring plans (Student/Scholar × Monthly/Annual)."""
    results = []
    for t in ("student", "scholar_pro"):
        for c in ("monthly", "annual"):
            results.append(provision_domestic_plan(conn, t, c, actor=actor, environment=environment, provider_create_fn=provider_create_fn))
    return results


def get_active_plan_mapping(conn, tier: str, cycle: str, environment: Optional[str] = None) -> Optional[Dict[str, Any]]:
    ensure_subscription_schema(conn)
    t = _normalize_tier(tier)
    c = _normalize_cycle(cycle)
    env = (environment or rzp.get_razorpay_environment() or "test").lower()
    if env == "unconfigured":
        env = "test"
    pricing = compute_domestic_recurring_amounts(conn, t, c)
    fp = _plan_fingerprint(t, c, "INR", pricing["total_paise"], env)
    row = conn.execute(
        """
        SELECT plan_version_id, provider_plan_id, version_number, amount_paise, base_paise, gst_rate_pct, gst_paise, razorpay_period
        FROM subscription_plan_versions
        WHERE fingerprint = ? AND environment = ? AND is_active = TRUE
        LIMIT 1;
        """,
        (fp, env),
    ).fetchone()
    if not row:
        return None
    return {
        "plan_version_id": row[0],
        "provider_plan_id": row[1],
        "version_number": int(row[2]),
        "amount_paise": int(row[3]),
        "base_paise": int(row[4]),
        "gst_rate_pct": float(row[5]),
        "gst_paise": int(row[6]),
        "razorpay_period": row[7],
        "environment": env,
    }


# ---------------------------------------------------------------------------
# 4. ELIGIBILITY, QUOTE & IDEMPOTENT SUBSCRIPTION START
# ---------------------------------------------------------------------------

def evaluate_domestic_autopay_eligibility(
    conn,
    billing_country: str,
    residence_country: Optional[str] = None,
    ip_country: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Strictly enforces domestic INR AutoPay eligibility (REC-005, REC-006, REC-013):
    - Never exposes AutoPay to international accounts or country conflicts.
    - Never infers domestic eligibility from IP or INR alone.
    """
    rcfg = get_recurring_settings(conn)
    if not rcfg.get("domestic_autopay_enabled"):
        return {"eligible": False, "reason": "Automatic renewal is temporarily disabled; manual renewal remains available.", "code": "flag_disabled"}

    b_iso = (billing_country or "").strip().upper()
    r_iso = (residence_country or b_iso).strip().upper()
    ip_iso = (ip_country or "").strip().upper() or None

    if b_iso not in ("IN", "INDIA"):
        discrepancy = ip_iso in ("IN", "INDIA")
        return {
            "eligible": False,
            "discrepancy_flagged": discrepancy,
            "reason": "Automatic renewal (AutoPay) is available only for domestic India (INR) billing accounts."
            + (" Indian IP with overseas billing residence flagged for review." if discrepancy else ""),
            "code": "country_conflict" if discrepancy else "international_unsupported",
        }
    if r_iso not in ("IN", "INDIA"):
        return {
            "eligible": False,
            "discrepancy_flagged": True,
            "reason": "Country conflict between declared residence and India billing address — AutoPay unavailable until resolved.",
            "code": "country_conflict",
        }
    return {"eligible": True, "discrepancy_flagged": False, "reason": None, "code": "ok"}


def create_recurring_quote(
    conn,
    user: Dict[str, Any],
    tier: str,
    billing_cycle: str,
    billing_country: str = "IN",
    billing_state: str = "Tamil Nadu",
    residence_country: Optional[str] = None,
    ip_country: Optional[str] = None,
    environment: Optional[str] = None,
) -> Dict[str, Any]:
    """Returns server-authoritative recurring quote with plan mapping & expiry (REC-001..REC-006)."""
    ensure_subscription_schema(conn)
    elig = evaluate_domestic_autopay_eligibility(conn, billing_country, residence_country, ip_country)
    if not elig["eligible"]:
        raise ValueError(elig["reason"])

    t = _normalize_tier(tier)
    c = _normalize_cycle(billing_cycle)
    rcfg = get_recurring_settings(conn)
    pricing = compute_domestic_recurring_amounts(conn, t, c, billing_state=billing_state)
    total_count = int(rcfg["annual_total_count"] if c == "annual" else rcfg["monthly_total_count"])
    env = (environment or rzp.get_razorpay_environment() or "test").lower()
    if env == "unconfigured":
        env = "test"

    plan_map = get_active_plan_mapping(conn, t, c, environment=env)
    now_u = _now_utc()
    expires_u = now_u + timedelta(minutes=int(rcfg.get("quote_ttl_minutes") or 15))
    next_dt = compute_cycle_end(now_u, c)
    quote_id = f"sq_{uuid.uuid4().hex[:14]}"

    # Check if user already has an active paid membership to indicate future-start boundary
    uid = str(user.get("sub") or user.get("id") or "")
    existing_sub_row = conn.execute(
        "SELECT status, next_billing_date FROM user_subscriptions WHERE user_id = ? LIMIT 1;",
        (uid,),
    ).fetchone()
    future_start_at = None
    if existing_sub_row and str(existing_sub_row[0] or "").lower() == "active" and existing_sub_row[1]:
        try:
            nb = existing_sub_row[1]
            if isinstance(nb, str):
                nb = datetime.fromisoformat(nb.replace("Z", "+00:00"))
            if nb.tzinfo is None:
                nb = nb.replace(tzinfo=timezone.utc)
            if nb > now_u + timedelta(hours=1):
                future_start_at = nb
                next_dt = nb
        except Exception:
            pass

    return {
        "quote_id": quote_id,
        "eligible": True,
        "plan_mapping_available": bool(plan_map),
        "plan_version_id": plan_map["plan_version_id"] if plan_map else None,
        "provider_plan_id": plan_map["provider_plan_id"] if plan_map else None,
        "tier": t,
        "billing_cycle": c,
        "currency": "INR",
        "base_paise": pricing["base_paise"],
        "gst_rate_pct": pricing["gst_rate_pct"],
        "gst_paise": pricing["gst_paise"],
        "cgst_paise": pricing["cgst_paise"],
        "sgst_paise": pricing["sgst_paise"],
        "igst_paise": pricing["igst_paise"],
        "total_paise": pricing["total_paise"],
        "tax_type": pricing["tax_type"],
        "sac_code": pricing["sac_code"],
        "total_count": total_count,
        "policy_version": rcfg["consent_policy_version"],
        "future_start_supported": bool(rcfg.get("future_start_supported", True)),
        "future_start_at_utc": future_start_at.isoformat() if future_start_at else None,
        "next_charge_date_ist": next_dt.astimezone(IST).strftime("%d %b %Y"),
        "quote_expires_at_utc": expires_u.isoformat(),
        "environment": env,
    }


def start_recurring_subscription(
    conn,
    user: Dict[str, Any],
    tier: str,
    billing_cycle: str,
    autopay_consent: bool,
    policies_accepted: bool,
    billing_details: Dict[str, Any],
    client_expected_paise: Optional[int] = None,
    quote_id: Optional[str] = None,
    ip_country: Optional[str] = None,
    environment: Optional[str] = None,
    provider_sub_create_fn: Optional[Callable[..., dict]] = None,
    provider_plan_create_fn: Optional[Callable[..., dict]] = None,
) -> Dict[str, Any]:
    """
    Validates eligibility & explicit AutoPay consent, enforces server-authoritative amount (REC-010, REC-011),
    reuses open pending attempt to prevent double-click duplicate mandates (REC-028, REC-029),
    and creates a Razorpay Subscription mandate.
    """
    ensure_subscription_schema(conn)
    if not user:
        raise PermissionError("Authentication required.")
    if not policies_accepted:
        raise ValueError("You must accept the Terms of Service and Membership, Cancellation & Refund Policy.")
    if not autopay_consent:
        raise ValueError("Explicit AutoPay mandate consent is required before enabling automatic renewal.")

    b_country = str(billing_details.get("billing_country") or "IN").strip().upper()
    r_country = str(billing_details.get("residence_country") or b_country).strip().upper()
    b_state = str(billing_details.get("billing_state") or "Tamil Nadu").strip()
    elig = evaluate_domestic_autopay_eligibility(conn, b_country, r_country, ip_country)
    if not elig["eligible"]:
        raise ValueError(elig["reason"])

    uid = str(user.get("sub") or user.get("id") or "")
    email = str(user.get("email") or "")
    t = _normalize_tier(tier)
    c = _normalize_cycle(billing_cycle)
    rcfg = get_recurring_settings(conn)
    env = (environment or rzp.get_razorpay_environment() or "test").lower()
    if env == "unconfigured":
        env = "test"

    # Prevent second chargeable subscription when user already has an active/pending recurring mandate
    active_mandate = conn.execute(
        """
        SELECT subscription_id, status, provider_subscription_id
        FROM membership_subscriptions
        WHERE user_id = ? AND environment = ? AND status IN ('active', 'authenticated', 'pending')
        LIMIT 1;
        """,
        (uid, env),
    ).fetchone()
    if active_mandate:
        raise ValueError(f"An active or pending automatic renewal mandate ({active_mandate[0]}) already exists for your membership. Please cancel or resolve it first.")

    # Compute authoritative server pricing & reject tampered or stale client amount (REC-010, REC-011)
    pricing = compute_domestic_recurring_amounts(conn, t, c, billing_state=b_state)
    auth_paise = pricing["total_paise"]
    if client_expected_paise is not None and int(client_expected_paise) != auth_paise:
        raise ValueError(f"Quote mismatch: expected INR {bs._paise_to_inr(auth_paise):.2f}, received INR {bs._paise_to_inr(int(client_expected_paise)):.2f}. Please refresh quote and re-confirm consent.")

    # Ensure active plan mapping exists (auto-provision if missing, or fail gracefully REC-077)
    plan_map = get_active_plan_mapping(conn, t, c, environment=env)
    if not plan_map:
        if provider_plan_create_fn or rzp.razorpay_client:
            plan_map = provision_domestic_plan(conn, t, c, actor=email or uid, environment=env, provider_create_fn=provider_plan_create_fn)
        else:
            raise ValueError("AutoPay plan mapping is not provisioned for this plan yet. Manual one-time renewal remains available.")

    # Check future-start boundary for existing active manual paid member (REC-026, REC-027)
    now_u = _now_utc()
    start_at_unix = None
    existing_paid = conn.execute(
        "SELECT status, next_billing_date FROM user_subscriptions WHERE user_id = ? LIMIT 1;",
        (uid,),
    ).fetchone()
    if existing_paid and str(existing_paid[0] or "").lower() == "active" and existing_paid[1]:
        nb = existing_paid[1]
        if isinstance(nb, str):
            nb = datetime.fromisoformat(nb.replace("Z", "+00:00"))
        if nb.tzinfo is None:
            nb = nb.replace(tzinfo=timezone.utc)
        if nb > now_u + timedelta(hours=1):
            if not rcfg.get("future_start_supported", True):
                raise ValueError("Future-dated AutoPay start is not supported for your current active period; please opt in at expiry.")
            start_at_unix = int(nb.timestamp())

    # Idempotency / Double-click guard: reuse open pending attempt for same user+plan+amount (REC-028, REC-029)
    open_att = conn.execute(
        """
        SELECT attempt_id, provider_subscription_id, consent_id, amount_paise, total_count, quote_expires_at
        FROM subscription_attempts
        WHERE user_id = ? AND plan_version_id = ? AND environment = ? AND status IN ('created', 'pending')
          AND provider_subscription_id IS NOT NULL
        ORDER BY created_at DESC LIMIT 1;
        """,
        (uid, plan_map["plan_version_id"], env),
    ).fetchone()
    if open_att and int(open_att[3]) == auth_paise:
        return {
            "attempt_id": open_att[0],
            "subscription_id": open_att[1],
            "provider_subscription_id": open_att[1],
            "consent_id": open_att[2],
            "amount_paise": auth_paise,
            "currency": "INR",
            "total_count": int(open_att[4]),
            "reused_attempt": True,
            "key_id": rzp.RAZORPAY_KEY_ID,
            "plan_version_id": plan_map["plan_version_id"],
        }

    total_count = int(rcfg["annual_total_count"] if c == "annual" else rcfg["monthly_total_count"])
    consent_id = f"scon_{uuid.uuid4().hex[:12]}"
    attempt_id = f"satt_{uuid.uuid4().hex[:12]}"
    q_id = quote_id or f"sq_{uuid.uuid4().hex[:12]}"
    snap = {
        "billing_name": str(billing_details.get("billing_name") or user.get("name") or "").strip(),
        "email": email,
        "billing_country": b_country,
        "residence_country": r_country,
        "billing_state": b_state,
        "billing_address": str(billing_details.get("billing_address") or "").strip(),
        "billing_postal_code": str(billing_details.get("billing_postal_code") or "").strip(),
        "customer_gstin": (str(billing_details.get("customer_gstin") or "").strip().upper() or None),
        "sac_code": pricing["sac_code"],
        "gst_rate_pct": pricing["gst_rate_pct"],
        "tax_type": pricing["tax_type"],
        "base_paise": pricing["base_paise"],
        "cgst_paise": pricing["cgst_paise"],
        "sgst_paise": pricing["sgst_paise"],
        "igst_paise": pricing["igst_paise"],
        "total_paise": auth_paise,
    }
    snap_json = json.dumps(snap, ensure_ascii=False)

    # Persist explicit consent record (REC-009)
    conn.execute(
        """
        INSERT INTO subscription_consents (
            consent_id, user_id, email, tier, billing_cycle, plan_version_id, policy_version,
            renewal_mode, authorised_amount_paise, currency, total_count, billing_snapshot_json, ip_country
        ) VALUES (?, ?, ?, ?, ?, ?, ?, 'automatic', ?, 'INR', ?, ?, ?);
        """,
        (consent_id, uid, email, t, c, plan_map["plan_version_id"], rcfg["consent_policy_version"], auth_paise, total_count, snap_json, ip_country),
    )

    exp_dt = (now_u + timedelta(minutes=int(rcfg.get("quote_ttl_minutes") or 15))).replace(tzinfo=None)
    conn.execute(
        """
        INSERT INTO subscription_attempts (
            attempt_id, quote_id, user_id, tier, billing_cycle, plan_version_id, consent_id,
            amount_paise, base_paise, gst_paise, gst_rate_pct, tax_type, total_count,
            currency, environment, status, billing_snapshot_json, quote_expires_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'INR', ?, 'starting', ?, ?);
        """,
        (
            attempt_id, q_id, uid, t, c, plan_map["plan_version_id"], consent_id,
            auth_paise, pricing["base_paise"], pricing["gst_paise"], pricing["gst_rate_pct"],
            pricing["tax_type"], total_count, env, snap_json, exp_dt,
        ),
    )
    conn.commit()

    # Call Razorpay POST /v1/subscriptions
    sub_creator = provider_sub_create_fn or rzp.create_razorpay_subscription
    rzp_sub = sub_creator(
        plan_id=plan_map["provider_plan_id"],
        total_count=total_count,
        quantity=1,
        customer_notify=True,
        start_at=start_at_unix,
        notes={"app": "5MM_ARCHIVES", "attempt_ref": attempt_id, "user_id": uid, "tier": t, "cycle": c},
    )
    if not rzp_sub or rzp_sub.get("error") or not rzp_sub.get("id"):
        err_msg = (rzp_sub or {}).get("error") or "Subscription creation timeout or provider error"
        conn.execute(
            "UPDATE subscription_attempts SET status = 'unknown_pending_reconcile', updated_at = CURRENT_TIMESTAMP WHERE attempt_id = ?;",
            (attempt_id,),
        )
        bs.record_billing_exception(conn, "subscription_create_unknown", f"Attempt {attempt_id}: {err_msg}", severity="high")
        conn.commit()
        raise ValueError(f"Unable to start AutoPay mandate right now ({err_msg}). Manual renewal remains available.")

    prov_sub_id = str(rzp_sub["id"])
    local_sub_id = f"ARC-SUB-{uuid.uuid4().hex[:6].upper()}"
    conn.execute(
        "UPDATE subscription_attempts SET provider_subscription_id = ?, status = 'created', updated_at = CURRENT_TIMESTAMP WHERE attempt_id = ?;",
        (prov_sub_id, attempt_id),
    )
    conn.execute(
        """
        INSERT INTO membership_subscriptions (
            subscription_id, user_id, email, tier, billing_cycle, plan_version_id, consent_id,
            provider_subscription_id, environment, status, mandate_status, paid_count, total_count,
            base_paise, gst_paise, amount_paise, currency, next_charge_at, billing_snapshot_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'created', 'pending', 0, ?, ?, ?, ?, 'INR', ?, ?);
        """,
        (
            local_sub_id, uid, email, t, c, plan_map["plan_version_id"], consent_id,
            prov_sub_id, env, total_count, pricing["base_paise"], pricing["gst_paise"], auth_paise,
            datetime.fromtimestamp(start_at_unix, tz=timezone.utc).replace(tzinfo=None) if start_at_unix else None,
            snap_json,
        ),
    )
    bs.record_billing_audit(
        conn, actor=email or uid, action="start_subscription", entity_type="membership_subscription",
        entity_id=local_sub_id, reason="Member initiated domestic AutoPay",
        after_obj={"provider_subscription_id": prov_sub_id, "amount_paise": auth_paise, "total_count": total_count, "consent_id": consent_id},
    )
    conn.commit()
    return {
        "attempt_id": attempt_id,
        "local_subscription_id": local_sub_id,
        "subscription_id": prov_sub_id,
        "provider_subscription_id": prov_sub_id,
        "consent_id": consent_id,
        "amount_paise": auth_paise,
        "currency": "INR",
        "total_count": total_count,
        "reused_attempt": False,
        "future_start_at_unix": start_at_unix,
        "key_id": rzp.RAZORPAY_KEY_ID,
        "plan_version_id": plan_map["plan_version_id"],
    }


# ---------------------------------------------------------------------------
# 5. EXACTLY-ONCE CYCLE FULFILMENT, VERIFICATION & WEBHOOK HANDLING
# ---------------------------------------------------------------------------

def fulfil_verified_subscription_cycle(
    conn,
    provider_subscription_id: str,
    provider_payment_id: str,
    captured_amount_paise: int,
    currency: str = "INR",
    provider_invoice_id: Optional[str] = None,
    payment_status: str = "captured",
    payment_method: Optional[str] = None,
    period_start_utc: Optional[datetime] = None,
    period_end_utc: Optional[datetime] = None,
    environment: Optional[str] = None,
    actor: str = "system:recurring",
) -> Dict[str, Any]:
    """
    Transactional, idempotent, exactly-once fulfilment of a verified paid subscription cycle:
    - Rejects non-captured payments (REC-034) and nominal authorisation debits (REC-035).
    - Flags amount/currency mismatches as exceptions without granting access (REC-038, REC-039).
    - Deduplicates by (environment, provider_payment_id) & (environment, provider_invoice_id) (REC-043).
    - Flags duplicate distinct payment IDs for the same provider_invoice_id as duplicate-charge exception (REC-044).
    - Inserts 1 payment_orders_invoices row, updates user_subscriptions with verified calendar interval,
      and issues exactly 1 Archives GST Tax Invoice (ARC/...) via billing_service.
    """
    ensure_subscription_schema(conn)
    env = (environment or rzp.get_razorpay_environment() or "test").lower()
    if env == "unconfigured":
        env = "test"

    sub_row = conn.execute(
        """
        SELECT subscription_id, user_id, email, tier, billing_cycle, plan_version_id,
               amount_paise, base_paise, gst_paise, paid_count, total_count,
               current_period_end, billing_snapshot_json, status
        FROM membership_subscriptions
        WHERE provider_subscription_id = ? AND environment = ?
        LIMIT 1;
        """,
        (provider_subscription_id, env),
    ).fetchone()
    if not sub_row:
        bs.record_billing_exception(conn, "unknown_subscription", f"Unmatched provider subscription {provider_subscription_id} ({env})", severity="medium")
        conn.commit()
        return {"status": "quarantined", "reason": "unknown_subscription"}

    (local_sub_id, uid, email, tier, cycle, pvid, expected_paise, base_p, gst_p,
     paid_cnt, total_cnt, cur_end, snap_raw, cur_status) = sub_row

    # 1. Must be genuinely captured (REC-034)
    if str(payment_status or "").lower() != "captured":
        return {"status": "pending_verification", "reason": f"payment_status={payment_status}", "granted": False}

    # 2. Nominal authorisation debit check (e.g. ₹1 / ₹2 / ₹5 auth ping is NOT membership revenue — REC-035)
    if int(captured_amount_paise) < int(expected_paise) and int(captured_amount_paise) <= 500:
        return {"status": "auth_debit_ignored", "reason": "nominal_authorisation_debit", "granted": False}

    # 3. Currency & exact amount match (REC-038, REC-039)
    if str(currency or "").upper() != "INR":
        bs.record_billing_exception(conn, "currency_mismatch", f"Sub {local_sub_id} payment {provider_payment_id} currency={currency}", severity="high")
        conn.commit()
        return {"status": "exception", "reason": "currency_mismatch", "granted": False}
    if int(captured_amount_paise) != int(expected_paise):
        bs.record_billing_exception(
            conn, "amount_mismatch",
            f"Sub {local_sub_id} payment {provider_payment_id} got {captured_amount_paise} expected {expected_paise}",
            severity="high",
        )
        conn.commit()
        return {"status": "exception", "reason": "amount_mismatch", "granted": False}

    # 4. Idempotency check by (env, provider_payment_id) (REC-043, REC-048)
    existing_pay = conn.execute(
        "SELECT cycle_id, order_id, archives_invoice_number, period_end FROM subscription_cycles WHERE environment = ? AND provider_payment_id = ? LIMIT 1;",
        (env, provider_payment_id),
    ).fetchone()
    if existing_pay:
        return {
            "status": "already_fulfilled",
            "idempotent": True,
            "cycle_id": existing_pay[0],
            "order_id": existing_pay[1],
            "invoice_number": existing_pay[2],
            "period_end": str(existing_pay[3] or ""),
            "granted": True,
        }

    # 5. Duplicate distinct payment for the SAME provider_invoice_id (REC-044)
    if provider_invoice_id:
        existing_inv = conn.execute(
            "SELECT cycle_id, provider_payment_id, order_id, archives_invoice_number FROM subscription_cycles WHERE environment = ? AND provider_invoice_id = ? LIMIT 1;",
            (env, provider_invoice_id),
        ).fetchone()
        if existing_inv and existing_inv[1] != provider_payment_id:
            bs.record_billing_exception(
                conn, "duplicate_cycle_charge",
                f"Sub {local_sub_id} invoice {provider_invoice_id} captured twice: {existing_inv[1]} and {provider_payment_id}",
                severity="high",
            )
            conn.commit()
            return {
                "status": "duplicate_charge_exception",
                "cycle_id": existing_inv[0],
                "invoice_number": existing_inv[3],
                "granted": False,
            }

    # 6. Compute verified paid interval (start inclusive, end exclusive; calendar-accurate — REC-049, REC-050, REC-052)
    now_u = _now_utc()
    if period_start_utc:
        p_start = period_start_utc if period_start_utc.tzinfo else period_start_utc.replace(tzinfo=timezone.utc)
    elif cur_end:
        ce = cur_end if isinstance(cur_end, datetime) else datetime.fromisoformat(str(cur_end).replace("Z", "+00:00"))
        if ce.tzinfo is None:
            ce = ce.replace(tzinfo=timezone.utc)
        p_start = max(now_u, ce)
    else:
        p_start = now_u

    if period_end_utc:
        p_end = period_end_utc if period_end_utc.tzinfo else period_end_utc.replace(tzinfo=timezone.utc)
    else:
        p_end = compute_cycle_end(p_start, cycle)

    snap = json.loads(snap_raw or "{}")
    bcfg = bs.get_active_billing_settings(conn)
    tax = bs.compute_billing_tax(
        base_paise=int(base_p),
        billing_country="IN",
        billing_state=snap.get("billing_state") or "Tamil Nadu",
        customer_gstin=snap.get("customer_gstin"),
        settings=bcfg,
    )
    # Keep exact paid gross aligned if statutory GST rate changed on an existing fixed mandate (REC-075)
    if tax["total_paise"] != int(expected_paise):
        bs.record_billing_exception(
            conn, "statutory_tax_review_needed",
            f"Sub {local_sub_id} cycle paid {expected_paise} differs from current tax rate total {tax['total_paise']}; CA review flagged.",
            severity="medium",
        )

    cycle_num = int(paid_cnt or 0) + 1
    order_id = f"subord_{provider_payment_id}"[:48]
    cycle_id = f"scyc_{uuid.uuid4().hex[:12]}"
    duration_days = max(1, (p_end - p_start).days)

    # Insert linked order row into payment_orders_invoices so existing Orders/Invoices/Reports/CA Export include recurring seamlessly!
    conn.execute(
        """
        INSERT INTO payment_orders_invoices (
            order_id, user_id, email, tier, billing_cycle, duration_days, sac_code, currency,
            tax_type, base_paise, gst_paise, cgst_paise, sgst_paise, igst_paise, total_paise,
            billing_name, billing_country, billing_state, billing_address, billing_postal_code,
            customer_gstin, status, razorpay_payment_id, created_at_utc, paid_at_utc,
            pricing_region, tax_treatment, validation_status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, 'INR', ?, ?, ?, ?, ?, ?, ?, ?, 'IN', ?, ?, ?, ?, 'paid', ?, ?, ?, 'IN', ?, 'verified')
        ON CONFLICT (order_id) DO NOTHING;
        """,
        (
            order_id, uid, email, tier, cycle, duration_days,
            tax["sac_code"], tax["tax_type"],
            tax["base_paise"], tax["gst_paise"], tax["cgst_paise"], tax["sgst_paise"], tax["igst_paise"], int(expected_paise),
            snap.get("billing_name") or email,
            snap.get("billing_state") or "Tamil Nadu",
            snap.get("billing_address") or "",
            snap.get("billing_postal_code") or "",
            snap.get("customer_gstin"),
            provider_payment_id,
            now_u.replace(tzinfo=None),
            now_u.replace(tzinfo=None),
            tax["tax_treatment"],
        ),
    )

    # Issue exactly ONE Archives sequential GST invoice (ARC/2627/...) via billing_service (REC-070, REC-071)
    doc = bs.issue_or_get_invoice_document(conn, order_id, actor=actor)
    inv_num = doc.get("doc_number")

    # Record fulfilled cycle row
    conn.execute(
        """
        INSERT INTO subscription_cycles (
            cycle_id, subscription_id, user_id, cycle_number, environment,
            provider_invoice_id, provider_payment_id, order_id, archives_invoice_number,
            period_start, period_end, base_paise, cgst_paise, sgst_paise, igst_paise,
            paid_amount_paise, currency, fulfilment_status, fulfilled_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'INR', 'fulfilled', CURRENT_TIMESTAMP);
        """,
        (
            cycle_id, local_sub_id, uid, cycle_num, env,
            provider_invoice_id, provider_payment_id, order_id, inv_num,
            p_start.replace(tzinfo=None), p_end.replace(tzinfo=None),
            tax["base_paise"], tax["cgst_paise"], tax["sgst_paise"], tax["igst_paise"],
            int(expected_paise),
        ),
    )

    # Update membership_subscriptions (never regress period_end on out-of-order cycles — REC-053)
    new_status = "completed" if cycle_num >= int(total_cnt or 12) else "active"
    next_charge = None if new_status == "completed" else p_end.replace(tzinfo=None)
    final_end = p_end.replace(tzinfo=None)
    if cur_end:
        ce_naive = cur_end.replace(tzinfo=None) if isinstance(cur_end, datetime) else datetime.fromisoformat(str(cur_end).replace("Z", "+00:00")).replace(tzinfo=None)
        if ce_naive > final_end:
            final_end = ce_naive

    conn.execute(
        """
        UPDATE membership_subscriptions
        SET status = CASE WHEN status = 'cancelled' THEN 'cancelled' ELSE ? END,
            mandate_status = 'authorised',
            payment_method_label = COALESCE(NULLIF(?, ''), payment_method_label),
            paid_count = ?,
            current_period_start = COALESCE(current_period_start, ?),
            current_period_end = ?,
            next_charge_at = CASE WHEN status = 'cancelled' THEN NULL ELSE ? END,
            last_synced_at = CURRENT_TIMESTAMP,
            updated_at = CURRENT_TIMESTAMP
        WHERE subscription_id = ?;
        """,
        (new_status, payment_method or "", cycle_num, p_start.replace(tzinfo=None), final_end, next_charge, local_sub_id),
    )
    conn.execute(
        "UPDATE subscription_attempts SET status = 'fulfilled', updated_at = CURRENT_TIMESTAMP WHERE provider_subscription_id = ?;",
        (provider_subscription_id,),
    )

    # Grant paid membership entitlement in user_subscriptions
    amt_inr = bs._paise_to_inr(int(expected_paise))
    us_row = conn.execute("SELECT id FROM user_subscriptions WHERE user_id = ? LIMIT 1;", (uid,)).fetchone()
    if us_row:
        conn.execute(
            """
            UPDATE user_subscriptions
            SET tier = ?, status = 'active', payment_method = 'razorpay_autopay',
                verification_status = 'approved', billing_cycle = ?,
                last_payment_date = CURRENT_TIMESTAMP, next_billing_date = ?, amount_inr = ?
            WHERE user_id = ?;
            """,
            (tier, cycle, final_end, amt_inr, uid),
        )
    else:
        conn.execute(
            """
            INSERT INTO user_subscriptions (
                id, user_id, tier, status, billing_cycle, amount_inr, payment_method,
                verification_status, last_payment_date, next_billing_date
            ) VALUES (?, ?, ?, 'active', ?, ?, 'razorpay_autopay', 'approved', CURRENT_TIMESTAMP, ?);
            """,
            (f"sub_{uuid.uuid4().hex[:12]}", uid, tier, cycle, amt_inr, final_end),
        )

    bs.record_billing_audit(
        conn, actor=actor, action="fulfil_subscription_cycle", entity_type="subscription_cycle",
        entity_id=cycle_id, reason=f"Cycle #{cycle_num} fulfilled for {local_sub_id}",
        after_obj={"order_id": order_id, "invoice_number": inv_num, "amount_paise": int(expected_paise), "period_end": str(final_end)},
    )
    conn.commit()
    return {
        "status": "fulfilled",
        "idempotent": False,
        "cycle_id": cycle_id,
        "local_subscription_id": local_sub_id,
        "order_id": order_id,
        "invoice_number": inv_num,
        "doc_id": doc.get("doc_id"),
        "period_start": p_start.isoformat(),
        "period_end": final_end.isoformat(),
        "next_charge_at": next_charge.isoformat() if next_charge else None,
        "paid_count": cycle_num,
        "total_count": int(total_cnt or 12),
        "granted": True,
    }


def process_subscription_webhook_event(
    conn,
    event_name: str,
    event_data: Dict[str, Any],
    environment: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Handles Razorpay subscription.* webhook events safely, idempotently, and out-of-order safe:
    - subscription.authenticated -> record mandate; NO entitlement without captured payment (REC-035, REC-036)
    - subscription.activated -> lifecycle status only; NO entitlement without payment (REC-037)
    - subscription.charged -> verify & fulfil paid cycle exactly once (REC-043)
    - subscription.pending / halted -> track retry/halted without revoking valid paid-through period (REC-045, REC-059, REC-061)
    - subscription.cancelled / completed -> stop future renewal, preserve paid-through access (REC-055, REC-065)
    - subscription.updated / paused / resumed -> refresh schedule/state without granting access
    """
    ensure_subscription_schema(conn)
    env = (environment or rzp.get_razorpay_environment() or "test").lower()
    if env == "unconfigured":
        env = "test"

    payload = event_data.get("payload") or {}
    sub_ent = (payload.get("subscription") or {}).get("entity") or {}
    pay_ent = (payload.get("payment") or {}).get("entity") or {}
    prov_sub_id = str(sub_ent.get("id") or pay_ent.get("subscription_id") or "").strip()
    if not prov_sub_id:
        return {"status": "ignored", "reason": "no_subscription_id"}

    # Check account/app scope & environment isolation (REC-054, REC-093)
    sub_row = conn.execute(
        "SELECT subscription_id, status, current_period_end, environment FROM membership_subscriptions WHERE provider_subscription_id = ? LIMIT 1;",
        (prov_sub_id,),
    ).fetchone()
    if not sub_row:
        return {"status": "quarantined", "reason": "unknown_or_foreign_subscription", "provider_subscription_id": prov_sub_id}
    if str(sub_row[3] or "").lower() != env:
        return {"status": "rejected_env_mismatch", "reason": f"event_env={env} != sub_env={sub_row[3]}"}

    local_sub_id, cur_status = sub_row[0], str(sub_row[1] or "created").lower()

    if event_name == "subscription.authenticated":
        conn.execute(
            """
            UPDATE membership_subscriptions
            SET mandate_status = 'authorised',
                status = CASE WHEN status = 'created' THEN 'authenticated' ELSE status END,
                last_synced_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
            WHERE subscription_id = ?;
            """,
            (local_sub_id,),
        )
        conn.commit()
        return {"status": "ok", "handled": event_name, "local_subscription_id": local_sub_id, "granted": False}

    if event_name == "subscription.activated":
        # Update lifecycle status only; NEVER grant paid membership on status alone (REC-037)
        conn.execute(
            """
            UPDATE membership_subscriptions
            SET mandate_status = 'authorised',
                status = CASE WHEN status IN ('created', 'authenticated') THEN 'active' ELSE status END,
                last_synced_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
            WHERE subscription_id = ?;
            """,
            (local_sub_id,),
        )
        conn.commit()
        return {"status": "ok", "handled": event_name, "local_subscription_id": local_sub_id, "granted": False}

    if event_name == "subscription.charged":
        pay_id = str(pay_ent.get("id") or "").strip()
        inv_id = str(pay_ent.get("invoice_id") or sub_ent.get("latest_invoice") or "").strip() or None
        amt = int(pay_ent.get("amount") or 0)
        cur = str(pay_ent.get("currency") or "INR").upper()
        p_st = str(pay_ent.get("status") or "captured").lower()
        method = str(pay_ent.get("method") or "")
        p_start = datetime.fromtimestamp(int(sub_ent["current_start"]), tz=timezone.utc) if sub_ent.get("current_start") else None
        p_end = datetime.fromtimestamp(int(sub_ent["current_end"]), tz=timezone.utc) if sub_ent.get("current_end") else None
        return fulfil_verified_subscription_cycle(
            conn,
            provider_subscription_id=prov_sub_id,
            provider_payment_id=pay_id,
            captured_amount_paise=amt,
            currency=cur,
            provider_invoice_id=inv_id,
            payment_status=p_st,
            payment_method=method,
            period_start_utc=p_start,
            period_end_utc=p_end,
            environment=env,
            actor="system:webhook:subscription.charged",
        )

    if event_name in ("subscription.pending", "subscription.halted"):
        target_st = "halted" if event_name == "subscription.halted" else "pending"
        # Out-of-order safety: never regress active paid entitlement (REC-045, REC-059)
        if cur_status not in ("cancelled", "completed"):
            conn.execute(
                """
                UPDATE membership_subscriptions
                SET status = ?,
                    mandate_status = CASE WHEN ? = 'halted' THEN 'halted' ELSE mandate_status END,
                    last_synced_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
                WHERE subscription_id = ?;
                """,
                (target_st, target_st, local_sub_id),
            )
            conn.commit()
        return {"status": "ok", "handled": event_name, "local_subscription_id": local_sub_id, "granted": False}

    if event_name in ("subscription.cancelled", "subscription.completed"):
        target_st = "cancelled" if event_name == "subscription.cancelled" else "completed"
        conn.execute(
            """
            UPDATE membership_subscriptions
            SET status = ?,
                mandate_status = ?,
                next_charge_at = NULL,
                cancelled_at = CASE WHEN ? = 'cancelled' THEN COALESCE(cancelled_at, CURRENT_TIMESTAMP) ELSE cancelled_at END,
                last_synced_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
            WHERE subscription_id = ?;
            """,
            (target_st, target_st, target_st, local_sub_id),
        )
        conn.commit()
        return {"status": "ok", "handled": event_name, "local_subscription_id": local_sub_id, "paid_through_preserved": True}

    if event_name in ("subscription.updated", "subscription.paused", "subscription.resumed"):
        new_st = "paused" if event_name == "subscription.paused" else ("active" if event_name == "subscription.resumed" else cur_status)
        conn.execute(
            "UPDATE membership_subscriptions SET status = ?, last_synced_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP WHERE subscription_id = ?;",
            (new_st, local_sub_id),
        )
        conn.commit()
        return {"status": "ok", "handled": event_name, "local_subscription_id": local_sub_id}

    return {"status": "ignored", "event": event_name}


# ---------------------------------------------------------------------------
# 6. CANCELLATION (IMMEDIATE MANDATE STOP, PRESERVE PAID-THROUGH ACCESS)
# ---------------------------------------------------------------------------

def cancel_recurring_subscription(
    conn,
    local_or_provider_id: str,
    actor: str,
    reason: str = "Member cancelled automatic renewal",
    is_admin: bool = False,
    requesting_user_id: Optional[str] = None,
    provider_cancel_fn: Optional[Callable[..., dict]] = None,
) -> Dict[str, Any]:
    """
    Cancels Razorpay subscription immediately (cancel_at_cycle_end=False) to prevent future debits,
    while preserving local paid-through membership access (REC-055, REC-056, REC-067).
    Confirms provider cancellation before marking locally cancelled; marks cancel_pending on timeout.
    """
    ensure_subscription_schema(conn)
    row = conn.execute(
        """
        SELECT subscription_id, user_id, provider_subscription_id, status, current_period_end, environment
        FROM membership_subscriptions
        WHERE subscription_id = ? OR provider_subscription_id = ?
        LIMIT 1;
        """,
        (local_or_provider_id, local_or_provider_id),
    ).fetchone()
    if not row:
        raise ValueError("Subscription not found.")
    local_id, owner_uid, prov_sub_id, cur_status, cur_end, env = row
    if not is_admin and str(owner_uid) != str(requesting_user_id or ""):
        raise PermissionError("Forbidden: cannot cancel another member's subscription.")
    if str(cur_status).lower() == "cancelled":
        return {"status": "cancelled", "idempotent": True, "subscription_id": local_id, "paid_through": str(cur_end or "")}

    conn.execute(
        "UPDATE membership_subscriptions SET cancel_requested_at = CURRENT_TIMESTAMP, cancel_reason = ?, cancelled_by = ?, updated_at = CURRENT_TIMESTAMP WHERE subscription_id = ?;",
        (reason, actor, local_id),
    )
    conn.commit()

    canceller = provider_cancel_fn or rzp.cancel_razorpay_subscription
    resp = canceller(prov_sub_id, cancel_at_cycle_end=False)
    if not resp or resp.get("error"):
        err_msg = (resp or {}).get("error") or "Provider cancellation timeout"
        conn.execute(
            "UPDATE membership_subscriptions SET status = 'cancellation_pending', updated_at = CURRENT_TIMESTAMP WHERE subscription_id = ?;",
            (local_id,),
        )
        bs.record_billing_exception(conn, "stale_cancellation", f"Cancel timeout for {local_id}: {err_msg}", severity="high")
        conn.commit()
        return {
            "status": "cancellation_pending",
            "subscription_id": local_id,
            "message": "Cancellation requested; awaiting confirmation from Razorpay. Please check status shortly.",
            "paid_through": str(cur_end or ""),
        }

    conn.execute(
        """
        UPDATE membership_subscriptions
        SET status = 'cancelled', mandate_status = 'cancelled', next_charge_at = NULL,
            cancelled_at = CURRENT_TIMESTAMP, last_synced_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
        WHERE subscription_id = ?;
        """,
        (local_id,),
    )
    bs.record_billing_audit(
        conn, actor=actor, action="cancel_subscription", entity_type="membership_subscription",
        entity_id=local_id, reason=reason,
        before_obj={"status": cur_status},
        after_obj={"status": "cancelled", "paid_through_preserved": str(cur_end or "")},
    )
    conn.commit()
    return {
        "status": "cancelled",
        "subscription_id": local_id,
        "provider_subscription_id": prov_sub_id,
        "paid_through": str(cur_end or ""),
        "message": "Automatic renewal stopped. Your paid membership remains active through your paid-through date.",
    }


# ---------------------------------------------------------------------------
# 7. ADMIN METRICS (MRR EXCL. GST, ARR = MRR * 12) & MEMBER RENEWAL STATUS
# ---------------------------------------------------------------------------

def get_admin_subscriptions_summary(conn, q: Optional[str] = None, status: Optional[str] = None, tier: Optional[str] = None) -> Dict[str, Any]:
    ensure_subscription_schema(conn)
    rows = conn.execute(
        """
        SELECT subscription_id, user_id, email, tier, billing_cycle, plan_version_id,
               provider_subscription_id, environment, status, mandate_status, payment_method_label,
               paid_count, total_count, base_paise, gst_paise, amount_paise,
               current_period_start, current_period_end, next_charge_at,
               cancel_requested_at, cancelled_at, cancel_reason, last_synced_at, created_at
        FROM membership_subscriptions
        ORDER BY created_at DESC;
        """
    ).fetchall()

    now_u = _now_utc().replace(tzinfo=None)
    in_7d = now_u + timedelta(days=7)

    active_mandates = 0
    paid_active_memberships = 0
    pending_cnt = 0
    halted_cnt = 0
    cancel_pending_cnt = 0
    due_7d_cnt = 0
    mrr_base_paise = Decimal("0")

    q_low = (q or "").strip().lower()
    st_low = (status or "").strip().lower()
    t_low = (tier or "").strip().lower()

    items = []
    for r in rows:
        st = str(r[8] or "").lower()
        cyc = str(r[4] or "monthly").lower()
        base_p = int(r[13] or 0)
        cur_end = r[17]
        nxt = r[18]

        if st in ACTIVE_MRR_STATES:
            active_mandates += 1
            if cyc == "annual":
                mrr_base_paise += (Decimal(base_p) / Decimal("12"))
            else:
                mrr_base_paise += Decimal(base_p)
        if st == "pending":
            pending_cnt += 1
        elif st == "halted":
            halted_cnt += 1
        elif st == "cancellation_pending":
            cancel_pending_cnt += 1
        if cur_end:
            try:
                ce = cur_end if isinstance(cur_end, datetime) else datetime.fromisoformat(str(cur_end).replace("Z", "+00:00")).replace(tzinfo=None)
                if ce > now_u:
                    paid_active_memberships += 1
            except Exception:
                pass
        if nxt and st in ACTIVE_MRR_STATES:
            try:
                nd = nxt if isinstance(nxt, datetime) else datetime.fromisoformat(str(nxt).replace("Z", "+00:00")).replace(tzinfo=None)
                if now_u <= nd <= in_7d:
                    due_7d_cnt += 1
            except Exception:
                pass

        if st_low and st_low != "all" and st != st_low:
            continue
        if t_low and t_low != "all" and str(r[3] or "").lower() != t_low:
            continue
        if q_low:
            hay = " ".join([str(r[0] or ""), str(r[2] or ""), str(r[6] or ""), str(r[1] or "")]).lower()
            if q_low not in hay:
                continue

        items.append({
            "subscription_id": r[0],
            "user_id": r[1],
            "email": r[2],
            "tier": r[3],
            "billing_cycle": cyc,
            "plan_version_id": r[5],
            "provider_subscription_id": r[6],
            "environment": r[7],
            "status": st,
            "mandate_status": r[9],
            "payment_method_label": r[10] or "AutoPay",
            "paid_count": int(r[11] or 0),
            "total_count": int(r[12] or 12),
            "base_paise": base_p,
            "gst_paise": int(r[14] or 0),
            "amount_paise": int(r[15] or 0),
            "current_period_start": str(r[16] or "") if r[16] else None,
            "current_period_end": str(cur_end or "") if cur_end else None,
            "next_charge_at": str(nxt or "") if nxt else None,
            "cancel_requested_at": str(r[19] or "") if r[19] else None,
            "cancelled_at": str(r[20] or "") if r[20] else None,
            "cancel_reason": r[21],
            "last_synced_at": str(r[22] or "") if r[22] else None,
            "created_at": str(r[23] or ""),
        })

    mrr_paise_int = int(mrr_base_paise.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    arr_paise_int = mrr_paise_int * 12
    return {
        "metrics": {
            "active_mandates": active_mandates,
            "paid_active_memberships": paid_active_memberships,
            "pending": pending_cnt,
            "due_in_7_days": due_7d_cnt,
            "halted": halted_cnt,
            "cancellation_pending": cancel_pending_cnt,
            "mrr_excl_gst_paise": mrr_paise_int,
            "arr_excl_gst_paise": arr_paise_int,
            "mrr_basis": "Normalized base recurring value (excl. GST) of active/authenticated eligible mandates; annual / 12; halted/cancelled excluded.",
        },
        "items": items,
        "total": len(items),
    }


def get_member_renewal_profile(conn, user: Dict[str, Any]) -> Dict[str, Any]:
    """
    Returns ONLY the authenticated member's own renewal status & preference (REC-089, REC-090).
    Strictly NOT a billing dashboard: exposes no invoice register, export, or admin controls.
    """
    ensure_subscription_schema(conn)
    uid = str(user.get("sub") or user.get("id") or "")
    rcfg = get_recurring_settings(conn)

    us_row = conn.execute(
        "SELECT tier, status, billing_cycle, next_billing_date, payment_method FROM user_subscriptions WHERE user_id = ? LIMIT 1;",
        (uid,),
    ).fetchone()
    sub_row = conn.execute(
        """
        SELECT subscription_id, tier, billing_cycle, status, mandate_status, payment_method_label,
               paid_count, total_count, amount_paise, current_period_end, next_charge_at
        FROM membership_subscriptions
        WHERE user_id = ?
        ORDER BY created_at DESC LIMIT 1;
        """,
        (uid,),
    ).fetchone()

    now_u = _now_utc().replace(tzinfo=None)
    paid_through = None
    membership_active = False
    if us_row and us_row[3]:
        nb = us_row[3] if isinstance(us_row[3], datetime) else datetime.fromisoformat(str(us_row[3]).replace("Z", "+00:00"))
        if nb.tzinfo is not None:
            nb = nb.astimezone(timezone.utc).replace(tzinfo=None)
        paid_through = nb.isoformat()
        membership_active = (str(us_row[1] or "").lower() == "active") and (nb > now_u)

    if sub_row:
        st = str(sub_row[3] or "").lower()
        return {
            "has_autopay": st in ("active", "authenticated", "pending", "cancellation_pending"),
            "subscription_id": sub_row[0],
            "renewal_method": "Automatic" if st in ("active", "authenticated", "pending", "cancellation_pending") else "Manual",
            "tier": sub_row[1],
            "billing_cycle": sub_row[2],
            "subscription_status": st,
            "mandate_status": sub_row[4],
            "payment_method_label": sub_row[5] or "AutoPay (Card / UPI / eMandate)",
            "paid_count": int(sub_row[6] or 0),
            "total_count": int(sub_row[7] or 12),
            "recurring_amount_paise": int(sub_row[8] or 0),
            "paid_through": str(sub_row[9] or paid_through or "") or None,
            "next_debit_at": str(sub_row[10] or "") if sub_row[10] else None,
            "membership_active": membership_active,
            "can_cancel_autopay": st in ("active", "authenticated", "pending"),
            "can_enable_autopay": bool(rcfg.get("domestic_autopay_enabled")) and st in ("cancelled", "completed", "halted"),
            "support_email": "archives@fivemetalmasonry.com",
        }

    return {
        "has_autopay": False,
        "subscription_id": None,
        "renewal_method": "Manual",
        "tier": us_row[0] if us_row else "free",
        "billing_cycle": us_row[2] if us_row else None,
        "subscription_status": "none",
        "mandate_status": "none",
        "payment_method_label": None,
        "paid_count": 0,
        "total_count": 0,
        "recurring_amount_paise": 0,
        "paid_through": paid_through,
        "next_debit_at": None,
        "membership_active": membership_active,
        "can_cancel_autopay": False,
        "can_enable_autopay": bool(rcfg.get("domestic_autopay_enabled")),
        "support_email": "archives@fivemetalmasonry.com",
    }
