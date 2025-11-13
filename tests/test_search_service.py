import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.services.database import ArticleDatabase
from src.services.vector_store import VectorStore
from src.services.search_service import SearchService
import tempfile
import shutil

@pytest.fixture
def temp_db():
    temp_dir = tempfile.mkdtemp()
    db_path = Path(temp_dir) / "test.db"
    yield db_path
    shutil.rmtree(temp_dir)

@pytest.fixture
def sample_articles():
    return [
        {
            'url': 'https://test.com/1',
            'title': 'Marion Cotillard gagne un Oscar',
            'content': 'L\'actrice française Marion Cotillard a remporté l\'Oscar pour son rôle dans La Môme.',
            'category': 'cinema',
            'published': '2025-01-01',
            'author': 'Krishna',
            'source': 'vsd'
        },
        {
            'url': 'https://test.com/2',
            'title': 'Star Academy : le grand retour',
            'content': 'L\'émission Star Academy fait son retour sur TF1 avec de nouveaux candidats.',
            'category': 'television',
            'published': '2025-01-02',
            'author': 'Krishna',
            'source': 'public'
        },
        {
            'url': 'https://test.com/3',
            'title': 'Festival de Cannes 2025',
            'content': 'Le Festival de Cannes présente sa sélection officielle pour cette année.',
            'category': 'cinema',
            'published': '2025-01-03',
            'author': 'Krishna',
            'source': 'vsd'
        }
    ]

def test_database_creation(temp_db):
    db = ArticleDatabase(temp_db)
    assert db.get_article_count() == 0

def test_insert_and_retrieve(temp_db, sample_articles):
    db = ArticleDatabase(temp_db)

    article_id = db.insert_article(sample_articles[0])
    assert article_id is not None

    article = db.get_article_by_id(article_id)
    assert article is not None
    assert article['title'] == sample_articles[0]['title']

def test_duplicate_prevention(temp_db, sample_articles):
    db = ArticleDatabase(temp_db)

    id1 = db.insert_article(sample_articles[0])
    id2 = db.insert_article(sample_articles[0])

    assert id1 is not None
    assert id2 is None
    assert db.get_article_count() == 1

def test_keyword_search(temp_db, sample_articles):
    db = ArticleDatabase(temp_db)

    for article in sample_articles:
        db.insert_article(article)

    results = db.keyword_search('Marion Cotillard')
    assert len(results) > 0
    assert 'Marion' in results[0]['title'] or 'Marion' in results[0]['content']

def test_reciprocal_rank_fusion():
    service = SearchService()

    semantic_results = [
        {'id': 1, 'score': 0.9},
        {'id': 2, 'score': 0.8},
        {'id': 3, 'score': 0.7}
    ]

    keyword_results = [
        {'id': 2, 'rank': -1.5},
        {'id': 1, 'rank': -2.0},
        {'id': 4, 'rank': -2.5}
    ]

    fused = service.reciprocal_rank_fusion(semantic_results, keyword_results, k=60)

    assert len(fused) > 0
    assert all('fusion_score' in r for r in fused)

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
