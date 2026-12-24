"""
Reddit token management system.

This module handles Reddit OAuth2 token storage, retrieval, and automatic refresh.
"""

import asyncio
import logging
import json
import os
import time
from typing import Dict, Any, Optional
from pathlib import Path

from services.private_files import write_private_json


logger = logging.getLogger(__name__)


class RedditTokenManager:
    """Manages Reddit OAuth2 tokens with automatic refresh."""
    
    def __init__(self, token_file: str = "platforms/reddit/reddit_tokens.json"):
        """
        Initialize token manager.
        
        Args:
            token_file: Path to token storage file
        """
        self.token_file = Path(token_file)
        self.token_file.parent.mkdir(parents=True, exist_ok=True)
    
    def save_tokens(self, token_data: Dict[str, Any]) -> None:
        """
        Save tokens to file.
        
        Args:
            token_data: Token response from Reddit API
        """
        # Add expiration timestamp
        if "expires_in" in token_data:
            token_data["expires_at"] = time.time() + token_data["expires_in"]
        
        # Add refresh timestamp
        token_data["refreshed_at"] = time.time()
        
        write_private_json(self.token_file, token_data)
    
    def load_tokens(self) -> Optional[Dict[str, Any]]:
        """
        Load tokens from file.
        
        Returns:
            Token data or None if not found
        """
        if not self.token_file.exists():
            return None
        
        try:
            with open(self.token_file, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return None
    
    def get_valid_access_token(self) -> Optional[str]:
        """Get a valid token from synchronous callers."""
        return asyncio.run(self.get_valid_access_token_async())

    async def get_valid_access_token_async(self) -> Optional[str]:
        """Get a valid token and refresh it if it expires within five minutes."""
        tokens = self.load_tokens()
        if not tokens:
            return None
        if time.time() < tokens.get("expires_at", 0) - 300:
            return tokens.get("access_token")
        refresh_token = tokens.get("refresh_token")
        if refresh_token:
            return await self.refresh_access_token(refresh_token)
        return None

    async def refresh_access_token(self, refresh_token: str) -> Optional[str]:
        """Refresh and save a token, keeping the old refresh token if omitted."""
        from .reddit_oauth_helper import RedditOAuthHelper

        client_id = os.getenv("REDDIT_CLIENT_ID")
        client_secret = os.getenv("REDDIT_CLIENT_SECRET")
        redirect_uri = os.getenv("REDDIT_REDIRECT_URI", "http://localhost:8888/callback")
        if not client_id or not client_secret:
            return None

        try:
            oauth_helper = RedditOAuthHelper(client_id, client_secret, redirect_uri)
            new_tokens = await oauth_helper.refresh_access_token(refresh_token)
            if new_tokens and new_tokens.get("access_token"):
                new_tokens["refresh_token"] = new_tokens.get("refresh_token") or refresh_token
                self.save_tokens(new_tokens)
                return new_tokens["access_token"]
        except Exception:
            logger.debug("Failed to refresh Reddit token")
        return None

    def clear_tokens(self) -> None:
        """Clear stored tokens."""
        if self.token_file.exists():
            self.token_file.unlink()
    
    def get_token_status(self) -> Dict[str, Any]:
        """
        Get current token status.
        
        Returns:
            Token status information
        """
        tokens = self.load_tokens()
        if not tokens:
            return {
                "has_tokens": False,
                "message": "No tokens found"
            }
        
        expires_at = tokens.get("expires_at", 0)
        current_time = time.time()
        
        if current_time >= expires_at:
            status = "expired"
        elif current_time >= (expires_at - 300):  # Within 5 minutes of expiry
            status = "expiring_soon"
        else:
            status = "valid"
        
        return {
            "has_tokens": True,
            "status": status,
            "expires_at": expires_at,
            "expires_in_seconds": max(0, int(expires_at - current_time)),
            "has_refresh_token": "refresh_token" in tokens,
            "refreshed_at": tokens.get("refreshed_at")
        }
