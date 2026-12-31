"""3D surfacing: drop-cutter offset grids and raster toolpaths.

A part surface is given as a height function ``z(x, y)`` in the machine
frame (zero on the blank top, cuts negative) that is defined everywhere
the raster will sweep. ``build_offset_grid`` turns it into the *tool-tip
surface* — how low the tip may go at each grid node without any part of
the tool cutting below the part — for a flat or ball-nosed tool. Raster
passes then simply sample that grid.
"""

from __future__ import annotations

import math
from bisect import bisect_left
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from ..geometry.primitives import Point2D, row_crossings
from .exceptions import ToolpathError
from .operations import depth_levels
from .parameters import MachiningParameters
from .toolpath import PathBuilder, Toolpath

HeightFunction = Callable[[float, float], float]


@dataclass(frozen=True, slots=True)
class OffsetGrid:
    """Tool-tip heights on a regular grid.

    Args:
        x0: X of the first column.
        y0: Y of the first row.
        spacing_x: Column spacing.
        spacing_y: Row spacing.
        tips: ``tips[row][column]`` — lowest safe tip Z at that node.
    """

    x0: float
    y0: float
    spacing_x: float
    spacing_y: float
    tips: tuple[tuple[float, ...], ...]

    @property
    def x_max(self) -> float:
        return self.x0 + (len(self.tips[0]) - 1) * self.spacing_x

    @property
    def y_max(self) -> float:
        return self.y0 + (len(self.tips) - 1) * self.spacing_y

    def floor(self) -> float:
        """Return the lowest tip height anywhere on the grid."""
        return min(min(row) for row in self.tips)

    def tip_at(self, x: float, y: float) -> float:
        """Return the bilinearly interpolated tip height, clamped to the grid."""
        fx = min(max((x - self.x0) / self.spacing_x, 0.0), len(self.tips[0]) - 1.0)
        fy = min(max((y - self.y0) / self.spacing_y, 0.0), len(self.tips) - 1.0)
        ix = min(int(fx), len(self.tips[0]) - 2) if len(self.tips[0]) > 1 else 0
        iy = min(int(fy), len(self.tips) - 2) if len(self.tips) > 1 else 0
        tx = fx - ix
        ty = fy - iy
        row0 = self.tips[iy]
        row1 = self.tips[min(iy + 1, len(self.tips) - 1)]
        ix1 = min(ix + 1, len(row0) - 1)
        top = row0[ix] + (row0[ix1] - row0[ix]) * tx
        bottom = row1[ix] + (row1[ix1] - row1[ix]) * tx
        return top + (bottom - top) * ty


@dataclass(frozen=True, slots=True)
class SampledSurface:
    """Surface heights on a regular grid, each the maximum over its cell."""

    x0: float
    y0: float
    spacing_x: float
    spacing_y: float
    heights: tuple[tuple[float, ...], ...]


def sample_surface(
    surface: HeightFunction,
    x_range: tuple[float, float],
    y_range: tuple[float, float],
    *,
    spacing_x: float = 1.0,
    spacing_y: float = 0.5,
    edge_samples_x: int = 3,
    edge_samples_y: int = 1,
) -> SampledSurface:
    """Sample a height function on a grid, conservatively.

    Every node carries the *highest* height within its own cell, found
    from ``edge_samples_x`` × ``edge_samples_y`` sub-samples, so a wall
    or ridge between nodes is never missed. One sampling can be offset
    for several tools with ``offset_sampled_surface``.
    """
    x_count = max(2, math.ceil((x_range[1] - x_range[0]) / spacing_x) + 1)
    y_count = max(2, math.ceil((y_range[1] - y_range[0]) / spacing_y) + 1)
    ys = [y_range[0] + index * spacing_y for index in range(y_count)]
    # Along X, a cell's last sample is the next one's first: taken once.
    steps = max(1, edge_samples_x - 1)
    start = _cell_offsets(spacing_x, edge_samples_x)[0]
    xs = [
        x_range[0] + start + index * spacing_x / steps
        for index in range(x_count * steps + (edge_samples_x > 1))
    ]
    sub_y = _cell_offsets(spacing_y, edge_samples_y)

    def highest_in_cells(y: float) -> list[float]:
        samples = [surface(x, y) for x in xs]
        if edge_samples_x <= 1:
            return samples
        return [
            max(samples[first : first + steps + 1])
            for first in range(0, x_count * steps, steps)
        ]

    heights = tuple(
        tuple(
            max(cell)
            for cell in zip(*(highest_in_cells(y + oy) for oy in sub_y), strict=True)
        )
        for y in ys
    )
    return SampledSurface(x_range[0], y_range[0], spacing_x, spacing_y, heights)


def keep_waste(
    sampled: SampledSurface, area: Sequence[Point2D], top: float = 0.0
) -> SampledSurface:
    """Return the surface with the blank left whole, ``top`` high, outside
    ``area``: a tool offset for it stays its own radius inside the area's
    edge and never spends a pass on the waste beyond."""
    spacing = sampled.spacing_x
    heights = []
    for index, row in enumerate(sampled.heights):
        y = sampled.y0 + index * sampled.spacing_y
        crossings = sorted(row_crossings(area, y))
        kept = [top] * len(row)
        for enter, leave in zip(crossings[::2], crossings[1::2], strict=True):
            first = max(0, math.ceil((enter - sampled.x0) / spacing))
            past = max(first, math.floor((leave - sampled.x0) / spacing) + 1)
            kept[first:past] = row[first:past]
        heights.append(tuple(kept))
    return SampledSurface(
        sampled.x0, sampled.y0, spacing, sampled.spacing_y, tuple(heights)
    )


def build_offset_grid(
    surface: HeightFunction,
    x_range: tuple[float, float],
    y_range: tuple[float, float],
    tool: MachiningParameters,
    *,
    spacing_x: float = 1.0,
    spacing_y: float = 0.5,
    edge_samples_x: int = 3,
    edge_samples_y: int = 1,
) -> OffsetGrid:
    """Sample the surface and offset it for the tool (drop-cutter)."""
    return offset_sampled_surface(
        sample_surface(
            surface,
            x_range,
            y_range,
            spacing_x=spacing_x,
            spacing_y=spacing_y,
            edge_samples_x=edge_samples_x,
            edge_samples_y=edge_samples_y,
        ),
        tool,
    )


def offset_sampled_surface(
    sampled: SampledSurface,
    tool: MachiningParameters,
) -> OffsetGrid:
    """Offset a sampled surface for the tool (drop-cutter).

    For a flat end mill the tip may go no lower than the highest surface
    point under its disc. For a ball nose the sphere must clear every
    surface point: tip = max over the footprint of
    ``z + sqrt(r² - d²) - r``. A node counts as being at the *closest*
    point of its cell to the tool centre, so together with the
    conservative sampling the tool can only hover a little, never gouge.

    The footprint is the same to either side, so the higher of the two
    nodes ``dix`` to the left and right is found once for all rows, and
    raised once for the rows ``diy`` below and above. Whole rows go
    through ``max`` at a time: this is most of a neck's planning.
    """
    radius = tool.tool_radius
    spacing_x, spacing_y = sampled.spacing_x, sampled.spacing_y
    heights = sampled.heights
    y_count = len(heights)

    ball = tool.tool_tip == "ball"
    span_x = math.ceil((radius + spacing_x / 2.0) / spacing_x)
    span_y = math.ceil((radius + spacing_y / 2.0) / spacing_y)
    very_low = -1e9
    tips = [list(row) for row in heights]
    for dix in range(span_x + 1):
        off_grid = (very_low,) * dix
        beside = [
            list(map(max, row[dix:] + off_grid, off_grid + row[: len(row) - dix]))
            for row in heights
        ]
        for diy in range(span_y + 1):
            nearest_x = max(0.0, dix * spacing_x - spacing_x / 2.0)
            nearest_y = max(0.0, diy * spacing_y - spacing_y / 2.0)
            distance = math.hypot(nearest_x, nearest_y)
            if distance > radius + 1e-9:
                break
            raised = beside
            if ball:
                lift = (
                    math.sqrt(max(0.0, radius * radius - distance * distance)) - radius
                )
                raised = [[z + lift for z in row] for row in beside]
            for iy, tip in enumerate(tips):
                rows = [raised[jy] for jy in (iy - diy, iy + diy) if 0 <= jy < y_count]
                if rows:
                    tips[iy] = list(map(max, tip, *rows))
    return OffsetGrid(
        sampled.x0,
        sampled.y0,
        spacing_x,
        spacing_y,
        tuple(tuple(row) for row in tips),
    )


def face_tips(
    sampled: SampledSurface,
    tool: MachiningParameters,
    top: float,
) -> OffsetGrid:
    """Return the tool's tips over the blank's planed face alone.

    The samples at ``top`` (within ``REST_TOLERANCE``) are kept and every
    lower one sunk out of reach, so where these tips are the tool's own
    the face holds the tool up: a ball nose beside a heel's planed back,
    resting on its edge (``raster_finish``'s ``face``).
    """
    out_of_reach = -1e9
    face = SampledSurface(
        sampled.x0,
        sampled.y0,
        sampled.spacing_x,
        sampled.spacing_y,
        tuple(
            tuple(z if z >= top - REST_TOLERANCE else out_of_reach for z in row)
            for row in sampled.heights
        ),
    )
    return offset_sampled_surface(face, tool)


def _cell_offsets(spacing: float, samples: int) -> list[float]:
    """Return sample offsets spanning one grid cell, centred on the node."""
    if samples <= 1:
        return [0.0]
    return [
        -spacing / 2.0 + spacing * index / (samples - 1) for index in range(samples)
    ]


def raster_finish(
    name: str,
    grid: OffsetGrid,
    tool: MachiningParameters,
    *,
    x_range: tuple[float, float],
    y_range: tuple[float, float],
    step_over: float,
    sample_spacing: float = 1.0,
    tolerance: float = 0.002,
    rest: OffsetGrid | None = None,
    top: float | None = None,
    face: OffsetGrid | None = None,
    link_distance: float = 0.0,
) -> Toolpath:
    """Follow the offset surface with parallel passes along X.

    Passes alternate direction. The link between neighbouring passes is
    a feed move at the higher of the two end heights, since the surface
    in between has already been cut to within a scallop.

    With a ``rest``, the surface an earlier tool left (a flat end mill's
    tip surface over the same part), a pass runs only where it takes off
    more than ``REST_TOLERANCE`` below it, a sample on into the rest at
    either end; between its runs the tool goes over at the safe height
    (the rest may stand higher than either end: a plateau). With a
    ``top``, the blank's own face (its Z), likewise below it: where the
    surface is the planed face (a neck's heel and flat headstock back,
    level with the blank's back), it is left as planed, not traced. With
    a ``face`` too (``face_tips``), so is its edge: where the face alone
    holds the tool up, a ball nose beside the heel rests on its edge and
    would only round off the wood the roughing left there, so the edge
    stays sharp, as roughed.

    With a ``rest`` or a ``top`` and a ``link_distance``, the runs are
    taken nearest first (either way round), and a hop to the next run no
    longer than that is fed straight across instead of over at the safe
    height, ``LINK_CLEARANCE`` over the surface, and over the rest where
    it stands higher (no higher than the face): it never rubs the surface
    finished, and cuts at most what this tool's own roughing left.
    """
    ys = _steps(y_range[0], y_range[1], step_over)
    builder = _builder(name, tool)
    leftover = rest is not None or top is not None or face is not None

    def on_face(x: float, y: float) -> bool:
        """Return whether the tool rests there on the face or its edge."""
        return face is not None and (
            grid.tip_at(x, y) <= face.tip_at(x, y) + REST_TOLERANCE
        )

    def left_at(x: float, y: float) -> float:
        """Return how high the wood is left there (the rest, the face)."""
        if on_face(x, y):
            return grid.tip_at(x, y)  # nothing to cut
        left = math.inf if rest is None else rest.tip_at(x, y)
        return left if top is None else min(left, top)

    def link_height(x: float, y: float) -> float:
        """Return how high a link to the next run rides there."""
        tip = grid.tip_at(x, y)
        if rest is not None:
            tip = max(tip, left_at(x, y))
        return tip + LINK_CLEARANCE

    runs: list[list[tuple[float, float, float]]] = []
    forward = True
    for y in ys:
        xs = _steps(x_range[0], x_range[1], sample_spacing)
        if not forward:
            xs.reverse()
        forward = not forward
        tips = [(x, grid.tip_at(x, y)) for x in xs]
        if leftover:
            row = _runs_below(
                tips, [left_at(x, y) for x in xs], [on_face(x, y) for x in xs]
            )
        else:
            row = [tips]
        runs += [[(x, y, z) for x, z in _simplify(run, tolerance)] for run in row]
    linked = leftover and link_distance > 0.0
    if linked:
        runs = _nearest_first(runs)
    for run in runs:
        start_x, start_y, start_z = run[0]
        if (
            linked
            and builder.positioned
            and math.hypot(start_x - builder.x, start_y - builder.y) <= link_distance
        ):
            spacing = min(sample_spacing, grid.spacing_x, grid.spacing_y)
            for x, y in _way(builder.x, builder.y, start_x, start_y, spacing):
                builder.cut_to(x, y, link_height(x, y))
            builder.plunge_to(start_z)
        elif not builder.positioned or leftover:
            builder.rapid_to(start_x, start_y)
            builder.rapid_down_to(start_z)
            builder.plunge_to(start_z)
        else:
            builder.cut_to(start_x, start_y, max(builder.z, start_z))
            builder.cut_to(start_x, start_y, start_z)
        for x, y, z in run[1:]:
            builder.cut_to(x, y, z)
    return builder.build()


REST_TOLERANCE = 0.01
"""How much deeper than an earlier tool's surface (``rest``) a pass must
cut to be run there, in mm."""

LINK_CLEARANCE = 0.5
"""How far over the surface and the wood left a finishing pass's feed link
to its next run rides (``raster_finish``'s ``link_distance``), in mm."""


def _runs_below(
    tips: list[tuple[float, float]], rest: list[float], on_face: list[bool]
) -> list[list[tuple[float, float]]]:
    """Split a pass's ``(x, tip)`` samples into the runs where the tip lies
    more than ``REST_TOLERANCE`` below ``rest``, each a sample longer at
    either end (where it meets the rest), but not up a wall onto the
    blank's face: no steeper than 45 degrees there. A lone sample between
    two walls is no run."""
    below = [
        tip < left - REST_TOLERANCE for (_, tip), left in zip(tips, rest, strict=True)
    ]

    def climbs_no_wall(at: int, to: int) -> bool:
        (x, z), (to_x, to_z) = tips[at], tips[to]
        return not on_face[to] or abs(to_z - z) <= abs(to_x - x)

    runs: list[list[tuple[float, float]]] = []
    index = 0
    while index < len(tips):
        if not below[index]:
            index += 1
            continue
        end = index
        while end + 1 < len(tips) and below[end + 1]:
            end += 1
        first, last = index, end
        if first > 0 and climbs_no_wall(first, first - 1):
            first -= 1
        if last + 1 < len(tips) and climbs_no_wall(last, last + 1):
            last += 1
        if last > first:
            runs.append(tips[first : last + 1])
        index = end + 1
    return runs


def raster_rough(
    name: str,
    grid: OffsetGrid,
    tool: MachiningParameters,
    *,
    x_range: tuple[float, float],
    y_range: tuple[float, float],
    step_over: float,
    sample_spacing: float = 1.0,
    tolerance: float = 0.01,
    link_distance: float = 0.0,
    stock: OffsetGrid | None = None,
) -> Toolpath:
    """Remove the stock above the offset surface in Z-limited layers.

    Every layer rasters the whole area, cutting where material remains
    between the previous layer and this one and following the surface
    where it is shallower than the layer, so no pass exceeds the tool's
    step-down. The final layer leaves the surface as the flat tool can
    reach it.

    With a ``link_distance``, each layer's runs are taken nearest first
    (either way round), and a hop to the next run no longer than that is
    fed straight across at the layer (or the surface, where higher)
    instead of up at the safe height: only where the surface lies below
    the previous layer all the way, never up over a wall or along the
    blank's planed face.

    With a ``stock``, the wood's top as an earlier, bigger tool left it
    (its tip surface), a layer cuts only where that stands above it.
    """
    floor = grid.floor()
    if floor >= 0.0:
        raise ToolpathError(f"{name}: the surface is not below the blank top.")
    levels = depth_levels(0.0, -floor, tool.step_down)
    ys = _steps(y_range[0], y_range[1], step_over)
    xs_forward = _steps(x_range[0], x_range[1], sample_spacing)
    builder = _builder(name, tool)
    previous_level = 0.0
    for level in levels:
        runs: list[list[tuple[float, float, float]]] = []
        forward = True
        for y in ys:
            xs = xs_forward if forward else list(reversed(xs_forward))
            tips = [grid.tip_at(x, y) for x in xs]
            # Where the wood already stands no higher than this layer's
            # cut, nothing is left for it.
            if stock is not None:
                tips = [
                    previous_level
                    if stock.tip_at(x, y) <= max(tip, level) + 1e-6
                    else tip
                    for x, tip in zip(xs, tips, strict=True)
                ]
            for segment in _segments(xs, tips, previous_level):
                points = _simplify(
                    [(x, max(tip, level)) for x, tip in segment], tolerance
                )
                runs.append([(x, y, z) for x, z in points])
            forward = not forward
        if link_distance > 0.0:
            runs = _nearest_first(runs)
        for run in runs:
            start_x, start_y, start_z = run[0]
            if link_distance > 0.0 and builder.positioned:
                hop = math.hypot(start_x - builder.x, start_y - builder.y)
                spacing = min(sample_spacing, grid.spacing_x, grid.spacing_y)
                way = _way(builder.x, builder.y, start_x, start_y, spacing)
                if hop <= link_distance and all(
                    grid.tip_at(x, y) < previous_level - REST_TOLERANCE for x, y in way
                ):
                    for x, y in way:
                        builder.cut_to(x, y, max(level, grid.tip_at(x, y)))
            if not (
                builder.positioned and (builder.x, builder.y) == (start_x, start_y)
            ):
                builder.rapid_to(start_x, start_y)
                builder.rapid_down_to(previous_level)
            builder.plunge_to(start_z)
            for x, y, z in run[1:]:
                builder.cut_to(x, y, z)
        previous_level = level
    return builder.build()


def cut_groove(
    name: str,
    loops: Sequence[Sequence[Point2D]],
    floor: HeightFunction,
    tool: MachiningParameters,
    *,
    x_range: tuple[float, float],
    y_range: tuple[float, float],
    stock: OffsetGrid | None = None,
) -> Toolpath:
    """Cut a groove along closed loops of the tool's centre, in layers.

    Each layer goes round every loop before the next one down, no pass
    deeper than the tool's step-down, to ``floor`` (how low the tip may go
    at a point). Only what lies in the ranges is cut, and with a ``stock``
    (``raster_rough``'s) only where wood stands above the layer.
    """
    depth = -min(floor(point.x, point.y) for loop in loops for point in loop)
    builder = _builder(name, tool)
    previous_level = 0.0

    def cut_at(point: Point2D, level: float) -> float | None:
        """Return the tip's height there, None where nothing is to be cut."""
        x, y = point.x, point.y
        if not (
            x_range[0] - 1e-6 <= x <= x_range[1] + 1e-6
            and y_range[0] - 1e-6 <= y <= y_range[1] + 1e-6
        ):
            return None
        z = max(level, floor(x, y))
        top = previous_level
        if stock is not None:
            top = min(top, stock.tip_at(x, y))
        return z if z < top - REST_TOLERANCE else None

    for level in depth_levels(0.0, depth, tool.step_down):
        for loop in loops:
            heights = [cut_at(point, level) for point in loop]
            # Begin where a run does, so none is split at the loop's seam.
            start = next((i for i, z in enumerate(heights) if z is None), 0)
            order = [*range(start, len(loop)), *range(start + 1)]
            cutting = False
            for index in order:
                z = heights[index]
                if z is not None:
                    x, y = loop[index].x, loop[index].y
                    if cutting:
                        builder.cut_to(x, y, z)
                    else:
                        builder.rapid_to(x, y)
                        builder.rapid_down_to(previous_level)
                        builder.plunge_to(z)
                cutting = z is not None
        previous_level = level
    return builder.build()


def _nearest_first(
    runs: list[list[tuple[float, float, float]]],
) -> list[list[tuple[float, float, float]]]:
    """Return ``runs`` reordered greedily, each next the nearest to the last end."""
    if not runs:
        return runs
    left = runs[1:]
    ordered = [runs[0]]
    while left:
        end_x, end_y, _ = ordered[-1][-1]
        best, flip, best_distance = 0, False, math.inf
        for index, run in enumerate(left):
            for reverse, (x, y, _) in ((False, run[0]), (True, run[-1])):
                distance = (x - end_x) ** 2 + (y - end_y) ** 2
                if distance < best_distance:
                    best, flip, best_distance = index, reverse, distance
        run = left.pop(best)
        ordered.append(run[::-1] if flip else run)
    return ordered


def _way(
    from_x: float, from_y: float, to_x: float, to_y: float, spacing: float
) -> list[tuple[float, float]]:
    """Return the points straight to ``(to_x, to_y)``, at most ``spacing`` apart."""
    count = max(1, math.ceil(math.hypot(to_x - from_x, to_y - from_y) / spacing))
    return [
        (from_x + (to_x - from_x) * i / count, from_y + (to_y - from_y) * i / count)
        for i in range(1, count + 1)
    ]


def _segments(
    xs: list[float],
    tips: list[float],
    previous_level: float,
) -> list[list[tuple[float, float]]]:
    """Split a pass into runs where material remains below ``previous_level``:
    more than ``REST_TOLERANCE`` (a hair's skim, beside a flat as high as
    the blank's face, is not cut)."""
    segments: list[list[tuple[float, float]]] = []
    current: list[tuple[float, float]] = []
    for x, tip in zip(xs, tips, strict=True):
        if tip < previous_level - REST_TOLERANCE:
            current.append((x, tip))
        elif current:
            segments.append(current)
            current = []
    if current:
        segments.append(current)
    return [segment for segment in segments if len(segment) >= 2]


def _steps(start: float, end: float, spacing: float) -> list[float]:
    """Return evenly spaced values from ``start`` to ``end`` inclusive."""
    count = max(1, math.ceil((end - start) / spacing - 1e-9))
    return [start + (end - start) * index / count for index in range(count + 1)]


def _simplify(
    points: list[tuple[float, float]],
    tolerance: float,
) -> list[tuple[float, float]]:
    """Drop points that lie within ``tolerance`` of the chord (Douglas-Peucker)."""
    if len(points) <= 2:
        return points
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        first, last = stack.pop()
        x1, z1 = points[first]
        x2, z2 = points[last]
        worst = -1.0
        worst_index = -1
        for index in range(first + 1, last):
            x, z = points[index]
            fraction = 0.0 if x2 == x1 else (x - x1) / (x2 - x1)
            deviation = abs(z - (z1 + (z2 - z1) * fraction))
            if deviation > worst:
                worst = deviation
                worst_index = index
        if worst > tolerance:
            keep[worst_index] = True
            stack.append((first, worst_index))
            stack.append((worst_index, last))
    return [point for point, kept in zip(points, keep, strict=True) if kept]


def _builder(name: str, tool: MachiningParameters) -> PathBuilder:
    return PathBuilder(
        name,
        safe_height=tool.safe_height,
        feed_rate=tool.feed_rate,
        plunge_rate=tool.plunge_rate,
    )


def interpolate_rows(
    stations: list[float],
    rows: list[tuple[list[float], list[float]]],
    x: float,
    y: float,
) -> float | None:
    """Interpolate a lofted surface given as rows of ``(ys, zs)`` per station.

    Returns ``None`` when ``x`` is outside the station range or ``y``
    outside both bracketing rows.
    """
    if x < stations[0] - 1e-9 or x > stations[-1] + 1e-9:
        return None
    index = bisect_left(stations, x)
    if index == 0:
        return _row_z(rows[0], y)
    if index >= len(stations):
        return _row_z(rows[-1], y)
    x0, x1 = stations[index - 1], stations[index]
    z0 = _row_z(rows[index - 1], y)
    z1 = _row_z(rows[index], y)
    if z0 is None and z1 is None:
        return None
    if z0 is None:
        return z1
    if z1 is None:
        return z0
    fraction = 0.0 if x1 == x0 else (x - x0) / (x1 - x0)
    return z0 + (z1 - z0) * fraction


def _row_z(row: tuple[list[float], list[float]], y: float) -> float | None:
    ys, zs = row
    if y < ys[0] - 1e-9 or y > ys[-1] + 1e-9:
        return None
    index = bisect_left(ys, y)
    if index == 0:
        return zs[0]
    if index >= len(ys):
        return zs[-1]
    y0, y1 = ys[index - 1], ys[index]
    fraction = 0.0 if y1 == y0 else (y - y0) / (y1 - y0)
    return zs[index - 1] + (zs[index] - zs[index - 1]) * fraction
