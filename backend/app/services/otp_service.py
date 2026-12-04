"""Secure Citizen OTP generation, hashed persistence, real SMTP/SMS delivery, and verification."""
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
import hashlib
import hmac
import logging
import secrets
import smtplib
from typing import Optional
import httpx
from sqlalchemy import desc, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import create_citizen_verification_token
from app.models.otp import OtpVerification

logger = logging.getLogger(__name__)


class OtpError(Exception):
    """Base OTP error with HTTP status code."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _hash_otp(session_id: str, mobile: str, otp: str) -> str:
    msg = f"{session_id}:{mobile}:{otp}".encode("utf-8")
    return hmac.new(settings.SECRET_KEY.encode("utf-8"), msg, hashlib.sha256).hexdigest()


def _mask_contact(channel: str, email: str, mobile: str) -> str:
    if channel == "email":
        local, _, domain = email.partition("@")
        prefix = local[:2] if len(local) >= 2 else local[:1]
        return f"{prefix}***@{domain}"
    return f"******{mobile[-4:]}"


async def send_email_message(recipient_email: str, subject: str, body: str) -> None:
    """Send a real email via configured Gmail/SMTP credentials."""
    if not (settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD):
        raise OtpError(
            "Email service is not configured. Set SMTP_HOST, SMTP_USER, and SMTP_PASSWORD in backend/.env.",
            status_code=503,
        )
    if settings.SMTP_USER.startswith("your_") or settings.SMTP_PASSWORD.startswith("your_"):
        raise OtpError(
            "Email service has placeholder SMTP credentials. Configure real Gmail App Password in backend/.env.",
            status_code=503,
        )

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.SMTP_FROM_EMAIL or settings.SMTP_USER
    msg["To"] = recipient_email
    msg.set_content(body)
    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
    except Exception as exc:
        logger.exception("SMTP email delivery failed")
        raise OtpError(f"Failed to send email via SMTP: {exc}", status_code=502) from exc


async def send_sms_message(
    mobile: str,
    body: str,
    *,
    fast2sms_route: str = "q",
    otp_value: Optional[str] = None,
) -> None:
    """Send a real SMS via configured Twilio or Fast2SMS credentials."""
    provider = (settings.SMS_PROVIDER or "twilio").strip().lower()
    if provider == "fast2sms":
        api_key = (settings.FAST2SMS_API_KEY or "").strip()
        if not api_key or api_key.startswith("replace_with"):
            raise OtpError(
                "SMS service (Fast2SMS) is not configured. Set FAST2SMS_API_KEY in backend/.env.",
                status_code=503,
            )
        payload = (
            {"route": "otp", "variables_values": otp_value, "numbers": mobile}
            if fast2sms_route == "otp" and otp_value is not None
            else {"route": "q", "message": body, "numbers": mobile}
        )
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.post(
                    "https://www.fast2sms.com/dev/bulkV2",
                    headers={"authorization": api_key, "Content-Type": "application/json"},
                    json=payload,
                )
                if resp.status_code >= 400:
                    raise OtpError(f"Fast2SMS rejected request ({resp.status_code}).", status_code=502)
        except OtpError:
            raise
        except Exception as exc:
            logger.exception("Fast2SMS delivery failed")
            raise OtpError(f"Failed to send SMS via Fast2SMS: {exc}", status_code=502) from exc
        return

    # Default: Twilio SMS
    sid = (settings.TWILIO_ACCOUNT_SID or "").strip()
    token = (settings.TWILIO_AUTH_TOKEN or "").strip()
    sender = (settings.TWILIO_FROM_NUMBER or "").strip()
    if not (sid and token and sender) or sid.startswith("replace_with"):
        raise OtpError(
            "SMS service (Twilio) is not configured. Set TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, and TWILIO_FROM_NUMBER in backend/.env.",
            status_code=503,
        )
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
                auth=(sid, token),
                data={
                    "From": sender,
                    "To": f"+91{mobile}",
                    "Body": body,
                },
            )
            if resp.status_code >= 400:
                raise OtpError(f"Twilio SMS delivery failed ({resp.status_code}).", status_code=502)
    except OtpError:
        raise
    except Exception as exc:
        logger.exception("Twilio SMS delivery failed")
        raise OtpError(f"Failed to send SMS via Twilio: {exc}", status_code=502) from exc


async def _send_email_otp(recipient_email: str, full_name: str, otp: str) -> None:
    await send_email_message(
        recipient_email=recipient_email,
        subject="CivicPredict Bhubaneswar — Citizen Verification OTP",
        body=(
            f"Hello {full_name},\n\n"
            f"Your CivicPredict Bhubaneswar verification OTP is: {otp}\n"
            f"This code expires in {settings.OTP_TTL_SECONDS // 60} minutes and can only be used once.\n\n"
            "If you did not request this, please ignore this email."
        ),
    )


async def _send_sms_otp(mobile: str, otp: str) -> None:
    await send_sms_message(
        mobile=mobile,
        body=f"Your CivicPredict Bhubaneswar verification OTP is {otp}. Valid for 5 minutes.",
        fast2sms_route="otp",
        otp_value=otp,
    )


class OtpService:
    """Manages secure OTP lifecycle in PostgreSQL/SQLite with real Email/SMS delivery."""

    @staticmethod
    async def send_otp(
        db: AsyncSession,
        session_id: str,
        full_name: str,
        email: str,
        mobile: str,
        channel: str,
        client_ip: Optional[str] = None,
    ) -> dict:
        now = _utc_now()
        window_start = now - timedelta(seconds=settings.OTP_RATE_LIMIT_WINDOW_SECONDS)

        # 1. Rate-limit check per mobile number
        rate_count = (
            await db.execute(
                select(func.count(OtpVerification.id)).where(
                    OtpVerification.mobile == mobile,
                    OtpVerification.created_at >= window_start,
                )
            )
        ).scalar() or 0
        if rate_count >= settings.OTP_RATE_LIMIT_MAX_REQUESTS:
            raise OtpError(
                "Too many OTP requests for this mobile number. Please try again after 15 minutes.",
                status_code=429,
            )

        # 2. Enforce 60-second resend cooldown
        latest_res = await db.execute(
            select(OtpVerification)
            .where(OtpVerification.mobile == mobile, OtpVerification.is_used == False)  # noqa: E712
            .order_by(desc(OtpVerification.created_at))
            .limit(1)
        )
        latest = latest_res.scalars().first()
        if latest:
            resend_at = _as_utc(latest.resend_available_at)
            if now < resend_at:
                wait_secs = int((resend_at - now).total_seconds()) + 1
                raise OtpError(
                    f"Please wait {wait_secs}s before requesting another OTP.",
                    status_code=429,
                )

        # 3. Generate cryptographically secure 6-digit OTP and send via real provider
        otp = f"{secrets.randbelow(1_000_000):06d}"
        target_contact = email.strip().lower() if channel == "email" else f"+91{mobile}"

        if channel == "email":
            await _send_email_otp(email.strip(), full_name.strip(), otp)
        else:
            await _send_sms_otp(mobile, otp)

        # 4. Invalidate prior unused OTPs for this session/mobile and store salted hash
        await db.execute(
            update(OtpVerification)
            .where(
                OtpVerification.session_id == session_id,
                OtpVerification.mobile == mobile,
                OtpVerification.is_used == False,  # noqa: E712
            )
            .values(is_used=True)
        )

        record = OtpVerification(
            session_id=session_id,
            full_name=full_name.strip(),
            email=email.strip().lower(),
            mobile=mobile,
            channel=channel,
            target_contact=target_contact,
            otp_hash=_hash_otp(session_id, mobile, otp),
            expires_at=now + timedelta(seconds=settings.OTP_TTL_SECONDS),
            resend_available_at=now + timedelta(seconds=settings.OTP_RESEND_COOLDOWN_SECONDS),
            attempts=0,
            is_used=False,
            client_ip=client_ip,
        )
        db.add(record)
        await db.commit()

        return {
            "sent": True,
            "channel": channel,
            "masked_destination": _mask_contact(channel, email.strip().lower(), mobile),
            "expires_in_seconds": settings.OTP_TTL_SECONDS,
            "resend_cooldown_seconds": settings.OTP_RESEND_COOLDOWN_SECONDS,
        }

    @staticmethod
    async def verify_otp(
        db: AsyncSession,
        session_id: str,
        mobile: str,
        otp: str,
    ) -> dict:
        now = _utc_now()
        res = await db.execute(
            select(OtpVerification)
            .where(
                OtpVerification.session_id == session_id,
                OtpVerification.mobile == mobile,
                OtpVerification.is_used == False,  # noqa: E712
            )
            .order_by(desc(OtpVerification.created_at))
            .limit(1)
        )
        record = res.scalars().first()
        if not record:
            raise OtpError(
                "No active OTP found for this session. Please request a new OTP.",
                status_code=400,
            )

        if now > _as_utc(record.expires_at):
            record.is_used = True
            await db.commit()
            raise OtpError("OTP has expired (5-minute limit). Please request a new OTP.", status_code=400)

        if record.attempts >= settings.OTP_MAX_ATTEMPTS:
            record.is_used = True
            await db.commit()
            raise OtpError(
                "Maximum OTP verification attempts (5) exceeded. Please request a new OTP.",
                status_code=429,
            )

        expected_hash = _hash_otp(session_id, mobile, otp)
        if not hmac.compare_digest(record.otp_hash, expected_hash):
            record.attempts += 1
            if record.attempts >= settings.OTP_MAX_ATTEMPTS:
                record.is_used = True
            await db.commit()
            remaining = max(0, settings.OTP_MAX_ATTEMPTS - record.attempts)
            raise OtpError(
                f"Invalid OTP. {remaining} attempt(s) remaining." if remaining > 0 else "Maximum attempts exceeded. Please request a new OTP.",
                status_code=400 if remaining > 0 else 429,
            )

        # One-time use: mark verified & consumed
        record.is_used = True
        record.verified_at = now
        await db.commit()

        token = create_citizen_verification_token(
            session_id=session_id,
            full_name=record.full_name,
            email=record.email,
            mobile=record.mobile,
            channel=record.channel,
        )
        return {
            "verified": True,
            "mobile": record.mobile,
            "email": record.email,
            "verification_token": token,
            "expires_in_seconds": settings.OTP_VERIFICATION_TOKEN_MINUTES * 60,
        }

    @staticmethod
    async def send_tracking_notification(
        *,
        channel: str,
        full_name: str,
        email: str,
        mobile: str,
        complaint_number: str,
        title: str,
        department_name: str,
        ward_name: str,
    ) -> dict:
        """Send complaint tracking number to the citizen via Email and/or SMS without failing registration."""
        channels = ["email", "sms"] if channel == "both" else [channel]
        sent_channels: list[str] = []
        errors: list[str] = []

        for ch in channels:
            try:
                if ch == "email":
                    await send_email_message(
                        recipient_email=email.strip(),
                        subject=f"CivicPredict Bhubaneswar — Complaint Registered ({complaint_number})",
                        body=(
                            f"Hello {full_name},\n\n"
                            "Your civic grievance has been registered successfully.\n\n"
                            f"Tracking Number: {complaint_number}\n"
                            f"Subject: {title}\n"
                            f"Assigned Wing: {department_name}\n"
                            f"Ward: {ward_name}\n\n"
                            "Use your Tracking Number on the CivicPredict Citizen Portal to track status updates."
                        ),
                    )
                else:
                    await send_sms_message(
                        mobile=mobile.strip(),
                        body=(
                            f"CivicPredict Bhubaneswar: Complaint registered. "
                            f"Tracking No: {complaint_number}. "
                            f"Wing: {department_name}. Keep this ID to track status."
                        ),
                    )
                sent_channels.append(ch)
            except OtpError as exc:
                logger.warning(
                    "Tracking notification (%s) failed for %s: %s",
                    ch,
                    complaint_number,
                    exc.message,
                )
                errors.append(f"{ch.upper()}: {exc.message}")

        if sent_channels:
            masked = [
                _mask_contact(ch, email.strip().lower(), mobile.strip()) for ch in sent_channels
            ]
            detail = f"Tracking number sent via {' & '.join(c.upper() for c in sent_channels)} to {', '.join(masked)}."
            if errors:
                detail += f" (Partial failure: {'; '.join(errors)})"
            return {
                "sent": True,
                "channel": "+".join(sent_channels),
                "detail": detail,
            }

        return {
            "sent": False,
            "channel": channel,
            "detail": f"Tracking number could not be delivered ({'; '.join(errors)}).",
        }
