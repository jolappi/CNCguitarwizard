# Fretboard Outline Geometry

`Fretboard` creates a tapered four-edge outline from a centerline, a scale
length, and widths at the nut and bridge. All dimensions are millimetres.

The centerline direction is normalized to `(dx, dy)`. Its left-facing
perpendicular is `(-dy, dx)`. At each end of the fretboard, half the local
width is added to and subtracted from the center point along that perpendicular:

```text
left  = center + perpendicular * width / 2
right = center - perpendicular * width / 2
```

The resulting `nut_line`, `bridge_line`, `left_edge`, and `right_edge` form
the `outline` tuple. No scaling transform or additional outline type is added.

The nut's two corners are symmetrically rounded with an 8 mm radius by
default. The radius starts from the nut end and is rendered as two SVG circular
arc segments. It can be overridden with `nut_corner_radius` when constructing
a `Fretboard`.

```python
from cncguitarwizard.geometry.fretboard import Fretboard
from cncguitarwizard.geometry.neck import Centerline

fretboard = Fretboard(
    scale_length=609.6,
    nut_width=42.0,
    bridge_width=63.0,
    centerline=Centerline(609.6),
    nut_corner_radius=8.0,
)

assert fretboard.nut_line.length == 42.0
assert fretboard.bridge_line.length == 63.0
assert len(fretboard.outline) == 4
```

## Binding

`Prototype001Parameters.fretboard_binding_width` (0 = none, at most
`MAX_FRETBOARD_BINDING`, 3 mm) binds the fretboard's two long edges. The
board itself — its `FretboardSurface` and `Fretboard`, so its outline,
radius, slots and inlays — is built that much narrower each side, and
strips that thick are glued on, so board and binding together keep
`nut_width` and `final_fret_width`; the neck under them keeps those
widths too. The fret slots run out through the narrowed board's edges as
usual, and each fret's tang is nipped back over the binding before it is
pressed in. `Fretboard_outline.nc` and `Fretboard_slots.nc` say so in
their notes. In the FreeCAD model the strips are their own object,
`FretboardBinding`: two solids from the nut to the board's end, as tall
as the board's edge, outside it.

## One piece with the neck

`Prototype001Parameters.fretboard_one_piece` makes a one-piece (maple)
neck: no fretboard of its own, the board cut from the neck's own wood. The
board's geometry is the same — its `FretboardSurface`, outline, radius,
fret slots and markers stand just where a glued board's would, on the
neck's glue face, so the nut and everything over the board are unchanged
— only it is one piece with the neck: FreeCAD fuses the finished board
into the neck (`Neck (one piece with its fretboard)`, no `Fretboard`
object or part), the previews draw it in the neck's wood, and it is
machined into the neck's own blank (see
[Neck and fretboard G-code](../cam/02_neck_and_fretboard_gcode.md#one-piece-neck)).
The neck's top is then its playing surface, so the truss rod always goes
in from the back, under a walnut strip
(`Prototype001Parameters.truss_rod_from_back`, whatever `truss_rod_install`
says; see [Truss rod](08_truss_rod.md#vintage-rod-laid-in-from-the-back)),
with what that rod asks: a flat headstock and a bolt-on or set neck
(adjusted at the headstock it is a 1970s bullet rod). A one-piece neck has no board of its own to bind
(`fretboard_binding_width` must be 0) and no glue face to lay carbon rods
into (`neck_carbon_rods` off); the web form hides those settings and
`truss_rod_install` while it is on.

## Position markers

`InlayLayout` (`Prototype001Parameters.inlay_style`, `inlay_depth` 2 mm)
places the markers as flat-bottomed pockets in the playing surface, in
one of `INLAY_STYLES`:

| Style | Markers |
| --- | --- |
| `barbed_wire` (default) | A barbed-wire ribbon across the board; two at the double-marker frets (12, 24) |
| `barbed_wire_2` | A knot of barbed wire across the board — two twisted strands, three coils, four barbs — traced from the builder's drawing as one piece (`BARBED_WIRE_2_OUTLINE`, see below); one at every marker fret, 12 and 24 too |
| `dot` | Round dots (`inlay_dot_diameter`, 6 mm); two at 12 and 24 |
| `block` | Gibson blocks |
| `trapezoid` | Les Paul trapezoids: long at the bass edge, the treble edge `TRAPEZOID_SHORT_SIDE` (55 %) of it |
| `sharktooth` | Jackson sharktooth: a triangle across the board at its bridge-side end and along the bass edge, its point at the treble edge |
| `parallelogram` | Leaning blocks midway between the frets, the treble edge `PARALLELOGRAM_LEAN` (35 % of the length) toward the nut |
| `diamond` | A diamond, its points on the centreline and at the edges' margin |
| `split_block` | Gibson split blocks: a block split along its diagonal (treble front corner to bass back corner) into two pieces `SPLIT_BLOCK_GAP` (1.5 mm) apart |
| `runes` | A rune of the Elder Futhark at every marker fret, chosen for each (`inlay_runes`) — see below |
| `cross` | Latin crosses, upright as the guitar is played (as a rune stands): the long arm across the board, its head toward the bass edge |
| `iron_cross` | Iron crosses (cross pattée): four arms flaring from a narrow waist |
| `ankh` | Ankhs traced from a photograph of a cast one, upright as the crosses: the loop toward the bass edge, the stem across the board — one piece, the wood inside its loop left standing (see below) |
| `bullet_hole` | Bullet holes: lightning cracks round a hole of wood, turned on at every fret — see below |
| `yin_yang` | Yin and yang: the light half and a light dot inlaid, the board's wood the dark half, a ring round it where there is room — see below |
| `x_mark` | X marks the spot: two strokes crossing corner to corner, one piece |
| `scythe` | The reaper's scythe, its blade toward the bass edge, one at every marker fret — see Scythes below |
| `scythe_pair` | The same, two at the double-marker frets, the second turned half round |
| `fist` | A raised fist in a spiked wristband, its knuckles toward the bass edge — see Fists below |
| `card_suits` | The playing cards' spade, heart, diamond and club in turn, upright — see Playing cards below |
| `card_spade`, `card_heart`, `card_diamond`, `card_club` | That suit alone, one at every marker fret |
| `viking` | A Viking symbol at every marker fret, chosen for each (`inlay_vikings`) — see Viking symbols below |
| `mixed` | Any marker at every marker fret, chosen for each (`inlay_mixed`) — see Mixed markers below |
| `custom` | Your own shape (`inlay_points`), drawn once and fitted to every fret space — see below |

`barbed_wire_2` spans `BARBED_WIRE_2_SPAN` (80 %) of the board's width at
its fret, centred, its barbs reaching along the neck; where the fret
space is too short for that (the last frets) the knot is drawn smaller,
its barbs `BARBED_WIRE_2_FRET_CLEARANCE` (1.5 mm) from the frets either
side. Its outline (`geometry.fretboard.barbed_wire_2`) was traced once
from the drawing `barbedwiretrue.dxf` (85 × 25 mm, 13 pieces): the
pieces joined into one so it is one piece to cut and glue, thickened,
a backbone run along the wire and the slits and spurs a 1 mm end mill
cannot cut taken off, so at these sizes the 1 mm inlay cutter cuts each
knot whole. The inlay editor starts from a coarser copy of it (43
corners, `BARBED_WIRE_2_EDITOR_OUTLINE`).

The symbol styles (`SYMBOL_STYLES`: `runes`, `cross`,
`iron_cross`, `ankh`, `bullet_hole`, `yin_yang`, `x_mark`, `scythe`,
`scythe_pair`, `fist`, the card suits and the Viking symbols) set one symbol in every marker fret's space, 12 and 24
too, as large as it fits: at most `SYMBOL_SPAN` (60 %) of the board's
width across it and `CUSTOM_CLEARANCE` (1 mm) from the frets either side.
Its thinnest part (a rune's stroke, a cross's arm or waist, an ankh's
loop, an X's stroke) must stay `SYMBOL_THINNEST` (1.1 mm) wide for the 1 mm inlay
cutter; a fret space too short for that is refused. The crosses' corners
are rounded 1 mm as the blocks' are. The round symbols (`ROUND_SYMBOLS`:
`bullet_hole`, `yin_yang`) are one unit across however they turn, and
their detail is drawn for the size they are cut at: no part under
`SYMBOL_THINNEST`, 5 % to spare (`ROUND_SYMBOL_MARGIN`) for their
outlines' straight chords, so a small one is plainer than a large one.
The scythe, the fist, the card suits and the Viking symbols are drawn for their size too
(`SIZED_SYMBOLS`, see below).

A `bullet_hole` (`geometry.fretboard.bullet_hole`) is a round hole of
wood left standing in the middle, a shattered ring round it and nine
cracks out from the ring (`BULLET_HOLE_CRACKS`): three straight, four
that zigzag like lightning, two of those forking, each tapering from its
foot (0.107 of the marker) to a round tip (0.075). The cracks and the
ring are drawn with a round pen and traced as one outline (marching
squares, as a rune's strokes are), an area they close in filled. On a
small marker no crack is drawn thinner than the cutter needs: the least
width is rounded up in steps of 0.02 (`BULLET_HOLE_STEP`), so a few
outlines serve every fret (0.18 at the 24th fret of a 24 in scale), up
to `BULLET_HOLE_LEAST` (0.2); a marker under about 5.8 mm across, which
would need more, is refused. Each marker's is turned `BULLET_HOLE_TURN`
(137.5°) on from the last, so no two frets show the same cracks.

A `yin_yang` (`geometry.fretboard.yin_yang`) inlays the light half, its
head holding a dot of the wood, and a light dot as a second piece in the
dark half's head; the board's wood is the dark half, its head toward
the bass edge. A ring round the circle (0.06 of it at the least,
`YIN_YANG_RING`) closes the dark half in so the whole circle shows: the
ring is part of the light piece, the dark half wood left standing inside
it, the light dot's pocket cut in that wood. Each half's tail narrows to
nothing; it ends in a round tip as wide as the least part instead. The
dots are a sixth of the circle inside the ring (`YIN_YANG_DOT`). Where a
fret space leaves no room for the ring as well as the dots and the wood
round them (the last frets: on a 24 in scale the 21st and 24th), the
ring is left out and the light half is a piece of its own. A symbol's
pieces turn together with slanted or fanned frets, about its centre, so
the light dot stays in the dark half's head.

An `ankh` (`geometry.fretboard.ankh`) was traced once from a photograph
of a cast ankh (the builder's `ankh.jpeg`, not needed to build): its
loop a drop round a drop-shaped hole, the arms widening to round ends,
the stem widening to its foot. Its silhouette was made symmetric,
smoothed and grown 0.011 of its length all round, so that the stem below
the crossbar and the arms where they meet it are `ANKH_THINNEST` (0.1)
wide, the hole kept as photographed, and thinned to 142 + 34 points
(`ANKH_OUTLINE`, `ANKH_HOLE`). It is one piece with the wood inside its
loop left standing (`InlayMarker.holes`): an island its pocket is cut
round (`Fretboard_inlays`) and a hole cut out of its piece first
(`Fretboard_inlay_pieces`, ``…, hole``), both as the inlay end mill
cuts them, the piece's hole `INLAY_FIT_CLEARANCE` larger so the piece
drops over the island; FreeCAD cuts the pocket round it, and the plan
view and the DXF draw it. The loop narrows to 0.074 of its length beside
the hole: where that leaves less than `SYMBOL_THINNEST` round the hole
(the last frets), the hole is drawn smaller, scaled about its centre in
2.5 % steps (`_hole_kept_clear`; at the 24th fret of a 24 in scale to
about 78 %), and a fret space where the hole would have to go under
half its size or 1.1 mm across is refused. With slanted or fanned frets a symbol turns to their
angle, as barbed wire does. The inlay editor starts from the first
marker's symbol shrunk whole inside the limits a drawn shape keeps (its
shape kept).

`Prototype001Parameters.inlay_first_fret` (off by default) puts one marker
at the 1st fret as well. Where each fret's marker is chosen (`inlay_runes`,
`inlay_vikings`, `inlay_mixed`), the 1st fret's is then named last
(`marker_choice_frets`), so turning it on or off moves no other fret's.

### Scythes

`scythe` (`geometry.fretboard.scythe`) is a scythe traced from one a
builder drew and imported for a guitar, its blade a little wider: a bent
handle and a blade, a picture drawn for its size as the Viking symbols
below are, so at the short fret spaces it is bolder, never too thin for
the inlay cutter, its blade always wider than its handle. Long and thin,
it spans up to `SCYTHE_SPAN` (86 %) of the board's width. With `scythe`
every marker fret has one, 12 and 24 too; with `scythe_pair` each
double-marker fret has two side by side (`SCYTHES`), the second turned half
round, as the builder had them.

### Fists

`fist` (`geometry.fretboard.fist`) is heavy metal's raised fist: a right
hand, its knuckles toward the bass edge, the thumb folded high across the
index and middle fingers, in a wristband with two long spikes either side.
It spans up to `FIST_SPAN` (82 %) of the board's width and is one piece:
the lines between the fingers, round the thumb and under the fingertips
are the board's wood (`WoodLine`), never narrower than the inlay cutter,
and stop short of the hand's edge or of one another, so no finger comes
loose. Drawn for its size as the Viking symbols below are, it is plainer
where it is small: the fingers' lines are shorter, and at the last frets
it has three fingers, as four and the lines between them have no room.

### Playing cards

`card_suits` (`geometry.fretboard.card_suits`) sets the four suits in turn
along the board, spade, heart, diamond and club (`CARD_SUITS`), starting
over; `card_spade`, `card_heart`, `card_diamond` and `card_club` set that
suit at every marker fret, and are what `mixed` offers for one fret. Each
is one piece, upright with its top toward the bass edge. The outlines are
worked out from curves, not traced, so they are smooth at any size. The
spade's and the club's stems are 0.11 of the marker's width (`CARD_STEM`)
and thicker on a small one, never under `SYMBOL_THINNEST`, up to 0.2
(`CARD_STEM_MOST`): a fret space that would need more is refused. With
`inlay_first_fret` the 1st fret has the suit before the next marker's, a
club, so the other frets keep theirs.

### Viking symbols

`viking` sets a Viking symbol in every marker fret: `inlay_vikings` names
them nut first, starting over when there are more frets, as
`inlay_runes` does; empty, all eight in order (`DEFAULT_VIKINGS`). In the
inlay editor each marker fret has its own choice. The symbols:

| Name | Symbol |
|---|---|
| `lightning` | Thor's lightning: a zigzag bolt |
| `mjolnir` | Mjölnir, Thor's hammer as the builder sketched it, its head toward the bass edge: the head rising to a round crown in the middle, its underside curving up into the handle, a knob at the handle's end |
| `valknut` | The valknut, Odin's knot: three triangles woven together |
| `yggdrasil` | Yggdrasil, the world tree: a crown of forking branches, its roots spread below |
| `jormungandr` | Jörmungandr, the world serpent, in a ring biting its tail |
| `viking_ship` | A longship under sail, its prow and stern curling over, shields along its side |
| `viking_axe` | A bearded axe |
| `horn_triskelion` | Odin's three drinking horns, their mouths out, woven together |

A design saved when each symbol was a style of its own (`inlay_style`
`mjolnir`, say) loads as `viking` with that symbol at every fret
(`upgrade_design`).

The eight Viking symbols (`geometry.fretboard.viking`, `VIKING_SYMBOLS`)
are pictures drawn from simple parts (`geometry.fretboard.drawn_symbol`):
strokes of a round pen, filled polygons and, for the valknut, triangles
drawn as bands with sharp corners, traced into the inlay's pieces as a
rune's strokes are, with round dots of the board's wood left standing
in them (`WoodDot`: the serpent's eye, the ship's four shields).
Each stands upright as a rune does, its top toward the bass edge, as
large as its fret space allows: the box its thickest drawing fills,
a tracing cell to spare all round (`drawn_symbol.drawn_box`), at most `SYMBOL_SPAN`
of the board's width across and `CUSTOM_CLEARANCE` from the frets.

Each is drawn for the size it is cut at: no stroke thinner than
`SYMBOL_THINNEST` with `ROUND_SYMBOL_MARGIN` to spare (drawn the
tracing's tolerance thicker, which its traced outline may take off), a
piece narrower than that left out, and wood left standing in it — a dot,
or wood the strokes close in (the serpent's ring) —
only where it and the inlay round it are as wide, measured on the traced
outlines as the layout measures them: where two strokes only just touch,
the wood they close in is filled. The least width is rounded up to a step of 0.02 of the picture
(`DRAWN_STEP`), so a few drawings serve every marker, up to
`DRAWN_LEAST` (0.2): a fret space that would need more is refused.

The valknut follows the Stora Hammars stone's: three like triangles a
third of a turn apart round the middle, each band passing under the one
before it, a gap of wood either side of the one on top (`gap` of the
`DrawnSymbol`, never under the least width); Odin's horns are woven the
same way, their mouths out and their tips curled in to the middle. Woven,
each is six pieces. On a smaller marker the gaps would cut the bands away,
so the layers are merged into one piece: the valknut woven where the
least width is 0.06 or less (the 3rd and 5th frets of a 24 in scale),
the horns where it is 0.1 or less (up to the 19th).

### Mixed markers

`mixed` gives every marker fret a marker of its own: `inlay_mixed` names
them nut first, starting over when there are more frets, each any other
style (`dot`, `block`, `cross`, `custom`…), a Viking symbol (`mjolnir`…)
or a rune (`fehu`…) (`MIXED_CHOICES`); empty, a dot at every fret
(`DEFAULT_MIXED`). Each fret's marker is made as its own style makes it
there, two dots, barbed wires or paired scythes at a double-marker fret
and one of anything else; a `custom` one is the drawn shape (`inlay_points`). The
inlay editor gives each marker fret its own choice, grouped as markers,
Viking symbols and runes, and starts a drawing from the first fret's.

A fret can also have a marker imported from a drawing (`inlay_imported`,
named `imported_1`, `imported_2`... in `inlay_mixed`; see
[Outline templates](../render/03_svg_templates.md)). Each is its pieces
(`ImportedMarker`), every piece an outline and the wood left standing
inside it, closed rings of `(x, y)` points in mm: `x` along the neck from
the middle of its fret space, `y` across, as on a board whose bass edge
is at -Y. It is set round its fret space's middle as drawn, at the size
drawn, and shrunk evenly about that middle (never stretched) where it
would come within `CUSTOM_CLEARANCE` (1 mm) of a fret or the board's
edge, so it can go to any fret; on a board whose bass edge is at +Y it is
turned half round, as a rune is, never mirrored. Its pieces turn together
with slanted frets, about the middle. The wood inside it keeps
`SYMBOL_THINNEST` (1.1 mm) from its edge as an ankh's does: a hole is
drawn smaller where it would not, and a marker refused where none would
be left.

Shrunk, its strokes get thinner too. Where the inlay cutter would not get
into all of it (`primitives.cutter_reaches`, for `SYMBOL_THINNEST`), it is
grown evenly all round in steps of `IMPORTED_GROW_STEP` (0.05 mm) until it
does, still clear of the frets and edges: a scythe drawn with a 1 mm handle
at the 3rd fret has a 1.1 mm one at the 24th. Only its pointed tips may
stay too thin, up to `IMPORTED_TIP` (2 mm) of each, and the cutter rounds
them, the pocket and the piece alike (`cam.inlays.inlay_fit_outline`). A
marker whose pieces would run into each other so is refused.

### Runes

`runes` sets a rune of the Elder Futhark (`geometry.fretboard.runes`) in
every marker fret: `inlay_runes` names them nut first, starting over when
there are more frets; empty, the default set (`DEFAULT_RUNES`:
fehu, uruz, thurisaz, ansuz, algiz, sowilo, tiwaz, ehwaz, mannaz, othala). In the inlay editor each marker fret has
its own choice, each rune with what it stands for. Each rune is drawn as
a few straight strokes (its stave and branches) with a round pen
`RUNE_STROKE` (12 %) of its height wide: the strokes' outline is traced
where the distance to them is half that (`stroke_outlines`, marching
squares on a grid `RUNE_CELL` of the height apart, thinned within
`RUNE_TOLERANCE`). The grid is shifted an odd share of a cell
(`GRID_SHIFT`) off the strokes' round numbers, so no grid point lies on
the outline itself, and each outline is traced from its first edge in
the grid's order: a rune always gets the same outline, build after
build, and one whose sides never come near each other (FreeCAD cuts it
as one face). An area a rune closes in (Thurisaz's thorn,
Berkano's and Dagaz's triangles, Ingwaz's diamond) is filled, as an
inlay piece cannot hold an island of wood; Jera's two hooks are two
pieces. A rune stands with its top toward the bass edge, read from the
front with the guitar played (its nut on the right of a right-handed
guitar): turned half round by the bass side, never mirrored, so in the
inlay editor and the drawings (the nut on the left) it is upside down.

| Rune | Name | Stands for |
| --- | --- | --- |
| ᚠ | `fehu` | wealth, cattle |
| ᚢ | `uruz` | strength, the aurochs |
| ᚦ | `thurisaz` | the thorn, protection, a giant |
| ᚨ | `ansuz` | Odin, wisdom, the spoken word |
| ᚱ | `raidho` | the journey, the ride |
| ᚲ | `kaunan` | the torch, knowledge |
| ᚷ | `gebo` | a gift, partnership |
| ᚹ | `wunjo` | joy, harmony |
| ᚺ | `hagalaz` | hail, a sudden change |
| ᚾ | `naudiz` | need, endurance |
| ᛁ | `isa` | ice, stillness |
| ᛃ | `jera` | the year, the harvest |
| ᛇ | `eihwaz` | the yew, defence, endurance |
| ᛈ | `perthro` | fate, mystery |
| ᛉ | `algiz` | protection, the elk |
| ᛊ | `sowilo` | the sun, victory, success |
| ᛏ | `tiwaz` | Tyr, victory, honour |
| ᛒ | `berkano` | the birch, growth, new beginnings |
| ᛖ | `ehwaz` | the horse, movement, trust |
| ᛗ | `mannaz` | mankind, the self |
| ᛚ | `laguz` | water, the flow of life |
| ᛜ | `ingwaz` | Ing, fertility, completion |
| ᛞ | `dagaz` | the day, dawn, breakthrough |
| ᛟ | `othala` | heritage, home, ancestry |

Every style but the barbed wires, dots and symbols spans the board between its frets
(`BOARD_STYLES`): one per listed fret, `inlay_block_length_fraction`
(60 %) of the fret spacing long, `inlay_block_edge_margin` (5 mm) inside
each board edge with the board's taper, its corners rounded 1 mm. Their
bass edge is the strings' bass side (`Prototype001Parameters.bass_sign`):
-Y as drawn right-handed and +Y left-handed, mirrored with the rest;
turning the headstock round (`headstock_bass_side`) leaves the markers
as drawn. With slanted or
fanned frets these lean point by point with the frets; barbed wire turns
to their angle and dots move onto the line between them. Every style but
dots gets the sheet program for its pieces (`Fretboard_inlay_pieces.nc`).

### A drawn marker

The `custom` style's shape is drawn once, on the first marker's fret
space, as corners (`inlay_points`, `InlayLayout.custom_points`) joined by
straight lines and rounded 1 mm — but curving through a corner marked
`[along, across, "round"]` (`drawn_polygon`, its sides there sampled,
`CUSTOM_ROUND_SAMPLES`), every point of the curve kept clear as the
corners are: `[along, across]`, `along` 0 at the fret
toward the nut and 1 at the marker's own fret, `across` the share of the
board's half-width there, toward the bass edge (−1 the treble edge, +1
the bass edge). Every listed fret gets one marker, that shape fitted to
its own fret space and to the board's width along it, so the markers
shorten toward the body and widen with the board. Empty, it is a block
(`DEFAULT_CUSTOM_POINTS`). At least three corners, inside the fret space
and the board, sides that do not cross; every corner of every marker must
keep `CUSTOM_CLEARANCE` (1 mm) from the fret slots and the board's edges,
or the build says at which fret it does not. `custom_limits()` gives the
range that fits every marker (the shortest fret space and the narrowest
board decide it), and `InlayLayout.editable_points()` any style's first
marker as such points, held inside that range, so the web app's inlay
editor can start from any style.
