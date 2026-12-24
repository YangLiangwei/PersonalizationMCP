"""Shared NetEase Cloud Music operations for CLI and MCP."""

from platforms.common.operations import operation
from services.netease_service import query


@operation("credentials", credential_check=True)
def test_netease_credentials() -> dict:
    """Verify the locally signed-in NetEase account."""
    query("profile")
    return {"message": "NetEase Cloud Music login verified."}


@operation("profile")
def get_my_netease_profile() -> dict:
    """Read the signed-in NetEase Cloud Music account's nickname and profile link."""
    return query("profile")


@operation("recent")
def get_netease_recent_plays(limit: int = 20) -> dict:
    """List the signed-in user's recent NetEase Cloud Music plays in account history order."""
    return query("recent", limit)


@operation("liked-songs")
def get_netease_liked_songs(limit: int = 20, offset: int = 0) -> dict:
    """List songs liked by the signed-in NetEase Cloud Music account."""
    return query("likes", limit, offset)


@operation("playlists")
def get_netease_user_playlists(limit: int = 20, offset: int = 0) -> dict:
    """List playlists created or saved by the signed-in NetEase Cloud Music account."""
    return query("playlists", limit, offset)


@operation("playlist-tracks")
def get_netease_playlist_tracks(playlist_id: int, limit: int = 20, offset: int = 0) -> dict:
    """Read tracks in a NetEase Cloud Music playlist by its numeric ID."""
    return query("playlist_tracks", limit, offset, str(playlist_id))


@operation("listening-rank")
def get_netease_listening_rank(period: str = "week", limit: int = 20) -> dict:
    """Read the signed-in user's NetEase listening rank for a week or all time."""
    return query("rank", limit, option=period)
