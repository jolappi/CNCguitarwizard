# Truss-rod channel

Prototype001 uses a centered double-action truss rod, routed as a plain
channel that steps down twice at the adjusting end:

| Part | Width | Depth | Length |
| --- | ---: | ---: | ---: |
| Channel (`truss_rod_width`, `_depth`) | 6 mm | 7.5 mm | the rest of the route |
| Step (`truss_rod_step_*`) | 7.5 mm | 10.5 mm | 14 mm |
| Pocket (`truss_rod_pocket_*`) | 9 mm | 11 mm | 32 mm |
| Adjuster sleeve bore (`truss_rod_sleeve_*`, heel only) | Ø 9 mm | on the rod's axis | 12 mm |
| Adjuster head (`truss_rod_nut_*`, on the body side) | Ø 15 mm | | 6 mm |

## Rod length

Rods are sold by overall length, adjuster head included, in 20 mm steps
(420, 440, 460 mm…), and only the thin part grows from one to the next.
`Prototype001Parameters.truss_rod_fit(outline)` returns a `TrussRodFit`:

| Field | Meaning |
| --- | --- |
| `longest` | The longest rod the neck takes: the route from `truss_rod_start` (12 mm from the nut; at the headstock, the nut shelf) to the adjusting end, plus what lies outside it (`outside`: a spoke wheel's head, and at the heel its 12 mm sleeve; 0 without a wheel) |
| `recommended` | The longest of `truss_rod_stock_lengths` (300–600 mm every 20 mm, `TRUSS_ROD_STOCK_LENGTHS`) that fits |
| `rod_length` | The rod routed for: `truss_rod_rod_length`, or else `recommended` |
| `route_length` | The channel, step and pocket: `rod_length - outside` |

The adjusting end stays put, so a shorter rod moves the anchor end toward
it: at the heel the route still ends where the sleeve's bore starts, and
from the headstock it still starts under the nut. The default six-string
neck (24 frets, 25.5") takes up to 455 mm and gets a 440 mm rod; the
seven-string 480 mm, the bass 600 mm. A `truss_rod_rod_length` longer
than the neck takes is rejected, naming the longest stock rod that fits;
`truss_rod_length` sets the route by hand instead, from `truss_rod_start`.
The build report (`build.json`, `truss_rod`) and the web app's summary
give the rod, its route, the longest the neck takes and the recommended
stock length.

The rod's axis lies
`truss_rod_axis_depth` below the glue face: 7.5 mm, as measured on the
rod (0 puts it half the pocket's width above the pocket's floor); the
sleeve's bore and the head centre on it.

```python
from cncguitarwizard.geometry.neck import NeckOutline, TrussRodChannel

neck = NeckOutline(609.6, 24, 42.0, 56.0, 56.0, 63.0)
channel = TrussRodChannel(
    neck_outline=neck,
    start_position=12.0,
    length=437.2,
    width=6.0,
    depth=7.5,
    adjustment_side="heel",
    step_length=14.0,
    step_width=7.5,
    step_depth=10.5,
    pocket_length=32.0,
    pocket_width=9.0,
    pocket_depth=11.0,
    sleeve_length=12.0,
    sleeve_diameter=9.0,
    nut_diameter=15.0,
    nut_length=6.0,
    access_length=8.0,
    rod_axis_depth=7.5,
)
```

The channel validates its overall length and side clearance against the neck
outline.

## The adjusting end

- **Heel** (`truss_rod_adjustment="heel"`, the default): the route ends
  `truss_rod_sleeve_length` (12 mm) before the heel end — channel, then the
  step, then the pocket — and the adjuster's sleeve runs on to the heel end
  through a bore on the rod's axis (`TrussRodChannel.bore`). A router
  cannot drill along the neck, but the bore's top lies 3 mm under the glue
  face, which the fretboard covers right to the heel end: so `Neck_top.nc`
  cuts it from the top as a slot the bore's width (9 mm) down to its floor
  (the axis plus its radius, 12 mm), out through the heel's end face, and
  the fretboard closes it over (`TrussRodBore.routed`, the default
  `truss_rod_sleeve_routed`; the FreeCAD model shows the slot). With
  `truss_rod_sleeve_routed=False` it stays a round bore in the model and
  `Neck_top.nc`'s notes say where to drill it by hand. The adjuster's
  round head (Ø 15 × 6 mm) sits past the heel end on the body side, in a
  `Truss rod access` notch in the body (`BodySolid.truss_rod_access`) 1 mm
  clear of it all round, 15.5 mm deep (the axis plus the head's radius and
  0.5 mm), from 3 mm inside the neck pocket to `truss_rod_access_length`
  (the head's length + 2 mm) past its tail wall; its overlap with the
  neck pocket is allowed. An explicit rod length that ends short of the
  sleeve's bore is refused.
- **Headstock** (`truss_rod_adjustment="headstock"`): the route starts under
  the nut, at the back of the nut shelf, with the pocket and step there,
  and ends 12 mm before the heel end; the adjuster is reached from the
  headstock face behind the shelf (see *Spoke wheel or not*), every
  trough at least 3 mm from every tuner hole in plan. Behind a shelf nut
  a truss-rod cover (`truss_rod_cover`, on by default) is screwed onto the
  face over the trough, its nut end 0.5 mm short of the nut shelf, cut
  from sheet as `Cover_truss_rod.nc` like the cavity covers but to its own
  outline (it sits on the face, in no recess). `truss_rod_cover_style`
  picks its shape (`presets.truss_rod_covers`, mockups of the familiar
  ones): `bell`, Gibson's, wide at the nut over the trough, its sides
  flaring in a hollow curve from its foot (`BELL_FLARE`) into a narrow
  waist and a round top toward the tip, a screw in each of its foot's
  corners either side of the trough and one in its top (41 × 28.5 mm,
  the top 55 % as wide);
  `ibanez`, a rounded triangle wide at the nut, two screws in its corners
  (26 × 26); `prs`, a teardrop, two screws past the trough (30 × 22);
  `rectangle`, rounded, sized round the trough (8.5 mm past its far end,
  6 mm past its sides) with three screws; or `custom`, drawn in the web
  app's headstock editor (`truss_rod_cover_points`,
  `truss_rod_cover_screws`: corners and screws as along 0 to 1 and across
  -1 to 1, rounded 1.5 mm; the outline curves through a corner marked
  `"round"`, `drawn_polygon`). `truss_rod_cover_length` / `_width` size any
  of them. The cover must cover the trough with 1 mm to spare (but at
  its nut end, which runs on under the shelf), keep each 3.2 mm screw
  hole in 1 mm of wood clear of the trough and of its own edge, and keep
  1 mm from the headstock's edges and the tuner holes
  (`truss_rod_cover_problem`); the headstock lettering keeps its 2 mm
  clear of it, and by default sits past its far end, at the first place
  toward the tip where it fits clear of the tuner holes (a Gibson's logo
  beyond its bell). The screws'
  pilots (1.5 mm, 8 mm deep) are started from the face in
  `Neck_top_small_holes.nc` (on a laminated neck, whose face is cut
  later, drilled by hand through the cover). The pocket and step then lie in the neck by the
  nut, which thins to the first fret's wood (11 mm on the default 17 mm
  neck): a standard rod's 11 mm pocket would break through its back, so
  the neck is made thick enough at the first fret to leave
  `TRUSS_ROD_MIN_FLOOR` (1 mm) under each part at its edges, where the D
  profile has curved up — 18.3 mm instead of 17 on the default neck
  (`first_fret_thickness_needed()`; a thicker `first_fret_thickness` is
  kept, and the twelfth fret is made no thinner than the first). A
  low-profile rod (below) needs no thicker neck. The plain channel of any
  rod routed from the top keeps the same 1 mm, which only a thin neck, the
  sooner a V-shaped one, is made thicker for. The route
  under the nut is open at the top (a router cannot cut a tunnel, and a
  bore drilled along the axis from the headstock would groove its angled
  face), so the nut seat is solid only either side of the 9 mm pocket;
  `Neck_top.nc`'s notes ask for a wooden filler over the fitted rod, flush
  with the seat, before the nut is glued (as Gibson fills its truss-rod
  channel). At the heel the route starts well past the nut and the seat is
  flat over the nut's whole width.

### Spoke wheel or not

`truss_rod_spoke_wheel` (`"auto"`, `"yes"`, `"fretboard_end"`,
`"between_frets"`, `"no"`) says whether the adjuster is a spoke wheel, and
where it turns; `"auto"` fits one at the heel and none at the headstock, on
a standard rod only (`Prototype001Parameters.truss_rod_spoke_wheel_fitted`).

- **Heel, wheel**: as above — the sleeve's bore and the wheel past the
  heel end in the body's notch.
- **Heel, wheel in the neck** (`"fretboard_end"`): the wheel turns in the
  neck itself, in a recess at its very end, open to the top through the
  fretboard and out through the heel's end face; the body gets no notch.
  See *Spoke wheel in the fretboard's end* below.
- **Heel, wheel between the last two frets** (`"between_frets"`): the same
  recess in the last fret space instead, the neck's end left whole. See
  *Spoke wheel between the last two frets* below.
- **Heel, no wheel**: no bore can be routed there, so none is needed: the
  route runs right out through the heel's end, the rod's adjuster nut at
  the heel's end face (the whole rod lies in the route, `outside` 0), and
  the body gets no notch. It is turned with the neck off, as on a vintage
  Telecaster.
- **Headstock, wheel**: the wheel sits in an open trough behind the nut
  (seat), the head's length + 4 mm long and its width + 2 mm wide, 15.5
  mm deep, with no cover. The headstock's root by the nut must leave
  `TRUSS_ROD_MIN_FLOOR` under it: an angled headstock is only its
  thickness (16 mm) deep there, so a wheel needs a flat headstock (set
  down, 20 mm) or a thicker one; otherwise the build stops and says so.
- **Headstock, no wheel**: the key reaches the adjuster through a hole
  along the rod's axis, and a router can cut only its open start: a notch
  `truss_rod_key_hole_diameter` (8 mm) wide, the head's length + 2 mm
  long, down to the axis plus the key's radius (11.5 mm; `access_diameter`,
  `TrussRodChannel.adjuster_boundary`) — a trough for the head would
  break through an angled headstock's root. The adjuster lies in the
  route, its end at the route's start, so the whole rod does (`outside`
  0). It is covered behind a shelf nut and open behind a slotted one;
  `Neck_top.nc`'s notes say to drill any longer hole on by hand.

### Spoke wheel in the fretboard's end

`truss_rod_spoke_wheel="fretboard_end"` (heel adjustment only) lays the
rod's spoke wheel in a recess cut through the end of the fretboard and
down into the neck (`TrussRodChannel.wheel_recess`), so it is turned
from above with the neck on and the body stays whole. From the rod toward
the neck's end:

| Part | Setting | Default |
| --- | --- | ---: |
| Sleeve joining the wheel to the rod, from the route's end to the wheel | `truss_rod_sleeve_length` | 12 mm |
| The sleeve's hole (a slot under the fretboard), for an 8 mm sleeve | `truss_rod_sleeve_diameter` | 9 mm |
| Wheel, along the neck | `truss_rod_nut_length` | 6 mm |
| Wheel's diameter | `truss_rod_nut_diameter` | 15 mm |
| Recess, along the neck | `truss_rod_access_length` (empty: the wheel and 1 mm either side) | 8 mm |

The recess is `WHEEL_GAP` (1 mm) wider than the wheel each side (17 mm)
and 0.5 mm deeper than its underside (15.5 mm below the glue face); the
round corners a 6 mm cutter leaves in it keep clear of the wheel. The
wheel stands 1 mm behind the recess's front, 1 mm short of the neck's end.

The neck runs on past the last fret only `heel_length` (4 mm), too little
for it, so it is made longer where it must be
(`Prototype001Parameters.neck_end_length`): the recess, and at least
`MIN_WHEEL_FRET_WOOD` (3 mm) of board between it and the last fret's slot,
however the fret leans — 11.3 mm on the default guitar. The neck pocket and
the body, placed from the heel's end, move with it; the scale and the
bridge stay. The fretboard always runs to the heel's end, square or round
(`fretboard_end` is then not asked).

`Neck_top.nc` cuts the recess with the rest of the route (`Truss-rod spoke
wheel recess`), on out through the heel's end (but not into a neck-through's
body), and `Fretboard_outline.nc` follows it as part of the board's outline
(`TrussRodChannel.notched`). The FreeCAD model, the plan view, the plan DXF
(`TRUSS_ROD_ACCESS`), the neck's drawing and the quick 3D model show it. It
is refused with a rod adjusted at the headstock or laid in from the back,
with a heel too thin to leave `TRUSS_ROD_MIN_FLOOR` under it, and with a
recess shorter than the wheel and its room. In the web app, choosing it sets
the adjustment to the heel.

### Spoke wheel between the last two frets

`truss_rod_spoke_wheel="between_frets"` puts that recess in the middle of
the last fret space, closed all round: the neck ends where it does without
a wheel in it (`heel_length` past the last fret), and so the pocket and the
body stay where they are. The sleeve and the wheel are set as above.

A fret space there is short: on a 609.6 mm scale the slots of frets 23 and
24 leave 8.46 mm. So the recess is only `LEAST_WHEEL_GAP` (0.5 mm) longer
than the wheel at either end, 7 mm for a 6 mm wheel, and 1.5 mm wider at
its sides (18 mm; `wheel_room`), which keeps the round corners a 6 mm cutter
leaves clear of the wheel. At least `MIN_WHEEL_SPACE_WOOD` (0.7 mm) of board
must be left beside each slot, or the design is refused, with the longest
wheel that fits:

| Scale, frets | Between the last two slots | Wood by each slot, 6 mm wheel |
| --- | ---: | ---: |
| 609.6 mm, 24 | 8.46 mm | 0.73 mm |
| 647.7 mm, 24 | 9.03 mm | 1.01 mm |
| 647.7 mm, 22 | 10.21 mm | 1.60 mm |
| 863.6 mm, 21 | 14.67 mm | 3.83 mm |

Slanted frets take from that room as far as they lean over the recess's
width. Walls that thin want their frets pressed in, not hammered, as
`Fretboard_outline.nc`'s notes say: that program cuts the hole (`Truss-rod
spoke wheel recess`) before the board's outline. A marker at the last fret
would lie in the hole and is left out (`marker_frets`).

The web app draws the route by itself on *Design › Neck*
(`render.svg.truss_rod_view`), this recess and its wheel enlarged with it.

### Low-profile rod

`truss_rod_profile="low_profile"` routes for a low-profile two-way rod,
as StewMac's and Hosco's Hot Rod Low-profile (a straight 1/4 × 3/8 in
channel measured from the fretboard's glue face, adjusted with a 4 mm hex
key; others, such as Next Gen's Low Pro at 6.25 × 9.25 mm, fit the same
channel): one straight channel `truss_rod_low_profile_width` ×
`truss_rod_low_profile_depth` (6.35 × 9.5 mm), with no step or pocket,
its adjuster centred in it (axis 4.75 mm down). It leaves 1.5 mm of wood
under it on the default 17 mm neck, so it needs no thicker neck at the
headstock. `"auto"` fits it no spoke wheel: at the heel its adjuster sits
at the heel's end face, at the headstock it is reached through the key's
notch.

Both adjuster openings are on by default and can be left out:
`truss_rod_sleeve_bore=False` drops the heel sleeve's bore (or slot) from
the model and the G-code (the body's notch for the head stays), and
`truss_rod_trough=False` leaves the headstock trough unrouted (without a
spoke wheel, the key's notch), and with it its cover; the web app then
hides `truss_rod_key_hole_diameter`.

The neck G-code runs each part of the route a tool radius (3 mm) on over
its neighbour — the step over the channel's end, the pocket over the
step's, the channel's end over the step — and the pocket as far on toward
the adjuster (the sleeve's bore, or the trough). A round cutter leaves its
radius in every corner; this way no corner stands into the rod's square
step and block, at the cost of a few millimetres cut a little deeper than
the neighbour. Only the channel's anchor end is cut as drawn. The FreeCAD
model shows the route as designed.

The FreeCAD script cuts the step, pocket and trough as rows of boxes no
longer than 5 mm, which keeps FreeCAD's `check(True)` clean where their
walls cross the lofted neck top.

## Vintage rod laid in from the back

`truss_rod_install="back"` lays the rod in the vintage Fender way: from
the neck's back, before the back is carved, under a walnut strip (the
"skunk stripe") and a walnut teardrop plug, instead of from the top under
the fretboard (`"top"`, the default). A one-piece neck
(`fretboard_one_piece`), whose top is its playing surface, always lays it
in so (`truss_rod_from_back`), whatever `truss_rod_install` says. `geometry.neck.VintageTrussRod`
holds it:

| Part | Size |
| --- | --- |
| Rod (`VINTAGE_ROD_DIAMETER`) | Ø 4.76 mm (3/16 in), made to the neck's length |
| Channel | `truss_rod_width` (6 mm) wide, from the nut seat's end (`nut_seat_length` behind the nut, where the top starts down onto the headstock's face) out through the heel's end; a bullet rod's along the neck's straight back alone (`VintageTrussRod.channel_start` to `end`), a `BULLET_BORE_DIAMETER` (5 mm) bore from its trough, or its hole drilled under the nut, on into it |
| Rod's axis | `VINTAGE_ROD_END_DEPTH` (4 mm) below the glue face at both ends, `VINTAGE_ROD_BOW` (2.5 mm) deeper in the middle, a parabola between |
| Walnut strip | the channel's width, from the rod's back side to the carved back, from the plug's narrow end to the heel's end; a bullet rod's the channel's length |
| Teardrop plug | `VINTAGE_PLUG_WIDTH` × `VINTAGE_PLUG_LENGTH` (11 × 30 mm): round over the anchor, narrowing to the channel; its floor flat at the rod's back side where that lies deepest under it |

The channel is curved like Fender's: the rod lies deeper toward the
back in the middle, so tightened it pulls straight against the wood
toward the fretboard, against the strings' pull. With
`truss_rod_adjustment` "heel", as Fender's first, it is adjusted at the
heel, its nut at the heel's end face, turned with the neck off, and
anchored at the headstock under the teardrop plug.

With `truss_rod_adjustment` "headstock" it is the 1970s "bullet" rod
(`VintageTrussRod.adjusted_at` "headstock"): its channel along the neck's
straight back alone, where the back is the neck's own profile right
across (`geometry.neck.straight_span`: past the headstock's root, its
volute or its drawn neck line, and short of the heel's lead-in or its
drawn neck line), closed at both ends, not routed into the roundings nor
out through the heel (`VintageTrussRod.open_at_heel`); the rod anchored
in its heel end under the walnut, its threaded end reaching the trough
through a `BULLET_BORE_DIAMETER` (5 mm) bore drilled from the headstock,
out of the trough along the rod's axis into the channel's end
(`VintageTrussRod.bore_length`); and its bullet nut, `BULLET_NUT_DIAMETER` x
`BULLET_NUT_LENGTH` (5/16 x 1/2 in), ahead of the channel's start, behind
the nut, in a trough cut from the top into the headstock's face
(`TrussRodChannel.adjuster_boundary`: 1 mm clear round the nut, half its
diameter and 0.5 mm below its axis, `BULLET_KEY_ROOM` (6 mm) on ahead of
it for the 3/16 in key), so it stands proud of a set-down face as on a
'70s neck. There is no plug: the walnut strip runs the channel's whole
length. `Neck_top` cuts the trough into the finished face
(`Truss-rod bullet trough`), FreeCAD cuts it and the bore from the neck
and makes no plug, and the trough keeps 3 mm from the tuner holes. The
build checks the bore keeps `VINTAGE_ROD_WALL` under the top too.

With `truss_rod_bullet_drilled` the bullet nut lies under the nut instead,
in a `BULLET_HOLE_DIAMETER` (8.5 mm) hole drilled by hand along the rod's
axis from the nut seat's end on for the bullet's length
(`TrussRodChannel.bore`: a sleeve's bore at the nut, `sleeve_length`
behind the route's start); the rod starts that much later, still 1 mm
into the bullet (`BULLET_SEAT`), and lies `BULLET_HOLE_WALL` (0.25 mm)
deeper than the hole's half, 4.5 mm at its ends, so a skin of wood stays
over the hole under the glue face (the fretboard, or the nut, covers it
should it break; lowering the rod further would thin a slim neck's
walnut below `VINTAGE_STRIP_MIN`). Only the hole's start is routed behind
the nut, open to the top: the hole's width and `BULLET_NUT_LENGTH` + 1 mm
long, down to its floor (a key's notch, `access_diameter`, which need not
hold the head), so the bullet goes in through it and is slid home, and
the key after; its floor is the hole's round, as on a '70s Fender.
`Neck_top` cuts it to the rod's axis (`Truss-rod bullet hole start`) and
`Neck_top_bullet` its round floor with the ball nose; FreeCAD cuts it to
the axis and the hole on from its far end, the round floor with it.

`vintage_truss_rod` refuses it with a spoke wheel
(`truss_rod_spoke_wheel` `"yes"`; `"auto"` fits none), a low-profile rod,
an angled headstock (it is a Fender's, behind a flat one), a headless neck
or a neck run through the body. The web app sets the first three for it
as it is chosen, or as a one-piece neck is (`VINTAGE_ROD` in
`site/app.js`: the spoke wheel to auto, the standard rod, the headstock
flat), and goes back to the rod routed from the top (and a fretboard of
the neck's own) when one of them is set otherwise: the last choice wins. The build checks it against the carved
neck (`_checked_vintage_rod`): at least `VINTAGE_ROD_WALL` (1.5 mm) of
wood over its anchor end, and at least `VINTAGE_STRIP_MIN` (3 mm) of
walnut over the rod everywhere, once the back is carved; a thinner neck is
refused with the place it gets too thin. The Telecaster style's neck
(17 mm at the first fret, 19 mm at the twelfth) leaves 3.1 mm at its
thinnest, near the fifth fret. The Stratocaster neck template's rod is
adjusted at the headstock: set `truss_rod_adjustment` to `"heel"` with
it.

`truss_rod()` still returns the rod's plan as a `TrussRodChannel`
(`routed_from="back"`, from the rod's start to the heel's end), for what
must keep clear of it; nothing of it is cut from the top, and
`truss_rod_fit` asks for no stock rod. The FreeCAD model cuts the channel
(a side profile of its ceiling swept across its width) and the teardrop
from the neck's back and adds the walnut as objects of their own,
`TrussRodStrip` and `TrussRodPlug`, the uncut neck's wood from the rod's
back side to the back; the rod's own space is left empty. The plan view
draws both dashed, and the plan DXF on layer `TRUSS_ROD_WALNUT`. The
G-code routes them from the back in `Neck_back_truss_rod.nc`, before the
back is carved (see [Neck and fretboard G-code](../cam/02_neck_and_fretboard_gcode.md#vintage-truss-rod)).

## Carbon fibre reinforcement

`neck_carbon_rods` sets two carbon fibre bars into the neck's top, one
each side of the truss rod, glued flush under the fretboard: they
stiffen the neck against bending and twist (`geometry.neck.CarbonRods`).
`neck_carbon_rod_size` picks the bars' section (`CARBON_ROD_SIZES`): 3.2 ×
6.35 mm (1/8 × 1/4 in, the default), 4 × 4 mm or StewMac's 3.2 × 9.5 mm
(1/8 × 3/8 in); "custom" takes `neck_carbon_rod_width` ×
`neck_carbon_rod_depth`. Each channel is `CLEARANCE` (0.1 mm) wider for
the epoxy.
They run from `neck_carbon_rod_start` (20 mm) past the nut for
`neck_carbon_rod_length` — empty, to where the heel flattens, clear of a
bolt-on neck's screws (387 mm on the default guitar, 537 mm on the bass)
— `neck_carbon_rod_offset` from the centerline: empty, beside the truss
rod's widest part along them with `CARBON_ROD_GAP` (3 mm) of wood between
(8.4 mm; 9.15 mm with a headstock-adjusted rod's pocket). Each channel
must leave `CARBON_ROD_FLOOR` (2 mm) of wood under it out to its edge,
along its whole length, and `CARBON_ROD_WALL` (2 mm) to the truss rod's
route and the neck's sides: StewMac's 1/8 × 3/8 in bars are refused in
the default 17 mm neck (0.2 mm left under them at the start).

`Neck_carbon_rods.nc` cuts the channels after `Neck_top` on the same
fixture with a 3 mm end mill (`CARBON_ROD_TOOL`; the main tool is wider
than they are), no finishing allowance, in 1.5 mm passes; its notes give
the bars' length to cut. The FreeCAD model cuts the channels from the
neck and shows the bars as an object of their own (`CarbonRods`); the
plan view dashes them under the fretboard.
