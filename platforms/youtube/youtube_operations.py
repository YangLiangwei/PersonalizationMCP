"""Shared YouTube operations for CLI and MCP."""

from typing import Dict

from platforms.common.operations import operation
from services import youtube_auth_service
from services.youtube_service import YouTubeService


@operation("credentials", credential_check=True)
def test_youtube_credentials() -> str:
    """Test YouTube API credentials."""
    return YouTubeService.credentials_status()


@operation("refresh-token")
def refresh_youtube_token() -> Dict:
    """手动刷新YouTube访问令牌"""
    return youtube_auth_service.refresh_youtube_token()


@operation("auto-refresh-token-if-needed")
def auto_refresh_youtube_token_if_needed() -> Dict:
    """自动检查并刷新YouTube访问令牌（如果需要的话）"""
    return youtube_auth_service.auto_refresh_youtube_token_if_needed()


@operation("token-status")
def get_youtube_token_status() -> Dict:
    """获取YouTube令牌状态信息"""
    return youtube_auth_service.get_youtube_token_status()


@operation("setup-oauth")
def setup_youtube_oauth(client_id: str, client_secret: str) -> Dict:
    """
    设置YouTube OAuth2认证（首次认证）

    Args:
        client_id: Google OAuth2 Client ID
        client_secret: Google OAuth2 Client Secret

    Returns:
        包含认证状态和下一步操作的字典
    """
    return youtube_auth_service.setup_youtube_oauth(client_id, client_secret)


@operation("complete-oauth")
def complete_youtube_oauth(client_id: str, client_secret: str, device_code: str) -> Dict:
    """
    完成YouTube OAuth2认证（获取令牌）

    Args:
        client_id: Google OAuth2 Client ID
        client_secret: Google OAuth2 Client Secret
        device_code: 从setup_youtube_oauth获得的设备代码

    Returns:
        认证完成状态
    """
    return youtube_auth_service.complete_youtube_oauth(client_id, client_secret, device_code)


@operation("subscriptions")
def get_youtube_subscriptions(access_token: str | None = None) -> Dict:
    """Get user's YouTube channel subscriptions (requires OAuth2 access token)."""
    return YouTubeService.get_subscriptions(access_token)


@operation("playlists")
def get_youtube_playlists(access_token: str | None = None) -> Dict:
    """Get user's YouTube playlists (requires OAuth2 access token)."""
    return YouTubeService.get_playlists(access_token)


@operation("liked-videos")
def get_youtube_liked_videos(access_token: str | None = None, max_results: int = 20) -> Dict:
    """Get user's liked YouTube videos (requires OAuth2 access token)."""
    return YouTubeService.get_liked_videos(access_token, max_results)


@operation("search", option_aliases=(("query", "-q"),))
def search_youtube_videos(query: str, max_results: int = 10) -> Dict:
    """Search YouTube videos by query."""
    return YouTubeService.search_videos(query=query, max_results=max_results)


@operation("video-details")
def get_video_details(video_id: str) -> Dict:
    """Get detailed information about a specific YouTube video."""
    return YouTubeService.get_video_details(video_id=video_id)


@operation("channel-info")
def get_channel_info(channel_id: str) -> Dict:
    """Get information about a YouTube channel."""
    return YouTubeService.get_channel_info(channel_id=channel_id)


@operation("trending")
def get_trending_videos(region_code: str = "US", max_results: int = 10) -> Dict:
    """Get trending YouTube videos for a specific region."""
    return YouTubeService.get_trending(region_code=region_code, max_results=max_results)


@operation("config")
def get_youtube_config() -> str:
    """Get YouTube API configuration status."""
    return YouTubeService.get_config()
