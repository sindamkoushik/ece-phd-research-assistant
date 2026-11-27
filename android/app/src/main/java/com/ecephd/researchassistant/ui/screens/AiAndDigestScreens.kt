package com.ecephd.researchassistant.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.ecephd.researchassistant.ui.components.openExternalUrl
import com.ecephd.researchassistant.ui.viewmodel.MainViewModel

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AiAssistantScreen(viewModel: MainViewModel) {
    val state by viewModel.uiState.collectAsState()
    val ctx = LocalContext.current
    var prompt by remember { mutableStateOf("") }

    Scaffold(topBar = { TopAppBar(title = { Text("AI Research Assistant") }) }) { padding ->
        LazyColumn(
            modifier = Modifier.fillMaxSize().padding(padding).padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            item {
                OutlinedTextField(
                    value = prompt,
                    onValueChange = { prompt = it },
                    label = { Text("Ask about 6G, FinFET vs GAAFET, literature review, or paper summary") },
                    modifier = Modifier.fillMaxWidth(),
                    minLines = 3
                )
                Spacer(Modifier.height(8.dp))
                Button(onClick = { if (prompt.isNotBlank()) viewModel.askAi(prompt) }, modifier = Modifier.fillMaxWidth()) {
                    Text("Ask Grounded AI Assistant")
                }
            }
            state.assistantResponse?.let { resp ->
                item {
                    ElevatedCard(modifier = Modifier.fillMaxWidth()) {
                        Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            Text("Provider: ${resp.provider}", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.primary)
                            Text(resp.answer, style = MaterialTheme.typography.bodyMedium)
                            Text(resp.disclaimer, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                    }
                }
                items(resp.references) { ref ->
                    OutlinedCard(modifier = Modifier.fillMaxWidth()) {
                        Column(modifier = Modifier.padding(12.dp)) {
                            Text(ref.title, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
                            TextButton(onClick = { openExternalUrl(ctx, ref.originalUrl) }) { Text("Open Reference") }
                        }
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun GapFinderScreen(viewModel: MainViewModel) {
    val state by viewModel.uiState.collectAsState()
    val ctx = LocalContext.current
    var area by remember { mutableStateOf("Antenna Engineering") }
    var topic by remember { mutableStateOf("Compact MIMO antenna for 5G and 6G") }
    var keywords by remember { mutableStateOf("MIMO, 6G, Metamaterial, Isolation") }

    Scaffold(topBar = { TopAppBar(title = { Text("AI Research Gap Finder") }) }) { padding ->
        LazyColumn(
            modifier = Modifier.fillMaxSize().padding(padding).padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            item {
                OutlinedTextField(value = area, onValueChange = { area = it }, label = { Text("Research Area") }, modifier = Modifier.fillMaxWidth())
                Spacer(Modifier.height(6.dp))
                OutlinedTextField(value = topic, onValueChange = { topic = it }, label = { Text("Research Topic") }, modifier = Modifier.fillMaxWidth())
                Spacer(Modifier.height(6.dp))
                OutlinedTextField(value = keywords, onValueChange = { keywords = it }, label = { Text("Keywords (comma-separated)") }, modifier = Modifier.fillMaxWidth())
                Spacer(Modifier.height(8.dp))
                Button(onClick = { viewModel.runGapFinder(area, topic, keywords) }, modifier = Modifier.fillMaxWidth()) {
                    Text("Analyze Potential Research Gaps")
                }
            }
            state.gapResponse?.let { gap ->
                item {
                    ElevatedCard(modifier = Modifier.fillMaxWidth()) {
                        Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            AssistChip(onClick = {}, label = { Text(gap.label) })
                            Text("Papers Analyzed: ${gap.papersAnalyzedCount}", style = MaterialTheme.typography.labelMedium)
                            if (gap.establishedTrends.isNotEmpty()) {
                                Text("Recurring Terms: ${gap.establishedTrends.joinToString(", ")}", style = MaterialTheme.typography.bodySmall)
                            }
                            Text(gap.aiGapSynthesis, style = MaterialTheme.typography.bodyMedium)
                            Text("Limitations: ${gap.analysisLimitations}", style = MaterialTheme.typography.labelSmall)
                        }
                    }
                }
                items(gap.supportingReferences) { ref ->
                    OutlinedCard(modifier = Modifier.fillMaxWidth()) {
                        Column(modifier = Modifier.padding(12.dp)) {
                            Text(ref.title, style = MaterialTheme.typography.titleSmall)
                            TextButton(onClick = { openExternalUrl(ctx, ref.originalUrl) }) { Text("Supporting Paper") }
                        }
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun DailyDigestScreen(viewModel: MainViewModel) {
    val state by viewModel.uiState.collectAsState()
    LaunchedEffect(Unit) { viewModel.loadDailyDigest("MORNING") }

    Scaffold(topBar = { TopAppBar(title = { Text("Daily ECE Research Digest") }) }) { padding ->
        Column(modifier = Modifier.fillMaxSize().padding(padding).padding(14.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                listOf("MORNING", "EVENING", "WEEKLY").forEach { mode ->
                    FilledTonalButton(onClick = { viewModel.loadDailyDigest(mode) }) { Text(mode) }
                }
            }
            state.digest?.let { d ->
                ElevatedCard(modifier = Modifier.fillMaxWidth()) {
                    Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        Text("${d.digestType} Digest • ${d.digestDate}", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                        Text("New Unseen Items: ${d.totalNewItems}", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)
                        Text(d.statusMessage, style = MaterialTheme.typography.bodyMedium)
                        Text("Generated: ${d.generatedAt}", style = MaterialTheme.typography.labelSmall)
                    }
                }
            } ?: Text("Tap Morning, Evening, or Weekly to compile genuinely new unseen ECE developments.")
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ResearchersScreen(viewModel: MainViewModel) {
    val state by viewModel.uiState.collectAsState()
    val ctx = LocalContext.current
    var query by remember { mutableStateOf("") }

    Scaffold(topBar = { TopAppBar(title = { Text("Citation & Researcher Tracker") }) }) { padding ->
        Column(modifier = Modifier.fillMaxSize().padding(padding).padding(14.dp)) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(value = query, onValueChange = { query = it }, label = { Text("Search name, institution, or ORCID") }, modifier = Modifier.weight(1f))
                Button(onClick = { viewModel.loadResearchers(query.ifBlank { null }) }, modifier = Modifier.padding(top = 8.dp)) { Text("Search") }
            }
            Spacer(Modifier.height(10.dp))
            LazyColumn(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                if (state.researchers.isEmpty()) {
                    item { Text("No researchers indexed yet. Metrics are strictly attributed to their original source (OpenAlex/Semantic Scholar).") }
                } else {
                    items(state.researchers) { r ->
                        ElevatedCard(modifier = Modifier.fillMaxWidth()) {
                            Column(modifier = Modifier.padding(14.dp)) {
                                Text(r.name, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                                Text(r.affiliation ?: "Affiliation N/A", style = MaterialTheme.typography.bodySmall)
                                Text(
                                    "Citations: ${r.citationCount ?: "N/A"} • h-index: ${r.hIndex ?: "N/A"} (${r.metricsSource ?: "Source N/A"})",
                                    style = MaterialTheme.typography.labelSmall
                                )
                                r.profileUrl?.let { url -> TextButton(onClick = { openExternalUrl(ctx, url) }) { Text("Research Profile") } }
                            }
                        }
                    }
                }
            }
        }
    }
}
