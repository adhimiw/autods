"""
Complete System Core Module
Autonomous MCP Data Science System
"""

# Core components
from .autonomous_mcp_agent import (
    AutonomousMCPServer,
    AutonomousWorkflowExecutor,
    AutonomousDataScienceAgent,
    AutonomousTask,
    ToolResult,
    TaskStatus,
    autonomous_analysis
)

from .environment_config import (
    EnvironmentManager,
    EnvironmentConfig,
    get_config,
    get_env_manager
)

from .self_healing_executor import (
    SelfHealingExecutor,
    RecoveryConfig,
    RecoveryStrategy,
    ExecutionAttempt,
    FallbackChain,
    RobustMCPTool,
    with_self_healing
)

from .mcp_integration_autonomous import (
    MCPAutonomousIntegration,
    get_autonomous_mcp,
    autonomous_data_analysis
)

__all__ = [
    # Autonomous Agent
    'AutonomousMCPServer',
    'AutonomousWorkflowExecutor',
    'AutonomousDataScienceAgent',
    'AutonomousTask',
    'ToolResult',
    'TaskStatus',
    'autonomous_analysis',
    
    # Environment
    'EnvironmentManager',
    'EnvironmentConfig',
    'get_config',
    'get_env_manager',
    
    # Self-Healing
    'SelfHealingExecutor',
    'RecoveryConfig',
    'RecoveryStrategy',
    'ExecutionAttempt',
    'FallbackChain',
    'RobustMCPTool',
    'with_self_healing',
    
    # Integration
    'MCPAutonomousIntegration',
    'get_autonomous_mcp',
    'autonomous_data_analysis'
]

__version__ = "1.0.0"
__author__ = "MiniMax Agent"
