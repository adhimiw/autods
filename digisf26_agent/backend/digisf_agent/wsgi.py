"""
WSGI config for DIGISF'26 Agent

Author: DIGISF'26 Proof of Concept
"""

import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'digisf_agent.settings')
application = get_wsgi_application()
