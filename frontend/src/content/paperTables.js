// Numbers reported in the manuscript (JESA 59(9): 2495-2508, 2026), copied as printed.
// Nothing here is computed by the app. The app's own numbers (one image, or the
// bundled BSDS500 images pooled) are on the "Simulation" tab and are not comparable
// with these (200 BSDS500 test images, 30 UDED images, 100 validation images).

export const DATASETS = [
  { id: 'bsds500', label: 'BSDS500', note: { id: '200 citra test, beberapa anotator per citra (Tabel 5)', en: '200 test images, several annotators per image (Table 5)' } },
  { id: 'uded', label: 'UDED', note: { id: '30 citra, 1 anotator (Tabel 6)', en: '30 images, one annotator (Table 6)' } },
]

// Tables 5 and 6: [value, CI low, CI high] for ODS, OIS, AP (95% CI, 2,000 bootstrap resamples).
const row = (ods, ois, ap) => ({ ods, ois, ap })
export const TABLE56 = {
  bsds500: {
    canny: row([0.533, 0.515, 0.552], [0.562, 0.541, 0.582], [0.493, 0.462, 0.523]),
    sobel: row([0.464, 0.446, 0.483], [0.503, 0.483, 0.524], [0.406, 0.378, 0.436]),
    pc: row([0.524, 0.508, 0.540], [0.542, 0.526, 0.557], [0.417, 0.397, 0.437]),
    gwc: row([0.397, 0.378, 0.417], [0.465, 0.450, 0.481], [0.277, 0.255, 0.302]),
    gwi: row([0.417, 0.399, 0.436], [0.471, 0.455, 0.488], [0.320, 0.297, 0.345]),
    agwi: row([0.534, 0.516, 0.553], [0.566, 0.547, 0.584], [0.485, 0.459, 0.512]),
  },
  uded: {
    canny: row([0.670, 0.616, 0.720], [0.729, 0.691, 0.758], [0.680, 0.624, 0.732]),
    sobel: row([0.637, 0.576, 0.696], [0.713, 0.669, 0.747], [0.647, 0.577, 0.712]),
    pc: row([0.568, 0.532, 0.604], [0.619, 0.589, 0.646], [0.432, 0.391, 0.470]),
    gwc: row([0.507, 0.454, 0.575], [0.586, 0.537, 0.633], [0.366, 0.298, 0.455]),
    gwi: row([0.580, 0.524, 0.631], [0.657, 0.617, 0.690], [0.532, 0.472, 0.590]),
    agwi: row([0.668, 0.616, 0.714], [0.724, 0.686, 0.753], [0.653, 0.604, 0.698]),
  },
}

// Table 7: A-GWi vs each baseline, Wilcoxon signed-rank on per-image F at the ODS
// threshold: [median difference, p, Cliff delta, effect].
export const TABLE7 = {
  bsds500: {
    gwc: ['+0.123', '3.6 × 10⁻³²', '+0.540', 'large'], gwi: ['+0.106', '8.7 × 10⁻³⁴', '+0.474', 'medium'],
    sobel: ['+0.058', '3.4 × 10⁻²⁸', '+0.286', 'small'], pc: ['+0.021', '1.8 × 10⁻⁸', '+0.137', 'negligible'],
    canny: ['+0.002', '0.82', '+0.003', 'ns'],
  },
  uded: {
    gwc: ['+0.147', '3.5 × 10⁻⁸', '+0.578', 'large'], gwi: ['+0.094', '1.9 × 10⁻⁹', '+0.456', 'medium'],
    pc: ['+0.103', '1.9 × 10⁻⁴', '+0.442', 'medium'], sobel: ['+0.036', '1.6 × 10⁻³', '+0.116', 'negligible'],
    canny: ['+0.000', '0.82', '−0.031', 'ns'],
  },
}

// Table 8 (BSDS500 test, 200 images): [ODS, difference to A-GWi, p (Wilcoxon vs A-GWi)].
export const TABLE8 = {
  A0_GWi_static: [0.417, '−0.117', '8.7 × 10⁻³⁴'],
  A13_cdf: [0.361, '−0.173', '2.1 × 10⁻³³'],
  A9_rho_edgemap: [0.508, '−0.026', '4.1 × 10⁻¹⁵'],
  A7_rho_shuffle: [0.530, '−0.004', '4.8 × 10⁻²'],
  A1_AGWi_full: [0.534, '–', '–'],
  A12_static_fmin: [0.535, '+0.001', '0.35'],
  A8_rho_variance: [0.540, '+0.006', '1.8 × 10⁻⁸'],
}

// Table 4 (BSDS500 validation split, 100 images): ODS, OIS, AP, per-image F standard deviation.
export const TABLE4 = {
  G_fmin003_ks5: [0.488, 0.545, 0.410, 0.197], G_fmin003_ks25: [0.526, 0.558, 0.489, 0.123],
  G_fmin005_ks5: [0.460, 0.518, 0.364, 0.167], G_fmin005_ks25: [0.531, 0.565, 0.492, 0.119],
  G_fmin008_ks5: [0.429, 0.488, 0.333, 0.140], G_fmin008_ks25: [0.534, 0.567, 0.484, 0.121],
  G_fmin012_ks5: [0.420, 0.480, 0.321, 0.139], G_fmin012_ks25: [0.510, 0.551, 0.429, 0.137],
}
export const TABLE4_USED = 'G_fmin005_ks25'      // marked † in Table 4

// Label and one-line description per entry (agwi.compare.ENTRIES), shown in chips and tooltips.
const L = (id, en, did, den) => ({ label: { id, en }, info: { id: did, en: den } })
export const ENTRY_INFO = {
  canny: L('Canny (GM, σ 1.4)', 'Canny (GM, σ 1.4)', 'run_canny_gm: Gaussian σ = 1.4 lalu magnitudo Sobel 3×3, kontinu (Tabel 3).', 'run_canny_gm: Gaussian σ = 1.4, then 3×3 Sobel magnitude, continuous (Table 3).'),
  sobel: L('Sobel 3×3', 'Sobel 3×3', 'run_sobel: magnitudo L2 Sobel 3×3.', 'run_sobel: L2 magnitude of the 3×3 Sobel.'),
  pc: L('Phase Congruency', 'Phase Congruency', 'run_pc: 4 skala, 6 orientasi, λ_min 6 (default kode; angka Tabel 5 terbentuk dengan nilai ini, Tabel 3 mencetak 3), mult 2.1, σ_onf 0.55, k 2.', 'run_pc: 4 scales, 6 orientations, λ_min 6 (code default; the Table 5 numbers come from this value, Table 3 prints 3), mult 2.1, σ_onf 0.55, k 2.'),
  gwc: L('GWC', 'GWC', 'run_gwc: Gabor kompleks k 7, λ 4, γ 0.5, 8 orientasi, energi real+imajiner, BORDER_REFLECT.', 'run_gwc: complex Gabor k 7, λ 4, γ 0.5, 8 orientations, real+imaginary energy, BORDER_REFLECT.'),
  gwi: L('GWi', 'GWi', 'run_gwi: Gabor imajiner statis k 7, λ 4 (f 0.25), |respons| maks 8 orientasi.', 'run_gwi: static imaginary Gabor k 7, λ 4 (f 0.25), max |response| over 8 orientations.'),
  agwi: L('A-GWi', 'A-GWi', 'Metode usulan, parameter Tabel 2 (Stage 1–6 halaman Pipeline).', 'Proposed method, Table 2 parameters (Stages 1–6 of the Pipeline page).'),
  canny_soft: L('Canny sapuan histeresis', 'Canny hysteresis sweep', 'run_canny_soft: 25 pasang ambang cv2.Canny dirata-rata. Ini yang dipanggil run_experiment.py untuk "Canny"; Tabel 5 memakai run_canny_gm.', 'run_canny_soft: 25 cv2.Canny threshold pairs averaged. This is what run_experiment.py calls for "Canny"; Table 5 uses run_canny_gm.'),
  pc3: L('PC, λ_min 3', 'PC, λ_min 3', 'run_pc dengan min_wavelength = 3 seperti tertulis di Tabel 3 (tidak menghasilkan angka Tabel 5).', 'run_pc with min_wavelength = 3 as printed in Table 3 (does not give the Table 5 numbers).'),
  A0_GWi_static: L('GWi statis, λ 4', 'Static GWi, λ 4', 'Tanpa adaptasi, frekuensi tinggi (= GWi).', 'No adaptation, high frequency (= GWi).'),
  A13_cdf: L('ρ_L dinormalisasi rank', 'Rank-normalised activity', 'ρ_L diganti CDF-nya, sehingga sigmoid bekerja di seluruh rentang.', 'ρ_L replaced by its CDF, so the sigmoid acts across its full range.'),
  A9_rho_edgemap: L('ρ_L sebagai peta tepi', 'Activity as edge map', 'ρ_L sendiri dievaluasi sebagai peta tepi (run_rho_as_edgemap).', 'ρ_L itself evaluated as the edge map (run_rho_as_edgemap).'),
  A7_rho_shuffle: L('ρ_L dipermutasi spasial', 'Activity spatially permuted', 'Kontrol negatif: ρ_L diacak spasial (seed 0), distribusinya tetap.', 'Negative control: ρ_L spatially shuffled (seed 0), its distribution kept.'),
  A1_AGWi_full: L('A-GWi penuh', 'A-GWi, full', 'Acuan Tabel 8 (= A-GWi Tabel 2).', 'Reference of Table 8 (= A-GWi, Table 2).'),
  A12_static_fmin: L('Kernel statis di f_min', 'Static kernel at f_min', 'Tanpa adaptasi, frekuensi rendah: f 0.05, σ 0.1873906/0.05.', 'No adaptation, low frequency: f 0.05, σ 0.1873906/0.05.'),
  A8_rho_variance: L('ρ_L dari varians lokal', 'Activity from local variance', 'Estimator ρ_L non-gradien (estimate_density_variance).', 'Non-gradient ρ_L estimator (estimate_density_variance).'),
  A2_freq_only: L('Hanya frekuensi adaptif', 'Frequency only', 'σ statis 2.24, f₀ adaptif.', 'Static σ 2.24, adaptive f₀.'),
  A3_scale_only: L('Hanya skala adaptif', 'Scale only', 'f statis 0.25, σ adaptif.', 'Static f 0.25, adaptive σ.'),
  A4_noHE: L('Tanpa HE', 'No HE', 'Preprocessing tanpa histogram equalization.', 'Preprocessing without histogram equalization.'),
  A5_ks_5: L('k_s = 5', 'k_s = 5', 'Sigmoid lebih landai.', 'Shallower sigmoid.'),
  A5_ks_10: L('k_s = 10', 'k_s = 10', 'Sigmoid lebih landai.', 'Shallower sigmoid.'),
  A5_ks_40: L('k_s = 40', 'k_s = 40', 'Sigmoid lebih curam.', 'Steeper sigmoid.'),
  A6_ksize_5: L('Kernel 5×5', '5×5 kernel', 'Jendela kernel 5×5.', '5×5 kernel window.'),
  A6_ksize_9: L('Kernel 9×9', '9×9 kernel', 'Jendela kernel 9×9.', '9×9 kernel window.'),
  A10_octave: L('σ relasi oktaf', 'Octave σ relation', 'σ = c/f₀ dengan c relasi oktaf, bukan 0.187391.', 'σ = c/f₀ with the octave c, not 0.187391.'),
  A11_l2norm: L('Kernel ternormalisasi L2', 'L2-normalised kernel', 'Setiap kernel per piksel dinormalisasi L2.', 'Every per-pixel kernel L2-normalised.'),
  A14_center_med: L('ρ_c = median, k_s 8', 'ρ_c = median, k_s 8', 'Pusat sigmoid di median ρ_L dataset (0.0906), k_s 8.', 'Sigmoid centre at the dataset median of ρ_L (0.0906), k_s 8.'),
}
for (const fm of ['003', '005', '008', '012']) {
  for (const ks of ['5', '25']) {
    const f = `0.${fm.slice(1)}`
    ENTRY_INFO[`G_fmin${fm}_ks${ks}`] = L(`f_min ${f}, k_s ${ks}`, `f_min ${f}, k_s ${ks}`,
      `Grid Tabel 4: f_min = ${f}, k_s = ${ks}, lainnya Tabel 2.`, `Table 4 grid: f_min = ${f}, k_s = ${ks}, the rest as Table 2.`)
  }
}

// Series style: 8 hues of the validated categorical palette; related variants share a
// hue and differ by line style.
export const SERIES = {
  agwi: { slot: 1 }, gwi: { slot: 2 }, gwc: { slot: 3 }, canny: { slot: 4 }, pc: { slot: 5 }, sobel: { slot: 7 },
  canny_soft: { slot: 4, dash: '6 4' }, pc3: { slot: 5, dash: '6 4' },
  A1_AGWi_full: { slot: 1 }, A0_GWi_static: { slot: 2 }, A13_cdf: { slot: 6 }, A9_rho_edgemap: { slot: 7 },
  A7_rho_shuffle: { slot: 5 }, A12_static_fmin: { slot: 4 }, A8_rho_variance: { slot: 3 },
  A2_freq_only: { slot: 0, dash: '6 4' }, A3_scale_only: { slot: 0, dash: '2 3' }, A4_noHE: { slot: 6, dash: '6 4' },
  A5_ks_5: { slot: 1, dash: '2 3' }, A5_ks_10: { slot: 1, dash: '6 4' }, A5_ks_40: { slot: 1, dash: '10 3 2 3' },
  A6_ksize_5: { slot: 3, dash: '6 4' }, A6_ksize_9: { slot: 3, dash: '2 3' }, A10_octave: { slot: 7, dash: '6 4' },
  A11_l2norm: { slot: 5, dash: '2 3' }, A14_center_med: { slot: 0 },
  G_fmin003_ks25: { slot: 2 }, G_fmin003_ks5: { slot: 2, dash: '6 4' },
  G_fmin005_ks25: { slot: 1 }, G_fmin005_ks5: { slot: 1, dash: '6 4' },
  G_fmin008_ks25: { slot: 4 }, G_fmin008_ks5: { slot: 4, dash: '6 4' },
  G_fmin012_ks25: { slot: 5 }, G_fmin012_ks5: { slot: 5, dash: '6 4' },
}

// Shown by default per group: the rows of Tables 5, 8 and 4.
export const DEFAULT_SHOWN = {
  method: ['canny', 'sobel', 'pc', 'gwc', 'gwi', 'agwi'],
  ablation: ['A0_GWi_static', 'A13_cdf', 'A9_rho_edgemap', 'A7_rho_shuffle', 'A1_AGWi_full', 'A12_static_fmin', 'A8_rho_variance'],
  grid: ['G_fmin003_ks5', 'G_fmin003_ks25', 'G_fmin005_ks5', 'G_fmin005_ks25', 'G_fmin008_ks5', 'G_fmin008_ks25', 'G_fmin012_ks5', 'G_fmin012_ks25'],
}
export const DEFAULT_FOCUS = { method: 'agwi', ablation: 'A1_AGWi_full', grid: 'G_fmin005_ks25' }
