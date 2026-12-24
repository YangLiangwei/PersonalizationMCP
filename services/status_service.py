"""Configuration status shared by CLI and MCP."""

from platforms.common.platforms_config import get_platform_status


def build_personalization_status() -> str:
    lines = ["PersonalizationMCP Server Status", ""]
    for platform in get_platform_status().values():
        if not platform["enabled"]:
            state = "Planned"
        elif platform["configured"]:
            state = "Configured"
        else:
            missing = ", ".join(platform["missing_vars"])
            state = f"Needs setup ({missing})" if missing else "Needs setup"
        lines.append(f'- {platform["name"]}: {state}')
    return "\n".join(lines)
