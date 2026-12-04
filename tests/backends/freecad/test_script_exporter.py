"""Tests for dependency-free FreeCAD script generation."""

import ast
import math
from dataclasses import replace
from pathlib import Path
from typing import Callable

import pytest

from cncguitarwizard.backends.freecad import FreeCADScriptExporter
from cncguitarwizard.backends.freecad.exceptions import FreeCADBackendError
from cncguitarwizard.backends.freecad.script_exporter import (
    FACE_CUT_SEAT_DROP,
    LOFT_POINT_GAP,
    MAX_HEADSTOCK_SECTION_GAP,
    MAX_HEADSTOCK_WIDTH_STEP,
    MIN_SECTION_GAP,
    NECK_SPLICE_GAP,
    TIP_CUT_CLEARANCE,
    TRANSITION_CUT_SAMPLES,
)
from cncguitarwizard.geometry.body import (
    BodyOutline,
    BodySolid,
    BridgeMounting,
    DrilledHole,
    JackHole,
    RearCavity,
    RectangularCavity,
)
from cncguitarwizard.geometry.body.bridges import FloydRoseSpec, TuneOMaticSpec
from cncguitarwizard.geometry.fretboard import (
    Fretboard,
    FretboardSurface,
    FretLayout,
    InlayLayout,
)
from cncguitarwizard.geometry.neck import (
    Centerline,
    HeadstockAngleReference,
    HeadstockPlan,
    HeadstockSolid,
    NeckBackSurface,
    NeckOutline,
    TrussRodChannel,
    TunerLayout,
)
from cncguitarwizard.geometry.primitives import Point3D
from cncguitarwizard.presets import Prototype001Parameters


def make_neck_surface() -> NeckBackSurface:
    """Return a low-resolution neck surface for backend tests."""
    return NeckBackSurface(
        NeckOutline(609.6, 24, 42.0, 56.0, 56.0, 63.0),
        17.0,
        19.0,
        20.0,
        profile_sample_count=5,
        segments_per_region=1,
    )


def make_fretboard_surface() -> FretboardSurface:
    """Return a low-resolution fretboard surface for backend tests."""
    return FretboardSurface(609.6, 24, 42.0, 56.0, 430.0, 6.0, 5)


def make_truss_rod_channel(
    outline: NeckOutline | None = None,
    depth: float = 9.0,
) -> TrussRodChannel:
    """Return the locked rectangular double-action truss-rod channel."""
    return TrussRodChannel(
        outline or make_neck_surface().neck_outline,
        12.0,
        440.0,
        6.0,
        depth,
        adjustment_side="heel",
    )


def make_fret_layout(
    scale_length: float = 609.6,
    fret_count: int = 24,
) -> FretLayout:
    """Return a fret layout aligned with the Prototype001 surface."""
    final_fret_fraction = 1.0 - 2.0 ** (-fret_count / 12.0)
    bridge_width = 42.0 + (56.0 - 42.0) / final_fret_fraction
    fretboard = Fretboard(
        scale_length,
        42.0,
        bridge_width,
        Centerline(scale_length),
    )
    return FretLayout(fretboard, fret_count)


def make_headstock(thickness: float = 16.0) -> HeadstockSolid:
    """Return the angled Prototype001 headstock solid."""
    return HeadstockSolid(
        HeadstockPlan(150.0, 42.0, 30.0, 65.0, 40.0),
        HeadstockAngleReference(150.0, 8.0),
        thickness,
    )


def make_tuner_layout(
    plan: HeadstockPlan | None = None,
) -> TunerLayout:
    """Return the locked six-hole Prototype001 tuner layout."""
    return TunerLayout(
        plan or make_headstock().plan,
        hole_diameter=10.0,
    )


def make_body() -> BodySolid:
    """Return a low-effort Prototype001-sized body assembly for tests."""
    outline = BodyOutline(609.6, 407.2, 28.0)
    return BodySolid(
        outline=outline,
        thickness=44.0,
        neck_pocket=RectangularCavity(
            "Neck pocket", 434.2, 0.0, 54.0, 56.0, 20.0, corner_radius=2.0
        ),
        bridge_pickup=RectangularCavity(
            "Bridge pickup route", 570.0, 0.0, 38.1, 88.9, 22.0, corner_radius=6.0
        ),
        neck_pickup=RectangularCavity(
            "Neck pickup route", 500.0, 0.0, 38.1, 88.9, 22.0, corner_radius=6.0
        ),
        bridge_mounting=BridgeMounting(609.6),
        control_cavity=RearCavity(
            RectangularCavity(
                "Control cavity", 610.0, 90.0, 70.0, 55.0, 30.0, corner_radius=8.0
            ),
            RectangularCavity(
                "Control cavity cover recess",
                610.0,
                90.0,
                80.0,
                65.0,
                2.0,
                corner_radius=8.0,
            ),
        ),
        jack_hole=JackHole(700.0, 140.0, 160.0, diameter=12.5, depth=30.0),
    )


@pytest.mark.parametrize(
    "render_source",
    [
        lambda: FreeCADScriptExporter().render_neck_back(make_neck_surface()),
        lambda: FreeCADScriptExporter().render_fretboard(make_fretboard_surface()),
    ],
)
def test_generated_freecad_source_is_valid_python(
    render_source: Callable[[], str],
) -> None:
    source = render_source()

    ast.parse(source)
    assert "Part.makeLoft(sections, True, False, False)" in source
    assert "document.recompute()" in source


def test_complete_prototype_can_be_rendered_with_one_export_call(
    tmp_path: Path,
) -> None:
    step_path = tmp_path / "Prototype001.step"
    source = FreeCADScriptExporter().render_prototype001(
        Prototype001Parameters().build(),
        step_path=step_path,
    )

    ast.parse(source)
    assert "neck_shape.cut(truss_rod_shape)" in source
    # The nut-end U trim reshapes a boundary that only exists as a genuine
    # edge of neck_shape's own material when there is no headstock-root
    # transition. Prototype001's default config joins the headstock via
    # that transition, so the trim is skipped rather than cutting through
    # the now-continuous loft; see test_headstock_can_be_omitted_for_neck_end_inspection
    # for the U trim's own coverage on a build where it still applies.
    assert "NUT_END_U_TRIM_RADIUS = " not in source
    assert '"nut-end U trim"' not in source
    assert "fretboard_shape.cut(fret_slot_shapes)" in source
    # The whole headstock — tip through the join — is now stations inside
    # neck_shape's own single loft (see render_neck_assembly and
    # _headstock_transition_sections), not a separate solid built and
    # fused here, so tuner holes cut straight into neck_shape and there is
    # no "headstock root trim" boolean step or fuse of two pieces.
    assert "neck_shape.cut(tuner_cutters)" in source
    assert '"headstock root trim"' not in source
    assert "HEADSTOCK_TIP_SECTION_POINTS = " not in source
    assert "headstock_tip_shape" not in source
    assert "HEADSTOCK_ROOT_SECTION_POINTS = " not in source
    assert (
        "headstock_root_shape = make_loft(HEADSTOCK_ROOT_SECTION_POINTS)" not in source
    )
    assert "def preserves_base_shape(candidate, shapes):" in source
    assert "expected_volume = max(shape.Volume for shape in shapes)" in source
    assert "def fuse_or_compound(shapes, operation):" in source
    assert "[neck_shape]" in source
    assert (
        "Part.export([neck_feature, fretboard_feature, body_feature], "
        f'os.path.join(OUTPUT_FOLDER, "{step_path.name}"))' in source
    )
    assert "joint_fillet_radius = 3.0" in source
    assert "HEADSTOCK_OUTER_D_PROFILE_GUIDES = " not in source
    assert '"HeadstockOuterDProfileGuides"' not in source
    assert "outer_d_profile_guide_feature.ViewObject" not in source
    assert "HEEL_BLOCK" not in source
    assert '"heel-block fusion"' not in source
    assert "heel_nose_face.extrude(" not in source
    assert '"heel-transition fillet"' in source
    assert "def safe_fillet(" in source
    assert "base transition retained" in source
    assert '"heel side-joint fillet"' not in source


def test_complete_prototype_uses_the_simple_curved_headstock_join() -> None:
    geometry = Prototype001Parameters().build()
    source = FreeCADScriptExporter().render_prototype001(geometry)

    assert geometry.neck_surface.headstock_root_start_position == -15.0
    assert "VOLUTE_SECTION_POINTS = " not in source
    assert geometry.neck_surface.nut_root_side_extension == 15.0
    assert '"headstock root trim"' not in source
    assert '"headstock-root edge fillet"' not in source
    assert "[neck_shape]" in source


def test_optional_outer_d_profile_guides_do_not_change_the_nut_or_step_export(
    tmp_path: Path,
) -> None:
    geometry = replace(
        Prototype001Parameters(),
        headstock_outer_d_profile_guide_extension=12.0,
    ).build()
    source = FreeCADScriptExporter().render_prototype001(
        geometry,
        step_path=tmp_path / "Prototype001.step",
    )

    assert geometry.neck_surface.nut_shelf_length == 5.0
    assert "[neck_shape]" in source
    assert "HEADSTOCK_OUTER_D_PROFILE_GUIDES = " in source
    assert "Part.makeCompound(\n    outer_d_profile_guide_edges\n)" in source
    assert "Part.export([neck_feature, fretboard_feature, body_feature]" in source


def test_headstock_can_be_omitted_for_neck_end_inspection() -> None:
    source = FreeCADScriptExporter().render_prototype001(
        Prototype001Parameters().build(),
        hide_headstock=True,
    )

    assert "headstock_feature = document.addObject" not in source
    assert "headstock_feature.ViewObject" not in source
    assert "HEADSTOCK_BOUNDARY = " not in source
    assert "HEADSTOCK_OUTER_D_PROFILE_GUIDES = " not in source
    assert "NUT_END_U_TRIM_RADIUS = " in source


def test_nut_end_u_trim_replaces_only_the_straight_neck_end_boundary() -> None:
    geometry = Prototype001Parameters().build()
    source = FreeCADScriptExporter().render_prototype001(
        geometry,
        hide_headstock=True,
    )

    assert geometry.neck_surface.nut_shelf_length == 5.0
    assert geometry.nut_end_u_trim_depth == 12.0
    assert geometry.nut_end_u_side_fillet_radius == 2.0
    assert "NUT_END_U_TRIM_DEPTH = 12.0" in source
    assert "NUT_END_U_TRIM_END_X = -15.0" in source
    assert "NUT_END_U_TRIM_CENTER_X = -27.375" in source
    assert "NUT_END_U_TRIM_RADIUS = 24.375" in source
    assert "nut_end_u_trim_shape = Part.makeCylinder(" in source
    assert "neck_shape.cut(nut_end_u_trim_shape).removeSplitter()" in source
    assert "NUT_END_U_SIDE_FILLET_RADIUS = 2.0" in source
    assert "nut_end_u_side_edges = nut_corner_edges(" in source
    assert "NUT_END_U_TRIM_END_X" in source
    assert '"nut-end U cylinder-side fillet"' in source
    assert "nut_u_side_rim_edges" not in source
    assert "neck_shape = make_loft(NECK_SECTION_POINTS)" in source
    assert (
        source.index("neck_shape = make_loft(NECK_SECTION_POINTS)")
        < source.index("NUT_END_U_TRIM_RADIUS = ")
        < source.index("neck_shape.cut(truss_rod_shape)")
    )


def test_neck_script_contains_one_section_for_each_surface_row() -> None:
    surface = make_neck_surface()
    source = FreeCADScriptExporter().render_neck_back(surface)
    module = ast.parse(source)
    assignment = next(
        node
        for node in module.body
        if isinstance(node, ast.Assign)
        and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id == "SECTION_POINTS"
    )

    assert isinstance(assignment, ast.Assign)
    assert isinstance(assignment.value, ast.List)
    assert len(assignment.value.elts) == len(surface.mesh.rows)
    first_section = assignment.value.elts[0]
    assert isinstance(first_section, ast.List)
    assert len(first_section.elts) == surface.profile_sample_count


def test_neck_sections_do_not_repeat_existing_top_edge_points() -> None:
    surface = make_neck_surface()
    source = FreeCADScriptExporter().render_neck_back(surface)
    module = ast.parse(source)
    assignment = next(
        node
        for node in module.body
        if isinstance(node, ast.Assign)
        and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id == "SECTION_POINTS"
    )

    assert isinstance(assignment.value, ast.List)
    for section in assignment.value.elts:
        assert isinstance(section, ast.List)
        coordinates = [ast.literal_eval(point) for point in section.elts]
        assert all(
            first != second
            for first, second in zip(
                coordinates,
                coordinates[1:],
                strict=False,
            )
        )


def test_fretboard_sections_close_at_the_flat_underside() -> None:
    source = FreeCADScriptExporter().render_fretboard(make_fretboard_surface())

    assert ",0.0],[0.0,-21.0,0.0]" in source


def test_exporter_writes_python_and_macro_files(tmp_path: Path) -> None:
    exporter = FreeCADScriptExporter()
    source = exporter.render_neck_back(make_neck_surface())
    destination = tmp_path / "Prototype001_Neck.FCMacro"

    exporter.write_script(destination, source)

    assert destination.read_text(encoding="utf-8") == source


def test_script_can_save_fcstd_and_export_step(tmp_path: Path) -> None:
    fcstd_path = tmp_path / "Prototype001_Neck.FCStd"
    step_path = tmp_path / "Prototype001_Neck.step"

    source = FreeCADScriptExporter().render_neck_back(
        make_neck_surface(),
        fcstd_path=fcstd_path,
        step_path=step_path,
    )

    assert (
        f'document.saveAs(os.path.join(OUTPUT_FOLDER, "{fcstd_path.name}"))' in source
    )
    assert (
        f'Part.export([feature], os.path.join(OUTPUT_FOLDER, "{step_path.name}"))'
        in source
    )
    assert source.index("document.recompute()") < source.index("document.saveAs")
    assert source.index("document.saveAs") < source.index("Part.export")


def test_script_omits_output_commands_when_paths_are_not_given() -> None:
    source = FreeCADScriptExporter().render_neck_back(make_neck_surface())

    assert "document.saveAs" not in source
    assert "Part.export" not in source


def test_neck_assembly_creates_two_separate_features(tmp_path: Path) -> None:
    step_path = tmp_path / "Prototype001_Assembly.step"

    source = FreeCADScriptExporter().render_neck_assembly(
        make_neck_surface(),
        make_fretboard_surface(),
        step_path=step_path,
    )

    ast.parse(source)
    assert 'document.addObject("Part::Feature", "NeckBack")' in source
    assert 'document.addObject("Part::Feature", "Fretboard")' in source
    assert "neck_shape = make_loft(NECK_SECTION_POINTS)" in source
    assert "neck_feature.Shape = neck_shape" in source
    assert "fretboard_shape = make_loft(FRETBOARD_SECTION_POINTS)" in source
    assert "fretboard_feature.Shape = fretboard_shape" in source
    assert (
        "Part.export([neck_feature, fretboard_feature], "
        f'os.path.join(OUTPUT_FOLDER, "{step_path.name}"))' in source
    )


def test_neck_assembly_serializes_both_surface_row_sets() -> None:
    neck_surface = make_neck_surface()
    fretboard_surface = make_fretboard_surface()
    source = FreeCADScriptExporter().render_neck_assembly(
        neck_surface,
        fretboard_surface,
    )
    module = ast.parse(source)
    assignments = {
        node.targets[0].id: node.value
        for node in module.body
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
    }

    neck_rows = assignments["NECK_SECTION_POINTS"]
    fretboard_rows = assignments["FRETBOARD_SECTION_POINTS"]
    assert isinstance(neck_rows, ast.List)
    assert isinstance(fretboard_rows, ast.List)
    assert len(neck_rows.elts) == len(neck_surface.mesh.rows)
    assert len(fretboard_rows.elts) == len(fretboard_surface.mesh.rows)
    assert "heel_face = Part.Face(Part.makePolygon(heel_bottom))" not in source
    assert "heel_shape = heel_face.extrude(" not in source
    assert '"heel-block fusion"' not in source


def test_flat_heel_rows_keep_the_same_loft_profile_structure() -> None:
    surface = NeckBackSurface(
        NeckOutline(609.6, 24, 42.0, 56.0, 56.0, 4.0),
        11.0,
        13.0,
        20.0,
        heel_transition_length=35.0,
        heel_flat_start_offset=50.0,
        profile_sample_count=9,
        segments_per_region=2,
    )
    source = FreeCADScriptExporter().render_neck_back(surface)
    module = ast.parse(source)
    section_points = next(
        node.value
        for node in module.body
        if isinstance(node, ast.Assign)
        and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id == "SECTION_POINTS"
    )

    assert isinstance(section_points, ast.List)
    assert all(
        isinstance(row, ast.List) and len(row.elts) == surface.profile_sample_count
        for row in section_points.elts
    )


def test_neck_assembly_can_cut_the_truss_rod_channel() -> None:
    surface = make_neck_surface()
    channel = make_truss_rod_channel(surface.neck_outline)

    source = FreeCADScriptExporter().render_neck_assembly(
        surface,
        make_fretboard_surface(),
        truss_rod_channel=channel,
    )

    assert (
        "truss_rod_shape = Part.makeBox("
        "440.0, 6.0, 14.0, App.Vector(12.0, -3.0, -9.0))" in source
    )
    assert "neck_shape.cut(truss_rod_shape)" in source
    assert '"truss-rod cut"' in source
    assert source.index("neck_shape.cut") < source.index(
        "neck_feature.Shape = neck_shape"
    )


def test_neck_assembly_omits_truss_rod_cut_by_default() -> None:
    source = FreeCADScriptExporter().render_neck_assembly(
        make_neck_surface(),
        make_fretboard_surface(),
    )

    assert "truss_rod_shape" not in source
    assert "neck_shape.cut" not in source


def test_neck_assembly_can_cut_radius_following_fret_slots() -> None:
    source = FreeCADScriptExporter().render_neck_assembly(
        make_neck_surface(),
        make_fretboard_surface(),
        fret_layout=make_fret_layout(),
        fret_slot_width=0.6,
        fret_slot_depth=2.7,
    )

    assert "FRET_SURFACE_ROWS = " in source
    assert "fret_slot_width = 0.6" in source
    assert "fret_slot_depth = 2.7" in source
    assert "fret_slot_surface_overcut = 0.2" in source
    assert "fret_slot_side_overcut = 1.0" in source
    assert "for surface_row in FRET_SURFACE_ROWS:" in source
    assert "for x, y, z in reversed(extended_row)" in source
    assert "slope = (last[0] - first[0]) / (last[1] - first[1])" in source
    assert "slot_face = Part.Face(Part.makePolygon(profile))" in source
    # Every slot gathered, then cut in one go.
    assert "fret_slot_shapes.append(slot_face.extrude(" in source
    assert "fretboard_shape.cut(fret_slot_shapes)" in source
    assert '"fret-slot cut"' in source


def test_neck_assembly_omits_fret_slot_cuts_by_default() -> None:
    source = FreeCADScriptExporter().render_neck_assembly(
        make_neck_surface(),
        make_fretboard_surface(),
    )

    assert "FRET_SURFACE_ROWS" not in source
    assert "fretboard_shape.cut" not in source


def test_neck_assembly_can_cut_barbed_wire_inlay_markers() -> None:
    fretboard_surface = make_fretboard_surface()
    source = FreeCADScriptExporter().render_neck_assembly(
        make_neck_surface(),
        fretboard_surface,
        inlay_layout=InlayLayout(fretboard_surface, depth=2.0),
    )

    assert "INLAY_MARKER_OUTLINES = " in source
    assert "inlay_depth = 2.0" in source
    assert "inlay_surface_z = 6.0" in source
    assert "for inlay_index, outline in enumerate(" in source
    assert "marker_face = Part.Face(Part.makePolygon(profile))" in source
    assert "marker_shape = marker_face.extrude(" in source
    # Every marker's pocket gathered, then cut in one go.
    assert "inlay_marker_shapes.append(marker_shape)" in source
    assert "fretboard_shape.cut(inlay_marker_shapes)" in source
    assert '"inlay-marker cut"' in source
    assert source.index("marker_face") < source.index(
        "fretboard_feature.Shape = fretboard_shape"
    )


def test_neck_assembly_omits_inlay_cuts_by_default() -> None:
    source = FreeCADScriptExporter().render_neck_assembly(
        make_neck_surface(),
        make_fretboard_surface(),
    )

    assert "INLAY_MARKER_OUTLINES" not in source


def test_neck_assembly_rejects_an_inlay_layout_from_a_different_surface() -> None:
    with pytest.raises(FreeCADBackendError):
        FreeCADScriptExporter().render_neck_assembly(
            make_neck_surface(),
            make_fretboard_surface(),
            inlay_layout=InlayLayout(make_fretboard_surface(), depth=2.0),
        )


def test_neck_assembly_can_cut_a_solid_body_with_its_cavities() -> None:
    source = FreeCADScriptExporter().render_neck_assembly(
        make_neck_surface(),
        make_fretboard_surface(),
        body=make_body(),
    )

    assert "BODY_OUTLINE_POINTS = " in source
    assert "body_thickness = 44.0" in source
    # The routes and holes gathered, then cut in one go.
    assert "def cavity_tool(outline_points, depth, from_back=False):" in source
    assert "BODY_CUTTERS.append(cavity_tool(" in source
    assert "# neck pocket cut\n" in source
    assert "# control cavity cut\n" in source and "from_back=True))" in source
    assert "# control cavity cover recess cut\n" in source
    assert "# switch cavity cut\n" not in source
    assert "pivot_hole = Part.makeCylinder(" in source
    assert "jack_bore = Part.makeCylinder(" in source
    assert "BODY_CUTTERS.append(jack_bore)  # jack bore\n" in source
    assert source.count("body_shape.cut(BODY_CUTTERS)") == 1
    assert 'document.addObject(\n    "Part::Feature", "Body"\n)' in source
    assert "body_feature.Shape = body_shape" in source
    assert source.index("body_shape = Part.Face(") < source.index(
        "body_feature.Shape = body_shape"
    )


def test_neck_assembly_omits_the_control_cavity_cut_when_absent() -> None:
    source = FreeCADScriptExporter().render_neck_assembly(
        make_neck_surface(),
        make_fretboard_surface(),
        body=replace(make_body(), control_cavity=None),
    )

    assert "# control cavity cut\n" not in source
    assert "BODY_OUTLINE_POINTS = " in source


def test_neck_assembly_cuts_a_rear_switch_cavity_with_its_cover() -> None:
    switch = RearCavity(
        RectangularCavity("Switch cavity", 680.0, 20.0, 30.0, 40.0, 30.0),
        RectangularCavity("Switch cavity cover recess", 680.0, 20.0, 40.0, 50.0, 2.0),
    )
    source = FreeCADScriptExporter().render_neck_assembly(
        make_neck_surface(),
        make_fretboard_surface(),
        body=replace(make_body(), switch_cavity=switch),
    )

    assert "# switch cavity cut\n" in source
    assert "# switch cavity cover recess cut\n" in source
    assert "# battery cavity cut\n" not in source


def test_neck_assembly_cuts_a_rear_battery_cavity_with_its_cover() -> None:
    battery = RearCavity(
        RectangularCavity("Battery cavity", 680.0, 20.0, 55.0, 30.0, 10.0),
        RectangularCavity("Battery cavity cover recess", 680.0, 20.0, 65.0, 40.0, 2.0),
    )
    source = FreeCADScriptExporter().render_neck_assembly(
        make_neck_surface(),
        make_fretboard_surface(),
        body=replace(make_body(), battery_cavity=battery),
    )

    assert "# battery cavity cut\n" in source
    assert "# battery cavity cover recess cut\n" in source


def test_neck_assembly_omits_pivot_holes_for_a_flat_mount_bridge() -> None:
    source = FreeCADScriptExporter().render_neck_assembly(
        make_neck_surface(),
        make_fretboard_surface(),
        body=replace(
            make_body(),
            bridge_mounting=BridgeMounting(609.6, pivot_stud_spacing=None),
        ),
    )

    assert "pivot_hole = Part.makeCylinder(" not in source
    assert "# sustain-block cavity cut\n" in source


def test_neck_assembly_drills_body_holes_from_the_top_face() -> None:
    source = FreeCADScriptExporter().render_neck_assembly(
        make_neck_surface(),
        make_fretboard_surface(),
        body=replace(
            make_body(),
            holes=(DrilledHole("Pot 1 shaft hole", 610.0, 90.0, 10.0, 44.0),),
        ),
    )

    assert "drilled_hole = Part.makeCylinder(" in source
    assert "    5.0,\n    44.0 + 2.0 * body_overcut,\n" in source
    assert "App.Vector(610.0, 90.0, body_overcut)" in source
    assert "# pot 1 shaft hole\n" in source


def test_neck_assembly_cuts_through_routes_and_extra_rear_cavities() -> None:
    block = RectangularCavity("Sustain-block route", 700.0, 0.0, 24.0, 40.0, 44.0)
    spring = RearCavity(
        RectangularCavity("Tremolo spring cavity", 700.0, 0.0, 45.0, 60.0, 20.0),
        RectangularCavity(
            "Tremolo spring cavity cover recess", 700.0, 0.0, 55.0, 70.0, 2.0
        ),
    )
    source = FreeCADScriptExporter().render_neck_assembly(
        make_neck_surface(),
        make_fretboard_surface(),
        body=replace(
            make_body(),
            bridge_mounting=BridgeMounting(609.6, has_sustain_block=False),
            through_cavities=(block,),
            extra_rear_cavities=(spring,),
        ),
    )

    assert "# sustain-block route through cut\n" in source
    assert "# tremolo spring cavity cut\n" in source
    assert "# tremolo spring cavity cover recess cut\n" in source


def test_neck_assembly_omits_the_sustain_block_cut_for_a_fixed_bridge() -> None:
    source = FreeCADScriptExporter().render_neck_assembly(
        make_neck_surface(),
        make_fretboard_surface(),
        body=replace(
            make_body(),
            bridge_mounting=BridgeMounting(609.6, has_sustain_block=False),
        ),
    )

    assert "# sustain-block cavity cut\n" not in source
    assert "# bridge pickup route cut\n" in source


def test_neck_assembly_omits_body_by_default() -> None:
    source = FreeCADScriptExporter().render_neck_assembly(
        make_neck_surface(),
        make_fretboard_surface(),
    )

    assert "BODY_OUTLINE_POINTS" not in source
    assert "body_feature" not in source


def test_neck_assembly_rejects_a_body_object_name_collision() -> None:
    with pytest.raises(FreeCADBackendError):
        FreeCADScriptExporter().render_neck_assembly(
            make_neck_surface(),
            make_fretboard_surface(),
            body=make_body(),
            body_object_name="NeckBack",
        )


def test_neck_assembly_includes_body_feature_in_step_export(
    tmp_path: Path,
) -> None:
    step_path = tmp_path / "Prototype001.step"
    source = FreeCADScriptExporter().render_neck_assembly(
        make_neck_surface(),
        make_fretboard_surface(),
        body=make_body(),
        step_path=step_path,
    )

    assert (
        "Part.export([neck_feature, fretboard_feature, body_feature], "
        f'os.path.join(OUTPUT_FOLDER, "{step_path.name}"))' in source
    )


def test_neck_assembly_applies_r8_fillet_to_the_two_nut_corner_edges() -> None:
    source = FreeCADScriptExporter().render_neck_assembly(
        make_neck_surface(),
        make_fretboard_surface(),
        nut_corner_radius=8.0,
    )

    assert "def nut_corner_edges(" in source
    assert "nut_corner_radius = 8.0" in source
    assert "fretboard_nut_edges = nut_corner_edges(" in source
    assert '"fretboard nut-corner fillet"' in source


def test_neck_assembly_rejects_a_nut_corner_radius_wider_than_the_nut() -> None:
    with pytest.raises(FreeCADBackendError):
        FreeCADScriptExporter().render_neck_assembly(
            make_neck_surface(),
            make_fretboard_surface(),
            nut_corner_radius=22.0,
        )


def test_neck_assembly_can_include_an_angled_headstock() -> None:
    source = FreeCADScriptExporter().render_neck_assembly(
        make_neck_surface(),
        make_fretboard_surface(),
        headstock=make_headstock(),
    )

    assert "HEADSTOCK_BOUNDARY = " in source
    assert "headstock_face.extrude(" in source
    assert 'document.addObject("Part::Feature", "Headstock")' in source
    assert "headstock_feature.Shape = headstock_shape" in source


def test_headstock_is_included_in_step_export(tmp_path: Path) -> None:
    step_path = tmp_path / "Prototype001.step"
    source = FreeCADScriptExporter().render_neck_assembly(
        make_neck_surface(),
        make_fretboard_surface(),
        headstock=make_headstock(14.0),
        step_path=step_path,
    )

    assert (
        "Part.export([neck_feature, fretboard_feature, headstock_feature], "
        f'os.path.join(OUTPUT_FOLDER, "{step_path.name}"))' in source
    )


def test_headstock_can_be_joined_to_the_neck_for_manufacturing(
    tmp_path: Path,
) -> None:
    step_path = tmp_path / "Prototype001_Wood.step"
    source = FreeCADScriptExporter().render_neck_assembly(
        make_neck_surface(),
        make_fretboard_surface(),
        headstock=make_headstock(),
        tuner_layout=make_tuner_layout(),
        joint_fillet_radius=3.0,
        join_headstock_to_neck=True,
        step_path=step_path,
    )

    assert "HEADSTOCK_ROOT_SECTION_POINTS = " not in source
    assert (
        "headstock_root_shape = make_loft(HEADSTOCK_ROOT_SECTION_POINTS)" not in source
    )
    assert "def preserves_base_shape(candidate, shapes):" in source
    assert "def fuse_or_compound(shapes, operation):" in source
    assert "[neck_shape, headstock_shape]" in source
    assert '"headstock-to-neck fusion"' in source
    assert "headstock_root_edges = nut_corner_edges(" in source
    assert '"headstock-root edge fillet"' in source
    assert source.count("neck_feature.Shape = neck_shape") == 2
    assert "headstock_feature = document.addObject" not in source
    assert (
        "Part.export([neck_feature, fretboard_feature], "
        f'os.path.join(OUTPUT_FOLDER, "{step_path.name}"))' in source
    )


def test_explicit_headstock_root_swell_adds_an_optional_root_loft() -> None:
    source = FreeCADScriptExporter().render_neck_assembly(
        make_neck_surface(),
        make_fretboard_surface(),
        headstock=make_headstock(),
        join_headstock_to_neck=True,
        headstock_root_swell=1.5,
    )

    assert "HEADSTOCK_ROOT_SECTION_POINTS = " in source
    assert "headstock_root_shape = make_loft(HEADSTOCK_ROOT_SECTION_POINTS)" in source
    assert "[neck_shape, headstock_shape, headstock_root_shape]" in source


def test_headstock_root_continues_as_a_tapered_d_neck_volute() -> None:
    """The volute must use longitudinal and lateral curves into the D neck."""
    neck_surface = make_neck_surface()

    sections = FreeCADScriptExporter._headstock_root_sections(
        neck_surface,
        root_swell=1.5,
    )

    first_neck_section = sections[0]
    final_neck_section = sections[-1]
    profile_count = neck_surface.profile_sample_count
    center_index = profile_count // 2
    first_section_width = (
        first_neck_section[profile_count - 1].y - first_neck_section[0].y
    )
    final_section_width = (
        final_neck_section[profile_count - 1].y - final_neck_section[0].y
    )

    assert first_section_width == pytest.approx(neck_surface._width_at(2.5))
    assert final_section_width == pytest.approx(neck_surface._width_at(20.0))
    assert first_neck_section[-(center_index + 1)].z < first_neck_section[-1].z
    assert final_neck_section[-(center_index + 1)].z < final_neck_section[-1].z
    assert first_neck_section[0].z > first_neck_section[center_index].z
    # The centre is deepest, while both full-width D-profile edges are
    # already seated on the neck. This produces the visible secondary curves.
    assert (
        first_neck_section[-(center_index + 1)].z < first_neck_section[-center_index].z
    )
    assert first_neck_section[-1].z == pytest.approx(first_neck_section[0].z - 0.02)
    assert first_neck_section[-profile_count].z == pytest.approx(
        first_neck_section[profile_count - 1].z - 0.02
    )


def test_headstock_can_receive_six_normal_tuner_holes() -> None:
    headstock = make_headstock()
    source = FreeCADScriptExporter().render_neck_assembly(
        make_neck_surface(),
        make_fretboard_surface(),
        headstock=headstock,
        tuner_layout=make_tuner_layout(headstock.plan),
    )

    module = ast.parse(source)
    assignment = next(
        node
        for node in module.body
        if isinstance(node, ast.Assign)
        and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id == "TUNER_HOLES"
    )
    assert isinstance(assignment.value, ast.List)
    assert len(assignment.value.elts) == 6
    # Every hole gathered and cut in one go, then every chamfer.
    assert "tuner_cutters.append(Part.makeCylinder(" in source
    assert "diameter / 2.0" in source
    assert "tuner_chamfer_depth = 0.2" in source
    assert "tuner_chamfers.append(Part.makeCone(" in source
    assert "diameter / 2.0 + tuner_chamfer_depth" in source
    assert "headstock_shape.cut(tuner_cutters)" in source
    assert "headstock_shape.cut(tuner_chamfers)" in source
    assert '"tuner-hole cut"' in source and '"tuner chamfer cut"' in source


def test_tuner_chamfer_can_be_disabled() -> None:
    headstock = make_headstock()
    source = FreeCADScriptExporter().render_neck_assembly(
        make_neck_surface(),
        make_fretboard_surface(),
        headstock=headstock,
        tuner_layout=make_tuner_layout(headstock.plan),
        tuner_chamfer_depth=0.0,
    )

    assert "tuner_chamfer_depth = 0.0" in source


def test_headstock_omits_tuner_holes_by_default() -> None:
    source = FreeCADScriptExporter().render_neck_assembly(
        make_neck_surface(),
        make_fretboard_surface(),
        headstock=make_headstock(),
    )

    assert "TUNER_HOLES" not in source
    assert "Part.makeCylinder" not in source


def test_exporter_rejects_unsafe_names_and_file_suffixes(
    tmp_path: Path,
) -> None:
    exporter = FreeCADScriptExporter()

    with pytest.raises(FreeCADBackendError):
        exporter.render_neck_back(
            make_neck_surface(),
            document_name="invalid-name",
        )
    with pytest.raises(FreeCADBackendError):
        exporter.write_script(tmp_path / "neck.txt", "source")
    with pytest.raises(FreeCADBackendError):
        exporter.render_neck_back(
            make_neck_surface(),
            fcstd_path=tmp_path / "neck.step",
        )
    with pytest.raises(FreeCADBackendError):
        exporter.render_neck_back(
            make_neck_surface(),
            step_path=tmp_path / "neck.stl",
        )
    with pytest.raises(FreeCADBackendError):
        exporter.render_neck_assembly(
            make_neck_surface(),
            make_fretboard_surface(),
            neck_object_name="Neck",
            fretboard_object_name="Neck",
        )
    with pytest.raises(FreeCADBackendError):
        exporter.render_neck_assembly(
            make_neck_surface(),
            make_fretboard_surface(),
            headstock=make_headstock(),
            headstock_object_name="NeckBack",
        )


def test_neck_assembly_rejects_an_incompatible_truss_rod_channel() -> None:
    surface = make_neck_surface()
    different_outline = NeckOutline(609.6, 24, 43.0, 56.0, 56.0, 63.0)

    with pytest.raises(FreeCADBackendError):
        FreeCADScriptExporter().render_neck_assembly(
            surface,
            make_fretboard_surface(),
            truss_rod_channel=make_truss_rod_channel(different_outline),
        )
    with pytest.raises(FreeCADBackendError):
        FreeCADScriptExporter().render_neck_assembly(
            surface,
            make_fretboard_surface(),
            truss_rod_channel=make_truss_rod_channel(
                surface.neck_outline,
                depth=17.0,
            ),
        )


def test_neck_assembly_rejects_incompatible_fret_slots() -> None:
    exporter = FreeCADScriptExporter()

    with pytest.raises(FreeCADBackendError):
        exporter.render_neck_assembly(
            make_neck_surface(),
            make_fretboard_surface(),
            fret_layout=make_fret_layout(scale_length=610.0),
        )
    with pytest.raises(FreeCADBackendError):
        exporter.render_neck_assembly(
            make_neck_surface(),
            make_fretboard_surface(),
            fret_layout=make_fret_layout(fret_count=22),
        )
    with pytest.raises(FreeCADBackendError):
        exporter.render_neck_assembly(
            make_neck_surface(),
            make_fretboard_surface(),
            fret_layout=make_fret_layout(),
            fret_slot_depth=6.0,
        )


def test_neck_assembly_rejects_incompatible_tuner_holes() -> None:
    exporter = FreeCADScriptExporter()

    with pytest.raises(FreeCADBackendError):
        exporter.render_neck_assembly(
            make_neck_surface(),
            make_fretboard_surface(),
            tuner_layout=make_tuner_layout(),
        )

    different_plan = HeadstockPlan(150.0, 43.0, 30.0, 65.0, 40.0)
    with pytest.raises(FreeCADBackendError):
        exporter.render_neck_assembly(
            make_neck_surface(),
            make_fretboard_surface(),
            headstock=make_headstock(),
            tuner_layout=make_tuner_layout(different_plan),
        )
    with pytest.raises(FreeCADBackendError):
        exporter.render_neck_assembly(
            make_neck_surface(),
            make_fretboard_surface(),
            headstock=make_headstock(),
            tuner_layout=make_tuner_layout(),
            tuner_chamfer_depth=-0.1,
        )
    with pytest.raises(FreeCADBackendError):
        exporter.render_neck_assembly(
            make_neck_surface(),
            make_fretboard_surface(),
            headstock=make_headstock(14.0),
            tuner_layout=make_tuner_layout(),
            tuner_chamfer_depth=14.0,
        )


def test_neck_assembly_rejects_an_invalid_headstock_join() -> None:
    exporter = FreeCADScriptExporter()

    with pytest.raises(FreeCADBackendError):
        exporter.render_neck_assembly(
            make_neck_surface(),
            make_fretboard_surface(),
            join_headstock_to_neck=True,
        )

    incompatible_headstock = HeadstockSolid(
        HeadstockPlan(150.0, 43.0, 30.0, 65.0, 40.0),
        HeadstockAngleReference(150.0, 8.0),
    )
    with pytest.raises(FreeCADBackendError):
        exporter.render_neck_assembly(
            make_neck_surface(),
            make_fretboard_surface(),
            headstock=incompatible_headstock,
            join_headstock_to_neck=True,
        )


def _neck_section_rows(source: str) -> list[list[tuple[float, float, float]]]:
    """Return the neck loft rows a generated script serializes."""
    module = ast.parse(source)
    for node in module.body:
        if (
            isinstance(node, ast.Assign)
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id == "NECK_SECTION_POINTS"
        ):
            rows: list[list[tuple[float, float, float]]] = ast.literal_eval(node.value)
            return rows
    raise AssertionError("NECK_SECTION_POINTS not found")


def _fanned_seven_string() -> Prototype001Parameters:
    return replace(
        Prototype001Parameters.for_instrument("seven_string_guitar"),
        scale_length=647.7,
        bass_scale_length=685.8,
    )


@pytest.mark.parametrize(
    "parameters",
    [Prototype001Parameters(), _fanned_seven_string()],
    ids=["plain", "fanned"],
)
def test_the_neck_loft_is_flat_over_the_whole_nut_shelf(
    parameters: Prototype001Parameters,
) -> None:
    source = FreeCADScriptExporter().render_prototype001(parameters.build())
    shelf = 5.0 + parameters.nut_shelf_reach()

    shelf_rows = [
        row for row in _neck_section_rows(source) if -shelf <= row[0][0] <= 0.0
    ]

    assert shelf_rows
    for row in shelf_rows:
        assert row[0][2] == pytest.approx(0.0, abs=1e-9)
        assert row[-1][2] == pytest.approx(0.0, abs=1e-9)
    # The shelf is part of the loft, not a block fused (or compounded) on.
    assert "nut_seat" not in source
    assert "makeCompound([*neck_shape.Solids" not in source


@pytest.mark.parametrize(
    "parameters",
    [Prototype001Parameters(), _fanned_seven_string()],
    ids=["plain", "fanned"],
)
def test_the_headstock_face_is_cut_from_the_end_of_the_nut_seat(
    parameters: Prototype001Parameters,
) -> None:
    geometry = parameters.build()
    source = FreeCADScriptExporter().render_prototype001(geometry)
    headstock = geometry.headstock

    face_cut = source.index("HEADSTOCK_FACE_CUT_PROFILES = ")
    assert face_cut < source.index("neck_feature.Shape = neck_shape\n", face_cut)
    assert "neck_shape.cut(headstock_face_cutter)" in source
    line = source[face_cut:].split("\n", 1)[0]
    profiles = ast.literal_eval(line.split("=", 1)[1].strip())
    assert len(profiles) == 2 and len(profiles[0]) == len(profiles[1])
    for profile in profiles:
        # Each side profile runs down the seat's back edge (5 mm behind the
        # nut line there), a hair below the seat so the cutter crosses the
        # loft's flat top rather than touching it (touching, FreeCAD's cut
        # skipped the transition and left a step behind the seat), along
        # the transition onto the face, which it meets at the face's own
        # height, then out past the tip.
        (x0, y, z0), (x1, _, z1) = profile[0], profile[1]
        assert x0 == x1 == pytest.approx(headstock.face_start_x(y), abs=1e-5)
        assert (z0, z1) == (10.0, -FACE_CUT_SEAT_DROP)
        assert 0.0 < FACE_CUT_SEAT_DROP <= 0.1
        end_x, _, end_z = profile[1 + TRANSITION_CUT_SAMPLES]
        assert end_x == pytest.approx(x0 - headstock.face_transition_length)
        assert end_z == pytest.approx(min(headstock.face_z(end_x), 0.0), abs=1e-5)
        assert all(z <= 1e-9 for _, _, z in profile[1:-1])


def test_a_flat_headstock_is_set_down_below_the_nut_seat() -> None:
    # At 0 degrees the face is cut 4 mm below the glue face behind the
    # nut's seat, eased onto it Stratocaster style, so the 16 mm headstock
    # ends 20 mm down.
    geometry = replace(Prototype001Parameters(), headstock_angle=0.0).build()
    source = FreeCADScriptExporter().render_prototype001(geometry)
    headstock = geometry.headstock

    assert headstock.face_drop == 4.0
    assert "HEADSTOCK_FACE_CUT_PROFILES = [[(-5.0, " in source
    assert min(p.z for p in headstock.bottom_boundary) == -20.0
    # A Stratocaster style cove: the seat's edge falls away, three quarters
    # of the way down midway, and flattens onto the face 12 mm behind it.
    assert headstock.top_z(-5.0, 0.0) == 0.0
    assert headstock.top_z(-5.1, 0.0) < -0.06
    assert headstock.top_z(-11.0, 0.0) == pytest.approx(-3.0)
    assert headstock.top_z(-17.0, 0.0) == pytest.approx(-4.0)
    assert headstock.top_z(-16.9, 0.0) == pytest.approx(-4.0, abs=1e-3)


def test_a_flat_headstock_not_set_down_is_lofted_flush_with_nothing_to_cut() -> None:
    # With no drop the face is the glue face: no allowance to loft proud
    # and no face cut, whose cutter would only touch the loft at z = 0
    # (a boolean FreeCAD fails silently on).
    geometry = replace(
        Prototype001Parameters(), headstock_angle=0.0, headstock_face_drop=0.0
    ).build()
    source = FreeCADScriptExporter().render_prototype001(geometry)

    assert "HEADSTOCK_FACE_CUT_POINTS" not in source
    assert geometry.headstock.is_flat


def test_headstock_loft_rows_keep_their_edge_points_apart() -> None:
    # Regression: the rounded run-in's outermost point used to sit a few
    # hundredths of a millimetre from the row's edge point, leaving a
    # sliver face along the loft that FreeCAD's check(True) reported as
    # self-intersecting at the headstock tip.
    source = FreeCADScriptExporter().render_prototype001(
        Prototype001Parameters().build()
    )

    headstock_rows = [row for row in _neck_section_rows(source) if row[0][0] < -30.0]

    assert headstock_rows
    for row in headstock_rows:
        for edge, inner in ((row[0], row[1]), (row[-1], row[-2])):
            assert math.dist(edge, inner) > 1.0


def test_the_truss_rod_nut_pocket_is_cut_with_short_boxes() -> None:
    # Regression: one 12 mm pocket box left C0 edges on the neck's top
    # that FreeCAD's check(True) reported as GeomAbs_C0.
    source = FreeCADScriptExporter().render_prototype001(
        Prototype001Parameters().build()
    )

    # The 14 mm step (7.5 wide, 10.5 deep) in three boxes, the 32 mm
    # pocket (9 wide, 11 deep) in seven.
    assert f"Part.makeBox(\n        {14.0 / 3!r}, 7.5, 15.5," in source
    assert "for index in range(3)" in source
    assert f"Part.makeBox(\n        {32.0 / 7!r}, 9.0, 16.0," in source
    assert "for index in range(7)" in source
    assert "neck_shape.cut(truss_rod_pocket_shapes_0).removeSplitter()" in source
    assert "neck_shape.cut(truss_rod_pocket_shapes_1).removeSplitter()" in source
    # The adjuster sleeve's bore, routed from the top as a slot, in short
    # boxes too.
    assert "neck_shape.cut(truss_rod_sleeve_shapes).removeSplitter()" in source
    assert "'truss-rod sleeve slot'" in source


def test_the_nut_seat_is_a_strip_along_the_nut_line() -> None:
    # The nut is glued to its seat and to the fretboard's end: the seat is
    # nut_shelf_length (5 mm) behind the nut line, however it leans, and
    # the face starts right behind it.
    parameters = _fanned_seven_string()
    headstock = parameters.build().headstock

    assert headstock.nut_seat_length == 5.0
    assert headstock.nut_lean == pytest.approx(parameters.fret_skew.at(0.0))
    for y in (-20.0, 0.0, 20.0):
        assert headstock.face_start_x(y) == pytest.approx(headstock.nut_lean * y - 5.0)


@pytest.mark.parametrize(
    "parameters",
    [
        Prototype001Parameters(),
        replace(Prototype001Parameters(), locking_nut="r2"),
    ],
    ids=["plain", "locking_nut"],
)
def test_the_loft_top_edge_follows_the_headstock_outline_to_the_nut(
    parameters: Prototype001Parameters,
) -> None:
    """Regression: over the nut's seat and transition the loft's top edge
    was held to the nut's width, so the top beside it sank down the
    rounded run-in in wedges either side of the seat."""
    geometry = parameters.build()
    headstock = geometry.headstock
    source = FreeCADScriptExporter().render_prototype001(geometry)
    reach = headstock.nut_seat_length + headstock.face_transition_length

    rows = [
        row for row in _neck_section_rows(source) if -reach - 8.0 <= row[0][0] < 0.0
    ]
    assert rows
    for row in rows:
        distance = -row[0][0]
        # (The script writes coordinates to 0.1 micron.)
        assert row[0][1] == pytest.approx(
            headstock.plan.edge_y(distance, -1.0), abs=1e-3
        )
        assert row[-1][1] == pytest.approx(
            headstock.plan.edge_y(distance, 1.0), abs=1e-3
        )


def test_a_shaped_tip_is_lofted_past_it_and_cut_back() -> None:
    from cncguitarwizard.cam import neck_plan_polygon

    plain = Prototype001Parameters()
    edges = plain.build().headstock.plan
    bass = tuple((d, edges.half_width_at(d, "bass")) for d in (45.0, 100.0, 150.0))
    treble = tuple((d, edges.half_width_at(d, "treble")) for d in (45.0, 100.0, 150.0))
    geometry = replace(
        plain,
        headstock_bass_edge=bass,
        headstock_treble_edge=treble,
        headstock_tip_points=((15.0, 0.0),),
    ).build()
    source = FreeCADScriptExporter().render_prototype001(geometry)
    rows = _neck_section_rows(source)

    assert "headstock tip cut" in source
    # The loft runs 1 mm past the point, the cut takes it back to it.
    assert min(row[0][0] for row in rows) == pytest.approx(-166.0)
    assert "headstock tip cut" not in FreeCADScriptExporter().render_prototype001(
        plain.build()
    )
    # The neck's CAM outline follows the point too.
    assert min(p.x for p in neck_plan_polygon(geometry)) == pytest.approx(-165.0)


def test_a_shaped_tip_cut_crosses_the_lofts_sides_square() -> None:
    from cncguitarwizard.presets.prototype001 import NECK_TEMPLATES

    # The Gibson tip leaves its corners along the loft's sides: a cut
    # grazing them failed in FreeCAD and left the tip square.
    geometry = replace(Prototype001Parameters(), **NECK_TEMPLATES["gibson"][1]).build()
    plan = geometry.headstock.plan
    source = FreeCADScriptExporter().render_prototype001(geometry)
    (line,) = [
        line for line in source.splitlines() if line.startswith("headstock_tip_corners")
    ]
    corners = [
        tuple(float(value) for value in vector.split(",")[:2])
        for vector in line.split("App.Vector(")[1:]
    ]
    (high_x, _), _, _, (low_x, _), *tip = corners
    past = plan.length + 1.0
    low = plan.envelope_y(past, -1.0) + TIP_CUT_CLEARANCE
    high = plan.envelope_y(past, 1.0) - TIP_CUT_CLEARANCE
    assert (tip[0][0], tip[-1][0]) == (low_x, high_x)
    assert all(low < y < high for _, y in tip)
    # Just past the clearance on either side, and the notch kept.
    assert tip[0][1] < low + 0.5 and tip[-1][1] > high - 0.5
    assert min(x for x, _ in tip) == pytest.approx(-plan.reach, abs=0.01)


def test_a_hooked_drawn_tip_is_lofted_closely_enough_to_follow_it() -> None:
    # A six-in-line reverse whose bass edge turns in sharply over its last
    # 20 mm and whose treble edge crosses the centreline: with sections
    # 11 mm apart at the tip the loft swung out into a curl past it.
    parameters = replace(
        Prototype001Parameters(),
        scale_length=635.0,
        nut_style="zero_fret",
        headstock_style="6_inline_reverse",
        headstock_outline="drawn",
        headstock_bass_edge=(
            (21.5, 31.9), (44.8, 35.6), (64.8, 31.4), (83.5, 29.5),
            (106.8, 32.8), (126.4, 39.7), (145.4, 35.4), (168.7, 35.7),
            (181.6, 36.4), (185.6, 27.5), (198.9, 9.6),
        ),
        headstock_treble_edge=(
            (22.5, 28.5), (45.0, 36.0), (63.8, 31.2), (82.5, 26.5),
            (101.2, 21.7), (120.0, 17.0), (138.8, 12.2), (157.5, 7.4),
            (176.2, 2.7), (198.9, -2.1),
        ),
    )  # fmt: skip
    geometry = parameters.build()
    headstock = geometry.headstock
    assert headstock is not None
    sections = FreeCADScriptExporter._headstock_transition_sections(
        headstock, geometry.neck_surface, parameters.joint_fillet_radius
    )
    tip = [row for row in sections if row[0].x <= -headstock.plan.shoulder_distance]
    assert tip[0][0].x == pytest.approx(-198.9)
    gaps = [b[0].x - a[0].x for a, b in zip(tip, tip[1:])]
    assert max(gaps) <= MAX_HEADSTOCK_SECTION_GAP + 1e-9
    # Every row runs between the drawn edges at its own distance.
    plan = headstock.plan
    for row in tip:
        distance = -row[0].x
        assert row[0].y == pytest.approx(plan.envelope_y(distance, -1.0))
        assert row[-1].y == pytest.approx(plan.envelope_y(distance, 1.0))


def test_the_neck_loft_runs_on_smoothly_past_the_headstock_transition() -> None:
    # Regression: past the nut the transition's top edge was held at the
    # nut's width, 0.2 mm short of the neck's own station 0.03 mm past its
    # last row (a Stratocaster's), and the loft creased the neck's sides.
    from cncguitarwizard.presets.prototype001 import NECK_TEMPLATES

    geometry = replace(
        Prototype001Parameters(), **NECK_TEMPLATES["stratocaster"][1]
    ).build()
    neck = geometry.neck_surface
    assert geometry.headstock is not None
    rows = FreeCADScriptExporter._headstock_transition_sections(
        geometry.headstock, neck, geometry.joint_fillet_radius
    )
    for row in rows:
        if row[0].x > 0.0:
            half = neck._width_at(row[0].x) / 2.0
            assert (row[0].y, row[-1].y) == pytest.approx((-half, half))
    # The neck's own stations pick up again clear of the last row: the
    # loft's next station is at least NECK_SPLICE_GAP past it.
    last = rows[-1][0].x
    source = FreeCADScriptExporter().render_prototype001(geometry)
    (line,) = [
        line
        for line in source.splitlines()
        if line.startswith("NECK_SECTION_POINTS = ")
    ]
    stations = [row[0][0] for row in ast.literal_eval(line.split("=", 1)[1])]
    following = min(x for x in stations if x > last + 1e-6)
    assert following - last >= NECK_SPLICE_GAP


def test_a_round_headstock_end_is_lofted_closely_round() -> None:
    # Regression: a Stratocaster's round end was lofted through two
    # sections 2.5 mm apart, 6 and 32 mm wide: a flat face and a lip, not
    # the curve. Its sections close in where its width changes fast, and
    # its edges run on round the end to 1.2 mm apart.
    from cncguitarwizard.presets.prototype001 import NECK_TEMPLATES

    geometry = replace(
        Prototype001Parameters(), **NECK_TEMPLATES["stratocaster"][1]
    ).build()
    assert geometry.headstock is not None
    plan = geometry.headstock.plan
    assert not plan.pointed and plan.width_at_distance(plan.length) == pytest.approx(
        1.2
    )
    rows = FreeCADScriptExporter._headstock_transition_sections(
        geometry.headstock, geometry.neck_surface, geometry.joint_fillet_radius
    )

    def width(row: tuple[Point3D, ...]) -> float:
        return max(point.y for point in row) - min(point.y for point in row)

    end = [row for row in rows if row[0].x < -150.0]
    for before, after in zip(end, end[1:], strict=False):
        gap = after[0].x - before[0].x
        assert (
            abs(width(after) - width(before)) <= MAX_HEADSTOCK_WIDTH_STEP + 1e-9
            or gap < 2.0 * MIN_SECTION_GAP + 0.1
        )


def test_the_tuner_holes_are_cut_before_the_headstock_face() -> None:
    # Regression: an angled headstock with a pointed volute, faced first,
    # was cut into pieces by its tuner holes in the browser's OpenCascade
    # ("tuner-hole cut produced an invalid shape"); FreeCAD's coped.
    source = FreeCADScriptExporter().render_prototype001(
        replace(Prototype001Parameters(), headstock_pointed_volute=True).build()
    )

    face = source.index("neck_shape.cut(headstock_face_cutter)")
    assert source.index("neck_shape.cut(tuner_cutters)") < face
    assert source.index("neck_shape.cut(tuner_chamfers)") < face
    # A chamfer starts with its hole above the face, so the face cut trims
    # it and no cone ends on the face.
    assert "tuner_chamfer_depth + tuner_overcut,\n            cutter_start," in source


def test_each_family_of_cuts_is_one_boolean_and_the_neck_drawn_once() -> None:
    source = FreeCADScriptExporter().render_prototype001(
        Prototype001Parameters().build()
    )

    # Every tuner hole, then every chamfer (a chamfer cut with its hole
    # can leave no shape: a Fantomen's), every fret slot and every marker
    # cut in one go: each cut runs against the whole neck or board.
    assert source.count("neck_shape.cut(tuner_cutters)") == 1
    assert source.count("neck_shape.cut(tuner_chamfers)") == 1
    assert source.count("fretboard_shape.cut(fret_slot_shapes)") == 1
    assert source.count("fretboard_shape.cut(inlay_marker_shapes)") == 1
    assert ".cut(cutter)" not in source and ".cut(chamfer)" not in source
    # Hidden in FreeCAD's window while it is cut, shown once finished.
    assert "neck_feature = hidden_while_built(document.addObject(" in source
    shown = source.index("for feature in HIDDEN_WHILE_BUILT:")
    assert shown < source.index("document.recompute()", shown)
    assert "if App.GuiUp:" in source


def _assigned(source: str, name: str) -> object:
    """Return the literal a generated script assigns to ``name``."""
    for node in ast.parse(source).body:
        if (
            isinstance(node, ast.Assign)
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id == name
        ):
            return ast.literal_eval(node.value)
    raise AssertionError(f"{name} is not assigned")


def test_the_parameter_table_becomes_a_named_spreadsheet() -> None:
    table = (
        ("group", "name", "value", "unit"),
        ("Scale and frets", "scale_length", "609.6", "mm"),
        ("Scale and frets", "bass_scale_length", "", "mm"),
        ("Neck", "neck_joint", "bolt_on", ""),
    )

    source = FreeCADScriptExporter().render_neck_assembly(
        make_neck_surface(),
        make_fretboard_surface(),
        parameter_table=table,
    )

    assert 'document.addObject(\n    "Spreadsheet::Sheet", "Parameters"\n)' in source
    assert _assigned(source, "PARAMETER_CELLS") == {
        "A1": "'group",
        "B1": "'name",
        "C1": "'value",
        "D1": "'unit",
        "A2": "'Scale and frets",
        "B2": "'scale_length",
        "C2": "609.6",
        "D2": "'mm",
        "A3": "'Scale and frets",
        "B3": "'bass_scale_length",
        "D3": "'mm",
        "A4": "'Neck",
        "B4": "'neck_joint",
        "C4": "'bolt_on",
    }
    # The header and an empty value are not named.
    assert _assigned(source, "PARAMETER_ALIASES") == {
        "C2": "scale_length",
        "C4": "neck_joint",
    }
    # A name FreeCAD refuses is skipped, never failing the build.
    assert "except ValueError:" in source
    sheet = source.index('"Spreadsheet::Sheet"')
    assert sheet < source.index("document.recompute()", sheet)


def test_no_parameter_table_makes_no_spreadsheet() -> None:
    source = FreeCADScriptExporter().render_neck_assembly(
        make_neck_surface(), make_fretboard_surface()
    )

    assert "Spreadsheet::Sheet" not in source


def test_the_spreadsheet_is_made_after_the_neck_is_tilted() -> None:
    # A Tune-o-matic tilts the neck: every object then in the document is
    # turned, and a spreadsheet has no placement to turn.
    parameters = replace(Prototype001Parameters(), body_bridge=TuneOMaticSpec())
    geometry = parameters.build()

    source = FreeCADScriptExporter().render_prototype001(
        geometry, parameter_table=(("group", "name", "value"),)
    )

    assert geometry.neck_tilt[0] > 0.0
    tilt = source.index("for neck_object in document.Objects:")
    assert tilt < source.index('"Spreadsheet::Sheet"')


def test_a_loft_section_never_gives_a_point_twice() -> None:
    # Regression: a locking nut (the Floyd Rose's), a zero fret and a drawn
    # root behind a 10 degree headstock's nut put two of the neck's points
    # on one another in three sections; FreeCAD's polygon dropped one, and
    # the neck's loft stalled for good matching them with the others.
    design = replace(
        Prototype001Parameters(),
        body_bridge=FloydRoseSpec(),
        nut_style="zero_fret",
        headstock_angle=10.0,
        headstock_root_style="drawn",
        headstock_root_flat_points=((-2.0, 0.0), (-2.4, 2.0), (4.4, 23.1)),
        headstock_root_neck_points=((-15.0, 0.0), (-14.0, 23.1)),
    )
    source = FreeCADScriptExporter().render_prototype001(
        design.build(), fcstd_path=Path("/m/P.FCStd"), step_path=Path("/m/P.step")
    )

    for name in ("NECK_SECTION_POINTS", "FRETBOARD_SECTION_POINTS"):
        line = next(line for line in source.splitlines() if line.startswith(name))
        sections = ast.literal_eval(line.split("=", 1)[1].strip())
        assert len({len(section) for section in sections}) == 1
        for section in sections:
            ring = [*section, section[0]]
            for a, b in zip(ring, ring[1:]):
                assert math.dist(a, b) >= LOFT_POINT_GAP * 0.9


def test_a_point_on_top_of_the_one_before_moves_on_a_hair() -> None:
    row = (
        Point3D(0.0, 0.0, 0.0),
        Point3D(0.0, 0.0, 0.0),
        Point3D(0.0, 10.0, 0.0),
        Point3D(5.0, 10.0, 0.0),
    )
    apart = FreeCADScriptExporter._points_apart(row)

    assert apart[0] == row[0] and apart[2:] == row[2:]
    assert (apart[1].x, apart[1].y, apart[1].z) == pytest.approx(
        (0.0, LOFT_POINT_GAP, 0.0)
    )
    assert FreeCADScriptExporter._points_apart(apart) == apart
