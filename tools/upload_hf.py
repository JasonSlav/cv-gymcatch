"""Upload GymCatch API files ke Hugging Face Space via huggingface_hub.

Kenapa bukan git push?
- Space binaries seperti models/pose_landmarker_full.task lebih aman
  di-handle lewat Hub API/Xet storage daripada Git push/LFS.
- HfApi.upload_folder() mem-upload folder hasil staging langsung ke repo Space.

Frontend assets (templates/, static/) tidak ikut upload ke HF; tinggal di Cloudflare Pages.

Contoh:
    python tools/upload_hf.py --dry-run
    python tools/upload_hf.py --repo-id USERNAME/SPACE_NAME --private
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Iterable

from huggingface_hub import HfApi
from huggingface_hub.errors import RepositoryNotFoundError

ROOT_FILES = (
    "app_hf.py",
    "app_flask.py",
    "packages.txt",
)
MODEL_PATH = Path("models") / "pose_landmarker_full.task"
SRC_DIR = Path("src")
STATIC_DIR = Path("static")
README_SOURCE = Path("README_HF.md")
REQUIREMENTS_SOURCE = Path("requirements.deploy.txt")

IGNORE_DIR_NAMES = {
    "__pycache__",
    ".pytest_cache",
    ".venv",
    "tests",
    "data",
    "output",
    "templates",
    "static",
}
IGNORE_SUFFIXES = {".pyc", ".pyo"}
IGNORE_PATTERNS = ["templates/*", "static/*"]


def _human_size(num_bytes: int) -> str:
    value = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024
    return f"{value:.1f} GB"


def _is_ignored(path: Path) -> bool:
    return any(part in IGNORE_DIR_NAMES for part in path.parts) or path.suffix.lower() in IGNORE_SUFFIXES


def _source_files(root: Path) -> list[tuple[str, Path]]:
    files: list[tuple[str, Path]] = []

    for name in ROOT_FILES:
        path = root / name
        if not path.is_file():
            raise FileNotFoundError(f"File wajib tidak ditemukan: {path}")
        files.append((name, path))

    model_path = root / MODEL_PATH
    if not model_path.is_file():
        raise FileNotFoundError(f"Model wajib tidak ditemukan: {model_path}")
    files.append((MODEL_PATH.as_posix(), model_path))

    if (root / SRC_DIR).is_dir():
        for path in sorted((root / SRC_DIR).rglob("*")):
            if path.is_file() and not _is_ignored(path.relative_to(root)):
                files.append((path.relative_to(root).as_posix(), path))

    readme = root / README_SOURCE
    if not readme.is_file():
        raise FileNotFoundError(f"File wajib tidak ditemukan: {readme}")

    requirements = root / REQUIREMENTS_SOURCE
    if not requirements.is_file():
        raise FileNotFoundError(f"File wajib tidak ditemukan: {requirements}")

    return sorted(files, key=lambda item: item[0])


def _write_requirements(source: Path, target: Path) -> None:
    lines = source.read_text(encoding="utf-8").splitlines()
    filtered = [line for line in lines if not line.strip().lower().startswith("gradio==")]
    target.write_text("\n".join(filtered).rstrip() + "\n", encoding="utf-8")


def _stage_files(root: Path, stage: Path, files: Iterable[tuple[str, Path]]) -> None:
    for relative, source in files:
        destination = stage / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)

    _write_requirements(root / REQUIREMENTS_SOURCE, stage / "requirements.txt")
    shutil.copy2(root / README_SOURCE, stage / "README.md")


def _print_upload_list(items: list[tuple[str, Path]]) -> int:
    total = 0
    width = max(len(name) for name, _ in items)
    for name, path in items:
        size = path.stat().st_size
        total += size
        print(f"{name.ljust(width)}  {_human_size(size)}")
    print(f"TOTAL {len(items)} files  {_human_size(total)}")
    return total


def _space_exists(api: HfApi, repo_id: str) -> bool:
    try:
        api.repo_info(repo_id, repo_type="space")
        return True
    except RepositoryNotFoundError:
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-id", default=os.getenv("HF_REPO_ID"), help="Contoh: username/gymcatch-api")
    parser.add_argument("--token", default=os.getenv("HF_TOKEN"), help="HF token; default dari HF_TOKEN")
    parser.add_argument("--dry-run", action="store_true", help="List file yang akan di-upload tanpa upload")
    parser.add_argument("--private", action="store_true", help="Buat Space private bila repo belum ada")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    source_files = _source_files(root)

    with tempfile.TemporaryDirectory(prefix="gymcatch_hf_upload_") as tmp:
        stage = Path(tmp)
        _stage_files(root, stage, source_files)
        upload_items = sorted(
            ((path.relative_to(stage).as_posix(), path) for path in stage.rglob("*") if path.is_file()),
            key=lambda item: item[0],
        )

        print(f"Repo ID: {args.repo_id or '<belum diset>'}")
        total = _print_upload_list(upload_items)

        if args.dry_run:
            print("Dry-run: tidak ada upload yang dilakukan.")
            return 0

        if not args.repo_id:
            parser.error("--repo-id atau HF_REPO_ID wajib diisi untuk upload")
        if not args.token:
            parser.error("--token atau HF_TOKEN wajib diisi untuk upload")

        api = HfApi(token=args.token)
        if not _space_exists(api, args.repo_id):
            api.create_repo(
                repo_id=args.repo_id,
                repo_type="space",
                space_sdk="gradio",
                private=args.private,
                exist_ok=True,
            )
        commit = api.upload_folder(
            repo_id=args.repo_id,
            folder_path=stage,
            repo_type="space",
            commit_message="Upload GymCatch Gradio API",
            commit_description=f"Upload {len(upload_items)} files ({_human_size(total)}) via huggingface_hub.",
            ignore_patterns=IGNORE_PATTERNS,
        )
        print(f"Upload selesai: {commit}")

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
