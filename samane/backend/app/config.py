"""پیکربندی سامانه — مسیرها از متغیر محیطی یا ساختار پروژه."""
import os
from pathlib import Path

# .../samane/backend/app/config.py → parents: [0]=app, [1]=backend, [2]=samane
SAMANE_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = Path(os.environ.get("SAMANE_DATA", SAMANE_ROOT / "data"))
UPLOAD_DIR = Path(os.environ.get("SAMANE_UPLOAD", DATA_DIR / "uploads"))
STATIC_DIR = Path(os.environ.get("SAMANE_STATIC", SAMANE_ROOT / "frontend" / "dist"))
DB_PATH = Path(os.environ.get("SAMANE_DB", DATA_DIR / "samane.db"))

APP_NAME = "سامانه مدیریت دارو و نسخه LabelVoice"
APP_VERSION = "4.0.0"
HOST = os.environ.get("SAMANE_HOST", "127.0.0.1")
PORT = int(os.environ.get("SAMANE_PORT", "8800"))

SECRET_KEY = os.environ.get("SAMANE_SECRET", "labelvoice-samane-local-secret-change-me")
TOKEN_TTL_HOURS = 24 * 7

ROLES = ("admin", "doctor", "pharmacy", "patient")
ROLE_FA = {
    "admin": "ادمین سیستم",
    "doctor": "پزشک",
    "pharmacy": "داروخانه",
    "patient": "بیمار / مشتری",
}

RX_STATUS_FA = {
    "issued": "صادر شده (در انتظار داروخانه)",
    "received": "دریافت در داروخانه",
    "prepared": "آماده تحویل",
    "delivered": "تحویل شده (در حال درمان)",
    "finished": "پایان دوره درمان",
    "canceled": "لغو شده",
}
