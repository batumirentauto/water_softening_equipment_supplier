"""
Re-filters all existing companies in the database according to the new website deficiency rules:
1. No website
2. Broken or non-functional website
3. Bound to a Facebook page
4. Built on an aggregator or free builder

Updates database records and re-exports the Excel & JSON files.
"""

import asyncio
import json
import aiohttp
from typing import List, Dict, Any
from loguru import logger

from config import DB_PATH, filters
from website_checker import evaluate_website_async
from exporter import export_to_excel, export_to_json
from db import get_db_connection


async def evaluate_single_company(c: Dict[str, Any], session: aiohttp.ClientSession, sem: asyncio.Semaphore) -> Dict[str, Any]:
    async with sem:
        cid = c["id"]
        name = c["name"]
        raw_website = c.get("website", "")

        # Evaluate website against the 4 deficiency criteria
        web_eval = await evaluate_website_async(raw_website, session=session)
        status_type = web_eval.status_type
        passed_website = web_eval.passed_filter
        web_details = web_eval.details

        # Recompute qualification
        rejection_reasons = []

        # 1. Reviews count 25 - 250
        rev_count = c.get("reviews_count") or 0
        if not (filters.min_reviews <= rev_count <= filters.max_reviews):
            rejection_reasons.append(f"Reviews count {rev_count} out of range [{filters.min_reviews}-{filters.max_reviews}]")

        # 2. Rating 4.6 - 5.0
        rating = float(c.get("rating") or 0.0)
        if not (filters.min_rating <= rating <= filters.max_rating):
            rejection_reasons.append(f"Rating {rating} out of range [{filters.min_rating}-{filters.max_rating}]")

        # 3. Latest review date <= 6 months
        latest_valid = bool(c.get("latest_review_valid"))
        days_ago = c.get("latest_review_days_ago") or 0
        if not latest_valid and days_ago > (filters.max_review_age_months * 30):
            rejection_reasons.append(f"Latest review was {days_ago} days ago (> {filters.max_review_age_months} months)")

        # 4. Ticket > $2500
        passed_ticket = bool(c.get("passed_ticket_filter"))
        avg_ticket = float(c.get("estimated_avg_ticket") or 0.0)
        if not passed_ticket and avg_ticket < filters.min_avg_ticket_usd:
            rejection_reasons.append(f"Estimated ticket ${avg_ticket} < ${filters.min_avg_ticket_usd}")

        # 5. Team contractor
        is_team = bool(c.get("is_team"))
        if filters.require_team and not is_team:
            rejection_reasons.append("Solo contractor signals or no verified crew mentions")

        # 6. Website deficiency filter (Requirement 10)
        if filters.require_website_deficiency and not passed_website:
            rejection_reasons.append(f"Has active custom website ({web_details})")

        is_qualified = (len(rejection_reasons) == 0)

        return {
            "id": cid,
            "name": name,
            "city": c.get("city"),
            "state": c.get("state"),
            "rating": rating,
            "reviews_count": rev_count,
            "website": raw_website,
            "website_status_type": status_type,
            "passed_website_filter": 1 if passed_website else 0,
            "website_details": web_details,
            "is_qualified": 1 if is_qualified else 0,
            "rejection_reasons": json.dumps(rejection_reasons)
        }


async def refilter_all_companies():
    logger.info("Starting website re-filtering on existing database companies...")

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM companies")
        rows = [dict(r) for r in cursor.fetchall()]

    total_count = len(rows)
    logger.info(f"Loaded {total_count} companies from database. Running concurrent checks...")

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }
    timeout = aiohttp.ClientTimeout(total=6, connect=3)
    sem = asyncio.Semaphore(15)

    async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
        tasks = [evaluate_single_company(c, session, sem) for c in rows]
        updated_records = await asyncio.gather(*tasks)

    # Summaries
    results_summary = {
        "no_website": 0,
        "broken": 0,
        "facebook": 0,
        "aggregator": 0,
        "active_custom": 0
    }
    for rec in updated_records:
        st = rec["website_status_type"]
        results_summary[st] = results_summary.get(st, 0) + 1

    # Batch update into SQLite
    with get_db_connection() as conn:
        cursor = conn.cursor()
        for rec in updated_records:
            cursor.execute("""
            UPDATE companies SET
                website_status_type = ?,
                passed_website_filter = ?,
                website_details = ?,
                is_qualified = ?,
                rejection_reasons = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """, (
                rec["website_status_type"],
                rec["passed_website_filter"],
                rec["website_details"],
                rec["is_qualified"],
                rec["rejection_reasons"],
                rec["id"]
            ))
        conn.commit()

    logger.info("Database updated successfully.")
    logger.info("Exporting updated Excel workbook and JSON dumps...")
    export_to_excel()
    export_to_json()

    # Print summary
    print("\n" + "=" * 65)
    print("WEBSITE RE-FILTERING COMPLETED SUMMARY")
    print("=" * 65)
    print(f"Total Companies Evaluated: {total_count}")
    print(f"  - No Website listed:         {results_summary.get('no_website', 0)}")
    print(f"  - Broken / Dead / Parked:    {results_summary.get('broken', 0)}")
    print(f"  - Facebook page used:        {results_summary.get('facebook', 0)}")
    print(f"  - Aggregator / Free builder: {results_summary.get('aggregator', 0)}")
    print(f"  - Active Custom Website:     {results_summary.get('active_custom', 0)}")
    print("-" * 65)

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
        SELECT id, name, city, state, rating, reviews_count, website_status_type, website_details, is_qualified
        FROM companies
        WHERE passed_website_filter = 1
        ORDER BY is_qualified DESC, rating DESC, reviews_count DESC
        """)
        target_web_companies = [dict(r) for r in cursor.fetchall()]

    print(f"\nCompanies with target website profile (No site, broken, FB, aggregator): {len(target_web_companies)}")
    for tw in target_web_companies:
        qual_tag = "[QUALIFIED ALL FILTERS]" if tw["is_qualified"] == 1 else "[REJECTED OTHER FILTERS]"
        print(f" {qual_tag} {tw['name']} ({tw['city']}, {tw['state']})")
        print(f"    Rating: {tw['rating']} | Reviews: {tw['reviews_count']} | Type: {tw['website_status_type']}")
        print(f"    Details: {tw['website_details']}\n")

    return results_summary


if __name__ == "__main__":
    asyncio.run(refilter_all_companies())
