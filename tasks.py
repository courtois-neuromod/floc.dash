"""floc.dash tasks: fetch the fLoc ROIs and maps, build the entries, assemble the static site."""

import json
import shutil
import subprocess
from pathlib import Path

from invoke import task


def _cfg(c, key):
    return dict(c.config.get(key) or {})


def _entries(c, entry=None):
    if entry:
        return [e.strip().removeprefix("sub-") for e in str(entry).split(",") if e.strip()]
    return [str(e) for e in _cfg(c, "build").get("entries", [])]


def _datalad(args, cwd):
    return subprocess.run(["datalad", *args], cwd=cwd, capture_output=True, text=True)


@task(help={"entry": "Comma-separated entries (01, 02, 03, group; default: build.entries)."})
def fetch(c, entry=None):
    """
    Clone cneuromod.all at cneuromod.ref into source_data/, install the four subdatasets, get
    the files of the selected entries, the MNI template and fsaverage; write MANIFEST.json.

    Stops with the list of files that could not be retrieved (needs CNeuroMod credentials).
    """
    from airoh.provenance import record_sources

    from analysis.sources import SUBDATASETS, fetch_list

    cfg = _cfg(c, "cneuromod")
    root = Path(cfg["dir"])
    if not (root / ".git").exists():
        print(f"📥 cloning {cfg['url']} into {root}")
        root.parent.mkdir(parents=True, exist_ok=True)
        c.run(f"datalad clone {cfg['url']} {root}")
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True,
                          text=True).stdout.strip()
    if not head.startswith(cfg["ref"]):
        c.run(f"git -C {root} checkout -q {cfg['ref']}")
    for sub in SUBDATASETS:
        if not (root / sub / ".git").exists():
            res = _datalad(["get", "-n", sub], root)
            if res.returncode:
                raise SystemExit(f"❌ cannot install {sub}:\n{res.stderr}")
    files = []
    for pattern in fetch_list(_entries(c, entry)):
        hits = sorted(root.glob(pattern)) if "*" in pattern else [root / pattern]
        if not hits:
            raise SystemExit(f"❌ no file matches {pattern}")
        files.extend(str(p.relative_to(root)) for p in hits)
    print(f"📥 datalad get: {len(files)} files")
    res = _datalad(["get", "-J", str(cfg.get("jobs", 4)), *files], root)
    missing = [f for f in files if not (root / f).exists()]
    if missing:
        Path(".fetch_failures.json").write_text(json.dumps(missing, indent=1))
        raise SystemExit(f"❌ {len(missing)} files could not be retrieved (CNeuroMod credentials?):"
                         f"\n  " + "\n  ".join(missing[:20]) + f"\n{res.stderr[-2000:]}")
    fetch_public(c)
    record_sources(c)


@task
def fetch_public(c):
    """
    Download the 1 mm MNI152NLin2009cAsym T1 (TemplateFlow) and fsaverage (nilearn) into
    source_data/nilearn/. No-op if cached.
    """
    from cndash.lanes.parcel_labels import fetch_template
    from nilearn.datasets import load_fsaverage, load_fsaverage_data

    data_dir = Path(_cfg(c, "files")["fsaverage"]["output_dir"])
    print(f"📥 template T1: {fetch_template(data_dir)}")
    load_fsaverage("fsaverage", data_dir=str(data_dir))
    load_fsaverage_data("fsaverage", data_type="sulcal", data_dir=str(data_dir))
    print(f"📥 fsaverage: {data_dir}")


def _template_t1(c):
    from cndash.lanes.parcel_labels import TEMPLATE_NAME

    hits = sorted(Path(_cfg(c, "files")["template_t1"]["output_dir"]).rglob(TEMPLATE_NAME))
    if not hits:
        raise SystemExit("❌ MNI template missing: run `invoke fetch-public`")
    return hits[0]


@task(help={"entry": "Comma-separated entries (01, 02, 03, group; default: build.entries)."})
def run_entries(c, entry=None):
    """
    Build the data of each entry into site.dir/data/<id>/, then data/task.json (the task
    schematic) and data/index.json.
    """
    from analysis.build import build_entry, write_index
    from analysis.sources import resolve_tree, task_sources
    from analysis.task import task_json

    build = _cfg(c, "build")
    build["nilearn_dir"] = _cfg(c, "files")["fsaverage"]["output_dir"]
    root = Path(_cfg(c, "cneuromod")["dir"])
    data = Path(_cfg(c, "site")["dir"]) / "data"
    entries = _entries(c, entry)
    data.mkdir(parents=True, exist_ok=True)
    src = resolve_tree(root, task_sources())
    task_json(src["runs"], src["sidecar"], data / "task.json")
    template = _template_t1(c) if "group" in entries else None
    for e in entries:
        print(f"🧠 {e}")
        build_entry(e, root, data, build, template_t1=template)
    built = [e for e in _entries(c) if (data / _entry_dir(e) / "entry.json").is_file()]
    write_index(data, built)
    print(f"✅ {len(built)} entries in {data}/index.json")


def _entry_dir(e):
    return "group" if e == "group" else f"sub-{e}"


@task
def run_site(c):
    """
    Copy the page sources (site/) and brainsprite.js into site.dir, next to data/.
    """
    from analysis.site import assemble

    site = _cfg(c, "site")
    out = assemble(site["src"], site["dir"])
    print(f"✅ site in {out}")


@task(help={"entry": "Comma-separated entries (default: build.entries)."})
def run(c, entry=None):
    """
    Build everything: the entries, then the site, then the provenance record.
    """
    from airoh.provenance import record_run

    run_entries(c, entry)
    run_site(c)
    record_run(c, tasks="run-entries,run-site")


@task
def serve(c, port=None):
    """
    Serve site.dir over http (the label sprites must be read from the same origin).
    """
    site = _cfg(c, "site")
    port = int(port or site.get("port", 8000))
    print(f"🌐 http://localhost:{port}/")
    c.run(f"python -m http.server {port} --directory {site['dir']}", pty=True)


@task
def verify_site(c):
    """
    Check the built site: size budget, no external URLs in the page, every file named by
    every entry.json present, all three views per entry.
    """
    from analysis.site import check_site

    site = _cfg(c, "site")
    problems = check_site(site["dir"], int(site.get("max_bytes", 40_000_000)))
    for p in problems:
        print(f"❌ {p}")
    if problems:
        raise SystemExit(1)
    print("✅ site checks passed")


@task
def clean(c):
    """
    Remove the built site (output_data/site). source_data/ is left alone.
    """
    out = Path(_cfg(c, "site")["dir"])
    if out.exists():
        shutil.rmtree(out)
        print(f"🧹 removed {out}")


@task(help={
    "skip": "Comma-separated check names to skip.",
    "strict": "Treat warnings as failures.",
})
def verify(c, skip=None, strict=False):
    """
    Check that the code, config, data and docs still agree, then check the built site.
    """
    from airoh.verify import verify as airoh_verify

    airoh_verify(c, skip=skip, strict=strict)
    verify_site(c)
