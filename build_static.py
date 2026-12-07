from __future__ import annotations

import argparse
import os
import shutil
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from src.config import settings
from src.movements.catalog import MOVEMENT_LABELS_EN, build_movement_groups_ui

REPO_ROOT = Path(__file__).resolve().parent
TEMPLATES_DIR = REPO_ROOT / "templates"
STATIC_DIR = REPO_ROOT / "static"

ROUTES = {
    "index": "/",
    "login": "/login",
    "register": "/register",
    "forgot_password": "/forgot-password",
    "reset_password": "/reset-password",
    "history": "/history",
    "profile": "/profile",
    "profile_update": "/profile/update",
    "logout": "/logout",
    "result_detail": "/result",
}


class _GuestUser:
    is_authenticated = False
    username = ""


def _url_for(endpoint: str, **values: Any) -> str:
    if endpoint == "static":
        filename = str(values.get("filename", "")).lstrip("/")
        return f"/static/{filename}"
    if endpoint == "result_detail":
        job_id = str(values.get("job_id", ""))
        return f"/result/{job_id}"
    if endpoint not in ROUTES:
        raise KeyError(f"Endpoint tidak dikenal untuk static build: {endpoint}")
    return ROUTES[endpoint]


def _dummy_row() -> SimpleNamespace:
    return SimpleNamespace(
        job_id="",
        video_name="",
        movement_type="",
        movement_label="",
        score=None,
        score_label="",
        score_label_en="",
        exercise_type="",
        metric_kind=None,
        duration_sec=None,
        reps=None,
        rom=None,
        consistency=None,
        stability=None,
        movement_control=None,
    )


def _dummy_user() -> SimpleNamespace:
    return SimpleNamespace(
        username="",
        email="",
        first_name="",
        last_name="",
        job_title="",
        full_name="",
    )


def _base_context(api_base: str, endpoint: str) -> dict[str, Any]:
    return {
        "api_base": api_base,
        "csrf_token": lambda: "",
        "current_user": _GuestUser(),
        "request": SimpleNamespace(endpoint=endpoint),
        "videos_used": 0,
        "videos_max": settings.max_videos_per_user,
        "movement_groups": build_movement_groups_ui(),
        "movement_labels_en": MOVEMENT_LABELS_EN,
        "get_flashed_messages": lambda *args, **kwargs: [],
    }


def _pages() -> list[tuple[str, str, str, dict[str, Any]]]:
    return [
        ("index", "home.html", "index.html", {}),
        (
            "login",
            "login.html",
            "login.html",
            {"error": None, "error_key": None},
        ),
        (
            "register",
            "register.html",
            "register.html",
            {"error": None, "error_key": None},
        ),
        (
            "forgot_password",
            "forgot_password.html",
            "forgot-password.html",
            {"error": None},
        ),
        (
            "reset_password",
            "reset_password.html",
            "reset-password.html",
            {"username": "", "email": "", "token": ""},
        ),
        (
            "history",
            "activity.html",
            "history.html",
            {"rows": [], "angle_map": {}},
        ),
        ("profile", "profile.html", "profile.html", {"user": _dummy_user()}),
        (
            "result_detail",
            "result.html",
            "result.html",
            {
                "row": _dummy_row(),
                "files": {},
                "feedbacks": [],
                "feedbacks_en": [],
                "angle_data": None,
                "metric": None,
                "movement_label": "",
                "score_label_en": "",
                "timestamp_label": "",
                "timestamp_label_en": "",
            },
        ),
    ]


def _guard_output(out_dir: Path) -> None:
    protected = [
        REPO_ROOT,
        TEMPLATES_DIR,
        STATIC_DIR,
        REPO_ROOT / "src",
        REPO_ROOT / "tests",
        REPO_ROOT / "worker",
    ]
    for path in protected:
        if out_dir == path or out_dir in path.parents:
            raise SystemExit(
                f"Direktori output tidak aman untuk dihapus: {out_dir}"
            )


def _write(path: Path, content: str) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(content)


def build(api_base: str, out_dir: Path) -> list[Path]:
    api_base = api_base.strip().rstrip("/")
    out_dir = out_dir.resolve()
    _guard_output(out_dir)

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)

    environment = Environment(
        loader=FileSystemLoader(TEMPLATES_DIR),
        autoescape=select_autoescape(["html", "xml"]),
        undefined=StrictUndefined,
    )
    environment.globals["url_for"] = _url_for

    written: list[Path] = []
    for endpoint, template_name, output_name, extra in _pages():
        context = _base_context(api_base, endpoint)
        context.update(extra)
        rendered = environment.get_template(template_name).render(context)
        target = out_dir / output_name
        _write(target, rendered)
        written.append(target)

    redirects_path = out_dir / "_redirects"
    if redirects_path.exists():
        redirects_path.unlink()

    static_target = out_dir / "static"
    shutil.copytree(
        STATIC_DIR,
        static_target,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"),
    )
    return written


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Render Jinja templates menjadi frontend statis Cloudflare Pages."
    )
    parser.add_argument(
        "--api-base",
        default=os.environ.get("GC_API_BASE", ""),
        help="Base URL Worker/API, mis. https://gymcatch-proxy.koribantes.workers.dev",
    )
    parser.add_argument(
        "--out",
        default=str(REPO_ROOT / "frontend"),
        help="Direktori output (default: frontend/)",
    )
    return parser.parse_args()


def main() -> int:
    args = _parse_args()
    written = build(args.api_base, Path(args.out))
    print(f"Static build selesai: {len(written)} file")
    print(f"API base: {args.api_base.strip().rstrip('/') or '(kosong -> mode Flask lokal)'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
