"""
DigiSF AutoDS Tools Package
===========================
Collection of specialized tools for autonomous data science operations.

Available Tools:
- EDA Tools: Exploratory data analysis and statistical summaries
- ML Tools: Classical machine learning model training and evaluation
- Feature Tools: Feature engineering and importance analysis
- Deep Learning Tools: Neural network training with PyTorch (NEW)
- Visualization Tools: Interactive Plotly visualizations with retro styling (NEW)
- Report Generation: Natural language report creation and Word document export (NEW)
- MCP Integration: Model Context Protocol connections

Author: MiniMax Agent
Version: 2.0.0
"""

from .mcp_integration import (
    MCPClient,
    MCPServerConfig,
    MCPServerManager,
    MCPToolDefinition,
    DEFAULT_MCP_SERVERS
)

from .chart_generator import ChartGenerator, get_chart_generator

from .eda_tools import EDATools, run_full_eda

from .ml_tools import MLTools, run_full_ml_pipeline

from .feature_tools import FeatureEngineeringTools, run_full_feature_analysis

# New in v2.0
from .deep_learning import (
    DeepLearningTools,
    TrainingConfig,
    TrainingResult,
    run_deep_learning_analysis
)

from .visualization import (
    RetroVisualizationTools,
    run_visualization_analysis
)

from .report_gen import (
    ReportGenerator,
    ReportConfig,
    ReportSection,
    generate_analysis_report
)

from .mcp_wrapper import (
    MCPWrapper,
    MCPConfig
)

__all__ = [
    # MCP Integration
    "MCPClient",
    "MCPServerConfig",
    "MCPServerManager",
    "MCPToolDefinition",
    "DEFAULT_MCP_SERVERS",
    "MCPWrapper",
    "MCPConfig",
    # Chart Generator
    "ChartGenerator",
    "get_chart_generator",
    # EDA Tools
    "EDATools",
    "run_full_eda",
    # ML Tools
    "MLTools",
    "run_full_ml_pipeline",
    # Feature Engineering
    "FeatureEngineeringTools",
    "run_full_feature_analysis",
    # Deep Learning (NEW v2.0)
    "DeepLearningTools",
    "TrainingConfig",
    "TrainingResult",
    "run_deep_learning_analysis",
    # Visualization (NEW v2.0)
    "RetroVisualizationTools",
    "run_visualization_analysis",
    # Report Generation (NEW v2.0)
    "ReportGenerator",
    "ReportConfig",
    "ReportSection",
    "generate_analysis_report"
]

__version__ = "2.0.0"
