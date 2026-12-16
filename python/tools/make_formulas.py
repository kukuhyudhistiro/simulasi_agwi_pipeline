"""Write frontend/src/content/formulas.json, the formula registry of the A-GWi paper.

Kept as Python (raw strings) so the LaTeX needs no JSON escaping. IDs: F2.n = Eq. (n) of
JESA 59(9) 2495-2508; D2.x = definitions in the text and Algorithm 1; P2.x = protocol
steps of Section 4.2 without an equation number. KaTeX macros: \\vin{} input, \\vpar{}
parameter, \\vmid{} intermediate, \\vout{} output (FormulaPanel.jsx).

Usage (from python/):  python tools/make_formulas.py [--check]
"""
import json
import pathlib
import sys

OUT = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "src" / "content" / "formulas.json"


def F(id, eq, stage, section, algo, title_id, title_en, latex, symbols=(), note=None, code=None):
    d = dict(id=id, eq=eq, stage=stage, section=section, algo_lines=algo,
             kind="equation" if eq else ("protocol" if id.startswith("P") else "definition"),
             title={"id": title_id, "en": title_en}, latex=latex,
             symbols=[dict(tex=t, role=r, desc={"id": a, "en": b}) for t, r, a, b in symbols])
    if note:
        d["code_note"] = {"id": note[0], "en": note[1]}
    if code:
        d["code"] = {"file": code[0], "function": code[1]}
    return d


M = ("lga/methods_v2.py",)
E = ("lga/evaluate_v2.py",)
FORMULAS = [
    F("F2.1", 1, 1, "3.1", [1], "Grayscale ITU-R BT.601", "ITU-R BT.601 grayscale",
      r"\vout{I_{\mathrm{gray}}}(u,v) = 0.299\,\vin{R} + 0.587\,\vin{G} + 0.114\,\vin{B}",
      [("R,G,B", "in", "kanal citra (0–255)", "image channels (0–255)"),
       ("I_{\\mathrm{gray}}", "out", "citra grayscale 0–255", "grayscale image 0–255")],
      ("Citra dibaca dengan cv2.imread (urutan BGR). Jumlah dihitung dalam float64 lalu dipotong: np.clip(gray, 0, 255).astype(np.uint8), jadi floor, bukan pembulatan.",
       "The image is read with cv2.imread (BGR order). The sum is computed in float64 and then truncated: np.clip(gray, 0, 255).astype(np.uint8), i.e. floor, not rounding."),
      M + ("preprocess",)),
    F("F2.2", 2, 1, "3.1", [1], "Histogram equalization dan normalisasi", "Histogram equalization and normalization",
      r"\vout{I_{\mathrm{norm}}}(u,v) = \mathrm{HistEq}\big(\vin{I_{\mathrm{gray}}}\big)\,/\,255",
      [("I_{\\mathrm{gray}}", "in", "hasil Pers. (1), uint8", "output of Eq. (1), uint8"),
       ("I_{\\mathrm{norm}}", "out", "citra ternormalisasi di [0, 1], input semua metode", "normalized image in [0, 1], input of every method")],
      ("HistEq = cv2.equalizeHist (OpenCV), dipanggil pada citra uint8 hasil Pers. (1).",
       "HistEq = cv2.equalizeHist (OpenCV), applied to the uint8 image of Eq. (1)."),
      M + ("preprocess",)),
    F("F2.3", 3, 2, "3.2", [2], "Turunan horizontal Sobel 5×5", "Horizontal Sobel derivative 5×5",
      r"\vmid{G_x} = \mathrm{Sobel}\big(\vin{I_{\mathrm{norm}}},\ dx = 1,\ \vpar{ksize} = 5\big)",
      [("I_{\\mathrm{norm}}", "in", "hasil Pers. (2)", "output of Eq. (2)"),
       ("ksize", "par", "aperture Sobel (5)", "Sobel aperture (5)"),
       ("G_x", "mid", "gradien arah kolom", "gradient along columns")],
      ("cv2.Sobel(I_norm, CV_64F, 1, 0, ksize=5), border bawaan OpenCV = reflect-101.",
       "cv2.Sobel(I_norm, CV_64F, 1, 0, ksize=5), OpenCV default border = reflect-101."),
      M + ("estimate_density_sobel",)),
    F("F2.4", 4, 2, "3.2", [2], "Turunan vertikal Sobel 5×5", "Vertical Sobel derivative 5×5",
      r"\vmid{G_y} = \mathrm{Sobel}\big(\vin{I_{\mathrm{norm}}},\ dy = 1,\ \vpar{ksize} = 5\big)",
      [("G_y", "mid", "gradien arah baris", "gradient along rows")], None, M + ("estimate_density_sobel",)),
    F("F2.5", 5, 2, "3.2", [2], "Energi gradien", "Gradient energy",
      r"\vmid{E_{\mathrm{grad}}}(u,v) = \sqrt{\vin{G_x}^2 + \vin{G_y}^2}",
      [("E_{\\mathrm{grad}}", "mid", "magnitudo gradien Euclid", "Euclidean gradient magnitude")], None,
      M + ("estimate_density_sobel",)),
    F("F2.6", 6, 2, "3.2", [2], "Aktivitas gradien lokal", "Local gradient activity",
      r"\vout{\rho_L}(u,v) = \mathrm{GaussianBlur}\big(\mathrm{minmax}(\vin{E_{\mathrm{grad}}}),\ 5\times 5\big)",
      [("\\rho_L", "out", "aktivitas gradien lokal, [0, 1]", "local gradient activity, [0, 1]")],
      ("cv2.normalize(NORM_MINMAX) lalu cv2.GaussianBlur((5, 5), 0): σ dihitung OpenCV dari ukuran, 0.3·((5−1)·0.5−1)+0.8 = 1.1. Karena blur dilakukan setelah min-max, maksimum ρ_L bisa < 1.",
       "cv2.normalize(NORM_MINMAX) then cv2.GaussianBlur((5, 5), 0): OpenCV derives σ from the size, 0.3·((5−1)·0.5−1)+0.8 = 1.1. Because the blur follows the min-max, the maximum of ρ_L can be < 1."),
      M + ("estimate_density_sobel",)),
    F("D2.1", None, 3, "3.3.1", [4], "Fungsi logistik", "Logistic function",
      r"S(z) = \frac{1}{1 + e^{-z}}", [], None, M + ("_agwi_svc",)),
    F("F2.7", 7, 3, "3.3.1", [4], "Frekuensi pusat adaptif", "Adaptive centre frequency",
      r"\vout{f_{0,\mathrm{adapt}}}(u,v) = \vpar{f_{\min}} + (\vpar{f_{\max}} - f_{\min})\,S\big(\vpar{k_s}\,(\vin{\rho_L}(u,v) - \vpar{\rho_c})\big)",
      [("f_{\\min}, f_{\\max}", "par", "batas frekuensi 0.05 dan 0.45 siklus/piksel", "frequency bounds 0.05 and 0.45 cycles/pixel"),
       ("k_s", "par", "kecuraman sigmoid (25)", "sigmoid steepness (25)"),
       ("\\rho_c", "par", "pusat sigmoid (0.5)", "sigmoid centre (0.5)"),
       ("f_{0,\\mathrm{adapt}}", "out", "frekuensi pusat per piksel", "per-pixel centre frequency")],
      ("Naskah §3.3.1: median ρ_L di BSDS500 = 0.091, jadi argumen sigmoid di median = 25·(0.091 − 0.5) = −10.2 dan dalam praktik sebagian besar piksel mendapat f₀ dekat f_min (§5.3: 92.8 % piksel dalam 1 % dari batas bawah).",
       "Manuscript Section 3.3.1: the median of ρ_L on BSDS500 is 0.091, so the sigmoid argument at the median is 25·(0.091 − 0.5) = −10.2 and in practice most pixels receive f₀ close to f_min (Section 5.3: 92.8 % of pixels within 1 % of the lower bound)."),
      M + ("_agwi_svc",)),
    F("F2.8", 8, 3, "3.3.2", [5], "Skala adaptif", "Adaptive scale",
      r"\vout{\sigma_{\mathrm{adapt}}}(u,v) = \vpar{c}\,/\,\vin{f_{0,\mathrm{adapt}}}(u,v),\qquad c = \frac{\sqrt{\ln 2 / 2}}{\pi} = 0.1874",
      [("c", "par", "koefisien skala", "scale coefficient"),
       ("\\sigma_{\\mathrm{adapt}}", "out", "skala Gaussian per piksel, 0.42–3.75 piksel", "per-pixel Gaussian scale, 0.42–3.75 pixels")],
      ("Kode: SIGMA_COEF['paper'] = 0.187391. Naskah menyebut jendela 7×7 menyimpan 88 % massa envelope di f_max dan 11 % di f_min; perhitungan langsung (jumlah envelope dalam 7×7 dibanding integral penuh) memberi ≈ 100 % dan ≈ 23 %, dan repo tidak memuat skrip angka itu.",
       "Code: SIGMA_COEF['paper'] = 0.187391. The paper says the 7×7 window keeps 88 % of the envelope mass at f_max and 11 % at f_min; a direct computation (envelope sum inside 7×7 over the full integral) gives about 100 % and 23 %, and the repository has no script for those figures."),
      M + ("_agwi_svc",)),
    F("F2.9", 9, 3, "3.3.2", [5, 6], "Lebar envelope dua sumbu", "Envelope widths along the two axes",
      r"\vout{\sigma_x} = \vin{\sigma_{\mathrm{adapt}}},\qquad \vout{\sigma_y} = \sigma_{\mathrm{adapt}}\,/\,\vpar{\gamma}",
      [("\\gamma", "par", "rasio aspek (0.5), jadi σ_y = 2σ_x", "aspect ratio (0.5), so σ_y = 2σ_x")], None, M + ("_agwi_svc",)),
    F("D2.2", None, 4, "3.4", [8], "Orientasi", "Orientations",
      r"\vmid{\theta_o} = o\cdot\frac{\pi}{\vpar{N}},\quad o = 0,\dots,N-1",
      [("N", "par", "jumlah orientasi (8, jarak 22.5°)", "number of orientations (8, 22.5° apart)")],
      ("Di _agwi_svc, m (x di kode) adalah offset BARIS, jadi pada θ = 0 carrier berjalan ke bawah (merespons tepi horizontal). Pada GWi statis (gabor_imaginary) x adalah kolom. Maksimum atas 8 orientasi sama, tetapi peta per-θ bergeser θ → 90° − θ.",
       "In _agwi_svc, m (x in the code) is the ROW offset, so at θ = 0 the carrier runs down the rows (responds to horizontal edges). In static GWi (gabor_imaginary) x is the column. The maximum over the 8 orientations is the same, but the per-θ maps are relabelled θ → 90° − θ."),
      M + ("_agwi_svc",)),
    F("D2.3", None, 4, "3.4", [9], "Indeks terputar", "Rotated indices",
      r"\vmid{m'} = m\cos\theta_o + n\sin\theta_o,\qquad \vmid{n'} = -m\sin\theta_o + n\cos\theta_o,\qquad m,n \in \{-3,\dots,3\}",
      [], None, M + ("_agwi_svc",)),
    F("F2.10", 10, 4, "3.4", [9], "Kernel imaginer per piksel", "Per-pixel imaginary kernel",
      r"\vout{\psi_{\mathrm{imag}}}(m,n) = \exp\!\Big[-0.5\Big(\frac{\vmid{m'}^2}{\vin{\sigma_x}^2} + \frac{\vmid{n'}^2}{\vin{\sigma_y}^2}\Big)\Big]\,\sin\!\big(2\pi\,\vin{f_{0,\mathrm{adapt}}}\,m'\big)",
      [("\\psi_{\\mathrm{imag}}", "out", "kernel 7×7, berbeda di setiap piksel", "7×7 kernel, different at every pixel")],
      ("Kernel tidak dinormalisasi: norma L2-nya 3.010 di f_min dan 0.030 di f_max (§3.5), sehingga amplitudo respons ikut berubah dengan ρ_L. Varian A11 menormalkan L2. Kedua angka naskah berlaku pada θ = 0° dan 90°; di f_max norma bergantung kuat pada θ (0.48 pada 22.5°, 0.30 pada 45°) karena σ_x = 0.42 px dan pada θ = 0° semua tap bercarrier ≠ 0 ada di |m′| ≥ 1.",
       "The kernel is not normalized: its L2 norm is 3.010 at f_min and 0.030 at f_max (§3.5), so the response amplitude changes with ρ_L. Variant A11 applies L2 normalization. Both manuscript values hold at θ = 0° and 90°; at f_max the norm depends strongly on θ (0.48 at 22.5°, 0.30 at 45°) because σ_x = 0.42 px and at θ = 0° every tap with a non-zero carrier lies at |m′| ≥ 1."),
      M + ("_agwi_svc",)),
    F("F2.11", 11, 5, "3.5", [10], "Konvolusi bervariasi spasial", "Spatially varying convolution",
      r"\vout{R_o}(u,v) = \sum_{m}\sum_{n} \vin{I_{\mathrm{norm}}}(u+m,\,v+n)\,\vin{\psi_{\mathrm{imag}}}(m,n)",
      [("R_o", "out", "respons bertanda pada orientasi θ_o", "signed response at orientation θ_o")],
      ("Ditulis sebagai korelasi. Padding = cv2.BORDER_REFLECT (piksel tepi diulang: fedcba|abcdef), berbeda dengan reflect-101 bawaan Sobel/Gaussian di Stage 2. Di browser dihitung agwi/vec.py (tanpa Numba), identik bit dengan _agwi_svc.",
       "Written as a correlation. Padding = cv2.BORDER_REFLECT (edge pixel repeated: fedcba|abcdef), unlike the reflect-101 default of Sobel/Gaussian in Stage 2. In the browser it is computed by agwi/vec.py (no Numba), bit-identical to _agwi_svc."),
      M + ("_agwi_svc",)),
    F("F2.12", 12, 6, "3.6", [11], "Magnitudo per orientasi", "Magnitude per orientation",
      r"\vout{M_o}(u,v) = \big|\vin{R_o}(u,v)\big|", [], None, M + ("_agwi_svc",)),
    F("F2.13", 13, 6, "3.6", [11, 13], "Max-pooling lintas orientasi", "Cross-orientation max pooling",
      r"\vout{E_{\mathrm{AGWi}}}(u,v) = \max_o \vin{M_o}(u,v)", [],
      ("Kode memulai mag = 0 dan mengganti bila |R| > mag (sama dengan maksimum karena |R| ≥ 0).",
       "The code starts at mag = 0 and replaces it when |R| > mag (equal to the maximum since |R| ≥ 0)."),
      M + ("_agwi_svc",)),
    F("F2.14", 14, 6, "3.6", [15], "Normalisasi min-max per citra", "Per-image min-max normalization",
      r"\vout{E_{\mathrm{norm}}} = \frac{\vin{E_{\mathrm{AGWi}}} - \min E_{\mathrm{AGWi}}}{\max E_{\mathrm{AGWi}} - \min E_{\mathrm{AGWi}}}",
      [], ("Dilakukan saat peta disimpan sebagai PNG (run_experiment.save_magnitude_png), lihat P2.1.",
           "Done when the map is saved as PNG (run_experiment.save_magnitude_png), see P2.1.")),
    F("P2.1", None, 7, "4.2", [], "Peta 8-bit yang dievaluasi", "8-bit map that is evaluated",
      r"\vout{\hat E} = \big\lfloor 255\,\vin{E_{\mathrm{norm}}} \big\rfloor / 255", [],
      ("(norm·255).astype(np.uint8) memotong (floor). evaluate_v2 membaca PNG lalu membagi 255 (float32).",
       "(norm·255).astype(np.uint8) truncates (floor). evaluate_v2 reads the PNG and divides by 255 (float32)."),
      E + ("load_pred_png",)),
    F("P2.2", None, 7, "4.2", [], "Threshold dan thinning", "Threshold and thinning",
      r"\vout{B_t} = \mathrm{thin}\big([\,\vin{\hat E} \ge \vpar{t}\,]\big),\quad t \in \{0.01, 0.02, \dots, 0.99\}", [],
      ("99 ambang = linspace(1/100, 99/100, 99); skimage.morphology.thin, juga pada GT.",
       "99 thresholds = linspace(1/100, 99/100, 99); skimage.morphology.thin, also applied to the GT."),
      E + ("evaluate_threshold",)),
    F("P2.3", None, 7, "4.2", [], "Matching per anotator", "Matching per annotator",
      r"\|p - g\| \le \vpar{\tau} = 0.0075\cdot\sqrt{H^2 + W^2}", [],
      ("KDTree.query_ball_point, lalu greedy satu-ke-satu menurut jarak naik, per anotator. Prediksi benar bila cocok dengan minimal satu anotator; cntR dijumlah atas anotator.",
       "KDTree.query_ball_point, then greedy one-to-one by increasing distance, per annotator. A prediction is correct if it matches at least one annotator; cntR is summed over annotators."),
      E + ("match_single_annotator",)),
    F("F2.15", 15, 7, "4.2", [], "Recall", "Recall", r"\vout{R}(t) = \vin{cntR}(t)\,/\,\vin{sumR}(t)", [], None, E + ("_prf",)),
    F("F2.16", 16, 7, "4.2", [], "Precision", "Precision", r"\vout{P}(t) = \vin{cntP}(t)\,/\,\vin{sumP}(t)", [], None, E + ("_prf",)),
    F("F2.17", 17, 7, "4.2", [], "F-measure", "F-measure", r"\vout{F}(t) = \frac{2\,P(t)\,R(t)}{P(t) + R(t)}", [],
      ("Penyebut dijaga dengan EPS = 1e-10.", "Denominators are guarded with EPS = 1e-10."), E + ("_prf",)),
    F("F2.18", 18, 7, "4.2", [], "ODS", "ODS", r"\mathrm{ODS} = \max_t F(t)", [],
      ("Hitungan dijumlah atas citra sebelum P/R/F. Halaman Pipeline memakai satu citra dan halaman Perbandingan beberapa citra contoh, jadi angkanya bukan angka Tabel 5/6.",
       "Counts are summed over images before P/R/F. The Pipeline page uses one image and the Comparison page a few sample images, so the numbers are not those of Tables 5/6."),
      E + ("aggregate",)),
    F("F2.19", 19, 7, "4.2", [], "OIS", "OIS", r"\mathrm{OIS} = F\ \text{evaluated at}\ t_i^{*} = \arg\max_t F_i(t)", [],
      ("Hitungan pada t terbaik tiap citra diakumulasi, lalu P/R/F dihitung sekali (bukan rata-rata F per citra). AP = luas kurva PR dataset dengan precision dibuat monoton.",
       "The counts at each image's best t are accumulated, then P/R/F are computed once (not a mean of per-image F). AP = area under the dataset PR curve with monotone precision."),
      E + ("aggregate",)),
]

doc = {
    "_about": "Registri formula A-GWi, dibuat oleh python/tools/make_formulas.py (jangan diedit tangan). F2.n = Pers. (n) naskah JESA 59(9) 2495–2508; D2.x = definisi di teks/Algoritma 1; P2.x = langkah protokol §4.2 tanpa nomor persamaan.",
    "roles": {"in": {"id": "input", "en": "input"}, "par": {"id": "parameter", "en": "parameter"},
              "mid": {"id": "hasil antara", "en": "intermediate"}, "out": {"id": "output", "en": "output"}},
    "formulas": FORMULAS,
}
text = json.dumps(doc, indent=1, ensure_ascii=False) + "\n"
if "--check" in sys.argv:
    if OUT.read_text() != text:
        sys.exit(f"{OUT} is out of date: run python tools/make_formulas.py")
    print("check: OK")
else:
    OUT.write_text(text)
    print(f"wrote {len(FORMULAS)} formulas to {OUT}")
