"""Explicit local recipient demo or SMTP delivery; failures remain retryable."""
import asyncio
import smtplib
import ssl
from email.message import EmailMessage
from app.core.config import settings

def _send_email_sync(to_email, subject, content):
    if settings.DEMO_EMAIL:
        print(f"RECIPIENT DEMO DELIVERY to {to_email}:\n{subject}\n{content}", flush=True)
        return
    message = EmailMessage()
    message["Subject"], message["From"], message["To"] = subject, settings.SMTP_USER, to_email
    message.set_content(content)
    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
        if server.has_extn("STARTTLS"):
            context = ssl.create_default_context()
            if settings.SMTP_HOST in ("127.0.0.1", "localhost"):
                context.check_hostname = False
                context.verify_mode = ssl.CERT_NONE
            server.starttls(context=context)
        if server.has_extn("AUTH") and settings.SMTP_USER and settings.SMTP_PASSWORD:
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        server.send_message(message)

async def send_otp_email(to_email, otp, slot_id, expires_at):
    await asyncio.to_thread(_send_email_sync, to_email, f"Smart Locker: compartment {slot_id}",
        f"Your parcel is ready. Enter {otp} on the locker keypad. Expires at Unix time {expires_at}.")

async def send_brute_force_alert(attempts, slot_id=None):
    await asyncio.to_thread(_send_email_sync, settings.ADMIN_EMAIL, "Smart Locker security alert",
                           f"Pickup authorization blocked after {attempts} failed attempts.")
