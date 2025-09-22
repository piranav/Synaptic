#!/usr/bin/env python
"""Utility to export YouTube cookies from a local browser and update the env file.

This wraps `yt-dlp --cookies-from-browser` so you don't have to memorize the
flags. Usage example:

    poetry run python scripts/setup_youtube_cookies.py \
        --browser chrome \
        --cookies-file ~/.config/synaptic/youtube-cookies.txt \
        --env-file .env \
        --languages en,en-US
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Iterable

from app.utils.youtube_cookies import export_cookies


DEFAULT_COOKIES_PATH = Path(".data/youtube-cookies.txt")
DEFAULT_ENV_PATH = Path(".env")
DEFAULT_LANGUAGES = "en"


def parse_args(argv: Iterable[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--browser",
        default="chrome",
        help="Browser profile to read cookies from (yt-dlp supports chrome, brave, edge, firefox, safari, etc.)",
    )
    parser.add_argument(
        "--cookies-file",
        default=str(DEFAULT_COOKIES_PATH),
        help="Destination file for exported cookies (in Netscape format).",
    )
    parser.add_argument(
        "--env-file",
        default=str(DEFAULT_ENV_PATH),
        help="Path to the env file that should be updated (default: .env).",
    )
    parser.add_argument(
        "--languages",
        default=DEFAULT_LANGUAGES,
        help="Comma-separated list of preferred transcript languages to write into the env file.",
    )
    parser.add_argument(
        "--yt-dlp",
        default="yt-dlp",
        dest="yt_dlp_binary",
        help="yt-dlp executable to invoke (default: yt-dlp on PATH).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the commands that would run without executing them.",
    )
    return parser.parse_args(argv)


def run_export(binary: str, browser: str, destination: Path, dry_run: bool) -> None:
    if dry_run:
        print(
            "[dry-run]",
            f"{binary} --cookies-from-browser {browser} --cookies-file {destination} --skip-download ...",
        )
        return

    export_cookies(
        browser=browser,
        destination=destination,
        yt_dlp_binary=binary,
        quiet=True,
    )


def update_env_file(
    env_path: Path,
    cookies_path: Path,
    browser: str,
    yt_dlp_binary: str,
    languages: str,
    dry_run: bool,
) -> None:
    lines: list[str] = []
    if env_path.exists():
        content = env_path.read_text().splitlines()
        lines = content
    else:
        env_path.parent.mkdir(parents=True, exist_ok=True)

    def ensure_kv(key: str, value: str) -> None:
        nonlocal lines
        new_line = f"{key}={value}"
        for idx, line in enumerate(lines):
            if line.startswith(f"{key}="):
                lines[idx] = new_line
                return
        lines.append(new_line)

    ensure_kv("YOUTUBE_COOKIES_FILE", str(cookies_path))
    ensure_kv("YOUTUBE_TRANSCRIPT_LANGUAGES", languages)

    ensure_kv("YOUTUBE_COOKIES_FILE", str(cookies_path))
    ensure_kv("YOUTUBE_TRANSCRIPT_LANGUAGES", languages)
    ensure_kv("YOUTUBE_COOKIES_BROWSER", browser)
    ensure_kv("YOUTUBE_COOKIES_YT_DLP", yt_dlp_binary)
    ensure_kv("YOUTUBE_COOKIES_AUTO_EXPORT", "true")

    if dry_run:
        print("[dry-run] Updated env file contents:")
        for line in lines:
            print(line)
        return
    env_path.write_text("\n".join(lines) + "\n")


def main(argv: Iterable[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    dest = Path(args.cookies_file).expanduser()
    env_path = Path(args.env_file).expanduser()

    print(f"Exporting YouTube cookies from {args.browser!r} to {dest}")
    run_export(args.yt_dlp_binary, args.browser, dest, args.dry_run)

    print(f"Updating env file at {env_path}")
    update_env_file(
        env_path,
        dest,
        args.browser,
        args.yt_dlp_binary,
        args.languages,
        args.dry_run,
    )

    if not args.dry_run:
        print("Done! Restart the API / workers to pick up the new cookie settings.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
