"""Tests for the web app's build and local server (``tools/``): a new
build must reach the browser, not a cached copy of the last."""

import importlib.util
import re
import struct
import threading
import urllib.request
from functools import partial
from http.server import ThreadingHTTPServer
from itertools import batched
from pathlib import Path
from types import ModuleType
from xml.etree import ElementTree

import pytest

from cncguitarwizard.geometry.neck.side_profile import MIN_PROFILE_EXPONENT
from cncguitarwizard.presets.styles import STYLES
from cncguitarwizard.render.preview3d import DETAILS

ROOT = Path(__file__).resolve().parent.parent


def tool(name: str) -> ModuleType:
    """Load ``tools/<name>.py`` (a script, not a package module)."""
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PAGE = '<head><meta name="cgw-page" content=""></head><body>{}</body>'


def test_the_page_is_stamped_with_a_hash_of_itself() -> None:
    stamped_page = tool("build_site").stamped_page

    text, stamp = stamped_page(PAGE.format("one"))
    assert f'content="{stamp}"' in text and len(stamp) == 12
    # Stamped again it is the same page; changed, it gets a new stamp.
    assert stamped_page(text) == (text, stamp)
    assert stamped_page(PAGE.format("two"))[1] != stamp
    with pytest.raises(SystemExit, match="cgw-page"):
        stamped_page("<head></head>")


def test_the_site_page_carries_its_stamp_and_checks_it() -> None:
    page = (ROOT / "site" / "index.html").read_text(encoding="utf-8")

    assert tool("build_site").PAGE_STAMP.search(page)
    # The loader reads the manifest past every cache and compares stamps.
    assert 'fetch("wheel.json?t=" + Date.now()' in page
    assert "manifest.page !== stamp" in page


def test_the_local_server_asks_for_every_file_to_be_checked_again(
    tmp_path: Path,
) -> None:
    (tmp_path / "index.html").write_text("<p>hello</p>", encoding="utf-8")
    handler = partial(tool("serve_site").FreshHandler, directory=str(tmp_path))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            url = f"http://127.0.0.1:{server.server_address[1]}/index.html"
            with urllib.request.urlopen(url) as response:
                assert response.headers["Cache-Control"] == "no-cache"
                assert response.read() == b"<p>hello</p>"
        finally:
            server.shutdown()


def test_the_page_offers_a_style_and_an_easy_mode() -> None:
    page = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")

    # A style under the instrument, a picture each, loaded as a design.
    assert '<div id="style" role="group"' in page
    # An instrument with no styles (a headless one) shows no empty row.
    assert ".instrument:has(> #style):not([hidden]) { display: block; }" in page
    assert "`styles/${instrument}_${key}.svg?v=" in script
    assert "style_design(*json.loads(style_args))" in script
    # Easy mode hides the settings form, the editors' and the link to them,
    # and is kept in the browser.
    assert 'id="easy-mode"' in page
    assert (
        "body.easy .aside-form, body.easy .editor-settings, "
        "body.easy #jump .jump-settings { display: none; }"
    ) in page
    assert '"cncguitarwizard.easyMode"' in script
    # With the scale length under the style, a copy of the form's field.
    assert 'id="easy-options"' in page
    assert '"easy-options": ["scale_length"]' in script
    # And a Neck-through tick, with what such a neck cannot keep.
    assert 'id="easy-neck-through"' in page
    assert "neck_through_changes(json.loads(easy_values))" in script


def test_the_site_has_a_picture_of_every_style_offered(tmp_path: Path) -> None:
    folder = tmp_path / "styles"
    folder.mkdir()
    (folder / "gone.svg").write_text("a style no longer offered", encoding="utf-8")

    tool("build_site").draw_styles(folder)

    assert {path.stem for path in folder.iterdir()} == {
        f"{instrument}_{key}"
        for key, style in STYLES.items()
        for instrument in style.instruments
    }
    for path in folder.iterdir():
        ElementTree.parse(path)
        picture = path.read_text(encoding="utf-8")
        # The front as it is seen: nothing from the back or inside the wood.
        assert "stroke-dasharray" not in picture and "<title>" not in picture
        assert 'fill="#3b2a1a"' in picture, "the fretboard"


def test_the_results_fit_a_phone_screen() -> None:
    page = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")

    # A file's links wrap and its name breaks after an underscore, so
    # Simulate stays in view in the results, which clip what runs past.
    narrow = page[page.index("@media (max-width: 900px)") :]
    assert "#files td.links { white-space: normal; }" in narrow
    assert "#files details.file-part > table { display: block; overflow-x: auto; }" in (
        narrow
    )
    assert 'name.replaceAll("_", "_<wbr>")' in script


def test_the_editor_draws_an_automatic_contour_as_it_is_cut() -> None:
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")

    assert "this.openPath(data.line || openCatmullRom(line.points, 8))" in script


def test_a_body_template_leaves_an_optional_value_empty_not_null() -> None:
    # Start from writes each of the template's shape fields into the form;
    # one it leaves out (jack_inset None) was written as the text "null",
    # which no field reads ("Not a number"), so no other body could load.
    import typing

    from cncguitarwizard.presets.body_shapes import (
        YOUR_DESIGN_TEMPLATES,
        YourDesignShape,
    )
    from cncguitarwizard.webapp import _form_type

    hints = typing.get_type_hints(YourDesignShape)
    assert _form_type(hints["jack_inset"]) == "optional_float"
    assert any(shape.jack_inset is None for _, shape in YOUR_DESIGN_TEMPLATES.values())
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")
    assert (
        'else if (type === "optional_float" && value === null) input.value = "";'
        in script
    )


def test_the_credit_links_to_ls_guitars() -> None:
    page = (ROOT / "site" / "index.html").read_text(encoding="utf-8")

    # In the header and the footer, at the right host over https.
    assert page.count('href="https://jounilappi.hopto.org/lsguitars/"') == 2
    assert "jouni.lappi.hopto.org" not in page


def test_the_footer_ends_with_the_thanks_in_small_print() -> None:
    page = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    footer = page[page.index("<footer>") : page.index("</footer>")]

    # The last thing in the footer, small.
    last = footer.rstrip().rsplit("\n", 1)[-1].strip()
    assert last.startswith('<small class="thanks">Special thanks to Kai Rankio')
    assert "Claude and GPT for providing the code" in last
    assert "footer .thanks { flex-basis: 100%; font-size: 11px; }" in page


def test_the_app_layout_is_tried_beside_the_classic_page() -> None:
    page = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    layout = (ROOT / "site" / "desktop.js").read_text(encoding="utf-8")
    build = (ROOT / "tools" / "build_site.py").read_text(encoding="utf-8")

    # Laid over the page once app.js runs, versioned with it.
    assert '"desktop.js?v=" + version' in page
    assert (
        '"desktop.js"' in build
        and "digest.update((SITE / script).read_bytes())" in build
    )
    # A new visitor gets the application like UI: only "classic", asked or
    # kept, chooses the Classic UI, and its View menu goes there.
    assert '(asked || stored(LAYOUT) || "desktop") === "classic"' in layout
    assert '"Classic UI"' in layout and '"Application like UI"' in layout
    # app.js shows the page what it scrolls to is on.
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")
    assert "window.cncgwLayout?.reveal(element)" in script


def test_the_app_ui_finds_a_setting_from_anywhere_with_its_pages() -> None:
    layout = (ROOT / "site" / "desktop.js").read_text(encoding="utf-8")

    # In the menu bar, "/" going to it before app.js sends it to the form.
    assert 'findBox.placeholder = "Find a setting… (/)"' in layout
    assert "bar.append(spacer, findBox, barBuild)" in layout
    assert "event.stopImmediatePropagation();" in layout
    # A setting's control set right there, and links to its pages.
    assert "setControlValue(original" in layout
    assert '"body-editor-options": ["body", "Design › Body"]' in layout
    assert "`Settings › ${group.dataset.title}`" in layout


def test_the_app_ui_has_pages_for_the_neck_and_the_fretboard() -> None:
    layout = (ROOT / "site" / "desktop.js").read_text(encoding="utf-8")

    assert '{ id: "neck", title: "Neck", parts: ["#desk-neck"] }' in layout
    assert '{ id: "fretboard", title: "Fretboard", parts: ["#desk-fretboard"] }' in (
        layout
    )
    # Their drawings from Python, their settings copies of the form's.
    assert "from cncguitarwizard.webapp import part_views" in layout
    assert "EDITOR_FIELDS[`${id}-page-options`]" in layout
    # The truss rod's route under the neck, its adjuster's sizes beside it.
    assert 'data-view="truss_rod"' in layout
    neck_fields = layout.split("const PART_FIELDS = {")[1].split("fretboard: [")[0]
    for name in ("sleeve_length", "sleeve_diameter", "nut_length", "nut_diameter"):
        assert f'"truss_rod_{name}"' in neck_fields


def test_choosing_the_vintage_truss_rod_sets_what_it_needs() -> None:
    # Regression: choosing truss_rod_install "back" with a spoke wheel on
    # (or an angled headstock) left a design that did not build.
    from dataclasses import replace

    from cncguitarwizard.presets import Prototype001Parameters

    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")
    start = script.index("const VINTAGE_ROD = {")
    table = script[start : script.index("};", start)]
    given = dict(
        re.findall(r'^  (\w+): \[\(value\) => [^,]+, "?(\w+)"?\],$', table, re.M)
    )

    assert given == {
        "truss_rod_spoke_wheel": "auto",
        "truss_rod_profile": "standard",
        "headstock_angle": "0",
    }
    # They are what the vintage rod needs: the guitar builds with them,
    # adjusted at the heel or, a 1970s bullet rod, at the headstock; a
    # one-piece neck's rod is one, chosen or not.
    for adjustment in ("heel", "headstock"):
        replace(
            Prototype001Parameters(),
            truss_rod_install="back",
            truss_rod_adjustment=adjustment,
            truss_rod_spoke_wheel="auto",
            truss_rod_profile="standard",
            headstock_angle=0.0,
        ).build()
    assert (
        'const fromBack = install.value === "back" || Boolean(onePiece?.checked);'
        in script
    )
    # The last choice wins either way.
    assert 'name === "fretboard_one_piece") && fromBack' in script
    assert 'setControlValue(install, "top");' in script
    assert "setControlValue(onePiece, false);" in script


def test_the_neck_page_holds_the_truss_rod_settings() -> None:
    layout = (ROOT / "site" / "desktop.js").read_text(encoding="utf-8")
    neck = layout[layout.index("    neck: [") : layout.index("    fretboard: [")]

    for name in (
        "truss_rod_install",
        "truss_rod_profile",
        "truss_rod_rod_length",
        "truss_rod_adjustment",
        "truss_rod_spoke_wheel",
    ):
        assert f'"{name}"' in neck
    # A one-piece neck's fretboard, which lays the rod in from the back, on
    # the neck's page and the fretboard's.
    fretboard = layout[
        layout.index("    fretboard: [") : layout.index(
            "  };", layout.index("    fretboard: [")
        )
    ]
    assert '"fretboard_one_piece"' in neck and '"fretboard_one_piece"' in fretboard
    # Where it is adjusted stays on the headstock's page as well.
    assert (
        'SHARED_WITH_PAGES = new Set(["neck_joint", "truss_rod_adjustment", '
        '"truss_rod_spoke_wheel"])' in layout
    )
    assert ".filter((name) => !SHARED_WITH_PAGES.has(name))" in layout


def test_every_cutter_has_its_size_and_depth_on_a_page() -> None:
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")
    layout = (ROOT / "site" / "desktop.js").read_text(encoding="utf-8")

    # A page of its own (Build > Cutters and depths), a section a cutter.
    assert '{ id: "cutters", title: "Cutters", parts: ["#desk-cutters"] }' in layout
    assert '{ label: "Cutters and depths", run: () => showPage("cutters")' in layout
    cutters = layout[layout.index("  const CUTTERS = [") :]
    cutters = cutters[: cutters.index("\n  ];")]
    for name in (
        "tool_diameter",
        "step_down",
        "neck_step_down",
        "ball_tool_diameter",
        "ball_step_down",
        "small_hole_tool_diameter",
        "small_hole_step_down",
        "fret_slot_tool_diameter",
        "inlay_tool_diameter",
        "carve_flat_step_down",
        "relief_step_down",
        "feed_rate",
        "neck_feed_rate",
        "fretboard_feed_rate",
        "plunge_rate",
        "neck_plunge_rate",
        "fretboard_plunge_rate",
    ):
        assert f'"{name}=' in cutters or f"`{name}=" in cutters, name
    assert (
        "EDITOR_FIELDS[`cutters-${key}-options`] = "
        "names.map((name) => `machining.${name}`);" in layout
    )
    # Copies of machining settings, with labels of their own; a cutter the
    # design has no use for hidden.
    assert 'entry.startsWith("machining.") ? ["machining", entry.slice(10)]' in script
    assert "label.textContent = ownLabel || fieldLabel(name);" in script
    assert 'section.className = "cutter hides-when-empty";' in layout
    assert "if (part) part.hidden = !shown;" in script
    # What each comes to: 0 is half the diameter.
    assert (
        "const pass = (depth, diameter) => (depth > 0 ? depth : diameter / 2);"
        in layout
    )


def test_nothing_is_worked_out_while_a_value_is_typed() -> None:
    # A phone lagged at every digit: the editors and drawings were worked
    # out again at each keystroke (a copy's even sent a change each time).
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")
    layout = (ROOT / "site" / "desktop.js").read_text(encoding="utf-8")

    assert "function setControlValue(control, value, settled = true) {" in script
    assert (
        'if (settled) control.dispatchEvent(new Event("change", { bubbles: true }));'
        in script
    )
    forwarded = (
        'setControlValue(original, copy.tagName === "SELECT" ? copy.value : '
        'readValue(copy), event.type === "change");'
    )
    assert forwarded in script and forwarded in layout
    # Every handler of the form's input events: its line, or its body.
    handlers = []
    for part in script.split('form.addEventListener("input", ')[1:]:
        line = part[: part.index("\n")]
        handlers.append(part[: part.index("\n});")] if line.endswith("{") else line)
    assert handlers
    for handler in handlers:
        assert "scheduleRefresh" not in handler, handler[:80]
    assert 'form.addEventListener("input", () => drawPartsSoon());' not in layout
    assert 'form.addEventListener("change", () => drawPartsSoon());' in layout


def test_an_editor_out_of_sight_is_worked_out_only_once_shown() -> None:
    # A phone froze for seconds at each change on any page: every editor,
    # its page behind another, was worked out again and drawn unseen.
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")

    assert "function outOfSight(editor) {" in script
    for editor in ("bodyEditor", "headstockEditor", "heelEditor", "inlayEditor"):
        body = script.split(f"const {editor} = {{", 1)[1]
        refresh = body[body.index("  async refresh() {") :]
        assert "outOfSight(this)) return;" in refresh[: refresh.index("\n    let")]
    # Drawn when shown again: showPage fires a resize.
    assert (
        "for (const editor of [bodyEditor, headstockEditor, heelEditor, "
        "inlayEditor, quickModel]) {\n    if (editor.stale) editor.scheduleRefresh();"
    ) in script


def test_a_drag_in_an_editor_reaches_the_quick_model_and_the_resets() -> None:
    # An outline's point dragged in the body editor writes its value with no
    # change event of the form's: the quick 3D model was left as it was, and
    # Reset Body did not count it.
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")
    layout = (ROOT / "site" / "desktop.js").read_text(encoding="utf-8")

    history = script[script.index("const undoHistory = {") :]
    update = history[history.index("  update() {") : history.index("\n};")]
    changed = '"cgw-design-changed"'
    assert f"document.dispatchEvent(new CustomEvent({changed}));" in update
    assert f"document.addEventListener({changed}, redrawQuickModel);" in script
    assert f"document.addEventListener({changed}, syncResetsSoon);" in layout


def test_a_page_left_open_finds_a_newer_version() -> None:
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")
    layout = (ROOT / "site" / "desktop.js").read_text(encoding="utf-8")
    page = (ROOT / "site" / "index.html").read_text(encoding="utf-8")

    # The manifest read afresh, now and then and when looked at again.
    assert "const UPDATE_CHECK_MINUTES = 10;" in script
    assert 'fetch("wheel.json?t=" + Date.now(), { cache: "no-store" })' in script
    assert "latest.build !== runningManifest.build || latest.page" in script
    assert 'if (document.visibilityState === "visible") checkForUpdate();' in script
    # The button hidden until then; the update keeps the design and loads
    # the page past any cache.
    assert (
        '<button id="update-latest" class="update-latest" type="button" hidden' in page
    )
    assert "autosave();\n  // At a URL of its own" in script
    assert 'url.searchParams.set("page", updateButton.dataset.latestPage' in script
    # Not data-page: the app layout's own attribute, which hides a part.
    assert "dataset.page" not in script
    assert 'statusBar.append(where, status, byId("update-latest")' in layout
    assert (
        'label: "Update to the latest version", run: () => checkForUpdate(true)'
        in layout
    )


def test_the_headstock_editor_names_its_sides() -> None:
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")
    page = (ROOT / "site" / "index.html").read_text(encoding="utf-8")

    assert "const y = this.sign(side) * (half + 6);" in script
    assert "label.textContent = `${side} side`;" in script
    # Turned back to read where the drawing is turned over.
    assert '...(layout.mirrored ? { transform: "scale(1,-1)" } : {}),' in script
    assert "#headstock-editor .side-label {" in page


def test_a_design_can_be_saved_as_another() -> None:
    page = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")
    layout = (ROOT / "site" / "desktop.js").read_text(encoding="utf-8")

    assert 'id="save-design-as"' in page
    assert 'saveDesignAsButton.addEventListener("click", saveDesignAs);' in script
    assert "(event.shiftKey ? saveDesignAs : saveDesign)();" in script
    assert 'label: "Save design as…", key: "⇧S"' in layout
    # The browser's own dialog where there is one, called off quietly; else
    # the page's, where Enter saves: Cancel is no submit button.
    assert "await window.showSaveFilePicker({" in script
    assert 'if (error.name === "AbortError") return null;' in script
    dialog = page[page.index('<dialog id="save-as-dialog"') :]
    dialog = dialog[: dialog.index("</dialog>")]
    assert '<button type="button" class="secondary">Cancel</button>' in dialog
    # The guitar takes the name, for Save design to go on with.
    assert "guitarName.value = design.name;" in script


def test_the_fretboard_page_saves_the_radius_alone() -> None:
    layout = (ROOT / "site" / "desktop.js").read_text(encoding="utf-8")

    assert 'radiusOnly.textContent = "Radius only (NC)";' in layout
    # What cuts it is chosen beside it, on the fretboard's page.
    assert '"fretboard_radius", "machining.fretboard_radius_tool",' in layout
    assert 'radiusOnly.addEventListener("click", () => saveRadiusOnly());' in layout
    assert "json.dumps(fretboard_radius_program(json.loads(radius_json)))" in layout


def test_every_design_page_has_a_reset_of_its_own() -> None:
    layout = (ROOT / "site" / "desktop.js").read_text(encoding="utf-8")

    for page in ("design", "body", "neck", "headstock", "fretboard", "inlays"):
        assert f'["{page}", ' in layout[layout.index("const resetButtons") :]
    # As a group's Reset does: asking first, a variant's kind first.
    assert "await askConfirm(`Put ${which} of ${title} ${back}`)" in layout
    assert 'byId("reset").textContent = "Reset everything";' in layout
    # A page's machining setting (the fretboard's cutter) goes back too.
    assert "const [set, name] = fieldOfEntry(entry);" in layout


def test_a_tip_a_day_in_the_footer_or_the_status_bar() -> None:
    page = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")
    layout = (ROOT / "site" / "desktop.js").read_text(encoding="utf-8")

    tips = script[
        script.index("const TIPS = [") : script.index("];", script.index("const TIPS"))
    ]
    # One sentence each, the builder's own among them.
    lines = re.findall(r'^  "(.*)",$', tips, re.MULTILINE)
    assert len(lines) >= 20 and all(line.endswith((".", "?")) for line in lines)
    assert "always use 24 V: two V23GA batteries in series." in tips
    assert "Oil your strings, at least where they cross the nut and the bridge." in tips
    # The same all day: picked by the date, not at random.
    assert "TIPS[(day * 7919) % TIPS.length]" in script
    # In the footer, before the thanks; the app layout's status bar.
    assert (
        '<span id="tip-of-the-day" class="tip" hidden></span>\n  <small class="thanks">'
        in page
    )
    assert (
        'statusBar.append(where, status, byId("update-latest"), '
        'byId("tip-of-the-day"), progressBox);' in layout
    )


def stl_triangles(data: bytes) -> int:
    """Return how many triangles an STL file holds, checking it is whole."""
    if data.startswith(b"solid") and b"facet" in data[:400]:
        text = data.decode("ascii")
        assert text.rstrip().splitlines()[-1].startswith("endsolid")
        return text.count("endfacet")
    count = int.from_bytes(data[80:84], "little")
    assert len(data) == 84 + 50 * count
    return count


def stl_extent(data: bytes) -> list[tuple[float, float]]:
    """Return a binary STL's extent along X, Y and Z, each (lowest, highest)."""
    corners = [
        corner
        for triangle in range(stl_triangles(data))
        # Each triangle: its normal, its three corners, two spare bytes.
        for corner in batched(struct.unpack_from("<9f", data, 96 + 50 * triangle), 3)
    ]
    return [
        (
            min(corner[axis] for corner in corners),
            max(corner[axis] for corner in corners),
        )
        for axis in range(3)
    ]


def test_the_bonus_offers_its_files_with_english_names() -> None:
    page = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    layout = (ROOT / "site" / "desktop.js").read_text(encoding="utf-8")
    bonus = ROOT / "site" / "bonus"

    # Every file there is offered, and every link finds its file.
    links = re.findall(r'href="bonus/([^"]+)"', page)
    files = sorted(path.name for path in bonus.iterdir())
    assert sorted(links) == files
    # The dust shoe's three parts, the hose leaving forward or sideways,
    # for a 3 mm brush or a 6 mm one.
    for part in ("collar", "housing", "brush_sleeve"):
        for way in (
            "hose_forward",
            "hose_sideways",
            "hose_forward_6mm_brush",
            "hose_sideways_6mm_brush",
        ):
            stl = bonus / f"dust_shoe_{part}_{way}.stl"
            assert stl_triangles(stl.read_bytes()) > 1000
    # The source in English too: its parts and messages.
    source = (bonus / "dust_shoe_makita_rt0702c_ttc_h40.scad").read_text("utf-8")
    assert 'part = "assembly"; // [assembly, collar, housing, sleeve]' in source
    for finnish in ("kaulus", "kotelo", "holkki", "kokoonpano", "sisaan"):
        assert finnish not in source and finnish not in " ".join(files)
    # In the application like UI, a page of its own under its own menu.
    assert '{ id: "bonus", title: "Bonus", parts: ["#bonus"] }' in layout
    assert '["Bonus", () => [' in layout
    assert '<a href="#bonus">Bonus</a>' in page


@pytest.mark.parametrize("narrow", ["hose_forward", "hose_sideways"])
def test_the_dust_shoe_for_a_6mm_brush_leaves_the_frame_its_room(
    narrow: str,
) -> None:
    bonus = ROOT / "site" / "bonus"

    def extent(part: str, way: str) -> list[tuple[float, float]]:
        return stl_extent((bonus / f"dust_shoe_{part}_{way}.stl").read_bytes())

    wide = f"{narrow}_6mm_brush"
    # The sleeve's lip 3 mm wider all round for the wider groove, but its
    # back (-Y, toward the machine's frame) where the 3 mm brush's is...
    sleeve, wide_sleeve = extent("brush_sleeve", narrow), extent("brush_sleeve", wide)
    assert wide_sleeve[0][1] - sleeve[0][1] == pytest.approx(3.0, abs=0.05)
    assert wide_sleeve[1][0] == pytest.approx(sleeve[1][0], abs=0.01)
    # ... the collar's and the housing's back 3 mm closer in (the housing
    # printed upside down, its back at +Y).
    collar, wide_collar = extent("collar", narrow), extent("collar", wide)
    assert wide_collar[1][0] == pytest.approx(collar[1][0] + 3.0, abs=0.01)
    housing, wide_housing = extent("housing", narrow), extent("housing", wide)
    assert wide_housing[1][1] == pytest.approx(housing[1][1] - 3.0, abs=0.01)


def test_dark_mode_is_the_default_set_before_the_page_paints_never_printed() -> None:
    page = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    layout = (ROOT / "site" / "desktop.js").read_text(encoding="utf-8")

    # Set in the head, before the styles, from what this browser kept.
    assert page.index('localStorage.getItem("cgw-theme")') < page.index("<style>")
    # Dark unless light is chosen.
    assert 'if (theme !== "light") document.documentElement' in page
    # The dark colours are the tokens', on screen only.
    assert '@media screen {\n    :root[data-theme="dark"] {' in page
    assert "--panel: #27231f;" in page and "color-scheme: dark;" in page
    # Its switch, in the Classic UI's header and the View menu.
    assert '"Dark mode"' in layout and "setDark(!isDark())" in layout


def test_a_build_says_its_steps_likely_times() -> None:
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")
    layout = (ROOT / "site" / "desktop.js").read_text(encoding="utf-8")
    workflow = (
        ROOT / "src" / "cncguitarwizard" / "workflows" / "prototype001.py"
    ).read_text(encoding="utf-8")

    # app.js names every step as the build starts.
    assert 'new CustomEvent("cgw-build-stages", { detail: stages })' in script
    # Every step of the build in the browser has a typical time (FreeCAD
    # runs, and its model is checked, only in a local build).
    typical = layout[layout.index("const TYPICAL_STEPS = {") :]
    typical = typical[: typical.index("};")]
    for label in re.findall(r'\(\s*"([^"]+)",\s*self\._', workflow):
        if label not in ("Running FreeCAD", "Checking the FreeCAD model"):
            assert f'"{label}":' in typical, label


def test_the_volute_is_drawn_in_the_headstock_editor() -> None:
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")

    assert "if (layout.volute) this.drawVolute(layout.volute);" in script
    # Its three lines (crest and both ends), each into its own setting.
    assert 'headstock: "Where the volute ends in the headstock\'s back"' in script
    assert "setControlValue(setting(set.lines[name].field)," in script
    # A half line's other half mirrors the drawn; its mirrored points are
    # paler handles that part the two sides, the line drawn whole from then
    # on (its points kept in order across, its ends one on each side), and
    # Sides alike joins them. Its middle moves across too, the sides
    # parting off the centre line, half again let go on it.
    assert "if (!whole) return Math.max(0, y);" in script
    assert "if (index === middle && Math.abs(kept) < 0.5) return 0;" in script
    assert "half ? points.slice(middle) : points" in script
    assert "const ny = across(y0 + y - start[1]);" in script
    assert 'class: "volute-handle mirror"' in script
    assert (
        "backLines.startDrag.call(this, event, kind, name, at, ghost, both);" in script
    )
    assert "if (index === 0) return Math.min(kept, -0.5);" in script
    assert 'backLines.sidesAlike.call(heelEditor, "heel")' in script
    assert (
        "backLines.sidesAlike.call(headstockEditor, headstockEditor.backKind)" in script
    )
    editor = script[script.index('"headstock-editor-options": [') :]
    assert '"headstock_pointed_volute"' in editor[: editor.index("],")]
    # Seen from behind and above as it is drawn, a moment after the editor.
    assert "from cncguitarwizard.webapp import back_view" in script
    page = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    assert 'id="headstock-editor-volute" class="volute-view-box" hidden' in page


def test_the_volutes_depth_is_refused_at_0_while_the_volute_is_on() -> None:
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")
    layout = (ROOT / "site" / "desktop.js").read_text(encoding="utf-8")

    rules = script[script.index("const POSITIVE_WHILE_ON = {") :]
    rules = rules[: rules.index("};")]
    assert 'headstock_pointed_volute_depth: "headstock_pointed_volute"' in rules
    # Every field's check asks it, an editor's copy as the field it copies,
    # and turning the volute on or off checks the depth again.
    assert (
        "return settingProblem(input.dataset.name || input.dataset.copyOf, value);"
        in script
    )
    assert "copy.dataset.copyOf = name;" in script
    assert "copy.dataset.copyOf = original.dataset.name;" in layout
    assert "if (event.target.dataset.name !== switchName) continue;" in script


def test_the_shape_of_the_necks_back_is_refused_under_its_least() -> None:
    # At 0 the neck and the fretboard were not drawn at all.
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")

    rules = script[script.index("const LEAST = {") :]
    rules = rules[: rules.index("};")]
    assert (
        f"neck_profile_exponent: {{\n    value: {MIN_PROFILE_EXPONENT}, why:" in rules
    )
    assert "if (least && value < least.value) return" in script


def test_a_flat_headstocks_root_and_the_heel_are_drawn_as_two_lines() -> None:
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")
    layout = (ROOT / "site" / "desktop.js").read_text(encoding="utf-8")
    page = (ROOT / "site" / "index.html").read_text(encoding="utf-8")

    # The root in the headstock editor, as the volute's lines are drawn;
    # a smooth joint's lines lighter, drawing one makes it drawn.
    assert 'backLines.draw.call(this, "root", {' in script
    assert 'if (set.style_field && set.style !== "drawn")' in script
    assert ".back-lines.smooth .volute-line" in page
    editor = script[script.index('"headstock-editor-options": [') :]
    assert '"headstock_root_style"' in editor[: editor.index("],")]
    # The heel's on the neck's page, under its drawing, with its view.
    assert 'backLines.draw.call(this, "heel", {' in script
    assert "from cncguitarwizard.webapp import heel_editor_layout" in script
    assert 'drawBackView(this, box, "heel")' in script
    assert 'page.appendChild(byId("heel-editor"));' in layout
    # A point stops at the limits and short of the line either side, a
    # drag's leftover line goes, and each joint can start over.
    allowed = "const [low, high] = backLines.allowed.call(this, kind, name, ny);"
    leftover = 'this.svg.querySelectorAll(".cover-preview")) old.remove();'
    reset = 'resetJoint("heel_root_style", ["heel_root_flat_points",'
    assert allowed in script and leftover in script and reset in script
    assert 'id="heel-editor-reset"' in page
    assert 'id="headstock-editor-reset-root"' in page
    assert '"heel_root_style"' in layout
    assert 'id="heel-editor" class="body-editor hidden"' in page
    assert 'id="heel-editor-view" class="volute-view-box" hidden' in page


def test_other_3d_formats_are_files_made_in_the_browser() -> None:
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")
    page = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    worker = (ROOT / "site" / "model_worker.js").read_text(encoding="utf-8")

    assert '<div id="export-formats" class="actions no-print">' in page
    # A button a format the page makes itself, not FreeCAD's script.
    assert "for (const [format, meaning] of Object.entries(schema.model_formats" in (
        script
    )
    assert "from cncguitarwizard.webapp import format_export" not in script
    # The build's own FreeCAD script, run in a worker beside the page, a
    # fresh one for a new build's model.
    assert (
        "lastModelScript = result.files[result.report.generated_files.freecad_python]"
        in script
    )
    # Its files named for the guitar.
    assert "JSON.stringify({ ...payload, name: guitarName.value })" in script
    assert 'new Worker("model_worker.js", { type: "module" })' in script
    assert "modelExport.script !== lastModelScript" in script
    # Pinned versions of Pyodide and OpenCascade, as the page's own.
    assert "cdn.jsdelivr.net/pyodide/v0.27.7/full/pyodide.mjs" in worker
    assert "replicad-opencascadejs@1.1.0/dist/" in worker
    assert "model.export_zip(model_script, model_format, model_name)" in worker


def test_undo_starts_once_a_restored_design_can_be_read() -> None:
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")

    # A design repaired on load starts the history afresh, and one begun
    # on values not yet readable takes the first it can read: else every
    # build looked out of date and nothing could be undone.
    assert "if (repaired.length) undoHistory.start();" in script
    assert "if (this.current === null) {\n      this.current = now;" in script


def test_each_tab_has_a_design_of_its_own() -> None:
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")

    # Regression: every tab kept its design in the one place they share, so
    # a new tab opened the other's and each wrote over it.
    for key in ("LAST_DESIGN", "SAVED_DESIGN"):
        assert f"localStorage.getItem({key})" not in script
        assert f"localStorage.setItem({key}" not in script
    # The browser's own copy opens only where no other tab is.
    assert "beside = held.some((lock) => lock.name === TAB_LOCK);" in script
    assert '(!beside && localStorage.getItem(key)) || "");' in script
    # A new design left as it is does not take the browser's place.
    assert "undoHistory.start();\n    autosaveReady = true;" in script
    assert "if (!sessionStorage.getItem(LAST_DESIGN)) return;" in script


def test_each_setting_has_a_picture_beside_its_label() -> None:
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")
    page = (ROOT / "site" / "index.html").read_text(encoding="utf-8")

    # Beside the form's and the editors' labels, drawn while in sight from
    # the design's own drawings, the setting's parts picked out; large in
    # a dialog when clicked; the search's marks keep it.
    assert "attachSettingPictures(document);" in script
    assert "from cncguitarwizard.webapp import setting_views" in script
    assert "new IntersectionObserver(" in script
    assert 'for (const part of picked) part.classList.add("picked");' in script
    assert (
        "label.replaceChildren(...(picture ? [picture] : []), ...parts.map(" in script
    )
    assert "settingPictures.changed();" in script
    assert '<dialog id="setting-picture-dialog" class="confirm picture-dialog">' in page


def test_a_picture_or_the_shortcuts_close_on_a_click_beside_them() -> None:
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")

    assert "closeOnBackdrop(keysDialog);" in script
    assert (
        'closeOnBackdrop(document.getElementById("setting-picture-dialog"));' in script
    )
    # A question (askConfirm) keeps waiting for its answer.
    assert 'closeOnBackdrop(document.getElementById("confirm-dialog"))' not in script


def test_the_treble_scale_is_on_the_fretboards_page_too() -> None:
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")
    layout = (ROOT / "site" / "desktop.js").read_text(encoding="utf-8")

    # Beside the bass scale, named the treble side's while one is set; easy
    # mode keeps its own copy, every copy kept in step.
    assert '"frets_per_octave", "scale_length", "bass_scale_length",' in layout
    assert '.filter(([id]) => id !== "easy-options")' in layout
    assert '? "Treble scale length" : "Scale length"' in script
    assert "mirrors.set(original, [...(mirrors.get(original) || []), copy]);" in script
    assert "for (const [original, copy] of mirrorPairs()) {" in script


def test_a_settings_picture_shows_what_changing_it_does_and_steps_on() -> None:
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")
    page = (ROOT / "site" / "index.html").read_text(encoding="utf-8")

    # The same parts with it changed laid over them, dashed, and a key.
    assert "from cncguitarwizard.webapp import setting_variation" in script
    assert 'copy.classList.add("changed");' in script
    assert 'pictureKey("changed"), ` At ${shownValue(name, result.value)}' in script
    # The arrows (and the arrow keys) to the settings before and after.
    assert 'data-step="-1" aria-label="Previous setting"' in page
    assert 'data-step="1" aria-label="Next setting"' in page
    assert 'if (event.key === "ArrowLeft") settingPictures.step(-1);' in script
    assert "settingPictures.sequence = settingPictures.around(button);" in script
    # A click on something in the window is not one beside it.
    assert "if (event.target !== dialog) return;" in script


def test_the_quick_3d_model_is_drawn_off_the_page_and_versioned() -> None:
    # The build's exact model took twenty minutes and more: a quick one,
    # the design's own surfaces, is drawn in a worker of its own (no CAD
    # kernel) and turned in three.js, a moment after each change while open.
    page = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")
    layout = (ROOT / "site" / "desktop.js").read_text(encoding="utf-8")
    worker = (ROOT / "site" / "quick_worker.js").read_text(encoding="utf-8")

    assert (
        '"three": "https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js"'
        in page
    )
    assert '<details id="quick-model" class="quick-model">' in page
    assert "this.viewer ??= (await import(`./quick3d.js?v=${version}`))" in script
    assert 'new Worker(`quick_worker.js?v=${version}`, { type: "module" })' in script
    assert "if (!pyodide || !this.details.open || outOfSight(this)) return;" in script
    assert "from cncguitarwizard.webapp import quick_model" in worker
    assert "replicad" not in worker
    assert '{ id: "model", title: "3D model", parts: ["#quick-model"] }' in layout
    # A change to the viewer or a worker alone reaches the browser too.
    builder = tool("build_site")
    assert {"quick3d.js", "quick_worker.js", "model_worker.js"} <= set(builder.SCRIPTS)


def test_the_quick_model_s_detail_sets_are_each_ticked_or_not() -> None:
    # Checkboxes, any or all of them, each the Python side's: ticked in the
    # page or in the Preview menu, sent along.
    page = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")
    layout = (ROOT / "site" / "desktop.js").read_text(encoding="utf-8")
    worker = (ROOT / "site" / "quick_worker.js").read_text(encoding="utf-8")

    values = re.findall(
        r'type="checkbox" name="quick-model-detail" value="(\w*)"', page
    )
    assert values == list(DETAILS)
    assert "each takes a little longer to draw" in page
    assert "details: this.detailSets(), id" in script
    assert (
        'localStorage.setItem(QUICK_DETAILS, quickModel.detailSets().join(" "));'
        in script
    )
    assert "json.loads(quick_details_json)" in worker
    assert '["Preview", () => [' in layout
    assert "querySelectorAll('input[name=\"quick-model-detail\"]')" in layout
    assert "box.checked = !box.checked;" in layout
    assert (
        '!["model", "cutters", "settings", "result", "bonus"].includes(page.id)'
        in layout
    )


def test_a_separate_top_can_be_hidden_to_see_under_it() -> None:
    # Only shown for a design with one, and only the view changes: the
    # part hidden, the model not drawn again.
    page = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")
    viewer = (ROOT / "site" / "quick3d.js").read_text(encoding="utf-8")

    assert '<label id="quick-model-top-label" hidden>' in page
    # Hidden indeed: the labels' own display would show it.
    assert ".quick-model-details label[hidden] { display: none; }" in page
    assert 'topLabel.hidden = !parts.some((part) => part.name === "Top");' in script
    assert 'quickModel.viewer?.setVisible("Top", event.target.checked);' in script
    assert "event.stopPropagation();" in script
    assert "mesh.visible = !hidden.has(part.name);" in viewer
    # The body's page holds the top's settings, and with a cap the wire
    # channels' too (routed under it).
    assert '"body_cap_thickness", "body_chambers", "body_wire_channels"' in script
    assert (
        '"body-editor-options.body_wire_channels": () => '
        'Number(now("body_cap_thickness")) > 0'
    ) in script


def test_a_question_lets_go_of_its_list_and_a_new_design_starts_at_the_style() -> None:
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")
    layout = (ROOT / "site" / "desktop.js").read_text(encoding="utf-8")

    # Asked from a list (Start from, a style): the list let go of and the
    # dialog opened a frame later, so closing it opens no list again.
    assert (
        "if (document.activeElement instanceof HTMLSelectElement) "
        "document.activeElement.blur();"
    ) in script
    assert "requestAnimationFrame(() => dialog.showModal());" in script
    # File > New design: the Instrument and style page, the style chosen next.
    assert (
        'byId("reset").click();\n          showPage("design");\n'
        '          byId("style").focus();'
    ) in layout


def test_the_page_s_spline_never_curls_a_short_segment_back() -> None:
    # As Python's (spline._unlooped): the editor draws the outline built.
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")

    assert "if (polylineCrossesItself([...points, p2])) {" in script
    assert "Math.min(1, chord / length)" in script


def test_the_menus_that_do_not_fit_a_phone_fold_under_one() -> None:
    # The bar never wider than the screen: the last menus folded under »,
    # each opened from there; a menu's pop kept on the screen.
    layout = (ROOT / "site" / "desktop.js").read_text(encoding="utf-8")

    assert "overflow: hidden; }" in layout
    assert ".menubar .menu-title[hidden] { display: none; }" in layout
    assert "if (bar.scrollWidth <= bar.clientWidth) return;" in layout
    assert "run: () => openMenu(more, items)" in layout
    assert "fit.observe(bar);" in layout and "fit.observe(barBuild);" in layout
    assert "window.innerWidth - pop.offsetWidth - 4" in layout


def test_the_tour_goes_through_the_app_as_it_is_now() -> None:
    script = (ROOT / "site" / "app.js").read_text(encoding="utf-8")
    page = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    layout = (ROOT / "site" / "desktop.js").read_text(encoding="utf-8")
    start = script.index("const TOUR_STEPS = [")
    steps = script[start : script.index("const tour = {", start)]

    # The 3D model first; of the drawings only the body's.
    titles = re.findall(r'title: "([^"]+)"', steps)
    assert titles == [
        "See it in 3D",
        "Choose the instrument",
        "Shape the body",
        "Fine-tune, if you like",
        "Your cutters",
        "Build it",
    ]
    # The style is chosen from its picture, and a laser gets its templates.
    assert "Click a picture under Style" in steps
    assert "DXF templates for a laser" in steps
    assert "headstockEditor" not in steps and "#desk-neck" not in steps
    assert steps.count("demo: ") == 1 and "demoHeadstock" not in script
    # Every part it lights is on the page, or on a page the app layout
    # makes (the cutters'), its step only there.
    for name in re.findall(r'getElementById\("([\w-]+)"\)', steps):
        assert f'id="{name}"' in page, name
    made = set(re.findall(r'querySelector\("#([\w-]+) ', steps))
    assert made == {"desk-cutters"}
    assert 'cuttersPage.id = "desk-cutters";' in layout
    assert steps.count("shown: () => Boolean(document.querySelector(") == 1
