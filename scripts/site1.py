#!/usr/bin/env python3
"""
Site1 — Zonus Post-Scrape Website Audit & Cleanup Verifier (Powered by website_checker v5)

Re-verifies an already collected SQLite database (.db) or JSON leads file (.json)
using website_checker v5 (DNS NXDOMAIN + HTTP fast-check + real headless Chromium
Playwright verification with Fail-Closed rules) to catch and remove companies that
actually have a live working website.

Reusable across ANY local-trade project (Asphalt, Septic, Roofing, Tree Service,
Fencing, Drainage, HVAC, Plumbing).

Usage:
  # Audit a JSON leads list (read-only report):
  .venv/bin/python scripts/site1.py --input site_data/leads_150.json --output data/site1_report.json

  # Audit a SQLite DB and update website_status_type / passed_website_filter / is_qualified in-place:
  .venv/bin/python scripts/site1.py --input data/asphalt_contractors.db --output data/site1_db_report.json --apply

  # Audit JSON and export only confirmed target leads (no_website / facebook / aggregator / confirmed broken):
  .venv/bin/python scripts/site1.py --input site_data/leads_150.json --output data/site1_report.json --export-clean site_data/leads_verified_clean.json
"""

import argparse
import asyncio
import json
import sqlite3
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import aiohttp
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from website_checker import (  # noqa: E402
    CHECKER_VERSION,
    WebsiteCheckResult,
    evaluate_website_async,
    verify_website_with_browser,
)


def load_records(input_path: Path) -> List[Dict[str, Any]]:
    ext = input_path.suffix.lower()
    if ext == ".json":
        raw = json.loads(input_path.read_text(encoding="utf-8"))
        items = raw if isinstance(raw, list) else raw.get("leads", [])
        records = []
        for idx, it in enumerate(items):
            records.append({
                "key": it.get("slug") or str(it.get("id") or idx),
                "db_id": it.get("dbId") or it.get("id"),
                "name": it.get("name") or it.get("company") or "",
                "city": it.get("city") or "",
                "state": it.get("state") or "",
                "batch": it.get("batch", 1),
                "phoneE164": it.get("phoneE164") or "",
                "website": (it.get("website") or "").strip(),
                "old_status": it.get("websiteStatus") or it.get("website_status_type") or "",
            })
        return records

    if ext in (".db", ".sqlite", ".sqlite3"):
        conn = sqlite3.connect(input_path)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT id, name, city, state, phone, website, website_status_type, passed_website_filter, is_qualified FROM companies ORDER BY id"
        ).fetchall()
        conn.close()
        return [
            {
                "key": str(r["id"]),
                "db_id": r["id"],
                "name": r["name"] or "",
                "city": r["city"] or "",
                "state": r["state"] or "",
                "batch": 1,
                "phoneE164": r["phone"] or "",
                "website": (r["website"] or "").strip(),
                "old_status": r["website_status_type"] or "",
                "old_qualified": bool(r["is_qualified"]),
            }
            for r in rows
        ]

    raise ValueError(f"Unsupported input format: {input_path}")


async def audit_all(
    records: List[Dict[str, Any]],
    concurrency: int = 6,
    force_browser: bool = False,
) -> List[Dict[str, Any]]:
    sem = asyncio.Semaphore(concurrency)
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }
    timeout = aiohttp.ClientTimeout(total=10, connect=5)
    done_cnt = 0
    total = len(records)

    async with aiohttp.ClientSession(timeout=timeout, headers=headers, connector=aiohttp.TCPConnector(ssl=True)) as session:
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(
                headless=True,
                args=["--disable-blink-features=AutomationControlled", "--no-sandbox", "--disable-dev-shm-usage"],
            )
            context = await browser.new_context(
                viewport={"width": 1280, "height": 800},
                user_agent=headers["User-Agent"],
                locale="en-US",
            )

            async def check_one(rec: Dict[str, Any]) -> Dict[str, Any]:
                nonlocal done_cnt
                async with sem:
                    url = rec["website"]
                    if force_browser and url:
                        res: WebsiteCheckResult = await evaluate_website_async(
                            url, session=session, browser_context=context, use_browser_fallback=True
                        )
                        if res.status_type == "active_custom" and res.verified_by == "http":
                            res = await verify_website_with_browser(url, browser_context=context)
                    else:
                        res = await evaluate_website_async(
                            url, session=session, browser_context=context, use_browser_fallback=True
                        )
                    done_cnt += 1
                    if done_cnt % 25 == 0 or done_cnt == total:
                        print(f"  [Site1] Verified {done_cnt}/{total}...", flush=True)
                    return {
                        "key": rec["key"],
                        "db_id": rec["db_id"],
                        "name": rec["name"],
                        "city": rec["city"],
                        "state": rec["state"],
                        "batch": rec["batch"],
                        "phoneE164": rec["phoneE164"],
                        "website": url,
                        "old_status": rec["old_status"],
                        "new_status": res.status_type,
                        "passed_filter": res.passed_filter,
                        "status_code": res.status_code,
                        "final_url": res.final_url,
                        "verified_by": res.verified_by,
                        "details": res.details,
                    }

            results = await asyncio.gather(*(check_one(r) for r in records))
            await context.close()
            await browser.close()

    return results


def apply_updates(input_path: Path, results: List[Dict[str, Any]]) -> None:
    ext = input_path.suffix.lower()
    by_key = {r["key"]: r for r in results}

    if ext == ".json":
        raw = json.loads(input_path.read_text(encoding="utf-8"))
        items = raw if isinstance(raw, list) else raw.get("leads", [])
        for idx, it in enumerate(items):
            k = it.get("slug") or str(it.get("id") or idx)
            res = by_key.get(k)
            if not res:
                continue
            it["websiteStatus"] = res["new_status"]
            it["site1PassedFilter"] = res["passed_filter"]
            it["site1VerifiedBy"] = res["verified_by"]
            it["site1Details"] = res["details"]
        input_path.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[Site1] Updated JSON metadata in-place -> {input_path}", flush=True)

    elif ext in (".db", ".sqlite", ".sqlite3"):
        conn = sqlite3.connect(input_path)
        cur = conn.cursor()
        updated = 0
        disqualified = 0
        for r in results:
            db_id = r["db_id"]
            if db_id is None:
                continue
            cur.execute(
                """
                UPDATE companies
                SET website_status_type = ?,
                    passed_website_filter = ?,
                    website_details = ?,
                    is_qualified = CASE WHEN ? = 0 THEN 0 ELSE is_qualified END
                WHERE id = ?
                """,
                (r["new_status"], 1 if r["passed_filter"] else 0, r["details"], 1 if r["passed_filter"] else 0, db_id),
            )
            updated += 1
            if not r["passed_filter"]:
                disqualified += 1
        conn.commit()
        conn.close()
        print(f"[Site1] Updated {updated} DB rows in {input_path} (disqualified {disqualified} with active live websites).", flush=True)


def main():
    parser = argparse.ArgumentParser(description=f"Site1 — Post-Scrape Website Verifier (website_checker {CHECKER_VERSION})")
    parser.add_argument("--input", default="site_data/leads_150.json", help="Input .json or SQLite .db path")
    parser.add_argument("--output", default="data/site1_report.json", help="Output audit report JSON path")
    parser.add_argument("--concurrency", type=int, default=6, help="Concurrent HTTP/Chromium workers (default 6)")
    parser.add_argument("--force-browser", action="store_true", help="Verify every custom website in real Chromium")
    parser.add_argument("--apply", action="store_true", help="Write verified statuses back into the input DB/JSON")
    parser.add_argument("--export-clean", default="", help="Optional path to export ONLY verified target leads (JSON input only)")
    args = parser.parse_args()

    t0 = time.time()
    input_path = Path(args.input).resolve()
    output_path = Path(args.output).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    records = load_records(input_path)
    print(f"[Site1] Auditing {len(records)} records from {input_path.name} (checker={CHECKER_VERSION}, concurrency={args.concurrency})...", flush=True)

    results = asyncio.run(audit_all(records, concurrency=args.concurrency, force_browser=args.force_browser))

    by_new = Counter(r["new_status"] for r in results)
    by_ver = Counter(r["verified_by"] for r in results)
    valid_targets = [r for r in results if r["passed_filter"]]
    false_positives = [r for r in results if not r["passed_filter"]]

    report = {
        "tool": "Site1",
        "checkerVersion": CHECKER_VERSION,
        "auditedAt": datetime.now(timezone.utc).isoformat(),
        "input": str(input_path),
        "elapsedSec": round(time.time() - t0, 1),
        "total": len(results),
        "validTargets": len(valid_targets),
        "falsePositivesActiveSite": len(false_positives),
        "byStatus": dict(by_new),
        "byVerifiedBy": dict(by_ver),
        "results": results,
    }
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        f"\n[Site1] DONE in {report['elapsedSec']}s!\n"
        f"  Total audited:           {len(results)}\n"
        f"  Valid targets (keep):    {len(valid_targets)}  (no_website={by_new['no_website']}, facebook={by_new['facebook']}, aggregator={by_new['aggregator']}, confirmed_broken={by_new['broken']})\n"
        f"  Active live sites (cut): {len(false_positives)}\n"
        f"  Verified by:             {dict(by_ver)}\n"
        f"  Report saved ->          {output_path}",
        flush=True,
    )

    if args.apply:
        apply_updates(input_path, results)

    if args.export_clean and input_path.suffix.lower() == ".json":
        raw = json.loads(input_path.read_text(encoding="utf-8"))
        items = raw if isinstance(raw, list) else raw.get("leads", [])
        keep_keys = {r["key"] for r in valid_targets}
        clean = [it for idx, it in enumerate(items) if (it.get("slug") or str(it.get("id") or idx)) in keep_keys]
        out_clean = Path(args.export_clean).resolve()
        out_clean.parent.mkdir(parents=True, exist_ok=True)
        out_clean.write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[Site1] Exported {len(clean)} verified clean leads -> {out_clean}", flush=True)


if __name__ == "__main__":
    main()
