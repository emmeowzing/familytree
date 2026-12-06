"""
Run shared CI and release operations with explicit destinations and bounded logs.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
import tempfile
from pathlib import Path

from scripts import env
from scripts.ci.common import ROOT, run
from scripts.ci.exceptions import AutomationError

LOGGER = logging.getLogger(__name__)


def main(argv: list[str] | None = None) -> int:
    """
    Parse a development command once and lazily dispatch its owner.

    Args:
        argv (list[str] | None): Explicit command arguments or process arguments.

    Returns:
        int: Zero after successful validation or an authorized operation; two on failure.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--debug", action="store_true", help="emit bounded diagnostics without values or credentials")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("events", help="replay every declared GitHub event in an isolated environment")
    commands.add_parser("route", help="classify the current explicit GitHub event without side effects")
    tests = commands.add_parser("test", help="run tests in parallel and retain raw coverage")
    tests.add_argument("--workers", type=int, default=2)
    build = commands.add_parser("build", help="build and validate three wheel/sdist pairs")
    build.add_argument("--repo", required=True)
    build.add_argument("--tag", default="")
    build.add_argument("--output", type=Path, required=True)
    for name in ("smoke", "sign", "verify", "publish", "inventory"):
        child = commands.add_parser(name)
        child.add_argument("--directory", type=Path, required=True)
    setup = commands.add_parser("setup-signing", help="create or reuse encrypted recovery keys and configure repository secrets")
    setup.add_argument("--repo", required=True)
    setup.add_argument("--key-dir", type=Path, required=True)
    settings = commands.add_parser("settings", help="show or apply .github/settings.yml and release protections")
    settings.add_argument("--repo", required=True)
    settings.add_argument("--apply", action="store_true")
    acceptance = commands.add_parser("accept", help="download and verify the public immutable release")
    acceptance.add_argument("--repo", required=True)
    acceptance.add_argument("--tag", required=True)
    acceptance.add_argument("--revision", required=True)
    acceptance.add_argument("--publication-result", choices=("success", "failure", "skipped", "cancelled"), default="success")
    notices = commands.add_parser("notify", help="notify included PR openers after published-release verification")
    notices.add_argument("--repo", required=True)
    notices.add_argument("--tag", required=True)
    notices.add_argument("--revision", required=True)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.debug else logging.INFO, format="%(levelname)s %(message)s")
    LOGGER.info("Automation started: %s", args.command)
    try:
        execute(args)
    except (AutomationError, OSError, ValueError) as error:
        LOGGER.error("%s", error)
        return 2
    LOGGER.info("Automation completed: %s", args.command)
    return 0


def execute(args: argparse.Namespace) -> None:
    """
    Invoke the selected owner without initializing unrelated services.

    Args:
        args (argparse.Namespace): Parsed command-specific arguments.

    Returns:
        None: Completes the requested operation or propagates an actionable failure.

    Raises:
        AutomationError: A command or required verification gate fails.
    """
    match args.command:
        case "inventory" | "notify":
            from scripts.ci.contributors import inventory, notify

            if args.command == "inventory":
                inventory(args.directory)
            else:
                notify(args.repo, args.tag, args.revision, env.get("COSIGN_PUBLIC_KEY_SHA256", ""))
        case "events" | "route":
            from scripts.ci.events import current_route, replay

            if args.command == "events":
                replay()
            else:
                print(json.dumps(current_route()))
        case "test":
            from scripts.ci.events import event_environment

            if not 1 <= args.workers <= 16:
                raise AutomationError("Use between one and sixteen test workers")
            output = ROOT / ".cache/coverage"
            output.mkdir(parents=True, exist_ok=True)
            # Local hooks and hosted tests exercise the same unprivileged PR context.
            with tempfile.TemporaryDirectory(prefix="kinship-test-event-") as temporary:
                child = event_environment("pull_request", "refs/pull/7/merge", "synchronize", Path(temporary) / "event.json")
                result = run(
                    [
                        sys.executable,
                        "-m",
                        "pytest",
                        "-n",
                        str(args.workers),
                        "--dist=loadscope",
                        "--cov",
                        "--cov-report=term",
                        f"--cov-report=xml:{output / 'coverage.xml'}",
                        f"--cov-report=json:{output / 'coverage.json'}",
                        "-q",
                    ],
                    stream_output=True,
                    timeout=1200,
                    environment=dict(child, COVERAGE_FILE=str(output / ".coverage"), MPLCONFIGDIR=str(ROOT / ".cache/matplotlib")),
                )
            print(result, end="")
        case "build" | "smoke":
            from scripts.ci.build import build, smoke

            if args.command == "build":
                build(args.output, args.repo, args.tag)
            else:
                smoke(args.directory)
        case "sign" | "verify" | "setup-signing":
            from scripts.ci.signing import setup, sign, verify

            if args.command == "setup-signing":
                setup(args.repo, args.key_dir)
            elif args.command == "sign":
                sign(args.directory, env.get("COSIGN_PUBLIC_KEY_SHA256", ""))
            else:
                verify(args.directory, env.get("COSIGN_PUBLIC_KEY_SHA256", ""))
        case "publish" | "accept" | "settings":
            from scripts.ci.hosting import acceptance, publish, settings

            fingerprint = env.get("COSIGN_PUBLIC_KEY_SHA256", "")
            if args.command == "publish":
                print(publish(args.directory, fingerprint))
            elif args.command == "settings":
                settings(args.repo, apply=args.apply)
            else:
                if args.publication_result != "success":
                    raise AutomationError("Required release publication did not succeed")
                print(acceptance(args.repo, args.tag, args.revision, fingerprint))
        case _:
            raise AutomationError("Unknown automation command")


if __name__ == "__main__":
    raise SystemExit(main())
