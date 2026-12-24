"""Connectivity and status operations available from CLI and MCP."""

from platforms.common.operations import operation
from services.status_service import build_personalization_status


@operation("status")
def get_personalization_status() -> str:
    """Show platform configuration status."""
    return build_personalization_status()


@operation("connection")
def test_connection() -> str:
    """Check that the requested entry point is responding."""
    return "✅ MCP Server is working perfectly!"


@operation("add")
def add(a: int, b: int) -> int:
    """Add two integers."""
    return a + b
