"""YouTube service layer used by CLI and MCP adapter."""

from __future__ import annotations

import os
from typing import Dict

import httpx

from platforms.common.operations import OperationError
from services.youtube_auth_service import get_valid_oauth_token


def _youtube_request(
    endpoint: str, params: dict, *, account: bool = False, access_token: str | None = None
) -> dict:
    api_key = os.getenv("YOUTUBE_API_KEY")
    if not api_key:
        raise OperationError("YouTube API key not configured.")

    headers = None
    if account:
        token = get_valid_oauth_token(access_token)
        if not token:
            raise OperationError("YouTube OAuth2 access token required. Complete OAuth setup first.")
        headers = {"Authorization": f"Bearer {token}"}

    try:
        response = httpx.get(
            f"https://www.googleapis.com/youtube/v3/{endpoint}",
            params={**params, "key": api_key}, headers=headers,
        )
        response.raise_for_status()
        data = response.json()
    except httpx.HTTPStatusError as error:
        raise OperationError(f"YouTube {endpoint} request failed (HTTP {error.response.status_code}).") from error
    except httpx.InvalidURL as error:
        raise OperationError(f"YouTube {endpoint} request failed due to an invalid URL or proxy configuration.") from error
    except (httpx.RequestError, ValueError) as error:
        raise OperationError(f"YouTube {endpoint} request failed.") from error
    if not isinstance(data, dict) or ("items" in data and not isinstance(data["items"], list)):
        raise OperationError(f"YouTube {endpoint} returned an unexpected response.")
    return data


def _medium_thumbnail(snippet: dict) -> str | None:
    return snippet.get("thumbnails", {}).get("medium", {}).get("url")


class YouTubeService:
    @staticmethod
    def credentials_status() -> str:
        api_key = os.getenv("YOUTUBE_API_KEY")
        if not api_key:
            raise OperationError("YouTube API key not found in environment variables")
        return "YouTube API key configured."

    @staticmethod
    def get_config() -> str:
        api_key = os.getenv("YOUTUBE_API_KEY")
        return f"""YouTube API Configuration:
API Key: {'✅ Configured' if api_key else '❌ Not configured'}
Status: {'🟢 Ready for public data' if api_key else '🔴 Incomplete'}


Available Features:
✅ Video search
✅ Video details
✅ Channel information
✅ Trending videos
⚠️  User subscriptions (requires OAuth2)
⚠️  Liked videos (requires OAuth2)
⚠️  Playlists (requires OAuth2)

Note: Personal data requires OAuth2 authentication setup.
"""

    @staticmethod
    def search_videos(query: str, max_results: int = 10) -> Dict:
        if not query:
            raise OperationError("Search query is required")

        try:
            endpoint = "search"
            params = {
                "q": query,
                "part": "snippet",
                "type": "video",
                "maxResults": min(max_results, 50),
                "order": "relevance",
            }
            data = _youtube_request(endpoint, params)

            videos = []
            for item in data.get("items", []):
                desc = item["snippet"].get("description", "")
                videos.append(
                    {
                        "video_id": item["id"]["videoId"],
                        "title": item["snippet"]["title"],
                        "channel": item["snippet"]["channelTitle"],
                        "description": desc[:200] + "..." if len(desc) > 200 else desc,
                        "published_at": item["snippet"]["publishedAt"],
                        "thumbnail": item["snippet"]["thumbnails"]["medium"]["url"],
                        "url": f"https://www.youtube.com/watch?v={item['id']['videoId']}",
                    }
                )

            return {
                "query": query,
                "total_results": data.get("pageInfo", {}).get("totalResults", 0),
                "videos": videos,
            }
        except OperationError:
            raise
        except (KeyError, TypeError, ValueError) as e:
            raise OperationError(f"Failed to search videos: {str(e)}")

    @staticmethod
    def get_video_details(video_id: str) -> Dict:
        if not video_id:
            raise OperationError("Video ID is required")

        try:
            endpoint = "videos"
            params = {"id": video_id, "part": "snippet,statistics,contentDetails"}
            data = _youtube_request(endpoint, params)
            if not data.get("items"):
                raise OperationError("Video not found")

            video = data["items"][0]
            return {
                "video_id": video_id,
                "title": video["snippet"]["title"],
                "channel": video["snippet"]["channelTitle"],
                "description": video["snippet"]["description"],
                "published_at": video["snippet"]["publishedAt"],
                "duration": video["contentDetails"]["duration"],
                "view_count": video["statistics"].get("viewCount", "N/A"),
                "like_count": video["statistics"].get("likeCount", "N/A"),
                "comment_count": video["statistics"].get("commentCount", "N/A"),
                "thumbnail": video["snippet"]["thumbnails"]["high"]["url"],
                "url": f"https://www.youtube.com/watch?v={video_id}",
                "tags": video["snippet"].get("tags", []),
            }
        except OperationError:
            raise
        except (KeyError, TypeError, ValueError) as e:
            raise OperationError(f"Failed to fetch video details: {str(e)}")

    @staticmethod
    def get_channel_info(channel_id: str) -> Dict:
        if not channel_id:
            raise OperationError("Channel ID is required")

        try:
            endpoint = "channels"
            params = {"id": channel_id, "part": "snippet,statistics,contentDetails"}
            data = _youtube_request(endpoint, params)
            if not data.get("items"):
                raise OperationError("Channel not found")

            channel = data["items"][0]
            return {
                "channel_id": channel_id,
                "title": channel["snippet"]["title"],
                "description": channel["snippet"]["description"],
                "published_at": channel["snippet"]["publishedAt"],
                "subscriber_count": channel["statistics"].get("subscriberCount", "Hidden"),
                "video_count": channel["statistics"].get("videoCount", "N/A"),
                "view_count": channel["statistics"].get("viewCount", "N/A"),
                "thumbnail": channel["snippet"]["thumbnails"]["high"]["url"],
                "url": f"https://www.youtube.com/channel/{channel_id}",
                "country": channel["snippet"].get("country", "N/A"),
            }
        except OperationError:
            raise
        except (KeyError, TypeError, ValueError) as e:
            raise OperationError(f"Failed to fetch channel info: {str(e)}")

    @staticmethod
    def get_trending(region_code: str = "US", max_results: int = 10) -> Dict:
        try:
            endpoint = "videos"
            params = {
                "part": "snippet,statistics",
                "chart": "mostPopular",
                "regionCode": region_code,
                "maxResults": min(max_results, 50),
            }
            data = _youtube_request(endpoint, params)

            videos = []
            for item in data.get("items", []):
                videos.append(
                    {
                        "video_id": item["id"],
                        "title": item["snippet"]["title"],
                        "channel": item["snippet"]["channelTitle"],
                        "view_count": item["statistics"].get("viewCount", "N/A"),
                        "like_count": item["statistics"].get("likeCount", "N/A"),
                        "published_at": item["snippet"]["publishedAt"],
                        "thumbnail": item["snippet"]["thumbnails"]["medium"]["url"],
                        "url": f"https://www.youtube.com/watch?v={item['id']}",
                    }
                )

            return {"region": region_code, "trending_videos": videos}
        except OperationError:
            raise
        except (KeyError, TypeError, ValueError) as e:
            raise OperationError(f"Failed to fetch trending videos: {str(e)}")

    @staticmethod
    def get_subscriptions(access_token: str | None = None) -> dict:
        data = _youtube_request(
            "subscriptions", {"part": "snippet,contentDetails", "mine": "true", "maxResults": 50},
            account=True, access_token=access_token,
        )
        if "items" not in data:
            return {"message": "No subscriptions found"}

        subscriptions = []
        for item in data["items"]:
            snippet = item["snippet"]
            channel_id = snippet["resourceId"]["channelId"]
            subscriptions.append({
                "channel_id": channel_id,
                "channel_title": snippet["title"],
                "description": snippet.get("description", ""),
                "subscribed_at": snippet["publishedAt"],
                "thumbnail": _medium_thumbnail(snippet),
                "channel_url": f"https://www.youtube.com/channel/{channel_id}",
            })
        return {"total_subscriptions": len(subscriptions), "subscriptions": subscriptions}

    @staticmethod
    def get_playlists(access_token: str | None = None) -> dict:
        data = _youtube_request(
            "playlists", {"part": "snippet,contentDetails", "mine": "true", "maxResults": 50},
            account=True, access_token=access_token,
        )
        if "items" not in data:
            return {"message": "No playlists found"}

        playlists = []
        for item in data["items"]:
            snippet = item["snippet"]
            playlists.append({
                "playlist_id": item["id"],
                "title": snippet["title"],
                "description": snippet.get("description", ""),
                "created_at": snippet["publishedAt"],
                "video_count": item["contentDetails"]["itemCount"],
                "thumbnail": _medium_thumbnail(snippet),
                "url": f"https://www.youtube.com/playlist?list={item['id']}",
            })
        return {"total_playlists": len(playlists), "playlists": playlists}

    @staticmethod
    def get_liked_videos(access_token: str | None = None, max_results: int = 20) -> dict:
        if max_results < 1:
            raise OperationError("max_results must be positive.")
        data = _youtube_request(
            "videos", {"part": "snippet,statistics", "myRating": "like", "maxResults": min(max_results, 50)},
            account=True, access_token=access_token,
        )
        if "items" not in data:
            return {"message": "No liked videos found"}

        liked = []
        for item in data["items"]:
            snippet = item["snippet"]
            stats = item.get("statistics", {})
            liked.append({
                "video_id": item["id"],
                "title": snippet["title"],
                "channel": snippet["channelTitle"],
                "published_at": snippet["publishedAt"],
                "view_count": stats.get("viewCount", "N/A"),
                "like_count": stats.get("likeCount", "N/A"),
                "thumbnail": _medium_thumbnail(snippet),
                "url": f"https://www.youtube.com/watch?v={item['id']}",
            })
        return {"total_liked_videos": len(liked), "liked_videos": liked}
