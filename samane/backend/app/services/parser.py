"""تجزیه متن نسخه (خروجی OCR یا تایپ دستی) به اقلام ساختاریافته + تطبیق با بانک دارو."""
import re
from difflib import SequenceMatcher

from ..models import Drug

# ---------- نرمال‌سازی متن فارسی/انگلیسی ----------
_FA_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_WORD_NUM = {
    "یک": 1, "دو": 2, "سه": 3, "چهار": 4, "پنج": 5,
    "شش": 6, "هفت": 7, "هشت": 8, "نه": 9, "ده": 10,
}
_HEADERS = (
    "نسخه", "تاریخ", "نام بیمار", "بیمار", "نام پزشک", "پزشک", "آدرس", "تلفن", "جنسیت",
    "سن", "وزن", "علامت", "تشخیص", "شرح حال", "دستور", "توصیه", "تجویزکننده", "دکتر",
    "prescription", "date", "patient", "doctor", "name", "age", "address", "phone",
)


def normalize(text: str) -> str:
    t = (text or "").translate(_FA_DIGITS)
    t = t.replace("ي", "ی").replace("ك", "ک").replace("ۀ", "ه").replace("ة", "ه")
    t = t.replace("\u200c", " ").replace("ـ", "")
    t = t.lower()
    for w, n in _WORD_NUM.items():
        t = re.sub(rf"(?<![\w]){w}(?![\w])", str(n), t)
    t = re.sub(r"[^\w\s%./-]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def _best_window_ratio(line_norm: str, name_norm: str) -> float:
    """بهترین شباهت پنجره لغتی متن با نام دارو."""
    if not name_norm:
        return 0.0
    if name_norm in line_norm:
        return 0.99
    tokens = line_norm.split()
    n = len(name_norm.split())
    best = 0.0
    for i in range(max(1, len(tokens) - n + 1)):
        window = " ".join(tokens[i:i + n])
        best = max(best, SequenceMatcher(None, window, name_norm).ratio())
    whole = SequenceMatcher(None, line_norm, name_norm).ratio() * 0.9
    return max(best, whole)


def match_drug(line_norm: str, drugs: list[Drug]) -> tuple[Drug | None, float, list[dict]]:
    scored = []
    for d in drugs:
        score = max(
            _best_window_ratio(line_norm, normalize(d.name_fa)),
            _best_window_ratio(line_norm, (d.name_en or "").lower()),
        )
        scored.append((score, d))
    scored.sort(key=lambda x: -x[0])
    best_score, best = scored[0] if scored else (0.0, None)
    candidates = [{"id": d.id, "name_fa": d.name_fa, "name_en": d.name_en, "score": round(s, 2)}
                  for s, d in scored[:3] if s >= 0.35]
    if best is not None and best_score >= 0.72:
        return best, best_score, candidates
    return None, best_score, candidates


# ---------- استخراج فراوانی مصرف ----------
_FREQ_PATTERNS = [
    (re.compile(r"هر\s*(\d+)\s*ساعت"), lambda m: max(1, min(6, round(24 / max(1, int(m.group(1))))))),
    (re.compile(r"(\d+)\s*(?:بار|نوبت|مرتبه|واحد)\s*(?:در|از)?\s*روز?"), lambda m: min(6, int(m.group(1)))),
    (re.compile(r"صبح[^,.]*و\s*ظهر[^,.]*و\s*شب"), lambda m: 3),
    (re.compile(r"صبح[^,.]*و\s*شب"), lambda m: 2),
    (re.compile(r"ظهر[^,.]*و\s*شب"), lambda m: 2),
    (re.compile(r"(\d+)\s*(?:بار|نوبت|مرتبه)"), lambda m: min(6, int(m.group(1)))),
    (re.compile(r"شب\s*ها|هر\s*شب|قبل\s*از\s*خواب"), lambda m: 1),
    (re.compile(r"روزانه|روزی\s*(?:\d+\s*)?(?:بار)?"), lambda m: 1),
]


def extract_frequency(line_norm: str, default: int = 1) -> tuple[int, str]:
    """(تعداد دفعات در روز، عبارت اصلی استخراج‌شده)"""
    for pattern, fn in _FREQ_PATTERNS:
        m = pattern.search(line_norm)
        if m:
            return fn(m), m.group(0).strip()
    return default, ""


# ---------- استخراج مدت درمان ----------
_DUR_MULT = {"روز": 1, "شب": 1, "هفته": 7, "ماه": 30, "day": 1, "week": 7, "month": 30}
_DUR_PATTERNS = [
    re.compile(r"به\s*مدت\s*(\d+)\s*(روز|شب|هفته|ماه|day|week|month)"),
    re.compile(r"(\d+)\s*(روز|شب|هفته|ماه|day|week|month)"),
]


def extract_duration(line_norm: str, default: int = 5) -> int:
    for pattern in _DUR_PATTERNS:
        m = pattern.search(line_norm)
        if m:
            days = int(m.group(1)) * _DUR_MULT.get(m.group(2), 1)
            return max(1, min(180, days))
    return default


# ---------- استخراج دوز و میلigram ----------
_DOSE_RE = re.compile(
    r"(\d+(?:[./]\d+)?)\s*(قرص|کپسول|قطره|پماد|اسپری|آمپول|پاف|واحد|بلیستر|ساشه|قهوه|مقدار)"
)
_STRENGTH_RE = re.compile(r"(\d{2,4})\s*(mg|میلی\s*گرم|گرم|میکروگرم|mcg|g\b|iu)")


def extract_dose_text(line_norm: str) -> str:
    m = _DOSE_RE.search(line_norm)
    if m:
        return f"{m.group(1)} {m.group(2)}"
    m = _STRENGTH_RE.search(line_norm)
    if m:
        return f"1 واحد ({m.group(1)} {m.group(2)})"
    return "1"


def extract_strength(line_norm: str) -> str:
    m = _STRENGTH_RE.search(line_norm)
    if m:
        return f"{m.group(1)} {m.group(2)}"
    return ""


def _is_header(line_norm: str) -> bool:
    if not line_norm or len(line_norm) < 3:
        return True
    if re.fullmatch(r"[\d\s./-]+", line_norm):
        return True
    for h in _HEADERS:
        if line_norm.startswith(h):
            return True
    return False


def parse_prescription_text(text: str, drugs: list[Drug]) -> dict:
    """متن نسخه → اقلام ساختاریافته برای ویرایش پزشک/داروخانه.

    خطوط OCR معمولاً چندبخشی هستند: «نام دارو» در یک خط و «دوز/فراوانی/مدت» در خط
    بعدی. ابتدا خطوطی که با بانک دارو تطبیق دارند پیدا می‌شوند، سپس خطوط ادامه (بدون
    تطبیق دارویی) به نزدیک‌ترین خط داروییِ قبل از خود چسبانده می‌شوند و پارامترها از
    متنِ تجمیع‌شده استخراج می‌شود.
    """
    raw_lines = [l for l in (text or "").splitlines()]
    norms = [normalize(l) for l in raw_lines]
    matched = []
    for line_norm in norms:
        if _is_header(line_norm):
            matched.append(None)
            continue
        drug, score, cands = match_drug(line_norm, drugs)
        matched.append((drug, score, cands) if drug else None)

    # گروه‌بندی: هر خط دارویی، خطوط ادامه تا خط دارویی بعدی را مصرف می‌کند
    groups: list[dict] = []
    consumed: set[int] = set()
    current: dict | None = None
    for idx, raw_line in enumerate(raw_lines):
        if matched[idx]:
            drug, score, cands = matched[idx]
            current = {"drug": drug, "score": score, "cands": cands,
                       "lines": [norms[idx]], "raw": raw_line.strip(), "idxs": [idx]}
            groups.append(current)
        elif current is not None and not _is_header(norms[idx]):
            current["lines"].append(norms[idx])
            current["idxs"].append(idx)

    items = []
    seen: set[int] = set()
    for g in groups:
        merged = " ".join(g["lines"])
        drug = g["drug"]
        if drug.id in seen:  # تکرار همان دارو در خطوط OCR
            continue
        seen.add(drug.id)
        consumed.update(g["idxs"])
        freq, times_text = extract_frequency(merged, drug.default_frequency or 1)
        items.append({
            "matched": True,
            "confidence": round(g["score"], 2),
            "drug_id": drug.id,
            "drug_name": drug.name_fa,
            "name_en": drug.name_en,
            "form": drug.form,
            "strength": extract_strength(merged) or (drug.strengths.split(",")[0].strip() if drug.strengths else ""),
            "dose_text": extract_dose_text(merged),
            "frequency": freq,
            "times_text": times_text,
            "duration_days": extract_duration(merged),
            "instructions": drug.food,
            "raw_line": " | ".join(raw_lines[i].strip() for i in g["idxs"]),
        })

    # خطوط بدون تطبیق دارویی (برای انتخاب دستی در رابط کاربری)
    for idx, raw_line in enumerate(raw_lines):
        if idx in consumed or _is_header(norms[idx]):
            continue
        if len(norms[idx]) < 4 and not re.search(r"\d", norms[idx]):
            continue
        _, _, cands = match_drug(norms[idx], drugs)
        items.append({
            "matched": False,
            "confidence": 0.0,
            "drug_id": None,
            "drug_name": raw_line.strip()[:60],
            "name_en": "",
            "form": "",
            "strength": extract_strength(norms[idx]),
            "dose_text": extract_dose_text(norms[idx]),
            "frequency": extract_frequency(norms[idx])[0],
            "times_text": extract_frequency(norms[idx])[1],
            "duration_days": extract_duration(norms[idx]),
            "instructions": "",
            "raw_line": raw_line.strip(),
            "candidates": cands,
        })
    return {"items": items}
