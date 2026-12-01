"""Build source and optional data bundles for Kaggle Datasets."""

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]


def files_under(directory):
    return sorted(
        path for path in directory.rglob("*")
        if path.is_file() and not path.is_symlink()
        and not any(part.startswith(".") or part == "__pycache__"
                    for part in path.relative_to(directory).parts)
        and path.suffix not in {".pyc", ".pyo"}
    )


def digest_file(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_bundle(output, entries, kind):
    hashes = {}
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for name, path in sorted(entries.items()):
            entry = ZipInfo(name)
            entry.compress_type = ZIP_DEFLATED
            with path.open("rb") as source, archive.open(entry, "w", force_zip64=True) as target:
                digest = hashlib.sha256()
                for block in iter(lambda: source.read(1024 * 1024), b""):
                    digest.update(block)
                    target.write(block)
            hashes[name] = digest.hexdigest()
        identity = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()
        manifest = {"package": "god-model", "kind": kind, "sha256": identity, "files": hashes}
        archive.writestr(ZipInfo(f"god-model-{kind}-manifest.json"), json.dumps(manifest, indent=2) + "\n")


def pack(dist, data=None):
    sources = [ROOT / name for name in ("pyproject.toml", "uv.lock", "README.md")]
    for directory in ("god_model", "configs", "scripts"):
        sources.extend(files_under(ROOT / directory))
    artifacts = {"god-model-src.zip": ("src", {path.relative_to(ROOT).as_posix(): path for path in sources})}
    if data is not None:
        if not data.is_dir():
            raise ValueError(f"Data directory does not exist: {data}")
        entries = {path.relative_to(data).as_posix(): path for path in files_under(data)}
        if not entries or "god-model-data-manifest.json" in entries:
            raise ValueError("Data directory is empty or contains the reserved bundle manifest")
        if dist.resolve().is_relative_to(data.resolve()):
            raise ValueError("Output directory must be outside the data directory")
        artifacts["god-model-data.zip"] = ("data", entries)
    dist.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dist) as temp:
        stage = Path(temp)
        for name, (kind, entries) in artifacts.items():
            write_bundle(stage / name, entries, kind)
        return [path.replace(dist / path.name) for path in sorted(stage.iterdir())]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, default=ROOT / "dist")
    parser.add_argument("--data", type=Path, help="Explicit directory to include in a separate dataset bundle")
    args = parser.parse_args()
    try:
        for path in pack(args.dist, args.data):
            print(f"{path}  sha256={digest_file(path)}")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
