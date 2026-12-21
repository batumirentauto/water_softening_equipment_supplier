#!/usr/bin/env python3
"""
Builds Umar's 100-contact multi-niche dataset and stages all 100 EN+RU showcase pages,
photos, and niche-specific assets into the Water Softening Railway service so every
link works under https://zonus.co/<slug>.

Niches included:
  1. Land Surveying & Topography (Геодезия и топография) — 47 leads
  2. Marine Construction: Docks, Piers & Seawalls (Пирсы, причалы и берегоукрепление) — 25 leads
  3. Soil Stabilization & Site Prep (Стабилизация грунтов) — 28 leads (selected from 55 fresh)
Total: 100 unique leads sorted strictly by US timezone: ET -> CT -> MT -> PT.
"""

from __future__ import annotations

import glob
import json
import os
import re
import shutil
from pathlib import Path

DOCS = Path("/Users/workpc/Documents")
WATER_ROOT = DOCS / "Системы очистки, умягчения воды и обратного осмоса на весь дом, сервис и доставка соли"
ZCS_ROOT = DOCS / "Zonus creative studio"

NICHE_SOURCES = {
    "survey": {
        "folder": DOCS / "Геодезическая съемка границ участков, топография и разбивка осей строительства",
        "leads_file": "site_data/leads_survey.json",
        "labelRu": "📐 Геодезия и топография",
        "labelEn": "📐 Land Surveying",
        "js_target": "survey_app.js",
        "roiEn": "In land surveying and boundary / ALTA work, one single commercial or development survey brings in $2,500–$8,000+.",
        "roiRu": "В геодезии один коммерческий или земельный заказ приносит $2,500–$8,000+ — сайт окупается с 1 клиента.",
    },
    "marine": {
        "folder": DOCS / "Строительство пирсов, причалов, береговых дамб, шпунтовых стенок и берегоукрепление",
        "leads_file": "site_data/leads_25.json",
        "labelRu": "⚓ Пирсы и берегоукрепление",
        "labelEn": "⚓ Marine & Seawalls",
        "js_target": None,  # already uses /assets/marine.js and /assets/marine.css
        "roiEn": "In marine construction, docks, and seawalls, one single project brings in $15,000–$50,000+.",
        "roiRu": "В строительстве пирсов и берегоукреплении один объект стоит $15,000–$50,000+ — сайт окупается многократно с 1 заказа.",
    },
    "soil": {
        "folder": DOCS / "Химическая и механическая стабилизация грунтов под логистические парки",
        "leads_file": "site_data/leads_soil.json",
        "labelRu": "🏗️ Стабилизация грунтов",
        "labelEn": "🏗️ Soil Stabilization",
        "js_target": "soil_app.js",
        "roiEn": "In soil stabilization and commercial site prep, one single contract brings in $10,000–$40,000+.",
        "roiRu": "В стабилизации грунтов и земляных работах один контракт приносит $10,000–$40,000+ — сайт окупается с 1 объекта.",
    },
}

STATE_TZ = {
    "CT": ("ET", 1, "America/New_York", "UTC-5"),
    "DE": ("ET", 1, "America/New_York", "UTC-5"),
    "FL": ("ET", 1, "America/New_York", "UTC-5"),
    "GA": ("ET", 1, "America/New_York", "UTC-5"),
    "IN": ("ET", 1, "America/New_York", "UTC-5"),
    "KY": ("ET", 1, "America/New_York", "UTC-5"),
    "MA": ("ET", 1, "America/New_York", "UTC-5"),
    "MD": ("ET", 1, "America/New_York", "UTC-5"),
    "ME": ("ET", 1, "America/New_York", "UTC-5"),
    "MI": ("ET", 1, "America/New_York", "UTC-5"),
    "NC": ("ET", 1, "America/New_York", "UTC-5"),
    "NH": ("ET", 1, "America/New_York", "UTC-5"),
    "NJ": ("ET", 1, "America/New_York", "UTC-5"),
    "NY": ("ET", 1, "America/New_York", "UTC-5"),
    "OH": ("ET", 1, "America/New_York", "UTC-5"),
    "PA": ("ET", 1, "America/New_York", "UTC-5"),
    "RI": ("ET", 1, "America/New_York", "UTC-5"),
    "SC": ("ET", 1, "America/New_York", "UTC-5"),
    "VA": ("ET", 1, "America/New_York", "UTC-5"),
    "VT": ("ET", 1, "America/New_York", "UTC-5"),
    "WV": ("ET", 1, "America/New_York", "UTC-5"),
    "DC": ("ET", 1, "America/New_York", "UTC-5"),
    "AL": ("CT", 2, "America/Chicago", "UTC-6"),
    "AR": ("CT", 2, "America/Chicago", "UTC-6"),
    "IA": ("CT", 2, "America/Chicago", "UTC-6"),
    "IL": ("CT", 2, "America/Chicago", "UTC-6"),
    "KS": ("CT", 2, "America/Chicago", "UTC-6"),
    "LA": ("CT", 2, "America/Chicago", "UTC-6"),
    "MN": ("CT", 2, "America/Chicago", "UTC-6"),
    "MO": ("CT", 2, "America/Chicago", "UTC-6"),
    "MS": ("CT", 2, "America/Chicago", "UTC-6"),
    "ND": ("CT", 2, "America/Chicago", "UTC-6"),
    "NE": ("CT", 2, "America/Chicago", "UTC-6"),
    "OK": ("CT", 2, "America/Chicago", "UTC-6"),
    "SD": ("CT", 2, "America/Chicago", "UTC-6"),
    "TN": ("CT", 2, "America/Chicago", "UTC-6"),
    "TX": ("CT", 2, "America/Chicago", "UTC-6"),
    "WI": ("CT", 2, "America/Chicago", "UTC-6"),
    "AZ": ("MT", 3, "America/Phoenix", "UTC-7"),
    "CO": ("MT", 3, "America/Denver", "UTC-7"),
    "ID": ("MT", 3, "America/Denver", "UTC-7"),
    "MT": ("MT", 3, "America/Denver", "UTC-7"),
    "NM": ("MT", 3, "America/Denver", "UTC-7"),
    "UT": ("MT", 3, "America/Denver", "UTC-7"),
    "WY": ("MT", 3, "America/Denver", "UTC-7"),
    "CA": ("PT", 4, "America/Los_Angeles", "UTC-8"),
    "NV": ("PT", 4, "America/Los_Angeles", "UTC-8"),
    "OR": ("PT", 4, "America/Los_Angeles", "UTC-8"),
    "WA": ("PT", 4, "America/Los_Angeles", "UTC-8"),
    "AK": ("AK", 5, "America/Anchorage", "UTC-9"),
    "HI": ("HI", 6, "Pacific/Honolulu", "UTC-10"),
}

LEGAL_SUFFIX_RE = re.compile(
    r",?\s*\b(L\.?L\.?C\.?|Inc\.?|Corp\.?|Co\.?|Ltd\.?|P\.?C\.?|P\.?L\.?L\.?C\.?|P\.?A\.?|L\.?L\.?P\.?)\b\.?",
    re.IGNORECASE,
)


def clean_spoken_name(name: str) -> str:
    s = LEGAL_SUFFIX_RE.sub("", name or "").strip()
    s = re.sub(r"\s{2,}", " ", s).strip(" ,.-")
    return s or name


def fmt_phone_pretty(raw_phone: str, e164: str) -> tuple[str, str]:
    digits = re.sub(r"\D", "", e164 or raw_phone or "")
    if len(digits) == 10:
        digits = "1" + digits
    if len(digits) == 11 and digits.startswith("1"):
        pretty = f"+1 ({digits[1:4]}) {digits[4:7]}-{digits[7:11]}"
        return pretty, f"+{digits}"
    return raw_phone or e164, f"+{digits}" if digits else ""


def load_already_called() -> tuple[set[str], set[str]]:
    phones, slugs = set(), set()
    for p in [
        DOCS / "Asphalt Swalcoating & small paving" / "data" / "all_calls_master.json",
        WATER_ROOT / "data" / "all_calls_master.json",
    ]:
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            calls = d.get("calls", {})
            items = calls.values() if isinstance(calls, dict) else calls
            for c in items:
                if isinstance(c, dict):
                    ph = re.sub(r"\D", "", str(c.get("phone") or ""))
                    if len(ph) >= 10:
                        phones.add(ph[-10:])
                    if c.get("slug"):
                        slugs.add(c["slug"])
    return phones, slugs


def load_existing_zcs_slugs() -> set[str]:
    existing = set()
    for sf in glob.glob(str(ZCS_ROOT / "src" / "*-slugs*.json")):
        if sf.endswith("umar-100-slugs.json"):
            continue
        arr = json.loads(Path(sf).read_text(encoding="utf-8"))
        if isinstance(arr, list):
            existing.update(arr)
    return existing


def extract_services(lead: dict) -> tuple[list[str], list[str]]:
    svcs = lead.get("services") or []
    en_list, ru_list = [], []
    for s in svcs[:4]:
        if isinstance(s, dict):
            en_t = s.get("titleEn") or s.get("title") or s.get("name") or ""
            ru_t = s.get("titleRu") or en_t
            if en_t:
                en_list.append(str(en_t))
                ru_list.append(str(ru_t))
        elif isinstance(s, str):
            en_list.append(s)
            ru_list.append(s)
    return en_list, ru_list


def extract_top_review(lead: dict) -> tuple[str, str]:
    revs = lead.get("reviews") or []
    if not revs:
        return "", ""
    idx = lead.get("featuredReviewIdx") or lead.get("heroReviewIdx") or 0
    if not isinstance(idx, int) or idx < 0 or idx >= len(revs):
        idx = 0
    r = revs[idx]
    if not isinstance(r, dict):
        return "", ""
    author = str(r.get("author") or r.get("name") or "")
    text = str(r.get("text") or r.get("quote") or "").strip()
    if len(text) > 220:
        text = text[:217].rstrip() + "…"
    return author, text


def normalize_lead(raw: dict, niche_code: str, meta: dict) -> dict | None:
    slug = (raw.get("slug") or "").strip()
    if not slug:
        return None
    pretty_ph, e164 = fmt_phone_pretty(str(raw.get("phone") or ""), str(raw.get("phoneE164") or ""))
    if len(re.sub(r"\D", "", e164)) < 10:
        return None
    state = (raw.get("state") or "").strip().upper()
    tz, tz_rank, tz_iana, tz_offset = STATE_TZ.get(state, ("ET", 1, "America/New_York", "UTC-5"))
    company = (raw.get("name") or "").strip()
    spoken = (raw.get("spokenName") or "").strip() or clean_spoken_name(company)
    owner = (raw.get("ownerName") or "").strip()
    city = (raw.get("city") or "").strip()
    rating = float(raw.get("rating") or 0)
    review_count = int(raw.get("reviewCount") or 0)
    svcs_en, svcs_ru = extract_services(raw)
    rev_author, rev_text = extract_top_review(raw)
    ws_status = raw.get("websiteStatus") or "no_website"
    ws_ru = raw.get("websiteIssueRu") or "Нет сайта в Google Maps"
    ws_en = raw.get("websiteIssueEn") or (
        "No website listed on Google Maps" if ws_status == "no_website" else "Outdated or broken website"
    )
    return {
        "slug": slug,
        "company": company,
        "spokenName": spoken,
        "owner": owner,
        "phone": pretty_ph,
        "phoneE164": e164,
        "city": city,
        "state": state,
        "address": f"{city}, {state}" if city and state else (raw.get("address") or ""),
        "rating": rating,
        "reviewCount": review_count,
        "mapsUrl": raw.get("mapsUrl") or "",
        "website": raw.get("website") or "",
        "websiteStatus": ws_status,
        "websiteIssueEn": ws_en,
        "websiteIssueRu": ws_ru,
        "timezone": tz,
        "tzRank": tz_rank,
        "tzIana": tz_iana,
        "tzOffset": tz_offset,
        "zonusUrl": f"https://zonus.co/{slug}",
        "zonusRuUrl": f"https://zonus.co/{slug}/ru",
        "servicesEn": svcs_en,
        "servicesRu": svcs_ru,
        "topReviewAuthor": rev_author,
        "topReviewText": rev_text,
        "leadType": "new",
        "prevStatus": "",
        "manager": "umar",
        "nicheCode": niche_code,
        "nicheLabelRu": meta["labelRu"],
        "nicheLabelEn": meta["labelEn"],
        "roiEn": meta["roiEn"],
        "roiRu": meta["roiRu"],
        "_sourceFolder": str(meta["folder"]),
        "_jsTarget": meta["js_target"],
    }


def main():
    called_phones, called_slugs = load_already_called()
    existing_zcs_slugs = load_existing_zcs_slugs()

    seen_phones: set[str] = set()
    seen_slugs: set[str] = set()
    selected: list[dict] = []

    def try_add(item: dict) -> bool:
        ph10 = re.sub(r"\D", "", item["phoneE164"])[-10:]
        sl = item["slug"]
        if ph10 in called_phones or sl in called_slugs:
            return False
        if sl in existing_zcs_slugs or sl in seen_slugs or ph10 in seen_phones:
            return False
        # Verify EN page exists
        src_page = Path(item["_sourceFolder"]) / "site_data" / "pages" / sl / "index.html"
        if not src_page.is_file():
            return False
        seen_phones.add(ph10)
        seen_slugs.add(sl)
        selected.append(item)
        return True

    # 1. All eligible Survey (up to 47)
    for code in ("survey", "marine"):
        meta = NICHE_SOURCES[code]
        raw_list = json.loads((meta["folder"] / meta["leads_file"]).read_text(encoding="utf-8"))
        added = 0
        for raw in raw_list:
            norm = normalize_lead(raw, code, meta)
            if norm and try_add(norm):
                added += 1
        print(f"Added {code}: {added}")

    # 2. Fill remaining to 100 from Soil Stabilization (prefer continental US ET/CT/MT/PT, highest reviews/rating)
    need = 100 - len(selected)
    soil_meta = NICHE_SOURCES["soil"]
    soil_raw = json.loads((soil_meta["folder"] / soil_meta["leads_file"]).read_text(encoding="utf-8"))
    soil_candidates = []
    for raw in soil_raw:
        norm = normalize_lead(raw, "soil", soil_meta)
        if not norm:
            continue
        # Skip AK/HI if we have plenty of continental US leads
        if norm["tzRank"] >= 5:
            continue
        soil_candidates.append(norm)
    # Sort soil candidates: prioritize ET/CT/MT/PT balance, high reviewCount & rating
    soil_candidates.sort(key=lambda x: (-x["reviewCount"], -x["rating"], x["slug"]))
    soil_added = 0
    for cand in soil_candidates:
        if soil_added >= need:
            break
        if try_add(cand):
            soil_added += 1
    print(f"Added soil: {soil_added} (total={len(selected)})")
    assert len(selected) == 100, f"Expected 100 leads, got {len(selected)}"

    # Sort all 100 strictly by timezone ET -> CT -> MT -> PT, then by reviewCount desc, rating desc
    selected.sort(key=lambda x: (x["tzRank"], -x["reviewCount"], -x["rating"], x["company"].lower()))

    # Stage assets into WATER_ROOT/site_data/assets/
    assets_dst = WATER_ROOT / "site_data" / "assets"
    assets_dst.mkdir(parents=True, exist_ok=True)
    shutil.copy2(NICHE_SOURCES["survey"]["folder"] / "site_data" / "assets" / "styles.css", assets_dst / "styles.css")
    shutil.copy2(NICHE_SOURCES["survey"]["folder"] / "site_data" / "assets" / "app.js", assets_dst / "survey_app.js")
    shutil.copy2(NICHE_SOURCES["soil"]["folder"] / "site_data" / "assets" / "app.js", assets_dst / "soil_app.js")
    shutil.copy2(NICHE_SOURCES["marine"]["folder"] / "site_data" / "assets" / "marine.css", assets_dst / "marine.css")
    shutil.copy2(NICHE_SOURCES["marine"]["folder"] / "site_data" / "assets" / "marine.js", assets_dst / "marine.js")

    # Copy latest Umar playbook PDF
    playbook_src = DOCS / "Управление" / "Zonus_Scripts_Playbook_Umar.pdf"
    if playbook_src.is_file():
        shutil.copy2(playbook_src, assets_dst / "Zonus_Scripts_Playbook_Umar.pdf")

    # Stage 100 EN+RU pages & their photos into WATER_ROOT/site_data/
    pages_dst_root = WATER_ROOT / "site_data" / "pages"
    photos_dst_root = WATER_ROOT / "site_data" / "photos"
    copied_pages = 0
    copied_photos = 0

    clean_leads = []
    slugs_list = []

    for idx, item in enumerate(selected, start=1):
        sl = item["slug"]
        src_folder = Path(item.pop("_sourceFolder"))
        js_target = item.pop("_jsTarget")

        src_page_dir = src_folder / "site_data" / "pages" / sl
        dst_page_dir = pages_dst_root / sl
        if dst_page_dir.exists():
            shutil.rmtree(dst_page_dir)
        shutil.copytree(src_page_dir, dst_page_dir)

        # Rewrite /assets/app.js -> /assets/<js_target> if needed
        if js_target:
            for html_file in dst_page_dir.rglob("*.html"):
                txt = html_file.read_text(encoding="utf-8")
                txt2 = txt.replace("/assets/app.js", f"/assets/{js_target}")
                if txt2 != txt:
                    html_file.write_text(txt2, encoding="utf-8")
        copied_pages += 1

        # Copy photos directory if present
        src_photo_dir = src_folder / "site_data" / "photos" / sl
        dst_photo_dir = photos_dst_root / sl
        if src_photo_dir.is_dir():
            if dst_photo_dir.exists():
                shutil.rmtree(dst_photo_dir)
            shutil.copytree(src_photo_dir, dst_photo_dir)
            copied_photos += sum(1 for f in dst_photo_dir.iterdir() if f.is_file())

        item["num"] = idx
        item["index"] = idx
        clean_leads.append(item)
        slugs_list.append(sl)

    # Save umar_100_leads.json in WATER_ROOT/site_data/
    out_leads = WATER_ROOT / "site_data" / "umar_100_leads.json"
    out_leads.write_text(json.dumps(clean_leads, ensure_ascii=False, indent=2), encoding="utf-8")

    # Save umar-100-slugs.json in ZCS_ROOT/src/
    out_slugs = ZCS_ROOT / "src" / "umar-100-slugs.json"
    out_slugs.write_text(json.dumps(slugs_list, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Summary
    tz_summary = {}
    niche_summary = {}
    for l in clean_leads:
        tz_summary[l["timezone"]] = tz_summary.get(l["timezone"], 0) + 1
        niche_summary[l["nicheCode"]] = niche_summary.get(l["nicheCode"], 0) + 1
    print(f"Staged {copied_pages} EN+RU pages, {copied_photos} photos.")
    print("TZ distribution:", tz_summary)
    print("Niche distribution:", niche_summary)
    print("Saved:", out_leads)
    print("Saved:", out_slugs)


if __name__ == "__main__":
    main()
