"""
Recurring Payments & Domestic Subscription Management API Router.
- Member routes: quote, start, verify, own renewal profile, cancel own AutoPay.
- Admin routes: strictly role == 'admin' (HTTP 403 to non-admins).
Does NOT modify or disturb any existing one-time payment routes.
"""

import csv
import io
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Body, HTTPException, Query, Request
from fastapi.responses import Response
from pydantic import BaseModel

from auth_service import get_current_user_from_request
from database import get_db
import billing_service as bs
import razorpay_service as rzp
import subscription_service as ss

router = APIRouter(tags=["Recurring Subscriptions"])


def _require_member(request: Request) -> Dict[str, Any]:
    user = get_current_user_from_request(request)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required.")
    return user


def _require_admin(request: Request) -> Dict[str, Any]:
    user = get_current_user_from_request(request)
    if not user or str(user.get("role") or "").strip().lower() != "admin":
        raise HTTPException(status_code=403, detail="Forbidden: Administrator access required.")
    return user


def _derive_ip_country_hdr(request: Request) -> Optional[str]:
    for hdr in ("X-Appengine-Country", "CF-IPCountry", "X-Country-Code"):
        v = (request.headers.get(hdr) or "").strip().upper()
        if len(v) == 2 and v.isalpha():
            return v
    return None


# ---------------------------------------------------------------------------
# Request Models
# ---------------------------------------------------------------------------

class SubscriptionQuoteRequest(BaseModel):
    tier: str = "scholar_pro"
    billing_cycle: str = "monthly"
    billing_country: str = "IN"
    billing_state: str = "Tamil Nadu"
    residence_country: Optional[str] = None


class SubscriptionStartRequest(BaseModel):
    tier: str = "scholar_pro"
    billing_cycle: str = "monthly"
    policies_accepted: bool = False
    autopay_consent: bool = False
    billing_name: Optional[str] = None
    billing_country: str = "IN"
    residence_country: Optional[str] = None
    billing_state: str = "Tamil Nadu"
    billing_address: str = ""
    billing_postal_code: str = ""
    customer_gstin: Optional[str] = None
    expected_total_paise: Optional[int] = None
    quote_id: Optional[str] = None


class SubscriptionVerifyRequest(BaseModel):
    razorpay_payment_id: str
    razorpay_subscription_id: str
    razorpay_signature: str
    attempt_id: Optional[str] = None


class SubscriptionCancelRequest(BaseModel):
    subscription_id: Optional[str] = None
    reason: Optional[str] = None


class AdminSubscriptionCancelRequest(BaseModel):
    reason: str


class RecurringSettingsUpdateRequest(BaseModel):
    domestic_autopay_enabled: Optional[bool] = None
    monthly_total_count: Optional[int] = None
    annual_total_count: Optional[int] = None
    upcoming_reminder_days: Optional[int] = None
    future_start_supported: Optional[bool] = None
    reason: Optional[str] = None


# ---------------------------------------------------------------------------
# MEMBER ENDPOINTS
# ---------------------------------------------------------------------------

@router.post("/api/subscriptions/quote")
def api_subscription_quote(payload: SubscriptionQuoteRequest, request: Request):
    user = _require_member(request)
    conn = get_db()
    try:
        ip_c = _derive_ip_country_hdr(request)
        return ss.create_recurring_quote(
            conn,
            user=user,
            tier=payload.tier,
            billing_cycle=payload.billing_cycle,
            billing_country=payload.billing_country,
            billing_state=payload.billing_state,
            residence_country=payload.residence_country,
            ip_country=ip_c,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        conn.close()


@router.post("/api/subscriptions/start")
def api_subscription_start(payload: SubscriptionStartRequest, request: Request):
    user = _require_member(request)
    conn = get_db()
    try:
        ip_c = _derive_ip_country_hdr(request)
        return ss.start_recurring_subscription(
            conn,
            user=user,
            tier=payload.tier,
            billing_cycle=payload.billing_cycle,
            autopay_consent=payload.autopay_consent,
            policies_accepted=payload.policies_accepted,
            billing_details={
                "billing_name": payload.billing_name or user.get("name"),
                "billing_country": payload.billing_country,
                "residence_country": payload.residence_country or payload.billing_country,
                "billing_state": payload.billing_state,
                "billing_address": payload.billing_address,
                "billing_postal_code": payload.billing_postal_code,
                "customer_gstin": payload.customer_gstin,
            },
            client_expected_paise=payload.expected_total_paise,
            quote_id=payload.quote_id,
            ip_country=ip_c,
        )
    except PermissionError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        conn.close()


@router.post("/api/subscriptions/verify")
def api_subscription_verify(payload: SubscriptionVerifyRequest, request: Request):
    """
    Verifies Razorpay Subscription callback signature against the server-stored subscription_id
    (never trusting client-supplied ID blindly), fetches canonical payment status, and fulfils once.
    """
    user = _require_member(request)
    uid = str(user.get("sub") or user.get("id") or "")
    conn = get_db()
    try:
        ss.ensure_subscription_schema(conn)
        # Retrieve expected subscription_id from authenticated member's local record (REC-033)
        if payload.attempt_id:
            att = conn.execute(
                "SELECT provider_subscription_id, user_id, environment FROM subscription_attempts WHERE attempt_id = ? LIMIT 1;",
                (payload.attempt_id,),
            ).fetchone()
        else:
            att = conn.execute(
                "SELECT provider_subscription_id, user_id, environment FROM membership_subscriptions WHERE provider_subscription_id = ? LIMIT 1;",
                (payload.razorpay_subscription_id,),
            ).fetchone()

        if not att or str(att[1]) != uid:
            raise HTTPException(status_code=403, detail="Subscription attempt does not belong to the signed-in account.")
        stored_sub_id = str(att[0] or "")
        env = str(att[2] or "test")
        if stored_sub_id != payload.razorpay_subscription_id:
            raise HTTPException(status_code=400, detail="Subscription ID mismatch against stored attempt.")

        # Constant-time HMAC-SHA256 verification (REC-032)
        if not rzp.verify_recurring_subscription_signature(
            payload.razorpay_payment_id, stored_sub_id, payload.razorpay_signature
        ):
            raise HTTPException(status_code=400, detail="Invalid subscription payment signature.")

        # Fetch canonical payment from Razorpay to verify capture status, amount & currency (REC-034)
        rzp_pay = rzp.fetch_payment_details(payload.razorpay_payment_id)
        if not rzp_pay:
            return {
                "status": "pending_verification",
                "message": "We are verifying your payment with Razorpay. Please do not pay again.",
                "subscription_id": stored_sub_id,
                "granted": False,
            }

        p_status = str(rzp_pay.get("status") or "").lower()
        if p_status != "captured":
            return {
                "status": "pending_verification",
                "payment_status": p_status,
                "message": "Your payment is authorised and awaiting capture confirmation. Access activates automatically once captured.",
                "subscription_id": stored_sub_id,
                "granted": False,
            }

        res = ss.fulfil_verified_subscription_cycle(
            conn,
            provider_subscription_id=stored_sub_id,
            provider_payment_id=payload.razorpay_payment_id,
            captured_amount_paise=int(rzp_pay.get("amount") or 0),
            currency=str(rzp_pay.get("currency") or "INR"),
            provider_invoice_id=str(rzp_pay.get("invoice_id") or "") or None,
            payment_status=p_status,
            payment_method=str(rzp_pay.get("method") or ""),
            environment=env,
            actor="system:subscription_verify",
        )
        return res
    finally:
        conn.close()


@router.get("/api/membership/renewal")
def api_member_renewal_status(request: Request):
    """Returns ONLY the signed-in member's own renewal preference & status (not a billing dashboard)."""
    user = _require_member(request)
    conn = get_db()
    try:
        return ss.get_member_renewal_profile(conn, user)
    finally:
        conn.close()


@router.post("/api/subscriptions/cancel")
def api_member_cancel_subscription(payload: Optional[SubscriptionCancelRequest] = Body(default=None), request: Request = None):
    user = _require_member(request)
    uid = str(user.get("sub") or user.get("id") or "")
    conn = get_db()
    try:
        ss.ensure_subscription_schema(conn)
        sub_id = (payload.subscription_id if payload else None) or ""
        if not sub_id:
            row = conn.execute(
                "SELECT subscription_id FROM membership_subscriptions WHERE user_id = ? AND status IN ('active', 'authenticated', 'pending', 'cancellation_pending') ORDER BY created_at DESC LIMIT 1;",
                (uid,),
            ).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="No active automatic renewal mandate found.")
            sub_id = row[0]
        return ss.cancel_recurring_subscription(
            conn,
            local_or_provider_id=sub_id,
            actor=str(user.get("email") or uid),
            reason=(payload.reason if payload and payload.reason else "Member cancelled automatic renewal from profile"),
            is_admin=False,
            requesting_user_id=uid,
        )
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# ADMIN-ONLY ENDPOINTS (role == 'admin')
# ---------------------------------------------------------------------------

@router.get("/api/admin/subscriptions")
def api_admin_list_subscriptions(
    request: Request,
    q: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    tier: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=200),
):
    _require_admin(request)
    conn = get_db()
    try:
        data = ss.get_admin_subscriptions_summary(conn, q=q, status=status, tier=tier)
        items = data["items"]
        total = len(items)
        start = (page - 1) * page_size
        return {
            "metrics": data["metrics"],
            "items": items[start : start + page_size],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }
    finally:
        conn.close()


@router.get("/api/admin/subscriptions/export")
def api_admin_export_subscriptions_csv(
    request: Request,
    q: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    tier: Optional[str] = Query(None),
):
    _require_admin(request)
    conn = get_db()
    try:
        data = ss.get_admin_subscriptions_summary(conn, q=q, status=status, tier=tier)
        buf = io.StringIO()
        w = csv.writer(buf)
        headers = [
            "subscription_id", "provider_subscription_id", "email", "tier", "billing_cycle",
            "status", "mandate_status", "paid_count", "total_count", "base_inr", "gst_inr",
            "total_inr", "current_period_end", "next_charge_at", "environment", "created_at",
        ]
        w.writerow(headers)
        for it in data["items"]:
            w.writerow([bs._csv_safe(v) for v in [
                it["subscription_id"], it["provider_subscription_id"], it["email"], it["tier"],
                it["billing_cycle"], it["status"], it["mandate_status"], it["paid_count"],
                it["total_count"], bs._paise_to_inr(it["base_paise"]), bs._paise_to_inr(it["gst_paise"]),
                bs._paise_to_inr(it["amount_paise"]), it["current_period_end"], it["next_charge_at"],
                it["environment"], it["created_at"],
            ]])
        return Response(
            content=buf.getvalue().encode("utf-8-sig"),
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="fmm_subscriptions_{datetime.now(timezone.utc).strftime("%Y%m%d")}.csv"',
                "Cache-Control": "private, no-store, max-age=0",
            },
        )
    finally:
        conn.close()


@router.get("/api/admin/subscriptions/{subscription_id}")
def api_admin_subscription_detail(subscription_id: str, request: Request):
    _require_admin(request)
    conn = get_db()
    try:
        data = ss.get_admin_subscriptions_summary(conn)
        sub = next((x for x in data["items"] if x["subscription_id"] == subscription_id or x["provider_subscription_id"] == subscription_id), None)
        if not sub:
            raise HTTPException(status_code=404, detail="Subscription not found.")
        cycles = conn.execute(
            """
            SELECT cycle_id, cycle_number, provider_invoice_id, provider_payment_id, order_id,
                   archives_invoice_number, period_start, period_end, paid_amount_paise, fulfilment_status, fulfilled_at
            FROM subscription_cycles WHERE subscription_id = ? ORDER BY cycle_number DESC;
            """,
            (sub["subscription_id"],),
        ).fetchall()
        audit = conn.execute(
            "SELECT audit_id, actor, action, reason, created_at FROM billing_audit_log WHERE entity_id = ? ORDER BY created_at DESC LIMIT 30;",
            (sub["subscription_id"],),
        ).fetchall()
        return {
            "subscription": sub,
            "cycles": [
                {
                    "cycle_id": c[0], "cycle_number": int(c[1]), "provider_invoice_id": c[2],
                    "provider_payment_id": c[3], "order_id": c[4], "archives_invoice_number": c[5],
                    "period_start": str(c[6] or ""), "period_end": str(c[7] or ""),
                    "paid_amount_paise": int(c[8] or 0), "fulfilment_status": c[9], "fulfilled_at": str(c[10] or ""),
                }
                for c in cycles
            ],
            "audit": [
                {"id": a[0], "actor": a[1], "action": a[2], "reason": a[3], "created_at": str(a[4] or "")}
                for a in audit
            ],
        }
    finally:
        conn.close()


@router.post("/api/admin/subscriptions/{subscription_id}/sync")
def api_admin_sync_subscription(subscription_id: str, request: Request):
    user = _require_admin(request)
    conn = get_db()
    try:
        ss.ensure_subscription_schema(conn)
        row = conn.execute(
            "SELECT subscription_id, provider_subscription_id, status, environment FROM membership_subscriptions WHERE subscription_id = ? OR provider_subscription_id = ? LIMIT 1;",
            (subscription_id, subscription_id),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Subscription not found.")
        local_id, prov_id, cur_st, env = row
        remote = rzp.fetch_razorpay_subscription(prov_id)
        if not remote:
            return {"status": "provider_unavailable", "subscription_id": local_id, "local_status": cur_st}
        rem_st = str(remote.get("status") or cur_st).lower()
        conn.execute(
            "UPDATE membership_subscriptions SET status = ?, last_synced_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP WHERE subscription_id = ?;",
            (rem_st, local_id),
        )
        # Reconcile any missed paid invoices from Razorpay (REC-046)
        reconciled_cycles = []
        for inv in rzp.fetch_razorpay_subscription_invoices(prov_id):
            if str(inv.get("status") or "").lower() == "paid" and inv.get("payment_id"):
                c_res = ss.fulfil_verified_subscription_cycle(
                    conn,
                    provider_subscription_id=prov_id,
                    provider_payment_id=str(inv["payment_id"]),
                    captured_amount_paise=int(inv.get("amount_paid") or inv.get("amount") or 0),
                    currency=str(inv.get("currency") or "INR"),
                    provider_invoice_id=str(inv.get("id") or "") or None,
                    payment_status="captured",
                    environment=env,
                    actor=f"admin_sync:{user.get('email')}",
                )
                reconciled_cycles.append(c_res)
        bs.record_billing_audit(
            conn, actor=str(user.get("email") or "admin"), action="sync_subscription",
            entity_type="membership_subscription", entity_id=local_id,
            reason="Admin canonical Razorpay sync",
            before_obj={"status": cur_st}, after_obj={"status": rem_st, "reconciled_count": len(reconciled_cycles)},
        )
        conn.commit()
        return {"status": "synced", "subscription_id": local_id, "provider_status": rem_st, "reconciled_cycles": reconciled_cycles}
    finally:
        conn.close()


@router.post("/api/admin/subscriptions/{subscription_id}/cancel")
def api_admin_cancel_subscription(subscription_id: str, payload: AdminSubscriptionCancelRequest, request: Request):
    user = _require_admin(request)
    if not (payload.reason or "").strip():
        raise HTTPException(status_code=400, detail="A cancellation reason is mandatory for admin audit trail.")
    conn = get_db()
    try:
        return ss.cancel_recurring_subscription(
            conn,
            local_or_provider_id=subscription_id,
            actor=str(user.get("email") or "admin"),
            reason=payload.reason.strip(),
            is_admin=True,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        conn.close()


@router.post("/api/admin/subscriptions/reconcile")
def api_admin_reconcile_subscriptions(request: Request):
    user = _require_admin(request)
    conn = get_db()
    try:
        ss.ensure_subscription_schema(conn)
        rows = conn.execute(
            "SELECT subscription_id FROM membership_subscriptions WHERE status IN ('created', 'authenticated', 'pending', 'halted', 'cancellation_pending') LIMIT 50;"
        ).fetchall()
        synced = 0
        for (sid,) in rows:
            try:
                api_admin_sync_subscription(sid, request)
                synced += 1
            except Exception:
                pass
        return {"status": "ok", "checked": len(rows), "synced": synced, "triggered_by": user.get("email")}
    finally:
        conn.close()


@router.post("/api/admin/subscriptions/provision-plans")
def api_admin_provision_plans(request: Request):
    user = _require_admin(request)
    conn = get_db()
    try:
        plans = ss.provision_all_domestic_plans(conn, actor=str(user.get("email") or "admin"))
        return {"status": "ok", "plans": plans}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        conn.close()


@router.get("/api/admin/subscription-settings")
def api_admin_get_subscription_settings(request: Request):
    _require_admin(request)
    conn = get_db()
    try:
        cfg = ss.get_recurring_settings(conn)
        env = rzp.get_razorpay_environment()
        if env == "unconfigured":
            env = "test"
        plans = conn.execute(
            """
            SELECT plan_version_id, tier, billing_cycle, razorpay_period, base_paise, gst_rate_pct,
                   gst_paise, amount_paise, provider_plan_id, environment, version_number, is_active, effective_from
            FROM subscription_plan_versions
            WHERE is_active = TRUE
            ORDER BY tier, billing_cycle;
            """
        ).fetchall()
        return {
            "settings": cfg,
            "environment": env,
            "active_plans": [
                {
                    "plan_version_id": p[0], "tier": p[1], "billing_cycle": p[2], "razorpay_period": p[3],
                    "base_paise": int(p[4]), "gst_rate_pct": float(p[5]), "gst_paise": int(p[6]),
                    "amount_paise": int(p[7]), "provider_plan_id": p[8], "environment": p[9],
                    "version_number": int(p[10]), "is_active": bool(p[11]), "effective_from": p[12],
                }
                for p in plans
            ],
        }
    finally:
        conn.close()


@router.put("/api/admin/subscription-settings")
def api_admin_update_subscription_settings(payload: RecurringSettingsUpdateRequest, request: Request):
    user = _require_admin(request)
    conn = get_db()
    try:
        updates = payload.model_dump(exclude_none=True)
        reason = updates.pop("reason", None) or "Updated via Admin Hub Subscriptions Settings"
        saved = ss.save_recurring_settings(conn, updates, actor=str(user.get("email") or "admin"), reason=reason)
        return {"status": "saved", "settings": saved}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        conn.close()
