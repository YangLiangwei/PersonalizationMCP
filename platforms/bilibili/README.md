# Bilibili

PersonalizationMCP uses the Go CLI from [azazo1/bili-cli](https://github.com/azazo1/bili-cli/releases). Install its `bili` binary on PATH or set `BILIBILI_CLI_BIN` to the binary's absolute path.

1. Run `bili me login` in your own terminal and confirm the QR code on your phone.
2. Keep the resulting `auth.json` in the CLI's private configuration directory outside the repository. If you use a custom directory, give the CLI and PersonalizationMCP the same `BILI_CONFIG_DIR`.
3. Set `safety.read_only = true` in the CLI's `config.toml` for this integration. If needed, set `BILIBILI_CLI_PROXY` in your local PersonalizationMCP configuration.
4. Run `personalhub bilibili credentials` to check login. The command reports status without printing credentials.

The existing MCP tools cover profile, following, uploaded videos, search, video details, favorite folders, history, and watch later. Some queries return fewer metadata fields because the CLI normalizes upstream results. Keep history, private favorites, and other signed-in account tools in a private MCP profile for use by the account owner.
