# Project Submission Write-Up: zen-habits

## Problem Statement
In modern, high-stress lifestyles, individuals struggle to maintain daily wellness habits and monitor sleep hygiene consistently. While tracking apps exist, they lack active context, intelligent guidance, and ease of interaction. Users need a personalized, secure assistant that can automatically suggest custom mindfulness exercises, analyze sleep, manage daily schedules, and update databases interactively.

## Solution Architecture
The architecture is structured as a deterministic graph-based ADK 2.0 Workflow to guarantee strict execution stages, security validation, and user confirmations.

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

## Concepts Used
- **ADK Workflow**: Graph-based topology implemented in [agent.py](app/agent.py#L189-L205).
- **LlmAgent**: Used for `orchestrator`, `habit_planner`, and `health_analyst` in [agent.py](app/agent.py#L32-L73).
- **AgentTool**: Used by `orchestrator` to delegate to sub-agents in [agent.py](app/agent.py#L71).
- **MCP Server**: FastMCP server with custom tools in [mcp_server.py](app/mcp_server.py).
- **Security Checkpoint**: Implemented in [agent.py](app/agent.py#L90-L151) as a custom graph node.
- **Agents CLI**: Project scaffolded with `agents-cli scaffold create` and configured in [agents-cli-manifest.yaml](agents-cli-manifest.yaml).

## Security Design
- **PII Scrubbing**: Regex filters automatically scrub emails and phone numbers from user queries before sending to Gemini, preventing data leakage.
- **Prompt Injection Detection**: Blocks standard jailbreaks (e.g. "ignore prior instructions") and routes to a terminal safety node.
- **Structured Audit Logging**: Outputs structured JSON logs (INFO/WARNING/CRITICAL) for tracking security events.
- **Domain-Specific Policy**: Blocks suspicious or out-of-scope requests (e.g. illegal drug prescriptions or hacking attempts).

## MCP Server Design
The MCP server [mcp_server.py](app/mcp_server.py) exposes four tools:
1. `get_habits`: Reads current daily goals from persistent storage.
2. `add_habit`: Records a new goal.
3. `get_sleep_logs`: Retrieves historical sleep hygiene data.
4. `add_sleep_log`: Appends a new sleep analysis record.

## HITL Flow
Actions modifying state (creating a habit or logging sleep) pose a risk of incorrect AI execution. The system features a Human-in-the-loop review stage using `RequestInput` in [agent.py](app/agent.py#L160-L177). The workflow pauses and prompts for confirmation in the UI before completing the write operation.

## Demo Walkthrough
1. **Wellness Query**: Prompting *"What mindfulness exercise can I do?"* suggests a 5-minute breathing exercise without prompting review (direct response).
2. **Habit Creation**: Prompting *"Add habit 'Drink Water' Daily"* prompts the user for review. Upon clicking **Approve**, the habit is logged.
3. **Sleep Tracking**: Logging sleep pauses for confirmation, storing it in `sleep_db.json` when approved.

## Impact / Value Statement
ZenHabits provides individuals with an automated but secure wellness partner. By delegating health suggestions to specialized agents, tracking databases via standardized MCP protocols, and maintaining user control through HITL, it reduces friction in habit tracking while maintaining data privacy.
