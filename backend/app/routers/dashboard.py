"""Dashboard, Sync Status, and Source Registry Status endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Query

from app.database import db, parse_json_field, utc_now_iso

router = APIRouter(prefix="/api/v1", tags=["Dashboard & Sync"])


@router.get("/dashboard")
def get_dashboard(
    user_id: str = Query(default="default-scholar"),
    data_mode: str = Query(default="STANDARD", pattern="^(STANDARD|DATA_SAVER|WIFI_ONLY)$"),
) -> dict:
    limit = 4 if data_mode == "DATA_SAVER" else 8
    with db.connect() as conn:
        last_sync_row = conn.execute(
            "SELECT MAX(last_success_at) AS last_sync FROM data_sources"
        ).fetchone()
        degraded_sources = [
            dict(r)
            for r in conn.execute(
                "SELECT id, name, category, status, last_success_at, last_error FROM data_sources WHERE status IN ('UNAVAILABLE', 'DEGRADED', 'AWAITING_API_KEY')"
            ).fetchall()
        ]
        news_rows = [dict(r) for r in conn.execute("SELECT * FROM news_articles ORDER BY COALESCE(published_at, retrieved_at) DESC LIMIT ?", (limit * 3,)).fetchall()]
        paper_rows = [dict(r) for r in conn.execute("SELECT * FROM research_papers ORDER BY COALESCE(published_at, retrieved_at) DESC LIMIT ?", (limit,)).fetchall()]
        for p in paper_rows:
            p["authors"] = parse_json_field(p.pop("authors_json", "[]"), [])
            p["keywords"] = parse_json_field(p.pop("keywords_json", "[]"), [])
            if data_mode == "DATA_SAVER" and p.get("abstract"):
                p["abstract"] = p["abstract"][:180] + "..."
        conf_rows = [dict(r) for r in conn.execute("SELECT * FROM conferences ORDER BY full_paper_deadline ASC LIMIT ?", (limit,)).fetchall()]
        fell_rows = [dict(r) for r in conn.execute("SELECT * FROM fellowships ORDER BY closing_date ASC LIMIT ?", (limit,)).fetchall()]
        fund_rows = [dict(r) for r in conn.execute("SELECT * FROM funding_opportunities ORDER BY closing_date ASC LIMIT ?", (limit,)).fetchall()]
        patent_rows = [dict(r) for r in conn.execute("SELECT * FROM patents ORDER BY COALESCE(publication_date, retrieved_at) DESC LIMIT ?", (limit,)).fetchall()]

    return {
        "server_time": utc_now_iso(),
        "last_successful_sync": last_sync_row["last_sync"] if last_sync_row else None,
        "data_mode": data_mode,
        "source_warnings": degraded_sources,
        "sections": {
            "todays_ece_news": [n for n in news_rows if n["category"] not in ("ieee_updates", "semiconductor_industry", "government_notifications")][:limit],
            "latest_research_papers": paper_rows,
            "breaking_updates": [n for n in news_rows if n.get("is_breaking")][:limit],
            "ieee_updates": [n for n in news_rows if n["category"] == "ieee_updates"][:limit],
            "semiconductor_news": [n for n in news_rows if n["category"] == "semiconductor_industry"][:limit],
            "upcoming_conferences": conf_rows,
            "phd_fellowships": fell_rows,
            "research_funding": fund_rows,
            "patent_updates": patent_rows,
            "government_notifications": [n for n in news_rows if n["category"] == "government_notifications"][:limit],
        },
    }


@router.get("/sync/status")
def get_sync_status() -> dict:
    with db.connect() as conn:
        counts = conn.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM news_articles) AS news_count,
                (SELECT COUNT(*) FROM research_papers) AS papers_count,
                (SELECT COUNT(*) FROM conferences) AS conferences_count,
                (SELECT COUNT(*) FROM fellowships) AS fellowships_count,
                (SELECT COUNT(*) FROM funding_opportunities) AS funding_count,
                (SELECT COUNT(*) FROM patents) AS patents_count,
                (SELECT MAX(last_success_at) FROM data_sources) AS last_successful_sync
            """
        ).fetchone()
    return {"status": "ok", "server_time": utc_now_iso(), **dict(counts)}


@router.get("/sources/status")
def get_sources_status() -> dict:
    with db.connect() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT id, name, category, source_type, priority, auth_required, api_key_env_var,
                       is_enabled, status, last_success_at, last_failure_at, last_error, terms_of_use_url
                FROM data_sources ORDER BY priority ASC, name ASC
                """
            ).fetchall()
        ]
    return {"count": len(rows), "sources": rows}
