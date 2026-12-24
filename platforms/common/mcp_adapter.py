"""Register shared operations with FastMCP."""

from collections.abc import Iterable
from functools import wraps
from inspect import iscoroutinefunction
from typing import TYPE_CHECKING

from mcp.server.fastmcp.exceptions import ToolError

from platforms.common.operations import Operation, OperationResult

if TYPE_CHECKING:
    from mcp.server.fastmcp import FastMCP


def register_mcp_operations(
    mcp: "FastMCP", operations: Iterable[Operation], allowed: set[str] | None = None
) -> None:
    for operation in operations:
        if allowed is None or operation.mcp_name in allowed:
            mcp.add_tool(_tool_handler(operation), name=operation.mcp_name)


def _tool_handler(operation: Operation):
    if iscoroutinefunction(operation.handler):
        @wraps(operation.handler)
        async def invoke(**kwargs):
            return _tool_value(await operation.run_async(**kwargs))
    else:
        @wraps(operation.handler)
        def invoke(**kwargs):
            return _tool_value(operation.run(**kwargs))
    return invoke


def _tool_value(result: OperationResult):
    if not result.ok:
        raise ToolError(result.error)
    return result.value
