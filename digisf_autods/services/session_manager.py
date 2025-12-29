"""
Session Manager
===============
Manages user sessions, state, and workflow orchestration.

Author: MiniMax Agent
Version: 1.0.0
"""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import uuid4

from digisf_autods.storage import StorageManager

logger = logging.getLogger(__name__)


class SessionManager:
    """
    Manages user sessions and application state.
    
    Responsibilities:
    - Create and manage session lifecycle
    - Track active datasets and analyses
    - Maintain conversation context
    - Coordinate with storage layer
    """
    
    def __init__(self, storage_manager: StorageManager):
        """
        Initialize the session manager.
        
        Args:
            storage_manager: Storage manager instance
        """
        self.storage = storage_manager
        self._sessions: Dict[str, Dict[str, Any]] = {}
        logger.info("SessionManager initialized")
    
    def create_session(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Create a new session.
        
        Args:
            user_id: Optional user identifier
        
        Returns:
            Session metadata
        """
        session_id = str(uuid4())
        
        session = {
            'id': session_id,
            'user_id': user_id,
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat(),
            'status': 'active',
            'active_dataset_id': None,
            'active_analysis_id': None,
            'datasets': [],
            'conversations': []
        }
        
        self._sessions[session_id] = session
        
        # Log session creation
        self.storage.logs.log_user_action(
            session_id=session_id,
            action_type='session_create',
            action_details={'user_id': user_id}
        )
        
        logger.info(f"Created session: {session_id}")
        return session
    
    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session by ID."""
        return self._sessions.get(session_id)
    
    def update_session(
        self,
        session_id: str,
        updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Update session with new data.
        
        Args:
            session_id: Session to update
            updates: Fields to update
        
        Returns:
            Updated session or None if not found
        """
        session = self._sessions.get(session_id)
        if session is None:
            return None
        
        # Update fields
        for key, value in updates.items():
            if key not in ['id', 'created_at']:
                session[key] = value
        
        session['updated_at'] = datetime.now().isoformat()
        
        return session
    
    def set_active_dataset(self, session_id: str, dataset_id: str) -> bool:
        """
        Set the active dataset for a session.
        
        Args:
            session_id: Session to update
            dataset_id: Dataset to set as active
        
        Returns:
            Success status
        """
        session = self._sessions.get(session_id)
        if session is None:
            return False
        
        # Verify dataset exists
        dataset = self.storage.datasets.get(dataset_id)
        if dataset is None:
            return False
        
        session['active_dataset_id'] = dataset_id
        session['updated_at'] = datetime.now().isoformat()
        
        # Add to session datasets if not already there
        if dataset_id not in session.get('datasets', []):
            session.setdefault('datasets', []).append(dataset_id)
        
        logger.info(f"Set active dataset: {session_id} -> {dataset_id}")
        return True
    
    def get_active_dataset(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get the active dataset for a session."""
        session = self._sessions.get(session_id)
        if session is None or not session.get('active_dataset_id'):
            return None
        
        return self.storage.datasets.get(session['active_dataset_id'])
    
    def add_conversation_turn(
        self,
        session_id: str,
        role: str,
        message: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Add a conversation turn to the session.
        
        Args:
            session_id: Session to update
            role: Message role (user, assistant, system)
            message: Message content
            metadata: Additional metadata
        
        Returns:
            Success status
        """
        session = self._sessions.get(session_id)
        if session is None:
            return False
        
        turn = {
            'role': role,
            'message': message,
            'timestamp': datetime.now().isoformat(),
            **(metadata or {})
        }
        
        session.setdefault('conversations', []).append(turn)
        session['updated_at'] = datetime.now().isoformat()
        
        return True
    
    def get_conversation_history(
        self,
        session_id: str,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get conversation history for a session."""
        session = self._sessions.get(session_id)
        if session is None:
            return []
        
        return session.get('conversations', [])[-limit:]
    
    def end_session(self, session_id: str) -> bool:
        """
        End a session.
        
        Args:
            session_id: Session to end
        
        Returns:
            Success status
        """
        session = self._sessions.get(session_id)
        if session is None:
            return False
        
        session['status'] = 'ended'
        session['ended_at'] = datetime.now().isoformat()
        session['updated_at'] = datetime.now().isoformat()
        
        logger.info(f"Ended session: {session_id}")
        return True
    
    def list_sessions(
        self,
        user_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """
        List sessions with optional filters.
        
        Args:
            user_id: Filter by user
            status: Filter by status
            limit: Maximum results
        
        Returns:
            List of sessions
        """
        sessions = list(self._sessions.values())
        
        # Sort by creation time (newest first)
        sessions.sort(key=lambda x: x.get('created_at', ''), reverse=True)
        
        # Apply filters
        if user_id:
            sessions = [s for s in sessions if s.get('user_id') == user_id]
        if status:
            sessions = [s for s in sessions if s.get('status') == status]
        
        return sessions[:limit]
    
    def get_session_summary(self, session_id: str) -> Dict[str, Any]:
        """Get a comprehensive summary of a session."""
        session = self._sessions.get(session_id)
        if session is None:
            return {}
        
        active_dataset = self.get_active_dataset(session_id)
        storage_context = self.storage.get_session_context(session_id)
        
        return {
            'session': session,
            'active_dataset': active_dataset,
            'datasets_count': len(session.get('datasets', [])),
            'conversation_count': len(session.get('conversations', [])),
            'storage_context': storage_context
        }
