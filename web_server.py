"""
Lightweight async web server & background runner for Railway deployment.
Exposes a live status dashboard, JSON metrics API, start/stop controls,
and on-demand Excel (.xlsx) / JSON (.json) downloads backed by PostgreSQL (or SQLite).
"""

import asyncio
import html
import json
import os
import re
import sys
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Deque, Dict, List, Optional

import aiohttp
from aiohttp import web
from loguru import logger

from config import IS_RAILWAY, scraper_settings
from db import (
    get_db_backend_name,
    get_db_stats,
    get_qualified_companies,
    init_db,
    is_postgres,
    load_dialer_calls,
    upsert_dialer_call,
    upsert_dialer_calls_batch,
)
from exporter import build_excel_bytes, build_json_bytes
from locations import generate_search_targets
from main import run_scraper

ROOT_DIR = Path(__file__).resolve().parent
SITE_DATA_DIR = ROOT_DIR / "site_data"
SITE_PAGES_DIR = SITE_DATA_DIR / "pages"
SITE_ASSETS_DIR = SITE_DATA_DIR / "assets"
SITE_PHOTOS_DIR = SITE_DATA_DIR / "photos"
SITE_DIALERS_DIR = SITE_DATA_DIR / "dialers"
CALL_LOG_PATH = ROOT_DIR / "data" / "water_softening_call_log.json"
RADAR_LOG_PATH = ROOT_DIR / "data" / "water_softening_radar_log.json"
PERSISTENT_CALLS_API_URL = os.getenv("PERSISTENT_CALLS_API_URL") or "https://zonus.co/api/dialer-calls"
_REMOTE_HYDRATED = False

TELEGRAM_TARGETS = [
    {
        "token": os.getenv("TELEGRAM_BOT_TOKEN") or "8915615220:AAHstRA8VGD1lP0O-Oyg9SLt7hee9FRGLNI",
        "chat_id": os.getenv("TELEGRAM_ADMIN_CHAT_ID") or "5811905642",
    },
    {
        "token": "9160117417:AAHEbjH0025ymMJEYWOQpAc3L5iIXioaMeU",
        "chat_id": "8182918344",
    },
]

OUTCOME_LABELS = {
    "AGREED_SMS": "🟢 СОГЛАСИЛИСЬ НА SMS",
    "REQUESTED_EMAIL": "📧 ПОПРОСИЛИ НА EMAIL",
    "CALLBACK": "📞 ПОПРОСИЛИ ПЕРЕЗВОНИТЬ",
    "GATEKEEPER": "📋 СЕКРЕТАРЬ (НЕ ДАЛ КОНТАКТ)",
    "VOICEMAIL": "🎙️ АВТООТВЕТЧИК",
    "NO_ANSWER": "📵 НЕ ДОЗВОНИЛСЯ",
    "DECLINED": "❌ ОТКАЗ",
}

MANAGER_LABELS = {
    "pavel": "Павел (Multi-Niche • 50 лидов)",
    "umar": "Умар (Геодезия + Пирсы + Грунты • 100 лидов)",
    "andrey": "Андрей (Геодезия + Пирсы + Грунты • 50 лидов)",
}

CANDIDATE_ASSIGNED_COUNTS = {
    "pavel": 50,
    "umar": 100,
    "andrey": 50,
}

SAFE_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9\-]{0,80}$")
SAFE_FILE_RE = re.compile(r"^[a-zA-Z0-9._\-]{1,120}$")

# Ring buffer for recent logs displayed on the dashboard
LOG_BUFFER: Deque[str] = deque(maxlen=150)


def _setup_web_logger():
    logger.remove()
    logger.add(
        sys.stderr,
        format="<green>{time:HH:mm:ss}</green> | <level>{level: <7}</level> | <cyan>{message}</cyan>",
        level="INFO",
    )
    logger.add(
        "data/scraper.log",
        rotation="10 MB",
        retention="7 days",
        level="DEBUG",
    )

    def _buffer_sink(message):
        LOG_BUFFER.append(str(message).rstrip("\n"))

    logger.add(
        _buffer_sink,
        format="{time:HH:mm:ss} | {level: <7} | {message}",
        level="INFO",
    )


def _parse_optional_int(env_name: str, default: Optional[int] = None) -> Optional[int]:
    raw = os.getenv(env_name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        logger.warning(f"Invalid integer for {env_name}='{raw}', using default={default}")
        return default


def _parse_states() -> Optional[List[str]]:
    raw = os.getenv("SCRAPER_STATES", "").strip()
    if not raw:
        return None
    states = [s.strip().upper() for s in raw.split(",") if s.strip()]
    return states or None


def _env_bool(env_name: str, default: bool) -> bool:
    raw = os.getenv(env_name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


class ScraperRunner:
    """Manages a single background run_scraper() asyncio task."""

    def __init__(self):
        self.task: Optional[asyncio.Task] = None
        self.status: str = "idle"
        self.started_at: Optional[str] = None
        self.finished_at: Optional[str] = None
        self.last_error: Optional[str] = None

        self.states = _parse_states()
        self.cities_per_state = _parse_optional_int("SCRAPER_CITIES_PER_STATE", None)
        self.limit_queries = _parse_optional_int("SCRAPER_LIMIT_QUERIES", None)
        self.concurrency = _parse_optional_int("SCRAPER_CONCURRENCY", 2) or 2

        targets = generate_search_targets(
            states=self.states,
            max_cities_per_state=self.cities_per_state,
        )
        if self.limit_queries:
            targets = targets[: self.limit_queries]
        self.total_targets = len(targets)

    def is_running(self) -> bool:
        return self.task is not None and not self.task.done()

    def start(self) -> bool:
        if self.is_running():
            return False

        self.status = "running"
        self.started_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        self.finished_at = None
        self.last_error = None
        self.task = asyncio.create_task(self._run())
        return True

    async def stop(self) -> bool:
        if not self.is_running():
            return False
        assert self.task is not None
        self.task.cancel()
        try:
            await self.task
        except asyncio.CancelledError:
            pass
        self.status = "stopped"
        self.finished_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        return True

    async def _run(self):
        try:
            await run_scraper(
                states=self.states,
                max_cities_per_state=self.cities_per_state,
                headless=True,
                limit_queries=self.limit_queries,
                concurrency=self.concurrency,
                configure_logger=False,
            )
            self.status = "completed"
        except asyncio.CancelledError:
            self.status = "stopped"
            logger.warning("Background scraper stopped.")
            raise
        except Exception as exc:
            self.status = "error"
            self.last_error = f"{type(exc).__name__}: {exc}"
            logger.exception("Background scraper crashed with an unhandled error")
        finally:
            self.finished_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    def summary(self) -> Dict[str, Any]:
        return {
            "status": self.status,
            "is_running": self.is_running(),
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "last_error": self.last_error,
            "config": {
                "states": self.states or "ALL (50 states + DC)",
                "cities_per_state": self.cities_per_state,
                "limit_queries": self.limit_queries,
                "concurrency": self.concurrency,
                "download_photos": scraper_settings.download_photos,
                "total_targets": self.total_targets,
            },
        }


def _check_auth(request: web.Request) -> Optional[web.Response]:
    api_token = os.getenv("API_TOKEN", "").strip()
    if not api_token:
        return None

    provided = request.query.get("token", "").strip()
    if not provided:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.lower().startswith("bearer "):
            provided = auth_header[7:].strip()

    if provided != api_token:
        return web.json_response(
            {"error": "Unauthorized. Pass ?token=... or Authorization: Bearer <API_TOKEN>."},
            status=401,
        )
    return None


def _token_qs(request: web.Request) -> str:
    token = request.query.get("token", "").strip()
    return f"?token={html.escape(token)}" if token else ""


async def handle_health(request: web.Request) -> web.Response:
    return web.json_response({"status": "ok", "db": get_db_backend_name()})


async def handle_api_status(request: web.Request) -> web.Response:
    auth_err = _check_auth(request)
    if auth_err:
        return auth_err

    runner: ScraperRunner = request.app["runner"]
    stats = await asyncio.to_thread(get_db_stats)
    return web.json_response({
        "scraper": runner.summary(),
        "database": stats,
        "recent_logs": list(LOG_BUFFER)[-60:],
    })


async def handle_download_excel(request: web.Request) -> web.Response:
    auth_err = _check_auth(request)
    if auth_err:
        return auth_err

    data = await asyncio.to_thread(build_excel_bytes)
    return web.Response(
        body=data,
        headers={
            "Content-Type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "Content-Disposition": 'attachment; filename="water_softening.xlsx"',
            "Cache-Control": "no-store",
        },
    )


async def handle_download_json(request: web.Request) -> web.Response:
    auth_err = _check_auth(request)
    if auth_err:
        return auth_err

    data = await asyncio.to_thread(build_json_bytes)
    return web.Response(
        body=data,
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "Content-Disposition": 'attachment; filename="water_softening.json"',
            "Cache-Control": "no-store",
        },
    )


async def handle_start(request: web.Request) -> web.Response:
    auth_err = _check_auth(request)
    if auth_err:
        return auth_err

    runner: ScraperRunner = request.app["runner"]
    started = runner.start()
    if "text/html" in request.headers.get("Accept", ""):
        raise web.HTTPFound(f"/{_token_qs(request)}")
    return web.json_response({"started": started, "status": runner.status})


async def handle_stop(request: web.Request) -> web.Response:
    auth_err = _check_auth(request)
    if auth_err:
        return auth_err

    runner: ScraperRunner = request.app["runner"]
    stopped = await runner.stop()
    if "text/html" in request.headers.get("Accept", ""):
        raise web.HTTPFound(f"/{_token_qs(request)}")
    return web.json_response({"stopped": stopped, "status": runner.status})


async def handle_dashboard(request: web.Request) -> web.Response:
    auth_err = _check_auth(request)
    if auth_err:
        return auth_err

    runner: ScraperRunner = request.app["runner"]
    stats = await asyncio.to_thread(get_db_stats)
    qualified_rows = await asyncio.to_thread(get_qualified_companies, 30)
    qs = _token_qs(request)

    total_targets = max(runner.total_targets, 1)
    done_queries = stats["completed_queries"]
    pct = min(100.0, round((done_queries / total_targets) * 100.0, 1))

    status_colors = {
        "running": "#16a34a",
        "completed": "#2563eb",
        "idle": "#64748b",
        "stopped": "#d97706",
        "error": "#dc2626",
    }
    badge_color = status_colors.get(runner.status, "#64748b")

    warning_html = ""
    if IS_RAILWAY and not is_postgres():
        warning_html = """
        <div class="alert">
          <strong>Warning:</strong> Running on Railway without <code>DATABASE_URL</code> (using ephemeral SQLite).
          Link your Postgres service by adding variable <code>DATABASE_URL = ${{Postgres.DATABASE_URL}}</code> in Railway Settings so scraped leads persist across deploys.
        </div>
        """

    error_html = ""
    if runner.last_error:
        error_html = f'<div class="alert"><strong>Last error:</strong> {html.escape(runner.last_error)}</div>'

    rows_html_parts = []
    for row in qualified_rows:
        name = html.escape(str(row.get("name") or ""))
        city = html.escape(str(row.get("city") or ""))
        state = html.escape(str(row.get("state") or ""))
        rating = row.get("rating") or "-"
        reviews_cnt = row.get("reviews_count") or 0
        ticket = row.get("estimated_avg_ticket")
        ticket_str = f"${ticket:,.0f}" if isinstance(ticket, (int, float)) else "-"
        web_status = html.escape(str(row.get("website_status_type") or "-"))
        phone = html.escape(str(row.get("phone") or "-"))
        maps_url = html.escape(str(row.get("maps_url") or ""))
        name_cell = f'<a href="{maps_url}" target="_blank" rel="noopener">{name}</a>' if maps_url else name
        rows_html_parts.append(
            f"<tr>"
            f"<td>{name_cell}</td>"
            f"<td>{city}, {state}</td>"
            f"<td>{rating} ({reviews_cnt})</td>"
            f"<td>{ticket_str}</td>"
            f"<td><code>{web_status}</code></td>"
            f"<td>{phone}</td>"
            f"</tr>"
        )

    table_body = (
        "\n".join(rows_html_parts)
        if rows_html_parts
        else '<tr><td colspan="6" class="muted">No qualified leads collected yet.</td></tr>'
    )

    logs_text = html.escape("\n".join(list(LOG_BUFFER)[-80:]) or "Waiting for logs...")
    refresh_meta = '<meta http-equiv="refresh" content="15">' if runner.is_running() else ""

    page = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  {refresh_meta}
  <title>Asphalt Sealcoating Scraper — Status</title>
  <style>
    :root {{ color-scheme: dark; }}
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; padding: 24px; }}
    .wrap {{ max-width: 1120px; margin: 0 auto; }}
    h1 {{ font-size: 22px; margin: 0 0 6px; display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }}
    .badge {{ display: inline-block; padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; text-transform: uppercase; background: {badge_color}; color: #fff; }}
    .sub {{ color: #94a3b8; font-size: 13px; margin-bottom: 20px; }}
    .alert {{ background: #451a03; border: 1px solid #f59e0b; color: #fef3c7; padding: 12px 14px; border-radius: 8px; margin-bottom: 16px; font-size: 13px; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; margin-bottom: 18px; }}
    .card {{ background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 14px 16px; }}
    .card .label {{ color: #94a3b8; font-size: 12px; margin-bottom: 6px; }}
    .card .val {{ font-size: 26px; font-weight: 700; }}
    .bar-wrap {{ background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 14px 16px; margin-bottom: 18px; }}
    .bar-bg {{ background: #0f172a; border-radius: 999px; height: 10px; overflow: hidden; margin-top: 8px; }}
    .bar-fill {{ background: #38bdf8; height: 100%; width: {pct}%; transition: width 0.3s; }}
    .actions {{ display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 20px; }}
    .btn {{ display: inline-block; padding: 9px 14px; border-radius: 8px; font-size: 13px; font-weight: 600; text-decoration: none; border: 1px solid #334155; cursor: pointer; background: #1e293b; color: #f8fafc; }}
    .btn:hover {{ background: #334155; }}
    .btn.primary {{ background: #2563eb; border-color: #2563eb; }}
    .btn.primary:hover {{ background: #1d4ed8; }}
    .btn.danger {{ background: #b91c1c; border-color: #b91c1c; }}
    .btn.danger:hover {{ background: #991b1b; }}
    section {{ background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 16px; margin-bottom: 18px; }}
    h2 {{ font-size: 15px; margin: 0 0 12px; color: #f8fafc; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid #334155; }}
    th {{ color: #94a3b8; font-weight: 600; }}
    a {{ color: #38bdf8; text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    pre {{ background: #020617; color: #cbd5e1; padding: 12px; border-radius: 8px; overflow-x: auto; max-height: 320px; font-size: 12px; line-height: 1.45; margin: 0; }}
    .muted {{ color: #94a3b8; text-align: center; padding: 18px; }}
    code {{ background: #0f172a; padding: 2px 6px; border-radius: 4px; font-size: 12px; }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>
      Asphalt Sealcoating &amp; Paving Scraper
      <span class="badge">{html.escape(runner.status)}</span>
    </h1>
    <div class="sub">
      Database: <strong>{html.escape(stats['db_backend'])}</strong> &middot;
      Concurrency: <strong>{runner.concurrency}</strong> &middot;
      States: <strong>{html.escape(str(runner.states or 'ALL'))}</strong> &middot;
      Started: {html.escape(str(runner.started_at or '-'))}
    </div>

    {warning_html}
    {error_html}

    <div class="actions">
      <a class="btn primary" href="/download/excel{qs}">Download Excel (.xlsx)</a>
      <a class="btn primary" href="/download/json{qs}">Download JSON (.json)</a>
      <a class="btn" href="/api/status{qs}">JSON Status</a>
      <a class="btn" href="/{qs}">Refresh</a>
      <form method="post" action="/api/start{qs}" style="display:inline;">
        <button class="btn" type="submit">Start Scraper</button>
      </form>
      <form method="post" action="/api/stop{qs}" style="display:inline;">
        <button class="btn danger" type="submit">Stop Scraper</button>
      </form>
    </div>

    <div class="bar-wrap">
      <div style="display:flex; justify-content:space-between; font-size:13px;">
        <span>Search Queries Progress</span>
        <strong>{done_queries} / {runner.total_targets} ({pct}%)</strong>
      </div>
      <div class="bar-bg"><div class="bar-fill"></div></div>
    </div>

    <div class="grid">
      <div class="card"><div class="label">Qualified Leads</div><div class="val" style="color:#4ade80;">{stats['qualified_companies']}</div></div>
      <div class="card"><div class="label">Total Companies</div><div class="val">{stats['total_companies']}</div></div>
      <div class="card"><div class="label">Reviews Collected</div><div class="val">{stats['total_reviews']}</div></div>
      <div class="card"><div class="label">Photos Saved</div><div class="val">{stats['total_photos']}</div></div>
    </div>

    <section>
      <h2>Latest Qualified Leads (up to 30)</h2>
      <div style="overflow-x:auto;">
        <table>
          <thead>
            <tr>
              <th>Company</th>
              <th>Location</th>
              <th>Rating (Reviews)</th>
              <th>Est. Ticket</th>
              <th>Website Status</th>
              <th>Phone</th>
            </tr>
          </thead>
          <tbody>
            {table_body}
          </tbody>
        </table>
      </div>
    </section>

    <section>
      <h2>Recent Logs</h2>
      <pre>{logs_text}</pre>
    </section>
  </div>
</body>
</html>"""
    return web.Response(text=page, content_type="text/html")


def _compute_manager_stats_and_progress(calls: Dict[str, Any]):
    mgr_stats: Dict[str, Dict[str, int]] = {}
    for rec in calls.values():
        m = (rec.get("manager") or "unassigned").lower()
        st = rec.get("status") or ""
        s = mgr_stats.setdefault(m, {
            "total": 0, "AGREED_SMS": 0, "REQUESTED_EMAIL": 0, "CALLBACK": 0,
            "GATEKEEPER": 0, "VOICEMAIL": 0, "NO_ANSWER": 0, "DECLINED": 0,
        })
        s["total"] += 1
        if st in s:
            s[st] += 1

    candidate_progress: Dict[str, Dict[str, Any]] = {}
    for cid, assigned in CANDIDATE_ASSIGNED_COUNTS.items():
        processed = mgr_stats.get(cid, {}).get("total", 0)
        candidate_progress[cid] = {
            "role": "candidate",
            "label": MANAGER_LABELS.get(cid, cid),
            "assigned": assigned,
            "processed": processed,
            "remaining": max(0, assigned - processed),
        }
    return mgr_stats, candidate_progress


def _read_call_log() -> Dict[str, Any]:
    merged: Dict[str, Dict[str, Any]] = {}
    # 1. File backup (if present)
    try:
        if CALL_LOG_PATH.exists():
            raw = json.loads(CALL_LOG_PATH.read_text(encoding="utf-8"))
            for k, v in (raw.get("calls") or {}).items():
                if isinstance(v, dict):
                    merged[k] = v
    except Exception as exc:
        logger.warning(f"Failed reading call log file: {exc}")

    # 2. Database (PostgreSQL via DATABASE_URL or SQLite) takes precedence on newer timestamps
    db_calls = load_dialer_calls()
    for k, v in db_calls.items():
        prev = merged.get(k)
        if not prev or (v.get("updatedAt") or "") >= (prev.get("updatedAt") or ""):
            merged[k] = v

    mgr_stats, candidate_progress = _compute_manager_stats_and_progress(merged)
    return {
        "calls": merged,
        "managerStats": mgr_stats,
        "candidateProgress": candidate_progress,
        "storageBackend": get_db_backend_name(),
    }


def _write_call_log(data: Dict[str, Any]) -> None:
    try:
        CALL_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        CALL_LOG_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as exc:
        logger.warning(f"Failed writing call log: {exc}")


async def _send_telegram_message(text: str) -> List[Dict[str, Any]]:
    results = []
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
        for t in TELEGRAM_TARGETS:
            token = (t.get("token") or "").strip()
            chat_id = (t.get("chat_id") or "").strip()
            if not token or not chat_id:
                continue
            try:
                url = f"https://api.telegram.org/bot{token}/sendMessage"
                async with session.post(
                    url,
                    json={"chat_id": chat_id, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True},
                ) as resp:
                    body = await resp.json(content_type=None)
                    results.append({"chat_id": chat_id, "status": resp.status, "ok": bool(body.get("ok"))})
            except Exception as exc:
                logger.error(f"Telegram dispatch error ({chat_id}): {exc}")
                results.append({"chat_id": chat_id, "status": 0, "ok": False, "error": str(exc)})
    return results


async def _hydrate_calls_from_remote(force: bool = False) -> bool:
    """Pulls all persisted dialer calls from permanent Postgres (zonus.co) into local cache."""
    global _REMOTE_HYDRATED
    if _REMOTE_HYDRATED and not force:
        return True
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
            async with session.get(PERSISTENT_CALLS_API_URL) as resp:
                if resp.status != 200:
                    logger.warning(f"Remote Postgres hydrate HTTP {resp.status}")
                    return False
                payload = await resp.json(content_type=None)
                remote_calls = payload.get("calls") or {}
                if isinstance(remote_calls, dict) and remote_calls:
                    batch = [v for v in remote_calls.values() if isinstance(v, dict)]
                    upsert_dialer_calls_batch(batch)
                    data = _read_call_log()
                    _write_call_log(data)
                _REMOTE_HYDRATED = True
                logger.info(f"[POSTGRES SYNC] Hydrated {len(remote_calls)} persisted call(s) from zonus.co Postgres")
                return True
    except Exception as exc:
        logger.warning(f"Remote Postgres hydrate failed: {exc}")
        return False


async def _persist_call_remote(rec: Dict[str, Any], record_event: bool = True) -> bool:
    """Writes a single dialer call record to permanent Postgres (zonus.co)."""
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
            async with session.post(
                PERSISTENT_CALLS_API_URL,
                json={"call": rec, "recordEvent": record_event},
            ) as resp:
                if resp.status == 200:
                    body = await resp.json(content_type=None)
                    return bool(body.get("ok"))
                logger.warning(f"Remote Postgres persist HTTP {resp.status}")
                return False
    except Exception as exc:
        logger.error(f"Remote Postgres persist error: {exc}")
        return False


async def _persist_calls_batch_remote(batch: List[Dict[str, Any]]) -> bool:
    """Writes a batch of dialer call records to permanent Postgres (zonus.co)."""
    if not batch:
        return True
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=12)) as session:
            async with session.post(
                PERSISTENT_CALLS_API_URL,
                json={"calls": batch, "recordEvents": False},
            ) as resp:
                if resp.status == 200:
                    body = await resp.json(content_type=None)
                    return bool(body.get("ok"))
                return False
    except Exception as exc:
        logger.warning(f"Remote Postgres batch persist error: {exc}")
        return False


async def handle_api_calls_get(request: web.Request) -> web.Response:
    if not _REMOTE_HYDRATED:
        await _hydrate_calls_from_remote()
    data = _read_call_log()
    if _REMOTE_HYDRATED:
        data["storageBackend"] = "PostgreSQL (zonus.co)"
    mgr = (request.query.get("manager") or "").strip().lower()
    if mgr:
        filtered = {k: v for k, v in data.get("calls", {}).items() if (v.get("manager") or "").lower() == mgr}
        return web.json_response({
            "calls": filtered,
            "managerStats": data.get("managerStats", {}).get(mgr, {}),
            "candidateProgress": data.get("candidateProgress", {}).get(mgr, {}),
            "storageBackend": data.get("storageBackend", ""),
        })
    return web.json_response(data)


async def handle_api_calls_sync(request: web.Request) -> web.Response:
    """Silent two-way sync from a candidate's browser localStorage -> DB/JSON (NO Telegram spam)."""
    try:
        body = await request.json()
    except Exception:
        return web.json_response({"ok": False, "error": "Invalid JSON"}, status=400)

    manager = str(body.get("manager") or "").strip().lower()
    raw_calls = body.get("calls") or {}
    if not manager or not isinstance(raw_calls, dict):
        return web.json_response({"ok": False, "error": "manager and calls dict are required"}, status=400)

    batch: List[Dict[str, Any]] = []
    now_iso = datetime.now(timezone.utc).isoformat()
    for phone_key, rec in raw_calls.items():
        if not isinstance(rec, dict):
            continue
        status = str(rec.get("status") or "").strip()
        p_key = str(rec.get("phoneE164") or phone_key or "").strip()
        if not p_key or not status:
            continue
        batch.append({
            "manager": manager,
            "company": str(rec.get("company") or ""),
            "owner": str(rec.get("owner") or ""),
            "phone": str(rec.get("phone") or p_key),
            "phoneE164": p_key,
            "city": str(rec.get("city") or ""),
            "state": str(rec.get("state") or ""),
            "slug": str(rec.get("slug") or ""),
            "status": status,
            "note": str(rec.get("note") or ""),
            "updatedAt": str(rec.get("updatedAt") or now_iso),
        })

    synced_count = upsert_dialer_calls_batch(batch)
    remote_ok = await _persist_calls_batch_remote(batch)
    if not _REMOTE_HYDRATED:
        await _hydrate_calls_from_remote()
    data = _read_call_log()
    _write_call_log(data)

    filtered = {k: v for k, v in data.get("calls", {}).items() if (v.get("manager") or "").lower() == manager}
    logger.info(f"[CALL SYNC] Candidate '{manager}': silently synced {synced_count} call(s) (total={len(filtered)}, pg={remote_ok})")
    return web.json_response({
        "ok": True,
        "synced": synced_count,
        "persistedToPostgres": remote_ok,
        "calls": filtered,
        "managerStats": data.get("managerStats", {}).get(manager, {}),
        "candidateProgress": data.get("candidateProgress", {}).get(manager, {}),
    })


async def handle_api_calls_post(request: web.Request) -> web.Response:
    try:
        body = await request.json()
    except Exception:
        return web.json_response({"ok": False, "error": "Invalid JSON"}, status=400)

    phone_key = str(body.get("phoneE164") or body.get("phone") or "").strip()
    status = str(body.get("status") or "").strip()
    if not phone_key or not status:
        return web.json_response({"ok": False, "error": "phone and status are required"}, status=400)

    manager = str(body.get("manager") or "unassigned").strip().lower()
    company = str(body.get("company") or "—").strip()
    owner = str(body.get("owner") or "").strip()
    city = str(body.get("city") or "").strip()
    state = str(body.get("state") or "").strip()
    tz = str(body.get("timezone") or "").strip()
    slug = str(body.get("slug") or "").strip()
    zonus_url = str(body.get("zonusUrl") or (f"https://zonus.co/{slug}" if slug else "")).strip()
    note = str(body.get("note") or "").strip()
    outgoing = str(body.get("outgoingNumber") or ("+1 (567) 432-3200" if manager in ("umar", "andrey") else "+1 (585) 438-0111")).strip()
    is_test = bool(body.get("isTest", False))

    if not _REMOTE_HYDRATED:
        await _hydrate_calls_from_remote()

    data = _read_call_log()
    calls = data.setdefault("calls", {})
    rec_obj = {
        "manager": manager,
        "company": company,
        "owner": owner,
        "phone": str(body.get("phone") or phone_key),
        "phoneE164": phone_key,
        "city": city,
        "state": state,
        "slug": slug,
        "status": status,
        "note": note,
        "outgoingNumber": outgoing,
        "updatedAt": datetime.now(timezone.utc).isoformat(),
    }
    persisted_pg = False
    if not is_test:
        calls[phone_key] = rec_obj
        upsert_dialer_call(rec_obj)
        persisted_pg = await _persist_call_remote(rec_obj, record_event=True)

    mgr_stats, candidate_progress = _compute_manager_stats_and_progress(calls)
    data["managerStats"] = mgr_stats
    data["candidateProgress"] = candidate_progress
    data["lastUpdated"] = datetime.now(timezone.utc).isoformat()
    if not is_test:
        _write_call_log(data)

    ms = mgr_stats.get(manager, {
        "total": 0, "AGREED_SMS": 0, "REQUESTED_EMAIL": 0, "CALLBACK": 0,
        "GATEKEEPER": 0, "VOICEMAIL": 0, "NO_ANSWER": 0, "DECLINED": 0,
    })

    mgr_label = MANAGER_LABELS.get(manager, manager)
    status_label = OUTCOME_LABELS.get(status, status)
    loc_str = f"{city}, {state}" if city and state else (city or state or "—")
    prefix = "🧪 <b>[ТЕСТ СВЯЗКИ]</b> " if is_test else "📞 "

    tg_text = (
        f"{prefix}<b>Результат звонка: {html.escape(mgr_label)}</b>\n\n"
        f"🏢 <b>Компания:</b> {html.escape(company)}\n"
        + (f"👤 <b>Контакт:</b> {html.escape(owner)}\n" if owner else "")
        + f"📱 <b>Телефон клиента:</b> <code>{html.escape(str(body.get('phone') or phone_key))}</code>\n"
        f"☎️ <b>Наш исходящий:</b> <code>{html.escape(outgoing)}</code>\n"
        f"📍 <b>Локация:</b> {html.escape(loc_str)}" + (f" ({html.escape(tz)})" if tz else "") + "\n"
        f"🎯 <b>Итог:</b> <b>{html.escape(status_label)}</b>\n"
        + (f"📝 <b>Заметка:</b> <i>{html.escape(note)}</i>\n" if note else "")
        + (f"🔗 <b>Витрина:</b> {html.escape(zonus_url)}\n" if zonus_url else "")
        + f"\n📊 <b>Сводка ({html.escape(mgr_label)} — {ms['total']}/{CANDIDATE_ASSIGNED_COUNTS.get(manager, 50)}):</b>\n"
        f"• 🟢 Согласились на SMS: <b>{ms['AGREED_SMS']}</b>\n"
        f"• 📧 Попросили на Email: <b>{ms['REQUESTED_EMAIL']}</b>\n"
        f"• 📞 Перезвонить: <b>{ms['CALLBACK']}</b>\n"
        f"• 📋 Секретарь (не дал контакт): <b>{ms['GATEKEEPER']}</b>\n"
        f"• 🎙️ Автоответчик: <b>{ms['VOICEMAIL']}</b>\n"
        f"• 📵 Не дозвонился: <b>{ms['NO_ANSWER']}</b>\n"
        f"• ❌ Отказ: <b>{ms['DECLINED']}</b>"
    )

    tg_results = await _send_telegram_message(tg_text)
    delivered = any(r.get("ok") for r in tg_results)
    return web.json_response({
        "ok": True,
        "telegramDelivered": delivered,
        "telegramResults": tg_results,
        "persistedToPostgres": persisted_pg,
        "managerStats": ms,
    })


async def handle_api_radar_post(request: web.Request) -> web.Response:
    try:
        body = await request.json()
    except Exception:
        return web.json_response({"ok": False}, status=400)

    slug = str(body.get("slug") or "").strip()
    ua = request.headers.get("User-Agent", "")
    # Ignore automated QA / bots / localhost checks
    host = request.headers.get("Host", "")
    if not slug or "Headless" in ua or "Playwright" in ua or "bot" in ua.lower() or "127.0.0.1" in host or "localhost" in host:
        return web.json_response({"ok": True, "skipped": True})

    event = {
        "slug": slug,
        "screen": str(body.get("screen") or ""),
        "referrer": str(body.get("referrer") or ""),
        "ua": ua[:160],
        "ts": datetime.now(timezone.utc).isoformat(),
    }
    try:
        RADAR_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        existing = json.loads(RADAR_LOG_PATH.read_text(encoding="utf-8")) if RADAR_LOG_PATH.exists() else []
        existing.append(event)
        RADAR_LOG_PATH.write_text(json.dumps(existing[-500:], ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass

    device = "📱 Mobile" if any(k in ua for k in ("iPhone", "Android", "Mobile")) else "💻 Desktop"
    tg_text = (
        f"👀 <b>Visitor Radar (Water): открыли витрину!</b>\n\n"
        f"🔗 <b>Страница:</b> https://zonus.co/{html.escape(slug)}\n"
        f"📟 <b>Устройство:</b> {device} ({html.escape(event['screen'])})"
    )
    asyncio.create_task(_send_telegram_message(tg_text))
    return web.json_response({"ok": True})


async def handle_showcase_root(request: web.Request) -> web.Response:
    index_file = SITE_PAGES_DIR / "index.html"
    if index_file.is_file():
        return web.FileResponse(index_file, headers={"Cache-Control": "public, max-age=300"})
    return await handle_dashboard(request)


async def handle_asset_file(request: web.Request) -> web.Response:
    fname = request.match_info.get("filename", "")
    if not SAFE_FILE_RE.match(fname):
        raise web.HTTPNotFound()
    target = SITE_ASSETS_DIR / fname
    if not target.is_file():
        raise web.HTTPNotFound()
    return web.FileResponse(target, headers={"Cache-Control": "public, max-age=86400"})


async def handle_photo_file(request: web.Request) -> web.Response:
    slug = request.match_info.get("slug", "")
    fname = request.match_info.get("filename", "")
    if not SAFE_SLUG_RE.match(slug) or not SAFE_FILE_RE.match(fname):
        raise web.HTTPNotFound()
    target = SITE_PHOTOS_DIR / slug / fname
    if not target.is_file():
        raise web.HTTPNotFound()
    return web.FileResponse(target, headers={"Cache-Control": "public, max-age=604800"})


async def handle_dialer_index(request: web.Request) -> web.Response:
    target = SITE_DIALERS_DIR / "index.html"
    if not target.is_file():
        raise web.HTTPNotFound()
    return web.FileResponse(target, headers={"Cache-Control": "no-cache"})


async def handle_dialer_manager(request: web.Request) -> web.Response:
    mgr = (request.match_info.get("manager") or "").strip().lower()
    if mgr not in ("pavel", "umar", "andrey"):
        raise web.HTTPNotFound()
    target = SITE_DIALERS_DIR / f"{mgr}.html"
    if not target.is_file():
        raise web.HTTPNotFound()
    return web.FileResponse(target, headers={"Cache-Control": "no-cache"})


async def handle_contractor_page(request: web.Request) -> web.Response:
    slug = (request.match_info.get("slug") or "").strip().lower()
    if slug in ("pavel", "umar", "andrey"):
        target = SITE_DIALERS_DIR / f"{slug}.html"
        if target.is_file():
            return web.FileResponse(target, headers={"Cache-Control": "no-cache"})
    if not SAFE_SLUG_RE.match(slug):
        raise web.HTTPNotFound()
    target = SITE_PAGES_DIR / slug / "index.html"
    if not target.is_file():
        raise web.HTTPNotFound()
    return web.FileResponse(target, headers={"Cache-Control": "public, max-age=600"})


async def handle_contractor_ru_page(request: web.Request) -> web.Response:
    slug = (request.match_info.get("slug") or "").strip().lower()
    if not SAFE_SLUG_RE.match(slug):
        raise web.HTTPNotFound()
    target = SITE_PAGES_DIR / slug / "ru" / "index.html"
    if not target.is_file():
        raise web.HTTPNotFound()
    return web.FileResponse(target, headers={"Cache-Control": "public, max-age=600"})


async def on_startup(app: web.Application):
    await asyncio.to_thread(init_db)
    await _hydrate_calls_from_remote(force=True)
    runner: ScraperRunner = app["runner"]
    # Default AUTO_START to False when serving showcase pages so Railway stays fast & lightweight
    default_auto = not (SITE_PAGES_DIR / "index.html").is_file()
    if _env_bool("AUTO_START", default_auto):
        logger.info("AUTO_START enabled — launching background scraper task...")
        runner.start()
    else:
        logger.info("AUTO_START disabled — serving Water Softening showcase pages & Pavel dialer.")


async def on_cleanup(app: web.Application):
    runner: ScraperRunner = app["runner"]
    if runner.is_running():
        logger.info("Shutting down — stopping background scraper task...")
        await runner.stop()


def create_app() -> web.Application:
    app = web.Application()
    app["runner"] = ScraperRunner()
    app.on_startup.append(on_startup)
    app.on_cleanup.append(on_cleanup)

    # Core health & scraper admin routes
    app.router.add_get("/health", handle_health)
    app.router.add_get("/scraper", handle_dashboard)
    app.router.add_get("/api/status", handle_api_status)
    app.router.add_get("/download/excel", handle_download_excel)
    app.router.add_get("/download/json", handle_download_json)
    app.router.add_post("/api/start", handle_start)
    app.router.add_post("/api/stop", handle_stop)

    # Dialer & Visitor Radar APIs (Telegram wired + silent two-way sync)
    app.router.add_get("/api/calls", handle_api_calls_get)
    app.router.add_post("/api/calls", handle_api_calls_post)
    app.router.add_post("/api/calls/sync", handle_api_calls_sync)
    app.router.add_post("/api/radar", handle_api_radar_post)

    # Static assets & review photos
    app.router.add_get("/assets/{filename}", handle_asset_file)
    app.router.add_get("/photos/{slug}/{filename}", handle_photo_file)

    # Dialers (Anna, Ainura, Natalia)
    app.router.add_get("/call", handle_dialer_index)
    app.router.add_get("/call/", handle_dialer_index)
    app.router.add_get("/call/{manager}", handle_dialer_manager)
    app.router.add_get("/call/{manager}/", handle_dialer_manager)

    # Showcase directory + 150 EN & 150 RU contractor pages
    app.router.add_get("/", handle_showcase_root)
    app.router.add_get("/{slug}/ru", handle_contractor_ru_page)
    app.router.add_get("/{slug}/ru/", handle_contractor_ru_page)
    app.router.add_get("/{slug}", handle_contractor_page)
    app.router.add_get("/{slug}/", handle_contractor_page)
    return app


def main():
    _setup_web_logger()
    port = int(os.getenv("PORT", "8080"))
    logger.info(f"Starting web server on 0.0.0.0:{port} (DB: {get_db_backend_name()})")
    web.run_app(create_app(), host="0.0.0.0", port=port)


if __name__ == "__main__":
    main()
