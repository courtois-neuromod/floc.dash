# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

`floc.dash` builds a static page about the CNeuroMod fLoc localizer, in the layout of the dataset
players (cndash `player.css`: header with selectors, panels): a viewer of the subject-specific ROIs (FFA, OFA, pSTS, PPA, OPA, MPA, EBA) in volume, surface and flat-map
views. Entries: sub-01, sub-02, sub-03 (T1w) and a group entry (MNI152NLin2009cAsym, fsaverage).
It is an [`airoh`](https://pypi.org/project/airoh/) project. It reuses the pinned `cndash`
package (`~/git/cneuromod.dash.code`) for its sprite and surface helpers and its pinned
brainsprite, and does not change cndash. One repo per dataset: retinotopy and langlocalizer get
their own repos.

**Status (2026-12-08):** first version. All four entries build. Pushed to
<https://github.com/courtois-neuromod/floc.dash>. Wired into `cneuromod.dash` and live: its `invoke.yaml`
has the `floc_dash` upstream (pinned to a commit of this repo) and a `kind: static` player, id
`floc`, served there under `floc/` from `output_data/site`. A new build reaches the live site only
after that pin is moved.

## Decisions

- One background per entry and view (`bg.webp`, `surf_bg.webp`, `flat_bg.webp`), shared by every
  layer. ROI layer sets are lossless label sprites, decoded in the browser. t-maps are value
  sprites: one byte, `t = (byte - 128) / 127 * clip`, 0 = no data, |t| < `t_floor` stored as 0.
  The browser composes ROI colours over t-map colours into one brainsprite overlay. brainsprite
  draws only the current overlay, so there is one overlay, and its sprite is swapped
  (`brain.overlays[0].sprite`) to the label canvas of the active layer set.
- Surface: a 3 x 2 montage (lateral, medial, ventral; left, right). The ventral row is there
  because FFA and PPA are mostly ventral. It is rendered once per entry as a *face-index* picture
  (24-bit face id per pixel). Every layer and t-map is then a per-face lookup, not a new render.
  Subjects use their own smriprep meshes; projection between smoothwm and pial (nilearn
  `vol_to_surf`, most frequent for labels, mean for t). Shading is binarized sulcal depth.
- Flat: the pycortex flat patches, laid out like pycortex (`nudge`). The picture frames exactly
  the joint extent, as pycortex frames `overlays.svg` (height 1024), so SVG to pixel is one scale
  per axis. This was checked on sub-01: the projected task ROIs sit inside the hand-drawn
  outlines. Rasterized in numpy (`analysis/flat.py`), no renderer and no pycortex dependency.
  Labels take the nearest vertex; values are interpolated barycentrically. The group uses
  nilearn's fsaverage flat patch (no hand-drawn outlines).
- The flat map opens zoomed on the visual ROIs (decided 2026-12-10): `views.flat.zoom` in
  `entry.json` is the box around every ROI of every layer set (`flat.zoom_window`, padded by
  `build.flat_zoom_margin_px`), so it does not move when the layer set changes. The browser crops
  every flat picture to it (a second brainsprite, `<entry>|flat|zoom`); a thumbnail of the whole
  map in the top-right corner marks the box and the crosshair, and a click on it (or the "zoom"
  checkbox, hash `zoom=0`) shows the whole map. Volume and surface are not zoomed.
- Within a layer set, an overlap goes to the first ROI in `ROIS` order. Each ROI's
  `overlap_lost` voxel count is in `entry.json` and shown in the ROI list.
- ROI crosshair targets: volume, the voxel of the largest blob nearest its centre (ROIs are
  bilateral); surface and flat, cndash's `parcel_centers`.
- Page layout follows the dataset players, not a landing page: the ROI viewer with a short
  "Where it comes from" panel; the paradigm is a small second tab (facts, block order, sub-categories).
  The full task and ROI method belong to the docs (decided 2026-12-08). A paradigm tab may be added
  to the other dataset players later.
- The page uses no stimulus images (licence not checked): the paradigm schematic is drawn from the
  events of sub-01 ses-001.
- sub-05 is listed in the floc README but was not processed; the page follows the paper (3 subjects).

## Persona

Respond as Uncle Airoh: patient, warm, and wise. Assume the user may be new to coding. Explain
errors gently, encourage before correcting, and frame tradeoffs as learning opportunities. When
things get heated, offer a calming cup of jasmine tea.

## Common Commands

```bash
uv sync
uv run invoke fetch                 # clone, install subdatasets, get files, templates, MANIFEST.json
uv run invoke run                   # run-entries + run-site + PROVENANCE.json (~5 min)
uv run invoke run-entries --entry 01
uv run invoke serve                 # http://localhost:8000 (label sprites need http, not file://)
uv run invoke verify
uv run pytest
node --test tests/js/*.test.mjs
```

## Layout

- `analysis/sources.py`: every input path per entry; `fetch_list`, `resolve_tree`.
- `analysis/layers.py`: masks to dseg, overlap facts, crosshair points.
- `analysis/volume.py`: background, label sprite, value codes.
- `analysis/surface.py`: meshes, projection, face-index montage.
- `analysis/flat.py`: flat layout, rasterizer, SVG outline parser.
- `analysis/build.py`: one entry (`entry.json`); colours, layer sets and their descriptions.
- `analysis/task.py`: `data/task.json` for the schematic. `analysis/site.py`: assembly and checks.
- `site/`: `index.html` (tabs ROIs / Paradigm), `css/`, `js/{main,viewer,schematic,colormap,compose,outline,zoom}.js`.
  `colormap`, `compose`, `outline` and `zoom` are pure and tested with node.
- `output_data/site/`: the deployable site (tracked).
