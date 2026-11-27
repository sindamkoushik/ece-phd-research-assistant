"""Conferences, PhD Fellowships, Research Funding, Patents, and Researchers endpoints."""
from __future__ import annotations

from datetime import date
from fastapi import APIRouter, Query

from app.database import db, parse_json_field

router = APIRouter(prefix="/api/v1", tags=["Conferences, Opportunities, Patents & Researchers"])


def _deadline_status(deadline_str: str | None) -> tuple[str, int | None]:
    if not deadline_str:
        return "UNKNOWN", None
    try:
        d = date.fromisoformat(deadline_str[:10])
        delta = (d - date.today()).days
        if delta < 0:
            return "EXPIRED", delta
        if delta <= 14:
            return "CLOSING_SOON", delta
        return "OPEN", delta
    except Exception:
        return "UNKNOWN", None


@router.get("/conferences")
def list_conferences(
    category: str | None = None,
    region: str | None = None,
    include_expired: bool = True,
    keyword: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> dict:
    clauses = ["1=1"]
    params: list = []
    if category:
        clauses.append("LOWER(category) = ?")
        params.append(category.lower())
    if region:
        clauses.append("LOWER(COALESCE(region, '')) = ?")
        params.append(region.lower())
    if keyword:
        clauses.append("(LOWER(name) LIKE ? OR LOWER(COALESCE(technical_scope, '')) LIKE ?)")
        like = f"%{keyword.lower()}%"
        params.extend([like, like])

    with db.connect() as conn:
        rows = conn.execute(
            f"SELECT * FROM conferences WHERE {' AND '.join(clauses)} ORDER BY COALESCE(full_paper_deadline, start_date) ASC",
            params,
        ).fetchall()

    items = []
    for r in rows:
        d = dict(r)
        status, days_left = _deadline_status(d.get("full_paper_deadline"))
        if not include_expired and status == "EXPIRED":
            continue
        d["deadline_status"] = status
        d["days_remaining"] = days_left
        items.append(d)

    start = (page - 1) * page_size
    return {"page": page, "page_size": page_size, "total": len(items), "items": items[start : start + page_size]}


@router.get("/fellowships")
def list_fellowships(
    country: str | None = None,
    organization: str | None = None,
    opportunity_type: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> dict:
    clauses = ["1=1"]
    params: list = []
    if country:
        clauses.append("LOWER(country) = ?")
        params.append(country.lower())
    if organization:
        clauses.append("LOWER(organization) LIKE ?")
        params.append(f"%{organization.lower()}%")
    if opportunity_type:
        clauses.append("LOWER(opportunity_type) LIKE ?")
        params.append(f"%{opportunity_type.lower()}%")

    offset = (page - 1) * page_size
    with db.connect() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM fellowships WHERE {' AND '.join(clauses)}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM fellowships WHERE {' AND '.join(clauses)} ORDER BY COALESCE(closing_date, '9999-12-31') ASC LIMIT ? OFFSET ?",
            [*params, page_size, offset],
        ).fetchall()

    items = []
    for r in rows:
        d = dict(r)
        status, days_left = _deadline_status(d.get("closing_date"))
        d["deadline_status"] = status
        d["days_remaining"] = days_left
        items.append(d)
    return {"page": page, "page_size": page_size, "total": total, "items": items}


@router.get("/funding")
def list_funding(
    country: str | None = None,
    agency: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> dict:
    clauses = ["1=1"]
    params: list = []
    if country:
        clauses.append("LOWER(country) = ?")
        params.append(country.lower())
    if agency:
        clauses.append("LOWER(agency) LIKE ?")
        params.append(f"%{agency.lower()}%")

    offset = (page - 1) * page_size
    with db.connect() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM funding_opportunities WHERE {' AND '.join(clauses)}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM funding_opportunities WHERE {' AND '.join(clauses)} ORDER BY COALESCE(closing_date, '9999-12-31') ASC LIMIT ? OFFSET ?",
            [*params, page_size, offset],
        ).fetchall()
    items = []
    for r in rows:
        d = dict(r)
        status, days_left = _deadline_status(d.get("closing_date"))
        d["deadline_status"] = status
        d["days_remaining"] = days_left
        items.append(d)
    return {"page": page, "page_size": page_size, "total": total, "items": items}


@router.get("/opportunities")
def list_all_opportunities(country: str | None = None) -> dict:
    return {
        "fellowships": list_fellowships(country=country, page=1, page_size=20)["items"],
        "funding": list_funding(country=country, page=1, page_size=20)["items"],
    }


@router.get("/patents")
def list_patents(
    keyword: str | None = None,
    status: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> dict:
    clauses = ["1=1"]
    params: list = []
    if keyword:
        clauses.append("(LOWER(title) LIKE ? OR LOWER(COALESCE(abstract, '')) LIKE ? OR LOWER(COALESCE(classification, '')) LIKE ?)")
        like = f"%{keyword.lower()}%"
        params.extend([like, like, like])
    if status:
        clauses.append("UPPER(patent_status) = ?")
        params.append(status.upper())

    offset = (page - 1) * page_size
    with db.connect() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM patents WHERE {' AND '.join(clauses)}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM patents WHERE {' AND '.join(clauses)} ORDER BY COALESCE(publication_date, retrieved_at) DESC LIMIT ? OFFSET ?",
            [*params, page_size, offset],
        ).fetchall()
    items = []
    for r in rows:
        d = dict(r)
        d["inventors"] = parse_json_field(d.pop("inventors_json", "[]"), [])
        items.append(d)
    return {"page": page, "page_size": page_size, "total": total, "items": items}


@router.get("/researchers")
def search_researchers(
    query: str | None = None,
    orcid: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> dict:
    clauses = ["1=1"]
    params: list = []
    if query:
        clauses.append("(LOWER(name) LIKE ? OR LOWER(COALESCE(affiliation, '')) LIKE ? OR LOWER(COALESCE(specialization, '')) LIKE ?)")
        like = f"%{query.lower()}%"
        params.extend([like, like, like])
    if orcid:
        clauses.append("orcid = ?")
        params.append(orcid)

    offset = (page - 1) * page_size
    with db.connect() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM researchers WHERE {' AND '.join(clauses)}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM researchers WHERE {' AND '.join(clauses)} ORDER BY COALESCE(citation_count, 0) DESC LIMIT ? OFFSET ?",
            [*params, page_size, offset],
        ).fetchall()
    return {"page": page, "page_size": page_size, "total": total, "items": [dict(r) for r in rows]}
