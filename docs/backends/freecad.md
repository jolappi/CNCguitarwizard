# FreeCAD backend

The first FreeCAD backend produces deterministic standalone Python source.
CNCguitarwizard itself does not import FreeCAD, so geometry and tests remain
usable on systems without a FreeCAD installation.

```python
from pathlib import Path

from cncguitarwizard.backends.freecad import FreeCADScriptExporter

exporter = FreeCADScriptExporter()
source = exporter.render_neck_back(neck_surface)
exporter.write_script(Path("Prototype001_Neck.FCMacro"), source)
```

Optional output paths make the generated script save the editable FreeCAD
document and export the resulting solid as STEP:

```python
source = exporter.render_neck_back(
    neck_surface,
    fcstd_path=Path("/output/Prototype001_Neck.FCStd"),
    step_path=Path("/output/Prototype001_Neck.step"),
)
```

The script writes each under its own name beside itself, wherever it is
run (`OUTPUT_FOLDER`: the script's own folder, FreeCAD's working folder
when it is run with no file of its own): the local build's folder, or the
one a script made in the browser is saved to, the paths given there being
the browser's own. The exporter validates `.FCStd`, `.step`, and `.stp`
suffixes before generating the script.

Run the generated file inside FreeCAD. It:

1. creates closed polygon wires from every 3D profile row, each first put
   back onto its own plane (`flattened`: Newell's normal through the
   row's centroid) — the script's coordinates are rounded to
   `SERIAL_DECIMALS` (4), which leaves a leaning row (slanted or fanned
   frets) a hair off its plane and its loft invalid; the fret slots'
   profiles and the board's run-on behind a slotted nut are flattened
   the same way;
2. lofts the wires as a solid with `Part.makeLoft`;
3. places the result in a `Part::Feature`;
4. recomputes the document.

Every loft and boolean operation is checked with FreeCAD's `isNull()` and
`isValid()` methods. A failed operation reports its stage, such as
`truss-rod cut`, `fret-slot cut`, or `headstock-to-neck fusion`.

The fretboard exporter follows the same process, closing every radiused
section against its flat underside.

## Neck assembly

`render_neck_assembly()` places the neck back and fretboard in one FreeCAD
document as separate `Part::Feature` objects. The neck and a joined
headstock are one loft through `neck_loft_rows()`
(`geometry/neck/loft.py`): the headstock's own rows, their blend into the neck's (`headstock_transition_sections`) and
the neck's mesh rows, which carry a drawn heel. On a flat headstock with
a drawn root (`NeckBackSurface.root_drawn`) the blend runs from behind
its flat line to past its neck line (`headstock_blend_span`), and
between each row's top edges the back lies its share of the way from the
neck's own profile (`plain_profile_row`) to the headstock's flat back
(`_drawn_root_row`), each row kept in order across. It is called as:

```python
source = exporter.render_neck_assembly(
    neck_surface,
    fretboard_surface,
    fcstd_path=Path("/output/Prototype001.FCStd"),
    step_path=Path("/output/Prototype001.step"),
)
```

The editable FreeCAD document preserves both objects separately. A requested
STEP file exports both solids together, without applying a boolean union.
This makes the joint at the shared `Z = 0` plane easy to inspect before later
manufacturing operations are introduced.

With `nut_jig` on, the nut-slot filing jig is an object of its own,
`NutSlotJig` (*Nut-slot filing jig*): its outline, slots cut in, drawn on
the nut's face (`NutSlotJig.placed`, on the board's crown, leaning with a
slanted or fanned nut) and extruded its thickness toward the bridge
(`NutSlotJig.toward_bridge`), so it stands where it is used, tilting with
the neck. It is a tool, not part of the instrument: the STEP file leaves
it out.

The fretboard's nut-end corners can receive the same symmetric rounding as
the two-dimensional outline. The generated FreeCAD script selects the two
vertical nut-corner edges immediately after lofting the fretboard and applies
the fillet before any fret-slot cuts. `nut_corner_radius` is validated against
half the nut width; Prototype001 sets it to 0 (`fretboard_nut_corner_radius`),
leaving the nut end square, and a zero radius skips the fillet entirely.

The neck and heel are created by one uninterrupted loft ending 4 mm after
fret 24. Its 54 mm heel region is 20 mm deep, and its sides continue the
fretboard taper to the 56 mm end width. No separate heel prism is fused to
the neck, so FreeCAD has no intermediate face boundary to display.

The neck-to-heel transition is part of the backend-independent 3D geometry,
not a FreeCAD edge fillet or separate rounded solid. Prototype001 uses
multiple superelliptical sections through a 35 mm loft. The sections widen,
deepen and flatten into the heel rows without a linear bevel or boolean
boundary. The generated script applies an adaptive 3 mm fillet to the
remaining transverse heel-transition edge, removing its sharp visible corner
while retaining one continuous lofted neck solid.
For neck-end inspection, the backend can cut a U-shaped boundary immediately
after lofting the neck: both outer neck-end corners remain on the original end
line and the middle retracts toward the heel. This changes only the boundary; the sampled
D-profile rows and the fixed 5 mm nut shelf remain exactly as generated. A
vertical circular cutter passes through the two outer corners and the chosen
centre depth, avoiding the invalid BREP created by a tangent U-prism.
After refining that cut, a 2 mm cylindrical fillet rounds only the two lateral
U arcs where the D profile rises into the cylinder. The U nose and both outer
endpoints deliberately remain unmodified; the fixed 5 mm nut shelf remains
unchanged.

OpenCASCADE can reject a radius on a particular BREP edge. The generated
script therefore tries 100%, 75%, 50%, and 25% of each requested radius and
retains the tangent base transition if none is valid. Every failed attempt
and the applied radius are written to `freecad.log`; a rejected optional
fillet does not abort FCStd or STEP generation.

Passing a `HeadstockSolid` adds the modern tapered headstock as a third
`Part::Feature`. Its configurable 14–16 mm thickness is extruded normal to
the 8-degree face, and the optional STEP output includes all three solids.

Passing the matching `TunerLayout` cuts all six 10 mm holes through the
headstock:

```python
source = exporter.render_neck_assembly(
    neck_surface,
    fretboard_surface,
    headstock=headstock,
    tuner_layout=tuner_layout,
)
```

The cutters follow the headstock normal rather than the global Z axis, so the
finished bores remain perpendicular to the 8-degree face. Each cutter extends
1 mm beyond both faces to make the boolean operation unambiguous.

Each hole also receives a 45-degree entry chamfer on the headstock face.
`tuner_chamfer_depth` defaults to 0.2 mm, accepts other safe values, and can
be set to zero to disable the chamfer. Its cone starts with the hole's cutter
1 mm above the face, so it crosses the face rather than ending on it. On a
headstock lofted with the neck, the holes and chamfers are cut before the
face is: the face cut then trims them, and the browser's OpenCascade, which
cuts a faced loft with a pointed volute into pieces at the holes, cuts them
whole.

For manufacturing output, `join_headstock_to_neck=True` fuses the angled
headstock into the neck-back solid after tuner-hole cutting. The editable
inspection mode remains the default and keeps the two objects separate.
Fusion requires matching nut widths, and STEP output contains only the fused
wood solid plus the separate fretboard.

The headstock is one smooth loft through cross-sections from its tip to
the nut, crowded toward the root where it must meet the neck's own rise,
but never more than `MAX_HEADSTOCK_SECTION_GAP` (3 mm) apart: a drawn tip
that turns in sharply between two sections 11 mm apart swung the loft's
spline out into a curl past the outline. Where the headstock's width
changes fast along it (a round end, its edges turning across it), a span
is halved until the width changes by at most `MAX_HEADSTOCK_WIDTH_STEP`
(1.5 mm) across it, down to `MIN_SECTION_GAP` (0.2 mm): a Stratocaster's
round end lofted through two sections 2.5 mm apart, 6 and 32 mm wide,
came out a flat face and a lip.

No section of the neck's or the fretboard's loft gives a point on top of
the one before it (`points_apart`: such a point moves `LOFT_POINT_GAP`,
1 µm, on toward the next). FreeCAD's polygon drops a repeated point, and
a section with fewer edges than the others sends the loft into matching
them, which never finished: a locking nut, a zero fret and a drawn root
behind a 10° headstock's nut put two points on one another in three of
the neck's sections.

Everything outside an outline between two heights (a carved top's rim
strip, an edge's rings) is cut by the script's `slab_outside`: a slab
less the outline's prism, its cut kept only when it took the prism out,
with 0.001 and then 0.01 mm of fuzz tried when not. Round a V body's long
outline with its sharp points FreeCAD's plain cut left the slab whole: the
rim strip then took the whole top 8 mm off, and the carve found nothing
to cut.

An existing `TrussRodChannel` can be applied as a rectangular subtraction
from the neck solid:

```python
source = exporter.render_neck_assembly(
    neck_surface,
    fretboard_surface,
    truss_rod_channel=channel,
)
```

The backend verifies that the channel and neck use the same outline and that
the requested depth leaves wood below the channel floor. The current
subtraction models the specified 440 × 6 × 9 mm straight channel; a separate
spokewheel access pocket will follow once its hardware dimensions are known.

An aligned `FretLayout` enables the 24 fret-slot cuts:

```python
source = exporter.render_neck_assembly(
    neck_surface,
    fretboard_surface,
    fret_layout=fret_layout,
    fret_slot_width=0.6,
    fret_slot_depth=2.7,
)
```

Each slot follows the sampled 430 mm playing-surface radius instead of using
a single flat-bottomed box. Every slot is cut in one boolean with all the
slots at once, as every marker's pocket is, every tuner hole (then
every chamfer, in a second cut: a chamfer's narrow end lies on its hole's
wall, and cut with it the two can leave no shape at all, as on a
Fantomen's headstock), and the body's routes, cavities, recesses and
drilled holes (`BODY_CUTTERS`, cut once before its edges are finished): each cut runs
against the whole board, neck or body, so one cut is far quicker than one
each. The neck's document object is hidden in FreeCAD's window while it is
still being cut (`hidden_while_built`) and shown when the script finishes,
so the window draws it once, finished; headless there is nothing to draw.
The backend validates scale length, fret count, slot positions, and
remaining material below the 2.7 mm slot floor.
Each cut uses one continuous closed profile across the fretboard, avoiding
the invalid internal seams produced by fusing many small cutter prisms.
The cutter extends 0.2 mm above the playing surface and 1 mm beyond both
fretboard edges. These overcuts avoid coincident boolean faces without
changing the requested 2.7 mm finished slot depth.

## Fretboard inlays

Passing an `InlayLayout` cuts each position marker as a flat-bottomed pocket
into the radiused playing surface. Every marker outline is extruded from
above the surface down to its floor, so the pocket depth is measured from the
crown of the fretboard at the marker's own position. The backend checks that
the layout belongs to the same `FretboardSurface` and that every marker stays
inside the fretboard outline.

## Solid body

Passing a `BodySolid` adds the body as a fourth `Part::Feature`, `Body` by
default:

```python
source = exporter.render_neck_assembly(
    neck_surface,
    fretboard_surface,
    body=body,
    body_object_name="Body",
)
```

The outline is extruded from `Z = 0` down by the slab thickness, so the body's
top face meets the neck-back surface's own `Z = 0` plane and the neck heel
sits in the neck-pocket cavity. The script then cuts, in order:

1. the neck pocket, both pickup routes, the optional sustain-block cavity, and
   every extra cavity straight down from the top face;
2. the control, switch and battery cavities (when present) upward from the
   back face, each followed by its shallow cover recess;
3. pivot-stud holes (when the bridge has any) and every `DrilledHole` as
   vertical cylinders from the top face — a hole as deep as the slab is
   overcut at both ends so it breaks out cleanly;
4. the jack bore as a horizontal cylinder at half the slab thickness (none
   with the jack on a control plate);
5. a stepped top's steps, each a ring cut down to its depth: a slab over
   the whole body less the step boundary's prism;
6. the edge finishes and contours, when any are set (a stepped top's on
   its outermost band, all the steps down). FreeCAD's own fillet
   fails on outlines with pointed horns and tight cutaways, so a roundover
   is modelled as 1 mm rings, each trimmed back to the fillet's inset at
   that depth with FreeCAD's 2D offset (but where it eases round a cover,
   `EdgeProfile.eased`: the rings skip that stretch, cut instead band by
   band to each edge sample's own inset); a binding channel is one ring; an
   arm contour or belly cut is terraced in 1 mm steps from its depth map.
   All the layers go in one boolean cut. The model is therefore stepped;
   the G-code cuts the true surfaces.

Every cavity profile is overcut by 0.6 mm above its entry face so no boolean
operation meets a coincident face. A requested STEP file includes the body.

## Nut seat

The headstock's top tilts from the nut, but the nut shelf in front of it
stays flat at the neck's top, as the neck G-code leaves it: the neck has a
flat seat `nut_shelf_length` long (5 mm, lengthened by a slanted or fanned
nut end's reach). The seat is part of the joined neck loft itself: its top
edge stays at z = 0 over the whole shelf, then eases down onto the
headstock, which is lofted `HEADSTOCK_FACE_ALLOWANCE` (0.5 mm) proud of its
tilted face. One cut then removes everything above the true face from the
end of the shelf out past the tip, leaving the vertical step at the end of
the shelf and a planar headstock face. `NeckBack` is one solid that passes
FreeCAD's `check(True)`.

A flat seat block fused onto the neck does not work: its top has to meet
the loft's own top at z = 0, tangentially just behind the nut, and
FreeCAD's fuse then silently drops the block (it reports it as already
inside the neck). The face cut's faces all cross the loft instead.

## Parameters spreadsheet

`render_prototype001(..., parameter_table=sheet.as_table())` adds a
`Parameters` spreadsheet to the model holding the design's
[parameter sheet](../workflows/parameter_sheet.md); the build passes its
own. It is laid out as the CSV is, row by row from `A1`: a number is a
number, any other text stays text. Each value's cell is named for its
setting, derived value or check, so a FreeCAD expression can read it
(`Parameters.scale_length`, `Parameters.octave_fret_at_half_scale`). An
empty value (an unset `bass_scale_length`) is not named, and a name
FreeCAD refuses is left unnamed rather than failing the build.

The sheet is a record of the design, not its source: the solids are made
from the geometry the script carries, so changing a cell changes no
solid. Change the design and build again instead. The sheet is made after
the neck's tilt, which turns every object then in the document. It is no
`Part::Feature`, so neither the STEP nor the other 3D formats include it.

## Measuring the finished model

`backends.freecad.render_model_measure()` writes a script
(`Prototype001_check.py`) that measures the finished model without
changing it. Run in FreeCAD beside `Prototype001.FCStd` and
`Prototype001.step`, it opens the model and reads the STEP back into a
shape of its own (`Part.read`). Then it prints one line, `MEASURED `
followed by JSON:

- `parts`: each solid part shown in the model (the parts the STEP and
  the other 3D formats hold), by its FreeCAD name, with `valid`
  (`isValid`), `solids` and `box` (`[xmin, ymin, zmin, xmax, ymax, zmax]`
  in mm, its tight `optimalBoundingBox`: the quick `BoundBox` may stand a
  few hundredths off a curved face);
- `step`: the same three for the STEP read back;
- `sheet`: whether the model holds its `Parameters` spreadsheet.

`read_measured(stdout)` returns that object, or `None` when FreeCAD
printed none. The build judges it (`workflows.model_check`): see
[Model check](../workflows/parameter_sheet.md#model-check).

## Other 3D formats

(The web app makes them without FreeCAD, in the browser:
[The 3D formats made in the browser](occt.md).)

`backends.freecad.render_format_export(formats)` writes a script of its
own that turns the finished model into other 3D formats, run in FreeCAD
beside `Prototype001.FCStd` after the build's script has made it (it uses
the model open in FreeCAD, else the file beside the script or in the
working folder): nothing is built again, so it takes seconds. Each solid
part shown in the model (`NeckBack`, `Fretboard`, `Body`) is a file of
its own, `Prototype001_<part>.<format>`, and the whole model one more,
`Prototype001.<format>`, as the STEP holds them:

| Format | Written as | For |
| --- | --- | --- |
| `stl`, `3mf`, `obj` | a mesh (`MeshPart.meshFromShape`, within `MESH_LINEAR_DEFLECTION` = 0.05 mm and `MESH_ANGULAR_DEFLECTION` = 0.25 rad) | 3D printing, slicers, most CAM; Blender |
| `glb` | glTF binary (`Import.export`, in metres as glTF has it) | 3D viewers on the web and phones, in colour |
| `step`, `iges` | exact surfaces (`Part.export`) | any CAD and CAM, each part on its own (the build's STEP holds them all); older CAD and CAM |
| `brep` | OpenCascade's own exact shapes (`exportBrep`) | FreeCAD, OpenCascade |

`workflows.export_prototype001_formats(output_directory, formats)` writes
the script into a build's folder and runs it in `freecadcmd`, its output
in `freecad_export.log`, returning the files written (its `WROTE` lines);
`python -m cncguitarwizard export-prototype001 --output build --format
stl` does so from the command line, and the web app's *Other 3D
formats* buttons download the script.

## Current limitations

- The generated loft uses sampled polygon sections rather than exact B-spline
  or circular wires.
- The headstock root replaces a trimmed section of the angled headstock with a
  sampled, tangent-continuous loft; visually inspect it in FreeCAD before CAM
  work.
- Fret slots follow the sampled polygon surface rather than an exact circular
  sweep.
- The body is a flat slab: arm and belly contours, edge round-overs, and the
  cover plates themselves are not modelled.
- Scripts must be visually inspected in FreeCAD before any CAM work.
