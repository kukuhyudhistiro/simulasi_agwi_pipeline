// Algorithm 1 of the A-GWi paper (JESA 59(9), p. 2498), line by line, as printed.
// The equation references in the printed algorithm are shifted by one against the
// text (e.g. line 5 cites Eq. (7) for sigma_x, which is Eq. (8) in the text); the app
// uses the numbering of the text everywhere else. The Code panel highlights the lines
// of the active stage (STAGES[].algo).
export const ALGORITHM1 = {
  header: [
    'Input:  image I; orientations N = 8; window size k = 7; bounds [f_min, f_max] = [0.05, 0.45];',
    '        steepness k_s = 25; sigmoid centre ρ_c = 0.5; aspect ratio γ = 0.5; coefficient c = 0.1874',
    'Output: normalised edge magnitude map E_norm',
  ],
  lines: [
    { n: 1, text: 'I_norm ← equalizeHist(grayscale(I)) / 255' },
    { n: 2, text: 'ρ_L ← GaussianBlur(minmax(sqrt(Gx² + Gy²)), 5 × 5),   Eqs. (1) and (2)' },
    { n: 3, text: 'for each pixel (u, v) do,   Eqs. (3)-(6)' },
    { n: 4, text: '    f0 ← f_min + (f_max − f_min) / (1 + exp(−k_s (ρ_L(u, v) − ρ_c)))' },
    { n: 5, text: '    σx ← c / f0,   Eq. (7)' },
    { n: 6, text: '    σy ← σx / γ,   Eq. (8)' },
    { n: 7, text: '    mag ← 0,   Eq. (9)' },
    { n: 8, text: '    for each orientation θ_o ∈ {0, π/N, …, (N−1)π/N} do' },
    { n: 9, text: '        build ψ_imag(m, n) for m, n ∈ [−3, 3] from f0, σx, σy' },
    { n: 10, text: '        R ← Σ_m Σ_n I_norm(u+m, v+n) ψ_imag(m, n), reflection padding at borders,   Eq. (10)' },
    { n: 11, text: '        mag ← max(mag, |R|),   Eq. (11)' },
    { n: 12, text: '    end for,   Eqs. (12) and (13)' },
    { n: 13, text: '    E_AGWi(u, v) ← mag' },
    { n: 14, text: 'end for' },
    { n: 15, text: 'E_norm ← (E_AGWi − min E_AGWi) / (max E_AGWi − min E_AGWi),   Eq. (14)' },
    { n: 16, text: 'return E_norm' },
  ],
}
