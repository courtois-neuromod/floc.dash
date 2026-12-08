"""Where every input of the dashboard lives in the cneuromod.all checkout.

All paths are relative to the superdataset root (`source_data/cneuromod.all`). `entry_sources`
resolves them for one entry; `fetch_list` lists what `invoke fetch` gets. Patterns with `*` are
globbed after the subdataset is installed (the task-derived ROI names carry a per-file t cutoff
and voxel count).
"""

from pathlib import Path

SUBJECTS = ("01", "02", "03")
GROUP = "group"

# The seven ROIs, in display order: (key, name, category, full name, atlas label).
ROIS = (
    ("FFA", "FFA", "face", "Fusiform face area", "faceFFA"),
    ("OFA", "OFA", "face", "Occipital face area", "faceOFA"),
    ("pSTS", "pSTS", "face", "Posterior superior temporal sulcus", "facepSTS"),
    ("PPA", "PPA", "scene", "Parahippocampal place area", "scenePPA"),
    ("OPA", "OPA", "scene", "Occipital place area", "sceneOPA"),
    ("MPA", "MPA", "scene", "Medial place area", "sceneMPA"),
    ("EBA", "EBA", "body", "Extrastriate body area", "bodyEBA"),
)
RETINO = (("V1", "Primary visual cortex"), ("V2", "Secondary visual cortex"),
          ("V3", "Third visual area"))
# The NSD-style contrasts (each category against the four others), shown as t-maps.
CONTRASTS = ("faces", "places", "bodies", "characters", "objects")

ATLASES = "anat/atlases"
ROIS_DS = "floc/rois"
SMRIPREP = "anat/smriprep"
PYCORTEX = "anat/pycortex"
BIDS = "floc/bids"
SUBDATASETS = (ATLASES, ROIS_DS, SMRIPREP, PYCORTEX, BIDS)

# The two runs drawn in the task schematic (one session: run 1 and run 2 use different
# sub-categories), and a BOLD sidecar for the acquisition facts.
TASK_RUNS = {
    "run-01": f"{BIDS}/sub-01/ses-001/func/sub-01_ses-001_task-fLoc_run-01_events.tsv",
    "run-02": f"{BIDS}/sub-01/ses-001/func/sub-01_ses-001_task-fLoc_run-02_events.tsv",
}
TASK_SIDECAR = f"{BIDS}/sub-01/ses-001/func/sub-01_ses-001_task-fLoc_run-01_part-mag_bold.json"
TASK = "task"


def _native(sub):
    return f"{ATLASES}/tpl-sub{sub}T1w/tpl-sub{sub}T1w_res-func_atlas"


def _mni(sub=None):
    tag = f"_sub-{sub}" if sub else ""
    return (f"{ATLASES}/tpl-MNI152NLin2009cAsym/"
            f"tpl-MNI152NLin2009cAsym{tag}_res-func_atlas")


def subject_sources(sub):
    """{kind: path or pattern} for one subject (native T1w space)."""
    anat = f"{SMRIPREP}/sub-{sub}/anat/sub-{sub}"
    glm = f"{ROIS_DS}/sub-{sub}/glm/sub-{sub}_task-floc_space-T1w_model-GLM_stat-tscores"
    derived = f"{ROIS_DS}/sub-{sub}/rois/task-derived/sub-{sub}_task-floc_space-T1w_stat-tscores"
    db = f"{PYCORTEX}/db/sub-{sub}"
    return {
        "layers": {
            "task": {key: f"{_native(sub)}-fLocVisionTask_label-{lab}_mask.nii.gz"
                     for key, _, _, _, lab in ROIS},
            "unsmooth": {key: f"{derived}_contrast-{cat}_roi-{key}_*_ratio-0.3_desc-unsmooth"
                              "_mask.nii.gz" for key, _, cat, _, _ in ROIS},
            "kanwisher": {key: f"{_native(sub)}-fLocVisionKanwisher_label-{lab}_mask.nii.gz"
                          for key, _, _, _, lab in ROIS},
            "retino": {key: f"{_native(sub)}-retinoVisionNpythy_label-{key}_mask.nii.gz"
                       for key, _ in RETINO},
        },
        "tmaps": {c: f"{glm}_contrast-{c}_desc-smooth_statmap.nii.gz" for c in CONTRASTS},
        "t1": f"{anat}_desc-preproc_T1w.nii.gz",
        "surfaces": {f"{surf}_{h}": f"{anat}_hemi-{h}_{surf}.surf.gii"
                     for surf in ("inflated", "pial", "smoothwm") for h in "LR"},
        "flat": {h: f"{db}/surfaces/flat_{hh}.gii" for h, hh in (("L", "lh"), ("R", "rh"))},
        "pycortex_surfaces": {f"{s}_{h}": f"{db}/surfaces/{s}_{hh}.gii"
                              for s in ("pia", "wm", "inflated")
                              for h, hh in (("L", "lh"), ("R", "rh"))},
        "curvature": f"{db}/surface-info/curvature.npz",
        "sulc": f"{db}/surface-info/sulcaldepth.npz",
        "overlays_svg": f"{db}/overlays.svg",
        "pycortex_raw": f"{db}/anatomicals/raw.nii.gz",
    }


def group_sources():
    """{kind: paths} of the MNI group entry: the group Kanwisher parcels, and each subject's task
    ROIs warped to MNI152NLin2009cAsym."""
    layers = {"kanwisher": {key: f"{_mni()}-fLocVisionKanwisher_label-{lab}_mask.nii.gz"
                            for key, _, _, _, lab in ROIS}}
    for sub in SUBJECTS:
        layers[f"task_sub{sub}"] = {
            key: f"{_mni(sub)}-fLocVisionTask_label-{lab}_mask.nii.gz"
            for key, _, _, _, lab in ROIS}
    return {"layers": layers}


def _flatten(tree):
    if isinstance(tree, str):
        yield tree
    else:
        for value in tree.values():
            yield from _flatten(value)


def task_sources():
    return {"runs": dict(TASK_RUNS), "sidecar": TASK_SIDECAR}


def fetch_list(entries=(*SUBJECTS, GROUP)):
    """Every path or pattern needed by the selected entries, and by the task schematic."""
    out = list(_flatten(task_sources()))
    for entry in entries:
        out.extend(_flatten(group_sources() if entry == GROUP else subject_sources(entry)))
    return sorted(set(out))


def resolve(root, pattern):
    """The one file matching `pattern` under `root` (an error if none or several)."""
    root = Path(root)
    if "*" not in pattern:
        return root / pattern
    hits = sorted(root.glob(pattern))
    if len(hits) != 1:
        raise FileNotFoundError(f"{pattern}: {len(hits)} matches, expected one")
    return hits[0]


def resolve_tree(root, tree):
    """`tree` with every pattern resolved to a Path."""
    if isinstance(tree, str):
        return resolve(root, tree)
    return {k: resolve_tree(root, v) for k, v in tree.items()}
