"""
Mistral API Client for LLM Integration

This module provides a comprehensive client for interacting with Mistral's
API services including chat completions, embeddings, and streaming responses.
It includes proper error handling, retry logic, and token tracking integration.

Author: DIGISF'26 Proof of Concept
"""

import json
import time
from typing import List, Dict, Any, Optional, AsyncIterator, Callable
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class MistralModel(Enum):
    """Available Mistral model endpoints."""
    MISTRAL_SMALL = "mistral-small-latest"
    MISTRAL_MEDIUM = "mistral-medium-latest"
    MISTRAL_LARGE = "mistral-large-latest"
    CODESTRAL = "codestral-latest"
    OPEN_MISTRAL_7B = "open-mistral-7b"
    OPEN_MIXTRAL_8X7B = "open-mixtral-8x7b"
    OPEN_MIXTRAL_8X22B = "open-mixtral-8x22b"
    MISTRAL_EMBED = "mistral-embed"


class MessageRole(Enum):
    """Message role classifications for chat completions."""
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


@dataclass
class ChatMessage:
    """
    Represents a single message in a conversation.

    Attributes:
        role: The role of the message sender
        content: The text content of the message
        name: Optional name for the message sender
        tool_calls: Optional tool calls requested by the model
        tool_call_id: ID of the tool call this message responds to
    """
    role: MessageRole
    content: str
    name: Optional[str] = None
    tool_calls: Optional[List[Dict[str, Any]]] = None
    tool_call_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert message to dictionary format for API."""
        message = {"role": self.role.value, "content": self.content}

        if self.name:
            message["name"] = self.name

        if self.tool_calls:
            message["tool_calls"] = self.tool_calls

        if self.tool_call_id:
            message["tool_call_id"] = self.tool_call_id

        return message

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ChatMessage':
        """Create message from dictionary."""
        return cls(
            role=MessageRole(data['role']),
            content=data.get('content', ''),
            name=data.get('name'),
            tool_calls=data.get('tool_calls'),
            tool_call_id=data.get('tool_call_id')
        )

    @classmethod
    def system_message(cls, content: str) -> 'ChatMessage':
        """Create a system message."""
        return cls(role=MessageRole.SYSTEM, content=content)

    @classmethod
    def user_message(cls, content: str) -> 'ChatMessage':
        """Create a user message."""
        return cls(role=MessageRole.USER, content=content)

    @classmethod
    def assistant_message(cls, content: str) -> 'ChatMessage':
        """Create an assistant message."""
        return cls(role=MessageRole.ASSISTANT, content=content)


@dataclass
class UsageInfo:
    """
    Token usage information from API response.

    Attributes:
        prompt_tokens: Number of tokens in the prompt
        completion_tokens: Number of tokens in the completion
        total_tokens: Total number of tokens
    """
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0

    @property
    def cost_usd(self) -> float:
        """Calculate approximate cost in USD (example rates)."""
        # Example pricing per 1M tokens
        input_cost_per_m = 2.0
        output_cost_per_m = 6.0

        return (self.prompt_tokens / 1_000_000) * input_cost_per_m + \
               (self.completion_tokens / 1_000_000) * output_cost_per_m


@dataclass
class ChatCompletionResponse:
    """
    Response from a chat completion request.

    Attributes:
        id: Unique identifier for the response
        object: Type of object (typically "chat.completion")
        created: Timestamp of creation
        model: Model used for completion
        choices: List of completion choices
        usage: Token usage information
        system_fingerprint: Optional system fingerprint
    """
    id: str
    object: str
    created: int
    model: str
    choices: List[Dict[str, Any]]
    usage: UsageInfo
    system_fingerprint: Optional[str] = None


class MistralAPIError(Exception):
    """Base exception for Mistral API errors."""

    def __init__(self, message: str, status_code: int = None, response: Dict = None):
        super().__init__(message)
        self.status_code = status_code
        self.response = response


class RateLimitError(MistralAPIError):
    """Raised when rate limit is exceeded."""
    pass


class AuthenticationError(MistralAPIError):
    """Raised when authentication fails."""
    pass


class MistralClient:
    """
    Client for interacting with Mistral API.

    Provides methods for:
    - Chat completions (synchronous and streaming)
    - Embeddings generation
    - Error handling with retries

    Attributes:
        api_key: Mistral API key
        base_url: Base URL for API requests
        timeout: Request timeout in seconds
        max_retries: Maximum number of retry attempts
    """

    BASE_URL = "https://api.mistral.ai/v1"

    def __init__(
        self,
        api_key: str,
        base_url: str = None,
        timeout: float = 60.0,
        max_retries: int = 3
    ):
        """
        Initialize the Mistral client.

        Args:
            api_key: Mistral API key
            base_url: Optional custom base URL
            timeout: Request timeout in seconds
            max_retries: Maximum retry attempts for failed requests
        """
        self.api_key = api_key
        self.base_url = base_url or self.BASE_URL
        self.timeout = timeout
        self.max_retries = max_retries
        self._session = None

    def _get_session(self):
        """Get or create HTTP session."""
        if self._session is None:
            import requests
            self._session = requests.Session()
            self._session.headers.update({
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json"
            })
        return self._session

    def _make_request(
        self,
        method: str,
        endpoint: str,
        data: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Make an HTTP request to the Mistral API.

        Includes retry logic for transient errors.

        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint
            data: Request body data

        Returns:
            JSON response data

        Raises:
            MistralAPIError: On API errors
        """
        import requests

        url = f"{self.base_url}/{endpoint}"
        session = self._get_session()

        last_error = None
        for attempt in range(self.max_retries):
            try:
                if method == "GET":
                    response = session.get(url, timeout=self.timeout)
                elif method == "POST":
                    response = session.post(
                        url, json=data, timeout=self.timeout
                    )
                else:
                    raise ValueError(f"Unsupported method: {method}")

                # Handle different status codes
                if response.status_code == 200:
                    return response.json()

                elif response.status_code == 401:
                    raise AuthenticationError(
                        "Invalid API key",
                        status_code=401,
                        response=response.json() if response.content else None
                    )

                elif response.status_code == 429:
                    # Rate limit - wait and retry
                    retry_after = int(response.headers.get('Retry-After', 1))
                    logger.warning(f"Rate limited, waiting {retry_after}s")
                    time.sleep(retry_after)
                    last_error = RateLimitError(
                        "Rate limit exceeded",
                        status_code=429
                    )
                    continue

                else:
                    error_data = response.json() if response.content else {}
                    raise MistralAPIError(
                        error_data.get('message', 'API error'),
                        status_code=response.status_code,
                        response=error_data
                    )

            except requests.exceptions.Timeout:
                last_error = MistralAPIError("Request timed out")
            except requests.exceptions.RequestException as e:
                last_error = MistralAPIError(f"Request failed: {str(e)}")

            # Wait before retry (exponential backoff)
            wait_time = (2 ** attempt) * 0.5
            logger.warning(f"Request failed, retrying in {wait_time}s")
            time.sleep(wait_time)

        raise last_error or MistralAPIError("Max retries exceeded")

    def chat_complete(
        self,
        model: str,
        messages: List[ChatMessage],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        top_p: Optional[float] = None,
        stream: bool = False,
        safe_prompt: bool = False,
        random_seed: Optional[int] = None
    ) -> ChatCompletionResponse:
        """
        Create a chat completion.

        Args:
            model: Model to use for completion
            messages: List of chat messages
            temperature: Sampling temperature (0-2)
            max_tokens: Maximum tokens in completion
            top_p: Top-p sampling parameter
            stream: Whether to stream the response
            safe_prompt: Whether to use safe prompt
            random_seed: Optional random seed for reproducibility

        Returns:
            ChatCompletionResponse with the model's response
        """
        # Convert messages to API format
        messages_data = [msg.to_dict() for msg in messages]

        # Build request payload
        payload: Dict[str, Any] = {
            "model": model,
            "messages": messages_data,
            "temperature": temperature,
            "stream": stream,
            "safe_prompt": safe_prompt
        }

        if max_tokens is not None:
            payload["max_tokens"] = max_tokens

        if top_p is not None:
            payload["top_p"] = top_p

        if random_seed is not None:
            payload["random_seed"] = random_seed

        # Make request
        response = self._make_request("POST", "chat/completions", payload)

        # Parse response
        usage = response.get('usage', {})
        usage_info = UsageInfo(
            prompt_tokens=usage.get('prompt_tokens', 0),
            completion_tokens=usage.get('completion_tokens', 0),
            total_tokens=usage.get('total_tokens', 0)
        )

        return ChatCompletionResponse(
            id=response.get('id', ''),
            object=response.get('object', ''),
            created=response.get('created', 0),
            model=response.get('model', model),
            choices=response.get('choices', []),
            usage=usage_info,
            system_fingerprint=response.get('system_fingerprint')
        )

    def stream_chat(
        self,
        model: str,
        messages: List[ChatMessage],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        top_p: Optional[float] = None,
        safe_prompt: bool = False
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        Stream a chat completion.

        Yields chunks of the response as they become available.

        Args:
            model: Model to use for completion
            messages: List of chat messages
            temperature: Sampling temperature
            max_tokens: Maximum tokens in completion
            top_p: Top-p sampling parameter
            safe_prompt: Whether to use safe prompt

        Yields:
            Dictionaries containing response chunks
        """
        import requests

        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "text/event-stream"
        }

        payload = {
            "model": model,
            "messages": [msg.to_dict() for msg in messages],
            "temperature": temperature,
            "stream": True,
            "safe_prompt": safe_prompt
        }

        if max_tokens is not None:
            payload["max_tokens"] = max_tokens

        if top_p is not None:
            payload["top_p"] = top_p

        try:
            response = requests.post(
                url, json=payload, headers=headers,
                timeout=self.timeout, stream=True
            )

            for line in response.iter_lines(decode_unicode=True):
                if line.startswith('data: '):
                    data = line[6:]
                    if data != '[DONE]':
                        yield json.loads(data)

        except Exception as e:
            logger.error(f"Streaming error: {e}")
            raise

    def embed(
        self,
        model: str,
        input_texts: List[str],
        encoding_format: str = "float"
    ) -> Dict[str, Any]:
        """
        Generate embeddings for texts.

        Args:
            model: Embedding model to use
            input_texts: List of texts to embed
            encoding_format: Format of the embeddings

        Returns:
            Dictionary with embeddings
        """
        payload = {
            "model": model,
            "input": input_texts,
            "encoding_format": encoding_format
        }

        return self._make_request("POST", "embeddings", payload)


class MistralAgentClient:
    """
    High-level client for agent interactions.

    Provides agent-specific functionality including:
    - System prompt management
    - Conversation history
    - Tool integration
    - Code generation

    Attributes:
        client: Base MistralClient instance
        model: Model to use for agent
        system_prompt: Agent's system prompt
        conversation: Conversation history
    """

    DEFAULT_SYSTEM_PROMPT = """You are a Data Intelligence Agent specialized in data analysis,
code generation, and insight extraction. You have access to tools for file operations,
data processing, and code execution. Your goal is to help users understand their data
and generate actionable insights.

Guidelines:
1. Always explain your reasoning process
2. When generating code, ensure it is correct and efficient
3. Use appropriate data visualization when helpful
4. Consider edge cases and error conditions
5. Provide clear, actionable recommendations
"""

    def __init__(
        self,
        api_key: str,
        model: str = MistralModel.MISTRAL_LARGE.value,
        system_prompt: Optional[str] = None
    ):
        """
        Initialize the agent client.

        Args:
            api_key: Mistral API key
            model: Model to use
            system_prompt: Custom system prompt
        """
        self.client = MistralClient(api_key)
        self.model = model
        self.system_prompt = system_prompt or self.DEFAULT_SYSTEM_PROMPT
        self.conversation: List[ChatMessage] = []

    def reset_conversation(self) -> None:
        """Reset the conversation history."""
        self.conversation = [ChatMessage.system_message(self.system_prompt)]

    def add_message(self, message: ChatMessage) -> None:
        """Add a message to the conversation."""
        self.conversation.append(message)

    def analyze_data(
        self,
        data_summary: str,
        user_query: str
    ) -> Dict[str, Any]:
        """
        Analyze data and generate insights.

        Args:
            data_summary: Summary of the loaded data
            user_query: User's analysis request

        Returns:
            Dictionary with analysis results
        """
        # Build the prompt
        prompt = f"""
## Data Context
{data_summary}

## User Request
{user_query}

Please analyze the data and provide insights. If code is needed to answer
the question, provide it in a code block. After the code, provide a summary
of the findings.
"""

        self.conversation.append(ChatMessage.user_message(prompt))

        # Get completion
        response = self.client.chat_complete(
            model=self.model,
            messages=self.conversation,
            temperature=0.3  # Lower temperature for analytical tasks
        )

        # Add assistant response to conversation
        assistant_msg = ChatMessage.assistant_message(
            response.choices[0]['message']['content']
        )
        self.conversation.append(assistant_msg)

        return {
            'content': response.choices[0]['message']['content'],
            'usage': response.usage,
            'model': response.model
        }

    def generate_code(
        self,
        task_description: str,
        language: str = "python"
    ) -> Dict[str, Any]:
        """
        Generate code for a specific task.

        Args:
            task_description: Description of the coding task
            language: Programming language

        Returns:
            Dictionary with generated code
        """
        prompt = f"""
Generate {language} code for the following task:

{task_description}

Provide only the code in a properly formatted code block. Include comments
where helpful for understanding.
"""

        self.conversation.append(ChatMessage.user_message(prompt))

        response = self.client.chat_complete(
            model=self.model,
            messages=self.conversation,
            temperature=0.2  # Low temperature for code generation
        )

        content = response.choices[0]['message']['content']

        # Extract code block
        code = self._extract_code_block(content, language)

        self.conversation.append(ChatMessage.assistant_message(content))

        return {
            'full_response': content,
            'code': code,
            'language': language,
            'usage': response.usage
        }

    def _extract_code_block(self, content: str, language: str) -> str:
        """Extract code from a markdown code block."""
        import re

        pattern = rf"```{language}\s*\n(.*?)```"
        match = re.search(pattern, content, re.DOTALL)

        if match:
            return match.group(1).strip()

        # Try without language specification
        pattern = r"```\s*\n(.*?)```"
        match = re.search(pattern, content, re.DOTALL)

        if match:
            return match.group(1).strip()

        return content  # Return full content if no code block found

    def summarize_results(
        self,
        results: Dict[str, Any],
        context: str = ""
    ) -> Dict[str, Any]:
        """
        Summarize analysis results.

        Args:
            results: Results to summarize
            context: Additional context

        Returns:
            Dictionary with summary
        """
        import json

        prompt = f"""
## Analysis Results
{json.dumps(results, indent=2)}

## Additional Context
{context}

Please provide a concise summary of these results in plain language.
Highlight key findings and any actionable recommendations.
"""

        self.conversation.append(ChatMessage.user_message(prompt))

        response = self.client.chat_complete(
            model=self.model,
            messages=self.conversation,
            temperature=0.5
        )

        content = response.choices[0]['message']['content']

        self.conversation.append(ChatMessage.assistant_message(content))

        return {
            'summary': content,
            'usage': response.usage
        }

    def continue_conversation(self, user_input: str) -> Dict[str, Any]:
        """
        Continue the conversation with user input.

        Args:
            user_input: User's message

        Returns:
            Dictionary with assistant response
        """
        self.conversation.append(ChatMessage.user_message(user_input))

        response = self.client.chat_complete(
            model=self.model,
            messages=self.conversation,
            temperature=0.7
        )

        content = response.choices[0]['message']['content']

        self.conversation.append(ChatMessage.assistant_message(content))

        return {
            'content': content,
            'usage': response.usage
        }

    def get_conversation_history(self) -> List[Dict[str, str]]:
        """Get conversation history in API format."""
        return [msg.to_dict() for msg in self.conversation]
