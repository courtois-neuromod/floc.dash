"""The task schematic's data (`data/task.json`): the block sequence of two real runs and the
acquisition facts of their BOLD sidecar."""

import json
from pathlib import Path

import pandas as pd


def run_blocks(events_tsv):
    """[{onset, duration, category, subcategory, targets}] of one run's events.tsv, one per
    block. A baseline block has a single `rest` row and lasts until the next block."""
    ev = pd.read_csv(events_tsv, sep="\t")
    ev = ev[ev["trial_type"].isin(["stimuli", "rest"])]
    blocks = []
    for _, rows in ev.groupby("block", sort=True):
        first = rows.iloc[0]
        sub = first["subcategory"]
        blocks.append({"onset": round(float(rows["onset"].min()), 2),
                       "end": float(rows["offset"].max()) if rows["offset"].notna().all()
                       else None,
                       "category": str(first["category"]),
                       "subcategory": None if pd.isna(sub) else str(sub),
                       "n_images": int((rows["trial_type"] == "stimuli").sum()),
                       "targets": int(rows["target"].fillna(False).astype(bool).sum())})
    for block, nxt in zip(blocks, blocks[1:] + [None]):
        end = block.pop("end")
        if end is None:
            end = nxt["onset"] if nxt else block["onset"] + 6.0
        block["duration"] = round(end - block["onset"], 2)
    return blocks


def task_json(runs, sidecar, out_path):
    side = json.loads(Path(sidecar).read_text())
    shape = side.get("dcmmeta_shape") or [None] * 4
    content = {
        "source": "sub-01, ses-001",
        "tr_s": side["RepetitionTime"], "n_volumes": shape[3],
        "run_s": round(side["RepetitionTime"] * shape[3], 1) if shape[3] else None,
        "echo_time_s": side.get("EchoTime"), "flip_angle": side.get("FlipAngle"),
        "multiband": side.get("MultibandAccelerationFactor"),
        "scanner": f"{side.get('Manufacturer', 'Siemens')} {side.get('ManufacturersModelName', '')}"
                   .strip(),
        "field_t": side.get("MagneticFieldStrength"),
        "runs": {name: run_blocks(path) for name, path in runs.items()},
    }
    Path(out_path).write_text(json.dumps(content, indent=1) + "\n")
    return content
