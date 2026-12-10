"""Build the data of every entry (sub-01, sub-02, sub-03, group) into the site's `data/` folder.

Per entry: three backgrounds (volume `bg.webp`, `surf_bg.webp`, `flat_bg.webp`), and for each
layer set and t-map one picture per view; `entry.json` lists them with the ROI facts.
`data/index.json` lists the entries. Read-only on `source_data/`.
"""

import json
from pathlib import Path

import numpy as np
from brainsprite import save_label_sprite
from cndash.bundle.paths import atomic_output
from cndash.lanes.surface import parcel_centers, picture_volume, surface_sprite
from PIL import Image

from analysis import flat as flatmod
from analysis import surface as surfmod
from analysis import volume as volmod
from analysis.layers import build_layer
from analysis.sources import (
    CONTRASTS,
    GROUP,
    RETINO,
    ROIS,
    SUBJECTS,
    group_sources,
    resolve_tree,
    subject_sources,
)

ROI_COLORS = {"FFA": "#ef4444", "OFA": "#f59e0b", "pSTS": "#facc15",
              "PPA": "#22c55e", "OPA": "#14b8a6", "MPA": "#84cc16",
              "EBA": "#60a5fa", "V1": "#e879f9", "V2": "#c084fc", "V3": "#a78bfa"}
ROI_INFO = {key: {"name": name, "category": cat, "full_name": full}
            for key, name, cat, full, _ in ROIS}
ROI_INFO.update({key: {"name": key, "category": "retinotopy", "full_name": full}
                 for key, full in RETINO})
ROI_KEYS = [r[0] for r in ROIS]
RETINO_KEYS = [r[0] for r in RETINO]

LAYER_SETS = {
    "task": ("Task ROIs", ROI_KEYS,
             "The released fLoc ROIs (anat/atlases fLocVisionTask): top voxels by t-score of the "
             "smoothed GLM within each enlarged Kanwisher group parcel."),
    "unsmooth": ("Unsmoothed ROIs", ROI_KEYS,
                 "The same procedure on the unsmoothed GLM, keeping a smaller fraction "
                 "(ratio 0.3) of each parcel (floc/rois task-derived)."),
    "kanwisher": ("Kanwisher parcels", ROI_KEYS,
                  "The Kanwisher-lab group parcels, warped to this space: the spatial priors "
                  "of the ROIs."),
    "retino": ("V1-V3 (retinotopy)", RETINO_KEYS,
               "Early visual areas from the CNeuroMod retinotopy dataset (neuropythy), shown "
               "for reference: not derived from fLoc."),
}
GROUP_SETS = {
    "kanwisher": ("Kanwisher parcels", ROI_KEYS,
                  "The Kanwisher-lab group parcels in MNI152NLin2009cAsym."),
    **{f"task_sub{s}": (f"Task ROIs, sub-{s}", ROI_KEYS,
                        f"sub-{s}'s task ROIs, warped to MNI152NLin2009cAsym.")
       for s in SUBJECTS},
}
CONTRAST_LABELS = {"faces": "Faces > others", "places": "Places > others",
                   "bodies": "Bodies > others", "characters": "Characters > others",
                   "objects": "Objects > others"}
BG_WEBP_QUALITY = 85


def _save_gray(gray, path):
    with atomic_output(path) as tmp:
        Image.fromarray(gray, "L").save(tmp, format="WEBP", quality=BG_WEBP_QUALITY, method=6)


def _save_picture_labels(picture, path, n):
    """A label picture (0 = none, 1..n) as a lossless one-slice label sprite."""
    if picture.min() < 0 or picture.max() > n:
        raise ValueError(f"{path.name}: labels outside 0..{n}")
    with atomic_output(path) as tmp:
        save_label_sprite(picture_volume(picture.astype(np.int32), np.int32),
                          output_sprite=str(tmp), relabel=False)
    from cndash.bundle.format import unpack_labels

    back = unpack_labels(np.asarray(Image.open(path).convert("RGBA"))) + 1
    if not np.array_equal(back, picture):
        raise ValueError(f"{path.name} does not decode to the label picture")


def _entry_inputs(entry, root, template_t1):
    if entry == GROUP:
        src = resolve_tree(root, group_sources())
        return {"src": src, "sets": GROUP_SETS, "t1": template_t1, "hemis": None,
                "mesh": "fsaverage", "space": "MNI152NLin2009cAsym", "tmaps": {},
                "svg": None}
    src = resolve_tree(root, subject_sources(entry))
    return {"src": src, "sets": LAYER_SETS, "t1": src["t1"], "hemis": None,
            "mesh": "fsnative", "space": "T1w", "tmaps": src["tmaps"],
            "svg": src["overlays_svg"]}


def build_entry(entry, root, out_dir, cfg, template_t1=None, log=print):
    """Write data/<entry>/ and return its entry.json content."""
    out = Path(out_dir) / entry_id(entry)
    out.mkdir(parents=True, exist_ok=True)
    inp = _entry_inputs(entry, root, template_t1)
    src = inp["src"]
    if entry == GROUP:
        hemis = surfmod.fsaverage_hemis("fsaverage", data_dir=cfg.get("nilearn_dir"))
    else:
        hemis = surfmod.native_hemis(src)

    # layer sets: one dseg each (all on the functional grid of the entry)
    dsegs = {}
    for key, (_, keys, _) in inp["sets"].items():
        dsegs[key] = build_layer(src["layers"][key], keys)
    grid = next(iter(dsegs.values()))[0]

    log(f"  {entry}: volume background")
    views = {"volume": volmod.write_volume_background(volmod.load(inp["t1"]), grid, out)}

    log(f"  {entry}: surface montage ({inp['mesh']})")
    gray, sindex = surfmod.montage(hemis, dpi=int(cfg.get("surface_dpi", 150)))
    _save_gray(gray, out / "surf_bg.webp")
    views["surface"] = {"bg_file": "surf_bg.webp", **surfmod.view_block(gray, inp["mesh"])}

    log(f"  {entry}: flat map")
    fp = flatmod.FlatPicture(hemis, int(cfg.get("flat_height_px", flatmod.FLAT_HEIGHT_PX)))
    _save_gray(fp.background({h: hemis[h].sulc for h in hemis}), out / "flat_bg.webp")
    views["flat"] = {"bg_file": "flat_bg.webp",
                     "sprite": surface_sprite(*fp.shape), "mesh": inp["mesh"]}
    if inp["svg"] is not None:
        outlines, size = flatmod.svg_outlines(inp["svg"], ROI_KEYS + RETINO_KEYS)
        lines = flatmod.outlines_to_pixels(outlines, size, fp.shape)
        (out / "flat_outlines.json").write_text(json.dumps(lines, separators=(",", ":")))
        views["flat"]["outlines_file"] = "flat_outlines.json"
        views["flat"]["outlines"] = sorted(lines)

    layers = []
    flats = []
    for key, (label, keys, about) in inp["sets"].items():
        log(f"  {entry}: layer {key}")
        dseg, facts = dsegs[key]
        n = len(keys)
        volmod.write_label_png(dseg, out / f"labels_{key}.png", n)
        vertex = surfmod.project(dseg, hemis, "label")
        surf = np.where(sindex > 0, surfmod.face_values(vertex, hemis, "label")[sindex], 0)
        _save_picture_labels(surf, out / f"surf_labels_{key}.png", n)
        flat = fp.labels(vertex)
        flats.append(flat)
        _save_picture_labels(flat, out / f"flat_labels_{key}.png", n)
        s_centers = parcel_centers(surf, n)
        f_centers = parcel_centers(flat, n)
        rois = []
        for i, fact in enumerate(facts):
            rois.append({**fact, **ROI_INFO[fact["key"]], "color": ROI_COLORS[fact["key"]],
                         "surface_center": s_centers[i], "flat_center": f_centers[i],
                         "n_vertices": int(sum((vertex[h] == i + 1).sum() for h in vertex))})
        layers.append({"key": key, "label": label, "about": about,
                       "files": {"volume": f"labels_{key}.png",
                                 "surface": f"surf_labels_{key}.png",
                                 "flat": f"flat_labels_{key}.png"},
                       "rois": rois})
    # the viewer opens the flat map on the occipito-temporal cortex: every ROI of every layer set
    zoom = flatmod.zoom_window(flats, int(cfg.get("flat_zoom_margin_px", 24)))
    if zoom is not None:
        views["flat"]["zoom"] = zoom

    tmaps = []
    for contrast, path in inp["tmaps"].items():
        log(f"  {entry}: t-map {contrast}")
        img = volmod.resample_like(volmod.load(path), grid)
        data = np.asarray(img.dataobj, dtype=np.float64)
        clip = volmod.t_clip(data)
        floor = float(cfg.get("t_floor", volmod.T_FLOOR))
        volmod.write_value_png(volmod.quantize(data, clip, floor), out / f"tmap_{contrast}.png")
        vertex = surfmod.project(img, hemis, "value")
        surf = np.where(sindex > 0, surfmod.face_values(vertex, hemis, "value")[sindex], np.nan)
        volmod.write_value_png(volmod.quantize(surf, clip, floor),
                               out / f"surf_tmap_{contrast}.png")
        volmod.write_value_png(volmod.quantize(fp.interpolate(vertex), clip, floor),
                               out / f"flat_tmap_{contrast}.png")
        tmaps.append({"key": contrast, "label": CONTRAST_LABELS[contrast], "clip": clip,
                      "floor": floor,
                      "files": {"volume": f"tmap_{contrast}.png",
                                "surface": f"surf_tmap_{contrast}.png",
                                "flat": f"flat_tmap_{contrast}.png"}})

    content = {"id": entry_id(entry), "label": entry_label(entry), "space": inp["space"],
               "views": views, "layers": layers, "tmaps": tmaps}
    (out / "entry.json").write_text(json.dumps(content, indent=1) + "\n")
    return content


def entry_id(entry):
    return "group" if entry == GROUP else f"sub-{entry}"


def entry_label(entry):
    return "Group (MNI)" if entry == GROUP else f"sub-{entry}"


def write_index(out_dir, entries):
    index = {"entries": [{"id": entry_id(e), "label": entry_label(e)} for e in entries],
             "contrasts": list(CONTRASTS)}
    (Path(out_dir) / "index.json").write_text(json.dumps(index, indent=1) + "\n")
    return index
