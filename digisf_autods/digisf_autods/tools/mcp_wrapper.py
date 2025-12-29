"""
Model Context Protocol (MCP) Wrapper for DIGISF-AutoDS.

This module provides integration with the Model Context Protocol,
allowing the agent to communicate with external tools and services
like VS Code, GitHub, file systems, and custom MCP servers.
"""

import json
import logging
import subprocess
from typing import Any, Dict, List, Optional, Callable
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class MCPConfig:
    """Configuration for MCP server connection."""
    server_name: str
    command: List[str]
    env: Dict[str, str] = field(default_factory=dict)
    timeout: int = 30
    auto_connect: bool = False


@dataclass
class MCPTool:
    """Represents an MCP tool that can be called by the agent."""
    name: str
    description: str
    input_schema: Dict[str, Any]
    callback: Callable
    server_name: str = "default"

    def to_dict(self) -> Dict:
        """Convert to dictionary representation."""
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.input_schema,
            "server": self.server_name
        }


class MCPWrapper:
    """
    Wrapper for Model Context Protocol integration.

    The MCPWrapper manages connections to MCP servers and provides
    a unified interface for calling external tools.
    """

    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize the MCP wrapper.

        Args:
            config: Configuration for MCP servers
        """
        self.config = config or {}
        self.servers: Dict[str, Dict] = {}
        self.registered_tools: Dict[str, MCPTool] = {}
        self.connected = False

        logger.info("MCPWrapper initialized")

    def add_server(self, name: str, command: List[str], env: Optional[Dict] = None) -> bool:
        """
        Add an MCP server configuration.

        Args:
            name: Unique name for the server
            command: Command to start the MCP server
            env: Environment variables for the server

        Returns:
            True if server was added successfully
        """
        if name in self.servers:
            logger.warning(f"Server {name} already exists, updating configuration")

        self.servers[name] = {
            "command": command,
            "env": env or {},
            "status": "pending",
            "process": None
        }

        logger.info(f"Added MCP server: {name}")
        return True

    def connect_server(self, name: str) -> bool:
        """
        Connect to an MCP server.

        Args:
            name: The name of the server to connect to

        Returns:
            True if connection was successful
        """
        if name not in self.servers:
            logger.error(f"Server {name} not found")
            return False

        server_config = self.servers[name]

        try:
            # Start the MCP server process
            process = subprocess.Popen(
                server_config["command"],
                env={**server_config["env"]},
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )

            server_config["process"] = process
            server_config["status"] = "connected"
            self.connected = True

            logger.info(f"Connected to MCP server: {name}")
            return True

        except Exception as e:
            logger.error(f"Failed to connect to server {name}: {e}")
            server_config["status"] = "error"
            return False

    def register_tool(self, tool: MCPTool) -> bool:
        """
        Register an MCP tool with the wrapper.

        Args:
            tool: The tool to register

        Returns:
            True if registration was successful
        """
        if tool.name in self.registered_tools:
            logger.warning(f"Tool {tool.name} already registered, overwriting")

        self.registered_tools[tool.name] = tool
        logger.info(f"Registered tool: {tool.name} from server {tool.server_name}")
        return True

    def unregister_tool(self, name: str) -> bool:
        """
        Unregister an MCP tool.

        Args:
            name: The name of the tool to unregister

        Returns:
            True if unregistration was successful
        """
        if name in self.registered_tools:
            del self.registered_tools[name]
            logger.info(f"Unregistered tool: {name}")
            return True
        return False

    def call_tool(self, name: str, arguments: Dict[str, Any]) -> Dict:
        """
        Call an MCP tool with the given arguments.

        Args:
            name: The name of the tool to call
            arguments: Arguments to pass to the tool

        Returns:
            The result from the tool
        """
        if name not in self.registered_tools:
            logger.error(f"Tool {name} not found")
            return {
                "status": "error",
                "message": f"Tool {name} not found",
                "result": None
            }

        tool = self.registered_tools[name]

        try:
            # Call the tool's callback function
            result = tool.callback(**arguments)

            logger.info(f"Called tool {name}: success")
            return {
                "status": "success",
                "message": f"Tool {name} executed successfully",
                "result": result
            }

        except Exception as e:
            logger.error(f"Tool {name} failed: {e}")
            return {
                "status": "error",
                "message": str(e),
                "result": None
            }

    def list_tools(self) -> List[Dict]:
        """List all registered tools."""
        return [tool.to_dict() for tool in self.registered_tools.values()]

    def list_servers(self) -> List[Dict]:
        """List all configured servers."""
        return [
            {"name": name, **config}
            for name, config in self.servers.items()
        ]

    def disconnect(self) -> None:
        """Disconnect from all MCP servers."""
        for name, server_config in self.servers.items():
            if server_config.get("process"):
                server_config["process"].terminate()
                server_config["process"] = None
                server_config["status"] = "disconnected"

        self.connected = False
        logger.info("Disconnected from all MCP servers")

    def get_status(self) -> Dict:
        """Get the current status of the MCP wrapper."""
        return {
            "connected": self.connected,
            "servers_count": len(self.servers),
            "tools_count": len(self.registered_tools),
            "servers": self.list_servers(),
            "tools": self.list_tools()
        }


def create_mcp_tool(
    name: str,
    description: str,
    input_schema: Dict[str, Any],
    callback: Callable,
    server_name: str = "default"
) -> MCPTool:
    """
    Factory function to create an MCP tool.

    Args:
        name: Unique name for the tool
        description: Description of what the tool does
        input_schema: JSON schema for the tool's input
        callback: Function to call when the tool is invoked
        server_name: Name of the MCP server providing this tool

    Returns:
        MCPTool instance
    """
    return MCPTool(
        name=name,
        description=description,
        input_schema=input_schema,
        callback=callback,
        server_name=server_name
    )


# Pre-built MCP tools for common data science operations
def create_file_tools(base_path: str) -> List[MCPTool]:
    """
    Create a set of file-related MCP tools.

    Args:
        base_path: Base path for file operations

    Returns:
        List of MCPTool instances
    """
    tools = []

    # Read file tool
    def read_file(path: str) -> Dict:
        try:
            with open(path, 'r') as f:
                content = f.read()
            return {"status": "success", "content": content}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    tools.append(create_mcp_tool(
        name="read_file",
        description="Read the contents of a file",
        input_schema={
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to the file"}
            },
            "required": ["path"]
        },
        callback=read_file
    ))

    # Write file tool
    def write_file(path: str, content: str) -> Dict:
        try:
            with open(path, 'w') as f:
                f.write(content)
            return {"status": "success", "message": f"File written to {path}"}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    tools.append(create_mcp_tool(
        name="write_file",
        description="Write content to a file",
        input_schema={
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to write to"},
                "content": {"type": "string", "description": "Content to write"}
            },
            "required": ["path", "content"]
        },
        callback=write_file
    ))

    # List directory tool
    def list_directory(path: str) -> Dict:
        try:
            entries = os.listdir(path)
            return {"status": "success", "entries": entries}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    tools.append(create_mcp_tool(
        name="list_directory",
        description="List contents of a directory",
        input_schema={
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to list"}
            },
            "required": ["path"]
        },
        callback=list_directory
    ))

    return tools


# Import os for file tools
import os
