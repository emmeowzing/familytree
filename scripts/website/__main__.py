"""
Expose a reproducible static archive export with bounded non-sensitive audit logs.
"""

from __future__ import annotations

import argparse
import logging
import re
import subprocess
from pathlib import Path

from scripts import env
from scripts.website.export import export_archive


def main() -> None:
    """
    Resolve source configuration once, validate inputs and export the website payload.

    Returns:
        None: Writes the requested build directory or exits with a diagnostic.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, default=Path("web/public/data"))
    parser.add_argument("--repo", default=env.get("GITHUB_REPOSITORY", ""))
    parser.add_argument("--debug", action="store_true")
    parser.add_argument("--check", action="store_true", help="Export and run the locked frontend contract, type, lint and model checks")
    args = parser.parse_args()
    logging.basicConfig(level=logging.DEBUG if args.debug else logging.INFO, format="%(levelname)s %(message)s")
    root = args.root.resolve()
    repository = args.repo
    if not repository:
        remote = subprocess.check_output(["git", "remote", "get-url", "origin"], cwd=root, text=True).strip()
        match = re.fullmatch(r"(?:git@github\.com:|https://github\.com/)([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+?)(?:\.git)?", remote)
        if match is None:
            parser.error("Use --repo OWNER/REPO for a GitHub source destination")
        repository = match[1]
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=root, text=True))
    export_archive(root, args.output.resolve(), repository, revision, dirty)
    if args.check:
        logging.info("Checking the website's generated contract, types, lint and navigation")
        subprocess.run(["npm", "run", "check"], cwd=root / "web", env=env, check=True, timeout=300)
        logging.info("Website source checks passed")


if __name__ == "__main__":
    main()
