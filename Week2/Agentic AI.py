# An Ollama agent with an extensible tool registry.

from getpass import getpass
import json
import os
import httpx

# Set OLLAMA_URL if the Colab tunnel changes.
OLLAMA_URL = os.getenv("OLLAMA_URL", "https://shortlist-chafe-swab.ngrok-free.dev").rstrip("/")
MODEL = os.getenv("OLLAMA_MODEL", "qwen3.5:9b")
MAX_TOOL_ROUNDS = 5

FUNCTIONS = {}
TOOL_SCHEMAS = []

# Register trusted Python callables; the agent can call them automatically.
def register_tool(function, description, parameters):
    name = function.__name__
    FUNCTIONS[name] = function
    TOOL_SCHEMAS.append({"type": "function", "function": {"name": name, "description": description, "parameters": parameters}})

# Example tools; add other functions with register_tool and a JSON schema.
def current_time():
    from datetime import datetime
    return datetime.now().astimezone().isoformat()

def word_count(text):
    return len(text.split())

register_tool(current_time, "Get the current local date and time.", {"type": "object", "properties": {}})
register_tool(word_count, "Count words in text.", {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]})
from agent_extras import drive_search, drive_read, drive_write, open_app
register_tool(drive_search, "Search filenames in mounted My Drive; asks for approval.", {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]})
register_tool(drive_read, "Read a small UTF-8 text file from mounted My Drive, with approval. Path is relative to My Drive.", {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]})
register_tool(drive_write, "Replace a text file in My Drive with approval.", {"type": "object", "properties": {"path": {"type": "string"}, "text": {"type": "string"}}, "required": ["path", "text"]})
register_tool(open_app, "Open notepad, calculator, or explorer with approval.", {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]})
from agent_extras import notepad_draft, notepad_read_draft
register_tool(notepad_draft, "Create a new text draft in the workspace and open in Notepad with approval. Revisions create a new file.", {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]})
register_tool(notepad_read_draft, "Read a previously created Notepad draft with approval so it can be revised. Only saved file content is read.", {"type": "object", "properties": {"name": {"type": "string", "description": "Draft filename returned by notepad_draft"}}, "required": ["name"]})

def ask_agent(prompt, messages, client):
    messages.append({"role": "user", "content": prompt})
    for _ in range(MAX_TOOL_ROUNDS):
        payload = {"model": MODEL, "messages": messages, "tools": TOOL_SCHEMAS, "stream": False}
        response = client.post(f"{OLLAMA_URL}/api/chat", json=payload, timeout=300.0)
        response.raise_for_status()
        message = response.json()["message"]
        messages.append(message)
        calls = message.get("tool_calls") or []
        if not calls:
            return message.get("content", "")
        for call in calls:
            function = call["function"]
            name = function["name"]
            arguments = function.get("arguments") or {}
            print(f"Using tool: {name}")
            try:
                if isinstance(arguments, str): arguments = json.loads(arguments)
                result = FUNCTIONS[name](**arguments)
            except Exception as exc:
                print("Tool error:", repr(exc)); result = "Tool failed; see local terminal"
            messages.append({"role": "tool", "tool_name": name, "content": str(result)})
    return "Stopped after the tool-round limit."

if __name__ == "__main__":
    client = httpx.Client(auth=("samrat", getpass("Tunnel password: ")), headers={"ngrok-skip-browser-warning": "true"})
    messages = [{"role": "system", "content": "You are a helpful agent. Use available tools when useful."}]
    print("Type exit to quit.")
    while True:
        prompt = input("You: ").strip()
        if prompt.lower() in ("exit", "quit"): break
        if not prompt: continue
        try:
            print("Agent:", ask_agent(prompt, messages, client))
        except httpx.HTTPError as exc:
            print(f"Ollama connection error: {exc}")
