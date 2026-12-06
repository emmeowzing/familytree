"""
Read committed tool versions before installing third-party Python dependencies.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from scripts import env


def main() -> int:
    """
    Expose non-sensitive setup versions to the current GitHub Actions step.

    Returns:
        int: Zero after appending validated version outputs.

    Raises:
        ValueError: Required versions are absent or contain line separators.
    """
    logging.basicConfig(level=logging.DEBUG if env.get("RUNNER_DEBUG") == "1" else logging.INFO, format="%(levelname)s %(message)s")
    logging.info("Reading pinned automation tool versions")
    root = Path(__file__).resolve().parents[2]
    config = json.loads((root / ".config/automation.json").read_text())
    node = next(line.split()[1] for line in (root / ".tool-versions").read_text().splitlines() if line.startswith("nodejs "))
    values = {"python": config["python"], "poetry": config["poetry"], "cosign": config["cosign"], "node": node}
    if any(not isinstance(value, str) or not value or "\n" in value or "\r" in value for value in values.values()):
        raise ValueError("Tool versions must be nonempty scalar strings")
    output = "".join(f"{name}={value}\n" for name, value in values.items())
    if env.get("GITHUB_OUTPUT"):
        with Path(env["GITHUB_OUTPUT"]).open("a") as stream:
            stream.write(output)
    else:
        print(output, end="")
    logging.info("Tool version inputs are ready")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
