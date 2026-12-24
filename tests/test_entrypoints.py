"""Regression tests for the CLI and MCP operation registry."""

import asyncio
import json
import os
from pathlib import Path
import re
import stat
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import httpx
from mcp import types
from mcp.server.fastmcp.exceptions import ToolError
from typer.main import get_command
from typer.testing import CliRunner

from cli import app
from platforms.common.operations import OperationError, module_operations
from platforms.common.platforms_config import enabled_platforms
from platforms.reddit.reddit_token_manager import RedditTokenManager
from server import TOOL_PROFILES, create_mcp_server
from services import core_operations as core
from services import steam_queries, youtube_auth_service
from services.private_files import write_private_text
from services.youtube_service import YouTubeService


class EntryPointTests(unittest.TestCase):
    def setUp(self):
        self.cli = CliRunner()
        config = patch("cli.load_config_into_env")
        config.start()
        self.addCleanup(config.stop)

    def test_every_full_tool_has_a_cli_command(self):
        server = create_mcp_server("full")
        tools = {tool.name for tool in asyncio.run(server.list_tools())}
        cli = get_command(app)
        core_operations = module_operations(core)
        self.assertTrue({operation.cli_name for operation in core_operations} <= cli.commands.keys())

        names = [operation.mcp_name for operation in core_operations]
        for key, platform in enabled_platforms():
            with self.subTest(platform=key):
                commands = cli.commands[key].commands
                self.assertCountEqual(commands, [operation.cli_name for operation in platform.operations])
                names.extend(operation.mcp_name for operation in platform.operations)
        self.assertCountEqual(tools, names)

    def test_mcp_allowlists_filter_the_registered_tools(self):
        for profile in ("safe", "minimal"):
            with self.subTest(profile=profile):
                tools = asyncio.run(create_mcp_server(profile).list_tools())
                self.assertEqual({tool.name for tool in tools}, TOOL_PROFILES[profile])
        tools = asyncio.run(create_mcp_server("minimal", ["get_netease_recent_plays"]).list_tools())
        self.assertIn("get_netease_recent_plays", {tool.name for tool in tools})

    @patch("platforms.netease.netease_operations.query", return_value={"tracks": [{"id": 42}]})
    def test_cli_and_mcp_share_netease_operation(self, query):
        cli_result = self.cli.invoke(app, ["netease", "recent", "--limit", "2"])
        self.assertEqual(cli_result.exit_code, 0, cli_result.output)
        mcp_result = asyncio.run(create_mcp_server().call_tool("get_netease_recent_plays", {"limit": 2}))
        content = mcp_result[0] if isinstance(mcp_result, tuple) else mcp_result
        self.assertIsInstance(content[0], types.TextContent)
        self.assertEqual(json.loads(cli_result.stdout), json.loads(content[0].text))
        self.assertEqual(query.call_count, 2)
        query.assert_called_with("recent", 2)

    def test_expected_failures_surface_at_both_entry_points(self):
        cli_result = self.cli.invoke(app, ["netease", "recent", "--limit", "0"])
        self.assertEqual(cli_result.exit_code, 1)
        error = json.loads(cli_result.stdout)["error"]
        self.assertIn("Limit must be", error)
        with self.assertRaisesRegex(ToolError, re.escape(error)):
            asyncio.run(create_mcp_server().call_tool("get_netease_recent_plays", {"limit": 0}))

    @patch("services.reddit_service.make_reddit_api_request", return_value={"name": "test-user"})
    def test_reddit_profile_runs_in_both_entry_points(self, request):
        cli_result = self.cli.invoke(app, ["reddit", "profile"])
        self.assertEqual(cli_result.exit_code, 0, cli_result.output)
        self.assertEqual(json.loads(cli_result.stdout)["user_profile"]["name"], "test-user")
        server = create_mcp_server()
        asyncio.run(server.call_tool("get_reddit_current_user_profile", {}))
        self.assertEqual(request.await_count, 2)

    @patch("services.youtube_service.YouTubeService.search_videos", return_value={"videos": [{"title": "Failed experiments"}]})
    def test_legacy_search_flag_and_result_text(self, search):
        result = self.cli.invoke(app, ["youtube", "search", "-q", "sample"])
        self.assertEqual(result.exit_code, 0, result.output)
        search.assert_called_once_with(query="sample", max_results=10)
        self.assertEqual(json.loads(result.stdout)["videos"][0]["title"], "Failed experiments")

    @patch("services.steam_service.SteamService.fetch")
    def test_steam_library_comparison_and_recommendations_share_requests(self, fetch):
        yours = {"response": {"games": [{"appid": 1, "name": "Shared game", "playtime_forever": 60}]}}
        theirs = {"response": {"games": [
            {"appid": 1, "name": "Shared game", "playtime_forever": 120},
            {"appid": 2, "name": "Recommendation", "playtime_forever": 360},
        ]}}
        profile = {"response": {"players": [{"personaname": "Test friend"}]}}
        fetch.side_effect = [yours, theirs, profile] * 2
        with patch.dict(os.environ, {"STEAM_API_KEY": "test", "STEAM_USER_ID": "100"}):
            comparison = steam_queries.compare_games_with_friend("200")
            recommendations = steam_queries.get_friend_game_recommendations("200")
        self.assertIn("Shared game", comparison)
        self.assertIn("Recommendation", recommendations)
        self.assertEqual(fetch.call_args_list[:3], fetch.call_args_list[3:])

    @patch("services.youtube_service.httpx.get")
    def test_youtube_account_query_uses_shared_transport(self, get):
        get.return_value = httpx.Response(
            200,
            request=httpx.Request("GET", "https://www.googleapis.com/youtube/v3/playlists"),
            json={"items": [{
                "id": "playlist-id",
                "snippet": {"title": "My playlist", "publishedAt": "2025-01-01"},
                "contentDetails": {"itemCount": 2},
            }]},
        )
        with patch.dict(os.environ, {"YOUTUBE_API_KEY": "test"}):
            playlists = YouTubeService.get_playlists("test-token")
        self.assertEqual(playlists["playlists"][0]["video_count"], 2)
        self.assertEqual(get.call_args.kwargs["headers"], {"Authorization": "Bearer test-token"})
        self.assertEqual(get.call_args.kwargs["params"]["mine"], "true")

    @patch("services.youtube_service.httpx.get")
    def test_youtube_reports_provider_error_without_credentials(self, get):
        get.return_value = httpx.Response(
            403,
            request=httpx.Request("GET", "https://www.googleapis.com/youtube/v3/videos?key=test-key"),
        )
        with patch.dict(os.environ, {"YOUTUBE_API_KEY": "test-key"}):
            with self.assertRaisesRegex(OperationError, r"HTTP 403") as failed:
                YouTubeService.get_trending(max_results=1)
        self.assertNotIn("test-key", str(failed.exception))

    @patch("services.youtube_auth_service.get_device_code", return_value={"device_code": "test-device"})
    def test_youtube_oauth_start_does_not_echo_the_client_secret(self, get_device_code):
        result = youtube_auth_service.setup_youtube_oauth("test-client", "test-client-secret")
        get_device_code.assert_called_once_with("test-client")
        self.assertEqual(result["device_code"], "test-device")
        self.assertNotIn("test-client-secret", json.dumps(result))

    def test_credential_file_is_replaced_with_private_permissions(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "credentials.json"
            path.write_text("before", encoding="utf-8")
            write_private_text(path, "after")
            self.assertEqual(path.read_text(encoding="utf-8"), "after")
            self.assertEqual(list(path.parent.iterdir()), [path])
            if os.name == "posix":
                self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)

    @patch("platforms.reddit.reddit_oauth_helper.RedditOAuthHelper.refresh_access_token")
    def test_reddit_refreshes_expired_token_inside_the_event_loop(self, refresh):
        refresh.return_value = {"access_token": "new-access", "expires_in": 3600}
        with TemporaryDirectory() as directory:
            manager = RedditTokenManager(str(Path(directory) / "tokens.json"))
            manager.save_tokens({"access_token": "old-access", "refresh_token": "old-refresh"})
            with patch.dict(os.environ, {"REDDIT_CLIENT_ID": "test-id", "REDDIT_CLIENT_SECRET": "test-secret"}):
                result = asyncio.run(manager.get_valid_access_token_async())
            self.assertEqual(result, "new-access")
            refresh.assert_awaited_once_with("old-refresh")
            self.assertEqual(manager.load_tokens()["refresh_token"], "old-refresh")

    def test_status_and_dry_run_include_netease(self):
        with patch.dict(os.environ, {}, clear=True):
            status = self.cli.invoke(app, ["status"])
            self.assertIn("NetEase Cloud Music", status.stdout)
            with patch("platforms.netease.netease_operations.query") as query:
                dry_run = self.cli.invoke(app, ["onboarding", "--platform", "netease", "--dry-run"])
            self.assertEqual(dry_run.exit_code, 0, dry_run.output)
            query.assert_not_called()


if __name__ == "__main__":
    unittest.main()
