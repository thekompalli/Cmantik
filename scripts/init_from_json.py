import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.services.database import ArticleDatabase
from src.services.vector_store import VectorStore
from src.config import BASE_DIR

def load_json_articles():
    db = ArticleDatabase()
    vector_store = VectorStore()

    print("Initializing database from JSON files...")

    json_files = [
        BASE_DIR / "data" / "vsd_articles.json",
        BASE_DIR / "data" / "public_articles.json"
    ]

    all_articles = []
    for json_file in json_files:
        if json_file.exists():
            with open(json_file, 'r', encoding='utf-8') as f:
                articles = json.load(f)
                all_articles.extend(articles)
        else:
            print(f"Warning: {json_file} not found")

    print(f"Loaded {len(all_articles)} articles from JSON")

    inserted_count = 0
    for article in all_articles:
        article_id = db.insert_article(article)
        if article_id:
            inserted_count += 1

    print(f"Inserted {inserted_count} new articles into database")

    print("Generating embeddings for all articles...")
    all_db_articles = db.get_all_articles()

    articles_to_embed = []
    for article in all_db_articles:
        if not vector_store.article_exists(article['id']):
            articles_to_embed.append(article)

    if articles_to_embed:
        print(f"Embedding {len(articles_to_embed)} articles...")
        print("This may take a few minutes. Please be patient...")

        # Process in smaller chunks to avoid memory issues
        chunk_size = 50
        total = len(articles_to_embed)

        for i in range(0, total, chunk_size):
            chunk = articles_to_embed[i:i+chunk_size]
            chunk_num = (i // chunk_size) + 1
            total_chunks = (total + chunk_size - 1) // chunk_size

            print(f"Processing chunk {chunk_num}/{total_chunks} ({len(chunk)} articles)...")
            vector_store.add_articles_batch(chunk)

        print("Embeddings generated successfully")
    else:
        print("All articles already have embeddings")

    print("\nInitialization complete!")
    print(f"Total articles in database: {db.get_article_count()}")
    print(f"Total vectors in ChromaDB: {vector_store.get_count()}")

if __name__ == "__main__":
    load_json_articles()
