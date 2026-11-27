package com.ecephd.researchassistant.workers

import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.Context
import android.os.Build
import androidx.core.app.NotificationCompat
import com.ecephd.researchassistant.R
import com.google.firebase.messaging.FirebaseMessagingService
import com.google.firebase.messaging.RemoteMessage

class EceMessagingService : FirebaseMessagingService() {

    override fun onMessageReceived(message: RemoteMessage) {
        val category = message.data["category"] ?: "breaking_ece_news"
        val title = message.notification?.title ?: message.data["title"] ?: "ECE Research Update"
        val body = message.notification?.body ?: message.data["body"] ?: "New update available"

        val manager = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        val notification = NotificationCompat.Builder(this, category)
            .setSmallIcon(R.mipmap.ic_launcher)
            .setContentTitle(title)
            .setContentText(body)
            .setAutoCancel(true)
            .setPriority(NotificationCompat.PRIORITY_DEFAULT)
            .build()
        manager.notify(title.hashCode(), notification)
    }

    companion object {
        val CHANNELS = listOf(
            "breaking_ece_news" to "Breaking ECE News",
            "new_research_papers" to "New Research Papers",
            "ieee_updates" to "IEEE Updates",
            "conference_deadlines" to "Conference Deadlines",
            "calls_for_papers" to "Calls for Papers",
            "phd_fellowships" to "PhD Fellowships",
            "research_funding" to "Research Funding",
            "government_notifications" to "Government Notifications",
            "semiconductor_news" to "Semiconductor News",
            "patent_updates" to "Patent Updates",
            "researcher_alerts" to "Researcher Publication Alerts",
            "keyword_alerts" to "Personalized Keyword Alerts"
        )

        fun registerNotificationChannels(context: Context) {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                val manager = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
                CHANNELS.forEach { (id, name) ->
                    val channel = NotificationChannel(id, name, NotificationManager.IMPORTANCE_DEFAULT)
                    manager.createNotificationChannel(channel)
                }
            }
        }
    }
}
