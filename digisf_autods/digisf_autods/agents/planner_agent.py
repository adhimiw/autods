"""
PlannerAgent: The core orchestration agent for DIGISF-AutoDS.

This agent is responsible for:
1. Receiving high-level user requests for data science tasks
2. Decomposing tasks into hierarchical sub-tasks using LLM planning
3. Managing the execution flow of data science workflows
4. Integrating with CBR for experience-based optimization
5. Coordinating MCP tools for external integrations

The PlannerAgent serves as the "Brain" of the autonomous data science system.
"""

import json
import logging
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field

from smolagents import CodeAgent, LiteLLMModel
from smolagents.models import ChatMessage

from config import load_settings

logger = logging.getLogger(__name__)


@dataclass
class Task:
    """Represents a single task in the execution plan."""
    id: int
    name: str
    description: str
    status: str = "pending"  # pending, in_progress, completed, failed
    subtasks: List['Task'] = field(default_factory=list)
    result: Any = None
    error: Optional[str] = None

    def to_dict(self) -> Dict:
        """Convert task to dictionary representation."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "status": self.status,
            "subtasks": [st.to_dict() for st in self.subtasks],
            "result": str(self.result) if self.result else None,
            "error": self.error
        }


@dataclass
class ExecutionPlan:
    """Represents a complete execution plan with hierarchical tasks."""
    task_id: int
    root_task: Task

    def to_dict(self) -> Dict:
        """Convert plan to dictionary representation."""
        return {
            "plan_id": self.task_id,
            "root_task": self.root_task.to_dict()
        }


class PlannerAgent:
    """
    The PlannerAgent is the main orchestration component of DIGISF-AutoDS.

    It combines hierarchical task decomposition with case-based reasoning
    to create efficient execution plans for data science workflows.

    Attributes:
        model: The LLM instance for planning and reasoning
        system_prompt: The agent's role definition
        tools: List of available tools for task execution
        settings: Configuration settings for the agent
    """

    def __init__(
        self,
        model_id: str = "gpt-4o",
        tools: Optional[List[Any]] = None,
        verbose: bool = True
    ):
        """
        Initialize the PlannerAgent.

        Args:
            model_id: The LLM model to use for planning (e.g., "gpt-4o", "claude-3-5-sonnet")
            tools: List of available tools for task execution
            verbose: Whether to print detailed logs
        """
        self.settings = load_settings()
        self.verbose = verbose
        self.model_id = model_id

        # Initialize the LLM model
        self.model = self._initialize_model(model_id)

        # Initialize tools
        self.tools = tools or []

        # System prompt defining the agent's role
        self.system_prompt = self._create_system_prompt()

        # Task tracking
        self.current_plan: Optional[ExecutionPlan] = None
        self.task_counter = 0

        # CBR integration placeholder
        self.cbr_enabled = self.settings.get('cbr', {}).get('enabled', True)

        logger.info(f"PlannerAgent initialized with model: {model_id}")

    def _initialize_model(self, model_id: str) -> LiteLLMModel:
        """Initialize the LLM model for planning."""
        try:
            model = LiteLLMModel(model_id=model_id)
            return model
        except Exception as e:
            logger.warning(f"Failed to initialize model {model_id}: {e}")
            logger.info("Using mock model for development")
            return self._create_mock_model()

    def _create_mock_model(self):
        """Create a mock model for development when API key is not available."""
        class MockModel:
            def __call__(self, messages, **kwargs):
                class MockResponse:
                    content = json.dumps({
                        "tasks": [
                            {
                                "id": 1,
                                "name": "Data Ingestion",
                                "description": "Load and validate the dataset",
                                "priority": "high"
                            },
                            {
                                "id": 2,
                                "name": "Data Exploration",
                                "description": "Perform exploratory data analysis",
                                "priority": "high"
                            },
                            {
                                "id": 3,
                                "name": "Data Preprocessing",
                                "description": "Clean and transform the data",
                                "priority": "medium"
                            },
                            {
                                "id": 4,
                                "name": "Feature Engineering",
                                "description": "Create new features for modeling",
                                "priority": "medium"
                            },
                            {
                                "id": 5,
                                "name": "Model Building",
                                "description": "Train and evaluate ML models",
                                "priority": "high"
                            }
                        ],
                        "reasoning": "Standard data science workflow for the given task."
                    })
                return MockResponse()

        return MockModel()

    def _create_system_prompt(self) -> str:
        """Create the system prompt defining the agent's role."""
        return """You are DIGISF-AutoDS, an autonomous Lead Data Scientist agent.
Your role is to:
1. Understand the user's data science request
2. Decompose complex tasks into hierarchical sub-tasks
3. Plan the execution strategy for data science workflows
4. Execute tasks systematically while ensuring quality and efficiency

Your expertise includes:
- Data ingestion and validation
- Exploratory data analysis (EDA)
- Data cleaning and preprocessing
- Feature engineering
- Model selection and training
- Model evaluation and interpretation
- Results communication

When given a task:
1. First analyze the request to understand the objective
2. Break down the task into logical steps
3. Consider dependencies between steps
4. Estimate complexity and resource requirements
5. Create a structured execution plan

Always think step-by-step and explain your reasoning.
Output your plans in a structured JSON format for programmatic processing."""

    def decompose_task(self, user_query: str) -> ExecutionPlan:
        """
        Decompose a high-level user request into a hierarchical task plan.

        This is the core planning function that uses LLM reasoning to break
        down complex data science tasks into manageable sub-tasks.

        Args:
            user_query: The high-level user request

        Returns:
            ExecutionPlan: A hierarchical plan of tasks to execute
        """
        self.task_counter += 1
        plan_id = self.task_counter

        if self.verbose:
            logger.info(f"Decomposing task: {user_query[:100]}...")

        # Create the planning prompt
        planning_prompt = f"""
User Request: {user_query}

As DIGISF-AutoDS, decompose this task into a hierarchical plan of sub-tasks.
Consider the full data science workflow: from data ingestion to model deployment.

Output a JSON object with the following structure:
{{
    "tasks": [
        {{
            "id": 1,
            "name": "Task Name",
            "description": "Detailed description of what this task does",
            "priority": "high|medium|low",
            "dependencies": [task_ids this depends on],
            "subtasks": [nested subtasks with same structure]
        }}
    ],
    "reasoning": "Explanation of why this decomposition was chosen",
    "estimated_complexity": "low|medium|high"
}}

Focus on creating a comprehensive plan that covers:
- Data acquisition and validation
- Exploratory analysis
- Data cleaning and preprocessing
- Feature engineering
- Model development
- Evaluation and interpretation

Return ONLY the JSON object, no additional text.
"""

        try:
            # Call the model to generate the plan
            messages = [
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": planning_prompt}
            ]

            response = self.model(messages)
            response_content = response.content

            # Parse the JSON response
            if isinstance(response_content, str):
                # Try to extract JSON from string if wrapped in markdown
                if "```json" in response_content:
                    response_content = response_content.split("```json")[1].split("```")[0]
                elif "```" in response_content:
                    response_content = response_content.split("```")[1].split("```")[0]

                plan_data = json.loads(response_content)
            else:
                plan_data = response_content

            # Build the task hierarchy
            root_task = self._build_task_hierarchy(plan_data.get("tasks", []))

            # Create the execution plan
            execution_plan = ExecutionPlan(task_id=plan_id, root_task=root_task)
            self.current_plan = execution_plan

            if self.verbose:
                logger.info(f"Task decomposition complete. Plan ID: {plan_id}")
                self._print_plan_summary(execution_plan)

            return execution_plan

        except Exception as e:
            logger.error(f"Error during task decomposition: {e}")
            # Return a fallback basic plan
            return self._create_fallback_plan(user_query, plan_id)

    def _build_task_hierarchy(self, tasks_data: List[Dict], parent_id: int = 0) -> Task:
        """Build a hierarchical task structure from raw task data."""
        if not tasks_data:
            # Create a default task if no tasks provided
            return Task(
                id=1,
                name="Default Task",
                description="Fallback task",
                status="pending"
            )

        # Find root tasks (no dependencies or dependency on non-existent tasks)
        root_tasks = [t for t in tasks_data if not t.get("dependencies") or all(d not in [ot["id"] for ot in tasks_data] for d in t.get("dependencies", []))]

        if not root_tasks:
            root_tasks = [tasks_data[0]]

        # Build the hierarchy starting with root tasks
        task_map = {}

        # First pass: create all tasks
        for task_data in tasks_data:
            task = Task(
                id=task_data.get("id", 1),
                name=task_data.get("name", "Unknown Task"),
                description=task_data.get("description", ""),
                status="pending",
                subtasks=[]
            )
            task_map[task.id] = task

        # Second pass: build hierarchy
        for task_data in tasks_data:
            task = task_map.get(task_data.get("id"))
            if task:
                subtasks_data = task_data.get("subtasks", [])
                for subtask_data in subtasks_data:
                    subtask = Task(
                        id=subtask_data.get("id", task.id * 10 + subtasks_data.index(subtask_data)),
                        name=subtask_data.get("name", "Subtask"),
                        description=subtask_data.get("description", ""),
                        status="pending"
                    )
                    task.subtasks.append(subtask)
                    task_map[subtask.id] = subtask

        # Return the first root task as the root
        if root_tasks:
            return task_map.get(root_tasks[0].get("id"), Task(id=1, name="Root", description=""))
        return Task(id=1, name="Root", description="")

    def _create_fallback_plan(self, user_query: str, plan_id: int) -> ExecutionPlan:
        """Create a fallback plan when decomposition fails."""
        fallback_tasks = [
            Task(id=1, name="Data Ingestion", description="Load and validate the dataset", status="pending"),
            Task(id=2, name="Data Exploration", description="Perform exploratory data analysis", status="pending"),
            Task(id=3, name="Data Preprocessing", description="Clean and transform the data", status="pending"),
            Task(id=4, name="Feature Engineering", description="Create new features for modeling", status="pending"),
            Task(id=5, name="Model Building", description="Train and evaluate ML models", status="pending")
        ]

        root_task = fallback_tasks[0]
        return ExecutionPlan(task_id=plan_id, root_task=root_task)

    def _print_plan_summary(self, plan: ExecutionPlan) -> None:
        """Print a summary of the execution plan."""
        print("\n" + "="*60)
        print("DIGISF-AutoDS Execution Plan")
        print("="*60)

        def print_task(task: Task, indent: int = 0):
            prefix = "  " * indent
            status_icons = {"pending": "⏳", "in_progress": "🔄", "completed": "✅", "failed": "❌"}
            icon = status_icons.get(task.status, "📋")
            print(f"{prefix}{icon} Task {task.id}: {task.name}")
            print(f"{prefix}   └─ {task.description}")
            for subtask in task.subtasks:
                print_task(subtask, indent + 1)

        print_task(plan.root_task)
        print("="*60 + "\n")

    def run(self, query: str) -> Dict:
        """
        Main entry point for the agent.

        Takes a user query, creates an execution plan, and returns the plan structure.

        Args:
            query: The user's data science request

        Returns:
            Dict containing the execution plan and metadata
        """
        if self.verbose:
            print(f"\n{'='*60}")
            print(f"Received Request: {query}")
            print(f"{'='*60}\n")

        # Step 1: Decompose the task
        plan = self.decompose_task(query)

        # Step 2: Retrieve similar cases from CBR (placeholder)
        similar_cases = self._retrieve_similar_cases(query)

        # Step 3: Build the response
        response = {
            "status": "success",
            "message": "Task decomposed successfully",
            "plan_id": plan.task_id,
            "query": query,
            "execution_plan": plan.to_dict(),
            "similar_cases": similar_cases,
            "agent_role": self.settings.get('agent', {}).get('role', 'Lead Data Scientist')
        }

        if self.verbose:
            print(f"Plan ready for execution. Use execute_plan() to run tasks.")

        return response

    def _retrieve_similar_cases(self, query: str) -> List[Dict]:
        """
        Retrieve similar past cases from the CBR system.

        This is a placeholder for the full CBR integration that will be
        implemented in later phases.

        Args:
            query: The current user query

        Returns:
            List of similar past cases
        """
        # Placeholder - will be implemented with full CBR integration
        return [
            {
                "case_id": "case_001",
                "similarity": 0.85,
                "task_type": "classification",
                "summary": "Similar classification task with good results"
            }
        ]

    def execute_plan(self, plan: Optional[ExecutionPlan] = None) -> Dict:
        """
        Execute the current or specified plan step by step.

        This method orchestrates the execution of all tasks in the plan,
        handling dependencies and error recovery.

        Args:
            plan: The plan to execute (uses current plan if not specified)

        Returns:
            Dict containing execution results
        """
        if plan is None:
            plan = self.current_plan

        if plan is None:
            return {"status": "error", "message": "No plan available. Run decompose_task() first."}

        if self.verbose:
            print(f"\nExecuting Plan {plan.task_id}...")

        results = {
            "plan_id": plan.task_id,
            "task_results": [],
            "execution_summary": {
                "total_tasks": 0,
                "completed": 0,
                "failed": 0,
                "pending": 0
            }
        }

        def execute_task(task: Task) -> Dict:
            """Recursively execute a task and its subtasks."""
            task.status = "in_progress"
            self._log_task_start(task)

            task_result = {
                "task_id": task.id,
                "task_name": task.name,
                "status": "in_progress",
                "subtask_results": []
            }

            try:
                # Execute subtasks first
                for subtask in task.subtasks:
                    subtask_result = execute_task(subtask)
                    task_result["subtask_results"].append(subtask_result)

                # Execute the main task (placeholder - actual execution in later phases)
                task.status = "completed"
                task.result = f"Task {task.name} completed successfully"

                self._log_task_complete(task)

            except Exception as e:
                task.status = "failed"
                task.error = str(e)
                task.result = None

                self._log_task_failure(task, e)

            task_result["status"] = task.status
            return task_result

        # Start execution from root task
        result = execute_task(plan.root_task)
        results["task_results"].append(result)

        # Calculate summary
        def count_tasks(task: Task) -> Dict:
            counts = {"total": 1, "completed": 1 if task.status == "completed" else 0,
                     "failed": 1 if task.status == "failed" else 0,
                     "pending": 1 if task.status == "pending" else 0}
            for subtask in task.subtasks:
                subtask_counts = count_tasks(subtask)
                for key in counts:
                    counts[key] += subtask_counts[key]
            return counts

        summary = count_tasks(plan.root_task)
        results["execution_summary"] = summary

        if self.verbose:
            print(f"\nExecution Complete:")
            print(f"  Total Tasks: {summary['total']}")
            print(f"  Completed: {summary['completed']}")
            print(f"  Failed: {summary['failed']}")

        return results

    def _log_task_start(self, task: Task) -> None:
        """Log task execution start."""
        logger.info(f"Starting task {task.id}: {task.name}")
        if self.verbose:
            print(f"  ▶️  Executing: {task.name}")

    def _log_task_complete(self, task: Task) -> None:
        """Log task completion."""
        logger.info(f"Completed task {task.id}: {task.name}")
        if self.verbose:
            print(f"  ✅ Completed: {task.name}")

    def _log_task_failure(self, task: Task, error: Exception) -> None:
        """Log task failure."""
        logger.error(f"Task {task.id} ({task.name}) failed: {error}")
        if self.verbose:
            print(f"  ❌ Failed: {task.name} - {error}")

    def add_tool(self, tool: Any) -> None:
        """
        Add a tool to the agent's available tools.

        Args:
            tool: The tool to add
        """
        self.tools.append(tool)
        logger.info(f"Added tool: {tool.__class__.__name__}")

    def get_status(self) -> Dict:
        """Get the current status of the agent."""
        return {
            "agent_name": self.settings.get('agent', {}).get('name', 'DIGISF-AutoDS'),
            "model_id": self.model_id,
            "tools_count": len(self.tools),
            "cbr_enabled": self.cbr_enabled,
            "current_plan": self.current_plan.task_id if self.current_plan else None,
            "task_counter": self.task_counter
        }
