"""
Enhanced Error Handling Module for DigiSF AutoDS Agent
=======================================================
Provides comprehensive error handling, recovery mechanisms,
and intelligent retry logic for robust autonomous operation.

Author: MiniMax Agent
Version: 1.0.0
"""

import functools
import json
import logging
import sys
import traceback
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Type, TypeVar, Union

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

logger = logging.getLogger(__name__)


class ErrorSeverity(Enum):
    """Classification of error severity levels."""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


class ErrorCategory(Enum):
    """Categories of errors for better handling."""
    DATA_LOADING = "data_loading"
    DATA_PROCESSING = "data_processing"
    MODEL_TRAINING = "model_training"
    VISUALIZATION = "visualization"
    LLM_GENERATION = "llm_generation"
    FILE_IO = "file_io"
    VALIDATION = "validation"
    CONFIGURATION = "configuration"
    NETWORK = "network"
    UNKNOWN = "unknown"


class DigiSFError(Exception):
    """Base exception class for DigiSF errors."""
    
    def __init__(
        self,
        message: str,
        category: ErrorCategory = ErrorCategory.UNKNOWN,
        severity: ErrorSeverity = ErrorSeverity.MEDIUM,
        details: Optional[Dict[str, Any]] = None,
        cause: Optional[Exception] = None
    ):
        super().__init__(message)
        self.message = message
        self.category = category
        self.severity = severity
        self.details = details or {}
        self.cause = cause
        self.timestamp = datetime.now().isoformat()
        self.error_id = self._generate_error_id()
    
    def _generate_error_id(self) -> str:
        """Generate unique error ID."""
        import hashlib
        content = f"{self.message}{self.timestamp}{self.category.value}"
        return hashlib.md5(content.encode()).hexdigest()[:12]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert error to dictionary."""
        return {
            "error_id": self.error_id,
            "message": self.message,
            "category": self.category.value,
            "severity": self.severity.name,
            "details": self.details,
            "timestamp": self.timestamp,
            "traceback": self.get_traceback()
        }
    
    def get_traceback(self) -> Optional[str]:
        """Get formatted traceback."""
        if self.cause:
            return ''.join(traceback.format_exception(type(self.cause), self.cause, self.cause.__traceback__))
        return None
    
    def __str__(self) -> str:
        return f"[{self.category.value.upper()}] {self.message}"


class DataLoadingError(DigiSFError):
    """Error during data loading."""
    
    def __init__(self, message: str, file_path: Optional[str] = None, **kwargs):
        details = kwargs.get('details', {})
        if file_path:
            details['file_path'] = file_path
        super().__init__(
            message,
            category=ErrorCategory.DATA_LOADING,
            severity=ErrorSeverity.HIGH,
            details=details,
            **kwargs
        )


class DataProcessingError(DigiSFError):
    """Error during data processing."""
    
    def __init__(self, message: str, step: Optional[str] = None, **kwargs):
        details = kwargs.get('details', {})
        if step:
            details['processing_step'] = step
        super().__init__(
            message,
            category=ErrorCategory.DATA_PROCESSING,
            severity=ErrorSeverity.MEDIUM,
            details=details,
            **kwargs
        )


class ModelTrainingError(DigiSFError):
    """Error during model training."""
    
    def __init__(self, message: str, model_name: Optional[str] = None, **kwargs):
        details = kwargs.get('details', {})
        if model_name:
            details['model_name'] = model_name
        super().__init__(
            message,
            category=ErrorCategory.MODEL_TRAINING,
            severity=ErrorSeverity.HIGH,
            details=details,
            **kwargs
        )


class VisualizationError(DigiSFError):
    """Error during visualization generation."""
    
    def __init__(self, message: str, chart_type: Optional[str] = None, **kwargs):
        details = kwargs.get('details', {})
        if chart_type:
            details['chart_type'] = chart_type
        super().__init__(
            message,
            category=ErrorCategory.VISUALIZATION,
            severity=ErrorSeverity.LOW,
            details=details,
            **kwargs
        )


class LLMGenerationError(DigiSFError):
    """Error during LLM generation."""
    
    def __init__(self, message: str, model_name: Optional[str] = None, **kwargs):
        details = kwargs.get('details', {})
        if model_name:
            details['model_name'] = model_name
        super().__init__(
            message,
            category=ErrorCategory.LLM_GENERATION,
            severity=ErrorSeverity.HIGH,
            details=details,
            **kwargs
        )


class ValidationError(DigiSFError):
    """Error during validation."""
    
    def __init__(self, message: str, validation_type: Optional[str] = None, **kwargs):
        details = kwargs.get('details', {})
        if validation_type:
            details['validation_type'] = validation_type
        super().__init__(
            message,
            category=ErrorCategory.VALIDATION,
            severity=ErrorSeverity.MEDIUM,
            details=details,
            **kwargs
        )


class ErrorHandler:
    """
    Centralized error handling with recovery and retry capabilities.
    
    Provides:
    - Intelligent error classification
    - Automatic retry with exponential backoff
    - Error recovery strategies
    - Comprehensive error logging
    - Error context tracking
    """
    
    def __init__(self, max_retries: int = 3, backoff_factor: float = 2.0):
        self.max_retries = max_retries
        self.backoff_factor = backoff_factor
        self.error_history: List[DigiSFError] = []
        self.recovery_strategies: Dict[ErrorCategory, Callable] = {}
        
        # Register default recovery strategies
        self._register_default_strategies()
    
    def _register_default_strategies(self):
        """Register default recovery strategies for each error category."""
        self.recovery_strategies[ErrorCategory.DATA_LOADING] = self._recover_data_loading
        self.recovery_strategies[ErrorCategory.DATA_PROCESSING] = self._recover_data_processing
        self.recovery_strategies[ErrorCategory.MODEL_TRAINING] = self._recover_model_training
        self.recovery_strategies[ErrorCategory.VISUALIZATION] = self._recover_visualization
        self.recovery_strategies[ErrorCategory.LLM_GENERATION] = self._recover_llm_generation
        self.recovery_strategies[ErrorCategory.FILE_IO] = self._recover_file_io
        self.recovery_strategies[ErrorCategory.VALIDATION] = self._recover_validation
        self.recovery_strategies[ErrorCategory.CONFIGURATION] = self._recover_configuration
        self.recovery_strategies[ErrorCategory.NETWORK] = self._recover_network
    
    def _recover_data_loading(self, error: DigiSFError) -> Dict[str, Any]:
        """Recovery strategy for data loading errors."""
        return {
            "action": "retry_with_alternative_source",
            "message": "Attempting to load data from alternative source",
            "details": error.details
        }
    
    def _recover_data_processing(self, error: DigiSFError) -> Dict[str, Any]:
        """Recovery strategy for data processing errors."""
        return {
            "action": "skip_problematic_column",
            "message": "Skipping problematic column and continuing",
            "details": error.details
        }
    
    def _recover_model_training(self, error: DigiSFError) -> Dict[str, Any]:
        """Recovery strategy for model training errors."""
        return {
            "action": "try_simpler_model",
            "message": "Falling back to simpler model architecture",
            "details": error.details
        }
    
    def _recover_visualization(self, error: DigiSFError) -> Dict[str, Any]:
        """Recovery strategy for visualization errors."""
        return {
            "action": "use_alternative_chart",
            "message": "Using alternative chart type",
            "details": error.details
        }
    
    def _recover_llm_generation(self, error: DigiSFError) -> Dict[str, Any]:
        """Recovery strategy for LLM generation errors."""
        return {
            "action": "retry_with_simpler_prompt",
            "message": "Retrying with simplified prompt",
            "details": error.details
        }
    
    def _recover_file_io(self, error: DigiSFError) -> Dict[str, Any]:
        """Recovery strategy for file I/O errors."""
        return {
            "action": "create_default_file",
            "message": "Creating default output file",
            "details": error.details
        }
    
    def _recover_validation(self, error: DigiSFError) -> Dict[str, Any]:
        """Recovery strategy for validation errors."""
        return {
            "action": "use_default_value",
            "message": "Using default value for validation failure",
            "details": error.details
        }
    
    def _recover_configuration(self, error: DigiSFError) -> Dict[str, Any]:
        """Recovery strategy for configuration errors."""
        return {
            "action": "use_default_config",
            "message": "Using default configuration",
            "details": error.details
        }
    
    def _recover_network(self, error: DigiSFError) -> Dict[str, Any]:
        """Recovery strategy for network errors."""
        return {
            "action": "retry_with_backoff",
            "message": "Retrying with exponential backoff",
            "details": error.details
        }
    
    def classify_error(self, exception: Exception) -> DigiSFError:
        """Classify an exception into a DigiSFError."""
        
        # Check exception type and create appropriate error
        exception_type = type(exception).__name__
        message = str(exception)
        
        # Data loading errors
        if any(keyword in exception_type.lower() for keyword in ['file', 'load', 'read', 'parse']):
            return DataLoadingError(message, cause=exception)
        
        # Data processing errors
        if any(keyword in exception_type.lower() for keyword in ['value', 'type', 'nan', 'null']):
            return DataProcessingError(message, step='data_transformation', cause=exception)
        
        # Model training errors
        if any(keyword in exception_type.lower() for keyword in ['model', 'train', 'fit', 'predict']):
            return ModelTrainingError(message, cause=exception)
        
        # Visualization errors
        if any(keyword in exception_type.lower() for keyword in ['plot', 'visual', 'chart', 'figure']):
            return VisualizationError(message, cause=exception)
        
        # LLM errors
        if any(keyword in exception_type.lower() for keyword in ['llm', 'openai', 'api', 'generation']):
            return LLMGenerationError(message, cause=exception)
        
        # Validation errors
        if any(keyword in exception_type.lower() for keyword in ['validate', 'assert', 'check']):
            return ValidationError(message, cause=exception)
        
        # Default
        return DigiSFError(
            message=message,
            category=ErrorCategory.UNKNOWN,
            cause=exception
        )
    
    def handle_error(
        self,
        error: DigiSFError,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Handle an error and return recovery information.
        
        Args:
            error: The error to handle
            context: Additional context information
        
        Returns:
            Dictionary with handling information and recovery strategy
        """
        # Log the error
        logger.error(f"Error handled: {error}")
        
        # Store in history
        self.error_history.append(error)
        
        # Get recovery strategy
        strategy = self.recovery_strategies.get(
            error.category,
            lambda e: {"action": "log_and_continue", "message": "Error logged, continuing execution"}
        )
        
        # Execute recovery strategy
        recovery_info = strategy(error)
        
        # Add context
        if context:
            recovery_info['context'] = context
        
        return {
            "error": error.to_dict(),
            "recovery": recovery_info,
            "error_count": len(self.error_history),
            "should_retry": error.severity in [ErrorSeverity.LOW, ErrorSeverity.MEDIUM]
        }
    
    def get_recovery_strategy(self, error: DigiSFError) -> Callable:
        """Get the recovery strategy for an error."""
        return self.recovery_strategies.get(
            error.category,
            lambda e: {"action": "log_and_continue"}
        )
    
    def get_error_summary(self) -> Dict[str, Any]:
        """Get summary of all errors encountered."""
        if not self.error_history:
            return {"total_errors": 0, "message": "No errors encountered"}
        
        # Count by category
        by_category = {}
        by_severity = {}
        
        for error in self.error_history:
            # By category
            cat = error.category.value
            by_category[cat] = by_category.get(cat, 0) + 1
            
            # By severity
            sev = error.severity.name
            by_severity[sev] = by_severity.get(sev, 0) + 1
        
        return {
            "total_errors": len(self.error_history),
            "by_category": by_category,
            "by_severity": by_severity,
            "recent_errors": [e.to_dict() for e in self.error_history[-5:]]
        }
    
    def clear_history(self):
        """Clear error history."""
        self.error_history.clear()


def retry_with_backoff(
    max_retries: int = 3,
    backoff_factor: float = 2.0,
    exceptions: tuple = (Exception,)
):
    """
    Decorator for retrying functions with exponential backoff.
    
    Args:
        max_retries: Maximum number of retries
        backoff_factor: Factor to multiply delay by on each retry
        exceptions: Tuple of exceptions to catch and retry
    
    Returns:
        Decorated function
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    
                    if attempt < max_retries:
                        delay = backoff_factor ** attempt
                        logger.warning(
                            f"Attempt {attempt + 1} failed: {e}. "
                            f"Retrying in {delay:.2f}s..."
                        )
                        import time
                        time.sleep(delay)
                    else:
                        logger.error(f"All {max_retries + 1} attempts failed: {e}")
                        raise
            
            raise last_exception
        
        return wrapper
    return decorator


def safe_execute(
    default_return: Any = None,
    error_handler: Optional[ErrorHandler] = None
):
    """
    Decorator for safe function execution with error handling.
    
    Args:
        default_return: Value to return on error
        error_handler: Custom error handler
    
    Returns:
        Decorated function
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                handler = error_handler or ErrorHandler()
                classified_error = handler.classify_error(e)
                result = handler.handle_error(classified_error, context={
                    "function": func.__name__,
                    "args": str(args)[:100],
                    "kwargs": str(kwargs)[:100]
                })
                
                logger.error(
                    f"Error in {func.__name__}: {classified_error.message}. "
                    f"Recovery action: {result['recovery'].get('action', 'unknown')}"
                )
                
                return default_return
        
        return wrapper
    return decorator


class SafeExecutor:
    """
    Context manager for safe execution with error handling.
    
    Usage:
        with SafeExecutor() as executor:
            result = some_risky_operation()
            if executor.has_error:
                print(f"Error: {executor.last_error}")
    """
    
    def __init__(self, error_handler: Optional[ErrorHandler] = None):
        self.error_handler = error_handler or ErrorHandler()
        self.last_result = None
        self.has_error = False
        self.last_error: Optional[DigiSFError] = None
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            # An exception occurred
            self.has_error = True
            self.last_error = self.error_handler.classify_error(exc_val)
            self.error_handler.handle_error(
                self.last_error,
                context={"exception_type": exc_type.__name__}
            )
            return True  # Suppress exception
        
        return False
    
    def execute(self, func: Callable, *args, **kwargs) -> Any:
        """Execute a function safely."""
        try:
            self.last_result = func(*args, **kwargs)
            return self.last_result
        except Exception as e:
            self.has_error = True
            self.last_error = self.error_handler.classify_error(e)
            self.error_handler.handle_error(
                self.last_error,
                context={"function": func.__name__}
            )
            return None
    
    def get_error_summary(self) -> Dict[str, Any]:
        """Get error summary."""
        return self.error_handler.get_error_summary()


# Integration helper for agent
class AgentErrorHandler:
    """
    Specialized error handler for the data science agent.
    
    Provides agent-specific error handling and recovery.
    """
    
    def __init__(self):
        self.handler = ErrorHandler(max_retries=3, backoff_factor=2.0)
        self.context_stack: List[Dict[str, Any]] = []
    
    def push_context(self, context: Dict[str, Any]):
        """Push a new context onto the stack."""
        self.context_stack.append(context)
    
    def pop_context(self):
        """Pop the current context."""
        if self.context_stack:
            self.context_stack.pop()
    
    def get_current_context(self) -> Dict[str, Any]:
        """Get the current context."""
        if self.context_stack:
            return self.context_stack[-1]
        return {}
    
    def handle_agent_error(
        self,
        error: Exception,
        step_name: str
    ) -> Dict[str, Any]:
        """
        Handle an error during agent execution.
        
        Args:
            error: The exception that occurred
            step_name: Name of the step where error occurred
        
        Returns:
            Dictionary with handling information
        """
        # Classify the error
        classified = self.handler.classify_error(error)
        
        # Get current context
        context = self.get_current_context()
        context['step'] = step_name
        
        # Handle the error
        result = self.handler.handle_error(classified, context)
        
        # Log the error
        logger.error(
            f"Agent error at step '{step_name}': {classified.message}. "
            f"Recovery: {result['recovery'].get('action', 'unknown')}"
        )
        
        return result
    
    def should_retry_step(self, error: Exception) -> bool:
        """Determine if a step should be retried."""
        classified = self.handler.classify_error(error)
        return classified.severity in [ErrorSeverity.LOW, ErrorSeverity.MEDIUM]
    
    def get_recovery_action(self, error: Exception) -> str:
        """Get the recovery action for an error."""
        classified = self.handler.classify_error(error)
        strategy = self.handler.get_recovery_strategy(classified)
        result = strategy(classified)
        return result.get('action', 'unknown')
    
    def log_step_start(self, step_name: str):
        """Log the start of a step."""
        logger.info(f"Starting step: {step_name}")
        self.push_context({"step": step_name, "start_time": datetime.now().isoformat()})
    
    def log_step_complete(self, step_name: str, result: Any = None):
        """Log the completion of a step."""
        context = self.get_current_context()
        context['end_time'] = datetime.now().isoformat()
        context['result'] = str(result)[:100] if result else None
        
        logger.info(f"Completed step: {step_name}")
        self.pop_context()
