import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.services.search_service import SearchService
from src.services.database import ArticleDatabase

def test_reranker():
    print("=" * 80)
    print("TESTING COHERE RERANKER")
    print("=" * 80)

    db = ArticleDatabase()
    search_service = SearchService()

    article_count = db.get_article_count()
    print(f"\nTotal articles in database: {article_count}")

    if article_count == 0:
        print("\nNo articles found! Run 'python scripts/fetch_rss_now.py' first.")
        return

    if search_service.reranker and search_service.reranker.enabled:
        print(f"[ENABLED] Cohere Reranker")
        print(f"Model: {search_service.reranker.model}")
    else:
        print("[DISABLED] Cohere Reranker")
        print("Set USE_RERANKER=True and provide COHERE_API_KEY in config.py")
        return

    # Test queries
    test_queries = [
        "celebrity relationships and romance",
        "famous actors in movies",
        "television shows and entertainment"
    ]

    for query in test_queries:
        print("\n" + "=" * 80)
        print(f"QUERY: '{query}'")
        print("=" * 80)

        # Run semantic search with reranking
        print("\nSEARCH WITH COHERE RERANKING:")
        print("-" * 80)

        results = search_service.semantic_search(query, top_k=5)

        if results:
            for i, result in enumerate(results[:5], 1):
                # Check if reranking was applied
                has_rerank = 'rerank_score' in result
                rerank_score = result.get('rerank_score', 0)
                semantic_score = result.get('semantic_score', 0)

                title = result['title'][:70]

                if has_rerank:
                    print(f"{i}. [Rerank: {rerank_score:.4f}] [Semantic: {semantic_score:.4f}]")
                else:
                    print(f"{i}. [Semantic: {semantic_score:.4f}] (No reranking)")

                print(f"   {title}...")

                # Show position change if available
                if 'rerank_position' in result:
                    print(f"   Position: #{result['rerank_position']}")

        else:
            print("No results found")

        print()

    print("\n" + "=" * 70)
    print("TEST COMPLETE")
    print("=" * 70)

if __name__ == "__main__":
    test_reranker()
