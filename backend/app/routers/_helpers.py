from fastapi import HTTPException
from sqlalchemy.orm import Session


def refuse_if_used(**counts: int) -> None:
    """Deleting a grinder must not take the settings of every coffee with it."""
    used = [f"{count} {what.replace('_', ' ')}" for what, count in counts.items() if count]
    if used:
        raise HTTPException(status_code=409, detail=f"In use: {', '.join(used)}")


def get_or_404(db: Session, model, id: int, detail: str = "Not found"):
    obj = db.query(model).filter(model.id == id).first()
    if not obj:
        raise HTTPException(status_code=404, detail=detail)
    return obj

