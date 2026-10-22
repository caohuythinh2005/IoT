import smtplib
import asyncio
from email.message import EmailMessage
import logging
from app.core.config import settings

logger = logging.getLogger("email_service")

def _send_email_sync(to_email: str, subject: str, content: str):
    """Synchronous sending function to be executed in background executor."""
    smtp_pass = (settings.SMTP_PASSWORD or "").replace(" ", "").strip()
    if not settings.SMTP_USER or settings.SMTP_USER == "your_email@gmail.com" or not smtp_pass or smtp_pass == "your_app_password":
        logger.warning(f"[EMAIL MOCK] Email credentials not configured (SMTP_PASSWORD is still placeholder). Mock sending to {to_email}")
        try:
            print(f"\n==================== [GMAIL MOCK TO: {to_email}] ====================")
            print(f"Subject: {subject}")
            print(f"Body:\n{content}")
            print("===================================================================\n")
        except UnicodeEncodeError:
            print(f"\n[GMAIL MOCK TO: {to_email}] (Unicode content sent)")
        return

    try:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = settings.SMTP_USER
        msg["To"] = to_email
        msg.set_content(content)

        logger.info(f"Connecting to Gmail SMTP {settings.SMTP_HOST}:{settings.SMTP_PORT} as {settings.SMTP_USER}...")
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            server.starttls()
            server.login(settings.SMTP_USER, smtp_pass)
            server.send_message(msg)
            logger.info(f"Email OTP successfully sent to {to_email}!")
            print(f"\n[GMAIL SUCCESS] Email OTP sent to: {to_email}\n")
    except smtplib.SMTPAuthenticationError as auth_err:
        logger.error(f"Gmail Authentication Failed: {auth_err}")
        print(f"\n[GMAIL AUTH ERROR] Bad app password: {auth_err}\n")
    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {e}")
        print(f"\n[GMAIL ERROR] Could not send email to {to_email}: {e}\n")

async def send_email_async(to_email: str, subject: str, content: str):
    """Asynchronous wrapper running SMTP send in thread executor."""
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, _send_email_sync, to_email, subject, content)

async def send_otp_email(to_email: str, otp: str, slot_id: int, expires_at: str):
    subject = f"[Smart Locker] Mã OTP nhận kiện hàng tại Ngăn #{slot_id}"
    content = f"""Xin chào quý khách,

Bưu kiện của bạn đã được giao vào Hệ thống Tủ đồ Thông minh Smart Locker.

THÔNG TIN NHẬN HÀNG:
- Vị trí: Ngăn tủ #{slot_id}
- Mã OTP nhận hàng: {otp}
- Thời gian hết hạn: {expires_at} (Có hiệu lực trong vòng 24 giờ)

HƯỚNG DẪN:
Quý khách vui lòng đến tủ, nhập mã OTP gồm 6 chữ số trên bàn phím để mở ngăn nhận đồ.
Mã OTP chỉ có giá trị sử dụng 01 lần duy nhất.

Trân trọng,
Smart Locker System."""
    await send_email_async(to_email, subject, content)

async def send_brute_force_alert(attempts: int, slot_id: int = None):
    subject = "[CẢNH BÁO KHẨN CẤP] Phát hiện hành vi dò mã Brute-force tại Smart Locker!"
    content = f"""CẢNH BÁO BẢO MẬT HỆ THỐNG:

Hệ thống ghi nhận có người liên tục nhập sai mã OTP quá {attempts} lần quy định tại bàn phím tủ đồ.

HÀNH ĐỘNG HỆ THỐNG ĐÃ KÍCH HOẠT:
1. Đã khóa bàn phím trong vòng {settings.LOCKOUT_SECONDS} giây.
2. Đã bật còi báo động khẩn cấp tại tủ trong 5 giây.
3. Gửi thông báo khẩn này đến email quản trị viên.

Vui lòng kiểm tra camera giám sát hoặc trực tiếp kiểm tra tại tủ đồ.

Thời gian: {asyncio.get_event_loop().time()}
Smart Locker Security Service."""
    await send_email_async(settings.ADMIN_EMAIL, subject, content)
