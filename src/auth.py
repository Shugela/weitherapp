import base64
import hashlib
import hmac
import os
import time
from pathlib import Path

from dotenv import load_dotenv

import jwt

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

JWT_SECRET = os.getenv("JWT_SECRET")
ALGORITHM = os.getenv("ALGORITHME")
PASSWORD_HASH_ITERATIONS = 100_000

def password_hash(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PASSWORD_HASH_ITERATIONS)
    return f"{base64.b64encode(salt).decode()}:{base64.b64encode(digest).decode()}"


def verify_password(password: str, stored_password_hash: str) -> bool:
    try:
        salt_b64, digest_b64 = stored_password_hash.split(":", maxsplit=1)
    except ValueError:
        return False

    salt = base64.b64decode(salt_b64)
    expected_digest = base64.b64decode(digest_b64)
    actual_digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PASSWORD_HASH_ITERATIONS)
    return hmac.compare_digest(actual_digest, expected_digest)

def encode_jwt(id: int):
    payload = {
        "id": id,
        "expires": time.time() + 600 # 10 min
    }
    token = jwt.encode(payload, JWT_SECRET, algorithm=ALGORITHM)
    return token

def decode_jwt(token: str):
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[ALGORITHM])
        if payload["expires"] < time.time():
            raise Exception("Token expired")
        return payload["email"]
    except jwt.ExpiredSignatureError:
        raise Exception("Token expired")
    except jwt.InvalidTokenError:
        raise Exception("Invalid token")
