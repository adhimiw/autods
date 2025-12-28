"""
MCP (Model Context Protocol) Client Integration

This module provides integration with MCP servers, specifically the Filesystem MCP
server for file operations. The MCP protocol enables the agent to use external
tools and services in a standardized way.

Author: DIGISF'26 Proof of Concept
"""

import json
import asyncio
import subprocess
import sys
import os
from pathlib import Path
from typing import Optional, Dict, List, Any
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class MCPMessageType(Enum):
    """Types of MCP protocol messages."""
    REQUEST = "request"
    RESPONSE = "response"
    NOTIFICATION = "notification"
    ERROR = "error"


class MCPError(Exception):
    """Base exception for MCP-related errors."""
    pass


class MCPConnectionError(MCPError):
    """Raised when connection to MCP server fails."""
    pass


class MCPToolError(MCPError):
    """Raised when a tool execution fails."""
    pass


@dataclass
class MCPMessage:
    """Represents an MCP protocol message."""
    type: MCPMessageType
    method: str
    params: Dict[str, Any]
    message_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert message to dictionary for serialization."""
        return {
            'type': self.type.value,
            'method': self.method,
            'params': self.params,
            'message_id': self.message_id
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'MCPMessage':
        """Create message from dictionary."""
        return cls(
            type=MCPMessageType(data['type']),
            method=data['method'],
            params=data.get('params', {}),
            message_id=data.get('message_id')
        )


@dataclass
class MCPToolResult:
    """Result from executing an MCP tool."""
    success: bool
    data: Optional[Any] = None
    error: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class MCPClient:
    """
    Client for communicating with MCP servers.

    This client implements the MCP protocol to communicate with external
    servers that provide tools for the agent. Currently implements
    stdio-based communication for local MCP servers.

    Attributes:
        server_process: The MCP server process
        connected: Connection status
        message_counter: Counter for generating message IDs
    """

    def __init__(self, server_command: List[str], env: Optional[Dict[str, str]] = None):
        """
        Initialize the MCP client.

        Args:
            server_command: Command to start the MCP server
            env: Optional environment variables for the server
        """
        self.server_command = server_command
        self.env = env or {}
        self.server_process: Optional[subprocess.Popen] = None
        self.connected = False
        self.message_counter = 0
        self._message_queue: asyncio.Queue = asyncio.Queue()

    async def connect(self) -> None:
        """
        Establish connection to the MCP server.

        Starts the server process and initializes the connection.
        Performs a handshake to verify the server is ready.
        """
        try:
            # Set up environment
            env = os.environ.copy()
            env.update(self.env)

            # Start the server process
            self.server_process = subprocess.Popen(
                self.server_command,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=env,
                text=True,
                bufsize=1
            )

            # Wait for the server to be ready
            await asyncio.sleep(0.5)

            # Check if process is still running
            if self.server_process.poll() is not None:
                stderr = self.server_process.stderr.read()
                raise MCPConnectionError(f"Server failed to start: {stderr}")

            self.connected = True
            logger.info("Connected to MCP server")

            # Start listening for messages
            asyncio.create_task(self._listen())

        except Exception as e:
            logger.error(f"Failed to connect to MCP server: {e}")
            raise MCPConnectionError(f"Connection failed: {e}")

    async def disconnect(self) -> None:
        """Close the connection to the MCP server."""
        if self.server_process:
            self.server_process.terminate()
            await self.server_process.wait()
            self.server_process = None
        self.connected = False
        logger.info("Disconnected from MCP server")

    async def _listen(self) -> None:
        """Listen for messages from the MCP server."""
        while self.server_process and self.connected:
            try:
                line = await asyncio.get_event_loop().run_in_executor(
                    None, self.server_process.stdout.readline
                )
                if not line:
                    break

                data = json.loads(line.strip())
                message = MCPMessage.from_dict(data)

                await self._message_queue.put(message)

            except json.JSONDecodeError as e:
                logger.warning(f"Invalid JSON from server: {e}")
            except Exception as e:
                logger.error(f"Error listening to server: {e}")

    async def send_request(
        self,
        method: str,
        params: Dict[str, Any],
        timeout: float = 30.0
    ) -> MCPToolResult:
        """
        Send a request to the MCP server and wait for response.

        Args:
            method: The MCP method to call
            params: Parameters for the method
            timeout: Maximum time to wait for response

        Returns:
            MCPToolResult with the response data
        """
        if not self.connected:
            raise MCPConnectionError("Not connected to MCP server")

        self.message_counter += 1
        message_id = str(self.message_counter)

        message = MCPMessage(
            type=MCPMessageType.REQUEST,
            method=method,
            params=params,
            message_id=message_id
        )

        # Send the request
        self.server_process.stdin.write(json.dumps(message.to_dict()) + "\n")
        self.server_process.stdin.flush()

        # Wait for response
        try:
            response = await asyncio.wait_for(
                self._message_queue.get(),
                timeout=timeout
            )

            if response.type == MCPMessageType.ERROR:
                raise MCPToolError(response.params.get('error', 'Unknown error'))

            return MCPToolResult(
                success=True,
                data=response.params.get('result'),
                metadata={'message_id': message_id, 'method': method}
            )

        except asyncio.TimeoutError:
            raise MCPToolError(f"Request timed out after {timeout}s")

    async def list_tools(self) -> List[Dict[str, Any]]:
        """
        List available tools from the MCP server.

        Returns:
            List of tool definitions
        """
        result = await self.send_request("tools/list", {})
        return result.data or []

    async def call_tool(
        self,
        tool_name: str,
        arguments: Dict[str, Any]
    ) -> MCPToolResult:
        """
        Call a specific tool on the MCP server.

        Args:
            tool_name: Name of the tool to call
            arguments: Arguments to pass to the tool

        Returns:
            MCPToolResult with the tool execution result
        """
        return await self.send_request(
            "tools/call",
            {"name": tool_name, "arguments": arguments}
        )


class FilesystemMCPClient(MCPClient):
    """
    Specialized MCP client for filesystem operations.

    Provides a high-level interface for file operations through the
    filesystem MCP server. All file operations are mediated through
    this client for security and tracking.
    """

    def __init__(self, base_path: Optional[str] = None):
        """
        Initialize the filesystem MCP client.

        Args:
            base_path: Base directory for file operations (sandbox)
        """
        # Get the path to the filesystem MCP server
        server_path = Path(__file__).parent.parent.parent / "mcp_servers" / "filesystem" / "server.py"
        command = [sys.executable, str(server_path)]

        super().__init__(command)

        # Set up the sandbox path
        self.base_path = Path(base_path) if base_path else None

    def _validate_path(self, path: str) -> str:
        """
        Validate and normalize a file path.

        Ensures the path stays within the allowed directory.

        Args:
            path: The path to validate

        Returns:
            Validated path string

        Raises:
            MCPToolError: If path is outside allowed directory
        """
        full_path = Path(path)

        if self.base_path:
            full_path = (self.base_path / path).resolve()

            # Ensure the path is within the base directory
            if not str(full_path).startswith(str(self.base_path.resolve())):
                raise MCPToolError(f"Path outside allowed directory: {path}")

        return str(full_path)

    async def read_file(
        self,
        path: str,
        encoding: str = 'utf-8'
    ) -> MCPToolResult:
        """
        Read a file from the filesystem.

        Args:
            path: Path to the file
            encoding: File encoding to use

        Returns:
            MCPToolResult containing file contents
        """
        validated_path = self._validate_path(path)

        try:
            with open(validated_path, 'r', encoding=encoding) as f:
                content = f.read()

            return MCPToolResult(
                success=True,
                data={'content': content, 'path': validated_path},
                metadata={'size': len(content), 'encoding': encoding}
            )
        except FileNotFoundError:
            return MCPToolResult(
                success=False,
                error=f"File not found: {validated_path}"
            )
        except Exception as e:
            return MCPToolResult(
                success=False,
                error=f"Error reading file: {str(e)}"
            )

    async def write_file(
        self,
        path: str,
        content: str,
        encoding: str = 'utf-8'
    ) -> MCPToolResult:
        """
        Write content to a file.

        Args:
            path: Path to the file
            content: Content to write
            encoding: File encoding to use

        Returns:
            MCPToolResult with write status
        """
        validated_path = self._validate_path(path)

        try:
            # Ensure parent directory exists
            Path(validated_path).parent.mkdir(parents=True, exist_ok=True)

            with open(validated_path, 'w', encoding=encoding) as f:
                f.write(content)

            return MCPToolResult(
                success=True,
                data={'path': validated_path, 'bytes_written': len(content)},
                metadata={'encoding': encoding}
            )
        except Exception as e:
            return MCPToolResult(
                success=False,
                error=f"Error writing file: {str(e)}"
            )

    async def list_directory(self, path: str = ".") -> MCPToolResult:
        """
        List contents of a directory.

        Args:
            path: Path to the directory

        Returns:
            MCPToolResult with directory listing
        """
        validated_path = self._validate_path(path)

        try:
            entries = []
            for entry in Path(validated_path).iterdir():
                entries.append({
                    'name': entry.name,
                    'type': 'directory' if entry.is_dir() else 'file',
                    'path': str(entry),
                    'size': entry.stat().st_size if entry.is_file() else None
                })

            return MCPToolResult(
                success=True,
                data={'entries': entries, 'path': validated_path}
            )
        except Exception as e:
            return MCPToolResult(
                success=False,
                error=f"Error listing directory: {str(e)}"
            )

    async def create_directory(self, path: str) -> MCPToolResult:
        """
        Create a new directory.

        Args:
            path: Path for the new directory

        Returns:
            MCPToolResult with creation status
        """
        validated_path = self._validate_path(path)

        try:
            Path(validated_path).mkdir(parents=True, exist_ok=True)

            return MCPToolResult(
                success=True,
                data={'path': validated_path}
            )
        except Exception as e:
            return MCPToolResult(
                success=False,
                error=f"Error creating directory: {str(e)}"
            )

    async def delete_file(self, path: str) -> MCPToolResult:
        """
        Delete a file.

        Args:
            path: Path to the file to delete

        Returns:
            MCPToolResult with deletion status
        """
        validated_path = self._validate_path(path)

        try:
            Path(validated_path).unlink()

            return MCPToolResult(
                success=True,
                data={'path': validated_path}
            )
        except Exception as e:
            return MCPToolResult(
                success=False,
                error=f"Error deleting file: {str(e)}"
            )

    async def exists(self, path: str) -> bool:
        """
        Check if a file or directory exists.

        Args:
            path: Path to check

        Returns:
            True if path exists, False otherwise
        """
        validated_path = self._validate_path(path)
        return Path(validated_path).exists()

    async def get_file_info(self, path: str) -> MCPToolResult:
        """
        Get information about a file.

        Args:
            path: Path to the file

        Returns:
            MCPToolResult with file information
        """
        validated_path = self._validate_path(path)

        try:
            file_path = Path(validated_path)
            stat = file_path.stat()

            return MCPToolResult(
                success=True,
                data={
                    'path': validated_path,
                    'size': stat.st_size,
                    'created': stat.st_ctime,
                    'modified': stat.st_mtime,
                    'is_directory': file_path.is_dir(),
                    'is_file': file_path.is_file()
                }
            )
        except Exception as e:
            return MCPToolResult(
                success=False,
                error=f"Error getting file info: {str(e)}"
            )


class MCPToolRegistry:
    """
    Registry for MCP tools used by the agent.

    This class manages the available tools, their descriptions,
    and provides a unified interface for tool execution.
    """

    def __init__(self):
        """Initialize the tool registry."""
        self.tools: Dict[str, Dict[str, Any]] = {}
        self.clients: Dict[str, MCPClient] = {}

    def register_tool(
        self,
        name: str,
        description: str,
        parameters: Dict[str, Any],
        handler
    ) -> None:
        """
        Register a tool with the registry.

        Args:
            name: Unique identifier for the tool
            description: Human-readable description
            parameters: Parameter specifications (JSON Schema format)
            handler: Function to execute the tool
        """
        self.tools[name] = {
            'description': description,
            'parameters': parameters,
            'handler': handler
        }

    def register_mcp_client(self, name: str, client: MCPClient) -> None:
        """
        Register an MCP client for tool delegation.

        Args:
            name: Identifier for the client
            client: MCP client instance
        """
        self.clients[name] = client

    async def execute_tool(
        self,
        name: str,
        arguments: Dict[str, Any]
    ) -> MCPToolResult:
        """
        Execute a registered tool.

        Args:
            name: Name of the tool to execute
            arguments: Arguments to pass to the tool

        Returns:
            MCPToolResult with execution results

        Raises:
            ValueError: If tool is not found
        """
        if name not in self.tools:
            raise ValueError(f"Tool not found: {name}")

        tool = self.tools[name]
        handler = tool['handler']

        if asyncio.iscoroutinefunction(handler):
            return await handler(arguments)
        else:
            return handler(arguments)

    def list_tools(self) -> List[Dict[str, Any]]:
        """
        List all registered tools.

        Returns:
            List of tool descriptions
        """
        return [
            {
                'name': name,
                'description': tool['description'],
                'parameters': tool['parameters']
            }
            for name, tool in self.tools.items()
        ]

    def get_tool_schema(self, name: str) -> Dict[str, Any]:
        """
        Get the parameter schema for a tool.

        Args:
            name: Name of the tool

        Returns:
            Parameter schema dictionary
        """
        if name not in self.tools:
            raise ValueError(f"Tool not found: {name}")
        return self.tools[name]['parameters']


# Global tool registry instance
tool_registry = MCPToolRegistry()


def setup_filesystem_tools(base_path: str = "/tmp/digisf_agent") -> FilesystemMCPClient:
    """
    Set up filesystem tools for the agent.

    Creates the base directory and returns a configured filesystem client.

    Args:
        base_path: Base path for file operations

    Returns:
        Configured FilesystemMCPClient instance
    """
    # Create base directory if it doesn't exist
    Path(base_path).mkdir(parents=True, exist_ok=True)

    client = FilesystemMCPClient(base_path=base_path)

    # Register tools with the registry
    tool_registry.register_mcp_client("filesystem", client)

    return client


def setup_data_tools(data_dir: str = "/tmp/digisf_agent/data") -> None:
    """
    Set up data processing tools for the agent.

    Args:
        data_dir: Directory for data files
    """
    # Create data directory
    Path(data_dir).mkdir(parents=True, exist_ok=True)

    # Register data processing tools
    tool_registry.register_tool(
        name="load_csv",
        description="Load a CSV file and return its contents as JSON",
        parameters={
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to CSV file"}
            },
            "required": ["path"]
        },
        handler=_handle_load_csv
    )

    tool_registry.register_tool(
        name="load_json",
        description="Load a JSON file and return its contents",
        parameters={
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to JSON file"}
            },
            "required": ["path"]
        },
        handler=_handle_load_json
    )


async def _handle_load_csv(arguments: Dict[str, Any]) -> MCPToolResult:
    """Handle load_csv tool calls."""
    import pandas as pd
    import json

    path = arguments.get('path')
    if not path:
        return MCPToolResult(success=False, error="Path is required")

    try:
        df = pd.read_csv(path)
        data = df.to_dict(orient='records')
        json_str = json.dumps(data, default=str)

        return MCPToolResult(
            success=True,
            data={
                'rows': len(df),
                'columns': list(df.columns),
                'data': json_str
            },
            metadata={'path': path}
        )
    except Exception as e:
        return MCPToolResult(success=False, error=str(e))


async def _handle_load_json(arguments: Dict[str, Any]) -> MCPToolResult:
    """Handle load_json tool calls."""
    import json

    path = arguments.get('path')
    if not path:
        return MCPToolResult(success=False, error="Path is required")

    try:
        with open(path, 'r') as f:
            data = json.load(f)

        return MCPToolResult(
            success=True,
            data=data,
            metadata={'path': path}
        )
    except Exception as e:
        return MCPToolResult(success=False, error=str(e))
