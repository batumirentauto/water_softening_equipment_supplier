"""
Database manager for companies, reviews, photos and qualification filtering.
Supports PostgreSQL via DATABASE_URL (Railway) with automatic SQLite fallback locally.
"""

import json
import sqlite3
from contextlib import contextmanager
from typing import Any, Dict, Iterator, List, Optional

from loguru import logger
from config import DATABASE_URL, DB_PATH

try:
    import psycopg2
    import psycopg2.extras
except ImportError:  # Local environment without psycopg2 still works with SQLite
    psycopg2 = None  # type: ignore


def is_postgres() -> bool:
    return bool(DATABASE_URL)


def get_db_backend_name() -> str:
    return "PostgreSQL" if is_postgres() else f"SQLite ({DB_PATH.name})"


class _CompatCursor:
    """Thin cursor wrapper that translates '?' placeholders to '%s' for PostgreSQL."""

    def __init__(self, cursor: Any, is_pg: bool):
        self._cursor = cursor
        self._is_pg = is_pg

    def _prepare_sql(self, sql: str) -> str:
        if self._is_pg:
            return sql.replace("?", "%s")
        return sql

    def execute(self, sql: str, params: Any = None):
        prepared = self._prepare_sql(sql)
        if params is None:
            self._cursor.execute(prepared)
        else:
            self._cursor.execute(prepared, params)
        return self

    def executemany(self, sql: str, seq_of_params: Any):
        prepared = self._prepare_sql(sql)
        self._cursor.executemany(prepared, seq_of_params)
        return self

    def fetchone(self):
        return self._cursor.fetchone()

    def fetchall(self):
        return self._cursor.fetchall()

    def fetchmany(self, size: Optional[int] = None):
        if size is None:
            return self._cursor.fetchmany()
        return self._cursor.fetchmany(size)

    @property
    def rowcount(self) -> int:
        return self._cursor.rowcount

    @property
    def description(self):
        return self._cursor.description

    def close(self):
        self._cursor.close()

    def __iter__(self):
        return iter(self._cursor)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


class _CompatConnection:
    """Unified connection wrapper over psycopg2 and sqlite3."""

    def __init__(self, conn: Any, is_pg: bool):
        self._conn = conn
        self._is_pg = is_pg

    def cursor(self) -> _CompatCursor:
        if self._is_pg:
            return _CompatCursor(
                self._conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor),
                is_pg=True,
            )
        return _CompatCursor(self._conn.cursor(), is_pg=False)

    def execute(self, sql: str, params: Any = None) -> _CompatCursor:
        cur = self.cursor()
        cur.execute(sql, params)
        return cur

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        self._conn.close()


@contextmanager
def get_db_connection() -> Iterator[_CompatConnection]:
    if is_postgres():
        if psycopg2 is None:
            raise RuntimeError(
                "DATABASE_URL is set, but psycopg2-binary is not installed. "
                "Install it with: pip install psycopg2-binary"
            )
        raw_conn = psycopg2.connect(DATABASE_URL)
        conn = _CompatConnection(raw_conn, is_pg=True)
    else:
        raw_conn = sqlite3.connect(DB_PATH, timeout=30.0)
        raw_conn.execute("PRAGMA journal_mode=WAL;")
        raw_conn.execute("PRAGMA busy_timeout=15000;")
        raw_conn.row_factory = sqlite3.Row
        conn = _CompatConnection(raw_conn, is_pg=False)

    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Initializes PostgreSQL or SQLite schema for the scraper."""
    logger.info(f"Initializing database backend: {get_db_backend_name()}")

    with get_db_connection() as conn:
        cursor = conn.cursor()

        if is_postgres():
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS companies (
                id SERIAL PRIMARY KEY,
                place_id TEXT UNIQUE,
                name TEXT NOT NULL,
                state TEXT,
                city TEXT,
                address TEXT,
                phone TEXT,
                website TEXT,
                maps_url TEXT,
                rating DOUBLE PRECISION,
                reviews_count INTEGER,
                latest_review_date TEXT,
                latest_review_days_ago INTEGER,
                latest_review_valid INTEGER DEFAULT 0,
                estimated_avg_ticket DOUBLE PRECISION,
                passed_ticket_filter INTEGER DEFAULT 0,
                avg_explicit_price DOUBLE PRECISION,
                is_team INTEGER DEFAULT 0,
                team_confidence DOUBLE PRECISION,
                team_mentions_count INTEGER DEFAULT 0,
                solo_mentions_count INTEGER DEFAULT 0,
                team_quotes TEXT,
                price_quotes TEXT,
                is_qualified INTEGER DEFAULT 0,
                rejection_reasons TEXT,
                website_status_type TEXT,
                passed_website_filter INTEGER DEFAULT 0,
                website_details TEXT,
                photos_count INTEGER DEFAULT 0,
                reviews_collected_count INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS reviews (
                id SERIAL PRIMARY KEY,
                company_id INTEGER REFERENCES companies(id) ON DELETE CASCADE,
                place_id TEXT,
                review_id TEXT,
                author_name TEXT,
                rating DOUBLE PRECISION,
                date_text TEXT,
                estimated_days_ago INTEGER,
                review_text TEXT,
                owner_response TEXT,
                extracted_prices TEXT,
                has_team_signal INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(company_id, review_id)
            );
            """)

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS photos (
                id SERIAL PRIMARY KEY,
                company_id INTEGER REFERENCES companies(id) ON DELETE CASCADE,
                place_id TEXT,
                review_id TEXT,
                photo_url TEXT,
                local_filepath TEXT,
                is_downloaded INTEGER DEFAULT 0,
                caption TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS search_queries (
                query TEXT PRIMARY KEY,
                results_found INTEGER,
                completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS dialer_calls (
                phone_e164 TEXT PRIMARY KEY,
                manager TEXT NOT NULL,
                company TEXT,
                owner TEXT,
                phone TEXT,
                city TEXT,
                state TEXT,
                slug TEXT,
                status TEXT NOT NULL,
                note TEXT,
                updated_at TEXT NOT NULL
            );
            """)

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_companies_qualified ON companies(is_qualified);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_companies_state ON companies(state);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_reviews_company ON reviews(company_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_photos_company ON photos(company_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dialer_calls_manager ON dialer_calls(manager);")
        else:
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS companies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                place_id TEXT UNIQUE,
                name TEXT NOT NULL,
                state TEXT,
                city TEXT,
                address TEXT,
                phone TEXT,
                website TEXT,
                maps_url TEXT,
                rating REAL,
                reviews_count INTEGER,
                latest_review_date TEXT,
                latest_review_days_ago INTEGER,
                latest_review_valid BOOLEAN,
                estimated_avg_ticket REAL,
                passed_ticket_filter BOOLEAN,
                avg_explicit_price REAL,
                is_team BOOLEAN,
                team_confidence REAL,
                team_mentions_count INTEGER,
                solo_mentions_count INTEGER,
                team_quotes TEXT,
                price_quotes TEXT,
                is_qualified BOOLEAN,
                rejection_reasons TEXT,
                website_status_type TEXT,
                passed_website_filter BOOLEAN,
                website_details TEXT,
                photos_count INTEGER DEFAULT 0,
                reviews_collected_count INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)

            # Schema migrations for existing SQLite databases
            cursor.execute("PRAGMA table_info(companies)")
            existing_cols = [col[1] for col in cursor.fetchall()]
            if "website_status_type" not in existing_cols:
                cursor.execute("ALTER TABLE companies ADD COLUMN website_status_type TEXT")
            if "passed_website_filter" not in existing_cols:
                cursor.execute("ALTER TABLE companies ADD COLUMN passed_website_filter BOOLEAN")
            if "website_details" not in existing_cols:
                cursor.execute("ALTER TABLE companies ADD COLUMN website_details TEXT")

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_id INTEGER,
                place_id TEXT,
                review_id TEXT,
                author_name TEXT,
                rating REAL,
                date_text TEXT,
                estimated_days_ago INTEGER,
                review_text TEXT,
                owner_response TEXT,
                extracted_prices TEXT,
                has_team_signal BOOLEAN,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE,
                UNIQUE(company_id, review_id)
            );
            """)

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS photos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_id INTEGER,
                place_id TEXT,
                review_id TEXT,
                photo_url TEXT,
                local_filepath TEXT,
                is_downloaded BOOLEAN DEFAULT 0,
                caption TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
            );
            """)

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS search_queries (
                query TEXT PRIMARY KEY,
                results_found INTEGER,
                completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS dialer_calls (
                phone_e164 TEXT PRIMARY KEY,
                manager TEXT NOT NULL,
                company TEXT,
                owner TEXT,
                phone TEXT,
                city TEXT,
                state TEXT,
                slug TEXT,
                status TEXT NOT NULL,
                note TEXT,
                updated_at TEXT NOT NULL
            );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dialer_calls_manager ON dialer_calls(manager);")


def save_company(data: Dict[str, Any]) -> int:
    """Inserts or updates a company record."""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        team_quotes_json = json.dumps(data.get("sample_team_quotes", []))
        price_quotes_json = json.dumps(data.get("sample_price_quotes", []))
        rejection_reasons_json = json.dumps(data.get("rejection_reasons", []))

        cursor.execute("""
        INSERT INTO companies (
            place_id, name, state, city, address, phone, website, maps_url,
            rating, reviews_count, latest_review_date, latest_review_days_ago,
            latest_review_valid, estimated_avg_ticket, passed_ticket_filter,
            avg_explicit_price, is_team, team_confidence, team_mentions_count,
            solo_mentions_count, team_quotes, price_quotes, is_qualified,
            rejection_reasons, website_status_type, passed_website_filter,
            website_details, photos_count, reviews_collected_count, updated_at
        ) VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?,
            ?, ?, ?,
            ?, ?, ?, ?,
            ?, ?, ?, ?,
            ?, ?, ?, ?,
            ?, ?, CURRENT_TIMESTAMP
        )
        ON CONFLICT(place_id) DO UPDATE SET
            name=excluded.name,
            rating=excluded.rating,
            reviews_count=excluded.reviews_count,
            phone=coalesce(excluded.phone, companies.phone),
            website=coalesce(excluded.website, companies.website),
            address=coalesce(excluded.address, companies.address),
            latest_review_date=excluded.latest_review_date,
            latest_review_days_ago=excluded.latest_review_days_ago,
            latest_review_valid=excluded.latest_review_valid,
            estimated_avg_ticket=excluded.estimated_avg_ticket,
            passed_ticket_filter=excluded.passed_ticket_filter,
            avg_explicit_price=excluded.avg_explicit_price,
            is_team=excluded.is_team,
            team_confidence=excluded.team_confidence,
            team_mentions_count=excluded.team_mentions_count,
            solo_mentions_count=excluded.solo_mentions_count,
            team_quotes=excluded.team_quotes,
            price_quotes=excluded.price_quotes,
            is_qualified=excluded.is_qualified,
            rejection_reasons=excluded.rejection_reasons,
            website_status_type=excluded.website_status_type,
            passed_website_filter=excluded.passed_website_filter,
            website_details=excluded.website_details,
            photos_count=excluded.photos_count,
            reviews_collected_count=excluded.reviews_collected_count,
            updated_at=CURRENT_TIMESTAMP
        """, (
            data.get("place_id"),
            data.get("name"),
            data.get("state"),
            data.get("city"),
            data.get("address"),
            data.get("phone"),
            data.get("website"),
            data.get("maps_url"),
            data.get("rating"),
            data.get("reviews_count"),
            data.get("latest_review_date"),
            data.get("latest_review_days_ago"),
            1 if data.get("latest_review_valid") else 0,
            data.get("estimated_avg_ticket"),
            1 if data.get("passed_ticket_filter") else 0,
            data.get("avg_explicit_price"),
            1 if data.get("is_team") else 0,
            data.get("team_confidence"),
            data.get("team_mentions_count", 0),
            data.get("solo_mentions_count", 0),
            team_quotes_json,
            price_quotes_json,
            1 if data.get("is_qualified") else 0,
            rejection_reasons_json,
            data.get("website_status_type"),
            1 if data.get("passed_website_filter") else 0,
            data.get("website_details"),
            data.get("photos_count", 0),
            data.get("reviews_collected_count", 0),
        ))

        cursor.execute("SELECT id FROM companies WHERE place_id = ?", (data.get("place_id"),))
        row = cursor.fetchone()
        return row["id"] if row else 0


def save_reviews(company_id: int, place_id: str, reviews: List[Dict[str, Any]]):
    """Saves parsed reviews for a company."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        for rev in reviews:
            prices_json = json.dumps(rev.get("extracted_prices", []))
            cursor.execute("""
            INSERT INTO reviews (
                company_id, place_id, review_id, author_name, rating,
                date_text, estimated_days_ago, review_text, owner_response,
                extracted_prices, has_team_signal
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(company_id, review_id) DO UPDATE SET
                author_name=excluded.author_name,
                rating=excluded.rating,
                date_text=excluded.date_text,
                estimated_days_ago=excluded.estimated_days_ago,
                review_text=excluded.review_text,
                owner_response=excluded.owner_response,
                extracted_prices=excluded.extracted_prices,
                has_team_signal=excluded.has_team_signal
            """, (
                company_id,
                place_id,
                rev.get("review_id"),
                rev.get("author_name"),
                rev.get("rating"),
                rev.get("date_text"),
                rev.get("estimated_days_ago"),
                rev.get("text"),
                rev.get("owner_response"),
                prices_json,
                1 if rev.get("has_team_signal") else 0,
            ))


def save_photos(company_id: int, place_id: str, photos: List[Dict[str, Any]]):
    """Saves photo metadata and review associations."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        for p in photos:
            cursor.execute("""
            INSERT INTO photos (
                company_id, place_id, review_id, photo_url,
                local_filepath, is_downloaded, caption
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                company_id,
                place_id,
                p.get("review_id"),
                p.get("photo_url"),
                p.get("local_filepath"),
                1 if p.get("is_downloaded") else 0,
                p.get("caption"),
            ))


def mark_search_done(query: str, results_found: int):
    with get_db_connection() as conn:
        conn.execute(
            """
            INSERT INTO search_queries (query, results_found, completed_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(query) DO UPDATE SET
                results_found = excluded.results_found,
                completed_at = CURRENT_TIMESTAMP
            """,
            (query, results_found),
        )


def is_search_done(query: str) -> bool:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM search_queries WHERE query = ?", (query,))
        return cursor.fetchone() is not None


def company_exists(place_id: str) -> bool:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM companies WHERE place_id = ?", (place_id,))
        return cursor.fetchone() is not None


def get_qualified_companies(limit: Optional[int] = None) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        sql = "SELECT * FROM companies WHERE is_qualified = 1 ORDER BY updated_at DESC, rating DESC, reviews_count DESC"
        if limit is not None:
            sql += " LIMIT ?"
            cursor.execute(sql, (limit,))
        else:
            cursor.execute(sql)
        return [dict(row) for row in cursor.fetchall()]


def get_all_companies() -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM companies ORDER BY is_qualified DESC, rating DESC")
        return [dict(row) for row in cursor.fetchall()]


def get_db_stats() -> Dict[str, Any]:
    """Returns summary statistics for status dashboards and health checks."""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) AS cnt FROM companies")
        total_companies = cursor.fetchone()["cnt"]

        cursor.execute("SELECT COUNT(*) AS cnt FROM companies WHERE is_qualified = 1")
        qualified_companies = cursor.fetchone()["cnt"]

        cursor.execute("SELECT COUNT(*) AS cnt FROM reviews")
        total_reviews = cursor.fetchone()["cnt"]

        cursor.execute("SELECT COUNT(*) AS cnt FROM photos")
        total_photos = cursor.fetchone()["cnt"]

        cursor.execute("SELECT COUNT(*) AS cnt FROM search_queries")
        completed_queries = cursor.fetchone()["cnt"]

        cursor.execute("""
            SELECT state, COUNT(*) AS total, SUM(CASE WHEN is_qualified = 1 THEN 1 ELSE 0 END) AS qualified
            FROM companies
            GROUP BY state
            ORDER BY qualified DESC, total DESC
            LIMIT 15
        """)
        top_states = [dict(r) for r in cursor.fetchall()]

    return {
        "db_backend": get_db_backend_name(),
        "is_postgres": is_postgres(),
        "total_companies": int(total_companies or 0),
        "qualified_companies": int(qualified_companies or 0),
        "total_reviews": int(total_reviews or 0),
        "total_photos": int(total_photos or 0),
        "completed_queries": int(completed_queries or 0),
        "top_states": top_states,
    }


def upsert_dialer_call(rec: Dict[str, Any]) -> None:
    """Persists a single dialer call outcome in PostgreSQL (if DATABASE_URL is set) or SQLite."""
    phone_e164 = str(rec.get("phoneE164") or rec.get("phone") or "").strip()
    status = str(rec.get("status") or "").strip()
    if not phone_e164 or not status:
        return
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO dialer_calls (
                phone_e164, manager, company, owner, phone, city, state, slug, status, note, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(phone_e164) DO UPDATE SET
                manager = excluded.manager,
                company = excluded.company,
                owner = excluded.owner,
                phone = excluded.phone,
                city = excluded.city,
                state = excluded.state,
                slug = excluded.slug,
                status = excluded.status,
                note = excluded.note,
                updated_at = excluded.updated_at
            """,
            (
                phone_e164,
                str(rec.get("manager") or "unassigned").strip().lower(),
                str(rec.get("company") or ""),
                str(rec.get("owner") or ""),
                str(rec.get("phone") or phone_e164),
                str(rec.get("city") or ""),
                str(rec.get("state") or ""),
                str(rec.get("slug") or ""),
                status,
                str(rec.get("note") or ""),
                str(rec.get("updatedAt") or ""),
            ),
        )


def upsert_dialer_calls_batch(records: List[Dict[str, Any]]) -> int:
    """Silently merges a batch of dialer call records into PostgreSQL/SQLite without overwriting newer rows."""
    if not records:
        return 0
    existing = load_dialer_calls()
    synced = 0
    with get_db_connection() as conn:
        cursor = conn.cursor()
        for rec in records:
            phone_e164 = str(rec.get("phoneE164") or rec.get("phone") or "").strip()
            status = str(rec.get("status") or "").strip()
            if not phone_e164 or not status:
                continue
            incoming_ts = str(rec.get("updatedAt") or "")
            prev = existing.get(phone_e164)
            if prev and (prev.get("updatedAt") or "") > incoming_ts and incoming_ts:
                continue
            cursor.execute(
                """
                INSERT INTO dialer_calls (
                    phone_e164, manager, company, owner, phone, city, state, slug, status, note, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(phone_e164) DO UPDATE SET
                    manager = excluded.manager,
                    company = CASE WHEN excluded.company != '' THEN excluded.company ELSE dialer_calls.company END,
                    owner = CASE WHEN excluded.owner != '' THEN excluded.owner ELSE dialer_calls.owner END,
                    phone = CASE WHEN excluded.phone != '' THEN excluded.phone ELSE dialer_calls.phone END,
                    city = CASE WHEN excluded.city != '' THEN excluded.city ELSE dialer_calls.city END,
                    state = CASE WHEN excluded.state != '' THEN excluded.state ELSE dialer_calls.state END,
                    slug = CASE WHEN excluded.slug != '' THEN excluded.slug ELSE dialer_calls.slug END,
                    status = excluded.status,
                    note = excluded.note,
                    updated_at = excluded.updated_at
                """,
                (
                    phone_e164,
                    str(rec.get("manager") or "unassigned").strip().lower(),
                    str(rec.get("company") or ""),
                    str(rec.get("owner") or ""),
                    str(rec.get("phone") or phone_e164),
                    str(rec.get("city") or ""),
                    str(rec.get("state") or ""),
                    str(rec.get("slug") or ""),
                    status,
                    str(rec.get("note") or ""),
                    incoming_ts,
                ),
            )
            synced += 1
    return synced


def load_dialer_calls() -> Dict[str, Dict[str, Any]]:
    """Loads all persisted dialer call outcomes keyed by phone_e164."""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM dialer_calls")
            rows = cursor.fetchall()
        out: Dict[str, Dict[str, Any]] = {}
        for r in rows:
            d = dict(r)
            key = d["phone_e164"]
            out[key] = {
                "manager": d.get("manager") or "unassigned",
                "company": d.get("company") or "",
                "owner": d.get("owner") or "",
                "phone": d.get("phone") or key,
                "phoneE164": key,
                "city": d.get("city") or "",
                "state": d.get("state") or "",
                "slug": d.get("slug") or "",
                "status": d.get("status") or "",
                "note": d.get("note") or "",
                "updatedAt": d.get("updated_at") or "",
            }
        return out
    except Exception as exc:
        logger.warning(f"Failed loading dialer_calls from DB: {exc}")
        return {}


# ---- Parser V4 seen_places compatibility helpers ----
_seen_places_cache = set()


def is_place_seen(place_id: str) -> bool:
    if not place_id:
        return False
    if place_id in _seen_places_cache:
        return True
    try:
        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT 1 FROM seen_places WHERE place_id = ? LIMIT 1", (place_id,))
            if cur.fetchone():
                _seen_places_cache.add(place_id)
                return True
    except Exception:
        pass
    return False


def claim_place_if_unseen(place_id: str) -> bool:
    if not place_id or is_place_seen(place_id):
        return False
    _seen_places_cache.add(place_id)
    return True


def mark_place_seen(place_id: str, status: str = "checked", reason: str = ""):
    if not place_id:
        return
    _seen_places_cache.add(place_id)
    try:
        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute(
                "CREATE TABLE IF NOT EXISTS seen_places (place_id TEXT PRIMARY KEY, status TEXT, reason TEXT, seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"
            )
            cur.execute(
                "INSERT OR REPLACE INTO seen_places (place_id, status, reason) VALUES (?, ?, ?)",
                (place_id, status, reason),
            )
            conn.commit()
    except Exception:
        pass
