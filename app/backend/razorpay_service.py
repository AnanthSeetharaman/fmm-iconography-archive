from decimal import Decimal, ROUND_HALF_UP
from typing import Optional, Dict, Any
import razorpay
from config import RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET

# Initialize Razorpay Client
razorpay_client = None
if RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET:
    razorpay_client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))

def create_subscription_order(
    amount_inr: float,
    user_id: str,
    tier: str = "scholar_pro",
    amount_paise: Optional[int] = None,
    extra_notes: Optional[Dict[str, Any]] = None,
) -> dict:
    """
    Creates a Razorpay order for a membership subscription (Student or Scholar).
    Uses exact integer paise arithmetic to avoid floating-point rounding drift.
    """
    if not razorpay_client:
        return {"error": "Razorpay credentials not configured."}

    if amount_paise is None:
        amount_paise = int((Decimal(str(amount_inr)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) * 100))
    else:
        amount_paise = int(amount_paise)

    notes = {
        "user_id": str(user_id),
        "tier": str(tier),
    }
    if extra_notes:
        for k, v in extra_notes.items():
            if v is not None and str(v).strip() != "":
                notes[str(k)] = str(v)[:200]

    order_data = {
        "amount": amount_paise,
        "currency": "INR",
        "receipt": f"rcpt_{str(user_id)[:14]}_{str(tier)[:12]}_{amount_paise}"[:40],
        "notes": notes,
    }

    try:
        order = razorpay_client.order.create(data=order_data)
        return order
    except Exception as e:
        return {"error": str(e)}

def fetch_payment_details(payment_id: str) -> Optional[dict]:
    """Fetches payment object from Razorpay to confirm captured status, amount, and order binding."""
    if not razorpay_client or not payment_id:
        return None
    try:
        return razorpay_client.payment.fetch(payment_id)
    except Exception:
        return None

def verify_payment_signature(payment_id: str, order_id: str, signature: str) -> bool:
    """
    Verifies the Razorpay payment signature.
    """
    if not razorpay_client:
        return False
        
    try:
        params_dict = {
            'razorpay_order_id': order_id,
            'razorpay_payment_id': payment_id,
            'razorpay_signature': signature
        }
        return razorpay_client.utility.verify_payment_signature(params_dict)
    except Exception:
        return False



# ============================================================================
# RAZORPAY SUBSCRIPTIONS API HELPERS (ADDITIVE — DOES NOT MODIFY ONE-TIME FLOW)
# ============================================================================

def get_razorpay_environment() -> str:
    """Returns 'live', 'test', or 'unconfigured' from configured public key prefix."""
    k = (RAZORPAY_KEY_ID or "").strip()
    if k.startswith("rzp_live_"):
        return "live"
    if k.startswith("rzp_test_"):
        return "test"
    return "unconfigured"


def verify_recurring_subscription_signature(
    payment_id: str,
    stored_subscription_id: str,
    signature: str,
) -> bool:
    """
    Verifies Razorpay Subscription Checkout callback signature using constant-time HMAC-SHA256:
    HMAC_SHA256(api_key_secret, payment_id + "|" + stored_subscription_id)
    """
    import hashlib
    import hmac
    secret = (RAZORPAY_KEY_SECRET or "").strip()
    if not secret or not payment_id or not stored_subscription_id or not signature:
        return False
    msg = f"{payment_id}|{stored_subscription_id}".encode("utf-8")
    expected = hmac.new(secret.encode("utf-8"), msg, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, str(signature).strip())


def create_razorpay_plan(
    name: str,
    amount_paise: int,
    period: str = "monthly",
    interval: int = 1,
    currency: str = "INR",
    notes: Optional[Dict[str, Any]] = None,
) -> dict:
    """Calls Razorpay POST /v1/plans to provision a versioned recurring plan."""
    if not razorpay_client:
        return {"error": "Razorpay credentials not configured."}
    payload: Dict[str, Any] = {
        "period": period,
        "interval": int(interval),
        "item": {
            "name": str(name)[:120],
            "amount": int(amount_paise),
            "currency": str(currency).upper(),
        },
    }
    if notes:
        payload["notes"] = {str(k): str(v)[:200] for k, v in notes.items() if v is not None}
    try:
        return razorpay_client.plan.create(data=payload)
    except Exception as e:
        return {"error": str(e)}


def create_razorpay_subscription(
    plan_id: str,
    total_count: int,
    quantity: int = 1,
    customer_notify: bool = True,
    start_at: Optional[int] = None,
    expire_by: Optional[int] = None,
    notes: Optional[Dict[str, Any]] = None,
) -> dict:
    """Calls Razorpay POST /v1/subscriptions to create a recurring subscription mandate."""
    if not razorpay_client:
        return {"error": "Razorpay credentials not configured."}
    payload: Dict[str, Any] = {
        "plan_id": str(plan_id),
        "total_count": int(total_count),
        "quantity": int(quantity),
        "customer_notify": 1 if customer_notify else 0,
    }
    if start_at:
        payload["start_at"] = int(start_at)
    if expire_by:
        payload["expire_by"] = int(expire_by)
    if notes:
        payload["notes"] = {str(k): str(v)[:200] for k, v in notes.items() if v is not None}
    try:
        return razorpay_client.subscription.create(data=payload)
    except Exception as e:
        return {"error": str(e)}


def fetch_razorpay_subscription(subscription_id: str) -> Optional[dict]:
    """Fetches canonical Razorpay subscription state."""
    if not razorpay_client or not subscription_id:
        return None
    try:
        return razorpay_client.subscription.fetch(subscription_id)
    except Exception:
        return None


def fetch_razorpay_subscription_invoices(subscription_id: str) -> list:
    """Fetches Razorpay invoices linked to a subscription for reconciliation."""
    if not razorpay_client or not subscription_id:
        return []
    try:
        res = razorpay_client.invoice.all({"subscription_id": subscription_id})
        return list((res or {}).get("items") or [])
    except Exception:
        return []


def cancel_razorpay_subscription(subscription_id: str, cancel_at_cycle_end: bool = False) -> dict:
    """Calls Razorpay POST /v1/subscriptions/{id}/cancel."""
    if not razorpay_client:
        return {"error": "Razorpay credentials not configured."}
    try:
        return razorpay_client.subscription.cancel(
            subscription_id,
            {"cancel_at_cycle_end": 1 if cancel_at_cycle_end else 0},
        )
    except Exception as e:
        return {"error": str(e)}
