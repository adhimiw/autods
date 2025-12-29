#!/usr/bin/env python3
"""
Multi-Model LLM Test with Mistral and Qwen
==========================================
Tests the multi-model LLM manager routing between different providers.

Author: MiniMax Agent
Version: 1.0.0
"""

import sys
import time
from pathlib import Path

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent))

from config import load_settings


def print_header(title: str):
    """Print a formatted header."""
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)


def print_section(title: str):
    """Print a section header."""
    print(f"\n{'─' * 60}")
    print(f"  {title}")
    print(f"{'─' * 60}")


def test_multi_model_status():
    """Test multi-model manager status."""
    print_section("Multi-Model Manager Status")
    
    try:
        from digisf_autods.utils.multi_model import MultiModelManager
        
        manager = MultiModelManager()
        status = manager.get_status()
        
        print(f"\n  ✓ Multi-Model Manager Initialized")
        print(f"\n  Status: {'Enabled' if status['enabled'] else 'Disabled'}")
        print(f"  Routing Strategy: {status['routing_strategy']}")
        print(f"  Total Models: {len(status['models'])}")
        print(f"  Total Requests: {status['total_requests']}")
        
        print(f"\n  Models Configured:")
        for model_id, model_info in status['models'].items():
            client_status = "✓ Connected" if model_info['client_initialized'] else "✗ Not Connected"
            print(f"\n    {model_id.upper()}:")
            print(f"      - Name: {model_info['config']['name']}")
            print(f"      - Provider: {model_info['config']['provider']}")
            print(f"      - Strengths: {', '.join(model_info['config']['strengths'])}")
            print(f"      - Status: {client_status}")
            print(f"      - Usage Count: {model_info['usage_count']}")
        
        return manager, status
        
    except Exception as e:
        print(f"  ✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return None, None


def test_model_generation(manager):
    """Test text generation with available models."""
    print_section("Testing Model Generation")
    
    if not manager:
        print("  Skipping - no manager available")
        return
    
    # Test prompt
    prompt = "Explain the relationship between danceability and music popularity in 2 sentences."
    
    print(f"\n  Prompt: {prompt}")
    print()
    
    # Test with auto-routing
    print("  Testing AUTO routing...")
    result = manager.generate(prompt, task_type="analysis")
    
    if result['status'] == 'success':
        print(f"\n  ✓ Response generated:")
        print(f"    Model: {result['model']} ({result['model_name']})")
        print(f"    Provider: {result['provider']}")
        print(f"    Response: {result['content'][:200]}...")
        print(f"    Tokens: {result['tokens']}")
    else:
        print(f"  ✗ Generation failed: {result.get('error', 'Unknown error')}")
    
    return result


def test_coding_task(manager):
    """Test coding-specific task."""
    print_section("Testing Coding Task")
    
    if not manager:
        print("  Skipping - no manager available")
        return
    
    prompt = """Write a Python function that calculates the correlation between two lists of numbers.
Return the Pearson correlation coefficient.
Keep it under 10 lines."""
    
    print(f"\n  Task: Coding (function implementation)")
    print()
    
    # Use auto-routing (should prefer Qwen for coding)
    result = manager.generate(prompt, task_type="coding")
    
    if result['status'] == 'success':
        print(f"  ✓ Code generated using: {result['model']}")
        print(f"\n  Code:")
        print(f"  {'─' * 60}")
        for line in result['content'].split('\n')[:15]:
            print(f"    {line}")
        print(f"  {'─' * 60}")
    else:
        print(f"  ✗ Failed: {result.get('error')}")
    
    return result


def test_structured_output(manager):
    """Test structured JSON output."""
    print_section("Testing Structured Output")
    
    if not manager:
        print("  Skipping - no manager available")
        return
    
    prompt = """Analyze the Spotify dataset features and provide insights about:
1. Most important feature for popularity
2. Average danceability
3. Recommended tempo range

Respond with JSON."""
    
    schema = {
        "type": "object",
        "properties": {
            "most_important_feature": {"type": "string"},
            "average_danceability": {"type": "number"},
            "recommended_tempo_range": {"type": "string"},
            "confidence": {"type": "number"}
        }
    }
    
    print(f"\n  Task: Structured analysis (JSON output)")
    print()
    
    result = manager.generate_structured(prompt, schema, task_type="analysis")
    
    if result['status'] == 'success':
        print(f"  ✓ Structured response generated")
        print(f"    Model: {result['model']}")
        print(f"\n  Parsed JSON:")
        print(f"  {'─' * 60}")
        print(f"    {json.dumps(result.get('parsed', {}), indent=4)}")
        print(f"  {'─' * 60}")
    else:
        print(f"  ✗ Failed: {result.get('error')}")
    
    return result


def test_comparison(manager):
    """Compare responses from multiple models."""
    print_section("Testing Model Comparison")
    
    if not manager or len(manager.clients) < 2:
        print("  Skipping - need at least 2 connected models")
        return
    
    prompt = "What is the key to making a popular song? Give one sentence."
    
    print(f"\n  Comparing responses from multiple models")
    print(f"  Prompt: {prompt}")
    print()
    
    result = manager.compare_models(prompt)
    
    if result['status'] == 'success':
        print(f"  ✓ Received {len(result['responses'])} responses")
        
        for model_id, response in result['responses'].items():
            if response['status'] == 'success':
                print(f"\n    {model_id.upper()}:")
                print(f"      - Content: {response['content'][:100]}...")
                print(f"      - Tokens: {response['tokens'].get('total', 'N/A')}")
            else:
                print(f"\n    {model_id.upper()}: ✗ {response.get('error', 'Failed')}")
    else:
        print(f"  ✗ Comparison failed")
    
    return result


def test_analysis_workflow(manager):
    """Test complete analysis workflow with multi-model."""
    print_section("Testing Complete Analysis Workflow")
    
    if not manager:
        print("  Skipping - no manager available")
        return
    
    print("\n  Running multi-step analysis workflow...")
    
    workflow_results = {}
    
    # Step 1: Data understanding (prefer Qwen for structured analysis)
    print("\n  Step 1: Understanding data structure...")
    prompt1 = "Describe the key features in a music dataset including: track_id, popularity, danceability, energy, tempo."
    result1 = manager.generate(prompt1, task_type="analysis", model_id="qwen")
    workflow_results['data_understanding'] = result1
    print(f"    ✓ Model: {result1.get('model', 'N/A')}")
    
    # Step 2: Feature importance (general analysis)
    print("\n  Step 2: Analyzing feature importance...")
    prompt2 = "Which audio features most influence song popularity? List top 3 with brief explanation."
    result2 = manager.generate(prompt2, task_type="reasoning")
    workflow_results['feature_importance'] = result2
    print(f"    ✓ Model: {result2.get('model', 'N/A')}")
    
    # Step 3: Recommendations (general)
    print("\n  Step 3: Generating recommendations...")
    prompt3 = "Give 3 data-driven recommendations to increase song popularity."
    result3 = manager.generate(prompt3, task_type="general")
    workflow_results['recommendations'] = result3
    print(f"    ✓ Model: {result3.get('model', 'N/A')}")
    
    # Summary
    print(f"\n  ✓ Workflow Complete")
    print(f"  Models Used:")
    used_models = set()
    for step_result in workflow_results.values():
        if step_result.get('status') == 'success':
            used_models.add(step_result.get('model', 'unknown'))
    
    for model in used_models:
        print(f"    - {model}")
    
    return workflow_results


def main():
    """Run all multi-model tests."""
    print_header("MULTI-MODEL LLM TEST SUITE")
    print(f"Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    start_time = time.time()
    
    # Test 1: Status check
    manager, status = test_multi_model_status()
    
    if not manager or not status['enabled']:
        print("\n" + "=" * 80)
        print("  ⚠️  WARNING: Multi-Model Manager Not Fully Configured")
        print("=" * 80)
        print("\n  To enable multi-model support:")
        print("  1. Configure API keys in environment variables:")
        print("     - OPENAI_API_KEY (for Qwen via Baseten)")
        print("     - MISTRAL_API_KEY (for Mistral)")
        print("\n  2. Update config/settings.yaml to enable multi_model")
        print("\n  3. Run this test again")
        print("\n  Continuing with limited functionality tests...")
    
    # Test 2: Basic generation
    test_model_generation(manager)
    
    # Test 3: Coding task
    test_coding_task(manager)
    
    # Test 4: Structured output
    test_structured_output(manager)
    
    # Test 5: Model comparison
    test_comparison(manager)
    
    # Test 6: Complete workflow
    test_analysis_workflow(manager)
    
    # Summary
    total_time = time.time() - start_time
    
    print_header("TEST SUMMARY")
    print(f"\n  ⏱️  Total Execution Time: {total_time:.2f} seconds")
    print(f"  📊 Multi-Model Status: {'✓ Enabled' if status and status['enabled'] else '⚠️ Limited'}")
    print(f"  🤖 Models Available: {len(status.get('models', {})) if status else 0}")
    print(f"  🔄 Routing Strategy: {status.get('routing_strategy', 'N/A') if status else 'N/A'}")
    
    print("\n  ✓ Multi-model LLM tests completed!")
    
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
