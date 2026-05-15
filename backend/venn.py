from __future__ import annotations

import itertools
import re
from dataclasses import dataclass
from io import BytesIO
from typing import Any

import matplotlib

matplotlib.use("Agg")

from matplotlib.backends.backend_agg import FigureCanvasAgg as FigureCanvas
from matplotlib.figure import Figure
from matplotlib.patches import Ellipse

from .models import PlotRequest


SPLIT_PATTERN = re.compile(r"[\n,;\t]+")
COLORS = ["#de5a6f", "#38a7b8", "#f2b84b", "#5fc97a", "#8b6ff7"]


@dataclass(frozen=True)
class NormalizedSource:
    name: str
    items: frozenset[str]


def parse_items(raw_items: str) -> frozenset[str]:
    values = [value.strip() for value in SPLIT_PATTERN.split(raw_items)]
    return frozenset(value for value in values if value)


def normalize_sources(request: PlotRequest) -> list[NormalizedSource]:
    sources = [NormalizedSource(source.name, parse_items(source.items)) for source in request.sources]
    if not any(source.items for source in sources):
        raise ValueError("At least one source must contain items")
    return sources


def format_value(count: int, denominator: int, label_mode: str) -> str:
    percent = (count / denominator * 100) if denominator else 0.0
    if label_mode == "count":
        return str(count)
    if label_mode == "percent":
        return f"{percent:.1f}%"
    return f"{count} ({percent:.1f}%)"


def compute_summary(sources: list[NormalizedSource], label_mode: str) -> dict[str, Any]:
    union_items = frozenset().union(*(source.items for source in sources))
    union_size = len(union_items)
    source_sets = [source.items for source in sources]
    set_rows = []
    for source in sources:
        set_rows.append(
            {
                "name": source.name,
                "count": len(source.items),
                "percent_of_union": (len(source.items) / union_size * 100) if union_size else 0.0,
                "label": format_value(len(source.items), union_size, label_mode),
            }
        )

    regions = []
    n_sources = len(sources)
    for size in range(1, n_sources + 1):
        for combo in itertools.combinations(range(n_sources), size):
            included = set.intersection(*(set(source_sets[index]) for index in combo))
            excluded_indexes = [index for index in range(n_sources) if index not in combo]
            excluded = set().union(*(source_sets[index] for index in excluded_indexes)) if excluded_indexes else set()
            exact_items = frozenset(included - excluded)
            source_names = [sources[index].name for index in combo]
            regions.append(
                {
                    "key": "&".join(source_names),
                    "source_names": source_names,
                    "degree": size,
                    "count": len(exact_items),
                    "percent_of_union": (len(exact_items) / union_size * 100) if union_size else 0.0,
                    "label": " ∩ ".join(source_names),
                    "value": format_value(len(exact_items), union_size, label_mode),
                    "items": sorted(exact_items),
                }
            )

    pairwise = []
    for left_index, right_index in itertools.combinations(range(n_sources), 2):
        left = sources[left_index]
        right = sources[right_index]
        overlap = left.items & right.items
        either = left.items | right.items
        pairwise.append(
            {
                "left": left.name,
                "right": right.name,
                "count": len(overlap),
                "jaccard": (len(overlap) / len(either) * 100) if either else 0.0,
                "percent_of_left": (len(overlap) / len(left.items) * 100) if left.items else 0.0,
                "percent_of_right": (len(overlap) / len(right.items) * 100) if right.items else 0.0,
            }
        )

    summary = {
        "source_count": n_sources,
        "union_size": union_size,
        "sets": set_rows,
        "regions": regions,
        "pairwise": pairwise,
    }
    summary["markdown"] = summary_to_markdown(summary)
    return summary


def summary_to_markdown(summary: dict[str, Any]) -> str:
    lines = [
        "# Venn analysis result",
        f"Total sources: {summary['source_count']}",
        f"Union size: {summary['union_size']}",
        "",
        "## Set sizes",
    ]
    for row in summary["sets"]:
        lines.append(f"- {row['name']}: {row['count']} ({row['percent_of_union']:.1f}% of union)")

    non_empty = [row for row in summary["regions"] if row["count"] > 0]
    non_empty.sort(key=lambda row: (-row["count"], row["degree"], row["label"]))
    lines.extend(["", "## Non-empty exclusive regions"])
    for row in non_empty[:30]:
        lines.append(f"- {row['label']}: {row['count']} ({row['percent_of_union']:.1f}% of union)")
    if len(non_empty) > 30:
        lines.append(f"- {len(non_empty) - 30} additional non-empty regions omitted from chat context")

    if summary["pairwise"]:
        lines.extend(["", "## Pairwise overlap"])
        for row in summary["pairwise"]:
            lines.append(
                f"- {row['left']} vs {row['right']}: {row['count']} shared; "
                f"Jaccard {row['jaccard']:.1f}%"
            )
    return "\n".join(lines)


def ellipse_specs(source_count: int) -> list[tuple[float, float, float, float, float, float, float]]:
    if source_count == 1:
        return [(0.0, 0.0, 3.2, 3.2, 0.0, 0.0, 2.05)]
    if source_count == 2:
        return [(-0.65, 0.0, 2.85, 2.85, 0.0, -1.75, 1.8), (0.65, 0.0, 2.85, 2.85, 0.0, 1.75, 1.8)]
    if source_count == 3:
        return [
            (0.0, 0.72, 2.65, 2.65, 0.0, 0.0, 2.05),
            (-0.68, -0.45, 2.65, 2.65, 0.0, -1.85, -1.55),
            (0.68, -0.45, 2.65, 2.65, 0.0, 1.85, -1.55),
        ]
    if source_count == 4:
        return [
            (-0.55, 0.25, 3.45, 1.65, 38.0, -2.0, 1.75),
            (0.55, 0.25, 3.45, 1.65, -38.0, 2.0, 1.75),
            (-0.55, -0.25, 3.45, 1.65, -38.0, -2.0, -1.75),
            (0.55, -0.25, 3.45, 1.65, 38.0, 2.0, -1.75),
        ]
    return [
        (0.0, 0.62, 3.65, 1.28, 0.0, 0.0, 2.05),
        (-0.62, 0.18, 3.65, 1.28, 72.0, -2.05, 0.72),
        (-0.38, -0.58, 3.65, 1.28, 144.0, -1.25, -1.85),
        (0.38, -0.58, 3.65, 1.28, 36.0, 1.25, -1.85),
        (0.62, 0.18, 3.65, 1.28, 108.0, 2.05, 0.72),
    ]


def draw_venn_figure(sources: list[NormalizedSource], summary: dict[str, Any], label_mode: str, dpi: int) -> Figure:
    fig = Figure(figsize=(12.5, 7.4), dpi=dpi, facecolor="#f6f0df")
    canvas = FigureCanvas(fig)
    _ = canvas
    grid = fig.add_gridspec(1, 2, width_ratios=[1.35, 1.0], wspace=0.08)
    venn_ax = fig.add_subplot(grid[0, 0])
    table_ax = fig.add_subplot(grid[0, 1])

    venn_ax.set_facecolor("#fff9e9")
    venn_ax.set_xlim(-3.35, 3.35)
    venn_ax.set_ylim(-2.65, 2.75)
    venn_ax.set_aspect("equal")
    venn_ax.axis("off")
    for spine in venn_ax.spines.values():
        spine.set_visible(False)

    specs = ellipse_specs(len(sources))
    for index, (x, y, width, height, angle, label_x, label_y) in enumerate(specs):
        color = COLORS[index]
        patch = Ellipse(
            (x, y),
            width=width,
            height=height,
            angle=angle,
            facecolor=color,
            edgecolor=color,
            alpha=0.28,
            linewidth=2.7,
        )
        venn_ax.add_patch(patch)
        set_row = summary["sets"][index]
        venn_ax.text(
            label_x,
            label_y,
            f"{set_row['name']}\n{set_row['label']}",
            ha="center",
            va="center",
            fontsize=10.5,
            fontweight="bold",
            color="#272316",
            bbox={"boxstyle": "round,pad=0.38", "facecolor": "#fff9e9", "edgecolor": color, "linewidth": 1.5},
        )

    all_overlap = next(
        (row for row in summary["regions"] if row["degree"] == len(sources) and row["count"] > 0),
        None,
    )
    if all_overlap:
        venn_ax.text(
            0,
            0,
            all_overlap["value"],
            ha="center",
            va="center",
            fontsize=13,
            fontweight="bold",
            color="#16130c",
            bbox={"boxstyle": "circle,pad=0.48", "facecolor": "#f6f0df", "edgecolor": "#272316", "linewidth": 1.2},
        )

    venn_ax.text(
        -3.18,
        2.48,
        "ShinyVenn Lab",
        ha="left",
        va="center",
        fontsize=20,
        fontweight="bold",
        color="#201b12",
    )
    venn_ax.text(
        -3.18,
        2.22,
        "Translucent set geometry with exact percentage-scaled intersections",
        ha="left",
        va="center",
        fontsize=9.5,
        color="#6b6048",
    )

    table_ax.set_facecolor("#f6f0df")
    table_ax.axis("off")
    table_ax.text(0.0, 0.97, "Exact regions", fontsize=17, fontweight="bold", color="#201b12")
    table_ax.text(
        0.0,
        0.92,
        f"Percent denominator: union = {summary['union_size']} item(s)",
        fontsize=9.5,
        color="#6b6048",
    )

    non_empty_regions = [row for row in summary["regions"] if row["count"] > 0]
    non_empty_regions.sort(key=lambda row: (-row["count"], row["degree"], row["label"]))
    y = 0.84
    for row in non_empty_regions[:18]:
        label = row["label"]
        if len(label) > 38:
            label = label[:35] + "..."
        table_ax.text(0.0, y, label, fontsize=8.8, color="#272316")
        table_ax.text(1.0, y, row["value"], ha="right", fontsize=8.8, fontweight="bold", color="#272316")
        y -= 0.041

    if not non_empty_regions:
        table_ax.text(0.0, y, "No non-empty exclusive regions", fontsize=9, color="#6b6048")
    elif len(non_empty_regions) > 18:
        table_ax.text(
            0.0,
            y - 0.01,
            f"+ {len(non_empty_regions) - 18} more region(s) in the interactive table",
            fontsize=8.7,
            color="#6b6048",
        )

    table_ax.text(
        0.0,
        0.035,
        f"PNG rendered at {dpi} DPI. Region counts are exact; ellipse areas are an overlap map, not an area-fit optimizer.",
        fontsize=8.5,
        color="#6b6048",
    )
    return fig


def render_plot_png(request: PlotRequest) -> tuple[bytes, dict[str, Any]]:
    sources = normalize_sources(request)
    summary = compute_summary(sources, request.label_mode)
    fig = draw_venn_figure(sources, summary, request.label_mode, request.dpi)
    buffer = BytesIO()
    fig.savefig(buffer, format="png", dpi=request.dpi, bbox_inches="tight", facecolor=fig.get_facecolor())
    buffer.seek(0)
    return buffer.getvalue(), summary
