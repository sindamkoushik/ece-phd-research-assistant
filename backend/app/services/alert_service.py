"""Personalized Research Alert engine and Firebase Cloud Messaging (FCM) dispatcher."""
from __future__ import annotations

import hashlib
import logging
from pathlib import Path
from typing import Any

from app.config import settings
from app.database import Database, new_id, utc_now_iso

logger = logging.getLogger(__name__)


class AlertNotificationService:
    def __init__(self, database: Database) -> None:
        self.db = database
        self._fcm_ready = False
        self._init_fcm()

    def _init_fcm(self) -> None:
        cred_path = settings.firebase_credentials_path
        if not cred_path or not Path(cred_path).exists():
            return
        try:
            import firebase_admin
            from firebase_admin import credentials

            if not firebase_admin._apps:
                cred = credentials.Certificate(cred_path)
                firebase_admin.initialize_app(cred)
            self._fcm_ready = True
        except Exception as exc:
            logger.warning("FCM initialization skipped: %s", exc)

    def send_fcm_push(self, fcm_token: str | None, title: str, body: str, category: str, item_url: str | None = None) -> bool:
        if not self._fcm_ready or not fcm_token:
            return False
        try:
            from firebase_admin import messaging

            msg = messaging.Message(
                notification=messaging.Notification(title=title, body=body[:240]),
                data={"category": category, "url": item_url or ""},
                token=fcm_token,
            )
            messaging.send(msg)
            return True
        except Exception as exc:
            logger.error("FCM delivery failed: %s", exc)
            return False

    def evaluate_user_alerts(self, user_id: str) -> list[dict[str, Any]]:
        """Matches enabled saved_searches against recent papers & news without duplicate notifications."""
        created: list[dict[str, Any]] = []
        now = utc_now_iso()
        with self.db.connect() as conn:
            user = conn.execute("SELECT fcm_token FROM users WHERE id = ?", (user_id,)).fetchone()
            fcm_token = user["fcm_token"] if user else None
            alerts = conn.execute(
                "SELECT * FROM saved_searches WHERE user_id = ? AND is_enabled = 1",
                (user_id,),
            ).fetchall()
            recent_papers = conn.execute("SELECT id, title, abstract, original_url FROM research_papers ORDER BY retrieved_at DESC LIMIT 50").fetchall()
            recent_news = conn.execute("SELECT id, title, summary, original_url, category FROM news_articles ORDER BY retrieved_at DESC LIMIT 50").fetchall()

            for alert in alerts:
                terms = [t.strip().lower() for t in alert["query_terms"].split(",") if t.strip()]
                if not terms:
                    continue
                for item in [*recent_papers, *recent_news]:
                    haystack = f"{item['title']} {item.get('abstract', item.get('summary', ''))}".lower()
                    if any(term in haystack for term in terms):
                        dedup_key = hashlib.sha256(f"{user_id}|{alert['id']}|{item['original_url']}".encode()).hexdigest()
                        exists = conn.execute("SELECT id FROM notifications WHERE dedup_key = ?", (dedup_key,)).fetchone()
                        if exists:
                            continue
                        notif_id = new_id()
                        delivered = False
                        if alert["notify_push"]:
                            delivered = self.send_fcm_push(fcm_token, f"Alert: {alert['alert_name']}", item["title"], alert["alert_type"], item["original_url"])
                        conn.execute(
                            """
                            INSERT INTO notifications (id, user_id, category, title, body, item_url, dedup_key, is_read, delivered_via_fcm, created_at)
                            VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                            """,
                            (notif_id, user_id, alert["alert_type"], f"Alert: {alert['alert_name']}", item["title"], item["original_url"], dedup_key, int(delivered), now),
                        )
                        created.append({"id": notif_id, "title": f"Alert: {alert['alert_name']}", "body": item["title"], "url": item["original_url"]})
                conn.execute("UPDATE saved_searches SET last_triggered_at = ? WHERE id = ?", (now, alert["id"]))
        return created
