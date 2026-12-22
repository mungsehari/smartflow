import base64
import hashlib
import json
from typing import Any

from cryptography.fernet import Fernet

from app.core.config import settings


def _get_fernet() -> Fernet:
    """Derive a valid 32-byte URL-safe base64 Fernet key from settings.ENCRYPTION_KEY."""
    digest = hashlib.sha256(settings.ENCRYPTION_KEY.encode("utf-8")).digest()
    key = base64.urlsafe_b64encode(digest)
    return Fernet(key)


def encrypt_dict(data: dict[str, Any]) -> str:
    """Serialize and encrypt a dictionary of credentials at rest."""
    raw = json.dumps(data).encode("utf-8")
    return _get_fernet().encrypt(raw).decode("utf-8")


def decrypt_dict(token: str) -> dict[str, Any]:
    """Decrypt a stored credential token back into a dictionary."""
    raw = _get_fernet().decrypt(token.encode("utf-8"))
    return json.loads(raw.decode("utf-8"))
