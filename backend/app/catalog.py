"""Turns what a roastery's site says into coffees, roasteries, origins and flavours."""

from datetime import datetime, timezone

from sqlalchemy import and_, func, or_
from sqlalchemy.orm import Session

from .models import Coffee, Descriptor, Origin, Roastery
from .schemas import ScrapeResult

# Sites mix Cyrillic letters into English words, and "Сranberry" is not "Cranberry".
LOOKALIKES = str.maketrans("АВЕКМНОРСТХаеорсухі", "ABEKMHOPCTXaeopcyxi")


def clean_english(name: str) -> str:
    name = " ".join(name.split())
    return name.translate(LOOKALIKES) if any("a" <= c <= "z" for c in name.lower()) else name


def find_descriptors(db: Session, names: list[str], names_uk: list[str] | None = None) -> list[Descriptor]:
    """The flavours with these names. Unknown ones are created."""
    known = db.query(Descriptor).all()
    by_name = {d.name.lower(): d for d in known}
    # SQLite cannot lower-case Cyrillic, so compare here.
    by_name_uk = {d.name_uk.lower(): d for d in known if d.name_uk}
    translations = names_uk if names_uk and len(names_uk) == len(names) else [None] * len(names)

    found: list[Descriptor] = []
    for raw, raw_uk in zip(names, translations):
        name, name_uk = clean_english(raw), " ".join((raw_uk or "").split()) or None
        if not name:
            continue
        # The Ukrainian name first: it is the original, and the translations have mistakes.
        descriptor = (
            by_name_uk.get((name_uk or name).lower())
            or by_name.get(name.lower())
            or by_name.get(name.lower().removesuffix("s"))
        )
        if descriptor is None:
            descriptor = Descriptor(name=name.capitalize(), name_uk=name_uk, category="Other")
            db.add(descriptor)
            by_name[name.lower()] = descriptor
            if name_uk:
                by_name_uk[name_uk.lower()] = descriptor
        if descriptor not in found:
            found.append(descriptor)
    return found


def find_origin(db: Session, name: str | None) -> Origin | None:
    if not name:
        return None
    wanted = name.strip().lower()
    return next((o for o in db.query(Origin) if wanted in (o.name_en.lower(), o.name_uk.lower())), None)


def find_roastery(db: Session, name: str) -> Roastery:
    """The roastery with this name, created if there is none. "Mad Heads Coffee" is "MadHeads"."""

    def key(value: str) -> str:
        letters = "".join(c for c in value.lower() if c.isalnum())
        return letters.removesuffix("roasters").removesuffix("coffee") or letters

    roastery = next((r for r in db.query(Roastery) if key(r.name) == key(name)), None)
    if roastery is None:
        roastery = Roastery(name=name)
        db.add(roastery)
        db.flush()
    roastery.is_active = True
    return roastery


def apply_scrape(db: Session, coffee: Coffee, result: ScrapeResult) -> None:
    coffee.name = result.name or coffee.name
    coffee.process = result.process
    coffee.roast_level = result.roast_level
    coffee.image_url = result.image_url
    coffee.score = result.score
    coffee.sweetness = result.sweetness
    coffee.acidity = result.acidity
    coffee.bitterness = result.bitterness
    coffee.roaster_comment = result.roaster_comment or coffee.roaster_comment
    coffee.price = result.price
    coffee.price_wholesale = result.price_wholesale
    coffee.in_store = result.available
    coffee.fetched_at = datetime.now(timezone.utc)
    if coffee.origin_id is None:
        coffee.origin_ref = find_origin(db, result.origin)
    names = result.flavor_descriptors.get("en", [])
    if names:
        coffee.roastery_descriptors = find_descriptors(db, names, result.flavor_descriptors.get("uk"))


def find_coffee(db: Session, result: ScrapeResult) -> Coffee | None:
    """The coffee we already have. A shop has many links to one: for each weight and grind.

    The photo is the same for all of them. Another roast is another coffee, it needs its own grind.
    """
    same = func.lower(Coffee.roastery_url) == result.roastery_url.lower()
    if result.image_url:
        same = or_(
            same, and_(Coffee.image_url == result.image_url, Coffee.roast_level == result.roast_level)
        )
    return db.query(Coffee).filter(same).order_by(Coffee.id).first()


def add_from_scrape(db: Session, result: ScrapeResult) -> Coffee:
    """The coffee on this page. Buying it again does not make a second one."""
    coffee = find_coffee(db, result)
    if coffee is None:
        coffee = Coffee(
            name=result.name,
            roastery_id=find_roastery(db, result.roastery).id,
            roastery_url=result.roastery_url,
        )
        db.add(coffee)
        apply_scrape(db, coffee, result)
    coffee.in_stock = True
    return coffee
