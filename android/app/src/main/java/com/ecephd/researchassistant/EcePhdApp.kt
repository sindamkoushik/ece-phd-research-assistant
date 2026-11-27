package com.ecephd.researchassistant

import android.app.Application
import com.ecephd.researchassistant.data.local.AppDatabase
import com.ecephd.researchassistant.data.local.PreferencesManager
import com.ecephd.researchassistant.data.repository.ResearchRepository
import com.ecephd.researchassistant.workers.EceMessagingService
import com.ecephd.researchassistant.workers.SyncWorker
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch

class EcePhdApp : Application() {
    private val appScope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    lateinit var repository: ResearchRepository
        private set

    override fun onCreate() {
        super.onCreate()
        val db = AppDatabase.getInstance(this)
        val prefs = PreferencesManager(this)
        repository = ResearchRepository(this, db.researchDao(), prefs)

        EceMessagingService.registerNotificationChannels(this)
        appScope.launch { SyncWorker.schedule(this@EcePhdApp) }
    }
}
