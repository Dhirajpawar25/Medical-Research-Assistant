"""
FastAPI Server for Medical Research Assistant
Agentic RAG with LangGraph, Ollama, and PubMed integration.
"""

import logging
from contextlib import asynccontextmanager
from typing import Dict, List, Any

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.core.config import get_settings, configure_langsmith, log_startup_info
from app.agents.graph import execute_research_workflow

# Configure logging and LangSmith
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
settings = get_settings()
configure_langsmith()


# ============================================================================
# PYDANTIC MODELS
# ============================================================================

class ChatRequest(BaseModel):
    """Request model for chat/research queries."""
    
    query: str = Field(..., description="Medical research question", min_length=5, max_length=500)
    session_id: str = Field(default="", description="Optional session ID for history tracking")


class SourceReference(BaseModel):
    """Data model for a research source."""
    
    pmid: str
    title: str
    authors: List[str]
    published_date: str
    journal: str
    mesh_terms: List[str]
    relevance_score: float
    url: str
    grade: str


class ChatResponse(BaseModel):
    """Response model for chat endpoint."""
    
    query: str
    final_report: str
    sources: List[Dict[str, Any]]
    reasoning_trace: List[Dict[str, Any]]
    model_used: str


# ============================================================================
# LIFESPAN MANAGEMENT
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage FastAPI app lifecycle.
    
    Startup:
    - Initialize services
    - Configure LangSmith
    - Log startup info
    
    Shutdown:
    - Cleanup resources
    """
    
    # ========== STARTUP ==========
    log_startup_info()
    logger.info("✅ Medical Research Assistant API initialized")
    
    yield
    
    # ========== SHUTDOWN ==========
    logger.info("👋 Shutting down Medical Research Assistant API...")


# ============================================================================
# CREATE FASTAPI APP
# ============================================================================

app = FastAPI(
    title="Medical Research Assistant API",
    description="🏥 Agentic RAG powered by LangGraph, Ollama, and PubMed. For medical professionals and researchers.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    openapi_url="/openapi.json"
)

# ============================================================================
# MIDDLEWARE CONFIGURATION
# ============================================================================

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


# ============================================================================
# ENDPOINTS
# ============================================================================

@app.get("/health", tags=["System"])
async def health_check() -> Dict[str, Any]:
    """
    Health check endpoint.
    
    Returns:
        Status and service information
    """
    return {
        "status": "healthy",
        "service": "Medical Research Assistant",
        "version": "1.0.0",
        "ollama_model": settings.OLLAMA_MODEL,
        "langsmith_enabled": settings.LANGSMITH_ENABLED
    }


@app.get("/config", tags=["System"])
async def get_config() -> Dict[str, Any]:
    """
    Get current configuration (non-sensitive).
    
    Returns:
        Application configuration
    """
    return {
        "app_name": settings.APP_NAME,
        "app_version": settings.APP_VERSION,
        "debug": settings.DEBUG,
        "ollama_model": settings.OLLAMA_MODEL,
        "ollama_base_url": settings.OLLAMA_BASE_URL,
        "mongodb_db_name": settings.MONGODB_DB_NAME,
        "langsmith_enabled": settings.LANGSMITH_ENABLED,
        "langsmith_project": settings.LANGSMITH_PROJECT if settings.LANGSMITH_ENABLED else None
    }


@app.post("/api/chat", response_model=ChatResponse, tags=["Research"])
async def chat(request: ChatRequest) -> ChatResponse:
    """
    🔬 Medical Research Chat Endpoint
    
    Execute the Agentic RAG workflow:
    1. Retriever: Fetch abstracts from PubMed
    2. Grader: Filter and rank by relevance
    3. Summarizer: Generate medical report
    
    Request:
    ```json
    {
        "query": "What are the latest treatments for type 2 diabetes?"
    }
    ```
    
    Response includes:
    - final_report: Synthesized medical findings
    - sources: Ranked and graded PubMed articles
    - reasoning_trace: Node execution trace
    
    Args:
        request: ChatRequest with medical query
        
    Returns:
        ChatResponse with report, sources, and trace
        
    Raises:
        HTTPException: On invalid input or execution errors
    """
    
    try:
        logger.info(f"📨 Received query: {request.query}")
        
        # Validate query
        if len(request.query.strip()) < 5:
            raise HTTPException(
                status_code=400,
                detail="Query must be at least 5 characters long"
            )
        
        # Execute research workflow
        logger.info("🚀 Executing research workflow...")
        result = await execute_research_workflow(request.query)
        
        # Build response
        response = ChatResponse(
            query=request.query,
            final_report=result["final_report"],
            sources=result["graded_sources"],
            reasoning_trace=result["reasoning_trace"],
            model_used=settings.OLLAMA_MODEL
        )
        
        logger.info(f"✅ Chat response prepared: {len(result['graded_sources'])} sources cited")
        
        return response
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error processing request: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error processing research request: {str(e)}"
        )


@app.post("/api/research", response_model=ChatResponse, tags=["Research"])
async def research(request: ChatRequest) -> ChatResponse:
    """
    Alternative endpoint for research queries (alias for /api/chat).
    
    Args:
        request: ChatRequest with medical query
        
    Returns:
        ChatResponse with research findings
    """
    return await chat(request)


# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Handle HTTP exceptions."""
    return {
        "error": exc.detail,
        "status_code": exc.status_code
    }


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle general exceptions."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return {
        "error": "Internal server error",
        "status_code": 500
    }


# ============================================================================
# ROOT ENDPOINT
# ============================================================================

@app.get("/", tags=["System"])
async def root() -> Dict[str, Any]:
    """
    Root endpoint with API information.
    
    Returns:
        API metadata and available endpoints
    """
    return {
        "name": "Medical Research Assistant API",
        "version": "1.0.0",
        "description": "Agentic RAG powered by LangGraph, Ollama, and PubMed",
        "endpoints": {
            "health": "/health",
            "config": "/config",
            "chat": "/api/chat [POST]",
            "research": "/api/research [POST]",
            "docs": "/docs"
        },
        "technology_stack": {
            "framework": "FastAPI",
            "workflow_engine": "LangGraph",
            "llm": "Ollama (Llama 3)",
            "data_sources": ["PubMed", "NCBI"],
            "monitoring": "LangSmith"
        }
    }


# ============================================================================
# STARTUP/SHUTDOWN EVENTS
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Execute on app startup."""
    logger.info("🚀 FastAPI application starting...")


@app.on_event("shutdown")
async def shutdown_event():
    """Execute on app shutdown."""
    logger.info("🛑 FastAPI application shutting down...")


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info",
        reload=settings.DEBUG
    )
