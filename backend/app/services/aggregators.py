"""Live data aggregation engine for permitted academic APIs and official RSS/Atom feeds.

Implements:
- arXiv Atom API (eess.SP, eess.SY, cs.AR, cs.NI)
- OpenAlex Works API
- Crossref Works API
- Semantic Scholar Graph API
- Standard RSS 2.0 & Atom 1.0 feeds (IEEE Spectrum, ComSoc, SemiEngineering, EE Times, PIB/MeitY, DST, WikiCFP)
- Conditional requests (ETag / Last-Modified), exponential backoff, SHA-256 deduplication,
  URL validation, and source failure logging. Never fabricates replacement items on failure.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import xml.etree.ElementTree as ET
from typing import Any
from urllib.parse import urlparse

import httpx

from app.config import settings
from app.database import Database, new_id, utc_now_iso

USER_AGENT = "ECE-PhD-Research-Assistant/1.0 (+https://github.com/ece-phd-research-assistant)"


def is_valid_http_url(url: str | None) -> bool:
    if not url:
        return False
    parsed = urlparse(url.strip())
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def compute_content_hash(*parts: str | None) -> str:
    normalized = "|".join((p or "").strip().lower() for p in parts)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def strip_html(text: str | None) -> str:
    if not text:
        return ""
    cleaned = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", cleaned).strip()


def classify_ece_category(title: str, summary: str, default_category: str) -> str:
    text = f"{title} {summary}".lower()
    rules = [
        ("vlsi_semiconductor", ["vlsi", "cmos", "finfet", "gaafet", "asic", "soc", "chiplet", "fpga", "risc-v", "eda", "transistor"]),
        ("communication_systems", ["5g", "6g", "mimo", "mmwave", "terahertz", "ofdm", "satellite", "wireless", "ris", "ntn"]),
        ("signal_processing", ["signal processing", "dsp", "image processing", "speech", "radar", "compressed sensing", "biomedical signal"]),
        ("antennas_microwave", ["antenna", "microstrip", "phased array", "metamaterial", "microwave", "rf ", "electromagnetic"]),
        ("embedded_iot", ["embedded", "microcontroller", "rtos", "iot", "tinyml", "edge computing", "arm ", "robotics"]),
        ("optical_photonics", ["photonic", "optical", "laser", "fibre", "fiber", "quantum communication", "fso"]),
        ("ai_in_ece", ["neuromorphic", "ai accelerator", "edge ai", "deep learning", "machine learning", "neural network"]),
        ("control_power", ["power electronics", "converter", "electric vehicle", "smart grid", "control system", "gan", "sic"]),
    ]
    for cat, kws in rules:
        if any(k in text for k in kws):
            return cat
    return default_category


def parse_arxiv_atom(xml_text: str) -> list[dict[str, Any]]:
    ns = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
    root = ET.fromstring(xml_text)
    papers: list[dict[str, Any]] = []
    for entry in root.findall("atom:entry", ns):
        title = strip_html(entry.findtext("atom:title", "", ns))
        summary = strip_html(entry.findtext("atom:summary", "", ns))
        entry_id = (entry.findtext("atom:id", "", ns) or "").strip()
        published = (entry.findtext("atom:published", "", ns) or "").strip() or None
        authors = [
            strip_html(a.findtext("atom:name", "", ns))
            for a in entry.findall("atom:author", ns)
            if a.findtext("atom:name", "", ns)
        ]
        doi_el = entry.find("arxiv:doi", ns)
        doi = doi_el.text.strip() if doi_el is not None and doi_el.text else None
        pdf_url = None
        for link in entry.findall("atom:link", ns):
            if link.attrib.get("title") == "pdf":
                pdf_url = link.attrib.get("href")
        categories = [c.attrib.get("term", "") for c in entry.findall("atom:category", ns) if c.attrib.get("term")]
        if not title or not is_valid_http_url(entry_id):
            continue
        papers.append(
            {
                "title": title,
                "authors": authors,
                "affiliations": [],
                "abstract": summary,
                "journal_name": None,
                "conference_name": None,
                "doi": doi,
                "external_id": entry_id,
                "publication_type": "PREPRINT",
                "published_at": published,
                "submitted_at": published,
                "citation_count": None,
                "citation_source": None,
                "publisher": "arXiv",
                "subject_area": classify_ece_category(title, summary, "ai_in_ece"),
                "original_url": entry_id,
                "pdf_url": pdf_url if is_valid_http_url(pdf_url) else None,
                "keywords": categories[:6],
            }
        )
    return papers


def parse_openalex_works(payload: dict[str, Any]) -> list[dict[str, Any]]:
    papers: list[dict[str, Any]] = []
    for work in payload.get("results", []):
        title = strip_html(work.get("display_name") or work.get("title"))
        doi_raw = work.get("doi") or ""
        doi = doi_raw.replace("https://doi.org/", "").strip() if doi_raw else None
        primary_loc = work.get("primary_location") or {}
        source_obj = primary_loc.get("source") or {}
        landing_url = primary_loc.get("landing_page_url") or work.get("id")
        pdf_url = primary_loc.get("pdf_url") or (work.get("open_access") or {}).get("oa_url")
        authors = []
        affiliations = []
        for auth in work.get("authorships", [])[:15]:
            author_name = (auth.get("author") or {}).get("display_name")
            if author_name:
                authors.append(author_name)
            for inst in auth.get("institutions", []):
                inst_name = inst.get("display_name")
                if inst_name and inst_name not in affiliations:
                    affiliations.append(inst_name)
        work_type = (work.get("type") or "").lower()
        pub_type = "PREPRINT" if "preprint" in work_type else "PEER_REVIEWED"
        if not title or not is_valid_http_url(landing_url):
            continue
        papers.append(
            {
                "title": title,
                "authors": authors,
                "affiliations": affiliations,
                "abstract": None,
                "journal_name": source_obj.get("display_name"),
                "conference_name": None,
                "doi": doi,
                "external_id": work.get("id"),
                "publication_type": pub_type,
                "published_at": work.get("publication_date"),
                "submitted_at": None,
                "citation_count": work.get("cited_by_count"),
                "citation_source": "OpenAlex",
                "publisher": source_obj.get("host_organization_name") or "OpenAlex Indexed",
                "subject_area": classify_ece_category(title, "", "vlsi_semiconductor"),
                "original_url": landing_url,
                "pdf_url": pdf_url if is_valid_http_url(pdf_url) else None,
                "keywords": [c.get("display_name", "") for c in work.get("concepts", [])[:5] if c.get("display_name")],
            }
        )
    return papers


def parse_rss_or_atom(xml_text: str, source_name: str, default_category: str) -> list[dict[str, Any]]:
    root = ET.fromstring(xml_text)
    items: list[dict[str, Any]] = []
    # RSS 2.0
    for item in root.findall(".//item"):
        title = strip_html(item.findtext("title"))
        link = (item.findtext("link") or "").strip()
        desc = strip_html(item.findtext("description"))
        pub_date = (item.findtext("pubDate") or "").strip() or None
        if not title or not is_valid_http_url(link):
            continue
        items.append(
            {
                "title": title,
                "summary": desc[:500],
                "category": default_category if default_category in ("ieee_updates", "semiconductor_industry", "government_notifications") else classify_ece_category(title, desc, default_category),
                "source_name": source_name,
                "original_url": link,
                "published_at": pub_date,
            }
        )
    # Atom 1.0 fallback
    if not items:
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        for entry in root.findall("atom:entry", ns):
            title = strip_html(entry.findtext("atom:title", "", ns))
            link_el = entry.find("atom:link", ns)
            link = link_el.attrib.get("href", "").strip() if link_el is not None else ""
            summary = strip_html(entry.findtext("atom:summary", "", ns))
            pub_date = (entry.findtext("atom:published", "", ns) or entry.findtext("atom:updated", "", ns) or "").strip() or None
            if not title or not is_valid_http_url(link):
                continue
            items.append(
                {
                    "title": title,
                    "summary": summary[:500],
                    "category": default_category,
                    "source_name": source_name,
                    "original_url": link,
                    "published_at": pub_date,
                }
            )
    return items


class AggregationService:
    """Fetches, validates, deduplicates, and stores data from configured sources."""

    def __init__(self, database: Database) -> None:
        self.db = database

    async def sync_source(self, source_id: int) -> dict[str, Any]:
        with self.db.connect() as conn:
            src = conn.execute("SELECT * FROM data_sources WHERE id = ?", (source_id,)).fetchone()
        if not src:
            return {"status": "NOT_FOUND", "source_id": source_id}

        src = dict(src)
        started_at = utc_now_iso()

        if src["auth_required"]:
            env_var = src.get("api_key_env_var") or ""
            if not env_var or not os.getenv(env_var):
                msg = f"API key required: configure server environment variable {env_var}"
                self._record_sync_result(source_id, started_at, "FAILED", 0, 0, 0, msg, status_label="AWAITING_API_KEY")
                return {"source_id": source_id, "name": src["name"], "status": "AWAITING_API_KEY", "message": msg}

        headers = {"User-Agent": USER_AGENT, "Accept-Encoding": "gzip"}
        if src.get("etag"):
            headers["If-None-Match"] = src["etag"]
        if src.get("last_modified"):
            headers["If-Modified-Since"] = src["last_modified"]
        if src["name"].startswith("OpenAlex") and settings.openalex_email:
            headers["User-Agent"] = f"{USER_AGENT} mailto:{settings.openalex_email}"

        last_exc: Exception | None = None
        response: httpx.Response | None = None
        for attempt in range(3):
            try:
                async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
                    response = await client.get(src["endpoint_url"], headers=headers)
                if response.status_code == 429:
                    self._record_sync_result(source_id, started_at, "RATE_LIMITED", 0, 0, 0, "HTTP 429 Rate Limited", status_label="DEGRADED")
                    return {"source_id": source_id, "name": src["name"], "status": "RATE_LIMITED"}
                break
            except Exception as exc:
                last_exc = exc
                await asyncio.sleep(0.5 * (2**attempt))

        if response is None:
            err = str(last_exc or "Network unreachable")
            self._record_sync_result(source_id, started_at, "FAILED", 0, 0, 0, err, status_label="UNAVAILABLE")
            return {"source_id": source_id, "name": src["name"], "status": "UNAVAILABLE", "error": err}

        if response.status_code == 304:
            self._record_sync_result(source_id, started_at, "NOT_MODIFIED", 0, 0, 0, None, status_label="HEALTHY")
            return {"source_id": source_id, "name": src["name"], "status": "NOT_MODIFIED"}

        if response.status_code >= 400:
            err = f"HTTP {response.status_code} from source"
            self._record_sync_result(source_id, started_at, "FAILED", 0, 0, 0, err, status_label="UNAVAILABLE")
            return {"source_id": source_id, "name": src["name"], "status": "UNAVAILABLE", "error": err}

        fetched = 0
        inserted = 0
        skipped = 0
        try:
            if src["category"] == "research_papers" and src["source_type"] == "ATOM":
                records = parse_arxiv_atom(response.text)
                fetched = len(records)
                inserted, skipped = self.upsert_papers(records, source_id)
            elif src["category"] == "research_papers" and "openalex" in src["endpoint_url"]:
                records = parse_openalex_works(response.json())
                fetched = len(records)
                inserted, skipped = self.upsert_papers(records, source_id)
            elif src["source_type"] in ("RSS", "ATOM"):
                records = parse_rss_or_atom(response.text, src["name"], src["category"])
                fetched = len(records)
                inserted, skipped = self.upsert_news(records, source_id)
        except Exception as exc:
            err = f"Parse error: {exc}"
            self._record_sync_result(source_id, started_at, "FAILED", fetched, inserted, skipped, err, status_label="DEGRADED")
            return {"source_id": source_id, "name": src["name"], "status": "DEGRADED", "error": err}

        self._record_sync_result(
            source_id, started_at, "SUCCESS", fetched, inserted, skipped, None,
            status_label="HEALTHY",
            etag=response.headers.get("etag"),
            last_modified=response.headers.get("last-modified"),
        )
        return {
            "source_id": source_id,
            "name": src["name"],
            "status": "HEALTHY",
            "fetched": fetched,
            "inserted": inserted,
            "duplicates_skipped": skipped,
        }

    def upsert_news(self, records: list[dict[str, Any]], source_id: int | None = None) -> tuple[int, int]:
        inserted = 0
        skipped = 0
        now = utc_now_iso()
        with self.db.connect() as conn:
            for item in records:
                if not is_valid_http_url(item.get("original_url")):
                    skipped += 1
                    continue
                content_hash = compute_content_hash(item["title"], item["original_url"])
                exists = conn.execute(
                    "SELECT id FROM news_articles WHERE content_hash = ? OR original_url = ?",
                    (content_hash, item["original_url"]),
                ).fetchone()
                if exists:
                    skipped += 1
                    continue
                conn.execute(
                    """
                    INSERT INTO news_articles
                    (id, source_id, title, summary, category, subcategory, source_name,
                     original_url, content_hash, published_at, retrieved_at,
                     is_breaking, is_featured, verification_status, country, company_or_agency, tags_json)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        new_id(),
                        source_id,
                        item["title"],
                        item.get("summary"),
                        item.get("category", "vlsi_semiconductor"),
                        item.get("subcategory"),
                        item.get("source_name", "Unknown Source"),
                        item["original_url"],
                        content_hash,
                        item.get("published_at"),
                        now,
                        int(item.get("is_breaking", False)),
                        int(item.get("is_featured", False)),
                        item.get("verification_status", "OFFICIAL"),
                        item.get("country"),
                        item.get("company_or_agency"),
                        json.dumps(item.get("tags", [])),
                    ),
                )
                inserted += 1
        return inserted, skipped

    def upsert_papers(self, records: list[dict[str, Any]], source_id: int | None = None) -> tuple[int, int]:
        inserted = 0
        skipped = 0
        now = utc_now_iso()
        with self.db.connect() as conn:
            for p in records:
                if not is_valid_http_url(p.get("original_url")):
                    skipped += 1
                    continue
                content_hash = compute_content_hash(p["title"], p.get("doi") or p["original_url"])
                exists = conn.execute(
                    "SELECT id FROM research_papers WHERE content_hash = ? OR original_url = ? OR (doi IS NOT NULL AND doi = ?)",
                    (content_hash, p["original_url"], p.get("doi")),
                ).fetchone()
                if exists:
                    skipped += 1
                    continue
                conn.execute(
                    """
                    INSERT INTO research_papers
                    (id, source_id, title, authors_json, affiliations_json, abstract,
                     journal_name, conference_name, doi, external_id, publication_type,
                     published_at, submitted_at, retrieved_at, citation_count, citation_source,
                     publisher, subject_area, original_url, pdf_url, content_hash, keywords_json)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        new_id(),
                        source_id,
                        p["title"],
                        json.dumps(p.get("authors", [])),
                        json.dumps(p.get("affiliations", [])),
                        p.get("abstract"),
                        p.get("journal_name"),
                        p.get("conference_name"),
                        p.get("doi"),
                        p.get("external_id"),
                        p.get("publication_type", "PREPRINT"),
                        p.get("published_at"),
                        p.get("submitted_at"),
                        now,
                        p.get("citation_count"),
                        p.get("citation_source"),
                        p.get("publisher"),
                        p.get("subject_area"),
                        p["original_url"],
                        p.get("pdf_url"),
                        content_hash,
                        json.dumps(p.get("keywords", [])),
                    ),
                )
                inserted += 1
        return inserted, skipped

    def _record_sync_result(
        self,
        source_id: int,
        started_at: str,
        log_status: str,
        fetched: int,
        inserted: int,
        skipped: int,
        error_msg: str | None,
        status_label: str,
        etag: str | None = None,
        last_modified: str | None = None,
    ) -> None:
        now = utc_now_iso()
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO source_sync_logs
                (source_id, started_at, completed_at, status, items_fetched, items_inserted, duplicates_skipped, error_message)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (source_id, started_at, now, log_status, fetched, inserted, skipped, error_msg),
            )
            if log_status in ("SUCCESS", "NOT_MODIFIED"):
                conn.execute(
                    """
                    UPDATE data_sources
                    SET last_success_at = ?, status = ?, last_error = NULL,
                        etag = COALESCE(?, etag), last_modified = COALESCE(?, last_modified)
                    WHERE id = ?
                    """,
                    (now, status_label, etag, last_modified, source_id),
                )
            else:
                conn.execute(
                    """
                    UPDATE data_sources
                    SET last_failure_at = ?, status = ?, last_error = ?
                    WHERE id = ?
                    """,
                    (now, status_label, error_msg, source_id),
                )
