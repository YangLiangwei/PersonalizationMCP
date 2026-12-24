"""Reddit service layer used by CLI and MCP adapter."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional
from urllib.parse import quote, urlencode

import httpx
import os

from platforms.common.operations import OperationError
from platforms.reddit.reddit_token_manager import RedditTokenManager


TOKEN_PATH = str((Path(__file__).resolve().parents[1] / "platforms" / "reddit" / "reddit_tokens.json"))


async def _ensure_valid_oauth_token() -> Optional[str]:
    token_manager = RedditTokenManager(TOKEN_PATH)
    return await token_manager.get_valid_access_token_async()


async def make_reddit_api_request(endpoint: str, access_token: Optional[str] = None) -> Dict[str, Any]:
    if not access_token:
        access_token = await _ensure_valid_oauth_token()
        if not access_token:
            raise OperationError("No valid Reddit OAuth token available. Complete OAuth authentication first.")

    headers = {
        "Authorization": f"Bearer {access_token}",
        "User-Agent": "PersonalizationMCP/1.0.0 (Personal data aggregator)",
    }
    url = f"https://oauth.reddit.com{endpoint}"

    async with httpx.AsyncClient() as client:
        response = await client.get(url, headers=headers)
        response.raise_for_status()
        return response.json()


async def reddit_query(endpoint: str, access_token: str, result_key: str) -> dict[str, Any]:
    try:
        result = await make_reddit_api_request(endpoint, access_token or None)
    except (httpx.HTTPError, ValueError) as error:
        raise OperationError(f"Failed to get Reddit {result_key.replace('_', ' ')}: {error}") from error
    return {"status": "success", result_key: result}


async def reddit_user_listing(
    listing: str, access_token: str, username: str, limit: int, result_key: str, sort: str | None = None
) -> dict[str, Any]:
    if not username:
        profile = await reddit_query("/api/v1/me", access_token, "user_profile")
        username = profile["user_profile"].get("name", "")
        if not username:
            raise OperationError("Could not determine the current Reddit username.")
    params = {"limit": str(max(1, min(limit, 100)))}
    if sort is not None:
        params["sort"] = sort
    endpoint = f"/user/{quote(username, safe='')}/{listing}?{urlencode(params)}"
    return await reddit_query(endpoint, access_token, result_key)


class RedditService:
    @staticmethod
    def credentials_status() -> Dict[str, Any]:
        client_id = os.getenv("REDDIT_CLIENT_ID")
        client_secret = os.getenv("REDDIT_CLIENT_SECRET")
        if not client_id or not client_secret:
            raise OperationError("Reddit API credentials not found in config")
        return {"result": "Reddit API credentials configured."}

    @staticmethod
    def get_config() -> Dict[str, Any]:
        client_id = os.getenv("REDDIT_CLIENT_ID")
        client_secret = os.getenv("REDDIT_CLIENT_SECRET")
        redirect_uri = os.getenv("REDDIT_REDIRECT_URI")
        if not client_id or not client_secret:
            raise OperationError("Reddit API not configured")
        return {
            "status": "configured",
            "has_client_id": bool(client_id),
            "has_client_secret": bool(client_secret),
            "has_redirect_uri": bool(redirect_uri),
            "redirect_uri": redirect_uri,
        }

    @staticmethod
    async def refresh_token() -> Dict[str, Any]:
        try:
            token_manager = RedditTokenManager(TOKEN_PATH)
            tokens = token_manager.load_tokens()
            if not tokens or "refresh_token" not in tokens:
                raise OperationError("No refresh token available")

            new_access_token = await token_manager.refresh_access_token(tokens["refresh_token"])
            if new_access_token:
                return {"status": "success", "message": "✅ Reddit token refreshed successfully"}
            raise OperationError("Failed to refresh token")
        except OperationError:
            raise
        except Exception as e:
            raise OperationError(f"Token refresh failed: {str(e)}")

    @staticmethod
    async def auto_refresh_if_needed() -> Dict[str, Any]:
        try:
            token_manager = RedditTokenManager(TOKEN_PATH)
            access_token = await token_manager.get_valid_access_token_async()
            if access_token:
                return {"status": "success", "message": "✅ Reddit token is valid or has been refreshed"}
            raise OperationError("No valid token available, please re-authenticate")
        except OperationError:
            raise
        except Exception as e:
            raise OperationError(f"Auto refresh failed: {str(e)}")

    @staticmethod
    def token_status() -> Dict[str, Any]:
        try:
            token_manager = RedditTokenManager(TOKEN_PATH)
            return {"status": "success", "token_info": token_manager.get_token_status()}
        except Exception as e:
            raise OperationError(f"Failed to get token status: {str(e)}")

    @staticmethod
    async def get_current_user_profile(access_token: str = "") -> Dict[str, Any]:
        return await reddit_query("/api/v1/me", access_token, "user_profile")

    @staticmethod
    async def get_user_subreddits(access_token: str = "", limit: int = 100) -> Dict[str, Any]:
        limit = max(1, min(limit, 100))
        return await reddit_query(f"/subreddits/mine/subscriber?limit={limit}", access_token, "subreddits")
