"""Tests for the settings that must be more than 0 (``setting_limits``):
each stops the design from building at 0, and no other setting does."""

import typing
from collections.abc import Iterator, Mapping
from dataclasses import MISSING, fields, replace
from functools import cache
from pathlib import Path
from typing import Any

import pytest

from cncguitarwizard.backends.freecad import FreeCADScriptExporter
from cncguitarwizard.cam.parameters import MachiningParameters
from cncguitarwizard.exceptions import CNCGuitarWizardError
from cncguitarwizard.geometry.body import SingleStringBridgeSpec
from cncguitarwizard.presets import Prototype001Parameters
from cncguitarwizard.presets.body_shapes import YOUR_DESIGN_TEMPLATES
from cncguitarwizard.presets.prototype001 import (
    BODY_TEMPLATE_VALUES,
    INSTRUMENT_OVERRIDES,
)
from cncguitarwizard.setting_conditions import ABOVE_ZERO, APPLIES_WHEN, NOT_EMPTY
from cncguitarwizard.setting_limits import MORE_THAN_0
from cncguitarwizard.webapp import _form_type, parameter_schema, style_design

DEFAULTS = Prototype001Parameters()
HINTS = typing.get_type_hints(Prototype001Parameters)
NUMBERS = ("float", "int", "optional_float")
BODIES: tuple[dict[str, Any], ...] = (
    {},
    {"body_shape": YOUR_DESIGN_TEMPLATES["stratocaster"][1]},
    {
        "body_shape": YOUR_DESIGN_TEMPLATES["alexi_hexed"][1],
        **BODY_TEMPLATE_VALUES["alexi_hexed"],
    },
)
"""The instruments a setting is tried on, the next where the last does not
build with what the setting needs."""

NEEDS: dict[str, Mapping[str, Any]] = {
    "headless_length": INSTRUMENT_OVERRIDES["headless_guitar"],
    "locking_nut_screw_depth": {"locking_nut": "r2"},
    "locking_nut_screw_diameter": {"locking_nut": "r2"},
}
"""What a setting needs to count beside its conditions (which leave open
what depends on more than they name)."""

NOT_BY_THIS_RULE = {
    # Places and gaps, 0 one like any other: it does not suit the design
    # tried, but may another.
    "body_neck_pickup_offset",
    "body_pickguard_margin",
    "headstock_engraving_x",
    "spring_cavity_tail_offset",
    "switch_cavity_offset",
    "switch_cavity_y",
    "switch_cover_offset",
    "switch_cover_y",
    # Rules of their own in the page (LEAST and POSITIVE_WHILE_ON).
    "neck_profile_exponent",
    "headstock_pointed_volute_depth",
}
"""Settings 0 may stop the design with that the page takes 0 for, or
refuses by another rule."""

DESIGN = [name for name in HINTS if _form_type(HINTS[name]) in NUMBERS]


def variants() -> Iterator[tuple[str, type[Any], str]]:
    """Yield every bridge's and body shape's own number settings."""
    for field in ("body_bridge", "body_shape"):
        for cls in typing.get_args(HINTS[field]) or (HINTS[field],):
            hints = typing.get_type_hints(cls)
            for own in fields(cls):
                if own.init and _form_type(hints[own.name]) in NUMBERS:
                    yield field, cls, own.name


VARIANTS = list(variants())


@cache
def _script(values: tuple[tuple[str, Any], ...]) -> str:
    geometry = replace(DEFAULTS, **dict(values)).build()
    return FreeCADScriptExporter().render_prototype001(
        geometry, fcstd_path=Path("/m/P.FCStd"), step_path=Path("/m/P.step")
    )


def builds(values: dict[str, Any]) -> bool:
    """Return whether the design builds, to its FreeCAD model's script."""
    try:
        _script(tuple(values.items()))
    except CNCGuitarWizardError:
        return False
    return True


def where_it_counts(name: str) -> dict[str, Any]:
    """Return a design that builds and that setting ``name`` changes."""
    meeting = {ABOVE_ZERO: 12.0, NOT_EMPTY: "AB"}
    condition = APPLIES_WHEN.get(name, ({},))[0]
    needs = {o: meeting.get(str(v[0]), v[0]) for o, v in condition.items()}
    for body in BODIES:
        values = {**body, **needs, **NEEDS.get(name, {})}
        if builds(values):
            return values
    raise AssertionError(f"no design to try {name} on")


@pytest.mark.parametrize("name", DESIGN)
def test_a_design_setting_is_named_when_0_stops_the_design(name: str) -> None:
    zero = 0 if HINTS[name] is int else 0.0
    built = builds({**where_it_counts(name), name: zero})

    if name in NOT_BY_THIS_RULE:
        assert name not in MORE_THAN_0
    else:
        assert built == (name not in MORE_THAN_0)


@pytest.mark.parametrize(("field", "cls", "name"), VARIANTS)
def test_a_bridges_setting_is_named_when_0_stops_the_design(
    field: str, cls: type[Any], name: str
) -> None:
    whole: dict[str, Any] = {}
    if cls is SingleStringBridgeSpec:  # A bass's, of four strings.
        whole = {"string_count": 6, "string_spacing": 10.5, "unit_width": 10.0}
    assert builds({field: cls(**whole)})
    try:
        built = builds({field: cls(**{**whole, name: 0})})
    except CNCGuitarWizardError:
        built = False

    if name in NOT_BY_THIS_RULE:
        assert name not in MORE_THAN_0
    else:
        assert built == (name not in MORE_THAN_0)


def test_only_a_designs_own_number_settings_are_named() -> None:
    own = {name for _, _, name in VARIANTS}
    machining = {field.name for field in fields(MachiningParameters)}

    assert MORE_THAN_0 <= set(DESIGN) | own
    assert not MORE_THAN_0 & machining


def test_no_default_style_or_template_has_one_at_0() -> None:
    # The page would put it back to its default as the design is loaded.
    def check(values: dict[str, Any]) -> None:
        for name, value in values.items():
            if isinstance(value, dict):
                check(value)
            elif name in MORE_THAN_0 and value is not None:
                assert value > 0, name

    for cls in (Prototype001Parameters, *(cls for _, cls, _ in VARIANTS)):
        check({f.name: f.default for f in fields(cls) if f.default is not MISSING})
    for overrides in (*INSTRUMENT_OVERRIDES.values(), *BODY_TEMPLATE_VALUES.values()):
        check(dict(overrides))
    schema = parameter_schema()
    for template in schema["neck_templates"].values():
        check(template["values"])
    for key, style in schema["styles"].items():
        for instrument in style["instruments"]:
            check(style_design(instrument, key)["prototype"])


def test_the_page_refuses_them_at_0_and_takes_them_empty() -> None:
    script = Path(__file__).resolve().parent.parent / "site" / "app.js"
    rule = "value !== null && value <= 0 && schema.more_than_0.includes(name)"

    assert rule in script.read_text(encoding="utf-8")
    assert parameter_schema()["more_than_0"] == sorted(MORE_THAN_0)
