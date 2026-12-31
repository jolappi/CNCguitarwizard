"""Instrument styles: a whole instrument to start from in one choice.

Prototype001 has many settings. A style sets the ones that make a
familiar instrument — a body template, a neck template and the settings
that go with them (its pickups, bridge, controls, neck joint, scale,
frets and inlays) — so the web app's *Style* choice, under the
instrument, is the quick way in: choose an instrument and a style,
build, and change what you like from there. Each is a mockup of the
familiar shape, not the maker's own.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Any

from ..geometry.body import (
    FloydRoseSpec,
    HardtailSpec,
    TuneOMaticSpec,
    VintageTremoloSpec,
)
from .body_shapes import YOUR_DESIGN_TEMPLATES
from .prototype001 import (
    BODY_TEMPLATE_VALUES,
    NECK_TEMPLATES,
    Instrument,
    Prototype001Parameters,
)


@dataclass(frozen=True, slots=True)
class InstrumentStyle:
    """A whole instrument's settings, chosen at once.

    Args:
        label: Its name in the web app.
        instruments: The instruments it is offered for
            (``prototype001.INSTRUMENT_OVERRIDES`` keys).
        body: Its body template (a ``YOUR_DESIGN_TEMPLATES`` key); the
            template's own other values (``BODY_TEMPLATE_VALUES``) come
            with it.
        neck: Its neck template (a ``NECK_TEMPLATES`` key), or ``None``
            to keep the instrument's own neck; drawn round six tuners, it
            is set on a six-string instrument only.
        values: Its other ``Prototype001Parameters`` settings.
        machining: Its ``MachiningParameters`` settings (a laminated blank
            under a pitched headstock on a neck run through the body).
    """

    label: str
    instruments: tuple[Instrument, ...]
    body: str
    neck: str | None = None
    values: Mapping[str, Any] = field(default_factory=dict)
    machining: Mapping[str, Any] = field(default_factory=dict)

    def prototype_values(self, instrument: Instrument) -> dict[str, Any]:
        """Return every setting it makes for ``instrument``, over the
        instrument's defaults.

        The body template's shape and its own values, the neck template's
        values, then the style's own; a bridge made for a string count
        (a Floyd Rose) set for the instrument's.
        """
        _, shape = YOUR_DESIGN_TEMPLATES[self.body]
        values: dict[str, Any] = {
            "body_shape": shape,
            **BODY_TEMPLATE_VALUES.get(self.body, {}),
        }
        strings = Prototype001Parameters.for_instrument(instrument).string_count
        # A neck template is drawn round six tuners: a six-string's.
        if self.neck is not None and strings == 6:
            values.update(NECK_TEMPLATES[self.neck][1])
        values.update(self.values)
        bridge = values.get("body_bridge")
        if bridge is not None and getattr(bridge, "string_count", strings) != strings:
            values["body_bridge"] = replace(bridge, string_count=strings)
        return values


GUITAR: tuple[Instrument, ...] = ("electric_guitar",)
"""A six-string guitar: the styles whose neck templates are drawn for six."""

GUITARS: tuple[Instrument, ...] = (
    "electric_guitar",
    "seven_string_guitar",
    "eight_string_guitar",
)
"""Every fretted guitar with a headstock."""

BASSES: tuple[Instrument, ...] = ("bass_guitar", "five_string_bass")
"""Every bass with a headstock."""

FENDER_SCALE = 647.7
"""Fender's scale length, in mm (25.5 in)."""

GIBSON_SCALE = 628.65
"""Gibson's scale length, in mm (24.75 in)."""

TELE_PICKUPS = {
    "body_neck_pickup_offset": 31.4,
    "body_bridge_pickup_offset": 28.6,
    "body_bridge_single_coil_angle": 16.0,
}
"""A Telecaster's pickups where a '52's sit on its body (Wikimedia
Commons, "Fender Telecaster American Vintage 1952 transparent.png", its
outline fitted to the Telecaster template's to within 3 mm): the neck
pickup's centre 31.4 mm behind the heel end, the bridge pickup's 28.6 mm
ahead of the saddle line, slanted 16 degrees, its treble end back."""

STRAT_PICKUPS = {
    "body_neck_pickup_offset": 24.7,
    "body_middle_pickup_offset": 83.8,
    "body_bridge_pickup_offset": 36.9,
    "body_bridge_single_coil_angle": 10.0,
}
"""A Stratocaster's pickups where the user's Stratocaster drawing routes
them (stratbody.dxf, aligned on its neck pocket's end, as the
Stratocaster template is): the neck and middle pickups' centres 24.7 and
83.8 mm behind the heel end, the bridge pickup's 36.9 mm ahead of the
saddle line, slanted 10 degrees."""

GIBSON = {
    "scale_length": GIBSON_SCALE,
    "fret_count": 22,
    # The bridge humbucker's centre 39.6 mm ahead of the saddles, as on
    # a '59 Les Paul and a '61 SG.
    "body_bridge_pickup_offset": 39.6,
    "neck_joint": "set",
    "body_pickups": "HH",
    "body_bridge": TuneOMaticSpec(),
}
"""What a Gibson style shares: its scale, 22 frets, a glued neck, two
humbuckers and a Tune-o-matic."""

RAZORBACK_CHEVRON: tuple[tuple[float, float], ...] = (
    (0.35, 0.22),
    (0.62, 0.0),
    (0.35, -0.22),
    (0.35, -0.12),
    (0.5, 0.0),
    (0.35, 0.12),
)
"""A Razorback's position marker, a chevron pointing toward the body: its
corners as ``inlay_points`` takes them (along the fret space from the nut
side, across as a share of the board's half-width toward the bass edge),
about as large as the photographed ones in the middle of their spaces."""

STYLES: dict[str, InstrumentStyle] = {
    "design_by_jone": InstrumentStyle("Design by Jone", GUITARS, "design_by_jone"),
    "stratocaster": InstrumentStyle(
        "Fender Stratocaster style",
        GUITAR,
        "stratocaster",
        "stratocaster",
        {
            "scale_length": FENDER_SCALE,
            "fret_count": 22,
            "body_pickups": "SSS",
            **STRAT_PICKUPS,
            "body_bridge": VintageTremoloSpec(),
            "body_controls": "pickguard",
            "body_pickguard": True,
            "body_jack": "oval",
            "body_neck_plate": "plate",
            # The heel as deep as the reference neck's (see STRATOCASTER_NECK).
            "heel_thickness": 18.6,
            # Its edges rounded over 7/16 in, as a Stratocaster's usually
            # are; on the back the roundover stops short of the neck plate,
            # 3 mm from the edge as on the original, to blend by hand.
            "body_top_edge_radius": 11.1,
            "body_back_edge_radius": 11.1,
            # Its arm contour and belly cut where the template draws them,
            # as deep as a face can be cut with that roundover running on
            # down from their floor (together to the body's middle): the
            # original's leave 5/8 in of wood at their deepest, 28 mm
            # deep, which only a hand tool takes. The automatic belly cut
            # (Auto belly cut) runs from the bass horn's root back to the
            # waist, not out along the horn.
            "body_arm_contour_depth": 10.9,
            "body_belly_cut_depth": 10.9,
            "body_belly_cut_length": 190.0,
            "inlay_style": "dot",
        },
    ),
    "telecaster": InstrumentStyle(
        "Fender Telecaster style",
        GUITAR,
        "telecaster",
        "telecaster",
        {
            "scale_length": FENDER_SCALE,
            "fret_count": 22,
            **TELE_PICKUPS,
            "body_pickups": "SS",
            "body_bridge": HardtailSpec(),
            "body_controls": "tele",
            "body_jack": "cup",
            "body_neck_plate": "plate",
            "inlay_style": "dot",
        },
    ),
    "les_paul": InstrumentStyle(
        "Gibson Les Paul style",
        GUITAR,
        "les_paul",
        "gibson",
        {
            **GIBSON,
            "body_controls": "gibson_4",
            "body_carved_top": True,
            # A 5/8 in maple cap on the mahogany, its wire channels routed
            # into the mahogany under it (chambers too, with body_chambers).
            "body_cap_thickness": 15.875,
            "body_jack_plate": True,
            "inlay_style": "trapezoid",
        },
    ),
    "sg": InstrumentStyle(
        "Gibson SG style",
        GUITAR,
        "sg",
        "gibson",
        {
            **GIBSON,
            "body_controls": "gibson_4",
            # As on a '61 reissue: the toggle up on the treble horn level
            # with the bridge, the jack in the top beside the lower pots,
            # all of them in the one cavity under one cover.
            "body_shape": replace(
                YOUR_DESIGN_TEMPLATES["sg"][1],
                switch_cavity_offset=204.5,
                switch_cavity_y=114.7,
                switch_cover_offset=204.5,
                switch_cover_y=114.7,
                switch_in_control_cavity=True,
                jack_offset=323.4,
                jack_y=64.7,
            ),
            "body_jack": "top",
            # A '61's small guard on the treble side (or the batwing:
            # body_pickguard_style "sg_batwing").
            "body_pickguard": True,
            "body_pickguard_style": "sg_small",
            # Its bevels at about 25 degrees as on an SG, but where the
            # template's round points leave the edge rounded over: the
            # tail, and on the back the control cavity's lower bout.
            "body_top_bevel_width": 18.0,
            "body_back_bevel_width": 14.0,
            "body_bevel_angle": 25.0,
            # 5 mm: 6 would leave the neck pickup's ring no room beside
            # the cutaways (it keeps to the flat top past a roundover).
            "body_top_edge_radius": 5.0,
            "body_back_edge_radius": 5.0,
            # Its humbuckers in rings, the small guard butting up to them.
            "body_pickup_frame": "ring",
            "inlay_style": "trapezoid",
        },
    ),
    "flying_v": InstrumentStyle(
        "Gibson Flying V style",
        GUITAR,
        "flying_v",
        "flying_v",
        {**GIBSON, "body_controls": "rear_3", "inlay_style": "dot"},
    ),
    "explorer": InstrumentStyle(
        "Gibson Explorer style",
        GUITAR,
        "explorer",
        "explorer",
        {**GIBSON, "body_controls": "rear_3", "inlay_style": "dot"},
    ),
    "jackson_rr": InstrumentStyle(
        "Jackson RR style",
        GUITARS,
        "jackson_rr",
        "jackson",
        machining={"neck_blank": "laminated"},
        values={
            "neck_joint": "neck_through",
            "body_pickups": "HH",
            "body_bridge": FloydRoseSpec(),
            "body_controls": "rear_3",
            # As on a Jackson Rhoads: the toggle among the three pots down
            # the treble wing (sharing their cavity), the jack into the
            # wing's inner edge below them.
            "body_shape": replace(
                YOUR_DESIGN_TEMPLATES["jackson_rr"][1],
                switch_cavity_offset=163.4,
                switch_cavity_y=81.8,
                switch_cover_offset=163.4,
                switch_cover_y=81.8,
                jack_offset=215.0,
                jack_y=83.2,
                jack_direction_degrees=180.0,
            ),
            "inlay_style": "sharktooth",
        },
    ),
    # Not for eight strings: their Floyd Rose reaches past the inner step.
    "alexi_hexed": InstrumentStyle(
        "ESP LTD Alexi Hexed style",
        ("electric_guitar", "seven_string_guitar"),
        "alexi_hexed",
        "alexi",
        {"neck_joint": "neck_through", "inlay_style": "sharktooth"},
        # Its headstock is deeper than the 44 mm body the neck runs
        # through: a block glued under it.
        machining={"neck_blank": "laminated"},
    ),
    "music_man_axis": InstrumentStyle(
        "Music Man Axis style",
        GUITAR,
        "music_man_axis",
        "music_man",
        {
            # As photographed: the volume pot (rear_pots) and the selector
            # toggle side by side on the lower treble bout, in one cavity,
            # the jack in the treble edge aimed at it.
            "body_shape": replace(
                YOUR_DESIGN_TEMPLATES["music_man_axis"][1],
                switch_cavity_offset=149.3,
                switch_cavity_y=120.6,
                switch_cover_offset=149.3,
                switch_cover_y=120.6,
                jack_direction_degrees=226.4,
            ),
            "scale_length": FENDER_SCALE,
            "fret_count": 22,
            "body_pickups": "HH",
            # The humbuckers where the photographed one's sit: the neck
            # pickup's centre 31.4 mm behind the heel end, the bridge
            # pickup's 43.1 mm ahead of the saddles.
            "body_neck_pickup_offset": 31.4,
            "body_bridge_pickup_offset": 43.1,
            "body_bridge": FloydRoseSpec(),
            "body_controls": "volume_1",
            "inlay_style": "dot",
        },
    ),
    "mockingbird": InstrumentStyle(
        "B.C. Rich Mockingbird style",
        GUITAR,
        "mockingbird",
        "mockingbird",
        {
            "neck_joint": "neck_through",
            "body_pickups": "HH",
            "body_bridge": TuneOMaticSpec(),
            # Its bevelled edging along its sides, top and back, its neck
            # end and its tail rounded over (the template's round points).
            "body_top_bevel_width": 12.0,
            "body_back_bevel_width": 12.0,
            "body_bevel_angle": 30.0,
            "body_top_edge_radius": 5.0,
            "body_back_edge_radius": 5.0,
            "inlay_style": "diamond",
        },
    ),
    "razorback": InstrumentStyle(
        "Dean Razorback style",
        GUITAR,
        "razorback",
        "dean_v",
        {
            # As on Dimebag Darrell's: a glued neck, 22 frets on a 24.75 in
            # scale and a 12 in radius, two humbuckers (where the
            # photographed Razorback X's sit: the neck one's centre 29 mm
            # behind the heel end, the bridge one's 40.8 mm ahead of the
            # saddles), a Tune-o-matic (a stop tail standing in for the X's
            # string-through V plate), volume, volume and tone with a
            # toggle, and its V markers drawn as a chevron each.
            "scale_length": GIBSON_SCALE,
            "fret_count": 22,
            "neck_joint": "set",
            "nut_width": 43.0,
            "fretboard_radius": 304.8,
            "body_pickups": "HH",
            "body_neck_pickup_offset": 29.0,
            "body_bridge_pickup_offset": 40.8,
            "body_bridge": TuneOMaticSpec(),
            "body_controls": "rear_3",
            # The jack in the top beyond the pots, as photographed.
            "body_shape": replace(
                YOUR_DESIGN_TEMPLATES["razorback"][1], jack_offset=380.6, jack_y=123.8
            ),
            "body_jack": "top",
            # Made neck-through, its back ramps to the body over 30 mm, not
            # 40: the bass shoulder meets the neck 93 mm ahead of the heel
            # end, which leaves the longer ramp no room past the 12th fret.
            "neck_through_heel_ramp": 30.0,
            "inlay_style": "custom",
            "inlay_points": RAZORBACK_CHEVRON,
        },
    ),
    "fantomen": InstrumentStyle(
        "Hagström Fantomen style",
        GUITAR,
        "fantomen",
        "fantomen",
        {
            # As the original: a glued mahogany neck, 22 frets on a
            # 25.5 in scale and a 15 in radius, a 1 1/4 in body, two
            # humbuckers (the neck one's centre 31.7 mm behind the heel
            # end, the bridge one's 37.5 mm ahead of the saddles), a
            # Tune-o-matic, two volumes and two tones with a toggle, and
            # block markers.
            "scale_length": FENDER_SCALE,
            "fret_count": 22,
            "neck_joint": "set",
            "nut_width": 43.0,
            "fretboard_radius": 381.0,
            "body_thickness": 35.0,
            "body_pickups": "HH",
            "body_neck_pickup_offset": 31.7,
            "body_bridge_pickup_offset": 37.5,
            "body_bridge": TuneOMaticSpec(),
            "body_controls": "gibson_4",
            "body_jack": "side",
            "inlay_style": "block",
        },
    ),
    "snakebyte": InstrumentStyle(
        "ESP Snakebyte style",
        GUITAR,
        "snakebyte",
        "snakebyte",
        {
            # As the user's drawing of one: a glued neck, 22 frets on a
            # 24.75 in scale, two humbuckers (the neck one's centre
            # 27.2 mm behind the heel end, the bridge one's 39.2 mm ahead
            # of the saddles), a Tune-o-matic, a volume and a tone with
            # their toggle. A snake at the 12th fret alone, this project's
            # own (the world serpent), not the original's.
            **GIBSON,
            "nut_width": 42.9,
            "body_neck_pickup_offset": 27.2,
            "body_bridge_pickup_offset": 39.2,
            "body_controls": "rear_2",
            "body_shape": replace(
                YOUR_DESIGN_TEMPLATES["snakebyte"][1],
                switch_cavity_offset=204.6,
                switch_cavity_y=103.6,
                switch_cover_offset=204.6,
                switch_cover_y=103.6,
                switch_in_control_cavity=True,
            ),
            "inlay_style": "viking",
            "inlay_vikings": ("jormungandr",),
            "inlay_single_marker_frets": (),
            "inlay_double_marker_frets": (12,),
        },
    ),
    "jazz_bass": InstrumentStyle(
        "Fender Jazz Bass style",
        BASSES,
        "jazz_bass",
        values={
            "body_pickups": "JJ",
            "body_controls": "jazz_bass",
            "body_pickguard": True,
            "body_neck_plate": "plate",
            "inlay_style": "dot",
        },
    ),
}
"""Every style, in the order the web app offers them."""
