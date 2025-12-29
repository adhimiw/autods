"""
Storage Manager
===============
Unified interface to all storage backends.

Author: MiniMax Agent
Version: 1.0.0
"""

import logging
from pathlib import Path
from typing import Any, Dict, Optional

from .dataset_store import DatasetStore
from .log_store import LogStore
from .vector_store import VectorStore

logger = logging.getLogger(__name__)


class StorageManager:
    """
    Centralized storage management for all data persistence needs.
    
    Provides access to:
    - VectorStore: ChromaDB for semantic search and RAG
    - LogStore: Comprehensive logging of AI interactions
    - DatasetStore: File management for uploaded datasets
    """
    
    def __init__(
        self,
        base_directory: Optional[str] = None,
        persist_data: bool = True
    ):
        """
        Initialize the storage manager.
        
        Args:
            base_directory: Base directory for all storage
            persist_data: Whether to persist data to disk
        """
        if base_directory is None:
            base_directory = Path(__file__).parent.parent.parent
        else:
            base_directory = Path(base_directory)
        
        self.base_directory = base_directory
        self.persist_data = persist_data
        
        # Initialize storage backends
        data_dir = base_directory / "data"
        
        self.datasets = DatasetStore(
            storage_directory=str(data_dir / "uploads")
        )
        
        self.logs = LogStore(
            log_directory=str(data_dir / "logs")
        )
        
        self.vector = VectorStore(
            persist_directory=str(data_dir / "vector_store")
        )
        
        logger.info("StorageManager initialized")
    
    def get_status(self) -> Dict[str, Any]:
        """
        Get status of all storage backends.
        
        Returns:
            Dictionary with status of each storage component
        """
        return {
            "datasets": {
                "status": "healthy",
                **self.datasets.get_stats()
            },
            "logs": {
                "status": "healthy",
                **self.logs.get_log_stats()
            },
            "vector_store": {
                "status": "healthy",
                **self.vector.get_collection_stats()
            }
        }
    
    def cleanup_session(self, session_id: str):
        """
        Clean up all data for a session.
        
        Args:
            session_id: Session to clean up
        """
        self.datasets.delete_by_session(session_id)
        self.logs.cleanup_session(session_id)
        self.vector.clear_session(session_id)
        logger.info(f"Cleaned up session: {session_id}")
    
    def get_session_context(self, session_id: str) -> Dict[str, Any]:
        """
        Get all context for a session from all storage backends.
        
        Args:
            session_id: Session to retrieve
        
        Returns:
            Complete context including datasets, logs, and vector data
        """
        return {
            "datasets": self.datasets.list_datasets(session_id=session_id),
            "vector_context": self.vector.get_session_context(session_id),
            "log_summary": self.logs.get_session_summary(session_id)
        }
