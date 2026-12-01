"""
Five Metal Masonry — Indian Iconography Archives
Admin-Only Billing, Invoicing & Financial Management Engine (Version 1.0)

Features:
- Admin-editable, effective-dated Billing & Tax Settings (Supplier GSTIN, SAC Code, GST %,
  Registered State/Code, Invoice/Credit-Note Numbering, Branding, Export LUT & CA Approval)
  with zero code or database intervention required.
- Integer-paise / Decimal tax calculation (zero binary floating-point drift).
- IST Financial Year (April 1 – March 31) atomic invoice & credit-note sequencing (ARC/2627/000001,
  ACN/2627/000001), max 16 chars, non-mutating preview, capacity exhaustion protection.
- Immutable snapshot-based A4 vector PDF generation with SHA-256 checksum & long-address wrapping.
- Full & partial refunds with balance reservation, credit notes & financial-only commercial adjustments.
- Settlements & manual bank credit reconciliation (actual fee & fee-tax separation, no double subtraction).
- Formula-injection-safe CSV & Monthly Accounts Export ZIP with manifest & missing-PDF reporting.
- Durable webhook event journal, exception queue, email delivery log, and full audit log.
"""

from __future__ import annotations

import base64
import csv
import hashlib
import io
import json
import re
import uuid
import zipfile
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional, Tuple

IST = timezone(timedelta(hours=5, minutes=30))
GSTIN_RE = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")
PREFIX_RE = re.compile(r"^[A-Za-z0-9/-]+$")
SAC_RE = re.compile(r"^[0-9]{4,8}$")

INDIAN_STATE_CODES: Dict[str, str] = {
    "jammu and kashmir": "01", "himachal pradesh": "02", "punjab": "03", "chandigarh": "04",
    "uttarakhand": "05", "haryana": "06", "delhi": "07", "rajasthan": "08",
    "uttar pradesh": "09", "bihar": "10", "sikkim": "11", "arunachal pradesh": "12",
    "nagaland": "13", "manipur": "14", "mizoram": "15", "tripura": "16",
    "meghalaya": "17", "assam": "18", "west bengal": "19", "jharkhand": "20",
    "odisha": "21", "chhattisgarh": "22", "madhya pradesh": "23", "gujarat": "24",
    "dadra and nagar haveli and daman and diu": "26", "maharashtra": "27",
    "andhra pradesh": "37", "karnataka": "29", "goa": "30", "lakshadweep": "31",
    "kerala": "32", "tamil nadu": "33", "tamilnadu": "33", "puducherry": "34",
    "andaman and nicobar islands": "35", "telangana": "36", "ladakh": "38",
}

DEFAULT_BILLING_SETTINGS: Dict[str, Any] = {
    "legal_name": "Five Metal Masonry",
    "trade_name": "Indian Iconography Archives",
    "registered_address": "19, 6th Main Road, Dhandeeswaram, Velachery, Chennai, Tamil Nadu - 600042, India",
    "supplier_gstin": "33ADGPV3799Q1ZG",
    "registered_state": "Tamil Nadu",
    "registered_state_code": "33",
    "sac_code": "998439",
    "gst_rate_pct": 18.0,
    "effective_from": "2026-04-01",
    "currency": "INR",
    "international_zero_rated_approved": False,
    "export_endorsement_text": "SUPPLY MEANT FOR EXPORT UNDER LETTER OF UNDERTAKING WITHOUT PAYMENT OF INTEGRATED TAX",
    "ca_approval_confirmed": False,
    "e_invoice_irn_required": False,
    "invoice_prefix": "ARC",
    "credit_note_prefix": "ACN",
    "separator": "/",
    "seq_padding": 6,
    "starting_number": 1,
    "email_sender": "archives@fivemetalmasonry.com",
    "email_subject_prefix": "Five Metal Masonry Archives",
    "branding_footer": "Thank you for supporting the documentation, preservation and accessibility of traditional Indian iconography.",
    "approved_signatory": "Authorised Signatory — Five Metal Masonry",
    "refund_policy_note": "Full refunds revoke paid entitlement; partial refunds do not automatically revoke active access unless explicitly selected.",
    "default_export_format": "csv",
}


def now_ist() -> datetime:
    return datetime.now(IST)


def get_ist_fy_code(dt_utc: Optional[datetime] = None) -> str:
    """Derives Indian Financial Year code (e.g., '2627' for Apr 2026 – Mar 2027) from IST legal issue date."""
    if dt_utc is None:
        dt_ist = now_ist()
    else:
        if dt_utc.tzinfo is None:
            dt_utc = dt_utc.replace(tzinfo=timezone.utc)
        dt_ist = dt_utc.astimezone(IST)
    y = dt_ist.year
    if dt_ist.month >= 4:
        return f"{y % 100:02d}{(y + 1) % 100:02d}"
    return f"{(y - 1) % 100:02d}{y % 100:02d}"


def get_fy_date_bounds(fy_code: str) -> Tuple[str, str]:
    """Returns inclusive ISO date bounds (YYYY-04-01, YYYY+1-03-31) for a 4-digit FY code like '2627'."""
    if not re.match(r"^\d{4}$", fy_code or ""):
        fy_code = get_ist_fy_code()
    start_yy = 2000 + int(fy_code[:2])
    end_yy = 2000 + int(fy_code[2:])
    return f"{start_yy}-04-01", f"{end_yy}-03-31"


def _csv_safe(val: Any) -> str:
    """Prevents CSV/Excel spreadsheet formula injection (=, +, -, @, tab, CR)."""
    if val is None:
        return ""
    s = str(val)
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + s
    return s


def _paise_to_inr(paise: int) -> float:
    return float((Decimal(int(paise or 0)) / Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


_BILLING_SCHEMA_READY = False


def ensure_billing_schema(conn) -> None:
    """Idempotently creates all Admin Billing, Invoicing & Financial Management tables (once per process)."""
    global _BILLING_SCHEMA_READY
    if _BILLING_SCHEMA_READY:
        return
    ddls = [
        """
        CREATE TABLE IF NOT EXISTS billing_settings_versions (
            version_id VARCHAR PRIMARY KEY,
            effective_from VARCHAR NOT NULL,
            settings_json TEXT NOT NULL,
            updated_by VARCHAR,
            reason TEXT,
            correlation_id VARCHAR,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS billing_sequences (
            seq_key VARCHAR PRIMARY KEY,
            supplier_gstin VARCHAR NOT NULL,
            financial_year VARCHAR NOT NULL,
            doc_type VARCHAR NOT NULL,
            prefix VARCHAR NOT NULL,
            separator VARCHAR NOT NULL,
            padding INTEGER NOT NULL,
            last_number INTEGER NOT NULL DEFAULT 0,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS billing_documents (
            doc_id VARCHAR PRIMARY KEY,
            doc_type VARCHAR NOT NULL,
            doc_number VARCHAR UNIQUE NOT NULL,
            order_id VARCHAR NOT NULL,
            linked_invoice_number VARCHAR,
            financial_year VARCHAR NOT NULL,
            issue_date_ist VARCHAR NOT NULL,
            template_version VARCHAR NOT NULL DEFAULT 'v1.0',
            snapshot_json TEXT NOT NULL,
            pdf_sha256 VARCHAR,
            pdf_b64 TEXT,
            pdf_state VARCHAR NOT NULL DEFAULT 'ready',
            email_state VARCHAR NOT NULL DEFAULT 'pending',
            last_emailed_to VARCHAR,
            last_emailed_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS billing_refunds (
            refund_id VARCHAR PRIMARY KEY,
            order_id VARCHAR NOT NULL,
            payment_id VARCHAR,
            invoice_number VARCHAR,
            provider_refund_id VARCHAR,
            amount_paise INTEGER NOT NULL,
            base_adj_paise INTEGER NOT NULL DEFAULT 0,
            cgst_adj_paise INTEGER NOT NULL DEFAULT 0,
            sgst_adj_paise INTEGER NOT NULL DEFAULT 0,
            igst_adj_paise INTEGER NOT NULL DEFAULT 0,
            refund_kind VARCHAR NOT NULL DEFAULT 'gst_credit_note',
            credit_note_number VARCHAR,
            status VARCHAR NOT NULL DEFAULT 'pending',
            reason TEXT,
            revoke_access BOOLEAN DEFAULT FALSE,
            actor VARCHAR,
            correlation_id VARCHAR,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS billing_settlements (
            settlement_id VARCHAR PRIMARY KEY,
            provider_settlement_id VARCHAR,
            utr VARCHAR,
            currency VARCHAR NOT NULL DEFAULT 'INR',
            settlement_date VARCHAR,
            gross_paise INTEGER NOT NULL DEFAULT 0,
            fee_paise INTEGER NOT NULL DEFAULT 0,
            fee_tax_paise INTEGER NOT NULL DEFAULT 0,
            adjustment_paise INTEGER NOT NULL DEFAULT 0,
            net_paise INTEGER NOT NULL DEFAULT 0,
            status VARCHAR NOT NULL DEFAULT 'awaiting_settlement',
            bank_credit_date VARCHAR,
            bank_credit_paise INTEGER,
            bank_reference VARCHAR,
            reconciled_by VARCHAR,
            reconciled_at TIMESTAMP,
            reconciliation_note TEXT,
            source_module VARCHAR NOT NULL DEFAULT 'archives',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS billing_settlement_items (
            item_id VARCHAR PRIMARY KEY,
            settlement_id VARCHAR NOT NULL,
            order_id VARCHAR NOT NULL,
            payment_id VARCHAR,
            gross_paise INTEGER NOT NULL DEFAULT 0,
            fee_paise INTEGER NOT NULL DEFAULT 0,
            fee_tax_paise INTEGER NOT NULL DEFAULT 0,
            net_paise INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS billing_webhook_events (
            event_id VARCHAR PRIMARY KEY,
            event_type VARCHAR NOT NULL,
            order_id VARCHAR,
            payment_id VARCHAR,
            environment VARCHAR NOT NULL DEFAULT 'live',
            status VARCHAR NOT NULL DEFAULT 'received',
            payload_json TEXT,
            error_message TEXT,
            attempts INTEGER NOT NULL DEFAULT 1,
            correlation_id VARCHAR,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            processed_at TIMESTAMP
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS billing_exceptions (
            exception_id VARCHAR PRIMARY KEY,
            exception_type VARCHAR NOT NULL,
            severity VARCHAR NOT NULL DEFAULT 'high',
            order_id VARCHAR,
            doc_number VARCHAR,
            cause TEXT NOT NULL,
            status VARCHAR NOT NULL DEFAULT 'open',
            resolved_by VARCHAR,
            resolved_at TIMESTAMP,
            resolution_reason TEXT,
            resolution_evidence TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS billing_email_logs (
            log_id VARCHAR PRIMARY KEY,
            order_id VARCHAR,
            doc_number VARCHAR,
            email_type VARCHAR NOT NULL,
            recipient_email VARCHAR NOT NULL,
            status VARCHAR NOT NULL DEFAULT 'sent',
            error_message TEXT,
            actor VARCHAR,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS billing_audit_log (
            audit_id VARCHAR PRIMARY KEY,
            correlation_id VARCHAR NOT NULL,
            actor VARCHAR NOT NULL,
            action VARCHAR NOT NULL,
            entity_type VARCHAR NOT NULL,
            entity_id VARCHAR,
            reason TEXT,
            before_json TEXT,
            after_json TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS billing_payment_attempts (
            attempt_id VARCHAR PRIMARY KEY,
            order_id VARCHAR NOT NULL,
            provider_payment_id VARCHAR,
            status VARCHAR NOT NULL,
            method VARCHAR,
            amount_paise INTEGER NOT NULL DEFAULT 0,
            failure_reason TEXT,
            environment VARCHAR NOT NULL DEFAULT 'live',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS billing_export_jobs (
            export_id VARCHAR PRIMARY KEY,
            actor VARCHAR NOT NULL,
            period_label VARCHAR,
            components_json TEXT,
            status VARCHAR NOT NULL DEFAULT 'ready',
            expires_at TIMESTAMP NOT NULL,
            zip_b64 TEXT,
            manifest_json TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
    ]
    for ddl in ddls:
        conn.execute(ddl)

    # Seed initial versioned settings row if empty
    cnt = conn.execute("SELECT COUNT(*) FROM billing_settings_versions;").fetchone()[0]
    if not cnt:
        conn.execute(
            """
            INSERT INTO billing_settings_versions (
                version_id, effective_from, settings_json, updated_by, reason, correlation_id
            ) VALUES (?, ?, ?, 'system', 'Initial default billing & GST configuration', ?);
            """,
            (
                "bset_v0001",
                DEFAULT_BILLING_SETTINGS["effective_from"],
                json.dumps(DEFAULT_BILLING_SETTINGS, ensure_ascii=False),
                f"corr_{uuid.uuid4().hex[:12]}",
            ),
        )
    conn.commit()
    _BILLING_SCHEMA_READY = True


def record_billing_audit(
    conn,
    actor: str,
    action: str,
    entity_type: str,
    entity_id: Optional[str],
    reason: Optional[str] = None,
    before_obj: Any = None,
    after_obj: Any = None,
    correlation_id: Optional[str] = None,
) -> str:
    corr = correlation_id or f"corr_{uuid.uuid4().hex[:12]}"
    conn.execute(
        """
        INSERT INTO billing_audit_log (
            audit_id, correlation_id, actor, action, entity_type, entity_id, reason, before_json, after_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            f"baud_{uuid.uuid4().hex[:12]}",
            corr,
            actor or "system",
            action,
            entity_type,
            entity_id,
            reason,
            json.dumps(before_obj, ensure_ascii=False) if before_obj is not None else None,
            json.dumps(after_obj, ensure_ascii=False) if after_obj is not None else None,
        ),
    )
    return corr


def record_billing_exception(
    conn,
    exception_type: str,
    cause: str,
    order_id: Optional[str] = None,
    doc_number: Optional[str] = None,
    severity: str = "high",
) -> str:
    eid = f"bexc_{uuid.uuid4().hex[:12]}"
    conn.execute(
        """
        INSERT INTO billing_exceptions (
            exception_id, exception_type, severity, order_id, doc_number, cause, status
        ) VALUES (?, ?, ?, ?, ?, ?, 'open');
        """,
        (eid, exception_type, severity, order_id, doc_number, cause),
    )
    return eid


def get_active_billing_settings(conn, as_of_date_ist: Optional[str] = None) -> Dict[str, Any]:
    """
    Returns the active effective-dated Admin Billing Settings (including editable GSTIN, SAC & GST %).
    """
    ensure_billing_schema(conn)
    target_date = as_of_date_ist or now_ist().strftime("%Y-%m-%d")
    row = conn.execute(
        """
        SELECT version_id, effective_from, settings_json, updated_by, created_at
        FROM billing_settings_versions
        WHERE effective_from <= ?
        ORDER BY effective_from DESC, created_at DESC
        LIMIT 1;
        """,
        (target_date,),
    ).fetchone()
    if not row:
        row = conn.execute(
            "SELECT version_id, effective_from, settings_json, updated_by, created_at FROM billing_settings_versions ORDER BY created_at DESC LIMIT 1;"
        ).fetchone()
    merged = dict(DEFAULT_BILLING_SETTINGS)
    if row:
        try:
            merged.update(json.loads(row[2]) or {})
        except Exception:
            pass
        merged["version_id"] = row[0]
        merged["effective_from"] = row[1]
        merged["updated_by"] = row[3]
        merged["updated_at"] = str(row[4]) if row[4] else None
    else:
        merged["version_id"] = "bset_default"
    return merged


def format_sequence_number(prefix: str, sep: str, fy_code: str, seq_num: int, padding: int) -> str:
    return f"{prefix}{sep}{fy_code}{sep}{str(seq_num).zfill(padding)}"


def validate_numbering_config(
    conn,
    prefix: str,
    sep: str,
    padding: int,
    starting_number: int,
    doc_type: str = "invoice",
    supplier_gstin: str = "",
    fy_code: Optional[str] = None,
) -> Dict[str, Any]:
    """Validates GST numbering format (max 16 chars, allowed charset, no reset below issued, no collision)."""
    p = (prefix or "").strip()
    s = (sep or "/").strip()
    if not p or not PREFIX_RE.match(p):
        raise ValueError("Prefix must contain only letters, digits, hyphen (-), or slash (/); no spaces or symbols.")
    if s not in ("/", "-", ""):
        raise ValueError("Separator must be '/', '-', or empty.")
    pad = int(padding or 6)
    if pad < 3 or pad > 8:
        raise ValueError("Sequence padding must be between 3 and 8 digits.")
    start_n = int(starting_number or 1)
    if start_n < 1:
        raise ValueError("Starting number must be a positive integer (>= 1).")

    fy = fy_code or get_ist_fy_code()
    sample = format_sequence_number(p, s, fy, start_n, pad)
    if len(sample) > 16:
        raise ValueError(f"Formatted document number '{sample}' is {len(sample)} characters (maximum allowed is 16).")
    if not PREFIX_RE.match(sample):
        raise ValueError(f"Formatted document number '{sample}' contains disallowed characters.")

    # Prevent resetting active sequence below already issued counter
    gstin_key = (supplier_gstin or "UNREGISTERED").strip().upper()
    seq_key = f"{gstin_key}|{fy}|{doc_type}"
    cur_row = conn.execute("SELECT last_number FROM billing_sequences WHERE seq_key = ? LIMIT 1;", (seq_key,)).fetchone()
    last_issued = int(cur_row[0]) if cur_row else 0
    if last_issued > 0 and start_n <= last_issued:
        raise ValueError(
            f"Active {doc_type} sequence for FY {fy} has already issued #{last_issued}; cannot reset starting number to {start_n}."
        )

    # Check collision against existing issued documents
    next_n = max(last_issued + 1, start_n)
    next_str = format_sequence_number(p, s, fy, next_n, pad)
    coll = conn.execute("SELECT doc_number FROM billing_documents WHERE doc_number = ? LIMIT 1;", (next_str,)).fetchone()
    if coll:
        raise ValueError(f"Numbering collision detected: '{next_str}' already exists in issued documents.")

    return {
        "valid": True,
        "financial_year": fy,
        "last_issued": last_issued,
        "current_number": format_sequence_number(p, s, fy, last_issued, pad) if last_issued > 0 else None,
        "next_number": next_str,
        "length": len(next_str),
        "max_capacity": (10 ** pad) - 1,
    }


def save_billing_settings(
    conn,
    updates: Dict[str, Any],
    actor: str,
    reason: str = "Admin settings update",
) -> Dict[str, Any]:
    """
    Server-validates and saves Admin-editable Billing & Tax Settings (including GSTIN, SAC & GST %).
    Creates a new effective-dated version row and logs full before/after audit trail.
    """
    ensure_billing_schema(conn)
    before = get_active_billing_settings(conn)
    merged = {k: before.get(k, v) for k, v in DEFAULT_BILLING_SETTINGS.items()}
    for k, v in (updates or {}).items():
        if k in DEFAULT_BILLING_SETTINGS and v is not None:
            merged[k] = v

    # Validate Supplier GSTIN (optional until registered, strict 15-char format when supplied)
    gstin = str(merged.get("supplier_gstin") or "").strip().upper()
    if gstin and not GSTIN_RE.match(gstin):
        raise ValueError("Invalid Supplier GSTIN format. Must be a valid 15-character GSTIN (e.g. 33ADGPV3799Q1ZG) or blank.")
    merged["supplier_gstin"] = gstin

    # Validate Registered State Code vs Supplier GSTIN prefix
    reg_state = str(merged.get("registered_state") or "Tamil Nadu").strip()
    reg_code = str(merged.get("registered_state_code") or INDIAN_STATE_CODES.get(reg_state.lower(), "33")).strip().zfill(2)
    if gstin and gstin[:2] != reg_code:
        raise ValueError(f"Supplier GSTIN state prefix ({gstin[:2]}) conflicts with Registered State Code ({reg_code} for {reg_state}).")
    merged["registered_state"] = reg_state
    merged["registered_state_code"] = reg_code

    # Validate SAC Code (Admin-editable!)
    sac = str(merged.get("sac_code") or "").strip()
    if not SAC_RE.match(sac):
        raise ValueError("Invalid SAC code. Must be 4 to 8 numeric digits (e.g. 998439).")
    merged["sac_code"] = sac

    # Validate GST Percentage (Admin-editable!)
    try:
        gst_pct = float(merged.get("gst_rate_pct"))
    except Exception:
        raise ValueError("GST percentage must be a valid number.")
    if gst_pct < 0.0 or gst_pct > 28.0:
        raise ValueError("GST percentage must be between 0% and 28%.")
    merged["gst_rate_pct"] = round(gst_pct, 2)

    # Validate effective_from date
    eff = str(merged.get("effective_from") or now_ist().strftime("%Y-%m-%d")).strip()
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", eff):
        raise ValueError("Effective date must be in YYYY-MM-DD format.")
    merged["effective_from"] = eff

    # Validate Invoice & Credit Note numbering (only check start_number reset if actually changing numbering/start)
    inv_pref = str(merged.get("invoice_prefix") or "ARC").strip()
    cn_pref = str(merged.get("credit_note_prefix") or "ACN").strip()
    sep = str(merged.get("separator") if merged.get("separator") is not None else "/").strip()
    pad = int(merged.get("seq_padding") or 6)
    start_n = int(merged.get("starting_number") or 1)
    if inv_pref.upper() == cn_pref.upper():
        raise ValueError("Invoice prefix and Credit Note prefix must be distinct.")

    fy = get_ist_fy_code()
    # Validate format always; check starting_number reset only if starting_number was explicitly changed or lower than issued
    gstin_key = (gstin or "UNREGISTERED").upper()
    cur_inv_row = conn.execute(
        "SELECT last_number FROM billing_sequences WHERE seq_key = ? LIMIT 1;",
        (f"{gstin_key}|{fy}|invoice",),
    ).fetchone()
    last_inv = int(cur_inv_row[0]) if cur_inv_row else 0
    explicit_start = "starting_number" in (updates or {}) and int(updates["starting_number"]) != int(before.get("starting_number", 1))
    effective_start_check = start_n if explicit_start else max(start_n, last_inv + 1)
    # If not explicitly resetting starting_number, advance check past any existing doc number for this prefix+FY
    if not explicit_start:
        cand = format_sequence_number(inv_pref, sep, fy, effective_start_check, pad)
        while conn.execute("SELECT 1 FROM billing_documents WHERE doc_number = ? LIMIT 1;", (cand,)).fetchone():
            effective_start_check += 1
            cand = format_sequence_number(inv_pref, sep, fy, effective_start_check, pad)

    validate_numbering_config(conn, inv_pref, sep, pad, effective_start_check, "invoice", gstin, fy)
    validate_numbering_config(conn, cn_pref, sep, pad, max(1, start_n if explicit_start else 1), "credit_note", gstin, fy)

    merged["invoice_prefix"] = inv_pref
    merged["credit_note_prefix"] = cn_pref
    merged["separator"] = sep
    merged["seq_padding"] = pad
    merged["starting_number"] = start_n

    ver_id = f"bset_{uuid.uuid4().hex[:10]}"
    corr_id = record_billing_audit(
        conn,
        actor=actor,
        action="update_billing_settings",
        entity_type="billing_settings",
        entity_id=ver_id,
        reason=reason or "Admin Hub billing settings update",
        before_obj={k: before.get(k) for k in DEFAULT_BILLING_SETTINGS},
        after_obj=merged,
    )
    conn.execute(
        """
        INSERT INTO billing_settings_versions (
            version_id, effective_from, settings_json, updated_by, reason, correlation_id
        ) VALUES (?, ?, ?, ?, ?, ?);
        """,
        (ver_id, eff, json.dumps(merged, ensure_ascii=False), actor, reason, corr_id),
    )
    conn.commit()
    merged["version_id"] = ver_id
    merged["correlation_id"] = corr_id
    return merged


def preview_next_number(
    conn,
    doc_type: str = "invoice",
    custom_cfg: Optional[Dict[str, Any]] = None,
    issue_dt_utc: Optional[datetime] = None,
) -> Dict[str, Any]:
    """Non-mutating preview of current and next invoice or credit-note number."""
    ensure_billing_schema(conn)
    cfg = dict(get_active_billing_settings(conn))
    if custom_cfg:
        cfg.update({k: v for k, v in custom_cfg.items() if v is not None})
    prefix = cfg["credit_note_prefix"] if doc_type == "credit_note" else cfg["invoice_prefix"]
    sep = cfg.get("separator", "/")
    pad = int(cfg.get("seq_padding") or 6)
    start_n = int(cfg.get("starting_number") or 1)
    gstin = (cfg.get("supplier_gstin") or "UNREGISTERED").upper()
    fy = get_ist_fy_code(issue_dt_utc)

    cur_row = conn.execute(
        "SELECT last_number FROM billing_sequences WHERE seq_key = ? LIMIT 1;",
        (f"{gstin}|{fy}|{doc_type}",),
    ).fetchone()
    last_issued = int(cur_row[0]) if cur_row else 0
    next_n = max(last_issued + 1, start_n)
    max_cap = (10 ** pad) - 1
    if next_n > max_cap:
        raise ValueError(f"Sequence capacity exhausted ({next_n} > {max_cap}).")
    next_str = format_sequence_number(prefix, sep, fy, next_n, pad)
    if len(next_str) > 16:
        raise ValueError(f"Formatted number '{next_str}' exceeds 16 characters.")
    return {
        "doc_type": doc_type,
        "financial_year": fy,
        "last_issued": last_issued,
        "current_number": format_sequence_number(prefix, sep, fy, last_issued, pad) if last_issued > 0 else None,
        "next_number": next_str,
        "length": len(next_str),
        "max_capacity": max_cap,
    }


def allocate_document_number(
    conn,
    doc_type: str = "invoice",
    issue_dt_utc: Optional[datetime] = None,
) -> Tuple[str, str, str]:
    """
    Atomically allocates the next unique invoice or credit-note number for the IST Financial Year.
    Never recycles numbers; fails safely with an exception on capacity exhaustion rather than truncating.
    Returns (doc_number, fy_code, issue_date_ist_str).
    """
    ensure_billing_schema(conn)
    dt_ist = (issue_dt_utc.replace(tzinfo=timezone.utc).astimezone(IST) if (issue_dt_utc and issue_dt_utc.tzinfo is None)
              else (issue_dt_utc.astimezone(IST) if issue_dt_utc else now_ist()))
    issue_date_ist = dt_ist.strftime("%Y-%m-%d")
    fy = get_ist_fy_code(dt_ist)
    cfg = get_active_billing_settings(conn, as_of_date_ist=issue_date_ist)

    prefix = cfg["credit_note_prefix"] if doc_type == "credit_note" else cfg["invoice_prefix"]
    sep = cfg.get("separator", "/")
    pad = int(cfg.get("seq_padding") or 6)
    start_n = int(cfg.get("starting_number") or 1)
    gstin = (cfg.get("supplier_gstin") or "UNREGISTERED").upper()
    seq_key = f"{gstin}|{fy}|{doc_type}"

    # Atomic upsert + increment
    row = conn.execute("SELECT last_number FROM billing_sequences WHERE seq_key = ? LIMIT 1;", (seq_key,)).fetchone()
    if row:
        next_n = max(int(row[0]) + 1, start_n)
    else:
        next_n = max(1, start_n)

    max_cap = (10 ** pad) - 1
    if next_n > max_cap:
        record_billing_exception(
            conn,
            "sequence_exhausted",
            f"{doc_type} sequence for FY {fy} exceeded configured capacity ({max_cap}).",
            severity="critical",
        )
        conn.commit()
        raise ValueError(f"Sequence capacity exhausted for {doc_type} FY {fy} (max {max_cap}); refusing to truncate.")

    doc_num = format_sequence_number(prefix, sep, fy, next_n, pad)
    if len(doc_num) > 16:
        raise ValueError(f"Allocated number '{doc_num}' exceeds 16 characters.")

    if row:
        conn.execute(
            "UPDATE billing_sequences SET last_number = ?, prefix = ?, separator = ?, padding = ?, updated_at = CURRENT_TIMESTAMP WHERE seq_key = ?;",
            (next_n, prefix, sep, pad, seq_key),
        )
    else:
        conn.execute(
            """
            INSERT INTO billing_sequences (
                seq_key, supplier_gstin, financial_year, doc_type, prefix, separator, padding, last_number
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (seq_key, gstin, fy, doc_type, prefix, sep, pad, next_n),
        )
    return doc_num, fy, issue_date_ist


def compute_billing_tax(
    base_paise: int,
    billing_country: str,
    billing_state: str,
    customer_gstin: Optional[str],
    settings: Dict[str, Any],
    export_evidence_verified: bool = True,
) -> Dict[str, Any]:
    """
    Pure integer-paise / Decimal tax engine driven by Admin-editable GST %, SAC & Registered State.
    Validates customer GSTIN vs billing state (BIL-028) and international export evidence (BIL-027).
    """
    b_paise = int(base_paise)
    c_iso = (billing_country or "IN").strip().upper()
    is_india = c_iso in ("IN", "INDIA")
    gst_rate = Decimal(str(settings.get("gst_rate_pct", 18.0)))
    sac_code = str(settings.get("sac_code") or "998439")
    reg_state = str(settings.get("registered_state") or "Tamil Nadu").strip().lower()
    reg_code = str(settings.get("registered_state_code") or "33").strip().zfill(2)

    flags: List[str] = []
    gstin_clean = (customer_gstin or "").strip().upper() or None
    state_norm = (billing_state or "").strip().lower()
    bill_state_code = INDIAN_STATE_CODES.get(state_norm, "")

    if is_india and gstin_clean:
        if not GSTIN_RE.match(gstin_clean):
            flags.append("invalid_gstin_format")
        elif bill_state_code and gstin_clean[:2] != bill_state_code:
            flags.append(f"gstin_state_conflict: GSTIN prefix {gstin_clean[:2]} != {billing_state} ({bill_state_code})")

    if is_india:
        gst_dec = (Decimal(b_paise) * gst_rate / Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        gst_paise = int(gst_dec)
        is_intra = (state_norm == reg_state) or (bill_state_code and bill_state_code == reg_code)
        if is_intra:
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
        total_paise = b_paise + gst_paise
        return {
            "pricing_region": "IN",
            "sac_code": sac_code,
            "gst_rate_pct": float(gst_rate),
            "tax_type": tax_type,
            "tax_treatment": tax_treatment,
            "base_paise": b_paise,
            "gst_paise": gst_paise,
            "cgst_paise": cgst_paise,
            "sgst_paise": sgst_paise,
            "igst_paise": igst_paise,
            "total_paise": total_paise,
            "place_of_supply": f"{billing_state} ({bill_state_code})" if bill_state_code else billing_state,
            "flags": flags,
            "requires_tax_review": bool(flags),
            "settings_version_id": settings.get("version_id"),
        }

    # International supply
    intl_approved = bool(settings.get("international_zero_rated_approved", False))
    if not intl_approved or not export_evidence_verified:
        flags.append("export_evidence_or_ca_approval_pending")
    return {
        "pricing_region": "INTL",
        "sac_code": sac_code,
        "gst_rate_pct": 0.0,
        "tax_type": "EXPORT_ZERO_RATED" if (intl_approved and export_evidence_verified) else "EXPORT_PENDING_REVIEW",
        "tax_treatment": "EXPORT_ZERO_RATED" if (intl_approved and export_evidence_verified) else "TAX_REVIEW_REQUIRED",
        "base_paise": b_paise,
        "gst_paise": 0,
        "cgst_paise": 0,
        "sgst_paise": 0,
        "igst_paise": 0,
        "total_paise": b_paise,
        "place_of_supply": f"{billing_state}, {c_iso}".strip(", "),
        "export_endorsement": settings.get("export_endorsement_text") if (intl_approved and export_evidence_verified) else None,
        "flags": flags,
        "requires_tax_review": bool(flags),
        "settings_version_id": settings.get("version_id"),
    }


def _wrap_text(s: str, max_chars: int = 48) -> List[str]:
    words = str(s or "").split()
    if not words:
        return []
    lines: List[str] = []
    cur = words[0]
    for w in words[1:]:
        if len(cur) + 1 + len(w) <= max_chars:
            cur += " " + w
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def render_invoice_or_credit_note_pdf(snapshot: Dict[str, Any], doc_type: str = "invoice") -> bytes:
    """
    Renders a branded, zero-dependency A4 vector PDF (PDF 1.4) strictly from an immutable snapshot.
    Handles long legal addresses cleanly via word-wrapping without clipping (BIL-031).
    """
    def _pdf_esc(s: str) -> str:
        clean = "".join(ch if 32 <= ord(ch) <= 126 else " " for ch in str(s or ""))
        return clean.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    is_cn = doc_type == "credit_note"
    doc_num = str(snapshot.get("doc_number") or snapshot.get("invoice_number") or "ARC/2627/000001")
    issue_date = str(snapshot.get("issue_date_ist") or snapshot.get("invoice_date") or "")
    order_id = str(snapshot.get("order_id") or "")
    payment_id = str(snapshot.get("payment_id") or "")
    linked_inv = str(snapshot.get("linked_invoice_number") or "")
    supplier_name = str(snapshot.get("supplier_legal_name") or "Five Metal Masonry")
    supplier_addr = str(snapshot.get("supplier_address") or "")
    supplier_gstin = str(snapshot.get("supplier_gstin") or "Pending Registration")
    supplier_state = str(snapshot.get("supplier_state") or "Tamil Nadu (33)")
    cust_name = str(snapshot.get("billing_name") or "Archive Member")
    cust_email = str(snapshot.get("email") or "")
    cust_addr = str(snapshot.get("billing_address_full") or snapshot.get("billing_address") or "")
    cust_gstin = str(snapshot.get("customer_gstin") or "").strip()
    pos = str(snapshot.get("place_of_supply") or "")
    sac = str(snapshot.get("sac_code") or "998439")
    gst_rate = float(snapshot.get("gst_rate_pct", 18.0))
    tax_type = str(snapshot.get("tax_type") or "CGST+SGST")
    desc = str(snapshot.get("description") or "Scholar Membership — Online Archival Access")
    period = str(snapshot.get("service_period") or "")
    base_inr = _paise_to_inr(int(snapshot.get("base_paise") or 0))
    cgst_inr = _paise_to_inr(int(snapshot.get("cgst_paise") or 0))
    sgst_inr = _paise_to_inr(int(snapshot.get("sgst_paise") or 0))
    igst_inr = _paise_to_inr(int(snapshot.get("igst_paise") or 0))
    total_inr = _paise_to_inr(int(snapshot.get("total_paise") or 0))
    footer_msg = str(snapshot.get("branding_footer") or DEFAULT_BILLING_SETTINGS["branding_footer"])
    signatory = str(snapshot.get("approved_signatory") or DEFAULT_BILLING_SETTINGS["approved_signatory"])
    export_end = str(snapshot.get("export_endorsement") or "").strip()
    reason_txt = str(snapshot.get("reason") or "").strip()
    is_export = tax_type == "EXPORT_ZERO_RATED"

    ops: List[str] = []
    GOLD = (0.54, 0.43, 0.18)
    INK = (0.13, 0.11, 0.08)
    MUTED = (0.42, 0.37, 0.31)
    LINE = (0.85, 0.79, 0.64)
    BOX = (0.98, 0.96, 0.92)
    WHITE = (1.0, 1.0, 1.0)

    def txt(x: float, y: float, s: str, size: float = 9.5, bold: bool = False, rgb=INK):
        font = "/F2" if bold else "/F1"
        ops.append(f"{rgb[0]:.3f} {rgb[1]:.3f} {rgb[2]:.3f} rg BT {font} {size:.1f} Tf {x:.1f} {y:.1f} Td ({_pdf_esc(s)}) Tj ET")

    def rect(x: float, y: float, rw: float, rh: float, fill_rgb=None, stroke_rgb=None, lw: float = 0.8):
        parts = []
        if fill_rgb:
            parts.append(f"{fill_rgb[0]:.3f} {fill_rgb[1]:.3f} {fill_rgb[2]:.3f} rg")
        if stroke_rgb:
            parts.append(f"{stroke_rgb[0]:.3f} {stroke_rgb[1]:.3f} {stroke_rgb[2]:.3f} RG {lw:.2f} w")
        mode = "B" if (fill_rgb and stroke_rgb) else ("f" if fill_rgb else "S")
        parts.append(f"{x:.1f} {y:.1f} {rw:.1f} {rh:.1f} re {mode}")
        ops.append(" ".join(parts))

    def hline(x1: float, x2: float, y: float, rgb=LINE, lw: float = 0.8):
        ops.append(f"{rgb[0]:.3f} {rgb[1]:.3f} {rgb[2]:.3f} RG {lw:.2f} w {x1:.1f} {y:.1f} m {x2:.1f} {y:.1f} l S")

    # Top Header (stacked supplier title on left, crisp heading on right — zero overlap)
    txt(48, 796, supplier_name.upper(), 12.5, bold=True, rgb=GOLD)
    txt(48, 782, "Indian Iconography Archives", 9.0, bold=True, rgb=MUTED)
    heading = "GST CREDIT NOTE" if is_cn else ("EXPORT INVOICE (LUT)" if is_export else "GST TAX INVOICE")
    head_x = 408 if heading == "GST TAX INVOICE" else (404 if heading == "GST CREDIT NOTE" else 386)
    txt(head_x, 793, heading, 14.0, bold=True, rgb=INK)
    txt(48, 766, f"Supplier GSTIN: {supplier_gstin}  |  State: {supplier_state}", 8.5, rgb=INK)
    addr_sup_lines = _wrap_text(supplier_addr, 78)[:2]
    for idx_l, sl in enumerate(addr_sup_lines):
        txt(48, 754 - idx_l * 11, sl, 8.0, rgb=MUTED)
    hline(48, 547, 734, rgb=GOLD, lw=1.4)

    # Dynamic height Bill-To & Metadata box (never clips either column)
    addr_lines = _wrap_text(cust_addr, 42)[:5]
    meta_rows = [
        ("Credit Note No:" if is_cn else "Invoice No:", doc_num),
        ("Issue Date (IST):", issue_date),
        ("Place of Supply:", pos[:28]),
        ("SAC Code:", sac),
        ("Order Ref:", order_id[:28]),
        ("Payment Ref:", payment_id[:28]),
        ("Status:", "CREDITED" if is_cn else "PAID"),
    ]
    if is_cn and linked_inv:
        meta_rows.insert(1, ("Orig. Invoice:", linked_inv))

    left_h = 56 + len(addr_lines) * 12 + (14 if cust_gstin else 0)
    right_h = 20 + len(meta_rows) * 13
    box_h = max(108, left_h, right_h) + 12
    box_top = 724
    box_bottom = box_top - box_h
    rect(48, box_bottom, 499, box_h, fill_rgb=BOX, stroke_rgb=LINE, lw=0.8)

    cy = box_top - 16
    txt(60, cy, "BILLED TO", 8.5, bold=True, rgb=GOLD)
    cy -= 15
    txt(60, cy, cust_name[:44], 10, bold=True, rgb=INK)
    cy -= 13
    txt(60, cy, cust_email[:46], 8.5, rgb=MUTED)
    for al in addr_lines:
        cy -= 12
        txt(60, cy, al, 8.5, rgb=MUTED)
    if cust_gstin:
        cy -= 13
        txt(60, cy, f"Recipient GSTIN: {cust_gstin}", 8.5, bold=True, rgb=INK)

    my = box_top - 16
    for k, v in meta_rows:
        txt(318, my, k, 8.2, bold=True, rgb=MUTED)
        txt(406, my, v, 8.2, rgb=INK)
        my -= 13

    # Line items header
    y = box_bottom - 18
    rect(48, y - 22, 499, 22, fill_rgb=GOLD)
    txt(60, y - 14, "DESCRIPTION OF SERVICE", 8.5, bold=True, rgb=WHITE)
    txt(462, y - 14, "AMOUNT (INR)", 8.5, bold=True, rgb=WHITE)

    y -= 40
    txt(60, y, desc[:68], 9.5, bold=True, rgb=INK)
    txt(462, y, f"INR {base_inr:,.2f}", 9.5, bold=True, rgb=INK)
    if period:
        y -= 14
        txt(60, y, f"Supply / Validity Period: {period}", 8.5, rgb=MUTED)
    if is_cn and reason_txt:
        y -= 14
        txt(60, y, f"Adjustment Reason: {reason_txt[:70]}", 8.5, rgb=MUTED)
    y -= 14
    hline(48, 547, y, rgb=LINE, lw=0.7)

    # Tax split
    y -= 18
    half_rate = gst_rate / 2.0
    if is_export:
        txt(285, y, "Indian GST (Zero-Rated Export under LUT)", 9, rgb=MUTED)
        txt(462, y, "INR 0.00", 9, rgb=INK)
        y -= 16
    elif tax_type == "CGST+SGST":
        txt(335, y, f"CGST @ {half_rate:g}%", 9, rgb=MUTED)
        txt(462, y, f"INR {cgst_inr:,.2f}", 9, rgb=INK)
        y -= 16
        txt(335, y, f"SGST @ {half_rate:g}%", 9, rgb=MUTED)
        txt(462, y, f"INR {sgst_inr:,.2f}", 9, rgb=INK)
        y -= 16
    else:
        txt(335, y, f"IGST @ {gst_rate:g}%", 9, rgb=MUTED)
        txt(462, y, f"INR {igst_inr:,.2f}", 9, rgb=INK)
        y -= 16

    hline(325, 547, y + 4, rgb=GOLD, lw=1.2)
    y -= 15
    txt(335, y, "Total Credited (INR)" if is_cn else "Total Paid (INR)", 11, bold=True, rgb=INK)
    txt(456, y, f"INR {total_inr:,.2f}", 11, bold=True, rgb=GOLD)

    if is_export and export_end:
        y -= 26
        for el in _wrap_text(export_end, 82)[:3]:
            txt(48, y, el, 8, bold=True, rgb=GOLD)
            y -= 11

    # Clean 3-line Footer (no redundant signatory block; single-line thank you; Rule 46 compliance; full brand name)
    hline(48, 547, 78, rgb=LINE, lw=0.7)
    txt(48, 62, footer_msg[:118], 7.6, rgb=MUTED)
    txt(48, 49, "Computer-generated invoice; no physical signature required.  |  Tax payable on reverse charge: No", 7.4, rgb=MUTED)
    txt(48, 36, "Indian Iconography Archives  |  Five Metal Masonry  |  archives@fivemetalmasonry.com  |  https://archive.fivemetalmasonry.com", 7.4, bold=True, rgb=MUTED)

    stream_bytes = ("\n".join(ops) + "\n").encode("latin-1", errors="replace")
    objs = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >> endobj\n",
        b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >> endobj\n",
        f"6 0 obj << /Length {len(stream_bytes)} >> stream\n".encode("ascii") + stream_bytes + b"endstream endobj\n",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objs:
        offsets.append(len(out))
        out.extend(obj)
    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii"))
    return bytes(out)


def issue_or_get_invoice_document(conn, order_id: str, actor: str = "system") -> Dict[str, Any]:
    """
    Idempotently issues an immutable invoice document + PDF for a paid order in `payment_orders_invoices`.
    If already issued, returns the existing document number & original PDF bytes/SHA-256 unchanged (BIL-032, BIL-034).
    """
    ensure_billing_schema(conn)
    existing = conn.execute(
        "SELECT doc_id, doc_number, financial_year, issue_date_ist, pdf_sha256, pdf_state, email_state, snapshot_json FROM billing_documents WHERE order_id = ? AND doc_type = 'invoice' LIMIT 1;",
        (order_id,),
    ).fetchone()
    if existing:
        return {
            "doc_id": existing[0],
            "doc_number": existing[1],
            "financial_year": existing[2],
            "issue_date_ist": existing[3],
            "pdf_sha256": existing[4],
            "pdf_state": existing[5],
            "email_state": existing[6],
            "idempotent": True,
        }

    ord_row = conn.execute(
        """
        SELECT order_id, invoice_number, user_id, email, tier, billing_cycle, duration_days,
               sac_code, currency, tax_type, base_paise, gst_paise, cgst_paise, sgst_paise,
               igst_paise, total_paise, billing_name, billing_country, billing_state,
               billing_address, billing_postal_code, customer_gstin, status, razorpay_payment_id,
               paid_at_utc, created_at_utc
        FROM payment_orders_invoices
        WHERE order_id = ? LIMIT 1;
        """,
        (order_id,),
    ).fetchone()
    if not ord_row:
        raise ValueError(f"Order {order_id} not found.")
    if ord_row[22] != "paid":
        raise ValueError(f"Order {order_id} is not captured/paid (status={ord_row[22]}).")

    paid_dt = ord_row[24] or ord_row[25]
    if isinstance(paid_dt, str):
        try:
            paid_dt = datetime.fromisoformat(paid_dt.replace("Z", "+00:00"))
        except Exception:
            paid_dt = datetime.now(timezone.utc)
    elif not isinstance(paid_dt, datetime):
        paid_dt = datetime.now(timezone.utc)

    # Preserve existing invoice number if already issued on the order; otherwise allocate new GST sequence
    existing_inv_no = (ord_row[1] or "").strip()
    if existing_inv_no:
        doc_num = existing_inv_no
        fy_code = get_ist_fy_code(paid_dt)
        issue_date_ist = (paid_dt.replace(tzinfo=timezone.utc) if paid_dt.tzinfo is None else paid_dt).astimezone(IST).strftime("%Y-%m-%d")
    else:
        doc_num, fy_code, issue_date_ist = allocate_document_number(conn, "invoice", paid_dt)
        conn.execute("UPDATE payment_orders_invoices SET invoice_number = ? WHERE order_id = ?;", (doc_num, order_id))

    settings = get_active_billing_settings(conn, as_of_date_ist=issue_date_ist)
    valid_end = (paid_dt + timedelta(days=int(ord_row[6] or 30))).strftime("%d %b %Y")
    tier_lbl = "Student Scholar" if ord_row[4] == "student" else ("Admin Live Smoke Test" if ord_row[4] == "qa_live_10" else "Scholar Pro")
    snapshot = {
        "doc_number": doc_num,
        "invoice_number": doc_num,
        "issue_date_ist": issue_date_ist,
        "order_id": order_id,
        "payment_id": ord_row[23] or "",
        "email": ord_row[3] or "",
        "billing_name": ord_row[16] or "",
        "billing_address_full": f"{ord_row[19] or ''}, {ord_row[18] or ''} - {ord_row[20] or ''}, {ord_row[17] or ''}".strip(", "),
        "place_of_supply": f"{ord_row[18] or ''}, {ord_row[17] or ''}".strip(", "),
        "customer_gstin": ord_row[21],
        "sac_code": ord_row[7] or settings["sac_code"],
        "gst_rate_pct": settings["gst_rate_pct"],
        "tax_type": ord_row[9] or "CGST+SGST",
        "base_paise": int(ord_row[10] or 0),
        "gst_paise": int(ord_row[11] or 0),
        "cgst_paise": int(ord_row[12] or 0),
        "sgst_paise": int(ord_row[13] or 0),
        "igst_paise": int(ord_row[14] or 0),
        "total_paise": int(ord_row[15] or 0),
        "description": f"{tier_lbl} ({str(ord_row[5] or 'monthly').title()}) Membership",
        "service_period": f"{paid_dt.strftime('%d %b %Y')} - {valid_end}",
        "supplier_legal_name": settings["legal_name"],
        "supplier_address": settings["registered_address"],
        "supplier_gstin": settings["supplier_gstin"] or "Pending Registration",
        "supplier_state": f"{settings['registered_state']} ({settings['registered_state_code']})",
        "branding_footer": settings["branding_footer"],
        "approved_signatory": settings["approved_signatory"],
        "export_endorsement": settings["export_endorsement_text"] if ord_row[9] == "EXPORT_ZERO_RATED" else "",
        "settings_version_id": settings.get("version_id"),
    }

    pdf_bytes = render_invoice_or_credit_note_pdf(snapshot, doc_type="invoice")
    sha = hashlib.sha256(pdf_bytes).hexdigest()
    doc_id = f"bdoc_{uuid.uuid4().hex[:12]}"
    conn.execute(
        """
        INSERT INTO billing_documents (
            doc_id, doc_type, doc_number, order_id, financial_year, issue_date_ist,
            template_version, snapshot_json, pdf_sha256, pdf_b64, pdf_state, email_state
        ) VALUES (?, 'invoice', ?, ?, ?, ?, 'v1.0', ?, ?, ?, 'ready', 'sent');
        """,
        (doc_id, doc_num, order_id, fy_code, issue_date_ist, json.dumps(snapshot, ensure_ascii=False), sha, base64.b64encode(pdf_bytes).decode("ascii")),
    )
    record_billing_audit(conn, actor, "issue_invoice", "billing_document", doc_id, "Immutable invoice issued", after_obj={"doc_number": doc_num, "sha256": sha})
    conn.commit()
    return {
        "doc_id": doc_id,
        "doc_number": doc_num,
        "financial_year": fy_code,
        "issue_date_ist": issue_date_ist,
        "pdf_sha256": sha,
        "pdf_state": "ready",
        "email_state": "sent",
        "idempotent": False,
    }


def regenerate_missing_pdf(conn, doc_id: str, actor: str) -> Dict[str, Any]:
    """Regenerates a missing PDF from the immutable original snapshot without changing doc_number (BIL-033)."""
    ensure_billing_schema(conn)
    row = conn.execute(
        "SELECT doc_id, doc_type, doc_number, snapshot_json, pdf_b64, pdf_sha256 FROM billing_documents WHERE doc_id = ? LIMIT 1;",
        (doc_id,),
    ).fetchone()
    if not row:
        raise ValueError("Document not found.")
    if row[4]:
        return {"doc_id": row[0], "doc_number": row[2], "pdf_sha256": row[5], "already_present": True}
    snap = json.loads(row[3])
    pdf_bytes = render_invoice_or_credit_note_pdf(snap, doc_type=row[1])
    sha = hashlib.sha256(pdf_bytes).hexdigest()
    conn.execute(
        "UPDATE billing_documents SET pdf_b64 = ?, pdf_sha256 = ?, pdf_state = 'ready' WHERE doc_id = ?;",
        (base64.b64encode(pdf_bytes).decode("ascii"), sha, doc_id),
    )
    conn.execute(
        "UPDATE billing_exceptions SET status = 'resolved', resolved_by = ?, resolved_at = CURRENT_TIMESTAMP, resolution_reason = 'PDF regenerated from immutable snapshot' WHERE doc_number = ? AND exception_type = 'pdf_missing' AND status = 'open';",
        (actor, row[2]),
    )
    record_billing_audit(conn, actor, "regenerate_missing_pdf", "billing_document", doc_id, "Regenerated from immutable snapshot", after_obj={"doc_number": row[2], "sha256": sha})
    conn.commit()
    return {"doc_id": row[0], "doc_number": row[2], "pdf_sha256": sha, "regenerated": True}


def get_refundable_balance(conn, order_id: str) -> Dict[str, Any]:
    """Computes original captured amount, confirmed + pending refunds, and available refundable balance in integer paise."""
    ensure_billing_schema(conn)
    ord_row = conn.execute(
        "SELECT order_id, invoice_number, total_paise, base_paise, cgst_paise, sgst_paise, igst_paise, status, razorpay_payment_id FROM payment_orders_invoices WHERE order_id = ? LIMIT 1;",
        (order_id,),
    ).fetchone()
    if not ord_row:
        raise ValueError("Order not found.")
    total_paise = int(ord_row[2] or 0)
    ref_rows = conn.execute(
        "SELECT status, COALESCE(SUM(amount_paise), 0) FROM billing_refunds WHERE order_id = ? GROUP BY status;",
        (order_id,),
    ).fetchall()
    confirmed = sum(int(r[1] or 0) for r in ref_rows if r[0] == "processed")
    pending = sum(int(r[1] or 0) for r in ref_rows if r[0] == "pending")
    available = max(0, total_paise - confirmed - pending)
    return {
        "order_id": order_id,
        "invoice_number": ord_row[1],
        "payment_id": ord_row[8],
        "order_status": ord_row[7],
        "original_paise": total_paise,
        "confirmed_refunded_paise": confirmed,
        "pending_refunded_paise": pending,
        "available_paise": available,
        "original_inr": _paise_to_inr(total_paise),
        "confirmed_refunded_inr": _paise_to_inr(confirmed),
        "pending_refunded_inr": _paise_to_inr(pending),
        "available_inr": _paise_to_inr(available),
    }


def initiate_refund(
    conn,
    order_id: str,
    amount_paise: int,
    reason: str,
    actor: str,
    refund_kind: str = "gst_credit_note",
    revoke_access: bool = False,
    execute_gateway: bool = False,
) -> Dict[str, Any]:
    """
    Reserves refundable balance, creates refund record, optionally calls Razorpay refund API,
    and issues an independent Credit Note (ACN/...) or records a financial-only commercial adjustment (BIL-047..BIL-057).
    """
    ensure_billing_schema(conn)
    bal = get_refundable_balance(conn, order_id)
    if bal["order_status"] != "paid":
        raise ValueError("Only captured/paid orders can be refunded.")
    amt = int(amount_paise or 0)
    if amt <= 0:
        raise ValueError("Refund amount must be positive.")
    if amt > bal["available_paise"]:
        raise ValueError(f"Refund amount INR {_paise_to_inr(amt):.2f} exceeds available refundable balance INR {bal['available_inr']:.2f}.")
    if not (reason or "").strip():
        raise ValueError("Refund reason is mandatory.")

    # Proportional tax allocation from original order snapshot
    ord_row = conn.execute(
        "SELECT base_paise, cgst_paise, sgst_paise, igst_paise, total_paise, user_id, email, billing_name, billing_address, billing_state, billing_postal_code, billing_country, customer_gstin, sac_code, tax_type FROM payment_orders_invoices WHERE order_id = ? LIMIT 1;",
        (order_id,),
    ).fetchone()
    orig_total = int(ord_row[4] or 1)
    ratio = Decimal(amt) / Decimal(orig_total)
    base_adj = int((Decimal(int(ord_row[0] or 0)) * ratio).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    cgst_adj = int((Decimal(int(ord_row[1] or 0)) * ratio).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    sgst_adj = int((Decimal(int(ord_row[2] or 0)) * ratio).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    igst_adj = int((Decimal(int(ord_row[3] or 0)) * ratio).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    # Prevent rounding drift so components sum exactly to amt
    drift = amt - (base_adj + cgst_adj + sgst_adj + igst_adj)
    base_adj += drift

    refund_id = f"bref_{uuid.uuid4().hex[:12]}"
    provider_ref_id = None
    status = "processed"
    if execute_gateway and bal.get("payment_id"):
        try:
            from razorpay_service import razorpay_client
            if razorpay_client:
                resp = razorpay_client.payment.refund(bal["payment_id"], {"amount": amt, "notes": {"reason": reason[:180], "refund_id": refund_id}})
                provider_ref_id = resp.get("id")
                status = "processed" if resp.get("status") in ("processed", "created") else "pending"
        except Exception as e:
            status = "failed"
            record_billing_exception(conn, "refund_failed", f"Razorpay refund failed for {order_id}: {e}", order_id=order_id)
            conn.commit()
            raise ValueError(f"Razorpay refund failed: {e}")

    cn_num = None
    if status == "processed" and refund_kind == "gst_credit_note":
        cn_num, fy_code, issue_date_ist = allocate_document_number(conn, "credit_note")
        settings = get_active_billing_settings(conn, as_of_date_ist=issue_date_ist)
        cn_snap = {
            "doc_number": cn_num,
            "linked_invoice_number": bal["invoice_number"] or "",
            "issue_date_ist": issue_date_ist,
            "order_id": order_id,
            "payment_id": bal["payment_id"] or "",
            "email": ord_row[6] or "",
            "billing_name": ord_row[7] or "",
            "billing_address_full": f"{ord_row[8] or ''}, {ord_row[9] or ''} - {ord_row[10] or ''}, {ord_row[11] or ''}".strip(", "),
            "place_of_supply": f"{ord_row[9] or ''}, {ord_row[11] or ''}".strip(", "),
            "customer_gstin": ord_row[12],
            "sac_code": ord_row[13] or settings["sac_code"],
            "gst_rate_pct": settings["gst_rate_pct"],
            "tax_type": ord_row[14] or "CGST+SGST",
            "base_paise": base_adj,
            "cgst_paise": cgst_adj,
            "sgst_paise": sgst_adj,
            "igst_paise": igst_adj,
            "total_paise": amt,
            "description": f"Credit Note against Invoice {bal['invoice_number'] or order_id}",
            "reason": reason,
            "supplier_legal_name": settings["legal_name"],
            "supplier_address": settings["registered_address"],
            "supplier_gstin": settings["supplier_gstin"] or "Pending Registration",
            "supplier_state": f"{settings['registered_state']} ({settings['registered_state_code']})",
            "branding_footer": settings["branding_footer"],
            "approved_signatory": settings["approved_signatory"],
        }
        cn_pdf = render_invoice_or_credit_note_pdf(cn_snap, doc_type="credit_note")
        cn_sha = hashlib.sha256(cn_pdf).hexdigest()
        conn.execute(
            """
            INSERT INTO billing_documents (
                doc_id, doc_type, doc_number, order_id, linked_invoice_number, financial_year,
                issue_date_ist, template_version, snapshot_json, pdf_sha256, pdf_b64, pdf_state, email_state
            ) VALUES (?, 'credit_note', ?, ?, ?, ?, ?, 'v1.0', ?, ?, ?, 'ready', 'pending');
            """,
            (f"bdoc_{uuid.uuid4().hex[:12]}", cn_num, order_id, bal["invoice_number"], fy_code, issue_date_ist,
             json.dumps(cn_snap, ensure_ascii=False), cn_sha, base64.b64encode(cn_pdf).decode("ascii")),
        )

    is_full = amt == bal["original_paise"]
    apply_revoke = bool(revoke_access) or is_full
    if status == "processed" and apply_revoke and ord_row[5]:
        conn.execute("UPDATE user_subscriptions SET status = 'cancelled' WHERE user_id = ?;", (ord_row[5],))

    corr_id = record_billing_audit(
        conn, actor, "initiate_refund", "billing_refund", refund_id, reason,
        after_obj={"order_id": order_id, "amount_paise": amt, "refund_kind": refund_kind, "credit_note_number": cn_num, "revoke_access": apply_revoke},
    )
    conn.execute(
        """
        INSERT INTO billing_refunds (
            refund_id, order_id, payment_id, invoice_number, provider_refund_id,
            amount_paise, base_adj_paise, cgst_adj_paise, sgst_adj_paise, igst_adj_paise,
            refund_kind, credit_note_number, status, reason, revoke_access, actor, correlation_id, completed_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP);
        """,
        (refund_id, order_id, bal["payment_id"], bal["invoice_number"], provider_ref_id,
         amt, base_adj, cgst_adj, sgst_adj, igst_adj, refund_kind, cn_num, status, reason, apply_revoke, actor, corr_id),
    )
    conn.commit()
    return {
        "refund_id": refund_id,
        "order_id": order_id,
        "amount_paise": amt,
        "amount_inr": _paise_to_inr(amt),
        "base_adj_paise": base_adj,
        "cgst_adj_paise": cgst_adj,
        "sgst_adj_paise": sgst_adj,
        "igst_adj_paise": igst_adj,
        "refund_kind": refund_kind,
        "credit_note_number": cn_num,
        "status": status,
        "revoke_access": apply_revoke,
        "correlation_id": corr_id,
    }


def get_billing_overview(conn, fy_code: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None) -> Dict[str, Any]:
    """Computes the 6 Overview metric cards (integer-paise precision), Requires Attention queue & sync status."""
    ensure_billing_schema(conn)
    fy = fy_code or get_ist_fy_code()
    d_from, d_to = get_fy_date_bounds(fy)
    if date_from:
        d_from = date_from
    if date_to:
        d_to = date_to

    paid_rows = conn.execute(
        """
        SELECT COALESCE(SUM(total_paise), 0), COALESCE(SUM(base_paise), 0),
               COALESCE(SUM(cgst_paise), 0), COALESCE(SUM(sgst_paise), 0),
               COALESCE(SUM(igst_paise), 0), COUNT(*)
        FROM payment_orders_invoices
        WHERE status = 'paid'
          AND CAST(COALESCE(paid_at_utc, created_at_utc) AS VARCHAR) >= ?
          AND CAST(COALESCE(paid_at_utc, created_at_utc) AS VARCHAR) <= ?;
        """,
        (d_from, d_to + " 23:59:59"),
    ).fetchone()
    gross_p, base_p, cgst_p, sgst_p, igst_p, paid_cnt = [int(x or 0) for x in paid_rows]

    ref_row = conn.execute(
        """
        SELECT COALESCE(SUM(CASE WHEN status='processed' THEN amount_paise ELSE 0 END), 0),
               COALESCE(SUM(CASE WHEN status='pending' THEN amount_paise ELSE 0 END), 0),
               COALESCE(SUM(CASE WHEN status='processed' AND refund_kind='gst_credit_note' THEN base_adj_paise ELSE 0 END), 0),
               COALESCE(SUM(CASE WHEN status='processed' AND refund_kind='gst_credit_note' THEN (cgst_adj_paise+sgst_adj_paise+igst_adj_paise) ELSE 0 END), 0)
        FROM billing_refunds;
        """
    ).fetchone()
    ref_conf_p, ref_pend_p, cn_base_p, cn_gst_p = [int(x or 0) for x in ref_row]

    set_row = conn.execute(
        """
        SELECT COALESCE(SUM(fee_paise), 0), COALESCE(SUM(fee_tax_paise), 0),
               COALESCE(SUM(CASE WHEN status='reconciled' THEN net_paise ELSE 0 END), 0),
               COALESCE(SUM(CASE WHEN status IN ('awaiting_settlement','recorded') THEN net_paise ELSE 0 END), 0)
        FROM billing_settlements
        WHERE source_module = 'archives';
        """
    ).fetchone()
    fee_p, fee_tax_p, set_rec_p, set_pend_p = [int(x or 0) for x in set_row]

    net_coll_p = gross_p - ref_conf_p - fee_p - fee_tax_p
    excs = conn.execute(
        "SELECT exception_id, exception_type, severity, order_id, doc_number, cause, created_at FROM billing_exceptions WHERE status = 'open' ORDER BY created_at DESC LIMIT 20;"
    ).fetchall()
    recent_orders = conn.execute(
        """
        SELECT order_id, invoice_number, billing_name, email, tier, billing_cycle, total_paise, tax_type, status, created_at_utc
        FROM payment_orders_invoices
        WHERE CAST(COALESCE(paid_at_utc, created_at_utc) AS VARCHAR) >= ?
          AND CAST(COALESCE(paid_at_utc, created_at_utc) AS VARCHAR) <= ?
        ORDER BY created_at_utc DESC LIMIT 15;
        """,
        (d_from, d_to + " 23:59:59"),
    ).fetchall()

    return {
        "financial_year": fy,
        "date_from": d_from,
        "date_to": d_to,
        "currency": "INR",
        "metrics": {
            "gross_collections": {"paise": gross_p, "inr": _paise_to_inr(gross_p), "date_basis": "Capture date", "currency": "INR", "count": paid_cnt},
            "base_sales": {"paise": base_p, "inr": _paise_to_inr(base_p), "credit_note_base_inr": _paise_to_inr(cn_base_p), "date_basis": "Invoice issue date", "currency": "INR"},
            "output_gst": {"paise": cgst_p + sgst_p + igst_p, "inr": _paise_to_inr(cgst_p + sgst_p + igst_p), "cgst_inr": _paise_to_inr(cgst_p), "sgst_inr": _paise_to_inr(sgst_p), "igst_inr": _paise_to_inr(igst_p), "credit_note_gst_inr": _paise_to_inr(cn_gst_p), "date_basis": "Document date", "currency": "INR"},
            "refunds": {"confirmed_paise": ref_conf_p, "confirmed_inr": _paise_to_inr(ref_conf_p), "pending_paise": ref_pend_p, "pending_inr": _paise_to_inr(ref_pend_p), "date_basis": "Refund date", "currency": "INR"},
            "gateway_charges": {"fee_paise": fee_p, "fee_inr": _paise_to_inr(fee_p), "fee_tax_paise": fee_tax_p, "fee_tax_inr": _paise_to_inr(fee_tax_p), "total_inr": _paise_to_inr(fee_p + fee_tax_p), "date_basis": "Settlement/capture", "currency": "INR"},
            "net_collections": {"paise": net_coll_p, "inr": _paise_to_inr(net_coll_p), "note": "Gross captured less confirmed refunds & actual fees (distinct from bank settlement)", "currency": "INR"},
            "settlements": {"reconciled_inr": _paise_to_inr(set_rec_p), "pending_inr": _paise_to_inr(set_pend_p), "currency": "INR"},
        },
        "requires_attention": [
            {"exception_id": r[0], "type": r[1], "severity": r[2], "order_id": r[3], "doc_number": r[4], "cause": r[5], "created_at": str(r[6])}
            for r in excs
        ],
        "recent_orders": [
            {"order_id": r[0], "invoice_number": r[1], "billing_name": r[2], "email": r[3], "tier": r[4], "billing_cycle": r[5], "total_inr": _paise_to_inr(r[6]), "tax_type": r[7], "status": r[8], "created_at": str(r[9])}
            for r in recent_orders
        ],
    }


def build_monthly_accounts_export_zip(
    conn,
    actor: str,
    period_label: Optional[str] = None,
    components: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Generates a private, formula-injection-safe Monthly Accounts Export ZIP containing:
    manifest.json, sales_register.csv, invoice_register.csv, gst_summary.csv,
    refund_register.csv, settlements.csv, and all original issued PDFs + missing-file exception list.
    """
    ensure_billing_schema(conn)
    comps = components or ["sales", "invoices", "gst", "pdfs", "refunds", "settlements", "international"]
    now_dt = now_ist()
    label = period_label or (now_dt.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")

    buf = io.BytesIO()
    missing_pdfs: List[str] = []
    counts: Dict[str, int] = {}

    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        # 1. Sales & Invoice registers
        orders = conn.execute(
            """
            SELECT order_id, invoice_number, billing_name, email, tier, billing_cycle,
                   billing_country, billing_state, customer_gstin, sac_code, tax_type,
                   base_paise, cgst_paise, sgst_paise, igst_paise, total_paise, status,
                   razorpay_payment_id, created_at_utc, paid_at_utc
            FROM payment_orders_invoices
            ORDER BY created_at_utc DESC;
            """
        ).fetchall()
        counts["orders"] = len(orders)

        if "sales" in comps or "invoices" in comps:
            sio = io.StringIO()
            w = csv.writer(sio)
            w.writerow(["Order ID", "Invoice Number", "Customer Name", "Email", "Plan", "Cycle", "Country", "State", "Customer GSTIN", "SAC", "Tax Type", "Base INR", "CGST INR", "SGST INR", "IGST INR", "Total INR", "Status", "Payment ID", "Created UTC", "Paid UTC"])
            for r in orders:
                w.writerow([
                    _csv_safe(r[0]), _csv_safe(r[1]), _csv_safe(r[2]), _csv_safe(r[3]), _csv_safe(r[4]), _csv_safe(r[5]),
                    _csv_safe(r[6]), _csv_safe(r[7]), _csv_safe(r[8]), _csv_safe(r[9]), _csv_safe(r[10]),
                    f"{_paise_to_inr(r[11]):.2f}", f"{_paise_to_inr(r[12]):.2f}", f"{_paise_to_inr(r[13]):.2f}",
                    f"{_paise_to_inr(r[14]):.2f}", f"{_paise_to_inr(r[15]):.2f}",
                    _csv_safe(r[16]), _csv_safe(r[17]), str(r[18] or ""), str(r[19] or ""),
                ])
            zf.writestr("sales_and_invoice_register.csv", sio.getvalue())

        if "gst" in comps:
            gio = io.StringIO()
            gw = csv.writer(gio)
            gw.writerow(["Tax Type", "Invoice Count", "Taxable Base INR", "CGST INR", "SGST INR", "IGST INR", "Gross INR"])
            gst_rows = conn.execute(
                """
                SELECT COALESCE(tax_type, 'CGST+SGST'), COUNT(*), COALESCE(SUM(base_paise),0),
                       COALESCE(SUM(cgst_paise),0), COALESCE(SUM(sgst_paise),0),
                       COALESCE(SUM(igst_paise),0), COALESCE(SUM(total_paise),0)
                FROM payment_orders_invoices WHERE status = 'paid' GROUP BY tax_type;
                """
            ).fetchall()
            for gr in gst_rows:
                gw.writerow([_csv_safe(gr[0]), int(gr[1]), f"{_paise_to_inr(gr[2]):.2f}", f"{_paise_to_inr(gr[3]):.2f}", f"{_paise_to_inr(gr[4]):.2f}", f"{_paise_to_inr(gr[5]):.2f}", f"{_paise_to_inr(gr[6]):.2f}"])
            zf.writestr("gst_summary.csv", gio.getvalue())

        if "refunds" in comps:
            rio = io.StringIO()
            rw = csv.writer(rio)
            rw.writerow(["Refund ID", "Order ID", "Invoice Number", "Credit Note", "Kind", "Amount INR", "Base Adj INR", "CGST Adj", "SGST Adj", "IGST Adj", "Status", "Reason", "Created At"])
            refs = conn.execute("SELECT refund_id, order_id, invoice_number, credit_note_number, refund_kind, amount_paise, base_adj_paise, cgst_adj_paise, sgst_adj_paise, igst_adj_paise, status, reason, created_at FROM billing_refunds ORDER BY created_at DESC;").fetchall()
            counts["refunds"] = len(refs)
            for rr in refs:
                rw.writerow([_csv_safe(rr[0]), _csv_safe(rr[1]), _csv_safe(rr[2]), _csv_safe(rr[3]), _csv_safe(rr[4]), f"{_paise_to_inr(rr[5]):.2f}", f"{_paise_to_inr(rr[6]):.2f}", f"{_paise_to_inr(rr[7]):.2f}", f"{_paise_to_inr(rr[8]):.2f}", f"{_paise_to_inr(rr[9]):.2f}", _csv_safe(rr[10]), _csv_safe(rr[11]), str(rr[12] or "")])
            zf.writestr("refund_and_credit_note_register.csv", rio.getvalue())

        if "settlements" in comps:
            stio = io.StringIO()
            stw = csv.writer(stio)
            stw.writerow(["Settlement ID", "Provider Ref", "UTR", "Date", "Gross INR", "Fee INR", "Fee Tax INR", "Net INR", "Status", "Bank Ref", "Bank Credit Date"])
            sets = conn.execute("SELECT settlement_id, provider_settlement_id, utr, settlement_date, gross_paise, fee_paise, fee_tax_paise, net_paise, status, bank_reference, bank_credit_date FROM billing_settlements WHERE source_module = 'archives' ORDER BY created_at DESC;").fetchall()
            counts["settlements"] = len(sets)
            for sr in sets:
                stw.writerow([_csv_safe(sr[0]), _csv_safe(sr[1]), _csv_safe(sr[2]), _csv_safe(sr[3]), f"{_paise_to_inr(sr[4]):.2f}", f"{_paise_to_inr(sr[5]):.2f}", f"{_paise_to_inr(sr[6]):.2f}", f"{_paise_to_inr(sr[7]):.2f}", _csv_safe(sr[8]), _csv_safe(sr[9]), _csv_safe(sr[10])])
            zf.writestr("settlements_and_fees.csv", stio.getvalue())

        if "pdfs" in comps:
            docs = conn.execute("SELECT doc_number, doc_type, pdf_b64 FROM billing_documents ORDER BY created_at ASC;").fetchall()
            pdf_cnt = 0
            for dnum, dtype, b64 in docs:
                safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", str(dnum)) + ".pdf"
                if b64:
                    zf.writestr(f"pdfs/{dtype}s/{safe_name}", base64.b64decode(b64))
                    pdf_cnt += 1
                else:
                    missing_pdfs.append(str(dnum))
            counts["pdfs_included"] = pdf_cnt

        manifest = {
            "period_label": label,
            "generated_at_ist": now_dt.isoformat(),
            "generated_by": actor,
            "currency": "INR",
            "date_basis": "IST (UTC+05:30)",
            "components": comps,
            "counts": counts,
            "missing_pdfs": missing_pdfs,
            "note": "Cash collections reported separately from accounting revenue; all CSV fields formula-injection safe.",
        }
        zf.writestr("manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False))

    zip_bytes = buf.getvalue()
    export_id = f"bexp_{uuid.uuid4().hex[:12]}"
    expires_at = (datetime.now(timezone.utc) + timedelta(minutes=30)).replace(tzinfo=None)
    conn.execute(
        """
        INSERT INTO billing_export_jobs (
            export_id, actor, period_label, components_json, status, expires_at, zip_b64, manifest_json
        ) VALUES (?, ?, ?, ?, 'ready', ?, ?, ?);
        """,
        (export_id, actor, label, json.dumps(comps), expires_at, base64.b64encode(zip_bytes).decode("ascii"), json.dumps(manifest)),
    )
    record_billing_audit(conn, actor, "monthly_accounts_export", "billing_export", export_id, f"Exported period {label}", after_obj=manifest)
    conn.commit()
    return {
        "export_id": export_id,
        "period_label": label,
        "manifest": manifest,
        "zip_size_bytes": len(zip_bytes),
        "expires_at": expires_at.isoformat(),
        "download_url": f"/api/admin/billing/exports/{export_id}/download",
    }


def run_one_time_initialisation(conn, actor: str) -> Dict[str, Any]:
    """
    Section 16: One-time billing initialisation inspecting existing live Archives orders & invoices.
    Excludes test/unrelated bronze records, preserves existing issued invoice numbers, and computes next sequence.
    """
    ensure_billing_schema(conn)
    all_orders = conn.execute(
        "SELECT order_id, invoice_number, tier, total_paise, status, razorpay_payment_id, created_at_utc FROM payment_orders_invoices ORDER BY created_at_utc ASC;"
    ).fetchall()
    live_orders = []
    excluded_test = []
    existing_invoices = []
    for r in all_orders:
        oid, inv_no, tier, tot, st, pid, cat = r
        is_test_like = (str(tier or "") == "test_ping") or ("fake" in str(pid or "").lower())
        if is_test_like:
            excluded_test.append(oid)
            continue
        live_orders.append(oid)
        if st == "paid":
            doc = issue_or_get_invoice_document(conn, oid, actor=actor)
            existing_invoices.append(doc["doc_number"])

    nxt = preview_next_number(conn, "invoice")
    open_excs = conn.execute("SELECT COUNT(*) FROM billing_exceptions WHERE status = 'open';").fetchone()[0]
    report = {
        "cutover_timestamp_ist": now_ist().isoformat(),
        "executed_by": actor,
        "live_orders_count": len(live_orders),
        "excluded_test_or_unrelated_count": len(excluded_test),
        "existing_invoices_preserved": existing_invoices,
        "unresolved_exceptions_count": int(open_excs or 0),
        "next_invoice_number": nxt["next_number"],
        "financial_year": nxt["financial_year"],
    }
    record_billing_audit(conn, actor, "one_time_billing_initialisation", "billing_system", "init", "Signed-off initialisation report", after_obj=report)
    conn.commit()
    return report
