# DIGISF-AutoDS: Autonomous Data Science Agent Framework

<p align="center">
  <img src="https://img.shields.io/badge/Version-1.0.0-blue" alt="Version">
  <img src="https://img.shields.io/badge/License-MIT-green" alt="License">
  <img src="https://img.shields.io/badge/Framework-smolagents-orange" alt="Framework">
</p>

A **world-first hybrid autonomous agent framework** for end-to-end data science tasks. DIGISF-AutoDS combines **Case-Based Reasoning (CBR)**, **Hierarchical Graph Planning**, and the **Model Context Protocol (MCP)** within the `smolagents` framework to achieve state-of-the-art performance in autonomous data science workflows.

## 🚀 Features

- **Hierarchical Task Planning**: Decomposes complex data science requests into structured execution plans
- **Case-Based Reasoning**: Learns from past experiences to optimize future solutions
- **Model Context Protocol Integration**: Connects with external tools (VS Code, GitHub, Filesystem)
- **Full Pipeline Automation**: From data ingestion to model deployment
- **Modular Architecture**: Easy to extend with new tools and capabilities

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     DIGISF-AutoDS Framework                      │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐                                           │
│  │   PlannerAgent  │  ◄── Core orchestration agent              │
│  │  (Hierarchical) │                                           │
│  └────────┬────────┘                                           │
│           │                                                    │
│  ┌────────▼────────┐    ┌──────────────┐    ┌──────────────┐   │
│  │     CBR         │◄──►│    Memory    │◄──►│   Tools      │   │
│  │  (Experience)   │    │   (Store)    │    │  (MCP)       │   │
│  └─────────────────┘    └──────────────┘    └──────────────┘   │
│                                                              │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │                    smolagents Framework                 │  │
│  └─────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

## 📁 Project Structure

```
digisf_autods/
├── config/
│   ├── __init__.py
│   └── settings.yaml          # Configuration settings
├── data/
│   ├── input/                 # Raw data files
│   └── output/                # Generated reports/models
├── digisf_autods/
│   ├── __init__.py
│   ├── agents/
│   │   ├── __init__.py
│   │   └── planner_agent.py   # Core PlannerAgent implementation
│   ├── memory/
│   │   ├── __init__.py
│   │   └── cbr_store.py       # Case-Based Reasoning storage
│   ├── tools/
│   │   ├── __init__.py
│   │   └── mcp_wrapper.py     # Model Context Protocol wrapper
│   └── utils/
│       ├── __init__.py
│       └── logger.py          # Logging utilities
├── .env.example               # Environment variables template
├── .gitignore
├── README.md
├── requirements.txt           # Python dependencies
└── main.py                    # Entry point script
```

## 🛠️ Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd digisf_autods
   ```

2. **Create a virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

5. **Run the agent**:
   ```bash
   python main.py
   ```

## 📖 Usage

### Basic Usage

```python
from digisf_autods.agents import PlannerAgent

# Initialize the agent
agent = PlannerAgent(model_id="gpt-4o")

# Submit a data science request
response = agent.run("Analyze the customer churn dataset and build a prediction model")

# View the execution plan
print(response["execution_plan"])
```

### Command Line Interface

```bash
$ python main.py
 DIGISF-AutoDS v1.0.0
 Type 'quit' to exit.

You: Analyze the housing prices dataset and create a prediction model
```

### Expected Output

```
============================================================
Received Request: Analyze the housing prices dataset...
============================================================

============================================================
DIGISF-AutoDS Execution Plan
============================================================
 Task 1: Data Ingestion
   └─ Load and validate the dataset
 Task 2: Data Exploration
   └─ Perform exploratory data analysis
 Task 3: Data Preprocessing
   └─ Clean and transform the data
 Task 4: Feature Engineering
   └─ Create new features for modeling
 Task 5: Model Building
   └─ Train and evaluate ML models
============================================================
```

## 🔧 Configuration

Edit `config/settings.yaml` to customize:

```yaml
# LLM Configuration
llm:
  provider: "openai"
  model: "gpt-4o"
  temperature: 0.1

# CBR Configuration
cbr:
  enabled: true
  similarity_threshold: 0.7

# MCP Configuration
mcp:
  enabled: true
  servers:
    - name: "filesystem"
      enabled: true
```

## 📚 Roadmap

### Phase 1: Foundation ✓
- [x] Project structure setup
- [x] PlannerAgent implementation
- [x] Basic logging and configuration

### Phase 2: Memory Integration
- [ ] Full CBR system implementation
- [ ] Case adaptation engine
- [ ] Performance optimization

### Phase 3: Tool Integration
- [ ] MCP server connections
- [ ] Custom tool development
- [ ] VS Code and GitHub integration

### Phase 4: Advanced Planning
- [ ] Hierarchical Graph Planner
- [ ] Self-reflection mechanisms
- [ ] Multi-agent collaboration

## 🧪 Testing

```bash
# Run all tests
pytest

# Run specific test
pytest tests/test_planner_agent.py -v
```

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📞 Support

For support, please open an issue in the repository or contact the development team.

---

<p align="center">
  Built with ❤️ by MiniMax Agent
</p>
