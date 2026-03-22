"""Cryptographic utilities for ClubNet"""

import hashlib
import hmac
import secrets
from typing import Optional, Tuple
import base64


class CryptoUtils:
    @staticmethod
    def generate_keypair() -> Tuple[str, str]:
        private_key = secrets.token_bytes(32)
        public_key = hashlib.sha256(private_key).digest()
        return (
            base64.b64encode(private_key).decode(),
            base64.b64encode(public_key).decode(),
        )

    @staticmethod
    def sign(message: str, private_key_b64: str) -> str:
        private_key = base64.b64decode(private_key_b64)
        signature = hmac.new(
            private_key,
            message.encode(),
            hashlib.sha256,
        ).digest()
        return base64.b64encode(signature).decode()

    @staticmethod
    def verify(message: str, signature_b64: str, public_key_b64: str) -> bool:
        try:
            expected = hashlib.sha256(base64.b64decode(public_key_b64)).digest()
            actual = hmac.new(
                expected,
                message.encode(),
                hashlib.sha256,
            ).digest()
            signature = base64.b64decode(signature_b64)
            return hmac.compare_digest(actual, signature)
        except Exception:
            return False

    @staticmethod
    def hash_data(data: str) -> str:
        return hashlib.sha256(data.encode()).hexdigest()

    @staticmethod
    def generate_nonce() -> str:
        return secrets.token_urlsafe(16)


def create_message_signature(message_dict: dict, private_key: str) -> str:
    import json
    message_str = json.dumps(message_dict, sort_keys=True)
    return CryptoUtils.sign(message_str, private_key)


def verify_message_signature(message_dict: dict, signature: str, public_key: str) -> bool:
    import json
    message_str = json.dumps(message_dict, sort_keys=True)
    return CryptoUtils.verify(message_str, signature, public_key)
