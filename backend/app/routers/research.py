"""Research Papers, Trends, AI Research Assistant, Research Gap Finder, and Paper Comparison."""
from __future__ import annotations

from collections import Counter
from fastapi import APIRouter, HTTPException, Query

from app.database import db, parse_json_field
from app.models import AssistantRequest, GapAnalysisRequest, PaperComparisonRequest
from app.services.ai_service import AIResearchService

router = APIRouter(prefix="/api/v1/research", tags=["Research & AI Tools"])
ai_service = AIResearchService(db)


def _format_paper(row) -> dict:
    d = dict(row)
    d["authors"] = parse_json_field(d.pop("authors_json", "[]"), [])
    d["affiliations"] = parse_json_field(d.pop("affiliations_json", "[]"), [])
    d["keywords"] = parse_json_field(d.pop("keywords_json", "[]"), [])
    # Generate BibTeX entry strictly from retrieved metadata
    first_author = (d["authors"][0].split()[-1] if d["authors"] else "unknown").lower()
    year = (d.get("published_at") or "n.d.")[:4]
    entry_type = "article" if d.get("publication_type") == "PEER_REVIEWED" else "misc"
    d["bibtex"] = (
        f"@{entry_type}{{{first_author}{year},\n"
        f"  title = {{{d['title']}}},\n"
        f"  author = {{{' and '.join(d['authors'])}}},\n"
        f"  year = {{{year}}},\n"
        f"  doi = {{{d.get('doi') or ''}}},\n"
        f"  url = {{{d['original_url']}}}\n"
        f"}}"
    )
    return d


@router.get("/papers")
def list_papers(
    subject: str | None = None,
    publication_type: str | None = None,
    keyword: str | None = None,
    author: str | None = None,
    date_from: str | None = None,
    sort_by: str = Query(default="date", pattern="^(date|citations)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> dict:
    clauses = ["1=1"]
    params: list = []
    if subject:
        clauses.append("LOWER(COALESCE(subject_area, '')) = ?")
        params.append(subject.lower())
    if publication_type:
        clauses.append("UPPER(publication_type) = ?")
        params.append(publication_type.upper())
    if keyword:
        clauses.append("(LOWER(title) LIKE ? OR LOWER(COALESCE(abstract, '')) LIKE ? OR LOWER(keywords_json) LIKE ?)")
        like = f"%{keyword.lower()}%"
        params.extend([like, like, like])
    if author:
        clauses.append("LOWER(authors_json) LIKE ?")
        params.append(f"%{author.lower()}%")
    if date_from:
        clauses.append("COALESCE(published_at, retrieved_at) >= ?")
        params.append(date_from)

    order_sql = "COALESCE(citation_count, -1) DESC" if sort_by == "citations" else "COALESCE(published_at, retrieved_at) DESC"
    where_sql = " AND ".join(clauses)
    offset = (page - 1) * page_size
    with db.connect() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM research_papers WHERE {where_sql}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM research_papers WHERE {where_sql} ORDER BY {order_sql} LIMIT ? OFFSET ?",
            [*params, page_size, offset],
        ).fetchall()
    return {"page": page, "page_size": page_size, "total": total, "items": [_format_paper(r) for r in rows]}


@router.get("/papers/{paper_id}")
def get_paper(paper_id: str) -> dict:
    with db.connect() as conn:
        row = conn.execute("SELECT * FROM research_papers WHERE id = ?", (paper_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Research paper not found")
    return _format_paper(row)


@router.get("/trends")
def get_research_trends(days: int = Query(default=90, ge=7, le=365)) -> dict:
    with db.connect() as conn:
        rows = conn.execute("SELECT keywords_json, subject_area, published_at FROM research_papers ORDER BY COALESCE(published_at, retrieved_at) DESC LIMIT 300").fetchall()
    kw_counter: Counter[str] = Counter()
    area_counter: Counter[str] = Counter()
    for r in rows:
        for kw in parse_json_field(r["keywords_json"], []):
            kw_counter[kw] += 1
        if r["subject_area"]:
            area_counter[r["subject_area"]] += 1
    return {
        "data_period_days": days,
        "papers_sampled": len(rows),
        "trending_keywords": [{"keyword": k, "count": c} for k, c in kw_counter.most_common(15)],
        "active_subject_areas": [{"area": a, "count": c} for a, c in area_counter.most_common(10)],
    }


@router.post("/gap-analysis")
async def run_gap_analysis(req: GapAnalysisRequest) -> dict:
    return await ai_service.analyze_research_gaps(
        research_area=req.research_area,
        topic=req.topic,
        keywords=req.keywords,
        objectives=req.objectives,
        time_range_days=req.time_range_days,
    )


@router.post("/assistant")
async def run_assistant(req: AssistantRequest) -> dict:
    return await ai_service.answer_question(
        question=req.question,
        mode=req.mode,
        paper_ids=req.paper_ids,
        context_text=req.context_text,
    )


@router.post("/compare")
async def compare_papers(req: PaperComparisonRequest) -> dict:
    return await ai_service.compare_papers(req.paper_ids)
