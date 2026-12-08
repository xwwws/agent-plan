"""Optional MCP v2 server example. Install requirements-mcp.txt separately.

This server exposes a harmless time tool. Do not expose database credentials or
write-capable tools until authentication and authorization are designed.
"""
from datetime import datetime, timezone

try:
    from mcp.server import MCPServer
except ImportError as exc:
    raise SystemExit("Install backend/requirements-mcp.txt") from exc

mcp = MCPServer("agent-reference-tools")

@mcp.tool()
def get_current_time() -> str:
    """Return current UTC time."""
    return datetime.now(timezone.utc).isoformat()

# Run with: `mcp dev app/mcp_server.py` (MCP Inspector), using requirements-mcp.txt.
