"""
Self-Test Verification Script for Google Maps Scraper v4 (Water Softening Equipment Supplier).
Verifies date parsing, NLP classification, website checker (incl. TLS 1.3),
category/name pre-filter + white-list shield, niche relevance gate,
seen_places cache, and DB/export integrity WITHOUT altering existing production data.
"""

from loguru import logger
from date_parser import is_within_months
from nlp_analyzer import analyze_company_reviews
from scraper import should_exclude_card, passes_niche_relevance
from config import EXCEL_PATH, JSON_PATH, filters, scraper_settings
from db import init_db, save_company, save_reviews, save_photos, get_db_connection, is_place_seen, mark_place_seen, is_search_done, mark_search_done, _seen_places_cache
from exporter import export_to_excel, export_to_json


def run_self_tests():
    logger.info(">>> Running Self-Test Suite for Water Softening Equipment Supplier Scraper v4 <<<")
    assert scraper_settings.feed_scroll_steps == 8, f"Expected feed_scroll_steps=8 in v4, got {scraper_settings.feed_scroll_steps}"

    # 1. Test Date Parser
    logger.info("Testing Date Parser (Filter: max 6 months)...")
    test_dates = [
        ("3 days ago", True),
        ("2 weeks ago", True),
        ("2 months ago", True),
        ("5 months ago", True),
        ("6 months ago", True),
        ("7 months ago", False),
        ("9 months ago", False),
        ("a year ago", False),
        ("2 years ago", False),
    ]
    for date_str, expected in test_dates:
        valid, _ = is_within_months(date_str, max_months=6)
        assert valid == expected, f"Date test failed for '{date_str}': expected {expected}, got {valid}"
    logger.info(" [OK] Date parser passed all checks.")

    # 2. Test Card Pre-Filter (Category + Name Stop-List + Niche White-List Shield)
    logger.info("Testing Niche Pre-Filter (categories & white-list shield)...")
    assert should_exclude_card("Roto-Rooter Plumbing & Drain", "Plumber")[0] is True
    assert should_exclude_card("Blue Lagoon Swimming Pool Service", "Swimming pool contractor")[0] is True
    assert should_exclude_card("ReadyRefresh Bottled Water Delivery", "Bottled water supplier")[0] is True
    assert should_exclude_card("City of Phoenix Water Utility", "Water utility company")[0] is True
    assert should_exclude_card("Sunbelt Equipment Rental", "Equipment rental agency")[0] is True

    # White-list shield MUST protect core niche & hybrids!
    assert should_exclude_card("Heartland Water Softeners & Filtration", "Water softening equipment supplier")[0] is False
    assert should_exclude_card("Pure Water Solutions & Salt Delivery", "Plumber")[0] is False
    assert should_exclude_card("ClearWater Reverse Osmosis & Treatment", "Water purification company")[0] is False
    assert should_exclude_card("Aqua Pro Whole House Water Systems", "Water filter supplier")[0] is False
    assert should_exclude_card("Hill Country Water Conditioning", "Water treatment supplier")[0] is False
    logger.info(" [OK] Niche Pre-Filter passed all positive & negative checks.")

    # 3. Test Niche Relevance Gate on Reviews
    logger.info("Testing Niche Relevance Gate...")
    ok_core, _ = passes_niche_relevance("Hill Country Conditioning Services", [
        {"text": "Their crew installed our whole house water softener and carbon filter, hard water spots are completely gone!"},
        {"text": "Great team — they installed an under sink reverse osmosis drinking water system and deliver salt bags every quarter."},
    ])
    assert ok_core is True, "Expected water treatment contractor with 2 core reviews to pass"

    ok_adj, _ = passes_niche_relevance("Generic Lawn & Mulch", [
        {"text": "Mowed our yard every Friday and trimmed the front hedges nicely."},
        {"text": "Delivered 5 yards of brown mulch and edged the flower beds."},
    ])
    assert ok_adj is False, "Expected pure lawn company without water treatment reviews to fail"
    logger.info(" [OK] Niche Relevance Gate passed all checks.")

    # 4. Test NLP Analyzer: High Ticket (>=$1500) & Team vs Low Ticket & Solo
    logger.info(f"Testing NLP Analyzer (>={filters.min_avg_ticket_usd} & Team vs Solo)...")
    assert filters.min_reviews == 15, f"Expected min_reviews=15, got {filters.min_reviews}"
    assert filters.min_avg_ticket_usd == 1500.0, f"Expected min_avg_ticket_usd=1500.0, got {filters.min_avg_ticket_usd}"

    high_ticket_team_reviews = [
        {
            "review_id": "r1",
            "author_name": "David R.",
            "rating": 5.0,
            "date_text": "2 months ago",
            "text": "Their installation crew installed a Clack whole-house water softener, iron filter, and under-sink reverse osmosis system. Total was $3,800."
        },
        {
            "review_id": "r2",
            "author_name": "Jessica M.",
            "rating": 5.0,
            "date_text": "3 months ago",
            "text": "The technicians tested our hard water, replaced our brine tank and carbon filter for $2,600, and set us up on monthly salt delivery. Great team!"
        }
    ]
    res1 = analyze_company_reviews(high_ticket_team_reviews)
    assert res1["passed_ticket_filter"] is True and res1["is_team"] is True and res1["estimated_avg_ticket"] >= 1500.0
    logger.info(f" [OK] Qualified water softening contractor test passed: Ticket ${res1['estimated_avg_ticket']}, Team: {res1['is_team']}")

    low_ticket_solo_reviews = [
        {"review_id": "r3", "author_name": "Bob T.", "rating": 5.0, "date_text": "1 month ago", "text": "He came by himself for a small leak and faucet repair for $150. Nice one man show."},
        {"review_id": "r4", "author_name": "Lisa K.", "rating": 5.0, "date_text": "2 months ago", "text": "Just one guy who worked alone to drop off a 5 gallon jug for our water cooler for $45."},
    ]
    res2 = analyze_company_reviews(low_ticket_solo_reviews)
    assert res2["passed_ticket_filter"] is False and res2["is_team"] is False
    logger.info(f" [OK] Solo low-ticket rejection test passed: Ticket ${res2['estimated_avg_ticket']}, Team: {res2['is_team']}")

    # 5. Test Website Deficiency Checker (incl. TLS 1.3 Cloudflare site)
    logger.info("Testing Website Deficiency Checker...")
    from website_checker import evaluate_website
    assert evaluate_website("").passed_filter is True
    assert evaluate_website("https://facebook.com/heartlandwatersofteners").passed_filter is True
    assert evaluate_website("https://heartlandwatersofteners.business.site").passed_filter is True
    assert evaluate_website("https://www.angi.com/companylist/water-softeners").passed_filter is True
    assert evaluate_website("https://thisdomainwillnotexist999888.com").passed_filter is True
    assert evaluate_website("https://culligan.com").passed_filter is False
    logger.info(" [OK] Website Deficiency Checker (incl. TLS 1.3) passed all checks.")

    # 6. Test seen_places Cache & Database/Exporter Integration (non-destructive)
    logger.info("Testing seen_places cache & Database integration (non-destructive)...")
    init_db()
    test_pid = "__self_test_place_001__"
    mark_place_seen(test_pid, "rejected", "self-test")
    assert is_place_seen(test_pid) is True

    # Test v4 depth-aware query checkpoint
    test_q = "__self_test_query_v4__"
    mark_search_done(test_q, 0, scroll_steps=2)
    assert is_search_done(test_q, min_scroll_steps=2) is True
    assert is_search_done(test_q, min_scroll_steps=8) is False
    mark_search_done(test_q, 1, scroll_steps=8)
    assert is_search_done(test_q, min_scroll_steps=8) is True
    with get_db_connection() as conn:
        conn.execute("DELETE FROM search_queries WHERE query = ?", (test_q,))
        conn.commit()

    mock_company = {
        "place_id": test_pid,
        "name": "Heartland Water Softeners & Filtration LLC",
        "state": "IN",
        "city": "Carmel",
        "address": "412 Main St, Carmel, IN 46032",
        "phone": "(317) 555-0199",
        "website": "https://facebook.com/heartlandwatersofteners",
        "maps_url": "https://maps.google.com/?cid=12345",
        "rating": 4.9,
        "reviews_count": 46,
        "latest_review_date": "2 weeks ago",
        "latest_review_days_ago": 14,
        "latest_review_valid": True,
        "estimated_avg_ticket": res1["estimated_avg_ticket"],
        "passed_ticket_filter": res1["passed_ticket_filter"],
        "avg_explicit_price": 3200.0,
        "is_team": res1["is_team"],
        "team_confidence": res1["team_confidence"],
        "team_mentions_count": res1["team_mentions_count"],
        "solo_mentions_count": res1["solo_mentions_count"],
        "sample_team_quotes": res1["sample_team_quotes"],
        "sample_price_quotes": res1["sample_price_quotes"],
        "website_status_type": "facebook",
        "passed_website_filter": True,
        "website_details": "Facebook page bound to profile (facebook.com)",
        "is_qualified": True,
        "rejection_reasons": [],
        "photos_count": 1,
        "reviews_collected_count": 2
    }
    comp_id = save_company(mock_company)
    save_reviews(comp_id, test_pid, high_ticket_team_reviews)
    save_photos(comp_id, test_pid, [{
        "review_id": "r1",
        "photo_url": "https://lh3.googleusercontent.com/test_photo1=s0",
        "local_filepath": "data/photos/test.jpg",
        "is_downloaded": False,
        "caption": "Whole-house water softener, carbon tank and reverse osmosis install"
    }])

    export_to_excel()
    export_to_json()
    assert EXCEL_PATH.exists() and JSON_PATH.exists()

    # Clean up mock record & re-export clean production DB (if non-empty)
    with get_db_connection() as conn:
        conn.execute("DELETE FROM photos WHERE place_id = ?", (test_pid,))
        conn.execute("DELETE FROM reviews WHERE place_id = ?", (test_pid,))
        conn.execute("DELETE FROM companies WHERE place_id = ?", (test_pid,))
        conn.execute("DELETE FROM seen_places WHERE place_id = ?", (test_pid,))
        conn.commit()
        remaining = conn.execute("SELECT COUNT(*) FROM companies").fetchone()[0]
    _seen_places_cache.discard(test_pid)

    if remaining > 0:
        export_to_excel()
        export_to_json()
    else:
        EXCEL_PATH.unlink(missing_ok=True)
        JSON_PATH.unlink(missing_ok=True)

    logger.info(" [OK] seen_places cache, Database, Excel, and JSON checks passed cleanly.")

    logger.info("=" * 64)
    logger.info(" ALL v4 SYSTEM CHECKS PASSED SUCCESSFULLY!")
    logger.info("=" * 64)


if __name__ == "__main__":
    run_self_tests()
