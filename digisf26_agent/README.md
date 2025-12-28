# DIGISF'26 Data Intelligence Agent

A proof of concept demonstration for the **National Conference on "Data to Intelligence: Role of Generative AI in Shaping the Future (DIGISF'26)"**.

This system implements an autonomous data analyst agent that combines:
- **RAG (Retrieval-Augmented Generation)** with ChromaDB for knowledge management
- **MCP (Model Context Protocol)** for filesystem tool integration
- **Mistral AI** for language model inference
- **Token tracking** using tree-based data structures for cost analysis

## Features

### Core Capabilities
- **Natural Language Data Analysis**: Ask questions about your data in plain English
- **Automatic Code Generation**: Generates Python/Pandas code for data analysis
- **RAG-powered Knowledge Base**: Index and query documents with vector embeddings
- **MCP Tool Integration**: Safe filesystem operations through standardized protocol
- **Transparent Token Tracking**: N-ary tree data structure for detailed cost analysis

### Technical Highlights
- Django backend with REST API
- React frontend with clean, modern interface
- Real-time token usage visualization
- Data structure-based cost tracking
- Safe code execution environment

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Frontend (React)                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │ Chat UI      │  │ Data Panel   │  │ Token Visualizer │  │
│  └──────────────┘  └──────────────┘  └──────────────────┘  │
└─────────────────────────┬───────────────────────────────────┘
                          │ REST API
┌─────────────────────────▼───────────────────────────────────┐
│                    Backend (Django)                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │ Agent Loop   │  │ Token Tracker│  │ API Views        │  │
│  │ (ReAct)      │  │ (N-ary Tree) │  │                  │  │
│  └──────┬───────┘  └──────┬───────┘  └──────────────────┘  │
│         │                 │                                  │
│  ┌──────▼───────┐  ┌──────▼───────┐                        │
│  │ Mistral API  │  │ ChromaDB     │                        │
│  │ Client       │  │ (RAG)        │                        │
│  └──────────────┘  └──────────────┘                        │
└─────────────────────────┬───────────────────────────────────┘
                          │ MCP Protocol
┌─────────────────────────▼───────────────────────────────────┐
│                    MCP Servers                               │
│  ┌──────────────┐  ┌──────────────┐                        │
│  │ Filesystem   │  │ Data Tools   │                        │
│  └──────────────┘  └──────────────┘                        │
└─────────────────────────────────────────────────────────────┘
```

## Directory Structure

```
digisf26_agent/
├── backend/                 # Django backend
│   ├── agent_core/         # Core agent logic
│   │   ├── agent_loop.py   # Main agent orchestration (ReAct)
│   │   ├── token_tracker.py # Token tracking with N-ary tree
│   │   ├── rag_engine.py   # ChromaDB RAG implementation
│   │   ├── mistral_client.py # Mistral API client
│   │   └── mcp_client.py   # MCP protocol client
│   ├── api/                # REST API endpoints
│   └── storage/            # File storage
├── frontend/               # React frontend
│   ├── src/
│   │   ├── App.jsx        # Main application
│   │   ├── components/    # UI components
│   │   └── api.js         # API client
│   └── package.json
├── mcp_servers/           # MCP server implementations
│   ├── filesystem/        # Filesystem operations
│   └── data/              # Data processing tools
├── docs/                  # Documentation
└── README.md
```

## Prerequisites

- Python 3.11+
- Node.js 18+
- Mistral API key
- ChromaDB
- Django 4.2+

## Quick Start

### 1. Clone and Setup

```bash
cd digisf26_agent

# Install backend dependencies
cd backend
pip install -r requirements.txt

# Install frontend dependencies
cd ../frontend
npm install
```

### 2. Configure Environment

```bash
# Create .env file in backend/
cd backend
cp .env.example .env
# Edit .env and add your Mistral API key
```

### 3. Run the Application

```bash
# Terminal 1: Start Django backend
cd backend
python manage.py runserver 0.0.0.0:8000

# Terminal 2: Start frontend
cd frontend
npm run dev
```

### 4. Access the Application

Open http://localhost:5173 in your browser.

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health/` | GET | Health check |
| `/api/models/` | GET | List available models |
| `/api/session/` | POST | Create new session |
| `/api/session/{id}/` | GET/DELETE | Session info/delete |
| `/api/chat/{session_id}/` | POST | Send chat message |
| `/api/documents/{session_id}/` | GET/POST | List/upload documents |

## Token Tracking Data Structure

The system uses an **N-ary tree** for tracking token usage:

```python
# Each node represents a step in the reasoning process
@dataclass
class TokenNode:
    step_id: str
    step_name: str
    step_type: StepType  # RAG, REASONING, CODE_EXECUTION, etc.
    input_tokens: int
    output_tokens: int
    children: List[TokenNode]  # Sub-steps
```

### Tree Traversal for Cost Calculation

```python
def calculate_total_tokens(node: TokenNode) -> int:
    """DFS traversal to sum all tokens in tree."""
    total = node.total_tokens
    for child in node.children:
        total += calculate_total_tokens(child)
    return total
```

## Usage Example

### 1. Start a Session

```python
import requests

response = requests.post('http://localhost:8000/api/session/', json={
    'api_key': 'your-mistral-api-key'
})
session_id = response.json()['session_id']
```

### 2. Upload Data

```python
files = {'file': open('data.csv', 'rb')}
data = {'title': 'Sales Data', 'file_type': 'csv'}
response = requests.post(
    f'http://localhost:8000/api/documents/{session_id}/',
    files=files, data=data
)
```

### 3. Chat with the Agent

```python
response = requests.post(
    f'http://localhost:8000/api/chat/{session_id}/',
    json={'message': 'What are the top 5 products by revenue?'}
)
print(response.json()['response'])
```

### 4. View Token Usage

```python
# Token usage is returned with each response
print(response.json()['token_usage'])
# {
#   'total_tokens': 2500,
#   'input_tokens': 1000,
#   'output_tokens': 1500,
#   'estimated_cost_usd': 0.012,
#   'breakdown': {'RAG': 500, 'Reasoning': 1500, 'Code Execution': 500}
# }
```

## Conference Demo Script

### Demo 1: Upload and Query
1. Upload a CSV file (e.g., sales data)
2. Ask: "What is the summary of this data?"
3. Show the RAG retrieval in action

### Demo 2: Code Generation
1. Ask: "Create a visualization of monthly trends"
2. Show generated Python code
3. Display execution results

### Demo 3: Token Transparency
1. Navigate to "Tokens" tab
2. Show the tree visualization
3. Explain the N-ary tree data structure

## Technology Stack

| Layer | Technology |
|-------|------------|
| Frontend | React 18, Vite |
| Backend | Django 4.2, DRF |
| LLM | Mistral API (Large model) |
| Vector Store | ChromaDB |
| Tool Protocol | MCP (Model Context Protocol) |
| Styling | CSS with CSS Variables |

## Security Considerations

- API keys stored in environment variables
- Filesystem access sandboxed to base directory
- Code execution in isolated context
- Session-based authentication

## License

MIT License - For conference demonstration purposes.

---

**DIGISF'26** - From Data to Intelligence
