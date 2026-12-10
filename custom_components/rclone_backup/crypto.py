"""Client-side authenticated encryption helpers for Rclone Backup folder sync."""

from __future__ import annotations

import base64
import os
from pathlib import PurePosixPath

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

MAGIC_HEADER = b"RCLONEHA1"
SALT_SIZE = 16
NONCE_SIZE = 12
PBKDF2_ITERATIONS = 200_000
ENC_SUFFIX = ".enc"


class RcloneCryptoError(Exception):
    """Raised when client-side encryption or decryption fails."""


def _derive_key(password: str, salt: bytes) -> bytes:
    """Derive a 256-bit AES key from a user password and random salt."""
    if not password:
        raise RcloneCryptoError("Encryption password must not be empty")
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=PBKDF2_ITERATIONS,
    )
    return kdf.derive(password.encode("utf-8"))


def encrypt_bytes(plaintext: bytes, password: str) -> bytes:
    """Encrypt bytes using AES-256-GCM with a self-describing header."""
    salt = os.urandom(SALT_SIZE)
    nonce = os.urandom(NONCE_SIZE)
    key = _derive_key(password, salt)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, MAGIC_HEADER)
    return MAGIC_HEADER + salt + nonce + ciphertext


def decrypt_bytes(payload: bytes, password: str) -> bytes:
    """Decrypt bytes produced by `encrypt_bytes`."""
    min_len = len(MAGIC_HEADER) + SALT_SIZE + NONCE_SIZE + 16
    if len(payload) < min_len or not payload.startswith(MAGIC_HEADER):
        raise RcloneCryptoError("Invalid encrypted payload header")
    offset = len(MAGIC_HEADER)
    salt = payload[offset : offset + SALT_SIZE]
    offset += SALT_SIZE
    nonce = payload[offset : offset + NONCE_SIZE]
    offset += NONCE_SIZE
    ciphertext = payload[offset:]
    key = _derive_key(password, salt)
    try:
        return AESGCM(key).decrypt(nonce, ciphertext, MAGIC_HEADER)
    except InvalidTag as exc:
        raise RcloneCryptoError(
            "Decryption failed: invalid password or corrupted data"
        ) from exc


def encrypt_relative_path(rel_path: str) -> str:
    """Obfuscate each segment of a relative POSIX path."""
    parts = [part for part in PurePosixPath(rel_path).parts if part not in ("", ".")]
    encoded = [
        base64.urlsafe_b64encode(part.encode("utf-8")).decode("ascii").rstrip("=")
        + ENC_SUFFIX
        for part in parts
    ]
    return "/".join(encoded)


def decrypt_relative_path(enc_path: str) -> str | None:
    """Reverse `encrypt_relative_path`; return None if not a valid obfuscated path."""
    parts = [part for part in PurePosixPath(enc_path).parts if part not in ("", ".")]
    if not parts:
        return None
    decoded: list[str] = []
    for part in parts:
        if not part.endswith(ENC_SUFFIX):
            return None
        raw_b64 = part[: -len(ENC_SUFFIX)]
        padding = "=" * (-len(raw_b64) % 4)
        try:
            decoded_bytes = base64.urlsafe_b64decode(raw_b64 + padding)
            decoded.append(decoded_bytes.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return None
    return "/".join(decoded)
