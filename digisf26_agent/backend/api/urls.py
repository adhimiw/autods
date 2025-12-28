"""
URL Configuration for DIGISF'26 Agent API

Author: DIGISF'26 Proof of Concept
"""

from django.urls import path
from .views import (
    SessionView,
    ChatView,
    DocumentView,
    TokenAnalysisView,
    HealthView,
    ModelsView
)

urlpatterns = [
    # Health and info endpoints
    path('api/health/', HealthView.as_view(), name='health'),
    path('api/models/', ModelsView.as_view(), name='models'),

    # Session management
    path('api/session/', SessionView.as_view(), name='session'),
    path('api/session/<str:session_id>/', SessionView.as_view(), name='session_detail'),

    # Chat interaction
    path('api/chat/<str:session_id>/', ChatView.as_view(), name='chat'),

    # Document management
    path('api/documents/<str:session_id>/', DocumentView.as_view(), name='documents'),
    path('api/documents/<str:session_id>/<str:doc_id>/', DocumentView.as_view(), name='document_detail'),

    # Token analysis
    path('api/tokens/<str:session_id>/', TokenAnalysisView.as_view(), name='tokens'),
]
