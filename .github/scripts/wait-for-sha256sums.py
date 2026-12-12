#!/usr/bin/env python3
"""Poll a GitHub Release until it is published and contains SHA256SUMS."""

import json
import os
import subprocess
import sys
import time
import tomllib

INTERVAL_SECONDS = 120
MAX_ATTEMPTS = 31  # Initial check + 30 retries * 2 minutes = 60 minutes


def read_release_tag(cargo_toml: str = "Cargo.toml") -> str:
    with open(cargo_toml, "rb") as f:
        data = tomllib.load(f)
    return f"v{data['package']['version']}"


def sha256sums_ready(repo: str, tag: str) -> bool:
    result = subprocess.run(
        [
            "gh",
            "release",
            "view",
            tag,
            "--repo",
            repo,
            "--json",
            "isDraft,assets",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return False

    try:
        release = json.loads(result.stdout)
    except json.JSONDecodeError:
        return False

    if release.get("isDraft", True):
        return False

    return any(asset.get("name") == "SHA256SUMS" for asset in release.get("assets", []))


def main() -> int:
    repo = os.environ["GITHUB_REPOSITORY"]
    tag = read_release_tag()

    for attempt in range(1, MAX_ATTEMPTS + 1):
        if sha256sums_ready(repo, tag):
            print(
                f"Found SHA256SUMS in published release {tag} (attempt {attempt}/{MAX_ATTEMPTS}).",
                flush=True,
            )
            return 0

        if attempt == MAX_ATTEMPTS:
            print(
                f"::error::Timed out after 1 hour waiting for SHA256SUMS in published release {tag}.",
                flush=True,
            )
            return 1

        print(
            f"Attempt {attempt}/{MAX_ATTEMPTS}: SHA256SUMS not yet available in published release {tag}; "
            f"retrying in {INTERVAL_SECONDS}s...",
            flush=True,
        )
        time.sleep(INTERVAL_SECONDS)

    return 1


if __name__ == "__main__":
    sys.exit(main())
