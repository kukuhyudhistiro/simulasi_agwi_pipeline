import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { execSync } from 'node:child_process'
import { readFileSync } from 'node:fs'

// Build info for the status bar: package version, git commit (Vercel sets
// VERCEL_GIT_COMMIT_SHA; locally `git rev-parse`), and the build time.
const pkg = JSON.parse(readFileSync(new URL('./package.json', import.meta.url), 'utf8'))
function commit() {
  if (process.env.VERCEL_GIT_COMMIT_SHA) return process.env.VERCEL_GIT_COMMIT_SHA.slice(0, 7)
  try { return execSync('git rev-parse --short=7 HEAD', { stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim() } catch { return 'dev' }
}

// Pyodide runs in a module Web Worker (src/engine/worker.js) and loads the Python
// files synced into public/py/ by scripts/sync-python.mjs.
export default defineConfig({
  plugins: [react()],
  worker: { format: 'es' },
  define: {
    __APP_VERSION__: JSON.stringify(pkg.version),
    __BUILD_COMMIT__: JSON.stringify(commit()),
    __BUILD_TIME__: JSON.stringify(new Date().toISOString()),
    __PYODIDE_VERSION__: JSON.stringify(pkg.devDependencies.pyodide),
  },
})
