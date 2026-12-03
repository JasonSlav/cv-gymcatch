# PROJECT.md — CV Koribantes

Sistem Computer Vision untuk Evaluasi Kualitas Gerakan Gym
Prototype penelitian — bukan produk komersial.

---

## 1. Konteks Proyek

- **Jenis:** Prototype penelitian dosen Ilmu Keolahragaan
- **Durasi:** 20 hari (termasuk testing)
- **Target pengguna:** Internal laboratorium penelitian
- **Klaim:** Sistem **belum divalidasi secara ilmiah**. Hanya technical testing.

---

## 2. Tujuan

Mengevaluasi kualitas gerakan olahraga (squat, push-up) menggunakan video
tanpa sensor wearable. Output berupa metrik objektif (sudut sendi, ROM,
jumlah repetisi, konsistensi) yang dapat digunakan untuk penelitian. Sistem dirancang modular agar tidak terbatas pada satu gerakan. Squat adalah implementasi pertama untuk membuktikan validitas pipeline.

---

## 3. Scope

### ✅ Masuk Scope (MVP)
- Input: video 10–15 detik, 1 orang, seluruh tubuh terlihat
- Gerakan: **12 arketype** (awalnya squat → push-up; diperluas via `src/movements/`)
- Deteksi pose per frame + visualisasi landmark
- Sudut sendi per frame sesuai gerakan (lutut/siku/pinggul/bahu/ankle — lihat `src/movements/`)
- ROM per repetisi
- Jumlah repetisi (state machine + smoothing)
- Consistency sederhana (jika ≥3 repetisi)
- Skor kualitas, stabilitas & feedback teknis (rule-based prototype, disclaimer di UI)
- Grafik sudut vs waktu
- Ekspor CSV + video berlandmark + grafik PNG
- UI web lokal (kini **Flask + HTML**, sebelumnya Streamlit) dengan disclaimer & error handling
- Dokumentasi asumsi & keterbatasan

### ❌ Di Luar Scope (Future Work)
- **Gerakan di luar 12 arketype** — lewat modul `src/movements/` (cukup file config baru + registrasi; pipeline & UI tak perlu disentuh)
- Lari / gait analysis
- Feedback teknik otomatis berbasis AI (kini baru aturan sederhana)
- Validasi klinis skor/stabilitas terhadap rubrik ahli (skor masih rule-based)
- Real-time camera, mobile native, cloud
- Validasi ilmiah terhadap penilai ahli

---

## 4. Stack Teknologi (Terkunci)

Target: Windows 10, Python 3.12.3

| Library | Versi | Fungsi |
|---|---|---|
| Python | 3.12.3 | Runtime |
| mediapipe | 1.1.1 | Pose estimation (Tasks API) |
| opencv-python | 5.0.0.93 | Baca/tulis video, visualisasi |
| numpy | 2.5.4 | Komputasi numerik |
| matplotlib | 3.11.2 | Grafik |
| streamlit | 1.40.0 | UI Web Dashboard (kini legacy/backup) |
| Flask | 3.1.3 | Web framework — server backend + sajikan UI HTML |

**Baseline:** CPU (i7-7700HQ). GPU (GTX 1050 Ti) belum dioptimasi.

### ⚠️ Catatan API MediaPipe 1.1.1
- `mp.solutions` **sudah dihapus**. Hanya `mp.tasks` yang tersedia.
- Wajib pakai `PoseLandmarker` dari Tasks API + file model `.task`.
- Model: `models/pose_landmarker_full.task` (9.4 MB)

---

## 5. Struktur Folder

```text
C:\Projects\cv\gymcatch\
├─ .venv\                      # virtual environment
├─ .github\workflows\          # CI GitHub Actions (python-tests.yml)
├─ requirements.txt            # dependensi produksi (terkunci)
├─ requirements-dev.txt        # dependensi development (pytest)
├─ pytest.ini                  # konfigurasi pytest (testpaths = tests)
├─ LICENSE                     # MIT
├─ CONTRIBUTING.md             # panduan kontribusi
├─ .env.example                # contoh SECRET_KEY
├─ PROJECT.md                  # dokumen ini
├─ README.md                   # panduan instalasi & penggunaan (penguji)
├─ app_flask.py                # Backend Flask — entry point (port 5000; login, SQLite)
├─ run_squat.py                # CLI wrapper tipis di atas src/pipeline.py
│
├─ templates\
│  ├─ index.html               # Beranda (upload, kartu 4 gerakan + modal 11 varian, i18n ID/EN)
│  ├─ history.html             # Riwayat & Detail analisis (player video, grafik Chart.js)
│  ├─ login.html               # halaman masuk
│  └─ register.html            # halaman daftar
│
├─ static\
│  ├─ anatomy-*.png             # ilustrasi anatomi 8 grup gerakan (home)
│  ├─ hero-portrait.png         # foto hero home
│  ├─ card_backup.png           # foto section About
│  ├─ favicon.ico               # favicon
│  ├─ chart.min.js              # Chart.js lokal (hanya Activity & Detail)
│  ├─ vendor\embla-carousel.umd.min.js  # Embla self-hosted (carousel home)
│  ├─ css\site.css              # stylesheet utama
│  ├─ js\site.js, js\charts.js  # skrip interaksi & grafik
│  └─ fonts\                    # Poppins self-hosted (woff2 + OFL)
│
├─ src\                        # kode modular
│  ├─ geometry.py              # sudut, normalisasi, interpolasi (murni)
│  ├─ video_io.py              # baca/tulis video, validasi input
│  ├─ pose_estimator.py        # MediaPipe Tasks API wrapper + angle_from_landmarks
│  ├─ metrics.py               # ROM, rep counting, consistency, skor rule-based
│  ├─ visualize.py             # gambar landmark, grafik
│  ├─ report.py                # pilih seri, CSV sudut, format summary
│  ├─ auto_detect.py           # Decision Tree auto-detect 12 gerakan (pre-pass 50 frame)
│  ├─ pipeline.py              # orkestrasi end-to-end (analyze_video → AnalysisResult)
│  └─ movements\               # konfigurasi gerakan (config-driven)
│     ├─ __init__.py           # registry get_movement_config()
│     ├─ base.py               # MovementConfig + FeedbackRules
│     ├─ squat.py ... glute_bridge.py  # 12 config gerakan
│     └─ template.py           # template gerakan baru
│
├─ tests\                      # unit test (223 test)
│  ├─ test_geometry.py
│  ├─ test_metrics.py
│  ├─ test_video_io.py
│  ├─ test_pose_estimator.py
│  ├─ test_visualize.py
│  ├─ test_report.py
│  ├─ test_pipeline.py
│  ├─ test_auto_detect.py
│  └─ test_calibrated_configs.py
│
├─ history.db                  # SQLite (login & riwayat) — di-gitignore
├─ models\
│  └─ pose_landmarker_full.task
│
├─ data\                       # video uji (gitignore kecuali .gitkeep)
│
├─ output\                     # hasil analisis (gitignore)
│
└─ legacy\
   ├─ app_streamlit.py         # UI Streamlit lama — referensi historis
   ├─ test_app_streamlit.py    # test Streamlit legacy (opsional)
   └─ poc_squat.py             # PoC awal (monolitik) — referensi historis
```

---

## 6. Konvensi Teknis

### 6.1 Sudut Sendi
- **Definisi:** Sudut di titik B, dibentuk vektor B→A dan B→C.
- **Domain:** 0°–180°.
- **Proyeksi:** **2D** (dari frame kamera), **bukan** sudut anatomis 3D.
- **Ruang perhitungan:** sudut dihitung dalam **koordinat piksel** (`x * width, y * height`), **bukan** ruang ternormalisasi [0, 1]. Alasan: ruang ternormalisasi anisotropik ketika aspect ratio ≠ 1, sehingga sudut berbeda dari proyeksi 2D frame yang sebenarnya. Helper: `pose_estimator.angle_from_landmarks()`.
- **Keterbatasan:** Dipengaruhi perspektif, posisi kamera, oklusi.

Contoh:
```text
Sudut lutut = sudut di titik KNEE, antara HIP–KNEE–ANKLE
Landmark MediaPipe: 23 (L hip), 25 (L knee), 27 (L ankle)
                    24 (R hip), 26 (R knee), 28 (R ankle)
```

### 6.2 Indeks Landmark MediaPipe (33 titik)
| Sendi | Kiri | Kanan |
|---|---|---|
| Shoulder | 11 | 12 |
| Elbow | 13 | 14 |
| Wrist | 15 | 16 |
| Hip | 23 | 24 |
| Knee | 25 | 26 |
| Ankle | 27 | 28 |

### 6.3 Ambang Visibility
- Nilai awal: **0.5** (dapat dikalibrasi)
- Landmark dengan visibility < 0.5 → ditandai invalid, tidak dihitung
- Frame dengan landmark invalid → sudut diisi kosong (bukan 0)

### 6.4 ROM (Range of Motion)
- **Definisi:** `max(sudut) − min(sudut)` per repetisi
- Diukur pada sisi tubuh yang valid
- **Bukan** pengukuran klinis tervalidasi

### 6.5 Konsistensi
- **Definisi:** `1 − (RMSE antar-repetisi / ROM rata-rata)`
- Hanya dihitung jika **≥3 repetisi** terdeteksi
- Interpolasi tiap repetisi ke 100 titik sebelum RMSE

### 6.6 Sisi Tubuh
- Track **kedua sisi** (kiri & kanan)
- Tampilkan yang valid; kalau hanya satu, tampilkan satu
- **Tidak** memaksa hitung sisi yang visibility-nya rendah

### 6.7 Back Up / Back Extension (Provisional)
- Landmark: shoulder (11/12) → hip (23/24) → knee (25/26).
- Sudut ini adalah **proxy ekstensi batang tubuh berbasis hip**, bukan
  pengukuran langsung lumbar spine.
- `up_threshold=170°`, `down_threshold=160°` — provisional berdasarkan
  1 video (5 repetisi; rentang sudut 149–180°). Threshold lama 120° tidak
  pernah tercapai pada video tersebut.
- `rom_reference=42°` — provisional dan diselaraskan dengan
  `good_rom_deg`; **bukan** standar ROM ideal atau standar klinis.
- `movement_control` adalah diagnostik kontrol gerakan (terutama direction
  consistency fase angkat/turun). Reversal, normalized jerk, dan tempo
  menjadi indikator pendukung. Metrik ini **tidak masuk skor 40/30/30**,
  bukan pengukuran momentum fisik, dan bukan validasi klinis.
- Validasi berikutnya membutuhkan minimal **3 video berlabel** dengan
  variasi ROM, tempo, kontrol gerakan, dan kemampuan subjek.

### 6.8 Kalibrasi Fase A & Status Config (2026-11-26)
- Kalibrasi grid search pada 19 video berlabel (`calibration/manifest.csv`,
  `calibration/labels.csv`); report hasil di `calibration/report/`
  (di-versioning), artefak besar (series/curves/review) tetap di
  `output/calibration/` (gitignored).
- `MovementConfig` kini memiliki `hysteresis`, `smooth_window`,
  `calibration_status`, dan `calibration_note`. Config lama memakai default
  `hysteresis=10°`, `smooth_window=5`, tanpa status — perilaku tidak berubah.
- `pipeline.analyze_side()` menerima `hysteresis` & `smooth_window`;
  `analyze_video()` meneruskan dari config via `_analyze_side_from_config()`.
  Smoothing hanya terjadi **sekali di `count_reps()`**.
- **14 config baru** terdaftar (total registry 26 = 12 legacy + 14 baru):
  - `exact_match` (7): `plank_downward_dog`, `pushup_incline`,
    `plank_up_down`, `bicep_curl_self_resisted`, `superman`,
    `pushup_triceps`, `wall_walk_hold`.
  - non-exact (7): `arm_circle` (provisional), `bird_dog`
    (needs_revalidation), `pushup_close_grip` (unstable),
    `pushup_decline` (unstable), `shoulder_taps` (needs_trajectory_metric),
    `reverse_snow_angel` (unstable), `prone_ytw` (provisional; report
    exact tetapi n=1).
  - Config non-exact terdaftar untuk riset — bukan produksi dan tidak
    diekspos di UI.
- **`reverse_plank` ditunda** (static_duration; video hold 7.8 dtk vs
  target 30 dtk) — tidak dibuat config, tidak mendaftar threshold.
- **4 push-up lama dibekukan**: `pushup_standard`, `pushup_wide`,
  `pushup_diamond`, `pushup_pike` tetap memakai threshold/hysteresis lama.
  Kalibrasi side-view Fase A **tidak diterapkan** karena sudut adalah
  proyeksi 2D piksel (§6.1) yang tidak invariant terhadap perspektif —
  threshold side tidak boleh dipindah ke config front tanpa video
  kalibrasi front berlabel. Video `data/old/*_depan.mp4` tidak masuk
  manifest/labels Fase A sehingga tidak dipakai.
- Risiko tersisa: `plank_up_down` kanan 4/5 (serial kanan ~87/173 frame
  valid); `superman` margin 1.76A� (h5 wajib); `prone_ytw` n=1;
  `shoulder_taps` margin 0.45A�; `rom_reference` dari 1 video (p75) bersifat
  provisional.

### 6.9 Metrik Non-Repetisi P1 (2026-11-28)
- `MovementConfig.metric_kind` (default `"reps"`) menentukan metrik utama:
  `pairs` (Bird Dog), `hold` (Wall Walk), `sequence` (Prone YTW),
  `revolutions` (Arm Circle). Config lain tidak berubah.
- **Bird Dog**: `pairs = min(reps_kiri, reps_kanan)` menjadi angka utama;
  skor memakai sisi pembatas dengan formula rule-based yang sama (tanpa
  formula baru). `reps` per sisi tetap dilaporkan.
- **Wall Walk**: `hold_sec` terukur (bukan durasi video); `target_duration_sec`
  tetap 0.0 sehingga UI menampilkan "target belum ditetapkan". Tidak ada
  skor numerik dan ambang stabilitas 15A� tidak dipakai sebagai kriteria.
- **Prone YTW**: `position_bands` masih `None` �+' status `uncalibrated`,
  posisi tidak dideteksi (tidak ada klaim deteksi). Tidak ada skor numerik.
- **Arm Circle**: revolusi per sisi (tidak dijumlahkan), arah selalu
  `unknown`, hasil sudut 2D berlabel "estimasi sementara".
- `metric_details` selalu memuat `schema_version: 1`; `metric_kind` dan
  `metric_details` nullable di DB (migrasi idempotent, tanpa backfill).
  Baris lama tetap memakai kolom lama (fallback). `reps` tetap diisi nilai
  kompatibilitas, kecuali 0 untuk `hold`/`sequence`.
- `AnalysisResult.score` kini `Optional[float]`; `score=None` hanya untuk
  hold/sequence. Skor gerakan lama tidak berubah.
- Status: metrik baru **provisional**, belum tervalidasi independen;
  `calibration_status` tidak diubah oleh perubahan ini.

### 6.10 Kalibrasi Fase B — Gerakan Bagian Bawah Tubuh (2026-12-01)
- +7 config bagian bawah tubuh (total registry 33 = 26 + 7) agar 8 grup otot
  masing-masing memuat 3-5 latihan di katalog UI: hip 4 (squat sumo/plie,
  glute bridge, donkey kick), thigh 3 (squat standard, lunge, wall sit),
   calf 3 (calf raise, single-leg calf raise, calf raise hold).
   - Riwayat: video single-leg pertama gagal (separasi 7.4°, 0 rep tervalidasi,
     video terlalu pendek) → sempat diganti `calf_raise_pulse`. Video
     "dynamic single-leg calf raise standing" kemudian tersedia & valid
     (11/11 rep) → nama dikembalikan ke `calf_raise_single_leg`; rencana
     config `calf_raise_pulse` murni ditunda (butuh video pulse di puncak).
- `exact_match` (4) — semua **n=1, h5/s5 wajib**:
  - `glute_bridge` (L3/R3, margin 15.45°), `donkey_kick` (R2, margin 5.07°),
    `lunge` (L3/R3, margin 16.4° — paling robust), `calf_raise`
    (R2, margin 10.27°; foot index rawan noise).
- `provisional` (3):
   - `calf_raise_single_leg` — **n=1** (video "dynamic single-leg calf
     raise standing"): L11/11 valid, margin ~1.0°, stabil **hanya di smooth
     3** (s5=2, s7=0) — pola `arm_circle`; h5/s3 wajib. Tempo cepat
     (~1,07 dtk/rep); foot index rawan noise.
  - `calf_raise_hold` — hold terukur 26.7 dtk vs target 30 dtk (n=1);
    band sudut deskriptif (statis dinilai durasi + stabilitas).
  - `wall_sit` — video kalibrasi **belum direkam** (fase 2; direncanakan
    2-3 video, sudut 60°-90° boleh, slow-down video statis aman).
- Sudut yang dilacak: hip angle (bahu→pinggul→lutut) untuk glute bridge &
  donkey kick; knee angle (pinggul→lutut→pergelangan) untuk lunge & wall sit;
  ankle angle (lutut→pergelangan→foot index) untuk 3 calf raise.
- Risiko tersisa: semua n=1 (provisional secara klinis); margin `donkey_kick`
  5.07° kecil; sisi non-movement di video (0 rep) tidak memengaruhi pipeline
  karena skor memakai sisi dengan rep terbanyak.

### 6.11 Kelengkapan 5 per Grup Otot (2026-12-02)
- +6 config (total registry 39; 40 kartu di UI karena `pushup_diamond`
  tampil di 2 grup — chest & arms, sesuai daftar referensi klien):
  `leg_raise` (abdominal), `single_leg_glute_bridge` (hip),
  `reverse_lunge` + `jump_squat` (thigh), `seated_calf_raise` +
  `calf_raise_pulse` (calf).
- Semua **provisional pra-kalibrasi**: threshold menyalin gerakan analog
  terkalibrasi (glute bridge, lunge, squat standard, calf raise) atau
  estimasi geometri (leg raise, pulse). `_MOVEMENT_GROUP_OF` kini
  mendukung multi-grup (nilai tuple) — hanya dipakai diamond.
- Ke-6 butuh video kalibrasi (nama file sudah di `calibration/manifest.csv`):
  `leg-raise.mp4`, `single-leg-glute-bridge.mp4`, `reverse-lunge.mp4`,
  `jump-squat.mp4`, `seated-calf-raise.mp4` (kursi harus masuk frame),
  `calf-pulse.mp4` (5-10 pulse MURNI di puncak — video angkat penuh tidak
  mewakili). `calf_raise_pulse` masuk FAST/SMALL_ROM (grid halus + longgar).
- `jump_squat`: yang terukur = repetisi dari sudut lutut; lompatan vertikal
  TIDAK diukur (butuh trajektori) — dicatat di `calibration_note`.
- Item referensi klien yang TIDAK diimplementasi (sengaja): sit-up
  (≡ crunch), plank/leg raise (abdominal sudah 5), Russian twist &
  mountain climber (rotasi/gerak cepat dua sendi — keterbatasan sudut 2D),
  fire hydrant (abduksi, preseden gagal shoulder_taps), hip thrust
  (redundan sudut + butuh bangku), Bulgarian split squat (≡ lunge +
  bangku), single-leg RDL (tidak dipilih), reverse plank (ditunda, back
  sudah 5), bent-knee = diwakili `seated_calf_raise` (soleus).

### 6.12 Konsolidasi 38 Config — Hapus Wall Sit/Hold, Pulse Kembali (2026-12-03)
- **Keputusan final:** `wall_sit` dan `calf_raise_hold` dihapus karena video
  kalibrasi tidak memadai (hold terukur 26.7 dtk < target 30; wall sit
  4.0/8.7 dtk dan terlalu tegak). `calf_raise_pulse` dikembalikan
  menggantikan hold. Registry **38 config**; UI **39 kartu** karena
  `pushup_diamond` tampil di 2 grup; thigh 4 kartu, calf tetap 5.
- **Batch A (n=2, 3 video calf download):** `calf_raise` 120/115,
  `calf_raise_single_leg` 120/100, `calf_raise_step` 130/100 — semuanya
  `exact_match`; single-leg naik dari pola s3-only ke smooth 5.
- **Batch B (6 video download):** `pushup_close_grip` 155/105 dan
  `pushup_decline` 135/90 naik ke `exact_match`. `bird_dog` video baru
  0 rep → tetap `needs_revalidation`; `prone_ytw` video baru 0 rep →
  tetap `provisional` (video lama SnapYT `exact_match` 1/1, belum
  dikonfirmasi ulang); `arm_circle` tetap `provisional`;
  `reverse_snow_angel` tetap `unstable`. Tidak dipaksakan.
- **`calf_raise_pulse` (n=1):** video "Calf-Raise-Pulses" (13.07 dtk,
  download) target visual 30 beat; detektor 2D @15 fps h5/s3 mendeteksi
  15 beat → `fallback`, **bukan** `exact_match`. Band 145/138°,
  `rom_reference` 24.17°, sisi kanan tidak tervalidasi. Butuh sampling
  lebih tinggi/metrik trajektori untuk pulse cepat.
- **Provenance:** semua video baru berasal dari download (bukan rekaman
  sendiri), diverifikasi lewat sudut 2D + review frame; sisi yang gagal
  track diterima selama sisi utama valid (preseden donkey kick R2).
- **Calibrator:** full run kini otoritatif (tidak merge baris report lama);
  `--only` tetap merge. `calf_raise_pulse` memakai override smooth 3 /
  hysteresis 5 karena default smooth 5 meredam beat sempit.
- Baris report/labels usang (`wall_sit`, `calf_raise_hold`, `calf-pulses`
  yang filenya tidak ada) dibersihkan.

---

## 7. Parameter yang Dihasilkan

| Parameter | Status | Catatan |
|---|---|---|
| Sudut sendi per frame | ✅ Wajib | Inti PoC |
| ROM per repetisi | ✅ Wajib | |
| Jumlah repetisi | ✅ Wajib | State machine |
| Consistency | ⚠️ Opsional | Jika ≥3 repetisi |
| Stability | ⚠️ Proxy | Goyangan pinggul (px), rule-based |
| Movement control | ⚠️ Diagnostik | Back Up; terpisah dari skor total |
| Skor kualitas 0–100 | ⚠️ Rule-based | Aturan sederhana, bukan validasi klinis |
| Feedback teknis | ⚠️ Rule-based | Saran otomatis dari ambang metrik |

---

## 8. Status Progres

### ✅ Selesai
- [x] Setup environment (Python 3.12.3, Windows)
- [x] Install dependensi (mediapipe, opencv, numpy, matplotlib, streamlit)
- [x] `requirements.txt` terkunci
- [x] Unduh model `pose_landmarker_full.task`
- [x] PoC squat: deteksi + sudut + visualisasi + CSV + grafik (3 repetisi terdeteksi)
- [x] Modularisasi `src/` (geometry, video_io, pose_estimator, metrics, visualize, report, pipeline) — 127/127 test passed
- [x] Pipeline end-to-end terbukti konsisten (selisih 0.000000° antar run)
- [x] Streamlit UI + fallback 3 sampel frame (mengatasi codec video yang tidak didukung browser) + tombol download
- [x] Dokumentasi akhir: README.md (panduan penguji) + PROJECT.md (asumsi, keterbatasan, log keputusan)
- [x] Migrasi Frontend dari Streamlit ke Flask + HTML/CSS murni (UI 100% sesuai mockup, i18n ID/EN, integrasi API)
- [x] Fitur web pendukung: login/registrasi (Flask-Login), riwayat privat per user (SQLite) + hapus riwayat, progress bar polling, preview video sebelum analisis
- [x] Arsitektur config-driven `src/movements/` — hasil squat refactor 100% identik (byte-identik)
- [x] 12 arketype gerakan (Squat, Push-up, Lunge, Deadlift, Plank, Overhead Press, Row, Calf Raise, Lateral Raise, Crunch, Glute Bridge)
- [x] Auto-Detect Decision Tree (`src/auto_detect.py`) — mode 100% otomatis tanpa dropdown; player video & grafik interaktif di halaman detail

### 📋 Berikutnya
- [ ] Testing dengan video nyata kondisi buruk (goyang, oklusi, durasi ekstrem)
- [ ] Kalibrasi ambang Auto-Detect & ROM feedback 12 gerakan dengan video nyata

---

## 9. Panduan Pengambilan Video (untuk Pengguna)

Ditampilkan sebagai panduan di UI (halaman Flask `index.html` & app.py legacy):

> ⚠️ **Panduan Perekaman Optimal**
> - Durasi 10–15 detik, seluruh tubuh terlihat dalam frame
> - Kamera statis (tripod), 2–3 m dari subjek, setinggi pinggul
> - Sudut pengambilan 60°–90° terhadap bidang gerak
> - Untuk squat/push-up: **dari samping** lebih baik
> - Pencahayaan cukup, latar kontras dengan subjek
> - Satu orang dalam frame, tanpa oklusi
>
> Video di luar kondisi ini tetap diproses, tetapi akurasi
> sudut dan deteksi landmark dapat menurun.

---

## 10. Keterbatasan & Asumsi

### Keterbatasan
1. Sudut yang diukur adalah **proyeksi 2D**, bukan sudut anatomis 3D.
2. Akurasi dipengaruhi perspektif, posisi kamera, oklusi, dan pencahayaan.
3. Sistem **belum divalidasi** terhadap penilaian ahli atau goniometer.
4. Klaim akurasi klinis **tidak didukung**.
5. ROM yang dihasilkan bukan pengukuran klinis tervalidasi.
6. Metrik consistency adalah **proxy visual**, bukan ukuran universal.
7. Auto-Detect (Decision Tree) dan threshold 12 gerakan adalah **heuristik prototype** — belum dikalibrasi/diuji dengan video nyata untuk semua gerakan.
8. Threshold Back Up 160°, `rom_reference` 42°, dan movement control adalah **provisional**; baru diuji pada 1 video dan bukan standar klinis.
9. Threshold kalibrasi Fase A **tidak invariant terhadap sudut kamera**: sudut 2D piksel berubah dengan perspektif, sehingga threshold side-view tidak berlaku untuk rekaman front-view (dan sebaliknya) tanpa kalibrasi terpisah.
10. 14 config baru hasil kalibrasi Fase A berasal dari **1 video per gerakan** (B/C-provisional); 7 config non-exact tidak siap produksi.

### Asumsi
1. Video memenuhi protokol pengambilan (side view, 1 orang, full body).
2. Landmark dengan visibility ≥ 0.5 dianggap dapat dipercaya.
3. Repetisi dideteksi dari perubahan sudut, bukan dari ground truth.
4. Threshold state machine dapat dikalibrasi ulang per video.

### Yang Belum Tersedia
- Rubrik penilaian ahli
- Data pembanding (video dengan skor ahli)
- Protokol validasi & reliabilitas
- Sampel subjek penelitian

**Konsekuensi:** Klaim validitas/reliabilitas **belum dapat dinyatakan**.

---

## 11. Rancangan Evaluasi (Draft)

### Technical Testing
- [x] Aplikasi berjalan di Windows lokal (Streamlit health 200; kini Flask `GET /` 200)
- [x] Video valid diproses tanpa error
- [ ] Video rusak ditolak dengan pesan jelas (unit test lolos, UI manual belum diuji)
- [x] Sudut konsisten antar-run (test–retest internal: 2 run, selisih CSV 0.000000°)
- [x] Waktu proses tercatat (~12–30 detik untuk video 11.8 detik)

### Validasi Ilmiah (menunggu data)
- [ ] Bandingkan sudut sistem vs goniometer
- [ ] Bandingkan sudut sistem vs penilaian ahli
- [ ] Reliabilitas inter-rater (2 ahli, video sama)
- [ ] Reliabilitas test–retest (subjek sama, 2 sesi)
- [ ] Uji statistik: ICC, Bland–Altman, korelasi

---

## 12. Prinsip Pengembangan

1. **Bekerja bertahap**, tidak membangun semua fitur sekaligus.
2. **Modularitas ketat**: Satu file = satu tanggung jawab (UI, Pipeline, Geometri, dll).
3. **Selalu jalankan test** setelah implementasi (223 unit test).
4. **Jujur pada hasil**: Jangan klaim fitur berjalan jika belum diuji dengan data nyata.
5. **Jangan tambah dependensi** di luar yang terkunci tanpa persetujuan.
6. **Laporkan error/gagal** apa adanya, jangan di-*bypass*.

---

## 13. Log Keputusan (Technical)

| Tanggal | Keputusan | Alasan |
|---|---|---|
| 2026-10-15 | Pakai video 5–10 detik, bukan foto | Foto tidak bisa hitung ROM/repetisi/consistency |
| 2026-10-15 | Pakai MediaPipe Tasks API | `mp.solutions` dihapus di MediaPipe 1.1.1 |
| 2026-10-16 | Rep counting pakai state machine eksplisit dengan hysteresis | Lebih stabil dari peak detection pada sinyal ber-noise |
| 2026-10-16 | Sudut dihitung di ruang piksel, bukan ruang ternormalisasi | Ruang ternormalisasi anisotropik (beda ~10°/frame pada video 16:9) |
| 2026-10-17 | `streamlit` ditambahkan ke requirements | Dibutuhkan untuk UI Web Dashboard |
| 2026-10-17 | Fallback 3 sampel frame JPG menggantikan `st.video` | Browser modern tidak mendukung codec mp4v secara native |
| 2026-10-23 | Menambahkan skor kualitas (0–100), stabilitas (%) & feedback teknis **rule-based** + disclaimer di UI | Permintaan mockup UI klien; aturan matematika transparan — bukan AI maupun validasi klinis |
| 2026-10-23 | Reset total (hasil + file uploader) via pola flag `_clear_pending`; anti-stale: hasil disembunyikan + hint saat file berubah | State widget Streamlit hanya boleh dihapus sebelum widget terinstansiasi; signature (nama+ukuran file) deteksi file berganti tanpa menghapus data diam-diam |
| 2026-10-23 | Tombol Reset `disabled` dihitung dari (ada hasil **atau** ada file), bukan dari hasil saja | `analysis_result` baru diset setelah tombol dirender pada run yang sama → Reset lama tetap abu-abu sampai run berikutnya; versi ini aktif sejak file ter-upload sehingga selalu bisa di-klik setelah analisis |
| 2026-10-23 | Tombol 🔄 Reset custom **dihapus**; hapus file = X bawaan uploader, hasil disembunyikan otomatis saat file berubah (anti-stale) | Duplikasi kontrol membingungkan; mesin flag Reset memunculkan bug disabled-timing — fewer stateful widgets = fewer Streamlit bugs |
| 2026-10-23 | Durasi panduan diubah 5–10 → 10–15 detik | Permintaan klien; video lebih panjang memberi lebih banyak frame per repetisi; video demo 11.8s kini sesuai panduan |
| 2026-10-25 | Migrasi UI dari Streamlit ke Flask + HTML murni | Streamlit terlalu terbatas untuk mencapai desain mockup 100%; Flask memisahkan Frontend (HTML/JS) dan Backend (Python/AI) secara bersih. |
| 2026-11-09 | Implementasi 12 gerakan arketipe dan Decision Tree Auto-Detect | Sistem 100% otomatis tanpa dropdown; 12 config di `src/movements/` + klasifikasi postur (horizontal, asimetri kiri-kanan, torso, ROM sendi) di `src/auto_detect.py` |
| 2026-11-19 | Back Up: threshold 160°, `rom_reference` 42°, movement control diagnostik, output `joint_angle.*` | Kalibrasi provisional dari 1 video (5 repetisi, sudut 149–180°); movement control tidak masuk skor dan bukan validasi klinis. Perlu minimal 3 video berlabel. |
| 2026-11-26 | Kalibrasi Fase A: +14 config baru (registry 26), field `hysteresis`/`smooth_window`/`calibration_status`/`calibration_note`, 4 push-up lama dibekukan | Threshold side-view tidak diterapkan ke config front (sudut 2D tidak invariant terhadap perspektif); `reverse_plank` ditunda (video 7.8 dtk < target 30 dtk); 7 config non-exact hanya untuk riset. |
| 2026-12-01 | Kalibrasi Fase B: +7 config bagian bawah tubuh (registry 33); 8 grup otot kini 3-5 latihan | Semua n=1 (provisional); `calf_raise_single_leg` sempat diganti pulse (video pertama gagal: separasi 7.4 deg, 0 rep) lalu dikembalikan - video "dynamic single-leg calf raise standing" valid (11 rep, 120/100 h5/s3, hanya stabil smooth 3); `wall_sit` video belum direkam (fase 2, 2-3 video, sudut 60-90 deg); sudut 2D tidak invariant terhadap perspektif. |
| 2026-12-02 | Kalibrasi batch 2-3: 6 exact_match baru (leg_raise L2, reverse_lunge R1, jump_squat L9/R9 via FAST_MOVEMENTS, seated_calf_raise L3, single_leg_glute_bridge percobaan-2 R2, semua margin 12-20 deg) + calf_raise_step UNSTABLE (L4/4, 130/100, margin 5.7 deg) menggantikan calf_raise_pulse; registry tetap 39 | calf_raise_pulse dihapus (2 video pulse gagal: sudut 140-180 deg - bukan zona jinjit); wall_sit masih butuh rekaman ulang (hold 4.0/8.7 dtk vs 30); 11 exact_match + 1 unstable + 2 provisional. |
| 2026-12-03 | Batch A (n=2, 3 video calf download): calf_raise 120/115, single_leg 120/100 s5, step 130/100 — semua exact_match | Video download diverifikasi via sudut; single-leg naik dari s3-only; step naik dari unstable. |
| 2026-12-03 | Batch B (6 video download): close_grip 155/105 & decline 135/90 exact_match; 4 lainnya tetap non-exact | bird_dog 0 rep → needs_revalidation; prone_ytw 0 rep → tetap provisional (video lama SnapYT exact 1/1); arm_circle provisional; reverse_snow_angel unstable. Jujur, tidak dipaksakan. |
| 2026-12-03 | Batch C: hapus wall_sit & calf_raise_hold, pulse kembali; registry 39→38, kartu 40→39, thigh 4 | Video hold/wall sit gagal target durasi; pulse n=1 target visual 30 beat, detektor 15 beat (fallback, bukan exact) — band 145/138 s3/h5. Calibrator full run otoritatif; report/labels usang dibersihkan. |

---

## 14. Konfigurasi & Roadmap Gerakan

Arsitektur `src/movements/` memungkinkan penambahan gerakan baru tanpa
menyentuh pipeline utama.

- State machine, konsistensi & skor tetap di `src/metrics.py` (generic).
- Ambang sudut, indeks landmark & pesan feedback **per gerakan** di `src/movements/<nama>.py` (38 config: 12 legacy + 14 Fase A + 7 Fase B + 5 kelengkapan/batch akhir; `template.py` hanya template).
- Config hasil kalibrasi membawa `calibration_status` (`exact_match` /
  `provisional` / `unstable` / `needs_revalidation` /
  `needs_trajectory_metric`); yang non-exact hanya untuk riset, tidak
  diekspos UI.
- `reverse_plank` ditunda sampai ada video hold ≥30 dtk.
- Kalibrasi front-view untuk 4 push-up lama masih menunggu video berlabel.
- Gerakan baru = file config baru + registrasi di `__init__.py`.
- Validasi ilmiah: perbandingan hasil AI dengan rubrik ahli/instruktur.

---

*Terakhir diperbarui: 2026-12-03*
