import os
import json
import base64
import logging
from cryptography.fernet import Fernet

try:
    import win32crypt
    HAS_DPAPI = True
except ImportError:
    HAS_DPAPI = False

logger = logging.getLogger("NeoAssistant")

class SecureVault:
    def __init__(self, vault_file: str = "vault.dat"):
        self.vault_file = vault_file
        self.key = self._get_or_create_key()
        self.cipher = Fernet(self.key)
        self.data = self._load()

    def _get_or_create_key(self) -> bytes:
        if HAS_DPAPI:
            try:
                dummy = b"NeoAssistantMasterKeySeed"
                encrypted_blob = win32crypt.CryptProtectData(dummy, "NeoVaultKey", None, None, None, 0)
                import hashlib
                key_seed = hashlib.sha256(encrypted_blob).digest()
                return base64.urlsafe_b64encode(key_seed)
            except Exception as e:
                logger.warning(f"DPAPI failed, falling back: {e}")
        
        key_file = "vault.key"
        if os.path.exists(key_file):
            with open(key_file, "rb") as f:
                return f.read()
        else:
            key = Fernet.generate_key()
            with open(key_file, "wb") as f:
                f.write(key)
            return key

    def _load(self) -> dict:
        if not os.path.exists(self.vault_file):
            return {}
        try:
            with open(self.vault_file, "rb") as f:
                encrypted_data = f.read()
            decrypted = self.cipher.decrypt(encrypted_data)
            return json.loads(decrypted.decode('utf-8'))
        except Exception as e:
            logger.error(f"Vault decryption failed: {e}")
            return {}

    def _save(self):
        try:
            encrypted_data = self.cipher.encrypt(json.dumps(self.data).encode('utf-8'))
            with open(self.vault_file, "wb") as f:
                f.write(encrypted_data)
        except Exception as e:
            logger.error(f"Vault save failed: {e}")

    def set(self, key: str, value: str):
        self.data[key] = value
        self._save()

    def get(self, key: str, default: str = None) -> str:
        return self.data.get(key, default)
