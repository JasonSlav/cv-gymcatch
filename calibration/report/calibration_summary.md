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
| calf_raise_single_leg | fallback | -/- | 2/0 | - | - | 135.0/140.1 | - | 0 | - | C-provisional | Gerakan baru bagian bawah tubuh; threshold config PROVISIONAL. Target 3-5 rep per sisi; Separasi 7.4 derajat, 0 rep tervalidasi, video terlalu pendek/ROM dangkal. Rekam ulang: video lebih panjang (>=3 rep), ROM penuh, telapak kaki jelas. |
| calf_raise_pulse | fallback | -/- | 1/0 | - | - | 158.9/174.1 | - | 1 | 21.9 | C-provisional | Kelengkapan 5 per grup; threshold PROVISIONAL (zona puncak). Target 5-10 PULSE MURNI di puncak (bukan angkat penuh); Sudut ankle 140-180 derajat - BUKAN zona jinjit (95-130); video kemungkinan gerakan lain/bukan pulse. Rekam ulang: naik ke jinjit penuh dulu, lalu 5-10 beat kecil 2-4 cm TANPA tumit menyentuh lantai. |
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
| reverse_snow_angel | fallback | -/- | 9/- | - | - | 40.2/140.8 | - | 9 | 137.2 | C-provisional | New recording; camera side (v1 front/overhead) - not comparable to v1 threshold; Target reps left blank until human reviews plot/video; camera side (v1 front) |
| arm_circle | provisional | 4/4 | 2/3 | no | 66.1 | 80.0/85.0 | 5.0 | 3 | 158.3 | C-provisional | New recording; front view same angle as v1; direction variant only; Candidate reps provisional (observed 4/4); NOT confirmed; front view same angle as v1; status=provisional; s3=L2/R3 s5=L2/R3 s7=L2/R3 |
| arm_circle | provisional | 3/2 | 2/2 | no | 22.1 | 40.0/45.0 | 5.0 | 2 | 122.9 | C-provisional | New recording; front view same angle as v1; short clip 7.4s; direction variant only; Candidate reps provisional (observed L3/R2); NOT confirmed; short clip 7.4s; front view; status=provisional; s3=L2/R2 s5=L2/R2 s7=L2/R2 |
| reverse_plank | static_duration | -/- | -/- | - | - | -/- | - |  | - | provisional-static | New recording; observed hold ~17s (observation; not a standard target); Observed hold ~17s; observation only - NOT a standard target or ground truth |
| bird_dog | fallback | -/- | 1/1 | - | - | 101.3/153.1 | - | 1 | 79.2 | C-provisional | New recording; same movement as v1; camera side; slow-hold pattern differs (unconfirmed); No rep target; slow-hold pattern differs from v1; needs human review |
| prone_ytw | fallback | 2/- | -/- | - | - | 70.0/140.0 | 5.0 |  | - | C-provisional | New recording; same movement as v1; camera side (v1 front) - not comparable; Candidate L2/R provisional from observation; NOT confirmed; camera side (v1 front); tidak ada repetisi valid |
| wall_walk_hold | fallback | -/- | -/- | - | - | 25.0/115.0 | - | 0 | - | C-provisional | New recording; inverted/oblique; STATIC mode; multi-cycle; No rep target; multi-cycle inverted pose; needs human review |
| glute_bridge | exact_match | 3/3 | 3/3 | yes | 15.4 | 155.0/160.0 | 5.0 | 3 | 57.2 | B-provisional | Gerakan baru bagian bawah tubuh; threshold config PROVISIONAL. Target 3-5 rep per sisi; status=exact_match; s3=L3/R3 s5=L3/R3 s7=L3/R3 |
| donkey_kick | exact_match | -/2 | -/2 | yes | 5.1 | 90.0/165.0 | 5.0 | 2 | 122.3 | B-provisional | Gerakan baru bagian bawah tubuh; threshold config PROVISIONAL. Target 3-5 rep per sisi; status=exact_match; s3=L?/R2 s5=L?/R2 s7=L?/R2 |
| lunge | exact_match | 3/3 | 3/3 | yes | 16.4 | 90.0/150.0 | 5.0 | 3 | 104.2 | B-provisional | Gerakan baru bagian bawah tubuh; threshold config PROVISIONAL. Target 3-5 rep per sisi; status=exact_match; s3=L3/R3 s5=L3/R3 s7=L3/R3 |
| wall_sit |  | -/- | -/- | - | - | -/- | - |  | - |  | File tidak ditemukan |
| calf_raise | exact_match | -/2 | -/2 | yes | 10.3 | 105.0/110.0 | 5.0 | 2 | 31.1 | B-provisional | Gerakan baru bagian bawah tubuh; threshold config PROVISIONAL; foot index rawan noise. Target 3-5 rep per sisi; status=exact_match; s3=L?/R2 s5=L?/R2 s7=L?/R2 |
| calf_raise_single_leg | fallback | 11/- | 7/- | no | 0.0 | 100.0/120.0 | 5.0 | 7 | 24.2 | C-provisional | Video "dynamic single-leg calf raise standing" (11 angkat cepat). Kalibrasi: 120/100 h5/s3; Gerakan baru bagian bawah tubuh; pulse di puncak jinjit; threshold config PROVISIONAL (estimasi dari calf_raise). Target 3-5 pulse; status=fallback; s3=L13/R? s5=L7/R? s7=L0/R? |
| calf_raise_hold | static_duration | -/- | -/- | - | - | -/- | - |  | - | provisional-static | Gerakan baru bagian bawah tubuh; band config PROVISIONAL. Target tahan 30 dtk |
| leg_raise | exact_match | 2/- | 2/- | yes | 17.3 | 100.0/160.0 | 5.0 | 2 | 97.4 | B-provisional | Kelengkapan 5 per grup; threshold PROVISIONAL (estimasi geometri). Target 3-5 rep; status=exact_match; s3=L2/R? s5=L2/R? s7=L2/R? |
| single_leg_glute_bridge | fallback | -/- | -/1 | - | - | 81.0/84.7 | - | 0 | - | C-provisional | Kelengkapan 5 per grup; threshold PROVISIONAL (menyalin glute_bridge). Target 3-5 rep; Pinggul tidak pernah terangkat (sudut 75-87 derajat, puncak hanya 175 sesaat); video 5.2 dtk. Rekam ulang: bridge penuh 3-5 rep, pinggul naik sampai bahu-pinggul-lutut lurus, side view. |
| reverse_lunge | exact_match | -/1 | -/1 | yes | 19.7 | 90.0/155.0 | 5.0 | 1 | 104.4 | B-provisional | Kelengkapan 5 per grup; threshold PROVISIONAL (menyalin lunge). Target 3-5 rep; status=exact_match; s3=L?/R1 s5=L?/R1 s7=L?/R1 |
| jump_squat | exact_match | 9/9 | 9/9 | yes | 17.3 | 141.0/153.0 | 5.0 | 9 | 83.2 | B-provisional | Kelengkapan 5 per grup; threshold PROVISIONAL (menyalin squat_standard). Target 3-5 rep; status=exact_match; s3=L9/R9 s5=L9/R9 s7=L9/R9 |
| seated_calf_raise | exact_match | 3/- | 3/- | yes | 18.4 | 115.0/125.0 | 5.0 | 3 | 48.9 | B-provisional | Kelengkapan 5 per grup; threshold PROVISIONAL (menyalin calf_raise). Target 3-5 rep; status=exact_match; s3=L3/R? s5=L3/R? s7=L3/R? |
| calf_raise_step | fallback | 4/- | 2/- | no | 10.6 | 100.0/105.0 | 15.0 | 2 | 37.4 | C-provisional | Pengganti calf_raise_pulse. Target 3-5 rep PENUH: turun sampai tumit di bawah bibir step; status=fallback; s3=L0/R? s5=L2/R? s7=L0/R? |
| wall_sit | static_duration | -/- | -/- | - | - | -/- | - |  | - | provisional-static | Video kalibrasi wall sit 1/2 (fase 2); band config PROVISIONAL. Target tahan 30 dtk |
| wall_sit | static_duration | -/- | -/- | - | - | -/- | - |  | - | provisional-static | Video kalibrasi wall sit 2/2 (fase 2); band config PROVISIONAL. Target tahan 30 dtk |
| single_leg_glute_bridge | exact_match | -/2 | -/2 | yes | 12.4 | 145.0/155.0 | 5.0 | 2 | 42.5 | B-provisional | Video kalibrasi ulang (percobaan 2). Target 3-5 rep bridge penuh (pinggul naik sampai bahu-pinggul-lutut lurus); status=exact_match; s3=L?/R2 s5=L?/R2 s7=L?/R2 |
| calf_raise | exact_match | 5/5 | 5/5 | yes | 7.1 | 115.0/120.0 | 5.0 | 5 | 26.6 | B-provisional | Video 2 (download; status=exact_match; s3=L5/R5 s5=L5/R5 s7=L5/R5 |
| calf_raise_single_leg | exact_match | -/4 | -/4 | yes | 2.9 | 100.0/120.0 | 5.0 | 4 | 34.1 | B-provisional | Video 2 (download; kaki angkat diam 126-140; status=exact_match; s3=L?/R4 s5=L?/R4 s7=L?/R4 |
| calf_raise_step | exact_match | 6/6 | 6/6 | yes | 5.7 | 105.0/125.0 | 5.0 | 6 | 61.0 | C-provisional | Video 2 (download; ROM 76-152; status=exact_match; s3=L6/R6 s5=L6/R6 s7=L6/R6 |
| bird_dog | fallback | -/- | -/- | - | - | 104.8/160.4 | - | 0 | - | C-provisional | Video 2 (download |
| arm_circle | fallback | -/- | 2/2 | - | - | 38.5/140.5 | - | 2 | 147.1 | C-provisional | Video 3 (download |
| prone_ytw | fallback | -/- | -/- | - | - | 34.3/106.2 | - | 0 | - | C-provisional | Video 3 (download |
| pushup_close_grip | fallback | -/- | 3/- | - | - | 100.7/159.5 | - | 3 | 85.2 | C-provisional | Video 2 (download |
| pushup_decline | fallback | -/- | -/3 | - | - | 83.5/140.9 | - | 3 | 79.3 | C-provisional | Video 3 (download |
| reverse_snow_angel | fallback | -/- | 2/4 | - | - | 29.7/141.3 | - | 4 | 164.2 | C-provisional | Video 3 (download; bimodal bahu ~10-20 <-> ~161-177; tracking L intermiten). Harap naik dari unstable. |

## Kasus belum tervalidasi penuh
### Needs revalidation (video belum lengkap)
- `bird_dog` - Slow rep; verify candidate count from plot; Target ideal 2/2. Rep ke-2 kiri tidak selesai: video berakhir sebelum kembali ke posisi awal. Perlu rekaman ulang; status=needs_revalidation; s3=L1/R2 s5=L1/R2 s7=L1/R2

### Needs trajectory metric (sudut tidak cukup)
- `shoulder_taps` - Updated front view; Diagnostik sudut: 5/6 hanya pada smooth 5 dengan margin <1 derajat; tidak stabil (smooth 3 = 7/7; smooth 7 = 4/5). Target 5/6 BELUM tervalidasi; perlu wrist-trajectory. Threshold TIDAK diklaim memenuhi target; status=needs_trajectory_metric; s3=L7/R7 s5=L5/R6 s7=L4/R5

### Unstable (tidak stabil lintas smoothing)
- `pushup_close_grip` - Catatan: verifikasi margin threshold dari kurva; status=unstable; s3=L3/R? s5=L3/R? s7=L2/R?
- `pushup_decline` - Rep ke-5 di tepi akhir video; terdeteksi pada smooth 3/5 tapi hilang di smooth 7. Wajib verifikasi visual; status=unstable; s3=L5/R? s5=L5/R? s7=L4/R?
- `reverse_snow_angel` - Updated front/overhead view; Validitas frame rendah; verifikasi visual wajib; status=unstable; s3=L4/R? s5=L4/R? s7=L3/R?

### Fallback (target tidak terpenuhi persis)
- `calf_raise_single_leg` - Gerakan baru bagian bawah tubuh; threshold config PROVISIONAL. Target 3-5 rep per sisi; Separasi 7.4 derajat, 0 rep tervalidasi, video terlalu pendek/ROM dangkal. Rekam ulang: video lebih panjang (>=3 rep), ROM penuh, telapak kaki jelas.
- `calf_raise_pulse` - Kelengkapan 5 per grup; threshold PROVISIONAL (zona puncak). Target 5-10 PULSE MURNI di puncak (bukan angkat penuh); Sudut ankle 140-180 derajat - BUKAN zona jinjit (95-130); video kemungkinan gerakan lain/bukan pulse. Rekam ulang: naik ke jinjit penuh dulu, lalu 5-10 beat kecil 2-4 cm TANPA tumit menyentuh lantai.
- `reverse_snow_angel` - New recording; camera side (v1 front/overhead) - not comparable to v1 threshold; Target reps left blank until human reviews plot/video; camera side (v1 front)
- `bird_dog` - New recording; same movement as v1; camera side; slow-hold pattern differs (unconfirmed); No rep target; slow-hold pattern differs from v1; needs human review
- `prone_ytw` - New recording; same movement as v1; camera side (v1 front) - not comparable; Candidate L2/R provisional from observation; NOT confirmed; camera side (v1 front); tidak ada repetisi valid
- `wall_walk_hold` - New recording; inverted/oblique; STATIC mode; multi-cycle; No rep target; multi-cycle inverted pose; needs human review
- `calf_raise_single_leg` - Video "dynamic single-leg calf raise standing" (11 angkat cepat). Kalibrasi: 120/100 h5/s3; Gerakan baru bagian bawah tubuh; pulse di puncak jinjit; threshold config PROVISIONAL (estimasi dari calf_raise). Target 3-5 pulse; status=fallback; s3=L13/R? s5=L7/R? s7=L0/R?
- `single_leg_glute_bridge` - Kelengkapan 5 per grup; threshold PROVISIONAL (menyalin glute_bridge). Target 3-5 rep; Pinggul tidak pernah terangkat (sudut 75-87 derajat, puncak hanya 175 sesaat); video 5.2 dtk. Rekam ulang: bridge penuh 3-5 rep, pinggul naik sampai bahu-pinggul-lutut lurus, side view.
- `calf_raise_step` - Pengganti calf_raise_pulse. Target 3-5 rep PENUH: turun sampai tumit di bawah bibir step; status=fallback; s3=L0/R? s5=L2/R? s7=L0/R?
- `bird_dog` - Video 2 (download
- `arm_circle` - Video 3 (download
- `prone_ytw` - Video 3 (download
- `pushup_close_grip` - Video 2 (download
- `pushup_decline` - Video 3 (download
- `reverse_snow_angel` - Video 3 (download; bimodal bahu ~10-20 <-> ~161-177; tracking L intermiten). Harap naik dari unstable.

### Provisional (video pendek / threshold rendah)
- `arm_circle` - Updated video; shoulder-angle may still need trajectory metric; Video 2.6 dtk; threshold rendah (up=65/down=60); 3 rep hanya stabil di smooth 3; smooth 7 = 0. PROVISIONAL; status=provisional; s3=L?/R3 s5=L?/R3 s7=L?/R0
- `arm_circle` - New recording; front view same angle as v1; direction variant only; Candidate reps provisional (observed 4/4); NOT confirmed; front view same angle as v1; status=provisional; s3=L2/R3 s5=L2/R3 s7=L2/R3
- `arm_circle` - New recording; front view same angle as v1; short clip 7.4s; direction variant only; Candidate reps provisional (observed L3/R2); NOT confirmed; short clip 7.4s; front view; status=provisional; s3=L2/R2 s5=L2/R2 s7=L2/R2

### Static duration (target durasi, bukan hasil)
- `reverse_plank` - Video shorter than 30s target duration; Target 30 dtk adalah target durasi bukan hasil aktual. Video hold hanya 7.8 dtk
- `reverse_plank` - New recording; observed hold ~17s (observation; not a standard target); Observed hold ~17s; observation only - NOT a standard target or ground truth
- `calf_raise_hold` - Gerakan baru bagian bawah tubuh; band config PROVISIONAL. Target tahan 30 dtk
- `wall_sit` - Video kalibrasi wall sit 1/2 (fase 2); band config PROVISIONAL. Target tahan 30 dtk
- `wall_sit` - Video kalibrasi wall sit 2/2 (fase 2); band config PROVISIONAL. Target tahan 30 dtk


## Langkah berikutnya
1. Buka plot di `output/calibration/curves/` dan validasi posisi tiap rep (report ada di calibration/report/).
2. Konfirmasi `calibration/labels.csv` (target per-sisi + status).
3. Tunggu ACC sebelum menulis konfigurasi gerakan Python.
