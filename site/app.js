/* CNCguitarwizard in the browser: load Pyodide, install the package wheel,
   draw a form from the dataclass schema, run the build, offer downloads. */

const PYODIDE_INDEX = "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/";

const status = document.getElementById("status");
const form = document.getElementById("form");
const buildButton = document.getElementById("build");
const resetButton = document.getElementById("reset");
const errorBox = document.getElementById("error");
const progress = document.getElementById("progress");
const progressFill = progress.querySelector(".fill");
const progressLabel = progress.querySelector(".label");
const output = document.getElementById("output");
const intro = document.getElementById("intro");
const showAdvanced = document.getElementById("show-advanced");
const findSetting = document.getElementById("find-setting");
const changedOnly = document.getElementById("changed-only");
const filterEmpty = document.getElementById("filter-empty");
const instrumentSelect = document.getElementById("instrument");
const saveDesignButton = document.getElementById("save-design");
const saveDesignAsButton = document.getElementById("save-design-as");
const guitarName = document.getElementById("guitar-name");
const styleChoice = document.getElementById("style");
const easyMode = document.getElementById("easy-mode");
const ncZipButton = document.getElementById("download-nc-zip");
const dxfZipButton = document.getElementById("download-dxf-zip");
const loadDesignButton = document.getElementById("load-design");
const loadDesignFile = document.getElementById("load-design-file");

let pyodide = null;
let schema = null;
// The wheel the page runs, for the 3D model's worker to run too.
let wheelHref = null;
let blobUrls = [];

// Ask a yes/no question in the page's own dialog; resolves true for OK.
// (window.confirm is answered unseen in some embedded browsers.) A list
// that asked it (Start from, a style) is let go of first and the dialog
// opened a frame later, its picker closed: the focus would go back to it
// as the dialog closes, and some browsers open it again then.
function askConfirm(message) {
  const dialog = document.getElementById("confirm-dialog");
  dialog.querySelector(".message").textContent = message;
  dialog.returnValue = "";
  if (document.activeElement instanceof HTMLSelectElement) document.activeElement.blur();
  return new Promise((resolve) => {
    dialog.addEventListener("close", () => resolve(dialog.returnValue === "yes"), { once: true });
    requestAnimationFrame(() => dialog.showModal());
  });
}

// Asked at Build once it has checked how every part fits (before the
// neck's slow back is planned), when some are too big for the machining
// area the way they lie: build them anyway ("all"), leave
// their programs out ("fitting") or stop ("none", as Escape does).
function askMisfits(misfits, machining) {
  const dialog = document.getElementById("misfit-dialog");
  const area = [machining.machine_x_travel, machining.machine_y_travel]
    .map((travel) => travel ?? "∞").join(" × ");
  const axis = machining.machine_blank_axis;
  const way = axis === "x" ? ", lying sideways as set" : axis === "y" ? ", lying lengthways as set" : " any way";
  dialog.querySelector(".message").textContent =
    `${misfits.length === 1 ? "This part is" : "These parts are"} too big for your ${area} mm machining area${way}:`;
  dialog.querySelector(".misfits").replaceChildren(...misfits.map(({ part, needs_mm }) => {
    const item = document.createElement("li");
    item.textContent = `${part}: needs ${needs_mm.join(" × ")} mm of travel lying sideways`;
    return item;
  }));
  dialog.returnValue = "";
  return new Promise((resolve) => {
    dialog.addEventListener("close", () => resolve(dialog.returnValue || "none"), { once: true });
    dialog.showModal();
  });
}

function setStatus(text, kind) {
  status.textContent = text;
  status.className = kind || "";
}

// An error above the result; one about a field (a value that cannot be
// read) has a button that goes to it.
function showError(message, field = null) {
  errorBox.textContent = message;
  if (field) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "secondary";
    button.textContent = `Go to ${fieldLabel(field.dataset.name)}`;
    button.addEventListener("click", () => goToField(field));
    errorBox.append("\n", button);
  }
  errorBox.classList.remove("hidden");
  bringIntoView(errorBox);
}

// Show a form field and select it: its group and folds opened (a search
// that leaves it out cleared), or its copy in an editor's Settings while
// that editor is shown.
function goToField(field) {
  const row = field.closest(".field");
  let control = field;
  if (row.classList.contains("mirrored") && mirrors.has(field)) {
    syncMirrors();  // the copy shows the field's value and mark
    // The copy in an editor shown (easy mode's stands beside the form).
    const copies = mirrors.get(field);
    control = copies.find((copy) => copy.closest(".body-editor:not(.hidden)")) || copies[0];
  } else if (form.classList.contains("filtering") && !row.classList.contains("match")) {
    findSetting.value = "";
    changedOnly.checked = false;
    applyFormFilter();
  }
  reveal(control);
  for (let fold = control.closest("details"); fold; fold = fold.parentElement.closest("details")) fold.open = true;
  control.focus();
  if (control.tagName === "INPUT") control.select();
}

// A layout that shows one page at a time (desktop.js, the app layout)
// opens the page an element is on before the page scrolls to it or
// selects it; the classic page shows them all.
function reveal(element) {
  window.cncgwLayout?.reveal(element);
}

// The build's result and errors sit first in the right-hand column (under
// the build button on a narrow screen): scroll one there if it arrives out
// of view.
function bringIntoView(element) {
  reveal(element);
  const top = element.getBoundingClientRect().top;
  if (top < 0 || top > window.innerHeight - 120) {
    element.scrollIntoView({ behavior: "smooth", block: "start" });
  }
}

function clearError() {
  errorBox.classList.add("hidden");
  errorBox.textContent = "";
}

// ---- the latest version ------------------------------------------------------
// A page left open runs the version it was loaded with. Every
// UPDATE_CHECK_MINUTES, and each time it is looked at again, it reads the
// site's manifest afresh (wheel.json): a newer build shows the Update
// button, which loads the page anew, the design kept (it is saved in this
// browser). Help > Update to the latest version looks at once.
const UPDATE_CHECK_MINUTES = 10;
const updateButton = document.getElementById("update-latest");
let runningManifest = null;

async function checkForUpdate(asked = false) {
  if (!runningManifest) return;
  let latest;
  try {
    latest = await (await fetch("wheel.json?t=" + Date.now(), { cache: "no-store" })).json();
  } catch {
    if (asked) setStatus("Could not reach the site to look for a newer version", "bad");
    return;
  }
  const newer = latest.build !== runningManifest.build || latest.page !== runningManifest.page;
  updateButton.hidden = !newer;
  updateButton.dataset.latestPage = latest.page || "";
  if (!asked) return;
  if (newer) await updateToLatest();
  else setStatus(`This is the latest version (build ${runningManifest.build || "dev"})`, "ok");
}

async function updateToLatest() {
  const busy = buildButton.classList.contains("busy") || modelExport.busy;
  if (busy && !(await askConfirm("A build is running: load the latest version anyway? (It stops.)"))) return;
  autosave();
  // At a URL of its own, past any cache's copy of the page (see the loader).
  const url = new URL(location.href);
  url.searchParams.set("page", updateButton.dataset.latestPage || String(Date.now()));
  location.replace(url.href);
}

function watchForUpdates(manifest) {
  runningManifest = manifest;
  updateButton.addEventListener("click", () => updateToLatest());
  setInterval(() => checkForUpdate(), UPDATE_CHECK_MINUTES * 60 * 1000);
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible") checkForUpdate();
  });
}

async function boot() {
  try {
    pyodide = await loadPyodide({ indexURL: PYODIDE_INDEX });
    setStatus("Installing cncguitarwizard…");
    await pyodide.loadPackage("micropip");
    const manifest = window.CNCGW_MANIFEST
      || await (await fetch("wheel.json?t=" + Date.now(), { cache: "no-store" })).json();
    const micropip = pyodide.pyimport("micropip");
    const wheelUrl = new URL("wheels/" + manifest.wheel, location.href);
    wheelUrl.searchParams.set("v", manifest.build || String(Date.now()));
    wheelHref = wheelUrl.href;
    await micropip.install(wheelUrl.href);
    const schemaJson = await pyodide.runPythonAsync(
      "import json\nfrom cncguitarwizard.webapp import parameter_schema\njson.dumps(parameter_schema())"
    );
    schema = JSON.parse(schemaJson);
    showExportFormats();
    for (const [key, instrument] of Object.entries(schema.instruments)) {
      const option = document.createElement("option");
      option.value = key;
      option.textContent = instrument.label;
      instrumentSelect.appendChild(option);
    }
    instrumentSelect.dataset.current = instrumentSelect.value;
    renderForm();
    buildButton.disabled = false;
    resetButton.disabled = false;
    saveDesignButton.disabled = false;
    saveDesignAsButton.disabled = false;
    loadDesignButton.disabled = false;
    showRecentDesigns();
    undoHistory.start();
    // The design the page was last left with (said so unless it is the
    // defaults), or a new one in a tab opened beside another.
    const defaults = undoHistory.current;
    const beside = await tabOpened;
    const restored = restoreLastDesign();
    undoHistory.start();
    autosaveReady = true;  // not before: a new design is kept once changed
    const changed = restored && undoHistory.current !== defaults;
    const repaired = changed ? await repairDesign() : [];
    // Undo starts from the design as repaired (its snapshot taken before,
    // with a field not yet valid, would be none).
    if (repaired.length) undoHistory.start();
    setStatus(`Ready — ${manifest.wheel} (build ${manifest.build || "dev"})` +
      (changed ? " · your last design is back (Reset starts afresh)" : "") +
      (beside ? " · a new design, as another tab has its own open" : "") + repairNote(repaired), "ok");
    watchForUpdates(manifest);
    // The first visit begins with the tour, once the drawings are laid out.
    let toured = true;
    try {
      toured = localStorage.getItem(TOURED) !== null;
    } catch {
      // No storage: no tour unasked, as it could not be remembered.
    }
    if (!toured) setTimeout(startTour, 1200);
  } catch (error) {
    console.error(error);
    setStatus("Failed to start", "bad");
    showError("The Python runtime could not be started:\n" + error);
  }
}

function renderForm() {
  showStyles();
  form.innerHTML = "";
  const opened = savedOpenGroups();
  const sections = [
    ["prototype", schema.prototype],
    ["machining", schema.machining],
  ];
  for (const [set, groups] of sections) {
    for (let group of groups) {
      // The chosen instrument's defaults replace the electric guitar's.
      const overrides = set === "prototype"
        ? schema.instruments[instrumentSelect.value].overrides
        : {};
      group = {
        ...group,
        fields: group.fields.map((field) => (
          field.name in overrides ? { ...field, default: overrides[field.name] } : field
        )),
      };
      const details = document.createElement("details");
      details.className = "group";
      details.dataset.title = group.title;
      details.open = opened ? opened.includes(group.title) : group.title === "Body" || group.title === "Machining";
      details.addEventListener("toggle", saveOpenGroups);
      const summary = document.createElement("summary");
      summary.textContent = group.title;
      const count = document.createElement("span");
      count.className = "changed-count";
      summary.appendChild(count);
      details.appendChild(summary);
      const holder = document.createElement("div");
      holder.className = "fields";
      holder.appendChild(groupResetRow(details));
      renderFieldList(set, group.fields, holder);
      details.appendChild(holder);
      form.appendChild(details);
    }
  }
  applyAdvancedToggle();
  applyStringLimits();
  mirrorEditorFields();
  headstockEditor.fillTemplates();
  inlayEditor.fillTemplates();
  syncBodyButtons();
  countChanged();
  foldsBeforeFinding = null;
  applyFormFilter();
  setTimeout(() => headstockEditor.sync(), 0);
  setTimeout(() => heelEditor.sync(), 0);
  setTimeout(() => inlayEditor.refresh(), 0);
  undoHistory.note();
}

// The settings that shape an editor's drawing are shown in its own pane:
// each is a copy of the form's field, which stays the one that is saved,
// loaded and built (its row in the form is hidden while the pane is shown).
// A change on either side is passed to the other.
// Every setting that changes an editor's drawing sits above it (its row in
// the form hidden meanwhile), but the instrument-wide ones (scale, strings,
// handedness, nut width) that change every drawing, and the fine sizes
// behind each group's Advanced fold.
const EDITOR_FIELDS = {
  "body-editor-options": [
    "neck_joint", "body_pickups", "body_neck_pickup", "body_middle_pickup", "body_bridge_pickup",
    "body_neck_pickup_against_neck", "body_neck_pickup_ring_width",
    "body_neck_pickup_offset", "body_middle_pickup_offset", "body_bridge_pickup_offset", "body_pickups_follow_fan",
    "body_bridge", "body_bridge_follows_fan", "body_controls", "body_switch", "body_jack", "body_jack_plate",
    "body_pickguard", "body_pickguard_style", "body_pickup_frame", "body_pickup_frame_direction",
    "body_arm_contour_depth", "body_belly_cut_depth", "body_leg_contour_depth", "body_top_bevel_width", "body_back_bevel_width", "body_heel_relief", "body_heel_relief_depth", "body_heel_relief_line", "body_carved_top", "body_carve_depth", "body_cap_thickness", "body_chambers", "body_wire_channels", "body_stepped_top", "body_epoxy_tray_depth",
    "body_engraving", "body_engraving_pattern", "body_engraving_seed", "body_battery_box", "body_battery_count",
    "body_neck_bolts_outward", "body_neck_plate", "body_strap_guide",
  ],
  "headstock-editor-options": [
    "headstock_style", "headstock_bass_side", "headstock_length", "tuner_hole_diameter", "nut_style", "locking_nut",
    "headstock_engraving_text", "headstock_engraving_font", "headstock_engraving_height", "headstock_engraving_angle",
    "truss_rod_adjustment", "truss_rod_spoke_wheel", "truss_rod_cover_style", "truss_rod_cover_length",
    "truss_rod_cover_width", "headstock_pointed_volute", "headstock_volute_style",
    "headstock_pointed_volute_depth", "headstock_pointed_volute_length", "headstock_root_style",
  ],
  "inlay-editor-options": [
    "inlay_style", "inlay_first_fret", "inlay_single_marker_frets", "inlay_double_marker_frets", "inlay_dot_diameter",
    "inlay_block_length_fraction", "inlay_block_edge_margin", "inlay_depth", "fretboard_binding_width",
    "fret_slot_end_inset",
  ],
  // Under the style in easy mode, the settings form hidden.
  "easy-options": ["scale_length"],
  // Under the instrument, in either mode: the machine's area, empty for
  // no limit, and which way the blanks lie on it.
  "machine-options": [
    "machining.machine_x_travel", "machining.machine_y_travel", "machining.machine_blank_axis",
  ],
};
// Each form field's copies in the editors' Settings (easy mode's and a
// page's may both hold one): field -> [copies].
const mirrors = new Map();

// Every copy with its form field, a field with copies in two places once
// for each.
function* mirrorPairs() {
  for (const [original, copies] of mirrors) for (const copy of copies) yield [original, copy];
}

// A variant kind's setup note under its copy in an editor's Settings (the
// Kahler 7300's), kept to the kind chosen: [copy, note, variant field].
const mirroredNotes = [];

// The form's set and name of an EDITOR_FIELDS entry: a design setting,
// or a machining one named "machining.<name>" (the Cutters page's).
function fieldOfEntry(entry) {
  return entry.startsWith("machining.") ? ["machining", entry.slice(10)] : ["prototype", entry];
}

function mirrorEditorFields() {
  mirrors.clear();
  mirroredNotes.length = 0;
  for (const [id, names] of Object.entries(EDITOR_FIELDS)) {
    const holder = document.getElementById(id);
    holder.innerHTML = "";
    for (const item of names) {
      // With a label of its own after a "=".
      const [entry, ownLabel] = item.split("=");
      const [set, name] = fieldOfEntry(entry);
      // A plain field, or a variant's kind (the bridge: its own sizes
      // stay in the form).
      const original = form.querySelector(`:is(input, select)[data-set="${set}"][data-name="${name}"]`)
        || form.querySelector(`.variant[data-set="${set}"][data-name="${name}"] select.kind`);
      if (!original) continue;
      const row = original.closest(".field");
      const copy = original.cloneNode(true);
      copy.id = `${id}.${name}`;
      copy.dataset.copyOf = name;
      delete copy.dataset.set;
      delete copy.dataset.name;
      const label = document.createElement("label");
      label.textContent = ownLabel || fieldLabel(name);
      label.htmlFor = copy.id;
      // The form row's explanation goes with it.
      if (row.title) {
        label.title = copy.title = row.title;
        label.classList.add("explained");
      }
      // Only a value that reads is passed on; one that does not is
      // marked as the form's own fields are (see markChanged).
      const pass = (event) => {
        if (copy.tagName === "INPUT") {
          if (valueProblem(copy)) {
            if (event.type === "change") copy.classList.add("invalid");
            return;
          }
          copy.classList.remove("invalid");
        }
        setControlValue(original, copy.tagName === "SELECT" ? copy.value : readValue(copy), event.type === "change");
      };
      copy.addEventListener("change", pass);
      if (copy.tagName !== "SELECT") copy.addEventListener("input", pass);
      holder.append(label, name.endsWith("_seed") ? withReroll(copy, original) : copy);
      mirrors.set(original, [...(mirrors.get(original) || []), copy]);
      const variant = variantFields[name];
      if (variant && Object.values(variant.variants).some((kind) => kind.note)) {
        const note = document.createElement("p");
        note.className = "variant-note";
        holder.append(note);
        mirroredNotes.push([copy, note, variant]);
      }
    }
  }
  syncMirrors();
  showMirroredRows();
  showApplicableSettings();
  attachSettingPictures(document);
  nameScaleLabels();
}

// With fanned frets scale_length is the treble side's scale: its name
// says so wherever it is shown while a bass scale is set.
function nameScaleLabels() {
  const bass = form.querySelector('[data-set="prototype"][data-name="bass_scale_length"]');
  const text = bass && bass.value.trim() ? "Treble scale length" : "Scale length";
  for (const label of document.querySelectorAll('label[for$=".scale_length"]')) {
    if ((label.dataset.label ?? label.textContent) === text) continue;
    const picture = label.querySelector(".setting-picture");
    label.dataset.label = text;
    label.replaceChildren(...(picture ? [picture] : []), text);
  }
}
form.addEventListener("input", nameScaleLabels);
form.addEventListener("change", nameScaleLabels);

// A hidden pane (a fitted or headless headstock has no editor) gives its
// settings back to the form, where they can still be seen and changed.
function showMirroredRows() {
  for (const [original, copies] of mirrors) {
    // Easy mode's copies stand beside the form's rows, not for them.
    const editors = copies.map((copy) => copy.closest(".body-editor")).filter(Boolean);
    if (!editors.length) continue;
    original.closest(".field")?.classList.toggle(
      "mirrored", editors.some((editor) => !editor.classList.contains("hidden")),
    );
  }
}

// A setting that does anything only beside other settings' values
// (schema.applies_when: a heel's thickness only on a neck with a heel in
// a pocket) is hidden, in the form and wherever a copy of it stands,
// while none of its conditions hold: each the values other settings must
// have (schema.any_text: any text but none; schema.above_zero: any number
// above nought).
function showApplicableSettings() {
  // A design setting or a machining one (their names differ).
  const field = (name) => form.querySelector(`:is(input, select)[data-set][data-name='${name}']`)
    || form.querySelector(`.variant[data-set][data-name="${name}"] select.kind`);
  const now = (name) => {
    const control = field(name);
    return control?.type === "checkbox" ? control.checked : control?.value;
  };
  const fits = (value, values) => (values.includes(schema.above_zero)
    ? Number(value) > 0
    : values.includes(value)
      || (values.includes(schema.any_text) && typeof value === "string" && value.trim() !== ""));
  // A copy shown only beside another setting's value too: the wire channels
  // on the body's page with a separate top, the channels routed under it.
  const copyShown = {
    "body-editor-options.body_wire_channels": () => Number(now("body_cap_thickness")) > 0,
  };
  for (const [name, conditions] of Object.entries(schema.applies_when || {})) {
    const original = field(name);
    if (!original) continue;
    const applies = conditions.some((condition) => Object.entries(condition)
      .every(([other, values]) => fits(now(other), values)));
    original.closest(".field")?.classList.toggle("not-applicable", !applies);
    for (const copy of mirrors.get(original) || []) {
      const shown = applies && (copyShown[copy.id]?.() ?? true);
      const label = document.querySelector(`label[for="${CSS.escape(copy.id)}"]`);
      for (const part of [label, copy.closest(".with-button") || copy]) {
        part?.classList.toggle("not-applicable", !shown);
      }
    }
  }
  for (const holder of document.querySelectorAll(".editor-options")) countEditorSettings(holder);
}

// An editor's Settings fold says how many settings it shows; a part that
// is only its settings (a cutter on the Cutters page) is not shown with
// none.
function countEditorSettings(holder) {
  const shown = holder.querySelectorAll("label:not(.not-applicable)").length;
  const summary = holder.closest("details.editor-settings")?.querySelector(":scope > summary");
  if (summary) summary.textContent = `Settings (${shown})`;
  const part = holder.closest(".hides-when-empty");
  if (part) part.hidden = !shown;
}

function syncMirrors() {
  for (const [original, copy] of mirrorPairs()) {
    if (copy.type === "checkbox") copy.checked = original.checked;
    else if (document.activeElement !== copy) {
      copy.value = original.value;
      copy.classList.toggle("invalid", original.classList.contains("invalid"));
    }
    if (copy.tagName === "SELECT") {
      // Kinds hidden for the string count are hidden here too.
      [...copy.options].forEach((option, index) => {
        option.hidden = original.options[index].hidden;
        option.disabled = original.options[index].disabled;
      });
    }
    copy.classList.toggle("changed", original.classList.contains("changed"));
  }
  for (const [copy, note, variant] of mirroredNotes) {
    note.textContent = variant.variants[copy.value]?.note || "";
    note.hidden = !note.textContent;
  }
  syncNeckThrough();
  // A folded Settings shows that something in it is changed.
  for (const details of document.querySelectorAll("details.editor-settings")) {
    details.querySelector(":scope > summary").classList.toggle(
      "changed", details.querySelector(".editor-options .changed") !== null);
  }
}

form.addEventListener("change", syncMirrors);
form.addEventListener("input", syncMirrors);

// Hide the kinds not made for the instrument's string count (the
// Tune-o-matic and the Lo-Pro Edge past six strings, the Kahler and Floyd
// Rose outside six to eight); if one of them is chosen, switch to the first
// kind that fits.
function instrumentStrings() {
  const countInput = form.querySelector('[data-set="prototype"][data-name="string_count"]');
  return countInput ? readValue(countInput) : 6;
}

// A bridge with a string count of its own (a hardtail's holes, a Floyd
// Rose's or Kahler's size) keeps it with the instrument's.
function syncStringCount(holder) {
  const count = instrumentStrings();
  const own = holder.querySelector(`[data-set="prototype.${holder.dataset.name}"][data-name="string_count"]`);
  if (own && readValue(own) !== count) {
    own.value = String(count);
    markChanged(own);
  }
}

function applyStringLimits() {
  const count = instrumentStrings();
  for (const holder of form.querySelectorAll(".variant")) {
    const field = variantFields[holder.dataset.name];
    if (!field) continue;
    const select = holder.querySelector("select.kind");
    for (const option of select.options) {
      const { max_strings: most, min_strings: least } = field.variants[option.value];
      const unfit = (most != null && count > most) || (least != null && count < least);
      option.hidden = unfit;
      option.disabled = unfit;
    }
    if (select.selectedOptions[0]?.disabled) {
      const fitting = [...select.options].find((option) => !option.disabled);
      if (fitting) {
        select.value = fitting.value;
        select.dispatchEvent(new Event("change"));
      }
    }
    syncStringCount(holder);
  }
  syncMirrors();
}

// Basic fields first; the rarely changed ones fold away behind
// "Advanced", whose summary lights up when one of them has been edited.
// ``title`` names the fold when nothing above it does (the body shape,
// whose single kind has no dropdown).
// The groups opened by hand are kept in the browser, so a reload (or
// another instrument, a loaded design) opens the same ones; without any
// kept, Body and Machining open.
const OPEN_GROUPS = "cncguitarwizard.openGroups";

function savedOpenGroups() {
  try {
    const titles = JSON.parse(localStorage.getItem(OPEN_GROUPS));
    return Array.isArray(titles) ? titles : null;
  } catch {
    return null;  // no storage (a private window), or nothing readable kept
  }
}

function saveOpenGroups() {
  // A search opens the groups it finds in; that is not kept.
  if (form.classList.contains("filtering")) return;
  const titles = [...form.querySelectorAll(":scope > details.group[open]")].map((group) => group.dataset.title);
  try {
    localStorage.setItem(OPEN_GROUPS, JSON.stringify(titles));
  } catch {
    // No storage: the groups open as by default next time.
  }
}

function renderFieldList(set, fields, holder, title) {
  const advanced = [];
  for (const field of fields) {
    if (field.advanced) advanced.push(field);
    else holder.appendChild(renderField(set, field));
  }
  if (advanced.length === 0) return;
  const details = document.createElement("details");
  details.className = "advanced";
  details.open = showAdvanced.checked;
  const summary = document.createElement("summary");
  summary.textContent = title
    ? `${fieldLabel(title)} — Advanced (${advanced.length})`
    : `Advanced (${advanced.length})`;
  details.appendChild(summary);
  const inner = document.createElement("div");
  inner.className = "fields";
  for (const field of advanced) inner.appendChild(renderField(set, field));
  details.appendChild(inner);
  details.addEventListener("input", () => flagAdvancedSummary(details));
  details.addEventListener("change", () => flagAdvancedSummary(details));
  holder.appendChild(details);
}

// Each group of the form says how many of its settings are changed from
// their defaults (an editor pane's too, whose rows the form keeps), with
// a button to put them back, and "Show only the settings changed" how
// many there are in all.
function countChanged() {
  let total = 0;
  for (const group of form.querySelectorAll(":scope > details.group")) {
    const changed = group.querySelectorAll("input.changed, select.changed").length;
    group.querySelector(":scope > summary .changed-count").textContent = changed ? ` · ${changed} changed` : "";
    const resetRow = group.querySelector(".group-reset");
    resetRow.hidden = changed === 0;
    resetRow.firstChild.textContent = `Reset ${changed} to default${changed === 1 ? "" : "s"}`;
    total += changed;
  }
  document.getElementById("changed-total").textContent = total ? ` (${total})` : "";
}
form.addEventListener("change", countChanged);
form.addEventListener("input", countChanged);

// The row at the top of a group with its Reset button (see countChanged).
function groupResetRow(group) {
  const row = document.createElement("div");
  row.className = "group-reset";
  row.hidden = true;
  const button = document.createElement("button");
  button.type = "button";
  button.className = "secondary";
  button.title = "Put this group's changed settings back to their defaults (Undo takes them back)";
  button.addEventListener("click", () => resetGroup(group));
  row.appendChild(button);
  return row;
}

// A group's changed settings (and any that cannot be read) back to their
// defaults, after asking; Undo takes them back as one step. A variant's
// kind goes first, which puts its own fields back with it.
async function resetGroup(group) {
  const count = group.querySelectorAll("input.changed, select.changed").length;
  const which = count === 1 ? "the changed setting" : `the ${count} changed settings`;
  if (!(await askConfirm(`Put ${which} of ${group.dataset.title} back to their defaults?`))) return;
  for (const select of group.querySelectorAll("select.kind.changed")) setControlValue(select, defaultValue(select));
  for (const control of group.querySelectorAll("input.changed, select.changed, input.invalid")) {
    setControlValue(control, defaultValue(control));
  }
  redrawEditors();
}

function flagAdvancedSummary(details) {
  const summary = details.querySelector(":scope > summary");
  // The fields only: the summary's own mark would keep it marked.
  summary.classList.toggle("changed", details.querySelector(":scope > .fields .changed") !== null);
}

// Find a setting: only the fields whose name or meaning holds every
// word typed show (a field in an editor's pane too: its row in the form
// comes back while searching), their groups and folds opened; the rest,
// and folds with none of them, are left out. "Show only the settings
// changed" keeps, of those, the ones changed from their defaults. Both
// off, every fold is as open as it was before.
let foldsBeforeFinding = null;

function applyFormFilter() {
  const words = findSetting.value.toLowerCase().replace(/_/g, " ").split(/\s+/).filter(Boolean);
  const filtering = words.length > 0 || changedOnly.checked;
  form.classList.toggle("filtering", filtering);
  const folds = [...form.querySelectorAll("details")];
  for (const row of form.querySelectorAll(".field")) {
    const label = row.querySelector("label");
    if (label) markWords(label, words);
  }
  if (!filtering) {
    filterEmpty.hidden = true;
    if (foldsBeforeFinding) {
      for (const [fold, open] of foldsBeforeFinding) fold.open = open;
      foldsBeforeFinding = null;
    }
    return;
  }
  if (!foldsBeforeFinding) foldsBeforeFinding = new Map(folds.map((fold) => [fold, fold.open]));
  let matches = 0;
  for (const row of form.querySelectorAll(".field")) {
    const control = row.querySelector("input, select");
    const text = [
      row.querySelector("label")?.textContent,
      control?.dataset.name,
      row.title,
    ].join(" ").toLowerCase().replace(/_/g, " ");
    const match = words.every((word) => text.includes(word))
      && (!changedOnly.checked || row.querySelector(".changed") !== null);
    row.classList.toggle("match", match);
    if (match && !row.hidden && !row.classList.contains("not-applicable")) matches += 1;
  }
  for (const fold of folds) {
    const found = fold.querySelector(".field.match:not([hidden])") !== null;
    fold.classList.toggle("no-match", !found);
    fold.open = found;
  }
  filterEmpty.hidden = matches > 0;
  filterEmpty.textContent = changedOnly.checked && !words.length
    ? "No setting is changed from its default."
    : "No setting matches.";
}

// The words searched for, marked where a field's name holds them (its own
// text kept in data-label, so it can be put back as it was).
function markWords(label, words) {
  label.dataset.label ??= label.textContent;
  const text = label.dataset.label;
  // A setting's picture stays in front of its name.
  const picture = label.querySelector(".setting-picture");
  if (!words.length) {
    if (label.textContent !== text || label.children.length > (picture ? 1 : 0)) {
      label.replaceChildren(...(picture ? [picture] : []), text);
    }
    return;
  }
  const escaped = words.map((word) => word.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  const parts = text.split(new RegExp(`(${escaped.join("|")})`, "gi"));
  label.replaceChildren(...(picture ? [picture] : []), ...parts.map((part, index) => {
    if (index % 2 === 0) return part;
    const mark = document.createElement("mark");
    mark.textContent = part;
    return mark;
  }));
}

function applyAdvancedToggle() {
  for (const details of form.querySelectorAll("details.advanced")) {
    details.open = showAdvanced.checked;
  }
}

function renderField(set, field) {
  if (field.type === "variant") return renderVariantField(set, field);
  if (field.type === "choice") return renderChoiceField(set, field);
  const row = document.createElement("div");
  row.className = "field";
  const label = document.createElement("label");
  label.textContent = fieldLabel(field.name);
  label.htmlFor = set + "." + field.name;
  const input = document.createElement("input");
  input.id = set + "." + field.name;
  input.dataset.set = set;
  input.dataset.name = field.name;
  input.dataset.type = field.type;
  input.dataset.default = JSON.stringify(field.default);
  const initial = "value" in field ? field.value : field.default;
  if (field.type === "bool") {
    input.type = "checkbox";
    input.checked = Boolean(initial);
  } else if (field.type === "float" || field.type === "int") {
    input.type = "number";
    input.step = field.type === "int" ? "1" : "any";
    input.value = String(initial);
  } else if (field.type === "str") {
    input.type = "text";
    input.value = String(initial);
  } else {
    input.type = "text";
    input.value = field.type === "optional_float" && initial === null
      ? ""
      : JSON.stringify(initial);
    // Left empty, the value is worked out (the field's help says how);
    // the machining area is then unlimited.
    if (field.type === "optional_float") {
      input.placeholder = field.name in FIELD_LABELS ? "∞ no limit" : "auto";
    }
  }
  input.addEventListener("input", () => markChanged(input));
  input.addEventListener("change", () => input.classList.toggle("invalid", valueProblem(input) !== null));
  row.appendChild(label);
  // A random seed (body_engraving_seed) can be rerolled where it is.
  row.appendChild(field.name.endsWith("_seed") ? withReroll(input, input) : input);
  explain(row, field);
  return row;
}

// A new random seed (the pattern laid out afresh), as if typed.
function rerollSeed(input) {
  setControlValue(input, Math.floor(Math.random() * 100000) + 1);
}

// A seed's input with a Reroll button beside it, which rerolls the
// form's own field (``original``; the input itself, or its editor copy's).
function withReroll(input, original) {
  const holder = document.createElement("span");
  holder.className = "with-button";
  const button = document.createElement("button");
  button.type = "button";
  button.className = "secondary reroll";
  button.textContent = "Reroll";
  button.title = "A new random seed: the pattern laid out afresh";
  button.addEventListener("click", () => rerollSeed(original));
  holder.append(input, button);
  return holder;
}

// What the field means, from Python (webapp._field_help), shown on hover
// over its row; its name is marked as explained.
function explain(row, field) {
  if (!field.help) {
    row.title = field.name;
    return;
  }
  row.title = `${field.help}\n\n(${field.name})`;
  row.querySelector("label")?.classList.add("explained");
}

// A field's meaning shown under it while it is being set (its hover
// text: for a touch screen, and help too long to hover over), in the form
// or an editor's Settings; gone when the focus leaves the fields. A field
// changed from its default also shows the default there, with a button
// that puts it back.
const fieldHint = document.createElement("p");
fieldHint.className = "field-hint";
fieldHint.id = "field-hint";
const FIELD_CONTROLS = "#form input, #form select, .editor-options input, .editor-options select";
// The field the hint describes: a screen reader reads the hint with it.
let describedControl = null;

function describeWithHint(control) {
  if (describedControl && describedControl !== control) {
    describedControl.removeAttribute("aria-describedby");
  }
  describedControl = control;
  control?.setAttribute("aria-describedby", fieldHint.id);
}

function hideFieldHint() {
  fieldHint.remove();
  describeWithHint(null);
}

function showFieldHint(control) {
  const inEditor = control.closest(".editor-options");
  const text = inEditor ? control.title : control.closest(".field")?.title;
  if (!text) {
    hideFieldHint();
    return;
  }
  fieldHint.replaceChildren(text);
  if (control.classList.contains("invalid")) {
    const line = document.createElement("span");
    line.className = "hint-problem";
    line.textContent = valueProblem(control);
    fieldHint.append(line);
  }
  if (control.classList.contains("changed")) fieldHint.append(defaultLine(control));
  if (inEditor) (control.closest(".with-button") || control).after(fieldHint);
  else control.closest(".field").after(fieldHint);
  describeWithHint(control);
}

// "Default: 44 [Reset to default]" for a changed field (an editor's copy
// reads its form field's default, and passes the reset on as any change).
function defaultLine(control) {
  const original = [...mirrorPairs()].find(([, copy]) => copy === control)?.[0] || control;
  const value = defaultValue(original);
  const line = document.createElement("span");
  line.className = "hint-default";
  let shown = defaultText(original, value);
  if (shown.length > 60) shown = shown.slice(0, 59) + "…";
  const button = document.createElement("button");
  button.type = "button";
  button.className = "secondary";
  button.textContent = "Reset to default";
  // Pressed, it leaves the focus in the field, so the hint stays.
  button.addEventListener("mousedown", (event) => event.preventDefault());
  button.addEventListener("click", () => {
    setControlValue(control, value);
    control.focus();
    showFieldHint(control);
  });
  line.append(`Default: ${shown}`, button);
  return line;
}

// A field's default value: a variant's kind keeps it on its holder.
function defaultValue(control) {
  if (control.matches("select.kind")) return control.closest(".variant").dataset.defaultKind;
  return JSON.parse(control.dataset.default);
}

// A default as its field shows it: a choice by its label, a checkbox on
// or off, an empty optional value "auto".
function defaultText(control, value) {
  if (control.tagName === "SELECT") {
    return [...control.options].find((option) => option.value === value)?.textContent ?? String(value);
  }
  const type = control.dataset.type;
  if (type === "bool") return value ? "on" : "off";
  if (type === "optional_float" && value === null) return "auto";
  if (type === "str") return value === "" ? "empty" : value;
  if (type === "float" || type === "int") return String(value);
  return JSON.stringify(value);
}

document.addEventListener("focusin", (event) => {
  const control = event.target;
  if (!(control instanceof Element) || !control.matches(FIELD_CONTROLS)) return;
  showFieldHint(control);
});
// Changed (or back to its default) as it is set, the hint follows.
for (const type of ["input", "change"]) {
  document.addEventListener(type, (event) => {
    const control = event.target;
    if (control === document.activeElement && control.matches?.(FIELD_CONTROLS)) showFieldHint(control);
  });
}
document.addEventListener("focusout", () => {
  setTimeout(() => {
    const focused = document.activeElement;
    if (!focused?.matches(FIELD_CONTROLS) && !fieldHint.contains(focused)) hideFieldHint();
  }, 0);
});

// ---- Each setting's picture -------------------------------------------
// Beside a setting (in the form and in an editor's Settings) a small
// picture of the guitar being designed, the parts it shapes picked out in
// red: one of the design's own drawings (webapp.setting_views, the whole
// instrument from the front or the neck or the fretboard from above, the
// side and in section) cropped to them (the schema's setting_pictures:
// the first pattern that finds one of its parts by name). Clicked, it
// opens large with the setting's meaning. The drawings are made again a
// moment after the design changes, while a picture is in sight.
const settingPictures = {
  views: null,        // {plan, neck, fretboard}: parsed SVG documents
  drawnFor: null,     // the design snapshot they show
  timer: null,
  busy: false,
  shown: new Set(),   // the pictures in sight
  observer: null,

  // A picture button for a setting, or null for one without.
  button(name) {
    if (!schema.setting_pictures?.[name]) return null;
    const button = document.createElement("button");
    button.type = "button";
    button.className = "setting-picture";
    button.dataset.picture = name;
    button.setAttribute("aria-label", `Picture: where ${fieldLabel(name)} is on the guitar`);
    button.title = "Where it is on your guitar (click to see it larger)";
    button.addEventListener("click", (event) => {
      event.preventDefault();
      settingPictures.sequence = settingPictures.around(button);
      settingPictures.open(name);
    });
    settingPictures.watch(button);
    return button;
  },

  // Put a setting's picture in front of its label's text.
  attach(label, name) {
    if (label.querySelector(".setting-picture")) return;
    const button = settingPictures.button(name);
    if (button) label.prepend(button);
  },

  watch(button) {
    settingPictures.observer ??= new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (entry.isIntersecting) settingPictures.shown.add(entry.target);
        else settingPictures.shown.delete(entry.target);
      }
      settingPictures.drawShown();
    });
    settingPictures.observer.observe(button);
  },

  // The design changed: its drawings are made again a moment after.
  changed() {
    if (settingPictures.shown.size) settingPictures.schedule();
  },

  schedule() {
    clearTimeout(settingPictures.timer);
    settingPictures.timer = setTimeout(() => settingPictures.refresh(), 1200);
  },

  current() {
    return settingPictures.views && settingPictures.drawnFor === undoHistory.current;
  },

  async refresh() {
    if (!pyodide || settingPictures.busy) {
      settingPictures.schedule();
      return;
    }
    const snapshot = undoHistory.current;
    if (!snapshot) return;
    settingPictures.busy = true;
    try {
      pyodide.globals.set("pictures_payload_json", snapshot);
      const views = await runPython(
        "import json\nfrom cncguitarwizard.webapp import setting_views\n" +
        "json.dumps(setting_views(json.loads(pictures_payload_json)))"
      );
      // A design that does not build keeps the pictures it had.
      if (!views.error) {
        const parser = new DOMParser();
        settingPictures.views = Object.fromEntries(Object.entries(views)
          .map(([view, svg]) => [view, parser.parseFromString(svg, "image/svg+xml").documentElement]));
      }
      settingPictures.drawnFor = snapshot;
    } finally {
      settingPictures.busy = false;
    }
    settingPictures.drawShown();
  },

  // Draw the pictures in sight that do not show the design as it is.
  drawShown() {
    if (!settingPictures.current()) {
      if (settingPictures.shown.size) settingPictures.schedule();
      if (!settingPictures.views) return;
    }
    for (const button of settingPictures.shown) {
      if (button.dataset.drawnFor === settingPictures.drawnFor) continue;
      const picture = settingPictures.compose(button.dataset.picture, 0.25, true);
      if (picture) button.replaceChildren(picture);
      button.dataset.drawnFor = settingPictures.drawnFor;
    }
  },

  // A setting's picture: its view with its parts picked out, cropped to
  // them with ``margin`` (a share of their size) round them; a small one
  // square, without the captions, a large one at least ``least`` of the
  // whole view across, so a small part shows where it is. ``changed``,
  // the view drawn with the setting changed (setting_variation), lays its
  // same parts over them, dashed.
  compose(name, margin, small, least = 0, changed = null) {
    const spec = schema.setting_pictures[name];
    const base = settingPictures.views?.[spec.view];
    if (!base) return null;
    const svg = base.cloneNode(true);
    const named = (root) => [...root.querySelectorAll("title")].map((title) => [title.parentElement, title.textContent]);
    const parts = named(svg);
    let picked = [], found = null;
    for (const pattern of spec.parts) {
      found = new RegExp(pattern);
      picked = parts.filter(([, partName]) => found.test(partName)).map(([part]) => part);
      if (picked.length) break;
    }
    for (const part of picked) part.classList.add("picked");
    const moved = changed && found
      ? named(changed).filter(([, partName]) => found.test(partName)).map(([part]) => {
        const copy = part.cloneNode(true);
        copy.classList.add("changed");
        copy.querySelector("title")?.remove();
        svg.appendChild(copy);
        return copy;
      })
      : [];
    picked = [...picked, ...moved];
    svg.classList.add("setting-picture-drawing");
    if (small) {
      // No tooltips or text in the label: its text stays its name.
      for (const title of svg.querySelectorAll("title")) title.remove();
      for (const text of svg.querySelectorAll("text")) text.remove();
    }
    let box = pictureExtent(picked.length ? picked : [svg]);
    // Many parts strung out (the fret slots, the markers): a small one is
    // a close-up of the first few, the large one shows them all.
    if (small && box && picked.length > 3) {
      const [x0, y0, x1, y1] = box;
      const long = Math.max(x1 - x0, y1 - y0), short = Math.min(x1 - x0, y1 - y0);
      if (long > 3 * Math.max(short, 1)) box = pictureExtent(picked.slice(0, 3));
    }
    if (box) {
      let [x0, y0, x1, y1] = box;
      const size = Math.max(x1 - x0, y1 - y0, 1);
      const pad = Math.max(size * margin, small ? 4 : 8);
      [x0, y0, x1, y1] = [x0 - pad, y0 - pad, x1 + pad, y1 + pad];
      const [, , viewWidth, viewHeight] = (base.getAttribute("viewBox") || "0 0 0 0").split(/[ ,]+/).map(Number);
      const reach = least * Math.max(viewWidth, viewHeight);
      for (const [low, high] of [[0, 2], [1, 3]]) {
        const coordinates = [x0, y0, x1, y1];
        const grow = (reach - (coordinates[high] - coordinates[low])) / 2;
        if (grow > 0) {
          coordinates[low] -= grow;
          coordinates[high] += grow;
          [x0, y0, x1, y1] = coordinates;
        }
      }
      if (small) {
        // Square, about the parts' middle.
        const side = Math.max(x1 - x0, y1 - y0);
        const [cx, cy] = [(x0 + x1) / 2, (y0 + y1) / 2];
        [x0, y0, x1, y1] = [cx - side / 2, cy - side / 2, cx + side / 2, cy + side / 2];
      }
      svg.setAttribute("viewBox", `${x0} ${y0} ${x1 - x0} ${y1 - y0}`);
    }
    svg.removeAttribute("width");
    svg.removeAttribute("height");
    svg.setAttribute("preserveAspectRatio", "xMidYMid meet");
    return svg;
  },

  // The setting's picture large, its meaning under it, and what changing
  // it does: the same parts with it at another value laid over them
  // (webapp.setting_variation); the arrows step to the settings before
  // and after it where it was opened (``sequence``).
  open(name) {
    const dialog = document.getElementById("setting-picture-dialog");
    const figure = dialog.querySelector(".picture");
    const change = dialog.querySelector(".change");
    settingPictures.name = name;
    dialog.querySelector("h2").textContent = fieldLabel(name);
    const row = form.querySelector(`[data-name="${name}"]`)?.closest(".field");
    dialog.querySelector(".meaning").textContent = (row?.title || "").split("\n")[0];
    const steps = settingPictures.sequence.length > 1;
    for (const arrow of dialog.querySelectorAll(".picture-step")) arrow.hidden = !steps;
    let changed = null;
    const draw = () => {
      if (settingPictures.name !== name) return;
      // The whole guitar shows a part where it is; the neck's and the
      // board's views, stacked, need less of themselves round it.
      const least = schema.setting_pictures[name].view === "plan" ? 0.4 : 0.12;
      const picture = settingPictures.compose(name, 0.08, false, least, changed);
      figure.replaceChildren(picture || "The picture is being drawn…");
      dialog.querySelector(".stale").hidden = settingPictures.current();
    };
    draw();
    change.textContent = "Working out what changing it does…";
    const variation = async () => {
      if (!settingPictures.current()) await settingPictures.refresh();
      draw();
      pyodide.globals.set("variation_payload_json", undoHistory.current);
      pyodide.globals.set("variation_name", name);
      const result = await runPython(
        "import json\nfrom cncguitarwizard.webapp import setting_variation\n" +
        "json.dumps(setting_variation(json.loads(variation_payload_json), variation_name))"
      );
      if (settingPictures.name !== name) return;
      if (result.view) {
        changed = new DOMParser().parseFromString(result.view, "image/svg+xml").documentElement;
        draw();
        change.replaceChildren(
          pictureKey("picked"), ` As set now (${shownValue(name, result.now)}). `,
          pictureKey("changed"), ` At ${shownValue(name, result.value)}: what changing it does.`,
        );
      } else if (result.same) {
        change.replaceChildren(pictureKey("picked"), " Where it is. Changing it moves nothing in this drawing: " +
          "it shapes the part in depth, or how it is cut.");
      } else {
        change.replaceChildren(pictureKey("picked"), " Where it is.");
      }
    };
    variation();
    if (!dialog.open) dialog.showModal();
  },

  sequence: [],

  // The settings with pictures where ``button``'s is (an editor's Settings,
  // or the form's rows shown), in order.
  around(button) {
    const holder = button.closest(".editor-options") || form;
    const names = [...holder.querySelectorAll("button.setting-picture")]
      .filter((each) => {
        if (each.closest(".not-applicable")) return false;
        const row = each.closest(".field");
        return !row || (!row.hidden && !row.classList.contains("mirrored"));
      })
      .map((each) => each.dataset.picture);
    return [...new Set(names)];
  },

  step(by) {
    const names = settingPictures.sequence;
    if (names.length < 2) return;
    const at = names.indexOf(settingPictures.name);
    settingPictures.open(names[(at + by + names.length) % names.length]);
  },
};

// A colour's swatch for the picture's key: as set now (red), changed
// (blue, dashed).
function pictureKey(kind) {
  const swatch = document.createElement("span");
  swatch.className = `picture-key ${kind}`;
  swatch.setAttribute("aria-hidden", "true");
  return swatch;
}

// A setting's value as its field shows it: a choice by its label, a tick
// box on or off.
function shownValue(name, value) {
  const control = form.querySelector(`[data-set][data-name="${name}"]`);
  if (control?.tagName === "SELECT") {
    return [...control.options].find((option) => option.value === String(value))?.textContent ?? String(value);
  }
  if (typeof value === "boolean") return value ? "on" : "off";
  return String(value);
}

// Where drawn parts lie: [left, top, right, bottom] of their points (a
// path's, a polygon's, a circle's, a line's), or null for none.
function pictureExtent(parts) {
  const xs = [], ys = [];
  const add = (x, y) => {
    if (Number.isFinite(x) && Number.isFinite(y)) { xs.push(x); ys.push(y); }
  };
  for (const part of parts) {
    const elements = part.tagName === "svg" ? part.querySelectorAll("path, polygon, circle, line") : [part];
    for (const element of elements) {
      const number = (name) => parseFloat(element.getAttribute(name));
      if (element.tagName === "circle") {
        const [cx, cy, r] = ["cx", "cy", "r"].map(number);
        add(cx - r, cy - r);
        add(cx + r, cy + r);
      } else if (element.tagName === "line") {
        add(number("x1"), number("y1"));
        add(number("x2"), number("y2"));
      } else {
        const values = (element.getAttribute("d") || element.getAttribute("points") || "")
          .match(/-?\d*\.?\d+(?:e-?\d+)?/g) || [];
        for (let i = 0; i + 1 < values.length; i += 2) add(parseFloat(values[i]), parseFloat(values[i + 1]));
      }
    }
  }
  if (!xs.length) return null;
  return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
}

// Each setting's label gets its picture (see settingPictures): the form's
// and an editor's copies' alike.
function attachSettingPictures(root) {
  for (const label of root.querySelectorAll("label[for]")) {
    const name = label.htmlFor.split(".")[1];
    if (name) settingPictures.attach(label, name);
  }
}

// The wheel over a selected number field scrolls the page, as it does
// everywhere else, and leaves the value alone: the browser would step it
// a notch at a time, unseen. (Listened to on the field itself once it is
// selected, so the rest of the page scrolls unhindered.)
function scrollPastNumber(event) {
  const control = event.currentTarget;
  if (control !== document.activeElement || event.ctrlKey || event.metaKey) return;
  event.preventDefault();
  const scroller = scrollerOf(control);
  const unit = event.deltaMode === WheelEvent.DOM_DELTA_LINE ? 16
    : event.deltaMode === WheelEvent.DOM_DELTA_PAGE ? scroller.clientHeight : 1;
  scroller.scrollBy(event.deltaX * unit, event.deltaY * unit);
}

// The nearest box around an element that scrolls (a column of its own on
// a wide screen), or the page.
function scrollerOf(element) {
  for (let node = element.parentElement; node; node = node.parentElement) {
    if (/auto|scroll/.test(getComputedStyle(node).overflowY) && node.scrollHeight > node.clientHeight) return node;
  }
  return document.scrollingElement;
}

document.addEventListener("focusin", (event) => {
  const control = event.target;
  if (control instanceof HTMLInputElement && control.type === "number") {
    control.addEventListener("wheel", scrollPastNumber, { passive: false });
  }
});

// In a number field the arrow keys step by 1 as ever, by 10 with Shift
// and by 0.1 with Alt/Option (a whole-number field by 1).
document.addEventListener("keydown", (event) => {
  const control = event.target;
  if (!(control instanceof HTMLInputElement) || control.type !== "number") return;
  if (!(event.key === "ArrowUp" || event.key === "ArrowDown") || !(event.shiftKey || event.altKey)) return;
  if (event.ctrlKey || event.metaKey) return;
  const value = parseFloat(control.value);
  if (Number.isNaN(value)) return;
  const whole = control.dataset.type === "int";
  const step = event.shiftKey ? 10 : whole ? 1 : 0.1;
  event.preventDefault();
  // Rounded, so that 0.1 steps add up to 44.3, not 44.300000000000004.
  setControlValue(control, parseFloat((value + (event.key === "ArrowUp" ? step : -step)).toFixed(6)));
});

// Names that read better otherwise: the machine's travel is the area it
// can machine, the truss rod's nut its spoke wheel where it has one.
const FIELD_LABELS = {
  machine_x_travel: "Machining area X",
  machine_y_travel: "Machining area Y",
  truss_rod_sleeve_diameter: "Truss rod sleeve hole diameter",
  truss_rod_nut_diameter: "Truss rod spoke wheel (nut) diameter",
  truss_rod_nut_length: "Truss rod spoke wheel (nut) length",
};

// A field's name in words: "body_pickup_frame_direction" reads "Pickup
// frame direction" (the body's own fields drop their "body_"); its name
// in the code, saved designs and help stays on hover and finds it too.
function fieldLabel(name) {
  if (name in FIELD_LABELS) return FIELD_LABELS[name];
  const words = name.replace(/^body_/, "").replace(/_/g, " ");
  return words.charAt(0).toUpperCase() + words.slice(1);
}

function renderChoiceField(set, field) {
  const row = document.createElement("div");
  row.className = "field";
  const label = document.createElement("label");
  label.textContent = fieldLabel(field.name);
  label.htmlFor = set + "." + field.name;
  const select = document.createElement("select");
  select.id = label.htmlFor;
  select.className = "choice";
  select.dataset.set = set;
  select.dataset.name = field.name;
  select.dataset.default = JSON.stringify(field.default);
  const initial = "value" in field ? field.value : field.default;
  for (const option of field.options) {
    const element = document.createElement("option");
    element.value = option;
    element.textContent = field.labels?.[option] ?? option;
    element.selected = option === initial;
    select.appendChild(element);
  }
  select.addEventListener("change", () => {
    select.classList.toggle("changed", JSON.stringify(select.value) !== select.dataset.default);
    if (field.name === "locking_nut") fitNutWidth(select.value);
  });
  row.appendChild(label);
  row.appendChild(select);
  explain(row, field);
  return row;
}

// A locking nut needs a neck at least as wide as itself at the nut: on
// choosing one, widen nut_width to it (to the next half millimetre).
function fitNutWidth(kind) {
  const width = schema.locking_nut_widths?.[kind];
  const input = form.querySelector('[data-set="prototype"][data-name="nut_width"]');
  if (!width || !input || readValue(input) >= width) return;
  setControlValue(input, Math.ceil(width * 2) / 2);
}

const variantFields = {};

function renderVariantField(set, field) {
  // A dropdown of kinds; the chosen kind's own fields appear beneath it.
  variantFields[field.name] = field;
  const holder = document.createElement("div");
  holder.className = "variant";
  holder.dataset.set = set;
  holder.dataset.name = field.name;
  holder.dataset.defaultKind = field.default.kind;
  const row = document.createElement("div");
  row.className = "field";
  const label = document.createElement("label");
  label.textContent = fieldLabel(field.name);
  label.htmlFor = set + "." + field.name + ".kind";
  const select = document.createElement("select");
  select.id = label.htmlFor;
  select.className = "kind";
  for (const [kind, variant] of Object.entries(field.variants)) {
    const option = document.createElement("option");
    option.value = kind;
    option.textContent = variant.label;
    option.selected = kind === field.default.kind;
    select.appendChild(option);
  }
  row.appendChild(label);
  row.appendChild(select);
  explain(row, field);
  // With a single kind (the body, always drawn) there is nothing to choose.
  row.hidden = Object.keys(field.variants).length < 2;
  holder.appendChild(row);
  const sub = document.createElement("div");
  sub.className = "subfields";
  holder.appendChild(sub);

  const renderSubfields = (kind, values) => {
    sub.innerHTML = "";
    // The instrument's own variant is its fields' default (a drawn body's
    // template outline and placements, a five-string bass's hardtail), so
    // a design loaded with those values shows nothing changed.
    const baseline = kind === field.default.kind ? field.default : {};
    const subfields = field.variants[kind].fields.map((subfield) => {
      const own = subfield.name in baseline ? { ...subfield, default: baseline[subfield.name] } : subfield;
      return values && subfield.name in values ? { ...own, value: values[subfield.name] } : own;
    });
    renderFieldList(set + "." + field.name, subfields, sub, row.hidden ? field.name : undefined);
    // A setup note for the chosen kind (the Kahler 7300's), small and quiet
    // at the top of its fields.
    const note = field.variants[kind].note;
    if (note) {
      const text = document.createElement("p");
      text.className = "variant-note";
      text.textContent = note;
      sub.prepend(text);
    }
    select.classList.toggle("changed", kind !== field.default.kind);
    if (field.name === "body_shape") bodyEditor.sync(kind, sub);
  };
  renderSubfields(field.default.kind, field.default);
  select.addEventListener("change", () => {
    renderSubfields(select.value, null);
    syncStringCount(holder);
  });
  return holder;
}

// A field changed from its default is marked. One whose value cannot be
// read (not a number, broken JSON) is marked invalid once it is given (a
// change: Enter, or leaving it), not while it is still being typed, and
// keeps its changed mark until it reads again.
function markChanged(input) {
  if (valueProblem(input)) return;
  input.classList.remove("invalid");
  const current = JSON.stringify(readValue(input));
  input.classList.toggle("changed", current !== input.dataset.default);
}

function readValue(input) {
  const type = input.dataset.type;
  if (type === "bool") return input.checked;
  if (type === "int") return parseInt(input.value, 10);
  if (type === "float") return parseFloat(input.value);
  if (type === "optional_float") {
    return input.value.trim() === "" ? null : parseFloat(input.value);
  }
  if (type === "str") return input.value;
  return JSON.parse(input.value);
}

// A value that cannot be read, with the field it is in.
class FieldError extends Error {
  constructor(message, field) {
    super(message);
    this.field = field;
  }
}

// Settings that must be more than 0 while a switch is on: the volute's
// depth while the volute is (none would be no volute: turn it off).
const POSITIVE_WHILE_ON = {
  headstock_pointed_volute_depth: "headstock_pointed_volute",
};

// Settings with a least value that is not plain from their names: the
// shape of the neck's back, a sharp V at 1.2 (0 is no shape at all).
const LEAST = {
  neck_profile_exponent: {
    value: 1.2, why: "a sharp V; 1.5 is a soft V, 2 a round C, 3 to 4 a fuller, flatter D or U",
  },
};

// Why a setting's value cannot stand, by itself or beside the others, or null.
function settingProblem(name, value) {
  const least = LEAST[name];
  if (least && value < least.value) return `At least ${least.value}: ${least.why}`;
  // Those the design does not build with at 0 (setting_limits.MORE_THAN_0);
  // one left empty (null) is worked out.
  if (value !== null && value <= 0 && schema.more_than_0.includes(name)) return "More than 0";
  const switchName = POSITIVE_WHILE_ON[name];
  if (!switchName || value > 0) return null;
  const on = form.querySelector(`[data-set='prototype'][data-name='${switchName}']`);
  if (!on?.checked) return null;
  return `More than 0 while ${fieldLabel(switchName)} is on (${switchName}): turn that off for none`;
}

// Why a field's value cannot be read, or cannot stand, or null when it
// can (an editor's copy of a field is checked as the field it copies).
function valueProblem(input) {
  let value;
  try {
    value = readValue(input);
  } catch (error) {
    return `Not valid JSON (${error.message})`;
  }
  if (typeof value === "number" && Number.isNaN(value)) {
    return input.validity.badInput || input.value.trim() !== "" ? "Not a number" : "Needs a number";
  }
  return settingProblem(input.dataset.name || input.dataset.copyOf, value);
}

function collectValues() {
  const payload = { prototype: { instrument: instrumentSelect.value }, machining: {} };
  const assign = (set, name, value) => {
    // "prototype.body_bridge" addresses a variant's sub-object.
    const parts = set.split(".");
    let target = payload[parts[0]];
    for (const part of parts.slice(1)) {
      target[part] = target[part] || {};
      target = target[part];
    }
    target[name] = value;
  };
  for (const variant of form.querySelectorAll(".variant")) {
    assign(variant.dataset.set, variant.dataset.name, {
      kind: variant.querySelector("select.kind").value,
    });
  }
  for (const select of form.querySelectorAll("select.choice")) {
    assign(select.dataset.set, select.dataset.name, select.value);
  }
  for (const input of form.querySelectorAll("input")) {
    const problem = valueProblem(input);
    if (problem) throw new FieldError(`${fieldLabel(input.dataset.name)} (${input.dataset.name}): ${problem}`, input);
    assign(input.dataset.set, input.dataset.name, readValue(input));
  }
  return payload;
}

// Let the browser paint between Python stages (Pyodide blocks the page
// thread while a stage runs).
function paint() {
  return new Promise((resolve) => requestAnimationFrame(() => setTimeout(resolve, 0)));
}

function showProgress(completed, total, label) {
  progress.classList.remove("hidden");
  progressFill.style.width = `${Math.round((100 * completed) / total)}%`;
  progressLabel.textContent = label
    ? `${completed + 1}/${total} · ${label}`
    : `${completed}/${total} · done`;
}

async function runPython(code) {
  return JSON.parse(await pyodide.runPythonAsync(code));
}

// The values the result on the page was built from: when the design has
// changed since, the result says so, with a button to build again.
let builtFrom = null;

function markStale() {
  document.getElementById("output-stale").hidden = !builtFrom || undoHistory.current === builtFrom;
}

// The tab's title is the guitar's name, with "Building…" in front while
// it builds; a build that ends out of sight (another tab in front) says
// there how it went until the page is seen again.
let titleNote = "";

function syncTitle() {
  document.title = [titleNote, guitarName.value.trim(), "CNCguitarwizard"].filter(Boolean).join(" — ");
}

function noteInTitle(note) {
  titleNote = note;
  syncTitle();
}
document.addEventListener("visibilitychange", () => {
  if (!document.hidden && !buildButton.classList.contains("busy")) noteInTitle("");
});
syncTitle();

async function build() {
  endTour();  // the tour ends at Build
  clearError();
  let payload;
  try {
    payload = collectValues();
  } catch (error) {
    // Built before the value was given (Ctrl/Cmd+Enter while typing): it
    // is marked now.
    error.field?.classList.add("invalid");
    showError(error.message, error.field);
    return;
  }
  buildButton.disabled = true;
  buildButton.classList.add("busy");
  buildButton.textContent = "Building…";
  setStatus("Building…");
  noteInTitle("Building…");
  const started = performance.now();
  try {
    pyodide.globals.set("payload_json", JSON.stringify({ ...payload, name: guitarName.value }));
    const startResult = await runPython(
      "import json\nfrom cncguitarwizard.webapp import start_build\n" +
      "json.dumps(start_build(json.loads(payload_json)))"
    );
    if (startResult.error) {
      showError(startResult.error);
      setStatus("Parameters rejected", "bad");
      return;
    }
    const stages = startResult.stages;
    // The application like UI lists them with their likely times
    // (desktop.js).
    document.dispatchEvent(new CustomEvent("cgw-build-stages", { detail: stages }));
    showProgress(0, stages.length, stages[0]);
    await paint();
    for (;;) {
      const step = await runPython(
        "import json\nfrom cncguitarwizard.webapp import advance_build\n" +
        "json.dumps(advance_build())"
      );
      if (step.error) {
        showError(step.error);
        setStatus("Build failed", "bad");
        return;
      }
      showProgress(step.completed, step.total, step.next);
      await paint();
      // How every part fits checked, some too big for the machine: asked
      // before the neck's slow back is planned and any program written.
      if (step.misfits.length) {
        const choice = await askMisfits(step.misfits, payload.machining);
        if (choice === "none") {
          setStatus("Build stopped: parts too big for the machine");
          return;
        }
        if (choice === "fitting") {
          await runPython(
            "import json\nfrom cncguitarwizard.webapp import leave_out_misfits\n" +
            "json.dumps(leave_out_misfits())"
          );
        }
      }
      if (step.done) break;
    }
    const result = await runPython(
      "import json\nfrom cncguitarwizard.webapp import finish_build\n" +
      "json.dumps(finish_build())"
    );
    if (result.error) {
      showError(result.error);
      setStatus("Build failed", "bad");
      return;
    }
    showResult(result);
    builtFrom = JSON.stringify(payload);
    markStale();
    bringIntoView(output);
    const seconds = ((performance.now() - started) / 1000).toFixed(1);
    setStatus(`Built in ${seconds} s`, "ok");
  } catch (error) {
    console.error(error);
    showError("Build failed:\n" + error);
    setStatus("Build failed", "bad");
  } finally {
    buildButton.disabled = false;
    buildButton.classList.remove("busy");
    buildButton.textContent = "Build 3D and CNC files";
    setTimeout(() => progress.classList.add("hidden"), 1500);
    const built = status.className === "ok";
    noteInTitle(document.hidden ? (built ? "✓ Built" : "✗ Build failed") : "");
  }
}

function showResult(result) {
  lastModelScript = result.files[result.report.generated_files.freecad_python] ?? null;
  for (const url of blobUrls) URL.revokeObjectURL(url);
  blobUrls = [];
  intro.classList.add("hidden");
  output.classList.remove("hidden");

  document.getElementById("plan").innerHTML = result.plan_view;
  zoomablePlot(document.getElementById("plan"));

  // One fold per part, the model and report first: each program numbered
  // in the order it is run, its toolpath plot a link on its row. The
  // folds start closed (Download all NC files has every program).
  const files = document.getElementById("files");
  files.innerHTML = "";
  const gcode = result.report.gcode;
  const isProgram = (name) => /\.k?nc$/.test(name);
  const stemOf = (name) => name.replace(/\.(nc|knc|svg)$/, "");
  // Each program's file and plot, named for it and its tool
  // (Body_top_6mm_flathead.nc and .svg), to its entry in the report.
  const byFile = new Map();
  for (const info of Object.values(gcode)) {
    byFile.set(info.file, info);
    byFile.set(info.preview, info);
  }
  const programOf = (name) => byFile.get(name);
  // build.json lists the programs alphabetically: order by part, then step.
  const partOrder = ["Model and report", "Body", "Wing bass", "Wing treble", "Neck", "Fretboard", "Inlays", "Nut jig", "Covers", "DXF"];
  const groups = new Map(partOrder.map((part) => [part, []]));
  for (const info of Object.values(gcode)) if (!groups.has(info.part)) groups.set(info.part, []);
  for (const name of Object.keys(result.files)) {
    const info = programOf(name);
    groups.get(info ? info.part : name.endsWith(".dxf") ? "DXF" : "Model and report").push(name);
  }
  const rank = (name) => programOf(name)?.step ?? 0;
  const titles = {
    Body: "Body — top face up first, then flipped onto the dowels",
    "Wing bass": "Bass wing — from its own blank, glued to the neck-through block",
    "Wing treble": "Treble wing — from its own blank, glued to the neck-through block",
    Neck: "Neck",
    Fretboard: "Fretboard",
    Inlays: "Inlays — the marker pieces, cut from sheet to fit the pockets",
    "Nut jig": "Nut jig — a comb for filing the nut's slots, cut from sheet",
    Covers: "Covers — cut from sheet, in any order",
    DXF: "DXF — templates for a laser cutter, the cover plates and the whole plan",
  };
  for (const [part, members] of groups) {
    if (!members.length) continue;
    const programCount = members.filter(isProgram).length;
    const fold = document.createElement("details");
    fold.className = "file-part";
    const head = document.createElement("summary");
    head.textContent = titles[part] || part;
    const count = document.createElement("span");
    count.className = "note";
    count.textContent = programCount
      ? ` — ${programCount} program${programCount === 1 ? "" : "s"}`
      : ` — ${members.length} file${members.length === 1 ? "" : "s"}`;
    head.appendChild(count);
    fold.appendChild(head);
    const table = document.createElement("table");
    fold.appendChild(table);
    files.appendChild(fold);
    // A program's plot goes on its own row, not one of its own.
    const plots = new Set(members.filter(isProgram).map((name) => programOf(name).preview));
    for (const name of members.filter((n) => !plots.has(n)).sort((a, b) => rank(a) - rank(b))) {
      const plot = programOf(name)?.preview;
      addFile(name, table, plot && plots.has(plot) ? plot : null);
    }
  }

  // The toolpath plots one at a time, chosen from a list by part, each
  // program by its step (the body's top first), or stepped through with
  // the arrows beside it; under them the shown program's tool, time and
  // cutting, and Simulate for it; under the plot the program's own notes,
  // as in its file: what is set up before it and what is left after it.
  const tabs = document.getElementById("tabs");
  const toolpath = document.getElementById("toolpath");
  const notes = document.getElementById("toolpath-notes");
  tabs.innerHTML = "";
  toolpath.innerHTML = "";
  const chooser = document.createElement("select");
  chooser.id = "toolpath-choice";
  chooser.setAttribute("aria-label", "Toolpath plot");
  for (const [part, members] of groups) {
    const plots = members.filter((name) => name.endsWith(".svg")).sort((a, b) => rank(a) - rank(b));
    if (!plots.length) continue;
    const group = document.createElement("optgroup");
    group.label = part;
    for (const name of plots) {
      const option = document.createElement("option");
      option.value = name;
      const step = programOf(name)?.step;
      option.textContent = `${step ? `${step}. ` : ""}${stemOf(name)}`;
      group.appendChild(option);
    }
    chooser.appendChild(group);
  }
  const simulateShown = document.createElement("button");
  simulateShown.type = "button";
  simulateShown.className = "secondary";
  simulateShown.textContent = "Simulate";
  simulateShown.title = "Copy this program to the clipboard and open NC Viewer under the plot";
  const about = document.createElement("span");
  about.className = "note toolpath-about";
  const show = () => {
    toolpath.innerHTML = result.files[chooser.value] || "";
    zoomablePlot(toolpath);
    const info = programOf(chooser.value);
    const program = info && info.file in result.files ? info.file : null;
    about.textContent = info
      ? `${info.tool}: ${info.estimated_minutes} min, ${(info.cutting_length_mm / 1000).toFixed(1)} m of cutting, ` +
        `${info.operations.length} operation${info.operations.length === 1 ? "" : "s"}`
      : "";
    notes.replaceChildren(...(info?.notes || []).map((text) => {
      const item = document.createElement("li");
      item.textContent = text;
      return item;
    }));
    simulateShown.hidden = !program;
    simulateShown.onclick = () => simulate(program, result.files[program], toolpath);
  };
  chooser.addEventListener("change", show);
  const stepper = (label, title, by) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "secondary";
    button.textContent = label;
    button.title = title;
    button.addEventListener("click", () => {
      const count = chooser.options.length;
      if (!count) return;
      chooser.selectedIndex = (chooser.selectedIndex + by + count) % count;
      show();
    });
    return button;
  };
  tabs.append(stepper("‹", "The plot before", -1), chooser, stepper("›", "The next plot", 1), simulateShown, about);
  const first = ["Body_top", "Neck_block_top", "Neck_body_top"]
    .map((name) => gcode[name]?.preview)
    .find((name) => name in result.files);
  if (first) chooser.value = first;
  show();

  function download(name, label) {
    const text = result.files[name];
    const type = name.endsWith(".svg") ? "image/svg+xml"
      : name.endsWith(".json") ? "application/json"
      : name.endsWith(".dxf") ? "application/dxf" : "text/plain";
    const url = URL.createObjectURL(new Blob([text], { type }));
    blobUrls.push(url);
    const link = document.createElement("a");
    link.className = "download";
    link.href = url;
    link.download = name;
    link.textContent = label;
    return link;
  }

  function addFile(name, table, plot) {
    const text = result.files[name];
    const info = programOf(name);
    const row = document.createElement("tr");
    // The name may break after an underscore on a narrow screen.
    row.innerHTML =
      `<td class="step">${info && isProgram(name) ? `${info.step}.` : ""}</td>` +
      `<td class="name">${name.replaceAll("_", "_<wbr>")}</td>` +
      `<td>${(text.length / 1024).toFixed(0)} kB</td><td class="links"></td>`;
    const links = row.lastElementChild;
    links.appendChild(download(name, "Download"));
    if (plot) {
      const link = download(plot, "Plot");
      link.title = `${plot}: the toolpaths drawn over the part`;
      links.appendChild(link);
    }
    if (isProgram(name)) {
      const button = document.createElement("button");
      button.className = "simulate";
      button.textContent = "Simulate";
      button.title = "Copy this program to the clipboard and open NC Viewer below";
      button.addEventListener("click", () => simulate(name, text));
      links.appendChild(button);
    }
    table.appendChild(row);
  }

  const summary = document.getElementById("summary");
  const report = result.report;
  const rows = [];
  for (const [part, stock] of Object.entries(report.stock)) {
    // A part that only fits the machine (machine_x_travel,
    // machine_y_travel) along Y, or every one with machine_blank_axis
    // "y", has its programs turned a quarter; one that fits neither way
    // may be laid diagonally, its pins then off both axes.
    const pins = stock.index_pins_machine_xy;
    const angle = stock.machine_angle_deg;
    const axis = angle === 90 ? 1 : 0;
    const where = !pins.length ? ""
      : angle && angle !== 90 ? `, pins at machine XY ${pins.map((p) => `(${p.join(", ")})`).join(" / ")}`
      : `, pins at machine ${"XY"[axis]} ${pins.map((p) => p[axis]).join(" / ")}`;
    const turned = angle === 90 ? ", turned to run along the machine's Y"
      : angle ? `, laid diagonally at ${angle}° from the machine's X`
      : "";
    const misfit = stock.left_out ? " — too big for the machine: its programs left out"
      : stock.fits_machine === false
        ? ` — too big for the machine as it lies (${stock.machine_span_mm.join(" × ")} mm of travel)`
        : "";
    rows.push([`${part} blank`, `${stock.length_mm} × ${stock.width_mm} × ${stock.thickness_mm} mm${turned}${where}${misfit}`]);
    // The blank leaves waste round the part for clamps: the least without.
    if (stock.least_mm) {
      rows.push([`${part} blank, at least`, `${stock.least_mm.join(" × ")} mm holds the cuts and the pins: enough for vacuum, tape or screws in the waste no program cuts. ${part.replaceAll(" ", "_")}_index_pins says where they and the pins go on it`]);
    }
    // A body glued up from a core and a separate top (body_cap_thickness),
    // the core's own programs, when it has any, run before the glue.
    const layers = stock.separate_top;
    if (layers) {
      const last = ["Body_core_small_routes", "Body_core_top"].find((name) => report.gcode[name]);
      const size = (thickness) => `${stock.length_mm} × ${stock.width_mm} × ${thickness} mm`;
      rows.push([`${part} blank (core + top)`, `${size(layers.core_thickness_mm)} core and ${size(layers.top_thickness_mm)} top; ${last ? `run the Body_core_ programs on the core first, glue the top on after ${last}` : "glue the top on first"}, then Body_index_pins`]);
    }
    // A bought fretboard blank glued on a carrier that takes the pins.
    const carrier = stock.carrier;
    if (carrier) {
      rows.push([`${part} carrier`, `${carrier.length_mm} × ${carrier.width_mm} × ${carrier.thickness_mm} mm under the blank, reaching ${carrier.past_nut_end_mm} mm past its nut end and ${carrier.past_far_end_mm} mm past its far end; the pins go through it`]);
    }
    // A neck blank can be the neck's own plank with a block glued under
    // the headstock end once the neck is cut (neck_blank "laminated").
    const block = stock.laminated && stock.laminated.headstock_block_mm;
    // A scarf blank: the headstock glued on at its angle first
    // (neck_blank "scarf"), the work zero on its break line.
    const scarf = stock.scarf;
    if (scarf) {
      rows.push([`${part} blank (scarf)`, `${scarf.plank_thickness_mm} mm plank sawn across at ${scarf.angle_deg}°, the ${scarf.headstock_piece_thickness_mm} mm headstock piece glued on at its angle (the joint ${scarf.joint_from_nut_mm} mm from the nut, under the fretboard); on a ${scarf.riser_mm} mm riser, work zero on the break line ${scarf.break_from_nut_mm} mm behind the nut. Neck_index_pins says how`]);
    } else if (block) {
      const glued = `${block.length} × ${block.width} × ${block.thickness} mm block under the headstock, from ${block.from_nut} mm behind the nut to past the tip`;
      rows.push(stock.blank === "laminated"
        ? [`${part} blank (laminated)`, `${stock.length_mm} × ${stock.width_mm} × ${stock.laminated.plank_thickness_mm} mm plank first; after ${report.gcode.Neck_back ? "Neck_back" : "Neck_back_finish"} glue a ${glued}, then the Headstock_ programs and the outline`]
        : [`${part} blank, or laminated`, `${stock.length_mm} × ${stock.width_mm} × ${stock.laminated.plank_thickness_mm} mm plank + ${glued} (neck_blank "laminated": the headstock in programs of its own)`]);
    }
  }
  const partRank = (part) => (partOrder.includes(part) ? partOrder.indexOf(part) : partOrder.length);
  const programs = Object.entries(report.gcode).sort(([, a], [, b]) => (
    partRank(a.part) - partRank(b.part) || a.step - b.step
  ));
  // The programs in one line: how many and how long; each one's tool and
  // time in a fold below the summary.
  const minutes = programs.reduce((total, [, info]) => total + info.estimated_minutes, 0);
  const hours = Math.floor(minutes / 60);
  const time = hours ? `${hours} h ${Math.round(minutes - 60 * hours)} min` : `${Math.round(minutes)} min`;
  // Which ways each part fits the machining area (unlimited when not
  // set), whichever way machine_blank_axis lays it: the advice.
  const area = [report.machining.machine_x_travel, report.machining.machine_y_travel]
    .map((travel) => travel ?? "∞").join(" × ");
  rows.push([`Machine fit (${area} mm)`, Object.entries(report.stock).map(([part, stock]) => {
    const ways = stock.machine_ways;
    const verdict = ways.sideways === null ? "fits (no machining area set)"
      : ways.sideways && ways.lengthways ? "fits either way, sideways (X) best"
      : ways.sideways ? "fits sideways (X) only"
      : ways.lengthways ? "fits lengthways (Y) only"
      : ways.diagonal_deg ? `fits only laid diagonally, at ${ways.diagonal_deg}° from X`
      : "too big for it any way";
    return `${part}: needs ${ways.needs_mm.join(" × ")} mm of travel sideways — ${verdict}`;
  }).join("<br>")]);
  rows.push(["Programs", `${programs.length}, about ${time} at the set feeds`]);
  const perProgram = document.querySelector("#summary-programs table");
  // Each with a Plot button that shows its toolpath plot below.
  perProgram.innerHTML = programs.map(([name, info]) => (
    `<tr><th>${info.step}. ${name}</th><td>${info.tool}: ${info.estimated_minutes} min, ` +
    `${(info.cutting_length_mm / 1000).toFixed(1)} m of cutting, ${info.operations.length} operation${info.operations.length === 1 ? "" : "s"}` +
    (info.preview in result.files
      ? ` <button type="button" class="secondary plot-link" data-plot="${info.preview}" title="Show its toolpaths below">Plot</button>`
      : "") +
    "</td></tr>"
  )).join("");
  const rod = report.truss_rod;
  if (rod) {
    const chosen = rod.rod_length_mm === null
      ? `route set by hand, ${rod.route_length_mm} mm`
      : `${rod.rod_length_mm} mm rod (route ${rod.route_length_mm} mm)`;
    const advice = rod.recommended_stock_mm === null
      ? "no stock length fits"
      : `longest stock rod that fits: ${rod.recommended_stock_mm} mm`;
    rows.push(["Truss rod", `${chosen}; the neck takes up to ${rod.longest_fitting_mm} mm, ${advice}`]);
  }
  rows.push(["Version", report.version]);
  summary.innerHTML = rows.map(([k, v]) => `<tr><th>${k}</th><td>${v}</td></tr>`).join("");
}

// A program's Plot in Every program shows its plot in the toolpath view
// and brings it into sight.
document.querySelector("#summary-programs table").addEventListener("click", (event) => {
  const button = event.target.closest(".plot-link");
  const chooser = document.getElementById("toolpath-choice");
  if (!button || !chooser) return;
  chooser.value = button.dataset.plot;
  chooser.dispatchEvent(new Event("change"));
  reveal(document.getElementById("tabs"));
  document.getElementById("tabs").scrollIntoView({ behavior: "smooth", block: "start" });
});

// NC Viewer (ncviewer.com) has no URL or postMessage way to receive a
// program, so the button copies it to the clipboard and opens the viewer
// in an iframe; the user pastes into its editor.
const SIMULATOR_URL = "https://ncviewer.com/";

function simulatorPanel() {
  // A browser that kept an older index.html cached (Safari does) has no
  // panel markup; build it after the downloads table in that case.
  let panel = document.getElementById("simulator");
  if (!panel) {
    panel = document.createElement("div");
    panel.id = "simulator";
    panel.className = "simulator hidden";
    panel.innerHTML =
      '<h2>Simulator <span id="simulator-file" class="note"></span></h2>' +
      '<p id="simulator-hint" class="note"></p>' +
      '<iframe id="simulator-frame" title="NC Viewer G-code simulator" ' +
      'allow="clipboard-read; clipboard-write" ' +
      'style="width:100%;height:640px;border:1px solid #d9cfbd;border-radius:6px;background:#fff"></iframe>';
    const files = document.getElementById("files");
    files.parentNode.insertBefore(panel, files.nextSibling);
  }
  return panel;
}

// ``after``: the element the panel shows under — the downloads table, or
// the body editor's own list of a single feature's files (the results,
// and so the table, may still be hidden before the first build).
async function simulate(name, text, after = document.getElementById("files")) {
  const panel = simulatorPanel();
  if (panel.previousElementSibling !== after) after.after(panel);
  const frame = document.getElementById("simulator-frame");
  const hint = document.getElementById("simulator-hint");
  document.getElementById("simulator-file").textContent = `— ${name}`;
  panel.classList.remove("hidden");
  if (!frame.src) frame.src = SIMULATOR_URL;
  let copied = false;
  try {
    await navigator.clipboard.writeText(text);
    copied = true;
  } catch (error) {
    console.warn("Clipboard write failed", error);
  }
  hint.className = copied ? "note ok" : "note bad";
  hint.textContent = copied
    ? `${name} is on the clipboard: click into the NC Viewer editor below, select all (Ctrl/Cmd+A), paste (Ctrl/Cmd+V) and press Plot — or drop the downloaded file onto it.`
    : `Could not copy to the clipboard: download ${name} and drop it onto NC Viewer below, or open it there with its file button.`;
  reveal(panel);
  panel.scrollIntoView({ behavior: "smooth", block: "start" });
}

function reset() {
  renderForm();
  clearError();
}

// The styles offered for the instrument, under it, a picture each (drawn
// when the site is built, tools/build_site.py): a whole instrument in
// one choice (its body, neck, pickups, bridge and the rest), the quick way
// in among the many settings. A new form (another instrument, Reset, a
// design loaded) shows none chosen.
function showStyles() {
  const instrument = instrumentSelect.value;
  const offered = Object.entries(schema.styles || {})
    .filter(([, style]) => style.instruments.includes(instrument));
  styleChoice.replaceChildren(...offered.map(([key, style]) => {
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.style = key;
    button.setAttribute("aria-pressed", "false");
    const picture = document.createElement("img");
    picture.src = `styles/${instrument}_${key}.svg?v=${runningManifest?.build || ""}`;
    picture.alt = "";
    const name = document.createElement("span");
    name.textContent = style.label;
    button.append(picture, name);
    button.addEventListener("click", () => loadStyle(key));
    return button;
  }));
  styleChoice.closest(".instrument").hidden = offered.length === 0;
}

// Load a style as a design (webapp.style_design): every setting back to
// the instrument's defaults, then the style's own, the guitar's name kept.
async function loadStyle(key) {
  const label = schema.styles[key].label;
  if (form.querySelector(".changed") && !(await askConfirm(
    `Start from the ${label}? Every setting goes back to the instrument's defaults, then the style sets its own.`
  ))) return;
  clearError();
  pyodide.globals.set("style_args", JSON.stringify([instrumentSelect.value, key, guitarName.value.trim()]));
  const design = JSON.parse(pyodide.runPython(
    "import json\nfrom cncguitarwizard.webapp import style_design\n" +
    "json.dumps(style_design(*json.loads(style_args)))"
  ));
  if (design.error) {
    showError(design.error);
    return;
  }
  applyDesign(design);
  styleChoice.querySelector(`[data-style="${key}"]`).setAttribute("aria-pressed", "true");
  setStatus(`Loaded the ${label}${repairNote(await repairDesign())}: build it, or change what you like first.`, "ok");
}

// ---------------------------------------------------------------------------
// Save and load a design: every form value — the instrument, the drawn body
// outline and headstock edges included — as one JSON file on the user's own
// computer.

const DESIGN_FORMAT = "cncguitarwizard-design";
// The same as webapp.DESIGN_VERSION: an older design's values are brought up to date.
const DESIGN_VERSION = 2;

function designDocument() {
  const values = collectValues();
  const { instrument, ...prototype } = values.prototype;
  return {
    format: DESIGN_FORMAT,
    version: DESIGN_VERSION,
    saved: new Date().toISOString(),
    app: window.CNCGW_MANIFEST ? window.CNCGW_MANIFEST.wheel : null,
    name: guitarName.value.trim(),
    instrument,
    prototype,
    machining: values.machining,
  };
}

// Download the last build's NC programs or DXF files in one ZIP, named for
// the guitar (Python packs it: ``packer`` is webapp.nc_archive or
// webapp.dxf_archive).
async function downloadZip(button, packer) {
  button.disabled = true;
  try {
    pyodide.globals.set("guitar_name", guitarName.value);
    const archive = await runPython(
      `import json\nfrom cncguitarwizard.webapp import ${packer}\n` +
      `json.dumps(${packer}(guitar_name))`
    );
    if (archive.error) {
      showError(archive.error);
      return;
    }
    const bytes = Uint8Array.from(atob(archive.data), (c) => c.charCodeAt(0));
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([bytes], { type: "application/zip" }));
    link.download = archive.name;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    setStatus(`Saved ${archive.name}`, "ok");
  } catch (error) {
    showError(`Cannot make the ZIP: ${error}`);
  } finally {
    button.disabled = false;
  }
}

// A button for each other 3D format (schema.model_formats): the built model
// made here in the browser and saved as a ZIP, each part a file of its own
// and the whole guitar one more, no FreeCAD needed. model_worker.js runs
// the build's FreeCAD script on OpenCascade (backends.occt) off the page's
// thread; one worker holds one model, so a new build starts a fresh one.
let lastModelScript = null;
const modelExport = { worker: null, script: null, busy: false };

function showExportFormats() {
  const holder = document.getElementById("export-formats");
  for (const [format, meaning] of Object.entries(schema.model_formats || {})) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "secondary";
    button.textContent = meaning.split(":")[0];
    button.title = `${meaning} — made here in your browser from the built 3D model: a ZIP with each part a file of its own and the whole guitar`;
    button.addEventListener("click", () => exportModel(format));
    holder.appendChild(button);
  }
}

async function exportModel(format) {
  const kind = format.toUpperCase();
  if (!lastModelScript) {
    showError(`Build the guitar first: the ${kind} is made from its 3D model.`);
    return;
  }
  if (modelExport.busy) return;
  if (modelExport.worker && modelExport.script !== lastModelScript) {
    modelExport.worker.terminate();
    modelExport.worker = null;
  }
  if (!modelExport.worker) {
    modelExport.worker = new Worker("model_worker.js", { type: "module" });
    modelExport.script = lastModelScript;
  }
  const buttons = [...document.querySelectorAll("#export-formats button")];
  modelExport.busy = true;
  for (const button of buttons) button.disabled = true;
  clearError();
  const started = performance.now();
  // A big cut can take minutes with no news from the worker: the time
  // spent so far, every second, shows it is still at work.
  let latest = "the 3D model is built here in your browser (a minute or more)…";
  const showProgress = () => setStatus(`Making the ${kind} (${timeSince(started)}): ${latest}`);
  showProgress();
  const ticking = setInterval(showProgress, 1000);
  try {
    const { name, bytes } = await new Promise((resolve, reject) => {
      modelExport.worker.onmessage = ({ data }) => {
        if (data.type === "progress") {
          latest = data.text;
          showProgress();
        } else if (data.type === "done") resolve(data);
        else reject(new Error(data.text));
      };
      modelExport.worker.onerror = (event) => reject(new Error(event.message || "the model's worker stopped"));
      modelExport.worker.postMessage({
        wheel: wheelHref, script: lastModelScript, format, name: fileStem(guitarName.value),
      });
    });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([bytes], { type: "application/zip" }));
    link.download = name;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    setStatus(`Saved ${name} (made in ${timeSince(started)})`, "ok");
  } catch (error) {
    // A model that failed leaves its worker no use: a fresh one next time.
    modelExport.worker?.terminate();
    modelExport.worker = null;
    showError(`Cannot make the ${kind}: ${error.message}`);
    setStatus(`${kind} failed`, "bad");
  } finally {
    clearInterval(ticking);
    modelExport.busy = false;
    for (const button of buttons) button.disabled = false;
  }
}

// The time since `started` (a performance.now()), as "45 s" or "3 min 5 s".
function timeSince(started) {
  const seconds = Math.round((performance.now() - started) / 1000);
  return seconds < 60 ? `${seconds} s` : `${Math.floor(seconds / 60)} min ${seconds % 60} s`;
}

// A file name from the guitar's name, as Python makes the ZIP's.
function fileStem(name) {
  return name.trim().replace(/[^\p{L}\p{N}_ .-]+/gu, "-").replace(/[\s-]*-[\s-]*/g, "-")
    .replace(/^[ .-]+|[ .-]+$/g, "").slice(0, 80);
}

function saveDesign() {
  try {
    const design = designDocument();
    const name = designFileName(design);
    downloadDesign(design, name);
    designSaved(design, name);
  } catch (error) {
    showError(`Cannot save the design: ${error.message}`);
  }
}

// Save as…: the design under a name asked for, in a folder asked for where
// the browser can. The guitar takes the name, so that Save design and the
// NC download go on with it.
async function saveDesignAs() {
  try {
    const design = designDocument();
    const suggested = designFileName(design);
    const file = await askDesignFile(suggested);
    if (!file) return;
    if (file.name !== suggested) design.name = file.name.replace(/\.json$/i, "");
    if (file.stream) {
      await file.stream.write(designText(design));
      await file.stream.close();
    } else {
      downloadDesign(design, file.name);
    }
    guitarName.value = design.name;
    guitarName.dispatchEvent(new Event("input"));
    designSaved(design, file.name);
  } catch (error) {
    showError(`Cannot save the design: ${error.message}`);
  }
}

// The file to save a design as, or null when called off: its name and the
// stream to write it with, from the browser's own dialog. Safari and
// Firefox have none, and a browser may let no page write files: the page
// then asks the name alone, and the design is downloaded (no stream).
async function askDesignFile(suggested) {
  if (window.showSaveFilePicker) {
    try {
      const file = await window.showSaveFilePicker({
        suggestedName: suggested,
        types: [{ description: "CNCguitarwizard design", accept: { "application/json": [".json"] } }],
      });
      return { name: file.name, stream: await file.createWritable() };
    } catch (error) {
      if (error.name === "AbortError") return null;
    }
  }
  const dialog = document.getElementById("save-as-dialog");
  const input = dialog.querySelector("input");
  input.value = suggested.replace(/\.json$/, "");
  dialog.returnValue = "";
  dialog.showModal();
  input.select();
  await new Promise((resolve) => dialog.addEventListener("close", resolve, { once: true }));
  if (dialog.returnValue !== "save") return null;
  const stem = fileStem(input.value);
  return { name: stem ? `${stem}.json` : suggested, stream: null };
}

function designFileName(design) {
  const stem = fileStem(design.name);
  return stem
    ? `${stem}.json`
    : `cncguitarwizard-${design.instrument}-${design.saved.slice(0, 10)}.json`;
}

function designText(design) {
  return JSON.stringify(design, null, 2) + "\n";
}

function downloadDesign(design, name) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([designText(design)], { type: "application/json" }));
  link.download = name;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

function designSaved(design, name) {
  setStatus(`Saved ${name}`, "ok");
  markSaved();
  rememberDesign(design, name);
}

// An editor's outline as an SVG template to draw in another program, and
// read back from one (webapp.outline_template / import_outline): the
// body's, the headstock's or the inlay marker's.
const outlineFile = document.getElementById("outline-file");

function outlineEditor(part) {
  return { body: bodyEditor, headstock: headstockEditor, inlay: inlayEditor }[part];
}

async function exportOutline(part, kind = "svg") {
  const editor = outlineEditor(part);
  if (!pyodide) return;
  let payload;
  try {
    payload = collectValues();
  } catch (error) {
    editor.setStatus(`Cannot export the outline: ${error.message}`, "bad");
    return;
  }
  pyodide.globals.set("payload_json", JSON.stringify(payload));
  pyodide.globals.set("outline_part", part);
  pyodide.globals.set("outline_kind", kind);
  const result = await runPython(
    "import json\nfrom cncguitarwizard.webapp import outline_template\n" +
    "json.dumps(outline_template(json.loads(payload_json), outline_part, outline_kind))"
  );
  if (result.error) {
    editor.setStatus(`Cannot export the outline: ${result.error}`, "bad");
    return;
  }
  const name = saveTemplate(result[kind], `${part}-outline`, kind);
  editor.setStatus(kind === "dxf"
    ? `Saved ${name}: edit the outline on layer cgwOutline, keep the red marks (cgwMarkA–C), then Import DXF.`
    : `Saved ${name}: edit the black outline, keep the red marks, then Import SVG.`, "ok");
}

// Download a template (SVG or DXF) named after the guitar; return its
// file name.
function saveTemplate(text, what, kind) {
  const link = document.createElement("a");
  const type = kind === "dxf" ? "application/dxf" : "image/svg+xml";
  link.href = URL.createObjectURL(new Blob([text], { type }));
  link.download = `${fileStem(guitarName.value) || "cncguitarwizard"}-${what}.${kind}`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  return link.download;
}

async function importOutline(part, file) {
  const editor = outlineEditor(part);
  if (!pyodide || !editor.layout) return;
  let payload;
  try {
    payload = collectValues();
  } catch (error) {
    editor.setStatus(`Cannot import ${file.name}: ${error.message}`, "bad");
    return;
  }
  pyodide.globals.set("payload_json", JSON.stringify(payload));
  pyodide.globals.set("outline_part", part);
  pyodide.globals.set("outline_svg", await file.text());
  const result = await runPython(
    "import json\nfrom cncguitarwizard.webapp import import_outline\n" +
    "json.dumps(import_outline(json.loads(payload_json), outline_part, outline_svg))"
  );
  if (result.error) {
    editor.setStatus(`Cannot import ${file.name}: ${result.error}`, "bad");
    return;
  }
  const values = result.values;
  if (part === "body") {
    bodyEditor.points = values.control_points;
    // A pattern drawn in the template's Pattern layer: the engraving's
    // fields (drawn lines, or none), set as if chosen in the form.
    for (const [name, value] of Object.entries(values)) {
      if (name === "control_points") continue;
      const control = form.querySelector(`[data-set="prototype"][data-name="${name}"]`);
      if (control) setControlValue(control, value);
    }
  } else if (part === "headstock") {
    headstockEditor.edges = { bass: values.headstock_bass_edge, treble: values.headstock_treble_edge };
    headstockEditor.tip = values.headstock_tip_points;
    // Lines drawn on the face (or none), set as if typed in the form.
    if (values.headstock_engraving_lines) {
      setControlValue(form.querySelector('[data-set="prototype"][data-name="headstock_engraving_lines"]'),
        values.headstock_engraving_lines);
    }
  } else {
    // Its corners, a drawn marker from now on (commit sets the style).
    inlayEditor.points = values.inlay_points;
  }
  // One change to undo; the drawing then says what still does not fit,
  // after what the import made of the file.
  editor.commit();
  editor.notice = result.message;
  editor.draw();
}

// An editor's status: what an import made (its notice, kept until the
// next change in the editor) on a line of its own, then how the drawing
// stands — what does not fit in red and bold.
function showEditorStatus(editor, text, kind) {
  editor.status.className = "note editor-status";
  editor.status.replaceChildren();
  if (editor.notice) {
    const notice = document.createElement("span");
    notice.className = "status-notice";
    notice.textContent = editor.notice;
    editor.status.appendChild(notice);
  }
  const message = document.createElement("span");
  message.className = `status-message ${kind || ""}`.trim();
  message.textContent = text;
  editor.status.appendChild(message);
}

// Put one saved value into its form control, as if typed or picked.
// Set a form field, as typing or choosing it would. ``settled`` false (a
// copy of it being typed in) gives it only the "input" event: the
// "change", whose work is heavy (the editors and drawings worked out
// again, a step kept to undo), waits until the value is entered.
function setControlValue(control, value, settled = true) {
  if (control.tagName === "SELECT") {
    control.value = String(value);
    control.dispatchEvent(new Event("change", { bubbles: true }));
    return;
  }
  const type = control.dataset.type;
  if (type === "bool") control.checked = Boolean(value);
  else if (type === "float" || type === "int") control.value = String(value);
  else if (type === "optional_float") control.value = value === null ? "" : String(value);
  else if (type === "str") control.value = String(value);
  else control.value = JSON.stringify(value);
  control.dispatchEvent(new Event("input", { bubbles: true }));
  if (settled) control.dispatchEvent(new Event("change", { bubbles: true }));
}

// Apply saved values to one parameter set; return the names the form
// does not know (from another version), which are skipped.
function applyValues(set, values) {
  const unknown = [];
  for (let [name, value] of Object.entries(values || {})) {
    // Older designs could name the traced DXF body; its drawn template
    // ("Design by Jone", the guitar's default body) is the same body with
    // the same placements, so the saved placements go onto it.
    if (set === "prototype" && name === "body_shape" && value?.kind === "design_by_jone") {
      const guitarBody = schema.prototype
        .flatMap((group) => group.fields)
        .find((field) => field.name === "body_shape").default;
      value = { ...guitarBody, ...value, kind: "your_design" };
    }
    const variant = form.querySelector(`.variant[data-set="${set}"][data-name="${name}"]`);
    if (variant && value && typeof value === "object" && "kind" in value) {
      const kind = variant.querySelector("select.kind");
      if (![...kind.options].some((option) => option.value === value.kind)) {
        unknown.push(`${name}.kind`);
        continue;
      }
      kind.value = value.kind;
      kind.dispatchEvent(new Event("change"));
      const { kind: _, ...fields } = value;
      unknown.push(...applyValues(`${set}.${name}`, fields).map((n) => `${name}.${n}`));
      continue;
    }
    const control = form.querySelector(`[data-set="${set}"][data-name="${name}"]`);
    if (!control) {
      unknown.push(name);
      continue;
    }
    setControlValue(control, value);
  }
  return unknown;
}

// The design as the page was last left: saved after every settled change
// (and the guitar's name), put back on loading. Each tab keeps its own
// (sessionStorage), so that tabs side by side leave each other's alone; the
// browser keeps the one of the tab last changed or looked at, for the next
// visit. A design that cannot be put back is passed over; Reset starts
// afresh.
const LAST_DESIGN = "cncguitarwizard.lastDesign";
const SAVED_DESIGN = "cncguitarwizard.savedDesign";  // see markSaved
const TAB_LOCK = "cncguitarwizard.tab";
let autosaveReady = false;
const tabOpened = openTab();

// Every open tab holds a lock: a new one takes the browser's design only
// where no other does, and is else a new design's. Returns whether it is.
async function openTab() {
  let beside = false;
  try {
    if (sessionStorage.getItem(LAST_DESIGN) === null) {
      // Without locks (a page served with no https) it is as if alone.
      const held = (await navigator.locks?.query())?.held ?? [];
      beside = held.some((lock) => lock.name === TAB_LOCK);
      for (const key of [LAST_DESIGN, SAVED_DESIGN]) {
        sessionStorage.setItem(key, (!beside && localStorage.getItem(key)) || "");
      }
    }
    // Held until the tab is closed or left.
    navigator.locks?.request(TAB_LOCK, { mode: "shared" }, () => new Promise(() => {}));
  } catch {
    // No storage (a private window): nothing is put back.
  }
  return beside;
}

// The tab's own design, if it has one yet, as the browser's too.
function keepInBrowser() {
  if (!sessionStorage.getItem(LAST_DESIGN)) return;
  for (const key of [LAST_DESIGN, SAVED_DESIGN]) {
    localStorage.setItem(key, sessionStorage.getItem(key) || "");
  }
}

function autosave() {
  if (!autosaveReady) return;
  try {
    sessionStorage.setItem(LAST_DESIGN, JSON.stringify(designDocument()));
    keepInBrowser();
  } catch {
    // No storage (a private window, or full), or a field mid-edit.
  }
}

document.addEventListener("visibilitychange", () => {
  if (document.hidden) return;
  try {
    keepInBrowser();
  } catch {
    // No storage.
  }
});

function restoreLastDesign() {
  let text = null;
  try {
    text = sessionStorage.getItem(LAST_DESIGN);
    savedDesign = sessionStorage.getItem(SAVED_DESIGN) || null;
  } catch {
    return false;
  }
  if (!text) return false;
  try {
    applyDesign(JSON.parse(text));
    return true;
  } catch (error) {
    console.warn("The last design could not be put back:", error);
    return false;
  }
}

function applyDesign(design) {
  if (!design || design.format !== DESIGN_FORMAT) {
    throw new Error("This is not a CNCguitarwizard design file.");
  }
  if (!(design.instrument in schema.instruments)) {
    throw new Error(`Unknown instrument ${JSON.stringify(design.instrument)}.`);
  }
  // An older design's outdated values are brought up to date first
  // (webapp.upgrade_design).
  pyodide.globals.set("design_json", JSON.stringify(design));
  design = JSON.parse(pyodide.runPython(
    "import json\nfrom cncguitarwizard.webapp import upgrade_design\n" +
    "json.dumps(upgrade_design(json.loads(design_json)))"
  ));
  instrumentSelect.value = design.instrument;
  instrumentSelect.dataset.current = design.instrument;
  guitarName.value = typeof design.name === "string" ? design.name : "";
  syncTitle();
  renderForm();
  const unknown = [
    ...applyValues("prototype", design.prototype),
    ...applyValues("machining", design.machining),
  ];
  applyStringLimits();
  headstockEditor.sync();
  heelEditor.sync();
  inlayEditor.scheduleRefresh();
  // The body editor draws the loaded outline, not the start shape it was
  // shown while the form was being filled in.
  bodyEditor.reloadPoints();
  bodyEditor.scheduleRefresh();
  return unknown;
}

async function loadDesign(file) {
  clearError();
  let design;
  try {
    design = JSON.parse(await file.text());
  } catch (error) {
    showError(`Cannot load ${file.name}: ${error.message}`);
    return;
  }
  putDesign(design, file.name);
}

// A design put back in the page (the last one, on loading) or loaded
// never stays in error: whatever would make an editor show red (an
// error, a neck bolt with no room, a feature outside the outline) is put
// back to its default — a field whose value does not read first, then
// the changed settings that cause it, found by trying them
// (webapp.repair_design). Returns the names of the settings put back;
// Undo takes them back.
async function repairDesign() {
  const names = [];
  for (let tries = 0; tries < 50; tries++) {
    try {
      collectValues();
      break;
    } catch (error) {
      if (!(error instanceof FieldError) || !error.field) return names;
      setControlValue(error.field, defaultValue(error.field));
      names.push(error.field.dataset.name);
    }
  }
  const controls = [...form.querySelectorAll(".changed")].filter((control) =>
    control.matches("select.kind")
      ? control.closest(".variant").dataset.set.startsWith("prototype")
      : (control.dataset.set || "").startsWith("prototype") && control.dataset.name);
  const changes = controls.map((control) => {
    if (!control.matches("select.kind")) {
      return { set: control.dataset.set, name: control.dataset.name, default: defaultValue(control) };
    }
    const variant = control.closest(".variant");
    return { set: variant.dataset.set, name: variant.dataset.name, default: defaultValue(control), kind: true };
  });
  pyodide.globals.set("payload_json", JSON.stringify(collectValues()));
  pyodide.globals.set("changes_json", JSON.stringify(changes));
  const result = await runPython(
    "import json\nfrom cncguitarwizard.webapp import repair_design\n" +
    "json.dumps(repair_design(json.loads(payload_json), json.loads(changes_json)))"
  );
  for (const index of result.reset) {
    setControlValue(controls[index], changes[index].default);
    names.push(changes[index].name);
  }
  return names;
}

// What repairDesign put back, for the status line.
function repairNote(names) {
  return names.length
    ? ` · put back to default, as it showed an error: ${names.map(fieldLabel).join(", ")} (Undo takes it back)`
    : "";
}

// A design put on the form, from a file or Recent: said so, kept as the
// one last saved, and first among the recent ones.
async function putDesign(design, name) {
  clearError();
  try {
    const unknown = applyDesign(design);
    setStatus(`Loaded ${name}${repairNote(await repairDesign())}`, "ok");
    markSaved();
    rememberDesign(design, name);
    if (unknown.length) {
      showError(`Loaded ${name}, but skipped settings this version does not have: ${unknown.join(", ")}.`);
    }
  } catch (error) {
    showError(`Cannot load ${name}: ${error.message}`);
  }
}

// The designs last saved or loaded in this browser, newest first, by
// their file names (one saved again takes its old place's), in Recent
// beside Load design: one chosen is loaded as its file would be.
const RECENT_DESIGNS = "cncguitarwizard.recentDesigns";
const RECENT_COUNT = 6;
const recentMenu = document.getElementById("recent-designs");

function recentDesigns() {
  try {
    const list = JSON.parse(localStorage.getItem(RECENT_DESIGNS));
    return Array.isArray(list) ? list : [];
  } catch {
    return [];  // no storage, or nothing readable kept
  }
}

function rememberDesign(design, name) {
  const list = [{ name, design }, ...recentDesigns().filter((entry) => entry.name !== name)];
  try {
    localStorage.setItem(RECENT_DESIGNS, JSON.stringify(list.slice(0, RECENT_COUNT)));
  } catch {
    // No storage, or full: Recent stays as it was.
  }
  showRecentDesigns();
}

function showRecentDesigns() {
  const list = recentDesigns();
  recentMenu.hidden = list.length === 0;
  recentMenu.querySelector(".menu-items").replaceChildren(...list.map(({ name, design }) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "secondary";
    button.textContent = name;
    const instrument = schema?.instruments?.[design.instrument]?.label ?? design.instrument;
    const day = typeof design.saved === "string" ? ` · saved ${design.saved.slice(0, 10)}` : "";
    button.title = `${instrument}${day}`;
    button.addEventListener("click", async () => {
      if (form.querySelector(".changed") && !(await askConfirm(
        `Load ${name}? Every current value is replaced by the design's.`
      ))) return;
      putDesign(design, name);
    });
    return button;
  }));
}

// ---------------------------------------------------------------------------
// Undo and redo: the design's values are kept after every change — a drag,
// a template or a removal in an editor, a field changed in the form, a
// reset, an instrument switch or a loaded design — so each can be stepped
// back and forward again. One history serves the whole page: the Undo and
// Redo buttons (beside Reset and in each editor's pane) and Ctrl/Cmd+Z,
// Ctrl/Cmd+Shift+Z or Ctrl+Y step through it.

const HISTORY_LIMIT = 100;

// Values put in from outside the editors (an undo, a group's reset): the
// editors redraw from the form.
function redrawEditors() {
  applyStringLimits();
  syncMirrors();
  headstockEditor.sync();
  heelEditor.sync();
  inlayEditor.scheduleRefresh();
  bodyEditor.reloadPoints();
  bodyEditor.scheduleRefresh();
}

const undoHistory = {
  undo: [],       // the values before each change (JSON), the latest last
  redo: [],
  current: null,  // the values as they are
  timer: null,
  restoring: false,
  pointerDown: false,

  snapshot() {
    try {
      return JSON.stringify(collectValues());
    } catch (error) {
      return null;  // a field still being typed
    }
  },

  // Start afresh on the form just drawn.
  start() {
    this.undo = [];
    this.redo = [];
    this.current = this.snapshot();
    this.update();
  },

  // Values may have changed: keep them once things settle (a drag ended,
  // a load or a template has put all its values in).
  note() {
    if (this.restoring) return;
    clearTimeout(this.timer);
    this.timer = setTimeout(() => this.flush(), 300);
  },

  flush() {
    clearTimeout(this.timer);
    this.timer = null;
    if (this.restoring) return;
    if (this.pointerDown) {
      this.note();
      return;
    }
    const now = this.snapshot();
    if (now === null || now === this.current) return;
    // Started on values that could not be read (a field not yet valid):
    // these are the first, nothing to undo to.
    if (this.current === null) {
      this.current = now;
      this.update();
      return;
    }
    this.undo.push(this.current);
    if (this.undo.length > HISTORY_LIMIT) this.undo.shift();
    this.redo = [];
    this.current = now;
    this.update();
  },

  undoStep() {
    this.flush();
    if (!this.undo.length) return;
    this.redo.push(this.current);
    this.restore(this.undo.pop());
  },

  redoStep() {
    this.flush();
    if (!this.redo.length) return;
    this.undo.push(this.current);
    this.restore(this.redo.pop());
  },

  // Put kept values back: only those that differ, as a loaded design's
  // are (another instrument's form drawn first), and redraw the editors.
  restore(json) {
    const target = JSON.parse(json);
    const { instrument, ...prototype } = target.prototype;
    this.restoring = true;
    try {
      if (instrument !== instrumentSelect.value) {
        instrumentSelect.value = instrument;
        instrumentSelect.dataset.current = instrument;
        renderForm();
      }
      let now = null;
      try {
        now = collectValues();
      } catch (error) {
        // A field mid-edit: every value goes back.
      }
      const differing = (set, values) => Object.fromEntries(Object.entries(values).filter(
        ([name, value]) => !now || JSON.stringify(value) !== JSON.stringify(now[set][name])
      ));
      applyValues("prototype", differing("prototype", prototype));
      applyValues("machining", differing("machining", target.machining));
      redrawEditors();
    } finally {
      this.restoring = false;
      clearTimeout(this.timer);
    }
    this.current = this.snapshot() || json;
    this.update();
  },

  // The fields a kept step differs from the values now in, named as the
  // form labels them (a variant's own fields after it: "Bridge · String
  // spacing"), for the buttons' tooltips.
  changes(json) {
    const kept = JSON.parse(json), now = JSON.parse(this.current);
    const names = [];
    for (const set of ["prototype", "machining"]) {
      for (const name of new Set([...Object.keys(kept[set]), ...Object.keys(now[set])])) {
        const a = kept[set][name], b = now[set][name];
        if (JSON.stringify(a) === JSON.stringify(b)) continue;
        if (a && b && typeof a === "object" && a.kind !== undefined && a.kind === b.kind) {
          for (const sub of Object.keys(a)) {
            if (JSON.stringify(a[sub]) !== JSON.stringify(b[sub])) names.push(`${fieldLabel(name)} · ${fieldLabel(sub)}`);
          }
        } else {
          names.push(fieldLabel(name));
        }
      }
    }
    if (names.length > 4) return `${names.slice(0, 4).join(", ")} and ${names.length - 4} more`;
    return names.join(", ") || "the last change";
  },

  update() {
    const label = (stack) => (stack.length ? this.changes(stack[stack.length - 1]) : "");
    const undone = label(this.undo), redone = label(this.redo);
    for (const button of document.querySelectorAll(".undo-button")) {
      button.disabled = !this.undo.length;
      button.title = undone ? `Undo: ${undone} (Ctrl/Cmd+Z)` : "Nothing to undo";
    }
    for (const button of document.querySelectorAll(".redo-button")) {
      button.disabled = !this.redo.length;
      button.title = redone ? `Redo: ${redone} (Ctrl/Cmd+Shift+Z)` : "Nothing to redo";
    }
    autosave();
    markStale();
    countChanged();
    markUnsaved();
    settingPictures.changed();
    // An editor's drag writes its values with no change event of the
    // form's: this one tells of every change, however it was made.
    document.dispatchEvent(new CustomEvent("cgw-design-changed"));
  },
};
guitarName.addEventListener("input", () => {
  autosave();
  syncTitle();
  markUnsaved();
});

// Save design is marked while the design differs from the one last saved
// or loaded in this tab (kept with the design, so that a reload still
// knows it: restoreLastDesign); with none saved or loaded yet, once a
// setting is changed or the guitar named.
const saveDesignTitle = saveDesignButton.title;
let savedDesign = null;

function designKey() {
  return `${guitarName.value.trim()}\n${undoHistory.current}`;
}

function markSaved() {
  undoHistory.flush();  // a change still settling is part of it
  savedDesign = designKey();
  try {
    sessionStorage.setItem(SAVED_DESIGN, savedDesign);
    keepInBrowser();
  } catch {
    // No storage: remembered until the page is left.
  }
  markUnsaved();
}

function markUnsaved() {
  if (undoHistory.current === null) return;  // a field mid-edit
  const unsaved = savedDesign === null
    ? form.querySelector(".changed") !== null || guitarName.value.trim() !== ""
    : designKey() !== savedDesign;
  saveDesignButton.classList.toggle("unsaved", unsaved);
  saveDesignButton.title = unsaved ? `${saveDesignTitle} · changed since last saved` : saveDesignTitle;
}

// A drag writes its values when it ends; until then nothing is kept.
window.addEventListener("pointerdown", () => { undoHistory.pointerDown = true; }, true);
for (const type of ["pointerup", "pointercancel"]) {
  window.addEventListener(type, () => { undoHistory.pointerDown = false; }, true);
}
form.addEventListener("change", () => undoHistory.note());
document.addEventListener("click", (event) => {
  if (event.target.closest(".undo-button")) undoHistory.undoStep();
  else if (event.target.closest(".redo-button")) undoHistory.redoStep();
});
// Ctrl/Cmd+Enter builds, from anywhere on the page (a field being typed
// in too: its value is read as it stands).
document.addEventListener("keydown", (event) => {
  if (event.key !== "Enter" || !(event.ctrlKey || event.metaKey) || event.altKey) return;
  if (buildButton.disabled || document.querySelector("dialog[open]")) return;
  event.preventDefault();
  build();
});

// Ctrl/Cmd+S saves the design (with Shift as another) and Ctrl/Cmd+O opens
// one, as Save design, Save as and Load design do, in place of the
// browser's own saving and opening.
document.addEventListener("keydown", (event) => {
  if (!(event.ctrlKey || event.metaKey) || event.altKey) return;
  const key = event.key.toLowerCase();
  if (key !== "s" && (key !== "o" || event.shiftKey)) return;
  event.preventDefault();
  if (document.querySelector("dialog[open]")) return;
  if (key === "s" && !saveDesignButton.disabled) (event.shiftKey ? saveDesignAs : saveDesign)();
  if (key === "o" && !loadDesignButton.disabled) loadDesignFile.click();
});

document.addEventListener("keydown", (event) => {
  if (!(event.ctrlKey || event.metaKey) || event.altKey || !schema) return;
  const key = event.key.toLowerCase();
  const redo = (key === "z" && event.shiftKey) || (key === "y" && !event.shiftKey);
  if (!redo && !(key === "z" && !event.shiftKey)) return;
  // Text being typed keeps the browser's own undo.
  const target = event.target;
  const typing = target.isContentEditable || target.tagName === "TEXTAREA"
    || (target.tagName === "INPUT" && !["checkbox", "radio", "button", "file"].includes(target.type));
  if (typing || document.querySelector("dialog[open]")) return;
  event.preventDefault();
  if (redo) undoHistory.redoStep();
  else undoHistory.undoStep();
});

// ---------------------------------------------------------------------------
// "Your design" body editor: drag the outline's control points over the
// fixed features (neck, pocket, routes, cavities), which Python lays out.
// The outline is the same closed Catmull-Rom spline Python builds, and the
// points are written back to the body_shape.control_points field as JSON.

const SVG_NS = "http://www.w3.org/2000/svg";

function closedCatmullRom(points, samples) {
  const out = [];
  const n = points.length;
  for (let i = 0; i < n; i++) {
    splineSegment(points[(i - 1 + n) % n], points[i], points[(i + 1) % n], points[(i + 2) % n], samples, out);
  }
  return out;
}

// An open curve through the points, both ends included: each end stands
// in for its own missing neighbour (as geometry.primitives.open_catmull_rom).
function openCatmullRom(points, samples) {
  const out = [];
  const n = points.length;
  for (let i = 0; i < n - 1; i++) {
    splineSegment(points[Math.max(i - 1, 0)], points[i], points[i + 1], points[Math.min(i + 2, n - 1)], samples, out);
  }
  out.push([points[n - 1][0], points[n - 1][1]]);
  return out;
}

// A drawn point may be a sharp corner, marked as its third item: the
// curve leaves it toward its next point and comes in toward it from its
// previous one, so it runs straight between two corners
// (geometry.primitives.spline.CORNER).
const CORNER = "corner";
const isCorner = (point) => point[2] === CORNER;
// A drawn polygon is the other way round: straight between its points,
// but rounded through a point marked round (spline.ROUND).
const ROUND = "round";
const isRound = (point) => point[2] === ROUND;
// A drawn point put at [x, y], its mark kept.
const movedPoint = (point, [x, y]) => (point.length === 3 ? [x, y, point[2]] : [x, y]);
// A drawn point made a sharp corner, or round again.
const toggledCorner = (point) => (isCorner(point) ? [point[0], point[1]] : [point[0], point[1], CORNER]);
// A drawn polygon's point made round, or a corner again.
const toggledRound = (point) => (isRound(point) ? [point[0], point[1]] : [point[0], point[1], ROUND]);
// A drawn point to a tenth of a mm, its mark kept.
const roundedPoint = (point) => movedPoint(point, [Math.round(point[0] * 10) / 10, Math.round(point[1] * 10) / 10]);

// Whether a pointer has moved far enough from its press to be a drag
// (a double-click's jitter is not).
const stirred = (press, now) => Math.hypot(now.clientX - press.clientX, now.clientY - press.clientY) > 2;

// The span of a drawn line nearest [x, y], as the index of its first
// point, from the line's samples (samples a span): for a closed outline
// it may be the last, back to the first.
function nearestSpan(samples, perSpan, x, y) {
  let best = 0, bestDistance = Infinity;
  samples.forEach(([sx, sy], i) => {
    const distance = (sx - x) ** 2 + (sy - y) ** 2;
    if (distance < bestDistance) { bestDistance = distance; best = i; }
  });
  return Math.floor(best / perSpan);
}

// A drawn line's span from points[index] to the next made straight (both
// ends sharp corners), or curved again if it already is.
function toggledSpan(points, index) {
  const next = (index + 1) % points.length;
  const straight = isCorner(points[index]) && isCorner(points[next]);
  const set = (point) => (straight ? [point[0], point[1]] : [point[0], point[1], CORNER]);
  const result = [...points];
  result[index] = set(points[index]);
  result[next] = set(points[next]);
  return result;
}

// A drawn polygon's side from points[index] to the next made curved (both
// ends round), or straight again if either end is round.
function toggledRoundSpan(points, index) {
  const next = (index + 1) % points.length;
  const curved = isRound(points[index]) || isRound(points[next]);
  const set = (point) => (curved ? [point[0], point[1]] : [point[0], point[1], ROUND]);
  const result = [...points];
  result[index] = set(points[index]);
  result[next] = set(points[next]);
  return result;
}

// A drawn polygon as drawn: its points, straight between them, but
// rounded through those marked round (a closed Catmull-Rom loop with
// every other point a corner, its straight sides kept as their ends), as
// Python's spline.drawn_polygon.
function drawnPolygon(points, samples = 8) {
  if (!points.some(isRound)) return points.map(([x, y]) => [x, y]);
  const loop = closedCatmullRom(points.map(([x, y, mark]) => (mark === ROUND ? [x, y] : [x, y, CORNER])), samples);
  const kept = [];
  points.forEach((point, index) => {
    const side = loop.slice(index * samples, (index + 1) * samples);
    const straight = !isRound(point) && !isRound(points[(index + 1) % points.length]);
    kept.push(...(straight ? side.slice(0, 1) : side));
  });
  return kept;
}

// The side of a polygon nearest [x, y], as the index of its first point.
function nearestSide(points, x, y) {
  let best = 0, bestDistance = Infinity;
  points.forEach(([ax, ay], i) => {
    const [bx, by] = points[(i + 1) % points.length];
    const dx = bx - ax, dy = by - ay;
    const t = Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy || 1)));
    const distance = (ax + t * dx - x) ** 2 + (ay + t * dy - y) ** 2;
    if (distance < bestDistance) { bestDistance = distance; best = i; }
  });
  return best;
}

// One segment's samples from p1 toward p2 (p2 left out): the plain
// Catmull-Rom blend, or with a sharp end a Hermite cubic whose tangent
// there is half its own chord (as geometry.primitives.spline._segment).
// A segment far shorter than its neighbours' spans (two points drawn
// almost on each other at a turn) would curl back on itself: it is drawn
// with its tangents no longer than its own chord instead (as _unlooped).
function splineSegment(p0, p1, p2, p3, samples, out) {
  const sharpStart = isCorner(p1), sharpEnd = isCorner(p2);
  const start = sharpStart ? [p2[0] - p1[0], p2[1] - p1[1]] : [p2[0] - p0[0], p2[1] - p0[1]];
  const end = sharpEnd ? [p2[0] - p1[0], p2[1] - p1[1]] : [p3[0] - p1[0], p3[1] - p1[1]];
  let points = [];
  if (!sharpStart && !sharpEnd) {
    const blend = (a, b, c, d, t) => 0.5 * (
      2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
      + (3 * b - a - 3 * c + d) * t * t * t
    );
    for (let s = 0; s < samples; s++) {
      const t = s / samples;
      points.push([blend(p0[0], p1[0], p2[0], p3[0], t), blend(p0[1], p1[1], p2[1], p3[1], t)]);
    }
  } else {
    points = hermiteSamples(p1, p2, [start[0] / 2, start[1] / 2], [end[0] / 2, end[1] / 2], samples);
  }
  if (polylineCrossesItself([...points, p2])) {
    const chord = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]);
    // Half the span, as a Catmull-Rom tangent, at most the chord.
    const shortened = ([x, y]) => {
      const length = Math.hypot(x, y) / 2;
      const scale = 0.5 * (length > 0 ? Math.min(1, chord / length) : 1);
      return [x * scale, y * scale];
    };
    points = hermiteSamples(p1, p2, shortened(start), shortened(end), samples);
  }
  out.push(...points);
}

// A Hermite cubic's samples from p1 toward p2 (p2 left out), its tangents
// at each end given.
function hermiteSamples(p1, p2, start, end, samples) {
  const points = [];
  for (let s = 0; s < samples; s++) {
    const t = s / samples, t2 = t * t, t3 = t2 * t;
    const h00 = 2 * t3 - 3 * t2 + 1, h10 = t3 - 2 * t2 + t, h01 = -2 * t3 + 3 * t2, h11 = t3 - t2;
    points.push([
      h00 * p1[0] + h10 * start[0] + h01 * p2[0] + h11 * end[0],
      h00 * p1[1] + h10 * start[1] + h01 * p2[1] + h11 * end[1],
    ]);
  }
  return points;
}

// Whether an open polyline crosses itself (two edges not next to each
// other meeting).
function polylineCrossesItself(points) {
  const turn = (p, q, r) => (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]);
  for (let i = 0; i + 1 < points.length; i++) {
    for (let j = i + 2; j + 1 < points.length; j++) {
      const [a, b, c, d] = [points[i], points[i + 1], points[j], points[j + 1]];
      if ((turn(c, d, a) > 0) !== (turn(c, d, b) > 0) && (turn(a, b, c) > 0) !== (turn(a, b, d) > 0)) return true;
    }
  }
  return false;
}

// How the body editor draws each kind of feature (a layout polygon's
// role): routed from the top in salmon, from the back in purple and
// dashed, a cover's recess paler, the contours green (top) and blue
// (back). The colour key (bodyLegend) says the same in words.
const BODY_FEATURE_STYLES = {
  neck: { fill: "#3b2a1a", "fill-opacity": 0.85, stroke: "none" },
  pocket: { fill: "#f2c4b3", "fill-opacity": 0.9, stroke: "#7a3a1a", "stroke-width": 0.5 },
  pickup: { fill: "#f2c4b3", stroke: "#7a3a1a", "stroke-width": 0.5 },
  pickup_ring: { fill: "#1b1b1b", "fill-opacity": 0.6, stroke: "#000", "stroke-width": 0.6 },
  bridge: { fill: "#f2c4b3", stroke: "#7a3a1a", "stroke-width": 0.5 },
  bridge_plate: { fill: "#d8d0c2", "fill-opacity": 0.5, stroke: "#6b625a", "stroke-width": 0.5, "stroke-dasharray": "2,2" },
  top_control: { fill: "#c9b7e6", "fill-opacity": 0.55, stroke: "#5a3a8a", "stroke-width": 0.6 },
  plateau: { fill: "none", stroke: "#8a6a3a", "stroke-width": 0.8, "stroke-dasharray": "6,3" },
  contour_top: { fill: "#9cc79a", "fill-opacity": 0.45, stroke: "#3d6b3a", "stroke-width": 0.5 },
  contour_back: { fill: "#9aa9d6", "fill-opacity": 0.35, stroke: "#34457a", "stroke-width": 0.5, "stroke-dasharray": "3,2" },
  cover: { fill: "#c9b7e6", "fill-opacity": 0.35, stroke: "#5a3a8a", "stroke-width": 0.5, "stroke-dasharray": "3,2" },
  rear: { fill: "#c9b7e6", "fill-opacity": 0.55, stroke: "#5a3a8a", "stroke-width": 0.6, "stroke-dasharray": "3,2" },
  neck_plate: { fill: "#c8ccd2", "fill-opacity": 0.55, stroke: "#4a5058", "stroke-width": 0.6, "stroke-dasharray": "3,2" },
  strap_guide: { fill: "#d9a066", "fill-opacity": 0.5, stroke: "#8a4a1a", "stroke-width": 0.6, "stroke-dasharray": "3,2" },
  tray: { fill: "#e8b04a", "fill-opacity": 0.3, stroke: "#a8721a", "stroke-width": 0.5 },
  tray_wall: { fill: "#f1e4c8", stroke: "#a8721a", "stroke-width": 0.3 },
};

// A hole's look in the body editor: drilled from the top, from the back
// (dashed), or a cover's screw (small, solid, to stand out on its ledge).
const BODY_HOLE_STYLES = {
  top: { fill: "#fff", stroke: "#222", "stroke-width": 0.5 },
  back: { fill: "#fff", "fill-opacity": 0.5, stroke: "#5a3a8a", "stroke-width": 0.5, "stroke-dasharray": "2,1.5" },
  screw: { fill: "#fff", stroke: "#3b2366", "stroke-width": 0.7 },
};

function holeKind(circle) {
  if (!circle.rear) return "top";
  return circle.name.includes("cover screw") ? "screw" : "back";
}

// The body editor's colour key: what each colour drawn now means, in the
// order a builder reads the drawing (the top, then the back, then the
// lines to drag), as [meaning, look, "area" or "line"].
function bodyLegend(layout) {
  const styles = BODY_FEATURE_STYLES;
  const roles = new Set(layout.polygons.map((polygon) => polygon.role));
  const holes = new Set(layout.circles.map(holeKind));
  const has = (...names) => names.some((name) => roles.has(name));
  const entries = [];
  const add = (shown, meaning, look, kind = "area") => {
    if (shown) entries.push([meaning, look, kind]);
  };
  add(has("neck"), "The neck", styles.neck);
  add(Boolean(layout.neck_through), "The neck-through centre block, the wings glued to its sides",
    { fill: "#e2cc9f", stroke: "#6b4a1f" });
  add(has("pocket", "pickup", "bridge"), "Routed from the top: the neck pocket, the pickups, the bridge", styles.pickup);
  add(has("top_control"), "Control cavity routed from the top, under a pickguard or plate", styles.top_control);
  add(has("pickup_ring"), "Your pickup ring, stopping the neck (not cut)", styles.pickup_ring);
  add(has("bridge_plate"), "What the bridge's plate covers on the top (not cut)", styles.bridge_plate);
  add(holes.has("top"), "Holes drilled from the top: pots, switch, bridge studs", BODY_HOLE_STYLES.top, "dot");
  add(has("plateau"), "A carved top's flat plateau, where the carving starts", styles.plateau, "line");
  add(has("tray"), "Epoxy tray, routed into the top", styles.tray);
  add(has("tray_wall"), "Walls left standing in the epoxy tray", styles.tray_wall);
  add(has("contour_top"), "A contour on the top (the arm contour)", styles.contour_top);
  add(Boolean(layout.engraving?.length), "Engraving on the top", { stroke: "#1f6fb2" }, "line");
  add(Boolean(layout.relief?.length), "A relief's shapes, cut into the top (darker: deeper)", { fill: "#2f4a1e", "fill-opacity": 0.5 });
  add(Boolean(layout.pickguard), "The pickguard (dashed while it is the automatic one)",
    { fill: "#ffffff", "fill-opacity": 0.55, stroke: "#333" });
  add(Boolean(layout.frames?.length), "Pickup frames", { fill: "#1b1b1b", "fill-opacity": 0.8, stroke: "#000" });
  add(has("rear"), "Routed from the back: the control and switch cavities, the battery box", styles.rear);
  add(has("cover"), "A back cavity's cover and the recess it sits in", styles.cover);
  add(holes.has("back"), "Holes drilled from the back: neck bolts and their ferrules", BODY_HOLE_STYLES.back, "dot");
  add(holes.has("screw"), "A cover's screws", BODY_HOLE_STYLES.screw, "dot");
  add(has("neck_plate"), "The neck plate, on the back", styles.neck_plate);
  add(has("strap_guide"), "The strap guide's plate, on the back", styles.strap_guide);
  add(has("contour_back"), "A contour on the back (belly cut, leg contour, heel relief)", styles.contour_back);
  add(Boolean(layout.jack), "The output jack's bore, in from the body's edge",
    { stroke: "#222", "stroke-opacity": 0.25, "stroke-width": 6 }, "line");
  add(Boolean(layout.steps), "A stepped top's step lines", { stroke: "#6a4a8a" }, "line");
  add(Boolean(layout.arm_contour), "Where the arm contour starts (on the top)", { stroke: "#3d6b3a" }, "line");
  add(Boolean(layout.belly_cut), "Where the belly cut starts (on the back)", { stroke: "#34457a" }, "line");
  add(Boolean(layout.leg_contour), "Where the leg contour starts (on the back)", { stroke: "#2f6f7a" }, "line");
  add(Boolean(layout.heel_relief), "Where the heel relief starts (on the back)", { stroke: "#8a3a6a" }, "line");
  add(true, "The outline's handles (dark: a sharp corner)", { fill: "#fff", stroke: "#8a4b1e" }, "dot");
  return entries;
}

// The headstock editor's colour key, as bodyLegend's.
function headstockLegend(layout) {
  const entries = [];
  const add = (shown, meaning, look, kind = "area") => {
    if (shown) entries.push([meaning, look, kind]);
  };
  add(true, "The neck and the fretboard, toward the body", { fill: "#3b2a1a", "fill-opacity": 0.85 });
  add(Boolean(layout.nut && !layout.nut.locking), "The nut", { fill: "#efe8d6", stroke: "#8a7a5a" });
  add(Boolean(layout.nut?.locking), "The locking nut", { fill: "#3c3c3c", stroke: "#111" });
  add(Boolean(layout.nut?.zero_fret), "The zero fret, on the nut line", { stroke: "#d9c9a8" }, "line");
  add(true, "The headstock's edges, to drag into shape", { stroke: "#6b4a1f" }, "line");
  add(layout.holes.length > 0, "Tuner holes, drilled through", { fill: "#fff", stroke: "#222" }, "dot");
  add(layout.holes.length > 0, "How close a tuner hole may come to the edge (dashed)",
    { fill: "none", stroke: "#8a4b1e", "stroke-dasharray": "2,1.5" }, "dot");
  add(layout.holes.length > 0, "The tuners' posts, in their holes", { fill: "#a8a8a8", stroke: "#555" }, "dot");
  add(layout.holes.length > 0, "The tuners' keys, out past the edge", { fill: "#c8c8c8", stroke: "#6e6e6e" });
  add(layout.strings.length > 0, "The strings, on to the posts they are wound on", { stroke: "#8f8f8f" }, "line");
  add(Boolean(layout.truss_cover), "The truss-rod cover, over its trough (dashed)",
    { fill: "#2b2b2b", "fill-opacity": 0.55, stroke: "#111" });
  add(Boolean(layout.lettering || layout.engraving), "Lettering and lines engraved into the face",
    { stroke: "#1f6fb2" }, "line");
  add(Boolean(layout.volute && layout.volute.style !== "drawn"), "The volute, on the back behind the nut",
    { fill: "#8a5a2b", "fill-opacity": 0.2, stroke: "#8a5a2b", "stroke-dasharray": "2,1" });
  add(Boolean(layout.volute && layout.volute.style === "drawn"),
    "The volute's crest (solid) and where it ends (dashed), on the back", { stroke: "#8a5a2b" }, "line");
  add(Boolean(layout.root), "The neck's joint with the headstock, on the back: where the headstock's back begins (solid) and where the neck's profile does (dashed); paler while smooth",
    { stroke: "#2d6b7f" }, "line");
  add(true, "Handles (dark: a sharp corner)", { fill: "#fff", stroke: "#8a4b1e" }, "dot");
  return entries;
}

// A drawing's colour key, the <details> holding its list: each colour as
// a swatch drawn the way the drawing draws it, on the body's wood, and
// what it means; the fold hidden with nothing to say.
function fillLegend(holder, entries) {
  const list = holder.querySelector("ul");
  list.replaceChildren();
  for (const [meaning, look, kind] of entries) {
    const item = document.createElement("li");
    const swatch = document.createElementNS(SVG_NS, "svg");
    swatch.setAttribute("viewBox", "0 0 28 16");
    swatch.setAttribute("aria-hidden", "true");
    const ground = document.createElementNS(SVG_NS, "rect");
    for (const [name, value] of Object.entries({ class: "ground", x: 0.5, y: 0.5, width: 27, height: 15, rx: 3 })) {
      ground.setAttribute(name, value);
    }
    const shapes = {
      area: ["rect", { x: 4, y: 3.5, width: 20, height: 9, rx: 2 }],
      line: ["line", { x1: 4, y1: 8, x2: 24, y2: 8 }],
      dot: ["circle", { cx: 14, cy: 8, r: 4.5 }],
    };
    const [tag, place] = shapes[kind];
    const mark = document.createElementNS(SVG_NS, tag);
    // Drawn in mm, the drawing's strokes are hairlines at this size.
    const width = kind === "line" ? 2.4 : 1.2;
    for (const [name, value] of Object.entries({ ...look, "stroke-width": width, ...place })) {
      mark.setAttribute(name, value);
    }
    if (look["stroke-width"] > 2) mark.setAttribute("stroke-width", 7);
    if (kind === "line") mark.setAttribute("fill", "none");
    swatch.append(ground, mark);
    item.append(swatch, meaning);
    list.appendChild(item);
  }
  holder.hidden = entries.length === 0;
}

// The contour lines drawn in the body editor: where the arm contour (on
// the top) and the belly cut (on the back) start.
const CONTOUR_LINES = [
  { key: "arm", layout: "arm_contour", field: "arm_contour_points", label: "arm contour" },
  { key: "belly", layout: "belly_cut", field: "belly_cut_points", label: "belly cut" },
  { key: "leg", layout: "leg_contour", field: "leg_contour_points", label: "leg contour" },
  { key: "heel", layout: "heel_relief", field: "heel_relief_points", label: "heel relief" },
];

// The stretches of the edge a bevel all round leaves to the roundover, on
// the top and on the back: their ends in pairs (top_round_points /
// back_round_points), slid along the outline.
// Each face's stretches are drawn ``inset`` in from the edge, and their
// handles ``handleInset``, clear of the outline's own handles and of each
// other's where they share a point (each still slides along the edge).
const ROUND_STRETCHES = [
  { key: "top", field: "top_round_points", label: "top", inset: 0, handleInset: 6 },
  { key: "back", field: "back_round_points", label: "back", inset: 4, handleInset: 12 },
];

// A closed outline's sample moved in from the edge by ``inset``.
function insetSample(samples, index, inset) {
  const [x, y] = samples[index];
  if (!inset) return [x, y];
  const count = samples.length;
  const [ax, ay] = samples[(index - 1 + count) % count], [bx, by] = samples[(index + 1) % count];
  const size = Math.hypot(bx - ax, by - ay) || 1;
  let [nx, ny] = [-(by - ay) / size, (bx - ax) / size];
  if (!pointInPolygon(x + nx * inset, y + ny * inset, samples)) [nx, ny] = [-nx, -ny];
  return [x + nx * inset, y + ny * inset];
}

// The index of the sample nearest a point.
function nearestSample(samples, [x, y]) {
  let best = 0, bestDistance = Infinity;
  samples.forEach(([sx, sy], i) => {
    const distance = (sx - x) ** 2 + (sy - y) ** 2;
    if (distance < bestDistance) { bestDistance = distance; best = i; }
  });
  return best;
}

// A closed outline's sample indices from one to another, the shorter way
// round (as the build takes a rounded stretch).
function shorterWay(samples, from, to) {
  const count = samples.length;
  const step = (i, by) => (i + by + count) % count;
  const length = (by) => {
    let total = 0;
    for (let i = from; i !== to; i = step(i, by)) {
      const [ax, ay] = samples[i], [bx, by2] = samples[step(i, by)];
      total += Math.hypot(bx - ax, by2 - ay);
    }
    return total;
  };
  const by = length(1) <= length(-1) ? 1 : -1;
  const way = [from];
  for (let i = from; i !== to; i = step(i, by)) way.push(step(i, by));
  return way;
}

function pointInPolygon(x, y, polygon) {
  let inside = false;
  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const [xi, yi] = polygon[i], [xj, yj] = polygon[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

// While a handle or a feature is dragged, how far (or where) it is, in a
// small label by the pointer; gone as the pointer is let go.
const dragReadout = document.getElementById("drag-readout");

function showReadout(event, text) {
  dragReadout.textContent = text;
  Object.assign(dragReadout.style, { left: `${event.clientX + 14}px`, top: `${event.clientY + 18}px` });
  dragReadout.hidden = false;
}
for (const type of ["pointerup", "pointercancel"]) {
  window.addEventListener(type, () => { dragReadout.hidden = true; }, true);
}

// A handle pressed in an editor (the body's outline handles and features,
// the headstock's edge handles and tuner holes) is picked, and marked: the
// arrow keys then move it 0.5 mm across the screen (Shift: 5 mm), each
// move committed as a drag is (quick moves one Undo step) and said by it
// for a moment. Escape, or a press on the drawing's background, lets it
// go. find() finds its element again after a redraw (marked again there,
// see below the tour).
let picked = null;  // { editor, find, nudge(dx, dy) → readout text }

function pickHandle(editor, find, nudge) {
  picked?.find()?.classList.remove("picked");
  picked = { editor, find, nudge };
  find()?.classList.add("picked");
}

function dropPick() {
  picked?.find()?.classList.remove("picked");
  picked = null;
}

const NUDGE_KEYS = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };

document.addEventListener("keydown", (event) => {
  if (!picked) return;
  if (event.key === "Escape") {
    dropPick();
    return;
  }
  const way = NUDGE_KEYS[event.key];
  if (!way || event.ctrlKey || event.metaKey || event.altKey) return;
  if (event.target.closest?.("input, select, textarea, [contenteditable]") || document.querySelector("dialog[open]")) return;
  const element = picked.find();
  if (!element || picked.editor.panel.classList.contains("hidden")) return;
  event.preventDefault();
  // The screen's direction in the drawing's model frame (turned upright,
  // or mirrored for a left-handed build, as drawn).
  const matrix = (picked.editor.root || picked.editor.svg).getScreenCTM().inverse();
  const [vx, vy] = [matrix.a * way[0] + matrix.c * way[1], matrix.b * way[0] + matrix.d * way[1]];
  const length = Math.hypot(vx, vy) || 1;
  const step = event.shiftKey ? 5 : 0.5;
  const text = picked.nudge((vx / length) * step, (-vy / length) * step);
  const after = picked.find();
  if (after && text) showReadoutAt(after, text);
});

// The readout by an element for a moment (a move made with the keys).
let readoutTimer = null;
function showReadoutAt(element, text) {
  const box = element.getBoundingClientRect();
  showReadout({ clientX: box.left + box.width / 2, clientY: box.top + box.height / 2 }, text);
  clearTimeout(readoutTimer);
  readoutTimer = setTimeout(() => { dragReadout.hidden = true; }, 1500);
}

// "+12.4 mm along · −3.0 mm across": a move in the drawing, along the neck
// and across it.
function moveText([along, across]) {
  const mm = (value) => `${value < 0 ? "−" : "+"}${Math.abs(value).toFixed(1)} mm`;
  return across === null ? `${mm(along)} along` : `${mm(along)} along · ${mm(across)} across`;
}

const bodyEditor = {
  panel: document.getElementById("body-editor"),
  svg: document.getElementById("body-editor-svg"),
  status: document.getElementById("body-editor-status"),
  size: document.getElementById("body-editor-size"),
  input: null,      // the control_points text field
  points: [],       // [[x, y], ...] relative to the heel end
  layout: null,     // Python's fixed features
  outlinePath: null,
  upright: false,   // the drawing shown upright, the neck up (a view only)
  handles: [],
  refreshTimer: null,
  loaded: null,     // the template last loaded on this form
  shown: "",        // the template Start from shows (the drawing's)

  sync(kind, subfields) {
    // A new form (a reset, another instrument, a loaded design): no
    // template loaded on it yet.
    this.loaded = null;
    this.input = subfields.querySelector("input[data-name='control_points']");
    const active = kind === "your_design" && this.input !== null;
    this.panel.classList.toggle("hidden", !active);
    showMirroredRows();
    if (!active) return;
    try {
      this.points = JSON.parse(this.input.value);
    } catch (error) {
      this.points = [];
    }
    // The form may still be mid-render (the rest of it not yet attached),
    // so read it for the layout only once this render has finished.
    setTimeout(() => this.refresh(), 0);
  },

  // Take the outline from the control_points field again (after a load).
  reloadPoints() {
    if (!this.input) return;
    try {
      const points = JSON.parse(this.input.value);
      if (Array.isArray(points) && points.length >= 4) this.points = points;
    } catch (error) {
      // An unreadable field keeps the current outline.
    }
  },

  async refresh() {
    if (this.panel.classList.contains("hidden") || !pyodide || outOfSight(this)) return;
    let payload;
    try {
      payload = collectValues();
    } catch (error) {
      this.setStatus(`Cannot place the features: ${error.message}`, "bad");
      return;
    }
    pyodide.globals.set("payload_json", JSON.stringify(payload));
    const layout = await runPython(
      "import json\nfrom cncguitarwizard.webapp import body_editor_layout\n" +
      "json.dumps(body_editor_layout(json.loads(payload_json)))"
    );
    if (layout.error) {
      this.setStatus(layout.error, "bad");
      return;
    }
    this.layout = layout;
    this.fillTemplates();
    if (this.points.length < 4) this.points = layout.start_points.map((p) => [...p]);
    this.draw();
  },

  scheduleRefresh() {
    clearTimeout(this.refreshTimer);
    this.refreshTimer = setTimeout(() => this.refresh(), 400);
  },

  element(name, attributes, parent) {
    const node = document.createElementNS(SVG_NS, name);
    for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
    (parent || this.root || this.svg).appendChild(node);
    return node;
  },

  // Start a drawing: everything goes into one group, turned over (Y
  // mirrored) for a left-handed build, so the design, kept as drawn
  // (right-handed), shows as it is built; toModel reads points back
  // through the same group. The view box frames the model's Y range. The
  // body editor may show it upright (this.upright: turned a quarter
  // clockwise, the neck up), a view only: the other editors share this
  // and stay as they are.
  begin(mirrored, minX, minY, maxX, maxY) {
    this.svg.innerHTML = "";
    this.root = null;
    const transform = `${this.upright ? "rotate(90) " : ""}${mirrored ? "scale(1,-1)" : ""}`.trim();
    this.root = this.element("g", transform ? { transform } : {});
    const top = mirrored ? minY : -maxY;
    const width = maxX - minX, height = maxY - minY;
    this.baseBox = this.upright
      ? [-(top + height), minX, height, width]
      : [minX, top, width, height];
    // Zoomed in (see enableZoom), the same part of the drawing stays in view.
    const zoom = this.zoom;
    const box = zoom
      ? [zoom.cx - this.baseBox[2] / zoom.scale / 2, zoom.cy - this.baseBox[3] / zoom.scale / 2,
        this.baseBox[2] / zoom.scale, this.baseBox[3] / zoom.scale]
      : this.baseBox;
    this.svg.setAttribute("viewBox", box.join(" "));
    this.showZoom?.();  // a zoom let go of (a turn) lets its chip go too
  },

  // Upright or sideways (the default), as last chosen in this browser.
  turn(upright) {
    this.upright = upright;
    this.zoom = null;
    try {
      localStorage.setItem("cncguitarwizard.bodyUpright", upright ? "1" : "0");
    } catch {
      // No storage (a private window): the view is only for now.
    }
    const button = document.getElementById("body-editor-turn");
    button.textContent = upright ? "Turn sideways" : "Turn upright";
    button.title = upright
      ? "Lay the drawing on its side, the neck to the left (the view only)"
      : "Turn the drawing upright, the neck up (the view only)";
    if (this.layout) this.draw();
  },

  pathData(points) {
    return points.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(2)},${(-y).toFixed(2)}`).join(" ") + " Z";
  },

  // A seven- or eight-string body opens along the centreline: each half
  // of the drawing moves out by half the widening, as in Python. The
  // stored control points stay those of the six-string drawing.
  widen(point) {
    const [x, y] = point;
    const half = (this.layout.widening || 0) / 2;
    return movedPoint(point, [x, y > 0 ? y + half : y < 0 ? y - half : y]);
  },

  unwiden(point) {
    const [x, y] = point;
    const half = (this.layout.widening || 0) / 2;
    return movedPoint(point, [x, y > half ? y - half : y < -half ? y + half : 0]);
  },

  outline() {
    return closedCatmullRom(this.points.map((p) => this.widen(p)), this.layout.samples_per_segment);
  },

  draw() {
    const layout = this.layout;
    // Frame everything: the outline plus the features on the body.
    const bodyFeatures = layout.polygons.filter((p) => p.role !== "neck");
    const all = [...this.outline(), ...bodyFeatures.flatMap((p) => p.points)];
    const xs = all.map((p) => p[0]), ys = all.map((p) => p[1]);
    const margin = 40;
    const minX = Math.min(...xs) - margin, maxX = Math.max(...xs) + margin;
    const minY = Math.min(...ys) - margin, maxY = Math.max(...ys) + margin;
    this.begin(layout.mirrored, minX, minY, maxX, maxY);

    const grid = this.element("g", { stroke: "#eee6d8", "stroke-width": 0.5 });
    for (let x = Math.ceil(minX / 50) * 50; x <= maxX; x += 50) {
      this.element("line", { x1: x, y1: -maxY, x2: x, y2: -minY }, grid);
    }
    for (let y = Math.ceil(minY / 50) * 50; y <= maxY; y += 50) {
      this.element("line", { x1: minX, y1: -y, x2: maxX, y2: -y }, grid);
    }
    this.element("line", { x1: minX, y1: 0, x2: maxX, y2: 0, stroke: "#bbb", "stroke-width": 0.5, "stroke-dasharray": "4,3" });

    this.outlinePath = this.element("path", { class: "outline", d: this.pathData(this.outline()) });
    // A neck-through's centre block: the strip between its glue lines,
    // within the outline (clipped to it, so it follows the outline's edits).
    this.blockClip = null;
    if (layout.neck_through) {
      const half = layout.neck_through.width / 2;
      const clip = this.element("clipPath", { id: "neck-through-clip" });
      this.blockClip = this.element("path", { d: this.pathData(this.outline()) }, clip);
      const block = this.element("rect", {
        x: minX, y: -half, width: maxX - minX, height: 2 * half,
        fill: "#e2cc9f", stroke: "#6b4a1f", "stroke-width": 0.6,
        "clip-path": "url(#neck-through-clip)", "pointer-events": "none",
      });
      this.element("title", {}, block).textContent = "Neck-through block: the wings are glued to its sides";
    }

    const styles = BODY_FEATURE_STYLES;
    // Features with a group can be dragged; the rest (neck, pocket,
    // bridge) follow the neck and scale and stay put.
    const features = this.element("g", {});
    const place = (node, group, name) => {
      if (group) {
        node.setAttribute("data-group", group);
        node.classList.add("movable");
        node.addEventListener("pointerdown", (event) => this.startMove(event, group, node));
      } else {
        node.setAttribute("pointer-events", "none");
      }
      const turn = this.turnable(group) ? ", Shift-drag to turn" : "";
      this.element("title", {}, node).textContent = group ? `${name} — drag to move${turn}` : name;
    };
    for (const polygon of layout.polygons) {
      const node = this.element("path", { d: this.pathData(polygon.points), ...styles[polygon.role] }, features);
      place(node, polygon.group, polygon.name);
    }
    for (const circle of layout.circles) {
      // A cover's screws, small on its ledge, drawn solid to stand out.
      const look = BODY_HOLE_STYLES[holeKind(circle)];
      const node = this.element("circle", { cx: circle.x, cy: -circle.y, r: circle.r, ...look }, features);
      place(node, circle.group, circle.name);
    }
    // No bore with the jack on a control plate (its hole is the plate's).
    const jack = layout.jack;
    if (jack) {
      const bore = this.element("line", { x1: jack.x, y1: -jack.y, x2: jack.x2, y2: -jack.y2, stroke: "#222", "stroke-width": jack.r * 2, "stroke-opacity": 0.25 }, features);
      place(bore, jack.group, "Output jack");
      if (jack.cup) {
        const cup = this.element("line", { x1: jack.x, y1: -jack.y, x2: jack.cup.x2, y2: -jack.cup.y2, stroke: "#222", "stroke-width": jack.cup.r * 2, "stroke-opacity": 0.2 }, features);
        place(cup, jack.group, "Output jack (cup)");
      }
      const socket = this.element("circle", { cx: jack.x, cy: -jack.y, r: jack.r, fill: "#fff", "fill-opacity": 0.6, stroke: "#222", "stroke-width": 0.8 }, features);
      place(socket, jack.group, "Output jack");
    }

    // Square handles at the control cavity's ends and sides: dragging one
    // stretches (or shrinks) the cavity and its cover from that end, or
    // widens (narrows) them from that side.
    if (layout.control) {
      for (const along of [true, false]) {
        const points = along ? layout.control.ends : layout.control.sides;
        points.forEach(([ex, ey], end) => {
          const handle = this.element("rect", { class: `stretch-handle ${along ? "along" : "across"}`, x: ex - 3, y: -ey - 3, width: 6, height: 6 });
          handle.addEventListener("pointerdown", (event) => this.startStretch(event, along, end, handle));
          this.element("title", {}, handle).textContent = along
            ? "Control cavity end — drag to stretch or shrink it"
            : "Control cavity side — drag to widen or narrow it";
        });
      }
    }

    // The pickguard, over the features, with square handles at its
    // control points; dragging one draws the guard (pickguard_points).
    this.guardPoints = layout.pickguard ? layout.pickguard.points.map((p) => [...p]) : null;
    this.guardLaidOut = layout.pickguard ? JSON.stringify(layout.pickguard.points) : null;
    if (this.guardPoints) {
      // The guard with its openings and holes cut out of it (even-odd).
      this.guardPath = this.element("path", {
        d: this.guardData(), "fill-rule": "evenodd",
        fill: "#ffffff", "fill-opacity": 0.55, stroke: "#333", "stroke-width": 0.7,
        "stroke-dasharray": layout.pickguard.automatic ? "4,2" : "none", "pointer-events": "none",
      });
      // One click on its edge adds a point there.
      this.guardHit = this.element("path", { class: "outline-hit", d: this.pathData(closedCatmullRom(this.guardPoints, 8)) });
      // Dragging the edge moves the whole guard, or onto Create NC file
      // makes its programs; a click without a drag adds a point.
      this.guardHit.addEventListener("pointerdown", (event) => this.startGuardMove(event));
      this.guardHit.addEventListener("click", (event) => {
        if (this.guardMoved) return;
        if (event.shiftKey) {
          const [x, y] = this.toModel(event);
          this.guardPoints = toggledSpan(this.guardPoints, nearestSpan(closedCatmullRom(this.guardPoints, 8), 8, x, y));
          this.commitGuard();
          return;
        }
        if (event.detail <= 1) this.addGuardPoint(event);
      });
      this.element("title", {}, this.guardHit).textContent =
        "Click the pickguard's edge to add a point, Shift-click it to make the span straight (or curved again), drag it to move the guard (or onto Create NC file)";
      this.guardPoints.forEach((point, index) => {
        const handle = this.element("rect", {
          class: isCorner(point) ? "guard-handle corner" : "guard-handle", x: point[0] - 2.5, y: -point[1] - 2.5, width: 5, height: 5,
        });
        this.element("title", {}, handle).textContent =
          "Pickguard point — drag to shape the guard, double-click to make it a sharp corner (or round again), Alt-click or right-click to remove it";
        handle.addEventListener("pointerdown", (event) => {
          if (event.altKey) { this.removeGuardPoint(index); return; }
          this.startGuardDrag(event, index, handle);
        });
        handle.addEventListener("dblclick", (event) => {
          event.preventDefault();
          this.guardPoints[index] = toggledCorner(this.guardPoints[index]);
          this.commitGuard();
        });
        handle.addEventListener("contextmenu", (event) => { event.preventDefault(); this.removeGuardPoint(index); });
      });
    }

    // The humbucker frames over the pickups, each with round handles at
    // its points; dragging one draws that pickup's frame
    // (body_<position>_frame_points), click its edge to add a point,
    // double-click a handle for a sharp corner, Shift-click the edge for a
    // straight span.
    this.frameHandles = (layout.frames || []).map((frame) => frame.handles.map((p) => [...p]));
    this.framePaths = [];
    this.frameHandleNodes = [];
    (layout.frames || []).forEach((frame, frameIndex) => {
      const path = this.element("path", {
        d: this.frameData(frameIndex), "fill-rule": "evenodd",
        fill: "#1b1b1b", "fill-opacity": 0.8, stroke: frame.problem ? "#c0392b" : "#000",
        "stroke-width": frame.problem ? 1.2 : 0.6, "pointer-events": "none",
      });
      this.framePaths.push(path);
      const hit = this.element("path", { class: "outline-hit", d: this.pathData(closedCatmullRom(this.frameHandles[frameIndex], 8)) });
      hit.addEventListener("click", (event) => {
        if (event.shiftKey) {
          const [x, y] = this.toModel(event);
          const handles = this.frameHandles[frameIndex];
          this.frameHandles[frameIndex] = toggledSpan(handles, nearestSpan(closedCatmullRom(handles, 8), 8, x, y));
          this.commitFrame(frameIndex);
          return;
        }
        this.addFramePoint(event, frameIndex);
      });
      this.element("title", {}, hit).textContent =
        `The ${frame.position} pickup's frame${frame.turned ? " (turned round)" : ""} — click its edge to add a point, Shift-click it to make the span straight (or curved again)`;
      this.frameHandles[frameIndex].forEach((point, index) => {
        const handle = this.element("circle", { class: isCorner(point) ? "frame-handle corner" : "frame-handle", cx: point[0], cy: -point[1], r: 1.6 });
        this.frameHandleNodes.push(handle);
        this.element("title", {}, handle).textContent =
          `${frame.position[0].toUpperCase()}${frame.position.slice(1)} pickup frame point — drag to shape it, double-click to make it a sharp corner (or round again), Alt-click or right-click to remove it`;
        handle.addEventListener("pointerdown", (event) => {
          if (event.altKey) { this.removeFramePoint(frameIndex, index); return; }
          this.startFrameDrag(event, frameIndex, index, handle);
        });
        handle.addEventListener("dblclick", (event) => {
          event.preventDefault();
          this.frameHandles[frameIndex][index] = toggledCorner(this.frameHandles[frameIndex][index]);
          this.commitFrame(frameIndex);
        });
        handle.addEventListener("contextmenu", (event) => { event.preventDefault(); this.removeFramePoint(frameIndex, index); });
      });
    });

    // A stepped top's lines, straight between their points (rounded
    // through a round one), with diamond handles (round ones circles);
    // dragging one draws the steps (step_points).
    this.stepPoints = layout.steps ? layout.steps.points.map((line) => line.map((p) => [...p])) : null;
    this.stepPaths = [];
    this.stepHandles = [];
    (this.stepPoints || []).forEach((line, lineIndex) => {
      this.stepPaths.push(this.element("path", {
        class: "step-line", d: this.pathData(drawnPolygon(line)),
        "stroke-dasharray": layout.steps.automatic ? "4,2" : "none",
      }));
      const hit = this.element("path", { class: "outline-hit", d: this.pathData(drawnPolygon(line)) });
      hit.addEventListener("click", (event) => {
        if (event.shiftKey) {
          const [x, y] = this.toModel(event);
          this.stepPoints[lineIndex] = toggledRoundSpan(line, nearestSide(line, x, y));
          this.commitSteps();
          return;
        }
        this.addStepPoint(event, lineIndex);
      });
      this.element("title", {}, hit).textContent =
        `Click step ${lineIndex + 1}'s line to add a point, Shift-click it to make the side curved (or straight again)`;
      line.forEach((point, index) => {
        const handle = this.element("rect", {
          class: isRound(point) ? "step-handle round" : "step-handle", x: point[0] - 2, y: -point[1] - 2, width: 4, height: 4,
          rx: isRound(point) ? 2 : 0, transform: `rotate(45 ${point[0]} ${-point[1]})`,
        });
        this.element("title", {}, handle).textContent =
          `Step ${lineIndex + 1} point — drag to shape the step, double-click to round the line through it (or make it a corner again), Alt-click or right-click to remove it`;
        handle.addEventListener("pointerdown", (event) => {
          if (event.altKey) { this.removeStepPoint(lineIndex, index); return; }
          this.startStepDrag(event, lineIndex, index, handle);
        });
        handle.addEventListener("dblclick", (event) => {
          event.preventDefault();
          this.stepPoints[lineIndex][index] = toggledRound(this.stepPoints[lineIndex][index]);
          this.commitSteps();
        });
        handle.addEventListener("contextmenu", (event) => { event.preventDefault(); this.removeStepPoint(lineIndex, index); });
        this.stepHandles.push(handle);
      });
    });

    // The decorative engraving, drawn as the bit's centre lines; a
    // relief's shapes (camo) shaded darker the deeper they are cut, the
    // deeper over the shallower where they overlap (as they are cut).
    const deepest = Math.max(0, ...(layout.relief || []).map((shape) => shape.depth));
    for (const shape of [...(layout.relief || [])].sort((a, b) => a.depth - b.depth)) {
      const relief = this.element("path", {
        class: "relief", d: this.pathData(shape.outline), "fill-opacity": 0.15 + 0.6 * shape.depth / deepest,
      });
      this.element("title", {}, relief).textContent = `Relief shape, ${shape.depth} mm deep`;
    }
    for (const line of layout.engraving || []) {
      this.element("path", { class: "engraving", d: this.openPath(line) });
    }

    // The lines where the arm contour, the belly cut and the heel relief
    // start, with round handles at their control points; dragging one
    // draws it (arm_contour_points / belly_cut_points / heel_relief_points).
    this.contourLines = {};
    for (const spec of CONTOUR_LINES) {
      const data = layout[spec.layout];
      if (!data) continue;
      const line = { spec, points: data.points.map((p) => [...p]) };
      this.contourLines[spec.key] = line;
      // An automatic line is drawn as it is cut, not as a curve through
      // its handles (the handles draw it once moved).
      const d = this.openPath(data.line || openCatmullRom(line.points, 8));
      line.path = this.element("path", {
        class: `contour-line ${spec.key}`, d,
        "stroke-dasharray": data.automatic ? "4,2" : "none",
      });
      line.hit = this.element("path", { class: "outline-hit", d });
      line.hit.addEventListener("click", (event) => {
        if (event.shiftKey) {
          const [x, y] = this.toModel(event);
          const span = Math.min(nearestSpan(openCatmullRom(line.points, 8), 8, x, y), line.points.length - 2);
          line.points = toggledSpan(line.points, span);
          this.commitContour(spec.key);
          return;
        }
        if (event.detail <= 1) this.addContourPoint(spec.key, event);
      });
      this.element("title", {}, line.hit).textContent =
        `Click the ${spec.label}'s line to add a point, Shift-click it to make the span straight (or curved again)`;
      line.handles = line.points.map((point, index) => {
        const handle = this.element("circle", {
          class: `contour-handle ${spec.key}${isCorner(point) ? " corner" : ""}`, cx: point[0], cy: -point[1], r: 2.4,
        });
        this.element("title", {}, handle).textContent =
          `Where the ${spec.label} starts — drag to move, double-click to make it a sharp corner (or round again), Alt-click or right-click to remove; the ends sit on the body's edge`;
        handle.addEventListener("pointerdown", (event) => {
          if (event.altKey) { this.removeContourPoint(spec.key, index); return; }
          this.startContourDrag(event, spec.key, index, handle);
        });
        handle.addEventListener("dblclick", (event) => {
          event.preventDefault();
          line.points[index] = toggledCorner(line.points[index]);
          this.commitContour(spec.key);
        });
        handle.addEventListener("contextmenu", (event) => { event.preventDefault(); this.removeContourPoint(spec.key, index); });
        return handle;
      });
    }

    // The stretches of the edge each bevel all round leaves to the
    // roundover, drawn along the outline, with square handles at their
    // ends that slide along it; dragging one draws them.
    this.roundStretches = {};
    for (const spec of ROUND_STRETCHES) {
      const stretch = { spec, points: (layout.round_points?.[spec.key] || []).map((p) => [...p]), paths: [] };
      this.roundStretches[spec.key] = stretch;
      this.drawRoundStretch(spec.key);
      stretch.handles = stretch.points.map((point, index) => {
        const [hx, hy] = this.onOutline(point, spec.handleInset);
        const handle = this.element("rect", {
          class: `round-handle ${spec.key}`, x: hx - 2.2, y: -hy - 2.2, width: 4.4, height: 4.4,
        });
        this.element("title", {}, handle).textContent =
          `An end of a stretch of the ${spec.label} edge left rounded over, not bevelled — drag along the edge to move, Alt-click or right-click to take the stretch away`;
        handle.addEventListener("pointerdown", (event) => {
          if (event.altKey) { this.removeRoundStretch(spec.key, index); return; }
          this.startRoundDrag(event, spec.key, index, handle);
        });
        handle.addEventListener("contextmenu", (event) => { event.preventDefault(); this.removeRoundStretch(spec.key, index); });
        return handle;
      });
    }

    // A wide, invisible stroke over the outline: one click on the line
    // adds a handle there (the body inside it is left alone).
    this.outlineHit = this.element("path", { class: "outline-hit", d: this.pathData(this.outline()) });
    this.outlineHit.addEventListener("click", (event) => {
      if (event.shiftKey) {
        const [x, y] = this.toModel(event);
        this.points = toggledSpan(this.points, nearestSpan(this.outline(), this.layout.samples_per_segment, x, y));
        this.commit();
        this.draw();
        return;
      }
      if (event.detail <= 1) this.addPoint(event);
    });
    this.element("title", {}, this.outlineHit).textContent =
      "Click the outline to add a handle, Shift-click it to make the span straight (or curved again)";

    this.handles = this.points.map((point, index) => {
      const [hx, hy] = this.widen(point);
      const handle = this.element("circle", { class: isCorner(point) ? "handle corner" : "handle", cx: hx, cy: -hy, r: 4 });
      this.element("title", {}, handle).textContent =
        "Drag to move, double-click to make it a sharp corner (or round again), Alt-click or right-click to remove";
      handle.addEventListener("pointerdown", (event) => this.startDrag(event, index, handle));
      handle.addEventListener("dblclick", (event) => {
        event.preventDefault();
        this.points[index] = toggledCorner(this.points[index]);
        this.commit();
        this.draw();
      });
      handle.addEventListener("contextmenu", (event) => { event.preventDefault(); this.removePoint(index); });
      return handle;
    });
    // The contour lines' ends sit on the outline: their handles go on
    // top of the outline's click strip and handles, so they drag.
    for (const line of Object.values(this.contourLines)) {
      for (const handle of line.handles) handle.parentNode.appendChild(handle);
    }
    // The steps' handles go on top of everything: beside the neck pocket
    // they sit over its bolts and over each other's lines.
    for (const handle of this.stepHandles) handle.parentNode.appendChild(handle);
    // A frame's points too: near the neck and the body's edge they sit
    // over the outline's click strip and its handles.
    for (const handle of this.frameHandleNodes) handle.parentNode.appendChild(handle);
    this.check();
    this.showTemplate();
    fillLegend(document.getElementById("body-editor-legend"), bodyLegend(layout));
  },

  toModel(event) {
    const point = this.svg.createSVGPoint();
    point.x = event.clientX;
    point.y = event.clientY;
    const local = point.matrixTransform((this.root || this.svg).getScreenCTM().inverse());
    return [Math.round(local.x * 10) / 10, Math.round(-local.y * 10) / 10];
  },

  // A picked feature moved by the arrow keys, as if dropped there (a
  // pickup along the neck only), the features laid out again; how far it
  // is from where it was picked said as a drag's.
  nudgeFeature(group, dx, dy, moved) {
    const alongNeck = group.startsWith("pickup:");
    const step = [dx, alongNeck ? 0 : dy];
    if (!step[0] && !step[1]) return null;
    this.applyMove(group, step);
    this.refresh();
    moved[0] += step[0];
    moved[1] += step[1];
    return moveText([moved[0], alongNeck ? null : moved[1]]);
  },

  // A picked outline handle moved by the arrow keys: committed as a drag,
  // and how far it is from where it was picked said as a drag's.
  nudgePoint(index, dx, dy, from) {
    const [x, y] = this.widen(this.points[index]);
    this.points[index] = this.unwiden(movedPoint(this.points[index], [Math.round((x + dx) * 10) / 10, Math.round((y + dy) * 10) / 10]));
    this.commit();
    this.draw();
    const [nx, ny] = this.widen(this.points[index]);
    return moveText([nx - from[0], ny - from[1]]);
  },

  // A handle and the outline through it drawn where they are now, not yet
  // committed: a drag under way, or the tour showing one.
  showPoint(index, shown) {
    this.handles[index].setAttribute("cx", shown[0]);
    this.handles[index].setAttribute("cy", -shown[1]);
    const outline = this.pathData(this.outline());
    this.outlinePath.setAttribute("d", outline);
    if (this.blockClip) this.blockClip.setAttribute("d", outline);
    this.outlineHit.setAttribute("d", outline);
  },

  startDrag(event, index, handle) {
    if (event.altKey) {
      this.removePoint(index);
      return;
    }
    event.preventDefault();
    handle.classList.add("dragging");
    const from = this.widen(this.points[index]);
    pickHandle(this, () => this.handles?.[index], (dx, dy) => this.nudgePoint(index, dx, dy, from));
    // A press that does not move commits nothing, so a double-click lands
    // on the same handle.
    let moved = false;
    const move = (moveEvent) => {
      moved ||= stirred(event, moveEvent);
      if (!moved) return;
      const shown = this.toModel(moveEvent);
      this.points[index] = movedPoint(this.points[index], this.unwiden(shown));
      this.showPoint(index, shown);
      this.check();
      showReadout(moveEvent, moveText([shown[0] - from[0], shown[1] - from[1]]));
    };
    const end = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", end);
      window.removeEventListener("pointercancel", end);
      handle.classList.remove("dragging");
      if (!moved) return;
      this.commit();
      this.draw();
    };
    // Listen on the window so a fast drag that outruns the handle still
    // follows the pointer.
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", end);
    window.addEventListener("pointercancel", end);
  },

  // Drag a feature group; on drop, move the form fields that place it and
  // let Python lay the features out again. Pickups slide along the neck
  // only; moving the control cavity carries its pots with it.
  startMove(event, group, node) {
    event.preventDefault();
    event.stopPropagation();
    const moved = [0, 0];
    pickHandle(this, () => this.svg.querySelector(`[data-group="${group}"]`),
      (dx, dy) => this.nudgeFeature(group, dx, dy, moved));
    if (event.shiftKey && this.turnable(group)) {
      this.startTurn(event, group);
      return;
    }
    const start = this.toModel(event);
    const members = [...this.svg.querySelectorAll(`[data-group="${group}"]`)];
    if (group === "control") members.push(...this.svg.querySelectorAll('[data-group^="pot:"]'));
    const alongNeck = group.startsWith("pickup:");
    let delta = [0, 0];
    const drop = document.getElementById("body-editor-nc");
    this.svg.classList.add("dragging");
    const overDrop = (event) => {
      const box = drop.getBoundingClientRect();
      return event.clientX >= box.left && event.clientX <= box.right
        && event.clientY >= box.top && event.clientY <= box.bottom;
    };
    const svgBox = this.svg.getBoundingClientRect();
    const inDrawing = (event) => event.clientX >= svgBox.left && event.clientX <= svgBox.right
      && event.clientY >= svgBox.top && event.clientY <= svgBox.bottom;
    const move = (moveEvent) => {
      const [x, y] = this.toModel(moveEvent);
      delta = [x - start[0], alongNeck ? 0 : y - start[1]];
      // Out of the drawing (on its way to Create NC file, say) a pickup
      // follows the pointer too; in it, it only slides along the neck.
      const shown = inDrawing(moveEvent) ? delta : [x - start[0], y - start[1]];
      for (const member of members) member.setAttribute("transform", `translate(${shown[0]} ${-shown[1]})`);
      drop.classList.toggle("over", overDrop(moveEvent));
      showReadout(moveEvent, overDrop(moveEvent) ? "Drop to make its NC file"
        : moveText([delta[0], alongNeck ? null : delta[1]]));
    };
    const end = (endEvent) => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", end);
      window.removeEventListener("pointercancel", end);
      drop.classList.remove("over");
      this.svg.classList.remove("dragging");
      // Dropped on "Create NC file": the feature stays put and gets its
      // own programs instead.
      if (endEvent && overDrop(endEvent)) {
        for (const member of members) member.removeAttribute("transform");
        this.createNc(group);
        return;
      }
      if (delta[0] || delta[1]) {
        // Dropped wholly outside the body: offer to remove it instead.
        const removal = this.leftBody(group, delta) ? this.removal(group) : null;
        if (removal) {
          askConfirm(`Remove ${removal.label}?`).then((yes) => {
            if (yes) {
              removal.apply();
              this.refresh();
            } else {
              for (const member of members) member.removeAttribute("transform");
            }
          });
          return;
        }
        this.applyMove(group, delta);
        this.refresh();
      } else {
        for (const member of members) member.removeAttribute("transform");
      }
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", end);
    window.addEventListener("pointercancel", end);
  },

  field(set, name) {
    return form.querySelector(`[data-set="${set}"][data-name="${name}"]`);
  },

  // Drag one pickguard point; on drop the guard's points are written
  // (drawn from now on: Auto pickguard goes back to the automatic one).
  startGuardDrag(event, index, handle) {
    event.preventDefault();
    event.stopPropagation();
    handle.classList.add("dragging");
    let moved = false;
    const move = (moveEvent) => {
      moved ||= stirred(event, moveEvent);
      if (!moved) return;
      const [x, y] = this.toModel(moveEvent);
      this.guardPoints[index] = movedPoint(this.guardPoints[index], [x, y]);
      handle.setAttribute("x", x - 2.5);
      handle.setAttribute("y", -y - 2.5);
      this.guardPath.setAttribute("d", this.guardData());
      this.guardHit.setAttribute("d", this.pathData(closedCatmullRom(this.guardPoints, 8)));
    };
    const end = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", end);
      window.removeEventListener("pointercancel", end);
      handle.classList.remove("dragging");
      // Stored like the body's points, before the body's widening.
      if (moved) this.commitGuard();
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", end);
    window.addEventListener("pointercancel", end);
  },

  // Drag the whole guard by its edge. Dropped on "Create NC file" it stays
  // put and gets its own programs; dropped elsewhere its points move.
  startGuardMove(event) {
    if (event.button !== 0 || event.altKey) return;
    const start = this.toModel(event);
    const startX = event.clientX, startY = event.clientY;
    const members = [this.guardPath, this.guardHit, ...this.svg.querySelectorAll(".guard-handle")];
    const drop = document.getElementById("body-editor-nc");
    const overDrop = (pointer) => {
      const box = drop.getBoundingClientRect();
      return pointer.clientX >= box.left && pointer.clientX <= box.right
        && pointer.clientY >= box.top && pointer.clientY <= box.bottom;
    };
    let delta = [0, 0];
    this.guardMoved = false;
    const move = (moveEvent) => {
      // A few pixels of jitter is still a click.
      if (!this.guardMoved && Math.hypot(moveEvent.clientX - startX, moveEvent.clientY - startY) < 4) return;
      this.guardMoved = true;
      this.svg.classList.add("dragging");
      const [x, y] = this.toModel(moveEvent);
      delta = [x - start[0], y - start[1]];
      for (const member of members) member.setAttribute("transform", `translate(${delta[0]} ${-delta[1]})`);
      drop.classList.toggle("over", overDrop(moveEvent));
    };
    const end = (endEvent) => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", end);
      window.removeEventListener("pointercancel", end);
      drop.classList.remove("over");
      this.svg.classList.remove("dragging");
      if (!this.guardMoved) return;
      for (const member of members) member.removeAttribute("transform");
      if (endEvent && overDrop(endEvent)) {
        this.createNc("pickguard");
        return;
      }
      this.guardPoints = this.guardPoints.map(([x, y]) => [x + delta[0], y + delta[1]]);
      this.commitGuard();
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", end);
    window.addEventListener("pointercancel", end);
  },

  // An open line as path data.
  openPath(points) {
    return points.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(2)},${(-y).toFixed(2)}`).join(" ");
  },

  // A point (as a round point is stored) on the outline as drawn: the
  // outline's sample nearest it once widened.
  onOutline(point, inset = 0) {
    const edge = this.outline();
    return insetSample(edge, nearestSample(edge, this.widen(point)), inset);
  },

  // Draw one face's rounded stretches along the outline, each between a
  // pair of its points, the shorter way round.
  drawRoundStretch(key) {
    const stretch = this.roundStretches[key];
    for (const path of stretch.paths) path.remove();
    const edge = this.outline();
    stretch.paths = [];
    for (let i = 0; i + 1 < stretch.points.length; i += 2) {
      const from = nearestSample(edge, this.widen(stretch.points[i]));
      const to = nearestSample(edge, this.widen(stretch.points[i + 1]));
      const way = shorterWay(edge, from, to).map((index) => insetSample(edge, index, stretch.spec.inset));
      const path = this.element("path", { class: `round-stretch ${key}`, d: this.openPath(way) });
      // Under the handles.
      const first = this.svg.querySelector(".round-handle, .handle");
      if (first) first.parentNode.insertBefore(path, first);
      stretch.paths.push(path);
    }
  },

  // Slide a rounded stretch's end along the outline; on drop the points
  // are written.
  startRoundDrag(event, key, index, handle) {
    event.preventDefault();
    event.stopPropagation();
    const stretch = this.roundStretches[key];
    const edge = this.outline();
    handle.classList.add("dragging");
    let moved = false;
    const move = (moveEvent) => {
      moved ||= stirred(event, moveEvent);
      if (!moved) return;
      const at = nearestSample(edge, this.toModel(moveEvent));
      stretch.points[index] = this.unwiden(edge[at]);
      const [x, y] = insetSample(edge, at, stretch.spec.handleInset);
      handle.setAttribute("x", x - 2.2);
      handle.setAttribute("y", -y - 2.2);
      this.drawRoundStretch(key);
    };
    const end = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", end);
      window.removeEventListener("pointercancel", end);
      handle.classList.remove("dragging");
      if (moved) this.commitRoundStretches(key);
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", end);
    window.addEventListener("pointercancel", end);
  },

  // Write a face's round points (stored before the body's widening) and
  // lay the body out again.
  commitRoundStretches(key) {
    const stretch = this.roundStretches[key];
    const points = stretch.points.map((p) => roundedPoint(p));
    this.setField(this.field("prototype.body_shape", stretch.spec.field), points);
    this.refresh();
  },

  // Take away the stretch a handle ends.
  removeRoundStretch(key, index) {
    const stretch = this.roundStretches[key];
    stretch.points.splice(index - (index % 2), 2);
    this.commitRoundStretches(key);
  },

  // A new rounded stretch on a face, 60 mm along the outline round its
  // tail end, to be slid where it belongs.
  addRoundStretch(key) {
    const stretch = this.roundStretches?.[key];
    if (!stretch) return;
    const edge = this.outline();
    const tail = edge.reduce((best, p, i) => (p[0] > edge[best][0] ? i : best), 0);
    const walk = (by) => {
      let i = tail, travelled = 0;
      while (travelled < 30) {
        const next = (i + by + edge.length) % edge.length;
        travelled += Math.hypot(edge[next][0] - edge[i][0], edge[next][1] - edge[i][1]);
        i = next;
      }
      return this.unwiden(edge[i]);
    };
    stretch.points.push(walk(-1), walk(1));
    this.commitRoundStretches(key);
  },

  // Drag one of a contour line's points; on drop its points are written
  // (drawn from now on: Auto arm contour / Auto belly cut goes back).
  startContourDrag(event, key, index, handle) {
    event.preventDefault();
    event.stopPropagation();
    const line = this.contourLines[key];
    handle.classList.add("dragging");
    let moved = false;
    const move = (moveEvent) => {
      moved ||= stirred(event, moveEvent);
      if (!moved) return;
      const [x, y] = this.toModel(moveEvent);
      line.points[index] = movedPoint(line.points[index], [x, y]);
      handle.setAttribute("cx", x);
      handle.setAttribute("cy", -y);
      const d = this.openPath(openCatmullRom(line.points, 8));
      line.path.setAttribute("d", d);
      line.hit.setAttribute("d", d);
    };
    const end = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", end);
      window.removeEventListener("pointercancel", end);
      handle.classList.remove("dragging");
      if (moved) this.commitContour(key);
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", end);
    window.addEventListener("pointercancel", end);
  },

  // Write a line's points (stored before the body's widening) and lay
  // the body out again.
  commitContour(key) {
    const line = this.contourLines[key];
    const points = line.points.map((p) => roundedPoint(this.unwiden(p)));
    this.setField(this.field("prototype.body_shape", line.spec.field), points);
    this.refresh();
  },

  addContourPoint(key, event) {
    const line = this.contourLines[key];
    const [x, y] = this.toModel(event);
    // After the point whose span passes nearest the click (8 samples a span).
    const samples = openCatmullRom(line.points, 8);
    let best = 0, bestDistance = Infinity;
    samples.forEach(([lx, ly], i) => {
      const distance = (lx - x) ** 2 + (ly - y) ** 2;
      if (distance < bestDistance) { bestDistance = distance; best = i; }
    });
    const span = Math.min(Math.floor(best / 8), line.points.length - 2);
    line.points.splice(span + 1, 0, [x, y]);
    this.commitContour(key);
  },

  removeContourPoint(key, index) {
    const line = this.contourLines[key];
    if (line.points.length <= 3) {
      this.setStatus(`The ${line.spec.label}'s line needs at least three points.`, "bad");
      return;
    }
    line.points.splice(index, 1);
    this.commitContour(key);
  },

  autoContour(key) {
    const spec = CONTOUR_LINES.find((s) => s.key === key);
    this.setField(this.field("prototype.body_shape", spec.field), []);
    this.refresh();
  },

  // The guard's outline as path data, its openings and holes as more
  // subpaths (cut out by the even-odd fill).
  guardData() {
    const guard = this.layout.pickguard;
    // As laid out (meeting the pickup frames) until its handles move.
    const laidOut = guard.outline && JSON.stringify(this.guardPoints) === this.guardLaidOut;
    let d = this.pathData(laidOut ? guard.outline : closedCatmullRom(this.guardPoints, 8));
    for (const opening of guard.openings) d += " " + this.pathData(opening);
    for (const hole of guard.holes) {
      d += ` M${hole.x - hole.r},${-hole.y} a${hole.r},${hole.r} 0 1,0 ${2 * hole.r},0 a${hole.r},${hole.r} 0 1,0 ${-2 * hole.r},0`;
    }
    return d;
  },

  // A frame with its opening and holes cut out of it (even-odd).
  frameData(frameIndex) {
    const frame = this.layout.frames[frameIndex];
    let d = this.pathData(closedCatmullRom(this.frameHandles[frameIndex], 8));
    for (const opening of frame.openings) d += " " + this.pathData(opening);
    for (const hole of frame.holes) {
      d += ` M${hole.x - hole.r},${-hole.y} a${hole.r},${hole.r} 0 1,0 ${2 * hole.r},0 a${hole.r},${hole.r} 0 1,0 ${-2 * hole.r},0`;
    }
    return d;
  },

  // An editor point in a frame's own frame: along the neck and across
  // it (narrowed back by half its stretch past the middle).
  toFrame(frameIndex, [x, y]) {
    const frame = this.layout.frames[frameIndex];
    const dx = x - frame.origin[0], dy = y - frame.origin[1];
    const a = dx * frame.along[0] + dy * frame.along[1];
    const stretched = dx * frame.across[0] + dy * frame.across[1];
    const half = frame.stretch / 2;
    const c = stretched > half ? stretched - half : stretched < -half ? stretched + half : 0;
    return [Math.round(a * 10) / 10, Math.round(c * 10) / 10];
  },

  startFrameDrag(event, frameIndex, index, handle) {
    event.preventDefault();
    event.stopPropagation();
    handle.classList.add("dragging");
    let moved = false;
    const move = (moveEvent) => {
      moved ||= stirred(event, moveEvent);
      if (!moved) return;
      const point = this.toModel(moveEvent);
      this.frameHandles[frameIndex][index] = movedPoint(this.frameHandles[frameIndex][index], point);
      handle.setAttribute("cx", point[0]);
      handle.setAttribute("cy", -point[1]);
      this.framePaths[frameIndex].setAttribute("d", this.frameData(frameIndex));
    };
    const end = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", end);
      window.removeEventListener("pointercancel", end);
      handle.classList.remove("dragging");
      // A press that did not move commits nothing, so a double-click lands.
      if (moved) this.commitFrame(frameIndex);
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", end);
    window.addEventListener("pointercancel", end);
  },

  // Write the frame's points (drawn from now on, its corners kept) and lay
  // the body out again.
  commitFrame(frameIndex) {
    const frame = this.layout.frames[frameIndex];
    const points = this.frameHandles[frameIndex].map((p) => movedPoint(p, this.toFrame(frameIndex, p)));
    this.setField(this.field("prototype", frame.field), points);
    this.refresh();
  },

  addFramePoint(event, frameIndex) {
    const [x, y] = this.toModel(event);
    const handles = this.frameHandles[frameIndex];
    // After the point whose span passes nearest the click (8 samples a span).
    const outline = closedCatmullRom(handles, 8);
    let best = 0, bestDistance = Infinity;
    outline.forEach(([ox, oy], i) => {
      const distance = (ox - x) ** 2 + (oy - y) ** 2;
      if (distance < bestDistance) { bestDistance = distance; best = i; }
    });
    handles.splice(Math.floor(best / 8) + 1, 0, [x, y]);
    this.commitFrame(frameIndex);
  },

  removeFramePoint(frameIndex, index) {
    if (this.frameHandles[frameIndex].length <= 4) {
      this.setStatus("A frame needs at least four points.", "bad");
      return;
    }
    this.frameHandles[frameIndex].splice(index, 1);
    this.commitFrame(frameIndex);
  },

  // Write the guard's points (drawn from now on) and lay the body out again.
  commitGuard() {
    const points = this.guardPoints.map((p) => roundedPoint(this.unwiden(p)));
    this.setField(this.field("prototype.body_shape", "pickguard_points"), points);
    this.refresh();
  },

  addGuardPoint(event) {
    const [x, y] = this.toModel(event);
    // After the point whose span passes nearest the click (8 samples a span).
    const outline = closedCatmullRom(this.guardPoints, 8);
    let best = 0, bestDistance = Infinity;
    outline.forEach(([ox, oy], i) => {
      const distance = (ox - x) ** 2 + (oy - y) ** 2;
      if (distance < bestDistance) { bestDistance = distance; best = i; }
    });
    this.guardPoints.splice(Math.floor(best / 8) + 1, 0, [x, y]);
    this.commitGuard();
  },

  removeGuardPoint(index) {
    if (this.guardPoints.length <= 4) {
      this.setStatus("The pickguard needs at least four points.", "bad");
      return;
    }
    this.guardPoints.splice(index, 1);
    this.commitGuard();
  },

  autoGuard() {
    this.setField(this.field("prototype.body_shape", "pickguard_points"), []);
    this.refresh();
  },

  // Drag one point of a step's line; on drop every step's points are
  // written (drawn from now on: Auto steps goes back to the insets).
  startStepDrag(event, lineIndex, index, handle) {
    event.preventDefault();
    event.stopPropagation();
    // A handle left from before the last redraw no longer has its point.
    if (!this.stepPoints || index >= this.stepPoints[lineIndex].length) return;
    handle.classList.add("dragging");
    // A press that does not move commits nothing, so a double-click lands.
    let moved = false;
    const move = (moveEvent) => {
      moved ||= stirred(event, moveEvent);
      if (!moved) return;
      const [x, y] = this.toModel(moveEvent);
      this.stepPoints[lineIndex][index] = movedPoint(this.stepPoints[lineIndex][index], [x, y]);
      handle.setAttribute("x", x - 2);
      handle.setAttribute("y", -y - 2);
      handle.setAttribute("transform", `rotate(45 ${x} ${-y})`);
      this.stepPaths[lineIndex].setAttribute("d", this.pathData(drawnPolygon(this.stepPoints[lineIndex])));
    };
    const end = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", end);
      window.removeEventListener("pointercancel", end);
      handle.classList.remove("dragging");
      if (moved) this.commitSteps();
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", end);
    window.addEventListener("pointercancel", end);
  },

  // Write every step's points (stored like the body's, before its
  // widening, their marks kept) and lay the body out again.
  commitSteps() {
    const lines = this.stepPoints.map((line) => line
      .filter((p) => Array.isArray(p))
      .map((p) => roundedPoint(this.unwiden(p))));
    this.setField(this.field("prototype.body_shape", "step_points"), lines);
    this.refresh();
  },

  // A click on a step's line adds a point on its nearest side.
  addStepPoint(event, lineIndex) {
    const [x, y] = this.toModel(event);
    const line = this.stepPoints[lineIndex];
    line.splice(nearestSide(line, x, y) + 1, 0, [x, y]);
    this.commitSteps();
  },

  removeStepPoint(lineIndex, index) {
    if (index >= this.stepPoints[lineIndex].length) return;
    if (this.stepPoints[lineIndex].length <= 3) {
      this.setStatus("A step's line needs at least three points.", "bad");
      return;
    }
    this.stepPoints[lineIndex].splice(index, 1);
    this.commitSteps();
  },

  autoSteps() {
    this.setField(this.field("prototype.body_shape", "step_points"), []);
    this.refresh();
  },

  // Make a feature's own NC programs (zeroed at its centre, its cover
  // plates included) and list them as downloads under the drop target.
  async createNc(group) {
    const list = document.getElementById("body-editor-nc-files");
    let payload;
    try {
      payload = collectValues();
    } catch (error) {
      this.setStatus(error.message, "bad");
      return;
    }
    this.setStatus("Making the NC files…", "");
    pyodide.globals.set("payload_json", JSON.stringify(payload));
    pyodide.globals.set("feature_group", group);
    const result = await runPython(
      "import json\nfrom cncguitarwizard.webapp import feature_programs\n" +
      "json.dumps(feature_programs(json.loads(payload_json), feature_group))"
    );
    if (result.error) {
      this.setStatus(result.error, "bad");
      return;
    }
    list.innerHTML = "";
    for (const file of result.files) {
      const item = document.createElement("li");
      const link = document.createElement("a");
      link.href = URL.createObjectURL(new Blob([file.text], { type: "text/plain" }));
      link.download = file.name;
      link.textContent = file.name;
      const button = document.createElement("button");
      button.className = "simulate";
      button.type = "button";
      button.textContent = "Simulate";
      button.title = "Copy this program to the clipboard and open NC Viewer below";
      button.addEventListener("click", () => simulate(file.name, file.text, list));
      item.append(link, " ", button);
      list.appendChild(item);
    }
    this.setStatus(`NC files for the ${result.title}, zeroed at its centre: download them below.`, "ok");
  },

  // Whether a group moved by [dx, dy] lies wholly outside the outline.
  leftBody(group, [dx, dy]) {
    const outline = this.outline();
    const points = [];
    for (const polygon of this.layout.polygons) {
      if (polygon.group === group) points.push(...polygon.points);
    }
    for (const circle of this.layout.circles) {
      if (circle.group !== group) continue;
      for (const [cx, cy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        points.push([circle.x + cx * circle.r, circle.y + cy * circle.r]);
      }
    }
    if (this.layout.jack && group === this.layout.jack.group) points.push([this.layout.jack.x, this.layout.jack.y]);
    return points.length > 0 && points.every(([x, y]) => !pointInPolygon(x + dx, y + dy, outline));
  },

  // What dropping a group off the body removes, or null when it cannot
  // go on its own (the switch cavity, the jack, a last pot or bolt).
  removal(group) {
    const shape = "prototype.body_shape";
    if (group.startsWith("pickup:")) {
      const position = group.split(":")[1];
      return {
        label: `the ${position} pickup`,
        apply: () => {
          const layoutField = this.field("prototype", "body_pickups");
          const names = ["neck", "middle", "bridge"];
          const types = layoutField.value === "custom"
            ? names.map((name) => this.field("prototype", `body_${name}_pickup`).value)
            : schema.pickup_configurations[layoutField.value];
          names.forEach((name, index) => {
            const value = name === position ? "none" : types[index];
            setControlValue(this.field("prototype", `body_${name}_pickup`), value);
          });
          setControlValue(layoutField, "custom");
        },
      };
    }
    if (group === "control") {
      return {
        label: "the controls (control cavity, pots and switch cavity)",
        apply: () => setControlValue(this.field("prototype", "body_controls"), "none"),
      };
    }
    if (group === "battery") {
      return {
        label: "the battery box",
        apply: () => setControlValue(this.field("prototype", "body_battery_box"), false),
      };
    }
    if (group === "strap_guide") {
      return {
        label: "the strap guide",
        apply: () => setControlValue(this.field("prototype", "body_strap_guide"), false),
      };
    }
    if (group.startsWith("pot:")) {
      const input = this.field(shape, "pot_offsets");
      const pots = readValue(input);
      const index = Number(group.split(":")[1]);
      if (pots.length < 2) return null;
      return {
        label: `pot ${index + 1}`,
        apply: () => this.setField(input, pots.filter((_, i) => i !== index)),
      };
    }
    if (group.startsWith("bolt:")) {
      const input = this.field(shape, "neck_bolts");
      let bolts = readValue(input);
      if (!bolts.length) {
        bolts = this.layout.circles
          .filter((c) => c.rear && c.name.startsWith("Neck bolt") && c.name.endsWith("ferrule"))
          .map((c) => [c.x, c.y]);
      }
      const index = Number(group.split(":")[1]);
      if (bolts.length < 2) return null;
      return {
        label: `neck bolt ${index + 1}`,
        apply: () => this.setField(input, bolts.filter((_, i) => i !== index)),
      };
    }
    return null;
  },

  setField(input, value) {
    if (!input) return;
    this.notice = "";
    const type = input.dataset.type;
    if (type === "json") input.value = JSON.stringify(value);
    // An optional value left out (a template's jack_inset) is an empty
    // field, worked out ("auto"), not the text "null".
    else if (type === "optional_float" && value === null) input.value = "";
    else input.value = String(value);
    markChanged(input);
    const fold = input.closest("details.advanced");
    if (fold) flagAdvancedSummary(fold);
    undoHistory.note();
  },

  // Pin the strap guide where it is drawn, moved by (dx, dy) and turned
  // by `degrees`: its fields may be empty (placed automatically), so all
  // three are set from where the layout says it is.
  placeStrapGuide(dx, dy, degrees) {
    const shape = "prototype.body_shape";
    const guide = this.layout.strap_guide;
    if (!guide) return;
    const round = (value) => Math.round(value * 10) / 10;
    this.setField(this.field(shape, "strap_guide_offset"), round(guide.x + dx));
    this.setField(this.field(shape, "strap_guide_y"), round(guide.y + dy));
    this.setField(this.field(shape, "strap_guide_angle_degrees"), round(guide.angle + degrees));
  },

  shiftField(set, name, amount) {
    const input = this.field(set, name);
    if (input) this.setField(input, Math.round((readValue(input) + amount) * 10) / 10);
  },

  // The groups Shift-drag turns: the control cavity (with its cover, pots
  // or plate), the battery box, the jack, the strap guide and each pickup
  // (about its own centre). Round ones only move.
  turnable(group) {
    if (group && group.startsWith("pickup:")) return Boolean(this.layout.pickups && this.layout.pickups[group]);
    return group === "control" || group === "battery" || group === "jack" || group === "strap_guide";
  },

  // The point a group turns about, in the editor's frame (from the heel
  // end): the cavity's centre, a pickup's own centre, or the jack's socket.
  turnCentre(group) {
    if (group.startsWith("pickup:")) return this.layout.pickups[group].centre;
    if (group === "jack" && this.layout.jack) return [this.layout.jack.x, this.layout.jack.y];
    if (group === "control" && this.layout.control) return this.layout.control.centre;
    if (group === "strap_guide" && this.layout.strap_guide) return [this.layout.strap_guide.x, this.layout.strap_guide.y];
    const names = group === "battery"
      ? ["Battery cavity"]
      : ["Control cavity", "Control plate recess"];
    const polygon = this.layout.polygons.find((p) => names.includes(p.name) && p.group === group)
      || this.layout.polygons.find((p) => p.group === group);
    const n = polygon.points.length;
    return [
      polygon.points.reduce((sum, p) => sum + p[0], 0) / n,
      polygon.points.reduce((sum, p) => sum + p[1], 0) / n,
    ];
  },

  startTurn(event, group) {
    const [cx, cy] = this.turnCentre(group);
    const members = [...this.svg.querySelectorAll(`[data-group="${group}"]`)];
    if (group === "control") members.push(...this.svg.querySelectorAll('[data-group^="pot:"]'));
    const bearing = (point) => Math.atan2(point[1] - cy, point[0] - cx) * 180 / Math.PI;
    const start = bearing(this.toModel(event));
    let degrees = 0;
    const move = (moveEvent) => {
      degrees = bearing(this.toModel(moveEvent)) - start;
      degrees = ((degrees + 540) % 360) - 180;
      // The SVG's Y runs down: a counter-clockwise turn in the plan is
      // a negative SVG rotation.
      for (const member of members) member.setAttribute("transform", `rotate(${-degrees} ${cx} ${-cy})`);
      this.setStatus(`Turning ${this.groupLabel(group)} ${Math.round(degrees * 10) / 10}°`, "");
      showReadout(moveEvent, `${(Math.round(degrees * 10) / 10).toFixed(1)}°`);
    };
    const end = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", end);
      window.removeEventListener("pointercancel", end);
      const rounded = Math.round(degrees * 10) / 10;
      if (rounded) {
        this.applyTurn(group, rounded, [cx, cy]);
        this.refresh();
      } else {
        for (const member of members) member.removeAttribute("transform");
      }
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", end);
    window.addEventListener("pointercancel", end);
  },

  // What the status line calls a group while it turns.
  groupLabel(group) {
    if (group === "control") return "the controls";
    if (group.startsWith("pickup:")) return `the ${group.split(":")[1]} pickup`;
    if (group === "strap_guide") return "the strap guide";
    return `the ${group}`;
  },

  // Turn a group by `degrees` (counter-clockwise in the plan) about
  // `centre`: the fields that hold its angle, and a drawn almond's own
  // pots with it. A pickup's angle swings its treble end toward the tail,
  // so a counter-clockwise turn adds to it on the bass side's sign.
  applyTurn(group, degrees, [cx, cy]) {
    const shape = "prototype.body_shape";
    if (group.startsWith("pickup:")) {
      this.shiftField("prototype", this.layout.pickups[group].field, degrees * this.layout.bass_sign);
    } else if (group === "battery") {
      this.shiftField(shape, "battery_angle_degrees", degrees);
    } else if (group === "strap_guide") {
      this.placeStrapGuide(0, 0, degrees);
    } else if (group === "jack") {
      this.shiftField(shape, "jack_direction_degrees", degrees);
    } else if (group === "control") {
      this.shiftField(shape, "control_angle_degrees", degrees);
      const layoutField = this.field("prototype", "body_controls");
      if (layoutField && layoutField.value === "almond_2") {
        const input = this.field(shape, "pot_offsets");
        const angle = degrees * Math.PI / 180;
        const cos = Math.cos(angle), sin = Math.sin(angle);
        const round = (value) => Math.round(value * 10) / 10;
        const pots = readValue(input).map(([x, y]) => [
          round(cx + (x - cx) * cos - (y - cy) * sin),
          round(cy + (x - cx) * sin + (y - cy) * cos),
        ]);
        this.setField(input, pots);
      }
    }
  },

  // Drag one end of the control cavity along its long axis (or one side
  // square to it): the far end stays, so the stretch changes by the drag
  // and the centre (the cover, the pots) moves half of it toward the
  // dragged end.
  startStretch(event, along, end, handle) {
    event.preventDefault();
    event.stopPropagation();
    const [lx, ly] = this.layout.control.axis;
    const [ax, ay] = along ? [lx, ly] : [-ly, lx];
    const [ex, ey] = (along ? this.layout.control.ends : this.layout.control.sides)[end];
    const field = along ? "control_stretch" : "control_stretch_across";
    const what = along ? "longer" : "wider";
    const start = this.toModel(event);
    let moved = 0;
    handle.classList.add("dragging");
    const move = (moveEvent) => {
      const [x, y] = this.toModel(moveEvent);
      moved = Math.round(((x - start[0]) * ax + (y - start[1]) * ay) * 10) / 10;
      handle.setAttribute("x", ex + ax * moved - 3);
      handle.setAttribute("y", -(ey + ay * moved) - 3);
      const change = end === 1 ? moved : -moved;
      this.setStatus(`Control cavity ${change >= 0 ? "+" : ""}${change} mm ${what}`, "");
      showReadout(moveEvent, `${change >= 0 ? "+" : "−"}${Math.abs(change).toFixed(1)} mm ${what}`);
    };
    const finish = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", finish);
      window.removeEventListener("pointercancel", finish);
      handle.classList.remove("dragging");
      if (moved) {
        this.shiftField("prototype.body_shape", field, end === 1 ? moved : -moved);
        this.applyMove("control", [ax * moved / 2, ay * moved / 2]);
        this.refresh();
      }
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", finish);
    window.addEventListener("pointercancel", finish);
  },

  applyMove(group, [dx, dy]) {
    const shape = "prototype.body_shape";
    const round = (value) => Math.round(value * 10) / 10;
    const movePots = (predicate) => {
      const input = this.field(shape, "pot_offsets");
      const pots = readValue(input).map(([x, y], index) => (
        predicate(index) ? [round(x + dx), round(y + dy)] : [x, y]
      ));
      this.setField(input, pots);
    };
    if (group === "control") {
      const input = this.field(shape, "control_shift");
      const [sx, sy] = readValue(input);
      this.setField(input, [round(sx + dx), round(sy + dy)]);
      movePots(() => true);
      // Controls a template draws as on the original move with them.
      for (const name of ["pickguard_controls", "pickguard_cavity_points", "rear_pots"]) {
        const drawn = this.field(shape, name);
        if (!drawn) continue;
        const points = readValue(drawn) || [];
        if (points.length) this.setField(drawn, points.map(([x, y]) => [round(x + dx), round(y + dy)]));
      }
    } else if (group === "switch") {
      for (const name of ["switch_cavity_offset", "switch_cover_offset"]) this.shiftField(shape, name, dx);
      for (const name of ["switch_cavity_y", "switch_cover_y"]) this.shiftField(shape, name, dy);
    } else if (group.startsWith("pot:")) {
      const target = Number(group.split(":")[1]);
      movePots((index) => index === target);
    } else if (group.startsWith("bolt:")) {
      // An empty list means the preset's rectangle: start from where the
      // bolts are drawn now, then move the one that was dragged.
      const input = this.field(shape, "neck_bolts");
      let bolts = readValue(input);
      if (!bolts.length) {
        bolts = this.layout.circles
          .filter((c) => c.rear && c.name.startsWith("Neck bolt") && c.name.endsWith("ferrule"))
          .map((c) => [c.x, c.y]);
      }
      const target = Number(group.split(":")[1]);
      bolts = bolts.map(([x, y], index) => (
        index === target ? [round(x + dx), round(y + dy)] : [x, y]
      ));
      this.setField(input, bolts);
    } else if (group === "battery") {
      this.shiftField(shape, "battery_offset", dx);
      this.shiftField(shape, "battery_y", dy);
    } else if (group === "strap_guide") {
      this.placeStrapGuide(dx, dy, 0);
    } else if (group === "jack") {
      this.shiftField(shape, "jack_offset", dx);
      this.shiftField(shape, "jack_y", dy);
    } else if (group === "pickup:neck") {
      if (this.layout.pickups[group]) {
        this.shiftField("prototype", "body_neck_pickup_offset", dx);
      } else {
        // Held against the neck by its frame: dragged, it comes off it.
        const route = this.layout.polygons.find((p) => p.group === group);
        const xs = route.points.map((p) => p[0]);
        const centre = (Math.min(...xs) + Math.max(...xs)) / 2;
        this.setField(this.field("prototype", "body_neck_pickup_offset"), round(centre + dx));
        this.field("prototype", "body_neck_pickup_against_neck").click();
      }
    } else if (group === "pickup:middle") {
      // Left empty the middle pickup sits halfway; a drag pins it down.
      const route = this.layout.polygons.find((p) => p.group === "pickup:middle");
      const xs = route.points.map((p) => p[0]);
      const centre = (Math.min(...xs) + Math.max(...xs)) / 2;
      this.setField(this.field("prototype", "body_middle_pickup_offset"), round(centre + dx));
    } else if (group === "pickup:bridge") {
      // The offset is measured ahead of the scale line, toward the nut.
      // Start from where the route really is: a bridge that reaches ahead
      // of the scale line (a Floyd Rose) pushes it further forward than
      // the field alone says.
      const route = this.layout.polygons.find((p) => p.group === "pickup:bridge");
      const xs = route.points.map((p) => p[0]);
      const centre = (Math.min(...xs) + Math.max(...xs)) / 2;
      // The bridge line is on the centerline scale (a multiscale's mean).
      const scale = this.layout.scale_line - this.layout.heel_end;
      this.setField(this.field("prototype", "body_bridge_pickup_offset"), round(scale - (centre + dx)));
    }
  },

  addPoint(event) {
    const [x, y] = this.toModel(event);
    // Insert after the control point whose segment passes nearest the click.
    const samples = this.layout.samples_per_segment;
    const outline = this.outline();
    let best = 0, bestDistance = Infinity;
    outline.forEach(([ox, oy], i) => {
      const distance = (ox - x) ** 2 + (oy - y) ** 2;
      if (distance < bestDistance) { bestDistance = distance; best = i; }
    });
    this.points.splice(Math.floor(best / samples) + 1, 0, this.unwiden([x, y]));
    this.commit();
    this.draw();
  },

  removePoint(index) {
    if (this.points.length <= 4) {
      this.setStatus("The outline needs at least four handles.", "bad");
      return;
    }
    this.points.splice(index, 1);
    this.commit();
    this.draw();
  },

  fillTemplates() {
    const select = document.getElementById("body-editor-template");
    if (select.options.length) return;
    // Shown when the drawing matches no template (it has been edited).
    const own = document.createElement("option");
    own.value = "";
    own.textContent = "Your own drawing";
    own.disabled = true;
    select.appendChild(own);
    for (const [key, template] of Object.entries(this.layout.templates)) {
      const option = document.createElement("option");
      option.value = key;
      option.textContent = template.label;
      select.appendChild(option);
    }
  },

  // Show the template the drawing is, or "Your own drawing" once its
  // outline has been changed.
  showTemplate() {
    const select = document.getElementById("body-editor-template");
    if (!this.layout || !select.options.length) return;
    const drawn = JSON.stringify(this.points);
    // Templates may share an outline (the Alexi Hexed's is the RR's):
    // the one chosen stays shown while the drawing is still it.
    const chosen = this.layout.templates[select.value];
    if (chosen && JSON.stringify(chosen.shape.control_points) === drawn) return;
    const match = Object.entries(this.layout.templates).find(
      ([, template]) => JSON.stringify(template.shape.control_points) === drawn
    );
    select.value = match ? match[0] : "";
    this.shown = select.value;
  },

  // Replace the drawing with a template, as soon as one is chosen in
  // Start from (Load loads it again): its outline and its switch, pot and
  // jack placements, which all stay editable afterwards — and any other
  // values it sets (the Alexi Hexed's pickup, controls, bridge and
  // pinstripe). What the template before it set besides its shape, and
  // is still as that left it, goes back to its default, so nothing of it
  // is left on the new one (an Alexi Hexed's stepped top on a Les Paul);
  // a value changed since is kept. Declined, Start from goes back.
  async reset() {
    if (!this.layout) return;
    const select = document.getElementById("body-editor-template");
    const key = select.value;
    const template = this.layout.templates[key];
    if (!template) return;
    const values = template.values || {};
    const leftovers = this.leftovers(template);
    const also = [
      Object.keys(values).length ? ` It also sets ${Object.keys(values).join(", ")}.` : "",
      Object.keys(leftovers).length ? ` ${Object.keys(leftovers).join(", ")} go back to their defaults.` : "",
    ].join("");
    if (!(await askConfirm(`Replace your drawing with ${template.label}?${also}`))) {
      select.value = this.shown || "";
      return;
    }
    const set = "prototype.body_shape";
    for (const [name, value] of Object.entries(template.shape)) {
      if (name === "kind" || name === "control_points") continue;
      this.setField(this.field(set, name), value);
    }
    if (Object.keys(values).length || Object.keys(leftovers).length) {
      applyValues("prototype", { ...leftovers, ...values });
      applyStringLimits();
    }
    this.loaded = key;
    this.shown = key;
    this.points = template.shape.control_points.map((p) => [...p]);
    this.commit();
    this.refresh();
  },

  // The values the template loaded before (or the one the drawing is)
  // set besides its shape, still as it left them, that the next one does
  // not set: each with its default, to put back.
  leftovers(template) {
    const previous = this.layout.templates[this.loaded || this.shown];
    if (!previous || previous === template) return {};
    let now;
    try {
      now = collectValues().prototype;
    } catch (error) {
      return {};
    }
    // Key order aside: a bridge's fields come back in the form's order.
    const canonical = (value) => JSON.stringify(value, (_, v) => (
      v && typeof v === "object" && !Array.isArray(v)
        ? Object.fromEntries(Object.entries(v).sort(([a], [b]) => a.localeCompare(b)))
        : v
    ));
    const defaults = {};
    for (const [name, value] of Object.entries(previous.values || {})) {
      if (name in (template.values || {})) continue;
      if (canonical(now[name]) !== canonical(value)) continue;
      const input = this.field("prototype", name);
      defaults[name] = variantFields[name]
        ? variantFields[name].default
        : input ? JSON.parse(input.dataset.default) : undefined;
      if (defaults[name] === undefined) delete defaults[name];
    }
    return defaults;
  },

  commit() {
    this.notice = "";
    this.input.value = JSON.stringify(this.points);
    markChanged(this.input);
    const fold = this.input.closest("details.advanced");
    if (fold) flagAdvancedSummary(fold);
    undoHistory.note();
  },

  // Report features left outside the outline and the body's size.
  check() {
    const outline = this.outline();
    const xs = outline.map((p) => p[0]), ys = outline.map((p) => p[1]);
    this.size.textContent = `— ${(Math.max(...xs) - Math.min(...xs)).toFixed(0)} × ${(Math.max(...ys) - Math.min(...ys)).toFixed(0)} mm`;
    const outside = new Set();
    for (const polygon of this.layout.polygons) {
      // Contours follow the outline itself, so they are laid out from it.
      if (["neck", "plateau", "tray", "tray_wall"].includes(polygon.role) || polygon.role.startsWith("contour")) continue;
      // The pocket opens onto the horn gap: only its tail wall must be in wood.
      const points = polygon.role === "pocket" ? polygon.points.filter((p) => p[0] > -1) : polygon.points;
      if (points.some(([x, y]) => !pointInPolygon(x, y, outline))) outside.add(polygon.name);
    }
    for (const circle of this.layout.circles) {
      if (!pointInPolygon(circle.x, circle.y, outline)) outside.add(circle.name);
    }
    const controls = this.field("prototype", "body_controls");
    const jackMisses = this.layout.jack && !this.layout.jack.reaches_controls && controls && controls.value !== "none";
    const jackNote = jackMisses
      ? " The jack's bore misses the control cavity: Shift-drag the jack to turn it toward it."
      : "";
    const frameProblem = (this.layout.frames || []).find((frame) => frame.problem);
    const cutBack = (this.layout.frames || []).filter((frame) => frame.adjusted && !frame.problem)
      .map((frame) => frame.position);
    // A heel relief line moved by hand stays as drawn whatever relief or
    // line is chosen, so say so.
    const heelNote = this.layout.heel_relief && !this.layout.heel_relief.automatic
      ? " The heel relief's line is drawn by hand: Auto heel relief goes back to the automatic one."
      : "";
    const frameNote = cutBack.length === 1
      ? ` The ${cutBack[0]} pickup's frame was cut back to fit; drag its points to change it.`
      : cutBack.length
        ? ` The ${cutBack.join(" and ")} pickups' frames were cut back to fit; drag their points to change them.`
        : "";
    // What the build refuses that is drawn anyway (neck bolts with no room
    // where they are asked to go, a heel relief's corner line drawn as the
    // U), first: it says what to change.
    const problems = this.layout.problems || [];
    const outsideNote = outside.size ? ` Outside the outline: ${[...outside].join(", ")}.` : "";
    if (problems.length) {
      this.setStatus(`${problems.join(" ")}${outsideNote}`, "bad");
    } else if (outside.size) {
      this.setStatus(`Outside the outline: ${[...outside].join(", ")}.${jackNote}`, "bad");
    } else if (frameProblem) {
      this.setStatus(`${frameProblem.problem} Drag its points in (or turn it round with body_pickup_frame_direction).`, "bad");
    } else if (jackMisses) {
      this.setStatus(jackNote.trim(), "bad");
    } else if (this.guardGaveWay()) {
      this.setStatus("Every feature fits inside the outline. The drawn pickguard does not cover the controls mounted in it, so the automatic one is used.", "ok");
    } else {
      this.setStatus(`Every feature fits inside the outline.${frameNote}${heelNote}`, "ok");
    }
  },

  // Whether a drawn pickguard gave way to the automatic one, which the
  // controls in the guard (body_controls "pickguard") need over them.
  guardGaveWay() {
    const guard = this.layout.pickguard;
    const drawn = this.field("prototype.body_shape", "pickguard_points");
    return Boolean(guard && guard.automatic && drawn && readValue(drawn).length);
  },

  setStatus(text, kind) {
    showEditorStatus(this, text, kind);
  },
};

document.getElementById("body-editor-reset").addEventListener("click", () => bodyEditor.reset());
document.getElementById("body-editor-turn").addEventListener("click", () => bodyEditor.turn(!bodyEditor.upright));

// Zoom an editor's drawing: Ctrl/Cmd + wheel, or a trackpad's pinch, about
// the pointer (up to 20 times); zoomed in, dragging its background moves
// it, and a double-click on the background, or the chip in its corner
// that says how far it is zoomed, fits the whole drawing again (the chip
// a touch screen's way back). On a touch screen two fingers pinch it
// about their middle and move it with them. The plain wheel scrolls the
// page as ever. The zoom (scale and centre in the drawing's view box)
// outlasts a redraw (see begin).
const ZOOM_TARGETS = ".handle, .frame-handle, .guard-handle, .step-handle, .contour-handle, " +
  ".stretch-handle, .movable, .outline-hit, .inlay-handle, .inlay-hit, .lettering-hit, " +
  ".cover-handle, .cover-stretch, .tuner-hole, .ruler-end, .ruler-hit";

function enableZoom(editor) {
  const svg = editor.svg;
  const frame = document.createElement("div");
  frame.className = "zoom-frame";
  svg.before(frame);
  const chip = document.createElement("button");
  chip.type = "button";
  chip.className = "secondary zoom-chip";
  chip.title = "Fit the whole drawing again (or double-click it)";
  chip.hidden = true;
  // The other top corner's tools: Measure (see enableRuler) and Full
  // window, the drawing over the whole page as big as the window lets it
  // (Escape, or the chip again, puts it back).
  const tools = document.createElement("div");
  tools.className = "frame-tools";
  frame.append(svg, chip, tools);
  const full = document.createElement("button");
  full.type = "button";
  full.className = "secondary";
  full.setAttribute("aria-pressed", "false");
  const setFull = (on) => {
    frame.classList.toggle("full", on);
    document.body.classList.toggle("drawing-full", document.querySelector(".zoom-frame.full") !== null);
    full.textContent = on ? "Close" : "Full window";
    full.title = on ? "Back to the page (Escape)" : "The drawing over the whole window (Escape comes back)";
    full.setAttribute("aria-pressed", String(on));
  };
  setFull(false);
  frame.closeFull = () => setFull(false);
  full.addEventListener("click", () => setFull(!frame.classList.contains("full")));
  tools.append(full);
  // An editor over the whole window keeps its status line (copied in, at
  // its foot, as it changes) and Undo and Redo (the page's own buttons
  // are out of sight then; these work and are kept as theirs are).
  if (editor.status) {
    for (const [kind, label] of [["undo", "Undo"], ["redo", "Redo"]]) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = `secondary ${kind}-button full-only`;
      button.textContent = label;
      button.disabled = true;
      tools.append(button);
    }
    const said = document.createElement("p");
    frame.append(said);
    const copy = () => {
      said.className = `full-status ${editor.status.className}`;
      said.replaceChildren(...[...editor.status.childNodes].map((node) => node.cloneNode(true)));
    };
    new MutationObserver(copy).observe(editor.status, {
      childList: true, subtree: true, characterData: true, attributes: true,
    });
    copy();
  }
  editor.showZoom = () => {
    chip.hidden = !editor.zoom;
    if (editor.zoom) chip.textContent = `${editor.zoom.scale.toFixed(1)}× · Fit`;
  };
  const fit = () => {
    editor.zoom = null;
    svg.setAttribute("viewBox", editor.baseBox.join(" "));
    editor.showZoom();
  };
  chip.addEventListener("click", fit);
  enableRuler(svg, tools);
  const setBox = (x, y, width, height) => {
    const [, , baseWidth] = editor.baseBox;
    const scale = baseWidth / width;
    editor.zoom = scale <= 1.0001 ? null : { scale, cx: x + width / 2, cy: y + height / 2 };
    svg.setAttribute("viewBox", (editor.zoom ? [x, y, width, height] : editor.baseBox).join(" "));
    editor.showZoom();
  };
  svg.addEventListener("wheel", (event) => {
    if (!(event.ctrlKey || event.metaKey) || !editor.baseBox) return;
    event.preventDefault();
    const [, , baseWidth, baseHeight] = editor.baseBox;
    const box = svg.viewBox.baseVal;
    const point = svg.createSVGPoint();
    point.x = event.clientX;
    point.y = event.clientY;
    const at = point.matrixTransform(svg.getScreenCTM().inverse());
    const scale = Math.min(20, Math.max(1, (baseWidth / box.width) * Math.exp(-event.deltaY * 0.002)));
    const width = baseWidth / scale, height = baseHeight / scale;
    // The point under the pointer stays where it is.
    setBox(at.x - (at.x - box.x) * width / box.width, at.y - (at.y - box.y) * height / box.height, width, height);
  }, { passive: false });
  // Two fingers down on the drawing's background (not a handle's or a
  // feature's): a pinch, the drawing's point under their middle kept
  // under it. Listened to on the window only while a finger is down.
  const fingers = new Map();  // pointerId → [clientX, clientY]
  let pinch = null;
  const [first, second] = [() => [...fingers.values()][0], () => [...fingers.values()][1]];
  const middle = () => [(first()[0] + second()[0]) / 2, (first()[1] + second()[1]) / 2];
  const spread = () => Math.hypot(first()[0] - second()[0], first()[1] - second()[1]) || 1;
  const pinchMove = (event) => {
    if (!fingers.has(event.pointerId)) return;
    fingers.set(event.pointerId, [event.clientX, event.clientY]);
    if (!pinch || fingers.size !== 2) return;
    const [, , baseWidth, baseHeight] = editor.baseBox;
    const scale = Math.min(20, Math.max(1, (baseWidth / pinch.width) * (spread() / pinch.spread)));
    const width = baseWidth / scale, height = baseHeight / scale;
    const rect = svg.getBoundingClientRect();
    const [mx, my] = middle();
    setBox(pinch.at[0] - (mx - rect.left) * width / rect.width,
      pinch.at[1] - (my - rect.top) * height / rect.height, width, height);
  };
  const pinchEnd = (event) => {
    fingers.delete(event.pointerId);
    if (fingers.size < 2) pinch = null;
    if (fingers.size) return;
    window.removeEventListener("pointermove", pinchMove);
    window.removeEventListener("pointerup", pinchEnd);
    window.removeEventListener("pointercancel", pinchEnd);
  };
  svg.addEventListener("pointerdown", (event) => {
    if (event.pointerType !== "touch" || !editor.baseBox || event.target.closest(ZOOM_TARGETS)) return;
    if (!fingers.size) {
      window.addEventListener("pointermove", pinchMove);
      window.addEventListener("pointerup", pinchEnd);
      window.addEventListener("pointercancel", pinchEnd);
    }
    fingers.set(event.pointerId, [event.clientX, event.clientY]);
    if (fingers.size !== 2) return;
    const box = svg.viewBox.baseVal;
    const rect = svg.getBoundingClientRect();
    const [mx, my] = middle();
    pinch = {
      spread: spread(),
      width: box.width,
      at: [box.x + (mx - rect.left) * box.width / rect.width, box.y + (my - rect.top) * box.height / rect.height],
    };
  });
  // Zoomed in, one pointer dragging the background moves the drawing; a
  // second finger turns it into a pinch for good.
  svg.addEventListener("pointerdown", (event) => {
    if (!editor.zoom || event.button !== 0 || event.target.closest(ZOOM_TARGETS)) return;
    const start = [event.clientX, event.clientY];
    const box = svg.viewBox.baseVal;
    const from = [box.x, box.y, box.width, box.height];
    const ratio = svg.getScreenCTM().a;
    let pinched = false;
    const move = (moveEvent) => {
      if (moveEvent.pointerId !== event.pointerId) return;
      pinched ||= fingers.size > 1;
      if (pinched) return;
      setBox(from[0] - (moveEvent.clientX - start[0]) / ratio, from[1] - (moveEvent.clientY - start[1]) / ratio,
        from[2], from[3]);
    };
    const end = (endEvent) => {
      if (endEvent.pointerId !== event.pointerId) return;
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", end);
      window.removeEventListener("pointercancel", end);
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", end);
    window.addEventListener("pointercancel", end);
  });
  svg.addEventListener("dblclick", (event) => {
    if (!editor.zoom || event.target.closest(ZOOM_TARGETS)) return;
    fit();
  });
}
// A ruler over a drawing (an editor's, or a result plot: all drawn in
// millimetres), shown with the Measure chip in its top corner: drag either
// end — it snaps to the middle of a handle or hole near it, Alt-drag not,
// and Shift keeps it level or upright — or its line to move it whole. Its
// length, and how far it runs each way, are written at its middle. It
// lies over the drawing in the drawing's own units, put back on top
// whenever the drawing is redrawn and sized for the zoom.
const RULER_SNAP = 8;  // pixels

function enableRuler(svg, tools) {
  const chip = document.createElement("button");
  chip.type = "button";
  chip.className = "secondary";
  chip.textContent = "Measure";
  chip.title = "A ruler to drag over the drawing: drag its ends (they snap to handles and holes; Alt-drag not, " +
    "Shift keeps it level or upright) or its line";
  chip.setAttribute("aria-pressed", "false");
  tools.prepend(chip);
  const ns = "http://www.w3.org/2000/svg";
  const group = document.createElementNS(ns, "g");
  group.setAttribute("class", "ruler");
  const make = (name, attributes) => {
    const node = document.createElementNS(ns, name);
    for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
    group.append(node);
    return node;
  };
  const hit = make("line", { class: "ruler-hit" });
  const line = make("line", { class: "ruler-line" });
  const ends = [make("circle", { class: "ruler-end" }), make("circle", { class: "ruler-end" })];
  const label = make("text", { class: "ruler-label", "text-anchor": "middle" });
  let ruler = null;  // its two ends, in the drawing's units

  const toDrawing = (clientX, clientY) => {
    const point = svg.createSVGPoint();
    point.x = clientX;
    point.y = clientY;
    const at = point.matrixTransform(svg.getScreenCTM().inverse());
    return [at.x, at.y];
  };
  const draw = () => {
    const ctm = svg.getScreenCTM();
    if (!ruler || !ctm) return;
    if (svg.lastElementChild !== group) svg.append(group);
    const unit = 1 / ctm.a;  // a screen pixel in the drawing's units
    const [[ax, ay], [bx, by]] = ruler;
    for (const node of [hit, line]) {
      Object.entries({ x1: ax, y1: ay, x2: bx, y2: by }).forEach(([key, value]) => node.setAttribute(key, value));
    }
    hit.setAttribute("stroke-width", 12 * unit);
    ruler.forEach(([x, y], index) => {
      Object.entries({ cx: x, cy: y, r: 5 * unit, "stroke-width": 1.5 * unit })
        .forEach(([key, value]) => ends[index].setAttribute(key, value));
    });
    const length = Math.hypot(bx - ax, by - ay);
    // The label beside the line's middle, on the side away from it.
    const [nx, ny] = length ? [-(by - ay) / length, (bx - ax) / length] : [0, -1];
    const side = ny > 0 ? -1 : 1;
    label.setAttribute("x", (ax + bx) / 2 + nx * 14 * unit * side);
    label.setAttribute("y", (ay + by) / 2 + ny * 14 * unit * side + 4 * unit);
    label.setAttribute("font-size", 12 * unit);
    label.setAttribute("stroke-width", 3 * unit);
    label.textContent = `${length.toFixed(1)} mm · ↔ ${Math.abs(bx - ax).toFixed(1)} · ↕ ${Math.abs(by - ay).toFixed(1)}`;
  };
  const show = (on) => {
    if (on) {
      // Across the middle of what is in view, level.
      const box = svg.viewBox.baseVal;
      const [cx, cy] = [box.x + box.width / 2, box.y + box.height / 2];
      ruler = [[cx - box.width * 0.3, cy], [cx + box.width * 0.3, cy]];
      draw();
    } else {
      ruler = null;
      group.remove();
    }
    chip.setAttribute("aria-pressed", String(on));
  };
  chip.addEventListener("click", () => show(!ruler));

  // An end near the middle of a handle or a hole (on the screen) goes to it.
  const snap = (clientX, clientY) => {
    let best = null;
    for (const circle of svg.querySelectorAll("circle:not(.ruler-end)")) {
      const box = circle.getBoundingClientRect();
      if (!box.width) continue;
      const gap = Math.hypot(box.left + box.width / 2 - clientX, box.top + box.height / 2 - clientY);
      if (gap < RULER_SNAP && (!best || gap < best.gap)) best = { gap, box };
    }
    return best ? toDrawing(best.box.left + best.box.width / 2, best.box.top + best.box.height / 2) : null;
  };
  const drag = (event, move) => {
    event.preventDefault();
    event.stopPropagation();
    const follow = (moveEvent) => {
      if (moveEvent.pointerId !== event.pointerId) return;
      move(moveEvent);
      draw();
    };
    const end = (endEvent) => {
      if (endEvent.pointerId !== event.pointerId) return;
      window.removeEventListener("pointermove", follow);
      window.removeEventListener("pointerup", end);
      window.removeEventListener("pointercancel", end);
    };
    window.addEventListener("pointermove", follow);
    window.addEventListener("pointerup", end);
    window.addEventListener("pointercancel", end);
  };
  ends.forEach((node, index) => node.addEventListener("pointerdown", (event) => drag(event, (moveEvent) => {
    let point = (!moveEvent.altKey && !moveEvent.shiftKey && snap(moveEvent.clientX, moveEvent.clientY))
      || toDrawing(moveEvent.clientX, moveEvent.clientY);
    if (moveEvent.shiftKey) {
      const other = ruler[1 - index];
      point = Math.abs(point[0] - other[0]) >= Math.abs(point[1] - other[1])
        ? [point[0], other[1]] : [other[0], point[1]];
    }
    ruler[index] = point;
  })));
  hit.addEventListener("pointerdown", (event) => {
    const start = toDrawing(event.clientX, event.clientY);
    const from = ruler.map((end) => [...end]);
    drag(event, (moveEvent) => {
      const [x, y] = toDrawing(moveEvent.clientX, moveEvent.clientY);
      ruler = from.map(([ex, ey]) => [ex + x - start[0], ey + y - start[1]]);
    });
  });
  // Back on top after a redraw, and sized again for a zoom or a resize.
  new MutationObserver(draw).observe(svg, { childList: true, attributes: true, attributeFilter: ["viewBox"] });
  new ResizeObserver(draw).observe(svg);
}

document.addEventListener("keydown", (event) => {
  if (event.key !== "Escape") return;
  for (const frame of document.querySelectorAll(".zoom-frame.full")) frame.closeFull();
});

// A plot (the plan view, a toolpath plot) zooms as an editor's drawing
// does: its own view box is the whole of it.
function zoomablePlot(holder) {
  const svg = holder.querySelector("svg");
  const baseBox = svg?.getAttribute("viewBox")?.trim().split(/[\s,]+/).map(Number);
  if (!baseBox || baseBox.length !== 4 || !(baseBox[2] > 0)) return;
  enableZoom({ svg, baseBox, zoom: null });
}

// Build floats in the corner while the page's own is out of sight (the
// page scrolled on below it on a narrow screen, the form's column on a
// wide one), and does as it does: unusable until the page is ready,
// "Building…" while it builds.
const buildFloat = document.getElementById("build-float");
new IntersectionObserver(([entry]) => {
  buildFloat.hidden = entry.isIntersecting;
}).observe(buildButton);
new MutationObserver(() => {
  const busy = buildButton.classList.contains("busy");
  buildFloat.disabled = buildButton.disabled;
  buildFloat.classList.toggle("busy", busy);
  buildFloat.textContent = busy ? "Building…" : "Build";
}).observe(buildButton, { attributes: true, attributeFilter: ["disabled", "class"] });
buildFloat.addEventListener("click", build);

// A built result prints as a sheet for the workshop (the Print button, or
// the browser's own printing): the guitar's name, instrument and the day
// at its head, every program unfolded; the page's CSS leaves the rest out.
// Nothing built, the page prints as it is.
let programsOpenBeforePrint = false;

window.addEventListener("beforeprint", () => {
  const built = !output.classList.contains("hidden");
  document.body.classList.toggle("print-result", built);
  if (!built) return;
  const instrument = instrumentSelect.selectedOptions[0]?.textContent ?? "";
  const name = guitarName.value.trim() || "Prototype001";
  document.getElementById("print-title").textContent =
    `${name} — ${instrument} · ${new Date().toLocaleDateString()}`;
  const programs = document.getElementById("summary-programs");
  programsOpenBeforePrint = programs.open;
  programs.open = true;
});
window.addEventListener("afterprint", () => {
  if (!document.body.classList.contains("print-result")) return;
  document.body.classList.remove("print-result");
  document.getElementById("summary-programs").open = programsOpenBeforePrint;
});
document.getElementById("print-result").addEventListener("click", () => window.print());

// The quick links, each only while its panel shows (a result once one is
// built, the headstock editor while there is a headstock to draw, …).
const jumpLinks = [...document.querySelectorAll("#jump a[data-panel]")];
function syncJump() {
  for (const link of jumpLinks) {
    link.hidden = document.getElementById(link.dataset.panel).classList.contains("hidden");
  }
}
const panelWatch = new MutationObserver(syncJump);
for (const link of jumpLinks) {
  panelWatch.observe(document.getElementById(link.dataset.panel), { attributes: true, attributeFilter: ["class"] });
}
syncJump();

// A tip a day: one sentence, the same all day and another tomorrow, in
// the footer (the app layout's status bar). Each day steps 7919 (a prime)
// along the list, so the order looks random and every tip comes round
// once before any comes back.
const TIPS = [
  "With EMG actives (81–89, JH, not JR), always use 24 V: two V23GA batteries in series.",
  "Oil your strings, at least where they cross the nut and the bridge.",
  "Active pickups drain their battery while a cable is plugged in: unplug when you stop.",
  "EMG actives want 25 kΩ pots; passive humbuckers 500 kΩ, single coils 250 kΩ.",
  "Copper tape in the control cavity, grounded to the pots, cuts the hum.",
  "Scuff a pot's back before soldering to it, and keep the hot iron there only briefly.",
  "Soft pencil graphite in the nut slots keeps the strings from binding.",
  "Intonation: if the 12th fret's note is sharp of its harmonic, move the saddle back.",
  "Turn the truss rod an eighth to a quarter turn at a time, then let the neck settle.",
  "Restringing a floating tremolo? A block of wood under it keeps it from tipping.",
  "Oil rosewood and ebony fretboards now and then, but not a finished maple one.",
  "Wipe your strings after playing and they last far longer.",
  "Let wood settle in your shop for a few weeks before you cut it.",
  "Measure your cutter with calipers and enter its real diameter.",
  "Air-cut every new program above the stock first.",
  "Touch off Z again after every tool change; X and Y stay on index pin 1.",
  "Watch the pin 1 → pin 2 → pin 1 check before the spindle starts: your last chance to catch a wrong zero.",
  "Fret slot cutters snap easily: high speed, small step-downs.",
  "Burn marks on maple mean a dull cutter or too slow a feed.",
  "Run the vacuum while cutting: the Bonus has a dust shoe to print for the router.",
  "Press / anywhere to find a setting.",
  "Ctrl/Cmd+Enter builds; Ctrl/Cmd+S saves your design.",
  "An NC file's name says its cutter: when the name changes, change the cutter.",
  "Easy mode: choose a style and build, the long list of settings hidden.",
  "combine_programs runs a part's programs with the same cutter as one.",
];
function tipOfTheDay(date = new Date()) {
  const day = Math.floor(Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()) / 86400000);
  return TIPS[(day * 7919) % TIPS.length];
}
const tipLine = document.getElementById("tip-of-the-day");
tipLine.textContent = `Tip of the day: ${tipOfTheDay()}`;
tipLine.title = tipLine.textContent;
tipLine.hidden = false;

// The list of shortcuts: from the header, or ? anywhere but a field.
const keysDialog = document.getElementById("keys-dialog");

// A window that only shows something closes on a click beside it (on its
// backdrop) as on Escape; a question keeps waiting for its answer.
function closeOnBackdrop(dialog) {
  dialog.addEventListener("click", (event) => {
    // On something in it (an arrow, the picture): not beside it. A click
    // on the backdrop reaches the dialog itself, as one on its padding.
    if (event.target !== dialog) return;
    const box = dialog.getBoundingClientRect();
    const inside = event.clientX >= box.left && event.clientX <= box.right
      && event.clientY >= box.top && event.clientY <= box.bottom;
    if (!inside) dialog.close();
  });
}
closeOnBackdrop(keysDialog);
closeOnBackdrop(document.getElementById("setting-picture-dialog"));
for (const arrow of document.querySelectorAll("#setting-picture-dialog .picture-step")) {
  arrow.addEventListener("click", () => settingPictures.step(Number(arrow.dataset.step)));
}
document.getElementById("setting-picture-dialog").addEventListener("keydown", (event) => {
  if (event.key === "ArrowLeft") settingPictures.step(-1);
  else if (event.key === "ArrowRight") settingPictures.step(1);
  else return;
  event.preventDefault();
});
document.getElementById("show-keys").addEventListener("click", () => keysDialog.showModal());
document.addEventListener("keydown", (event) => {
  if (event.key !== "?" || event.ctrlKey || event.metaKey || event.altKey) return;
  if (event.target.closest?.("input, select, textarea, [contenteditable]")) return;
  if (document.querySelector("dialog[open]")) return;
  event.preventDefault();
  keysDialog.showModal();
});

// A menu (File ▾) closes once one of its buttons is chosen, on a click
// anywhere else, or on Escape (the keyboard back on its title).
for (const menu of document.querySelectorAll("details.menu")) {
  menu.addEventListener("click", (event) => {
    if (event.target.closest(".menu-items button")) menu.open = false;
  });
}
document.addEventListener("click", (event) => {
  for (const menu of document.querySelectorAll("details.menu[open]")) {
    if (!menu.contains(event.target)) menu.open = false;
  }
});
document.addEventListener("keydown", (event) => {
  if (event.key !== "Escape") return;
  for (const menu of document.querySelectorAll("details.menu[open]")) {
    if (menu.contains(document.activeElement)) menu.querySelector("summary").focus();
    menu.open = false;
    event.preventDefault();
  }
});

// The body editor's Auto buttons only where they do something (a
// pickguard, an arm contour, a stepped top, a belly cut, a heel relief on), and New
// pattern with an engraving laid out at random (not a drawn one).
function syncBodyButtons() {
  const field = (name) => form.querySelector(`[data-set="prototype"][data-name="${name}"]`);
  const on = (name) => Boolean(field(name)?.checked);
  const positive = (name) => Number(field(name)?.value) > 0;
  const shown = {
    "body-editor-auto-guard": on("body_pickguard"),
    "body-editor-auto-arm": positive("body_arm_contour_depth"),
    "body-editor-auto-steps": on("body_stepped_top"),
    "body-editor-auto-belly": positive("body_belly_cut_depth"),
    "body-editor-auto-leg": positive("body_leg_contour_depth"),
    "body-editor-round-top": positive("body_top_bevel_width"),
    "body-editor-round-back": positive("body_back_bevel_width"),
    "body-editor-auto-heel": (field("body_heel_relief")?.value ?? "none") !== "none",
    "body-editor-new-pattern": on("body_engraving") && field("body_engraving_pattern")?.value !== "drawn",
  };
  for (const [id, visible] of Object.entries(shown)) document.getElementById(id).hidden = !visible;
}
form.addEventListener("change", syncBodyButtons);
form.addEventListener("input", syncBodyButtons);
try {
  if (localStorage.getItem("cncguitarwizard.bodyUpright") === "1") bodyEditor.turn(true);
} catch {
  // No storage: sideways, as by default.
}
document.getElementById("body-editor-template").addEventListener("change", () => bodyEditor.reset());
document.getElementById("body-editor-auto-guard").addEventListener("click", () => bodyEditor.autoGuard());
document.getElementById("body-editor-auto-steps").addEventListener("click", () => bodyEditor.autoSteps());
document.getElementById("body-editor-auto-arm").addEventListener("click", () => bodyEditor.autoContour("arm"));
document.getElementById("body-editor-auto-belly").addEventListener("click", () => bodyEditor.autoContour("belly"));
document.getElementById("body-editor-auto-leg").addEventListener("click", () => bodyEditor.autoContour("leg"));
document.getElementById("body-editor-round-top").addEventListener("click", () => bodyEditor.addRoundStretch("top"));
document.getElementById("body-editor-round-back").addEventListener("click", () => bodyEditor.addRoundStretch("back"));
document.getElementById("body-editor-auto-heel").addEventListener("click", () => bodyEditor.autoContour("heel"));
// A new engraving pattern: another seed (turning the engraving on).
document.getElementById("body-editor-new-pattern").addEventListener("click", () => {
  setControlValue(bodyEditor.field("prototype", "body_engraving"), true);
  rerollSeed(bodyEditor.field("prototype", "body_engraving_seed"));
});
// ---------------------------------------------------------------------------
// Headstock editor: drag the two edges of a "drawn" headstock over the
// fixed tuner holes. Each edge is [distance from the nut, half-width]
// points ending at the tip, joined by the same rounded curve Python uses
// (SmoothCurve), starting flat from the nut's half-width; the tip may be
// shaped with points of its own.

// A rounded curve y(x) through points, as Python's SmoothCurve: each
// interior point's slope is its neighbours' chord, the first zero, the
// last its secant; it may swing past the points.
function smoothCurve(points) {
  const n = points.length;
  const slopes = [0];
  for (let i = 1; i < n - 1; i++) {
    slopes.push((points[i + 1][1] - points[i - 1][1]) / (points[i + 1][0] - points[i - 1][0]));
  }
  slopes.push((points[n - 1][1] - points[n - 2][1]) / (points[n - 1][0] - points[n - 2][0]));
  // A corner takes on each side its own side's secant (slopes leave each
  // point, arriving reach it), as geometry.primitives.SmoothCurve.
  const arriving = [...slopes];
  points.forEach((point, i) => {
    if (!isCorner(point)) return;
    if (i > 0) arriving[i] = (point[1] - points[i - 1][1]) / (point[0] - points[i - 1][0]);
    if (i < n - 1) slopes[i] = (points[i + 1][1] - point[1]) / (points[i + 1][0] - point[0]);
  });
  return (x) => {
    if (x <= points[0][0]) return points[0][1];
    if (x >= points[n - 1][0]) return points[n - 1][1];
    let i = 0;
    while (points[i + 1][0] < x) i++;
    const [x0, y0] = points[i], [x1, y1] = points[i + 1];
    const w = x1 - x0, t = (x - x0) / w, t2 = t * t, t3 = t2 * t;
    return (2 * t3 - 3 * t2 + 1) * y0 + (t3 - 2 * t2 + t) * w * slopes[i]
      + (-2 * t3 + 3 * t2) * y1 + (t3 - t2) * w * arriving[i + 1];
  };
}

// A drawn headstock's edges meet in a point when their tip corners lie
// closer than this (Python's TIP_POINT_WIDTH); dragged within the snap
// distance, the corners are brought together.
const HEADSTOCK_TIP_POINT = 1.0;
const HEADSTOCK_POINT_SNAP = 3.0;

// A tuner's key as the headstock editor shows it, as the 3D preview
// places it: how far it lies sideways from its post toward its own edge,
// and its size along the neck and across, in mm.
const TUNER_KEY_REACH = 26;
const TUNER_KEY_SIZE = [13, 16];

// The back as it is lofted, seen from behind and above (webapp.back_view,
// "nut" or "heel"), drawn into an editor's view box; only the latest
// asked for is shown.
async function drawBackView(editor, box, where) {
  const ticket = (editor.viewTicket = (editor.viewTicket || 0) + 1);
  let payload;
  try {
    payload = collectValues();
  } catch (error) {
    return;
  }
  box.classList.add("busy");
  pyodide.globals.set("back_view_json", JSON.stringify(payload));
  const view = await runPython(
    "import json\nfrom cncguitarwizard.webapp import back_view\n" +
    `json.dumps(back_view(json.loads(back_view_json), ${JSON.stringify(where)}))`
  );
  if (ticket !== editor.viewTicket) return;
  box.classList.remove("busy");
  const picture = box.querySelector(".volute-picture");
  if (view.error) picture.textContent = view.error;
  else picture.innerHTML = view.svg || "";
}

// Where a line drawn across the back ([x, y] points in the model frame,
// from one side to the other) is along the neck at y: where it crosses
// y, or past its ends, its nearest end's x.
function lineXAt(line, y) {
  for (let i = 0; i + 1 < line.length; i++) {
    const [x1, y1] = line[i], [x2, y2] = line[i + 1];
    if (y1 !== y2 && (y1 - y) * (y2 - y) <= 0) return x1 + (x2 - x1) * (y - y1) / (y2 - y1);
  }
  let best = line[0][0], gap = Infinity;
  for (const [x, yy] of line) {
    if (Math.abs(yy - y) < gap) [best, gap] = [x, Math.abs(yy - y)];
  }
  return best;
}

// Lines drawn across the neck's back, seen from behind: a drawn volute's
// (headstock_volute_style), the headstock's root with the volute off
// (headstock_root_style) and the heel's (heel_root_style). Each editor's
// layout holds a kind's {origin, lines, treble} (a joint's with its style
// and style_field too), each line {field, points, whole, drawn, line}:
// its points as handles, [along from origin toward the headstock,
// across], half of it from the centre line out (the other half mirrors
// them, the first on the centre line, the mirrored ones paler handles) or,
// its sides differing (whole), all of it from the -Y side to the +Y side;
// and the whole line in the model frame. Dragging a mirrored handle parts
// the two sides, the line drawn whole from then on; Sides alike puts the
// treble side's shape on both again (sidesAlike). Dragging a handle
// draws that line (its setting, from where drawing starts while none is);
// a click on a line adds a point, a right-click or Alt-click removes one,
// a double-click makes it a sharp bend. A point stays inside the kind's
// limits along the neck and clear of the lines either side of it (its
// order, from the neck's side toward the block's), so the lines never
// cross. A joint still smooth is drawn lighter, where its lines start,
// and drawing one makes it drawn. Called on the editor (this): its
// element, pathData, toModel and layout.
const backLines = {
  draw(kind, titles, solid) {
    const set = this.layout[kind];
    const smooth = set.style === "smooth";
    const group = this.element("g", { class: `back-lines ${kind}${smooth ? " smooth" : ""}` });
    if (smooth) {
      titles = Object.fromEntries(Object.entries(titles)
        .map(([name, title]) => [name, `${title} (smooth: drag a point to draw your own)`]));
    }
    for (const [name, line] of Object.entries(set.lines)) {
      this.element("path", { class: solid.includes(name) ? "volute-line" : "volute-line end", d: this.pathData(line.line) }, group);
      const hit = this.element("path", { class: "outline-hit", d: this.pathData(line.line), "stroke-width": 3 }, group);
      hit.addEventListener("click", (event) => {
        if (event.detail <= 1) backLines.addPoint.call(this, event, kind, name);
      });
      this.element("title", {}, hit).textContent = `${titles[name]} — click the line to add a point`;
      const whole = line.whole;
      line.points.forEach((point, index) => {
        const handle = this.element("circle", {
          class: isCorner(point) ? "volute-handle corner" : "volute-handle",
          cx: set.origin - point[0], cy: -point[1], r: 1.4,
        }, group);
        this.element("title", {}, handle).textContent = index === 0 && !whole
          ? `${titles[name]}: its middle, on the centre line — drag it along the neck, or across to move it off the centre line (the two sides then differ)`
          : `${titles[name]} — drag the point to draw the line, double-click for a sharp bend (or round again), Alt/Option-click or right-click to remove it`;
        handle.addEventListener("pointerdown", (event) => {
          if (event.altKey) {
            backLines.removePoint.call(this, kind, name, index);
            return;
          }
          backLines.startDrag.call(this, event, kind, name, index, handle);
        });
        handle.addEventListener("dblclick", (event) => {
          event.preventDefault();
          const points = line.points.map((p) => [...p]);
          points[index] = toggledCorner(points[index]);
          backLines.commit.call(this, kind, name, points);
        });
        handle.addEventListener("contextmenu", (event) => {
          event.preventDefault();
          backLines.removePoint.call(this, kind, name, index);
        });
      });
      if (whole) continue;
      // The mirrored side's points, paler: dragging one parts the sides.
      const both = backLines.bothSides(line.points);
      both.forEach((point, at) => {
        if (point[1] >= 0) return;
        const ghost = this.element("circle", {
          class: "volute-handle mirror", cx: set.origin - point[0], cy: -point[1], r: 1.4,
        }, group);
        this.element("title", {}, ghost).textContent =
          `${titles[name]} — this side mirrors the other: drag the point to shape this side on its own`;
        ghost.addEventListener("pointerdown", (event) => {
          backLines.startDrag.call(this, event, kind, name, at, ghost, both);
        });
      });
    }
  },

  // Whether a line's points are all of it, its sides differing (a point
  // across on the -Y side), rather than half, mirrored.
  isWhole(points) {
    return points.some((point) => point[1] < 0);
  },

  // A half line's points and their mirror: all of it, the -Y side first,
  // as a whole line holds them (Python's drawn_back_line).
  bothSides(points) {
    if (backLines.isWhole(points)) return points.map((p) => [...p]);
    const mirror = [...points].reverse()
      .filter((point) => Math.abs(point[1]) > 1e-9)
      .map((point) => movedPoint(point, [point[0], -point[1]]));
    return [...mirror, ...points.map((p) => [...p])];
  },

  // Sides alike again: each line drawn whole (its sides differing) takes
  // its treble side's shape on both sides, half of it kept from the
  // centre line out.
  sidesAlike(kind) {
    const set = this.layout[kind];
    for (const [name, line] of Object.entries(set.lines)) {
      if (!line.whole) continue;
      const middle = set.origin - lineXAt(line.line, 0);
      const side = line.points
        .filter((point) => point[1] * set.treble > 1e-9)
        .map((point) => movedPoint(point, [point[0], Math.abs(point[1])]))
        .sort((a, b) => a[1] - b[1]);
      backLines.commit.call(this, kind, name, [[middle, 0], ...side]);
    }
  },

  // A line's whole length in the model frame from half its points and
  // their mirror, as Python's drawn_back_line.
  whole(points, origin) {
    return openCatmullRom(
      backLines.bothSides(points).map((point) => movedPoint(point, [origin - point[0], point[1]])), 8,
    );
  },

  // Where along the neck a point of a line may go, at across: [least,
  // most] model x.
  allowed(kind, name, across) {
    const set = this.layout[kind];
    let [low, high] = set.limits || [-Infinity, Infinity];
    const order = set.order || [];
    const at = order.indexOf(name);
    const room = 1;
    const neighbour = (other) => lineXAt(set.lines[other].line, across);
    // The line before it, toward the neck, and after it, toward the block.
    if (at > 0) {
      const x = neighbour(order[at - 1]);
      if (set.toward > 0) low = Math.max(low, x + room);
      else high = Math.min(high, x - room);
    }
    if (at >= 0 && at + 1 < order.length) {
      const x = neighbour(order[at + 1]);
      if (set.toward > 0) high = Math.min(high, x - room);
      else low = Math.max(low, x + room);
    }
    return [low, high];
  },

  // Drag a point of a line. A whole line's (``wholePoints``: a mirrored
  // point's line made whole) stays between its neighbours across, its ends
  // each on its own side. A half line's middle moves along the neck and
  // across too: dragged as the whole line, its sides parting off the
  // centre line, half again when let go on it.
  startDrag(event, kind, name, index, handle, wholePoints = null) {
    event.preventDefault();
    event.stopPropagation();
    // A drag's line shown until the drawing is redrawn: none left over.
    for (const old of this.svg.querySelectorAll(".cover-preview")) old.remove();
    const origin = this.layout[kind].origin;
    let points = wholePoints || this.layout[kind].lines[name].points.map((p) => [...p]);
    let middle = -1;
    if (index === 0 && !backLines.isWhole(points)) {
      const both = backLines.bothSides(points);
      middle = both.length - points.length;
      [points, index] = [both, middle];
    }
    const whole = backLines.isWhole(points);
    const across = (y) => {
      if (!whole) return Math.max(0, y);
      const last = points.length - 1;
      const low = index > 0 ? points[index - 1][1] + 0.5 : -Infinity;
      const high = index < last ? points[index + 1][1] - 0.5 : Infinity;
      const kept = Math.min(high, Math.max(low, y));
      // Its ends stay one on each side, so it stays whole.
      if (index === 0) return Math.min(kept, -0.5);
      if (index === last) return Math.max(kept, 0.5);
      // A half line's middle comes back onto the centre line near it.
      if (index === middle && Math.abs(kept) < 0.5) return 0;
      return kept;
    };
    const start = this.toModel(event);
    const [x0, y0] = [origin - points[index][0], points[index][1]];
    let moved = false;
    const preview = this.element("path", { class: "cover-preview" });
    const move = (moveEvent) => {
      moved ||= stirred(event, moveEvent);
      if (!moved) return;
      const [x, y] = this.toModel(moveEvent);
      const ny = across(y0 + y - start[1]);
      const [low, high] = backLines.allowed.call(this, kind, name, ny);
      const nx = Math.min(high, Math.max(low, x0 + x - start[0]));
      points[index] = movedPoint(points[index], [origin - nx, ny]);
      handle.setAttribute("cx", nx);
      handle.setAttribute("cy", -ny);
      preview.setAttribute("d", this.pathData(backLines.whole(points, origin)));
    };
    const end = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", end);
      window.removeEventListener("pointercancel", end);
      if (!moved) {
        preview.remove();
        return;
      }
      // A half line's middle let go on the centre line: still half.
      const half = middle >= 0 && points[middle][1] === 0;
      backLines.commit.call(this, kind, name, half ? points.slice(middle) : points);
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", end);
    window.addEventListener("pointercancel", end);
  },

  // A click on a line adds a point between the two drawn ones nearest it
  // (on the drawn half, whichever side was clicked).
  addPoint(event, kind, name) {
    const origin = this.layout[kind].origin;
    const points = this.layout[kind].lines[name].points.map((p) => [...p]);
    const [x, y] = this.toModel(event);
    // On a half line, on the drawn half whichever side was clicked.
    const across = backLines.isWhole(points) ? y : Math.abs(y);
    let best = points.length - 1, bestDistance = Infinity;
    for (let i = 0; i + 1 < points.length; i++) {
      const [ax, ay] = [origin - points[i][0], points[i][1]];
      const [bx, by] = [origin - points[i + 1][0], points[i + 1][1]];
      const dx = bx - ax, dy = by - ay;
      const t = Math.max(0, Math.min(1, ((x - ax) * dx + (across - ay) * dy) / (dx * dx + dy * dy || 1)));
      const distance = (ax + t * dx - x) ** 2 + (ay + t * dy - across) ** 2;
      if (distance < bestDistance) { bestDistance = distance; best = i; }
    }
    points.splice(best + 1, 0, [origin - x, across]);
    backLines.commit.call(this, kind, name, points);
  },

  // A half line's middle stays, a whole line's ends, and two points at
  // least.
  removePoint(kind, name, index) {
    const points = this.layout[kind].lines[name].points.map((p) => [...p]);
    const ends = backLines.isWhole(points) ? [0, points.length - 1] : [0];
    if (ends.includes(index) || points.length <= 2) return;
    points.splice(index, 1);
    backLines.commit.call(this, kind, name, points);
  },

  // Write a line's points, to the tenth of a millimetre, into its setting
  // (a smooth joint drawn from then on).
  commit(kind, name, points) {
    const set = this.layout[kind];
    const setting = (fieldName) => form.querySelector(`[data-set='prototype'][data-name='${fieldName}']`);
    if (set.style_field && set.style !== "drawn") setControlValue(setting(set.style_field), "drawn");
    const tenth = (value) => Math.round(value * 10) / 10;
    setControlValue(setting(set.lines[name].field), points.map((point) => movedPoint(point, [tenth(point[0]), tenth(point[1])])));
    syncMirrors();
  },
};

const headstockEditor = {
  panel: document.getElementById("headstock-editor"),
  svg: document.getElementById("headstock-editor-svg"),
  status: document.getElementById("headstock-editor-status"),
  size: document.getElementById("headstock-editor-size"),
  edges: { bass: [], treble: [] },
  // Points shaping the tip: [how far past the tip line, y], -Y to +Y.
  tip: [],
  layout: null,
  paths: {},
  hits: {},
  refreshTimer: null,
  template: null,  // the neck template last loaded on this form

  inputs() {
    return {
      bass: form.querySelector("[data-set='prototype'][data-name='headstock_bass_edge']"),
      treble: form.querySelector("[data-set='prototype'][data-name='headstock_treble_edge']"),
      tip: form.querySelector("[data-set='prototype'][data-name='headstock_tip_points']"),
      outline: form.querySelector("[data-set='prototype'][data-name='headstock_outline']"),
      holes: form.querySelector("[data-set='prototype'][data-name='tuner_hole_points']"),
      keys: form.querySelector("[data-set='prototype'][data-name='tuner_key_angles']"),
    };
  },

  sync() {
    const { outline, bass, treble } = this.inputs();
    // A headless neck has no headstock to draw.
    const headless = form.querySelector("[data-set='prototype'][data-name='headless']");
    const active = outline && outline.value === "drawn" && !(headless && headless.checked);
    this.panel.classList.toggle("hidden", !active);
    showMirroredRows();
    if (!active) return;
    try {
      this.edges = { bass: JSON.parse(bass.value), treble: JSON.parse(treble.value) };
    } catch (error) {
      this.edges = { bass: [], treble: [] };
    }
    try {
      this.tip = JSON.parse(this.inputs().tip.value);
    } catch (error) {
      this.tip = [];
    }
    this.refresh();
  },

  async refresh() {
    if (this.panel.classList.contains("hidden") || !pyodide || outOfSight(this)) return;
    let payload;
    try {
      payload = collectValues();
    } catch (error) {
      this.setStatus(`Cannot place the tuners: ${error.message}`, "bad");
      return;
    }
    pyodide.globals.set("payload_json", JSON.stringify(payload));
    const layout = await runPython(
      "import json\nfrom cncguitarwizard.webapp import headstock_editor_layout\n" +
      "json.dumps(headstock_editor_layout(json.loads(payload_json)))"
    );
    if (layout.error) {
      this.setStatus(layout.error, "bad");
      return;
    }
    this.layout = layout;
    // Until a handle is moved the edge fields stay empty and the drawing
    // follows the fitted outline (a changed style or length redraws it);
    // the first edit writes the edges.
    if (this.untouched()) {
      this.edges = structuredClone(layout.start_edges);
      this.tip = [];
    }
    this.draw();
    this.drawVoluteViewSoon();
  },

  // The back behind the nut seen from behind and above, as it is lofted
  // (webapp.back_view), drawn a moment after the editor so dragging stays
  // quick; only while there is a volute or a drawn root on it.
  drawVoluteViewSoon() {
    clearTimeout(this.voluteTimer);
    const box = document.getElementById("headstock-editor-volute");
    box.hidden = !this.layout?.volute && !this.layout?.root;
    if (box.hidden) return;
    this.voluteTimer = setTimeout(() => drawBackView(this, box, "nut"), 400);
  },

  untouched() {
    const { bass, treble } = this.inputs();
    try {
      return !JSON.parse(bass.value).length || !JSON.parse(treble.value).length;
    } catch (error) {
      return true;
    }
  },

  scheduleRefresh() {
    clearTimeout(this.refreshTimer);
    this.refreshTimer = setTimeout(() => this.refresh(), 400);
  },

  element(name, attributes, parent) {
    return bodyEditor.element.call(this, name, attributes, parent);
  },

  begin(mirrored, minX, minY, maxX, maxY) {
    return bodyEditor.begin.call(this, mirrored, minX, minY, maxX, maxY);
  },

  // Y of a side's edge from its half-width, in the model frame.
  sign(side) {
    return (side === "bass" ? 1 : -1) * this.layout.bass_sign;
  },

  length() {
    return this.edges.bass[this.edges.bass.length - 1][0];
  },

  curve(side) {
    return smoothCurve([[0, this.layout.nut_half_width], ...this.edges[side]]);
  },

  // The tip corners' Y, low (-Y) and high (+Y).
  tipCorners() {
    const ys = ["bass", "treble"].map((side) => this.sign(side) * this.edges[side][this.edges[side].length - 1][1]);
    return [Math.min(...ys), Math.max(...ys)];
  },

  // Whether the edges meet in a point at the tip (closer than
  // TIP_POINT_WIDTH, as Python's HeadstockPlan.pointed).
  pointed() {
    const [low, high] = this.tipCorners();
    return high - low < HEADSTOCK_TIP_POINT;
  },

  // Where a pointed tip's edges meet.
  tipPoint() {
    const [low, high] = this.tipCorners();
    return [-this.length(), (low + high) / 2];
  },

  // The side lying toward +Y (1) or -Y (-1).
  sideOfY(ySign) {
    return ySign * this.layout.bass_sign > 0 ? "bass" : "treble";
  },

  // Model Y of the +Y (1) or -Y (-1) edge at a distance from the nut.
  edgeY(distance, ySign) {
    return ySign * this.curve(this.sideOfY(ySign))(distance);
  },

  // The tip's nodes as drawn, from its -Y corner to its +Y corner: the
  // two edges' last points (the tip corners) and the tip points between.
  tipNodes() {
    const [low, high] = [-1, 1].map((ySign) => this.edges[this.sideOfY(ySign)].at(-1));
    return [low, ...this.tip, high];
  },

  // The tip as model points from its -Y corner to its +Y corner, as
  // Python's HeadstockPlan.tip_outline: straight without tip points,
  // else a Catmull-Rom curve through them leaving each corner along its
  // edge, sharp at a node marked a corner (its tangent each way half its
  // own span's chord, as tip_tangents).
  tipOutline() {
    const length = this.length();
    if (this.pointed()) return [this.tipPoint(), this.tipPoint()];
    const low = [-length, this.edgeY(length, -1)], high = [-length, this.edgeY(length, 1)];
    if (!this.tip.length) return [low, high];
    const points = [low, ...this.tip.map(([past, y]) => [-(length + past), y]), high];
    const sharp = this.tipNodes().map(isCorner);
    const step = Math.min(0.5, length / 10);
    const direction = (ySign) => {
      const slope = (this.edgeY(length, ySign) - this.edgeY(length - step, ySign)) / step;
      const norm = Math.hypot(1, slope);
      return [-1 / norm, slope / norm];
    };
    const n = points.length;
    const leaving = [], arriving = [];
    points.forEach((point, i) => {
      const before = points[Math.max(i - 1, 0)], after = points[Math.min(i + 1, n - 1)];
      let smooth;
      if (i === 0) {
        const chord = Math.hypot(after[0] - point[0], after[1] - point[1]);
        const [dx, dy] = direction(-1);
        smooth = [dx * chord, dy * chord];
      } else if (i === n - 1) {
        const chord = Math.hypot(before[0] - point[0], before[1] - point[1]);
        const [dx, dy] = direction(1);
        smooth = [-dx * chord, -dy * chord];
      } else {
        smooth = [(after[0] - before[0]) / 2, (after[1] - before[1]) / 2];
      }
      leaving.push(sharp[i] ? [(after[0] - point[0]) / 2, (after[1] - point[1]) / 2] : smooth);
      arriving.push(sharp[i] ? [(point[0] - before[0]) / 2, (point[1] - before[1]) / 2] : smooth);
    });
    const samples = [points[0]];
    for (let i = 0; i < n - 1; i++) {
      const [p0, p1, m0, m1] = [points[i], points[i + 1], leaving[i], arriving[i + 1]];
      for (let k = 1; k <= 16; k++) {
        const t = k / 16, t2 = t * t, t3 = t2 * t;
        const h00 = 2 * t3 - 3 * t2 + 1, h10 = t3 - 2 * t2 + t, h01 = -2 * t3 + 3 * t2, h11 = t3 - t2;
        samples.push([0, 1].map((c) => h00 * p0[c] + h10 * m0[c] + h01 * p1[c] + h11 * m1[c]));
      }
    }
    return samples;
  },

  // The tip from the bass corner to the treble corner, for the outline.
  tipSamples() {
    const tip = this.tipOutline();
    return this.sign("bass") < 0 ? tip : [...tip].reverse();
  },

  // How far a point lies from the tip's outline (as Python measures it).
  tipClearance(x, y) {
    const tip = this.tipOutline();
    let best = Infinity;
    for (let i = 0; i + 1 < tip.length; i++) {
      const [ax, ay] = tip[i], [bx, by] = tip[i + 1];
      const dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy;
      const t = l2 ? Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / l2)) : 0;
      best = Math.min(best, Math.hypot(x - (ax + t * dx), y - (ay + t * dy)));
    }
    return best;
  },

  reach() {
    return Math.max(this.length(), ...this.tipOutline().map(([x]) => -x));
  },

  // The outline as model points: one side nut to tip, the other back.
  samples(side) {
    const length = this.length(), step = this.layout.sample_step;
    const distances = new Set([0, length, ...this.edges[side].map((p) => p[0])]);
    for (let d = step; d < length; d += step) distances.add(d);
    const curve = this.curve(side), sign = this.sign(side);
    return [...distances].sort((a, b) => a - b).map((d) => [-d, sign * curve(d)]);
  },

  pathData(points) {
    return points.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(2)},${(-y).toFixed(2)}`).join(" ");
  },

  draw() {
    const layout = this.layout;
    const bass = this.samples("bass"), treble = this.samples("treble");
    const tip = this.tipSamples();
    const keyTips = layout.holes.map((h) => this.alongKey(h, TUNER_KEY_REACH + TUNER_KEY_SIZE[1] / 2));
    const all = [...bass, ...treble, ...tip, ...layout.holes.map((h) => [h.x, h.y]), ...keyTips];
    const xs = all.map((p) => p[0]), ys = all.map((p) => p[1]);
    const margin = 25;
    const minX = Math.min(...xs) - margin, maxX = 70;
    const minY = Math.min(...ys) - margin, maxY = Math.max(...ys) + margin;
    this.begin(layout.mirrored, minX, minY, maxX, maxY);
    const grid = this.element("g", { stroke: "#eee6d8", "stroke-width": 0.3 });
    for (let x = Math.ceil(minX / 10) * 10; x <= maxX; x += 10) this.element("line", { x1: x, y1: -maxY, x2: x, y2: -minY }, grid);
    for (let y = Math.ceil(minY / 10) * 10; y <= maxY; y += 10) this.element("line", { x1: minX, y1: -y, x2: maxX, y2: -y }, grid);
    this.element("line", { x1: minX, y1: 0, x2: maxX, y2: 0, stroke: "#bbb", "stroke-width": 0.4, "stroke-dasharray": "3,2" });
    // The neck past the nut, for scale.
    const half = layout.nut_half_width;
    this.element("rect", { x: 0, y: -half, width: 70, height: 2 * half, fill: "#3b2a1a", "fill-opacity": 0.85 });
    // Which side is which, beside the neck: a left-handed build's drawing
    // is turned over, its labels turned back to read.
    for (const side of ["bass", "treble"]) {
      const y = this.sign(side) * (half + 6);
      const label = this.element("text", {
        class: "side-label", x: 24, y: layout.mirrored ? y : -y,
        ...(layout.mirrored ? { transform: "scale(1,-1)" } : {}),
      });
      label.textContent = `${side} side`;
    }
    // The tuners' keys, out past the edge toward their own side, each
    // turned by its angle (as the 3D preview places them), under the
    // face: only what reaches past the edge shows. They follow a dragged
    // hole; drag one to turn it round its post.
    this.keys = layout.holes.map((hole, index) => {
      const shaft = this.element("line", { class: "tuner-shaft" });
      const key = this.element("ellipse", { class: "tuner-key", rx: TUNER_KEY_SIZE[0] / 2, ry: TUNER_KEY_SIZE[1] / 2 });
      key.addEventListener("pointerdown", (event) => this.startKeyTurn(event, index, key));
      this.element("title", {}, key).textContent = `Tuner key (${hole.side}) — drag to turn it round its post`;
      return { shaft, key };
    });
    this.element("path", {
      d: this.pathData([...bass, ...tip.slice(1, -1), ...[...treble].reverse()]) + " Z",
      fill: "#f1e4c8", stroke: "none",
    });
    // The nut: the board running on past the nut line (a slotted or
    // zero-fret nut's, a locking nut's shelf), the nut on it, a zero fret.
    const nut = layout.nut;
    if (nut) {
      if (nut.board) this.element("path", { d: this.pathData(nut.board) + " Z", fill: "#3b2a1a", "fill-opacity": 0.85 });
      const look = nut.locking
        ? { fill: "#3c3c3c", stroke: "#111" }
        : { fill: "#efe8d6", stroke: "#8a7a5a" };
      const shape = this.element("path", { d: this.pathData(nut.nut) + " Z", "stroke-width": 0.4, ...look });
      this.element("title", {}, shape).textContent = "The nut (nut_style)";
      if (nut.zero_fret) {
        const [[x1, y1], [x2, y2]] = nut.zero_fret;
        const fret = this.element("line", { x1, y1: -y1, x2, y2: -y2, stroke: "#d9c9a8", "stroke-width": 1.2 });
        this.element("title", {}, fret).textContent = "The zero fret, on the nut line";
      }
    }
    for (const side of ["bass", "treble"]) {
      const points = side === "bass" ? bass : treble;
      this.paths[side] = this.element("path", {
        d: this.pathData(points),
        fill: "none", stroke: "#6b4a1f", "stroke-width": 0.8, "stroke-linecap": "round",
      });
      // A wide, invisible stroke over the edge: one click adds a handle.
      const hit = this.element("path", { class: "outline-hit", d: this.pathData(points), "stroke-width": 4 });
      hit.addEventListener("click", (event) => {
        if (event.shiftKey) {
          this.straightenEdge(event, side);
          return;
        }
        if (event.detail <= 1) this.addPoint(event, side);
      });
      this.element("title", {}, hit).textContent =
        "Click the edge to add a handle, Shift-click it to make the span straight (or curved again)";
      this.hits = { ...this.hits, [side]: hit };
    }
    this.tipLine = this.element("path", {
      d: this.pathData(tip), fill: "none",
      stroke: "#6b4a1f", "stroke-width": 0.8, "stroke-linejoin": "round",
    });
    // One click on the tip adds a point that shapes it.
    this.tipHit = this.element("path", { class: "outline-hit", d: this.pathData(tip), "stroke-width": 4 });
    this.tipHit.addEventListener("click", (event) => {
      if (event.shiftKey) {
        this.straightenTip(event);
        return;
      }
      if (event.detail <= 1) this.addTipPoint(event);
    });
    this.element("title", {}, this.tipHit).textContent =
      "Click the tip to add a handle, Shift-click it to make the span straight (or curved again)";
    // The strings, thick to thin from the bass: along their lines on the
    // neck, over the nut and on to the posts they are wound on (as the 3D
    // preview winds them), under the holes and following a dragged one.
    this.strings = layout.strings.map((string, index) => {
      const neck = [maxX, this.stringY(string, maxX)];
      const width = 1.2 - (0.6 * index) / Math.max(1, layout.strings.length - 1);
      const line = this.element("polyline", { class: "string", "stroke-width": width });
      return { line, fixed: [neck, string.nut], tuner: string.tuner };
    });
    this.showStrings();
    // The tuner holes, each with the edge's clearance round it (dashed):
    // drag one to move it.
    this.holeNodes = layout.holes.map((hole, index) => {
      const ring = this.element("circle", { cx: hole.x, cy: -hole.y, r: layout.min_edge_distance, fill: "none", stroke: "#8a4b1e", "stroke-width": 0.25, "stroke-dasharray": "1.5,1.5", "pointer-events": "none" });
      const node = this.element("circle", { class: "tuner-hole", cx: hole.x, cy: -hole.y, r: hole.r });
      node.addEventListener("pointerdown", (event) => this.startHoleDrag(event, index, node));
      this.element("title", {}, node).textContent =
        `Tuner hole (${hole.side}) — drag to slide it along its edge, Shift-drag to move it anywhere`;
      // The tuner's post standing in it.
      const post = this.element("circle", { class: "tuner-post", cx: hole.x, cy: -hole.y, r: layout.post_radius });
      return { node, ring, post };
    });
    this.holeNodes.forEach((_, index) => this.showKey(index));
    // The truss-rod cover over the adjuster's trough (an adjuster at the
    // headstock), with its handles.
    if (layout.truss_cover) this.drawCover(layout.truss_cover);
    // The volute on the back behind the nut, with its handles; with the
    // volute off, the root's two lines (headstock_root_style): how the
    // neck's back runs into the headstock's.
    if (layout.volute) this.drawVolute(layout.volute);
    if (layout.root) {
      backLines.draw.call(this, "root", {
        flat: "Where the headstock's back begins, the joint's rounding",
        neck: "Where the neck's own profile begins: how far the rounding runs onto the neck",
      }, ["flat"]);
    }
    document.getElementById("headstock-editor-reset-root").hidden = layout.root?.style !== "drawn";
    // Sides alike: the volute's lines, or the root's with the volute off.
    const backKind = layout.volute?.lines ? "volute" : layout.root ? "root" : null;
    this.backKind = backKind;
    document.getElementById("headstock-editor-alike").hidden =
      !backKind || !Object.values(layout[backKind].lines).some((line) => line.whole);
    this.edgeHandles = { bass: [], treble: [] };
    for (const side of ["bass", "treble"]) {
      const sign = this.sign(side);
      this.edges[side].forEach((point, index) => {
        const [d, h] = point;
        const handle = this.element("circle", { class: isCorner(point) ? "handle corner" : "handle", cx: -d, cy: -sign * h, r: 2.2 });
        this.element("title", {}, handle).textContent =
          "Drag to shape the edge, double-click to make it a sharp corner (or round again), Alt-click or right-click to remove";
        this.edgeHandles[side].push(handle);
        handle.addEventListener("pointerdown", (event) => this.startDrag(event, side, index, handle));
        handle.addEventListener("dblclick", (event) => {
          event.preventDefault();
          this.edges[side][index] = toggledCorner(this.edges[side][index]);
          this.commit();
          this.draw();
        });
        handle.addEventListener("contextmenu", (event) => { event.preventDefault(); this.removePoint(side, index); });
      });
    }
    this.tip.forEach((point, index) => {
      const [past, y] = point;
      const handle = this.element("circle", { class: isCorner(point) ? "handle corner" : "handle", cx: -(this.length() + past), cy: -y, r: 2.2 });
      this.element("title", {}, handle).textContent =
        "Drag to shape the tip, double-click to make it a sharp corner (or round again), Alt-click or right-click to remove";
      handle.addEventListener("pointerdown", (event) => this.startTipDrag(event, index, handle));
      handle.addEventListener("dblclick", (event) => {
        event.preventDefault();
        this.tip[index] = toggledCorner(this.tip[index]);
        this.commit();
        this.draw();
      });
      handle.addEventListener("contextmenu", (event) => { event.preventDefault(); this.removeTipPoint(index); });
    });
    // The lettering, in blue as the body's engraving; drag it to move it.
    if (layout.lettering) {
      const group = this.element("g", { class: "lettering" });
      for (const line of layout.lettering.lines) {
        this.element("path", { class: "lettering-line", d: this.pathData(line) }, group);
        const hit = this.element("path", { class: "lettering-hit", d: this.pathData(line) }, group);
        hit.addEventListener("pointerdown", (event) => this.startLetteringDrag(event, group));
      }
      this.element("title", {}, group).textContent = "The headstock lettering — drag it to move it";
    }
    // Lines drawn on the face in another program (Import SVG), engraved
    // as the lettering is.
    if (layout.engraving) {
      const group = this.element("g", { class: "drawn-engraving" });
      for (const line of layout.engraving.lines) {
        this.element("path", { class: "lettering-line", d: this.pathData(line) }, group);
      }
      this.element("title", {}, group).textContent =
        "Engraved on the face, drawn in another program — Export SVG to change it";
    }
    this.check();
    fillLegend(document.getElementById("headstock-editor-legend"), headstockLegend(layout));
  },

  // The truss-rod cover: its trough dashed, the plate and its screws;
  // square handles on its corners (drag one to draw your own cover,
  // double-click one to curve the outline through it, Alt/Option-click or
  // right-click one to remove it, click its edge to add one, Shift-click
  // it to curve a side) and round ones past its far end and its widest
  // side to make it longer or wider.
  drawCover(cover) {
    const group = this.element("g", { class: "truss-cover" });
    this.element("path", { class: "cover-trough", d: this.pathData(cover.trough) + " Z" }, group);
    this.coverPath = this.element("path", { class: "cover-body", d: this.pathData(cover.outline) + " Z" }, group);
    const hit = this.element("path", { class: "outline-hit", d: this.pathData(cover.outline) + " Z", "stroke-width": 3 }, group);
    hit.addEventListener("click", (event) => {
      if (event.shiftKey) {
        const corners = cover.corners.map((c) => [...c]);
        const [x, y] = this.toModel(event);
        this.commitCover(toggledRoundSpan(corners, nearestSide(corners.map((c) => this.coverPoint(c)), x, y)));
        return;
      }
      if (event.detail <= 1) this.addCoverCorner(event);
    });
    this.element("title", {}, hit).textContent =
      "The truss-rod cover — click its edge to add a corner, Shift-click it to make the side curved (or straight again)";
    for (const [x, y] of cover.screws) {
      this.element("circle", { cx: x, cy: -y, r: cover.screw_radius, fill: "#fff", stroke: "#222", "stroke-width": 0.3, "pointer-events": "none" }, group);
    }
    cover.corners.forEach((corner, index) => {
      const [x, y] = this.coverPoint(corner);
      const handle = this.element("rect", {
        class: isRound(corner) ? "cover-handle round" : "cover-handle", x: x - 1.1, y: -y - 1.1, width: 2.2, height: 2.2,
        rx: isRound(corner) ? 1.1 : 0,
      }, group);
      this.element("title", {}, handle).textContent =
        "A corner of the cover — drag it to draw your own cover, double-click to curve the outline through it (or make it a corner again), Alt/Option-click or right-click to remove it";
      handle.addEventListener("pointerdown", (event) => {
        if (event.altKey) {
          this.removeCoverCorner(index);
          return;
        }
        this.startCoverDrag(event, index, handle);
      });
      handle.addEventListener("dblclick", (event) => {
        event.preventDefault();
        const corners = cover.corners.map((c) => [...c]);
        corners[index] = toggledRound(corners[index]);
        this.commitCover(corners);
      });
      handle.addEventListener("contextmenu", (event) => {
        event.preventDefault();
        this.removeCoverCorner(index);
      });
    });
    const widest = cover.corners.reduce((best, c) => (Math.abs(c[1]) > Math.abs(best[1]) ? c : best));
    const [sideX, sideY] = this.coverPoint([widest[0], Math.abs(widest[1])]);
    const stretches = [
      ["length", [cover.back - cover.length - 3, 0], "Drag to make the cover longer or shorter (truss_rod_cover_length)"],
      ["width", [sideX, sideY + 3], "Drag to make the cover wider or narrower (truss_rod_cover_width)"],
    ];
    for (const [kind, [x, y], title] of stretches) {
      const handle = this.element("circle", { class: `cover-stretch ${kind}`, cx: x, cy: -y, r: 1.6 }, group);
      this.element("title", {}, handle).textContent = title;
      handle.addEventListener("pointerdown", (event) => this.startCoverStretch(event, kind, handle));
    }
  },

  // The volute (headstock_pointed_volute), on the back behind the nut.
  // The rounded arrow is shown dashed, to see where it is. A drawn one
  // (headstock_volute_style "drawn") is three lines across the back: its
  // crest (solid) and where it ends in the headstock and in the neck
  // (dashed), drawn with their handles (backLines).
  drawVolute(volute) {
    if (volute.style !== "drawn") {
      const group = this.element("g", { class: "volute" });
      const outline = this.element("path", { class: "volute-outline", d: this.pathData(volute.outline) + " Z" }, group);
      this.element("title", {}, outline).textContent =
        "The volute (the rounded arrow), on the back behind the nut — a drawn one (headstock_volute_style) is its crest and both its ends, drawn";
      return;
    }
    backLines.draw.call(this, "volute", {
      crest: "The volute's crest, its highest line",
      headstock: "Where the volute ends in the headstock's back",
      neck: "Where the volute ends in the neck's back",
    }, ["crest"]);
  },

  // A cover corner or screw, (along, across) as truss_rod_cover_points
  // holds it, in the model frame.
  coverPoint([u, v]) {
    const cover = this.layout.truss_cover;
    return [cover.back - u * cover.length, (v * cover.width) / 2];
  },

  coverUnit([x, y]) {
    const cover = this.layout.truss_cover;
    return [Math.max(0, (cover.back - x) / cover.length), (2 * y) / cover.width];
  },

  // Drag a corner; the outline is shown straight between the corners
  // until Python rounds it again.
  startCoverDrag(event, index, handle) {
    event.preventDefault();
    event.stopPropagation();
    const corners = this.layout.truss_cover.corners.map((c) => [...c]);
    const start = this.toModel(event);
    const [x0, y0] = this.coverPoint(corners[index]);
    let moved = false;
    const preview = this.element("path", { class: "cover-preview" });
    const move = (moveEvent) => {
      // A double-click's jitter is not a drag.
      moved ||= stirred(event, moveEvent);
      if (!moved) return;
      const [x, y] = this.toModel(moveEvent);
      corners[index] = movedPoint(corners[index], this.coverUnit([x0 + x - start[0], y0 + y - start[1]]));
      const [hx, hy] = this.coverPoint(corners[index]);
      handle.setAttribute("x", hx - 1.1);
      handle.setAttribute("y", -hy - 1.1);
      preview.setAttribute("d", this.pathData(drawnPolygon(corners.map((c) => movedPoint(c, this.coverPoint(c))))) + " Z");
    };
    const end = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", end);
      window.removeEventListener("pointercancel", end);
      if (moved) this.commitCover(corners);
      else preview.remove();
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", end);
    window.addEventListener("pointercancel", end);
  },

  // A click on the cover's edge adds a corner on the nearest side.
  addCoverCorner(event) {
    const corners = this.layout.truss_cover.corners.map((c) => [...c]);
    const [x, y] = this.toModel(event);
    const side = nearestSide(corners.map((c) => this.coverPoint(c)), x, y);
    corners.splice(side + 1, 0, this.coverUnit([x, y]));
    this.commitCover(corners);
  },

  removeCoverCorner(index) {
    const corners = this.layout.truss_cover.corners.map((c) => [...c]);
    if (corners.length <= 3) return;
    corners.splice(index, 1);
    this.commitCover(corners);
  },

  // Write a drawn (custom) cover: its corners (round ones marked), the
  // screws where they were, and the size it was drawn at.
  commitCover(corners) {
    const cover = this.layout.truss_cover;
    const field = (name) => form.querySelector(`[data-set='prototype'][data-name='${name}']`);
    const unit = (point) => movedPoint(point, [0, 1].map((i) => Math.round(point[i] * 10000) / 10000));
    setControlValue(field("truss_rod_cover_length"), cover.length);
    setControlValue(field("truss_rod_cover_width"), cover.width);
    setControlValue(field("truss_rod_cover_screws"), cover.screw_points.map(unit));
    setControlValue(field("truss_rod_cover_points"), corners.map(unit));
    const style = field("truss_rod_cover_style");
    if (style.value !== "custom") setControlValue(style, "custom");
    syncMirrors();
  },

  // Drag the round handle past the far end (length) or the widest side
  // (width); on drop the size is written, to the half millimetre.
  startCoverStretch(event, kind, handle) {
    event.preventDefault();
    event.stopPropagation();
    const cover = this.layout.truss_cover;
    const start = this.toModel(event);
    let size = cover[kind];
    const move = (moveEvent) => {
      const [x, y] = this.toModel(moveEvent);
      size = kind === "length"
        ? Math.max(5, cover.length + (start[0] - x))
        : Math.max(5, cover.width + 2 * (y - start[1]));
      if (kind === "length") handle.setAttribute("cx", x);
      else handle.setAttribute("cy", -y);
      this.setStatus(`Cover ${kind}: ${size.toFixed(1)} mm`, "ok");
    };
    const end = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", end);
      window.removeEventListener("pointercancel", end);
      if (size === cover[kind]) return;
      setControlValue(
        form.querySelector(`[data-set='prototype'][data-name='truss_rod_cover_${kind}']`),
        Math.round(size * 2) / 2,
      );
      syncMirrors();
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", end);
    window.addEventListener("pointercancel", end);
  },

  // Drag the lettering; on drop its centre is written (headstock_engraving_x / _y).
  startLetteringDrag(event, group) {
    event.preventDefault();
    event.stopPropagation();
    const start = this.toModel(event);
    let delta = [0, 0];
    const move = (moveEvent) => {
      const [x, y] = this.toModel(moveEvent);
      delta = [x - start[0], y - start[1]];
      group.setAttribute("transform", `translate(${delta[0]} ${-delta[1]})`);
    };
    const end = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", end);
      window.removeEventListener("pointercancel", end);
      if (!delta[0] && !delta[1]) return;
      const [cx, cy] = this.layout.lettering.centre;
      const round = (v) => Math.round(v * 10) / 10;
      setControlValue(form.querySelector("[data-set='prototype'][data-name='headstock_engraving_x']"), round(cx + delta[0]));
      setControlValue(form.querySelector("[data-set='prototype'][data-name='headstock_engraving_y']"), round(cy + delta[1]));
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", end);
    window.addEventListener("pointercancel", end);
  },

  toModel(event) {
    return bodyEditor.toModel.call(this, event);
  },

  // Move one handle; a tip handle sets the length of both edges. Tip
  // corners brought within HEADSTOCK_POINT_SNAP of each other meet in a
  // point; a pointed tip's corners then move together (the point), unless
  // Shift parts them.
  place(side, index, [x, y], part = false) {
    const edge = this.edges[side];
    const isTip = index === edge.length - 1;
    const half = Math.round(y * this.sign(side) * 10) / 10;
    let distance = Math.round(-x * 10) / 10;
    if (isTip) {
      const before = Math.max(
        ...["bass", "treble"].map((s) => (this.edges[s].length > 1 ? this.edges[s][this.edges[s].length - 2][0] : 0))
      );
      distance = Math.max(distance, before + 2);
      for (const s of ["bass", "treble"]) this.edges[s][this.edges[s].length - 1][0] = distance;
      const other = side === "bass" ? "treble" : "bass";
      const otherEnd = this.edges[other][this.edges[other].length - 1];
      const otherY = this.sign(other) * otherEnd[1];
      if (this.dragPointed && !part) {
        // The point moves: both corners to it.
        edge[index][1] = half;
        otherEnd[1] = Math.round(y * this.sign(other) * 10) / 10;
        this.tip = [];
        return;
      }
      if (!part && Math.abs(y - otherY) < HEADSTOCK_POINT_SNAP) {
        // Close enough: they meet.
        edge[index][1] = Math.round(otherY * this.sign(side) * 10) / 10;
        this.tip = [];
        return;
      }
    } else {
      const low = index > 0 ? edge[index - 1][0] + 1 : 1;
      distance = Math.min(Math.max(distance, low), edge[index + 1][0] - 1);
      edge[index][0] = distance;
    }
    edge[index][1] = half;
  },

  // The edges and the tip drawn as they are now, not yet committed: a
  // drag under way, or the tour showing one.
  showEdges() {
    const bass = this.samples("bass"), treble = this.samples("treble");
    this.paths.bass.setAttribute("d", this.pathData(bass));
    this.paths.treble.setAttribute("d", this.pathData(treble));
    this.hits.bass.setAttribute("d", this.pathData(bass));
    this.hits.treble.setAttribute("d", this.pathData(treble));
    const tip = this.tipSamples();
    this.tipLine.setAttribute("d", this.pathData(tip));
    this.tipHit.setAttribute("d", this.pathData(tip));
  },

  startDrag(event, side, index, handle) {
    if (event.altKey) {
      this.removePoint(side, index);
      return;
    }
    event.preventDefault();
    handle.classList.add("dragging");
    // A pointed tip's corner drags the point, unless Shift parts them.
    this.dragPointed = index === this.edges[side].length - 1 && this.pointed();
    pickHandle(this, () => this.edgeHandles?.[side]?.[index], (dx, dy) => this.nudgeEdge(side, index, dx, dy));
    const insets = this.holeInsets();
    // A press that does not move commits nothing, so a double-click lands
    // on the same handle.
    let moved = false;
    const move = (moveEvent) => {
      moved ||= stirred(event, moveEvent);
      if (!moved) return;
      this.place(side, index, this.toModel(moveEvent), moveEvent.shiftKey);
      this.showEdges();
      this.followEdges(insets);
      const [d, h] = this.edges[side][index];
      handle.setAttribute("cx", -d);
      handle.setAttribute("cy", -this.sign(side) * h);
      this.check();
      showReadout(moveEvent, `${d.toFixed(1)} mm from the nut · ${h.toFixed(1)} mm from the centreline`);
    };
    const end = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", end);
      window.removeEventListener("pointercancel", end);
      handle.classList.remove("dragging");
      if (!moved) return;
      this.commit();
      if (this.holesMoved(insets)) this.commitHoles();
      this.draw();
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", end);
    window.addEventListener("pointercancel", end);
  },

  // How far in from its own edge each tuner hole sits, at its distance
  // from the nut: a dragged edge keeps its holes that far in (see
  // followEdges).
  holeInsets() {
    return this.layout.holes.map((hole) => {
      const distance = -hole.x;
      return { distance, y: hole.y, inset: this.curve(hole.side)(distance) - hole.y / this.sign(hole.side) };
    });
  },

  // The holes moved with the edges as they are now, each its inset in
  // from its own edge; drawn, not yet committed.
  followEdges(insets) {
    this.layout.holes.forEach((hole, index) => {
      const { distance, inset } = insets[index];
      hole.y = this.sign(hole.side) * (this.curve(hole.side)(distance) - inset);
      this.showHole(index);
    });
  },

  // Whether a hole has left the place it had when the insets were taken.
  holesMoved(insets) {
    return this.layout.holes.some((hole, index) => Math.abs(hole.y - insets[index].y) > 0.05);
  },

  showHole(index) {
    const hole = this.layout.holes[index];
    for (const node of Object.values(this.holeNodes[index])) {
      node.setAttribute("cx", hole.x);
      node.setAttribute("cy", -hole.y);
    }
    this.showKey(index);
    this.showStrings();
  },

  // A tuner's key beside its hole, sideways toward its own edge, turned
  // by its angle.
  showKey(index) {
    const hole = this.layout.holes[index];
    const { shaft, key } = this.keys[index];
    const [x, y] = this.alongKey(hole, TUNER_KEY_REACH);
    for (const [name, value] of [["x1", hole.x], ["y1", -hole.y], ["x2", x], ["y2", -y]]) shaft.setAttribute(name, value);
    key.setAttribute("cx", x);
    key.setAttribute("cy", -y);
    // Its length along the shaft (the SVG's Y runs down).
    key.setAttribute("transform", `rotate(${-this.sign(hole.side) * hole.key} ${x} ${-y})`);
  },

  // The point `reach` out from a hole along its tuner's key: straight
  // out toward its own edge, turned hole.key degrees toward the tip.
  alongKey(hole, reach) {
    const turn = (hole.key * Math.PI) / 180;
    return [hole.x - reach * Math.sin(turn), hole.y + this.sign(hole.side) * reach * Math.cos(turn)];
  },

  // Drag a tuner's key round its post to turn it (as tuner_key_angles
  // takes it); a picked one turns with the arrow keys.
  startKeyTurn(event, index, node) {
    event.preventDefault();
    node.classList.add("dragging");
    pickHandle(this, () => this.keys?.[index]?.key, (dx, dy) => this.nudgeKey(index, dx, dy));
    const move = (moveEvent) => showReadout(moveEvent, this.turnKey(index, this.toModel(moveEvent)));
    const end = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", end);
      window.removeEventListener("pointercancel", end);
      node.classList.remove("dragging");
      this.commitKeys();
      this.draw();
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", end);
    window.addEventListener("pointercancel", end);
  },

  // A picked key turned by the arrow keys, as if its end were dragged by
  // (dx, dy).
  nudgeKey(index, dx, dy) {
    const [x, y] = this.alongKey(this.layout.holes[index], TUNER_KEY_REACH);
    const text = this.turnKey(index, [x + dx, y + dy]);
    this.commitKeys();
    this.draw();
    return text;
  },

  // A key turned toward the point (x, y), in whole degrees, at most 90
  // from straight out either way; what the readout says of it.
  turnKey(index, [x, y]) {
    const hole = this.layout.holes[index];
    const degrees = (Math.atan2(hole.x - x, (y - hole.y) * this.sign(hole.side)) * 180) / Math.PI;
    hole.key = Math.min(Math.max(Math.round(degrees), -90), 90);
    this.showKey(index);
    if (hole.key === 0) return "Straight out";
    return `${Math.abs(hole.key)}° toward the ${hole.key > 0 ? "tip" : "nut"}`;
  },

  // Every key's angle as tuner_key_angles takes it, in the layout's
  // order; none while all point straight out.
  commitKeys() {
    const angles = this.layout.holes.map((hole) => hole.key);
    bodyEditor.setField(this.inputs().keys, angles.some((angle) => angle !== 0) ? angles : []);
  },

  // Where a string's line, bridge to nut, runs on past the nut: its Y at X.
  stringY({ nut: [nx, ny], bridge: [bx, by] }, x) {
    return ny + ((by - ny) * (x - nx)) / (bx - nx);
  },

  // Each string on to its tuner's post, where the hole is now: to the
  // post's side toward the middle, where it comes off it.
  showStrings() {
    for (const { line, fixed, tuner } of this.strings) {
      const hole = tuner === null ? null : this.layout.holes[tuner];
      const post = hole && [hole.x, hole.y - this.sign(hole.side) * this.layout.post_radius];
      const points = post ? [...fixed, post] : fixed;
      line.setAttribute("points", points.map(([x, y]) => `${x},${-y}`).join(" "));
    }
  },

  // Each string's tuner hole moved across the neck, its distance from the
  // nut kept, just far enough for the string to run on straight past the
  // nut to its post: the post standing on the string's line, half its
  // width outboard (as Python's row styles place them). Taken from the nut
  // outward, a hole that then crowds one already placed moves on along
  // its string's line (so it stays straight) until hole_clearance of wood
  // is left between them; the headstock is then widened (or lengthened)
  // wherever a hole came too near its edge.
  straightenStrings() {
    if (!this.layout) return;
    const { holes, hole_clearance: clearance, post_radius: post } = this.layout;
    const onLine = (string, hole, distance) => {
      hole.x = -distance;
      hole.y = this.stringY(string, hole.x) + this.sign(hole.side) * post;
    };
    const strings = this.layout.strings.filter((string) => string.tuner !== null);
    strings.sort((a, b) => holes[b.tuner].x - holes[a.tuner].x);
    const placed = [];
    for (const string of strings) {
      const hole = holes[string.tuner];
      onLine(string, hole, -hole.x);
      for (let step = 0; step < 20; step++) {
        const crowded = placed.find((other) => Math.hypot(hole.x - other.x, hole.y - other.y) < hole.r + other.r + clearance);
        if (!crowded) break;
        const gap = hole.r + crowded.r + clearance + 0.1;
        onLine(string, hole, -crowded.x + Math.sqrt(Math.max(gap * gap - (hole.y - crowded.y) ** 2, 0)));
      }
      placed.push(hole);
    }
    this.makeRoom();
    this.commit();
    this.commitHoles();
    this.draw();
  },

  // The edges moved out wherever a hole is nearer one than
  // min_edge_distance, measured as check measures it (across the neck at
  // the hole, along it to the tip). The edge is lifted in a smooth swell
  // round the hole, its handles raised by the shortfall fading to nothing
  // a keep-out circle's width (twice min_edge_distance) away, so it keeps
  // its shape (a handle added on it at the hole where none is that near);
  // the tip corners stay, a pointed tip pointed, and the tip moves on for
  // a hole too near it. The edges bent for one hole can come nearer
  // another, so they are gone over again until none is too near.
  makeRoom() {
    const room = this.layout.min_edge_distance + 0.1;
    const reach = 2 * this.layout.min_edge_distance;
    const swell = (offset) => (Math.abs(offset) < reach ? (1 + Math.cos((Math.PI * offset) / reach)) / 2 : 0);
    for (let round = 0; round < 30; round++) {
      let moved = false;
      for (const side of ["bass", "treble"]) {
        const edge = this.edges[side];
        const lifts = new Map();
        for (const hole of this.layout.holes) {
          const distance = -hole.x;
          const short = hole.y / this.sign(side) + room - this.curve(side)(distance);
          if (short <= 0.01) continue;
          const handles = edge.slice(0, -1);
          if (!handles.some(([d]) => Math.abs(d - distance) < reach)) {
            const after = edge.findIndex(([d]) => d > distance);
            if (after < 0) continue;
            edge.splice(after, 0, [Math.round(distance * 10) / 10, Math.round(this.curve(side)(distance) * 10) / 10]);
          }
          edge.slice(0, -1).forEach((point, index) => {
            lifts.set(index, Math.max(lifts.get(index) ?? 0, short * swell(point[0] - distance)));
          });
          moved = true;
        }
        for (const [index, lift] of lifts) {
          const [d, h] = edge[index];
          if (lift > 0) edge[index] = movedPoint(edge[index], [d, Math.ceil((h + lift) * 10) / 10]);
        }
      }
      for (const hole of this.layout.holes) {
        const short = room - this.tipClearance(hole.x, hole.y);
        if (short <= 0.01) continue;
        for (const edge of Object.values(this.edges)) {
          const last = edge[edge.length - 1];
          edge[edge.length - 1] = movedPoint(last, [Math.ceil((last[0] + short) * 10) / 10, last[1]]);
        }
        moved = true;
      }
      if (!moved) return;
    }
  },

  // Drag a tuner hole along its edge, kept as far in from it as it was
  // (but never nearer than min_edge_distance, so one too close goes in to
  // it), so the tuner's key stays out past the edge; Shift-drag puts it
  // anywhere across. Along the neck it stays between its side's
  // neighbours (each side's holes run from the nut to the tip).
  startHoleDrag(event, index, node) {
    event.preventDefault();
    node.classList.add("dragging");
    pickHandle(this, () => this.holeNodes?.[index]?.node, (dx, dy) => this.nudgeHole(index, dx, dy));
    const hole = this.layout.holes[index];
    const same = this.layout.holes.filter((other) => other.side === hole.side);
    const at = same.indexOf(hole);
    const nearer = at > 0 ? -same[at - 1].x + 1 : 1;
    const further = at < same.length - 1 ? -same[at + 1].x - 1 : Infinity;
    const sign = this.sign(hole.side);
    const edge = this.curve(hole.side);
    const inset = Math.max(edge(-hole.x) - hole.y / sign, this.layout.min_edge_distance);
    const move = (moveEvent) => {
      const [x, y] = this.toModel(moveEvent);
      const distance = Math.min(Math.max(-x, nearer), further);
      hole.x = -distance;
      hole.y = moveEvent.shiftKey ? y : sign * (edge(distance) - inset);
      this.showHole(index);
      this.check();
      const fromEdge = edge(distance) - hole.y / sign;
      showReadout(moveEvent, `${distance.toFixed(1)} mm from the nut · ${fromEdge.toFixed(1)} mm from the edge`);
    };
    const end = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", end);
      window.removeEventListener("pointercancel", end);
      node.classList.remove("dragging");
      this.commitHoles();
      this.draw();
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", end);
    window.addEventListener("pointercancel", end);
  },

  // A picked edge handle moved by the arrow keys, its holes along with
  // it: committed as a drag.
  nudgeEdge(side, index, dx, dy) {
    const [d, h] = this.edges[side][index];
    this.dragPointed = index === this.edges[side].length - 1 && this.pointed();
    const insets = this.holeInsets();
    this.place(side, index, [-d + dx, this.sign(side) * h + dy]);
    this.followEdges(insets);
    this.commit();
    if (this.holesMoved(insets)) this.commitHoles();
    this.draw();
    const [nd, nh] = this.edges[side][index];
    return `${nd.toFixed(1)} mm from the nut · ${nh.toFixed(1)} mm from the centreline`;
  },

  // A picked tuner hole moved by the arrow keys: along the neck it keeps
  // its distance from its edge, as dragged; across, it moves off it or
  // nearer. Along the neck it stays between its side's neighbours.
  nudgeHole(index, dx, dy) {
    const hole = this.layout.holes[index];
    const same = this.layout.holes.filter((other) => other.side === hole.side);
    const at = same.indexOf(hole);
    const nearer = at > 0 ? -same[at - 1].x + 1 : 1;
    const further = at < same.length - 1 ? -same[at + 1].x - 1 : Infinity;
    const sign = this.sign(hole.side);
    const edge = this.curve(hole.side);
    const inset = edge(-hole.x) - hole.y / sign;
    const distance = Math.min(Math.max(-hole.x - dx, nearer), further);
    hole.x = -distance;
    hole.y = sign * (edge(distance) - inset) + dy;
    this.commitHoles();
    this.draw();
    return `${distance.toFixed(1)} mm from the nut · ${(edge(distance) - hole.y / sign).toFixed(1)} mm from the edge`;
  },

  // Every hole's place as tuner_hole_points takes it: (distance from the
  // nut, offset toward its own side), in the layout's order.
  commitHoles() {
    const round = (value) => Math.round(value * 10) / 10;
    bodyEditor.setField(this.inputs().holes, this.layout.holes.map(
      (hole) => [round(-hole.x), round(hole.y / this.sign(hole.side))]
    ));
  },

  // The edge's span nearest a Shift-click made straight (both its ends
  // sharp corners), or curved again; the span from the nut stays curved,
  // the nut's own point not drawn.
  straightenEdge(event, side) {
    const distance = -this.toModel(event)[0];
    const edge = this.edges[side];
    const index = edge.findIndex(([d]) => d > distance);
    if (index < 1) return;
    const straightened = toggledSpan(edge, index - 1);
    edge[index - 1] = straightened[index - 1];
    edge[index] = straightened[index];
    this.commit();
    this.draw();
  },

  addPoint(event, side) {
    const [x, y] = this.toModel(event);
    const distance = Math.round(-x * 10) / 10;
    const edge = this.edges[side];
    const index = edge.findIndex(([d]) => d > distance);
    if (index < 0 || distance <= 1 || (index > 0 && distance - edge[index - 1][0] < 1)) return;
    edge.splice(index, 0, [distance, Math.round(y * this.sign(side) * 10) / 10]);
    this.commit();
    this.draw();
  },

  // A tip point keeps between its neighbours across the tip.
  placeTip(index, [x, y]) {
    const [low, high] = this.tipCorners();
    const below = index > 0 ? this.tip[index - 1][1] : low;
    const above = index + 1 < this.tip.length ? this.tip[index + 1][1] : high;
    const clampedY = Math.min(Math.max(y, below + 0.5), above - 0.5);
    this.tip[index] = movedPoint(this.tip[index], [Math.round((-x - this.length()) * 10) / 10, Math.round(clampedY * 10) / 10]);
  },

  startTipDrag(event, index, handle) {
    if (event.altKey) {
      this.removeTipPoint(index);
      return;
    }
    event.preventDefault();
    handle.classList.add("dragging");
    // A press that does not move commits nothing, so a double-click lands
    // on the same handle.
    let moved = false;
    const move = (moveEvent) => {
      moved ||= stirred(event, moveEvent);
      if (!moved) return;
      this.placeTip(index, this.toModel(moveEvent));
      const tip = this.tipSamples();
      this.tipLine.setAttribute("d", this.pathData(tip));
      this.tipHit.setAttribute("d", this.pathData(tip));
      const [past, y] = this.tip[index];
      handle.setAttribute("cx", -(this.length() + past));
      handle.setAttribute("cy", -y);
      this.check();
    };
    const end = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", end);
      window.removeEventListener("pointercancel", end);
      handle.classList.remove("dragging");
      if (!moved) return;
      this.commit();
      this.draw();
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", end);
    window.addEventListener("pointercancel", end);
  },

  // The tip's span nearest a Shift-click made straight (both its ends
  // sharp: a tip point, or a tip corner by its edge's last point), or
  // curved again. A straight cut has none to straighten.
  straightenTip(event) {
    if (!this.tip.length || this.pointed()) return;
    const [x, y] = this.toModel(event);
    // The outline's samples after its first point, 16 a span.
    const span = nearestSpan(this.tipOutline().slice(1), 16, x, y);
    const nodes = toggledSpan(this.tipNodes(), span);
    const [low, high] = [-1, 1].map((ySign) => this.edges[this.sideOfY(ySign)]);
    low[low.length - 1] = nodes[0];
    high[high.length - 1] = nodes[nodes.length - 1];
    this.tip = nodes.slice(1, -1);
    this.commit();
    this.draw();
  },

  addTipPoint(event) {
    if (this.pointed()) {
      this.setStatus("A pointed tip takes no tip handles: Shift-drag a tip corner to part the corners first.", "bad");
      return;
    }
    const [x, y] = this.toModel(event);
    const [low, high] = this.tipCorners();
    if (y <= low + 0.5 || y >= high - 0.5 || this.tip.some(([, py]) => Math.abs(py - y) < 0.5)) return;
    this.tip.push([Math.round((-x - this.length()) * 10) / 10, Math.round(y * 10) / 10]);
    this.tip.sort((a, b) => a[1] - b[1]);
    this.commit();
    this.draw();
  },

  removeTipPoint(index) {
    this.tip.splice(index, 1);
    this.commit();
    this.draw();
  },

  removePoint(side, index) {
    if (index === this.edges[side].length - 1) {
      this.setStatus("The tip handle sets the length and cannot be removed.", "bad");
      return;
    }
    this.edges[side].splice(index, 1);
    this.commit();
    this.draw();
  },

  fillTemplates() {
    const select = document.getElementById("headstock-editor-template");
    // A new form (a reset, another instrument, a loaded design) has no
    // template on it.
    select.value = "";
    this.template = null;
    if (select.options.length || !schema.neck_templates) return;
    const none = document.createElement("option");
    none.value = "";
    none.textContent = "Choose a neck…";
    select.appendChild(none);
    for (const [key, template] of Object.entries(schema.neck_templates)) {
      const option = document.createElement("option");
      option.value = key;
      option.textContent = template.label;
      select.appendChild(option);
    }
  },

  // Load a neck template, as soon as one is chosen in Start from (Load
  // loads it again): its nut, headstock and truss rod values replace the
  // form's, the tuner and tip settings it does not set go back to their
  // defaults (resets), and the drawing becomes its outline (still
  // editable). Declined, Start from goes back to what it showed.
  async loadTemplate() {
    const select = document.getElementById("headstock-editor-template");
    const key = select.value;
    const template = schema.neck_templates && schema.neck_templates[key];
    if (!template) return;
    if (!(await askConfirm(
      `Load the ${template.label}? Its nut, headstock and truss rod settings replace yours.`
    ))) {
      select.value = this.template || "";
      return;
    }
    for (const [name, value] of Object.entries(template.values)) {
      const input = bodyEditor.field("prototype", name);
      if (input) setControlValue(input, value);
    }
    for (const name of template.resets || []) {
      const input = bodyEditor.field("prototype", name);
      if (input) setControlValue(input, JSON.parse(input.dataset.default));
    }
    this.template = key;
    select.value = key;
    this.sync();
  },

  // Back to the fitted outline: the edge fields are emptied, so the
  // drawing follows the fitted outline again until the next edit. It
  // works with no drawing too (one that could not be laid out), and lays
  // the headstock out afresh.
  async reset() {
    if (!(await askConfirm("Replace the drawn headstock with the fitted outline?"))) return;
    const { bass, treble, tip, holes, keys } = this.inputs();
    bodyEditor.setField(bass, []);
    bodyEditor.setField(treble, []);
    bodyEditor.setField(tip, []);
    bodyEditor.setField(holes, []);
    bodyEditor.setField(keys, []);
    this.tip = [];
    if (this.layout) {
      this.edges = structuredClone(this.layout.start_edges);
      this.draw();
    }
    this.refresh();
  },

  commit() {
    this.notice = "";
    const { bass, treble, tip } = this.inputs();
    bodyEditor.setField(bass, this.edges.bass);
    bodyEditor.setField(treble, this.edges.treble);
    bodyEditor.setField(tip, this.tip);
  },

  // Every hole must keep min_edge_distance from the edges and the tip,
  // measured across the neck at the hole and along it to the tip, as the
  // fitted outline is laid out (and as Python checks it).
  check() {
    const limit = this.layout.min_edge_distance;
    const bassCurve = this.curve("bass"), trebleCurve = this.curve("treble");
    const edgeY = (distance, ySign) => {
      const side = ySign * this.layout.bass_sign > 0 ? "bass" : "treble";
      return ySign * (side === "bass" ? bassCurve : trebleCurve)(distance);
    };
    const close = [];
    for (const hole of this.layout.holes) {
      const distance = -hole.x;
      const gap = Math.min(
        edgeY(distance, 1) - hole.y,
        hole.y - edgeY(distance, -1),
        this.tipClearance(hole.x, hole.y),
      );
      if (gap < limit - 0.5) close.push(`${hole.side} at ${distance.toFixed(0)} mm (${gap.toFixed(1)} mm)`);
    }
    // Two holes closer than their diameter and hole_clearance (as Python's
    // TunerLayout checks it).
    const holes = this.layout.holes;
    const crowded = holes.some((hole, i) => holes.slice(i + 1).some((other) =>
      Math.hypot(hole.x - other.x, hole.y - other.y) < hole.r + other.r + this.layout.hole_clearance - 0.05));
    this.size.textContent = `— ${this.reach().toFixed(0)} mm long`;
    const [low, high] = this.tipCorners();
    // Nowhere narrower than HEADSTOCK_TIP_POINT but a pointed tip's last
    // run, narrowing all the way to the point (as Python checks).
    const length = this.length(), pointed = this.pointed();
    const widths = [];
    for (let d = 0; d < length; d += 2.5) widths.push([d, bassCurve(d) + trebleCurve(d)]);
    const pinch = widths.find(([, width], i) => width < HEADSTOCK_TIP_POINT
      && !(pointed && width > 0 && widths.slice(i + 1).every(([, later]) => later <= width + 1e-9)));
    if (pinch) {
      this.setStatus(`The edges meet or cross ${pinch[0].toFixed(0)} mm from the nut: keep them apart, or bring both tip corners together for a pointed tip.`, "bad");
    } else if (this.tip.some(([, y]) => y <= low || y >= high)) {
      this.setStatus("A tip handle lies outside the tip's corners: move it in or remove it.", "bad");
    } else if (close.length) {
      this.setStatus(`Too close to the edge (keep ${limit} mm): ${close.join(", ")}.`, "bad");
    } else if (crowded) {
      this.setStatus(`Two tuner holes are too close: keep ${this.layout.hole_clearance} mm of wood between them.`, "bad");
    } else if (this.layout.truss_cover?.problem) {
      const problem = this.layout.truss_cover.problem;
      this.setStatus(`${problem[0].toUpperCase()}${problem.slice(1)}.`, "bad");
    } else if (this.layout.lettering?.problem) {
      this.setStatus(this.layout.lettering.problem, "bad");
    } else if (this.layout.engraving?.problem) {
      this.setStatus(this.layout.engraving.problem, "bad");
    } else {
      this.setStatus(`Every tuner hole is at least ${limit} mm from the edge.`, "ok");
    }
  },

  setStatus(text, kind) {
    showEditorStatus(this, text, kind);
  },
};

// The fret markers: the first marker's fret space, its shape edited as
// [along, across] points (inlay_points: along 0 at the fret toward the
// nut and 1 at the marker's fret, across the share of the board's
// half-width toward the bass edge), every other marker the same shape
// fitted to its own fret space (shown below it on the whole board).
// The heel's runout (heel_root_style): the neck's back near the heel seen
// from behind (webapp.heel_editor_layout), its two lines with their
// handles (backLines; smooth until one is drawn) and, under the drawing,
// the heel as it is lofted (webapp.back_view). On Design › Neck, drawn
// only while it is shown (a page shown again draws it afresh).
const heelEditor = {
  panel: document.getElementById("heel-editor"),
  svg: document.getElementById("heel-editor-svg"),
  status: document.getElementById("heel-editor-status"),
  layout: null,
  refreshTimer: null,
  viewTimer: null,
  stale: false,

  sync() {
    this.panel.classList.remove("hidden");
    this.scheduleRefresh();
  },

  scheduleRefresh() {
    clearTimeout(this.refreshTimer);
    this.refreshTimer = setTimeout(() => this.refresh(), 400);
  },

  async refresh() {
    if (!pyodide || outOfSight(this)) return;
    let payload;
    try {
      payload = collectValues();
    } catch (error) {
      this.status.textContent = error.message;
      return;
    }
    pyodide.globals.set("heel_payload_json", JSON.stringify(payload));
    const layout = await runPython(
      "import json\nfrom cncguitarwizard.webapp import heel_editor_layout\n" +
      "json.dumps(heel_editor_layout(json.loads(heel_payload_json)))"
    );
    // A design that does not build has its lines drawn as they are set
    // even so (layout.problem), to be mended.
    const problem = layout.error || layout.problem;
    this.status.textContent = problem ? `The design does not build: ${problem}` : "";
    this.status.classList.toggle("bad", Boolean(problem));
    if (layout.error) {
      for (const old of this.svg.querySelectorAll(".cover-preview")) old.remove();
      return;
    }
    this.layout = layout;
    this.draw();
    const box = document.getElementById("heel-editor-view");
    box.hidden = false;
    clearTimeout(this.viewTimer);
    this.viewTimer = setTimeout(() => drawBackView(this, box, "heel"), 400);
  },

  element(name, attributes, parent) {
    return bodyEditor.element.call(this, name, attributes, parent);
  },

  toModel(event) {
    return bodyEditor.toModel.call(this, event);
  },

  pathData(points) {
    return points.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(2)},${(-y).toFixed(2)}`).join(" ");
  },

  // Start over: the heel back to its smooth runout, its lines where
  // drawing them starts.
  async reset() {
    if (!(await askConfirm("Put the heel back to its smooth runout? (Undo takes it back.)"))) return;
    resetJoint("heel_root_style", ["heel_root_flat_points", "heel_root_neck_points"]);
  },

  draw() {
    const layout = this.layout;
    const xs = layout.outline.map((p) => p[0]), ys = layout.outline.map((p) => p[1]);
    const margin = 8;
    const minX = Math.min(...xs) - margin, maxX = Math.max(...xs) + margin;
    const minY = Math.min(...ys) - margin, maxY = Math.max(...ys) + margin;
    bodyEditor.begin.call(this, false, minX, minY, maxX, maxY);
    const grid = this.element("g", { stroke: "#eee6d8", "stroke-width": 0.3 });
    for (let x = Math.ceil(minX / 10) * 10; x <= maxX; x += 10) this.element("line", { x1: x, y1: -maxY, x2: x, y2: -minY }, grid);
    for (let y = Math.ceil(minY / 10) * 10; y <= maxY; y += 10) this.element("line", { x1: minX, y1: -y, x2: maxX, y2: -y }, grid);
    this.element("path", { class: "heel-back", d: this.pathData(layout.outline) + " Z" });
    // The 12th fret and where the block's flat begins: the lines lie
    // between them.
    for (const [x, label] of [[layout.twelfth, "12th fret"], [layout.block, "heel block"]]) {
      if (x < minX) continue;
      this.element("line", { class: "heel-mark", x1: x, y1: -maxY, x2: x, y2: -minY });
      this.element("text", { class: "heel-label", x: x + 1, y: -maxY + 4 }).textContent = label;
    }
    // Which side is which: the two may be drawn differently.
    const treble = layout.heel.treble;
    for (const [sign, label] of [[treble, "treble side"], [-treble, "bass side"]]) {
      const y = sign > 0 ? maxY - 3 : minY + 1;
      this.element("text", { class: "heel-label", x: minX + 2, y: -y }).textContent = label;
    }
    backLines.draw.call(this, "heel", {
      flat: "Where the heel's flat block begins: the heel's rounding, its shape",
      neck: "Where the neck's own profile begins: how far the rounding runs onto the neck",
    }, ["flat"]);
    document.getElementById("heel-editor-alike").hidden =
      !Object.values(layout.heel.lines).some((line) => line.whole);
  },
};
// An editor out of sight (another page in front, in the app layout) is
// not worked out again at every change, which on a phone took seconds of
// Python each: it is marked stale and drawn when it is shown again
// (showPage fires a resize).
function outOfSight(editor) {
  editor.stale = !editor.panel.offsetParent;
  return editor.stale;
}
window.addEventListener("resize", () => {
  for (const editor of [bodyEditor, headstockEditor, heelEditor, inlayEditor, quickModel]) {
    if (editor.stale) editor.scheduleRefresh();
  }
});
document.getElementById("heel-editor-reset").addEventListener("click", () => heelEditor.reset());
document.getElementById("heel-editor-alike").addEventListener("click", () => backLines.sidesAlike.call(heelEditor, "heel"));

// A drawn joint (the heel's, the headstock's root) back to smooth, its
// lines where drawing them starts.
function resetJoint(styleField, lineFields) {
  const setting = (name) => form.querySelector(`[data-set='prototype'][data-name='${name}']`);
  for (const name of lineFields) setControlValue(setting(name), []);
  setControlValue(setting(styleField), "smooth");
  syncMirrors();
}

const inlayEditor = {
  panel: document.getElementById("inlay-editor"),
  markerChoices: document.getElementById("inlay-editor-choices"),
  svg: document.getElementById("inlay-editor-svg"),
  boardSvg: document.getElementById("inlay-editor-board"),
  status: document.getElementById("inlay-editor-status"),
  size: document.getElementById("inlay-editor-size"),
  layout: null,
  points: [],
  refreshTimer: null,
  request: 0,

  async refresh() {
    if (!pyodide || outOfSight(this)) return;
    let payload;
    try {
      payload = collectValues();
    } catch (error) {
      this.setStatus(`Cannot lay the markers out: ${error.message}`, "bad");
      return;
    }
    // Only the latest request is drawn: one overtaken by a newer form (a
    // design loaded meanwhile) is dropped.
    const request = ++this.request;
    let layout;
    try {
      pyodide.globals.set("payload_json", JSON.stringify(payload));
      layout = await runPython(
        "import json\nfrom cncguitarwizard.webapp import inlay_editor_layout\n" +
        "json.dumps(inlay_editor_layout(json.loads(payload_json)))"
      );
    } catch (error) {
      if (request === this.request) this.setStatus(`Cannot lay the markers out: ${error.message}`, "bad");
      return;
    }
    if (request !== this.request) return;
    if (layout.error) {
      this.setStatus(layout.error, "bad");
      return;
    }
    // A drawing that fails says why, rather than leaving the panes blank.
    try {
      this.layout = layout;
      this.points = layout.points.map((p) => [...p]);
      this.draw();
      this.showChoices();
    } catch (error) {
      this.setStatus(`Cannot draw the markers: ${error.message}`, "bad");
    }
  },

  // With the runes, Viking or mixed style, a choice for every marker
  // fret: a rune (named with its glyph and what it stands for), a Viking
  // symbol, or any marker. A change writes them all, in the layout's
  // order (the 1st fret added with inlay_first_fret last), to the setting
  // that holds them (inlay_runes, inlay_vikings, inlay_mixed).
  // With mixed, each fret's marker can be saved as a template and a
  // drawing imported for it (markerFiles): one more marker to choose,
  // imported_1, imported_2..., which Random keeps on the board.
  showChoices() {
    const choices = this.layout.choices;
    this.markerChoices.hidden = !choices;
    this.markerChoices.replaceChildren();
    if (!choices) return;
    const imported = Array.from({ length: choices.imported || 0 }, (_, index) => ({
      name: `imported_${index + 1}`, label: `Imported ${index + 1}`, group: "Imported",
    }));
    const options = [...schema.inlay_choices[choices.setting], ...imported];
    // A change here (an import's notice let go of).
    const write = (names) => {
      this.notice = "";
      setControlValue(form.querySelector(`[data-set="prototype"][data-name="${choices.setting}"]`), names);
    };
    const shuffled = (list) => {
      const items = [...list];
      for (let i = items.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [items[i], items[j]] = [items[j], items[i]];
      }
      return items;
    };
    // One for every fret at random, no two the same while there are
    // enough to choose from, every imported marker kept at a fret of its
    // own: kept in the setting, so Undo takes it back.
    const random = document.createElement("button");
    random.type = "button";
    random.className = "secondary";
    random.textContent = "Random";
    random.title = imported.length
      ? "Every imported marker at a fret of its own at random, the other frets one marker each at random (Undo takes it back)"
      : "One for every marker fret at random, no two the same while there are enough (Undo takes it back)";
    random.addEventListener("click", () => {
      const count = choices.frets.length;
      const kept = shuffled(imported.map(({ name }) => name)).slice(0, count);
      const names = shuffled(schema.inlay_choices[choices.setting].map(({ name }) => name));
      const rest = Array.from({ length: count - kept.length }, (_, index) => names[index % names.length]);
      write(shuffled([...kept, ...rest]));
    });
    this.markerChoices.appendChild(random);
    const rows = [];
    const selects = choices.frets.map(({ fret, name }) => {
      const row = document.createElement("div");
      row.className = "marker-choice";
      const label = document.createElement("label");
      label.textContent = `Fret ${fret}`;
      const select = document.createElement("select");
      const groups = new Map();
      for (const option of options) {
        // The mixed style's choices under their group's heading.
        let parent = select;
        if (option.group) {
          if (!groups.has(option.group)) {
            const group = document.createElement("optgroup");
            group.label = option.group;
            select.appendChild(group);
            groups.set(option.group, group);
          }
          parent = groups.get(option.group);
        }
        const element = document.createElement("option");
        element.value = option.name;
        element.textContent = option.label;
        parent.appendChild(element);
      }
      select.value = name;
      select.title = `The marker at fret ${fret}`;
      label.appendChild(select);
      row.appendChild(label);
      if (choices.setting === "inlay_mixed") row.appendChild(this.markerFiles(fret));
      rows[fret] = row;
      return select;
    });
    // Shown nut first.
    rows.forEach((row) => this.markerChoices.appendChild(row));
    for (const select of selects) {
      select.addEventListener("change", () => write(selects.map((each) => each.value)));
    }
  },

  // A fret's marker saved as an SVG or DXF template to draw on in another
  // program, and a drawing read back as that fret's own marker.
  markerFiles(fret) {
    const bar = document.createElement("div");
    bar.className = "marker-file";
    const button = (text, title, action) => {
      const element = document.createElement("button");
      element.type = "button";
      element.className = "secondary";
      element.textContent = text;
      element.title = title;
      element.addEventListener("click", action);
      bar.appendChild(element);
    };
    for (const kind of ["svg", "dxf"]) {
      button(kind.toUpperCase(),
        `Save fret ${fret}'s marker as ${kind === "svg" ? "an SVG" : "a DXF"} template, 1:1 in millimetres, to draw on in another program`,
        () => this.exportMarker(fret, kind));
    }
    button("Import",
      `Read fret ${fret}'s marker back from an SVG or DXF drawing: its closed shapes, one inside another the wood left standing in it`,
      () => {
        const input = document.createElement("input");
        input.type = "file";
        input.accept = ".svg,.dxf,image/svg+xml";
        input.addEventListener("change", () => {
          if (input.files[0]) this.importMarker(fret, input.files[0]);
        });
        input.click();
      });
    return bar;
  },

  async exportMarker(fret, kind) {
    if (!pyodide) return;
    let payload;
    try {
      payload = collectValues();
    } catch (error) {
      this.setStatus(`Cannot export fret ${fret}'s marker: ${error.message}`, "bad");
      return;
    }
    pyodide.globals.set("payload_json", JSON.stringify(payload));
    pyodide.globals.set("marker_fret", fret);
    pyodide.globals.set("marker_kind", kind);
    const result = await runPython(
      "import json\nfrom cncguitarwizard.webapp import marker_template\n" +
      "json.dumps(marker_template(json.loads(payload_json), marker_fret, marker_kind))"
    );
    if (result.error) {
      this.setStatus(`Cannot export fret ${fret}'s marker: ${result.error}`, "bad");
      return;
    }
    const name = saveTemplate(result[kind], `fret-${fret}-marker`, kind);
    this.setStatus(`Saved ${name}: draw the marker as closed shapes in the Outline layer, keep the red marks, then Import on fret ${fret}.`, "ok");
  },

  // The imported marker set at its fret, the mixed style's markers and
  // the imported ones written as one change to undo.
  async importMarker(fret, file) {
    if (!pyodide) return;
    let payload;
    try {
      payload = collectValues();
    } catch (error) {
      this.setStatus(`Cannot import ${file.name}: ${error.message}`, "bad");
      return;
    }
    pyodide.globals.set("payload_json", JSON.stringify(payload));
    pyodide.globals.set("marker_fret", fret);
    pyodide.globals.set("marker_svg", await file.text());
    const result = await runPython(
      "import json\nfrom cncguitarwizard.webapp import import_marker\n" +
      "json.dumps(import_marker(json.loads(payload_json), marker_fret, marker_svg))"
    );
    if (result.error) {
      this.setStatus(`Cannot import ${file.name}: ${result.error}`, "bad");
      return;
    }
    for (const [name, value] of Object.entries(result.values)) {
      setControlValue(form.querySelector(`[data-set="prototype"][data-name="${name}"]`), value);
    }
    syncMirrors();
    this.notice = result.message;
    this.refresh();
  },

  scheduleRefresh() {
    clearTimeout(this.refreshTimer);
    this.refreshTimer = setTimeout(() => this.refresh(), 400);
  },

  setStatus(text, kind) {
    showEditorStatus(this, text, kind);
  },

  element(name, attributes, parent) {
    return bodyEditor.element.call(this, name, attributes, parent);
  },

  begin(mirrored, minX, minY, maxX, maxY) {
    return bodyEditor.begin.call(this, mirrored, minX, minY, maxX, maxY);
  },

  pathData(points) {
    return bodyEditor.pathData(points);
  },

  toModel(event) {
    return bodyEditor.toModel.call(this, event);
  },

  // The board's half-width at a distance from the nut (its straight taper).
  half(x) {
    const layout = this.layout;
    return layout.nut_half + (layout.final_half - layout.nut_half) * x / layout.final_position;
  },

  // An [along, across] point in mm on the board (as built right-handed:
  // the bass edge at -Y), and back.
  toBoard([along, across]) {
    const { front, back, bass_sign: bass } = this.layout;
    const x = front + along * (back - front);
    return [x, bass * across * this.half(x)];
  },

  fromBoard([x, y]) {
    const { front, back, bass_sign: bass } = this.layout;
    return [(x - front) / (back - front), bass * y / this.half(x)];
  },

  draw() {
    const layout = this.layout;
    const { front, back } = layout;
    const pad = 6;
    const top = this.half(back) + 3;
    this.begin(layout.mirrored, front - pad, -top, back + pad, top);
    const grid = this.element("g", { stroke: "#eee6d8", "stroke-width": 0.15 });
    for (let x = Math.ceil((front - pad) / 5) * 5; x <= back + pad; x += 5) {
      this.element("line", { x1: x, y1: -top, x2: x, y2: top }, grid);
    }
    for (let y = -Math.floor(top / 5) * 5; y <= top; y += 5) {
      this.element("line", { x1: front - pad, y1: -y, x2: back + pad, y2: -y }, grid);
    }
    // The board between its edges, the two frets and the centreline.
    const x0 = front - pad, x1 = back + pad;
    this.element("path", {
      d: this.pathData([[x0, -this.half(x0)], [x1, -this.half(x1)], [x1, this.half(x1)], [x0, this.half(x0)]]),
      fill: "#5b3a24", "fill-opacity": 0.85, stroke: "none",
    });
    for (const x of [front, back]) {
      this.element("line", { x1: x, y1: -this.half(x), x2: x, y2: this.half(x), stroke: "#c9c9c9", "stroke-width": 0.6 });
    }
    this.element("line", { x1: x0, y1: 0, x2: x1, y2: 0, stroke: "#8a7a6a", "stroke-width": 0.15, "stroke-dasharray": "1,1" });
    // Inside the dashed line a corner keeps 1 mm from the frets and edges
    // in every marker's space (the shortest and the narrowest).
    const { along: [lo, hi], across } = layout.limits;
    this.element("path", {
      d: this.pathData([[lo, -across], [hi, -across], [hi, across], [lo, across]].map((p) => this.toBoard(p))),
      fill: "none", stroke: "#e8c27a", "stroke-width": 0.2, "stroke-dasharray": "0.8,0.6",
    });
    // Straight between the corners, curving through a round one (drawn
    // in the marker's own frame, as Python's InlayLayout draws it).
    const outline = drawnPolygon(this.points).map((p) => this.toBoard(p));
    const shape = this.points.map((p) => this.toBoard(p));
    this.shapePath = this.element("path", {
      d: this.pathData(outline), fill: "#f4efe2", stroke: "#1f6fb2", "stroke-width": 0.3, "stroke-linejoin": "round",
    });
    const hit = this.element("path", { class: "inlay-hit", d: this.pathData(outline) });
    hit.addEventListener("click", (event) => {
      if (event.shiftKey) {
        const [x, y] = this.toModel(event);
        this.points = toggledRoundSpan(this.points, nearestSide(shape, x, y));
        this.commit();
        return;
      }
      this.addPoint(event);
    });
    this.element("title", {}, hit).textContent = "Click a side to add a corner, Shift-click it to make it curved (or straight again)";
    this.handles = shape.map(([x, y], index) => {
      const round = isRound(this.points[index]);
      const handle = this.element("circle", { class: round ? "inlay-handle round" : "inlay-handle", cx: x, cy: -y, r: shape.length > 12 ? 0.55 : 0.9 });
      this.element("title", {}, handle).textContent =
        "Marker corner — drag to shape it, double-click to curve the outline through it (or make it a corner again), Alt-click or right-click to remove it";
      handle.addEventListener("pointerdown", (event) => {
        if (event.altKey) { this.removePoint(index); return; }
        this.startDrag(event, index, handle);
      });
      handle.addEventListener("dblclick", (event) => {
        event.preventDefault();
        this.points[index] = toggledRound(this.points[index]);
        this.commit();
      });
      handle.addEventListener("contextmenu", (event) => { event.preventDefault(); this.removePoint(index); });
      return handle;
    });
    this.drawBoard();
    this.size.textContent = `— fret ${layout.fret}, ${(back - front).toFixed(1)} mm between frets`;
    if (layout.problem) this.setStatus(layout.problem, "bad");
    else this.setStatus(layout.custom ? "Every marker is this shape, fitted to its fret." : "This style's marker: drag a corner to draw your own.", "ok");
  },

  // The whole board, nut to last fret, with every marker as it is cut.
  drawBoard() {
    const layout = this.layout;
    const svg = this.boardSvg;
    svg.innerHTML = "";
    const end = layout.final_position, top = layout.final_half + 2;
    const flip = layout.mirrored ? " scale(1,-1)" : "";
    svg.setAttribute("viewBox", `-4 ${-top} ${end + 8} ${2 * top}`);
    const root = document.createElementNS(SVG_NS, "g");
    root.setAttribute("transform", flip.trim());
    svg.appendChild(root);
    const add = (name, attributes) => {
      const node = document.createElementNS(SVG_NS, name);
      for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
      root.appendChild(node);
    };
    add("path", { d: this.pathData([[0, -layout.nut_half], [end, -layout.final_half], [end, layout.final_half], [0, layout.nut_half]]), fill: "#5b3a24", stroke: "none" });
    for (const [[ax, ay], [bx, by]] of layout.frets) {
      add("line", { x1: ax, y1: -ay, x2: bx, y2: -by, stroke: "#c9c9c9", "stroke-width": 0.5 });
    }
    for (const marker of layout.markers) {
      add("path", { d: this.pathData(marker), fill: "#f4efe2", stroke: "none" });
    }
    // The wood left standing inside a marker (an ankh's loop, a bullet
    // hole, a yin and yang's dark half).
    for (const hole of layout.holes ?? []) {
      add("path", { d: this.pathData(hole), fill: "#5b3a24", stroke: "none" });
    }
  },

  startDrag(event, index, handle) {
    event.preventDefault();
    event.stopPropagation();
    if (index >= this.points.length) return;
    handle.classList.add("dragging");
    // A press that does not move commits nothing, so a double-click lands.
    let moved = false;
    const move = (moveEvent) => {
      moved ||= stirred(event, moveEvent);
      if (!moved) return;
      this.points[index] = movedPoint(this.points[index], this.kept(this.fromBoard(this.toModel(moveEvent))));
      const [x, y] = this.toBoard(this.points[index]);
      handle.setAttribute("cx", x);
      handle.setAttribute("cy", -y);
      this.shapePath.setAttribute("d", this.pathData(drawnPolygon(this.points).map((p) => this.toBoard(p))));
    };
    const end = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", end);
      window.removeEventListener("pointercancel", end);
      handle.classList.remove("dragging");
      if (moved) this.commit();
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", end);
    window.addEventListener("pointercancel", end);
  },

  // A corner held inside the limits, where it fits every marker.
  kept([along, across]) {
    const { along: [lo, hi], across: limit } = this.layout.limits;
    return [Math.min(hi, Math.max(lo, along)), Math.min(limit, Math.max(-limit, across))];
  },

  // A click on a side adds a corner on the nearest side.
  addPoint(event) {
    const [x, y] = this.kept(this.fromBoard(this.toModel(event)));
    this.points.splice(nearestSide(this.points, x, y) + 1, 0, [x, y]);
    this.commit();
  },

  removePoint(index) {
    if (index >= this.points.length) return;
    if (this.points.length <= 3) {
      this.setStatus("A marker needs at least three corners.", "bad");
      return;
    }
    this.points.splice(index, 1);
    this.commit();
  },

  // Write the drawn shape (a drawn style from now on, its round corners
  // marked) and lay it out again.
  commit() {
    this.notice = "";
    const points = this.points.map((point) => movedPoint(point, [
      Math.round(point[0] * 10000) / 10000, Math.round(point[1] * 10000) / 10000,
    ]));
    setControlValue(form.querySelector('[data-set="prototype"][data-name="inlay_points"]'), points);
    const style = form.querySelector('[data-set="prototype"][data-name="inlay_style"]');
    if (style && style.value !== "custom") setControlValue(style, "custom");
    syncMirrors();
    this.refresh();
  },

  // Back to the block a drawn marker starts as.
  reset() {
    this.notice = "";
    setControlValue(form.querySelector('[data-set="prototype"][data-name="inlay_points"]'), []);
    this.refresh();
  },

  // Start from: every marker style but a drawn one, by its form label.
  fillTemplates() {
    const select = document.getElementById("inlay-editor-template");
    select.value = "";
    this.template = null;
    const field = schema && schema.prototype.flatMap((group) => group.fields)
      .find((candidate) => candidate.name === "inlay_style");
    if (select.options.length || !field) return;
    const none = document.createElement("option");
    none.value = "";
    none.textContent = "Choose a marker…";
    select.appendChild(none);
    for (const style of field.options.filter((option) => option !== "custom")) {
      const option = document.createElement("option");
      option.value = style;
      option.textContent = field.labels?.[style] ?? style;
      select.appendChild(option);
    }
  },

  // Load a style's marker, as soon as one is chosen in Start from (Load
  // loads it again): the style is set and a drawn marker let go of, so the
  // editor shows the style's own, to draw on from there. Declined (over a
  // drawn marker), Start from goes back to what it showed.
  async loadTemplate() {
    const select = document.getElementById("inlay-editor-template");
    const style = select.value;
    if (!style) return;
    const styleInput = form.querySelector('[data-set="prototype"][data-name="inlay_style"]');
    const pointsInput = form.querySelector('[data-set="prototype"][data-name="inlay_points"]');
    const label = select.selectedOptions[0].textContent;
    if (styleInput.value === "custom" && !(await askConfirm(
      `Start from the ${label} marker? It replaces the marker you drew.`
    ))) {
      select.value = this.template || "";
      return;
    }
    this.notice = "";
    setControlValue(pointsInput, []);
    setControlValue(styleInput, style);
    this.template = style;
    select.value = style;
    syncMirrors();
    this.refresh();
  },
};

document.getElementById("inlay-editor-reset").addEventListener("click", () => inlayEditor.reset());
for (const editor of [bodyEditor, headstockEditor, inlayEditor]) enableZoom(editor);
document.getElementById("inlay-editor-load").addEventListener("click", () => inlayEditor.loadTemplate());
document.getElementById("inlay-editor-template").addEventListener("change", () => inlayEditor.loadTemplate());
form.addEventListener("change", (event) => {
  if (event.target.dataset.name !== "inlay_points") inlayEditor.scheduleRefresh();
});

// ---- The quick 3D model ----------------------------------------------------
// The design's own surfaces as triangle meshes (webapp.quick_model), made
// in a worker of their own (quick_worker.js: Pyodide with the wheel, no
// CAD kernel) so the page keeps answering, and turned in a three.js view
// (quick3d.js) — in a second or two where the build's exact model takes
// minutes. Drawn when opened and again a moment after each change while
// open and in sight (out of sight it is only marked stale, as an editor).
// The hardware is in detail sets of its own, each ticked or not (the
// checkboxes; the application like UI's Preview menu ticks them too), as
// last ticked in this browser.
const QUICK_DETAILS = "cncguitarwizard.quickModelDetails";
const quickModel = {
  panel: document.getElementById("quick-model-view"),
  details: document.getElementById("quick-model"),
  status: document.getElementById("quick-model-status"),
  worker: null,
  viewer: null,
  busy: false,
  pending: false,
  stale: true,
  timer: null,
  request: 0,

  scheduleRefresh() {
    clearTimeout(this.timer);
    this.timer = setTimeout(() => this.refresh(), 600);
  },

  // The detail sets ticked.
  detailSets() {
    return [...document.querySelectorAll('input[name="quick-model-detail"]:checked')].map((box) => box.value);
  },

  async refresh() {
    if (!pyodide || !this.details.open || outOfSight(this)) return;
    // The page still starting (its design not yet put back): later.
    if (!autosaveReady || !wheelHref) {
      this.scheduleRefresh();
      return;
    }
    if (this.busy) {
      this.pending = true;
      return;
    }
    let payload;
    try {
      payload = collectValues();
    } catch (error) {
      this.status.textContent = error.message;
      return;
    }
    const version = encodeURIComponent((window.CNCGW_MANIFEST || {}).build || "");
    this.busy = true;
    this.details.classList.add("busy");
    const started = performance.now();
    this.status.textContent = this.viewer
      ? "Drawing the change…"
      : "Drawing the 3D model (the first time loads Python and three.js, half a minute or so)…";
    try {
      this.viewer ??= (await import(`./quick3d.js?v=${version}`)).createViewer(this.panel);
      this.worker ??= new Worker(`quick_worker.js?v=${version}`, { type: "module" });
      const id = ++this.request;
      const parts = await new Promise((resolve, reject) => {
        this.worker.onmessage = ({ data }) => {
          if (data.id !== id) return;
          if (data.type === "done") resolve(data.parts);
          else reject(new Error(data.text));
        };
        this.worker.onerror = (event) => reject(new Error(event.message || "the 3D model's worker stopped"));
        this.worker.postMessage({ wheel: wheelHref, payload, details: this.detailSets(), id });
      });
      this.viewer.show(parts);
      // A separate top can be hidden, to see the routes under it.
      const topLabel = document.getElementById("quick-model-top-label");
      topLabel.hidden = !parts.some((part) => part.name === "Top");
      this.viewer.setVisible("Top", document.getElementById("quick-model-top").checked);
      // A detail set ticked again comes back at once: tenths of a second.
      const seconds = (performance.now() - started) / 1000;
      this.status.textContent = `Drawn in ${seconds < 10 ? `${seconds.toFixed(1)} s` : timeSince(started)}.`;
    } catch (error) {
      this.status.textContent = `The design does not build: ${error.message}`;
    } finally {
      this.busy = false;
      this.details.classList.remove("busy");
      if (this.pending) {
        this.pending = false;
        this.scheduleRefresh();
      }
    }
  },

  saveStl() {
    if (!this.viewer) {
      this.status.textContent = "Open the 3D model first: the STL is the model drawn.";
      return;
    }
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([this.viewer.stl()], { type: "model/stl" }));
    link.download = `${fileStem(guitarName.value)}_quick.stl`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  },
};
function redrawQuickModel() {
  if (quickModel.details.open) quickModel.scheduleRefresh();
}
quickModel.details.addEventListener("toggle", redrawQuickModel);
form.addEventListener("change", redrawQuickModel);
document.addEventListener("cgw-design-changed", redrawQuickModel);
document.getElementById("quick-model-details").addEventListener("change", () => {
  try {
    localStorage.setItem(QUICK_DETAILS, quickModel.detailSets().join(" "));
  } catch {
    // No storage (a private window): the choice is only for now.
  }
  redrawQuickModel();
});
try {
  const kept = (localStorage.getItem(QUICK_DETAILS) || "").split(" ");
  for (const box of document.querySelectorAll('input[name="quick-model-detail"]')) box.checked = kept.includes(box.value);
} catch {
  // No storage: no details, as by default.
}
document.getElementById("quick-model-top").addEventListener("change", (event) => {
  // Its own switch, not a detail set: the view changes, not the model.
  event.stopPropagation();
  quickModel.viewer?.setVisible("Top", event.target.checked);
});
document.getElementById("quick-model-frame").addEventListener("click", () => quickModel.viewer?.frame());
document.getElementById("quick-model-stl").addEventListener("click", () => quickModel.saveStl());

document.getElementById("headstock-editor-reset").addEventListener("click", () => headstockEditor.reset());
document.getElementById("headstock-editor-straighten").addEventListener("click", () => headstockEditor.straightenStrings());
document.getElementById("headstock-editor-alike").addEventListener("click", () => {
  if (headstockEditor.backKind) backLines.sidesAlike.call(headstockEditor, headstockEditor.backKind);
});
document.getElementById("headstock-editor-reset-root").addEventListener("click", async () => {
  if (!(await askConfirm("Put the neck's joint with the headstock back to the smooth one? (Undo takes it back.)"))) return;
  resetJoint("headstock_root_style", ["headstock_root_flat_points", "headstock_root_neck_points"]);
});
document.getElementById("headstock-editor-load").addEventListener("click", () => headstockEditor.loadTemplate());
document.getElementById("headstock-editor-template").addEventListener("change", () => headstockEditor.loadTemplate());
// A frame style chosen draws every frame as that style's own again.
form.addEventListener("change", (event) => {
  if (event.target.dataset.name !== "body_pickup_frame") return;
  for (const position of ["neck", "middle", "bridge"]) {
    const input = bodyEditor.field("prototype", `body_${position}_frame_points`);
    if (input && input.value !== "[]") bodyEditor.setField(input, []);
  }
  bodyEditor.scheduleRefresh();
});

// A cover style chosen goes back to that style's own size (a drawn cover
// keeps the size it was drawn at).
form.addEventListener("change", (event) => {
  if (event.target.dataset.name !== "truss_rod_cover_style" || event.target.value === "custom") return;
  for (const name of ["truss_rod_cover_length", "truss_rod_cover_width"]) {
    const input = form.querySelector(`[data-set='prototype'][data-name='${name}']`);
    if (input && input.value !== "") setControlValue(input, null);
  }
  syncMirrors();
});
// A vintage truss rod (truss_rod_install "back") is a Fender's: adjusted
// at the heel with a plain nut, the standard rod, behind a flat headstock.
// For each of those, whether a value fits it and the value it is given.
// The last choice wins: choosing the vintage rod sets them, and choosing
// otherwise for one of them while it is chosen goes back to a rod routed
// from the top.
const VINTAGE_ROD = {
  truss_rod_spoke_wheel: [(value) => value === "auto" || value === "no", "auto"],
  truss_rod_profile: [(value) => value === "standard", "standard"],
  headstock_angle: [(value) => Number(value) === 0, 0],
};
// A rod laid in from the back: chosen, or a one-piece neck's, whose top is
// its playing surface (adjusted at the heel, or at the headstock as a 1970s
// bullet rod).
form.addEventListener("change", (event) => {
  const name = event.target.dataset.name;
  const field = (other) => form.querySelector(`[data-set='prototype'][data-name='${other}']`);
  const install = field("truss_rod_install");
  if (!install) return;
  const onePiece = field("fretboard_one_piece");
  const fromBack = install.value === "back" || Boolean(onePiece?.checked);
  const changed = [];
  if ((name === "truss_rod_install" || name === "fretboard_one_piece") && fromBack) {
    for (const [other, [fits, value]] of Object.entries(VINTAGE_ROD)) {
      const control = field(other);
      if (!control || fits(control.value)) continue;
      setControlValue(control, value);
      changed.push(`${fieldLabel(other)} ${value}`);
    }
  } else if (name in VINTAGE_ROD && fromBack
    && !VINTAGE_ROD[name][0](event.target.value)) {
    // The last choice wins: the rod goes back to the top, the neck to a
    // fretboard of its own.
    if (onePiece?.checked) {
      setControlValue(onePiece, false);
      changed.push(`${fieldLabel("fretboard_one_piece")} off`);
    }
    if (install.value === "back") {
      setControlValue(install, "top");
      changed.push(`${fieldLabel("truss_rod_install")} top`);
    }
  }
  if (!changed.length) return;
  syncMirrors();
  setStatus(`For the truss rod chosen: ${changed.join(", ")}`, "ok");
});
// A spoke wheel in the neck is turned at the heel: choosing it
// adjusts the rod there, and adjusting the rod at the headstock instead
// goes back to the usual wheel. The last choice wins.
form.addEventListener("change", (event) => {
  const field = (name) => form.querySelector(`[data-set='prototype'][data-name='${name}']`);
  const wheel = field("truss_rod_spoke_wheel");
  const adjustment = field("truss_rod_adjustment");
  if (!wheel || !adjustment || ![wheel, adjustment].includes(event.target)) return;
  if (!["fretboard_end", "between_frets"].includes(wheel.value) || adjustment.value === "heel") return;
  const [control, value] = event.target === wheel ? [adjustment, "heel"] : [wheel, "auto"];
  setControlValue(control, value);
  syncMirrors();
  setStatus(`For the truss rod chosen: ${fieldLabel(control.dataset.name)} ${value}`, "ok");
});
// What a change makes apply, or not, is shown or hidden at once.
form.addEventListener("change", showApplicableSettings);
// A switch turned on or off checks the settings it holds above 0 again
// (POSITIVE_WHILE_ON), in the form and in an editor's copy.
form.addEventListener("change", (event) => {
  for (const [name, switchName] of Object.entries(POSITIVE_WHILE_ON)) {
    if (event.target.dataset.name !== switchName) continue;
    const field = form.querySelector(`[data-set='prototype'][data-name='${name}']`);
    for (const control of [field, ...(mirrors.get(field) || [])]) {
      control?.classList.toggle("invalid", valueProblem(control) !== null);
    }
  }
});
form.addEventListener("change", (event) => {
  if (["headstock_outline", "headless"].includes(event.target.dataset.name)) headstockEditor.sync();
  else if (!/^headstock_(bass_edge|treble_edge|tip_points)$/.test(event.target.dataset.name || "")) headstockEditor.scheduleRefresh();
  heelEditor.scheduleRefresh();
});
// While a value is typed nothing is worked out or drawn again (a phone
// would lag at every digit): the editors follow a setting once it is
// entered, its "change" (Enter, or leaving the field; above and below).
form.addEventListener("input", (event) => {
  if (event.target.dataset.name !== "control_points") return;
  // Points typed into the JSON field, or loaded from a saved design, are
  // the editor's from now on, even before it has a layout to draw them on.
  try {
    const points = JSON.parse(event.target.value);
    if (Array.isArray(points) && points.length >= 4) {
      bodyEditor.points = points;
      if (bodyEditor.layout) bodyEditor.draw();
    }
  } catch (error) {
    // Keep the last good drawing while the text is being edited.
  }
});
form.addEventListener("change", (event) => {
  if (event.target.dataset.name === "string_count") applyStringLimits();
  // Controls mounted in the pickguard bring it with them; a
  // Stratocaster's from the back need none, and their jack goes in the
  // edge, bored into their cavity (an oval plate's is a top's).
  if (event.target.dataset.name === "body_controls" && event.target.value === "pickguard") {
    const guard = form.querySelector('[data-set="prototype"][data-name="body_pickguard"]');
    if (guard && !guard.checked) {
      guard.checked = true;
      markChanged(guard);
      syncMirrors();
    }
  }
  if (event.target.dataset.name === "body_controls" && event.target.value === "strat_rear") {
    const guard = form.querySelector('[data-set="prototype"][data-name="body_pickguard"]');
    const jack = form.querySelector('[data-set="prototype"][data-name="body_jack"]');
    const changed = [];
    if (guard?.checked) {
      setControlValue(guard, false);
      changed.push(`${fieldLabel("body_pickguard")} off`);
    }
    if (jack && ["oval", "strat"].includes(jack.value)) {
      setControlValue(jack, "side");
      changed.push(`${fieldLabel("body_jack")} side`);
    }
    if (changed.length) {
      syncMirrors();
      setStatus(`For the controls from the back: ${changed.join(", ")}`, "ok");
    }
  }
  if (event.target.dataset.name !== "control_points") bodyEditor.scheduleRefresh();
});

instrumentSelect.addEventListener("change", async () => {
  if (form.querySelector(".changed") && !(await askConfirm(
    "Switch instrument? Every value goes back to that instrument's defaults."
  ))) {
    instrumentSelect.value = instrumentSelect.dataset.current;
    return;
  }
  instrumentSelect.dataset.current = instrumentSelect.value;
  renderForm();
  clearError();
});

buildButton.addEventListener("click", build);
document.getElementById("rebuild").addEventListener("click", build);
resetButton.addEventListener("click", reset);
saveDesignButton.addEventListener("click", saveDesign);
saveDesignAsButton.addEventListener("click", saveDesignAs);
document.querySelector("#save-as-dialog .secondary").addEventListener("click", (event) => {
  event.target.closest("dialog").close();
});
ncZipButton.addEventListener("click", () => downloadZip(ncZipButton, "nc_archive"));
dxfZipButton.addEventListener("click", () => downloadZip(dxfZipButton, "dxf_archive"));
// The file chooser opens straight from the click: a browser lets a page
// open it only while handling the click itself (Safari not after a
// dialog has been answered), so the question comes once a file is chosen.
loadDesignButton.addEventListener("click", () => loadDesignFile.click());
for (const part of ["body", "headstock", "inlay"]) {
  for (const kind of ["svg", "dxf"]) {
    const suffix = kind === "svg" ? "" : "-dxf";
    document.getElementById(`${part}-editor-export${suffix}`).addEventListener("click", () => exportOutline(part, kind));
    document.getElementById(`${part}-editor-import${suffix}`).addEventListener("click", () => {
      // Either kind is read (told apart by its text); the chooser offers
      // the one asked for.
      outlineFile.accept = kind === "dxf" ? ".dxf" : ".svg,image/svg+xml";
      outlineFile.dataset.part = part;
      outlineFile.click();
    });
  }
}
outlineFile.addEventListener("change", () => {
  const [file] = outlineFile.files;
  outlineFile.value = "";
  if (file) importOutline(outlineFile.dataset.part, file);
});
// A design file to load (chosen, or dropped on the page): asked first
// when settings are changed.
async function openDesign(file) {
  if (form.querySelector(".changed") && !(await askConfirm(
    `Load ${file.name}? Every current value is replaced by the file's.`
  ))) return;
  loadDesign(file);
}
loadDesignFile.addEventListener("change", () => {
  const [file] = loadDesignFile.files;
  loadDesignFile.value = "";
  if (file) openDesign(file);
});

// The tuner holes go back to where the style lays them out, and their
// keys straight out, when the style or its tuner settings are changed by
// hand (in the form or an editor's Settings), as they may then number or
// sit otherwise; a loaded design, an undo or a neck template keeps what
// it sets.
const TUNER_LAYOUT_FIELDS = new Set([
  "headstock_style", "string_count", "tuner_station_distances", "tuner_side_offsets",
  "tuner_inline_first_distance", "tuner_inline_spacing", "tuner_inline_offsets",
]);
document.addEventListener("change", (event) => {
  if (!event.isTrusted) return;
  const original = [...mirrorPairs()].find(([, copy]) => copy === event.target)?.[0] || event.target;
  // The heel relief's line chosen by hand (round the heel, or past a neck
  // plate's corner) is drawn as that automatic line again; a loaded design
  // or an undo keeps a line drawn by hand.
  if (original.dataset?.set === "prototype" && original.dataset.name === "body_heel_relief_line") {
    const drawn = bodyEditor.field("prototype.body_shape", "heel_relief_points");
    if (drawn && drawn.value !== "[]") {
      bodyEditor.setField(drawn, []);
      bodyEditor.scheduleRefresh();
    }
    return;
  }
  if (original.dataset?.set !== "prototype" || !TUNER_LAYOUT_FIELDS.has(original.dataset.name)) return;
  const { holes, keys } = headstockEditor.inputs();
  const set = [holes, keys].filter((input) => input && (valueProblem(input) || readValue(input).length > 0));
  if (!set.length) return;
  for (const input of set) bodyEditor.setField(input, []);
  headstockEditor.scheduleRefresh();
});

// A file dragged onto the page: a design (.json) dropped anywhere is
// loaded, and an SVG or DXF dropped on an editor's drawing is read as its
// outline (as its File ▾ Import does); a banner says which while it is
// dragged, the drawing marked. Any other file is refused rather than
// opened by the browser in the page's place.
const dropBanner = document.getElementById("drop-banner");
let dropBannerTimer = null;
const DROP_EDITORS = [
  [bodyEditor, "body", "the body's outline"],
  [headstockEditor, "headstock", "the headstock's outline"],
  [inlayEditor, "inlay", "the marker"],
];

// The editor whose drawing a file is dragged over, or none.
function dropEditor(event) {
  return DROP_EDITORS.find(([editor]) => editor.svg?.contains(event.target)) || null;
}

function showDropHint(over) {
  dropBanner.textContent = over ? `Drop an SVG or DXF to import it as ${over[2]}` : "Drop a design (.json) to load it";
  dropBanner.hidden = false;
  for (const [editor] of DROP_EDITORS) editor.svg?.classList.toggle("file-target", editor === over?.[0]);
}

function hideDropHint() {
  dropBanner.hidden = true;
  for (const [editor] of DROP_EDITORS) editor.svg?.classList.remove("file-target");
}

document.addEventListener("dragover", (event) => {
  if (!event.dataTransfer?.types.includes("Files")) return;
  event.preventDefault();
  showDropHint(dropEditor(event));
  // Dragged on, the hint stays; dragged off (or dropped), it goes.
  clearTimeout(dropBannerTimer);
  dropBannerTimer = setTimeout(hideDropHint, 200);
});
document.addEventListener("drop", (event) => {
  if (!event.dataTransfer?.types.includes("Files")) return;
  event.preventDefault();
  hideDropHint();
  const [file] = event.dataTransfer.files;
  if (!file || loadDesignButton.disabled) return;  // the page not ready yet
  const over = dropEditor(event);
  const outline = /\.(svg|dxf)$/i.test(file.name);
  if (/\.json$/i.test(file.name)) openDesign(file);
  else if (outline && over) importOutline(over[1], file);
  else if (outline) setStatus(`Drop ${file.name} on an editor's drawing to import it`, "bad");
  else setStatus(`${file.name} is neither a design (.json) nor an outline (SVG, DXF)`, "bad");
});
// ---------------------------------------------------------------------------
// The tour: the basic path in a few steps, from an instrument to its NC and
// 3D files, the 3D model first. Each step lights its part of the page up
// (the rest dimmed) with a card beside it, Next to go on; in the body's
// drawing, the one drawing toured, a pointer shows what to do, moving a
// handle or a pickup now and then and putting it back (shown only:
// nothing is changed, and a press of the user's own stops it). It
// ends at Build, asking for it to be pressed. It runs once on the first
// visit, and again from Tour in the header.

const TOURED = "cncguitarwizard.toured";
const tourSpot = document.getElementById("tour-spot");
const tourCard = document.getElementById("tour-card");
const tourCursor = document.getElementById("tour-cursor");
const tourNext = document.getElementById("tour-next");
const tourSkip = document.getElementById("tour-skip");

// The app layout (desktop.js) shows a part's page at a time, its settings
// beside its drawing, from its menus; the classic page lists them all.
const onPages = () => Boolean(window.cncgwLayout);

const TOUR_STEPS = [
  {
    // Its view, open (a closed fold shows only its title).
    target: () => {
      const model = document.getElementById("quick-model");
      model.open = true;
      return document.getElementById("quick-model-view");
    },
    title: "See it in 3D",
    text: () => "The instrument you are designing, in 3D, drawn again after each change (the first time takes " +
      "half a minute or so). Drag to turn it, the wheel to zoom. The frets, the tuners, the bridge and strings " +
      "each take a little longer to draw: tick them above it" + (onPages() ? ", or under Preview." : "."),
  },
  {
    target: () => document.getElementById("instrument-rows"),
    title: "Choose the instrument",
    text: () => "A guitar, a 7- or 8-string or a bass. Click a picture under Style to start from a whole " +
      "instrument, to build as it is or change from there. Name it below: the files are named after it. " +
      "Easy mode hides the long list of settings." +
      (onPages() ? " File › New design comes back here." : ""),
  },
  {
    target: () => bodyEditor.svg,
    shown: () => !bodyEditor.panel.classList.contains("hidden"),
    title: "Shape the body",
    text: () => "Drag a round handle to shape the outline, or a pickup to move it. Start from, above the " +
      "drawing, gives you another body to begin with; the bridge, the pickups, the controls and the contours " +
      "are in its settings. Drag a feature onto Create NC file to cut it on its own, in a body already made. " +
      (onPages()
        ? "The neck, the headstock, the fretboard and the inlays are drawn the same way, under Design."
        : "The headstock and the inlays below are drawn the same way."),
    demo: (signal) => demoBody(signal),
  },
  {
    target: () => findSetting,
    title: "Fine-tune, if you like",
    text: () => (onPages()
      ? "Every other value is on its part's page or under Settings: find one by its name here (or press /). "
      : "Every other value is in the list below: find one by its name. ") +
      "The defaults make a playable guitar, so you can leave them as they are.",
  },
  {
    // The first cutter: its page is a long list of them.
    target: () => document.querySelector("#desk-cutters .cutter"),
    shown: () => Boolean(document.querySelector("#desk-cutters .cutter")),
    title: "Your cutters",
    text: "Build › Cutters and depths: the cutters your machine has and how deep each may cut a pass. Every " +
      "program is made for them.",
  },
  {
    target: () => buildButton,
    title: "Build it",
    text: "Press Build 3D and CNC files: the NC programs for your CNC with a plot and the notes of every one, " +
      "DXF templates for a laser, the 3D model in STEP, STL, 3MF and more, made here in the browser, and the " +
      "FreeCAD script for the editable model, ready to download.",
  },
];

const tour = {
  steps: [],
  index: -1,
  frame: 0,
  controller: null,   // stops the step's showing in the drawing
  restore: null,      // puts back at once what the showing has moved
  cursorAt: null,
};

function startTour() {
  try {
    localStorage.setItem(TOURED, "1");
  } catch {
    // No storage: the tour may come again on the next visit.
  }
  endTour();
  tour.steps = TOUR_STEPS.filter((step) => !step.shown || step.shown());
  tourSpot.hidden = false;
  tourCard.hidden = false;
  showTourStep(0);
  const follow = () => {
    placeTour();
    tour.frame = requestAnimationFrame(follow);
  };
  follow();
}

function showTourStep(index) {
  stopTourDemo();
  tour.index = index;
  const step = tour.steps[index];
  const last = index === tour.steps.length - 1;
  document.getElementById("tour-title").textContent = step.title;
  document.getElementById("tour-text").textContent =
    typeof step.text === "function" ? step.text() : step.text;
  document.getElementById("tour-count").textContent = `${index + 1} / ${tour.steps.length}`;
  tourNext.hidden = last;
  tourSkip.textContent = last ? "Close" : "Skip tour";
  reveal(step.target());
  step.target().scrollIntoView({ block: "center", behavior: "smooth" });
  (last ? tourSkip : tourNext).focus({ preventScroll: true });
  if (step.demo) {
    tour.controller = new AbortController();
    step.demo(tour.controller.signal);
  }
}

function endTour() {
  if (tour.index < 0) return;
  stopTourDemo();
  cancelAnimationFrame(tour.frame);
  tour.index = -1;
  tourSpot.hidden = true;
  tourCard.hidden = true;
}

// The light on the step's part and the card beside it, every frame: the
// page may be scrolling. The card goes under the part, else over it, else
// (a part as tall as the window) to its right, else at the foot of the window.
function placeTour() {
  const box = tour.steps[tour.index].target().getBoundingClientRect();
  const pad = 6;
  Object.assign(tourSpot.style, {
    left: `${box.left - pad}px`, top: `${box.top - pad}px`,
    width: `${box.width + 2 * pad}px`, height: `${box.height + 2 * pad}px`,
  });
  const width = tourCard.offsetWidth, height = tourCard.offsetHeight, margin = 12;
  let top = box.bottom + pad + margin;
  if (top + height > innerHeight - margin) top = box.top - pad - margin - height;
  let left = Math.min(Math.max(margin, box.left), innerWidth - width - margin);
  if (top < margin) {
    const beside = box.right + pad + margin;
    const fits = beside + width <= innerWidth - margin;
    if (fits) left = beside;
    top = fits ? (innerHeight - height) / 2 : innerHeight - height - margin;
  }
  Object.assign(tourCard.style, { left: `${left}px`, top: `${top}px` });
}

function stopTourDemo() {
  tour.controller?.abort();
  tour.controller = null;
  tour.restore?.();
  tour.restore = null;
  tour.cursorAt = null;
  tourCursor.hidden = true;
  tourCursor.classList.remove("pressed");
}

// A frame of the showing at a time, t from 0 to 1 (eased in and out);
// false once the step is left.
function tourAnimate(duration, frame, signal) {
  return new Promise((resolve) => {
    const start = performance.now();
    const tick = (now) => {
      if (signal.aborted) {
        resolve(false);
        return;
      }
      const t = Math.min(1, (now - start) / duration);
      frame(t < 0.5 ? 2 * t * t : 1 - (2 - 2 * t) ** 2 / 2);
      if (t < 1) requestAnimationFrame(tick);
      else resolve(true);
    };
    requestAnimationFrame(tick);
  });
}

function tourPause(ms, signal) {
  return new Promise((resolve) => {
    const timer = setTimeout(() => resolve(!signal.aborted), ms);
    signal.addEventListener("abort", () => {
      clearTimeout(timer);
      resolve(false);
    }, { once: true });
  });
}

function placeTourCursor([x, y]) {
  tour.cursorAt = [x, y];
  Object.assign(tourCursor.style, { left: `${x}px`, top: `${y}px` });
  tourCursor.hidden = false;
}

// The middle of elements on the page.
function centreOf(...elements) {
  const boxes = elements.map((element) => element.getBoundingClientRect());
  const left = Math.min(...boxes.map((b) => b.left)), right = Math.max(...boxes.map((b) => b.right));
  const top = Math.min(...boxes.map((b) => b.top)), bottom = Math.max(...boxes.map((b) => b.bottom));
  return [(left + right) / 2, (top + bottom) / 2];
}

// The pointer glides to a point (found each frame), from where it was or
// from the middle of the step's part.
function moveTourCursor(to, signal) {
  const from = tour.cursorAt || centreOf(tour.steps[tour.index].target());
  return tourAnimate(650, (t) => {
    const [x, y] = to();
    placeTourCursor([from[0] + (x - from[0]) * t, from[1] + (y - from[1]) * t]);
  }, signal);
}

// Press, move out and back, let go: the shape of every showing.
async function tourDrag(at, drag, signal) {
  if (!(await moveTourCursor(at, signal))) return false;
  tourCursor.classList.add("pressed");
  const done = await tourAnimate(700, drag, signal)
    && await tourPause(250, signal)
    && await tourAnimate(700, (t) => drag(1 - t), signal);
  tourCursor.classList.remove("pressed");
  tour.restore?.();
  tour.restore = null;
  return done;
}

const pickAny = (items) => items[Math.floor(Math.random() * items.length)];

// The body: a handle of the outline pulled out and back, then a pickup
// slid along the neck and back.
async function demoBody(signal) {
  const editor = bodyEditor;
  // Shown once the step has scrolled into view and the drawing is laid out.
  do {
    if (!(await tourPause(700, signal))) return;
  } while (!editor.layout || !editor.handles?.length);
  for (;;) {
    const index = Math.floor(Math.random() * editor.points.length);
    const original = [...editor.points[index]];
    const start = editor.widen(original);
    const shown = editor.points.map((point) => editor.widen(point));
    const middle = [0, 1].map((axis) => shown.reduce((sum, point) => sum + point[axis], 0) / shown.length);
    const away = [start[0] - middle[0], start[1] - middle[1]];
    const length = Math.hypot(...away) || 1;
    const out = away.map((value) => (value / length) * 14);
    tour.restore = () => {
      editor.points[index] = [...original];
      editor.showPoint(index, start);
    };
    const handle = () => centreOf(editor.handles[index]);
    const pulled = await tourDrag(handle, (t) => {
      const point = [start[0] + out[0] * t, start[1] + out[1] * t];
      editor.points[index] = editor.unwiden(point);
      editor.showPoint(index, point);
      placeTourCursor(handle());
    }, signal);
    if (!pulled || !(await tourPause(500, signal))) return;

    const groups = [...new Set([...editor.svg.querySelectorAll('[data-group^="pickup:"]')].map((n) => n.dataset.group))];
    if (groups.length) {
      const members = [...editor.svg.querySelectorAll(`[data-group="${pickAny(groups)}"]`)];
      const transforms = members.map((member) => member.getAttribute("transform"));
      tour.restore = () => members.forEach((member, i) => {
        if (transforms[i] === null) member.removeAttribute("transform");
        else member.setAttribute("transform", transforms[i]);
      });
      const along = (Math.random() < 0.5 ? -1 : 1) * 22;
      const slid = await tourDrag(() => centreOf(...members), (t) => {
        for (const member of members) member.setAttribute("transform", `translate(${along * t} 0)`);
        placeTourCursor(centreOf(...members));
      }, signal);
      if (!slid) return;
    }
    if (!(await tourPause(900, signal))) return;
  }
}

tourNext.addEventListener("click", () => showTourStep(tour.index + 1));
tourSkip.addEventListener("click", endTour);
document.getElementById("start-tour").addEventListener("click", startTour);
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && tour.index >= 0 && !document.querySelector("dialog[open]")) endTour();
});
// A press in a drawing of the user's own stops the showing there first,
// so their drag starts from the drawing as it is.
for (const editor of [bodyEditor, headstockEditor]) {
  editor.svg.addEventListener("pointerdown", stopTourDemo, true);
}
// A picked handle (see pickHandle) is marked again after a redraw, and let
// go by a press on its drawing's background.
for (const editor of [bodyEditor, headstockEditor]) {
  new MutationObserver(() => {
    if (picked?.editor === editor) picked.find()?.classList.add("picked");
  }).observe(editor.svg, { childList: true, subtree: true });
  editor.svg.addEventListener("pointerdown", (event) => {
    if (picked?.editor === editor && !event.target.closest(".handle, .tuner-hole")) dropPick();
  }, true);
}

showAdvanced.addEventListener("change", applyAdvancedToggle);
findSetting.addEventListener("input", applyFormFilter);
// In Find a setting, Enter goes to the first setting found (its value
// selected, ready to be typed over) and Escape clears the search.
findSetting.addEventListener("keydown", (event) => {
  if (event.key === "Enter") {
    const first = [...form.querySelectorAll(".field.match")].find((row) => row.offsetParent !== null);
    const control = first?.querySelector("input, select");
    if (!control) return;
    event.preventDefault();
    control.focus();
    if (control.tagName === "INPUT") control.select();
  } else if (event.key === "Escape" && findSetting.value) {
    event.preventDefault();
    findSetting.value = "";
    applyFormFilter();
  }
});
// Easy mode: the instrument, its style, the drawings and Build, the long
// settings form (and the editors' settings) hidden — the quick way in
// among the many settings. Kept in the browser, off until chosen.
const EASY_MODE = "cncguitarwizard.easyMode";

function setEasyMode(on) {
  easyMode.checked = on;
  document.body.classList.toggle("easy", on);
  try {
    localStorage.setItem(EASY_MODE, on ? "1" : "0");
  } catch {
    // No storage: it holds for this visit.
  }
}

try {
  setEasyMode(localStorage.getItem(EASY_MODE) === "1");
} catch {
  setEasyMode(false);
}
easyMode.addEventListener("change", () => setEasyMode(easyMode.checked));

// Easy mode's Neck-through tick: the form's neck_joint set to
// neck_through, with what such a neck cannot keep changed too
// (webapp.neck_through_changes: a round heel end, a neck plate, a rod
// adjusted at the heel); cleared, they go back to what they were (or the
// joint to its default). syncNeckThrough (from syncMirrors) keeps the
// tick with the form.
const easyNeckThrough = document.getElementById("easy-neck-through");
let beforeNeckThrough = null;

function prototypeControl(name) {
  return form.querySelector(`:is(input, select)[data-set="prototype"][data-name="${name}"]`);
}

function neckJointSelect() {
  return prototypeControl("neck_joint");
}

// Called from syncMirrors, which may run before this part of the script.
function syncNeckThrough() {
  const joint = neckJointSelect();
  document.getElementById("easy-neck-through").checked =
    joint !== null && joint.value === "neck_through";
}

easyNeckThrough.addEventListener("change", () => {
  const joint = neckJointSelect();
  if (!joint || !pyodide) {
    syncNeckThrough();
    return;
  }
  if (easyNeckThrough.checked) {
    pyodide.globals.set("easy_values", JSON.stringify(collectValues().prototype));
    const changes = JSON.parse(pyodide.runPython(
      "import json\nfrom cncguitarwizard.webapp import neck_through_changes\n" +
      "json.dumps(neck_through_changes(json.loads(easy_values)))"
    ));
    beforeNeckThrough = {};
    for (const [name, value] of Object.entries(changes)) {
      const control = prototypeControl(name);
      if (!control) continue;
      beforeNeckThrough[name] = control.value;
      setControlValue(control, value);
    }
  } else if (joint.value === "neck_through") {
    const back = beforeNeckThrough && beforeNeckThrough.neck_joint
      ? beforeNeckThrough
      : { neck_joint: defaultValue(joint) === "neck_through" ? "bolt_on" : defaultValue(joint) };
    for (const [name, value] of Object.entries(back)) {
      const control = prototypeControl(name);
      if (control) setControlValue(control, value);
    }
    beforeNeckThrough = null;
  }
});

// "/" anywhere but a field goes to Find a setting (out of easy mode).
document.addEventListener("keydown", (event) => {
  if (event.key !== "/" || event.ctrlKey || event.metaKey || event.altKey) return;
  if (event.target.closest?.("input, select, textarea, [contenteditable]")) return;
  if (document.querySelector("dialog[open]")) return;
  event.preventDefault();
  if (easyMode.checked) setEasyMode(false);
  reveal(findSetting);
  findSetting.focus();
  findSetting.select();
});
changedOnly.addEventListener("change", applyFormFilter);
// A value changed (or set back) while only the changed ones show: shown,
// or left out, once the change is done.
form.addEventListener("change", () => {
  if (changedOnly.checked) applyFormFilter();
});
boot();
