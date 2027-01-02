# Changelog

## Unreleased

### Changed

- Each browser tab has a design of its own: a tab opened beside another
  starts on a new design instead of the other's, and neither changes what
  the other comes back to when reloaded. With no other tab open the last
  design is still put back.
- The summary and the `_index_pins` programs tell the least neck, body and
  fretboard blank the cuts and the dowels need, for one held by vacuum,
  tape or screws in waste no program cuts, beside the one with 35 mm (a
  body's 15 mm) of waste for clamps all round, which was called the least:
  a neck's 662 x 89 mm, say, where that is 680 x 145. The notes say where
  the dowels go on it.
- The neck's back no longer carves the waste beside it away: a groove is
  cut along the outline, 6.5 mm wide with 6 mm cutters, and only the neck
  inside it is roughed and finished. It was a rectangle as wide as the
  headstock, down to the skin and then finished with the ball nose. The
  roughing's rows are joined in the cut where the next is near, as a
  carved top's are, and the finishing's end before a wall instead of
  climbing it. A bolt-on neck's back takes 71 minutes instead of 126, its
  surface the same. The ball nose no longer meets wood the end mill left
  full height beside the headstock and the heel. The notes say how far the
  cutters must stick out of the collet, the groove's walls beside them.
- The headstock's face is milled in the headstock's own shape, a groove
  along its edge first, not as a rectangle round it. On a wide headstock
  that is a third off the cutting there. A scarf blank's is still faced
  all over, for the wedge under it.
- A roughing link (`raster_rough`'s `link_distance`) lifts over a wall
  between two runs instead of being fed up and down it, on a carved top
  too.
- The web app's *Style* is chosen from small pictures of the instruments
  instead of a list of names. They are the plan views of the styles
  themselves (`webapp.style_picture`), drawn when the site is built.
  The web app's tour says so, names the DXF templates among a build's
  files, and puts its card beside a part as tall as the window where
  there is room, instead of over it.
- The neck back's programs say that the back is finished to 2 mm above the
  glue face, the wood that holds the neck in the blank, and that its edges,
  left square that high, are rounded by hand. The web app lists every
  program's notes under its toolpath plot (`notes` in `build.json`).
- A 6 mm fretboard is cut from 6 mm of wood: `fretboard_blank_thickness`
  is empty by default, a blank as thick as the board, its crown the
  blank's own top (`blank_thickness_for`). It was 7 mm whatever the board,
  so a 6 mm one lost a millimetre of its blank and one over 7 mm was
  refused. The programs' notes say to plane such a blank flat and to
  thickness first. A one-piece neck's blank is as much thinner. A design
  saved with the old default loads with the setting empty
  (`upgrade_design`); a 7 typed since is the wood in hand and stays
  (designs are saved as `version` 2 now).
- The neck's toolpaths, by far a build's slowest step, are planned three to
  seven times as fast, the G-code the same to the byte: the back is sampled
  once where two cells meet, the headstock's edge is gone through once a
  row, and the tool's offset takes whole rows at a time.
- A flat headstock's tuner holes (`headstock_angle` 0) are bored right
  through by `Neck_top` instead of only marked, 0.5 mm past the
  headstock's back: they stand square to the blank. An angled headstock's
  are still marked, to drill square to its face by hand; so are holes
  narrower than the flat end mill. A headless neck's programs no longer
  speak of tuner holes.
- The neck's back can be a V: `neck_profile_exponent` goes down to 1.2
  (`MIN_PROFILE_EXPONENT`), a sharp V, 1.5 being a soft one and 2 the round
  C it stopped at before.
- The neck is made thick enough at the first fret to keep 1 mm of wood
  (`TRUSS_ROD_MIN_FLOOR`) under the channel of any truss rod routed from
  the top, not only under a headstock-adjusted one's pocket: a thin neck's
  channel could come out through its back, a V's the sooner. Made thicker
  so, the neck is no thinner at the twelfth fret.
- A zero fret has at least 3 mm of full-height board behind its slot
  (`MIN_ZERO_FRET_WOOD`), 5 mm before a locking nut
  (`MIN_ZERO_FRET_WOOD_LOCKING`), so it can be pressed in without breaking
  the wood out into the nut's slot or shelf. `zero_fret_gap` is now that
  wood, square to the nut line, no longer the distance from the fret's
  middle to the nut: its default 3 mm left only 2.7 mm beside a 0.6 mm
  slot, and less was let through (0 dropped the zero fret altogether).
  Empty, the default now, takes the least the nut needs, and a smaller gap
  is refused; a design saved with the old default 3 loads empty. The nut
  sits 0.3 mm further back, a locking one 2.3 mm.
- The back's roundover eases round a rear cavity's cover too near the
  edge for it (`EdgeProfile.eased`, `eased_roundovers`): it ran on under
  it, an 11 mm one on a drawn Stratocaster lowering its rear control
  cover's rim by nearly 1 mm and leaving 2 mm of wood beside its recess.
  Its radius there leaves `COVER_EDGE_WALL` (2 mm) of flat back before
  the cover and changes by at most `EASE_TAPER` (0.25 mm per mm) along
  the edge, full again either side; the ball nose sweeps each edge
  sample's own radius, the FreeCAD model cuts the stretch band by band
  and the 3D preview rounds it so. An SG's back eases round its control
  cover (5 mm to 3.6 mm).
- A truss rod laid in from the back and adjusted at the headstock (the
  1970s bullet rod, a one-piece neck's among them) has its channel along
  the neck's straight back alone (`geometry.neck.straight_span`), closed
  short of the headstock's root and the heel's rounding, no longer
  routed into them nor out through the heel: the rod anchored in its
  heel end under the walnut, its threaded end reaching the bullet's
  trough through a `BULLET_BORE_DIAMETER` (5 mm) bore drilled from the
  headstock (`VintageTrussRod.bore_length`, `channel_start`).
  `Neck_back_truss_rod` comes after `Neck_back_rough` for it
  (`NeckMachiningPlan.back_truss_rod_after_rough`), its layers below the
  roughed back, so fewer passes; its notes say to drill the bore, lay in
  the rod, glue in a strip the channel's length and trim it flush with
  the roughed back for `Neck_back_finish`. FreeCAD cuts the shorter
  channel and the bore. A rod adjusted at the heel still runs out
  through the heel's end, routed before the back is carved.

- The tour goes through the app as it is now: the quick 3D model first
  (its view opened, its details ticked above it or under Preview), then
  the instrument and its style, the body's drawing (the one drawing
  toured, the others drawn the same way under Design; a feature dragged
  onto Create NC file to cut it on its own), where to find a setting on
  the part pages and under Settings, the cutters' page (Build › Cutters
  and depths), and a build's files, the 3D formats made in the browser
  among them. Each step lights its part, not a whole page; the classic
  page leaves out the steps for pages it has not.

- *Fretboard one piece* on the neck's page (*Design › Neck*), beside the
  truss rod it lays in from the back, and on the fretboard's (*Design ›
  Fretboard*).

- A Kahler 7300's cutout where Kahler's installation guide places it: its
  front edge 1/16 in ahead of the scale line, so the saddles stand just
  inside it (`KAHLER_CUTOUT_LEAD`), as on the bridge itself. It was centred
  44.245 mm behind the line, as the Prototype001 DXF drew it, the saddles
  over the wood 16.5 mm ahead of it. The default design's bridge pickup
  moves 8.4 mm toward the neck with it, keeping its 3 mm from the plate. A
  design saved with the old offset loads with the new one
  (`upgrade_design`).

- A pickguard's outline is offset in half the time (a Stratocaster's
  build 1.9 s → 0.9 s): `offset_polygon` asks only the outline's edges
  near each point whether it is far enough from them, through a bucket
  grid (`_EdgeGrid`), not every edge; the outlines are the same to the
  last digit (every style's geometry and toolpaths compared).

- The Stratocaster's edges rounded over 7/16 in (11.1 mm), top and back,
  as a Stratocaster's usually are; its arm contour and belly cut 10.9 mm
  deep, as deep as a face is cut with that roundover running on down from
  their floor. A back roundover now stops short of a neck plate that sits
  nearer the edge than it (a Stratocaster's and a Telecaster's 1.9 mm in,
  a Jazz Bass's 2.5 mm), the edge beside the plate left square to blend by
  hand (`EdgeProfile.square`, the plate grown by the roundover, its wall
  and `ROUNDOVER_PLATE_CLEARANCE`), as builders stop the router short of
  it: the model's rings and the roundover's passes break off there. Such a
  plate was refused with any back roundover.

- A neck's heel and flat headstock left as planed where they are the
  blank's planed back: the back's finishing ran the ball nose over them
  too (and the roughing skimmed hairline slivers along the heel's edge),
  though nothing there was below the blank's face. It now finishes only
  where the back lies below it (`raster_finish`'s `top`) and roughs only
  where more than 0.01 mm is left (`REST_TOLERANCE`); a heel or headstock
  back standing higher than the other is still milled down to it.

- The Stratocaster as on the original. Its neck's back runs round into the
  heel and the headstock as the user's reference Stratocaster neck does
  (`StratocasterNeck/Neck.step`): the heel 18.6 mm deep, the headstock
  14.3 mm thick with its face 4.3 mm below the glue face (over 14 mm), so
  its back lies 3.9 mm below the neck's, and both transitions drawn
  (`heel_root_style`, `headstock_root_style` "drawn"), their lines fitted
  to the reference's back (within 0.45 mm rms); another neck template
  loaded after it takes none of these (`NECK_TEMPLATE_RESETS`). A drawn
  root no longer asks for a headstock as thick as the neck at the first
  fret: the back runs into the headstock's own back plane. Its arm contour
  and belly cut are the user's Stratocaster drawing's
  (`arm_contour_points`, `belly_cut_points` in the template), 20 mm deep,
  as deep as a face is cut (the original's leave 5/8 in of wood, 28 mm
  deep: the rest by hand).

- A drawn heel or headstock root shows its flat line in the model: the
  back turns from the neck's profile into the block as a carve meets a
  flat face, with no edge at the neck line and at an angle at the flat
  line (`BackTransition.share`, the square of the way between), where it
  met both with no edge, so the flat ran on unseen past the line drawn;
  the measured Stratocaster neck fits it three times as closely. Past
  their ends the lines run on straight across (`LINE_RUN_ON`): the wood
  beside them, where a headstock flares out past the neck, was taken now
  on one side of a line, now on the other, and the back kinked across the
  flare.

- The cut that frees a part always runs last, even with its tabs left: the
  body's lower half of the outline, with its tabs, is a program of its own
  run after every other back program (`Body_back_outline`,
  `BodyMachiningPlan.back_release`), no longer in `Body_back` before the
  electronics, the small holes and the edges. The neck's and the
  fretboard's outlines were last already.

- A slow device (a phone) keeps up: an editor whose page is out of sight,
  in the application like UI, is worked out and drawn only when shown, not
  at every change made elsewhere nor on opening the page; the back seen
  from behind and above (the volute's, the heel's), once lofted, is drawn
  a hundred times quicker (its corner found once, not at each corner
  drawn); a body's wiring is planned in little over half the time (the
  outline's edges far from a wire hole passed over at once), the same
  holes and channels as before; the drawings that show no wiring (the
  neck's and fretboard's, the back views, the heel editor) no longer plan
  it, `Prototype001Parameters.build(wired=False)`: three to four times
  quicker for the back views; a page's drawings of one design share its
  build (the last four designs' kept), so opening the neck's page builds
  it twice, not four times; and a drawn headstock's edges are made once,
  not again at each width asked of them (thousands of times for a back
  view).

- Nothing is worked out or drawn again while a value is typed, only once
  it is entered (Enter, or leaving the field), so a phone no longer lags
  at every digit: the editors and the neck's and fretboard's drawings
  follow a setting once entered, and a copy of a setting (an editor's or a
  page's Settings) passes its keystrokes on without the change that sets
  the drawings, the undo step and the autosave going.

- Every G-code program says it needs review: the second line of its
  header, in each controller's own comment, is `REVIEW REQUIRED:
  simulate and air-cut this program, checking the work zero, tool,
  clamps and machine travel, before cutting stock`
  (`cam.gcode.REVIEW_REQUIRED_NOTE`). A program is never ready to cut on
  its own word; the operator checks it and starts the machine.

- Only the settings that do something are shown, on every page. A
  setting that matters only beside others' values
  (`setting_conditions.APPLIES_WHEN`, any of its conditions) is hidden in
  the form and on every page while none hold: on a neck run through the
  body the heel's thickness, mounting length, round end, neck angle, heel
  relief and neck plate; the glue gap but on a set neck; the neck bolts
  and plate but on a bolt-on; the block's width and heel ramp but on a
  neck-through; a feature's sizes while it is off (battery box, carved
  top, engraving, strap guide, carbon rods, scallops, nut jig, heel
  relief, jack plate, pickguard, pickup frame); pickup kinds but with a
  custom layout, a pickup's angle where the layout has none; the
  controls' and switch's holes and cavities without them; the nut slot's
  sizes without a slot; tuner spacing on a symmetric headstock; the
  lettering's font, size, place and angle with no lettering; the truss
  rod's step, pocket and sleeve on a low-profile rod and its channel on a
  standard one, the cover and trough with the rod adjusted at the heel;
  the carve's and the nut jig's cutters without them. Each rule was found
  by building every combination and kept only where nothing changed; a
  test checks every one. *Design › Neck*
  opens with the neck's type (`neck_joint`, on *Design › Body* too) and
  holds each type's own settings. The geometry leaves those settings out
  where they do not apply instead of refusing them (a round heel end, a
  neck angle, a heel relief or a neck plate on a neck-through), so a neck
  turned back to bolt-on keeps them; a neck-through's heel flares, if
  wider, over `RUNS_THROUGH_HEEL_FLARE` (54 mm).

- A `heel_width` wider than the final fret flares the neck and its
  fretboard out to it together along the heel's mounting block
  (`heel_mounting_length`), from nothing where it begins to the heel's
  width at its end: it stepped out at the last fret, widening only the
  short stub past it. The board stays flush with the neck (its rows, its
  plan outline as cut, its binding, slots, markers and scallops), and the
  neck pocket, the neck bolts' walls, the neck's back and its truss rod's
  clearance follow it (`NeckOutline.heel_flare`, `half_width_at`). A heel
  as wide as the final fret, every instrument's default, is as it was.

- *Design › Neck* holds the truss rod's settings too: how it is
  installed, its profile and its length, and where it is adjusted and
  with what (those two still on *Design › Headstock* as well, which draws
  the cover).

- On a touch screen the settings are easier to set (as Apple's
  guidelines have it): the fields and the hint's *Reset to default* 44 px
  tall, the hint's text 14 px, and every field's text 16 px, so iOS
  Safari no longer zooms the page into a field as it is tapped. The hint
  under a selected field is its description to a screen reader
  (`aria-describedby`); *Find a setting* wraps each setting's meaning to
  three lines (all of it while the pointer is on it or its control is
  selected) instead of cutting it to one, its controls read out by their
  setting's name and meaning.

- The FreeCAD script runs several times as fast: the tuner holes and
  their chamfers, the fret slots, the markers and the body's routes,
  cavities, recesses and drilled holes are each cut in one boolean with
  every cutter at once (each cut runs against the whole neck, board or
  body), and the neck is hidden in FreeCAD's window while it is cut, so
  it is drawn once, finished (`hidden_while_built`).

- Each NC program's file says which cutter to fit: its name is the
  program's and then the tool's (`Body_top_6mm_flathead.nc`,
  `Neck_back_finish_6mm_ballnose.nc`, `Fretboard_slots_0.6mm_flathead.nc`,
  a V-bit by its angle: `Body_top_engraving_60deg_vbit.nc`), its toolpath
  plot named the same (`cam.program_stem`); in the ZIP too
  (`Body/02_Body_top_6mm_flathead.nc`).

- The flame strap guide in the style of the one on the Design by Jone
  guitar, traced from photographs of it: a slim plate, a bar tapering to
  a flame's tongue, over two flame spacers (a long tongue, a short one
  up and one down), the same either side of the strap, mirrored; sized
  for its 25 mm strap (3 mm spacers, screws 3.5 mm past the channel).
  It sits on the strap's own way: the strap hangs from its usual button
  in the middle of the tail and runs over the back toward the bass edge,
  and the guide near that edge holds it down and turns it nearly
  straight up over the edge (80° from the neck's axis), on to the
  player's back, its bar square to that. Design by Jone places it where
  the guitar has it (on the strap's way, 61° from the neck's axis, its
  bar at −10°); every other template, unplaced, as near where the strap
  leaves the bass edge as there is room.

### Added

- The neck's own depth per pass, `neck_step_down` (*Cutters and depths*,
  the flat end mill's section): a maple neck roughed in thinner layers
  than the body without slowing the body down. It is its flat end mill's
  and its ball nose's; 0, the default, is each cutter's own, as before.
- An ESP Snakebyte style (*Style*, under the instrument), its body and neck
  templates fitted to the user's own drawing of one: 24.75 in, 22 frets, a
  glued neck, two humbuckers, a Tune-o-matic, a pointed six-in-line
  headstock and a snake at the 12th fret alone. Its two pots and toggle
  share a cavity with a new control layout, `body_controls` "rear_2": a
  rear cavity with two pots.
- A neck stopped by its pickup's frame
  (`Prototype001Parameters.body_neck_pickup_against_neck`, off by
  default): the neck humbucker's frame lies against the fretboard's end and
  sets the scale length, and the neck pocket runs on into the pickup's
  route under it, cut as one, so no round corners are left in it
  (`BodySolid.pickup_stops_neck`). A frame cut here is measured as it is; a
  bought ring by its width along the strings
  (`body_neck_pickup_ring_width`, 45 mm), and the body editor draws it.
- The fretboard's radius can be cut with the flat end mill instead of
  the ball nose (`fretboard_radius_tool`, the ball nose by default),
  *Radius only (NC)* too: no change of cutter after the index pins, and
  a smoother middle, with steps of about 0.1 mm at the edges. Its passes
  are worked out for its own shape, so the radius comes out as designed.
- Routing templates to cut from sheet with a laser, in every build: DXF
  files (`Template_*.dxf`) of the body's outline and drill centres, its
  routes from the top and the back, the neck, an angled headstock laid flat
  and the fretboard, 1:1 in millimetres, with what is cut, marked and only
  noted on layers of their own. *Download DXF templates (.zip)* under
  Downloads gives them all, with the cover plates and the plan.
- *Save as…* beside *Save design*, in the *File* menu and on
  Ctrl/Cmd+Shift+S: the design saved under another name, which the guitar
  takes too. Chrome and Edge ask the folder as well; in other browsers
  the file is downloaded as *Save design*'s is.
- A truss rod's spoke wheel in the fretboard's end
  (`truss_rod_spoke_wheel` "fretboard_end"): a recess for the wheel
  through the end of the board and down into the neck, so it is turned
  from above and the body gets no notch. `truss_rod_sleeve_length` (12 mm)
  is the sleeve from the rod to the wheel, `truss_rod_nut_length` x
  `truss_rod_nut_diameter` (6 x 15 mm) the wheel, with 1 mm of room all
  round it. The neck runs on past the last fret as far as that needs
  (`neck_end_length`, 11.3 mm on the default guitar), keeping
  `MIN_WHEEL_FRET_WOOD` (3 mm) of board behind the last fret's slot, and
  the board to the heel's end. Cut in `Neck_top` and `Fretboard_outline`,
  and shown in the FreeCAD model, the drawings and the quick 3D model. The
  wheel's and sleeve's sizes are no longer behind *Advanced* in the web app.
- That recess between the last two frets instead (`truss_rod_spoke_wheel`
  "between_frets"): a hole through the board in the middle of the last fret
  space, 7 x 18 mm for a 6 x 15 mm wheel, the neck's end and length left as
  they are. It is refused where less than `MIN_WHEEL_SPACE_WOOD` (0.7 mm)
  of board would be left beside either fret's slot, and a marker at the
  last fret is left out.
- The truss rod's route has a drawing of its own on *Design › Neck*
  (`render_truss_rod_svg`): the whole route from above, the fretboard
  lifted off, and cut down the middle of the neck, and the end it is
  adjusted at enlarged with its spoke wheel and sleeve, their lengths
  marked. Every kind of rod is drawn, one laid in from the back over its
  walnut too. The truss rod settings' pictures are made from it, so they
  show depths, which the whole guitar from the front did not, and the
  wheel's and sleeve's sizes are among the page's settings.
- Scythe fret markers: the reaper's scythe, traced from one a builder drew
  and imported for a guitar, its blade toward the bass edge. `scythe`
  sets one at every marker fret, `scythe_pair` two at the 12th and 24th,
  the second turned half round. It is drawn for its size, so the 1 mm inlay
  cutter gets into all of it at every fret, and can be chosen fret by fret
  in the mixed style too.
- Fist fret markers (`fist`): a raised fist in a spiked wristband, its
  knuckles toward the bass edge and its thumb across the fingers, one at
  every marker fret. In one piece, the lines between the fingers and round
  the thumb the board's own wood, and drawn for its size, so the 1 mm
  inlay cutter gets into all of it.
- Playing card fret markers: `card_suits` sets the spade, heart, diamond and
  club in turn along the board; `card_spade`, `card_heart`, `card_diamond`
  and `card_club` set that suit at every marker fret, or at any one in the
  mixed style. Each is one piece, the spade's and the club's stems never
  too thin for the 1 mm inlay cutter.
- A marker at the 1st fret too (`inlay_first_fret`, off by default). The
  other frets keep the markers chosen for them.
- Fret markers of your own, fret by fret, in the mixed style: under each
  marker fret's choice in the inlay editor, *SVG* and *DXF* save that
  fret's marker as it is cut, as a template to draw on in another
  program (`webapp.marker_template`), and *Import* reads a drawing back
  as that fret's marker (`webapp.import_marker`, `inlay_imported`, chosen
  as `imported_1`, `imported_2`... in `inlay_mixed`). Every closed shape
  drawn counts (`drawings.read_template_shapes`): one inside another is
  wood left standing in it, one inside that a piece again. An imported
  marker keeps the size it was drawn at any fret it fits and is shrunk
  evenly where a fret space is too small, so it can go to any fret;
  *Random* puts every imported marker at a fret of its own and picks the
  others at random.
- A scarf-jointed neck blank (`neck_blank` / `NeckMachiningParameters.blank`
  = `"scarf"`): the angled headstock is glued on first and the glued
  blank cut from its break line (`NeckMachiningPlan.scarf`, a
  `ScarfJoint`). The neck's plank is sawn across at the headstock's
  angle and the offcut, turned over, glued onto the slope as the
  headstock piece, the joint under the fretboard (132 mm from the nut on
  the default 8 degree neck): `Neck_index_pins`' notes give the cut, the
  glue-up and a riser (23 mm) that lifts the neck piece so the headstock
  hangs clear. The work zero is the break line on the centreline
  (`Setup.work_zero`; every program checks all its dowels): two dowels
  beside the break, one beyond the heel, held in the riser for both
  faces. `Neck_top` mills the face only through its 1 mm allowance
  (`SCARF_ALLOWANCE`), so the break falls exactly behind the nut's seat;
  flipped, with an 8 degree wedge under the headstock, `Neck_back_*`
  carves the neck from the plank's back and `Headstock_back_*` the
  headstock with Z zero raised to the piece's far end, cutting only
  where the piece stands, the waste beside it down to a skin on its
  face.
- Viking fret markers (`inlay_style` `viking`), one of eight symbols
  chosen for each fret as a rune is (`inlay_vikings`, in the inlay
  editor or at random; all eight in order by default): `lightning`,
  Thor's lightning; `mjolnir`, Thor's hammer; `valknut`, Odin's knot,
  three triangles woven together; `yggdrasil`, the world tree;
  `jormungandr`, the world serpent biting its tail; `viking_ship`, a
  longship under sail; `viking_axe`, a bearded axe; and
  `horn_triskelion`, Odin's three drinking horns woven together. Each is
  drawn for the size it is cut at (`geometry.fretboard.drawn_symbol`):
  no stroke under the 1.1 mm the inlay cutter needs, so the last frets'
  are plainer (no wood left in them, the valknut and the horns in one
  piece). A design saved with one Viking symbol as its style loads with
  that symbol at every fret.
- Mixed fret markers (`inlay_style` `mixed`): any marker chosen for each
  fret (`inlay_mixed`, in the inlay editor or at random; a dot at every
  fret by default): any other style's, a Viking symbol or a rune, each
  made as its own style makes it at that fret.
- Three symbol fret markers (`inlay_style`): `bullet_hole`, a bullet
  hole with lightning cracks round a hole of wood left standing (three
  straight cracks, four zigzagging, two of those forking), turned on at
  every fret; `yin_yang`, yin and yang, the light half and a light dot
  inlaid and the board's wood the dark half, a ring round it where there
  is room; and `x_mark`, X marks the spot. The two round ones are drawn
  for the size they are cut at (`ROUND_SYMBOLS`): no part under the
  1.1 mm the inlay cutter needs, so the last frets' are plainer. A
  symbol's pieces now turn together, about its centre, with slanted or
  fanned frets.
- `fret_slot_feed_rate` in the machining form: the fret-slot cutter's
  feed along each slot (300 mm/min by default, as it was fixed before).
- A setting marks where the cuts begin and end on every program's check
  run (`MachiningParameters.cut_ends_dip_height`, mm above the stock
  top, below `safe_height`): on the way from index pin 1 to dowel 2
  before the spindle starts, the cutter dips to that height and back up
  over the first and the last cut along that line, so the operator sees
  the cut area line up on the blank. It follows a blank laid lengthways
  or diagonally; a program with no dowel to check has no dips. 0, the
  default, leaves the run as before.
- A setting cuts the neck pocket to its own depth
  (`Prototype001Parameters.body_neck_pocket_depth`): empty, as deep as
  `heel_thickness`, as before; shallower, for a neck that stands proud
  of the top — a Fender's 5/8 in (15.9 mm) pocket for one's own neck.
  The neck rests on the pocket floor, raised by the difference
  (`neck_lift`, in `neck_to_body` and `Prototype001Geometry.neck_tilt`),
  in the FreeCAD model and the 3D preview with its strings; a
  heel-adjusted truss rod's access route is that much shallower, and the
  bridge stays put. A pocket deeper than the heel is refused.
- A setting sets how far the index pins beyond a part's end sit from it
  (`MachiningParameters.index_pin_distance`, from the end to the
  dowel's centre): the body's tail pin, both of the neck's and the
  fretboard's, the blank lengthened where it must be to hold them. A pin
  within the part's length (the body's horn gap, a tail notch) stays
  where it is; one too close to the cuts is refused. Empty, the default,
  places them as before.
- A setting chooses which way every blank lies on the machine
  (`MachiningParameters.machine_blank_axis`): `"auto"`, the default,
  sideways along X and along Y only when just that way fits the travel,
  as before; `"x"` always sideways; `"y"` always lengthways, every
  program turned a quarter (`cam.fitted_to_machine`). A blank too big
  for the travel the way it is set to lie has its programs' notes say
  so, and the web app's summary warns of it.
- A part that fits a small machine neither sideways nor lengthways is
  laid diagonally when that fits (`machine_blank_axis` "auto"): a 500 mm
  fretboard on a 460 x 460 mm machine at 45 degrees. Its programs, plot
  and dowels are turned about the work zero to the whole degree leaving
  the most room (`cam.turned_point`); the notes say how far, and the
  build report's `machine_angle_deg` and the web app's summary give the
  angle and the dowels' machine X and Y.
- The web app's summary says how each part fits the machine (*Machine
  fit*): how much travel it needs lying sideways, and whether it fits
  either way, only sideways, only lengthways, only laid diagonally (at
  what angle) or not at all — the first of those the way to lay it,
  whatever `machine_blank_axis` is set to (`cam.machine_ways`,
  `MachineWays`, the build report's `machine_ways`). The machine's travel
  reads *Machining area X* and *Y* in the form, empty showing "∞ no
  limit", and stands with `machine_blank_axis` under the instrument
  (Design › Instrument and style), in easy mode too.
- Build asks, early on, what to do with the parts too big for the
  machining area the way they lie (each with the travel it needs): build
  everything anyway, only what fits (their programs left out; the 3D
  model and drawings keep every part) or nothing. With the machine's
  travel set, the build plans the neck last, after a stage that checks
  how every part fits (*Checking what fits the machine*): the neck
  planned on a coarse grid (`FIT_CHECK_GRID`), which reaches exactly as
  far in some 5% of the time, so the question comes in a few seconds,
  not after the neck's back (`Prototype001Build.checked_fit`, `misfits`,
  `leave_out`; `webapp.advance_build`'s `misfits`, `leave_out_misfits`).
  A left-out part's blank says so in the summary and the build report
  (`left_out`); a left-out neck is not planned again, the check's plan
  giving its blank. The programs are written in the parts' order whatever
  order they were planned in (`workflows.PART_ORDER`, the web app's
  too).
- The headstock editor turns the tuners' keys: drag one round its post
  (or turn a picked one with the arrow keys), in whole degrees, at most
  90 either way from straight out. The angles are written to
  `tuner_key_angles` (*Tuner key angles*, one per hole, positive toward
  the tip; empty while every key points straight out) and the 3D
  preview turns each button so. *Start over*, a neck template or a
  change of the style or its tuner settings by hand puts them straight
  out again.
- `air_feed_rate` (*Air feed rate*, mm/min, in *Settings › Machining*):
  where a program goes back through wood it has already cut away (a peck
  back down its hole, a link across a cleared pocket floor, a pass over
  a stretch already finished), the cutter is fed at it, and back at the
  cutting or plunge feed 1 mm before it meets wood again
  (`cam.air_fed`, which follows the cutter over a grid of heights). The
  stock top is not assumed: only what the program itself cut is air.
  Straight up or down no faster than `z_lift_rate` when that is set; the
  header says so and the time estimate counts it. 0 (the default) keeps
  the programs as they were.
- The headstock editor shows each tuner: its post in the hole and its
  key out past the edge (sideways toward its own side, as the 3D
  preview places it; under the face, so only what reaches past the edge
  shows), and the strings come off the posts' inner sides. *Straighten
  strings* moves each hole across the neck, no further than needed, so
  its string runs on straight past the nut to its post (half the post
  outboard of the string's line, as the row styles place theirs); a hole
  that then crowds one nearer the nut (a 3+3's paired middle posts)
  moves on along its string's line until `tuner_hole_clearance` is left.
  It then widens the headstock wherever a hole has come nearer its edge than
  `tuner_edge_offset`: the edge lifted in a smooth swell round the hole,
  its shape kept, the tip corners kept (a pointed tip stays pointed),
  the tip moved on for a hole too near it
  (`headstock_editor_layout`'s `post_radius`).
- `neck_feed_rate` and `fretboard_feed_rate`: the neck and the fretboard
  each cut at a feed of their own (their end mills' and ball nose's), so
  a soft body wood (alder, basswood) can be fed faster than a maple neck;
  0 (the default) keeps `feed_rate`, the body's and every other part's.
  On *Build › Cutters and depths* under *Feed rates*, which says what
  each part comes to, and in *Settings › Machining*.
- `neck_plunge_rate` and `fretboard_plunge_rate`: the neck and the
  fretboard each plunged into at a rate of their own too; 0 (the
  default) keeps `plunge_rate`, the body's. Beside the feeds under
  *Feed rates* (with the body's `plunge_rate`) and in *Settings ›
  Machining*.
- The headstock editor draws the strings: each along its line on the
  neck, over the nut and on to the post it is wound on (as the 3D
  preview winds them, `Prototype001Parameters.string_tuners`, now
  shared), thick to thin from the bass, following a dragged hole, so
  the string pull past the nut can be seen while the holes are placed
  (`webapp.headstock_editor_layout`'s `strings`).
- `truss_rod_bullet_drilled`: a 1970s bullet rod's nut drilled in under
  the nut instead of its trough. `Neck_top` routs only the start of its
  hole behind the nut (`Truss-rod bullet hole start`, 8.5 x 13.7 mm, open
  to the top: the bullet goes in through it, the key after), down to the
  rod's axis, and `Neck_top_bullet` its round floor with the ball nose,
  the Fender way (`NeckMachiningPlan.bullet_floor`; flat, cut by the end
  mill, with a ball nose as wide as the hole), and
  `Neck_back_truss_rod`'s notes say to drill the `BULLET_HOLE_DIAMETER`
  (8.5 mm) hole by hand from it along the rod, the bullet's length, then
  the 5 mm bore on into the channel. The hole is the plan's bore
  (`TrussRodChannel.bore`, a sleeve's bore at the nut now); the rod
  starts the bullet's length later and lies 0.5 mm deeper, keeping
  `BULLET_HOLE_WALL` (0.25 mm) of wood over the hole under the glue face.
  FreeCAD cuts the start and the hole, its round floor under the start
  too. A key's notch at the headstock
  need no longer be as long as the adjuster's head.

- The bonus dust shoe for a 6 mm brush, the hose forward or to the side
  (`site/bonus/*_6mm_brush.stl`): its sleeve's groove 6.2 mm
  wide and its lip 3 mm wider all round, so its collar and housing are
  3 mm shorter at the back, the sleeve's back as far from the machine's
  frame as the 3 mm brush's. The OpenSCAD source cuts the clamp ring
  flat at the back wall where a wide brush takes it closer in (`brush_w`
  = 6.2); the 3 mm sets are as they were.

- *Corner clean-up* (`corner_cleanup`): the small end mill cuts the
  inside corners the main tool leaves its radius in (3 mm under the
  default 6 mm end mill, 6 mm under a 12 mm one) down to its own, in the
  face's small-drill program after the narrow routes: `"none"` (the
  default, as before), `"neck_pocket"` (a square heel or a set neck's
  tenon then sits right down in its pocket), or `"all"` (every route's,
  the pickups' and the electronics' too, which seldom need it). It runs
  only along the stretches of its own finishing contour where the main
  tool left wood, back and forth a pass deeper each way, never lifting in
  a corner; on an angled neck's tilted floor never below its terraces.
  The face's main program names the pockets. A neck pocket adds about a
  minute; `"all"` some 5 to 9 under a 12 mm end mill.

- A body route the main tool fits nowhere in is cut with the small end
  mill (`small_hole_tool_diameter`) in the face's small-drill program,
  `Body_top_small_holes` or `Body_back_small_holes`, before its holes; a
  core's under a separate top in a program of its own,
  `Body_core_small_routes`, before the top is glued on. A wide end mill
  for quicker roughing stopped the plan before ("Bridge pickup wire
  channel is too narrow for a 12.0 mm tool"); now a 12 mm one at 6 mm a
  pass builds every style, the wire channels and the heel's truss-rod
  access with the 3 mm end mill: Prototype001 475 → 333 min, a Jazz Bass
  766 → 491 min (the ball nose kept at 6 mm). The face's main program
  names each route moved. Under the default 6 mm end mill every route
  fits, as before.

- *Eco mode* (`eco_mode`, off by default) builds the programs to cut as
  little air as they can. A pocket's passes after its first and a hole's
  pecks after its first come down as rapids to 1 mm over the floor the
  cut's own last pass left, not to the stock top, before feeding down; a
  pocket's raster runs the other way round every other pass and its
  finishing wall starts nearest where the raster ended, so the tool no
  longer feeds back across the pocket it has cut (a truss-rod channel's
  372 mm, twice a pass); a ball nose finishing what an end mill roughed —
  a neck's back, a carved top — runs only where the end mill left wood,
  its runs nearest first, hopping to the next within two tool diameters
  fed 0.5 mm over the wood instead of over at the safe height
  (`raster_finish`'s `link_distance`). Prototype001's neck back finish:
  63 → 48 min, 81 → 51 with a 300 mm/min Z lift speed. Each program's
  header says it; the machining form shows it up front.

- A Stratocaster's controls from the back, no pickguard needed
  (`body_controls` "strat_rear", *Stratocaster's controls from the
  back*): its three pots and 5-way blade switch where its guard puts them,
  in a cavity routed from the back under a six-screw cover, only the
  shafts, the switch's lever and its screws through the top; its jack in
  the edge (`body_jack` "side" or "cup"), bored square into the cavity on
  the lower bout behind the knobs. With the vintage tremolo the guard's
  places put the volume pot over its cover on the back, so the knobs turn
  20 degrees off it (a generated rear cavity's move may now turn the
  Stratocaster's, and keeps clear of the back's roundover). The web app
  turns the pickguard off and puts the jack in the edge as it is chosen.

- The 1970s Fender "bullet" truss rod: laid in from the back as the
  vintage one, but adjusted at the headstock (`truss_rod_install` "back"
  with `truss_rod_adjustment` "headstock", or a one-piece neck so
  adjusted). It is anchored at the heel's end, its 5/16 in bullet nut
  behind the nut in a trough cut into the headstock's face, standing
  proud of a set-down face as on a '70s neck, room ahead of it for the
  key; no teardrop plug, the walnut strip the channel's whole length. A
  one-piece Stratocaster neck, adjusted at the headstock, now builds. The
  web app no longer sends the rod back to the top for the headstock
  adjustment, and sets what a rod from the back needs as a one-piece neck
  is chosen too.

- A one-piece neck (`fretboard_one_piece`, *Fretboard one piece*): no
  fretboard of its own, its playing surface, fret slots and markers cut
  into the neck's top, so a maple neck comes from one blank. The board
  stands as a glued one would, the nut and everything on it unchanged;
  the truss rod always goes in from the back, under a walnut strip, the
  neck's top being its playing surface (`truss_rod_from_back`, whatever
  `truss_rod_install` says). The neck's blank is the fretboard's blank
  thicker: the board's own programs are cut into it first, on the neck's
  dowels (`Neck_fretboard_radius`, `_inlays`, `_slots`), then `Neck_top`
  mills everything round the board down to the glue face; there are no
  `Fretboard_` programs. FreeCAD fuses the board into the neck, one solid,
  and the previews draw it in the neck's wood. Binding and carbon rods,
  which need a board of its own, are refused and hidden with it.

- The Fender vintage six-screw tremolo (`VintageTremoloSpec`, *Fender
  vintage tremolo*), a Stratocaster's, set decked: flat on the top, it only
  dives. Six pivot screw pilots 2-7/32 in across, 25-1/4 in from the nut;
  a block route 1-1/8 in deep from the top, 3/16 in toward the arm; from
  the back the 5/8 in spring cavity and the 1 in block cavity routed on to
  3/16 in under the top, room for the block's foot to swing back on a
  dive; the claw's screw holes 7/16 in up from the back — depths and
  screw line from StewMac's Strat tremolo template sheet, outlines from
  the user's Stratocaster drawing. Its block hangs nearly to the back, so
  the cover is a stock Strat tremolo cover screwed onto the back, as on a
  vintage Strat, not into a recess: a rear cavity's cover may now sit on
  the back (`RearCavity.cover_on_back`), nothing routed or cut for it. The
  Stratocaster style now carries it in place of the hardtail.

- *Z lift speed* (`z_lift_rate`, mm/min): every move straight up or down
  outside the cut (the lifts to the safe height, the moves back down to
  just above the work) written as a feed move at it, `G1 Z… F…`, not a
  rapid, so a Z axis that stalls lifting a heavy spindle at its top speed
  no longer loses steps and cuts every later pass deeper (a bridge
  pickup's −22 mm floor came out −30 mm). 0, the default, keeps rapids.
  The tool line says it, the time estimate counts it, and KOSY scales it
  like every feed.

- A body glued up from a core and a separate top (`body_cap_thickness`):
  the Les Paul style's 5/8 in maple cap on its mahogany, any body's too,
  set beside the body editor (*Design › Body*) as in the settings, with
  *Wire channels* there too while it has a cap (the chambers shown only
  then: a setting's condition may now be a number above 0).
  Its wire channels are routed into the core's top, hidden under the cap,
  wherever two cavities reach into the core: a Les Paul's pickups and
  toggle now wire to its controls, where no straight hole reached and the
  builder was left to find a way. `body_chambers` lightens the core with
  chambers routed under the cap wherever there is room, clear of the
  edge, every cavity and hole and a centre block under the pickups and
  the bridge, a rib left to any wood standing inside one
  (`geometry.body.chambers`); a Les Paul gets one in each lower bout. The
  core is cut first, on its own dowels (`Body_core_index_pins`,
  `Body_core_top`), the cap glued on, and every other program runs on the
  glued-up blank as before. The FreeCAD model and the STEP hold the core
  (`Body`) and the cap (`Top`) as two solids, the quick 3D model too,
  where *The separate top* unticked shows what lies under it.

- A quick 3D model, to try a change and see it at once (*Preview › 3D
  model*; in the Classic UI a fold under the inlay editor): the design's
  own surfaces as triangle meshes (`render.preview3d`,
  `webapp.quick_model`) — the body's top and back sampled as heights (its
  carve, contours, roundover and routes, its edge on the outline), the
  neck as the loft's own rows, headstock to heel end, and the fretboard's
  radiused surface, the neck tilted onto the body as the build tilts it —
  drawn in a few seconds where the build's exact model takes twenty
  minutes and more, in a worker of its own (no CAD kernel) so the page
  keeps answering, and again a moment after each change while it is open.
  Turned in three.js (drag, wheel or pinch toward the pointer, right-drag
  or two fingers); *Save STL* saves it. The hardware is in detail sets of
  its own, each ticked or not (checkboxes, and in the *Preview* menu,
  which says each takes a little longer to draw): the frets, markers and
  nut; the tuners; the pickguard, pickups and knobs; and the bridge and
  the strings, set over the frets (`detail_parts`, `DETAILS`), in typical
  sizes. A detail set ticked again, or a design changed back, comes back
  at once (the last few kept). Holes and the truss rod are left out: the
  build's STEP is the exact model.

- A Stratocaster's own oval jack plate (`body_jack` "oval", *Stratocaster
  oval plate*), the Stratocaster style's jack now: its football shaped
  route from the top under the plate, two 3 in arcs 24 mm apart with
  rounded tips, 60.7 mm long and 32 mm deep, as the user's Stratocaster
  drawing has it, along the jack's line where the shape's `jack_inset`
  puts it (its edge tip 4 mm in from the edge without), the bore running
  on from its middle into the controls. The round 1 in pocket (`strat`)
  stays, named for what it is (*Round top cavity*).

- A page for the cutters every NC program is cut with (*Build › Cutters
  and depths*): each cutter's size and its depth per pass, 0 for half its
  diameter, and what that comes to. The ball nose has a size and depth of
  its own (`ball_tool_diameter`, `ball_step_down`), as have the small end
  mill (`small_hole_step_down`), the relief end mill
  (`relief_step_down`), a carved top's cutters (`carve_step_down`,
  `carve_flat_step_down`) and the fret-slot and inlay cutters
  (`fret_slot_tool_diameter`, `inlay_tool_diameter`; their 0.2 mm depths
  kept, as they snap). `step_down` is 0, half the main tool, by default:
  the small holes are cut 1.5 mm a pass with the 3 mm end mill, not 3.

- Designs made from the command line, or by Claude: `settings` lists the
  settings with their types, defaults, meanings and, for a design, their
  values and whether each does anything there (and what it needs);
  `new-design` starts a design file from an instrument or one of its
  styles; `set` changes settings (`scale_length=25.5in`,
  `body_bridge=tune_o_matic`, `body_bridge.string_count=7`), each read as
  its setting's type, and keeps the change only when the design still
  builds and checks (or an unfinished one gets no worse); `check` builds
  the geometry, finds the editors' problems and checks the parameter
  sheet. Each prints JSON with `--json` and ends with code 1 when a design
  is not OK (`design_tools`). `build-prototype001` now prints the
  parameter sheet's status, and names `freecad.log` only when FreeCAD ran. The CNCguitarwizard skill
  (`skills/cncguitarwizard`) teaches Claude to design with them from a
  description in plain words, never working out a dimension itself; see
  [Designing from the command line, or with Claude](docs/workflows/design_commands.md).

- The FreeCAD model checked against the parameter sheet: a build that
  runs FreeCAD measures the finished model in it (`Prototype001_check.py`,
  `backends.freecad.render_model_measure`) and checks it
  (`workflows.model_check`): `NeckBack`, `Fretboard` and the body are in
  it, each a valid solid; the STEP, read back, is valid, holds as many
  solids and lies where the model does (within 0.01 mm); the model holds
  its `Parameters` spreadsheet; and a bolt-on or set neck's body solid
  is as long, as wide and as deep as the sheet says. The result is
  `model_check` in `build.json`, `READY FOR HUMAN REVIEW` or
  `REVIEW REQUIRED`, and the command line prints it (`Check:`). A check
  that cannot be made leaves the model built and asks for review.

- The parameter sheet in the FreeCAD model: `Prototype001.FCStd` has a
  `Parameters` spreadsheet laid out as `Prototype001_parameters.csv`, each
  value's cell named for it, so a FreeCAD expression can read
  `Parameters.scale_length` or `Parameters.octave_fret_at_half_scale`
  (`ParameterSheet.as_table`, `render_prototype001(parameter_table=...)`).
  It records the design and drives no solid; the STEP and the other 3D
  formats leave it out.

- A page left open finds a newer version: every 10 minutes and each time
  it is looked at again it reads the site's manifest afresh, and a newer
  build shows *Newer version out — Update* beside the status, which loads
  it, the design kept. *CNCguitarwizard › Update to the latest version*
  (the program's own menu, first in the bar) looks at once.

- The headstock editor names the bass side and the treble side beside the
  neck past the nut (upright on a left-handed build's turned-over drawing
  too).

- *Design › Fretboard*'s *Radius only (NC)*: a board already made given
  another radius, its radius alone as one program
  (`Fretboard_radius_only.nc`, `cam.plan_fretboard_radius`). The board
  lies along X with no index pins, its work zero and first pass at the
  centre of its end at the body (Z on its top), the passes run 10 mm past
  it every way; the crown comes down by `fretboard_blank_thickness` (the
  board now) less `fretboard_thickness`.

- A big flat end mill for a carved top's flat parts
  (`carve_flat_tool_diameter`, 25.4 mm say, an inch; none by default): in
  a program of its own before the carve's (`Body_top_carve_flats`), it
  cuts the rim along the edge flat to its level and takes the bulk of the
  wood off the fall; the roughing tool then cuts only what it left and the
  ball nose only the fall, not the flat plateau and rim. A Les Paul's
  carve with the ball finish takes about 177 minutes instead of 251.

- The other 3D formats made in the browser as files, no FreeCAD needed:
  *Other 3D formats* gives STEP, STL, 3MF, OBJ, GLB or BREP as a ZIP, each
  part a file of its own and the whole guitar one more. The build's own
  FreeCAD script runs on OpenCascade compiled for the web
  (replicad-opencascadejs) in a worker beside the page, through FreeCAD's
  `FreeCAD` and `Part` modules over it (`backends.occt`), so the model is
  the one FreeCAD makes (its parts' volumes the same). The first format
  takes the model's build, from about a minute to a quarter of an hour
  for a body bevelled round its edges (a Mockingbird's), the time spent
  shown meanwhile; the next formats take seconds. IGES stays with
  FreeCAD's export script, its writer not in the web build.

- A parameter sheet with every build (`workflows.parameter_sheet`,
  [Parameter sheet](docs/workflows/parameter_sheet.md)): the design's key
  dimensions in millimetres and degrees, each with its source (the
  default, the instrument's default or the design's own value), values
  derived from the built geometry (centre scale, last fret, fretboard
  end, nominal saddle line, neck angle, body length and width), checks of
  the built fret slots against the equal-tempered formula (the octave
  fret at half the scale, every fret within 0.01 mm of its place) and a
  status, `READY FOR HUMAN REVIEW` or `REVIEW REQUIRED`, with what a
  person must still confirm. It is written as
  `Prototype001_parameters.csv` beside the build's files (in the web app
  among *Model and report* in the downloads) and under `parameter_sheet`
  in `build.json`.

- Where the fretboard ends at the body (`fretboard_end`, on *Design ›
  Fretboard*): "heel" ends it square at the neck's own end, covering the
  heel and going no further than the neck pocket, a fret that leans past
  it cut short there; "fret" leans it with the last fret as before. The
  default, "auto", is "heel" while the frets lean: a fanned or slanted
  board no longer runs past the pocket on one side and leaves the heel's
  end bare in front on the other (its outline, its FreeCAD solid, its
  slots and their programs all end there).

- A picture of each setting: in front of its name, in the form and in
  the editors' *Settings*, a small drawing of the guitar being designed
  shows where the setting is, the parts it shapes outlined in red (the
  tuner holes for a tuner's size, the neck's section at the first fret
  for its thickness there, the slots for the frets); clicked, it opens
  large with the setting's meaning. It is one of the design's own
  drawings, made again a moment after a change, so it always shows the
  guitar as it is (`setting_pictures`, `webapp.setting_views`). The
  front view now draws the truss rod's channel, dashed, and names every
  fret slot; the fretboard's view names its slots and its section at the
  12th fret. The picture's window shows what changing the setting does:
  the same parts with it changed laid over them, blue and dashed (20 %
  larger or smaller, further where that would not show, as a radius; a
  tick box the other way, a choice the next one), a key saying both
  values (`webapp.setting_variation`; the views take another design's
  frame, `frame_of`, so the two lie one over the other); ‹ › and the
  arrow keys step to the settings before and after; it and the
  *Shortcuts* list close on a click beside them.

- *Design › Fretboard* has the scale too, beside the bass scale, and
  names it the treble scale length wherever it is shown while a bass
  scale is set (fanned frets). A setting may now have its copies in
  several editors' Settings (easy mode's and a page's), all kept in step.

- The finished model in other common 3D formats, exported on its own
  after the build: STEP for each part on its own (the build's own STEP
  holds them all), STL, 3MF and OBJ (meshes within 0.05 mm, for 3D
  printing, slicers, CAM and Blender), GLB (glTF, for 3D viewers on the
  web and phones, in colour), IGES and BREP (exact surfaces, for other
  CAD and CAM), each part a file of its own and the whole guitar one
  more. A small FreeCAD script does it beside `Prototype001.FCStd`, in
  seconds, without building again (`backends.freecad.render_format_export`):
  `python -m cncguitarwizard export-prototype001 --format stl` locally,
  and in the web app a button for each format under *Downloads › Other
  3D formats* downloads the script.

- The heel and the back behind the nut (the volute, or the neck's joint
  with the headstock while the volute is off) may differ from side to
  side: each line drawn across the back is drawn half and mirrored at
  first, its mirrored side's points paler handles; dragging one parts the
  two sides, the line kept whole from then on, from one side across to
  the other (a point across below 0, `drawn_whole`), each point anywhere
  across between its neighbours — the heel carved further back on the
  treble side for the top frets, say. *Sides alike* gives both sides the
  treble side's shape again; the heel editor labels its bass and treble
  sides, and a left-handed neck mirrors a whole line with the rest
  (`mirrored_line`).

- Microtonal frets: `frets_per_octave` (12 by default, 5 to 72; on
  *Design › Fretboard* beside the fret count) divides each octave into
  that many equal steps — 24 quarter tones, 19, 22 or 31 for other
  microtonal tunings — the octave still at half the scale. `fret_count`
  counts the neck's own frets (48 for two octaves of quarter tones), and
  the fret slots, the board's and the heel's length, the fanned frets'
  square fret, the CAM and the FreeCAD model all follow. The markers stay
  at the usual pitches: the marker frets are counted in semitones, each
  on the fret nearest that pitch (`FretCalculator.nearest_fret`, quarter
  tones' 6, 10, 14, 18 and 24); the neck's carving stays set at its 1st
  and 12th frets' places, whatever the fretting.

- What the body's and the headstock's drawings' colours mean: *What the
  colours mean* above each editor's drawing opens a list of the colours
  drawn now, each a swatch as the drawing draws it and its meaning — on
  the body, salmon routed from the top, purple and dashed routed from the
  back, paler a cover's recess, dashed holes drilled from the back, the
  contours green on the top and blue on the back, the jack's bore, the
  pickguard and the lines to drag; on the headstock the tuner holes and
  their clearance, the truss-rod cover, the engraving, the volute and
  the neck's joint.

- Every setting explained in plain words: the 139 settings whose help was
  still the code's own documentation got a sentence or two in
  `field_help.FIELD_HELP` saying what it does to the guitar, in mm and
  with the usual values, so every field in the form has one.

- A Dean Razorback and a Hagström Fantomen style (*Style*, under the
  instrument), each a body template and a neck template traced from a
  straight-on product photo (scaled from its frets), their switch, pots,
  jack and pickups where the photographed ones are — mockups, not the
  original outlines. The Razorback: the ML's horn and V tail with its
  razor notch and tail teeth as sharp corners, a Dean V headstock (its
  points and V cut), 24.75 in scale, set neck, HH, Tune-o-matic, volume,
  volume and tone down the treble wing with the toggle on the treble
  horn, a top jack and chevron markers (`RAZORBACK_CHEVRON`). The
  Fantomen: its asymmetric single cut, its asymmetric three-a-side
  headstock with the posts where the photo's are, 25.5 in scale, set
  neck, a 35 mm body, HH, Tune-o-matic, two volumes and two tones in a
  diamond with the toggle on the bass shoulder, the jack in the treble
  edge and block markers.

- The heel and the neck's joint with the headstock drawn: where the
  neck's rounded back runs into the heel's block (`heel_root_style`, on
  *Design › Neck*) or into the headstock's back (`headstock_root_style`,
  in the headstock editor while the volute is off) is drawn as two lines
  across the back, seen from behind: where the block's back begins, its
  rounding's shape (`heel_root_flat_points`, `headstock_root_flat_points`),
  and where the neck's own profile does, how far the rounding runs onto
  the neck (`heel_root_neck_points`, `headstock_root_neck_points`). The
  same as the volute's lines but with no crest: never proud of either, so
  two lines are enough; between them the back turns evenly from the one
  into the other (`geometry.neck.BackTransition`), meeting each with no
  edge, into a flat headstock's level back or an angled one's falling
  away. The lines are shown smooth, lighter, where the runouts run now,
  and drawing one makes the joint drawn; "smooth", the default, keeps the
  runouts as they were; *Start over* (the heel) and *Reset joint* (the
  headstock) put a drawn one back. A point dragged stops at the lines'
  limits (the 12th fret and the heel's block; the first fret and short of
  the headstock's tip) and short of the other line, so the two never
  cross; the heel's drawing shows its lines as set even where the design
  does not build, the reason beside it. The neck's mesh, the FreeCAD loft
  and the neck's back programs all carry it, and each editor shows it as
  lofted, seen from behind and above.

- A volute carved into the back of the headstock behind the nut
  (`headstock_pointed_volute`, on *Design › Neck*), where an angled
  headstock's short grain is weakest: seen from behind a rounded arrow
  whose nose reaches a little onto the neck, widening to the neck's width
  and `headstock_pointed_volute_depth` (4 mm) more wood than the plain
  back just behind the nut, then fading into the headstock's back
  `headstock_pointed_volute_length` (30 mm) behind it, its crest rounded
  (`geometry.neck.Volute`). The FreeCAD loft carries it under the back,
  the neck's back programs cut it, and the blank is thick enough for it.
  That is its `headstock_volute_style` "arrow"; by default ("drawn") it
  is three lines drawn across the back in the headstock editor, its crest
  and where it ends in the headstock's back and in the neck's
  (`headstock_volute_points`, `_headstock_points`, `_neck_points`, half of
  each, mirrored, starting as sketched: the crest bulging onto the neck
  down the middle), sharp on the crest (`headstock_pointed_volute_depth`
  proud) and falling away on a logarithmic curve to each end, level
  there; shown under the drawing as it is lofted, seen from behind and
  above. Down the back's sides it gets its share of the wood, as deep as
  the back is there against its middle (`side_share`), so its sides come
  down evenly to the fretboard's level with no fins standing out. The
  volute's settings are on *Design › Headstock*.

- A tip of the day on the web app: one sentence a day — the builder's
  own (EMG actives on 24 V from two V23GA batteries; oil the strings at
  the nut and the bridge), wiring, setup, the workshop, the page's keys
  — in the Classic UI's footer and the application like UI's status
  bar, the same all day, every tip once before any comes back.

- A Les Paul style plastic jack plate (`body_jack_plate`, on in the Les
  Paul style) over a side jack's bore: Gibson's 34.13 mm (1-11/32 in)
  square with rounded corners, four screws on a 1 in square and the
  jack's 3/8 in hole, cut from `body_jack_plate_thickness` (2 mm) sheet
  in its own program (`Cover_jack_plate`) and bent onto the side as it
  is screwed on, its screws' pilots drilled by hand through it
  (`geometry.body.les_paul_jack_plate`; a cover's face may now be the
  side).

- A bonus on the web app (*Bonus* in the application like UI's menu
  bar, under the whole page in the Classic UI): a dust shoe to print for
  a Makita RT0702C router on a TwoTrees TTC-H40, for a 60 mm vacuum hose
  — a collar clamped round the router carrying the hose's port, a
  housing round the bit and a brush sleeve sliding 50 mm on three
  screws, so the brushes stay down on the work and the chips go up the
  hose — as STL files with the hose leaving forward or to one side, and
  their OpenSCAD source (`site/bonus/`).

- *Design › Neck* and *Design › Fretboard* in the application like UI:
  a drawing of each with its settings beside it — the neck from above,
  from the side and in section at the first and twelfth frets; the
  fretboard from above (its slots as cut, its scallops shaded), from the
  side (the scallops hollowed in it) and in section at the twelfth fret
  — drawn afresh as a setting changes (`webapp.part_views`,
  `render.svg.render_neck_svg`, `render_fretboard_svg`).

- A Reset for every page under *Design* in the application like UI
  (*Reset Body (4)*): its own settings back to their defaults, after
  asking, Undo taking them back; the instrument's page keeps *Reset
  everything*.

- A search in the application like UI's menu bar (`/` from anywhere):
  each setting found comes with its own control, set right there, and a
  link to each page it is on (its editor's Settings, *Design › Body*,
  or its group, *Settings › Body*), the likeliest first.

- An application like UI in the web app (`site/desktop.js`), the
  default for a new visitor, kept as chosen (*View → Classic UI*, and
  *Application like UI* in the Classic UI's header): a menu bar along
  the top as in a desktop program (File, Edit, Design, Settings, Build,
  View, Help), a status bar along the bottom, and one page shown at a
  time — the instrument, each editor, the settings a group at a time,
  the result in tabs — instead of one long page to scroll. Build opens
  the result at once with a panel saying what the build is doing (the
  step running, those passed with their times, those to come with their
  likely times — this browser's own from its builds, else a typical
  build's, scaled by this one's pace after its first step — how far,
  how long and about how long is left), then how it ended; the menu
  bar's Build shows its progress.

- Dark mode in the web app, the default, either UI (*View → Dark mode*,
  *Light mode* in the Classic UI's header), kept in the browser: the
  page's colours as tokens its dark theme sets afresh on screen, the
  drawings still on light paper, a print always light.

- The machine's travel as CNC options (`machine_x_travel`,
  `machine_y_travel`, empty by default): every part still runs sideways,
  along X, unless its programs only fit along Y; then all of them are
  turned a quarter about the work zero (`cam.fitted_to_machine`), their
  notes saying so — on a 750 x 1000 mm machine anything over 750 mm long
  runs along Y. The report and the web app's summary say which blanks
  are turned, and which fit neither way.

- Blind fret slots (`fret_slot_end_inset`, 0 to 4 mm, off by default):
  each slot stops that far short of the board's edges along its own line
  (`FretLayout.slot_end_inset`, `cut_slot`), so no slot shows from the
  side, bound or not. `Fretboard_slots` starts and ends each slot inside
  the board and says how far to nip the tangs back; the FreeCAD model
  and the plan drawings show the slots as cut.

- A flame strap guide on the back (`body_strap_guide`,
  `FlameStrapGuide`): a plate screwed over two flame spacers the strap
  runs between (its style under *Changed* above), all three cut from
  sheet (`Cover_strap_guide_plate`, `_spacer_1`, `_2`), the two screws'
  pilots drilled in `Body_back_small_holes`; sized by the strap's width
  and the spacers' and plate's sheets; placed by the body shape
  (`strap_guide_offset`, `strap_guide_y`, `strap_guide_angle_degrees`)
  or, left empty, on the strap's way from its button (see *Changed*),
  wherever it stays on the flat back clear of the back's covers, neck
  plate and contours; dragged and turned in the body editor, which says where it does not
  fit (and a design put back moves it before anything else).
  `BodySolid` keeps it off the edge's roundover, the back's contours,
  the cover recesses and the neck plate.

- Combined programs (`MachiningParameters.combine_programs`, a CNC
  option, off by default): a part's programs that run one after another
  with the same tool, fixture and work zero are written as one
  (`cam.combined_setups`), so `Body_back` and `Body_back_controls` become
  `Body_back_and_controls`, loaded and started once. Every setup names
  how it holds the stock (`Setup.fixture`); a flip, or anything done by
  hand between two programs (the dowels, the inlays glued in), starts
  another program.

- A Music Man Axis style (`music_man_axis`): its body template traced
  from a straight-on product photo, scaled from its frets, as photographed
  (404.6 x 319.9 mm, the bass horn up beside the neck, the outline
  straight across the neck between two corners), its volume and toggle
  side by side on the lower treble bout and the jack in the treble edge;
  a Music Man neck template (`music_man`), the Axis's flat four-and-two
  headstock traced from the same photos, its posts where the photo's are
  and the truss rod's spoke wheel at the heel; the style sets a 25.5 in
  scale, 22 frets, HH where the photographed one's sit, a Floyd Rose
  with its locking nut, one volume and dots.

- An Ibanez Lo-Pro Edge with a JEM777's Lion's Claw route (`body_bridge`
  kind `lo_pro_edge`, `LoProEdgeSpec`, six strings), read off a JEM777
  body blueprint and laid out as a Floyd Rose's: Ø 11 studs 74 mm apart,
  a 95 mm recess 6 mm deep, 12 mm behind the stud shelf, a 25 × 78 mm
  block route 30 mm deep, and behind it the Lion's Claw — six 10.8 mm
  grooves, 16 mm deep under the fine tuners, then scooped: lifting out
  of the wood past the recess's end in a quarter circle as deep as they
  are, each ending in a half circle on the top, a ridge rising between
  two (`ScoopedGrooves`: the flat part pocketed in `Body_top`, the scoops
  roughed and finished with the ball nose in `Body_top_edges`, each
  groove lofted along its bit's path in FreeCAD) — for the fine tuners
  to go down into on a pull-up, with a 21 mm deep spring cavity behind
  (its length and width the Floyd Rose sheet's). `locking_nut` "auto"
  fits the Floyd Rose R2 with it.

- Ankh fret markers (`inlay_style` "ankh"), traced from a photograph of
  a cast ankh, upright as the crosses, as large as the fret space allows:
  one piece with the wood inside its loop left standing. A marker may now
  leave wood inside it (`InlayMarker.holes`): its pocket is cut round it,
  its piece has the hole cut out first, FreeCAD, the plan view, the DXF
  and the inlay editor show it. Where the loop would be too thin for the
  inlay cutter (the last frets) its hole is drawn smaller.

- A scalloped fretboard (`fretboard_scalloped`): every fret space from
  `fretboard_scallop_from_fret` on (15 by default; 0 from the nut)
  hollowed `fretboard_scallop_depth` (2 mm) at its middle, a circular arc
  between `fretboard_scallop_land` (1.5 mm) left flat either side of each
  fret for its foot, eased into the land with no ridge, following the radius across the board and leaning
  with slanted or fanned frets (`FretboardScallops`). FreeCAD lofts the
  board and its binding through the hollowed surface, and
  `Fretboard_scallops.nc` cuts it with the ball nose after the inlays are
  set and the slots cut. The scallops cut through the inlays, so with a
  marker under one the pockets are cut 1 mm deeper than the deepest
  scallop over a marker (3 mm under 2 mm scallops), and the board must
  keep 1.5 mm under a scallop at its edge.

- The web app's footer ends with thanks in small print: to Kai Rankio
  for fresh ideas and quality control, and to Claude and GPT for the code.

- A setup note under a bridge while it is chosen (`BRIDGE_NOTES`), in the
  form and the body editor's Settings, small and quiet: the Kahler 7300's
  says how to ease its tremolo arm's coupler (its set screw 1/16 of a turn
  counter-clockwise with a 1/16" Allen wrench) for an arm that swings more
  freely.

- The SG's two pickguards (`body_pickguard_style` "sg_small",
  "sg_batwing"; `body_shapes.SG_PICKGUARDS`), drawn on the SG template
  from dimension drawings: a '61's small guard on the treble side, and the
  full-face batwing, the pickups and a Tune-o-matic's posts through it. A
  drawn guard sits on the flat top: its points are moved in off a top
  bevel (`ContourCut.clear_of`), so the bevel runs on along the cutaway
  beside it. The SG style has the small guard, its humbuckers in rings
  (`body_pickup_frame` "ring") that the guard butts up to.
- A pickguard meets the humbucker frames (`body_pickup_frame`) with no wood
  showing between them (`pickguard.meeting_frames`): beside a frame (the
  SG's small guard) its edge runs along the frame's and closes any gap
  under `FRAME_REACH` (6 mm), its tongue reaching from frame to frame;
  under a frame (the batwing) it reaches out under all of it. Its screws
  keep clear of the frames, and the body editor draws it as cut.

- Bevels all round the edge (`body_top_bevel_width`,
  `body_back_bevel_width`, `body_bevel_angle`; `ContourCut.around`), as
  on an SG or a Mockingbird: a constant angle, thinner across a horn's
  tip and narrowing beside the routes, covers, guard and holes in their
  face, easing in and out of every narrowing (`AROUND_TAPER`: a waist,
  never a notch). The top bevel is left square beside the neck's pocket;
  the back bevel beside a bolt-on neck's plate or a neck run through, but
  with a set neck only where the neck leaves the body, so it runs on
  round the heel, and with a rounded stretch on the back to start and end
  at not even there (an SG's heel bevelled across the body's front edge
  too). The FreeCAD model terraces a bevel in one region for each run of
  it at a depth (`ContourCut.level_regions`): one reaching across where
  it thins to nothing (a horn's tip) or is left square cut a groove. A
  body shape's `top_round_points` / `back_round_points` mark, in pairs,
  stretches of the edge a bevel leaves to the edge's roundover (between
  the two of each pair, the shorter way round), the bevel running out
  into each over `AROUND_ROUND_FADE` (60 mm), not ending at a wall. The
  body editor draws them along the outline (the top's in orange, the
  back's dashed purple a little inside it), their ends square handles
  that slide along the edge; *Round top edge* / *Round back edge* add one
  at the tail, Alt-click takes one away. The SG template's leave its tail
  rounded over from its lower bouts' widest, and on the back its control
  cavity's lower bout from the treble waist; the Mockingbird template's
  its neck end (round the horns and the cutaways) and its tail, top and
  back, its two sides bevelled. The SG style bevels the top 18 mm and the
  back 14 mm at 25 degrees, the Mockingbird style 12 mm at 30 degrees,
  both rounding their edges over 5 mm.

- A leg contour (`body_leg_contour_depth`, `_width`, `_length`,
  `_position`; off by default): the back bevelled at the treble side's
  waist, where the body sits on the thigh when played seated, deepest at
  the waist's innermost point (45 x 180 mm), as an arm contour or a belly
  cut is; its line can be drawn in the body editor (`leg_contour_points`,
  *Auto leg contour*). It is cut from the back with the belly cut.

- Jackson and ESP Alexi necks (`NECK_TEMPLATES` "jackson", "alexi"): the
  pointed 13 degree six-in-line headstocks of a Jackson RR1 and an LTD
  Alexi Hexed, measured off straight-on photos, their tuners in a row
  along the tuner edge. The Jackson RR and Alexi Hexed styles take them
  on six strings, with a laminated neck blank: the headstock is deeper
  than the 44 mm body the neck runs through, so a block is glued under
  it (a style can now set the machining its neck needs,
  `InstrumentStyle.neck_machining`, loaded with the style).

- A drawn headstock template keeps its sharp corners when read back: the
  drawing readers note a path's sharp nodes (`SvgShape.corners`,
  `ReadOutline.corners`; a DXF template marks them on `cgwCorners`) and
  the headstock fit keeps them as the edges' corners
  (`fit_headstock(corners=...)`), so a pointed headstock's template reads
  back unchanged.

- Controls a body template draws as on the original: `rear_pots` place a
  rear layout's pots, its cavity and cover routed round them (a toggle
  among them shares the cavity); `pickguard_controls`,
  `pickguard_switch_degrees` and `pickguard_cavity_points` a
  Stratocaster's in its guard over their own cavity; `jack_inset` sets a
  Strat style jack's cavity in from the edge. A jack in the top
  (`body_jack` "top", as on an SG) is drilled through into the rear
  control cavity. The neck pocket always opens through the body's front,
  starting 2 mm ahead of a body reaching further forward than
  `body_neck_pocket_length`.
  `switch_in_control_cavity` puts the selector switch in the `rear_pots`
  cavity under its cover however far it is from them, as on an SG.

- A vintage Fender truss rod (`truss_rod_install` "back"): a 4.76 mm rod
  laid into a curved channel routed from the neck's back (4 mm below the
  glue face at its ends, 2.5 mm deeper in the middle), from the nut seat's
  end out through the heel's end, adjusted there, under a walnut strip and
  a walnut teardrop plug over its anchor, carved with the back
  (`geometry.neck.VintageTrussRod`). The build keeps 1.5 mm of wood over
  its anchor and 3 mm of walnut over it under the carved back, and refuses
  it with a headstock adjuster, a spoke wheel, a low-profile rod, an angled
  headstock or a neck run through the body. `Neck_back_truss_rod.nc`
  routes its teardrop and channel before the back is carved, its notes
  giving the strip's and the plug's sizes; nothing of it is cut from the
  top. FreeCAD models the walnut as `TrussRodStrip` and `TrussRodPlug`;
  the plan view and its DXF (`TRUSS_ROD_WALNUT`) show them.

- Easy mode: a switch under the style hides the long settings form and
  the editors' settings, leaving the instrument, its style, the drawings
  and Build — choose a style and build. It is kept in the browser.

- Instrument styles (`presets.styles`): a *Style* choice under the
  instrument loads a whole instrument at once — its body and neck
  templates, pickups, bridge, controls, neck joint, scale, frets and
  inlays — the quick way in among the many settings: Design by Jone, a
  Fender Stratocaster or Telecaster, a Gibson Les Paul, SG, Flying V or
  Explorer, a Jackson RR, an ESP LTD Alexi Hexed, a B.C. Rich Mockingbird
  or a Fender Jazz Bass style, each offered for the instruments it suits.

- A round heel end (`neck_heel_end="round"`), as a Stratocaster's: a
  127 mm arc across the end blended into 6.35 mm corners. The neck
  pocket follows it its clearance out, the fretboard's end is rounded
  with it, the neck bolts keep their end wall to the heel's end beside
  them, and the CAM outlines, the plan view and the FreeCAD model are cut
  to it. The Stratocaster neck template chooses it; the others go back to
  a square end.

- Sharp corners and straight spans in every drawing tool: double-click a
  handle of a curved line (the body's outline, the pickguard, a
  humbucker frame, the contour lines, the headstock's edges and tip) to
  make it a sharp corner, or Shift-click the line to make the span
  straight; a polygon (a stepped top's lines, a drawn truss-rod cover, a
  drawn inlay) is rounded the same way, through a corner or along a
  side. A point carries its mark, `[x, y, "corner"]` or `[x, y,
  "round"]`, so the build, the templates and the editors draw the same
  line.

- An epoxy tray over the top (`body_epoxy_tray_depth`): the top routed
  that deep inside a rim of wood at the edge (`body_epoxy_tray_rim`,
  4 mm), round a wall as thick left standing round every route and hole
  in it, for epoxy to be poured in and sanded flush. `Body_top` routes it
  first (a pocket can now leave islands standing), FreeCAD models it, and
  the plan view, the DXF and the body editor draw it.

- Symbol fret markers (`inlay_style`): `runes`, a rune of the Elder
  Futhark at every marker fret, chosen for each in the inlay editor with
  what it stands for, or all at random (`inlay_runes`; a default set of
  wealth, strength, protection, wisdom, protection, the sun, victory, the
  horse, mankind and heritage), `cross`, Latin crosses, and
  `iron_cross`, the cross pattée. Each is as large as its fret
  space allows, its thinnest part kept wide enough for the 1 mm inlay
  cutter; the runes are drawn as strokes with a round pen
  (`stroke_outlines`), an area they close in filled.

- A heel bevel (`body_heel_relief="bevel"`): a flat slope across the
  neck, its full depth at the body's edge on the centreline, for a neck
  plate to sit on tilted — Ibanez's Tilt Joint. The plate is placed so
  its bolts, square to the bevel, come out in the pocket the end wall
  short of the heel end; `Body_back_small_holes` marks their centres on
  the bevel and its notes say how to drill them by hand at the bevel's
  angle, and the slanting holes are modelled in FreeCAD.
- A neck plate in place of the neck bolts' ferrules (`body_neck_plate`):
  a Fender style four-bolt plate (63.5 × 50.8 mm, its holes 6.35 mm in,
  set with `body_neck_plate_length`, `_width` and `_hole_inset`) or an
  asymmetric one with its treble corner toward the nut clipped
  (`body_neck_plate_clip`), as on Fender's contoured heel. The plate
  fixes the bolts at its holes; it is drawn in the plan view, on the
  DXF's `NECK_PLATE` layer and in the body editor, and must sit wholly on
  the flat back. With `body_heel_relief_line="corner"` the automatic heel
  relief is the heel's treble corner, cut off by a line slanting at 45
  degrees, clear of a plate, and with `pocket` it follows the neck
  pocket's outline the reach out all round (the default `around` keeps
  the U round the heel); a bevel across the corner slopes across it.
- A heel relief on the back where the neck joins the body
  (`body_heel_relief`): a smooth contour or a flat notch,
  `body_heel_relief_depth` deep at the edge, running in to a line drawn
  in the body editor (plum, *Auto heel relief*: a U round the heel
  `body_heel_relief_reach` behind it). It is a ruled surface, so the
  concave neck end between the horns cuts cleanly; it is machined with
  the ball nose in `Body_back_edges` and modelled in FreeCAD, and the
  neck-bolt ferrules sink into its surface (5 mm of wood kept over the
  pocket).
- *Build* floats in the corner while the page's own Build is scrolled
  out of sight, showing *Building…* as it does.
- The toolpath view says the shown program's tool, time, cutting and
  operations under its chooser, with *Simulate* for it beside the
  arrows; one operation is no longer written *1 operations*.
- A pressed body feature (a pickup, the control cavity, the jack) is
  picked too: the arrow keys move it as a drop would, a pickup along the
  neck only.
- An open group's title stays in sight while its fields scroll by.
- Each program in *Every program* has *Plot*: its toolpath plot shown
  below and brought into sight.
- A toolpath plot says which toolpath a cut belongs to under the pointer
  (*Truss-rod channel*, *Tuner bass 1 centre mark*).
- Every part of the plan view says what it is under the pointer (*Neck
  pocket*, *Tuner hole, bass 1*, *Control cavity (back)*).
- An editor over the whole window keeps its status line (at its foot)
  and *Undo* and *Redo*.
- Every toolpath plot says how deep its colours cut: a bar under the part
  from the surface's blue (0 mm) to the deepest cut's red, its depth
  written, drawn larger on a larger part so it reads as shown.
- A pressed handle (the body's outline, the headstock's edges, a tuner
  hole) is picked: the arrow keys move it 0.5 mm, with Shift 5 mm,
  saying where it is; Escape lets it go.
- *Recent ▾* beside Load design lists the last six designs saved or
  loaded in this browser; one chosen is loaded as its file would be.
- *Full window* shows a drawing (an editor's or a result plot) over the
  whole window, every handle working; *Close* or Escape puts it back.
- A ruler over every drawing (*Measure* in its corner, the result's
  plots too): drag its ends, which snap to handles and holes (Shift
  keeps it level or upright), or its line; its length and how far it
  runs each way are written at its middle.
- *Find a setting* marks the words found in the fields' names.
- On a touch screen two fingers pinch an editor's drawing or a result
  plot about their middle and move it with them.
- Dragging in the editors, a label by the pointer says how far it has
  moved or where it is: a body handle or feature along the neck and
  across it, a turn's angle, a headstock edge handle's or tuner hole's
  distance from the nut and the centreline or edge.
- Tuner holes move in the headstock editor: a dragged hole slides along
  its edge, kept as far from it as it was, so the tuner's key stays out
  past the edge (Shift-drag moves it anywhere), and a dragged edge takes
  its holes along, each kept as far from the edge as it was; two holes too close together are named there too.
  The places go to the new `tuner_hole_points` (a fitted outline is
  fitted round them); changing the style or its tuner settings, *Start
  over* or a neck template lays the holes out by the style again.
- A short tour of the basic path (*Tour* in the header, and by itself on
  the first visit): the instrument, the body, the headstock, the
  settings and Build, each lit up in turn with *Next*; in the drawings a
  pointer pulls a handle or slides a pickup and puts it back, showing
  what to do without changing the design. It ends asking for Build.
- *Print* beside the summary prints a sheet for the workshop: the
  guitar, the summary, every program and the plan view, the rest of
  the page left out (the browser's own printing too, once there is a
  result).
- *Save design •* is marked while the design differs from the one last
  saved or loaded (remembered across a reload).
- A zoomed drawing or plot has a chip in its corner that says how far it
  is zoomed and fits it again (*2.7× · Fit*): a touch screen's way back.
- An SVG or DXF dropped on an editor's drawing is imported as its
  outline (the inlay marker in the inlay editor), as *Import* does; the
  drawing is outlined and the banner says so while it is dragged.
- A design (.json) dropped anywhere on the page is loaded, a banner
  saying so while it is dragged; any other file dropped is refused
  rather than opened by the browser in the page's place.
- Ctrl/Cmd+S saves the design and Ctrl/Cmd+O opens one, in place of the
  browser's saving and opening a page.
- A build that stops at a value that cannot be read offers *Go to
  Thickness*: the field's group opened (or its editor's *Settings*) and
  the field selected.
- A group of the form with changes has *Reset 3 to defaults* at its top:
  after asking, its changed settings go back to their defaults, as one
  Undo step.
- *Show only the settings changed from their defaults* says how many
  there are in all.
- `/` anywhere but a field goes to *Find a setting*.
- A value that cannot be read (not a number, broken JSON) is marked red
  once it is given, the reason under it, instead of only at the build;
  the build's message names the field by its label too.
- In a number field Shift+arrow steps by 10 and Alt/Option+arrow by 0.1.
- The form's groups open as they were left: the ones opened by hand are
  kept in the browser across a reload, another instrument or a loaded
  design.
- Enter in *Find a setting* goes to the first setting found, its value
  selected; Escape clears the search.
- *Shortcuts* in the header (or `?`) lists the page's keys and mouse
  moves.
- The tab's title is the guitar's name, with *Building…* in front while
  it builds; a build that ends with another tab in front says there how
  it went (*✓ Built*, *✗ Build failed*) until the page is seen again.
- A changed setting shows its default under it while it is selected,
  with *Reset to default*.
- Escape closes an open *File ▾* menu.
- The plan view and the toolpath plots zoom as the editors do:
  Ctrl/Cmd+wheel or a pinch, a drag to move, a double-click to fit.
- Quick links at the top of the right-hand column, kept in view while it
  scrolls: *Result*, *Body*, *Headstock*, *Inlays* and, on a narrow
  screen where the form comes last, *Settings*.
- A build's result says so once the design has changed since (and the
  files are no longer its own), with *Build again*; back as built (an
  undo, say), the note goes.
- Zoom in the editors: Ctrl/Cmd+wheel or a trackpad's pinch zooms a
  drawing about the pointer; zoomed in, dragging its background moves it
  and a double-click fits it again.
- A field's meaning shows under it while it is selected, in the form or
  an editor's *Settings*: on a touch screen too, where nothing hovers.
- Ctrl/Cmd+Enter builds, from anywhere on the page.
- The design is kept in the browser: every change (and the guitar's
  name) is saved there, and the page puts it back when it is loaded
  again, so a reload or a closed tab loses nothing. *Reset* starts
  afresh.
- *Show only the settings changed from their defaults* under the form's
  search: what has been set, at a glance (an editor pane's settings too),
  or a note that nothing is changed.
- *Find a setting…* above the form: only the settings whose name or
  meaning holds every word typed show (one in an editor's pane too),
  their groups and folds open; emptied, the form is as it was.
- *Turn upright* in the body editor: the drawing shown standing, the
  neck up (*Turn sideways* lays it back down, the default), a view only —
  every handle drags as before; the browser remembers the choice. The
  headstock and inlay editors stay as they are.
- The editors' outlines to a CAD program and back: *Export DXF* and
  *Import DXF* in the body, headstock and inlay editors, as *Export SVG*
  and *Import SVG* do for drawing programs. The DXF template (R12, 1:1 in
  millimetres) has the SVG's layers by their ids, the outline a polyline
  with a point at every editor handle, so read back unchanged it gives
  the same handles. Any ASCII DXF is read without a library: lines, arcs,
  circles, ellipses, polylines with bulges and splines (NURBS, or through
  their fit points as CAD programs draw them), in the drawing's units,
  pieces that meet end to end joined into one outline.
- Engraving drawn on the headstock face in another program: the headstock
  editor's *Export SVG* template has a *Pattern* layer (and the lettering
  in its reference layer), and *Import SVG* reads its lines, shapes drawn
  beside the outline and pictures pasted in (their dark shapes traced) as
  `headstock_engraving_lines`, engraved with the lettering in
  `Headstock_engraving`, `headstock_engraving_depth` (1 mm) deep, kept
  clear of what the lettering keeps clear of, and drawn in blue in the
  editor.
- The inlay marker drawn in another program: *Export SVG* in the inlay
  editor saves the marker as an SVG template, 1:1 in millimetres, in its
  first fret space with the frets, the board's edges and, dashed, where
  its corners fit every marker; *Import SVG* reads its corners back (a
  curve as corners within 0.05 mm of it), holding each inside the dashed
  line, as the drawn marker. A template's page is now as wide as its
  notes under a small drawing.
- *Start from* in the inlay editor: a marker style chosen there is loaded
  at once (*Load* loads it again), to draw on from there.
- A jig for filing the nut's string slots (`nut_jig`), cut from sheet in
  its own program `Jig_nut_slots`: a comb 3 mm thick
  (`nut_jig_thickness`) that stands on the fretboard against the nut, its
  underside on the radius and a leg at each end hugging the board's
  edge, with a slot at every string's place on the nut as wide as the
  string (`nut_jig_gauges`, a usual set by default: .010-.046 on a
  guitar, .045-.105 on a bass) plus `nut_jig_slot_play`, down to the
  frets' height. The string's nut file run through its slot starts the
  nut's slot where the string goes. Laid out along a slanted or fanned
  nut's face too; refused with a locking nut or a zero fret. One cutter
  cuts it, `nut_jig_tool_diameter` (0.6 mm, the fret-slot cutter's size)
  at the fret-slot speed: the notes name the slots it is too wide for.
  The FreeCAD model shows it standing against the nut (`NutSlotJig`).
- Surface patterns drawn in another program: the body editor's *Export
  SVG* template has a *Pattern* layer with the engraving there is, and
  *Import SVG* reads its lines back, where they were changed, as the new
  `drawn` engraving pattern (`body_engraving_lines`), engraved with the
  V-bit and cut back like any pattern to where the top may be engraved;
  an emptied layer takes the engraving off. Shapes drawn beside the
  outline outside the layer count as the pattern too, and a picture
  pasted in (a PNG kept in the file) has its dark shapes traced into
  outlines without any library; a JPEG or a linked picture is left out,
  the import saying why.
- Humbucker frames (`body_pickup_frame`): a frame round every humbucker,
  cut from plastic sheet in its own cover program — a plain `ring` (a
  rounded rectangle like a pickup mounting ring), or `horns` or `hook`,
  traced from the builder's drawing
  (`humbframes.dxf`) and scaled for its opening to be the humbucker's,
  the opening itself the pickup's own (the pickguard's, 70.5 × 39 mm).
  Each pickup's frame is its own, drawn in the body editor
  (`body_neck_frame_points`, `_middle_`, `_bridge_`); it turns, opens
  for seven and eight strings and mirrors with its pickup, and
  `body_pickup_frame_direction` points its horns toward the neck, the
  bridge, or (auto) the neck where they fit and else turns it round. Four
  screws hold it, two past each of the pickup's ears, as far apart as it
  lets them (on the ring, its corners; pilots in
  `Body_top_small_holes`), and two larger holes reach the height screws
  through it. A style's frame that fits neither way is cut back to fit
  round what is in its way (the neck frame round the truss rod's access
  notch and the cutaway, on every template body), keeping its shape
  elsewhere; a drawn frame that does not fit, or one with no room at all
  (a seven-string's hardtail right behind the pickup), is drawn red with
  the reason and refused by the build. Its handles drag beside the neck
  and the body's edge too.
- The body and headstock outlines to draw in another program: *Export
  SVG* in the body and headstock editors saves the outline as an SVG
  template, 1:1 in millimetres — the outline as one Bézier path with a
  node at every handle in the layer *Outline*, and in the locked layer
  *Reference* the neck, routes, cavities and bridge line (or the nut,
  tuner holes with the edge's clearance round them, and truss-rod cover)
  and three registration marks. Edited in Inkscape, Illustrator,
  Affinity Designer or a CAD program, *Import SVG* reads it back: the
  marks place it to the millimetre whatever the program did to its page,
  position or units, and the outline becomes the editor's own handles on
  the drawn line, within 0.25 mm of it (a headstock's edges and tip found
  in it). An outline sent out and read back unchanged comes back exactly;
  the import is one step to undo.
- The neck's back carved with the ball nose alone (`neck_back_cut`
  "ball" in the machining form, `NeckMachiningParameters.back_cut`): one
  program, `Neck_back`, the ball nose roughing in layers no deeper than
  its step-down and then finishing in the same program, with no tool
  change (`Headstock_back` for a laminated blank's headstock). The flat
  roughing and ball finishing in two programs stay the default.
- Truss-rod covers to choose and to draw in the headstock editor:
  `truss_rod_cover_style` a Gibson bell (three screws, the default), an
  Ibanez / ESP style rounded triangle or a PRS style teardrop (two
  screws each), the rounded rectangle there was, or a cover of your own
  (`custom`, its corners and screws in `truss_rod_cover_points` /
  `_screws`), sized by `truss_rod_cover_length` / `_width`. With the truss
  rod adjusted at the headstock the editor draws the cover over its
  trough: drag a corner to draw your own, click its edge to add one,
  Alt/Option- or right-click one to remove it, drag its round handles to
  make it longer or wider. It must cover the trough, keep its screws in
  wood clear of the trough and its edge, and keep clear of the
  headstock's edges and the tuner holes, the editor and the build saying
  why when it does not; the lettering keeps clear of it and by default
  sits past it, at the first place it fits between the tuner holes. It is cut to its own outline (it sits on the face, in no
  recess), and its screws' pilots are started from the face in
  `Neck_top_small_holes`.
- A second barbed-wire inlay style, `barbed_wire_2` ("Barbed wire 2"): a
  knot of barbed wire — two twisted strands, three coils and four barbs —
  traced from the builder's drawing (`barbedwiretrue.dxf`) and joined
  into one piece to cut and glue, across the board at 80 % of its width,
  one at every marker fret (12 and 24 too), drawn smaller where the fret
  space is short to keep 1.5 mm from the frets. The 1 mm inlay cutter
  cuts each knot whole, and its pieces come out of the sheet program as
  any other style's. The original `barbed_wire` stays the default.
- The fretboard blank in the machining form: a bought blank's length and
  width (`fretboard_blank_length`, `fretboard_blank_width`, the board
  centred on it; 540 × 70 mm takes the default board and its dowels),
  its thickness (`fretboard_blank_thickness`, 7 mm by default) and a
  carrier board for a blank too short for the dowels
  (`fretboard_carrier_thickness`: the blank glued on it, the dowels
  drilled through it past the blank's ends, the notes giving its size).
  A board longer or wider than its blank is refused; a blank thick
  enough to take the radius deeper than the ball nose's step-down is
  roughed in layers first; a blank leaving the outline cutter little
  frame beside the board is to be fixed down.
- `build-prototype001 --design my_guitar.json` builds a design saved with
  the web app's *Save design* locally — G-code, DXF, and the FCStd and
  STEP models the browser cannot make — read as the web app loads it
  (`webapp.load_design`): an older design brought up to date, a missing
  value the instrument's default, an unknown setting skipped and listed.
- Undo and redo in the web app: **Undo** and **Redo** beside *Reset* and
  in the body, headstock and inlay editors' panes, or Ctrl/Cmd+Z and
  Ctrl/Cmd+Shift+Z (Ctrl+Y), step back and forward through the design's
  changes — a drag, template or removal in an editor, a field changed in
  the form, a reset, an instrument switch or a loaded design — up to 100
  steps. A button's tooltip names the fields its step changes.
- Parts once left to notes are machined where a three-axis router can,
  and modelled where it cannot:
  - A heel-adjusted truss rod's sleeve bore is cut in `Neck_top` from
    the top as a 9 mm slot down to the bore's floor, out through the
    heel end, which the fretboard closes over
    (`truss_rod_sleeve_routed`, on by default; off, a bore to drill by
    hand as before).
  - A locking nut's screw pilots are drilled in a new
    `Neck_top_small_holes` program with the small drill — to size where
    it is no wider than them, else started 2 mm deep as a guide.
  - A Floyd Rose's two trem-claw screw holes are modelled (in FreeCAD,
    the plan view and the DXF's `SIDE_HOLES` layer, checked to stay in
    the body and out of other cavities), placed by the bridge's
    `claw_screw_spacing`, `_height`, `_diameter` and `_depth`; they are
    still drilled by hand, a router cannot drill sideways.
- The battery box and the controls are placed together, so neither
  blocks the other: where the box as drawn keeps the controls from their
  clear place or sits in their way, the controls take the place they
  would have without it and the box moves the least that clears them
  and everything else — nearby first (turning a little if need be),
  else anywhere in the body. A Jackson RR now takes a Gibson cavity, a
  Floyd Rose and a battery box (and a superstrat or active bass layout
  with one), which were refused.
- Telling two outlines apart is quicker: those whose bounding boxes are
  apart are not compared edge by edge.
- Each pickup turns about its own centre: Shift-drag it in the body
  editor, as the control cavity, the battery box and the jack already
  turn (`body_neck_pickup_angle`, `body_middle_pickup_angle`,
  `body_bridge_pickup_angle`, up to 45 degrees either way, a positive
  angle swinging the treble end toward the bridge, on top of a single
  coil's slant and a fan). The route, its screw recesses and a
  pickguard's opening turn with it; a turned bridge pickup still keeps
  its clearance to the bridge.
- Five more body templates traced from straight-on product photos
  (scaled from the frets, the last fret 4 mm ahead of the heel end, as
  the default neck's is; strap buttons and jack rims left out):
  - "Mockingbird style": traced from a B.C. Rich Mockingbird and then
    reshaped by hand in the body editor (the long horn longer and
    sharper, the beak, the bass scoop's front and lower lobe).
  - "Telecaster style", "SG style", "Explorer style" (reshaped by hand
    at its shoulder, bottom corner and wing tip) and "Flying V style"
    mockups; the Flying V's switch, control cavity (turned along
    the wing), jack and battery box all on its treble wing.
- Five more neck templates for the headstock editor's *Start from*,
  mockups traced from the same kind of photos:
  - Stratocaster: flat six-in-line on a slotted nut, the posts 22.5 mm
    apart, the tuner edge redrawn along them.
  - Gibson style: a 17 degree "open book" three-a-side.
  - Flying V: a 17 degree three-a-side narrowing to a rounded point.
  - Explorer: a 17 degree six-in-line "hockey stick", its tip hooked
    over to the treble side (drawn fuller by hand), the original's row of
    posts along its steep tuner edge.
- `tuner_inline_offsets`: a row of tuners' posts where they are given
  (one per tuner, across the headstock from the centreline) instead of
  on the strings' lines, so the row can run along a steep drawn edge; the
  strings then bend at the nut toward their posts.
  - Mockingbird: the B.C. Rich three-a-side, its top rising to a point
    (drawn higher by hand).
- DXF export: every build writes `Prototype001_plan.dxf`, the whole
  instrument's plan outlines (body, neck, headstock, fretboard, nut, fret
  slots, inlays, tuner holes, cavities, holes, wire holes, carve, steps,
  contours, engraving, plates), a layer a kind, and
  `Prototype001_covers.dxf`, the sheet plates side by side for cutting
  with their holes, slots and labels. R12 ASCII DXF in millimetres,
  written without a library; listed in the web app's downloads and the
  command line's output.
- String ferrules: every hole a string passes through the body by (a
  hardtail's, single-string bridges') gets its ferrule's counterbore from
  the back, drilled in `Body_back` where the ferrule hides it
  (`body_string_ferrule_diameter` × `_depth`, 8 × 6 mm on a guitar,
  9.5 × 6.5 mm on a bass; 0 deep leaves them to the builder).
- The bridge's fitting notes (its routing sheet, what to check, what is
  left to the hand) are given in `Body_top`'s notes; a seven- or
  eight-string Floyd Rose's note says how to have the deep-dive pocket cut
  under the spring cover.
- Pointed headstocks: drawn edges whose tip corners meet make a sharp
  point (a Jackson style tip) instead of a tip line.
  - In the headstock editor a tip corner dragged within 3 mm of the
    other snaps onto it; the point then moves as one, and Shift-drag
    parts the corners again.
  - The edges may narrow to the point over their last run; a pinch or a
    crossing anywhere else is still refused.
  - The neck's outline program cuts the point, and the FreeCAD model is
    lofted wide and cut back to it.
- A `camo` engraving pattern, cut as a relief:
  - Closed, lobed woodland shapes with one to three arms, stretched one
    way and laid densely; a shape that does not fit is tried with fewer
    arms, then smaller and rounder, so the gaps fill — the smallest still
    12 mm across.
  - Shapes at different levels lie over one another (the deeper shows
    where they overlap, each keeping half its outline showing); shapes at
    one level, and any two side by side, keep 3 mm apart.
  - Each is cleared flat to one of four levels, a quarter of
    `body_engraving_depth` apart (0.5, 1, 1.5 and 2 mm by default); one
    wholly inside another is cut on from its floor.
  - `Body_top_relief.nc` cuts them with a flat end mill
    (`relief_tool_diameter`, 3 mm); the FreeCAD model cuts them and the
    body editor shades them by depth.
  - On a carved or stepped top they keep to a level face.
- Wire channels between the cavities (`body_wire_channels`, on by
  default):
  - Every pickup route is wired to the controls, nearest first, so a row
    of pickups chains to them; a separate switch cavity joins the chain
    the same way (a Les Paul's toggle by its neck pickup), and a battery
    box's lead runs straight to the controls.
  - The bridge's ground wire runs from the controls to a tremolo's spring
    cavity, or else the nearest bridge route or hole.
  - Under a pickguard the channel is routed from the top (10 mm wide, up
    to 16 mm deep) in `Body_top`.
  - Every other way is a straight hole drilled by hand (6 mm, the ground
    3 mm). Its height and angle are found so the bit gets in through the
    cavity's open face, the hole keeps 3 mm under the top and over the
    back and 2 mm from other cavities, and it opens into both cavities.
  - Each hole is modelled in FreeCAD, drawn dashed in the plan view and
    given in `Body_top`'s notes (from where, the angle, the aim, the
    length).
  - A way no straight hole fits is left to the builder with a note.
- An inlay editor in the web app (*Inlay design*, under the headstock
  editor):
  - It draws the first fret marker's space on the board with the chosen
    style's marker in it, and the whole board below with every marker.
  - Dragging a corner, adding one (click a side) or removing one
    (Alt-click or right-click) draws your own marker: the new `custom`
    inlay style, its corners in `inlay_points`.
  - Every marker is that shape fitted to its own fret space and the
    board's width there.
  - A dashed line shows where the shape fits every marker (1 mm from the
    frets and the edges); a drag stops at it, and the panel names the fret
    a shape does not fit.
  - *Start over* goes back to a block.
  - Drawn markers are cut, sheet-cut as pieces and modelled like the other
    styles, with slanted and fanned frets too.
- An ESP LTD Alexi Hexed style body template (mockup, not the original):
  - The Jackson RR style outline (ESP's Alexi body is an offset V after
    Alexi Laiho's Jackson RRs).
  - Loading it in the body editor also sets the Hexed's look
    (`BODY_TEMPLATE_VALUES`): one bridge humbucker under one volume pot,
    a Floyd Rose, and its graphic as a stepped top.
- A stepped top (`body_stepped_top`, `body_top_step_height` 1.5 mm): the
  top lowered in bands along the edge, the middle at full height and each
  band nearer the edge a step lower.
  - Each step's line is drawn (the shape's `step_points`, straight lines
    between points, edited with diamond handles in the body editor), or
    taken in from the edge by `body_top_step_insets` (12 and 40 mm;
    *Auto steps*).
  - The Alexi Hexed template draws its steps where the original's
    pinstripes run: two nested arrows from the edge beside the neck pocket
    into the wings, each tail a sharp V at the notch.
  - Drawn lines may meet off the body, in the neck pocket or by the edge;
    the editor keeps the steps' handles on top.
  - `Body_top_steps.nc` cuts the bands in passes along the edge, each
    step's wall true.
  - The FreeCAD model cuts the steps as rings.
  - The back's cavities keep their top wall under the bands.
  - The plan view and the body editor draw the step walls.
- A `pinstripe` engraving pattern: one stripe round the body just inside
  the engraving's margin, following the edge as a painted pinstripe does,
  broken where something is in its way.
- Body templates can set other values besides their shape; the editor's
  confirmation names them.

- More control layouts (`body_controls`):
  - `superstrat`: an Ibanez RG / Jackson style rear cavity with the 5-way
    blade switch in it beside the volume and tone pots. The switch sits in a
    deeper pocket under a 4 mm top; its lever's slot is routed from the top
    into that pocket, and its two screws go through the top 1-5/8 in apart.
  - `volume_1`: one volume pot; the round switch cavity only with two or
    more pickups.
  - `active_4`: an active bass's four pots in a row in a cavity with room
    for the preamp.
  - `jazz_bass`: a Jazz Bass style plate in the top (three pots, two screws
    4.9 in apart).
- `body_jack` "plate": the jack on the Jazz Bass plate, nothing bored from
  the edge (`BodySolid.jack_hole` may be `None`).

- The Floyd Rose and the Kahler for seven and eight strings
  (`string_count` on `FloydRoseSpec` and `KahlerBridgeSpec`). The Floyd
  Rose's widths follow its stud spacing by the margins on Floyd Rose's
  six- and seven-string routing sheets (`FloydRoseSpec.widths()`): the
  seven-string's 84.58 mm studs, 105.92 mm recess and 93.52 mm block
  route, no block pocket deeper than the spring cavity, as drawn; the
  eight-string (no published routing) widened to the FRT8's 95.5 mm
  studs. The Kahler 7327/7328 cutout is 20.32 mm wider, as Kahler's
  installation sheets have it. Widths left empty come from the string
  count.
- Floyd Rose's seven- and eight-string locking nuts (`locking_nut`
  "r7" 47.6 mm, "r8" 53.8 mm with three screws, `LockingNutSpec.screw_count`);
  "auto" fits them with a seven- or eight-string Floyd Rose.
- Single-string bridges (`SingleStringBridgeSpec`, `kind`
  "single_string"): a unit per string, two screws and an optional string
  hole each; on a multiscale each unit stands at its own string's scale,
  square to its string — for fanned basses above all.
- A top-loaded hardtail (`HardtailSpec.string_through` off): no string
  holes through the body, as most bass bridges allow.

- A set neck (`neck_joint` "set", `set_neck_glue_gap` 0.05 mm): the heel
  glued into a tight pocket, Gibson style — no bolts or ferrules, a neck
  angle as for a bolt-on neck, a heel-adjusted truss rod only with its
  spoke wheel; the neck's notes say how to glue it in.
- A one-piece instrument (`neck_joint` "one_piece"): the neck and the
  whole body cut from one blank, as a neck-through whose block is the
  whole body — no wings, no glue lines; its body programs are
  `Neck_body_...` on the neck blank's dowels, and the FreeCAD model shows
  the body as one object.
- Carbon fibre neck reinforcement (`neck_carbon_rods`; the bars'
  `neck_carbon_rod_size` 3.2 x 6.35 mm, 4 x 4 mm, 3.2 x 9.5 mm or custom;
  their start, length and offset): two bars in channels beside
  the truss rod, under the fretboard, checked to leave 2 mm of wood under
  them and beside the rod and the neck's sides; `Neck_carbon_rods.nc`
  cuts the channels with a 3 mm end mill, the FreeCAD model cuts them and
  shows the bars, the plan view dashes them.
- Every field in the web form explains itself on hover (its name
  underlined dotted): taken from the code's own documentation
  (`webapp._field_help`: docstrings and the comments above the
  parameters), with plain words for the settings shown up front
  (`field_help.FIELD_HELP`).
- A zero fret (`nut_style` "zero_fret", `zero_fret_gap` 3 mm): a fret on
  the nut line, the nut a string guide in a slot behind it on the board's
  run-on (`FretLayout.zero_fret_slot`, `LockingNutSpec.set_back`); its
  slot is cut first in `Fretboard_slots.nc` and in the FreeCAD model, and
  drawn in the plan view.
- The headstock editor offers the nut's style in its own pane (shelf,
  Fender slot, zero fret) and draws the nut, the board running on past
  the nut line and a zero fret.
- The web app names the guitar (*Guitar name*, saved with the design and
  naming its file) and downloads every NC program in one ZIP named for it
  (*Download all NC files (.zip)*, `webapp.nc_archive`): a folder a part,
  each program numbered in running order, and a README listing them with
  their tools and run times.
- A neck-through construction (`neck_joint` "neck_through",
  `neck_through_width`, `neck_through_heel_ramp`): the neck blank runs on
  through the body as its centre block (wide enough for the pickup and
  bridge routes by default), the two wings cut from their own blanks and
  glued to its sides. No neck pocket or bolts; the neck's back falls to
  the body's thickness where the body begins. The neck blank's programs
  cut the block's features on its own dowels (`Neck_block_...`) and its
  whole outline full depth; each wing gets the body's programs
  (`Wing_bass_...`, `Wing_treble_...`), every feature reaching it cut
  whole and its edge finishes run on past the glue line so the glue faces
  stay square. The FreeCAD model splits the body into `Neck_block` and
  the wings; the plan view and body editor show the block.
- A left-handed option (`handedness`, "right" or "left", first in the
  form): the instrument built as its mirror image across the centreline
  while the design stays stored as drawn. The body shape and its
  electronics, pickguard and contours (`mirrored_shape`, a `mirrored`
  flag for the traced outline and almond cavity), the bass side
  (`bass_sign`: pickups, bridge, fan, frets, inlays, tuners), a Floyd
  Rose's arm side and a drawn headstock tip flip; the headstock lettering
  is set again so it still reads (its angle 180 degrees less). The body
  and headstock editors show the design mirrored.
- A carved top, Les Paul style, for any body (`body_carved_top` and its
  depth `body_carve_depth`, 9.5 mm, both beside the body editor too,
  `body_carve_rim` 8 mm, `body_carve_margin`
  15 mm; `CarvedTop`): flat over a plateau drawn in straight lines and
  arcs round the neck pocket, the pickups (12 mm, for their mounting
  rings) and the bridge, its tail end a half circle, falling smoothly
  (exact distance transforms, relaxed: no creases or bumps) to a flat rim
  at the edge, the plateau keeping 12 mm clear of the edge so the top has
  room to fall beside the neck pocket and along a cutaway (only the
  pickups' rings, 7 mm round their routes, and the bridge stay flat
  nearer), the rim narrowing
  where the plateau comes near but always
  keeping a top binding's channel on its level. The back's cavities keep
  their top wall under it; `Body_top_carve.nc` roughs it first, to sand
  smooth by hand (its runs linked in the cut; `carve_tool_diameter` for a
  bigger roughing tool, `carve_finish` for a ball-nose finish; about 92
  minutes on a Les Paul with the 6 mm tool, 55 with a 10 mm one); a top
  roundover or binding is cut on the rim and the engraving
  follows the arch. The FreeCAD model cuts it last, under a cubic
  surface with the heights every 4 mm as its control points, light and
  unable to ripple into the plateau, its control points raised where the
  top falls too sharply to follow (by a Les Paul's neck pickup at the
  cutaway it dipped under a corner of the pickup's ring; the rim's strip
  is cut to its level on its own, so no wood is left over the binding by
  the neck pocket), standing 0.3 mm
  clear over the
  plateau so it crosses the top cleanly (a surface a hair above it met it
  nearly tangent, and the cut could leave the body quietly uncut), and
  checks the cut took off the carve's wood.
- More body engraving patterns (`body_engraving_pattern`, beside the
  body editor too): Eddie Van Halen style taped `evh_stripes`, `flame`,
  `ripples` and `crackle`, all laid out from the seed like the scrolls
  (`pattern_lines`).
- More fretboard markers (`inlay_style`): Les Paul `trapezoid`, Jackson
  `sharktooth`, `parallelogram`, `diamond` and Gibson `split_block`,
  each spanning the board between its frets like the blocks, sized to
  its taper, leaning with slanted frets and cut from sheet as pieces;
  the bass side follows `headstock_bass_side`.
- A neck angle (`neck_angle`, degrees; empty: 2° with a Tune-o-matic,
  0° otherwise): the neck pocket's floor sinks toward its mouth
  (`TracedCavity.floor_slope`), cut in 0.1 mm terraces after the pocket in
  `Body_top.nc`; the neck turns about the floor's heel end in the FreeCAD
  model; and the bridge moves so the scale, and the 12th fret halfway,
  hold along the tilted strings (`bridge_scale_line`, `neck_to_body`).
- A low-profile truss rod (`truss_rod_profile` "low_profile"): one
  straight 6.35 × 9.5 mm channel with no step or pocket, as StewMac's and
  Hosco's Hot Rod Low-profile (1/4 × 3/8 in, 4 mm hex key), which fits
  the thin neck by the nut without thickening it; no spoke wheel by
  default.
- A choice of spoke wheel for the truss rod (`truss_rod_spoke_wheel`:
  auto, yes, no; auto fits one at the heel and none at the headstock).
  Without one at the heel the route runs out through the heel's end, the
  adjuster nut at its end face, so no bore or body notch is needed. At
  the headstock a wheel sits in an open trough behind the nut; without
  one, behind a slotted nut, the router cuts only the open start of the
  key's hole, a notch `truss_rod_key_hole_diameter` (8 mm) wide.
- A Telecaster neck: the nut can sit in a slot in the fretboard, Fender
  style (`nut_style` "slot", `nut_thickness`, `nut_slot_depth`): the
  board runs on past the nut line, the slot milled into it
  (`Nut slot` in `Fretboard_inlays.nc`), then carries on at full height
  behind the nut (`nut_slot_lip`, 3 mm) and slopes down to the glue face
  (`nut_slot_taper`, 3 mm; stepped in `Fretboard_outline.nc`), the nut
  glued in. A headstock-adjusted truss rod is then reached without a
  cover (see the spoke wheel). The headstock
  editor's *Start from* loads a whole Telecaster neck (`NECK_TEMPLATES`):
  the slotted nut, a flat six-in-line headstock drawn as a Telecaster's
  and a truss rod adjusted at the heel (or, chosen after, behind the nut).
- The plan view draws the nut on its seat (bone white, or dark for a
  locking nut), and a fretboard that runs on under it (a slotted nut's,
  an R2's) reaches under it and on behind it, with a line where a slotted
  nut's board starts sloping down.
- The fretboard's marker inlays can be cut from sheet: barbed-wire and
  block markers get `Fretboard_inlay_pieces.nc` (part `Inlays`,
  `plan_inlay_machining`), every piece nested in fret order on a sheet as
  thick as the pockets are deep and cut with the inlay end mill, 0.1 mm
  smaller all round than its pocket. Round dots get no program.
- Headless guitar and headless bass instruments (`headless`): no
  headstock or tuners, the neck ending in a 35 mm flat headpiece for the
  string anchor (`headless_length`), and a headless bridge with the tuners
  (`HeadlessBridgeSpec`, `kind` "headless"): a plate screwed to the top at
  its four corners, its footprint kept clear by the pickguard and
  engraving and required to lie on the body.
- Lettering engraved into the headstock face (`headstock_engraving_text`):
  in a single-stroke font (`geometry.lettering`: a plain sans, or Hershey
  Script or Hershey Gothic English converted from Inkscape's SVG fonts by
  `tools/import_svg_font.py`, with ä ö å), placed, sized and turned
  in the headstock editor (drag it there), kept clear of the edge, the
  nut's seat and the tuner holes, cut 1 mm deep with a V-bit following the
  angled face in `Headstock_engraving.nc`; drawn as lines in the FreeCAD
  model. Text parameters are plain text fields in the web app's form.
- Fretboard binding (`fretboard_binding_width`): the board is cut that much
  narrower each side and strips glued along its long edges keep the
  nominal widths; the outline and slot programs say so, and the FreeCAD
  model shows the strips (`FretboardBinding`).
- A decorative engraving on the top (`body_engraving`): Design by Jone's
  scroll motif scattered at random from `body_engraving_seed` (*New
  pattern* in the body editor draws a new one), never more than ten lines
  crowded together nor a line standing alone, kept clear of every top
  cavity, the bridge, the pickguard, the contours and the holes (the
  back's cavities only when one would leave under 3 mm of wood), cut 2 mm
  deep with a V-bit in `Body_top_engraving.nc` (`presets.engraving`,
  `cam.engraving`, `engraving_tool_angle`); drawn blue in the body
  editor and as lines in the FreeCAD model.
- Every pickguard, automatic or drawn, steps round a heel-adjusted truss
  rod's access notch (at least 2 mm clear), so the spoke wheel can be
  turned with the guard on (`clear_of_truss_rod`).
- The bridge is chosen in the body editor's own pane too, beside the
  pickups (its sizes stay in the form).
- The arm contour's starting line can be drawn in the body editor
  (`arm_contour_points`): a green line with round handles, its ends on
  the body's edge, shown while `body_arm_contour_depth` is on; the bevel
  reaches in to it, deepest where it is furthest in
  (`ContourCut.along_line`, `open_catmull_rom`). *Auto arm contour* goes
  back to the automatic one.
- The belly cut's starting line can be drawn the same way
  (`belly_cut_points`): a blue line on the back, seen from the top as the
  outline is, shown while `body_belly_cut_depth` (now beside the editor
  too) is on; *Auto belly cut* goes back to the automatic one.
- A pickguard (`body_pickguard`): shaped to the body (the outline 6 mm in,
  reaching forward beside the neck with a notch for it as a
  Stratocaster's does, on to the bridge, past every pickup, round the
  shorter horn, but on the longer horn's side 8 mm past the pickups,
  flaring out toward the bridge, and on past the bridge's front either
  side of it; `body_pickguard_style` draws it as a Stratocaster's —
  a tongue beside the neck, a rounded tail past the bridge — or a
  superstrat's, close round the pickups; on a V (the Jackson RR) it runs
  100 mm out along the shorter wing; the Stratocaster style template
  comes with a guard traced from a Stratocaster's HH guard, and the Jazz
  Bass style and Design by Jone ones with the same guard fitted to them,
  the Jackson RR style and Les Paul style ones with guards drawn for
  them;
  a drawn guard steps round whichever bridge is fitted, and every guard
  clears the Kahler 7300's plate, 5 mm bigger all round than its cutout
  (`plate_overhang`, drawn dashed in the body editor)) or drawn with
  its own handles in the body editor (`pickguard_points`; a click on its
  edge adds a point, Alt- or right-click removes one, dragging the edge
  moves the whole guard or, onto *Create NC file*, makes its own
  programs, *Auto pickguard* goes back; its openings and holes show cut out of it), with rectangular openings the size of the
  chosen pickup layout's pickups, holes for the pots and selector under it and screws round its
  edge, cut from sheet in `Cover_pickguard.nc` (`presets.pickguard`).
  The control layout `pickguard` mounts three pots and a 5-way blade
  switch in it, Stratocaster style, over a cavity routed from the top;
  the guard then runs on past the bridge on the controls' side; a drawn
  guard that does not cover them is refused.
- Output jack housings (`body_jack`): a side jack (`side`, the default: a
  Les Paul style plate or a barrel jack), a cup jack or Electrosocket
  (`cup`, a 7/8 in counterbore at the edge) or a Stratocaster style top
  plate (`strat`, a 1 in cavity routed from the top). The jack's bore
  now starts where its line meets the drawn outline, whatever the body,
  and runs on into the control cavity (`body_jack_depth`, now optional,
  fixes its length); the body editor warns when it misses the cavity.
  The Jackson RR style template's jack moved to the treble wing's edge by
  its control cavity, aimed at it.
- A five-string bass (`five_string_bass`, "5-string bass" in the web
  app), as the seven- and eight-string guitars are: the four-string's
  values with a 47 mm nut, 18 mm at the bridge, a 77 mm heel, a 4+1
  headstock (Fender Jazz V style) and a five-string hardtail, its Jazz
  Bass route Warmoth's 4-1/8 in five-string one (104 mm). New headstock
  styles 4+1, 1+4, 3+2, 2+3, 5_inline and 5_inline_reverse; a lone tuner
  on one side now gets its edge `tuner_edge_offset` out, and a row's
  fitted edge moves out when its end tuners would sit more than 0.5 mm
  too near it.
- One feature on its own: dragged onto *Create NC file* in the body
  editor, a feature (a battery box forgotten in the first build, say)
  gets its own NC programs with the work zero at its centre instead of
  the index pins, its cover plates included (`cam.plan_feature_machining`,
  `webapp.feature_programs`); each file has a *Simulate* button too.
- The body editor asks to remove a feature dropped wholly outside the
  body: a pickup (the layout turns "custom" with that position empty),
  the controls, the battery box, or one of several pots or neck bolts;
  declined, it goes back. The schema lists each pickup layout's types
  (`pickup_configurations`).
- Rickenbacker style bass humbuckers: the pickup type `rickenbacker` (a
  4003's, or a Seymour Duncan SRB-1: a 90 x 36 mm block, routed 92 x
  38 mm, screwed 82 mm apart) and the bass layout `RR`, one at the neck
  and one at the bridge.
- A drawn headstock's tip can be shaped: one click on the tip in the
  headstock editor adds a handle (`headstock_tip_points`, how far past
  the tip line and Y), dragged out for a pointed or rounded tip or in for
  a notch. Edges and tip are rounded curves through their handles (the
  edges a `SmoothCurve` that may swing past them, the tip a Catmull–Rom
  curve leaving each corner along its edge), so a Stratocaster or
  Schecter style headstock can be drawn; the FreeCAD model,
  the neck's outline program and blank, the plan view and the tuner
  holes' tip clearance all follow it (`HeadstockPlan.tip_points`,
  `reach`, `tip_outline`, `tip_clearance`). A drawn headstock's edges
  were monotone curves that never bulged past their handles: saved
  drawn headstocks now round a little more through theirs.
- A top-mounted Floyd Rose locking nut (`locking_nut`): "auto" (the
  default) takes the Floyd Rose Original R2 with a Floyd Rose bridge,
  "none", "r2" or "r3" choose outright. Its seat runs 16 mm behind the nut
  line (the headstock face and a headstock-adjusted truss rod's pocket
  start behind it), its shelf sits from the frets' tops (`fret_height`):
  the R2's on the fretboard, which runs on under the nut and is milled
  down to it in `Fretboard_outline.nc`, the R3's on the neck on a shim.
  The FreeCAD model drills its two screws' pilot holes; `Neck_top.nc`'s
  notes say how to fit it (`geometry.neck.locking_nut`). In the web form
  `nut_width` now sits in the Neck group beside it, and choosing a nut
  wider than the neck (the R3) widens `nut_width` to it (43 mm).
- The control layout can be turned: the body shape's
  `control_angle_degrees` turns the cavity, its cover and its pots (or the
  Tele plate with its screws and blade slot) about the cavity's centre. In
  the body editor a Shift-drag turns the control cavity, the battery box
  or the jack; round cavities only move. One click on the outline now
  adds a handle there (it took a double-click, which also caught the body
  inside it).
- The control cavity stretches: the body shape's `control_stretch` makes
  the cavity and its cover longer (or shorter) along their long axis from
  their centre, moving a generated layout's end pots (the Tele plate's
  screws, slot and rear pot) out with the ends; `control_stretch_across`
  makes them wider (or narrower), the Gibson layout's pot rows moving
  apart, down to 16 mm wide. The body editor has a square handle at each
  end and each side of the cover to drag.
- A battery box for two 9 V batteries side by side
  (`body_battery_count` 2): 28 mm wider, 56 × 58 mm in a 70 × 72 mm cover
  recess. A basic field in the web form.
- A laminated neck blank (`neck_blank` / `NeckMachiningParameters.blank`
  = `"laminated"`): the neck is cut from its own 20 mm plank first, then a
  block as thick as the plank is glued under the headstock end, and the
  headstock gets programs of its own (`Headstock_top`,
  `Headstock_back_rough`, `Headstock_back_finish`) before the whole
  outline (`Neck_back_outline`).
- The pickup selector can be a micro (mini) toggle: `body_switch`
  chooses a 3-way toggle (1/2 in, 12.7 mm hole, the default) or a micro
  toggle (1/4 in, 6.35 mm); `body_switch_shaft_hole_diameter` now only
  overrides the hole. A basic choice in the web form.
- G-code dialects: `MachiningParameters.post_processor` writes every
  program for GRBL (default), LinuxCNC, Mach3/4 / UCCNC, Marlin or a
  Fanuc-style control, or as KOSY / nccad `.knc` programs (feeds in
  nccad's units, spindle on relay 6, `G99` end) (`cam.GCodeWriter`;
  `GRBLWriter` stays the GRBL default), and `spindle_dwell` waits for the
  spindle in each dialect's own units. Both are basic fields in the web
  app's machining form.
- A Floyd Rose's spring cavity gets its sheet cover: six screws spotted
  on the ledge and `Cover_floyd_rose_spring_cavity.nc`, like the cavity
  covers (`controls.rear_cover`). Its cover recess is 8 mm wider all
  round (was 5 mm, too narrow for the screws).

### Changed

- The Stratocaster and Jackson RR body templates follow the originals
  (the ESP LTD Alexi Hexed one is on the RR's outline): they had been
  reshaped by hand away from them, the Strat's bass horn 7.6 mm longer and
  its cutaways and neck end moved up to 5 mm, the RR's wing tips up to
  32 mm longer and its V notch and neck joint moved. The Strat is traced
  again from its reference drawing (127 control points, within 0.25 mm,
  its neck end straight across), the RR from its reference render (98
  points, 532 mm from the neck joint to the bass wing's tip, the jack on
  the V's edge left out); their labels say "traced from the original".
  The Alexi Hexed template's undrawn steps are 12 and 35 mm in (40 reaches
  the pickup on the RR's own outline).

- A gap in an epoxy tray narrower than the cutter (between two walls, or a
  wall and the rim) is left as wood in the FreeCAD model as in the G-code,
  which never reached it: the model cuts the tray only where the body's
  main tool reaches (`render_prototype001(tray_tool_radius=...)`, passed
  on by the build), not a narrow trench the cutter could not make.

- An epoxy tray's walls round the openings are as thick as its rim at
  the edge (`body_epoxy_tray_rim`), so the wood round the epoxy is as
  wide everywhere; `body_epoxy_tray_wall` (2 mm) is gone, and a design
  saved with it loads without it (`upgrade_design`).

- The Latin cross fret markers are `inlay_style` "cross", *Crosses* in
  the form (they were "iommi_cross"; a design saved so loads as "cross",
  `upgrade_design`), and stand upright as the guitar is played, as a
  rune does: the long arm across the board, the head toward the bass
  edge (they lay along the neck, the head toward the nut).

- The Fender, Gibson and Jackson styles place their controls, jacks and
  pickups as on the originals, measured from straight-on photos (Wikimedia
  Commons; each photo's body outline fitted to the template's to within
  2-5 mm) and the user's Stratocaster drawing: a '52 Telecaster's control
  plate (`TELE_PLATE`, 155 x 32 mm over a 142 x 25.4 mm cavity for 24 mm
  pots, the switch, volume and tone where a '52's are) out on the treble
  side and its cup jack into the side level with the tone pot, its bridge
  pickup slanted 16 degrees and no spoke wheel; a vintage Stratocaster's
  SSS pickguard traced from a photo, its switch and pots as on the
  original over the drawing's own control cavity, its jack's cavity in
  its angled plate and its pickups in the drawing's routes; a Les Paul's
  four pots staggered as on a '59 reissue, an SG's low on the treble side
  with the toggle on the horn and the jack in the top, an Explorer's three
  in a row along the lower treble edge with the toggle on the horn, and a
  Jackson Rhoads' three down the treble wing with the toggle among them;
  the Gibson styles' bridge humbucker 39.6 mm ahead of the saddles.

- The Telecaster neck's headstock looks like a Telecaster's, traced from
  Wikimedia Commons' Telecaster headstock outline (GreyCat, CC BY-SA)
  scaled to 183 mm: as on the Stratocaster its six posts follow the
  strings in a straight row running diagonally across toward the tip, 24
  mm apart from 45 mm (120 mm E to E), the bass edge straight along them
  12 mm out (the template keeps the holes 11 mm from the edge,
  `tuner_edge_offset`, with 6 mm of wood beside them,
  `tuner_edge_clearance`; other neck templates put back 15 and 8), the
  treble edge swelling out, in to its waist and out to the round lip.
- Easy mode shows the scale length under the style, and a Neck-through
  tick (`webapp.neck_through_changes`): the joint, and what a neck run
  through the body cannot keep — a round heel end goes square, a neck
  plate gives way to ferrules, a rod adjusted at the heel with no spoke
  wheel is adjusted at the headstock; cleared, they go back.
- A cover routed round drawn pots (`rear_pots`) has a screw by each of
  its corners, mid-ledge, as on a Gibson's plate, each over a small tab
  of wood left in the cavity (`COVER_SCREW_TAB`, 5 mm round it, reaching
  2 mm in): just along the side beside a pot, where the tab stays clear
  of it. Corners nearer than `COVER_SCREW_SPACING` (25 mm) to one another
  share one: a Les Paul's four, one beside each pot. The SG style's
  toggle shares the pots' cavity, one cavity for all the electronics
  under one cover with five screws, as on the original. Cover screws are
  drawn solid in the plan view and the body editor, so they stand out on
  the ledge.

- The heel relief reaches out past the heel on the treble side only,
  where the hand reaches round the heel: every line, drawn or automatic,
  stops at a boundary along the neck and runs on along it to the body's
  edge — the neck pocket's bass wall round the heel, by the pocket or
  drawn (the whole heel taken in), the centreline across the treble
  corner — so nothing past it is cut on the bass side. A neck plate tilted
  on a bevel takes the bevel 2 mm past the plate's bass edge. With the corner line the plate
  tilts toward the treble corner, Ibanez style: its bolts lean toward
  the heel end and the bass side, and the plate sits that far toward the
  treble side so they come out either side of the centreline. The
  relief's ends are taken onto the outline exactly, not to its nearest
  corner.

- The credit in the web app's header and footer links Jouni Lappi's name
  to LS Guitars (jounilappi.hopto.org/lsguitars).
- Undo's and Redo's tooltips name the fields as the form labels them
  (*Undo: Thickness*, *Undo: Bridge · Baseplate length*), not by their
  names in the code.
- Each group of the form says in its title how many of its settings are
  changed from their defaults (*Body · 3 changed*).
- The toolpath plots are chosen from a list by part (each program by its
  step) with arrows to step through them, rather than a row of a button
  each.
- An editor's status says what an import made on a line of its own,
  above how the drawing stands, and a problem (what does not fit) in bold
  red, rather than one long sentence.
- A shorter build result: the downloads fold by part (closed, each
  saying how many programs), a program's toolpath plot a *Plot* link on
  its row rather than a row of its own; the summary gives the programs
  in one row (how many, about how long) with each one's tool and time in
  a fold, and no longer says "pins at machine X" for a blank without
  index pins.
- The form's fields are labelled in words (*Pickup frame direction*,
  not `body_pickup_frame_direction`); a field's name in the code, saved
  designs and help shows at the end of its hover text, and *Find a
  setting* finds it by either.
- Tidier editor button rows, each on one line: *Export SVG*, *Import
  SVG*, *Export DXF* and *Import DXF* in a *File ▾* menu; the body
  editor's *Auto* buttons only with their feature on (*Auto pickguard*
  with a pickguard, and so on), *New pattern* only with an engraving
  laid out at random. On a wide screen the form column stays in view
  while the drawings and results scroll, its *Build*, *Undo* and *Redo*
  always at hand, so the editors' own *Undo* and *Redo* show only on a
  narrow screen.
- A *Reroll* button beside the engraving's random seed
  (`body_engraving_seed`), in the form and the body editor's *Settings*,
  lays the pattern out afresh, as *New pattern* does.
- Every setting that changes an editor's drawing sits above it, folded
  under *Settings* (closed until clicked; marked when one is changed): the body
  editor adds the neck's joint, each position's pickup and its place,
  following a fan and the neck bolts' side; the headstock editor the bass
  side, length, tuner holes, a locking nut and the spoke wheel; the inlay
  editor the marker frets, the dots' and blocks' sizes and the binding.
  The instrument-wide settings (scale, strings, handedness, nut width)
  stay at the head of the form. On a wide screen the body editor's
  settings are in two columns.
- The editors' long how-tos are folded away under *How to edit the
  design*, *the headstock* and *the inlays*, closed until clicked.
- The build's result shows first, as soon as it is done: at the top of
  the right-hand column on a wide screen, straight under the build button
  on a narrow one, above the editors — the summary first, then the
  downloads, the plan view and the toolpaths. An error shows there too,
  and the page scrolls to either when it arrives out of view.
- `nut_string_spacing` and `bridge_string_spacing` explain themselves in
  plain words on hover (the gap between neighbouring strings at the nut
  or bridge), instead of the tuner rows' note they were named in.
- The fretboard programs' notes say where to re-touch Z: on the blank's
  untouched top beside the board, not on the radiused surface (1 mm lower
  at the crown, so every cut, the fret slots' first included, would go
  that much too deep); the slot program also says how each slot starts.
- The fret slots are cut at 30 000 rpm, at most 0.2 mm a pass (they were
  12 000 rpm, 0.9 mm), so the 0.6 mm cutter does not snap; both are
  settings in the machining form (`fret_slot_spindle_speed`,
  `fret_slot_step_down`). The 1 mm inlay cutter likewise (it was
  12 000 rpm, 1 mm a pass), for the inlay pockets, a slotted nut's slot
  and the inlay pieces (`inlay_spindle_speed`, `inlay_step_down`).
- A closed engraving line the area cuts (a ripple ring, the pinstripe) is
  turned to start at the cut, so its pieces are no longer split again at
  its seam.
- The web app's build button reads *Build 3D and CNC files* (it was
  *Build Prototype001*).
- A bridge kind takes only the string counts it is made for
  (`BRIDGE_MIN_STRINGS` / `BRIDGE_MAX_STRINGS`), refused before anything
  else is built; a bridge with a string count of its own must carry the
  instrument's, and the web form keeps it in step when the kind changes.
- The six-string Floyd Rose recess is 45.845 / 49.405 mm from the
  centreline (8.89 + 73.91 / 2 and 12.45 + 73.91 / 2, as drawn; it was
  rounded to 45.85 / 49.4).
- Empty optional number fields in the web form say *auto*.
- The FreeCAD script writes its coordinate data to 0.1 micron
  (`SERIAL_DECIMALS`) instead of full floats: a far shorter macro.
- The Tune-o-matic's bass post sits `bass_setback` (3.2 mm, 1/8 in)
  behind the treble one, which is now `compensation` 1.6 mm (1/16 in)
  behind the scale line (was 3 mm, both square): the bridge leans with the
  strings' compensation so every saddle starts mid-travel. A neck with
  its bass side on +Y gets the bridge mirrored (`mirrored_hardware`).
- The neck's notes no longer ask for a filler over the truss rod's route
  under a nut the fretboard runs on under (a Floyd Rose R2's or a slotted
  one): the board covers it there.
- The fretboard's inlay pockets follow the marker outline rounded both
  ways by the inlay end mill's radius (`inlay_fit_outline`), their inner
  corners cut round, so a piece cut from sheet fits them.
- The web app shows the settings that shape an editor's drawing in that
  editor's pane: the pickup layout, controls, pickup selector and
  battery box beside the body drawing, the tuner layout beside the
  headstock's (their rows leave the form; saving and loading are as
  before).
- The bass pickup routes follow Warmoth's rout diagrams: the Jazz Bass
  route is 96 x 20 mm with two round recesses (R8) in each long side
  (it was a plain 100 x 21 mm bar), a screw in each recess outside the
  pickup's sides (a 94.4 x 18.2 mm SJB-1b fits between them); the
  Precision Bass route's two coils are 58 x 28.5 mm (57 mm along the
  neck over both, was 42 mm) and 23 mm over each other, each with a
  round ear (R7) at both ends that its screws go through.
- The headstock is drawn by default (`headstock_outline` "drawn"), so the
  web app's headstock editor is open from the start. Until a handle is
  moved the edges stay empty and follow the fitted outline (a changed
  style redraws them), so the form starts unchanged; *Start over* goes
  back to that. One click on an edge now adds a handle (it took a
  double-click).
- The bass's neck bolts are 56 mm apart along the neck with 5 mm to the
  pocket's end (`body_neck_bolt_spacing_x`, `body_neck_bolt_end_wall` in
  its defaults): the pair at the neck pocket's mouth moves 26 mm out,
  near the body's edge, and the rear pair 2 mm in, its ferrules wholly
  over the pocket. The Stratocaster style template takes the same
  pattern, and the Jackson RR style one moves its front pair out as far
  as its narrow wings allow (50 / 44 mm ahead of the heel end).
- The web app's intro ("What this page does") heads the left column.
  On a narrow screen it comes first, then the buttons
  and the instrument choice with the body and headstock editors and the
  results right under them, and the long form last. The body editor's
  template row wraps instead of running off a phone's screen.
- The body is always drawn: the web form has no body shape dropdown, and
  the default body is the Design by Jone template (`GUITAR_BODY`, a
  `YourDesignShape`) on a guitar and the Jazz Bass style one on a bass.
  `DesignByJoneShape` (the traced DXF) remains in Python; a saved design
  that names it loads as the template.
- The plan view stands upright, headstock at the top (the side view
  turned a quarter turn clockwise, not mirrored), and the web app fits it
  to the window.
- The neck blank is as thick as the neck and headstock need, not a fixed
  40 mm (`NeckMachiningParameters.blank_thickness` now defaults to none):
  a flat headstock's neck comes from a 20 mm plank. The index-pin notes,
  `build.json` (`stock.Neck`) and the web summary give the blank. The needless 2 mm skin
  under the headstock's lowest point is gone.
- A Floyd Rose's spring cavity and block pocket reach deeper in a body
  thicker than the routing diagram's 1.75 in, so the block route still
  opens into the back (bodies over 45.7 mm were refused).

### Fixed

- A square heel goes right down into its neck pocket: its two corners are
  rounded (`Prototype001Parameters.heel_corner_radius`, 3.5 mm; 0 as
  before), as the end mill leaves the pocket's. A sharp-cornered heel stood
  on the 3 mm radius a 6 mm end mill leaves. The fretboard stays square and
  covers them. Under a bigger end mill `Body_top`'s notes say what to set.
- A heel or headstock root drawn aslant meets its flat in a smooth line:
  the neck's rows lie at most 1 mm apart across it (`DRAWN_ROW_GAP`). They
  lay 3 to 3.5 mm apart at the heel, so its edge was cut in steps as long,
  and the FreeCAD model swung up to 1.3 mm past the block there.
- A ball nose's passes are drawn 1 mm wide in the toolpath plots, not the
  tool's whole width with a round end to each: a smooth joint looked
  wrinkled. The plot of a neck's back is a third of the size.
- The neck's back programs follow the model behind the nut. They cut the
  neck's round back or the headstock's flat one, whichever lay deeper, so
  a spike of wood was left standing at each side of the nut, with or
  without a volute: 5 to 19 mm of it, by the headstock. They now take the
  very sections the model and the pictures are lofted through,
  `neck_loft_rows`, moved from the FreeCAD exporter to
  `geometry/neck/loft.py` for them all to share.
- The web app's *Model and report* files are named for the guitar, as the
  ZIPs are: the FreeCAD script and macro, the parameter sheet, the report
  (`My guitar_build.json`) and the plan and cover DXFs, and the `.FCStd`,
  STEP and other 3D formats' files made from them. They were
  `Prototype001_…` whatever the guitar's name; a guitar with none and a
  local build still are.
- The quick 3D model follows what is dragged in the body and headstock
  editors: an outline's point, a pot or a neck bolt moved left it as it
  was until a setting was changed. The page's *Reset* counts the drag too.
- The build's summary gives both blanks of a body with a separate top
  (`body_cap_thickness`), the core and the top each with its size, and
  says when to glue them together; it gave only the glued-up blank, the
  two told only in the index pins' programs. The report has them in
  `stock.Body.separate_top`.
- A neck-through whose headstock is deeper than the body builds: the block
  it needs under the headstock is planned without `neck_blank` "laminated"
  being chosen. The build stopped with an error for the seven- and
  eight-string Jackson RR and the seven-string Alexi Hexed styles, and for
  most styles with easy mode's *Neck-through*, where the setting is hidden.
  Both styles ask for the laminated blank on any number of strings now.
- The block under a neck-through's headstock is as thin as the headstock
  needs, at least 10 mm (`NECK_THROUGH_BLOCK`), not as thick as the body: a
  44 mm one was milled away for up to an hour and a quarter, and the
  outline cut through 88 mm of wood.
- The build's summary names an engraving's cutter by its angle ("60 degree
  V-bit"), as its file and its G-code do: it said "2.3094 mm vee", which is
  the width of the groove. The toolpath plot calls that width the groove's.
- A hole over three times its cutter's width (a 10 mm one bored with a 3 mm
  end mill) is bored in several rings out to its wall: a thin tube of wood
  was left standing between the plunge at its centre and the one pass
  round its wall.
- The shape of the neck's back (`neck_profile_exponent`) can no longer be
  set under its least in the web app: at 0 the neck and the fretboard were not
  drawn, and the error did not say which setting was wrong. The field is
  marked red with the reason, a design saved with such a value has it put
  back to 2 as it is loaded, and the model's error names the setting.
- The web app refuses 0 and less for every size a design does not build
  with at 0 (`setting_limits.MORE_THAN_0`: the neck's, the fretboard's, the
  headstock's, the body's and the bridges'), as it does for the shape of
  the neck's back: the field is marked red, the design
  keeps the value it had, and one saved with such a value has it put back
  to its default as it is loaded.
- An engraved pattern's spacing (`body_engraving_spacing`) of 0 or less is
  refused by name: under 0 the scrolls were laid out without end, which
  froze the page.
- An index pin set exactly at the least distance from the cuts
  (`index_pin_distance` 15 with a 6 mm cutter and pin) is no longer refused
  over a rounding error, as it was on a board with a zero fret and a
  locking nut.
- The FreeCAD model of a neck-through or one-piece guitar has the truss
  rod's route, its sleeve's and the carbon bars' channels in the body's
  block too: cut in the neck alone, they were filled again by the block,
  drawn in the same place. The G-code had them already.
- The parameter sheet's `fretboard_end_position` is the board's end where
  it is cut back to the heel's end (fanned or slanted frets), no longer its
  uncut surface's, 2 mm and more further on.
- The web app shows the truss rod's sleeve and access settings for a
  low-profile rod with a spoke wheel, which they change.
- An imported marker shrunk into a short fret space is thickened there
  evenly until the inlay cutter gets into all of it but its pointed tips.
  A handle under 1 mm wide was left out of the G-code without a word (most
  of a scythe from the 17th fret up), or, thin only in its middle, cut
  straight from end to end, past the drawing and across the board's wood.
- A marker drawn too thin for the inlay cutter (`custom`, or a wider
  cutter) is refused with its fret's number, no longer cut straight past
  the drawing (`inlay_marker_outline`).
- A `parallelogram` marker stands midway between its frets. Its treble
  corner reached 0.1 mm past the fret line toward the nut, into the fret's
  slot.
- An offset outline (`cam.planar.offset_polygon`) no longer spikes far
  out where an edge doubles back on the one before it: the shifted edges
  of an outline folding back for a hundredth of a millimetre (a narrow
  inlay tip, offset twice already to fit the cutter) crossed over 100 mm
  away, and the inlay pocket's raster over that hung the build. Two
  shifted edges' crossing is now a corner only where it lies on both.
- A program's comments are wrapped over lines of at most 80 characters
  (`cam.gcode.COMMENT_WIDTH`). A sender that counts characters, such as
  OpenBuilds CONTROL, only sends a line that fits GRBL's 128-byte receive
  buffer, and it strips `;` comments but sends `( )` ones on: it stalled
  on the REVIEW REQUIRED note, the first line past that, so a program
  never got beyond its first line.
- `tab_length` is the tab left on the part: an outline's cutter now lifts
  over the tab's length plus its own diameter. It lifted over the tab's
  length along its centre's path, while its edge reaches its radius past
  that either side, so the tab came out a cutter's diameter shorter than
  set (2 mm of the default 8 mm under the 6 mm end mill) and was cut
  away under a cutter wider than it (a 10 mm tab under a 12.7 mm one).
  Designs keep their setting and get tabs that long.
- A one-piece neck with a slotted nut (`nut_style` "slot" or
  "zero_fret", or a locking nut on its board) keeps its board's end:
  `Neck_top`'s headstock face cutter ran its centre right up to the
  nut's seat, so its radius (3 mm) milled the board's slope behind the
  nut down to the glue face, leaving a 3 mm shelf and a wall the board's
  height. On every neck the cutter now stops its radius short of the
  seat, its edge cutting the face from the seat's end; where a leaning
  seat ends sooner, a one-piece neck's board is sampled standing there
  and holds it up. The face itself is cut as before; on a neck with a
  fretboard of its own, the passes left out ran level over the seat,
  cutting nothing, and showed in a simulator as a 3 mm shelf.
- The quick 3D model shows a slotted nut (`nut_style` "slot", Fender
  style, or "zero_fret"): the fretboard runs on past the nut line over the
  seat, at full height over the nut's slot and its lip, then down to the
  glue face over the taper, and the nut stands down in its slot (behind a
  zero fret, set back). It drew the board ending at the nut line and the
  nut on the glue face there for every style, so "slot" looked like the
  shelf.
- With `truss_rod_trough` off, `Neck_top`'s notes no longer say the truss
  rod's key reaches its adjuster through a notch behind the nut, which is
  not cut then. On the web app Truss rod trough now stands just before
  Truss rod key hole diameter, which it hides while off, and both
  settings' help says that turning the trough off leaves the key's notch
  out.
- The STEP and other 3D files made in the browser no longer stop with
  "tuner-hole cut produced an invalid shape" for an angled headstock with
  a pointed volute: once its face was cut, the browser's OpenCascade cut
  the neck into pieces at the tuner holes, where FreeCAD's did not. The
  holes and their chamfers are now cut before the face, which trims them
  (a chamfer's cone starts with its hole 1 mm above the face, so it
  crosses the face rather than ending on it); the finished neck is the
  same.
- A truss rod adjusted at the headstock without a spoke wheel lies whole
  in its route (`TrussRodFit.outside` 0): its 6 mm head
  (`truss_rod_nut_length`) was counted outside the route, in the key's
  notch behind the nut, which has no room for it, so the channel was cut
  that much short at the rod's thin end and a stock rod did not go in. A
  neck may now take the next shorter stock rod: the default six-string
  one adjusted at the headstock a 440 mm rod, not 460.
- A tuner hole too near its drawn headstock edge goes in to
  `tuner_edge_offset` when dragged. A hole slides along its edge kept as
  far in from it as it was, so one already too near (a design's bass 3,
  13.9 mm in) stayed too near wherever it was slid, the editor and the
  build refusing it; Shift-drag still puts a hole anywhere.
- `Neck_back_finish` leaves a heel whose back is the blank's planed back
  sharp-cornered, as `Neck_back_rough` left it. The ball nose rested on
  the heel's edge, its tip below the plane, and ran a ring round the
  heel (in eco mode on its own, rounding off the wood the roughing left
  beside it); where the plane alone holds the ball up
  (`surfacing.face_tips`, `raster_finish`'s `face`), it now finishes
  nothing. The passes, spread evenly across the carve, also fell between
  the drop-cutter grid's rows, so one beside the heel, interpolated
  across its wall, dipped up to 0.4 mm into its side; the carve is now
  a whole number of finishing steps across, every pass on a grid row.

- `headstock_bass_side` turns only the headstock round: its outline and
  tuners side for side (a six in line on the treble edge, as a reverse
  one), the strings wound on them the other way round. It turned the
  whole instrument's bass side, so the strings, the frets' slant and fan,
  the pickups, the bridge and the body's contours and heel relief went
  over with it (a Jackson RR style's belly cut onto its short treble wing,
  its leg contour onto the long bass wing). The strings' bass side
  (`Prototype001Parameters.bass_sign`) now follows the handedness alone,
  the headstock's (`headstock_sign`) `headstock_bass_side`;
  `marker_bass_sign`, the same as the strings' now, is gone.

- A build's time estimates count the Z lift speed for every part's
  programs: a neck's, a fretboard's and an inlay's, cut with tools of
  their own, had their lifts timed as rapids, though the writer feeds
  them at the form's lift speed (a Prototype001 neck's back, 63 min with
  a 300 mm/min lift speed, is 81).

- The model check measures each part's tight box
  (`optimalBoundingBox`): FreeCAD's quick one may stand a few hundredths
  off a curved face, and a side jack bored at a Stratocaster's widest
  made a correct body 0.03 mm too wide for the 0.01 mm check.

- A vintage truss rod in a neck with a round heel end (the Stratocaster
  style's) failed in FreeCAD: its walnut strip came out empty. The round
  end's trim lay 0.02 mm out past the neck's end, leaving slivers of the
  loft's flat end beside its apex, on which the strip's boolean failed;
  its curve now lies as far inside the end, crossing it everywhere.

- A body whose cutaway was deepened at the upper frets was lost in
  FreeCAD ("body outline extrude produced an invalid shape"): two of its
  points drawn 0.09 mm apart at the corner's sharp turn, the Catmull-Rom
  tangents there (half the 5 mm spans either side) curled that segment
  back into a loop, and an outline that crosses itself makes no face. Such
  a segment is drawn with its tangents no longer than its own chord now,
  in the page's editor too, every other one as it was (the SG's humbucker
  frames and the Jazz Bass's pickguard had loops as small, now gone), and
  an outline that still crosses itself is refused saying where.

- The quick 3D model's bridge drew a plate across the scale line whatever
  the bridge: a Kahler 7300's lay over the bridge pickup, ahead of its own
  plate. Each is drawn from what it leaves on the body now: a Kahler's or
  a headless bridge's own plate (`BodySolid.bridge_footprint`), a Floyd
  Rose's over its recess, a hardtail's over its screws and string holes
  (its strings into them), a Tune-o-matic's bar on its posts and its stop
  tailpiece on its studs (the strings on to it); a plate on forward under
  its saddles, the unit down in its own routes (a Kahler's baseplate in
  its cutout, a Floyd Rose's block in its route).

- A question asked from a list (a body template in *Start from*, a style)
  could open the list again once answered, in some browsers: the list is
  let go of first and the question opened a frame later. *File › New
  design* goes to the instrument and its style.

- A drawn arm contour, belly cut or leg contour whose line meets the edge
  at a slant stopped there as a wall: the Stratocaster's arm contour,
  its line turning round onto the tail, ended 4.8 mm deep at the tail's
  edge and 42 mm in, a notch in the model and the top's toolpaths. At
  either end the bevel now runs out over as far along the edge as it
  reaches in there (`ContourCut.along_line`), ending on the line's end
  at about the angle it falls across.

- On a phone the application like UI's menus past the screen's edge were
  out of reach: those that do not fit now fold, the last first, under a
  » at the bar's end, each opened from there as from its own title, and
  a menu is kept on the screen (scrolling if it is longer than it).

- The neck's and the fretboard's programs kept their own 6 mm tools at
  10 000 rpm whatever the machining form said: they are cut with the
  form's flat end mill and ball nose now, their sizes, depths and speeds
  (`NeckMachiningParameters.with_form_settings`). A flat end mill too
  wide for the truss-rod channel (8 mm for a 6 mm channel) leaves the
  route to the small end mill, in `Neck_top_small_holes`.

- A design whose neck behind the nut had two points on one another in
  some of its loft sections (a locking nut, a zero fret and a drawn root
  behind a 10 degree headstock's nut) made a FreeCAD model that never
  finished: FreeCAD's polygon dropped the repeated point and the neck's
  loft stalled matching that section with the others. No loft section
  gives a point twice now (`LOFT_POINT_GAP`, 1 µm).

- A carved top on a V body (a long outline with sharp points) did not
  build: FreeCAD's cut of the rim strip's slab left it whole, so the strip
  took the whole top 8 mm off and the carve found nothing to cut ("no
  cut took off about ... mm3"). The strip and an edge's rings are cut by
  `slab_outside` now, kept only when the outline's prism came out, a
  little fuzz tried when not.

- `headstock_bass_side`'s help said it only swapped the headstock side for
  side; it sets the whole instrument's bass side (the tuners, the
  pickups' slant, the contours, a fan and the heel relief, which stays on
  the treble side), and now says so, pointing a headstock with its tuners
  on the treble side to a reverse `headstock_style`.

- A heel wider than the final fret with a round end (`heel_width` 58,
  `neck_heel_end` "round") cut the fretboard's outline out to 762 mm
  either side of the board: cut round, the heel's outline had its tip on
  the centre twice, 2e-16 mm apart, and the toolpath round it took the
  edge between them for a corner and ran out along it. The epoxy tray's
  wall round the neck pocket spiked as far (a strip across the body left
  out of the tray, FreeCAD's tray cut with it). `clip_to_heel_end` gives
  no point twice now, and `offset_polygon` passes over a point within a
  micrometre of the one before it, whatever outline it is given.

- A carved top with a bevel round the top's edge (the Mockingbird style's)
  did not build: every contour on the top was taken for an arm contour,
  and the error said to set `body_arm_contour_depth` to 0, which did
  nothing. A carved top now takes the whole top: an arm contour, a top
  bevel, steps and an epoxy tray are left out under it, and a stepped
  top leaves out the arm contour, the top bevel and the tray (the page
  hides them meanwhile); an epoxy tray on a neck-through is left out too.

- Choosing the vintage truss rod (`truss_rod_install` "back") sets what it
  needs instead of leaving a design that does not build: the adjustment
  at the heel, the spoke wheel to auto, the standard rod and a flat
  headstock (the status says which changed). Setting one of those
  otherwise while it is chosen goes back to the rod routed from the top.

- *Design › Neck* draws a neck run through the body (the Mockingbird
  style's) paler inside the body, a dashed line where the body begins:
  drawn whole in the neck's colour, the body's centre block looked like a
  huge heel. The ramp's setting (`neck_through_heel_ramp`) has its
  picture there.

- Rune inlays come out the same in every build, and never crossing
  themselves. A rune's outline started wherever a set's order put it,
  which changes from run to run; and as the runes are drawn on round
  numbers, the tracing grid had points on the outline itself, where it
  zigzagged. Now and then (about one build in sixteen) algiz's sides then
  touched where its arm leaves the staff, crossed once fitted to its fret
  space, and FreeCAD's inlay cut failed: the script stopped before the
  body, and saved nothing. The grid is now shifted off the strokes' round
  numbers (`GRID_SHIFT`), and each outline traced from its first edge in
  the grid's order.

- The FreeCAD script made in the browser saves its `Prototype001.FCStd`
  and `.step` beside itself, wherever it is run: it saved them to the
  browser's own `/build` folder, which no computer has, so FreeCAD made
  the model but kept nothing of it, and an export to another format read
  an older `Prototype001.FCStd` lying there instead.

- A design restored on opening the page that had a setting put back to
  its default (it showed an error) left the page without a first state:
  every build then said the design had changed since it, and nothing
  could be undone. Undo now starts from the repaired design, and from the
  first values it can read.

- The FreeCAD script cuts the tuner holes' chamfers in a cut of their own
  after the holes: cut with them in one, a chamfer's narrow end on its
  hole's wall, a headstock (the Fantomen's) came out as no shape at all.

- An outline template read back keeps its sharp corners: a body's
  (`fit_closed_spline` takes the drawing's `corners` and gives them back
  in `BodyFit.corners`), and a headstock's at its tip, a sharp tip corner
  (its edge's last point marked) and sharp tip points, as a Dean V cut
  has (`fit_headstock`); they came back rounded, with handles added to
  draw the corner. A tip corner the drawing turns only a little at is
  kept sharp only where the tip fits closer so.

- The volute's depth (`headstock_pointed_volute_depth`) can no longer be
  0 while the volute is on: none would be no volute, so it is turned off
  for that. The form marks the depth red as soon as it is 0 or less with
  the volute on (or the volute is turned on with it so), in its editor's
  copy too, which passes no such value on, and Build stops at it naming
  it; a design loaded so has it put back to its default, and the model
  says which setting it is (it said only "The volute's depth must be
  finite and positive").

- No step on the headstock's face behind the nut: the FreeCAD face cut,
  which carves the face down from the nut's seat along its transition,
  started level with the seat and only touched the loft's flat top there,
  and FreeCAD's boolean then skipped the whole transition, leaving the
  loft's rough drop 17 to 24 mm behind the nut and the face 0.5 mm proud
  all the way out. It now starts `FACE_CUT_SEAT_DROP` (0.05 mm) below the
  seat at the seat's end, easing up to the transition's own line, so it
  crosses the top and cuts clean.

- Turning the headstock's bass side round (`headstock_bass_side`) no
  longer turns the fret markers: those that differ side to side (the
  trapezoids, sharkteeth, split blocks, a drawn marker, the runes) stay
  as drawn, the inlay editor with them; a left-handed build still
  mirrors them with the rest (`Prototype001Parameters.marker_bass_sign`).

- A Stratocaster headstock's round end is round in the FreeCAD model: it
  was lofted through two sections 2.5 mm apart, 6 and 32 mm wide, leaving
  a flat face and a lip. The headstock's loft sections now close in where
  its width changes more than `MAX_HEADSTOCK_WIDTH_STEP` (1.5 mm) between
  two (down to `MIN_SECTION_GAP`, 0.2 mm), and the Stratocaster neck's
  edges run on round the end to 1.2 mm apart, not to a straight cut 6 mm
  across.
- A crease along the neck's sides just behind the nut in the FreeCAD
  model (a Stratocaster's, about 15 mm past the nut, up to 1 mm out) is
  gone. Past the nut the headstock transition's top edge was held at the
  nut's width, 0.2 mm short of the neck's own next station only 0.03 mm
  further on, and the loft bent sharply between them. The edge now widens
  with the neck past the nut, and the neck's own stations pick up again at
  least `NECK_SPLICE_GAP` (1 mm) past the transition. Only the model had
  it: the neck's G-code follows the neck's own surface, which was smooth.
- The Stratocaster neck's back runs straight onto its headstock: a 16 mm
  headstock 4 mm below the glue face under a 17 mm neck stepped 7.7 mm
  down. The template now has a modern C neck (20.8 mm at the first fret,
  22.1 at the twelfth) and a 15 mm headstock level with the glue face
  (`headstock_face_drop` 0), as on the original.
- The Stratocaster template's neck end is straight: its face under the
  neck bowed out 1.2 mm and curved back 6 mm on the bass side, a bend seen
  below the neck pocket's floor. It now runs straight across between two
  sharp corners, rounding off into the sides, as on the drawing.
- A contour no longer runs out onto a horn: a Stratocaster's belly cut,
  deepest at the bass horn's root where the side only narrows on to the
  waist, ran out along the horn to its tip. A contour that would reach
  ahead of the side's horn root moves back along the edge to start there
  (`_behind_horn`); the Stratocaster style's belly cut is 190 mm long,
  from the horn's root back past the waist.
- The bridge pickup can be moved up to a Kahler's plate: its route stopped
  at the saddle line, 11.5 mm short of the plate (the Design by Jone
  body), and a pickup dragged nearer jumped back. The route may now reach
  on past the saddle line, keeping `body_bridge_pickup_clearance` (3 mm)
  from the bridge's routes, plate and holes as before; only the pickup's
  centre stays ahead of the line, where the strings end. The other
  bridges' limits (their holes and routes) are unchanged.
- The credit's link in the web app's header and footer goes to LS Guitars
  at https://jounilappi.hopto.org/lsguitars/ (it pointed at a wrong host,
  jouni.lappi.hopto.org, over plain http).
- Choosing another body under *Start from* works again: a template that
  leaves its jack's inset out (`jack_inset`, worked out) wrote the text
  "null" into that field, which no field reads, and every body after it
  failed with "Jack inset (jack_inset): Not a number". It is left empty
  ("auto") now.
- A shaped headstock tip (the Gibson's, a Les Paul's or an SG's) is in
  the 3D model, not cut off square: the tip leaves its corners along the
  lofted headstock's sides, and FreeCAD's cut grazing them failed and
  left the loft's end. The cut now crosses the sides square to them, from
  where the tip is `TIP_CUT_CLEARANCE` (0.3 mm) inside them.
- The heel relief's settings say what they do in plain words: the kinds
  (none, contour, notch, bevel) and the lines (round the heel, along the
  neck pocket, across the treble corner) named for the shape they cut,
  and the depth, reach and line explained without the code's names.
- A heel bevel with no neck plate on it slopes at its sides too: from its
  line it rises to the face over `HEEL_BEVEL_SIDE_RUN` (15 mm), a slanted
  side, not a wall the slope's depth deep where it runs along the neck
  (the pocket's bass wall, the treble side). With a plate on it, it stays
  flat to its line for the plate to sit on.
- A contour heel relief fades in along the body's edge from nothing at
  either end (`HEEL_RELIEF_FADE`, 10 mm), so where its line meets the
  edge (by the pocket's bass wall, at a cutaway) it runs out smoothly, not
  as a wall its full depth deep at a right angle.
- A heel relief round the heel, by the pocket or drawn takes in the whole
  heel: its line stops at the neck pocket's bass wall, not the
  centreline, so it no longer cuts through the middle of the heel (a
  contour, a notch or a bevel alike); out past the heel it still reaches
  on the treble side only, and across the treble corner it still stops
  at the centreline.
- A heel relief's layers stay one simple outline where the body's edge
  turns sharply in (a Les Paul's cutaway by the neck): the points past
  the edge crossed there, and FreeCAD left the relief uncut.
- The body editor draws an automatic contour's line (the arm contour,
  the belly cut, the heel relief) as it is cut, not as a curve through
  its handles: a heel relief by the pocket follows the pocket's corners
  and one round the heel its U. The handles spread evenly along the line.
- On a phone the results fit the screen: a file's links wrap and its name
  breaks after an underscore, so its Simulate button stays in view (the
  table ran past the screen's edge, where the results clip it).

- A new version of the web app shows on a plain reload, whatever cached
  the page: the manifest is fetched past every cache (a URL of its own),
  and a page whose stamp (`tools/build_site.py` stamps `index.html` with a
  hash of itself) is not the manifest's loads itself once more at a URL
  no cache holds. `tools/serve_site.py` serves the site locally with
  `Cache-Control: no-cache`, and `site/.htaccess` does so under Apache
  (MAMP).

- A design put back on loading the page, or loaded from a file, never
  stays in error: whatever would make an editor show red (an error, a
  neck bolt with no room, a feature outside the outline) is put back to
  its default, the settings that cause it found by trying the changed
  ones, and the status line names them (Undo takes it back).
- The body editor no longer stays empty when a design's neck bolts have
  no room (after a reload, or a design loaded): it draws them where they
  are asked to go, to be dragged where they fit, and says why in red; the
  build still refuses them.
- The type check passes with mypy 2.4 again: the web app's form reads a
  field's default factory only once it is known to be callable, not
  through a `type: ignore` the newer mypy refuses.
- A drawing's *Measure*, *Full window* and zoom chips sit in a strip of
  their own above it, no longer over its top (a toolpath plot's title).
- A body thickness (`body_thickness`) of zero or less no longer stops the
  build at the first neck bolt ("Neck bolt 1 hole diameter and depth must
  be finite and positive."), whose hole depth comes from the thickness:
  the build says "Body thickness must be greater than zero." (or "must be
  finite"), in the body editor too. A body too thin for what is cut from
  it is named the same way: no thicker than the neck pocket
  (`heel_thickness`) on a bolt-on neck, the pocket and the thickness
  instead of the bolts; no thicker than `body_rear_cavity_top_wall`, the
  thickness instead of the control cavity's depth; thinner than the
  neck's wood at the 12th fret on a neck-through or one-piece neck, the
  thickness instead of the neck's back.
- The wheel over a selected number field no longer changes its value
  (a notch at a time, unseen) but scrolls the page as it does elsewhere.
- A loaded design (and the one the page puts back) no longer shows the
  drawn body's outline and placements, or another instrument's own bridge
  (a five-string bass's hardtail), as changed when they are as the
  instrument has them: the instrument's own variant is now its fields'
  default.
- The *Build 3D and CNC files* button is no longer squeezed beside
  *Reset*, *Undo* and *Redo* on a wide screen (77 px wide, its words on
  four lines): it has a row of its own, as wide as the column.
- A form group's *Advanced* fold no longer stays marked changed once
  its fields are back at their defaults.
- A small part's toolpath plot (a cover plate, a humbucker frame) is wide
  enough for its title: the lines over the part are no longer cut off at
  the plot's edge.
- A main tool wider than 6 mm (`tool_diameter`) no longer stops the
  build at the index pins ("Index pin 1 (6.0 mm) is smaller than the
  8.0 mm tool"): `index_pin_diameter` is empty by default, 6 mm dowels
  or as wide as the tool where it is wider (an 8 mm end mill takes 8 mm
  dowels), and each index-pin program names its dowels' size. Dowels
  set narrower than the tool are refused with what to set, and a
  design saved with the old 6 mm loads empty.
- The body editor's templates load the same way: one chosen in *Start
  from* loads at once (*Load* loads it again; declined, the choice goes
  back), and what the template before it set besides its shape and is
  still as it left it goes back to its default — the Alexi Hexed's
  single pickup, one volume, Floyd Rose and stepped top are no longer
  left on a Les Paul loaded after it, while a value changed since stays.
- A neck template loaded in the headstock editor no longer keeps the
  tuner places and tip of the one before it: the tuner and tip settings
  it does not set go back to their defaults (`NECK_TEMPLATE_RESETS`), so a
  Telecaster after an Explorer no longer has the Explorer's row of posts
  outside its outline. A neck chosen in *Start from* loads at once, its
  `headstock_style` with it (*Load* loads it again), and Start from shows
  no template until one is loaded.
- A drawn headstock is its edges: the fitted outline it would start over
  from no longer stops it when that would narrow to nothing ("The fitted
  headstock narrows to -11.5 mm at its tip, 220 mm from the nut" on a
  long or Flying V style headstock), and the headstock editor opens on
  any drawing — one whose edges cross included — with the problem named.
- A saved drawn headstock whose tuners no longer fit it (a changed scale
  or nut moves an in-line row's posts nearer the edge) opens in the
  headstock editor again. With lettering on, the editor's whole layout
  failed, so it drew nothing and *Start over* had nothing to start over
  from; a tester got past it only by copying the default headstock values
  into the saved file. The drawing now opens with the holes too close
  named, the lettering is placed on the fitted outline until the edges
  are mended, and *Start over* always goes back to the fitted outline.
- **Load design** opens the file chooser every time. With values already
  changed it asked first and opened the chooser only once that was
  answered, which Safari refuses (a page may open it only while handling
  the click itself), so a second load did nothing; the question now comes
  once a file is chosen.
- A drawn headstock's tip is modelled as drawn: the headstock loft's
  sections are now at most 3 mm apart (`MAX_HEADSTOCK_SECTION_GAP`), not
  11 mm at the tip, where a sharply hooked tip (an edge turning in over
  its last 20 mm, the other crossing the centreline) swung the FreeCAD
  loft out into a curl the headstock editor did not show.
- A headstock that cannot be drawn names the setting to mend instead of
  "Headstock plan dimensions must be finite and positive": a fitted
  outline narrowing to nothing at its tip (a `headstock_length` far past
  the tuners: shorten it, bring the last tuner nearer the nut or set
  `headstock_tip_width`), or a nut, root, shoulder or tip width that is
  not positive. The headstock editor reports, rather than silently
  failing on, `tuner_inline_offsets` that do not fit the style's row (an
  Explorer neck's six on a 7-in-line) and a locking nut wider than the
  neck.
- Older saved designs load with every setting in view and every editor
  drawn. They have `headstock_outline` "fitted" (the default before the
  headstock editor), which hid the headstock editor and, with it, the
  settings shown only in its pane (`headstock_style`, `nut_style`, the
  engraving). A fitted outline with no edges drawn now loads as "drawn"
  — the same outline — so the editor opens on it (`upgrade_design` in
  `webapp`), and a pane that is hidden (a headless neck, or a fitted
  outline kept with drawn edges) gives its settings back to the form.
  The inlay editor draws only its latest layout and says why when it
  cannot, rather than leaving its pictures blank.
- The neck heel's mounting block is a true rectangle: its sides are
  square from the glue face down to the full depth and its bottom flat
  right out to them. They sloped in 1.75 mm at the bottom (the squarish
  section's last points fell away to the edge), so the heel met the
  pocket's square walls only at the top; the lead-in from the D profile
  now squares up toward it.
- A zero fret (`nut_style` "zero_fret") is no longer dropped without a
  word under a locking nut (a Floyd Rose's, `locking_nut` "auto"): the
  zero fret's slot is cut and the locking nut stands `zero_fret_gap`
  behind it, its top a little below the frets' tops, the board running on
  at full height under the zero fret before the nut's shelf. A nut too
  tall to stand on the board behind a zero fret is refused with the
  remedy.
- Fanned (multiscale) and slanted frets build in FreeCAD again: since the
  script's coordinates were rounded to 4 decimals, every leaning
  fretboard section came out a hair off its plane, so the fretboard loft
  was invalid ("loft produced an invalid shape") and the fret slots' faces
  failed. The script now puts each section, slot profile and the board's
  run-on behind a slotted nut back onto its plane first. This affected
  fanned basses and guitars alike.

- Choosing the Stratocaster controls in the pickguard (`body_controls`
  "pickguard") no longer fails with "The pickguard does not cover its
  controls" (or "need a pickguard"):
  - The layout brings its guard with it, and the web form ticks
    `body_pickguard`.
  - A drawn guard that does not cover the controls (every template's is
    drawn for its own rear cavities) gives way to the automatic guard.
  - The automatic guard reaches out over the controls, and the body
    editor says so.
  - Where the cavity sits too near the edge or another route to be
    covered, the controls move (and turn, along a Jackson RR's wing) to
    the nearest place that fits.
  - They now fit on every template.

- The Les Paul style template's outline had a bump on the bass side by
  the neck pocket (two control points too close together); one point
  moved, as drawn in the body editor.
- The web form's body shape showed a dropdown of its one kind ("Your
  design"), its hidden row shown by the field style; it is gone, and the
  shape's fields fold away under *body_shape — Advanced*.
- The default instrument and every body template were called left-handed
  in the code and docs; they are right-handed (seen from the front with
  the headstock to the left, the bass side and long horn at -Y).
- A truss rod adjusted at the headstock no longer breaks through the back
  of the neck: its 11 mm pocket and 10.5 mm step lie in the neck by the
  nut, which thins to the first fret's wood (11 mm on the default neck).
  The neck is now made thick enough at the first fret to leave 1 mm under
  them at their edges, where the D profile curves up
  (`first_fret_thickness_needed`, 18.3 mm instead of 17; a thicker
  `first_fret_thickness` is kept), the rod staying wholly on the neck's
  side as before. Its 15.5 mm adjuster trough also broke through an
  angled headstock's root by the nut: without a spoke wheel only the
  key's 8 mm notch is routed now (11.5 mm deep, covered behind a shelf
  nut), and a wheel there needs a flat or thicker headstock.
- Inward tool offsets (`offset_polygon`) no longer cut straight across
  a round corner sampled in edges shorter than the sample spacing: the
  point where the shifted edges cross is kept, so small pocket corners
  (inlay blocks, dots) are cut out to the tool's reach.
- The web app's yes/no questions (*Start from* → *Load*, removing a
  dragged-off feature, switching instrument, loading a design, resetting
  the headstock) are asked in the page's own dialog: some embedded
  browsers answered `window.confirm` unseen, so *Load* did nothing.
- The bridge pickup sat in the same place whatever the bridge, so a
  hardtail's baseplate screw pilots fell inside its route and a
  Tune-o-matic's post holes cut within 4 mm behind it. It now keeps
  `body_bridge_pickup_clearance` (3 mm) of wood ahead of the bridge's
  holes as well as its routes, moving forward on its own (13.3 mm for
  the hardtail, 4.4 mm for the Tune-o-matic on the default guitar), and
  never reaches past the saddle line, fanned on a multiscale (the bass
  soapbar on a guitar used to end 0.27 mm past it); the Kahler and
  Floyd Rose placements are unchanged. A route that would then overlap
  the next pickup is refused with a `BodyGeometryError`.
- The FreeCAD model's headstock top sank in wedges either side of the
  nut's seat and the transition behind it: the loft held its top edge to
  the nut's width there, so the top beside it fell away down the rounded
  edge. The edge now keeps to the headstock's outline all the way to the
  nut (plain to see behind a locking nut's 16 mm seat, slight before).
- The body editor's *Start from* list always showed the Stratocaster
  style template; it now shows the template the drawing is (Design by
  Jone on a guitar, Jazz Bass style on a bass), or "Your own drawing"
  once the outline has been changed.
- The Jackson RR and Les Paul style body templates failed their body
  CAM: their neck pocket runs out past the body's face almost to the
  blank's edge, leaving no room for index pin 1. When the pins do not
  fit, the blank now grows past the furthest of the part and its cuts by
  a dowel plus its clearances — at the end that needs it, front first,
  and at both only when neither alone will do (`cam.fixturing`).
- Loading a saved design shows its drawn body in the body editor. The
  editor used to keep the start shape it showed while the form was being
  filled in, so the loaded outline seemed lost and the next drag wrote the
  start shape over it.
- A 0 degree (flat, Fender-style) headstock is accepted (it was refused
  with "Headstock angle must be between zero and 90 degrees"). It stays 16
  mm thick and is set down: its face is milled 4 mm below the glue face
  behind the nut shelf (`headstock_face_drop`, empty = 4 mm when flat), so
  the headstock ends 20 mm below the fretboard and the strings break over
  the nut toward the tuners.
- The nut's seat on the neck is only as long as the nut (5 mm), level
  with the glue face, and follows a slanted or fanned nut line as a strip
  of even length; the headstock face starts right behind it. A fanned
  nut's seat used to be a square shelf lengthened to reach behind the
  whole nut, leaving up to 20 mm of flat glue face on the treble side.
- Behind the nut's seat the neck eases onto the headstock face over
  `headstock_face_transition` (12 mm) instead of a vertical step or sharp
  corner: a smooth curve for an angled face, a Stratocaster style concave
  cove down to a flat headstock's set-down face. An
  angled face now falls from the seat's back edge (so the tip sits 0.7 mm
  higher and the neck blank is 0.7 mm thinner at 8 degrees), and stays
  square to the neck behind a fanned nut, where only the transition turns.

## v1.0.0-beta1 - 2026-09-27

### Added

- A Gibson or three-pot rear cavity that would rout into a deep top
  route (a Floyd Rose's fine-tuner recess) moves, pots and cover with it,
  to the nearest clear place up to 20 mm out and along the neck, so the
  Gibson layout now works with a Floyd Rose on every template.
- A headstock-adjusted truss rod's route opens the middle of the nut
  seat; `Neck_top.nc`'s notes now ask for a wooden filler over the fitted
  rod, flush with the seat (its width and the seat's length given), before
  the nut is glued. At the heel the seat is whole.
- Neck bolts keep `body_neck_bolt_end_wall` (3 mm, was a fixed 4 mm) of
  wood between their holes and the neck's heel end, now checked for every
  bolt; the default rectangle's tail pair and the Design by Jone and Les
  Paul tail bolts sit right at it, 5.5 mm ahead of the heel end, so the
  bolts spread further along the neck and hold it better.
- The web app credits its author after the motto and links the GitHub
  repository there and in a new footer.
- The truss rod's adjuster openings can be left out: `truss_rod_sleeve_bore`
  (the heel sleeve's hand-drilled bore) and `truss_rod_trough` (the
  headstock trough and its cover), both on by default.
- The neck G-code runs the truss rod's channel, step and pocket each a
  tool radius on over its neighbour, and the pocket toward the adjuster,
  so the round cutter leaves no corner standing into the rod's square
  step and block.
- The web app's downloads come in one list per part (model and report,
  body, neck, fretboard, covers), each program numbered in the order it
  is run with its plot beneath it; `build.json` gives each program's
  `step`, and the summary numbers them too.
- Stock truss-rod lengths: rods are sold by overall length in 20 mm steps
  (`truss_rod_stock_lengths`, 300–600 mm), only the thin part growing.
  With no `truss_rod_rod_length` the neck is routed for the longest stock
  rod that fits (440 mm on the default guitar, 480 mm on the seven-string,
  600 mm on the bass); a given rod is checked, and one too long is
  rejected naming the longest stock rod that fits. The adjusting end
  stays put and the anchor end moves. `Prototype001Parameters.truss_rod_fit`
  returns a `TrussRodFit`; `build.json` (`truss_rod`) and the web app's
  summary report the rod, its route, the longest the neck takes and the
  recommendation.
- An optional rear 9 V battery box (`body_battery_box`, off by default):
  a 56 × 30 mm box (r 5) routed 22 mm up from the back in a 70 × 44 mm
  cover recess (`body_battery_cavity_length`, `_width`, `_depth`,
  `body_battery_cover_margin`), cut in `Body_back_controls.nc`, with a
  two-screw cover cut from sheet in `Cover_battery_cavity.nc`. The body
  shape's `battery_offset`, `battery_y` and `battery_angle_degrees` place
  it; every shape and template puts it as near its control cavity as the
  two covers allow (the lead's channel is drilled by hand), in a spot
  that clears every control layout, bridge and pickup, and the body
  editor drags it.
  `BodySolid` now rejects overlapping rear cover recesses and any hole
  that would open into the battery box.
- Interchangeable bridges (`geometry.body.bridges`): `KahlerBridgeSpec`
  (default), `FloydRoseSpec` (studs, recess, through block route, rear
  spring cavity with cover), `TuneOMaticSpec` (posts and stop-bar studs)
  and `HardtailSpec` (string-through and pilot holes), selected with
  `Prototype001Parameters.body_bridge`; the web form shows it as a
  dropdown of kinds with the chosen kind's dimensions beneath it. `BodySolid` gained `through_cavities` and `extra_rear_cavities`.
  The body CAM drills pivot studs, cuts through routes and puts holes
  narrower than the main tool in a separate `Body_top_small_holes.nc`.

- `FloydRoseSpec` now follows Floyd Rose's own *Original Series Routing
  Diagrams*: stud shelf, 29.59 mm block route opening into the spring
  cavity, and fine-tuner clearance at their drawn sizes and depths, the asymmetric 95.25 mm recess with a
  `treble_side` switch, studs 11.9 mm ahead of the scale line, and a rear
  spring cavity with a deeper block clearance pocket (`RearCavity.steps`).
- Inlay styles: `inlay_style` chooses barbed wire, round dots
  (`inlay_dot_diameter`) or Gibson-style tapered blocks
  (`inlay_block_length_fraction`, `inlay_block_edge_margin`); `Literal`
  parameters appear as dropdowns in the web form.
- `BodySolid` accepts stepped top cavities: a deeper cavity nested inside
  a shallower one is cut from that floor down (the body CAM starts it at
  the enclosing floor), so a two-level recess keeps continuous walls.
- Headstock styles (`headstock_style`): 3+3, six in line on either side
  and 4+2 / 2+4. `HeadstockPlan` can shift its shoulder and tip sideways
  (per-side widths flow through the FreeCAD loft, CAM and plan view) and
  `TunerLayout` places stations on named sides. A tuner row lengthens the
  headstock automatically. In the row styles every post sits on its own
  string's straight line past the nut (a six-in-line row crosses the
  centreline, a 4+2 row converges Music Man-style), and
  every edge with tuners is fitted through its holes `tuner_edge_offset`
  out, so holes sit the same distance from the edge — outside a per-style
  wood reserve (`HEADSTOCK_RESERVES`) that keeps a six-in-line blank big
  enough for a Strat outline and a 4+2 blank for a Music Man one; a
  headstock edge may cross the centreline and the tip may be wider than
  the shoulder. `headstock_bass_side` (default `-y`, the
  left-handed body) makes "bass" the physical bass side in the tuner
  layout and headstock plan. The default 3+3 outline is now 61.7 mm at
  the shoulder and 42.5 mm at the tip, following its holes.
- Body shapes (`Prototype001Parameters.body_shape`, a dropdown in the web
  form): `DesignByJoneShape` (the traced DXF, default) and `YourDesignShape`,
  a body drawn as a closed Catmull-Rom spline through movable control
  points. In the web app "Your design" opens an editor: drag handles to
  shape the outline (double-click to add, Alt-click to remove) and drag
  the control cavity (with its pots), single pots, the switch cavity and
  the jack, and slide the pickup routes along the neck; the neck, pocket
  and bridge stay put. A live check lists any feature left outside.
- Bolt-on neck: four neck-bolt ferrule counterbores (14 mm, 5 mm deep)
  and bolt holes (5 mm) through to the neck pocket, drilled from the back
  (`BodySolid.rear_holes`, a new `Body_back_small_holes.nc` for the
  narrow bolt holes). The body shape's `neck_bolts` place them (a
  trapezoid on the Design by Jone body, whose treble cutaway is deep),
  else a 32 × 40 mm rectangle near the heel end; ferrules must sit in
  wood. The body editor drags the bolts too.
- The Les Paul style body template is a new mockup, labelled "Les Paul
  style (mockup, not the original)": traced from a reference render (60
  control points, 442 × 328 mm) and reshaped by hand at the neck joint and
  treble horn, with its selector switch on the bass-side upper bout.
- The Stratocaster style body template is a new mockup too, labelled
  "Stratocaster style (mockup, not the original)": traced from a reference
  DXF drawing's outermost edge (76 control points, 459 × 323 mm, aligned
  on its neck pocket) and reshaped by hand at both horns and the neck
  joint. A new drawing still starts from the original 42-point outline.
- The Jackson RR style body template is a new mockup too, labelled
  "Jackson RR style (mockup, not the original)": traced from a reference
  render (64 control points, 549 × 415 mm, scaled from its humbucker covers
  and placed from its neck pickup) and reshaped by hand at the neck joint,
  both wing tips and the V notch. Its selector switch sits on the bass
  wing, the pots and control cavity forward on the treble wing and the
  jack in the treble wing's outer edge.
- A Jazz Bass style body template (`jazz_bass`) is new, also a mockup:
  "Jazz Bass style (mockup, not the original)", traced from a reference
  render (76 control points, about 510 × 333 mm, straightened on the
  body's centre stripe and scaled from its bridge pickup) and reshaped by
  hand at both horns and the treble cutaway. It replaces the offset bass
  (the Stratocaster-style outline stretched) as the bass guitar's default
  body, which is gone from the template menu.
- Neck bolts move out toward the neck's edge (`body_neck_bolts_outward`)
  until 5 mm of wood is left beside the hole (`body_neck_bolt_edge_wall`)
  or, by a cutaway, until the ferrule keeps 1 mm of wood to the body's
  edge; they must keep 3 mm of wood to the truss rod and 1 mm between
  ferrules, and a ferrule may run past the neck pocket but not out of the
  body. The Design by Jone treble pair moves to x = -24 and -6, clear of
  the rod.
- Web app: **Save design** downloads every setting — the instrument and
  the drawn body and headstock included — as a JSON file, and **Load
  design** restores it into the form and editors, skipping and listing
  settings the running version does not know.
- Truss rod adjusting end (`truss_rod_adjustment`: heel or headstock) and
  its hardware: the channel (now 6 × 7.5 mm) steps down to a 7.5 × 10.5 ×
  14 mm step and a 9 × 11 × 32 mm pocket at the adjusting end
  (`TrussRodChannel.pockets`). At the heel the adjuster's 12 mm sleeve bore
  (drilled by hand; in the model and the neck program's notes) runs on to
  the heel end on the rod's axis (7.5 mm below the glue face,
  `truss_rod_axis_depth`) and its Ø 15 × 6 mm head sits in a `Truss rod access`
  notch in the body; at the headstock the route starts under the nut and
  the adjuster sits in a trough in the headstock face, with a sheet-cut
  truss-rod cover (`Cover_truss_rod.nc`). Every size is a parameter, and
  the route is fitted to the neck by default (`truss_rod_length` empty).
- Slanted frets (`fret_slant_angle`, 0° by default): every fret, the
  fretboard's nut end and far end tilt about the centerline (`slant` on
  `FretLayout`, `Fretboard` and `FretboardSurface`), block inlays follow
  them, and the fretboard program cuts each slot along its own line. The
  fret spacing stays exact on the centerline; the neck, bridge and
  pickups are unchanged.
- Multiscale (fanned) frets: `bass_scale_length` (with `scale_length` as
  the treble scale) and `perpendicular_fret`. Every fret is straight and
  exact on every string (`FretSkew`, replacing the plain slant on
  `FretLayout`, `Fretboard` and `FretboardSurface`), the centerline gets
  the mean scale, and the pickups turn to the frets at their centres
  (`body_pickups_follow_fan`: auto, yes or no; auto keeps them square
  with a Tune-o-matic). Any bridge can be used, square at the centerline
  scale with its saddles set per string — except a Tune-o-matic, whose
  posts always turn to the fanned bridge line as its saddles have too
  little travel (the stop-bar studs stay); a hardtail can turn its
  string-through holes the same way (`body_bridge_follows_fan`,
  `turned_hardware`). A
  leaning nut end lengthens the neck's nut shelf so the nut keeps 5 mm.
  Inlays follow slanted and fanned frets: blocks lean with them, barbed
  wire turns to their angle and dots move onto their lines.
- The FreeCAD neck has a flat nut seat as long as the nut shelf (as the
  neck G-code already cut it); before, the modelled top tilted from the
  nut itself. The seat is built into the neck loft and the headstock face
  is cut down to its true plane from the end of the shelf, so `NeckBack`
  stays one solid.
  `BodySolid` now tests cavities' real outlines, not just their bounding
  boxes, for overlap.
- Edge finishes, all optional: a roundover on the top and back edges
  (`body_top_edge_radius`, `body_back_edge_radius`), a binding channel
  instead (`body_*_binding_width` / `_depth`), a Strat-style arm contour
  on the top (`body_arm_contour_*`) and a belly cut on the back
  (`body_belly_cut_*`), tapering along the bass-side bouts
  (`EdgeProfile`, `ContourCut`). New ball-nose programs
  `Body_top_edges.nc` / `Body_back_edges.nc` rough and finish the
  contours and sweep the roundovers; the binding channel is cut with the
  outline. The FreeCAD model terraces them in 1 mm layers, the plan view
  and body editor show the contours, and `BodySolid` checks them against
  the cavities: a roundover may lower a nearby cavity's rim by up to
  1 mm, and a contour plus its face's roundover must stay within half
  the body.
- Seven- and eight-string guitars (`for_instrument("seven_string_guitar")`,
  `"eight_string_guitar"`, both in the web form's instrument menu): 25.5-
  and 27-inch scales, wider nuts and heels, a hardtail with a hole per
  string, and new headstock styles 7 / 8 in line (either side), 4+3, 3+4
  and 4+4. Guitar pickups stretch 12 mm per extra string, and
  `body_widening` opens the body along its centreline (12 mm per extra
  string by default) so the wider neck and pickups fit every body shape;
  the drawn-body editor shows the widened outline. Bridges drawn for six
  strings (`BRIDGE_MAX_STRINGS`: Kahler 7300, Floyd Rose, Tune-o-matic)
  are refused for more and hidden in the form.
- Control layouts (`body_controls`, a dropdown in the web form): the
  Design by Jone almond with 2 pots (default), a Gibson-style cavity with
  4 pots, a rear cavity with 3 pots in a row, a Telecaster-style control
  plate routed into the top, or none. The electronics are cut in their own
  `Body_back_controls.nc` / `Body_top_controls.nc`; cover-screw spots sit
  on the recess ledges (`cover_screw_points`) and go in the small-drill
  programs. Every cover and control plate (`CoverPlate`,
  `Prototype001Geometry.covers`) gets its own `Cover_<name>.nc`
  (`cam.plan_cover_machining`) to cut from plexiglass or plastic sheet,
  with its own work zero (`Setup.work_zero`).
- Pickup layouts (`body_pickups`): HH, HSH, HSS, H, SSS and SS for a
  guitar, PJ, JJ, P and MM for a bass, or `custom` with each position's
  own type. New middle pickup position (`body_middle_pickup`,
  `body_middle_pickup_offset`; when empty it sits in the middle of the
  gap between the neck and bridge routes) and a guitar `single_coil`
  route (20 × 88 mm, round ends). A bridge single coil slants
  `body_bridge_single_coil_angle` (10°), its treble end toward the bridge.
  The body editor drags the middle pickup along the neck too.
- Drawn headstocks: `headstock_outline = "drawn"` takes the two edges from
  `headstock_bass_edge` / `headstock_treble_edge` (distance, half-width
  points to the tip, joined by the new `geometry.primitives.MonotoneCurve`)
  and checks that every tuner hole of the chosen style stays at least
  `tuner_edge_offset` from them. The web app opens a headstock editor for
  it: drag the edge handles and the tip, over fixed tuner holes with their
  keep-out circles. New: `HeadstockPlan(bass_edge, treble_edge)`,
  `Prototype001Parameters.headstock_design()` / `tuner_centres()`,
  `webapp.headstock_editor_layout()`.
- Electric guitar or bass guitar: the web form's first control picks the
  instrument and reloads its defaults (`Prototype001Parameters.for_instrument`,
  `INSTRUMENT_OVERRIDES`). The bass is a four-string, 34-inch, 21-fret
  neck (38 mm nut, 62 mm heel, 12-inch radius) with four in-line 19 mm
  tuner holes, Precision + Jazz pickups, a four-string hardtail and an
  offset bass body. New parameters `string_count`, `body_neck_pickup` and
  `body_bridge_pickup` (humbucker, Jazz Bass, Precision Bass, bass
  soapbar or none, `presets.pickups`); headstock styles `2+2`,
  `4_inline`, `4_inline_reverse`; `HardtailSpec.string_count`;
  `BodySolid` pickups may be `None`.
- The drawn body can start from a template (`YOUR_DESIGN_TEMPLATES`):
  Design by Jone (the traced DXF resampled to 64 control points, with its
  own cavity placements), Les Paul, Stratocaster or Jackson RR style. The switch cavity, pot and
  jack placements moved from `body_switch_*` / `body_pot_offsets` /
  `body_jack_offset` parameters into the shape spec. New:
  `geometry.primitives.closed_catmull_rom`,
  `Prototype001Parameters.body_layout()` and `webapp.body_editor_layout`.
- Every `.nc` download row has a *Simulate* button that copies the
  program to the clipboard and opens ncviewer.com in a panel below, ready
  for pasting into its editor (the viewer offers no URL or message API).
- The web form shows only the commonly changed fields of each group and
  folds the rest behind an "Advanced" toggle (`advanced` in the schema),
  with a page-wide checkbox to open them all.
- Toolpath previews shade every cut with the tool's full width, so pockets
  that share a wall are seen to meet instead of showing a tool-centre gap.
- The bridge pickup moves forward automatically when the chosen bridge's
  routes reach ahead of the scale line (a recessed Floyd Rose), keeping
  `body_bridge_pickup_clearance` of wood.

### Changed

- Prototype001's fretboard meets the nut with square corners
  (`fretboard_nut_corner_radius = 0`); the 8 mm rounding is available by
  setting the parameter.

- The build workflow is stepwise (`workflows.Prototype001Build`), and the
  web app shows a spinner and a stage-by-stage progress bar while building.

### Fixed

- The web app versions its script and wheel URLs by build id, so a cached
  `app.js` can no longer run against a newer wheel after a rebuild.
- The joined neck loft no longer self-intersects at the headstock tip
  (FreeCAD's `check(True)` reported it): the rounded headstock edge's
  outermost sample sat 0.06 mm from the edge point, leaving a sliver face
  the length of the loft.
- The FreeCAD truss-rod channel is cut 5 mm above the neck's top instead
  of stopping exactly at it; a headstock-adjusted rod's channel runs over
  the nut shelf, where that left the neck self-intersecting.
- The FreeCAD truss-rod nut pocket or trough is cut as a row of boxes at
  most 5 mm long, so the neck passes `check(True)` (one long box left
  C0 edges where its walls cross the neck's top).

## v0.2.0-alpha1 - 2026-09-16

Everything since v0.1.0-alpha2.

### Added

- Geometry engine: neck centerline, longitudinal side profile, fretboard
  side and radius cross-sections, tapered 3D fretboard surface, loft-ready 3D
  neck-back surface with an exponent-2 elliptical profile, validated
  double-action truss-rod channel, tapered 8-degree headstock plan and
  solid, symmetric 3+3 tuner layout with edge-clearance validation.
- Neck heel: flat bolt-on mounting block (`heel_mounting_length`, default
  54 mm), 45 mm `heel_root_length` D-to-heel loft with rounded shoulders,
  `heel_root_center_extension`, 1.5 mm heel scoop, and lateral fillets on the
  heel and headstock joints.
- Headstock root: `headstock_root_length`, `headstock_root_side_extension`,
  `headstock_volute_length`/`_depth`, 5 mm fixed nut shelf, 12 mm U-shaped
  nut-end trim with 2 mm side fillets.
- Fretboard inlays: `InlayLayout`/`InlayMarker` with 2 mm barbed-wire
  markers at frets 3, 5, 7, 9, 15, 17, 19, 21 and double markers at 12 and 24.
- Solid body (`cncguitarwizard.geometry.body`): `BodySolid`, `BodyOutline`,
  `TracedOutline`, `RectangularCavity`, `CircularCavity`, `TracedCavity`,
  `RearCavity`, `DrilledHole`, `BridgeMounting`, `JackHole`, and
  `BodyGeometryError`; containment, depth, and rear-to-top break-through
  validation.
- Prototype001 body digitised from `assets/reference/omarunko.dxf`: outline,
  trapezoidal neck pocket ending at the heel and opening onto the horn gap,
  humbucker routes with mounting ears, Kahler 7300 baseplate cutout (25 mm),
  rear almond control cavity and round upper-horn switch cavity with 2 mm
  cover recesses, pot and switch shaft holes, pickup-screw recesses, and the
  jack bore into the control cavity. The instrument is left-handed.
- Geometry primitives: `Point3D`, `rounded_polygon_points`, `point_in_polygon`.
- FreeCAD backend: neck-back and fretboard loft scripts, `.FCStd` and STEP
  output, neck assembly export, truss-rod subtraction, radius-following fret
  slots, tuner holes with entry chamfers, headstock fusion, adaptive joint
  fillets, inlay pockets, and the body as a fourth `Part::Feature` with
  top-, rear-, and edge-cut cavities.
- `Prototype001Parameters` preset and `build-prototype001` one-command
  workflow producing `.FCMacro`, `.py`, `.FCStd`, `.step`, `build.json`, and
  `freecad.log`.
- 3D surfacing in the CAM (`cam.surfacing`): drop-cutter offset grids for
  flat and ball-nosed tools, Z-limited roughing and finishing rasters;
  `plan_neck_machining` (truss rod, angled headstock face, tuner centre
  marks, back roughing/finishing, tabbed outline over a holding skin) and
  `plan_fretboard_machining` (radius, inlay pockets, radius-following fret
  slots, tabbed outline). `build-prototype001` now writes thirteen `.nc`
  programs with previews and per-part stock/pin data in `build.json`.
- Dependency-free 2.5D CAM (`cncguitarwizard.cam`): exact scanline clearance
  and pruned polygon offsets, pocket/drill/profile operations, holding tabs,
  a GRBL G-code writer, toolpath SVG plots, and a two-sided body plan on
  centerline index pins. `build-prototype001` now also writes
  `Body_index_pins.nc`, `Body_top.nc`, `Body_back.nc` and their previews,
  and reports stock size and time estimates in `build.json`.
- Browser app for GitHub Pages (`site/`): runs the package in Pyodide,
  generates its form from the parameter dataclasses, builds the FreeCAD
  script, body G-code, toolpath plots and report client-side, with a
  whole-instrument plan view (`render_plan_view_svg`). `tools/build_site.py`
  and a Pages workflow assemble and deploy it.
- Body placements are anchored: outline, pocket, neck pickup, electronics
  and jack ride with the neck's heel end, bridge features with the scale
  length; the neck pocket is derived from the neck's own tapered outline
  with a clearance; index pins are placed automatically in the blank's
  waste on the centerline (horn gap and tail notch), never in the finished
  body, and every program checks both dowels before the spindle starts;
  overlapping top cavities are rejected; inlay markers beyond the last
  fret are skipped.
- `tools/inspect_step_reference.py` for reporting on reference STEP models.
- Documentation: solid-body guide, fretboard-surface and neck-back-surface
  guides, headstock guide, Prototype001 preset and workflow guides, FreeCAD
  backend guide, Finnish manufacturing specification (`SPECIFICATIONS.md`).

### Changed

- `first_fret_thickness` and `twelfth_fret_thickness` now include the 6 mm
  fretboard; generated neck-wood depths are 11 mm and 13 mm.
- The fretboard ends flush with the heel; the neck and heel are one
  uninterrupted loft ending 4 mm after fret 24.
- The first two tuner pairs sit 1 mm closer to the centerline to keep at least
  8 mm of side-edge wood in the longer headstock taper.
- `BridgeMounting` accepts `pivot_stud_spacing=None` (no stud holes) and
  `has_sustain_block=False` (no rear bridge cavity) for flat-mount bridges.
- README and documentation index link every current guide.
- Reference drawings moved from the repository root to `assets/reference/`.

### Fixed

- Joint fillet failures no longer abort the FreeCAD build; each rejected
  radius is logged and the base transition retained.
- The fused neck-to-heel seam is filleted.
- The fretboard taper continues through the mounting block.
- Tuner holes keep the required edge clearance.
- Ruff and mypy run clean across `src` and `tests`.

### Removed

- A stray Python 3.11 virtualenv (`bin/`, `lib/`, `include/`), compiled
  bytecode, and `egg-info` metadata that had been committed despite
  `.gitignore`; scratch STL/SVG/JSON analysis files in the repository root.

## v0.1.0-alpha2

### Added

- Project root dataclass
- Project metadata dataclass
- Initial project unit test
