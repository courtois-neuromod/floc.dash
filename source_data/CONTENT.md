# Source Data

All inputs except the public templates are **registered-access CNeuroMod data**. Someone without
credentials gets an empty or partial `source_data/`: that means no permission, not a broken
pipeline. Only `MANIFEST.json` is committed (see `.gitignore`).

`invoke fetch` retrieves and `run-*` only reads. fetch clones its own copy of the superdataset;
no other checkout is touched. The annexed files live on S3 remotes and need
`AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` in the environment. If a file cannot be retrieved,
fetch stops and lists it (also in `.fetch_failures.json`): no layer is skipped silently.

## `cneuromod.all/`

A `datalad clone` of https://github.com/courtois-neuromod/cneuromod.all at `cneuromod.ref`
(invoke.yaml). fetch installs five subdatasets and gets only the files that
`analysis/sources.py` lists:

- `anat/atlases`:
  - `tpl-sub0XT1w/*_res-func_atlas-fLocVisionTask_label-*_mask.nii.gz`: the released ROIs.
  - `tpl-sub0XT1w/*_res-func_atlas-fLocVisionKanwisher_label-*_mask.nii.gz`: the Kanwisher parcels.
  - `tpl-sub0XT1w/*_res-func_atlas-retinoVisionNpythy_label-{V1,V2,V3}_mask.nii.gz`: V1-V3.
  - `tpl-MNI152NLin2009cAsym/*_res-func_atlas-fLocVisionKanwisher_*` and
    `*_sub-0X_res-func_atlas-fLocVisionTask_*`: the group entry.
  All on the 2 mm functional grid of each space; binary int8 masks.
- `floc/rois/sub-0X/`:
  - `rois/task-derived/*_roi-*_ratio-0.3_desc-unsmooth_mask.nii.gz`: the unsmoothed ROIs. The
    t cutoff and voxel count are in the name and vary per file, so the name is globbed.
  - `glm/*_stat-tscores_contrast-{faces,places,bodies,characters,objects}_desc-smooth_statmap.nii.gz`:
    the NSD-style t-maps.
- `anat/smriprep/sub-0X/anat/`: `desc-preproc_T1w` (the volume background) and
  `hemi-{L,R}_{inflated,pial,smoothwm}.surf.gii` (fsnative meshes in T1w space).
- `anat/pycortex/db/sub-0X/`: `surfaces/flat_{lh,rh}.gii`, `surface-info/{curvature,sulcaldepth}.npz`,
  `overlays.svg` (the hand-drawn ROI outlines, layer `rois/shapes`), and `pia`/`wm`/`inflated`
  surfaces and `anatomicals/raw.nii.gz`, fetched to check the meshes. pycortex meshes have the
  same vertices as the smriprep ones (pia ≈ pial within 0.1 mm), so the smriprep meshes are used
  for projection and the pycortex flat patches for layout.
- `floc/bids/sub-01/ses-001/func/`: the events of runs 1 and 2 and one BOLD sidecar (task schematic).

## `nilearn/`

Public assets from `invoke fetch-public`: the MNI152NLin2009cAsym 1 mm T1 (TemplateFlow, under
`nilearn/templateflow/`) and fsaverage (meshes including the flat patch, sulcal depth, curvature).

## `MANIFEST.json`

Written by fetch (airoh `record_sources`): the commit of the superdataset and of each subdataset.
