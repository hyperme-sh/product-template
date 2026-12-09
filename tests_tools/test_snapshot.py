import importlib.util
from pathlib import Path
import shutil
import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("prepare_snapshot", ROOT / "scripts/prepare_snapshot.py")
snapshot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(snapshot)


def test_snapshot_excludes_private_material_and_preserves_runtime(tmp_path):
    target = tmp_path / "snapshot"
    result = snapshot.prepare(ROOT, target)
    assert not any(target.rglob("*.whl"))
    assert not (target / "tests_artifacts").exists()
    assert not (target / ".github").exists()
    assert not (target / "releases").exists()
    assert (target / "CONTRIBUTING.md").is_file()
    assert result["owner_license"].startswith("Apache-2.0")
    inventory = {item["name"]: item for item in result["dependencies"]}
    assert inventory["faker"]["license"] == "MIT License"
    assert (target / "LICENSE").read_bytes() == (ROOT / "LICENSE").read_bytes()
    assert (target / "NOTICE").read_bytes() == (ROOT / "NOTICE").read_bytes()
    for path in (ROOT / "src").rglob("*.py"):
        assert (target / path.relative_to(ROOT)).read_bytes() == path.read_bytes()


@pytest.mark.parametrize("content", [
    b"-----BEGIN PRIVATE KEY-----", b"ghp_" + b"x" * 36,
    b"postgresql://owner:secret@database/db",
])
def test_rejects_credential_patterns(content):
    with pytest.raises(ValueError, match="credential-shaped"):
        snapshot.scan("sample.py", content)


def test_rejects_unreviewed_source_and_symlinks(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    for name in ("pyproject.toml", "uv.lock"):
        shutil.copy(ROOT / name, root / name)
    shutil.copytree(ROOT / "src", root / "src", ignore=shutil.ignore_patterns("__pycache__"))
    unwanted = root / "src/private.whl"
    unwanted.write_bytes(b"private")
    with pytest.raises(ValueError, match="unreviewed"):
        snapshot.prepare(root, tmp_path / "output")
    unwanted.unlink()
    (root / "src/link.py").symlink_to(ROOT / "pyproject.toml")
    with pytest.raises(ValueError, match="symlinks"):
        snapshot.prepare(root, tmp_path / "output")


def test_built_archive_cannot_add_private_files(tmp_path):
    import io
    import tarfile
    import zipfile
    source = tmp_path / "source"
    source.mkdir()
    (source / "public.py").write_text("value = 1\n")
    dist = tmp_path / "dist"
    dist.mkdir()
    with zipfile.ZipFile(dist / "sample.whl", "w") as archive:
        archive.writestr("public.py", "value = 1\n")
    def build(extra):
        with tarfile.open(dist / "sample.tar.gz", "w:gz") as archive:
            for name, content in {"public.py": b"value = 1\n", **extra}.items():
                member = tarfile.TarInfo("sample/" + name)
                member.size = len(content)
                archive.addfile(member, io.BytesIO(content))
    build({})
    snapshot.verify_artifacts(source, dist)
    build({"private.whl": b"not allowed"})
    with pytest.raises(ValueError, match="differs"):
        snapshot.verify_artifacts(source, dist)
