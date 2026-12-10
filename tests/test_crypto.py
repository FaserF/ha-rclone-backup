"""Tests for client-side AES-GCM encryption and path obfuscation."""

from __future__ import annotations

import pytest

from custom_components.rclone_backup.crypto import (
    RcloneCryptoError,
    decrypt_bytes,
    decrypt_relative_path,
    encrypt_bytes,
    encrypt_relative_path,
)


def test_encrypt_decrypt_round_trip() -> None:
    """Ensure plaintext survives AES-256-GCM encryption and decryption."""
    secret = "strong-test-passphrase"
    data = b"home-assistant-sensitive-payload-\x00\xff"
    encrypted = encrypt_bytes(data, secret)
    assert encrypted != data
    assert encrypted.startswith(b"RCLONEHA1")
    assert decrypt_bytes(encrypted, secret) == data


def test_decrypt_wrong_password_fails() -> None:
    """Ensure wrong password raises RcloneCryptoError."""
    encrypted = encrypt_bytes(b"hello", "correct-password")
    with pytest.raises(RcloneCryptoError):
        decrypt_bytes(encrypted, "wrong-password")


def test_empty_password_rejected() -> None:
    """Ensure empty password is rejected."""
    with pytest.raises(RcloneCryptoError):
        encrypt_bytes(b"hello", "")


def test_relative_path_obfuscation_round_trip() -> None:
    """Ensure nested POSIX paths obfuscate and deobfuscate cleanly."""
    rel = "cameras/front_door/snapshot 01.jpg"
    obfuscated = encrypt_relative_path(rel)
    assert "snapshot" not in obfuscated
    assert obfuscated.endswith(".enc")
    assert decrypt_relative_path(obfuscated) == rel
    assert decrypt_relative_path("plain_file.txt") is None
