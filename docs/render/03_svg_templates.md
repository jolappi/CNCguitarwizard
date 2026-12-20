# Outline templates for other drawing programs

The body, headstock and inlay editors' *Export SVG* and *Import SVG*
take an outline to another drawing program and back (`cncguitarwizard.drawings`,
called by `webapp.outline_template()` and `webapp.import_outline()`).

## The template

`template_svg(title, frame, outline, references, notes)` writes the SVG,
1:1 in millimetres (`width`/`height` in mm, the viewBox in the model's
millimetres), in two Inkscape layers that other programs read as groups:

| Layer | What it holds |
| --- | --- |
| *Reference* (`cgwReference`, locked) | What the outline is drawn round (`ReferenceShape`s: polygons, lines and circles, each titled), the notes, and three red registration marks `cgwMarkA`, `cgwMarkB`, `cgwMarkC` |
| *Pattern* (`cgwPatternLayer`, a body's and a headstock's) | The lines engraved into the top or the headstock face, one path each: the pattern there is (a headstock's drawn lines), to draw on |
| *Outline* (`cgwOutlineLayer`) | The outline, one closed path `cgwOutline` of cubic Bézier spans |

`TemplateFrame(marks, mirrored)` places the model on the page: X as it
is, Y up (down when `mirrored`, a left-handed design as the editor shows
it), and the marks at three model points not in a line — the body's at
(0, 0), (100, 0) and (0, 100) from the heel end, the headstock's at the
nut's centre, 100 mm past it and 50 mm beside it, an inlay marker's
15 mm toward the nut from its fret space (X from the space's nut-side
fret) and 20 mm beside and behind that. The page is at least as wide as
its notes (`NOTE_SIZE` letters, about 0.55 of their size wide), so they
fit under a small drawing.

The body's outline is its Catmull-Rom loop as Bézier spans
(`closed_catmull_rom_spans`, widened for a seven- or eight-string body as
drawn, straight between its sharp corners); the headstock's,
`outlines.headstock_spans(plan)`: the bass edge from the nut, the tip
(sharp where it is drawn so), the treble edge back and the nut line; an
inlay marker's, its corners joined by straight spans (curving through a
round one as it is cut, `webapp._inlay_outline`), in its first marker's
fret space (`[along, across]` as millimetres: along the space, and the
share of the board's half-width there). Either way every editor handle
is a node of the path. The inlay template's reference layer holds the
board over the fret space, its two frets, the centreline and, dashed,
where a corner fits every marker (`custom_limits`).

## Reading it back

`read_svg_shapes(text)` reads any SVG drawing into `SvgShape`s, each a
list of polylines in the document's millimetres with its id, its
Inkscape label or Illustrator `data-name`, the groups (layers) it sits
in, whether it is hidden, which points are its own nodes and which of
those are sharp (`corners`: where the curve arriving and the one leaving
meet out of line by `SHARP_TURN`, 1°, or more; `sharp_nodes`): paths
(every command, relative and absolute, arcs split into quarter-turn
cubics), rects (rounded too), circles, ellipses, lines, polylines and
polygons, inside groups with any `transform`, the document sized in any
unit (px at 96 to the inch, pt, pc, in, cm, mm) with its viewBox (fitted
in, centred). `defs`, text, images and the like are left out.

`read_template_outline(text, frame)` finds the three marks (their
centres) and maps the drawing onto the model with the affine map that
takes them home, so the program may have scaled, moved or flipped the
whole drawing; `ReadOutline.scale` says by how much it was scaled. The
outline is the path still named `cgwOutline`, else the largest closed
shape outside the reference and pattern layers (its ends up to 3 mm
apart); other
closed shapes are counted in `ignored`. A missing mark, or no closed
outline, is a `DrawingError` saying what to keep or draw.

`read_template_pattern(text, frame)` reads a body's or a headstock's pattern
(`ReadPattern`): every visible shape in the *Pattern* layer, every shape
drawn beside the outline outside it (in the Outline layer, say:
`beside`, counted), and every picture outside the reference layer, its
dark shapes traced (`pictures`); each piece a line in the model frame (a
closed one ending where it began), placed by the marks and thinned
(`thinned`, Douglas-Peucker) to within 0.05 mm, or every point kept
(`tolerance=None`). `None` where there is none of these and no such
layer.

## Pictures

A picture pasted into the template (`<image>`, kept in the file as a
`data:` URI) is traced without any library (`drawings.bitmap`): the PNG
is decoded (every colour type, 1 to 16 bits, every row filter, not
interlaced), a pixel is ink where it is darker than half and at least
half opaque (`INK_LEVEL`), a picture bigger than `MAX_CELLS` (480) along
its longer side is read in square blocks, a block ink where half of it
is, and the ink's cell edges are followed into closed loops — round a
dark shape, or round a hole in one, two shapes touching at a corner kept
apart — each straight run one segment. The loops are placed by the
picture's box (stretched to it, or fitted in and centred) and its
transforms, then thinned to three quarters of a traced cell, which
smooths their steps. A JPEG, a picture linked from a file or an
interlaced PNG is left out, and `untraced` says why (trace it in the
drawing program: Inkscape's Path ▸ Trace Bitmap).

## DXF for CAD programs

*Export DXF* and *Import DXF* do the same for a CAD program (AutoCAD,
Fusion, FreeCAD, LibreCAD, QCAD, Rhino). `template_dxf` takes
`template_svg`'s arguments and writes AutoCAD R12 ASCII DXF
(`render.dxf.DxfDocument`), 1:1 in millimetres (`$INSUNITS`), Y up, the
view the SVG shows (mirrored for a left-handed design), on the SVG's
layers by their ids: `cgwReference` (what the outline is drawn round,
and the title and notes as text below it), `cgwMarkA` to `cgwMarkC`
(each mark a cross in a circle), `cgwPatternLayer` (with a pattern) and
`cgwOutline`: the outline as one closed polyline within 0.005 mm of its
curves, with a point on `cgwHandles` at every node — the editor's
handles — and one on `cgwCorners` too at every sharp node. CAD programs
have no curve that keeps them, so read back the outline's nodes are its
vertices on those points (where it still runs through them, within
0.01 mm), its corners those on a `cgwCorners` point too, and an outline
read back unchanged gives the same handles and corners as from SVG.

`read_template_outline` and `read_template_pattern` read either kind,
told apart by the text (`is_dxf`: a file that starts a `SECTION`). A
DXF's shapes come from `read_dxf_drawing(text)` as `SvgShape`s, their
layer their group and label, so the marks, the reference and pattern
layers and the outline are found by the same names. It reads ASCII DXF of
any version (a binary one is refused, asking for ASCII), in its units
(`$INSUNITS`: inches, feet, centimetres, metres, …; none: millimetres),
skipping layers turned off or frozen and invisible entities as hidden:

| Entity | Read as |
| --- | --- |
| `LINE` | Its two ends |
| `ARC`, `CIRCLE` | Flattened to within 0.05 mm; an arc whose ends are at one angle draws nothing, as CAD programs read it |
| `ELLIPSE` | Flattened, full or its arc between its parameters |
| `LWPOLYLINE`, `POLYLINE` | Its vertices, each bulge an arc; a spline-fit polyline's frame points left out, meshes skipped |
| `SPLINE` | Its NURBS (de Boor, rational with weights) from its degree, knots and control points; with only fit points, the natural cubic spline through them, the parameter along the chords, as CAD programs draw it |
| `POINT` | On its own, with its layer (the handles) |

An entity drawn in a plane seen from below (extrusion −Z: an arc, a
circle or a polyline mirrored in the CAD program) is mirrored back.
Pieces on one layer whose ends meet (within 0.05 mm, `JOIN_GAP`) are
joined into one line, closed where it returns to its start, since a CAD
outline is often drawn line by line and arc by arc; the joints and
polyline vertices are its nodes. Text, hatches, dimensions and blocks
(`INSERT`) are left out: explode a block before saving. A DXF has no
pictures to trace.

## Fitting the editor's handles

`fit_closed_spline(outline, nodes, corners=...)` gives a body's control
points: the drawing's nodes first (a polyline's, closer than 8 mm on
average, are not), else 16 evenly spread; every span straying more than
0.25 mm from the outline is halved, and its neighbours too when they
would be left more than 2.5 times as long, up to 240 points. The nodes
that `corners` names (`ReadOutline.corners`) are sharp corners
(`BodyFit.corners`, written `"corner"` by the import). Every point lies
on the drawn line; an outline read back unchanged gives the same points
and corners.

`fit_headstock(outline, nut_half_width, bass_sign, nodes)` gives the
drawn edges and tip points. From the point furthest from the nut it
walks both sides back to the nut; both edges end at one distance, the
tip line, which is the first of these that fits within 0.25 mm (else the
closest): a pair of nodes at one distance on the two sides (furthest
first; the template's own corners fit well within it), where each side
turns to run more across than along it, and back from the far end a
millimetre at a time. Corners that meet make a pointed tip. Each edge is
a `SmoothCurve` from the nut's half-width through its nodes and the
points where it strays most, sharp (`"corner"`) at the nodes short of
the tip that `corners` names (`ReadOutline.corners`), so a pointed
headstock's template comes back with its corners; the tip a Hermite
curve through its nodes
and the like (`tip_tangents`, as `HeadstockPlan.tip_outline`), sharp at
the tip's nodes that `corners` names (a Dean V cut's). A tip corner that
`corners` names is sharp (its edge's last point marked) where the tip
then fits with fewer points, or as many closer on average: a straight
cut's corners, or a smooth tip's that turns a degree or two where it
leaves its edge, stay as they were. An edge
turning back toward the nut, or a tip turning back across the headstock
(a hook), cannot be drawn and is refused.

An inlay marker's corners are the outline thinned to where it turns
(Douglas-Peucker within `INLAY_IMPORT_TOLERANCE`, 0.05 mm: a curve comes
back as corners that close to it; the path's start too, unless it lies
on a side), at least three (`webapp._import_inlay`). Each becomes
`[along, across]` again and is held inside the dashed line where every
marker fits, the import saying how many it moved; read back unchanged
(the same corners as the editor's own marker reads back as), the
editor's own corners come back exactly, round ones still marked. The marker is a drawn one
(`inlay_style` custom) from then on.

One fret's marker in the mixed style goes out on its own
(`webapp.marker_template`): as it is cut at that fret, in that fret's
space (X from the fret toward the nut, as the inlay editor's template),
its first piece the outline and its other pieces and the wood left in it
more closed paths in the *Outline* layer (`template_svg`'s and
`template_dxf`'s `others`); the reference layer has the fret space, the
board's edges, the centreline and the dashed line 1 mm inside them.
Read back (`webapp.import_marker`), every closed shape drawn outside the
reference and pattern layers counts (`read_template_shapes`; open lines
are left out and counted), each thinned to within
`INLAY_IMPORT_TOLERANCE`. A shape inside an odd number of others is wood
left standing in the one round it, inside an even number a piece. The
marker is kept as drawn round the fret space's middle
(`inlay_imported`), in place of that fret's own imported marker or as a
new one, and set at that fret (`inlay_style` mixed).
