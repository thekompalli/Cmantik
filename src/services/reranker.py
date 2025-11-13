import cohere
from typing import List, Dict
from src.config import COHERE_API_KEY, COHERE_MODEL, USE_RERANKER
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CohereReranker:
    """Cohere reranker for improved search relevance. This is the best out there."""

    def __init__(self, api_key: str = None, model: str = None):
        self.api_key = api_key or COHERE_API_KEY
        self.model = model or COHERE_MODEL
        self.enabled = USE_RERANKER and bool(self.api_key)

        if self.enabled:
            try:
                self.client = cohere.Client(self.api_key)
                logger.info(f"Cohere Reranker initialized with model: {self.model}")
            except Exception as e:
                logger.error(f"Failed to initialize Cohere client: {e}")
                self.enabled = False
        else:
            logger.warning("Cohere Reranker is disabled (no API key or USE_RERANKER=False)")
            self.client = None

    def rerank(
        self,
        query: str,
        documents: List[Dict],
        top_k: int = None,
        return_documents: bool = True
    ) -> List[Dict]:
        """Rerank documents using Cohere API."""
        if not self.enabled or not documents:
            logger.warning("Reranker disabled or no documents provided, returning original order")
            return documents

        try:
            doc_texts = []
            for doc in documents:
                text = f"{doc.get('title', '')} {doc.get('content', '')}"
                doc_texts.append(text)

            logger.info(f"Reranking {len(documents)} documents")

            response = self.client.rerank(
                query=query,
                documents=doc_texts,
                top_n=top_k if top_k else len(documents),
                model=self.model,
                return_documents=return_documents
            )

            reranked_docs = []
            for result in response.results:
                idx = result.index
                score = result.relevance_score

                doc = documents[idx].copy()
                doc['rerank_score'] = score
                doc['rerank_position'] = len(reranked_docs) + 1

                if 'semantic_score' not in doc:
                    doc['original_score'] = doc.get('fusion_score', doc.get('semantic_score', 0))

                reranked_docs.append(doc)

            logger.info(f"Reranking complete")

            return reranked_docs

        except Exception as e:
            logger.error(f"Reranking failed: {e}")
            return documents

    def rerank_with_comparison(
        self,
        query: str,
        documents: List[Dict],
        top_k: int = 10
    ) -> Dict:
        """Rerank and return comparison statistics."""
        if not self.enabled:
            return {
                'reranked_results': documents[:top_k],
                'original_results': documents[:top_k],
                'changes': 0,
                'reranker_enabled': False
            }

        reranked = self.rerank(query, documents, top_k)

        changes = 0
        for i, doc in enumerate(reranked[:top_k]):
            original_idx = documents.index(doc) if doc in documents else -1
            if original_idx != i:
                changes += 1

        return {
            'reranked_results': reranked,
            'original_results': documents[:top_k],
            'changes': changes,
            'reranker_enabled': True,
            'model': self.model
        }
