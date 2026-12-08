from __future__ import annotations

import getpass
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Callable

import requests

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BASE_URL = "https://jasonslav-koribantes.hf.space"
DEFAULT_VIDEO_PATH = ROOT / "data" / "old" / "squat_sample.mp4"
HF_AUTH_HEADER = os.environ.get("HF_AUTH_HEADER", "X-HF-Authorization")
MAX_BODY_CHARS = 1200


class StepFailure(Exception):
    pass


def _hf_token() -> str:
    token = os.environ.get("HF_TOKEN", "").strip()
    if not token:
        try:
            token = getpass.getpass("HF_TOKEN: ").strip()
        except EOFError:
            token = ""
    if not token:
        raise StepFailure("HF_TOKEN tidak tersedia. Set environment variable HF_TOKEN dulu.")
    return token


def _short_body(response: requests.Response) -> str:
    try:
        text = json.dumps(response.json(), ensure_ascii=False, indent=2)
    except ValueError:
        text = response.text
    if len(text) > MAX_BODY_CHARS:
        return text[:MAX_BODY_CHARS] + " ...[truncated]"
    return text or "<empty body>"


def _print_response(name: str, response: requests.Response, start: float) -> None:
    elapsed = time.perf_counter() - start
    print(f"--- {name} ---")
    print(f"Status : {response.status_code}")
    print(f"Elapsed: {elapsed:.2f}s")
    print(f"Body   : {_short_body(response)}")


def _require_status(response: requests.Response, expected: int) -> None:
    if response.status_code != expected:
        raise StepFailure(
            f"Status expected {expected}, got {response.status_code}: {response.text}"
        )


def _require_json(response: requests.Response) -> dict[str, Any]:
    try:
        payload = response.json()
    except ValueError as exc:
        raise StepFailure(f"Response bukan JSON: {response.text}") from exc
    if not isinstance(payload, dict):
        raise StepFailure(f"Response JSON bukan object: {payload!r}")
    return payload


def _require_key(payload: dict[str, Any], key: str) -> Any:
    if key not in payload:
        raise StepFailure(f"Key '{key}' tidak ada di response: {payload!r}")
    return payload[key]


def run_step(
    results: list[tuple[str, str, str]],
    name: str,
    fn: Callable[[], str],
) -> None:
    start = time.perf_counter()
    try:
        detail = fn()
        elapsed = time.perf_counter() - start
        results.append((name, "PASS", detail))
        print(f"[PASS] {name}: {detail} ({elapsed:.2f}s)")
    except StepFailure as exc:
        elapsed = time.perf_counter() - start
        results.append((name, "FAIL", str(exc)))
        print(f"[FAIL] {name}: {exc} ({elapsed:.2f}s)")
        raise
    except Exception as exc:
        elapsed = time.perf_counter() - start
        results.append((name, "FAIL", repr(exc)))
        print(f"[FAIL] {name}: {exc!r} ({elapsed:.2f}s)")
        raise


def _summary(results: list[tuple[str, str, str]]) -> None:
    print("\n=== RINGKASAN ===")
    for name, status, detail in results:
        print(f"{status:<4} {name}: {detail}")
    passed = sum(1 for _, status, _ in results if status == "PASS")
    failed = sum(1 for _, status, _ in results if status == "FAIL")
    print(f"TOTAL: {len(results)} steps, {passed} PASS, {failed} FAIL")


def main() -> int:
    try:
        hf_token = _hf_token()
    except StepFailure as exc:
        print(f"[FAIL] Setup: {exc}")
        return 1

    base_url = os.environ.get("HF_BASE_URL", DEFAULT_BASE_URL).rstrip("/")
    video_path = Path(os.environ.get("HF_TEST_VIDEO_PATH", str(DEFAULT_VIDEO_PATH)))
    if not video_path.is_file():
        print(f"[FAIL] Setup: Video tidak ditemukan: {video_path}")
        return 1

    session = requests.Session()
    # Kontingensi: kalau HF menolak X-HF-Authorization (401 di layer platform),
    # switch ke {"Authorization": f"Bearer {hf_token}"} dan ubah ekspektasi
    # 2 edge test "without JWT" dari auth_required -> token_invalid.
    # app_hf._extract_app_token membaca X-App-Token dulu, fallback Authorization.
    session.headers.update({HF_AUTH_HEADER: f"Bearer {hf_token}"})
    session.headers.update({"User-Agent": "gymcatch-hf-e2e/1.0"})

    results: list[tuple[str, str, str]] = []
    username = f"test_{time.strftime('%Y%m%d%H%M%S')}"
    password = f"secret-{time.strftime('%Y%m%d%H%M%S')}"
    app_token = ""
    job_id = ""
    filename = ""

    def health() -> str:
        name = "a. GET /"
        start = time.perf_counter()
        response = session.get(f"{base_url}/", timeout=30)
        _print_response(name, response, start)
        _require_status(response, 200)
        payload = _require_json(response)
        if payload.get("status") != "ok":
            raise StepFailure(f"Response status tidak 'ok': {payload!r}")
        return "health ok"

    def register_user() -> str:
        name = "b. POST /api/register"
        start = time.perf_counter()
        payload_in = {
            "username": username,
            "password": password,
            "email": f"{username}@example.com",
        }
        response = session.post(f"{base_url}/api/register", json=payload_in, timeout=60)
        _print_response(name, response, start)
        _require_status(response, 200)
        payload = _require_json(response)
        user_id = _require_key(payload, "user_id")
        return f"user_id={user_id}, username={username}"

    def login() -> str:
        nonlocal app_token
        name = "c. POST /api/login"
        start = time.perf_counter()
        payload_in = {"username": username, "password": password}
        response = session.post(f"{base_url}/api/login", json=payload_in, timeout=60)
        _print_response(name, response, start)
        _require_status(response, 200)
        payload = _require_json(response)
        app_token = str(_require_key(payload, "token"))
        return f"token obtained ({len(app_token)} chars)"

    def me() -> str:
        name = "d. GET /api/me"
        start = time.perf_counter()
        response = session.get(
            f"{base_url}/api/me",
            headers={"X-App-Token": f"Bearer {app_token}"},
            timeout=60,
        )
        _print_response(name, response, start)
        _require_status(response, 200)
        payload = _require_json(response)
        _require_key(payload, "username")
        _require_key(payload, "videos_used")
        _require_key(payload, "videos_max")
        return f"username={payload.get('username')}, videos_used={payload.get('videos_used')}, videos_max={payload.get('videos_max')}"

    def analyze() -> str:
        nonlocal job_id
        name = "e. POST /api/analyze"
        start = time.perf_counter()
        with video_path.open("rb") as video_file:
            files = {"video": (video_path.name, video_file, "video/mp4")}
            data = {"movement_type": "squat_standard"}
            response = session.post(
                f"{base_url}/api/analyze",
                headers={"X-App-Token": f"Bearer {app_token}"},
                files=files,
                data=data,
                timeout=180,
            )
        _print_response(name, response, start)
        _require_status(response, 200)
        payload = _require_json(response)
        job_id = str(_require_key(payload, "job_id"))
        _require_key(payload, "score")
        _require_key(payload, "reps")
        _require_key(payload, "video_url")
        _require_key(payload, "plot_url")
        return f"job_id={job_id}, score={payload.get('score')}, reps={payload.get('reps')}"

    def history_one() -> str:
        name = "f. GET /api/history"
        start = time.perf_counter()
        response = session.get(
            f"{base_url}/api/history",
            headers={"X-App-Token": f"Bearer {app_token}"},
            timeout=60,
        )
        _print_response(name, response, start)
        _require_status(response, 200)
        payload = _require_json(response)
        items = _require_key(payload, "items")
        if not isinstance(items, list):
            raise StepFailure(f"'items' bukan list: {items!r}")
        if len(items) != 1:
            raise StepFailure(f"History expected 1 item, got {len(items)}")
        item = items[0]
        if not isinstance(item, dict) or item.get("job_id") != job_id:
            raise StepFailure(f"History item job_id tidak cocok: {item!r}")
        return f"items={len(items)}, job_id={job_id}"

    def result_detail() -> str:
        name = "g. GET /api/result/{job_id}"
        start = time.perf_counter()
        response = session.get(
            f"{base_url}/api/result/{job_id}",
            headers={"X-App-Token": f"Bearer {app_token}"},
            timeout=60,
        )
        _print_response(name, response, start)
        _require_status(response, 200)
        payload = _require_json(response)
        feedbacks = _require_key(payload, "feedbacks")
        angle_data = _require_key(payload, "angle_data")
        return f"feedbacks={len(feedbacks) if isinstance(feedbacks, list) else 'non-list'}, angle_data_present={angle_data is not None}"

    def download_file() -> str:
        name = "h. GET /api/download/{job_id}/{filename}"
        start = time.perf_counter()
        result_response = session.get(
            f"{base_url}/api/result/{job_id}",
            headers={"X-App-Token": f"Bearer {app_token}"},
            timeout=60,
        )
        _require_status(result_response, 200)
        files = _require_key(_require_json(result_response), "files")
        filename = str(_require_key(files, "video"))
        response = session.get(
            f"{base_url}/api/download/{job_id}/{filename}",
            headers={"X-App-Token": f"Bearer {app_token}"},
            timeout=180,
            allow_redirects=True,
        )
        _print_response(name, response, start)
        _require_status(response, 200)
        content_length = len(response.content)
        return f"filename={filename}, bytes={content_length}"

    def delete_job() -> str:
        name = "i. POST /api/delete/{job_id}"
        start = time.perf_counter()
        response = session.post(
            f"{base_url}/api/delete/{job_id}",
            headers={"X-App-Token": f"Bearer {app_token}"},
            timeout=120,
        )
        _print_response(name, response, start)
        if response.status_code not in (200, 204):
            raise StepFailure(f"Status expected 200/204, got {response.status_code}: {response.text}")
        return f"job_id={job_id}, status={response.status_code}"

    def history_empty() -> str:
        name = "j. GET /api/history (after delete)"
        start = time.perf_counter()
        response = session.get(
            f"{base_url}/api/history",
            headers={"X-App-Token": f"Bearer {app_token}"},
            timeout=60,
        )
        _print_response(name, response, start)
        _require_status(response, 200)
        payload = _require_json(response)
        items = _require_key(payload, "items")
        if not isinstance(items, list) or len(items) != 0:
            raise StepFailure(f"History expected empty list, got {items!r}")
        return "items=[]"

    def duplicate_register() -> str:
        name = "edge. duplicate register"
        start = time.perf_counter()
        payload_in = {
            "username": username,
            "password": password,
            "email": f"{username}.dup@example.com",
        }
        response = session.post(f"{base_url}/api/register", json=payload_in, timeout=60)
        _print_response(name, response, start)
        _require_status(response, 400)
        payload = _require_json(response)
        if payload.get("error_key") != "username_taken":
            raise StepFailure(f"error_key expected username_taken, got {payload!r}")
        return "username_taken"

    def wrong_password_login() -> str:
        name = "edge. login wrong password"
        start = time.perf_counter()
        payload_in = {"username": username, "password": f"wrong-{password}"}
        response = session.post(f"{base_url}/api/login", json=payload_in, timeout=60)
        _print_response(name, response, start)
        _require_status(response, 401)
        payload = _require_json(response)
        if payload.get("error_key") != "bad_credentials":
            raise StepFailure(f"error_key expected bad_credentials, got {payload!r}")
        return "bad_credentials"

    def me_without_jwt() -> str:
        name = "edge. GET /api/me without JWT"
        start = time.perf_counter()
        response = session.get(f"{base_url}/api/me", timeout=60)
        _print_response(name, response, start)
        _require_status(response, 401)
        payload = _require_json(response)
        if payload.get("error_key") != "auth_required":
            raise StepFailure(f"error_key expected auth_required, got {payload!r}")
        return "auth_required"

    def analyze_without_jwt() -> str:
        name = "edge. POST /api/analyze without JWT"
        start = time.perf_counter()
        with video_path.open("rb") as video_file:
            response = session.post(
                f"{base_url}/api/analyze",
                files={"video": (video_path.name, video_file, "video/mp4")},
                data={"movement_type": "squat_standard"},
                timeout=180,
            )
        _print_response(name, response, start)
        _require_status(response, 401)
        payload = _require_json(response)
        if payload.get("error_key") != "auth_required":
            raise StepFailure(f"error_key expected auth_required, got {payload!r}")
        return "auth_required"

    def result_other_user_job() -> str:
        name = "edge. GET /api/result/<other_user_job_id>"
        start = time.perf_counter()
        other_job_id = f"req_{os.urandom(6).hex()}"
        response = session.get(
            f"{base_url}/api/result/{other_job_id}",
            headers={"X-App-Token": f"Bearer {app_token}"},
            timeout=60,
        )
        _print_response(name, response, start)
        _require_status(response, 404)
        payload = _require_json(response)
        if payload.get("error_key") != "not_found":
            raise StepFailure(f"error_key expected not_found, got {payload!r}")
        return f"other_job_id={other_job_id}, not_found"

    try:
        run_step(results, "a. GET /", health)
        run_step(results, "b. POST /api/register", register_user)
        run_step(results, "c. POST /api/login", login)
        run_step(results, "d. GET /api/me", me)
        run_step(results, "e. POST /api/analyze", analyze)
        run_step(results, "f. GET /api/history", history_one)
        run_step(results, "g. GET /api/result/{job_id}", result_detail)
        run_step(results, "h. GET /api/download/{job_id}/{filename}", download_file)
        run_step(results, "i. POST /api/delete/{job_id}", delete_job)
        run_step(results, "j. GET /api/history (after delete)", history_empty)
        run_step(results, "edge. duplicate register", duplicate_register)
        run_step(results, "edge. login wrong password", wrong_password_login)
        run_step(results, "edge. GET /api/me without JWT", me_without_jwt)
        run_step(results, "edge. POST /api/analyze without JWT", analyze_without_jwt)
        run_step(results, "edge. GET /api/result/<other_user_job_id>", result_other_user_job)
    except StepFailure:
        _summary(results)
        return 1
    except Exception as exc:
        print(f"[FAIL] Unexpected: {exc!r}")
        _summary(results)
        return 1

    _summary(results)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
