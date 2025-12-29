#!/usr/bin/env python3
"""
Test script for DIGISF-AutoDS with Baseten API (Qwen model).
"""

import os
import sys

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

from digisf_autods.agents import PlannerAgent


def test_planner_agent():
    """Test the PlannerAgent with the Baseten API."""
    print("="*60)
    print("Testing DIGISF-AutoDS with Baseten API")
    print("="*60)

    # Get configuration
    api_key = os.getenv('OPENAI_API_KEY')
    base_url = os.getenv('BASETEN_BASE_URL', 'https://inference.baseten.co/v1')
    model = os.getenv('DEFAULT_MODEL', 'Qwen/Qwen3-Coder-480B-A35B-Instruct')

    print(f"\nConfiguration:")
    print(f"  API Key: {api_key[:10]}...")
    print(f"  Base URL: {base_url}")
    print(f"  Model: {model}")
    print()

    # Initialize the agent
    print("Initializing PlannerAgent...")
    agent = PlannerAgent(
        model_id=model,
        verbose=True
    )
    print("✅ Agent initialized successfully!")
    print()

    # Test with a simple query
    test_query = "Analyze the customer churn dataset and build a prediction model"

    print("="*60)
    print(f"Test Query: {test_query}")
    print("="*60)
    print()

    # Run the agent
    response = agent.run(test_query)

    print("\n" + "="*60)
    print("RESPONSE SUMMARY")
    print("="*60)
    print(f"Status: {response['status']}")
    print(f"Plan ID: {response['plan_id']}")
    print(f"Message: {response['message']}")

    if 'execution_plan' in response:
        print("\n✅ Execution plan generated successfully!")
        print(f"   Plan contains task hierarchy for: {test_query[:50]}...")

    print("\n" + "="*60)
    print("Test completed successfully!")
    print("="*60)

    return response


if __name__ == "__main__":
    try:
        test_planner_agent()
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
