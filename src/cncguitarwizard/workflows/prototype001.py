"""Build all current Prototype001 FreeCAD deliverables."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from pathlib import Path

from ..backends.freecad import (
    MEASURE_SCRIPT_NAME,
    FreeCADScriptExporter,
    export_script_name,
    read_measured,
    render_format_export,
    render_model_measure,
)
from ..cam import (
    BodyMachiningPlan,
    CoverMachiningPlan,
    FretboardMachiningParameters,
    FretboardMachiningPlan,
    GCodeWriter,
    InlayMachiningPlan,
    MachiningParameters,
    NeckMachiningParameters,
    NeckMachiningPlan,
    NutJigMachiningPlan,
    air_fed,
    combined_setup,
    fitted_to_machine,
    machine_ways,
    nut_jig_tool,
    plan_body_machining,
    plan_cover_machining,
    plan_fretboard_machining,
    plan_inlay_machining,
    plan_neck_machining,
    plan_nut_jig_machining,
    program_stem,
    render_setup_svg,
    setup_runs,
    turned_point,
)
from ..geometry.body import body_part
from ..presets import Prototype001Geometry, Prototype001Parameters
from ..render.dxf import render_covers_dxf, render_plan_dxf, render_template_dxfs
from ..version import PROJECT_MARK, PROJECT_NAME, __version__
from .exceptions import BuildWorkflowError, FreeCADExecutionError
from .model_check import measured_model, model_check
from .parameter_sheet import REVIEW_REQUIRED, ParameterSheet, parameter_sheet

PART_ORDER = (
    "Body",
    "Wing bass",
    "Wing treble",
    "Neck",
    "Fretboard",
    "Inlays",
    "Nut jig",
    "Covers",
)
"""The parts in the order they are made (an unknown part goes last)."""

FIT_CHECK_GRID = (10.0, 5.0)
"""How coarsely the neck's back is sampled (mm along and across) to check
how the neck fits the machine: its programs reach exactly as far, planned
some 20 times faster than at the build's own grid."""


def _part_rank(part: str) -> int:
    """Return where ``part`` comes in ``PART_ORDER``."""
    return PART_ORDER.index(part) if part in PART_ORDER else len(PART_ORDER)


@dataclass(frozen=True, slots=True)
class Prototype001BuildResult:
    """List the files created by one Prototype001 build."""

    output_directory: Path
    macro_path: Path
    python_path: Path
    fcstd_path: Path
    step_path: Path
    report_path: Path
    freecad_log_path: Path
    parameter_sheet_path: Path
    gcode_paths: tuple[Path, ...] = ()
    toolpath_preview_paths: tuple[Path, ...] = ()
    dxf_paths: tuple[Path, ...] = ()
    model_check_status: str | None = None
    """The FreeCAD model's check (``build.json``'s ``model_check``):
    ``READY FOR HUMAN REVIEW`` or ``REVIEW REQUIRED``; ``None`` when
    FreeCAD was not run."""


class Prototype001Build:
    """A Prototype001 build split into stages a user interface can step through.

    ``build_prototype001`` runs every stage in one call. The browser front
    end instead calls ``advance()`` once per stage so it can repaint a
    progress bar in between — Pyodide runs Python on the page's own
    thread, so a single long call would freeze the page. With the
    machine's travel set, once it has checked how every part fits
    (``checked_fit``), before the neck's slow back is planned, it can ask
    what to do with the parts too big for the machine (``misfits``) and
    ``leave_out`` their programs.

    Args:
        output_directory: Directory receiving all build artifacts.
        parameters: Optional parameter overrides for Prototype001.
        run_freecad: Execute FreeCAD and create `.FCStd` and `.step`.
        freecad_command: Optional explicit FreeCAD command-line executable.
        machining: Optional tool and feed overrides for the body G-code.
        neck_machining: Optional tool, blank and surfacing overrides for
            the neck G-code.
        fretboard_machining: Optional tool and blank overrides for the
            fretboard G-code.
        name: What the model's own files are named for, the guitar's name
            made safe for a file name.
    """

    def __init__(
        self,
        output_directory: Path,
        parameters: Prototype001Parameters | None = None,
        *,
        run_freecad: bool = True,
        freecad_command: Path | None = None,
        machining: MachiningParameters | None = None,
        neck_machining: NeckMachiningParameters | None = None,
        fretboard_machining: FretboardMachiningParameters | None = None,
        name: str = "Prototype001",
    ) -> None:
        self.parameters = parameters or Prototype001Parameters()
        self.machining = machining or MachiningParameters()
        self.neck_machining = neck_machining or NeckMachiningParameters()
        self.fretboard_machining = fretboard_machining or FretboardMachiningParameters()
        self.run_freecad = run_freecad
        self.freecad_command = freecad_command
        self.name = name
        self.destination = output_directory.expanduser().resolve()
        self.geometry: Prototype001Geometry | None = None
        self._plans: list[
            tuple[
                str,
                BodyMachiningPlan
                | NeckMachiningPlan
                | FretboardMachiningPlan
                | InlayMachiningPlan
                | CoverMachiningPlan
                | NutJigMachiningPlan,
            ]
        ] = []
        self._gcode_paths: list[Path] = []
        self._preview_paths: list[Path] = []
        self._dxf_paths: list[Path] = []
        self._gcode_report: dict[str, object] = {}
        self._stock_report: dict[str, dict[str, object]] = {}
        self._report: dict[str, object] = {}
        self._macro_path = self.destination / f"{name}.FCMacro"
        self._python_path = self.destination / f"{name}_freecad.py"
        self._fcstd_path = self.destination / f"{name}.FCStd"
        self._step_path = self.destination / f"{name}.step"
        self._report_path = self.destination / "build.json"
        self._freecad_log_path = self.destination / "freecad.log"
        self._parameter_sheet_path = self.destination / f"{name}_parameters.csv"
        self._check_script_path = self.destination / MEASURE_SCRIPT_NAME
        self._check_log_path = self.destination / "freecad_check.log"
        self._sheet: ParameterSheet | None = None
        self._freecad_executable: Path | None = None
        self._model_check_status: str | None = None
        self._stages: list[tuple[str, Callable[[], None]]] = [
            ("Building the geometry", self._build_geometry),
            ("Planning the body toolpaths", self._plan_body),
            ("Planning the fretboard toolpaths", self._plan_fretboard),
            ("Planning the cover plates", self._plan_covers),
            # With the machine's travel set, how every part fits is known
            # before the neck's slow back is planned: the moment to ask.
            *(
                [("Checking what fits the machine", self._check_fit)]
                if self.machining.machine_x_travel is not None
                or self.machining.machine_y_travel is not None
                else []
            ),
            ("Planning the neck toolpaths", self._plan_neck),
            ("Writing G-code and toolpath previews", self._write_gcode),
            ("Writing the DXF outlines", self._write_dxf),
            ("Writing the FreeCAD script and report", self._write_script_and_report),
        ]
        if run_freecad:
            self._stages.append(("Running FreeCAD", self._run_freecad))
            self._stages.append(("Checking the FreeCAD model", self._check_model))
        self._completed = 0
        self._left_out: frozenset[str] = frozenset()
        # The neck planned coarsely to check how it fits.
        self._fit_plans: dict[str, NeckMachiningPlan] = {}

    @property
    def labels(self) -> tuple[str, ...]:
        """Return every stage's label in running order."""
        return tuple(label for label, _ in self._stages)

    @property
    def completed(self) -> int:
        """Return how many stages have run."""
        return self._completed

    @property
    def done(self) -> bool:
        """Return whether every stage has run."""
        return self._completed >= len(self._stages)

    @property
    def checked_fit(self) -> bool:
        """Return whether the stage just run checked how the parts fit the
        machine (only with its travel set): the moment to ask about those
        too big (``misfits``), before the neck's slow back is planned and
        any program written."""
        return self._completed > 0 and (
            self._stages[self._completed - 1][1] == self._check_fit
        )

    def misfits(self) -> dict[str, tuple[float, float]]:
        """Return the parts planned or checked so far too big for the machine.

        Too big the way ``machine_blank_axis`` lays them, for the
        machine's travel (none when it is not set).

        Returns:
            Each such part's name and the travel it needs lying sideways,
            in mm.
        """
        setups = {
            **{part: plan.setups for part, plan in self._fit_plans.items()},
            **{part: plan.setups for part, plan in self._plans},
        }
        found: dict[str, tuple[float, float]] = {}
        for part in sorted(setups, key=_part_rank):
            ways = machine_ways(setups[part], self.machining)
            if ways.fit(self.machining.machine_blank_axis) is False:
                found[part] = ways.needs
        return found

    def leave_out(self, parts: Iterable[str]) -> None:
        """Write no programs for ``parts`` (the 3D model and drawings keep
        them); the report marks each one's blank ``left_out``.

        Args:
            parts: The parts' names, as ``misfits`` gives them.
        """
        self._left_out = frozenset(parts)

    def advance(self) -> bool:
        """Run the next stage; return ``True`` while stages remain afterwards."""
        if self.done:
            return False
        _, stage = self._stages[self._completed]
        stage()
        self._completed += 1
        return not self.done

    @property
    def result(self) -> Prototype001BuildResult:
        """Return the finished build's artifact paths."""
        if not self.done:
            raise BuildWorkflowError("The build has not finished yet.")
        return Prototype001BuildResult(
            self.destination,
            self._macro_path,
            self._python_path,
            self._fcstd_path,
            self._step_path,
            self._report_path,
            self._freecad_log_path,
            self._parameter_sheet_path,
            gcode_paths=tuple(self._gcode_paths),
            toolpath_preview_paths=tuple(self._preview_paths),
            dxf_paths=tuple(self._dxf_paths),
            model_check_status=self._model_check_status,
        )

    # -- stages -----------------------------------------------------------

    def _build_geometry(self) -> None:
        self.geometry = self.parameters.build()
        self.destination.mkdir(parents=True, exist_ok=True)

    def _plan_body(self) -> None:
        assert self.geometry is not None
        through = self.geometry.neck_through
        if through is None:
            self._plans.append(
                ("Body", plan_body_machining(self.geometry.body, self.machining))
            )
            return
        # A neck-through body: each wing from its own blank (the block is
        # cut with the neck).
        for wing in through.wings:
            ys = [point.y for point in wing.outline]
            self._plans.append(
                (
                    wing.name.replace("_", " "),
                    plan_body_machining(
                        body_part(self.geometry.body, wing),
                        self.machining,
                        prefix=wing.name,
                        pin_axis_y=round((min(ys) + max(ys)) / 2.0, 1),
                    ),
                )
            )

    def _plan_neck(self) -> None:
        # Left out (too big for the machine), its programs are not written:
        # the check's coarse plan gives its blank for the report.
        plan = self._fit_plans.get("Neck")
        if plan is None or "Neck" not in self._left_out:
            plan = self._neck_plan(coarse=False)
        self._plans.append(("Neck", plan))

    def _check_fit(self) -> None:
        # The neck's programs reach as far planned coarsely (FIT_CHECK_GRID);
        # every other part is planned already.
        self._fit_plans["Neck"] = self._neck_plan(coarse=True)

    def _neck_plan(self, *, coarse: bool) -> NeckMachiningPlan:
        assert self.geometry is not None
        # The machining form's cutters cut it; its neck_blank picks a
        # laminated or scarf blank, its neck_back_cut the ball nose alone
        # for the back.
        neck = self.neck_machining.with_form_settings(self.machining)
        if self.machining.neck_blank != "solid":
            neck = replace(neck, blank=self.machining.neck_blank)
        if self.machining.neck_back_cut == "ball":
            neck = replace(neck, back_cut="ball")
        # A one-piece neck's board is cut into it, as the fretboard's would
        # be.
        board = self.fretboard_machining.with_form_settings(self.machining)
        if coarse:
            along, across = FIT_CHECK_GRID
            neck = replace(neck, grid_spacing_x=along, grid_spacing_y=across)
            board = replace(board, grid_spacing_x=along, grid_spacing_y=across)
        # A neck-through block's features are the body's.
        return plan_neck_machining(self.geometry, neck, self.machining, board)

    def _plan_fretboard(self) -> None:
        assert self.geometry is not None
        # The machining form's cutters cut it: the flat end mill, the ball
        # nose, the fret-slot and inlay cutters.
        fretboard = self.fretboard_machining.with_form_settings(self.machining)
        # A one-piece neck's board is the neck's (Neck_fretboard_...).
        if not self.geometry.fretboard_one_piece:
            self._plans.append(
                ("Fretboard", plan_fretboard_machining(self.geometry, fretboard))
            )
        # The marker pieces, cut from sheet to fit the pockets (none for dots).
        inlays = plan_inlay_machining(self.geometry.inlay_layout, fretboard)
        if inlays is not None:
            self._plans.append(("Inlays", inlays))
        # The nut-slot jig, cut from sheet with the fret-slot cutter's kind.
        jig = plan_nut_jig_machining(
            self.geometry.nut_jig,
            nut_jig_tool(fretboard.slot, self.machining.nut_jig_tool_diameter),
        )
        if jig is not None:
            self._plans.append(("Nut jig", jig))

    def _plan_covers(self) -> None:
        assert self.geometry is not None
        plan = plan_cover_machining(self.geometry.covers, self.machining)
        if plan is not None:
            self._plans.append(("Covers", plan))

    def _write_gcode(self) -> None:
        assert self.geometry is not None
        body = self.geometry.body
        writer = GCodeWriter.for_parameters(self.machining)
        # In the order the parts are made, however they were planned.
        for part, plan in sorted(self._plans, key=lambda item: _part_rank(item[0])):
            # Each part's programs are listed, and numbered, in the order
            # they are run (``plan.setups``), all turned a quarter when the
            # part only fits the machine along Y; with combine_programs,
            # those run one after another with the same tool and fixture as
            # one, previewed on the first one's outline.
            fit = fitted_to_machine(plan.setups, plan.preview_outlines, self.machining)
            programs = list(zip(fit.setups, fit.outlines, strict=True))
            # A part left out (too big for the machine) has no programs.
            if part in self._left_out:
                programs = []
            elif self.machining.combine_programs:
                programs = [
                    (
                        combined_setup([fit.setups[index] for index in run]),
                        fit.outlines[run[0]],
                    )
                    for run in setup_runs(fit.setups, self.machining)
                ]
            for step, (planned, outline) in enumerate(programs, start=1):
                # Its stretches through air at the air feed, if one is set.
                setup = air_fed(planned, self.machining)
                # Each file named for its program and its tool
                # (Body_top_6mm_flathead.nc), its plot the same.
                stem = program_stem(setup, self.machining)
                gcode_path = self.destination / f"{stem}{writer.extension}"
                gcode_path.write_text(
                    writer.render(setup, self.machining), encoding="utf-8"
                )
                self._gcode_paths.append(gcode_path)
                preview_path = self.destination / f"{stem}.svg"
                tool = setup.tool or self.machining
                preview_path.write_text(
                    render_setup_svg(setup, outline, tool.tool_diameter),
                    encoding="utf-8",
                )
                self._preview_paths.append(preview_path)
                self._gcode_report[setup.name] = {
                    "part": part,
                    "step": step,
                    "file": gcode_path.name,
                    "preview": preview_path.name,
                    # A V-bit by its angle: its diameter is its groove's.
                    "tool": (
                        f"{tool.engraving_tool_angle:g} degree V-bit"
                        if tool.tool_tip == "vee"
                        else f"{tool.tool_diameter:g} mm {tool.tool_tip}"
                    ),
                    "operations": [path.name for path in setup.toolpaths],
                    "cutting_length_mm": round(setup.cutting_length(), 1),
                    "estimated_minutes": round(
                        setup.estimated_minutes(self.machining), 1
                    ),
                    "notes": list(setup.notes),
                }
            origin_x, origin_y = plan.origin_x, plan.origin_y
            self._stock_report[part] = {
                "length_mm": round(plan.stock_length, 1),
                "width_mm": round(plan.stock_width, 1),
                "thickness_mm": plan.stock_thickness,
                "work_origin_model_xy": [
                    round(plan.origin_x, 2),
                    round(plan.origin_y, 2),
                ],
                "index_pins_model_xy": [
                    [round(x, 2), round(y, 2)] for x, y in plan.index_pin_positions
                ],
                "index_pins_machine_xy": [
                    [
                        round(value, 2)
                        for value in turned_point(x - origin_x, y - origin_y, fit.angle)
                    ]
                    for x, y in plan.index_pin_positions
                ],
                # Along the machine's Y, or diagonally, when only that way
                # fits its travel (or machine_blank_axis says so).
                "machine_turned": fit.turned,
                "machine_angle_deg": fit.angle,
                "machine_span_mm": [round(fit.span[0], 1), round(fit.span[1], 1)],
                "fits_machine": fit.fits,
                "left_out": part in self._left_out,
                # Which ways it fits, whichever way it lies: the summary's
                # advice.
                "machine_ways": {
                    "needs_mm": [round(value, 1) for value in fit.ways.needs],
                    "sideways": fit.ways.sideways,
                    "lengthways": fit.ways.lengthways,
                    "diagonal_deg": fit.ways.diagonal,
                },
            }
            least = (
                plan.least_stock
                if isinstance(
                    plan, BodyMachiningPlan | NeckMachiningPlan | FretboardMachiningPlan
                )
                else None
            )
            if least is not None:
                # Without waste for clamps: what the cuts and dowels need.
                self._stock_report[part]["least_mm"] = [
                    round(least.length),
                    round(least.width),
                ]
            if part == "Body" and body.cap_thickness:
                # Glued up from two blanks as long and wide as the whole.
                self._stock_report[part]["separate_top"] = {
                    "core_thickness_mm": round(body.core_thickness, 3),
                    "top_thickness_mm": round(body.cap_thickness, 3),
                }
            if isinstance(plan, NeckMachiningPlan):
                # The same blank laminated: the neck's own plank with a block
                # glued under the headstock end (none needed when flat).
                block = plan.headstock_block
                scarf = plan.scarf
                self._stock_report[part]["blank"] = (
                    "scarf"
                    if scarf is not None
                    else "laminated"
                    if plan.headstock_setups
                    else "solid"
                )
                # A scarf blank: one plank sawn across and glued up, its
                # cut sheet in Neck_index_pins' notes.
                self._stock_report[part]["scarf"] = (
                    None
                    if scarf is None
                    else {
                        "angle_deg": scarf.angle_degrees,
                        "plank_thickness_mm": scarf.plank,
                        "headstock_piece_thickness_mm": scarf.piece_thickness,
                        "riser_mm": scarf.riser,
                        "break_from_nut_mm": round(-scarf.break_x, 1),
                        "joint_from_nut_mm": round(scarf.slope_top_x, 1),
                    }
                )
                self._stock_report[part]["laminated"] = {
                    "plank_thickness_mm": plan.plank_thickness,
                    "headstock_block_mm": None
                    if block is None
                    else {
                        "length": block.length,
                        "width": block.width,
                        "thickness": block.thickness,
                        "from_nut": -block.start_x,
                    },
                }
            if isinstance(plan, FretboardMachiningPlan) and plan.carrier:
                # A bought blank glued on a carrier that takes the pins.
                carrier = plan.carrier
                self._stock_report[part]["carrier"] = {
                    "length_mm": round(carrier.length, 1),
                    "width_mm": round(carrier.width, 1),
                    "thickness_mm": carrier.thickness,
                    "past_nut_end_mm": round(carrier.nut_overhang, 1),
                    "past_far_end_mm": round(carrier.end_overhang, 1),
                }

    def _write_dxf(self) -> None:
        """Write the plan, the sheet plates and the templates as DXF."""
        assert self.geometry is not None
        plan_path = self.destination / f"{self.name}_plan.dxf"
        plan_path.write_text(render_plan_dxf(self.geometry), encoding="utf-8")
        self._dxf_paths.append(plan_path)
        covers = render_covers_dxf(self.geometry.covers)
        if covers is not None:
            covers_path = self.destination / f"{self.name}_covers.dxf"
            covers_path.write_text(covers, encoding="utf-8")
            self._dxf_paths.append(covers_path)
        for stem, template in render_template_dxfs(self.geometry).items():
            template_path = self.destination / f"{stem}.dxf"
            template_path.write_text(template, encoding="utf-8")
            self._dxf_paths.append(template_path)

    def _write_script_and_report(self) -> None:
        assert self.geometry is not None
        sheet = self._sheet = parameter_sheet(self.parameters, self.geometry)
        self._parameter_sheet_path.write_text(sheet.as_csv(), encoding="utf-8")
        exporter = FreeCADScriptExporter()
        source = exporter.render_prototype001(
            self.geometry,
            fcstd_path=self._fcstd_path,
            step_path=self._step_path,
            # An epoxy tray modelled as the main cutter routes it.
            tray_tool_radius=self.machining.tool_radius,
            parameter_table=sheet.as_table(),
        )
        exporter.write_script(self._macro_path, source)
        exporter.write_script(self._python_path, source)
        self._report = {
            "project": PROJECT_NAME,
            "mark": PROJECT_MARK,
            "version": __version__,
            "model": self.name,
            "status": "freecad_pending" if self.run_freecad else "scripts_only",
            "generated_utc": datetime.now(UTC).isoformat(),
            "parameters": asdict(self.parameters),
            "script_sha256": hashlib.sha256(source.encode("utf-8")).hexdigest(),
            "generated_files": {
                "freecad_macro": self._macro_path.name,
                "freecad_python": self._python_path.name,
                "dxf": [path.name for path in self._dxf_paths],
                "parameter_sheet": self._parameter_sheet_path.name,
            },
            "freecad_targets": {
                "document": self._fcstd_path.name,
                "step": self._step_path.name,
            },
            "freecad_log": self._freecad_log_path.name,
            "machining": asdict(self.machining),
            "gcode": self._gcode_report,
            "stock": self._stock_report,
            "truss_rod": self._truss_rod_report(),
            "parameter_sheet": sheet.as_dict(),
        }
        _write_report(self._report_path, self._report)

    def _truss_rod_report(self) -> dict[str, float | None]:
        """Return the rod the neck is routed for and the longest it takes."""
        assert self.geometry is not None
        fit = self.parameters.truss_rod_fit(self.geometry.neck_outline)
        return {
            "rod_length_mm": fit.rod_length,
            "route_length_mm": round(fit.route_length, 1),
            "longest_fitting_mm": round(fit.longest, 1),
            "recommended_stock_mm": fit.recommended,
        }

    def _run_freecad(self) -> None:
        try:
            executable = self.freecad_command or _find_freecad_command()
            self._fcstd_path.unlink(missing_ok=True)
            self._step_path.unlink(missing_ok=True)
            _execute_freecad(
                executable,
                self._python_path,
                (self._fcstd_path, self._step_path),
                self._freecad_log_path,
            )
        except FreeCADExecutionError as error:
            self._report["status"] = "failed"
            self._report["error"] = str(error)
            _write_report(self._report_path, self._report)
            raise
        self._freecad_executable = executable
        self._report["status"] = "complete"
        _write_report(self._report_path, self._report)

    def _check_model(self) -> None:
        """Measure the finished model in FreeCAD and check it (``model_check``).

        A check that cannot be made (FreeCAD fails on the measuring
        script, or prints nothing that reads) leaves the model built and
        its check ``REVIEW_REQUIRED``, the reason in ``build.json``.
        """
        assert self._sheet is not None and self._freecad_executable is not None
        source = render_model_measure(self._fcstd_path.name, self._step_path.name)
        self._check_script_path.write_text(source, encoding="utf-8")
        files = {
            "script": self._check_script_path.name,
            "log": self._check_log_path.name,
        }
        try:
            stdout = _execute_freecad(
                self._freecad_executable,
                self._check_script_path,
                (),
                self._check_log_path,
            )
            found = read_measured(stdout)
            if found is None:
                raise FreeCADExecutionError("FreeCAD printed no measurements.")
            check = model_check(measured_model(found), self.parameters, self._sheet)
        except FreeCADExecutionError as error:
            self._model_check_status = REVIEW_REQUIRED
            self._report["model_check"] = {
                "status": REVIEW_REQUIRED,
                "error": str(error),
                **files,
            }
        else:
            self._model_check_status = check.status
            self._report["model_check"] = {**check.as_dict(), **files}
        _write_report(self._report_path, self._report)


def build_prototype001(
    output_directory: Path,
    parameters: Prototype001Parameters | None = None,
    *,
    run_freecad: bool = True,
    freecad_command: Path | None = None,
    machining: MachiningParameters | None = None,
    neck_machining: NeckMachiningParameters | None = None,
    fretboard_machining: FretboardMachiningParameters | None = None,
) -> Prototype001BuildResult:
    """Generate scripts, FreeCAD models, G-code, and a traceable JSON report.

    Runs every stage of a ``Prototype001Build`` and returns the paths of
    every generated or FreeCAD-targeted artifact; see the class for the
    arguments.
    """
    build = Prototype001Build(
        output_directory,
        parameters,
        run_freecad=run_freecad,
        freecad_command=freecad_command,
        machining=machining,
        neck_machining=neck_machining,
        fretboard_machining=fretboard_machining,
    )
    while build.advance():
        pass
    return build.result


def export_prototype001_formats(
    output_directory: Path,
    formats: Sequence[str],
    *,
    freecad_command: Path | None = None,
) -> tuple[Path, ...]:
    """Export a finished build's model to other 3D formats, on its own.

    Writes the format export script (``backends.freecad.formats``) into
    the build's folder and runs it in FreeCAD on the ``Prototype001.FCStd``
    there: each solid part, and the whole model, a file in each format,
    beside it. Nothing is built again.

    Args:
        output_directory: A finished build's folder, its model made.
        formats: ``EXPORT_FORMATS`` keys.
        freecad_command: The FreeCAD command-line executable, else found
            as for a build.

    Returns:
        The files written, in the order FreeCAD wrote them.

    Raises:
        FreeCADExecutionError: Without the model (no build, or one made
            with scripts only), or when FreeCAD fails or writes nothing.
        FreeCADBackendError: For no format or an unknown one.
    """
    source = render_format_export(formats)
    fcstd_path = output_directory / "Prototype001.FCStd"
    if not fcstd_path.is_file():
        raise FreeCADExecutionError(
            f"{fcstd_path} was not found: build the model with FreeCAD first."
        )
    script_path = output_directory / export_script_name(formats)
    script_path.write_text(source, encoding="utf-8")
    executable = freecad_command or _find_freecad_command()
    # Every whole model's file at least; each part's is listed as written.
    expected = [output_directory / f"Prototype001.{name}" for name in formats]
    for path in expected:
        path.unlink(missing_ok=True)
    stdout = _execute_freecad(
        executable,
        script_path,
        expected,
        output_directory / "freecad_export.log",
    )
    return tuple(
        output_directory / line.removeprefix("WROTE ").strip()
        for line in stdout.splitlines()
        if line.startswith("WROTE ")
    )


def _write_report(path: Path, report: Mapping[str, object]) -> None:
    """Write the current build state as formatted JSON."""
    path.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _find_freecad_command() -> Path:
    """Return an available FreeCAD command-line executable."""
    configured = os.environ.get("FREECAD_CMD")
    if configured:
        executable = Path(configured).expanduser()
        if executable.is_file():
            return executable
        raise FreeCADExecutionError(
            f"FREECAD_CMD does not point to a file: {executable}"
        )

    for command_name in ("freecadcmd", "FreeCADCmd"):
        discovered = shutil.which(command_name)
        if discovered is not None:
            return Path(discovered)

    macos_command = Path("/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd")
    if macos_command.is_file():
        return macos_command

    raise FreeCADExecutionError(
        "FreeCAD command-line tool was not found. Install FreeCAD, set "
        "FREECAD_CMD, pass --freecad-command, or use --scripts-only."
    )


def _execute_freecad(
    executable: Path,
    script_path: Path,
    expected: Sequence[Path],
    log_path: Path,
) -> str:
    """Run FreeCAD on a script and return what it printed, every
    ``expected`` file made."""
    command = [str(executable), str(script_path)]
    try:
        completed = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
        )
    except OSError as error:
        log_path.write_text(
            f"Command: {' '.join(command)}\nLaunch error: {error}\n",
            encoding="utf-8",
        )
        raise FreeCADExecutionError(
            f"FreeCAD could not be launched: {error}"
        ) from error

    log_path.write_text(
        (
            f"Command: {' '.join(command)}\n"
            f"Exit code: {completed.returncode}\n\n"
            f"STDOUT\n{completed.stdout}\n\n"
            f"STDERR\n{completed.stderr}\n"
        ),
        encoding="utf-8",
    )
    if completed.returncode != 0:
        details = (completed.stderr or completed.stdout).strip()
        raise FreeCADExecutionError(
            f"FreeCAD exited with code {completed.returncode}: {details}"
        )

    missing = [path.name for path in expected if not path.is_file()]
    if missing:
        raise FreeCADExecutionError(
            "FreeCAD finished without creating: " + ", ".join(missing)
        )
    return completed.stdout
