from typing import List, Dict
from src.services.database import ArticleDatabase
from src.services.vector_store import VectorStore
from src.services.reranker import CohereReranker
from src.config import SEMANTIC_WEIGHT, KEYWORD_WEIGHT, USE_RERANKER
import logging
import re

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SearchService:
    """Search service with semantic understanding and reranking."""
    def __init__(self):
        self.db = ArticleDatabase()
        self.vector_store = VectorStore()
        self.reranker = CohereReranker() if USE_RERANKER else None

    def _preprocess_query(self, query: str) -> str:
        """Clean and normalize search query."""
        query = ' '.join(query.split())
        query = re.sub(r'[^\w\s\'-]', ' ', query)
        return query.strip()

    def _calculate_text_overlap(self, query: str, title: str, content: str) -> float:
        """Calculate text overlap score."""
        query_lower = query.lower()
        query_terms = set(query_lower.split())

        title_lower = title.lower()
        content_lower = content.lower()
        text_lower = f"{title_lower} {content_lower}"

        matches = sum(1 for term in query_terms if term in text_lower)

        if len(query_terms) == 0:
            return 0.0

        return matches / len(query_terms)

    def reciprocal_rank_fusion(
        self,
        semantic_results: List[Dict],
        keyword_results: List[Dict],
        k: int = 60
    ) -> List[Dict]:
        """Combine semantic and keyword results using RRF."""
        scores = {}
        details = {}

        for rank, result in enumerate(semantic_results, 1):
            article_id = result['id']
            semantic_score = result.get('score', 0)
            rrf_score = (1 / (k + rank)) * SEMANTIC_WEIGHT

            scores[article_id] = scores.get(article_id, 0) + rrf_score
            if article_id not in details:
                details[article_id] = {}
            details[article_id]['semantic_score'] = semantic_score
            details[article_id]['semantic_rank'] = rank

        for rank, result in enumerate(keyword_results, 1):
            article_id = result['id']
            rrf_score = (1 / (k + rank)) * KEYWORD_WEIGHT

            scores[article_id] = scores.get(article_id, 0) + rrf_score
            if article_id not in details:
                details[article_id] = {}
            details[article_id]['keyword_rank'] = rank

        ranked_ids = sorted(scores.keys(), key=lambda x: scores[x], reverse=True)

        fused_results = []
        for article_id in ranked_ids:
            article = self.db.get_article_by_id(article_id)
            if article:
                article['fusion_score'] = scores[article_id]
                article['semantic_score'] = details[article_id].get('semantic_score', 0)
                article['semantic_rank'] = details[article_id].get('semantic_rank', 999)
                article['keyword_rank'] = details[article_id].get('keyword_rank', 999)
                fused_results.append(article)

        return fused_results

    def semantic_search(self, query: str, top_k: int = 20) -> List[Dict]:
        """Semantic search with reranking."""
        try:
            processed_query = self._preprocess_query(query)
            results = self.vector_store.search(processed_query, top_k=top_k * 2)

            enriched_results = []
            for result in results:
                article = self.db.get_article_by_id(result['id'])
                if article:
                    overlap_score = self._calculate_text_overlap(
                        processed_query,
                        article['title'],
                        article['content']
                    )

                    semantic_score = result['score']
                    final_score = semantic_score * 0.85 + overlap_score * 0.15

                    article['semantic_score'] = final_score
                    article['base_semantic_score'] = semantic_score
                    article['overlap_score'] = overlap_score
                    enriched_results.append(article)

            enriched_results.sort(key=lambda x: x['semantic_score'], reverse=True)

            if self.reranker and self.reranker.enabled and len(enriched_results) > 1:
                return self.reranker.rerank(processed_query, enriched_results, top_k)
            return enriched_results[:top_k]

        except Exception as e:
            logger.error(f"Semantic search error: {e}")
            return []

    def keyword_search(self, query: str, top_k: int = 20) -> List[Dict]:
        """Full-text keyword search."""
        try:
            processed_query = self._preprocess_query(query)
            results = self.db.keyword_search(processed_query, limit=top_k)

            for result in results:
                result['keyword_rank'] = result.get('rank', 0)

            return results
        except Exception as e:
            logger.error(f"Keyword search error: {e}")
            return []

    def hybrid_search(self, query: str, top_k: int = 10) -> List[Dict]:
        """Hybrid search combining semantic and keyword results."""
        fetch_k = min(top_k * 4, 80)

        semantic_results = self.semantic_search(query, top_k=fetch_k)
        keyword_results = self.keyword_search(query, top_k=fetch_k)

        if not semantic_results and not keyword_results:
            return []

        if not semantic_results:
            if self.reranker and self.reranker.enabled:
                return self.reranker.rerank(query, keyword_results, top_k=top_k)
            return keyword_results[:top_k]

        if not keyword_results:
            return semantic_results[:top_k]

        fused_results = self.reciprocal_rank_fusion(
            semantic_results,
            keyword_results,
            k=60
        )

        if self.reranker and self.reranker.enabled and len(fused_results) > 1:
            processed_query = self._preprocess_query(query)
            return self.reranker.rerank(processed_query, fused_results, top_k=top_k)

        return fused_results[:top_k]

    def get_stats(self) -> Dict:
        return {
            'total_articles': self.db.get_article_count(),
            'vector_count': self.vector_store.get_count()
        }
