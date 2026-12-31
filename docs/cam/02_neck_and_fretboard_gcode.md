# Neck and fretboard G-code

The neck and the fretboard need 3D work — the lofted neck back and the
radiused playing surface — so `cncguitarwizard.cam` adds a small surfacing
layer on top of the 2.5D operations used for the body. It is still pure
Python: the surface is a height function `z(x, y)` in the machine frame,
`build_offset_grid` turns it into the *tool-tip surface* (the classic
drop-cutter: how low a flat or ball-nosed tool may go at each grid node
without any part of the tool cutting below the part), and the raster passes
sample that grid.

## Tools

| Tool | Used for | Defaults |
| --- | --- | --- |
| 6 mm flat end mill | index pins, truss-rod channel, headstock face, tuner marks, neck roughing, both outlines | as the body |
| 6 mm ball nose | neck back finish, fretboard radius (or the flat end mill, `fretboard_radius_tool`) | same feeds, `tool_tip="ball"` |
| 1 mm end mill | inlay pockets, a slotted nut's slot, the inlay pieces | `inlay_spindle_speed` (30 000 rpm), F300, plunge F100, at most `inlay_step_down` (0.2 mm) per pass, so it does not snap — both set in the machining form |
| 0.6 mm fret-slot cutter | fret slots | `fret_slot_spindle_speed` (30 000 rpm), `fret_slot_feed_rate` (F300), plunge F100, at most `fret_slot_step_down` (0.2 mm) per pass, so the thin cutter does not snap — all three set in the machining form |
| `nut_jig_tool_diameter` (0.6 mm) cutter | the nut-slot jig, slots and outline | the fret-slot cutter's speed, feeds and step-down |

Every program states its tool in the header, and its file name too
(`Neck_back_finish_6mm_ballnose.nc`, `Fretboard_slots_0.6mm_flathead.nc`;
the tables below name the programs alone). The machine has no tool
changer, so after each change the operator re-touches Z on the blank top;
X/Y zero stays at index pin 1 and every program still starts with the
pin 1 → pin 2 → pin 1 check.

## Neck (`NeckMachiningParameters`, five programs, eight laminated, seven scarf)

The blank's top face is the fretboard glue plane, and it is as thick as the
neck and headstock need — their deepest point below that plane — unless
`blank_thickness` asks for more. The neck itself needs 20 mm (the heel), so
a flat headstock (set down to end 20 mm below the fretboard) comes from a
plain 20 mm plank. An angled one needs more (8 degrees: 36.6 mm; a 197 mm
six-in-line at 8 degrees: 42.9 mm), and the blank is chosen with
`blank` (the web form's machining `neck_blank`):

1. `"solid"` (the default): one plank that thick, cut by the five programs
   below.
2. `"laminated"`: the neck is cut from its own 20 mm plank first, and a
   block is glued under the headstock end afterwards
   (`NeckMachiningPlan.headstock_block`: from where the headstock's back
   first falls below the plank to just past the tip, short of the tip's
   dowel; the headstock's width plus room for the outline cut; as thick
   as the plank — usually cut from the same wood — or thicker when the
   headstock needs it). The headstock then gets programs of its own:

   | Order | Program | Setup | Contents |
   | --- | --- | --- | --- |
   | 1 | `Neck_index_pins.nc` | glue face up | Both dowel holes through the plank |
   | 2 | `Neck_top.nc` | glue face up | The truss-rod route only |
   | 3–4 | `Neck_back_rough.nc`, `Neck_back_finish.nc` | flipped, Z zero on the plank's back | The neck's back from the block's start to the heel |
   | — | glue the block on | | |
   | 5 | `Headstock_top.nc` | glue face up, the neck end on a spacer as thick as the block, long dowels | The headstock face and tuner marks |
   | 6–7 | `Headstock_back_rough.nc`, `Headstock_back_finish.nc` | flipped, Z zero on the block's underside | The headstock's back and root through the full thickness |
   | 8 | `Neck_back_outline.nc` | same | The whole outline, through both layers |

3. `"scarf"`: the headstock is glued on at its angle first with a scarf
   joint (`NeckMachiningPlan.scarf`, a `ScarfJoint`), and the glued blank
   is cut from its break line. The neck's plank is sawn across at the
   headstock's angle; the offcut, turned over, is glued by its longer
   face onto the slope as the headstock piece, its sawn face level with
   the neck's face, which is planed flat once it has cured. The piece
   carries `SCARF_ALLOWANCE` (1 mm) on both faces, so it is the plank's
   own thickness unless the headstock needs more. With the defaults that
   is one 20 mm plank: the slope runs from 132 mm in front of the nut
   (under the fretboard) to 11 mm behind it, and the piece ends 8 mm
   past the tip, 40.7 mm below the neck's face. `Neck_index_pins`' notes
   give the cut (measured from the plank's heel end), the glue-up and the
   riser:

   | Order | Program | Setup | Contents |
   | --- | --- | --- | --- |
   | 1 | `Neck_index_pins.nc` | Neck face up, the neck piece on a riser (23 mm) so the headstock piece hangs clear, the gap under its far end packed | X zero on the break line, where the planed face turns down onto the piece; Y zero on the centreline; Z zero on the face. Three dowels: one either side of the neck beside the break (clear of the back's carve, mirrored about the centreline) and one beyond the heel, through the plank and `PIN_SOCKET_DEPTH` (10 mm) into the riser, which holds them for both faces |
   | 2 | `Neck_top.nc` (and its companions) | same | As a solid blank's, but the face gets only its finishing pass, 1 mm into the piece and over the waste beside it too (the wedge under it lies on that), so the break falls exactly behind the nut's seat |
   | 3–4 | `Neck_back_rough.nc`, `Neck_back_finish.nc` | Flipped onto the riser, an 8° wedge under the headstock's face; Z zero on the plank's back | The neck's back from the slope's foot to the heel |
   | 5–6 | `Headstock_back_rough.nc`, `Headstock_back_finish.nc` | Same fixture, Z zero 20.7 mm above the plank's back (level with the piece's far end) | The headstock's back and root. The roughing cuts only where the piece stands (`raster_rough`'s `stock`). The waste beside the headstock comes down to a skin on its face, not on the glue plane |
   | 7 | `Neck_back_outline.nc` | Same Z zero | The outline, from the skin on the headstock's face down to the riser |

   Every program's work zero is the break line (`Setup.work_zero`), so
   each one checks all three dowels before the spindle starts. A
   neck-through blank is refused: glue a block under its headstock
   instead. A flat headstock needs no scarf.

The index-pin program's notes, `build.json` (`stock.Neck.blank`,
`stock.Neck.laminated`, `stock.Neck.scarf`) and the web app's summary give the blank; a solid
blank's notes also offer the laminated way. Two dowels sit in the waste
beyond the headstock tip and beyond the heel, on the centerline;
`index_pin_distance` in the machining form sets how far past each end
(from the end to the dowel's centre), for the fretboard's too.

| Program | Setup | Contents |
| --- | --- | --- |
| `Neck_index_pins.nc` | glue face up | Both dowel holes through the blank |
| `Neck_top.nc` | glue face up, on dowels | Truss-rod channel; the 8° headstock face, only the headstock's own shape (the waste beside it stays, `keep_waste`): a groove along its edge, then Z-limited roughing plus a finishing raster inside it with the flat tool, its centre stopping the tool's radius short of the nut's seat so its edge cuts the face from the seat's end; the truss rod's step and pocket at its adjusting end, each run 3 mm on over its neighbour so no round corner is left for the rod's square blocks (and a headstock-adjusted rod's access trough, unless `truss_rod_trough` is off in the headstock face; the heel adjuster's sleeve as a 9 mm slot down to the bore's floor, under the fretboard — or, with `truss_rod_sleeve_routed` off, a bore to drill by hand, as the notes say); 0.5 mm centre marks for the six tuner holes, or on a flat headstock (`headstock_angle` 0) the holes themselves, bored right through |
| `Neck_top_small_holes.nc` | same fixture and zero, the small drill (`small_hole_tool_diameter`) | A locking nut's screw pilots, and a truss-rod cover's in the headstock face (1.5 mm, 8 mm deep, from the face): drilled to size and depth where the drill is no wider than them, else started 2 mm deep as a guide to drill on by hand (the default 3 mm drill); only with a locking nut or a cover (not on a laminated neck's face, cut later). And the truss-rod route (channel, step, pockets, sleeve slot, trough) where the flat end mill is too wide for the channel (an 8 mm one for a 6 mm channel): the small end mill cuts it all, here after the face, or in `Neck_top` itself where the glue face has nothing else (a laminated neck); a vintage rod's from the back likewise |
| `Headstock_engraving.nc` | same fixture and zero as `Neck_top` (with a laminated blank: right after `Headstock_top`), V-bit | The headstock lettering (`headstock_engraving_text`) and the lines drawn on the face (`headstock_engraving_lines`), each line in 1 mm passes to `headstock_engraving_depth` below the finished face, following its angle; only with either |
| `Neck_back_truss_rod.nc` | flipped about the centerline, Z zero on the blank's back | Only with a vintage truss rod (`truss_rod_install` "back"): its plug's teardrop and its curved channel, then the rod and walnut glued in (see below) |
| `Neck_back_rough.nc` | flipped about the centerline | First a groove along the outline down to the skin (`cut_groove`), then Z-limited roughing of the neck back and headstock back inside it, both in layers of at most `neck_step_down` (0: `step_down`, 3 mm), the rows 60 % of the tool apart and joined in the cut where the next is near (`raster_rough`'s `link_distance`) |
| `Neck_back_finish.nc` | same, ball nose | Finishing raster along the neck, 0.75 mm step-over (≈ 0.023 mm scallop); only where the back lies below the blank's planed back (`raster_finish`'s `top`): a heel and a flat headstock whose backs are that plane (a Stratocaster's, both 18.6 mm below the glue face) are left as planed, not traced; one standing higher than the other is milled down to it. So is the plane's edge: where the ball would only rest on it from beside the heel, its tip below the plane (`face_tips`, `raster_finish`'s `face`), the wood the roughing left there stays sharp-cornered, as roughed, for the outline to cut. Every pass runs on a row of the drop-cutter grid (the carve a whole number of steps across), none interpolated across the heel's wall into its side. The roughing likewise leaves what lies within 0.01 mm of a layer (`REST_TOLERANCE`). In eco mode (`eco_mode`) it runs only where the end mill left wood, its runs taken nearest first and linked in the cut (see the body programs' *Eco mode*) |
| `Neck_back_outline.nc` | same, flat tool | Plan outline through the 2 mm skin, six tabs |

**The ball nose alone.** With `back_cut` "ball" (the machining form's
`neck_back_cut`) the back is one program, `Neck_back.nc` (and on a
laminated blank `Headstock_back.nc` for the headstock's), the ball nose
doing both: Z-limited roughing in layers no deeper than its step-down
(`neck_step_down`, or with it at 0 `ball_step_down`, 3 mm) at the roughing step-over (60 %), then in the same program the
same finishing raster as `Neck_back_finish.nc` — no tool change and no Z
to re-touch between them, in about the same time.

**The waste stays.** Only the neck is carved: of the waste round it just
the groove is cut, `GROOVE_ALLOWANCE` (0.5 mm) wider than the wider of the
two cutters (6.5 mm) and that far off the outline, so the outline's own cut
takes the last half millimetre and the ball nose reaches the neck's edge.
Beyond it the blank is left whole (`keep_waste`), stiffer than a skin, and
no pass goes there; a finishing pass ends before a wall of it instead of
climbing it. The groove's walls stand right beside the cutters: they must
stick out of the collet at least as far as it is deep (the notes say how
deep). A neck 126 minutes in its back's two programs when the waste was
carved away as wide as the headstock takes 71.

**The blank's size.** The size the notes and the summary give leaves
`flat.stock_margin` (35 mm) of waste round the neck to clamp. The least
(`NeckMachiningPlan.least_stock`, `StockBounds.least`), enough for a blank
held by vacuum, tape or screws in the corners beside the headstock's tip
(the waste there is left whole on both faces), is told beside it:
the neck and the groove round it, and `stock_edge_margin` (8 mm) of wood
past each dowel's hole, with how far the dowels' line lies from either
edge, as a headstock with its tuners on one side is not in the middle. No
waste is left at the widest point then. A scarf blank has only its cut
sheet's.

The back height function is the back the model is lofted through
(`geometry.neck.neck_loft_rows`) over the neck and behind the nut, where
the headstock's flat back turns into the neck's round one, the angled
headstock back plane over the rest of the headstock, and a **skin** level
everywhere else: the carve never
goes closer than `skin` (2 mm) to the glue plane, so the neck stays
attached to its waste frame, and the last 1–2 mm of the back curve at the
edges — where the D profile meets the fretboard side almost vertically — is
left for the outline cut and hand fairing. So the plot's deepest cut is
2 mm short of the blank, and the neck comes out with its edges square 2 mm
high, to be rounded into the back by hand; `Neck_back_finish`'s and
`Neck_back_outline`'s notes say so. The outline pass cuts just
the skin, lifting over the tabs.

An angled headstock's tuner holes are **not** drilled: they must be
perpendicular to its face, which a 3-axis machine cannot do with the blank
flat. The program leaves a 0.5 mm centre mark at each position on the
milled face for a drill press with an 8° wedge. A flat headstock's
(`headstock_angle` 0) stand square to the blank: `Neck_top.nc` bores them
at `tuner_hole_diameter` (*Tuner bass 1 hole*), from the face to
`through_overshoot` (0.5 mm) past the headstock's back, into the
spoilboard, or in a blank thicker than the headstock to be opened by the
back's programs. Only where the flat end mill is wider than the holes are
they marked there too, and drilled straight through by hand. Other
simplifications: the nut shelf is a
straight 5 mm ledge (the model's U-shaped trim is not machined), and the
spoke-wheel access pocket is not modelled. A pointed volute
(`headstock_pointed_volute`) lies under the lofted back, so the back's
programs cut it, and the blank is as thick as it needs; a drawn root
(`headstock_root_style`) and a drawn heel are in the loft.

### Vintage truss rod

With `truss_rod_install` "back" (see [Truss rod](../geometry/08_truss_rod.md#vintage-rod-laid-in-from-the-back))
`Neck_top.nc` cuts nothing of the rod, and `Neck_back_truss_rod.nc` comes
before `Neck_back_rough` (or `Neck_back`): the blank flipped onto its
dowels, Z zero on its back, the flat tool routes the teardrop for the
walnut plug down to the plug's floor, then the channel along the
centreline from its start out through the heel's end, back and forth in
layers no deeper than its step-down, each no deeper than the channel's
curving ceiling, so the last follows it (2 mm steps along it). The
default 20 mm blank's channel is 18.4 mm deep at its ends and 15.9 mm in
the middle: the cutter must reach that deep, as the notes say. A cutter
narrower than the channel runs it in lanes. The notes then say to lay in
the rod, glue in the walnut strip and plug (their sizes given, a
millimetre proud), let them cure and plane them flush with the blank's
back; the back's programs carve them with it, the blank back on the same
dowels. A 1970s bullet rod, adjusted at the headstock, has no teardrop,
and its channel lies along the neck's straight back alone, so
`Neck_back_truss_rod.nc` comes after `Neck_back_rough`, before
`Neck_back_finish` (`NeckMachiningPlan.back_truss_rod_after_rough`; with
`back_cut` "ball" first, as above): the same fixture and Z zero, its
layers below the roughed back, following it down, so the cutter makes
fewer passes than from the blank's flat back. The channel is closed at
both ends, short of the headstock's root and the heel's rounding (the
cutter's round end at each, the rod anchored in the heel end). The notes
say to drill the 5 mm bore from the headstock, out of the bullet's
trough along the rod's axis into the channel's end, to lay in the rod
through it, to glue in the strip its whole length, its ends rounded to
the channel's, and to trim it flush with the roughed back:
`Neck_back_finish` carves it with the back. `Neck_top` cuts the bullet's
trough behind the nut into the finished headstock face (`Truss-rod
bullet trough`, after the face), where the bullet nut is threaded onto
the rod once the walnut is in. With `truss_rod_bullet_drilled` it cuts
only the start of the bullet's hole there (`Truss-rod bullet hole
start`, 8.5 mm wide and 13.7 mm long), down to the rod's axis, and
`Neck_top_bullet.nc` follows on the same fixture with the ball nose
(`NeckMachiningPlan.bullet_floor`): the hole's round floor under the
start, the Fender way, in rows along the neck on every grid row (the
floor steepens toward the axis at its sides), each run only where it
cuts below `Neck_top`'s flat floor (its `rest`), the ball's round ends in
the start's ends; the hand drill takes the nut end's round on with the
hole. A ball nose as wide as the hole cannot go down into it:
then the flat end mill cuts the start to its floor, flat.
`Neck_back_truss_rod`'s notes say to drill the 8.5 mm hole by hand out of
it along the rod's axis under the nut, the bullet's length, then the 5 mm
bore on from it into the channel, the bullet put in through the start.

### One-piece neck

With `fretboard_one_piece` the board is cut into the neck's own blank, and
there are no `Fretboard_` programs (the inlay pieces and the nut-slot jig
stay). The blank reaches the fretboard's blank (`fretboard_blank_thickness`,
the board's 6 mm by default) above the neck's glue face — 24.6 mm for a
Stratocaster's 18.6 mm
neck — and the index pins and the outline go through all of it. Right
after `Neck_index_pins` come the fretboard's own programs, on the neck's
dowels and work zero, Z zero on the blank's top: `Neck_fretboard_radius`,
`Neck_fretboard_inlays`, `Neck_fretboard_slots` (and
`Neck_fretboard_scallops` on a scalloped board), each just as the board's
own would be (`plan_fretboard_machining` with the neck's `origin`). Then
`Neck_top`, Z zero still on the blank's untouched top beside the board:
first what the board's outline program cuts at the nut (a locking nut's
shelf, a slotted nut's slope), then everything round the board milled
6 mm down to the glue face — the nut's seat, the headstock's face and its
root where it widens past the board, the heel past the board's end — in
one pocket round the neck's outline with the board left standing as an
island (the waste beside the neck, where the board takes up its whole
width, left whole), then the headstock's face and tuner marks as usual,
6 mm deeper. Where the board runs on over the nut's seat (a slotted or
zero-fret nut's lip and slope, a locking nut's shelf), the face's cutter,
which stops its radius short of the seat on every neck, never mills the
board's end down to the glue face; where a leaning (fanned or slanted)
seat ends sooner, the board is sampled standing there, a grid cell past
the seat, and holds the cutter up. The truss rod goes in from the back (`Neck_back_truss_rod`,
as above), and the back's programs are those of the glued neck, Z zero on
the blank's back.

### Carbon fibre reinforcement

With `neck_carbon_rods` (see [Truss rod](../geometry/08_truss_rod.md#carbon-fibre-reinforcement))
`Neck_carbon_rods.nc` follows `Neck_top`: the two bars' channels, 3.3 mm
wide and as deep as the bars, cut with a 3 mm end mill (no finishing
allowance, 1.5 mm passes) on the same fixture and work zero. Glue the
bars in with epoxy, flush with the glue face, before the fretboard.

### Neck-through

A neck-through blank (`geometry.neck_through`) runs from the headstock tip
to the body's tail and is exactly as thick as the body. A headstock
deeper than that always gets a block glued under it, as a laminated blank
does (`blank` "solid" too: no one plank can be thicker than the body it
runs through), as thin as the headstock needs but at least
`NECK_THROUGH_BLOCK` (10 mm): the outline is cut through both. The notes
say how deep the headstock is, as one a little flatter or thinner may need
no block. A `blank_thickness` over the body's is refused.
Its outline is the neck and the body's centre block joined
(`NeckThrough.plan`); the dowels go beyond the headstock tip and beyond
the block's tail. The back is carved only across the neck and headstock
and only up to where the body begins (the block's back is the blank's);
`Neck_back_outline` then cuts the whole outline full depth, the waste
beside the block too, with tabs. The block's own features — pickup and
bridge routes and holes, a heel-adjusted truss rod's access notch, its
share of a carve, its edges and any rear cavity reaching it — are cut by
the body's programs (`plan_body_machining` with the neck's `fixture`, no
outline cut) on the same dowels: `Neck_block_top` and the like with the
top face up, `Neck_block_back...` after the neck's back. A one-piece
instrument (`neck_joint` "one_piece") is cut the same way, its "block"
the whole body (`Neck_body_...`), with no wings. The wings get
the body's programs each on its own blank (`Wing_bass_...`,
`Wing_treble_...`), their dowels on a line along each wing's middle.

## Fretboard (`FretboardMachiningParameters`, five programs and the inlay pieces)

Z zero for every fretboard program is the blank's own top, as for the
first: after `Fretboard_radius.nc` it is left only round the board (the
radius is cut over the outline's bounds and the tool's radius past them),
so re-touch Z there after each tool change, not on the radiused surface:
that falls away either side of the crown (and a thicker blank's crown lies
lower by what it has over the board), and touched there every cut would go
that much too deep.
Each fret slot starts `slot_overshoot` (1 mm) past the board's edge: the
cutter rapids down to 1 mm over the radius there and feeds in one pass at
a time. Blind slots (`fret_slot_end_inset`) stop that far short of each
edge instead, the cutter's edge with them (its centre a further radius
in), going down into the board at the ends one pass at a time; the
program's notes say how far to nip each fret's tang back at both ends.

The board is a flat blank as thick as the board (6 mm; `blank_thickness`
for a thicker one), glue face down,
on two dowels beyond the nut and beyond the end. Everything is cut from
the top in one fixturing.

**The blank.** Left to the build, it is the board's outline with
`flat.stock_margin` (35 mm) of waste on every side, lengthened where the
dowels need it (531 × 126 mm on the default board). The least one, the
outline cutter's width round the board and `stock_edge_margin` past each
dowel's hole (`FretboardMachiningPlan.least_stock`), is told beside it for a
blank held by vacuum or tape; the untouched top to set Z zero on is then
only at its ends. A bought blank is given instead (`blank_length`, `blank_width`; in the machining form
`fretboard_blank_length`, `fretboard_blank_width`), the board centred on
it; a board longer or wider than it is refused, naming both. Its
thickness (`blank_thickness`, form `fretboard_blank_thickness`) is the
board's own unless given (`blank_thickness_for`): the crown is then the
blank's own top, planed flat and to thickness first, and the cutter only
touches it down the middle, where a strip may be left to sand off. One
given must be at least the board's; the radius takes the rest off the
top, and where
the surface goes deeper than its cutter's step-down (a 10 mm blank
for a 6 mm board) `Fretboard_radius.nc` roughs it in layers first
(`Radius roughing`). A 540 × 70 blank takes the default board's dowels in
its 39 mm of waste at each end; a shorter one does not, and the build
says how long the dowels need it — then glue (or tape) it on a longer
carrier board (`carrier_thickness`, form `fretboard_carrier_thickness`):
the dowels go through the carrier past the blank's ends, drilled through
it into the spoilboard, and the index-pin program's notes give the
carrier's least size and how far it reaches past each end of the blank
(`FretboardCarrier`, `stock.Fretboard.carrier` in `build.json`, a row of
its own in the web summary). The outline then cuts into the carrier by
the through overshoot, so the board stays fixed on it. Where less than
the outline cutter's width and 2 mm of blank is left beside the board
(6.9 mm on a 70 mm blank), the outline program's notes say to fix the
blank down, for the tabs are not all that holds the board.

| Program | Tool | Contents |
| --- | --- | --- |
| `Fretboard_index_pins.nc` | flat | Both dowel holes |
| `Fretboard_radius.nc` | ball, or flat (see below) | 430 mm radius; the crown is the blank's top (`blank − 6` mm below a thicker one's), the edges 0.9 mm lower |
| `Fretboard_inlays.nc` | 1 mm | Twelve barbed-wire pockets 2 mm below the crown (ten one-piece knots with `barbed_wire_2`), each the marker rounded to the tool (see below); barbs narrower than the tool are left out |
| `Fretboard_slots.nc` | 0.6 mm | 24 slots that follow the radius across the board, 2.7 mm below the surface, in equal passes of at most `fret_slot_step_down` (14 of 0.19 mm at 0.2), 1 mm past each edge, at `fret_slot_spindle_speed` (30 000 rpm) |
| `Fretboard_scallops.nc` | ball | Only with `fretboard_scalloped`: the fret spaces from `fretboard_scallop_from_fret` on hollowed (`FretboardScallops`), the ball nose rastering along the neck over them on a grid `SCALLOP_GRID_SPACING` (0.5 mm) along it, drop-cutter (never below the surface), roughed first if deeper than the ball's step-down; after the inlays are glued in and levelled (it cuts through them) and the slots cut. A scallop tighter than the ball comes out shallower, and the program's notes say so |
| `Fretboard_outline.nc` | flat | A locking nut's shelf first, when the board runs on under it; then the tapered outline with square nut corners (`fretboard_nut_corner_radius`, 0 by default) and tabs |

A board already made is given another radius with
`Fretboard_radius_only.nc` (`plan_fretboard_radius`, *Radius only (NC)*
on the web app's *Design › Fretboard*): the radius alone, the board
frets out on the bed along X, with no index pins. Its work zero is the
centre of the board's end at the body, Z on the board's top there, the
nut end toward +X; the first pass starts there along the centre line,
then the passes run out to one side and to the other, every one
`RERADIUS_OVERRUN` (10 mm) past the board every way, past its edges at
the edges' depth. The crown comes down by `fretboard_blank_thickness`
(the board's thickness now) less `fretboard_thickness` (the thickness it
is cut to), or not at all with it empty, the edges as the radius falls;
deeper than its cutter's
step-down, it is roughed in layers first.

The ball nose cuts the radius, or with `radius_tool` "flat" (form
`fretboard_radius_tool`) the flat end mill, both programs alike: the
same passes 1 mm apart along the board, their depth worked out for
the cutter's shape (drop-cutter), so neither goes below the radius.
The ball nose leaves ridges of 0.04 mm alike all over. The flat end
mill cuts with its whole width where the board is nearly level: on a
430 mm radius it leaves under 0.03 mm along the middle and steps of up
to 0.08 mm at the edges (0.11 mm on a 305 mm one), and the index pins'
cutter stays in. The programs must be run with the cutter they name: a
flat end mill run on the ball nose's program cuts the edges 0.2 mm too
low, about a 375 mm radius for a 430 mm one. The scallops are the ball
nose's either way.

Under an R2 locking nut (see [Headstock](../geometry/06_headstock.md#locking-nut))
the outline runs 16 mm on past the nut line and a pocket mills that end
down to the nut's shelf, reaching past the board's sides and end so only
the wall at the nut line is left. `Neck_top.nc`'s notes say how to fit the
nut; its screws' pilots are drilled in `Neck_top_small_holes.nc` (through
the board's shelf by hand once it is glued on). A slotted Fender style nut (`nut_style` "slot")
gets its slot in `Fretboard_inlays.nc` (`Nut slot`, `nut_thickness` 3.5 mm
wide, `nut_slot_depth` 3 mm below the crown, closed behind by the board's
full-height lip, so the 1 mm inlay end mill cuts it); the outline runs on
`nut_thickness + nut_slot_lip + nut_slot_taper` (9.5 mm) past the nut
line, and `Fretboard_outline.nc` first steps the slope behind the lip
down to the glue face in 0.5 mm terraces (`SLOPE_STEP`) with the flat end
mill, to be sanded into one slope. The nut is glued in. With a zero fret
(`nut_style` "zero_fret") `zero_fret_gap` (3 mm or more) of board stands
between its slot and the nut's, the outline runs on 12.8 mm, and `Fretboard_slots.nc` cuts
the zero fret's slot on the nut line first (`Zero fret slot`).

## Inlay pieces (`Fretboard_inlay_pieces.nc`)

Barbed-wire and block markers get a sheet program of their own
(`plan_inlay_machining`, part `Inlays`); round dots do not, as they are
bought ready-made or cut from rod. Every marker becomes a piece, nested
in fret order, left to right in rows of up to 150 mm
(`INLAY_ROW_LENGTH`), each row behind the last, 3 mm apart beyond the
tool. The sheet is as thick as the pockets are deep (`inlay_depth`, 2 mm),
taped down on double-sided tape (the pieces have no tabs), show face up:
the pieces lie as on the board seen from above. The work zero is the
centre of the nested pieces, Z at the sheet top, and each piece is cut
through with the same 1 mm inlay end mill as the pockets.

Neither the pocket nor the piece can be sharper than that end mill: the
pocket keeps a tool-radius round in every corner the tool turns inside,
the piece in every corner cut into it. So both follow the marker outline
rounded both ways by the tool radius (`inlay_fit_outline`: grown and
shrunk back, then shrunk and grown back): the pocket's inner corners are
cut round where the piece's would stay full, and the piece is
`INLAY_FIT_CLEARANCE` (0.1 mm) smaller all round, so each piece drops
into its pocket. Glue the pieces in and level them with the radius.

Pointed tips and barbs narrower than the tool are left out of both, up to
`LOST_TIP` (four tool diameters) of each. A marker too thin over a longer
part, or thin between two wider ones (the path would run straight from one
to the other, past the marker), is refused with its fret's number
(`inlay_marker_outline`): draw it thicker. The program's own markers and
imported ones are drawn thick enough for a 1 mm tool.

A marker that leaves wood standing inside it (`InlayMarker.holes`, an
ankh's loop, a bullet hole, a yin and yang's dark half, a Viking symbol's dots) has that wood as an island in its pocket, the pocket cut
round it, and a hole in its piece, cut out first (``Inlay fret … , hole``)
while the sheet still holds the piece; both follow the hole rounded both
ways by the tool radius, the piece's hole `INLAY_FIT_CLEARANCE` larger
all round, so the piece drops over the island.

With slanted or fanned frets (`fret_slant_angle`, `bass_scale_length`)
each slot runs along its own line, still following the radius, and the
outline's nut end and far end lean with the first and last frets.

## Nut-slot jig (`Jig_nut_slots.nc`)

With `nut_jig` on, the guide for filing the nut's string slots (see
[the headstock's nut](../geometry/06_headstock.md#nut-slot-filing-jig))
gets a sheet program of its own (`plan_nut_jig_machining`, part
`Nut jig`). The jig stands on edge on the neck, so it is cut lying flat
as it stands seen from the bridge: the sheet's thickness
(`nut_jig_thickness`, 3 mm) is its length along the neck, X runs along
the nut's face with the bass end at +X, Y up from the fretboard, and the
work zero is the centre of the jig, Z at the sheet top. The sheet is
taped down on double-sided tape (the jig has no tabs).

One cutter does it all: `nut_jig_tool_diameter` (0.6 mm by default, the
fret-slot cutter's size) at the fret-slot cutter's speed, feeds and
step-down (`nut_jig_tool`), through the sheet and
`through_overshoot` (0.5 mm) on. Each string's slot comes first, while the
sheet holds the jig: lines along the slot, up and down a pass at a time,
the cutter's round end on the slot's floor and the top end running 1 mm
past the jig's top (`SLOT_RUN_OUT`). A slot no wider than the cutter is
one line, so it comes out the cutter's width; a wider one has a line on
each wall and as many between as keep the steps across under 0.8 of the
cutter (`SLOT_STEP_OVER`). Then the outline, legs and underside included.
The program's notes list each slot's width as cut and name the slots the
cutter is too wide for, with the cutter that would cut each its own width
(0.3 mm for a .010 string); a cutter that small reaches through only a
thin sheet (about 1.5 mm). A cutter at least 1.4 mm wide is refused: it
cannot cut the 1.5 mm corners the board's edges sit in.

## Checks

Tests verify that the ball finish never puts the tool below the sampled
neck-back mesh (within 0.1 mm at the steep edge zone), that roughing never
goes below the tip surface or the skin, that slots follow the radius, and
that pins lie in the waste. As with the body: run every file through a
simulator or air-cut it before the first blank, and expect to tune feeds.
