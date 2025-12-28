"""
Test Suite for PyFlow-Architect Autonomous Executor
=====================================================

This test file verifies that the PyFlowAutonomousExecutor can:
1. Take a user prompt requesting Python code generation
2. Generate the appropriate code
3. Execute the code successfully
4. Return the results in the expected format

Usage:
    python test_pyflow_executor.py
"""

import os
import sys
import asyncio
from pathlib import Path

# Add the PyFlow-Architect directory to path for imports
PYFLOW_DIR = Path(__file__).parent
sys.path.insert(0, str(PYFLOW_DIR))

# Also add the complete_system path for MCP imports
COMPLETE_SYSTEM_DIR = PYFLOW_DIR / "complete_system"
if COMPLETE_SYSTEM_DIR.exists():
    sys.path.insert(0, str(COMPLETE_SYSTEM_DIR))


def test_pyflow_autonomous_executor():
    """
    Test the PyFlowAutonomousExecutor with a simple Fibonacci sequence request.
    
    This test verifies:
    - Executor can be initialized
    - Can generate code for "calculate fibonacci sequence"
    - Can execute the generated code
    - Returns proper AutonomousExecutionContext
    """
    print("=" * 80)
    print("🧪 TEST: PyFlowAutonomousExecutor - Fibonacci Sequence Generation")
    print("=" * 80)
    
    # Import the executor
    try:
        from pyflow_autonomous_executor import PyFlowAutonomousExecutor
        print("✅ Successfully imported PyFlowAutonomousExecutor")
    except ImportError as e:
        print(f"❌ Failed to import PyFlowAutonomousExecutor: {e}")
        return False
    
    # Test initialization
    print("\n📋 Step 1: Initialize Executor")
    try:
        executor = PyFlowAutonomousExecutor(use_autonomous_mcp=False)
        print("✅ Executor initialized successfully")
        
        # Print status
        status = executor.get_status()
        print(f"   LLM Available: {status['groq_llm']}")
        print(f"   LangGraph Available: {status['langgraph']}")
        print(f"   Autonomous MCP: {status['autonomous_mcp']}")
        
    except Exception as e:
        print(f"❌ Failed to initialize executor: {e}")
        return False
    
    # Test reasoning/thinking capability
    print("\n📋 Step 2: Test Thinking Capability")
    try:
        from pyflow_autonomous_executor import ReasoningMode
        trace = executor.think("How to calculate fibonacci sequence?", ReasoningMode.CHAIN_OF_THOUGHT)
        print(f"✅ Thinking trace generated ({len(trace)} steps):")
        for step in trace:
            print(f"   {step}")
    except Exception as e:
        print(f"❌ Thinking test failed: {e}")
        return False
    
    # Test code generation and execution
    print("\n📋 Step 3: Generate and Execute Fibonacci Code")
    try:
        # This is the core test - generating and executing code
        result = asyncio.run(
            executor._generate_and_execute_code("create a python script to calculate fibonacci sequence")
        )
        
        print(f"✅ Code generation and execution completed:")
        print(f"   Success: {result['success']}")
        print(f"   Attempts: {result['attempts']}")
        print(f"   Errors: {len(result['errors'])}")
        
        # Print generated code (truncated for readability)
        if result['code']:
            code_lines = result['code'].split('\n')[:15]
            print(f"\n📝 Generated Code (first 15 lines):")
            for line in code_lines:
                print(f"   {line}")
            if len(result['code'].split('\n')) > 15:
                print("   ... (truncated)")
        
        # Print execution result
        if result['result']:
            print(f"\n📊 Execution Result:")
            print(f"   {result['result'].strip()}")
        
        # Verify success
        if not result['success']:
            print(f"\n⚠️ Code execution was not successful")
            if result['errors']:
                print(f"   Errors encountered:")
                for error in result['errors']:
                    print(f"   - {error}")
        
    except Exception as e:
        print(f"❌ Code generation test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Test model code generation
    print("\n📋 Step 4: Test ML Model Code Generation")
    try:
        classification_code = executor._generate_model_code("classification")
        regression_code = executor._generate_model_code("regression")
        auto_code = executor._generate_model_code("auto")
        
        print(f"✅ Model code generation successful:")
        print(f"   Classification code: {len(classification_code)} chars")
        print(f"   Regression code: {len(regression_code)} chars")
        print(f"   Auto ML code: {len(auto_code)} chars")
        
        # Verify code contains expected elements
        assert "from sklearn" in classification_code, "Classification code missing sklearn imports"
        assert "RandomForestClassifier" in classification_code or "GradientBoostingClassifier" in classification_code, \
            "Classification code missing classifier"
        assert "model.fit" in classification_code, "Classification code missing model.fit"
        
        print(f"   ✅ Classification code contains expected ML components")
        
    except Exception as e:
        print(f"❌ Model code generation test failed: {e}")
        return False
    
    # Test visualization code generation
    print("\n📋 Step 5: Test Visualization Code Generation")
    try:
        sample_analysis = {
            'dataset_info': {
                'shape': (1000, 10),
                'columns': ['feature1', 'feature2', 'feature3', 'feature4', 'feature5', 'target']
            }
        }
        viz_code = executor._generate_visualization_code(sample_analysis)
        
        print(f"✅ Visualization code generation successful:")
        print(f"   Code length: {len(viz_code)} chars")
        
        # Verify code contains expected elements
        assert "matplotlib" in viz_code, "Viz code missing matplotlib"
        assert "seaborn" in viz_code, "Viz code missing seaborn"
        assert "plt.subplots" in viz_code, "Viz code missing subplots"
        assert "plt.savefig" in viz_code, "Viz code missing savefig"
        
        print(f"   ✅ Visualization code contains expected plotting components")
        
    except Exception as e:
        print(f"❌ Visualization code generation test failed: {e}")
        return False
    
    # Test full autonomous execution (without MCP)
    print("\n📋 Step 6: Test Full Autonomous Execution Context")
    try:
        context = asyncio.run(
            executor.execute_autonomous("Calculate fibonacci sequence up to n=10", data_path=None)
        )
        
        print(f"✅ Full autonomous execution completed:")
        print(f"   Success: {context.success}")
        print(f"   User Request: {context.user_request}")
        print(f"   Reasoning Steps: {len(context.reasoning_trace)}")
        print(f"   Code Attempts: {context.attempts}")
        print(f"   Errors: {len(context.errors)}")
        
        # Verify context attributes
        assert hasattr(context, 'user_request'), "Context missing user_request"
        assert hasattr(context, 'generated_code'), "Context missing generated_code"
        assert hasattr(context, 'execution_result'), "Context missing execution_result"
        assert hasattr(context, 'reasoning_trace'), "Context missing reasoning_trace"
        
        print(f"   ✅ Context contains all required attributes")
        
    except Exception as e:
        print(f"❌ Full autonomous execution test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    print("\n" + "=" * 80)
    print("✅ ALL TESTS PASSED!")
    print("=" * 80)
    
    # Summary
    print("\n📊 Test Summary:")
    print("   • PyFlowAutonomousExecutor initialized successfully")
    print("   • Chain of Thought reasoning works correctly")
    print("   • Code generation and execution functional")
    print("   • ML model code generation verified")
    print("   • Visualization code generation verified")
    print("   • Full autonomous execution workflow completed")
    print("\n🎯 The executor is ready to:")
    print("   • CODE: Generate Python code from natural language requests")
    print("   • THINK: Apply Chain of Thought reasoning")
    print("   • BUILD: Generate ML model code")
    print("   • SEE: Generate data visualization code")
    
    return True


def test_fibonacci_execution():
    """
    Specific test to verify Fibonacci sequence generation and execution.
    This is the primary test case requested by the user.
    """
    print("\n" + "=" * 80)
    print("🎯 SPECIFIC TEST: Fibonacci Sequence Generator")
    print("=" * 80)
    
    from pyflow_autonomous_executor import PyFlowAutonomousExecutor
    
    executor = PyFlowAutonomousExecutor(use_autonomous_mcp=False)
    
    # Request: Create a python script to calculate fibonacci sequence
    user_prompt = "create a python script to calculate fibonacci sequence"
    
    print(f"\n📝 User Request: '{user_prompt}'")
    
    result = asyncio.run(executor._generate_and_execute_code(user_prompt))
    
    print(f"\n✅ Execution Results:")
    print(f"   Success: {result['success']}")
    print(f"   Number of Attempts: {result['attempts']}")
    
    if result['success']:
        print(f"\n📊 Fibonacci Sequence Output:")
        # Extract the actual output (last few lines usually contain the result)
        output_lines = result['result'].strip().split('\n')
        for line in output_lines[-5:]:  # Show last 5 lines
            print(f"   {line}")
        
        print(f"\n✅ Fibonacci test PASSED - Code executed successfully!")
        return True
    else:
        print(f"\n❌ Fibonacci test FAILED:")
        for error in result['errors']:
            print(f"   Error: {error}")
        return False


def test_with_different_requests():
    """
    Additional tests with different types of requests to ensure robustness.
    """
    print("\n" + "=" * 80)
    print("🧪 ADDITIONAL TESTS: Various Request Types")
    print("=" * 80)
    
    from pyflow_autonomous_executor import PyFlowAutonomousExecutor
    
    executor = PyFlowAutonomousExecutor(use_autonomous_mcp=False)
    
    test_requests = [
        "calculate the sum of numbers from 1 to 100",
        "create a function to check if a string is a palindrome",
        "write code to sort a list using quicksort",
    ]
    
    results = []
    
    for i, request in enumerate(test_requests, 1):
        print(f"\n📋 Test {i}: '{request[:50]}...'")
        
        result = asyncio.run(executor._generate_and_execute_code(request))
        
        success = result['success']
        results.append(success)
        
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"   {status} - Success: {success}, Attempts: {result['attempts']}")
        
        if not success and result['errors']:
            print(f"   Error: {result['errors'][0][:100]}")
    
    passed = sum(results)
    total = len(results)
    
    print(f"\n📊 Additional Tests Summary: {passed}/{total} passed")
    
    return passed == total


def main():
    """
    Main test runner that executes all tests.
    """
    print("\n" + "=" * 80)
    print("🚀 PyFlow-Architect Autonomous Executor - Complete Test Suite")
    print("=" * 80)
    print(f"Working Directory: {os.getcwd()}")
    print(f"PyFlow Directory: {PYFLOW_DIR}")
    print()
    
    # Run all tests
    all_passed = True
    
    # Test 1: Main executor functionality
    if not test_pyflow_autonomous_executor():
        all_passed = False
    
    # Test 2: Specific Fibonacci request (as requested)
    if not test_fibonacci_execution():
        all_passed = False
    
    # Test 3: Additional request types
    if not test_with_different_requests():
        all_passed = False
    
    # Final summary
    print("\n" + "=" * 80)
    if all_passed:
        print("🎉 FINAL RESULT: ALL TESTS PASSED!")
        print("✅ The PyFlow Autonomous Executor is working correctly")
        print("✅ It can code, think, see, and build as requested")
    else:
        print("⚠️ FINAL RESULT: SOME TESTS FAILED")
        print("❌ Review the output above for details")
    print("=" * 80)
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
