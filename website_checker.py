"""
Website status and deficiency detector v5 (Fail-Closed + Browser Verification)
for Google Maps lead generation across all Zonus local-trade projects.

Target criteria (passed_filter = True ONLY when verified):
  1. no_website — empty or not provided in Google Maps
  2. facebook   — Facebook page used as website (facebook.com, fb.me, fb.com)
  3. aggregator — directory or free builder subdomain (Yelp, Angi, Thumbtack,
                  HomeAdvisor, BBB, Houzz, business.site, wixsite.com, godaddysites.com, etc.)
  4. broken     — CONFIRMED dead website:
                  * DNS NXDOMAIN (domain does not exist), OR
                  * Confirmed dead / 404 / 410 / 5xx / expired SSL / parked domain
                    verified by real headless Chromium (Playwright)

v5 Fail-Closed Rule:
  - Raw HTTP client errors (`ServerDisconnectedError`, `TimeoutError`, `HTTP 403/406/429` WAF,
    Cloudflare challenge, JS-only SPA shells) are NEVER blindly marked `broken`!
  - Ambiguous HTTP results are escalated to real headless Chromium (Playwright) for
    verification. If Chromium renders live content OR hits a Cloudflare/WAF anti-bot page
    (proving an active hosted site), it is marked `active_custom` (`passed_filter = False`).
"""

import asyncio
import re
import socket
from typing import Optional, Tuple
from urllib.parse import urlparse

import aiohttp
from pydantic import BaseModel

CHECKER_VERSION = "v5"

FACEBOOK_DOMAINS = {
    "facebook.com",
    "www.facebook.com",
    "m.facebook.com",
    "web.facebook.com",
    "fb.com",
    "www.fb.com",
    "fb.me",
}

AGGREGATOR_DOMAINS = {
    "yelp.com",
    "angi.com",
    "angieslist.com",
    "thumbtack.com",
    "homeadvisor.com",
    "bbb.org",
    "houzz.com",
    "porch.com",
    "yellowpages.com",
    "yellowbook.com",
    "superpages.com",
    "manta.com",
    "nextdoor.com",
    "bark.com",
    "buildzoom.com",
    "chamberofcommerce.com",
    "merchantcircle.com",
    "citysearch.com",
    "dexknows.com",
    "mapquest.com",
    "alignable.com",
    "judysbook.com",
    "local.com",
    "uspto.report",
    "zoominfo.com",
    "kompass.com",
    "spoke.com",
    "dandb.com",
    "instagram.com",
    "linkedin.com",
    "youtube.com",
    "tiktok.com",
}

FREE_BUILDER_DOMAINS = {
    "business.site",
    "google.com/business",
    "sites.google.com",
    "wixsite.com",
    "weebly.com",
    "wordpress.com",
    "blogspot.com",
    "site123.me",
    "carrd.co",
    "godaddysites.com",
    "strikingly.com",
    "mystrikingly.com",
    "squarespace.com",
    "webflow.io",
    "jimdosite.com",
    "canva.site",
    "linktr.ee",
    "linktree.com",
    "flowcode.com",
}

PARKED_DOMAIN_PHRASES = [
    "domain is for sale",
    "this domain is for sale",
    "buy this domain",
    "hugedomains",
    "domain parking",
    "parked free",
    "godaddy parking",
    "domain may be for sale",
    "this domain has expired",
    "domain has expired",
    "renew this domain",
    "account suspended",
    "this account has been suspended",
    "default web site page",
    "cpanel default page",
    "inquire about this domain",
    "parked courtesy of",
    "sedo.com",
    "afternic.com",
    "dan.com",
    "website is coming soon",
    "coming soon - check back soon",
    "site not found",
    "404 page not found",
    "page not found",
    "looks like this domain isn't connected",
    "domain isn't connected to a website",
    "this site can’t be reached",
    "this site can't be reached",
    "website expired",
    "suspended page",
]

# Phrases proving an active site protected by WAF / Cloudflare (NOT broken!)
WAF_ALIVE_PHRASES = [
    "just a moment...",
    "checking your browser",
    "attention required! | cloudflare",
    "cloudflare ray id",
    "verify you are human",
    "ddos protection by",
    "access denied",
    "sucuri website firewall",
    "incapsula incident",
    "wordfence",
]

BROWSER_HARD_ERRORS = (
    "ERR_NAME_NOT_RESOLVED",
    "ERR_CONNECTION_REFUSED",
    "ERR_CERT_DATE_INVALID",
    "ERR_CERT_COMMON_NAME_INVALID",
    "ERR_CERT_AUTHORITY_INVALID",
    "ERR_SSL_PROTOCOL_ERROR",
    "ERR_SSL_VERSION_OR_CIPHER_MISMATCH",
    "ERR_ADDRESS_UNREACHABLE",
    "ERR_EMPTY_RESPONSE",
)


class WebsiteCheckResult(BaseModel):
    url: str
    passed_filter: bool           # True ONLY if confirmed: no_website / facebook / aggregator / broken
    status_type: str              # "no_website", "broken", "facebook", "aggregator", "active_custom"
    status_code: Optional[int] = None
    final_url: Optional[str] = None
    details: str = ""
    verified_by: str = "fast_rule"  # "fast_rule", "dns", "http", "chromium"
    checker_version: str = CHECKER_VERSION


def _extract_domain(url: str) -> str:
    if not url:
        return ""
    u = url.strip()
    if not u.startswith(("http://", "https://")):
        u = "https://" + u
    parsed = urlparse(u)
    domain = (parsed.hostname or parsed.netloc or "").lower().strip(".")
    if domain.startswith("www."):
        domain = domain[4:]
    return domain


def is_facebook_domain(domain: str) -> bool:
    if not domain:
        return False
    return any(domain == fb or domain.endswith("." + fb) for fb in FACEBOOK_DOMAINS)


def is_aggregator_or_builder(domain: str) -> Tuple[bool, str]:
    if not domain:
        return False, ""
    for agg in AGGREGATOR_DOMAINS:
        if domain == agg or domain.endswith("." + agg):
            return True, f"Aggregator/social directory ({agg})"
    for builder in FREE_BUILDER_DOMAINS:
        if domain == builder or domain.endswith("." + builder):
            return True, f"Free website builder ({builder})"
    return False, ""


def check_parked_content(visible_text: str, title: str = "") -> Tuple[bool, str]:
    """
    Detect domain parking / expired / suspended pages on VISIBLE text only.
    Long real websites (> 1800 visible chars) are never flagged by loose phrases.
    """
    clean_vis = re.sub(r"\s+", " ", (visible_text or "")).strip()
    combo = f"{title} {clean_vis[:3000]}".lower()

    # Strong markers valid at any length
    strong = (
        "this account has been suspended",
        "account suspended",
        "domain is for sale",
        "this domain is for sale",
        "this domain has expired",
        "domain has expired",
        "looks like this domain isn't connected",
        "domain isn't connected to a website",
        "hugedomains",
        "godaddy parking",
        "parked courtesy of",
        "cpanel default page",
        "default web site page",
    )
    for phrase in strong:
        if phrase in combo:
            return True, f"Parked/expired/suspended page: '{phrase}'"

    # Softer markers only when the rendered page has very little visible text (< 1200 chars)
    if len(clean_vis) < 1200:
        for phrase in PARKED_DOMAIN_PHRASES:
            if phrase in combo:
                return True, f"Parked/coming-soon/404 page: '{phrase}'"
    return False, ""


def is_waf_protected(text: str, title: str = "") -> bool:
    combo = f"{title} {(text or '')[:3000]}".lower()
    return any(p in combo for p in WAF_ALIVE_PHRASES)


def _dns_resolves(domain: str) -> Optional[bool]:
    """
    Returns False ONLY on authoritative NXDOMAIN / EAI_NONAME for both bare & www domain.
    Returns True if DNS resolves, None on transient DNS timeout.
    """
    if not domain:
        return False
    for host in (domain, f"www.{domain}"):
        try:
            socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
            return True
        except socket.gaierror as e:
            # EAI_NONAME (-2 / 8 on macOS) = domain does not exist
            if e.errno in (socket.EAI_NONAME, 8, -2, -5):
                continue
            return None
        except Exception:
            return None
    return False


async def _dns_resolves_async(domain: str) -> Optional[bool]:
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, _dns_resolves, domain)


async def verify_website_with_browser(
    raw_url: str,
    browser_context=None,
    timeout_ms: int = 15000,
) -> WebsiteCheckResult:
    """
    Stage-2 authoritative verification using real headless Chromium (Playwright).
    If browser_context is provided, reuses it (fast batch mode in Site1);
    otherwise launches a short-lived Chromium instance automatically.
    """
    test_urls = []
    u = raw_url.strip()
    if u.startswith(("http://", "https://")):
        test_urls.append(u)
        alt = u.replace("https://", "http://", 1) if u.startswith("https://") else u.replace("http://", "https://", 1)
        test_urls.append(alt)
    else:
        test_urls = ["https://" + u, "http://" + u]

    owned_pw = None
    owned_browser = None
    ctx = browser_context
    if ctx is None:
        from playwright.async_api import async_playwright
        owned_pw = await async_playwright().start()
        owned_browser = await owned_pw.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
        )
        ctx = await owned_browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
            ),
            locale="en-US",
        )

    last_err = ""
    last_code = None
    last_final = test_urls[0]

    try:
        for attempt_url in test_urls:
            page = await ctx.new_page()
            try:
                # Abort heavy video/audio/fonts to keep verification fast
                await page.route(
                    re.compile(r"\.(mp4|webm|mov|avi|mp3|wav|woff2?|ttf|eot)(\?|$)", re.I),
                    lambda route: route.abort(),
                )
                resp = await page.goto(attempt_url, wait_until="domcontentloaded", timeout=timeout_ms)
                await asyncio.sleep(1.8)  # allow JS frameworks (Wix/Squarespace/React) to hydrate

                status_code = resp.status if resp else None
                final_url = page.url
                final_domain = _extract_domain(final_url)
                last_code = status_code
                last_final = final_url

                if is_facebook_domain(final_domain):
                    return WebsiteCheckResult(
                        url=raw_url, passed_filter=True, status_type="facebook",
                        status_code=status_code, final_url=final_url,
                        details=f"Redirects to Facebook ({final_domain})", verified_by="chromium",
                    )

                is_agg, agg_reason = is_aggregator_or_builder(final_domain)
                if is_agg:
                    return WebsiteCheckResult(
                        url=raw_url, passed_filter=True, status_type="aggregator",
                        status_code=status_code, final_url=final_url,
                        details=f"Redirects to {agg_reason}", verified_by="chromium",
                    )

                info = await page.evaluate("""() => ({
                    title: document.title || "",
                    text: (document.body && document.body.innerText) ? document.body.innerText.slice(0, 6000) : "",
                    htmlLen: document.documentElement ? document.documentElement.innerHTML.length : 0
                })""")
                title = (info.get("title") or "").strip()
                vis_text = re.sub(r"\s+", " ", (info.get("text") or "")).strip()

                # WAF / Cloudflare challenge -> PROVES site is alive (Fail-Closed!)
                if status_code in (403, 406, 429, 503) and is_waf_protected(vis_text, title):
                    return WebsiteCheckResult(
                        url=raw_url, passed_filter=False, status_type="active_custom",
                        status_code=status_code, final_url=final_url,
                        details=f"Active site behind WAF/Cloudflare (HTTP {status_code})", verified_by="chromium",
                    )

                # Hard HTTP 404/410/5xx with empty or error body -> confirmed broken
                if status_code in (404, 410, 500, 502, 503, 504):
                    if len(vis_text) < 400 or any(w in (title + " " + vis_text).lower() for w in ("404", "not found", "error", "unavailable", "suspended")):
                        last_err = f"HTTP {status_code} in Chromium"
                        continue

                # Parked / expired / suspended domain check on visible text
                is_parked, parked_detail = check_parked_content(vis_text, title)
                if is_parked:
                    return WebsiteCheckResult(
                        url=raw_url, passed_filter=True, status_type="broken",
                        status_code=status_code, final_url=final_url,
                        details=parked_detail, verified_by="chromium",
                    )

                # Blank / broken page (< 40 visible chars and tiny HTML)
                if len(vis_text) < 40 and info.get("htmlLen", 0) < 1500:
                    last_err = f"Blank/empty page in Chromium (HTTP {status_code}, {len(vis_text)}ch)"
                    continue

                # Otherwise: real live website rendered in Chromium!
                return WebsiteCheckResult(
                    url=raw_url, passed_filter=False, status_type="active_custom",
                    status_code=status_code, final_url=final_url,
                    details=f"Active website verified in Chromium (HTTP {status_code}, {len(vis_text)}ch, title='{title[:45]}')",
                    verified_by="chromium",
                )

            except Exception as exc:
                err_s = str(exc)
                last_err = err_s.splitlines()[0][:110]
                # If hard network/SSL error on https://, loop will still try http:// next
                continue
            finally:
                try:
                    await page.close()
                except Exception:
                    pass

        # Both https:// and http:// failed in real Chromium
        is_hard_dead = any(code in last_err for code in BROWSER_HARD_ERRORS) or last_code in (404, 410, 500, 502, 503, 504) or "Blank/empty" in last_err
        if is_hard_dead:
            return WebsiteCheckResult(
                url=raw_url, passed_filter=True, status_type="broken",
                status_code=last_code, final_url=last_final,
                details=f"Confirmed broken in Chromium: {last_err}", verified_by="chromium",
            )

        # Timeout on slow/heavy server -> Fail-Closed! Do NOT falsely call it broken!
        if "Timeout" in last_err or "timeout" in last_err:
            return WebsiteCheckResult(
                url=raw_url, passed_filter=False, status_type="active_custom",
                status_code=last_code, final_url=last_final,
                details=f"Fail-closed: slow site timed out in Chromium ({last_err})", verified_by="chromium",
            )

        return WebsiteCheckResult(
            url=raw_url, passed_filter=True, status_type="broken",
            status_code=last_code, final_url=last_final,
            details=f"Unreachable in Chromium: {last_err}", verified_by="chromium",
        )
    finally:
        if owned_browser:
            await owned_browser.close()
        if owned_pw:
            await owned_pw.stop()


async def evaluate_website_async(
    url: Optional[str],
    session: Optional[aiohttp.ClientSession] = None,
    browser_context=None,
    use_browser_fallback: bool = True,
) -> WebsiteCheckResult:
    """
    v5 Two-Stage Website Evaluator (Fail-Closed):
      Stage 1: Fast rules (no_website / facebook / aggregator) + DNS NXDOMAIN + HTTP fast-reject of alive sites.
      Stage 2: Any ambiguous / error / timeout / SSL / 403 / suspected-parked URL is verified in real Chromium.
    """
    raw_url = (url or "").strip()

    # Rule 1: No website
    if not raw_url:
        return WebsiteCheckResult(
            url="", passed_filter=True, status_type="no_website",
            details="No website listed on Google Maps", verified_by="fast_rule",
        )

    initial_domain = _extract_domain(raw_url)

    # Rule 3: Facebook
    if is_facebook_domain(initial_domain):
        return WebsiteCheckResult(
            url=raw_url, passed_filter=True, status_type="facebook",
            final_url=raw_url, details=f"Facebook page ({initial_domain})", verified_by="fast_rule",
        )

    # Rule 4: Aggregator or free builder
    is_agg, agg_reason = is_aggregator_or_builder(initial_domain)
    if is_agg:
        return WebsiteCheckResult(
            url=raw_url, passed_filter=True, status_type="aggregator",
            final_url=raw_url, details=agg_reason, verified_by="fast_rule",
        )

    # Stage 1A: Fast DNS NXDOMAIN check (authoritative dead domain — zero false positives)
    dns_ok = await _dns_resolves_async(initial_domain)
    if dns_ok is False:
        return WebsiteCheckResult(
            url=raw_url, passed_filter=True, status_type="broken",
            details=f"DNS NXDOMAIN — domain does not exist ({initial_domain})", verified_by="dns",
        )

    # Stage 1B: Fast HTTP check to immediately filter out clearly ALIVE sites without spinning up Chromium
    test_url = raw_url if raw_url.startswith(("http://", "https://")) else "https://" + raw_url
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }

    created_session = False
    if session is None:
        timeout = aiohttp.ClientTimeout(total=10, connect=5)
        session = aiohttp.ClientSession(timeout=timeout, headers=headers, connector=aiohttp.TCPConnector(ssl=True))
        created_session = True

    needs_browser = False
    http_note = ""
    try:
        try:
            async with session.get(test_url, allow_redirects=True) as response:
                final_url = str(response.url)
                final_domain = _extract_domain(final_url)
                status_code = response.status

                if is_facebook_domain(final_domain):
                    return WebsiteCheckResult(
                        url=raw_url, passed_filter=True, status_type="facebook",
                        status_code=status_code, final_url=final_url,
                        details=f"Redirects to Facebook ({final_domain})", verified_by="http",
                    )

                is_r_agg, r_agg_reason = is_aggregator_or_builder(final_domain)
                if is_r_agg:
                    return WebsiteCheckResult(
                        url=raw_url, passed_filter=True, status_type="aggregator",
                        status_code=status_code, final_url=final_url,
                        details=f"Redirects to {r_agg_reason}", verified_by="http",
                    )

                if status_code == 200:
                    body = await response.text(errors="ignore")
                    title_m = re.search(r"<title[^>]*>(.*?)</title>", body[:15000], re.I | re.S)
                    title = re.sub(r"\s+", " ", title_m.group(1)).strip() if title_m else ""
                    vis = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", body[:40000], flags=re.S | re.I)
                    vis = re.sub(r"<[^>]+>", " ", vis)
                    vis = re.sub(r"\s+", " ", vis).strip()

                    is_parked, _ = check_parked_content(vis, title)
                    if not is_parked and len(vis) >= 250:
                        # Clearly a live, rich HTML website -> reject immediately (no browser needed!)
                        return WebsiteCheckResult(
                            url=raw_url, passed_filter=False, status_type="active_custom",
                            status_code=status_code, final_url=final_url,
                            details=f"Active custom website (HTTP 200, {len(vis)}ch)", verified_by="http",
                        )
                    # Suspected parked or JS-rendered SPA -> escalate to real Chromium!
                    needs_browser = True
                    http_note = f"HTTP 200 short/parked ({len(vis)}ch)"
                else:
                    needs_browser = True
                    http_note = f"HTTP {status_code}"
        except Exception as e:
            # v5 CRITICAL FIX: NEVER trust raw aiohttp exceptions (ServerDisconnectedError / Timeout / SSL)
            # Always escalate to real Chromium!
            needs_browser = True
            http_note = f"{type(e).__name__}: {str(e)[:70]}"
    finally:
        if created_session:
            await session.close()

    if needs_browser and use_browser_fallback:
        return await verify_website_with_browser(raw_url, browser_context=browser_context)

    # Fail-Closed fallback if browser verification is explicitly disabled
    return WebsiteCheckResult(
        url=raw_url, passed_filter=False, status_type="active_custom",
        details=f"Fail-closed (unverified HTTP issue: {http_note})", verified_by="http",
    )


def evaluate_website(url: Optional[str]) -> WebsiteCheckResult:
    """Synchronous helper for evaluate_website_async."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import nest_asyncio
            nest_asyncio.apply()
            return loop.run_until_complete(evaluate_website_async(url))
        return asyncio.run(evaluate_website_async(url))
    except Exception:
        return asyncio.run(evaluate_website_async(url))
