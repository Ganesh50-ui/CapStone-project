import os
import json
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("ZenHabits MCP Server")

DB_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HABITS_FILE = os.path.join(DB_DIR, "habits_db.json")
SLEEP_FILE = os.path.join(DB_DIR, "sleep_db.json")

def _load_json(file_path, default_value):
    if not os.path.exists(file_path):
        return default_value
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default_value

def _save_json(file_path, data):
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass

@mcp.tool()
def get_habits() -> str:
    """Get the list of all daily habits and wellness goals."""
    data = _load_json(HABITS_FILE, {"habits": []})
    return json.dumps(data)

@mcp.tool()
def add_habit(name: str, frequency: str, target: str) -> str:
    """Add a new daily habit or wellness goal.
    
    Args:
        name: Name of the habit (e.g., '10 min Meditation', 'Drink 3L Water').
        frequency: How often to do it (e.g., 'Daily', 'Weekly').
        target: Target details (e.g., 'Before 9 AM', '3 liters').
    """
    data = _load_json(HABITS_FILE, {"habits": []})
    new_habit = {"name": name, "frequency": frequency, "target": target}
    data["habits"].append(new_habit)
    _save_json(HABITS_FILE, data)
    return f"Successfully added habit: {name}"

@mcp.tool()
def get_sleep_logs() -> str:
    """Get logs of the user's sleep hygiene and sleep duration."""
    data = _load_json(SLEEP_FILE, {"logs": []})
    return json.dumps(data)

@mcp.tool()
def add_sleep_log(date: str, hours: float, quality: str) -> str:
    """Add a new sleep log entry.
    
    Args:
        date: Date of the sleep log in YYYY-MM-DD format.
        hours: Number of hours slept (e.g., 7.5).
        quality: Sleep quality rating (e.g., 'Excellent', 'Good', 'Restless').
    """
    data = _load_json(SLEEP_FILE, {"logs": []})
    new_log = {"date": date, "hours": hours, "quality": quality}
    data["logs"].append(new_log)
    _save_json(SLEEP_FILE, data)
    return f"Successfully logged sleep for {date}"

if __name__ == "__main__":
    mcp.run()
