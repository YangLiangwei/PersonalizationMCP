"""YouTube OAuth setup and token management."""

import logging
import os
import time
from typing import Dict

from platforms.common.operations import OperationError
from platforms.youtube.youtube_oauth_helper import get_device_code, poll_for_token
from platforms.youtube.youtube_token_manager import get_token_manager

from services.private_files import write_private_json


logger = logging.getLogger(__name__)


def get_valid_oauth_token(access_token: str | None = None) -> str | None:
    """
    获取有效的OAuth令牌的统一逻辑
    优先级：
    1. 显式传入的access_token（如果不为None且不为空字符串）
    2. 令牌管理器自动获取的有效令牌（优先使用，自动刷新）
    3. 环境变量中的令牌（作为备用）
    """
    # 1. 如果显式传入了有效的access_token，直接使用
    if access_token and access_token.strip() and access_token != "null":
        return access_token

    # 2. 优先尝试使用令牌管理器获取有效令牌（自动刷新）
    try:
        token_manager = get_token_manager()
        managed_token = token_manager.get_valid_access_token()
        if managed_token:
            return managed_token
    except Exception:
        logger.debug("⚠️ 令牌管理器获取失败")

    # 3. 备用：尝试从环境变量获取
    env_token = os.getenv("YOUTUBE_ACCESS_TOKEN")
    if env_token and env_token.strip():
        return env_token

    return None


def refresh_youtube_token() -> Dict:
    """手动刷新 YouTube 访问令牌。"""
    new_token = get_token_manager().force_refresh()
    if not new_token:
        raise OperationError("刷新 YouTube 访问令牌失败。")
    return {
        "success": True,
        "message": "✅ 成功刷新YouTube访问令牌",
    }


def auto_refresh_youtube_token_if_needed() -> Dict:
    """检查 YouTube 令牌状态，并在临近过期时刷新。"""
    status = get_youtube_token_status()
    remaining = status.get("remaining_time", 0)
    if not status.get("needs_refresh") and remaining > 300:
        return {
            "success": True,
            "action": "no_refresh_needed",
            "message": f"✅ 令牌仍然有效，剩余 {remaining} 秒",
            "remaining_time": remaining,
        }

    result = refresh_youtube_token()
    return {
        **result,
        "action": "refreshed",
        "message": "✅ 自动刷新YouTube访问令牌成功",
        "remaining_time": get_youtube_token_status().get("remaining_time", 0),
    }


def get_youtube_token_status() -> Dict:
    """获取YouTube令牌状态信息"""
    token_manager = get_token_manager()
    status = token_manager.get_token_status()
    if "error" in status:
        raise OperationError(status["error"])
    return status



def setup_youtube_oauth(client_id: str, client_secret: str) -> Dict:
    """
    设置YouTube OAuth2认证（首次认证）

    Args:
        client_id: Google OAuth2 Client ID
        client_secret: Google OAuth2 Client Secret

    Returns:
        包含认证状态和下一步操作的字典
    """
    try:
        # 验证输入
        if not client_id or not client_secret:
            raise OperationError("请提供有效的 Google OAuth2 Client ID 和 Client Secret。")

        # 获取设备代码
        logger.debug("🔄 正在获取设备代码...")
        device_info = get_device_code(client_id)

        if not device_info or 'device_code' not in device_info:
            raise OperationError(
                "获取设备代码失败。请在 Google Cloud Console 检查 Client ID、YouTube Data API v3 "
                "和 TV and Limited Input device 客户端类型。"
            )

        # 返回用户需要执行的操作
        return {
            "success": True,
            "status": "waiting_for_authorization",
            "verification_url": device_info.get('verification_url', 'https://www.google.com/device'),
            "user_code": device_info.get('user_code'),
            "device_code": device_info.get('device_code'),
            "expires_in": device_info.get('expires_in', 1800),
            "interval": device_info.get('interval', 5),
            "instructions": [
                f"1. 在任何设备上打开浏览器访问: {device_info.get('verification_url', 'https://www.google.com/device')}",
                f"2. 输入代码: {device_info.get('user_code')}",
                "3. 使用你的Google账户登录并授权PersonalizationMCP",
                "4. 完成授权后，调用 complete_youtube_oauth 工具完成设置"
            ],
            "next_tool": "complete_youtube_oauth",
            "temp_data": {
                "client_id": client_id,
                "device_code": device_info.get('device_code')
            }
        }

    except OperationError:
        raise
    except Exception as e:
        raise OperationError(
            "设置 YouTube OAuth 失败。请检查网络连接、Google Cloud Console 配置和 API 配额。"
        ) from e



def complete_youtube_oauth(client_id: str, client_secret: str, device_code: str) -> Dict:
    """
    完成YouTube OAuth2认证（获取令牌）

    Args:
        client_id: Google OAuth2 Client ID
        client_secret: Google OAuth2 Client Secret
        device_code: 从setup_youtube_oauth获得的设备代码

    Returns:
        认证完成状态
    """
    try:
        logger.debug("⏳ 正在等待用户授权...")

        # 轮询获取令牌
        tokens = poll_for_token(client_id, client_secret, device_code, interval=5)

        if not tokens or 'access_token' not in tokens:
            raise OperationError("获取访问令牌失败。请重新运行 setup_youtube_oauth 开始新的认证流程。")

        # 保存令牌到文件
        token_data = {
            'client_id': client_id,
            'client_secret': client_secret,
            'access_token': tokens['access_token'],
            'refresh_token': tokens.get('refresh_token'),
            'token_type': tokens.get('token_type', 'Bearer'),
            'expires_in': tokens.get('expires_in', 3600),
            'scope': tokens.get('scope', 'https://www.googleapis.com/auth/youtube.readonly'),
            'refreshed_at': int(time.time())
        }

        # 保存到youtube_tokens.json
        write_private_json(get_token_manager().tokens_file, token_data)

        # 更新环境变量
        os.environ['YOUTUBE_ACCESS_TOKEN'] = tokens['access_token']

        return {
            "success": True,
            "message": "✅ YouTube OAuth2认证设置完成！",
            "token_info": {
                "token_type": token_data['token_type'],
                "expires_in": f"{token_data['expires_in']}秒",
                "scope": token_data['scope']
            },
            "features_unlocked": [
                "获取点赞视频 (get_youtube_liked_videos)",
                "获取订阅列表 (get_youtube_subscriptions)",
                "获取播放列表 (get_youtube_playlists)"
            ],
            "auto_refresh": "令牌将自动刷新，无需手动管理"
        }

    except OperationError:
        raise
    except Exception as e:
        raise OperationError(
            "完成 YouTube OAuth 失败。请检查浏览器授权、设备代码和网络连接。"
        ) from e
