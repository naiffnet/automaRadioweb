"""
═══════════════════════════════════════════════════════════════════════════════
                SECRET STORE — Cifragem de Segredos em Repouso (P5-5 / I4)
═══════════════════════════════════════════════════════════════════════════════

Cifra senhas e tokens armazenados em JSON (`station.json`, etc.):
- No Windows: usa DPAPI (`CryptProtectData` / `CryptUnprotectData` via ctypes)
  com prefixo `enc:dpapi:`.
- Em Linux/outros (ou fallback): usa chave local por máquina com HMAC-SHA256 +
  stream SHA-256-CTR (prefixo `enc:local:`).
- Leitura transparente de valores legados em texto puro (sem prefixo `enc:`).
"""

from __future__ import annotations

import base64
import ctypes
import hashlib
import hmac
import os
import secrets
import sys
from typing import Any, Dict

DPAPI_PREFIX = "enc:dpapi:"
LOCAL_PREFIX = "enc:local:"
SECRET_FIELD_TOKENS = ("senha", "password", "token", "secret")


class _DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", ctypes.c_uint32), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _dpapi_encrypt(raw: bytes) -> bytes:
    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    buf = ctypes.create_string_buffer(raw, len(raw))
    blob_in = _DATA_BLOB(len(raw), buf)
    blob_out = _DATA_BLOB()
    if not crypt32.CryptProtectData(ctypes.byref(blob_in), None, None, None, None, 0, ctypes.byref(blob_out)):
        raise OSError("CryptProtectData failed")
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData)
    finally:
        kernel32.LocalFree(blob_out.pbData)


def _dpapi_decrypt(cipher: bytes) -> bytes:
    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    buf = ctypes.create_string_buffer(cipher, len(cipher))
    blob_in = _DATA_BLOB(len(cipher), buf)
    blob_out = _DATA_BLOB()
    if not crypt32.CryptUnprotectData(ctypes.byref(blob_in), None, None, None, None, 0, ctypes.byref(blob_out)):
        raise OSError("CryptUnprotectData failed")
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData)
    finally:
        kernel32.LocalFree(blob_out.pbData)


def _load_or_create_local_key(key_path: str = "data/.secret.key") -> bytes:
    if os.path.exists(key_path):
        with open(key_path, "rb") as f:
            data = f.read()
        if len(data) >= 32:
            return data[:32]
    os.makedirs(os.path.dirname(key_path) or ".", exist_ok=True)
    key = secrets.token_bytes(32)
    with open(key_path, "wb") as f:
        f.write(key)
    try:
        os.chmod(key_path, 0o600)
    except Exception:
        pass
    return key


def _keystream(key: bytes, nonce: bytes, length: int) -> bytes:
    out = bytearray()
    counter = 0
    while len(out) < length:
        block = hashlib.sha256(key + nonce + counter.to_bytes(4, "big")).digest()
        out.extend(block)
        counter += 1
    return bytes(out[:length])


def encrypt_secret(plaintext: str, key_path: str = "data/.secret.key") -> str:
    """Cifra uma string secreta; retorna '' se vazia ou já cifrada."""
    if not plaintext:
        return ""
    if plaintext.startswith(DPAPI_PREFIX) or plaintext.startswith(LOCAL_PREFIX):
        return plaintext
    raw = plaintext.encode("utf-8")

    if sys.platform == "win32":
        try:
            enc = _dpapi_encrypt(raw)
            return DPAPI_PREFIX + base64.b64encode(enc).decode("ascii")
        except Exception:
            pass

    key = _load_or_create_local_key(key_path)
    nonce = secrets.token_bytes(16)
    stream = _keystream(key, nonce, len(raw))
    ct = bytes(a ^ b for a, b in zip(raw, stream))
    tag = hmac.new(key, nonce + ct, hashlib.sha256).digest()
    blob = base64.b64encode(nonce + tag + ct).decode("ascii")
    return LOCAL_PREFIX + blob


def decrypt_secret(value: str, key_path: str = "data/.secret.key") -> str:
    """Decifra uma string cifrada; retorna o valor original se estiver em texto puro legado."""
    if not value:
        return ""
    if value.startswith(DPAPI_PREFIX):
        raw = base64.b64decode(value[len(DPAPI_PREFIX):])
        return _dpapi_decrypt(raw).decode("utf-8")
    if value.startswith(LOCAL_PREFIX):
        blob = base64.b64decode(value[len(LOCAL_PREFIX):])
        nonce, tag, ct = blob[:16], blob[16:48], blob[48:]
        key = _load_or_create_local_key(key_path)
        expected = hmac.new(key, nonce + ct, hashlib.sha256).digest()
        if not hmac.compare_digest(tag, expected):
            raise ValueError("Invalid secret authentication tag")
        stream = _keystream(key, nonce, len(ct))
        return bytes(a ^ b for a, b in zip(ct, stream)).decode("utf-8")
    return value


def _is_secret_key(key: str) -> bool:
    low = key.lower()
    return any(tok in low for tok in SECRET_FIELD_TOKENS)


def encrypt_dict_secrets(data: Any, key_path: str = "data/.secret.key") -> Any:
    """Retorna cópia de dict/list com todos os campos secretos cifrados."""
    if isinstance(data, dict):
        out: Dict[str, Any] = {}
        for k, v in data.items():
            if isinstance(v, str) and _is_secret_key(k):
                out[k] = encrypt_secret(v, key_path=key_path)
            else:
                out[k] = encrypt_dict_secrets(v, key_path=key_path)
        return out
    if isinstance(data, list):
        return [encrypt_dict_secrets(i, key_path=key_path) for i in data]
    return data


def decrypt_dict_secrets(data: Any, key_path: str = "data/.secret.key") -> Any:
    """Retorna cópia de dict/list com todos os campos secretos decifrados."""
    if isinstance(data, dict):
        out: Dict[str, Any] = {}
        for k, v in data.items():
            if isinstance(v, str) and _is_secret_key(k):
                out[k] = decrypt_secret(v, key_path=key_path)
            else:
                out[k] = decrypt_dict_secrets(v, key_path=key_path)
        return out
    if isinstance(data, list):
        return [decrypt_dict_secrets(i, key_path=key_path) for i in data]
    return data
