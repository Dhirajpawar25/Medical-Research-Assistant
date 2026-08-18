"""
MongoDB collections and utilities for inference job tracking.
"""

import logging
from typing import Optional, Dict, Any
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class InferenceJobDB:
    """MongoDB operations for inference jobs collection."""
    
    COLLECTION_NAME = "inference_jobs"
    
    def __init__(self, db_client):
        """
        Initialize with MongoDB client.
        
        Args:
            db_client: motor AsyncClient instance
        """
        self.db_client = db_client
        self.db = db_client.db if db_client else None
    
    async def initialize(self) -> None:
        """Initialize collection and indexes."""
        if not self.db:
            logger.warning("⚠️  MongoDB client not configured")
            return
        
        try:
            # Create TTL index for automatic cleanup (24 hours after completion)
            await self.db[self.COLLECTION_NAME].create_index(
                "completed_at",
                expireAfterSeconds=86400,
                sparse=True
            )
            
            # Create index on job_id for fast lookups
            await self.db[self.COLLECTION_NAME].create_index("job_id", unique=True)
            
            # Create index on status for querying active jobs
            await self.db[self.COLLECTION_NAME].create_index("status")
            
            logger.info(f"✅ Indexes created for {self.COLLECTION_NAME}")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize indexes: {e}")
    
    async def create_job(
        self,
        job_id: str,
        query: str,
        top_sources: list,
        conversation_context: str = ""
    ) -> None:
        """
        Create a new inference job record.
        
        Args:
            job_id: Unique job identifier
            query: User's medical query
            top_sources: List of graded article sources
            conversation_context: Optional conversation history
        """
        if not self.db:
            return
        
        job_doc = {
            "job_id": job_id,
            "query": query,
            "top_sources": top_sources,
            "conversation_context": conversation_context,
            "status": "pending",
            "result": None,
            "error": None,
            "created_at": datetime.utcnow(),
            "started_at": None,
            "completed_at": None
        }
        
        try:
            await self.db[self.COLLECTION_NAME].insert_one(job_doc)
            logger.info(f"✅ Job {job_id} created in MongoDB")
        except Exception as e:
            logger.error(f"❌ Failed to create job {job_id}: {e}")
    
    async def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve a job by ID.
        
        Args:
            job_id: Unique job identifier
            
        Returns:
            Job document (excluding MongoDB _id) or None
        """
        if not self.db:
            return None
        
        try:
            job = await self.db[self.COLLECTION_NAME].find_one(
                {"job_id": job_id},
                {"_id": 0}  # Exclude MongoDB _id
            )
            return job
        except Exception as e:
            logger.error(f"❌ Failed to retrieve job {job_id}: {e}")
            return None
    
    async def update_job_status(
        self,
        job_id: str,
        status: str,
        result: Optional[str] = None,
        error: Optional[str] = None
    ) -> bool:
        """
        Update job status and optional result.
        
        Args:
            job_id: Unique job identifier
            status: New status (pending, processing, completed, failed)
            result: Optional summary result
            error: Optional error message
            
        Returns:
            True if updated, False otherwise
        """
        if not self.db:
            return False
        
        update_doc = {
            "status": status,
            "updated_at": datetime.utcnow()
        }
        
        if status == "processing":
            update_doc["started_at"] = datetime.utcnow()
        elif status in ("completed", "failed"):
            update_doc["completed_at"] = datetime.utcnow()
        
        if result is not None:
            update_doc["result"] = result
        if error is not None:
            update_doc["error"] = error
        
        try:
            result = await self.db[self.COLLECTION_NAME].update_one(
                {"job_id": job_id},
                {"$set": update_doc}
            )
            if result.modified_count > 0:
                logger.debug(f"✅ Job {job_id} status updated to {status}")
                return True
            else:
                logger.warning(f"⚠️  Job {job_id} not found")
                return False
        except Exception as e:
            logger.error(f"❌ Failed to update job {job_id}: {e}")
            return False
    
    async def get_pending_jobs(self, limit: int = 10) -> list:
        """
        Get pending or processing jobs.
        
        Args:
            limit: Maximum number of jobs to return
            
        Returns:
            List of job documents
        """
        if not self.db:
            return []
        
        try:
            jobs = await self.db[self.COLLECTION_NAME].find(
                {"status": {"$in": ["pending", "processing"]}},
                {"_id": 0}
            ).limit(limit).to_list(None)
            return jobs or []
        except Exception as e:
            logger.error(f"❌ Failed to get pending jobs: {e}")
            return []
    
    async def cleanup_old_jobs(self, days: int = 1) -> int:
        """
        Delete completed jobs older than specified days.
        (Usually automatic via TTL index, but manual cleanup available)
        
        Args:
            days: Age threshold in days
            
        Returns:
            Number of deleted jobs
        """
        if not self.db:
            return 0
        
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        try:
            result = await self.db[self.COLLECTION_NAME].delete_many({
                "status": {"$in": ["completed", "failed"]},
                "completed_at": {"$lt": cutoff_date}
            })
            logger.info(f"🗑️  Cleaned up {result.deleted_count} old jobs")
            return result.deleted_count
        except Exception as e:
            logger.error(f"❌ Failed to cleanup old jobs: {e}")
            return 0


def get_inference_job_db(db_client) -> InferenceJobDB:
    """Factory function to create InferenceJobDB instance."""
    return InferenceJobDB(db_client)
