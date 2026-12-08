"""
Date Parser for Google Maps review timestamps.
Determines if a review was posted within the last 6 months (approx 183 days).
"""

import re
from datetime import datetime, timedelta
from typing import Optional, Tuple


def parse_relative_time_to_days(text: str) -> Optional[int]:
    """
    Parses Google Maps relative date strings to approximate number of days ago.
    Examples:
        - 'just now', 'today' -> 0
        - 'yesterday' -> 1
        - '3 days ago' -> 3
        - 'a week ago' -> 7
        - '2 weeks ago' -> 14
        - 'a month ago' -> 30
        - '4 months ago' -> 120
        - '6 months ago' -> 180
        - '7 months ago' -> 210
        - 'a year ago' -> 365
        - '2 years ago' -> 730
    """
    if not text:
        return None

    clean = text.lower().strip()

    if any(k in clean for k in ["just now", "moments ago", "today", "hours ago", "hour ago", "minute", "minutes"]):
        return 0
    if "yesterday" in clean:
        return 1

    # Match "X days ago"
    m = re.search(r'(\d+)\s+day', clean)
    if m:
        return int(m.group(1))

    # Match "a week ago" or "X weeks ago"
    if "a week ago" in clean or "1 week ago" in clean:
        return 7
    m = re.search(r'(\d+)\s+week', clean)
    if m:
        return int(m.group(1)) * 7

    # Match "a month ago" or "X months ago"
    if "a month ago" in clean or "1 month ago" in clean:
        return 30
    m = re.search(r'(\d+)\s+month', clean)
    if m:
        return int(m.group(1)) * 30

    # Match "a year ago" or "X years ago"
    if "a year ago" in clean or "1 year ago" in clean:
        return 365
    m = re.search(r'(\d+)\s+year', clean)
    if m:
        return int(m.group(1)) * 365

    # Try ISO date parsing (e.g. 2024-05-10 or May 10, 2024)
    for fmt in ["%Y-%m-%d", "%m/%d/%Y", "%b %d, %Y", "%B %d, %Y", "%Y-%m-%dT%H:%M:%S"]:
        try:
            dt = datetime.strptime(clean, fmt)
            diff = (datetime.utcnow() - dt).days
            return max(0, diff)
        except ValueError:
            pass

    return None


def is_within_months(text: str, max_months: int = 6) -> Tuple[bool, Optional[int]]:
    """
    Returns (is_valid, estimated_days_ago).
    Default max_months = 6 (~183 days).
    """
    days = parse_relative_time_to_days(text)
    if days is None:
        # If we cannot parse, default to False to be safe, or True if flag set
        return False, None
    max_days = int(max_months * 30.5)
    return days <= max_days, days
