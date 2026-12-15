#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
# Dev-only: SVG -> PNG in /tmp for a visual check, using the container's Playwright Chromium
# (Playwright Apache-2.0, Chromium BSD-3-Clause) as a subprocess. See DECISIONS.md D-030.
# Usage: scripts/preview.sh <file.svg> [out.png]   (default /tmp/preview.png)
set -euo pipefail
svg=$(realpath "$1")
png=${2:-/tmp/preview.png}
node - "$svg" "$png" <<'JS'
const { chromium } = require('playwright');
const [svg, png] = process.argv.slice(2);
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ deviceScaleFactor: 1 });
  await page.goto('file://' + svg);
  const box = await page.evaluate(() => {
    const r = document.documentElement.getBoundingClientRect();
    return { width: Math.ceil(r.width), height: Math.ceil(r.height) };
  });
  // Scale mm-sized sheets up so 1 mm is about 4 px.
  await page.setViewportSize({ width: box.width * 1.5 | 0, height: box.height * 1.5 | 0 });
  await page.evaluate(() => { document.documentElement.setAttribute('width', '100%'); document.documentElement.setAttribute('height', '100%'); });
  await page.screenshot({ path: png });
  await browser.close();
  console.log(png);
})();
JS
