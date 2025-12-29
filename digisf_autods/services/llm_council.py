"""
LLM Council
===========
Multi-model collaboration for hypothesis generation and analysis.

Author: MiniMax Agent
Version: 1.0.0
"""

import logging
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional

from digisf_autods.storage import VectorStore, LogStore

logger = logging.getLogger(__name__)


@dataclass
class Hypothesis:
    """Represents a generated hypothesis."""
    statement: str
    supporting_evidence: List[str]
    opposing_evidence: List[str]
    confidence: float
    model_source: str
    created_at: str
    category: str = "general"


@dataclass
class CouncilResponse:
    """Response from the LLM council."""
    hypotheses: List[Hypothesis]
    consensus: str
    disagreements: List[str]
    recommendations: List[str]
    models_used: List[str]
    duration_ms: float


class LLMCouncil:
    """
    Coordinates multiple LLM models for collaborative analysis.
    
    Features:
    - Multi-model hypothesis generation
    - Structured debate format
    - Confidence scoring and ranking
    - Consensus identification
    """
    
    def __init__(
        self,
        multi_model_manager,
        vector_store: VectorStore,
        log_store: LogStore
    ):
        """
        Initialize the LLM council.
        
        Args:
            multi_model_manager: Manager for LLM models
            vector_store: Vector store for RAG
            log_store: Log store for tracking
        """
        self.llm = multi_model_manager
        self.vector = vector_store
        self.logs = log_store
        
        logger.info("LLMCouncil initialized")
    
    def generate_hypotheses(
        self,
        session_id: str,
        dataset_summary: Dict[str, Any],
        data_context: str,
        num_hypotheses: int = 5
    ) -> CouncilResponse:
        """
        Generate hypotheses about the dataset using the council.
        
        Args:
            session_id: Session identifier
            dataset_summary: Summary statistics of the dataset
            data_context: Description of the data
            num_hypotheses: Number of hypotheses to generate
        
        Returns:
            Council response with hypotheses and consensus
        """
        start_time = time.time()
        models_used = []
        all_hypotheses: List[Hypothesis] = []
        all_disagreements: List[str] = []
        
        # Query similar past analyses
        similar = self.vector.search(
            query=data_context,
            collection_name="hypotheses",
            n_results=3,
            filter_session=session_id
        )
        
        # Build context prompt
        context_prompt = self._build_context_prompt(
            dataset_summary, data_context, similar
        )
        
        # Get perspectives from each model
        perspectives = [
            ("analysis", "Analyze patterns and correlations in the data"),
            ("reasoning", "Apply logical reasoning to identify causal factors"),
            ("general", "Provide a holistic overview of potential insights")
        ]
        
        model_responses: Dict[str, Dict[str, Any]] = {}
        
        for task_type, description in perspectives:
            response = self.llm.generate(
                prompt=f"""{context_prompt}

Task: {description}

Generate {num_hypotheses} specific, testable hypotheses about this data.
For each hypothesis provide:
1. The hypothesis statement
2. Supporting evidence from the data
3. Potential confounding factors

Format your response as a structured list with clear hypothesis statements.""",
                task_type=task_type,
                temperature=0.7
            )
            
            model_name = response.get('model', 'unknown')
            models_used.append(model_name)
            
            # Log the call
            self.logs.log_llm_call(
                session_id=session_id,
                model_id=model_name,
                provider=response.get('provider', 'unknown'),
                prompt=context_prompt,
                response=response.get('content', ''),
                tokens_used=response.get('tokens'),
                duration_ms=response.get('duration_ms'),
                metadata={'task_type': task_type, 'action': 'hypothesis_generation'}
            )
            
            model_responses[task_type] = response
        
        # Synthesize hypotheses from all perspectives
        synthesis_response = self.llm.generate(
            prompt=f"""You are a research synthesis expert. Review the following hypotheses from different analytical perspectives and create a unified set of {num_hypotheses} best hypotheses.

Previous analyses:
{self._format_responses(model_responses)}

Select the most promising hypotheses, resolve conflicts, and provide:
1. Final hypothesis statements
2. Supporting evidence from all perspectives
3. Confidence scores (0-1)
4. Key disagreements between models

Format as JSON with this structure:
{{
  "hypotheses": [
    {{
      "statement": "...",
      "supporting_evidence": ["...", "..."],
      "confidence": 0.85,
      "category": "correlation|causation|trend|anomaly"
    }}
  ],
  "consensus": "Overall main finding...",
  "disagreements": ["..."],
  "recommendations": ["Next analysis steps..."]
}}""",
            task_type="analysis",
            temperature=0.5
        )
        
        # Parse and create Hypothesis objects
        hypotheses = self._parse_synthesis(synthesis_response, models_used)
        
        # Log all hypotheses to vector store
        for hypothesis in hypotheses:
            self.vector.add_hypothesis(
                session_id=session_id,
                hypothesis=hypothesis.statement,
                supporting_evidence=hypothesis.supporting_evidence,
                confidence=hypothesis.confidence,
                model_source=hypothesis.model_source
            )
        
        duration_ms = (time.time() - start_time) * 1000
        
        return CouncilResponse(
            hypotheses=hypotheses,
            consensus=synthesis_response.get('consensus', ''),
            disagreements=all_disagreements,
            recommendations=[],
            models_used=models_used,
            duration_ms=duration_ms
        )
    
    def analyze_patterns(
        self,
        session_id: str,
        correlation_matrix: Dict[str, Dict[str, float]],
        top_features: List[str]
    ) -> Dict[str, Any]:
        """
        Have the council analyze correlation patterns.
        
        Args:
            session_id: Session identifier
            correlation_matrix: Feature correlations
            top_features: Most important features
        
        Returns:
            Analysis results
        """
        correlation_text = "\n".join([
            f"{f1} <-> {f2}: {corr:.3f}"
            for f1, correlations in correlation_matrix.items()
            for f2, corr in correlations.items()
            if f1 < f2 and abs(corr) > 0.3
        ])
        
        response = self.llm.generate(
            prompt=f"""Analyze these correlation patterns in a music dataset:

Top features: {', '.join(top_features)}

Significant correlations (|r| > 0.3):
{correlation_text}

Identify:
1. Strongest positive correlations and their implications
2. Unexpected negative correlations
3. Potential causal relationships
4. Features that should be combined in models

Provide specific, actionable insights.""",
            task_type="analysis",
            temperature=0.6
        )
        
        # Log the analysis
        self.logs.log_llm_call(
            session_id=session_id,
            model_id=response.get('model', 'unknown'),
            provider=response.get('provider', 'unknown'),
            prompt=f"Correlation analysis for {top_features}",
            response=response.get('content', ''),
            tokens_used=response.get('tokens'),
            metadata={'action': 'pattern_analysis'}
        )
        
        # Store insight
        self.vector.add_insight(
            session_id=session_id,
            insight_type="correlation_analysis",
            title="LLM Council Correlation Analysis",
            description=response.get('content', ''),
            supporting_data={
                'correlations_analyzed': len(correlation_matrix),
                'top_features': top_features
            },
            confidence=0.8
        )
        
        return {
            'analysis': response.get('content', ''),
            'model': response.get('model'),
            'tokens': response.get('tokens')
        }
    
    def suggest_next_steps(
        self,
        session_id: str,
        current_analysis: Dict[str, Any],
        results_so_far: Dict[str, Any]
    ) -> List[str]:
        """
        Get suggestions for next analysis steps.
        
        Args:
            session_id: Session identifier
            current_analysis: Current analysis state
            results_so_far: Results obtained so far
        
        Returns:
            List of suggested next steps
        """
        # Get relevant past suggestions
        past = self.vector.search(
            query="analysis recommendations next steps",
            collection_name="hypotheses",
            n_results=2,
            filter_session=session_id
        )
        
        response = self.llm.generate(
            prompt=f"""Based on the current analysis state and results, suggest 5 specific next steps:

Current analysis: {current_analysis.get('stage', 'unknown')}
Results so far: {results_so_far}

Past suggestions: {[p.get('content', '') for p in past]}

Provide concrete, actionable recommendations.""",
            task_type="reasoning",
            temperature=0.6
        )
        
        return response.get('content', '').split('\n')[:5]
    
    def _build_context_prompt(
        self,
        dataset_summary: Dict[str, Any],
        data_context: str,
        similar_past: List[Dict[str, Any]]
    ) -> str:
        """Build a comprehensive context prompt for the council."""
        context = f"""Dataset Summary:
- Rows: {dataset_summary.get('rows', 'Unknown')}
- Columns: {dataset_summary.get('columns', 'Unknown')}
- Numeric features: {', '.join(dataset_summary.get('numeric_columns', [])[:10])}
- Missing data: {dataset_summary.get('missing_percentage', 0)}%

Data Context:
{data_context}
"""
        
        if similar_past:
            context += f"\nSimilar past analyses:\n"
            for i, past in enumerate(similar_past, 1):
                context += f"{i}. {past.get('content', '')[:200]}...\n"
        
        return context
    
    def _format_responses(self, responses: Dict[str, Dict]) -> str:
        """Format multiple model responses for synthesis."""
        formatted = []
        for task_type, response in responses.items():
            content = response.get('content', '')
            model = response.get('model', 'unknown')
            formatted.append(f"### {task_type.upper()} Perspective ({model}) ###\n{content}")
        return "\n\n".join(formatted)
    
    def _parse_synthesis(
        self,
        synthesis_response: Dict[str, Any],
        models_used: List[str]
    ) -> List[Hypothesis]:
        """Parse synthesis response into Hypothesis objects."""
        content = synthesis_response.get('content', '')
        
        # Simple parsing - extract hypotheses from response
        hypotheses = []
        
        # Look for numbered hypotheses or bullet points
        lines = content.split('\n')
        current_hypothesis = None
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Detect hypothesis statements
            if line.startswith(('1.', '2.', '3.', '4.', '5.', '-', '•', '*')):
                if current_hypothesis:
                    hypotheses.append(current_hypothesis)
                
                # Extract statement (remove numbering)
                statement = line.split('.', 1)[-1].strip().lstrip('-•* ')
                current_hypothesis = Hypothesis(
                    statement=statement,
                    supporting_evidence=[],
                    opposing_evidence=[],
                    confidence=0.7,
                    model_source=', '.join(set(models_used)),
                    created_at=datetime.now().isoformat()
                )
            elif current_hypothesis and (line.startswith('Evidence:') or 
                                          line.startswith('Supporting:')):
                evidence = line.split(':', 1)[-1].strip()
                current_hypothesis.supporting_evidence.append(evidence)
        
        # Add last hypothesis
        if current_hypothesis:
            hypotheses.append(current_hypothesis)
        
        # If parsing failed, create a single hypothesis from content
        if not hypotheses:
            hypotheses.append(Hypothesis(
                statement=content[:500],
                supporting_evidence=["Analysis from LLM council"],
                opposing_evidence=[],
                confidence=0.7,
                model_source=', '.join(set(models_used)),
                created_at=datetime.now().isoformat()
            ))
        
        return hypotheses
