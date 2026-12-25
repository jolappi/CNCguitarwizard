"""Position marker inlays cut into the fretboard surface.

The styles share one layout: ``barbed_wire`` (the Prototype001 default)
and round ``dot`` markers, two at the double-marker frets; ``barbed_wire_2``,
a knot of barbed wire across the board traced from the builder's drawing
(``barbed_wire_2``), one piece at every marker fret; and the
shapes that span the board between the frets, one per fret, following
its taper (``BOARD_STYLES``): Gibson-style ``block``, Les Paul style
``trapezoid`` (long at the bass edge, short at the treble edge), Jackson
style ``sharktooth`` (a triangle, its point at the treble edge), a
leaning ``parallelogram``, a ``diamond``, and Gibson's ``split_block``
(a block split along its diagonal into two pieces) — or ``custom``, a
shape of the builder's own drawn once (``custom_points``) and fitted to
every marker's fret space and the board's taper there. The symbol styles
(``SYMBOL_STYLES``) set one symbol in every marker's fret space, as large
as it fits: ``runes``, a rune of the Elder Futhark each (``runes``, see
``runes.RUNES`` for what each stands for), ``cross``, a Latin cross
upright as the guitar is played (its long arm across the board, its head
toward the bass edge, as a rune stands), ``iron_cross``, the cross
pattée, ``ankh``, the Egyptian ankh traced from a photograph
(``ankh``), upright as the cross is: one piece, the wood inside its loop
left standing (``InlayMarker.holes``); ``bullet_hole``, a bullet hole
with lightning cracks round a hole of wood (``bullet_hole``), turned on
at every marker; ``yin_yang``, yin and yang, the board's wood the dark
half (``yin_yang``); ``x_mark``, a treasure map's X (``x_mark``);
``scythe``, the reaper's scythe (``scythe``), and ``scythe_pair``, the
same with two side by side at the double-marker frets, the second turned
half round; ``fist``, a raised fist in a spiked wristband (``fist``),
upright; ``card_suits``, the playing cards' spade, heart, diamond and club
in turn, or ``card_spade``, ``card_heart``, ``card_diamond`` or
``card_club``, that suit alone (``card_suits``); and ``viking``, a Viking
symbol each (``vikings``, see
``viking.VIKING_SYMBOLS``): Thor's lightning or hammer, Odin's knot, the
world tree, the world serpent, a longship, an axe or Odin's three horns,
upright with their top toward the bass edge. The round ones
(``ROUND_SYMBOLS``), the scythe, the fist, the card suits and the Viking
ones are drawn for their size
(``SIZED_SYMBOLS``): no part thinner than the inlay cutter needs, so a
small one is plainer. ``mixed`` gives every marker fret a marker of its
own (``mixed``): any style's, a Viking symbol or a rune, each as its
style makes it at that fret, or one imported from a drawing
(``imported``): kept at the size it was drawn, shrunk evenly where a fret
space is too small for it, and thickened there where the inlay cutter
would not get into it.
"""

from __future__ import annotations

import functools
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from typing import Literal, cast

from ..exceptions import FretboardGeometryError, GeometryException
from ..fret import FretCalculator
from ..primitives import (
    ROUND,
    DrawnPoint,
    Point2D,
    cutter_reaches,
    drawn_points,
    drawn_polygon,
    offset_polygon,
    point_in_polygon,
    rounded_polygon_points,
    thinned_loop,
)
from .ankh import ANKH_HOLE, ANKH_OUTLINE, ANKH_THINNEST
from .barbed_wire_2 import (
    BARBED_WIRE_2_ALONG,
    BARBED_WIRE_2_EDITOR_OUTLINE,
    BARBED_WIRE_2_OUTLINE,
)
from .bullet_hole import BULLET_HOLE_LEAST, bullet_hole
from .card_suits import CARD_STEM_MOST, CARD_SUITS, card_suit
from .drawn_symbol import (
    DRAWN_LEAST,
    DRAWN_TOLERANCE,
    DrawnSymbol,
    drawn_box,
    drawn_pieces,
)
from .fist import FIST, FIST_SPAN
from .runes import (
    DEFAULT_RUNES,
    RUNE_EDITOR_TOLERANCE,
    RUNE_STROKE,
    RUNE_TOLERANCE,
    RUNES,
    rune_outlines,
)
from .scythe import SCYTHE, SCYTHE_SPAN, SCYTHES
from .skew import FretSkew
from .surface import FretboardSurface
from .viking import DEFAULT_VIKINGS, VIKING_SYMBOLS
from .x_mark import X_MARK_STROKE, x_mark
from .yin_yang import YIN_YANG_LEAST, yin_yang

InlayStyle = Literal[
    "barbed_wire",
    "barbed_wire_2",
    "dot",
    "block",
    "trapezoid",
    "sharktooth",
    "parallelogram",
    "diamond",
    "split_block",
    "runes",
    "cross",
    "iron_cross",
    "ankh",
    "bullet_hole",
    "yin_yang",
    "x_mark",
    "scythe",
    "scythe_pair",
    "fist",
    "card_suits",
    "card_spade",
    "card_heart",
    "card_diamond",
    "card_club",
    "viking",
    "mixed",
    "custom",
]

INLAY_STYLES: tuple[str, ...] = (
    "barbed_wire",
    "barbed_wire_2",
    "dot",
    "block",
    "trapezoid",
    "sharktooth",
    "parallelogram",
    "diamond",
    "split_block",
    "runes",
    "cross",
    "iron_cross",
    "ankh",
    "bullet_hole",
    "yin_yang",
    "x_mark",
    "scythe",
    "scythe_pair",
    "fist",
    "card_suits",
    *CARD_SUITS,
    "viking",
    "mixed",
    "custom",
)
"""Every inlay style, in the order the form offers them."""

CARD_STYLES: frozenset[str] = frozenset({"card_suits", *CARD_SUITS})
"""The playing cards' suits: all four in turn, or one at every marker fret."""

SYMBOL_STYLES: frozenset[str] = frozenset(
    {
        "runes",
        "cross",
        "iron_cross",
        "ankh",
        "bullet_hole",
        "yin_yang",
        "x_mark",
        "scythe",
        "scythe_pair",
        "fist",
        *CARD_STYLES,
        "viking",
    }
)
"""Styles that set one symbol in every marker's fret space, as large as it
fits, turning with slanted frets as barbed wire does."""

ROUND_SYMBOLS: frozenset[str] = frozenset({"bullet_hole", "yin_yang"})
"""Symbols one unit across whichever way they turn, their detail drawn for
the size they are cut at: no part thinner than ``SYMBOL_THINNEST``."""

SCYTHE_STYLES: frozenset[str] = frozenset({"scythe", "scythe_pair"})
"""The scythe, one at every marker fret or two at the double-marker ones."""

DRAWN_SYMBOLS: frozenset[str] = SCYTHE_STYLES | {"fist", "viking"}
"""Symbols that are a picture (``drawn_symbol``), drawn for the size they
are cut at too."""

SIZED_SYMBOLS: frozenset[str] = ROUND_SYMBOLS | DRAWN_SYMBOLS | CARD_STYLES
"""Symbols drawn for the size they are cut at, the round ones, the pictures
and the card suits (their stems): no part thinner than ``SYMBOL_THINNEST``."""

ROUND_SYMBOL_MARGIN = 1.05
"""How much thicker than ``SYMBOL_THINNEST`` a round symbol's least part
is drawn: its outline's straight chords and traced points stay clear."""

BULLET_HOLE_TURN = 137.5
"""Degrees each marker's bullet hole is turned on from the last, so no
two frets show the same cracks."""

BOARD_STYLES: frozenset[str] = frozenset(INLAY_STYLES) - {
    "barbed_wire",
    "barbed_wire_2",
    "dot",
    "mixed",
    *SYMBOL_STYLES,
}
"""Styles that span the board between two frets, one per fret, leaning
point by point with slanted frets."""

MIXED_CHOICES: tuple[str, ...] = (
    *(
        style
        for style in INLAY_STYLES
        if style not in {"runes", "card_suits", "viking", "mixed"}
    ),
    *VIKING_SYMBOLS,
    *RUNES,
)
"""What a ``mixed`` layout's marker fret can have: any other style's
marker, a Viking symbol or a rune, by name."""

DEFAULT_MIXED: tuple[str, ...] = ("dot",)
"""A ``mixed`` layout's markers when none are chosen: a dot at every
marker fret, to choose from."""

ImportedPiece = tuple[tuple[tuple[float, float], ...], ...]
"""One piece of an imported marker: its outline, then the wood left
standing inside it, each a closed ring of ``(x, y)`` points in mm: ``x``
along the neck from the middle of its fret space toward the bridge, ``y``
across from the centreline, as on a board whose bass edge is at -Y."""

ImportedMarker = tuple[ImportedPiece, ...]
"""A marker imported from a drawing: its pieces."""

IMPORTED_PREFIX = "imported_"
"""A ``mixed`` layout's name for an imported marker: ``imported_1`` is
``imported``'s first."""


def imported_name(number: int) -> str:
    """Return the ``mixed`` name of the ``number``-th imported marker."""
    return f"{IMPORTED_PREFIX}{number}"


def imported_number(name: str) -> int | None:
    """Return which imported marker a ``mixed`` name is (from 1), or
    ``None`` for any other marker."""
    number = name.removeprefix(IMPORTED_PREFIX)
    if number == name or not number.isdigit():
        return None
    return int(number)


TRAPEZOID_SHORT_SIDE = 0.55
"""A trapezoid's treble edge as a share of its bass edge."""

PARALLELOGRAM_LEAN = 0.35
"""How far a parallelogram's treble edge sits toward the nut, as a share
of its length."""

SPLIT_BLOCK_GAP = 1.5
"""The gap along a split block's diagonal, in mm."""

DEFAULT_CUSTOM_POINTS: tuple[tuple[float, float], ...] = (
    (0.2, -0.7),
    (0.8, -0.7),
    (0.8, 0.7),
    (0.2, 0.7),
)
"""A drawn marker before any is drawn: a block (see ``custom_points``)."""

CUSTOM_CLEARANCE = 1.0
"""Wood a drawn marker keeps from the fret slots either side of it and from
the board's edges, in mm."""

CUSTOM_ROUND_SAMPLES = 8
"""Points along each side of a drawn marker that meets a round corner."""

BARBED_WIRE_2_SPAN = 0.8
"""How much of the board's width a ``barbed_wire_2`` knot spans."""

BARBED_WIRE_2_FRET_CLEARANCE = 1.5
"""Wood a ``barbed_wire_2`` knot's barbs keep from the frets either side,
in mm: in a short fret space the knot is drawn smaller to keep it."""

SYMBOL_SPAN = 0.6
"""How much of the board's width a symbol spans across it, at most."""

SYMBOL_THINNEST = 1.1
"""The thinnest a symbol's stroke or arm may be drawn, in mm: the 1 mm
inlay cutter must get into it. A fret space that leaves less is
refused."""

IMPORTED_GROW_STEP = 0.05
"""An imported marker too thin for the cutter at a fret is grown in steps of
this all round, in mm, until it is not."""

GROWN_TOLERANCE = 0.005
"""How far a grown outline may stray from its own corners, in mm."""

IMPORTED_TIP = 2.0
"""How much of an imported marker's pointed tip may be too thin for the
cutter, in mm: a blade's point stays a point."""

LATIN_CROSS: tuple[tuple[float, float], ...] = (
    (0.0, -0.08),
    (0.22, -0.08),
    (0.22, -0.3),
    (0.38, -0.3),
    (0.38, -0.08),
    (1.0, -0.08),
    (1.0, 0.08),
    (0.38, 0.08),
    (0.38, 0.3),
    (0.22, 0.3),
    (0.22, 0.08),
    (0.0, 0.08),
)
"""A Latin cross, ``(along, across)`` for a cross one unit long: its long
arm from its head (``along`` 0) to its foot, the crossbar 0.6 wide a third
of the way down, the arms 0.16 wide. On the board it stands upright, its
long arm across the board and its head toward the bass edge."""

IRON_CROSS_TIP = 0.21
"""Half an iron cross's arm's width at its tip, for a cross one unit across."""

IRON_CROSS_WAIST = 0.09
"""Where an iron cross's arms meet, from its centre along each axis."""


@dataclass(frozen=True, slots=True)
class InlayMarker:
    """One marker outline at a single fretboard position.

    Args:
        fret_number: Fret the marker sits behind, counted from the nut.
        position: Longitudinal distance from the nut in millimetres.
        outline: Closed, non-self-intersecting polygon in board-plane
            coordinates (x = longitudinal, y = lateral from centerline).
        holes: The wood left standing inside it, each a closed polygon
            inside the outline (an ankh's loop): its pocket is cut round
            them and its piece cut out round them.
    """

    fret_number: int
    position: float
    outline: tuple[Point2D, ...]
    holes: tuple[tuple[Point2D, ...], ...] = ()


@dataclass(frozen=True, slots=True)
class InlayLayout:
    """Fret markers sized to a tapered fretboard surface.

    Each single-marker fret receives one marker centred on the fretboard.
    Each double-marker fret receives two shorter markers offset either
    side of the centerline, matching the traditional double-dot layout
    at the octave and double-octave — except in ``barbed_wire_2`` (one
    traced knot, ``BARBED_WIRE_2_SPAN`` of the board's width, smaller where
    the fret space is short) and the styles that span the board (blocks
    and the like, and a drawn ``custom`` shape), where every listed fret
    gets one, as on a Gibson.

    Args:
        fretboard_surface: Surface the markers are cut into. Its own
            nut-to-final-fret taper sizes each marker to the locally
            available width.
        depth: Pocket depth in millimetres, cut down from the playing
            surface centerline.
        single_marker_frets: Frets that receive one centered marker.
        double_marker_frets: Frets that receive two offset markers.
        style: One of ``INLAY_STYLES``.
        dot_diameter: Diameter of a ``dot`` marker.
        block_length_fraction: A ``block``'s length along the neck as a
            fraction of the fret spacing it sits in.
        block_edge_margin: Wood left between a ``block`` and each board
            edge.
        block_corner_radius: Corner rounding of the board-spanning shapes.
        bass_sign: Which side is the markers' bass edge (-1: -Y, +1: +Y),
            for the shapes that differ side to side; a rune stands with its
            top toward the bass edge (read from the front, the guitar
            played). The preset gives the strings' bass side
            (``Prototype001Parameters.bass_sign``), which turning the
            headstock round leaves as it is.
        custom_points: The ``custom`` marker's corners, straight lines
            between them (rounded by ``block_corner_radius``; curving
            through one marked ``"round"``, ``(along, across, "round")``),
            as ``(along, across)``: ``along`` 0 at the fret toward the nut and
            1 at the marker's own fret, ``across`` the share of the board's
            half-width there, toward the bass edge (-1 the treble edge, +1
            the bass edge). Each marker's fret space and the board's width
            along it scale the shape, so it is drawn once (on the first
            marker, in the web app's inlay editor) and fits every fret;
            empty for ``DEFAULT_CUSTOM_POINTS``.
        runes: The ``runes`` style's runes (``runes.RUNES`` names), one per
            marker fret from the nut, starting over when there are more
            frets; empty for ``DEFAULT_RUNES``.
        vikings: The ``viking`` style's symbols (``viking.VIKING_SYMBOLS``
            names), one per marker fret from the nut, as ``runes``; empty
            for ``DEFAULT_VIKINGS``.
        mixed: The ``mixed`` style's markers (``MIXED_CHOICES``: a style,
            a Viking symbol or a rune; or ``imported_1``, ``imported_2``...
            for ``imported``'s), one per marker fret from the nut, as
            ``runes``; empty for ``DEFAULT_MIXED``. Each fret's marker is
            made as its own style makes it there.
        imported: Markers imported from drawings, for ``mixed``. Each is
            set at its fret's middle as drawn, at the size drawn, and
            shrunk evenly about it where it would come within
            ``CUSTOM_CLEARANCE`` of a fret or the board's edge; where that
            (or the drawing) leaves it too thin for the inlay cutter, grown
            evenly all round until the cutter gets into all of it but its
            pointed tips (``IMPORTED_TIP``); turned half
            round (never mirrored) on a board whose bass edge is at +Y, as
            a rune is. The wood inside it keeps ``SYMBOL_THINNEST`` from its
            edge (``_hole_kept_clear``).

    Raises:
        FretboardGeometryError: If the depth cannot fit the fretboard
            thickness, a fret number falls outside the fretboard's fret
            range, or a fret is listed in both marker sets.
    """

    fretboard_surface: FretboardSurface
    depth: float
    single_marker_frets: tuple[int, ...] = (3, 5, 7, 9, 15, 17, 19, 21)
    double_marker_frets: tuple[int, ...] = (12, 24)
    style: InlayStyle = "barbed_wire"
    dot_diameter: float = 6.0
    block_length_fraction: float = 0.6
    block_edge_margin: float = 5.0
    block_corner_radius: float = 1.0
    bass_sign: float = -1.0
    custom_points: tuple[DrawnPoint, ...] = ()
    runes: tuple[str, ...] = ()
    vikings: tuple[str, ...] = ()
    mixed: tuple[str, ...] = ()
    imported: tuple[ImportedMarker, ...] = ()
    markers: tuple[InlayMarker, ...] = field(init=False)

    def __post_init__(self) -> None:
        """Validate parameters and build every marker outline."""
        self._validate()
        if self.style == "mixed":
            frets = sorted((*self.single_marker_frets, *self.double_marker_frets))
            mixed = [
                marker
                for index, fret_number in enumerate(frets)
                for marker in (
                    self._chosen(index, (fret_number,)).markers
                    if imported_number(self._mixed_name(index)) is None
                    else self._imported_markers(index, fret_number)
                )
            ]
            object.__setattr__(self, "markers", tuple(mixed))
            return

        fret_positions = {
            fret.number: fret.distance_from_nut
            for fret in FretCalculator.calculate(
                self.fretboard_surface.scale_length,
                self.fretboard_surface.fret_count,
                self.fretboard_surface.frets_per_octave,
            )
        }

        def midpoint(fret_number: int) -> float:
            previous = 0.0 if fret_number == 1 else fret_positions[fret_number - 1]
            return (previous + fret_positions[fret_number]) / 2.0

        half_width_at = self.fretboard_surface.half_width_at

        markers: list[InlayMarker] = []
        if self.style == "custom":
            for fret_number in sorted(
                (*self.single_marker_frets, *self.double_marker_frets)
            ):
                previous = 0.0 if fret_number == 1 else fret_positions[fret_number - 1]
                markers.append(
                    InlayMarker(
                        fret_number,
                        midpoint(fret_number),
                        self._custom_marker(
                            fret_number,
                            previous,
                            fret_positions[fret_number],
                            half_width_at,
                        ),
                    )
                )
        elif self.style in BOARD_STYLES:
            for fret_number in sorted(
                (*self.single_marker_frets, *self.double_marker_frets)
            ):
                previous = 0.0 if fret_number == 1 else fret_positions[fret_number - 1]
                spacing = fret_positions[fret_number] - previous
                position = midpoint(fret_number)
                half_length = spacing * self.block_length_fraction / 2.0
                front, back = position - half_length, position + half_length
                for vertices in _board_shape(
                    self.style,
                    front,
                    back,
                    half_width_at(front) - self.block_edge_margin,
                    half_width_at(back) - self.block_edge_margin,
                    self.bass_sign,
                ):
                    markers.append(
                        InlayMarker(
                            fret_number,
                            position,
                            rounded_polygon_points(
                                vertices,
                                [self.block_corner_radius] * len(vertices),
                                samples_per_corner=6,
                            ),
                        )
                    )
        elif self.style in SYMBOL_STYLES:
            frets = sorted((*self.single_marker_frets, *self.double_marker_frets))
            for index, fret_number in enumerate(frets):
                previous = 0.0 if fret_number == 1 else fret_positions[fret_number - 1]
                position = midpoint(fret_number)
                for outline, holes in self._symbol(
                    index,
                    fret_number,
                    position,
                    fret_positions[fret_number] - previous,
                    half_width_at(position),
                ):
                    markers.append(InlayMarker(fret_number, position, outline, holes))
        elif self.style == "barbed_wire_2":
            for fret_number in sorted(
                (*self.single_marker_frets, *self.double_marker_frets)
            ):
                previous = 0.0 if fret_number == 1 else fret_positions[fret_number - 1]
                position = midpoint(fret_number)
                half_span = _knot_half_span(
                    fret_number,
                    fret_positions[fret_number] - previous,
                    half_width_at(position),
                )
                markers.append(
                    InlayMarker(
                        fret_number,
                        position,
                        _knot_outline(position, half_span, self.bass_sign),
                    )
                )
        else:
            for fret_number in sorted(self.single_marker_frets):
                position = midpoint(fret_number)
                half_width = half_width_at(position)
                markers.append(
                    InlayMarker(
                        fret_number,
                        position,
                        self._marker(position, 0.0, half_width * 0.6),
                    )
                )
            for fret_number in sorted(self.double_marker_frets):
                position = midpoint(fret_number)
                half_width = half_width_at(position)
                offset = half_width * 0.55
                half_span = half_width * 0.22
                for sign in (-1.0, 1.0):
                    markers.append(
                        InlayMarker(
                            fret_number,
                            position,
                            self._marker(position, sign * offset, half_span),
                        )
                    )
        skew = self.fretboard_surface.skew
        if not skew.is_square:
            # Every marker follows the slanted or fanned frets around it:
            # a block leans point by point with them, barbed wire turns to
            # their angle at its centre, a dot moves onto their line.
            markers = [_slanted(marker, skew, self.style) for marker in markers]
        object.__setattr__(
            self,
            "markers",
            tuple(sorted(markers, key=lambda marker: marker.position)),
        )

    def symbol_shapes(
        self, index: int, tolerance: float | None = None, size: float | None = None
    ) -> tuple[tuple[Point2D, ...], ...]:
        """Return a symbol style's shapes in its own unit, for one marker.

        ``(along, across)`` about the symbol's centre for a symbol one unit
        across the board (``across`` toward the bass edge): the ``index``-th
        marker's rune (``runes``, starting over), turned upright with its top
        toward the bass edge and read from the front (its outline within
        ``tolerance`` of its height, ``runes.RUNE_TOLERANCE`` by default);
        a Latin cross, upright as a rune is, its head toward the bass edge;
        an iron cross; an ankh, upright as the cross; a bullet hole, turned
        ``BULLET_HOLE_TURN`` on for each marker; a yin and yang's light half
        and light dot, the dark half's head toward the bass edge; an X; a
        scythe, its blade toward the bass edge (two of a ``scythe_pair`` at a
        double-marker fret); a fist, its knuckles toward the bass edge; a card
        suit, its top toward the bass edge; the
        ``index``-th marker's Viking symbol
        (``vikings``, starting over), upright as a rune is: a picture's
        about the middle of its box (``drawn_symbol.drawn_box``), in its
        unit. The wood each
        leaves standing inside it: ``symbol_holes``.

        ``size`` is how many mm a symbol drawn for its size
        (``SIZED_SYMBOLS``) has to its unit where it is cut, its detail
        drawn for it; ``None`` for as designed.
        """
        if self.style in SIZED_SYMBOLS:
            return tuple(outline for outline, _ in self._sized_symbol(index, size))
        if self.style == "x_mark":
            return (x_mark(),)
        if self.style == "cross":
            # Its long arm across the board, one unit, its crossbar along
            # the neck; the head toward the bass edge (-Y on a right-handed
            # guitar), the top as the guitar is played.
            return (
                tuple(
                    Point2D(across, self.bass_sign * (0.5 - along))
                    for along, across in LATIN_CROSS
                ),
            )
        if self.style == "ankh":
            return (self._upright(ANKH_OUTLINE),)
        if self.style == "iron_cross":
            tip, waist = IRON_CROSS_TIP, IRON_CROSS_WAIST
            quarter = [(0.5, -tip), (0.5, tip), (waist, waist)]
            points = []
            for turn in range(4):
                # Each arm a quarter turn on, counter-clockwise.
                cosine, sine = (1, 0, -1, 0)[turn], (0, 1, 0, -1)[turn]
                points += [
                    Point2D(x * cosine - y * sine, x * sine + y * cosine)
                    for x, y in quarter
                ]
            return (tuple(points),)
        names = self.runes or DEFAULT_RUNES
        name = names[index % len(names)]
        rune = RUNES[name]
        tolerance = RUNE_TOLERANCE if tolerance is None else tolerance
        # Its box's height, round ends and all, is the unit. Read from
        # the front with the bass edge on top, the nut is on the right of
        # a right-handed guitar (its bass at -Y) and on the left of a
        # left-handed one: the rune is turned half round by the bass side,
        # never mirrored.
        height = 1.0 / (1.0 + RUNE_STROKE)
        return tuple(
            tuple(
                Point2D(
                    self.bass_sign * (p.x - rune.width / 2.0) * height,
                    self.bass_sign * (p.y - 0.5) * height,
                )
                for p in piece
            )
            for piece in rune_outlines(name, tolerance)
        )

    def symbol_holes(
        self, index: int = 0, size: float | None = None
    ) -> tuple[tuple[tuple[Point2D, ...], ...], ...]:
        """Return the wood each of a symbol's shapes leaves standing inside it.

        In its unit, as ``symbol_shapes`` places the symbol, one entry for
        each of its shapes: an ankh's hole, upright as the ankh; a bullet
        hole's own; a yin and yang's dark half with its dot (the ring round
        it holding it in), or the dot alone where there is no ring, and
        none in the light dot; a Viking symbol's, as large as it is drawn;
        none in the other symbols.
        """
        if self.style == "ankh":
            return ((self._upright(ANKH_HOLE),),)
        if self.style in SIZED_SYMBOLS:
            return tuple(holes for _, holes in self._sized_symbol(index, size))
        return tuple(() for _ in self.symbol_shapes(index))

    def _sized_symbol(
        self, index: int, size: float | None
    ) -> tuple[tuple[tuple[Point2D, ...], tuple[tuple[Point2D, ...], ...]], ...]:
        """Return a symbol drawn for its size: its pieces and their holes.

        In its unit, drawn for ``size`` mm to the unit (``None`` for as
        designed): no part under ``SYMBOL_THINNEST``, with
        ``ROUND_SYMBOL_MARGIN`` to spare.
        """
        least = 0.0 if size is None else SYMBOL_THINNEST * ROUND_SYMBOL_MARGIN / size
        if self.style == "bullet_hole":
            outline, hole = bullet_hole(min(least, BULLET_HOLE_LEAST))
            angle = math.radians(BULLET_HOLE_TURN * index)
            cosine, sine = math.cos(angle), math.sin(angle)

            def turned(points: tuple[Point2D, ...]) -> tuple[Point2D, ...]:
                return tuple(
                    Point2D(p.x * cosine - p.y * sine, p.x * sine + p.y * cosine)
                    for p in points
                )

            return ((turned(outline), (turned(hole),)),)
        # The dark half's head, a picture's top, toward the bass
        # edge: turned half round on the other hand, never mirrored.
        sign = self.bass_sign

        def placed(points: tuple[Point2D, ...]) -> tuple[Point2D, ...]:
            return tuple(Point2D(sign * p.x, sign * p.y) for p in points)

        if self.style in CARD_STYLES:
            suit = card_suit(self._suit(index), min(least, CARD_STEM_MOST))
            return ((placed(suit), ()),)
        drawn = (
            yin_yang(min(least, YIN_YANG_LEAST))
            if self.style == "yin_yang"
            else drawn_pieces(self._picture(index), min(least, DRAWN_LEAST))
        )
        return tuple(
            (placed(outline), tuple(placed(hole) for hole in holes))
            for outline, holes in drawn
        )

    def _mixed_name(self, index: int) -> str:
        """Return the ``index``-th marker's name in a ``mixed`` layout
        (``mixed``, starting over)."""
        names = self.mixed or DEFAULT_MIXED
        return names[index % len(names)]

    def _chosen(self, index: int, frets: Sequence[int]) -> InlayLayout:
        """Return the ``index``-th marker of a ``mixed`` layout (``mixed``,
        starting over) as a layout of its own style at ``frets``."""
        name = self._mixed_name(index)
        style = name
        if name in RUNES:
            style = "runes"
        elif name in VIKING_SYMBOLS:
            style = "viking"
        return replace(
            self,
            single_marker_frets=tuple(
                f for f in self.single_marker_frets if f in frets
            ),
            double_marker_frets=tuple(
                f for f in self.double_marker_frets if f in frets
            ),
            style=cast(InlayStyle, style),
            runes=(name,) if style == "runes" else (),
            vikings=(name,) if style == "viking" else (),
            mixed=(),
        )

    def _imported_markers(
        self, index: int, fret_number: int
    ) -> tuple[InlayMarker, ...]:
        """Return the ``index``-th marker of a ``mixed`` layout, an imported
        one, at its fret (see ``imported``): each piece a marker."""
        number = cast(int, imported_number(self._mixed_name(index)))
        pieces = tuple(
            tuple(tuple((x, y) for x, y in ring) for ring in piece)
            for piece in self.imported[number - 1]
        )
        return _imported_at(
            self.fretboard_surface, self.bass_sign, fret_number, number, pieces
        )

    @property
    def _span(self) -> float:
        """How much of the board's width a symbol spans, at most."""
        if self.style == "fist":
            return FIST_SPAN
        return SCYTHE_SPAN if self.style in SCYTHE_STYLES else SYMBOL_SPAN

    def _picture(self, index: int) -> DrawnSymbol:
        """Return the ``index``-th marker's picture: a scythe, two of a
        ``scythe_pair`` at a double-marker fret, a fist, or its Viking
        symbol (``vikings``, starting over)."""
        if self.style == "fist":
            return FIST
        if self.style == "scythe":
            return SCYTHE
        if self.style == "scythe_pair":
            frets = sorted((*self.single_marker_frets, *self.double_marker_frets))
            return SCYTHES if frets[index] in self.double_marker_frets else SCYTHE
        names = self.vikings or DEFAULT_VIKINGS
        return VIKING_SYMBOLS[names[index % len(names)]]

    def _suit(self, index: int) -> str:
        """Return the ``index``-th marker's card suit (``CARD_SUITS``): the
        style's own, or with ``card_suits`` the four in turn.

        The 1st fret's, where it has one, is the suit before the next
        marker's: the other frets' are the same with it and without.
        """
        if self.style in CARD_SUITS:
            return self.style
        first = FretCalculator.nearest_fret(1, self.fretboard_surface.frets_per_octave)
        if first in (*self.single_marker_frets, *self.double_marker_frets):
            index -= 1
        return CARD_SUITS[index % len(CARD_SUITS)]

    def _upright(self, points: Sequence[tuple[float, float]]) -> tuple[Point2D, ...]:
        """Return ``(along, across)`` points of a symbol one unit long
        stood upright as a Latin cross: its long axis across the board, its
        head (``along`` 0) toward the bass edge."""
        return tuple(
            Point2D(across, self.bass_sign * (0.5 - along)) for along, across in points
        )

    def _symbol(
        self,
        index: int,
        fret_number: int,
        position: float,
        spacing: float,
        half_width: float,
    ) -> list[tuple[tuple[Point2D, ...], tuple[tuple[Point2D, ...], ...]]]:
        """Return one symbol style marker's pieces, as large as they fit.

        At most ``SYMBOL_SPAN`` of the board's width across it (a scythe,
        long and thin, ``SCYTHE_SPAN``, a fist ``FIST_SPAN``), and
        ``CUSTOM_CLEARANCE`` from the frets either side; each piece with
        the wood it leaves standing inside it (``symbol_holes``). An
        ankh's loop narrows beside its hole: where it would be thinner
        than ``SYMBOL_THINNEST``, the hole is drawn smaller
        (``_hole_kept_clear``).

        Raises:
            FretboardGeometryError: If that leaves its thinnest part under
                ``SYMBOL_THINNEST``, or an ankh's hole narrower than that.
        """
        shapes = self.symbol_shapes(index)
        if self.style in ROUND_SYMBOLS:
            # One unit across however it turns, whatever its detail.
            along = across = 1.0
        elif self.style in DRAWN_SYMBOLS:
            # The box every drawing of it fits in.
            along, across = drawn_box(self._picture(index))
        else:
            along = max(abs(p.x) for shape in shapes for p in shape) * 2.0
            across = max(abs(p.y) for shape in shapes for p in shape) * 2.0
        scale = min(
            2.0 * half_width * self._span / across,
            (spacing - 2.0 * CUSTOM_CLEARANCE) / along,
        )
        # Its thinnest part, in its own unit: a rune's stroke, a Latin
        # cross's arm, an iron cross's waist, an ankh's stem and arms
        # (its loop is kept as thick by its hole, below), an X's stroke; a
        # round symbol's or a picture's detail and a card suit's stem drawn no
        # thinner than the cutter needs, as long as it fits.
        thinnest = {
            **dict.fromkeys(DRAWN_SYMBOLS, DRAWN_LEAST / ROUND_SYMBOL_MARGIN),
            **dict.fromkeys(CARD_STYLES, CARD_STEM_MOST / ROUND_SYMBOL_MARGIN),
            "runes": RUNE_STROKE / (1.0 + RUNE_STROKE),
            "cross": 0.16,
            "iron_cross": 2.0 * IRON_CROSS_WAIST,
            "ankh": ANKH_THINNEST,
            "bullet_hole": BULLET_HOLE_LEAST / ROUND_SYMBOL_MARGIN,
            "yin_yang": YIN_YANG_LEAST / ROUND_SYMBOL_MARGIN,
            "x_mark": X_MARK_STROKE,
        }[self.style]
        if scale * thinnest < SYMBOL_THINNEST:
            raise FretboardGeometryError(
                f"Fret {fret_number}'s space is too short for a {self.style} "
                f"marker: its thinnest part would be under {SYMBOL_THINNEST:g} mm "
                "for the inlay cutter."
            )
        size = scale if self.style in SIZED_SYMBOLS else None
        pieces = []
        for shape, shape_holes in zip(
            self.symbol_shapes(index, size=size),
            self.symbol_holes(index, size),
            strict=True,
        ):
            corners = [Point2D(position + p.x * scale, p.y * scale) for p in shape]
            holes = []
            for hole in shape_holes:
                points = [Point2D(position + p.x * scale, p.y * scale) for p in hole]
                if _signed_area(points) < 0.0:
                    points.reverse()
                kept = _hole_kept_clear(tuple(points), tuple(corners))
                if kept is None:
                    raise FretboardGeometryError(
                        f"Fret {fret_number}'s space is too short for a "
                        f"{self.style} marker: the wood round the hole in it "
                        f"would be under {SYMBOL_THINNEST:g} mm for the inlay "
                        "cutter."
                    )
                holes.append(kept)
            if _signed_area(corners) < 0.0:
                corners.reverse()
            # The crosses' corners rounded, as the blocks' are; the other
            # symbols' are round already.
            pieces.append(
                (
                    tuple(corners)
                    if self.style not in ("cross", "iron_cross")
                    else rounded_polygon_points(
                        corners,
                        [self.block_corner_radius] * len(corners),
                        samples_per_corner=6,
                    ),
                    tuple(holes),
                )
            )
        return pieces

    def _custom_marker(
        self,
        fret_number: int,
        front: float,
        back: float,
        half_width_at: Callable[[float], float],
    ) -> tuple[Point2D, ...]:
        """Return the drawn marker fitted to one fret space.

        Raises:
            FretboardGeometryError: If it reaches within
                ``CUSTOM_CLEARANCE`` of a fret slot or the board's edge.
        """
        # The shape as drawn (curving through its round corners), then
        # fitted to the fret space: its sharp corners rounded off.
        drawn, rounds = drawn_points(self.custom_points or DEFAULT_CUSTOM_POINTS, ROUND)
        sharp = {p for p, rounded in zip(drawn, rounds, strict=True) if not rounded}
        shape = drawn_polygon(drawn, rounds, CUSTOM_ROUND_SAMPLES)
        radii = [self.block_corner_radius if p in sharp else 0.0 for p in shape]
        corners = [
            Point2D(
                front + p.x * (back - front),
                self.bass_sign * p.y * half_width_at(front + p.x * (back - front)),
            )
            for p in shape
        ]
        if any(
            p.x - front < CUSTOM_CLEARANCE
            or back - p.x < CUSTOM_CLEARANCE
            or abs(p.y) > half_width_at(p.x) - CUSTOM_CLEARANCE
            for p in corners
        ):
            raise FretboardGeometryError(
                f"The drawn inlay at fret {fret_number} comes within "
                f"{CUSTOM_CLEARANCE:g} mm of a fret slot or the board's edge: "
                "draw it smaller in the inlay editor."
            )
        if _signed_area(corners) < 0.0:
            corners.reverse()
            radii.reverse()
        return rounded_polygon_points(corners, radii, samples_per_corner=6)

    def editable_points(self) -> tuple[DrawnPoint, ...]:
        """Return the first marker's shape as ``custom_points`` would hold it.

        The drawn shape itself (its round corners marked), or what this
        style makes at the first
        marker fret, its corners before rounding — barbed wire's, a dot as
        twelve points, the first of a split block's pieces — held inside
        ``custom_limits``, so an inlay editor can start from any style.
        """
        if self.style == "custom":
            return self.custom_points or DEFAULT_CUSTOM_POINTS
        frets = sorted((*self.single_marker_frets, *self.double_marker_frets))
        if not frets:
            return DEFAULT_CUSTOM_POINTS
        if self.style == "mixed" and imported_number(self._mixed_name(0)) is None:
            # The first marker's, held inside the limits of every fret.
            return self._chosen(0, frets).editable_points()
        fret_number = frets[0]
        positions = {
            fret.number: fret.distance_from_nut
            for fret in FretCalculator.calculate(
                self.fretboard_surface.scale_length,
                self.fretboard_surface.fret_count,
                self.fretboard_surface.frets_per_octave,
            )
        }
        surface = self.fretboard_surface

        half_width_at = surface.half_width_at

        front = 0.0 if fret_number == 1 else positions[fret_number - 1]
        back = positions[fret_number]
        middle = (front + back) / 2.0
        (low, high), across = custom_limits(surface, frets)
        if self.style == "mixed":
            # An imported marker: its first piece's outline.
            corners = list(self.markers[0].outline)
        elif self.style in BOARD_STYLES:
            half_length = (back - front) * self.block_length_fraction / 2.0
            start, end = middle - half_length, middle + half_length
            corners = _board_shape(
                self.style,
                start,
                end,
                half_width_at(start) - self.block_edge_margin,
                half_width_at(end) - self.block_edge_margin,
                self.bass_sign,
            )[0]
        elif self.style == "dot":
            corners = list(
                _dot_outline(middle, 0.0, self.dot_diameter / 2.0, samples=12)
            )
        elif self.style in SYMBOL_STYLES:
            # A picture at its plainest, in one piece.
            plainest = SYMBOL_THINNEST * ROUND_SYMBOL_MARGIN / DRAWN_LEAST
            shapes = self.symbol_shapes(
                0,
                RUNE_EDITOR_TOLERANCE,
                plainest if self.style in DRAWN_SYMBOLS | CARD_STYLES else None,
            )
            if self.style in CARD_STYLES:
                # Fewer handles: its curves are in fine steps.
                shapes = tuple(thinned_loop(s, DRAWN_TOLERANCE) for s in shapes)
            along = max(abs(p.x) for shape in shapes for p in shape) * 2.0
            wide = max(abs(p.y) for shape in shapes for p in shape) * 2.0
            scale = min(
                2.0 * half_width_at(middle) * self._span / wide,
                (back - front - 2.0 * CUSTOM_CLEARANCE) / along,
                # Whole within the limits a drawn shape keeps (not held in
                # point by point, which would bend it).
                (min(high - 0.5, 0.5 - low) * (back - front)) / (along / 2.0),
                across * half_width_at(middle) / (wide / 2.0),
            )
            corners = [Point2D(middle + p.x * scale, p.y * scale) for p in shapes[0]]
        elif self.style == "barbed_wire_2":
            corners = list(
                _knot_outline(
                    middle,
                    _knot_half_span(fret_number, back - front, half_width_at(middle)),
                    self.bass_sign,
                    BARBED_WIRE_2_EDITOR_OUTLINE,
                )
            )
        else:
            corners = list(
                _barbed_wire_outline(middle, 0.0, half_width_at(middle) * 0.6)
            )
        # Held where a drawn shape fits every marker (a parallelogram leans
        # out over its frets).
        return tuple(
            (
                min(high, max(low, round((p.x - front) / (back - front), 4))),
                min(
                    across,
                    max(-across, round(self.bass_sign * p.y / half_width_at(p.x), 4)),
                ),
            )
            for p in corners
        )

    def _marker(
        self, position: float, lateral_offset: float, half_span: float
    ) -> tuple[Point2D, ...]:
        """Return one barbed-wire or dot outline at a marker position."""
        if self.style == "dot":
            return _dot_outline(position, lateral_offset, self.dot_diameter / 2.0)
        return _barbed_wire_outline(position, lateral_offset, half_span)

    def _validate(self) -> None:
        """Reject an unsafe depth or an inconsistent marker-fret layout."""
        if self.style not in INLAY_STYLES:
            raise FretboardGeometryError(
                f"Unknown inlay style {self.style!r}; use one of "
                f"{', '.join(INLAY_STYLES)}."
            )
        if self.bass_sign not in (-1.0, 1.0):
            raise FretboardGeometryError("Inlay bass_sign must be -1 or +1.")
        if not math.isfinite(self.dot_diameter) or self.dot_diameter <= 0.0:
            raise FretboardGeometryError("Inlay dot diameter must be positive.")
        if self.dot_diameter >= self.fretboard_surface.nut_width:
            raise FretboardGeometryError("Inlay dots must fit inside the fretboard.")
        if not 0.0 < self.block_length_fraction <= 1.0:
            raise FretboardGeometryError(
                "Inlay block length fraction must lie in (0, 1]."
            )
        if (
            not math.isfinite(self.block_edge_margin)
            or self.block_edge_margin < 0.0
            or 2.0 * self.block_edge_margin >= self.fretboard_surface.nut_width
        ):
            raise FretboardGeometryError(
                "Inlay block edge margin must leave width for the block."
            )
        corner = self.block_corner_radius
        if not math.isfinite(corner) or corner < 0.0:
            raise FretboardGeometryError("Inlay block corner radius must be >= 0.")
        if self.style == "custom":
            _check_custom(self.custom_points or DEFAULT_CUSTOM_POINTS)
        unknown = [name for name in self.runes if name not in RUNES]
        if unknown:
            raise FretboardGeometryError(
                f"Unknown rune {unknown[0]!r}; use one of {', '.join(RUNES)}."
            )
        unknown = [name for name in self.vikings if name not in VIKING_SYMBOLS]
        if unknown:
            raise FretboardGeometryError(
                f"Unknown Viking symbol {unknown[0]!r}; use one of "
                f"{', '.join(VIKING_SYMBOLS)}."
            )
        unknown = [
            name
            for name in self.mixed
            if name not in MIXED_CHOICES and imported_number(name) is None
        ]
        if unknown:
            raise FretboardGeometryError(
                f"Unknown marker {unknown[0]!r}; use a style, a Viking symbol, "
                f"a rune or an imported marker: {', '.join(MIXED_CHOICES)}."
            )
        for name in self.mixed:
            number = imported_number(name)
            if number is not None and not 1 <= number <= len(self.imported):
                raise FretboardGeometryError(
                    f"There is no marker {name!r}: {len(self.imported)} imported."
                )
        for marker in self.imported:
            rings = [ring for piece in marker for ring in piece]
            if not marker or not all(piece for piece in marker):
                raise FretboardGeometryError(
                    "An imported marker needs at least one piece, with an outline."
                )
            if any(
                len(ring) < 3
                or any(
                    len(point) != 2 or not all(math.isfinite(v) for v in point)
                    for point in ring
                )
                for ring in rings
            ):
                raise FretboardGeometryError(
                    "An imported marker's outlines need three or more (x, y) "
                    "points each."
                )
        if not math.isfinite(self.depth) or self.depth <= 0.0:
            raise FretboardGeometryError(
                "Inlay depth must be a finite, positive number."
            )
        if self.depth >= self.fretboard_surface.center_thickness:
            raise FretboardGeometryError(
                "Inlay depth must leave material above the fretboard's flat underside."
            )
        overlap = set(self.single_marker_frets) & set(self.double_marker_frets)
        if overlap:
            raise FretboardGeometryError(
                f"Frets {sorted(overlap)} cannot use both marker styles."
            )
        fret_count = self.fretboard_surface.fret_count
        for fret_number in (*self.single_marker_frets, *self.double_marker_frets):
            if not 1 <= fret_number <= fret_count:
                raise FretboardGeometryError(
                    "Inlay marker frets must fall within the fretboard's "
                    f"1-{fret_count} fret range."
                )


def _dot_outline(
    position: float,
    lateral_offset: float,
    radius: float,
    samples: int = 24,
) -> tuple[Point2D, ...]:
    """Return a sampled circle centred on one marker position."""
    return tuple(
        Point2D(
            position + radius * math.cos(2.0 * math.pi * index / samples),
            lateral_offset + radius * math.sin(2.0 * math.pi * index / samples),
        )
        for index in range(samples)
    )


def _barbed_wire_outline(
    position: float,
    lateral_offset: float,
    half_span: float,
    wire_half_thickness: float = 0.7,
    barb_reach: float = 1.6,
    barb_half_width: float = 0.9,
    barb_count: int = 3,
) -> tuple[Point2D, ...]:
    """Return a closed barbed-wire silhouette centred on one marker.

    The outline is a thin ribbon running laterally across the fretboard
    (the "wire"), with diamond-shaped barbs at even intervals along its
    length that reach forward and backward along the neck. It is built
    directly as one simple polygon: the two long edges are traced in
    order (each dipping in and back out at every barb position) and
    joined by two short end caps, so the result is always closed and
    non-self-intersecting so long as neighbouring barbs do not overlap.

    Args:
        position: Longitudinal centre of the marker in millimetres.
        lateral_offset: Lateral centre of the marker in millimetres.
        half_span: Half the wire's lateral length in millimetres.
        wire_half_thickness: Half the ribbon's resting thickness.
        barb_reach: Extra longitudinal reach of each barb tip beyond the
            ribbon's flat edge.
        barb_half_width: Half the lateral footprint of one barb's base.
        barb_count: Number of barbs distributed along the wire.

    Returns:
        Marker outline points ordered as one closed polygon loop, in
        board-plane (longitudinal, lateral) coordinates.
    """
    margin = barb_half_width * 1.5
    reachable_half_span = max(0.0, half_span - margin)
    if barb_count <= 1 or reachable_half_span == 0.0:
        barb_positions = [0.0]
    else:
        step = 2.0 * reachable_half_span / (barb_count - 1)
        barb_positions = [
            -reachable_half_span + index * step for index in range(barb_count)
        ]

    def edge(sign: float) -> list[tuple[float, float]]:
        """Return one long ribbon edge, spiking outward at every barb."""
        points = [(-half_span, sign * wire_half_thickness)]
        for lateral in barb_positions:
            points.append((lateral - barb_half_width, sign * wire_half_thickness))
            points.append((lateral, sign * (wire_half_thickness + barb_reach)))
            points.append((lateral + barb_half_width, sign * wire_half_thickness))
        points.append((half_span, sign * wire_half_thickness))
        return points

    top_edge = edge(1.0)
    bottom_edge = list(reversed(edge(-1.0)))
    loop = (*top_edge, *bottom_edge)
    return tuple(
        Point2D(position + longitudinal, lateral_offset + lateral)
        for lateral, longitudinal in loop
    )


def _knot_half_span(fret_number: int, spacing: float, half_width: float) -> float:
    """Return a ``barbed_wire_2`` knot's half-length across the board.

    ``BARBED_WIRE_2_SPAN`` of the board's width, less where the knot's
    barbs would come within ``BARBED_WIRE_2_FRET_CLEARANCE`` of the frets.

    Raises:
        FretboardGeometryError: If the fret space is too short for any.
    """
    half_span = min(
        BARBED_WIRE_2_SPAN * half_width,
        (spacing / 2.0 - BARBED_WIRE_2_FRET_CLEARANCE) / BARBED_WIRE_2_ALONG,
    )
    if half_span <= 0.0:
        raise FretboardGeometryError(
            f"Fret {fret_number}'s space is too short for a barbed_wire_2 marker."
        )
    return half_span


def _knot_outline(
    position: float,
    half_span: float,
    bass_sign: float,
    outline: tuple[tuple[float, float], ...] = BARBED_WIRE_2_OUTLINE,
) -> tuple[Point2D, ...]:
    """Return the traced barbed-wire knot centred on one marker.

    The wire runs across the board, ``half_span`` either side of the
    centreline, its barbs reaching along the neck; the knot is drawn as
    traced on a right-handed board and mirrored on a left-handed one,
    counter-clockwise either way.

    Args:
        position: Longitudinal centre of the marker in millimetres.
        half_span: Half the wire's length across the board, in mm.
        bass_sign: Which side the bass strings are on (-1: -Y).
        outline: The traced outline (``BARBED_WIRE_2_OUTLINE``) or the
            editor's coarser one, in its own unit.

    Returns:
        Marker outline points ordered as one closed polygon loop, in
        board-plane (longitudinal, lateral) coordinates.
    """
    points = [
        Point2D(position + along * half_span, -bass_sign * across * half_span)
        for along, across in outline
    ]
    return tuple(points if bass_sign < 0.0 else reversed(points))


def _slanted(marker: InlayMarker, skew: FretSkew, style: str) -> InlayMarker:
    """Return a marker moved with slanted or fanned frets.

    A board-spanning shape (a block, a trapezoid...) leans every point
    with the frets there, so its front and back stay parallel to the frets
    either side. Barbed wire turns about its
    own centre to the frets' angle there, keeping its shape, and a
    symbol's pieces about the symbol's centre (a yin and yang's light dot
    stays in the dark half's head). A dot keeps
    its shape and moves by the lean at its centre, onto the line between
    the two frets. The wood left inside a marker moves with it.
    """
    outline = marker.outline
    move: Callable[[Point2D], Point2D]
    if style in BOARD_STYLES:

        def move(p: Point2D) -> Point2D:
            return Point2D(p.x + skew.at(p.x) * p.y, p.y)

    else:
        if style in SYMBOL_STYLES or style == "imported":
            # A symbol's pieces turn together, about its centre (an
            # imported marker's, its fret space's middle).
            centre_x, centre_y = marker.position, 0.0
        else:
            centre_x = sum(p.x for p in outline) / len(outline)
            centre_y = sum(p.y for p in outline) / len(outline)
        lean = skew.at(centre_x)
        moved_x = centre_x + lean * centre_y
        # Turn so the marker's across-the-board axis (0, 1) runs along the
        # fret direction (lean, 1); a dot only moves.
        angle = 0.0 if style == "dot" else -math.atan(lean)
        cosine, sine = math.cos(angle), math.sin(angle)

        def move(p: Point2D) -> Point2D:
            return Point2D(
                moved_x + (p.x - centre_x) * cosine - (p.y - centre_y) * sine,
                centre_y + (p.x - centre_x) * sine + (p.y - centre_y) * cosine,
            )

    return replace(
        marker,
        outline=tuple(move(p) for p in outline),
        holes=tuple(tuple(move(p) for p in hole) for hole in marker.holes),
    )


def _board_shape(
    style: str,
    front: float,
    back: float,
    front_half: float,
    back_half: float,
    bass_sign: float,
) -> list[list[Point2D]]:
    """Return the corners of one board-spanning marker's pieces.

    ``front``/``back`` bound it along the neck, ``front_half``/``back_half``
    are the board's half-width less the edge margin there; ``bass_sign``
    says which side is the bass side.
    """
    bass, treble = bass_sign, -bass_sign
    length = back - front
    block = [
        Point2D(front, treble * front_half),
        Point2D(back, treble * back_half),
        Point2D(back, bass * back_half),
        Point2D(front, bass * front_half),
    ]
    if style == "block":
        shapes = [block]
    elif style == "trapezoid":
        # Long at the bass edge, short at the treble edge.
        inset = length * (1.0 - TRAPEZOID_SHORT_SIDE) / 2.0
        shapes = [
            [
                Point2D(front + inset, treble * front_half),
                Point2D(back - inset, treble * back_half),
                Point2D(back, bass * back_half),
                Point2D(front, bass * front_half),
            ]
        ]
    elif style == "sharktooth":
        # Across the board at the bridge side, along the bass edge, its
        # point at the treble edge by the bridge-side fret.
        shapes = [
            [
                Point2D(back, treble * back_half),
                Point2D(back, bass * back_half),
                Point2D(front, bass * front_half),
            ]
        ]
    elif style == "parallelogram":
        # Half of it either way, the whole midway between the frets.
        lean = length * PARALLELOGRAM_LEAN / 2.0
        shapes = [
            [
                Point2D(front - lean, treble * front_half),
                Point2D(back - lean, treble * back_half),
                Point2D(back + lean, bass * back_half),
                Point2D(front + lean, bass * front_half),
            ]
        ]
    elif style == "diamond":
        middle = (front + back) / 2.0
        half = (front_half + back_half) / 2.0
        shapes = [
            [
                Point2D(front, 0.0),
                Point2D(middle, treble * half),
                Point2D(back, 0.0),
                Point2D(middle, bass * half),
            ]
        ]
    else:  # split_block
        # Split along the diagonal from the treble front corner to the
        # bass back corner, SPLIT_BLOCK_GAP apart.
        start, end = block[0], block[2]
        shapes = [
            _clip_beside(block, start, end, SPLIT_BLOCK_GAP / 2.0, side)
            for side in (1.0, -1.0)
        ]
    # Every outline counter-clockwise, as the rest of the layout's are.
    return [
        shape if _signed_area(shape) > 0.0 else list(reversed(shape))
        for shape in shapes
    ]


def _clip_beside(
    polygon: list[Point2D],
    start: Point2D,
    end: Point2D,
    gap: float,
    side: float,
) -> list[Point2D]:
    """Return the part of ``polygon`` more than ``gap`` to one ``side`` of a line."""
    dx, dy = end.x - start.x, end.y - start.y
    length = math.hypot(dx, dy)

    def distance(point: Point2D) -> float:
        return (
            side * ((point.x - start.x) * dy - (point.y - start.y) * dx) / length - gap
        )

    clipped: list[Point2D] = []
    for index, current in enumerate(polygon):
        following = polygon[(index + 1) % len(polygon)]
        here, there = distance(current), distance(following)
        if here >= 0.0:
            clipped.append(current)
        if (here >= 0.0) != (there >= 0.0):
            fraction = here / (here - there)
            clipped.append(
                Point2D(
                    current.x + (following.x - current.x) * fraction,
                    current.y + (following.y - current.y) * fraction,
                )
            )
    return clipped


HOLE_SHRINK_STEP = 0.025
"""How much smaller each try draws a hole that leaves too little round it,
as a share of its size."""

HOLE_SMALLEST = 0.5
"""The smallest a hole is drawn to leave enough round it, as a share of
its size: smaller, the marker is refused."""


@functools.lru_cache(maxsize=128)
def _imported_at(
    surface: FretboardSurface,
    bass_sign: float,
    fret_number: int,
    number: int,
    pieces: ImportedMarker,
) -> tuple[InlayMarker, ...]:
    """Return the ``number``-th imported marker at a fret, each of its
    ``pieces`` a marker (see ``InlayLayout.imported``).

    Kept, as the web app lays the same markers out again at every change.

    Raises:
        FretboardGeometryError: If the wood inside it would come within
            ``SYMBOL_THINNEST`` of its edge however small it is drawn, or
            it cannot be made thick enough for the inlay cutter without
            its pieces running into each other.
    """
    positions = {
        fret.number: fret.distance_from_nut
        for fret in FretCalculator.calculate(
            surface.scale_length,
            surface.fret_count,
            surface.frets_per_octave,
        )
    }
    front = 0.0 if fret_number == 1 else positions[fret_number - 1]
    back = positions[fret_number]
    middle = (front + back) / 2.0
    half_width_at = surface.half_width_at
    # As drawn on a board with its bass edge at -Y; half round on one
    # with it at +Y.
    turn = -bass_sign

    def placed(ring: tuple[tuple[float, float], ...], scale: float) -> list[Point2D]:
        return [Point2D(middle + turn * x * scale, turn * y * scale) for x, y in ring]

    def fits(scale: float, clearance: float) -> bool:
        return all(
            p.x - front >= clearance
            and back - p.x >= clearance
            and abs(p.y) <= half_width_at(p.x) - clearance
            for piece in pieces
            for p in placed(piece[0], scale)
        )

    # As drawn where it fits, else as large as it fits; and no thicker
    # than drawn where the cutter gets into all of it, else grown
    # evenly all round, a step at a time, until it does (a stroke
    # drawn for a wide fret space is too thin shrunk into a short one).
    for step in range(round(SYMBOL_THINNEST / 2.0 / IMPORTED_GROW_STEP) + 2):
        grow = step * IMPORTED_GROW_STEP
        scale = 1.0
        if not fits(scale, CUSTOM_CLEARANCE + grow):
            # Halving the gap down to a micrometre or so.
            low, high = 0.0, 1.0
            for _ in range(40):
                scale = (low + high) / 2.0
                low, high = (
                    (scale, high)
                    if fits(scale, CUSTOM_CLEARANCE + grow)
                    else (low, scale)
                )
            scale = low
        outlines = [_grown(placed(piece[0], scale), grow) for piece in pieces]
        if all(
            cutter_reaches(outline, SYMBOL_THINNEST / 2.0, IMPORTED_TIP)
            for outline in outlines
        ):
            break
    else:
        raise FretboardGeometryError(
            f"Fret {fret_number}'s space is too short for imported marker "
            f"{number}: the inlay cutter would not get into all of it."
        )
    markers = []
    for piece, outline in zip(pieces, outlines, strict=True):
        holes = []
        for ring in piece[1:]:
            hole = placed(ring, scale)
            if _signed_area(hole) < 0.0:
                hole.reverse()
            kept = _hole_kept_clear(tuple(hole), outline)
            if kept is None:
                raise FretboardGeometryError(
                    f"Fret {fret_number}'s space is too short for imported "
                    f"marker {number}: the wood inside it would come within "
                    f"{SYMBOL_THINNEST:g} mm of its edge for the inlay cutter."
                )
            holes.append(kept)
        markers.append(InlayMarker(fret_number, middle, outline, tuple(holes)))
    if grow > 0.0 and any(
        point_in_polygon(p, other.outline)
        and not any(point_in_polygon(p, hole) for hole in other.holes)
        for marker in markers
        for other in markers
        if other is not marker
        for p in marker.outline
    ):
        raise FretboardGeometryError(
            f"Imported marker {number}'s pieces are too close together at fret "
            f"{fret_number}: drawn thick enough for the inlay cutter there, "
            "they would run into each other."
        )
    if surface.skew.is_square:
        return tuple(markers)
    return tuple(_slanted(marker, surface.skew, "imported") for marker in markers)


def _grown(outline: list[Point2D], grow: float) -> tuple[Point2D, ...]:
    """Return a closed outline, counter-clockwise, grown by ``grow`` all
    round."""
    points = tuple(outline if _signed_area(outline) > 0.0 else outline[::-1])
    if grow == 0.0:
        return points
    return thinned_loop(
        offset_polygon(
            points, grow, inward=False, arc_spacing=grow / 4.0, sample_spacing=0.25
        ),
        GROWN_TOLERANCE,
    )


def _hole_kept_clear(
    hole: tuple[Point2D, ...], outline: tuple[Point2D, ...]
) -> tuple[Point2D, ...] | None:
    """Return a hole drawn small enough to leave the cutter room round it.

    The hole as it is if every point of it is ``SYMBOL_THINNEST`` from the
    outline, else scaled about its centre in ``HOLE_SHRINK_STEP`` steps
    until it is (an ankh's loop thickening where it narrows beside its
    hole), as long as the hole stays ``SYMBOL_THINNEST`` wide; ``None``
    when no such hole is left.
    """
    centre_x = sum(p.x for p in hole) / len(hole)
    centre_y = sum(p.y for p in hole) / len(hole)
    edges = list(zip(outline, (*outline[1:], outline[0]), strict=True))
    share = 1.0
    while share >= HOLE_SMALLEST - 1e-9:
        scaled = tuple(
            Point2D(
                centre_x + (p.x - centre_x) * share,
                centre_y + (p.y - centre_y) * share,
            )
            for p in hole
        )
        if (
            min(
                max(p.x for p in scaled) - min(p.x for p in scaled),
                max(p.y for p in scaled) - min(p.y for p in scaled),
            )
            < SYMBOL_THINNEST
        ):
            return None
        if all(
            _segment_distance(p, a, b) >= SYMBOL_THINNEST
            for p in scaled
            for a, b in edges
        ):
            return scaled
        share -= HOLE_SHRINK_STEP
    return None


def _segment_distance(point: Point2D, a: Point2D, b: Point2D) -> float:
    """Return ``point``'s distance from the segment ``a``-``b``."""
    dx, dy = b.x - a.x, b.y - a.y
    length = dx * dx + dy * dy
    t = 0.0 if length == 0.0 else ((point.x - a.x) * dx + (point.y - a.y) * dy) / length
    t = min(1.0, max(0.0, t))
    return math.hypot(point.x - (a.x + t * dx), point.y - (a.y + t * dy))


def _signed_area(points: list[Point2D]) -> float:
    """Return a polygon's signed area (positive counter-clockwise)."""
    return 0.5 * sum(
        a.x * b.y - b.x * a.y for a, b in zip(points, points[1:] + points[:1])
    )


def custom_limits(
    surface: FretboardSurface, marker_frets: Sequence[int]
) -> tuple[tuple[float, float], float]:
    """Return where a drawn marker's corners fit every marker.

    ``((low, high), across)``: ``along`` from ``low`` to ``high`` keeps
    ``CUSTOM_CLEARANCE`` from the frets in the shortest of the markers'
    fret spaces, ``across`` within ``±across`` keeps it from the edges
    where the board is narrowest (the first marker's fret toward the nut);
    rounded inward to the four decimals an inlay editor writes.

    Raises:
        FretboardGeometryError: For no marker fret, or one off the board.
    """
    if not marker_frets:
        raise FretboardGeometryError("No fret has a marker.")
    positions = {
        fret.number: fret.distance_from_nut
        for fret in FretCalculator.calculate(
            surface.scale_length, surface.fret_count, surface.frets_per_octave
        )
    }
    if not all(1 <= fret <= surface.fret_count for fret in marker_frets):
        raise FretboardGeometryError("A marker fret lies off the fretboard.")
    shortest = min(
        positions[fret] - (0.0 if fret == 1 else positions[fret - 1])
        for fret in marker_frets
    )
    first = min(marker_frets)
    front = 0.0 if first == 1 else positions[first - 1]
    half = surface.half_width_at(front)
    margin = CUSTOM_CLEARANCE / shortest
    return (
        (math.ceil(margin * 1e4) / 1e4, math.floor((1.0 - margin) * 1e4) / 1e4),
        math.floor((1.0 - CUSTOM_CLEARANCE / half) * 1e4) / 1e4,
    )


def _check_custom(points: tuple[DrawnPoint, ...]) -> None:
    """Refuse a drawn marker that cannot be cut: too few points, numbers
    outside its fret space or the board, or sides that cross."""
    if len(points) < 3:
        raise FretboardGeometryError("A drawn inlay needs at least three points.")
    outside = FretboardGeometryError(
        "A drawn inlay's points must lie between its frets (along 0 to 1) "
        'and inside the board (across -1 to 1), each two numbers (or two and "round").'
    )
    try:
        corners, _ = drawn_points(points, ROUND)
    except GeometryException as error:
        raise outside from error
    if not all(0.0 < p.x < 1.0 and -1.0 < p.y < 1.0 for p in corners):
        raise outside
    count = len(corners)

    def turn(a: Point2D, b: Point2D, c: Point2D) -> float:
        return (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x)

    for i in range(count):
        a, b = corners[i], corners[(i + 1) % count]
        for j in range(i + 2, count):
            if i == 0 and j == count - 1:
                continue  # the side that closes the loop meets the first
            c, d = corners[j], corners[(j + 1) % count]
            if (turn(a, b, c) > 0.0) != (turn(a, b, d) > 0.0) and (
                turn(c, d, a) > 0.0
            ) != (turn(c, d, b) > 0.0):
                raise FretboardGeometryError("A drawn inlay's sides must not cross.")
