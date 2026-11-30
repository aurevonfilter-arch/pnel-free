import base64
import os
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from jose import JWTError, jwt

from app.config import get_settings

_ph = PasswordHasher()
JWT_ALG = "HS256"
SESSION_HOURS = 12


def hash_password(raw: str) -> str:
    return _ph.hash(raw)


def verify_password(hashed: str, raw: str) -> bool:
    try:
        return _ph.verify(hashed, raw)
    except (VerificationError, InvalidHashError):
        return False


def _aes_key() -> bytes:
    raw = get_settings().encryption_key
    if not raw:
        raise RuntimeError("ENCRYPTION_KEY is not set")
    key = base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4))
    if len(key) != 32:
        raise RuntimeError("ENCRYPTION_KEY must decode to 32 bytes")
    return key


def encrypt_secret(plain: str) -> bytes:
    nonce = os.urandom(12)
    return nonce + AESGCM(_aes_key()).encrypt(nonce, plain.encode(), None)


def decrypt_secret(blob: bytes) -> str:
    nonce, data = blob[:12], blob[12:]
    return AESGCM(_aes_key()).decrypt(nonce, data, None).decode()


def generate_encryption_key() -> str:
    return base64.urlsafe_b64encode(os.urandom(32)).decode()


def create_session_token(user_id: str, tenant_id: str, role: str) -> str:
    exp = datetime.now(timezone.utc) + timedelta(hours=SESSION_HOURS)
    payload = {"sub": user_id, "tid": tenant_id, "role": role, "exp": exp}
    return jwt.encode(payload, get_settings().secret_key, algorithm=JWT_ALG)


def read_session_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, get_settings().secret_key, algorithms=[JWT_ALG])
    except JWTError:
        return None
