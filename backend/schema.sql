-- ECE PhD Research Assistant - PostgreSQL Database Schema (20 Core Entities)
-- Compatible with PostgreSQL 15+

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. Users
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE,
    display_name VARCHAR(150),
    password_hash VARCHAR(255),
    is_admin BOOLEAN NOT NULL DEFAULT FALSE,
    fcm_token TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. UserProfiles
CREATE TABLE IF NOT EXISTS user_profiles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    research_discipline VARCHAR(150) NOT NULL DEFAULT 'Electronics and Communication Engineering',
    research_specialization VARCHAR(255),
    institution VARCHAR(255),
    country_preference VARCHAR(100) NOT NULL DEFAULT 'India',
    orcid VARCHAR(50),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. ResearchInterests
CREATE TABLE IF NOT EXISTS research_interests (
    id SERIAL PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    area_name VARCHAR(150) NOT NULL,
    is_custom BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, area_name)
);

-- 4. ResearchKeywords
CREATE TABLE IF NOT EXISTS research_keywords (
    id SERIAL PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    keyword VARCHAR(150) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, keyword)
);

-- 5. DataSources (Source Registry)
CREATE TABLE IF NOT EXISTS data_sources (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL UNIQUE,
    category VARCHAR(100) NOT NULL,
    source_type VARCHAR(50) NOT NULL, -- 'API', 'RSS', 'ATOM'
    endpoint_url TEXT NOT NULL,
    priority SMALLINT NOT NULL DEFAULT 3, -- 1=Govt, 2=ResearchDB, 3=Univ, 4=Journal/Conf, 5=TechPub
    auth_required BOOLEAN NOT NULL DEFAULT FALSE,
    api_key_env_var VARCHAR(100),
    rate_limit_per_hour INTEGER NOT NULL DEFAULT 60,
    update_frequency_minutes INTEGER NOT NULL DEFAULT 60,
    is_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    etag VARCHAR(255),
    last_modified VARCHAR(255),
    last_success_at TIMESTAMPTZ,
    last_failure_at TIMESTAMPTZ,
    last_error TEXT,
    status VARCHAR(50) NOT NULL DEFAULT 'CONFIGURED', -- 'HEALTHY', 'DEGRADED', 'UNAVAILABLE', 'CONFIGURED', 'DISABLED'
    terms_of_use_url TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 6. SourceSyncLogs
CREATE TABLE IF NOT EXISTS source_sync_logs (
    id BIGSERIAL PRIMARY KEY,
    source_id INTEGER NOT NULL REFERENCES data_sources(id) ON DELETE CASCADE,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    status VARCHAR(30) NOT NULL, -- 'SUCCESS', 'FAILED', 'RATE_LIMITED', 'NOT_MODIFIED'
    items_fetched INTEGER NOT NULL DEFAULT 0,
    items_inserted INTEGER NOT NULL DEFAULT 0,
    duplicates_skipped INTEGER NOT NULL DEFAULT 0,
    error_message TEXT
);
CREATE INDEX IF NOT EXISTS idx_sync_logs_source_started ON source_sync_logs(source_id, started_at DESC);

-- 7. NewsArticles (Covers 8 ECE domains, IEEE Updates, Semiconductor, Govt Notifications)
CREATE TABLE IF NOT EXISTS news_articles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source_id INTEGER REFERENCES data_sources(id) ON DELETE SET NULL,
    title TEXT NOT NULL,
    summary TEXT,
    category VARCHAR(100) NOT NULL,
    subcategory VARCHAR(100),
    source_name VARCHAR(200) NOT NULL,
    original_url TEXT NOT NULL UNIQUE,
    content_hash VARCHAR(64) NOT NULL UNIQUE,
    published_at TIMESTAMPTZ,
    retrieved_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_breaking BOOLEAN NOT NULL DEFAULT FALSE,
    is_featured BOOLEAN NOT NULL DEFAULT FALSE,
    verification_status VARCHAR(50) DEFAULT 'OFFICIAL', -- 'OFFICIAL', 'CONFIRMED', 'DRAFT_POLICY', 'APPROVED_POLICY', 'REPORTED'
    country VARCHAR(100),
    company_or_agency VARCHAR(200),
    tags TEXT[] DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_news_category_pub ON news_articles(category, published_at DESC);
CREATE INDEX IF NOT EXISTS idx_news_retrieved ON news_articles(retrieved_at DESC);

-- 8. ResearchPapers
CREATE TABLE IF NOT EXISTS research_papers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source_id INTEGER REFERENCES data_sources(id) ON DELETE SET NULL,
    title TEXT NOT NULL,
    authors TEXT[] NOT NULL DEFAULT '{}',
    affiliations TEXT[] DEFAULT '{}',
    abstract TEXT,
    journal_name VARCHAR(255),
    conference_name VARCHAR(255),
    doi VARCHAR(200) UNIQUE,
    external_id VARCHAR(200),
    publication_type VARCHAR(50) NOT NULL DEFAULT 'PREPRINT', -- 'PEER_REVIEWED', 'PREPRINT', 'CONFERENCE', 'JOURNAL'
    published_at TIMESTAMPTZ,
    submitted_at TIMESTAMPTZ,
    retrieved_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    citation_count INTEGER,
    citation_source VARCHAR(100),
    publisher VARCHAR(200),
    subject_area VARCHAR(150),
    original_url TEXT NOT NULL UNIQUE,
    pdf_url TEXT,
    content_hash VARCHAR(64) NOT NULL UNIQUE,
    keywords TEXT[] DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_papers_pub_date ON research_papers(published_at DESC);
CREATE INDEX IF NOT EXISTS idx_papers_subject ON research_papers(subject_area);

-- 9. Conferences
CREATE TABLE IF NOT EXISTS conferences (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source_id INTEGER REFERENCES data_sources(id) ON DELETE SET NULL,
    name TEXT NOT NULL,
    organizer VARCHAR(255),
    category VARCHAR(120) NOT NULL,
    technical_scope TEXT,
    location VARCHAR(200),
    region VARCHAR(80), -- 'India', 'USA', 'Europe', 'Asia', 'International', 'Online', 'Hybrid'
    start_date DATE,
    end_date DATE,
    abstract_deadline DATE,
    full_paper_deadline DATE,
    notification_date DATE,
    camera_ready_deadline DATE,
    registration_deadline DATE,
    publication_info TEXT,
    official_url TEXT NOT NULL UNIQUE,
    retrieved_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_conferences_deadline ON conferences(full_paper_deadline ASC);

-- 10. Fellowships (PhD, JRF, SRF, Postdoc, International, Faculty)
CREATE TABLE IF NOT EXISTS fellowships (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source_id INTEGER REFERENCES data_sources(id) ON DELETE SET NULL,
    organization VARCHAR(255) NOT NULL,
    title TEXT NOT NULL,
    opportunity_type VARCHAR(100) NOT NULL,
    eligibility TEXT,
    qualifications TEXT,
    specialization VARCHAR(255),
    stipend_details TEXT,
    opening_date DATE,
    closing_date DATE,
    required_documents TEXT,
    notification_url TEXT NOT NULL UNIQUE,
    application_url TEXT,
    country VARCHAR(100) NOT NULL DEFAULT 'India',
    retrieved_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_fellowships_closing ON fellowships(closing_date ASC);

-- 11. FundingOpportunities (Grants, Sponsored Projects, Travel Grants)
CREATE TABLE IF NOT EXISTS funding_opportunities (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source_id INTEGER REFERENCES data_sources(id) ON DELETE SET NULL,
    agency VARCHAR(255) NOT NULL,
    title TEXT NOT NULL,
    grant_type VARCHAR(100) NOT NULL,
    eligibility TEXT,
    funding_amount TEXT,
    opening_date DATE,
    closing_date DATE,
    official_url TEXT NOT NULL UNIQUE,
    application_url TEXT,
    country VARCHAR(100) NOT NULL DEFAULT 'India',
    retrieved_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_funding_closing ON funding_opportunities(closing_date ASC);

-- 12. Patents
CREATE TABLE IF NOT EXISTS patents (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source_id INTEGER REFERENCES data_sources(id) ON DELETE SET NULL,
    patent_number VARCHAR(120) NOT NULL UNIQUE,
    title TEXT NOT NULL,
    inventors TEXT[] DEFAULT '{}',
    applicant VARCHAR(255),
    filing_date DATE,
    publication_date DATE,
    abstract TEXT,
    classification VARCHAR(120),
    patent_status VARCHAR(60) NOT NULL DEFAULT 'PUBLISHED_APPLICATION', -- 'PUBLISHED_APPLICATION', 'GRANTED', 'PENDING'
    original_url TEXT NOT NULL,
    retrieved_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_patents_pub_date ON patents(publication_date DESC);

-- 13. Researchers
CREATE TABLE IF NOT EXISTS researchers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    affiliation VARCHAR(255),
    specialization VARCHAR(255),
    orcid VARCHAR(60) UNIQUE,
    openalex_id VARCHAR(120) UNIQUE,
    semantic_scholar_id VARCHAR(120) UNIQUE,
    citation_count INTEGER,
    h_index INTEGER,
    metrics_source VARCHAR(100),
    metrics_updated_at TIMESTAMPTZ,
    profile_url TEXT,
    retrieved_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 14. ResearcherPublications
CREATE TABLE IF NOT EXISTS researcher_publications (
    id SERIAL PRIMARY KEY,
    researcher_id UUID NOT NULL REFERENCES researchers(id) ON DELETE CASCADE,
    paper_id UUID NOT NULL REFERENCES research_papers(id) ON DELETE CASCADE,
    UNIQUE (researcher_id, paper_id)
);

-- 15. Bookmarks
CREATE TABLE IF NOT EXISTS bookmarks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    item_type VARCHAR(50) NOT NULL, -- 'NEWS', 'PAPER', 'CONFERENCE', 'FELLOWSHIP', 'FUNDING', 'PATENT'
    item_id UUID NOT NULL,
    folder_name VARCHAR(120) NOT NULL DEFAULT 'General',
    title TEXT NOT NULL,
    original_url TEXT NOT NULL,
    metadata_json JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, item_type, item_id)
);

-- 16. ResearchNotes
CREATE TABLE IF NOT EXISTS research_notes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    item_type VARCHAR(50),
    item_id UUID,
    title VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    folder_name VARCHAR(120) NOT NULL DEFAULT 'General',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 17. SavedSearches (Personalized Alerts)
CREATE TABLE IF NOT EXISTS saved_searches (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    alert_name VARCHAR(200) NOT NULL,
    alert_type VARCHAR(50) NOT NULL, -- 'KEYWORD', 'AUTHOR', 'CONFERENCE', 'FELLOWSHIP', 'TECHNOLOGY', 'ORGANIZATION'
    query_terms TEXT NOT NULL,
    is_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    notify_push BOOLEAN NOT NULL DEFAULT TRUE,
    last_triggered_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 18. Notifications
CREATE TABLE IF NOT EXISTS notifications (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    category VARCHAR(80) NOT NULL,
    title VARCHAR(255) NOT NULL,
    body TEXT NOT NULL,
    item_url TEXT,
    dedup_key VARCHAR(128) UNIQUE,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    delivered_via_fcm BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_notifications_user_created ON notifications(user_id, created_at DESC);

-- 19. UserPreferences
CREATE TABLE IF NOT EXISTS user_preferences (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    data_mode VARCHAR(30) NOT NULL DEFAULT 'STANDARD', -- 'STANDARD', 'DATA_SAVER', 'WIFI_ONLY'
    sync_frequency_minutes INTEGER NOT NULL DEFAULT 60,
    digest_schedule VARCHAR(30) NOT NULL DEFAULT 'MORNING', -- 'MORNING', 'EVENING', 'WEEKLY', 'MANUAL'
    digest_time_local VARCHAR(10) NOT NULL DEFAULT '08:00',
    theme_mode VARCHAR(20) NOT NULL DEFAULT 'SYSTEM', -- 'LIGHT', 'DARK', 'SYSTEM'
    notification_channels JSONB NOT NULL DEFAULT '{}',
    preferred_sources TEXT[] DEFAULT '{}',
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 20. DailyDigests
CREATE TABLE IF NOT EXISTS daily_digests (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    digest_date DATE NOT NULL,
    digest_type VARCHAR(30) NOT NULL DEFAULT 'MORNING',
    payload_json JSONB NOT NULL,
    item_hashes TEXT[] NOT NULL DEFAULT '{}',
    generated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, digest_date, digest_type)
);
