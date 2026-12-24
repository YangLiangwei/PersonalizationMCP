#!/usr/bin/env python3
"""PersonalizationMCP CLI entrypoint."""

from __future__ import annotations

import asyncio
from functools import update_wrapper
from inspect import iscoroutinefunction, signature
import json
import logging
import os
from typing import Annotated, Any

import typer

from platforms.common.operations import Operation, OperationResult, module_operations
from platforms.common.platforms_config import PLATFORMS, enabled_platforms
from server import TOOL_PROFILES, create_mcp_server
from services import core_operations
from services.config_store import load_config_into_env, set_config_values

app = typer.Typer(help="PersonalizationMCP command line tool", pretty_exceptions_show_locals=False)


@app.callback()
def load_config(context: typer.Context) -> None:
    if context.invoked_subcommand != "onboarding":
        load_config_into_env()


@app.command("profiles")
def list_profiles() -> None:
    """List available MCP tool exposure profiles."""
    typer.echo("Available profiles:")
    for name, allowlist in TOOL_PROFILES.items():
        if allowlist is None:
            typer.echo(f"- {name}: all tools exposed")
        else:
            typer.echo(f"- {name}: {len(allowlist)} tools")


def _emit(value: Any) -> None:
    typer.echo(value if isinstance(value, str) else json.dumps(value, ensure_ascii=False))


def _credentials_payload(platform: str, result: OperationResult) -> dict[str, Any]:
    value = result.value
    message = (value.get("message") or value.get("result")) if isinstance(value, dict) else value
    next_step = PLATFORMS[platform].onboarding_hint or (
        f"Configure {platform} with `personalhub onboarding --platform {platform}`."
    )
    return {
        "ok": result.ok,
        "platform": platform,
        "action": "credentials",
        "message": result.error or message,
        "next_step": "" if result.ok else next_step,
    }


def _operation_command(platform: str, operation: Operation):
    handler = operation.handler
    aliases = dict(operation.option_aliases)
    is_async = iscoroutinefunction(handler)

    def invoke(**kwargs):
        if is_async:
            result = asyncio.run(operation.run_async(**kwargs))
        else:
            result = operation.run(**kwargs)
        if operation.credential_check:
            _emit(_credentials_payload(platform, result))
        elif result.ok:
            _emit(result.value)
        else:
            _emit({"ok": False, "error": result.error})
        if not result.ok:
            raise typer.Exit(1)

    update_wrapper(invoke, handler)
    handler_signature = signature(handler, eval_str=True)
    parameters = []
    for parameter in handler_signature.parameters.values():
        option = "--" + parameter.name.replace("_", "-")
        flags = (option, aliases[parameter.name]) if parameter.name in aliases else (option,)
        if parameter.annotation is bool:
            flags = (f"{option}/--no-{option[2:]}",)
        parameters.append(parameter.replace(annotation=Annotated[parameter.annotation, typer.Option(*flags)]))
    invoke.__signature__ = handler_signature.replace(parameters=parameters, return_annotation=None)
    return invoke


def _parse_set_values(values: list[str]) -> dict[str, str]:
    updates: dict[str, str] = {}
    for item in values:
        if "=" not in item:
            raise typer.BadParameter("Expected --set KEY=VALUE")
        key, value = item.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key:
            raise typer.BadParameter("Expected a non-empty key in --set KEY=VALUE")
        updates[key] = value
    return updates


def _normalize_platforms(platform: str, all_platforms: bool) -> list[str]:
    enabled = dict(enabled_platforms())
    if all_platforms:
        return list(enabled)
    selected = [item.strip().lower() for item in platform.split(",") if item.strip()]
    if not selected:
        raise typer.BadParameter("Use --platform steam,youtube or --all")
    invalid = [item for item in selected if item not in enabled]
    if invalid:
        raise typer.BadParameter(f"Unknown platform(s): {', '.join(invalid)}")
    return selected


@app.command("onboarding")
def onboarding(
    platform: str = typer.Option("", help="Comma-separated platform names"),
    all_platforms: bool = typer.Option(False, "--all", help="Configure all platforms"),
    set_values: list[str] = typer.Option(None, "--set", help="Set KEY=VALUE (repeatable, non-interactive friendly)"),
    dry_run: bool = typer.Option(False, help="Only show missing fields, do not write config"),
    config_file: str = typer.Option("", help="Config file path relative to project root (default: config)"),
) -> None:
    """Interactive credentials onboarding for one or more platforms."""
    targets = _normalize_platforms(platform, all_platforms)
    load_config_into_env(config_file or None)
    preset_updates = _parse_set_values(set_values or [])
    if preset_updates and not dry_run:
        set_config_values(preset_updates, config_file or None)
    configured: list[str] = []
    needs_input: list[str] = []

    for platform_id in targets:
        platform_config = PLATFORMS[platform_id]
        updates: dict[str, str] = {}

        typer.echo(f"\n[{platform_id}] setup")
        for key in platform_config.required_env_vars:
            current = preset_updates.get(key, os.getenv(key, ""))
            if current:
                typer.echo(f"- {key}: already set")
                continue
            if dry_run:
                needs_input.append(f"{platform_id}:{key}")
                continue
            value = typer.prompt(f"Enter {key}", hide_input=key.endswith(("_KEY", "_SECRET"))).strip()
            if not value:
                needs_input.append(f"{platform_id}:{key}")
            else:
                updates[key] = value

        for key in platform_config.optional_env_vars:
            current = os.getenv(key, "")
            if current or dry_run or key.endswith("_TOKEN"):
                continue
            value = typer.prompt(f"Enter {key} (optional)", default="", show_default=False).strip()
            if value:
                updates[key] = value

        if updates and not dry_run:
            set_config_values(updates, config_file or None)

        if dry_run:
            ready = not any(item.startswith(f"{platform_id}:") for item in needs_input)
            if platform_config.readiness is not None:
                ready = platform_config.is_configured()
            typer.echo(f"- configuration: {'present' if ready else 'needs setup'}")
        else:
            result = platform_config.credentials.run()
            typer.echo(f"- credentials: {_credentials_payload(platform_id, result)['message']}")
            ready = result.ok

        if ready:
            configured.append(platform_id)
        else:
            needs_input.append(platform_id)
            if platform_config.onboarding_hint:
                typer.echo(f"- {platform_config.onboarding_hint}")

    typer.echo("\nConfigured:")
    typer.echo(", ".join(sorted(set(configured))) if configured else "(none)")
    typer.echo("Needs input:")
    typer.echo(", ".join(sorted(set(needs_input))) if needs_input else "(none)")
    typer.echo("Next step:")
    typer.echo("Run `personalhub status` to verify global readiness.")


@app.command("serve")
def serve(
    profile: str = typer.Option("safe", help="Tool exposure profile: full|safe|minimal"),
    allow_tool: list[str] = typer.Option(None, "--allow-tool", help="Extra tool(s) to expose"),
) -> None:
    """Run MCP server with explicit tool exposure controls."""
    if profile not in TOOL_PROFILES:
        raise typer.BadParameter(f"Unknown profile '{profile}'. Use 'profiles' to list available values.")

    logging.getLogger("httpx").setLevel(logging.WARNING)
    typer.echo(f"Starting PersonalizationMCP with profile='{profile}'", err=True)
    create_mcp_server(profile=profile, extra_allowed_tools=allow_tool).run()


for operation in module_operations(core_operations):
    app.command(operation.cli_name)(_operation_command("", operation))

for platform, config in enabled_platforms():
    group = typer.Typer(help=f"{config.name} commands")
    for operation in config.operations:
        group.command(operation.cli_name)(_operation_command(platform, operation))
    app.add_typer(group, name=platform)


def main() -> None:
    app()


if __name__ == "__main__":
    main()
