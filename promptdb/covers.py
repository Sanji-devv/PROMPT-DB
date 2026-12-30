"""Keeps cover images inside the data folder, so moving the original does not lose them."""
import hashlib
import shutil
from pathlib import Path, PureWindowsPath

IMAGE_TYPES = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp")


def keep(path, folder) -> str:
    """Copy one image into the folder and return the copy's path. The original is not touched."""
    source, folder = Path(path), Path(folder)
    with source.open("rb") as file:
        name = hashlib.file_digest(file, "sha256").hexdigest()[:24] + source.suffix.lower()
    target = folder / name  # named by content: the same image is stored once
    if not target.exists():
        folder.mkdir(parents=True, exist_ok=True)
        partial = target.with_name(name + ".tmp")
        shutil.copyfile(source, partial)
        partial.replace(target)
    return str(target)


def adopt(store, folder) -> int:
    """Copy every cover that still lives elsewhere. Missing or unreadable files keep their old path."""
    folder, moved = Path(folder), {}
    for prompt in store.list() + store.list(trashed=True):
        path = Path(prompt.image_path)
        if not prompt.image_path or path.parent == folder or path.suffix.lower() not in IMAGE_TYPES:
            continue
        try:
            moved[prompt.id] = keep(path, folder)
        except OSError:
            continue
    store.set_image_paths(moved)
    return len(moved)


def relink(store, folder):
    """Point covers at this computer's data folder, after an archive came from another one."""
    folder = Path(folder)

    def local(path):
        here = folder / PureWindowsPath(path).name  # understands both kinds of slashes
        return str(here) if path and here.is_file() else path
    store.map_image_paths(local)
