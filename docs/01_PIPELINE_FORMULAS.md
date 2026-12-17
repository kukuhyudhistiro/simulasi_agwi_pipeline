# 1. Pipeline A-GWi dan formulanya

Sumber: Yudhistiro, Basuki, Rijati, *Adaptive Imaginary Gabor Wavelet: Per-Pixel Kernel
Modulation via Local Gradient Activity for Edge-Based Boundary Detection*, JESA 59(9):
2495–2508, 2026, doi:[10.18280/jesa.590906](https://doi.org/10.18280/jesa.590906)
(selanjutnya "naskah"). Kode: `scripts/methods_v2.py` dan `scripts/evaluate_v2.py` dari
[`localgradientactivity-@ed5ce90`](https://github.com/kukuhyudhistiro/localgradientactivity-/tree/ed5ce905ba0398dad9f81cbb61151b22e9d53c60/scripts),
disalin verbatim ke `python/lga/`.

Stage 1–6 adalah metode (Gambar 2 dan Algoritma 1 naskah). Stage 7 adalah protokol
evaluasi §4.2, bukan bagian metode. Rumus lengkap dengan simbol berwarna ada di panel
Formula aplikasi; peta formula ke baris kode ada di [05_FORMULA_MAP.md](05_FORMULA_MAP.md).

## Stage dan formula

| Stage | Isi | Pers. | Baris Alg. 1 | Frame animasi |
|---|---|---|---|---|
| 1 Preprocessing | RGB → gray BT.601 (float64, dipotong ke uint8) → `cv2.equalizeHist` → /255 | 1–2 | 1 | citra RGB, gray, histogram + CDF, hasil HE, I_norm |
| 2 Aktivitas gradien lokal | Sobel 5×5 → G_x, G_y → E_grad = √(G_x² + G_y²) → min-max → Gaussian 5×5 → ρ_L | 3–6 | 2 | G_x (+ koefisien Sobel), G_y, E_grad, min-max, ρ_L + histogram (median vs ρ_c) |
| 3 Parameter adaptif | f₀ = f_min + (f_max − f_min)·S(k_s(ρ_L − ρ_c)); σ = c/f₀; σ_x = σ, σ_y = σ/γ | 7–9 | 3–6 | kurva sigmoid di atas histogram ρ_L, peta f₀, peta σ, elips envelope di jendela 7×7 |
| 4 Kernel per piksel | ψ(m, n) = exp(−(m′²/σ_x² + n′²/σ_y²)/2)·sin(2πf₀m′), 8 orientasi θ_o = oπ/8 | 10, D2.2–D2.3 | 7–9 | rotasi indeks, kernel di piksel terpilih, 8 orientasi, medan kernel + peta norma L2 |
| 5 Konvolusi bervariasi spasial | R_o(u, v) = Σ_m Σ_n I_norm(u+m, v+n)·ψ_{u,v,o}(m, n), padding reflect | 11 | 10 | tracer jendela 7×7 (jumlah berjalan), sapuan θ |
| 6 Max-pooling dan normalisasi | M_o = \|R_o\|, E_AGWi = max_o M_o, E_norm = min-max | 12–14 | 11–16 | \|R_o\| + roda orientasi, maksimum, θ* × E, E_norm |
| 7 Protokol §4.2 | PNG 8-bit → 99 threshold → thinning → matching per anotator → P, R, F → ODS/OIS/AP | 15–19 | – | PNG 8-bit, threshold, thinning, TP/FP/FN, kurva PR |

Yang membedakan A-GWi dari bank Gabor statis: f₀ dan σ dihitung ulang di setiap piksel
sebelum loop orientasi (baris 4–6 Algoritma 1), sehingga tidak ada bank filter tetap.
Aplikasi menampilkannya sebagai **medan kernel** (Stage 4) dan **tracer yang kernelnya
berubah saat bergeser** (Stage 5).

## Parameter (Tabel 2 naskah)

| Parameter | Simbol | Nilai | Field kode (`AGWiParams`) | Bisa diubah di UI |
|---|---|---|---|---|
| Frekuensi pusat minimum | f_min | 0.05 siklus/piksel | `f_min` | ✓ |
| Frekuensi pusat maksimum | f_max | 0.45 siklus/piksel | `f_max` | ✓ |
| Kecuraman sigmoid | k_s | 25.0 | `k_steepness` | ✓ |
| Pusat sigmoid | ρ_c | 0.5 | `rho_center` | ✓ |
| Jumlah orientasi | N | 8, jarak 22.5° | `n_orientations` | ✓ |
| Ukuran kernel | K | 7 × 7 | `kernel_size` | ✓ |
| Rasio aspek | γ | 0.5 | `aspect` | ✓ |
| Offset fase | ψ | 0 | (sinus murni) | – |
| Koefisien skala | c | 0.1874 | `SIGMA_COEF["paper"]` = √(ln 2 / 2)/π | pilihan `paper` / `octave` (A10) |
| Aperture Sobel aktivitas | – | 5 × 5 | `sobel_ksize` | – |
| Penghalusan Gaussian aktivitas | – | 5 × 5 | `density_blur` | – |
| Penanganan tepi | – | reflection padding | `cv2.BORDER_REFLECT` di `run_agwi` | – |
| Normalisasi kernel | – | tidak ada | `l2_normalize = False` | ✓ (A11) |
| Normalisasi respons | – | per citra ke [0, 1] | Pers. (14) | – |

Protokol §4.2: 99 threshold di [0.01, 0.99], toleransi 0.0075 × diagonal citra
(`evaluate_v2.py`).

**Setelan.** Selain Tabel 2, ParamBar menyediakan setiap varian ablasi `run_ablation.py`
(A2–A14; A7, A8, A12 dan A13 ada di Tabel 8) dan 8 sel grid Tabel 4 (f_min ∈ {0.03, 0.05,
0.08, 0.12} × k_s ∈ {5, 25}). Field yang berbeda dari Tabel 2 diberi badge. Daftar lengkap:
`python/agwi/presets.py`.

## Naskah vs kode

Ditampilkan di aplikasi sebagai catatan, bukan disembunyikan. Rincian dan buktinya di
[00_RENCANA_KERJA.md](00_RENCANA_KERJA.md) §2 dan §5f.

| # | Hal | Naskah | Kode / hasil hitung | Di aplikasi |
|---|---|---|---|---|
| T1 | Norma L2 kernel (§3.5) | 3.010 di f_min, 0.030 di f_max | cocok pada θ = 0° dan 90°; pada 22.5°/45° di f_max 0.48/0.30 | catatan Pers. (10), Stage 4 |
| T2 | c dan argumen sigmoid di median (§3.3) | c = 0.1874; median ρ_L 0.091 → argumen −10.2 | c = 0.187391; −10.225 | trace Stage 3 |
| T4 | Sumbu kernel | m, n indeks jendela | di `_agwi_svc` m = offset baris (θ = 0 → carrier vertikal); GWi statis `run_gwi` memakai x = kolom. Maksimum 8 orientasi tetap sama | catatan rotasi Stage 4 |
| T5 | Massa envelope di jendela 7×7 (§3.3.2) | 88 % di f_max, 11 % di f_min | ≈ 100 % dan ≈ 23 % (jumlah envelope di jendela ÷ integral penuh); definisi penulis tidak ada di repo | keputusan penulis: aplikasi menampilkan hitungannya sendiri, angka naskah dikutip di catatan |
| T6 | Canny (Tabel 3) | gradient magnitude Gaussian σ = 1.4 | `run_canny_gm` memberi angka Tabel 5 pada 200 citra | baseline = `run_canny_gm`; `run_canny_soft` sebagai pembanding |
| T7 | Phase congruency (Tabel 3) | min wavelength 3 | angka Tabel 5 terbentuk dengan λ_min 6 (default `run_pc`) | keputusan penulis: λ_min 6; λ_min 3 sebagai pembanding |
| T9 | Algoritma 1 | label "Eq. (n)" tercetak satu baris di bawah baris yang dimaksud | – | catatan di bawah Algoritma 1 |
| T10 | Peta yang dievaluasi | tidak disebut | PNG 8-bit, `(norm·255).astype(uint8)` (dipotong) lalu /255 | frame "PNG 8-bit" Stage 7, ditandai langkah kode |

## Hasil yang bukan angka naskah

Halaman Pipeline menghitung **satu citra** dan halaman Perbandingan **satu citra atau
gabungan 3–4 citra contoh**. Angkanya tidak sama dengan Tabel 4–8 naskah (200 citra test
BSDS500, 100 citra validasi, 30 citra UDED). Yang dibandingkan adalah **urutan dan rasio**:
kolom peringkat dan rasio terhadap A-GWi menunjukkan berapa pasangan metode yang urutannya
searah dengan naskah. Reproduksi penuh Tabel 5 pada 200 citra (`python/tools/reproduce_table5.py`)
memberi angka naskah (dibulatkan 3 desimal) untuk keenam metode, dengan PC λ_min 6 (T7);
satu-satunya selisih adalah OIS Sobel 0.5036 vs 0.503.
