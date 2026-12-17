import secrets
import hashlib
import hmac
import time

from typing import Dict

from django.contrib.auth.hashers import make_password, check_password

class PasswordHasher:
    @staticmethod
    def hash_password(plain: str) -> str:
        """Хеширует пароль с использованием встроенного алгоритма Django (PBKDF2/Argon2)"""
        return make_password(plain)

    @staticmethod
    def verify(plain: str, hashed: str) -> bool:
        """Сравнивает открытый пароль с хешем из БД"""
        return check_password(plain, hashed)

class TokenGenerator:
    SECRET = secrets.token_hex(32)
    @staticmethod
    def generate(user_id: str) -> str:
        payload = f"{user_id}:{int(time.time())}"
        sig = hmac.new(TokenGenerator.SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
        return f"{payload}.{sig}"

    @staticmethod
    def parse(token: str) -> Dict[str, str]:
        payload, sig = token.split(".")
        parts = payload.split(":")
        return {"user_id": parts[0], "timestamp": parts[1]}