# 3. Kontrak API

Satu fungsi melayani kedua transport:

```python
agwi.api.dispatch(op: str, payload: dict | None, transport="b64") -> dict
```

| Transport | Pemanggil | Array dikirim sebagai |
|---|---|---|
| `raw` | Pyodide worker (`agwi.webworker.handle`) | `bytes` → `ArrayBuffer` yang ditransfer tanpa salin |
| `b64` | FastAPI (`backend/main.py`) | string base64 (little-endian) |
| `none` | tes | `numpy.ndarray` apa adanya |

Galat dilempar sebagai `ApiError(code, message, field)`. Worker mengembalikan
`{"ok": false, "error": {code, message, field}}`; FastAPI mengembalikan HTTP 422 dengan
`detail = {code, message, field}`. Galat yang bukan `ApiError` di worker diberi kode `internal`
beserta traceback.

## Operasi

| Op | Rute HTTP | Isi |
|---|---|---|
| `meta` | `GET /api/meta` | versi, commit rujukan (`lga/VENDOR.json`), Tabel 2, protokol §4.2, setelan (ablasi, grid), pilihan, daftar sampel, jenis sintetis, entri dan kelompok Perbandingan, daftar stage (formula, baris Algoritma 1), versi runtime |
| `load_image` | `POST /api/agwi/load_image` | citra RGB dan GT (array), `image_key` untuk permintaan berikutnya |
| `preprocess` … `final` | `POST /api/agwi/<op>` | satu stage (tabel di bawah) |
| `trace_pixel` | `POST /api/trace/pixel` | trace angka satu piksel sampai stage `options.stage` (1–7) |
| `kernel_at` | `POST /api/agwi/kernel_at` | inspektur kernel satu piksel: patch 7×7, kernel semua θ, hasil kali tap demi tap, R_θ |
| `compare_maps` | `POST /api/agwi/compare_maps` | peta 8-bit entri Perbandingan + cek SHA-256 terhadap peta native |
| `compare_curves` | `POST /api/agwi/compare_curves` | hitungan 99 threshold: tersimpan (native), gabungan beberapa sampel (`set`), atau live bertahap (`part`) |
| `compare_eval` | `POST /api/agwi/compare_eval` | TP/FP/FN dan P/R/F satu entri pada threshold `t` |
| `compare_verify` | `POST /api/agwi/compare_verify` | hitung ulang 99 threshold dan bandingkan dengan hitungan native yang tersimpan |

| Op stage | Stage | Array | Tabel / statistik utama |
|---|---|---|---|
| `preprocess` | 1 | `gray_u8`, `he_u8`, `I_norm` | histogram, CDF, LUT HE |
| `activity` | 2 | `gx`, `gy`, `energy`, `energy_n`, `rho_raw` | histogram ρ_L, koefisien Sobel, median/min/max ρ_L, σ blur |
| `adaptive` | 3 | `S`, `f0`, `sigma_x`, `sigma_y` | kurva f₀(ρ_L), histogram, c, argumen sigmoid di median, % piksel dekat f_min |
| `kernel` | 4 | `norm0`, `sample_kernels`, `ref_kernels` | kernel contoh di kuantil ρ_L, norma per θ, λ di f_min/f_max |
| `response` | 5 | `R` [N, H, W] | rata-rata dan maksimum \|R_θ\| per θ |
| `max_pooling` | 6 | `E`, `E_norm`, `winner` | jumlah piksel per θ*, histogram E_norm |
| `final` | 7 | `E_hat`, `binary`, `thin`, `gt_thin`, `tp`, `fp`, `fn` | hitungan pada t, P/R/F; kurva PR bila diminta |

Op stage menghitung stage hulu yang belum ada dan meng-cache hasil per (citra, stage, parameter
yang memengaruhi stage itu; `presets.STAGE_KEYS`), jadi berpindah stage tidak mengulang konvolusi
per piksel. Cache: 6 citra, 32 hasil stage, 16 kurva, 4 cache Perbandingan (LRU).

## Payload

```jsonc
{
  "image": { "sample": "bsds500_3063" },        // atau salah satu bentuk di bawah
  "params": { "preset": "table2", "k_steepness": 10 },
  "options": {
    "pixel": [201, 140],         // [x, y]; wajib untuk trace_pixel, kernel_at, include_trace
    "include_trace": false,
    "arrays": ["f0", "sigma_x"], // opsional: hanya array ini yang dikirim
    "curve": false,              // Stage 7: true = 99 threshold sekaligus, "cached" = yang sudah ada
    "curve_part": [0, 4],        // Stage 7: hitung threshold [start, stop) saja
    "stage": 7                   // trace_pixel: sampai stage berapa
  }
}
```

**`image`**

| Bentuk | Isi |
|---|---|
| `{"sample": name}` | sampel bawaan (`frontend/public/samples/manifest.json`), ukuran asli |
| `{"file_b64" \| "file_bytes": …, "gt_files": [...], "name": …}` | file PNG/JPEG, di-decode `cv2.imdecode` seperti `cv2.imread` di `preprocess`; sisi > 640 px diperkecil (`meta.downscaled`) |
| `{"rgba_b64" \| "rgba_bytes": …, "width", "height"}` | piksel RGBA dari canvas |
| `{"synthetic": {"kind": …, …}}` | `step`, `bar`, `ridge`, `disc` (size 32–512, lo, hi, angle_deg, width, radius, sigma_r), `grain`, `texture` |
| `{"image_key": key}` | citra yang sudah ada di cache |

**`params`**: `preset` (`table2`, nama varian `run_ablation.py` seperti `A12_static_fmin`, atau sel
grid seperti `G_fmin008_ks5`) lalu field individual yang menimpa preset. Field = nama
`AGWiParams` (`f_min`, `f_max`, `k_steepness`, `rho_center`, `n_orientations`, `aspect`,
`kernel_size`, `sobel_ksize`, `density_blur`, `adapt_freq`, `adapt_scale`, `sigma_relation`,
`l2_normalize`, `f_static`, `sigma_static`), argumen ablasi (`he`, `density`, `rho_transform`) dan
protokol (`n_thresholds`, `max_dist_frac`, `threshold`). Nama atau nilai di luar rentang →
`bad_param`. Respons membawa `params_resolved`, termasuk `changed` (field yang beda dari Tabel 2).

**Payload Perbandingan**: `methods` (daftar ID entri) atau `method`; `set` (daftar sampel untuk
gabungan); `part` [start, stop); `live` (abaikan hitungan tersimpan); `threshold`.

## Bentuk respons op stage

```jsonc
{
  "op": "activity", "stage": 2, "image_key": "…", "image": { "source": "sample", "sample": "bsds500_3063", … },
  "formula_ids": ["F2.3", "F2.4", "F2.5", "F2.6"], "algorithm_lines": [2],
  "params_resolved": { … },
  "arrays": { "rho_raw": { "dtype": "float32", "shape": [321, 481], "data": … }, … },
  "tables": { … }, "stats": { … },
  "fidelity": [ { "check": "rho_L == methods_v2.estimate_density_sobel(I_norm)", "max_abs_diff": 0.0, "pass": true } ],
  "code": [ { "file": "lga/methods_v2.py", "function": "estimate_density_sobel", "lines": [235, 241], "verbatim": true, "formulas": ["F2.3", …] }, … ],
  "provenance": { "reference": "kukuhyudhistiro/localgradientactivity-@ed5ce90 scripts", "commit": "ed5ce90…", "simplified": false },
  "trace": null,
  "timing_ms": { "compute": 12.3, "total": 14.0 }
}
```

Array float dikirim sebagai float32 untuk tampilan; trace membaca nilai float64 di Python.
`int64` dikirim sebagai int32, `bool` sebagai uint8.

## Trace per piksel

```jsonc
{
  "pixel": [201, 140], "stage": "final", "params": { … },
  "steps": [
    { "formula": "F2.1", "expr": "I_gray = 0.299 R + 0.587 G + 0.114 B",
      "inputs": { "R": 109, "G": 135, "B": 172 }, "output": 131.444, "stage": 1, "algo_line": 1 },
    { "formula": "F2.5", "expr": "E_grad = sqrt(G_x^2 + G_y^2)",
      "inputs": { "G_x": -10.992157, "G_y": -1.0 }, "output": 11.03755, "stage": 2, "algo_line": 2 },
    …
    { "formula": "F2.17", "expr": "F = 2PR / (P + R)",
      "inputs": { "P": 0.796899, "R": 0.452371 }, "output": 0.577127, "stage": 7 }
  ],
  "decision": { "kept": false, "reason": { "id": "Piksel ini tidak ada di peta tipis pada t = 0.5.", "en": "…" } }
}
```

Setiap langkah menyebut ID formula ([05_FORMULA_MAP.md](05_FORMULA_MAP.md)), ekspresi, input,
output, stage dan baris Algoritma 1. Panel Trace menyorot langkah frame yang aktif.

## Kode galat

| Kode | Arti |
|---|---|
| `unknown_op` | op tidak ada |
| `bad_param` | parameter, preset, piksel, payload Perbandingan atau transport tidak valid |
| `bad_image` | citra tidak bisa di-decode atau ukuran RGBA tidak cocok |
| `not_found` | file sampel tidak ditemukan (`AGWI_SAMPLES`) |
| `unknown_image_key` | `image_key` sudah keluar dari cache: kirim citranya lagi |
| `no_gt` | Stage 7 / Perbandingan membutuhkan GT |
| `not_implemented` | stage belum dibuat (tidak terjadi sejak Langkah 5) |
| `internal` | galat Python lain (hanya worker) |
