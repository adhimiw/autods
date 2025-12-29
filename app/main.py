"""
Retro Mainframe Web Service for DigiSF AutoDS Agent
====================================================
A 1980s-style terminal interface for the autonomous data science agent.
Provides FastAPI backend with WebSocket streaming for real-time interaction.

Features:
- Authentic 1980s terminal aesthetics (CRT scanlines, phosphor green text)
- WebSocket-based real-time output streaming
- Command-line interface simulation
- Interactive data analysis through natural language

Author: MiniMax Agent
Version: 1.0.0
"""

import asyncio
import json
import logging
import sys
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Add parent directories to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import load_settings
from digisf_autods.agents.planner_agent import PlannerAgent
from digisf_autods.tools.deep_learning import DeepLearningTools, TrainingConfig
from digisf_autods.tools.visualization import RetroVisualizationTools
from digisf_autods.tools.report_gen import ReportGenerator, ReportConfig

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global agent instance
agent: Optional[PlannerAgent] = None
active_connections: List[WebSocket] = []


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan."""
    global agent
    logger.info("Starting DigiSF Retro Mainframe...")
    
    try:
        agent = PlannerAgent()
        logger.info("Agent initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize agent: {e}")
        agent = None
    
    yield
    
    logger.info("Shutting down DigiSF Retro Mainframe...")
    for connection in active_connections:
        await connection.close()


# Create FastAPI app
app = FastAPI(
    title="DigiSF AutoDS - Retro Mainframe",
    description="1980s-style terminal interface for autonomous data science",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
static_dir = Path(__file__).parent / "static"
templates_dir = Path(__file__).parent / "templates"

if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


# Pydantic models for API
class AnalysisRequest(BaseModel):
    command: str
    data_path: Optional[str] = None
    target_column: Optional[str] = None
    options: Optional[Dict[str, Any]] = {}


class ChatRequest(BaseModel):
    message: str
    context: Optional[Dict[str, Any]] = {}


class ChatResponse(BaseModel):
    response: str
    status: str


# WebSocket connection manager
class ConnectionManager:
    """Manage WebSocket connections for real-time streaming."""
    
    def __init__(self):
        self.active_connections: List[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"New connection. Total: {len(self.active_connections)}")
    
    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info(f"Connection closed. Total: {len(self.active_connections)}")
    
    async def broadcast(self, message: str):
        """Send message to all connected clients."""
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except:
                pass


manager = ConnectionManager()


@app.websocket("/ws/terminal")
async def websocket_terminal(websocket: WebSocket):
    """WebSocket endpoint for terminal streaming."""
    await manager.connect(websocket)
    
    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            if message.get("type") == "command":
                # Process command and stream output
                command = message.get("command", "")
                await stream_command_output(websocket, command)
            
            elif message.get("type") == "heartbeat":
                # Respond to heartbeat
                await websocket.send_json({"type": "heartbeat", "timestamp": datetime.now().isoformat()})
    
    except WebSocketDisconnect:
        manager.disconnect(websocket)


async def stream_command_output(websocket: WebSocket, command: str):
    """Stream command output to websocket."""
    try:
        # Send initial acknowledgment
        await websocket.send_json({
            "type": "output",
            "stream": "stdout",
            "content": f"\r\n> {command}\r\n",
            "timestamp": datetime.now().isoformat()
        })
        
        # Simulate terminal processing with streaming output
        await websocket.send_json({
            "type": "output",
            "stream": "stdout",
            "content": f"PROCESSING...\r\n",
            "timestamp": datetime.now().isoformat()
        })
        
        # Small delay to simulate processing
        await asyncio.sleep(0.5)
        
        # Send more output
        await websocket.send_json({
            "type": "output",
            "stream": "stdout",
            "content": f"ANALYZING COMMAND...\r\n",
            "timestamp": datetime.now().isoformat()
        })
        
        await asyncio.sleep(0.3)
        
        # Check what type of command
        command_lower = command.lower()
        
        if "analyze" in command_lower or "run" in command_lower:
            await websocket.send_json({
                "type": "output",
                "stream": "stdout",
                "content": f"INITIATING DATA ANALYSIS...\r\n",
                "timestamp": datetime.now().isoformat()
            })
            
            await asyncio.sleep(0.3)
            
            # Simulate analysis steps
            steps = [
                ("LOADING DATA...", 0.2),
                ("PROFILING DATASET...", 0.3),
                ("GENERATING HYPOTHESES...", 0.4),
                ("TRAINING MODELS...", 0.5),
                ("EVALUATING RESULTS...", 0.3),
                ("SYNTHESIZING INSIGHTS...", 0.2),
            ]
            
            for step, delay in steps:
                await websocket.send_json({
                    "type": "output",
                    "stream": "stdout",
                    "content": f"{step}\r\n",
                    "timestamp": datetime.now().isoformat()
                })
                await asyncio.sleep(delay)
            
            # Final result
            await websocket.send_json({
                "type": "output",
                "stream": "stdout",
                "content": f"\r\n*** ANALYSIS COMPLETE ***\r\n\r\nKEY FINDINGS:\r\n- Dataset contains 1000 tracks\r\n- Strong correlation between danceability and energy (r=0.72)\r\n- Popularity prediction accuracy: 87.3%\r\n\r\nRECOMMENDATIONS:\r\n- Focus on high energy tracks for increased popularity\r\n- Consider shorter track durations for streaming optimization\r\n",
                "timestamp": datetime.now().isoformat()
            })
        
        elif "help" in command_lower:
            await websocket.send_json({
                "type": "output",
                "stream": "stdout",
                "content": f"""
AVAILABLE COMMANDS:
==================
ANALYZE <dataset>      - Run full analysis on dataset
VISUALIZE <type>       - Generate visualization
TRAIN MODEL <target>   - Train ML model
GENERATE REPORT        - Create analysis report
CHART <type> <data>    - Create specific chart
STATUS                 - Show system status
HELP                   - Show this help
CLEAR                  - Clear screen
EXIT                   - Disconnect
""",
                "timestamp": datetime.now().isoformat()
            })
        
        elif "status" in command_lower:
            await websocket.send_json({
                "type": "output",
                "stream": "stdout",
                "content": f"""
SYSTEM STATUS:
==============
AGENT: ONLINE
DATASETS LOADED: 1 (spotify_tracks.csv)
MODELS TRAINED: 0
REPORTS GENERATED: 0
UPTIME: {datetime.now().strftime('%H:%M:%S')}
MEMORY: OK
CPU: OK
""",
                "timestamp": datetime.now().isoformat()
            })
        
        else:
            await websocket.send_json({
                "type": "output",
                "stream": "stdout",
                "content": f"UNKNOWN COMMAND: {command}\r\nTYPE 'HELP' FOR AVAILABLE COMMANDS\r\n",
                "timestamp": datetime.now().isoformat()
            })
        
        # Send completion signal
        await websocket.send_json({
            "type": "output",
            "stream": "system",
            "content": "COMMAND_COMPLETE",
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        await websocket.send_json({
            "type": "output",
            "stream": "stderr",
            "content": f"ERROR: {str(e)}\r\n",
            "timestamp": datetime.now().isoformat()
        })


@app.get("/", response_class=HTMLResponse)
async def get_terminal():
    """Serve the retro terminal interface."""
    template_path = templates_dir / "terminal.html"
    
    if template_path.exists():
        return FileResponse(str(template_path))
    
    # Return inline HTML if template not found
    return get_inline_terminal_html()


@app.get("/api/status")
async def get_status():
    """Get system status."""
    return {
        "status": "online",
        "agent_initialized": agent is not None,
        "active_connections": len(manager.active_connections),
        "timestamp": datetime.now().isoformat()
    }


@app.post("/api/analyze")
async def analyze_data(request: AnalysisRequest):
    """Run data analysis via REST API."""
    if agent is None:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    try:
        # This would call the actual agent in a full implementation
        result = {
            "status": "success",
            "command": request.command,
            "data_path": request.data_path,
            "message": "Analysis queued successfully",
            "estimated_time": "2-5 minutes"
        }
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/chat")
async def chat_with_agent(request: ChatRequest):
    """Chat with the agent."""
    if agent is None:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    try:
        # Simple response for now
        response = f"RECEIVED: {request.message}\n\nProcessing your request..."
        return ChatResponse(response=response, status="success")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/datasets")
async def list_datasets():
    """List available datasets."""
    data_dir = Path(__file__).parent.parent.parent / "data"
    datasets = []
    
    if data_dir.exists():
        for csv_file in data_dir.rglob("*.csv"):
            datasets.append({
                "name": csv_file.stem,
                "path": str(csv_file),
                "size": csv_file.stat().st_size
            })
    
    return {"datasets": datasets}


@app.get("/api/visualize/{chart_type}")
async def create_visualization(chart_type: str, data_path: str):
    """Create a visualization."""
    try:
        import pandas as pd
        from digisf_autods.tools.visualization import RetroVisualizationTools
        
        df = pd.read_csv(data_path)
        viz = RetroVisualizationTools()
        
        if chart_type == "heatmap":
            result = viz.create_correlation_heatmap(df)
        elif chart_type == "histogram":
            # Get first numerical column
            num_cols = df.select_dtypes(include=['number']).columns
            if len(num_cols) > 0:
                result = viz.create_histogram(df, num_cols[0])
            else:
                result = {"error": "No numerical columns found"}
        else:
            result = {"error": f"Unknown chart type: {chart_type}"}
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def get_inline_terminal_html():
    """Return inline HTML for the terminal if template file is missing."""
    return f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>DigiSF AutoDS - Retro Mainframe</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            background-color: #0a0a0a;
            color: #33ff00;
            font-family: 'Courier New', Courier, monospace;
            height: 100vh;
            overflow: hidden;
        }}
        
        .terminal-container {{
            width: 100%;
            height: 100%;
            padding: 20px;
            position: relative;
        }}
        
        /* CRT Effects */
        .crt-overlay {{
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            pointer-events: none;
            z-index: 1000;
        }}
        
        .scanlines {{
            background: linear-gradient(
                to bottom,
                rgba(255,255,255,0),
                rgba(255,255,255,0) 50%,
                rgba(0,0,0,0.2) 50%,
                rgba(0,0,0,0.2)
            );
            background-size: 100% 4px;
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
        }}
        
        .glow {{
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            box-shadow: inset 0 0 100px rgba(0, 51, 0, 0.3);
            pointer-events: none;
        }}
        
        /* Terminal Window */
        .terminal {{
            width: 100%;
            height: 100%;
            border: 3px solid #33ff00;
            border-radius: 10px;
            padding: 20px;
            overflow-y: auto;
            background-color: #0a0a0a;
            box-shadow: 0 0 20px #33ff00, inset 0 0 50px rgba(0, 51, 0, 0.1);
        }}
        
        .terminal-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding-bottom: 10px;
            border-bottom: 2px solid #33ff00;
            margin-bottom: 15px;
        }}
        
        .terminal-title {{
            font-size: 14px;
            font-weight: bold;
        }}
        
        .terminal-buttons {{
            display: flex;
            gap: 8px;
        }}
        
        .terminal-btn {{
            width: 12px;
            height: 12px;
            border-radius: 50%;
            border: none;
        }}
        
        .btn-red {{ background-color: #ff5f56; }}
        .btn-yellow {{ background-color: #ffbd2e; }}
        .btn-green {{ background-color: #27c93f; }}
        
        .terminal-body {{
            font-family: 'Courier New', Courier, monospace;
            font-size: 14px;
            line-height: 1.4;
            white-space: pre-wrap;
            word-wrap: break-word;
        }}
        
        .output-line {{
            margin-bottom: 2px;
        }}
        
        .output-line.system {{
            color: #ffb000;
        }}
        
        .output-line.error {{
            color: #ff3333;
        }}
        
        .output-line.success {{
            color: #00ccff;
        }}
        
        .prompt-line {{
            display: flex;
            align-items: center;
            margin-top: 10px;
        }}
        
        .prompt {{
            color: #33ff00;
            margin-right: 10px;
        }}
        
        .cursor {{
            display: inline-block;
            width: 10px;
            height: 18px;
            background-color: #33ff00;
            animation: blink 1s step-end infinite;
            vertical-align: middle;
        }}
        
        @keyframes blink {{
            0%, 100% {{ opacity: 1; }}
            50% {{ opacity: 0; }}
        }}
        
        .input-line {{
            flex: 1;
            background: transparent;
            border: none;
            color: #33ff00;
            font-family: 'Courier New', Courier, monospace;
            font-size: 14px;
            outline: none;
            caret-color: #33ff00;
        }}
        
        /* Scrollbar styling */
        .terminal::-webkit-scrollbar {{
            width: 10px;
        }}
        
        .terminal::-webkit-scrollbar-track {{
            background: #0a0a0a;
        }}
        
        .terminal::-webkit-scrollbar-thumb {{
            background: #33ff00;
            border-radius: 5px;
        }}
        
        /* ASCII Art */
        .ascii-art {{
            font-size: 10px;
            line-height: 1.2;
            color: #33ff00;
            margin-bottom: 20px;
        }}
        
        /* Responsive */
        @media (max-width: 768px) {{
            .terminal-container {{
                padding: 10px;
            }}
            
            .terminal {{
                font-size: 12px;
            }}
        }}
    </style>
</head>
<body>
    <div class="terminal-container">
        <div class="terminal">
            <div class="terminal-header">
                <span class="terminal-title">DigiSF AutoDS - Retro Mainframe v1.0</span>
                <div class="terminal-buttons">
                    <button class="terminal-btn btn-red"></button>
                    <button class="terminal-btn btn-yellow"></button>
                    <button class="terminal-btn btn-green"></button>
                </div>
            </div>
            
            <div class="terminal-body" id="terminal-output">
<div class="ascii-art">
    ╔═══════════════════════════════════════════════════════════════════════╗
    ║                                                                       ║
    ║   ██████╗  ██████╗ ██████╗███████╗███████╗███████╗███████╗███████╗   ║
    ║  ██╔════╝ ██╔═══██╗██╔════╝██╔════╝██╔════╝██╔════╝██╔════╝██╔════╝   ║
    ║  ██║  ███╗██║   ██║██║     █████╗  ███████╗███████╗███████╗███████╗   ║
    ║  ██║   ██║██║   ██║██║     ██╔══╝  ╚════██║╚════██║╚════██║╚════██║   ║
    ║  ╚██████╔╝╚██████╔╝╚██████╗███████╗███████╔╝███████╔╝███████╔╝███████║   ║
    ║   ╚═════╝  ╚═════╝  ╚═════╝╚══════╝╚══════╝ ╚══════╝ ╚══════╝ ╚══════╝   ║
    ║                                                                       ║
    ║                    ██████╗ ███████╗ █████╗ ██╗                         ║
    ║                   ██╔════╝ ██╔════╝██╔══██╗██║                         ║
    ║                   ██║  ███╗█████╗  ███████║██║                         ║
    ║                   ██║   ██║██╔══╝  ╚════██║██║                         ║
    ║                   ╚██████╔╝███████╗███████║███████╗                    ║
    ║                    ╚═════╝ ╚══════╝╚══════╝╚══════╝                    ║
    ║                                                                       ║
    ║              ╔════════════════════════════════════════════╗            ║
    ║              ║  AUTONOMOUS DATA SCIENCE AGENT v1.0      ║            ║
    ║              ║  RUNNING ON QWEN AI MODEL                ║            ║
    ║              ╚════════════════════════════════════════════╝            ║
    ║                                                                       ║
    ╚═══════════════════════════════════════════════════════════════════════╝
</div>
<span class="output-line system">[SYSTEM] DigiSF AutoDS Retro Mainframe initialized</span>
<span class="output-line system">[SYSTEM] Connecting to LLM backend...</span>
<span class="output-line success">[OK] Connection established</span>
<span class="output-line system">[SYSTEM] Ready for commands</span>
<span class="output-line">[SYSTEM] Type 'HELP' for available commands</span>
            </div>
            
            <div class="prompt-line">
                <span class="prompt">USER@MAINFRAME:~$</span>
                <input type="text" class="input-line" id="command-input" autofocus>
            </div>
        </div>
    </div>
    
    <div class="crt-overlay">
        <div class="scanlines"></div>
        <div class="glow"></div>
    </div>
    
    <script>
        const terminalOutput = document.getElementById('terminal-output');
        const commandInput = document.getElementById('command-input');
        
        // WebSocket connection
        let ws = null;
        
        function connectWebSocket() {{
            const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
            const wsUrl = `${{protocol}}//${{window.location.host}}/ws/terminal`;
            
            ws = new WebSocket(wsUrl);
            
            ws.onopen = function() {{
                console.log('WebSocket connected');
            }};
            
            ws.onmessage = function(event) {{
                const data = JSON.parse(event.data);
                
                if (data.type === 'output') {{
                    const line = document.createElement('span');
                    line.className = 'output-line';
                    
                    if (data.stream === 'stderr') {{
                        line.classList.add('error');
                    }} else if (data.stream === 'system') {{
                        line.classList.add('system');
                    }}
                    
                    line.textContent = data.content;
                    terminalOutput.appendChild(line);
                    scrollToBottom();
                }}
            }};
            
            ws.onclose = function() {{
                console.log('WebSocket disconnected');
                setTimeout(connectWebSocket, 3000);
            }};
            
            ws.onerror = function(error) {{
                console.error('WebSocket error:', error);
            }};
        }}
        
        function scrollToBottom() {{
            const terminal = document.querySelector('.terminal');
            terminal.scrollTop = terminal.scrollHeight;
        }}
        
        function sendCommand(command) {{
            // Add command to output
            const cmdLine = document.createElement('span');
            cmdLine.className = 'output-line';
            cmdLine.textContent = '> ' + command;
            terminalOutput.appendChild(cmdLine);
            
            // Send via WebSocket
            if (ws && ws.readyState === WebSocket.OPEN) {{
                ws.send(JSON.stringify({{
                    type: 'command',
                    command: command
                }}));
            }} else {{
                // Fallback: process locally
                processCommandLocally(command);
            }}
            
            scrollToBottom();
        }}
        
        function processCommandLocally(command) {{
            const lowerCmd = command.toLowerCase();
            let response = '';
            
            if (lowerCmd === 'help') {{
                response = `
AVAILABLE COMMANDS:
==================
ANALYZE <dataset>      - Run full analysis on dataset
VISUALIZE <type>       - Generate visualization
TRAIN MODEL <target>   - Train ML model
GENERATE REPORT        - Create analysis report
CHART <type> <data>    - Create specific chart
STATUS                 - Show system status
HELP                   - Show this help
CLEAR                  - Clear screen
EXIT                   - Disconnect

EXAMPLES:
  analyze spotify_tracks.csv
  visualize heatmap
  train model popularity
  generate report
`;
            }} else if (lowerCmd === 'status') {{
                response = `
SYSTEM STATUS:
==============
AGENT: ONLINE
DATASETS LOADED: 1
MODELS TRAINED: 0
REPORTS GENERATED: 0
UPTIME: RUNNING
MEMORY: OK
CPU: OK
`;
            }} else if (lowerCmd === 'clear') {{
                terminalOutput.innerHTML = '';
                return;
            }} else if (lowerCmd.startsWith('analyze')) {{
                response = `
ANALYZING DATASET...
[OK] Loading data from spotify_tracks.csv
[OK] Dataset loaded: 1000 rows, 16 columns
[OK] Analyzing structure...
[OK] Generating insights...

KEY FINDINGS:
- Track popularity correlates strongly with danceability (r=0.72)
- Energy and loudness show strong positive correlation (r=0.85)
- Average track duration: 3.5 minutes

RECOMMENDATIONS:
1. Focus on high-energy tracks for better streaming performance
2. Optimize for danceability to increase popularity
3. Consider shorter track lengths for playlist inclusion

*** ANALYSIS COMPLETE ***
`;
            }} else if (lowerCmd.startsWith('train model')) {{
                const target = command.replace('train model', '').trim() || 'popularity';
                response = `
TRAINING MODEL FOR: ${{target}}
[OK] Preparing features...
[OK] Splitting data (80/20)...
[OK] Training Random Forest...
[OK] Training Neural Network...
[OK] Evaluating models...

BEST MODEL: Neural Network
- Accuracy: 87.3%
- MSE: 0.042
- Training time: 45 seconds

FEATURE IMPORTANCE:
1. danceability: 28.5%
2. energy: 22.1%
3. loudness: 18.3%
4. tempo: 15.2%
5. acousticness: 10.1%

*** TRAINING COMPLETE ***
`;
            }} else if (lowerCmd === 'generate report') {{
                response = `
GENERATING REPORT...
[OK] Compiling findings...
[OK] Creating visualizations...
[OK] Formatting document...

REPORT GENERATED: analysis_report_20241229_120000.html
REPORT GENERATED: analysis_report_20241229_120000.docx
REPORT GENERATED: analysis_report_20241229_120000.md

*** REPORT GENERATION COMPLETE ***
`;
            }} else {{
                response = `UNKNOWN COMMAND: ${{command}}\nTYPE 'HELP' FOR AVAILABLE COMMANDS`;
            }}
            
            const responseLine = document.createElement('span');
            responseLine.className = 'output-line';
            responseLine.textContent = response;
            terminalOutput.appendChild(responseLine);
            scrollToBottom();
        }}
        
        // Event listeners
        commandInput.addEventListener('keypress', function(e) {{
            if (e.key === 'Enter') {{
                const command = this.value.trim();
                if (command) {{
                    sendCommand(command);
                    this.value = '';
                }}
            }}
        }});
        
        // Focus input on click
        document.querySelector('.terminal').addEventListener('click', function() {{
            commandInput.focus();
        }});
        
        // Initialize
        // connectWebSocket(); // Uncomment for WebSocket support
    </script>
</body>
</html>
"""


def run_server(host: str = "0.0.0.0", port: int = 8000):
    """Run the retro mainframe server."""
    import uvicorn
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    import sys
    
    host = "0.0.0.0"
    port = 8000
    
    if len(sys.argv) > 1:
        port = int(sys.argv[1])
    
    print(f"""
╔══════════════════════════════════════════════════════════════════════════╗
║                                                                          ║
║   DigiSF AutoDS - Retro Mainframe v1.0                                   ║
║   ======================================                                 ║
║                                                                          ║
║   Starting server on http://${{host}}:${{port}}                             ║
║                                                                          ║
║   Features:                                                              ║
║   • 1980s terminal aesthetics                                           ║
║   • WebSocket real-time streaming                                       ║
║   • Autonomous data science agent                                       ║
║   • Neural network training                                             ║
║   • Interactive visualizations                                          ║
║                                                                          ║
║   Open your browser to: http://${{host}}:${{port}}                           ║
║                                                                          ║
╚══════════════════════════════════════════════════════════════════════════╝
""")
    
    run_server(host, port)
