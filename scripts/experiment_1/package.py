"""Build a private allowlisted transfer from the working tree, even before a Git commit."""

import argparse
import hashlib
import io
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
import time
from pathlib import Path

from src.conditional_arguments.runtime import BASE, PACKAGE, TUTORIAL, code_files
from src.conditional_arguments.sources import NAMES


def members(with_data):
    paths = [
        *code_files(),
        Path("scripts/experiment_1/parallel.py"),
        Path("scripts/experiment_1/parallel.sh"),
        *PACKAGE.glob("fixtures/*.json"),
        PACKAGE / "fixtures/november_2022.csv",
        *TUTORIAL.glob("images/*.svg"),
        TUTORIAL / "README.md",
        TUTORIAL / "HAIC.md",
        TUTORIAL / "slides/experiment_1_overview.pptx",
        TUTORIAL / "practice_inputs.zip",
        *Path("tests/conditional_arguments").glob("*.py"),
        Path("notes/archive/retired_ideas/03_conditional_arguments/writeups/v2/03_conditional_arguments_computational.md"),
        Path("notes/archive/retired_ideas/reference/shared_protocol.md"),
        Path("README.md"),
        Path("LICENSE"),
        Path(".gitignore"),
    ]
    if with_data:
        paths.extend(Path("data") / f"{name}.parquet" for name in NAMES)
    return sorted(paths)


def content(path):
    if path.is_symlink() or not path.resolve().is_relative_to(Path.cwd()):
        raise ValueError(f"Expected a regular file under the repository root: {path}")
    data = path.read_bytes()
    if path.suffix == ".parquet" and not (data.startswith(b"PAR1") and data.endswith(b"PAR1")):
        raise ValueError(f"Materialize {path} before packing. Check Git LFS.")
    if path.suffix == ".ipynb":
        # A previously executed notebook can contain private article text or prompts.
        book = json.loads(data)
        book["metadata"] = {}
        for cell in book["cells"]:
            cell.pop("attachments", None)
            cell["metadata"] = {}
            if cell["cell_type"] == "code":
                cell.update(outputs=[], execution_count=None)
        data = (json.dumps(book, ensure_ascii=False, indent=1) + "\n").encode()
    return data


def add(archive, name, data):
    item = tarfile.TarInfo(name)
    # TarInfo defaults to 1970. A later ZIP export cannot represent that date.
    item.mtime = int(time.time())
    item.mode = 0o700 if name.endswith(".sh") else 0o600
    item.size = len(data)
    archive.addfile(item, io.BytesIO(data))


def package(with_data=True, folder=BASE):
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / ("haic-private.tar.gz" if with_data else "haic-code.tar.gz")
    commit = "unavailable"
    if shutil.which("git"):
        result = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True)
        if result.returncode == 0:
            commit = result.stdout.strip()
    hashes = {}
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        path = Path(tmp) / dest.name
        with tarfile.open(path, "w:gz", compresslevel=1) as archive:
            for source in members(with_data):
                data = content(source)
                hashes[str(source)] = hashlib.sha256(data).hexdigest()
                add(archive, str(source), data)
            info = dict(base_revision=commit, includes_articles=with_data, sha256=hashes)
            add(archive, "experiment_1_source.json", json.dumps(info, indent=2).encode())
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        path.chmod(0o600)
        path.replace(dest)
        checksum = Path(tmp) / (dest.name + ".sha256")
        checksum.write_text(f"{digest}  {dest.name}\n")
        checksum.chmod(0o600)
        checksum.replace(folder / checksum.name)
    return dest


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--code-only", action="store_true", help="Omit all nine private extracts")
    args = parser.parse_args()
    print(package(with_data=not args.code_only))
