# AGD format (ampergate drawing)

One sheet per file, `*.agd.json`, written only by code (`ampergate/drawing`). Inspect with
`ampergate describe file.agd.json [--spec spec.yaml]`; never read or write it by hand.

**File:** JSON, keys sorted, indent 1, UTF-8, trailing newline. Coordinates in mm, origin
bottom-left, y up, rounded to 0.01 mm. Items in a fixed order: role (frame, table, device,
wire, label), ref, first x, first y, type. Same input gives byte-identical files.

| Key | Content |
| --- | --- |
| format, version | `"agd"`, `1` |
| spec_hash | SHA-256 of the expanded spec (`ampergate.rules.spec_hash`) or null |
| sheet | `width`, `height` (any size), `title`: map field -> text content |
| symbols | definitions used by this drawing: `shapes` (local mm, y up), `ports` (name -> [x, y]) |
| items | flat list; every item has `type`, `ref`, `role` |

`ref` is a spec element id (panel or circuit id) or `sheet`. `role` is one of `frame`,
`table`, `device`, `wire`, `label`; renderers map roles to layers, colours and line
weights. AGD holds no styling, layers or fonts.

| type | fields |
| --- | --- |
| line | x1, y1, x2, y2 |
| polyline | points [[x, y], ...] (at least 2), closed |
| rect | x, y (lower-left), w, h |
| circle | cx, cy, r |
| arc | cx, cy, r, start_deg, end_deg (counter-clockwise) |
| text | x, y, anchor (`bl` ... `tr`: b/m/t + l/c/r), height, box_w, rotation 0/90, lines (default 1; more: broken at spaces by our own estimate, top anchor only), content |
| symbol | name (in `symbols`), x, y, rotation 0/90/180/270 |
| table | x, y (top-left), row_height, text_height, columns [{width, header, align l or r}], rows [[content]], strong [row numbers set in bold] |

**Text content:** `{key, args}` (i18n key, args are strings or integers; numbers are
formatted by layout) or `{literal}` (data from the spec). Language is chosen at render time.
The reserved box is `box_w` x `height`; layout sizes it with `drawing.textwidth.box_width`
(own per-character estimate, widest language wins) and renderers fit the text into it.
`describe` reports literal texts whose estimate exceeds their box.

**Symbols** (ampergate/drawing/symbols.yaml, drawn for this project): breaker, rcd, meter,
panel, earth, load. Ports `in`/`out` are the wire connection points.

## Tiny example

```json
{
 "format": "agd", "version": 1, "spec_hash": null,
 "sheet": {"width": 210, "height": 148, "title": {"drawing": {"key": "drawing.title.riser", "args": {}, "literal": null}}},
 "symbols": {"breaker": {"ports": {"in": [0, 10], "out": [0, 0]},
   "shapes": [{"type": "line", "x1": 0, "y1": 0, "x2": 0, "y2": 10}]}},
 "items": [
  {"type": "rect", "ref": "sheet", "role": "frame", "x": 5, "y": 5, "w": 200, "h": 138},
  {"type": "symbol", "ref": "main-c1", "role": "device", "name": "breaker", "x": 40, "y": 80, "rotation": 0},
  {"type": "text", "ref": "main-c1", "role": "label", "x": 43, "y": 70, "anchor": "bl", "height": 2.5,
   "box_w": 12, "rotation": 0, "content": {"key": null, "args": {}, "literal": "C1"}}
 ]
}
```
