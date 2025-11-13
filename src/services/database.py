import sqlite3
import hashlib
from typing import Optional, List, Dict
from datetime import datetime
from pathlib import Path
from src.config import DB_PATH

class ArticleDatabase:
    def __init__(self, db_path: Path = None):
        self.db_path = db_path or DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_database()

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_database(self):
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT UNIQUE NOT NULL,
                url_hash TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                category TEXT,
                published TEXT,
                author TEXT,
                source TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        cursor.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS articles_fts USING fts5(
                title,
                content,
                content='articles',
                content_rowid='id'
            )
        """)

        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS articles_ai AFTER INSERT ON articles BEGIN
                INSERT INTO articles_fts(rowid, title, content)
                VALUES (new.id, new.title, new.content);
            END
        """)

        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS articles_ad AFTER DELETE ON articles BEGIN
                DELETE FROM articles_fts WHERE rowid = old.id;
            END
        """)

        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS articles_au AFTER UPDATE ON articles BEGIN
                UPDATE articles_fts SET title = new.title, content = new.content
                WHERE rowid = new.id;
            END
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_articles_source ON articles(source)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_articles_category ON articles(category)
        """)

        conn.commit()
        conn.close()

    @staticmethod
    def get_url_hash(url: str) -> str:
        return hashlib.sha256(url.encode()).hexdigest()

    def article_exists(self, url: str) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        url_hash = self.get_url_hash(url)

        cursor.execute("SELECT 1 FROM articles WHERE url_hash = ?", (url_hash,))
        exists = cursor.fetchone() is not None

        conn.close()
        return exists

    def insert_article(self, article: Dict) -> Optional[int]:
        if self.article_exists(article['url']):
            return None

        conn = self.get_connection()
        cursor = conn.cursor()

        url_hash = self.get_url_hash(article['url'])
        now = datetime.utcnow().isoformat()

        try:
            cursor.execute("""
                INSERT INTO articles (url, url_hash, title, content, category,
                                     published, author, source, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                article['url'],
                url_hash,
                article['title'],
                article['content'],
                article.get('category', ''),
                article.get('published', ''),
                article.get('author', ''),
                article['source'],
                now,
                now
            ))

            article_id = cursor.lastrowid
            conn.commit()
            return article_id
        except sqlite3.IntegrityError:
            return None
        finally:
            conn.close()

    def get_article_by_id(self, article_id: int) -> Optional[Dict]:
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM articles WHERE id = ?", (article_id,))
        row = cursor.fetchone()

        conn.close()

        if row:
            return dict(row)
        return None

    def keyword_search(self, query: str, limit: int = 10) -> List[Dict]:
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT a.*, rank
            FROM articles_fts
            JOIN articles a ON articles_fts.rowid = a.id
            WHERE articles_fts MATCH ?
            ORDER BY rank
            LIMIT ?
        """, (query, limit))

        results = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return results

    def get_all_articles(self) -> List[Dict]:
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM articles ORDER BY id")
        results = [dict(row) for row in cursor.fetchall()]

        conn.close()
        return results

    def get_article_count(self) -> int:
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) as count FROM articles")
        count = cursor.fetchone()['count']

        conn.close()
        return count
