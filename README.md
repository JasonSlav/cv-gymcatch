# CV Koribantes — Evaluasi Kualitas Gerakan Gym

![CI](https://github.com/JasonSlav/cv-gymcatch/actions/workflows/python-tests.yml/badge.svg)

Prototype sistem Computer Vision untuk menganalisis kualitas gerakan olahraga. Sistem mendukung **11 varian gerakan** dalam 4 kategori (Squat, Push Up, Crunch, Back Up) yang dipilih manual lewat kartu gerakan. Dibangun menggunakan MediaPipe, **Flask**, dan HTML/CSS murni.

> ⚠️ **Disclaimer:** Sistem ini adalah prototipe penelitian. Belum divalidasi secara klinis dan tidak boleh digunakan sebagai pengganti penilaian ahli/instruktur.

---

## 📋 Prasyarat
- **Python 3.12.3** (Sangat disarankan versi ini agar tidak bentrok).
- **Git** (untuk clone repositori).
- Sistem Operasi: Windows 10 / 11.

---

## 🚀 Cara Instalasi & Menjalankan (Untuk Penguji)

Buka **CMD** (Command Prompt), lalu ikuti langkah berikut:

### 1. Clone Repositori & Masuk ke Folder
```cmd
git clone https://github.com/JasonSlav/cv-gymcatch.git
cd cv-gymcatch
```

### 2. Buat & Aktifkan Virtual Environment
```cmd
python -m venv .venv
.venv\Scripts\activate
```
(Pastikan muncul `(.venv)` di awal baris CMD Anda)

### 3. Install Dependensi
```cmd
pip install -r requirements.txt
```
( Termasuk **Flask** — web server untuk UI utama. )

### 4. Unduh Model AI (Pose Landmarker)
Model tidak dimasukkan ke dalam GitHub karena berukuran ~9 MB. Jalankan perintah ini di CMD untuk mengunduhnya:
```cmd
mkdir models
curl -L -o models\pose_landmarker_full.task "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/latest/pose_landmarker_full.task"
```

### 5. Siapkan Video Uji
Buat folder `data` di dalam proyek, lalu masukkan video squat Anda ke dalamnya dengan nama `squat_sample.mp4`.
(Pastikan video memenuhi panduan: durasi 10–15 detik, kamera statis dari samping, seluruh badan terlihat).

### 6. Jalankan Aplikasi
```cmd
python app_flask.py
```
Buka browser di **http://localhost:5000** — dari HP/LAN gunakan `http://<ip-laptop>:5000`.

> Catatan keamanan: untuk deploy di server, **wajib** mengatur variabel lingkungan `SECRET_KEY` (lihat [`.env.example`](.env.example)).

> Catatan: UI Streamlit lama (`legacy/app_streamlit.py`) masih tersedia sebagai **cadangan/legacy**, bukan jalur utama lagi.

---

## 🛠️ Opsi: Menjalankan via CLI (Tanpa UI)
Jika ingin melihat log di terminal secara langsung:
```cmd
python run_squat.py
```
Hasil analisis (CSV, Grafik, Teks Ringkasan) akan tersimpan di folder `output/`.

---

## 🔌 API Contract
`POST /analyze` (multipart form: `video`, `job_id`; wajib login — jenis gerakan dideteksi otomatis) mengembalikan JSON:
```json
{
  "score": 77.8,
  "score_label": "Cukup",
  "reps": 3,
  "metric_kind": "reps",
  "metric_details": null,
  "rom": 130.8,
  "stability": 41,
  "consistency": 0.915,
  "duration_sec": 12.5,
  "movement_control": null,
  "side": "left",
  "feedbacks": ["Kedalaman squat kurang. Usahakan turun lebih dalam."],
  "process_sec": 12.8,
  "samples": ["/output/req_xxx/sample_1.jpg", "/output/req_xxx/sample_2.jpg", "/output/req_xxx/sample_3.jpg"],
  "plot": "/output/req_xxx/joint_angle.png",
  "video_url": "/output/req_xxx/squat_annotated.webm",
  "is_browser_playable": true,
  "angle_data": {"mode": "both", "left": [170.2, "..."], "right": [169.8, "..."]}
}
```
- `feedbacks` berisi pesan rule-based (dari `src/movements/`); kosong bila gerakan sudah baik.
- `metric_kind` = jenis metrik utama: `reps` (perilaku lama), `pairs` (Bird Dog),
  `hold` (Wall Walk), `sequence` (Prone YTW), atau `revolutions` (Arm Circle).
- `metric_details` = objek JSON `{"schema_version": 1, ...}` untuk metrik baru;
  `null` untuk gerakan lama. Hold/sequence tidak memiliki skor numerik
  (`score` dan `score_label` bernilai `null`/"Tidak dinilai"). Konsumen harus
  melakukan fallback ke kolom lama bila `metric_details` null atau versinya
  tidak dikenal.
- `movement_control` = diagnostik kontrol gerakan Back Up (0–100), terpisah dari skor total; `null` bila data tidak cukup.
- `angle_data` = deret sudut per frame untuk grafik interaktif.
- Output baru memakai `joint_angle.csv`/`joint_angle.png`; hasil lama `knee_angle.*` tetap dibaca.
- Error: 400 (file tidak valid), 422 (gerakan/pipeline gagal), 500 (kesalahan tak terduga).

---

## 🧪 Untuk Pengembang
- Install dependensi development (test):
```cmd
pip install -r requirements-dev.txt
```
- Jalankan seluruh unit test (223 test, folder `tests/`):
```cmd
pytest tests/ -q
```
- Test Streamlit legacy (opsional): `pytest legacy/ -q`.
- Detail teknis (keterbatasan, konvensi sudut, log keputusan, status kalibrasi) ada di [`PROJECT.md`](PROJECT.md).

---

## 🚀 Roadmap & Skalabilitas
Sistem ini dirancang secara modular. Logika utama (deteksi pose, perhitungan sudut, state machine repetisi) terpisah dari antarmuka (UI).
- **Gerakan yang Didukung Saat Ini (26 config):** 12 gerakan legacy (Squat, Push-up, Crunch, Back Up, V-Sit, dll.) + 14 gerakan hasil kalibrasi Fase A (`arm_circle`, `bird_dog`, `pushup_close_grip`, `pushup_decline`, `plank_downward_dog`, `pushup_incline`, `shoulder_taps`, `plank_up_down`, `prone_ytw`, `reverse_snow_angel`, `bicep_curl_self_resisted`, `superman`, `pushup_triceps`, `wall_walk_hold`) — satu file config per gerakan di `src/movements/`.
- **Status kalibrasi:** 7 config `exact_match`, 7 config non-exact (`provisional`/`unstable`/`needs_revalidation`/`needs_trajectory_metric`, terdaftar untuk riset — tidak diekspos UI); `reverse_plank` ditunda. Config lama tetap memakai threshold/hysteresis legacy.
- **Perspektif kamera:** sudut adalah proyeksi 2D — threshold kalibrasi side-view tidak berlaku untuk video front-view (dan sebaliknya) tanpa kalibrasi terpisah. 4 push-up lama dibekukan sampai ada video front berlabel.
- **Auto-Detect:** Sistem 100% otomatis — jenis gerakan dideteksi Decision Tree (`src/auto_detect.py`) dari fitur postur video (tubuh mendatar, asimetri kiri-kanan, hip hinge, ROM sendi) tanpa dropdown.
- **Pengembangan Selanjutnya:** Kalibrasi ambang Auto-Detect dengan video nyata; validasi config non-exact dengan lebih banyak video; gerakan baru cukup menambah file konfigurasi di `src/movements/` + registrasi di `__init__.py`.
- **Validasi Ilmiah:** Perbandingan hasil AI dengan penilaian ahli/instruktur (rubrik) untuk menguji akurasi klinis.

---

## ⚙️ Batasan Sistem
- **Analisis 2D:** Sudut yang diukur adalah proyeksi 2D dari kamera, bukan sudut anatomis 3D.
- **Posisi Kamera:** Hasil terbaik didapat jika kamera sejajar lantai (setinggi pinggul) dan mengambil dari samping (sagittal view). Threshold kalibrasi tidak invariant terhadap sudut kamera — rekaman dengan sudut berbeda dari video kalibrasi dapat menghasilkan hitungan rep yang berbeda.
- **Video Codec:** Hasil analisis menggunakan WebM (vp80) sehingga dapat diputar langsung di browser. File video juga dapat diunduh.
- **Skor & Feedback:** Skor kualitas, stabilitas, dan feedback teknis dihasilkan dari aturan sederhana (rule-based), bukan validasi klinis. Disclaimer ditampilkan di UI.
