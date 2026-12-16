# 5. Peta formula → stage → kode

Dibuat oleh `python/tools/make_formula_map.py` dari `frontend/src/content/formulas.json` dan
`agwi.codemap` (rentang baris yang sama yang disorot panel Kode). Jangan diedit tangan;
jalankan ulang skripnya setelah kode berubah (`--check` gagal bila halaman ini usang).

ID: **F2.n** = Pers. (n) naskah JESA 59(9) 2495–2508; **D2.x** = definisi di teks atau
Algoritma 1 tanpa nomor persamaan; **P2.x** = langkah protokol §4.2 tanpa nomor persamaan.
Kolom kode: *verbatim* = `python/lga/` (salinan byte-identik `localgradientactivity-@ed5ce90`,
baris dari `inspect`), *agwi* = lapisan visualisasi `python/agwi/` (blok bertanda
`# [ID] begin` / `# [ID] end`) yang dicek sama dengan kode verbatim.

## Stage 1: Preprocessing

Op API `preprocess` · baris Algoritma 1: 1

| ID | Formula | § | Kode yang dijalankan | Catatan naskah vs kode |
|---|---|---|---|---|
| **F2.1** Grayscale ITU-R BT.601 | ${I_{\mathrm{gray}}}(u,v) = 0.299\,{R} + 0.587\,{G} + 0.114\,{B}$ | 3.1 | [lga/methods_v2.py:73–95](../python/lga/methods_v2.py#L73-L95) `preprocess` (verbatim)<br>[agwi/stages.py:47–52](../python/agwi/stages.py#L47-L52) blok `[F2.1]` (agwi)<br>[agwi/trace.py:53–60](../python/agwi/trace.py#L53-L60) blok `[F2.1]` (agwi) | Citra dibaca dengan cv2.imread (urutan BGR). Jumlah dihitung dalam float64 lalu dipotong: np.clip(gray, 0, 255).astype(np.uint8), jadi floor, bukan pembulatan. |
| **F2.2** Histogram equalization dan normalisasi | ${I_{\mathrm{norm}}}(u,v) = \mathrm{HistEq}\big({I_{\mathrm{gray}}}\big)\,/\,255$ | 3.1 | [lga/methods_v2.py:73–95](../python/lga/methods_v2.py#L73-L95) `preprocess` (verbatim)<br>[agwi/stages.py:53–57](../python/agwi/stages.py#L53-L57) blok `[F2.2]` (agwi)<br>[agwi/trace.py:61–69](../python/agwi/trace.py#L61-L69) blok `[F2.2]` (agwi) | HistEq = cv2.equalizeHist (OpenCV), dipanggil pada citra uint8 hasil Pers. (1). |

## Stage 2: Aktivitas gradien lokal ρ_L

Op API `activity` · baris Algoritma 1: 2

| ID | Formula | § | Kode yang dijalankan | Catatan naskah vs kode |
|---|---|---|---|---|
| **F2.3** Turunan horizontal Sobel 5×5 | ${G_x} = \mathrm{Sobel}\big({I_{\mathrm{norm}}},\ dx = 1,\ {ksize} = 5\big)$ | 3.2 | [lga/methods_v2.py:235–241](../python/lga/methods_v2.py#L235-L241) `estimate_density_sobel` (verbatim)<br>[agwi/stages.py:102–104](../python/agwi/stages.py#L102-L104) blok `[F2.3]` (agwi) | cv2.Sobel(I_norm, CV_64F, 1, 0, ksize=5), border bawaan OpenCV = reflect-101. |
| **F2.4** Turunan vertikal Sobel 5×5 | ${G_y} = \mathrm{Sobel}\big({I_{\mathrm{norm}}},\ dy = 1,\ {ksize} = 5\big)$ | 3.2 | [lga/methods_v2.py:235–241](../python/lga/methods_v2.py#L235-L241) `estimate_density_sobel` (verbatim)<br>[agwi/stages.py:105–107](../python/agwi/stages.py#L105-L107) blok `[F2.4]` (agwi) |  |
| **F2.5** Energi gradien | ${E_{\mathrm{grad}}}(u,v) = \sqrt{{G_x}^2 + {G_y}^2}$ | 3.2 | [lga/methods_v2.py:235–241](../python/lga/methods_v2.py#L235-L241) `estimate_density_sobel` (verbatim)<br>[agwi/stages.py:108–110](../python/agwi/stages.py#L108-L110) blok `[F2.5]` (agwi) |  |
| **F2.6** Aktivitas gradien lokal | ${\rho_L}(u,v) = \mathrm{GaussianBlur}\big(\mathrm{minmax}({E_{\mathrm{grad}}}),\ 5\times 5\big)$ | 3.2 | [lga/methods_v2.py:235–241](../python/lga/methods_v2.py#L235-L241) `estimate_density_sobel` (verbatim)<br>[lga/methods_v2.py:254–276](../python/lga/methods_v2.py#L254-L276) `transform_rho` (verbatim)<br>[agwi/stages.py:119–122](../python/agwi/stages.py#L119-L122) blok `[F2.6]` (agwi) | cv2.normalize(NORM_MINMAX) lalu cv2.GaussianBlur((5, 5), 0): σ dihitung OpenCV dari ukuran, 0.3·((5−1)·0.5−1)+0.8 = 1.1. Karena blur dilakukan setelah min-max, maksimum ρ_L bisa < 1. |

## Stage 3: Parameter adaptif f₀, σ

Op API `adaptive` · baris Algoritma 1: 3, 4, 5, 6

| ID | Formula | § | Kode yang dijalankan | Catatan naskah vs kode |
|---|---|---|---|---|
| **D2.1** Fungsi logistik | $S(z) = \frac{1}{1 + e^{-z}}$ | 3.3.1 | [lga/methods_v2.py:305–352](../python/lga/methods_v2.py#L305-L352) `_agwi_svc` (verbatim)<br>[lga/methods_v2.py:355–366](../python/lga/methods_v2.py#L355-L366) `compute_f0_sigma_maps` (verbatim)<br>[agwi/vec.py:46–48](../python/agwi/vec.py#L46-L48) blok `[D2.1]` (agwi) |  |
| **F2.7** Frekuensi pusat adaptif | ${f_{0,\mathrm{adapt}}}(u,v) = {f_{\min}} + ({f_{\max}} - f_{\min})\,S\big({k_s}\,({\rho_L}(u,v) - {\rho_c})\big)$ | 3.3.1 | [lga/methods_v2.py:305–352](../python/lga/methods_v2.py#L305-L352) `_agwi_svc` (verbatim)<br>[lga/methods_v2.py:355–366](../python/lga/methods_v2.py#L355-L366) `compute_f0_sigma_maps` (verbatim)<br>[agwi/vec.py:49–54](../python/agwi/vec.py#L49-L54) blok `[F2.7]` (agwi) | Naskah §3.3.1: median ρ_L di BSDS500 = 0.091, jadi argumen sigmoid di median = 25·(0.091 − 0.5) = −10.2 dan dalam praktik sebagian besar piksel mendapat f₀ dekat f_min (§5.3: 92.8 % piksel dalam 1 % dari batas bawah). |
| **F2.8** Skala adaptif | ${\sigma_{\mathrm{adapt}}}(u,v) = {c}\,/\,{f_{0,\mathrm{adapt}}}(u,v),\qquad c = \frac{\sqrt{\ln 2 / 2}}{\pi} = 0.1874$ | 3.3.2 | [lga/methods_v2.py:305–352](../python/lga/methods_v2.py#L305-L352) `_agwi_svc` (verbatim)<br>[agwi/vec.py:55–61](../python/agwi/vec.py#L55-L61) blok `[F2.8]` (agwi) | Kode: SIGMA_COEF['paper'] = 0.187391. Naskah menyebut jendela 7×7 menyimpan 88 % massa envelope di f_max dan 11 % di f_min; perhitungan langsung (jumlah envelope dalam 7×7 dibanding integral penuh) memberi ≈ 100 % dan ≈ 23 %, dan repo tidak memuat skrip angka itu. |
| **F2.9** Lebar envelope dua sumbu | ${\sigma_x} = {\sigma_{\mathrm{adapt}}},\qquad {\sigma_y} = \sigma_{\mathrm{adapt}}\,/\,{\gamma}$ | 3.3.2 | [lga/methods_v2.py:305–352](../python/lga/methods_v2.py#L305-L352) `_agwi_svc` (verbatim)<br>[agwi/vec.py:62–64](../python/agwi/vec.py#L62-L64) blok `[F2.9]` (agwi) |  |

## Stage 4: Kernel imaginer per piksel

Op API `kernel` · baris Algoritma 1: 7, 8, 9

| ID | Formula | § | Kode yang dijalankan | Catatan naskah vs kode |
|---|---|---|---|---|
| **D2.2** Orientasi | ${\theta_o} = o\cdot\frac{\pi}{{N}},\quad o = 0,\dots,N-1$ | 3.4 | [lga/methods_v2.py:305–352](../python/lga/methods_v2.py#L305-L352) `_agwi_svc` (verbatim)<br>[agwi/vec.py:87–89](../python/agwi/vec.py#L87-L89) blok `[D2.2]` (agwi) | Di _agwi_svc, m (x di kode) adalah offset BARIS, jadi pada θ = 0 carrier berjalan ke bawah (merespons tepi horizontal). Pada GWi statis (gabor_imaginary) x adalah kolom. Maksimum atas 8 orientasi sama, tetapi peta per-θ bergeser θ → 90° − θ. |
| **D2.3** Indeks terputar | ${m'} = m\cos\theta_o + n\sin\theta_o,\qquad {n'} = -m\sin\theta_o + n\cos\theta_o,\qquad m,n \in \{-3,\dots,3\}$ | 3.4 | [lga/methods_v2.py:305–352](../python/lga/methods_v2.py#L305-L352) `_agwi_svc` (verbatim)<br>[agwi/vec.py:96–101](../python/agwi/vec.py#L96-L101) blok `[D2.3]` (agwi) |  |
| **F2.10** Kernel imaginer per piksel | ${\psi_{\mathrm{imag}}}(m,n) = \exp\!\Big[-0.5\Big(\frac{{m'}^2}{{\sigma_x}^2} + \frac{{n'}^2}{{\sigma_y}^2}\Big)\Big]\,\sin\!\big(2\pi\,{f_{0,\mathrm{adapt}}}\,m'\big)$ | 3.4 | [lga/methods_v2.py:305–352](../python/lga/methods_v2.py#L305-L352) `_agwi_svc` (verbatim)<br>[agwi/vec.py:102–105](../python/agwi/vec.py#L102-L105) blok `[F2.10]` (agwi) | Kernel tidak dinormalisasi: norma L2-nya 3.010 di f_min dan 0.030 di f_max (§3.5), sehingga amplitudo respons ikut berubah dengan ρ_L. Varian A11 menormalkan L2. Kedua angka naskah berlaku pada θ = 0° dan 90°; di f_max norma bergantung kuat pada θ (0.48 pada 22.5°, 0.30 pada 45°) karena σ_x = 0.42 px dan pada θ = 0° semua tap bercarrier ≠ 0 ada di \|m′\| ≥ 1. |

## Stage 5: Konvolusi bervariasi spasial

Op API `response` · baris Algoritma 1: 10

| ID | Formula | § | Kode yang dijalankan | Catatan naskah vs kode |
|---|---|---|---|---|
| **F2.11** Konvolusi bervariasi spasial | ${R_o}(u,v) = \sum_{m}\sum_{n} {I_{\mathrm{norm}}}(u+m,\,v+n)\,{\psi_{\mathrm{imag}}}(m,n)$ | 3.5 | [lga/methods_v2.py:305–352](../python/lga/methods_v2.py#L305-L352) `_agwi_svc` (verbatim)<br>[lga/methods_v2.py:369–395](../python/lga/methods_v2.py#L369-L395) `run_agwi` (verbatim)<br>[agwi/vec.py:106–108](../python/agwi/vec.py#L106-L108) blok `[F2.11]` (agwi) | Ditulis sebagai korelasi. Padding = cv2.BORDER_REFLECT (piksel tepi diulang: fedcba\|abcdef), berbeda dengan reflect-101 bawaan Sobel/Gaussian di Stage 2. Di browser dihitung agwi/vec.py (tanpa Numba), identik bit dengan _agwi_svc. |

## Stage 6: Max-pooling dan normalisasi

Op API `max_pooling` · baris Algoritma 1: 11, 12, 13, 14, 15, 16

| ID | Formula | § | Kode yang dijalankan | Catatan naskah vs kode |
|---|---|---|---|---|
| **F2.12** Magnitudo per orientasi | ${M_o}(u,v) = \big\vert {R_o}(u,v)\big\vert $ | 3.6 | [lga/methods_v2.py:305–352](../python/lga/methods_v2.py#L305-L352) `_agwi_svc` (verbatim)<br>[agwi/stages.py:341–343](../python/agwi/stages.py#L341-L343) blok `[F2.12]` (agwi) |  |
| **F2.13** Max-pooling lintas orientasi | ${E_{\mathrm{AGWi}}}(u,v) = \max_o {M_o}(u,v)$ | 3.6 | [lga/methods_v2.py:305–352](../python/lga/methods_v2.py#L305-L352) `_agwi_svc` (verbatim)<br>[agwi/stages.py:344–349](../python/agwi/stages.py#L344-L349) blok `[F2.13]` (agwi)<br>[agwi/vec.py:128–130](../python/agwi/vec.py#L128-L130) blok `[F2.13]` (agwi) | Kode memulai mag = 0 dan mengganti bila \|R\| > mag (sama dengan maksimum karena \|R\| ≥ 0). |
| **F2.14** Normalisasi min-max per citra | ${E_{\mathrm{norm}}} = \frac{{E_{\mathrm{AGWi}}} - \min E_{\mathrm{AGWi}}}{\max E_{\mathrm{AGWi}} - \min E_{\mathrm{AGWi}}}$ | 3.6 | [agwi/stages.py:350–353](../python/agwi/stages.py#L350-L353) blok `[F2.14]` (agwi) | Dilakukan saat peta disimpan sebagai PNG (run_experiment.save_magnitude_png), lihat P2.1. |

## Stage 7: Protokol evaluasi §4.2 (bukan bagian metode)

Op API `final` · baris Algoritma 1: –

| ID | Formula | § | Kode yang dijalankan | Catatan naskah vs kode |
|---|---|---|---|---|
| **P2.1** Peta 8-bit yang dievaluasi | ${\hat E} = \big\lfloor 255\,{E_{\mathrm{norm}}} \big\rfloor / 255$ | 4.2 | [lga/evaluate_v2.py:62–64](../python/lga/evaluate_v2.py#L62-L64) `load_pred_png` (verbatim)<br>[agwi/stages.py:404–407](../python/agwi/stages.py#L404-L407) blok `[P2.1]` (agwi) | (norm·255).astype(np.uint8) memotong (floor). evaluate_v2 membaca PNG lalu membagi 255 (float32). |
| **P2.2** Threshold dan thinning | ${B_t} = \mathrm{thin}\big([\,{\hat E} \ge {t}\,]\big),\quad t \in \{0.01, 0.02, \dots, 0.99\}$ | 4.2 | [lga/evaluate_v2.py:97–111](../python/lga/evaluate_v2.py#L97-L111) `evaluate_threshold` (verbatim)<br>[lga/evaluate_v2.py:220–248](../python/lga/evaluate_v2.py#L220-L248) `evaluate_method_dataset` (verbatim)<br>[agwi/stages.py:410–413](../python/agwi/stages.py#L410-L413) blok `[P2.2]` (agwi)<br>[agwi/api.py:155–157](../python/agwi/api.py#L155-L157) blok `[P2.2]` (agwi) | 99 ambang = linspace(1/100, 99/100, 99); skimage.morphology.thin, juga pada GT. |
| **P2.3** Matching per anotator | $\\vert p - g\\vert  \le {\tau} = 0.0075\cdot\sqrt{H^2 + W^2}$ | 4.2 | [lga/evaluate_v2.py:70–94](../python/lga/evaluate_v2.py#L70-L94) `match_single_annotator` (verbatim)<br>[lga/evaluate_v2.py:114–124](../python/lga/evaluate_v2.py#L114-L124) `evaluate_image` (verbatim)<br>[agwi/stages.py:423–438](../python/agwi/stages.py#L423-L438) blok `[P2.3]` (agwi)<br>[agwi/evalfast.py:25–42](../python/agwi/evalfast.py#L25-L42) blok `[P2.3]` (agwi) | KDTree.query_ball_point, lalu greedy satu-ke-satu menurut jarak naik, per anotator. Prediksi benar bila cocok dengan minimal satu anotator; cntR dijumlah atas anotator. |
| **F2.15** Recall | ${R}(t) = {cntR}(t)\,/\,{sumR}(t)$ | 4.2 | [lga/evaluate_v2.py:130–136](../python/lga/evaluate_v2.py#L130-L136) `_prf` (verbatim)<br>[agwi/stages.py:439–445](../python/agwi/stages.py#L439-L445) blok `[F2.15]` (agwi) |  |
| **F2.16** Precision | ${P}(t) = {cntP}(t)\,/\,{sumP}(t)$ | 4.2 | [lga/evaluate_v2.py:130–136](../python/lga/evaluate_v2.py#L130-L136) `_prf` (verbatim)<br>[agwi/stages.py:440–444](../python/agwi/stages.py#L440-L444) blok `[F2.16]` (agwi) |  |
| **F2.17** F-measure | ${F}(t) = \frac{2\,P(t)\,R(t)}{P(t) + R(t)}$ | 4.2 | [lga/evaluate_v2.py:130–136](../python/lga/evaluate_v2.py#L130-L136) `_prf` (verbatim)<br>[agwi/stages.py:441–443](../python/agwi/stages.py#L441-L443) blok `[F2.17]` (agwi) | Penyebut dijaga dengan EPS = 1e-10. |
| **F2.18** ODS | $\mathrm{ODS} = \max_t F(t)$ | 4.2 | [lga/evaluate_v2.py:170–205](../python/lga/evaluate_v2.py#L170-L205) `aggregate` (verbatim)<br>[agwi/api.py:162–166](../python/agwi/api.py#L162-L166) blok `[F2.18]` (agwi) | Hitungan dijumlah atas citra sebelum P/R/F. Halaman Pipeline memakai satu citra dan halaman Perbandingan beberapa citra contoh, jadi angkanya bukan angka Tabel 5/6. |
| **F2.19** OIS | $\mathrm{OIS} = F\ \text{evaluated at}\ t_i^{*} = \arg\max_t F_i(t)$ | 4.2 | [lga/evaluate_v2.py:170–205](../python/lga/evaluate_v2.py#L170-L205) `aggregate` (verbatim)<br>[lga/evaluate_v2.py:139–147](../python/lga/evaluate_v2.py#L139-L147) `interpolated_ap` (verbatim)<br>[agwi/api.py:163–165](../python/agwi/api.py#L163-L165) blok `[F2.19]` (agwi) | Hitungan pada t terbaik tiap citra diakumulasi, lalu P/R/F dihitung sekali (bukan rata-rata F per citra). AP = luas kurva PR dataset dengan precision dibuat monoton. |
