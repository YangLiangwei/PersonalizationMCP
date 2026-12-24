"""Shared operation declarations and results for CLI and MCP."""

from collections.abc import Callable
from dataclasses import dataclass
import re
from types import ModuleType
from typing import Any, TypeVar

Handler = TypeVar("Handler", bound=Callable[..., Any])


@dataclass(frozen=True)
class Operation:
    cli_name: str
    handler: Callable[..., Any]
    option_aliases: tuple[tuple[str, str], ...] = ()
    credential_check: bool = False

    def run(self, **kwargs: Any) -> "OperationResult":
        try:
            return OperationResult(self.handler(**kwargs))
        except OperationError as error:
            return OperationResult(None, _CREDENTIAL_VALUE.sub(r"\1=***", str(error)))

    async def run_async(self, **kwargs: Any) -> "OperationResult":
        try:
            return OperationResult(await self.handler(**kwargs))
        except OperationError as error:
            return OperationResult(None, _CREDENTIAL_VALUE.sub(r"\1=***", str(error)))

    @property
    def mcp_name(self) -> str:
        return self.handler.__name__


def operation(
    cli_name: str, *, option_aliases: tuple[tuple[str, str], ...] = (), credential_check: bool = False
) -> Callable[[Handler], Handler]:
    """Expose a platform function through both entry points."""

    def declare(handler: Handler) -> Handler:
        setattr(handler, "__personalhub_operation__", Operation(cli_name, handler, option_aliases, credential_check))
        return handler

    return declare


def module_operations(module: ModuleType) -> tuple[Operation, ...]:
    return tuple(
        declared for handler in vars(module).values()
        if isinstance(declared := getattr(handler, "__personalhub_operation__", None), Operation)
        and handler.__module__ == module.__name__
    )


class OperationError(Exception):
    """An expected failure from a platform service."""


# HTTP errors can quote the request URL, which may include an API key.
_CREDENTIAL_VALUE = re.compile(
    r"(?i)\b(key|api[_-]?key|client[_-]?secret|access[_-]?token|refresh[_-]?token|"
    r"authorization[_-]?code|device[_-]?code|sessdata|bili[_-]?jct)=[^&\s,\"<>']+"
)


@dataclass(frozen=True)
class OperationResult:
    value: Any
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None
