# Multi-Model LLM Configuration Guide
## DigiSF AutoDS - Version 2.0

---

## 🎯 Current Status

### ✅ Infrastructure Implemented
The multi-model manager is **fully implemented** and ready to use:

```
Models Configured:
  QWEN:
    - Name: Qwen/Qwen3-Coder-480B-A35B-Instruct
    - Provider: Baseten
    - Strengths: coding, analysis, reasoning
    - Status: Waiting for API key
  
  MISTRAL:
    - Name: mistral-large-latest
    - Provider: Mistral AI
    - Strengths: reasoning, math, general
    - Status: Waiting for API key
```

### ⚠️ Action Required
To enable multi-model support, you need to configure your **API keys**.

---

## 🔑 API Key Configuration

### Option 1: Environment Variables (Recommended)

Set these environment variables in your terminal:

```bash
# For Qwen (Baseten)
export OPENAI_API_KEY="13iQp1a5.N8v363LoiiMCb62fmMto1B5PXpPAQy4O"

# For Mistral
export MISTRAL_API_KEY="hqluxin5a7VGf8yZxwvWCx9In9nSC9zo"
```

### Option 2: Add to .env File

Create or update `.env` file in the project root:

```bash
# LLM API Keys
OPENAI_API_KEY="13iQp1a5.N8v363LoiiMCb62fmMto1B5PXpPAQy4O"
MISTRAL_API_KEY="hqluxin5a7VGf8yZxwvWCx9In9nSC9zo"
```

### Option 3: Update settings.yaml

```yaml
llm:
  multi_model:
    enabled: true
    models:
      qwen:
        api_key_env: "OPENAI_API_KEY"  # Uses value from env
      mistral:
        api_key_env: "MISTRAL_API_KEY"  # Uses value from env
```

---

## 🚀 Quick Start Guide

### Step 1: Set API Keys

```bash
# In your terminal
export OPENAI_API_KEY="13iQp1a5.N8v363LoiiMCb62fmMto1B5PXpPAQy4O"
export MISTRAL_API_KEY="hqluxin5a7VGf8yZxwvWCx9In9nSC9zo"
```

### Step 2: Run the Multi-Model Test

```bash
cd digisf_autods
python3 test_multi_model.py
```

### Step 3: Use in Your Code

```python
from digisf_autods.utils.multi_model import MultiModelManager

# Initialize
manager = MultiModelManager()

# Generate with auto-routing
result = manager.generate(
    prompt="Analyze this dataset...",
    task_type="analysis"  # Routes to best model
)

# Force specific model
result = manager.generate(
    prompt="Write Python code...",
    model_id="qwen"  # Uses Qwen
)

# Compare models
comparison = manager.compare_models(
    prompt="What is machine learning?",
    model_ids=["qwen", "mistral"]
)
```

---

## 🎛️ Routing Strategies

### Auto Routing (Default)
The system automatically selects the best model based on task:

```python
# Task: coding → routes to Qwen (strength: coding)
result = manager.generate(
    "Write a Python function",
    task_type="coding"
)

# Task: analysis → routes to best available model
result = manager.generate(
    "Analyze these trends",
    task_type="analysis"
)

# Task: reasoning → routes to Mistral (strength: reasoning)
result = manager.generate(
    "Explain the logic behind...",
    task_type="reasoning"
)
```

### Round-Robin
Alternates between models for load balancing:

```python
result = manager.generate(
    "General question",
    task_type="general",
    strategy="round_robin"
)
```

### Specific Model
Force use of a specific model:

```python
# Use only Qwen
result = manager.generate(
    "Technical coding question",
    model_id="qwen"
)

# Use only Mistral
result = manager.generate(
    "Mathematical reasoning",
    model_id="mistral"
)
```

---

## 📊 Feature Comparison

| Feature | Qwen | Mistral |
|---------|------|---------|
| **Provider** | Baseten | Mistral AI |
| **Strengths** | Coding, Analysis, Reasoning | Reasoning, Math, General |
| **Best For** | Code generation, Data analysis | Logical reasoning, Calculations |
| **Context** | 32K tokens | 32K tokens |

### When to Use Each Model

**Qwen (via Baseten):**
- Writing and debugging code
- Data analysis and insights
- Technical documentation
- Algorithm design

**Mistral:**
- Complex logical reasoning
- Mathematical calculations
- General knowledge questions
- Creative writing

---

## 🔄 Workflow Examples

### Multi-Step Analysis

```python
from digisf_autods.utils.multi_model import MultiModelManager

manager = MultiModelManager()

# Step 1: Data Understanding (Qwen for structured analysis)
understanding = manager.generate(
    "Describe the structure of this dataset with columns: age, income, spending_score",
    model_id="qwen"
)

# Step 2: Feature Analysis (Mistral for reasoning)
analysis = manager.generate(
    "Which features would most influence spending behavior?",
    model_id="mistral"
)

# Step 3: Recommendations (Auto-routing)
recommendations = manager.generate(
    "Give 3 data-driven recommendations to increase spending",
    task_type="general"
)

print(f"Analysis complete using {understanding['model']}, {analysis['model']}, and {recommendations['model']}")
```

### Model Comparison

```python
# Compare responses from both models
comparison = manager.compare_models(
    "What is the relationship between data quality and model accuracy?",
    model_ids=["qwen", "mistral"]
)

for model_id, response in comparison['responses'].items():
    print(f"\n{model_id.upper()} Response:")
    print(response['content'])
```

---

## 📈 Supported Operations

### 1. Text Generation
```python
result = manager.generate("Explain machine learning", task_type="general")
```

### 2. Structured Output (JSON)
```python
schema = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "confidence": {"type": "number"}
    }
}
result = manager.generate_structured("Analyze this", schema, task_type="analysis")
```

### 3. Code Generation
```python
result = manager.generate(
    "Create a Python function for linear regression",
    task_type="coding"
)
```

### 4. Model Comparison
```python
results = manager.compare_models(
    "Explain neural networks",
    model_ids=["qwen", "mistral"]
)
```

### 5. Status Check
```python
status = manager.get_status()
print(f"Enabled: {status['enabled']}")
print(f"Models: {len(status['models'])}")
```

---

## 🎨 Integration with Agent

### Using Multi-Model in the Planner Agent

The planner agent can be configured to use multi-model routing:

```python
from digisf_autods.agents.planner_agent import PlannerAgent
from digisf_autods.utils.multi_model import MultiModelManager

# Initialize
agent = PlannerAgent()
mm = MultiModelManager()

# Agent can now use both models
# Planning: Uses Mistral for reasoning
# Coding: Uses Qwen for implementation
# Analysis: Uses best available model
```

---

## 🛠️ Configuration Options

### settings.yaml

```yaml
llm:
  multi_model:
    enabled: true                    # Enable multi-model mode
    routing_strategy: "auto"         # "auto", "round_robin", "specific"
    default_model: "qwen"           # Fallback model
    
    models:
      qwen:
        name: "Qwen/Qwen3-Coder-480B-A35B-Instruct"
        provider: "baseten"
        base_url: "https://inference.baseten.co/v1"
        api_key_env: "OPENAI_API_KEY"
        strengths:
          - "coding"
          - "analysis"
          - "reasoning"
        context_length: 32000
        temperature: 0.1
        
      mistral:
        name: "mistral-large-latest"
        provider: "mistral"
        base_url: "https://api.mistral.ai/v1"
        api_key_env: "MISTRAL_API_KEY"
        strengths:
          - "reasoning"
          - "math"
          - "general"
        context_length: 32000
        temperature: 0.1
```

---

## 💰 Cost Optimization

The multi-model manager includes features for cost optimization:

1. **Smart Routing**: Routes to cheaper/faster models for simple tasks
2. **Caching**: Tracks usage to avoid redundant calls
3. **Fallback**: Tries alternative models if primary fails
4. **Usage Tracking**: Monitors API call counts per model

```python
# Check usage stats
status = manager.get_status()
print(status['usage'])
# {'qwen': 5, 'mistral': 3}
```

---

## 🧪 Testing

### Run Multi-Model Tests

```bash
# Basic functionality test
python3 test_multi_model.py

# With full API access
python3 test_multi_model.py --full
```

### Expected Output (with API keys)

```
============================================================
  MULTI-MODEL LLM TEST SUITE
============================================================

  ✓ Multi-Model Manager Initialized
  
  Models Configured:
    QWEN: ✓ Connected
    MISTRAL: ✓ Connected
  
  Testing Model Generation...
  ✓ Response from Qwen
  
  Testing Coding Task...
  ✓ Response from Qwen
  
  Testing Model Comparison...
  ✓ Received responses from 2 models
  
  ...
  
  ✓ All tests passed!
```

---

## 🎯 Next Steps

1. **Configure API Keys** (required)
   ```bash
   export OPENAI_API_KEY="your-qwen-key"
   export MISTRAL_API_KEY="your-mistral-key"
   ```

2. **Run Tests** (optional)
   ```bash
   python3 test_multi_model.py
   ```

3. **Integrate into Agent**
   ```python
   from digisf_autods.utils.multi_model import MultiModelManager
   manager = MultiModelManager()
   ```

4. **Deploy to Production**
   - Set API keys in production environment
   - Configure routing strategy
   - Monitor usage and costs

---

## 📞 Support

For issues or questions:
- Check API key configuration
- Verify network connectivity
- Review error messages in logs

---

**Generated by:** MiniMax Agent  
**Date:** 2025-12-29  
**Version:** 2.0.0
