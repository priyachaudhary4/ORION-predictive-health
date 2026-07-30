# ORION-FACTORY: Single-Agent Implementation 🏭🤖

This folder contains the **Single-Agent** version of the ORION-FACTORY project.

Unlike the Multi-Agent implementation that uses LangGraph to orchestrate 6 different agents in a distributed workflow, this version uses a **single monolithic AI agent** (`app/single_agent.py`) to handle the entire lifecycle of the system.

## Key Differences from Multi-Agent
- **No LangGraph:** The inter-agent routing and state graph have been removed.
- **Sequential Execution:** The `SingleAgent` class sequentially executes the perception, prediction, diagnosis, scheduling, QA, and dashboarding steps within a single `process()` method.
- **Unified Architecture:** The frontend, MuJoCo simulation, and FastAPI backend are entirely identical, but the AI intelligence is centralized rather than distributed.

## File Structure
- `app/single_agent.py`: The core AI brain that replaces the 6 specialized agents.
- `app/server.py`: The WebSocket server that hooks the MuJoCo simulation directly into the `SingleAgent`.
- `app/main.py`: The FastAPI entry point.
- `frontend/`: The React Dashboard (identical to the Multi-Agent version).

## Setup & Running

1. **Install Python Dependencies:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Run the Application:**
   We provide a single unified script that launches the FastAPI backend, the MuJoCo simulation window, and the Vite frontend simultaneously.
   ```bash
   bash start_services.sh
   ```
   *(Alternatively, run `bash scripts/run_backend.sh` and `bash scripts/run_frontend.sh` separately).*

Navigate to **`http://localhost:5173`** to access the dashboard and see the single agent in action!
