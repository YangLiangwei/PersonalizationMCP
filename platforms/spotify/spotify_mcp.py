"""Compatibility entry point for registering Spotify MCP tools."""

from mcp.server.fastmcp import FastMCP

from platforms.common.mcp_adapter import register_mcp_operations
from platforms.common.operations import module_operations


def setup_spotify_mcp(mcp: FastMCP) -> None:
    from . import spotify_operations

    register_mcp_operations(mcp, module_operations(spotify_operations))
