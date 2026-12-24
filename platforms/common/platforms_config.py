"""Platform registry shared by server registration, status, and onboarding."""

import os
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from types import ModuleType
from typing import Any

from platforms.bilibili import bilibili_operations
from platforms.common.operations import Operation, module_operations
from platforms.netease import netease_operations
from platforms.reddit import reddit_operations
from platforms.spotify import spotify_operations
from platforms.steam import steam_operations
from platforms.youtube import youtube_operations
from services.bilibili_service import BilibiliService
from services.netease_service import is_configured as netease_is_configured


@dataclass(frozen=True)
class PlatformConfig:
    name: str
    module: ModuleType | None = None
    required_env_vars: tuple[str, ...] = ()
    optional_env_vars: tuple[str, ...] = ()
    readiness: Callable[[], bool] | None = None
    onboarding_hint: str = ""

    @property
    def enabled(self) -> bool:
        return self.module is not None

    @property
    def operations(self) -> tuple[Operation, ...]:
        return module_operations(self.module) if self.module is not None else ()

    @property
    def credentials(self) -> Operation:
        return next(operation for operation in self.operations if operation.credential_check)

    def missing_env_vars(self) -> list[str]:
        return [key for key in self.required_env_vars if not os.getenv(key)]

    def is_configured(self) -> bool:
        if self.readiness is not None:
            return self.readiness()
        return not self.missing_env_vars()

    def get_config(self) -> dict[str, Any]:
        config = {key.lower(): os.getenv(key) for key in self.required_env_vars}
        config.update({key.lower(): value for key in self.optional_env_vars if (value := os.getenv(key))})
        return config


PLATFORMS = {
    "steam": PlatformConfig("Steam", steam_operations, ("STEAM_API_KEY", "STEAM_USER_ID")),
    "youtube": PlatformConfig("YouTube", youtube_operations, ("YOUTUBE_API_KEY",)),
    "bilibili": PlatformConfig(
        "Bilibili", bilibili_operations, readiness=BilibiliService.is_configured,
        onboarding_hint="Sign in locally with `bili me login`.",
    ),
    "spotify": PlatformConfig(
        "Spotify", spotify_operations, ("SPOTIFY_CLIENT_ID", "SPOTIFY_CLIENT_SECRET"),
        ("SPOTIFY_REDIRECT_URI", "SPOTIFY_REFRESH_TOKEN"),
    ),
    "reddit": PlatformConfig(
        "Reddit", reddit_operations, ("REDDIT_CLIENT_ID", "REDDIT_CLIENT_SECRET"),
        ("REDDIT_REDIRECT_URI", "REDDIT_REFRESH_TOKEN"),
    ),
    "netease": PlatformConfig(
        "NetEase Cloud Music", netease_operations, readiness=netease_is_configured,
        onboarding_hint="Follow platforms/netease/README.md to sign in by scanning a QR code locally.",
    ),
    "twitter": PlatformConfig(
        "Twitter/X", required_env_vars=("TWITTER_API_KEY", "TWITTER_API_SECRET", "TWITTER_ACCESS_TOKEN"),
        optional_env_vars=("TWITTER_ACCESS_TOKEN_SECRET",),
    ),
    "github": PlatformConfig("GitHub", required_env_vars=("GITHUB_TOKEN",), optional_env_vars=("GITHUB_USERNAME",)),
}


def enabled_platforms() -> Iterator[tuple[str, PlatformConfig]]:
    return ((key, platform) for key, platform in PLATFORMS.items() if platform.enabled)


def platform_operations() -> Iterator[Operation]:
    registered: set[str] = set()
    for _, platform in enabled_platforms():
        for operation in platform.operations:
            if operation.mcp_name in registered:
                raise ValueError(f"Duplicate MCP tool name: {operation.mcp_name}")
            registered.add(operation.mcp_name)
            yield operation


def get_platform_status() -> dict[str, dict[str, Any]]:
    return {
        key: {
            "name": platform.name,
            "enabled": platform.enabled,
            "configured": platform.is_configured(),
            "required_vars": list(platform.required_env_vars),
            "missing_vars": platform.missing_env_vars(),
        }
        for key, platform in PLATFORMS.items()
    }


def get_configured_platforms() -> list[str]:
    return [key for key, platform in enabled_platforms() if platform.is_configured()]
