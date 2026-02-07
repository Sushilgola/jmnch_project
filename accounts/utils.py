# accounts/utils.py
import hmac, hashlib
from django.conf import settings

def aadhaar_tokenize(aadhaar_str: str) -> bytes:
    # HMAC-SHA256 of Aadhaar using secret key - stores bytes
    key = settings.SECRET_KEY.encode()
    return hmac.new(key, aadhaar_str.encode(), hashlib.sha256).digest()

def otp_hash(otp: str) -> bytes:
    key = (settings.SECRET_KEY + "otp").encode()
    return hmac.new(key, otp.encode(), hashlib.sha256).digest()

def verify_otp_hash(otp: str, otp_hash_bytes: bytes) -> bool:
    return hmac.compare_digest(otp_hash(otp), otp_hash_bytes)
