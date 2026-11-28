"""
FMM Archive transactional email service (Google Workspace SMTP).

Sends from the archives@ alias, authenticating as the primary account using
a Google App Password. All settings come from environment variables:

  SMTP_HOST        default smtp.gmail.com
  SMTP_PORT        default 587 (STARTTLS)
  SMTP_USER        primary account, e.g. contact@fivemetalmasonry.com
  SMTP_PASSWORD    16-char Google App Password
  MAIL_FROM        default archives@fivemetalmasonry.com
  MAIL_FROM_NAME   default "Indian Iconography Archives"
  APP_BASE_URL     public site URL used in links, e.g. https://archive.example.com

If SMTP_USER / SMTP_PASSWORD are missing, sending is disabled and every
send_* function returns False (callers fall back gracefully).
"""
import os
import smtplib
import ssl
import threading
import config  # noqa: F401  (loads app/.env before reading env vars below)
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr
from html import escape
from typing import Optional

SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "").replace(" ", "")
MAIL_FROM = os.environ.get("MAIL_FROM", "archives@fivemetalmasonry.com")
MAIL_FROM_NAME = os.environ.get("MAIL_FROM_NAME", "Indian Iconography Archives")
APP_BASE_URL = os.environ.get("APP_BASE_URL", "http://localhost:8000").rstrip("/")


def email_enabled() -> bool:
    return bool(SMTP_USER and SMTP_PASSWORD)


def _layout(title: str, body_html: str) -> str:
    return f"""<!doctype html><html><body style="margin:0;background:#f5efe3;font-family:Georgia,'Times New Roman',serif;color:#2b2118;">
<table width="100%" cellpadding="0" cellspacing="0"><tr><td align="center" style="padding:32px 12px;">
<table width="560" cellpadding="0" cellspacing="0" style="background:#fffaf0;border:1px solid #d9c9a3;border-radius:8px;">
<tr><td style="padding:24px 32px;border-bottom:1px solid #d9c9a3;"><div style="font-size:12px;letter-spacing:2.4px;color:#8a6d2f;font-weight:700;">INDIAN ICONOGRAPHY ARCHIVES</div>
<div style="font-size:12px;color:#6b645c;margin-top:3px;">A Digital Research Corpus by Five Metal Masonry</div>
<div style="font-size:22px;margin-top:10px;">{escape(title)}</div></td></tr>
<tr><td style="padding:28px 32px;font-size:16px;line-height:1.6;">{body_html}</td></tr>
<tr><td style="padding:16px 32px;border-top:1px solid #d9c9a3;font-size:12px;color:#7a6a50;line-height:1.5;">
Indian Iconography Archives | A Digital Research Corpus | Five Metal Masonry<br>archives@fivemetalmasonry.com &middot; If you did not expect this email, you can safely ignore it.</td></tr>
</table></td></tr></table></body></html>"""


def _button(url: str, label: str) -> str:
    return (f'<p style="margin:28px 0;"><a href="{escape(url, quote=True)}" '
            f'style="background:#8a6d2f;color:#fff;padding:12px 26px;border-radius:4px;text-decoration:none;">{escape(label)}</a></p>'
            f'<p style="font-size:13px;color:#7a6a50;">Or paste this link into your browser:<br>{escape(url)}</p>')


def send_email(to_email: str, subject: str, html: str, text: str = "") -> bool:
    """Send a single email synchronously. Returns True on success."""
    if not email_enabled():
        print("[email] SMTP not configured; skipping send to", to_email)
        return False
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = formataddr((MAIL_FROM_NAME, MAIL_FROM))
    msg["To"] = to_email
    msg["Reply-To"] = MAIL_FROM
    msg.attach(MIMEText(text or subject, "plain", "utf-8"))
    msg.attach(MIMEText(html, "html", "utf-8"))
    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as server:
            server.starttls(context=ssl.create_default_context())
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(MAIL_FROM, [to_email], msg.as_string())
        return True
    except Exception as e:
        print(f"[email] send to {to_email} failed: {e}")
        return False


def send_async(to_email: str, subject: str, html: str, text: str = "") -> None:
    """Fire-and-forget so API requests are not blocked by SMTP latency."""
    threading.Thread(target=send_email, args=(to_email, subject, html, text), daemon=True).start()


# ---------------------------------------------------------------- templates

def send_magic_link(to_email: str, name: str, token: str, minutes: int = 15) -> bool:
    url = f"{APP_BASE_URL}/api/auth/magic-link/verify?token={token}"
    body = (f"<p>Dear {escape(name)},</p><p>Use the button below to sign in to Indian Iconography Archives "
            f"(A Digital Research Corpus by Five Metal Masonry). "
            f"This link is valid for {minutes} minutes and can be used once.</p>{_button(url, 'Sign in to the Archives')}")
    return send_email(to_email, "Indian Iconography Archives | Your Sign-In Link",
                      _layout("Sign in to the Archives", body),
                      f"INDIAN ICONOGRAPHY ARCHIVES\nA Digital Research Corpus by Five Metal Masonry\n\nSign in to the Archives: {url}\nValid for {minutes} minutes.")


def send_otp_code(to_email: str, code: str, minutes: int = 10) -> bool:
    """Sends a 6-digit one-time verification code using the exact approved specification template."""
    safe_code = escape(str(code).strip())
    body = (
        "<p style='margin:0 0 12px 0;font-size:14px;'>Your one-time verification code is:</p>"
        f"<div style='font-family:monospace;font-size:32px;font-weight:700;letter-spacing:0.28em;"
        f"padding:14px 18px;margin:0 0 18px 0;background:#faf7f1;border:1px solid #d9cbb0;border-radius:8px;"
        f"text-align:center;color:#141210;'>{safe_code}</div>"
        f"<p style='font-size:13px;line-height:1.55;color:#3d3832;'>This code is valid for {minutes} minutes and can be used only once. "
        "Do not share it with anyone. If you did not request this code, you may disregard this email.</p>"
        "<p style='font-size:12.5px;color:#6b645c;margin-top:16px;'>Need assistance? "
        "<a href='mailto:archives@fivemetalmasonry.com' style='color:#8c6a2f;'>archives@fivemetalmasonry.com</a></p>"
    )
    plain = (
        "INDIAN ICONOGRAPHY ARCHIVES\n"
        "A Digital Research Corpus by Five Metal Masonry\n\n"
        f"Your one-time verification code is: {code}\n\n"
        f"This code is valid for {minutes} minutes and can be used only once. "
        "Do not share it with anyone. If you did not request this code, you may disregard this email.\n\n"
        "Need assistance? archives@fivemetalmasonry.com\n\n"
        "Indian Iconography Archives | A Digital Research Corpus | Five Metal Masonry"
    )
    return send_email(
        to_email,
        "Indian Iconography Archives | Your Access Code",
        _layout("Your verification code", body),
        plain,
    )


def send_welcome(to_email: str, name: str, trial_days: int = 7) -> None:
    body = (f"<p>Dear {escape(name)},</p><p>Welcome to <strong>Indian Iconography Archives</strong> &mdash; "
            f"A Digital Research Corpus by Five Metal Masonry. "
            f"Your account is ready and your {trial_days}-day trial membership (including 1 archival PDF download) is active.</p>"
            f"{_button(APP_BASE_URL, 'Enter the Archives')}")
    send_async(
        to_email,
        "Indian Iconography Archives | Welcome to the Archives",
        _layout("Welcome to the Archives", body),
        f"INDIAN ICONOGRAPHY ARCHIVES\nA Digital Research Corpus by Five Metal Masonry\n\n"
        f"Dear {name},\n\nWelcome to Indian Iconography Archives — A Digital Research Corpus by Five Metal Masonry. "
        f"Your {trial_days}-day trial is active: {APP_BASE_URL}",
    )


def send_admin_registration_alert(
    admin_email: str,
    access_type: str,
    full_name: str,
    applicant_email: str,
    contact_number: str,
    whatsapp_opt_in: bool,
    email_updates_opt_in: bool,
    institution_name: Optional[str] = None,
    id_valid_until: Optional[str] = None,
) -> None:
    if not admin_email:
        return
    is_student = access_type == "student"
    kind = "Student" if is_student else "Scholar"
    subject = f"[New {kind} Registration] {full_name}" + (f" — {institution_name}" if is_student and institution_name else "")
    rows = [
        ("Access Type", f"{kind} Access"),
        ("Full Name", full_name),
        ("Email ID", applicant_email),
        ("Contact Number", contact_number),
        ("WhatsApp Communications", "Yes" if whatsapp_opt_in else "No"),
        ("Email Updates / Newsletters", "Yes" if email_updates_opt_in else "No"),
    ]
    if is_student:
        rows.append(("Institution", institution_name or "—"))
        rows.append(("College ID Valid Until", id_valid_until or "—"))
    table_rows = "".join(
        f"<tr><td style='padding:6px 10px;border-bottom:1px solid #ece3d2;color:#6b6254;font-weight:bold'>{escape(k)}</td>"
        f"<td style='padding:6px 10px;border-bottom:1px solid #ece3d2;color:#1f1c18'>{escape(str(v))}</td></tr>"
        for k, v in rows
    )
    body = (
        f"<p>A new <strong>{kind}</strong> registration has been submitted on Indian Iconography Archives "
        f"(A Digital Research Corpus by Five Metal Masonry):</p>"
        f"<table style='width:100%;border-collapse:collapse;margin:14px 0;font-size:14px'>{table_rows}</table>"
        + ("<p>Their College ID proof is ready for review in the Admin tab.</p>" if is_student else "")
        + _button(f"{APP_BASE_URL}/#admin_studio", "Open Admin Registrations")
    )
    plain = (
        "INDIAN ICONOGRAPHY ARCHIVES\nA Digital Research Corpus by Five Metal Masonry\n\n"
        + "\n".join(f"{k}: {v}" for k, v in rows)
        + f"\n\nAdmin panel: {APP_BASE_URL}/#admin_studio"
    )
    send_async(admin_email, subject, _layout(f"New {kind} Registration", body), plain)


def send_trial_reminder(to_email: str, name: str, days_left: int) -> bool:
    """Sends a Day 5 expiring-soon reminder (days_left > 0) or Day 7 trial-ended notice (days_left <= 0)."""
    plans_url = f"{APP_BASE_URL}/#member"
    if days_left > 0:
        day_word = "day" if days_left == 1 else "days"
        subject = f"Indian Iconography Archives | {days_left} {day_word} left in your free trial"
        title = f"{days_left} {day_word} left in your free trial"
        body = (
            f"<p>Dear {escape(name)},</p>"
            f"<p>You have <strong>{days_left} {day_word} remaining</strong> in your 7-day complimentary trial "
            f"of <strong>Indian Iconography Archives</strong> &mdash; A Digital Research Corpus by Five Metal Masonry.</p>"
            f"<p>To keep uninterrupted full access to iconographic studies, textual references, and archival PDF "
            f"downloads, please select a <strong>Student</strong> or <strong>Scholar</strong> membership plan before your trial concludes.</p>"
            f"{_button(plans_url, 'Choose a Membership Plan')}"
        )
        plain = (
            f"INDIAN ICONOGRAPHY ARCHIVES\nA Digital Research Corpus by Five Metal Masonry\n\n"
            f"Dear {name},\n\nYou have {days_left} {day_word} remaining in your 7-day free trial of "
            f"Indian Iconography Archives — A Digital Research Corpus by Five Metal Masonry.\n\n"
            f"Choose a plan to continue: {plans_url}"
        )
    else:
        subject = "Indian Iconography Archives | Your 7-day free trial has ended"
        title = "Your 7-day free trial has ended"
        body = (
            f"<p>Dear {escape(name)},</p>"
            f"<p>Your 7-day complimentary trial of <strong>Indian Iconography Archives</strong> &mdash; "
            f"A Digital Research Corpus by Five Metal Masonry &mdash; has ended.</p>"
            f"<p>Select a <strong>Student</strong> or <strong>Scholar</strong> membership plan "
            f"to restore full viewing access and archival PDF downloads.</p>"
            f"{_button(plans_url, 'Select a Membership Plan')}"
        )
        plain = (
            f"INDIAN ICONOGRAPHY ARCHIVES\nA Digital Research Corpus by Five Metal Masonry\n\n"
            f"Dear {name},\n\nYour 7-day free trial of Indian Iconography Archives — "
            f"A Digital Research Corpus by Five Metal Masonry — has ended.\n\n"
            f"Select a plan to continue: {plans_url}"
        )
    return send_email(to_email, subject, _layout(title, body), plain)


def send_student_application_received(to_email: str, name: str, institution: str) -> None:
    body = (f"<p>Dear {escape(name)},</p><p>We have received your Student membership application "
            f"for <b>{escape(institution)}</b> on Indian Iconography Archives (A Digital Research Corpus by Five Metal Masonry). "
            f"A curator will review your ID and you will be notified by email.</p>")
    send_async(
        to_email,
        "Indian Iconography Archives | Student Application Received",
        _layout("Application received", body),
        "INDIAN ICONOGRAPHY ARCHIVES\nA Digital Research Corpus by Five Metal Masonry\n\n"
        "We received your Student membership application. A curator will review it shortly.",
    )


def send_student_decision(to_email: str, name: str, approved: bool) -> None:
    if approved:
        body = (f"<p>Dear {escape(name)},</p><p>Your Student membership application for Indian Iconography Archives "
                f"(A Digital Research Corpus by Five Metal Masonry) has been <b>approved</b>. "
                f"Sign in and complete payment to activate Student access.</p>{_button(APP_BASE_URL, 'Activate membership')}")
        subject, title = "Indian Iconography Archives | Your Student Application is Approved", "Application approved"
    else:
        body = (f"<p>Dear {escape(name)},</p><p>We were unable to approve your Student membership application. "
                f"Reply to this email if you believe this is a mistake or wish to resubmit.</p>")
        subject, title = "Indian Iconography Archives | Update on Your Student Application", "Application update"
    send_async(
        to_email,
        subject,
        _layout(title, body),
        f"INDIAN ICONOGRAPHY ARCHIVES\nA Digital Research Corpus by Five Metal Masonry\n\n{title}",
    )


def send_payment_receipt(
    to_email: str,
    name: str,
    tier_label: str,
    amount_inr: float,
    invoice_data: Optional[dict] = None,
) -> None:
    if invoice_data:
        inv_no = escape(str(invoice_data.get("invoice_number") or ""))
        inv_date = escape(str(invoice_data.get("invoice_date") or ""))
        order_id = escape(str(invoice_data.get("order_id") or ""))
        payment_id = escape(str(invoice_data.get("payment_id") or ""))
        valid_from = escape(str(invoice_data.get("valid_from") or ""))
        valid_until = escape(str(invoice_data.get("valid_until") or ""))
        sac = escape(str(invoice_data.get("sac_code") or "998439"))
        place_of_supply = escape(str(invoice_data.get("place_of_supply") or ""))
        billing_addr = escape(str(invoice_data.get("billing_address") or ""))
        cust_gstin = escape(str(invoice_data.get("customer_gstin") or ""))
        base_str = f"{invoice_data.get('base_inr', 0):.2f}"
        total_str = f"{invoice_data.get('total_inr', amount_inr):.2f}"
        is_export = invoice_data.get("tax_type") == "EXPORT_ZERO_RATED"
        if is_export:
            inv_heading = f"EXPORT INVOICE (ZERO-RATED SUPPLY UNDER LUT) &mdash; {inv_no}"
            tax_rows = (
                "<tr><td style='padding:6px 0;color:#666;'>Indian GST (Zero-Rated Export under LUT)</td>"
                "<td style='padding:6px 0;text-align:right;'>&#8377;0.00</td></tr>"
            )
        elif invoice_data.get("tax_type") == "CGST+SGST":
            inv_heading = f"TAX INVOICE &mdash; {inv_no}"
            tax_rows = (
                f"<tr><td style='padding:6px 0;color:#666;'>CGST @ 9%</td>"
                f"<td style='padding:6px 0;text-align:right;'>&#8377;{invoice_data.get('cgst_inr', 0):.2f}</td></tr>"
                f"<tr><td style='padding:6px 0;color:#666;'>SGST @ 9%</td>"
                f"<td style='padding:6px 0;text-align:right;'>&#8377;{invoice_data.get('sgst_inr', 0):.2f}</td></tr>"
            )
        else:
            inv_heading = f"TAX INVOICE &mdash; {inv_no}"
            tax_rows = (
                f"<tr><td style='padding:6px 0;color:#666;'>IGST @ 18%</td>"
                f"<td style='padding:6px 0;text-align:right;'>&#8377;{invoice_data.get('igst_inr', 0):.2f}</td></tr>"
            )
        gstin_line = f"<br/>Customer GSTIN: {cust_gstin}" if cust_gstin else ""
        body = (
            f"<p>Dear {escape(name)},</p>"
            f"<p>Thank you. Your <b>{escape(tier_label)}</b> membership is now active.</p>"
            f"<div style='border:1px solid #e5dccb;border-radius:8px;padding:14px 16px;margin:14px 0;background:#faf7f1;font-size:13px;line-height:1.55;'>"
            f"<div style='font-weight:700;color:#8c6a2f;margin-bottom:6px;'>{inv_heading}</div>"
            f"<div><b>Supplier:</b> Five Metal Masonry, 19, 6th Main Road, Dhandeeswaram, Velachery, Chennai &ndash; 600042, Tamil Nadu, India<br/>"
            f"<b>Supplier GSTIN:</b> 33ADGPV3799Q1ZG &middot; <b>SAC:</b> {sac}</div>"
            f"<hr style='border:none;border-top:1px solid #e5dccb;margin:10px 0;'/>"
            f"<div><b>Billed To:</b> {escape(name)} ({escape(to_email)})<br/>"
            f"Address: {billing_addr}<br/>Place of Supply: {place_of_supply}{gstin_line}</div>"
            f"<div style='margin-top:6px;'><b>Invoice Date:</b> {inv_date} &middot; <b>Validity:</b> {valid_from} to {valid_until}<br/>"
            f"<b>Order ID:</b> {order_id} &middot; <b>Payment ID:</b> {payment_id}</div>"
            f"<table style='width:100%;border-collapse:collapse;margin-top:10px;font-size:13px;'>"
            f"<tr><td style='padding:6px 0;color:#666;'>Membership fee (Taxable Value)</td><td style='padding:6px 0;text-align:right;'>&#8377;{base_str}</td></tr>"
            f"{tax_rows}"
            f"<tr style='border-top:1px solid #d9cbb0;font-weight:700;'><td style='padding:8px 0 0;'>Total Paid (INR)</td><td style='padding:8px 0 0;text-align:right;'>&#8377;{total_str}</td></tr>"
            f"</table></div>"
            f"<p style='font-size:12px;color:#666;'>Manual renewal; no automatic debit. For support or invoice queries, email archives@fivemetalmasonry.com.</p>"
            f"{_button(APP_BASE_URL, 'Open the Archives')}"
        )
        send_async(
            to_email,
            f"Indian Iconography Archives | GST Tax Invoice {inv_no} — Membership Activated",
            _layout("GST Tax Invoice & Membership Confirmation", body),
            f"INDIAN ICONOGRAPHY ARCHIVES\nA Digital Research Corpus by Five Metal Masonry\n\n"
            f"Your {tier_label} membership is active. Invoice {inv_no}.",
        )
        return

    body = (f"<p>Dear {escape(name)},</p><p>Thank you. Your <b>{escape(tier_label)}</b> membership "
            f"(&#8377;{amount_inr:.2f}) on Indian Iconography Archives &mdash; A Digital Research Corpus by Five Metal Masonry &mdash; "
            f"is now active.</p>{_button(APP_BASE_URL, 'Open the Archives')}")
    send_async(
        to_email,
        "Indian Iconography Archives | Membership Activated",
        _layout("Membership activated", body),
        f"INDIAN ICONOGRAPHY ARCHIVES\nA Digital Research Corpus by Five Metal Masonry\n\nYour {tier_label} membership is active.",
    )
