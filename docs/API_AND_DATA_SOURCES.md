# API Reference, Data Source Registry & Limitations

## 1. REST API Endpoints (`/api/v1`)
Interactive OpenAPI/Swagger documentation is served at `/docs`.
- `GET /api/v1/dashboard` — Personalized dashboard sections, last sync timestamp, source warnings (`data_mode`: `STANDARD` | `DATA_SAVER` | `WIFI_ONLY`).
- `GET /api/v1/news` & `GET /api/v1/news/categories` — All 8 ECE subject feeds + IEEE Updates + Semiconductor News + Government Notifications.
- `GET /api/v1/research/papers`, `/papers/{id}`, `/trends` — Paper discovery with BibTeX generation and peer-reviewed vs. preprint labels.
- `POST /api/v1/research/assistant`, `/gap-analysis`, `/compare` — Grounded AI Research Assistant, Research Gap Finder, and Paper Comparison.
- `GET /api/v1/conferences`, `/fellowships`, `/funding`, `/opportunities`, `/patents`, `/researchers` — Deadlines, India/global fellowships, patents, and author metrics.
- `GET /api/v1/digest/daily`, `POST /api/v1/search`, `GET/POST /api/v1/bookmarks`, `/notes`, `/preferences`, `GET/POST/DELETE /api/v1/alerts`.
- `GET /api/v1/sync/status`, `GET /api/v1/sources/status`, and authenticated `/api/v1/admin/*`.

## 2. Configured Official Data Sources & Access Requirements

| Source | Category | Type | Auth / Key Required | Notes & Limitations |
| :--- | :--- | :--- | :--- | :--- |
| arXiv API (`eess.SP`, `eess.SY`, `cs.AR`, `cs.NI`) | Research Papers | Atom | None (Free) | Preprints only; strictly labeled `PREPRINT`. |
| OpenAlex Works API | Research Papers & Authors | REST | Optional polite email | Free & open; citation counts update periodically, not real-time. |
| Crossref Works API | Peer-Reviewed Papers | REST | Optional polite email | Metadata & DOIs; full-text PDFs depend on publisher open-access status. |
| Semantic Scholar Graph API | Papers & Citations | REST | Optional free API key | Rate-limited without key; attribute citation metrics to source. |
| PubMed E-Utilities | Biomedical ECE | REST | Optional NCBI key | 3 req/sec without key, 10 req/sec with key. |
| IEEE Xplore API | IEEE Papers | REST | **Yes (`IEEE_XPLORE_API_KEY`)** | Disabled until valid IEEE developer key is configured; never bypasses paywalls. |
| IEEE Spectrum & ComSoc RSS | IEEE Updates | RSS | None (Public RSS) | Public headlines & links only. |
| Semiconductor Engineering & EE Times RSS | VLSI / Semiconductor | RSS | None (Public RSS) | Technical trade press; confirmed vs. reported status preserved. |
| PIB / MeitY, DST, ANRF, CSIR | Govt & India Fellowships | RSS/Portal | None (Official Public) | Always verify final eligibility and closing dates on the linked official PDF/notification. |
| WikiCFP RSS | Conferences / CFP | RSS | None (Public RSS) | Cross-check final deadlines on official organizer websites. |
| PatentsView / WIPO / IPO | Patents | REST | **Key required for API** | Distinguishes published applications from granted patents. |

## 3. Reliability & Integrity Guarantees
- No paywall, CAPTCHA, login, or subscription restriction is ever bypassed.
- When a source is unreachable or rate-limited, the backend logs the failure in `source_sync_logs`, preserves previously retrieved items with their original `retrieved_at` timestamp, and surfaces a warning banner rather than fabricating replacement content.
