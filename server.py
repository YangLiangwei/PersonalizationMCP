#!/usr/bin/env python3
"""
PersonalizationMCP Server
Main server that integrates multiple platforms for personalized AI interactions.
"""

from __future__ import annotations

import logging
import os
from typing import Iterable

from mcp.server.fastmcp import FastMCP

from platforms.common.mcp_adapter import register_mcp_operations
from platforms.common.operations import module_operations
from platforms.common.platforms_config import platform_operations
from services import core_operations
from services.config_store import load_config_into_env


TOOL_PROFILES: dict[str, set[str] | None] = {
    # Keep backwards compatibility: expose everything.
    "full": None,
    # A safer default profile for assistant integrations.
    "safe": {
        "test_connection",
        "get_personalization_status",
        # Steam
        "test_steam_credentials",
        "get_steam_config",
        "get_steam_library",
        "get_steam_recent_activity",
        "get_steam_profile",
        # YouTube (public + token status)
        "test_youtube_credentials",
        "get_youtube_config",
        "search_youtube_videos",
        "get_video_details",
        "get_channel_info",
        "get_trending_videos",
        "get_youtube_token_status",
        # Bilibili (mostly read-only)
        "test_bilibili_credentials",
        "get_bilibili_config",
        "get_bilibili_user_info",
        "search_bilibili_videos",
        "get_bilibili_video_info",
        # Spotify + Reddit health checks only
        "test_spotify_credentials",
        "get_spotify_config",
        "test_reddit_credentials",
        "get_reddit_config",
    },
    # A minimal ops/debug profile.
    "minimal": {"test_connection", "get_personalization_status"},
}


def create_mcp_server(profile: str = "full", extra_allowed_tools: Iterable[str] | None = None) -> FastMCP:
    """Create and configure MCP server with optional tool exposure profile."""
    if profile not in TOOL_PROFILES:
        raise ValueError(f"Unknown profile '{profile}'. Available: {', '.join(TOOL_PROFILES.keys())}")

    mcp = FastMCP("PersonalizationMCP")

    base_allowlist = TOOL_PROFILES[profile]
    if base_allowlist is None:
        effective_allowlist = None
    else:
        effective_allowlist = set(base_allowlist)
        if extra_allowed_tools:
            effective_allowlist.update(t for t in extra_allowed_tools if t)

    register_mcp_operations(mcp, module_operations(core_operations), effective_allowlist)
    register_mcp_operations(mcp, platform_operations(), effective_allowlist)

    return mcp


def main() -> None:
    """Run server using environment-driven profile.

    Environment variables:
    - MCP_TOOL_PROFILE: full|safe|minimal (default: full)
    - MCP_EXTRA_ALLOWED_TOOLS: comma-separated extra tool names
    """
    load_config_into_env()
    # HTTPX logs full URLs at INFO. Some platform APIs authenticate in the query string.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    profile = os.getenv("MCP_TOOL_PROFILE", "full").strip() or "full"
    extra = [x.strip() for x in os.getenv("MCP_EXTRA_ALLOWED_TOOLS", "").split(",") if x.strip()]
    mcp = create_mcp_server(profile=profile, extra_allowed_tools=extra)
    mcp.run()


if __name__ == "__main__":
    main()
