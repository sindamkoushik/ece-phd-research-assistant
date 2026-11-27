package com.ecephd.researchassistant.ui.screens

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.ecephd.researchassistant.data.local.UserSettings
import com.ecephd.researchassistant.data.repository.NetworkState
import com.ecephd.researchassistant.ui.components.ArticleCard
import com.ecephd.researchassistant.ui.components.PaperCard
import com.ecephd.researchassistant.ui.components.StatusBanner
import com.ecephd.researchassistant.ui.viewmodel.MainViewModel
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun DashboardScreen(
    viewModel: MainViewModel,
    onNavigate: (String) -> Unit
) {
    val state by viewModel.uiState.collectAsState()
    val settings by viewModel.settings.collectAsState()
    val bookmarks by viewModel.bookmarks.collectAsState()
    val cachedArticles by viewModel.cachedArticles.collectAsState()
    val todayLabel = remember { SimpleDateFormat("EEE, dd MMM yyyy", Locale.getDefault()).format(Date()) }

    val quickModules = listOf(
        "Daily Digest" to "digest",
        "AI Assistant" to "ai_assistant",
        "Gap Finder" to "gap_finder",
        "ECE News" to "news",
        "IEEE Updates" to "news_ieee",
        "Semiconductors" to "news_semi",
        "Govt Notices" to "news_govt",
        "Patents" to "patents",
        "Researchers" to "researchers",
        "My Library" to "library"
    )

    Scaffold(
        topBar = {
            TopAppBar(
                title = {
                    Column {
                        Text("ECE PhD Research Assistant", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                        Text(
                            "$todayLabel • ${state.networkState.name} • Synced: ${settings.lastSyncTimestamp}",
                            style = MaterialTheme.typography.labelSmall
                        )
                    }
                },
                actions = {
                    IconButton(onClick = { onNavigate("search") }) { Icon(Icons.Default.Search, "Search") }
                    IconButton(onClick = { viewModel.refreshAll(forceOnCellular = true) }) { Icon(Icons.Default.Refresh, "Refresh") }
                }
            )
        }
    ) { padding ->
        LazyColumn(
            modifier = Modifier.fillMaxSize().padding(padding),
            contentPadding = PaddingValues(14.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            state.statusBanner?.let { banner ->
                item { StatusBanner(banner, isOffline = state.networkState == NetworkState.OFFLINE) }
            }

            if (state.isLoading) {
                item { LinearProgressIndicator(modifier = Modifier.fillMaxWidth()) }
            }

            item {
                Text("Research Hub", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold)
                Spacer(Modifier.height(6.dp))
                LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    items(quickModules) { (label, route) ->
                        FilledTonalButton(onClick = { onNavigate(route) }) { Text(label) }
                    }
                }
            }

            item {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text("Latest Research Papers", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                    TextButton(onClick = { onNavigate("research") }) { Text("See All") }
                }
            }
            if (state.papers.isEmpty()) {
                item {
                    OutlinedCard(modifier = Modifier.fillMaxWidth()) {
                        Text(
                            "No live papers loaded yet. Configure your backend URL in Profile -> Settings and tap Refresh.",
                            modifier = Modifier.padding(14.dp),
                            style = MaterialTheme.typography.bodySmall
                        )
                    }
                }
            } else {
                items(state.papers.take(3)) { paper ->
                    PaperCard(
                        paper = paper,
                        isBookmarked = bookmarks.any { it.id == paper.id },
                        onToggleBookmark = {
                            viewModel.toggleBookmark("PAPER", paper.id, paper.title, paper.authors.joinToString(", "), paper.originalUrl)
                        }
                    )
                }
            }

            item {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text("Today's ECE Technical News", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                    TextButton(onClick = { onNavigate("news") }) { Text("Categories") }
                }
            }

            if (state.newsItems.isNotEmpty()) {
                items(state.newsItems.take(5)) { article ->
                    ArticleCard(
                        article = article,
                        isBookmarked = bookmarks.any { it.id == article.id },
                        onToggleBookmark = {
                            viewModel.toggleBookmark("NEWS", article.id, article.title, article.sourceName, article.originalUrl)
                        }
                    )
                }
            } else if (cachedArticles.isNotEmpty()) {
                item {
                    Text("Cached Offline Articles", style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.primary)
                }
                items(cachedArticles.take(5)) { cached ->
                    ElevatedCard(modifier = Modifier.fillMaxWidth().clickable {}) {
                        Column(modifier = Modifier.padding(12.dp)) {
                            Text(cached.title, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
                            Text("Cached from ${cached.sourceName} • ${cached.retrievedAt.take(16)}", style = MaterialTheme.typography.labelSmall)
                        }
                    }
                }
            }
        }
    }
}
