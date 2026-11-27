"""Universal Search, Daily Digest, Bookmarks, Research Notes, Preferences, and Alerts endpoints."""
from __future__ import annotations

import json
from fastapi import APIRouter, HTTPException, Query

from app.database import db, new_id, parse_json_field, utc_now_iso
from app.models import AlertCreate, BookmarkCreate, NoteCreate, PreferencesUpdate, SearchRequest
from app.services.digest_service import DigestService

router = APIRouter(prefix="/api/v1", tags=["Digest, Search, Library & Preferences"])
digest_service = DigestService(db)


@router.get("/digest/daily")
def get_daily_digest(
    user_id: str = Query(default="default-scholar"),
    digest_type: str = Query(default="MORNING", pattern="^(MORNING|EVENING|WEEKLY|MANUAL)$"),
) -> dict:
    return digest_service.generate_daily_digest(user_id=user_id, digest_type=digest_type)


@router.post("/search")
def universal_search(req: SearchRequest) -> dict:
    like = f"%{req.query.lower()}%"
    results: list[dict] = []
    with db.connect() as conn:
        if not req.categories or "news" in req.categories:
            for r in conn.execute(
                "SELECT id, title, summary AS snippet, category, source_name AS source, published_at AS date, original_url FROM news_articles WHERE LOWER(title) LIKE ? OR LOWER(COALESCE(summary, '')) LIKE ? LIMIT 25",
                (like, like),
            ).fetchall():
                results.append({"type": "NEWS", **dict(r)})
        if not req.categories or "papers" in req.categories:
            for r in conn.execute(
                "SELECT id, title, abstract AS snippet, subject_area AS category, publisher AS source, published_at AS date, original_url, publication_type, doi FROM research_papers WHERE LOWER(title) LIKE ? OR LOWER(COALESCE(abstract, '')) LIKE ? OR LOWER(authors_json) LIKE ? LIMIT 25",
                (like, like, like),
            ).fetchall():
                results.append({"type": "PAPER", **dict(r)})
        if not req.categories or "conferences" in req.categories:
            for r in conn.execute(
                "SELECT id, name AS title, technical_scope AS snippet, category, organizer AS source, full_paper_deadline AS date, official_url AS original_url FROM conferences WHERE LOWER(name) LIKE ? OR LOWER(COALESCE(technical_scope, '')) LIKE ? LIMIT 25",
                (like, like),
            ).fetchall():
                results.append({"type": "CONFERENCE", **dict(r)})
        if not req.categories or "fellowships" in req.categories:
            for r in conn.execute(
                "SELECT id, title, eligibility AS snippet, opportunity_type AS category, organization AS source, closing_date AS date, notification_url AS original_url FROM fellowships WHERE LOWER(title) LIKE ? OR LOWER(organization) LIKE ? LIMIT 25",
                (like, like),
            ).fetchall():
                results.append({"type": "FELLOWSHIP", **dict(r)})
        if not req.categories or "patents" in req.categories:
            for r in conn.execute(
                "SELECT id, title, abstract AS snippet, classification AS category, applicant AS source, publication_date AS date, original_url FROM patents WHERE LOWER(title) LIKE ? OR LOWER(COALESCE(abstract, '')) LIKE ? LIMIT 25",
                (like, like),
            ).fetchall():
                results.append({"type": "PATENT", **dict(r)})

    if req.sort_by == "date":
        results.sort(key=lambda x: x.get("date") or "", reverse=True)

    start = (req.page - 1) * req.page_size
    page_items = results[start : start + req.page_size]
    return {
        "query": req.query,
        "total": len(results),
        "page": req.page,
        "page_size": req.page_size,
        "message": None if results else f"No matching results found for '{req.query}'. Try broader keywords or sync sources.",
        "items": page_items,
    }


@router.post("/bookmarks", status_code=201)
def create_bookmark(req: BookmarkCreate) -> dict:
    db.ensure_user(req.user_id)
    bid = new_id()
    now = utc_now_iso()
    with db.connect() as conn:
        conn.execute(
            """
            INSERT INTO bookmarks (id, user_id, item_type, item_id, folder_name, title, original_url, metadata_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id, item_type, item_id)
            DO UPDATE SET folder_name = excluded.folder_name, title = excluded.title, metadata_json = excluded.metadata_json
            """,
            (bid, req.user_id, req.item_type, req.item_id, req.folder_name, req.title, req.original_url, json.dumps(req.metadata), now),
        )
    return {"id": bid, "status": "saved", "folder_name": req.folder_name}


@router.get("/bookmarks")
def list_bookmarks(user_id: str = Query(default="default-scholar"), folder_name: str | None = None) -> dict:
    clauses = ["user_id = ?"]
    params: list = [user_id]
    if folder_name:
        clauses.append("folder_name = ?")
        params.append(folder_name)
    with db.connect() as conn:
        rows = conn.execute(
            f"SELECT * FROM bookmarks WHERE {' AND '.join(clauses)} ORDER BY created_at DESC",
            params,
        ).fetchall()
    items = []
    for r in rows:
        d = dict(r)
        d["metadata"] = parse_json_field(d.pop("metadata_json", "{}"), {})
        items.append(d)
    return {"count": len(items), "items": items}


@router.post("/notes", status_code=201)
def create_note(req: NoteCreate) -> dict:
    db.ensure_user(req.user_id)
    nid = new_id()
    now = utc_now_iso()
    with db.connect() as conn:
        conn.execute(
            """
            INSERT INTO research_notes (id, user_id, item_type, item_id, title, content, folder_name, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (nid, req.user_id, req.item_type, req.item_id, req.title, req.content, req.folder_name, now, now),
        )
    return {"id": nid, "status": "created"}


@router.get("/notes")
def list_notes(user_id: str = Query(default="default-scholar")) -> dict:
    with db.connect() as conn:
        rows = conn.execute("SELECT * FROM research_notes WHERE user_id = ? ORDER BY updated_at DESC", (user_id,)).fetchall()
    return {"count": len(rows), "items": [dict(r) for r in rows]}


@router.post("/preferences")
def save_preferences(req: PreferencesUpdate) -> dict:
    db.ensure_user(req.user_id)
    now = utc_now_iso()
    with db.connect() as conn:
        if req.fcm_token:
            conn.execute("UPDATE users SET fcm_token = ?, updated_at = ? WHERE id = ?", (req.fcm_token, now, req.user_id))
        conn.execute(
            """
            INSERT INTO user_profiles (id, user_id, research_discipline, research_specialization, institution, country_preference, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                research_discipline = excluded.research_discipline,
                research_specialization = excluded.research_specialization,
                institution = excluded.institution,
                country_preference = excluded.country_preference,
                updated_at = excluded.updated_at
            """,
            (new_id(), req.user_id, req.research_discipline, req.research_specialization, req.institution, req.country_preference, now),
        )
        conn.execute("DELETE FROM research_interests WHERE user_id = ?", (req.user_id,))
        for area in req.research_areas:
            conn.execute(
                "INSERT OR IGNORE INTO research_interests (user_id, area_name, is_custom, created_at) VALUES (?, ?, 0, ?)",
                (req.user_id, area.strip(), now),
            )
        conn.execute("DELETE FROM research_keywords WHERE user_id = ?", (req.user_id,))
        for kw in req.custom_keywords:
            if kw.strip():
                conn.execute(
                    "INSERT OR IGNORE INTO research_keywords (user_id, keyword, created_at) VALUES (?, ?, ?)",
                    (req.user_id, kw.strip(), now),
                )
        conn.execute(
            """
            INSERT INTO user_preferences
            (id, user_id, data_mode, sync_frequency_minutes, digest_schedule, digest_time_local, theme_mode, notification_channels_json, preferred_sources_json, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                data_mode = excluded.data_mode,
                sync_frequency_minutes = excluded.sync_frequency_minutes,
                digest_schedule = excluded.digest_schedule,
                digest_time_local = excluded.digest_time_local,
                theme_mode = excluded.theme_mode,
                notification_channels_json = excluded.notification_channels_json,
                preferred_sources_json = excluded.preferred_sources_json,
                updated_at = excluded.updated_at
            """,
            (
                new_id(), req.user_id, req.data_mode, req.sync_frequency_minutes,
                req.digest_schedule, req.digest_time_local, req.theme_mode,
                json.dumps(req.notification_channels), json.dumps(req.preferred_sources), now,
            ),
        )
    return {"status": "updated", "user_id": req.user_id}


@router.get("/preferences")
def get_preferences(user_id: str = Query(default="default-scholar")) -> dict:
    with db.connect() as conn:
        prof = conn.execute("SELECT * FROM user_profiles WHERE user_id = ?", (user_id,)).fetchone()
        pref = conn.execute("SELECT * FROM user_preferences WHERE user_id = ?", (user_id,)).fetchone()
        areas = [r["area_name"] for r in conn.execute("SELECT area_name FROM research_interests WHERE user_id = ?", (user_id,)).fetchall()]
        kws = [r["keyword"] for r in conn.execute("SELECT keyword FROM research_keywords WHERE user_id = ?", (user_id,)).fetchall()]
    pref_dict = dict(pref) if pref else {}
    return {
        "user_id": user_id,
        "profile": dict(prof) if prof else {"research_discipline": "Electronics and Communication Engineering", "country_preference": "India"},
        "research_areas": areas,
        "custom_keywords": kws,
        "data_mode": pref_dict.get("data_mode", "STANDARD"),
        "sync_frequency_minutes": pref_dict.get("sync_frequency_minutes", 60),
        "digest_schedule": pref_dict.get("digest_schedule", "MORNING"),
        "digest_time_local": pref_dict.get("digest_time_local", "08:00"),
        "theme_mode": pref_dict.get("theme_mode", "SYSTEM"),
        "notification_channels": parse_json_field(pref_dict.get("notification_channels_json"), {}),
        "preferred_sources": parse_json_field(pref_dict.get("preferred_sources_json"), []),
    }


@router.post("/alerts", status_code=201)
def create_alert(req: AlertCreate) -> dict:
    db.ensure_user(req.user_id)
    aid = new_id()
    with db.connect() as conn:
        conn.execute(
            """
            INSERT INTO saved_searches (id, user_id, alert_name, alert_type, query_terms, is_enabled, notify_push, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (aid, req.user_id, req.alert_name, req.alert_type, req.query_terms, int(req.is_enabled), int(req.notify_push), utc_now_iso()),
        )
    return {"id": aid, "status": "created"}


@router.get("/alerts")
def list_alerts(user_id: str = Query(default="default-scholar")) -> dict:
    with db.connect() as conn:
        rows = conn.execute("SELECT * FROM saved_searches WHERE user_id = ? ORDER BY created_at DESC", (user_id,)).fetchall()
    items = []
    for r in rows:
        d = dict(r)
        d["is_enabled"] = bool(d["is_enabled"])
        d["notify_push"] = bool(d["notify_push"])
        items.append(d)
    return {"count": len(items), "items": items}


@router.delete("/alerts/{alert_id}")
def delete_alert(alert_id: str) -> dict:
    with db.connect() as conn:
        cur = conn.execute("DELETE FROM saved_searches WHERE id = ?", (alert_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Alert not found")
    return {"status": "deleted", "id": alert_id}
