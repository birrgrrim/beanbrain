from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Grinder, GrinderCleaning, GrinderSetting
from ..schemas import CleaningCreate, CleaningOut, GrinderCreate, GrinderOut, GrinderUpdate
from ._helpers import get_or_404, refuse_if_used

router = APIRouter(prefix="/grinders", tags=["grinders"])


@router.get("/", response_model=list[GrinderOut])
def list_grinders(db: Session = Depends(get_db)):
    return db.query(Grinder).all()


@router.post("/", response_model=GrinderOut, status_code=201)
def create_grinder(data: GrinderCreate, db: Session = Depends(get_db)):
    grinder = Grinder(**data.model_dump())
    db.add(grinder)
    db.commit()
    db.refresh(grinder)
    return grinder


@router.put("/{grinder_id}", response_model=GrinderOut)
def update_grinder(grinder_id: int, data: GrinderUpdate, db: Session = Depends(get_db)):
    grinder = get_or_404(db, Grinder, grinder_id, "Grinder not found")
    update = data.model_dump(exclude_unset=True)
    for k, v in update.items():
        setattr(grinder, k, v)
    db.commit()
    db.refresh(grinder)
    return grinder


@router.get("/{grinder_id}/dependents")
def grinder_dependents(grinder_id: int, db: Session = Depends(get_db)):
    get_or_404(db, Grinder, grinder_id, "Grinder not found")
    settings = db.query(GrinderSetting).filter(GrinderSetting.grinder_id == grinder_id).count()
    return {"grinder_settings": settings}


@router.delete("/{grinder_id}", status_code=204)
def delete_grinder(grinder_id: int, db: Session = Depends(get_db)):
    grinder = get_or_404(db, Grinder, grinder_id, "Grinder not found")
    refuse_if_used(**grinder_dependents(grinder_id, db))
    db.delete(grinder)
    db.commit()


@router.post("/{grinder_id}/cleanings", response_model=CleaningOut, status_code=201)
def add_cleaning(grinder_id: int, data: CleaningCreate, db: Session = Depends(get_db)):
    get_or_404(db, Grinder, grinder_id, "Grinder not found")
    now = datetime.now(timezone.utc)
    moment = data.cleaned_at or now
    # The database keeps UTC without a zone.
    moment = moment.astimezone(timezone.utc) if moment.tzinfo else moment.replace(tzinfo=timezone.utc)
    if moment > now:
        raise HTTPException(status_code=422, detail="This day has not come yet")
    cleaning = GrinderCleaning(grinder_id=grinder_id, cleaned_at=moment.replace(tzinfo=None), shift=data.shift)
    db.add(cleaning)
    db.commit()
    db.refresh(cleaning)
    return cleaning


@router.delete("/{grinder_id}/cleanings/{cleaning_id}", status_code=204)
def delete_cleaning(grinder_id: int, cleaning_id: int, db: Session = Depends(get_db)):
    cleaning = get_or_404(db, GrinderCleaning, cleaning_id, "Cleaning not found")
    if cleaning.grinder_id != grinder_id:
        raise HTTPException(status_code=404, detail="Cleaning not found")
    db.delete(cleaning)
    db.commit()
