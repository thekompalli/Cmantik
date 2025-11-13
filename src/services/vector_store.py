import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Optional
from pathlib import Path
from src.config import CHROMA_PATH, MODEL_NAME, EMBEDDING_BATCH_SIZE
import torch
import os
import numpy as np

os.environ["ANONYMIZED_TELEMETRY"] = "False"

class VectorStore:
    """Vector store for semantic search using embeddings."""
    def __init__(self, persist_directory: Path = None, model_name: str = None):
        self.persist_directory = persist_directory or CHROMA_PATH
        self.persist_directory.mkdir(parents=True, exist_ok=True)

        self.client = chromadb.PersistentClient(
            path=str(self.persist_directory),
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )

        self.collection = self.client.get_or_create_collection(
            name="articles",
            metadata={"hnsw:space": "cosine"}
        )

        device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"Loading model on device: {device}")
        if device == "cuda":
            print(f"GPU: {torch.cuda.get_device_name(0)}")

        self.model = SentenceTransformer(model_name or MODEL_NAME, device=device)

    def add_article(self, article_id: int, title: str, content: str, metadata: Dict):
        """Add single article to vector store."""
        text = f"{title} {content}"
        embedding = self.model.encode([text], normalize_embeddings=True)[0]

        self.collection.add(
            ids=[str(article_id)],
            embeddings=[embedding.tolist()],
            metadatas=[metadata],
            documents=[text]
        )

    def add_articles_batch(self, articles: List[Dict]):
        if not articles:
            return

        ids = [str(a['id']) for a in articles]
        texts = [f"{a['title']} {a['content']}" for a in articles]
        metadatas = [
            {
                'url': a['url'],
                'title': a['title'],
                'source': a['source'],
                'category': a.get('category', ''),
                'author': a.get('author', ''),
                'published': a.get('published', '')
            }
            for a in articles
        ]

        if torch.cuda.is_available():
            torch.cuda.empty_cache()

        embeddings = self.model.encode(
            texts,
            batch_size=EMBEDDING_BATCH_SIZE,
            normalize_embeddings=True,
            show_progress_bar=True
        )

        if torch.cuda.is_available():
            torch.cuda.empty_cache()

        self.collection.add(
            ids=ids,
            embeddings=embeddings.tolist(),
            metadatas=metadatas,
            documents=texts
        )

    def _expand_query(self, query: str) -> List[str]:
        """Expand query with variations."""
        return [query]

    def search(self, query: str, top_k: int = 10, use_expansion: bool = True) -> List[Dict]:
        """Search for similar documents using vector embeddings."""
        fetch_k = min(top_k * 3, 100)

        query_embedding = self.model.encode([query], normalize_embeddings=True)[0]

        results = self.collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=fetch_k
        )

        search_results = []
        if results['ids'] and results['ids'][0]:
            for i, article_id in enumerate(results['ids'][0]):
                distance = results['distances'][0][i]
                base_score = 1 - (distance / 2)
                boosted_score = self._boost_score(base_score)

                search_results.append({
                    'id': int(article_id),
                    'score': boosted_score,
                    'raw_distance': distance,
                    'metadata': results['metadatas'][0][i]
                })

        search_results.sort(key=lambda x: x['score'], reverse=True)
        return search_results[:top_k]

    def _boost_score(self, score: float) -> float:
        """Apply non-linear transformation to scores."""
        if score < 0.3:
            return score * 0.8
        elif score < 0.5:
            return score * 0.9
        else:
            return min(1.0, score ** 0.7)

    def article_exists(self, article_id: int) -> bool:
        try:
            result = self.collection.get(ids=[str(article_id)])
            return len(result['ids']) > 0
        except:
            return False

    def get_count(self) -> int:
        return self.collection.count()

    def delete_article(self, article_id: int):
        try:
            self.collection.delete(ids=[str(article_id)])
        except:
            pass
