"""A top-mounted Floyd Rose locking nut and the shelf it stands on.

The nut's front face stands on the nut line (where the scale is measured
from, the strings breaking over its front edge) and it reaches ``depth``
back toward the headstock. Floyd Rose sets the nut's top a little above
the frets' tops, so the shelf under it sits ``height`` minus that much
below them. With a 6 mm fretboard and 1.2 mm frets, the shallow R2 nut's
shelf is about 1.7 mm above the fretboard's glue face: the fretboard runs
on under the nut and is milled down to it there. The deep R3 nut's shelf
comes out below ``MIN_BOARD_SHELF``, too thin to leave of the fretboard,
so the board ends at the nut line as usual and the nut stands on the
neck's own seat on a shim (Floyd Rose packs shims with its nuts).

Either way the flat seat on the neck runs ``seat_length`` behind the nut
line before the headstock face starts, and two screws (three on the
eight-string nut) hold the nut down from the top, spread over
``screw_spacing`` across the neck, half the nut's depth behind the nut
line.

A Fender (Telecaster) style nut is placed the same way without screws
(``LockingNut.slotted``): the fretboard runs on past the nut line and a
slot as wide as the nut is milled into it there, the nut glued in. Behind
the slot the board carries on at its full height for ``lip``, then slopes
down to the glue face over ``taper``, where it ends.

With a zero fret the slot sits ``set_back`` behind the nut line: a fret
stands on the nut line itself (the scale starts there), and the nut
behind it only guides the strings, a little lower than the fret. A
locking nut goes behind a zero fret the same way: its front face
``set_back`` behind the nut line, its top ``ZERO_FRET_NUT_DROP`` below
the frets' tops so the strings break over the zero fret and the nut only
clamps them; the board runs on at full height under the zero fret, then
down to the nut's shelf. At least ``MIN_ZERO_FRET_WOOD`` of board stays
between the zero fret's slot and the nut (``MIN_ZERO_FRET_WOOD_LOCKING``
before a locking one), so the fret can be pressed in.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Literal

from ..exceptions import NeckGeometryError
from ..primitives import Point2D

NUT_ABOVE_FRETS = 0.38
"""How far the nut's top stands above the frets' tops, in mm (Floyd
Rose's 0.215 in shelf under its 0.230 in R2 nut)."""

MIN_BOARD_SHELF = 1.0
"""The thinnest fretboard left under the nut, in mm; a lower shelf puts
the nut on the neck's seat with a shim instead."""

SEAT_MARGIN = 1.0
"""Flat seat left behind the nut's back face, in mm."""

ZERO_FRET_NUT_DROP = 0.25
"""How far a locking nut behind a zero fret stands below the frets' tops,
in mm: the strings break over the zero fret."""

MIN_ZERO_FRET_WOOD = 3.0
"""The least full-height board behind a zero fret's slot, in mm: what the
fret's tang is pressed in against, before the nut's slot."""

MIN_ZERO_FRET_WOOD_LOCKING = 5.0
"""The same before a locking nut, in mm, whose shelf is milled down almost
through the board."""


@dataclass(frozen=True, slots=True)
class LockingNutSpec:
    """One locking nut's size.

    Args:
        name: Its label.
        width: Across the neck, in mm.
        height: From its base to its top, in mm.
        depth: Along the neck, front face to back face, in mm.
        screw_spacing: Between its outer mounting screws, across the neck.
        kind: ``"locking"`` for a screwed-down locking nut, ``"slot"`` for
            a glued nut in a slot at the fretboard's end (no screws).
        seat_margin: Flat seat left behind the nut's back face, in mm.
        lip: A slotted nut's full-height board behind the slot, in mm.
        taper: The board's slope down to the glue face behind the lip.
        set_back: How far behind the nut line the nut's front face (a
            slotted nut's slot) starts, in mm: 0, or behind a zero fret on
            the nut line half its slot and the wood between them.
        screw_count: Its mounting screws, spread evenly over
            ``screw_spacing`` (two, or three on the eight-string nut).
    """

    name: str
    width: float
    height: float
    depth: float
    screw_spacing: float
    kind: Literal["locking", "slot"] = "locking"
    seat_margin: float = SEAT_MARGIN
    lip: float = 0.0
    taper: float = 0.0
    set_back: float = 0.0
    screw_count: int = 2


LOCKING_NUT_SPECS: dict[str, LockingNutSpec] = {
    "r2": LockingNutSpec("Floyd Rose R2", 41.3, 5.85, 15.0, 13.59),
    "r3": LockingNutSpec("Floyd Rose R3", 42.85, 7.10, 15.0, 13.59),
    "r7": LockingNutSpec("Floyd Rose 7-string", 47.6, 6.30, 15.5, 18.6),
    "r8": LockingNutSpec("Floyd Rose 8-string", 53.8, 6.30, 15.7, 26.6, screw_count=3),
}
"""The Floyd Rose Original nuts: R2 (1-5/8 in, the six-string default) and
R3 (1-11/16 in); the seven-string nut (1.875 in, 6.30 mm high at the D
string on Floyd Rose's nut chart, 15.5 mm deep) and the eight-string
FRT8's (53.8 x 15.7 mm on its dimension sheet, held by three screws
13.3 mm apart). Floyd Rose lists no height for the eight-string nut (it
takes the seven-string's) and draws no screws for the seven-string one,
whose two are taken between its clamping pads — they are drilled
through the nut's own holes either way."""


@dataclass(frozen=True, slots=True)
class LockingNut:
    """A locking nut placed on the neck.

    Args:
        spec: The nut's size.
        lean: The nut line's slope, dx/dy (0 for a square nut).
        neck_width: The neck's width at the nut, in mm.
        shelf_height: The shelf under the nut above the fretboard's glue
            face, in mm.
        screw_diameter: The mounting screws' pilot holes, in mm.
        screw_depth: How deep the pilot holes reach below the glue face.

    Raises:
        NeckGeometryError: For a nut wider than the neck, a shelf below
            the glue face, or screw sizes that are not positive.
    """

    spec: LockingNutSpec
    lean: float
    neck_width: float
    shelf_height: float
    screw_diameter: float
    screw_depth: float

    def __post_init__(self) -> None:
        if self.spec.kind == "slot":
            if not math.isfinite(self.spec.depth) or self.spec.depth <= 0.0:
                raise NeckGeometryError("nut_thickness must be finite and positive.")
            for name, value in (
                ("nut_slot_lip", self.spec.lip),
                ("nut_slot_taper", self.spec.taper),
                ("set_back", self.spec.set_back),
            ):
                if not math.isfinite(value) or value < 0.0:
                    raise NeckGeometryError(f"{name} must be finite and non-negative.")
            if not math.isfinite(self.shelf_height) or (
                self.shelf_height < MIN_BOARD_SHELF - 1e-9
            ):
                raise NeckGeometryError(
                    f"The nut's slot must leave at least {MIN_BOARD_SHELF:g} mm of "
                    "fretboard under the nut; make nut_slot_depth shallower."
                )
            return
        if self.spec.width > self.neck_width + 1e-9:
            raise NeckGeometryError(
                f"The {self.spec.name} locking nut is {self.spec.width:g} mm "
                f"wide; nut_width must be at least that ({self.neck_width:g} mm)."
            )
        if not math.isfinite(self.shelf_height) or self.shelf_height < 0.0:
            raise NeckGeometryError(
                f"The {self.spec.name} locking nut would need its shelf "
                f"{-self.shelf_height:.2f} mm below the fretboard's glue face; "
                "use a thicker fretboard, taller frets or a shallower nut."
            )
        for name, value in (
            ("screw_diameter", self.screw_diameter),
            ("screw_depth", self.screw_depth),
        ):
            if not math.isfinite(value) or value <= 0.0:
                raise NeckGeometryError(
                    f"Locking nut {name} must be finite and positive."
                )

    @classmethod
    def placed(
        cls,
        spec: LockingNutSpec,
        *,
        lean: float,
        neck_width: float,
        fretboard_thickness: float,
        fret_height: float,
        screw_diameter: float,
        screw_depth: float,
        set_back: float = 0.0,
    ) -> LockingNut:
        """Return the nut with its shelf set from the board and the frets.

        ``set_back`` puts it behind a zero fret on the nut line, that far
        back and ``ZERO_FRET_NUT_DROP`` below the frets' tops.

        Raises:
            NeckGeometryError: For a negative ``set_back``, or one whose nut
                would not stand on the fretboard (the board must run on
                under the zero fret).
        """
        if not math.isfinite(set_back) or set_back < 0.0:
            raise NeckGeometryError("set_back must be finite and non-negative.")
        top = (
            spec.height + ZERO_FRET_NUT_DROP
            if set_back > 0.0
            else spec.height - NUT_ABOVE_FRETS
        )
        shelf = fretboard_thickness + fret_height - top
        nut = cls(
            replace(spec, set_back=set_back) if set_back > 0.0 else spec,
            lean,
            neck_width,
            shelf,
            screw_diameter,
            screw_depth,
        )
        if set_back > 0.0 and not nut.on_fretboard:
            raise NeckGeometryError(
                f"Behind a zero fret the {spec.name} locking nut's shelf would "
                f"leave {max(shelf, 0.0):.2f} mm of fretboard, under "
                f"{MIN_BOARD_SHELF:g} mm: use a thicker fretboard or taller "
                "frets, or no locking nut (locking_nut none)."
            )
        return nut

    @classmethod
    def slotted(
        cls,
        *,
        thickness: float,
        slot_depth: float,
        lean: float,
        neck_width: float,
        fretboard_thickness: float,
        lip: float = 0.0,
        taper: float = 0.0,
        set_back: float = 0.0,
    ) -> LockingNut:
        """Return a Fender style nut glued in a slot near the board's end.

        The slot is ``thickness`` wide, ``set_back`` behind the nut line
        (behind a zero fret; else right on it), ``slot_depth`` below the
        board's crown; behind it the board runs on ``lip`` at full height,
        then slopes to the glue face over ``taper``.
        """
        spec = LockingNutSpec(
            "Slotted",
            neck_width,
            slot_depth,
            thickness,
            0.0,
            kind="slot",
            seat_margin=lip + taper,
            lip=lip,
            taper=taper,
            set_back=set_back,
        )
        return cls(spec, lean, neck_width, fretboard_thickness - slot_depth, 0.0, 0.0)

    @property
    def is_locking(self) -> bool:
        """Whether this is a screwed-down locking nut (not a slotted one)."""
        return self.spec.kind == "locking"

    @property
    def zero_fret(self) -> bool:
        """Whether a zero fret stands on the nut line, the nut behind it."""
        return self.spec.set_back > 0.0

    @property
    def front(self) -> float:
        """Return the nut's front face along X: the nut line, or behind a zero fret."""
        return -self.spec.set_back

    @property
    def on_fretboard(self) -> bool:
        """Whether the fretboard runs on under the nut as its shelf."""
        return self.shelf_height >= MIN_BOARD_SHELF - 1e-9

    @property
    def shim(self) -> float:
        """The shim under a nut on the neck's seat, in mm (0 on the board)."""
        return 0.0 if self.on_fretboard else self.shelf_height

    @property
    def seat_length(self) -> float:
        """How far the flat seat runs behind the nut line, in mm.

        A board that runs on under the nut reaches as far.
        """
        return self.spec.set_back + self.spec.depth + self.spec.seat_margin

    @property
    def board_height(self) -> float:
        """A slotted nut's board crown above the glue face, in mm."""
        return self.shelf_height + self.spec.height

    def slot_outline(self, reach: float = 0.0) -> tuple[Point2D, ...]:
        """Return the slot (or a locking nut's shelf) in plan.

        From the nut line back the nut's depth (a locking nut: the whole
        seat), reaching ``reach`` past the neck's sides.
        """
        half = self.neck_width / 2.0 + reach
        length = (
            self.spec.depth
            if not self.is_locking
            else self.spec.depth + self.spec.seat_margin
        )
        front = self.front
        return tuple(
            Point2D(self.lean * y + dx, y)
            for dx, y in (
                (front, -half),
                (front, half),
                (front - length, half),
                (front - length, -half),
            )
        )

    def seat_outline(self) -> tuple[Point2D, ...]:
        """Return the seat in plan: the neck's width, along the nut line."""
        half = self.neck_width / 2.0
        return tuple(
            Point2D(self.lean * y + dx, y)
            for dx, y in (
                (0.0, -half),
                (0.0, half),
                (-self.seat_length, half),
                (-self.seat_length, -half),
            )
        )

    def screw_centres(self) -> tuple[Point2D, ...]:
        """Return the mounting screws' centres (none for a slotted nut)."""
        if not self.is_locking:
            return ()
        half = self.spec.screw_spacing / 2.0
        back = self.spec.set_back + self.spec.depth / 2.0
        count = max(2, self.spec.screw_count)
        ys = [-half + index * 2.0 * half / (count - 1) for index in range(count)]
        return tuple(Point2D(self.lean * y - back, y) for y in ys)
