"""
Main Orchestration Script (v4 — Deep Scroll x8 & Niche-Focused).
Handles multi-state scheduling, seen_places dedup, depth-aware query checkpointing,
browser crash recovery, periodic browser recycling, interim exports, and macOS sleep prevention.
"""

import sys
import os
import platform
import subprocess
import atexit
import asyncio
import argparse
from loguru import logger

from config import niche, filters, scraper_settings, DB_PATH, EXCEL_PATH, JSON_PATH
from db import init_db, is_search_done, mark_search_done, get_qualified_companies, get_all_companies
from locations import generate_search_targets
from scraper import GoogleMapsScraper
from exporter import export_to_excel, export_to_json

caffeinate_proc = None


def enable_sleep_prevention():
    """
    Prevents macOS from going to sleep while scraping.
    Uses Apple's native caffeinate command with -dimsu -w <pid>.
    """
    global caffeinate_proc
    if platform.system() == "Darwin":
        try:
            caffeinate_proc = subprocess.Popen(
                ["caffeinate", "-dimsu", "-w", str(os.getpid())],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            logger.info(f"⚡ [Power Management] macOS sleep prevention active (caffeinate PID: {caffeinate_proc.pid})")
            logger.info("⚡ Компьютер не уйдет в спящий режим во время работы скрапера.")
        except Exception as e:
            logger.warning(f"Could not enable caffeinate sleep prevention: {e}")


def disable_sleep_prevention():
    """Cleanly terminates the caffeinate subprocess."""
    global caffeinate_proc
    if caffeinate_proc and caffeinate_proc.poll() is None:
        try:
            caffeinate_proc.terminate()
            caffeinate_proc.wait(timeout=2)
        except Exception:
            pass
        logger.info("⚡ [Power Management] macOS sleep prevention deactivated.")


atexit.register(disable_sleep_prevention)


def setup_logger():
    logger.remove()
    logger.add(
        sys.stderr,
        format="<green>{time:HH:mm:ss}</green> | <level>{level: <7}</level> | <cyan>{message}</cyan>",
        level="INFO"
    )
    logger.add(
        "data/scraper.log",
        rotation="10 MB",
        retention="14 days",
        level="DEBUG"
    )


def _is_browser_crash(err: Exception) -> bool:
    msg = str(err)
    return any(
        needle in msg
        for needle in (
            "Connection closed",
            "Target page, context or browser has been closed",
            "Browser has been closed",
            "Broken pipe",
        )
    )


async def run_scraper(
    states=None,
    max_cities_per_state=None,
    headless=True,
    limit_queries=None,
    concurrency=None,
    prevent_sleep=True,
    extended=False,
    priority_only=False,
    scroll_steps=None,
):
    init_db()
    setup_logger()

    if concurrency is None:
        concurrency = scraper_settings.default_concurrency

    if scroll_steps is not None:
        scraper_settings.feed_scroll_steps = scroll_steps
    active_scroll_steps = scraper_settings.feed_scroll_steps

    if prevent_sleep:
        enable_sleep_prevention()

    logger.info("=" * 64)
    logger.info(f"  GOOGLE MAPS SCRAPER v4: {niche.niche_name.upper()}")
    logger.info("=" * 64)
    logger.info("Target Criteria:")
    logger.info(f"  • Reviews Count: {filters.min_reviews} - {filters.max_reviews}")
    logger.info(f"  • Rating: {filters.min_rating} - {filters.max_rating}")
    logger.info(f"  • Latest Review: max {filters.max_review_age_months} months ago")
    logger.info(f"  • Average Ticket: > ${filters.min_avg_ticket_usd}")
    logger.info("  • Contractor Type: Team/Crew required (Solo rejected)")
    logger.info(f"  • Website Deficiency: {filters.require_website_deficiency}")
    logger.info(f"  • Niche Pre-Filter & Relevance Gate: {niche.require_niche_relevance}")
    logger.info(f"  • Feed Scroll Depth: {active_scroll_steps} steps (delay: {scraper_settings.feed_scroll_delay_sec}s)")
    logger.info(f"  • Search Mode: {'Extended (5 templates)' if extended else 'Fast Core (3 templates)'} | {'Priority States' if priority_only else 'All Selected States'}")
    logger.info(f"  • Sleep Prevention: {'Active (caffeinate -dimsu)' if prevent_sleep else 'Disabled'}")
    logger.info(f"  • Concurrency Workers: {concurrency} | Website Pool: {scraper_settings.website_check_concurrency}")
    logger.info(f"  • Headless Mode: {headless}")
    logger.info("=" * 64)

    targets = generate_search_targets(
        states=states,
        max_cities_per_state=max_cities_per_state,
        extended=extended,
        priority_only=priority_only,
    )
    logger.info(f"Generated {len(targets)} location search queries across selected US regions.")

    if limit_queries:
        targets = targets[:limit_queries]
        logger.info(f"Limited run to first {limit_queries} search queries.")

    pending_targets = [t for t in targets if not is_search_done(t["query"], min_scroll_steps=active_scroll_steps)]
    total_pending = len(pending_targets)
    logger.info(f"Progress checkpoint (scroll>={active_scroll_steps}): {len(targets) - total_pending} done, {total_pending} pending to execute.")

    if not pending_targets:
        logger.success("All search targets are already completed! Running export...")
        export_to_excel()
        export_to_json()
        return

    scraper = GoogleMapsScraper(headless=headless)
    await scraper.start()
    browser_generation = 0

    queue = asyncio.Queue()
    for idx, target in enumerate(pending_targets, 1):
        queue.put_nowait((idx, target, 0))

    completed_count = 0
    lock = asyncio.Lock()
    restart_lock = asyncio.Lock()
    export_lock = asyncio.Lock()

    async def restart_browser_if_needed(seen_generation: int, reason: str = "crash"):
        nonlocal scraper, browser_generation
        async with restart_lock:
            if browser_generation != seen_generation:
                return
            logger.warning(f"Restarting Playwright Chromium cleanly (reason: {reason})...")
            try:
                await scraper.close()
            except Exception:
                pass
            await asyncio.sleep(1.5)
            scraper = GoogleMapsScraper(headless=headless)
            await scraper.start()
            browser_generation += 1
            logger.info(f"Playwright Chromium restarted successfully (generation {browser_generation}).")

    async def worker(worker_id: int):
        nonlocal completed_count
        while True:
            try:
                idx, item, attempt = queue.get_nowait()
            except asyncio.QueueEmpty:
                break

            query = item["query"]
            city = item["city"]
            state = item["state"]
            seen_gen = browser_generation

            logger.info(
                f"[Worker {worker_id}] [{completed_count + 1}/{total_pending}] Searching: '{query}'"
                + (f" (retry {attempt})" if attempt else "")
            )

            try:
                found_places = await scraper.search_locations(query, state=state, city=city)
                mark_search_done(query, len(found_places), scroll_steps=active_scroll_steps)
                async with lock:
                    completed_count += 1
                    curr_done = completed_count
                logger.success(f"[Worker {worker_id}] Completed '{query}' ({curr_done}/{total_pending}): {len(found_places)} qualified places.")

                if curr_done % 100 == 0:
                    async with export_lock:
                        try:
                            export_to_excel()
                            export_to_json()
                            logger.info(f"[Checkpoint Export] Saved interim Excel/JSON after {curr_done} queries.")
                        except Exception as exp_err:
                            logger.warning(f"Interim export warning: {exp_err}")

            except Exception as e:
                if _is_browser_crash(e):
                    logger.error(f"[Worker {worker_id}] Browser crash on '{query}': {e}")
                    await restart_browser_if_needed(seen_gen, reason="browser crash")
                    if attempt < 2:
                        queue.put_nowait((idx, item, attempt + 1))
                        logger.info(f"[Worker {worker_id}] Re-queued '{query}' for retry #{attempt + 1}.")
                    else:
                        logger.error(f"[Worker {worker_id}] Exhausted retries for '{query}', marking done with 0.")
                        mark_search_done(query, 0, scroll_steps=active_scroll_steps)
                        async with lock:
                            completed_count += 1
                else:
                    logger.error(f"[Worker {worker_id}] Error searching '{query}': {e}")
                    mark_search_done(query, 0, scroll_steps=active_scroll_steps)
                    async with lock:
                        completed_count += 1
            finally:
                queue.task_done()
                await asyncio.sleep(0.5)

    workers = [asyncio.create_task(worker(w_id)) for w_id in range(1, concurrency + 1)]
    await asyncio.gather(*workers)

    await scraper.close()

    logger.info("=" * 64)
    logger.info("Scraping execution finished across all targets.")
    logger.info("Generating final Excel and JSON exports...")
    export_to_excel()
    export_to_json()

    qualified = get_qualified_companies()
    total = get_all_companies()
    logger.info("=" * 64)
    logger.info(f"RUN FINISHED: Found {len(total)} total contractors | {len(qualified)} QUALIFIED MATCHES")
    logger.info("Reports saved to:")
    logger.info(f"  • Excel: {EXCEL_PATH}")
    logger.info(f"  • JSON:  {JSON_PATH}")
    logger.info(f"  • DB:    {DB_PATH}")
    logger.info("=" * 64)


def main():
    parser = argparse.ArgumentParser(description=f"Google Maps Scraper v4 — {niche.niche_name}")
    parser.add_argument("--state", type=str, help="Specific US State code(s) (e.g. NC,SC,TN). Defaults to all states.")
    parser.add_argument("--priority-states", action="store_true", help="Scrape only priority states configured for this niche.")
    parser.add_argument("--extended", action="store_true", help="Use extended 5-template matrix instead of fast 3-template core.")
    parser.add_argument("--cities-per-state", type=int, default=None, help="Limit number of cities per state (e.g. 2 for quick test).")
    parser.add_argument("--limit-queries", type=int, default=None, help="Limit total search queries.")
    parser.add_argument("--scroll-steps", type=int, default=scraper_settings.feed_scroll_steps, help=f"Feed scroll depth per query (default: {scraper_settings.feed_scroll_steps}).")
    parser.add_argument("--concurrency", type=int, default=scraper_settings.default_concurrency, help=f"Concurrent workers (default: {scraper_settings.default_concurrency}).")
    parser.add_argument("--headed", action="store_true", help="Run with visible browser window (default is headless).")
    parser.add_argument("--export-only", action="store_true", help="Export existing database records to Excel/JSON without scraping.")
    parser.add_argument("--dry-run", action="store_true", help="Validate setup, v4 filters, database, and NLP pipeline.")
    parser.add_argument("--no-caffeinate", action="store_true", help="Disable macOS caffeinate sleep prevention.")

    args = parser.parse_args()

    if args.export_only:
        init_db()
        export_to_excel()
        export_to_json()
        print("Export completed.")
        return

    if args.dry_run:
        from test_pipeline import run_self_tests
        run_self_tests()
        return

    states_list = [s.strip().upper() for s in args.state.split(",")] if args.state else None
    headless = not args.headed
    prevent_sleep = not args.no_caffeinate

    asyncio.run(run_scraper(
        states=states_list,
        max_cities_per_state=args.cities_per_state,
        headless=headless,
        limit_queries=args.limit_queries,
        concurrency=args.concurrency,
        prevent_sleep=prevent_sleep,
        extended=args.extended,
        priority_only=args.priority_states,
        scroll_steps=args.scroll_steps,
    ))


if __name__ == "__main__":
    main()
