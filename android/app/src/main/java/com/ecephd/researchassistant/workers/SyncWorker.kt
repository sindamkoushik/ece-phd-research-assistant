package com.ecephd.researchassistant.workers

import android.content.Context
import androidx.work.*
import com.ecephd.researchassistant.EcePhdApp
import kotlinx.coroutines.flow.first
import java.util.concurrent.TimeUnit

class SyncWorker(
    appContext: Context,
    workerParams: WorkerParameters
) : CoroutineWorker(appContext, workerParams) {

    override suspend fun doWork(): Result {
        val repo = (applicationContext as EcePhdApp).repository
        val result = repo.refreshDashboard(forceOnCellular = false)
        return if (result.isSuccess) Result.success() else Result.retry()
    }

    companion object {
        private const val WORK_NAME = "ece_phd_periodic_sync"

        suspend fun schedule(context: Context) {
            val prefs = (context.applicationContext as EcePhdApp).repository.prefs.settingsFlow.first()
            val networkType = if (prefs.dataMode == "WIFI_ONLY") NetworkType.UNMETERED else NetworkType.CONNECTED
            val intervalMinutes = prefs.syncFrequencyMinutes.coerceAtLeast(15).toLong()

            val constraints = Constraints.Builder()
                .setRequiredNetworkType(networkType)
                .setRequiresBatteryNotLow(true)
                .build()

            val request = PeriodicWorkRequestBuilder<SyncWorker>(intervalMinutes, TimeUnit.MINUTES)
                .setConstraints(constraints)
                .setBackoffCriteria(BackoffPolicy.EXPONENTIAL, 10, TimeUnit.MINUTES)
                .build()

            WorkManager.getInstance(context).enqueueUniquePeriodicWork(
                WORK_NAME,
                ExistingPeriodicWorkPolicy.UPDATE,
                request
            )
        }
    }
}
