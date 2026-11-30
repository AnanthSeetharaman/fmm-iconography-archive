"""
On-Demand PDF Downloads, Dynamic Tier Pricing & Archival License Service.

Supports:
- Flat-rate Single Plate PDF purchases (default ₹79 base)
- 3-tier Study/Series PDF pricing: Compact (₹299), Standard (₹499), Flagship (₹799), or Not for Sale
- Per-series tier assignment configurable in Admin Hub
- Configurable Annual Member Discount % (default 50%) & Monthly Member Discount % (default 25%)
- India 18% GST calculation + Razorpay order creation & HMAC signature verification
- Permanent `user_pdf_licenses` tracking with configurable re-download allowance (default 3)
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import uuid
from typing import Any, Dict, List, Optional, Tuple

from config import RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET
from database import get_db
from download_quota_service import _get_user_plan_context, get_download_policy

ONDEMAND_DEFAULTS: Dict[str, Tuple[str, str, str]] = {
    "enabled": ("true", "boolean", "Master switch to enable On-Demand Plate & Study PDF purchases"),
    "allow_guest_purchase": ("true", "boolean", "Allow non-members / guests to purchase On-Demand PDFs"),
    "plate_base_price_inr": ("79", "integer", "Domestic (India) flat base price (INR, excl. GST) for any single Plate PDF"),
    "compact_study_price_inr": ("299", "integer", "Domestic (India) base price (INR, excl. GST) for Compact Study/Series PDFs (<= 25 plates)"),
    "standard_study_price_inr": ("499", "integer", "Domestic (India) base price (INR, excl. GST) for Standard Study/Series PDFs (26-75 plates)"),
    "flagship_study_price_inr": ("799", "integer", "Domestic (India) base price (INR, excl. GST) for Flagship Study/Series PDFs (75+ plates)"),
    "intl_plate_base_price_inr": ("149", "integer", "International flat price (INR, 0% export tax) for any single Plate PDF"),
    "intl_compact_study_price_inr": ("499", "integer", "International price (INR, 0% export tax) for Compact Study/Series PDFs"),
    "intl_standard_study_price_inr": ("799", "integer", "International price (INR, 0% export tax) for Standard Study/Series PDFs"),
    "intl_flagship_study_price_inr": ("1299", "integer", "International price (INR, 0% export tax) for Flagship Study/Series PDFs"),
    "annual_member_discount_pct": ("50", "integer", "Percentage discount on On-Demand PDFs for active Annual members"),
    "monthly_member_discount_pct": ("25", "integer", "Percentage discount on On-Demand PDFs for active Monthly members"),
    "max_redownloads": ("3", "integer", "Total downloads allowed per purchased On-Demand PDF license"),
    "gst_pct": ("18", "integer", "GST percentage applied to domestic INR On-Demand PDF purchases"),
}

# Sensible initial tier assignment per series_id (all editable live in Admin Hub)
DEFAULT_SERIES_TIER_MAP: Dict[str, str] = {
    "1": "compact",    # Panchaloha Primer
    "2": "flagship",   # Dictionary of Iconography
    "3": "standard",   # Tala
    "4": "compact",    # BronzeCast
    "5": "standard",   # Mythics
    "6": "compact",    # 108 Tandava (20 plates / 108 Karanas)
    "7": "standard",   # Ayudha
    "8": "standard",   # Roopam
    "9": "flagship",   # God is in the Details
    "10": "disabled",  # 5MM Iconography Quiz
    "11": "standard",  # In-Depth Thematic Studies
    "12": "compact",   # Mudra
    "13": "standard",  # 108 Divya Desams
    "14": "compact",   # Abharana
    "15": "standard",  # Temple Iconography
    "16": "compact",   # Iconography Shelf
    "17": "disabled",  # Padimam (upcoming)
    "18": "disabled",  # Vahana (upcoming)
    "19": "disabled",  # Asana (upcoming)
}

_ONDEMAND_SCHEMA_READY = False


def ensure_ondemand_schema(conn) -> None:
    global _ONDEMAND_SCHEMA_READY
    if _ONDEMAND_SCHEMA_READY:
        return
    conn.execute("""
        CREATE TABLE IF NOT EXISTS user_pdf_licenses (
            license_id VARCHAR PRIMARY KEY,
            user_id VARCHAR NOT NULL,
            user_email VARCHAR,
            user_name VARCHAR,
            resource_type VARCHAR NOT NULL,
            resource_id VARCHAR NOT NULL,
            resource_title VARCHAR NOT NULL,
            tier_band VARCHAR,
            pricing_region VARCHAR DEFAULT 'IN',
            base_amount_inr DOUBLE PRECISION NOT NULL DEFAULT 0,
            discount_pct INTEGER NOT NULL DEFAULT 0,
            gst_amount_inr DOUBLE PRECISION NOT NULL DEFAULT 0,
            total_amount_inr DOUBLE PRECISION NOT NULL DEFAULT 0,
            razorpay_order_id VARCHAR,
            razorpay_payment_id VARCHAR,
            max_downloads INTEGER NOT NULL DEFAULT 3,
            download_count INTEGER NOT NULL DEFAULT 0,
            status VARCHAR NOT NULL DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    for idx_sql in [
        "ALTER TABLE user_pdf_licenses ADD COLUMN IF NOT EXISTS pricing_region VARCHAR DEFAULT 'IN';",
        "CREATE INDEX IF NOT EXISTS idx_upl_user_res ON user_pdf_licenses (user_id, resource_type, resource_id);",
        "CREATE INDEX IF NOT EXISTS idx_upl_order ON user_pdf_licenses (razorpay_order_id);",
    ]:
        try:
            conn.execute(idx_sql)
        except Exception:
            pass

    for key, (default_val, vtype, desc) in ONDEMAND_DEFAULTS.items():
        try:
            row = conn.execute(
                "SELECT id FROM param_config WHERE param_group = 'ondemand_pdf' AND param_key = ? LIMIT 1;",
                (key,),
            ).fetchone()
            if not row:
                conn.execute(
                    """
                    INSERT INTO param_config (
                        id, param_group, param_key, param_value, value_type, description,
                        is_sensitive, created_by, updated_by
                    ) VALUES (?, 'ondemand_pdf', ?, ?, ?, ?, FALSE, 'system', 'system');
                    """,
                    (uuid.uuid4().hex[:8], key, default_val, vtype, desc),
                )
        except Exception:
            pass

    try:
        trow = conn.execute(
            "SELECT id FROM param_config WHERE param_group = 'ondemand_pdf' AND param_key = 'series_tiers_json' LIMIT 1;"
        ).fetchone()
        if not trow:
            conn.execute(
                """
                INSERT INTO param_config (
                    id, param_group, param_key, param_value, value_type, description,
                    is_sensitive, created_by, updated_by
                ) VALUES (?, 'ondemand_pdf', 'series_tiers_json', ?, 'json', ?, FALSE, 'system', 'system');
                """,
                (
                    uuid.uuid4().hex[:8],
                    json.dumps(DEFAULT_SERIES_TIER_MAP),
                    "Per-series On-Demand PDF pricing tier map (compact, standard, flagship, disabled)",
                ),
            )
    except Exception:
        pass

    _ONDEMAND_SCHEMA_READY = True


def get_ondemand_config(conn=None, include_series_list: bool = False) -> Dict[str, Any]:
    own = conn is None
    if own:
        conn = get_db()
    try:
        ensure_ondemand_schema(conn)
        rows = conn.execute(
            "SELECT param_key, param_value FROM param_config WHERE param_group = 'ondemand_pdf';"
        ).fetchall()
        raw = {r[0]: str(r[1]).strip() for r in rows if r[0] and r[1] is not None}

        def _int(k: str) -> int:
            try:
                return max(0, int(raw.get(k, ONDEMAND_DEFAULTS[k][0])))
            except Exception:
                return int(ONDEMAND_DEFAULTS[k][0])

        def _bool(k: str) -> bool:
            return raw.get(k, ONDEMAND_DEFAULTS[k][0]).lower() in ("true", "1", "yes", "on")

        series_tiers = dict(DEFAULT_SERIES_TIER_MAP)
        if raw.get("series_tiers_json"):
            try:
                parsed = json.loads(raw["series_tiers_json"])
                if isinstance(parsed, dict):
                    series_tiers.update({str(k): str(v).lower() for k, v in parsed.items()})
            except Exception:
                pass

        cfg: Dict[str, Any] = {
            "enabled": _bool("enabled"),
            "allow_guest_purchase": _bool("allow_guest_purchase"),
            "plate_base_price_inr": _int("plate_base_price_inr"),
            "compact_study_price_inr": _int("compact_study_price_inr"),
            "standard_study_price_inr": _int("standard_study_price_inr"),
            "flagship_study_price_inr": _int("flagship_study_price_inr"),
            "intl_plate_base_price_inr": _int("intl_plate_base_price_inr"),
            "intl_compact_study_price_inr": _int("intl_compact_study_price_inr"),
            "intl_standard_study_price_inr": _int("intl_standard_study_price_inr"),
            "intl_flagship_study_price_inr": _int("intl_flagship_study_price_inr"),
            "annual_member_discount_pct": min(100, _int("annual_member_discount_pct")),
            "monthly_member_discount_pct": min(100, _int("monthly_member_discount_pct")),
            "max_redownloads": max(1, _int("max_redownloads")),
            "gst_pct": min(50, _int("gst_pct")),
            "series_tiers": series_tiers,
        }

        if include_series_list:
            srows = conn.execute(
                """
                SELECT s.id, s.name, s.slug, COALESCE(s.study_status, 'ongoing'),
                       (SELECT COUNT(*) FROM study_slides sl JOIN studies st ON st.id = sl.study_id WHERE st.series_id = s.id) AS plate_cnt
                FROM series s
                ORDER BY s.id ASC;
                """
            ).fetchall()
            cfg["series_list"] = [
                {
                    "series_id": int(r[0]),
                    "name": r[1],
                    "slug": r[2],
                    "study_status": r[3],
                    "plate_count": int(r[4] or 0),
                    "tier": series_tiers.get(str(r[0]), "standard"),
                }
                for r in srows
            ]
        return cfg
    finally:
        if own:
            conn.close()


def update_ondemand_config(updates: Dict[str, Any], actor: str = "admin") -> Dict[str, Any]:
    conn = get_db()
    try:
        ensure_ondemand_schema(conn)
        for key, (default_val, vtype, desc) in ONDEMAND_DEFAULTS.items():
            if key not in updates or updates[key] is None:
                continue
            val = updates[key]
            if vtype == "boolean":
                sval = "true" if str(val).strip().lower() in ("true", "1", "yes", "on") else "false"
            else:
                sval = str(max(0, int(val)))
            row = conn.execute(
                "SELECT id FROM param_config WHERE param_group = 'ondemand_pdf' AND param_key = ? LIMIT 1;",
                (key,),
            ).fetchone()
            if row:
                conn.execute(
                    "UPDATE param_config SET param_value = ?, updated_by = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?;",
                    (sval, actor, row[0]),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO param_config (
                        id, param_group, param_key, param_value, value_type, description,
                        is_sensitive, created_by, updated_by
                    ) VALUES (?, 'ondemand_pdf', ?, ?, ?, ?, FALSE, ?, ?);
                    """,
                    (uuid.uuid4().hex[:8], key, sval, vtype, desc, actor, actor),
                )

        if "series_tiers" in updates and isinstance(updates["series_tiers"], dict):
            valid_tiers = {"compact", "standard", "flagship", "disabled"}
            cleaned = {
                str(k): (str(v).strip().lower() if str(v).strip().lower() in valid_tiers else "standard")
                for k, v in updates["series_tiers"].items()
            }
            jval = json.dumps(cleaned)
            row = conn.execute(
                "SELECT id FROM param_config WHERE param_group = 'ondemand_pdf' AND param_key = 'series_tiers_json' LIMIT 1;"
            ).fetchone()
            if row:
                conn.execute(
                    "UPDATE param_config SET param_value = ?, updated_by = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?;",
                    (jval, actor, row[0]),
                )
        conn.commit()
        return get_ondemand_config(conn, include_series_list=True)
    finally:
        conn.close()


def _resolve_resource(conn, resource_type: str, resource_id: str) -> Optional[Dict[str, Any]]:
    rtype = (resource_type or "").strip().lower()
    rid = str(resource_id or "").strip()
    if rtype == "plate":
        row = conn.execute(
            """
            SELECT sl.id, sl.slide_title, sl.slide_number, st.series_id, ser.name, COALESCE(ser.study_status, 'ongoing')
            FROM study_slides sl
            JOIN studies st ON st.id = sl.study_id
            JOIN series ser ON ser.id = st.series_id
            WHERE sl.id = ? LIMIT 1;
            """,
            (rid,),
        ).fetchone()
        if not row:
            return None
        return {
            "resource_type": "plate",
            "resource_id": row[0],
            "title": f"{row[4]} — Plate {int(row[2] or 1):02d}: {row[1] or 'Archival Plate'}",
            "series_id": int(row[3]),
            "series_name": row[4],
            "study_status": row[5],
        }
    elif rtype == "series":
        row = None
        if rid.isdigit():
            row = conn.execute(
                "SELECT id, name, slug, COALESCE(study_status, 'ongoing') FROM series WHERE id = ? LIMIT 1;",
                (int(rid),),
            ).fetchone()
        if not row:
            row = conn.execute(
                "SELECT id, name, slug, COALESCE(study_status, 'ongoing') FROM series WHERE slug = ? LIMIT 1;",
                (rid,),
            ).fetchone()
        if not row:
            return None
        return {
            "resource_type": "series",
            "resource_id": str(row[0]),
            "title": f"{row[1]} — Complete Archival Study PDF",
            "series_id": int(row[0]),
            "series_name": row[1],
            "study_status": row[3],
        }
    elif rtype == "study":
        row = conn.execute(
            """
            SELECT st.id, st.title, st.series_id, ser.name, COALESCE(ser.study_status, 'ongoing')
            FROM studies st
            JOIN series ser ON ser.id = st.series_id
            WHERE st.id = ? OR st.slug = ? LIMIT 1;
            """,
            (rid, rid),
        ).fetchone()
        if not row:
            return None
        return {
            "resource_type": "study",
            "resource_id": row[0],
            "title": f"{row[1]} — Archival Study PDF",
            "series_id": int(row[2]),
            "series_name": row[3],
            "study_status": row[4],
        }
    return None


def find_active_user_license(
    conn,
    user_id: Optional[str],
    resource_type: str,
    resource_id: str,
    consume: bool = False,
) -> Optional[Dict[str, Any]]:
    """Checks whether user already holds a valid On-Demand PDF license with remaining downloads."""
    if not user_id:
        return None
    ensure_ondemand_schema(conn)
    row = conn.execute(
        """
        SELECT license_id, resource_title, max_downloads, download_count, user_name, user_email
        FROM user_pdf_licenses
        WHERE user_id = ? AND resource_type = ? AND resource_id = ?
          AND LOWER(status) = 'active'
          AND download_count < max_downloads
        ORDER BY created_at DESC LIMIT 1;
        """,
        (str(user_id), resource_type, str(resource_id)),
    ).fetchone()
    if not row:
        return None
    lic_id, rtitle, max_dl, dl_cnt, uname, uemail = row
    if consume:
        conn.execute(
            "UPDATE user_pdf_licenses SET download_count = download_count + 1, updated_at = CURRENT_TIMESTAMP WHERE license_id = ?;",
            (lic_id,),
        )
        conn.commit()
        dl_cnt = int(dl_cnt) + 1
    return {
        "license_id": lic_id,
        "resource_title": rtitle,
        "max_downloads": int(max_dl),
        "download_count": int(dl_cnt),
        "remaining_downloads": max(0, int(max_dl) - int(dl_cnt)),
        "user_name": uname,
        "user_email": uemail,
    }


def _normalize_pricing_region(region: Optional[str]) -> str:
    r = str(region or "IN").strip().upper()
    return "INTL" if r in ("INTL", "INTERNATIONAL", "GLOBAL", "FOREIGN", "EXPORT") else "IN"


def quote_ondemand_pdf(
    conn,
    user: Optional[Dict[str, Any]],
    resource_type: str,
    resource_id: str,
    pricing_region: Optional[str] = "IN",
) -> Dict[str, Any]:
    """Calculates live On-Demand PDF pricing with regional rates (IN/INTL), member discount, GST, and existing license check."""
    ensure_ondemand_schema(conn)
    cfg = get_ondemand_config(conn)
    if not cfg["enabled"]:
        return {"available": False, "reason": "On-Demand PDF downloads are currently disabled."}

    res = _resolve_resource(conn, resource_type, resource_id)
    if not res:
        return {"available": False, "reason": "Requested plate or study was not found."}

    if not user and not cfg["allow_guest_purchase"]:
        return {"available": False, "reason": "Please sign in with an archive account to purchase On-Demand PDFs."}

    region = _normalize_pricing_region(pricing_region)
    uid = str(user.get("sub") or user.get("id") or "") if user else ""
    existing_lic = find_active_user_license(conn, uid, res["resource_type"], res["resource_id"], consume=False)

    # Determine base price & tier band for IN vs INTL
    if res["resource_type"] == "plate":
        tier_band = "plate"
        base_inr = float(cfg["intl_plate_base_price_inr"] if region == "INTL" else cfg["plate_base_price_inr"])
    else:
        tier_band = cfg["series_tiers"].get(str(res["series_id"]), "standard")
        if tier_band == "disabled":
            return {"available": False, "reason": f"On-Demand full Study PDF purchase is not enabled for {res['series_name']}."}
        if tier_band == "compact":
            base_inr = float(cfg["intl_compact_study_price_inr"] if region == "INTL" else cfg["compact_study_price_inr"])
        elif tier_band == "flagship":
            base_inr = float(cfg["intl_flagship_study_price_inr"] if region == "INTL" else cfg["flagship_study_price_inr"])
        else:
            tier_band = "standard"
            base_inr = float(cfg["intl_standard_study_price_inr"] if region == "INTL" else cfg["standard_study_price_inr"])

    # Apply member discount %
    discount_pct = 0
    discount_label = None
    if user:
        ctx = _get_user_plan_context(conn, user)
        if ctx["tier"] in ("student", "scholar"):
            if ctx["billing_cycle"] == "annual":
                discount_pct = int(cfg["annual_member_discount_pct"])
                if discount_pct > 0:
                    discount_label = f"{discount_pct}% Annual Member Discount"
            else:
                discount_pct = int(cfg["monthly_member_discount_pct"])
                if discount_pct > 0:
                    discount_label = f"{discount_pct}% Monthly Member Discount"

    discounted_base = round(base_inr * (1.0 - discount_pct / 100.0), 2)
    gst_pct = 0 if region == "INTL" else int(cfg["gst_pct"])
    gst_inr = round(discounted_base * (gst_pct / 100.0), 2)
    total_inr = round(discounted_base + gst_inr, 2)
    tax_label = "Tax (0% — Export of Services)" if region == "INTL" else f"GST ({gst_pct}%)"

    is_ongoing = str(res.get("study_status") or "").lower() == "ongoing" and res["resource_type"] != "plate"

    return {
        "available": True,
        "pricing_region": region,
        "resource_type": res["resource_type"],
        "resource_id": res["resource_id"],
        "resource_title": res["title"],
        "series_id": res["series_id"],
        "series_name": res["series_name"],
        "tier_band": tier_band,
        "base_price_inr": base_inr,
        "discount_pct": discount_pct,
        "discount_label": discount_label,
        "discounted_base_inr": discounted_base,
        "gst_pct": gst_pct,
        "gst_inr": gst_inr,
        "tax_label": tax_label,
        "total_inr": total_inr,
        "max_redownloads": cfg["max_redownloads"],
        "is_ongoing_snapshot": is_ongoing,
        "already_licensed": existing_lic,
    }


def create_ondemand_razorpay_order(
    conn,
    user: Optional[Dict[str, Any]],
    resource_type: str,
    resource_id: str,
    guest_email: Optional[str] = None,
    guest_name: Optional[str] = None,
    pricing_region: Optional[str] = "IN",
) -> Dict[str, Any]:
    quote = quote_ondemand_pdf(conn, user, resource_type, resource_id, pricing_region=pricing_region)
    if not quote.get("available"):
        raise ValueError(quote.get("reason") or "On-Demand PDF not available.")

    amount_paise = max(100, int(round(quote["total_inr"] * 100)))
    receipt_id = f"fmm_od_{uuid.uuid4().hex[:12]}"
    order_id = f"order_demo_{uuid.uuid4().hex[:12]}"
    mode = "demo"

    if RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET and not RAZORPAY_KEY_ID.startswith("rzp_test_placeholder"):
        try:
            import razorpay
            rzp = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))
            rzp_order = rzp.order.create({
                "amount": amount_paise,
                "currency": "INR",
                "receipt": receipt_id,
                "notes": {
                    "resource_type": quote["resource_type"],
                    "resource_id": quote["resource_id"],
                    "pricing_region": quote["pricing_region"],
                    "user_email": (user.get("email") if user else guest_email) or "",
                },
            })
            order_id = rzp_order["id"]
            mode = "razorpay"
        except Exception as e:
            print(f"[OnDemand] Razorpay order init fallback to demo mode: {e}")

    return {
        "order_id": order_id,
        "amount_paise": amount_paise,
        "currency": "INR",
        "razorpay_key_id": RAZORPAY_KEY_ID or "",
        "mode": mode,
        "quote": quote,
        "prefill": {
            "name": (user.get("full_name") or user.get("name") if user else guest_name) or "",
            "email": (user.get("email") if user else guest_email) or "",
        },
    }


def verify_and_issue_ondemand_license(
    conn,
    user: Optional[Dict[str, Any]],
    resource_type: str,
    resource_id: str,
    razorpay_order_id: str,
    razorpay_payment_id: str,
    razorpay_signature: Optional[str] = None,
    guest_email: Optional[str] = None,
    guest_name: Optional[str] = None,
    pricing_region: Optional[str] = "IN",
) -> Dict[str, Any]:
    ensure_ondemand_schema(conn)
    quote = quote_ondemand_pdf(conn, user, resource_type, resource_id, pricing_region=pricing_region)
    if not quote.get("available"):
        raise ValueError(quote.get("reason") or "On-Demand PDF not available.")

    is_demo_order = str(razorpay_order_id or "").startswith("order_demo_")
    if not is_demo_order and RAZORPAY_KEY_SECRET:
        expected_sig = hmac.new(
            RAZORPAY_KEY_SECRET.encode("utf-8"),
            f"{razorpay_order_id}|{razorpay_payment_id}".encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(expected_sig, str(razorpay_signature or "")):
            raise ValueError("Razorpay payment signature verification failed.")

    uid = str(user.get("sub") or user.get("id") or "") if user else f"guest_{hashlib.md5((guest_email or razorpay_order_id).encode()).hexdigest()[:10]}"
    uemail = (user.get("email") if user else guest_email) or "guest@archive.fivemetalmasonry.com"
    uname = (user.get("full_name") or user.get("name") if user else guest_name) or uemail.split("@")[0]

    lic_id = f"lic_od_{uuid.uuid4().hex[:12]}"
    conn.execute(
        """
        INSERT INTO user_pdf_licenses (
            license_id, user_id, user_email, user_name, resource_type, resource_id, resource_title,
            tier_band, pricing_region, base_amount_inr, discount_pct, gst_amount_inr, total_amount_inr,
            razorpay_order_id, razorpay_payment_id, max_downloads, download_count, status, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 'active', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
        """,
        (
            lic_id, uid, uemail, uname, quote["resource_type"], quote["resource_id"], quote["resource_title"],
            quote["tier_band"], quote["pricing_region"], quote["base_price_inr"], quote["discount_pct"], quote["gst_inr"], quote["total_inr"],
            razorpay_order_id, razorpay_payment_id, quote["max_redownloads"],
        ),
    )
    conn.commit()

    if quote["resource_type"] == "plate":
        dl_url = f"/api/plates/{quote['resource_id']}/download?format=pdf&license_id={lic_id}"
    elif quote["resource_type"] == "series":
        dl_url = f"/api/series/{quote['resource_id']}/pdf?license_id={lic_id}"
    else:
        dl_url = f"/api/studies/{quote['resource_id']}/pdf?license_id={lic_id}"

    return {
        "status": "licensed",
        "license_id": lic_id,
        "resource_title": quote["resource_title"],
        "max_downloads": quote["max_redownloads"],
        "download_url": dl_url,
    }


def list_user_ondemand_licenses(conn, user_id: str) -> List[Dict[str, Any]]:
    ensure_ondemand_schema(conn)
    rows = conn.execute(
        """
        SELECT license_id, resource_type, resource_id, resource_title, tier_band,
               total_amount_inr, max_downloads, download_count, status, created_at
        FROM user_pdf_licenses
        WHERE user_id = ? AND LOWER(status) = 'active'
        ORDER BY created_at DESC;
        """,
        (str(user_id),),
    ).fetchall()
    out = []
    for r in rows:
        lic_id, rtype, rid, rtitle, tband, tot, max_dl, dl_cnt, st, cat = r
        if rtype == "plate":
            dl_url = f"/api/plates/{rid}/download?format=pdf&license_id={lic_id}"
        elif rtype == "series":
            dl_url = f"/api/series/{rid}/pdf?license_id={lic_id}"
        else:
            dl_url = f"/api/studies/{rid}/pdf?license_id={lic_id}"
        out.append({
            "license_id": lic_id,
            "resource_type": rtype,
            "resource_id": rid,
            "resource_title": rtitle,
            "tier_band": tband,
            "total_amount_inr": float(tot or 0),
            "max_downloads": int(max_dl or 3),
            "download_count": int(dl_cnt or 0),
            "remaining_downloads": max(0, int(max_dl or 3) - int(dl_cnt or 0)),
            "download_url": dl_url,
            "created_at": str(cat) if cat else "",
        })
    return out
