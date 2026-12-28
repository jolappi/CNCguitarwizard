"""Immutable two-dimensional geometry primitives."""

from .bezier import (
    BezierSpan,
    bezier_point,
    closed_catmull_rom_spans,
    flatten_span,
    hermite_spans,
    smooth_curve_spans,
)
from .line2d import Line2D
from .monotone_curve import MonotoneCurve, SmoothCurve
from .nudge_inward import nudge_inward
from .offset import (
    EdgeGrid,
    cutter_reaches,
    offset_polygon,
    oriented,
    segment_distance,
    signed_area,
)
from .point2d import Point2D
from .point3d import Point3D
from .point_in_polygon import point_in_polygon, row_crossings
from .rounded_polygon import rounded_polygon_points
from .spline import (
    CORNER,
    ROUND,
    DrawnPoint,
    closed_catmull_rom,
    drawn_points,
    drawn_polygon,
    moved,
    open_catmull_rom,
)
from .stroke_outline import level_loops, stroke_outlines, thinned_loop
from .surface_mesh import QuadFace, SurfaceMesh
from .vector2d import Vector2D

__all__ = [
    "CORNER",
    "ROUND",
    "BezierSpan",
    "DrawnPoint",
    "EdgeGrid",
    "Line2D",
    "MonotoneCurve",
    "SmoothCurve",
    "Point2D",
    "Point3D",
    "QuadFace",
    "SurfaceMesh",
    "Vector2D",
    "bezier_point",
    "closed_catmull_rom_spans",
    "flatten_span",
    "hermite_spans",
    "smooth_curve_spans",
    "closed_catmull_rom",
    "cutter_reaches",
    "drawn_points",
    "drawn_polygon",
    "level_loops",
    "moved",
    "nudge_inward",
    "offset_polygon",
    "open_catmull_rom",
    "oriented",
    "point_in_polygon",
    "rounded_polygon_points",
    "row_crossings",
    "segment_distance",
    "signed_area",
    "stroke_outlines",
    "thinned_loop",
]
