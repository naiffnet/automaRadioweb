"""
═══════════════════════════════════════════════════════════════════════════════
        USER SERVICE — Usuários do Estúdio com Senha e Papéis (P5-5 / I3)
═══════════════════════════════════════════════════════════════════════════════

Controla perfis, login autenticado (PBKDF2-SHA256 com salt aleatório),
papéis alinhados à API (`VIEWER`, `OPERATOR`, `PRODUCER`, `ADMIN`, `OWNER`)
e caminhos de armazenamento isolados.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
from typing import Dict, Optional

from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot
from src.utils.atomic_io import atomic_write_json
from src.utils.audio_utils import safe_log

ROLE_RANK: Dict[str, int] = {
    "VIEWER": 0,
    "OPERATOR": 1,
    "PRODUCER": 2,
    "ADMIN": 3,
    "OWNER": 4,
}


def hash_password(password: str, salt: Optional[str] = None) -> str:
    """Gera hash PBKDF2-SHA256 salgado (`pbkdf2_sha256$<salt>$<hex>`)."""
    salt_hex = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 120_000)
    return f"pbkdf2_sha256${salt_hex}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    if not stored_hash or "$" not in stored_hash:
        return False
    parts = stored_hash.split("$")
    if len(parts) != 3 or parts[0] != "pbkdf2_sha256":
        return False
    expected = hash_password(password, salt=parts[1])
    return hmac.compare_digest(expected, stored_hash)


class UserService(QObject):
    """Serviço de Gestão de Usuários (Operadores) com autenticação e RBAC."""

    userLoggedIn = pyqtSignal(str)  # username
    userLoggedOut = pyqtSignal()
    profileChanged = pyqtSignal()

    def __init__(self, base_data_path: str = "data/profiles"):
        super().__init__()
        self._base_path = base_data_path
        self._current_user: Optional[str] = None
        self._current_role: str = "OPERATOR"
        self._users: list[str] = []
        os.makedirs(self._base_path, exist_ok=True)
        self.refresh_user_list()

    @pyqtProperty(str, notify=userLoggedIn)
    def currentUser(self) -> str:
        return self._current_user or ""

    @pyqtProperty(str, notify=userLoggedIn)
    def currentRole(self) -> str:
        return self._current_role

    @pyqtProperty(list, notify=profileChanged)
    def users(self) -> list[str]:
        return self._users

    def _meta_path(self, username: str) -> str:
        return os.path.join(self._base_path, username, "user_auth.json")

    def _load_meta(self, username: str) -> Dict[str, str]:
        p = self._meta_path(username)
        if os.path.exists(p):
            try:
                with open(p, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def _save_meta(self, username: str, meta: Dict[str, str]) -> None:
        atomic_write_json(self._meta_path(username), meta)

    @pyqtSlot()
    def refresh_user_list(self):
        """Lista as pastas em data/profiles/"""
        if not os.path.exists(self._base_path):
            self._users = ["Default"]
            return

        dirs = [d for d in os.listdir(self._base_path) if os.path.isdir(os.path.join(self._base_path, d))]
        if "Default" not in dirs:
            dirs.append("Default")
            os.makedirs(os.path.join(self._base_path, "Default"), exist_ok=True)

        self._users = sorted(dirs)
        self.profileChanged.emit()

    @pyqtSlot(str)
    def login(self, username: str) -> bool:
        """Compatibilidade: login sem senha apenas para perfis que não definiram senha."""
        meta = self._load_meta(username)
        if meta.get("password_hash"):
            safe_log(f"[UserService] Login recusado para '{username}': senha obrigatória.")
            return False
        return self._complete_login(username, meta.get("role", "OPERATOR"))

    @pyqtSlot(str, str, result=bool)
    def authenticate(self, username: str, password: str) -> bool:
        """Autentica operador validando o hash de senha armazenado."""
        meta = self._load_meta(username)
        stored = meta.get("password_hash", "")
        if not stored:
            return False
        if not verify_password(password, stored):
            safe_log(f"[UserService] Senha incorreta para '{username}'.")
            return False
        return self._complete_login(username, meta.get("role", "OPERATOR"))

    def _complete_login(self, username: str, role: str) -> bool:
        safe_log(f"[UserService] Login: {username} (role={role})")
        user_dir = os.path.join(self._base_path, username)
        if not os.path.exists(user_dir):
            os.makedirs(user_dir, exist_ok=True)
            self._initialize_user_data(user_dir)
        self._current_user = username
        self._current_role = role if role in ROLE_RANK else "OPERATOR"
        self.userLoggedIn.emit(username)
        self.refresh_user_list()
        return True

    def has_permission(self, min_role: str) -> bool:
        """Verifica se o usuário logado possui ao menos o papel `min_role`."""
        cur = ROLE_RANK.get(self._current_role, 0)
        req = ROLE_RANK.get(str(min_role).upper(), 99)
        return cur >= req

    def _initialize_user_data(self, user_dir: str):
        os.makedirs(os.path.join(user_dir, "playlists"), exist_ok=True)

    def get_user_path(self, filename: Optional[str] = None) -> str:
        user = self._current_user or "Default"
        path = os.path.join(self._base_path, user)
        if filename:
            return os.path.join(path, filename).replace("\\", "/")
        return path.replace("\\", "/")

    @pyqtSlot(str)
    def create_user(self, username: str, password: Optional[str] = None, role: str = "OPERATOR"):
        if not username:
            return
        role_upper = str(role or "OPERATOR").upper()
        if role_upper not in ROLE_RANK:
            role_upper = "OPERATOR"
        user_dir = os.path.join(self._base_path, username)
        os.makedirs(user_dir, exist_ok=True)
        self._initialize_user_data(user_dir)
        meta = self._load_meta(username)
        meta["role"] = role_upper
        if password:
            meta["password_hash"] = hash_password(password)
        self._save_meta(username, meta)
        self.refresh_user_list()

    def set_password(self, username: str, password: str) -> None:
        meta = self._load_meta(username)
        meta["password_hash"] = hash_password(password)
        self._save_meta(username, meta)

    def set_role(self, username: str, role: str) -> bool:
        role_upper = str(role or "").upper()
        if role_upper not in ROLE_RANK:
            return False
        meta = self._load_meta(username)
        meta["role"] = role_upper
        self._save_meta(username, meta)
        if self._current_user == username:
            self._current_role = role_upper
        return True
