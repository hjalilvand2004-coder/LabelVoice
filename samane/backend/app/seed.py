"""راه‌اندازی اولیه: ساخت جداول و داده اولیه (کاربران نمونه، بانک دارو، بیمار نمونه)."""
import json
import random
from datetime import date
from pathlib import Path

from sqlalchemy.orm import Session

from .db import Base, SessionLocal, engine
from .models import Drug, LabResult, MedicalEvent, Patient, User
from .security import hash_password

DRUGS_JSON = Path(__file__).resolve().parent / "data" / "drugs_fa.json"

DEMO_USERS = [
    ("admin", "admin123", "مدیر سامانه", "admin"),
    ("doctor", "doctor123", "دکتر مریم رستمی (نمونه)", "doctor"),
    ("pharmacy", "pharmacy123", "داروخانه مرکزی (نمونه)", "pharmacy"),
    ("patient", "patient123", "بیمار نمونه", "patient"),
]

DEMO_HISTORY = [
    ("2026-05-14", "illness", "سرماخوردگی و گلودرد", "درمان سرپایی در خانه سلامت؛ بهبود کامل پس از یک هفته."),
    ("2026-07-02", "chronic", "فشار خون خفیف", "تشخیص در چکاپ؛ تحت نظر پزشک عمومی."),
]
DEMO_LAB = [
    ("2026-07-02", "FBS (قند ناشتا)", "96", "mg/dL", "70-100", "normal",
     "چکاپ دوره‌ای — داده نمونه"),
    ("2026-07-02", "هموگلوبین (Hb)", "13.4", "g/dL", "12-16", "normal",
     "داده نمونه برای نمایش گزارش"),
]


def _seed_users(db: Session) -> dict[str, User]:
    users: dict[str, User] = {}
    for username, password, full_name, role in DEMO_USERS:
        existing = db.query(User).filter(User.username == username).first()
        if existing:
            users[username] = existing
            continue
        user = User(username=username, password_hash=hash_password(password),
                    full_name=full_name, role=role)
        db.add(user)
        users[username] = user
    db.commit()
    return users


def _seed_drugs(db: Session) -> int:
    data = json.loads(DRUGS_JSON.read_text(encoding="utf-8"))
    added = 0
    for entry in data:
        exists = db.query(Drug).filter(Drug.name_en == entry["name_en"]).first()
        if exists:
            continue
        db.add(Drug(
            name_fa=entry["name_fa"], name_en=entry["name_en"], form=entry.get("form", "قرص"),
            strengths=entry.get("strengths", ""), category=entry.get("category", ""),
            effects=entry.get("effects", ""), usage=entry.get("usage", ""),
            food=entry.get("food", ""), side_effects=entry.get("side_effects", ""),
            warnings=entry.get("warnings", ""), interactions=entry.get("interactions", ""),
            default_frequency=entry.get("default_frequency", 1),
        ))
        added += 1
    db.commit()
    return added


def _seed_demo_patient(db: Session, users: dict[str, User]) -> None:
    if db.query(Patient).filter(Patient.code == "P-1001").first():
        return
    patient = Patient(
        code="P-1001", full_name="بیمار نمونه", national_id="", phone="0912-0000000",
        birth_year=1370, gender="f", blood_type="O+",
        allergies="", chronic="", notes="پرونده نمونه برای آشنایی با سامانه",
        user_id=users["patient"].id if "patient" in users else None,
        created_by_id=users["admin"].id if "admin" in users else None,
    )
    db.add(patient)
    db.flush()
    for dt, kind, title, desc in DEMO_HISTORY:
        db.add(MedicalEvent(patient_id=patient.id, date=dt, kind=kind,
                            title=title, description=desc,
                            recorded_by_id=users.get("doctor").id))
    for dt, test, value, unit, ref, status, note in DEMO_LAB:
        db.add(LabResult(patient_id=patient.id, date=dt, test_name=test, value=value,
                         unit=unit, ref_range=ref, status=status, notes=note,
                         recorded_by_id=users.get("doctor").id))
    db.commit()


def next_patient_code(db: Session) -> str:
    for _ in range(50):
        code = f"P-{random.randint(1000, 9999)}"
        if not db.query(Patient).filter(Patient.code == code).first():
            return code
    return f"P-{random.randint(10000, 99999)}"


def init_db() -> None:
    Base.metadata.create_all(engine)
    db = SessionLocal()
    try:
        users = _seed_users(db)
        _seed_drugs(db)
        _seed_demo_patient(db, users)
    finally:
        db.close()
