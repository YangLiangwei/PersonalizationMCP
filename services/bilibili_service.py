"""Read-only Bilibili queries backed by azazo1/bili-cli."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx


class BilibiliQueryError(Exception):
    """A fixed, credential-free message suitable for an MCP response."""


def _number(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _timestamp(value: Any) -> int:
    if isinstance(value, str):
        try:
            return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp())
        except (ValueError, OverflowError):
            pass
    return _number(value)


def _items(data: Any) -> list[dict]:
    rows = data.get("items", []) if isinstance(data, dict) else data
    return [item for item in rows if isinstance(item, dict)] if isinstance(rows, list) else []


def _video(item: dict) -> dict:
    candidate = item.get("bvid") or item.get("id") or ""
    bvid = candidate if isinstance(candidate, str) and re.fullmatch(r"BV[0-9A-Za-z]{10}", candidate) else ""
    return {
        "bvid": bvid,
        "aid": _number(item.get("aid", item.get("id"))),
        "title": item.get("title", ""),
        "url": f"https://www.bilibili.com/video/{bvid}" if bvid else "",
    }


def _video_stats(source: dict) -> dict:
    return {key: source[key] for key in ("view", "danmaku", "reply", "favorite", "coin", "share", "like") if key in source}


def _uploader(item: dict) -> dict:
    owner = item.get("owner") or {}
    return {"mid": _number(owner.get("id")), "name": owner.get("name", item.get("author", ""))}


class BilibiliService:
    @staticmethod
    def _config_dir() -> Path:
        configured = os.getenv("BILI_CONFIG_DIR")
        if configured:
            return Path(configured).expanduser()
        local = Path.home() / ".config" / "personalizationmcp" / "bili-cli"
        return local if local.is_dir() else Path.home() / ".config" / "bilibili-cli"

    @staticmethod
    def _binary() -> str:
        path = os.getenv("BILIBILI_CLI_BIN")
        if path:
            return str(Path(path).expanduser())
        local = Path.home() / ".local" / "share" / "personalizationmcp" / "bili"
        return str(local) if local.is_file() else shutil.which("bili") or "bili"

    @classmethod
    def is_configured(cls) -> bool:
        return bool(shutil.which(cls._binary()) and (cls._config_dir() / "auth.json").is_file())

    @classmethod
    def _run(cls, *args: str) -> Any:
        # Keep platform secrets and arbitrary CLI endpoint overrides out of the subprocess.
        env = {
            key: value for key, value in os.environ.items()
            if key in {"PATH", "HOME", "USERPROFILE", "SYSTEMROOT", "LANG", "SSL_CERT_FILE"}
            or key.upper() in {"HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY", "ALL_PROXY"}
        }
        env["BILI_CONFIG_DIR"] = str(cls._config_dir().resolve())
        proxy = os.getenv("BILIBILI_CLI_PROXY")
        if proxy:
            env = {key: value for key, value in env.items() if not key.upper().endswith("_PROXY")}
            env.update(HTTPS_PROXY=proxy, HTTP_PROXY=proxy)
        try:
            result = subprocess.run(
                [cls._binary(), *args], env=env, capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=25,
            )
        except FileNotFoundError:
            raise BilibiliQueryError("Go bili-cli executable not found") from None
        except subprocess.TimeoutExpired:
            raise BilibiliQueryError("Bilibili query timed out") from None
        except OSError:
            raise BilibiliQueryError("Go bili-cli could not be started") from None
        try:
            response = json.loads(result.stdout)
        except ValueError:
            raise BilibiliQueryError("Go bili-cli did not return a JSON response") from None
        if not isinstance(response, dict):
            raise BilibiliQueryError("Unexpected Go bili-cli response")
        if result.returncode or response.get("ok") is not True:
            error = response.get("error")
            code = error.get("code") if isinstance(error, dict) else None
            if code == "not_authenticated":
                raise BilibiliQueryError("Bilibili login required. Sign in locally with bili me login.")
            if code == "rate_limited":
                raise BilibiliQueryError("Bilibili rate limited the request")
            if code == "permission_denied":
                raise BilibiliQueryError("Bilibili denied access to this data")
            if code == "invalid_input":
                raise BilibiliQueryError("Bilibili query input is invalid")
            raise BilibiliQueryError("Bilibili query failed")
        return response.get("data")

    @classmethod
    def _owner_uid(cls) -> int:
        # Used only for identifying the owner, never echoed as credential diagnostics.
        try:
            data = json.loads((cls._config_dir() / "auth.json").read_text(encoding="utf-8"))
            return _number(data.get("dedeuserid")) if isinstance(data, dict) else 0
        except (OSError, ValueError):
            return 0

    @staticmethod
    def _public_space(path: str, **params: int) -> dict:
        # The CLI only lists the logged-in user's follows and favorite folders.
        proxy = os.getenv("BILIBILI_CLI_PROXY")
        try:
            response = httpx.get(
                f"https://api.bilibili.com{path}", params=params, timeout=10,
                headers={"User-Agent": "Mozilla/5.0", "Referer": "https://space.bilibili.com/"},
                proxy=proxy, trust_env=not proxy,
            )
            response.raise_for_status()
            value = response.json()
        except (httpx.HTTPError, httpx.InvalidURL, ValueError):
            raise BilibiliQueryError("Bilibili public profile query failed") from None
        if not isinstance(value, dict) or value.get("code") != 0 or not isinstance(value.get("data"), dict):
            raise BilibiliQueryError("Bilibili public profile data is unavailable")
        return value["data"]

    @classmethod
    def credentials_status(cls) -> str:
        try:
            data = cls._run("me", "status", "--json")
            if isinstance(data, dict) and data.get("authenticated") is True:
                return "✅ Bilibili login verified"
        except BilibiliQueryError as error:
            return f"❌ {error}"
        return "❌ Bilibili login required. Sign in locally with bili me login."

    @classmethod
    def get_config(cls) -> str:
        return f"Bilibili provider: azazo1/bili-cli\n{cls.credentials_status()}"

    @classmethod
    def _profile(cls, *args: str) -> dict:
        data = cls._run(*args, "--json")
        if not isinstance(data, dict) or not isinstance(data.get("user"), dict):
            raise BilibiliQueryError("Bilibili profile is unavailable")
        user = data["user"]
        relation = data.get("relation") or {}
        return {
            "uid": _number(user.get("id")),
            "name": user.get("name", ""),
            "sign": user.get("sign", ""),
            "level": user.get("level", 0),
            "follower": relation.get("follower", 0),
            "following": relation.get("following", 0),
            "vip": {key: (user.get("vip") or {})[key] for key in ("type", "status", "due_date")
                    if key in (user.get("vip") or {})},
            **({"coins": user.get("coins", 0)} if args == ("me",) else {}),
        }

    @classmethod
    def get_user_info(cls, uid: int) -> dict:
        return cls._profile("user", str(uid))

    @classmethod
    def get_my_profile(cls) -> dict:
        return cls._profile("me")

    @classmethod
    def following(cls, uid: int | None, page: int) -> dict:
        if uid is not None and uid != cls._owner_uid():
            public = cls._public_space("/x/relation/followings", vmid=uid, pn=page, ps=20)
            data = {"items": public.get("list", []), "total": public.get("total", 0)}
        else:
            data = cls._run("me", "following", "--page", str(page), "--json")
        rows = [
            {"uid": _number(item.get("id", item.get("mid"))),
             "name": item.get("name", item.get("uname", "")), "sign": item.get("sign", ""),
             **{key: item[key] for key in ("face", "official_verify", "vip") if key in item}}
            for item in _items(data)
        ]
        return {"total": data.get("total", len(rows)), "page": page, "following_list": rows}

    @classmethod
    def search_videos(cls, keyword: str, page: int = 1, order: str = "totalrank") -> dict:
        try:
            data = cls._run("search", "--type", "video", "--page", str(page), "--order", order, "--json", "--", keyword)
            rows = [
                {**_video(item), **{key: item[key] for key in ("author", "duration", "play", "danmaku") if key in item},
                 "pubdate": _timestamp(item.get("published_at"))}
                for item in _items(data)
            ]
            total = data.get("total") if isinstance(data, dict) else None
            return {"keyword": keyword, "page": page, "total_results": total, "videos": rows}
        except BilibiliQueryError as error:
            return {"error": str(error)}

    @classmethod
    def get_video_info(cls, bvid: str) -> dict:
        try:
            if not re.fullmatch(r"BV[0-9A-Za-z]{10}", bvid):
                raise BilibiliQueryError("Invalid Bilibili BV ID")
            data = cls._run("video", "--json", "--", bvid)
            if not isinstance(data, dict) or not isinstance(data.get("video"), dict):
                raise BilibiliQueryError("Bilibili video data is unavailable")
            item = data["video"]
            return {
                **_video(item), "description": item.get("description", ""), "duration": item.get("duration_seconds", 0),
                "owner": _uploader(item), "stats": _video_stats(item.get("stats") or {}),
                "pubdate": _timestamp(item.get("published_at")),
            }
        except BilibiliQueryError as error:
            return {"error": str(error)}

    @classmethod
    def user_videos(cls, uid: int, page: int) -> dict:
        size = 30
        data = cls._run("user", "video", str(uid), "--max", str(page * size), "--json")
        items = _items(data)
        rows = [
            {**_video(item), "description": item.get("description", ""), "duration": item.get("duration", ""),
             "play": (item.get("stats") or {}).get("view", 0), "danmaku": (item.get("stats") or {}).get("danmaku", 0),
             "created": _timestamp(item.get("published_at"))}
            for item in items[(page - 1) * size:page * size]
        ]
        total = len(items) if len(items) < page * size else None
        return {"uid": uid, "page": page, "total_count": total, "videos": rows}

    @classmethod
    def watch_history(cls, page: int) -> dict:
        data = cls._run("me", "history", "--page", str(page), "--max", "20", "--json")
        rows = []
        for item in _items(data):
            video = _video(item)
            viewed_at = _timestamp(item.get("viewed_at"))
            rows.append({
                "type": "video" if video["bvid"] else "unknown", "title": video["title"], "url": video["url"],
                "history": {"oid": video["aid"], "bvid": video["bvid"], "dt": viewed_at},
                "view_at": viewed_at, "owner": {"name": item.get("author", "")},
            })
        return {"page": page, "total_count": len(rows), "watch_history": rows}

    @classmethod
    def favorites(cls, uid: int | None, page: int) -> dict:
        owner = cls._owner_uid()
        if uid is not None and uid != owner:
            public = cls._public_space("/x/v3/fav/folder/created/list-all", up_mid=uid)
            items = _items(public.get("list"))
        else:
            items = _items(cls._run("me", "fav", "--json"))
        size = 20
        rows = [
            {"id": item.get("id", 0), "fid": item.get("fid", 0), "title": item.get("title", ""),
             "description": item.get("intro", ""), "media_count": item.get("media_count", 0),
             **{key: item[key] for key in ("cover", "ctime", "mtime", "type") if key in item}}
            for item in items[(page - 1) * size:page * size]
        ]
        return {"uid": uid or owner, "page": page, "total_count": len(items), "favorite_folders": rows}

    @classmethod
    def toview(cls) -> dict:
        data = cls._run("video", "watch-later", "--json")
        rows = [
            {**_video(item), "duration": item.get("duration_seconds", 0),
             "owner": _uploader(item), "pubdate": _timestamp(item.get("published_at"))}
            for item in _items(data)
        ]
        return {"total_count": data.get("count", len(rows)), "toview_videos": rows}

    @classmethod
    def favorite_videos(cls, folder_id: int, page: int) -> dict:
        folders = _items(cls._run("me", "fav", "--json"))
        if not any(_number(folder.get("id")) == folder_id for folder in folders):
            raise BilibiliQueryError("This favorite folder is not in the signed-in account")
        data = cls._run("me", "fav", str(folder_id), "--page", str(page), "--json")
        return {"page": page, "videos": [_video(item) for item in _items(data)]}

    @classmethod
    def recent_interactions(cls, interaction: str) -> dict:
        endpoint = {"likes": "/x/space/like/video", "coins": "/x/space/coin/video"}[interaction]
        try:
            auth = json.loads((cls._config_dir() / "auth.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise BilibiliQueryError("Bilibili login required. Sign in locally with bili me login.") from None
        uid = _number(auth.get("dedeuserid")) if isinstance(auth, dict) else 0
        if not uid or not auth.get("sessdata"):
            raise BilibiliQueryError("Bilibili login required. Sign in locally with bili me login.")

        cookies = {"SESSDATA": auth["sessdata"], "DedeUserID": str(uid)}
        if auth.get("buvid3"):
            cookies["buvid3"] = auth["buvid3"]
        proxy = os.getenv("BILIBILI_CLI_PROXY")
        try:
            response = httpx.get(
                f"https://api.bilibili.com{endpoint}", params={"vmid": uid}, cookies=cookies,
                headers={"User-Agent": "Mozilla/5.0", "Referer": "https://space.bilibili.com/"},
                timeout=10, proxy=proxy, trust_env=not proxy,
            )
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, httpx.InvalidURL, ValueError):
            raise BilibiliQueryError("Bilibili recent interaction query failed") from None
        if not isinstance(data, dict) or data.get("code") != 0 or data.get("data") is None:
            raise BilibiliQueryError("Bilibili recent interaction records are unavailable")
        rows = data["data"]
        if isinstance(rows, dict):
            rows = rows.get("list")
        if not isinstance(rows, list):
            raise BilibiliQueryError("Unexpected Bilibili recent interaction response")
        return {"videos": [_video(item) for item in _items(rows)]}
