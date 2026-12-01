"""Archive the project and its specification workbook for transfer."""

from datetime import datetime
import os
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


PROJECT = Path(__file__).resolve().parents[1]
WORKBOOK = PROJECT.parent / "learning-rl.xlsx"
EXCLUDED_DIRS = {".venv", "__pycache__", ".pytest_cache", ".ipynb_checkpoints"}


def main() -> None:
    if not WORKBOOK.is_file():
        raise SystemExit(f"Workbook not found: {WORKBOOK}")

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    destination = PROJECT.parent / f"{PROJECT.name}-transfer-{timestamp}.zip"
    temporary = destination.with_suffix(".zip.part")
    with temporary.open("xb") as stream:
        try:
            with ZipFile(stream, "w", compression=ZIP_DEFLATED) as archive:
                archive.write(WORKBOOK, WORKBOOK.name)
                for folder, directories, files in os.walk(PROJECT):
                    directories[:] = sorted(set(directories) - EXCLUDED_DIRS)
                    current = Path(folder)
                    archive.write(current, current.relative_to(PROJECT.parent))
                    for filename in sorted(files):
                        path = current / filename
                        archive.write(path, path.relative_to(PROJECT.parent))
        except BaseException:
            stream.close()
            temporary.unlink()
            raise

    temporary.rename(destination)
    print(destination)


if __name__ == "__main__":
    main()
