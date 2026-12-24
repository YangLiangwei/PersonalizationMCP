"""Steam service layer used by CLI and MCP adapter."""

from __future__ import annotations

import os
from typing import Dict, Any

import httpx

from platforms.common.operations import OperationError


class SteamService:
    @staticmethod
    def request(url: str, params: dict, timeout: float = 6) -> httpx.Response:
        proxy = os.getenv("STEAM_HTTPS_PROXY") or None
        response = httpx.get(url, params=params, proxy=proxy, timeout=timeout)
        response.raise_for_status()
        return response

    @staticmethod
    def account() -> tuple[str, str]:
        key = os.getenv("STEAM_API_KEY")
        steam_id = os.getenv("STEAM_USER_ID")
        if not key or not steam_id:
            raise OperationError("Steam API credentials not configured")
        return key, steam_id

    @staticmethod
    def fetch(path: str, key: str, params: dict, *, timeout: float = 6) -> dict:
        try:
            response = SteamService.request(
                f"https://api.steampowered.com/{path}/",
                {"key": key, "format": "json", **params},
                timeout=timeout,
            )
            data = response.json()
        except httpx.HTTPStatusError as error:
            raise OperationError(f"Steam request failed (HTTP {error.response.status_code}).") from error
        except httpx.InvalidURL as error:
            raise OperationError("Steam request failed due to an invalid URL or proxy configuration.") from error
        except (httpx.HTTPError, ValueError) as error:
            raise OperationError(f"Steam request failed: {error}") from error
        if not isinstance(data, dict):
            raise OperationError("Steam returned an unexpected response.")
        return data

    @staticmethod
    def player_summaries(key: str, steam_ids: str, *, timeout: float = 6) -> list | None:
        data = SteamService.fetch("ISteamUser/GetPlayerSummaries/v0002", key, {"steamids": steam_ids}, timeout=timeout)
        section = data.get("response")
        players = section.get("players") if isinstance(section, dict) else None
        return players if isinstance(players, list) else None

    @staticmethod
    def owned_games(key: str, steam_id: str, *, include_free: bool = False, timeout: float = 6) -> list | None:
        params = {"steamid": steam_id, "include_appinfo": 1}
        if include_free:
            params["include_played_free_games"] = 1
        data = SteamService.fetch("IPlayerService/GetOwnedGames/v0001", key, params, timeout=timeout)
        section = data.get("response")
        games = section.get("games") if isinstance(section, dict) else None
        return games if isinstance(games, list) else None

    @staticmethod
    def recent_activity(key: str, steam_id: str, *, timeout: float = 6) -> dict:
        return SteamService.fetch(
            "IPlayerService/GetRecentlyPlayedGames/v0001", key, {"steamid": steam_id}, timeout=timeout
        )

    @staticmethod
    def friend_list(key: str, steam_id: str, *, timeout: float = 6) -> list | None:
        data = SteamService.fetch(
            "ISteamUser/GetFriendList/v0001", key, {"steamid": steam_id, "relationship": "friend"}, timeout=timeout
        )
        section = data.get("friendslist")
        friends = section.get("friends") if isinstance(section, dict) else None
        return friends if isinstance(friends, list) else None

    @staticmethod
    def credentials_status() -> str:
        steam_key = os.getenv("STEAM_API_KEY")
        steam_id = os.getenv("STEAM_USER_ID")

        if not steam_key or not steam_id:
            raise OperationError("Steam API credentials not found in environment variables")
        return "Steam API credentials configured."

    @staticmethod
    def get_library(steamid: str | None = None) -> str:
        steam_key, user_steam_id = SteamService.account()

        target_steamid = steamid or user_steam_id
        try:
            games = SteamService.owned_games(steam_key, target_steamid, include_free=True, timeout=10)
            if not games:
                return "No games found or profile is private"

            games_sorted = sorted(games, key=lambda x: x.get("playtime_forever", 0), reverse=True)
            total_games = len(games_sorted)
            total_playtime = sum(game.get("playtime_forever", 0) for game in games_sorted)
            recent_games = [g for g in games_sorted if g.get("playtime_2weeks", 0) > 0]

            library_info = f"""Steam Game Library (Detailed):
Total Games: {total_games}
Total Playtime: {round(total_playtime / 60, 1)} hours
Average Hours per Game: {round((total_playtime / 60) / max(total_games, 1), 1)}

Top 10 Most Played Games:
"""
            for i, game in enumerate(games_sorted[:10], 1):
                hours = round(game.get("playtime_forever", 0) / 60, 1)
                library_info += f"{i}. {game.get('name')} - {hours} hours\n"

            if recent_games:
                library_info += f"\nRecently Active Games ({len(recent_games)}):\n"
                for game in recent_games[:5]:
                    recent_hours = round(game.get("playtime_2weeks", 0) / 60, 1)
                    total_hours = round(game.get("playtime_forever", 0) / 60, 1)
                    library_info += f"- {game.get('name')} - {recent_hours}h (2 weeks), {total_hours}h (total)\n"

            return library_info
        except OperationError:
            raise
        except Exception as e:
            raise OperationError(f"Error fetching Steam library: {str(e)}")

    @staticmethod
    def get_profile(steamid: str | None = None) -> str:
        steam_key, user_steam_id = SteamService.account()

        target_steamid = steamid or user_steam_id
        try:
            players = SteamService.player_summaries(steam_key, target_steamid)
            if not players:
                raise OperationError("Profile information not available")

            player = players[0]
            persona_states = {
                0: "Offline", 1: "Online", 2: "Busy", 3: "Away",
                4: "Snooze", 5: "Looking to trade", 6: "Looking to play"
            }
            return f"""Steam Profile Information:
Name: {player.get('personaname')}
Status: {persona_states.get(player.get('personastate', 0), 'Unknown')}
Profile: {player.get('profileurl')}
Real Name: {player.get('realname', 'Not set')}
Country: {player.get('loccountrycode', 'Not set')}
Currently Playing: {player.get('gameextrainfo', 'Nothing')}
Profile Visibility: {'Public' if player.get('communityvisibilitystate') == 3 else 'Private'}
"""
        except OperationError:
            raise
        except Exception as e:
            raise OperationError(f"Error fetching profile: {str(e)}")

    @staticmethod
    def get_recent_activity(steamid: str | None = None) -> Dict[str, Any]:
        steam_key, user_steam_id = SteamService.account()

        target_steamid = steamid or user_steam_id
        data = SteamService.recent_activity(steam_key, target_steamid, timeout=10)
        activity = data.get("response") if isinstance(data, dict) else None
        if not isinstance(activity, dict):
            raise OperationError("Steam recent activity is unavailable")
        games = activity.get("games")
        if isinstance(games, list):
            return {
                "steamid": target_steamid,
                "recent_games": games,
                "total_recent_games": activity.get("total_count", len(games)),
            }
        if activity.get("total_count") != 0:
            raise OperationError("Steam recent activity is unavailable")
        return {"steamid": target_steamid, "message": "No recent activity found"}
