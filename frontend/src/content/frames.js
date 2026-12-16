// One-line caption per animation frame (shown above the visualization).
export const FRAME_TEXT = {
  rgb: { id: 'Citra input RGB, belum diubah.', en: 'RGB input image, unchanged.' },
  gray: { id: 'Pers. (1): bobot BT.601 menggabungkan R, G, B (float64), lalu hasilnya dipotong ke uint8.', en: 'Eq. (1): BT.601 weights combine R, G, B (float64), then the result is truncated to uint8.' },
  histogram: { id: 'Histogram I_gray dan CDF-nya. cv2.equalizeHist memetakan setiap level abu-abu lewat CDF.', en: 'Histogram of I_gray and its CDF. cv2.equalizeHist maps every gray level through the CDF.' },
  he: { id: 'Hasil histogram equalization: level abu-abu tersebar lebih merata.', en: 'After histogram equalization: gray levels are spread more evenly.' },
  norm: { id: 'Pers. (2): dibagi 255 sehingga I_norm ∈ [0, 1]. Citra yang sama dipakai semua metode (§3.1).', en: 'Eq. (2): divided by 255 so that I_norm ∈ [0, 1]. The same image feeds every method (§3.1).' },
  gx: { id: 'Pers. (3): turunan horizontal dengan kernel Sobel 5×5 (penghalusan [1 4 6 4 1] di baris, turunan [−1 −2 0 2 1] di kolom).', en: 'Eq. (3): horizontal derivative with the 5×5 Sobel kernel (smoothing [1 4 6 4 1] along rows, derivative [−1 −2 0 2 1] along columns).' },
  gy: { id: 'Pers. (4): turunan vertikal, kernel yang sama ditransposisi.', en: 'Eq. (4): vertical derivative, the same kernel transposed.' },
  energy: { id: 'Pers. (5): energi gradien = panjang vektor (G_x, G_y). Tinggi di tepi dan tekstur, rendah di area rata.', en: 'Eq. (5): gradient energy = length of (G_x, G_y). High at edges and texture, low in flat areas.' },
  minmax: { id: 'Pers. (6), bagian 1: dinormalisasi min-max per citra ke [0, 1]. Sebagian besar piksel jauh di bawah 0.5.', en: 'Eq. (6), part 1: min-max normalized per image to [0, 1]. Most pixels lie far below 0.5.' },
  rho: { id: 'Pers. (6), bagian 2: Gaussian blur 5×5 menghasilkan aktivitas gradien lokal ρ_L. Bandingkan median-nya dengan pusat sigmoid ρ_c.', en: 'Eq. (6), part 2: a 5×5 Gaussian blur gives the local gradient activity ρ_L. Compare its median with the sigmoid centre ρ_c.' },
  sigmoid: { id: 'Pers. (7): sigmoid memetakan ρ_L ke f₀ antara f_min dan f_max. Histogram menunjukkan di mana piksel citra ini jatuh pada kurva.', en: 'Eq. (7): the sigmoid maps ρ_L to f₀ between f_min and f_max. The histogram shows where this image\'s pixels fall on the curve.' },
  f0: { id: 'Peta f₀ per piksel. Hanya piksel dengan ρ_L mendekati ρ_c yang naik dari f_min.', en: 'Per-pixel f₀ map. Only pixels with ρ_L near ρ_c rise above f_min.' },
  sigma: { id: 'Pers. (8): σ = c / f₀. Frekuensi rendah → envelope lebar; frekuensi tinggi → envelope sempit.', en: 'Eq. (8): σ = c / f₀. Low frequency → wide envelope; high frequency → narrow envelope.' },
  envelope: { id: 'Pers. (9): σ_y = σ_x / γ = 2σ_x. Elips 1σ (penuh) dan 2σ (putus-putus) pada θ = 0 di jendela 7×7; garis biru = titik nol carrier sinus; kotak tebal = jendela 7×7.', en: 'Eq. (9): σ_y = σ_x / γ = 2σ_x. 1σ (solid) and 2σ (dashed) ellipses at θ = 0 in the 7×7 window; blue lines = zeros of the sine carrier; bold square = the 7×7 window.' },
  pending: { id: 'Visualisasi stage ini belum dibuat. Formula di panel kanan sudah sesuai naskah.', en: 'The visualization of this stage is not built yet. The formulas in the right panel already follow the paper.' },
}
