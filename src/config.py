from pathlib import Path
import os
from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent.parent

load_dotenv(BASE_DIR / '.env')

MODEL_NAME = os.getenv("MODEL_NAME", "BAAI/bge-m3")

COHERE_API_KEY = os.getenv("COHERE_API_KEY")
COHERE_MODEL = os.getenv("COHERE_MODEL", "rerank-multilingual-v3.0")
USE_RERANKER = os.getenv("USE_RERANKER", "True").lower() == "true"

LINKUP_API_KEY = os.getenv("LINKUP_API_KEY")
LINKUP_API_URL = os.getenv("LINKUP_API_URL", "https://api.linkup.so/v1/search")

DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "articles.db"
CHROMA_PATH = DATA_DIR / "chroma_db"

RSS_FEEDS = {
    "vsd": [
        "https://vsd.fr/feed",
        "https://vsd.fr/category/people/feed",
        "https://vsd.fr/category/television/feed",
        "https://vsd.fr/category/cinema/feed",
        "https://vsd.fr/category/musique/feed",
    ],
    "public": [
        "https://www.public.fr/feed",
        "https://www.public.fr/category/people/feed",
        "https://www.public.fr/category/television/feed",
        "https://www.public.fr/category/cinema/feed",
        "https://www.public.fr/category/musique/feed",
    ]
}

SCHEDULER_INTERVAL_MINUTES = 15

REDIS_HOST = "localhost"
REDIS_PORT = 6379
REDIS_DB = 0

NUM_WORKERS = 3

EMBEDDING_BATCH_SIZE = 4  # Reduced for GPU memory constraints (8GB VRAM)

DEFAULT_TOP_K = 10
MAX_TOP_K = 50

CACHE_TTL_SECONDS = 300
CACHE_MAX_SIZE = 1000

SEMANTIC_WEIGHT = 0.6
KEYWORD_WEIGHT = 0.4

HOST = "0.0.0.0"
PORT = 8000
