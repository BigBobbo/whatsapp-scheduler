"""Two-factor login with an authenticator app (TOTP, RFC 6238) and one-time recovery codes."""

import hashlib
import io
import secrets
import time

import pyotp
import qrcode
import qrcode.image.svg
from django.utils import timezone

from .models import TwoFactorDevice

ISSUER = "Lettings"
RECOVERY_CODE_COUNT = 8
STEP_SECONDS = 30


def _hash(code: str) -> str:
    return hashlib.sha256(code.strip().upper().replace("-", "").replace(" ", "").encode()).hexdigest()


def device_for(user):
    return TwoFactorDevice.objects.filter(user=user).first()


def has_confirmed_device(user) -> bool:
    return TwoFactorDevice.objects.filter(user=user, confirmed_at__isnull=False).exists()


def start_setup(user) -> TwoFactorDevice:
    """Create (or restart) an unconfirmed device with a fresh secret."""
    device, _ = TwoFactorDevice.objects.get_or_create(user=user, defaults={"secret": pyotp.random_base32()})
    if not device.is_confirmed:
        device.secret = pyotp.random_base32()
        device.save(update_fields=["secret"])
    return device


def provisioning_uri(device) -> str:
    return pyotp.TOTP(device.secret).provisioning_uri(name=device.user.email, issuer_name=ISSUER)


def qr_svg(device) -> str:
    """The setup QR code as inline SVG markup (generated locally; the secret never leaves the server)."""
    image = qrcode.make(provisioning_uri(device), image_factory=qrcode.image.svg.SvgPathImage, box_size=8, border=2)
    buffer = io.BytesIO()
    image.save(buffer)
    return buffer.getvalue().decode()


def verify_code(device, code, *, now=None) -> bool:
    """Check a 6-digit code (allowing one step of clock drift) and refuse reuse of a code."""
    code = "".join(ch for ch in str(code or "") if ch.isdigit())
    if len(code) != 6:
        return False
    now = now if now is not None else time.time()
    totp = pyotp.TOTP(device.secret)
    current = int(now // STEP_SECONDS)
    for step in (current - 1, current, current + 1):
        if step <= device.last_used_step:
            continue
        if secrets.compare_digest(totp.at(step * STEP_SECONDS), code):
            device.last_used_step = step
            device.save(update_fields=["last_used_step"])
            return True
    return False


def new_recovery_codes(device) -> list[str]:
    """Replace the recovery codes; returns the plain codes to show once."""
    codes = [f"{secrets.token_hex(3)}-{secrets.token_hex(3)}".upper() for _ in range(RECOVERY_CODE_COUNT)]
    device.recovery_codes = [_hash(c) for c in codes]
    device.save(update_fields=["recovery_codes"])
    return codes


def use_recovery_code(device, code) -> bool:
    hashed = _hash(str(code or ""))
    if hashed in device.recovery_codes:
        device.recovery_codes = [h for h in device.recovery_codes if h != hashed]
        device.save(update_fields=["recovery_codes"])
        return True
    return False


def confirm(device, code) -> list[str] | None:
    """Confirm setup with a first code; returns fresh recovery codes, or None if the code is wrong."""
    if not verify_code(device, code):
        return None
    device.confirmed_at = timezone.now()
    device.save(update_fields=["confirmed_at"])
    return new_recovery_codes(device)
