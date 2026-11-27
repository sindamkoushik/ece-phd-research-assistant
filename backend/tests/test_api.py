"""Automated unit & integration tests for the ECE PhD Research Assistant FastAPI backend."""
from __future__ import annotations

import os
import tempfile
import unittest

# Configure isolated temporary SQLite database before importing app
_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db.name}"
os.environ["ADMIN_API_KEY"] = "test-admin-secret-key"
os.environ["AI_PROVIDER"] = "none"

from fastapi.testclient import TestClient  # noqa: E402

from app.database import db  # noqa: E402
from app.main import app  # noqa: E402
from app.services.aggregators import AggregationService, parse_arxiv_atom, parse_rss_or_atom  # noqa: E402


SAMPLE_ARXIV_ATOM = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
  <entry>
    <id>http://arxiv.org/abs/2501.00001v1</id>
    <published>2025-01-15T10:00:00Z</published>
    <title>Low-Power GAAFET SRAM Architecture for Edge AI Accelerators</title>
    <summary>This paper investigates leakage bottlenecks and thermal overhead in sub-2nm GAAFET SRAM arrays. However, process variation remains a key limitation.</summary>
    <author><name>A. Sharma</name></author>
    <author><name>R. Kumar</name></author>
    <link title="pdf" href="http://arxiv.org/pdf/2501.00001v1" rel="related" type="application/pdf"/>
    <category term="eess.SY"/>
  </entry>
</feed>"""

SAMPLE_RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
  <title>IEEE Spectrum</title>
  <item>
    <title>6G Terahertz MIMO Antenna Array Milestone</title>
    <link>https://spectrum.ieee.org/example-6g-mimo</link>
    <description>Researchers demonstrate reconfigurable intelligent surface beamforming for 6G.</description>
    <pubDate>Thu, 20 Nov 2026 08:00:00 GMT</pubDate>
  </item>
</channel></rss>"""


class BackendTestSuite(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)
        cls.agg = AggregationService(db)

    def test_01_health_and_sources_status(self) -> None:
        r = self.client.get("/api/v1/sync/status")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["status"], "ok")

        s = self.client.get("/api/v1/sources/status")
        self.assertEqual(s.status_code, 200)
        self.assertGreaterEqual(s.json()["count"], 10)

    def test_02_parsers_and_deduplication(self) -> None:
        papers = parse_arxiv_atom(SAMPLE_ARXIV_ATOM)
        self.assertEqual(len(papers), 1)
        self.assertEqual(papers[0]["publication_type"], "PREPRINT")
        ins1, skip1 = self.agg.upsert_papers(papers)
        self.assertEqual((ins1, skip1), (1, 0))
        # Second upsert must deduplicate cleanly
        ins2, skip2 = self.agg.upsert_papers(papers)
        self.assertEqual((ins2, skip2), (0, 1))

        news = parse_rss_or_atom(SAMPLE_RSS, "IEEE Spectrum RSS", "ieee_updates")
        self.assertEqual(len(news), 1)
        n_ins1, n_skip1 = self.agg.upsert_news(news)
        self.assertEqual((n_ins1, n_skip1), (1, 0))
        n_ins2, n_skip2 = self.agg.upsert_news(news)
        self.assertEqual((n_ins2, n_skip2), (0, 1))

    def test_03_dashboard_news_and_papers(self) -> None:
        d = self.client.get("/api/v1/dashboard?data_mode=DATA_SAVER")
        self.assertEqual(d.status_code, 200)
        self.assertEqual(d.json()["data_mode"], "DATA_SAVER")

        cats = self.client.get("/api/v1/news/categories")
        self.assertEqual(cats.status_code, 200)
        self.assertEqual(len(cats.json()["categories"]), 11)

        papers = self.client.get("/api/v1/research/papers?keyword=GAAFET")
        self.assertEqual(papers.status_code, 200)
        self.assertEqual(papers.json()["total"], 1)
        self.assertIn("@misc{", papers.json()["items"][0]["bibtex"])

    def test_04_ai_assistant_and_gap_finder(self) -> None:
        gap = self.client.post(
            "/api/v1/research/gap-analysis",
            json={
                "research_area": "VLSI Design",
                "topic": "GAAFET SRAM",
                "keywords": ["GAAFET", "Low Power"],
                "time_range_days": 365,
            },
        )
        self.assertEqual(gap.status_code, 200)
        body = gap.json()
        self.assertEqual(body["papers_analyzed_count"], 1)
        self.assertIn("Independent Verification", body["label"])
        self.assertEqual(len(body["supporting_references"]), 1)

        ast = self.client.post(
            "/api/v1/research/assistant",
            json={"question": "Explain GAAFET SRAM leakage challenges"},
        )
        self.assertEqual(ast.status_code, 200)
        self.assertFalse(ast.json()["ai_configured"])
        self.assertEqual(len(ast.json()["references"]), 1)

    def test_05_preferences_bookmarks_alerts_and_digest(self) -> None:
        p = self.client.post(
            "/api/v1/preferences",
            json={
                "user_id": "scholar-1",
                "research_areas": ["VLSI Design", "Wireless Communication"],
                "custom_keywords": ["GAAFET", "6G"],
                "data_mode": "DATA_SAVER",
                "digest_schedule": "MORNING",
            },
        )
        self.assertEqual(p.status_code, 200)
        gp = self.client.get("/api/v1/preferences?user_id=scholar-1")
        self.assertEqual(gp.json()["data_mode"], "DATA_SAVER")
        self.assertIn("GAAFET", gp.json()["custom_keywords"])

        b = self.client.post(
            "/api/v1/bookmarks",
            json={
                "user_id": "scholar-1",
                "item_type": "PAPER",
                "item_id": "paper-test-1",
                "folder_name": "VLSI Thesis",
                "title": "Low-Power GAAFET SRAM",
                "original_url": "http://arxiv.org/abs/2501.00001v1",
            },
        )
        self.assertEqual(b.status_code, 201)
        self.assertEqual(self.client.get("/api/v1/bookmarks?user_id=scholar-1").json()["count"], 1)

        a = self.client.post(
            "/api/v1/alerts",
            json={"user_id": "scholar-1", "alert_name": "6G Watch", "alert_type": "KEYWORD", "query_terms": "6G, MIMO"},
        )
        self.assertEqual(a.status_code, 201)
        aid = a.json()["id"]
        self.assertEqual(self.client.delete(f"/api/v1/alerts/{aid}").status_code, 200)

        # Daily digest should not recycle items on second call
        dig1 = self.client.get("/api/v1/digest/daily?user_id=scholar-1")
        self.assertEqual(dig1.status_code, 200)
        self.assertGreaterEqual(dig1.json()["total_new_items"], 1)
        dig2 = self.client.get("/api/v1/digest/daily?user_id=scholar-1")
        self.assertEqual(dig2.status_code, 200)
        self.assertEqual(dig2.json()["total_new_items"], 0)

    def test_06_universal_search_and_admin_auth(self) -> None:
        sr = self.client.post("/api/v1/search", json={"query": "GAAFET"})
        self.assertEqual(sr.status_code, 200)
        self.assertGreaterEqual(sr.json()["total"], 1)

        # Admin must reject unauthorized access
        unauth = self.client.get("/api/v1/admin/sources")
        self.assertEqual(unauth.status_code, 401)

        auth = self.client.get("/api/v1/admin/sources", headers={"X-Admin-Key": "test-admin-secret-key"})
        self.assertEqual(auth.status_code, 200)
        self.assertGreaterEqual(auth.json()["count"], 10)


if __name__ == "__main__":
    unittest.main()
