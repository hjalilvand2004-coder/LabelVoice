"""احراز هویت بدون وابستگی اضافه: PBKDF2 + توکن HMAC امضاشده."""
import base64
import hashlib
import hmac
import json
import os
import secrets
import time

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from .config import SECRET_KEY, TOKEN_TTL_HOURS
from .db import get_db
from .models import Patient, User


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode(), 100_000)
    return f"pbkdf2${salt}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, salt, digest = stored.split("$")
    except ValueError:
        return False
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode(), 100_000)
    return hmac.compare_digest(dk.hex(), digest)


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def make_token(user: User) -> str:
    payload = {
        "uid": user.id,
        "role": user.role,
        "exp": int(time.time()) + TOKEN_TTL_HOURS * 3600,
        "nonce": secrets.token_hex(6),
    }
    body = _b64(json.dumps(payload, separators=(",", ":")).encode())
    sig = hmac.new(SECRET_KEY.encode(), body.encode(), hashlib.sha256).hexdigest()
    return f"{body}.{sig}"


def _decode_token(token: str) -> dict | None:
    try:
        body, sig = token.split(".")
    except ValueError:
        return None
    good = hmac.new(SECRET_KEY.encode(), body.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, good):
        return None
    try:
        payload = json.loads(_unb64(body))
    except Exception:
        return None
    if payload.get("exp", 0) < time.time():
        return None
    return payload


def _extract_token(request: Request) -> str | None:
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    # پشتیبانی از توکن در query فقط برای مسیرهای قابل بازشدن در تب جدید (مثل گزارش)
    return request.query_params.get("token")


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = _extract_token(request)
    payload = _decode_token(token) if token else None
    if not payload:
        raise HTTPException(status_code=401, detail="ورود انجام نشده یا نشست منقضی شده است")
    user = db.get(User, payload.get("uid"))
    if not user or not user.active:
        raise HTTPException(status_code=401, detail="حساب کاربری غیرفعال است")
    return user


def require_roles(*roles):
    def dep(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=403, detail="این بخش برای نقش شما مجاز نیست")
        return user
    return dep


def get_current_patient(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Patient:
    if user.role != "patient":
        raise HTTPException(status_code=403, detail="این بخش فقط برای نقش بیمار است")
    patient = db.query(Patient).filter(Patient.user_id == user.id).first()
    if not patient:
        raise HTTPException(status_code=403, detail="حساب شما به پرونده بیمار متصل نیست؛ با داروخانه تماس بگیرید")
    return patient
