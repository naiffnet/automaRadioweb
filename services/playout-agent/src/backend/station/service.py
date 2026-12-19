"""
═══════════════════════════════════════════════════════════════════════════════
                    Station Service - Gerenciador de Perfil
═══════════════════════════════════════════════════════════════════════════════

Serviço para salvar, carregar e validar perfil da estação.
"""

import hashlib
import json
import os
import re
import threading
from datetime import datetime

import requests
from PyQt6.QtCore import QObject, QTimer, QVariant, pyqtProperty, pyqtSignal, pyqtSlot

from .profile import ESTADOS_BR, StationProfile
from src.utils.atomic_io import atomic_write_json
from src.utils.audio_utils import safe_log
from src.utils.secret_store import decrypt_dict_secrets, encrypt_dict_secrets


class StationService(QObject):
    """
    Serviço para gerenciar o perfil da estação de rádio/TV.
    
    Responsabilidades:
    - Salvar/carregar perfil em JSON
    - Validar dados (CNPJ, CEP, URLs)
    - Auto-complete de CEP via ViaCEP
    - Criptografar senhas
    """

    # Signals
    profileLoaded = pyqtSignal()
    profileSaved = pyqtSignal()
    validationError = pyqtSignal(str, str)  # field, message
    cepLoaded = pyqtSignal(dict)  # address data
    profileChanged = pyqtSignal()  # Notifica mudança geral no perfil

    def __init__(self, data_path: str = "data/station.json"):
        super().__init__()
        self._data_path = data_path
        self._profile = StationProfile()
        self._is_dirty = False

        # Carrega perfil existente
        self.load()

        safe_log(f"[StationService] Inicializado: {data_path}")

    # ══════════════════════════════════════════════════════════════════════════
    # PROPERTIES (QML)
    # ══════════════════════════════════════════════════════════════════════════

    @pyqtProperty(QVariant, notify=profileChanged)
    def profile(self) -> dict:
        """Retorna perfil como dict para QML"""
        return self._profile.to_dict()

    @pyqtProperty(bool, constant=False)
    def isDirty(self) -> bool:
        """Se há mudanças não salvas"""
        return self._is_dirty

    # ══════════════════════════════════════════════════════════════════════════
    # CRUD
    # ══════════════════════════════════════════════════════════════════════════

    def load(self) -> bool:
        """Carrega perfil do arquivo JSON"""
        if not os.path.exists(self._data_path):
            safe_log("[StationService] Arquivo não existe, criando novo perfil")
            return False

        try:
            with open(self._data_path, 'r', encoding='utf-8') as f:
                raw_data = json.load(f)
                data = decrypt_dict_secrets(raw_data)
                self._profile = StationProfile.from_dict(data)
                self._is_dirty = False
                # Migração automática: só regrava se houver algum segredo legado em texto puro (sem prefixo 'enc:')
                def _has_plaintext_secret(obj):
                    if isinstance(obj, dict):
                        for k, v in obj.items():
                            kl = str(k).lower()
                            if isinstance(v, str) and v and any(t in kl for t in ("senha", "password", "token", "secret")):
                                if not v.startswith("enc:"):
                                    return True
                            elif _has_plaintext_secret(v):
                                return True
                    elif isinstance(obj, list):
                        return any(_has_plaintext_secret(x) for x in obj)
                    return False

                if _has_plaintext_secret(raw_data):
                    self.save()
                self.profileLoaded.emit()
                self.profileChanged.emit()
                safe_log(f"[StationService] Perfil carregado: {self._profile.empresa.nome_fantasia}")
                return True
        except Exception as e:
            safe_log(f"[StationService] Erro ao carregar: {e}")
            return False

    def save(self) -> bool:
        """Salva perfil no arquivo JSON com segredos cifrados em repouso (P5-5)."""
        try:
            # Cria diretório se não existir
            os.makedirs(os.path.dirname(self._data_path) or ".", exist_ok=True)

            # Atualiza timestamps
            now = datetime.now().isoformat()
            if not self._profile.criado_em:
                self._profile.criado_em = now
            self._profile.atualizado_em = now

            # Gera ID se não tiver
            if not self._profile.id:
                self._profile.id = self._generate_id()

            # Salva com segredos cifrados e escrita atômica
            protected = encrypt_dict_secrets(self._profile.to_dict())
            atomic_write_json(self._data_path, protected)

            self._is_dirty = False
            self.profileSaved.emit()
            safe_log("[StationService] Perfil salvo!")
            return True
        except Exception as e:
            safe_log(f"[StationService] Erro ao salvar: {e}")
            return False

    def _generate_id(self) -> str:
        """Gera ID único baseado no nome"""
        nome = self._profile.empresa.nome_fantasia or "station"
        timestamp = datetime.now().isoformat()
        raw = f"{nome}-{timestamp}"
        return hashlib.md5(raw.encode()).hexdigest()[:12]

    # ══════════════════════════════════════════════════════════════════════════
    # SLOTS (QML)
    # ══════════════════════════════════════════════════════════════════════════

    @pyqtSlot(str, str, QVariant, result=bool)
    def updateField(self, section: str, field: str, value) -> bool:
        """
        Atualiza um campo do perfil.
        
        Args:
            section: Nome da seção (empresa, endereco, etc)
            field: Nome do campo
            value: Novo valor
        """
        try:
            section_obj = getattr(self._profile, section, None)
            if section_obj and hasattr(section_obj, field):
                setattr(section_obj, field, value)
                self._is_dirty = True
                self.profileChanged.emit()
                return True
            return False
        except Exception as e:
            safe_log(f"[StationService] Erro updateField: {e}")
            return False

    @pyqtSlot(dict)
    def updateSection(self, data: dict) -> None:
        """Atualiza uma seção inteira"""
        section_name = data.get('_section')
        if not section_name:
            return

        section_obj = getattr(self._profile, section_name, None)
        if not section_obj:
            return

        for key, value in data.items():
            if key != '_section' and hasattr(section_obj, key):
                setattr(section_obj, key, value)

        self._is_dirty = True

    @pyqtSlot(result=bool)
    def saveProfile(self) -> bool:
        """Slot para QML salvar"""
        return self.save()

    @pyqtSlot(result=QVariant)
    def getProfile(self) -> dict:
        """Retorna perfil completo como dict"""
        return self._profile.to_dict()

    def update_profile(self, data: dict) -> None:
        """Atualiza o perfil completo a partir de um dicionário (v7.6)"""
        try:
            self._profile = StationProfile.from_dict(data)
            self._is_dirty = False
            self.profileChanged.emit()
            safe_log("[StationService] Perfil atualizado via Sincronização.")
        except Exception as e:
            safe_log(f"[StationService] Erro ao atualizar perfil via sync: {e}")

    # ══════════════════════════════════════════════════════════════════════════
    # VALIDAÇÕES
    # ══════════════════════════════════════════════════════════════════════════

    @pyqtSlot(str, result=bool)
    def validateCNPJ(self, cnpj: str) -> bool:
        """Valida formato do CNPJ"""
        # Remove caracteres não numéricos
        cnpj = re.sub(r'[^0-9]', '', cnpj)

        if len(cnpj) != 14:
            self.validationError.emit("cnpj", "CNPJ deve ter 14 dígitos")
            return False

        # Verifica dígitos repetidos
        if len(set(cnpj)) == 1:
            self.validationError.emit("cnpj", "CNPJ inválido")
            return False

        # Cálculo dos dígitos verificadores
        def calc_digit(cnpj, weights):
            total = sum(int(d) * w for d, w in zip(cnpj, weights))
            remainder = total % 11
            return 0 if remainder < 2 else 11 - remainder

        weights1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        weights2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]

        d1 = calc_digit(cnpj[:12], weights1)
        d2 = calc_digit(cnpj[:12] + str(d1), weights2)

        if cnpj[-2:] != f"{d1}{d2}":
            self.validationError.emit("cnpj", "CNPJ inválido (dígito verificador)")
            return False

        return True

    @pyqtSlot(str, result=bool)
    def validateCEP(self, cep: str) -> bool:
        """Valida formato do CEP"""
        cep = re.sub(r'[^0-9]', '', cep)

        if len(cep) != 8:
            self.validationError.emit("cep", "CEP deve ter 8 dígitos")
            return False

        return True

    @pyqtSlot(str, result=bool)
    def validateURL(self, url: str) -> bool:
        """Valida formato de URL"""
        pattern = r'^https?://[^\s/$.?#].[^\s]*$'
        if not re.match(pattern, url, re.IGNORECASE):
            self.validationError.emit("url", "URL inválida")
            return False
        return True

    @pyqtSlot(str, result=bool)
    def validateEmail(self, email: str) -> bool:
        """Valida formato de email"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, email):
            self.validationError.emit("email", "E-mail inválido")
            return False
        return True

    # ══════════════════════════════════════════════════════════════════════════
    # AUTO-COMPLETE CEP
    # ══════════════════════════════════════════════════════════════════════════

    @pyqtSlot(str)
    def fetchCEP(self, cep: str) -> None:
        """Busca endereço via ViaCEP"""
        cep = re.sub(r'[^0-9]', '', cep)

        if len(cep) != 8:
            return

        # Executa em background usando threading
        thread = threading.Thread(target=self._fetch_cep_sync, args=(cep,), daemon=True)
        thread.start()

    def _fetch_cep_sync(self, cep: str) -> None:
        """Busca CEP de forma síncrona em thread separada"""
        try:
            url = f"https://viacep.com.br/ws/{cep}/json/"
            resp = requests.get(url, timeout=5)

            if resp.status_code == 200:
                data = resp.json()

                if 'erro' not in data:
                    address = {
                        'logradouro': data.get('logradouro', ''),
                        'bairro': data.get('bairro', ''),
                        'cidade': data.get('localidade', ''),
                        'estado': data.get('uf', ''),
                    }
                    # Executa a aplicação e a emissão do sinal na Thread Principal (GUI)
                    QTimer.singleShot(0, lambda: self._apply_cep_data(address))
        except Exception as e:
            safe_log(f"[StationService] Erro ViaCEP: {e}")

    def _apply_cep_data(self, address: dict) -> None:
        """Aplica os dados de endereço na thread principal para atualização segura do QML."""
        try:
            self._profile.endereco.logradouro = address['logradouro']
            self._profile.endereco.bairro = address['bairro']
            self._profile.endereco.cidade = address['cidade']
            self._profile.endereco.estado = address['estado']
            self._is_dirty = True
            
            self.cepLoaded.emit(address)
            self.profileChanged.emit()
            safe_log(f"[StationService] CEP carregado e aplicado com segurança: {address['cidade']}/{address['estado']}")
        except Exception as e:
            safe_log(f"[StationService] Erro ao aplicar CEP na Thread Principal: {e}")

    # ══════════════════════════════════════════════════════════════════════════
    # UTILITÁRIOS
    # ══════════════════════════════════════════════════════════════════════════

    @pyqtSlot(str, result=str)
    def formatCNPJ(self, cnpj: str) -> str:
        """Formata CNPJ: XX.XXX.XXX/XXXX-XX"""
        cnpj = re.sub(r'[^0-9]', '', cnpj)
        if len(cnpj) == 14:
            return f"{cnpj[:2]}.{cnpj[2:5]}.{cnpj[5:8]}/{cnpj[8:12]}-{cnpj[12:]}"
        return cnpj

    @pyqtSlot(str, result=str)
    def formatCEP(self, cep: str) -> str:
        """Formata CEP: XXXXX-XXX"""
        cep = re.sub(r'[^0-9]', '', cep)
        if len(cep) == 8:
            return f"{cep[:5]}-{cep[5:]}"
        return cep

    @pyqtSlot(str, result=str)
    def formatPhone(self, phone: str) -> str:
        """Formata telefone: (XX) XXXXX-XXXX"""
        phone = re.sub(r'[^0-9]', '', phone)
        if len(phone) == 11:
            return f"({phone[:2]}) {phone[2:7]}-{phone[7:]}"
        elif len(phone) == 10:
            return f"({phone[:2]}) {phone[2:6]}-{phone[6:]}"
        return phone

    @pyqtSlot(result=list)
    def getEstados(self) -> list:
        """Retorna lista de estados brasileiros"""
        return ESTADOS_BR

    def get_streaming_metadata(self) -> dict:
        """Retorna metadados para streaming"""
        return {
            'station_name': self._profile.empresa.nome_fantasia,
            'genre': self._profile.programacao.genero_principal,
            'url': self._profile.contatos.site_oficial,
            'logo': self._profile.identidade.logo_principal,
            'slogan': self._profile.identidade.slogan,
        }
