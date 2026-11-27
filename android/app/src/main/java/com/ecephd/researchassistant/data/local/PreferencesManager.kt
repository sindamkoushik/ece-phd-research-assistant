package com.ecephd.researchassistant.data.local

import android.content.Context
import androidx.datastore.preferences.core.*
import androidx.datastore.preferences.preferencesDataStore
import com.ecephd.researchassistant.BuildConfig
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map

private val Context.dataStore by preferencesDataStore(name = "ece_phd_prefs")

data class UserSettings(
    val onboardingDone: Boolean = false,
    val researchAreas: Set<String> = emptySet(),
    val customKeywords: Set<String> = emptySet(),
    val countryPreference: String = "India",
    val dataMode: String = "STANDARD", // STANDARD | DATA_SAVER | WIFI_ONLY
    val syncFrequencyMinutes: Int = 60,
    val themeMode: String = "SYSTEM",  // LIGHT | DARK | SYSTEM
    val digestSchedule: String = "MORNING",
    val backendBaseUrl: String = BuildConfig.DEFAULT_BACKEND_URL,
    val lastSyncTimestamp: String = "Never synced"
)

class PreferencesManager(private val context: Context) {
    private object Keys {
        val ONBOARDING_DONE = booleanPreferencesKey("onboarding_done")
        val RESEARCH_AREAS = stringSetPreferencesKey("research_areas")
        val CUSTOM_KEYWORDS = stringSetPreferencesKey("custom_keywords")
        val COUNTRY = stringPreferencesKey("country_preference")
        val DATA_MODE = stringPreferencesKey("data_mode")
        val SYNC_FREQ = intPreferencesKey("sync_frequency_minutes")
        val THEME_MODE = stringPreferencesKey("theme_mode")
        val DIGEST_SCHEDULE = stringPreferencesKey("digest_schedule")
        val BACKEND_URL = stringPreferencesKey("backend_base_url")
        val LAST_SYNC = stringPreferencesKey("last_sync_timestamp")
    }

    val settingsFlow: Flow<UserSettings> = context.dataStore.data.map { prefs ->
        UserSettings(
            onboardingDone = prefs[Keys.ONBOARDING_DONE] ?: false,
            researchAreas = prefs[Keys.RESEARCH_AREAS] ?: emptySet(),
            customKeywords = prefs[Keys.CUSTOM_KEYWORDS] ?: emptySet(),
            countryPreference = prefs[Keys.COUNTRY] ?: "India",
            dataMode = prefs[Keys.DATA_MODE] ?: "STANDARD",
            syncFrequencyMinutes = prefs[Keys.SYNC_FREQ] ?: 60,
            themeMode = prefs[Keys.THEME_MODE] ?: "SYSTEM",
            digestSchedule = prefs[Keys.DIGEST_SCHEDULE] ?: "MORNING",
            backendBaseUrl = prefs[Keys.BACKEND_URL] ?: BuildConfig.DEFAULT_BACKEND_URL,
            lastSyncTimestamp = prefs[Keys.LAST_SYNC] ?: "Never synced"
        )
    }

    suspend fun saveOnboarding(areas: Set<String>, keywords: Set<String>, country: String) {
        context.dataStore.edit {
            it[Keys.ONBOARDING_DONE] = true
            it[Keys.RESEARCH_AREAS] = areas
            it[Keys.CUSTOM_KEYWORDS] = keywords
            it[Keys.COUNTRY] = country
        }
    }

    suspend fun updateDataMode(mode: String) {
        context.dataStore.edit { it[Keys.DATA_MODE] = mode }
    }

    suspend fun updateThemeMode(mode: String) {
        context.dataStore.edit { it[Keys.THEME_MODE] = mode }
    }

    suspend fun updateBackendUrl(url: String) {
        context.dataStore.edit { it[Keys.BACKEND_URL] = url.trim() }
    }

    suspend fun updateLastSync(timestamp: String) {
        context.dataStore.edit { it[Keys.LAST_SYNC] = timestamp }
    }
}
