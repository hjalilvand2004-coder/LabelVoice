"""بانک دارو — مشاهده برای همه نقش‌ها، ویرایش فقط ادمین."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Drug, User
from ..security import get_current_user, require_roles

router = APIRouter(prefix="/api/drugs", tags=["drugs"])


class DrugIn(BaseModel):
    name_fa: str
    name_en: str
    form: str = "قرص"
    strengths: str = ""
    category: str = ""
    effects: str = ""
    usage: str = ""
    food: str = ""
    side_effects: str = ""
    warnings: str = ""
    interactions: str = ""
    default_frequency: int = 1


def _payload(d: Drug) -> dict:
    return {
        "id": d.id, "name_fa": d.name_fa, "name_en": d.name_en, "form": d.form,
        "strengths": d.strengths, "category": d.category, "effects": d.effects,
        "usage": d.usage, "food": d.food, "side_effects": d.side_effects,
        "warnings": d.warnings, "interactions": d.interactions,
        "default_frequency": d.default_frequency, "active": d.active,
    }


@router.get("")
def list_drugs(query: str = "", user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    q = db.query(Drug).filter(Drug.active == True)  # noqa: E712
    if query.strip():
        like = f"%{query.strip()}%"
        q = q.filter(Drug.name_fa.like(like) | Drug.name_en.ilike(like) |
                     Drug.category.like(like))
    drugs = q.order_by(Drug.name_fa).all()
    return [_payload(d) for d in drugs]


@router.get("/{drug_id}")
def get_drug(drug_id: int, user: User = Depends(get_current_user),
             db: Session = Depends(get_db)):
    d = db.get(Drug, drug_id)
    if not d or not d.active:
        raise HTTPException(status_code=404, detail="دارو یافت نشد")
    return _payload(d)


@router.post("")
def create_drug(body: DrugIn, admin: User = Depends(require_roles("admin")),
                db: Session = Depends(get_db)):
    drug = Drug(**body.model_dump())
    db.add(drug)
    db.commit()
    return _payload(drug)


@router.put("/{drug_id}")
def update_drug(drug_id: int, body: DrugIn,
                admin: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    d = db.get(Drug, drug_id)
    if not d:
        raise HTTPException(status_code=404, detail="دارو یافت نشد")
    for k, v in body.model_dump().items():
        setattr(d, k, v)
    db.commit()
    return _payload(d)


@router.delete("/{drug_id}")
def retire_drug(drug_id: int, admin: User = Depends(require_roles("admin")),
                db: Session = Depends(get_db)):
    d = db.get(Drug, drug_id)
    if not d:
        raise HTTPException(status_code=404, detail="دارو یافت نشد")
    d.active = False
    db.commit()
    return {"ok": True, "message": "دارو از بانک کنار گذاشته شد"}
