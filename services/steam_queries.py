"""Steam account queries and friend library comparisons."""

import datetime
import os
from typing import Dict

from platforms.common.operations import OperationError
from services.steam_service import SteamService


def get_steam_friends(steamid: str | None = None) -> str:
    """Get user's Steam friends list.

    Args:
        steamid: Optional Steam ID. If not provided, uses your own Steam ID.
    """
    steam_key, user_steam_id = SteamService.account()

    # Use provided steamid or default to user's own Steam ID
    target_steamid = steamid if steamid else user_steam_id

    try:
        friends = SteamService.friend_list(steam_key, target_steamid)
        if friends is not None:
            friends_info = f"""Steam Friends List:
Total Friends: {len(friends)}

Friend Steam IDs (first 10):
"""
            for i, friend in enumerate(friends[:10], 1):
                friend_since = friend.get("friend_since", 0)
                if friend_since > 0:
                    date_added = datetime.datetime.fromtimestamp(friend_since).strftime("%Y-%m-%d")
                    friends_info += f"{i}. {friend.get('steamid')} (friends since {date_added})\n"
                else:
                    friends_info += f"{i}. {friend.get('steamid')}\n"

            if len(friends) > 10:
                friends_info += f"... and {len(friends) - 10} more friends"

            return friends_info
        else:
            return "Friends list is private or empty"

    except OperationError:
        raise
    except Exception as e:
        raise OperationError(f"Error fetching friends list: {str(e)}")


def my_steam_recent_activity() -> str:
    """Get my recent Steam gaming activity."""
    steam_key, steam_id = SteamService.account()

    try:
        data = SteamService.recent_activity(steam_key, steam_id)
        games = data.get("response", {}).get("games")
        if isinstance(games, list):
            activity_info = f"""My Recent Steam Activity:
Total Games Played (last 2 weeks): {len(games)}

Games and Playtime:
"""
            for i, game in enumerate(games, 1):
                recent_hours = round(game.get("playtime_2weeks", 0) / 60, 1)
                total_hours = round(game.get("playtime_forever", 0) / 60, 1)
                activity_info += f"{i}. {game.get('name')}\n"
                activity_info += f"   - Recent: {recent_hours}h (2 weeks)\n"
                activity_info += f"   - Total: {total_hours}h (all time)\n\n"

            return activity_info
        else:
            return "No recent gaming activity found"

    except OperationError:
        raise
    except Exception as e:
        raise OperationError(f"Error fetching recent activity: {str(e)}")


def get_steam_config() -> str:
    """Get Steam API configuration status."""
    steam_key = os.getenv("STEAM_API_KEY")
    steam_id = os.getenv("STEAM_USER_ID")

    config_info = f"""Steam API Configuration:
API Key: {'✅ Configured' if steam_key else '❌ Not configured'}
Steam ID: {'✅ Configured' if steam_id else '❌ Not configured'}
Status: {'🟢 Ready' if steam_key and steam_id else '🔴 Incomplete'}

Steam ID: {steam_id if steam_id else 'Not set'}
"""
    return config_info


def get_player_summary(steamids: str | None = None) -> Dict:
    """Get detailed player profile information including status, avatar, and location.

    Args:
        steamids: Optional comma-separated list of Steam IDs. If not provided, uses your own Steam ID.
    """
    steam_key, user_steam_id = SteamService.account()

    # Use provided steamids or default to user's own Steam ID
    target_steamids = steamids if steamids else user_steam_id

    try:
        players = SteamService.player_summaries(steam_key, target_steamids)
        if players:
            # Convert persona state to readable format
            persona_states = {
                0: "Offline", 1: "Online", 2: "Busy", 3: "Away",
                4: "Snooze", 5: "Looking to trade", 6: "Looking to play"
            }

            results = []
            for player in players:
                player_info = {
                    "steam_id": player.get("steamid"),
                    "persona_name": player.get("personaname"),
                    "profile_url": player.get("profileurl"),
                    "avatar": player.get("avatarfull"),
                    "status": persona_states.get(player.get("personastate", 0), "Unknown"),
                    "profile_visibility": "Public" if player.get("communityvisibilitystate") == 3 else "Private",
                    "real_name": player.get("realname"),
                    "country": player.get("loccountrycode"),
                    "state": player.get("locstatecode"),
                    "account_created": player.get("timecreated"),
                    "last_logoff": player.get("lastlogoff"),
                    "current_game": player.get("gameextrainfo"),
                    "game_id": player.get("gameid")
                }
                results.append(player_info)

            # If only one player requested, return single object; otherwise return list
            if len(results) == 1 and not steamids:
                return results[0]
            else:
                return {
                    "players": results,
                    "total_players": len(results)
                }
        else:
            raise OperationError("Player(s) not found")

    except OperationError:
        raise
    except Exception as e:
        raise OperationError(f"Failed to fetch player summary: {str(e)}")


def get_player_achievements(app_id: int) -> Dict:
    """Get player achievements for a specific game."""
    steam_key, steam_id = SteamService.account()

    try:
        data = SteamService.fetch("ISteamUserStats/GetPlayerAchievements/v0001", steam_key, {"steamid": steam_id, "appid": app_id})
        if "playerstats" in data and "achievements" in data["playerstats"]:
            achievements = data["playerstats"]["achievements"]
            achieved_count = sum(1 for ach in achievements if ach.get("achieved") == 1)

            return {
                "game_name": data["playerstats"].get("gameName"),
                "total_achievements": len(achievements),
                "achieved_count": achieved_count,
                "completion_rate": round((achieved_count / len(achievements)) * 100, 1) if achievements else 0,
                "recent_achievements": [ach for ach in achievements if ach.get("achieved") == 1][:5]
            }
        else:
            raise OperationError("No achievement data found for this game")

    except OperationError:
        raise
    except Exception as e:
        raise OperationError(f"Failed to fetch achievements: {str(e)}")


def get_user_game_stats(app_id: int) -> Dict:
    """Get detailed user statistics for a specific game."""
    steam_key, steam_id = SteamService.account()

    try:
        data = SteamService.fetch("ISteamUserStats/GetUserStatsForGame/v0002", steam_key, {"steamid": steam_id, "appid": app_id})
        if "playerstats" in data:
            stats = data["playerstats"]
            return {
                "game_name": stats.get("gameName"),
                "achievements": stats.get("achievements", []),
                "stats": stats.get("stats", []),
                "summary": f"Game statistics for {stats.get('gameName', 'Unknown Game')}"
            }
        else:
            raise OperationError("No statistics found for this game")

    except OperationError:
        raise
    except Exception as e:
        raise OperationError(f"Failed to fetch game stats: {str(e)}")


def get_friends_current_games() -> str:
    """Get what games your Steam friends are currently playing."""
    steam_key, user_steam_id = SteamService.account()

    try:
        friends = SteamService.friend_list(steam_key, user_steam_id, timeout=8)
        if not friends:
            return "No friends found or friends list is private"

        friend_ids = ",".join(friend["steamid"] for friend in friends[:20])
        players = SteamService.player_summaries(steam_key, friend_ids, timeout=8)
        if players is None:
            raise OperationError("Could not fetch friends' current status")

        currently_playing = []
        online_friends = []

        persona_states = {
            0: "Offline", 1: "Online", 2: "Busy", 3: "Away",
            4: "Snooze", 5: "Looking to trade", 6: "Looking to play"
        }

        for player in players:
            status = persona_states.get(player.get("personastate", 0), "Unknown")
            if player.get("gameextrainfo"):
                currently_playing.append({
                    "name": player.get("personaname"),
                    "game": player.get("gameextrainfo"),
                    "status": status
                })
            elif player.get("personastate", 0) > 0:  # Online but not playing
                online_friends.append({
                    "name": player.get("personaname"),
                    "status": status
                })

        result = f"Friends' Current Gaming Activity:\n\n"

        if currently_playing:
            result += f"🎮 Friends Currently Playing ({len(currently_playing)}):\n"
            for friend in currently_playing:
                result += f"• {friend['name']} - {friend['game']} ({friend['status']})\n"
            result += "\n"

        if online_friends:
            result += f"🟢 Online Friends Not Gaming ({len(online_friends)}):\n"
            for friend in online_friends[:10]:  # Show first 10
                result += f"• {friend['name']} ({friend['status']})\n"
            result += "\n"

        if not currently_playing and not online_friends:
            result += "No friends are currently online or playing games.\n"

        result += f"Total friends checked: {len(players)}"
        return result

    except OperationError:
        raise
    except Exception as e:
        raise OperationError(f"Error fetching friends' current games: {str(e)}")


def _friend_libraries(steam_key: str, user_id: str, friend_id: str) -> tuple[list, list, str]:
    your_games = SteamService.owned_games(steam_key, user_id)
    friend_games = SteamService.owned_games(steam_key, friend_id)
    if your_games is None or friend_games is None:
        raise OperationError("Could not access game libraries (profiles may be private)")
    players = SteamService.player_summaries(steam_key, friend_id)
    friend_name = players[0].get("personaname", "Unknown") if players else "Unknown"
    return your_games, friend_games, friend_name


def compare_games_with_friend(friend_steamid: str) -> str:
    """Compare your game library with a friend's library to find common games.

    Args:
        friend_steamid: Steam ID of the friend to compare with.
    """
    steam_key, user_steam_id = SteamService.account()

    if not friend_steamid:
        raise OperationError("Friend's Steam ID is required")

    try:
        yours, theirs, friend_name = _friend_libraries(steam_key, user_steam_id, friend_steamid)
        your_games = {game["appid"]: game for game in yours}
        friend_games = {game["appid"]: game for game in theirs}

        # Find common games
        common_app_ids = set(your_games.keys()) & set(friend_games.keys())
        common_games = []

        for app_id in common_app_ids:
            your_game = your_games[app_id]
            friend_game = friend_games[app_id]
            common_games.append({
                "name": your_game.get("name", "Unknown Game"),
                "your_hours": round(your_game.get("playtime_forever", 0) / 60, 1),
                "friend_hours": round(friend_game.get("playtime_forever", 0) / 60, 1)
            })

        # Sort by combined playtime
        common_games.sort(key=lambda x: x["your_hours"] + x["friend_hours"], reverse=True)

        result = f"Game Library Comparison with {friend_name}:\n\n"
        result += f"Your Games: {len(your_games)}\n"
        result += f"{friend_name}'s Games: {len(friend_games)}\n"
        result += f"Common Games: {len(common_games)}\n\n"

        if common_games:
            result += "Top Common Games (by combined playtime):\n"
            for i, game in enumerate(common_games[:15], 1):
                result += f"{i}. {game['name']}\n"
                result += f"   You: {game['your_hours']}h | {friend_name}: {game['friend_hours']}h\n"
        else:
            result += "No common games found.\n"

        return result

    except OperationError:
        raise
    except Exception as e:
        raise OperationError(f"Error comparing game libraries: {str(e)}")


def get_friend_game_recommendations(friend_steamid: str) -> str:
    """Get game recommendations based on what a friend owns but you don't.

    Args:
        friend_steamid: Steam ID of the friend to get recommendations from.
    """
    steam_key, user_steam_id = SteamService.account()

    if not friend_steamid:
        raise OperationError("Friend's Steam ID is required")

    try:
        your_games, friend_games, friend_name = _friend_libraries(steam_key, user_steam_id, friend_steamid)
        your_app_ids = {game["appid"] for game in your_games}

        # Find games friend has but you don't
        recommendations = []
        for game in friend_games:
            if game["appid"] not in your_app_ids:
                hours = round(game.get("playtime_forever", 0) / 60, 1)
                if hours > 0:  # Only recommend games the friend actually played
                    recommendations.append({
                        "name": game.get("name", "Unknown Game"),
                        "friend_hours": hours
                    })

        # Sort by friend's playtime
        recommendations.sort(key=lambda x: x["friend_hours"], reverse=True)

        result = f"Game Recommendations from {friend_name}:\n\n"
        result += f"Games {friend_name} owns but you don't: {len(recommendations)}\n\n"

        if recommendations:
            result += f"Top Recommendations (games {friend_name} played most):\n"
            for i, game in enumerate(recommendations[:20], 1):
                result += f"{i}. {game['name']} ({game['friend_hours']}h played by {friend_name})\n"
        else:
            result += f"No recommendations found - you might already own all of {friend_name}'s played games!\n"

        return result

    except OperationError:
        raise
    except Exception as e:
        raise OperationError(f"Error getting game recommendations: {str(e)}")
