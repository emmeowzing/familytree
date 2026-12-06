"""
Replay declared GitHub event routes in isolated child-process environments.
"""

from __future__ import annotations

import json
import logging
import re
import sys
import tempfile
from pathlib import Path

import yaml

from scripts import env
from scripts.ci.common import ROOT, run
from scripts.ci.exceptions import AutomationError

LOGGER = logging.getLogger(__name__)


def route(event: str, ref: str, action: str = "") -> dict[str, bool]:
    """
    Classify source checks, signed releases and the protected primary-branch website.

    Args:
        event (str): GitHub's event name.
        ref (str): Full branch, PR merge, or tag reference.
        action (str): Pull-request activity, when applicable.

    Returns:
        dict[str, bool]: Whether source checks, tag publication and Pages are eligible before their required gates.

    Raises:
        AutomationError: An event or ref has no declared route.
    """
    if event == "pull_request":
        if action not in {"opened", "reopened", "synchronize", "ready_for_review"} or not re.fullmatch(r"refs/pull/[0-9]+/merge", ref):
            raise AutomationError("Unsupported pull-request event route")
        return {"checks": True, "release": False, "pages": False}
    if event == "workflow_dispatch" and (
        ref.startswith("refs/heads/") or re.fullmatch(r"refs/tags/v[0-9]+\.[0-9]+\.[0-9]+(?:(?:a|b|rc)[0-9]+)?", ref)
    ):
        return {"checks": True, "release": False, "pages": ref == "refs/heads/master"}
    if event == "push" and ref.startswith("refs/heads/"):
        return {"checks": True, "release": False, "pages": ref == "refs/heads/master"}
    if event == "push" and re.fullmatch(r"refs/tags/v[0-9]+\.[0-9]+\.[0-9]+(?:(?:a|b|rc)[0-9]+)?", ref):
        return {"checks": True, "release": True, "pages": False}
    raise AutomationError("Unsupported event/ref route")


def current_route() -> dict[str, bool]:
    """
    Read the central environment snapshot and the explicit synthetic or hosted event.

    Returns:
        dict[str, bool]: Validated route for the current event.
    """
    event_path = env.get("GITHUB_EVENT_PATH")
    payload = json.loads(Path(event_path).read_text()) if event_path else {}
    return route(env.get("GITHUB_EVENT_NAME", ""), env.get("GITHUB_REF", ""), str(payload.get("action", "")))


def event_environment(event: str, ref: str, action: str, destination: Path) -> dict[str, str]:
    """
    Create one synthetic GitHub context without inheriting authenticated state.

    Args:
        event (str): Supported GitHub event name.
        ref (str): Synthetic branch, pull request or version reference.
        action (str): Pull-request activity or empty for another event.
        destination (Path): Temporary event file owned by the caller.

    Returns:
        dict[str, str]: Minimal runtime environment plus explicit synthetic GitHub values.
    """
    route(event, ref, action)
    destination.write_text(json.dumps({"action": action, "repository": {"full_name": "example/kinship"}}))
    child = {name: value for name, value in env.items() if name in {"PATH", "SYSTEMROOT", "HOME", "LANG", "VIRTUAL_ENV"}}
    child.update(
        GITHUB_EVENT_NAME=event,
        GITHUB_REF=ref,
        GITHUB_EVENT_PATH=str(destination),
        GITHUB_SHA="0" * 40,
        GITHUB_REPOSITORY="example/kinship",
    )
    return child


def replay(root: Path = ROOT) -> None:
    """
    Check fixture coverage against workflow triggers, then execute each isolated route.

    Args:
        root (Path): Existing repository with workflow and reviewed synthetic fixtures.

    Returns:
        None: Fails if a trigger lacks a scenario or a route differs from its expectation.

    Raises:
        AutomationError: Trigger coverage or a child-process result is inconsistent.
    """
    LOGGER.info("Replaying synthetic GitHub events")
    workflow = yaml.load((root / ".github/workflows/ci.yml").read_text(), Loader=yaml.BaseLoader)
    scenarios = json.loads((root / ".config/ci-events.json").read_text())
    declared = set(workflow["on"])
    covered = {item["event"] for item in scenarios}
    activities = {item["action"] for item in scenarios if item["event"] == "pull_request"}
    if declared != covered or set(workflow["on"]["pull_request"]["types"]) != activities:
        raise AutomationError("Synthetic scenarios do not cover the actual workflow triggers")
    pushes = workflow["on"]["push"]
    if pushes != {"branches": ["**"], "tags": ["v*"]}:
        raise AutomationError("Push filters changed; update replay coverage deliberately")
    with tempfile.TemporaryDirectory(prefix="kinship-event-") as temporary:
        for item in scenarios:
            event_file = Path(temporary) / f"{item['id']}.json"
            child = event_environment(item["event"], item["ref"], item.get("action", ""), event_file)
            observed = json.loads(run([sys.executable, "-m", "scripts.ci", "route"], cwd=root, environment=child))
            if observed != item["expected"]:
                raise AutomationError(f"Synthetic route failed: {item['id']}")
    LOGGER.info("Passed %d synthetic event routes", len(scenarios))
