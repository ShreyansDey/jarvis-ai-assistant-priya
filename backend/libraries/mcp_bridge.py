"""
MCP (Model Context Protocol) Tool Bridge
Connects Priya/Priyansh to standard stdio JSON-RPC 2.0 MCP servers configured
in `mcp_servers.json` at the project root.
"""

import os
import json
import subprocess
from typing import Dict, Any, Optional


def _config_path() -> str:
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    return os.path.join(root, "mcp_servers.json")


def _load_servers() -> Dict[str, Any]:
    path = _config_path()
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("mcpServers", data) if isinstance(data, dict) else {}
    except Exception:
        return {}


def list_mcp_servers() -> str:
    """Lists all configured MCP servers from mcp_servers.json."""
    servers = _load_servers()
    if not servers:
        return "No MCP servers are configured yet, Boss. Add entries to mcp_servers.json in your project root."
    return f"Configured MCP servers: {', '.join(servers.keys())}."


def _call_mcp_stdio(server_cfg: dict, method: str, params: Optional[dict] = None) -> Optional[dict]:
    """Executes a single JSON-RPC 2.0 request against a stdio MCP server."""
    cmd = server_cfg.get("command")
    args = server_cfg.get("args", [])
    if not cmd:
        return None

    env = os.environ.copy()
    if isinstance(server_cfg.get("env"), dict):
        env.update({str(k): str(v) for k, v in server_cfg["env"].items()})

    msgs = [
        json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "priya-mcp", "version": "1.0"}}}),
        json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
        json.dumps({"jsonrpc": "2.0", "id": 2, "method": method, "params": params or {}}),
    ]
    stdin_payload = "\n".join(msgs) + "\n"

    proc = subprocess.run(
        [cmd] + list(args),
        input=stdin_payload,
        capture_output=True,
        text=True,
        env=env,
        timeout=12,
    )
    for line in proc.stdout.splitlines():
        try:
            resp = json.loads(line)
            if resp.get("id") == 2:
                return resp
        except Exception:
            continue
    return None


def list_mcp_tools(server_name: str) -> str:
    """Queries tools/list on a configured MCP server."""
    servers = _load_servers()
    cfg = servers.get(server_name)
    if not cfg:
        return f"MCP server '{server_name}' was not found in mcp_servers.json, Boss."
    try:
        resp = _call_mcp_stdio(cfg, "tools/list")
        tools = (resp or {}).get("result", {}).get("tools", [])
        if not tools:
            return f"No tools returned by MCP server '{server_name}', Boss."
        names = [t.get("name", "unnamed") for t in tools[:10]]
        return f"MCP server '{server_name}' exposes {len(tools)} tools: {', '.join(names)}."
    except Exception as e:
        return f"Error querying MCP server '{server_name}': {e}"


def call_mcp_tool(server_name: str, tool_name: str, arguments: Optional[dict] = None) -> str:
    """Invokes tools/call on a configured MCP server."""
    servers = _load_servers()
    cfg = servers.get(server_name)
    if not cfg:
        return f"MCP server '{server_name}' was not found in mcp_servers.json, Boss."
    try:
        resp = _call_mcp_stdio(cfg, "tools/call", {"name": tool_name, "arguments": arguments or {}})
        if not resp:
            return f"No response from MCP tool '{tool_name}' on '{server_name}', Boss."
        if "error" in resp:
            return f"MCP tool error: {resp['error']}"
        content = resp.get("result", {}).get("content", [])
        texts = [c.get("text", "") for c in content if isinstance(c, dict) and c.get("text")]
        out = " ".join(texts).strip()
        if len(out) > 250:
            out = out[:250] + "..."
        return out or f"MCP tool '{tool_name}' executed successfully, Boss."
    except Exception as e:
        return f"Error invoking MCP tool '{tool_name}': {e}"
