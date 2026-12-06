"""
Exercise the complete study dispatcher without launching expensive renderers.
"""

from __future__ import annotations

import importlib
from pathlib import Path
from types import SimpleNamespace

import pytest
from kinship.cli import studies
from kinship.cli.commands import documents


@pytest.mark.parametrize("failure", [None, "kinship.presentation.plots.households"])
def test_all_resolves_every_command_and_stops_on_failure(archive: Path, monkeypatch: pytest.MonkeyPatch, failure: str | None) -> None:
    calls = []
    monkeypatch.setattr(documents, "command_render", lambda args: 0)

    def load(name: str) -> SimpleNamespace:
        def render(**kwargs: object) -> int:
            expected: dict[str, object] = {"root": archive, "debug": False}
            if name in {studies.COMMANDS["network"][0], studies.COMMANDS["households"][0]}:
                expected["generation_lenience"] = 3
                expected["time_band_years"] = 25
            if name == studies.COMMANDS["network"][0]:
                expected["layout_mode"] = "chronological"
            assert kwargs == expected
            calls.append(name)
            return int(name == failure)

        return SimpleNamespace(main=render)

    monkeypatch.setattr(importlib, "import_module", load)
    assert studies.render_all(archive, False, 3) == int(failure is not None)
    assert calls[0] == studies.COMMANDS["timelines"][0]
    if failure:
        assert calls[-1] == failure
        assert studies.COMMANDS["network"][0] not in calls
    else:
        assert set(calls) == {module for name, (module, _) in studies.COMMANDS.items() if name != "diagrams"}
        assert len(calls) == len(set(calls))
        assert calls[-1] == studies.COMMANDS["validate"][0]
        assert calls.index(studies.COMMANDS["history"][0]) < calls.index(studies.COMMANDS["index"][0])
