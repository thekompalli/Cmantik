import feedparser
from apscheduler.schedulers.background import BackgroundScheduler
from typing import List, Dict
from src.config import RSS_FEEDS, SCHEDULER_INTERVAL_MINUTES
from src.services.database import ArticleDatabase
from src.services.vector_store import VectorStore
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SimpleIngestionService:
    """
    This is basically a simplified ingestion service for Windows (processes articles directly without RQ workers).
    This avoids the os.fork() issue that RQ has on Windows.
    """
    def __init__(self):
        self.db = ArticleDatabase()
        self.vector_store = VectorStore()
        self.scheduler = BackgroundScheduler()

    def parse_feed(self, feed_url: str, source: str) -> List[Dict]:
        articles = []

        try:
            feed = feedparser.parse(feed_url)

            for entry in feed.entries:
                article = {
                    'url': entry.get('link', ''),
                    'title': entry.get('title', ''),
                    'content': entry.get('summary', entry.get('description', '')),
                    'category': entry.get('category', ''),
                    'published': entry.get('published', ''),
                    'author': entry.get('author', ''),
                    'source': source
                }

                if article['url'] and article['title']:
                    articles.append(article)

        except Exception as e:
            logger.error(f"Error parsing feed {feed_url}: {e}")

        return articles

    def process_article(self, article: Dict):
        """Process a single article - add to database and generate embedding"""
        try:
            article_id = self.db.insert_article(article)
            if article_id is None:
                return False

            article_data = self.db.get_article_by_id(article_id)
            if not article_data:
                return False

            self.vector_store.add_article(
                article_id=article_id,
                title=article_data['title'],
                content=article_data['content'],
                metadata={
                    'url': article_data['url'],
                    'title': article_data['title'],
                    'source': article_data['source'],
                    'category': article_data.get('category', ''),
                    'author': article_data.get('author', ''),
                    'published': article_data.get('published', '')
                }
            )

            logger.info(f"Processed article: {article_data['title'][:50]}...")
            return True

        except Exception as e:
            logger.error(f"Error processing article: {e}")
            return False

    def fetch_and_process_new_articles(self):
        """Fetch from RSS feeds and process new articles directly (no queue)"""
        logger.info("Starting RSS feed fetch...")

        total_new = 0
        total_existing = 0

        for source, feed_urls in RSS_FEEDS.items():
            for feed_url in feed_urls:
                logger.info(f"Fetching from {source}: {feed_url}")
                articles = self.parse_feed(feed_url, source)

                for article in articles:
                    if not self.db.article_exists(article['url']):
                        if self.process_article(article):
                            total_new += 1
                    else:
                        total_existing += 1

        logger.info(f"Fetch complete: {total_new} new articles processed, {total_existing} existing articles skipped")

    def start(self):
        """Start the ingestion service with scheduler"""
        logger.info("Running initial RSS fetch...")
        self.fetch_and_process_new_articles()

        self.scheduler.add_job(
            self.fetch_and_process_new_articles,
            'interval',
            minutes=SCHEDULER_INTERVAL_MINUTES,
            id='rss_fetch',
            replace_existing=True
        )

        self.scheduler.start()
        logger.info(f"Ingestion service started. Fetching every {SCHEDULER_INTERVAL_MINUTES} minutes")

    def stop(self):
        """Stop the scheduler"""
        self.scheduler.shutdown()
        logger.info("Ingestion service stopped")
