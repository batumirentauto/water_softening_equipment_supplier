"""
NLP & Review Analyzer for Contractor Filtering (Water Softening Equipment Supplier):
1. Average Ticket Filter (>= $1500, configured via config.filters.min_avg_ticket_usd):
   - Extracts explicit price mentions ($2,200, $3,800, $5k, etc.)
   - Evaluates project scope keywords (whole-house water softener, whole-home filtration,
     reverse osmosis system, iron/sulfur removal, carbon tank, UV sterilization, brine/resin replacement)
   - Calculates estimated average ticket and pass/fail flag.
2. Team vs Solo Contractor Filter:
   - Distinguishes multi-person installation/service crews & established water treatment companies from solo 1-man handymen
   - Detects installers, service techs, delivery drivers, office staff, trucks, vans vs "he came alone", "one man show".
"""

import re
from typing import List, Dict, Any
from config import filters


# Price extraction patterns
PRICE_PATTERNS = [
    r'\$\s?([0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{2})?)',           # $2,500 or $2500
    r'\b([0-9]{1,3}(?:,[0-9]{3})*)\s?(?:dollars|bucks)\b',        # 2500 dollars
    r'\$\s?([0-9]+(?:\.[0-9]+)?)\s?[kK]\b',                       # $3.5k, $5k
    r'\b([0-9]+(?:\.[0-9]+)?)\s?[kK]\s?(?:dollars|bucks)?\b',     # 3k, 5k dollars
]

# Keywords that indicate full-scope whole-house water softening, filtration & RO installs (>= $1,500 - $8,500+)
HIGH_TICKET_KEYWORDS = [
    "water softener", "new softener", "installed a softener", "installed our softener",
    "whole house", "whole-house", "whole home", "whole-home",
    "water filtration", "filtration system", "purification system", "water treatment system",
    "water conditioner", "water conditioning", "conditioning system",
    "reverse osmosis", "ro system", "ro unit", "drinking water system",
    "iron filter", "iron removal", "sulfur removal", "carbon filter", "carbon tank",
    "uv light", "uv system", "uv sterilizer", "ultraviolet",
    "brine tank", "resin tank", "resin replacement", "rebed", "control valve",
    "clack", "fleck", "pentair", "kinetico", "hague", "hellenbrand", "waterright",
    "hard water", "soft water", "well water system", "commercial softener",
    "dechlorinator", "descaler", "sediment filter", "installed the system", "installed our system"
]

# Keywords that indicate low-ticket minor services (< $500) or non-target services
LOW_TICKET_KEYWORDS = [
    "gutter cleaning", "handyman quick fix", "pressure washing", "power washing",
    "painted walls", "drywall patch", "small paint job", "caulking",
    "lawn mowing", "mowed my lawn", "weekly mowing", "leaf cleanup", "weed pulling",
    "tree trimming", "stump grinding",
    "unclogged drain", "drain cleaning", "clogged toilet", "faucet repair", "garbage disposal",
    "changed an outlet", "replaced a switch", "ceiling fan install", "light fixture",
    "towed my car", "towing service", "roadside assistance",
    "residential moving", "apartment move", "furniture moving", "moved my couch",
    "carpet cleaning", "window washing", "pest control", "locksmith",
    "5 gallon jug", "water cooler", "refill my jugs", "vending machine",
    "sprinkler head", "small leak", "minor repair"
]

# Keywords indicating an organized water treatment company / multi-person installation & service crew
TEAM_KEYWORDS = [
    r'\bcrew\b', r'\bcrews\b', r'\bteam\b', r'\bteams\b',
    r'\binstall crew\b', r'\binstallation crew\b', r'\bservice crew\b',
    r'\binstallers\b', r'\btechnicians\b', r'\btechs\b', r'\bspecialists\b',
    r'\bdrivers\b', r'\bdelivery driver\b', r'\bsales rep\b',
    r'\bstaff\b', r'\boffice staff\b', r'\boffice\b', r'\bproject manager\b',
    r'\bcoordinator\b', r'\breceptionist\b', r'\bscheduler\b', r'\bdispatch\b',
    r'\bthe guys\b', r'\bguys\b', r'\btwo guys\b', r'\btwo men\b', r'\bthree men\b',
    r'\b3 men\b', r'\b4 men\b', r'\bworkers\b', r'\bforeman\b', r'\bsupervisor\b',
    r'\bwhole crew\b', r'\bthe crew arrived\b', r'\bthe crew was\b', r'\bthe team was\b',
    r'\bthey worked\b', r'\bthey arrived\b', r'\bthey came out\b', r'\bthey tested\b',
    r'\bthey delivered\b', r'\bthey installed\b', r'\bthey replaced\b', r'\bgroup of guys\b',
    r'\beveryone there\b', r'\btrucks\b', r'\bvans\b', r'\bcompany\b'
]

# Keywords indicating a single solo handyman / one-man band
SOLO_KEYWORDS = [
    r'\bby himself\b', r'\bworked alone\b', r'\bone man show\b',
    r'\bjust him\b', r'\bonly him\b', r'\bhe came alone\b',
    r'\bhe worked alone\b', r'\bhe did it all himself\b',
    r'\bone man operation\b', r'\bsolo contractor\b', r'\bjust one guy\b'
]


def extract_prices_from_text(text: str) -> List[float]:
    """Extracts dollar amounts mentioned in a review text."""
    if not text:
        return []
    prices = []

    # Pattern for $X, $XX, $XXX, $X,XXX, $XXXXX (with optional cents)
    matches_num = re.findall(r'\$\s?([0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{2})?|\b[0-9]{2,6}(?:\.[0-9]{2})?)\b', text)
    for m in matches_num:
        try:
            val = float(m.replace(',', ''))
            if 50 <= val <= 250000:
                prices.append(val)
        except ValueError:
            pass

    # Pattern for $Xk or $X.Xk (e.g. $3.5k, $6k)
    matches_k = re.findall(r'\$\s?([0-9]+(?:\.[0-9]+)?)\s?[kK]\b', text)
    for m in matches_k:
        try:
            val = float(m) * 1000.0
            if 500 <= val <= 250000:
                prices.append(val)
        except ValueError:
            pass

    return list(set(prices))


def analyze_company_reviews(reviews: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Analyzes all reviews for a water softening/filtration contractor to evaluate:
    1. Average ticket estimate (>= filters.min_avg_ticket_usd, default $1500)
    2. Team vs Solo classification
    """
    all_extracted_prices = []
    high_ticket_mentions = 0
    low_ticket_mentions = 0
    team_signals_count = 0
    solo_signals_count = 0
    sample_team_quotes = []
    sample_price_quotes = []

    total_reviews = len(reviews)
    if total_reviews == 0:
        return {
            "estimated_avg_ticket": 0,
            "passed_ticket_filter": False,
            "extracted_prices": [],
            "avg_explicit_price": 0,
            "is_team": False,
            "team_confidence": 0.0,
            "team_mentions_count": 0,
            "solo_mentions_count": 0,
            "sample_team_quotes": [],
            "sample_price_quotes": [],
            "summary_reason": "No reviews available"
        }

    for rev in reviews:
        text = rev.get("text", "") or ""
        lower_text = text.lower()
        if not lower_text:
            continue

        # 1. Price analysis
        prices = extract_prices_from_text(text)
        if prices:
            all_extracted_prices.extend(prices)
            sample_price_quotes.append(f"${int(prices[0])}: '{text[:120]}...'")

        for kw in HIGH_TICKET_KEYWORDS:
            if kw in lower_text:
                high_ticket_mentions += 1
                break

        for kw in LOW_TICKET_KEYWORDS:
            if kw in lower_text:
                low_ticket_mentions += 1
                break

        # 2. Team vs Solo analysis
        has_team = False
        for pattern in TEAM_KEYWORDS:
            if re.search(pattern, lower_text):
                team_signals_count += 1
                has_team = True
                if len(sample_team_quotes) < 3:
                    snippet = text.strip().replace("\n", " ")
                    if len(snippet) > 150:
                        snippet = snippet[:150] + "..."
                    sample_team_quotes.append(snippet)
                break

        if not has_team:
            for pattern in SOLO_KEYWORDS:
                if re.search(pattern, lower_text):
                    solo_signals_count += 1
                    break

    # Calculate average ticket
    # Whole-house water softener + carbon/iron filtration + RO typically $1,800-$6,500+
    if all_extracted_prices:
        avg_explicit_price = sum(all_extracted_prices) / len(all_extracted_prices)
        estimated_avg_ticket = avg_explicit_price
    else:
        avg_explicit_price = 0
        scope_ratio = high_ticket_mentions / max(1, (high_ticket_mentions + low_ticket_mentions))
        if scope_ratio >= 0.7 and high_ticket_mentions >= 3:
            estimated_avg_ticket = 4200.0
        elif scope_ratio >= 0.5 or high_ticket_mentions >= 2:
            estimated_avg_ticket = 2800.0
        elif high_ticket_mentions >= 1:
            estimated_avg_ticket = 2000.0
        elif low_ticket_mentions > high_ticket_mentions:
            estimated_avg_ticket = 450.0
        else:
            estimated_avg_ticket = 1800.0

    passed_ticket_filter = estimated_avg_ticket >= filters.min_avg_ticket_usd

    # Team vs Solo decision
    is_team = False
    team_confidence = 0.0

    if team_signals_count >= 2 and team_signals_count >= solo_signals_count * 2:
        is_team = True
        team_confidence = min(1.0, 0.5 + (team_signals_count / 10.0))
    elif team_signals_count >= 1 and solo_signals_count == 0:
        is_team = True
        team_confidence = 0.65
    elif solo_signals_count >= 2 and team_signals_count <= 1:
        is_team = False
        team_confidence = 0.1
    else:
        is_team = (team_signals_count > 0 and solo_signals_count == 0)
        team_confidence = 0.5 if is_team else 0.3

    return {
        "estimated_avg_ticket": round(estimated_avg_ticket, 2),
        "passed_ticket_filter": passed_ticket_filter,
        "extracted_prices": all_extracted_prices,
        "avg_explicit_price": round(avg_explicit_price, 2) if avg_explicit_price else None,
        "high_ticket_mentions": high_ticket_mentions,
        "low_ticket_mentions": low_ticket_mentions,
        "is_team": is_team,
        "team_confidence": round(team_confidence, 2),
        "team_mentions_count": team_signals_count,
        "solo_mentions_count": solo_signals_count,
        "sample_team_quotes": sample_team_quotes,
        "sample_price_quotes": sample_price_quotes[:3]
    }
