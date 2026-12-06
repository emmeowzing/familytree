"""
Validate repository Mermaid with the pinned local renderer and an isolated browser.
"""

from __future__ import annotations

import hashlib
import json
import logging
import shutil
import subprocess
import tempfile
from pathlib import Path

from kinship import env
from kinship.storage.paths import repository_root

LOGGER = logging.getLogger(__name__)


def main(root: Path | None = None, debug: bool = False) -> int:
    """
    Render the complete family Mermaid into ignored local verification output.

    Args:
        root (Path | None): Existing source checkout, or the current working directory.
        debug (bool): Whether to include bounded renderer diagnostics on stderr.

    Returns:
        int: Zero after successful rendering, otherwise the renderer's failing status.

    Raises:
        ValueError: The local tool is missing or a configured browser path is empty or absent.
    """
    logging.basicConfig(level=logging.DEBUG if debug else logging.INFO, format="%(levelname)s %(message)s")
    root = repository_root(root)
    executable = root / ".config/diagrams/node_modules/.bin/mmdc"
    if not executable.is_file():
        raise ValueError("Install the locked diagram tools with npm ci --prefix .config/diagrams")
    browser = env.get("PUPPETEER_EXECUTABLE_PATH")
    if browser is not None and (not browser or not Path(browser).is_file()):
        raise ValueError("PUPPETEER_EXECUTABLE_PATH must name an existing browser executable when set")
    if browser is None:
        chrome = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
        browser = str(chrome) if chrome.is_file() else shutil.which("google-chrome") or shutil.which("chromium")
    output = root / ".cache/diagrams"
    output.mkdir(parents=True, exist_ok=True)
    source = root / "studies/family-tree/family-tree.mmd"
    LOGGER.info("Validating complete family Mermaid with the pinned local renderer")
    with tempfile.TemporaryDirectory(prefix="validation-", dir=output) as temporary:
        configuration = Path(temporary)
        browser_config = configuration / "browser.json"
        browser_config.write_text(json.dumps({"executablePath": browser} if browser else {}))
        renderer_config = configuration / "mermaid.json"
        renderer_config.write_text(json.dumps({"securityLevel": "loose", "flowchart": {"htmlLabels": False}}))
        try:
            result = subprocess.run(
                [
                    str(executable),
                    "-i",
                    str(source),
                    "-o",
                    str(output / "family-tree.svg"),
                    "-p",
                    str(browser_config),
                    "-c",
                    str(renderer_config),
                    "-j",
                    "1",
                ],
                capture_output=True,
                text=True,
                check=False,
                timeout=120,
            )
        except subprocess.TimeoutExpired:
            LOGGER.error("Mermaid validation exceeded its two-minute execution bound")
            return 1
    if result.returncode:
        LOGGER.error("Mermaid validation failed: %s", result.stderr[-2000:].strip())
        return result.returncode
    LOGGER.debug("Renderer response: %s", result.stdout[-500:].strip())
    receipt = {
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "svg_sha256": hashlib.sha256((output / "family-tree.svg").read_bytes()).hexdigest(),
    }
    (output / "validation.json").write_text(json.dumps(receipt, indent=2) + "\n")
    LOGGER.info("Mermaid syntax and local rendering passed; verification SVG retained in the ignored cache")
    return 0
