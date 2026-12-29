# DXF plan outlines

Every build writes the plan outlines as DXF for other CAD, CAM and laser
programs (`render.dxf`, the build's *Writing the DXF outlines* stage):

| File | What it holds |
| --- | --- |
| `Prototype001_plan.dxf` (in the web app `<guitar>_plan.dxf`, the covers so too) | The whole instrument as the model lays it out: millimetres, X from the nut toward the tail, Y across the neck (left-handed builds already mirrored) |
| `Prototype001_covers.dxf` | The sheet plates — cavity covers, control plates, the pickguard, humbucker frames, a truss-rod cover — side by side for cutting, each with its holes, slots and a label; only when there are plates |
| `Template_*.dxf` | Routing templates to cut from sheet with a laser, one a file (see [The templates](#the-templates)) |

All are AutoCAD R12 (AC1009) ASCII DXF, the version almost every program
reads, written without any library (`DxfDocument`): closed (or open)
`POLYLINE`s, `CIRCLE`s, `LINE`s, `POINT`s and `TEXT`, every entity on a named layer
with its own colour. `$INSUNITS` says millimetres for the programs that
read it; pick millimetres on import otherwise.

The editors' outlines go out and come back as DXF templates too (*Export
DXF*, *Import DXF*; see [Outline templates](03_svg_templates.md#dxf-for-cad-programs)).

## The plan's layers

| Layer | Entities |
| --- | --- |
| `BODY_OUTLINE`, `NECK_OUTLINE`, `HEADSTOCK_OUTLINE`, `FRETBOARD_OUTLINE` | The outlines (the fretboard's reaching under a nut it runs on under) |
| `NECK_THROUGH_BLOCK` | A neck-through's centre block, its sides the glue lines |
| `NUT` | The nut in plan, behind a zero fret where there is one |
| `FRET_SLOTS` | A line per fret slot, the zero fret's first |
| `INLAYS` | Every marker's outline |
| `TUNER_HOLES` | The tuner holes |
| `TRUSS_ROD_ACCESS`, `CARBON_RODS` | A headstock-adjusted rod's trough, the carbon bars' channels |
| `TRUSS_ROD_WALNUT` | A vintage rod's walnut strip and teardrop plug, in the neck's back |
| `TOP_CARVE_PLATEAU`, `TOP_STEPS`, `TOP_CONTOURS`, `BACK_CONTOURS` | A carved top's plateau, a stepped top's step walls, the arm contour and belly cut |
| `BODY_TOP_CAVITIES` | Every cavity routed from the top (wire channels included) |
| `BODY_REAR_CAVITIES` | Every rear cavity and its cover recess |
| `BODY_HOLES_TOP`, `BODY_HOLES_BACK` | Holes drilled from the top (pivot studs, pots, screws, string holes, screw spots) and from the back (neck-bolt and string ferrules, cover screw spots) |
| `JACK` | The jack's bore where it meets the edge |
| `WIRE_HOLES` | Each wire hole's line in plan, from cavity to cavity |
| `SIDE_HOLES` | Each hole drilled sideways by hand into a cavity's wall (a Floyd Rose's trem-claw screws), its line in plan |
| `ENGRAVING` | The engraving's lines, or a relief's shapes |
| `COVERS`, `COVER_HOLES` | The plates where they are fitted, their holes and slots |
| `CENTERLINE` | The neck's centreline |

## The plates

`render_covers_dxf` lays each plate out in plan as it is fitted (seen
from above), left to right `COVER_GAP` (10 mm) apart from X = 0, its
lowest point on Y = 0: the outline on `COVER_OUTLINES`, its holes and
slots on `COVER_HOLES`, and its name and sheet thickness below it on
`COVER_LABELS` (hide that layer before cutting).

## The templates

`render_template_dxfs` gives the templates for making the parts by hand:
cut from MDF or acrylic with a laser, they guide a router bit's bearing.

| File | What it is |
| --- | --- |
| `Template_Body_top_outline` | The body's outline with the drill centres of the top's holes |
| `Template_Body_back_outline` | The same for the back's holes, where there are any |
| `Template_Body_top_routes_1`, `_2`, … | The outline with a window for each route from the top: neck pocket, pickups, bridge, wire channels |
| `Template_Body_core_routes_1`, … | Routes cut in the core before a cap is glued on |
| `Template_Body_back_routes_1`, … | Routes from the back, the covers' recesses among them |
| `Template_Neck` | The neck with its headstock; with an angled headstock to the break behind the nut only (a neck-through's with its centre block) |
| `Template_Headstock` | An angled headstock laid flat on its face, so longer than its plan by 1 / cos(angle) |
| `Template_Fretboard` | The fretboard, its slots and inlays marked |

Each is 1:1, its lower left corner at the origin, on three layers a laser
program tells apart by colour:

| Layer | Colour | For |
| --- | --- | --- |
| `CUT` | red | Cut through, the outline last. A drill's centre is a 2 mm hole (`DRILL_CENTRE`) |
| `MARK` | blue | Marked on the surface: the centreline, each hole's size, the nut, the fret slots, the inlays |
| `NOTES` | green | The template's name and each route's depth, below it: leave it out |

- Routes that meet — a cover's recess and the cavity in its floor, a pickup
  and its wire channel — are on templates of their own (`_1`, `_2`, …), as
  each needs an edge for the bearing; at least 3 mm (`MIN_WEB`) is left
  between two windows of one. All share the body's outline to line them up.
- The back's are drawn as seen from the back, turned over about the
  centreline.
- A neck pocket's window runs on past the body's edge, so its mouth is open.
- Shapes are the finished size: the kerf is the laser program's setting, and
  the bit's bearing must be its own diameter.
- The holes drilled at a slant or from the side (wires, the jack) have no
  template.

```python
from cncguitarwizard.presets import Prototype001Parameters
from cncguitarwizard.render.dxf import (
    render_covers_dxf,
    render_plan_dxf,
    render_template_dxfs,
)

geometry = Prototype001Parameters().build()
plan = render_plan_dxf(geometry)
covers = render_covers_dxf(geometry.covers)  # None without plates
templates = render_template_dxfs(geometry)  # {"Template_Neck": "...", ...}
```
