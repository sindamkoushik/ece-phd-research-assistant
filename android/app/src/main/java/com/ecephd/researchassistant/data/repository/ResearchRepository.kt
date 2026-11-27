package com.ecephd.researchassistant.data.repository

import android.content.Context
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import com.ecephd.researchassistant.data.local.*
import com.ecephd.researchassistant.data.model.*
import com.ecephd.researchassistant.data.remote.NetworkClient
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.first
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

enum class NetworkState { WIFI, CELLULAR, OFFLINE }

class ResearchRepository(
    private val context: Context,
    private val dao: ResearchDao,
    val prefs: PreferencesManager
) {
    val cachedArticles: Flow<List<CachedArticleEntity>> = dao.observeCachedArticles()
    val cachedPapers: Flow<List<CachedPaperEntity>> = dao.observeCachedPapers()
    val bookmarks: Flow<List<BookmarkEntity>> = dao.observeBookmarks()
    val notes: Flow<List<ResearchNoteEntity>> = dao.observeNotes()

    fun detectNetworkState(): NetworkState {
        val cm = context.getSystemService(Context.CONNECTIVITY_SERVICE) as ConnectivityManager
        val network = cm.activeNetwork ?: return NetworkState.OFFLINE
        val caps = cm.getNetworkCapabilities(network) ?: return NetworkState.OFFLINE
        return when {
            caps.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) -> NetworkState.WIFI
            caps.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR) -> NetworkState.CELLULAR
            else -> NetworkState.OFFLINE
        }
    }

    private suspend fun api() = NetworkClient.create(prefs.settingsFlow.first().backendBaseUrl)

    suspend fun refreshDashboard(forceOnCellular: Boolean = false): Result<DashboardResponseDto> {
        val net = detectNetworkState()
        val settings = prefs.settingsFlow.first()
        if (net == NetworkState.OFFLINE) {
            return Result.failure(IllegalStateException("Offline Mode – Showing Previously Retrieved Information"))
        }
        if (settings.dataMode == "WIFI_ONLY" && net == NetworkState.CELLULAR && !forceOnCellular) {
            return Result.failure(IllegalStateException("Wi-Fi Only mode active. Connect to Wi-Fi or override in Settings."))
        }

        return runCatching {
            val response = api().getDashboard(dataMode = settings.dataMode)
            val allNews = response.sections.todaysEceNews + response.sections.ieeeUpdates +
                response.sections.semiconductorNews + response.sections.governmentNotifications
            dao.insertArticles(
                allNews.map {
                    CachedArticleEntity(
                        id = it.id,
                        title = it.title,
                        summary = it.summary,
                        category = it.category,
                        sourceName = it.sourceName,
                        originalUrl = it.originalUrl,
                        publishedAt = it.publishedAt,
                        retrievedAt = it.retrievedAt
                    )
                }
            )
            dao.insertPapers(
                response.sections.latestResearchPapers.map {
                    CachedPaperEntity(
                        id = it.id,
                        title = it.title,
                        authorsJoined = it.authors.joinToString(", "),
                        abstractText = it.abstract,
                        doi = it.doi,
                        publicationType = it.publicationType,
                        publishedAt = it.publishedAt,
                        originalUrl = it.originalUrl,
                        pdfUrl = it.pdfUrl,
                        bibtex = it.bibtex
                    )
                }
            )
            val stamp = SimpleDateFormat("dd MMM yyyy, HH:mm", Locale.getDefault()).format(Date())
            prefs.updateLastSync(stamp)
            response
        }
    }

    suspend fun fetchNews(category: String?, keyword: String? = null) =
        runCatching { api().getNews(category = category, keyword = keyword) }

    suspend fun fetchPapers(subject: String? = null, pubType: String? = null, keyword: String? = null) =
        runCatching { api().getPapers(subject = subject, publicationType = pubType, keyword = keyword) }

    suspend fun fetchConferences(region: String? = null, keyword: String? = null) =
        runCatching { api().getConferences(region = region, keyword = keyword) }

    suspend fun fetchFellowships(country: String? = "India") =
        runCatching { api().getFellowships(country = country) }

    suspend fun fetchPatents(keyword: String? = null) =
        runCatching { api().getPatents(keyword = keyword) }

    suspend fun fetchResearchers(query: String? = null) =
        runCatching { api().getResearchers(query = query) }

    suspend fun fetchDailyDigest(digestType: String = "MORNING") =
        runCatching { api().getDailyDigest(digestType = digestType) }

    suspend fun universalSearch(query: String) =
        runCatching { api().search(SearchRequestDto(query = query)) }

    suspend fun askAiAssistant(question: String, mode: String = "general") =
        runCatching { api().askAssistant(AssistantRequestDto(question = question, mode = mode)) }

    suspend fun runGapAnalysis(area: String, topic: String, keywords: List<String>) =
        runCatching { api().analyzeGaps(GapAnalysisRequestDto(researchArea = area, topic = topic, keywords = keywords)) }

    suspend fun saveBookmark(itemType: String, id: String, title: String, subtitle: String, url: String, folder: String = "General") {
        dao.upsertBookmark(BookmarkEntity(id = id, itemType = itemType, title = title, subtitle = subtitle, originalUrl = url, folderName = folder))
    }

    suspend fun removeBookmark(id: String) = dao.deleteBookmark(id)

    suspend fun saveNote(id: String, title: String, content: String, folder: String = "General", linkedUrl: String? = null) {
        dao.upsertNote(ResearchNoteEntity(id = id, title = title, content = content, folderName = folder, linkedUrl = linkedUrl))
    }

    suspend fun deleteNote(id: String) = dao.deleteNote(id)
}
