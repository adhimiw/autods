"""
Case-Based Reasoning (CBR) Store for DIGISF-AutoDS.

This module provides the foundation for experience-based learning,
allowing the agent to store, retrieve, and reuse past solutions.
"""

import json
import os
import hashlib
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field, asdict

logger = logging.getLogger(__name__)


@dataclass
class Case:
    """
    Represents a past experience case for Case-Based Reasoning.

    A case contains:
    - The problem description and context
    - The solution that was applied
    - The outcome and metrics
    - Metadata for retrieval and learning
    """
    case_id: str
    problem_description: str
    problem_context: Dict[str, Any]
    solution: Dict[str, Any]
    outcome: Dict[str, Any]
    metrics: Dict[str, float]
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    usage_count: int = 0
    success_rate: float = 1.0
    tags: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict:
        """Convert case to dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict) -> 'Case':
        """Create a Case from dictionary."""
        return cls(**data)

    def compute_similarity(self, other_problem: Dict[str, Any]) -> float:
        """
        Compute similarity between this case and a new problem.

        This is a basic implementation that can be enhanced with
        more sophisticated similarity metrics.
        """
        similarity = 0.0
        weights = []

        # Compare problem type
        if 'task_type' in self.problem_context and 'task_type' in other_problem:
            if self.problem_context['task_type'] == other_problem['task_type']:
                similarity += 1.0
            weights.append(0.3)

        # Compare data characteristics
        if 'data_shape' in self.problem_context and 'data_shape' in other_problem:
            shape_self = self.problem_context['data_shape']
            shape_other = other_problem['data_shape']
            if shape_self == shape_other:
                similarity += 1.0
            elif all(s1 == s2 for s1, s2 in zip(shape_self, shape_other)):
                similarity += 0.5
            weights.append(0.25)

        # Compare target type
        if 'target_type' in self.problem_context and 'target_type' in other_problem:
            if self.problem_context['target_type'] == other_problem['target_type']:
                similarity += 1.0
            weights.append(0.25)

        # Compare domain/tags
        if self.tags and 'tags' in other_problem:
            common_tags = set(self.tags) & set(other_problem.get('tags', []))
            if common_tags:
                similarity += len(common_tags) / max(len(self.tags), len(other_problem.get('tags', [])))
            weights.append(0.2)

        # Normalize by total weight
        if weights:
            similarity = similarity / sum(weights) if weights else 0

        return min(similarity, 1.0)


class CaseStore:
    """
    Manages the storage and retrieval of cases for CBR.

    This class provides:
    - Case storage in memory or persistent storage
    - Similarity-based case retrieval
    - Case indexing for efficient searching
    - Case adaptation suggestions
    """

    def __init__(self, storage_path: Optional[str] = None, max_cases: int = 100):
        """
        Initialize the CaseStore.

        Args:
            storage_path: Path to store cases persistently (optional)
            max_cases: Maximum number of cases to store
        """
        self.storage_path = storage_path
        self.max_cases = max_cases
        self.cases: Dict[str, Case] = {}
        self.case_index: Dict[str, List[str]] = {}  # tag -> case_ids

        # Create storage directory if needed
        if storage_path and not os.path.exists(storage_path):
            os.makedirs(storage_path, exist_ok=True)
            logger.info(f"Created case storage directory: {storage_path}")

        # Load existing cases if storage path provided
        if storage_path:
            self._load_cases()

        logger.info(f"CaseStore initialized with {len(self.cases)} cases")

    def add_case(self, case: Case) -> str:
        """
        Add a new case to the store.

        Args:
            case: The case to add

        Returns:
            The case_id of the added case
        """
        # Check if case already exists
        if case.case_id in self.cases:
            logger.warning(f"Case {case.case_id} already exists, updating")
            self.cases[case.case_id] = case
        else:
            self.cases[case.case_id] = case

        # Update index
        for tag in case.tags:
            if tag not in self.case_index:
                self.case_index[tag] = []
            if case.case_id not in self.case_index[tag]:
                self.case_index[tag].append(case.case_id)

        # Enforce max cases limit (remove least used if needed)
        if len(self.cases) > self.max_cases:
            self._evict_oldest_cases()

        # Save if persistent storage
        if self.storage_path:
            self._save_case(case)

        logger.info(f"Added case: {case.case_id}")
        return case.case_id

    def retrieve_similar(
        self,
        problem: Dict[str, Any],
        top_k: int = 5,
        min_similarity: float = 0.0
    ) -> List[tuple[Case, float]]:
        """
        Retrieve cases similar to the given problem.

        Args:
            problem: The problem description and context
            top_k: Maximum number of cases to return
            min_similarity: Minimum similarity threshold

        Returns:
            List of (case, similarity_score) tuples, sorted by similarity
        """
        similarities = []

        for case in self.cases.values():
            similarity = case.compute_similarity(problem)
            if similarity >= min_similarity:
                similarities.append((case, similarity))

        # Sort by similarity descending
        similarities.sort(key=lambda x: x[1], reverse=True)

        # Increment usage count for retrieved cases
        for case, _ in similarities[:top_k]:
            case.usage_count += 1

        return similarities[:top_k]

    def retrieve_by_tags(self, tags: List[str], top_k: int = 5) -> List[Case]:
        """
        Retrieve cases that match any of the given tags.

        Args:
            tags: List of tags to search for
            top_k: Maximum number of cases to return

        Returns:
            List of matching cases
        """
        matching_case_ids = set()
        for tag in tags:
            if tag in self.case_index:
                matching_case_ids.update(self.case_index[tag])

        cases = [self.cases[cid] for cid in matching_case_ids if cid in self.cases]
        return cases[:top_k]

    def retrieve_by_task_type(self, task_type: str) -> List[Case]:
        """
        Retrieve cases of a specific task type.

        Args:
            task_type: The type of task (e.g., 'classification', 'regression')

        Returns:
            List of matching cases
        """
        return [
            case for case in self.cases.values()
            if case.problem_context.get('task_type') == task_type
        ]

    def update_case_outcome(
        self,
        case_id: str,
        success: bool,
        metrics: Optional[Dict[str, float]] = None
    ) -> bool:
        """
        Update the outcome of a case after execution.

        Args:
            case_id: The ID of the case
            success: Whether the case solution was successful
            metrics: Additional metrics to record

        Returns:
            True if case was found and updated
        """
        if case_id not in self.cases:
            logger.warning(f"Case {case_id} not found")
            return False

        case = self.cases[case_id]
        case.outcome['success'] = success
        case.outcome['updated_at'] = datetime.now().isoformat()

        if metrics:
            case.metrics.update(metrics)

        # Update success rate
        if success:
            case.success_rate = min(1.0, case.success_rate + 0.1)
        else:
            case.success_rate = max(0.0, case.success_rate - 0.1)

        if self.storage_path:
            self._save_case(case)

        logger.info(f"Updated case outcome: {case_id} - Success: {success}")
        return True

    def get_statistics(self) -> Dict:
        """Get statistics about the case store."""
        total_cases = len(self.cases)
        if total_cases == 0:
            return {"total_cases": 0}

        success_rates = [case.success_rate for case in self.cases.values()]
        avg_success = sum(success_rates) / len(success_rates)

        task_types = {}
        for case in self.cases.values():
            task_type = case.problem_context.get('task_type', 'unknown')
            task_types[task_type] = task_types.get(task_type, 0) + 1

        return {
            "total_cases": total_cases,
            "average_success_rate": avg_success,
            "cases_by_task_type": task_types,
            "total_retrievals": sum(case.usage_count for case in self.cases.values()),
            "indexed_tags": len(self.case_index)
        }

    def generate_case_id(self, problem: Dict[str, Any]) -> str:
        """Generate a unique case ID based on problem characteristics."""
        content = json.dumps(problem, sort_keys=True) + datetime.now().isoformat()
        return f"case_{hashlib.md5(content.encode()).hexdigest()[:12]}"

    def _evict_oldest_cases(self) -> None:
        """Remove oldest/least useful cases when limit is reached."""
        # Sort by usage count and age
        sorted_cases = sorted(
            self.cases.items(),
            key=lambda x: (x[1].usage_count, x[1].created_at)
        )

        # Remove oldest
        cases_to_remove = len(self.cases) - self.max_cases
        for case_id, case in sorted_cases[:cases_to_remove]:
            del self.cases[case_id]
            logger.info(f"Evicted case: {case_id}")

    def _save_case(self, case: Case) -> None:
        """Save a case to persistent storage."""
        if not self.storage_path:
            return

        case_path = os.path.join(self.storage_path, f"{case.case_id}.json")
        with open(case_path, 'w') as f:
            json.dump(case.to_dict(), f, indent=2)

    def _load_cases(self) -> None:
        """Load all cases from persistent storage."""
        if not self.storage_path or not os.path.exists(self.storage_path):
            return

        for filename in os.listdir(self.storage_path):
            if filename.endswith('.json'):
                case_path = os.path.join(self.storage_path, filename)
                try:
                    with open(case_path, 'r') as f:
                        case_data = json.load(f)
                        case = Case.from_dict(case_data)
                        self.cases[case.case_id] = case
                except Exception as e:
                    logger.error(f"Error loading case from {case_path}: {e}")

        logger.info(f"Loaded {len(self.cases)} cases from storage")
