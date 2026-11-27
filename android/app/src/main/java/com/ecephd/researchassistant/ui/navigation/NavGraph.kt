package com.ecephd.researchassistant.ui.navigation

import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.navigation.compose.*
import com.ecephd.researchassistant.ui.screens.*
import com.ecephd.researchassistant.ui.viewmodel.MainViewModel

@Composable
fun EcePhdNavHost(viewModel: MainViewModel) {
    val settings by viewModel.settings.collectAsState()
    if (!settings.onboardingDone) {
        OnboardingScreen(onComplete = { areas, keywords, country ->
            viewModel.completeOnboarding(areas, keywords, country)
        })
        return
    }

    val navController = rememberNavController()
    val navBackStackEntry by navController.currentBackStackEntryAsState()
    val currentRoute = navBackStackEntry?.destination?.route

    val bottomTabs = listOf(
        Triple("home", "Home", Icons.Default.Home),
        Triple("research", "Research", Icons.Default.MenuBook),
        Triple("conferences", "Conferences", Icons.Default.Event),
        Triple("opportunities", "Funding", Icons.Default.School),
        Triple("profile", "Profile", Icons.Default.Person)
    )

    Scaffold(
        bottomBar = {
            NavigationBar {
                bottomTabs.forEach { (route, label, icon) ->
                    NavigationBarItem(
                        selected = currentRoute == route,
                        onClick = {
                            navController.navigate(route) {
                                popUpTo(navController.graph.startDestinationId) { saveState = true }
                                launchSingleTop = true
                                restoreState = true
                            }
                        },
                        icon = { Icon(icon, contentDescription = label) },
                        label = { Text(label) }
                    )
                }
            }
        }
    ) { padding ->
        NavHost(
            navController = navController,
            startDestination = "home",
            modifier = Modifier.padding(padding)
        ) {
            composable("home") { DashboardScreen(viewModel) { dest -> navController.navigate(dest) } }
            composable("research") { ResearchPapersScreen(viewModel) }
            composable("conferences") { ConferencesScreen(viewModel) }
            composable("opportunities") { OpportunitiesScreen(viewModel) }
            composable("profile") { ProfileAndSettingsScreen(viewModel) }
            composable("news") { NewsScreen(viewModel, null) }
            composable("news_ieee") { NewsScreen(viewModel, "ieee_updates") }
            composable("news_semi") { NewsScreen(viewModel, "semiconductor_industry") }
            composable("news_govt") { NewsScreen(viewModel, "government_notifications") }
            composable("patents") { PatentsScreen(viewModel) }
            composable("ai_assistant") { AiAssistantScreen(viewModel) }
            composable("gap_finder") { GapFinderScreen(viewModel) }
            composable("digest") { DailyDigestScreen(viewModel) }
            composable("researchers") { ResearchersScreen(viewModel) }
            composable("library") { LibraryScreen(viewModel) }
            composable("search") { UniversalSearchScreen(viewModel) }
        }
    }
}
