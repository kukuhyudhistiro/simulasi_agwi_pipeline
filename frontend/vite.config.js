import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Pyodide runs in a module Web Worker (src/engine/worker.js) and loads the Python
// files synced into public/py/ by scripts/sync-python.mjs.
export default defineConfig({
  plugins: [react()],
  worker: { format: 'es' },
})
