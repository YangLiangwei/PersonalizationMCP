"""Write credentials through a private temporary file in the same directory."""

import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any


def write_private_text(path: str | Path, text: str) -> None:
    destination = Path(path)
    temporary = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=destination.parent, prefix=".personalhub-",
            suffix=".tmp", delete=False,
        ) as stream:
            temporary = Path(stream.name)
            stream.write(text)
        temporary.replace(destination)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def write_private_json(path: str | Path, data: dict[str, Any]) -> None:
    write_private_text(path, json.dumps(data, indent=2) + "\n")
