"""One file with everything in it: the archive, its history and the cover images."""
import re
import shutil
import tempfile
import zipfile
from pathlib import Path

from . import covers

DATABASE = "prompts.db"
IMAGE = re.compile(r"images/([0-9a-f]{24}\.(?:png|jpg|jpeg|webp|gif|bmp))")


def save(store, target, image_dir):
    target, image_dir = Path(target), Path(image_dir)
    partial = target.with_name(target.name + ".tmp")
    try:
        with tempfile.TemporaryDirectory() as folder, zipfile.ZipFile(partial, "w") as bundle:
            bundle.write(store.backup(folder, keep=None), DATABASE, zipfile.ZIP_DEFLATED)
            for image in sorted(image_dir.glob("*")) if image_dir.exists() else ():
                if IMAGE.fullmatch(f"images/{image.name}"):
                    bundle.write(image, f"images/{image.name}")
        partial.replace(target)
    finally:
        partial.unlink(missing_ok=True)


def load(store, source, image_dir, backup_dir):
    """Replace the archive with a bundle. Raises ValueError if the file is not one."""
    image_dir = Path(image_dir)
    try:
        with tempfile.TemporaryDirectory() as folder, zipfile.ZipFile(source) as bundle:
            if DATABASE not in bundle.namelist():
                raise ValueError("No archive in this file")
            database = Path(folder) / DATABASE
            with bundle.open(DATABASE) as packed, database.open("wb") as out:
                shutil.copyfileobj(packed, out)
            for name in bundle.namelist():
                match = IMAGE.fullmatch(name)  # anything else in the file is ignored
                if match and not (image_dir / match.group(1)).exists():
                    image_dir.mkdir(parents=True, exist_ok=True)
                    partial = image_dir / (match.group(1) + ".tmp")
                    with bundle.open(name) as packed, partial.open("wb") as out:
                        shutil.copyfileobj(packed, out)
                    partial.replace(image_dir / match.group(1))
            store.restore_backup(database, backup_dir)
    except zipfile.BadZipFile as error:
        raise ValueError(str(error)) from error
    covers.relink(store, image_dir)
