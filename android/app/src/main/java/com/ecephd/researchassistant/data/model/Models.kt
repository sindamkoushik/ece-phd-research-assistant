package com.ecephd.researchassistant.data.model

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
data class NewsArticleDto(
    val id: String,
    val title: String,
    val summary: String? = null,
    val category: String,
    @SerialName("source_name") val sourceName: String,
    @SerialName("original_url") val originalUrl: String,
    @SerialName("published_at") val publishedAt: String? = null,
    @SerialName("retrieved_at") val retrievedAt: String = "",
    @SerialName("is_breaking") val isBreaking: Boolean = false,
    @SerialName("verification_status") val verificationStatus: String? = null,
    val country: String? = null,
    @SerialName("company_or_agency") val companyOrAgency: String? = null
)

@Serializable
data class ResearchPaperDto(
    val id: String,
    val title: String,
    val authors: List<String> = emptyList(),
    val affiliations: List<String> = emptyList(),
    val abstract: String? = null,
    @SerialName("journal_name") val journalName: String? = null,
    @SerialName("conference_name") val conferenceName: String? = null,
    val doi: String? = null,
    @SerialName("publication_type") val publicationType: String = "PREPRINT",
    @SerialName("published_at") val publishedAt: String? = null,
    @SerialName("submitted_at") val submittedAt: String? = null,
    @SerialName("retrieved_at") val retrievedAt: String = "",
    @SerialName("citation_count") val citationCount: Int? = null,
    @SerialName("citation_source") val citationSource: String? = null,
    val publisher: String? = null,
    @SerialName("subject_area") val subjectArea: String? = null,
    @SerialName("original_url") val originalUrl: String,
    @SerialName("pdf_url") val pdfUrl: String? = null,
    val bibtex: String? = null
)

@Serializable
data class ConferenceDto(
    val id: String,
    val name: String,
    val organizer: String? = null,
    val category: String,
    @SerialName("technical_scope") val technicalScope: String? = null,
    val location: String? = null,
    val region: String? = null,
    @SerialName("start_date") val startDate: String? = null,
    @SerialName("end_date") val endDate: String? = null,
    @SerialName("abstract_deadline") val abstractDeadline: String? = null,
    @SerialName("full_paper_deadline") val fullPaperDeadline: String? = null,
    @SerialName("official_url") val officialUrl: String,
    @SerialName("deadline_status") val deadlineStatus: String = "UNKNOWN",
    @SerialName("days_remaining") val daysRemaining: Int? = null
)

@Serializable
data class FellowshipDto(
    val id: String,
    val organization: String,
    val title: String,
    @SerialName("opportunity_type") val opportunityType: String,
    val eligibility: String? = null,
    val qualifications: String? = null,
    val specialization: String? = null,
    @SerialName("stipend_details") val stipendDetails: String? = null,
    @SerialName("closing_date") val closingDate: String? = null,
    @SerialName("notification_url") val notificationUrl: String,
    @SerialName("application_url") val applicationUrl: String? = null,
    val country: String = "India",
    @SerialName("deadline_status") val deadlineStatus: String = "UNKNOWN",
    @SerialName("days_remaining") val daysRemaining: Int? = null
)

@Serializable
data class PatentDto(
    val id: String,
    @SerialName("patent_number") val patentNumber: String,
    val title: String,
    val inventors: List<String> = emptyList(),
    val applicant: String? = null,
    @SerialName("filing_date") val filingDate: String? = null,
    @SerialName("publication_date") val publicationDate: String? = null,
    val abstract: String? = null,
    val classification: String? = null,
    @SerialName("patent_status") val patentStatus: String = "PUBLISHED_APPLICATION",
    @SerialName("original_url") val originalUrl: String
)

@Serializable
data class ResearcherDto(
    val id: String,
    val name: String,
    val affiliation: String? = null,
    val specialization: String? = null,
    val orcid: String? = null,
    @SerialName("citation_count") val citationCount: Int? = null,
    @SerialName("h_index") val hIndex: Int? = null,
    @SerialName("metrics_source") val metricsSource: String? = null,
    @SerialName("profile_url") val profileUrl: String? = null
)

@Serializable
data class SourceWarningDto(
    val id: Int,
    val name: String,
    val category: String,
    val status: String,
    @SerialName("last_success_at") val lastSuccessAt: String? = null,
    @SerialName("last_error") val lastError: String? = null
)

@Serializable
data class DashboardSectionsDto(
    @SerialName("todays_ece_news") val todaysEceNews: List<NewsArticleDto> = emptyList(),
    @SerialName("latest_research_papers") val latestResearchPapers: List<ResearchPaperDto> = emptyList(),
    @SerialName("breaking_updates") val breakingUpdates: List<NewsArticleDto> = emptyList(),
    @SerialName("ieee_updates") val ieeeUpdates: List<NewsArticleDto> = emptyList(),
    @SerialName("semiconductor_news") val semiconductorNews: List<NewsArticleDto> = emptyList(),
    @SerialName("upcoming_conferences") val upcomingConferences: List<ConferenceDto> = emptyList(),
    @SerialName("phd_fellowships") val phdFellowships: List<FellowshipDto> = emptyList(),
    @SerialName("patent_updates") val patentUpdates: List<PatentDto> = emptyList(),
    @SerialName("government_notifications") val governmentNotifications: List<NewsArticleDto> = emptyList()
)

@Serializable
data class DashboardResponseDto(
    @SerialName("server_time") val serverTime: String,
    @SerialName("last_successful_sync") val lastSuccessfulSync: String? = null,
    @SerialName("data_mode") val dataMode: String = "STANDARD",
    @SerialName("source_warnings") val sourceWarnings: List<SourceWarningDto> = emptyList(),
    val sections: DashboardSectionsDto = DashboardSectionsDto()
)

@Serializable
data class PaginatedNewsResponse(val page: Int, val total: Int, val items: List<NewsArticleDto>)

@Serializable
data class PaginatedPapersResponse(val page: Int, val total: Int, val items: List<ResearchPaperDto>)

@Serializable
data class PaginatedConferencesResponse(val page: Int, val total: Int, val items: List<ConferenceDto>)

@Serializable
data class PaginatedFellowshipsResponse(val page: Int, val total: Int, val items: List<FellowshipDto>)

@Serializable
data class PaginatedPatentsResponse(val page: Int, val total: Int, val items: List<PatentDto>)

@Serializable
data class PaginatedResearchersResponse(val page: Int, val total: Int, val items: List<ResearcherDto>)

@Serializable
data class SearchRequestDto(
    val query: String,
    val categories: List<String> = emptyList(),
    @SerialName("sort_by") val sortBy: String = "date",
    val page: Int = 1,
    @SerialName("page_size") val pageSize: Int = 20
)

@Serializable
data class SearchResultItemDto(
    val type: String,
    val id: String,
    val title: String,
    val snippet: String? = null,
    val category: String? = null,
    val source: String? = null,
    val date: String? = null,
    @SerialName("original_url") val originalUrl: String
)

@Serializable
data class SearchResponseDto(
    val query: String,
    val total: Int,
    val message: String? = null,
    val items: List<SearchResultItemDto> = emptyList()
)

@Serializable
data class AssistantRequestDto(
    val question: String,
    val mode: String = "general"
)

@Serializable
data class ReferenceItemDto(
    val id: String,
    val title: String,
    val authors: List<String> = emptyList(),
    val doi: String? = null,
    @SerialName("publication_type") val publicationType: String? = null,
    @SerialName("original_url") val originalUrl: String
)

@Serializable
data class AssistantResponseDto(
    val answer: String,
    val mode: String,
    val provider: String,
    @SerialName("ai_configured") val aiConfigured: Boolean,
    val references: List<ReferenceItemDto> = emptyList(),
    val disclaimer: String
)

@Serializable
data class GapAnalysisRequestDto(
    @SerialName("research_area") val researchArea: String,
    val topic: String,
    val keywords: List<String> = emptyList(),
    val objectives: String? = null,
    @SerialName("time_range_days") val timeRangeDays: Int = 365
)

@Serializable
data class GapAnalysisResponseDto(
    val label: String,
    @SerialName("research_area") val researchArea: String,
    val topic: String,
    @SerialName("papers_analyzed_count") val papersAnalyzedCount: Int,
    @SerialName("established_trends") val establishedTrends: List<String> = emptyList(),
    @SerialName("frequently_used_methodologies") val frequentlyUsedMethodologies: List<String> = emptyList(),
    @SerialName("reported_limitations_extracted") val reportedLimitations: List<String> = emptyList(),
    @SerialName("ai_gap_synthesis") val aiGapSynthesis: String,
    @SerialName("suggested_research_questions") val suggestedResearchQuestions: List<String> = emptyList(),
    @SerialName("supporting_references") val supportingReferences: List<ReferenceItemDto> = emptyList(),
    @SerialName("analysis_limitations") val analysisLimitations: String
)

@Serializable
data class DailyDigestResponseDto(
    @SerialName("digest_date") val digestDate: String,
    @SerialName("digest_type") val digestType: String,
    @SerialName("generated_at") val generatedAt: String,
    @SerialName("total_new_items") val totalNewItems: Int,
    @SerialName("status_message") val statusMessage: String
)

@Serializable
data class AlertCreateDto(
    @SerialName("user_id") val userId: String = "default-scholar",
    @SerialName("alert_name") val alertName: String,
    @SerialName("alert_type") val alertType: String = "KEYWORD",
    @SerialName("query_terms") val queryTerms: String
)

@Serializable
data class AlertDto(
    val id: String,
    @SerialName("alert_name") val alertName: String,
    @SerialName("alert_type") val alertType: String,
    @SerialName("query_terms") val queryTerms: String,
    @SerialName("is_enabled") val isEnabled: Boolean = true
)

@Serializable
data class AlertListResponseDto(val count: Int, val items: List<AlertDto> = emptyList())

object EceConstants {
    val RESEARCH_AREAS = listOf(
        "VLSI Design", "Semiconductor Devices", "Microelectronics", "Nanoelectronics",
        "Digital Electronics", "Analog Electronics", "RF and Microwave Engineering", "Antennas",
        "Wireless Communication", "Optical Communication", "Satellite Communication",
        "Digital Signal Processing", "Image Processing", "Biomedical Signal Processing",
        "Artificial Intelligence", "Machine Learning", "Deep Learning", "Embedded Systems",
        "IoT", "FPGA", "Photonics", "Robotics", "Control Systems", "Power Electronics",
        "Quantum Communication", "Other Interdisciplinary Research"
    )

    val NEWS_SUBJECTS = listOf(
        "vlsi_semiconductor" to "VLSI & Semiconductor",
        "communication_systems" to "Communication Systems",
        "signal_processing" to "Signal Processing",
        "antennas_microwave" to "Antennas & Microwave",
        "embedded_iot" to "Embedded & IoT",
        "optical_photonics" to "Optical & Photonics",
        "ai_in_ece" to "AI in ECE",
        "control_power" to "Control & Power",
        "ieee_updates" to "IEEE Updates",
        "semiconductor_industry" to "Semiconductor Industry",
        "government_notifications" to "Govt Notifications"
    )
}
