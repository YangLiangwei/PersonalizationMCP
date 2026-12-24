"""Shared Steam operations for CLI and MCP."""

from typing import Dict

from platforms.common.operations import operation
from services import steam_queries
from services.steam_service import SteamService


@operation("credentials", credential_check=True)
def test_steam_credentials() -> str:
    """Test Steam API credentials."""
    return SteamService.credentials_status()


@operation("library")
def get_steam_library(steamid: str | None = None) -> str:
    """Get user's Steam game library with detailed statistics.

    Args:
        steamid: Optional Steam ID. If not provided, uses your own Steam ID.
    """
    return SteamService.get_library(steamid=steamid)


@operation("friends")
def get_steam_friends(steamid: str | None = None) -> str:
    """Get user's Steam friends list.

    Args:
        steamid: Optional Steam ID. If not provided, uses your own Steam ID.
    """
    return steam_queries.get_steam_friends(steamid)


@operation("my-recent-activity")
def my_steam_recent_activity() -> str:
    """Get my recent Steam gaming activity."""
    return steam_queries.my_steam_recent_activity()


@operation("profile")
def get_steam_profile(steamid: str | None = None) -> str:
    """Get Steam profile information.

    Args:
        steamid: Optional Steam ID. If not provided, uses your own Steam ID.
    """
    return SteamService.get_profile(steamid=steamid)


@operation("config")
def get_steam_config() -> str:
    """Get Steam API configuration status."""
    return steam_queries.get_steam_config()


@operation("recent-activity")
def get_steam_recent_activity(steamid: str | None = None) -> Dict:
    """Get user's recent Steam gaming activity.

    Args:
        steamid: Optional Steam ID. If not provided, uses your own Steam ID.
    """
    return SteamService.get_recent_activity(steamid=steamid)


@operation("player-summary")
def get_player_summary(steamids: str | None = None) -> Dict:
    """Get detailed player profile information including status, avatar, and location.

    Args:
        steamids: Optional comma-separated list of Steam IDs. If not provided, uses your own Steam ID.
    """
    return steam_queries.get_player_summary(steamids)


@operation("player-achievements")
def get_player_achievements(app_id: int) -> Dict:
    """Get player achievements for a specific game."""
    return steam_queries.get_player_achievements(app_id)


@operation("user-game-stats")
def get_user_game_stats(app_id: int) -> Dict:
    """Get detailed user statistics for a specific game."""
    return steam_queries.get_user_game_stats(app_id)


@operation("friends-current-games")
def get_friends_current_games() -> str:
    """Get what games your Steam friends are currently playing."""
    return steam_queries.get_friends_current_games()


@operation("compare-games-with-friend")
def compare_games_with_friend(friend_steamid: str) -> str:
    """Compare your game library with a friend's library to find common games.

    Args:
        friend_steamid: Steam ID of the friend to compare with.
    """
    return steam_queries.compare_games_with_friend(friend_steamid)


@operation("friend-game-recommendations")
def get_friend_game_recommendations(friend_steamid: str) -> str:
    """Get game recommendations based on what a friend owns but you don't.

    Args:
        friend_steamid: Steam ID of the friend to get recommendations from.
    """
    return steam_queries.get_friend_game_recommendations(friend_steamid)
