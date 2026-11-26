"""Die kopierten Kern-Module stimmen mit ihrer Quelle überein (übersprungen, wenn algorithmus-x-demo nicht neben diesem Ordner
liegt, etwa in der CI). Verglichen wird alles unter dem Modulkopf; erlaubt ist nur der umbenannte Import."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT.parent / "algorithmus-x-demo"
COPIES = [("umk_core.py", "axu_core.py", ()),
          ("umk_instanzen.py", "axu_instanzen.py", (("from axu_core import", "from umk_core import"),))]


def below_header(path: Path) -> str:
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    start = text.index('"""') + 3
    return text[text.index('"""', start) + 3:]


@pytest.mark.parametrize("copy,source,renames", COPIES)
def test_kopie_stimmt_mit_der_quelle_ueberein_falls_vorhanden(copy, source, renames):
    if not (SOURCE / source).exists():
        pytest.skip("Quelle algorithmus-x-demo liegt nicht neben diesem Ordner")
    expected = below_header(SOURCE / source)
    for old, new in renames:
        expected = expected.replace(old, new)
    assert below_header(ROOT / copy) == expected


def test_kopie_nennt_ihre_herkunft():
    for copy, _, _ in COPIES:
        assert "https://github.com/sebastian-hanisch/algorithmus-x-demo" in (ROOT / copy).read_text(encoding="utf-8")
