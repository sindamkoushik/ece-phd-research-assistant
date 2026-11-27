package com.ecephd.researchassistant.ui.components

import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.widget.Toast
import androidx.compose.foundation.layout.*
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.ecephd.researchassistant.data.model.NewsArticleDto
import com.ecephd.researchassistant.data.model.ResearchPaperDto

fun openExternalUrl(context: Context, url: String) {
    runCatching {
        context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)))
    }.onFailure {
        Toast.makeText(context, "Unable to open URL", Toast.LENGTH_SHORT).show()
    }
}

fun shareText(context: Context, title: String, url: String) {
    val intent = Intent(Intent.ACTION_SEND).apply {
        type = "text/plain"
        putExtra(Intent.EXTRA_SUBJECT, title)
        putExtra(Intent.EXTRA_TEXT, "$title\n$url")
    }
    context.startActivity(Intent.createChooser(intent, "Share via"))
}

fun copyToClipboard(context: Context, label: String, text: String) {
    val cm = context.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
    cm.setPrimaryClip(ClipData.newPlainText(label, text))
    Toast.makeText(context, "$label copied", Toast.LENGTH_SHORT).show()
}

@Composable
fun StatusBanner(message: String, isOffline: Boolean) {
    val container = if (isOffline) MaterialTheme.colorScheme.errorContainer else MaterialTheme.colorScheme.secondaryContainer
    val content = if (isOffline) MaterialTheme.colorScheme.onErrorContainer else MaterialTheme.colorScheme.onSecondaryContainer
    Surface(color = container, modifier = Modifier.fillMaxWidth()) {
        Row(
            modifier = Modifier.padding(horizontal = 16.dp, vertical = 10.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Icon(
                if (isOffline) Icons.Default.CloudOff else Icons.Default.Info,
                contentDescription = null,
                tint = content,
                modifier = Modifier.size(18.dp)
            )
            Spacer(Modifier.width(8.dp))
            Text(message, style = MaterialTheme.typography.bodySmall, color = content)
        }
    }
}

@Composable
fun ArticleCard(
    article: NewsArticleDto,
    isBookmarked: Boolean,
    onToggleBookmark: () -> Unit
) {
    val ctx = LocalContext.current
    ElevatedCard(modifier = Modifier.fillMaxWidth()) {
        Column(modifier = Modifier.padding(14.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween, modifier = Modifier.fillMaxWidth()) {
                AssistChip(onClick = {}, label = { Text(article.category.replace("_", " ").uppercase(), maxLines = 1) })
                Text(article.publishedAt?.take(10) ?: article.retrievedAt.take(10), style = MaterialTheme.typography.labelSmall)
            }
            Spacer(Modifier.height(6.dp))
            Text(article.title, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)
            if (!article.summary.isNullOrBlank()) {
                Spacer(Modifier.height(4.dp))
                Text(article.summary, style = MaterialTheme.typography.bodySmall, maxLines = 3, overflow = TextOverflow.Ellipsis)
            }
            Spacer(Modifier.height(8.dp))
            Text("Source: ${article.sourceName}", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.primary)
            Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
                TextButton(onClick = { openExternalUrl(ctx, article.originalUrl) }) { Text("Read More") }
                IconButton(onClick = onToggleBookmark) {
                    Icon(if (isBookmarked) Icons.Default.Bookmark else Icons.Default.BookmarkBorder, contentDescription = "Bookmark")
                }
                IconButton(onClick = { shareText(ctx, article.title, article.originalUrl) }) {
                    Icon(Icons.Default.Share, contentDescription = "Share")
                }
            }
        }
    }
}

@Composable
fun PaperCard(
    paper: ResearchPaperDto,
    isBookmarked: Boolean,
    onToggleBookmark: () -> Unit
) {
    val ctx = LocalContext.current
    ElevatedCard(modifier = Modifier.fillMaxWidth()) {
        Column(modifier = Modifier.padding(14.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween, modifier = Modifier.fillMaxWidth()) {
                val isPeer = paper.publicationType.equals("PEER_REVIEWED", ignoreCase = true)
                AssistChip(
                    onClick = {},
                    label = { Text(if (isPeer) "PEER-REVIEWED" else "PREPRINT") }
                )
                Text(paper.publishedAt?.take(10) ?: "Date N/A", style = MaterialTheme.typography.labelSmall)
            }
            Spacer(Modifier.height(6.dp))
            Text(paper.title, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)
            if (paper.authors.isNotEmpty()) {
                Text(paper.authors.take(4).joinToString(", "), style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            if (!paper.abstract.isNullOrBlank()) {
                Spacer(Modifier.height(6.dp))
                Text(paper.abstract, style = MaterialTheme.typography.bodySmall, maxLines = 4, overflow = TextOverflow.Ellipsis)
            }
            Spacer(Modifier.height(6.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                paper.doi?.let { Text("DOI: $it", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.primary) }
                paper.citationCount?.let { Text("Citations: $it (${paper.citationSource ?: "Source"})", style = MaterialTheme.typography.labelSmall) }
            }
            Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
                if (!paper.pdfUrl.isNullOrBlank()) {
                    TextButton(onClick = { openExternalUrl(ctx, paper.pdfUrl) }) { Text("PDF") }
                }
                if (!paper.bibtex.isNullOrBlank()) {
                    TextButton(onClick = { copyToClipboard(ctx, "BibTeX", paper.bibtex) }) { Text("BibTeX") }
                }
                TextButton(onClick = { openExternalUrl(ctx, paper.originalUrl) }) { Text("Open") }
                IconButton(onClick = onToggleBookmark) {
                    Icon(if (isBookmarked) Icons.Default.Bookmark else Icons.Default.BookmarkBorder, contentDescription = "Save paper")
                }
            }
        }
    }
}
