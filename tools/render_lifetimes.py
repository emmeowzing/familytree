"""Build a companion chronological chart without inferring unknown endpoints."""

import json
import logging
import re
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.patches import Rectangle
from plot_labels import NODE_FONT_SIZE, check_labels, save_figure

matplotlib.use("Agg")
matplotlib.rcParams["svg.hashsalt"] = "family-lifetimes"
matplotlib.rcParams["svg.fonttype"] = "none"


ROOT = Path(__file__).resolve().parents[1]
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logging.info("Rendering paginated lifetime records")
OUT = ROOT / "studies" / "lifetimes"
G = nx.read_graphml(ROOT / "studies" / "kinship-network" / "kinship-network.graphml")
data = json.loads((OUT / "lifespans.json").read_text())
sources = set(re.findall(r"^\| (S\d+) \|", (ROOT / "sources" / "README.md").read_text(), re.M))
people = {k: v for k, v in G.nodes(data=True) if v["label"]}
assert set(people) == set(data), (set(people) - set(data), set(data) - set(people))

branches = {
    "maternal-misso-paolini": ("Maternal", "#227D6A", "#BAE8D9"),
    "paternal-doyle": ("Paternal", "#4668A2", "#CEDAF1"),
    "both": ("Subject", "#665987", "#E1D5EE"),
}


def bounds(row):
    b, d = row.get("birth_year"), row.get("death_year")
    obs = sorted(row.get("observed_years", []))
    values = obs + [i for i in (b, d) if i is not None]
    assert all(isinstance(i, int) and 1400 <= i <= 2100 for i in values), row
    if b is not None and d is not None:
        assert b < d, row
    assert all(b is None or b <= i for i in obs), row
    assert all(d is None or i <= d for i in obs), row
    assert set(row["sources"]).issubset(sources), row
    assert not values or row["sources"], row
    if not values:
        return None
    return min(values), max(values)


spans = {k: bounds(v) for k, v in data.items()}


def kind(k):
    a = data[k]
    if a.get("birth_year") is None or a.get("death_year") is None:
        return "partial"
    return "estimated" if (a.get("estimated_birth") or a.get("estimated_death")) else "complete"


def order(k):
    if not spans[k]:
        return (True, 0, people[k]["label"])
    return (False, spans[k][0], people[k]["label"])


# Keep one fixed calendar scale on every page; pagination never drops undated people.
first = min(span[0] for span in spans.values() if span)
last = max(span[1] for span in spans.values() if span)
lo, hi = (first // 10) * 10, ((last // 10) + 1) * 10
pages = []
covered = []
for branch, (title, edge, fill) in branches.items():
    ids = sorted((key for key, person in people.items() if person["branch"] == branch), key=order)
    for offset in range(0, len(ids), 16):
        selected = ids[offset : offset + 16]
        page = len(pages) + 1
        covered.extend(selected)
        height = max(4.5, len(selected) * 0.42 + 2.5)
        fig, ax = plt.subplots(figsize=(11.5, height), facecolor="#F7F9FC")
        ax.set_facecolor("#F7F9FC")
        ax.set(xlim=(lo, hi), ylim=(len(selected) - 0.5, -0.5), xlabel="Calendar year")
        ax.set_yticks(range(len(selected)), [people[key]["label"] for key in selected], fontsize=NODE_FONT_SIZE)
        ax.set_xticks(range(lo, hi + 1, 40))
        ax.tick_params(length=0, pad=8, labelcolor="#41546A")
        ax.spines[:].set_visible(False)
        ax.grid(axis="x", color="#DCE5EF", linewidth=0.8)
        ax.set_axisbelow(True)
        for y, key in enumerate(selected):
            span = spans[key]
            if span is None:
                ax.text(lo + 3, y, "No dates recorded", va="center", fontsize=NODE_FONT_SIZE, color="#657386")
                continue
            start, end = span
            state = kind(key)
            if start == end:
                ax.scatter([start], [y], s=28, facecolor="white", edgecolor=edge, zorder=3)
            else:
                ax.add_patch(
                    Rectangle(
                        (start, y - 0.22),
                        end - start,
                        0.44,
                        linewidth=1.2,
                        linestyle="--" if state == "partial" else "-",
                        facecolor=fill if state != "partial" else "#F7F9FC",
                        edgecolor=edge,
                        hatch="///" if state == "estimated" else None,
                        zorder=3,
                    )
                )
        fig.text(0.055, 1 - 0.4 / height, f"Family lifetimes: {title.lower()} records", fontsize=21, weight="bold", color="#183049")
        fig.text(0.055, 1 - 0.82 / height, "Which recorded lives and dated observations overlap in time?", fontsize=11, color="#41546A")
        fig.text(
            0.055,
            0.47 / height,
            f"Page {page}   |   Filled: both endpoints   |   Hatched: estimated endpoint   |   Dashed: known portion only",
            fontsize=9,
            color="#41546A",
        )
        fig.text(
            0.055,
            0.19 / height,
            "Open circle: one observation. Missing endpoints are never extended to the present. All pages share the same year scale.",
            fontsize=9,
            color="#41546A",
        )
        fig.subplots_adjust(left=0.29, right=0.96, top=1 - 1.18 / height, bottom=1.26 / height)
        check_labels(fig)
        stem = "family-lifetimes" + (f"-{page:02d}" if page > 1 else "")
        for ext in ("png", "svg"):
            save_figure(fig, OUT / f"{stem}.{ext}")
        plt.close(fig)
        pages.append({"stem": stem, "branch": title, "people": selected})
assert set(covered) == set(people) and len(covered) == len(people)
(OUT / "pages.json").write_text(json.dumps(pages, indent=2) + "\n")
logging.info("Rendered %d people on %d lifetime pages; %d dated lanes", len(people), len(pages), sum(v is not None for v in spans.values()))
