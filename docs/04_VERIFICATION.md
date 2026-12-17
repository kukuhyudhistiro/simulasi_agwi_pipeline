# 4. Checklist verifikasi

Dipakai sebelum rilis atau setelah mengubah `lga/`, `python/agwi/`, atau frontend. Kolom
**Status** berisi hasil pemeriksaan terakhir (17 Des 2026; macOS arm64, Python 3.13 native,
Node, Pyodide 314.0.8, pane browser Claude; bagian F pada <https://simulasiagwipipeline.vercel.app/>).
✓ = lulus, ○ = belum diperiksa (alasan di kolom Catatan).

Nilai acuan dihitung dari `lga/` (`localgradientactivity-@ed5ce90`). Jika `lga/` diperbarui,
buat ulang nilai acuan sebelum mencentang.

## A. Otomatis

| # | Pemeriksaan | Perintah (dari root repo) | Hasil yang diharapkan | Status |
|---|---|---|---|---|
| A1 | Tes native | `python/.venv/bin/python -m pytest -q python/tests` | semua lulus; 8 dilewati (sampel tanpa hash RGB tercatat) | ✓ 114 lulus, 8 dilewati |
| A2 | Tes di Pyodide | `cd frontend && npm run check:pyodide` | lulus; tes Numba, FastAPI, dan sampel tanpa hash dilewati | ✓ 85 lulus, 35 dilewati |
| A3 | Salinan `lga/` tidak diubah | bagian A1 (`test_vendor.py`) | SHA-256 = `lga/VENDOR.json` | ✓ |
| A4 | Registri formula mutakhir | `python/.venv/bin/python python/tools/make_formulas.py --check` | `check: OK` | ✓ |
| A5 | Peta formula (docs/05) mutakhir | `python/.venv/bin/python python/tools/make_formula_map.py --check` | `check: OK` | ✓ |
| A6 | Hitungan Perbandingan native mutakhir | `python/.venv/bin/python python/tools/precompute_compare.py --check` | `check: OK` (8 sampel ber-GT × 34 entri: hitungan 99 threshold dan SHA-256 peta) | ✓ |
| A7 | Build produksi | `cd frontend && npm run build` | sukses; `dist/py/manifest.json` dan `dist/samples/` ada | ✓ |
| A8 | Bundel sampel = sumber | `import_bsds.py <BSR> --check`, `import_uded.py <UDED> --check`, `import_corn.py <corn_dataset> --check` | `bundle up to date` | ✓ (17 Des, diimpor ulang setelah perbaikan catatan; butuh dataset lokal) |

Yang dicakup A1/A2:

- `test_vec.py`: `agwi.vec` vs `_agwi_svc` Numba, 3 citra × 8 varian, max |Δ| = 0 dan 0 piksel 8-bit
  berubah;
- `test_stage1.py` … `test_stage7.py`: setiap stage = fungsi rujukan (selisih 0) untuk Tabel 2,
  ablasi, dan grid; nilai naskah (c, argumen sigmoid, norma L2 3.010/0.030 pada θ = 0° dan 90°,
  σ dari Pers. 8);
- `evalfast` = `evaluate_v2.evaluate_threshold` di 99 threshold;
- `test_cross_runtime.py`: angka Pyodide = fixture native (Stage 1 identik bit, ρ_L/f₀/E rel 1e-12,
  peta 8-bit identik SHA-256);
- `test_compare.py`: peta semua entri = peta native, hitungan = tersimpan;
- `test_backend.py`: setiap op punya rute FastAPI, array utuh lewat base64, galat → 422;
- kontrak API dan galat; trace golden.

## B. Angka per stage di browser (sampel bsds500_3063, Tabel 2, HE)

Angka acuan dari `agwi.api.dispatch` native; browser harus sama (Pyodide = native, A2).

| # | Stage | Nilai acuan | Status |
|---|---|---|---|
| B1 | 1 | 481×321; I_norm ∈ [0, 1], rata-rata 0.5036; badge "✓ 3 identik dengan methods_v2" | ✓ |
| B2 | 2 | median ρ_L 0.0358, maks 0.7113; σ blur 1.1; badge ρ_L == `estimate_density_sobel` (Δ 0) | ✓ |
| B3 | 3 | z(median) = 25 × (0.0358 − 0.5) = −11.61; 98.8 % piksel f₀ dekat f_min; σ ∈ [0.418, 3.748] | ✓ |
| B4 | 4 | λ = 20 px di f_min, 2.22 px di f_max; norma L2 per piksel (θ = 0°) 0.032–3.104 | ✓ |
| B5 | 5–6 | E maks 6.393; cek `_agwi_svc` verbatim pada potongan 16×16 (Δ ≤ 1e-12) | ✓ |
| B6 | 7 | t = 0.50: P 0.797, R 0.452, F 0.577; F terbaik 0.666 di t = 0.34, AP 0.686; badge 2 cek `evaluate_v2` | ✓ |

## C. Citra input

| # | Pemeriksaan | Status |
|---|---|---|
| C1 | 12 sampel bawaan termuat dengan catatan sumber (BSDS500 → Gambar 8, rujukan [38]; UDED → Gambar 9, rujukan [37]; jagung: §6, belum dievaluasi) | ✓ |
| C2 | 6 jenis sintetis; `texture` menaikkan f₀ di kiri (median ≈ 0.195) dan tetap f_min di kanan | ✓ |
| C3 | Upload PNG + GT; JPEG diberi catatan decoder; > 640 px diberi tanda "diperkecil" | ✓ lewat API (`test_upload_is_downscaled_and_jpeg_flagged`); ○ dialog file di UI tidak diuji (pane browser tidak bisa memilih file) |

## D. Kontrol dan tampilan

| # | Pemeriksaan | Status |
|---|---|---|
| D1 | 29 frame; play/pause/maju/mundur/reset, scrubber, kecepatan, Explain/Fast | ✓ |
| D2 | Klik peta memilih piksel; trace, kernel, tracer, roda orientasi mengikuti | ✓ |
| D3 | Setelan Tabel 2/ablasi/grid; field yang beda diberi badge; stage hilir dihitung ulang | ✓ |
| D4 | Panel Kode menyorot baris yang benar (docs/05); tab Algoritma 1 + catatan nomor persamaan | ✓ |
| D5 | ID/EN lengkap (kunci id.json = en.json), tema terang/gelap | ✓ |
| D6 | Konsol bersih setelah muat ulang | ✓ |

## E. Halaman Perbandingan

| # | Pemeriksaan | Status |
|---|---|---|
| E1 | Metode: 6 peta + 2 pembanding, badge "✓ … peta identik dengan native" | ✓ |
| E2 | Ablasi (18 entri) dan grid (8 sel); entri berkonfigurasi sama dihitung sekali | ✓ |
| E3 | Kurva PR dan tabel dari hitungan native; tombol verifikasi menghitung ulang di browser dan cocok | ✓ (`test_compare.py` di Pyodide, Langkah 6) |
| E4 | Gabungan mengikuti dataset sampel: BSDS500 (4 citra, vs Tabel 5) atau UDED (3 citra, vs Tabel 6) | ✓ |
| E5 | Kolom peringkat dan rasio vs naskah; ringkasan pasangan searah | ✓ (PC λ_min 6: BSDS metode 13/15, UDED 15/15, jagung3 13/15; ablasi 20/21, grid 16/28) |
| E6 | Tabel naskah (4–8) sama dengan naskah, termasuk CI, p, Cliff δ, efek | ✓ (audit 17 Des) |

## F. Deploy

| # | Pemeriksaan | Status |
|---|---|---|
| F1 | Push ke `main` → Vercel build sukses | ✓ |
| F2 | Situs live memuat Pyodide, `py/manifest.json`, sampel; tanpa galat CORS/aset | ✓ |
| F3 | Situs live menampilkan versi terbaru (kolom peringkat, catatan Algoritma 1) | ✓ |
| F4 | Backend FastAPI (opsional) melayani semua op | ✓ (lokal, `test_backend.py`; tidak di-deploy) |

## G. Kesesuaian dengan naskah

| # | Pemeriksaan | Status |
|---|---|---|
| G1 | Teks yang menyebut "naskah" hanya memuat yang tertulis di naskah; angka turunan ditandai sebagai hitungan | ✓ (audit, 00 §5g) |
| G2 | Algoritma 1 dan Tabel 2 sama dengan naskah | ✓ |
| G3 | Reproduksi Tabel 5 pada 200 citra (`reproduce_table5.py`): keenam metode = naskah (3 desimal; OIS Sobel 0.5036 vs 0.503), dengan PC λ_min 6 yang dipakai aplikasi | ✓ (16 Des, 116 menit) |
| G4 | Urutan metode pada sampel searah dengan naskah (E5) | ✓ sebagian besar; lihat keterbatasan |

## Masalah yang ditemukan saat verifikasi

| Masalah | Perbaikan |
|---|---|
| `methods_v2` meng-import phasepack saat modul dimuat; di browser scipy belum ada, jadi PC tidak tersedia | `compare._ensure_phasepack` meng-import ulang saat PC diminta |
| `np.repeat` di Pyodide (wasm32) menolak jumlah ulangan int64 | `evalfast` memakai `np.intp` |
| Rute FastAPI hanya untuk op stage; `kernel_at` dan op Perbandingan tidak bisa dipanggil lewat HTTP | rute ditambahkan, `test_backend.py` |
| Beberapa teks menyebut hal di luar naskah (BIPED, median Gambar 5/7, asal citra UDED, dll.) | audit 17 Des, daftar di 00 §5g |

## Keterbatasan yang diketahui

- Angka satu citra atau 3–4 citra contoh tidak sama dengan Tabel 4–8; hanya urutan dan rasio
  yang dibandingkan. Pada grid Tabel 4 urutannya paling lemah (16/28): pada sampel semua sel
  bernilai 0.98–1.02 × A-GWi, sedangkan di naskah sel k_s = 5 jelas lebih rendah.
- T5 (massa envelope 88 %/11 %) tidak terreproduksi; atas keputusan penulis aplikasi menampilkan
  hitungannya sendiri (≈ 100 %/23 %) dan mengutip angka naskah di catatan.
- T7: Tabel 3 naskah mencetak λ_min 3 untuk PC, tetapi angka Tabel 5 terbentuk dengan λ_min 6; atas
  keputusan penulis aplikasi memakai 6 (λ_min 3 tetap ada sebagai baris pembanding).
- Muat pertama ±12 dtk (Pyodide + paket), Stage 7 dan PC memuat scipy/scikit-image tambahan.
- Upload JPEG bisa memberi piksel sedikit berbeda dari OpenCV native.
