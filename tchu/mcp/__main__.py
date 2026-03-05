"""Entry point for running the tCHu MCP server.

Usage:
    python -m tchu.mcp
"""
from tchu.mcp.game_server import mcp

if __name__ == "__main__":
    mcp.run()
