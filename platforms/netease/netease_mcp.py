"""Read-only NetEase Cloud Music tools for the signed-in account."""

import json
import os
from pathlib import Path
import subprocess

from mcp.server.fastmcp import FastMCP


_BRIDGE = Path(__file__).with_name("bridge.cjs")
_ENV_KEYS = {
    "PATH", "HOME", "USERPROFILE", "SYSTEMROOT", "NODE_EXTRA_CA_CERTS", "LANG",
    "NETEASE_API_DIR", "NETEASE_AUTH_FILE", "NETEASE_API_PROXY",
}


def _query(action: str, limit: int = 20, offset: int = 0, option: str = "") -> dict:
    if not 1 <= limit <= 50 or offset < 0:
        return {"error": "Limit must be 1–50 and offset must be a nonnegative integer."}
    env = {key: value for key, value in os.environ.items() if key in _ENV_KEYS}
    node = os.getenv("NETEASE_NODE_BIN") or "node"
    try:
        result = subprocess.run(
            [node, str(_BRIDGE), action, str(limit), str(offset), option],
            env=env, cwd=_BRIDGE.parent, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=24,
        )
    except FileNotFoundError:
        return {"error": "Node.js is required for the NetEase integration."}
    except subprocess.TimeoutExpired:
        return {"error": "The NetEase query timed out."}
    except OSError:
        return {"error": "The NetEase query could not be started."}
    try:
        body = json.loads(result.stdout)
    except ValueError:
        return {"error": "The NetEase query did not return usable data."}
    if not isinstance(body, dict) or (result.returncode and "error" not in body):
        return {"error": "The NetEase query did not return usable data."}
    return body


def setup_netease_mcp(mcp: FastMCP) -> None:
    @mcp.tool()
    def get_my_netease_profile() -> dict:
        """Read the signed-in NetEase Cloud Music account's nickname and profile link."""
        return _query("profile")

    @mcp.tool()
    def get_netease_recent_plays(limit: int = 20) -> dict:
        """List the signed-in user's recent NetEase Cloud Music plays in account history order."""
        return _query("recent", limit)

    @mcp.tool()
    def get_netease_liked_songs(limit: int = 20, offset: int = 0) -> dict:
        """List songs liked by the signed-in NetEase Cloud Music account."""
        return _query("likes", limit, offset)

    @mcp.tool()
    def get_netease_user_playlists(limit: int = 20, offset: int = 0) -> dict:
        """List playlists created or saved by the signed-in NetEase Cloud Music account."""
        return _query("playlists", limit, offset)

    @mcp.tool()
    def get_netease_playlist_tracks(playlist_id: int, limit: int = 20, offset: int = 0) -> dict:
        """Read tracks in a NetEase Cloud Music playlist by its numeric ID."""
        return _query("playlist_tracks", limit, offset, str(playlist_id))

    @mcp.tool()
    def get_netease_listening_rank(period: str = "week", limit: int = 20) -> dict:
        """Read the signed-in user's NetEase listening rank for a week or all time."""
        return _query("rank", limit, option=period)
