"""تولید برنامه مصرف (دوزها) و محاسبه روند درمان."""
from datetime import date, timedelta

from sqlalchemy.orm import Session

from ..models import DoseEvent, Prescription, PrescriptionItem

TIME_SLOTS = {
    1: ["08:30"],
    2: ["08:30", "20:30"],
    3: ["08:00", "14:00", "20:30"],
    4: ["07:00", "12:00", "17:00", "22:00"],
    5: ["07:00", "11:00", "15:00", "19:00", "23:00"],
    6: ["06:00", "10:00", "14:00", "18:00", "22:00", "02:00"],
}


def slots_for(frequency: int) -> list[str]:
    freq = min(6, max(1, int(frequency or 1)))
    return TIME_SLOTS[freq]


def generate_schedule(db: Session, rx: Prescription) -> int:
    """برای هر قلم نسخه، به تعداد روز درمان × دفعات روزانه، دوز برنامه‌ریزی می‌کند."""
    start = date.today()
    created = 0
    for item in rx.items:
        if not item.start_date:
            item.start_date = start.isoformat()
        base = date.fromisoformat(item.start_date)
        for d in range(max(1, item.duration_days)):
            day = (base + timedelta(days=d)).isoformat()
            for t in slots_for(item.frequency):
                db.add(DoseEvent(
                    item_id=item.id,
                    patient_id=rx.patient_id,
                    scheduled_date=day,
                    scheduled_time=t,
                ))
                created += 1
    db.commit()
    return created


def mark_missed(db: Session, patient_id: int | None = None) -> int:
    """دوزهای گذشته‌ای که ثبت نشده‌اند → فراموش‌شده (به‌روزرسانی تنبل هنگام هر خواندن)."""
    today = date.today().isoformat()
    q = db.query(DoseEvent).filter(DoseEvent.status == "pending",
                                   DoseEvent.scheduled_date < today)
    if patient_id:
        q = q.filter(DoseEvent.patient_id == patient_id)
    count = q.update({DoseEvent.status: "missed"}, synchronize_session=False)
    if count:
        db.commit()
    return count


def adherence(db: Session, patient_id: int) -> dict:
    """خلاصه روند درمان: کل دوزها، مصرف‌شده، فراموش‌شده، امروز."""
    today = date.today().isoformat()
    rows = db.query(DoseEvent).filter(DoseEvent.patient_id == patient_id).all()
    total = len(rows)
    taken = sum(1 for r in rows if r.status == "taken")
    skipped = sum(1 for r in rows if r.status == "skipped")
    missed = sum(1 for r in rows if r.status == "missed")
    pending_today = sum(1 for r in rows
                        if r.scheduled_date == today and r.status == "pending")
    past = sum(1 for r in rows if r.scheduled_date <= today and r.status in ("taken", "missed"))
    ratio = round(taken / past * 100) if past else None
    return {
        "total": total,
        "taken": taken,
        "missed": missed,
        "skipped": skipped,
        "pending_today": pending_today,
        "adherence_percent": ratio,
    }


def next_dose(db: Session, patient_id: int) -> DoseEvent | None:
    """نزدیک‌ترین دوز در انتظار از امروز به بعد."""
    today = date.today().isoformat()
    return (db.query(DoseEvent)
              .filter(DoseEvent.patient_id == patient_id,
                      DoseEvent.status == "pending",
                      DoseEvent.scheduled_date >= today)
              .order_by(DoseEvent.scheduled_date, DoseEvent.scheduled_time)
              .first())
