"""Database abstraction supporting SQLite (dev/test) and PostgreSQL (production).

Implements all 20 schema entities with proper indexing, unique constraints,
deduplication, and pre-registered official ECE data sources.
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Generator

from app.config import settings

ECE_NEWS_CATEGORIES = [
    {"id": "vlsi_semiconductor", "name": "VLSI & Semiconductor Technology", "keywords": ["CMOS", "VLSI", "FinFET", "GAAFET", "3D IC", "Chiplet", "RISC-V", "FPGA", "EDA", "ASIC", "SoC"]},
    {"id": "communication_systems", "name": "Communication Systems", "keywords": ["5G", "5G Advanced", "6G", "Massive MIMO", "mmWave", "THz", "OFDM", "RIS", "NTN", "SDR", "Satellite"]},
    {"id": "signal_processing", "name": "Signal Processing", "keywords": ["DSP", "Image Processing", "Speech Processing", "Biomedical Signal", "Radar", "Compressed Sensing"]},
    {"id": "antennas_microwave", "name": "Antennas & Microwave Engineering", "keywords": ["Microstrip", "MIMO Antenna", "Phased Array", "Metamaterial", "RF", "Microwave", "EMC", "DRA"]},
    {"id": "embedded_iot", "name": "Embedded Systems & IoT", "keywords": ["Microcontroller", "ARM", "Embedded Linux", "RTOS", "IoT", "Edge Computing", "TinyML", "Hardware Security"]},
    {"id": "optical_photonics", "name": "Optical & Photonic Technology", "keywords": ["Silicon Photonics", "PIC", "Optical Fibre", "Laser Diode", "Quantum Communication", "FSO", "FBG"]},
    {"id": "ai_in_ece", "name": "Artificial Intelligence in ECE", "keywords": ["AI in VLSI", "Edge AI", "Hardware Acceleration", "Neuromorphic", "Deep Learning", "Federated Learning"]},
    {"id": "control_power", "name": "Control Systems & Power Electronics", "keywords": ["Control Systems", "Power Converters", "Electric Vehicles", "BMS", "Smart Grids", "GaN", "SiC"]},
    {"id": "ieee_updates", "name": "IEEE & Technical Society Updates", "keywords": ["IEEE", "ComSoc", "EDS", "SSCS", "SPS", "AP-S", "Photonics", "MTT-S", "CAS", "IETE"]},
    {"id": "semiconductor_industry", "name": "Semiconductor Industry News", "keywords": ["India Semiconductor Mission", "Fab", "TSMC", "Wafer", "Advanced Packaging", "GPU", "AI Chips"]},
    {"id": "government_notifications", "name": "Government Research & Policy Notifications", "keywords": ["MeitY", "DST", "ANRF", "DoT", "UGC", "AICTE", "CSIR", "BIS", "TEC", "ITU"]},
]

# Official, openly permitted data sources registered at initialization.
# Note: Paid/restricted APIs (e.g., IEEE Xplore API) are marked auth_required=True
# and remain inactive until the administrator configures a valid API key in .env.
DEFAULT_DATA_SOURCES = [
    ("arXiv Electrical Engineering & Systems Science", "research_papers", "ATOM", "https://export.arxiv.org/api/query?search_query=cat:eess.SP+OR+cat:eess.SY+OR+cat:cs.AR+OR+cat:cs.NI&sortBy=submittedDate&sortOrder=descending&max_results=25", 2, False, None, 120, 60, "https://info.arxiv.org/help/api/tou.html"),
    ("OpenAlex Works API (ECE)", "research_papers", "API", "https://api.openalex.org/works?filter=concepts.id:C127413603|C119599485&sort=publication_date:desc&per-page=25", 2, False, "OPENALEX_CONTACT_EMAIL", 300, 60, "https://docs.openalex.org/"),
    ("Crossref Works API (ECE Journals)", "research_papers", "API", "https://api.crossref.org/works?query=VLSI+OR+6G+OR+antenna+OR+semiconductor&sort=published&order=desc&rows=25", 2, False, "CROSSREF_CONTACT_EMAIL", 180, 120, "https://www.crossref.org/documentation/retrieve-metadata/rest-api/"),
    ("Semantic Scholar Academic Graph API", "research_papers", "API", "https://api.semanticscholar.org/graph/v1/paper/search?query=electronics+communication+engineering&limit=20&fields=title,authors,year,abstract,citationCount,externalIds,url,openAccessPdf,venue,publicationDate", 2, False, "SEMANTIC_SCHOLAR_API_KEY", 60, 120, "https://www.semanticscholar.org/product/api"),
    ("PubMed E-Utilities (Biomedical ECE)", "research_papers", "API", "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term=biomedical+signal+processing+OR+wearable+sensor&retmode=json&retmax=20", 2, False, "NCBI_PUBMED_API_KEY", 180, 180, "https://www.ncbi.nlm.nih.gov/home/about/policies/"),
    ("IEEE Xplore Metadata API", "research_papers", "API", "https://ieeexploreapi.ieee.org/api/v1/search/articles", 4, True, "IEEE_XPLORE_API_KEY", 50, 180, "https://developer.ieee.org/"),
    ("IEEE Spectrum RSS", "ieee_updates", "RSS", "https://spectrum.ieee.org/feeds/feed.rss", 4, False, None, 60, 60, "https://spectrum.ieee.org/"),
    ("IEEE Communications Society News", "ieee_updates", "RSS", "https://www.comsoc.org/rss.xml", 4, False, None, 60, 120, "https://www.comsoc.org/"),
    ("Semiconductor Engineering RSS", "semiconductor_industry", "RSS", "https://semiengineering.com/feed/", 5, False, None, 60, 60, "https://semiengineering.com/"),
    ("EE Times Technical News RSS", "vlsi_semiconductor", "RSS", "https://www.eetimes.com/feed/", 5, False, None, 60, 60, "https://www.eetimes.com/"),
    ("MeitY Official Press Releases (PIB)", "government_notifications", "RSS", "https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3", 1, False, None, 60, 120, "https://pib.gov.in/"),
    ("DST India Official Notifications", "fellowships", "RSS", "https://dst.gov.in/rss.xml", 1, False, None, 60, 180, "https://dst.gov.in/"),
    ("ANRF / SERB Official Portal Feed", "funding", "RSS", "https://anrfonline.in/", 1, False, None, 30, 240, "https://anrfonline.in/"),
    ("CSIR HRDG Official Notifications", "fellowships", "RSS", "https://csirhrdg.res.in/", 1, False, None, 30, 240, "https://csirhrdg.res.in/"),
    ("WikiCFP ECE & Communications Calls", "conferences", "RSS", "http://www.wikicfp.com/cfp/rss?cat=wireless", 4, False, None, 30, 240, "http://www.wikicfp.com/"),
    ("WIPO PATENTSCOPE / USPTO Public Feed", "patents", "API", "https://api.patentsview.org/patents/query", 1, True, "PATENTSVIEW_API_KEY", 45, 360, "https://patentsview.org/apis/purpose"),
]


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sqlite_path_from_url(url: str) -> str:
    if url.startswith("sqlite:///"):
        return url.replace("sqlite:///", "", 1)
    return "./ece_phd_local.db"


class Database:
    """Thread-safe SQLite database adapter matching the 20-entity PostgreSQL schema.

    For production PostgreSQL deployments, schema.sql initializes PostgreSQL directly
    and SQLAlchemy/psycopg2 can be bound via DATABASE_URL. This built-in SQLite adapter
    guarantees zero-dependency local execution and automated test verification.
    """

    def __init__(self, db_url: str | None = None) -> None:
        self.db_url = db_url or settings.database_url
        self.db_path = _sqlite_path_from_url(self.db_url)
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_sqlite()

    @contextmanager
    def connect(self) -> Generator[sqlite3.Connection, None, None]:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_sqlite(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    email TEXT UNIQUE,
                    display_name TEXT,
                    password_hash TEXT,
                    is_admin INTEGER NOT NULL DEFAULT 0,
                    fcm_token TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS user_profiles (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL UNIQUE,
                    research_discipline TEXT NOT NULL DEFAULT 'Electronics and Communication Engineering',
                    research_specialization TEXT,
                    institution TEXT,
                    country_preference TEXT NOT NULL DEFAULT 'India',
                    orcid TEXT,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS research_interests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    area_name TEXT NOT NULL,
                    is_custom INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    UNIQUE(user_id, area_name)
                );
                CREATE TABLE IF NOT EXISTS research_keywords (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    keyword TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(user_id, keyword)
                );
                CREATE TABLE IF NOT EXISTS data_sources (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    category TEXT NOT NULL,
                    source_type TEXT NOT NULL,
                    endpoint_url TEXT NOT NULL,
                    priority INTEGER NOT NULL DEFAULT 3,
                    auth_required INTEGER NOT NULL DEFAULT 0,
                    api_key_env_var TEXT,
                    rate_limit_per_hour INTEGER NOT NULL DEFAULT 60,
                    update_frequency_minutes INTEGER NOT NULL DEFAULT 60,
                    is_enabled INTEGER NOT NULL DEFAULT 1,
                    etag TEXT,
                    last_modified TEXT,
                    last_success_at TEXT,
                    last_failure_at TEXT,
                    last_error TEXT,
                    status TEXT NOT NULL DEFAULT 'CONFIGURED',
                    terms_of_use_url TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS source_sync_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_id INTEGER NOT NULL,
                    started_at TEXT NOT NULL,
                    completed_at TEXT,
                    status TEXT NOT NULL,
                    items_fetched INTEGER NOT NULL DEFAULT 0,
                    items_inserted INTEGER NOT NULL DEFAULT 0,
                    duplicates_skipped INTEGER NOT NULL DEFAULT 0,
                    error_message TEXT
                );
                CREATE TABLE IF NOT EXISTS news_articles (
                    id TEXT PRIMARY KEY,
                    source_id INTEGER,
                    title TEXT NOT NULL,
                    summary TEXT,
                    category TEXT NOT NULL,
                    subcategory TEXT,
                    source_name TEXT NOT NULL,
                    original_url TEXT NOT NULL UNIQUE,
                    content_hash TEXT NOT NULL UNIQUE,
                    published_at TEXT,
                    retrieved_at TEXT NOT NULL,
                    is_breaking INTEGER NOT NULL DEFAULT 0,
                    is_featured INTEGER NOT NULL DEFAULT 0,
                    verification_status TEXT DEFAULT 'OFFICIAL',
                    country TEXT,
                    company_or_agency TEXT,
                    tags_json TEXT NOT NULL DEFAULT '[]'
                );
                CREATE TABLE IF NOT EXISTS research_papers (
                    id TEXT PRIMARY KEY,
                    source_id INTEGER,
                    title TEXT NOT NULL,
                    authors_json TEXT NOT NULL DEFAULT '[]',
                    affiliations_json TEXT NOT NULL DEFAULT '[]',
                    abstract TEXT,
                    journal_name TEXT,
                    conference_name TEXT,
                    doi TEXT UNIQUE,
                    external_id TEXT,
                    publication_type TEXT NOT NULL DEFAULT 'PREPRINT',
                    published_at TEXT,
                    submitted_at TEXT,
                    retrieved_at TEXT NOT NULL,
                    citation_count INTEGER,
                    citation_source TEXT,
                    publisher TEXT,
                    subject_area TEXT,
                    original_url TEXT NOT NULL UNIQUE,
                    pdf_url TEXT,
                    content_hash TEXT NOT NULL UNIQUE,
                    keywords_json TEXT NOT NULL DEFAULT '[]'
                );
                CREATE TABLE IF NOT EXISTS conferences (
                    id TEXT PRIMARY KEY,
                    source_id INTEGER,
                    name TEXT NOT NULL,
                    organizer TEXT,
                    category TEXT NOT NULL,
                    technical_scope TEXT,
                    location TEXT,
                    region TEXT,
                    start_date TEXT,
                    end_date TEXT,
                    abstract_deadline TEXT,
                    full_paper_deadline TEXT,
                    notification_date TEXT,
                    camera_ready_deadline TEXT,
                    registration_deadline TEXT,
                    publication_info TEXT,
                    official_url TEXT NOT NULL UNIQUE,
                    retrieved_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS fellowships (
                    id TEXT PRIMARY KEY,
                    source_id INTEGER,
                    organization TEXT NOT NULL,
                    title TEXT NOT NULL,
                    opportunity_type TEXT NOT NULL,
                    eligibility TEXT,
                    qualifications TEXT,
                    specialization TEXT,
                    stipend_details TEXT,
                    opening_date TEXT,
                    closing_date TEXT,
                    required_documents TEXT,
                    notification_url TEXT NOT NULL UNIQUE,
                    application_url TEXT,
                    country TEXT NOT NULL DEFAULT 'India',
                    retrieved_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS funding_opportunities (
                    id TEXT PRIMARY KEY,
                    source_id INTEGER,
                    agency TEXT NOT NULL,
                    title TEXT NOT NULL,
                    grant_type TEXT NOT NULL,
                    eligibility TEXT,
                    funding_amount TEXT,
                    opening_date TEXT,
                    closing_date TEXT,
                    official_url TEXT NOT NULL UNIQUE,
                    application_url TEXT,
                    country TEXT NOT NULL DEFAULT 'India',
                    retrieved_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS patents (
                    id TEXT PRIMARY KEY,
                    source_id INTEGER,
                    patent_number TEXT NOT NULL UNIQUE,
                    title TEXT NOT NULL,
                    inventors_json TEXT NOT NULL DEFAULT '[]',
                    applicant TEXT,
                    filing_date TEXT,
                    publication_date TEXT,
                    abstract TEXT,
                    classification TEXT,
                    patent_status TEXT NOT NULL DEFAULT 'PUBLISHED_APPLICATION',
                    original_url TEXT NOT NULL,
                    retrieved_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS researchers (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    affiliation TEXT,
                    specialization TEXT,
                    orcid TEXT UNIQUE,
                    openalex_id TEXT UNIQUE,
                    semantic_scholar_id TEXT UNIQUE,
                    citation_count INTEGER,
                    h_index INTEGER,
                    metrics_source TEXT,
                    metrics_updated_at TEXT,
                    profile_url TEXT,
                    retrieved_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS researcher_publications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    researcher_id TEXT NOT NULL,
                    paper_id TEXT NOT NULL,
                    UNIQUE(researcher_id, paper_id)
                );
                CREATE TABLE IF NOT EXISTS bookmarks (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    item_type TEXT NOT NULL,
                    item_id TEXT NOT NULL,
                    folder_name TEXT NOT NULL DEFAULT 'General',
                    title TEXT NOT NULL,
                    original_url TEXT NOT NULL,
                    metadata_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    UNIQUE(user_id, item_type, item_id)
                );
                CREATE TABLE IF NOT EXISTS research_notes (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    item_type TEXT,
                    item_id TEXT,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    folder_name TEXT NOT NULL DEFAULT 'General',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS saved_searches (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    alert_name TEXT NOT NULL,
                    alert_type TEXT NOT NULL,
                    query_terms TEXT NOT NULL,
                    is_enabled INTEGER NOT NULL DEFAULT 1,
                    notify_push INTEGER NOT NULL DEFAULT 1,
                    last_triggered_at TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS notifications (
                    id TEXT PRIMARY KEY,
                    user_id TEXT,
                    category TEXT NOT NULL,
                    title TEXT NOT NULL,
                    body TEXT NOT NULL,
                    item_url TEXT,
                    dedup_key TEXT UNIQUE,
                    is_read INTEGER NOT NULL DEFAULT 0,
                    delivered_via_fcm INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS user_preferences (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL UNIQUE,
                    data_mode TEXT NOT NULL DEFAULT 'STANDARD',
                    sync_frequency_minutes INTEGER NOT NULL DEFAULT 60,
                    digest_schedule TEXT NOT NULL DEFAULT 'MORNING',
                    digest_time_local TEXT NOT NULL DEFAULT '08:00',
                    theme_mode TEXT NOT NULL DEFAULT 'SYSTEM',
                    notification_channels_json TEXT NOT NULL DEFAULT '{}',
                    preferred_sources_json TEXT NOT NULL DEFAULT '[]',
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS daily_digests (
                    id TEXT PRIMARY KEY,
                    user_id TEXT,
                    digest_date TEXT NOT NULL,
                    digest_type TEXT NOT NULL DEFAULT 'MORNING',
                    payload_json TEXT NOT NULL,
                    item_hashes_json TEXT NOT NULL DEFAULT '[]',
                    generated_at TEXT NOT NULL,
                    UNIQUE(user_id, digest_date, digest_type)
                );
                """
            )
            self._seed_default_sources(conn)

    def _seed_default_sources(self, conn: sqlite3.Connection) -> None:
        now = utc_now_iso()
        for src in DEFAULT_DATA_SOURCES:
            name, cat, stype, url, prio, auth_req, env_var, rl, freq, tos = src
            conn.execute(
                """
                INSERT OR IGNORE INTO data_sources
                (name, category, source_type, endpoint_url, priority, auth_required,
                 api_key_env_var, rate_limit_per_hour, update_frequency_minutes,
                 is_enabled, status, terms_of_use_url, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    name, cat, stype, url, prio, int(auth_req), env_var, rl, freq,
                    0 if auth_req else 1,
                    "AWAITING_API_KEY" if auth_req else "CONFIGURED",
                    tos, now,
                ),
            )

    def ensure_user(self, user_id: str) -> str:
        now = utc_now_iso()
        with self.connect() as conn:
            row = conn.execute("SELECT id FROM users WHERE id = ?", (user_id,)).fetchone()
            if not row:
                conn.execute(
                    "INSERT INTO users (id, display_name, is_admin, created_at, updated_at) VALUES (?, ?, 0, ?, ?)",
                    (user_id, "ECE Scholar", now, now),
                )
        return user_id


db = Database()


def new_id() -> str:
    return str(uuid.uuid4())


def parse_json_field(value: Any, default: Any) -> Any:
    if value is None:
        return default
    if isinstance(value, (list, dict)):
        return value
    try:
        return json.loads(value)
    except Exception:
        return default
