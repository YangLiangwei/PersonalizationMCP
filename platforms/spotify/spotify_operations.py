"""Shared Spotify operations for CLI and MCP."""

import httpx
from .spotify_oauth_helper import SpotifyOAuthHelper
from .spotify_token_manager import SpotifyTokenManager
from platforms.common.operations import OperationError, operation
from services.spotify_service import SpotifyService, get_library_page, require_oauth_token

@operation("credentials", credential_check=True)
def test_spotify_credentials() -> str:
    """Test Spotify API credentials."""
    return SpotifyService.credentials_status()


@operation("config")
def get_spotify_config() -> str:
    """Get Spotify API configuration status."""
    return SpotifyService.get_config()


@operation("setup-oauth")
def setup_spotify_oauth(client_id: str, client_secret: str, redirect_uri: str | None = None) -> dict:
    """
    Setup Spotify OAuth2 authentication (initial authentication)

    Args:
        client_id: Spotify Client ID
        client_secret: Spotify Client Secret
        redirect_uri: Optional redirect URI (defaults to environment variable or http://localhost:8888/callback)

    Returns:
        Dictionary containing authentication status and next steps
    """
    try:
        oauth_helper = SpotifyOAuthHelper(client_id, client_secret, redirect_uri)
        auth_url = oauth_helper.get_authorization_url()

        return {
            "status": "success",
            "message": "Please visit the following URL to authorize the application:",
            "authorization_url": auth_url,
            "redirect_uri": oauth_helper.redirect_uri,
            "next_step": "After authorization, you'll be redirected to a URL with a 'code' parameter. Copy that code and use complete_spotify_oauth function."
        }
    except Exception as e:
        raise OperationError(f"Failed to setup OAuth: {str(e)}")


@operation("complete-oauth")
def complete_spotify_oauth(client_id: str, client_secret: str, authorization_code: str, redirect_uri: str | None = None) -> dict:
    """
    Complete Spotify OAuth2 authentication (get tokens)

    Args:
        client_id: Spotify Client ID
        client_secret: Spotify Client Secret
        authorization_code: Authorization code from Spotify callback
        redirect_uri: Optional redirect URI (should match the one used in setup_spotify_oauth)

    Returns:
        Authentication completion status
    """
    try:
        oauth_helper = SpotifyOAuthHelper(client_id, client_secret, redirect_uri)
        tokens = oauth_helper.exchange_code_for_tokens(authorization_code)

        # Save tokens using token manager
        token_manager = SpotifyTokenManager()
        token_manager.save_tokens(tokens)

        return {
            "status": "success",
            "message": "✅ Spotify OAuth authentication completed successfully!",
            "tokens_saved": True
        }
    except Exception as e:
        raise OperationError(f"Failed to complete OAuth: {str(e)}")


@operation("refresh-token")
def refresh_spotify_token() -> dict:
    """Manually refresh Spotify access token"""
    return SpotifyService.refresh_token()


@operation("auto-refresh-token-if-needed")
def auto_refresh_spotify_token_if_needed() -> dict:
    """Auto check and refresh Spotify access token if needed"""
    return SpotifyService.auto_refresh_if_needed()


@operation("token-status")
def get_spotify_token_status() -> dict:
    """Get Spotify token status information"""
    return SpotifyService.token_status()


@operation("profile")
def get_current_user_profile(access_token: str | None = None) -> dict:
    """Get current user's Spotify profile information."""
    return SpotifyService.get_current_user_profile(access_token=access_token)


@operation("user-profile")
def get_user_profile(user_id: str, access_token: str | None = None) -> dict:
    """Get a specific user's public Spotify profile information."""
    token = require_oauth_token(access_token)

    try:
        headers = {"Authorization": f"Bearer {token}"}
        with httpx.Client() as client:
            response = client.get(f"https://api.spotify.com/v1/users/{user_id}", headers=headers)
            response.raise_for_status()
            user_data = response.json()

            return {
                "status": "success",
                "user_profile": {
                    "id": user_data.get("id"),
                    "display_name": user_data.get("display_name"),
                    "followers": user_data.get("followers", {}).get("total", 0),
                    "images": user_data.get("images", []),
                    "external_urls": user_data.get("external_urls", {})
                }
            }
    except httpx.HTTPError as e:
        raise OperationError(f"Failed to get user profile: {e}")


@operation("user-top-items")
def get_user_top_items(item_type: str = "tracks", time_range: str = "medium_term", limit: int = 50, access_token: str | None = None) -> dict:
    """Get user's top artists or tracks.

    Args:
        item_type: "artists" or "tracks"
        time_range: "short_term" (4 weeks), "medium_term" (6 months), "long_term" (years)
        limit: Number of items to return (1-50, default 50)
    """
    token = require_oauth_token(access_token)

    if item_type not in ["artists", "tracks"]:
        raise OperationError("item_type must be 'artists' or 'tracks'")

    if time_range not in ["short_term", "medium_term", "long_term"]:
        raise OperationError("time_range must be 'short_term', 'medium_term', or 'long_term'")

    try:
        headers = {"Authorization": f"Bearer {token}"}
        params = {"time_range": time_range, "limit": min(limit, 50)}

        with httpx.Client() as client:
            response = client.get(f"https://api.spotify.com/v1/me/top/{item_type}", headers=headers, params=params)
            response.raise_for_status()
            data = response.json()

            return {
                "status": "success",
                "item_type": item_type,
                "time_range": time_range,
                "total": data.get("total"),
                "items": data.get("items", [])
            }
    except httpx.HTTPError as e:
        raise OperationError(f"Failed to get top {item_type}: {e}")


@operation("followed-artists")
def get_followed_artists(limit: int = 50, access_token: str | None = None) -> dict:
    """Get user's followed artists."""
    token = require_oauth_token(access_token)

    try:
        headers = {"Authorization": f"Bearer {token}"}
        params = {"type": "artist", "limit": min(limit, 50)}

        with httpx.Client() as client:
            response = client.get("https://api.spotify.com/v1/me/following", headers=headers, params=params)
            response.raise_for_status()
            data = response.json()

            return {
                "status": "success",
                "total": data.get("artists", {}).get("total", 0),
                "artists": data.get("artists", {}).get("items", [])
            }
    except httpx.HTTPError as e:
        raise OperationError(f"Failed to get followed artists: {e}")


@operation("follow-artists-or-users")
def follow_artists_or_users(ids: str, follow_type: str = "artist", access_token: str | None = None) -> dict:
    """Follow artists or users.

    Args:
        ids: Comma-separated list of artist or user IDs
        follow_type: "artist" or "user"
    """
    token = require_oauth_token(access_token)

    if follow_type not in ["artist", "user"]:
        raise OperationError("follow_type must be 'artist' or 'user'")

    try:
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        params = {"type": follow_type, "ids": ids}

        with httpx.Client() as client:
            response = client.put("https://api.spotify.com/v1/me/following", headers=headers, params=params)
            response.raise_for_status()

            return {
                "status": "success",
                "message": f"Successfully followed {follow_type}s: {ids}"
            }
    except httpx.HTTPError as e:
        raise OperationError(f"Failed to follow {follow_type}s: {e}")


@operation("unfollow-artists-or-users")
def unfollow_artists_or_users(ids: str, follow_type: str = "artist", access_token: str | None = None) -> dict:
    """Unfollow artists or users.

    Args:
        ids: Comma-separated list of artist or user IDs
        follow_type: "artist" or "user"
    """
    token = require_oauth_token(access_token)

    if follow_type not in ["artist", "user"]:
        raise OperationError("follow_type must be 'artist' or 'user'")

    try:
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        params = {"type": follow_type, "ids": ids}

        with httpx.Client() as client:
            response = client.delete("https://api.spotify.com/v1/me/following", headers=headers, params=params)
            response.raise_for_status()

            return {
                "status": "success",
                "message": f"Successfully unfollowed {follow_type}s: {ids}"
            }
    except httpx.HTTPError as e:
        raise OperationError(f"Failed to unfollow {follow_type}s: {e}")


@operation("follow-playlist")
def follow_playlist(playlist_id: str, public: bool = True, access_token: str | None = None) -> dict:
    """Follow a playlist.

    Args:
        playlist_id: Spotify playlist ID
        public: Whether the playlist will be included in user's public playlists
    """
    token = require_oauth_token(access_token)

    try:
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        data = {"public": public}

        with httpx.Client() as client:
            response = client.put(f"https://api.spotify.com/v1/playlists/{playlist_id}/followers",
                                headers=headers, json=data)
            response.raise_for_status()

            return {
                "status": "success",
                "message": f"Successfully followed playlist: {playlist_id}"
            }
    except httpx.HTTPError as e:
        raise OperationError(f"Failed to follow playlist: {e}")


@operation("unfollow-playlist")
def unfollow_playlist(playlist_id: str, access_token: str | None = None) -> dict:
    """Unfollow a playlist.

    Args:
        playlist_id: Spotify playlist ID
    """
    token = require_oauth_token(access_token)

    try:
        headers = {"Authorization": f"Bearer {token}"}

        with httpx.Client() as client:
            response = client.delete(f"https://api.spotify.com/v1/playlists/{playlist_id}/followers", headers=headers)
            response.raise_for_status()

            return {
                "status": "success",
                "message": f"Successfully unfollowed playlist: {playlist_id}"
            }
    except httpx.HTTPError as e:
        raise OperationError(f"Failed to unfollow playlist: {e}")


@operation("user-saved-tracks")
def get_user_saved_tracks(limit: int = 50, offset: int = 0, access_token: str | None = None) -> dict:
    """Get user's saved tracks."""
    return get_library_page("tracks", limit, offset, access_token)


@operation("user-saved-albums")
def get_user_saved_albums(limit: int = 50, offset: int = 0, access_token: str | None = None) -> dict:
    """Get user's saved albums."""
    return get_library_page("albums", limit, offset, access_token)


@operation("user-saved-shows")
def get_user_saved_shows(limit: int = 50, offset: int = 0, access_token: str | None = None) -> dict:
    """Get user's saved podcast shows."""
    return get_library_page("shows", limit, offset, access_token)


@operation("user-saved-episodes")
def get_user_saved_episodes(limit: int = 50, offset: int = 0, access_token: str | None = None) -> dict:
    """Get user's saved podcast episodes."""
    return get_library_page("episodes", limit, offset, access_token)


@operation("user-saved-audiobooks")
def get_user_saved_audiobooks(limit: int = 50, offset: int = 0, access_token: str | None = None) -> dict:
    """Get user's saved audiobooks."""
    return get_library_page("audiobooks", limit, offset, access_token)


@operation("current-user-playlists")
def get_current_user_playlists(limit: int = 50, offset: int = 0, access_token: str | None = None) -> dict:
    """Get current user's playlists."""
    return get_library_page("playlists", limit, offset, access_token)


@operation("user-playlists")
def get_user_playlists(user_id: str, limit: int = 50, offset: int = 0, access_token: str | None = None) -> dict:
    """Get a user's public playlists."""
    token = require_oauth_token(access_token)

    try:
        headers = {"Authorization": f"Bearer {token}"}
        params = {"limit": min(limit, 50), "offset": offset}

        with httpx.Client() as client:
            response = client.get(f"https://api.spotify.com/v1/users/{user_id}/playlists", headers=headers, params=params)
            response.raise_for_status()
            data = response.json()

            return {
                "status": "success",
                "user_id": user_id,
                "total": data.get("total", 0),
                "items": data.get("items", [])
            }
    except httpx.HTTPError as e:
        raise OperationError(f"Failed to get user playlists: {e}")


@operation("playlist-items")
def get_playlist_items(playlist_id: str, limit: int = 100, offset: int = 0, access_token: str | None = None) -> dict:
    """Get items (tracks/episodes) in a playlist."""
    token = require_oauth_token(access_token)

    try:
        headers = {"Authorization": f"Bearer {token}"}
        params = {"limit": min(limit, 50), "offset": offset}

        with httpx.Client() as client:
            response = client.get(f"https://api.spotify.com/v1/playlists/{playlist_id}/tracks", headers=headers, params=params)
            response.raise_for_status()
            data = response.json()

            return {
                "status": "success",
                "playlist_id": playlist_id,
                "total": data.get("total", 0),
                "items": data.get("items", [])
            }
    except httpx.HTTPError as e:
        raise OperationError(f"Failed to get playlist items: {e}")


@operation("recent")
def get_user_recently_played(limit: int = 50, access_token: str | None = None) -> dict:
    """Get user's recently played tracks.

    Args:
        limit: Number of tracks to return (1-50, default 50)
    """
    return SpotifyService.get_recently_played(limit=limit, access_token=access_token)
