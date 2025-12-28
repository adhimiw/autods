"""
REST API Views for DIGISF'26 Agent

This module provides Django REST Framework views for the agent API.
It handles all HTTP requests for chat, document upload, and session management.

Author: DIGISF'26 Proof of Concept
"""

import os
import uuid
import json
import asyncio
from typing import Dict, Any
from django.http import JsonResponse, FileResponse
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
import logging

from agent_core.agent_loop import AgentManager
from agent_core.token_tracker import TokenCalculator

logger = logging.getLogger(__name__)

# Global agent manager instance
agent_manager = AgentManager()


class SessionView(View):
    """
    Handle session creation and management.

    Endpoints:
    - POST /api/session/ - Create new session
    - GET /api/session/{id}/ - Get session info
    - DELETE /api/session/{id}/ - End session
    """

    @method_decorator(csrf_exempt)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)

    def post(self, request) -> JsonResponse:
        """
        Create a new agent session.

        Request body:
        {
            "api_key": "mistral-api-key"
        }

        Returns:
        {
            "status": "success",
            "session_id": "uuid"
        }
        """
        try:
            data = json.loads(request.body)
            api_key = data.get('api_key')

            if not api_key:
                return JsonResponse({
                    'status': 'error',
                    'message': 'API key is required'
                }, status=400)

            result = asyncio.run(agent_manager.create_session(api_key))

            return JsonResponse(result, status=201 if result['status'] == 'success' else 400)

        except json.JSONDecodeError:
            return JsonResponse({
                'status': 'error',
                'message': 'Invalid JSON body'
            }, status=400)
        except Exception as e:
            logger.error(f"Session creation error: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            }, status=500)

    def get(self, request, session_id: str) -> JsonResponse:
        """Get session information."""
        agent = agent_manager.get_agent(session_id)

        if not agent:
            return JsonResponse({
                'status': 'error',
                'message': 'Session not found'
            }, status=404)

        session_info = asyncio.run(agent.get_session_info())

        return JsonResponse({
            'status': 'success',
            'session': session_info
        })

    def delete(self, request, session_id: str) -> JsonResponse:
        """End a session."""
        result = asyncio.run(agent_manager.end_session(session_id))

        return JsonResponse(result)


class ChatView(View):
    """
    Handle chat interactions with the agent.

    Endpoints:
    - POST /api/chat/{session_id}/ - Send a message
    """

    @method_decorator(csrf_exempt)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)

    def post(self, request, session_id: str) -> JsonResponse:
        """
        Process a chat message.

        Request body:
        {
            "message": "Analyze the uploaded data",
            "return_steps": false
        }

        Returns:
        {
            "status": "success",
            "response": "Analysis results...",
            "code_executed": "python code...",
            "token_usage": {...}
        }
        """
        agent = agent_manager.get_agent(session_id)

        if not agent:
            return JsonResponse({
                'status': 'error',
                'message': 'Session not found'
            }, status=404)

        try:
            data = json.loads(request.body)
            message = data.get('message', '')
            return_steps = data.get('return_steps', False)

            if not message:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Message is required'
                }, status=400)

            result = asyncio.run(agent.query(message, return_steps))

            return JsonResponse(result)

        except json.JSONDecodeError:
            return JsonResponse({
                'status': 'error',
                'message': 'Invalid JSON body'
            }, status=400)
        except Exception as e:
            logger.error(f"Chat error: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            }, status=500)


class DocumentView(View):
    """
    Handle document upload and management.

    Endpoints:
    - POST /api/documents/{session_id}/ - Upload a document
    - GET /api/documents/{session_id}/ - List documents
    - DELETE /api/documents/{session_id}/{doc_id}/ - Delete document
    """

    @method_decorator(csrf_exempt)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)

    def post(self, request, session_id: str) -> JsonResponse:
        """
        Upload and index a document.

        Multipart form data:
        - file: The file to upload
        - title: Optional title
        - file_type: Type of file (csv, json, txt, etc.)
        """
        agent = agent_manager.get_agent(session_id)

        if not agent:
            return JsonResponse({
                'status': 'error',
                'message': 'Session not found'
            }, status=404)

        try:
            uploaded_file = request.FILES.get('file')
            title = request.POST.get('title')
            file_type = request.POST.get('file_type', 'txt')

            if not uploaded_file:
                return JsonResponse({
                    'status': 'error',
                    'message': 'No file provided'
                }, status=400)

            # Save uploaded file temporarily
            temp_path = f"/tmp/{uuid.uuid4()}_{uploaded_file.name}"
            with open(temp_path, 'wb') as f:
                for chunk in uploaded_file.chunks():
                    f.write(chunk)

            # Upload to agent
            result = asyncio.run(agent.upload_document(
                file_path=temp_path,
                file_type=file_type,
                title=title or uploaded_file.name
            ))

            # Clean up temp file
            try:
                os.remove(temp_path)
            except:
                pass

            return JsonResponse(result)

        except Exception as e:
            logger.error(f"Document upload error: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            }, status=500)

    def get(self, request, session_id: str) -> JsonResponse:
        """List indexed documents."""
        agent = agent_manager.get_agent(session_id)

        if not agent:
            return JsonResponse({
                'status': 'error',
                'message': 'Session not found'
            }, status=404)

        documents = agent.chroma_manager.list_documents()
        stats = agent.chroma_manager.get_collection_stats()

        return JsonResponse({
            'status': 'success',
            'documents': documents,
            'stats': stats
        })


class TokenAnalysisView(View):
    """
    Handle token usage analysis and visualization.

    Endpoints:
    - GET /api/tokens/{session_id}/ - Get token usage for session
    """

    @method_decorator(csrf_exempt)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)

    def get(self, request, session_id: str) -> JsonResponse:
        """Get token usage analysis."""
        agent = agent_manager.get_agent(session_id)

        if not agent:
            return JsonResponse({
                'status': 'error',
                'message': 'Session not found'
            }, status=404)

        # This would need to be stored persistently in production
        return JsonResponse({
            'status': 'error',
            'message': 'Token history not persisted in this demo'
        })


class HealthView(View):
    """
    Health check endpoint.

    GET /api/health/ - Returns system health status
    """

    def get(self, request) -> JsonResponse:
        """Check system health."""
        return JsonResponse({
            'status': 'healthy',
            'version': '1.0.0',
            'timestamp': str(__import__('datetime').datetime.now())
        })


class ModelsView(View):
    """
    Available models information.

    GET /api/models/ - Returns available Mistral models
    """

    def get(self, request) -> JsonResponse:
        """Get available models."""
        return JsonResponse({
            'status': 'success',
            'models': [
                {
                    'id': 'mistral-small-latest',
                    'name': 'Mistral Small',
                    'description': 'Fast and efficient for simple tasks'
                },
                {
                    'id': 'mistral-medium-latest',
                    'name': 'Mistral Medium',
                    'description': 'Balanced performance for most tasks'
                },
                {
                    'id': 'mistral-large-latest',
                    'name': 'Mistral Large',
                    'description': 'Most capable model for complex reasoning'
                }
            ]
        })
