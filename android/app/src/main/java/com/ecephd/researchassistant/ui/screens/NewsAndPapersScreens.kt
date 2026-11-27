package com.ecephd.researchassistant.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.ecephd.researchassistant.data.model.EceConstants
import com.ecephd.researchassistant.ui.components.ArticleCard
import com.ecephd.researchassistant.ui.components.PaperCard
import com.ecephd.researchassistant.ui.viewmodel.MainViewModel

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun NewsScreen(
    viewModel: MainViewModel,
    initialCategory: String? = null
) {
    val state by viewModel.uiState.collectAsState()
    val bookmarks by viewModel.bookmarks.collectAsState()
    var activeCategory by remember { mutableStateOf(initialCategory) }

    LaunchedEffect(initialCategory) {
        viewModel.loadNewsByCategory(initialCategory)
    }

    Scaffold(topBar = { TopAppBar(title = { Text("ECE Technical News & Bulletins") }) }) { padding ->
        Column(modifier = Modifier.fillMaxSize().padding(padding)) {
            LazyRow(
                contentPadding = PaddingValues(horizontal = 12.dp, vertical = 8.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                item {
                    FilterChip(
                        selected = activeCategory == null,
                        onClick = { activeCategory = null; viewModel.loadNewsByCategory(null) },
                        label = { Text("All") }
                    )
                }
                items(EceConstants.NEWS_SUBJECTS) { (id, label) ->
                    FilterChip(
                        selected = activeCategory == id,
                        onClick = { activeCategory = id; viewModel.loadNewsByCategory(id) },
                        label = { Text(label) }
                    )
                }
            }
            LazyColumn(
                contentPadding = PaddingValues(14.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                if (state.newsItems.isEmpty()) {
                    item { Text("No articles retrieved for this category yet. Trigger a backend source sync.") }
                } else {
                    items(state.newsItems) { article ->
                        ArticleCard(
                            article = article,
                            isBookmarked = bookmarks.any { it.id == article.id },
                            onToggleBookmark = {
                                viewModel.toggleBookmark("NEWS", article.id, article.title, article.sourceName, article.originalUrl)
                            }
                        )
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ResearchPapersScreen(viewModel: MainViewModel) {
    val state by viewModel.uiState.collectAsState()
    val bookmarks by viewModel.bookmarks.collectAsState()
    var query by remember { mutableStateOf("") }
    var pubFilter by remember { mutableStateOf<String?>(null) }

    Scaffold(topBar = { TopAppBar(title = { Text("Latest Research Papers") }) }) { padding ->
        Column(modifier = Modifier.fillMaxSize().padding(padding).padding(horizontal = 14.dp)) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(
                    value = query,
                    onValueChange = { query = it },
                    label = { Text("Filter by keyword, author, or topic") },
                    modifier = Modifier.weight(1f),
                    singleLine = true
                )
                Button(
                    onClick = { viewModel.loadPapers(keyword = query.ifBlank { null }, pubType = pubFilter) },
                    modifier = Modifier.padding(top = 8.dp)
                ) { Text("Go") }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.padding(vertical = 8.dp)) {
                listOf(null to "All", "PEER_REVIEWED" to "Peer-Reviewed", "PREPRINT" to "Preprints").forEach { (code, label) ->
                    FilterChip(
                        selected = pubFilter == code,
                        onClick = {
                            pubFilter = code
                            viewModel.loadPapers(keyword = query.ifBlank { null }, pubType = code)
                        },
                        label = { Text(label) }
                    )
                }
            }
            LazyColumn(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                if (state.papers.isEmpty()) {
                    item {
                        Text(
                            "No papers match the current filter. Sync arXiv, OpenAlex, Crossref, or Semantic Scholar on the backend.",
                            style = MaterialTheme.typography.bodyMedium,
                            fontWeight = FontWeight.Normal
                        )
                    }
                } else {
                    items(state.papers) { paper ->
                        PaperCard(
                            paper = paper,
                            isBookmarked = bookmarks.any { it.id == paper.id },
                            onToggleBookmark = {
                                viewModel.toggleBookmark("PAPER", paper.id, paper.title, paper.authors.joinToString(", "), paper.originalUrl)
                            }
                        )
                    }
                }
            }
        }
    }
}
