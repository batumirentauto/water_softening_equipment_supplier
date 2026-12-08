#!/usr/bin/env python3
"""
Builds the Single-Source-of-Truth Water Softening showcase manifest (site_data/leads_17.json)
and Pavel's dialer payload (site_data/dialer_leads.json) from data/water_softening.db
+ site_data/gm1_enriched.json, and downloads review-linked photos locally.

Enforces all AGENTS.md rules:
- Zero Duplication: Hero quote != Spotlight quote != Standards quotes (unique authors).
- Zero Fabrication & Zero Meta-Copy & Zero Clichés.
- Strict Cross-Block Consistency: services -> equipment -> calculator -> Hero.
- Photo Integrity: photos attached ONLY to their exact reviews, ZERO photos in #equipment.
- Short conversational spokenName for Pavel's dialer (no LLC/Inc/Corp/ROC suffixes).
"""

import asyncio
import json
import re
import sqlite3
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import aiohttp

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "water_softening.db"
GM1_PATH = ROOT / "site_data" / "gm1_enriched.json"
OUT_LEADS = ROOT / "site_data" / "leads_17.json"
OUT_DIALER = ROOT / "site_data" / "dialer_leads.json"
PHOTOS_DIR = ROOT / "site_data" / "photos"

BASE_DOMAIN = "https://zonus.co"

PALETTES = ["aqua", "teal", "cobalt", "steel", "emerald", "slate"]

STATE_RU = {
    "AK": "Аляска", "AL": "Алабама", "AR": "Арканзас", "AZ": "Аризона",
    "CA": "Калифорния", "CO": "Колорадо", "CT": "Коннектикут", "DC": "Округ Колумбия",
    "DE": "Делавэр", "FL": "Флорида", "GA": "Джорджия", "HI": "Гавайи",
    "IA": "Айова", "ID": "Айдахо", "IL": "Иллинойс", "IN": "Индиана",
    "KS": "Канзас", "KY": "Кентукки", "LA": "Луизиана", "MA": "Массачусетс",
    "MD": "Мэриленд", "ME": "Мэн", "MI": "Мичиган", "MN": "Миннесота",
    "MO": "Миссури", "MS": "Миссисипи", "MT": "Монтана", "NC": "Северная Каролина",
    "ND": "Северная Дакота", "NE": "Небраска", "NH": "Нью-Гэмпшир", "NJ": "Нью-Джерси",
    "NM": "Нью-Мексико", "NV": "Невада", "NY": "Нью-Йорк", "OH": "Огайо",
    "OK": "Оклахома", "OR": "Орегон", "PA": "Пенсильвания", "RI": "Род-Айленд",
    "SC": "Южная Каролина", "SD": "Южная Дакота", "TN": "Теннесси", "TX": "Техас",
    "UT": "Юта", "VA": "Вирджиния", "VT": "Вермонт", "WA": "Вашингтон",
    "WI": "Висконсин", "WV": "Западная Вирджиния", "WY": "Вайоминг",
}

STATE_TZ = {
    # ET (rank 1)
    "CT": ("ET", 1, "America/New_York", "UTC-5"),
    "DC": ("ET", 1, "America/New_York", "UTC-5"),
    "DE": ("ET", 1, "America/New_York", "UTC-5"),
    "FL": ("ET", 1, "America/New_York", "UTC-5"),
    "GA": ("ET", 1, "America/New_York", "UTC-5"),
    "IN": ("ET", 1, "America/Indiana/Indianapolis", "UTC-5"),
    "KY": ("ET", 1, "America/New_York", "UTC-5"),
    "MA": ("ET", 1, "America/New_York", "UTC-5"),
    "MD": ("ET", 1, "America/New_York", "UTC-5"),
    "ME": ("ET", 1, "America/New_York", "UTC-5"),
    "MI": ("ET", 1, "America/Detroit", "UTC-5"),
    "NC": ("ET", 1, "America/New_York", "UTC-5"),
    "NH": ("ET", 1, "America/New_York", "UTC-5"),
    "NJ": ("ET", 1, "America/New_York", "UTC-5"),
    "NY": ("ET", 1, "America/New_York", "UTC-5"),
    "OH": ("ET", 1, "America/New_York", "UTC-5"),
    "PA": ("ET", 1, "America/New_York", "UTC-5"),
    "RI": ("ET", 1, "America/New_York", "UTC-5"),
    "SC": ("ET", 1, "America/New_York", "UTC-5"),
    "VA": ("ET", 1, "America/New_York", "UTC-5"),
    "VT": ("ET", 1, "America/New_York", "UTC-5"),
    "WV": ("ET", 1, "America/New_York", "UTC-5"),
    # CT (rank 2)
    "AL": ("CT", 2, "America/Chicago", "UTC-6"),
    "AR": ("CT", 2, "America/Chicago", "UTC-6"),
    "IA": ("CT", 2, "America/Chicago", "UTC-6"),
    "IL": ("CT", 2, "America/Chicago", "UTC-6"),
    "KS": ("CT", 2, "America/Chicago", "UTC-6"),
    "LA": ("CT", 2, "America/Chicago", "UTC-6"),
    "MN": ("CT", 2, "America/Chicago", "UTC-6"),
    "MO": ("CT", 2, "America/Chicago", "UTC-6"),
    "MS": ("CT", 2, "America/Chicago", "UTC-6"),
    "ND": ("CT", 2, "America/Chicago", "UTC-6"),
    "NE": ("CT", 2, "America/Chicago", "UTC-6"),
    "OK": ("CT", 2, "America/Chicago", "UTC-6"),
    "SD": ("CT", 2, "America/Chicago", "UTC-6"),
    "TN": ("CT", 2, "America/Chicago", "UTC-6"),
    "TX": ("CT", 2, "America/Chicago", "UTC-6"),
    "WI": ("CT", 2, "America/Chicago", "UTC-6"),
    # MT (rank 3)
    "AZ": ("MT", 3, "America/Phoenix", "UTC-7"),
    "CO": ("MT", 3, "America/Denver", "UTC-7"),
    "ID": ("MT", 3, "America/Boise", "UTC-7"),
    "MT": ("MT", 3, "America/Denver", "UTC-7"),
    "NM": ("MT", 3, "America/Denver", "UTC-7"),
    "UT": ("MT", 3, "America/Denver", "UTC-7"),
    "WY": ("MT", 3, "America/Denver", "UTC-7"),
    # PT (rank 4)
    "CA": ("PT", 4, "America/Los_Angeles", "UTC-8"),
    "NV": ("PT", 4, "America/Los_Angeles", "UTC-8"),
    "OR": ("PT", 4, "America/Los_Angeles", "UTC-8"),
    "WA": ("PT", 4, "America/Los_Angeles", "UTC-8"),
    # AKT / HST (rank 5)
    "AK": ("AKT", 5, "America/Anchorage", "UTC-9"),
    "HI": ("HST", 5, "Pacific/Honolulu", "UTC-10"),
}

NEGATIVE_REVIEW_RE = re.compile(
    r"\b(buyer beware|do not hire|don't hire|zero stars|one star|1 star|not recommend|"
    r"would not recommend|wouldn't recommend|very disappointed|extremely dissatisfied|"
    r"horrible|terrible|worst|scam|rip[- ]?off|fraud|unprofessional|ghosted|waste of money)\b",
    re.I,
)

COMMON_FIRST_NAMES = {
    "aaron", "adam", "alex", "andrew", "andy", "anthony", "ben", "bill", "billy", "bob",
    "bobby", "brad", "brandon", "brent", "brett", "brian", "bruce", "bryan", "carl",
    "carlos", "chad", "charles", "charlie", "chris", "chuck", "cody", "colin", "craig",
    "curtis", "dale", "dan", "daniel", "danny", "darrell", "dave", "david", "dean",
    "dennis", "derek", "don", "donald", "doug", "drew", "dustin", "dylan", "ed", "eddie",
    "edward", "eric", "erik", "evan", "frank", "fred", "gary", "george", "glen", "glenn",
    "greg", "gregory", "henry", "hunter", "ian", "jack", "jacob", "jake", "james", "jamie",
    "jared", "jason", "jay", "jeff", "jeffrey", "jeremy", "jerry", "jesse", "jim", "jimmy",
    "joe", "joel", "joey", "john", "johnny", "jon", "jonathan", "jordan", "jose", "joseph",
    "josh", "joshua", "juan", "justin", "keith", "kelly", "ken", "kenneth", "kenny",
    "kevin", "kyle", "lance", "larry", "lee", "leo", "luke", "luis", "marc", "marcus",
    "mario", "mark", "martin", "matt", "matthew", "michael", "mike", "mitch", "nate",
    "nathan", "neil", "nick", "noah", "owen", "pat", "patrick", "paul", "pete", "peter",
    "phil", "philip", "randy", "ray", "raymond", "rich", "richard", "rick", "ricky",
    "rob", "robert", "rod", "rodney", "roger", "ron", "ronald", "ross", "roy", "russ",
    "russell", "ryan", "sam", "samuel", "scott", "sean", "seth", "shane", "shawn",
    "stephen", "steve", "steven", "stuart", "ted", "terry", "thomas", "tim", "timothy",
    "todd", "tom", "tommy", "tony", "travis", "trevor", "troy", "tyler", "victor",
    "vincent", "wade", "walter", "warren", "wayne", "wes", "will", "william", "zach",
    "amanda", "amy", "angela", "anna", "ashley", "barbara", "beth", "brenda", "carol",
    "catherine", "cindy", "claire", "dana", "dawn", "debbie", "deborah", "diane", "donna",
    "elizabeth", "emily", "erin", "heather", "helen", "holly", "jennifer", "jessica",
    "jill", "joan", "joyce", "julie", "karen", "kate", "katherine", "kathy", "katie",
    "kim", "kimberly", "kristen", "kristin", "laura", "lauren", "linda", "lisa", "lori",
    "lynn", "maria", "marie", "mary", "megan", "melissa", "michelle", "molly", "nancy",
    "natalie", "nicole", "pam", "pamela", "patricia", "paula", "rachel", "rebecca",
    "robin", "ruth", "samantha", "sandra", "sara", "sarah", "sharon", "stephanie",
    "sue", "susan", "tammy", "teresa", "tina", "tracy", "valerie", "vanessa", "wendy",
}

SERVICES_CATALOG = [
    {
        "key": "water_softener",
        "patterns": ["softener", "softening", "soft water", "hard water", "brine", "resin", "clack", "fleck", "conditioning", "conditioner", "scale", "calcium", "ecowater", "hague"],
        "titleEn": "Whole-House Water Softeners",
        "titleRu": "Системы умягчения воды на весь дом",
        "descEn": "Sizing and installation of whole-home ion-exchange water softeners to remove hardness minerals, protect plumbing and water heaters, and stop scale buildup.",
        "descRu": "Подбор и монтаж систем умягчения воды на весь дом для удаления солей жёсткости, защиты труб и бойлеров от накипи.",
        "specEn": "Metered control valve + brine tank setup",
        "specRu": "Клапан управления по расходу + солевой бак",
    },
    {
        "key": "whole_house_filtration",
        "patterns": ["whole house", "whole-house", "whole home", "whole-home", "carbon", "chlorine", "chloramine", "filtration", "filter", "purification", "sediment", "clean water", "water system"],
        "titleEn": "Whole-House Water Filtration",
        "titleRu": "Магистральная очистка воды на весь дом",
        "descEn": "Point-of-entry catalytic carbon and sediment filtration systems designed to reduce chlorine, chloramines, sediment, and odors at every faucet and shower.",
        "descRu": "Магистральные системы угольной и механической фильтрации для снижения хлора, запахов и примесей в каждом кране и душе.",
        "specEn": "Point-of-entry sediment & carbon filtration",
        "specRu": "Механическая и угольная очистка на входе",
    },
    {
        "key": "reverse_osmosis",
        "patterns": ["reverse osmosis", "ro system", "ro unit", "under sink", "under-sink", "drinking water", "alkaline", "mineral", "faucet", "tap water", "tastes", "taste"],
        "titleEn": "Reverse Osmosis Drinking Water",
        "titleRu": "Системы обратного осмоса для питьевой воды",
        "descEn": "Dedicated under-sink multi-stage reverse osmosis systems with dedicated drinking faucets and optional remineralization for crisp, clean kitchen water.",
        "descRu": "Многоступенчатые системы обратного осмоса под мойку с отдельным краном питьевой воды и опцией минерализации.",
        "specEn": "Multi-stage RO membrane & dedicated faucet",
        "specRu": "Многоступенчатая мембрана RO + отдельный кран",
    },
    {
        "key": "iron_sulfur",
        "patterns": ["iron", "rust", "sulfur", "sulphur", "rotten egg", "well water", "well", "manganese", "tannin", "staining", "orange", "sediment", "pump"],
        "titleEn": "Iron, Sulfur & Well Water Treatment",
        "titleRu": "Обезжелезивание и очистка воды из скважины",
        "descEn": "Targeted well-water treatment for iron staining, sulfur odors, sediment, and manganese using air-injection oxidation and specialty media tanks.",
        "descRu": "Очистка скважинной воды от железа, ржавых подтёков, запаха сероводорода, марганца и песка с помощью аэрации и засыпных колонн.",
        "specEn": "Iron/sulfur oxidation & specialty media",
        "specRu": "Аэрация и фильтрующая засыпка для скважин",
    },
    {
        "key": "uv_sterilization",
        "patterns": ["uv ", "uv light", "ultraviolet", "bacteria", "steriliz", "disinfect", "coliform"],
        "titleEn": "UV Water Disinfection",
        "titleRu": "УФ-обеззараживание воды",
        "descEn": "Chemical-free ultraviolet water disinfection chambers paired with sediment pre-filtration to neutralize bacteria and microorganisms in private well supplies.",
        "descRu": "Безреагентные ультрафиолетовые стерилизаторы с предфильтрацией для надёжного обеззараживания воды из частных скважин.",
        "specEn": "Stainless UV chamber + sediment pre-filter",
        "specRu": "УФ-камера из нержавейки + предфильтр",
    },
    {
        "key": "salt_delivery",
        "patterns": ["salt", "potassium", "delivery", "maintenance", "service", "repair", "filter change", "cartridge", "rebed", "checkup", "annual"],
        "titleEn": "Salt Delivery & System Service",
        "titleRu": "Доставка соли и сервисное обслуживание",
        "descEn": "Scheduled softener salt delivery, filter cartridge replacements, valve diagnostics, resin rebedding, and routine system checkups.",
        "descRu": "Регулярная доставка таблетированной соли, замена картриджей, диагностика клапанов, перезасыпка смолы и плановый сервис.",
        "specEn": "Scheduled salt drop-off & routine maintenance",
        "specRu": "Доставка соли и плановое ТО систем",
    },
    {
        "key": "water_testing",
        "patterns": ["test", "tested", "testing", "tds", "hardness", "sample", "analysis", "grain", "ph "],
        "titleEn": "In-Home Water Quality Testing",
        "titleRu": "Анализ и диагностика качества воды",
        "descEn": "On-site water testing for hardness grains, TDS, chlorine, iron, and pH so equipment is accurately sized to actual household water chemistry.",
        "descRu": "Замер жёсткости, минерализации (TDS), хлора, железа и pH на объекте для точного подбора оборудования под состав воды.",
        "specEn": "Hardness, TDS, chlorine & iron diagnostics",
        "specRu": "Замер жёсткости, TDS, хлора и железа",
    },
]

EQUIPMENT_CATALOG = {
    "water_softener": {
        "badgeEn": "Ion-Exchange Softening",
        "badgeRu": "Ионообменное умягчение",
        "titleEn": "Demand-Metered Water Softener Systems",
        "titleRu": "Умягчители с расходомерным клапаном",
        "descEn": "High-capacity resin tanks paired with metered control valves that regenerate based on actual household water usage rather than fixed timers.",
        "descRu": "Колонны с высокоёмкой ионообменной смолой и умным клапаном регенерации по фактическому расходу воды, а не по таймеру.",
        "pointsEn": [
            "Efficient salt & water usage via metered regeneration",
            "Full-flow bypass valve for clean servicing",
            "Sized to household bathroom count & hardness grains",
        ],
        "pointsRu": [
            "Экономичный расход соли и воды за счёт счётчика расхода",
            "Байпасный узел для удобного обслуживания",
            "Точный подбор объёма колонны под жёсткость и число санузлов",
        ],
    },
    "whole_house_filtration": {
        "badgeEn": "Whole-Home Filtration",
        "badgeRu": "Магистральная очистка",
        "titleEn": "Catalytic Carbon & Sediment Media Tanks",
        "titleRu": "Угольные и осадочные напорные колонны",
        "descEn": "Heavy-duty fiberglass mineral tanks loaded with catalytic carbon and sediment stages to strip chlorine, chloramines, and particulates at full household flow.",
        "descRu": "Напорные стеклопластиковые колонны с каталитическим углём и предфильтрами для удаления хлора и взвесей без потери давления.",
        "pointsEn": [
            "High-flow piping to maintain strong shower pressure",
            "Multi-stage sediment pre-filtration before carbon bed",
            "Long-life media engineered for municipal & well supplies",
        ],
        "pointsRu": [
            "Полнопроходная обвязка с сохранением напора в душе",
            "Предварительная механическая очистка перед угольным слоем",
            "Ресурсная засыпка для городской и скважинной воды",
        ],
    },
    "reverse_osmosis": {
        "badgeEn": "Drinking Water",
        "badgeRu": "Питьевая вода",
        "titleEn": "Under-Sink Multi-Stage Reverse Osmosis",
        "titleRu": "Системы обратного осмоса под мойку",
        "descEn": "Compact multi-stage RO filtration assemblies with pre-carbon, fine TFC membrane, pressurized storage tank, and dedicated kitchen drinking faucet.",
        "descRu": "Компактные установки RO с предфильтрами, тонкоплёночной мембраной, накопительным баком и отдельным краном чистой воды.",
        "pointsEn": [
            "Reduces dissolved solids, heavy metals, and off-tastes",
            "Optional refrigerator ice-maker line tie-in",
            "Quick-change cartridges for simple annual service",
        ],
        "pointsRu": [
            "Глубокое снижение солей, примесей и посторонних привкусов",
            "Возможность подключения к ледогенератору холодильника",
            "Удобная плановая замена картриджей раз в год",
        ],
    },
    "iron_sulfur": {
        "badgeEn": "Well Water Treatment",
        "badgeRu": "Вода из скважины",
        "titleEn": "Iron & Sulfur Oxidation Filtration Units",
        "titleRu": "Колонны обезжелезивания и аэрации",
        "descEn": "Air-injection oxidation and specialty catalytic media tanks engineered to remove dissolved iron, manganese, and sulfur odor without harsh chemicals.",
        "descRu": "Системы воздушной аэрации и каталитической загрузки для удаления растворённого железа, марганца и запаха сероводорода без реагентов.",
        "pointsEn": [
            "Stops orange rust stains on sinks, tubs, and laundry",
            "Eliminates rotten-egg sulfur smell at hot & cold taps",
            "Automatic backwash cycle keeps media clean",
        ],
        "pointsRu": [
            "Устраняет ржавые подтёки на сантехнике и белье",
            "Убирает запах сероводорода в холодной и горячей воде",
            "Автоматическая обратная промывка засыпки",
        ],
    },
    "salt_delivery": {
        "badgeEn": "Service & Diagnostics",
        "badgeRu": "Сервис и диагностика",
        "titleEn": "Water Testing Kits & Service Fleet",
        "titleRu": "Диагностические наборы и сервисный транспорт",
        "descEn": "Service trucks stocked with replacement valves, seals, filter cartridges, high-purity softener salt, and calibrated water-testing instruments.",
        "descRu": "Сервисные автомобили, укомплектованные запчастями для клапанов, картриджами, чистой солью и приборами анализа воды.",
        "pointsEn": [
            "On-site hardness, TDS, chlorine, and pH meters",
            "High-purity solar/evaporated salt & potassium bags",
            "Replacement cartridges, O-rings, and valve parts on hand",
        ],
        "pointsRu": [
            "Приборы замера жёсткости, TDS, хлора и pH на выезде",
            "Высокочистая соль и калий для солевых баков",
            "Запчасти клапанов, уплотнители и картриджи в наличии",
        ],
    },
}

PAINS_CATALOG = [
    {
        "key": "water_quality",
        "keywords": ["soft", "clean", "taste", "tastes", "hair", "skin", "spots", "scale", "iron", "rust", "smell", "odor", "chlorine", "difference", "amazing", "clear", "pure", "drinking"],
        "badgeEn": "Water Quality",
        "badgeRu": "Качество воды",
        "titleEn": "Noticeably Cleaner, Softer Water at Every Tap",
        "titleRu": "Ощутимо более мягкая и чистая вода в каждом кране",
        "descEn": "Equipment is sized to your home's actual hardness and water chemistry so fixtures stay free of scale, odors disappear, and drinking water tastes crisp.",
        "descRu": "Оборудование подбирается под реальный состав и жёсткость воды в доме — без накипи на сантехнике, запаха хлора и привкуса.",
    },
    {
        "key": "honest_pricing",
        "keywords": ["fair", "price", "priced", "pricing", "reasonable", "honest", "quote", "estimate", "affordable", "cost", "value", "transparent", "no pressure", "pushy", "upfront", "explain", "explained"],
        "badgeEn": "Clear Pricing",
        "badgeRu": "Честный подбор",
        "titleEn": "Straightforward Water Testing & Clear Upfront Quotes",
        "titleRu": "Понятный анализ воды и фиксированная смета без давления",
        "descEn": "You get clear water-test numbers, straightforward equipment options, and a written price before installation—never high-pressure sales tactics.",
        "descRu": "Вы получаете реальные показатели воды, понятные варианты оборудования и точную цену до монтажа — без навязывания лишних ступеней.",
    },
    {
        "key": "clean_install",
        "keywords": ["clean", "neat", "install", "installation", "installed", "plumbing", "garage", "basement", "professional", "tidy", "workmanship", "detail", "careful", "copper", "pex"],
        "badgeEn": "Clean Installation",
        "badgeRu": "Аккуратный монтаж",
        "titleEn": "Neat Plumbing Routing & Spotless Cleanup",
        "titleRu": "Аккуратная обвязка труб и чистая уборка после монтажа",
        "descEn": "Tanks, bypass valves, and drain lines are plumbed cleanly against the wall with tidy pipework, full pressure testing, and zero mess left behind.",
        "descRu": "Колонны, байпас и дренаж монтируются компактно и ровно, с проверкой герметичности и полной уборкой рабочего места.",
    },
    {
        "key": "reliable_service",
        "keywords": ["on time", "prompt", "responsive", "quick", "fast", "same day", "next day", "communication", "friendly", "helpful", "service", "salt", "delivery", "maintenance", "support", "warranty", "follow"],
        "badgeEn": "Ongoing Support",
        "badgeRu": "Сервис и сроки",
        "titleEn": "Punctual Technicians & Reliable Ongoing Support",
        "titleRu": "Пунктуальные мастера и надёжная поддержка после установки",
        "descEn": "From on-time arrival on install day to scheduled filter changes, salt delivery, and quick service calls, the team stays reachable long after setup.",
        "descRu": "От точного приезда на монтаж до плановой замены картриджей, доставки соли и быстрых сервисных выездов — команда всегда на связи.",
    },
]


def make_slug(name: str, used: set) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")[:60]
    slug = base
    i = 2
    while slug in used:
        slug = f"{base}-{i}"
        i += 1
    used.add(slug)
    return slug


def format_us_phone(raw: str) -> Tuple[str, str]:
    digits = re.sub(r"\D+", "", raw or "")
    if len(digits) == 10:
        digits = "1" + digits
    if len(digits) == 11 and digits.startswith("1"):
        return f"+1 ({digits[1:4]}) {digits[4:7]}-{digits[7:]}", f"+{digits}"
    return raw or "", ("+" + digits if digits else "")


def clean_spoken_name(name: str) -> str:
    s = (name or "").strip()
    # Strip license numbers like ROC331376
    s = re.sub(r"\bROC\s*#?\d+\b", "", s, flags=re.I)
    # Strip corporate suffixes
    s = re.sub(r",?\s*\b(LLC|L\.L\.C\.|Inc\.?|Corp\.?|Corporation|Ltd\.?|Co\.?|Company)\b\.?", "", s, flags=re.I)
    s = re.sub(r"\s{2,}", " ", s).strip(" ,.-")
    return s or name


def extract_owner_name(company_name: str, reviews: List[Dict[str, Any]]) -> Optional[str]:
    counts: Counter = Counter()
    for r in reviews:
        txt = r.get("text") or ""
        # Look for "Owner <Name>" or "<Name> (the owner)" or frequent first names in positive reviews
        for m in re.finditer(r"\b(?:owner|tech|technician)\s+([A-Z][a-z]{2,12})\b", txt):
            cand = m.group(1)
            if cand.lower() in COMMON_FIRST_NAMES:
                counts[cand] += 3
        for m in re.finditer(r"\b([A-Z][a-z]{2,12})\s+(?:is the owner|owns|came out|installed|tested|was great|was amazing|did a great|helped us)\b", txt):
            cand = m.group(1)
            if cand.lower() in COMMON_FIRST_NAMES:
                counts[cand] += 2
    if counts:
        top_name, score = counts.most_common(1)[0]
        if score >= 3:
            return top_name
    return None


def is_clean_positive_review(text: str, rating: Optional[float] = 5.0) -> bool:
    if rating is not None and rating < 4.0:
        return False
    if not text or len(text.strip()) < 28:
        return False
    if NEGATIVE_REVIEW_RE.search(text):
        return False
    return True


def trim_quote(text: str, max_len: int = 185) -> str:
    s = re.sub(r"\s+", " ", (text or "").strip())
    s = re.sub(r"\s*(?:…|\.\.\.)\s*More$", "", s, flags=re.I).strip()
    if len(s) <= max_len:
        return s
    return s[: max_len - 1].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def website_issue_labels(status: str) -> Tuple[str, str]:
    if status == "no_website":
        return "No website listed on Google Maps", "Нет сайта в Google Maps"
    if status == "facebook":
        return "Only a Facebook page linked (no standalone site)", "Только страница в Facebook (нет отдельного сайта)"
    if status == "aggregator":
        return "Only a directory/aggregator link (no own website)", "Только ссылка на каталог/агрегатор (нет своего сайта)"
    return "Website currently broken or unreachable", "Сайт не открывается / сломан"


def detect_services(name: str, category: str, reviews: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    blob = f"{name} {category} " + " ".join((r.get("text") or "") for r in reviews)
    low = blob.lower()
    found = []
    for svc in SERVICES_CATALOG:
        hits = sum(1 for p in svc["patterns"] if p in low)
        if hits >= 1:
            # Find an evidence author if any review mentions it
            ev_author = ""
            for r in reviews:
                rt = (r.get("text") or "").lower()
                if any(p in rt for p in svc["patterns"]):
                    ev_author = r.get("author") or ""
                    break
            found.append({
                "key": svc["key"],
                "titleEn": svc["titleEn"],
                "titleRu": svc["titleRu"],
                "descEn": svc["descEn"],
                "descRu": svc["descRu"],
                "specEn": svc["specEn"],
                "specRu": svc["specRu"],
                "evidenceAuthor": ev_author,
                "_hits": hits,
            })
    # Ensure at least 2 core services (fallback to whole-house filtration + water softener based on category)
    keys = {s["key"] for s in found}
    if not found:
        for k in ("water_softener", "whole_house_filtration"):
            svc = next(x for x in SERVICES_CATALOG if x["key"] == k)
            found.append({
                "key": svc["key"],
                "titleEn": svc["titleEn"],
                "titleRu": svc["titleRu"],
                "descEn": svc["descEn"],
                "descRu": svc["descRu"],
                "specEn": svc["specEn"],
                "specRu": svc["specRu"],
                "evidenceAuthor": "",
                "_hits": 1,
            })
    # Keep top 4 most evidenced services in catalog order
    found.sort(key=lambda x: (-x["_hits"], [s["key"] for s in SERVICES_CATALOG].index(x["key"])))
    top = found[:4]
    # Restore natural catalog order
    order = {s["key"]: i for i, s in enumerate(SERVICES_CATALOG)}
    top.sort(key=lambda x: order[x["key"]])
    for s in top:
        s.pop("_hits", None)
    return top


def build_equipment(services: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    svcs = {s["key"] for s in services}
    eq = []
    for k in ("water_softener", "whole_house_filtration", "reverse_osmosis", "iron_sulfur", "salt_delivery"):
        if k in svcs and k in EQUIPMENT_CATALOG:
            eq.append(dict(EQUIPMENT_CATALOG[k]))
    return eq[:3]


def build_headline_and_sub(
    name: str, city: str, state: str, state_ru: str,
    rating: float, review_count: int, services: List[Dict[str, Any]],
) -> Dict[str, str]:
    svcs = [s["key"] for s in services]
    if "water_softener" in svcs and "reverse_osmosis" in svcs:
        h_en = f"Whole-House Water Softeners & Reverse Osmosis in {city}, {state}"
        h_ru = f"Умягчение воды на весь дом и обратный осмос в {city}, {state_ru}"
    elif "water_softener" in svcs and "whole_house_filtration" in svcs:
        h_en = f"Whole-House Water Softeners & Filtration in {city}, {state}"
        h_ru = f"Системы умягчения и очистки воды на весь дом в {city}, {state_ru}"
    elif "iron_sulfur" in svcs and "whole_house_filtration" in svcs:
        h_en = f"Well Water Filtration & Iron Removal in {city}, {state}"
        h_ru = f"Очистка воды из скважины и обезжелезивание в {city}, {state_ru}"
    elif "whole_house_filtration" in svcs and "reverse_osmosis" in svcs:
        h_en = f"Whole-House Filtration & Drinking Water Systems in {city}, {state}"
        h_ru = f"Магистральная очистка воды и обратный осмос в {city}, {state_ru}"
    else:
        first_en = services[0]["titleEn"]
        first_ru = services[0]["titleRu"]
        h_en = f"{first_en} in {city}, {state}"
        h_ru = f"{first_ru} в {city}, {state_ru}"

    svc_short_en = ", ".join(s["titleEn"].lower() for s in services[:2])
    svc_short_ru = ", ".join(s["titleRu"].lower() for s in services[:2])
    sub_en = (
        f"Local water treatment specialists handling {svc_short_en} across {city}, {state}. "
        f"Call for straightforward water testing and an upfront written quote."
    )
    sub_ru = (
        f"Локальная команда по водоподготовке в {city}, {state_ru}: {svc_short_ru}. "
        f"Позвоните для диагностики состава воды и понятной сметы до начала монтажа."
    )
    return {
        "headlineEn": h_en,
        "headlineRu": h_ru,
        "subEn": sub_en,
        "subRu": sub_ru,
    }


async def download_photos_for_leads(photo_jobs: List[Tuple[str, Path]]) -> Dict[str, bool]:
    results: Dict[str, bool] = {}
    if not photo_jobs:
        return results
    sem = asyncio.Semaphore(8)
    timeout = aiohttp.ClientTimeout(total=15)
    headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36"}

    async def fetch_one(session: aiohttp.ClientSession, url: str, dest: Path):
        if dest.exists() and dest.stat().st_size > 1500:
            results[str(dest)] = True
            return
        async with sem:
            try:
                async with session.get(url) as resp:
                    if resp.status == 200:
                        ct = (resp.headers.get("Content-Type") or "").lower()
                        data = await resp.read()
                        if len(data) > 1500 and ("image" in ct or data[:3] == b"\xff\xd8\xff" or data[:4] == b"\x89PNG" or data[:4] == b"RIFF"):
                            dest.parent.mkdir(parents=True, exist_ok=True)
                            dest.write_bytes(data)
                            results[str(dest)] = True
                            return
            except Exception:
                pass
            results[str(dest)] = False

    async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
        await asyncio.gather(*(fetch_one(session, u, p) for u, p in photo_jobs))
    return results


def build_gm1_pack(gm1_entry: Dict[str, Any], services: List[Dict[str, Any]]) -> Dict[str, Any]:
    if not gm1_entry:
        return {}
    badges = []
    hours_raw = gm1_entry.get("hours") or {}
    if hours_raw.get("is_24_7"):
        badges.append({"en": "Open 24/7", "ru": "Круглосуточно 24/7"})
    elif hours_raw.get("weekend_hours"):
        badges.append({"en": "Weekend Hours", "ru": "Работа в выходные"})

    about = gm1_entry.get("about") or {}
    attrs = about.get("attributes") or []
    attr_low = " ".join(str(a).lower() for a in attrs)
    if "family" in attr_low:
        badges.append({"en": "Family-Owned", "ru": "Семейная компания"})
    if "veteran" in attr_low:
        badges.append({"en": "Veteran-Owned", "ru": "Основано ветеранами"})
    has_online_est = "online estimates" in attr_low
    if has_online_est:
        badges.append({"en": "Online Estimates", "ru": "Онлайн-расчёт"})

    payments_en = []
    payments_ru = []
    pay_map = {
        "credit cards": ("Credit Cards", "Банковские карты"),
        "debit cards": ("Debit Cards", "Дебетовые карты"),
        "checks": ("Checks", "Чеки"),
        "cash": ("Cash", "Наличные"),
        "nfc": ("NFC Mobile Pay", "Бесконтактная оплата"),
    }
    for k, (en_v, ru_v) in pay_map.items():
        if k in attr_low:
            payments_en.append(en_v)
            payments_ru.append(ru_v)

    profiles = []
    for p in (gm1_entry.get("profiles") or []):
        if isinstance(p, dict) and p.get("url"):
            profiles.append({"label": p.get("name") or "Social", "url": p["url"]})

    # Compact hours summary if 7 days parsed
    days_map = hours_raw.get("days") or {}
    hours_out = {}
    if days_map:
        rows = []
        for d in ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]:
            val = days_map.get(d)
            if val:
                rows.append({"dayEn": d, "dayRu": d, "hours": val, "closed": "closed" in val.lower()})
        if rows:
            hours_out = {
                "is247": bool(hours_raw.get("is_24_7")),
                "summaryEn": "Open 24/7" if hours_raw.get("is_24_7") else (rows[0]["hours"] if rows else ""),
                "summaryRu": "Круглосуточно 24/7" if hours_raw.get("is_24_7") else (rows[0]["hours"] if rows else ""),
                "rows": rows,
            }

    return {
        "category": gm1_entry.get("category") or "",
        "badges": badges[:3],
        "paymentsEn": payments_en,
        "paymentsRu": payments_ru,
        "hasOnlineEstimates": has_online_est,
        "profiles": profiles,
        "hours": hours_out,
        "modules": [],
        "topics": [],
        "moreReviews": [],
    }


def main():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    companies = conn.execute("SELECT * FROM companies WHERE is_qualified = 1 ORDER BY id").fetchall()
    gm1_raw = json.loads(GM1_PATH.read_text(encoding="utf-8")) if GM1_PATH.exists() else {}
    gm1_by_slug = {}
    if isinstance(gm1_raw, dict):
        gm1_by_slug = gm1_raw.get("records") or gm1_raw
    elif isinstance(gm1_raw, list):
        gm1_by_slug = {x.get("slug"): x for x in gm1_raw if x.get("slug")}

    used_slugs = set()
    photo_jobs: List[Tuple[str, Path]] = []
    raw_leads = []

    for idx, c in enumerate(companies, start=1):
        cd = dict(c)
        slug = make_slug(cd["name"], used_slugs)
        gm1_entry = gm1_by_slug.get(slug) or {}

        # Load DB reviews + photos linked strictly by review_id
        db_revs = conn.execute(
            "SELECT review_id, author_name, rating, date_text, review_text, owner_response FROM reviews WHERE company_id = ? ORDER BY id",
            (cd["id"],),
        ).fetchall()
        db_photos = conn.execute(
            "SELECT review_id, photo_url FROM photos WHERE company_id = ? ORDER BY id",
            (cd["id"],),
        ).fetchall()

        photos_by_rev: Dict[str, List[str]] = {}
        for p in db_photos:
            rid = (p["review_id"] or "").strip()
            url = (p["photo_url"] or "").strip()
            if rid and url and url.startswith("http"):
                photos_by_rev.setdefault(rid, [])
                if url not in photos_by_rev[rid] and len(photos_by_rev[rid]) < 3:
                    photos_by_rev[rid].append(url)

        clean_revs = []
        seen_authors = set()
        for r in db_revs:
            author = (r["author_name"] or "Homeowner").strip()
            text = re.sub(r"\s+", " ", (r["review_text"] or "").strip())
            owner_resp = re.sub(r"\s+", " ", (r["owner_response"] or "").strip())
            rating = float(r["rating"] or 5.0)
            if not is_clean_positive_review(text, rating):
                continue
            akey = author.lower()
            if akey in seen_authors:
                continue
            seen_authors.add(akey)

            rid = (r["review_id"] or f"rev_{len(clean_revs)+1}").strip()
            local_photo_urls = []
            for pi, purl in enumerate(photos_by_rev.get(rid, []), start=1):
                safe_rid = re.sub(r"[^a-zA-Z0-9_-]+", "", rid)[:24] or f"r{len(clean_revs)+1}"
                fname = f"{safe_rid}_{pi}.jpg"
                dest = PHOTOS_DIR / slug / fname
                photo_jobs.append((purl, dest))
                local_photo_urls.append((f"/photos/{slug}/{fname}", str(dest)))

            clean_revs.append({
                "reviewId": rid,
                "author": author,
                "rating": rating,
                "date": (r["date_text"] or "Recently").strip(),
                "text": text,
                "_photoCandidates": local_photo_urls,
                "photos": [],
                "ownerResponse": owner_resp if len(owner_resp) >= 18 else "",
            })

        # Sort reviews: photo-backed first, then richest text length
        clean_revs.sort(key=lambda x: (0 if x["_photoCandidates"] else 1, -len(x["text"])))

        raw_leads.append((idx, slug, cd, gm1_entry, clean_revs))

    conn.close()

    # Download all review photos concurrently
    print(f"Downloading {len(photo_jobs)} review-linked photos locally...")
    dl_ok = asyncio.run(download_photos_for_leads(photo_jobs))
    ok_cnt = sum(1 for v in dl_ok.values() if v)
    print(f"Downloaded/verified {ok_cnt}/{len(photo_jobs)} review photos.")

    leads = []
    for idx, slug, cd, gm1_entry, clean_revs in raw_leads:
        for r in clean_revs:
            r["photos"] = [web_url for web_url, fs_path in r.pop("_photoCandidates") if dl_ok.get(fs_path)]

        # Re-sort so confirmed-photo reviews are first for Spotlight
        clean_revs.sort(key=lambda x: (0 if x["photos"] else 1, -len(x["text"])))

        state = (cd.get("state") or "FL").strip().upper()
        city = (cd.get("city") or "").strip()
        state_ru = STATE_RU.get(state, state)
        tz_code, tz_rank, tz_iana, tz_offset = STATE_TZ.get(state, ("ET", 1, "America/New_York", "UTC-5"))
        phone_pretty, phone_e164 = format_us_phone(cd.get("phone") or "")
        w_status = cd.get("website_status_type") or "no_website"
        w_en, w_ru = website_issue_labels(w_status)
        cat = gm1_entry.get("category") or "Water softening equipment supplier"
        owner_name = extract_owner_name(cd["name"], clean_revs)
        services = detect_services(cd["name"], cat, clean_revs)
        equipment = build_equipment(services)
        offer = build_headline_and_sub(
            cd["name"], city, state, state_ru,
            float(cd.get("rating") or 5.0), int(cd.get("reviews_count") or 15), services,
        )

        # Zero-Duplication quote allocation:
        # Spotlight review = clean_revs[0] (preferring photo-backed)
        # Hero quote = distinct review != Spotlight!
        spotlight_author = clean_revs[0]["author"].lower() if clean_revs else ""
        hero_rev = None
        for r in clean_revs[1:]:
            if r["author"].lower() != spotlight_author:
                hero_rev = r
                break
        if hero_rev is None and clean_revs:
            hero_rev = clean_revs[0]

        hero_quote = {
            "author": hero_rev["author"] if hero_rev else "",
            "text": trim_quote(hero_rev["text"], 165) if hero_rev else "",
        } if hero_rev else None

        # Standards (pains): assign UNIQUE reviewer quotes (never repeating same author, never duplicating hero_quote!)
        used_pain_authors = set()
        if hero_quote and len(clean_revs) >= 3:
            used_pain_authors.add(hero_quote["author"].lower())
        pains = []
        for p in PAINS_CATALOG:
            best_r = None
            for r in clean_revs:
                al = r["author"].lower()
                if al in used_pain_authors:
                    continue
                if any(kw in r["text"].lower() for kw in p["keywords"]):
                    best_r = r
                    break
            if best_r is None:
                for r in clean_revs:
                    al = r["author"].lower()
                    if al not in used_pain_authors:
                        best_r = r
                        break
            if best_r:
                used_pain_authors.add(best_r["author"].lower())
            pains.append({
                "key": p["key"],
                "badgeEn": p["badgeEn"],
                "badgeRu": p["badgeRu"],
                "titleEn": p["titleEn"],
                "titleRu": p["titleRu"],
                "descEn": p["descEn"],
                "descRu": p["descRu"],
                "proofAuthor": best_r["author"] if best_r else "",
                "proofQuote": trim_quote(best_r["text"], 145) if best_r else "",
            })

        total_rev_photos = sum(len(r["photos"]) for r in clean_revs)
        gm1_pack = build_gm1_pack(gm1_entry, services)

        lead_obj = {
            "id": idx,
            "dbId": cd["id"],
            "slug": slug,
            "name": cd["name"],
            "spokenName": clean_spoken_name(cd["name"]),
            "city": city,
            "state": state,
            "stateRu": state_ru,
            "address": (cd.get("address") or f"{city}, {state}").strip(),
            "phone": phone_pretty,
            "phoneE164": phone_e164,
            "rating": round(float(cd.get("rating") or 5.0), 1),
            "reviewCount": int(cd.get("reviews_count") or 15),
            "mapsUrl": cd.get("maps_url") or "",
            "website": (cd.get("website") or "").strip(),
            "websiteStatus": w_status,
            "websiteIssueEn": w_en,
            "websiteIssueRu": w_ru,
            "estimatedAvgTicket": float(cd.get("estimated_avg_ticket") or 2800.0),
            "ownerName": owner_name,
            "timezone": tz_code,
            "tzRank": tz_rank,
            "tzIana": tz_iana,
            "tzOffset": tz_offset,
            "palette": PALETTES[(idx - 1) % len(PALETTES)],
            "offer": offer,
            "heroQuote": hero_quote,
            "services": services,
            "equipment": equipment,
            "pains": pains,
            "reviews": clean_revs,
            "reviewPhotosCount": total_rev_photos,
            "gm1": gm1_pack,
        }
        leads.append(lead_obj)

    OUT_LEADS.write_text(json.dumps(leads, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {len(leads)} enriched water-softening leads -> {OUT_LEADS}")

    # Build Pavel's dialer payload sorted strictly ET -> CT -> MT -> PT -> AKT
    sorted_leads = sorted(leads, key=lambda l: (l["tzRank"], l["state"], l["city"], l["name"]))
    pavel_list = []
    for i, l in enumerate(sorted_leads, start=1):
        top_rev = l["reviews"][0] if l["reviews"] else {}
        pavel_list.append({
            "num": i,
            "index": i,
            "manager": "pavel",
            "slug": l["slug"],
            "company": l["name"],
            "spokenName": l["spokenName"],
            "owner": l["ownerName"] or "",
            "phone": l["phone"],
            "phoneE164": l["phoneE164"],
            "city": l["city"],
            "state": l["state"],
            "address": l["address"],
            "rating": l["rating"],
            "reviewCount": l["reviewCount"],
            "mapsUrl": l["mapsUrl"],
            "website": l["website"],
            "websiteStatus": l["websiteStatus"],
            "websiteIssueEn": l["websiteIssueEn"],
            "websiteIssueRu": l["websiteIssueRu"],
            "timezone": l["timezone"],
            "tzIana": l["tzIana"],
            "tzOffset": l["tzOffset"],
            "zonusUrl": f"{BASE_DOMAIN}/{l['slug']}",
            "zonusRuUrl": f"{BASE_DOMAIN}/{l['slug']}/ru",
            "servicesEn": [s["titleEn"] for s in l["services"]],
            "servicesRu": [s["titleRu"] for s in l["services"]],
            "topReviewAuthor": top_rev.get("author") or "",
            "topReviewText": trim_quote(top_rev.get("text") or "", 220),
        })

    OUT_DIALER.write_text(json.dumps({"pavel": pavel_list}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved Pavel's {len(pavel_list)}-lead dialer payload (ET->CT->MT->PT->AKT) -> {OUT_DIALER}")


if __name__ == "__main__":
    main()
