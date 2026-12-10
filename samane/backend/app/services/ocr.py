"""OCR سمت سرور (fallback) — اگر tesseract روی میزبان نصب باشد.

در نسخه پرتیبل، OCR اصلی در مرورگر با tesseract.js انجام می‌شود و این ماژول
فقط برای حالت توسعه/سرور لازم است؛ نبود آن خطای شفاف فارسی می‌دهد.
"""
import base64
import io
import shutil

from .parser import normalize

try:
    from PIL import Image, ImageOps
except ImportError:  # pragma: no cover
    Image = None
    ImageOps = None

try:
    import pytesseract
except ImportError:  # pragma: no cover
    pytesseract = None

LANG = "fas+eng"


def available() -> bool:
    return pytesseract is not None and Image is not None and shutil.which("tesseract") is not None


def _langs() -> str:
    if pytesseract is None:
        return LANG
    try:
        langs = pytesseract.get_languages(config="")
    except Exception:
        return "eng"
    has_fa = "fas" in langs
    has_en = "eng" in langs
    return "+".join([l for l, ok in (("fas", has_fa), ("eng", has_en)) if ok]) or "eng"


def decode_image(b64_text: str) -> bytes:
    data = b64_text or ""
    if data.startswith("data:"):
        data = data.split(",", 1)[-1]
    return base64.b64decode(data)


def ocr_image_bytes(raw: bytes) -> str:
    if not available():
        raise RuntimeError(
            "OCR سمت سرور در دسترس نیست (tesseract نصب نیست). "
            "از حالت OCR مرورگر در رابط کاربری استفاده کنید."
        )
    img = Image.open(io.BytesIO(raw)).convert("L")
    img = ImageOps.autocontrast(img)
    if img.width < 1200:
        scale = max(1, 1400 // max(1, img.width))
        img = img.resize((img.width * scale, img.height * scale))
    return pytesseract.image_to_string(img, lang=_langs(), config="--oem 1 --psm 6")


def normalize_ocr_text(text: str) -> str:
    """پاکسازی خروجی OCR: حذف خطوط بی‌محتوا."""
    lines = []
    for line in (text or "").splitlines():
        if normalize(line):
            lines.append(line.strip())
    return "\n".join(lines)
