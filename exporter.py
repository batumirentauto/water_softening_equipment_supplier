"""
Exporter for Google Maps Asphalt Sealcoating & Small Paving Contractor Scraper.
Produces multi-sheet Excel reports and JSON database dumps (compatible with SQLite and PostgreSQL).
"""

import io
import json
import pandas as pd
from typing import Any, Dict, List
from loguru import logger
from config import EXCEL_PATH, JSON_PATH
from db import get_db_connection


def _fetch_all_tables() -> Dict[str, List[Dict[str, Any]]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM companies")
        companies = [dict(r) for r in cursor.fetchall()]

        cursor.execute("SELECT * FROM reviews")
        reviews = [dict(r) for r in cursor.fetchall()]

        cursor.execute("SELECT * FROM photos")
        photos = [dict(r) for r in cursor.fetchall()]

    return {
        "companies": companies,
        "reviews": reviews,
        "photos": photos,
    }


def _strip_timezones(df: pd.DataFrame) -> pd.DataFrame:
    """openpyxl does not allow timezone-aware datetimes; make them naive."""
    if df.empty:
        return df
    for col in df.columns:
        if isinstance(df[col].dtype, pd.DatetimeTZDtype):
            df[col] = df[col].dt.tz_localize(None)
    return df


def build_json_bytes() -> bytes:
    """Generates a JSON dump of all database tables in memory."""
    tables = _fetch_all_tables()
    companies = tables["companies"]

    data = {
        "export_date": pd.Timestamp.now().isoformat(),
        "total_companies": len(companies),
        "qualified_companies": len([c for c in companies if c.get("is_qualified")]),
        "companies": companies,
        "reviews": tables["reviews"],
        "photos": tables["photos"],
    }
    return json.dumps(data, indent=2, ensure_ascii=False, default=str).encode("utf-8")


def export_to_json():
    """Dumps all database tables into a structured JSON file."""
    payload = build_json_bytes()
    with open(JSON_PATH, "wb") as f:
        f.write(payload)
    logger.info(f"JSON export completed: {JSON_PATH}")


def build_excel_bytes() -> bytes:
    """Generates a multi-sheet Excel workbook in memory."""
    tables = _fetch_all_tables()
    df_companies = _strip_timezones(pd.DataFrame(tables["companies"]))
    df_reviews = _strip_timezones(pd.DataFrame(tables["reviews"]))
    df_photos = _strip_timezones(pd.DataFrame(tables["photos"]))

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        if df_companies.empty:
            pd.DataFrame(columns=["info"]).assign(info=["No companies collected yet."]).to_excel(
                writer, sheet_name="Qualified Companies", index=False
            )
        else:
            df_qualified = df_companies[df_companies["is_qualified"] == 1].copy()

            df_state_summary = df_companies.groupby("state", dropna=False).agg(
                total_found=("id", "count"),
                qualified=("is_qualified", "sum"),
                avg_rating=("rating", "mean"),
                avg_reviews=("reviews_count", "mean"),
                avg_ticket=("estimated_avg_ticket", "mean"),
            ).reset_index()

            df_website_summary = df_companies.groupby("website_status_type", dropna=False).agg(
                count=("id", "count"),
                passed_filter=("passed_website_filter", "sum"),
            ).reset_index()

            df_qualified.to_excel(writer, sheet_name="Qualified Companies", index=False)
            df_companies.to_excel(writer, sheet_name="All Discovered Companies", index=False)
            df_reviews.to_excel(writer, sheet_name="All Reviews", index=False)
            df_photos.to_excel(writer, sheet_name="Photos Archive", index=False)
            df_state_summary.to_excel(writer, sheet_name="State Summary", index=False)
            df_website_summary.to_excel(writer, sheet_name="Website Status Breakdown", index=False)

    return buf.getvalue()


def export_to_excel():
    """Generates an Excel workbook with formatted sheets for analysis."""
    tables = _fetch_all_tables()
    if not tables["companies"]:
        logger.warning("No companies in database to export.")
        return

    payload = build_excel_bytes()
    with open(EXCEL_PATH, "wb") as f:
        f.write(payload)
    logger.info(f"Excel workbook exported successfully: {EXCEL_PATH}")
