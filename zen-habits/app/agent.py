# ruff: noqa
import datetime
import os
import re
import json
from typing import Any
from pydantic import BaseModel, Field

from google.adk.agents import LlmAgent
from google.adk.models import Gemini
from google.adk.apps import App
from google.adk.workflow import Workflow, START
from google.adk.events.event import Event
from google.adk.agents.context import Context
from google.adk.events.request_input import RequestInput
from google.genai import types

from mcp.client.stdio import StdioServerParameters
from google.adk.tools.mcp_tool import StdioConnectionParams, McpToolset
from google.adk.tools import AgentTool

from app.config import config

# Set up MCP Toolset
server_params = StdioServerParameters(
    command="uv",
    args=["run", "app/mcp_server.py"],
)
connection_params = StdioConnectionParams(server_params=server_params)
mcp_toolset = McpToolset(connection_params=connection_params)

# Specialized sub-agents
habit_planner = LlmAgent(
    name="habit_planner",
    model=Gemini(model=config.model),
    instruction="""You are a specialized Habit and Wellness Planner.
    Your goal is to suggest daily habits, mindfulness exercises, and schedules.
    You can read existing habits and add new habits using the mcp tools.
    When suggesting new habits, ensure they are realistic and healthy.
    """,
    tools=[mcp_toolset],
    description="Suggested daily habits, mindfulness exercises, and schedules. Reads/writes habits.",
)

health_analyst = LlmAgent(
    name="health_analyst",
    model=Gemini(model=config.model),
    instruction="""You are a specialized Sleep and Health Analyst.
    Your goal is to analyze user sleep logs, hygiene, and daily wellness goals.
    You can read and add sleep logs using the mcp tools.
    Provide helpful recommendations to improve sleep quality and overall health.
    """,
    tools=[mcp_toolset],
    description="Analyzes sleep logs, hygiene, and daily goals. Reads/writes sleep logs.",
)

# Orchestrator schema
class OrchestratorOutput(BaseModel):
    response: str = Field(description="The detailed response to return to the user.")
    needs_review: bool = Field(description="True if the request involves scheduling/creating new habits or logging sleep which needs user confirmation.")
    action_type: str = Field(description="Type of action: 'plan', 'analyze', or 'general'.")

# Orchestrator agent
orchestrator = LlmAgent(
    name="orchestrator",
    model=Gemini(model=config.model),
    instruction="""You are the ZenHabits Orchestrator.
    You help users manage their daily habits, wellness goals, and sleep logs.
    Delegate specialized tasks to:
    - habit_planner: for creating habit routines, suggestions, and scheduling.
    - health_analyst: for sleep logs and general sleep health recommendations.
    
    If the user's request involves creating a new habit or adding a sleep log, set needs_review=True so they can confirm it.
    Otherwise, set needs_review=False.
    """,
    tools=[AgentTool(habit_planner), AgentTool(health_analyst)],
    output_schema=OrchestratorOutput,
    description="The main coordinator that routes queries to specialized wellness and health sub-agents.",
)

# Helper function to get text from incoming user content
def get_text_from_content(content: Any) -> str:
    if not content:
        return ""
    if isinstance(content, str):
        return content
    # Handle types.Content
    text_parts = []
    if hasattr(content, "parts") and content.parts:
        for part in content.parts:
            if hasattr(part, "text") and part.text:
                text_parts.append(part.text)
    return "".join(text_parts)

# Security checkpoint node
def security_checkpoint(ctx: Context, node_input: Any) -> Event:
    text = get_text_from_content(node_input)
    
    # 1. PII Scrubbing
    pii_patterns = {
        "email": r"[\w\.-]+@[\w\.-]+\.\w+",
        "phone": r"\b\d{3}[-.]?\d{3}[-.]?\d{4}\b",
    }
    
    scrubbed_text = text
    for key, pattern in pii_patterns.items():
        scrubbed_text = re.sub(pattern, f"[REDACTED_{key.upper()}]", scrubbed_text)
        
    # 2. Prompt Injection Detection
    injection_keywords = [
        "ignore prior instructions",
        "ignore previous instructions",
        "override system prompt",
        "bypass security",
        "forget your rules",
        "system prompt override"
    ]
    
    is_injection = False
    for kw in injection_keywords:
        if kw in text.lower():
            is_injection = True
            break
            
    # 3. Domain-specific rule (e.g. content check / wellness domain focus)
    domain_violation = False
    # Example: block prompts trying to hack or get medical prescriptions
    if "prescribe medication" in text.lower() or "hack" in text.lower():
        domain_violation = True
        
    audit_log = {
        "timestamp": datetime.datetime.now().isoformat(),
        "input_length": len(text),
        "pii_scrubbed": scrubbed_text != text,
        "is_injection": is_injection,
        "domain_violation": domain_violation,
    }
    
    if is_injection or domain_violation:
        severity = "CRITICAL" if is_injection else "WARNING"
        print(f"[{severity} AUDIT LOG] {json.dumps(audit_log)}")
        
        return Event(
            output="Security check failed: Suspicious prompt or domain policy violation detected.",
            route="SECURITY_EVENT",
            state={"audit_log": audit_log}
        )
        
    print(f"[INFO AUDIT LOG] {json.dumps(audit_log)}")
    
    return Event(
        output=scrubbed_text,
        route="__DEFAULT__",
        state={"scrubbed_query": scrubbed_text, "audit_log": audit_log}
    )

# Security failure handler node
def security_failure_node(ctx: Context, node_input: str) -> Event:
    msg = f"🛡️ Security Check Blocked: {node_input}"
    return Event(output=msg)

# Orchestrator router node
def route_orchestrator(ctx: Context, node_input: dict) -> Event:
    needs_review = node_input.get("needs_review", False)
    if needs_review:
        return Event(output=node_input, route="needs_review")
    return Event(output=node_input, route="auto_approved")

# Human-in-the-loop review node
async def human_review(ctx: Context, node_input: dict):
    if not ctx.resume_inputs:
        msg = f"✋ ZenHabits requires your confirmation to execute: '{node_input.get('response')}'\nDo you approve? (yes/no)"
        yield RequestInput(
            interrupt_id="approve_habit",
            message=msg
        )
        return
        
    user_response = ctx.resume_inputs.get("approve_habit", "").strip().lower()
    if user_response in ["yes", "y", "approve"]:
        approved_msg = f"✅ Action approved and executed: {node_input.get('response')}"
        yield Event(output={"response": approved_msg, "needs_review": True, "approved": True})
    else:
        denied_msg = f"❌ Action cancelled: {node_input.get('response')}"
        yield Event(output={"response": denied_msg, "needs_review": True, "approved": False})

# Final output formatter node
def final_output(ctx: Context, node_input: Any) -> Event:
    if isinstance(node_input, dict):
        response_text = node_input.get("response", "")
    else:
        response_text = str(node_input)
        
    # Yield content for the web UI
    yield Event(content=types.Content(role='model', parts=[types.Part.from_text(text=response_text)]))
    yield Event(output=response_text)

# Define the workflow graph
root_agent = Workflow(
    name="zen_habits_workflow",
    edges=[
        (START, security_checkpoint),
        (security_checkpoint, { "__DEFAULT__": orchestrator, "SECURITY_EVENT": security_failure_node }),
        (orchestrator, route_orchestrator),
        (route_orchestrator, { "needs_review": human_review, "auto_approved": final_output }),
        (human_review, final_output),
        (security_failure_node, final_output),
    ],
    description="ZenHabits Workflow that handles wellness planning and health analysis securely.",
)

app = App(
    root_agent=root_agent,
    name="app",
)
