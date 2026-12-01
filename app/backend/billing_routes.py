"""
Admin-Only Billing, Invoicing & Financial Management API Router.
All routes strictly require role == 'admin' (HTTP 403 for guests and ordinary members).
Aligned 1:1 with billing_service.py schema and functions.
"""

import base64
import calendar
import csv
import io
import json
import os
import uuid
import zipfile
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Body, HTTPException, Query, Request
from fastapi.responses import Response
from pydantic import BaseModel

from auth_service import get_current_user_from_request
from database import get_db
import billing_service as bs

router = APIRouter(prefix="/api/admin/billing", tags=["Admin Billing"])


def _require_billing_admin(request: Request) -> Dict[str, Any]:
    user = get_current_user_from_request(request)
    if not user:
        raise HTTPException(status_code=403, detail="Admin authentication required for Billing & Invoicing.")
    if str(user.get("role") or "").strip().lower() != "admin":
        raise HTTPException(status_code=403, detail="Forbidden: Billing & Invoicing is restricted to Administrators.")
    return user


def _actor_email(user: Dict[str, Any]) -> str:
    return str(user.get("email") or user.get("sub") or "admin@fivemetalmasonry.com")


def _is_test_order(order_id: str, tier: str = "", email: str = "") -> bool:
    oid = (order_id or "").lower()
    t = (tier or "").lower()
    return (
        oid.startswith("order_qa_")
        or oid.startswith("order_test_")
        or oid.startswith("sim_")
        or t == "qa_test"
    )


def _csv_response(headers: List[str], rows: List[List[Any]], filename: str) -> Response:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    for row in rows:
        writer.writerow([bs._csv_safe(v) for v in row])
    return Response(
        content=buf.getvalue().encode("utf-8-sig"),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "private, no-store, max-age=0",
        },
    )


def _normalize_settings_for_ui(cfg: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(cfg)
    out.setdefault("effective_from_date", out.get("effective_from", "2026-04-01"))
    out.setdefault("sequence_padding", int(out.get("seq_padding", 6)))
    out.setdefault("export_lut_approved", bool(out.get("international_zero_rated_approved", False)))
    out.setdefault("ca_approved_for_issuance", bool(out.get("ca_approval_confirmed", False)))
    out.setdefault("billing_support_email", out.get("email_sender", "archives@fivemetalmasonry.com"))
    out.setdefault("invoice_footer_note", out.get("branding_footer", ""))
    out.setdefault("signatory_label", out.get("approved_signatory", ""))
    return out


# ---------------------------------------------------------------------------
# Request Models
# ---------------------------------------------------------------------------

class BillingSettingsUpdateRequest(BaseModel):
    legal_name: Optional[str] = None
    trade_name: Optional[str] = None
    supplier_gstin: Optional[str] = None
    registered_address: Optional[str] = None
    registered_state: Optional[str] = None
    registered_state_code: Optional[str] = None
    sac_code: Optional[str] = None
    gst_rate_pct: Optional[float] = None
    effective_from: Optional[str] = None
    effective_from_date: Optional[str] = None
    invoice_prefix: Optional[str] = None
    credit_note_prefix: Optional[str] = None
    separator: Optional[str] = None
    seq_padding: Optional[int] = None
    sequence_padding: Optional[int] = None
    starting_number: Optional[int] = None
    international_zero_rated_approved: Optional[bool] = None
    export_lut_approved: Optional[bool] = None
    export_endorsement_text: Optional[str] = None
    ca_approval_confirmed: Optional[bool] = None
    ca_approved_for_issuance: Optional[bool] = None
    email_sender: Optional[str] = None
    billing_support_email: Optional[str] = None
    branding_footer: Optional[str] = None
    invoice_footer_note: Optional[str] = None
    approved_signatory: Optional[str] = None
    signatory_label: Optional[str] = None
    reason: Optional[str] = None


class NumberingPreviewRequest(BaseModel):
    doc_type: str = "invoice"
    invoice_prefix: Optional[str] = None
    credit_note_prefix: Optional[str] = None
    separator: Optional[str] = None
    seq_padding: Optional[int] = None
    sequence_padding: Optional[int] = None
    starting_number: Optional[int] = None
    as_of_date_ist: Optional[str] = None


class RefundCreateRequest(BaseModel):
    order_id: str
    refund_amount_paise: int
    refund_type: str = "credit_note"  # 'credit_note' | 'gst_credit_note' | 'commercial_adjustment'
    reason: str
    revoke_access: bool = False
    execute_gateway_refund: bool = False


class SettlementItemInput(BaseModel):
    order_id: str
    razorpay_payment_id: Optional[str] = None
    gross_paise: int = 0
    fee_paise: int = 0
    fee_tax_paise: int = 0
    net_paise: int = 0


class SettlementCreateRequest(BaseModel):
    settlement_id: Optional[str] = None
    utr: Optional[str] = None
    settlement_date: Optional[str] = None
    gross_paise: int = 0
    gateway_fee_paise: int = 0
    gateway_fee_tax_paise: int = 0
    refund_deductions_paise: int = 0
    net_settled_paise: int = 0
    bank_status: str = "awaiting_settlement"
    notes: Optional[str] = None
    items: Optional[List[SettlementItemInput]] = None


class SettlementReconcileRequest(BaseModel):
    utr: Optional[str] = None
    bank_status: str = "reconciled"
    bank_credit_date: Optional[str] = None
    bank_credit_paise: Optional[int] = None
    notes: Optional[str] = None


class ExceptionResolveRequest(BaseModel):
    resolution_note: str
    status: str = "resolved"
    evidence: Optional[str] = None


class MonthlyExportRequest(BaseModel):
    month: Optional[str] = None
    components: Optional[List[str]] = None
    include_test: bool = False


class BulkZipRequest(BaseModel):
    doc_ids: Optional[List[str]] = None
    doc_type: Optional[str] = None
    fy_code: Optional[str] = None
    month: Optional[int] = None
    year: Optional[int] = None


# ---------------------------------------------------------------------------
# 1. OVERVIEW
# ---------------------------------------------------------------------------

@router.get("/overview")
def api_billing_overview(
    request: Request,
    fy: Optional[str] = Query(None),
    from_date: Optional[str] = Query(None),
    to_date: Optional[str] = Query(None),
    month: Optional[int] = Query(None, ge=1, le=12),
    year: Optional[int] = Query(None, ge=2020, le=2100),
    include_test: bool = Query(False),
):
    _require_billing_admin(request)
    if year and not from_date and not to_date:
        if month:
            last_day = calendar.monthrange(year, month)[1]
            from_date = f"{year:04d}-{month:02d}-01"
            to_date = f"{year:04d}-{month:02d}-{last_day:02d}"
        else:
            from_date = f"{year:04d}-01-01"
            to_date = f"{year:04d}-12-31"
    conn = get_db()
    try:
        bs.ensure_billing_schema(conn)
        raw = bs.get_billing_overview(conn, fy_code=fy, date_from=from_date, date_to=to_date)
        m = raw.get("metrics", {})
        pend_failed_cnt = conn.execute(
            """
            SELECT COUNT(*) FROM payment_orders_invoices
            WHERE status IN ('created', 'failed', 'pending')
              AND CAST(created_at_utc AS VARCHAR) >= ?
              AND CAST(created_at_utc AS VARCHAR) <= ?
            """,
            (raw["date_from"], raw["date_to"] + " 23:59:59"),
        ).fetchone()[0]
        ref_cnt = conn.execute("SELECT COUNT(*) FROM billing_refunds WHERE status = 'processed'").fetchone()[0]
        set_pend_paise = conn.execute(
            "SELECT COALESCE(SUM(net_paise), 0) FROM billing_settlements WHERE status IN ('awaiting_settlement', 'recorded', 'pending')"
        ).fetchone()[0]

        key_id = (os.environ.get("RAZORPAY_KEY_ID") or "").strip()
        key_secret = (os.environ.get("RAZORPAY_KEY_SECRET") or "").strip()
        wh_secret = (os.environ.get("RAZORPAY_WEBHOOK_SECRET") or "").strip()
        mode = "live" if key_id.startswith("rzp_live_") else ("test" if key_id.startswith("rzp_test_") else "unconfigured")

        recent = [
            {
                "order_id": r["order_id"],
                "invoice_number": r["invoice_number"],
                "billing_name": r["billing_name"],
                "email": r["email"],
                "tier": r["tier"],
                "billing_cycle": r["billing_cycle"],
                "total_paise": int(round(float(r["total_inr"] or 0) * 100)),
                "tax_type": r["tax_type"],
                "status": r["status"],
                "created_at_utc": r["created_at"],
            }
            for r in raw.get("recent_orders", [])
            if include_test or not _is_test_order(r["order_id"], r["tier"])
        ]

        return {
            "financial_year": raw["financial_year"],
            "date_from": raw["date_from"],
            "date_to": raw["date_to"],
            "currency": "INR",
            "metrics": {
                "gross_collections_paise": int(m.get("gross_collections", {}).get("paise", 0)),
                "paid_orders_count": int(m.get("gross_collections", {}).get("count", 0)),
                "net_revenue_paise": int(m.get("base_sales", {}).get("paise", 0)),
                "gst_liability_paise": int(m.get("output_gst", {}).get("paise", 0)),
                "refunds_total_paise": int(m.get("refunds", {}).get("confirmed_paise", 0)),
                "refunds_count": int(ref_cnt or 0),
                "pending_or_failed_count": int(pend_failed_cnt or 0),
                "pending_settlement_paise": int(set_pend_paise or 0),
                "detailed": m,
            },
            "open_exceptions": [
                {
                    "id": e["exception_id"],
                    "exception_type": e["type"],
                    "severity": e["severity"],
                    "order_id": e["order_id"],
                    "doc_number": e["doc_number"],
                    "summary": e["cause"],
                    "created_at_utc": e["created_at"],
                }
                for e in raw.get("requires_attention", [])
            ],
            "recent_orders": recent,
            "gateway_health": {
                "provider": "Razorpay",
                "mode": mode,
                "key_configured": bool(key_id and key_secret),
                "key_prefix": (key_id[:12] + "…") if key_id else None,
                "webhook_configured": bool(wh_secret),
            },
        }
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 2. ORDERS REGISTER, CSV EXPORT, DETAIL & RAZORPAY VERIFICATION
# ---------------------------------------------------------------------------

def _query_orders(
    conn,
    q: Optional[str] = None,
    status: Optional[str] = None,
    tier: Optional[str] = None,
    region: Optional[str] = None,
    tax_treatment: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    include_test: bool = False,
) -> List[Dict[str, Any]]:
    bs.ensure_billing_schema(conn)
    rows = conn.execute(
        """
        SELECT order_id, invoice_number, user_id, email, tier, billing_cycle, duration_days,
               sac_code, currency, tax_type, base_paise, gst_paise, cgst_paise, sgst_paise,
               igst_paise, total_paise, billing_name, billing_country, billing_state,
               billing_address, billing_postal_code, customer_gstin, status, razorpay_payment_id,
               policy_version, created_at_utc, paid_at_utc, residence_country, ip_country,
               pricing_region, tax_treatment, validation_status, review_reason
        FROM payment_orders_invoices
        ORDER BY created_at_utc DESC
        """
    ).fetchall()

    doc_rows = conn.execute(
        "SELECT doc_id, order_id, doc_number, doc_type, pdf_state, email_state, issue_date_ist FROM billing_documents ORDER BY created_at DESC"
    ).fetchall()
    docs_by_order: Dict[str, List[Dict[str, Any]]] = {}
    for d in doc_rows:
        docs_by_order.setdefault(str(d[1]), []).append({
            "id": d[0],
            "document_number": d[2],
            "doc_type": d[3],
            "pdf_status": d[4],
            "email_status": d[5],
            "issued_at_ist": d[6],
        })

    ref_rows = conn.execute(
        "SELECT order_id, COALESCE(SUM(amount_paise), 0) FROM billing_refunds WHERE status IN ('processed', 'pending') GROUP BY order_id"
    ).fetchall()
    refunded_by_order = {str(r[0]): int(r[1] or 0) for r in ref_rows}

    q_norm = (q or "").strip().lower()
    st_norm = (status or "").strip().lower()
    tier_norm = (tier or "").strip().lower()
    reg_norm = (region or "").strip().upper()
    tax_norm = (tax_treatment or "").strip().upper()

    out: List[Dict[str, Any]] = []
    for r in rows:
        oid = str(r[0] or "")
        tier_val = str(r[4] or "")
        is_test = _is_test_order(oid, tier_val, str(r[3] or ""))
        if is_test and not include_test:
            continue
        created_str = str(r[25] or "")
        if from_date and created_str[:10] < from_date[:10]:
            continue
        if to_date and created_str[:10] > to_date[:10]:
            continue
        row_status = str(r[22] or "created").lower()
        if st_norm and st_norm != "all" and row_status != st_norm:
            continue
        if tier_norm and tier_norm != "all" and tier_val.lower() != tier_norm:
            continue
        row_region = str(r[29] or ("IN" if str(r[17] or "IN").upper() in ("IN", "INDIA") else "INTL")).upper()
        if reg_norm and reg_norm != "ALL" and row_region != reg_norm:
            continue
        row_tax = str(r[30] or r[9] or "").upper()
        if tax_norm and tax_norm != "ALL" and tax_norm not in row_tax:
            continue

        linked_docs = docs_by_order.get(oid, [])
        primary_inv = next((d for d in linked_docs if d["doc_type"] != "credit_note"), None)
        inv_no = (primary_inv["document_number"] if primary_inv else None) or r[1]

        if q_norm:
            hay = " ".join([
                oid, str(inv_no or ""), str(r[3] or ""), str(r[16] or ""),
                str(r[23] or ""), str(r[21] or ""), str(r[18] or ""),
            ]).lower()
            if q_norm not in hay:
                continue

        total_p = int(r[15] or 0)
        ref_p = refunded_by_order.get(oid, 0)
        out.append({
            "order_id": oid,
            "invoice_number": inv_no,
            "primary_doc_id": primary_inv["id"] if primary_inv else None,
            "user_id": r[2],
            "email": r[3],
            "tier": tier_val,
            "billing_cycle": r[5],
            "duration_days": int(r[6] or 30),
            "sac_code": r[7],
            "currency": r[8] or "INR",
            "tax_type": r[9],
            "base_paise": int(r[10] or 0),
            "gst_paise": int(r[11] or 0),
            "cgst_paise": int(r[12] or 0),
            "sgst_paise": int(r[13] or 0),
            "igst_paise": int(r[14] or 0),
            "total_paise": total_p,
            "refunded_paise": ref_p,
            "net_paise": max(0, total_p - ref_p),
            "billing_name": r[16],
            "billing_country": r[17],
            "billing_state": r[18],
            "billing_address": r[19],
            "billing_postal_code": r[20],
            "customer_gstin": r[21],
            "status": row_status,
            "razorpay_payment_id": r[23],
            "policy_version": r[24],
            "created_at_utc": created_str,
            "paid_at_utc": str(r[26] or "") if r[26] else None,
            "residence_country": r[27],
            "ip_country": r[28],
            "pricing_region": row_region,
            "tax_treatment": row_tax,
            "validation_status": r[31] or "verified",
            "review_reason": r[32],
            "is_test": is_test,
            "documents": linked_docs,
        })
    return out


@router.get("/orders")
def api_billing_orders(
    request: Request,
    q: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    tier: Optional[str] = Query(None),
    region: Optional[str] = Query(None),
    tax_treatment: Optional[str] = Query(None),
    from_date: Optional[str] = Query(None),
    to_date: Optional[str] = Query(None),
    include_test: bool = Query(False),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=200),
):
    _require_billing_admin(request)
    conn = get_db()
    try:
        items = _query_orders(conn, q, status, tier, region, tax_treatment, from_date, to_date, include_test)
        total = len(items)
        start = (page - 1) * page_size
        return {
            "items": items[start : start + page_size],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }
    finally:
        conn.close()


@router.get("/orders/export")
def api_billing_orders_export(
    request: Request,
    q: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    tier: Optional[str] = Query(None),
    region: Optional[str] = Query(None),
    tax_treatment: Optional[str] = Query(None),
    from_date: Optional[str] = Query(None),
    to_date: Optional[str] = Query(None),
    include_test: bool = Query(False),
):
    _require_billing_admin(request)
    conn = get_db()
    try:
        items = _query_orders(conn, q, status, tier, region, tax_treatment, from_date, to_date, include_test)
        headers = [
            "order_id", "invoice_number", "created_at_utc", "paid_at_utc", "status",
            "billing_name", "email", "tier", "billing_cycle", "pricing_region",
            "billing_country", "billing_state", "billing_address", "customer_gstin", "sac_code",
            "tax_treatment", "base_inr", "cgst_inr", "sgst_inr", "igst_inr",
            "total_inr", "refunded_inr", "razorpay_payment_id", "validation_status",
        ]
        rows = [
            [
                o["order_id"], o["invoice_number"], o["created_at_utc"], o["paid_at_utc"], o["status"],
                o["billing_name"], o["email"], o["tier"], o["billing_cycle"], o["pricing_region"],
                o["billing_country"], o["billing_state"], o["billing_address"], o["customer_gstin"], o["sac_code"],
                o["tax_treatment"], bs._paise_to_inr(o["base_paise"]), bs._paise_to_inr(o["cgst_paise"]),
                bs._paise_to_inr(o["sgst_paise"]), bs._paise_to_inr(o["igst_paise"]),
                bs._paise_to_inr(o["total_paise"]), bs._paise_to_inr(o["refunded_paise"]),
                o["razorpay_payment_id"], o["validation_status"],
            ]
            for o in items
        ]
        return _csv_response(headers, rows, f"fmm_billing_orders_{datetime.now(timezone.utc).strftime('%Y%m%d')}.csv")
    finally:
        conn.close()


@router.get("/orders/{order_id}")
def api_billing_order_detail(order_id: str, request: Request):
    _require_billing_admin(request)
    conn = get_db()
    try:
        items = _query_orders(conn, include_test=True)
        order = next((o for o in items if o["order_id"] == order_id), None)
        if not order:
            raise HTTPException(status_code=404, detail="Order not found.")

        attempts = conn.execute(
            """
            SELECT attempt_id, provider_payment_id, method, status, amount_paise, failure_reason, created_at
            FROM billing_payment_attempts WHERE order_id = ? ORDER BY created_at DESC
            """,
            (order_id,),
        ).fetchall()
        refunds = conn.execute(
            """
            SELECT refund_id, credit_note_number, refund_kind, amount_paise,
                   base_adj_paise, cgst_adj_paise, sgst_adj_paise, igst_adj_paise,
                   reason, provider_refund_id, status, actor, created_at
            FROM billing_refunds WHERE order_id = ? ORDER BY created_at DESC
            """,
            (order_id,),
        ).fetchall()
        exceptions = conn.execute(
            """
            SELECT exception_id, exception_type, severity, status, cause, resolution_reason, created_at
            FROM billing_exceptions WHERE order_id = ? ORDER BY created_at DESC
            """,
            (order_id,),
        ).fetchall()
        bal = bs.get_refundable_balance(conn, order_id)
        refundable = {
            "total_paise": bal["original_paise"],
            "refunded_or_pending_paise": bal["confirmed_refunded_paise"] + bal["pending_refunded_paise"],
            "refundable_paise": bal["available_paise"],
        }
        return {
            "order": order,
            "refundable": refundable,
            "attempts": [
                {
                    "id": a[0], "razorpay_payment_id": a[1], "method": a[2], "status": a[3],
                    "amount_paise": int(a[4] or 0), "failure_description": a[5], "created_at_utc": str(a[6] or ""),
                }
                for a in attempts
            ],
            "refunds": [
                {
                    "id": r[0], "credit_note_number": r[1], "refund_type": r[2],
                    "refund_amount_paise": int(r[3] or 0), "taxable_reversal_paise": int(r[4] or 0),
                    "cgst_reversal_paise": int(r[5] or 0), "sgst_reversal_paise": int(r[6] or 0),
                    "igst_reversal_paise": int(r[7] or 0), "reason": r[8], "gateway_refund_id": r[9],
                    "status": r[10], "created_by": r[11], "created_at_utc": str(r[12] or ""),
                }
                for r in refunds
            ],
            "exceptions": [
                {
                    "id": e[0], "exception_type": e[1], "severity": e[2], "status": e[3],
                    "summary": e[4], "resolution_note": e[5], "created_at_utc": str(e[6] or ""),
                }
                for e in exceptions
            ],
        }
    finally:
        conn.close()


@router.post("/orders/{order_id}/verify-razorpay")
def api_billing_verify_razorpay(order_id: str, request: Request):
    user = _require_billing_admin(request)
    from razorpay_service import fetch_payment_details

    conn = get_db()
    try:
        bs.ensure_billing_schema(conn)
        row = conn.execute(
            "SELECT order_id, status, razorpay_payment_id, total_paise, currency FROM payment_orders_invoices WHERE order_id = ?",
            (order_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Order not found.")
        status_before = str(row[1] or "created")
        pay_id = str(row[2] or "").strip()
        rzp_info = None
        if pay_id and not pay_id.startswith("pay_qa_"):
            try:
                rzp_info = fetch_payment_details(pay_id)
            except Exception:
                rzp_info = None

        doc_issued = None
        if status_before == "paid" or (rzp_info and rzp_info.get("status") == "captured"):
            if status_before != "paid":
                conn.execute(
                    "UPDATE payment_orders_invoices SET status = 'paid', paid_at_utc = COALESCE(paid_at_utc, CURRENT_TIMESTAMP) WHERE order_id = ?",
                    (order_id,),
                )
            doc_raw = bs.issue_or_get_invoice_document(conn, order_id, actor=_actor_email(user))
            doc_issued = {
                "id": doc_raw.get("doc_id"),
                "document_number": doc_raw.get("doc_number"),
                "doc_type": doc_raw.get("doc_type"),
                "pdf_sha256": doc_raw.get("pdf_sha256"),
            }
        bs.record_billing_audit(
            conn,
            actor=_actor_email(user),
            action="verify_razorpay",
            entity_type="order",
            entity_id=order_id,
            reason="Admin canonical Razorpay verification",
            before_obj={"status": status_before},
            after_obj={"rzp_status": (rzp_info or {}).get("status"), "document_number": (doc_issued or {}).get("document_number")},
        )
        conn.commit()
        return {
            "status": "ok",
            "order_id": order_id,
            "local_status": "paid" if doc_issued else status_before,
            "razorpay_payment": {
                "id": rzp_info.get("id"),
                "status": rzp_info.get("status"),
                "amount": rzp_info.get("amount"),
                "currency": rzp_info.get("currency"),
                "method": rzp_info.get("method"),
            } if rzp_info else None,
            "document": doc_issued,
        }
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 3. INVOICES & CREDIT NOTES REGISTER, PDF DOWNLOAD, REGENERATE, RESEND, BULK ZIP
# ---------------------------------------------------------------------------

@router.get("/invoices")
def api_billing_invoices(
    request: Request,
    doc_type: Optional[str] = Query(None),
    fy: Optional[str] = Query(None),
    month: Optional[int] = Query(None, ge=1, le=12),
    year: Optional[int] = Query(None, ge=2020, le=2100),
    q: Optional[str] = Query(None),
    include_test: bool = Query(False),
):
    _require_billing_admin(request)
    conn = get_db()
    try:
        bs.ensure_billing_schema(conn)
        rows = conn.execute(
            """
            SELECT doc_id, doc_number, doc_type, financial_year, order_id, linked_invoice_number,
                   issue_date_ist, snapshot_json, pdf_state, pdf_sha256, email_state, created_at
            FROM billing_documents
            ORDER BY created_at DESC
            """
        ).fetchall()
        q_norm = (q or "").strip().lower()
        dt_norm = (doc_type or "").strip().upper()
        fy_norm = (fy or "").strip()
        avail_years = {bs.now_ist().year}
        items = []
        for r in rows:
            oid = str(r[4] or "")
            is_t = _is_test_order(oid)
            if is_t and not include_test:
                continue
            issue_str = str(r[6] or "")
            if len(issue_str) >= 4 and issue_str[:4].isdigit():
                avail_years.add(int(issue_str[:4]))
            if year and (len(issue_str) < 4 or issue_str[:4] != f"{year:04d}"):
                continue
            if month and (len(issue_str) < 7 or issue_str[5:7] != f"{month:02d}"):
                continue
            snap = json.loads(r[7] or "{}")
            raw_dt = str(r[2] or "invoice").lower()
            if raw_dt == "credit_note":
                norm_dt = "CREDIT_NOTE"
            elif "EXPORT" in str(snap.get("tax_type") or "").upper() or "EXPORT" in str(snap.get("tax_treatment") or "").upper():
                norm_dt = "EXPORT_INVOICE"
            else:
                norm_dt = "TAX_INVOICE"

            if dt_norm and dt_norm != "ALL" and norm_dt != dt_norm:
                continue
            if fy_norm and fy_norm != "ALL" and str(r[3] or "") != fy_norm:
                continue
            cust_name = snap.get("customer_name") or snap.get("billing_name") or ""
            cust_email = snap.get("customer_email") or snap.get("email") or ""
            cust_gstin = snap.get("customer_gstin") or ""
            if q_norm:
                hay = " ".join([str(r[1] or ""), oid, str(cust_name), str(cust_email), str(cust_gstin)]).lower()
                if q_norm not in hay:
                    continue
            items.append({
                "id": r[0],
                "document_number": r[1],
                "doc_type": norm_dt,
                "fy_code": r[3],
                "order_id": oid,
                "linked_invoice_number": r[5],
                "issued_at_ist": r[6],
                "customer_name": cust_name,
                "customer_email": cust_email,
                "customer_country": snap.get("customer_country") or snap.get("billing_country") or "IN",
                "customer_state": snap.get("customer_state") or snap.get("billing_state") or "",
                "customer_gstin": cust_gstin,
                "sac_code": snap.get("sac_code") or "998439",
                "gst_rate_pct": float(snap.get("gst_rate_pct") if snap.get("gst_rate_pct") is not None else 18),
                "tax_treatment": snap.get("tax_treatment") or snap.get("tax_type") or "",
                "base_paise": int(snap.get("base_paise") or 0),
                "cgst_paise": int(snap.get("cgst_paise") or 0),
                "sgst_paise": int(snap.get("sgst_paise") or 0),
                "igst_paise": int(snap.get("igst_paise") or 0),
                "total_paise": int(snap.get("total_paise") or 0),
                "pdf_status": r[8],
                "pdf_sha256": r[9],
                "email_status": r[10],
                "is_test": is_t,
                "created_at_utc": str(r[11] or ""),
            })
        return {"items": items, "total": len(items), "available_years": sorted(avail_years, reverse=True)}
    finally:
        conn.close()


@router.get("/documents/{doc_id}/pdf")
def api_billing_document_pdf(doc_id: str, request: Request, inline: bool = Query(False)):
    _require_billing_admin(request)
    conn = get_db()
    try:
        bs.ensure_billing_schema(conn)
        row = conn.execute(
            "SELECT doc_number, doc_type, snapshot_json, pdf_b64 FROM billing_documents WHERE doc_id = ?",
            (doc_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Billing document not found.")
        if row[3]:
            pdf_bytes = base64.b64decode(row[3])
        else:
            snap = json.loads(row[2] or "{}")
            pdf_bytes = bs.render_invoice_or_credit_note_pdf(snap, doc_type=row[1])
        safe_name = str(row[0] or doc_id).replace("/", "-") + ".pdf"
        disp = "inline" if inline else "attachment"
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'{disp}; filename="{safe_name}"',
                "Cache-Control": "private, no-store, max-age=0",
            },
        )
    finally:
        conn.close()


@router.post("/documents/{doc_id}/regenerate-pdf")
def api_billing_regenerate_pdf(doc_id: str, request: Request):
    user = _require_billing_admin(request)
    conn = get_db()
    try:
        bs.ensure_billing_schema(conn)
        res = bs.regenerate_missing_pdf(conn, doc_id, actor=_actor_email(user))
        conn.commit()
        return {
            "id": res.get("doc_id"),
            "document_number": res.get("doc_number"),
            "pdf_sha256": res.get("pdf_sha256"),
            "pdf_state": res.get("pdf_state"),
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    finally:
        conn.close()


@router.post("/documents/{doc_id}/resend-email")
def api_billing_resend_email(doc_id: str, request: Request):
    user = _require_billing_admin(request)
    from email_service import send_payment_receipt

    conn = get_db()
    try:
        bs.ensure_billing_schema(conn)
        row = conn.execute(
            "SELECT doc_id, doc_number, doc_type, order_id, snapshot_json, pdf_b64 FROM billing_documents WHERE doc_id = ?",
            (doc_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Billing document not found.")
        snap = json.loads(row[4] or "{}")
        pdf_bytes = base64.b64decode(row[5]) if row[5] else bs.render_invoice_or_credit_note_pdf(snap, doc_type=row[2])
        to_email = snap.get("customer_email") or snap.get("email")
        if not to_email:
            raise HTTPException(status_code=400, detail="Document has no customer email address.")

        total_p = int(snap.get("total_paise") or 0)
        inv_payload = {
            "invoice_number": row[1],
            "invoice_date": snap.get("issue_date_ist", ""),
            "order_id": row[3] or "",
            "payment_id": snap.get("payment_id", ""),
            "valid_from": snap.get("valid_from", ""),
            "valid_until": snap.get("valid_until", ""),
            "sac_code": snap.get("sac_code", "998439"),
            "gst_rate_pct": snap.get("gst_rate_pct", 18),
            "tax_type": snap.get("tax_type") or "CGST+SGST",
            "base_inr": bs._paise_to_inr(int(snap.get("base_paise", 0))),
            "gst_inr": bs._paise_to_inr(int(snap.get("cgst_paise", 0)) + int(snap.get("sgst_paise", 0)) + int(snap.get("igst_paise", 0))),
            "cgst_inr": bs._paise_to_inr(int(snap.get("cgst_paise", 0))),
            "sgst_inr": bs._paise_to_inr(int(snap.get("sgst_paise", 0))),
            "igst_inr": bs._paise_to_inr(int(snap.get("igst_paise", 0))),
            "total_inr": bs._paise_to_inr(total_p),
            "place_of_supply": f"{snap.get('customer_state', '')}, {snap.get('customer_country', '')}",
            "billing_address": snap.get("customer_address", ""),
            "customer_gstin": snap.get("customer_gstin", ""),
            "supplier_legal_name": snap.get("supplier_legal_name"),
            "supplier_address": snap.get("supplier_address"),
            "supplier_gstin": snap.get("supplier_gstin"),
            "pdf_bytes_override": pdf_bytes,
        }
        sent_ok = False
        err_msg = None
        try:
            sent_ok = bool(
                send_payment_receipt(
                    to_email,
                    snap.get("customer_name") or "Scholar",
                    snap.get("plan_description") or "Archive Membership",
                    bs._paise_to_inr(total_p),
                    invoice_data=inv_payload,
                )
            )
        except Exception as e:
            err_msg = str(e)

        email_status = "sent" if sent_ok else "failed"
        log_id = f"eml_{uuid.uuid4().hex[:12]}"
        conn.execute(
            """
            INSERT INTO billing_email_logs (log_id, order_id, doc_number, email_type, recipient_email, status, error_message, actor)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (log_id, row[3], row[1], row[2], to_email, email_status, err_msg, _actor_email(user)),
        )
        conn.execute(
            "UPDATE billing_documents SET email_state = ?, last_emailed_to = ?, last_emailed_at = CURRENT_TIMESTAMP WHERE doc_id = ?",
            (email_status, to_email, doc_id),
        )
        bs.record_billing_audit(
            conn,
            actor=_actor_email(user),
            action="resend_document_email",
            entity_type="billing_document",
            entity_id=doc_id,
            reason=f"Resent {row[1]} to {to_email}",
            after_obj={"recipient": to_email, "status": email_status, "error": err_msg},
        )
        conn.commit()
        return {"status": email_status, "document_id": doc_id, "recipient": to_email, "log_id": log_id, "error": err_msg}
    finally:
        conn.close()


@router.post("/invoices/bulk-zip")
def api_billing_invoices_bulk_zip(request: Request, payload: Optional[BulkZipRequest] = Body(default=None)):
    _require_billing_admin(request)
    conn = get_db()
    try:
        bs.ensure_billing_schema(conn)
        rows = conn.execute(
            "SELECT doc_id, doc_number, doc_type, financial_year, issue_date_ist, snapshot_json, pdf_b64 FROM billing_documents ORDER BY created_at DESC"
        ).fetchall()
        zbuf = io.BytesIO()
        count = 0
        with zipfile.ZipFile(zbuf, "w", zipfile.ZIP_DEFLATED) as zf:
            for r in rows:
                if payload and payload.doc_ids and r[0] not in payload.doc_ids:
                    continue
                if payload and payload.fy_code and payload.fy_code != "ALL" and r[3] != payload.fy_code:
                    continue
                issue_str = str(r[4] or "")
                if payload and not payload.doc_ids:
                    if payload.year and (len(issue_str) < 4 or issue_str[:4] != f"{payload.year:04d}"):
                        continue
                    if payload.month and (len(issue_str) < 7 or issue_str[5:7] != f"{payload.month:02d}"):
                        continue
                snap = json.loads(r[5] or "{}")
                if payload and not payload.doc_ids and payload.doc_type and payload.doc_type != "ALL":
                    raw_dt = str(r[2] or "invoice").lower()
                    norm_dt = "CREDIT_NOTE" if raw_dt == "credit_note" else ("EXPORT_INVOICE" if "EXPORT" in str(snap.get("tax_type") or "").upper() else "TAX_INVOICE")
                    if norm_dt != payload.doc_type:
                        continue
                pdf_b = base64.b64decode(r[6]) if r[6] else bs.render_invoice_or_credit_note_pdf(snap, doc_type=r[2])
                safe_fn = str(r[1] or r[0]).replace("/", "-") + ".pdf"
                zf.writestr(safe_fn, pdf_b)
                count += 1
        period_tag = ""
        if payload and payload.year:
            period_tag = f"_{payload.year:04d}-{payload.month:02d}" if payload.month else f"_{payload.year:04d}"
        sel_tag = "_selected" if (payload and payload.doc_ids) else ""
        return Response(
            content=zbuf.getvalue(),
            media_type="application/zip",
            headers={
                "Content-Disposition": f'attachment; filename="fmm_invoices{period_tag}{sel_tag}_{count}.zip"',
                "Cache-Control": "private, no-store, max-age=0",
            },
        )
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 4. PAYMENTS & WEBHOOKS
# ---------------------------------------------------------------------------

@router.get("/payments")
def api_billing_payments(request: Request):
    _require_billing_admin(request)
    conn = get_db()
    try:
        bs.ensure_billing_schema(conn)
        attempts = conn.execute(
            """
            SELECT attempt_id, order_id, provider_payment_id, method, status, amount_paise, failure_reason, created_at
            FROM billing_payment_attempts ORDER BY created_at DESC LIMIT 200
            """
        ).fetchall()
        webhooks = conn.execute(
            """
            SELECT event_id, event_type, order_id, payment_id, status, error_message, created_at, processed_at
            FROM billing_webhook_events ORDER BY created_at DESC LIMIT 200
            """
        ).fetchall()
        return {
            "attempts": [
                {
                    "id": a[0], "order_id": a[1], "razorpay_payment_id": a[2], "method": a[3],
                    "status": a[4], "amount_paise": int(a[5] or 0), "currency": "INR",
                    "failure_description": a[6], "created_at_utc": str(a[7] or ""),
                }
                for a in attempts
            ],
            "webhooks": [
                {
                    "event_id": w[0], "event_type": w[1], "order_id": w[2],
                    "razorpay_payment_id": w[3], "signature_valid": True,
                    "process_status": w[4], "error_message": w[5],
                    "received_at_utc": str(w[6] or ""), "processed_at_utc": str(w[7] or "") if w[7] else None,
                }
                for w in webhooks
            ],
        }
    finally:
        conn.close()


@router.get("/webhooks")
def api_billing_webhooks(request: Request):
    return {"webhooks": api_billing_payments(request)["webhooks"]}


@router.post("/webhooks/{event_id}/retry")
def api_billing_webhook_retry(event_id: str, request: Request):
    user = _require_billing_admin(request)
    conn = get_db()
    try:
        bs.ensure_billing_schema(conn)
        row = conn.execute(
            "SELECT event_id, event_type, order_id, payment_id, status FROM billing_webhook_events WHERE event_id = ?",
            (event_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Webhook event not found.")
        oid = row[2]
        doc = None
        if oid and row[1] in ("payment.captured", "order.paid"):
            doc = bs.issue_or_get_invoice_document(conn, oid, actor=_actor_email(user))
        conn.execute(
            "UPDATE billing_webhook_events SET status = 'reprocessed', attempts = attempts + 1, processed_at = CURRENT_TIMESTAMP WHERE event_id = ?",
            (row[0],),
        )
        bs.record_billing_audit(
            conn,
            actor=_actor_email(user),
            action="retry_webhook",
            entity_type="webhook",
            entity_id=row[0],
            reason="Manual webhook retry from Admin Hub",
            after_obj={"order_id": oid, "document_number": (doc or {}).get("doc_number")},
        )
        conn.commit()
        return {"status": "reprocessed", "event_id": row[0], "order_id": oid, "document": doc}
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 5. REFUNDS & CREDIT NOTES
# ---------------------------------------------------------------------------

@router.get("/refunds")
def api_billing_refunds(request: Request):
    _require_billing_admin(request)
    conn = get_db()
    try:
        bs.ensure_billing_schema(conn)
        rows = conn.execute(
            """
            SELECT r.refund_id, r.order_id, r.invoice_number, r.credit_note_number, r.refund_kind,
                   r.amount_paise, r.base_adj_paise, r.cgst_adj_paise, r.sgst_adj_paise, r.igst_adj_paise,
                   r.reason, r.provider_refund_id, r.status, r.actor, r.created_at, d.doc_id
            FROM billing_refunds r
            LEFT JOIN billing_documents d ON d.doc_number = r.credit_note_number
            ORDER BY r.created_at DESC
            """
        ).fetchall()
        return {
            "items": [
                {
                    "id": r[0], "order_id": r[1], "invoice_number": r[2],
                    "credit_note_number": r[3], "refund_type": r[4],
                    "refund_amount_paise": int(r[5] or 0), "taxable_reversal_paise": int(r[6] or 0),
                    "cgst_reversal_paise": int(r[7] or 0), "sgst_reversal_paise": int(r[8] or 0),
                    "igst_reversal_paise": int(r[9] or 0), "reason": r[10],
                    "gateway_refund_id": r[11], "status": r[12], "created_by": r[13],
                    "created_at_utc": str(r[14] or ""), "credit_note_id": r[15],
                }
                for r in rows
            ]
        }
    finally:
        conn.close()


@router.get("/orders/{order_id}/refundable")
def api_billing_order_refundable(order_id: str, request: Request):
    _require_billing_admin(request)
    conn = get_db()
    try:
        bs.ensure_billing_schema(conn)
        bal = bs.get_refundable_balance(conn, order_id)
        return {
            "order_id": order_id,
            "total_paise": bal["original_paise"],
            "refunded_or_pending_paise": bal["confirmed_refunded_paise"] + bal["pending_refunded_paise"],
            "refundable_paise": bal["available_paise"],
            "order_status": bal["order_status"],
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    finally:
        conn.close()


@router.post("/refunds")
def api_billing_create_refund(payload: RefundCreateRequest, request: Request):
    user = _require_billing_admin(request)
    conn = get_db()
    try:
        bs.ensure_billing_schema(conn)
        rkind = "commercial_adjustment" if payload.refund_type == "commercial_adjustment" else "gst_credit_note"
        res = bs.initiate_refund(
            conn,
            order_id=payload.order_id,
            amount_paise=payload.refund_amount_paise,
            reason=payload.reason,
            actor=_actor_email(user),
            refund_kind=rkind,
            revoke_access=payload.revoke_access,
            execute_gateway=payload.execute_gateway_refund,
        )
        conn.commit()
        cn_id = None
        if res.get("credit_note_number"):
            drow = conn.execute("SELECT doc_id FROM billing_documents WHERE doc_number = ? LIMIT 1", (res["credit_note_number"],)).fetchone()
            cn_id = drow[0] if drow else None
        return {
            "refund_id": res.get("refund_id"),
            "order_id": res.get("order_id"),
            "refund_type": rkind,
            "credit_note_id": cn_id,
            "credit_note_number": res.get("credit_note_number"),
            "refund_amount_paise": res.get("amount_paise"),
            "taxable_reversal_paise": res.get("base_adj_paise"),
            "cgst_reversal_paise": res.get("cgst_adj_paise"),
            "sgst_reversal_paise": res.get("sgst_adj_paise"),
            "igst_reversal_paise": res.get("igst_adj_paise"),
            "status": res.get("status"),
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 6. SETTLEMENTS & RECONCILIATION
# ---------------------------------------------------------------------------

@router.get("/settlements")
def api_billing_settlements(request: Request):
    _require_billing_admin(request)
    conn = get_db()
    try:
        bs.ensure_billing_schema(conn)
        rows = conn.execute(
            """
            SELECT settlement_id, utr, settlement_date, gross_paise, fee_paise, fee_tax_paise,
                   adjustment_paise, net_paise, status, reconciled_by, reconciled_at,
                   reconciliation_note, created_at
            FROM billing_settlements ORDER BY created_at DESC
            """
        ).fetchall()
        items_rows = conn.execute(
            "SELECT item_id, settlement_id, order_id, payment_id, gross_paise, fee_paise, fee_tax_paise, net_paise FROM billing_settlement_items"
        ).fetchall()
        by_s: Dict[str, List[Dict[str, Any]]] = {}
        for it in items_rows:
            by_s.setdefault(str(it[1]), []).append({
                "id": it[0], "order_id": it[2], "razorpay_payment_id": it[3],
                "gross_paise": int(it[4] or 0), "fee_paise": int(it[5] or 0),
                "fee_tax_paise": int(it[6] or 0), "net_paise": int(it[7] or 0),
            })
        return {
            "items": [
                {
                    "id": r[0], "utr": r[1], "settlement_date": r[2],
                    "gross_paise": int(r[3] or 0), "gateway_fee_paise": int(r[4] or 0),
                    "gateway_fee_tax_paise": int(r[5] or 0), "refund_deductions_paise": int(r[6] or 0),
                    "net_settled_paise": int(r[7] or 0), "bank_status": r[8],
                    "reconciled_by": r[9], "reconciled_at_utc": str(r[10] or "") if r[10] else None,
                    "notes": r[11], "created_at_utc": str(r[12] or ""),
                    "line_items": by_s.get(str(r[0]), []),
                }
                for r in rows
            ]
        }
    finally:
        conn.close()


@router.post("/settlements")
def api_billing_create_settlement(payload: SettlementCreateRequest, request: Request):
    user = _require_billing_admin(request)
    conn = get_db()
    try:
        bs.ensure_billing_schema(conn)
        sid = (payload.settlement_id or f"setl_{uuid.uuid4().hex[:12]}").strip()
        sdate = (payload.settlement_date or datetime.now(bs.IST).strftime("%Y-%m-%d")).strip()
        expected_net = payload.gross_paise - payload.gateway_fee_paise - payload.gateway_fee_tax_paise - payload.refund_deductions_paise
        net_val = payload.net_settled_paise if payload.net_settled_paise else expected_net
        conn.execute(
            """
            INSERT INTO billing_settlements (
                settlement_id, utr, settlement_date, gross_paise, fee_paise, fee_tax_paise,
                adjustment_paise, net_paise, status, reconciliation_note, source_module
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'archives')
            """,
            (
                sid, payload.utr, sdate, payload.gross_paise, payload.gateway_fee_paise,
                payload.gateway_fee_tax_paise, payload.refund_deductions_paise,
                net_val, payload.bank_status or "awaiting_settlement", payload.notes,
            ),
        )
        for it in (payload.items or []):
            conn.execute(
                """
                INSERT INTO billing_settlement_items (
                    item_id, settlement_id, order_id, payment_id, gross_paise, fee_paise, fee_tax_paise, net_paise
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    f"sli_{uuid.uuid4().hex[:12]}", sid, it.order_id, it.razorpay_payment_id,
                    it.gross_paise, it.fee_paise, it.fee_tax_paise, it.net_paise,
                ),
            )
        bs.record_billing_audit(
            conn,
            actor=_actor_email(user),
            action="create_settlement",
            entity_type="settlement",
            entity_id=sid,
            reason=payload.notes or "Settlement recorded in Admin Hub",
            after_obj={"utr": payload.utr, "net_settled_paise": net_val, "fee_paise": payload.gateway_fee_paise, "fee_tax_paise": payload.gateway_fee_tax_paise},
        )
        conn.commit()
        return {"status": "created", "settlement_id": sid, "net_settled_paise": net_val}
    finally:
        conn.close()


@router.post("/settlements/{settlement_id}/reconcile")
def api_billing_reconcile_settlement(settlement_id: str, payload: SettlementReconcileRequest, request: Request):
    user = _require_billing_admin(request)
    conn = get_db()
    try:
        bs.ensure_billing_schema(conn)
        row = conn.execute("SELECT settlement_id, status, utr FROM billing_settlements WHERE settlement_id = ?", (settlement_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Settlement not found.")
        conn.execute(
            """
            UPDATE billing_settlements
            SET status = ?, utr = COALESCE(NULLIF(?, ''), utr),
                bank_credit_date = COALESCE(?, bank_credit_date),
                bank_credit_paise = COALESCE(?, bank_credit_paise),
                reconciliation_note = COALESCE(?, reconciliation_note),
                reconciled_by = ?, reconciled_at = CURRENT_TIMESTAMP
            WHERE settlement_id = ?
            """,
            (
                payload.bank_status or "reconciled",
                payload.utr or "",
                payload.bank_credit_date,
                payload.bank_credit_paise,
                payload.notes,
                _actor_email(user),
                settlement_id,
            ),
        )
        bs.record_billing_audit(
            conn,
            actor=_actor_email(user),
            action="reconcile_settlement",
            entity_type="settlement",
            entity_id=settlement_id,
            reason=payload.notes or "Manual bank reconciliation",
            before_obj={"status": row[1], "utr": row[2]},
            after_obj={"status": payload.bank_status, "utr": payload.utr or row[2]},
        )
        conn.commit()
        return {"status": payload.bank_status, "settlement_id": settlement_id, "reconciled_by": _actor_email(user)}
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 7. REPORTS & MONTHLY ACCOUNTS EXPORT PACK (ZIP)
# ---------------------------------------------------------------------------

@router.get("/reports")
def api_billing_reports(
    request: Request,
    fy: Optional[str] = Query(None),
    from_date: Optional[str] = Query(None),
    to_date: Optional[str] = Query(None),
    include_test: bool = Query(False),
):
    _require_billing_admin(request)
    conn = get_db()
    try:
        bs.ensure_billing_schema(conn)
        orders = _query_orders(conn, from_date=from_date, to_date=to_date, include_test=include_test)
        paid = [o for o in orders if o["status"] == "paid"]

        gst_summary = {
            "taxable_paise": sum(o["base_paise"] for o in paid),
            "cgst_paise": sum(o["cgst_paise"] for o in paid),
            "sgst_paise": sum(o["sgst_paise"] for o in paid),
            "igst_paise": sum(o["igst_paise"] for o in paid),
            "total_gst_paise": sum(o["gst_paise"] for o in paid),
            "gross_paise": sum(o["total_paise"] for o in paid),
            "paid_orders_count": len(paid),
        }

        state_map: Dict[str, Dict[str, Any]] = {}
        for o in paid:
            st = o["billing_state"] or o["billing_country"] or "Unknown"
            seg = "B2B" if o["customer_gstin"] else "B2C"
            key = f"{st}|{seg}"
            entry = state_map.setdefault(key, {
                "state": st, "country": o["billing_country"] or "IN", "segment": seg,
                "orders": 0, "base_paise": 0, "cgst_paise": 0, "sgst_paise": 0, "igst_paise": 0, "total_paise": 0,
            })
            entry["orders"] += 1
            entry["base_paise"] += o["base_paise"]
            entry["cgst_paise"] += o["cgst_paise"]
            entry["sgst_paise"] += o["sgst_paise"]
            entry["igst_paise"] += o["igst_paise"]
            entry["total_paise"] += o["total_paise"]

        plan_map: Dict[str, Dict[str, Any]] = {}
        for o in paid:
            k = f"{o['tier']}|{o['billing_cycle']}"
            entry = plan_map.setdefault(k, {"tier": o["tier"], "billing_cycle": o["billing_cycle"], "orders": 0, "base_paise": 0, "total_paise": 0})
            entry["orders"] += 1
            entry["base_paise"] += o["base_paise"]
            entry["total_paise"] += o["total_paise"]

        intl_orders = [o for o in paid if o["pricing_region"] == "INTL"]

        ref_rows = conn.execute(
            "SELECT refund_kind, COUNT(*), COALESCE(SUM(amount_paise), 0), COALESCE(SUM(cgst_adj_paise + sgst_adj_paise + igst_adj_paise), 0) FROM billing_refunds WHERE status = 'processed' GROUP BY refund_kind"
        ).fetchall()
        refunds_summary = [
            {"refund_type": r[0], "count": int(r[1] or 0), "amount_paise": int(r[2] or 0), "gst_reversal_paise": int(r[3] or 0)}
            for r in ref_rows
        ]

        setl_row = conn.execute(
            "SELECT COUNT(*), COALESCE(SUM(gross_paise), 0), COALESCE(SUM(fee_paise), 0), COALESCE(SUM(fee_tax_paise), 0), COALESCE(SUM(net_paise), 0) FROM billing_settlements"
        ).fetchone()
        settlements_summary = {
            "count": int(setl_row[0] or 0),
            "gross_paise": int(setl_row[1] or 0),
            "gateway_fee_paise": int(setl_row[2] or 0),
            "gateway_fee_tax_paise": int(setl_row[3] or 0),
            "net_settled_paise": int(setl_row[4] or 0),
        }

        return {
            "gst_summary": gst_summary,
            "state_wise": list(state_map.values()),
            "by_membership_cycle": list(plan_map.values()),
            "international_orders": intl_orders,
            "refunds_summary": refunds_summary,
            "settlements_summary": settlements_summary,
        }
    finally:
        conn.close()


@router.post("/exports/monthly")
def api_billing_create_monthly_export(request: Request, payload: Optional[MonthlyExportRequest] = Body(default=None)):
    user = _require_billing_admin(request)
    conn = get_db()
    try:
        bs.ensure_billing_schema(conn)
        p = payload or MonthlyExportRequest()
        job = bs.build_monthly_accounts_export_zip(
            conn,
            actor=_actor_email(user),
            period_label=p.month,
            components=p.components,
        )
        conn.commit()
        manifest = job.get("manifest") or {}
        manifest["documents_count"] = int((manifest.get("counts") or {}).get("pdfs_included", 0))
        return {
            "export_id": job["export_id"],
            "download_url": f"/api/admin/billing/exports/{job['export_id']}/download",
            "expires_at_utc": job.get("expires_at"),
            "manifest": manifest,
        }
    finally:
        conn.close()


@router.get("/exports/{export_id}/download")
def api_billing_download_export(export_id: str, request: Request):
    _require_billing_admin(request)
    conn = get_db()
    try:
        bs.ensure_billing_schema(conn)
        row = conn.execute(
            "SELECT export_id, zip_b64, expires_at, status FROM billing_export_jobs WHERE export_id = ?",
            (export_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Export pack not found.")
        exp_val = row[2]
        if exp_val:
            try:
                if isinstance(exp_val, datetime):
                    exp_dt = exp_val if exp_val.tzinfo else exp_val.replace(tzinfo=timezone.utc)
                else:
                    exp_dt = datetime.fromisoformat(str(exp_val).replace("Z", "+00:00"))
                    if exp_dt.tzinfo is None:
                        exp_dt = exp_dt.replace(tzinfo=timezone.utc)
                if datetime.now(timezone.utc) > exp_dt:
                    raise HTTPException(status_code=410, detail="Export download link has expired. Please generate a fresh export pack.")
            except HTTPException:
                raise
            except Exception:
                pass
        zip_bytes = base64.b64decode(row[1])
        return Response(
            content=zip_bytes,
            media_type="application/zip",
            headers={
                "Content-Disposition": f'attachment; filename="fmm_monthly_accounts_{export_id}.zip"',
                "Cache-Control": "private, no-store, max-age=0",
            },
        )
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 8. SETTINGS — ADMIN-EDITABLE SUPPLIER GSTIN, SAC CODE, GST %, NUMBERING, LUT, CA
# ---------------------------------------------------------------------------

@router.get("/settings")
def api_billing_get_settings(request: Request):
    _require_billing_admin(request)
    conn = get_db()
    try:
        bs.ensure_billing_schema(conn)
        active = _normalize_settings_for_ui(bs.get_active_billing_settings(conn))
        rows = conn.execute(
            "SELECT version_id, effective_from, settings_json, updated_by, reason, created_at FROM billing_settings_versions ORDER BY created_at DESC LIMIT 20"
        ).fetchall()
        history = []
        total_v = len(rows)
        for idx, h in enumerate(rows):
            sj = json.loads(h[2] or "{}")
            history.append({
                "id": h[0],
                "version_no": total_v - idx,
                "effective_from_date": h[1],
                "legal_name": sj.get("legal_name"),
                "supplier_gstin": sj.get("supplier_gstin"),
                "sac_code": sj.get("sac_code"),
                "gst_rate_pct": float(sj.get("gst_rate_pct") if sj.get("gst_rate_pct") is not None else 18),
                "invoice_prefix": sj.get("invoice_prefix"),
                "credit_note_prefix": sj.get("credit_note_prefix"),
                "updated_by": h[3],
                "change_reason": h[4],
                "created_at_utc": str(h[5] or ""),
            })
        active["version_no"] = total_v
        fy = bs.get_ist_fy_code()
        inv_prev = bs.preview_next_number(conn, "invoice", active)
        cn_prev = bs.preview_next_number(conn, "credit_note", active)
        inv_prev["preview_number"] = inv_prev["next_number"]
        inv_prev["fy_code"] = inv_prev["financial_year"]
        cn_prev["preview_number"] = cn_prev["next_number"]
        cn_prev["fy_code"] = cn_prev["financial_year"]
        return {
            "settings": active,
            "current_fy": fy,
            "preview_next_invoice": inv_prev,
            "preview_next_credit_note": cn_prev,
            "history": history,
        }
    finally:
        conn.close()


@router.post("/settings/preview-numbering")
def api_billing_preview_numbering(payload: NumberingPreviewRequest, request: Request):
    _require_billing_admin(request)
    conn = get_db()
    try:
        bs.ensure_billing_schema(conn)
        active = bs.get_active_billing_settings(conn)
        custom = dict(active)
        if payload.invoice_prefix is not None:
            custom["invoice_prefix"] = payload.invoice_prefix
        if payload.credit_note_prefix is not None:
            custom["credit_note_prefix"] = payload.credit_note_prefix
        if payload.separator is not None:
            custom["separator"] = payload.separator
        pad = payload.seq_padding if payload.seq_padding is not None else payload.sequence_padding
        if pad is not None:
            custom["seq_padding"] = pad
        if payload.starting_number is not None:
            custom["starting_number"] = payload.starting_number
        issue_dt = None
        if payload.as_of_date_ist:
            issue_dt = datetime.fromisoformat(payload.as_of_date_ist[:10] + "T12:00:00+05:30").astimezone(timezone.utc)
        dt_norm = "credit_note" if "credit" in (payload.doc_type or "").lower() else "invoice"
        res = bs.preview_next_number(conn, dt_norm, custom_cfg=custom, issue_dt_utc=issue_dt)
        res["preview_number"] = res["next_number"]
        res["fy_code"] = res["financial_year"]
        return res
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        conn.close()


@router.put("/settings")
def api_billing_update_settings(payload: BillingSettingsUpdateRequest, request: Request):
    user = _require_billing_admin(request)
    conn = get_db()
    try:
        bs.ensure_billing_schema(conn)
        raw = payload.model_dump(exclude_none=True)
        reason = raw.pop("reason", None) or "Updated via Admin Hub Billing Settings"
        # Map UI aliases to billing_service keys
        if "effective_from_date" in raw and "effective_from" not in raw:
            raw["effective_from"] = raw.pop("effective_from_date")
        if "sequence_padding" in raw and "seq_padding" not in raw:
            raw["seq_padding"] = raw.pop("sequence_padding")
        if "export_lut_approved" in raw and "international_zero_rated_approved" not in raw:
            raw["international_zero_rated_approved"] = raw.pop("export_lut_approved")
        if "ca_approved_for_issuance" in raw and "ca_approval_confirmed" not in raw:
            raw["ca_approval_confirmed"] = raw.pop("ca_approved_for_issuance")
        if "billing_support_email" in raw and "email_sender" not in raw:
            raw["email_sender"] = raw.pop("billing_support_email")
        if "invoice_footer_note" in raw and "branding_footer" not in raw:
            raw["branding_footer"] = raw.pop("invoice_footer_note")
        if "signatory_label" in raw and "approved_signatory" not in raw:
            raw["approved_signatory"] = raw.pop("signatory_label")

        # Auto-sync registered_state_code if supplier_gstin changed without explicit state code
        if raw.get("supplier_gstin") and "registered_state_code" not in raw:
            gstin_u = str(raw["supplier_gstin"]).strip().upper()
            if len(gstin_u) >= 2 and gstin_u[:2].isdigit():
                raw["registered_state_code"] = gstin_u[:2]

        saved = _normalize_settings_for_ui(
            bs.save_billing_settings(conn, updates=raw, actor=_actor_email(user), reason=reason)
        )
        ver_cnt = conn.execute("SELECT COUNT(*) FROM billing_settings_versions").fetchone()[0]
        saved["version_no"] = int(ver_cnt or 1)
        inv_prev = bs.preview_next_number(conn, "invoice", saved)
        cn_prev = bs.preview_next_number(conn, "credit_note", saved)
        inv_prev["preview_number"] = inv_prev["next_number"]
        cn_prev["preview_number"] = cn_prev["next_number"]
        return {
            "status": "saved",
            "settings": saved,
            "preview_next_invoice": inv_prev,
            "preview_next_credit_note": cn_prev,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 9. EXCEPTIONS, ONE-TIME INITIALISATION & AUDIT LOG
# ---------------------------------------------------------------------------

@router.get("/exceptions")
def api_billing_exceptions(request: Request, status: Optional[str] = Query("open")):
    _require_billing_admin(request)
    conn = get_db()
    try:
        bs.ensure_billing_schema(conn)
        if status and status != "all":
            rows = conn.execute(
                "SELECT exception_id, exception_type, severity, order_id, doc_number, status, cause, resolution_reason, resolved_by, created_at FROM billing_exceptions WHERE status = ? ORDER BY created_at DESC",
                (status,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT exception_id, exception_type, severity, order_id, doc_number, status, cause, resolution_reason, resolved_by, created_at FROM billing_exceptions ORDER BY created_at DESC"
            ).fetchall()
        return {
            "items": [
                {
                    "id": r[0], "exception_type": r[1], "severity": r[2], "order_id": r[3],
                    "doc_number": r[4], "status": r[5], "summary": r[6],
                    "resolution_note": r[7], "resolved_by": r[8], "created_at_utc": str(r[9] or ""),
                }
                for r in rows
            ]
        }
    finally:
        conn.close()


@router.post("/exceptions/{exception_id}/resolve")
def api_billing_resolve_exception(exception_id: str, payload: ExceptionResolveRequest, request: Request):
    user = _require_billing_admin(request)
    conn = get_db()
    try:
        bs.ensure_billing_schema(conn)
        row = conn.execute("SELECT exception_id, status FROM billing_exceptions WHERE exception_id = ?", (exception_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Exception not found.")
        conn.execute(
            "UPDATE billing_exceptions SET status = ?, resolution_reason = ?, resolution_evidence = ?, resolved_by = ?, resolved_at = CURRENT_TIMESTAMP WHERE exception_id = ?",
            (payload.status or "resolved", payload.resolution_note, payload.evidence, _actor_email(user), exception_id),
        )
        bs.record_billing_audit(
            conn,
            actor=_actor_email(user),
            action="resolve_exception",
            entity_type="exception",
            entity_id=exception_id,
            reason=payload.resolution_note,
            before_obj={"status": row[1]},
            after_obj={"status": payload.status, "note": payload.resolution_note},
        )
        conn.commit()
        return {"status": payload.status, "exception_id": exception_id}
    finally:
        conn.close()


@router.post("/initialise")
def api_billing_initialise(request: Request):
    user = _require_billing_admin(request)
    conn = get_db()
    try:
        report = bs.run_one_time_initialisation(conn, actor=_actor_email(user))
        conn.commit()
        return report
    finally:
        conn.close()


@router.get("/audit-log")
def api_billing_audit_log(request: Request, limit: int = Query(100, ge=1, le=500)):
    _require_billing_admin(request)
    conn = get_db()
    try:
        bs.ensure_billing_schema(conn)
        rows = conn.execute(
            """
            SELECT audit_id, actor, action, entity_type, entity_id, before_json, after_json, reason, created_at
            FROM billing_audit_log ORDER BY created_at DESC LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return {
            "items": [
                {
                    "id": r[0], "actor": r[1], "action": r[2], "entity_type": r[3],
                    "entity_id": r[4], "before": json.loads(r[5]) if r[5] else None,
                    "after": json.loads(r[6]) if r[6] else None, "reason": r[7],
                    "created_at_utc": str(r[8] or ""),
                }
                for r in rows
            ]
        }
    finally:
        conn.close()
