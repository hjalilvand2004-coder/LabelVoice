"""نسخه‌ها: تحلیل OCR، ثبت نسخه، گردش کار داروخانه و برنامه مصرف."""
from datetime import date
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..config import RX_STATUS_FA, UPLOAD_DIR
from ..db import get_db
from ..models import (DoseEvent, Drug, Patient, Prescription, PrescriptionEvent,
                      PrescriptionItem, User)
from ..security import get_current_user, require_roles
from ..services import ocr as ocr_service
from ..services.parser import parse_prescription_text
from ..services.scheduler import generate_schedule, mark_missed

router = APIRouter(prefix="/api", tags=["prescriptions"])
CREATE_ROLES = ("admin", "doctor")
PHARM_ROLES = ("admin", "pharmacy")


class OcrTextIn(BaseModel):
    text: str


class OcrImageIn(BaseModel):
    image_base64: str


class ItemIn(BaseModel):
    drug_id: int | None = None
    drug_name: str
    strength: str = ""
    dose_text: str = "1"
    frequency: int = Field(default=1, ge=1, le=6)
    times_text: str = ""
    duration_days: int = Field(default=5, ge=1, le=180)
    instructions: str = ""


class PrescriptionIn(BaseModel):
    patient_id: int
    items: list[ItemIn] = Field(min_length=1)
    notes: str = ""
    ocr_text: str = ""
    image_base64: str = ""


class StatusIn(BaseModel):
    status: str
    note: str = ""


def _rx_guard(rid: int, user: User, db: Session) -> Prescription:
    rx = db.get(Prescription, rid)
    if not rx:
        raise HTTPException(status_code=404, detail="نسخه یافت نشد")
    if user.role == "patient":
        p = db.query(Patient).filter(Patient.user_id == user.id).first()
        if not p or rx.patient_id != p.id:
            raise HTTPException(status_code=403, detail="این نسخه متعلق به شما نیست")
    return rx


def _rx_brief(rx: Prescription, db: Session) -> dict:
    patient = rx.patient
    return {
        "id": rx.id, "code": rx.code, "status": rx.status,
        "status_fa": RX_STATUS_FA.get(rx.status, rx.status),
        "issue_date": rx.issue_date, "notes": rx.notes,
        "patient": {"id": patient.id, "code": patient.code, "full_name": patient.full_name},
        "doctor": rx.doctor.full_name if rx.doctor else "",
        "pharmacy": rx.pharmacy.full_name if rx.pharmacy else "",
        "items_count": len(rx.items),
        "created_at": rx.created_at.isoformat(timespec="seconds"),
        "has_image": bool(rx.image_path),
    }


def _item_progress(item: PrescriptionItem) -> dict:
    doses = item.doses
    taken = sum(1 for d in doses if d.status == "taken")
    missed = sum(1 for d in doses if d.status == "missed")
    pending = sum(1 for d in doses if d.status == "pending")
    today = date.today().isoformat()
    remaining_days = len({d.scheduled_date for d in doses
                          if d.status == "pending" and d.scheduled_date >= today})
    return {"taken": taken, "missed": missed, "pending": pending,
            "remaining_days": remaining_days}


# ------------------------- تحلیل نسخه -------------------------
@router.post("/ocr/parse")
def ocr_parse(body: OcrTextIn, user: User = Depends(require_roles(*CREATE_ROLES, "pharmacy")),
              db: Session = Depends(get_db)):
    drugs = db.query(Drug).filter(Drug.active == True).all()  # noqa: E712
    return parse_prescription_text(body.text, drugs)


@router.post("/ocr/image")
def ocr_image(body: OcrImageIn, user: User = Depends(require_roles(*CREATE_ROLES, "pharmacy"))):
    """OCR سمت سرور (fallback) — در نسخه پرتیبل OCR اصلی در مرورگر انجام می‌شود."""
    if not ocr_service.available():
        return {"available": False, "text": "",
                "message": "OCR سمت سرور فعال نیست؛ از دکمه «تحلیل با مرورگر» استفاده کنید."}
    raw = ocr_service.decode_image(body.image_base64)
    try:
        text = ocr_service.ocr_image_bytes(raw)
    except Exception as exc:  # noqa: BLE001
        return {"available": False, "text": "", "message": f"خطا در پردازش تصویر: {exc}"}
    return {"available": True, "text": ocr_service.normalize_ocr_text(text)}


# ------------------------- ثبت و فهرست -------------------------
@router.post("/prescriptions")
def create_prescription(body: PrescriptionIn,
                        user: User = Depends(require_roles(*CREATE_ROLES)),
                        db: Session = Depends(get_db)):
    patient = db.get(Patient, body.patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="بیمار یافت نشد")
    seq = db.query(Prescription).count() + 1
    rx = Prescription(code=f"RX-{date.today().year}-{seq:04d}",
                      patient_id=patient.id, doctor_id=user.id,
                      status="issued", issue_date=date.today().isoformat(),
                      notes=body.notes, ocr_text=body.ocr_text)
    db.add(rx)
    db.flush()  # rx.id برای اتصال اقلام
    for it in body.items:
        drug = db.get(Drug, it.drug_id) if it.drug_id else None
        db.add(PrescriptionItem(
            prescription_id=rx.id, drug_id=drug.id if drug else None,
            drug_name=drug.name_fa if drug else it.drug_name,
            strength=it.strength or (drug.strengths.split(",")[0].strip() if drug and drug.strengths else ""),
            dose_text=it.dose_text, frequency=it.frequency,
            times_text=it.times_text, duration_days=it.duration_days,
            instructions=it.instructions or (drug.food if drug else ""),
            start_date=""))
    db.flush()
    if body.image_base64:
        try:
            raw = ocr_service.decode_image(body.image_base64)
            UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
            img_path = UPLOAD_DIR / f"rx_{rx.code}.jpg"
            img_path.write_bytes(raw)
            rx.image_path = str(img_path)
        except Exception:  # noqa: BLE001
            rx.image_path = ""
    db.add(PrescriptionEvent(prescription_id=rx.id, event="issued",
                             by_user_id=user.id, note="ثبت نسخه"))
    db.commit()
    return _rx_brief(rx, db)


@router.get("/prescriptions")
def list_prescriptions(status: str = "", patient_id: int | None = None, query: str = "",
                       user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(Prescription)
    if user.role == "patient":
        p = db.query(Patient).filter(Patient.user_id == user.id).first()
        q = q.filter(Prescription.patient_id == (p.id if p else -1))
    elif patient_id:
        q = q.filter(Prescription.patient_id == patient_id)
    if status:
        q = q.filter(Prescription.status == status)
    rxs = q.order_by(Prescription.created_at.desc()).all()
    if query.strip():
        like = f"%{query.strip()}%"
        rxs = [rx for rx in rxs if like in rx.code or like in rx.patient.full_name]
    return [_rx_brief(rx, db) for rx in rxs]


@router.get("/prescriptions/{rx_id}")
def prescription_detail(rx_id: int, user: User = Depends(get_current_user),
                        db: Session = Depends(get_db)):
    rx = _rx_guard(rx_id, user, db)
    data = _rx_brief(rx, db)
    data["ocr_text"] = rx.ocr_text
    data["items"] = [{
        "id": i.id, "drug_id": i.drug_id, "drug_name": i.drug_name,
        "strength": i.strength, "dose_text": i.dose_text, "frequency": i.frequency,
        "times_text": i.times_text, "duration_days": i.duration_days,
        "instructions": i.instructions, "start_date": i.start_date,
        "progress": _item_progress(i),
    } for i in rx.items]
    data["events"] = [{
        "event": e.event, "note": e.note,
        "by": db.get(User, e.by_user_id).full_name if e.by_user_id else "",
        "at": e.created_at.isoformat(timespec="seconds"),
    } for e in rx.events]
    return data


# ------------------------- گردش کار -------------------------
_TRANSITIONS = {
    "issued": [("received", PHARM_ROLES, "دریافت در داروخانه"),
               ("canceled", CREATE_ROLES, "لغو نسخه")],
    "received": [("prepared", PHARM_ROLES, "آماده‌سازی اقلام"),
                 ("canceled", CREATE_ROLES, "لغو نسخه")],
    "prepared": [("delivered", PHARM_ROLES, "تحویل به بیمار")],
    "delivered": [("finished", CREATE_ROLES, "پایان دوره درمان")],
}


@router.post("/prescriptions/{rx_id}/status")
def change_status(rx_id: int, body: StatusIn, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    rx = _rx_guard(rx_id, user, db)
    allowed = _TRANSITIONS.get(rx.status, [])
    match = next((t for t in allowed if t[0] == body.status), None)
    if not match:
        raise HTTPException(
            status_code=422,
            detail=f"تغییر وضعیت از «{RX_STATUS_FA.get(rx.status, rx.status)}» به «{body.status}» مجاز نیست")
    new_status, roles, label = match
    if user.role not in roles:
        raise HTTPException(status_code=403, detail="این عملیات برای نقش شما مجاز نیست")
    rx.status = new_status
    if new_status == "delivered":
        rx.pharmacy_id = user.id
        generated = generate_schedule(db, rx)
        db.add(PrescriptionEvent(prescription_id=rx.id, event="delivered", by_user_id=user.id,
                                 note=f"{label} — برنامه مصرف با {generated} دوز ساخته شد"))
        mark_missed(db, rx.patient_id)
    else:
        db.add(PrescriptionEvent(prescription_id=rx.id, event=new_status,
                                 by_user_id=user.id, note=body.note or label))
    db.commit()
    return {"ok": True, "status": rx.status, "status_fa": RX_STATUS_FA.get(rx.status)}


@router.get("/prescriptions/{rx_id}/doses")
def prescription_doses(rx_id: int, user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    rx = _rx_guard(rx_id, user, db)
    mark_missed(db, rx.patient_id)
    out = {}
    for item in rx.items:
        rows = (db.query(DoseEvent)
                  .filter(DoseEvent.item_id == item.id)
                  .order_by(DoseEvent.scheduled_date, DoseEvent.scheduled_time).all())
        out[str(item.id)] = [{
            "id": d.id, "date": d.scheduled_date, "time": d.scheduled_time,
            "status": d.status,
        } for d in rows]
    return out
