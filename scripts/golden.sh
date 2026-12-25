#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
# Regenerate golden files from the example; review the git diff before committing.
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
uv run ampergate check examples/apartment-block.yaml --lang en --out "$tmp" >/dev/null || true
cp "$tmp/calc.json" tests/golden/apartment-block.calc.json
cp "$tmp/findings.json" tests/golden/apartment-block.findings.json
cp "$tmp/summary.txt" tests/golden/apartment-block.summary.en.txt
uv run ampergate check examples/apartment-block.yaml --lang tr --out "$tmp" >/dev/null || true
cp "$tmp/summary.txt" tests/golden/apartment-block.summary.tr.txt
uv run python -c "from tests.agd_sample import sample; from ampergate.drawing import dump_agd; open('tests/golden/sample.agd.json', 'w').write(dump_agd(sample()))"
for lang in en tr; do
  uv run ampergate render tests/golden/sample.agd.json --lang "$lang" --out "$tmp" >/dev/null
  cp "$tmp/sample.$lang.svg" "tests/golden/sample.$lang.svg"
done
uv run ampergate riser examples/apartment-block.yaml --out "$tmp" >/dev/null
for f in riser.agd.json riser.en.svg riser.tr.svg; do cp "$tmp/$f" "tests/golden/apartment-block.$f"; done
for lang in en tr; do
  sha256sum "$tmp/riser.$lang.dxf" | cut -d' ' -f1 > "tests/golden/apartment-block.riser.$lang.dxf.sha256"
done
uv run ampergate tables examples/apartment-block.yaml --lang tr --out "$tmp/t" >/dev/null
cp "$tmp/t/load-schedule-1.agd.json" tests/golden/apartment-block.load-schedule-1.agd.json
cp "$tmp/t/voltage-drop-1.agd.json" tests/golden/apartment-block.voltage-drop-1.agd.json
sha256sum "$tmp/t/tables.tr.xlsx" | cut -d' ' -f1 > tests/golden/apartment-block.tables.tr.xlsx.sha256
uv run python -c "from tests.titleblock_sample import title_block_text; open('tests/golden/apartment-block.bedas-title-block.json', 'w').write(title_block_text())"
uv run ampergate compensation examples/apartment-block.yaml --out "$tmp/c" >/dev/null
for f in compensation.agd.json compensation.en.svg compensation.tr.svg; do cp "$tmp/c/$f" "tests/golden/apartment-block.$f"; done
uv run ampergate earthing examples/apartment-block.yaml --out "$tmp/e" >/dev/null
for f in earthing.agd.json earthing.en.svg earthing.tr.svg; do cp "$tmp/e/$f" "tests/golden/apartment-block.$f"; done
uv run ampergate report examples/apartment-block.yaml --lang en --out "$tmp/r" >/dev/null
uv run ampergate report examples/apartment-block-tr.yaml --lang tr --out "$tmp/r" >/dev/null
cp "$tmp/r/report.en.html" tests/golden/apartment-block.report.en.html
cp "$tmp/r/report.tr.html" tests/golden/apartment-block-tr.report.tr.html
uv run ampergate lightning examples/apartment-block.yaml --out "$tmp/l" >/dev/null
for f in lightning.agd.json lightning.en.svg lightning.tr.svg; do cp "$tmp/l/$f" "tests/golden/apartment-block.$f"; done
uv run ampergate panels examples/apartment-block.yaml --out "$tmp/p" >/dev/null
for f in panel-main.agd.json panel-main.en.svg panel-common.tr.svg; do cp "$tmp/p/$f" "tests/golden/apartment-block.$f"; done
uv run ampergate main-panel examples/apartment-block.yaml --out "$tmp/m" >/dev/null
for f in main-panel.agd.json main-panel.tr.svg; do cp "$tmp/m/$f" "tests/golden/apartment-block.$f"; done
uv run ampergate generator-diagram examples/apartment-block.yaml --out "$tmp/gs" >/dev/null
for f in generator-sld.agd.json generator-sld.tr.svg; do cp "$tmp/gs/$f" "tests/golden/apartment-block.$f"; done
uv run ampergate weak-current examples/apartment-block.yaml --out "$tmp/wc" >/dev/null
for f in wc-tv.agd.json wc-data.tr.svg; do cp "$tmp/wc/$f" "tests/golden/apartment-block.$f"; done
uv run ampergate substation-diagram examples/substation-office.yaml --out "$tmp/sub" >/dev/null
for f in substation-sld.agd.json substation-sld.tr.svg; do cp "$tmp/sub/$f" "tests/golden/substation-office.$f"; done
uv run ampergate plumbing examples/apartment-block.yaml --out "$tmp/pl" >/dev/null
for f in pl-cw.agd.json pl-dr.tr.svg; do cp "$tmp/pl/$f" "tests/golden/apartment-block.$f"; done
uv run ampergate project-set examples/apartment-block.yaml --out "$tmp/set" >/dev/null
for f in set.json E-01-cover.agd.json; do cp "$tmp/set/$f" "tests/golden/apartment-block.$f"; done
rm -rf "$tmp"
git status --short tests/golden
