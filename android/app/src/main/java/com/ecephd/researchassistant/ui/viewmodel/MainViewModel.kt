package com.ecephd.researchassistant.ui.viewmodel

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.ecephd.researchassistant.EcePhdApp
import com.ecephd.researchassistant.data.local.*
import com.ecephd.researchassistant.data.model.*
import com.ecephd.researchassistant.data.repository.NetworkState
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import java.util.UUID

data class UiState(
    val isLoading: Boolean = false,
    val networkState: NetworkState = NetworkState.OFFLINE,
    val statusBanner: String? = null,
    val dashboard: DashboardResponseDto? = null,
    val newsItems: List<NewsArticleDto> = emptyList(),
    val selectedNewsCategory: String? = null,
    val papers: List<ResearchPaperDto> = emptyList(),
    val conferences: List<ConferenceDto> = emptyList(),
    val fellowships: List<FellowshipDto> = emptyList(),
    val patents: List<PatentDto> = emptyList(),
    val researchers: List<ResearcherDto> = emptyList(),
    val digest: DailyDigestResponseDto? = null,
    val searchResults: SearchResponseDto? = null,
    val assistantResponse: AssistantResponseDto? = null,
    val gapResponse: GapAnalysisResponseDto? = null
)

class MainViewModel(application: Application) : AndroidViewModel(application) {
    private val repo = (application as EcePhdApp).repository

    val settings: StateFlow<UserSettings> = repo.prefs.settingsFlow
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), UserSettings())

    val cachedArticles: StateFlow<List<CachedArticleEntity>> = repo.cachedArticles
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())

    val cachedPapers: StateFlow<List<CachedPaperEntity>> = repo.cachedPapers
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())

    val bookmarks: StateFlow<List<BookmarkEntity>> = repo.bookmarks
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())

    val notes: StateFlow<List<ResearchNoteEntity>> = repo.notes
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())

    private val _uiState = MutableStateFlow(UiState())
    val uiState: StateFlow<UiState> = _uiState.asStateFlow()

    init {
        refreshAll()
    }

    fun refreshAll(forceOnCellular: Boolean = false) {
        viewModelScope.launch {
            val net = repo.detectNetworkState()
            _uiState.update { it.copy(isLoading = true, networkState = net, statusBanner = null) }
            val result = repo.refreshDashboard(forceOnCellular = forceOnCellular)
            result.onSuccess { dash ->
                _uiState.update {
                    it.copy(
                        isLoading = false,
                        dashboard = dash,
                        newsItems = dash.sections.todaysEceNews,
                        papers = dash.sections.latestResearchPapers,
                        conferences = dash.sections.upcomingConferences,
                        fellowships = dash.sections.phdFellowships,
                        patents = dash.sections.patentUpdates,
                        statusBanner = if (dash.sourceWarnings.isNotEmpty())
                            "${dash.sourceWarnings.size} source(s) currently degraded or awaiting API keys"
                        else null
                    )
                }
            }.onFailure { err ->
                _uiState.update {
                    it.copy(
                        isLoading = false,
                        statusBanner = err.message ?: "Offline Mode – Showing Previously Retrieved Information"
                    )
                }
            }
        }
    }

    fun loadNewsByCategory(category: String?) {
        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true, selectedNewsCategory = category) }
            repo.fetchNews(category).onSuccess { res ->
                _uiState.update { it.copy(isLoading = false, newsItems = res.items) }
            }.onFailure { err ->
                _uiState.update { it.copy(isLoading = false, statusBanner = err.message) }
            }
        }
    }

    fun loadPapers(keyword: String? = null, pubType: String? = null) {
        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true) }
            repo.fetchPapers(keyword = keyword, pubType = pubType).onSuccess { res ->
                _uiState.update { it.copy(isLoading = false, papers = res.items) }
            }.onFailure { err ->
                _uiState.update { it.copy(isLoading = false, statusBanner = err.message) }
            }
        }
    }

    fun loadConferences(region: String? = null) {
        viewModelScope.launch {
            repo.fetchConferences(region = region).onSuccess { res ->
                _uiState.update { it.copy(conferences = res.items) }
            }
        }
    }

    fun loadFellowships(country: String? = "India") {
        viewModelScope.launch {
            repo.fetchFellowships(country = country).onSuccess { res ->
                _uiState.update { it.copy(fellowships = res.items) }
            }
        }
    }

    fun loadPatents(keyword: String? = null) {
        viewModelScope.launch {
            repo.fetchPatents(keyword = keyword).onSuccess { res ->
                _uiState.update { it.copy(patents = res.items) }
            }
        }
    }

    fun loadResearchers(query: String? = null) {
        viewModelScope.launch {
            repo.fetchResearchers(query = query).onSuccess { res ->
                _uiState.update { it.copy(researchers = res.items) }
            }
        }
    }

    fun loadDailyDigest(type: String = "MORNING") {
        viewModelScope.launch {
            repo.fetchDailyDigest(type).onSuccess { res ->
                _uiState.update { it.copy(digest = res) }
            }
        }
    }

    fun runSearch(query: String) {
        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true) }
            repo.universalSearch(query).onSuccess { res ->
                _uiState.update { it.copy(isLoading = false, searchResults = res) }
            }.onFailure { err ->
                _uiState.update { it.copy(isLoading = false, statusBanner = err.message) }
            }
        }
    }

    fun askAi(question: String, mode: String = "general") {
        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true) }
            repo.askAiAssistant(question, mode).onSuccess { res ->
                _uiState.update { it.copy(isLoading = false, assistantResponse = res) }
            }.onFailure { err ->
                _uiState.update { it.copy(isLoading = false, statusBanner = err.message) }
            }
        }
    }

    fun runGapFinder(area: String, topic: String, keywordsCsv: String) {
        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true) }
            val kws = keywordsCsv.split(",").map { it.trim() }.filter { it.isNotEmpty() }
            repo.runGapAnalysis(area, topic, kws).onSuccess { res ->
                _uiState.update { it.copy(isLoading = false, gapResponse = res) }
            }.onFailure { err ->
                _uiState.update { it.copy(isLoading = false, statusBanner = err.message) }
            }
        }
    }

    fun completeOnboarding(areas: Set<String>, keywords: Set<String>, country: String) {
        viewModelScope.launch { repo.prefs.saveOnboarding(areas, keywords, country) }
    }

    fun setDataMode(mode: String) {
        viewModelScope.launch { repo.prefs.updateDataMode(mode) }
    }

    fun setThemeMode(mode: String) {
        viewModelScope.launch { repo.prefs.updateThemeMode(mode) }
    }

    fun setBackendUrl(url: String) {
        viewModelScope.launch { repo.prefs.updateBackendUrl(url) }
    }

    fun toggleBookmark(itemType: String, id: String, title: String, subtitle: String, url: String) {
        viewModelScope.launch {
            if (bookmarks.value.any { it.id == id }) repo.removeBookmark(id)
            else repo.saveBookmark(itemType, id, title, subtitle, url)
        }
    }

    fun addNote(title: String, content: String, folder: String = "General") {
        viewModelScope.launch {
            repo.saveNote(UUID.randomUUID().toString(), title, content, folder)
        }
    }

    fun deleteNote(id: String) {
        viewModelScope.launch { repo.deleteNote(id) }
    }
}
