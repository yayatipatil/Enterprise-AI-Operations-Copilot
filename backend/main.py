import logging
import time
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from backend.config import settings

# Setup basic logging config
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("backend.main")

from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        from backend.database.seed import generate_csv_datasets, seed_database
        generate_csv_datasets()
        seed_database()
        logger.info("Database datasets and tables verified/seeded successfully.")
    except Exception as e:
        logger.warning(f"Startup DB seed check encountered error: {e}")
    yield

# Initialize FastAPI App
app = FastAPI(
    title="Enterprise AI Operations Copilot",
    description="Local-first AI assistant with RAG, LangGraph Agent workflows, and Multi-Agent structures.",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



# Request logger middleware with correlation metrics
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    path = request.url.path
    method = request.method
    logger.info(f"Incoming request: {method} {path}")
    
    try:
        response = await call_next(request)
        duration = time.time() - start_time
        logger.info(f"Completed request: {method} {path} - Status: {response.status_code} - Duration: {duration:.4f}s")
        return response
    except Exception as e:
        duration = time.time() - start_time
        logger.error(f"Failed request: {method} {path} - Error: {str(e)} - Duration: {duration:.4f}s", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"detail": "An internal server error occurred. Please check the logs."}
        )

# Import and include routers
from backend.api.chat import router as chat_router
from backend.api.documents import router as doc_router
from backend.api.evaluation import router as eval_router
from backend.api.agents import router as agents_router, multi_agent_router
from backend.api.reports import router as reports_router
from backend.api.mcp import router as mcp_router

app.include_router(chat_router, prefix="/api")
app.include_router(doc_router, prefix="/api")
app.include_router(eval_router, prefix="/api")
app.include_router(agents_router, prefix="/api")
app.include_router(multi_agent_router, prefix="/api")
app.include_router(reports_router, prefix="/api")
app.include_router(mcp_router, prefix="/api")

# Add standard health endpoint
@app.get("/api/health")
async def health_check():
    from backend.rag.vector_store import vector_store
    
    # Check if Chroma collection is accessible
    chroma_ok = False
    chunks_count = 0
    try:
        chunks_count = vector_store.count()
        chroma_ok = True
    except Exception:
        pass
        
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "gemini_api_configured": bool(settings.GEMINI_API_KEY and settings.GEMINI_API_KEY != "your_gemini_api_key_here"),
        "chromadb_connected": chroma_ok,
        "indexed_chunks": chunks_count
    }

# Ensure frontend directories exist for mounting
settings.BASE_DIR.joinpath("frontend", "css").mkdir(parents=True, exist_ok=True)
settings.BASE_DIR.joinpath("frontend", "js").mkdir(parents=True, exist_ok=True)

# Mount frontend files (CSS and JS)
app.mount("/css", StaticFiles(directory=str(settings.BASE_DIR / "frontend" / "css")), name="css")
app.mount("/js", StaticFiles(directory=str(settings.BASE_DIR / "frontend" / "js")), name="js")

# Mount reports endpoint for direct download
app.mount("/reports", StaticFiles(directory=str(settings.REPORTS_DIR)), name="reports")

# Serve UI index page at root
@app.get("/")
async def read_index():
    index_path = settings.BASE_DIR / "frontend" / "index.html"
    if not index_path.exists():
        return JSONResponse(
            status_code=404,
            content={"detail": "Frontend UI 'index.html' not found. Please compile frontend first."}
        )
    return FileResponse(str(index_path))
