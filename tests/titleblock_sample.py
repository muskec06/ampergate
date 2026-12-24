# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""The example under the bedas drawing template, and its title block as golden text."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from ampergate.calc.load import calculate
from ampergate.drawing.model import Text
from ampergate.layout.riser import layout_riser
from ampergate.spec import parse_spec
from ampergate.spec.model import Spec

ROOT = Path(__file__).parent.parent


def bedas_spec(drop: tuple[str, ...] = ()) -> Spec:
    data: dict[str, Any] = json.loads(
        json.dumps(yaml.safe_load((ROOT / "examples" / "apartment-block.yaml").read_text(encoding="utf-8")))
    )
    data["project"]["template"] = "bedas"
    for key in drop:
        data["document"].pop(key)
    return parse_spec(data)


def title_block_text() -> str:
    """Sheet size and the title block texts (key or literal, top to bottom) as JSON."""
    spec = bedas_spec()
    d = layout_riser(spec, calculate(spec))
    texts = [i for i in d.items if isinstance(i, Text) and i.ref == "sheet"]
    rows = [
        {"x": i.x, "y": i.y, "key": i.content.key, "args": i.content.args, "literal": i.content.literal}
        for i in sorted(texts, key=lambda i: (-i.y, i.x))
    ]
    return json.dumps({"sheet": [d.sheet.width, d.sheet.height], "rows": rows}, indent=1, ensure_ascii=False) + "\n"
