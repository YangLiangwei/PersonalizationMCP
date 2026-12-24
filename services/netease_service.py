"""Local Node provider for NetEase Cloud Music account queries."""

import json
import os
from pathlib import Path
import shutil
import subprocess

from platforms.common.operations import OperationError


_BRIDGE = Path(__file__).resolve().parents[1] / "platforms" / "netease" / "bridge.cjs"
_ENV_KEYS = {
    "PATH", "HOME", "USERPROFILE", "SYSTEMROOT", "NODE_EXTRA_CA_CERTS", "LANG",
    "NETEASE_API_DIR", "NETEASE_AUTH_FILE", "NETEASE_API_PROXY",
}


def query(action: str, limit: int = 20, offset: int = 0, option: str = "") -> dict:
    if not 1 <= limit <= 50 or offset < 0:
        raise OperationError("Limit must be 1–50 and offset must be a nonnegative integer.")
    env = {key: value for key, value in os.environ.items() if key in _ENV_KEYS}
    node = os.getenv("NETEASE_NODE_BIN") or "node"
    try:
        result = subprocess.run(
            [node, str(_BRIDGE), action, str(limit), str(offset), option],
            env=env, cwd=_BRIDGE.parent, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=24,
        )
    except FileNotFoundError:
        raise OperationError("Node.js is required for the NetEase integration.")
    except subprocess.TimeoutExpired:
        raise OperationError("The NetEase query timed out.")
    except OSError:
        raise OperationError("The NetEase query could not be started.")
    try:
        body = json.loads(result.stdout)
    except ValueError:
        raise OperationError("The NetEase query did not return usable data.")
    if isinstance(body, dict) and body.get("error"):
        raise OperationError(str(body["error"]))
    if not isinstance(body, dict) or result.returncode:
        raise OperationError("The NetEase query did not return usable data.")
    return body


def is_configured() -> bool:
    home = Path.home()
    auth_file = Path(os.getenv("NETEASE_AUTH_FILE") or home / ".config/personalizationmcp/netease/auth.json")
    api_dir = Path(os.getenv("NETEASE_API_DIR") or home / ".local/share/personalizationmcp/netease")
    # The bridge resolves relative paths from its working directory.
    auth_file = _BRIDGE.parent / auth_file
    provider = _BRIDGE.parent / api_dir / "node_modules/@neteasecloudmusicapienhanced/api/package.json"
    node = os.getenv("NETEASE_NODE_BIN") or "node"
    if os.path.dirname(node):
        node = str(_BRIDGE.parent / node)
    return bool(shutil.which(node) and auth_file.is_file() and provider.is_file())
