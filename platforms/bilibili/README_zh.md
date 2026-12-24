# Bilibili 接入

PersonalizationMCP 使用 [azazo1/bili-cli](https://github.com/azazo1/bili-cli/releases) 的 Go 版命令行工具。将 `bili` 加入 PATH，或者通过 `BILIBILI_CLI_BIN` 指定程序的绝对路径。

1. 在自己的终端运行 `bili me login`，用 B 站 App 扫码确认。
2. 将生成的 `auth.json` 保存在仓库外的私有配置目录。如果使用自定义目录，登录时和启动 PersonalizationMCP 时使用同一个 `BILI_CONFIG_DIR`。
3. 在 CLI 的 `config.toml` 中将 `safety.read_only` 设为 `true`。如需代理，可在本地 PersonalizationMCP 配置中设置 `BILIBILI_CLI_PROXY`。
4. 运行 `personalhub bilibili credentials` 检查登录状态。输出只包含状态。

现有工具支持个人资料、关注、UP 主投稿、视频搜索和详情、收藏夹、观看历史和稍后再看。CLI 会标准化返回结果，部分查询的附加字段会减少。观看历史、私密收藏等需要登录的工具适合在仅账号本人使用的 MCP 配置中运行。
