"""AI Research Assistant, Research Gap Finder, and Paper Comparison service.

Supports configurable server-side AI providers (Gemini, OpenAI, Anthropic) via
environment variables. Never exposes API keys to the Android APK, never fabricates
papers or DOIs, and strictly grounds analysis in retrieved database literature.
"""
from __future__ import annotations

import re
from collections import Counter
from typing import Any

import httpx

from app.config import settings
from app.database import Database, parse_json_field

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "using", "based", "into",
    "over", "under", "high", "low", "system", "systems", "analysis", "design",
    "method", "approach", "paper", "study", "results", "performance", "novel",
    "proposed", "application", "applications", "model", "models", "data",
}


class AIResearchService:
    def __init__(self, database: Database) -> None:
        self.db = database

    async def _call_llm(self, system_prompt: str, user_prompt: str) -> tuple[str | None, str]:
        provider = settings.ai_provider
        if provider == "gemini" and settings.gemini_api_key:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent?key={settings.gemini_api_key}"
            payload = {
                "system_instruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"parts": [{"text": user_prompt}]}],
            }
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                return text, f"gemini:{settings.gemini_model}"

        if provider == "openai" and settings.openai_api_key:
            url = "https://api.openai.com/v1/chat/completions"
            headers = {"Authorization": f"Bearer {settings.openai_api_key}"}
            payload = {
                "model": settings.openai_model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0.2,
            }
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                return resp.json()["choices"][0]["message"]["content"], f"openai:{settings.openai_model}"

        if provider == "anthropic" and settings.anthropic_api_key:
            url = "https://api.anthropic.com/v1/messages"
            headers = {
                "x-api-key": settings.anthropic_api_key,
                "anthropic-version": "2023-06-01",
            }
            payload = {
                "model": settings.anthropic_model,
                "max_tokens": 1500,
                "system": system_prompt,
                "messages": [{"role": "user", "content": user_prompt}],
            }
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                return resp.json()["content"][0]["text"], f"anthropic:{settings.anthropic_model}"

        return None, "extractive_local_fallback"

    def _retrieve_matching_papers(self, terms: list[str], limit: int = 12) -> list[dict[str, Any]]:
        clean_terms = [t.strip().lower() for t in terms if t and len(t.strip()) >= 2]
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM research_papers ORDER BY COALESCE(published_at, retrieved_at) DESC LIMIT 200"
            ).fetchall()

        scored: list[tuple[int, dict[str, Any]]] = []
        for row in rows:
            item = dict(row)
            haystack = f"{item.get('title', '')} {item.get('abstract', '')} {item.get('keywords_json', '')} {item.get('subject_area', '')}".lower()
            score = sum(1 for t in clean_terms if t in haystack)
            if score > 0 or not clean_terms:
                item["authors"] = parse_json_field(item.get("authors_json"), [])
                item["keywords"] = parse_json_field(item.get("keywords_json"), [])
                scored.append((score, item))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [item for _, item in scored[:limit]]

    async def answer_question(
        self,
        question: str,
        mode: str = "general",
        paper_ids: list[str] | None = None,
        context_text: str | None = None,
    ) -> dict[str, Any]:
        papers: list[dict[str, Any]] = []
        if paper_ids:
            with self.db.connect() as conn:
                placeholders = ",".join("?" for _ in paper_ids)
                rows = conn.execute(f"SELECT * FROM research_papers WHERE id IN ({placeholders})", paper_ids).fetchall()
                for r in rows:
                    d = dict(r)
                    d["authors"] = parse_json_field(d.get("authors_json"), [])
                    papers.append(d)
        else:
            tokens = [w for w in re.findall(r"[A-Za-z0-9\-]+", question) if len(w) > 2 and w.lower() not in STOPWORDS]
            papers = self._retrieve_matching_papers(tokens[:8], limit=6)

        references = [
            {
                "id": p["id"],
                "title": p["title"],
                "authors": p.get("authors", []),
                "doi": p.get("doi"),
                "publication_type": p.get("publication_type"),
                "published_at": p.get("published_at"),
                "original_url": p["original_url"],
            }
            for p in papers
        ]

        ref_block = "\n".join(
            f"- {r['title']} ({r['publication_type']}, DOI: {r['doi'] or 'N/A'}, URL: {r['original_url']})"
            for r in references
        ) or "No matching papers currently stored in the backend database."

        system_prompt = (
            "You are an ECE PhD Research Assistant. Follow strict academic integrity rules: "
            "1) Ground claims in the provided retrieved references; never invent papers, DOIs, or citations. "
            "2) Clearly separate established literature facts from AI-generated research suggestions. "
            "3) Explicitly state limitations of the available evidence and never claim novelty or patentability without independent verification."
        )
        user_prompt = (
            f"Mode: {mode}\nQuestion: {question}\n\n"
            f"Additional context: {context_text or 'None'}\n\n"
            f"Retrieved literature from backend database:\n{ref_block}"
        )

        llm_text, provider_used = await self._call_llm(system_prompt, user_prompt)
        if llm_text:
            return {
                "answer": llm_text,
                "mode": mode,
                "provider": provider_used,
                "ai_configured": True,
                "references": references,
                "disclaimer": "AI-generated synthesis. Verify all claims, novelty, and citations against the linked primary sources.",
            }

        # Honest fallback when no external AI key is configured
        if references:
            summary_lines = [
                "No external AI provider key is currently configured on the backend (set AI_PROVIDER and the corresponding API key in .env to enable generative LLM responses).",
                f"However, {len(references)} relevant retrieved paper(s) were found in your backend database for this query:",
            ]
            for idx, r in enumerate(references, 1):
                summary_lines.append(f"{idx}. {r['title']} [{r['publication_type']}] - {r['original_url']}")
            fallback_answer = "\n".join(summary_lines)
        else:
            fallback_answer = (
                "No external AI provider key is configured on the backend, and no matching papers are currently indexed "
                "in the backend database for this query. Run a source sync or configure AI_PROVIDER in .env."
            )

        return {
            "answer": fallback_answer,
            "mode": mode,
            "provider": provider_used,
            "ai_configured": False,
            "references": references,
            "disclaimer": "Extractive database response only. Configure AI_PROVIDER in backend .env for generative synthesis.",
        }

    async def analyze_research_gaps(
        self,
        research_area: str,
        topic: str,
        keywords: list[str],
        objectives: str | None = None,
        time_range_days: int = 365,
    ) -> dict[str, Any]:
        search_terms = [research_area, topic, *keywords]
        papers = self._retrieve_matching_papers(search_terms, limit=20)

        # Extract recurring terms and limitation mentions from retrieved abstracts
        term_counts: Counter[str] = Counter()
        limitation_sentences: list[str] = []
        method_markers = ["deep learning", "machine learning", "optimization", "fpga", "cmos", "finfet", "mimo", "simulation", "metamaterial", "neural"]
        method_counts: Counter[str] = Counter()

        for p in papers:
            text = f"{p.get('title', '')} {p.get('abstract') or ''}"
            words = [w.lower() for w in re.findall(r"[A-Za-z][A-Za-z0-9\-]{3,}", text)]
            for w in words:
                if w not in STOPWORDS:
                    term_counts[w] += 1
            lower_text = text.lower()
            for m in method_markers:
                if m in lower_text:
                    method_counts[m] += 1
            for sent in re.split(r"(?<=[.!?])\s+", p.get("abstract") or ""):
                if any(cue in sent.lower() for cue in ("limit", "challeng", "drawback", "trade-off", "however", "bottleneck", "overhead", "future work")):
                    limitation_sentences.append(sent.strip())

        supporting_refs = [
            {
                "id": p["id"],
                "title": p["title"],
                "authors": p.get("authors", []),
                "doi": p.get("doi"),
                "publication_type": p.get("publication_type"),
                "published_at": p.get("published_at"),
                "original_url": p["original_url"],
            }
            for p in papers
        ]

        llm_synthesis = None
        provider_used = "extractive_local_fallback"
        if papers:
            system_prompt = (
                "You are an ECE PhD Research Gap Analyzer. Analyze ONLY the supplied retrieved titles/abstracts. "
                "Label every suggested direction as a 'Potential research gap requiring independent verification'. "
                "Never claim a topic is completely unexplored or guarantee novelty."
            )
            corpus = "\n".join(
                f"- {p['title']} | Abstract: {(p.get('abstract') or 'N/A')[:350]} | URL: {p['original_url']}"
                for p in papers[:12]
            )
            user_prompt = (
                f"Research Area: {research_area}\nTopic: {topic}\nKeywords: {', '.join(keywords)}\n"
                f"Objectives: {objectives or 'Not specified'}\nTime Range: Last {time_range_days} days\n\n"
                f"Retrieved Corpus ({len(papers)} papers):\n{corpus}"
            )
            llm_synthesis, provider_used = await self._call_llm(system_prompt, user_prompt)

        return {
            "label": "Potential Research Gaps Requiring Independent Verification",
            "research_area": research_area,
            "topic": topic,
            "time_range_days": time_range_days,
            "papers_analyzed_count": len(papers),
            "provider": provider_used,
            "established_trends": [term for term, _ in term_counts.most_common(10)],
            "frequently_used_methodologies": [m for m, _ in method_counts.most_common(6)],
            "reported_limitations_extracted": limitation_sentences[:8],
            "ai_gap_synthesis": llm_synthesis
            or (
                "Configure AI_PROVIDER in backend .env for LLM-assisted gap synthesis. "
                "Above trends and limitations were extracted directly from retrieved paper abstracts."
                if papers
                else "No matching papers were found in the backend corpus for this topic. Sync academic sources first before running gap analysis."
            ),
            "suggested_research_questions": [
                f"How can trade-offs identified in recent {topic} literature be mitigated under hardware or power constraints? (Requires independent literature verification)"
            ] if papers else [],
            "supporting_references": supporting_refs,
            "analysis_limitations": (
                f"Analysis is bounded to {len(papers)} paper(s) currently indexed in the backend database "
                f"and does not constitute an exhaustive systematic review or patentability search."
            ),
        }

    async def compare_papers(self, paper_ids: list[str]) -> dict[str, Any]:
        with self.db.connect() as conn:
            placeholders = ",".join("?" for _ in paper_ids)
            rows = conn.execute(f"SELECT * FROM research_papers WHERE id IN ({placeholders})", paper_ids).fetchall()
        papers = []
        for r in rows:
            d = dict(r)
            d["authors"] = parse_json_field(d.get("authors_json"), [])
            d["keywords"] = parse_json_field(d.get("keywords_json"), [])
            papers.append(d)

        extracted_matrix = [
            {
                "id": p["id"],
                "title": p["title"],
                "authors": p["authors"],
                "publication_type": p["publication_type"],
                "published_at": p["published_at"],
                "doi": p["doi"],
                "citation_count": p["citation_count"],
                "abstract_excerpt": (p.get("abstract") or "Abstract not provided by source")[:400],
                "original_url": p["original_url"],
            }
            for p in papers
        ]

        ai_comparison = None
        provider = "extractive_local_fallback"
        if len(papers) >= 2:
            system_prompt = (
                "Compare the provided research papers across objectives, methodology, dataset/setup, results, and limitations. "
                "Explicitly separate 'Extracted Facts' from 'AI Interpretation'."
            )
            prompt = "\n\n".join(
                f"Paper {i+1}: {p['title']}\nType: {p['publication_type']}\nAbstract: {p.get('abstract') or 'N/A'}\nURL: {p['original_url']}"
                for i, p in enumerate(papers)
            )
            ai_comparison, provider = await self._call_llm(system_prompt, prompt)

        return {
            "extracted_facts": extracted_matrix,
            "ai_interpretation": ai_comparison or "Configure AI_PROVIDER in backend .env for AI-assisted side-by-side comparison.",
            "provider": provider,
        }
