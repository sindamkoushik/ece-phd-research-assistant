package com.ecephd.researchassistant.ui.screens

import android.content.Intent
import android.provider.CalendarContract
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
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
fun ConferencesScreen(viewModel: MainViewModel) {
    val state by viewModel.uiState.collectAsState()
    val ctx = LocalContext.current
    var selectedRegion by remember { mutableStateOf<String?>(null) }
    val regions = listOf(null to "All", "India" to "India", "USA" to "USA", "Europe" to "Europe", "Asia" to "Asia", "Online" to "Online", "Hybrid" to "Hybrid")

    LaunchedEffect(Unit) { viewModel.loadConferences(null) }

    Scaffold(topBar = { TopAppBar(title = { Text("Conferences & Calls for Papers") }) }) { padding ->
        Column(modifier = Modifier.fillMaxSize().padding(padding)) {
            LazyRow(contentPadding = PaddingValues(horizontal = 12.dp, vertical = 6.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                items(regions) { (code, label) ->
                    FilterChip(
                        selected = selectedRegion == code,
                        onClick = { selectedRegion = code; viewModel.loadConferences(code) },
                        label = { Text(label) }
                    )
                }
            }
            LazyColumn(contentPadding = PaddingValues(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                if (state.conferences.isEmpty()) {
                    item { Text("No conferences indexed yet. Official conference feeds sync via the backend.") }
                } else {
                    items(state.conferences) { conf ->
                        ElevatedCard(modifier = Modifier.fillMaxWidth()) {
                            Column(modifier = Modifier.padding(14.dp)) {
                                Row(horizontalArrangement = Arrangement.SpaceBetween, modifier = Modifier.fillMaxWidth()) {
                                    AssistChip(onClick = {}, label = { Text(conf.deadlineStatus) })
                                    conf.daysRemaining?.let { days ->
                                        Text(if (days >= 0) "$days days left" else "Expired", style = MaterialTheme.typography.labelMedium)
                                    }
                                }
                                Text(conf.name, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                                Text("${conf.organizer ?: "Organizer"} • ${conf.location ?: conf.region ?: "TBA"}", style = MaterialTheme.typography.bodySmall)
                                Text("Paper Deadline: ${conf.fullPaperDeadline ?: "Check official site"}", style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.primary)
                                Row(horizontalArrangement = Arrangement.End, modifier = Modifier.fillMaxWidth()) {
                                    TextButton(onClick = {
                                        val calIntent = Intent(Intent.ACTION_INSERT).apply {
                                            data = CalendarContract.Events.CONTENT_URI
                                            putExtra(CalendarContract.Events.TITLE, "${conf.name} Paper Deadline")
                                            putExtra(CalendarContract.Events.DESCRIPTION, "Official site: ${conf.officialUrl}")
                                        }
                                        runCatching { ctx.startActivity(calIntent) }
                                    }) { Text("Add to Calendar") }
                                    TextButton(onClick = { openExternalUrl(ctx, conf.officialUrl) }) { Text("Official Site") }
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
fun OpportunitiesScreen(viewModel: MainViewModel) {
    val state by viewModel.uiState.collectAsState()
    val ctx = LocalContext.current
    var countryFilter by remember { mutableStateOf<String?>("India") }

    LaunchedEffect(countryFilter) { viewModel.loadFellowships(countryFilter) }

    Scaffold(topBar = { TopAppBar(title = { Text("PhD Fellowships & Research Funding") }) }) { padding ->
        Column(modifier = Modifier.fillMaxSize().padding(padding)) {
            Row(modifier = Modifier.padding(horizontal = 14.dp, vertical = 6.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                FilterChip(selected = countryFilter == "India", onClick = { countryFilter = "India" }, label = { Text("India (ANRF/DST/MeitY/CSIR/IIT)") })
                FilterChip(selected = countryFilter == null, onClick = { countryFilter = null }, label = { Text("All Countries") })
            }
            LazyColumn(contentPadding = PaddingValues(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                if (state.fellowships.isEmpty()) {
                    item { Text("No official fellowship notifications currently indexed. Verify official agency feeds in backend Admin Panel.") }
                } else {
                    items(state.fellowships) { item ->
                        ElevatedCard(modifier = Modifier.fillMaxWidth()) {
                            Column(modifier = Modifier.padding(14.dp)) {
                                Text(item.organization, style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.primary)
                                Text(item.title, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                                Text("Type: ${item.opportunityType} • Closing: ${item.closingDate ?: "See notification"}", style = MaterialTheme.typography.bodySmall)
                                item.stipendDetails?.let { Text("Stipend/Salary: $it", style = MaterialTheme.typography.bodySmall) }
                                Row(horizontalArrangement = Arrangement.End, modifier = Modifier.fillMaxWidth()) {
                                    TextButton(onClick = { openExternalUrl(ctx, item.notificationUrl) }) { Text("Official Notification") }
                                    item.applicationUrl?.let { url ->
                                        TextButton(onClick = { openExternalUrl(ctx, url) }) { Text("Apply") }
                                    }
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
fun PatentsScreen(viewModel: MainViewModel) {
    val state by viewModel.uiState.collectAsState()
    val ctx = LocalContext.current
    var query by remember { mutableStateOf("") }

    LaunchedEffect(Unit) { viewModel.loadPatents(null) }

    Scaffold(topBar = { TopAppBar(title = { Text("ECE Patent & Innovation Tracker") }) }) { padding ->
        Column(modifier = Modifier.fillMaxSize().padding(padding).padding(14.dp)) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(value = query, onValueChange = { query = it }, label = { Text("Search VLSI, Antenna, 6G patents...") }, modifier = Modifier.weight(1f))
                Button(onClick = { viewModel.loadPatents(query.ifBlank { null }) }, modifier = Modifier.padding(top = 8.dp)) { Text("Find") }
            }
            Spacer(Modifier.height(10.dp))
            LazyColumn(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                if (state.patents.isEmpty()) {
                    item { Text("No patents indexed yet. Configure a permitted patent source in backend .env.") }
                } else {
                    items(state.patents) { p ->
                        ElevatedCard(modifier = Modifier.fillMaxWidth()) {
                            Column(modifier = Modifier.padding(14.dp)) {
                                AssistChip(onClick = {}, label = { Text(p.patentStatus.replace("_", " ")) })
                                Text(p.title, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                                Text("No: ${p.patentNumber} • Applicant: ${p.applicant ?: "N/A"}", style = MaterialTheme.typography.bodySmall)
                                TextButton(onClick = { openExternalUrl(ctx, p.originalUrl) }) { Text("View Patent Record") }
                            }
                        }
                    }
                }
            }
        }
    }
}
