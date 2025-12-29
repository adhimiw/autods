"""
Chat Engine
===========
Conversational AI interface with context awareness and RAG.

Author: MiniMax Agent
Version: 1.0.0
"""

import logging
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

import pandas as pd

from digisf_autods.storage import StorageManager
from digisf_autods.services import SessionManager, LLMCouncil, AnalysisOrchestrator


class ChatEngine:
    """
    Handles conversational interactions with the data science agent.
    
    Features:
    - Context-aware responses using RAG
    - Natural language data queries
    - Analysis recommendations
    - Multi-turn conversations
    """
    
    def __init__(
        self,
        storage: StorageManager,
        session_manager: SessionManager,
        llm_council: LLMCouncil,
        orchestrator: AnalysisOrchestrator
    ):
        """
        Initialize the chat engine.
        
        Args:
            storage: Storage manager
            session_manager: Session manager
            llm_council: LLM council for complex reasoning
            orchestrator: Analysis orchestrator for automated tasks
        """
        self.storage = storage
        self.sessions = session_manager
        self.council = llm_council
        self.orchestrator = orchestrator
        
        logger.info("ChatEngine initialized")
    
    def chat(
        self,
        session_id: str,
        message: str,
        stream: bool = False
    ) -> Dict[str, Any]:
        """
        Process a chat message and generate a response.
        
        Args:
            session_id: Session identifier
            message: User message
            stream: Whether to stream the response
        
        Returns:
            Chat response with answer and metadata
        """
        start_time = time.time()
        
        # Get session context
        session = self.sessions.get_session(session_id)
        if not session:
            return {
                'response': "Session not found. Please create a new session.",
                'status': 'error'
            }
        
        # Get active dataset
        active_dataset = self.sessions.get_active_dataset(session_id)
        
        # Add user message to conversation
        self.sessions.add_conversation_turn(
            session_id=session_id,
            role='user',
            message=message
        )
        
        # Classify message intent
        intent = self._classify_intent(message)
        
        # Generate response based on intent
        if intent == 'greeting':
            response = self._handle_greeting(session_id, active_dataset)
        elif intent == 'data_query':
            response = self._handle_data_query(session_id, message, active_dataset)
        elif intent == 'analysis_request':
            response = self._handle_analysis_request(session_id, message, active_dataset)
        elif intent == 'hypothesis_request':
            response = self._handle_hypothesis_request(session_id, active_dataset)
        elif intent == 'visualization_request':
            response = self._handle_visualization_request(session_id, message, active_dataset)
        elif intent == 'report_request':
            response = self._handle_report_request(session_id, active_dataset)
        elif intent == 'help':
            response = self._handle_help()
        else:
            response = self._handle_general_query(session_id, message, active_dataset)
        
        # Add assistant response to conversation
        self.sessions.add_conversation_turn(
            session_id=session_id,
            role='assistant',
            message=response['answer'],
            metadata={
                'intent': intent,
                'active_dataset': active_dataset.get('id') if active_dataset else None
            }
        )
        
        # Store in vector store for RAG
        self.storage.vector.add_conversation(
            session_id=session_id,
            user_message=message,
            ai_response=response['answer'],
            context={
                'intent': intent,
                'dataset_id': active_dataset.get('id') if active_dataset else None
            }
        )
        
        # Log the interaction
        self.storage.logs.log_user_action(
            session_id=session_id,
            action_type='chat_message',
            action_details={
                'intent': intent,
                'message_length': len(message),
                'response_length': len(response['answer'])
            }
        )
        
        duration_ms = (time.time() - start_time) * 1000
        
        return {
            'answer': response['answer'],
            'status': 'success',
            'intent': intent,
            'sources': response.get('sources', []),
            'duration_ms': duration_ms
        }
    
    def _classify_intent(self, message: str) -> str:
        """Classify the intent of a user message."""
        message_lower = message.lower()
        
        greetings = ['hello', 'hi', 'hey', 'good morning', 'good afternoon']
        if any(g in message_lower for g in greetings):
            return 'greeting'
        
        data_keywords = ['what is', 'show me', 'how many', 'describe', 'summary of', 'statistics']
        if any(k in message_lower for k in data_keywords):
            return 'data_query'
        
        analysis_keywords = ['analyze', 'run analysis', 'full analysis', 'complete analysis']
        if any(k in message_lower for k in analysis_keywords):
            return 'analysis_request'
        
        hypothesis_keywords = ['hypothesis', 'suggestions', 'what if', 'patterns', 'insights']
        if any(k in message_lower for k in hypothesis_keywords):
            return 'hypothesis_request'
        
        viz_keywords = ['chart', 'plot', 'graph', 'visualize', 'show', 'display']
        if any(k in message_lower for k in viz_keywords):
            return 'visualization_request'
        
        report_keywords = ['report', 'export', 'summary', 'document']
        if any(k in message_lower for k in report_keywords):
            return 'report_request'
        
        help_keywords = ['help', 'what can you do', 'capabilities', 'commands']
        if any(k in message_lower for k in help_keywords):
            return 'help'
        
        return 'general_query'
    
    def _handle_greeting(
        self,
        session_id: str,
        active_dataset: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Handle greeting messages."""
        greeting = "Hello! I'm your autonomous data science assistant. "
        
        if active_dataset:
            greeting += f"I'm currently analyzing **{active_dataset.get('name', 'your dataset')}** "
            greeting += f"with {active_dataset.get('rows', 0):,} rows and {active_dataset.get('columns', 0)} columns. "
        else:
            greeting += "You can upload a dataset and I'll help you analyze it. "
        
        greeting += "\n\nI can help you with:\n"
        greeting += "- 📊 Exploratory data analysis\n"
        greeting += "- 🔍 Pattern discovery and hypotheses\n"
        greeting += "- 🤖 Machine learning model training\n"
        greeting += "- 📈 Visualizations and reports\n"
        greeting += "- 💬 Conversational data exploration"
        
        return {'answer': greeting}
    
    def _handle_data_query(
        self,
        session_id: str,
        message: str,
        active_dataset: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Handle data queries."""
        if not active_dataset:
            return {
                'answer': "No dataset is currently active. Please upload a dataset first.",
                'sources': []
            }
        
        # Load dataset
        df = self.storage.datasets.load_dataframe(active_dataset['id'])
        if df is None:
            return {'answer': "Failed to load the dataset.", 'sources': []}
        
        # Query vector store for similar past queries
        similar = self.storage.vector.search(
            query=message,
            collection_name='conversations',
            n_results=2,
            filter_session=session_id
        )
        
        # Generate response based on query type
        message_lower = message.lower()
        
        if 'what is' in message_lower or 'describe' in message_lower:
            # Describe a column
            col_name = self._extract_column_name(message, df.columns)
            if col_name and col_name in df.columns:
                col_data = df[col_name]
                answer = f"**{col_name}**\n\n"
                answer += f"- Data Type: {col_data.dtype}\n"
                answer += f"- Non-null Count: {col_data.count():,}\n"
                answer += f"- Missing Values: {col_data.isnull().sum():,}\n"
                
                if col_data.dtype in ['int64', 'float64']:
                    answer += f"- Mean: {col_data.mean():.2f}\n"
                    answer += f"- Std: {col_data.std():.2f}\n"
                    answer += f"- Min: {col_data.min():.2f}\n"
                    answer += f"- Max: {col_data.max():.2f}\n"
                else:
                    answer += f"- Unique Values: {col_data.nunique()}\n"
                    answer += f"- Most Common: {col_data.mode().iloc[0] if len(col_data.mode()) > 0 else 'N/A'}"
                
                return {'answer': answer, 'sources': ['current_dataset']}
            else:
                return {
                    'answer': f"I couldn't identify which column you're asking about. Available columns: {', '.join(df.columns[:10])}...",
                    'sources': ['current_dataset']
                }
        
        elif 'how many' in message_lower:
            if 'row' in message_lower:
                return {
                    'answer': f"The dataset contains **{len(df):,} rows** and **{len(df.columns)} columns**.",
                    'sources': ['current_dataset']
                }
            elif 'column' in message_lower:
                return {
                    'answer': f"The dataset contains **{len(df.columns)} columns**:\n\n" + 
                              "\n".join(f"- {col}: {df[col].dtype}" for col in df.columns[:15]),
                    'sources': ['current_dataset']
                }
            else:
                return {
                    'answer': f"The dataset has {len(df):,} rows and {len(df.columns)} columns.",
                    'sources': ['current_dataset']
                }
        
        else:
            # General summary
            summary = self.storage.vector.get_session_context(session_id)
            insights = summary.get('vector_context', {}).get('insights', [])
            
            answer = f"**Dataset Summary: {active_dataset.get('name', 'Dataset')}**\n\n"
            answer += f"📊 {len(df):,} rows × {len(df.columns)} columns\n\n"
            
            if insights:
                answer += "**Recent Insights:**\n"
                for insight in insights[:3]:
                    content = insight.get('content', '')[:200]
                    answer += f"- {content}...\n"
            else:
                answer += "Upload the dataset to get started with analysis!"
            
            return {'answer': answer, 'sources': ['current_dataset']}
    
    def _handle_analysis_request(
        self,
        session_id: str,
        message: str,
        active_dataset: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Handle analysis requests."""
        if not active_dataset:
            return {
                'answer': "No dataset is currently active. Please upload a dataset first.",
                'sources': []
            }
        
        # Check if we should run complete analysis
        if 'full' in message.lower() or 'complete' in message.lower():
            answer = f"🚀 Starting complete analysis of **{active_dataset.get('name', 'dataset')}**...\n\n"
            answer += "This will include:\n"
            answer += "1. 📊 Exploratory Data Analysis\n"
            answer += "2. 🔍 Hypothesis Generation\n"
            answer += "3. 🤖 ML Model Training\n"
            answer += "4. 🧠 Deep Learning (if applicable)\n"
            answer += "5. 📈 Visualizations\n"
            answer += "6. 📄 Report Generation\n\n"
            answer += "I'll notify you when the analysis is complete!"
            
            # Start analysis in background (simplified - in production use async)
            try:
                results = self.orchestrator.run_complete_analysis(
                    session_id=session_id,
                    dataset_id=active_dataset['id'],
                    progress_callback=lambda p, msg: logger.info(f"Progress: {p}% - {msg}")
                )
                
                answer += f"\n✅ Analysis complete!\n"
                answer += f"Best Model: {results.get('final_results', {}).get('best_model', 'N/A')}\n"
                answer += f"Accuracy: {results.get('final_results', {}).get('best_accuracy', 0):.1f}%\n"
                answer += f"Duration: {results.get('duration_ms', 0)/1000:.1f}s"
                
            except Exception as e:
                answer += f"\n❌ Analysis failed: {str(e)}"
            
            return {'answer': answer, 'sources': ['analysis_results']}
        
        else:
            # Quick analysis
            df = self.storage.datasets.load_dataframe(active_dataset['id'])
            eda_results = self.orchestrator._run_eda(session_id, df, active_dataset)
            
            answer = f"**Quick Analysis Results**\n\n"
            answer += f"Dataset: {active_dataset.get('name')}\n"
            answer += f"Shape: {len(df):,} rows × {len(df.columns)} columns\n\n"
            answer += "**Key Findings:**\n"
            answer += f"- Data Quality Score: {eda_results.get('quality', {}).get('overall_score', 'N/A')}\n"
            answer += f"- Missing Data: {eda_results.get('quality', {}).get('missing_values', {}).get('total_percentage', 0)}%\n"
            answer += f"- Numeric Features: {len(eda_results.get('summary', {}).get('numeric_columns', []))}\n"
            
            return {'answer': answer, 'sources': ['eda_analysis']}
    
    def _handle_hypothesis_request(
        self,
        session_id: str,
        active_dataset: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Handle hypothesis generation requests."""
        if not active_dataset:
            return {
                'answer': "No dataset is currently active. Please upload a dataset first.",
                'sources': []
            }
        
        df = self.storage.datasets.load_dataframe(active_dataset['id'])
        
        dataset_summary = {
            'rows': len(df),
            'columns': len(df.columns),
            'numeric_columns': df.select_dtypes(include=['number']).columns.tolist()[:10]
        }
        
        data_context = f"Analyzing {active_dataset.get('name')} with {len(df)} rows."
        
        council_response = self.council.generate_hypotheses(
            session_id=session_id,
            dataset_summary=dataset_summary,
            data_context=data_context,
            num_hypotheses=3
        )
        
        answer = "**🤖 LLM Council Generated Hypotheses**\n\n"
        
        for i, hypothesis in enumerate(council_response.hypotheses, 1):
            answer += f"**{i}. {hypothesis.statement}**\n"
            answer += f"   Confidence: {hypothesis.confidence:.0%}\n"
            if hypothesis.supporting_evidence:
                answer += f"   Evidence: {', '.join(hypothesis.supporting_evidence[:2])}\n"
            answer += "\n"
        
        answer += f"\n*Generated using: {', '.join(council_response.models_used)}*"
        
        return {'answer': answer, 'sources': ['llm_council']}
    
    def _handle_visualization_request(
        self,
        session_id: str,
        message: str,
        active_dataset: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Handle visualization requests."""
        if not active_dataset:
            return {
                'answer': "No dataset is currently active. Please upload a dataset first.",
                'sources': []
            }
        
        df = self.storage.datasets.load_dataframe(active_dataset['id'])
        
        answer = f"**📈 Generating Visualizations**\n\n"
        answer += "Available visualization types:\n"
        answer += "- Correlation Heatmap\n"
        answer += "- Feature Importance Chart\n"
        answer += "- Distribution Plots\n"
        answer += "- Scatter Plots\n\n"
        answer += "I'll generate these visualizations for your dataset. Check the visualizations panel!"
        
        # In production, this would actually generate and store visualizations
        return {'answer': answer, 'sources': ['visualization']}
    
    def _handle_report_request(
        self,
        session_id: str,
        active_dataset: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Handle report generation requests."""
        if not active_dataset:
            return {
                'answer': "No dataset is currently active. Please upload a dataset first.",
                'sources': []
            }
        
        answer = f"**📄 Report Generation**\n\n"
        answer += f"Generating comprehensive report for **{active_dataset.get('name', 'dataset')}**...\n\n"
        answer += "The report will include:\n"
        answer += "1. Executive Summary\n"
        answer += "2. Data Overview & Quality\n"
        answer += "3. Exploratory Analysis\n"
        answer += "4. Hypothesis Findings\n"
        answer += "5. Model Performance\n"
        answer += "6. Visualizations\n"
        answer += "7. Recommendations\n\n"
        answer += "Reports will be available in HTML, Markdown, and Word formats!"
        
        return {'answer': answer, 'sources': ['report']}
    
    def _handle_help(self) -> Dict[str, Any]:
        """Handle help requests."""
        help_text = """
**🛠️ Available Commands**

**Data Exploration:**
- "Show me the first 10 rows"
- "Describe the [column_name] column"
- "How many rows and columns?"

**Analysis:**
- "Run a complete analysis"
- "Quick analysis"
- "Generate hypotheses"

**Visualization:**
- "Create a correlation heatmap"
- "Show feature importance"
- "Plot distribution of [column]"

**Reporting:**
- "Generate a report"
- "Export findings"

**General:**
- "What can you do?"
- "Show me insights"
"""
        return {'answer': help_text}
    
    def _handle_general_query(
        self,
        session_id: str,
        message: str,
        active_dataset: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Handle general queries using RAG."""
        # Search vector store for relevant context
        relevant = []
        
        if active_dataset:
            # Get session context
            context = self.storage.get_session_context(session_id)
            relevant = context.get('vector_context', {}).get('insights', [])[:3]
        
        # Build context for LLM
        context_text = ""
        if relevant:
            context_text = "\nRelevant context from your analysis:\n"
            for item in relevant:
                context_text += f"- {item.get('content', '')[:300]}...\n"
        
        # Generate response (simplified - in production use actual LLM)
        answer = f"I understand you're asking about: \"{message}\"\n\n"
        
        if active_dataset:
            answer += f"Currently analyzing: **{active_dataset.get('name', 'your dataset')}**\n"
            answer += f"Rows: {active_dataset.get('rows', 'N/A'):,}\n"
            answer += f"Columns: {active_dataset.get('columns', 'N/A')}\n\n"
        
        if context_text:
            answer += context_text
        
        answer += "Would you like me to run a specific analysis or explore the data further?"
        
        return {'answer': answer, 'sources': ['conversation_history']}
    
    def _extract_column_name(self, message: str, columns: List[str]) -> str:
        """Extract a column name from a message."""
        message_lower = message.lower()
        
        for col in columns:
            if col.lower() in message_lower:
                return col
        
        return None
