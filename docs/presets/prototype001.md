# Prototype001 preset

`Prototype001Parameters` is the single source of dimensions for the first
complete CNCguitarwizard neck. Its defaults reproduce the locked 24-inch,
24-fret design, while individual fields remain configurable through
`dataclasses.replace`.

`first_fret_thickness=17.0` and `twelfth_fret_thickness=19.0` are complete
centerline thicknesses including the 6 mm fretboard. The generated neck-wood
depths are therefore 11 mm and 13 mm. `heel_thickness=20.0` remains a wood
dimension below the fretboard, giving 26 mm total center thickness at the
heel.

```python
from dataclasses import replace
from pathlib import Path

from cncguitarwizard.backends.freecad import FreeCADScriptExporter
from cncguitarwizard.presets import Prototype001Parameters

parameters = replace(
    Prototype001Parameters(),
    headstock_thickness=15.0,
)
geometry = parameters.build()

source = FreeCADScriptExporter().render_prototype001(
    geometry,
    fcstd_path=Path("/output/Prototype001.FCStd"),
    step_path=Path("/output/Prototype001.step"),
)
```

`build(wired=False)` leaves the body's wire channels and holes out
(`body_wire_channels`), the rest the same: for a drawing that shows no
wiring (the neck's and fretboard's, the back seen from behind, the heel
editor's), the wiring being most of a plain body's build.

## Instrument styles

Prototype001 has many settings. `presets.styles.STYLES` gathers the ones
that make a familiar instrument, so it can be chosen whole: each
`InstrumentStyle` is a body template (`YOUR_DESIGN_TEMPLATES`, with its
`BODY_TEMPLATE_VALUES`), a neck template (`NECK_TEMPLATES`) or the
instrument's own neck, and the rest of its settings, offered for the
instruments it suits. `prototype_values(instrument)` gives them, over the
instrument's defaults; a bridge made for a string count (a Floyd Rose) is
set for the instrument's. They are mockups of the familiar instruments,
not the makers' own.

| Style | Instruments | Body / neck | Its own settings |
| --- | --- | --- | --- |
| Design by Jone | 6-, 7-, 8-string | Design by Jone / the instrument's | none (the defaults) |
| Fender Stratocaster | 6-string | Stratocaster / Stratocaster (round heel) | 647.7 mm, 22 frets, SSS, the Fender vintage six-screw tremolo (set decked, its cover on the back), controls in the automatic Strat guard, its oval jack plate, Fender plate, its edges rounded over 7/16 in (11.1 mm; the back's stopping short of the neck plate), its template's drawn arm contour and belly cut 10.9 mm deep (as deep as a face is cut with that roundover; the original's 28 mm leave 5/8 in of wood), the heel 18.6 mm deep, dots |
| Fender Telecaster | 6-string | Telecaster / Telecaster | 647.7 mm, 22 frets, SS, hardtail, Tele control plate, cup jack, Fender plate, dots |
| Gibson Les Paul | 6-string | Les Paul / Gibson | 628.65 mm, 22 frets, set neck, HH, Tune-o-matic, Gibson controls, carved top on a 5/8 in maple cap (its wire channels routed under it; chambers with `body_chambers`), trapezoids |
| Gibson SG | 6-string | SG / Gibson | as the Les Paul, flat top |
| Gibson Flying V, Explorer | 6-string | Flying V, Explorer / their own | the Gibson set, 3 pots in a row, dots |
| Jackson RR | 6-, 7-, 8-string | Jackson RR / the instrument's | neck-through, HH, Floyd Rose, 3 pots in a row, sharkteeth |
| ESP LTD Alexi Hexed | 6-, 7-string | Alexi Hexed (its stepped top, one humbucker, one volume, Floyd Rose) / the instrument's | neck-through, sharkteeth |
| B.C. Rich Mockingbird | 6-string | Mockingbird / Mockingbird | neck-through, HH, Tune-o-matic, diamonds |
| Music Man Axis | 6-string | Music Man Axis / Music Man | 647.7 mm, 22 frets, HH where the photographed one's sit, Floyd Rose (its R2 locking nut), one volume with the toggle beside it, dots |
| Dean Razorback | 6-string | Razorback / Dean V | 628.65 mm, 22 frets, set neck, 43 mm nut, 12 in radius, HH where the photographed Razorback X's sit, Tune-o-matic (a stop tail for its string-through V plate), volume, volume and tone down the treble wing with the toggle on the treble horn, a top jack, chevron markers (`inlay_style` "custom", `RAZORBACK_CHEVRON`); made neck-through, a 30 mm ramp into the body |
| Hagström Fantomen | 6-string | Fantomen / Fantomen | 647.7 mm, 22 frets, set neck, 43 mm nut, 15 in radius, a 35 mm body, HH where the photographed one's sit, Tune-o-matic, two volumes and two tones in a diamond on the lower treble bout with the toggle on the bass shoulder, the jack in the treble edge at the tail's corner, blocks |
| ESP Snakebyte | 6-string | Snakebyte / Snakebyte | 628.65 mm, 22 frets, set neck, 42.9 mm nut, HH where the user's drawing has them, Tune-o-matic, a volume, a tone and their toggle in one cavity (`rear_2`), a snake (the Viking `jormungandr`) at the 12th fret alone |
| Fender Jazz Bass | 4-, 5-string bass | Jazz Bass / the instrument's | JJ, Jazz Bass control plate, its drawn guard, Fender plate, dots |

The web app offers them under the instrument (*Style*), a picture each
(`webapp.style_picture`, the plan view from the front): `webapp.style_design`
gives one as a design, which the page loads as it would a saved one.

## Electric guitar, extended-range guitar or bass

`Prototype001Parameters.for_instrument("electric_guitar")` is the plain
default; `"seven_string_guitar"`, `"eight_string_guitar"` and
`"bass_guitar"` and `"five_string_bass"` apply `INSTRUMENT_OVERRIDES`:

| Setting | Electric guitar | 7-string | 8-string | Bass guitar | 5-string bass |
| --- | --- | --- | --- | --- | --- |
| Strings (`string_count`) | 6 | 7 | 8 | 4 | 5 |
| Scale / frets | 609.6 mm / 24 | 647.7 mm (25.5 in) / 24 | 685.8 mm (27 in) / 24 | 863.6 mm (34 in) / 21 | 863.6 mm (34 in) / 21 |
| Nut / heel width | 42 / 56 mm | 48 / 66 mm | 55 / 76 mm | 38 / 62 mm | 47 / 77 mm |
| 1st / 12th fret thickness, heel | 17 / 19 / 20 mm | 17 / 19 / 20 mm | 17 / 19 / 20 mm | 21 / 23 / 22 mm | 21 / 23 / 22 mm |
| Fretboard radius | 430 mm | 400 mm | 400 mm | 305 mm | 305 mm |
| String spacing nut / bridge | 7 / 10.5 mm | 7 / 10.5 mm | 7 / 10.5 mm | 10 / 19 mm | 9.5 / 18 mm |
| Headstock | 3+3, 10 mm holes | 7 in line (or 4+3 / 3+4) | 8 in line (or 4+4) | 4 in line, 19 mm holes 38 mm apart, 20 mm from the edge | 4+1 (Jazz V style; or 3+2 / 2+3 / 1+4 / 5 in line) |
| Pickups | humbucker + humbucker | stretched 12 mm | stretched 24 mm | Precision Bass (neck) + Jazz Bass (bridge) | Precision Bass + five-string Jazz Bass (4-1/8 in, 104 mm) |
| Bridge | Kahler 7300 | seven-string hardtail | eight-string hardtail (6 screws) | four-string string-through hardtail | five-string string-through hardtail |
| Body | Design by Jone | opened 12 mm | opened 24 mm | Jazz Bass style body (a drawn mockup) | the same |

The Kahler 7300 and the Floyd Rose come for six to eight strings
(`string_count` 6, 7 or 8 on the spec, sizing its routes: the Floyd Rose
Original seven-string sheet's, the eight-string derived from it, the
Kahler 7327/7328's wider cutout) with a Floyd Rose seven- or eight-string
locking nut to match; the Tune-o-matic spec is drawn for six strings
(`BRIDGE_MIN_STRINGS` / `BRIDGE_MAX_STRINGS`): the build refuses a bridge
for another string count, and the web form hides it. A hardtail must have
a hole per string, single-string bridges a unit per string; either is
the bass's choice too — the hardtail top-loaded with `string_through`
off, the single-string bridges each at its own string's scale on a
fanned bass.

A guitar humbucker or single coil for more than six strings is the
six-string route stretched across the strings by 12 mm per extra string
(`pickups.pickup_stretch`), with its screws spread by the same amount.
The body shapes are drawn for a six-string neck, so `body_widening`
(empty: 12 mm per string past six, `BODY_WIDENING_PER_STRING`) opens the
body along its centreline: each half, with its cavities, pots, switch,
battery box and jack, moves out by half of it (`body_shapes.widened_shape`); the web
editor draws a drawn body the same way. A row headstock opposite three or
four tuners (4+3) stretches `tuner_inline_spacing` in 0.5 mm steps until
every pair of holes keeps `tuner_hole_clearance`.

The bass's long neck pocket takes its four neck bolts 56 mm apart along
the neck (`body_neck_bolt_spacing_x`, 32 mm on a guitar) with 5 mm of
wood to the pocket's end (`body_neck_bolt_end_wall`, 3 mm on a guitar):
the pair at the pocket's mouth sits 63.5 mm ahead of the heel end, near
the body's edge, and the rear pair at 7.5 mm, its ferrules wholly over
the pocket.

Every value stays editable; the bass numbers are labelled starting points
for a common four-string bass. `instrument` records which defaults a set
started from; `string_count` is what the tuners, the hardtail bridge and
the pickups follow. The web form's first control picks the instrument and
reloads the form with its defaults.

Building the preset creates and cross-validates:

- the fretboard ending 4 mm after fret 24;
- a configurable `heel_mounting_length` for the complete flat, tapered
  bolt-on block; Prototype001 uses 54 mm (50 mm before fret 24 plus its
  4 mm end extension) and rejects a mounting block shorter than 40 mm;
- a configurable 45 mm `heel_root_length` multi-section D-to-heel loft with
  rounded shoulders; this runout ends before the complete flat mounting block;
- a 1.5 mm inward heel scoop with tangent endpoints;
- a 12 mm deep, backend-applied U-shaped neck-end trim: the two outer neck-end
  corners remain on the original end line while the centre of the back
  boundary moves smoothly 12 mm toward the heel. Its circular cutting arc
  passes exactly through those outer corners and does not change any D-profile
  section or add outward material. A 2 mm cylinder-side fillet rounds only
  the two vertical U side walls at the outer nut corners, rather than the
  central U arc;
- a fretboard that ends flush with the back of that heel;
- a fixed 5 mm nut shelf immediately before the fretboard; the scarf-root
  runout cannot alter this seat. Within that fixed shelf the center stays
  flat at the nut, while the two side shoulders transition progressively into
  the normal D profile before they reach the U-cylinder blend;
- a planar 20 mm heel underside after the rounded front;
- a rounded exponent-2 neck back beginning directly at the fretboard sides;
- the 430 mm radius fretboard;
- 24 radius-following fret slots;
- the 440 × 6 × 9 mm truss-rod channel;
- the 8-degree, 14–16 mm thick headstock;
- a configurable 45 mm `headstock_root_length` followed by a smooth taper to
  the tip, giving the plan-view sides a Strat-inspired triangular runout
  without adding volume below the thumb;
- a configurable 5–30 mm `headstock_volute_length`; Prototype001 uses a
  smooth 30 mm headstock-to-neck transition;
- a zero-depth `headstock_volute_depth` by default, leaving no outward swell
  below the thumb unless one is explicitly requested;
- on request (`headstock_pointed_volute`), a volute carved into the back
  of the headstock behind the nut, where an angled headstock's short grain
  is weakest (`geometry.neck.Volute`): seen from behind a rounded arrow
  whose nose reaches a third of its length onto the neck (10 mm), its
  sides curving out (`VOLUTE_NOSE`) to the neck's whole width at its
  fullest, 0.3 of its length behind the nut (9 mm), where it leaves
  `headstock_pointed_volute_depth` (4 mm; more than 0 while the volute is
  on, which is turned off for none) more wood than the plain back
  down the middle; from there it fades into the headstock's back, the
  whole width still, `headstock_pointed_volute_length` (30 mm) behind the
  nut. Across, two faces fall away from a rounded crest and ease into the
  back at its outline. The FreeCAD loft lowers its rows' back points by it
  (never the top edges, so never the face), the neck's back programs cut
  it under the headstock's back, and the blank is thick enough for it; a
  headless neck has none. That is `headstock_volute_style` "arrow"; by
  default ("drawn") the volute is three lines drawn across the back (in
  the headstock editor): its crest (`headstock_volute_points`),
  `headstock_pointed_volute_depth` proud of the plain back along it (2 to
  4 mm), and where it ends in the headstock's back
  (`headstock_volute_headstock_points`) and in the neck's
  (`headstock_volute_neck_points`). Each holds half its line seen from
  behind, `[behind the nut, across]` from the centre line out, mirrored, a
  smooth curve through them — or, its two sides differing, the whole line
  from the -Y side across to the +Y side (a point across below 0:
  `drawn_whole`), mirrored with the rest on a left-handed neck
  (`mirrored_line`); empty, where drawing starts
  (`default_volute_lines`: the crest bulging 7 mm onto the neck down the
  middle and meeting the neck's edges at the nut, its ends 30 mm into the
  headstock across its shoulders and 13 to 22 mm onto the neck). It is
  sharp along its crest and falls away from it on a logarithmic curve to
  each end, `1 - log(1 + 9t) / log 10` of the way `t` there (steep from
  the crest, flattening out), corrected to meet the back level at the end
  lines, with no edge (`VOLUTE_LOG_STEEPNESS`, `drawn_back_line`,
  `Volute.crest`, `headstock_end`, `neck_end`). Either style puts all its
  wood down the middle of the back and less up its sides, in proportion
  to how deep the plain back is there against its middle, none at the
  edges (`side_share`): its sides come down evenly to the fretboard's
  level, and on the neck's rounded back it deepens the profile, the same
  shape;
- a separate 15 mm `heel_root_center_extension`, which makes the center of
  the heel runout lead smoothly into the neck while the full 54 mm mounting
  block stays planar and intact;
- on request (`heel_root_style` "drawn"), the heel's runout drawn instead
  as two lines across the back on *Design › Neck*
  (`geometry.neck.BackTransition`): where the block's flat begins, the
  heel's rounding (`heel_root_flat_points`), and where the neck's own
  profile does (`heel_root_neck_points`), each half its line seen from
  behind, `(ahead of the block, across)` from the centre line out,
  mirrored (`drawn_back_line`), or, its sides differing, the whole line as
  a volute's may be (the heel carved further back on the treble side for
  the top frets, say). The heel is never proud of the block or
  the neck, so two lines say it all: between them the back turns from the
  neck's rounded profile into the block's square one and deepens to the
  block's depth by one share, 0 at the neck line and 1 at the flat line:
  the square of the way from the one to the other, as a carve meets a
  flat face, leaving the neck's profile with no edge and meeting the flat
  at an angle, so the flat line shows where it is drawn (a measured
  Stratocaster neck's heel and headstock fit it within 1.3% of their
  rise; `BackTransition.share`). Past its ends each line runs on straight
  across (`LINE_RUN_ON`), so the wood beside it, where a headstock flares
  out, lies on one side of it. Empty, the lines start much as the smooth
  heel (`DEFAULT_HEEL_LINES`: the block straight across, the neck's
  profile 45 mm ahead of it at the sides and 60 mm down the middle); they
  lie between the 12th fret and the block, which stays flat (a point
  past either is refused, naming its setting; where the smooth curve
  through the points swings a hair past, it is kept to them,
  `DRAWN_JOINT_SWING`). The mesh carries it (`NeckBackSurface.heel_drawn`),
  so the FreeCAD loft and the neck's back programs do too;
- likewise where the neck's back runs into the headstock's behind the nut
  (`headstock_root_style` "drawn", in the headstock editor while the
  volute is off: the volute is the same with a crest, standing proud, and
  its own lines shape the back while it is on): where the headstock's
  back begins (`headstock_root_flat_points`) and where the neck's own
  profile does (`headstock_root_neck_points`), `(behind the nut,
  across)`; empty, where the smooth root runs, 20 mm behind the nut to
  14 mm onto the neck, straight across (`DEFAULT_ROOT_LINES`). The back
  turns from the neck's profile into the headstock's back plane, its
  thickness below its face's plane (`BackTransition.depth_at`, its
  `slope`): level on a flat headstock, its face's drop and its thickness
  (20 mm) below the glue face, falling away behind the nut on an angled
  one; in place of the smooth root and its nut shelf
  (`NeckBackSurface.root_drawn`). Its lines lie between the first fret
  and `DRAWN_JOINT_TIP_CLEARANCE` (10 mm) short of the headstock's tip,
  kept there as the heel's are;
- the tuner layout chosen by `headstock_style` — 3+3 by default, or a
  6-in-line row (either side) or 4+2 / 2+4 — with at least about 8 mm of
  side-edge wood; a row of tuners lengthens the headstock as needed, every
  post sits on its string's own line, and each edge follows its holes (see
  [Tuner-hole layout](../geometry/07_tuner_layout.md));
- 2 mm deep position markers (`InlayLayout`) at frets 3, 5, 7, 9, 15, 17, 19
  and 21, doubled at 12 and 24: barbed wire by default, or round dots
  (`inlay_style="dot"`, `inlay_dot_diameter`) or Gibson-style tapered blocks
  (`inlay_style="block"`, one per fret, `inlay_block_length_fraction`,
  `inlay_block_edge_margin`);
- a 44 mm flat-slab right-handed body (`BodySolid`; `handedness = "left"`
  builds its mirror image) whose silhouette is
  chosen by `body_shape` — a drawn body (spline control points), by
  default the Design by Jone template: the user's own outline digitised
  from `assets/reference/omarunko.dxf` and resampled (the traced outline
  itself is `DesignByJoneShape`) — with the drawing's own cavities: a neck pocket
  derived from the neck's own taper, humbucker routes with mounting ears, an
  interchangeable bridge (`body_bridge`: Kahler 7300 by default, Floyd Rose,
  Tune-o-matic, hardtail, headless or single-string bridges), rear control and switch cavities with 2 mm cover recesses,
  an optional rear 9 V battery box with its own cover (`body_battery_box`,
  one battery or two side by side with `body_battery_count`),
  pot and switch shaft holes, pickup-screw recesses, and the jack bore — see
  [Solid body](../geometry/12_body.md).

The FreeCAD convenience export applies all current manufacturing features and
joins the headstock to the neck by default. Core geometry remains independent
of FreeCAD.
