"""مدل‌های ORM — کاربران، بیماران، سوابق، آزمایش‌ها، داروها، نسخه‌ها و دوزها."""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def now() -> datetime:
    return datetime.now()


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    full_name: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(20))  # admin / doctor / pharmacy / patient
    phone: Mapped[str] = mapped_column(String(30), default="")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)

    patient: Mapped["Patient | None"] = relationship(
        back_populates="user", uselist=False, foreign_keys="Patient.user_id")


class Patient(Base):
    __tablename__ = "patients"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)  # P-1001
    full_name: Mapped[str] = mapped_column(String(120))
    national_id: Mapped[str] = mapped_column(String(20), default="")
    phone: Mapped[str] = mapped_column(String(30), default="")
    birth_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    gender: Mapped[str] = mapped_column(String(10), default="")
    blood_type: Mapped[str] = mapped_column(String(6), default="")
    allergies: Mapped[str] = mapped_column(Text, default="")   # حساسیت‌ها
    chronic: Mapped[str] = mapped_column(Text, default="")     # بیماری‌های زمینه‌ای
    notes: Mapped[str] = mapped_column(Text, default="")
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, unique=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)

    user: Mapped["User | None"] = relationship(back_populates="patient", foreign_keys=[user_id])
    histories: Mapped[list["MedicalEvent"]] = relationship(back_populates="patient",
                                                           cascade="all, delete-orphan",
                                                           order_by="MedicalEvent.date.desc()")
    labs: Mapped[list["LabResult"]] = relationship(back_populates="patient",
                                                   cascade="all, delete-orphan",
                                                   order_by="LabResult.date.desc()")
    prescriptions: Mapped[list["Prescription"]] = relationship(back_populates="patient",
                                                               order_by="Prescription.created_at.desc()")


class MedicalEvent(Base):
    """سوابق بیماری: بیماری، جراحی، حساسیت، واکسیناسون، یادداشت."""
    __tablename__ = "medical_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), index=True)
    date: Mapped[str] = mapped_column(String(10))  # YYYY-MM-DD
    kind: Mapped[str] = mapped_column(String(20), default="illness")  # illness/chronic/surgery/allergy/vaccine/note
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text, default="")
    recorded_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)

    patient: Mapped[Patient] = relationship(back_populates="histories")


class LabResult(Base):
    """نتایج آزمایش."""

    __tablename__ = "lab_results"

    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), index=True)
    date: Mapped[str] = mapped_column(String(10))
    test_name: Mapped[str] = mapped_column(String(120))
    value: Mapped[str] = mapped_column(String(40))
    unit: Mapped[str] = mapped_column(String(30), default="")
    ref_range: Mapped[str] = mapped_column(String(60), default="")
    status: Mapped[str] = mapped_column(String(12), default="normal")  # normal/high/low/borderline
    notes: Mapped[str] = mapped_column(Text, default="")
    recorded_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)

    patient: Mapped[Patient] = relationship(back_populates="labs")


class Drug(Base):
    """بانک دارو."""

    __tablename__ = "drugs"

    id: Mapped[int] = mapped_column(primary_key=True)
    name_fa: Mapped[str] = mapped_column(String(120), index=True)
    name_en: Mapped[str] = mapped_column(String(120), index=True)
    form: Mapped[str] = mapped_column(String(40), default="قرص")   # قرص/کپسول/شربت/...
    strengths: Mapped[str] = mapped_column(String(120), default="")  # "500 mg, 325 mg"
    category: Mapped[str] = mapped_column(String(60), default="")
    effects: Mapped[str] = mapped_column(Text, default="")      # کارکرد دارو
    usage: Mapped[str] = mapped_column(Text, default="")        # نحوه مصرف عمومی
    food: Mapped[str] = mapped_column(String(80), default="")   # نسبت با غذا
    side_effects: Mapped[str] = mapped_column(Text, default="")
    warnings: Mapped[str] = mapped_column(Text, default="")
    interactions: Mapped[str] = mapped_column(Text, default="")
    default_frequency: Mapped[int] = mapped_column(Integer, default=1)  # دفعات مصرف در روز
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class Prescription(Base):
    """نسخه — گردش کار: issued → received → prepared → delivered → finished."""

    __tablename__ = "prescriptions"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)  # RX-1403-0001
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), index=True)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    pharmacy_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="issued", index=True)
    issue_date: Mapped[str] = mapped_column(String(10))  # YYYY-MM-DD
    notes: Mapped[str] = mapped_column(Text, default="")
    ocr_text: Mapped[str] = mapped_column(Text, default="")
    image_path: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)

    patient: Mapped[Patient] = relationship(back_populates="prescriptions")
    doctor: Mapped[User] = relationship(foreign_keys=[doctor_id])
    pharmacy: Mapped["User | None"] = relationship(foreign_keys=[pharmacy_id])
    items: Mapped[list["PrescriptionItem"]] = relationship(back_populates="prescription",
                                                           cascade="all, delete-orphan")
    events: Mapped[list["PrescriptionEvent"]] = relationship(back_populates="prescription",
                                                             cascade="all, delete-orphan",
                                                             order_by="PrescriptionEvent.created_at")


class PrescriptionItem(Base):
    """قلم نسخه."""

    __tablename__ = "prescription_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    prescription_id: Mapped[int] = mapped_column(ForeignKey("prescriptions.id"), index=True)
    drug_id: Mapped[int | None] = mapped_column(ForeignKey("drugs.id"), nullable=True)
    drug_name: Mapped[str] = mapped_column(String(120))
    strength: Mapped[str] = mapped_column(String(40), default="")
    dose_text: Mapped[str] = mapped_column(String(80), default="۱ قرص")
    frequency: Mapped[int] = mapped_column(Integer, default=1)     # دفعات در روز
    times_text: Mapped[str] = mapped_column(String(120), default="")
    duration_days: Mapped[int] = mapped_column(Integer, default=5)
    instructions: Mapped[str] = mapped_column(String(300), default="")
    start_date: Mapped[str] = mapped_column(String(10), default="")

    prescription: Mapped[Prescription] = relationship(back_populates="items")
    drug: Mapped["Drug | None"] = relationship()
    doses: Mapped[list["DoseEvent"]] = relationship(back_populates="item",
                                                    cascade="all, delete-orphan")


class DoseEvent(Base):
    """یک دوز مشخص از برنامه مصرف بیمار."""

    __tablename__ = "dose_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("prescription_items.id"), index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), index=True)
    scheduled_date: Mapped[str] = mapped_column(String(10), index=True)
    scheduled_time: Mapped[str] = mapped_column(String(5))
    status: Mapped[str] = mapped_column(String(12), default="pending", index=True)  # pending/taken/missed/skipped
    taken_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    note: Mapped[str] = mapped_column(String(200), default="")

    item: Mapped[PrescriptionItem] = relationship(back_populates="doses")


class PrescriptionEvent(Base):
    """تاریخچه رویدادهای نسخه."""

    __tablename__ = "prescription_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    prescription_id: Mapped[int] = mapped_column(ForeignKey("prescriptions.id"), index=True)
    event: Mapped[str] = mapped_column(String(30))
    by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    note: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)

    prescription: Mapped[Prescription] = relationship(back_populates="events")
