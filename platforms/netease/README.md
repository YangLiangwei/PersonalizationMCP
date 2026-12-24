# 网易云音乐

PersonalizationMCP uses [NeteaseCloudMusicApiEnhanced](https://github.com/NeteaseCloudMusicApiEnhanced/api-enhanced) v4.42.0 through a local Node.js subprocess. npm marks this package as deprecated. The integration uses a pinned version and the provider's read endpoints.

Install the adapter dependency with Node.js 22 or newer.

    npm install --prefix ~/.local/share/personalizationmcp/netease --save-exact --ignore-scripts @neteasecloudmusicapienhanced/api@4.42.0

From the PersonalizationMCP repository, start a local login and open the generated image before it expires.

    node platforms/netease/bridge.cjs login /tmp/netease-login.png

Scan it in the NetEase Cloud Music app and confirm. The adapter saves the confirmed session in the owner-only file `~/.config/personalizationmcp/netease/auth.json`. For another login attempt, choose a fresh image path. You can set `NETEASE_API_DIR`, `NETEASE_AUTH_FILE`, and `NETEASE_API_PROXY` locally if you need a different location or network route.

Use the CLI after signing in.

```sh
personalhub netease credentials
personalhub netease recent --limit 20
personalhub netease --help
```

The `full` profile exposes these tools. You can also select individual tools through the existing MCP allowlist.

- `get_my_netease_profile`
- `get_netease_recent_plays`
- `get_netease_liked_songs`
- `get_netease_user_playlists`
- `get_netease_playlist_tracks`
- `get_netease_listening_rank`
