"""Abstraksi penyimpanan artefak job GymCatch.

Backend lokal memakai file yang sudah ditulis pipeline di bawah direktori
output dan menghasilkan URL relatif Flask. Backend Supabase mengunggah file
ke bucket privat lalu menghasilkan signed URL. Paket ``supabase`` diimpor
secara lazy agar test dan pengembangan lokal tidak wajib memasangnya.
"""

from __future__ import annotations

import mimetypes
import shutil
from collections.abc import Mapping
from pathlib import Path
from urllib.parse import quote

from src.config import Settings

JOB_PREFIX = "jobs"


class StorageError(Exception):
    """Error saat menyimpan, mengambil URL, atau menghapus artefak."""


def job_key(job_id: str, filename: str = "") -> str:
    job_id = job_id.strip("/")
    filename = filename.strip("/")
    if not job_id:
        raise StorageError("job_id tidak boleh kosong")
    if not filename:
        return f"{JOB_PREFIX}/{job_id}"
    return f"{JOB_PREFIX}/{job_id}/{filename}"


def save_job(
    storage: "StorageBackend", job_dir: Path, job_id: str | None = None
) -> dict[str, str]:
    job_dir = Path(job_dir)
    if not job_dir.is_dir():
        raise StorageError(f"Folder job tidak ditemukan: {job_dir}")
    job_id = job_id or job_dir.name
    keys: dict[str, str] = {}
    for path in sorted(job_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(job_dir).as_posix()
        keys[rel] = storage.save_file(path, job_key(job_id, rel))
    return keys


def _guess_content_type(path: Path) -> str:
    suffix = path.suffix.lower()
    known = {
        ".csv": "text/csv",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".mp4": "video/mp4",
        ".png": "image/png",
        ".txt": "text/plain",
        ".webm": "video/webm",
    }
    return known.get(suffix) or mimetypes.guess_type(path.name)[0] or (
        "application/octet-stream"
    )


class StorageBackend:
    def save_file(self, source: Path, key: str) -> str:
        raise NotImplementedError

    def get_presigned_url(
        self, key: str, expiry_sec: int = 3600, download_name: str | None = None
    ) -> str:
        raise NotImplementedError

    def delete_prefix(self, prefix: str) -> None:
        raise NotImplementedError

    def save_job(
        self, job_dir: Path, job_id: str | None = None
    ) -> dict[str, str]:
        return save_job(self, job_dir, job_id)


class LocalStorage(StorageBackend):
    def __init__(self, root: Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def save_file(self, source: Path, key: str) -> str:
        source = Path(source)
        if not source.is_file():
            raise StorageError(f"File sumber tidak ditemukan: {source}")
        key = key.strip("/")
        rel = key
        if key.startswith(f"{JOB_PREFIX}/"):
            rel = key[len(JOB_PREFIX) + 1 :]
        target = (self.root / rel).resolve()
        root = self.root.resolve()
        if target == root or root not in target.parents:
            raise StorageError(f"Key tidak aman: {key}")
        if target != source.resolve():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
        return key

    def get_presigned_url(
        self, key: str, expiry_sec: int = 3600, download_name: str | None = None
    ) -> str:
        key = key.strip("/")
        if key.startswith(f"{JOB_PREFIX}/"):
            key = key[len(JOB_PREFIX) + 1 :]
        key = quote(key, safe="/")
        if download_name is not None:
            return f"/download/{key}"
        return f"/output/{key}"

    def delete_prefix(self, prefix: str) -> None:
        prefix = prefix.strip("/")
        if not prefix:
            raise StorageError("prefix tidak boleh kosong")
        if prefix.startswith(f"{JOB_PREFIX}/"):
            prefix = prefix[len(JOB_PREFIX) + 1 :]
        target = (self.root / prefix).resolve()
        root = self.root.resolve()
        if target == root or root not in target.parents:
            raise StorageError(f"Prefix tidak aman: {prefix}")
        if target.is_dir():
            shutil.rmtree(target, ignore_errors=True)
        elif target.exists():
            target.unlink()


class SupabaseStorage(StorageBackend):
    def __init__(self, url: str, service_role_key: str, bucket: str):
        self.url = (url or "").strip()
        self.service_role_key = (service_role_key or "").strip()
        self.bucket = (bucket or "").strip()
        if not self.url or not self.service_role_key or not self.bucket:
            raise StorageError(
                "SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, dan "
                "SUPABASE_BUCKET wajib diisi"
            )
        self._client_instance = None

    @property
    def client(self):
        if self._client_instance is None:
            try:
                from supabase import create_client
            except ImportError as exc:
                raise StorageError(
                    "Paket 'supabase' belum terinstal"
                ) from exc
            try:
                self._client_instance = create_client(
                    self.url, self.service_role_key
                )
            except Exception as exc:
                raise StorageError(
                    f"Gagal membuat klien Supabase: {exc}"
                ) from exc
        return self._client_instance

    def _bucket(self):
        return self.client.storage.from_(self.bucket)

    @staticmethod
    def _error(response):
        if response is None:
            return None
        if isinstance(response, Mapping):
            return response.get("error")
        return getattr(response, "error", None)

    def save_file(self, source: Path, key: str) -> str:
        source = Path(source)
        if not source.is_file():
            raise StorageError(f"File sumber tidak ditemukan: {source}")
        key = key.strip("/")
        try:
            response = self._bucket().upload(
                key,
                source.read_bytes(),
                {
                    "content-type": _guess_content_type(source),
                    "upsert": "true",
                },
            )
        except Exception as exc:
            raise StorageError(
                f"Gagal mengunggah {source.name} ke Supabase: {exc}"
            ) from exc
        error = self._error(response)
        if error:
            raise StorageError(
                f"Gagal mengunggah {source.name} ke Supabase: {error}"
            )
        return key

    def get_presigned_url(
        self, key: str, expiry_sec: int = 3600, download_name: str | None = None
    ) -> str:
        key = key.strip("/")
        options = {"download": download_name} if download_name else None
        try:
            response = self._bucket().create_signed_url(
                key, expiry_sec, options
            )
        except Exception as exc:
            raise StorageError(
                f"Gagal membuat signed URL untuk {key}: {exc}"
            ) from exc
        if isinstance(response, Mapping):
            url = (
                response.get("signedURL")
                or response.get("signed_url")
                or response.get("signedUrl")
            )
        else:
            url = getattr(response, "signed_url", None) or getattr(
                response, "signedURL", None
            )
        if not url:
            raise StorageError(f"Signed URL tidak ditemukan untuk {key}")
        return str(url)

    def delete_prefix(self, prefix: str) -> None:
        prefix = prefix.strip("/")
        if not prefix:
            raise StorageError("prefix tidak boleh kosong")
        try:
            files = self._collect_files(prefix)
            if files:
                bucket = self._bucket()
                for start in range(0, len(files), 100):
                    bucket.remove(files[start : start + 100])
        except StorageError:
            raise
        except Exception as exc:
            raise StorageError(
                f"Gagal menghapus prefix {prefix}: {exc}"
            ) from exc

    def _collect_files(self, prefix: str) -> list[str]:
        bucket = self._bucket()
        files: list[str] = []
        offset = 0
        while True:
            items = bucket.list(
                prefix, {"limit": 1000, "offset": offset}
            )
            if not items:
                break
            for item in items:
                if isinstance(item, Mapping):
                    name = item.get("name")
                    item_id = item.get("id")
                else:
                    name = getattr(item, "name", None)
                    item_id = getattr(item, "id", None)
                if not name:
                    continue
                child = f"{prefix}/{name}"
                if not item_id:
                    files.extend(self._collect_files(child))
                else:
                    files.append(child)
            if len(items) < 1000:
                break
            offset += 1000
        return files


def build_storage(settings: Settings) -> StorageBackend:
    backend = (settings.storage_backend or "local").strip().lower()
    if backend == "local":
        return LocalStorage(settings.output_dir)
    if backend == "supabase":
        missing = [
            name
            for name, value in (
                ("SUPABASE_URL", settings.supabase_url),
                (
                    "SUPABASE_SERVICE_ROLE_KEY",
                    settings.supabase_service_role_key,
                ),
                ("SUPABASE_BUCKET", settings.supabase_bucket),
            )
            if not value
        ]
        if missing:
            raise StorageError(
                "Konfigurasi Supabase belum lengkap: " + ", ".join(missing)
            )
        return SupabaseStorage(
            settings.supabase_url,
            settings.supabase_service_role_key,
            settings.supabase_bucket,
        )
    raise StorageError(f"STORAGE_BACKEND tidak dikenal: {backend}")
