"""
Google Cloud Pub/Sub based async job queue for LLM inference.
Falls back to in-memory queue for local development.
"""

import json
import logging
from typing import Dict, Any, Optional, Callable, Awaitable
from enum import Enum
import asyncio
from datetime import datetime
import os

logger = logging.getLogger(__name__)


class JobStatus(str, Enum):
    """Job status enumeration."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class JobMessage:
    """Represents an inference job message."""
    
    def __init__(
        self,
        job_id: str,
        query: str,
        top_sources: list,
        conversation_context: str = ""
    ):
        self.job_id = job_id
        self.query = query
        self.top_sources = top_sources
        self.conversation_context = conversation_context
        self.created_at = datetime.utcnow().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "job_id": self.job_id,
            "query": self.query,
            "top_sources": self.top_sources,
            "conversation_context": self.conversation_context,
            "created_at": self.created_at
        }
    
    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "JobMessage":
        """Create from dictionary."""
        msg = JobMessage(
            job_id=data["job_id"],
            query=data["query"],
            top_sources=data["top_sources"],
            conversation_context=data.get("conversation_context", "")
        )
        msg.created_at = data.get("created_at", msg.created_at)
        return msg


class PubSubQueue:
    """
    Async job queue using Google Cloud Pub/Sub or in-memory fallback.
    
    In production (GCP): Uses managed Google Cloud Pub/Sub
    In development: Uses in-memory asyncio.Queue
    """
    
    def __init__(self, use_gcp: bool = True):
        """
        Initialize queue.
        
        Args:
            use_gcp: If True, use Google Cloud Pub/Sub; else use in-memory queue
        """
        self.use_gcp = use_gcp and self._is_gcp_available()
        
        if self.use_gcp:
            try:
                from google.cloud import pubsub_v1
                self.publisher = pubsub_v1.PublisherClient()
                self.subscriber = pubsub_v1.SubscriberClient()
                logger.info("✅ Using Google Cloud Pub/Sub")
            except ImportError:
                logger.warning("⚠️  google-cloud-pubsub not available, falling back to in-memory queue")
                self.use_gcp = False
        
        # Fallback to in-memory queue
        if not self.use_gcp:
            self.queue: asyncio.Queue = asyncio.Queue()
            logger.info("✅ Using in-memory async queue (development mode)")
    
    @staticmethod
    def _is_gcp_available() -> bool:
        """Check if running in GCP environment."""
        # Check for GCP credentials
        gcp_project = os.getenv("GCP_PROJECT_ID")
        gcp_creds = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
        return bool(gcp_project or gcp_creds)
    
    async def publish_job(
        self,
        job_id: str,
        query: str,
        top_sources: list,
        conversation_context: str = ""
    ) -> None:
        """
        Publish an inference job.
        
        Args:
            job_id: Unique job identifier
            query: User's medical query
            top_sources: Graded articles for summarization
            conversation_context: Optional conversation history
        """
        job = JobMessage(
            job_id=job_id,
            query=query,
            top_sources=top_sources,
            conversation_context=conversation_context
        )
        
        if self.use_gcp:
            await self._publish_to_gcp(job)
        else:
            await self._publish_to_memory(job)
    
    async def _publish_to_gcp(self, job: JobMessage) -> None:
        """Publish job to Google Cloud Pub/Sub."""
        try:
            gcp_project = os.getenv("GCP_PROJECT_ID")
            topic_name = os.getenv("PUBSUB_TOPIC_REQUESTS", "llm-inference-requests")
            
            topic_path = self.publisher.topic_path(gcp_project, topic_name)
            
            # Publish message
            message_json = json.dumps(job.to_dict())
            future = self.publisher.publish(
                topic_path,
                message_json.encode("utf-8"),
                job_id=job.job_id
            )
            
            # Wait for publish to complete
            message_id = await asyncio.to_thread(future.result)
            logger.info(f"✅ Job {job.job_id} published to Pub/Sub (message_id: {message_id})")
            
        except Exception as e:
            logger.error(f"❌ Failed to publish job {job.job_id} to Pub/Sub: {e}")
            raise
    
    async def _publish_to_memory(self, job: JobMessage) -> None:
        """Publish job to in-memory queue."""
        await self.queue.put(job.to_dict())
        logger.info(f"✅ Job {job.job_id} queued (queue size: {self.queue.qsize()})")
    
    async def subscribe(
        self,
        callback: Callable[[Dict[str, Any]], Awaitable[None]],
        max_jobs: Optional[int] = None
    ) -> None:
        """
        Subscribe to inference jobs.
        
        Args:
            callback: Async callback function to process each job
            max_jobs: Optional max jobs to process before stopping (for testing)
        """
        if self.use_gcp:
            await self._subscribe_to_gcp(callback, max_jobs)
        else:
            await self._subscribe_to_memory(callback, max_jobs)
    
    async def _subscribe_to_gcp(
        self,
        callback: Callable[[Dict[str, Any]], Awaitable[None]],
        max_jobs: Optional[int] = None
    ) -> None:
        """Subscribe to Google Cloud Pub/Sub."""
        try:
            gcp_project = os.getenv("GCP_PROJECT_ID")
            subscription_name = os.getenv("PUBSUB_SUBSCRIPTION_REQUESTS", "llm-inference-requests-sub")
            
            subscription_path = self.subscriber.subscription_path(
                gcp_project,
                subscription_name
            )
            
            def message_callback(message):
                """Callback for each received message."""
                try:
                    data = json.loads(message.data.decode("utf-8"))
                    logger.info(f"📨 Received job {data.get('job_id')} from Pub/Sub")
                    # Note: This is sync; we'll handle async differently in worker
                    asyncio.run_coroutine_threadsafe(
                        callback(data),
                        asyncio.get_event_loop()
                    )
                    message.ack()
                except Exception as e:
                    logger.error(f"❌ Error processing message: {e}")
                    message.nack()
            
            streaming_pull_future = self.subscriber.subscribe(
                subscription_path,
                callback=message_callback
            )
            
            logger.info(f"🔔 Subscribed to {subscription_name}")
            
            # Keep subscriber running
            with self.subscriber:
                try:
                    streaming_pull_future.result()
                except asyncio.CancelledError:
                    streaming_pull_future.cancel()
                    logger.info("Subscription cancelled")
            
        except Exception as e:
            logger.error(f"❌ Subscription error: {e}")
            raise
    
    async def _subscribe_to_memory(
        self,
        callback: Callable[[Dict[str, Any]], Awaitable[None]],
        max_jobs: Optional[int] = None
    ) -> None:
        """Subscribe to in-memory queue."""
        jobs_processed = 0
        
        while True:
            try:
                # Get next job from queue (with timeout to allow graceful shutdown)
                job_data = await asyncio.wait_for(
                    self.queue.get(),
                    timeout=1.0
                )
                
                logger.info(f"📨 Processing job {job_data.get('job_id')} from queue")
                
                # Call the callback
                await callback(job_data)
                
                jobs_processed += 1
                
                # Stop if max_jobs reached (for testing)
                if max_jobs and jobs_processed >= max_jobs:
                    logger.info(f"Processed {jobs_processed} jobs, stopping")
                    break
                
            except asyncio.TimeoutError:
                # No job available, continue waiting
                continue
            except asyncio.CancelledError:
                logger.info("Subscription cancelled")
                break
            except Exception as e:
                logger.error(f"❌ Error processing job: {e}", exc_info=True)
                continue


class InferenceJobStore:
    """
    Store for tracking inference job status and results.
    Uses MongoDB in production, in-memory dict in development.
    """
    
    def __init__(self, db_client=None, use_mongodb: bool = True):
        """
        Initialize job store.
        
        Args:
            db_client: MongoDB async client (motor)
            use_mongodb: If True, use MongoDB; else use in-memory storage
        """
        self.use_mongodb = use_mongodb and db_client is not None
        self.db_client = db_client
        self.jobs_in_memory: Dict[str, Dict[str, Any]] = {}
    
    async def create_job(
        self,
        job_id: str,
        query: str,
        top_sources: list = None,
        conversation_context: str = ""
    ) -> None:
        """
        Create a new job record.
        
        Args:
            job_id: Unique job identifier
            query: User's medical query
            top_sources: Graded articles for summarization
            conversation_context: Optional conversation history
        """
        job_data = {
            "job_id": job_id,
            "query": query,
            "top_sources": top_sources or [],
            "conversation_context": conversation_context,
            "status": JobStatus.PENDING,
            "result": None,
            "error": None,
            "created_at": datetime.utcnow().isoformat(),
            "started_at": None,
            "completed_at": None
        }
        
        if self.use_mongodb:
            await self._create_job_mongodb(job_data)
        else:
            await self._create_job_memory(job_data)
    
    async def _create_job_mongodb(self, job_data: Dict[str, Any]) -> None:
        """Create job in MongoDB."""
        try:
            db = self.db_client.db
            await db.inference_jobs.insert_one(job_data)
            logger.info(f"✅ Job {job_data['job_id']} created in MongoDB")
        except Exception as e:
            logger.error(f"❌ Failed to create job in MongoDB: {e}")
            # Fall back to memory
            self.jobs_in_memory[job_data["job_id"]] = job_data
    
    async def _create_job_memory(self, job_data: Dict[str, Any]) -> None:
        """Create job in memory."""
        self.jobs_in_memory[job_data["job_id"]] = job_data
        logger.info(f"✅ Job {job_data['job_id']} created in memory")
    
    async def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        """
        Get job status and result.
        
        Args:
            job_id: Unique job identifier
            
        Returns:
            Job data or None if not found
        """
        if self.use_mongodb:
            return await self._get_job_mongodb(job_id)
        else:
            return await self._get_job_memory(job_id)
    
    async def _get_job_mongodb(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get job from MongoDB."""
        try:
            db = self.db_client.db
            job = await db.inference_jobs.find_one(
                {"job_id": job_id},
                {"_id": 0}  # Exclude MongoDB _id field
            )
            return job
        except Exception as e:
            logger.error(f"❌ Failed to get job from MongoDB: {e}")
            return self.jobs_in_memory.get(job_id)
    
    async def _get_job_memory(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get job from memory."""
        return self.jobs_in_memory.get(job_id)
    
    async def update_job_status(
        self,
        job_id: str,
        status: JobStatus,
        result: Optional[str] = None,
        error: Optional[str] = None
    ) -> None:
        """
        Update job status and result.
        
        Args:
            job_id: Unique job identifier
            status: New job status
            result: Optional result (summary text)
            error: Optional error message
        """
        now = datetime.utcnow().isoformat()
        
        update_data = {
            "status": status.value,
            "updated_at": now
        }
        
        if status == JobStatus.PROCESSING and result is None:
            update_data["started_at"] = now
        elif status in (JobStatus.COMPLETED, JobStatus.FAILED):
            update_data["completed_at"] = now
        
        if result is not None:
            update_data["result"] = result
        if error is not None:
            update_data["error"] = error
        
        if self.use_mongodb:
            await self._update_job_mongodb(job_id, update_data)
        else:
            await self._update_job_memory(job_id, update_data)
    
    async def _update_job_mongodb(self, job_id: str, update_data: Dict[str, Any]) -> None:
        """Update job in MongoDB."""
        try:
            db = self.db_client.db
            result = await db.inference_jobs.update_one(
                {"job_id": job_id},
                {"$set": update_data}
            )
            if result.modified_count > 0:
                logger.debug(f"✅ Job {job_id} updated in MongoDB")
            else:
                logger.warning(f"⚠️  Job {job_id} not found in MongoDB")
        except Exception as e:
            logger.error(f"❌ Failed to update job in MongoDB: {e}")
    
    async def _update_job_memory(self, job_id: str, update_data: Dict[str, Any]) -> None:
        """Update job in memory."""
        if job_id in self.jobs_in_memory:
            self.jobs_in_memory[job_id].update(update_data)
            logger.debug(f"✅ Job {job_id} updated in memory")


# Global instances
_pubsub_queue: Optional[PubSubQueue] = None
_job_store: Optional[InferenceJobStore] = None


def get_pubsub_queue() -> PubSubQueue:
    """Get or create Pub/Sub queue instance."""
    global _pubsub_queue
    if _pubsub_queue is None:
        _pubsub_queue = PubSubQueue(use_gcp=True)
    return _pubsub_queue


def get_job_store(db_client=None) -> InferenceJobStore:
    """Get or create job store instance."""
    global _job_store
    if _job_store is None:
        _job_store = InferenceJobStore(db_client=db_client, use_mongodb=True)
    return _job_store
