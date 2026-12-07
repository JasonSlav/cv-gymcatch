---
title: GymCatch API
emoji: 🏋️
colorFrom: blue
colorTo: purple
sdk: gradio
sdk_version: 6.10.0
app_file: app_hf.py
app_port: 7860
pinned: false
---

# GymCatch API

GymCatch adalah backend JSON API untuk analisis kualitas gerakan olahraga berbasis Computer Vision dan MediaPipe. API ini menerima video latihan, menjalankan pipeline analisis, menyimpan hasil ke Supabase Storage, dan mengembalikan skor, metrik gerakan, umpan balik, serta data grafik sudut sendi.

Repository: [JasonSlav/cv-gymcatch](https://github.com/JasonSlav/cv-gymcatch)

## Endpoint

- `GET /` — health check (`{"status":"ok"}`)
- `POST /api/register`
- `POST /api/login`
- `GET /api/me`
- `POST /api/analyze`
- `GET /api/history`
- `GET /api/result/{job_id}`
- `GET /api/download/{job_id}/{file}`
- `POST /api/delete/{job_id}`

Semua endpoint selain health check, register, dan login membutuhkan header `Authorization: Bearer <token>` dari `/api/login`.

## Deploy ke Hugging Face Spaces

1. Buat Space baru dengan SDK **Gradio** dan `sdk_version: 6.10.0`.
2. Upload file repo berikut:
   - `README_HF.md` sebagai `README.md`
   - `app_hf.py`
   - `app_flask.py` (dipakai ulang untuk schema/helper DB)
   - folder `src/`
   - `packages.txt`
   - `models/pose_landmarker_full.task` (upload manual; file model tidak masuk Git)
3. **Wajib:** salin `requirements.deploy.txt` menjadi `requirements.txt` di Space, **SETELAH menghapus baris `gradio==6.10.0`**. Gradio sudah dipasang otomatis dari `sdk_version`; pin manual bisa menimbulkan konflik versi.
4. Pastikan bucket Supabase bersifat privat dan service key hanya disimpan sebagai Secret HF.

### Secrets (HF Secrets)

- `SECRET_KEY`
- `SUPABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY`

### Variables (HF Variables)

- `STORAGE_BACKEND=supabase`
- `SUPABASE_BUCKET=gymcatch-videos`
- Opsional: `GYMCATCH_MAX_VIDEOS_PER_USER`, `GYMCATCH_MAX_FILE_SIZE_MB`, `ALLOWED_ORIGINS`

Default CORS mengizinkan origin Cloudflare Pages (`https://*.pages.dev`) dan `http://localhost:5500`.

## Catatan penting

- `app_hf.py` menyalin/menyusun ulang logika route dari `app_flask.py`. Jika route di salah satu file diubah, sinkronkan file satunya.
- `history.db` bersifat ephemeral di HF Spaces. Artefak video/CSV/plot disimpan persisten di Supabase Storage dengan prefix `jobs/<job_id>/`.
- `POST /api/analyze` memakai multipart form dengan field `video`, `movement_type`, dan `job_id` (opsional).
- Model MediaPipe `.task` harus diupload manual karena tidak ada di repository.
