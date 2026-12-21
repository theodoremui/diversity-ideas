"""Copy an immutable snapshot, never a changing SQLite file or staging area."""

import os
import shutil
import tempfile
from pathlib import Path

from .snapshot_export import verify_snapshot
from .progress_store import Store, checksum, size, space


def check_mount(mount: Path, archive: Path):
    if not mount.is_dir() or not mount.is_mount():
        raise ValueError(f"Specify a mounted volume root. No drive mounted at {mount}.")
    if mount.stat().st_dev == archive.stat().st_dev or mount == Path("/"):
        raise ValueError("Choose a mounted drive separate from the working archive.")


def copy_verified(snapshot: Path, folder: Path):
    snapshot = snapshot.resolve(strict=True)
    folder = folder.resolve()
    if folder.is_relative_to(snapshot):
        raise ValueError("Backup destination cannot be inside its source")
    snapshot_id = verify_snapshot(snapshot)
    dest = folder / snapshot_id
    if dest.exists():
        if dest.is_symlink() or verify_snapshot(dest) != snapshot_id:
            raise ValueError(f"Existing backup does not match {snapshot_id}")
        return dest
    space(folder, size(snapshot))
    with tempfile.TemporaryDirectory(dir=folder, prefix=".partial-") as tmp:
        temp = Path(tmp) / "copy"
        temp.mkdir()
        for path in sorted(snapshot.rglob("*")):
            if path.is_symlink():
                raise ValueError("Unexpected link in snapshot")
            if not path.is_file():
                continue
            target = temp / path.relative_to(snapshot)
            target.parent.mkdir(parents=True, exist_ok=True)
            space(folder, path.stat().st_size)
            with path.open("rb") as src, target.open("xb") as out:
                shutil.copyfileobj(src, out, 1024**2)
                out.flush()
                os.fsync(out.fileno())
            if checksum(target) != checksum(path):
                raise ValueError(f"Copy verification failed for {path.name}")
        if verify_snapshot(temp) != snapshot_id:
            raise ValueError("Destination manifest differs from source")
        temp.rename(dest)
    return dest


def backup(store: Store, mount: Path):
    mount = mount.expanduser().resolve()
    check_mount(mount, store.root)
    source = store.root / "current"
    if not source.is_dir():
        raise ValueError("Run validate to create a snapshot before backup")
    folder = mount / (
        "news_2010_2026" if store.get("desk") == "news" else "opinions_2010_2026"
    )
    if folder.is_symlink():
        raise ValueError("Backup directory must be on the specified drive")
    folder.mkdir(exist_ok=True)
    destination = copy_verified(source, folder)
    print(f"Verified all snapshot checksums on {destination}")
    return destination
