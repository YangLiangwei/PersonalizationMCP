"""Shared Reddit operations for CLI and MCP."""

from typing import Dict, Any
import os
from .reddit_oauth_helper import RedditOAuthHelper
from .reddit_token_manager import RedditTokenManager
from platforms.common.operations import OperationError, operation
from services.reddit_service import TOKEN_PATH, RedditService, reddit_query, reddit_user_listing


@operation("credentials", credential_check=True)
def test_reddit_credentials(random_string: str = "") -> Dict[str, Any]:
    """Test Reddit API credentials."""
    return RedditService.credentials_status()


@operation("config")
def get_reddit_config(random_string: str = "") -> Dict[str, Any]:
    """Get Reddit API configuration status."""
    return RedditService.get_config()


@operation("setup-oauth")
def setup_reddit_oauth(client_id: str, client_secret: str, redirect_uri: str = "") -> Dict[str, Any]:
    """
    Setup Reddit OAuth2 authentication (initial authentication).

    Args:
        client_id: Reddit Client ID
        client_secret: Reddit Client Secret
        redirect_uri: Optional redirect URI (defaults to environment variable or http://localhost:8888/callback)
    """
    # Use provided redirect_uri or get from environment or use default
    if not redirect_uri:
        redirect_uri = os.getenv("REDDIT_REDIRECT_URI", "http://localhost:8888/callback")

    try:
        oauth_helper = RedditOAuthHelper(client_id, client_secret, redirect_uri)
        auth_data = oauth_helper.generate_auth_url()

        return {
            "status": "success",
            "message": "Please visit the following URL to authorize the application:",
            "authorization_url": auth_data["auth_url"],
            "redirect_uri": auth_data["redirect_uri"],
            "state": auth_data["state"],
            "next_step": "After authorization, you'll be redirected to a URL with a 'code' parameter. Copy that code and use complete_reddit_oauth function."
        }
    except Exception as e:
        raise OperationError(f"Failed to setup Reddit OAuth: {str(e)}")


@operation("complete-oauth")
async def complete_reddit_oauth(client_id: str, client_secret: str, authorization_code: str, redirect_uri: str = "") -> Dict[str, Any]:
    """
    Complete Reddit OAuth2 authentication (get tokens).

    Args:
        client_id: Reddit Client ID
        client_secret: Reddit Client Secret
        authorization_code: Authorization code from Reddit callback
        redirect_uri: Optional redirect URI (should match the one used in setup_reddit_oauth)
    """
    # Use provided redirect_uri or get from environment or use default
    if not redirect_uri:
        redirect_uri = os.getenv("REDDIT_REDIRECT_URI", "http://localhost:8888/callback")

    try:
        oauth_helper = RedditOAuthHelper(client_id, client_secret, redirect_uri)

        # Exchange code for tokens
        tokens = await oauth_helper.exchange_code_for_tokens(authorization_code)

        # Save tokens
        token_manager = RedditTokenManager(TOKEN_PATH)
        token_manager.save_tokens(tokens)

        return {
            "status": "success",
            "message": "✅ Reddit OAuth authentication completed successfully!",
            "tokens_saved": True
        }
    except Exception as e:
        raise OperationError(f"Failed to complete Reddit OAuth: {str(e)}")


@operation("refresh-token")
async def refresh_reddit_token(random_string: str = "") -> Dict[str, Any]:
    """Manually refresh Reddit access token."""
    return await RedditService.refresh_token()


@operation("auto-refresh-token-if-needed")
async def auto_refresh_reddit_token_if_needed(random_string: str = "") -> Dict[str, Any]:
    """Auto check and refresh Reddit access token if needed."""
    return await RedditService.auto_refresh_if_needed()


@operation("token-status")
def get_reddit_token_status(random_string: str = "") -> Dict[str, Any]:
    """Get Reddit token status information."""
    return RedditService.token_status()


@operation("profile")
async def get_reddit_current_user_profile(access_token: str = "") -> Dict[str, Any]:
    """Get current user's Reddit profile information."""
    return await RedditService.get_current_user_profile(access_token=access_token)


@operation("subreddits")
async def get_user_subreddits(access_token: str = "", limit: int = 100) -> Dict[str, Any]:
    """
    Get user's subscribed subreddits.

    Args:
        access_token: Optional access token
        limit: Number of subreddits to return (1-100, default 100)
    """
    return await RedditService.get_user_subreddits(access_token=access_token, limit=limit)


@operation("user-trophies")
async def get_user_trophies(access_token: str = "") -> Dict[str, Any]:
    """Get current user's Reddit trophies and achievements."""
    return await reddit_query("/api/v1/me/trophies", access_token, "trophies")


@operation("user-preferences")
async def get_user_preferences(access_token: str = "") -> Dict[str, Any]:
    """Get current user's Reddit preferences and settings."""
    return await reddit_query("/api/v1/me/prefs", access_token, "preferences")


@operation("user-karma-breakdown")
async def get_user_karma_breakdown(access_token: str = "") -> Dict[str, Any]:
    """Get user's karma breakdown by subreddit."""
    return await reddit_query("/api/v1/me/karma", access_token, "karma_breakdown")


@operation("moderated-subreddits")
async def get_moderated_subreddits(access_token: str = "", limit: int = 100) -> Dict[str, Any]:
    """
    Get subreddits where user is a moderator.

    Args:
        access_token: Optional access token
        limit: Number of subreddits to return (1-100, default 100)
    """
    limit = max(1, min(limit, 100))
    return await reddit_query(f"/subreddits/mine/moderator?limit={limit}", access_token, "moderated_subreddits")


@operation("contributor-subreddits")
async def get_contributor_subreddits(access_token: str = "", limit: int = 100) -> Dict[str, Any]:
    """
    Get subreddits where user has contributor permissions.

    Args:
        access_token: Optional access token
        limit: Number of subreddits to return (1-100, default 100)
    """
    limit = max(1, min(limit, 100))
    return await reddit_query(f"/subreddits/mine/contributor?limit={limit}", access_token, "contributor_subreddits")


@operation("user-submitted-posts")
async def get_user_submitted_posts(username: str = "", access_token: str = "", limit: int = 100, sort: str = "new") -> Dict[str, Any]:
    """
    Get user's submitted posts.

    Args:
        username: Username (optional, defaults to current user)
        access_token: Optional access token
        limit: Number of posts to return (1-100, default 100)
        sort: Sort order (new, hot, top, default: new)
    """
    return await reddit_user_listing("submitted", access_token, username, limit, "submitted_posts", sort=sort)


@operation("user-comments")
async def get_user_comments(username: str = "", access_token: str = "", limit: int = 100, sort: str = "new") -> Dict[str, Any]:
    """
    Get user's comments.

    Args:
        username: Username (optional, defaults to current user)
        access_token: Optional access token
        limit: Number of comments to return (1-100, default 100)
        sort: Sort order (new, hot, top, default: new)
    """
    return await reddit_user_listing("comments", access_token, username, limit, "comments", sort=sort)


@operation("user-overview")
async def get_user_overview(username: str = "", access_token: str = "", limit: int = 100, sort: str = "new") -> Dict[str, Any]:
    """
    Get user's posts and comments overview (mixed timeline).

    Args:
        username: Username (optional, defaults to current user)
        access_token: Optional access token
        limit: Number of items to return (1-100, default 100)
        sort: Sort order (new, hot, top, default: new)
    """
    return await reddit_user_listing("overview", access_token, username, limit, "overview", sort=sort)


@operation("saved-content")
async def get_saved_content(username: str = "", access_token: str = "", limit: int = 100) -> Dict[str, Any]:
    """
    Get user's saved posts and comments.

    Args:
        username: Username (optional, defaults to current user)
        access_token: Optional access token
        limit: Number of items to return (1-100, default 100)
    """
    return await reddit_user_listing("saved", access_token, username, limit, "saved_content")


@operation("hidden-posts")
async def get_hidden_posts(username: str = "", access_token: str = "", limit: int = 100) -> Dict[str, Any]:
    """
    Get user's hidden posts.

    Args:
        username: Username (optional, defaults to current user)
        access_token: Optional access token
        limit: Number of items to return (1-100, default 100)
    """
    return await reddit_user_listing("hidden", access_token, username, limit, "hidden_posts")


@operation("upvoted-content")
async def get_upvoted_content(username: str = "", access_token: str = "", limit: int = 100) -> Dict[str, Any]:
    """
    Get user's upvoted posts.

    Args:
        username: Username (optional, defaults to current user)
        access_token: Optional access token
        limit: Number of items to return (1-100, default 100)
    """
    return await reddit_user_listing("upvoted", access_token, username, limit, "upvoted_content")


@operation("downvoted-content")
async def get_downvoted_content(username: str = "", access_token: str = "", limit: int = 100) -> Dict[str, Any]:
    """
    Get user's downvoted posts.

    Args:
        username: Username (optional, defaults to current user)
        access_token: Optional access token
        limit: Number of items to return (1-100, default 100)
    """
    return await reddit_user_listing("downvoted", access_token, username, limit, "downvoted_content")


@operation("inbox-messages")
async def get_inbox_messages(access_token: str = "", limit: int = 100) -> Dict[str, Any]:
    """
    Get user's inbox messages (requires privatemessages scope).

    Args:
        access_token: Optional access token
        limit: Number of messages to return (1-100, default 100)
    """
    limit = max(1, min(limit, 100))
    return await reddit_query(f"/message/inbox?limit={limit}", access_token, "inbox_messages")


@operation("unread-messages")
async def get_unread_messages(access_token: str = "", limit: int = 100) -> Dict[str, Any]:
    """
    Get user's unread messages (requires privatemessages scope).

    Args:
        access_token: Optional access token
        limit: Number of messages to return (1-100, default 100)
    """
    limit = max(1, min(limit, 100))
    return await reddit_query(f"/message/unread?limit={limit}", access_token, "unread_messages")


@operation("sent-messages")
async def get_sent_messages(access_token: str = "", limit: int = 100) -> Dict[str, Any]:
    """
    Get user's sent messages (requires privatemessages scope).

    Args:
        access_token: Optional access token
        limit: Number of messages to return (1-100, default 100)
    """
    limit = max(1, min(limit, 100))
    return await reddit_query(f"/message/sent?limit={limit}", access_token, "sent_messages")
