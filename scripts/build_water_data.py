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
    {
        "key": "well_pumps",
        "patterns": ["well pump", "pressure tank", "pump replacement", "irrigation", "water pump", "submersible", "low water pressure", "well drilling", "bladder tank"],
        "titleEn": "Well Pumps, Pressure Tanks & Well Service",
        "titleRu": "Скважинные насосы, гидроаккумуляторы и сервис скважин",
        "descEn": "Diagnostics, repair, and replacement of submersible well pumps, pressure tanks, switches, and irrigation lines to restore steady household water pressure.",
        "descRu": "Диагностика, ремонт и замена скважинных насосов, гидроаккумуляторов, реле давления и линий полива для стабильного напора в доме.",
        "specEn": "Well pump replacement & pressure tank sizing",
        "specRu": "Замена скважинных насосов и гидроаккумуляторов",
    },
    {
        "key": "arsenic_pfas",
        "patterns": ["arsenic", "pfas", "pfoa", "lead removal", "remove lead", "heavy metal", "radon", "uranium", "forever chemical"],
        "titleEn": "Arsenic, Lead & PFAS Contaminant Removal",
        "titleRu": "Удаление мышьяка, свинца и PFAS",
        "descEn": "Targeted point-of-entry and drinking-water filtration media engineered to reduce arsenic, lead, PFAS, and heavy metals confirmed by water testing.",
        "descRu": "Специализированные фильтрующие загрузки для удаления мышьяка, свинца, PFAS и тяжёлых металлов по результатам анализа воды.",
        "specEn": "Specialty adsorptive media for regulated contaminants",
        "specRu": "Спецзагрузка для удаления мышьяка, свинца и PFAS",
    },
    {
        "key": "water_refill_store",
        "patterns": ["5 gallon", "5-gallon", "water refills", "water refill", "water store", "refill station", "water jugs", "alkaline water"],
        "titleEn": "Purified & Alkaline Water Refill Station",
        "titleRu": "Станция розлива очищенной и щелочной воды",
        "descEn": "Clean in-store reverse osmosis and alkaline drinking water refills for 5-gallon jugs, plus purified ice and home water dispenser support.",
        "descRu": "Чистая станция розлива осмотической и щелочной питьевой воды в 5-галлонные бутыли, очищенный лёд и обслуживание кулеров.",
        "specEn": "Multi-stage RO & alkaline refill station",
        "specRu": "Розлив RO и щелочной воды в 5-галлонные бутыли",
    },
    {
        "key": "water_heater_plumbing",
        "patterns": ["water heater", "burst pipe", "pipe replacement", "tankless", "repipe"],
        "titleEn": "Water Heaters & Plumbing Line Repair",
        "titleRu": "Водонагреватели и ремонт труб",
        "descEn": "Water heater installation, burst-pipe repair, and main supply line tie-ins coordinated seamlessly with whole-home water treatment setups.",
        "descRu": "Установка водонагревателей, ремонт повреждённых труб и аккуратная врезка в магистраль вместе с системой водоподготовки.",
        "specEn": "Water heater installs & supply-line repairs",
        "specRu": "Монтаж бойлеров и ремонт магистральных труб",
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
    "uv_sterilization": {
        "badgeEn": "UV Disinfection",
        "badgeRu": "УФ-обеззараживание",
        "titleEn": "Stainless-Steel UV Disinfection Chambers",
        "titleRu": "УФ-стерилизаторы из нержавеющей стали",
        "descEn": "Flow-rated stainless ultraviolet chambers paired with 5-micron sediment pre-filtration to neutralize bacteria in private well water without adding chemicals.",
        "descRu": "Проточные УФ-камеры из нержавеющей стали с 5-микронной предфильтрацией для безреагентного обеззараживания скважинной воды.",
        "pointsEn": [
            "Chemical-free neutralization of well-water bacteria",
            "Quartz sleeve & annual lamp-change indicator",
            "Paired with sediment pre-filter for full UV transmittance",
        ],
        "pointsRu": [
            "Безреагентное обеззараживание воды из скважины",
            "Кварцевый чехол и индикатор ресурса УФ-лампы",
            "Обязательная предфильтрация для максимальной эффективности",
        ],
    },
    "well_pumps": {
        "badgeEn": "Well & Pressure",
        "badgeRu": "Скважины и напор",
        "titleEn": "Submersible Well Pumps & Pressure Tanks",
        "titleRu": "Скважинные насосы и гидроаккумуляторы",
        "descEn": "Heavy-duty submersible pumps, pre-charged bladder pressure tanks, and calibrated pressure switches sized to maintain steady flow across home and irrigation zones.",
        "descRu": "Погружные скважинные насосы, мембранные гидроаккумуляторы и реле давления для стабильного напора в доме и системе полива.",
        "pointsEn": [
            "Pressure tank sizing to prevent short-cycling",
            "Electrical, switch, and check-valve diagnostics",
            "Built for reliable residential & irrigation demand",
        ],
        "pointsRu": [
            "Подбор гидроаккумулятора для защиты насоса от частых пусков",
            "Диагностика автоматики, реле давления и обратных клапанов",
            "Стабильный напор для дома и системы полива",
        ],
    },
    "arsenic_pfas": {
        "badgeEn": "Contaminant Media",
        "badgeRu": "Спецзагрузка",
        "titleEn": "Arsenic, Lead & PFAS Adsorptive Media Tanks",
        "titleRu": "Колонны удаления мышьяка, свинца и PFAS",
        "descEn": "Lead-lag specialty adsorptive media vessels and catalytic carbon beds engineered specifically for arsenic, PFAS, and heavy-metal reduction.",
        "descRu": "Двухступенчатые колонны со специализированной адсорбционной загрузкой для надёжного снижения мышьяка, свинца и PFAS.",
        "pointsEn": [
            "Sized directly from water-chemistry lab results",
            "High-contact media beds for thorough contaminant capture",
            "Sampling ports for periodic verification testing",
        ],
        "pointsRu": [
            "Расчёт объёма загрузки строго по лабораторному анализу воды",
            "Увеличенное время контакта для глубокого удаления примесей",
            "Пробоотборные краны для контрольных замеров",
        ],
    },
    "water_refill_store": {
        "badgeEn": "In-Store Purification",
        "badgeRu": "Станция розлива",
        "titleEn": "Multi-Stage RO & Alkaline Refill Systems",
        "titleRu": "Многоступенчатая станция RO и щелочной воды",
        "descEn": "Commercial-grade multi-stage reverse osmosis, remineralization, and UV-sanitized refill spigots delivering crisp purified and alkaline drinking water.",
        "descRu": "Коммерческая станция обратного осмоса, реминерализации и УФ-обработки для розлива чистой и щелочной питьевой воды.",
        "pointsEn": [
            "Both purified RO and mineral-balanced alkaline taps",
            "Sanitized filling stations for 1-to-5-gallon jugs",
            "Continuous TDS monitoring for consistent taste",
        ],
        "pointsRu": [
            "Краны очищенной RO и минерализованной щелочной воды",
            "Регулярная санитарная обработка зоны розлива",
            "Постоянный контроль TDS для стабильного вкуса",
        ],
    },
    "water_heater_plumbing": {
        "badgeEn": "Plumbing & Hot Water",
        "badgeRu": "ГВС и обвязка",
        "titleEn": "Water Heaters & Main-Line Tie-In Hardware",
        "titleRu": "Водонагреватели и магистральная обвязка",
        "descEn": "Residential tank and tankless water heater setups installed with full-port shutoffs, dielectric unions, and copper/PEX main-line tie-ins.",
        "descRu": "Установка накопительных и проточных водонагревателей с полнопроходными кранами и аккуратной врезкой в медные или PEX-магистрали.",
        "pointsEn": [
            "Softened-water protection to extend heater lifespan",
            "Code-compliant expansion tanks & shutoff valves",
            "Clean copper/PEX routing and full leak testing",
        ],
        "pointsRu": [
            "Защита водонагревателя от накипи мягкой водой",
            "Расширительные баки и запорная арматура по нормам",
            "Аккуратная обвязка медью/PEX с опрессовкой",
        ],
    },
}

PAINS_CATALOG = [
    {
        "key": "water_quality",
        "keywords": ["soft", "clean", "taste", "tastes", "hair", "skin", "spots", "scale", "iron", "rust", "smell", "odor", "chlorine", "difference", "clear", "pure", "drinking", "shower"],
        "badgeEn": "Water Quality",
        "badgeRu": "Качество воды",
        "titleEn": "Noticeably Cleaner, Softer Water at Every Tap",
        "titleRu": "Ощутимо более мягкая и чистая вода в каждом кране",
        "descEn": "Equipment is sized to your home's actual hardness and water chemistry so fixtures stay free of scale, odors disappear, and drinking water tastes crisp.",
        "descRu": "Оборудование подбирается под реальный состав и жёсткость воды в доме — без накипи на сантехнике, запаха хлора и привкуса.",
    },
    {
        "key": "honest_pricing",
        "keywords": ["fair", "price", "priced", "pricing", "reasonable", "honest", "quote", "estimate", "affordable", "cost", "value", "transparent", "no pressure", "pushy", "upfront", "cost-saving"],
        "badgeEn": "Clear Pricing",
        "badgeRu": "Честная смета",
        "titleEn": "Straightforward Water Testing & No-Pressure Quotes",
        "titleRu": "Понятный анализ воды и фиксированная смета без давления",
        "descEn": "You get clear water-test numbers, straightforward equipment options, and a written price before installation—never high-pressure sales tactics.",
        "descRu": "Вы получаете реальные показатели воды, понятные варианты оборудования и точную цену до монтажа — без навязывания лишних ступеней.",
    },
    {
        "key": "clean_install",
        "keywords": ["clean install", "neat", "tidy", "workmanship", "plumbing", "garage", "basement", "copper", "pex", "spotless", "cleaned up", "left no mess", "professional install"],
        "badgeEn": "Clean Installation",
        "badgeRu": "Аккуратный монтаж",
        "titleEn": "Neat Plumbing Routing & Spotless Cleanup",
        "titleRu": "Аккуратная обвязка труб и чистая уборка после монтажа",
        "descEn": "Tanks, bypass valves, and drain lines are plumbed cleanly against the wall with tidy pipework, full pressure testing, and zero mess left behind.",
        "descRu": "Колонны, байпас и дренаж монтируются компактно и ровно, с проверкой герметичности и полной уборкой рабочего места.",
    },
    {
        "key": "fast_response",
        "keywords": ["same day", "next day", "emergency", "quick", "quickly", "fast", "prompt", "responsive", "right away", "within hours", "hurricane", "no water", "24/7", "weekend"],
        "badgeEn": "Fast Response",
        "badgeRu": "Быстрый выезд",
        "titleEn": "Rapid Scheduling When Water Issues Can't Wait",
        "titleRu": "Оперативный выезд при срочных проблемах с водой",
        "descEn": "When a pump fails, pressure drops, or a softener locks up, you reach a real local technician quickly instead of waiting days for a call center.",
        "descRu": "При падении давления, поломке насоса или отказе умягчителя вы напрямую связываетесь с местным мастером без многодневного ожидания.",
    },
    {
        "key": "repair_first",
        "keywords": ["repair", "fixed", "fix", "saved us", "didn't try to sell", "rebuild", "valve", "existing", "old softener", "well pump", "pressure tank", "troubleshoot"],
        "badgeEn": "Repair First",
        "badgeRu": "Честная диагностика",
        "titleEn": "Honest Diagnostics Before Recommending Replacement",
        "titleRu": "Ремонт там, где он разумен — без навязывания замены",
        "descEn": "Existing softeners, valves, and well pumps are thoroughly diagnosed first—if a targeted repair or part replacement solves the issue, that's what gets recommended.",
        "descRu": "Сначала проводится точная диагностика текущей системы или насоса — если проблему решает ремонт или замена узла, новую установку не навязывают.",
    },
    {
        "key": "contaminant_testing",
        "keywords": ["arsenic", "pfas", "lead", "radon", "lab", "water test", "tested", "testing", "well water", "contaminant", "safe water", "healthy water"],
        "badgeEn": "Water Chemistry",
        "badgeRu": "Точный анализ",
        "titleEn": "Targeted Filtration Backed by Real Water Chemistry",
        "titleRu": "Подбор фильтрации строго по лабораторному составу воды",
        "descEn": "Every recommendation starts with measuring hardness, iron, arsenic, PFAS, or chlorine levels so the system targets the exact contaminants in your supply.",
        "descRu": "Подбор начинается с реального замера жёсткости, железа, мышьяка, PFAS или хлора, чтобы система решала именно задачи вашей воды.",
    },
    {
        "key": "low_maintenance",
        "keywords": ["no maintenance", "maintenance free", "low maintenance", "salt-free", "salt free", "easy process", "simple", "hassle free", "hassle-free", "under-counter"],
        "badgeEn": "Simple Ownership",
        "badgeRu": "Простота ухода",
        "titleEn": "Low-Maintenance Systems Built for Everyday Convenience",
        "titleRu": "Удобные в эксплуатации системы с минимальным уходом",
        "descEn": "Systems are configured for straightforward day-to-day operation with clear care instructions, easy filter access, and no complicated upkeep.",
        "descRu": "Системы настроены на простую повседневную работу с понятным регламентом и удобным доступом для планового обслуживания.",
    },
    {
        "key": "long_term_heritage",
        "keywords": ["years", "decade", "family", "local business", "since", "follow up", "follow-up", "annual", "warranty", "long time", "customers for"],
        "badgeEn": "Long-Term Support",
        "badgeRu": "Поддержка на годы",
        "titleEn": "Established Local Support Long After Installation",
        "titleRu": "Локальная поддержка и сопровождение после установки",
        "descEn": "Homeowners come back year after year for annual checkups, filter replacements, and straightforward advice from a team that stands behind its work.",
        "descRu": "Клиенты обращаются годами за ежегодным обслуживанием, заменой картриджей и поддержкой от команды, которая отвечает за свою работу.",
    },
    {
        "key": "store_cleanliness",
        "keywords": ["alkaline water", "5 gallon", "5-gallon", "water refill", "cleanliness", "clean store", "bottled water", "water store"],
        "badgeEn": "Clean & Fresh",
        "badgeRu": "Чистота и вкус",
        "titleEn": "Spotless Refill Station & Consistent Water Taste",
        "titleRu": "Безупречная чистота станции и стабильный вкус воды",
        "descEn": "Sanitized refill spigots, monitored RO and alkaline stages, and helpful local staff make routine 5-gallon water refills quick and dependable.",
        "descRu": "Чистые узлы розлива, контроль параметров RO и щелочной воды и внимательный персонал делают регулярное пополнение воды быстрым и удобным.",
    },
    {
        "key": "reliable_service",
        "keywords": ["on time", "punctual", "communication", "friendly", "helpful", "salt", "delivery", "maintenance", "knowledgeable", "explained", "questions"],
        "badgeEn": "Reliable Team",
        "badgeRu": "Сервис и сроки",
        "titleEn": "Punctual Technicians Who Explain Every Step",
        "titleRu": "Пунктуальные мастера и понятные объяснения на каждом этапе",
        "descEn": "Technicians arrive on schedule, walk you through how the system operates, and stay reachable for salt delivery, filter changes, and routine service.",
        "descRu": "Мастера приезжают вовремя, подробно показывают работу системы и остаются на связи для доставки соли и планового сервиса.",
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


def extract_owner_name(company_name: str, reviews: List[Dict[str, Any]], city: str = "") -> Optional[str]:
    strong: Counter = Counter()
    mentions: Counter = Counter()
    skip_words = {w.lower() for w in re.findall(r"[A-Za-z]+", f"{company_name} {city}")}
    # Avoid false positives from common words that happen to be first names
    skip_words |= {"will", "bill", "mark", "may", "pat", "ray", "sue", "don", "art", "grant", "hunter", "lee"}
    for r in reviews:
        txt = r.get("text") or ""
        resp = r.get("ownerResponse") or r.get("owner_response") or ""
        for m in re.finditer(r"\b(?:owner|tech|technician|plumber|installer|rep)\s+([A-Z][a-z]{2,12})\b", txt):
            cand = m.group(1)
            if cand.lower() in COMMON_FIRST_NAMES and cand.lower() not in skip_words:
                strong[cand] += 4
        for m in re.finditer(
            r"\b([A-Z][a-z]{2,12})\s+(?:is the owner|owns|came out|installed|tested|was great|was amazing|"
            r"did a great|helped us|took the time|answered|explained|arrived|fixed|repaired|replaced|serviced)\b",
            txt,
        ):
            cand = m.group(1)
            if cand.lower() in COMMON_FIRST_NAMES and cand.lower() not in skip_words:
                strong[cand] += 2
        for m in re.finditer(r"\b([A-Z][a-z]{2,12})\b", txt):
            cand = m.group(1)
            if cand.lower() in COMMON_FIRST_NAMES and cand.lower() not in skip_words:
                mentions[cand] += 1
        for m in re.finditer(r"(?:[-–—]|Thanks,?)\s+([A-Z][a-z]{2,12})\s*$", resp.strip()):
            cand = m.group(1)
            if cand.lower() in COMMON_FIRST_NAMES and cand.lower() not in skip_words:
                strong[cand] += 5
    # Merge nickname Dave -> David when David is also present
    if mentions["David"] and mentions["Dave"]:
        mentions["David"] += mentions["Dave"]
        strong["David"] += strong["Dave"]
        mentions["Dave"] = 0
        strong["Dave"] = 0
    combined: Counter = Counter()
    for name in set(strong) | set(mentions):
        if strong[name] >= 2 or mentions[name] >= 5:
            combined[name] = strong[name] * 2 + mentions[name]
    if combined:
        top_name, score = combined.most_common(1)[0]
        if score >= 6:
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


def detect_services(
    name: str,
    category: str,
    reviews: List[Dict[str, Any]],
    topics: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    topic_txt = " ".join((t.get("topic") or "") for t in (topics or []))
    blob = f"{name} {category} {topic_txt} " + " ".join((r.get("text") or "") for r in reviews)
    low = blob.lower()
    # Count weighted occurrences across reviews + topics + name/category
    found = []
    for svc in SERVICES_CATALOG:
        review_hits = 0
        ev_author = ""
        for r in reviews:
            rt = (r.get("text") or "").lower()
            if any(re.search(r"\b" + re.escape(p.strip()) + r"\b", rt) for p in svc["patterns"]):
                review_hits += 1
                if not ev_author:
                    ev_author = r.get("author") or ""
        topic_hits = sum(
            int(t.get("count") or 1)
            for t in (topics or [])
            if any(re.search(r"\b" + re.escape(p.strip()) + r"\b", (t.get("topic") or "").lower()) for p in svc["patterns"])
        )
        name_hits = 3 if any(re.search(r"\b" + re.escape(p.strip()) + r"\b", f"{name} {category}".lower()) for p in svc["patterns"]) else 0
        # Require stronger evidence for specialty services so they only appear when truly offered
        min_req = 2 if svc["key"] in ("uv_sterilization", "water_heater_plumbing", "arsenic_pfas", "water_refill_store") else 1
        total_score = review_hits + topic_hits + name_hits
        if svc["key"] == "water_refill_store" and "store" not in name.lower() and "ecowater" not in name.lower():
            continue
        if total_score >= min_req and (review_hits >= 1 or topic_hits >= 2 or name_hits >= 3):
            found.append({
                "key": svc["key"],
                "titleEn": svc["titleEn"],
                "titleRu": svc["titleRu"],
                "descEn": svc["descEn"],
                "descRu": svc["descRu"],
                "specEn": svc["specEn"],
                "specRu": svc["specRu"],
                "evidenceAuthor": ev_author,
                "_hits": total_score,
            })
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
    # Keep top 4 most evidenced services, then sort by catalog order
    found.sort(key=lambda x: (-x["_hits"], [s["key"] for s in SERVICES_CATALOG].index(x["key"])))
    top = found[:4]
    order = {s["key"]: i for i, s in enumerate(SERVICES_CATALOG)}
    top.sort(key=lambda x: order[x["key"]])
    for s in top:
        s.pop("_hits", None)
    return top


def build_equipment(
    name: str,
    services: List[Dict[str, Any]],
    reviews: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    svcs = [s["key"] for s in services]
    blob = f"{name} " + " ".join((r.get("text") or "") for r in reviews)
    low = blob.lower()
    eq = []
    # Prioritize specialized equipment matching this company's actual profile
    priority_order = [
        "water_refill_store",
        "well_pumps",
        "arsenic_pfas",
        "uv_sterilization",
        "water_softener",
        "whole_house_filtration",
        "reverse_osmosis",
        "iron_sulfur",
        "water_heater_plumbing",
        "salt_delivery",
    ]
    for k in priority_order:
        if k in svcs and k in EQUIPMENT_CATALOG:
            item = dict(EQUIPMENT_CATALOG[k])
            item["pointsEn"] = list(item["pointsEn"])
            item["pointsRu"] = list(item["pointsRu"])
            # Customize equipment titles/notes ONLY when brand/system is explicitly verified in profile/reviews
            if k == "water_softener":
                if "ecowater" in low:
                    item["titleEn"] = "EcoWater Metered Water Softening Systems"
                    item["titleRu"] = "Системы умягчения EcoWater с расходомером"
                elif "hague" in low:
                    item["titleEn"] = "Hague Quality Water Softening Systems"
                    item["titleRu"] = "Системы умягчения Hague Quality Water"
                elif "pursanova" in low:
                    item["titleEn"] = "Pursanova Whole-Home Conditioning Systems"
                    item["titleRu"] = "Системы водоподготовки Pursanova на весь дом"
                elif "ge " in low or "ge water" in low:
                    item["pointsEn"][-1] = "Diagnostics & repair across residential softener brands including GE"
                    item["pointsRu"][-1] = "Диагностика и ремонт бытовых умягчителей, включая GE"
            elif k == "whole_house_filtration":
                if "pursanova" in low:
                    item["titleEn"] = "Pursanova Multi-Stage Whole-House Filtration"
                    item["titleRu"] = "Многоступенчатая очистка Pursanova на весь дом"
                elif "no maintenance" in low or "maintenance free" in low:
                    item["titleEn"] = "Low-Maintenance Whole-House Filtration Tanks"
                    item["titleRu"] = "Магистральные фильтры с минимальным обслуживанием"
            eq.append(item)
    return eq[:3]


def build_headline_and_sub(
    name: str,
    city: str,
    state: str,
    state_ru: str,
    services: List[Dict[str, Any]],
    gm1_entry: Dict[str, Any],
    reviews: List[Dict[str, Any]],
) -> Dict[str, str]:
    svcs = [s["key"] for s in services]
    low_name = name.lower()
    low_all = f"{name} " + " ".join((r.get("text") or "") for r in reviews[:15]).lower()
    hours_raw = gm1_entry.get("hours") or {}
    is_24_7 = bool(hours_raw.get("is_24_7"))
    meta = (gm1_entry.get("signals") or {}).get("meta") or {}
    est_year = meta.get("established_year")
    roc_match = re.search(r"\bROC\s*#?(\d+)\b", name, re.I)

    # Distinct, company-specific headlines based on actual Google Maps specialization
    if "water_refill_store" in svcs and ("store" in low_name or "alkaline" in low_all):
        h_en = f"Purified & Alkaline Drinking Water in {city}, {state}"
        h_ru = f"Очищенная и щелочная питьевая вода в {city}, {state_ru}"
        sub_en = (
            f"Neighborhood water purification store in {city} offering crisp reverse osmosis and alkaline water refills, "
            f"purified ice, and home drinking-water support."
        )
        sub_ru = (
            f"Локальная станция очистки и розлива воды в {city}, {state_ru}: осмотическая и щелочная питьевая вода, "
            f"очищенный лёд и решения для дома."
        )
    elif "well_pumps" in svcs and "well" in (gm1_entry.get("primary_category") or "").lower():
        h_en = f"Well Pump Repair, Irrigation & Water Systems in {city}, {state}"
        h_ru = f"Скважинные насосы, полив и водоподготовка в {city}, {state_ru}"
        sub_en = (
            f"Well pump troubleshooting, pressure tank replacement, irrigation line service, and residential water treatment "
            f"across {city}, {state} with straightforward upfront pricing."
        )
        sub_ru = (
            f"Ремонт скважинных насосов, замена гидроаккумуляторов, сервис полива и очистка воды в {city}, {state_ru} "
            f"с понятной сметой до начала работ."
        )
    elif "arsenic_pfas" in svcs and "arsenic" in low_all:
        h_en = f"Arsenic, Iron & Well Water Filtration in {city}, {state}"
        h_ru = f"Удаление мышьяка, железа и очистка скважин в {city}, {state_ru}"
        sub_en = (
            f"On-site water testing, arsenic and iron removal, and whole-house softening across {city}, {state}—sized "
            f"directly from your water chemistry."
        )
        sub_ru = (
            f"Анализ воды, удаление мышьяка и железа и умягчение воды на весь дом в {city}, {state_ru} — подбор "
            f"строго по фактическому составу воды."
        )
    elif "arsenic_pfas" in svcs and ("pfas" in low_all or "lead" in low_all):
        h_en = f"Whole-House PFAS, Lead & RO Filtration in {city}, {state}"
        h_ru = f"Очистка воды от PFAS, свинца и обратный осмос в {city}, {state_ru}"
        sub_en = (
            f"Custom whole-home filtration and reverse osmosis setups targeting chlorine, iron, lead, and PFAS "
            f"for {city}, {state} homeowners."
        )
        sub_ru = (
            f"Индивидуальные системы магистральной очистки и обратного осмоса от хлора, железа, свинца и PFAS "
            f"для домов в {city}, {state_ru}."
        )
    elif is_24_7 and "well_pumps" in svcs:
        h_en = f"24/7 Water Treatment & Pump Service in {city}, {state}"
        h_ru = f"Круглосуточный сервис водоочистки и насосов в {city}, {state_ru}"
        sub_en = (
            f"Round-the-clock diagnostics for reverse osmosis units, pressure tanks, well pumps, and sulfur-water filtration "
            f"throughout {city}, {state}."
        )
        sub_ru = (
            f"Круглосуточный выезд по системам обратного осмоса, гидроаккумуляторам, насосам и очистке от сероводорода "
            f"в {city}, {state_ru}."
        )
    elif est_year:
        h_en = f"Water Softener Repair & Conditioning in {city}, {state} Since {est_year}"
        h_ru = f"Умягчение и ремонт систем водоподготовки в {city}, {state_ru} с {est_year} года"
        sub_en = (
            f"Serving {city} homes since {est_year} with honest softener repair, whole-house conditioning, iron removal, "
            f"and scheduled salt delivery."
        )
        sub_ru = (
            f"С {est_year} года помогаем домам в {city}, {state_ru}: честный ремонт умягчителей, магистральная очистка "
            f"от железа и регулярная доставка соли."
        )
    elif roc_match:
        roc_num = roc_match.group(1)
        h_en = f"Licensed Water Softeners & RO Systems in {city}, {state}"
        h_ru = f"Умягчение воды, осмос и бойлеры в {city}, {state_ru}"
        sub_en = (
            f"Licensed water treatment (ROC #{roc_num}) handling whole-home softeners, under-sink reverse osmosis, "
            f"water heaters, and annual servicing across {city}, {state}."
        )
        sub_ru = (
            f"Лицензированный монтаж (ROC #{roc_num}) систем умягчения, обратного осмоса, водонагревателей "
            f"и ежегодное обслуживание в {city}, {state_ru}."
        )
    elif "ecowater" in low_name:
        h_en = f"EcoWater Softeners, Filtration & Water Refills in {city}, {state}"
        h_ru = f"Системы EcoWater, фильтрация и розлив воды в {city}, {state_ru}"
        sub_en = (
            f"Whole-house water softeners, drinking-water systems, 5-gallon water refills, and local salt delivery "
            f"for {city}, {state} households."
        )
        sub_ru = (
            f"Умягчители EcoWater, питьевые фильтры, розлив 5-галлонных бутылей и локальная доставка соли "
            f"в {city}, {state_ru}."
        )
    elif "hague" in low_name:
        h_en = f"Hague Whole-Home Softeners & RO Systems in {city}, {state}"
        h_ru = f"Системы умягчения Hague и обратный осмос в {city}, {state_ru}"
        sub_en = (
            f"Whole-house Hague water conditioning and under-sink reverse osmosis tailored for hard municipal and well water "
            f"across {city}, {state}."
        )
        sub_ru = (
            f"Системы умягчения Hague на весь дом и обратный осмос для жёсткой городской и скважинной воды "
            f"в {city}, {state_ru}."
        )
    elif "pursanova" in low_name:
        h_en = f"Whole-Home Water Filtration Systems in {city}, {state}"
        h_ru = f"Магистральные системы фильтрации воды в {city}, {state_ru}"
        sub_en = (
            f"Clean-tasting whole-house water filtration and straightforward installation for {city}, {state} homes—"
            f"explained clearly from water test to final walkthrough."
        )
        sub_ru = (
            f"Магистральная очистка воды на весь дом в {city}, {state_ru} с понятным подбором, аккуратной установкой "
            f"и поддержкой после запуска."
        )
    elif "no maintenance" in low_all or "under-counter" in low_all:
        h_en = f"Low-Maintenance Whole-House Filtration in {city}, {state}"
        h_ru = f"Магистральная фильтрация с минимальным уходом в {city}, {state_ru}"
        sub_en = (
            f"Whole-home and under-counter water filtration for cleaner shower and drinking water across {city}, {state}—"
            f"with clear pricing and zero sales pressure."
        )
        sub_ru = (
            f"Магистральные и подмоечные фильтры для чистой питьевой и душевой воды в {city}, {state_ru} — "
            f"честный подбор без навязчивых продаж."
        )
    elif "well_pumps" in svcs and "water_softener" in svcs:
        h_en = f"Well Water Softeners, Pressure Tanks & RO in {city}, {state}"
        h_ru = f"Умягчение скважинной воды, баки и осмос в {city}, {state_ru}"
        sub_en = (
            f"Complete residential water treatment in {city}, {state}: softener installs, iron and sulfur removal, "
            f"pressure tank replacements, and fast service calls."
        )
        sub_ru = (
            f"Комплексная водоподготовка в {city}, {state_ru}: установка умягчителей, обезжелезивание, "
            f"замена гидроаккумуляторов и оперативный сервис."
        )
    elif "uv_sterilization" in svcs:
        h_en = f"Whole-House Softeners, UV & Well Filtration in {city}, {state}"
        h_ru = f"Умягчители, УФ-очистка и фильтры для скважин в {city}, {state_ru}"
        sub_en = (
            f"Water testing, sediment and carbon filtration, UV disinfection, and softener installations across {city}, {state} "
            f"with clean workmanship."
        )
        sub_ru = (
            f"Анализ воды, угольная и механическая фильтрация, УФ-обеззараживание и умягчение в {city}, {state_ru} "
            f"с аккуратным монтажом."
        )
    elif "water_softener" in svcs and "reverse_osmosis" in svcs:
        h_en = f"Water Softener & Reverse Osmosis Service in {city}, {state}"
        h_ru = f"Умягчители воды и обратный осмос в {city}, {state_ru}"
        sub_en = (
            f"Residential water softener installation, repair, and under-sink reverse osmosis across {city}, {state} "
            f"with attentive follow-up support."
        )
        sub_ru = (
            f"Установка и ремонт умягчителей воды и систем обратного осмоса в {city}, {state_ru} "
            f"с внимательным сопровождением после монтажа."
        )
    else:
        first_en = services[0]["titleEn"]
        first_ru = services[0]["titleRu"]
        svc_short_en = ", ".join(s["titleEn"].lower() for s in services[:2])
        svc_short_ru = ", ".join(s["titleRu"].lower() for s in services[:2])
        h_en = f"{first_en} in {city}, {state}"
        h_ru = f"{first_ru} в {city}, {state_ru}"
        sub_en = f"Local specialists handling {svc_short_en} across {city}, {state} with upfront written pricing."
        sub_ru = f"Локальная команда по водоподготовке в {city}, {state_ru}: {svc_short_ru} с понятной сметой до монтажа."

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


DAY_RU = {
    "Monday": "Понедельник",
    "Tuesday": "Вторник",
    "Wednesday": "Среда",
    "Thursday": "Четверг",
    "Friday": "Пятница",
    "Saturday": "Суббота",
    "Sunday": "Воскресенье",
}

TOPIC_STOPWORDS = {
    "system", "house", "home", "small space", "employees", "questions", "installation", "water",
    "service", "company", "business", "experience", "job", "work", "time", "guy", "staff",
}

TOPIC_RU_MAP = {
    "water softener installation": "Установка умягчителей",
    "water softener repair": "Ремонт умягчителей",
    "water softener expertise": "Экспертиза по умягчителям",
    "osmosis system installation": "Монтаж обратного осмоса",
    "reverse osmosis": "Обратный осмос",
    "reverse osmosis system": "Системы обратного осмоса",
    "ro system installation": "Установка систем RO",
    "water filter system": "Системы фильтрации",
    "water filtration system": "Магистральная фильтрация",
    "water filtration": "Очистка воды",
    "water filters": "Фильтры для воды",
    "water filter": "Фильтрация воды",
    "whole house filter": "Фильтр на весь дом",
    "under-counter system": "Фильтр под мойку",
    "sediment filter installation": "Механические фильтры",
    "filter installation": "Монтаж фильтров",
    "filter replacement": "Замена картриджей",
    "water pressure": "Напор воды",
    "pressure tank replacement": "Замена гидроаккумулятора",
    "pump replacement": "Замена насосов",
    "water pump repair": "Ремонт водяных насосов",
    "well pump issues": "Скважинные насосы",
    "burst pipe repair": "Ремонт прорывов труб",
    "pipe replacement": "Замена труб",
    "water heater installation": "Монтаж водонагревателей",
    "irrigation": "Системы полива",
    "arsenic removal": "Удаление мышьяка",
    "water testing": "Анализ воды",
    "water quality": "Качество воды",
    "clean water": "Чистая вода",
    "soft water": "Мягкая вода",
    "healthy water": "Здоровая вода",
    "pure and safe water": "Чистая и безопасная вода",
    "shower water": "Вода для душа",
    "drinking water": "Питьевая вода",
    "alkaline water": "Щелочная вода",
    "water taste": "Вкус воды",
    "tastes": "Отличный вкус",
    "water refills": "Розлив воды",
    "bottled water": "Бутилированная вода",
    "ice": "Очищенный лёд",
    "cleanliness": "Чистота станции",
    "fair pricing": "Честные цены",
    "affordable pricing": "Доступные цены",
    "pricing": "Прозрачная смета",
    "cost-saving": "Экономия бюджета",
    "value": "Отличная цена/качество",
    "no pressure sales": "Без навязывания",
    "no maintenance": "Минимум ухода",
    "annual servicing": "Ежегодный сервис",
    "quick installation": "Быстрый монтаж",
    "clean installation": "Аккуратный монтаж",
    "punctuality": "Пунктуальность",
    "response time": "Быстрый отклик",
    "follow-up": "Сопровождение после монтажа",
    "knowledgeable staff": "Опытные специалисты",
    "knowledgeable technician": "Грамотный мастер",
    "professional installers": "Профессиональный монтаж",
    "expert staff": "Экспертная команда",
    "friendly staff": "Вежливая команда",
    "responsive staff": "Быстрая связь",
    "responsive": "Оперативная связь",
    "caring staff": "Внимательный сервис",
    "personable staff": "Комфортное общение",
    "kind staff": "Доброжелательная команда",
    "honest staff": "Честный подход",
    "honest": "Честная работа",
    "thorough": "Тщательная работа",
    "easy process": "Простой процесс",
    "answering questions": "Подробные консультации",
    "solution-oriented": "Решение сложных задач",
    "local business": "Локальный бизнес",
    "small-business": "Локальный бизнес",
    "personalized water system": "Индивидуальный подбор",
    "great system": "Надёжное оборудование",
    "hurricane ian": "Помощь после штормов",
    "plumber": "Сантехнические работы",
}


def _translate_topic(topic: str) -> Tuple[str, str]:
    clean = re.sub(r"\s+", " ", (topic or "").strip())
    low = clean.lower()
    label_en = clean[0].upper() + clean[1:] if clean else ""
    label_ru = TOPIC_RU_MAP.get(low)
    if not label_ru:
        # Clean readable fallback
        label_ru = label_en
    return label_en, label_ru


def _format_hours_summary(hours_raw: Dict[str, Any], rows: List[Dict[str, Any]]) -> Tuple[str, str]:
    if hours_raw.get("is_24_7"):
        return "Open 24 hours · 7 days a week", "Круглосуточно 24/7 · без выходных"
    if not rows:
        return "", ""
    open_rows = [r for r in rows if not r["isClosed"]]
    if not open_rows:
        return "", ""
    # Check if Mon-Fri share same hours
    wk = [r for r in rows[:5] if not r["isClosed"]]
    sat = rows[5] if len(rows) > 5 else None
    sun = rows[6] if len(rows) > 6 else None
    if len(wk) == 5 and len({r["hoursEn"] for r in wk}) == 1:
        h = wk[0]["hoursEn"]
        if sat and not sat["isClosed"] and sun and not sun["isClosed"]:
            return f"Mon–Fri {h} · Open weekends", f"Пн–Пт {h} · Открыто в выходные"
        if sat and not sat["isClosed"]:
            return f"Mon–Fri {h} · Sat {sat['hoursEn']}", f"Пн–Пт {h} · Сб {sat['hoursEn']}"
        return f"Mon–Fri {h}", f"Пн–Пт {h}"
    first = open_rows[0]
    return f"{first['dayEn'][:3]} {first['hoursEn']} · {len(open_rows)} days/wk", f"{first['dayRu'][:2]} {first['hoursRu']} · {len(open_rows)} дн./нед."


def build_gm1_pack(
    gm1_entry: Dict[str, Any],
    services: List[Dict[str, Any]],
    more_reviews: List[Dict[str, Any]],
    used_quote_authors: set,
) -> Dict[str, Any]:
    if not gm1_entry:
        return {
            "category": "",
            "badges": [],
            "paymentsEn": [],
            "paymentsRu": [],
            "hasOnlineEstimates": False,
            "profiles": [],
            "hours": {},
            "modules": [],
            "topics": [],
            "moreReviews": more_reviews,
        }

    badges = []
    hours_raw = gm1_entry.get("hours") or {}
    sigs = gm1_entry.get("signals") or {}
    meta = sigs.get("meta") or {}

    if hours_raw.get("is_24_7"):
        badges.append({"en": "Open 24/7", "ru": "Круглосуточно 24/7"})
    elif hours_raw.get("weekend_hours"):
        badges.append({"en": "Weekend Hours", "ru": "Работа в выходные"})

    if meta.get("established_year"):
        yr = meta["established_year"]
        badges.append({"en": f"Since {yr}", "ru": f"С {yr} года"})

    about = gm1_entry.get("about") or {}
    attrs_raw = about.get("attributes") or {}
    attr_items: List[str] = []
    if isinstance(attrs_raw, dict):
        for vals in attrs_raw.values():
            if isinstance(vals, list):
                attr_items.extend(str(v) for v in vals)
    elif isinstance(attrs_raw, list):
        attr_items = [str(v) for v in attrs_raw]
    attr_low = " ".join(attr_items).lower()

    if (sigs.get("family_owned") or {}).get("enabled") or "family" in attr_low:
        badges.append({"en": "Family-Owned", "ru": "Семейная компания"})
    if (sigs.get("veteran_owned") or {}).get("enabled") or "veteran" in attr_low:
        badges.append({"en": "Veteran-Owned", "ru": "Основано ветеранами"})
    if "small business" in attr_low and len(badges) < 3:
        badges.append({"en": "Local Small Business", "ru": "Локальный бизнес"})
    if "delivery" in attr_low and len(badges) < 3:
        badges.append({"en": "Local Delivery", "ru": "Доставка на дом"})
    has_online_est = "online estimates" in attr_low or bool((sigs.get("photo_online_estimates") or {}).get("enabled"))
    if has_online_est and len(badges) < 3:
        badges.append({"en": "Quick Estimates", "ru": "Быстрый расчёт"})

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
    profs_raw = gm1_entry.get("profiles") or {}
    if isinstance(profs_raw, dict):
        for k, url in profs_raw.items():
            if url:
                profiles.append({"network": str(k).title(), "label": str(k).title(), "url": str(url)})
    elif isinstance(profs_raw, list):
        for p in profs_raw:
            if isinstance(p, dict) and p.get("url"):
                lbl = p.get("network") or p.get("name") or "Social"
                profiles.append({"network": lbl, "label": lbl, "url": p["url"]})

    # Full 7-day hours schedule
    days_map = hours_raw.get("schedule") or hours_raw.get("days") or {}
    hours_out = {}
    if isinstance(days_map, dict) and days_map:
        rows = []
        for d in ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]:
            val = days_map.get(d)
            if val:
                is_closed = "closed" in val.lower()
                val_ru = "Выходной" if is_closed else ("Круглосуточно" if "24 hours" in val.lower() else val)
                rows.append({
                    "dayEn": d,
                    "dayRu": DAY_RU.get(d, d),
                    "hoursEn": val,
                    "hoursRu": val_ru,
                    "isClosed": is_closed,
                })
        if rows:
            sum_en, sum_ru = _format_hours_summary(hours_raw, rows)
            hours_out = {
                "is247": bool(hours_raw.get("is_24_7")),
                "summaryEn": sum_en,
                "summaryRu": sum_ru,
                "rows": rows,
            }

    # Real Review Topic Chips (filtered for meaningful craft/service topics)
    topics_out = []
    for t in (gm1_entry.get("review_topics") or []):
        raw_t = (t.get("topic") or "").strip()
        cnt = int(t.get("count") or 0)
        if not raw_t or cnt < 2 or raw_t.lower() in TOPIC_STOPWORDS:
            continue
        lbl_en, lbl_ru = _translate_topic(raw_t)
        topics_out.append({
            "topic": raw_t.lower(),
            "labelEn": lbl_en,
            "labelRu": lbl_ru,
            "count": cnt,
        })
        if len(topics_out) >= 6:
            break

    # Evidence-backed Band 4.5 Operational Highlights Modules (strictly from real GM1 signals!)
    def pick_signal_quote(sig_obj: Dict[str, Any]) -> Tuple[str, str]:
        for ev in (sig_obj.get("evidence") or []):
            if isinstance(ev, dict):
                au = (ev.get("author") or "").strip()
                qt = trim_quote(ev.get("quote") or "", 135)
                if au and qt and au.lower() not in used_quote_authors:
                    used_quote_authors.add(au.lower())
                    return qt, au
        return "", ""

    modules = []
    module_specs = [
        (
            "emergency_fast",
            "Fast Turnaround", "Оперативный выезд",
            "24/7 & Rapid Service Scheduling" if hours_raw.get("is_24_7") else "Responsive Scheduling & Prompt Service",
            "Круглосуточный выезд 24/7" if hours_raw.get("is_24_7") else "Быстрая запись и оперативный выезд",
            "Direct local dispatch for water-pressure drops, softener faults, and urgent treatment needs without long call-center wait times.",
            "Прямая связь с мастером при падении давления, поломке умягчителя или срочном ремонте — без долгого ожидания.",
        ),
        (
            "property_protection",
            "Clean Workmanship", "Аккуратный монтаж",
            "Tidy Plumbing Layout & Clean Finish",
            "Аккуратная обвязка и порядок после работ",
            "Piping, bypass valves, and filtration tanks are routed neatly against the utility wall with thorough leak checks and full cleanup.",
            "Колонны, байпас и дренаж монтируются ровно и компактно, с проверкой герметичности и полной уборкой помещения.",
        ),
        (
            "warranty_licensing",
            "Backed Work", "Гарантия и надёжность",
            "Stand-Behind Warranties & Long-Term Support",
            "Гарантийная поддержка и сервис оборудования",
            "Installations and equipment come with clear warranty coverage, follow-up checks, and straightforward ongoing service.",
            "Оборудование и монтаж сопровождаются понятной гарантией, контрольными проверками и стабильной сервисной поддержкой.",
        ),
        (
            "family_owned",
            "Local Roots", "Семейный подход",
            "Family-Run Local Accountability",
            "Семейная компания с личной ответственностью",
            "You work directly with an established local team whose reputation in the community backs every installation and service call.",
            "Вы общаетесь напрямую с локальной семейной командой, которая дорожит своей репутацией в городе.",
        ),
        (
            "payment_transparency",
            "Transparent Estimates", "Прозрачная смета",
            "Clear Written Quotes Before Work Begins",
            "Понятная цена до начала монтажа",
            "Homeowners receive clear equipment options and straightforward pricing upfront—with zero surprise add-ons.",
            "Клиенты заранее получают понятные варианты комплектации и фиксированную стоимость — без скрытых доплат.",
        ),
        (
            "commercial_hoa",
            "Residential & Commercial", "Дома и коммерция",
            "Homes, Multi-Unit & Commercial Systems",
            "Решения для частных домов и бизнеса",
            "Experience sizing and maintaining filtration and softening systems for both single-family homes and commercial properties.",
            "Опыт подбора и обслуживания систем очистки и умягчения как для частных домов, так и для коммерческих объектов.",
        ),
    ]

    for sig_key, tag_en, tag_ru, title_en, title_ru, desc_en, desc_ru in module_specs:
        sig_obj = sigs.get(sig_key) or {}
        if not sig_obj.get("enabled"):
            continue
        qt, au = pick_signal_quote(sig_obj)
        modules.append({
            "tagEn": tag_en,
            "tagRu": tag_ru,
            "titleEn": title_en,
            "titleRu": title_ru,
            "descEn": desc_en,
            "descRu": desc_ru,
            "quoteText": qt,
            "quoteAuthor": au,
        })
        if len(modules) >= 3:
            break

    return {
        "category": gm1_entry.get("primary_category") or gm1_entry.get("category") or "",
        "badges": badges[:3],
        "paymentsEn": payments_en,
        "paymentsRu": payments_ru,
        "hasOnlineEstimates": has_online_est,
        "profiles": profiles,
        "hours": hours_out,
        "modules": modules,
        "topics": topics_out,
        "moreReviews": more_reviews,
    }


def select_company_pains(
    name: str,
    services: List[Dict[str, Any]],
    reviews: List[Dict[str, Any]],
    topics: List[Dict[str, Any]],
    used_authors: set,
) -> List[Dict[str, Any]]:
    svc_keys = {s["key"] for s in services}
    topic_blob = " ".join((t.get("topic") or "").lower() for t in topics)
    rev_blob = " ".join((r.get("text") or "").lower() for r in reviews[:25])

    scored = []
    for p in PAINS_CATALOG:
        k = p["key"]
        # Only allow store_cleanliness for refill stores
        if k == "store_cleanliness" and "water_refill_store" not in svc_keys:
            continue
        score = 0
        for kw in p["keywords"]:
            if kw in topic_blob:
                score += 4
            if kw in rev_blob:
                score += rev_blob.count(kw)
        # Boost signature themes matching company profile
        if k == "contaminant_testing" and ("arsenic_pfas" in svc_keys or "water_testing" in svc_keys):
            score += 8
        if k == "repair_first" and ("well_pumps" in svc_keys or "repair" in topic_blob):
            score += 7
        if k == "store_cleanliness" and "water_refill_store" in svc_keys:
            score += 12
        if k == "low_maintenance" and ("no maintenance" in topic_blob or "pursanova" in name.lower()):
            score += 10
        scored.append((score, p))

    scored.sort(key=lambda x: -x[0])
    chosen = [p for _, p in scored[:4]]

    pains_out = []
    for p in chosen:
        best_r = None
        for r in reviews:
            al = r["author"].lower()
            if al in used_authors:
                continue
            if any(kw in r["text"].lower() for kw in p["keywords"]):
                best_r = r
                break
        if best_r is None:
            for r in reviews:
                al = r["author"].lower()
                if al not in used_authors:
                    best_r = r
                    break
        if best_r:
            used_authors.add(best_r["author"].lower())
        pains_out.append({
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
    return pains_out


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

        # Index GM1 deep reviews by author so we can enrich DB reviews with owner_response and append additional deep reviews
        gm1_deep = gm1_entry.get("reviews_deep") or []
        gm1_resp_by_author: Dict[str, str] = {}
        for gr in gm1_deep:
            au = (gr.get("author_name") or "").strip().lower()
            oresp = re.sub(r"\s+", " ", (gr.get("owner_response") or "").strip())
            if au and len(oresp) >= 18:
                gm1_resp_by_author[au] = oresp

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
            if len(owner_resp) < 18 and akey in gm1_resp_by_author:
                owner_resp = gm1_resp_by_author[akey]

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

        # Merge additional verified positive reviews from GM1 deep scrape (up to 35!)
        for gr in gm1_deep:
            author = (gr.get("author_name") or "").strip()
            text = re.sub(r"\s+", " ", (gr.get("text") or "").strip())
            owner_resp = re.sub(r"\s+", " ", (gr.get("owner_response") or "").strip())
            rating = float(gr.get("rating") or 5.0)
            if not author or not is_clean_positive_review(text, rating):
                continue
            akey = author.lower()
            if akey in seen_authors:
                continue
            seen_authors.add(akey)
            clean_revs.append({
                "reviewId": (gr.get("review_id") or f"gm1_{len(clean_revs)+1}").strip(),
                "author": author,
                "rating": rating,
                "date": (gr.get("date_text") or "Recently").strip(),
                "text": text,
                "_photoCandidates": [],
                "photos": [],
                "ownerResponse": owner_resp if len(owner_resp) >= 18 else "",
            })

        # Sort reviews: photo-backed first, then richest text length (favoring ownerResponse)
        clean_revs.sort(key=lambda x: (0 if x["_photoCandidates"] else 1, 0 if x["ownerResponse"] else 1, -len(x["text"])))

        raw_leads.append((idx, slug, cd, gm1_entry, clean_revs))

    conn.close()

    # Download all review photos concurrently
    print(f"Downloading {len(photo_jobs)} review-linked photos locally...")
    dl_ok = asyncio.run(download_photos_for_leads(photo_jobs))
    ok_cnt = sum(1 for v in dl_ok.values() if v)
    print(f"Downloaded/verified {ok_cnt}/{len(photo_jobs)} review photos.")

    leads = []
    for idx, slug, cd, gm1_entry, all_clean_revs in raw_leads:
        for r in all_clean_revs:
            r["photos"] = [web_url for web_url, fs_path in r.pop("_photoCandidates") if dl_ok.get(fs_path)]

        # Re-sort so confirmed-photo reviews are first for Spotlight
        all_clean_revs.sort(key=lambda x: (0 if x["photos"] else 1, 0 if x["ownerResponse"] else 1, -len(x["text"])))

        state = (cd.get("state") or "FL").strip().upper()
        city = (cd.get("city") or "").strip()
        state_ru = STATE_RU.get(state, state)
        tz_code, tz_rank, tz_iana, tz_offset = STATE_TZ.get(state, ("ET", 1, "America/New_York", "UTC-5"))
        phone_pretty, phone_e164 = format_us_phone(cd.get("phone") or "")
        w_status = cd.get("website_status_type") or "no_website"
        w_en, w_ru = website_issue_labels(w_status)
        cat = gm1_entry.get("primary_category") or gm1_entry.get("category") or "Water softening equipment supplier"
        raw_topics = gm1_entry.get("review_topics") or []

        owner_name = extract_owner_name(cd["name"], all_clean_revs, city=city)
        services = detect_services(cd["name"], cat, all_clean_revs, topics=raw_topics)
        equipment = build_equipment(cd["name"], services, all_clean_revs)
        offer = build_headline_and_sub(
            cd["name"], city, state, state_ru, services, gm1_entry, all_clean_revs,
        )

        # Zero-Duplication quote allocation across Hero, Spotlight, Standards, Highlights, and MoreReviews
        primary_revs = all_clean_revs[:6]
        spotlight_author = primary_revs[0]["author"].lower() if primary_revs else ""
        hero_rev = None
        for r in all_clean_revs[1:]:
            if r["author"].lower() != spotlight_author and 75 <= len(r["text"]) <= 340:
                hero_rev = r
                break
        if hero_rev is None:
            for r in all_clean_revs[1:]:
                if r["author"].lower() != spotlight_author:
                    hero_rev = r
                    break
        if hero_rev is None and primary_revs:
            hero_rev = primary_revs[0]

        hero_quote = {
            "author": hero_rev["author"] if hero_rev else "",
            "text": trim_quote(hero_rev["text"], 165) if hero_rev else "",
        } if hero_rev else None

        # Ensure primary_revs contains up to 5 displayed reviews (Spotlight + 4 cards, excluding hero_rev when plenty exist)
        displayed_revs = []
        if primary_revs:
            displayed_revs.append(primary_revs[0])
        for r in all_clean_revs[1:]:
            if len(displayed_revs) >= 5:
                break
            if hero_rev and r["author"].lower() == hero_rev["author"].lower() and len(all_clean_revs) >= 7:
                continue
            displayed_revs.append(r)

        displayed_authors = {r["author"].lower() for r in displayed_revs}
        more_reviews = []
        for r in all_clean_revs:
            al = r["author"].lower()
            if al in displayed_authors:
                continue
            if hero_rev and al == hero_rev["author"].lower():
                continue
            more_reviews.append(r)
            if len(more_reviews) >= 6:
                break

        used_quote_authors = set()
        if hero_quote and len(all_clean_revs) >= 3:
            used_quote_authors.add(hero_quote["author"].lower())

        pains = select_company_pains(cd["name"], services, all_clean_revs, raw_topics, used_quote_authors)
        total_rev_photos = sum(len(r["photos"]) for r in displayed_revs)
        gm1_pack = build_gm1_pack(gm1_entry, services, more_reviews, used_quote_authors)

        # Prefer full address from GM1 if richer than DB
        best_addr = (gm1_entry.get("address") or cd.get("address") or f"{city}, {state}").strip()
        if len(cd.get("address") or "") > len(best_addr):
            best_addr = (cd.get("address") or "").strip()

        lead_obj = {
            "id": idx,
            "dbId": cd["id"],
            "slug": slug,
            "name": cd["name"],
            "spokenName": clean_spoken_name(cd["name"]),
            "city": city,
            "state": state,
            "stateRu": state_ru,
            "address": best_addr,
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
            "reviews": displayed_revs,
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
