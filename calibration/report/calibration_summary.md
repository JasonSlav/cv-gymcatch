# Calibration Report (Provisional)

Dibuat otomatis oleh `calibrate_movements.py`.

> **PROVISIONAL**: hanya 1 video per gerakan. Ini bukan validasi klinis.
> Threshold perlu dikonfirmasi dari plot sebelum dipakai final.

## Metode
- Sampling sekitar 15 fps.
- Grid up/down +/-15 derajat (step 5), hysteresis [5.0, 10.0, 15.0], smoothing [3, 5, 7].
- Gap minimum up-down 5 derajat.
- Filter repetisi: durasi >= 0.5 dtk (0.3 dtk untuk gerakan cepat), ROM >= 10 derajat (8 derajat untuk ROM kecil).
- Setiap repetisi divalidasi posisinya: valley harus local minimum, durasi/ROM lolos filter, dan tidak ada valley berdekatan.
- Kecocokan jumlah rep TIDAK otomatis berarti bebas false positive; lihat kolom `false_positive_check` dan `validated_rep_times_sec`.

## Status validasi
- `exact_match`: target per-sisi terpenuhi dan stabil di smoothing 3/5/7.
- `unstable`: target terpenuhi pada satu smoothing tetapi tidak stabil.
- `fallback`: target tidak terpenuhi persis; angka adalah fallback.
- `needs_revalidation`: video belum cukup untuk menyelesaikan target.
- `needs_trajectory_metric`: metrik sudut tidak mampu memisahkan target.
- `provisional`: hasil sementara (video pendek/threshold rendah).
- `static_duration`: target durasi, bukan jumlah rep.

## Hasil
| Movement | Validation | Target L/R | Actual L/R | Stable | Margin | Down/Up | Hyst | Reps used | ROM p75 | Confidence | Notes |
|---|---|---|---|---|---:|---:|---:|---:|---:|---|---|
| arm_circle | provisional | -/3 | -/3 | no | 4.7 | 60.0/65.0 | 5.0 | 3 | 70.8 | C-provisional | Updated video; shoulder-angle may still need trajectory metric; Video 2.6 dtk; threshold rendah (up=65/down=60); 3 rep hanya stabil di smooth 3; smooth 7 = 0. PROVISIONAL; status=provisional; s3=L?/R3 s5=L?/R3 s7=L?/R0 |
| bird_dog | needs_revalidation | 1/2 | 1/2 | yes | 7.0 | 120.0/150.0 | 5.0 | 2 | 68.6 | C-provisional | Slow rep; verify candidate count from plot; Target ideal 2/2. Rep ke-2 kiri tidak selesai: video berakhir sebelum kembali ke posisi awal. Perlu rekaman ulang; status=needs_revalidation; s3=L1/R2 s5=L1/R2 s7=L1/R2 |
| pushup_close_grip | unstable | 3/- | 3/- | no | 5.9 | 75.0/150.0 | 5.0 | 3 | 97.3 | C-provisional | Catatan: verifikasi margin threshold dari kurva; status=unstable; s3=L3/R? s5=L3/R? s7=L2/R? |
| pushup_decline | unstable | 5/- | 5/- | no | 12.3 | 100.0/145.0 | 5.0 | 5 | 76.8 | C-provisional | Rep ke-5 di tepi akhir video; terdeteksi pada smooth 3/5 tapi hilang di smooth 7. Wajib verifikasi visual; status=unstable; s3=L5/R? s5=L5/R? s7=L4/R? |
| plank_downward_dog | exact_match | -/3 | -/3 | yes | 10.5 | 105.0/155.0 | 5.0 | 3 | 83.5 | B-provisional | status=exact_match; s3=L?/R3 s5=L?/R3 s7=L?/R3 |
| pushup_incline | exact_match | 3/- | 3/- | yes | 18.2 | 80.0/160.0 | 5.0 | 3 | 120.1 | B-provisional | status=exact_match; s3=L3/R? s5=L3/R? s7=L3/R? |
| shoulder_taps | needs_trajectory_metric | 5/6 | 5/6 | no | 0.5 | 36.0/43.0 | 5.0 | 6 | 22.6 | C-provisional | Updated front view; Diagnostik sudut: 5/6 hanya pada smooth 5 dengan margin <1 derajat; tidak stabil (smooth 3 = 7/7; smooth 7 = 4/5). Target 5/6 BELUM tervalidasi; perlu wrist-trajectory. Threshold TIDAK diklaim memenuhi target; status=needs_trajectory_metric; s3=L7/R7 s5=L5/R6 s7=L4/R5 |
| plank_up_down | exact_match | 5/- | 5/- | yes | 7.7 | 90.0/155.0 | 5.0 | 5 | 97.3 | B-provisional | Sisi kanan undercount (4); target divalidasi pada sisi kiri; status=exact_match; s3=L5/R? s5=L5/R? s7=L5/R? |
| prone_ytw | exact_match | 1/- | 1/- | yes | 16.7 | 75.0/160.0 | 5.0 | 1 | 152.9 | C-provisional | Verify shoulder-angle candidate count; status=exact_match; s3=L1/R? s5=L1/R? s7=L1/R? |
| reverse_plank | static_duration | -/- | -/- | - | - | -/- | - |  | - | provisional-static | Video shorter than 30s target duration; Target 30 dtk adalah target durasi bukan hasil aktual. Video hold hanya 7.8 dtk |
| reverse_snow_angel | unstable | 4/- | 4/- | no | 11.4 | 125.0/135.0 | 5.0 | 4 | 42.7 | C-provisional | Updated front/overhead view; Validitas frame rendah; verifikasi visual wajib; status=unstable; s3=L4/R? s5=L4/R? s7=L3/R? |
| bicep_curl_self_resisted | exact_match | -/4 | -/4 | yes | 15.7 | 115.0/125.0 | 5.0 | 4 | 46.5 | C-provisional | Verify elbow-angle candidate count; status=exact_match; s3=L?/R4 s5=L?/R4 s7=L?/R4 |
| superman | exact_match | 5/5 | 5/5 | yes | 1.8 | 168.0/173.0 | 5.0 | 5 | 17.9 | C-provisional | Small ROM; verify from plot; ROM kecil (~17 derajat); gap threshold 5 derajat; exact_match stabil di smooth 3/5/7; status=exact_match; s3=L5/R5 s5=L5/R5 s7=L5/R5 |
| pushup_triceps | exact_match | 4/4 | 4/4 | yes | 6.6 | 125.0/150.0 | 5.0 | 4 | 108.2 | B-provisional | status=exact_match; s3=L4/R4 s5=L4/R4 s7=L4/R4 |
| wall_walk_hold | exact_match | -/1 | -/1 | yes | 8.1 | 25.0/115.0 | 5.0 | 1 | 118.7 | B-provisional | Updated video is wall-walk reps; STATIC mode + override up=115/down=25 untuk stabilitas smoothing; status=exact_match; s3=L?/R1 s5=L?/R1 s7=L?/R1 |
| pushup_diamond | exact_match | -/3 | -/3 | yes | 11.5 | 130.0/145.0 | 5.0 | 3 | 51.3 | B-provisional | Shared chest/arms; status=exact_match; s3=L?/R3 s5=L?/R3 s7=L?/R3 |
| pushup_pike | exact_match | -/3 | -/3 | yes | 11.5 | 105.0/140.0 | 5.0 | 3 | 73.7 | C-provisional | Weak screening separation; verify plot; status=exact_match; s3=L?/R3 s5=L?/R3 s7=L?/R3 |
| pushup_standard | exact_match | -/3 | -/3 | yes | 17.0 | 100.0/140.0 | 5.0 | 3 | 81.5 | B-provisional | status=exact_match; s3=L?/R3 s5=L?/R3 s7=L?/R3 |
| pushup_wide | exact_match | -/3 | -/3 | yes | 14.5 | 100.0/140.0 | 5.0 | 3 | 76.5 | B-provisional | status=exact_match; s3=L?/R3 s5=L?/R3 s7=L?/R3 |

## Kasus belum tervalidasi penuh
### Needs revalidation (video belum lengkap)
- `bird_dog` - Slow rep; verify candidate count from plot; Target ideal 2/2. Rep ke-2 kiri tidak selesai: video berakhir sebelum kembali ke posisi awal. Perlu rekaman ulang; status=needs_revalidation; s3=L1/R2 s5=L1/R2 s7=L1/R2

### Needs trajectory metric (sudut tidak cukup)
- `shoulder_taps` - Updated front view; Diagnostik sudut: 5/6 hanya pada smooth 5 dengan margin <1 derajat; tidak stabil (smooth 3 = 7/7; smooth 7 = 4/5). Target 5/6 BELUM tervalidasi; perlu wrist-trajectory. Threshold TIDAK diklaim memenuhi target; status=needs_trajectory_metric; s3=L7/R7 s5=L5/R6 s7=L4/R5

### Unstable (tidak stabil lintas smoothing)
- `pushup_close_grip` - Catatan: verifikasi margin threshold dari kurva; status=unstable; s3=L3/R? s5=L3/R? s7=L2/R?
- `pushup_decline` - Rep ke-5 di tepi akhir video; terdeteksi pada smooth 3/5 tapi hilang di smooth 7. Wajib verifikasi visual; status=unstable; s3=L5/R? s5=L5/R? s7=L4/R?
- `reverse_snow_angel` - Updated front/overhead view; Validitas frame rendah; verifikasi visual wajib; status=unstable; s3=L4/R? s5=L4/R? s7=L3/R?

### Provisional (video pendek / threshold rendah)
- `arm_circle` - Updated video; shoulder-angle may still need trajectory metric; Video 2.6 dtk; threshold rendah (up=65/down=60); 3 rep hanya stabil di smooth 3; smooth 7 = 0. PROVISIONAL; status=provisional; s3=L?/R3 s5=L?/R3 s7=L?/R0

### Static duration (target durasi, bukan hasil)
- `reverse_plank` - Video shorter than 30s target duration; Target 30 dtk adalah target durasi bukan hasil aktual. Video hold hanya 7.8 dtk


## Langkah berikutnya
1. Buka plot di `output/calibration/curves/` dan validasi posisi tiap rep.
2. Konfirmasi `calibration/labels.csv` (target per-sisi + status).
3. Tunggu ACC sebelum menulis konfigurasi gerakan Python.
