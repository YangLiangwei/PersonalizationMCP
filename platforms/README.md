# Platform integrations

PersonalizationMCP shares the same platform operations between the `personalhub` CLI and the MCP server. Each operation has a CLI command name, a typed Python signature, and a docstring. MCP uses the Python function name as the tool name.

| Platform | CLI group | Setup |
|---|---|---|
| Steam | `personalhub steam` | [Steam](steam/README.md) |
| YouTube | `personalhub youtube` | [YouTube](youtube/README.md) |
| Bilibili | `personalhub bilibili` | [Bilibili](bilibili/README.md) |
| Spotify | `personalhub spotify` | [Spotify](spotify/README.md) |
| Reddit | `personalhub reddit` | [Reddit](reddit/README.md) |
| NetEase Cloud Music | `personalhub netease` | [NetEase](netease/README.md) |

Use `personalhub <platform> --help` to find operations. MCP's `full` profile exposes the complete set, and the other profiles use allowlists in [server.py](../server.py).

## Adding a platform

1. Put provider access in `services/` and define typed operations in `platforms/<platform>/<platform>_operations.py`. Use `@operation("command-name")` for each operation exposed through CLI and MCP.
2. Mark the credential check with `credential_check=True`. Raise `OperationError` for expected service failures. Successful operations return their data directly. The CLI reports those failures with exit code 1 and MCP reports a tool error.
3. Register the module and its configuration requirements in [platforms_config.py](common/platforms_config.py). The registry drives onboarding, status, CLI commands, and MCP registration.
