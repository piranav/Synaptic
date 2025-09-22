from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Iterable


TEST_VIDEO_URL = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"


class YouTubeCookieError(RuntimeError):
    """Raised when exporting YouTube cookies fails."""


def export_cookies(
    *,
    browser: str,
    destination: Path,
    yt_dlp_binary: str = "yt-dlp",
    quiet: bool = True,
    extra_args: Iterable[str] | None = None,
) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        yt_dlp_binary,
        "--cookies-from-browser",
        browser,
        "--cookies-file",
        str(destination),
    ]
    if quiet:
        cmd.extend(["--quiet", "--no-warnings"])
    if extra_args:
        cmd.extend(extra_args)
    cmd.extend(["--skip-download", TEST_VIDEO_URL])

    try:
        subprocess.run(cmd, check=True)
        return
    except (FileNotFoundError, subprocess.CalledProcessError):
        pass

    # Fallback to Python interface if CLI flags aren't supported
    try:
        from yt_dlp.cookies import extract_cookies_from_browser  # type: ignore
    except ImportError as exc:  # pragma: no cover - package missing
        raise YouTubeCookieError(
            "yt-dlp is required to export cookies; install it or provide the cookie file manually."
        ) from exc

    jar = extract_cookies_from_browser(browser)
    if jar is None or len(jar) == 0:  # pragma: no cover - runtime scenario
        raise YouTubeCookieError(
            "Unable to load cookies from the specified browser. Close the browser or disable sandboxing and try again."
        )
    jar.save(str(destination), ignore_discard=True, ignore_expires=True)


def ensure_cookies(
    *,
    browser: str,
    destination: Path,
    yt_dlp_binary: str = "yt-dlp",
    quiet: bool = True,
) -> bool:
    """Ensure the cookie file exists, exporting it if necessary.

    Returns True if the file already existed or was created successfully.
    """

    destination = destination.expanduser()
    if destination.exists():
        return True

    export_cookies(
        browser=browser,
        destination=destination,
        yt_dlp_binary=yt_dlp_binary,
        quiet=quiet,
    )
    return destination.exists()
