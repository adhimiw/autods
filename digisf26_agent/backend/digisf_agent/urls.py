"""
URL Configuration for DIGISF'26 Agent

Author: DIGISF'26 Proof of Concept
"""

from django.urls import path, include

urlpatterns = [
    path('', include('api.urls')),
]
