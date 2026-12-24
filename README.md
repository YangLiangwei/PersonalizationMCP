# 🎯 PersonalizationMCP

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![MCP](https://img.shields.io/badge/MCP-Compatible-green.svg)](https://modelcontextprotocol.io/)

PersonalizationMCP is a local personal data hub. Query your data directly with the `personalhub` CLI or connect the same operations to an AI assistant through MCP for personalized, contextual interactions.

> 📖 [中文文档](README_zh.md)

## 🚀 Quick Start

1. **Clone and install** with Python 3.12 or later.

   ```bash
   git clone https://github.com/YangLiangwei/PersonalizationMCP.git
   cd PersonalizationMCP
   uv sync
   source .venv/bin/activate
   ```

   See the installation section below for pip and conda.

2. **Configure the platforms you want to use.**

   ```bash
   personalhub onboarding --platform steam,youtube
   personalhub status
   ```

   Run `personalhub onboarding --all` to go through all six platforms. Bilibili and NetEase Cloud Music use local QR sign-in. See their platform setup sections below.

3. **Run a query or start the MCP server.**

   ```bash
   personalhub steam library
   personalhub serve --profile safe
   ```

   To connect from Cursor, use the MCP client configuration below.

## 🧭 How the Project Works

- **Onboarding** uses `personalhub onboarding` for interactive setup and accepts `--set KEY=VALUE` for scripts.
- **The CLI and MCP server** share platform operations, parameters, and error handling. Use `personalhub <platform> --help` to discover commands.
- **Skills** describe setup and usage workflows for assistants. `personalhub-manager` covers cross-platform checks.

## 🌟 Features

### 🎮 Steam Integration

- Get your game library with detailed statistics and playtime
- View recent gaming activity and currently playing games
- Get detailed game information and achievements
- Compare games with friends and get recommendations
- Analyze gaming habits and preferences

### 🎥 YouTube Integration

- Search YouTube videos and get detailed video information
- Get channel information and trending videos
- Access personal data with OAuth2 (subscriptions, playlists, liked videos)
- Refresh saved OAuth2 tokens automatically when a refresh token is available

### 📺 Bilibili Integration

- Get user profile information and statistics
- Search videos and get detailed video information
- Access personal data (watch history, favorites, liked videos, coin history)
- Get following list and user-uploaded videos
- Browse "to view later" list and personal collections

### 🎵 Spotify Integration

- Complete OAuth2 authentication with automatic token management
- Get user profile and music library data
- Access top artists, tracks, and recently played music
- Social features: follow/unfollow artists and playlists
- Library management: saved tracks, albums, shows, episodes, audiobooks
- View playlists and their items, and follow or unfollow playlists

### 💬 Reddit Integration

- Complete OAuth2 authentication with automatic token management
- Access user account information, karma breakdown, and preferences
- Get submitted posts, comments, and user activity overview
- View saved content, hidden posts, and voting history
- Explore subscribed communities and moderation permissions
- Message system access (inbox, unread, sent messages)

### 🎧 NetEase Cloud Music Integration

- Read your signed-in account profile, recent plays, and liked songs
- Browse created or saved playlists and their tracks
- View weekly or all-time listening rankings

## 📦 Installation and Setup

### 1. Install Dependencies

**Using uv**

```bash
uv sync
source .venv/bin/activate
```

**Using pip and a virtual environment**

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install --no-deps -e .
```

For conda, create and activate a Python 3.12 environment, then run the two pip install commands above. On Windows PowerShell, use `.venv\Scripts\Activate.ps1` or `venv\Scripts\Activate.ps1`, depending on the environment directory.

### 2. Configure Your Platforms

Use onboarding, or copy the example file and edit it directly.

```bash
cp config.example config
```

Existing nonempty environment variables take precedence. In a source checkout, `personalhub` reads `config` from the repository root, or `.env` if `config` is absent. Run `personalhub onboarding --all --dry-run` to see which platforms need setup.

## 🔧 Platform Configuration

### 🎮 Steam API Setup

> 📖 **Detailed setup guide**: [platforms/steam/README.md](platforms/steam/README.md) | [中文指南](platforms/steam/README_zh.md)

**Quick summary**: Get Steam API key and User ID, then configure:
```bash
STEAM_API_KEY=your_steam_api_key_here
STEAM_USER_ID=your_steam_user_id_here
```

### 🎥 YouTube API Setup

> 📖 **Detailed setup guide**: [platforms/youtube/README.md](platforms/youtube/README.md) | [中文指南](platforms/youtube/README_zh.md)

**Quick summary**:
1. Get YouTube API key from Google Cloud Console
2. For personal data access, set up OAuth2 with "TV and Limited Input device" type
3. Use `personalhub youtube setup-oauth` and `complete-oauth`, or the equivalent MCP tools

**Configuration:**
```bash
YOUTUBE_API_KEY=your_youtube_api_key_here
# OAuth2 tokens are managed automatically after setup
```

### 📺 Bilibili Setup

Install [azazo1/bili-cli](https://github.com/azazo1/bili-cli/releases) and run `bili me login` locally. See the [Bilibili setup guide](platforms/bilibili/README.md) for the binary path, read-only configuration, and local session storage.

### 🎵 Spotify API Setup

> 📖 **Detailed setup guide**: [platforms/spotify/README.md](platforms/spotify/README.md) | [中文指南](platforms/spotify/README_zh.md)

**Quick summary**:
1. Create a Spotify app in [Spotify Developer Dashboard](https://developer.spotify.com/dashboard)
2. Configure redirect URIs in your app settings
3. Run the platform’s `setup-oauth` and `complete-oauth` commands, or use the equivalent MCP tools

**Configuration:**
```bash
SPOTIFY_CLIENT_ID=your_spotify_client_id_here
SPOTIFY_CLIENT_SECRET=your_spotify_client_secret_here
SPOTIFY_REDIRECT_URI=your_registered_redirect_uri
# OAuth2 tokens are managed automatically after authentication
```

### 💬 Reddit API Setup

> 📖 **Detailed setup guide**: [platforms/reddit/README.md](platforms/reddit/README.md) | [中文指南](platforms/reddit/README_zh.md)

**Quick summary**:
1. Create a Reddit app in [Reddit Apps](https://www.reddit.com/prefs/apps)
2. Configure as "web app" with redirect URI
3. Run the platform’s `setup-oauth` and `complete-oauth` commands, or use the equivalent MCP tools

**Configuration:**
```bash
REDDIT_CLIENT_ID=your_reddit_client_id_here
REDDIT_CLIENT_SECRET=your_reddit_client_secret_here
REDDIT_REDIRECT_URI=http://localhost:8888/callback
# OAuth2 tokens are managed automatically after authentication
```

### 🎧 NetEase Cloud Music Setup

Install Node.js 22 or later and follow the [NetEase Cloud Music setup guide](platforms/netease/README.md) to install the pinned local adapter and sign in by QR code. Run `personalhub netease credentials` to check your session.

## 🖥️ Cursor Configuration

Set up your credentials locally, then add this entry to Cursor's MCP settings. Use the absolute path to `personalhub` in your virtual environment. On Windows, the entry point is in the environment's `Scripts` directory.

```json
{
  "mcpServers": {
    "personalhub": {
      "command": "/absolute/path/to/PersonalizationMCP/.venv/bin/personalhub",
      "args": ["serve", "--profile", "safe"]
    }
  }
}
```

| Profile | Tools exposed |
| --- | --- |
| `safe` | 23 selected tools, the default for `personalhub serve` |
| `full` | All 99 tools, including personal data queries and supported write operations |
| `minimal` | Connectivity and overall status |

Add individual tools with a repeatable `--allow-tool` flag. For example, `personalhub serve --profile safe --allow-tool get_netease_recent_plays` adds the NetEase recent plays query.

## 🔄 YouTube Smart Token Management

Public YouTube queries use an API key. Subscriptions, playlists, and liked videos also require OAuth2. See the [YouTube setup guide](platforms/youtube/README.md) for first-time authorization.

Personal queries use an explicitly supplied access token first, then a locally saved token that can refresh automatically, then `YOUTUBE_ACCESS_TOKEN` as a fallback. Run `personalhub youtube token-status` to inspect the saved token or `personalhub youtube refresh-token` to refresh it manually. If authorization expires and a refresh fails, sign in again.

## 🛠️ Available Tools

These are commonly used MCP tools. Run `personalhub <platform> --help` for the complete CLI command list.

### 🎮 Steam Tools

- `get_steam_library()` - Get your game library with statistics
- `get_steam_recent_activity()` - Get recent gaming activity
- `get_steam_friends()` - Get your Steam friends list
- `get_steam_profile()` - Get Steam profile information
- `get_player_achievements(app_id)` - Get achievements for a specific game
- `get_user_game_stats(app_id)` - Get detailed game statistics
- `get_friends_current_games()` - See what games your friends are playing
- `compare_games_with_friend(friend_steamid)` - Compare game libraries
- `get_friend_game_recommendations(friend_steamid)` - Get game recommendations

### 🎥 YouTube Tools

- `search_youtube_videos(query)` - Search for videos
- `get_video_details(video_id)` - Get detailed video information
- `get_channel_info(channel_id)` - Get channel information
- `get_trending_videos()` - Get trending videos
- `get_youtube_subscriptions()` - Get your subscriptions (OAuth2 required)
- `get_youtube_playlists()` - Get your playlists (OAuth2 required)
- `get_youtube_liked_videos()` - Get your liked videos (OAuth2 required)
- `refresh_youtube_token()` - Manually refresh OAuth2 token
- `get_youtube_token_status()` - Check OAuth2 token status

### 📺 Bilibili Tools

- `get_bilibili_user_info(uid)` - Get user profile information
- `get_my_bilibili_profile()` - Get your own profile
- `search_bilibili_videos(keyword)` - Search for videos
- `get_bilibili_video_info(bvid)` - Get detailed video information
- `get_bilibili_user_videos(uid)` - Get videos uploaded by a user
- `get_bilibili_following_list()` - Get your following list
- `get_bilibili_watch_history()` - Get your watch history
- `get_bilibili_favorites()` - Get your favorite folders
- `get_bilibili_recent_likes()` - Get your liked videos
- `get_bilibili_recent_coins()` - Get videos you've given coins to
- `get_bilibili_toview_list()` - Get your "to view later" list

### 🎵 Spotify Tools (24 Total)

**Authentication & Configuration:**

- `test_spotify_credentials()` - Test API credentials
- `setup_spotify_oauth()` - Initialize OAuth flow
- `complete_spotify_oauth()` - Complete OAuth authentication
- `get_spotify_token_status()` - Get token status
- `refresh_spotify_token()` - Manual token refresh

**Music Discovery & Social:**

- `get_current_user_profile()` - Get your Spotify profile
- `get_user_top_items()` - Get top artists/tracks
- `get_user_recently_played()` - Get recently played music
- `get_followed_artists()` - Get followed artists
- `follow_artists_or_users()` / `unfollow_artists_or_users()` - Social features

**Library & Playlists:**

- `get_user_saved_tracks()` / `get_user_saved_albums()` - Library management
- `get_user_saved_shows()` / `get_user_saved_episodes()` - Podcast content
- `get_current_user_playlists()` / `get_playlist_items()` - Playlist operations

### 💬 Reddit Tools (24 Total)

**Authentication & Configuration:**

- `test_reddit_credentials()` - Test API credentials
- `setup_reddit_oauth()` - Initialize OAuth flow
- `complete_reddit_oauth()` - Complete OAuth authentication
- `get_reddit_token_status()` - Get token status
- `refresh_reddit_token()` - Manual token refresh
- `auto_refresh_reddit_token_if_needed()` - Auto token management

**Account Information:**

- `get_reddit_current_user_profile()` - Get your signed-in Reddit profile
- `get_user_subreddits()` - Get subscribed communities
- `get_user_trophies()` - Get Reddit trophies and achievements
- `get_user_preferences()` - Get account settings
- `get_user_karma_breakdown()` - Get karma distribution
- `get_moderated_subreddits()` - Get moderated communities
- `get_contributor_subreddits()` - Get contributor permissions

**Content & Activity:**

- `get_user_submitted_posts()` - Get submitted posts
- `get_user_comments()` - Get comment history
- `get_user_overview()` - Get mixed activity timeline
- `get_saved_content()` - Get saved posts/comments
- `get_hidden_posts()` - Get hidden content
- `get_upvoted_content()` - Get upvoted content
- `get_downvoted_content()` - Get downvoted content

**Messaging:**

- `get_inbox_messages()` - Get inbox messages
- `get_unread_messages()` - Get unread messages
- `get_sent_messages()` - Get sent messages

### 🎧 NetEase Cloud Music Tools

- `get_my_netease_profile()` - Read your signed-in profile
- `get_netease_recent_plays()` - Read recent listening history
- `get_netease_liked_songs()` - Browse liked songs
- `get_netease_user_playlists()` - List created or saved playlists
- `get_netease_playlist_tracks(playlist_id)` - Read tracks in a playlist
- `get_netease_listening_rank()` - Read weekly or all-time listening rankings

### 🔧 System Tools

- `test_connection()` - Test if MCP server is working
- `get_personalization_status()` - Get overall platform status
- `test_steam_credentials()` - Test Steam API configuration
- `test_youtube_credentials()` - Test YouTube API configuration
- `test_bilibili_credentials()` - Test Bilibili configuration
- `test_spotify_credentials()` - Test Spotify API configuration
- `test_reddit_credentials()` - Test Reddit API configuration
- `test_netease_credentials()` - Verify the NetEase sign-in

## 💬 Usage Examples

### Gaming Analysis

- "What games have I been playing recently?"
- "Show me my most played Steam games"
- "What games do my friends recommend?"
- "Compare my game library with my friend's"

### Video Content Discovery

- "Find YouTube videos about machine learning"
- "What are the trending videos on YouTube today?"
- "Show me my YouTube liked videos"
- "Find popular Bilibili videos about programming"

### Personal Data Insights

- "Analyze my gaming habits and preferences"
- "What topics appear in my liked YouTube videos?"
- "Show me my Bilibili favorites and liked videos"

### Music & Audio Analysis

- "What artists have I been listening to most lately on Spotify?"
- "Show me my recently played music and find patterns"
- "What are my top tracks from the past month?"
- "Find new music recommendations based on my Spotify data"
- "Which artists appear most often in my recent NetEase plays?"

### Reddit Activity Analysis

- "What communities am I most active in on Reddit?"
- "Show me my recent Reddit posts and comments"
- "What's my karma breakdown across different subreddits?"
- "Find my saved Reddit content and analyze my interests"

## 🧩 Skills (CLI-oriented)

The repository includes standalone skills under `skills/` that map directly to `personalhub` CLI workflows:

- `personalhub-onboarding` (unified credential onboarding entry)
- `personalhub-manager` (aggregate day-2 manager)
- `personalhub-status`
- `personalhub-steam`
- `personalhub-youtube`
- `personalhub-bilibili`
- `personalhub-spotify`
- `personalhub-reddit`

Each skill runs independently. NetEase operations are available directly through the CLI or through the corresponding MCP tools.

## 🚀 Development

### Run and Test

```bash
personalhub profiles
personalhub serve --profile full
python -m unittest discover -s tests -v
```

If you use uv with an inactive environment, prefix the commands with `uv run`. Running `python server.py` directly defaults to `full`. Set `MCP_TOOL_PROFILE` and `MCP_EXTRA_ALLOWED_TOOLS` to select the tools it exposes.

### CLI Examples

```bash
personalhub onboarding --platform steam --set STEAM_API_KEY=xxx --set STEAM_USER_ID=7656119xxx
personalhub steam recent-activity
personalhub youtube search -q "Python"
personalhub bilibili search -k "编程"
personalhub spotify recent --limit 20
personalhub reddit subreddits --limit 20
personalhub netease recent --limit 20
```

The CLI prints structured results as JSON and exits with code `1` when a query fails. MCP reports the same service failure as a tool error.

### Adding New Platforms

Declare shared operations with `@operation("command-name")` and add the platform to the registry. The CLI, MCP server, onboarding, and status all use that registry. See the [platform integration guide](platforms/README.md#adding-a-platform).

## 🔒 Privacy and Security

- API keys, OAuth2 tokens, and QR sign-in sessions are stored locally. Keep `config`, `.env`, token files, and session files out of version control.
- Queries go from your machine to the configured platform, through a proxy if configured. MCP tool results are returned to the requesting client.
- Configure the platforms you want to use and choose an MCP profile appropriate for the client.

## 🆘 Troubleshooting

**Q: Why can a query fail when `status` says configured?**

A: `personalhub status` checks whether the required configuration is present. For Steam, YouTube, Spotify, and Reddit, the `credentials` commands check the required settings. Run a query to verify actual API access. The Bilibili and NetEase `credentials` commands verify the local sign-in.

**Q: Why is a personal-data tool missing?**

A: Check the profile selected in your MCP client configuration. Run `personalhub profiles` to list the available profiles. Add the individual tool with `--allow-tool` or use the `full` profile.

**Q: How do I renew an expired Bilibili or NetEase session?**

A: Sign in locally using the corresponding platform guide, then run `personalhub bilibili credentials` or `personalhub netease credentials`.

**Q: What should I check for a YouTube quota or OAuth error?**

A: For quota errors, check YouTube Data API quota in your Google Cloud project. For OAuth errors on personal queries, run `personalhub youtube token-status` and sign in again if necessary.

## 🤝 Contributing

Contributions are welcome! Here's how you can help:

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/amazing-feature`
3. **Make your changes** and add tests if applicable
4. **Commit your changes**: `git commit -m 'Add amazing feature'`
5. **Push to the branch**: `git push origin feature/amazing-feature`
6. **Open a Pull Request**

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) for the amazing protocol
- [Anthropic](https://www.anthropic.com/) for Claude and MCP development
- All the platform APIs that make this integration possible

## ⭐ Star History

If you find this project useful, please consider giving it a star on GitHub!

---

**Made with ❤️ for connecting your digital life with AI**
