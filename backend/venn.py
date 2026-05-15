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
from matplotlib import patheffects

from .models import PlotRequest


SPLIT_PATTERN = re.compile(r"[\n,;\t]+")
COLORS = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00"]
TEXT_COLOR = "#17212b"
MUTED_COLOR = "#56616d"
BORDER_COLOR = "#c7d0d9"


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


def truncate_label(label: str, max_chars: int) -> str:
    if len(label) <= max_chars:
        return label
    return label[: max_chars - 3] + "..."


def region_label_positions(source_count: int) -> dict[tuple[int, ...], tuple[float, float]]:
    if source_count == 1:
        return {(0,): (0.0, 0.0)}
    if source_count == 2:
        return {
            (0,): (-1.28, 0.0),
            (1,): (1.28, 0.0),
            (0, 1): (0.0, 0.0),
        }
    if source_count == 3:
        return {
            (0,): (0.0, 1.35),
            (1,): (-1.15, -0.86),
            (2,): (1.15, -0.86),
            (0, 1): (-0.5, 0.18),
            (0, 2): (0.5, 0.18),
            (1, 2): (0.0, -0.78),
            (0, 1, 2): (0.0, -0.18),
        }
    return {tuple(range(source_count)): (0.0, 0.0)}


def draw_region_values(
    venn_ax: Any,
    sources: list[NormalizedSource],
    summary: dict[str, Any],
) -> None:
    region_values = {tuple(row["source_names"]): row for row in summary["regions"]}
    positions = region_label_positions(len(sources))
    for combo, (x, y) in positions.items():
        names = tuple(sources[index].name for index in combo)
        row = region_values.get(names)
        if not row or row["count"] == 0:
            continue
        venn_ax.text(
            x,
            y,
            row["value"],
            ha="center",
            va="center",
            fontsize=10.2 if len(sources) <= 3 else 12,
            fontweight="bold",
            color=TEXT_COLOR,
            zorder=20,
            bbox={
                "boxstyle": "round,pad=0.24",
                "facecolor": "white",
                "edgecolor": BORDER_COLOR,
                "linewidth": 0.8,
                "alpha": 0.94,
            },
            path_effects=[patheffects.withStroke(linewidth=2.0, foreground="white")],
        )


def draw_venn_figure(sources: list[NormalizedSource], summary: dict[str, Any], label_mode: str, dpi: int) -> Figure:
    fig = Figure(figsize=(8.4, 6.6), dpi=dpi, facecolor="white")
    canvas = FigureCanvas(fig)
    _ = canvas

    fig.text(
        0.045,
        0.955,
        f"{len(sources)}-set Venn diagram",
        ha="left",
        va="top",
        fontsize=16.5,
        fontweight="bold",
        color=TEXT_COLOR,
    )
    fig.text(
        0.045,
        0.912,
        f"Exact intersections across {summary['union_size']:,} unique item(s); values use the selected label scale.",
        ha="left",
        va="top",
        fontsize=9.4,
        color=MUTED_COLOR,
    )

    venn_ax = fig.add_subplot(111)
    fig.subplots_adjust(left=0.055, right=0.965, top=0.86, bottom=0.105)

    venn_ax.set_facecolor("white")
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
            alpha=0.22,
            linewidth=2.1,
            antialiased=True,
            zorder=index + 1,
        )
        venn_ax.add_patch(patch)
        set_row = summary["sets"][index]
        venn_ax.text(
            label_x,
            label_y,
            f"{truncate_label(set_row['name'], 28)}\n{set_row['label']}",
            ha="center",
            va="center",
            fontsize=9.9,
            fontweight="bold",
            color=TEXT_COLOR,
            zorder=25,
            bbox={"boxstyle": "round,pad=0.32", "facecolor": "white", "edgecolor": color, "linewidth": 1.1, "alpha": 0.96},
        )

    draw_region_values(venn_ax, sources, summary)

    fig.text(
        0.045,
        0.035,
        f"Note: counts are exact and percentages use the union as denominator. Ellipse geometry is schematic, not area-proportional. PNG rendered at {dpi} DPI.",
        ha="left",
        va="bottom",
        fontsize=7.8,
        color=MUTED_COLOR,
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
