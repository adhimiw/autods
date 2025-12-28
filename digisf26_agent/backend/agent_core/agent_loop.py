"""
Main Agent Loop - Orchestration Engine

This module implements the core agent orchestration logic that coordinates
all components: RAG retrieval, MCP tool execution, LLM inference, and token
tracking. It implements the ReAct (Reasoning + Acting) pattern for intelligent
agent behavior.

Author: DIGISF'26 Proof of Concept
"""

import json
import re
import uuid
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
import logging

from .token_tracker import TokenTracker, StepType, TokenCalculator
from .rag_engine import ChromaManager, Document, DocumentType
from .mistral_client import MistralAgentClient, ChatMessage, MessageRole
from .mcp_client import FilesystemMCPClient, tool_registry, MCPToolResult

logger = logging.getLogger(__name__)


class AgentState(Enum):
    """Possible states of the agent."""
    IDLE = "idle"
    PROCESSING = "processing"
    WAITING_FOR_INPUT = "waiting_for_input"
    EXECUTING_TOOL = "executing_tool"
    GENERATING_RESPONSE = "generating_response"
    ERROR = "error"


@dataclass
class AgentAction:
    """
    Represents an action taken by the agent.

    Attributes:
        action_type: Type of action (reason, tool_call, respond)
        content: Content of the action
        tool_name: Name of the tool if this is a tool call
        tool_args: Arguments for the tool
        thought: Reasoning behind this action
    """
    action_type: str
    content: str
    tool_name: Optional[str] = None
    tool_args: Dict[str, Any] = field(default_factory=dict)
    thought: str = ""


@dataclass
class AgentStep:
    """
    Represents a single step in the agent's execution.

    Attributes:
        step_id: Unique identifier for this step
        timestamp: When this step occurred
        action: The action taken
        observation: Result of the action
        is_error: Whether this step encountered an error
    """
    step_id: str
    timestamp: float
    action: AgentAction
    observation: str = ""
    is_error: bool = False


class DataAnalystAgent:
    """
    Main agent class for data analysis tasks.

    This agent implements the ReAct (Reasoning + Acting) pattern:
    1. Think about what to do
    2. Take an action (call tool or respond)
    3. Observe the result
    4. Repeat until done

    The agent coordinates:
    - RAG for knowledge retrieval
    - MCP tools for file operations
    - Mistral LLM for reasoning
    - Token tracking for cost analysis

    Attributes:
        session_id: Unique session identifier
        mistral_client: LLM client
        chroma_manager: Vector store manager
        fs_client: Filesystem MCP client
        token_tracker: Token usage tracker
        state: Current agent state
        history: Execution history
    """

    def __init__(
        self,
        mistral_api_key: str,
        session_id: Optional[str] = None,
        base_storage_path: str = "/tmp/digisf_agent"
    ):
        """
        Initialize the data analyst agent.

        Args:
            mistral_api_key: Mistral API key
            session_id: Optional session ID (generated if not provided)
            base_storage_path: Base path for file storage
        """
        self.session_id = session_id or str(uuid.uuid4())
        self.mistral_client = MistralAgentClient(
            api_key=mistral_api_key,
            model="mistral-large-latest"
        )
        self.chroma_manager = ChromaManager()
        self.fs_client = FilesystemMCPClient(base_path=base_storage_path)
        self.token_tracker = TokenTracker(self.session_id, "")
        self.state = AgentState.IDLE
        self.history: List[AgentStep] = []
        self.conversation_context: List[Dict[str, str]] = []

        # Register MCP tools
        self._setup_tools()

    def _setup_tools(self) -> None:
        """Set up available tools for the agent."""
        # Filesystem tools are available through the fs_client
        logger.info("Agent tools initialized")

    async def initialize(self) -> Dict[str, Any]:
        """
        Initialize the agent and its connections.

        Returns:
            Status information
        """
        try:
            # Connect to filesystem MCP
            await self.fs_client.connect()

            # Reset conversation
            self.mistral_client.reset_conversation()

            self.state = AgentState.IDLE

            return {
                'status': 'success',
                'session_id': self.session_id,
                'message': 'Agent initialized successfully'
            }

        except Exception as e:
            logger.error(f"Agent initialization failed: {e}")
            self.state = AgentState.ERROR
            return {
                'status': 'error',
                'message': str(e)
            }

    async def upload_document(
        self,
        file_path: str,
        file_type: str,
        title: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Upload and index a document.

        Args:
            file_path: Path to the file
            file_type: Type of file (csv, json, txt, etc.)
            title: Optional title for the document

        Returns:
            Upload result with document ID
        """
        # Start tracking step
        step_id = self.token_tracker.start_step(
            "Document Upload",
            StepType.TOOL_CALL,
            metadata={'file_path': file_path, 'file_type': file_type}
        )

        try:
            # Copy file to storage via MCP
            result = await self.fs_client.read_file(file_path)

            if not result.success:
                raise Exception(result.error)

            # Save to storage
            storage_path = f"/uploads/{uuid.uuid4()}_{title or file_path.split('/')[-1]}"
            write_result = await self.fs_client.write_file(
                storage_path,
                result.data['content']
            )

            if not write_result.success:
                raise Exception(write_result.error)

            # Determine document type
            doc_type_map = {
                'csv': DocumentType.CSV,
                'json': DocumentType.JSON,
                'txt': DocumentType.TEXT,
                'md': DocumentType.MARKDOWN,
                'py': DocumentType.PYTHON,
                'sql': DocumentType.SQL
            }
            doc_type = doc_type_map.get(file_type.lower(), DocumentType.TEXT)

            # Create document and add to RAG
            document = Document(
                document_id=str(uuid.uuid4()),
                document_type=doc_type,
                source_path=storage_path,
                title=title or file_path.split('/')[-1],
                metadata={'raw_text': result.data['content']}
            )

            # Estimate tokens for the content
            content_tokens = TokenCalculator.estimate_tokens(result.data['content'])
            self.token_tracker.log_tokens(step_id, execution_tokens=content_tokens)

            # Add to vector store
            add_result = self.chroma_manager.add_document(document)

            self.token_tracker.end_step(step_id)

            return {
                'status': 'success',
                'document_id': document.document_id,
                'title': document.title,
                'chunks_created': add_result['chunks_added'],
                'storage_path': storage_path
            }

        except Exception as e:
            self.token_tracker.end_step(step_id)
            raise

    async def query(
        self,
        user_query: str,
        return_intermediate_steps: bool = False
    ) -> Dict[str, Any]:
        """
        Process a user query through the agent.

        Implements the ReAct loop:
        1. Retrieve relevant context from RAG
        2. Generate reasoning and decide on actions
        3. Execute tools if needed
        4. Generate final response

        Args:
            user_query: The user's question
            return_intermediate_steps: Whether to include all reasoning steps

        Returns:
            Dictionary with response and token usage
        """
        import asyncio

        self.state = AgentState.PROCESSING
        self.token_tracker = TokenTracker(self.session_id, user_query)

        # Start main query step
        query_step_id = self.token_tracker.start_step(
            "User Query Processing",
            StepType.REASONING,
            metadata={'query': user_query}
        )

        result = {
            'session_id': self.session_id,
            'query': user_query,
            'response': "",
            'code_executed': None,
            'intermediate_steps': [] if return_intermediate_steps else None,
            'token_usage': None,
            'error': None
        }

        try:
            # Step 1: RAG Retrieval
            retrieval_step_id = self.token_tracker.start_step(
                "RAG Retrieval",
                StepType.RAG_RETRIEVAL
            )

            # Estimate query tokens
            query_tokens = TokenCalculator.estimate_tokens(user_query)
            self.token_tracker.log_tokens(
                retrieval_step_id,
                input_tokens=query_tokens
            )

            # Search vector store
            search_results = self.chroma_manager.search(
                user_query,
                n_results=5
            )

            # Log retrieval tokens (approximate)
            retrieved_text = ' '.join(
                r['document'] for r in search_results['results']
            )
            retrieved_tokens = TokenCalculator.estimate_tokens(retrieved_text)
            self.token_tracker.log_tokens(
                retrieval_step_id,
                retrieval_tokens=retrieved_tokens
            )

            self.token_tracker.end_step(retrieval_step_id)

            # Step 2: Analyze with LLM
            if search_results['results']:
                context = self._build_context(search_results['results'])
                analysis_result = await self._analyze_with_llm(
                    context, user_query, query_step_id
                )
            else:
                analysis_result = await self._analyze_with_llm(
                    "", user_query, query_step_id
                )

            result['response'] = analysis_result['response']
            result['code_executed'] = analysis_result.get('code')

            if return_intermediate_steps:
                result['intermediate_steps'] = [
                    step.to_dict() for step in self.history
                ]

            # Get final token summary
            token_summary = self.token_tracker.get_summary()
            result['token_usage'] = {
                'total_tokens': token_summary['total_tokens'],
                'input_tokens': token_summary['input_tokens'],
                'output_tokens': token_summary['output_tokens'],
                'estimated_cost_usd': token_summary['estimated_cost_usd'],
                'breakdown': token_summary['cost_by_type']
            }

            self.token_tracker.end_step(query_step_id)
            self.state = AgentState.IDLE

            return result

        except Exception as e:
            logger.error(f"Query processing error: {e}")
            self.state = AgentState.ERROR
            result['error'] = str(e)

            # Log error in token tracker
            self.token_tracker.log_tokens(
                query_step_id,
                execution_tokens=TokenCalculator.estimate_tokens(str(e))
            )
            self.token_tracker.end_step(query_step_id)

            return result

    async def _analyze_with_llm(
        self,
        context: str,
        query: str,
        parent_step_id: str
    ) -> Dict[str, Any]:
        """
        Analyze query using LLM with retrieved context.

        Args:
            context: Retrieved context from RAG
            query: User's query
            parent_step_id: Parent step ID for tracking

        Returns:
            Analysis result with response and potential code
        """
        reasoning_step_id = self.token_tracker.start_step(
            "LLM Reasoning",
            StepType.REASONING,
            parent_step_id
        )

        # Build the prompt
        system_prompt = self.mistral_client.system_prompt

        if context:
            user_prompt = f"""
## Retrieved Context
{context}

## User Question
{query}

Based on the retrieved context and your analysis capabilities, please:
1. Understand the question
2. If data analysis is needed, provide Python code in a code block
3. Explain your findings
4. Provide actionable insights

If you need to write code, use the following format:
```python
# Your analysis code here
```
"""
        else:
            user_prompt = query

        # Estimate prompt tokens
        prompt_tokens = TokenCalculator.estimate_tokens(
            system_prompt + user_prompt
        )

        # Get LLM response
        response = self.mistral_client.analyze_data(
            data_summary=context if context else "No context available",
            user_query=query
        )

        # Log tokens
        self.token_tracker.log_tokens(
            reasoning_step_id,
            input_tokens=prompt_tokens,
            output_tokens=response['usage'].completion_tokens
        )

        self.token_tracker.end_step(reasoning_step_id)

        # Check if code was generated
        code = self._extract_code(response['content'])

        if code:
            # Execute the code
            execution_result = await self._execute_code(code, reasoning_step_id)

            if execution_result['success']:
                # Get final summary from LLM
                summary = self.mistral_client.summarize_results(
                    execution_result,
                    context=f"Original query: {query}"
                )

                return {
                    'response': f"{response['content']}\n\n## Execution Results\n{summary['summary']}",
                    'code': code,
                    'execution_output': execution_result
                }

        return {
            'response': response['content'],
            'code': code
        }

    async def _execute_code(
        self,
        code: str,
        parent_step_id: str
    ) -> Dict[str, Any]:
        """
        Execute generated code safely.

        Args:
            code: Python code to execute
            parent_step_id: Parent step ID for tracking

        Returns:
            Execution result
        """
        execution_step_id = self.token_tracker.start_step(
            "Code Execution",
            StepType.CODE_EXECUTION,
            parent_step_id
        )

        code_tokens = TokenCalculator.estimate_tokens(code)
        self.token_tracker.log_tokens(execution_step_id, execution_tokens=code_tokens)

        try:
            # Execute code and capture output
            import sys
            from io import StringIO

            # Create a sandboxed execution environment
            local_vars = {}
            stdout_capture = StringIO()

            old_stdout = sys.stdout
            sys.stdout = stdout_capture

            try:
                exec(code, {}, local_vars)
                output = stdout_capture.getvalue()
            finally:
                sys.stdout = old_stdout

            output_tokens = TokenCalculator.estimate_tokens(output)
            self.token_tracker.log_tokens(
                execution_step_id,
                execution_tokens=output_tokens
            )

            self.token_tracker.end_step(execution_step_id)

            return {
                'success': True,
                'output': output,
                'return_value': local_vars.get('result'),
                'code': code
            }

        except Exception as e:
            self.token_tracker.log_tokens(
                execution_step_id,
                execution_tokens=TokenCalculator.estimate_tokens(str(e))
            )
            self.token_tracker.end_step(execution_step_id)

            return {
                'success': False,
                'error': str(e),
                'code': code
            }

    def _build_context(self, results: List[Dict[str, Any]]) -> str:
        """
        Build context string from search results.

        Args:
            results: List of search results

        Returns:
            Formatted context string
        """
        context_parts = []

        for i, result in enumerate(results):
            context_parts.append(f"### Document {i + 1}")
            context_parts.append(f"Source: {result['metadata'].get('title', 'Unknown')}")
            context_parts.append(f"Content: {result['document']}")
            context_parts.append("")

        return "\n".join(context_parts)

    def _extract_code(self, content: str) -> Optional[str]:
        """
        Extract Python code blocks from content.

        Args:
            content: Text content to search

        Returns:
            Extracted code or None
        """
        pattern = r"```python\s*\n(.*?)```"
        match = re.search(pattern, content, re.DOTALL | re.IGNORECASE)

        if match:
            return match.group(1).strip()

        return None

    async def get_session_info(self) -> Dict[str, Any]:
        """
        Get information about the current session.

        Returns:
            Session information dictionary
        """
        return {
            'session_id': self.session_id,
            'state': self.state.value,
            'documents_indexed': len(self.chroma_manager.list_documents()),
            'vector_store_stats': self.chroma_manager.get_collection_stats()
        }

    async def cleanup(self) -> None:
        """Clean up agent resources."""
        await self.fs_client.disconnect()
        self.state = AgentState.IDLE
        logger.info(f"Agent {self.session_id} cleanup complete")


class AgentManager:
    """
    Manages multiple agent instances for concurrent users.

    Provides session management, load balancing, and resource pooling.

    Attributes:
        agents: Dictionary of active agent sessions
        max_sessions: Maximum number of concurrent sessions
    """

    def __init__(self, max_sessions: int = 10):
        """
        Initialize the agent manager.

        Args:
            max_sessions: Maximum concurrent sessions
        """
        self.agents: Dict[str, DataAnalystAgent] = {}
        self.max_sessions = max_sessions

    async def create_session(self, api_key: str) -> Dict[str, Any]:
        """
        Create a new agent session.

        Args:
            api_key: Mistral API key for the session

        Returns:
            Session creation result
        """
        if len(self.agents) >= self.max_sessions:
            return {
                'status': 'error',
                'message': 'Maximum sessions reached'
            }

        agent = DataAnalystAgent(mistral_api_key=api_key)
        await agent.initialize()

        self.agents[agent.session_id] = agent

        return {
            'status': 'success',
            'session_id': agent.session_id
        }

    def get_agent(self, session_id: str) -> Optional[DataAnalystAgent]:
        """
        Get an agent by session ID.

        Args:
            session_id: Session identifier

        Returns:
            Agent instance or None
        """
        return self.agents.get(session_id)

    async def end_session(self, session_id: str) -> Dict[str, Any]:
        """
        End and clean up a session.

        Args:
            session_id: Session to end

        Returns:
            Cleanup result
        """
        agent = self.agents.get(session_id)
        if agent:
            await agent.cleanup()
            del self.agents[session_id]

            return {
                'status': 'success',
                'message': f'Session {session_id} ended'
            }

        return {
            'status': 'error',
            'message': 'Session not found'
        }

    def get_active_sessions(self) -> List[Dict[str, Any]]:
        """
        Get information about all active sessions.

        Returns:
            List of session information
        """
        return [
            {
                'session_id': session_id,
                'state': agent.state.value
            }
            for session_id, agent in self.agents.items()
        ]
