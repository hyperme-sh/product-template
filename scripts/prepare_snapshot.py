"""Prepare a bounded, unpublished source tree without bundled dependencies."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import tomllib
import tarfile
import zipfile

SECRET_PATTERNS = (
    rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    rb"gh[pousr]_[A-Za-z0-9]{30,}",
    rb"github_pat_[A-Za-z0-9_]{30,}",
    rb"AccountKey=[A-Za-z0-9+/]{40,}={0,2}",
    rb"(?:postgres(?:ql)?|https?)://[^\s/:]+:[^\s/@]+@",
)


def scan(name: str, data: bytes) -> None:
    if any(re.search(pattern, data) for pattern in SECRET_PATTERNS):
        raise ValueError(f"credential-shaped content in {name}")


def prepare(root: Path, output: Path) -> dict:
    if output.exists():
        raise ValueError("output must not exist")
    project = tomllib.loads((root / "pyproject.toml").read_text())
    lock = tomllib.loads((root / "uv.lock").read_text())
    files = {}
    for path in sorted((root / "src").rglob("*")):
        if "__pycache__" in path.parts:
            continue
        if path.is_symlink():
            raise ValueError("source symlinks are not allowed")
        if path.is_file():
            if path.suffix != ".py":
                raise ValueError(f"unreviewed source file: {path.name}")
            files[path.relative_to(root).as_posix()] = path.read_bytes()
    if not files:
        raise ValueError("runtime source is missing")
    config = (root / "pyproject.toml").read_text()
    config, count = re.subn(
        r'(\[tool\.hatch\.build\.targets\.sdist\]\n)include = \[[^\n]*\]',
        r'\1include = ["/src", "/pyproject.toml", "/uv.lock", "/README.md", "/CONTRIBUTING.md", "/distribution.json", "/LICENSE", "/NOTICE"]',
        config,
    )
    if count != 1:
        raise ValueError("sdist boundary was not recognized")
    files["pyproject.toml"] = config.encode()
    files["uv.lock"] = (root / "uv.lock").read_bytes()
    for name in ("README.md", "CONTRIBUTING.md"):
        files[name] = (root / "distribution" / name).read_bytes()
    for name in ("LICENSE", "NOTICE"):
        files[name] = (root / name).read_bytes()
    inventory = json.loads((root / "licenses/review.json").read_text())
    declared = {
        (row["name"].lower(), row["version"]): row["declared_license"]
        for row in inventory["distributions"]
    }
    manifest = {
        "schema_version": 1,
        "anonymous_install": "qualified in anonymous package CI",
        "owner_license": "Apache-2.0; see LICENSE and NOTICE",
        "required_notices": "See the owner NOTICE and the license texts supplied by each upstream distribution.",
        "requirements": project["project"]["dependencies"],
        "build_requirements": project["build-system"]["requires"],
        "dependencies": [
            {"name": item["name"], "version": item.get("version"),
             "source": item.get("source"),
             "visibility": "public exact-source dependency; qualified in anonymous CI" if "git" in item.get("source", {}) else "registry or local; not independently verified",
             "license": declared.get((item["name"].lower(), item.get("version")), "see upstream distribution license texts")}
            for item in lock["package"]
        ],
        "files": {name: hashlib.sha256(data).hexdigest() for name, data in sorted(files.items())},
        "scan": "bounded credential-pattern scan; not a claim of complete secret detection",
    }
    files["distribution.json"] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    for name, data in files.items():
        scan(name, data)
    output.mkdir(parents=True)
    for name, data in files.items():
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return manifest


def verify_artifacts(source: Path, dist: Path) -> None:
    expected = {p.relative_to(source).as_posix(): p.read_bytes()
                for p in source.rglob("*") if p.is_file()}
    wheel, = dist.glob("*.whl")
    with zipfile.ZipFile(wheel) as archive:
        for name in archive.namelist():
            scan(name, archive.read(name))
    archive_path, = dist.glob("*.tar.gz")
    with tarfile.open(archive_path) as archive:
        members = [m for m in archive.getmembers() if not m.isdir()]
        actual = {}
        for member in members:
            name = member.name.partition("/")[2]
            if not member.isfile() or name in actual:
                raise ValueError("invalid snapshot archive member")
            data = archive.extractfile(member).read()
            scan(name, data)
            actual[name] = data
        actual.pop("PKG-INFO", None)
        if actual != expected:
            raise ValueError("snapshot archive differs from reviewed source tree")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--verify-dist", type=Path)
    args = parser.parse_args()
    if args.verify_dist:
        verify_artifacts(args.output, args.verify_dist)
    else:
        prepare(Path(__file__).resolve().parents[1], args.output)
