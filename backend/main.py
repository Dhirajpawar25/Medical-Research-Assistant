"""
FastAPI Server for Medical Research Assistant
Agentic RAG with LangGraph, a hosted LLM, and PubMed integration.
"""

import logging
from contextlib import asynccontextmanager
from typing import Dict, List, Any, Optional
from datetime import datetime
import uuid

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.core.config import get_settings, configure_langsmith, log_startup_info
from app.db.inference_jobs import InferenceJobDB
from app.agents.graph import execute_research_workflow
from app.db.mongo import get_mongodb_client, close_mongodb_client

# Configure logging and LangSmith
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
settings = get_settings()
configure_langsmith()


# ============================================================================
# CONVERSATION MANAGER
# ============================================================================

class ConversationManager:
    """Manages conversation history per session."""
    
    def __init__(self):
        self.sessions: Dict[str, List[Dict[str, str]]] = {}
    
    def get_or_create_session(self, session_id: str = "") -> str:
        """Get existing session or create new one."""
        if not session_id:
            session_id = str(uuid.uuid4())
        if session_id not in self.sessions:
            self.sessions[session_id] = []
        return session_id
    
    def add_to_history(self, session_id: str, role: str, content: str) -> None:
        """Add message to conversation history."""
        if session_id not in self.sessions:
            self.sessions[session_id] = []
        self.sessions[session_id].append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })
    
    def get_history(self, session_id: str) -> List[Dict[str, str]]:
        """Get conversation history for session."""
        return self.sessions.get(session_id, [])
    
    def get_context_summary(self, session_id: str) -> str:
        """Build context summary from previous messages."""
        history = self.get_history(session_id)
        if not history:
            return ""
        
        context_lines = ["## Conversation History"]
        for msg in history[-5:]:  # Last 5 messages for context
            role_label = "USER" if msg["role"] == "user" else "ASSISTANT"
            context_lines.append(f"**{role_label}**: {msg['content'][:200]}")
        
        return "\n".join(context_lines)


conversation_manager = ConversationManager()


# ============================================================================
# PYDANTIC MODELS
# ============================================================================

class ChatRequest(BaseModel):
    """Request model for chat/research queries."""
    
    query: str = Field(..., description="Medical research question", min_length=5, max_length=500)
    session_id: str = Field(default="", description="Optional session ID for conversation history")
    conversation_history: List[Dict[str, Any]] = Field(default_factory=list, description="Previous messages in conversation with context")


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
    """Response model for chat endpoint (with async job_id)."""
    
    query: str
    final_report: str
    sources: List[Dict[str, Any]]
    reasoning_trace: List[Dict[str, Any]]
    model_used: str
    inference_job_id: Optional[str] = None  # Job ID for polling summary (new)


class InferenceJobResponse(BaseModel):
    """Response model for inference job polling endpoint."""
    
    job_id: str
    status: str  # "pending", "processing", "completed", "failed"
    result: Optional[str] = None  # Final summary (when completed)
    error: Optional[str] = None  # Error message (if failed)
    created_at: str
    started_at: Optional[str] = None
    completed_at: Optional[str] = None


# ============================================================================
# LIFESPAN MANAGEMENT
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage FastAPI app lifecycle.
    
    Startup:
    - Initialize MongoDB
    - Configure LangSmith
    - Log startup info
    
    Shutdown:
    - Close MongoDB connection
    """
    
    # ========== STARTUP ==========
    log_startup_info()
    
    # Initialize MongoDB
    db_client = None
    try:
        db_client = await get_mongodb_client()
        logger.info(f"✅ MongoDB connected: {settings.MONGODB_URL}")
        
        # Store in app state for access in endpoints
        app.state.db_client = db_client
        app.state.job_db = InferenceJobDB(db_client)
        
    except Exception as e:
        logger.warning(f"⚠️  MongoDB connection failed (non-critical for local dev): {e}")
        app.state.db_client = None
        app.state.job_db = InferenceJobDB(None)  # Use in-memory fallback
    
    # Optional background inference worker for self-hosted deployments
    app.state.worker_task = None
    if settings.ENABLE_BACKGROUND_WORKER:
        try:
            from app.core.inference_worker import start_inference_worker

            worker_task = await start_inference_worker(db_client=db_client)
            app.state.worker_task = worker_task
            logger.info("✅ Inference worker started")
        except Exception as e:
            logger.error(f"❌ Failed to start inference worker: {e}")
    
    logger.info("✅ Medical Research Assistant API initialized")
    
    yield
    
    # ========== SHUTDOWN ==========
    logger.info("👋 Shutting down Medical Research Assistant API...")
    
    if settings.ENABLE_BACKGROUND_WORKER:
        try:
            from app.core.inference_worker import stop_inference_worker

            await stop_inference_worker()
            logger.info("✅ Inference worker stopped")
        except Exception as e:
            logger.error(f"⚠️  Error stopping worker: {e}")
    
    # Close MongoDB connection
    try:
        close_mongodb_client()
        logger.info("✅ MongoDB connection closed")
    except Exception as e:
        logger.error(f"⚠️  Error closing MongoDB: {e}")


# ============================================================================
# CREATE FASTAPI APP
# ============================================================================

app = FastAPI(
    title="Medical Research Assistant API",
    description="🏥 Agentic RAG powered by LangGraph, a hosted LLM, and PubMed. For medical professionals and researchers.",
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
        "llm_provider": settings.LLM_PROVIDER,
        "llm_model": settings.LLM_MODEL,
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
        "llm_provider": settings.LLM_PROVIDER,
        "llm_model": settings.LLM_MODEL,
        "llm_base_url": settings.LLM_BASE_URL,
        "mongodb_db_name": settings.MONGODB_DB_NAME,
        "langsmith_enabled": settings.LANGSMITH_ENABLED,
        "langsmith_project": settings.LANGSMITH_PROJECT if settings.LANGSMITH_ENABLED else None
    }


@app.post("/api/chat", response_model=ChatResponse, tags=["Research"])
async def chat(request: ChatRequest) -> ChatResponse:
    """
    🔬 Medical Research Chat Endpoint
    
    Execute the Agentic RAG workflow with hosted LLM inference:
    1. Retriever: Fetch abstracts from PubMed (CPU, ~1 sec)
    2. Grader: Filter and rank by relevance (CPU, ~0.5 sec)
    3. Summarizer: Generate the report with the configured LLM
    
    **Key Benefits:**
    - Fast response to user without a local model server
    - Works in hosted environments such as Render and Vercel
    - Supports public demo links without local setup
    
    Request:
    ```json
    {
        "query": "What are the latest treatments for type 2 diabetes?",
        "session_id": "optional-session-id"
    }
    ```
    
    Response includes:
    - inference_job_id: UUID to poll for final summary (new)
    - final_report: Status message with job_id
    - sources: Ranked and graded PubMed articles
    - reasoning_trace: Node execution trace
    
    Args:
        request: ChatRequest with medical query and optional history
        
    Returns:
        ChatResponse with job_id for polling, sources, and execution trace
        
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
        
        # Manage session and conversation history
        session_id = conversation_manager.get_or_create_session(request.session_id)
        context_summary = conversation_manager.get_context_summary(session_id)
        
        # Execute research workflow (async, non-blocking summarizer)
        logger.info("🚀 Executing research workflow...")
        result = await execute_research_workflow(
            request.query,
            conversation_context=context_summary,
            db_client=getattr(app.state, 'db_client', None)
        )
        
        # Store in conversation history
        conversation_manager.add_to_history(session_id, "user", request.query)
        conversation_manager.add_to_history(session_id, "assistant", result["final_report"])
        
        # Build response with job_id
        response = ChatResponse(
            query=request.query,
            final_report=result["final_report"],
            sources=result["graded_sources"],
            reasoning_trace=result["reasoning_trace"],
            model_used=settings.LLM_MODEL,
            inference_job_id=result.get("inference_job_id")  # Include job_id for polling
        )
        
        job_id = result.get("inference_job_id")
        logger.info(f"✅ Chat response prepared: {len(result['graded_sources'])} sources cited")
        if job_id:
            logger.info(f"📌 Summary generation queued (job_id: {job_id})")
        logger.info(f"📌 Session ID: {session_id}")
        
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


@app.get("/api/inference/{job_id}", response_model=InferenceJobResponse, tags=["Research"])
async def get_inference_status(job_id: str) -> InferenceJobResponse:
    """
    ⏳ Poll for Inference Job Status and Results
    
    Use this endpoint to check if GPU inference has completed and retrieve the summary.
    
    Workflow:
    1. After POST /api/chat, client gets `inference_job_id`
    2. Client polls this endpoint every 2-3 seconds with the job_id
    3. When status becomes "completed", `result` field contains the final summary
    4. If status is "failed", `error` field contains error details
    
    Response statuses:
    - "pending": Job waiting in queue
    - "processing": GPU inference in progress
    - "completed": Summary ready in `result` field
    - "failed": Error occurred, see `error` field
    
    Example polling (JavaScript):
    ```javascript
    const jobId = response.inference_job_id;
    const pollInterval = setInterval(async () => {
        const status = await fetch(`/api/inference/${jobId}`).then(r => r.json());
        if (status.status === 'completed') {
            console.log('Summary:', status.result);
            clearInterval(pollInterval);
        } else if (status.status === 'failed') {
            console.error('Error:', status.error);
            clearInterval(pollInterval);
        }
    }, 2000);
    ```
    
    Args:
        job_id: UUID of the inference job (from chat response)
        
    Returns:
        InferenceJobResponse with status and result (if available)
        
    Raises:
        HTTPException: If job not found (404) or server error (500)
    """
    
    try:
        logger.info(f"🔍 Polling job status: {job_id}")
        
        # Get job from database
        job_db = getattr(app.state, 'job_db', None)
        if not job_db:
            raise HTTPException(
                status_code=500,
                detail="Job database not available"
            )
        
        job = await job_db.get_job(job_id)
        
        if not job:
            logger.warning(f"⚠️  Job not found: {job_id}")
            raise HTTPException(
                status_code=404,
                detail=f"Job {job_id} not found"
            )
        
        # Extract ISO format dates, handle None values
        created_at = job.get('created_at')
        if created_at and hasattr(created_at, 'isoformat'):
            created_at = created_at.isoformat()
        else:
            created_at = str(created_at) if created_at else None
        
        started_at = job.get('started_at')
        if started_at and hasattr(started_at, 'isoformat'):
            started_at = started_at.isoformat()
        else:
            started_at = str(started_at) if started_at else None
        
        completed_at = job.get('completed_at')
        if completed_at and hasattr(completed_at, 'isoformat'):
            completed_at = completed_at.isoformat()
        else:
            completed_at = str(completed_at) if completed_at else None
        
        response = InferenceJobResponse(
            job_id=job_id,
            status=job.get('status', 'unknown'),
            result=job.get('result'),
            error=job.get('error'),
            created_at=created_at,
            started_at=started_at,
            completed_at=completed_at
        )
        
        logger.debug(f"✅ Job status: {response.status}")
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error retrieving job {job_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving job status: {str(e)}"
        )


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
        "description": "Agentic RAG powered by LangGraph, a hosted LLM, and PubMed",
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
            "llm": "Hosted cloud LLM",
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
