from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse, RedirectResponse
from sqlalchemy.orm import Session, joinedload, selectinload

from ..catalog import add_from_scrape, apply_scrape, find_descriptors
from ..database import get_db
from ..images import local_image
from ..models import Coffee, Descriptor, GrinderSetting, Review
from ..schemas import CoffeeCreate, CoffeeFromUrl, CoffeeOut, CoffeeUpdate
from ..scrapers.registry import scrape_url
from ._helpers import get_or_404

router = APIRouter(prefix="/coffees", tags=["coffees"])


def with_details(db: Session):
    return db.query(Coffee).options(
        joinedload(Coffee.origin_ref),
        joinedload(Coffee.roastery_ref),
        selectinload(Coffee.roastery_descriptors),
        selectinload(Coffee.reviews).selectinload(Review.descriptors),
        selectinload(Coffee.reviews).joinedload(Review.taster),
        selectinload(Coffee.reviews).joinedload(Review.brew_setup),
        selectinload(Coffee.grinder_settings).joinedload(GrinderSetting.grinder),
        selectinload(Coffee.grinder_settings).joinedload(GrinderSetting.brew_setup),
    )


@router.get("/", response_model=list[CoffeeOut])
def list_coffees(
    search: str | None = Query(None, description="Search by name"),
    descriptor_id: int | None = Query(None, description="Filter by roastery descriptor"),
    db: Session = Depends(get_db),
):
    query = with_details(db)
    if search:
        query = query.filter(Coffee.name.ilike(f"%{search}%"))
    if descriptor_id:
        query = query.filter(Coffee.roastery_descriptors.any(Descriptor.id == descriptor_id))
    return query.order_by(Coffee.in_stock.desc(), Coffee.created_at.desc()).all()


@router.get("/{coffee_id}", response_model=CoffeeOut)
def get_coffee(coffee_id: int, db: Session = Depends(get_db)):
    coffee = with_details(db).filter(Coffee.id == coffee_id).first()
    if not coffee:
        raise HTTPException(status_code=404, detail="Coffee not found")
    return coffee


@router.get("/{coffee_id}/image", response_class=FileResponse)
def get_image(coffee_id: int, db: Session = Depends(get_db)):
    """The photo of the bag, from a local copy if possible."""
    return photo(get_or_404(db, Coffee, coffee_id, "Coffee not found").image_url)


def photo(url: str | None):
    if not url:
        raise HTTPException(status_code=404, detail="Coffee has no photo")
    path = local_image(url)
    if path is None:
        return RedirectResponse(url)
    return FileResponse(path, headers={"Cache-Control": "max-age=86400"})


@router.post("/from-url", response_model=CoffeeOut)
async def create_from_url(data: CoffeeFromUrl, db: Session = Depends(get_db)):
    """Read a coffee from the roastery's page and put it at home."""
    try:
        result = await scrape_url(data.url)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to scrape: {e}")
    if not result.name:
        raise HTTPException(status_code=502, detail="The page has no coffee")
    coffee = add_from_scrape(db, result)
    db.commit()
    return coffee


@router.post("/{coffee_id}/open", response_model=CoffeeOut)
def open_bag(coffee_id: int, db: Session = Depends(get_db)):
    """Make this the bag in use."""
    coffee = get_or_404(db, Coffee, coffee_id, "Coffee not found")
    db.query(Coffee).filter(Coffee.id != coffee_id).update({Coffee.opened_at: None})
    coffee.in_stock = True
    coffee.opened_at = datetime.now(timezone.utc)
    db.commit()
    return coffee


@router.post("/{coffee_id}/finish", response_model=CoffeeOut)
def finish_bag(coffee_id: int, db: Session = Depends(get_db)):
    coffee = get_or_404(db, Coffee, coffee_id, "Coffee not found")
    coffee.in_stock = False
    coffee.opened_at = None
    db.commit()
    return coffee


@router.post("/", response_model=CoffeeOut, status_code=201)
def create_coffee(data: CoffeeCreate, db: Session = Depends(get_db)):
    coffee = Coffee(
        name=data.name,
        roastery_id=data.roastery_id,
        origin_id=data.origin_id,
        process=data.process,
        roast_level=data.roast_level,
        roastery_url=data.roastery_url,
        image_url=data.image_url,
        score=data.score,
        sweetness=data.sweetness,
        acidity=data.acidity,
        bitterness=data.bitterness,
        notes=data.notes,
        roaster_comment=data.roaster_comment,
        price=data.price,
        price_wholesale=data.price_wholesale,
        in_stock=data.in_stock,
        in_store=data.in_store,
        fetched_at=datetime.now(timezone.utc) if data.roastery_url else None,
    )

    if data.roastery_descriptor_ids:
        descriptors = db.query(Descriptor).filter(
            Descriptor.id.in_(data.roastery_descriptor_ids)
        ).all()
        coffee.roastery_descriptors = descriptors
    if data.flavors is not None:
        coffee.roastery_descriptors = find_descriptors(db, data.flavors)

    db.add(coffee)
    db.commit()
    db.refresh(coffee)
    return coffee


@router.put("/{coffee_id}", response_model=CoffeeOut)
def update_coffee(coffee_id: int, data: CoffeeUpdate, db: Session = Depends(get_db)):
    coffee = db.query(Coffee).filter(Coffee.id == coffee_id).first()
    if not coffee:
        raise HTTPException(status_code=404, detail="Coffee not found")

    update_data = data.model_dump(exclude_unset=True)
    descriptor_ids = update_data.pop("roastery_descriptor_ids", None)
    flavors = update_data.pop("flavors", None)

    for key, value in update_data.items():
        setattr(coffee, key, value)
    coffee.updated_at = datetime.now(timezone.utc)

    if descriptor_ids is not None:
        descriptors = db.query(Descriptor).filter(
            Descriptor.id.in_(descriptor_ids)
        ).all()
        coffee.roastery_descriptors = descriptors
    if flavors is not None:
        coffee.roastery_descriptors = find_descriptors(db, flavors)
    if not coffee.in_stock:
        coffee.opened_at = None

    db.commit()
    db.refresh(coffee)
    return coffee


@router.post("/{coffee_id}/refresh", response_model=CoffeeOut)
async def refresh_coffee(coffee_id: int, db: Session = Depends(get_db)):
    """Re-scrape a coffee from its roastery URL and update all scraped fields."""
    coffee = get_or_404(db, Coffee, coffee_id, "Coffee not found")
    if not coffee.roastery_url:
        raise HTTPException(status_code=400, detail="Coffee has no roastery URL to refresh from")

    try:
        result = await scrape_url(coffee.roastery_url)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to scrape: {e}")

    apply_scrape(db, coffee, result)
    db.commit()
    db.refresh(coffee)
    return coffee


@router.delete("/{coffee_id}", status_code=204)
def delete_coffee(coffee_id: int, db: Session = Depends(get_db)):
    coffee = db.query(Coffee).filter(Coffee.id == coffee_id).first()
    if not coffee:
        raise HTTPException(status_code=404, detail="Coffee not found")
    db.delete(coffee)
    db.commit()
