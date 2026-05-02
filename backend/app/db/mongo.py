"""
MongoDB schemas and connection management.
For storing chat history and research sessions.
"""

import logging
from typing import Optional
from datetime import datetime
from motor.motor_asyncio import AsyncClient, AsyncDatabase, AsyncCollection
from pymongo import ASCENDING, DESCENDING
from pydantic import BaseModel, Field

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class ChatMessage(BaseModel):
    """Schema for a chat message in a session."""
    
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    role: str  # "user" or "assistant"
    content: str
    message_type: str = "text"  # "text", "research_report", "source"


class ResearchSession(BaseModel):
    """Schema for a research session."""
    
    session_id: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    user_id: Optional[str] = None
    messages: list = Field(default_factory=list)
    final_report: Optional[str] = None
    sources: list = Field(default_factory=list)
    reasoning_trace: list = Field(default_factory=list)
    metadata: dict = Field(default_factory=dict)


class MongoDBManager:
    """Manage MongoDB connections and operations."""
    
    def __init__(self):
        self.client: Optional[AsyncClient] = None
        self.db: Optional[AsyncDatabase] = None
        self.sessions: Optional[AsyncCollection] = None
        self.messages: Optional[AsyncCollection] = None
    
    async def connect(self):
        """Connect to MongoDB."""
        try:
            self.client = AsyncClient(settings.MONGODB_URL)
            self.db = self.client[settings.MONGODB_DB_NAME]
            
            # Initialize collections
            self.sessions = self.db["research_sessions"]
            self.messages = self.db["chat_messages"]
            
            # Create indexes
            await self.sessions.create_index([("created_at", DESCENDING)])
            await self.sessions.create_index([("user_id", ASCENDING)])
            await self.messages.create_index([("session_id", ASCENDING)])
            await self.messages.create_index([("timestamp", DESCENDING)])
            
            logger.info("✅ Connected to MongoDB")
            
        except Exception as e:
            logger.error(f"❌ MongoDB connection failed: {e}")
            raise
    
    async def disconnect(self):
        """Disconnect from MongoDB."""
        if self.client:
            self.client.close()
            logger.info("MongoDB connection closed")
    
    async def save_session(self, session: ResearchSession):
        """Save a research session."""
        if not self.sessions:
            raise RuntimeError("MongoDB not connected")
        
        result = await self.sessions.insert_one(session.dict())
        return result.inserted_id
    
    async def get_session(self, session_id: str) -> Optional[dict]:
        """Retrieve a research session."""
        if not self.sessions:
            raise RuntimeError("MongoDB not connected")
        
        return await self.sessions.find_one({"session_id": session_id})


# Global MongoDB manager
_db_manager = MongoDBManager()


def get_db_manager() -> MongoDBManager:
    """Get the MongoDB manager instance."""
    return _db_manager
