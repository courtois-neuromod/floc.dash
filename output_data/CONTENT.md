# Output Data

Written by `invoke run`. Tracked: the site is the deliverable.

## `site/`

A self-contained static site (no request to another origin), served by `invoke serve`.
`index.html`, `css/`, `fonts/`, `js/` are copies of `site/`. `brainsprite.js` comes from the
pinned brainsprite package (its commit in `build.json`).

### `site/data/index.json`

The entries (`id`, `label`) and the contrast keys.

### `site/data/task.json`

The task schematic: the blocks of two runs of sub-01 ses-001 (`onset`, `duration`, `category`,
`subcategory`, `n_images`, `targets`) and acquisition facts from the BOLD sidecar.

### `site/data/<entry>/`

One folder per entry (`sub-01`, `sub-02`, `sub-03`, `group`):

- `entry.json`: `views` (`volume`, `surface`, `flat`: each `bg_file` and `sprite`
  descriptor; the volume also `bg_sprite`; the flat view of a subject `outlines_file`),
  `layers` (per layer set: `files` per view and `rois` with `nvox`, `nvox_shown`,
  `overlap_lost`, `centroid_mm`, `surface_center`, `flat_center`, `n_vertices`, `color`) and
  `tmaps` (`clip`, `floor`, `files` per view).
- `bg.webp`, `surf_bg.webp`, `flat_bg.webp`: the three backgrounds.
- `labels_<set>.png`, `surf_labels_<set>.png`, `flat_labels_<set>.png`: lossless label sprites
  (R + 256 G = ROI index + 1).
- `tmap_<contrast>.png`, `surf_tmap_<contrast>.png`, `flat_tmap_<contrast>.png`: greyscale value
  sprites, `t = (byte - 128) / 127 * clip`, 0 = no data (subjects only).
- `flat_outlines.json`: the hand-drawn pycortex outlines in flat-picture pixels (subjects only).

## `PROVENANCE.json`

Written by `run` (airoh `record_run`): project commit, environment, manifest, checksums of
every output. Changes on every run.
