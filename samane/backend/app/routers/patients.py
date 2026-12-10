"""بخش بیماران/مشتریان: پرونده، سوابق بیماری، نتایج آزمایش، روند درمان و گزارش."""
import html
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..config import APP_NAME, APP_VERSION, RX_STATUS_FA
from ..db import get_db
from ..models import LabResult, MedicalEvent, Patient, Prescription, User
from ..security import get_current_user, hash_password, require_roles
from ..seed import next_patient_code
from ..services.scheduler import adherence

router = APIRouter(prefix="/api/patients", tags=["patients"])
STAFF_ROLES = ("admin", "doctor", "pharmacy")

KIND_FA = {
    "illness": "بیماری", "chronic": "بیماری زمینه‌ای", "surgery": "جراحی",
    "allergy": "حساسیت", "vaccine": "واکسیناسون", "note": "یادداشت",
}
LAB_STATUS_FA = {"normal": "طبیعی", "high": "بالا", "low": "پایین", "borderline": "مرزی"}
LAB_STATUS_COLOR = {"normal": "#43A047", "high": "#E53935", "low": "#FB8C00",
                    "borderline": "#FDD835"}


class PatientIn(BaseModel):
    full_name: str
    national_id: str = ""
    phone: str = ""
    birth_year: int | None = None
    gender: str = ""
    blood_type: str = ""
    allergies: str = ""
    chronic: str = ""
    notes: str = ""
    account_username: str = ""   # اگر پر شود، حساب کاربری بیمار ساخته می‌شود
    account_password: str = ""


class PatientUpdate(BaseModel):
    full_name: str | None = None
    national_id: str | None = None
    phone: str | None = None
    birth_year: int | None = None
    gender: str | None = None
    blood_type: str | None = None
    allergies: str | None = None
    chronic: str | None = None
    notes: str | None = None


class HistoryIn(BaseModel):
    date: str
    kind: str = "illness"
    title: str
    description: str = ""


class LabIn(BaseModel):
    date: str
    test_name: str
    value: str
    unit: str = ""
    ref_range: str = ""
    status: str = "normal"
    notes: str = ""


def get_patient_or_403(patient_id: int, user: User, db: Session) -> Patient:
    p = db.get(Patient, patient_id)
    if not p:
        raise HTTPException(status_code=404, detail="بیمار یافت نشد")
    if user.role == "patient" and p.user_id != user.id:
        raise HTTPException(status_code=403, detail="اجازه دسترسی به این پرونده را ندارید")
    return p


def _profile(p: Patient, db: Session) -> dict:
    linked = p.user
    return {
        "id": p.id, "code": p.code, "full_name": p.full_name,
        "national_id": p.national_id, "phone": p.phone, "birth_year": p.birth_year,
        "gender": p.gender, "blood_type": p.blood_type, "allergies": p.allergies,
        "chronic": p.chronic, "notes": p.notes,
        "has_account": bool(linked and linked.active),
        "account_username": linked.username if linked else None,
    }


def _rx_brief(rx: Prescription) -> dict:
    return {
        "id": rx.id, "code": rx.code, "status": rx.status,
        "status_fa": RX_STATUS_FA.get(rx.status, rx.status),
        "issue_date": rx.issue_date,
        "doctor": rx.doctor.full_name if rx.doctor else "",
        "items": [{"drug_name": i.drug_name, "strength": i.strength,
                   "dose_text": i.dose_text, "frequency": i.frequency,
                   "duration_days": i.duration_days} for i in rx.items],
    }


@router.get("")
def list_patients(query: str = "", user: User = Depends(require_roles(*STAFF_ROLES)),
                  db: Session = Depends(get_db)):
    q = db.query(Patient)
    if query.strip():
        like = f"%{query.strip()}%"
        q = q.filter(Patient.full_name.like(like) | Patient.code.like(like) |
                     Patient.phone.like(like) | Patient.national_id.like(like))
    return [_profile(p, db) for p in q.order_by(Patient.full_name).all()]


@router.post("")
def create_patient(body: PatientIn, user: User = Depends(require_roles(*STAFF_ROLES)),
                   db: Session = Depends(get_db)):
    patient = Patient(code=next_patient_code(db), **{k: v for k, v in body.model_dump().items()
                                                     if k not in ("account_username", "account_password")},
                      created_by_id=user.id)
    if body.account_username and body.account_password:
        if db.query(User).filter(User.username == body.account_username).first():
            raise HTTPException(status_code=409, detail="نام کاربری انتخابی قبلاً ثبت شده است")
        account = User(username=body.account_username,
                       password_hash=hash_password(body.account_password),
                       full_name=body.full_name, role="patient")
        db.add(account)
        db.flush()
        patient.user_id = account.id
    db.add(patient)
    db.commit()
    return _profile(patient, db)


@router.get("/{patient_id}")
def patient_detail(patient_id: int, user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    p = get_patient_or_403(patient_id, user, db)
    data = _profile(p, db)
    data["histories"] = [{
        "id": h.id, "date": h.date, "kind": h.kind, "kind_fa": KIND_FA.get(h.kind, h.kind),
        "title": h.title, "description": h.description,
        "recorded_by": db.get(User, h.recorded_by_id).full_name if h.recorded_by_id else "",
    } for h in p.histories]
    data["labs"] = [{
        "id": l.id, "date": l.date, "test_name": l.test_name, "value": l.value,
        "unit": l.unit, "ref_range": l.ref_range, "status": l.status,
        "status_fa": LAB_STATUS_FA.get(l.status, l.status), "notes": l.notes,
    } for l in p.labs]
    data["prescriptions"] = [_rx_brief(rx) for rx in p.prescriptions]
    return data


@router.put("/{patient_id}")
def update_patient(patient_id: int, body: PatientUpdate,
                   user: User = Depends(require_roles(*STAFF_ROLES)), db: Session = Depends(get_db)):
    p = get_patient_or_403(patient_id, user, db)
    for k, v in body.model_dump().items():
        if v is not None:
            setattr(p, k, v)
    db.commit()
    return _profile(p, db)


@router.post("/{patient_id}/history")
def add_history(patient_id: int, body: HistoryIn,
                user: User = Depends(require_roles(*STAFF_ROLES)), db: Session = Depends(get_db)):
    p = get_patient_or_403(patient_id, user, db)
    event = MedicalEvent(patient_id=p.id, **body.model_dump(), recorded_by_id=user.id)
    db.add(event)
    db.commit()
    return {"ok": True, "id": event.id}


@router.post("/{patient_id}/labs")
def add_lab(patient_id: int, body: LabIn,
            user: User = Depends(require_roles(*STAFF_ROLES)), db: Session = Depends(get_db)):
    p = get_patient_or_403(patient_id, user, db)
    lab = LabResult(patient_id=p.id, **body.model_dump(), recorded_by_id=user.id)
    db.add(lab)
    db.commit()
    return {"ok": True, "id": lab.id}


@router.delete("/history/{history_id}")
def del_history(history_id: int, user: User = Depends(require_roles("admin", "doctor")),
                db: Session = Depends(get_db)):
    h = db.get(MedicalEvent, history_id)
    if not h:
        raise HTTPException(status_code=404, detail="سابقه یافت نشد")
    db.delete(h)
    db.commit()
    return {"ok": True}


@router.delete("/labs/{lab_id}")
def del_lab(lab_id: int, user: User = Depends(require_roles("admin", "doctor")),
            db: Session = Depends(get_db)):
    l = db.get(LabResult, lab_id)
    if not l:
        raise HTTPException(status_code=404, detail="نتیجه آزمایش یافت نشد")
    db.delete(l)
    db.commit()
    return {"ok": True}


@router.get("/{patient_id}/treatment")
def treatment_course(patient_id: int, user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    """روند درمانی که سامانه از نسخه‌ها می‌سازد: برنامه مصرف و درصد پایبندی."""
    p = get_patient_or_403(patient_id, user, db)
    rx_list = []
    for rx in p.prescriptions:
        if rx.status != "delivered":
            continue
        items = []
        for i in rx.items:
            doses = i.doses
            taken = sum(1 for d in doses if d.status == "taken")
            missed = sum(1 for d in doses if d.status == "missed")
            pending = sum(1 for d in doses if d.status == "pending")
            remaining_days = len({d.scheduled_date for d in doses
                                  if d.status == "pending"})
            items.append({
                "drug_name": i.drug_name, "strength": i.strength,
                "dose_text": i.dose_text, "frequency": i.frequency,
                "times_text": i.times_text, "duration_days": i.duration_days,
                "instructions": i.instructions, "start_date": i.start_date,
                "taken": taken, "missed": missed, "pending": pending,
                "remaining_days": remaining_days,
                "percent": round(taken / (taken + missed) * 100) if (taken + missed) else None,
            })
        rx_list.append({**_rx_brief(rx), "items_detail": items})
    return {"patient": _profile(p, db), "adherence": adherence(db, p.id),
            "active_prescriptions": rx_list}


# ------------------------- گزارش قابل چاپ -------------------------
def _report_html(db: Session, p: Patient) -> str:
    from ..services.scheduler import adherence as _ad
    ad = _ad(db, p.id)

    def esc(s: str) -> str:
        return html.escape(s or "—")

    hist_rows = "".join(
        f"<tr><td>{esc(h.date)}</td><td>{esc(KIND_FA.get(h.kind, h.kind))}</td>"
        f"<td>{esc(h.title)}</td><td>{esc(h.description)}</td></tr>"
        for h in p.histories) or "<tr><td colspan='4'>موردی ثبت نشده است</td></tr>"
    lab_rows = "".join(
        f"<tr><td>{esc(l.date)}</td><td>{esc(l.test_name)}</td><td>{esc(l.value)} {esc(l.unit)}</td>"
        f"<td>{esc(l.ref_range)}</td>"
        f"<td style='color:{LAB_STATUS_COLOR.get(l.status, '#333')};font-weight:bold'>"
        f"{esc(LAB_STATUS_FA.get(l.status, l.status))}</td><td>{esc(l.notes)}</td></tr>"
        for l in p.labs) or "<tr><td colspan='6'>موردی ثبت نشده است</td></tr>"
    rx_blocks = ""
    for rx in p.prescriptions:
        items = "".join(
            f"<li>{esc(i.drug_name)} {esc(i.strength)} — {esc(i.dose_text)} × {i.frequency} بار در روز — "
            f"به مدت {i.duration_days} روز" + (f" — {esc(i.instructions)}" if i.instructions else "") + "</li>"
            for i in rx.items) or "<li>بدون قلم دارویی</li>"
        rx_blocks += (
            f"<div class='card'><h3>{esc(rx.code)} — {esc(RX_STATUS_FA.get(rx.status, rx.status))}</h3>"
            f"<p class='muted'>تاریخ صدور: {esc(rx.issue_date)} | پزشک: "
            f"{esc(rx.doctor.full_name if rx.doctor else '')}</p><ul>{items}</ul></div>")
    if not rx_blocks:
        rx_blocks = "<p>نسخه‌ای ثبت نشده است.</p>"
    ad_text = ("—" if ad["adherence_percent"] is None else f"{ad['adherence_percent']}٪")
    return f"""<!DOCTYPE html><html lang="fa" dir="rtl"><head><meta charset="utf-8">
<title>گزارش بیمار {esc(p.full_name)}</title><style>
body{{font-family:Vazirmatn,Tahoma,sans-serif;direction:rtl;margin:24px;color:#1a237e;background:#fff}}
h1{{color:#1E88E5;font-size:22px;border-bottom:3px solid #1E88E5;padding-bottom:8px}}
h2{{color:#1a237e;font-size:17px;margin-top:26px;border-right:4px solid #43A047;padding-right:8px}}
table{{width:100%;border-collapse:collapse;font-size:13px}}th{{background:#E3F2FD;color:#0d47a1}}
th,td{{border:1px solid #BBDEFB;padding:6px 8px;text-align:right}}
.card{{border:1px solid #E3F2FD;border-radius:8px;padding:10px 14px;margin:10px 0}}
.muted{{color:#607d8b;font-size:12px}}ul{{margin:4px 16px;padding:0}}
.badges span{{display:inline-block;background:#E8F5E9;border:1px solid #C8E6C9;border-radius:6px;padding:4px 10px;margin-left:6px;font-size:13px}}
footer{{margin-top:30px;font-size:11px;color:#78909c;border-top:1px dashed #B0BEC5;padding-top:8px}}
.print{{position:fixed;top:16px;left:16px;background:#1E88E5;color:#fff;border:none;padding:8px 18px;border-radius:8px;cursor:pointer}}
@media print{{.print{{display:none}}}}
</style></head><body>
<button class="print" onclick="window.print()">چاپ / ذخیره PDF</button>
<h1>{APP_NAME} — گزارش بیمار</h1>
<div class="badges"><span>کد پرونده: {esc(p.code)}</span><span>نام: {esc(p.full_name)}</span>
<span>کد ملی: {esc(p.national_id)}</span><span>تلفن: {esc(p.phone)}</span>
<span>گروه خونی: {esc(p.blood_type)}</span><span>سال تولد: {esc(str(p.birth_year) if p.birth_year else "")}</span></div>
<h2>حساسیت‌ها و بیماری‌های زمینه‌ای</h2>
<p>حساسیت‌ها: {esc(p.allergies)} | بیماری‌های زمینه‌ای: {esc(p.chronic)}</p>
<h2>روند درمان جاری</h2>
<p>کل دوزهای برنامه‌ریزی‌شده: {ad['total']} | مصرف‌شده: {ad['taken']} | فراموش‌شده: {ad['missed']} |
پایبندی به درمان: <b>{ad_text}</b></p>
{rx_blocks}
<h2>نتایج آزمایش‌ها</h2>
<table><tr><th>تاریخ</th><th>آزمایش</th><th>نتیجه</th><th>دامنه مرجع</th><th>وضعیت</th><th>یادداشت</th></tr>{lab_rows}</table>
<h2>سوابق بیماری</h2>
<table><tr><th>تاریخ</th><th>نوع</th><th>عنوان</th><th>توضیح</th></tr>{hist_rows}</table>
<footer>نسخه {APP_VERSION} — این گزارش صرفاً خلاصه اطلاعاتی است و جایگزین نظر پزشک نیست. {APP_NAME}</footer>
</body></html>"""


@router.get("/{patient_id}/report.html", response_class=HTMLResponse)
def patient_report(patient_id: int, user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    p = get_patient_or_403(patient_id, user, db)
    return _report_html(db, p)
