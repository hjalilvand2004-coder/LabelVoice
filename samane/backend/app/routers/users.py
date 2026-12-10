"""مدیریت کاربران — فقط ادمین سیستم."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..config import ROLES
from ..db import get_db
from ..models import Patient, User
from ..security import hash_password, require_roles
from ..seed import next_patient_code

router = APIRouter(prefix="/api/users", tags=["users"])


class PatientProfileIn(BaseModel):
    full_name: str
    phone: str = ""
    national_id: str = ""
    birth_year: int | None = None
    gender: str = ""
    blood_type: str = ""
    allergies: str = ""
    chronic: str = ""
    notes: str = ""


class UserIn(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=4, max_length=64)
    full_name: str
    role: str
    phone: str = ""
    patient: PatientProfileIn | None = None


class UserUpdate(BaseModel):
    full_name: str | None = None
    phone: str | None = None
    role: str | None = None
    active: bool | None = None
    password: str | None = None


def _payload(user: User, db: Session) -> dict:
    linked = db.query(Patient).filter(Patient.user_id == user.id).first()
    return {
        "id": user.id, "username": user.username, "full_name": user.full_name,
        "role": user.role, "phone": user.phone, "active": user.active,
        "patient_id": linked.id if linked else None,
        "patient_code": linked.code if linked else None,
    }


@router.get("")
def list_users(user: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    users = db.query(User).order_by(User.id).all()
    return [_payload(u, db) for u in users]


@router.post("")
def create_user(body: UserIn, admin: User = Depends(require_roles("admin")),
                db: Session = Depends(get_db)):
    if body.role not in ROLES:
        raise HTTPException(status_code=422, detail="نقش نامعتبر است")
    if db.query(User).filter(User.username == body.username).first():
        raise HTTPException(status_code=409, detail="این نام کاربری قبلاً ثبت شده است")
    user = User(username=body.username, password_hash=hash_password(body.password),
                full_name=body.full_name, role=body.role, phone=body.phone)
    db.add(user)
    db.flush()
    if body.role == "patient" and body.patient:
        patient = Patient(code=next_patient_code(db), **body.patient.model_dump(),
                          user_id=user.id, created_by_id=admin.id)
        db.add(patient)
    db.commit()
    return _payload(user, db)


@router.put("/{user_id}")
def update_user(user_id: int, body: UserUpdate,
                admin: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="کاربر یافت نشد")
    if body.full_name is not None:
        user.full_name = body.full_name
    if body.phone is not None:
        user.phone = body.phone
    if body.role is not None:
        if body.role not in ROLES:
            raise HTTPException(status_code=422, detail="نقش نامعتبر است")
        user.role = body.role
    if body.active is not None:
        if user.id == admin.id and not body.active:
            raise HTTPException(status_code=422, detail="نمی‌توانید حساب خودتان را غیرفعال کنید")
        user.active = body.active
    if body.password:
        user.password_hash = hash_password(body.password)
    db.commit()
    return _payload(user, db)


@router.delete("/{user_id}")
def deactivate_user(user_id: int, admin: User = Depends(require_roles("admin")),
                    db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="کاربر یافت نشد")
    if user.id == admin.id:
        raise HTTPException(status_code=422, detail="نمی‌توانید حساب خودتان را حذف کنید")
    user.active = False
    db.commit()
    return {"ok": True, "message": "حساب کاربر غیرفعال شد"}
