"""Create and check /config/go2rtc.yaml, which the WebRTC Camera integration reads."""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path

import yaml

SCRIPT = Path(__file__).with_name("talk.py")

TEMPLATE = """# Created by the Home Assistant integration PorchCall (porchcall).
# You can edit this file. PorchCall then leaves it alone, and shows under Repairs what to change.
api:
  listen: "127.0.0.1:1984"
rtsp:
  listen: ""
webrtc:
  listen: ":8555"
  ice_servers:
    - urls: ["stun:stun.home-assistant.io:3478"]
# go2rtc may only start this one program
exec:
  allow_paths:
    - python3
streams:
{lines}
"""


def source(host: str, gain: float) -> str:
    """Return the go2rtc source that starts the talk script."""
    return (
        f"exec:python3 {SCRIPT} {host} {gain:g}"
        "#backchannel=1#audio=alaw/8000#killsignal=15#killtimeout=5"
    )


def _hash(content: bytes) -> str:
    return sha256(content).hexdigest()


def ensure(
    path: Path, streams: dict[str, str], external: bool, written: str | None
) -> tuple[list[str], str | None]:
    """Make sure go2rtc knows the streams.

    `written` is the hash of what this integration last wrote. The file is only updated while its
    content still matches that, so that a change by the user or another integration is never lost.
    Returns the lines the user has to add, and the hash if the file was written now.
    """
    lines = [f"{name}: {src}" for name, src in sorted(streams.items())]
    if external:
        return lines, None
    content = path.read_bytes() if path.exists() else None
    if content is None or _hash(content) == written:
        wanted = TEMPLATE.format(lines="\n".join(f"  {line}" for line in lines)).encode()
        if content == wanted:
            return [], None
        path.write_bytes(wanted)
        return [], _hash(wanted)
    try:
        known = (yaml.safe_load(content) or {}).get("streams")
    except (yaml.YAMLError, AttributeError, UnicodeDecodeError):
        known = None
    known = known if isinstance(known, dict) else {}
    return [
        f"{name}: {src}"
        for name, src in sorted(streams.items())
        if src not in (known[name] if isinstance(known.get(name), list) else [known.get(name)])
    ], None


def remove(path: Path, written: str | None) -> None:
    """Remove the file, but only if it is still exactly what this integration wrote."""
    if path.exists() and _hash(path.read_bytes()) == written:
        path.unlink()
