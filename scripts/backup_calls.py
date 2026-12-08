#!/usr/bin/env python3
"""
Automated Call Log Backup & Master Archive Builder (Zonus Dialers).

Pulls live call outcomes from Railway (`/api/calls`), saves a timestamped snapshot
under `data/backups/calls_YYYY-MM-DD_HHMMSS.json`, and merges all historical
backups into `data/all_calls_master.json` (preserving full per-attempt history
per phone number so nothing is ever lost across redeploys or candidate switches).

Usage:
  python3 scripts/backup_calls.py
  python3 scripts/backup_calls.py --url https://watersofteningequipmentsupplier-production.up.railway.app/api/calls
"""

import argparse
import json
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
BACKUPS_DIR = DATA_DIR / "backups"
MASTER_FILE = DATA_DIR / "all_calls_master.json"
DEFAULT_API_URL = "https://watersofteningequipmentsupplier-production.up.railway.app/api/calls"


def fetch_live_calls(url: str) -> Dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "ZonusBackup/1.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def merge_record_into_master(master_calls: Dict[str, Dict[str, Any]], phone_key: str, rec: Dict[str, Any]) -> None:
    if not phone_key or not isinstance(rec, dict) or not rec.get("status"):
        return
    ts = str(rec.get("updatedAt") or "")
    attempt = {
        "manager": (rec.get("manager") or "unassigned").lower(),
        "status": rec.get("status"),
        "note": rec.get("note") or "",
        "updatedAt": ts,
    }

    entry = master_calls.get(phone_key)
    if not entry:
        master_calls[phone_key] = {
            "phoneE164": phone_key,
            "phone": rec.get("phone") or phone_key,
            "company": rec.get("company") or "",
            "owner": rec.get("owner") or "",
            "city": rec.get("city") or "",
            "state": rec.get("state") or "",
            "slug": rec.get("slug") or "",
            "latestManager": attempt["manager"],
            "latestStatus": attempt["status"],
            "latestNote": attempt["note"],
            "latestUpdatedAt": ts,
            "attemptsCount": 1,
            "attempts": [attempt],
        }
        return

    # Deduplicate attempts by (manager, status, updatedAt)
    sig = (attempt["manager"], attempt["status"], attempt["updatedAt"])
    existing_sigs = {(a.get("manager"), a.get("status"), a.get("updatedAt")) for a in entry.get("attempts", [])}
    if sig not in existing_sigs:
        entry.setdefault("attempts", []).append(attempt)
        entry["attempts"].sort(key=lambda a: a.get("updatedAt") or "")
        entry["attemptsCount"] = len(entry["attempts"])

    # Refresh metadata & latest status if newer
    for field in ("phone", "company", "owner", "city", "state", "slug"):
        if rec.get(field) and not entry.get(field):
            entry[field] = rec[field]

    if ts >= (entry.get("latestUpdatedAt") or ""):
        entry["latestManager"] = attempt["manager"]
        entry["latestStatus"] = attempt["status"]
        entry["latestNote"] = attempt["note"]
        entry["latestUpdatedAt"] = ts


def main():
    parser = argparse.ArgumentParser(description="Backup live Railway dialer calls into timestamped snapshot & master archive")
    parser.add_argument("--url", default=DEFAULT_API_URL, help="Live /api/calls endpoint")
    parser.add_argument("--offline", action="store_true", help="Rebuild master archive from local backups without network fetch")
    args = parser.parse_args()

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    BACKUPS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Fetch live calls from Railway and save timestamped snapshot
    live_count = 0
    if not args.offline:
        live = fetch_live_calls(args.url)
        live_calls = live.get("calls") or {}
        live_count = len(live_calls)
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H%M%S_UTC")
        snap_path = BACKUPS_DIR / f"calls_{stamp}.json"
        snap_path.write_text(json.dumps(live, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[BACKUP] Saved live snapshot ({live_count} calls) -> {snap_path}")

    # 2. Load existing master archive if present
    master_calls: Dict[str, Dict[str, Any]] = {}
    if MASTER_FILE.exists():
        try:
            prev = json.loads(MASTER_FILE.read_text(encoding="utf-8"))
            master_calls = prev.get("calls") or {}
        except Exception:
            pass

    # 3. Merge all local backup files (both legacy data/*_calls_backup_*.json and data/backups/*.json)
    sources: List[Path] = sorted(list(DATA_DIR.glob("*calls_backup*.json")) + list(BACKUPS_DIR.glob("calls_*.json")))
    for src in sources:
        try:
            payload = json.loads(src.read_text(encoding="utf-8"))
            for phone_key, rec in (payload.get("calls") or {}).items():
                merge_record_into_master(master_calls, phone_key, rec)
        except Exception as exc:
            print(f"[WARN] Skipping unreadable backup {src.name}: {exc}")

    by_mgr = Counter(v["latestManager"] for v in master_calls.values())
    by_status = Counter(v["latestStatus"] for v in master_calls.values())
    master_doc = {
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "totalUniquePhones": len(master_calls),
        "byLatestManager": dict(by_mgr),
        "byLatestStatus": dict(by_status),
        "calls": master_calls,
    }
    MASTER_FILE.write_text(json.dumps(master_doc, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        f"[MASTER] {MASTER_FILE} updated: {len(master_calls)} unique phones | "
        f"by manager={dict(by_mgr)} | by status={dict(by_status)}"
    )


if __name__ == "__main__":
    main()
