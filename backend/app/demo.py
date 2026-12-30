"""A copy of BeanBrain with an invented household. Run with `python -m app.demo`.

It lives in a directory of its own and is made anew every time, so it can never touch a real diary.
People, roasteries, coffees and the pictures on the bags are made up.
"""

import argparse
import hashlib
import os
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal, NamedTuple

from PIL import Image, ImageDraw
from sqlalchemy.orm import Session


DEMO_DIR = Path(__file__).resolve().parents[2] / "demo-data"
PORT = 42003
# Nothing can answer there. The pictures are drawn beforehand.
IMAGE_HOST = "demo.invalid"
CLEANED = 45  # days ago

type Language = Literal["en", "uk"]
type Text = tuple[str, str]  # English, Ukrainian


class Brew(NamedTuple):
    days_ago: float
    setting: float
    seconds: float
    grams: float = 36
    note: Text | None = None


class Bag(NamedTuple):
    name: str
    roastery: int
    origin: str
    process: str
    flavours: list[str]
    taste: tuple[int, int, int]  # sweetness, acidity, bitterness
    price: int
    picture: tuple[str, str, str, str]  # motif, ground, main colour, accent
    ratings: tuple[int | None, int | None]
    comments: tuple[Text | None, Text | None] = (None, None)
    brews: tuple[Brew, ...] = ()
    at_home: bool = False
    opened: float | None = None  # days ago


PEOPLE: list[Text] = [("Taras", "Тарас"), ("Daryna", "Дарина")]
ROASTERIES: list[Text] = [("Ember & Fox", "Жар і Лис"), ("Seven AM", "Сьома ранку")]

BAGS = [
    Bag(
        "Morning Heron", 0, "Ethiopia", "Washed", ["Jasmine", "Peach", "Honey"], (7, 8, 2), 520,
        ("sun", "#f3c9b5", "#e2573a", "#fff4e6"), (9, 9),
        (("Like peach tea", "Наче персиковий чай"), ("Take it again!", "Беремо ще!")),
        (
            Brew(6, 15.5, 34, note=("Barely drips", "Ледь капає")),
            Brew(5, 16, 30),
            Brew(4, 16.6, 25, note=("That's it", "Оце воно")),
            Brew(1, 16.6, 26),
        ),
        at_home=True, opened=6,
    ),
    Bag(
        "Red Tractor", 1, "Colombia", "Thermal shock", ["Strawberry", "Pineapple", "Caramel"], (8, 7, 3), 610,
        ("field", "#f2b441", "#b8342c", "#3a5a40"), (8, None),
        (("Strawberry jam", "Полуничне варення"), None),
        (Brew(2, 15.6, 17, note=("Sour", "Кисло")), Brew(0.2, 15, 21)),
        at_home=True, opened=2,
    ),
    Bag(
        "Night Ferry", 0, "Brazil", "Natural", ["Hazelnut", "Milk Chocolate", "Caramel"], (7, 3, 5), 390,
        ("moon", "#1f3350", "#f1d9a0", "#6f8fb3"), (7, 9),
        (None, ("Perfect with milk", "Ідеально з молоком")),
        (Brew(12, 13.5, 28), Brew(11, 13.9, 25), Brew(3, 13.9, 24)),
        at_home=True, opened=12,
    ),
    Bag(
        "Two Volcanoes", 1, "Guatemala", "Washed", ["Orange", "Dark Chocolate", "Almond"], (6, 6, 5), 450,
        ("peaks", "#cfe0dc", "#274c4a", "#ee8a3c"), (8, 8),
        brews=(Brew(130, 17.5, 32), Brew(128, 18, 26)), at_home=True,
    ),
    Bag(
        "Kingfisher", 0, "Kenya", "Washed", ["Grapefruit", "Blackberry", "Brown Sugar"], (5, 9, 3), 580,
        ("wave", "#e9e2cf", "#17698a", "#f0803c"), (None, None), at_home=True,
    ),
    Bag(
        "Paper Lantern", 1, "Costa Rica", "Honey", ["Apricot", "Honey", "Vanilla"], (8, 5, 2), 560,
        ("sun", "#7c2f3f", "#f6b756", "#f9e3c4"), (None, None), at_home=True,
    ),
    Bag(
        "Old Lighthouse", 0, "Honduras", "Natural", ["Plum", "Cocoa", "Cinnamon"], (7, 5, 4), 430,
        ("wave", "#273a63", "#e8e4d8", "#e4572e"), (9, 8),
        (("Plum in chocolate", "Слива в шоколаді"), None),
        # The same coffee before and after the cleaning tells how the scale moved.
        (Brew(75, 18.4, 25), Brew(38, 15.6, 25)),
    ),
    Bag(
        "Blue Bicycle", 1, "Rwanda", "Washed", ["Cherry", "Black Pepper", "Tea-like"], (4, 8, 4), 540,
        ("peaks", "#f0d7d9", "#2d4f9e", "#d63d3d"), (5, 4),
        (("Too sour for me", "Закисла для мене"), ("No", "Ні")),
        (Brew(60, 19, 24),),
    ),
    Bag(
        "Grandma's Orchard", 0, "Ethiopia", "Natural", ["Blueberry", "Strawberry", "Rose"], (8, 7, 1), 590,
        ("field", "#dfe8c8", "#5a7d3a", "#d9486e"), (6, 9),
        (("Too much perfume", "Забагато парфумів"), ("My favourite", "Моя улюблена")),
        (Brew(90, 19.6, 27), Brew(88, 19.8, 25)),
    ),
    Bag(
        "Copper Kettle", 1, "Peru", "Washed", ["Walnut", "Toffee", "Apple"], (6, 4, 5), 380,
        ("moon", "#ead6bd", "#b5622e", "#4b2c20"), (8, 7), brews=(Brew(110, 17, 25),),
    ),
    Bag(
        "Sleepy Panda", 0, "China", "Anaerobic", ["Tropical", "Winey", "Cocoa"], (7, 7, 3), 640,
        ("sun", "#22312b", "#f2efe6", "#e8a33d"), (9, 5),
        (("Rum and mango", "Ром і манго"), ("Strange", "Дивна")),
        (Brew(100, 18.9, 26),),
    ),
    Bag(
        "Monday", 1, "Vietnam", "Natural", ["Smoky", "Woody", "Peanut"], (3, 2, 9), 290,
        ("peaks", "#c9c5bd", "#4a4a4a", "#8d3b2f"), (4, 6),
        (("Like a tyre", "Наче шина"), None),
        (Brew(140, 16.2, 23),),
    ),
]


def fill(db: Session, language: Language, now: datetime, image_dir: Path) -> None:
    """Needs a database with descriptors and origins."""
    # Not at the top: models load the settings, and the demo has to choose its directory first.
    from .models import (
        BrewSetup,
        Coffee,
        Descriptor,
        Grinder,
        GrinderCleaning,
        GrinderSetting,
        Origin,
        Review,
        Roastery,
        Taster,
    )

    word = 0 if language == "en" else 1
    now = now.astimezone(timezone.utc).replace(tzinfo=None)
    people = [Taster(name=name[word]) for name in PEOPLE]
    roasteries = [Roastery(name=name[word]) for name in ROASTERIES]
    grinder = Grinder(manufacturer="DF64", range_min=0, range_max=90, step=0.1)
    setup = BrewSetup(method_type="espresso", manufacturer="Rancilio", model="Silvia", basket_grams=18)
    db.add_all([*people, *roasteries, grinder, setup])
    db.flush()
    db.add(GrinderCleaning(grinder_id=grinder.id, cleaned_at=now - timedelta(days=CLEANED)))

    image_dir.mkdir(parents=True, exist_ok=True)
    brews = []
    for number, bag in enumerate(BAGS):
        url = f"https://{IMAGE_HOST}/{number}.png"
        draw_bag(*bag.picture).save(image_dir / f"{hashlib.sha256(url.encode()).hexdigest()[:20]}.webp", quality=88)
        coffee = Coffee(
            name=bag.name,
            roastery_id=roasteries[bag.roastery].id,
            origin_id=db.query(Origin).filter_by(name_en=bag.origin).one().id,
            process=bag.process,
            roast_level="Espresso",
            sweetness=bag.taste[0],
            acidity=bag.taste[1],
            bitterness=bag.taste[2],
            price=bag.price,
            image_url=url,
            in_stock=bag.at_home,
            opened_at=None if bag.opened is None else now - timedelta(days=bag.opened),
            roastery_descriptors=db.query(Descriptor).filter(Descriptor.name.in_(bag.flavours)).all(),
        )
        db.add(coffee)
        db.flush()
        for person, rating, comment in zip(people, bag.ratings, bag.comments, strict=True):
            if rating is not None:
                db.add(
                    Review(
                        coffee_id=coffee.id,
                        taster_id=person.id,
                        brew_setup_id=setup.id,
                        rating=rating,
                        comment=comment and comment[word],
                    )
                )
        brews += [(coffee.id, brew) for brew in bag.brews]
    # In the order of time, as if they had been written down one by one.
    for coffee_id, brew in sorted(brews, key=lambda item: -item[1].days_ago):
        db.add(
            GrinderSetting(
                coffee_id=coffee_id,
                grinder_id=grinder.id,
                brew_setup_id=setup.id,
                setting=brew.setting,
                seconds=brew.seconds,
                grams=brew.grams,
                notes=brew.note and brew.note[word],
                created_at=now - timedelta(days=brew.days_ago),
            )
        )
        db.flush()
    db.commit()


def draw_bag(motif: str, ground: str, main: str, accent: str) -> Image.Image:
    """A bag with a simple picture. Drawn large and made smaller, which smooths the edges."""
    side = 1800
    picture = Image.new("RGB", (side, side), ground)
    draw = ImageDraw.Draw(picture)

    def circle(x: int, y: int, radius: int, colour: str) -> None:
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=colour)

    if motif == "sun":
        circle(900, 1080, 520, main)
        for i in range(5):
            draw.rectangle((0, 1180 + i * 130, side, 1180 + i * 130 + 22 + i * 14), fill=ground)
        circle(1330, 640, 110, accent)
    elif motif == "moon":
        circle(900, 1000, 470, main)
        circle(1110, 880, 400, ground)
        for x, y, radius in ((420, 560, 26), (1420, 520, 34), (1300, 1080, 24), (1180, 760, 18), (360, 1180, 20)):
            circle(x, y, radius, accent)
        for i in range(3):
            draw.rectangle((0, 1560 + i * 90, side, 1590 + i * 90), fill=accent)
    elif motif == "peaks":
        circle(1240, 720, 190, accent)
        draw.polygon([(-100, 1800), (620, 760), (1340, 1800)], fill=main)
        draw.polygon([(700, 1800), (1300, 1050), (1950, 1800)], fill=main)
        draw.polygon([(620, 760), (474, 971), (560, 930), (630, 1010), (700, 930), (766, 971)], fill=ground)
        draw.line([(760, 1800), (1300, 1050)], fill=ground, width=16)
    elif motif == "wave":
        circle(520, 760, 210, accent)
        for row in range(4):
            y = 1130 + row * 190
            for i in range(-1, 5):
                x = i * 440 + (row % 2) * 220
                circle(x + 220, y + 130, 250, main)
                circle(x + 220, y + 130, 200, ground)
                circle(x + 220, y + 130, 150, main)
    elif motif == "field":
        circle(900, 1010, 330, accent)
        draw.rectangle((0, 1080, side, side), fill=main)
        for i in range(-6, 7):
            draw.line([(900 + i * 60, 1080), (900 + i * 420, 1800)], fill=ground, width=20)

    # The seal at the top, the valve and the shade of the folds.
    shade = Image.new("L", (side, side), 0)
    folds = ImageDraw.Draw(shade)
    folds.rectangle((0, 0, side, 250), fill=46)
    for y in range(30, 250, 34):
        folds.line((0, y, side, y), fill=90, width=8)
    folds.rectangle((0, 0, 46, side), fill=40)
    folds.rectangle((side - 46, 0, side, side), fill=40)
    folds.ellipse((855, 330, 945, 420), fill=80)
    picture.paste(Image.new("RGB", (side, side), "black"), mask=shade)
    return picture.resize((900, 900), Image.Resampling.LANCZOS)


def create_demo(language: Language) -> None:
    """Points the app at the demo and makes it anew. Nothing of the app may be loaded before."""
    data_dir = DEMO_DIR / language
    shutil.rmtree(data_dir, ignore_errors=True)
    # Fixed on purpose: the variable may point to a real diary.
    os.environ["BEANBRAIN_DATA_DIR"] = str(data_dir)
    os.environ.pop("BEANBRAIN_OFFSITE_DIR", None)

    from . import config, images
    from .database import SessionLocal
    from .migrate import upgrade_database
    from .seed import seed_database

    if config.DATA_DIR != data_dir:
        raise RuntimeError(f"{config.DATA_DIR} is not a demo")
    images.HOSTS.add(IMAGE_HOST)
    upgrade_database(config.DATABASE_PATH, config.BACKUP_DIR)
    with SessionLocal() as db:
        seed_database(db)
        fill(db, language, datetime.now(timezone.utc), config.IMAGE_DIR)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run BeanBrain with invented coffee")
    parser.add_argument("--language", choices=("en", "uk"), default="en")
    parser.add_argument("--port", type=int, default=PORT)
    options = parser.parse_args()
    create_demo(options.language)

    import uvicorn

    from .main import app

    print(f"Open http://127.0.0.1:{options.port}")
    uvicorn.run(app, host="127.0.0.1", port=options.port, log_level="warning")


if __name__ == "__main__":
    main()
