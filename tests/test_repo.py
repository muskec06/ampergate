# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).parent.parent
HEADER = "# SPDX-License-Identifier: AGPL-3.0-only"


def test_every_source_and_data_file_has_the_header() -> None:
    out = subprocess.run(
        ["git", "ls-files", "*.py", "*.sh", "*.yml", "*.yaml"], cwd=ROOT, capture_output=True, text=True, check=True
    )
    missing = [
        name
        for name in out.stdout.splitlines()
        if (ROOT / name).is_file() and HEADER not in (ROOT / name).read_text(encoding="utf-8").splitlines()[:3]
    ]
    assert missing == []
