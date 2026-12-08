#!/usr/bin/env python3
"""
GM1 — Zonus Pass-2 Deep Google Maps Enricher (Niche-Agnostic, Auto-Auth)

Runs AFTER Pass-1 company discovery/filtering to mine deep structured business
intelligence from each selected contractor's Google Maps profile (`maps_url`):
  0. Auto-Auth: automatically verifies an active Google session in `chrome_profile/`.
     If not signed in, launches official Google Chrome with that profile so the user
     signs in once (avoiding Google's 'browser not secure' block), waits until Chrome
     closes, and immediately continues with full deep-review scrolling (35+ reviews).
  1. Overview tab: primary category, service area, full 7-day hours (24/7 & weekend flags),
     Profiles (Facebook / Instagram / YouTube / LinkedIn / Yelp / BBB), Q&A, Owner Updates.
  2. About tab: official owner description ("From <Business>"), GBP identity badges
     (Family-owned, Veteran-owned, Women-owned), Service options (Online estimates,
     Onsite services), accepted Payments (Credit cards, Checks, Cash, NFC).
  3. Reviews tab (deep): Review Topic chips (with counts) + up to N expanded reviews
     with accurate 1-5 star parsing and cleaned owner_response text.
  4. Evidence-backed Signal Detector: produces structured booleans + exact verbatim
     evidence snippets ready to turn dynamic website sections ON/OFF with Zero Fabrication.

Reusable across ANY local-trade niche (Asphalt, Septic, Roofing, Tree Service, HVAC,
Plumbing, Drainage, Painting, Landscaping).

Usage:
  .venv/bin/python scripts/gm1.py --input site_data/leads_150.json --output site_data/gm1_enriched.json --resume
  .venv/bin/python scripts/gm1.py --input site_data/leads_150.json --output site_data/gm1_enriched.json --limit 5
  .venv/bin/python scripts/gm1.py --input data/asphalt_contractors.db --output site_data/gm1_enriched.json --max-reviews 40
  .venv/bin/python scripts/gm1.py --reauth   # Force fresh Google Chrome sign-in before scraping
  .venv/bin/python scripts/gm1.py --no-auth  # Guest mode (5 reviews + all Review Topic chips + hours/about)
"""

import argparse
import asyncio
import json
import os
import platform
import random
import re
import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from playwright.async_api import async_playwright, BrowserContext, Page

try:
    from playwright_stealth import Stealth
    HAS_STEALTH = True
except Exception:
    HAS_STEALTH = False


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CHROME_PROFILE_DIR = ROOT / "chrome_profile"
AUTH_FILE = ROOT / "data" / "auth.json"


# ---------------------------------------------------------------------------
# Niche-agnostic signal detection (strictly evidence-backed, zero fabrication)
# ---------------------------------------------------------------------------

SIGNAL_PATTERNS = {
    "property_protection": re.compile(
        r"\b(tape|taped|mask(?:ed|ing)?|hand[- ]?edg(?:e|ed|ing)|edg(?:ed|ing)\s+the|trim(?:med|ming)?\s+(?:the\s+)?(?:lawn|grass|edge)|splatter|overspray|no\s+spills?|clean\s+straight\s+edge|clean\s?up|cleaned\s+up|spotless|neat\s+and\s+clean|tidy|swept|blew\s+off|protect(?:ed|ing)?|no\s+mess|left\s+no\s+trace|avoid(?:ed|ing)?\s+.*?(?:concrete|brick|lawn|grass))\b",
        re.I,
    ),
    "family_owned": re.compile(
        r"\b(family[- ]?owned|family[- ]?run|family[- ]?operated|family\s+business|father\s+and\s+son|dad\s+and\s+son|two\s+brothers|husband\s+and\s+wife|second[- ]generation|third[- ]generation)\b",
        re.I,
    ),
    "veteran_owned": re.compile(
        r"\b(veteran[- ]?owned|military\s+veteran|army\s+veteran|marine\s+veteran|navy\s+veteran|veteran[- ]?operated)\b",
        re.I,
    ),
    "payment_transparency": re.compile(
        r"\b(written\s+(?:quote|estimate|contract)|upfront|no\s+hidden|honest\s+pric|fair\s+pric|reasonable\s+pric|military\s+discount|veteran\s+discount|senior\s+discount|invoice|financing|payment\s+plan|credit\s+card|exact\s+quote|to\s+the\s+penny)\b",
        re.I,
    ),
    "warranty_licensing": re.compile(
        r"\b(licens(?:ed|e)|insured|bonded|certified|warranty|guarantee[ds]?|stood\s+behind|stand(?:s)?\s+behind|came\s+back\s+(?:out\s+)?(?:at\s+no\s+cost|for\s+free|to\s+fix)|no\s+extra\s+charge|re-?treated\s+.*no\s+cost|insurance\s+claim)\b",
        re.I,
    ),
    "emergency_fast": re.compile(
        r"\b(24/7|24\s*hours?|emergency|same[- ]?day|next[- ]?day|urgent|within\s+(?:an|the)\s+hour|right\s+away|immediately|weekend\s+service)\b",
        re.I,
    ),
    "photo_online_estimates": re.compile(
        r"\b(online\s+estimate|quick\s+estimate|text(?:ed)?\s+(?:him|them|a\s+photo|photos|pictures)|sent\s+(?:a\s+)?(?:photo|photos|pictures)|quote\s+by\s+text|virtual\s+estimate|satellite\s+measurement)\b",
        re.I,
    ),
    "commercial_hoa": re.compile(
        r"\b(parking\s+lot|hoa|homeowners?\s+association|commercial|property\s+manag|church|warehouse|plaza|strip\s+mall|school|municipality|after[- ]?hours|off[- ]?hours|minimal\s+disruption|ada\s+(?:stalls?|compliance|stencils?))\b",
        re.I,
    ),
    "insurance_help": re.compile(
        r"\b(insurance\s+claim|worked\s+with\s+(?:our|my)\s+insurance|handled\s+insurance|storm\s+damage|adjuster)\b",
        re.I,
    ),
}

YEARS_PATTERNS = [
    re.compile(r"\b(?:since|established\s+in|est\.?|founded\s+in|serving\s+.*?\s+since)\s+(19[5-9]\d|20[0-2]\d)\b", re.I),
    re.compile(r"\b(?:over\s+)?(\d{1,2})\+?\s+years?\s+(?:of\s+experience|in\s+business|serving)\b", re.I),
]


def extract_evidence_sentences(texts: List[Dict[str, str]], pattern: re.Pattern, limit: int = 3) -> List[Dict[str, str]]:
    """Return up to `limit` clean verbatim evidence snippets with their source author."""
    hits = []
    seen_authors = set()
    for item in texts:
        author = item.get("author", "")
        if author and author in seen_authors:
            continue
        txt = item.get("text", "")
        if not txt or not pattern.search(txt):
            continue
        sentences = re.split(r"(?<=[.!?])\s+", txt)
        matched_s = ""
        for s in sentences:
            s_clean = s.strip()
            if pattern.search(s_clean) and 20 <= len(s_clean) <= 220:
                matched_s = s_clean
                break
        if not matched_s:
            m = pattern.search(txt)
            start = max(0, m.start() - 70)
            end = min(len(txt), m.end() + 90)
            matched_s = txt[start:end].strip()
        hits.append({"source": item.get("source", "review"), "author": author, "quote": matched_s})
        if author:
            seen_authors.add(author)
        if len(hits) >= limit:
            break
    return hits


def compute_signals(record: Dict[str, Any]) -> Dict[str, Any]:
    """Build niche-agnostic, evidence-backed signal map for dynamic website sections."""
    attrs = record.get("about", {}).get("attributes", {}) or {}
    flat_attrs = [a.lower() for vals in attrs.values() for a in vals]
    owner_desc = (record.get("about", {}).get("owner_description") or "").strip()
    hours_info = record.get("hours", {}) or {}

    corpus: List[Dict[str, str]] = []
    if owner_desc:
        corpus.append({"source": "gbp_about", "author": "Business Description", "text": owner_desc})

    for q in record.get("qa", []) or []:
        if q.get("answer"):
            corpus.append({"source": "gbp_qa", "author": q.get("answer_author") or "Owner", "text": q["answer"]})

    for u in record.get("updates", []) or []:
        if u.get("text"):
            corpus.append({"source": "gbp_update", "author": "Owner Update", "text": u["text"]})

    for t in record.get("review_topics", []) or []:
        t_name = (t.get("topic") or "").strip()
        t_cnt = t.get("count") or 0
        if t_name:
            corpus.append({
                "source": "gbp_review_topic",
                "author": f"Topic ({t_cnt} reviews)" if t_cnt else "Topic",
                "text": f"{t_name} (mentioned in {t_cnt} reviews)",
            })

    positive_revs = [
        r for r in (record.get("reviews_deep") or [])
        if (r.get("rating") is None or r.get("rating") >= 4) and (r.get("text") or "").strip()
    ]
    for r in positive_revs:
        corpus.append({"source": "review", "author": r.get("author_name") or "Customer", "text": r["text"]})

    owner_responses = [
        r.get("owner_response", "").strip()
        for r in (record.get("reviews_deep") or [])
        if (r.get("owner_response") or "").strip()
    ]

    payments = []
    for cat, vals in attrs.items():
        if "payment" in cat.lower():
            payments.extend(vals)

    established_year = None
    years_in_business = None
    full_owner_and_rev = owner_desc + "\n" + "\n".join(c["text"] for c in corpus[:25])
    m_yr = YEARS_PATTERNS[0].search(full_owner_and_rev)
    if m_yr:
        yr = int(m_yr.group(1))
        if 1950 <= yr <= datetime.now().year:
            established_year = yr
    m_cnt = YEARS_PATTERNS[1].search(full_owner_and_rev)
    if m_cnt:
        yc = int(m_cnt.group(1))
        if 2 <= yc <= 80:
            years_in_business = yc

    signals: Dict[str, Any] = {}
    for sig_key, pat in SIGNAL_PATTERNS.items():
        ev = extract_evidence_sentences(corpus, pat, limit=3)
        sources = sorted({e["source"] for e in ev})
        enabled = len(ev) > 0

        if sig_key == "family_owned" and any("family" in a for a in flat_attrs):
            enabled = True
            if "gbp_about_badge" not in sources:
                sources.insert(0, "gbp_about_badge")
        elif sig_key == "veteran_owned" and any("veteran" in a for a in flat_attrs):
            enabled = True
            if "gbp_about_badge" not in sources:
                sources.insert(0, "gbp_about_badge")
        elif sig_key == "photo_online_estimates" and any("online estimate" in a for a in flat_attrs):
            enabled = True
            if "gbp_about_badge" not in sources:
                sources.insert(0, "gbp_about_badge")
        elif sig_key == "payment_transparency" and payments:
            enabled = True
            if "gbp_payments" not in sources:
                sources.insert(0, "gbp_payments")
        elif sig_key == "emergency_fast" and hours_info.get("is_24_7"):
            enabled = True
            if "gbp_hours_24_7" not in sources:
                sources.insert(0, "gbp_hours_24_7")

        signals[sig_key] = {
            "enabled": enabled,
            "confidence_count": len(ev) + (2 if any(s.startswith("gbp_") for s in sources) else 0),
            "sources": sources,
            "evidence": ev,
        }

    signals["owner_voice"] = {
        "enabled": bool(owner_desc or len(owner_responses) >= 1),
        "has_owner_description": bool(owner_desc),
        "owner_responses_count": len(owner_responses),
        "sample_responses": owner_responses[:3],
    }

    signals["meta"] = {
        "established_year": established_year,
        "years_in_business": years_in_business,
        "payments_accepted": payments,
        "is_24_7": bool(hours_info.get("is_24_7")),
        "weekend_hours": bool(hours_info.get("weekend_hours")),
        "has_social_profiles": bool(record.get("profiles")),
    }
    return signals


# ---------------------------------------------------------------------------
# Automatic Native Chrome Google Authentication
# ---------------------------------------------------------------------------

def _is_chrome_running_with_profile(profile_dir: Path) -> bool:
    """Return True if a native Chrome process is currently holding this profile_dir."""
    lock_file = profile_dir / "SingletonLock"
    if lock_file.exists() or lock_file.is_symlink():
        try:
            out = subprocess.check_output(["pgrep", "-f", str(profile_dir)], text=True)
            return bool(out.strip())
        except Exception:
            return False
    return False


def launch_native_chrome_login(profile_dir: Path, timeout_sec: int = 300) -> bool:
    """
    Launches the official installed Google Chrome with a dedicated user-data-dir
    so the user can sign in to Google normally (bypassing Playwright's
    'This browser or app may not be secure' block), and waits until Chrome is closed.
    """
    profile_dir.mkdir(parents=True, exist_ok=True)
    login_url = "https://accounts.google.com/ServiceLogin?hl=en&continue=https%3A%2F%2Fwww.google.com%2Fmaps%3Fhl%3Den"

    sys_name = platform.system()
    if sys_name == "Darwin":
        chrome_app = "/Applications/Google Chrome.app"
        if not os.path.exists(chrome_app):
            print(f"[GM1] ERROR: Official Google Chrome not found at {chrome_app}", flush=True)
            return False
        cmd = [
            "open", "-na", chrome_app,
            "--args",
            f"--user-data-dir={str(profile_dir)}",
            "--no-first-run",
            "--no-default-browser-check",
            login_url,
        ]
        subprocess.Popen(cmd)
    else:
        chrome_bin = next(
            (b for b in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser")
             if subprocess.call(["which", b], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0),
            None,
        )
        if not chrome_bin:
            print("[GM1] ERROR: Google Chrome binary not found on PATH.", flush=True)
            return False
        subprocess.Popen([
            chrome_bin,
            f"--user-data-dir={str(profile_dir)}",
            "--no-first-run",
            login_url,
        ])

    print("\n" + "=" * 66, flush=True)
    print("  [GM1] АВТОРИЗАЦИЯ В GOOGLE ДЛЯ ГЛУБОКОГО СБОРА ОТЗЫВОВ", flush=True)
    print("  1. Открылся официальный браузер Google Chrome.", flush=True)
    print("  2. Войдите в Google-аккаунт и дождитесь загрузки Google Maps.", flush=True)
    print("  3. ЗАКРОЙТЕ это окно Chrome (Cmd+Q или крестик) —", flush=True)
    print("     GM1 автоматически подхватит сессию и начнёт сбор 35+ отзывов!", flush=True)
    print("=" * 66 + "\n", flush=True)

    # Wait up to 15s for Chrome to spawn and lock the profile
    spawned = False
    for _ in range(30):
        if _is_chrome_running_with_profile(profile_dir):
            spawned = True
            break
        time.sleep(0.5)

    # Now wait for the user to finish signing in and close Chrome
    waited = 0.0
    if spawned:
        while _is_chrome_running_with_profile(profile_dir) and waited < timeout_sec:
            time.sleep(1.0)
            waited += 1.0
    else:
        # Fallback if Chrome launched detached without matching pgrep
        if sys.stdin.isatty():
            input("  >>> После входа и закрытия Chrome нажмите Enter для продолжения... ")
        else:
            time.sleep(20)

    # Clean up stale SingletonLock if Chrome exited abnormally
    time.sleep(1.0)
    print("[GM1] Chrome закрыт — продолжаем с сохранённой сессией.", flush=True)
    return True


def _profile_has_session_files(profile_dir: Path) -> bool:
    if not profile_dir.exists():
        return False
    return (profile_dir / "Default" / "Cookies").exists() or (profile_dir / "Default" / "Network" / "Cookies").exists()


# ---------------------------------------------------------------------------
# GM1 Deep Scraper Engine
# ---------------------------------------------------------------------------

class GM1Enricher:
    def __init__(
        self,
        profile_dir: Path = DEFAULT_CHROME_PROFILE_DIR,
        headless: bool = True,
        max_reviews: int = 35,
        use_auth: bool = True,
        force_reauth: bool = False,
    ):
        self.profile_dir = profile_dir
        self.headless = headless
        self.max_reviews = max_reviews
        self.use_auth = use_auth
        self.force_reauth = force_reauth
        self.playwright = None
        self.browser = None
        self.context: Optional[BrowserContext] = None
        self.is_authenticated = False

    async def _launch_context(self, use_persistent_profile: bool):
        if not self.playwright:
            self.playwright = await async_playwright().start()

        if use_persistent_profile and self.profile_dir.exists() and any(self.profile_dir.iterdir()):
            self.context = await self.playwright.chromium.launch_persistent_context(
                user_data_dir=str(self.profile_dir),
                channel="chrome",
                headless=self.headless,
                viewport={"width": 1440, "height": 960},
                locale="en-US",
                extra_http_headers={"Accept-Language": "en-US,en;q=0.9"},
                ignore_default_args=[
                    "--use-mock-keychain",
                    "--password-store=basic",
                    "--enable-automation",
                ],
                args=[
                    *(["--headless=new"] if self.headless else []),
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-infobars",
                ],
            )
        else:
            self.browser = await self.playwright.chromium.launch(
                headless=self.headless,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--window-size=1440,960",
                ],
            )
            ctx_kwargs: Dict[str, Any] = {
                "viewport": {"width": 1440, "height": 960},
                "user_agent": (
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
                ),
                "locale": "en-US",
                "extra_http_headers": {"Accept-Language": "en-US,en;q=0.9"},
            }
            if use_persistent_profile and AUTH_FILE.exists():
                ctx_kwargs["storage_state"] = str(AUTH_FILE)
            self.context = await self.browser.new_context(**ctx_kwargs)

        await self.context.route(
            re.compile(r"(\.png|\.jpg|\.jpeg|\.webp|\.gif|\.woff|\.woff2|\.ttf|google-analytics|doubleclick|maps/vt)"),
            lambda route: route.abort(),
        )

    async def _close_context_only(self):
        for obj in (self.context, self.browser):
            if obj:
                try:
                    await obj.close()
                except Exception:
                    pass
        self.context = None
        self.browser = None

    async def _verify_google_signed_in(self) -> bool:
        """Open Google Maps briefly and verify whether a Google Account is signed in."""
        try:
            cookies = await self.context.cookies("https://www.google.com")
            cookie_names = {c.get("name") for c in cookies}
            if cookie_names & {"SID", "SAPISID", "__Secure-1PSID", "__Secure-3PSID"}:
                return True
        except Exception:
            pass
        page = await self.context.new_page()
        try:
            if HAS_STEALTH:
                await Stealth().apply_stealth_async(page)
            await page.goto("https://www.google.com/maps?hl=en", timeout=25000, wait_until="domcontentloaded")
            await asyncio.sleep(1.8)
            signed_in = await page.evaluate("""() => {
                // Signed-in users have a Google Account avatar link/button and NO 'Sign in' button
                const acct = document.querySelector("a[aria-label*='Google Account' i], button[aria-label*='Google Account' i], img.gb_O, a[href*='SignOutOptions']");
                const signIn = document.querySelector("a[href*='ServiceLogin'], a.gb_Va, button[aria-label='Sign in']");
                if (acct) return true;
                if (signIn) return false;
                return false;
            }""")
            return bool(signed_in)
        except Exception:
            return False
        finally:
            try:
                await page.close()
            except Exception:
                pass

    async def start(self):
        if not self.use_auth:
            await self._launch_context(use_persistent_profile=False)
            self.is_authenticated = False
            print("[GM1] Mode: GUEST (--no-auth) -> 5 reviews + all Review Topic chips + hours/about", flush=True)
            return

        # Step 1: If forced reauth or profile doesn't have session cookies yet -> open native Chrome right away!
        if self.force_reauth or (not _profile_has_session_files(self.profile_dir) and not AUTH_FILE.exists()):
            launch_native_chrome_login(self.profile_dir)

        # Step 2: Launch Playwright with the authenticated profile and verify login is active
        await self._launch_context(use_persistent_profile=True)
        self.is_authenticated = await self._verify_google_signed_in()

        # Step 3: If cookies expired / user wasn't signed in yet -> close context, launch native Chrome, re-verify!
        if not self.is_authenticated:
            print("[GM1] Google-сессия не найдена или истекла — запускаем авторизацию в Chrome...", flush=True)
            await self._close_context_only()
            launch_native_chrome_login(self.profile_dir)
            await self._launch_context(use_persistent_profile=True)
            self.is_authenticated = await self._verify_google_signed_in()

        if self.is_authenticated:
            print(f"[GM1] Auth: SIGNED IN (deep review scroll up to {self.max_reviews} reviews/company!)", flush=True)
        else:
            print("[GM1] Auth: NOT SIGNED IN (fallback to 5 reviews + all Review Topic chips + hours/about)", flush=True)

    async def close(self):
        await self._close_context_only()
        if self.playwright:
            try:
                await self.playwright.stop()
            except Exception:
                pass
            self.playwright = None

    def _normalize_url(self, url: str) -> str:
        if "hl=" in url:
            return re.sub(r"([?&])hl=[^&]+", r"\1hl=en", url)
        return url + ("&hl=en" if "?" in url else "?hl=en")

    async def _dismiss_consent(self, page: Page):
        try:
            btn = page.locator("button:has-text('Accept all'), button:has-text('Reject all'), button:has-text('Agree')").first
            if await btn.count() > 0:
                await btn.click(timeout=1500)
                await asyncio.sleep(0.5)
        except Exception:
            pass

    async def _extract_overview(self, page: Page) -> Dict[str, Any]:
        try:
            oh_btn = page.locator("button[data-item-id*='oh'], div[aria-label*='Hours'], span[aria-label*='Hours']").first
            if await oh_btn.count() > 0:
                await oh_btn.click(timeout=1500)
                await asyncio.sleep(0.35)
        except Exception:
            pass

        try:
            for _ in range(3):
                await page.evaluate("""() => {
                    const pane = document.querySelector("div.m6QErb.DxyBCb.kA9KIf.dS8AEf") || document.querySelector("div[role='main']");
                    if (pane) pane.scrollBy(0, 900);
                }""")
                await asyncio.sleep(0.3)
            await page.evaluate("""() => {
                const pane = document.querySelector("div.m6QErb.DxyBCb.kA9KIf.dS8AEf") || document.querySelector("div[role='main']");
                if (pane) pane.scrollTo(0, 0);
            }""")
            await asyncio.sleep(0.2)
        except Exception:
            pass

        data = await page.evaluate("""() => {
            const clean = (s) => (s || "").replace(/[\\ue000-\\uf8ff]/g, "").replace(/\\s+/g, " ").trim();

            const catBtn = document.querySelector("button.DkEaL, button[jsaction*='category']");
            const primaryCategory = catBtn ? clean(catBtn.innerText) : "";

            const addrEl = document.querySelector("button[data-item-id='address']");
            const address = addrEl ? clean(addrEl.innerText) : "";

            let serviceArea = "";
            const saEl = document.querySelector("button[data-item-id='service_area'], div[data-item-id='service_area']");
            if (saEl) {
                serviceArea = clean(saEl.innerText);
            } else {
                const infoBtns = Array.from(document.querySelectorAll("button[data-item-id], div.Io6YTe"));
                for (const el of infoBtns) {
                    const t = clean(el.innerText);
                    if (/^Serves\\s+/i.test(t) && t.length < 140) {
                        serviceArea = t;
                        break;
                    }
                }
            }

            const schedule = {};
            const days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
            const rows = Array.from(document.querySelectorAll("table.eK4R0e tr, table.WgFkxc tr"));
            for (const tr of rows) {
                const cells = Array.from(tr.querySelectorAll("td"));
                if (cells.length >= 2) {
                    const d = clean(cells[0].innerText);
                    const h = clean(cells[1].innerText);
                    if (d && h) schedule[d] = h;
                }
            }
            let hoursAria = "";
            const ohEl = document.querySelector("[aria-label*='Monday'], [aria-label*='Open 24 hours'], button[data-item-id*='oh']");
            if (ohEl) {
                hoursAria = clean(ohEl.getAttribute("aria-label") || ohEl.innerText);
            }
            if (Object.keys(schedule).length === 0 && hoursAria) {
                for (const d of days) {
                    const re = new RegExp(d + "[,:\\\\s]+([^;]+)", "i");
                    const m = hoursAria.match(re);
                    if (m) schedule[d] = clean(m[1]);
                }
            }

            const webEl = document.querySelector("a[data-item-id='authority']");
            const website = webEl ? (webEl.getAttribute("href") || "") : "";

            const profiles = {};
            const socialDomains = {
                facebook: "facebook.com",
                instagram: "instagram.com",
                linkedin: "linkedin.com",
                youtube: "youtube.com",
                x: "x.com",
                twitter: "twitter.com",
                yelp: "yelp.com",
                bbb: "bbb.org",
                nextdoor: "nextdoor.com",
                tiktok: "tiktok.com",
            };
            const allLinks = Array.from(document.querySelectorAll("a[href]"));
            for (const a of allLinks) {
                let href = a.getAttribute("href") || "";
                const qm = href.match(/[?&](?:q|url)=([^&]+)/);
                if (href.includes("google.com/url") && qm) {
                    try { href = decodeURIComponent(qm[1]); } catch(e) {}
                }
                const low = href.toLowerCase();
                if (!low.startsWith("http") || low.includes("google.com/maps") || low.includes("accounts.google")) continue;
                for (const [k, dom] of Object.entries(socialDomains)) {
                    if (low.includes(dom) && !profiles[k]) {
                        profiles[k] = href;
                    }
                }
            }

            let overviewSummary = "";
            const sumEl = document.querySelector("div.PYvSYb, div.WeS02d");
            if (sumEl) overviewSummary = clean(sumEl.innerText);

            const qa = [];
            const qaBlocks = Array.from(document.querySelectorAll("div.tXNTee, div.E7nO4c, div[jslog*='question']"));
            for (const qb of qaBlocks) {
                const txt = clean(qb.innerText);
                if (txt.length > 15 && txt.includes("?")) {
                    qa.push({ raw: txt });
                }
            }

            const updates = [];
            const postEls = Array.from(document.querySelectorAll("div.s4ghve, div.C8TUKc, div.F7nN4b"));
            for (const pe of postEls) {
                const txt = clean(pe.innerText);
                if (txt.length >= 25 && txt.length <= 1200) {
                    updates.push({ text: txt });
                }
            }

            return {
                primary_category: primaryCategory,
                address,
                service_area: serviceArea,
                hours_schedule: schedule,
                hours_aria: hoursAria,
                website,
                profiles,
                overview_summary: overviewSummary,
                qa_raw: qa,
                updates,
            };
        }""")

        sched = data.get("hours_schedule") or {}
        sched_blob = " ".join(f"{k}: {v}" for k, v in sched.items()) + " " + (data.get("hours_aria") or "")
        is_24_7 = bool(re.search(r"open\s+24\s+hours", sched_blob, re.I))
        sat = (sched.get("Saturday") or "").lower()
        sun = (sched.get("Sunday") or "").lower()
        weekend_hours = (bool(sat) and "closed" not in sat) or (bool(sun) and "closed" not in sun)

        return {
            "primary_category": data.get("primary_category", ""),
            "address": data.get("address", ""),
            "service_area": data.get("service_area", ""),
            "website": data.get("website", ""),
            "profiles": data.get("profiles", {}),
            "overview_summary": data.get("overview_summary", ""),
            "hours": {
                "schedule": sched,
                "raw": data.get("hours_aria", ""),
                "is_24_7": is_24_7,
                "weekend_hours": weekend_hours,
            },
            "qa": data.get("qa_raw", []),
            "updates": data.get("updates", []),
        }

    async def _extract_about(self, page: Page) -> Dict[str, Any]:
        about_tab = page.locator("button[role='tab'][aria-label*='About' i], button[role='tab']:has-text('About')").first
        if await about_tab.count() == 0:
            return {"owner_description": "", "attributes": {}}

        try:
            await about_tab.click(timeout=2500)
            await asyncio.sleep(0.7)
        except Exception:
            return {"owner_description": "", "attributes": {}}

        return await page.evaluate("""() => {
            const clean = (s) => (s || "").replace(/[\\ue000-\\uf8ff]/g, "").replace(/\\s+/g, " ").trim();

            let ownerDesc = "";
            const descEls = Array.from(document.querySelectorAll("div.PbZDve span.HlvSq, div.PYvSYb, span.HlvSq"));
            for (const el of descEls) {
                const t = clean(el.innerText);
                if (t.length > ownerDesc.length && t.length >= 20) {
                    ownerDesc = t;
                }
            }

            const attributes = {};
            const sections = Array.from(document.querySelectorAll("div.iP2t7d"));
            for (const sec of sections) {
                const h = sec.querySelector("h2");
                const cat = h ? clean(h.innerText) : "Other";
                const items = [];
                const lis = Array.from(sec.querySelectorAll("li.hpLkke, li"));
                for (const li of lis) {
                    const rawTxt = li.innerText || "";
                    if (rawTxt.includes("\\ue033")) continue;
                    const aria = (li.getAttribute("aria-label") || "").toLowerCase();
                    const span = li.querySelector("span[aria-label]") || li;
                    const sAria = (span.getAttribute("aria-label") || "").toLowerCase();
                    const text = clean(rawTxt);
                    if (!text) continue;
                    if (aria.startsWith("no ") || sAria.startsWith("no ") || aria.includes("does not") || sAria.includes("does not")) {
                        continue;
                    }
                    items.push(text);
                }
                if (items.length > 0) {
                    attributes[cat] = items;
                }
            }

            return { owner_description: ownerDesc, attributes };
        }""")

    async def _extract_deep_reviews(self, page: Page) -> Dict[str, Any]:
        rev_tab = page.locator("button[role='tab'][aria-label*='Reviews' i], button[role='tab']:has-text('Reviews')").first
        if await rev_tab.count() == 0:
            return {"review_topics": [], "reviews_deep": []}

        try:
            await rev_tab.click(timeout=2500)
            await asyncio.sleep(1.0)
        except Exception:
            return {"review_topics": [], "reviews_deep": []}

        # 1. Extract Review Topic Chips strictly inside main review panel
        topics = await page.evaluate("""() => {
            const clean = (s) => (s || "").replace(/[\\ue000-\\uf8ff]/g, "").replace(/\\s+/g, " ").trim();
            const main = document.querySelector("div[role='main']") || document;
            const chips = [];
            const seen = new Set();
            const btns = Array.from(main.querySelectorAll("button.y8MoVd[aria-label*='mentioned in' i], button.e2moi[aria-label*='mentioned in' i], button[role='radio'][aria-label*='mentioned in' i]"));
            for (const b of btns) {
                const aria = clean(b.getAttribute("aria-label") || "");
                const m = aria.match(/^(.+?),\\s*mentioned\\s+in\\s+(\\d+)\\s+reviews?/i);
                if (m) {
                    const topicName = m[1].trim();
                    const key = topicName.toLowerCase();
                    if (!seen.has(key)) {
                        seen.add(key);
                        chips.push({ topic: topicName, count: parseInt(m[2], 10) });
                    }
                }
            }
            return chips;
        }""")

        # 2. Scroll the VISIBLE active Reviews pane until max_reviews or end of list
        prev_count = 0
        stagnant_rounds = 0
        max_scrolls = max(8, self.max_reviews // 2 + 6)
        for _ in range(max_scrolls):
            cur_count = await page.evaluate("""() => {
                document.querySelectorAll("button.w8nwRe, button[aria-label='See more']").forEach(b => {
                    try { b.click(); } catch(e) {}
                });
                const panes = Array.from(document.querySelectorAll("div.m6QErb.DxyBCb.kA9KIf.dS8AEf"))
                    .filter(el => el.offsetParent !== null && el.scrollHeight > el.clientHeight);
                const pane = panes.sort((a, b) => b.scrollHeight - a.scrollHeight)[0] || document.querySelector("div[role='main']");
                if (pane) pane.scrollTop = pane.scrollHeight;
                return document.querySelectorAll("div.jftiEf").length;
            }""")
            if cur_count >= self.max_reviews:
                break
            if cur_count == prev_count:
                stagnant_rounds += 1
                if stagnant_rounds >= (3 if self.is_authenticated else 2):
                    break
            else:
                stagnant_rounds = 0
            prev_count = cur_count
            await asyncio.sleep(0.65 if self.is_authenticated else 0.4)

        # Final expand + extraction with strict star parsing and div.MyEned text selector
        reviews = await page.evaluate("""(maxRevs) => {
            document.querySelectorAll("button.w8nwRe, button[aria-label='See more']").forEach(b => {
                try { b.click(); } catch(e) {}
            });
            const clean = (s) => (s || "").replace(/[\\ue000-\\uf8ff]/g, "").replace(/\\s+/g, " ").trim();
            const cards = Array.from(document.querySelectorAll("div.jftiEf")).slice(0, maxRevs);
            const out = [];
            for (const c of cards) {
                const authorEl = c.querySelector("div.d4r55");
                const author = authorEl ? clean(authorEl.innerText) : "";
                if (!author) continue;

                let rating = null;
                const starEl = c.querySelector("span.kvMYJc[aria-label], span[role='img'][aria-label*='star' i]");
                if (starEl) {
                    const m = (starEl.getAttribute("aria-label") || "").match(/([1-5](?:\\.\\d)?)/);
                    if (m) rating = parseFloat(m[1]);
                }

                const dateEl = c.querySelector("span.rsqaWe");
                const dateText = dateEl ? clean(dateEl.innerText) : "";

                let text = "";
                const textEl = c.querySelector("div.MyEned span.wiI7fc, span.wiI7fc, div.MyEned");
                if (textEl) {
                    text = clean(textEl.innerText).replace(/\\s*More$/, "").trim();
                }

                let ownerResp = "";
                const respBody = c.querySelector("div.CDe7pd div.wiI7fc, div.CDe7pd span.wiI7fc");
                if (respBody) {
                    ownerResp = clean(respBody.innerText);
                } else {
                    const respBox = c.querySelector("div.CDe7pd");
                    if (respBox) {
                        ownerResp = clean(respBox.innerText)
                            .replace(/^Response from the owner\\s+[^\\n]*?(?:ago|days?|weeks?|months?|years?)\\s*/i, "")
                            .trim();
                    }
                }

                const photoCount = c.querySelectorAll("button.Tya61d, button[style*='background-image']").length;
                const reviewId = c.getAttribute("data-review-id") || "";

                out.push({
                    review_id: reviewId,
                    author_name: author,
                    rating,
                    date_text: dateText,
                    text,
                    owner_response: ownerResp,
                    photo_count: photoCount,
                });
            }
            return out;
        }""", self.max_reviews)

        return {"review_topics": topics, "reviews_deep": reviews}

    async def enrich_one(self, item: Dict[str, Any]) -> Dict[str, Any]:
        slug = item.get("slug") or re.sub(r"[^a-z0-9]+", "-", (item.get("name") or "company").lower()).strip("-")
        url = self._normalize_url(item["maps_url"])
        page = await self.context.new_page()
        t0 = time.time()
        try:
            if HAS_STEALTH:
                await Stealth().apply_stealth_async(page)

            await page.goto(url, timeout=30000, wait_until="domcontentloaded")
            await self._dismiss_consent(page)

            try:
                await page.wait_for_selector("h1.DUwDvf, button[role='tab']", timeout=10000)
            except Exception:
                pass
            await asyncio.sleep(0.8)

            overview = await self._extract_overview(page)
            about = await self._extract_about(page)
            rev_pack = await self._extract_deep_reviews(page)

            if not about.get("owner_description") and overview.get("overview_summary"):
                about["owner_description"] = overview["overview_summary"]

            record = {
                "company_id": item.get("company_id"),
                "slug": slug,
                "name": item.get("name", ""),
                "city": item.get("city", ""),
                "state": item.get("state", ""),
                "maps_url": url,
                "gm1_auth": self.is_authenticated,
                "enriched_at": datetime.now(timezone.utc).isoformat(),
                "elapsed_sec": round(time.time() - t0, 1),
                "primary_category": overview["primary_category"],
                "address": overview["address"],
                "service_area": overview["service_area"],
                "website": overview["website"],
                "profiles": overview["profiles"],
                "hours": overview["hours"],
                "about": about,
                "qa": overview["qa"],
                "updates": overview["updates"],
                "review_topics": rev_pack["review_topics"],
                "reviews_deep_count": len(rev_pack["reviews_deep"]),
                "reviews_deep": rev_pack["reviews_deep"],
                "error": None,
            }
            record["signals"] = compute_signals(record)
            return record

        except Exception as e:
            return {
                "slug": slug,
                "name": item.get("name", ""),
                "maps_url": url,
                "gm1_auth": self.is_authenticated,
                "enriched_at": datetime.now(timezone.utc).isoformat(),
                "elapsed_sec": round(time.time() - t0, 1),
                "error": str(e),
            }
        finally:
            try:
                await page.close()
            except Exception:
                pass


# ---------------------------------------------------------------------------
# Input / Output Helpers (JSON or SQLite)
# ---------------------------------------------------------------------------

def load_targets(input_path: Path) -> List[Dict[str, Any]]:
    if input_path.suffix.lower() == ".json":
        raw = json.loads(input_path.read_text(encoding="utf-8"))
        items = raw if isinstance(raw, list) else raw.get("leads", [])
        targets = []
        for it in items:
            murl = it.get("mapsUrl") or it.get("maps_url") or ""
            if not murl.startswith("http"):
                continue
            targets.append({
                "slug": it.get("slug") or re.sub(r"[^a-z0-9]+", "-", (it.get("name") or "").lower()).strip("-"),
                "name": it.get("name", ""),
                "city": it.get("city", ""),
                "state": it.get("state", ""),
                "maps_url": murl,
            })
        return targets

    if input_path.suffix.lower() in (".db", ".sqlite", ".sqlite3"):
        conn = sqlite3.connect(input_path)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT id, name, city, state, maps_url FROM companies WHERE coalesce(maps_url, '') LIKE 'http%' ORDER BY id"
        ).fetchall()
        conn.close()
        seen_slugs: Dict[str, int] = {}
        targets = []
        for r in rows:
            base = re.sub(r"[^a-z0-9]+", "-", (r["name"] or "").lower()).strip("-") or f"company-{r['id']}"
            slug = base
            if slug in seen_slugs:
                st = re.sub(r"[^a-z0-9]+", "", (r["state"] or "").lower())
                cand = f"{base}-{st}" if st else f"{base}-{r['id']}"
                slug = cand if cand not in seen_slugs else f"{base}-{r['id']}"
            seen_slugs[slug] = r["id"]
            targets.append({
                "company_id": r["id"],
                "slug": slug,
                "name": r["name"],
                "city": r["city"] or "",
                "state": r["state"] or "",
                "maps_url": r["maps_url"],
            })
        return targets

    raise ValueError(f"Unsupported input format: {input_path}")


async def run_pipeline(args):
    input_path = Path(args.input).resolve()
    output_path = Path(args.output).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    profile_dir = Path(args.profile).resolve()

    targets = load_targets(input_path)
    if args.slug:
        wanted = {s.strip() for s in args.slug.split(",") if s.strip()}
        targets = [t for t in targets if t["slug"] in wanted]

    existing: Dict[str, Dict[str, Any]] = {}
    if args.resume and output_path.exists():
        try:
            prev = json.loads(output_path.read_text(encoding="utf-8"))
            if isinstance(prev, list):
                for rec in prev:
                    if rec.get("slug") and not rec.get("error"):
                        existing[rec["slug"]] = rec
        except Exception:
            pass

    pending = [t for t in targets if t["slug"] not in existing]
    if args.limit and args.limit > 0:
        pending = pending[: args.limit]

    print(
        f"[GM1] Targets: {len(targets)} | Already done: {len(existing)} | "
        f"Running now: {len(pending)} (max_reviews={args.max_reviews}, auth={'OFF' if args.no_auth else 'AUTO'})",
        flush=True,
    )
    if not pending:
        print("[GM1] Nothing to process.", flush=True)
        return

    enricher = GM1Enricher(
        profile_dir=profile_dir,
        headless=not args.headed,
        max_reviews=args.max_reviews,
        use_auth=not args.no_auth,
        force_reauth=args.reauth,
    )
    await enricher.start()
    results_map = dict(existing)
    try:
        for idx, item in enumerate(pending, 1):
            rec = await enricher.enrich_one(item)
            results_map[rec["slug"]] = rec

            ordered = [results_map[t["slug"]] for t in targets if t["slug"] in results_map]
            output_path.write_text(json.dumps(ordered, ensure_ascii=False, indent=2), encoding="utf-8")

            if rec.get("error"):
                print(f"  [{idx}/{len(pending)}] ERR {rec['slug']}: {rec['error']}", flush=True)
            else:
                sigs = rec.get("signals", {})
                active_sigs = [k for k, v in sigs.items() if isinstance(v, dict) and v.get("enabled")]
                attrs_cnt = sum(len(v) for v in (rec.get("about", {}).get("attributes") or {}).values())
                profs = list((rec.get("profiles") or {}).keys())
                print(
                    f"  [{idx}/{len(pending)}] OK  {rec['slug']} ({rec['elapsed_sec']}s) | "
                    f"cat='{rec['primary_category']}' | hrs={len(rec['hours']['schedule'])}d "
                    f"(24/7={rec['hours']['is_24_7']}) | about_attrs={attrs_cnt} | "
                    f"desc={len(rec['about']['owner_description'])}ch | topics={len(rec['review_topics'])} | "
                    f"revs={rec['reviews_deep_count']} | profiles={profs} | signals={active_sigs}",
                    flush=True,
                )

            if idx < len(pending):
                await asyncio.sleep(random.uniform(args.delay_min, args.delay_max))
    finally:
        await enricher.close()

    print(f"\n[GM1] Saved {len(results_map)} enriched records -> {output_path}", flush=True)


def main():
    parser = argparse.ArgumentParser(description="GM1 — Zonus Pass-2 Deep Google Maps Enricher (Auto-Auth)")
    parser.add_argument("--input", default="site_data/leads_150.json", help="Input JSON or SQLite DB path")
    parser.add_argument("--output", default="site_data/gm1_enriched.json", help="Output JSON path")
    parser.add_argument("--profile", default=str(DEFAULT_CHROME_PROFILE_DIR), help="Persistent Chrome profile dir for Google auth")
    parser.add_argument("--limit", type=int, default=0, help="Max companies to process in this run (0 = all)")
    parser.add_argument("--slug", default="", help="Comma-separated slug(s) to enrich")
    parser.add_argument("--resume", action="store_true", help="Skip slugs already present in output JSON")
    parser.add_argument("--max-reviews", type=int, default=35, help="Target number of reviews per company (default 35)")
    parser.add_argument("--reauth", action="store_true", help="Force opening Google Chrome to sign in before scraping")
    parser.add_argument("--no-auth", action="store_true", help="Skip Google login (guest mode: 5 reviews + all topic chips)")
    parser.add_argument("--delay-min", type=float, default=1.0, help="Min polite delay between profiles (sec)")
    parser.add_argument("--delay-max", type=float, default=2.2, help="Max polite delay between profiles (sec)")
    parser.add_argument("--headed", action="store_true", help="Run Playwright Chromium visibly (non-headless)")
    args = parser.parse_args()
    asyncio.run(run_pipeline(args))


if __name__ == "__main__":
    main()
