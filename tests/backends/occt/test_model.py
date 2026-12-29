"""Tests for the files the browser's 3D formats are saved as."""

import io
import zipfile

import pytest

from cncguitarwizard.backends.occt import model
from cncguitarwizard.backends.occt.meshes import Mesh


def _made(label: str, shape: object) -> Mesh:
    return Mesh(label, ((0, 0, 0), (1, 0, 0), (0, 1, 0)), ((0, 1, 2),))


@pytest.mark.parametrize(
    ("name", "stem"), [("Oma kitara", "Oma kitara"), ("", "Prototype001")]
)
def test_a_formats_files_are_named_for_the_guitar(
    monkeypatch: pytest.MonkeyPatch, name: str, stem: str
) -> None:
    # Only the ZIP was: the files in it were Prototype001's.
    monkeypatch.setattr(model, "build", lambda script, report: [("Body", None)])
    monkeypatch.setattr(model, "mesh", _made)

    saved, data = model.export_zip("", "stl", name, report=lambda text: None)

    assert saved == f"{stem}_stl.zip"
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert archive.namelist() == [f"{stem}_Body.stl", f"{stem}.stl"]
