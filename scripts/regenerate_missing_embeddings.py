import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.services.database import ArticleDatabase
from src.services.vector_store import VectorStore

def regenerate_missing():
    """Generate embeddings for articles that don't have them"""
    print("Checking for articles without embeddings...")
    print("=" * 70)

    db = ArticleDatabase()
    vector_store = VectorStore()

    article_count = db.get_article_count()
    vector_count = vector_store.get_count()

    print(f"Articles in database: {article_count}")
    print(f"Embeddings in ChromaDB: {vector_count}")

    if article_count == vector_count:
        print("\n All articles have embeddings! Nothing to do.")
        return

    print(f"\n⚠ Missing embeddings for {article_count - vector_count} articles")
    print("Finding articles without embeddings...\n")

    all_articles = db.get_all_articles()
    missing = []

    for article in all_articles:
        if not vector_store.article_exists(article['id']):
            missing.append(article)

    print(f"Found {len(missing)} articles without embeddings")

    if missing:
        print("\nGenerating missing embeddings...")

        # Process in batches
        batch_size = 50
        for i in range(0, len(missing), batch_size):
            batch = missing[i:i+batch_size]
            batch_num = (i // batch_size) + 1
            total_batches = (len(missing) + batch_size - 1) // batch_size

            print(f"Processing batch {batch_num}/{total_batches} ({len(batch)} articles)...")

            batch_data = [
                {
                    'id': a['id'],
                    'title': a['title'],
                    'content': a['content'],
                    'url': a['url'],
                    'source': a['source'],
                    'category': a.get('category', ''),
                    'author': a.get('author', ''),
                    'published': a.get('published', '')
                }
                for a in batch
            ]

            vector_store.add_articles_batch(batch_data)

        print("\n Embeddings generated successfully!")

        # Verify
        new_vector_count = vector_store.get_count()
        print("\n" + "=" * 70)
        print("Final Stats:")
        print(f"Articles in database: {article_count}")
        print(f"Embeddings in ChromaDB: {new_vector_count}")

        if article_count == new_vector_count:
            print("\n All articles now have embeddings! No problem")
        else:
            print(f"\n Still missing {article_count - new_vector_count} embeddings")

if __name__ == "__main__":
    regenerate_missing()
