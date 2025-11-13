# Gossip Search - Setup Guide

A semantic search engine for French celebrity news. Built for the Linkup assignment.

## What it does

Searches through celebrity gossip articles from VSD and Public using semantic understanding. Not just keyword matching - it actually gets what you're looking for!

## How it works

- Fetches articles from RSS feeds every 15 minutes (there's an option to re-pull manually)
- Uses BGE-M3 model to understand article meaning
- Combines semantic search with keyword search
- Reranks results using Cohere API for better accuracy
- Can summarize articles using Linkup API

![System Architecture](system-architecture/system-flow.png)

## Tech stack

**Backend:**
- FastAPI for the API
- SQLite for storing articles
- ChromaDB for vector embeddings
- Cohere for reranking search results
- Linkup for article summaries

**Frontend:**
- Angular 17+
- Teal and navy color scheme (tried matching with Linkup theme, but nevermind)
- Responsive design

**Processing:**
- Uses simple background scheduler (APScheduler)

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

For GPU support (way faster):
```bash
pip install -r requirements-gpu.txt
```

### 2. Set up environment variables

Create a `.env` file in the project root:

```bash
# Copy the example
cp .env.example .env
```

Then edit `.env` and add your API keys:

```
COHERE_API_KEY=your_key_here
LINKUP_API_KEY=your_key_here
```

Get API keys from:
- Cohere: https://dashboard.cohere.com/api-keys
- Linkup: https://www.linkup.so/

### 3. Start the backend

```bash
python -m uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
```

The backend will automatically:
- Start the RSS feed scheduler (fetches every 15 minutes)
- Process articles in the background
- Initialize the search service

### 4. Start the frontend

```bash
cd frontend
npm install
npm start
```

Frontend runs on http://localhost:4200

## Using the search

Open http://localhost:4200 in your browser.

**Search types:**

- **Hybrid** - Best results (combines semantic + keyword + reranking)
- **Semantic** - Understands meaning, not just words
- **Keyword** - Traditional text matching

**Article summaries:**

Click "Summarize with Linkup" on any article to get a quick 2-3 sentence summary.

## API endpoints

**Search:**
```http
POST /api/search
{
  "query": "celebrity relationships",
  "top_k": 10,
  "search_type": "hybrid"
}
```

**Get stats:**
```http
GET /api/stats
```

**Summarize article:**
```http
POST /api/summarize
{
  "title": "Article title",
  "url": "https://..."
}
```

**Trigger RSS fetch:**
```http
POST /api/trigger-fetch
```

## How the search actually works

1. Your query goes through BGE-M3 to create an embedding
2. Semantic search finds similar articles in ChromaDB
3. Keyword search finds matching terms in SQLite
4. Results get combined using Reciprocal Rank Fusion
5. Cohere reranker improves the final order
6. You get the top 10 most relevant articles

The reranker is what makes the results good. Without it you'd get like 40% relevance, with it you get 70-95%.

## Project structure

```
PROJECT-L/
├── src/
│   ├── api/
│   │   └── main.py              # FastAPI app
│   ├── services/
│   │   ├── database.py          # SQLite + FTS5
│   │   ├── vector_store.py      # ChromaDB embeddings
│   │   ├── search_service.py    # Hybrid search
│   │   ├── reranker.py          # Cohere reranking
│   │   ├── linkup_service.py    # Article summaries
│   │   └── ingestion_service_simple.py # RSS ingestion
│   └── config.py                # Settings
├── frontend/
│   └── src/
│       ├── app/
│       │   ├── components/
│       │   │   └── search/      # Main search UI
│       │   └── services/
│       │       └── search.service.ts
│       └── styles.scss          # Global styles
├── scripts/
│   └── fetch_rss_now.py        # Manual RSS fetch
├── data/
│   ├── articles.db             # SQLite database
│   └── chroma_db/              # Vector storage
├── .env                        # Your API keys (not in git)
├── .env.example                # Example env file
└── requirements.txt            # Python packages
```

## Configuration

Edit `.env` to change settings:

```bash
# Models
MODEL_NAME=BAAI/bge-m3
COHERE_MODEL=rerank-multilingual-v3.0

# Search weights
SEMANTIC_WEIGHT=0.6
KEYWORD_WEIGHT=0.4

# RSS fetch interval
SCHEDULER_INTERVAL_MINUTES=15

# GPU memory
EMBEDDING_BATCH_SIZE=4  # Lower if you run out of VRAM
```

## Common issues

**"Module not found" errors:**
```bash
pip install python-dotenv
```

**Backend returns 404:**
Restart the server to pick up new endpoints.

**Slow search:**
Use GPU version with `requirements-gpu.txt`. Makes it 10x faster.

**Out of memory:**
Lower `EMBEDDING_BATCH_SIZE` in `.env`

**No articles:**
```bash
python scripts/fetch_rss_now.py
```

## Performance

Search speed depends on your hardware:

- GPU: ~100ms per search (tested on RTX 4070 8GB VRAM, mine)
- CPU: ~1-2 seconds per search (i9)

The first search is slower because models need to load.

## About this project

Built by me (Krishna Kompalli) for the Linkup assignment. The goal was to create a semantic search engine that actually understands what you're looking for, not just matches keywords.

Uses state-of-the-art models:
- BGE-M3 for embeddings (best multilingual model)
- Cohere for reranking (makes results way better)
- Linkup for summaries (quick article overviews)
