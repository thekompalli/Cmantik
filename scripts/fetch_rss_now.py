import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.services.ingestion_service_simple import SimpleIngestionService
from src.services.database import ArticleDatabase
from src.services.vector_store import VectorStore
from src.config import RSS_FEEDS

def fetch_now():
    print("Fetching latest articles from RSS feeds...")
    print("Sources: VSD and Public")
    print("-" * 50)

    db = ArticleDatabase()
    vector_store = VectorStore()
    ingestion_service = SimpleIngestionService()

    # Fetch from all RSS feeds
    all_new_articles = []

    for source, feed_urls in RSS_FEEDS.items():
        print(f"\nFetching from {source.upper()}...")
        for feed_url in feed_urls:
            print(f"  - {feed_url}")
            articles = ingestion_service.parse_feed(feed_url, source)

            # Insert new articles
            new_count = 0
            for article in articles:
                if not db.article_exists(article['url']):
                    article_id = db.insert_article(article)
                    if article_id:
                        all_new_articles.append({
                            'id': article_id,
                            'title': article['title'],
                            'content': article['content'],
                            'url': article['url'],
                            'source': article['source'],
                            'category': article.get('category', ''),
                            'author': article.get('author', ''),
                            'published': article.get('published', '')
                        })
                        new_count += 1

            print(f"    Found {len(articles)} articles, {new_count} new")

    print("\n" + "=" * 50)
    print(f"Total new articles found: {len(all_new_articles)}")

    if all_new_articles:
        print("\nGenerating embeddings for new articles...")
        print("This may take a few minutes...")

        # Process in chunks
        chunk_size = 50
        total = len(all_new_articles)

        for i in range(0, total, chunk_size):
            chunk = all_new_articles[i:i+chunk_size]
            chunk_num = (i // chunk_size) + 1
            total_chunks = (total + chunk_size - 1) // chunk_size

            print(f"Processing chunk {chunk_num}/{total_chunks} ({len(chunk)} articles)...")
            vector_store.add_articles_batch(chunk)

        print("\nEmbeddings generated successfully!")
    else:
        print("\nNo new articles to process (all articles already in database)")

    print("\n" + "=" * 50)
    print("Final Database Stats:")
    print(f"Total articles in database: {db.get_article_count()}")
    print(f"Total vectors in ChromaDB: {vector_store.get_count()}")
    print("=" * 50)

if __name__ == "__main__":
    fetch_now()
