"""Compatibility entry point for registering Netease MCP tools."""

from mcp.server.fastmcp import FastMCP

from platforms.common.mcp_adapter import register_mcp_operations
from platforms.common.operations import module_operations


def setup_netease_mcp(mcp: FastMCP) -> None:
    from . import netease_operations

    register_mcp_operations(mcp, module_operations(netease_operations))
