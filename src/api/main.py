from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import List, Dict, Optional
from cachetools import TTLCache
import hashlib
from src.config import DEFAULT_TOP_K, MAX_TOP_K, CACHE_MAX_SIZE, CACHE_TTL_SECONDS, HOST, PORT, BASE_DIR
from src.services.search_service import SearchService
from src.services.ingestion_service_simple import SimpleIngestionService
from src.services.linkup_service import LinkupService
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Gossip Semantic Search")

search_service = None
ingestion_service = None
linkup_service = None
query_cache = TTLCache(maxsize=CACHE_MAX_SIZE, ttl=CACHE_TTL_SECONDS)

@app.on_event("startup")
async def startup_event():
    global search_service, ingestion_service, linkup_service

    try:
        logger.info("Initializing search service...")
        search_service = SearchService()

        logger.info("Initializing Linkup service...")
        linkup_service = LinkupService()

        logger.info("Starting ingestion service...")
        ingestion_service = SimpleIngestionService()
        ingestion_service.start()

        logger.info("Application startup complete")
    except Exception as e:
        logger.error(f"Error during startup: {e}")

@app.on_event("shutdown")
async def shutdown_event():
    if ingestion_service:
        ingestion_service.stop()
    logger.info("Application shutdown complete")

class SearchRequest(BaseModel):
    query: str
    top_k: int = Field(default=DEFAULT_TOP_K, le=MAX_TOP_K)
    search_type: str = Field(default="hybrid")

class SearchResponse(BaseModel):
    results: List[Dict]
    count: int
    cached: bool = False
    search_type: str

def get_cache_key(query: str, top_k: int, search_type: str) -> str:
    key_string = f"{query}:{top_k}:{search_type}"
    return hashlib.md5(key_string.encode()).hexdigest()

@app.post("/api/search", response_model=SearchResponse)
async def search(request: SearchRequest):
    if not search_service:
        raise HTTPException(status_code=503, detail="Search service not initialized")

    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")

    cache_key = get_cache_key(request.query, request.top_k, request.search_type)

    if cache_key in query_cache:
        logger.info(f"Cache hit for query: {request.query}")
        cached_results = query_cache[cache_key]
        return SearchResponse(
            results=cached_results,
            count=len(cached_results),
            cached=True,
            search_type=request.search_type
        )

    try:
        if request.search_type == "hybrid":
            results = search_service.hybrid_search(request.query, request.top_k)
        elif request.search_type == "semantic":
            results = search_service.semantic_search(request.query, request.top_k)
        elif request.search_type == "keyword":
            results = search_service.keyword_search(request.query, request.top_k)
        else:
            raise HTTPException(status_code=400, detail="Invalid search_type")

        query_cache[cache_key] = results

        return SearchResponse(
            results=results,
            count=len(results),
            cached=False,
            search_type=request.search_type
        )
    except Exception as e:
        logger.error(f"Search error: {e}")
        raise HTTPException(status_code=500, detail=f"Search error: {str(e)}")

@app.get("/api/stats")
async def get_stats():
    if not search_service:
        raise HTTPException(status_code=503, detail="Search service not initialized")

    return search_service.get_stats()

@app.get("/health")
async def health_check():
    stats = search_service.get_stats() if search_service else {}

    return {
        "status": "healthy",
        "search_service_loaded": search_service is not None,
        "ingestion_service_running": ingestion_service is not None,
        "cache_size": len(query_cache),
        **stats
    }

@app.post("/api/trigger-fetch")
async def trigger_fetch(background_tasks: BackgroundTasks):
    if not ingestion_service:
        raise HTTPException(status_code=503, detail="Ingestion service not initialized")

    background_tasks.add_task(ingestion_service.fetch_and_process_new_articles)
    return {"message": "RSS fetch triggered"}

class SummarizeRequest(BaseModel):
    title: str
    url: str
    depth: str = Field(default="standard")

@app.post("/api/summarize")
async def summarize_article(request: SummarizeRequest):
    if not linkup_service:
        raise HTTPException(status_code=503, detail="Linkup service not initialized")

    if not linkup_service.enabled:
        raise HTTPException(status_code=503, detail="Linkup service is disabled")

    try:
        result = linkup_service.summarize_article(
            title=request.title,
            url=request.url,
            depth=request.depth
        )

        if result and result.get('success'):
            return result
        else:
            raise HTTPException(
                status_code=500,
                detail=result.get('summary', 'Failed to generate summary') if result else 'Failed to generate summary'
            )

    except Exception as e:
        logger.error(f"Summarize error: {e}")
        raise HTTPException(status_code=500, detail=f"Summarization error: {str(e)}")

@app.get("/")
async def root():
    return FileResponse(str(BASE_DIR / "static" / "index.html"))

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=HOST, port=PORT)
