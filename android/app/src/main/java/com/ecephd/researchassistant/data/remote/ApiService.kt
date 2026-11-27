package com.ecephd.researchassistant.data.remote

import com.ecephd.researchassistant.data.model.*
import retrofit2.http.*

interface ApiService {
    @GET("api/v1/dashboard")
    suspend fun getDashboard(
        @Query("user_id") userId: String = "default-scholar",
        @Query("data_mode") dataMode: String = "STANDARD"
    ): DashboardResponseDto

    @GET("api/v1/news")
    suspend fun getNews(
        @Query("category") category: String? = null,
        @Query("keyword") keyword: String? = null,
        @Query("page") page: Int = 1
    ): PaginatedNewsResponse

    @GET("api/v1/research/papers")
    suspend fun getPapers(
        @Query("subject") subject: String? = null,
        @Query("publication_type") publicationType: String? = null,
        @Query("keyword") keyword: String? = null,
        @Query("sort_by") sortBy: String = "date",
        @Query("page") page: Int = 1
    ): PaginatedPapersResponse

    @GET("api/v1/conferences")
    suspend fun getConferences(
        @Query("category") category: String? = null,
        @Query("region") region: String? = null,
        @Query("keyword") keyword: String? = null
    ): PaginatedConferencesResponse

    @GET("api/v1/fellowships")
    suspend fun getFellowships(
        @Query("country") country: String? = "India",
        @Query("organization") organization: String? = null
    ): PaginatedFellowshipsResponse

    @GET("api/v1/patents")
    suspend fun getPatents(
        @Query("keyword") keyword: String? = null
    ): PaginatedPatentsResponse

    @GET("api/v1/researchers")
    suspend fun getResearchers(
        @Query("query") query: String? = null
    ): PaginatedResearchersResponse

    @GET("api/v1/digest/daily")
    suspend fun getDailyDigest(
        @Query("user_id") userId: String = "default-scholar",
        @Query("digest_type") digestType: String = "MORNING"
    ): DailyDigestResponseDto

    @POST("api/v1/search")
    suspend fun search(@Body request: SearchRequestDto): SearchResponseDto

    @POST("api/v1/research/assistant")
    suspend fun askAssistant(@Body request: AssistantRequestDto): AssistantResponseDto

    @POST("api/v1/research/gap-analysis")
    suspend fun analyzeGaps(@Body request: GapAnalysisRequestDto): GapAnalysisResponseDto

    @GET("api/v1/alerts")
    suspend fun getAlerts(@Query("user_id") userId: String = "default-scholar"): AlertListResponseDto

    @POST("api/v1/alerts")
    suspend fun createAlert(@Body request: AlertCreateDto): Map<String, String>

    @DELETE("api/v1/alerts/{id}")
    suspend fun deleteAlert(@Path("id") id: String): Map<String, String>
}
