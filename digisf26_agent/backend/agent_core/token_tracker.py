"""
Token Tracking System using Data Structures (N-ary Tree)

This module implements a comprehensive token tracking system using tree-based
data structures to monitor and calculate token usage throughout the agent's
reasoning process. Each interaction creates a tree of nodes representing
different steps in the reasoning pipeline.

Author: DIGISF'26 Proof of Concept
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum
import json
import time
from datetime import datetime


class TokenType(Enum):
    """Classification of token types for detailed tracking."""
    PROMPT = "prompt"
    COMPLETION = "completion"
    EMBEDDING = "embedding"
    RETRIEVAL = "retrieval"
    TOOL_EXECUTION = "tool_execution"
    SYSTEM = "system"


class StepType(Enum):
    """Classification of reasoning steps."""
    RAG_RETRIEVAL = "rag_retrieval"
    REASONING = "reasoning"
    CODE_GENERATION = "code_generation"
    CODE_EXECUTION = "code_execution"
    TOOL_CALL = "tool_call"
    FINAL_SYNTHESIS = "final_synthesis"
    ERROR_RECOVERY = "error_recovery"


@dataclass
class TokenNode:
    """
    Represents a single step in the reasoning process as a tree node.

    Each node contains detailed token usage information and can have
    multiple child nodes representing sub-steps. This N-ary tree structure
    allows for granular tracking of token consumption throughout complex
    agent workflows.

    Attributes:
        step_id: Unique identifier for this step
        step_name: Human-readable name for the step
        step_type: Classification of the step type
        parent_id: ID of the parent node (None for root)
        input_tokens: Number of tokens in the input prompt
        output_tokens: Number of tokens in the output response
        embedding_tokens: Tokens used for embedding operations
        retrieval_tokens: Tokens used for retrieval operations
        execution_tokens: Tokens used for tool/code execution
        start_time: Timestamp when this step started
        end_time: Timestamp when this step ended
        metadata: Additional step-specific information
        children: List of child nodes (sub-steps)
    """
    step_id: str
    step_name: str
    step_type: StepType
    parent_id: Optional[str]
    input_tokens: int = 0
    output_tokens: int = 0
    embedding_tokens: int = 0
    retrieval_tokens: int = 0
    execution_tokens: int = 0
    start_time: float = field(default_factory=time.time)
    end_time: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    children: List['TokenNode'] = field(default_factory=list)

    @property
    def duration_ms(self) -> float:
        """Calculate the duration of this step in milliseconds."""
        if self.end_time is None:
            return (time.time() - self.start_time) * 1000
        return (self.end_time - self.start_time) * 1000

    @property
    def total_tokens(self) -> int:
        """Calculate total tokens for this node."""
        return (self.input_tokens + self.output_tokens +
                self.embedding_tokens + self.retrieval_tokens +
                self.execution_tokens)

    def add_child(self, node: 'TokenNode') -> None:
        """Add a child node to this node's children list."""
        self.children.append(node)

    def to_dict(self) -> Dict[str, Any]:
        """Convert node to dictionary for serialization."""
        return {
            'step_id': self.step_id,
            'step_name': self.step_name,
            'step_type': self.step_type.value,
            'parent_id': self.parent_id,
            'tokens': {
                'input': self.input_tokens,
                'output': self.output_tokens,
                'embedding': self.embedding_tokens,
                'retrieval': self.retrieval_tokens,
                'execution': self.execution_tokens,
                'total': self.total_tokens
            },
            'duration_ms': self.duration_ms,
            'start_time': self.start_time,
            'end_time': self.end_time,
            'metadata': self.metadata,
            'children': [child.to_dict() for child in self.children]
        }


class TokenTree:
    """
    N-ary Tree data structure for tracking token usage across agent steps.

    This class implements a tree-based tracking system where:
    - The root represents the overall interaction session
    - Each child node represents a discrete step in the reasoning process
    - The tree enables hierarchical tracking of complex multi-step workflows

    The tree supports depth-first traversal for calculating total costs
    and provides methods for analyzing token distribution across different
    step types.

    Attributes:
        root: The root node of the token tracking tree
        node_map: Dictionary mapping step_id to TokenNode for O(1) lookup
        current_cursor: The current node being operated on
    """

    def __init__(self, session_id: str, user_query: str):
        """
        Initialize the token tracking tree for a new session.

        Args:
            session_id: Unique identifier for this interaction session
            user_query: The initial user query that started this session
        """
        self.root = TokenNode(
            step_id=session_id,
            step_name="User Query",
            step_type=StepType.REASONING,
            parent_id=None,
            metadata={'query': user_query, 'timestamp': datetime.now().isoformat()}
        )
        self.node_map: Dict[str, TokenNode] = {session_id: self.root}
        self.current_cursor = self.root
        self.creation_time = time.time()

    def create_child(
        self,
        parent_id: str,
        step_name: str,
        step_type: StepType,
        metadata: Optional[Dict[str, Any]] = None
    ) -> TokenNode:
        """
        Create a new child node under a specified parent.

        This method implements the tree insertion logic, creating a new
        node and linking it to the specified parent. The new node becomes
        the current cursor for subsequent operations.

        Args:
            parent_id: ID of the parent node
            step_name: Human-readable name for this step
            step_type: Classification of the step type
            metadata: Optional additional information about the step

        Returns:
            The newly created TokenNode
        """
        import uuid
        parent = self.node_map.get(parent_id)
        if parent is None:
            raise ValueError(f"Parent node {parent_id} not found")

        new_node = TokenNode(
            step_id=str(uuid.uuid4()),
            step_name=step_name,
            step_type=step_type,
            parent_id=parent_id,
            metadata=metadata or {}
        )

        parent.add_child(new_node)
        self.node_map[new_node.step_id] = new_node
        self.current_cursor = new_node

        return new_node

    def update_node_tokens(
        self,
        step_id: str,
        input_tokens: int = 0,
        output_tokens: int = 0,
        embedding_tokens: int = 0,
        retrieval_tokens: int = 0,
        execution_tokens: int = 0
    ) -> None:
        """
        Update token counts for a specific node.

        Args:
            step_id: ID of the node to update
            input_tokens: Tokens to add to input count
            output_tokens: Tokens to add to output count
            embedding_tokens: Tokens to add to embedding count
            retrieval_tokens: Tokens to add to retrieval count
            execution_tokens: Tokens to add to execution count
        """
        node = self.node_map.get(step_id)
        if node is None:
            raise ValueError(f"Node {step_id} not found")

        node.input_tokens += input_tokens
        node.output_tokens += output_tokens
        node.embedding_tokens += embedding_tokens
        node.retrieval_tokens += retrieval_tokens
        node.execution_tokens += execution_tokens

    def end_node(self, step_id: str) -> None:
        """Mark a node as completed by setting its end time."""
        node = self.node_map.get(step_id)
        if node is None:
            raise ValueError(f"Node {step_id} not found")
        node.end_time = time.time()

    def navigate_to(self, step_id: str) -> bool:
        """
        Move the current cursor to a different node.

        Args:
            step_id: ID of the node to navigate to

        Returns:
            True if navigation was successful, False otherwise
        """
        if step_id in self.node_map:
            self.current_cursor = self.node_map[step_id]
            return True
        return False

    def calculate_total_tokens(self, node: Optional[TokenNode] = None) -> int:
        """
        Calculate total tokens using depth-first traversal.

        This method implements a recursive DFS algorithm to sum all tokens
        across the tree. The tree structure enables efficient aggregation
        of token counts at different levels of granularity.

        Args:
            node: Starting node (defaults to root)

        Returns:
            Total token count across all nodes in the subtree
        """
        if node is None:
            node = self.root

        total = node.total_tokens
        for child in node.children:
            total += self.calculate_total_tokens(child)

        return total

    def calculate_cost_by_type(self) -> Dict[str, int]:
        """
        Aggregate token counts by step type.

        Returns:
            Dictionary mapping step type to total token count
        """
        cost_by_type: Dict[str, int] = {}

        def traverse(node: TokenNode) -> None:
            step_type = node.step_type.value
            if step_type not in cost_by_type:
                cost_by_type[step_type] = 0
            cost_by_type[step_type] += node.total_tokens
            for child in node.children:
                traverse(child)

        traverse(self.root)
        return cost_by_type

    def get_step_summary(self) -> List[Dict[str, Any]]:
        """
        Get a summary of all steps in the tree.

        Returns:
            List of step summaries ordered by execution time
        """
        steps = []

        def traverse(node: TokenNode, depth: int = 0) -> None:
            steps.append({
                'step_id': node.step_id,
                'step_name': node.step_name,
                'step_type': node.step_type.value,
                'depth': depth,
                'tokens': node.total_tokens,
                'duration_ms': node.duration_ms
            })
            for child in node.children:
                traverse(child, depth + 1)

        traverse(self.root)
        return steps

    def to_dict(self) -> Dict[str, Any]:
        """Export the entire tree as a dictionary."""
        return {
            'session_id': self.root.step_id,
            'creation_time': self.creation_time,
            'total_tokens': self.calculate_total_tokens(),
            'cost_by_type': self.calculate_cost_by_type(),
            'step_summary': self.get_step_summary(),
            'tree': self.root.to_dict()
        }

    def __repr__(self) -> str:
        return (f"TokenTree(session={self.root.step_id[:8]}, "
                f"total_tokens={self.calculate_total_tokens()})")


class TokenCalculator:
    """
    Utility class for token calculations and cost estimation.

    This class provides static methods for estimating token counts
    based on different text characteristics and calculating costs
    based on Mistral API pricing.
    """

    # Approximate tokens per character for different text types
    # These ratios are based on typical English text encoding
    TOKEN_RATIOS = {
        'code': 0.25,      # ~4 characters per token for code
        'english': 0.25,   # ~4 characters per token for English text
        'technical': 0.30, # ~3.3 characters per token for technical text
        'data': 0.35       # ~2.9 characters per token for data/JSON
    }

    # Mistral API pricing (per 1M tokens) - Example rates
    # Actual rates may vary, update as needed
    MISTRAL_PRICING = {
        'mistral-small': {'input': 1.0, 'output': 3.0},
        'mistral-medium': {'input': 2.0, 'output': 6.0},
        'mistral-large': {'input': 3.0, 'output': 9.0},
        'mistral-embed': {'input': 0.1, 'output': 0.0}
    }

    @staticmethod
    def estimate_tokens(text: str, text_type: str = 'english') -> int:
        """
        Estimate token count for a given text.

        Uses character-based estimation with type-specific ratios.
        For more accurate results, actual tokenization would be needed.

        Args:
            text: The text to estimate
            text_type: Type of text (code, english, technical, data)

        Returns:
            Estimated token count
        """
        ratio = TokenCalculator.TOKEN_RATIOS.get(text_type, 0.25)
        return int(len(text) * ratio)

    @staticmethod
    def count_tokens_in_messages(messages: List[Dict[str, str]]) -> int:
        """
        Count tokens in a list of chat messages.

        Args:
            messages: List of message dictionaries with 'role' and 'content'

        Returns:
            Total estimated token count
        """
        total = 0
        for msg in messages:
            content_type = 'code' if '```' in msg['content'] else 'english'
            total += TokenCalculator.estimate_tokens(msg['content'], content_type)
            # Add overhead for role tokens
            total += TokenCalculator.estimate_tokens(msg['role'], 'english')
        return total

    @staticmethod
    def calculate_cost(
        input_tokens: int,
        output_tokens: int,
        model: str = 'mistral-large'
    ) -> float:
        """
        Calculate cost for API usage based on token counts.

        Args:
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            model: Model identifier for pricing lookup

        Returns:
            Cost in USD
        """
        pricing = TokenCalculator.MISTRAL_PRICING.get(model, TokenCalculator.MISTRAL_PRICING['mistral-large'])
        input_cost = (input_tokens / 1_000_000) * pricing['input']
        output_cost = (output_tokens / 1_000_000) * pricing['output']
        return round(input_cost + output_cost, 6)

    @staticmethod
    def format_token_count(tokens: int) -> str:
        """
        Format token count with appropriate units.

        Args:
            tokens: Number of tokens

        Returns:
            Formatted string (e.g., "1.2K", "500", "1.5M")
        """
        if tokens >= 1_000_000:
            return f"{tokens / 1_000_000:.1f}M"
        elif tokens >= 1_000:
            return f"{tokens / 1_000:.1f}K"
        else:
            return str(tokens)


class TokenTracker:
    """
    High-level interface for token tracking throughout agent execution.

    This class provides a simple API for the agent to log tokens at
    different stages of execution while managing the underlying tree
    structure automatically.
    """

    def __init__(self, session_id: str, user_query: str):
        """
        Initialize the token tracker for a new session.

        Args:
            session_id: Unique session identifier
            user_query: The user's initial query
        """
        self.tree = TokenTree(session_id, user_query)
        self.active_nodes: Dict[str, TokenNode] = {}

    def start_step(
        self,
        step_name: str,
        step_type: StepType,
        parent_step_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Start a new tracking step.

        Args:
            step_name: Human-readable name for the step
            step_type: Classification of the step type
            parent_step_id: ID of parent step (uses current if None)
            metadata: Additional step information

        Returns:
            Step ID for the new step
        """
        parent_id = parent_step_id or self.tree.current_cursor.step_id
        node = self.tree.create_child(parent_id, step_name, step_type, metadata)
        self.active_nodes[node.step_id] = node
        return node.step_id

    def log_tokens(
        self,
        step_id: str,
        input_tokens: int = 0,
        output_tokens: int = 0,
        embedding_tokens: int = 0,
        retrieval_tokens: int = 0,
        execution_tokens: int = 0
    ) -> None:
        """
        Log token usage for a step.

        Args:
            step_id: ID of the step to update
            input_tokens: Input tokens consumed
            output_tokens: Output tokens generated
            embedding_tokens: Embedding tokens used
            retrieval_tokens: Retrieval tokens used
            execution_tokens: Execution tokens used
        """
        self.tree.update_node_tokens(
            step_id, input_tokens, output_tokens,
            embedding_tokens, retrieval_tokens, execution_tokens
        )

    def end_step(self, step_id: str) -> None:
        """Mark a step as completed."""
        self.tree.end_node(step_id)
        if step_id in self.active_nodes:
            del self.active_nodes[step_id]

    def log_rag_retrieval(
        self,
        step_id: str,
        query_tokens: int,
        retrieved_chunks: int,
        chunk_tokens: int
    ) -> None:
        """
        Log tokens for a RAG retrieval step.

        Args:
            step_id: The step ID
            query_tokens: Tokens in the query
            retrieved_chunks: Number of chunks retrieved
            chunk_tokens: Total tokens in retrieved chunks
        """
        self.tree.update_node_tokens(
            step_id,
            input_tokens=query_tokens,
            retrieval_tokens=chunk_tokens
        )

    def log_api_call(
        self,
        step_id: str,
        model: str,
        input_tokens: int,
        output_tokens: int
    ) -> None:
        """
        Log tokens for an API call.

        Args:
            step_id: The step ID
            model: Model name used
            input_tokens: Input tokens sent
            output_tokens: Output tokens received
        """
        self.tree.update_node_tokens(step_id, input_tokens, output_tokens)

    def log_code_execution(
        self,
        step_id: str,
        code_tokens: int,
        result_tokens: int
    ) -> None:
        """
        Log tokens for code execution.

        Args:
            step_id: The step ID
            code_tokens: Tokens in the generated code
            result_tokens: Tokens in the execution result
        """
        self.tree.update_node_tokens(step_id, execution_tokens=code_tokens + result_tokens)

    def get_summary(self) -> Dict[str, Any]:
        """
        Get a summary of token usage for the current session.

        Returns:
            Dictionary containing session summary
        """
        total_tokens = self.tree.calculate_total_tokens()
        cost_by_type = self.tree.calculate_cost_by_type()

        # Calculate estimated cost
        input_tokens = sum(
            node.input_tokens for node in self.tree.node_map.values()
        )
        output_tokens = sum(
            node.output_tokens for node in self.tree.node_map.values()
        )

        return {
            'session_id': self.tree.root.step_id,
            'total_tokens': total_tokens,
            'input_tokens': input_tokens,
            'output_tokens': output_tokens,
            'estimated_cost_usd': TokenCalculator.calculate_cost(input_tokens, output_tokens),
            'cost_by_type': cost_by_type,
            'steps': self.tree.get_step_summary(),
            'tree': self.tree.to_dict()
        }

    def get_token_tree(self) -> Dict[str, Any]:
        """Get the complete token tree structure."""
        return self.tree.to_dict()
