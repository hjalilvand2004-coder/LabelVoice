"""تشخیص دارو از متن عکس جعبه دارو + توضیح شخصی‌سازی‌شده بر اساس نسخه بیمار."""
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Drug, DoseEvent, Patient, Prescription, User
from ..security import get_current_user
from ..services.parser import match_drug, normalize

router = APIRouter(prefix="/api/identify", tags=["identify"])

MISSED_GUIDE = ("اگر یک دوز را فراموش کردید: به‌محض یادآوری مصرف کنید؛ اگر به دوز بعدی نزدیک است، "
                "دوز فراموش‌شده را رد کنید و هرگز دوبرابر مصرف نکنید.")


class IdentifyIn(BaseModel):
    text: str
    patient_id: int | None = None  # برای کارکنان؛ بیمار همیشه پرونده خودش


def _drug_payload(d: Drug) -> dict:
    return {
        "id": d.id, "name_fa": d.name_fa, "name_en": d.name_en, "form": d.form,
        "strengths": d.strengths, "category": d.category, "effects": d.effects,
        "usage": d.usage, "food": d.food, "side_effects": d.side_effects,
        "warnings": d.warnings, "interactions": d.interactions,
        "default_frequency": d.default_frequency,
    }


def _personal_context(db: Session, patient: Patient, drug: Drug) -> dict:
    """اگر این دارو در نسخه تحویل‌شده بیمار باشد: توضیح شخصی بر اساس نسخه."""
    entries = []
    for rx in patient.prescriptions:
        if rx.status not in ("delivered", "finished"):
            continue
        for item in rx.items:
            if item.drug_id != drug.id:
                continue
            today_iso = date.today().isoformat()
            pending_today = (db.query(DoseEvent)
                               .filter(DoseEvent.item_id == item.id,
                                       DoseEvent.scheduled_date == today_iso,
                                       DoseEvent.status == "pending")
                               .order_by(DoseEvent.scheduled_time).all())
            upcoming = (db.query(DoseEvent)
                          .filter(DoseEvent.item_id == item.id,
                                  DoseEvent.status == "pending",
                                  DoseEvent.scheduled_date >= today_iso)
                          .order_by(DoseEvent.scheduled_date, DoseEvent.scheduled_time)
                          .limit(3).all())
            entries.append({
                "rx_code": rx.code,
                "doctor": rx.doctor.full_name if rx.doctor else "",
                "issue_date": rx.issue_date,
                "dose_text": item.dose_text,
                "frequency": item.frequency,
                "times_text": item.times_text,
                "duration_days": item.duration_days,
                "instructions": item.instructions,
                "start_date": item.start_date,
                "remaining_today": len(pending_today),
                "next_times": [d.scheduled_time for d in pending_today],
                "upcoming": [{"date": d.scheduled_date, "time": d.scheduled_time}
                             for d in upcoming],
            })
    return {"in_prescription": bool(entries), "entries": entries}


@router.post("/drug")
def identify_drug(body: IdentifyIn, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    patient = None
    if user.role == "patient":
        patient = db.query(Patient).filter(Patient.user_id == user.id).first()
        if not patient:
            raise HTTPException(status_code=403, detail="حساب شما به پرونده بیمار متصل نیست")
    elif body.patient_id:
        patient = db.get(Patient, body.patient_id)

    drugs = db.query(Drug).filter(Drug.active == True).all()  # noqa: E712
    text = body.text or ""
    best_drug, best_score, candidates = None, 0.0, []
    for line in text.splitlines():
        line_norm = normalize(line)
        if len(line_norm) < 3:
            continue
        drug, score, cands = match_drug(line_norm, drugs)
        if score > best_score:
            best_drug, best_score, candidates = drug, score, cands

    if not best_drug:
        return {
            "matched": False,
            "message": ("دارو در بانک اطلاعاتی شناسایی نشد. متن واضح‌تری بگیرید یا از فهرست "
                        "پیشنهادها انتخاب کنید؛ اگر در فهرست نیست، با داروخانه تماس بگیرید."),
            "candidates": candidates,
        }

    personal = _personal_context(db, patient, best_drug) if patient else None
    message = ""
    if personal and personal["in_prescription"]:
        e = personal["entries"][0]
        message = (f"این دارو در نسخهٔ فعال شما ({e['rx_code']}) وجود دارد: "
                   f"{e['dose_text']}، {e['frequency']} بار در روز، به مدت "
                   f"{e['duration_days']} روز.")
        if e["remaining_today"]:
            message += f" امروز {e['remaining_today']} دوز باقی مانده (ساعت: {', '.join(e['next_times'])})."
        else:
            message += " دوز امروز کامل شده است."
    elif patient is not None:
        message = ("این دارو در نسخه‌های فعال شما یافت نشد. فقط با نظر پزشک یا داروخانه مصرف کنید؛ "
                   "اگر نسخهٔ تازه‌ای دارید، آن را در داروخانه ثبت کنید.")
    else:
        message = "اطلاعات عمومی دارو:"

    return {
        "matched": True,
        "confidence": round(best_score, 2),
        "drug": _drug_payload(best_drug),
        "personal": personal,
        "message": message,
        "missed_guide": MISSED_GUIDE,
        "candidates": candidates,
    }
