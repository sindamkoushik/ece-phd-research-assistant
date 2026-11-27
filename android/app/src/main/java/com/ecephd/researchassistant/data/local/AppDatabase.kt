package com.ecephd.researchassistant.data.local

import android.content.Context
import androidx.room.*
import kotlinx.coroutines.flow.Flow

@Entity(tableName = "cached_articles")
data class CachedArticleEntity(
    @PrimaryKey val id: String,
    val title: String,
    val summary: String?,
    val category: String,
    val sourceName: String,
    val originalUrl: String,
    val publishedAt: String?,
    val retrievedAt: String
)

@Entity(tableName = "cached_papers")
data class CachedPaperEntity(
    @PrimaryKey val id: String,
    val title: String,
    val authorsJoined: String,
    val abstractText: String?,
    val doi: String?,
    val publicationType: String,
    val publishedAt: String?,
    val originalUrl: String,
    val pdfUrl: String?,
    val bibtex: String?
)

@Entity(tableName = "bookmarks")
data class BookmarkEntity(
    @PrimaryKey val id: String,
    val itemType: String,
    val title: String,
    val subtitle: String,
    val originalUrl: String,
    val folderName: String = "General",
    val savedAtMillis: Long = System.currentTimeMillis()
)

@Entity(tableName = "research_notes")
data class ResearchNoteEntity(
    @PrimaryKey val id: String,
    val title: String,
    val content: String,
    val folderName: String = "General",
    val linkedUrl: String? = null,
    val updatedAtMillis: Long = System.currentTimeMillis()
)

@Dao
interface ResearchDao {
    @Query("SELECT * FROM cached_articles ORDER BY retrievedAt DESC LIMIT 100")
    fun observeCachedArticles(): Flow<List<CachedArticleEntity>>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertArticles(items: List<CachedArticleEntity>)

    @Query("SELECT * FROM cached_papers ORDER BY publishedAt DESC LIMIT 100")
    fun observeCachedPapers(): Flow<List<CachedPaperEntity>>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertPapers(items: List<CachedPaperEntity>)

    // Bookmarks & Notes are NEVER cleared during cache refresh
    @Query("SELECT * FROM bookmarks ORDER BY savedAtMillis DESC")
    fun observeBookmarks(): Flow<List<BookmarkEntity>>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertBookmark(bookmark: BookmarkEntity)

    @Query("DELETE FROM bookmarks WHERE id = :id")
    suspend fun deleteBookmark(id: String)

    @Query("SELECT * FROM research_notes ORDER BY updatedAtMillis DESC")
    fun observeNotes(): Flow<List<ResearchNoteEntity>>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertNote(note: ResearchNoteEntity)

    @Query("DELETE FROM research_notes WHERE id = :id")
    suspend fun deleteNote(id: String)
}

@Database(
    entities = [CachedArticleEntity::class, CachedPaperEntity::class, BookmarkEntity::class, ResearchNoteEntity::class],
    version = 1,
    exportSchema = false
)
abstract class AppDatabase : RoomDatabase() {
    abstract fun researchDao(): ResearchDao

    companion object {
        @Volatile private var INSTANCE: AppDatabase? = null

        fun getInstance(context: Context): AppDatabase {
            return INSTANCE ?: synchronized(this) {
                INSTANCE ?: Room.databaseBuilder(
                    context.applicationContext,
                    AppDatabase::class.java,
                    "ece_phd_research_assistant.db"
                ).build().also { INSTANCE = it }
            }
        }
    }
}
