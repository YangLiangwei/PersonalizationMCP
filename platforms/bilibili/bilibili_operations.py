"""Shared Bilibili operations for CLI and MCP."""

from collections.abc import Callable
from typing import Any


from platforms.common.operations import OperationError, operation
from services.bilibili_service import BilibiliService


def _query(method: Callable[..., dict], *args: Any, page: int = 1) -> dict:
    if page < 1:
        raise OperationError("Page must be a positive integer")
    return method(*args)


@operation("credentials", credential_check=True)
def test_bilibili_credentials() -> str:
    """Check whether the local Bilibili session is valid."""
    return BilibiliService.credentials_status()


@operation("config")
def get_bilibili_config() -> str:
    """Show Bilibili provider and login status."""
    return BilibiliService.get_config()


@operation("user-info")
def get_bilibili_user_info(uid: int) -> dict:
    """Read the public profile of a Bilibili user by UID."""
    return _query(BilibiliService.get_user_info, uid)


@operation("my-profile")
def get_my_bilibili_profile() -> dict:
    """Read the signed-in user's Bilibili profile."""
    return _query(BilibiliService.get_my_profile)


@operation("following-list")
def get_bilibili_following_list(uid: int | None = None, page: int = 1) -> dict:
    """List the signed-in user's follows or another user's public follows."""
    return _query(BilibiliService.following, uid, page, page=page)


@operation("search", option_aliases=(("keyword", "-k"),))
def search_bilibili_videos(keyword: str, page: int = 1, order: str = "totalrank") -> dict:
    """Search Bilibili videos by keyword, pagination, and sort order."""
    return _query(BilibiliService.search_videos, keyword, page, order, page=page)


@operation("user-videos")
def get_bilibili_user_videos(uid: int, page: int = 1) -> dict:
    """List videos posted by a Bilibili user."""
    return _query(BilibiliService.user_videos, uid, page, page=page)


@operation("video")
def get_bilibili_video_info(bvid: str) -> dict:
    """Read video details and public engagement counts by BV ID."""
    return BilibiliService.get_video_info(bvid)


@operation("watch-history")
def get_bilibili_watch_history(page: int = 1) -> dict:
    """Read the signed-in user's Bilibili viewing history."""
    return _query(BilibiliService.watch_history, page, page=page)


@operation("favorites")
def get_bilibili_favorites(uid: int | None = None, page: int = 1) -> dict:
    """List the signed-in user's favorite folders or another user's public folders."""
    return _query(BilibiliService.favorites, uid, page, page=page)


@operation("toview-list")
def get_bilibili_toview_list() -> dict:
    """Read the signed-in user's Bilibili watch-later list."""
    return _query(BilibiliService.toview)


@operation("favorite-videos")
def get_bilibili_favorite_videos(folder_id: int, page: int = 1) -> dict:
    """List videos from a favorite folder owned by the signed-in Bilibili account."""
    return _query(BilibiliService.favorite_videos, folder_id, page, page=page)


@operation("recent-likes")
def get_bilibili_recent_likes() -> dict:
    """List videos recently liked by the signed-in Bilibili user."""
    return _query(BilibiliService.recent_interactions, "likes")


@operation("recent-coins")
def get_bilibili_recent_coins() -> dict:
    """List videos recently given coins by the signed-in Bilibili user."""
    return _query(BilibiliService.recent_interactions, "coins")
