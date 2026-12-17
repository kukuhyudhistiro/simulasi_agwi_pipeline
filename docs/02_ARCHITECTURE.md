# 2. Arsitektur

## Prinsip

1. **Kode rujukan dijalankan apa adanya.** `scripts/methods_v2.py` dan `scripts/evaluate_v2.py`
   dari `localgradientactivity-@ed5ce90` (MIT) disalin verbatim ke `python/lga/` beserta hash
   SHA-256 (`python/lga/VENDOR.json`, dibuat `tools/vendor_lga.py`, dicek `tests/test_vendor.py`).
   `phasepack` 1.5 (baseline PC) disalin tanpa diubah ke `python/phasepack/`, karena PyPI hanya
   punya sdist yang tidak bisa dipasang micropip.
2. **Satu pengecualian, dibuktikan identik bit.** Loop per piksel `_agwi_svc` dikompilasi Numba,
   dan Numba tidak ada di Pyodide (Python murni: menit per citra). `python/agwi/vec.py` menulisnya
   ulang sebagai operasi array dengan urutan operasi floating-point yang sama. Hasilnya identik
   bit dengan `_agwi_svc` Numba (native, 3 citra × 8 varian, max |Δ| = 0), dan di browser dicek
   ulang terhadap `_agwi_svc` verbatim pada potongan 16×16 di tengah citra.
3. **Satu paket Python, dua transport.** `python/agwi/` memanggil `lga/` dan menambahkan hasil
   antara, trace per piksel, dan cek fidelitas. Paket yang sama dijalankan:
   - di browser oleh **Pyodide** (Web Worker), default, seluruh aplikasi di Vercel;
   - di server oleh **FastAPI** (`backend/`), opsional: pengembangan lokal, cek native vs
     WebAssembly, pemakaian lewat skrip.
4. **Tidak ada hasil yang di-hardcode.** Setiap peta dihitung live dari citra dan parameter.
   Pengecualian yang ditandai di UI: hitungan 99 threshold halaman Perbandingan untuk sampel
   bawaan dipra-komputasi native (`tools/precompute_compare.py`) dan bisa dihitung ulang di
   browser dengan tombol verifikasi; tabel naskah disalin sebagai pembanding.
5. **Fidelitas terlihat di UI.** Setiap stage menampilkan badge hasil cek runtime, misalnya
   "ρ_L identik dengan `estimate_density_sobel` (max |Δ| = 0)".

## Diagram

```
┌──────────────────────────── Browser (Vercel, statis) ─────────────────────────────┐
│ React 19 (Vite)                                                                    │
│  ├─ Pipeline: diagram SVG · timeline · visual + trace · panel Formula|Kode|Info     │
│  ├─ Perbandingan & Ablasi: 6 metode · 18 varian ablasi · 8 sel grid, kurva PR      │
│  ├─ Tentang                                                                        │
│  └─ engine/  Engine ──┬─ PyodideEngine (default) ── postMessage ──┐                │
│                       └─ HttpEngine (opsional) ── fetch ──┐        │                │
│                                                           │        ▼                │
│                  Web Worker: Pyodide 314.0.8                                       │
│                    numpy · pillow · opencv-python          (Stage 1–6)             │
│                    scipy · scikit-image · pandas           (Stage 7, PC; saat perlu)│
│                    agwi.api.dispatch(op, payload) ──→ lga/methods_v2, evaluate_v2  │
│                                                   └─→ agwi/vec (_agwi_svc tervektor)│
└───────────────────────────────────────────────────────────┼────────────────────────┘
                                                            ▼
                         FastAPI (backend/main.py) → agwi.api.dispatch (native, Numba opsional)
```

## Mengapa Pyodide sebagai default

| Aspek | Pyodide (default) | FastAPI terpisah |
|---|---|---|
| Kode yang dijalankan | `lga/` verbatim + `agwi/vec` dengan OpenCV/scipy/skimage versi Pyodide | sama, versi native |
| Deploy | 1 proyek Vercel statis | Vercel + server Python + CORS |
| Muat pertama | ±12 dtk diukur di Node (runtime + numpy/OpenCV/Pillow), lalu di-cache browser; paket Stage 7 dimuat saat dibutuhkan | kecil, tetapi cold start di tier gratis |
| Kecepatan A-GWi 481×321 | ±1.4 dtk (Node V8), dihitung per orientasi dengan progres | ±0.7 dtk (`vec`), 0.26 dtk (Numba paralel) |
| Kurva PR 99 threshold | ±17 dtk, dihitung bertahap di latar belakang | ±6 dtk |
| Privasi | citra upload tidak keluar dari browser | citra dikirim ke server |

Angka native dan Pyodide dibandingkan oleh `tests/test_cross_runtime.py` terhadap fixture native
(`tests/fixtures/native_samples.json`): Stage 1 identik bit, ρ_L/f₀/E_AGWi dalam rel 1e-12
(selisih `exp`/`sin` libm WebAssembly, orde 1e-15), dan peta 8-bit yang dievaluasi identik
(SHA-256).

## Struktur repo

```
simulasi_pipeline_agwi/
├── README.md
├── vercel.json                 build frontend dari root repo
├── render.yaml                 Blueprint Render untuk backend opsional
├── docs/                       00 rencana · 01 formula · 02 arsitektur · 03 kontrak API · 04 verifikasi · 05 peta formula
│   └── data/                   table5_reproduction.json (Tabel 5 pada 200 citra)
├── python/                     SUMBER KEBENARAN NUMERIK
│   ├── pyproject.toml
│   ├── lga/                    methods_v2.py, evaluate_v2.py verbatim @ed5ce90 + VENDOR.json
│   ├── phasepack/              phasepack 1.5 tanpa diubah + VENDOR.json
│   ├── agwi/                   lapisan visualisasi; tidak mengubah angka lga/
│   │   ├── api.py              dispatch(op, payload): satu pintu untuk worker dan FastAPI
│   │   ├── stages.py           s1_preprocess … s7_protocol, kernel_at
│   │   ├── vec.py              _agwi_svc tervektor (identik bit)
│   │   ├── evalfast.py         match_single_annotator dengan kandidat tervektor (hitungan identik)
│   │   ├── compare.py          34 entri halaman Perbandingan (metode, ablasi, grid)
│   │   ├── trace.py            trace per piksel, langkah demi langkah
│   │   ├── fidelity.py         cek runtime {check, max_abs_diff, pass}
│   │   ├── codemap.py          ID formula → file dan rentang baris
│   │   ├── presets.py          Tabel 2, ablasi run_ablation.py, grid Tabel 4, validasi
│   │   ├── images.py           sampel, upload, RGBA, sintetis
│   │   ├── synthetic.py        tepi tangga, batang, ridge, cakram, nampan butir, tekstur
│   │   ├── codec.py            array → bytes (worker) / base64 (HTTP)
│   │   └── webworker.py        jembatan Pyodide
│   ├── tools/                  vendor_lga · make_formulas · make_formula_map · make_native_fixture ·
│   │                           import_bsds · import_uded · import_corn · precompute_compare · reproduce_table5
│   └── tests/                  fidelitas, nilai naskah, lintas runtime, kontrak API, backend
├── backend/                    FastAPI opsional: main.py · requirements.txt · Dockerfile
└── frontend/
    ├── package.json · vite.config.js · index.html
    ├── scripts/                sync-python.mjs (python/{lga,agwi,phasepack} → public/py/) ·
    │                           pyodide-check.mjs (pytest di Pyodide) · pyodide-bench.mjs
    ├── public/samples/         12 sampel + GT, manifest.json, compare/*.json (hitungan native)
    └── src/
        ├── engine/             Engine.js · pyodideEngine.js · httpEngine.js · worker.js
        ├── content/            formulas.json · stages.js · frames.js · algorithm1.js · paperTables.js
        ├── pages/              PipelinePage · ComparePage · AboutPage
        ├── components/         panels/ (Formula, Visual, Trace, Code, Info) · compare/ · canvas/ ·
        │                       PipelineDiagram · Timeline · ParamBar · ImageSource · StageViews
        ├── hooks/              useTimeline · usePipeline
        ├── i18n/               id.json · en.json (default ID)
        └── theme/ · styles/
```

## Kode yang ditampilkan = kode yang dijalankan

Panel Kode mengambil `public/py/**.py`, file yang sama yang dimuat Pyodide (`sync-python.mjs`
menyalinnya sebelum `dev` dan `build`). Blok `agwi/` yang berhubungan dengan sebuah formula diberi
penanda komentar:

```python
# [F2.10] begin
...
# [F2.10] end
```

`lga/` harus tetap verbatim, jadi tidak diberi penanda. `agwi/codemap.py` mencari rentang baris
fungsinya dengan `inspect` saat runtime, sehingga tetap benar bila `lga/` diperbarui. Panel Kode
punya tab **Algoritma 1** (dicetak seperti di naskah, baris stage aktif disorot) dan **Python**.
Peta lengkapnya: [05_FORMULA_MAP.md](05_FORMULA_MAP.md).

## Animasi

Setiap stage dipecah menjadi frame; timeline global adalah gabungan 29 frame:

| Stage | Frame |
|---|---|
| 1 | RGB → I_gray → histogram + CDF → hasil HE → I_norm |
| 2 | G_x (+ koefisien Sobel 5×5) → G_y → E_grad → min-max → ρ_L (histogram, median vs ρ_c) |
| 3 | kurva sigmoid di atas histogram ρ_L → peta f₀ → peta σ → elips envelope di jendela 7×7 |
| 4 | rotasi (m, n) → (m′, n′) → kernel di piksel → 8 orientasi → medan kernel + peta norma L2 |
| 5 | tracer jendela 7×7 dengan jumlah berjalan → sapuan R_θ per orientasi |
| 6 | \|R_θ\| + roda orientasi → maksimum → θ* × E → E_norm |
| 7 | PNG 8-bit → threshold → thinning → matching TP/FP/FN → kurva PR |

Kontrol: play/pause, maju/mundur, reset, scrubber, kecepatan 0.5×/1×/2×, mode **Explain** dan
**Fast** (visual saja). Komputasi dijalankan sekali per kombinasi parameter dan di-cache di
worker (kunci: citra, stage, parameter yang memengaruhi stage itu); animasi hanya memutar ulang.
Kurva PR Stage 7 dan kurva halaman Perbandingan dihitung bertahap dengan prioritas rendah, jadi
tidak menahan permintaan yang menggambar stage.

## Status bar

`components/StatusBar.jsx` tampil tetap di bawah jendela pada semua halaman:

| Kolom | Sumber |
|---|---|
| Status (titik warna + teks) | `engine.onStatus` (tahap muat worker: runtime → paket → kode → siap; SciPy dkk. saat dibutuhkan), lalu `engine.onInfo` (`engine/activity.js`): operasi yang sedang dihitung (permintaan normal tertua, urutan worker), jumlah antre, durasi operasi terakhir; galat pipeline |
| Latar belakang | jumlah permintaan prioritas rendah (kurva PR bertahap) |
| Library | pesan `libs` dari worker: paket yang sudah dimuat dan yang sedang dimuat |
| Engine | versi Pyodide (`package.json`) dan Python, numpy, OpenCV, Pillow dari op `meta` (tooltip) |
| Build | `__APP_VERSION__` (package.json), `__BUILD_COMMIT__` (`VERCEL_GIT_COMMIT_SHA` atau `git rev-parse`), `__BUILD_TIME__`, disuntik `vite.config.js` |

Di layar < 1100 px kolom library disembunyikan, < 700 px kolom engine juga.

## Batasan ukuran

Citra upload yang sisi panjangnya > 640 px diperkecil, dan UI memberi tanda "diperkecil untuk
visualisasi" karena hasilnya tidak sama dengan citra ukuran asli. Sampel bawaan dijalankan pada
ukuran asli. Upload JPEG diberi catatan: piksel hasil decode bisa beda antara OpenCV native dan
Pyodide, jadi sampel bawaan disimpan sebagai PNG.
