package com.ecephd.researchassistant.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.ecephd.researchassistant.data.model.EceConstants

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun OnboardingScreen(
    onComplete: (Set<String>, Set<String>, String) -> Unit
) {
    var selectedAreas by remember { mutableStateOf(setOf("VLSI Design", "Wireless Communication")) }
    var keywordInput by remember { mutableStateOf("Low Power VLSI, FinFET, GAAFET, 6G") }
    var country by remember { mutableStateOf("India") }

    Scaffold(
        bottomBar = {
            Surface(shadowElevation = 8.dp) {
                Button(
                    onClick = {
                        val kws = keywordInput.split(",").map { it.trim() }.filter { it.isNotEmpty() }.toSet()
                        onComplete(selectedAreas, kws, country)
                    },
                    modifier = Modifier.fillMaxWidth().padding(16.dp)
                ) {
                    Text("Start Research Dashboard (No Account Required)")
                }
            }
        }
    ) { padding ->
        LazyColumn(
            modifier = Modifier.fillMaxSize().padding(padding).padding(horizontal = 16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            item {
                Spacer(Modifier.height(12.dp))
                Text("ECE PhD Research Assistant", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
                Text("Your Daily Companion for Research, Innovation and Technology", style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.primary)
                Spacer(Modifier.height(8.dp))
                Text("Select your ECE research areas (multiple allowed):", style = MaterialTheme.typography.titleSmall)
            }
            item {
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    EceConstants.RESEARCH_AREAS.forEach { area ->
                        val selected = area in selectedAreas
                        FilterChip(
                            selected = selected,
                            onClick = {
                                selectedAreas = if (selected) selectedAreas - area else selectedAreas + area
                            },
                            label = { Text(area) }
                        )
                    }
                }
            }
            item {
                OutlinedTextField(
                    value = keywordInput,
                    onValueChange = { keywordInput = it },
                    label = { Text("Custom Research Keywords (comma-separated, unlimited)") },
                    modifier = Modifier.fillMaxWidth()
                )
            }
            item {
                OutlinedTextField(
                    value = country,
                    onValueChange = { country = it },
                    label = { Text("Primary Country Preference (e.g., India, USA, International)") },
                    modifier = Modifier.fillMaxWidth()
                )
                Spacer(Modifier.height(24.dp))
            }
        }
    }
}
