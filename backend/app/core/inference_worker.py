"""
Background worker for processing inference jobs.
Subscribes to Pub/Sub queue and executes LLM inference on GPU.
"""

import asyncio
import logging
from typing import Optional, Dict, Any

from app.core.config import get_settings
from app.core.llm import generate_text
from app.core.pubsub_queue import get_pubsub_queue, get_job_store, JobStatus
from app.db.inference_jobs import InferenceJobDB
from app.agents.graph import _build_summarization_prompt, _format_report_with_citations

logger = logging.getLogger(__name__)
settings = get_settings()


class InferenceWorker:
    """
    Background worker that processes inference jobs.
    
    Subscribes to Pub/Sub queue for inference requests.
    Runs LLM inference on the configured provider.
    Updates job status in MongoDB.
    """
    
    def __init__(self, db_client=None, pubsub_queue=None):
        """
        Initialize worker.
        
        Args:
            db_client: MongoDB async client (motor)
            pubsub_queue: PubSubQueue instance
        """
        self.db_client = db_client
        self.db = db_client.db if db_client else None
        self.pubsub_queue = pubsub_queue or get_pubsub_queue()
        self.job_db: Optional[InferenceJobDB] = None
        self.running = False
    
    async def initialize(self) -> None:
        """Initialize worker (set up database, initialize the configured LLM, etc.)."""
        logger.info("🚀 Initializing inference worker...")
        
        # Initialize inference job DB
        if self.db_client:
            self.job_db = InferenceJobDB(self.db_client)
            await self.job_db.initialize()
        
        # Verify configured LLM connectivity
        await self._verify_llm_connectivity()
        
        logger.info("✅ Inference worker initialized")
    
    async def _verify_llm_connectivity(self) -> None:
        """Verify the configured LLM is reachable."""
        try:
            test_response = await generate_text("Hello. Respond with 'OK'.")
            
            if test_response:
                logger.info(f"✅ LLM provider ({settings.LLM_PROVIDER}) is reachable")
            else:
                logger.warning("⚠️  LLM responded but may not be functioning properly")
                
        except Exception as e:
            logger.error(f"❌ Cannot connect to LLM provider at {settings.LLM_BASE_URL}: {e}")
            raise
    
    async def start(self) -> None:
        """
        Start the worker.
        Subscribes to job queue and processes indefinitely.
        """
        if self.running:
            logger.warning("⚠️  Worker is already running")
            return
        
        self.running = True
        logger.info("🔄 Starting inference worker...")
        
        try:
            await self.initialize()
            
            # Subscribe to job queue
            await self.pubsub_queue.subscribe(
                callback=self.process_job,
                max_jobs=None  # Run indefinitely
            )
            
        except asyncio.CancelledError:
            logger.info("Worker cancelled")
        except Exception as e:
            logger.error(f"❌ Worker error: {e}", exc_info=True)
            self.running = False
    
    async def process_job(self, job_data: Dict[str, Any]) -> None:
        """
        Process a single inference job.
        
        Args:
            job_data: Job message from queue
        """
        job_id = job_data.get("job_id")
        query = job_data.get("query")
        top_sources = job_data.get("top_sources", [])
        conversation_context = job_data.get("conversation_context", "")
        
        logger.info(f"⚙️  Processing job {job_id}...")
        
        try:
            # Update job status to processing
            if self.job_db:
                await self.job_db.update_job_status(job_id, "processing")
            
            # Run LLM inference (on GPU)
            summary = await self._generate_summary(
                query,
                top_sources,
                conversation_context
            )
            
            # Update job with result
            if self.job_db:
                await self.job_db.update_job_status(
                    job_id,
                    "completed",
                    result=summary
                )
            
            logger.info(f"✅ Job {job_id} completed successfully")
            
        except Exception as e:
            logger.error(f"❌ Job {job_id} failed: {e}", exc_info=True)
            
            # Update job status to failed
            if self.job_db:
                await self.job_db.update_job_status(
                    job_id,
                    "failed",
                    error=str(e)
                )
    
    async def _generate_summary(
        self,
        query: str,
        top_sources: list,
        conversation_context: str = ""
    ) -> str:
        """
        Generate medical summary using the configured LLM provider.
        
        Args:
            query: User's medical query
            top_sources: Graded source articles
            conversation_context: Optional conversation history
            
        Returns:
            Formatted medical report
        """
        if not top_sources:
            return "⚠️ No sources available to generate summary."
        
        # Build prompt for LLM
        prompt = _build_summarization_prompt(query, top_sources, conversation_context)
        
        try:
            logger.info(f"🤖 Invoking LLM provider ({settings.LLM_PROVIDER}) for inference...")
            report = await generate_text(prompt)
            
            # Format report with citations
            formatted_report = _format_report_with_citations(report, top_sources)
            
            logger.info(f"✅ Summary generated ({len(formatted_report)} chars)")
            
            return formatted_report
            
        except Exception as e:
            logger.error(f"❌ LLM inference failed: {e}")
            raise


# Global worker instance
_inference_worker: Optional[InferenceWorker] = None
_worker_task: Optional[asyncio.Task] = None


def get_inference_worker(db_client=None) -> InferenceWorker:
    """Get or create inference worker instance."""
    global _inference_worker
    if _inference_worker is None:
        _inference_worker = InferenceWorker(db_client=db_client)
    return _inference_worker


async def start_inference_worker(db_client=None) -> asyncio.Task:
    """
    Start the inference worker in background.
    
    Args:
        db_client: MongoDB async client
        
    Returns:
        Task handle for the worker
    """
    global _worker_task
    
    if _worker_task and not _worker_task.done():
        logger.warning("⚠️  Worker task already running")
        return _worker_task
    
    worker = get_inference_worker(db_client=db_client)
    
    # Create background task
    _worker_task = asyncio.create_task(worker.start())
    
    logger.info("✅ Inference worker task created")
    
    return _worker_task


async def stop_inference_worker() -> None:
    """Stop the inference worker."""
    global _worker_task
    
    if _worker_task and not _worker_task.done():
        _worker_task.cancel()
        try:
            await _worker_task
        except asyncio.CancelledError:
            logger.info("✅ Inference worker stopped")
    
    if _inference_worker:
        _inference_worker.running = False
