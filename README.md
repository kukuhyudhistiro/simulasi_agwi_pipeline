# Simulasi Pipeline A-GWi

**Situs: <https://simulasiagwipipeline.vercel.app/>**

Simulasi animatif setiap stage **A-GWi (Adaptive Imaginary Gabor Wavelet)** sesuai naskah
*Adaptive Imaginary Gabor Wavelet: Per-Pixel Kernel Modulation via Local Gradient Activity for
Edge-Based Boundary Detection*, JESA 59(9): 2495–2508, 2026,
doi:[10.18280/jesa.590906](https://doi.org/10.18280/jesa.590906).

A-GWi menghitung ulang frekuensi pusat f₀ dan skala Gaussian σ kernel Gabor imaginer **di setiap
piksel** dari aktivitas gradien lokal ρ_L. Aplikasi ini memperlihatkan setiap langkahnya, tidak
hanya peta tepi akhir. Setiap frame punya:

1. **Visualisasi**: peta di canvas (ρ_L, f₀, σ, R_θ, E), kurva sigmoid di atas histogram ρ_L,
   elips envelope di jendela 7×7, medan kernel, tracer jendela yang kernelnya berubah saat
   bergeser, roda orientasi, matching TP/FP/FN, kurva PR.
2. **Trace numerik**: setiap formula dihitung dengan angka sungguhan untuk piksel yang diklik.
3. **Formula**: persamaan naskah (KaTeX) dengan simbol diwarnai menurut peran, plus catatan
   naskah vs kode.
4. **Kode**: file Python yang benar-benar dijalankan (baris stage aktif disorot) dan Algoritma 1
   naskah.

Semua angka berasal dari salinan verbatim `scripts/methods_v2.py` dan `scripts/evaluate_v2.py`
([`localgradientactivity-@ed5ce90`](https://github.com/kukuhyudhistiro/localgradientactivity-/tree/ed5ce905ba0398dad9f81cbb61151b22e9d53c60/scripts))
yang dijalankan di browser lewat **Pyodide**. Badge "✓ identik" di UI adalah hasil cek runtime,
bukan label statis. UI Bahasa Indonesia (default) dengan tombol EN, tema terang/gelap.

## Isi

- [Fitur](#fitur)
- [Hasil simulasi vs angka naskah](#hasil-simulasi-vs-angka-naskah)
- [Arsitektur](#arsitektur)
- [Menjalankan lokal](#menjalankan-lokal)
- [Tes dan pemeriksaan](#tes-dan-pemeriksaan)
- [Deploy ke Vercel](#deploy-ke-vercel)
- [Backend FastAPI (opsional)](#backend-fastapi-opsional)
- [Sampel citra](#sampel-citra)
- [Memperbarui kode rujukan lga/](#memperbarui-kode-rujukan-lga)
- [Dokumen](#dokumen)
- [Sumber](#sumber)

## Fitur

| Stage | Isi | Pers. |
|---|---|---|
| 1 Preprocessing | RGB → gray BT.601 (dipotong ke uint8) → `cv2.equalizeHist` → /255 | 1–2 |
| 2 Aktivitas gradien lokal | Sobel 5×5 → E_grad → min-max → Gaussian 5×5 → ρ_L; median vs ρ_c | 3–6 |
| 3 Parameter adaptif | sigmoid → f₀, σ = c/f₀, σ_y = σ/γ; % piksel dengan f₀ di f_min | 7–9 |
| 4 Kernel per piksel | rotasi indeks, kernel di piksel terpilih, 8 orientasi, medan kernel, norma L2 | 10 |
| 5 Konvolusi bervariasi spasial | tracer jendela 7×7 × kernel piksel itu, R_θ per orientasi | 11 |
| 6 Max-pooling + normalisasi | \|R_θ\|, E_AGWi = max, θ*, E_norm | 12–14 |
| 7 Protokol evaluasi §4.2 | PNG 8-bit, 99 threshold, thinning, matching per anotator, P/R/F, kurva PR | 15–19 |

- **Kontrol**: play, pause, maju/mundur, reset, scrubber, kecepatan 0.5×/1×/2×, mode Explain dan
  Fast. Klik peta untuk memilih piksel; trace dan kernel mengikuti piksel itu.
- **Parameter**: Tabel 2 naskah, setiap varian ablasi `run_ablation.py` (A2–A14), dan 8 sel grid
  Tabel 4; atau ubah f_min, f_max, k_s, ρ_c, γ, N, ukuran kernel, HE. Field yang beda dari Tabel 2
  diberi badge.
- **Inspektur kernel** (Stage 4–5): patch 7×7 ber-padding reflect, kernel setiap θ, hasil kali tap
  demi tap; jumlahnya dicek sama dengan R_θ.
- **Halaman Perbandingan & Ablasi**:
  - 6 metode Tabel 5 (Canny `run_canny_gm`, Sobel, PC, GWC, GWi, A-GWi) dan dua pembanding
    (`run_canny_soft`, PC λ_min 3 seperti tertulis di Tabel 3);
  - 18 varian ablasi `run_ablation.py` (7 di Tabel 8) dan 8 sel grid Tabel 4;
  - peta tepi tiap entri (dicek SHA-256 terhadap peta native), kurva PR, detail TP/FP/FN pada
    threshold yang dipilih, F per citra;
  - cakupan citra terpilih atau gabungan sampel dataset yang sama (BSDS500 → Tabel 5, UDED →
    Tabel 6);
  - tabel naskah (Tabel 4–8) di sebelah tabel simulasi, dengan kolom peringkat dan rasio terhadap
    A-GWi.
- **Status bar** di bawah jendela (seperti aplikasi desktop): tahap muat Pyodide dan paket, library
  yang sudah dimuat (SciPy dkk. dimuat saat Stage 7/Perbandingan dibuka), operasi yang sedang
  dihitung dan antreannya, tugas latar belakang (kurva PR), durasi operasi terakhir, versi Pyodide dan
  Python, serta versi aplikasi · commit · tanggal build.
- **Citra input**: 12 sampel bawaan (BSDS500, UDED, jagung), 6 jenis citra sintetis (termasuk
  tekstur padat vs bidang rata), atau upload PNG/JPEG + GT.

## Hasil simulasi vs angka naskah

Aplikasi ini simulasi visual: halaman Pipeline menghitung satu citra dan halaman Perbandingan satu
citra atau gabungan 3–4 citra contoh, jadi angkanya **tidak sama** dengan Tabel 4–8 naskah
(200 citra test BSDS500, 100 citra validasi, 30 citra UDED). Yang harus sama adalah **urutan dan
rasionya**. Kolom peringkat menunjukkan berapa pasangan metode yang urutannya searah dengan naskah.

Kodenya sendiri memberi angka naskah bila dijalankan pada dataset penuh.
`python/tools/reproduce_table5.py` pada 200 citra test BSDS500 (`docs/data/table5_reproduction.json`):

| Metode | ODS / OIS / AP hasil kode | Naskah Tabel 5 |
|---|---|---|
| Canny | 0.5330 / 0.5619 / 0.4925 | 0.533 / 0.562 / 0.493 |
| Sobel | 0.4636 / 0.5036 / 0.4056 | 0.464 / 0.503 / 0.406 |
| PC λ_min 6 (dipakai aplikasi) | 0.5242 / 0.5422 / 0.4169 | 0.524 / 0.542 / 0.417 |
| PC λ_min 3 (tertulis di Tabel 3, pembanding) | 0.5087 / 0.5227 / 0.4503 | |
| GWC | 0.3966 / 0.4650 / 0.2768 | 0.397 / 0.465 / 0.277 |
| GWi | 0.4171 / 0.4713 / 0.3197 | 0.417 / 0.471 / 0.320 |
| A-GWi | 0.5342 / 0.5659 / 0.4855 | 0.534 / 0.566 / 0.485 |

Keenam metode sama dengan naskah setelah dibulatkan ke 3 desimal; satu-satunya selisih adalah OIS
Sobel (0.5036 vs 0.503).
Angka PC di Tabel 5 terbentuk dengan λ_min 6 (default `run_pc`), sedangkan Tabel 3 mencetak 3.
Atas keputusan penulis, aplikasi memakai λ_min 6 dan menampilkan λ_min 3 sebagai pembanding. Perbedaan
naskah vs kode lainnya: [docs/01_PIPELINE_FORMULAS.md](docs/01_PIPELINE_FORMULAS.md#naskah-vs-kode).

## Arsitektur

```
Browser (Vercel, statis)
  React 19 + Vite ── Web Worker ── Pyodide 314.0.8 (numpy, OpenCV, Pillow; scipy, scikit-image, pandas saat perlu)
                                     └─ agwi.api.dispatch(op, payload)
                                           ├─ lga/methods_v2.py, lga/evaluate_v2.py   (verbatim, SHA-256)
                                           └─ agwi/vec.py   _agwi_svc tervektor, identik bit
Opsional: FastAPI (backend/), dispatch yang sama, native
```

Loop per piksel `_agwi_svc` dikompilasi Numba, dan Numba tidak ada di Pyodide. `agwi/vec.py`
menulisnya ulang sebagai operasi array dengan urutan operasi floating-point yang sama: identik bit
dengan versi Numba, dan di browser dicek ulang terhadap `_agwi_svc` verbatim pada potongan
16×16 di tengah citra. Rinciannya di [docs/02_ARCHITECTURE.md](docs/02_ARCHITECTURE.md).

## Menjalankan lokal

Butuh Node ≥ 22.12. Python hanya perlu untuk tes, alat, dan backend.

```bash
cd frontend && npm install && npm run dev
```

Buka <http://localhost:5173>. `npm run dev` dan `npm run build` lebih dulu menyalin
`python/{lga,agwi,phasepack}` ke `frontend/public/py/` (`scripts/sync-python.mjs`). Pyodide dan
paketnya dimuat dari CDN jsDelivr saat halaman dibuka pertama kali, lalu di-cache browser.

Lingkungan Python (3.11+) untuk tes dan alat:

```bash
python3 -m venv python/.venv && python/.venv/bin/pip install -e "python[test]"
```

## Tes dan pemeriksaan

```bash
python/.venv/bin/python -m pytest -q python/tests
```

```bash
cd frontend && npm run check:pyodide
```

`check:pyodide` menjalankan tes yang sama di Pyodide (Node), dengan versi dan paket yang sama
seperti worker browser; tes yang butuh Numba atau FastAPI dilewati di sana.

| Pemeriksaan | Perintah (dari root repo) |
|---|---|
| Registri formula mutakhir | `python/.venv/bin/python python/tools/make_formulas.py --check` |
| Peta formula (docs/05) mutakhir | `python/.venv/bin/python python/tools/make_formula_map.py --check` |
| Hitungan Perbandingan native mutakhir | `python/.venv/bin/python python/tools/precompute_compare.py --check` |
| Build produksi | `cd frontend && npm run build` |

Checklist lengkap dan hasil terakhir: [docs/04_VERIFICATION.md](docs/04_VERIFICATION.md).

## Deploy ke Vercel

`vercel.json` di root mengatur semuanya: `npm --prefix frontend ci`, `npm --prefix frontend run build`,
output `frontend/dist`. Hubungkan repo GitHub ke proyek Vercel (Framework: Other, root directory:
root repo); setiap push ke `main` men-deploy ulang. Tidak ada variabel lingkungan yang diperlukan.

## Backend FastAPI (opsional)

Situs tidak membutuhkannya. Berguna untuk pengembangan, cek native vs WebAssembly, atau skrip.

```bash
python/.venv/bin/pip install -r backend/requirements.txt
```

```bash
cd backend && ../python/.venv/bin/uvicorn main:app --reload --port 8000
```

Setiap op dari [docs/03_API_CONTRACT.md](docs/03_API_CONTRACT.md) punya rute (`/api/meta`,
`/api/agwi/<op>`, `/api/trace/pixel`). `backend/Dockerfile` dan `render.yaml` disiapkan untuk
Render/Railway/Fly.io; atur `CORS_ORIGINS` ke domain frontend.

## Sampel citra

| Sampel | Sumber | Dipakai naskah |
|---|---|---|
| BSDS500 test 3063, 29030, 128035, 35049 + semua anotasi | arsip resmi BSR (Arbelaez dkk., rujukan [38] naskah), `tools/import_bsds.py` | Gambar 8 |
| UDED 04-0896x4, 05-WIREFRAME-2, 28-img_043_SRF_2_HR + GT | [xavysp/UDED](https://github.com/xavysp/UDED) (Soria dkk., rujukan [37] naskah; MIT, untuk riset dan akademik), `tools/import_uded.py` | Gambar 9 |
| jagung3 + GT (dari simulasi GWi + ODPS), jagung UV/NONUV ×4 tanpa GT | data penulis; UV/NONUV lewat `tools/import_corn.py` | aplikasi hilir yang disebut di §6, belum dievaluasi di naskah |
| sintetis: tepi tangga, batang, ridge, cakram, nampan butir, tekstur | `python/agwi/synthetic.py` | – |

JPEG disimpan sebagai PNG hasil decode native, karena decoder JPEG Pyodide memberi piksel yang
sedikit berbeda.

## Memperbarui kode rujukan lga/

```bash
cd python && .venv/bin/python tools/vendor_lga.py --commit <sha>
```

Lalu buat ulang fixture native (`tools/make_native_fixture.py`), hitungan Perbandingan
(`tools/precompute_compare.py`), peta formula (`tools/make_formula_map.py`), dan jalankan semua tes.
`agwi/codemap.py` mencari rentang baris fungsi `lga/` saat runtime, jadi panel Kode tetap benar.

## Dokumen

| Dokumen | Isi |
|---|---|
| [00_RENCANA_KERJA.md](docs/00_RENCANA_KERJA.md) | rencana, keputusan, temuan naskah vs kode, hasil tiap langkah, audit teks |
| [01_PIPELINE_FORMULAS.md](docs/01_PIPELINE_FORMULAS.md) | stage, formula, parameter Tabel 2, naskah vs kode |
| [02_ARCHITECTURE.md](docs/02_ARCHITECTURE.md) | prinsip, Pyodide vs FastAPI, struktur repo, animasi |
| [03_API_CONTRACT.md](docs/03_API_CONTRACT.md) | op, payload, respons, trace, galat |
| [04_VERIFICATION.md](docs/04_VERIFICATION.md) | checklist verifikasi dan hasil terakhir |
| [05_FORMULA_MAP.md](docs/05_FORMULA_MAP.md) | formula → stage → file dan baris kode (dibuat otomatis) |

## Sumber

- Naskah: Yudhistiro, Basuki, Rijati, JESA 59(9): 2495–2508, 2026, doi:10.18280/jesa.590906.
- Kode rujukan: [kukuhyudhistiro/localgradientactivity-](https://github.com/kukuhyudhistiro/localgradientactivity-) @ `ed5ce90` (MIT).
- Simulasi Paper 1 (GWi + ODPS): <https://pipelinegwiodps.vercel.app/>, [kukuhyudhistiro/gwi-odps](https://github.com/kukuhyudhistiro/gwi-odps).
- phasepack 1.5 (A. Muldal, terjemahan Python `phasecong3` P. Kovesi; MIT). Phase congruency: Kovesi (1999), rujukan [40] naskah.
- BSDS500 (rujukan [38] naskah): Arbelaez, Maire, Fowlkes, Malik (2010), *Contour detection and hierarchical image segmentation*, IEEE TPAMI 33(5): 898–916.
- UDED (rujukan [37] naskah): Soria, Pomboza-Junez, Sappa (2022), *LDC: Lightweight dense CNN for edge detection*, IEEE Access 10: 68281–68290.
