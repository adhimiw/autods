"""
Multi-Model LLM Manager for DigiSF AutoDS
==========================================
Supports routing requests between multiple LLM providers
(Mistral, Qwen, OpenAI, etc.) for enhanced capabilities.

Author: MiniMax Agent
Version: 1.0.0
"""

import json
import os
import sys
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field
from enum import Enum

import httpx
import yaml

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from config import load_settings

logger = logging.getLogger(__name__)


class ModelName(Enum):
    """Supported model names."""
    QWEN = "qwen"
    MISTRAL = "mistral"
    GPT4 = "gpt4"
    CLAUDE = "claude"


class RoutingStrategy(Enum):
    """Strategies for routing requests to models."""
    AUTO = "auto"  # Best model for task
    ROUND_ROBIN = "round_robin"  # Alternate between models
    SPECIFIC = "specific"  # Use specified model


@dataclass
class ModelConfig:
    """Configuration for a single model."""
    name: str
    provider: str
    base_url: str
    api_key_env: str
    strengths: List[str] = field(default_factory=list)
    context_length: int = 32000
    temperature: float = 0.1
    max_tokens: int = 4000


class MultiModelManager:
    """
    Manages multiple LLM models with intelligent routing.
    
    Features:
    - Load configurations for multiple models
    - Intelligent routing based on task type
    - Round-robin load balancing
    - Fallback between models
    - Cost optimization
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize the multi-model manager.
        
        Args:
            config_path: Path to configuration file
        """
        self.settings = load_settings()
        self.models: Dict[str, ModelConfig] = {}
        self.clients: Dict[str, Any] = {}
        self.usage_stats: Dict[str, int] = {}
        self.current_round_robin: int = 0
        
        # Load model configurations
        self._load_model_configs()
        
        # Initialize clients
        self._initialize_clients()
        
        logger.info(f"Multi-model manager initialized with {len(self.models)} models")
    
    def _load_model_configs(self):
        """Load model configurations from settings."""
        llm_config = self.settings.get('llm', {})
        multi_model = llm_config.get('multi_model', {})
        
        if not multi_model.get('enabled', False):
            # Single model mode - convert to multi
            self.models['qwen'] = ModelConfig(
                name=llm_config.get('model', 'Qwen/Qwen3-Coder-480B-A35B-Instruct'),
                provider=llm_config.get('provider', 'baseten'),
                base_url=llm_config.get('base_url', ''),
                api_key_env=llm_config.get('api_key_env', 'OPENAI_API_KEY'),
                strengths=["coding", "analysis", "reasoning"],
                context_length=32000
            )
            return
        
        # Load multiple models
        models_config = multi_model.get('models', {})
        
        for model_id, model_data in models_config.items():
            self.models[model_id] = ModelConfig(
                name=model_data.get('name', model_id),
                provider=model_data.get('provider', 'openai'),
                base_url=model_data.get('base_url', ''),
                api_key_env=model_data.get('api_key_env', 'OPENAI_API_KEY'),
                strengths=model_data.get('strengths', []),
                context_length=model_data.get('context_length', 32000)
            )
            self.usage_stats[model_id] = 0
    
    def _initialize_clients(self):
        """Initialize API clients for each model."""
        for model_id, config in self.models.items():
            try:
                # Check for API key
                api_key = os.environ.get(config.api_key_env)
                if not api_key:
                    logger.warning(f"No API key found for {model_id} (env: {config.api_key_env})")
                    continue
                
                # Special handling for Baseten (requires Api-Key header, not Bearer)
                if config.provider == "baseten":
                    # Create httpx client with custom Baseten authentication
                    self.clients[model_id] = {
                        "type": "baseten",
                        "api_key": api_key,
                        "base_url": config.base_url,
                        "model": config.name
                    }
                    logger.info(f"✓ Initialized Baseten client for {model_id}")
                else:
                    # Standard OpenAI-compatible API (Mistral, OpenAI, etc.)
                    try:
                        from openai import OpenAI
                        
                        self.clients[model_id] = OpenAI(
                            api_key=api_key,
                            base_url=config.base_url if config.base_url else None
                        )
                        
                        logger.info(f"✓ Initialized client for {model_id} ({config.provider})")
                        
                    except ImportError as ie:
                        logger.error(f"OpenAI client not available: {ie}")
                    
            except Exception as e:
                logger.error(f"Failed to initialize {model_id}: {e}")
    
    def _select_model(self, task_type: str, strategy: str = "auto") -> str:
        """
        Select the best model for a task.
        
        Args:
            task_type: Type of task (coding, analysis, math, etc.)
            strategy: Routing strategy
        
        Returns:
            Model ID to use
        """
        if len(self.models) == 1:
            return list(self.models.keys())[0]
        
        if strategy == "round_robin":
            # Round-robin selection
            model_ids = list(self.models.keys())
            self.current_round_robin = (self.current_round_robin + 1) % len(model_ids)
            return model_ids[self.current_round_robin]
        
        if strategy == "specific":
            # Use default model
            multi_model = self.settings.get('llm', {}).get('multi_model', {})
            return multi_model.get('default_model', 'qwen')
        
        # Auto-selection based on task
        task_keywords = {
            'coding': ['code', 'program', 'python', 'function', 'class', 'algorithm'],
            'analysis': ['analyze', 'data', 'pattern', 'trend', 'statistics'],
            'math': ['calculate', 'math', 'equation', 'statistics', 'probability'],
            'reasoning': ['reason', 'logic', 'infer', 'deduce', 'conclude'],
            'general': ['describe', 'explain', 'summarize', 'what', 'how']
        }
        
        # Find best matching model
        best_model = None
        best_match_score = 0
        
        task_type_lower = task_type.lower()
        
        for model_id, config in self.models.items():
            score = 0
            
            # Check strengths
            for strength in config.strengths:
                if any(keyword in task_type_lower for keyword in strength.split(',')):
                    score += 2
            
            # Prefer less used models
            usage_bonus = 10 - self.usage_stats.get(model_id, 0)
            score += usage_bonus * 0.1
            
            if score > best_match_score:
                best_match_score = score
                best_model = model_id
        
        return best_model or 'qwen'
    
    def generate(
        self,
        prompt: str,
        task_type: str = "general",
        model_id: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        _tried_models: Optional[set] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Generate text using the selected model.
        
        Args:
            prompt: Input prompt
            task_type: Type of task for routing
            model_id: Specific model to use (overrides auto-selection)
            temperature: Generation temperature
            max_tokens: Maximum tokens to generate
            _tried_models: Internal tracking of models already tried (for recursion prevention)
            **kwargs: Additional parameters
        
        Returns:
            Dictionary with response and metadata
        """
        # Initialize tried models set for recursion tracking
        if _tried_models is None:
            _tried_models = set()
        
        # Select model
        if model_id is None:
            strategy = self.settings.get('llm', {}).get('multi_model', {}).get('routing_strategy', 'auto')
            model_id = self._select_model(task_type, strategy)
        
        if model_id not in self.clients:
            # Fallback to first available
            available = list(self.clients.keys())
            if not available:
                return {
                    "status": "error",
                    "error": "No API clients available",
                    "message": "Configure at least one LLM provider"
                }
            model_id = available[0]
        
        config = self.models[model_id]
        
        # Use provided params or defaults
        temperature = temperature if temperature is not None else config.temperature
        max_tokens = max_tokens if max_tokens is not None else config.max_tokens
        
        try:
            # Call API
            client = self.clients[model_id]
            
            # Handle Baseten API (direct HTTP call with Api-Key auth)
            if isinstance(client, dict) and client.get("type") == "baseten":
                response = self._call_baseten_api(
                    client, prompt, config, temperature, max_tokens, **kwargs
                )
            else:
                # Standard OpenAI-compatible API
                response = client.chat.completions.create(
                    model=config.name,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=temperature,
                    max_tokens=max_tokens,
                    **kwargs
                )
            
            # Update usage stats
            self.usage_stats[model_id] = self.usage_stats.get(model_id, 0) + 1
            
            # Extract response (handle both OpenAI and Baseten formats)
            if isinstance(response, dict):
                # Baseten returns JSON dict
                content = response["choices"][0]["message"]["content"]
                usage = response.get("usage", {})
                tokens = {
                    "prompt": usage.get("prompt_tokens"),
                    "completion": usage.get("completion_tokens"),
                    "total": usage.get("total_tokens")
                }
            else:
                # OpenAI returns response object
                content = response.choices[0].message.content
                tokens = {
                    "prompt": response.usage.prompt_tokens if hasattr(response, 'usage') else None,
                    "completion": response.usage.completion_tokens if hasattr(response, 'usage') else None,
                    "total": response.usage.total_tokens if hasattr(response, 'usage') else None
                }
            
            result = {
                "status": "success",
                "content": content,
                "model": model_id,
                "model_name": config.name,
                "provider": config.provider,
                "usage": self.usage_stats.copy(),
                "tokens": tokens
            }
            
            logger.info(f"Generated response using {model_id} ({config.name})")
            return result
            
        except httpx.HTTPStatusError as e:
            # Handle HTTP errors from Baseten
            error_msg = f"HTTP {e.response.status_code}: {e.response.text}"
            logger.error(f"Generation failed with {model_id}: {error_msg}")
            raise Exception(error_msg)
        except Exception as e:
            logger.error(f"Generation failed with {model_id}: {e}")
            
            # Track this model as tried
            _tried_models.add(model_id)
            
            # Try fallback model if available and not yet tried
            available_models = [mid for mid in self.clients.keys() if mid not in _tried_models]
            
            if available_models:
                fallback = available_models[0]
                logger.info(f"Trying fallback model: {fallback}")
                return self.generate(
                    prompt, task_type, model_id=fallback,
                    temperature=temperature, max_tokens=max_tokens,
                    _tried_models=_tried_models, **kwargs
                )
            
            # All models have been tried and failed
            return {
                "status": "error",
                "error": str(e),
                "model": model_id,
                "message": f"Generation failed after trying models: {', '.join(_tried_models)}"
            }
    
    def _call_baseten_api(self, client_config: Dict, prompt: str, config: ModelConfig,
                          temperature: float, max_tokens: int, **kwargs) -> Any:
        """
        Make direct API call to Baseten using httpx with correct Api-Key authentication.
        
        Args:
            client_config: Baseten client configuration
            prompt: Input prompt
            config: Model configuration
            temperature: Generation temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Additional parameters
        
        Returns:
            API response object as dictionary
        """
        base_url = client_config["base_url"]
        api_key = client_config["api_key"]
        model = client_config["model"]
        
        url = f"{base_url}/chat/completions"
        
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        
        # Add any additional kwargs to payload
        for key, value in kwargs.items():
            if key not in ["model", "messages", "temperature", "max_tokens"]:
                payload[key] = value
        
        headers = {
            "Authorization": f"Api-Key {api_key}",
            "Content-Type": "application/json"
        }
        
        with httpx.Client(timeout=60.0) as client:
            response = client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            return response.json()
    
    def generate_structured(
        self,
        prompt: str,
        schema: Dict[str, Any],
        task_type: str = "general",
        **kwargs
    ) -> Dict[str, Any]:
        """
        Generate structured output (JSON) using the selected model.
        
        Args:
            prompt: Input prompt
            schema: JSON schema for response
            task_type: Type of task for routing
        
        Returns:
            Dictionary with parsed response
        """
        # Enhance prompt for structured output
        structured_prompt = f"""{prompt}

Please respond in valid JSON format matching this schema:
```json
{json.dumps(schema, indent=2)}
```

Do not include any other text or explanations outside the JSON.
"""
        
        result = self.generate(structured_prompt, task_type, **kwargs)
        
        if result['status'] == 'success':
            # Try to parse JSON
            try:
                # Extract JSON from response
                content = result['content']
                
                # Handle markdown code blocks
                if '```json' in content:
                    content = content.split('```json')[1].split('```')[0]
                elif '```' in content:
                    content = content.split('```')[1].split('```')[0]
                
                parsed = json.loads(content.strip())
                result['parsed'] = parsed
                result['content'] = parsed
                
            except json.JSONDecodeError as e:
                result['status'] = 'error'
                result['error'] = f"JSON parse failed: {e}"
                result['raw_content'] = result['content']
        
        return result
    
    def get_status(self) -> Dict[str, Any]:
        """Get status of all models."""
        return {
            "enabled": len(self.clients) > 0,
            "models": {
                mid: {
                    "config": {
                        "name": cfg.name,
                        "provider": cfg.provider,
                        "strengths": cfg.strengths
                    },
                    "client_initialized": mid in self.clients,
                    "usage_count": self.usage_stats.get(mid, 0)
                }
                for mid, cfg in self.models.items()
            },
            "total_requests": sum(self.usage_stats.values()),
            "routing_strategy": self.settings.get('llm', {}).get('multi_model', {}).get('routing_strategy', 'auto')
        }
    
    def compare_models(
        self,
        prompt: str,
        model_ids: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Generate response from multiple models for comparison.
        
        Args:
            prompt: Input prompt
            model_ids: Models to compare (default: all available)
        
        Returns:
            Dictionary with responses from each model
        """
        if model_ids is None:
            model_ids = list(self.clients.keys())
        
        results = {}
        
        for model_id in model_ids:
            if model_id in self.clients:
                result = self.generate(prompt, model_id=model_id)
                results[model_id] = result
        
        return {
            "status": "success" if results else "error",
            "prompt": prompt,
            "responses": results,
            "comparison": {
                mid: {
                    "length": len(r.get('content', '')),
                    "tokens": r.get('tokens', {}).get('total'),
                    "success": r.get('status') == 'success'
                }
                for mid, r in results.items()
            }
        }


# Convenience function
def get_multi_model_manager() -> MultiModelManager:
    """Get or create the multi-model manager instance."""
    return MultiModelManager()
