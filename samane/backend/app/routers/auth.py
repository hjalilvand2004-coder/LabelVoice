"""ورود و اطلاعات نشست."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..config import ROLE_FA
from ..db import get_db
from ..models import Patient, User
from ..security import get_current_user, make_token, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginIn(BaseModel):
    username: str
    password: str


def user_payload(user: User, db: Session) -> dict:
    patient_id = None
    if user.role == "patient":
        p = db.query(Patient).filter(Patient.user_id == user.id).first()
        patient_id = p.id if p else None
    return {
        "id": user.id,
        "username": user.username,
        "full_name": user.full_name,
        "role": user.role,
        "role_fa": ROLE_FA.get(user.role, user.role),
        "phone": user.phone,
        "patient_id": patient_id,
    }


@router.post("/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == body.username.strip()).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="نام کاربری یا گذرواژه نادرست است")
    if not user.active:
        raise HTTPException(status_code=403, detail="حساب شما غیرفعال است؛ با ادمین تماس بگیرید")
    return {"token": make_token(user), "user": user_payload(user, db)}


@router.get("/me")
def me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return user_payload(user, db)
