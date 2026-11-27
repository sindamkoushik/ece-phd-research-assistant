"""Pydantic schemas for ECE PhD Research Assistant REST API."""
from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=300)
    categories: list[str] = Field(default_factory=list)
    date_from: str | None = None
    date_to: str | None = None
    source: str | None = None
    subject: str | None = None
    publication_type: str | None = None
    country: str | None = None
    sort_by: str = Field(default="date", pattern="^(date|relevance)$")
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class GapAnalysisRequest(BaseModel):
    research_area: str = Field(..., min_length=2, max_length=150)
    topic: str = Field(..., min_length=3, max_length=300)
    keywords: list[str] = Field(default_factory=list)
    objectives: str | None = None
    time_range_days: int = Field(default=365, ge=7, le=3650)


class AssistantRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=2000)
    mode: str = Field(default="general")  # general | summarize | literature_review | proposal | compare | math
    paper_ids: list[str] = Field(default_factory=list)
    context_text: str | None = None


class PaperComparisonRequest(BaseModel):
    paper_ids: list[str] = Field(..., min_length=2, max_length=5)


class BookmarkCreate(BaseModel):
    user_id: str = Field(default="default-scholar")
    item_type: str = Field(..., pattern="^(NEWS|PAPER|CONFERENCE|FELLOWSHIP|FUNDING|PATENT)$")
    item_id: str
    folder_name: str = Field(default="General", max_length=120)
    title: str
    original_url: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class NoteCreate(BaseModel):
    user_id: str = Field(default="default-scholar")
    item_type: str | None = None
    item_id: str | None = None
    title: str = Field(..., min_length=1, max_length=255)
    content: str = Field(..., min_length=1)
    folder_name: str = Field(default="General", max_length=120)


class PreferencesUpdate(BaseModel):
    user_id: str = Field(default="default-scholar")
    research_discipline: str = "Electronics and Communication Engineering"
    research_specialization: str | None = None
    institution: str | None = None
    country_preference: str = "India"
    research_areas: list[str] = Field(default_factory=list)
    custom_keywords: list[str] = Field(default_factory=list)
    preferred_sources: list[str] = Field(default_factory=list)
    data_mode: str = Field(default="STANDARD", pattern="^(STANDARD|DATA_SAVER|WIFI_ONLY)$")
    sync_frequency_minutes: int = Field(default=60, ge=15, le=1440)
    digest_schedule: str = Field(default="MORNING", pattern="^(MORNING|EVENING|WEEKLY|MANUAL)$")
    digest_time_local: str = "08:00"
    theme_mode: str = Field(default="SYSTEM", pattern="^(LIGHT|DARK|SYSTEM)$")
    notification_channels: dict[str, bool] = Field(default_factory=dict)
    fcm_token: str | None = None


class AlertCreate(BaseModel):
    user_id: str = Field(default="default-scholar")
    alert_name: str = Field(..., min_length=2, max_length=200)
    alert_type: str = Field(..., pattern="^(KEYWORD|AUTHOR|CONFERENCE|FELLOWSHIP|TECHNOLOGY|ORGANIZATION)$")
    query_terms: str = Field(..., min_length=1, max_length=500)
    is_enabled: bool = True
    notify_push: bool = True


class DataSourceCreate(BaseModel):
    name: str
    category: str
    source_type: str = Field(..., pattern="^(API|RSS|ATOM)$")
    endpoint_url: str
    priority: int = Field(default=3, ge=1, le=5)
    auth_required: bool = False
    api_key_env_var: str | None = None
    rate_limit_per_hour: int = Field(default=60, ge=1, le=10000)
    update_frequency_minutes: int = Field(default=60, ge=5, le=1440)
    is_enabled: bool = True
    terms_of_use_url: str | None = None


class DataSourceUpdate(BaseModel):
    endpoint_url: str | None = None
    is_enabled: bool | None = None
    rate_limit_per_hour: int | None = None
    update_frequency_minutes: int | None = None
    priority: int | None = None
