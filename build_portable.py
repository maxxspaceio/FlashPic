import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from flashpic import __version__


ROOT = Path(__file__).resolve().parent
VERSION = __version__
PORTABLE_DIR = ROOT / "dist" / "FlashPic"
ZIP_PATH = ROOT / "dist" / f"FlashPic_v{VERSION}-portable.zip"


def main():
    if PORTABLE_DIR.exists():
        shutil.rmtree(PORTABLE_DIR)

    env = os.environ.copy()
    env["FLASHPIC_BUILD_MODE"] = "onedir"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--clean",
            str(ROOT / "FlashPic.spec"),
        ],
        cwd=ROOT,
        env=env,
        check=True,
    )

    if not shutil.which("upx"):
        print("Warning: UPX was not found; the portable build is not UPX-compressed.")

    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(PORTABLE_DIR.rglob("*")):
            if path.is_file():
                archive.write(path, Path("FlashPic") / path.relative_to(PORTABLE_DIR))

    print(f"Portable build: {ZIP_PATH}")
    print(f"Size: {ZIP_PATH.stat().st_size / 1024 / 1024:.2f} MiB")


if __name__ == "__main__":
    main()
