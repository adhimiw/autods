"""
Vector Store for RAG-Based Knowledge Storage
==============================================
ChromaDB integration for semantic search and retrieval
of conversations, insights, and analysis results.

Author: MiniMax Agent
Version: 1.0.0
"""

import json
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions

logger = logging.getLogger(__name__)


class VectorStore:
    """
    ChromaDB-based vector store for semantic search and RAG.
    
    Manages collections for:
    - conversations: User-chatbot interactions
    - insights: Analysis results and discoveries
    - datasets: Dataset metadata and characteristics
    - hypotheses: Generated hypotheses and findings
    """
    
    COLLECTIONS = {
        'conversations': 'User conversations and chatbot interactions',
        'insights': 'Analysis insights and discoveries',
        'datasets': 'Dataset metadata and characteristics',
        'hypotheses': 'Generated hypotheses and findings',
        'visualizations': 'Visualization descriptions and results'
    }
    
    def __init__(self, persist_directory: Optional[str] = None):
        """
        Initialize the vector store.
        
        Args:
            persist_directory: Directory to persist ChromaDB data
        """
        if persist_directory is None:
            base_dir = Path(__file__).parent.parent.parent
            persist_directory = str(base_dir / "data" / "vector_store")
        
        self.persist_directory = persist_directory
        os.makedirs(persist_directory, exist_ok=True)
        
        # Initialize ChromaDB with persistence
        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # Initialize sentence transformer for embeddings
        self.embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )
        
        # Initialize all collections
        self._initialize_collections()
        
        logger.info(f"VectorStore initialized with persistence at: {persist_directory}")
    
    def _initialize_collections(self):
        """Initialize all required collections."""
        self.collections = {}
        
        for collection_name, description in self.COLLECTIONS.items():
            try:
                # Try to get existing collection
                collection = self.client.get_collection(name=collection_name)
                logger.info(f"Loaded existing collection: {collection_name}")
            except Exception:
                # Create new collection
                collection = self.client.create_collection(
                    name=collection_name,
                    metadata={"description": description},
                    embedding_function=self.embedding_function
                )
                logger.info(f"Created new collection: {collection_name}")
            
            self.collections[collection_name] = collection
    
    def add_conversation(
        self,
        session_id: str,
        user_message: str,
        ai_response: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Add a conversation exchange to the vector store.
        
        Args:
            session_id: Unique session identifier
            user_message: The user's message
            ai_response: The AI's response
            context: Additional context (dataset, analysis results, etc.)
        
        Returns:
            Document ID for the added conversation
        """
        collection = self.collections['conversations']
        
        # Combine for embedding
        combined_text = f"User: {user_message}\nAI: {ai_response}"
        
        # Create metadata
        metadata = {
            "session_id": session_id,
            "timestamp": datetime.now().isoformat(),
            "type": "conversation",
            **(context or {})
        }
        
        # Add to collection
        doc_id = f"{session_id}_{datetime.now().timestamp()}"
        
        collection.add(
            documents=[combined_text],
            metadatas=[metadata],
            ids=[doc_id]
        )
        
        logger.info(f"Added conversation to vector store: {doc_id}")
        return doc_id
    
    def add_insight(
        self,
        session_id: str,
        insight_type: str,
        title: str,
        description: str,
        supporting_data: Optional[Dict[str, Any]] = None,
        confidence: float = 1.0
    ) -> str:
        """
        Add an analysis insight to the vector store.
        
        Args:
            session_id: Unique session identifier
            insight_type: Type of insight (correlation, anomaly, trend, etc.)
            title: Short title for the insight
            description: Detailed description
            supporting_data: Data supporting the insight
            confidence: Confidence score (0-1)
        
        Returns:
            Document ID for the added insight
        """
        collection = self.collections['insights']
        
        # Create comprehensive document
        document = f"{title}\n\n{description}"
        
        metadata = {
            "session_id": session_id,
            "timestamp": datetime.now().isoformat(),
            "type": "insight",
            "insight_type": insight_type,
            "confidence": confidence,
            **(supporting_data or {})
        }
        
        doc_id = f"insight_{session_id}_{datetime.now().timestamp()}"
        
        collection.add(
            documents=[document],
            metadatas=[metadata],
            ids=[doc_id]
        )
        
        logger.info(f"Added insight to vector store: {doc_id}")
        return doc_id
    
    def add_hypothesis(
        self,
        session_id: str,
        hypothesis: str,
        supporting_evidence: List[str],
        confidence: float,
        model_source: str = "llm_council"
    ) -> str:
        """
        Add a hypothesis from the LLM council.
        
        Args:
            session_id: Unique session identifier
            hypothesis: The hypothesis statement
            supporting_evidence: List of evidence supporting the hypothesis
            confidence: Confidence score (0-1)
            model_source: Which model generated this hypothesis
        
        Returns:
            Document ID for the added hypothesis
        """
        collection = self.collections['hypotheses']
        
        document = f"Hypothesis: {hypothesis}\n\nEvidence:\n" + "\n".join(
            f"- {e}" for e in supporting_evidence
        )
        
        metadata = {
            "session_id": session_id,
            "timestamp": datetime.now().isoformat(),
            "type": "hypothesis",
            "confidence": confidence,
            "model_source": model_source,
            "num_evidence": len(supporting_evidence)
        }
        
        doc_id = f"hypothesis_{session_id}_{datetime.now().timestamp()}"
        
        collection.add(
            documents=[document],
            metadatas=[metadata],
            ids=[doc_id]
        )
        
        logger.info(f"Added hypothesis to vector store: {doc_id}")
        return doc_id
    
    def search(
        self,
        query: str,
        collection_name: str = "insights",
        n_results: int = 5,
        filter_session: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for relevant documents in a collection.
        
        Args:
            query: Search query
            collection_name: Which collection to search
            n_results: Number of results to return
            filter_session: Optional session ID to filter by
        
        Returns:
            List of matching documents with scores and metadata
        """
        if collection_name not in self.collections:
            logger.warning(f"Collection not found: {collection_name}")
            return []
        
        collection = self.collections[collection_name]
        
        # Build where clause for filtering
        where_clause = {}
        if filter_session:
            where_clause = {"session_id": filter_session}
        
        try:
            results = collection.query(
                query_texts=[query],
                n_results=n_results,
                where=where_clause if where_clause else None
            )
            
            # Format results
            formatted = []
            if results['ids'] and results['ids'][0]:
                for i, doc_id in enumerate(results['ids'][0]):
                    formatted.append({
                        'id': doc_id,
                        'content': results['documents'][0][i] if results['documents'] else "",
                        'metadata': results['metadatas'][0][i] if results['metadatas'] else {},
                        'score': results.get('distances', [[]])[0][i] if results.get('distances') else 0.0
                    })
            
            return formatted
            
        except Exception as e:
            logger.error(f"Search error: {e}")
            return []
    
    def get_session_context(
        self,
        session_id: str
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        Retrieve all context for a session (conversations, insights, hypotheses).
        
        Args:
            session_id: The session to retrieve
        
        Returns:
            Dictionary with all context for the session
        """
        context = {
            'conversations': self._get_by_session('conversations', session_id),
            'insights': self._get_by_session('insights', session_id),
            'hypotheses': self._get_by_session('hypotheses', session_id)
        }
        
        return context
    
    def _get_by_session(
        self,
        collection_name: str,
        session_id: str
    ) -> List[Dict[str, Any]]:
        """Get all documents for a session from a collection."""
        collection = self.collections[collection_name]
        
        try:
            results = collection.get(
                where={"session_id": session_id}
            )
            
            formatted = []
            if results['ids']:
                for i, doc_id in enumerate(results['ids']):
                    formatted.append({
                        'id': doc_id,
                        'content': results['documents'][i] if results['documents'] else "",
                        'metadata': results['metadatas'][i] if results['metadatas'] else {}
                    })
            
            return formatted
            
        except Exception as e:
            logger.error(f"Error getting session data: {e}")
            return []
    
    def clear_session(self, session_id: str):
        """Remove all data for a session."""
        for collection_name in self.collections:
            collection = self.collections[collection_name]
            try:
                collection.delete(
                    where={"session_id": session_id}
                )
                logger.info(f"Cleared {collection_name} for session: {session_id}")
            except Exception as e:
                logger.warning(f"Failed to clear {collection_name}: {e}")
    
    def get_collection_stats(self) -> Dict[str, int]:
        """Get counts for all collections."""
        stats = {}
        for name, collection in self.collections.items():
            try:
                stats[name] = collection.count()
            except Exception:
                stats[name] = 0
        return stats
    
    def reset(self):
        """Reset all collections (use with caution)."""
        for name in list(self.collections.keys()):
            try:
                self.client.delete_collection(name)
                logger.info(f"Deleted collection: {name}")
            except Exception as e:
                logger.error(f"Failed to delete {name}: {e}")
        
        # Reinitialize
        self._initialize_collections()
