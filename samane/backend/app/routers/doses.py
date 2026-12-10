"""دوزهای مصرف بیمار: امروز، یادآور، ثبت مصرف/رد کردن."""
from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session, joinedload

from ..db import get_db
from ..models import DoseEvent, Patient, PrescriptionItem, User
from ..security import get_current_user, require_roles
from ..services.scheduler import adherence, mark_missed, next_dose

router = APIRouter(prefix="/api/doses", tags=["doses"])

MISSED_GUIDE = ("اگر یک دوز را فراموش کردید: به‌محض یادآوری مصرف کنید؛ اگر به دوز بعدی نزدیک است، "
                "دوز فراموش‌شده را رد کنید و هرگز دوبرابر مصرف نکنید.")


class DoseAction(BaseModel):
    note: str = ""


def _own_patient(user: User, db: Session) -> Patient:
    p = db.query(Patient).filter(Patient.user_id == user.id).first()
    if not p:
        raise HTTPException(status_code=403, detail="حساب شما به پرونده بیمار متصل نیست")
    return p


def _dose_rows(db: Session, patient_id: int, day: str) -> list[dict]:
    rows = (db.query(DoseEvent)
              .options(joinedload(DoseEvent.item))
              .filter(DoseEvent.patient_id == patient_id,
                      DoseEvent.scheduled_date == day)
              .order_by(DoseEvent.scheduled_time, DoseEvent.id).all())
    out = []
    for d in rows:
        item = d.item
        out.append({
            "id": d.id, "date": d.scheduled_date, "time": d.scheduled_time,
            "status": d.status, "note": d.note,
            "drug_name": item.drug_name, "strength": item.strength,
            "dose_text": item.dose_text, "instructions": item.instructions,
            "prescription_id": item.prescription_id,
        })
    return out


@router.get("/today")
def today(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    patient = _own_patient(user, db)
    mark_missed(db, patient.id)
    today_iso = date.today().isoformat()
    ad = adherence(db, patient.id)
    nxt = next_dose(db, patient.id)
    week_missed = (db.query(DoseEvent)
                     .filter(DoseEvent.patient_id == patient.id,
                             DoseEvent.status == "missed",
                             DoseEvent.scheduled_date >= (date.today() - timedelta(days=7)).isoformat())
                     .count())
    return {
        "date": today_iso,
        "doses": _dose_rows(db, patient.id, today_iso),
        "adherence": ad,
        "missed_recent": week_missed,
        "next": ({"date": nxt.scheduled_date, "time": nxt.scheduled_time,
                  "drug_name": nxt.item.drug_name, "dose_text": nxt.item.dose_text}
                 if nxt else None),
        "missed_guide": MISSED_GUIDE,
    }


@router.get("")
def list_doses(patient_id: int, date_str: str = "",
               user: User = Depends(require_roles("admin", "doctor", "pharmacy")),
               db: Session = Depends(get_db)):
    day = date_str or date.today().isoformat()
    mark_missed(db, patient_id)
    return {"date": day, "doses": _dose_rows(db, patient_id, day)}


def _get_dose_for_action(dose_id: int, user: User, db: Session) -> DoseEvent:
    dose = db.get(DoseEvent, dose_id)
    if not dose:
        raise HTTPException(status_code=404, detail="دوز یافت نشد")
    if user.role == "patient":
        p = _own_patient(user, db)
        if dose.patient_id != p.id:
            raise HTTPException(status_code=403, detail="این دوز متعلق به شما نیست")
    elif user.role == "doctor":
        pass  # پزشک برای پیگیری درمان مجاز است
    return dose


@router.post("/{dose_id}/take")
def take(dose_id: int, body: DoseAction, user: User = Depends(get_current_user),
         db: Session = Depends(get_db)):
    dose = _get_dose_for_action(dose_id, user, db)
    if dose.status not in ("pending", "missed"):
        raise HTTPException(status_code=422, detail="این دوز قبلاً ثبت شده است")
    dose.status = "taken"
    dose.taken_at = datetime.now()
    dose.note = body.note
    db.commit()
    return {"ok": True, "status": "taken"}


@router.post("/{dose_id}/skip")
def skip(dose_id: int, body: DoseAction, user: User = Depends(get_current_user),
         db: Session = Depends(get_db)):
    dose = _get_dose_for_action(dose_id, user, db)
    if dose.status not in ("pending", "missed"):
        raise HTTPException(status_code=422, detail="این دوز قبلاً ثبت شده است")
    dose.status = "skipped"
    dose.note = body.note
    db.commit()
    return {"ok": True, "status": "skipped"}
