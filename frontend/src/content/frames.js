// One-line caption per animation frame (shown above the visualization).
export const FRAME_TEXT = {
  rgb: { id: 'Citra input RGB, belum diubah.', en: 'RGB input image, unchanged.' },
  gray: { id: 'Pers. (1): bobot BT.601 menggabungkan R, G, B (float64), lalu hasilnya dipotong ke uint8.', en: 'Eq. (1): BT.601 weights combine R, G, B (float64), then the result is truncated to uint8.' },
  histogram: { id: 'Histogram I_gray dan CDF-nya. cv2.equalizeHist memetakan setiap level abu-abu lewat CDF.', en: 'Histogram of I_gray and its CDF. cv2.equalizeHist maps every gray level through the CDF.' },
  he: { id: 'Hasil histogram equalization: level abu-abu tersebar lebih merata.', en: 'After histogram equalization: gray levels are spread more evenly.' },
  norm: { id: 'Pers. (2): dibagi 255 sehingga I_norm ∈ [0, 1]. Citra yang sama dipakai semua metode (§3.1).', en: 'Eq. (2): divided by 255 so that I_norm ∈ [0, 1]. The same image feeds every method (§3.1).' },
  pending: { id: 'Visualisasi stage ini belum dibuat. Formula di panel kanan sudah sesuai naskah.', en: 'The visualization of this stage is not built yet. The formulas in the right panel already follow the paper.' },
}
