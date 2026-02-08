import sqlite3
from datetime import datetime
from typing import List, Optional
from .models import Article, Favorite

class Database:
    def __init__(self, db_path: str = "data/news.db"):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._create_tables()

    def _create_tables(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT NOT NULL,
                title TEXT NOT NULL,
                url TEXT UNIQUE NOT NULL,
                summary TEXT,
                ai_summary TEXT,
                likes INTEGER DEFAULT 0,
                comments INTEGER DEFAULT 0,
                score REAL DEFAULT 0,
                lang TEXT DEFAULT 'en',
                published_at TIMESTAMP,
                fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                pushed INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS favorites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                article_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (article_id) REFERENCES articles(id)
            );

            CREATE TABLE IF NOT EXISTS user_preferences (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT UNIQUE NOT NULL,
                source_weights TEXT DEFAULT '{}',
                keyword_weights TEXT DEFAULT '{}',
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE INDEX IF NOT EXISTS idx_articles_source ON articles(source);
            CREATE INDEX IF NOT EXISTS idx_articles_pushed ON articles(pushed);
            CREATE INDEX IF NOT EXISTS idx_articles_score ON articles(score DESC);
        """)
        self.conn.commit()

    def execute(self, sql: str, params: tuple = ()):
        return self.conn.execute(sql, params)

    def insert_article(self, article: Article) -> Optional[int]:
        try:
            cursor = self.conn.execute("""
                INSERT OR IGNORE INTO articles
                (source, title, url, summary, ai_summary, likes, comments, score, lang, published_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                article.source, article.title, article.url, article.summary,
                article.ai_summary, article.likes, article.comments,
                article.score, article.lang, article.published_at
            ))
            self.conn.commit()
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            return None

    def get_unpushed_articles(self, limit: int = 30) -> List[Article]:
        rows = self.conn.execute("""
            SELECT * FROM articles
            WHERE pushed = 0
            ORDER BY score DESC
            LIMIT ?
        """, (limit,)).fetchall()
        return [self._row_to_article(row) for row in rows]

    def mark_pushed(self, article_ids: List[int]):
        placeholders = ",".join("?" * len(article_ids))
        self.conn.execute(
            f"UPDATE articles SET pushed = 1 WHERE id IN ({placeholders})",
            article_ids
        )
        self.conn.commit()

    def add_favorite(self, user_id: str, article_id: int):
        self.conn.execute(
            "INSERT INTO favorites (user_id, article_id) VALUES (?, ?)",
            (user_id, article_id)
        )
        self.conn.commit()

    def get_user_favorites(self, user_id: str) -> List[int]:
        rows = self.conn.execute(
            "SELECT article_id FROM favorites WHERE user_id = ?",
            (user_id,)
        ).fetchall()
        return [row[0] for row in rows]

    def _row_to_article(self, row) -> Article:
        return Article(
            id=row["id"],
            source=row["source"],
            title=row["title"],
            url=row["url"],
            summary=row["summary"],
            ai_summary=row["ai_summary"],
            likes=row["likes"],
            comments=row["comments"],
            score=row["score"],
            lang=row["lang"],
            published_at=row["published_at"],
            fetched_at=row["fetched_at"],
            pushed=bool(row["pushed"])
        )

    def close(self):
        self.conn.close()
