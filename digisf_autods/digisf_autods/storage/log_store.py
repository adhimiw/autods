"""
Analysis Log Store
==================
Comprehensive logging of all AI model inputs, outputs, and intermediate
reasoning steps for audit trails and reproducibility.

Author: MiniMax Agent
Version: 1.0.0
"""

import json
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

logger = logging.getLogger(__name__)


class LogStore:
    """
    Stores comprehensive logs of all AI interactions and analysis steps.
    
    Log Categories:
    - llm_calls: All LLM API calls with inputs and outputs
    - analysis_steps: Individual analysis workflow steps
    - model_outputs: ML/DL model predictions and metrics
    - user_actions: User interactions with the system
    - errors: System errors and exceptions
    """
    
    def __init__(self, log_directory: Optional[str] = None):
        """
        Initialize the log store.
        
        Args:
            log_directory: Directory to store log files
        """
        if log_directory is None:
            base_dir = Path(__file__).parent.parent.parent
            log_directory = str(base_dir / "data" / "logs")
        
        self.log_directory = Path(log_directory)
        os.makedirs(self.log_directory, exist_ok=True)
        
        # Log file paths
        self.llm_log_file = self.log_directory / "llm_calls.jsonl"
        self.analysis_log_file = self.log_directory / "analysis_steps.jsonl"
        self.model_log_file = self.log_directory / "model_outputs.jsonl"
        self.action_log_file = self.log_directory / "user_actions.jsonl"
        self.error_log_file = self.log_directory / "errors.jsonl"
        
        # In-memory cache for recent logs
        self._cache_size = 100
        self._cache = {
            'llm_calls': [],
            'analysis_steps': [],
            'model_outputs': [],
            'user_actions': [],
            'errors': []
        }
        
        logger.info(f"LogStore initialized at: {log_directory}")
    
    def _append_to_file(self, file_path: Path, entry: Dict[str, Any]):
        """Append an entry to a log file."""
        try:
            with open(file_path, 'a', encoding='utf-8') as f:
                f.write(json.dumps(entry, ensure_ascii=False) + '\n')
            
            # Update cache
            log_type = entry.get('log_type', 'unknown')
            if log_type in self._cache:
                self._cache[log_type].append(entry)
                # Keep cache bounded
                if len(self._cache[log_type]) > self._cache_size:
                    self._cache[log_type] = self._cache[log_type][-self._cache_size:]
                    
        except Exception as e:
            logger.error(f"Failed to write to log file: {e}")
    
    def log_llm_call(
        self,
        session_id: str,
        model_id: str,
        provider: str,
        prompt: str,
        response: str,
        tokens_used: Optional[Dict[str, int]] = None,
        duration_ms: Optional[float] = None,
        error: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Log an LLM API call.
        
        Args:
            session_id: Session identifier
            model_id: Which model was called
            provider: Model provider (baseten, mistral, etc.)
            prompt: The input prompt
            response: The model's response
            tokens_used: Token counts
            duration_ms: Call duration in milliseconds
            error: Error message if call failed
            metadata: Additional metadata
        
        Returns:
            Log entry ID
        """
        entry_id = str(uuid4())
        
        entry = {
            "log_type": "llm_calls",
            "entry_id": entry_id,
            "session_id": session_id,
            "timestamp": datetime.now().isoformat(),
            "model": {
                "id": model_id,
                "provider": provider
            },
            "prompt": prompt,
            "response": response,
            "tokens": tokens_used or {},
            "duration_ms": duration_ms,
            "error": error,
            "metadata": metadata or {}
        }
        
        self._append_to_file(self.llm_log_file, entry)
        logger.info(f"Logged LLM call: {model_id} ({session_id})")
        
        return entry_id
    
    def log_analysis_step(
        self,
        session_id: str,
        step_name: str,
        step_type: str,
        status: str,
        duration_ms: Optional[float] = None,
        input_data: Optional[Dict[str, Any]] = None,
        output_data: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Log an analysis workflow step.
        
        Args:
            session_id: Session identifier
            step_name: Human-readable step name
            step_type: Type of step (eda, feature_engineering, training, etc.)
            status: Step status (started, completed, failed)
            duration_ms: Step duration
            input_data: Input parameters and data
            output_data: Results and outputs
            error: Error message if failed
            metadata: Additional metadata
        
        Returns:
            Log entry ID
        """
        entry_id = str(uuid4())
        
        entry = {
            "log_type": "analysis_steps",
            "entry_id": entry_id,
            "session_id": session_id,
            "timestamp": datetime.now().isoformat(),
            "step": {
                "name": step_name,
                "type": step_type,
                "status": status
            },
            "duration_ms": duration_ms,
            "input": input_data or {},
            "output": output_data or {},
            "error": error,
            "metadata": metadata or {}
        }
        
        self._append_to_file(self.analysis_log_file, entry)
        logger.info(f"Logged analysis step: {step_name} - {status}")
        
        return entry_id
    
    def log_model_output(
        self,
        session_id: str,
        model_name: str,
        model_type: str,
        metrics: Dict[str, Any],
        predictions: Optional[List[Any]] = None,
        feature_importance: Optional[Dict[str, float]] = None,
        training_time_ms: Optional[float] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Log ML/DL model output.
        
        Args:
            session_id: Session identifier
            model_name: Name of the model
            model_type: Type (random_forest, neural_network, etc.)
            metrics: Evaluation metrics
            predictions: Model predictions on test data
            feature_importance: Feature importance scores
            training_time_ms: Training duration
            metadata: Additional metadata
        
        Returns:
            Log entry ID
        """
        entry_id = str(uuid4())
        
        entry = {
            "log_type": "model_outputs",
            "entry_id": entry_id,
            "session_id": session_id,
            "timestamp": datetime.now().isoformat(),
            "model": {
                "name": model_name,
                "type": model_type
            },
            "metrics": metrics,
            "feature_importance": feature_importance or {},
            "training_time_ms": training_time_ms,
            "metadata": metadata or {}
        }
        
        self._append_to_file(self.model_log_file, entry)
        logger.info(f"Logged model output: {model_name} ({session_id})")
        
        return entry_id
    
    def log_user_action(
        self,
        session_id: str,
        action_type: str,
        action_details: Dict[str, Any],
        user_id: Optional[str] = None
    ) -> str:
        """
        Log a user action.
        
        Args:
            session_id: Session identifier
            action_type: Type of action (upload, query, download, etc.)
            action_details: Details of the action
            user_id: Optional user identifier
        
        Returns:
            Log entry ID
        """
        entry_id = str(uuid4())
        
        entry = {
            "log_type": "user_actions",
            "entry_id": entry_id,
            "session_id": session_id,
            "timestamp": datetime.now().isoformat(),
            "action": {
                "type": action_type,
                "details": action_details
            },
            "user_id": user_id
        }
        
        self._append_to_file(self.action_log_file, entry)
        logger.info(f"Logged user action: {action_type}")
        
        return entry_id
    
    def log_error(
        self,
        session_id: str,
        error_type: str,
        error_message: str,
        stack_trace: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Log an error.
        
        Args:
            session_id: Session identifier
            error_type: Type of error
            error_message: Error message
            stack_trace: Optional stack trace
            context: Context where error occurred
        
        Returns:
            Log entry ID
        """
        entry_id = str(uuid4())
        
        entry = {
            "log_type": "errors",
            "entry_id": entry_id,
            "session_id": session_id,
            "timestamp": datetime.now().isoformat(),
            "error": {
                "type": error_type,
                "message": error_message,
                "stack_trace": stack_trace
            },
            "context": context or {}
        }
        
        self._append_to_file(self.error_log_file, entry)
        logger.error(f"Logged error: {error_type} - {error_message}")
        
        return entry_id
    
    def get_llm_calls(
        self,
        session_id: Optional[str] = None,
        model_id: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get recent LLM calls, optionally filtered."""
        calls = self._cache['llm_calls']
        
        filtered = []
        for call in reversed(calls):
            if session_id and call.get('session_id') != session_id:
                continue
            if model_id and call.get('model', {}).get('id') != model_id:
                continue
            filtered.append(call)
            if len(filtered) >= limit:
                break
        
        return filtered
    
    def get_analysis_steps(
        self,
        session_id: str,
        step_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get analysis steps for a session."""
        steps = self._cache['analysis_steps']
        
        filtered = []
        for step in reversed(steps):
            if step.get('session_id') != session_id:
                continue
            if step_type and step.get('step', {}).get('type') != step_type:
                continue
            filtered.append(step)
        
        return filtered
    
    def get_model_outputs(
        self,
        session_id: Optional[str] = None,
        model_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get model outputs, optionally filtered."""
        outputs = self._cache['model_outputs']
        
        filtered = []
        for output in reversed(outputs):
            if session_id and output.get('session_id') != session_id:
                continue
            if model_type and output.get('model', {}).get('type') != model_type:
                continue
            filtered.append(output)
        
        return filtered
    
    def get_session_summary(self, session_id: str) -> Dict[str, Any]:
        """Get a summary of all logs for a session."""
        llm_calls = self.get_llm_calls(session_id)
        steps = self.get_analysis_steps(session_id)
        outputs = self.get_model_outputs(session_id)
        
        return {
            "session_id": session_id,
            "llm_calls_count": len(llm_calls),
            "analysis_steps_count": len(steps),
            "model_outputs_count": len(outputs),
            "total_tokens": sum(
                call.get('tokens', {}).get('total', 0) 
                for call in llm_calls
            ),
            "total_duration_ms": sum(
                call.get('duration_ms', 0) 
                for call in llm_calls
            ),
            "completed_steps": len([s for s in steps if s.get('step', {}).get('status') == 'completed']),
            "failed_steps": len([s for s in steps if s.get('step', {}).get('status') == 'failed'])
        }
    
    def export_session_logs(self, session_id: str) -> Dict[str, Any]:
        """Export all logs for a session as a structured document."""
        return {
            "session_id": session_id,
            "exported_at": datetime.now().isoformat(),
            "llm_calls": self.get_llm_calls(session_id),
            "analysis_steps": self.get_analysis_steps(session_id),
            "model_outputs": self.get_model_outputs(session_id),
            "summary": self.get_session_summary(session_id)
        }
    
    def get_log_stats(self) -> Dict[str, int]:
        """Get counts for all log types."""
        return {
            "llm_calls": len(self._cache['llm_calls']),
            "analysis_steps": len(self._cache['analysis_steps']),
            "model_outputs": len(self._cache['model_outputs']),
            "user_actions": len(self._cache['user_actions']),
            "errors": len(self._cache['errors'])
        }
