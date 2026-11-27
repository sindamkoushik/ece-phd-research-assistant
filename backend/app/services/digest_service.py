"""Daily ECE Research Digest generator with anti-repetition tracking."""
from __future__ import annotations

import json
from datetime import date
from typing import Any

from app.database import Database, new_id, parse_json_field, utc_now_iso


class DigestService:
    def __init__(self, database: Database) -> None:
        self.db = database

    def generate_daily_digest(self, user_id: str = "default-scholar", digest_type: str = "MORNING") -> dict[str, Any]:
        self.db.ensure_user(user_id)
        today_str = date.today().isoformat()

        with self.db.connect() as conn:
            # Collect previously delivered item hashes from last 7 digests to prevent recycling old items
            prev_rows = conn.execute(
                "SELECT item_hashes_json FROM daily_digests WHERE user_id = ? ORDER BY digest_date DESC LIMIT 7",
                (user_id,),
            ).fetchall()
            seen_hashes: set[str] = set()
            for r in prev_rows:
                seen_hashes.update(parse_json_field(r["item_hashes_json"], []))

            # Fetch user's keywords for relevance prioritization
            kw_rows = conn.execute("SELECT keyword FROM research_keywords WHERE user_id = ?", (user_id,)).fetchall()
            keywords = [r["keyword"].lower() for r in kw_rows]

            def pick_unseen(rows: list[Any], limit: int, hash_field: str = "content_hash") -> list[dict[str, Any]]:
                out = []
                for row in rows:
                    item = dict(row)
                    h = item.get(hash_field) or item.get("id")
                    if h in seen_hashes:
                        continue
                    out.append(item)
                    if len(out) >= limit:
                        break
                return out

            news_all = conn.execute("SELECT * FROM news_articles ORDER BY COALESCE(published_at, retrieved_at) DESC LIMIT 60").fetchall()
            papers_all = conn.execute("SELECT * FROM research_papers ORDER BY COALESCE(published_at, retrieved_at) DESC LIMIT 60").fetchall()
            confs_all = conn.execute("SELECT * FROM conferences ORDER BY full_paper_deadline ASC LIMIT 15").fetchall()
            fells_all = conn.execute("SELECT * FROM fellowships ORDER BY closing_date ASC LIMIT 15").fetchall()
            funds_all = conn.execute("SELECT * FROM funding_opportunities ORDER BY closing_date ASC LIMIT 15").fetchall()
            patents_all = conn.execute("SELECT * FROM patents ORDER BY COALESCE(publication_date, retrieved_at) DESC LIMIT 15").fetchall()

            top_ece_news = pick_unseen([r for r in news_all if r["category"] not in ("ieee_updates", "semiconductor_industry", "government_notifications")], 5)
            top_papers = pick_unseen(papers_all, 5)
            semiconductor_news = pick_unseen([r for r in news_all if r["category"] == "semiconductor_industry"], 3)
            ieee_updates = pick_unseen([r for r in news_all if r["category"] == "ieee_updates"], 3)
            ai_tech = pick_unseen([r for r in news_all if r["category"] == "ai_in_ece"], 3)
            upcoming_confs = [dict(r) for r in confs_all[:5]]
            new_fellowships = [dict(r) for r in fells_all[:5]]
            funding_ops = [dict(r) for r in funds_all[:5]]
            patent_highlights = [dict(r) for r in patents_all[:3]]

            new_hashes = [
                *(i["content_hash"] for i in top_ece_news if i.get("content_hash")),
                *(i["content_hash"] for i in top_papers if i.get("content_hash")),
                *(i["content_hash"] for i in semiconductor_news if i.get("content_hash")),
                *(i["content_hash"] for i in ieee_updates if i.get("content_hash")),
            ]

            total_new = len(top_ece_news) + len(top_papers) + len(semiconductor_news) + len(ieee_updates) + len(upcoming_confs) + len(new_fellowships)
            payload = {
                "digest_date": today_str,
                "digest_type": digest_type,
                "generated_at": utc_now_iso(),
                "personalized_keywords": keywords,
                "total_new_items": total_new,
                "status_message": (
                    f"{total_new} genuinely new update(s) compiled for {today_str}."
                    if total_new > 0
                    else "No new unseen updates since your last digest. Old items are intentionally not recycled."
                ),
                "sections": {
                    "top_ece_developments": top_ece_news,
                    "top_recent_papers": top_papers,
                    "semiconductor_developments": semiconductor_news,
                    "ieee_announcements": ieee_updates,
                    "upcoming_conference_deadlines": upcoming_confs,
                    "newly_announced_fellowships": new_fellowships,
                    "research_funding_opportunities": funding_ops,
                    "ai_and_technology_developments": ai_tech,
                    "patent_and_innovation_highlights": patent_highlights,
                },
            }

            conn.execute(
                """
                INSERT INTO daily_digests (id, user_id, digest_date, digest_type, payload_json, item_hashes_json, generated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id, digest_date, digest_type)
                DO UPDATE SET payload_json = excluded.payload_json,
                              item_hashes_json = excluded.item_hashes_json,
                              generated_at = excluded.generated_at
                """,
                (new_id(), user_id, today_str, digest_type, json.dumps(payload), json.dumps(new_hashes), utc_now_iso()),
            )
        return payload
