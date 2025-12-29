"""
MCP (Model Context Protocol) Integration for DIGISF-AutoDS.

This module provides integration with MCP servers, allowing the agent
to communicate with external tools like VS Code, GitHub, filesystem,
and custom MCP servers.

Based on smolagents MCP integration patterns from:
https://github.com/huggingface/smolagents
"""

import json
import logging
import subprocess
import os
from typing import Any, Dict, List, Optional, Callable
from dataclasses import dataclass, field
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class MCPServerConfig:
    """Configuration for an MCP server connection."""
    name: str
    command: str
    args: List[str] = field(default_factory=list)
    env: Dict[str, str] = field(default_factory=dict)
    timeout: int = 30  # Connection timeout in seconds


@dataclass
class MCPToolDefinition:
    """Definition of an MCP tool from a server."""
    name: str
    description: str
    input_schema: Dict[str, Any]
    server_name: str


class MCPClient:
    """
    Client for communicating with an MCP server.

    This handles the communication protocol with MCP servers,
    sending tool calls and receiving responses.
    """

    def __init__(self, config: MCPServerConfig):
        """
        Initialize the MCP client.

        Args:
            config: Server configuration
        """
        self.config = config
        self.process: Optional[subprocess.Popen] = None
        self.tools: List[MCPToolDefinition] = []
        self._connected = False

    def connect(self) -> bool:
        """
        Connect to the MCP server.

        Returns:
            True if connection successful
        """
        try:
            # Prepare environment
            env = os.environ.copy()
            env.update(self.config.env)

            # Start the MCP server process
            self.process = subprocess.Popen(
                [self.config.command] + self.config.args,
                env=env,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )

            # Send initialization request
            init_request = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {}
                }
            }

            # Read response
            response = self._send_request(init_request)

            if response and "result" in response:
                self._connected = True
                logger.info(f"Connected to MCP server: {self.config.name}")

                # Request tools list
                self._fetch_tools()
                return True

            logger.error(f"Failed to initialize MCP server: {self.config.name}")
            return False

        except Exception as e:
            logger.error(f"MCP connection error for {self.config.name}: {e}")
            return False

    def _send_request(self, request: Dict) -> Optional[Dict]:
        """Send a JSON-RPC request and get response."""
        if not self.process:
            return None

        try:
            # Send request
            self.process.stdin.write(json.dumps(request) + "\n")
            self.process.stdin.flush()

            # Read response
            line = self.process.stdout.readline()
            if line:
                return json.loads(line.strip())

        except Exception as e:
            logger.error(f"MCP request error: {e}")

        return None

    def _fetch_tools(self) -> None:
        """Fetch available tools from the server."""
        request = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/list",
            "params": {}
        }

        response = self._send_request(request)

        if response and "result" in response:
            tools = response["result"].get("tools", [])
            for tool in tools:
                self.tools.append(MCPToolDefinition(
                    name=tool.get("name", ""),
                    description=tool.get("description", ""),
                    input_schema=tool.get("inputSchema", {}),
                    server_name=self.config.name
                ))

        logger.info(f"Fetched {len(self.tools)} tools from {self.config.name}")

    def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict:
        """
        Call a tool on the MCP server.

        Args:
            tool_name: Name of the tool to call
            arguments: Tool arguments

        Returns:
            Tool response
        """
        request = {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments
            }
        }

        response = self._send_request(request)

        if response and "result" in response:
            return {
                "status": "success",
                "content": response["result"]
            }

        return {
            "status": "error",
            "message": "Failed to call tool",
            "tool": tool_name
        }

    def disconnect(self) -> None:
        """Disconnect from the MCP server."""
        if self.process:
            self.process.terminate()
            self.process = None
            self._connected = False
            logger.info(f"Disconnected from MCP server: {self.config.name}")

    def is_connected(self) -> bool:
        """Check if connected to the server."""
        return self._connected

    def list_tools(self) -> List[MCPToolDefinition]:
        """List available tools."""
        return self.tools


class MCPServerManager:
    """
    Manager for multiple MCP servers.

    Handles connections, tool discovery, and routing for
    multiple MCP servers.
    """

    def __init__(self):
        """Initialize the server manager."""
        self.servers: Dict[str, MCPClient] = {}
        self.tool_registry: Dict[str, MCPToolDefinition] = {}

    def add_server(self, config: MCPServerConfig) -> bool:
        """
        Add and connect to an MCP server.

        Args:
            config: Server configuration

        Returns:
            True if connection successful
        """
        client = MCPClient(config)

        if client.connect():
            self.servers[config.name] = client

            # Register tools
            for tool in client.list_tools():
                self.tool_registry[tool.name] = tool

            logger.info(f"Added MCP server: {config.name} with {len(client.tools)} tools")
            return True

        return False

    def remove_server(self, name: str) -> bool:
        """
        Remove an MCP server.

        Args:
            name: Server name

        Returns:
            True if server was removed
        """
        if name in self.servers:
            self.servers[name].disconnect()
            del self.servers[name]

            # Remove tools from registry
            self.tool_registry = {
                (k, v) for k, v in self.tool_registry.items()
                if v.server_name != name
            }

            return True
        return False

    def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict:
        """
        Call a tool, routing to the appropriate server.

        Args:
            tool_name: Name of the tool
            arguments: Tool arguments

        Returns:
            Tool response
        """
        if tool_name not in self.tool_registry:
            return {
                "status": "error",
                "message": f"Tool not found: {tool_name}"
            }

        tool_def = self.tool_registry[tool_name]
        server = self.servers.get(tool_def.server_name)

        if not server:
            return {
                "status": "error",
                "message": f"Server not available: {tool_def.server_name}"
            }

        return server.call_tool(tool_name, arguments)

    def list_all_tools(self) -> List[MCPToolDefinition]:
        """List all tools from all servers."""
        return list(self.tool_registry.values())

    def get_status(self) -> Dict:
        """Get status of all servers."""
        return {
            "servers": {
                name: {
                    "connected": client.is_connected(),
                    "tools_count": len(client.tools)
                }
                for name, client in self.servers.items()
            },
            "total_tools": len(self.tool_registry)
        }


def create_mcp_tool_from_definition(
    tool_def: MCPToolDefinition,
    mcp_manager: MCPServerManager
) -> Callable:
    """
    Create a smolagents-compatible tool from an MCP tool definition.

    Args:
        tool_def: MCP tool definition
        mcp_manager: Server manager for tool calls

    Returns:
        Callable tool function for smolagents
    """
    def tool_function(**kwargs) -> str:
        """Tool function that calls the MCP server."""
        result = mcp_manager.call_tool(tool_def.name, kwargs)

        if result["status"] == "success":
            return json.dumps(result.get("content", {}), indent=2)
        else:
            return f"Error: {result.get('message', 'Unknown error')}"

    # Set tool metadata
    tool_function.__name__ = tool_def.name
    tool_function.__doc__ = tool_def.description

    return tool_function


# Pre-configured MCP servers
DEFAULT_MCP_SERVERS = {
    "filesystem": MCPServerConfig(
        name="filesystem",
        command="uvx",
        args=["--from", "mcp-server-filesystem", "mcp-server-filesystem", "./data"]
    ),
    "github": MCPServerConfig(
        name="github",
        command="uvx",
        args=["--from", "mcp-server-github", "mcp-server-github"],
        env={
            "GITHUB_TOKEN": os.getenv("GITHUB_TOKEN", "")
        }
    ),
    "word-document": MCPServerConfig(
        name="word-document-server",
        command="uvx",
        args=["--from", "office-word-mcp-server", "word_mcp_server"]
    )
}
