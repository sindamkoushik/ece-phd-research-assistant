"""ECE Technical News, IEEE Updates, Semiconductor, and Government Notifications endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Query

from app.database import ECE_NEWS_CATEGORIES, db, parse_json_field

router = APIRouter(prefix="/api/v1/news", tags=["ECE News & Updates"])


@router.get("/categories")
def list_news_categories() -> dict:
    return {"categories": ECE_NEWS_CATEGORIES}


@router.get("")
def list_news(
    category: str | None = None,
    keyword: str | None = None,
    country: str | None = None,
    breaking_only: bool = False,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> dict:
    clauses = ["1=1"]
    params: list = []
    if category:
        clauses.append("category = ?")
        params.append(category)
    if keyword:
        clauses.append("(LOWER(title) LIKE ? OR LOWER(COALESCE(summary, '')) LIKE ?)")
        like = f"%{keyword.lower()}%"
        params.extend([like, like])
    if country:
        clauses.append("LOWER(COALESCE(country, '')) = ?")
        params.append(country.lower())
    if breaking_only:
        clauses.append("is_breaking = 1")

    where_sql = " AND ".join(clauses)
    offset = (page - 1) * page_size
    with db.connect() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM news_articles WHERE {where_sql}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM news_articles WHERE {where_sql} ORDER BY COALESCE(published_at, retrieved_at) DESC LIMIT ? OFFSET ?",
            [*params, page_size, offset],
        ).fetchall()

    items = []
    for r in rows:
        d = dict(r)
        d["tags"] = parse_json_field(d.pop("tags_json", "[]"), [])
        d["is_breaking"] = bool(d["is_breaking"])
        d["is_featured"] = bool(d["is_featured"])
        items.append(d)

    return {"page": page, "page_size": page_size, "total": total, "items": items}
