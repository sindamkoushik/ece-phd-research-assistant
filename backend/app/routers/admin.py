"""Authenticated Administrator & Data Source Management API."""
from __future__ import annotations

import secrets
from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import HTMLResponse

from app.config import settings
from app.database import db, utc_now_iso
from app.models import DataSourceCreate, DataSourceUpdate
from app.services.aggregators import AggregationService

router = APIRouter(prefix="/api/v1/admin", tags=["Admin & Source Management"])
aggregator = AggregationService(db)


def verify_admin(x_admin_key: str | None = Header(default=None)) -> None:
    if not x_admin_key or not secrets.compare_digest(x_admin_key, settings.admin_api_key):
        raise HTTPException(status_code=401, detail="Unauthorized: valid X-Admin-Key header required")


@router.get("/sources", dependencies=[Depends(verify_admin)])
def admin_list_sources() -> dict:
    with db.connect() as conn:
        rows = [dict(r) for r in conn.execute("SELECT * FROM data_sources ORDER BY priority ASC, id ASC").fetchall()]
    return {"count": len(rows), "sources": rows}


@router.post("/sources", status_code=201, dependencies=[Depends(verify_admin)])
def admin_add_source(req: DataSourceCreate) -> dict:
    now = utc_now_iso()
    with db.connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO data_sources
            (name, category, source_type, endpoint_url, priority, auth_required, api_key_env_var,
             rate_limit_per_hour, update_frequency_minutes, is_enabled, status, terms_of_use_url, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                req.name, req.category, req.source_type, req.endpoint_url, req.priority,
                int(req.auth_required), req.api_key_env_var, req.rate_limit_per_hour,
                req.update_frequency_minutes, int(req.is_enabled),
                "AWAITING_API_KEY" if req.auth_required else "CONFIGURED",
                req.terms_of_use_url, now,
            ),
        )
        source_id = cur.lastrowid
    return {"id": source_id, "status": "created"}


@router.patch("/sources/{source_id}", dependencies=[Depends(verify_admin)])
def admin_update_source(source_id: int, req: DataSourceUpdate) -> dict:
    updates = []
    params = []
    if req.endpoint_url is not None:
        updates.append("endpoint_url = ?")
        params.append(req.endpoint_url)
    if req.is_enabled is not None:
        updates.append("is_enabled = ?")
        params.append(int(req.is_enabled))
        updates.append("status = ?")
        params.append("CONFIGURED" if req.is_enabled else "DISABLED")
    if req.rate_limit_per_hour is not None:
        updates.append("rate_limit_per_hour = ?")
        params.append(req.rate_limit_per_hour)
    if req.update_frequency_minutes is not None:
        updates.append("update_frequency_minutes = ?")
        params.append(req.update_frequency_minutes)
    if req.priority is not None:
        updates.append("priority = ?")
        params.append(req.priority)

    if not updates:
        raise HTTPException(status_code=400, detail="No fields provided to update")
    params.append(source_id)
    with db.connect() as conn:
        cur = conn.execute(f"UPDATE data_sources SET {', '.join(updates)} WHERE id = ?", params)
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Source not found")
    return {"id": source_id, "status": "updated"}


@router.post("/sources/{source_id}/sync", dependencies=[Depends(verify_admin)])
async def admin_trigger_sync(source_id: int) -> dict:
    return await aggregator.sync_source(source_id)


@router.get("/sync-logs", dependencies=[Depends(verify_admin)])
def admin_sync_logs(limit: int = 50) -> dict:
    with db.connect() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT l.*, s.name AS source_name
                FROM source_sync_logs l
                JOIN data_sources s ON s.id = l.source_id
                ORDER BY l.started_at DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
        ]
    return {"count": len(rows), "logs": rows}


@router.get("/panel", response_class=HTMLResponse, dependencies=[Depends(verify_admin)])
def admin_panel_html() -> str:
    return """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>ECE PhD Research Assistant - Admin Panel</title>
<style>body{font-family:system-ui,sans-serif;background:#0b1d3a;color:#f8fafc;padding:2rem}
.card{background:#13294b;border-radius:10px;padding:1.25rem;margin-bottom:1rem;border:1px solid #1e3a5f}
a{color:#38bdf8}</style></head>
<body>
<h1>ECE PhD Research Assistant — Source & Operations Admin Panel</h1>
<div class="card">
  <p>Authenticated administrator access verified. Use <a href="/docs">OpenAPI / Swagger UI</a> with your <code>X-Admin-Key</code> header to add/disable RSS &amp; API sources, adjust rate limits, trigger live syncs, and inspect sync logs without rebuilding the Android APK.</p>
</div>
</body></html>"""
