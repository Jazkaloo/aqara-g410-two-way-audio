"""Create and check /config/go2rtc.yaml, which the WebRTC Camera integration reads."""

from __future__ import annotations

from pathlib import Path

import yaml

SCRIPT = Path(__file__).with_name("talk.py")

MARKER = "# Created by the Home Assistant integration PorchCall (porchcall)"

TEMPLATE = """{marker}
# As long as the first line is here, the integration keeps this file up to date.
# Remove the first line if you want to edit the file yourself.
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


def _is_ours(path: Path) -> bool | None:
    """Return None if there is no file, else whether this integration made it."""
    try:
        return path.read_text(encoding="utf-8").startswith(MARKER)
    except FileNotFoundError:
        return None


def ensure(path: Path, streams: dict[str, str], external: bool) -> list[str] | None:
    """Make sure go2rtc knows the streams.

    Returns None if the file was written, else the lines the user has to add.
    A file that somebody else made is never changed.
    """
    lines = [f"{name}: {src}" for name, src in sorted(streams.items())]
    if external:
        return lines
    if _is_ours(path) is not False:
        wanted = TEMPLATE.format(
            marker=MARKER, lines="\n".join(f"  {line}" for line in lines)
        )
        if path.exists() and path.read_text(encoding="utf-8") == wanted:
            return []
        path.write_text(wanted, encoding="utf-8")
        return None
    try:
        known = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("streams")
    except (yaml.YAMLError, AttributeError):
        known = None
    known = known if isinstance(known, dict) else {}
    return [
        f"{name}: {src}"
        for name, src in sorted(streams.items())
        if src not in (known[name] if isinstance(known.get(name), list) else [known.get(name)])
    ]


def remove(path: Path) -> None:
    """Remove the file, but only if this integration made it."""
    if _is_ours(path):
        path.unlink()
