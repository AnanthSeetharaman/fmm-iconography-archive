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
