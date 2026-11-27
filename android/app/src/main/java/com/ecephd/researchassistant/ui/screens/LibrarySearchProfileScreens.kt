package com.ecephd.researchassistant.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Delete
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
fun LibraryScreen(viewModel: MainViewModel) {
    val bookmarks by viewModel.bookmarks.collectAsState()
    val notes by viewModel.notes.collectAsState()
    val ctx = LocalContext.current
    var noteTitle by remember { mutableStateOf("") }
    var noteBody by remember { mutableStateOf("") }

    Scaffold(topBar = { TopAppBar(title = { Text("Offline Research Library & Notes") }) }) { padding ->
        LazyColumn(
            modifier = Modifier.fillMaxSize().padding(padding).padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            item {
                Text("Add Personal Research Note (Stored Offline in Room DB)", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold)
                Spacer(Modifier.height(6.dp))
                OutlinedTextField(value = noteTitle, onValueChange = { noteTitle = it }, label = { Text("Note Title") }, modifier = Modifier.fillMaxWidth())
                Spacer(Modifier.height(6.dp))
                OutlinedTextField(value = noteBody, onValueChange = { noteBody = it }, label = { Text("Observation / Literature Review Note") }, modifier = Modifier.fillMaxWidth(), minLines = 2)
                Spacer(Modifier.height(6.dp))
                Button(onClick = {
                    if (noteTitle.isNotBlank() && noteBody.isNotBlank()) {
                        viewModel.addNote(noteTitle, noteBody)
                        noteTitle = ""
                        noteBody = ""
                    }
                }) { Text("Save Note Locally") }
            }

            item { Text("Saved Notes (${notes.size})", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold) }
            items(notes) { n ->
                ElevatedCard(modifier = Modifier.fillMaxWidth()) {
                    Row(modifier = Modifier.padding(12.dp), horizontalArrangement = Arrangement.SpaceBetween) {
                        Column(modifier = Modifier.weight(1f)) {
                            Text(n.title, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold)
                            Text(n.content, style = MaterialTheme.typography.bodySmall)
                        }
                        IconButton(onClick = { viewModel.deleteNote(n.id) }) { Icon(Icons.Default.Delete, "Delete note") }
                    }
                }
            }

            item { Text("Saved Bookmarks (${bookmarks.size})", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold) }
            items(bookmarks) { b ->
                ElevatedCard(modifier = Modifier.fillMaxWidth()) {
                    Column(modifier = Modifier.padding(12.dp)) {
                        Text("${b.itemType} • ${b.folderName}", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.primary)
                        Text(b.title, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
                        Row(horizontalArrangement = Arrangement.End, modifier = Modifier.fillMaxWidth()) {
                            TextButton(onClick = { openExternalUrl(ctx, b.originalUrl) }) { Text("Open") }
                            TextButton(onClick = { viewModel.toggleBookmark(b.itemType, b.id, b.title, b.subtitle, b.originalUrl) }) { Text("Remove") }
                        }
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun UniversalSearchScreen(viewModel: MainViewModel) {
    val state by viewModel.uiState.collectAsState()
    val ctx = LocalContext.current
    var query by remember { mutableStateOf("") }

    Scaffold(topBar = { TopAppBar(title = { Text("Universal Research Search") }) }) { padding ->
        Column(modifier = Modifier.fillMaxSize().padding(padding).padding(14.dp)) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(value = query, onValueChange = { query = it }, label = { Text("Search papers, news, conferences, fellowships, patents...") }, modifier = Modifier.weight(1f))
                Button(onClick = { if (query.isNotBlank()) viewModel.runSearch(query) }, modifier = Modifier.padding(top = 8.dp)) { Text("Search") }
            }
            Spacer(Modifier.height(10.dp))
            state.searchResults?.let { res ->
                if (res.items.isEmpty()) {
                    Text(res.message ?: "No matching records found.")
                } else {
                    LazyColumn(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        items(res.items) { item ->
                            ElevatedCard(modifier = Modifier.fillMaxWidth()) {
                                Column(modifier = Modifier.padding(12.dp)) {
                                    Text("${item.type} • ${item.source ?: "Source"}", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.primary)
                                    Text(item.title, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold)
                                    TextButton(onClick = { openExternalUrl(ctx, item.originalUrl) }) { Text("Open Original") }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ProfileAndSettingsScreen(viewModel: MainViewModel) {
    val settings by viewModel.settings.collectAsState()
    var urlInput by remember(settings.backendBaseUrl) { mutableStateOf(settings.backendBaseUrl) }

    Scaffold(topBar = { TopAppBar(title = { Text("Profile, Data Usage & Settings") }) }) { padding ->
        LazyColumn(
            modifier = Modifier.fillMaxSize().padding(padding).padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            item {
                ElevatedCard(modifier = Modifier.fillMaxWidth()) {
                    Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        Text("Research Profile", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                        Text("Country Preference: ${settings.countryPreference}", style = MaterialTheme.typography.bodySmall)
                        Text("Areas: ${settings.researchAreas.joinToString(", ").ifBlank { "Not configured" }}", style = MaterialTheme.typography.bodySmall)
                        Text("Keywords: ${settings.customKeywords.joinToString(", ").ifBlank { "None" }}", style = MaterialTheme.typography.bodySmall)
                    }
                }
            }

            item {
                Text("Mobile Data & Synchronization Mode", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold)
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    listOf("STANDARD" to "Standard", "DATA_SAVER" to "Data Saver", "WIFI_ONLY" to "Wi-Fi Only").forEach { (mode, label) ->
                        FilterChip(
                            selected = settings.dataMode == mode,
                            onClick = { viewModel.setDataMode(mode) },
                            label = { Text(label) }
                        )
                    }
                }
            }

            item {
                Text("Appearance Theme", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold)
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    listOf("SYSTEM" to "System", "LIGHT" to "Light", "DARK" to "Dark").forEach { (mode, label) ->
                        FilterChip(
                            selected = settings.themeMode == mode,
                            onClick = { viewModel.setThemeMode(mode) },
                            label = { Text(label) }
                        )
                    }
                }
            }

            item {
                Text("Backend Server Configuration (HTTPS)", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold)
                OutlinedTextField(
                    value = urlInput,
                    onValueChange = { urlInput = it },
                    label = { Text("Backend Base URL") },
                    modifier = Modifier.fillMaxWidth()
                )
                Spacer(Modifier.height(6.dp))
                Button(onClick = { viewModel.setBackendUrl(urlInput); viewModel.refreshAll(true) }) {
                    Text("Save Backend URL & Sync")
                }
            }

            item {
                OutlinedCard(modifier = Modifier.fillMaxWidth()) {
                    Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        Text("About & Privacy", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold)
                        Text("Package: com.ecephd.researchassistant • Version 1.0.0", style = MaterialTheme.typography.bodySmall)
                        Text("No secret API keys are stored in this APK. All academic APIs, RSS aggregation, and optional AI providers run securely on your configured HTTPS backend.", style = MaterialTheme.typography.bodySmall)
                    }
                }
            }
        }
    }
}
