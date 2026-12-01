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
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr
from html import escape
from typing import List, Optional, Tuple

SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "").replace(" ", "")
MAIL_FROM = os.environ.get("MAIL_FROM", "archives@fivemetalmasonry.com")
MAIL_FROM_NAME = os.environ.get("MAIL_FROM_NAME", "Indian Iconography Archives")
APP_BASE_URL = (os.environ.get("APP_BASE_URL") or "https://archive.fivemetalmasonry.com").strip().rstrip("/")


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


def send_email(
    to_email: str,
    subject: str,
    html: str,
    text: str = "",
    attachments: Optional[List[Tuple[str, bytes, str]]] = None,
) -> bool:
    """Send a single email synchronously (with optional PDF/binary attachments). Returns True on success."""
    if not email_enabled():
        print("[email] SMTP not configured; skipping send to", to_email)
        return False
    alt = MIMEMultipart("alternative")
    alt.attach(MIMEText(text or subject, "plain", "utf-8"))
    alt.attach(MIMEText(html, "html", "utf-8"))

    if attachments:
        msg = MIMEMultipart("mixed")
        msg.attach(alt)
        for fname, fbytes, subtype in attachments:
            part = MIMEApplication(fbytes, _subtype=subtype or "pdf")
            part.add_header("Content-Disposition", "attachment", filename=fname)
            msg.attach(part)
    else:
        msg = alt

    msg["Subject"] = subject
    msg["From"] = formataddr((MAIL_FROM_NAME, MAIL_FROM))
    msg["To"] = to_email
    msg["Reply-To"] = MAIL_FROM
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


def send_student_decision(
    to_email: str,
    name: str,
    approved: bool,
    payment_url: Optional[str] = None,
    payment_due_str: Optional[str] = None,
    rejection_reason: Optional[str] = None,
) -> None:
    pay_link = payment_url or f"{APP_BASE_URL}/membership"
    if approved:
        due_note = (
            f"Please complete your Student Scholar membership payment within <b>48 hours</b> "
            f"(by <b>{escape(payment_due_str)}</b>) using the button below."
            if payment_due_str
            else "Please complete your Student Scholar membership payment within <b>48 hours</b> using the button below."
        )
        body = (
            f"<p>Dear {escape(name)},</p>"
            f"<p>Your Student membership ID verification for Indian Iconography Archives "
            f"(A Digital Research Corpus by Five Metal Masonry) has been <b>approved</b>.</p>"
            f"<p>{due_note} We will send helpful reminders at 24 hours and 36 hours if payment is still pending.</p>"
            f"{_button(pay_link, 'Complete Student Payment (48h Link)')}"
            f"<p style='font-size:12.5px;color:#555;'>For security, this direct email payment link expires after 48 hours "
            f"and your application will move to <b>Dormant</b> if unpaid. Your Student ID approval remains on file, so "
            f"you may still return to <a href='{APP_BASE_URL}/membership'>{APP_BASE_URL}/membership</a> anytime, sign in, "
            f"and complete payment to self-activate automatically.</p>"
        )
        subject, title = "Indian Iconography Archives | Student ID Approved — Complete Payment Within 48 Hours", "Student ID approved"
        plain = (
            f"INDIAN ICONOGRAPHY ARCHIVES\nA Digital Research Corpus by Five Metal Masonry\n\n"
            f"Your Student ID has been approved. Please complete payment within 48 hours: {pay_link}"
        )
    else:
        reason_html = (
            f"<p><b>Reviewer note:</b> {escape(rejection_reason)}</p>"
            if rejection_reason and rejection_reason.strip()
            else ""
        )
        body = (
            f"<p>Dear {escape(name)},</p>"
            f"<p>We were unable to approve your Student membership application at this time.</p>"
            f"{reason_html}"
            f"<p>You may reply to this email or contact <b>archives@fivemetalmasonry.com</b> if you believe this is a mistake "
            f"or wish to resubmit a clearer Student ID document.</p>"
        )
        subject, title = "Indian Iconography Archives | Update on Your Student Application", "Application update"
        plain = (
            f"INDIAN ICONOGRAPHY ARCHIVES\nA Digital Research Corpus by Five Metal Masonry\n\n"
            f"We were unable to approve your Student membership application."
            + (f"\nNote: {rejection_reason}" if rejection_reason else "")
        )
    send_async(to_email, subject, _layout(title, body), plain)


def send_student_payment_reminder(
    to_email: str,
    name: str,
    hours_remaining: int,
    payment_url: str,
    payment_due_str: str,
    is_final: bool = False,
) -> None:
    if is_final:
        subject = f"Indian Iconography Archives | Final Reminder: {hours_remaining}h Left to Activate Student Access"
        title = f"Final reminder — {hours_remaining} hours remaining"
        lead = (
            f"This is your final reminder: you have approximately <b>{hours_remaining} hours</b> remaining "
            f"(until <b>{escape(payment_due_str)}</b>) to complete your Student Scholar membership payment before "
            f"this direct payment link expires and your application moves to <b>Dormant</b>."
        )
    else:
        subject = f"Indian Iconography Archives | Reminder: Complete Your Student Payment ({hours_remaining}h Remaining)"
        title = f"Payment reminder — {hours_remaining} hours remaining"
        lead = (
            f"Your Student ID is approved! You have approximately <b>{hours_remaining} hours</b> remaining "
            f"(until <b>{escape(payment_due_str)}</b>) to complete payment and activate Student Scholar access."
        )
    body = (
        f"<p>Dear {escape(name)},</p>"
        f"<p>{lead}</p>"
        f"{_button(payment_url, 'Complete Student Payment')}"
        f"<p style='font-size:12.5px;color:#555;'>If the 48-hour window passes, you can still return to "
        f"<a href='{APP_BASE_URL}/membership'>{APP_BASE_URL}/membership</a>, sign in, and pay anytime to self-activate automatically.</p>"
    )
    plain = (
        f"INDIAN ICONOGRAPHY ARCHIVES\n\nDear {name},\n\n"
        f"{hours_remaining} hours remaining (until {payment_due_str}) to complete your Student payment: {payment_url}"
    )
    send_async(to_email, subject, _layout(title, body), plain)


def send_student_dormant_notice(to_email: str, name: str) -> None:
    mem_url = f"{APP_BASE_URL}/membership"
    body = (
        f"<p>Dear {escape(name)},</p>"
        f"<p>The 48-hour payment window for your approved Student membership application has now closed, "
        f"the direct email payment link has expired, and your application status has been moved to <b>Dormant</b>.</p>"
        f"<p><b>Good news:</b> Your Student ID verification remains approved on file — you do not need to re-upload your ID. "
        f"Whenever you are ready, simply visit the Membership page, sign in with this email, and complete payment; "
        f"your Student Scholar access will <b>activate automatically</b>.</p>"
        f"{_button(mem_url, 'Return to Membership Page')}"
    )
    plain = (
        f"INDIAN ICONOGRAPHY ARCHIVES\n\nDear {name},\n\n"
        f"Your 48-hour payment window has expired and your Student application is now Dormant. "
        f"Your Student ID approval remains on file — sign in anytime at {mem_url} and complete payment to self-activate automatically."
    )
    send_async(
        to_email,
        "Indian Iconography Archives | Student Application Moved to Dormant",
        _layout("Application paused (Dormant)", body),
        plain,
    )


def send_student_activated_notice(to_email: str, name: str, valid_until_str: Optional[str] = None) -> None:
    until_txt = f" through <b>{escape(valid_until_str)}</b>" if valid_until_str else ""
    body = (
        f"<p>Dear {escape(name)},</p>"
        f"<p>Your <b>Student Scholar</b> membership on Indian Iconography Archives is now <b>active</b>{until_txt}. "
        f"You have full access to archival plates, iconography studies, and PDF downloads.</p>"
        f"{_button(APP_BASE_URL, 'Explore the Archives')}"
    )
    plain = (
        f"INDIAN ICONOGRAPHY ARCHIVES\n\nDear {name},\n\n"
        f"Your Student Scholar membership is now active. Visit {APP_BASE_URL} to explore the Archives."
    )
    send_async(
        to_email,
        "Indian Iconography Archives | Student Scholar Membership Activated",
        _layout("Student membership active", body),
        plain,
    )


def _build_gst_invoice_pdf_bytes(
    name: str,
    to_email: str,
    tier_label: str,
    amount_inr: float,
    invoice_data: dict,
) -> Optional[bytes]:
    """Generates a clean, zero-dependency, print-ready A4 vector GST Tax Invoice PDF (PDF 1.4)."""
    try:
        def _pdf_esc(s: str) -> str:
            clean = "".join(ch if 32 <= ord(ch) <= 126 else " " for ch in str(s or ""))
            return clean.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

        inv_no = str(invoice_data.get("invoice_number") or "FMM-INV")
        inv_date = str(invoice_data.get("invoice_date") or "")
        order_id = str(invoice_data.get("order_id") or "")
        payment_id = str(invoice_data.get("payment_id") or "")
        valid_from = str(invoice_data.get("valid_from") or "")
        valid_until = str(invoice_data.get("valid_until") or "")
        sac = str(invoice_data.get("sac_code") or "998439")
        tax_type = str(invoice_data.get("tax_type") or "CGST+SGST")
        place_of_supply = str(invoice_data.get("place_of_supply") or "")
        billing_addr = str(invoice_data.get("billing_address") or "")
        cust_gstin = str(invoice_data.get("customer_gstin") or "").strip()
        base_inr = float(invoice_data.get("base_inr") or 0.0)
        cgst_inr = float(invoice_data.get("cgst_inr") or 0.0)
        sgst_inr = float(invoice_data.get("sgst_inr") or 0.0)
        igst_inr = float(invoice_data.get("igst_inr") or 0.0)
        total_inr = float(invoice_data.get("total_inr") or amount_inr)
        is_export = tax_type == "EXPORT_ZERO_RATED"

        # A4 in PDF points: 595 x 842
        ops: List[str] = []

        def txt(x: float, y: float, s: str, size: float = 10, bold: bool = False, rgb=(0.13, 0.11, 0.08)):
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

        def hline(x1: float, x2: float, y: float, rgb=(0.85, 0.79, 0.64), lw: float = 0.8):
            ops.append(f"{rgb[0]:.3f} {rgb[1]:.3f} {rgb[2]:.3f} RG {lw:.2f} w {x1:.1f} {y:.1f} m {x2:.1f} {y:.1f} l S")

        GOLD = (0.54, 0.43, 0.18)
        INK = (0.13, 0.11, 0.08)
        MUTED = (0.42, 0.37, 0.31)
        LINE = (0.85, 0.79, 0.64)
        BOX = (0.98, 0.96, 0.92)
        WHITE = (1.0, 1.0, 1.0)

        # Header
        txt(52, 785, "INDIAN ICONOGRAPHY ARCHIVES", 12, bold=True, rgb=GOLD)
        txt(52, 769, "A Digital Research Corpus by Five Metal Masonry  |  https://archive.fivemetalmasonry.com", 8.5, rgb=MUTED)
        doc_title = "EXPORT INVOICE (LUT)" if is_export else "GST TAX INVOICE"
        txt(395, 783, doc_title, 15, bold=True, rgb=INK)
        hline(52, 543, 756, rgb=GOLD, lw=1.4)

        # Info box
        rect(52, 640, 491, 104, fill_rgb=BOX, stroke_rgb=LINE, lw=0.8)
        txt(64, 728, "BILLED TO", 8.5, bold=True, rgb=GOLD)
        txt(315, 728, "INVOICE DETAILS", 8.5, bold=True, rgb=GOLD)

        txt(64, 711, (name or "Archive Member")[:42], 10.5, bold=True, rgb=INK)
        txt(64, 696, (to_email or "")[:45], 9, rgb=MUTED)
        txt(64, 681, (billing_addr or place_of_supply)[:48], 8.5, rgb=MUTED)
        if cust_gstin:
            txt(64, 666, f"Customer GSTIN: {cust_gstin}", 8.5, rgb=INK)
            txt(64, 652, f"Place of Supply: {place_of_supply}", 8.5, rgb=MUTED)
        else:
            txt(64, 666, f"Place of Supply: {place_of_supply}", 8.5, rgb=MUTED)

        meta_rows = [
            ("Invoice No:", inv_no),
            ("Invoice Date:", inv_date),
            ("Order ID:", order_id),
            ("Payment ID:", payment_id),
            ("SAC Code:", sac),
        ]
        my = 711
        for k, v in meta_rows:
            txt(315, my, k, 8.5, bold=True, rgb=MUTED)
            txt(390, my, v[:30], 8.5, rgb=INK)
            my -= 14

        # Line items header
        rect(52, 594, 491, 24, fill_rgb=GOLD)
        txt(64, 603, "DESCRIPTION OF DIGITAL SERVICE", 9, bold=True, rgb=WHITE)
        txt(455, 603, "AMOUNT (INR)", 9, bold=True, rgb=WHITE)

        # Service row
        txt(64, 572, f"{tier_label} - Online Archival Access (SAC {sac})", 10, bold=True, rgb=INK)
        txt(458, 572, f"INR {base_inr:,.2f}", 10, bold=True, rgb=INK)
        txt(64, 557, f"Validity: {valid_from} to {valid_until}  |  Manual renewal; no automatic debit", 8.5, rgb=MUTED)
        hline(52, 543, 542, rgb=LINE, lw=0.7)

        # Tax rows
        gst_rate = float(invoice_data.get("gst_rate_pct") if invoice_data.get("gst_rate_pct") is not None else 18)
        half_rate = gst_rate / 2.0
        half_lbl = f"{half_rate:g}%"
        full_lbl = f"{gst_rate:g}%"
        ty = 522
        if is_export:
            txt(290, ty, "Indian GST (Zero-Rated Export under LUT)", 9.5, rgb=MUTED)
            txt(468, ty, "INR 0.00", 9.5, rgb=INK)
            ty -= 18
        elif tax_type == "CGST+SGST":
            txt(325, ty, f"CGST @ {half_lbl}", 9.5, rgb=MUTED)
            txt(468, ty, f"INR {cgst_inr:,.2f}", 9.5, rgb=INK)
            ty -= 18
            txt(325, ty, f"SGST @ {half_lbl}", 9.5, rgb=MUTED)
            txt(468, ty, f"INR {sgst_inr:,.2f}", 9.5, rgb=INK)
            ty -= 18
        else:
            txt(325, ty, f"IGST @ {full_lbl}", 9.5, rgb=MUTED)
            txt(468, ty, f"INR {igst_inr:,.2f}", 9.5, rgb=INK)
            ty -= 18

        hline(285, 543, ty + 6, rgb=GOLD, lw=1.2)
        ty -= 12
        txt(325, ty, "Total Paid (INR)", 11.5, bold=True, rgb=INK)
        txt(455, ty, f"INR {total_inr:,.2f}", 11.5, bold=True, rgb=GOLD)

        # Footer
        hline(52, 543, 76, rgb=LINE, lw=0.7)
        txt(52, 60, "Five Metal Masonry  |  Indian Iconography Archives  |  archives@fivemetalmasonry.com", 8.5, rgb=MUTED)
        txt(52, 46, "Computer-generated tax invoice. No physical signature required.  https://archive.fivemetalmasonry.com", 8, rgb=MUTED)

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
    except Exception as e:
        print(f"[email] GST invoice PDF generation failed: {e}")
        return None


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
        sup_name = escape(str(invoice_data.get("supplier_legal_name") or "Five Metal Masonry"))
        sup_addr = escape(str(invoice_data.get("supplier_address") or "19, 6th Main Road, Dhandeeswaram, Velachery, Chennai – 600042, Tamil Nadu, India"))
        sup_gstin = escape(str(invoice_data.get("supplier_gstin") or "33ADGPV3799Q1ZG"))
        gst_rate = float(invoice_data.get("gst_rate_pct") if invoice_data.get("gst_rate_pct") is not None else 18)
        half_lbl = f"{gst_rate / 2.0:g}%"
        full_lbl = f"{gst_rate:g}%"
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
                f"<tr><td style='padding:6px 0;color:#666;'>CGST @ {half_lbl}</td>"
                f"<td style='padding:6px 0;text-align:right;'>&#8377;{invoice_data.get('cgst_inr', 0):.2f}</td></tr>"
                f"<tr><td style='padding:6px 0;color:#666;'>SGST @ {half_lbl}</td>"
                f"<td style='padding:6px 0;text-align:right;'>&#8377;{invoice_data.get('sgst_inr', 0):.2f}</td></tr>"
            )
        else:
            inv_heading = f"TAX INVOICE &mdash; {inv_no}"
            tax_rows = (
                f"<tr><td style='padding:6px 0;color:#666;'>IGST @ {full_lbl}</td>"
                f"<td style='padding:6px 0;text-align:right;'>&#8377;{invoice_data.get('igst_inr', 0):.2f}</td></tr>"
            )
        gstin_line = f"<br/>Customer GSTIN: {cust_gstin}" if cust_gstin else ""
        body = (
            f"<p>Dear {escape(name)},</p>"
            f"<p>Thank you. Your <b>{escape(tier_label)}</b> membership is now active.</p>"
            f"<div style='border:1px solid #e5dccb;border-radius:8px;padding:14px 16px;margin:14px 0;background:#faf7f1;font-size:13px;line-height:1.55;'>"
            f"<div style='font-weight:700;color:#8c6a2f;margin-bottom:6px;'>{inv_heading}</div>"
            f"<div><b>Supplier:</b> {sup_name}, {sup_addr}<br/>"
            f"<b>Supplier GSTIN:</b> {sup_gstin} &middot; <b>SAC:</b> {sac}</div>"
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
        pdf_bytes = invoice_data.get("pdf_bytes_override") or _build_gst_invoice_pdf_bytes(name, to_email, tier_label, amount_inr, invoice_data)
        safe_fn = (invoice_data.get("invoice_number") or "FMM-GST-Invoice").replace("/", "-")
        atts = [(f"{safe_fn}.pdf", pdf_bytes, "pdf")] if pdf_bytes else None
        return send_email(
            to_email,
            f"Indian Iconography Archives | GST Tax Invoice {inv_no} — Membership Activated",
            _layout("GST Tax Invoice & Membership Confirmation", body),
            f"INDIAN ICONOGRAPHY ARCHIVES\nA Digital Research Corpus by Five Metal Masonry\n\n"
            f"Your {tier_label} membership is active. Invoice {inv_no} is attached as a PDF.",
            attachments=atts,
        )

    body = (f"<p>Dear {escape(name)},</p><p>Thank you. Your <b>{escape(tier_label)}</b> membership "
            f"(&#8377;{amount_inr:.2f}) on Indian Iconography Archives &mdash; A Digital Research Corpus by Five Metal Masonry &mdash; "
            f"is now active.</p>{_button(APP_BASE_URL, 'Open the Archives')}")
    return send_email(
        to_email,
        "Indian Iconography Archives | Membership Activated",
        _layout("Membership activated", body),
        f"INDIAN ICONOGRAPHY ARCHIVES\nA Digital Research Corpus by Five Metal Masonry\n\nYour {tier_label} membership is active.",
    )



def send_subscription_lifecycle_email(
    to_email: str,
    name: str,
    event_kind: str,
    details: dict,
) -> bool:
    """
    Sends transactional recurring-payment lifecycle emails (Page 20 spec):
    mandate_authorised | upcoming_debit | failure_halted | cancellation_confirmed | plan_completion
    """
    if not to_email:
        return False
    amt_str = f"&#8377;{float(details.get('amount_inr') or 0):,.2f}"
    paid_through = escape(str(details.get("paid_through") or ""))
    next_date = escape(str(details.get("next_debit_date") or ""))
    plan_lbl = escape(str(details.get("plan_label") or "Archive Membership"))
    term_str = escape(str(details.get("term_label") or ""))
    manage_url = f"{APP_BASE_URL}/membership"

    if event_kind == "mandate_authorised":
        subject = f"Indian Iconography Archives | Automatic Renewal Authorised ({plan_lbl})"
        title = "Automatic Renewal Authorised"
        body = (
            f"<p>Dear {escape(name)},</p>"
            f"<p>Your automatic renewal mandate for <b>{plan_lbl}</b> has been authorised.</p>"
            f"<p><b>Recurring Amount:</b> {amt_str} &middot; <b>Authorised Term:</b> {term_str}<br/>"
            f"<b>Next Scheduled Debit:</b> {next_date or 'Per billing schedule'}</p>"
            f"<p style='font-size:12.5px;color:#666;'>You can cancel future automatic debits at any time from your Membership profile.</p>"
            f"{_button(manage_url, 'Manage Renewal')}"
        )
    elif event_kind == "upcoming_debit":
        subject = f"Indian Iconography Archives | Upcoming Automatic Renewal ({amt_str})"
        title = "Upcoming Automatic Renewal Reminder"
        body = (
            f"<p>Dear {escape(name)},</p>"
            f"<p>This is a reminder that your <b>{plan_lbl}</b> automatic renewal of <b>{amt_str}</b> is scheduled on <b>{next_date}</b>.</p>"
            f"<p style='font-size:12.5px;color:#666;'>If you prefer not to renew automatically, you may cancel anytime from your Membership profile.</p>"
            f"{_button(manage_url, 'Review Renewal Settings')}"
        )
    elif event_kind == "failure_halted":
        subject = "Indian Iconography Archives | Action Needed: Renewal Payment Unsuccessful"
        title = "Renewal Payment Could Not Be Processed"
        body = (
            f"<p>Dear {escape(name)},</p>"
            f"<p>Your recent automatic renewal for <b>{plan_lbl}</b> ({amt_str}) could not be completed. "
            f"Your existing paid membership remains active through <b>{paid_through or 'the end of your paid period'}</b>.</p>"
            f"<p>Please sign in to your Membership profile to review recovery options or renew manually.</p>"
            f"{_button(manage_url, 'Sign In & Manage Renewal')}"
        )
    elif event_kind == "cancellation_confirmed":
        subject = "Indian Iconography Archives | Automatic Renewal Cancelled"
        title = "Automatic Renewal Stopped"
        body = (
            f"<p>Dear {escape(name)},</p>"
            f"<p>Your automatic renewal for <b>{plan_lbl}</b> has been cancelled. No future automatic debits will occur.</p>"
            f"<p>Your paid membership remains active until <b>{paid_through or 'the end of your current paid period'}</b>. "
            f"Cancellation is not a refund request; prior payments remain governed by our published Membership, Cancellation &amp; Refund Policy.</p>"
            f"{_button(manage_url, 'Open the Archives')}"
        )
    else:
        subject = f"Indian Iconography Archives | Authorised Renewal Term Ending ({plan_lbl})"
        title = "Authorised Renewal Term Completing"
        body = (
            f"<p>Dear {escape(name)},</p>"
            f"<p>Your authorised automatic renewal term for <b>{plan_lbl}</b> is completing. "
            f"No further automatic debits will occur without your fresh consent.</p>"
            f"{_button(manage_url, 'Choose Renewal Option')}"
        )
    return send_email(to_email, subject, _layout(title, body), f"{title} — {plan_lbl}. Manage at {manage_url}")
