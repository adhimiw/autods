"""
Storage Layer for DigiSF AutoDS
===============================
Provides unified access to all storage backends including
vector storage, file storage, and log storage.

Author: MiniMax Agent
Version: 1.0.0
"""

from .vector_store import VectorStore
from .log_store import LogStore
from .dataset_store import DatasetStore
from .storage_manager import StorageManager

__all__ = [
    'VectorStore',
    'LogStore', 
    'DatasetStore',
    'StorageManager'
]
