"""
Configuration settings for Google Maps Scraper (v4 — Deep Scroll x8 & Niche-Focused).
Adapted for: Water Softening Equipment Supplier (Системы очистки, умягчения воды и обратного осмоса на весь дом, сервис и доставка соли).
"""

import os
from pathlib import Path
from typing import List
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
PHOTOS_DIR = DATA_DIR / "photos"
DB_PATH = DATA_DIR / "water_softening.db"
EXCEL_PATH = DATA_DIR / "water_softening.xlsx"
JSON_PATH = DATA_DIR / "water_softening.json"

DATABASE_URL = (
    os.getenv("DATABASE_URL")
    or os.getenv("POSTGRES_URL")
    or os.getenv("POSTGRESQL_URL")
    or ""
).strip()
IS_RAILWAY = bool(os.getenv("RAILWAY_ENVIRONMENT") or os.getenv("RAILWAY_PROJECT_ID"))

# Ensure directories exist
DATA_DIR.mkdir(parents=True, exist_ok=True)
PHOTOS_DIR.mkdir(parents=True, exist_ok=True)


class NicheConfig(BaseModel):
    niche_name: str = "Water Softening Equipment Supplier (Whole-House Filtration, Water Softeners, RO, Service & Salt Delivery)"

    # High-yield core search templates (3 templates = ~88-90% recall in 1/3 the time)
    core_templates: List[str] = [
        "water softening equipment supplier {city} {state}",
        "whole house water filtration {city} {state}",
        "water softener installation {city} {state}",
    ]

    # Additional templates used only when --extended is passed
    extended_templates: List[str] = [
        "reverse osmosis water system {city} {state}",
        "water treatment conditioning salt delivery {city} {state}",
    ]

    # High-density states for hard water, private wells, whole-house softeners & filtration
    priority_states: List[str] = [
        "TX", "FL", "AZ", "CA", "IN", "OH", "WI", "MN", "MI", "IL",
        "IA", "PA", "NY", "NJ", "VA", "NC", "GA", "CO", "UT", "NV",
        "NM", "KS", "NE", "SD", "MO", "TN"
    ]

    # Protected keywords: if company name contains ANY of these, never auto-exclude by category/name stop-list
    # and automatically satisfy niche relevance.
    niche_keep_keywords: List[str] = [
        "water softener", "water softeners", "water softening",
        "water filtration", "water filter", "water filters",
        "water purification", "water purifier", "water treatment",
        "water conditioning", "water conditioner", "water quality",
        "water systems", "water system", "water solutions",
        "water specialists", "water pros", "water experts", "water doctor",
        "water tech", "watertech", "water works", "waterworks",
        "pure water", "clean water", "soft water", "clear water", "clearwater",
        "reverse osmosis", "ro system", "ro systems",
        "whole house water", "whole home water",
        "iron filtration", "iron filter", "salt delivery", "water salt",
        "alkaline water", "uv water", "well water treatment", "well water filtration",
        "aqua", "h2o"
    ]

    # Non-target business name keywords (applied ONLY if none of niche_keep_keywords match name)
    exclude_name_keywords: List[str] = [
        # Bottled water / office water coolers / ice & water vending kiosks
        "bottled water", "spring water", "water & ice", "water and ice", "ice & water",
        "watermill", "sparkletts", "readyrefresh", "primo water", "crystal springs",
        "arrowhead", "deer park", "poland spring", "absopure", "water vending",
        "refill station", "coffee service", "office coffee", "vending",
        # Restoration / residential water-fire-mold franchises
        "servpro", "puroclean", "belfor", "servicemaster", "rainbow restoration",
        "paul davis", "water damage", "fire damage", "mold remediation", "flood restoration",
        "carpet cleaning", "duct cleaning", "air duct", "dryer vent",
        # Drain / sewer / septic / portable toilets
        "roto-rooter", "rotorooter", "mr. rooter", "drain cleaning", "sewer",
        "septic", "portable toilet", "porta potty",
        # Swimming pools / spas / hot tubs
        "swimming pool", "pool service", "pool supply", "pool cleaning", "pool care",
        "hot tub", "spa & pool", "pool & spa",
        # Waste / trash / junk / recycling
        "waste management", "republic services", "waste connections", "trash removal",
        "garbage", "junk removal", "1-800-got-junk", "dumpster rental", "roll-off",
        "recycling center", "scrap metal",
        # Real estate / title / legal / mortgage / appraisal
        "realty", "realtor", "real estate", "keller williams", "coldwell banker",
        "re/max", "remax", "century 21", "sotheby", "compass real", "berkshire hathaway",
        "title company", "title agency", "escrow", "mortgage", "appraisal", "appraiser",
        "attorney", "law office", "law firm", "legal services", "notary",
        # Government / municipal water utilities / nonprofit
        "city of ", "town of ", "county of ", "municipality", "courthouse",
        "water department", "water utility", "municipal water", "water district",
        "water authority", "public utilities", "sewer district", "state park", "national park",
        # Retail & supply stores
        "equipment rental", "tool rental", "sunbelt rentals", "united rentals", "herc rentals",
        "home depot", "lowe's", "lowes", "menards", "ace hardware", "tractor supply",
        "building supply", "plumbing supply", "electrical supply", "pipe supply", "ferguson",
        "walmart", "costco", "sam's club", "target", "grocery", "supermarket",
        "mulch supply", "nursery", "garden center",
        # Unrelated trades & businesses
        "lawn sprinkler", "sprinkler system", "sprinkler repair", "irrigation",
        "towing", "wrecker", "tow service", "auto transport", "roadside",
        "tree service", "tree care", "tree trimming", "arborist",
        "lawn care", "lawn mowing", "mowing", "turf care", "fertiliz", "weed control",
        "landscaping", "landscape design",
        "residential moving", "household moving", "moving and storage", "van lines", "movers",
        "house cleaning", "maid", "janitorial", "auto repair", "mechanic", "body shop", "locksmith",
        "spray foam", "attic insulation", "insulation",
        "roofing", "gutters", "hvac", "heating and air",
        "drywall", "wallpaper", "painting", "remodeling", "remodels", "handyman",
        "kitchen", "bathroom", "cabinet", "flooring", "tile",
        "pest control", "exterminator", "termite", "wildlife control", "wildlife removal",
        "solar", "window", "siding", "garage door", "fencing", "fence",
        "electrician", "electrical", "home inspection", "home inspector",
        "appliance repair", "aquarium", "fish store", "pet store", "car wash"
    ]

    # Google Maps primary categories visible on feed cards to skip early
    # (applied ONLY if none of niche_keep_keywords match the company name)
    # Note: Water softening equipment supplier, Water purification company, Water filter supplier,
    # Water treatment supplier, Water testing service are kept and verified via passes_niche_relevance.
    exclude_gmaps_categories: List[str] = [
        "water utility company", "bottled water supplier", "drinking water fountain",
        "ice supplier", "vending machine supplier", "coffee vending machine",
        "lawn sprinkler system contractor", "well drilling contractor",
        "oil & natural gas company", "oilfield equipment supplier",
        "real estate agency", "real estate agent", "real estate consultant", "real estate appraiser",
        "commercial real estate agency", "property management company",
        "title company", "escrow service", "mortgage broker", "mortgage lender",
        "home inspector", "building inspector",
        "insurance agency", "insurance broker",
        "law firm", "lawyer", "attorney", "notary public",
        "government office", "county government office", "city government office",
        "local government office", "state government office", "federal government office",
        "courthouse", "non-profit organization", "association / organization",
        "waste management service", "garbage collection service", "dumpster rental service",
        "junk removal service", "recycling center", "scrap metal dealer", "septic system service",
        "water damage restoration service", "fire damage restoration service",
        "equipment rental agency", "construction equipment supplier", "tool rental service",
        "building materials store", "hardware store", "home improvement store",
        "plumbing supply store", "electrical supply store", "garden center", "plant nursery",
        "grocery store", "supermarket", "department store", "warehouse club",
        "lawn care service", "tree service", "landscaper", "landscape designer",
        "insulation contractor", "roofing contractor", "gutter cleaning service", "gutter service",
        "fence contractor", "deck builder", "swimming pool contractor", "pool cleaning service",
        "swimming pool supply store", "hot tub store", "aquarium shop", "pet store",
        "hvac contractor", "air conditioning contractor", "heating contractor",
        "remodeler", "home builder", "handyman", "drywall contractor", "painter",
        "flooring contractor", "carpet cleaning service", "janitorial service", "house cleaning service",
        "pest control service", "animal control service",
        "siding contractor", "window installation service", "garage door supplier",
        "solar energy contractor", "towing service", "moving company", "auto repair shop",
        "car wash", "appliance repair service",
        "plumber", "electrician"
    ]

    # Core niche verification on reviews (prevents pure plumbers, bottled water kiosks, or unrelated trades)
    require_niche_relevance: bool = True
    core_review_keywords: List[str] = [
        "water softener", "softener", "soft water", "hard water",
        "water filtration", "whole house filter", "whole-house filter", "whole home filter",
        "whole house system", "whole home system", "water filter", "filtration system",
        "water purification", "water treatment", "water conditioner", "water conditioning",
        "reverse osmosis", "ro system", "ro unit", "under sink ro", "drinking water system",
        "iron filter", "iron removal", "sulfur", "rotten egg", "chlorine", "chloramine",
        "carbon filter", "carbon tank", "uv light", "uv sterilizer", "ultraviolet",
        "brine tank", "resin", "control valve", "clack", "fleck", "pentair", "kinetico", "culligan",
        "salt delivery", "water salt", "potassium", "bags of salt", "delivered salt",
        "water test", "water quality", "tds", "grains of hardness", "scale buildup",
        "calcium", "sediment filter", "spin down", "well water", "alkaline",
        "dechlorinator", "descaler", "water system", "water tastes", "clean water"
    ]
    min_core_review_hits_if_not_in_name: int = 2


class FilterConfig(BaseModel):
    # Requirement: Reviews >= 15 and <= 250
    min_reviews: int = 15
    max_reviews: int = 250

    # Rating 4.5 - 5.0
    min_rating: float = 4.5
    max_rating: float = 5.0

    # Latest review within 6 months
    max_review_age_months: int = 6

    # Average ticket >= $1500 (Whole-house water softener + carbon/iron filtration + RO systems: $1,800-$6,500+)
    min_avg_ticket_usd: float = 1500.0

    # Team contractor, not solo master
    require_team: bool = True

    # Website deficiency filter (Вариант А: no site, broken site, Facebook page, or aggregator)
    require_website_deficiency: bool = True


class ScraperConfig(BaseModel):
    # Headless browser settings
    headless: bool = True
    browser_timeout_ms: int = 30000
    action_delay_min_sec: float = 0.6
    action_delay_max_sec: float = 1.5

    # Concurrency & browser health
    default_concurrency: int = 6
    website_check_concurrency: int = 10
    recycle_browser_every_queries: int = 400

    # Feed scrolling (v4: 8 scrolls loads ~75-100+ listings to reach deeper local contractors without SEO/websites)
    feed_scroll_steps: int = 8
    feed_scroll_delay_sec: float = 0.6

    # Download settings
    download_photos: bool = False
    max_photos_per_company: int = 20
    photo_concurrency: int = 5

    # Target limits
    max_results_per_query: int = 120
    max_scroll_attempts: int = 25

    # macOS sleep prevention
    prevent_sleep: bool = True

    # Gemini / LLM optional settings for deep analysis
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")


niche = NicheConfig()
filters = FilterConfig()
scraper_settings = ScraperConfig()
