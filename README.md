# floc.dash

A static page about the CNeuroMod *fLoc* functional localizer, laid out like the CNeuroMod dataset
players. It shows the seven category-selective ROIs (FFA, OFA, pSTS, PPA, OPA, MPA, EBA) of sub-01, sub-02 and sub-03 in
three views: volume, cortical surface and flat map. A group entry shows them in MNI space. Built
with [`airoh`](https://pypi.org/project/airoh/) on the [`invoke`](https://www.pyinvoke.org/) task
runner. All inputs are registered-access CNeuroMod data. A second tab outlines the paradigm.

The viewer uses the brainsprite approach. Each entry has one background picture per view. Every
layer is a small picture drawn over it: a lossless label sprite per ROI layer set, and a value
sprite per t-map. The browser colours them. The Python builders and the viewer library come from
the pinned [`cndash`](../cneuromod.dash.code) package and its pinned brainsprite. cndash itself
is not changed.

## Setup

```bash
uv sync
```

Retrieval needs CNeuroMod credentials (`AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY`), see
[`source_data/CONTENT.md`](source_data/CONTENT.md).

## Tasks

| Task           | Description |
| -------------- | ----------- |
| `fetch`        | Clones cneuromod.all at `cneuromod.ref` into `source_data/`, installs five subdatasets, gets the files of the selected entries (`--entry`), runs `fetch-public`, writes `MANIFEST.json` |
| `fetch-public` | MNI152NLin2009cAsym 1 mm T1 (TemplateFlow) and fsaverage (nilearn) into `source_data/nilearn/` |
| `run-entries`  | Builds `output_data/site/data/<entry>/` for each entry, plus `data/task.json` and `data/index.json` |
| `run-site`     | Copies `site/` and `brainsprite.js` into `output_data/site/` |
| `run`          | `run-entries`, `run-site`, then `output_data/PROVENANCE.json` |
| `serve`        | Serves `output_data/site` on http://localhost:8000 (`--port`) |
| `verify-site`  | Checks the built site: size budget, no request to another origin, every file named by each `entry.json` present, three views per entry |
| `verify`       | airoh's doc and config checks, then `verify-site` |
| `clean`        | Removes `output_data/site` |

```bash
uv run invoke fetch
uv run invoke run
uv run invoke serve
uv run pytest
node --test tests/js/*.test.mjs
```

## What the page shows

- **Task**: the block design, drawn from the events of a real session (sub-01, ses-001, runs 1 and
  2), one block and its one-back repeat, the sub-categories of each run, acquisition facts from
  the BOLD sidecar.
- **ROIs**: the GLM, the group priors, the ranking of voxels within each parcel, and the hand-drawn
  flat-map check.
- **Viewer**: entry (sub-01, sub-02, sub-03, group), view (volume, surface, flat), ROI layer set,
  t-map with a threshold (default 3.72, α = 0.0001), and hand-drawn pycortex outlines on the flat
  map. Clicking an ROI moves the crosshair to it in the current view. Clicking the brain selects
  the ROI under the cursor.
  The flat map opens zoomed on the box around all the ROIs, with a thumbnail of the whole map in
  the corner; a click on the thumbnail, or the "zoom on the visual ROIs" checkbox, shows the
  whole map.

Layer sets of a subject: the released task ROIs (`fLocVisionTask`), the unsmoothed ROIs (ratio
0.3), the Kanwisher parcels, and V1-V3 from the retinotopy dataset (labelled as such). Group:
the Kanwisher parcels and each subject's task ROIs in MNI space. The group has no t-maps.

## Output

`output_data/site/` is a self-contained static site, about 10 MB. Per entry:
`entry.json`, three backgrounds (`bg.webp`, `surf_bg.webp`, `flat_bg.webp`), and per layer set
and per t-map one picture per view. Formats are in the module docstrings of `analysis/`.
