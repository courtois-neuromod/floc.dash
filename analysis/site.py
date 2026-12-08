"""Assemble the static site and check it.

The site is `site/` (page, styles, scripts, font) plus `brainsprite.js` from the pinned
brainsprite package (as cndash's player does) plus the `data/` written by `run-entries`.
"""

import json
import re
import shutil
from pathlib import Path

from cndash.player.build import brainsprite_js_path, brainsprite_version

VIEWS = ("volume", "surface", "flat")


def assemble(src, out):
    """Copy `src` into `out` (keeping out/data), add brainsprite.js; return `out`."""
    src, out = Path(src), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for item in out.iterdir():
        if item.name == "data":
            continue
        shutil.rmtree(item) if item.is_dir() else item.unlink()
    for item in src.iterdir():
        if item.name.startswith("."):
            continue
        dest = out / item.name
        shutil.copytree(item, dest) if item.is_dir() else shutil.copyfile(item, dest)
    shutil.copyfile(brainsprite_js_path(), out / "brainsprite.js")
    (out / "build.json").write_text(json.dumps({"brainsprite": brainsprite_version()}) + "\n")
    return out


# Something the page would load from another origin (links to other sites are fine).
URL = re.compile(r"""src\s*=\s*["'](?:https?:)?//|url\(\s*["']?(?:https?:)?//|"""
                 r"""<link[^>]*href\s*=\s*["'](?:https?:)?//|"""
                 r"""(?:fetch|import)\s*\(\s*["'](?:https?:)?//|from\s+["'](?:https?:)?//""")


def entry_files(entry):
    """Every file an entry.json names (relative to its directory)."""
    files = [v["bg_file"] for v in entry["views"].values()]
    flat = entry["views"].get("flat", {})
    if flat.get("outlines_file"):
        files.append(flat["outlines_file"])
    for group in (entry["layers"], entry["tmaps"]):
        for item in group:
            files.extend(item["files"].values())
    return files


def check_site(site_dir, max_bytes):
    """A list of problems (empty when the site is fine)."""
    site = Path(site_dir)
    problems = []
    if not (site / "index.html").is_file():
        return [f"{site}/index.html missing (run `invoke run-site`)"]
    if not (site / "brainsprite.js").is_file():
        problems.append("brainsprite.js missing")
    total = sum(p.stat().st_size for p in site.rglob("*") if p.is_file())
    if total > max_bytes:
        problems.append(f"site is {total / 1e6:.1f} MB, budget {max_bytes / 1e6:.1f} MB")
    for page in [*site.glob("*.html"), *site.glob("css/*.css"), *site.glob("js/*.js")]:
        if URL.search(page.read_text()):
            problems.append(f"{page.relative_to(site)} loads something from another origin")
    index_path = site / "data" / "index.json"
    if not index_path.is_file():
        return [*problems, "data/index.json missing (run `invoke run-entries`)"]
    index = json.loads(index_path.read_text())
    if not index["entries"]:
        problems.append("data/index.json lists no entry")
    for item in index["entries"]:
        folder = site / "data" / item["id"]
        entry = json.loads((folder / "entry.json").read_text())
        missing_views = [v for v in VIEWS if v not in entry["views"]]
        if missing_views:
            problems.append(f"{item['id']}: no {', '.join(missing_views)} view")
        for name in entry_files(entry):
            if not (folder / name).is_file():
                problems.append(f"{item['id']}: {name} missing")
    return problems
