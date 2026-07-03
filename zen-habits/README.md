# zen-habits
Personal Wellness & Sleep Concierge - An ADK-based Multi-Agent System.

## Prerequisites
- Python 3.11+
- **uv** (Python package manager)
- Gemini API key (Get one from [Google AI Studio](https://aistudio.google.com/apikey))

## Quick Start
```bash
git clone <repo-url>
cd zen-habits
cp .env.example .env   # add your GOOGLE_API_KEY
make install
make playground        # opens UI at http://localhost:18081
```

## Architecture
```mermaid
graph TD
    START -->|user input| security_checkpoint
    
    security_checkpoint -->|__DEFAULT__| orchestrator
    security_checkpoint -->|SECURITY_EVENT| security_failure_node
    
    orchestrator -->|uses AgentTool| habit_planner
    orchestrator -->|uses AgentTool| health_analyst
    
    habit_planner <-->|reads/writes habits| mcp_server[FastMCP Server]
    health_analyst <-->|reads/writes sleep| mcp_server
    
    orchestrator -->|needs_review| route_orchestrator
    route_orchestrator -->|needs_review=True| human_review
    route_orchestrator -->|needs_review=False| final_output
    
    human_review -->|resume with yes/no| final_output
    security_failure_node --> final_output
```

## How to Run
- **Interactive UI Playground (Recommended):**
  ```bash
  make playground
  ```
  This opens the local ADK web UI at http://localhost:18081.
  
- **Production-Like API Server Mode:**
  ```bash
  make run
  ```

## Sample Test Cases

### Test Case 1: Healthy Habit suggestion (Auto-Approved)
- **Input:** `"What mindfulness exercise can I do in 5 minutes?"`
- **Expected:** The `orchestrator` routes to `habit_planner` sub-agent, which responds with a 5-minute breathing exercise. No habits are modified, so `needs_review` is False and it routes directly to `final_output`.
- **Check:** User sees the mindfulness exercise suggestion in the playground UI without any confirmation prompt.

### Test Case 2: Schedule a New Habit (Requires HITL Confirmation)
- **Input:** `"Create a new habit called '10 min Breathing' to run Daily before 9 AM."`
- **Expected:** The `orchestrator` delegates to `habit_planner` which calls the `add_habit` MCP tool. Because it creates a habit, `needs_review` is True, prompting the `human_review` node.
- **Check:** The playground UI shows a confirmation banner: *"ZenHabits requires your confirmation to execute..."*. Clicking **Approve / Yes** finishes the workflow and stores the habit.

### Test Case 3: Log sleep duration (Requires HITL Confirmation)
- **Input:** `"Log my sleep for today: 7.5 hours, quality was Excellent."`
- **Expected:** The `orchestrator` delegates to `health_analyst` which calls the `add_sleep_log` MCP tool. It prompts for human confirmation before writing the sleep log.
- **Check:** The UI pauses and asks for confirmation. Confirming records the log in `sleep_db.json`.

## Troubleshooting
1. **Model 404 Error:** Ensure `GEMINI_MODEL=gemini-2.5-flash` in `.env` (the 1.5 family is retired).
2. **"No agents found" or `adk web` launch failure:** Confirm you are executing in the `zen-habits` folder and `app` contains `agent.py`.
3. **Changes in code not reflecting:** On Windows, hot-reload is disabled. Relaunch the playground using:
   ```powershell
   Get-Process -Id (Get-NetTCPConnection -LocalPort 18081, 8090 -ErrorAction SilentlyContinue).OwningProcess | Stop-Process -Force
   make playground
   ```

## Push to GitHub

1. Create a new repo at https://github.com/new
   - Name: zen-habits
   - Visibility: Public or Private
   - Do NOT initialize with README (you already have one)

2. In your terminal, navigate into your project folder:
   cd zen-habits
   git init
   git add .
   git commit -m "Initial commit: zen-habits ADK agent"
   git branch -M main
   git remote add origin https://github.com/<your-username>/zen-habits.git
   git push -u origin main

3. Verify .gitignore includes:
   .env          ← your API key — must NEVER be pushed
   .venv/
   __pycache__/
   *.pyc
   .adk/

⚠ NEVER push .env to GitHub. Your API key will be exposed publicly.

## Assets
![Architecture Diagram](assets/architecture_diagram.png)
![Cover Page Banner](assets/cover_page_banner.png)

## Demo Script
Refer to [DEMO_SCRIPT.txt](DEMO_SCRIPT.txt) for a complete narrated walkthrough.
