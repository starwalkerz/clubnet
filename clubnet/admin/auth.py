"""Authentication for ClubNet admin system"""

import hashlib
import hmac
import secrets
import time
from dataclasses import dataclass
from typing import Optional
import logging

from .roles import AdminUser, RoleManager

logger = logging.getLogger(__name__)


@dataclass
class AuthToken:
    token: str
    user_id: str
    created_at: int
    expires_at: int
    permissions: list[str]


class AuthManager:
    def __init__(self, role_manager: RoleManager, secret_key: Optional[str] = None):
        self.role_manager = role_manager
        self.secret_key = secret_key or secrets.token_hex(32)
        self._tokens: dict[str, AuthToken] = {}
        self._token_expiry = 3600

    def create_token(self, user_id: str) -> Optional[AuthToken]:
        user = self.role_manager.get_user(user_id)
        if not user:
            return None

        token_str = secrets.token_urlsafe(32)
        now = int(time.time())
        
        token = AuthToken(
            token=token_str,
            user_id=user_id,
            created_at=now,
            expires_at=now + self._token_expiry,
            permissions=[p.value for p in user.permissions],
        )
        
        self._tokens[token_str] = token
        logger.info(f"Token created for user: {user.username}")
        return token

    def validate_token(self, token_str: str) -> Optional[AuthToken]:
        token = self._tokens.get(token_str)
        if not token:
            return None

        if int(time.time()) > token.expires_at:
            del self._tokens[token_str]
            return None

        return token

    def revoke_token(self, token_str: str) -> bool:
        if token_str in self._tokens:
            del self._tokens[token_str]
            return True
        return False

    def revoke_all_user_tokens(self, user_id: str) -> int:
        tokens_to_revoke = [
            t for t, token in self._tokens.items()
            if token.user_id == user_id
        ]
        for token in tokens_to_revoke:
            del self._tokens[token]
        return len(tokens_to_revoke)

    def sign_message(self, message: str) -> str:
        return hmac.new(
            self.secret_key.encode(),
            message.encode(),
            hashlib.sha256,
        ).hexdigest()

    def verify_signature(self, message: str, signature: str) -> bool:
        expected = self.sign_message(message)
        return hmac.compare_digest(expected, signature)

    def set_token_expiry(self, seconds: int) -> None:
        self._token_expiry = seconds

    def get_stats(self) -> dict:
        return {
            "active_tokens": len(self._tokens),
            "token_expiry": self._token_expiry,
        }
