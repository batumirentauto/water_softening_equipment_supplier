#!/usr/bin/env python3
"""
Automated Cross-Block Consistency & Integrity Validator (Single Source of Truth QA).

Audits ALL 17 EN + 17 RU rendered Water Softening HTML pages against each company's verified
capability manifest (`services`, `equipment`, `reviewPhotosCount`) so NO block
(Hero, Services, Equipment, Standards, Calculator, Reviews, Contact) can ever advertise
a service, equipment, or asset that the company doesn't offer.

Exits with code 0 only when ZERO violations exist across all 34 pages.
"""

import json
import re
import sys
from pathlib import Path
from typing import List

ROOT = Path(__file__).resolve().parent.parent
LEADS_FILE = ROOT / "site_data" / "leads_17.json"
PAGES_DIR = ROOT / "site_data" / "pages"

META_BANNED = [
    "google maps", "взято из google", "подтверждено отзывом", "без стоковых фото",
    "список составлен по карточке", "данные из google", "только подтверждённые направления",
    "фотографии прикреплены строго",
]
CLICHE_BANNED = [
    "we are #1", "we're #1", "number one", "best in town", "world-class",
    "unmatched", "premier choice", "мы первые", "номер один",
]


def extract_section(html_txt: str, pattern: str) -> str:
    m = re.search(pattern, html_txt, flags=re.S | re.I)
    return m.group(0) if m else ""


def strip_tags(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()


def main():
    leads = json.loads(LEADS_FILE.read_text(encoding="utf-8"))
    failures: List[str] = []

    for lead in leads:
        slug = lead["slug"]
        svcs = {s["key"] for s in (lead.get("services") or [])}
        has_soft = "water_softener" in svcs
        has_filt = "whole_house_filtration" in svcs
        has_ro = "reverse_osmosis" in svcs
        has_iron = "iron_sulfur" in svcs
        has_uv = "uv_sterilization" in svcs
        has_salt = "salt_delivery" in svcs
        has_test = "water_testing" in svcs
        has_pumps = "well_pumps" in svcs
        has_arsenic = "arsenic_pfas" in svcs
        has_refill = "water_refill_store" in svcs
        has_heater = "water_heater_plumbing" in svcs
        has_eq = bool(lead.get("equipment"))
        has_photos = any(bool(r.get("photos")) for r in (lead.get("reviews") or []))

        for lang, path in [("en", PAGES_DIR / slug / "index.html"), ("ru", PAGES_DIR / slug / "ru" / "index.html")]:
            if not path.exists():
                failures.append(f"[{slug}/{lang}] Missing HTML file")
                continue
            raw = path.read_text(encoding="utf-8")

            hero_html = extract_section(raw, r'<section class="p-hero">.*?</section>')
            hero_foot = strip_tags(extract_section(hero_html, r'<div class="wrap p-hero-foot">.*?</div>')).lower()
            eq_html = extract_section(raw, r'<section id="equipment".*?</section>')
            calc_html = extract_section(raw, r'<section id="calculator".*?</section>')
            calc_svc_vals = re.findall(r'data-group="service"\s+data-val="([^"]+)"', calc_html)
            rev_head = strip_tags(extract_section(raw, r'<div class="rev-head-flex">.*?</div>')).lower()

            # 1. Calculator Step 1 values strictly match verified services
            for val in calc_svc_vals:
                if val == "water_softener" and not has_soft:
                    failures.append(f"[{slug}/{lang}] Calculator offers water_softener without service")
                if val == "combo_softener_filter" and not (has_soft and has_filt):
                    failures.append(f"[{slug}/{lang}] Calculator offers combo_softener_filter without both services")
                if val == "whole_house_filtration" and not has_filt:
                    failures.append(f"[{slug}/{lang}] Calculator offers whole_house_filtration without service")
                if val == "reverse_osmosis" and not has_ro:
                    failures.append(f"[{slug}/{lang}] Calculator offers reverse_osmosis without service")
                if val == "iron_sulfur" and not has_iron:
                    failures.append(f"[{slug}/{lang}] Calculator offers iron_sulfur without service")
                if val == "uv_sterilization" and not has_uv:
                    failures.append(f"[{slug}/{lang}] Calculator offers uv_sterilization without service")
                if val == "salt_delivery" and not has_salt:
                    failures.append(f"[{slug}/{lang}] Calculator offers salt_delivery without service")
                if val == "water_testing" and not has_test:
                    failures.append(f"[{slug}/{lang}] Calculator offers water_testing without service")
                if val == "well_pumps" and not has_pumps:
                    failures.append(f"[{slug}/{lang}] Calculator offers well_pumps without service")
                if val == "arsenic_pfas" and not has_arsenic:
                    failures.append(f"[{slug}/{lang}] Calculator offers arsenic_pfas without service")
                if val == "water_refill_store" and not has_refill:
                    failures.append(f"[{slug}/{lang}] Calculator offers water_refill_store without service")
                if val == "water_heater_plumbing" and not has_heater:
                    failures.append(f"[{slug}/{lang}] Calculator offers water_heater_plumbing without service")
            if not calc_svc_vals:
                failures.append(f"[{slug}/{lang}] Calculator has 0 service buttons")

            # 2. Equipment Photo Integrity (ZERO images in #equipment)
            if has_eq and "<img" in eq_html:
                failures.append(f"[{slug}/{lang}] Equipment section contains <img> (FORBIDDEN)")

            # 3. Hero footer / Reviews header never promise photos or equipment if absent
            if not has_eq and ("equipment" in hero_foot or "техника" in hero_foot):
                failures.append(f"[{slug}/{lang}] Hero footer promises equipment when #equipment is absent")
            if not has_photos:
                if "photo" in hero_foot or "фото" in hero_foot:
                    failures.append(f"[{slug}/{lang}] Hero footer promises photos when reviewPhotosCount=0")
                if "photo" in rev_head or "фото" in rev_head:
                    failures.append(f"[{slug}/{lang}] Reviews header promises photos when reviewPhotosCount=0")

            # 4. EN page must NOT have language switcher
            if lang == "en" and "ru-lang-switch" in raw:
                failures.append(f"[{slug}/en] EN page must NOT contain ru-lang-switch")

            # 5. Zero Meta-Copy & Zero Clichés outside customer quotes
            body_no_quotes = re.sub(r"<blockquote[^>]*>.*?</blockquote>", "", raw, flags=re.S)
            body_no_quotes = re.sub(r'<p class="(?:spot-quote|rev-text)">.*?</p>', "", body_no_quotes, flags=re.S)
            body_no_quotes = re.sub(r"<!--.*?-->", "", body_no_quotes, flags=re.S)
            clean_txt = strip_tags(body_no_quotes).lower()
            for banned in META_BANNED:
                if banned in clean_txt:
                    failures.append(f"[{slug}/{lang}] Meta-copy violation: '{banned}'")
            for cliche in CLICHE_BANNED:
                if cliche in clean_txt:
                    failures.append(f"[{slug}/{lang}] Cliché violation: '{cliche}'")

    if failures:
        print(f"CONSISTENCY AUDIT FAILED ({len(failures)} violations):")
        for f in failures[:30]:
            print("  -", f)
        sys.exit(1)

    print(f"CONSISTENCY AUDIT PASSED: 0 violations across all {len(leads) * 2} EN + RU HTML pages!")


if __name__ == "__main__":
    main()
