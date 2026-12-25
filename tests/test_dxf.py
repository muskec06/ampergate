# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
# ezdxf ships incomplete type hints; strict unknown-type checks are relaxed for this boundary file only.
# pyright: reportUnknownMemberType=false, reportUnknownArgumentType=false, reportUnknownVariableType=false
# pyright: reportPrivateImportUsage=false
from __future__ import annotations

import hashlib
import io
from collections import Counter
from pathlib import Path
from typing import Any

import ezdxf
from typer.testing import CliRunner

from ampergate.calc import calculate
from ampergate.cli import app
from ampergate.drawing import TextContent
from ampergate.drawing.model import Drawing, Sheet, Text
from ampergate.layout.riser import layout_riser
from ampergate.render import read_payload, render_dxf
from ampergate.rules.builtin import canonical_json
from ampergate.spec import load_spec
from tests.agd_sample import sample

ROOT = Path(__file__).parent.parent
EXAMPLE = ROOT / "examples" / "apartment-block.yaml"
GOLDEN = ROOT / "tests" / "golden"


def riser_dxf(lang: str) -> str:
    spec = load_spec(EXAMPLE)
    return render_dxf(layout_riser(spec, calculate(spec)), lang, spec_json=canonical_json(spec))


def read(text: str) -> Any:
    return ezdxf.read(io.StringIO(text))


def test_audit_and_layers() -> None:
    doc = read(riser_dxf("tr"))
    auditor = doc.audit()
    assert not auditor.has_errors and not auditor.has_fixes
    layers = Counter(e.dxf.layer for e in doc.modelspace())
    want = {"AG-LABEL", "AG-HEADING", "AG-NOTE", "AG-DEVICE", "AG-WIRE", "AG-FRAME", "AG-TABLE"}
    assert set(layers) == want | {"AG-ZONE", "AG-GRID", "AG-BUS", "AG-NODE"}
    # A filled role is a solid hatch plus its outline.
    assert layers["AG-ZONE"] == 2 * 4 and layers["AG-GRID"] == 8 and layers["AG-BUS"] == 1
    assert {b.name for b in doc.blocks if b.name.startswith("AG-")} == {
        "AG-BREAKER",
        "AG-EARTH",
        "AG-METER",
        "AG-PANEL",
    }


def test_spec_payload_round_trip() -> None:
    spec = load_spec(EXAMPLE)
    spec_hash, payload = read_payload(read(riser_dxf("en")))
    assert payload == canonical_json(spec)
    assert len(spec_hash) == 64


def test_turkish_text() -> None:
    texts = [e.dxf.text for e in read(riser_dxf("tr")).modelspace().query("TEXT")]
    assert "Kolon şeması" in texts
    assert any("monofaze sayaç" in t for t in texts)
    assert any(t.startswith("Yetkili mühendisin") for t in texts)


def test_deterministic_and_golden_hash() -> None:
    a = riser_dxf("tr")
    assert a == riser_dxf("tr")
    for lang in ("en", "tr"):
        digest = hashlib.sha256(riser_dxf(lang).encode("utf-8")).hexdigest()
        assert digest == (GOLDEN / f"apartment-block.riser.{lang}.dxf.sha256").read_text(encoding="utf-8").strip()


def test_text_width_factor() -> None:
    """Literal 'MMMM' at 2.5 mm: estimate 4 * 0.9 * 2.5 = 9 mm; box 4.5 mm -> width factor 0.5."""
    item = Text(ref="p1", role="label", x=10, y=10, height=2.5, box_w=4.5, content=TextContent(literal="MMMM"))
    doc = read(render_dxf(Drawing(sheet=Sheet(width=50, height=30), items=[item])))
    text = doc.modelspace().query("TEXT")[0]
    assert text.dxf.width == 0.5
    assert text.dxf.layer == "AG-LABEL"


def test_sample_all_item_types() -> None:
    doc = read(render_dxf(sample(), "tr"))
    assert not doc.audit().has_errors
    types = Counter(e.dxftype() for e in doc.modelspace())
    assert types["ARC"] == 1 and types["CIRCLE"] == 1 and types["INSERT"] == 5
    assert read_payload(doc) == ("0" * 64, None)


def test_cli(tmp_path: Path) -> None:
    runner = CliRunner()
    r = runner.invoke(app, ["render", str(GOLDEN / "sample.agd.json"), "--format", "dxf", "--out", str(tmp_path)])
    assert r.exit_code == 0, r.output
    assert (tmp_path / "sample.en.dxf").is_file()
    r = runner.invoke(app, ["riser", str(EXAMPLE), "--out", str(tmp_path)])
    assert r.exit_code == 0 and (tmp_path / "riser.tr.dxf").is_file()


def test_identical_across_processes(tmp_path: Path) -> None:
    """ezdxf orders CLASS entries from a set; output must not depend on the hash seed."""
    import os
    import subprocess
    import sys

    outputs: list[bytes] = []
    for seed in ("1", "2"):
        out = tmp_path / seed
        env = {**os.environ, "PYTHONHASHSEED": seed}
        args = [sys.executable, "-m", "ampergate", "render", str(GOLDEN / "apartment-block.riser.agd.json")]
        subprocess.run([*args, "--format", "dxf", "--out", str(out)], check=True, env=env, capture_output=True)
        outputs.append((out / "apartment-block.riser.en.dxf").read_bytes())
    assert outputs[0] == outputs[1]
