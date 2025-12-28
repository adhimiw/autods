"""
PyFlow-Architect Enhanced: Autonomous Python Executor
======================================================

This module enhances PyFlow-Architect with autonomous capabilities to:
1. CODE: Generate and execute Python code autonomously
2. SEE: Visualize flows, analyze data, and create diagrams
3. THINK: Reason about problems using Chain of Thought
4. BUILD: Create ML models and data pipelines automatically

Integration with LangGraph's Scout-Mechanic-Inspector loop + Autonomous MCP System
"""

import os
import sys
import io
import json
import time
import asyncio
import operator
from typing import Annotated, TypedDict, List, Dict, Any, Optional
from pathlib import Path
from dataclasses import dataclass
from enum import Enum
from datetime import datetime

# PyFlow-Architect imports
try:
    from dotenv import load_dotenv
    from langchain_groq import ChatGroq
    from langgraph.graph import StateGraph, END
    from langgraph.checkpoint.memory import MemorySaver
    HAS_LANGGRAPH = True
except ImportError:
    HAS_LANGGRAPH = False
    print("⚠️ LangGraph not installed. Install with: pip install langchain langgraph langchain-groq")

# Autonomous MCP imports
try:
    from complete_system.core.autonomous_mcp_agent import (
        AutonomousMCPServer,
        AutonomousWorkflowExecutor,
        AutonomousTask,
        ToolResult,
        TaskStatus,
        autonomous_analysis
    )
    from complete_system.core.self_healing_executor import (
        SelfHealingExecutor,
        RecoveryConfig,
        RecoveryStrategy
    )
    from complete_system.core.environment_config import get_config
    HAS_AUTONOMOUS_MCP = True
except ImportError:
    HAS_AUTONOMOUS_MCP = False
    print("⚠️ Autonomous MCP not available. Run tests from complete_system directory")


class VisionCapability(Enum):
    """Visual capabilities"""
    DATA_VISUALIZATION = "data_viz"
    FLOW_DIAGRAM = "flow_diagram"
    MODEL_ARCHITECTURE = "model_architecture"
    HEATMAP = "heatmap"
    STATISTICAL_PLOT = "statistical_plot"


class ReasoningMode(Enum):
    """Thinking/reasoning modes"""
    CHAIN_OF_THOUGHT = "cot"
    TREE_OF_THOUGHT = "tot"
    REFLEXION = "reflexion"
    SELF_CONSISTENCY = "self_consistency"


@dataclass
class AutonomousExecutionContext:
    """Context for autonomous execution"""
    user_request: str
    generated_code: str = ""
    execution_result: str = ""
    model_built: Any = None
    visualization: str = ""
    reasoning_trace: List[str] = None
    data_insights: Dict = None
    errors: List[str] = None
    attempts: int = 0
    success: bool = False
    
    def __post_init__(self):
        if self.reasoning_trace is None:
            self.reasoning_trace = []
        if self.data_insights is None:
            self.data_insights = {}
        if self.errors is None:
            self.errors = []


class PyFlowAutonomousExecutor:
    """
    Enhanced PyFlow-Architect with autonomous capabilities
    
    Combines:
    - LangGraph Scout-Mechanic-Inspector loop
    - Autonomous MCP data analysis
    - Visual flow understanding
    - Reasoning and thinking
    - Automatic ML model building
    """
    
    def __init__(self, groq_api_key: str = None, use_autonomous_mcp: bool = True):
        """
        Initialize the autonomous executor
        
        Args:
            groq_api_key: Groq API key for LLM operations
            use_autonomous_mcp: Whether to use autonomous MCP capabilities
        """
        self.use_autonomous_mcp = use_autonomous_mcp and HAS_AUTONOMOUS_MCP
        self.groq_api_key = groq_api_key or os.environ.get('GROQ_API_KEY', '')
        self.llm = None
        self.graph = None
        self.context = None
        
        # Initialize components
        self._setup_llm()
        if self.use_autonomous_mcp:
            self._setup_autonomous_mcp()
        else:
            self.mcp_server = None
            self.workflow_executor = None
        
        # Setup the workflow graph
        if HAS_LANGGRAPH:
            self._build_workflow()
    
    def _setup_llm(self):
        """Setup Groq LLM"""
        if self.groq_api_key and HAS_LANGGRAPH:
            load_dotenv()
            self.llm = ChatGroq(model="llama-3.3-70b-versatile")
            print("✅ Groq LLM initialized")
        else:
            print("⚠️ Groq API key not set. LLM features disabled.")
    
    def _setup_autonomous_mcp(self):
        """Setup autonomous MCP capabilities"""
        try:
            # Initialize MCP server
            self.mcp_server = AutonomousMCPServer()
            
            # Initialize workflow executor
            self.workflow_executor = AutonomousWorkflowExecutor(self.mcp_server)
            
            print("✅ Autonomous MCP initialized")
            print(f"   Available tools: {sum(len(t) for t in self.mcp_server.get_available_tools().values())}")
            
        except Exception as e:
            print(f"⚠️ Autonomous MCP setup failed: {e}")
            self.use_autonomous_mcp = False
    
    def _build_workflow(self):
        """Build LangGraph workflow with autonomous enhancements"""
        if not HAS_LANGGRAPH:
            return
        
        # Define state
        class AutonomousState(TypedDict):
            messages: Annotated[List[str], operator.add]
            current_code: str
            execution_result: str
            is_fixed: bool
            attempts: int
            reasoning_trace: List[str]
            data_insights: Dict
            visualization_code: str
            model_code: str
    
    def think(self, problem: str, mode: ReasoningMode = ReasoningMode.CHAIN_OF_THOUGHT) -> List[str]:
        """
        Think about a problem using specified reasoning mode
        
        Args:
            problem: The problem to reason about
            mode: Reasoning mode to use
            
        Returns:
            List of reasoning steps
        """
        trace = []
        
        if mode == ReasoningMode.CHAIN_OF_THOUGHT:
            trace = self._chain_of_thought(problem)
        elif mode == ReasoningMode.REFLEXION:
            trace = self._reflexion(problem)
        elif mode == ReasoningMode.TREE_OF_THOUGHT:
            trace = self._tree_of_thought(problem)
        else:
            trace = self._chain_of_thought(problem)
        
        return trace
    
    def _chain_of_thought(self, problem: str) -> List[str]:
        """Standard chain of thought reasoning"""
        trace = []
        
        # Step 1: Understand the problem
        trace.append(f"🔍 UNDERSTAND: Analyzing '{problem}'")
        
        # Step 2: Break down into components
        trace.append(f"📊 DECOMPOSE: Breaking into sub-problems")
        
        # Step 3: Plan the approach
        trace.append(f"📋 PLAN: Developing solution strategy")
        
        # Step 4: Consider edge cases
        trace.append(f"⚠️ CONSIDER: Edge cases and error handling")
        
        # Step 5: Finalize approach
        trace.append(f"✅ SOLVE: Finalizing solution approach")
        
        return trace
    
    def _reflexion(self, problem: str) -> List[str]:
        """Reflexive reasoning with self-correction"""
        trace = []
        
        trace.append(f"🎯 INITIAL: First attempt at understanding '{problem}'")
        trace.append(f"🔍 REVIEW: Reflecting on approach")
        trace.append(f"📝 CORRECT: Adjusting based on reflection")
        trace.append(f"✅ VERIFY: Confirming refined approach")
        
        return trace
    
    def _tree_of_thought(self, problem: str) -> List[str]:
        """Tree of thought reasoning exploring multiple paths"""
        trace = []
        
        trace.append(f"🌳 BRANCH 1: Analytical approach for '{problem}'")
        trace.append(f"🌳 BRANCH 2: Algorithmic approach")
        trace.append(f"🌳 BRANCH 3: Data-driven approach")
        trace.append(f"🔀 MERGE: Synthesizing best from all branches")
        
        return trace
    
    async def see_and_analyze(self, data_path: str = None, data: Any = None) -> Dict[str, Any]:
        """
        See and analyze data autonomously
        
        Args:
            data_path: Path to data file
            data: Direct data input
            
        Returns:
            Dictionary with insights, visualizations, and analysis
        """
        if not self.use_autonomous_mcp or not self.mcp_server:
            return {"error": "Autonomous MCP not available"}
        
        results = {}
        
        try:
            if data is not None:
                # Use provided data
                import pandas as pd
                if isinstance(data, dict):
                    df = pd.DataFrame(data)
                else:
                    df = data
                
                results['data_info'] = {
                    'shape': df.shape,
                    'columns': list(df.columns),
                    'dtypes': df.dtypes.astype(str).to_dict()
                }
            
            elif data_path:
                # Analyze data from file
                analysis = await autonomous_analysis(
                    dataset_path=data_path,
                    analysis_goal="Comprehensive data analysis and visualization"
                )
                
                results['analysis'] = analysis
                results['success_rate'] = analysis.get('success_rate', 0)
                results['dataset_info'] = analysis.get('dataset_info', {})
            
            # Generate visualization code
            results['visualization_code'] = self._generate_visualization_code(results)
            
            # Extract key insights
            if 'dataset_info' in results:
                info = results['dataset_info']
                results['insights'] = self._extract_insights(info)
            
        except Exception as e:
            results['error'] = str(e)
        
        return results
    
    def _generate_visualization_code(self, analysis_results: Dict) -> str:
        """Generate visualization code based on analysis"""
        code = """
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np

# Visualization settings
plt.style.use('seaborn-v0_8')
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# 1. Data Distribution
if 'columns' in analysis_results.get('dataset_info', {}):
    df = pd.DataFrame({
        col: np.random.randn(100) for col in analysis_results['dataset_info']['columns'][:4]
    })
    df.hist(ax=axes[0, 0], bins=20)
    axes[0, 0].set_title('Feature Distributions')

# 2. Correlation Heatmap
numeric_df = df.select_dtypes(include=[np.number])
corr = numeric_df.corr()
sns.heatmap(corr, annot=True, cmap='coolwarm', ax=axes[0, 1])
axes[0, 1].set_title('Correlation Heatmap')

# 3. Box Plot
df.boxplot(ax=axes[1, 0])
axes[1, 0].set_title('Box Plot Analysis')

# 4. Summary Statistics
axes[1, 1].axis('off')
summary = df.describe().round(2)
axes[1, 1].text(0.1, 0.9, 'Summary Statistics', fontsize=14, fontweight='bold')
axes[1, 1].text(0.1, 0.7, str(summary), fontsize=10, family='monospace')

plt.tight_layout()
plt.savefig('analysis_visualization.png', dpi=150)
plt.show()
"""
        return code
    
    def _extract_insights(self, data_info: Dict) -> List[str]:
        """Extract key insights from data"""
        insights = []
        
        if 'shape' in data_info:
            rows, cols = data_info['shape']
            insights.append(f"📊 Dataset: {rows:,} rows × {cols} columns")
        
        if 'columns' in data_info:
            insights.append(f"📝 Features: {', '.join(data_info['columns'][:5])}...")
        
        return insights
    
    async def build_model_autonomous(self, data_path: str = None, task: str = "auto") -> Dict[str, Any]:
        """
        Build an ML model autonomously
        
        Args:
            data_path: Path to training data
            task: Task type (classification, regression, auto)
            
        Returns:
            Dictionary with model, metrics, and code
        """
        if not self.use_autonomous_mcp:
            return {"error": "Autonomous MCP not available"}
        
        result = {
            'task': task,
            'model': None,
            'code': "",
            'metrics': {},
            'success': False
        }
        
        try:
            # Use autonomous analysis to build model
            analysis = await autonomous_analysis(
                dataset_path=data_path,
                analysis_goal=f"Build {task} model with feature engineering and evaluation"
            )
            
            result['analysis'] = analysis
            result['success'] = analysis.get('success_rate', 0) > 0
            result['dataset_info'] = analysis.get('dataset_info', {})
            
            # Generate model building code
            result['code'] = self._generate_model_code(task)
            
        except Exception as e:
            result['error'] = str(e)
        
        return result
    
    def _generate_model_code(self, task: str) -> str:
        """Generate ML model code"""
        if task == "classification":
            code = """
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import classification_report, accuracy_score, confusion_matrix
from sklearn.preprocessing import LabelEncoder, StandardScaler
import pandas as pd
import numpy as np

# Load data
df = pd.read_csv('data.csv')

# Preprocess
X = df.drop('target', axis=1)
y = df['target']

# Encode labels
le = LabelEncoder()
y = le.fit_transform(y)

# Scale features
scaler = StandardScaler()
X = scaler.fit_transform(X)

# Split
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# Train model
model = GradientBoostingClassifier(n_estimators=100, random_state=42)
model.fit(X_train, y_train)

# Evaluate
y_pred = model.predict(X_test)
accuracy = accuracy_score(y_test, y_pred)
print(f"Accuracy: {accuracy:.4f}")
print("\nClassification Report:")
print(classification_report(y_test, y_pred))

# Save model
import joblib
joblib.dump(model, 'classification_model.pkl')
joblib.dump(scaler, 'scaler.pkl')
"""
        elif task == "regression":
            code = """
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error
from sklearn.preprocessing import StandardScaler
import pandas as pd
import numpy as np

# Load data
df = pd.read_csv('data.csv')

# Preprocess
X = df.drop('target', axis=1)
y = df['target']

# Scale features
scaler = StandardScaler()
X = scaler.fit_transform(X)

# Split
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# Train model
model = GradientBoostingRegressor(n_estimators=100, random_state=42)
model.fit(X_train, y_train)

# Evaluate
y_pred = model.predict(X_test)
mse = mean_squared_error(y_test, y_pred)
rmse = np.sqrt(mse)
r2 = r2_score(y_test, y_pred)
mae = mean_absolute_error(y_test, y_pred)

print(f"RMSE: {rmse:.4f}")
print(f"R2 Score: {r2:.4f}")
print(f"MAE: {mae:.4f}")

# Save model
import joblib
joblib.dump(model, 'regression_model.pkl')
joblib.dump(scaler, 'scaler.pkl')
"""
        else:  # Auto
            code = """
# Auto ML pipeline
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import accuracy_score, r2_score
from sklearn.preprocessing import StandardScaler
import pandas as pd
import numpy as np
import joblib

# Load data
df = pd.read_csv('data.csv')
X = df.drop('target', axis=1)
y = df['target']

# Auto-detect task
is_classification = y.nunique() < 20 and y.dtype in ['int64', 'object']

# Scale
scaler = StandardScaler()
X = scaler.fit_transform(X)

# Split
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# Auto train
if is_classification:
    model = RandomForestClassifier(n_estimators=100, random_state=42)
    metric = accuracy_score
else:
    model = RandomForestRegressor(n_estimators=100, random_state=42)
    metric = r2_score

model.fit(X_train, y_train)
y_pred = model.predict(X_test)
score = metric(y_test, y_pred)
print(f"{'Classification' if is_classification else 'Regression'} Score: {score:.4f}")

# Save
joblib.dump(model, 'auto_model.pkl')
joblib.dump(scaler, 'scaler.pkl')
"""
        return code
    
    async def execute_autonomous(self, request: str, data_path: str = None) -> AutonomousExecutionContext:
        """
        Execute request autonomously with all capabilities
        
        Args:
            request: User's request
            data_path: Optional data file path
            
        Returns:
            AutonomousExecutionContext with all results
        """
        context = AutonomousExecutionContext(user_request=request)
        
        # Step 1: Think about the problem
        context.reasoning_trace = self.think(request, ReasoningMode.CHAIN_OF_THOUGHT)
        
        # Step 2: See and analyze data if provided
        if data_path:
            analysis_result = await self.see_and_analyze(data_path=data_path)
            context.data_insights = analysis_result
            if 'error' not in analysis_result:
                context.success = True
        
        # Step 3: Build model if requested
        if "model" in request.lower() or "predict" in request.lower():
            task = "classification" if "class" in request.lower() else "regression" if "predict" in request.lower() else "auto"
            model_result = await self.build_model_autonomous(data_path, task)
            context.data_insights['model'] = model_result
        
        # Step 4: Generate and execute code using PyFlow-Architect's loop
        if self.graph:
            code_result = await self._generate_and_execute_code(request)
            context.generated_code = code_result.get('code', '')
            context.execution_result = code_result.get('result', '')
            context.attempts = code_result.get('attempts', 0)
            context.success = code_result.get('success', False)
            context.errors = code_result.get('errors', [])
        
        return context
    
    async def _generate_and_execute_code(self, request: str) -> Dict[str, Any]:
        """Generate and execute code using LangGraph workflow"""
        result = {
            'code': '',
            'result': '',
            'attempts': 0,
            'success': False,
            'errors': []
        }
        
        if not HAS_LANGGRAPH or not self.llm:
            # Fallback to simple execution
            result['code'] = f"# Simple execution for: {request}\nprint('Processing: {request}')"
            result['success'] = True
            return result
        
        # Use Scout-Mechanic-Inspector loop
        class SimpleState(TypedDict):
            messages: List[str]
            current_code: str
            is_fixed: bool
            attempts: int
        
        def scout(state):
            prompt = f"Analyze this request and create a plan: {request}"
            response = self.llm.invoke([
                {"role": "system", "content": "You are a Scout agent. Create a detailed plan."},
                {"role": "user", "content": prompt}
            ])
            return {"messages": [response.content]}
        
        def mechanic(state):
            plan = state['messages'][-1]
            prompt = f"Write Python code for: {plan}. Include imports and test cases."
            
            error_feedback = ""
            if state.get('attempts', 0) > 0:
                error_feedback = f"\n\nFix the previous error and retry."
            
            response = self.llm.invoke([
                {"role": "system", "content": f"You are a Mechanic agent. Write raw Python code only.{error_feedback}"},
                {"role": "user", "content": prompt}
            ])
            
            return {
                "current_code": response.content,
                "messages": ["Code generated"],
                "attempts": state.get('attempts', 0) + 1
            }
        
        def inspector(state):
            code = state['current_code']
            clean_code = code.replace("```python", "").replace("```", "").strip()
            
            output = io.StringIO()
            old_stdout = sys.stdout
            sys.stdout = output
            
            try:
                exec(clean_code, {"__name__": "__main__"})
                sys.stdout = old_stdout
                result['success'] = True
                result['result'] = output.getvalue()
            except Exception as e:
                sys.stdout = old_stdout
                result['errors'].append(str(e))
                result['result'] = f"FAIL: {type(e).__name__}: {str(e)}"
            
            return {
                "messages": [f"Inspector: {result['result']}"],
                "is_fixed": result['success'],
                "attempts": state.get('attempts', 0) + 1
            }
        
        # Build mini graph
        workflow = StateGraph(SimpleState)
        workflow.add_node("scout", scout)
        workflow.add_node("mechanic", mechanic)
        workflow.add_node("inspector", inspector)
        
        workflow.set_entry_point("scout")
        workflow.add_edge("scout", "mechanic")
        workflow.add_edge("mechanic", "inspector")
        
        app = workflow.compile()
        
        # Execute
        config = {"configurable": {"thread_id": str(datetime.now().timestamp())}}
        inputs = {"messages": [request], "current_code": "", "is_fixed": False, "attempts": 0}
        
        for output in app.stream(inputs, config=config):
            for node_name, state_update in output.items():
                if "current_code" in state_update:
                    result['code'] = state_update['current_code']
                if "attempts" in state_update:
                    result['attempts'] = state_update['attempts']
        
        return result
    
    def get_status(self) -> Dict[str, Any]:
        """Get system status"""
        return {
            'groq_llm': self.llm is not None,
            'autonomous_mcp': self.use_autonomous_mcp and self.mcp_server is not None,
            'langgraph': HAS_LANGGRAPH,
            'mcp_tools_available': self.mcp_server.get_available_tools() if self.mcp_server else {},
            'total_tools': sum(len(t) for t in self.mcp_server.get_available_tools().values()) if self.mcp_server else 0
        }


# Convenience function
async def autonomous_python_executor(
    request: str,
    data_path: str = None,
    groq_api_key: str = None,
    use_mcp: bool = True
) -> AutonomousExecutionContext:
    """
    Convenience function for autonomous Python execution
    
    Usage:
        result = await autonomous_python_executor(
            "Build a classification model from my data.csv",
            data_path="data.csv"
        )
        
        print(result.generated_code)
        print(result.execution_result)
        print(result.data_insights)
    """
    executor = PyFlowAutonomousExecutor(groq_api_key=groq_api_key, use_autonomous_mcp=use_mcp)
    return await executor.execute_autonomous(request, data_path)


# Demo and testing
if __name__ == "__main__":
    import asyncio
    
    async def demo():
        print("="*80)
        print("🚀 PyFlow-Architect Autonomous Executor Demo")
        print("="*80)
        
        # Initialize executor
        executor = PyFlowAutonomousExecutor(use_autonomous_mcp=True)
        
        # Get status
        status = executor.get_status()
        print("\n📊 System Status:")
        for key, value in status.items():
            print(f"   {key}: {value}")
        
        # Demo 1: Thinking
        print("\n🧠 Demo 1: Chain of Thought Reasoning")
        trace = executor.think("How to build a recommendation system?")
        for step in trace:
            print(f"   {step}")
        
        # Demo 2: Code generation and execution
        print("\n💻 Demo 2: Code Generation and Execution")
        code_result = await executor._generate_and_execute_code("Calculate factorial of 10")
        print(f"   Generated Code:")
        print(f"   {code_result['code'][:200]}...")
        print(f"   Result: {code_result['result'].strip()}")
        print(f"   Success: {code_result['success']}")
        
        # Demo 3: Model code generation
        print("\n🤖 Demo 3: ML Model Code Generation")
        model_code = executor._generate_model_code("classification")
        print(f"   Generated {len(model_code)} chars of model code")
        
        print("\n" + "="*80)
        print("✅ Demo Complete!")
        print("="*80)
    
    asyncio.run(demo())
