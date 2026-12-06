"""
Render reviewed place observations on an offline world map with regional detail.
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
from pathlib import Path

import cartopy.crs as ccrs
import cartopy.io.shapereader as shapereader
import matplotlib
import matplotlib.lines as mlines
import matplotlib.pyplot as plt

from kinship.analysis.geography import load_geography
from kinship.graph.topology import load_topology
from kinship.presentation.documents.contents import with_contents
from kinship.research.inventory import profiles
from kinship.storage.paths import data_root, repository_root

COLORS = {"presence": "#227D6A", "property": "#665987", "document-origin": "#4668A2", "candidate": "#A87634"}
MARKERS = {"presence": "o", "property": "s", "document-origin": "^"}


def _basemap(archive: Path) -> dict:
    """Verify pinned Natural Earth bytes and load geometries without downloads."""
    owner = archive / "research/geography"
    result = {}
    for entry in json.loads((owner / "assets.json").read_text()):
        path = owner / entry["file"]
        assert path.resolve().is_relative_to(owner.resolve())
        assert hashlib.sha256(path.read_bytes()).hexdigest() == entry["sha256"], path.name
        reader = shapereader.BasicReader(str(path))
        result[entry["source"]] = list(reader.geometries())
        reader.close()
    return result


def _labels(ax, places: list, numbers: dict[str, int]) -> None:
    """Place numbered labels against actual text bounds with deterministic offsets."""
    fig = ax.figure
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    occupied = []
    frame = ax.get_window_extent(renderer).shrunk(0.99, 0.98)
    for place in places:
        x, y = ax.projection.transform_point(place.longitude, place.latitude, ccrs.PlateCarree())
        label = ax.annotate(
            str(numbers[place.id]),
            (x, y),
            xytext=(6, 6),
            textcoords="offset points",
            fontsize=9,
            color="#183049",
            weight="bold",
            zorder=10,
            bbox={"boxstyle": "round,pad=0.16", "fc": "white", "ec": "none", "alpha": 0.9},
            arrowprops={"arrowstyle": "-", "color": "#778697", "lw": 0.5},
        )
        accepted = False
        for radius in (7, 14, 23, 34, 48, 65, 82):
            for angle in (45, 135, 315, 225, 0, 90, 180, 270):
                label.set_position((radius * math.cos(math.radians(angle)), radius * math.sin(math.radians(angle))))
                label.update_positions(renderer)
                label.update_bbox_position_size(renderer)
                bounds = label.get_bbox_patch().get_window_extent(renderer).expanded(1.1, 1.1)
                if (
                    frame.contains(bounds.x0, bounds.y0)
                    and frame.contains(bounds.x1, bounds.y1)
                    and not any(bounds.overlaps(other) for other in occupied)
                ):
                    occupied.append(bounds)
                    accepted = True
                    break
            if accepted:
                break
        assert accepted, f"No clear label placement for {place.id}"


def main(root: Path | None = None, debug: bool = False) -> int:
    """
    Write one map, a complete place register and a full-inventory coverage receipt.

    Args:
        root (Path | None): Source workspace, defaulting to the current directory.
        debug (bool): Whether to emit diagnostic logs on stderr.

    Returns:
        int: Zero after source, label-placement and coverage checks pass.
    """
    logging.basicConfig(level=logging.DEBUG if debug else logging.INFO, format="%(levelname)s %(message)s")
    matplotlib.use("Agg")
    matplotlib.rcParams["svg.hashsalt"] = "family-geography"
    base = repository_root(root)
    archive = data_root(base)
    data = load_geography(archive)
    people = profiles(archive)
    names = {person.id: person.name for person in load_topology(archive).people}
    places = {place.id: place for place in data.places}
    numbers = {place.id: index for index, place in enumerate(data.places, 1)}
    basemap = _basemap(archive)
    output = base / "studies/world-map"
    output.mkdir(parents=True, exist_ok=True)
    logging.info("Mapping %d places, %d observations and %d explicit movements", len(places), len(data.observations), len(data.journeys))
    fig = plt.figure(figsize=(18, 23), facecolor="#F7F9FC")
    fig.text(0.05, 0.985, "Documented places and movements", fontsize=24, weight="bold", color="#183049", va="top")
    fig.text(
        0.05,
        0.961,
        "Where do the retained records place historical relatives, and which movements are explicitly reported?",
        fontsize=12,
        color="#41546A",
        va="top",
    )
    panels = [
        (fig.add_axes((0.05, 0.684, 0.90, 0.25), projection=ccrs.Robinson()), None, "World overview"),
        (fig.add_axes((0.05, 0.426, 0.90, 0.225), projection=ccrs.PlateCarree()), (-89, -65, 27, 48), "Eastern North America"),
        (fig.add_axes((0.05, 0.218, 0.90, 0.175), projection=ccrs.PlateCarree()), (-79.1, -76.9, 42.6, 43.65), "Western New York detail"),
    ]

    def panel_for(place):
        if place.precision in {"country", "region"}:
            return 0
        if -79.1 <= place.longitude <= -76.9 and 42.6 <= place.latitude <= 43.65:
            return 2
        if -89 <= place.longitude <= -65 and 27 <= place.latitude <= 48:
            return 1
        return 0

    for panel_index, (ax, extent, title) in enumerate(panels):
        ax.set_facecolor("#E6EEF4")
        if extent is None:
            ax.set_global()
        else:
            ax.set_extent(extent, crs=ccrs.PlateCarree())
        ax.add_geometries(
            basemap["natural-earth-land-50m"], crs=ccrs.PlateCarree(), facecolor="#ECEDE5", edgecolor="#A6B3B9", linewidth=0.45
        )
        ax.add_geometries(
            basemap["natural-earth-countries-110m"], crs=ccrs.PlateCarree(), facecolor="none", edgecolor="#A6B3B9", linewidth=0.3
        )
        ax.add_geometries(
            basemap["natural-earth-lakes-50m"], crs=ccrs.PlateCarree(), facecolor="#E6EEF4", edgecolor="#A6B3B9", linewidth=0.3
        )
        ax.set_title(title, loc="left", fontsize=14, color="#183049", pad=10)
        for journey in data.journeys:
            origin, destination = places[journey.origin], places[journey.destination]
            color = COLORS["candidate"] if journey.identity == "candidate" else COLORS["presence"]
            ax.plot(
                [origin.longitude, destination.longitude],
                [origin.latitude, destination.latitude],
                transform=ccrs.Geodetic(),
                color=color,
                linewidth=1.2,
                alpha=0.8,
                linestyle="--" if journey.identity == "candidate" else "-",
                zorder=3,
            )
        for place in data.places:
            observations = [record for record in data.observations if record.place_id == place.id]
            for role in ("presence", "property", "document-origin"):
                relevant = [record for record in observations if record.role == role]
                if not relevant:
                    continue
                candidate = all(record.identity == "candidate" for record in relevant)
                color = COLORS["candidate"] if candidate else COLORS[role]
                ax.scatter(
                    place.longitude,
                    place.latitude,
                    transform=ccrs.PlateCarree(),
                    marker=MARKERS[role],
                    s=40,
                    facecolors="none" if candidate or place.precision in {"country", "region"} else color,
                    edgecolors=color,
                    linewidths=1.1,
                    zorder=6,
                )
        _labels(ax, [place for place in data.places if panel_for(place) == panel_index], numbers)
    handles = [
        mlines.Line2D([], [], color=color, marker=MARKERS[role], linestyle="none", label=role.replace("-", " ").title())
        for role, color in COLORS.items()
        if role in MARKERS
    ]
    handles.extend(
        [
            mlines.Line2D([], [], color=COLORS["candidate"], linestyle="--", label="Candidate identity / route"),
            mlines.Line2D(
                [], [], color=COLORS["presence"], marker="o", markerfacecolor="none", linestyle="none", label="Broad region / country"
            ),
        ]
    )
    fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.206), frameon=False, ncol=3, fontsize=10)
    for index, place in enumerate(data.places):
        column, row = divmod(index, 13)
        fig.text(
            0.05 + column * 0.31, 0.166 - row * 0.0103, f"{numbers[place.id]:02d}  {place.name}", fontsize=9.2, color="#183049", va="top"
        )
    fig.text(
        0.05,
        0.020,
        "Lines link only explicit movement statements; they do not reconstruct exact routes. Open markers locate broad areas, not event sites.\nDocument publication and filing places do not prove presence. Labels use modern geographic units. Basemap: Natural Earth, public domain.",
        fontsize=9,
        color="#41546A",
        va="bottom",
    )
    # Label placement is checked panel by panel. Figure captions use fixed separate regions.
    for extension in ("svg", "png"):
        path = output / f"world-map.{extension}"
        fig.savefig(path, dpi=240, metadata={"Date": None} if extension == "svg" else {})
        if extension == "svg":
            path.write_text("\n".join(line.rstrip() for line in path.read_text().splitlines()) + "\n")
    plt.close(fig)
    represented = {record.person_id for record in data.observations} | {journey.person_id for journey in data.journeys}
    coverage = {
        person: "mapped"
        if person in represented
        else "historical-no-reviewed-location"
        if profile.search_allowed
        else "name-only-restricted"
        for person, profile in people.items()
    }
    assert set(coverage) == set(names)
    receipt = {
        "places": numbers,
        "observations": [record.id for record in data.observations],
        "journeys": [journey.id for journey in data.journeys],
        "people": coverage,
        "source_sha256": hashlib.sha256((archive / "research/geography/locations.json").read_bytes()).hexdigest(),
        "png_dpi": 240,
    }
    (output / "coverage.json").write_text(json.dumps(receipt, indent=2) + "\n")
    prefix = "../../pkg/kinship-data/src/kinship_data/"
    lines = [
        "# Documented places and movements",
        "",
        "Where do the retained records place historical relatives, and which movements are explicitly reported?",
        "",
        "[![World map](https://raw.githubusercontent.com/emmeowzing/kinship/research/kinship-records-and-readability/studies/world-map/world-map.png)](world-map.svg)",
        "",
        f"Follow {len(represented)} historical identities through {len(data.places)} places, {len(data.observations)} observations and {len(data.journeys)} explicitly recorded movements. People without a reviewed location remain visible in the coverage record.[^coverage]",
        "",
        "Markers distinguish physical presence, property associations and document origins. A book publication office, a filing office or an employer headquarters never establishes that a person visited that place. Journeys use source-supported endpoints; connecting arcs are schematic, not reconstructed itineraries. Candidate passengers remain dashed and cannot establish family origins.",
        "",
        "A coordinate represents the place at the precision stated below, from a locality to a whole country.[^coordinates]",
        "",
        "## Places",
        "",
        "| Number | Place | Precision | Coordinate source |",
        "| --- | --- | --- | --- |",
    ]
    for place in data.places:
        lines.append(f"| {numbers[place.id]} | {place.name} | {place.precision} | [Source]({place.coordinate_source}) |")
    lines += [
        "",
        "## Explicit movements",
        "",
        "| Person | Date | From | To | Kind / match | Evidence |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for record in data.journeys:
        lines.append(
            f"| {names[record.person_id]} | {record.date} | {places[record.origin].name} | {places[record.destination].name} | {record.kind}; {record.identity} | {', '.join(record.sources)}: {record.note} |"
        )
    lines += ["", "## Location observations", "", "| Person | Date | Place | Role / event | Evidence |", "| --- | --- | --- | --- | --- |"]
    for record in data.observations:
        lines.append(
            f"| {names[record.person_id]} | {record.date} | {places[record.place_id].name} | {record.role}; {record.kind} | {record.identity}; {record.evidence}; {', '.join(record.sources)}: {record.note} |"
        )
    lines += [
        "",
        "Regenerate with "
        + chr(96)
        + "poetry run kinship-study geography"
        + chr(96)
        + ". The command reads pinned local assets and performs no geocoding or network requests.",
        "",
        f"[^coverage]: [Per-person coverage](coverage.json) accounts for all {len(names)} identities, including unknown and restricted records.",
        f"[^coordinates]: [Coordinate provenance]({prefix}research/geography/coordinate-rows.json), [full evidence]({prefix}research/geography/locations.json) and [pinned basemap assets]({prefix}research/geography/assets.json). Natural Earth is public domain; the Bavaria regional coordinate is from GeoNames under CC BY 4.0.",
        "",
    ]
    (output / "README.md").write_text(with_contents("\n".join(lines)))
    logging.info("Wrote world map and coverage for %d active people", len(coverage))
    return 0
