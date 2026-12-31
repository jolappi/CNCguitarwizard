"""The settings that must be more than 0, for the web app to refuse 0 (and
less) as it is entered.

At 0 each of ``MORE_THAN_0`` stops the design from building (a neck of no
width, a hole of no diameter), so the web app could draw none of it. A
setting that may well be 0 is not here: one that is off at 0 (a binding's
width, a volute's depth), an angle, and a place, 0 being a place like any
other (``headstock_engraving_x``). ``tests/test_setting_limits.py`` tries
every number setting at 0 and holds the names to what it finds.
"""

from __future__ import annotations

MORE_THAN_0: frozenset[str] = frozenset(
    # The strings, the neck, the fretboard and the headstock.
    """
    string_count scale_length fret_count frets_per_octave bass_scale_length
    fretboard_radius fretboard_thickness fretboard_scallop_depth inlay_depth
    inlay_dot_diameter inlay_block_length_fraction nut_width
    final_fret_width neck_through_width neck_through_heel_ramp
    first_fret_thickness twelfth_fret_thickness truss_rod_rod_length
    truss_rod_length truss_rod_width truss_rod_depth truss_rod_step_width
    truss_rod_step_depth truss_rod_pocket_width truss_rod_pocket_depth
    truss_rod_cover_length truss_rod_cover_width truss_rod_key_hole_diameter
    truss_rod_low_profile_width truss_rod_low_profile_depth
    neck_carbon_rod_width neck_carbon_rod_depth neck_carbon_rod_length
    neck_carbon_rod_offset nut_string_spacing nut_shelf_length nut_thickness
    nut_slot_depth nut_jig_thickness nut_jig_height heel_width
    heel_mounting_length heel_length heel_thickness heel_root_length
    headstock_length headstock_root_length headstock_shoulder_width
    headstock_tip_width headstock_thickness tuner_hole_diameter
    headstock_engraving_height tuner_inline_first_distance
    tuner_inline_spacing tuner_edge_offset tuner_post_diameter
    headstock_volute_length headstock_volute_peak_fraction
    headstock_pointed_volute_length profile_sample_count segments_per_region
    bridge_string_spacing zero_fret_gap fret_slot_width fret_slot_depth
    locking_nut_screw_diameter locking_nut_screw_depth headless_length
    """.split()
    # The body.
    + """
    body_thickness body_neck_pocket_depth body_pickup_route_depth
    body_pickup_screw_recess_diameter body_heel_relief_depth
    body_heel_relief_reach body_rear_cavity_top_wall body_cover_recess_depth
    body_pickguard_thickness body_pickup_frame_thickness
    body_neck_pickup_ring_width body_carve_depth
    body_carve_rim body_top_step_height body_engraving_depth
    body_engraving_spacing body_battery_count body_battery_cavity_length
    body_battery_cavity_width body_battery_cavity_depth
    body_battery_cover_margin body_strap_width body_strap_guide_gap
    body_strap_guide_thickness body_strap_guide_screw_diameter
    body_strap_guide_screw_depth body_switch_shaft_hole_diameter
    body_pot_shaft_hole_diameter body_jack_diameter body_jack_depth
    body_jack_plate_thickness body_neck_bolt_spacing_x
    body_neck_bolt_spacing_y body_neck_bolt_end_wall
    body_neck_ferrule_diameter body_neck_ferrule_depth
    body_neck_bolt_hole_diameter body_neck_bolt_edge_wall
    body_neck_plate_length body_neck_plate_width body_neck_plate_hole_inset
    body_neck_plate_clip
    """.split()
    # The bridges' own and a drawn body's.
    + """
    baseplate_depth baseplate_length baseplate_width block_cavity_length
    block_cavity_top_wood block_pocket_depth block_pocket_length
    block_route_depth block_route_lead block_route_length block_route_width
    claw_screw_depth claw_screw_diameter claw_screw_height
    claw_screw_spacing corner_radius cover_depth cover_margin
    fine_tuner_depth fine_tuner_width front_reach length lions_claw_depth
    lions_claw_groove_width lions_claw_length pivot_hole_depth
    pivot_hole_diameter pivot_stud_spacing plate_lead plate_length
    plate_width post_hole_depth post_hole_diameter post_spacing
    recess_bass_half_width recess_full_width_length recess_length
    recess_treble_half_width recess_width screw_count screw_hole_depth
    screw_hole_diameter screw_inset screw_spacing side_margin
    spring_cavity_depth spring_cavity_length spring_cavity_width
    string_count string_hole_diameter string_spacing stud_hole_depth
    stud_hole_diameter stud_shelf_depth stud_shelf_length stud_spacing
    stud_to_front_wall switch_cavity_diameter switch_cover_diameter
    unit_length unit_width
    """.split()
)
"""The names, a bridge's or body shape's own settings by theirs alone."""
