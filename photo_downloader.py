"""
Asynchronous Photo Downloader for Google Maps photos and review attachments.
Saves high-resolution images linked to company profiles and individual reviews.
"""

import os
import re
import aiohttp
import asyncio
from pathlib import Path
from typing import List, Dict, Any, Optional
from loguru import logger
from config import PHOTOS_DIR, scraper_settings
from db import get_db_connection


def sanitize_filename(name: str) -> str:
    """Removes invalid filesystem characters."""
    return re.sub(r'[\\/*?:"<>| ]', '_', name)[:60]


def upgrade_google_photo_url(url: str) -> str:
    """
    Upgrades Google thumbnail URLs to maximum resolution:
    e.g. =w100-h100-k-no -> =w2048-h2048-k-no or =s0 (original full size).
    """
    if not url:
        return ""
    if "googleusercontent.com" in url or "ggpht.com" in url:
        # If has dimension parameters at end
        url = re.sub(r'=w\d+-h\d+.*$', '=s0', url)
        url = re.sub(r'=s\d+.*$', '=s0', url)
    return url


async def download_single_photo(
    session: aiohttp.ClientSession,
    photo_info: Dict[str, Any],
    company_folder: Path
) -> Optional[Dict[str, Any]]:
    """Downloads one photo to local disk and returns updated metadata."""
    url = upgrade_google_photo_url(photo_info.get("photo_url", ""))
    if not url:
        return None

    review_id = photo_info.get("review_id")
    photo_idx = photo_info.get("index", 1)

    if review_id:
        target_dir = company_folder / "reviews"
        filename = f"review_{sanitize_filename(str(review_id))}_{photo_idx}.jpg"
    else:
        target_dir = company_folder / "place"
        filename = f"place_{photo_idx:03d}.jpg"

    target_dir.mkdir(parents=True, exist_ok=True)
    local_path = target_dir / filename

    if local_path.exists() and local_path.stat().st_size > 500:
        return {
            "photo_id": photo_info.get("photo_id"),
            "local_filepath": str(local_path),
            "is_downloaded": True
        }

    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        }
        async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=20)) as resp:
            if resp.status == 200:
                content = await resp.read()
                with open(local_path, "wb") as f:
                    f.write(content)
                return {
                    "photo_id": photo_info.get("photo_id"),
                    "local_filepath": str(local_path),
                    "is_downloaded": True
                }
            else:
                logger.warning(f"Failed photo download {url}: HTTP {resp.status}")
    except Exception as e:
        logger.error(f"Error downloading photo {url}: {e}")

    return None


async def download_all_company_photos(company_data: Dict[str, Any], photos_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Downloads all place and review photos for a single company concurrently.
    """
    if not photos_list:
        return []

    comp_name = company_data.get("name", "contractor")
    comp_id = company_data.get("place_id", "unknown")
    company_slug = f"{sanitize_filename(comp_name)}_{comp_id[:8]}"
    company_folder = PHOTOS_DIR / company_slug
    company_folder.mkdir(parents=True, exist_ok=True)

    semaphore = asyncio.Semaphore(scraper_settings.photo_concurrency)

    async def sem_download(session, item):
        async with semaphore:
            return await download_single_photo(session, item, company_folder)

    results = []
    async with aiohttp.ClientSession() as session:
        tasks = [sem_download(session, p) for p in photos_list[:scraper_settings.max_photos_per_company]]
        downloads = await asyncio.gather(*tasks)
        for d in downloads:
            if d:
                results.append(d)

    return results
