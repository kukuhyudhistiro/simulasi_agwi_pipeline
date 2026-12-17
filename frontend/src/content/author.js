// Identity of the author and the dissertation roadmap, shown on the About page.
// The same file is used by both simulation sites (GWi + ODPS, Paper 1; A-GWi, Paper 2).
export const AUTHOR = {
  name: 'Kukuh Yudhistiro',
  affiliations: [
    { id: 'Mahasiswa Program Doktor Ilmu Komputer, Fakultas Ilmu Komputer, Universitas Dian Nuswantoro, Semarang', en: 'Doctoral student, Doctoral Program in Computer Science, Faculty of Computer Science, Universitas Dian Nuswantoro, Semarang' },
    { id: 'Fakultas Teknologi Informasi, Universitas Merdeka Malang', en: 'Faculty of Information Technology, Universitas Merdeka Malang' },
  ],
  github: 'https://github.com/kukuhyudhistiro',
}

// Papers of the Kernel-Guided Wavelet dissertation that have a simulation site.
export const ROADMAP = [
  {
    key: 'gwiodps', paper: 'Paper 1', name: 'GWi + ODPS',
    status: { id: 'naskah DSP-D-26-02462 R1, dalam review', en: 'manuscript DSP-D-26-02462 R1, under review' },
    site: 'https://pipelinegwiodps.vercel.app/',
  },
  {
    key: 'agwi', paper: 'Paper 2', name: 'A-GWi',
    status: { id: 'JESA 59(9): 2495–2508, 2026', en: 'JESA 59(9): 2495–2508, 2026' },
    doi: 'https://doi.org/10.18280/jesa.590906',
    site: 'https://simulasiagwipipeline.vercel.app/',
  },
]
