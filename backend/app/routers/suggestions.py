from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..catalog import add_from_scrape
from ..database import get_db
from ..models import Suggestion
from ..schemas import CoffeeOut, ScrapeResult, SuggestionOut
from ._helpers import get_or_404
from .coffees import photo

router = APIRouter(prefix="/suggestions", tags=["suggestions"])


@router.get("/", response_model=list[SuggestionOut])
def list_suggestions(db: Session = Depends(get_db)):
    return db.query(Suggestion).order_by(Suggestion.id).all()


@router.get("/{suggestion_id}/image")
def get_image(suggestion_id: int, db: Session = Depends(get_db)):
    return photo(get_or_404(db, Suggestion, suggestion_id, "Suggestion not found").coffee["image_url"])


@router.post("/{suggestion_id}/bought", response_model=CoffeeOut)
def bought(suggestion_id: int, db: Session = Depends(get_db)):
    """The coffee is at home now."""
    suggestion = get_or_404(db, Suggestion, suggestion_id, "Suggestion not found")
    coffee = add_from_scrape(db, ScrapeResult.model_validate(suggestion.coffee))
    db.delete(suggestion)
    db.commit()
    return coffee


@router.delete("/{suggestion_id}", status_code=204)
def dismiss(suggestion_id: int, db: Session = Depends(get_db)):
    db.delete(get_or_404(db, Suggestion, suggestion_id, "Suggestion not found"))
    db.commit()
