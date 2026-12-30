from datetime import datetime

from typing import Literal

from pydantic import BaseModel, Field


# --- Descriptor ---

class DescriptorOut(BaseModel):
    id: int
    name: str
    name_uk: str | None = None
    category: str

    model_config = {"from_attributes": True}


# --- Taster ---

class TasterCreate(BaseModel):
    name: str
    avatar: str | None = None


class TasterOut(BaseModel):
    id: int
    name: str
    avatar: str | None = None

    model_config = {"from_attributes": True}


# --- Origin ---

class OriginOut(BaseModel):
    id: int
    name_en: str
    name_uk: str
    flag: str | None = None

    model_config = {"from_attributes": True}


# --- Roastery ---

class RoasteryCreate(BaseModel):
    name: str
    website: str | None = None
    logo_url: str | None = None


class RoasteryUpdate(BaseModel):
    name: str | None = None
    website: str | None = None
    logo_url: str | None = None
    is_active: bool | None = None


class RoasteryOut(BaseModel):
    id: int
    name: str
    website: str | None = None
    logo_url: str | None = None
    is_active: bool

    model_config = {"from_attributes": True}


# --- Grinder ---

class GrinderCreate(BaseModel):
    manufacturer: str
    model: str | None = None
    kind: Literal["auto", "manual"] = "auto"
    avatar: str | None = None
    range_min: float = 0
    range_max: float | None = None
    step: float = 1


class GrinderUpdate(BaseModel):
    manufacturer: str | None = None
    model: str | None = None
    kind: Literal["auto", "manual"] | None = None
    avatar: str | None = None
    range_min: float | None = None
    range_max: float | None = None
    step: float | None = None


class CleaningCreate(BaseModel):
    cleaned_at: datetime | None = None  # now
    shift: float | None = None


class CleaningOut(BaseModel):
    id: int
    cleaned_at: datetime
    shift: float | None = None

    model_config = {"from_attributes": True}


class GrinderOut(BaseModel):
    id: int
    manufacturer: str
    model: str | None = None
    kind: str
    avatar: str | None = None
    range_min: float
    range_max: float | None = None
    step: float
    cleanings: list[CleaningOut] = []

    model_config = {"from_attributes": True}


# --- Brew Setup ---

class BrewSetupCreate(BaseModel):
    method_type: Literal["espresso", "pourover", "aeropress", "frenchpress", "moka", "cezve", "dripbag"]
    manufacturer: str
    model: str | None = None
    basket_grams: int | None = None
    avatar: str | None = None


class BrewSetupUpdate(BaseModel):
    manufacturer: str | None = None
    model: str | None = None
    basket_grams: int | None = None
    avatar: str | None = None


class BrewSetupOut(BaseModel):
    id: int
    method_type: str
    manufacturer: str
    model: str | None = None
    basket_grams: int | None = None
    avatar: str | None = None

    model_config = {"from_attributes": True}


# --- Brew Method Type (hardcoded, not DB) ---

class BrewMethodTypeOut(BaseModel):
    key: str
    icon: str
    has_basket: bool


# --- Grinder Setting ---

class GrinderSettingCreate(BaseModel):
    grinder_id: int
    brew_setup_id: int
    setting: float
    seconds: float | None = Field(default=None, gt=0, le=3600)
    grams: float | None = Field(default=None, gt=0, le=5000)
    notes: str | None = None
    # Given when a deleted one comes back. Otherwise it is now.
    created_at: datetime | None = None


class GrinderSettingOut(BaseModel):
    id: int
    coffee_id: int
    grinder_id: int
    brew_setup_id: int
    setting: float
    seconds: float | None = None
    grams: float | None = None
    notes: str | None = None
    created_at: datetime | None = None
    grinder: GrinderOut
    brew_setup: BrewSetupOut

    model_config = {"from_attributes": True}


# --- Review ---

class ReviewUpsert(BaseModel):
    taster_id: int
    brew_setup_id: int
    rating: int = Field(ge=1, le=10)
    comment: str | None = None
    descriptor_ids: list[int] = []


class ReviewOut(BaseModel):
    id: int
    coffee_id: int
    taster_id: int
    brew_setup_id: int
    taster: TasterOut
    brew_setup: BrewSetupOut
    rating: int
    comment: str | None = None
    updated_at: datetime
    descriptors: list[DescriptorOut] = []

    model_config = {"from_attributes": True}


# --- Coffee ---

class CoffeeCreate(BaseModel):
    name: str
    roastery_id: int
    origin_id: int | None = None
    process: str | None = None
    roast_level: str | None = None
    roastery_url: str | None = None
    image_url: str | None = None
    score: float | None = None
    sweetness: int | None = None
    acidity: int | None = None
    bitterness: int | None = None
    notes: str | None = None
    roaster_comment: dict[str, str] | None = None
    price: int | None = None
    price_wholesale: int | None = None
    in_stock: bool = False
    in_store: bool = True
    roastery_descriptor_ids: list[int] = []
    flavors: list[str] | None = None  # by name, instead of the ids


class CoffeeUpdate(BaseModel):
    name: str | None = None
    roastery_id: int | None = None
    origin_id: int | None = None
    process: str | None = None
    roast_level: str | None = None
    roastery_url: str | None = None
    image_url: str | None = None
    score: float | None = None
    sweetness: int | None = None
    acidity: int | None = None
    bitterness: int | None = None
    notes: str | None = None
    roaster_comment: dict[str, str] | None = None
    price: int | None = None
    price_wholesale: int | None = None
    in_stock: bool | None = None
    in_store: bool | None = None
    roastery_descriptor_ids: list[int] | None = None
    flavors: list[str] | None = None  # by name, instead of the ids


class CoffeeFromUrl(BaseModel):
    url: str


class CoffeeOut(BaseModel):
    id: int
    name: str
    roastery_id: int
    origin_id: int | None = None
    origin_ref: OriginOut | None = None
    roastery_ref: RoasteryOut
    process: str | None = None
    roast_level: str | None = None
    roastery_url: str | None = None
    image_url: str | None = None
    score: float | None = None
    sweetness: int | None = None
    acidity: int | None = None
    bitterness: int | None = None
    notes: str | None = None
    roaster_comment: dict[str, str] | None = None
    price: int | None = None
    price_wholesale: int | None = None
    in_stock: bool
    in_store: bool
    opened_at: datetime | None = None
    created_at: datetime
    updated_at: datetime | None = None
    fetched_at: datetime | None = None
    roastery_descriptors: list[DescriptorOut] = []
    reviews: list[ReviewOut] = []
    grinder_settings: list[GrinderSettingOut] = []

    model_config = {"from_attributes": True}


# --- Scrape ---

class ScrapeResult(BaseModel):
    name: str
    roastery: str
    origin: str | None = None
    process: str | None = None
    roast_level: str | None = None
    roastery_url: str
    image_url: str | None = None
    score: float | None = None
    sweetness: int | None = None
    acidity: int | None = None
    bitterness: int | None = None
    price: int | None = None
    price_wholesale: int | None = None
    weight: int | None = None  # grams
    available: bool = True  # still sold
    flavor_descriptors: dict[str, list[str]] = {}
    name_i18n: dict[str, str] = {}
    roaster_comment: dict[str, str] = {}
