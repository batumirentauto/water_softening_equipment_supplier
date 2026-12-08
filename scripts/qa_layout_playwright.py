#!/usr/bin/env python3
"""
Automated Multi-Viewport Layout & Integrity QA using Playwright Chromium.
Checks Mobile (375x812, 390x844), iPad (768x1024, 1024x1366), Desktop (1280x800, 1440x900)
across representative Water Softening EN + RU showcase pages and Pavel's US-time-only dialer.
"""

import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
LEADS = json.loads((ROOT / "site_data" / "leads_17.json").read_text(encoding="utf-8"))

VIEWPORTS = [
    ("mobile_375", 375, 812),
    ("mobile_390", 390, 844),
    ("ipad_768", 768, 1024),
    ("ipad_1024", 1024, 1366),
    ("desktop_1280", 1280, 800),
    ("desktop_1440", 1440, 900),
]


def pick_test_leads():
    by_name_len = sorted(LEADS, key=lambda l: -len(l["name"]))
    longest = by_name_len[:2]
    with_photos = [l for l in LEADS if l["reviewPhotosCount"] >= 2][:2]
    no_photos = [l for l in LEADS if l["reviewPhotosCount"] == 0][:1]
    seen = set()
    picked = []
    for l in longest + with_photos + no_photos:
        if l["slug"] not in seen:
            seen.add(l["slug"])
            picked.append(l)
    return picked


def main():
    # Step 0: Mandatory Cross-Block Consistency Audit across ALL 34 EN+RU HTML pages
    audit_script = ROOT / "scripts" / "audit_consistency.py"
    if audit_script.exists():
        print("Running Step 0: Cross-Block Consistency Audit (all 34 EN+RU pages)...")
        audit_res = subprocess.run([sys.executable, str(audit_script)], cwd=str(ROOT))
        if audit_res.returncode != 0:
            print("ABORTING QA: Cross-Block Consistency Audit failed!")
            sys.exit(audit_res.returncode)

    env = os.environ.copy()
    env["PORT"] = "8791"
    env["AUTO_START"] = "false"
    proc = subprocess.Popen(
        [sys.executable, str(ROOT / "web_server.py")],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    failures = []
    try:
        for _ in range(30):
            try:
                with urllib.request.urlopen("http://127.0.0.1:8791/health", timeout=2) as r:
                    if r.status == 200:
                        break
            except Exception:
                time.sleep(0.3)
        else:
            raise RuntimeError("Local web_server failed to start")

        test_leads = pick_test_leads()
        print(f"Testing {len(test_leads)} representative EN+RU pages + Pavel dialer across {len(VIEWPORTS)} viewports...")

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context()
            page = context.new_page()

            # 1. Test Contractor Pages (EN and RU)
            for lead in test_leads:
                for is_ru in (False, True):
                    url = f"http://127.0.0.1:8791/{lead['slug']}" + ("/ru" if is_ru else "")
                    for vp_name, w, h in VIEWPORTS:
                        page.set_viewport_size({"width": w, "height": h})
                        resp = page.goto(url, wait_until="networkidle", timeout=15000)
                        if not resp or resp.status != 200:
                            failures.append(f"[{vp_name}] {url}: HTTP {resp.status if resp else 'ERR'}")
                            continue

                        top_metrics = page.evaluate("""() => {
                          const navLinks = Array.from(document.querySelectorAll('.p-nav a'));
                          const visibleNav = navLinks.filter(a => a.offsetParent !== null);
                          let navWrapped = false;
                          let navMaxH = 0;
                          if (visibleNav.length > 0) {
                            const tops = visibleNav.map(a => Math.round(a.getBoundingClientRect().top));
                            navMaxH = Math.max(...visibleNav.map(a => Math.round(a.getBoundingClientRect().height)));
                            if (Math.max(...tops) - Math.min(...tops) > 6 || navMaxH > 28) navWrapped = true;
                          }
                          const headerRow = document.querySelector('.p-header-row');
                          const headerH = headerRow ? Math.round(headerRow.getBoundingClientRect().height) : 0;
                          const hero = document.querySelector('section.p-hero');
                          const heroBottom = hero ? Math.round(hero.getBoundingClientRect().bottom) : 0;
                          return { navWrapped, navMaxH, headerH, heroBottom };
                        }""")

                        page.evaluate("""async () => {
                          const rev = document.getElementById('reviews');
                          if (rev) rev.scrollIntoView({ behavior: 'instant' });
                          await new Promise(r => setTimeout(r, 120));
                          const imgs = Array.from(document.querySelectorAll('#reviews img'));
                          await Promise.all(imgs.map(img => img.complete ? Promise.resolve() : new Promise(res => {
                            img.addEventListener('load', res, { once: true });
                            img.addEventListener('error', res, { once: true });
                            setTimeout(res, 3000);
                          })));
                          window.scrollTo(0, 0);
                        }""")

                        metrics = page.evaluate("""() => {
                          const docOverflow = document.documentElement.scrollWidth - window.innerWidth;
                          const bodyOverflow = document.body.scrollWidth - window.innerWidth;
                          const heroImgs = document.querySelectorAll('.p-hero img').length;
                          const equipImgs = document.querySelectorAll('#equipment img').length;
                          const revImgs = Array.from(document.querySelectorAll('#reviews img'));
                          const brokenImgs = revImgs.filter(img => !img.complete || img.naturalWidth === 0).length;
                          const hasRuSwitch = Boolean(document.querySelector('.ru-lang-switch'));
                          return { docOverflow, bodyOverflow, heroImgs, equipImgs, revImgCount: revImgs.length, brokenImgs, hasRuSwitch };
                        }""")
                        metrics.update(top_metrics)

                        if metrics["docOverflow"] > 1 or metrics["bodyOverflow"] > 1:
                            failures.append(f"[{vp_name}] {url}: HORIZONTAL OVERFLOW doc={metrics['docOverflow']}px body={metrics['bodyOverflow']}px")
                        if metrics["navWrapped"]:
                            failures.append(f"[{vp_name}] {url}: TOP NAV WRAPPED (maxLinkH={metrics['navMaxH']}px)")
                        if metrics["headerH"] > 70:
                            failures.append(f"[{vp_name}] {url}: HEADER TOO TALL ({metrics['headerH']}px)")
                        if metrics["heroImgs"] > 0:
                            failures.append(f"[{vp_name}] {url}: UNEXPECTED HERO IMG")
                        if metrics["equipImgs"] > 0:
                            failures.append(f"[{vp_name}] {url}: UNEXPECTED EQUIPMENT IMG")
                        if metrics["brokenImgs"] > 0:
                            failures.append(f"[{vp_name}] {url}: BROKEN REVIEW IMGS ({metrics['brokenImgs']})")
                        if not is_ru and metrics["hasRuSwitch"]:
                            failures.append(f"[{vp_name}] {url}: EN PAGE MUST NOT HAVE LANGUAGE SWITCHER")

                    print(f"  [OK] {'RU' if is_ru else 'EN'} /{lead['slug']} (photos={lead['reviewPhotosCount']}, heroBottom@1440={metrics['heroBottom']}px)")

            # 2. Test Pavel's Dialer (RU & EN modes, US-Time-Only verification)
            url = "http://127.0.0.1:8791/pavel"
            for vp_name, w, h in [("mobile_375", 375, 812), ("ipad_768", 768, 1024), ("desktop_1280", 1280, 800)]:
                page.set_viewport_size({"width": w, "height": h})
                resp = page.goto(url, wait_until="networkidle", timeout=15000)
                if not resp or resp.status != 200:
                    failures.append(f"[{vp_name}] {url}: HTTP {resp.status if resp else 'ERR'}")
                    continue
                for test_lang in ("RU", "EN"):
                    page.locator(f'.lang-btn[data-lang="{test_lang}"]').click()
                    dm = page.evaluate("""() => {
                      const docOverflow = document.documentElement.scrollWidth - window.innerWidth;
                      const cnt = document.querySelectorAll('#leadQuickSelect option').length;
                      const hasMgrClock = Boolean(document.getElementById('mgrLocalTime'));
                      const usTime = (document.getElementById('cLocalTime') || {}).textContent || '';
                      const usWin = (document.getElementById('usWinMorning') || {}).textContent || '';
                      const txt = document.body.innerText;
                      const hasMsk = /москв|казахстан|ташкент|msk|uzt/i.test(txt);
                      return { docOverflow, cnt, hasMgrClock, usTime, usWin, hasMsk };
                    }""")
                    if dm["docOverflow"] > 1:
                        failures.append(f"[{vp_name}] {url} ({test_lang}): HORIZONTAL OVERFLOW {dm['docOverflow']}px")
                    if dm["cnt"] != len(LEADS):
                        failures.append(f"[{vp_name}] {url}: Expected {len(LEADS)} leads, got {dm['cnt']}")
                    if dm["hasMgrClock"] or dm["hasMsk"]:
                        failures.append(f"[{vp_name}] {url}: Dialer must be US-TIME-ONLY (no MSK/KZ/manager time)")
                    if not dm["usTime"] or dm["usTime"] == "--:--":
                        failures.append(f"[{vp_name}] {url}: Missing live US time")
                print(f"  [OK] /pavel dialer [{vp_name}] (leads={dm['cnt']}, usTime='{dm['usTime']}', usWin='{dm['usWin']}')")

            browser.close()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except Exception:
            proc.kill()

    if failures:
        print(f"\nQA FAILED ({len(failures)} issues):")
        for f in failures:
            print("  -", f)
        sys.exit(1)

    print("\n================================================================")
    print(" ALL CONSISTENCY & MULTI-VIEWPORT PLAYWRIGHT QA CHECKS PASSED!")
    print("================================================================")


if __name__ == "__main__":
    main()
