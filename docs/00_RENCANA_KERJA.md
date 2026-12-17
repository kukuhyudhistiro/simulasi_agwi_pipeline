# Rencana Kerja: Simulasi Pipeline A-GWi (Paper 2)

Status: **Langkah 0–7 selesai** (17 Des 2026). Dokumen ini mencatat rencana, keputusan, dan hasil tiap langkah;
dokumentasi pakai ada di `01_`–`05_` dan README.

Tujuan: simulasi animatif setiap stage A-GWi, dengan pola dan kualitas yang sama seperti
[simulasi_pipeline_gwiodps](../../simulasi_pipeline_gwiodps) (<https://pipelinegwiodps.vercel.app/>):
4 panel per frame (Formula, Visualisasi, Trace numerik, Kode), kode rujukan dijalankan apa
adanya di browser lewat Pyodide, badge fidelitas hasil cek runtime, UI ID/EN, tema terang/gelap.

## 0. Sumber kebenaran

| Sumber | Isi | Lokasi |
|---|---|---|
| Naskah terbit | Yudhistiro, Basuki, Rijati, *Adaptive Imaginary Gabor Wavelet: Per-Pixel Kernel Modulation via Local Gradient Activity for Edge-Based Boundary Detection*, JESA 59(9): 2495–2508, 2026, doi:10.18280/jesa.590906 | `paper AGWi/Tanda Bukti Accepted dan Korespondensi/jesa_59.09_06.pdf` |
| Kode metode | `scripts/methods_v2.py` (preprocess, ρ_L, A-GWi, 5 baseline, sakelar ablasi) | `kukuhyudhistiro/localgradientactivity-` @ `ed5ce90` |
| Kode protokol | `scripts/evaluate_v2.py` (99 ambang, thinning, matching per anotator, ODS/OIS/AP) | idem |
| Angka acuan | `results/tables/*.csv`, `results/stats/*.csv` | idem |

Kedua file kode disalin verbatim ke `python/lga/` dengan hash SHA-256 (`VENDOR.json`), seperti
`rev/` di proyek pertama.

## 1. Pipeline yang disimulasikan (Gambar 2 dan Algoritma 1 naskah)

| Stage | Isi | Pers. | Kode rujukan | Visual utama |
|---|---|---|---|---|
| 1 Preprocessing | RGB → gray BT.601 → uint8 → `cv2.equalizeHist` → /255 | 1–2 | `preprocess` | citra per langkah, histogram + CDF |
| 2 Aktivitas gradien lokal | Sobel 5×5 → G_x, G_y → E_grad → min-max → Gaussian 5×5 → ρ_L | 3–6 | `estimate_density_sobel` | koefisien Sobel 5×5, peta G_x/G_y (diverging), E_grad, ρ_L; histogram ρ_L dengan median dan ρ_c = 0.5 (Gbr. 5, 7a) |
| 3 Parameter adaptif | f₀ = f_min + (f_max − f_min)·S(k_s(ρ_L − ρ_c)); σ = c/f₀; σ_y = σ/γ | 7–9 | `compute_f0_sigma_maps` | kurva sigmoid dengan histogram ρ_L citra ini di bawahnya, peta f₀ dan σ (Gbr. 10), **% piksel dalam 1 % dari f_min** untuk citra ini (naskah: 92.8 % dataset) |
| 4 Kernel per piksel | ψ_imag(m, n) 7×7 dari (f₀, σ_x, σ_y) piksel itu, 8 orientasi | 10 | `_agwi_svc` (loop dalam) | grid m′/n′, envelope × carrier, bank 8 kernel piksel terpilih, kernel piksel aktivitas rendah vs tinggi berdampingan, **medan kernel** (glyph kernel di atas citra), norma L2 vs f₀ (Gbr. 7c) |
| 5 Konvolusi bervariasi spasial | R_o(u, v) = Σ I_norm(u+m, v+n) ψ(m, n), reflection padding | 11 | `_agwi_svc` | tracer jendela 7×7 × kernel *yang berubah saat tracer bergeser* → jumlah; pembanding: jendela yang sama × kernel GWi statis λ = 4; peta R_o bertanda per θ |
| 6 Magnitudo + max-pooling + normalisasi | M_o = \|R_o\|, E = max_o M_o, E_norm min-max | 12–14 | `_agwi_svc`, `run_agwi` | tumpukan M_o, θ* per piksel, E_AGWi vs GWi statis vs statis-f_min (ablasi A12, korelasi; naskah 0.857) |
| 7 Protokol evaluasi §4.2 | PNG 8-bit, 99 ambang ≥ t, `skimage.thin`, matching KDTree per anotator, P/R/F, kurva PR | 15–19 | `evaluate_v2.py` | seperti Stage 7 proyek pertama, memakai protokol Paper 2 |

Stage 7 adalah protokol evaluasi (bukan bagian metode), sama seperti di proyek pertama.

### Halaman kedua: Perbandingan dan Ablasi

- **6 metode Tabel 3** (Canny, Sobel, PC, GWC, GWi, A-GWi) pada citra terpilih: peta tepi,
  kurva PR, ODS/OIS/AP citra ini. Tab **Naskah** menyalin Tabel 5, 6, 7 (tidak dihitung).
- **Ablasi Tabel 8** dihitung live: GWi statis λ = 4, A-GWi penuh, statis f_min (A12), ρ_L
  dipermutasi (A7), ρ_L sebagai peta tepi (A9), CDF (A13), ρ_L dari varians (A8), plus nilai naskah.
  Ini temuan utama naskah (mekanisme jenuh di f_min), jadi ditampilkan terang, tidak disembunyikan.
- **Grid Tabel 4** (f_min × k_s) sebagai preset; nilai naskah disalin karena dihitung pada split validasi.
- **Reproduksi Gambar 10**: ρ_L, f₀, σ, GWi, A-GWi untuk citra terpilih.

## 2. Temuan dari membaca kode vs naskah (mempengaruhi desain)

Dicek dengan `methods_v2.py` di Python native:

| # | Temuan | Status | Dampak |
|---|---|---|---|
| T1 | Norma L2 kernel 3.010 di f_min dan 0.030 di f_max (§3.5) | ✓ cocok | jadi tes nilai naskah |
| T2 | σ ∈ [0.416, 3.748] (turunan Pers. 8; teks naskah tidak menyebut rentangnya); c = 0.187391; argumen sigmoid di median 0.091 = −10.225 | ✓ cocok | tes nilai naskah |
| T3 | **Numba tidak ada di Pyodide.** `methods_v2` tetap bisa di-import (ada fallback), tetapi loop per piksel murni Python: 40×40 piksel = 1.9 dtk native, jadi 481×321 ≈ 3 menit native, lebih lama di WebAssembly | masalah kinerja | perlu port numpy tervektor (lihat §3) |
| T4 | Konvensi sumbu: di `_agwi_svc`, `x` = offset **baris** (θ = 0 → carrier vertikal), di GWi statis `x` = offset kolom. Maksimum 8 orientasi tetap sama (A-GWi tanpa adaptasi f = 0.25, σ = 2.24 vs GWi λ = 4: max\|Δ\| = 1.3e-15), tetapi peta per-θ dan label θ* berbeda θ → 90° − θ | catatan | label θ di UI mengikuti kode, ada catatan "naskah vs kode" |
| T5 | Massa envelope "88 % di f_max, 11 % di f_min" (§3.3.2) **belum bisa saya reproduksi**: jumlah envelope dalam jendela 7×7 dibanding integral penuh memberi ≈ 23 % di f_min dan ≈ 100 % di f_max. Tidak ada skrip di repo yang menghitungnya | **diputuskan (17 Des)**: dibiarkan seperti hasil aplikasi | UI menampilkan nilai hitungan + kutipan angka naskah |
| T6 | **Canny**: Tabel 3 dan README menyebut gradient magnitude Gaussian σ = 1.4 (`run_canny_gm`), tetapi `run_experiment.py` memanggil `run_method("Canny")` → `run_canny_soft` (sapuan histeresis 25 level) | **terjawab (§5f)**: angka Tabel 5 (0.533/0.562/0.493) = `run_canny_gm` pada 200 citra; `run_canny_soft` memberi 0.430 | menentukan baseline Canny di halaman Perbandingan |
| T7 | **Phase Congruency**: Tabel 3 min wavelength 3, kode `run_pc` default 6 | **terjawab (§5f)**: angka Tabel 5 = λ_min 6; λ_min 3 memberi ODS 0.509 | **diputuskan (17 Des)**: aplikasi memakai λ_min 6; λ_min 3 jadi baris pembanding |
| T8 | Median ρ_L: teks 0.091; `diagnose_adaptation.py` menulis 0.087 | catatan | UI hanya mengutip angka teks naskah (0.091) dan median citra ini |
| T9 | Nomor persamaan di Algoritma 1 bergeser satu dari teks (mis. baris 5 σ_x merujuk Pers. 7, di teks Pers. 8) | catatan | UI memakai nomor di teks |
| T10 | Protokol Paper 2 berbeda dari Paper 1: KDTree + greedy per anotator, peta disimpan `(norm*255).astype(uint8)` (dipotong, bukan dibulatkan), praproses `cv2.equalizeHist` (Paper 1: PIL), GWi/GWC k = 7, λ = 4, BORDER_REFLECT, tanpa ODPS | catatan | `lga/evaluate_v2.py` dipakai untuk Stage 7, bukan `rev/evaluate.py` |

## 3. Arsitektur

Sama dengan proyek pertama, dipakai ulang sebagai kerangka:

```
Browser (Vercel, statis)
  React 19 + Vite ── Web Worker ── Pyodide 314.0.8 (numpy, OpenCV, Pillow; SciPy + skimage untuk Stage 7)
                                     └─ agwi.api.dispatch(op, payload)
                                           ├─ lga/methods_v2.py, lga/evaluate_v2.py   (verbatim, SHA-256)
                                           └─ agwi/vec.py   port tervektor _agwi_svc
Opsional: FastAPI (backend/) dengan numba native, dispatch yang sama
```

**Port tervektor `agwi/vec.py`.** Loop per piksel diganti 8 orientasi × 49 offset operasi array
H×W. Urutan operasi floating-point disamakan dengan `_agwi_svc` (penjumlahan per baris lalu
kolom, `xp**2/sigma_x**2` bukan perkalian kebalikan, `(2π·f₀)·x′`), sehingga selisih hanya dari
implementasi `exp`/`sin` (orde 1e-16). Fidelitas dibuktikan tiga lapis:

1. Tes native: `vec` vs `_agwi_svc` dengan numba pada citra penuh, target max|Δ| ≤ 1e-12 dan
   jumlah piksel 8-bit yang berubah dilaporkan.
2. Runtime di browser: `_agwi_svc` **verbatim** (fallback Python murni) dijalankan pada potongan
   di sekitar piksel yang diklik (mis. 32×32), dibandingkan dengan `vec` → badge di UI.
3. Lintas runtime: angka native = angka Pyodide.

Stage 1–3 memanggil fungsi `methods_v2` langsung, jadi selisihnya 0.

**Anggaran kinerja.** Perkiraan `vec` di Pyodide untuk 481×321: beberapa detik. Dihitung per
orientasi agar ada progres dan animasi sapuan θ; ρ_L, f₀, σ di-cache per citra. Jika terlalu
lambat: slider parameter memakai citra kecil dulu, resolusi penuh saat slider dilepas.
Diukur di Langkah 1 sebelum yang lain dibangun.

## 4. Sampel citra

| Citra | Dipakai naskah | Sumber | Status |
|---|---|---|---|
| BSDS500 3063, 29030 + GT semua anotator | Gbr. 8, 10 | bundle proyek pertama (PNG hasil decode libjpeg-turbo) | siap dipakai ulang |
| BSDS500 128035, 35049 + GT | Gbr. 8 | arsip resmi `BSR_bsds500.tgz` (SHA-256 cocok), `tools/import_bsds.py` | ✓ dibundel (5 anotator masing-masing) |
| UDED 04-0896x4, 05-WIREFRAME-2, 28-img_043_SRF_2_HR + GT | Gbr. 9 | `xavysp/UDED@392e215` (MIT; README: riset dan akademik; UDED = rujukan [37] naskah), `tools/import_uded.py` | ✓ dibundel, PNG asli tanpa diubah |
| jagung3 + GT | aplikasi hilir (§6) | bundle proyek pertama | siap |
| `corn_dataset` UV (1), UV (2), NONUV (1), NONUV (2) | aplikasi hilir (§6) | data penulis (izin D4), `tools/import_corn.py` | ✓ dibundel, tanpa GT |
| sintetis (tepi tangga, batang, ridge, cakram, nampan butir, **tekstur padat vs homogen**) | – | `synthetic.py`; jenis baru `texture`: kisi rapat di kiri (median f₀ 0.195), bidang rata + cakram di kanan (f₀ = f_min) | ✓ |

Semua JPEG disimpan sebagai PNG hasil decode native (lihat catatan Pyodide/libjpeg di proyek pertama).

## 5. Langkah kerja

| Langkah | Isi | Hasil |
|---|---|---|
| 0 | Diskusi dan keputusan D1–D5 di bawah | rencana final |
| 1 | **Spike**: `vec.py` + tes fidelitas native (numba) + ukur waktu di Pyodide | go/no-go arsitektur |
| 2 | Kerangka repo dari proyek pertama (Stage ODPS dibuang, `rev/` → `lga/`), vendor + `VENDOR.json`, tes vendor | repo jalan, Stage 1 tampil |
| 3 | Stage 1–3: Python (`stages.py`, `trace.py`) + tampilan | ρ_L, sigmoid, peta f₀/σ |
| 4 | Stage 4–6: medan kernel, tracer bervariasi spasial, max-pooling | pipeline metode lengkap |
| 5 | Stage 7 protokol `evaluate_v2` + trace per piksel + peta formula otomatis | pipeline lengkap |
| 6 | Halaman Perbandingan dan Ablasi + pra-komputasi native (hitungan 99 ambang, PC) | halaman kedua |
| 7 | Dokumen 01–05, README, checklist verifikasi, `npm run build`, GitHub, Vercel | situs live |

Tes yang dibuat: fidelitas per stage, nilai naskah (T1, T2, Tabel 2), `vec` vs numba, lintas
runtime, trace golden, kontrak API, peta formula.

## 5a. Hasil Langkah 1 (spike, 16 Des 2026): GO

Kode: `python/lga/` (vendor verbatim `ed5ce90`, `tools/vendor_lga.py`), `python/agwi/vec.py`,
`python/tests/test_vec.py`, `frontend/scripts/pyodide-bench.mjs`.

| Uji | Hasil |
|---|---|
| `vec` vs `_agwi_svc` Numba, native (macOS arm64, Python 3.13, OpenCV 4.13, Numba 0.68), 3 citra × 8 varian (Tabel 2, A2, A3, A10, A11, A12, A13, k_s 5/f_min 0.08) | **max\|Δ\| = 0** (identik bit), 0 piksel PNG 8-bit berubah — 27 tes lulus |
| `vec` vs `_agwi_svc` verbatim (Python murni) di Pyodide, potongan 16×16 dan 32×32 | **max\|Δ\| = 0** |
| `vec` di Pyodide vs native, citra penuh | max\|Δ\| 8.9e-15 (3063), 7.6e-15 (jagung3); **0 piksel PNG 8-bit berubah**. Sumber selisih (libm WebAssembly vs OpenCV 4.11/4.13) dipilah di tes lintas runtime Langkah 2 |
| Waktu `vec`, Pyodide 314.0.8 di Node (V8) | 3063 (481×321): **1.42 dtk**, ±0.18 dtk per orientasi; jagung3 (514×368): **1.70 dtk** |
| Waktu `vec` native | 0.74 dtk (3063), 0.90 dtk (jagung3); Numba paralel 0.26 dtk |
| Waktu `_agwi_svc` verbatim (Python murni) di Pyodide | 16×16: 0.47 dtk, 32×32: 1.89 dtk → cek runtime di browser memakai **16×16** di sekitar piksel yang diklik |
| Muat Pyodide + numpy/OpenCV/Pillow | 11.6 dtk pertama kali (lalu di-cache browser) |

Kesimpulan: arsitektur D3 layak. Satu perubahan parameter ≈ 1.5 dtk untuk citra BSDS, cukup
untuk interaktif bila dihitung per orientasi dengan progres; peta ρ_L, f₀, σ dihitung sekali per citra.

## 5b. Hasil Langkah 2 (kerangka + Stage 1, 16 Des 2026)

Disalin dari `simulasi_pipeline_gwiodps` lalu disesuaikan: ODPS, halaman Perbandingan,
`paperTables` dan `compare.py`/`kernel_analysis.py` dibuang (Perbandingan & Ablasi dibuat ulang di Langkah 6).

| Bagian | Isi |
|---|---|
| `python/agwi/presets.py` | Tabel 2 = default `AGWiParams`; varian ablasi A2–A14 (persis `run_ablation.py`); grid Tabel 4 (f_min × k_s); validasi; `changed` = field yang beda dari Tabel 2 |
| `python/agwi/stages.py` | Stage 1 langkah demi langkah (marker `[F2.1]`, `[F2.2]`); cek: sama dengan `methods_v2.preprocess` (lewat PNG sementara karena fungsi itu membaca path) |
| `python/agwi/images.py` | Dekode citra dengan OpenCV (`cv2.imdecode`), sama dengan `cv2.imread` di `preprocess`; env `AGWI_SAMPLES` |
| `python/agwi/api.py`, `trace.py`, `codemap.py` | 7 op stage (hanya `preprocess` aktif; lainnya galat `not_implemented`), trace F2.1–F2.2, peta formula → `lga/methods_v2.py` |
| `python/tools/make_formulas.py` → `formulas.json` | 25 entri: F2.1–F2.19, D2.1–D2.3, P2.1–P2.3, dengan catatan naskah vs kode (T1, T2, T5, sumbu θ, BORDER_REFLECT, norma kernel) |
| `python/tools/make_native_fixture.py` | Fixture native (Numba) untuk tes lintas runtime |
| Frontend | Merek A-GWi, 7 stage (2–7 bertanda "belum" dengan formula sudah tampil), Algoritma 1 Paper 2, ParamBar A-GWi (setelan Tabel 2/ablasi/grid, HE, f_min, f_max, k_s, ρ_c, γ, N, k), worker memuat `agwi.webworker` + pandas untuk evaluasi |

| Uji | Hasil |
|---|---|
| `pytest python/tests` native | 42 lulus, 1 dilewati |
| `npm run check:pyodide` (tes yang sama di Pyodide 314.0.8) | 18 lulus, 25 dilewati (butuh Numba); lintas runtime lulus: Stage 1 identik bit, ρ_L/f₀/E_AGWi dalam rel 1e-12, **hash peta 8-bit identik** dengan native |
| Stage 1 vs `preprocess` pada file aslinya, 3 sampel × HE on/off | identik bit |
| `npm run build` | sukses |
| Browser (dev server, port 5174) | Stage 1 tampil 5 frame; badge "✓ 3 identik dengan methods_v2" (HE) / "✓ 2" (tanpa HE); trace F2.1–F2.2; panel Kode menyorot `preprocess`; konsol bersih |

Catatan: sumber selisih ~1e-15 Pyodide vs native (OpenCV 4.11 vs 4.13 atau libm) belum dipilah;
tes lintas runtime memakai toleransi rel 1e-12 dan hash PNG 8-bit, yang lulus.

## 5c. Hasil Langkah 3 (Stage 2–3, 16 Des 2026)

| Bagian | Isi |
|---|---|
| Stage 2 `activity` | Sobel 5×5 G_x/G_y → E_grad → min-max → GaussianBlur 5×5 (σ = 1.1) = ρ_L; ablasi A8 (variansi), A13 (cdf), A7 (shuffle). Frame: G_x + kernel Sobel, G_y, E_grad, min-max, ρ_L + histogram (median vs ρ_c) |
| Stage 3 `adaptive` | Sigmoid → f₀, σ_x = c/f₀, σ_y = σ_x/γ lewat `vec.adaptive_maps` (urutan operasi `_agwi_svc`). Frame: kurva f₀(ρ_L) di atas histogram ρ_L, peta f₀ vs ρ_L, peta σ, elips envelope 1σ/2σ di jendela 7×7 (piksel, f_min, f_max) |
| Statistik | median/p99 ρ_L, argumen sigmoid di median, % piksel f₀ dalam 1 % rentang dari f_min (definisi `scripts/diagnose_adaptation.py`, angka 92.8 % naskah §5.3) |
| Fidelitas | ρ_L == `estimate_density_sobel`/`_variance` (+ `transform_rho`); f₀, σ_x == `compute_f0_sigma_maps`: identik bit |

| Uji | Hasil |
|---|---|
| `pytest` native | 66 lulus, 1 dilewati (baru: `test_stage23.py`, 11 preset × 2 citra) |
| `npm run check:pyodide` | lulus |
| Browser | Stage 2 (5 frame) dan Stage 3 (4 frame) tampil, badge fidelitas ✓, trace F2.3–F2.9 |

Contoh angka per citra (Tabel 2): jagung3 median ρ_L 0.070; BSDS 3063 median 0.036, 98.8 % piksel f₀ ≈ f_min.

## 5d. Hasil Langkah 4 (Stage 4–6, 16 Des 2026)

| Bagian | Isi |
|---|---|
| Stage 4 `kernel` | Peta norma L2 kernel per piksel (θ = 0°), kernel contoh di kuantil ρ_L 50/90/99/99.9/100 %, tabel norma per θ untuk f_min, f_max dan kuantil. Frame: rotasi (m, n → m′, n′), kernel di piksel (envelope × carrier), 8 orientasi, medan kernel |
| Op `kernel_at` (per piksel) | Patch 7×7 ber-padding reflect, kernel semua θ, hasil kali dan jumlah tap demi tap; cek: Σ patch·ψ == R_o dari `agwi.vec` (terukur Δ = 0, juga di tepi citra) |
| Stage 5 `response` | R_o [N, H, W] dari `vec.iter_orientations` dengan argumen `run_agwi` (BORDER_REFLECT). Frame: tracer jendela beranimasi, sapuan θ |
| Stage 6 `max_pooling` | \|R_o\|, E_AGWi = max, θ* = argmax pertama, E_norm min-max. Cek: `_agwi_svc` verbatim Python di potongan 16×16 tengah citra (tol 1e-12; native Δ 2.9e-17 karena exp skalar vs vektor numpy), dan Numba seluruh citra (native, Δ = 0) |
| Penanda kode | `[D2.2] [D2.3] [F2.10] [F2.11] [F2.13]` di `vec.py`, `[F2.12]–[F2.14]` di `stages.py` (hanya komentar; tes `vec` tetap identik bit) |

**Temuan T11 (norma kernel):** naskah §3.5 menyebut norma L2 kernel 3.010 di f_min dan 0.030 di f_max.
Keduanya benar **pada θ = 0° (dan 90°)** saja. Di f_max norma per θ adalah 0.030 / 0.480 / 0.301 / 0.480 (0°, 22.5°, 45°, 67.5°):
σ_x = 0.42 px, dan pada θ = 0° semua tap dengan carrier ≠ 0 ada di |m′| ≥ 1 (envelope ≈ 0.06), sedangkan pada θ miring
ada tap dengan |m′| < 1. Jadi rasio 3.010/0.030 ≈ 100× hanya berlaku untuk θ = 0° dan 90°; pada orientasi lain rasionya 6–9×.
Ditampilkan di Stage 4 dan catatan Pers. (10).

| Uji | Hasil |
|---|---|
| `pytest` native | 74 lulus, 1 dilewati (baru: `test_stage456.py`) |
| `npm run check:pyodide` | 49 lulus, 26 dilewati (Numba) |
| Browser | Stage 4 (4 frame), 5 (2 frame), 6 (4 frame) tampil; badge ✓ Stage 5–6; θ awal = orientasi pemenang di piksel |

## 5e. Hasil Langkah 5 (Stage 7, 16 Des 2026)

| Bagian | Isi |
|---|---|
| Stage 7 `final` | P2.1 simpan/baca PNG 8-bit (`save_magnitude_png` → `load_pred_png`, lewat file PNG sungguhan), P2.2 threshold + `sk_thin`, P2.3 matching greedy per anotator, F2.15–F2.17 R/P/F pada t terpilih. Frame: PNG 8-bit, threshold, penipisan, matching TP/FP/FN, kurva PR |
| Kurva PR (F2.18–F2.19) | 99 threshold, dihitung bertahap (4 threshold per permintaan, prioritas rendah) lalu `evaluate_v2.aggregate` → F terbaik, AP, OIS. Penanda ▲ ODS di slider dan tombol "ke t terbaik" |
| `agwi/evalfast.py` | Bentuk cepat `match_single_annotator`: pasangan kandidat dan jarak dibuat ter-vektorisasi dengan urutan yang sama, `np.argsort` atas array biaya yang identik, loop greedy tidak diubah. Native 99 threshold: 16 s → 6 s; Pyodide ≈ 17 s. Cek runtime: hitungan (cntR, sumR, cntP, sumP) pada t terpilih == `evaluate_v2.evaluate_threshold`; tes: identik di semua 99 threshold (BSDS 3063, 6 anotator) |
| Trace per piksel | P2.1 nilai uint8, P2.2 biner/tipis, P2.3 TP/FP/FN piksel itu, F2.15–F2.17 |

Contoh (Tabel 2 naskah): jagung3 F terbaik 0.6699 pada t = 0.41, AP 0.6709; bsds500_3063 F 0.6664 pada t = 0.34, AP 0.6859.
Angka satu citra, bukan ODS/OIS/AP dataset di naskah.

Catatan teknis: di Pyodide (wasm32) `np.repeat` menolak jumlah ulangan int64; `evalfast` memakai `np.intp`.
`npm run check:pyodide -- <berkas tes> [opsi pytest]` kini bisa menjalankan sebagian tes.

| Uji | Hasil |
|---|---|
| `pytest` native | 82 lulus, 1 dilewati (baru: `test_stage7.py`) |
| `npm run check:pyodide` | 57 lulus, 26 dilewati (Numba) |
| Browser | 5 frame Stage 7 tampil, badge ✓ 2 cek evaluate_v2, kurva selesai di latar belakang, konsol bersih |

## 5f. Hasil Langkah 6 (Perbandingan & Ablasi, 16 Des 2026)

| Bagian | Isi |
|---|---|
| `agwi/compare.py` | 34 entri: 6 metode Tabel 5 (+ `canny_soft` dan PC sebagai pembanding T6/T7; sejak D2 17 Des: `pc` = λ_min 6, `pc3` = λ_min 3), 7 varian Tabel 8 + 11 varian lain `run_ablation.py`, 8 sel grid Tabel 4. Peta = `save_magnitude_png` (min-max, dipotong ke uint8). Entri berkonfigurasi sama dihitung sekali (A0 = GWi, A1 = A-GWi = grid 0.05/25, A5 k_s 5 = grid 0.05/5) |
| Op API | `compare_maps` (peta 8-bit + cek SHA-256 terhadap peta native), `compare_curves` (tersimpan, gabungan BSDS, atau live bertahap), `compare_eval` (TP/FP/FN pada t), `compare_verify` (hitung ulang 99 threshold dan bandingkan dengan native) |
| `tools/precompute_compare.py` | Hitungan 99 threshold semua entri untuk sampel ber-GT; A-GWi dari `methods_v2.run_agwi` **dengan Numba** (rujukan), sehingga badge di browser membandingkan `agwi.vec` Pyodide dengan loop asli |
| Halaman | Kelompok Metode / Ablasi / Grid; cakupan citra ini atau gabungan BSDS; peta, kurva PR, detail TP/FP/FN, tabel simulasi, tabel naskah (Tabel 5–7, 8, 4 disalin), F per citra |
| Sampel | BSDS 128035, 35049 (`import_bsds.py`, decode `cv2.imread` = Pillow), UDED ×3 (`import_uded.py`), jagung UV/NONUV ×4 (`import_corn.py`), sintetis `texture` |
| Cakupan gabungan | Mengikuti dataset citra terpilih: BSDS500 (4 citra, vs Tabel 5) atau UDED (3 citra, vs Tabel 6); hitungan dijumlah per threshold seperti ODS dataset |
| Uji | native 110 lulus / 8 dilewati; Pyodide `test_compare.py` 7 lulus / 1 dilewati (tes Numba). Peta live Pyodide = peta native (SHA-256) untuk semua entri yang dicek |
| Perbaikan | `methods_v2` meng-import phasepack sekali saat modul dimuat; di browser itu terjadi sebelum scipy dimuat, sehingga `HAS_PHASEPACK` = False. `compare._ensure_phasepack` meng-import ulang saat PC diminta |
| Tabel 5 penuh | `tools/reproduce_table5.py` pada 200 citra test BSDS500 (8 entri, jalur rujukan, 116 menit, `docs/data/table5_reproduction.json`). Lihat tabel di bawah |

**Reproduksi Tabel 5 (BSDS500 test, 200 citra; ODS / OIS / AP):**

| Entri | Simulasi (jalur rujukan) | Naskah Tabel 5 | Cocok |
|---|---|---|---|
| Canny `run_canny_gm` | 0.5330 / 0.5619 / 0.4925 | 0.533 / 0.562 / 0.493 | ✓ |
| Canny `run_canny_soft` | 0.4298 / 0.4302 / 0.2793 | – | (bukan Tabel 5) |
| Sobel | 0.4636 / 0.5036 / 0.4056 | 0.464 / 0.503 / 0.406 | ✓ (OIS selisih 0.0006) |
| PC λ_min 3 (Tabel 3) | 0.5087 / 0.5227 / 0.4503 | 0.524 / 0.542 / 0.417 | ✗ |
| PC λ_min 6 (default `run_pc`) | 0.5242 / 0.5422 / 0.4169 | 0.524 / 0.542 / 0.417 | ✓ |
| GWC | 0.3966 / 0.4650 / 0.2768 | 0.397 / 0.465 / 0.277 | ✓ |
| GWi | 0.4171 / 0.4713 / 0.3197 | 0.417 / 0.471 / 0.320 | ✓ |
| A-GWi | 0.5342 / 0.5659 / 0.4855 | 0.534 / 0.566 / 0.485 | ✓ |

Kesimpulan T6/T7: (T6) Canny Tabel 5 = `run_canny_gm`, sesuai D2. (T7) Angka PC Tabel 5 dihitung dengan λ_min 6, bukan 3 seperti tertulis di Tabel 3. Keputusan penulis (17 Des): aplikasi memakai λ_min 6 dan menampilkan λ_min 3 sebagai baris pembanding. Preprocessing dari RGB hasil decode = `methods_v2.preprocess(path)` untuk semua 200 citra.

## 6. Keputusan

Diputuskan 16 Des 2026:

| # | Keputusan |
|---|---|
| D1 | Aplikasi terpisah khusus Paper 2. Repo GitHub: `kukuhyudhistiro/simulasi_agwi_pipeline` (sudah dibuat, kosong); folder lokal tetap `simulasi_pipeline_agwi`. |
| D2 (T6) | Canny = **`run_canny_gm`** (Gaussian σ = 1.4, Sobel 3), sesuai Tabel 3. Catatan di UI: runner publik `run_experiment.py` memanggil `run_canny_soft`. |
| D2 (T7) | ~~min wavelength = 3 sesuai Tabel 3~~ → **min wavelength = 6** (keputusan penulis 17 Des, setelah reproduksi Tabel 5 §5f): konfigurasi yang menghasilkan angka Tabel 5. Entri `pc` = λ_min 6, `pc3` = λ_min 3 (pembanding). |
| D5 (T5) | Massa envelope dibiarkan seperti hasil aplikasi (≈ 100 %/23 %); angka naskah 88 %/11 % dikutip di catatan (keputusan penulis 17 Des). |
| D4 | Semua sampel disetujui: BSDS 128035 dan 35049 (unduh `BSR_bsds500.tgz`), 3 citra UDED (unduh, cek lisensi), jagung UV/NONUV, citra sintetis. |

| D3 | Sama dengan proyek GWi-ODPS: **Pyodide + port numpy** di browser (default, statis di Vercel), FastAPI opsional (boleh memakai numba). Ukuran awal native (16 Des): numpy tervektor 0.74 dtk untuk 481×321, vs numba 604 ms di Tabel 12; selisih terhadap `_agwi_svc` verbatim pada potongan 30×30 = 6.7e-16. |

Tidak ada keputusan yang masih terbuka.

### Pertanyaan awal

- **D1 Ruang lingkup.** Rekomendasi: aplikasi terpisah untuk Paper 2 saja (repo
  `simulasi_pipeline_agwi`), dengan tautan silang ke situs GWi-ODPS. Alternatif satu aplikasi dua
  paper menggandeng dua basis kode dan dua versi protokol yang berbeda (T10).
- **D2 Bila naskah ≠ kode** (T5, T6, T7). Rekomendasi seperti proyek pertama: angka mengikuti kode
  yang menghasilkan hasil naskah, beda ditampilkan di panel Formula. Untuk T6 dan T7 perlu
  dipastikan varian mana yang menghasilkan Tabel 5/6 (Canny 0.533; PC 0.524).
- **D3 Port tervektor + verbatim pada potongan** (§3). Rekomendasi: ya. Alternatif: backend
  FastAPI + numba sebagai mesin utama (butuh server, tidak statis lagi).
- **D4 Sampel** (§4): izin mengunduh BSR (±70 MB) dan UDED, serta memakai citra jagung UV/NONUV.
- **D5 Repo GitHub.** `kukuhyudhistiro/simulasi_pipeline_agwi` belum ada (atau privat) dan
  `gh` di mesin ini belum login. Perlu dibuat oleh penulis atau `gh auth login` dulu.

## 5g. Audit teks terhadap naskah (17 Des 2026)

Semua teks yang tampil (i18n id/en, caption frame, catatan formula, deskripsi entri, catatan sampel, Algoritma 1, tabel naskah) dicek terhadap naskah JESA 59(9). Prinsip: yang disebut "naskah" hanya yang tertulis di naskah; angka turunan ditandai sebagai hitungan aplikasi; fakta kode menyebut file/fungsinya.

| Temuan | Perbaikan |
|---|---|
| "BIPED" disebut sebagai dataset naskah | Naskah hanya BSDS500 (200 test) dan UDED (30) |
| σ = 0.42–3.75 px diatributkan ke §3.3.2 | Ditandai sebagai turunan Pers. (8) |
| Median ρ_L Gbr. 5/7 (0.087/0.096) | Dihapus; hanya angka teks §3.3.1 (0.091) |
| AP disebut Pers. (19) | Pers. (19) = OIS; AP tanpa nomor persamaan |
| PNG 8-bit disebut bagian §4.2 | Ditandai sebagai langkah kode evaluasi |
| "GWi statis (Paper 1)" dan perbandingan HE dengan Paper 1 | Diganti `run_gwi`/`gabor_imaginary` naskah ini; perbandingan Paper 1 dihapus |
| Norma L2 3.010/0.030 "pada θ = 0°" | θ = 0° dan 90° (dihitung ulang) |
| Gambar 10 diklaim memakai 3063/29030 | Naskah tidak menyebut ID; sumbernya `generate_final_figures.py` |
| UDED dirujuk ke ICCVW 2023 dan asal DIV2K/Wireframe/Urban100 | Rujukan [37] naskah; asal citra tidak diklaim |
| Jagung disebut "aplikasi hilir naskah" | "Disebut di §6, belum dievaluasi di naskah (§5.8)" |
| Label A7 | "Activity spatially permuted" seperti Tabel 8 |
| Efek Cliff "negligible" = "sangat kecil" | "dapat diabaikan" |
| Catatan peringkat mengklaim urutan 200 citra untuk semua kelompok | Dibatasi ke Tabel 5 (satu-satunya yang direproduksi pada 200 citra) |
| Nomor persamaan Algoritma 1 tercetak satu baris di bawah | Catatan tampil di bawah Algoritma 1 |

Diverifikasi tanpa perubahan: Algoritma 1 (verbatim), Tabel 2 di Formula, Tabel 4–8 di `paperTables.js` (semua angka, CI, p, δ, efek), c = 0.1874, argumen −10.2, 92.8 %, ambang 99 di [0.01, 0.99], toleransi 0.0075 × diagonal, definisi OIS/AP, deskripsi 26 varian terhadap `run_ablation.py`.
