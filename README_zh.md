# 🎯 PersonalizationMCP

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![MCP](https://img.shields.io/badge/MCP-Compatible-green.svg)](https://modelcontextprotocol.io/)

PersonalizationMCP 是一个本地运行的个人数据中心。你可以用 `personalhub` 命令行工具查询各平台数据，也可以通过 MCP 把同样的能力接给 AI 助手，用于有上下文的个性化交互。

> 📖 [English documentation](README.md)

## 🚀 快速开始

1. **克隆并安装**（Python 3.12+）

   ```bash
   git clone https://github.com/YangLiangwei/PersonalizationMCP.git
   cd PersonalizationMCP
   uv sync
   source .venv/bin/activate
   ```

   使用 pip 或 conda 的安装方式见下文。

2. **配置想使用的平台**

   ```bash
   personalhub onboarding --platform steam,youtube
   personalhub status
   ```

   `personalhub onboarding --all` 会检查全部六个平台。B 站和网易云音乐需在本机扫码，步骤见平台配置。

3. **直接查询，或启动 MCP**

   ```bash
   personalhub steam library
   personalhub serve --profile safe
   ```

   在 Cursor 里接入时，可使用下文的 MCP 客户端配置。

## 🧭 当前项目使用方式

- **配置入口**：`personalhub onboarding` 支持交互式配置，也可用 `--set KEY=VALUE` 为脚本提供参数。
- **CLI 和 MCP** 共用平台操作、参数和错误处理。`personalhub <平台> --help` 可以查看该平台的命令。
- **Skills** 提供助手可用的配置和使用流程，跨平台检查由 `personalhub-manager` 负责。

## 🌟 功能特性

### 🎮 Steam 集成

- 获取你的游戏库和详细统计信息及游戏时长
- 查看最近的游戏活动和当前正在玩的游戏
- 获取详细的游戏信息和成就
- 与朋友比较游戏库并获得推荐
- 分析游戏习惯和偏好

### 🎥 YouTube 集成

- 搜索 YouTube 视频并获取详细视频信息
- 获取频道信息和热门视频
- 通过 OAuth2 访问个人数据（订阅、播放列表、喜欢的视频）
- 本地令牌文件包含刷新令牌时，可自动续期

### 📺 Bilibili 集成

- 获取用户资料信息和统计数据
- 搜索视频并获取详细视频信息
- 访问个人数据（观看历史、收藏、点赞视频、投币历史）
- 获取关注列表和用户上传的视频
- 浏览"稍后再看"列表和个人收藏

### 🎵 Spotify 集成

- 完整的 OAuth2 认证和自动令牌管理
- 获取用户档案和音乐库数据
- 访问热门艺术家、曲目和最近播放的音乐
- 社交功能：关注/取消关注艺术家和播放列表
- 音乐库管理：保存的曲目、专辑、节目、单集、有声读物
- 查看个人播放列表及其内容，关注或取消关注播放列表

### 💬 Reddit 集成

- 完整的 OAuth2 认证和自动令牌管理
- 访问用户账户信息、karma分解和偏好设置
- 获取发布的帖子、评论和用户活动概览
- 查看保存的内容、隐藏的帖子和投票历史
- 探索订阅的社区和版主权限
- 消息系统访问（收件箱、未读、已发送消息）

### 🎧 网易云音乐集成

- 读取已登录账号的资料、最近播放和喜欢的歌曲
- 查看创建或收藏的歌单及歌单曲目
- 查看最近一周或全部时间的听歌排行

## 📦 安装和设置

### 1. 安装依赖

**使用 uv**

```bash
uv sync
source .venv/bin/activate
```

**使用 pip 和虚拟环境**

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install --no-deps -e .
```

使用 conda 时，可先创建并激活 Python 3.12 环境，再执行上面的两条 `pip install` 命令。Windows PowerShell 的激活命令是 `.venv\Scripts\Activate.ps1` 或 `venv\Scripts\Activate.ps1`，取决于环境目录名。

### 2. 配置平台

可以运行引导，也可以复制示例文件后手动编辑。

```bash
cp config.example config
```

配置优先级为已有的非空环境变量、仓库根目录的 `config`，以及在 `config` 不存在时使用的 `.env`。先用 `personalhub onboarding --all --dry-run` 查看哪些平台还需要配置。

## 🔧 平台配置

### 🎮 Steam API 设置

#### 获取 Steam API 密钥

1. 访问 [Steam Web API Key 页面](https://steamcommunity.com/dev/apikey)
2. 登录你的 Steam 账户
3. 输入域名（开发时可以使用 `localhost`）
4. 复制生成的 API 密钥

#### 获取 Steam 用户 ID

1. 前往你的 Steam 个人资料页面
2. 查看 URL，例如：`https://steamcommunity.com/profiles/76561198123456789/`
3. 数字 `76561198123456789` 就是你的 Steam ID

#### 配置：

```bash
STEAM_API_KEY=your_steam_api_key_here
STEAM_USER_ID=your_steam_user_id_here
```

### 🎥 YouTube API 设置

#### 获取 YouTube API 密钥

1. 访问 [Google Cloud Console](https://console.cloud.google.com/)
2. 创建新项目或选择现有项目
3. 启用 YouTube Data API v3：
   - 前往"API 和服务" > "库"
   - 搜索"YouTube Data API v3"
   - 点击"启用"
4. 创建凭据：
   - 前往"API 和服务" > "凭据"
   - 点击"创建凭据" > "API 密钥"
   - 复制生成的 API 密钥

#### 配置：

```bash
YOUTUBE_API_KEY=your_youtube_api_key_here
```

#### OAuth2 设置（可选 - 用于访问个人数据）
要访问个人 YouTube 数据（订阅、播放列表和点赞视频），你需要 OAuth2：

1. 在 Google Cloud Console 中创建 OAuth2 凭据
2. 下载客户端密钥文件
3. 使用 `personalhub youtube setup-oauth` 和 `complete-oauth` 完成授权，也可调用对应的 MCP 工具
4. **推荐方式**：使用自动令牌管理
   - 令牌会自动保存到 `youtube_tokens.json` 文件
   - 系统会自动检测过期并刷新令牌
   - 无需在 MCP 配置中设置 `YOUTUBE_ACCESS_TOKEN`

5. **备用方式**：手动设置环境变量
```bash
YOUTUBE_ACCESS_TOKEN=your_oauth2_access_token  # 可选，作为备用
```

### 📺 Bilibili 设置

安装 [azazo1/bili-cli](https://github.com/azazo1/bili-cli/releases)，在本机运行 `bili me login` 扫码。[B 站接入指南](platforms/bilibili/README_zh.md)说明了程序路径、只读配置和会话存储。

### 🎵 Spotify API 设置

> 📖 **详细设置指南**：[platforms/spotify/README.md](platforms/spotify/README.md) | [中文指南](platforms/spotify/README_zh.md)

**快速总结**：

1. 在 [Spotify 开发者控制台](https://developer.spotify.com/dashboard) 创建 Spotify 应用
2. 在应用设置中配置重定向 URI
3. 使用对应平台的 `setup-oauth` 和 `complete-oauth` 命令，或调用对应的 MCP 工具

**配置：**
```bash
SPOTIFY_CLIENT_ID=your_spotify_client_id_here
SPOTIFY_CLIENT_SECRET=your_spotify_client_secret_here
SPOTIFY_REDIRECT_URI=your_registered_redirect_uri
# OAuth2 令牌在认证后自动管理
```

### 💬 Reddit API 设置

> 📖 **详细设置指南**：[platforms/reddit/README.md](platforms/reddit/README.md) | [中文指南](platforms/reddit/README_zh.md)

**快速总结**：

1. 在 [Reddit Apps](https://www.reddit.com/prefs/apps) 创建 Reddit 应用
2. 配置为"web app"并设置重定向 URI
3. 使用对应平台的 `setup-oauth` 和 `complete-oauth` 命令，或调用对应的 MCP 工具

**配置：**
```bash
REDDIT_CLIENT_ID=your_reddit_client_id_here
REDDIT_CLIENT_SECRET=your_reddit_client_secret_here
REDDIT_REDIRECT_URI=http://localhost:8888/callback
# OAuth2 令牌在认证后自动管理
```

### 🎧 网易云音乐设置

安装 Node.js 22 或更新版本，再按[网易云音乐接入指南](platforms/netease/README.md)安装固定版本的本地适配器并扫码登录。登录后运行 `personalhub netease credentials` 检查会话。

## 🖥️ Cursor 配置

先在本地配好凭据，再把以下配置加入 Cursor 的 MCP 设置。把 `command` 改成虚拟环境中 `personalhub` 的绝对路径。Windows 下入口位于环境的 `Scripts` 目录。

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

| Profile | 开放范围 |
| --- | --- |
| `safe` | 23 个精选工具，`personalhub serve` 的默认配置 |
| `full` | 全部 99 个工具，包括个人数据查询和平台支持的写入操作 |
| `minimal` | 连通性与整体状态 |

可以用重复的 `--allow-tool` 参数单独添加工具。例如，想在 `safe` 下查询网易云最近播放，可用 `personalhub serve --profile safe --allow-tool get_netease_recent_plays`。

## 🔄 YouTube 智能令牌管理

YouTube 公共查询使用 API Key。订阅、播放列表和点赞视频还需要 OAuth2，初次授权步骤见 [YouTube 接入指南](platforms/youtube/README_zh.md)。

个人查询优先使用调用时显式传入的 access token，其次使用本地令牌文件（支持自动刷新），最后读取 `YOUTUBE_ACCESS_TOKEN` 环境变量。可以用 `personalhub youtube token-status` 查看本地令牌状态，用 `personalhub youtube refresh-token` 手动刷新。刷新失败或授权失效时需要重新授权。

## 🛠️ 可用工具

以下是各平台常用的 MCP 工具。完整命令可用 `personalhub <平台> --help` 查看。

### 🎮 Steam 工具

- `get_steam_library()` - 获取你的游戏库和统计信息
- `get_steam_recent_activity()` - 获取最近的游戏活动
- `get_steam_friends()` - 获取你的 Steam 好友列表
- `get_steam_profile()` - 获取 Steam 个人资料信息
- `get_player_achievements(app_id)` - 获取特定游戏的成就
- `get_user_game_stats(app_id)` - 获取详细的游戏统计信息
- `get_friends_current_games()` - 查看朋友们正在玩的游戏
- `compare_games_with_friend(friend_steamid)` - 比较游戏库
- `get_friend_game_recommendations(friend_steamid)` - 获取游戏推荐

### 🎥 YouTube 工具

- `search_youtube_videos(query)` - 搜索视频
- `get_video_details(video_id)` - 获取详细视频信息
- `get_channel_info(channel_id)` - 获取频道信息
- `get_trending_videos()` - 获取热门视频
- `get_youtube_subscriptions()` - 获取你的订阅（需要 OAuth2）
- `get_youtube_playlists()` - 获取你的播放列表（需要 OAuth2）
- `get_youtube_liked_videos()` - 获取你喜欢的视频（需要 OAuth2）
- `refresh_youtube_token()` - 手动刷新 OAuth2 令牌
- `get_youtube_token_status()` - 检查 OAuth2 令牌状态

### 📺 Bilibili 工具

- `get_bilibili_user_info(uid)` - 获取用户资料信息
- `get_my_bilibili_profile()` - 获取你自己的资料
- `search_bilibili_videos(keyword)` - 搜索视频
- `get_bilibili_video_info(bvid)` - 获取详细视频信息
- `get_bilibili_user_videos(uid)` - 获取用户上传的视频
- `get_bilibili_following_list()` - 获取你的关注列表
- `get_bilibili_watch_history()` - 获取你的观看历史
- `get_bilibili_favorites()` - 获取你的收藏夹
- `get_bilibili_recent_likes()` - 获取你点赞的视频
- `get_bilibili_recent_coins()` - 获取你投币的视频
- `get_bilibili_toview_list()` - 获取你的"稍后再看"列表

### 🎵 Spotify 工具（共 24 个）

**认证和配置工具：**

- `test_spotify_credentials()` - 测试 API 凭据
- `setup_spotify_oauth()` - 初始化 OAuth 流程
- `complete_spotify_oauth()` - 完成 OAuth 认证
- `get_spotify_token_status()` - 获取令牌状态
- `refresh_spotify_token()` - 手动刷新令牌

**音乐发现和社交工具：**

- `get_current_user_profile()` - 获取你的 Spotify 档案
- `get_user_top_items()` - 获取热门艺术家/曲目
- `get_user_recently_played()` - 获取最近播放的音乐
- `get_followed_artists()` - 获取关注的艺术家
- `follow_artists_or_users()` / `unfollow_artists_or_users()` - 社交功能

**音乐库和播放列表工具：**

- `get_user_saved_tracks()` / `get_user_saved_albums()` - 音乐库管理
- `get_user_saved_shows()` / `get_user_saved_episodes()` - 播客内容
- `get_current_user_playlists()` / `get_playlist_items()` - 播放列表操作

### 💬 Reddit 工具（共 24 个）

**认证和配置工具：**

- `test_reddit_credentials()` - 测试 API 凭据
- `setup_reddit_oauth()` - 初始化 OAuth 流程
- `complete_reddit_oauth()` - 完成 OAuth 认证
- `get_reddit_token_status()` - 获取令牌状态
- `refresh_reddit_token()` - 手动刷新令牌
- `auto_refresh_reddit_token_if_needed()` - 自动令牌管理

**账户信息工具：**

- `get_reddit_current_user_profile()` - 获取当前 Reddit 账号资料
- `get_user_subreddits()` - 获取订阅的社区
- `get_user_trophies()` - 获取 Reddit 奖杯和成就
- `get_user_preferences()` - 获取账户设置
- `get_user_karma_breakdown()` - 获取 karma 分布
- `get_moderated_subreddits()` - 获取管理的社区
- `get_contributor_subreddits()` - 获取贡献者权限

**内容和活动工具：**

- `get_user_submitted_posts()` - 获取发布的帖子
- `get_user_comments()` - 获取评论历史
- `get_user_overview()` - 获取混合活动时间线
- `get_saved_content()` - 获取保存的帖子/评论
- `get_hidden_posts()` - 获取隐藏的内容
- `get_upvoted_content()` - 获取点赞的内容
- `get_downvoted_content()` - 获取点踩的内容

**消息工具：**

- `get_inbox_messages()` - 获取收件箱消息
- `get_unread_messages()` - 获取未读消息
- `get_sent_messages()` - 获取已发送消息

### 🎧 网易云音乐工具

- `get_my_netease_profile()` - 获取当前账号资料
- `get_netease_recent_plays()` - 获取最近播放记录
- `get_netease_liked_songs()` - 分页读取喜欢的歌曲
- `get_netease_user_playlists()` - 获取创建或收藏的歌单
- `get_netease_playlist_tracks(playlist_id)` - 读取指定歌单的曲目
- `get_netease_listening_rank()` - 查看最近一周或全部时间的排行

### 🔧 系统工具

- `test_connection()` - 测试 MCP 服务器是否正常工作
- `get_personalization_status()` - 获取整体平台状态
- `test_steam_credentials()` - 测试 Steam API 配置
- `test_youtube_credentials()` - 测试 YouTube API 配置
- `test_bilibili_credentials()` - 测试 Bilibili 配置
- `test_spotify_credentials()` - 测试 Spotify API 配置
- `test_reddit_credentials()` - 测试 Reddit API 配置
- `test_netease_credentials()` - 验证网易云音乐登录状态

## 💬 使用示例

### 游戏分析

- "我最近在玩什么游戏？"
- "显示我玩得最多的 Steam 游戏"
- "我的朋友推荐什么游戏？"
- "比较我和朋友的游戏库"

### 视频内容发现

- "找一些关于机器学习的 YouTube 视频"
- "今天 YouTube 上有什么热门视频？"
- "显示我在 YouTube 上点赞的视频"
- "找一些关于编程的热门 Bilibili 视频"

### 个人数据洞察

- "分析我的游戏习惯和偏好"
- "我最近点赞的 YouTube 视频集中在哪些主题？"
- "显示我的 Bilibili 收藏和点赞视频"

### 音乐和音频分析

- "我最近在 Spotify 上最常听哪些艺术家？"
- "显示我的播放模式并发现音乐偏好"
- "我这个月的热门曲目是什么？"
- "基于我的 Spotify 数据寻找新的音乐推荐"
- "根据我在网易云的最近播放记录，总结最近常听的歌手。"

### Reddit 活动分析

- "我在 Reddit 上最活跃的社区是哪些？"
- "显示我最近的 Reddit 帖子和评论"
- "我在不同 subreddit 的 karma 分布是怎样的？"
- "找到我保存的 Reddit 内容并分析我的兴趣"

## 🧩 Skills（面向 CLI）

仓库的 `skills/` 目录，将 `personalhub` CLI 能力拆分为独立 skills：

- `personalhub-onboarding`（统一凭据引导入口）
- `personalhub-manager`（聚合管理 skill）
- `personalhub-status`
- `personalhub-steam`
- `personalhub-youtube`
- `personalhub-bilibili`
- `personalhub-spotify`
- `personalhub-reddit`

各 skill 独立触发。网易云操作可以直接通过 CLI 或开放对应工具后从 MCP 调用。

## 🚀 开发

### 运行和测试

```bash
personalhub profiles
personalhub serve --profile full
python -m unittest discover -s tests -v
```

如果用 uv 且未激活虚拟环境，在命令前加 `uv run`。直接运行 `python server.py` 时默认使用 `full`，可通过 `MCP_TOOL_PROFILE` 和 `MCP_EXTRA_ALLOWED_TOOLS` 设置工具范围。

### CLI 示例

```bash
personalhub onboarding --platform steam --set STEAM_API_KEY=xxx --set STEAM_USER_ID=7656119xxx
personalhub steam recent-activity
personalhub youtube search -q "Python"
personalhub bilibili search -k "编程"
personalhub spotify recent --limit 20
personalhub reddit subreddits --limit 20
personalhub netease recent --limit 20
```

CLI 会将结构化结果输出为 JSON，失败的查询以退出码 `1` 结束。MCP 将同一个服务错误报告为工具调用失败。

### 添加新平台

在平台模块里用 `@operation("命令名")` 声明共享操作，把平台加入统一注册表。CLI、MCP、引导配置和状态检查都从注册表读取平台信息。参见[平台接入指南](platforms/README.md#adding-a-platform)。

## 🔒 隐私和安全

- API Key、OAuth2 令牌和扫码会话保存在用户本机。请勿提交 `config`、`.env`、令牌文件或会话文件。
- 查询从本机发往对应平台，也可以走你配置的代理。通过 MCP 调用时，工具结果会返回给发起请求的客户端。
- 只配置自己需要使用的平台，并按需要选择 MCP profile。

## 🆘 故障排除

**问：`status` 显示已配置，为什么查询仍失败？**

答：`personalhub status` 检查配置是否齐全。Steam、YouTube、Spotify 和 Reddit 的 `credentials` 命令检查必要配置项，实际访问权限需通过一条查询验证。B 站和网易云的 `credentials` 命令会检查本地登录能否使用。

**问：找不到个人数据工具怎么办？**

答：检查 MCP 客户端配置里选用的 profile。`personalhub profiles` 会列出可用的 profile。可以用 `--allow-tool` 添加具体工具，或选择 `full`。

**问：B 站或网易云登录失效怎么办？**

答：按对应接入指南在本机续登，再运行 `personalhub bilibili credentials` 或 `personalhub netease credentials`。

**问：YouTube 查询提示配额或 OAuth 错误怎么办？**

答：如果返回配额错误，在 Google Cloud 项目里检查 YouTube Data API 配额。如果是个人查询的授权错误，先看 `personalhub youtube token-status`，必要时重新授权。

## 🤝 贡献

欢迎贡献！以下是你可以帮助的方式：

1. **Fork 仓库**
2. **创建功能分支**：`git checkout -b feature/amazing-feature`
3. **进行更改**并在适用时添加测试
4. **提交更改**：`git commit -m 'Add amazing feature'`
5. **推送到分支**：`git push origin feature/amazing-feature`
6. **打开 Pull Request**

## 📄 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件。

## 🙏 致谢

- [模型上下文协议 (MCP)](https://modelcontextprotocol.io/) 提供了出色的协议
- [Anthropic](https://www.anthropic.com/) 开发了 Claude 和 MCP
- 所有使这种集成成为可能的平台 API

## ⭐ Star 历史

如果你觉得这个项目有用，请考虑在 GitHub 上给它一个 star！

---

**用 ❤️ 为连接你的数字生活与 AI 而制作**
