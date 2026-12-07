from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Callable

import requests

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BASE_URL = "https://gymcatch-proxy.koribantes.workers.dev"
DEFAULT_VIDEO_PATH = ROOT / "data" / "old" / "squat_sample.mp4"
DEFAULT_TEST_ORIGIN = "https://koribantes.pages.dev"
APP_TOKEN_HEADER = "X-App-Token"
MAX_BODY_CHARS = 1200


class StepFailure(Exception):
    pass


def _short_body(response: requests.Response) -> str:
    content_type = response.headers.get("content-type", "").lower()
    if not content_type.startswith("application/json"):
        return f"<non-json body {len(response.content)} bytes>"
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


def _require_cors_headers(response: requests.Response, origin: str) -> None:
    if response.headers.get("access-control-allow-origin") != origin:
        raise StepFailure(
            f"access-control-allow-origin expected {origin}, got {response.headers.get('access-control-allow-origin')!r}"
        )
    if response.headers.get("access-control-allow-headers") != "Content-Type, X-App-Token":
        raise StepFailure(
            f"access-control-allow-headers expected Content-Type, X-App-Token, got {response.headers.get('access-control-allow-headers')!r}"
        )
    if response.headers.get("access-control-allow-methods") != "GET, POST, OPTIONS":
        raise StepFailure(
            f"access-control-allow-methods expected GET, POST, OPTIONS, got {response.headers.get('access-control-allow-methods')!r}"
        )
    exposed = response.headers.get("access-control-expose-headers")
    if exposed != "Content-Disposition, Content-Length":
        raise StepFailure(
            f"access-control-expose-headers expected Content-Disposition, Content-Length, got {exposed!r}"
        )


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
    base_url = os.environ.get("WORKER_BASE_URL", DEFAULT_BASE_URL).rstrip("/")
    test_origin = os.environ.get("WORKER_TEST_ORIGIN", DEFAULT_TEST_ORIGIN)
    video_path = Path(os.environ.get("WORKER_TEST_VIDEO_PATH", str(DEFAULT_VIDEO_PATH)))
    if not video_path.is_file():
        print(f"[FAIL] Setup: Video tidak ditemukan: {video_path}")
        return 1

    session = requests.Session()
    session.headers.update({"User-Agent": "gymcatch-worker-e2e/1.0"})

    results: list[tuple[str, str, str]] = []
    username = f"worker_{time.strftime('%Y%m%d%H%M%S')}"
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

    def preflight() -> str:
        name = "b. OPTIONS preflight"
        start = time.perf_counter()
        response = session.options(
            f"{base_url}/api/me",
            headers={
                "Origin": test_origin,
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": APP_TOKEN_HEADER,
            },
            timeout=30,
        )
        _print_response(name, response, start)
        _require_status(response, 204)
        _require_cors_headers(response, test_origin)
        return "preflight ok"

    def register_user() -> str:
        name = "c. POST /api/register"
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
        name = "d. POST /api/login"
        start = time.perf_counter()
        payload_in = {"username": username, "password": password}
        response = session.post(f"{base_url}/api/login", json=payload_in, timeout=60)
        _print_response(name, response, start)
        _require_status(response, 200)
        payload = _require_json(response)
        app_token = str(_require_key(payload, "token"))
        return f"token obtained ({len(app_token)} chars)"

    def me() -> str:
        name = "e. GET /api/me"
        start = time.perf_counter()
        response = session.get(
            f"{base_url}/api/me",
            headers={APP_TOKEN_HEADER: app_token},
            timeout=60,
        )
        _print_response(name, response, start)
        _require_status(response, 200)
        payload = _require_json(response)
        _require_key(payload, "username")
        _require_key(payload, "videos_used")
        _require_key(payload, "videos_max")
        return f"username={payload.get('username')}, videos_used={payload.get('videos_used')}, videos_max={payload.get('videos_max')}"

    def profile_update() -> str:
        name = "f. POST /api/profile"
        start = time.perf_counter()
        payload_in = {
            "first_name": "Worker",
            "last_name": "Tester",
            "job_title": "QA",
            "email": f"{username}@example.com",
            "old_password": "",
            "new_password": "",
        }
        response = session.post(
            f"{base_url}/api/profile",
            headers={APP_TOKEN_HEADER: app_token},
            json=payload_in,
            timeout=60,
        )
        _print_response(name, response, start)
        _require_status(response, 200)
        payload = _require_json(response)
        if payload.get("first_name") != "Worker":
            raise StepFailure(f"first_name tidak terupdate: {payload!r}")
        _require_key(payload, "videos_used")
        _require_key(payload, "videos_max")
        return f"first_name={payload.get('first_name')}, job_title={payload.get('job_title')}"

    def password_reset() -> str:
        nonlocal app_token, password
        name = "g. forgot/reset password"
        start = time.perf_counter()
        forgot = session.post(
            f"{base_url}/api/forgot-password",
            json={"email": f"{username}@example.com"},
            timeout=60,
        )
        _print_response("g1. POST /api/forgot-password", forgot, start)
        _require_status(forgot, 200)
        reset_token = str(_require_key(_require_json(forgot), "token"))

        new_password = f"{password}-new"
        reset = session.post(
            f"{base_url}/api/reset-password",
            json={
                "token": reset_token,
                "new_password": new_password,
                "confirm_password": new_password,
            },
            timeout=60,
        )
        _print_response("g2. POST /api/reset-password", reset, start)
        _require_status(reset, 200)

        relogin = session.post(
            f"{base_url}/api/login",
            json={"username": username, "password": new_password},
            timeout=60,
        )
        _print_response("g3. POST /api/login (new password)", relogin, start)
        _require_status(relogin, 200)
        app_token = str(_require_key(_require_json(relogin), "token"))
        password = new_password
        return f"reset ok, token refreshed ({len(app_token)} chars)"

    def analyze() -> str:
        nonlocal job_id
        name = "h. POST /api/analyze"
        start = time.perf_counter()
        with video_path.open("rb") as video_file:
            files = {"video": (video_path.name, video_file, "video/mp4")}
            data = {"movement_type": "squat_standard"}
            response = session.post(
                f"{base_url}/api/analyze",
                headers={APP_TOKEN_HEADER: app_token},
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
        name = "i. GET /api/history"
        start = time.perf_counter()
        response = session.get(
            f"{base_url}/api/history",
            headers={APP_TOKEN_HEADER: app_token},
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

    def rename_job() -> str:
        name = "j. POST /api/rename/{job_id}"
        start = time.perf_counter()
        new_name = "worker-renamed.mp4"
        response = session.post(
            f"{base_url}/api/rename/{job_id}",
            headers={APP_TOKEN_HEADER: app_token},
            json={"video_name": new_name},
            timeout=60,
        )
        _print_response(name, response, start)
        _require_status(response, 200)
        payload = _require_json(response)
        if payload.get("original_name") != new_name:
            raise StepFailure(f"rename response tidak cocok: {payload!r}")

        history = session.get(
            f"{base_url}/api/history",
            headers={APP_TOKEN_HEADER: app_token},
            timeout=60,
        )
        _require_status(history, 200)
        items = _require_key(_require_json(history), "items")
        if not items or items[0].get("original_name") != new_name:
            raise StepFailure(f"history setelah rename tidak cocok: {items!r}")
        return f"original_name={new_name}"

    def result_detail() -> str:
        name = "k. GET /api/result/{job_id}"
        start = time.perf_counter()
        response = session.get(
            f"{base_url}/api/result/{job_id}",
            headers={APP_TOKEN_HEADER: app_token},
            timeout=60,
        )
        _print_response(name, response, start)
        _require_status(response, 200)
        payload = _require_json(response)
        feedbacks = _require_key(payload, "feedbacks")
        angle_data = _require_key(payload, "angle_data")
        return f"feedbacks={len(feedbacks) if isinstance(feedbacks, list) else 'non-list'}, angle_data_present={angle_data is not None}"

    def download_file() -> str:
        name = "l. GET /api/download/{job_id}/{filename}"
        start = time.perf_counter()
        result_response = session.get(
            f"{base_url}/api/result/{job_id}",
            headers={APP_TOKEN_HEADER: app_token},
            timeout=60,
        )
        _require_status(result_response, 200)
        files = _require_key(_require_json(result_response), "files")
        filename = str(_require_key(files, "video"))
        response = session.get(
            f"{base_url}/api/download/{job_id}/{filename}",
            headers={APP_TOKEN_HEADER: app_token},
            timeout=180,
            allow_redirects=True,
        )
        _print_response(name, response, start)
        _require_status(response, 200)
        disposition = response.headers.get("content-disposition", "")
        if disposition and filename not in disposition:
            raise StepFailure(
                f"content-disposition tidak memuat filename {filename!r}: {disposition!r}"
            )
        content_length = len(response.content)
        return f"filename={filename}, bytes={content_length}, disposition={disposition or '(redirect)'}"

    def delete_job() -> str:
        name = "m. POST /api/delete/{job_id}"
        start = time.perf_counter()
        response = session.post(
            f"{base_url}/api/delete/{job_id}",
            headers={APP_TOKEN_HEADER: app_token},
            timeout=120,
        )
        _print_response(name, response, start)
        if response.status_code not in (200, 204):
            raise StepFailure(f"Status expected 200/204, got {response.status_code}: {response.text}")
        return f"job_id={job_id}, status={response.status_code}"

    def history_empty() -> str:
        name = "n. GET /api/history (after delete)"
        start = time.perf_counter()
        response = session.get(
            f"{base_url}/api/history",
            headers={APP_TOKEN_HEADER: app_token},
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
        if payload.get("error_key") != "token_invalid":
            raise StepFailure(f"error_key expected token_invalid, got {payload!r}")
        return "token_invalid"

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
        if payload.get("error_key") != "token_invalid":
            raise StepFailure(f"error_key expected token_invalid, got {payload!r}")
        return "token_invalid"

    def result_other_user_job() -> str:
        name = "edge. GET /api/result/<other_user_job_id>"
        start = time.perf_counter()
        other_job_id = f"req_{os.urandom(6).hex()}"
        response = session.get(
            f"{base_url}/api/result/{other_job_id}",
            headers={APP_TOKEN_HEADER: app_token},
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
        run_step(results, "b. OPTIONS preflight", preflight)
        run_step(results, "c. POST /api/register", register_user)
        run_step(results, "d. POST /api/login", login)
        run_step(results, "e. GET /api/me", me)
        run_step(results, "f. POST /api/profile", profile_update)
        run_step(results, "g. forgot/reset password", password_reset)
        run_step(results, "h. POST /api/analyze", analyze)
        run_step(results, "i. GET /api/history", history_one)
        run_step(results, "j. POST /api/rename/{job_id}", rename_job)
        run_step(results, "k. GET /api/result/{job_id}", result_detail)
        run_step(results, "l. GET /api/download/{job_id}/{filename}", download_file)
        run_step(results, "m. POST /api/delete/{job_id}", delete_job)
        run_step(results, "n. GET /api/history (after delete)", history_empty)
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
